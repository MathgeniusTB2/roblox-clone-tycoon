#!/usr/bin/env python3
"""Headless Protocol v2 Autonomous Worker (OpenCode Go + Antigravity Neon) for Apex Clone Tycoon.

Implements the empirically benchmarked Thin-Delegator -> Fresh Actor -> Deterministic Gate
-> Fresh Blind Harsh Judge -> Adaptive Rebuild-or-Patch loop:
1. Claims 1 disjoint task from Oracle gh-mcp (atomic _queue_guard + allowed_paths lock).
2. Runs a FRESH Actor every round in an isolated git worktree (isolated OPENCODE_CONFIG
   with plugin=[] and mcp={} so opencode-mem never leaks into judges).
3. Enforces a Default-FAIL Deterministic Gate:
   - Strictly within allowed_paths
   - Luau/code: `bash tools/check_luau.sh` + differential `luau-lsp analyze` (0 new errors)
   - Blender: `tools/verify_visual.py cycles` on any new 1080p renders + `validate_blocks.py`
4. Spawns a brand-new BLIND HARSH JUDGE every round seeing ONLY static rubric +
   acceptance_criteria + raw git diff (+ rendered PNGs via --file), NEVER actor narrative
   or ruled_out. Starts at 10.0 and deducts strictly per spec gap / edge case / flaw.
5. Adaptive Rebuild-or-Patch:
   - Patch incrementally ONLY while climbing (delta >= 0.5) on localized defects.
   - From-scratch rebuild (`git reset --hard origin/main && git clean -fd`) with evolved
     prompt + ruled_out whenever defect is structural, score regresses, or plateaus (delta < 0.5).
6. Renews Oracle lease before every round; only pushes PR + marks in_review once
   `score >= target_score` and `blocking_defects == 0` with the REAL judge score.
"""

import argparse
import base64
import fcntl
import json
import os
import posixpath
import re
import shutil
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

DEFAULT_ACTOR_MODEL = "opencode-go/deepseek-v4.1-flash"
DEFAULT_CODE_JUDGE_MODEL = "opencode-go/deepseek-v4.1-flash"
DEFAULT_VISION_JUDGE_MODEL = "opencode-go/deepseek-v4.1-flash"
DEFAULT_AGY_MODEL = "gemini-4-neon-medium"

MAX_ROLLING_PCT = 60
MAX_WEEKLY_PCT = 85
MAX_ROUNDS = 6


def log(msg: str) -> None:
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    print(f"[{ts}] {msg}", flush=True)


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


def check_go_quota() -> bool:
    api_key = os.environ.get("OPENCODE_API_KEY", "").strip()
    if not api_key:
        return True
    try:
        req = urllib.request.Request(
            "https://opencode.ai/inference/go/v1/usage",
            headers={"Authorization": f"Bearer {api_key}", "User-Agent": "tycoon-opencode-worker/2.0"},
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

def paths_overlap(a_list, b_list):
    for a in (a_list or []):
        for b in (b_list or []):
            if a == b or (a.endswith("/") and b.startswith(a)) or (b.endswith("/") and a.startswith(b)):
                return True
    return False

with srv._queue_guard():
    q = srv._load_queue()
    tasks = q.get("tasks", [])
    if op == "claim":
        lanes = req.get("lanes") or ["code", "blender"]
        worker_id = req["worker_id"]
        done_ids = {t["id"] for t in tasks if t.get("status") == "done"}
        active = [t for t in tasks if t.get("status") == "claimed"]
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
            print(json.dumps({"ok": True, "claimed": False}))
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
        if not found or found.get("claim_token") != req.get("claim_token"):
            print(json.dumps({"ok": False}))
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
            found["lease_expires_at"] = None
            if req.get("note"):
                found["note"] = req["note"]
            found["updated_at"] = now
            srv._save_queue(q)
        print(json.dumps({"ok": True}))
    elif op == "in_review":
        found = next((t for t in tasks if t["id"] == req["task_id"]), None)
        if found:
            found["status"] = "in_review"
            found["pr_url"] = req.get("pr_url")
            found["judge_score"] = float(req.get("judge_score", 0.0))
            found["blocking_defects"] = int(req.get("blocking_defects", 0))
            found["summary"] = req.get("summary", "")
            found["note"] = req.get("summary", "")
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
    if backend == "agy":
        agy_bin = shutil.which("agy") or "/home/james/.local/bin/agy"
        cmd = [
            "nice", "-n", "15", agy_bin,
            "--model", model,
            "--mode", "auto",
            "--dangerously-skip-permissions",
            "--print", prompt,
        ]
    else:
        oc_bin = shutil.which("opencode-native") or shutil.which("opencode") or "opencode-native"
        cmd = ["nice", "-n", "15", oc_bin, "run", "--model", model, "--auto", "--archived"]
        for fp in (files or []):
            cmd.extend(["--file", str(fp)])
        cmd.append(prompt)
    return run_cmd(cmd, cwd=cwd, env=env, timeout=timeout)


def run_deterministic_gate(wt: Path, changed: list, allowed: list):
    """Default-FAIL deterministic gate: scope + check_luau.sh + differential luau-lsp + visual check."""
    if not changed:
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

        # Differential luau-lsp check on modified Luau files (catches what Tycoon LSP advisory checks!)
        if shutil.which("luau-lsp") and shutil.which("rojo"):
            run_cmd(["rojo", "sourcemap", "default.project.json", "-o", "sourcemap.json"], cwd=wt, timeout=30)
            lsp_rc, lsp_out, lsp_err = run_cmd(
                ["luau-lsp", "analyze", "--sourcemap=sourcemap.json", "--settings=.vscode/settings.json"] + luau_files,
                cwd=wt,
                timeout=60,
            )
            cleanup_build_artifacts(wt)
            combined = (lsp_out + "\n" + lsp_err).strip()
            type_errs = [ln for ln in combined.splitlines() if "TypeError:" in ln or "SyntaxError:" in ln]
            if lsp_rc != 0 and type_errs:
                return False, "luau-lsp type errors in changed files:\n" + "\n".join(type_errs[:25])

    py_files = [f for f in changed if f.endswith(".py")]
    if py_files:
        rc, out, err = run_cmd(["python3", "-m", "py_compile"] + py_files, cwd=wt, timeout=30)
        if rc != 0:
            return False, f"py_compile failed:\n{(out + err)[-600:]}"

    png_files = [f for f in changed if f.endswith(".png") and (wt / (f + ".json")).exists()]
    if png_files and (wt / "tools" / "verify_visual.py").exists():
        rc, out, err = run_cmd(["python3", "tools/verify_visual.py", "cycles"] + png_files, cwd=wt, timeout=30)
        if rc != 0:
            return False, f"verify_visual.py failed:\n{(out + err)[-600:]}"

    return True, "All deterministic checks passed."


def parse_judge_json(raw: str) -> dict:
    # Extract the last JSON object containing "score"
    matches = re.findall(r"\{[^{}]*\"score\"[^{}]*\}", raw, flags=re.S)
    for cand in reversed(matches):
        try:
            obj = json.loads(cand)
            return {
                "score": float(obj.get("score", 0.0)),
                "blocking_defects": int(obj.get("blocking_defects", 1)),
                "structural": bool(obj.get("structural", False)),
                "defects": [str(d) for d in (obj.get("defects") or [])],
                "summary": str(obj.get("summary", "")).strip(),
            }
        except Exception:
            continue
    # Fallback regex if nested arrays broke simple brace regex
    start = raw.rfind("{")
    while start != -1:
        try:
            obj = json.loads(raw[start:])
            if "score" in obj:
                return {
                    "score": float(obj.get("score", 0.0)),
                    "blocking_defects": int(obj.get("blocking_defects", 1)),
                    "structural": bool(obj.get("structural", False)),
                    "defects": [str(d) for d in (obj.get("defects") or [])],
                    "summary": str(obj.get("summary", "")).strip(),
                }
        except Exception:
            pass
        start = raw.rfind("{", 0, start)
    return {
        "score": 0.0,
        "blocking_defects": 1,
        "structural": False,
        "defects": ["Judge did not emit valid JSON verdict; treating as FAIL."],
        "summary": "Unparseable judge output",
    }


def run_blind_harsh_judge(backend: str, judge_model: str, wt: Path, task: dict, changed: list, timeout: int) -> dict:
    """Fresh, neutral Blind Harsh Judge seeing ONLY spec + raw diff + rendered PNGs (never actor narrative)."""
    # Build raw diff including untracked files
    run_cmd(["git", "add", "-N", "--"] + changed, cwd=wt, timeout=15)
    _, diff_out, _ = run_cmd(["git", "diff", "origin/main", "--"] + changed, cwd=wt, timeout=20)
    run_cmd(["git", "reset", "--quiet"], cwd=wt, timeout=15)

    diff_excerpt = diff_out[:36000]
    if len(diff_out) > 36000:
        diff_excerpt += f"\n... [diff truncated at 36000 chars of {len(diff_out)} total] ..."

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
        "Respond with ONLY a single JSON object (no markdown fences around it if avoidable, no extra prose after it):\n"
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["opencode", "agy"], default="opencode")
    ap.add_argument("--lane", choices=["all", "blender", "code", "hard", "concept", "pm"], default="all")
    ap.add_argument("--model", default=None, help="Actor model (defaults by backend)")
    ap.add_argument("--judge-model", default=None, help="Blind judge model (defaults by backend/modality)")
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
        log(f"No claimable tasks in lanes={lanes}.")
        return 0

    task = claim["task"]
    tid = task["id"]
    tok = task["claim_token"]
    branch = task["branch"]
    allowed = task["allowed_paths"]
    target_score = float(task.get("target_score", 9.5))
    log(f"Claimed {tid} (lane={task['lane']}, target={target_score}, branch={branch})")

    wt = Path(tempfile.mkdtemp(prefix=f"opencode-wt-{tid}-"))
    try:
        rc, _, err = run_cmd(["git", "fetch", "origin", "main"], cwd=REPO_ROOT, timeout=30)
        if rc != 0:
            raise RuntimeError(f"git fetch failed: {err}")
        rc, _, err = run_cmd(
            ["git", "worktree", "add", "--force", "-B", branch, str(wt), "origin/main"],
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
            log(f"Released {tid} cleanly.")
            return 0

        prev_score = None
        last_defects = []
        ruled_out = []
        mode = "initial"
        final_verdict = None
        final_changed = []

        for rnd in range(1, args.max_rounds + 1):
            oracle_op({"op": "heartbeat", "task_id": tid, "claim_token": tok})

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

            # Default-FAIL Deterministic Gate
            ok_det, det_msg = run_deterministic_gate(wt, changed, allowed)
            if not ok_det:
                log(f"Round {rnd}: DETERMINISTIC GATE FAILED -> {det_msg[:200]}")
                last_defects = [det_msg]
                mode = "patch"
                continue

            # Fresh Blind Harsh Judge
            has_png = any(f.endswith(".png") for f in changed)
            if args.judge_model:
                j_model = args.judge_model
            elif args.backend == "agy":
                j_model = actor_model
            else:
                j_model = DEFAULT_VISION_JUDGE_MODEL if has_png else DEFAULT_CODE_JUDGE_MODEL

            log(f"Round {rnd}: Deterministic gate PASS. Running FRESH Blind Harsh Judge ({j_model})...")
            verdict = run_blind_harsh_judge(args.backend, j_model, wt, task, changed, args.timeout)
            score = verdict["score"]
            blocking = verdict["blocking_defects"]
            log(f"Round {rnd}: Blind Judge -> score={score}/{target_score}, blocking={blocking}, structural={verdict['structural']}")

            if score >= target_score and blocking == 0:
                final_verdict = verdict
                final_changed = changed
                break

            # Adaptive Rebuild-or-Patch decision (Protocol v2)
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

        # Commit, push, open PR, mark in_review with REAL judge score
        run_cmd(["git", "add", "--"] + final_changed, cwd=wt, timeout=30)
        rc, _, cerr = run_cmd(
            ["git", "commit", "-m", f"{args.backend} {tid}: {task['title'][:64]}"],
            cwd=wt,
            timeout=30,
        )
        if rc != 0:
            raise RuntimeError(f"git commit failed: {cerr}")
        rc, _, perr = run_cmd(["git", "push", "--force-with-lease", "origin", branch], cwd=wt, timeout=60)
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

        oracle_op({
            "op": "in_review",
            "task_id": tid,
            "pr_url": pr_url,
            "judge_score": final_verdict["score"],
            "blocking_defects": 0,
            "summary": f"Blind Judge {final_verdict['score']}/{target_score} (0 blocking): {final_verdict['summary']}",
        })
        log(f"SUCCESS: {tid} (score={final_verdict['score']}/{target_score}) -> {pr_url}")
        return 0

    except Exception as e:
        log(f"FAILED {tid}: {e}")
        try:
            oracle_op({"op": "release", "task_id": tid, "claim_token": tok, "note": f"worker retry: {str(e)[:220]}"})
        except Exception:
            pass
        return 1
    finally:
        run_cmd(["git", "worktree", "remove", "--force", str(wt)], cwd=REPO_ROOT, timeout=20)
        shutil.rmtree(wt, ignore_errors=True)
        lock_f.close()


if __name__ == "__main__":
    sys.exit(main())
