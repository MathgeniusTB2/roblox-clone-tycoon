# Carved Floating Spiral Mountain Player Hub — Concept Massing Guide (Round 5 Surgical Fix Verified)

Three distinct low-poly Blender 3D concept massing options rendered in **Blender 3.4.1** with Cycles flat cel shading (`Diffuse + Emission`, no procedural bump/grain textures, `samples=48` hero / `24` top & evolution panels, `max_bounces=1`, `diffuse_bounces=0`, `transparent_max_bounces=4` for the soft-fading astrolabe beam, `view_transform='Standard'`, Freestyle ink outlines `thickness=1.45` hero / `1.15` top & evolution on A/C and `1.22` hero / `0.95` top & evolution on B with `Stage_Ascended_Beam` excluded, rendered at `1280x720` master and downsampled via `LANCZOS` to **`640x360` progressive RGB JPEG strictly `<= 35,000` bytes** with comfortable headroom `>= 1,245` bytes).

> **Coordinate provenance note:** `tools/mountain_swarm_r6/layout_spec.py` is not imported dynamically at runtime; the locked Z-up anchor coordinates (`cloning_bay`, `amethyst_vault`, `bio_foundry`, `right_landing_pad`, `wind_armory`, `central_crater`, `obsidian_fortress`, `volcanic_spire`, `summit_astrolabe`, `sky_portal`, `sky_maze_tower`, 5 `TIER_GATES`, 4 `CANNON_POSITIONS`, and 4 `SATELLITE_ISLETS`) are embedded directly inside each script from the specification coordinates.

---

## 1. Option Overview & Verified Visual Traits

| Option | Theme | Sky Hex Palette | Key Verified Traits | Script | Meshes | Verts | Faces |
| --- | --- | --- | --- | --- | ---: | ---: | ---: |
| **A** | Sunlit Solarpunk Citadel | `#C4E4F8` horizon → `#4B93D4` zenith via `ShaderNodeMapRange(-0.34, 0.00)` | Broad asymmetric amphitheater terraced mountain, continuous exterior spiral walkway (`T1_Green` → `T5_Gold`), `T5_Gold` nudged to `(-8.4, 5.4, 19.6)` with buttressed landing terrace (`T5Terrace`/`T5TerraceCap`/`T5ButtressL/R`), grounded `WindArmory` (`KeelMid`/`KeelTip`, `CliffBridge`, `KeelStrut`, blade phase `0.62`, blade length `5.3`), `Islet_1` nudged outward to `(-31.4, 8.2, 11.4, 3.8)` clear of blades, detailed `SkyMazeTower` (`MazeTowerPlinth`, `MazeCollarLow/Mid/Top`, `MazeRib_0..3`, `MazeWindow_0..3`, `MazeSpiral_0..8`), clean `Arc0..3` entry (`Arc2`/`Arc3` `end_frac=0.58`, clear below `SkyPortalDisc` & bracket), padded `TOP VIEW` inset (`136x77` at `(8, 8)`, `ortho_scale=100.0`) with crisp blue sky separation from windmill blade | `option_a.py` (61,141 B) | 1,342 | 17,398 | 14,860 |
| **B** | Arcane Slate & Bioluminescent Sanctuary | `#3B8FA8` horizon glow → `#4162B2` cobalt → `#313984` indigo → `#1E1E54` zenith via `ShaderNodeMapRange(-0.34, 0.14)` | Tall asymmetric angular dark-slate split-spire crag, grounded `CragSummit` core (`CragSummitCoreLow`/`Hi`, `SummitCoreButtL/R`), deeper sculpted `UnderShard_0..4` keel, decluttered Freestyle (`crease_angle=146°`, `color=(0.18, 0.34, 0.50)`, `1.22`/`0.95` px), continuous unobstructed front exterior spiral walkway `T1_Green` → `T2_Cyan` → `T3_Blue` → `T4_Orange` → `T5_Gold` (`CausewayDeck=(162, 192, 228)`, `emit_fill=0.68`; `RuneTealSoft=(74, 186, 210)`, `emit_fill=0.62`), `EastLowFacetL` tucked beneath ledge, zero downward diagonal stubs under `T1_Green` (`truss_drop=0.0`), `SATELLITE_ISLETS[2]` (`Islet_2`) nudged to `(35.8, -11.6, 0.8, 3.7)` clear of `RightLandingPad`, simplified 4-blade `WindArmory` turbine (`WindBlade_0..3` + spars), detailed `SkyMazeTower`, clean `Arc0..3` entry (`Arc2`/`Arc3` `end_frac=0.58`, clear below `SkyPortalDisc` & bracket), padded `TOP VIEW` inset (`ortho_scale=100.0`) | `option_b.py` (54,242 B) | 386 | 6,678 | 6,130 |
| **C** | Painted Volcanic Terracotta & Gilded Foundry | `#F5B87A` horizon → `#485B78` zenith via `ShaderNodeMapRange(-0.34, 0.00)` | Heavy stepped brutalist canyon mesa, carved vertical canyon buttresses & recessed fissures across `Mesa0` front wall, recessed iron-and-terracotta sluice channels framing `MagmaSpill` and `CoolSpill` past outer cliff edge, grounded `WindArmory` (`WindKeel0`, `WindKeel1`, `WindKeel2`, `WindCliffBridge`, `WindStrut0`, `WindStrut1`), upgraded `SkyMazeTower` with stepped crenellated brass crown (`MazeCrownBase`, 8 `MazeMerlon_0..7`, `MazeCrownTier`, `MazeCrownCap`, `MazeSpire`), clean `Arc0..3` entry (`Arc2`/`Arc3` `end_frac=0.58`, clear below `SkyPortalDisc` & bracket), padded `TOP VIEW` inset (`ortho_scale=104.0`) | `option_c.py` (58,965 B) | 666 | 9,016 | 8,039 |

---

## 2. 15-Zone Unlock Matrix

| # | Modular Zone | Script Anchor / Name | Evolution Stage |
| ---: | --- | --- | --- |
| 1 | Cloning Bay | `CLONING_BAY` (`CloningDome`, `CloningPlinth`) | `EARLY` |
| 2 | Tier 1 Gate | `TIER_GATES[0]` (`T1_Green`) | `EARLY` |
| 3 | Amethyst Vault | `AMETHYST_VAULT` (`AmethystBase`/`Bunker`, crystals) | `MID` |
| 4 | Bio-Foundry | `BIO_FOUNDRY` (`BioBase`, `BioDome`) | `MID` |
| 5 | Right Landing Pad | `RIGHT_LANDING_PAD` (`LandingBase`, `LandingBridge`) | `MID` |
| 6 | Tier 2 Gate | `TIER_GATES[1]` (`T2_Cyan`) | `MID` |
| 7 | Tier 3 Gate | `TIER_GATES[2]` (`T3_Blue`) | `MID` |
| 8 | Central Crater | `CENTRAL_CRATER` (pool/magma, rings, 4 pylons) | `LATE` |
| 9 | Wind Armory | `WIND_ARMORY` (tower/turbine/collar, keels, bridge & struts) | `LATE` |
| 10 | Obsidian Fortress | `OBSIDIAN_FORTRESS` (keep, turrets, facade) | `LATE` |
| 11 | Volcanic Spire | `VOLCANIC_SPIRE` (stepped collars, radial vents) | `LATE` |
| 12 | Tier 4 Gate | `TIER_GATES[3]` (`T4_Orange`) | `LATE` |
| 13 | Tier 5 Gate | `TIER_GATES[4]` (`T5_Gold`, buttressed terrace on A) | `LATE` |
| 14 | Summit Astrolabe | `SUMMIT_ASTROLABE` (rings, core, fading beam) | `ASCENDED` |
| 15 | Sky Portal & Maze Tower | `SKY_PORTAL` + `SKY_MAZE_TOWER` (+ `SkyPortalBridge`, `Arc0..3`) | `ASCENDED` |

> *Shared ambient/structural elements unlocked alongside the stages:* `Early` base mountain + lower starting ramp; `Mid` waterfalls/spillways + 4 `SATELLITE_ISLETS` + mid spiral path; `Late` upper spiral path + `CannonBastion`/`CannonShelf`/`CannonDeck` + `Cannon0..3`.

---

## 3. Round 5 Surgical Fixes (Verified on Disk & in Rendered Pixels)

1. **`Arc2`/`Arc3` cannon tracer clearance (`option_a.py`, `option_b.py`, `option_c.py`):**
   - Added `end_frac=0.76` parameter to `add_arc_tracers`.
   - For `Arc2` and `Arc3`, set `end_frac=0.58`, `count=6`, smaller `lateral_bow=(0.8, -0.6)` / `(1.4, -1.0)`, and routed endpoints cleanly below/left of the portal rim (`(px - 5.20, py - 3.20, pz - 4.20)` / `(px - 4.00, py - 3.20, pz - 5.60)` on A/C; `p_front + Vector((-4.60, -1.20, -4.20))` / `p_front + Vector((-3.40, -1.20, -5.60))` on B) so zero tracer dots overlap `SkyPortalDisc`, its underside bracket, or truss struts in hero view.
2. **Option A `WindArmory` vs `TOP VIEW` inset clearance (`option_a.py`):**
   - Reduced `WindArmory` sail spar length from `5.9` to `5.3` (width peak `1.42` → `1.32`) and resized `TOP VIEW` inset from `152x86` at `(10, 10)` to `136x77` at `(8, 8)`, leaving crisp empty blue sky between the upper-left white sail blade tip and the inset border.
3. **Option B mid-body spiral causeway, `T1_Green` stubs & `Islet_2` spacing (`option_b.py`):**
   - Routed `T2_Cyan`, `T3_Blue`, and mid `SPIRAL_PATH` forward onto an unobstructed exterior ledge (`y = -10.8 .. -11.4`) clear of `CragEastLow` and `EastLowFacetL` / `EastLowBandA`.
   - Lowered/tucked `EastLowFacetL` from `(4.8, -8.8, 1.0)` (`r=3.4, h=9.2`) to `(5.2, -7.2, -0.4)` (`r=2.8, h=6.2`) so it buttresses underneath the walkway instead of clipping across it.
   - Guarded diagonal bracket truss generation with `if truss_drop > 0.0:` and set `truss_drop=0.0` on `EarlyCauseway_0..2` to eliminate downward diagonal stubs piercing the cliff face below `T1_Green`.
   - Nudged `SATELLITE_ISLETS[2]` (`Islet_2`, 3rd islet) outward/downward from `(31.5, -9.5, 2.5, 4.0)` to `(35.8, -11.6, 0.8, 3.7)` so its orbital ring separates cleanly from `RightLandingPad`'s bridge edge.
4. **Option C `SkyMazeTower` stepped crenellated brass crown (`option_c.py`):**
   - Replaced the wide flared flat `MazeTowerCrown` (`top_scale=1.28`) with `MazeCrownBase`, 8 radial merlons (`MazeMerlon_0..7`), `MazeCrownTier`, `MazeCrownCap`, and emissive central spire (`MazeSpire`).

---

## 4. Verified QA Metrics (`640x360`, Progressive RGB JPEG, `<= 35,000 B`)

| File | Dims | Mode / Prog | Size (B) | Headroom (B) | `meanLum` | `stdLum` | `meanRGB` | `whiteClip` |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- | ---: |
| `option_a_hero.jpg` | `640x360` | RGB / prog | 32,414 | 2,586 | 178.95 | 41.75 | `(152.1, 187.5, 205.4)` | `0.00%` |
| `option_b_hero.jpg` | `640x360` | RGB / prog | 31,704 | 3,296 | 99.61 | 30.46 | `(61.1, 107.9, 157.8)` | `0.00%` |
| `option_c_hero.jpg` | `640x360` | RGB / prog | 33,084 | 1,916 | 143.11 | 53.47 | `(177.2, 134.1, 99.9)` | `0.00%` |
| `option_a_evolution.jpg` | `640x360` | RGB / prog | 33,727 | 1,273 | 172.20 | 47.94 | `(145.7, 180.8, 197.6)` | `0.00%` |
| `option_b_evolution.jpg` | `640x360` | RGB / prog | 32,447 | 2,553 | 94.95 | 31.50 | `(60.1, 101.3, 153.8)` | `0.00%` |
| `option_c_evolution.jpg` | `640x360` | RGB / prog | 33,755 | 1,245 | 137.85 | 54.21 | `(171.2, 128.9, 96.6)` | `0.01%` |

### Pairwise Hero `dRGB` (threshold `>= 40.0`)

- `option_a_hero.jpg` vs `option_b_hero.jpg`: **`150.6`** (pixel L2 mean) / `129.9` (mean-RGB L2)
- `option_a_hero.jpg` vs `option_c_hero.jpg`: **`138.0`** (pixel L2 mean) / `120.9` (mean-RGB L2)
- `option_b_hero.jpg` vs `option_c_hero.jpg`: **`160.9`** (pixel L2 mean) / `132.3` (mean-RGB L2)
