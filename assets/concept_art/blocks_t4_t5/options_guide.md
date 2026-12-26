# T4 Aether Shipyard & T5 Sun-Astrolabe — Modular Room Kit Options Guide

Three self-contained, headless Blender Python massing scripts (`option_a.py`, `option_b.py`, `option_c.py`) built for Blender 3.4.1 (and 5.x compatible), grounded in `src/ReplicatedStorage/Shared/GameConfig.luau`:

- `CELL_STUDS = 48` (`M_TO_STUDS = 3.57`, 1 cell ≈ `13.45 m`)
- **T4 Aether Shipyard**: `y = 256`, `W=9, H=9`, signature `#F28E48` (`RGB(242, 142, 72)`), Grapple (`GRAPPLE_DIST = 22.0m`, `GRAPPLE_ACCEL = 11.0`)
- **T5 Sun-Astrolabe**: `y = 404`, `W=9, H=9`, signature `#FFD84E` (`RGB(255, 216, 78)`), Apex / Long Tether (`grappleDist = 32.0m`, `grappleAccel = 16.0`, `dashCd = 0.55`, `dashCancel = true`, `grappleResetLeap = true`)
- Every option includes a stylized `~1.4m` Roblox-proportion scale figure (`ScaleDummy_T4`) standing clearly visible in an open corner of the T4 launch deck.

## Verified Geometry & Deliverable Matrix (Round 4)

| Option | Archetype | Objects | Vertices | Faces | World BBox (`min` → `max`) | Span (`dx × dy × dz`) | Hero JPG (`640x360`) | Overview JPG (`640x360`) | AABB Connectivity Check (`<= 0.15 m`) |
|---|---|---:|---:|---:|---|---|---:|---:|---|
| **A** (`option_a.py`) | Sunlit Solarpunk Terraced Spiral | 478 | 34,814 | 32,817 | `[-12.78, -12.78, -2.6]` → `[12.78, 12.78, 18.625]` | `25.56 × 25.56 × 21.225 m` | 22,715 B | 20,059 B | `0` floating (`zero_floating: true`) |
| **B** (`option_b.py`) | Twilight Cobalt Staggered Cantilevered Towers | 383 | 10,882 | 8,920 | `[-16.375, -14.1, -3.6]` → `[17.13, 13.93, 21.35]` | `33.505 × 28.03 × 24.95 m` | 17,742 B | 18,474 B | `0` floating (`zero_floating: true`) |
| **C** (`option_c.py`) | Brutalist Volcanic Forge Stepped Fortress Bridge | 224 | 11,156 | 10,744 | `[-20.6, -14.2, -5.3]` → `[20.6, 14.2, 18.37]` | `41.2 × 28.4 × 23.67 m` | 22,179 B | 20,853 B | `0` floating (`zero_floating: true`) |

### Master PNG Sizes (`960x540`)
- Option A: `option_a_hero.png` (`210,672 B`), `option_a_overview.png` (`213,084 B`)
- Option B: `option_b_hero.png` (`151,979 B`), `option_b_overview.png` (`170,096 B`)
- Option C: `option_c_hero.png` (`240,005 B`), `option_c_overview.png` (`210,926 B`)

## Selection & Trade-off Summary

| Criterion | Option A — Solarpunk Terraced Spiral | Option B — Twilight Cobalt Cantilevered Towers | Option C — Brutalist Volcanic Forge Bridge |
|---|---|---|---|
| **Roblox Gameplay Readability** | **High.** Circular vertical spiral keeps sightlines around the central turquoise pool compact; `#00F0FF` double-halo anchors pop cleanly against warm cream limestone and gold. | **Highest.** Elongated diagonal progression (`T4 → Mid → T5`) plus painted launch chevrons and dual-coded **cyan (T4) / magenta (T5)** gimbal anchors communicate tether-chain flow instantaneously at speed. | **High.** Wide linear stepped fortress ramp with glowing lava gutters channels movement unmistakably; hollow `#38F2FF` ice-cyan shackle hoops cut sharply against dark basalt. |
| **Vertex / Part Cost** | **Highest** (`478` objects, `34,814` verts, `32,817` faces). Best reserved as a hero landmark or baked/merged by material in Studio. | **Lowest / Most Efficient** (`383` objects, `10,882` verts, `8,920` faces). Clean lattice pylons, flat truss decks, and low-poly diamond crystals import trivially for Roblox performance budgets. | **Compact Part Count** (`224` objects, `11,156` verts, `10,744` faces). Lowest object count and flat-shaded chiseled chamfers make it very Roblox-friendly. |
| **Lighting Dependency** | **Low.** Bright sunlit limestone and golden accents stay readable even under flat Roblox Future/ShadowMap defaults. | **Moderate.** Relies on crisp sky contrast and emissive cyan/magenta anchors so cobalt hulls don't flatten in dim lighting. | **Moderate–High.** Dark obsidian/basalt monoliths require intentional cool slate-blue rim fill + molten underglow to avoid shadow crush on opposite-azimuth faces. |
| **Visual Identity & Landmark Fit** | Iconic bright solarpunk atrium / sanctuary vibe; best match if the game shifts sunlit and botanical. | Sleek sci-fi aerial shipyard → apex solar observatory; strongest vertical silhouette (`24.95 m` span) and clearest T4→T5 dual-color progression. | Dramatic dark-forge stronghold; strongest contrast and mood for high-stakes ascent/boss arenas. |

### Recommended Pick
**Primary Pick: Option B (`option_b.py` — Twilight Cobalt Staggered Cantilevered Towers)**  
- **Rationale:** Option B delivers the best combined **gameplay readability + Roblox asset efficiency** for a grapple/long-tether progression zone. Its diagonal sightline, painted launch-deck chevrons, sleek tapered ship-hull prow, and unmistakable **cyan (T4) → magenta (T5)** anchor dual-coding let players read the entire traversal route in one glance, at **~1/3 the vertex count of Option A** (`10,882` vs. `34,814` verts).  
- **Runner-up / Biome Alternate:** **Option A** if stakeholders prioritize a bright sunlit daytime hub with lowest lighting risk; **Option C** if stakeholders want a dramatic high-contrast boss/forge tier with the lowest total part count (`224` objects).

## Rendering, Linear Color, Denoising & Structural Verification Pipeline
- **Linear RGB Color Fix (`srgb_to_linear`):** All three scripts convert sRGB material colors (`#F28E48`, `#FFD84E`, limestone, cobalt, copper, dark bronze, foliage, terracotta, dummy) into scene-linear RGB via exact sRGB EOTF before assigning to Principled BSDF sockets.
- **Master PNGs (`960x540`):** Rendered via Cycles CPU at `160` samples, `use_adaptive_sampling = True`, `adaptive_threshold = 0.008`, `caustics_reflective = False`, `caustics_refractive = False`, `max_bounces = 2`, `diffuse_bounces = 1`, `glossy_bounces = 1`, `transmission_bounces = 1`, `transparent_max_bounces = 2`, `filter_glossy = 1.5`, `sample_clamp_direct = 5.0`, `sample_clamp_indirect = 1.5`, guarded `Filmic` (`Medium High Contrast`).
- **Post-Render Denoise:** Each script runs `cv2.fastNlMeansDenoisingColored(img, None, h=6, hColor=6, templateWindowSize=7, searchWindowSize=21)` (with `cv2.bilateralFilter` fallback) on the `960x540` PNG prior to JPEG export.
- **Compressed JPEGs (`640x360`):** Progressive RGB LANCZOS-downsampled JPEGs, all strictly under the `35,000`-byte deliverable cap (`17,742 B` – `22,715 B`).
- **Genuine Grounding Check:** All three scripts compute exact vertex world-space AABBs for every mesh object and run a BFS graph-connectivity traversal starting from grounded base objects (`bmin.z <= global_min_z + 0.25 m`) with `contact_tolerance_m = 0.15`. All three report genuine `floating_objects: []` and `zero_floating: true`.

## Option Breakdown & Round 4 Polish

### Option A — Sunlit Solarpunk Terraced Spiral (`option_a.py`)
- **Spatial Flow:** Curved ascending spiral sweeping around a central sunlit turquoise pool: T4 dock (`z = 0.0`) → viaduct (`z = 4.5`) → mid terrace with flush 6-step connecting apron (`Mid_Terrace_ApronStep_0..5`, `r = 5.65..9.6`, `z = 4.5 → 6.8`) → T5 ring gallery & trunnion-mounted interlocking solar-gold astrolabe (`z = 11.0`, finial `18.625 m`).
- **Round 4 Polish:**
  - **Sculpted Gold Columns:** Upgraded `add_fluted_column` with classical stepped octagonal stone plinths, bronze torus base collars/astragals, necking rings, flared bronze echinus + stone abacus capitals, and crisper flat-faceted vertical flute ribs (`segs=6`, `smooth=False`).
  - **Lower Drum & Core Relief:** Added horizontal limestone belt courses, subtle undercut brass drip trim rings, and recessed arch/pilaster relief panels around both the 16-sided outer lower drum wall (`Foundation_Belt_*`, `Foundation_DripTrim_Brass`, `Foundation_ReliefFrame_*`, `Foundation_ReliefArch_*`) and the octagonal central core (`T5_Core_Belt_*`, `T5_Core_BrassDrip_*`, `T5_Core_Pilaster_*`).
  - **Solarpunk Terracotta Planters:** Upgraded `add_clustered_shrub` to layered terracotta planter beds (stone base + stepped terracotta body/rim + soil bed) planted with alternating dark/light emerald multi-tiered faceted cypress and accent botanical tufts.
- **Strict Anchor Affordance:** `#00F0FF` cyan is reserved **exclusively** for the 4 interactive omnidirectional double-halo grapple anchors (`Grapple_T4_Dock`, `Grapple_LowerMid`, `Grapple_MidTerrace`, `Grapple_T5_Approach`).

### Option B — Twilight Cobalt Staggered Cantilevered Towers (`option_b.py`)
- **Spatial Flow:** Elongated diagonal staggered skyline connected by two steel Warren-truss bridges: T4 launch hull (`z = 0.0`) → twin skeletal pylon masts (`z = 8.8`) & mid gantry (`z = 7.5`) → T5 octagonal observatory & monumental upright gold solar-disc ring (`z = 12.5`, tip `21.35 m`).
- **Round 4 Polish:**
  - **T4 Launch Deck Detailing:** Raised `basalt` deck metallic roughness `+0.12` (`0.50 → 0.62`) for cleaner surface contrast, added recessed/flush panel seam strips (`T4_DeckSeam_*`), matte painted orange/cyan runway edge markings and forward launch chevrons (`T4_RunwayEdge_*`, `T4_Chevron_*`), and two bolted cable-conduit boxes (`T4_ConduitBox_*`, `T4_ConduitLid_*`, `T4_ConduitBolt_*`).
  - **Full-Width Launch Prow:** Replaced the stubby angled `T4_Cantilever_Fin` with a sleek full-width tapered beveled ship-hull prow nose framed by amber edge strips (`T4_Cantilever_AmberFront`, `T4_Cantilever_AmberSide_*`), steel bumper lip, and twin diagonal underside bracing struts.
  - **Heroic T5 Anchor Proportions:** Thickened T5 cantilever boom arms (~1.35×: `0.13 → 0.176 m` radius) and enlarged both T5 magenta diamond crystal gimbal anchors (~1.25×: `0.78/1.53` and `0.80/1.60`).
- **Anchor Readability:** Clean dual-coding with **cyan (T4)** and **electric magenta (T5)** diamond crystals pinned inside dual orthogonal gimbal rings on steel mast arms.

### Option C — Brutalist Volcanic Forge Stepped Fortress Bridge (`option_c.py`)
- **Spatial Flow:** Wide stepped diagonal basalt fortress ramp over dual recessed molten magma channels (`Lava_River_North`, `Lava_River_South`): T4 bastion (`z = 0.0`) → crane chasm (`z = 4.2`) → mid anvil terrace (`z = 7.0`) → T5 stepped obsidian/gilded-brass ziggurat (`z = 11.5`) crowned by concentric armillary orrery (`18.37 m`).
- **Round 4 Polish:**
  - **Chiseled Volcanic Embankments:** Extended `add_box` with `bevel_segments` and `smooth` overrides; sharpened outer lava embankment slabs, curbs, end dams, plinth, floor, and spine island to crisp single-segment flat-shaded chamfers (`0.02–0.035`, `bevel_segments=1`, `smooth=False`), removing pillowy bevel softness.
  - **Razor-Clean Mechanical Shackles:** Slimmed the octagonal bronze outer ring (`0.21 → 0.18`), replaced the 8 protruding gusset blocks with 4 sleek low-profile cardinal collar clamps hugging the ring (`r = 1.05`, `(0.16, 0.34, 0.12)`), and boosted inner `#38F2FF` ice-cyan ring tube thickness (`0.095 → 0.105`) for crystal-clear hollow silhouettes at distance.
  - **Lifted Rear Lower-Wall Shadows:** Increased `Rear_Slate_Fill` (`1600 → 2100`) so rear lower basalt walls retain readable chamfered detail with zero crushed charcoal shadows while preserving the moody dark volcanic aesthetic.

## Reproduction Commands

```bash
/usr/bin/blender --background --python /tmp/qa_probes/t4_t5_options/option_a.py -- --out_dir /tmp/qa_probes/t4_t5_options/renders --samples 160
/usr/bin/blender --background --python /tmp/qa_probes/t4_t5_options/option_b.py -- --out_dir /tmp/qa_probes/t4_t5_options/renders --samples 160
/usr/bin/blender --background --python /tmp/qa_probes/t4_t5_options/option_c.py -- --out_dir /tmp/qa_probes/t4_t5_options/renders --samples 160
```

## Rendered Files (`/tmp/qa_probes/t4_t5_options/renders/`)
- `option_a_hero.png`, `option_a_hero.jpg`, `option_a_overview.png`, `option_a_overview.jpg`
- `option_b_hero.png`, `option_b_hero.jpg`, `option_b_overview.png`, `option_b_overview.jpg`
- `option_c_hero.png`, `option_c_hero.jpg`, `option_c_overview.png`, `option_c_overview.jpg`
