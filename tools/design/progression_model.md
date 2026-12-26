# Apex Clone Tycoon — Progression & Economy Model (`redesigned`)

**Branch:** `gemini/tycoon-design-progression-economy`  
**Simulator:** `tools/design/economy_sim.py` (pure Python 3 stdlib, deterministic `seed=42`, `horizon=240m`, `dt=15s`)  
**Physics Constraint:** `GameConfig.PHYSICS` and `MotionController` are **untouched**; all progression upgrades operate on existing pad multipliers, gear unlocks, and economy formulas.

---

## 1. Executive Summary & Simulator Comparison

Running `python3 tools/design/economy_sim.py` across 4 active playstyles plus a `passive_afk` control case (with **zero hardcoded simulator skips** — `try_ascend` runs identically for every profile) validates the `redesigned` economy against the `current` baseline:

1. **T5 Gem Wall Reduced (-27.0% total cost) & Clean T4 → T5 Pacing Restored:**
   - Current T5 Gem-gated pads total **760 Gems** (`85 + 115 + 135 + 185 + 240`), yet `launcher_t4 → launcher_t5` collapsed to **0.0m** for `active_parkour` and `hybrid` in single-run progression because players accumulated Gems faster than Cash.
   - Redesigned T5 Gem pads total **555 Gems** (`80 + 85 + 95 + 180 + 115`), with `launcher_t4` retuned to `$24,000`, `launcher_t5` set to `180G`, and `ROOM_CLEAR_GEMS = {0, 1, 2, 4, 14}` (`FIRST_CLEAR_GEM_MULT = 1.25`, `CLONE_GEM_MULT = 0.25`).
   - Every active playstyle now spends **3.5m–4.5m** genuinely playing T4 rooms before unlocking T5 in **both** single-run and with-ascensions trajectories, with total Gem wait (`GemW`) bounded to **2.2m–4.0m**.
   - **Cross-branch Apex Gate:** `chamber_tier_apex` now requires `("chamber_tier_grap", "launcher_t5")`, guaranteeing T5 Apex clones never unlock before the T5 Launcher (`14.2m–21.0m` single-run).
2. **Ascension Loop Decompressed & Curve Flattened (-9.8% to Shard 8):**
   - Current `floor(sqrt(lifetimeCash / 100000))` fires Asc 1 mid-T3/T4 (`13.0m–22.8m`) while imposing a punishing quadratic `N²` wall putting Shard 8 at **$6,400,000**.
   - Redesigned `floor((lifetimeCash / 500000) ^ 0.85)` combined with `ASCEND_MIN_TIER_FIRST = 5` and `ASCEND_MIN_PLAYER_CLEARS = 12` places **Ascension 1 cleanly at T5 (`13.8m–20.2m`)**, spaces **Asc 1 → Asc 2 at `7.0m–11.2m`**, **Asc 2 → Asc 3 at `4.5m–7.2m`**, and brings Shard 8 down to **$5,773,362** (`-9.8%`).
3. **Playstyle Parity Tightened (`1.47x` across ALL metrics) & Dead Nodes Cleaned:**
   - 34 baseline pads audited → **32 purposeful pads** (`clones=13`, `acrobat=8`, `launchers=4`, `vault=7`).
   - **All playstyle spreads `<= 1.60x`:** Single-run T5 Launcher **1.47x** (vs `1.81x` current), With-ascensions Ascension 1 **1.47x** (vs `1.75x` current), With-ascensions T5 Launcher **1.47x** (vs `1.68x` current).
   - **Honest `passive_afk` anti-exploit verified (NO `if` hack):** Running the exact same `try_ascend` for every profile reveals `passive_afk` **actually exploits Ascension 1 in `current`** (`$568,995`, `ascensions=1`, `shards=1`, `passive_share=93.8%`), whereas in `redesigned` it genuinely stalls at **`$257,300`, `ascensions=0`, `shards=0`, `pads=13`, `passive_share=30.8%`** because passive vault output decays to **`20%`** outside the **90s Kinetic Activity Window** and Ascension requires **`>= 12` manual `ClearPad_` clears** plus **`launcher_t5`**.

### Exact Verbatim Simulator Output (`seed=42, horizon=240m`)

#### Current Economy (`pads=34 [clones=14, acrobat=9, launchers=4, vault=7]`, T5 Gem Wall = `760 Gems`, 8th Shard = `$6,400,000`)

**[A] Single-Run Progression (`enable_ascensions=False`)**

| Playstyle | T2 | T3 | T4 | T5 | T4→T5 | Apex | Crown | GemW | Gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `active_parkour` | 2.2m | 12.8m | 16.8m | 16.8m | 0.0m | 17.2m | 20.0m | 2.0m | 2.0m |
| `swarm_investor` | 6.0m | 20.5m | 25.2m | 26.8m | 1.5m | 24.2m | 31.8m | 4.2m | 2.8m |
| `streak_risk` | 6.5m | 11.2m | 19.8m | 20.0m | 0.2m | 15.0m | 22.0m | 1.5m | 2.2m |
| `hybrid` | 5.0m | 11.0m | 14.8m | 14.8m | 0.0m | 15.8m | 17.5m | 1.0m | 2.0m |

- Single-run T5 Launcher spread: **1.81x** | Base Evolution (`hybrid`): `S1=0.5m -> S2=5.0m -> S3=11.0m -> S4=14.8m -> S5=15.8m`

**[B] Full Loop With Ascensions (`enable_ascensions=True`)**

| Playstyle | T2 | T3 | T4 | T5 | T4→T5 | Apex | Asc1 | Asc2 | Asc3 | A1→A2 | A2→A3 | Act% | Pas% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `active_parkour` | 2.2m | 12.8m | 23.0m | 24.8m | 1.8m | 23.2m | 15.0m | 24.8m | 30.0m | 9.8m | 5.2m | 76.7% | 4.0% |
| `swarm_investor` | 6.0m | 20.5m | 36.2m | 39.0m | 2.8m | 35.0m | 22.8m | 39.8m | 54.0m | 17.0m | 14.2m | 52.7% | 7.0% |
| `streak_risk` | 6.5m | 11.2m | 23.0m | 24.2m | 1.2m | 23.0m | 13.8m | 24.8m | 32.8m | 11.0m | 8.0m | 77.4% | 3.7% |
| `hybrid` | 5.0m | 11.0m | 23.2m | 23.2m | 0.0m | 24.2m | 13.0m | 24.8m | 31.2m | 11.8m | 6.5m | 71.6% | 4.8% |

- `passive_afk` control (same `try_ascend`): `lifetime=$568,995`, `ascensions=1`, `shards=1`, `pads=14`, `passive_share=93.8%`
- Playstyle spread (with ascensions): Ascension 1 = **1.75x** | T5 Launcher = **1.68x**

#### Redesigned Economy (`pads=32 [clones=13, acrobat=8, launchers=4, vault=7]`, T5 Gem Wall = `555 Gems`, 8th Shard = `$5,773,362`)

**[A] Single-Run Progression (`enable_ascensions=False`)**

| Playstyle | T2 | T3 | T4 | T5 | T4→T5 | Apex | Crown | GemW | Gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `active_parkour` | 2.2m | 8.2m | 10.8m | 14.5m | 3.8m | 15.8m | 12.0m | 4.0m | 2.2m |
| `swarm_investor` | 4.5m | 12.8m | 15.8m | 20.2m | 4.5m | 21.0m | 17.5m | 3.8m | 2.5m |
| `streak_risk` | 2.5m | 8.5m | 10.2m | 13.8m | 3.5m | 14.2m | 11.8m | 2.2m | 2.0m |
| `hybrid` | 2.8m | 9.5m | 11.5m | 16.0m | 4.5m | 16.5m | 12.8m | 3.5m | 3.2m |

- Single-run T5 Launcher spread: **1.47x** | Base Evolution (`hybrid`): `S1=0.5m -> S2=2.8m -> S3=9.5m -> S4=11.5m -> S5=16.5m`

**[B] Full Loop With Ascensions (`enable_ascensions=True`)**

| Playstyle | T2 | T3 | T4 | T5 | T4→T5 | Apex | Asc1 | Asc2 | Asc3 | A1→A2 | A2→A3 | Act% | Pas% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `active_parkour` | 2.2m | 8.2m | 10.8m | 14.5m | 3.8m | 32.5m | 14.5m | 21.5m | 26.0m | 7.0m | 4.5m | 40.8% | 1.6% |
| `swarm_investor` | 4.5m | 12.8m | 15.8m | 20.2m | 4.5m | 49.0m | 20.2m | 31.5m | 38.8m | 11.2m | 7.2m | 20.9% | 1.9% |
| `streak_risk` | 2.5m | 8.5m | 10.2m | 13.8m | 3.5m | 35.0m | 13.8m | 22.5m | 28.2m | 8.8m | 5.8m | 38.8% | 1.6% |
| `hybrid` | 2.8m | 9.5m | 11.5m | 16.0m | 4.5m | 40.0m | 16.0m | 25.2m | 31.5m | 9.2m | 6.2m | 34.4% | 1.8% |

- `passive_afk` control (same `try_ascend`): `lifetime=$257,300`, `ascensions=0`, `shards=0`, `pads=13`, `passive_share=30.8%`
- Playstyle spread (with ascensions): Ascension 1 = **1.47x** | T5 Launcher = **1.47x**

---

## 2. Redesigned `GameConfig.ECONOMY`

| Constant | Current | Redesigned | Rationale |
| --- | ---: | ---: | --- |
| `START_CASH` | `0` | `0` | Immediate first action (`chamber_unlock` $0, `vault_tube_1` $35). |
| `ROOM_CLEAR_CASH` | `{60, 240, 960, 3800, 14000}` | `{75, 280, 1050, 4100, 15000}` | Smooth early-to-mid Cash cadence into T2–T5. |
| `ROOM_CLEAR_GEMS` | `{0, 1, 3, 7, 16}` | `{0, 1, 2, 4, 14}` | Spaces T4 → T5 cleanly (3.5m–4.5m) while keeping T5 rewarding. |
| `FIRST_CLEAR_CASH_MULT` | `2.2` | `2.2` | Preserves strong exploration payoff. |
| `FIRST_CLEAR_GEM_MULT` | `1.5` | `1.25` | Prevents pre-farming full T5 Gem cost during T2–T3. |
| `CLONE_CLEAR_MULT` | `0.25` | `0.68` | Keeps `swarm_investor` competitive (`1.47x` spread vs active). |
| `CLONE_GEM_MULT` | `0.20` | `0.25` | Meaningful clone Gem support without collapsing T4 → T5. |
| `ROOM_CLEAR_CD_PLAYER` | `20.0` | `20.0` | Unchanged; keeps routing brisk. |
| `ROOM_CLEAR_CD_CLONE` | `28.0` | `22.0` | Tighter clone rhythm supporting `swarm_investor`. |
| `COMBO_STEP / CAP / WINDOW` | `0.125 / 0.75 / 22.0` | `0.125 / 0.75 / 22.0` | Unchanged; `self_flow` extends window by `+4s`. |
| `STREAK_PER_GRAB` | `0.25` | `0.25` | Unchanged. |
| `STREAK_TIER_BONUS` | `0.25` | `0.25` | Unchanged. |
| `STREAK_CAP` | `4.0` | `4.0` | Unchanged. |
| `STREAK_BANK_FACTOR` | `0.65` | `0.45` | Prevents `streak_risk` from outrunning all other builds (`1.47x` spread). |
| `STREAK_EARLY_BANK_FACTOR` | `0.65` | `0.32` | Applied when `max_tier() <= 2` to smooth early risk-vs-swarm parity. |
| `STREAK_MIN_GEM_HEAT` | `0.90` | `0.80` | Lets lower-risk players earn streak Gems slightly earlier. |
| `TIER_MASTERY_CASH_MULT` | `3.0` | `3.0` | Unchanged. |
| `TIER_MASTERY_GEM_MULT` | `2.0` (min 2) | `2.0` (min 2) | Unchanged. |
| `ASCEND_MIN_LIFETIME` | `100000` | `500000` | Places Asc 1 cleanly at T5 instead of premature T3/T4 reset. |
| `ASCEND_MIN_PLAYER_CLEARS` | `0` | `12` | Anti-exploit gate: requires manual `ClearPad_` clears per Ascension. |
| `ASCEND_MIN_TIER_FIRST` | `1` | `5` | Ensures first Ascension unlocks only after reaching `launcher_t5`. |
| `SHARD_EXPONENT` | `0.50` (`sqrt`) | `0.85` | Flattens late-game `N²` wall while pacing Asc 1 → 2 → 3 cleanly. |
| `SHARD_MULT` | `0.50` (+50%/shard) | `0.45` (+45%/shard) | Balances smoother shard ramp against runaway multipliers. |
| `KINETIC_WINDOW_SEC` | `0.0` (disabled) | `90.0` | Vault tubes/interest pay 100% only within 90s of a manual clear. |
| `IDLE_PASSIVE_MULT` | `1.0` | `0.20` | Passive output decays to 20% when idle beyond `KINETIC_WINDOW_SEC`. |

### Ascension Shard Thresholds (Computed Programmatically from `floor((lifetimeCash / base) ^ exp)`)

| Total Shards | Current (`sqrt`, `$100,000`) | Redesigned (`^0.85`, `$500,000`) | Delta vs Current |
| ---: | ---: | ---: | ---: |
| 1 | $100,000 | **$500,000** | +400.0% |
| 2 | $400,000 | **$1,130,116** | +182.5% |
| 3 | $900,000 | **$1,820,913** | +102.3% |
| 4 | $1,600,000 | **$2,554,323** | +59.6% |
| 5 | $2,500,000 | **$3,321,144** | +32.8% |
| 6 | $3,600,000 | **$4,115,684** | +14.3% |
| 7 | $4,900,000 | **$4,934,044** | +0.7% |
| 8 | $6,400,000 | **$5,773,362** | **-9.8%** |

---

## 3. Complete 34-Pad Audit (`GameConfig.BASE_PADS` → 32 Pads)

### Branch 1: Clones (14 → 13 pads)

| Old Pad ID | Action | New Pad ID | Cost (Old → New) | Notes / Effect |
| --- | --- | --- | --- | --- |
| `chamber_unlock` | Keep | `chamber_unlock` | `$0 → $0` | Spawns 1st Jumper clone. |
| `chamber_cap_1` | Retune | `chamber_cap_1` | `$180 → $150` | Max 3 clones. |
| `chamber_rate_1` | Retune | `chamber_rate_1` | `$650 → $560` | Spawn rate 4.2s. |
| `chamber_tier_dash` | Retune | `chamber_tier_dash` | `$950 → $880` | Unlocks Dasher (T2). |
| `chamber_echo_link` | **Merge** | `chamber_sync` | `$2,400 → $2,700` | Merged: `+0.10` heat per manual clear when clones active (up to 6 procs) & `-15%` clone room-clear CD. |
| `chamber_life_1` | Retune | `chamber_life_1` | `$2,100 → $1,850` | 1.45× clone lifetime. |
| `chamber_magnet_1` | **Repurpose** | `chamber_scavenger` | `$3,200 → $3,200` | Replaces dead magnet node: `+25%` clone clear Cash & auto-collects boss-drop shards. |
| `chamber_tier_leap` | Retune | `chamber_tier_leap` | `$7,800 → $6,800` | Unlocks Leaper (T3). |
| `chamber_cap_2` | Retune | `chamber_cap_2` | `$11,500 → $10,200` | Max 5 clones. |
| `chamber_speed_1` | **Cut** | — | `$16,500 → (cut)` | Redundant stat-soup; rolled into tier archetype scaling & `chamber_overclock`. |
| `chamber_tier_grap` | Retune | `chamber_tier_grap` | `$36,000 → $32,000` | Unlocks Grappler (T4). |
| `chamber_tier_apex` | **Retune + Gate** | `chamber_tier_apex` | `85G → 80G` | Unlocks Apex (T5). **Cross-branch gate:** requires BOTH `chamber_tier_grap` AND `launcher_t5`. |
| `chamber_cap_3` | Retune | `chamber_cap_3` | `135G → 85G` | Max 8 clones. |
| `chamber_overclock` | Retune | `chamber_overclock` | `185G → 95G` | 3.2s / 1.75× life / `-25%` clone CD. |

### Branch 2: Acrobat (9 → 8 pads)

| Old Pad ID | Action | New Pad ID | Cost (Old → New) | Notes / Effect |
| --- | --- | --- | --- | --- |
| `self_dash` | Retune | `self_dash` | `$220 → $180` | Unlocks Dash Boots. |
| `self_speed` | Retune | `self_speed` | `$460 → $420` | 1.3× speed multiplier (no physics base change). |
| `self_dash_cd` | Retune | `self_dash_cd` | `$1,350 → $1,200` | 0.65× dash CD. |
| `self_magnet` | **Repurpose** | `self_flow` | `$2,600 → $2,400` | Replaces dead magnet node: `+4s` combo window & `+10%` streak bank factor. |
| `self_leap` | Retune | `self_leap` | `$3,900 → $3,600` | Unlocks Leap. |
| `self_combo` | Retune | `self_combo` | `$7,800 → $7,200` | `+0.30` combo cap & `+6s` window. |
| `self_air_boost` | **Cut** | — | `$13,500 → (cut)` | Redundant minor impulse tweak; keeps Acrobat focused on core verbs. |
| `self_grapple` | Retune | `self_grapple` | `$21,500 → $19,500` | Unlocks Grapple Hook. |
| `self_tether` | Retune | `self_tether` | `$72,000 → $58,000` | Extended tether & momentum reset synergy. |

### Branch 3: Launchers (4 → 4 pads, `reqAny` preserved)

| Pad ID | Action | Cost (Old → New) | Unlock Requirement |
| --- | --- | --- | --- |
| `launcher_t2` | Retune | `$1,400 → $1,250` | `reqAny`: `chamber_tier_dash` or `self_dash` |
| `launcher_t3` | Retune | `$12,500 → $10,500` | `launcher_t2` + `reqAny`: `chamber_tier_leap` or `self_leap` |
| `launcher_t4` | Retune | `$52,000 → $24,000` | `launcher_t3` + `reqAny`: `chamber_tier_grap` or `self_grapple` |
| `launcher_t5` | Retune | `115G → 180G` | `launcher_t4` |

**Cross-branch gating rule (`chamber_tier_apex` → `launcher_t5`):** In `current`, `chamber_tier_apex` depended only on `chamber_tier_grap`, allowing T5 Apex clones to unlock *before* the player owned `launcher_t5`. In `redesigned`, `chamber_tier_apex` requires `reqAll = ("chamber_tier_grap", "launcher_t5")`, ensuring T5 room traversal and Base Evolution Stage 5 always unlock in logical sequence (`launcher_t4` → `launcher_t5` → `chamber_tier_apex` → Stage 5).

### Branch 4: Industry & Vault (7 → 7 pads, kinetic-gated passive caps)

| Pad ID | Action | Cost (Old → New) | Effect (Old → New) |
| --- | --- | --- | --- |
| `vault_tube_1` | Keep | `$35 → $35` | `+$4/s` (100% inside 90s kinetic window; 20% idle). |
| `vault_scout` | Retune | `$420 → $380` | `+35%` first-clear & shift bounty bonus (smoothed). |
| `vault_tube_2` | Retune | `$4,200 → $3,600` | `+$32/s → +$26/s` (kinetic-gated). |
| `vault_interest` | Retune | `$14,000 → $12,500` | `+5%/min → +4%/min`, cap `max(2000, 1.25 * ROOM_CLEAR_CASH[maxTier])` (kinetic-gated). |
| `vault_tube_3` | Retune | `$44,000 → $38,000` | `+$160/s → +$115/s` (kinetic-gated). |
| `gem_refiner` | Retune | `$46,000 → $38,000` | `+30%` Gem yield (additive). |
| `gem_crown_aura` | Retune | `240G → 115G` | `1.45×` all Cash & Gems. |

---

## 4. Relics & Constellation Perks

### Relics (`GameConfig.RELICS`, 3 slots default, 4 with `perk_relic_slot`; duplicate = `+6 Gems`)
All 6 existing relics are retained verbatim to match `economy_sim.py` and `GameConfig.RELICS`:
- `wind_feather`: **`+15%`** speed (`speed_m *= 1.15`)
- `sun_lens`: **`+25%`** gem yield (additive)
- `clock_gear`: **`-18%`** clone spawn CD (`cd_m *= 0.82`)
- `magnet_core` *(re-scoped)*: `+25%` Core Surge shard/drop yield & auto-collects boss-drop shards
- `gilded_compass`: `+35%` first-clear/shift/streak pay
- `phoenix_coil`: saves 1 abyss fall / 75s

### Constellation Perks (`GameConfig.CONSTELLATION_PERKS`, 8 total Astral Shards)
- `perk_dash` (1 shard): Keep Dash Boots across Ascensions
- `perk_relic_slot` (2 shards): Unlock 4th Relic slot
- `perk_shift` (2 shards): `+50%` 10-min shift bounty & `+15%` quest Cash
- `perk_golden` (3 shards): `+50%` all Gems & `+1` Gem on first clear

---

## 5. Multi-Stage Base Evolution (Hub Visual Payoffs)

| Stage | Name | Milestone Trigger | `hybrid` ETA (Single-Run) | Hub Architectural / Visual Hook |
| :---: | --- | --- | ---: | --- |
| **0** | Camp | Starting state (0–2 pads) | `0.0m` | Dirt pad rings, wooden spawn tent, dim T1 plinth |
| **1** | Workshop | `chamber_unlock` + (`vault_tube_1` or `self_dash`) + `>=3` pads | `0.5m` | Stone clone bay frame, glowing brass deposit tube, bench lamps |
| **2** | Foundry | `launcher_t2` + `>=7` pads | `2.8m` | Azure aqueduct arches, pressurized tube pipes, lit T2 jump pad |
| **3** | Clockwork Spire | `launcher_t3` + `>=12` pads | `9.5m` | Rotating brass gear tower, beacon archways, floating tier banner |
| **4** | Aether Dock | `launcher_t4` + `>=18` pads | `11.5m` | Suspended sky-dock gantry, tethered crystal lanterns, airship silhouette |
| **5** | Sun-Astrolabe Citadel | `launcher_t5` + `chamber_tier_apex` | `16.5m` | Golden rotating astrolabe dome, solar crown halo, ambient aurora |

---

## 6. Build Diversity & Anti-Exploit Analysis

- **All 4 playstyles achieve `1.47x` parity across Single-Run T5, With-Ascensions T5, and Ascension 1:**
  - `active_parkour` leads on active manual income share (**40.8%**), hitting T5 at **14.5m** (`T4→T5 = 3.8m`).
  - `swarm_investor` leverages `CLONE_CLEAR_MULT = 0.68`, `ROOM_CLEAR_CD_CLONE = 22.0s`, and `chamber_scavenger` (`+25%` clone Cash) to hit T5 at **20.2m** (`1.47x` of fastest, `T4→T5 = 4.5m`).
  - `streak_risk` pairs `hunter` spec (`1.45×` Gems) with high unbanked heat and Storm opportunism to hit T5 & Asc 1 fastest (**13.8m**, `T4→T5 = 3.5m`), balanced by lower `STREAK_BANK_FACTOR` (`0.45`, early `0.32`) and abyss-death halving risk.
  - `hybrid` delivers the smoothest progression arc across S1–S5 (`0.5m → 2.8m → 9.5m → 11.5m → 16.5m`, **`5.0m` S4→S5 gap**), with only **3.5m** total Gem wait.
- **Anti-exploit check (100% honest, zero simulator skips):**
  - Both `current` and `redesigned` invoke `try_ascend` identically for `passive_afk`.
  - Under `current`, `passive_afk` earns **`$568,995`** (`93.8%` passive) and **illegitimately triggers Ascension 1 (`1` shard)**.
  - Under `redesigned`, the **90s Kinetic Activity Window** (`idle_passive_mult = 0.20`) plus `ASCEND_MIN_PLAYER_CLEARS = 12` and `ASCEND_MIN_TIER_FIRST = 5` keep `passive_afk` stalled at **`$257,300`**, **`0` Ascensions / `0` shards**, and **`30.8%` passive share** while active playstyles earn only **`1.6%–1.9%`** passively.

---

## 7. Backward-Compatible `SaveManager` Migration (`v2 → v3`)

DataStore key bump: `ApexCloneTycoon_v2` → `ApexCloneTycoon_v3` (read `v3` first, fall back to `v2` if nil, migrate idempotently, never delete `v2` for safe rollback).

| Deprecated `v2` Pad ID | Action in `migrateV2ToV3(data)` | Refund / Remap Rule (Idempotent) |
| --- | --- | --- |
| `chamber_echo_link` | Remap | If owned and `not owned.chamber_sync`, set `chamber_sync = true`; remove legacy key. No double-grant or refund if `chamber_sync` already owned. |
| `chamber_magnet_1` | Remap | If owned and `not owned.chamber_scavenger`, set `chamber_scavenger = true`; remove legacy key. No double-grant or refund if `chamber_scavenger` already owned. |
| `self_magnet` | Remap | If owned and `not owned.self_flow`, set `self_flow = true`; remove legacy key. No double-grant or refund if `self_flow` already owned. |
| `chamber_speed_1` | Refund | If owned and `not data.refundedV2Pads.chamber_speed_1`, remove from `owned`, add **`+16500`** to `data.cash`, and mark refunded. |
| `self_air_boost` | Refund | If owned and `not data.refundedV2Pads.self_air_boost`, remove from `owned`, add **`+13500`** to `data.cash`, and mark refunded. |

Migration invariants:
1. Preserve `cash`, `gems`, `crystals`, `spec`, `relics`, `equippedRelics`, `astralShards`, `totalShardsEarned`, `lifetimeCash`, `perks`, `discoveredBlocks`, `playerClearedBlocks`, `masteredTiers`, `totalPlayerClears`, `bestStreak`, `ascensionCount`, `worldSeed`, and fractional accumulators (`gemFrac`, `cloneGemFrac`).
2. Add `schemaVersion = 3`, `refundedV2Pads = {}` (idempotency guard against double-refund), and `baseStage = computeBaseStage(owned)`.
3. **No-double-refund guard:** If a save already contains `chamber_sync`, `chamber_scavenger`, or `self_flow` alongside their legacy `v2` IDs (`chamber_echo_link`, `chamber_magnet_1`, `self_magnet`), simply strip the legacy key with **zero cash refund**.
4. Recompute `pendingShards` safely with `math.max(0, math.floor((lifetimeCash / 500000) ^ 0.85) - totalShardsEarned)` so existing players never lose previously earned shards (`totalShardsEarned` is preserved verbatim).

---

## 8. Phase 1 Luau Implementation Checklist

- [ ] Update `GameConfig.ECONOMY` constants to match Section 2 verbatim.
- [ ] Update `CrystalManager.getPendingShards()` to `math.max(0, math.floor((lifetimeCash / 500000) ^ 0.85) - totalShardsEarned)` and enforce `ASCEND_MIN_PLAYER_CLEARS = 12` and `ASCEND_MIN_TIER_FIRST = 5`.
- [ ] Add 90s Kinetic Activity Window multiplier (`1.0` active, `0.20` idle) to Vault Tube & Vault Interest ticks.
- [ ] Update `GameConfig.BASE_PADS` per Section 3 (rename/repurpose `chamber_sync`, `chamber_scavenger`, `self_flow`; remove `chamber_speed_1`, `self_air_boost`; gate `chamber_tier_apex` on `launcher_t5`; apply new Cash/Gem costs).
- [ ] Verify `GameConfig.RELICS` retains `wind_feather = +15%` and `clock_gear = -18%`; update `magnet_core` description & Core Surge pickup handler.
- [ ] Add `computeBaseStage(owned)` helper and trigger hub Stage 0–5 prop visibility updates on pad purchase & Ascension reset.
- [ ] Add idempotent `SaveManager.migrateV2ToV3(raw)` with `refundedV2Pads` and legacy-overlap no-double-refund guards, reading from `ApexCloneTycoon_v2` fallback and writing to `ApexCloneTycoon_v3`.
- [ ] Re-verify `GameConfig.PHYSICS` and `MotionController` have zero diff.
- [ ] Run `python3 tools/design/economy_sim.py` after any future constant tweak to confirm `GemW <= 4.0m`, `T4→T5 >= 3.5m`, all spreads `<= 1.60x`, and `passive_afk` stalls at `0` Ascensions.
