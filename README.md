# Apex Clone Tycoon

A vertical parkour and reinforcement-learning (RL) clone tycoon built for **Roblox** using **Rojo 7.8.1** and Luau. Players expand their tycoon base, unlock traversal abilities across five vertical tower tiers, and deploy autonomous RL-trained clones that run the exact same 50 Hz movement kernel as the player.

## Highlights

- **Unified 50 Hz Physics Kernel (`MotionController.luau`)**: Players and AI clones share the same fixed-timestep (`dt = 0.02s`) movement kernel, a 1:1 Luau port of `grapple-colony/src/colony_physics.hpp`.
- **5-Tier Random-Size Room Maze & Strict Upgrade Gating**: Each tier generates a non-overlapping rectangular room maze (`rw, rh` in `1..4`) with guaranteed full-maze BFS reachability and strict ability gates:
  - **T1 (`y = 24`)** — Double Jump (`jumper`)
  - **T2 (`y = 84`)** — Zero-G Dash (`dasher`)
  - **T3 (`y = 152`)** — High Leap (`leaper`)
  - **T4 (`y = 256`)** — Spring Grapple (`grappler`)
  - **T5 (`y = 404`)** — Apex / Long-Tether Grapple (`apex`)
- **Baked Neural Clone Policies**: Trained `.col1` policies in `baked/` are exported to pure Luau (`src/ReplicatedStorage/Policies/`) and executed on-server via `PolicyRunner.luau`.
- **Shared Base Launchers**: Both players and clones use `CloneJumpPad` (`LAUNCH PAD -> T1`) and `Launcher_T2..T5` cannons to launch directly to the start (`S`) of each unlocked tier.
- **Modular 3D Asset & Design Pipeline**: Procedural Blender mountain-hub and room-kit scripts (`tools/mountain_swarm_r6/`), exported `.glb` meshes (`assets/`), and economy/core-loop design models (`tools/design/`).

## Repository Layout

```text
.
├── default.project.json          # Rojo 7.8.1 project tree & Lighting defaults
├── ApexCloneTycoon.rbxl          # Built Roblox Studio place snapshot
├── AGENTS.md                     # Multi-agent / swarm workflow & invariants
├── HANDOFF.md                    # Latest verified state & Studio handoff notes
├── src/
│   ├── ReplicatedStorage/
│   │   ├── Shared/               # GameConfig, MotionController (50 Hz), PolicyRunner
│   │   ├── Policies/             # Exported RL clone policies (T1–T5)
│   │   └── Blocks/               # Modular room preset packs (T1–T5 / PackA–C)
│   ├── ServerScriptService/      # WorldGenerator, CloneDirector, CrystalManager,
│   │                             # TycoonBuilder, BasePropBuilder, Events, Quests, Saves
│   └── StarterPlayer/
│       └── StarterPlayerScripts/ # PlayerAbilities, HudController, BasePropAnimator
├── baked/                        # Trained RL policy weights (*.col1)
├── assets/
│   ├── base_meshes_mountain_r6/  # Active spiral mountain hub GLBs & renders
│   ├── center_map_meshes/        # Central sky-tower & harbor GLB
│   ├── concept_art/              # Art direction guides & Blender concept scripts
│   ├── base_meshes/              # Legacy starter base meshes
│   └── base_meshes_v2/           # Legacy v2 base meshes
└── tools/
    ├── check_luau.sh             # Full offline verification pipeline
    ├── lune_tests.luau           # Pure-Luau unit tests (GameConfig + PolicyRunner)
    ├── validate_blocks.py        # Static & runtime block pack validator
    ├── export_luau.py            # Export .col1 RL policies to Luau
    ├── maze_agent_eval.cpp       # Offline C++ maze & policy evaluator
    ├── upgrade_gate_eval.cpp     # Strict upgrade-gate parity verifier
    ├── design/                   # Core loop, progression model & economy simulator
    └── mountain_swarm_r6/        # Procedural Blender hub build scripts
```

## Quick Start

### Prerequisites
- [Rojo](https://rojo.space/) `7.8.1` + Roblox Studio with the Rojo plugin
- Optional offline tooling: `luau-lsp`, [Lune](https://lune-org.github.io/docs/), Python 3, Blender (for 3D asset regeneration), and a C++ compiler (for offline parity evaluators)

### Live Studio Development (Recommended)
Edit source files only under `src/` and `tools/`—never directly inside Roblox Studio.

```bash
rojo serve
```

Connect the Rojo plugin inside Roblox Studio to hot-sync changes under `src/` in under a second.

### Building a Place Snapshot
```bash
timeout 30 rojo build -o ApexCloneTycoon.next.rbxl
```

> **Note:** Rojo 7.8.1 ignores `LightingStyle` in `default.project.json`. After swapping `ApexCloneTycoon.rbxl`, set `Lighting.LightingStyle = Enum.LightingStyle.Realistic` in Studio Edit mode and save.

## Offline Verification

Run the full offline check suite before opening a PR:

```bash
bash tools/check_luau.sh
```

This runs:
1. `rojo sourcemap` generation
2. `luau-lsp analyze` (when installed with Roblox global types)
3. `lune run tools/lune_tests.luau` (validates `GameConfig` invariants and all 5 RL policies)
4. `python3 tools/validate_blocks.py` (validates all modular room packs across `T1`–`T5`)
5. `rojo build` sanity check

## Controls

| Action | Input |
| :--- | :--- |
| Move | `W A S D` / Mobile thumbstick |
| Jump / Double Jump | `Space` |
| Dash (T2+) | `Q` |
| Leap (T3+) | `E` |
| Grapple (T4+) | `R` / `F` |

## Contributing & Multi-Agent Workflow

`main` is protected; all changes go through feature branches (`gemini/<feature>`) and pull requests. See [`AGENTS.md`](AGENTS.md) for ownership slices, hard invariants, and swarm rules, and [`HANDOFF.md`](HANDOFF.md) for current Studio verification status.
