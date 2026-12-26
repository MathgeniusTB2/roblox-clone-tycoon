# Spiral Mountain Hub — Concept Art & Spatial Options Guide

This guide pairs three 16:9 art-direction options (each with a Hero render and a 4-Stage Base Evolution sheet) directly against the locked spatial contract in `tools/mountain_swarm_r6/layout_spec.py` (Blender Z-up: `-X` Left, `+X` Right, `-Y` Front/hero camera, `+Y` Rear, `+Z` Up) and the modular `.glb` collections in `assets/base_meshes_mountain_r6/`.

## 1. Image Inventory

All 6 deliverables are `640×360` progressive RGB JPEGs (`optimize=True, progressive=True, subsampling=2`), strictly under `35,840` bytes (`35 KB`).

| Filename | Dimensions | Size (Bytes / KB) | JPEG Quality | PSNR (vs. resized src) | Depicts |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `option_a_hero.jpg` | `640x360` | 34,745 B (33.93 KB) | `q=69` | 31.43 dB | Option A (Sunlit Solarpunk Citadel) full ascended island hero view |
| `option_a_evolution.jpg` | `640x360` | 35,184 B (34.36 KB) | `q=61` | 30.29 dB | Option A 4-stage progression: Early Starter → Mid Expansion → Late Fortress → Ascended Endgame |
| `option_b_hero.jpg` | `640x360` | 34,686 B (33.87 KB) | `q=67` | 31.39 dB | Option B (Arcane Slate & Bioluminescent Sanctuary) full ascended island hero view |
| `option_b_evolution.jpg` | `640x360` | 35,066 B (34.24 KB) | `q=62` | 30.91 dB | Option B 4-stage progression: Early Starter → Mid Expansion → Late Fortress → Ascended Endgame |
| `option_c_hero.jpg` | `640x360` | 34,923 B (34.10 KB) | `q=67` | 31.84 dB | Option C (Painted Volcanic Terracotta & Gilded Foundry) full ascended island hero view |
| `option_c_evolution.jpg` | `640x360` | 35,168 B (34.34 KB) | `q=57` | 30.28 dB | Option C 4-stage progression: Early Starter → Mid Expansion → Late Fortress → Ascended Endgame |

---

## 2. Side-by-Side Art Direction Comparison

| Dimension | Option A: Sunlit Solarpunk Citadel | Option B: Arcane Slate & Bioluminescent Sanctuary | Option C: Painted Volcanic Terracotta & Gilded Foundry |
| :--- | :--- | :--- | :--- |
| **Silhouette & Landmark Readability** | Clean warm-stone terraced mountain with soaring limestone aqueduct arches, bright emerald turf ledges, glassy domed `CloningBay` front apron, twin white waterfalls, purple `AmethystVault` left, green greenhouse `BioFoundry` right, sail-clad wooden windmills at `WindArmory`, dark basalt `ObsidianFortress` + `VolcanicSpire` with gold halo ring, and towering gold `SummitAstrolabe`. Very high daytime figure-ground clarity. | Dramatic jagged slate island connected by stone causeways and glowing cyan energy streams between floating rock islets. Strongest contrast between cool neutral cliffs and neon-emissive zones (`AmethystVault` giant crystal, domed cyan-teal `BioFoundry`, sail-winged `WindArmory`, dark obsidian citadel with cyan trims, vortex-crowned `VolcanicSpire`, floating gold `SummitAstrolabe`). | Bold storybook-painted red-ochre canyon mountain with thick carved parapets, compact copper-furnace `CloningBay` in the foreground, chain-tethered satellite rock islets, gothic iron `ObsidianFortress`, 4 distinct deck-mounted bronze cannons angled toward the floating golden `sky_portal`, and heavy brass `SummitAstrolabe`. Most cohesive industrial-fantasy silhouette. |
| **Palette (Hex Codes) & Lighting / Sky Mood** | Sky: `#4B93D4` → `#BFE0F5`; Clouds: `#F4EAD8`; Limestone: `#D8C7A6` / `#9E8B6C`; Grass: `#7FB350`; Gold Astrolabe: `#E8B84B`; Obsidian: `#3B342E`; Waterfalls: `#6EC6E2`. Bright high-noon sun rays, soft warm bounce, zero harsh dark shadows. | Sky: `#3F4C7A` → `#F2C99A` (dusk horizon); Slate Rock: `#5B5F6B` / `#3D3B46`; Cyan Glow: `#33D8FF`; Bio-Teal: `#5CE8C0`; Amethyst: `#A64DFF`; Gold Astrolabe: `#EAB64A`; Lava: `#FF6A1A`. Twilight rim lighting with strong emissive bloom. | Sky: `#D99B78` → `#F7D7A8` (golden-hour haze); Terracotta: `#B86B43` / `#7A422B`; Stone Trim: `#C9B596`; Copper Furnace: `#C86D3B`; Iron Citadel: `#3E3B3E`; Acid Green: `#66E83D`; Amethyst: `#9E3FFF`; Gold Portal: `#F2B840`. Warm directional sunset beams and long sculpted shadows. |
| **Multi-Stage Base Evolution** | **1. Early Starter:** Bare limestone mountain, `T1` Green gate, minimal glass `CloningBay` pod.<br>**2. Mid Expansion:** Twin waterfalls flowing, `CloningBay` apron widened, `BioFoundry` greenhouse & `AmethystVault` ruins appear, `T2` Cyan & `T3` Blue gates rise.<br>**3. Late Fortress:** All 5 gates (`T1–T5`), `CentralCrater` rings & pylons, `WindArmory`, `ObsidianFortress`, `VolcanicSpire`, and `SummitAstrolabe` base plinth installed.<br>**4. Ascended Endgame:** Full golden `SummitAstrolabe` erupts with vertical light beam; golden halo vortex forms above `VolcanicSpire`. | **1. Early Starter:** Jagged slate ledges, single glowing green starter portal on front apron.<br>**2. Mid Expansion:** Viaduct arches & `T1–T3` glowing archways span the chasm, `CloningBay`, `AmethystVault`, and `BioFoundry` go online.<br>**3. Late Fortress:** Full crater energy array, `WindArmory` sail-turbines, `ObsidianFortress`, smoking `VolcanicSpire`, `T4–T5` gates active.<br>**4. Ascended Endgame:** Golden `SummitAstrolabe` crowns peak; cyan vortex portal spins above `VolcanicSpire` and energy streams ring outer islets. | **1. Early Starter:** Terracotta mesa spiral with compact brick/copper `CloningBay` smelter and `T1` Green gate.<br>**2. Mid Expansion:** Stone parapets, twin waterfalls, `AmethystVault`, `BioFoundry`, `T2` Cyan & `T3` Blue gates built; empty central crater deck.<br>**3. Late Fortress:** `Crater` rings/pylons, `WindArmory` windmills, `ObsidianFortress` keep, smoking `VolcanicSpire`, 4 ridge cannons, and `T4–T5` gates complete.<br>**4. Ascended Endgame:** Gilded `SummitAstrolabe` atop peak and radiant floating golden `sky_portal` opens on the upper right with diagonal sunbeams. |
| **Blender 3D Modularity & Roblox Future-Lighting Translatability** | **High.** Flat limestone faces, modular arch repeats, clean low-poly glass domes, and crisp foliage clumps map cleanly to Roblox `SmoothPlastic`/`Glass`/`Neon` under `Future` lighting without relying on heavy dark-scene bloom. | **Medium-High.** Translates strikingly under Roblox `Future` lighting with `PointLight`/`Neon` materials, but heavy atmospheric mist, energy ribbons, and glowing crystal facets require careful brightness tuning to stay readable on mobile low-graphics presets. | **High.** Chunky painted masonry, bevelled bronze cannons, iron battlements, and terracotta cliffs read cleanly even without high-end reflections; warm sunset `Atmosphere` + golden `PointLight` accents shine under Roblox `Future` lighting and mobile fallback alike. |
| **Strengths / Trade-offs** | **+** Best daytime visibility for Roblox young/casual audience; cleanest floor-button contrast.<br>**−** Slightly generic fantasy-tycoon mood; `ObsidianFortress` sits a bit dark against bright turf. | **+** Highest visual "wow" factor and sci-fi-arcane appeal; glowing conduits visually guide player progression.<br>**−** Darker twilight palette (`lum ~110–117`) can mask floor upgrade pads and clone readability if not carefully lit. | **+** Strongest cohesion between volcano/foundry/cannons/portal; visibly shows all 4 cannons aimed at the floating `sky_portal`!<br>**−** Warm terracotta backdrop slightly lowers contrast for the `T4` Orange gate and gold buttons vs. cool stone or slate. |
| **Recommended Pick Rationale** | **Runner-Up (Safe Broad-Appeal Choice):** Best if prioritizing bright daytime mobile clarity and classic Roblox tycoon legibility. | **Recommended for Showcase / "Hero" Identity (with bright fill tuning):** Best if leaning into high-contrast neon progression, glowing conduits, and memorable twilight atmosphere. | **Recommended Overall for Layout Fidelity & Biome Synergy:** Best integrates the `VolcanicSpire`, 4 `CANNON_POSITIONS`, and floating `sky_portal` while keeping strong painted contrast (`std=51.0`). |

---

## 3. Grounded Spatial & Modular Contract (`tools/mountain_swarm_r6/layout_spec.py`)

### 3.1 Modular `.glb` Collections (`assets/base_meshes_mountain_r6/`)
Core 11 hub zone collections:
- `MountainTerrain` (`MountainTerrain.glb`)
- `SpiralPath_Gates` (`SpiralPath_Gates.glb`)
- `CentralCrater` (`CentralCrater.glb`)
- `CloningBay` (`CloningBay.glb`)
- `BioFoundry` (`BioFoundry.glb`)
- `AmethystVault` (`AmethystVault.glb`)
- `ObsidianFortress` (`ObsidianFortress.glb`)
- `VolcanicSpire` (`VolcanicSpire.glb`)
- `WindArmory` (`WindArmory.glb`)
- `SummitAstrolabe` (`SummitAstrolabe.glb`)
- `Waterfalls_Clouds` (`Waterfalls_Clouds.glb`)

Supporting collections in `assets/base_meshes_mountain_r6/`:
- `FloorUpgradeButtons` (`FloorUpgradeButtons.glb`) — 28 flush floor upgrade pads
- `Foliage` (`Foliage.glb`) — trees, vines, shrubs
- `SkyMaze_Islands` (`SkyMaze_Islands.glb`) — sky maze tower & flanking floating islets
- `Clones.glb` — marching clone rig/mesh collection

### 3.2 Locked Landmark Anchors (`ANCHORS`)
| Key | Center `(X, Y, Z)` | Floor Z | Rim Z | Radius |
| :--- | :---: | :---: | :---: | :---: |
| `cloning_bay` | `(0.0, -14.2, 0.0)` | `0.0` | — | `6.4` |
| `amethyst_vault` | `(-20.0, -8.0, 2.0)` | `2.0` | — | `5.5` |
| `bio_foundry` | `(19.0, -8.0, 1.6)` | `1.6` | — | `5.5` |
| `right_landing_pad` | `(25.5, -16.2, 1.6)` | `1.6` | — | `4.0` |
| `wind_armory` | `(-19.2, 3.8, 13.8)` | `13.8` | — | `5.8` |
| `central_crater` | `(0.0, 3.5, 11.5)` | `4.5` | `11.8` | `8.2` |
| `obsidian_fortress` | `(13.2, 8.2, 15.8)` | `15.8` | — | `5.2` |
| `volcanic_spire` | `(18.8, 0.5, 10.6)` | `10.6` | — | `3.8` |
| `summit_astrolabe` | `(0.0, 11.5, 21.8)` | `21.8` | — | `4.6` |
| `sky_maze_tower` | `(36.5, 17.5, 20.5)` | `21.5` | — | `5.2` |
| `sky_portal` | `(29.8, 12.2, 24.5)` | — | — | `2.3` |

### 3.3 Tier Gates (`TIER_GATES` — Exit-Side Progression)
| ID | Name | Position `(X, Y, Z)` | Yaw (deg) | RGBA |
| :---: | :---: | :---: | :---: | :---: |
| `T1` | Green | `(-11.8, -14.2, 1.8)` | `15°` | `(0.08, 0.92, 0.34, 1.0)` |
| `T2` | Cyan | `(-10.2, -6.2, 5.6)` | `-18°` | `(0.04, 0.85, 0.96, 1.0)` |
| `T3` | Blue | `(9.2, -4.5, 9.0)` | `160°` | `(0.10, 0.42, 0.98, 1.0)` |
| `T4` | Orange | `(-10.8, 1.8, 13.4)` | `-22°` | `(0.98, 0.40, 0.05, 1.0)` |
| `T5` | Gold | `(-7.8, 9.2, 18.8)` | `-38°` | `(1.00, 0.80, 0.08, 1.0)` |

### 3.4 Secondary Spatial Arrays
- **`CANNON_POSITIONS` (4 cannons aimed into `sky_portal`):**
  1. `(10.6, 8.2, 20.2)` — Fortress roof left
  2. `(15.8, 8.2, 20.2)` — Fortress roof right
  3. `(22.6, -1.2, 11.2)` — Lower-right volcanic ridge upper
  4. `(26.2, -4.8, 10.6)` — Lower-right volcanic ridge lower
- **`CRATER_RINGS_Z`:** `[12.4, 15.2, 18.0]`
- **`CRATER_PYLONS` (2L, 2R):** `(-7.8, 1.8, 14.8)`, `(-7.8, 5.4, 14.8)`, `(7.8, 1.8, 14.8)`, `(7.8, 5.4, 14.8)`
- **`WATERFALLS` (4 segments):**
  - `WF_Left_Upper`: `(-14.8, -5.8, 11.2)` → `(-16.2, -11.5, 2.2)` (width `2.4`)
  - `WF_Left_Lower`: `(-16.8, -13.0, 2.0)` → `(-17.8, -16.8, -10.5)` (width `3.0`)
  - `WF_Right_Upper`: `(12.2, -5.8, 10.2)` → `(11.5, -12.5, 0.6)` (width `2.8`)
  - `WF_Right_Lower`: `(11.2, -14.8, 0.4)` → `(11.6, -18.2, -11.0)` (width `3.2`)
- **`SATELLITE_ISLETS` (4 flanking islets):**
  1. `pos: (-31.0, -5.0, 5.5)`, `scale: (4.2, 3.6, 5.2)`
  2. `pos: (-28.5, 8.0, 11.5)`, `scale: (3.2, 2.8, 4.0)`
  3. `pos: (31.5, -9.5, 2.5)`, `scale: (3.8, 3.4, 4.6)`
  4. `pos: (36.0, 1.5, 8.5)`, `scale: (3.4, 3.0, 4.2)`
- **`FLOOR_BUTTONS` (28 total flush deck pads):**
  - Cloning Bay apron (4): `Bay_Vat2`, `Bay_Vat3`, `Bay_MegaBay`, `Bay_SpawnRate` (`z=0.0`)
  - Amethyst Vault (3): `Vault_Unlock`, `Vault_Collect`, `Vault_Drill` (`z=2.0`)
  - Bio-Foundry & Right Pad (4): `Bio_Bridge`, `Bio_Vat`, `Bio_Smelter`, `Bio_PadUnlock` (`z=1.6`)
  - Gate Upgrade Pads T1–T5 (5): `Gate_T1_Pad` (`z=0.3`), `Gate_T2_Pad` (`z=5.6`), `Gate_T3_Pad` (`z=9.0`), `Gate_T4_Pad` (`z=13.4`), `Gate_T5_Pad` (`z=18.8`)
  - Wind Armory plateau (2): `Wind_Mill1`, `Wind_Mill2` (`z=13.8`)
  - Central Crater Rim (3): `Crater_Ring1`, `Crater_Ring2`, `Crater_Pylons` (`z=11.8`)
  - Artillery / Volcanic Ridge (4): `Art_Cannon1`–`2` (`z=15.8`), `Art_Cannon3`–`4` (`z=10.6`)
  - Summit Astrolabe dais (3): `Astro_Beam`, `Astro_Ascend`, `Astro_Relic` (`z=21.8`)

---

## 4. Concept Art vs. Locked `layout_spec.py` Drift Notes (Stage 2 Modeling Guardrails)

Stage 2 Blender modelers must treat the renders as **style/material/silhouette targets only** and snap all geometry 1:1 to `layout_spec.py`:
- **`sky_portal` & `sky_maze_tower`:** Option C visibly places the floating golden `sky_portal` on the upper right (`(29.8, 12.2, 24.5)`), whereas Options A and B depict a vertical energy halo/vortex directly above the `VolcanicSpire` instead of an offset floating ring. `sky_maze_tower` is omitted from all three hero renders for composition clarity.
- **`CANNON_POSITIONS`:** Option C clearly shows 4 bronze ridge cannons; Option A shows 2 angled cannons integrated on the `ObsidianFortress` crenellations; Option B shows 2 protruding volcano-side barrels. All 4 cannons must be built strictly at `CANNON_POSITIONS`.
- **`right_landing_pad` & `FLOOR_BUTTONS`:** None of the 6 concept renders draw all 28 small glowing `FLOOR_BUTTONS` or the exact `right_landing_pad` apron; these must remain unobstructed and flush on the flat decks defined in `layout_spec.py`.
- **`TIER_GATES` order & color:** Follow the exact exit-side progression `T1` Green → `T2` Cyan → `T3` Blue → `T4` Orange → `T5` Gold from `SPIRAL_PATH` (some concept renders slightly shift `T2`/`T3` screen-left vs. screen-right angles for dramatic perspective).
- **`SATELLITE_ISLETS`:** Option A omits the 4 outer floating rock islets; Option B adds extra floating shards linked by cyan streams; Option C chains several islets directly to the cliff walls. Snap to the exact 4 `SATELLITE_ISLETS` transforms.
- **Foreground `CloningBay` theme:** Option C styles `CloningBay` as an orange copper furnace/smelter rather than blue glass clone vats. If Option C is selected for Stage 2, keep the copper/brass frame aesthetic while retaining readable translucent clone vat cylinders on the deck.
