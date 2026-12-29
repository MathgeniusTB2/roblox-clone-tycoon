#!/usr/bin/env python3
"""Headless Protocol v2 Autonomous Worker (OpenCode Go + Antigravity Neon) for Apex Clone Tycoon.

Hardened Protocol v2 Thin-Delegator -> Fresh Actor -> Deterministic Gate
-> Fresh Cross-Family Blind Harsh Judge -> Adaptive Rebuild-or-Patch loop:
- Atomic claim enforcing 13/15 account-wide concurrency cap, lease expiration, and disjoint allowed_paths.
- SIGTERM/SIGINT safe cleanup + detached git worktree (immune to branch-in-use deadlocks).
- Linux bwrap sandbox around opencode-native: read-only root, writable worktree only, hidden ~/.ssh & ~/.config/gh.
- Isolated OPENCODE_CONFIG (plugin=[], mcp={}) so opencode-mem never leaks into Blind Judges.
- Default-FAIL Deterministic Gate: allowed_paths + tools/check_luau.sh + real differential luau-lsp
  (--platform=roblox --definitions=globalTypes.d.luau) + mandatory Cycles PNG verification for blender tasks.
- Cross-family Blind Harsh Judge (glm-5.3 for code, glm-5.3-flash for vision) seeing spec + diff + full target files.
- Strict claim_token validation on heartbeat, release, in_review, and done.
"""

import argparse
import base64
import fcntl
import json
import os
import posixpath
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REPO_SLUG = "MathgeniusTB2/roblox-clone-tycoon"
ORACLE_HOST = os.environ.get("SWARM_ORACLE_HOST", "oracle")
LOCK_DIR = "/tmp"
ISOLATED_CONFIG = str(REPO_ROOT / "tools" / "opencode_worker_config.jsonc")
LUAU_LSP_DEFS = os.environ.get("LUAU_LSP_DEFS", str(Path.home() / ".cache" / "luau-lsp" / "globalTypes.d.luau"))

DEFAULT_ACTOR_MODEL = "opencode-go/deepseek-v4.1-flash"
DEFAULT_CODE_JUDGE_MODEL = "opencode-go/glm-5.3"
DEFAULT_VISION_JUDGE_MODEL = "opencode-go/glm-5.3-flash"
DEFAULT_AGY_MODEL = "gemini-4-neon-medium"

MAX_ROLLING_PCT = 60
MAX_WEEKLY_PCT = 85
MAX_ROUNDS = 6


def log(msg: str) -> None:
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    print(f"[{ts}] {msg}", flush=True)


def _handle_signal(signum, _frame):
    log(f"Received signal {signum}; running clean shutdown & worktree/claim cleanup...")
    raise SystemExit(128 + signum)


def run_cmd(cmd, cwd=None, env=None, stdin_text=None, timeout=1800):
    p = subprocess.run(
        cmd,
        cwd=cwd,
        env=env,
        input=stdin_text,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
    )
    return p.returncode, p.stdout, p.stderr


def _load_opencode_go_key() -> str:
    env_key = os.environ.get("OPENCODE_API_KEY", "").strip()
    if env_key:
        return env_key
    auth_file = Path.home() / ".local" / "share" / "opencode" / "auth.json"
    if auth_file.is_file():
        try:
            d = json.loads(auth_file.read_text(encoding="utf-8"))
            for k in ("opencode-go", "opencode"):
                v = d.get(k)
                if isinstance(v, dict) and v.get("key"):
                    return str(v["key"]).strip()
        except Exception:
            pass
    return ""


def check_go_quota() -> bool:
    api_key = _load_opencode_go_key()
    if not api_key:
        log("INFO: OPENCODE_API_KEY not found in env or auth.json; quota pre-check skipped.")
        return True
    try:
        req = urllib.request.Request(
            "https://opencode.ai/inference/go/v1/usage",
            headers={"Authorization": f"Bearer {api_key}", "User-Agent": "tycoon-opencode-worker/2.1"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            u = json.loads(resp.read().decode("utf-8")).get("usage", {})
        roll = int((u.get("rolling") or {}).get("percent", 0))
        week = int((u.get("weekly") or {}).get("percent", 0))
        log(f"OpenCode Go quota: rolling={roll}% (cap {MAX_ROLLING_PCT}%), weekly={week}% (cap {MAX_WEEKLY_PCT}%)")
        if roll >= MAX_ROLLING_PCT or week >= MAX_WEEKLY_PCT:
            log("Quota reserve threshold reached; skipping run.")
            return False
    except Exception as e:
        log(f"WARN quota check failed ({e}); proceeding cautiously.")
    return True


ORACLE_OP_SCRIPT = r"""
import json, secrets, sys, time
sys.path.insert(0, "/app")
import server as srv

req = json.loads(sys.stdin.read())
op = req["op"]
repo = req.get("repo", "MathgeniusTB2/roblox-clone-tycoon")
now = time.time()

def expire_leases(tasks):
    changed = False
    for t in tasks:
        if t.get("status") == "claimed":
            exp = t.get("lease_expires_at")
            if exp and now > float(exp):
                t["status"] = "ready"
                t["claimed_by"] = None
                t["claim_token"] = None
                t["claimed_at"] = None
                t["lease_expires_at"] = None
                t["updated_at"] = now
                changed = True
    return changed

def paths_overlap(a_list, b_list):
    for a in (a_list or []):
        for b in (b_list or []):
            if a == b or (a.endswith("/") and b.startswith(a)) or (b.endswith("/") and a.startswith(b)):
                return True
    return False

with srv._queue_guard():
    q = srv._load_queue()
    tasks = q.get("tasks", [])
    dirty = expire_leases(tasks)

    if op == "claim":
        lanes = req.get("lanes") or ["code", "blender"]
        worker_id = req["worker_id"]
        done_ids = {t["id"] for t in tasks if t.get("status") == "done"}
        active = [t for t in tasks if t.get("status") == "claimed"]
        used_slots = sum(1 + int(t.get("subagent_budget", 1)) for t in active)
        if used_slots + 2 > 13:
            if dirty:
                srv._save_queue(q)
            print(json.dumps({"ok": True, "claimed": False, "reason": "concurrency_cap_reached"}))
        else:
            active_paths = [p for t in active if t.get("repo") == repo for p in (t.get("allowed_paths") or [])]
            chosen = None
            for t in sorted(tasks, key=lambda x: (int(x.get("priority", 50)), x["id"])):
                if t.get("repo") != repo or t.get("status") != "ready":
                    continue
                if t.get("lane", "code") not in lanes:
                    continue
                if any(d not in done_ids for d in (t.get("depends_on") or [])):
                    continue
                if paths_overlap(t.get("allowed_paths") or [], active_paths):
                    continue
                chosen = t
                break
            if not chosen:
                if dirty:
                    srv._save_queue(q)
                print(json.dumps({"ok": True, "claimed": False, "reason": "no_claimable_tasks"}))
            else:
                tok = secrets.token_urlsafe(18)
                chosen["status"] = "claimed"
                chosen["claimed_by"] = worker_id
                chosen["claim_token"] = tok
                chosen["claimed_at"] = now
                chosen["lease_expires_at"] = now + 90 * 60
                chosen["updated_at"] = now
                chosen["branch"] = chosen.get("branch") or ("gemini/" + chosen["id"])
                srv._save_queue(q)
                print(json.dumps({
                    "ok": True,
                    "claimed": True,
                    "task": {
                        "id": chosen["id"],
                        "title": chosen.get("title", ""),
                        "lane": chosen.get("lane", "code"),
                        "instructions": chosen.get("instructions", ""),
                        "allowed_paths": chosen.get("allowed_paths") or [],
                        "acceptance_criteria": chosen.get("acceptance_criteria") or [],
                        "target_score": chosen.get("target_score", 9.5),
                        "branch": chosen["branch"],
                        "claim_token": tok,
                        "note": chosen.get("note") or "",
                    },
                }))
    elif op == "heartbeat":
        found = next((t for t in tasks if t["id"] == req["task_id"]), None)
        if not found or found.get("status") != "claimed" or found.get("claim_token") != req.get("claim_token"):
            if dirty:
                srv._save_queue(q)
            print(json.dumps({"ok": False, "error": "invalid_claim"}))
        else:
            found["lease_expires_at"] = now + 90 * 60
            found["updated_at"] = now
            srv._save_queue(q)
            print(json.dumps({"ok": True}))
    elif op == "release":
        found = next((t for t in tasks if t["id"] == req["task_id"]), None)
        if found and found.get("claim_token") == req.get("claim_token"):
            found["status"] = "ready"
            found["claimed_by"] = None
            found["claim_token"] = None
            found["claimed_at"] = None
            found["lease_expires_at"] = None
            if req.get("note"):
                found["note"] = req["note"]
            found["updated_at"] = now
            dirty = True
        if dirty:
            srv._save_queue(q)
        print(json.dumps({"ok": True}))
    elif op == "in_review":
        found = next((t for t in tasks if t["id"] == req["task_id"]), None)
        if not found or found.get("status") != "claimed" or found.get("claim_token") != req.get("claim_token"):
            if dirty:
                srv._save_queue(q)
            print(json.dumps({"ok": False, "error": "claim_token_mismatch"}))
        else:
            found["status"] = "in_review"
            found["pr_url"] = req.get("pr_url")
            found["judge_score"] = float(req.get("judge_score", 0.0))
            found["blocking_defects"] = int(req.get("blocking_defects", 0))
            found["summary"] = req.get("summary", "")
            found["note"] = req.get("summary", "")
            found["updated_at"] = now
            srv._save_queue(q)
            print(json.dumps({"ok": True}))
    elif op == "mark_done_audit":
        found = next((t for t in tasks if t["id"] == req["task_id"]), None)
        if not found or found.get("status") != "claimed" or found.get("claim_token") != req.get("claim_token"):
            if dirty:
                srv._save_queue(q)
            print(json.dumps({"ok": False, "error": "claim_token_mismatch"}))
        else:
            found["status"] = "done"
            found["judge_score"] = float(req.get("judge_score", 0.0))
            found["blocking_defects"] = 0
            found["claimed_by"] = None
            found["claim_token"] = None
            found["lease_expires_at"] = None
            found["summary"] = req.get("summary", "")
            found["note"] = req.get("summary", "")
            found["completed_at"] = now
            found["updated_at"] = now
            srv._save_queue(q)
            print(json.dumps({"ok": True}))
"""


def oracle_op(payload: dict) -> dict:
    b64 = base64.b64encode(ORACLE_OP_SCRIPT.encode("utf-8")).decode("ascii")
    remote_cmd = f"docker exec -i gh-mcp python3 -c \"import base64; exec(base64.b64decode('{b64}'))\""
    rc, out, err = run_cmd(
        ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", ORACLE_HOST, remote_cmd],
        stdin_text=json.dumps(payload),
        timeout=30,
    )
    if rc != 0:
        raise RuntimeError(f"oracle_op failed: {err.strip()[:300]}")
    return json.loads(out)


def path_allowed(rel: str, allowed_paths) -> bool:
    rp = posixpath.normpath(rel.replace("\\", "/").lstrip("/"))
    if not rp or rp.startswith("../") or rp == "..":
        return False
    for pat in allowed_paths:
        pat = pat.replace("\\", "/").lstrip("/")
        if pat.endswith("/") and rp.startswith(pat):
            return True
        if rp == pat:
            return True
    return False


def get_changed_files(wt: Path):
    rc, out, _ = run_cmd(["git", "status", "--porcelain"], cwd=wt, timeout=15)
    if rc != 0:
        return []
    files = []
    for line in out.splitlines():
        if len(line) >= 4:
            p = line[3:].strip()
            if " -> " in p:
                p = p.split(" -> ", 1)[1].strip()
            files.append(p)
    return files


def cleanup_build_artifacts(wt: Path) -> None:
    for junk in ("ApexCloneTycoon.next.rbxl", "sourcemap.json"):
        jp = wt / junk
        if jp.exists():
            jp.unlink()


def run_llm(backend: str, model: str, prompt: str, cwd: Path, timeout: int, files=None):
    env = os.environ.copy()
    env["OPENCODE_CONFIG"] = ISOLATED_CONFIG
    home = Path.home()

    if backend == "agy":
        agy_bin = shutil.which("agy") or str(home / ".local" / "bin" / "agy")
        inner = [
            "nice", "-n", "15", agy_bin,
            "--model", model,
            "--mode", "auto",
            "--dangerously-skip-permissions",
            "--print", prompt,
        ]
        return run_cmd(inner, cwd=cwd, env=env, timeout=timeout)

    oc_bin = shutil.which("opencode-native") or shutil.which("opencode") or "opencode-native"
    inner = ["nice", "-n", "15", oc_bin, "run", "--model", model, "--auto", "--archived"]
    for fp in (files or []):
        inner.extend(["--file", str(fp)])
    inner.append(prompt)

    bwrap_bin = shutil.which("bwrap")
    if bwrap_bin:
        cmd = [
            bwrap_bin,
            "--ro-bind", "/", "/",
            "--dev", "/dev",
            "--proc", "/proc",
            "--bind", "/tmp", "/tmp",
            "--bind", str(cwd), str(cwd),
            "--die-with-parent",
        ]
        for rw_dir in (home / ".local" / "share" / "opencode", home / ".local" / "share" / "opencode-native"):
            if rw_dir.exists():
                cmd.extend(["--bind", str(rw_dir), str(rw_dir)])
        for hide_dir in (home / ".ssh", home / ".config" / "gh", home / ".gnupg", home / ".aws"):
            if hide_dir.exists():
                cmd.extend(["--tmpfs", str(hide_dir)])
        cmd.append("--")
        cmd.extend(inner)
        return run_cmd(cmd, cwd=cwd, env=env, timeout=timeout)

    return run_cmd(inner, cwd=cwd, env=env, timeout=timeout)


def _count_luau_lsp_errors(root: Path, luau_files: list):
    """Run luau-lsp analyze with exact Roblox platform + definitions flags; return (ok_ran, error_lines)."""
    if not shutil.which("luau-lsp") or not shutil.which("rojo") or not Path(LUAU_LSP_DEFS).is_file():
        return False, ["luau-lsp, rojo, or globalTypes.d.luau missing locally"]
    rc_sm, _, err_sm = run_cmd(["rojo", "sourcemap", "default.project.json", "-o", "sourcemap.json"], cwd=root, timeout=30)
    if rc_sm != 0:
        return False, [f"rojo sourcemap failed: {err_sm[:300]}"]
    lsp_rc, lsp_out, lsp_err = run_cmd(
        ["luau-lsp", "analyze", "--platform=roblox", "--sourcemap=sourcemap.json", f"--definitions={LUAU_LSP_DEFS}"] + luau_files,
        cwd=root,
        timeout=60,
    )
    cleanup_build_artifacts(root)
    combined = (lsp_out + "\n" + lsp_err).strip()
    if lsp_rc != 0 and ("unrecognized" in combined.lower() or "failed to read" in combined.lower()):
        return False, [f"luau-lsp CLI failure: {combined[:300]}"]
    err_lines = [ln.strip() for ln in combined.splitlines() if "TypeError:" in ln or "SyntaxError:" in ln]
    return True, err_lines


def run_deterministic_gate(wt: Path, changed: list, allowed: list, lane: str, allow_empty_audit: bool = False):
    """Default-FAIL deterministic gate: scope + check_luau.sh + differential luau-lsp + mandatory visual check."""
    if not changed:
        if allow_empty_audit:
            return True, "Re-queued audit pass with 0 file changes (proceeding to full-file Blind Judge)."
        return False, "No files were created or modified."

    bad = [f for f in changed if not path_allowed(f, allowed)]
    if bad:
        return False, f"Out-of-scope files modified (strictly forbidden): {bad}"

    luau_files = [f for f in changed if f.endswith(".luau")]
    if luau_files:
        rc, out, err = run_cmd(["bash", "tools/check_luau.sh"], cwd=wt, timeout=180)
        cleanup_build_artifacts(wt)
        if rc != 0:
            return False, f"tools/check_luau.sh failed (rc={rc}):\n{(out + err)[-1200:]}"

        ok_lsp, cand_errs = _count_luau_lsp_errors(wt, luau_files)
        if not ok_lsp:
            return False, f"luau-lsp gate error: {'; '.join(cand_errs)}"
        if cand_errs:
            # Differential check against REPO_ROOT (origin/main baseline) for files that existed before
            base_existing = [f for f in luau_files if (REPO_ROOT / f).is_file()]
            base_errs = set()
            if base_existing:
                ok_b, b_lines = _count_luau_lsp_errors(REPO_ROOT, base_existing)
                if ok_b:
                    base_errs = set(b_lines)
            new_errs = [e for e in cand_errs if e not in base_errs]
            if new_errs:
                return False, "New luau-lsp TypeError/SyntaxError in changed files:\n" + "\n".join(new_errs[:25])

    py_files = [f for f in changed if f.endswith(".py")]
    if py_files:
        rc, out, err = run_cmd(["python3", "-m", "py_compile"] + py_files, cwd=wt, timeout=30)
        if rc != 0:
            return False, f"py_compile failed:\n{(out + err)[-600:]}"

    png_files = [f for f in changed if f.endswith(".png")]
    if lane == "blender" and png_files:
        missing_meta = [f for f in png_files if not (wt / (f + ".json")).exists()]
        if missing_meta:
            return False, f"Blender renders missing mandatory verify_visual.py .png.json metadata: {missing_meta}"
        rc, out, err = run_cmd(["python3", "tools/verify_visual.py", "cycles"] + png_files, cwd=wt, timeout=30)
        if rc != 0:
            return False, f"verify_visual.py cycles failed:\n{(out + err)[-600:]}"

    return True, "All deterministic checks passed."


def parse_judge_json(raw: str) -> dict:
    """Robustly parse the last JSON verdict object containing 'score' using JSONDecoder.raw_decode."""
    dec = json.JSONDecoder()
    best = None
    idx = 0
    n = len(raw)
    while idx < n:
        pos = raw.find("{", idx)
        if pos == -1:
            break
        try:
            obj, end = dec.raw_decode(raw, pos)
            if isinstance(obj, dict) and "score" in obj:
                best = obj
            idx = end
        except Exception:
            idx = pos + 1
    if best is not None:
        return {
            "score": float(best.get("score", 0.0)),
            "blocking_defects": int(best.get("blocking_defects", 1)),
            "structural": bool(best.get("structural", False)),
            "defects": [str(d) for d in (best.get("defects") or [])],
            "summary": str(best.get("summary", "")).strip(),
        }
    return {
        "score": 0.0,
        "blocking_defects": 1,
        "structural": False,
        "defects": ["Judge did not emit valid JSON verdict; treating as FAIL."],
        "summary": "Unparseable judge output",
    }


def _collect_target_file_snapshots(wt: Path, allowed: list, changed: list, max_chars: int = 36000) -> str:
    """Include full file contents of target allowed_paths so Blind Judge sees entire files even on re-queued audits."""
    candidates = []
    seen = set()
    for p in list(changed) + [a for a in allowed if not a.endswith("/")]:
        if p in seen or p.endswith(".png") or p.endswith(".glb") or p.endswith(".rbxl"):
            continue
        fp = wt / p
        if fp.is_file():
            seen.add(p)
            candidates.append((p, fp))
    chunks = []
    total = 0
    for rel, fp in candidates:
        try:
            txt = fp.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        if total + len(txt) > max_chars:
            rem = max(0, max_chars - total)
            if rem > 500:
                chunks.append(f"--- FILE: {rel} (truncated) ---\n{txt[:rem]}\n")
            break
        chunks.append(f"--- FILE: {rel} ---\n{txt}\n")
        total += len(txt)
    return "\n".join(chunks)


def run_blind_harsh_judge(backend: str, judge_model: str, wt: Path, task: dict, changed: list, timeout: int) -> dict:
    """Fresh, cross-family Blind Harsh Judge seeing ONLY spec + raw diff + full target files + PNGs."""
    diff_out = ""
    if changed:
        run_cmd(["git", "add", "-N", "--"] + changed, cwd=wt, timeout=15)
        _, diff_out, _ = run_cmd(["git", "diff", "origin/main", "--"] + changed, cwd=wt, timeout=20)
        run_cmd(["git", "reset", "--quiet"], cwd=wt, timeout=15)

    diff_excerpt = diff_out[:24000]
    if len(diff_out) > 24000:
        diff_excerpt += f"\n... [diff truncated at 24000 chars of {len(diff_out)} total] ..."

    full_files_block = _collect_target_file_snapshots(wt, task["allowed_paths"], changed, max_chars=32000)
    pngs = [wt / f for f in changed if f.endswith(".png") and (wt / f).is_file()][:4]
    criteria_str = "\n".join(f"- {c}" for c in (task.get("acceptance_criteria") or ["Meet all task requirements"]))

    judge_prompt = (
        "You are a BLIND HARSH JUDGE auditing a candidate submission for Apex Clone Tycoon.\n"
        "You have ZERO prior context and must NOT assume the author's claims are true. Do NOT edit any files.\n\n"
        "SCORING RUBRIC:\n"
        "- Start at 10.0.\n"
        "- Deduct strictly for EVERY spec gap, missing acceptance criterion, Luau type/nil hazard, edge case, "
        "performance/scaling flaw, dead code, or visual/proportion defect.\n"
        "- Any unmet acceptance criterion, crash/nil bug, or security/invariant violation is a blocking defect.\n"
        "- Set `structural: true` if the architecture/approach is fundamentally flawed and needs a from-scratch rebuild.\n\n"
        f"TASK TITLE: {task['title']}\n"
        f"ALLOWED PATHS: {json.dumps(task['allowed_paths'])}\n"
        f"TARGET SCORE: {task.get('target_score', 9.5)}\n"
        f"ACCEPTANCE CRITERIA:\n{criteria_str}\n\n"
        f"CHANGED FILES: {json.dumps(changed)}\n\n"
        f"RAW GIT DIFF vs origin/main:\n```diff\n{diff_excerpt}\n```\n\n"
        f"CURRENT TARGET FILE CONTENTS:\n{full_files_block}\n\n"
        "Respond with ONLY a single JSON object:\n"
        "{\"score\": 0.0, \"blocking_defects\": 0, \"structural\": false, \"defects\": [\"concrete defect 1\"], \"summary\": \"1-2 sentence audit summary\"}\n"
    )

    rc, out, err = run_llm(backend, judge_model, judge_prompt, cwd=wt, timeout=min(timeout, 420), files=pngs)
    if rc != 0 and not out.strip():
        return {
            "score": 0.0,
            "blocking_defects": 1,
            "structural": False,
            "defects": [f"Blind judge execution failed (rc={rc}): {err[-300:]}"],
            "summary": "Judge runtime error",
        }
    return parse_judge_json(out)


def main() -> int:
    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)

    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["opencode", "agy"], default="opencode")
    ap.add_argument("--lane", choices=["all", "blender", "code", "hard", "concept", "pm"], default="all")
    ap.add_argument("--model", default=None, help="Actor model (defaults by backend)")
    ap.add_argument("--judge-model", default=None, help="Blind judge model (defaults cross-family)")
    ap.add_argument("--worker-id", default="opencode-go-local")
    ap.add_argument("--max-rounds", type=int, default=MAX_ROUNDS)
    ap.add_argument("--timeout", type=int, default=1500, help="Per-round actor timeout in seconds (default 25m)")
    ap.add_argument("--dry-run", action="store_true", help="Claim, create worktree, heartbeat, and release cleanly")
    args = ap.parse_args()

    actor_model = args.model or (DEFAULT_AGY_MODEL if args.backend == "agy" else DEFAULT_ACTOR_MODEL)

    lock_path = f"{LOCK_DIR}/opencode-go-worker-{args.worker_id}.lock"
    lock_f = open(lock_path, "w")
    try:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log(f"Worker {args.worker_id} is already running; exiting.")
        return 0

    if args.backend == "opencode" and not check_go_quota():
        return 0

    if args.lane == "all":
        lanes = ["hard", "pm"] if args.backend == "agy" else ["code", "blender"]
    else:
        lanes = [args.lane]

    log(f"Claiming next task from Oracle (backend={args.backend}, lanes={lanes}, actor={actor_model})...")
    claim = oracle_op({"op": "claim", "lanes": lanes, "worker_id": args.worker_id})
    if not claim.get("claimed"):
        log(f"No claimable tasks in lanes={lanes} (reason={claim.get('reason', 'none')}).")
        return 0

    task = claim["task"]
    tid = task["id"]
    tok = task["claim_token"]
    branch = task["branch"]
    allowed = task["allowed_paths"]
    target_score = float(task.get("target_score", 9.5))
    is_requeued_audit = "re-queued" in (task.get("note") or "").lower()
    log(f"Claimed {tid} (lane={task['lane']}, target={target_score}, branch={branch}, requeued_audit={is_requeued_audit})")

    wt = Path(tempfile.mkdtemp(prefix=f"opencode-wt-{tid}-"))
    completed = False
    try:
        run_cmd(["git", "worktree", "prune"], cwd=REPO_ROOT, timeout=20)
        rc, _, err = run_cmd(["git", "fetch", "origin", "main"], cwd=REPO_ROOT, timeout=30)
        if rc != 0:
            raise RuntimeError(f"git fetch failed: {err}")
        # Detached HEAD worktree avoids branch-in-use deadlocks even after SIGKILL
        rc, _, err = run_cmd(
            ["git", "worktree", "add", "--force", "--detach", str(wt), "origin/main"],
            cwd=REPO_ROOT,
            timeout=30,
        )
        if rc != 0:
            raise RuntimeError(f"git worktree add failed: {err}")

        hb = oracle_op({"op": "heartbeat", "task_id": tid, "claim_token": tok})
        if not hb.get("ok"):
            raise RuntimeError("Lease heartbeat failed")

        if args.dry_run:
            log(f"DRY RUN OK: worktree={wt}, backend={args.backend}, actor={actor_model}, heartbeat=ok")
            oracle_op({"op": "release", "task_id": tid, "claim_token": tok})
            completed = True
            log(f"Released {tid} cleanly.")
            return 0

        prev_score = None
        last_defects = []
        ruled_out = []
        mode = "initial"
        final_verdict = None
        final_changed = []

        for rnd in range(1, args.max_rounds + 1):
            hb = oracle_op({"op": "heartbeat", "task_id": tid, "claim_token": tok})
            if not hb.get("ok"):
                raise RuntimeError("Lost Oracle lease before round " + str(rnd))

            if mode == "rebuild":
                log(f"Round {rnd}: REBUILD FROM SCRATCH (resetting worktree to origin/main)")
                run_cmd(["git", "reset", "--hard", "origin/main"], cwd=wt, timeout=20)
                run_cmd(["git", "clean", "-fd"], cwd=wt, timeout=20)

            defect_block = ""
            if last_defects:
                defect_block = "\nConcrete defects from prior round (MUST fix every one):\n- " + "\n- ".join(last_defects) + "\n"
            ruled_block = ""
            if ruled_out:
                ruled_block = "\nRuled-out approaches (do NOT repeat):\n- " + "\n- ".join(ruled_out[-5:]) + "\n"

            actor_prompt = (
                f"You are a FRESH Actor (Round {rnd}, mode={mode}) in an isolated git worktree for Apex Clone Tycoon ({REPO_SLUG}).\n"
                f"Task ID: {tid}\n"
                f"Title: {task['title']}\n"
                f"Allowed paths (STRICT — do NOT modify or create any file outside these): {json.dumps(allowed)}\n"
                f"Acceptance criteria:\n- " + "\n- ".join(task.get("acceptance_criteria") or ["Meet all instructions cleanly"]) + "\n\n"
                f"Instructions:\n{task['instructions']}\n\n"
                f"Previous queue note: {task.get('note', '')}\n"
                f"{defect_block}{ruled_block}\n"
                "Rules:\n"
                "1. Only create/edit files inside allowed_paths.\n"
                "2. Run all relevant local checks (`bash tools/check_luau.sh` for Luau, or Blender 5.3.1 + `python3 tools/verify_visual.py` for 3D).\n"
                "3. Do NOT run git push or gh pr create; leave clean changes in the worktree.\n"
            )

            log(f"Round {rnd}/{args.max_rounds}: Running FRESH Actor ({args.backend}/{actor_model}, mode={mode})...")
            rc, _, err = run_llm(args.backend, actor_model, actor_prompt, cwd=wt, timeout=args.timeout)
            oracle_op({"op": "heartbeat", "task_id": tid, "claim_token": tok})
            if rc != 0:
                last_defects = [f"Actor exited {rc}: {err[-400:]}"]
                mode = "patch"
                continue

            cleanup_build_artifacts(wt)
            changed = get_changed_files(wt)

            ok_det, det_msg = run_deterministic_gate(
                wt, changed, allowed, task["lane"], allow_empty_audit=is_requeued_audit
            )
            if not ok_det:
                log(f"Round {rnd}: DETERMINISTIC GATE FAILED -> {det_msg[:220]}")
                last_defects = [det_msg]
                mode = "patch"
                continue

            has_png = any(f.endswith(".png") for f in changed) or task["lane"] == "blender"
            if args.judge_model:
                j_model = args.judge_model
            elif args.backend == "agy":
                j_model = actor_model
            else:
                j_model = DEFAULT_VISION_JUDGE_MODEL if has_png else DEFAULT_CODE_JUDGE_MODEL

            log(f"Round {rnd}: Deterministic gate PASS. Running FRESH Cross-Family Blind Judge ({j_model})...")
            verdict = run_blind_harsh_judge(args.backend, j_model, wt, task, changed, args.timeout)
            score = verdict["score"]
            blocking = verdict["blocking_defects"]
            log(f"Round {rnd}: Blind Judge -> score={score}/{target_score}, blocking={blocking}, structural={verdict['structural']}")

            if score >= target_score and blocking == 0:
                final_verdict = verdict
                final_changed = changed
                break

            delta = (score - prev_score) if prev_score is not None else 1.0
            if verdict["structural"] or (prev_score is not None and delta < 0.5):
                ruled_out.append(f"Round {rnd} (score={score}): {verdict['summary'] or '; '.join(verdict['defects'][:2])}")
                mode = "rebuild"
            else:
                mode = "patch"
            prev_score = score
            last_defects = verdict["defects"] or [f"Score {score} below target {target_score}"]

        if not final_verdict:
            raise RuntimeError(
                f"Did not reach target {target_score} within {args.max_rounds} rounds "
                f"(last_score={prev_score}, defects={last_defects[:2]})"
            )

        if not final_changed and is_requeued_audit:
            res_done = oracle_op({
                "op": "mark_done_audit",
                "task_id": tid,
                "claim_token": tok,
                "judge_score": final_verdict["score"],
                "summary": f"Blind Judge audit passed on existing main ({final_verdict['score']}/{target_score}, 0 blocking): {final_verdict['summary']}",
            })
            if not res_done.get("ok"):
                raise RuntimeError(f"mark_done_audit rejected: {res_done}")
            completed = True
            log(f"SUCCESS (audit-only): {tid} verified on main ({final_verdict['score']}/{target_score})")
            return 0

        run_cmd(["git", "add", "--"] + final_changed, cwd=wt, timeout=30)
        rc, _, cerr = run_cmd(
            ["git", "commit", "-m", f"{args.backend} {tid}: {task['title'][:64]}"],
            cwd=wt,
            timeout=30,
        )
        if rc != 0:
            raise RuntimeError(f"git commit failed: {cerr}")
        rc, _, perr = run_cmd(
            ["git", "push", "--force", "origin", f"HEAD:refs/heads/{branch}"],
            cwd=wt,
            timeout=60,
        )
        if rc != 0:
            raise RuntimeError(f"git push failed: {perr}")

        rc, pr_out, _ = run_cmd(
            [
                "gh", "pr", "create", "-R", REPO_SLUG,
                "--base", "main", "--head", branch,
                "--title", f"{task['title']} ({tid})",
                "--body", (
                    f"Protocol v2 automated submission (`{args.backend}` actor=`{actor_model}`).\n\n"
                    f"- Task: `{tid}`\n"
                    f"- Blind Harsh Judge: `{final_verdict['score']}/{target_score}` (`0` blocking defects)\n"
                    f"- Files: `{', '.join(final_changed)}`\n\n"
                    f"{final_verdict['summary']}"
                ),
            ],
            cwd=wt,
            timeout=30,
        )
        pr_url = pr_out.strip().splitlines()[-1] if rc == 0 and pr_out.strip() else ""
        if not pr_url:
            rc2, pr_view, _ = run_cmd(
                ["gh", "pr", "view", branch, "-R", REPO_SLUG, "--json", "url", "--jq", ".url"],
                cwd=wt,
                timeout=20,
            )
            pr_url = pr_view.strip() if rc2 == 0 else ""

        res_ir = oracle_op({
            "op": "in_review",
            "task_id": tid,
            "claim_token": tok,
            "pr_url": pr_url,
            "judge_score": final_verdict["score"],
            "blocking_defects": 0,
            "summary": f"Blind Judge {final_verdict['score']}/{target_score} (0 blocking): {final_verdict['summary']}",
        })
        if not res_ir.get("ok"):
            raise RuntimeError(f"Oracle rejected in_review transition: {res_ir}")
        completed = True
        log(f"SUCCESS: {tid} (score={final_verdict['score']}/{target_score}) -> {pr_url}")
        return 0

    except (Exception, SystemExit) as e:
        if not completed:
            log(f"FAILED/INTERRUPTED {tid}: {e}")
            try:
                oracle_op({"op": "release", "task_id": tid, "claim_token": tok, "note": f"worker retry: {str(e)[:220]}"})
            except Exception:
                pass
        return 1
    finally:
        run_cmd(["git", "worktree", "remove", "--force", str(wt)], cwd=REPO_ROOT, timeout=20)
        shutil.rmtree(wt, ignore_errors=True)
        run_cmd(["git", "worktree", "prune"], cwd=REPO_ROOT, timeout=20)
        lock_f.close()


if __name__ == "__main__":
    sys.exit(main())
