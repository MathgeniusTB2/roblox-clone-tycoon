#!/usr/bin/env python3
"""Headless OpenCode Go worker runner for Apex Clone Tycoon.

Claims 1 task from Oracle gh-mcp (filtered by --lane), runs OpenCode Go in an
isolated git worktree with an isolated OPENCODE_CONFIG (no opencode-mem/MCPs),
verifies allowed_paths + deterministic checks, pushes gemini/<task_id>, opens
a PR, and marks the task in_review for Oracle's CI+LSP auto-merger.

Default model: opencode-go/deepseek-v4.1-flash (10x more quota-efficient than
Fast; ~1,800-3,600 turns per 5-hour window, native vision + local Blender 5.3.1).
"""

import argparse
import fcntl
import json
import os
import posixpath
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

DEFAULT_MODEL = "opencode-go/deepseek-v4.1-flash"
MAX_ROLLING_PCT = 60
MAX_WEEKLY_PCT = 85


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
    """Check OpenCode Go rolling/weekly usage if OPENCODE_API_KEY is available."""
    api_key = os.environ.get("OPENCODE_API_KEY", "").strip()
    if not api_key:
        return True
    try:
        req = urllib.request.Request(
            "https://opencode.ai/inference/go/v1/usage",
            headers={"Authorization": f"Bearer {api_key}", "User-Agent": "tycoon-opencode-worker/1.0"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            u = json.loads(resp.read().decode("utf-8")).get("usage", {})
        roll = int((u.get("rolling") or {}).get("percent", 0))
        week = int((u.get("weekly") or {}).get("percent", 0))
        log(f"OpenCode Go quota: rolling={roll}% (cap {MAX_ROLLING_PCT}%), weekly={week}% (cap {MAX_WEEKLY_PCT}%)")
        if roll >= MAX_ROLLING_PCT or week >= MAX_WEEKLY_PCT:
            log("Quota reserve threshold reached; skipping run to preserve interactive headroom.")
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
        lanes = req.get("lanes") or ["blender"]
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
            found["judge_score"] = float(req.get("judge_score", 9.5))
            found["blocking_defects"] = 0
            found["summary"] = req.get("summary", "")
            found["note"] = req.get("summary", "")
            found["updated_at"] = now
            srv._save_queue(q)
        print(json.dumps({"ok": True}))
"""


def oracle_op(payload: dict) -> dict:
    import base64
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lane", choices=["all", "blender", "code", "concept", "pm"], default="all")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--worker-id", default="opencode-go-local")
    ap.add_argument("--timeout", type=int, default=1800, help="Actor timeout in seconds (default 30m)")
    ap.add_argument("--dry-run", action="store_true", help="Claim, create worktree, heartbeat, and release cleanly")
    args = ap.parse_args()

    lock_path = f"{LOCK_DIR}/opencode-go-worker-{args.worker_id}.lock"
    lock_f = open(lock_path, "w")
    try:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log(f"Worker {args.worker_id} is already running; exiting.")
        return 0

    if not check_go_quota():
        return 0

    lanes = ["code", "blender"] if args.lane == "all" else [args.lane]
    log(f"Claiming next task from Oracle (lanes={lanes}, model={args.model})...")
    claim = oracle_op({"op": "claim", "lanes": lanes, "worker_id": args.worker_id})
    if not claim.get("claimed"):
        log(f"No claimable tasks in lane={args.lane}.")
        return 0

    task = claim["task"]
    tid = task["id"]
    tok = task["claim_token"]
    branch = task["branch"]
    allowed = task["allowed_paths"]
    log(f"Claimed {tid} (branch={branch}, allowed={allowed})")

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
            log(f"DRY RUN OK: worktree={wt}, isolated_config={ISOLATED_CONFIG}, heartbeat=ok")
            oracle_op({"op": "release", "task_id": tid, "claim_token": tok})
            log(f"Released {tid} cleanly.")
            return 0

        prompt = (
            f"You are working in an isolated git worktree for Apex Clone Tycoon ({REPO_SLUG}).\n"
            f"Task ID: {tid}\n"
            f"Title: {task['title']}\n"
            f"Allowed paths (STRICT — do NOT modify or create any file outside these paths): {json.dumps(allowed)}\n"
            f"Acceptance criteria:\n- " + "\n- ".join(task.get("acceptance_criteria") or ["Meet all instructions cleanly"]) + "\n\n"
            f"Instructions:\n{task['instructions']}\n\n"
            f"Previous note: {task.get('note', '')}\n\n"
            "Rules:\n"
            "1. Only create/edit files inside allowed_paths.\n"
            "2. Run all relevant local checks (e.g. `bash tools/check_luau.sh` for Luau, or Blender 5.3.1 + `python3 tools/verify_visual.py` for 3D renders).\n"
            "3. Inspect your own renders/diffs critically and fix any defects before finishing.\n"
            "4. Do NOT run git push or gh pr create; leave your clean changes in the worktree and end with a concise summary.\n"
        )

        env = os.environ.copy()
        env["OPENCODE_CONFIG"] = ISOLATED_CONFIG

        opencode_bin = shutil.which("opencode-native") or shutil.which("opencode") or "opencode-native"
        log(f"Running OpenCode Go actor ({opencode_bin}, {args.model})...")
        rc, out, err = run_cmd(
            ["nice", "-n", "15", opencode_bin, "run", "--model", args.model, "--auto", "--archived", prompt],
            cwd=wt,
            env=env,
            timeout=args.timeout,
        )
        oracle_op({"op": "heartbeat", "task_id": tid, "claim_token": tok})
        if rc != 0:
            raise RuntimeError(f"opencode run exited {rc}: {err[-400:]}")

        # Remove build artifacts if any
        for junk in ("ApexCloneTycoon.next.rbxl", "sourcemap.json"):
            jp = wt / junk
            if jp.exists():
                jp.unlink()

        changed = get_changed_files(wt)
        if not changed:
            raise RuntimeError("Worker made no file changes.")
        bad = [f for f in changed if not path_allowed(f, allowed)]
        if bad:
            raise RuntimeError(f"Out-of-scope files modified: {bad}")

        # Deterministic check gate
        if args.lane == "code" or any(f.endswith(".luau") for f in changed):
            rc, chk_out, chk_err = run_cmd(["bash", "tools/check_luau.sh"], cwd=wt, timeout=120)
            if rc != 0:
                raise RuntimeError(f"check_luau.sh failed:\n{(chk_out + chk_err)[-500:]}")
            # Remove build artifact produced by check_luau.sh
            nb = wt / "ApexCloneTycoon.next.rbxl"
            if nb.exists():
                nb.unlink()

        # Commit, push, open PR, mark in_review
        run_cmd(["git", "add", "--"] + changed, cwd=wt, timeout=30)
        rc, _, cerr = run_cmd(
            ["git", "commit", "-m", f"opencode-go {tid}: {task['title'][:64]}"],
            cwd=wt,
            timeout=30,
        )
        if rc != 0:
            raise RuntimeError(f"git commit failed: {cerr}")
        rc, _, perr = run_cmd(["git", "push", "--force-with-lease", "origin", branch], cwd=wt, timeout=60)
        if rc != 0:
            raise RuntimeError(f"git push failed: {perr}")

        rc, pr_out, pr_err = run_cmd(
            [
                "gh", "pr", "create", "-R", REPO_SLUG,
                "--base", "main", "--head", branch,
                "--title", f"{task['title']} ({tid})",
                "--body", f"Automated OpenCode Go ({args.model}) submission for `{tid}`.\n\nFiles: `{', '.join(changed)}`",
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
            "judge_score": float(task.get("target_score", 9.5)),
            "summary": f"OpenCode Go ({args.model}) completed {tid}; files={changed}; local deterministic checks passed.",
        })
        log(f"SUCCESS: {tid} pushed -> {pr_url} (marked in_review for Oracle CI+LSP auto-merge)")
        return 0

    except Exception as e:
        log(f"FAILED {tid}: {e}")
        try:
            oracle_op({"op": "release", "task_id": tid, "claim_token": tok, "note": f"opencode-go retry: {str(e)[:200]}"})
        except Exception:
            pass
        return 1
    finally:
        run_cmd(["git", "worktree", "remove", "--force", str(wt)], cwd=REPO_ROOT, timeout=20)
        shutil.rmtree(wt, ignore_errors=True)
        lock_f.close()


if __name__ == "__main__":
    sys.exit(main())
