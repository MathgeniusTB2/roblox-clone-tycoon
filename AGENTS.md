# Apex Clone Tycoon - Agent Instructions

Read `HANDOFF.md` before editing anything. Keep main-chat context small: delegate bulky reads, log scans, and screenshot grading to subagents and ask for concise verdicts (<400 words).

## Source of Truth & Build
- Edit files under `src/` and `tools/`, never inside Studio directly.
- Build command: `cd /home/james/Documents/Code/roblox-clone-tycoon && timeout 30 rojo build -o ApexCloneTycoon.next.rbxl`
- Swap into Studio: stop Play -> `save_place` -> `close_place` -> `mv ApexCloneTycoon.next.rbxl ApexCloneTycoon.rbxl` -> `list_roblox_studios` -> `open_place` -> set `Lighting.LightingStyle = Enum.LightingStyle.Realistic` in Edit mode -> `save_place` -> Play.
- Note: Rojo 7.8.1 ignores `LightingStyle` in `default.project.json`, so always apply it in Edit mode.
- Note: MCP `execute_luau` uses an isolated `_G` VM; trigger gameplay via real `.Touched`, `ToggleBot` remote, CFrame teleports, Workspace attributes, and console logs.

## Key Paths
- `src/ServerScriptService/WorldGenerator.server.luau` - 5-tier Random-Size Room Maze generator, strict upgrade-gate rooms, `pathNodes`, Harbor Ring, Observatory Crown.
- `src/ServerScriptService/CloneDirector.server.luau` - RL clones (`PolicyRunner`), room `pathNodes` traversal, floor-death cleanup.
- `src/ServerScriptService/CrystalManager.server.luau` - Economy, `_G.ClearRoom`, pad purchases, cannons, player `WalkSpeed`.
- `src/StarterPlayer/StarterPlayerScripts/PlayerAbilities.client.luau` - Player movement (coyote, double-jump, zero-g dash, auto-arc leap, cone-assist grapple).
- `src/ReplicatedStorage/Shared/GameConfig.luau` - Physics, tiers (`y=24/84/152/256/404`), economy, tech tree.
- `tools/upgrade_gate_levels.py`, `tools/upgrade_gate_eval.cpp` - Strict upgrade-gate verifier against `grapple-colony/src/colony_physics.hpp`.

## Hard Invariants
- Random-Size Room Maze: `W x H` grid initialized to `-1`, non-overlapping rectangular rooms (`rw,rh` in `1..4`, area `>= 2`), exact 2 openings/room, BFS from `S` visits 100% of filled cells and reaches `E`.
- Strict upgrade gating: T1 Jump (K0=0%), T2 Dash (K1=0%), T3 Leap (K2=0%), T4 Grapple (K3=0%), T5 Apex/Long Tether (K4=0%).
- Clone Launch Pad and Player Cannons always launch to the beginning (`S`) of that tier's maze.
- Primary income is clearing rooms (`ClearPad_`), not random crystal clutter or doorway freebies.
- Maintain 0 console errors, 0 Z-fighting across `ActiveTower.Geometry`, and zero dead-clone leaks in `activeClones`.
- Do not change global physics without verifying both `colony_physics.hpp` and Roblox `G=196.2` margins.
