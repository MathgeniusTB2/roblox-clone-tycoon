# HANDOFF - Apex Clone Tycoon

## Current Goal
Player and AI clones now share the exact same movement and physics kernel (`MotionController.stepTick`, 1:1 port of `grapple-colony/src/colony_physics.hpp`). Next phase: live Player input sanity check after Studio reconnects, then visual polish toward 10/10 from the neutral judge.

## Verified State (2026-12-24)
- `ApexCloneTycoon.rbxl` rebuilt cleanly (594 KB) with unified `MotionController.luau` and shared cannons/launch pads.
- Cannons & hub launch pad now work identically for BOTH players and AI clones: `Launcher_T2..T5` fire clones via `_G.LaunchCloneToTier` (same `clamp(dist/250, 1.0, 2.9)` arc duration & maze start `S`), clones route to their matching unlocked `Launcher_T{n}` before falling back to `CloneJumpPad`, and `CloneJumpPad` (`LAUNCH PAD -> T1`) now launches players to T1 `S` too.
- **Offline C++ vs Luau parity (70 ticks):** run, turnaround, friction, jump, double-jump, zero-g dash (incl. pre-halve final tick step), leap, spring grapple, grapple-reset-leap, and dash-cancel match `colony_physics.hpp` to `< 0.001m` and `< 0.001 m/s` on ticks `0..66`. Tick 67 diverged only where the test harness omitted solid AABB collision against the anchor box underside (handled by Roblox physics in-game).
- **Live Studio parity (before server restart):**
  - `MotionController.stepTick` Player (`feetOffsetStuds=3.0`) vs Clone (`1.5`): `maxVelErr=0.000000 m/s`.
  - Player Client setup: `PlatformStand=true`, `AutoRotate=false`, `MotionAntiGrav=true (Fy=2731.4, mass=13.92, g=196.2)`, `MotionFacingAO=true`, `y0=151.17` flush on `Base_1` Spawn.
  - Pure RL `stagger4x` test (35s, zero fake room-crossing arcs, 0 console errors/warnings, 0 leaks): `P1_You` T2 `$=0->647` `gems=2`, `Low_T2` `$=0->422` `gems=5`, `Mid_T3` `$=0->5187` `gems=4` (`Y=[3..207]`), `Vet_T5` `$=0->76058` `gems=44` (`Y=[150..635]`, `grap=1..2`).
- Note: server restart stopped Vinegar and disconnected Roblox Studio MCP, so the two final `MotionController.luau` fixes (raycast-gated wall-sync + post-step `updateGround` + `moveVel`) are verified via offline C++ parity and `rojo build`, NOT yet re-tested live inside Studio.

## Changed Files (this turn)
- `src/ReplicatedStorage/Shared/GameConfig.luau` (`GRAPPLE_DIST=22.0`, `GRAPPLE_ACCEL=11.0`)
- `src/ReplicatedStorage/Shared/MotionController.luau` (full 1:1 `colony_physics.hpp` port, `ensureAntiGravity`/`setAntiGravity`, `MOVE_TURNAROUND`/`MOVE_FRICTION`, `checkForGround`/`gravityEnabled`, raycast-gated wall-sync, post-step `updateGround`, `moveVel` pre-dash-end step)
- `src/StarterPlayer/StarterPlayerScripts/PlayerAbilities.client.luau` (50 Hz fixed-tick `MotionController.stepTick`, `PlatformStand=true` + `MotionFacingAO`, camera-aligned yaw/pitch, WASD/mobile/Q/E/R/F)
- `src/ServerScriptService/CloneDirector.server.luau` (50 Hz fixed-tick `PolicyRunner:infer` + `MotionController.stepTick`, removed fake room-crossing arcs; pad arcs used only on `CloneJumpPad`/`GateReturn_`)
- `src/ServerScriptService/CrystalManager.server.luau` (stopped overwriting `hum.WalkSpeed`; sends `speedMult` in `StateSyncRE`)
- `src/ServerScriptService/WorldGenerator.server.luau` (exports `policyGoal` and `returnPadPos` per room)
- `src/ServerScriptService/TycoonBuilder.server.luau` (`CloneJumpPad` now launches players to T1 `S`, label `LAUNCH PAD -> T1`)

## Pending / Exact Next Step
1. Re-open `ApexCloneTycoon.rbxl` in Studio (`LightingStyle.Realistic` + save), start Play, and manually test player WASD, Space double-jump, Q dash, E leap, R/F grapple, `LAUNCH PAD -> T1`, and `Launcher_T2..T5` cannons for both player and clones (plus verify clones still clear T1..T5 with 0 errors and `ZFight=0`). Note: `PlatformStand=true` pauses default Roblox `Animate` walk/idle animations if desired to polish later.
2. Address the 5 neutral visual judge defects (4.5/10): structural brackets tying tiers to the 4 corner pillars, diegetic pad arrows/icons + thicker T5 cables, cleaner `HarborPromenade`/island undersides/pillar bases, hero & hub framing + horizon haze, and switch clone-clear toast text from raw `roomId` to `bm.name`. Re-run fresh neutral judge until 10/10.
