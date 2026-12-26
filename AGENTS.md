# Apex Clone Tycoon - Agent & Swarm Guide

Read `HANDOFF.md` before starting work. Keep coordinator context small: delegate bulky reads, log scans, and screenshot grading to subagents with concise verdicts (<400 words).

## Source of Truth & Build
- **Edit only under `src/` and `tools/`** (plus `assets/` scripts when regenerating meshes). Never edit scripts directly inside Roblox Studio.
- **Rojo version:** `7.8.1` (`default.project.json`).
- **Fast local Studio loop (preferred):** Run `rojo serve` and connect the Rojo Studio plugin once so edits under `src/` hot-sync in <1s without closing/reopening Studio.
- **Offline fast check (milliseconds):** Run `bash tools/check_luau.sh` (runs `rojo sourcemap`, `luau-lsp analyze`, `lune run tools/lune_tests.luau`, `validate_blocks.py`, and `rojo build`).
- **Build command (snapshots / CI / commits):**
  ```bash
  timeout 30 rojo build -o ApexCloneTycoon.next.rbxl
  ```
- **Studio swap (single integrator only):**
  1. Stop Play
  2. `save_place`
  3. `close_place`
  4. `mv ApexCloneTycoon.next.rbxl ApexCloneTycoon.rbxl`
  5. `list_roblox_studios`
  6. `open_place`
  7. In Edit mode set `Lighting.LightingStyle = Enum.LightingStyle.Realistic` (Rojo 7.8.1 ignores `LightingStyle` in `default.project.json`)
  8. `save_place`
  9. Start Play
- **Studio MCP quirk:** `execute_luau` runs in an isolated `_G` VM. Trigger gameplay via real `.Touched`, `ToggleBot` remote, CFrame teleports, Workspace attributes, and console logs.

## Multi-Agent & Swarm Workflow
Multiple swarms run against this repo concurrently. Follow these rules to avoid stepping on each other:

### 1. Single Writer for Studio & `ApexCloneTycoon.rbxl`
- Only **one** designated integrator/verifier agent may run `rojo build -o ApexCloneTycoon.rbxl`, open/close Studio, toggle Play, or call Studio MCP write/input tools at a time.
- Parallel worker agents should edit Luau/Python/C++ files in isolated branches/worktrees and run **offline checks only** (`rojo build -o ApexCloneTycoon.next.rbxl`, Python validators, C++ parity evals).
- Never commit `*.next.rbxl`, `*.rbxl.lock`, `__pycache__/`, `*.blend1`, or compiled binaries (`tools/maze_agent_eval`, `tools/upgrade_gate_eval`).

### 2. Clean Ownership Slices
Assign each parallel worker a non-overlapping slice so edits merge cleanly:
- **Physics & movement:** `src/ReplicatedStorage/Shared/MotionController.luau`, `src/StarterPlayer/StarterPlayerScripts/PlayerAbilities.client.luau`, `src/ServerScriptService/CloneDirector.server.luau`
- **World & maze gen:** `src/ServerScriptService/WorldGenerator.server.luau`, `src/ReplicatedStorage/Blocks/T{1..5}/`
- **Economy & tycoon base:** `src/ServerScriptService/CrystalManager.server.luau`, `src/ServerScriptService/TycoonBuilder.server.luau`, `src/ServerScriptService/BasePropBuilder.luau`, `src/StarterPlayer/StarterPlayerScripts/BasePropAnimator.client.luau`
- **HUD & client FX:** `src/StarterPlayer/StarterPlayerScripts/HudController.client.luau`
- **Gameplay systems:** `EventDirector.server.luau`, `GuardianManager.server.luau`, `QuestManager.server.luau`, `SaveManager.server.luau`, `TestBot.server.luau`
- **Shared config / policies (coordinate changes!):** `src/ReplicatedStorage/Shared/GameConfig.luau`, `src/ReplicatedStorage/Shared/PolicyRunner.luau`, `src/ReplicatedStorage/Policies/`
- **3D assets & offline tools:** `assets/`, `tools/`

### 3. Branch, Commit & Merge Discipline
- Work on short-lived task branches or git worktrees; never force-push `main`.
- Rebase or merge latest `main` before handing a branch to the integrator.
- Keep commits scoped to one logical change. Do not mix `ApexCloneTycoon.rbxl` rebuilds into pure `src/` feature commits unless you are the integrator cutting a verified build.
- **Avoid `HANDOFF.md` conflicts:** parallel workers report status back to their coordinator; only the coordinator/integrator updates `HANDOFF.md` after merging and verifying.

### 4. Handoff & Review Loops
- When grading visuals, physics parity, or regressions, spawn a **fresh, neutral subagent** with an unbiased prompt each iteration so prior context does not skew the verdict.
- Always state clearly in your handoff summary what was verified **live in Studio** vs **offline only**.

### 5. Autonomous Task Queue Workers (MCP)
When invoked as a queue worker via MCP (`claim_next_task`, `push_files`, `open_pull_request`, `update_task`):
1. Call `claim_next_task` first. If it returns `claimed: false`, stop immediately with a 1-line status and make no edits.
2. Work **only** on the auto-created `branch` returned in the claim packet, strictly inside `task.allowed_paths`, avoiding all paths in `other_active_claims`.
3. Follow `task.instructions` and verify every item in `task.acceptance_criteria` offline (you may `git clone` read-only over HTTPS for local checks).
4. Push code/text/JSON edits via `push_files` (for large binary `.glb`/`.zip` bundles >2 MB, emit a downloadable `.zip` file card instead of base64 tool arguments).
5. Open a PR into `main` via `open_pull_request`, then call `update_task(task_id, claim_token, status="in_review", pr_url=..., summary=...)`. If blocked, call `update_task(..., status="blocked", note=...)` or release with `status="ready"`.
6. **Generalized Thin-Delegator Actor-Judge Loop & 13/15 Concurrency Cap:** Follow `worker_protocol` from `claim_next_task` — stay a thin delegator, obey your task's `max_concurrent_subagents` (default `1` serial child = 2 instances total against the account-wide **13/15 swarm cap**, keeping 2 slots free for the user), spawn brand-new Actor and **blind harsh** Judge subagents every round (never reuse prior subagents or show actor narratives/`ruled_out` to judges), evolve the spec from defects (**rebuild from scratch** on structural defects, regressions, or plateau `delta < 0.5`; patch incrementally only while climbing on localized defects), and keep iterating until `target_score` is met with 0 blocking defects (no artificial round cap; only checkpoint to `status="ready"` on an actual platform/lease interruption). Report `judge_score`/`evidence`/`defects`/`ruled_out_add` via `update_task`.

## Key Paths
### Shared (`src/ReplicatedStorage/`)
- `Shared/GameConfig.luau` - Physics constants, tiers (`y=24/84/152/256/404`), economy, tech tree.
- `Shared/MotionController.luau` - Unified 50 Hz movement/physics kernel (1:1 port of `grapple-colony/src/colony_physics.hpp`) shared by both players and AI clones.
- `Shared/PolicyRunner.luau` - Luau neural-policy inference runner.
- `Policies/{jumper,dasher,leaper,grappler,apex}.luau` - Exported RL clone policies (baked from `baked/*.col1`).
- `Blocks/T{1..5}/Pack{A,B,C}.luau` - Modular room block definitions.

### Server (`src/ServerScriptService/`)
- `WorldGenerator.server.luau` - 5-tier Random-Size Room Maze generator, strict upgrade-gate rooms, `pathNodes`, `policyGoal`, `returnPadPos`, Harbor Ring, Observatory Crown.
- `CloneDirector.server.luau` - RL clones (`PolicyRunner` + `MotionController.stepTick`), floor-death cleanup, launch-pad routing.
- `CrystalManager.server.luau` - Economy, `_G.ClearRoom`, pad purchases, cannons, sends `speedMult` via `StateSyncRE` (does **not** overwrite `hum.WalkSpeed`).
- `TycoonBuilder.server.luau` - Base plot layout, `CloneJumpPad` (`LAUNCH PAD -> T1`), `Launcher_T2..T5` cannons.
- `BasePropBuilder.luau` - Base prop geometry.
- `EventDirector.server.luau`, `GuardianManager.server.luau`, `QuestManager.server.luau`, `SaveManager.server.luau`, `TestBot.server.luau` - Supporting gameplay/test systems.

### Client (`src/StarterPlayer/StarterPlayerScripts/`)
- `PlayerAbilities.client.luau` - 50 Hz `MotionController.stepTick`, `PlatformStand=true` + `MotionFacingAO`, camera-aligned input (WASD/mobile/Q dash/E leap/R-F grapple).
- `HudController.client.luau` - Minimal HUD and toast notifications.
- `BasePropAnimator.client.luau` - Client-side base prop animation.

### Offline Tools (`tools/`)
- `validate_blocks.py` - Block pack validator.
- `room_maze_gen.py`, `room_builder.py` - Offline maze/room generation helpers.
- `upgrade_gate_levels.py`, `upgrade_gate_eval.cpp` - Strict upgrade-gate verifier against `grapple-colony/src/colony_physics.hpp`.
- `maze_agent_eval.cpp`, `export_luau.py`, `parity_ref.json` - Policy export and C++ vs Luau parity checks.
- `build_base_blender.py`, `build_base_from_art.py`, `blender_mesh_helpers.py` - Blender asset pipeline (exports to `assets/`).

> Note: Some offline scripts in `tools/` contain local default paths (e.g. to the sibling `grapple-colony` repo). Override them via CLI flags where supported rather than assuming identical machine layouts.

## Verification
- **Offline (safe for parallel workers):**
  - `timeout 30 rojo build -o ApexCloneTycoon.next.rbxl`
  - `python3 tools/validate_blocks.py` (when touching `Blocks/` or maze geometry)
  - C++ vs Luau parity / `upgrade_gate_eval` (when touching physics, `MotionController.luau`, or upgrade gates)
- **Live Studio (integrator only):**
  - Test player WASD, Space double-jump, Q dash, E leap, R/F grapple, `LAUNCH PAD -> T1`, and `Launcher_T2..T5` cannons for both player and clones.
  - Confirm clones clear T1..T5 with 0 console errors, 0 Z-fighting, and 0 dead-clone leaks.

## Hard Invariants
- **Random-Size Room Maze:** `W x H` grid initialized to `-1`, non-overlapping rectangular rooms (`rw,rh` in `1..4`, area `>= 2`), exact 2 openings/room, BFS from `S` visits 100% of filled cells and reaches `E`.
- **Strict upgrade gating:** T1 Jump (`K0=0%`), T2 Dash (`K1=0%`), T3 Leap (`K2=0%`), T4 Grapple (`K3=0%`), T5 Apex/Long Tether (`K4=0%`).
- **Shared physics parity:** Player and AI clones run the same `MotionController.stepTick` kernel. Do not change global physics constants without verifying both `colony_physics.hpp` and Roblox `G=196.2` margins.
- **Launch destinations:** Clone Launch Pad (`LAUNCH PAD -> T1`) and Player/Clone Cannons (`Launcher_T2..T5`) always launch to the beginning (`S`) of that tier's maze.
- **Economy:** Primary income is clearing rooms (`ClearPad_`), not random crystal clutter or doorway freebies.
- **Quality bar:** 0 console errors, 0 Z-fighting across `ActiveTower.Geometry`, and 0 dead-clone leaks in `activeClones`.
