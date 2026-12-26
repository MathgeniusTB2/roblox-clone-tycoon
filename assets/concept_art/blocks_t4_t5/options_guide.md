# T4 Aether Shipyard & T5 Sun-Astrolabe — Modular Room Kit Options Guide

Three self-contained, headless Blender Python massing scripts (`option_a.py`, `option_b.py`, `option_c.py`) built for Blender 3.4.1 (and 5.x compatible), grounded in `src/ReplicatedStorage/Shared/GameConfig.luau`:

- `CELL_STUDS = 48` (`M_TO_STUDS = 3.57`, 1 cell ≈ `13.45 m`)
- **T4 Aether Shipyard**: `y = 256`, `W=9, H=9`, signature `#F28E48` (`RGB(242, 142, 72)`), Grapple (`GRAPPLE_DIST = 22.0m`, `GRAPPLE_ACCEL = 11.0`)
- **T5 Sun-Astrolabe**: `y = 404`, `W=9, H=9`, signature `#FFD84E` (`RGB(255, 216, 78)`), Apex / Long Tether (`grappleDist = 32.0m`, `grappleAccel = 16.0`, `dashCd = 0.55`, `dashCancel = true`, `grappleResetLeap = true`)
- Every option includes a stylized `~1.4m` Roblox-proportion scale figure (`ScaleDummy_T4`) standing clearly visible in an open corner of the T4 launch deck.

## Verified Geometry & Deliverable Matrix

| Option | Archetype | Objects | Vertices | Faces | World BBox (`min` → `max`) | Span (`dx × dy × dz`) | Hero JPG (`640x360`) | Overview JPG (`640x360`) | AABB Connectivity Check (`<= 0.15 m`) |
|---|---|---:|---:|---:|---|---|---:|---:|---|
| **A** (`option_a.py`) | Sunlit Solarpunk Terraced Spiral | 383 | 21,326 | 19,381 | `[-12.78, -12.78, -2.6]` → `[12.78, 12.78, 18.625]` | `25.56 × 25.56 × 21.225 m` | 23,950 B | 20,360 B | `0` floating (`zero_floating: true`) |
| **B** (`option_b.py`) | Twilight Cobalt Staggered Cantilevered Towers | 425 | 12,946 | 10,862 | `[-16.375, -14.1, -3.6]` → `[17.13, 13.93, 21.42]` | `33.505 × 28.03 × 25.02 m` | 19,736 B | 20,528 B | `0` floating (`zero_floating: true`) |
| **C** (`option_c.py`) | Brutalist Volcanic Forge Stepped Fortress Bridge | 269 | 12,028 | 11,654 | `[-21.2, -14.8, -5.3]` → `[21.2, 14.8, 18.37]` | `42.4 × 29.6 × 23.67 m` | 15,168 B | 14,687 B | `0` floating (`zero_floating: true`) |

### Master PNG Sizes (`960x540`)
- Option A: `option_a_hero.png` (`225,451 B`), `option_a_overview.png` (`218,729 B`)
- Option B: `option_b_hero.png` (`191,913 B`), `option_b_overview.png` (`198,601 B`)
- Option C: `option_c_hero.png` (`144,443 B`), `option_c_overview.png` (`137,945 B`)

## Selection & Trade-off Summary

| Criterion | Option A — Solarpunk Terraced Spiral | Option B — Twilight Cobalt Cantilevered Towers | Option C — Brutalist Volcanic Forge Bridge |
|---|---|---|---|
| **Roblox Gameplay Readability** | **High.** Circular vertical spiral keeps sightlines around the central deep sapphire-blue pool compact; all four omnidirectional double-halo anchors sit cleanly on outer rims with zero pillar occlusion and dual-coded **`#00F0FF` cyan (T4) → `#FF24DB` electric magenta (T5)** rings. | **Highest.** Elongated diagonal progression (`T4 → Mid → T5`) plus painted launch chevrons, T5 deck guidance markings, and dual-coded **cyan (T4) / electric magenta (T5)** gimbal anchors communicate tether-chain flow instantaneously at speed. The apex centerpiece crystal uses warm solar-amber so only interactive targets are magenta. | **High.** Wide linear stepped fortress ramp with glowing lava gutters and T4 bastion launch chevrons channels movement unmistakably; hollow **ice-cyan (`#38F2FF`, T4) → electric magenta (`#FF24DB`, T5)** shackle hoops pop sharply against dark basalt and molten lava. |
| **Vertex / Part Cost** | **Moderate–High** (`383` objects, `21,326` verts, `19,381` faces). Optimized collar/torus tessellation and merged column flutes keep weight lean, though **material-merging on Roblox Studio import is recommended** to reduce draw calls. | **Efficient** (`425` objects, `12,946` verts, `10,862` faces). Clean lattice pylons, articulated stepped plinths, flat truss decks, and low-poly diamond crystals keep vertex weight lean; **material-merging on Roblox Studio import is recommended** to reduce draw calls across the `425` sub-objects. | **Lowest Part & Vertex Cost** (`269` objects, `12,028` verts, `11,654` faces). Lowest object count and flat-shaded chiseled chamfers make it the lightest kit to import. |
| **Lighting Dependency** | **Low.** Bright sunlit limestone and warm brushed gold stay readable even under flat Roblox Future/ShadowMap defaults. | **Moderate.** Relies on crisp sky contrast and emissive cyan/magenta anchors so cobalt hulls don't flatten in dim lighting. | **Moderate–High.** Dark obsidian/basalt monoliths rely on cool slate-blue rim fill, low bay bounce, forged-bronze plinth trim rails, and molten underglow to keep silhouettes and recessed bays legible. |
| **Visual Identity & Landmark Fit** | Iconic bright solarpunk atrium / sanctuary vibe; best match if the game shifts sunlit and botanical. | Sleek sci-fi aerial shipyard → apex solar observatory; strongest vertical silhouette (`25.02 m` span) and clearest T4→T5 dual-color progression. | Dramatic dark-forge stronghold; strongest contrast and mood for high-stakes ascent/boss arenas. |

### Recommended Pick
**Primary Pick: Option B (`option_b.py` — Twilight Cobalt Staggered Cantilevered Towers)**  
- **Rationale:** Option B delivers the best combined **gameplay readability + Roblox asset efficiency** for a grapple/long-tether progression zone. Its diagonal sightline, painted launch-deck chevrons, matching articulated T5 observatory deck markings, sleek tapered ship-hull prow, multi-tier foundation plinths, gleaming burnished-gold solar-disc ring with a distinct warm luminous solar-amber centerpiece crystal framed cleanly against cool twilight cobalt sky, and unmistakable **cyan (T4) → electric magenta (T5)** interactive anchor dual-coding let players read the entire traversal route in one glance at `12,946` vertices. **Roblox Studio import note:** merge static meshes by material on export/import to minimize draw calls from the `425` sub-objects.  
- **Runner-up / Biome Alternate:** **Option A** if stakeholders prioritize a bright sunlit daytime hub with lowest lighting risk (**Roblox Studio import note:** merge static meshes by material on export/import to minimize draw calls from the `383` sub-objects); **Option C** if stakeholders want a dramatic high-contrast boss/forge tier with the lowest total part count (`269` objects).

## Rendering, Linear Color, Denoising & Structural Verification Pipeline
- **Linear RGB Color Conversion (`srgb_to_linear`):** All three scripts convert sRGB material colors (`#F28E48`, `#FFD84E`, limestone, cobalt, copper, dark bronze, foliage, terracotta, dummy) into scene-linear RGB via exact sRGB EOTF before assigning to Principled BSDF sockets.
- **Master PNGs (`960x540`):** Rendered via Cycles CPU at `160` samples, `use_adaptive_sampling = True`, `adaptive_threshold = 0.008`, `caustics_reflective = False`, `caustics_refractive = False`, `max_bounces = 2`, `diffuse_bounces = 1`, `glossy_bounces = 1`, `transmission_bounces = 1`, `transparent_max_bounces = 2`, `filter_glossy = 1.5`, `sample_clamp_direct = 5.0`, `sample_clamp_indirect = 1.5`, guarded `Filmic` (`Medium High Contrast`).
- **Post-Render Denoise:** Each script runs `cv2.fastNlMeansDenoisingColored(img, None, h=6, hColor=6, templateWindowSize=7, searchWindowSize=21)` (with `cv2.bilateralFilter` fallback) on the `960x540` PNG prior to JPEG export.
- **Compressed JPEGs (`640x360`):** Progressive RGB LANCZOS-downsampled JPEGs, all strictly under the `35,000`-byte deliverable cap (`14,687 B` – `23,950 B`).
- **Genuine Grounding Check:** All three scripts compute exact vertex world-space AABBs for every mesh object and run a BFS graph-connectivity traversal starting from grounded base objects (`bmin.z <= global_min_z + 0.25 m`) with `contact_tolerance_m = 0.15`. All three report `floating_objects: []` and `zero_floating: true`.
- **Consistent Dual-Coded Grapple Affordance:** All three options (**A, B, and C**) cleanly dual-code **T4 (cyan: `#00F0FF` / `#38F2FF`) → T5 (electric magenta: `#FF24DB`)** exclusively for interactive grapple anchors.

## Option Breakdown & Key Polish Details

### Option A — Sunlit Solarpunk Terraced Spiral (`option_a.py`)
- **Spatial Flow:** Curved ascending spiral sweeping around a central sunlit sapphire-blue pool: T4 dock (`z = 0.0`) → viaduct (`z = 4.5`) → mid terrace with a smooth flush 12-step tapered connecting apron (`Mid_Terrace_ApronStep_00..11`, aligned to `r = 5.80..9.58`, `a0 = 56°..84°`) flowing seamlessly into `Spiral_Ramp_B` framed by a continuous sloped brass outer curb (`Spiral_Ramp_B_OuterCurb`) → T5 ring gallery & trunnion-mounted interlocking solar-gold astrolabe (`z = 11.0`, finial `18.625 m`).
- **Material & Silhouette Details:**
  - **Sculpted Brushed-Gold Columns:** Classical stepped octagonal stone plinths, bronze torus base collars/astragals, necking rings, flared bronze echinus + stone abacus capitals, and merged vertical flute ribs (`Flutes` single mesh per column) with warm brushed `solar_gold` (`roughness = 0.29`) lit by a `Warm_Gold_Bounce` fill from the shaded side.
  - **Articulated T5 Gallery Slab:** `T5_Ring_Gallery` features 8 radial brass paving seams (`T5_Gallery_Seam_0..7`), a concentric brass mid-ring inlay (`T5_Gallery_MidSeam`), and a low stepped outer limestone curb (`T5_Gallery_StepCurb`).
  - **Dual-Coded Anchors & Clear Framing:** All 4 omnidirectional double-halo grapple anchors sit cleanly on outer rims (`Grapple_T4_Dock` at `(-2.8, -10.0, 0.0)` left of the central column base beside `ScaleDummy_T4`, `Grapple_LowerMid` at `(9.1, 1.5, 2.38)`, `Grapple_MidTerrace` at `(-8.5, 2.25, 7.68)`, and `Grapple_T5_Approach` at `(-5.85, 0.0, 11.0)`). T4 anchors glow crisp `#00F0FF` cyan; T5 apex anchors glow `#FF24DB` electric magenta.
  - **Deepened Sapphire Pool:** `Sapphire_Pool` (`(0.03, 0.24, 0.44)` → `(0.05, 0.40, 0.56)`, restrained emission `0.20`) gives rich contrast so `#00F0FF` cyan grapple anchors pop unmistakably without competing against bright turquoise water.
  - **Lower Drum & Core Relief:** Horizontal limestone belt courses, undercut brass drip trim rings, and recessed arch/pilaster relief panels around both outer drum and octagonal central core.
  - **Solarpunk Terracotta Planters:** Layered terracotta planter beds planted with alternating dark/light emerald multi-tiered faceted cypress and accent botanical tufts.
- **Roblox Studio Import Note:** Merge static meshes by material on export/import to minimize draw calls from the `383` sub-objects.

### Option B — Twilight Cobalt Staggered Cantilevered Towers (`option_b.py`)
- **Spatial Flow:** Elongated diagonal staggered skyline connected by two steel Warren-truss bridges: T4 launch hull (`z = 0.0`) → twin skeletal pylon masts (`z = 8.8`) & mid gantry (`z = 7.5`) → T5 octagonal observatory & monumental upright burnished-gold solar-disc ring (`z = 12.5`, tip `21.42 m`).
- **Material & Architectural Details:**
  - **Articulated Underside Foundations:** Chamfered basalt foot plates, stepped plinth tiers, recessed cobalt/steel trim bands, and diagonal structural gusset buttresses beneath T4 (`T4_Base_Foot`), mid gantry (`Mid_Pier_Plinth`), and T5 (`T5_Base_Plinth`).
  - **Burnished-Gold Solar-Disc Ring & Disambiguated Core:** Rich warm burnished gold `(1.0, 0.78, 0.24)` (`metallic = 0.96`, `roughness = 0.17`, `coat = 0.25`) with outer/inner flange bevel ribs and 8 radial steel clamp collars. Inside the ring, `T5_Core_Crystal` uses a distinct warm luminous solar-amber emission material (`solar_core`, `(1.0, 0.72, 0.18)`) so **only** interactive T5 grapple anchors are electric magenta. Hero camera (`(9.5, -42.5, 13.0)` → `(-0.8, 0.0, 8.2)`, `23.5 mm`) provides generous margin beneath `T4_Base_FootPlate`, while the twilight peach horizon band (`From Min = -0.36`, `From Max = -0.02`) sits low behind the mid-tower gap so the entire gold solar-disc ring reads cleanly against rich cool twilight cobalt blue.
  - **Matched Upper & Lower Deck Articulation:** Both `T4_Deck_Main` and `T5_Observatory_Deck` feature recessed panel seam strips, matte orange perimeter/runway markings, and crisp launch/guide inlays (T4 launch chevrons + bolted cable-conduit boxes + tapered beveled prow nose; T5 octagonal orange band + gold directional guide bars).
  - **Anchor Readability & Arm Proportions:** Clean dual-coding with **cyan (T4)** and **electric magenta (T5)** diamond crystals pinned inside dual orthogonal gimbal rings on steel mast arms. `Anchor_T4_Cyan_A` uses a thickened `arm_radius = 0.175` mast arm matching the heavy deck framing, and `Anchor_T5_Magenta_B` is offset upward/outward (`arm_vec = (-2.0, 1.4, 2.8)`) for clean separation from the upper Warren-truss bridge and deck rim.
- **Roblox Studio Import Note:** Merge static meshes by material on export/import to minimize draw calls from the `425` sub-objects.

### Option C — Brutalist Volcanic Forge Stepped Fortress Bridge (`option_c.py`)
- **Spatial Flow:** Wide stepped diagonal basalt fortress ramp over dual recessed molten magma channels (`Lava_River_North`, `Lava_River_South`): T4 bastion (`z = 0.0`) → crane chasm (`z = 4.2`) → mid anvil terrace (`z = 7.0`) → T5 stepped obsidian/gilded-brass ziggurat (`z = 11.5`) crowned by concentric armillary orrery (`18.37 m`).
- **Material & Lighting Details:**
  - **Articulated Outer Rock Plinth & Edge Contrast:** Crisp single-segment flat-shaded chamfers (`0.02–0.04`, `bevel_segments = 1`, `smooth = False`) framing dual recessed magma rivers, paired with stepped corner buttresses (`Gorge_CornerBut_*`), rhythmic bronze-capped perimeter rim piers (`Gorge_RimPier_*`, `Gorge_RimCap_*`), and thin forged-bronze perimeter trim rails (`Gorge_Plinth_Rail_*`) along the upper outer edges of `Gorge_Plinth_Lower`. Background horizon nadir contrast is gently lifted (`(0.13, 0.09, 0.10)`) so the lower dark-basalt plinth silhouette pops crisply.
  - **T4 Bastion Launch Deck Detail:** Recessed obsidian deck seam strips (`T4_DeckSeam_*`), matte forged-copper edge runners (`T4_LaunchEdge_*`), and forward-pointing matte amber/copper launch chevrons (`T4_Chevron_*`) on the T4 bastion deck (`x = -11.5, z = 0.0`) communicate launch direction toward the chasm ramp immediately.
  - **Lifted Rear Bay Depth:** Restrained linear basalt/obsidian values, cool slate-blue rear rim fills (`Rear_Slate_Fill` at `3200`, `Rear_NW_Rim` at `1600`), and low `Rear_Bay_Bounce` (`750`) reveal clear chamfered depth across rear monolith bays while keeping dark volcanic atmosphere.
  - **Softer Ramp Tread Finish:** Dedicated matte `tread_bronze` (`metallic = 0.58`, `roughness = 0.64`) on `Chasm_Ramp_Tread_*` and `Ramp_Mid_T5_Tread_*` eliminates distracting alternating dark/bright specular banding.
  - **Dual-Color Unobstructed Shackles:** T4-side shackles (`Shackle_T4_Bastion`, `Shackle_Crane_S`, `Shackle_Crane_N`) use crisp `#38F2FF` ice-cyan hollow inner target rings, while T5-side shackles (`Shackle_Mid_Approach`, `Shackle_T5_Approach`) use high-contrast `#FF24DB` electric magenta rings that pop instantly against both dark basalt and orange lava. `Shackle_T5_Approach` uses a thickened `boom_radius = 0.26` angled boom arm matching the brutalist masonry weight. `Shackle_Mid_Approach` is offset outward to `(2.2, -7.2, 9.2)` and `Mid_Brazier_*` shifted inward to `(5.6, ±3.2, 7.0)` for clean shackle silhouettes free of brazier overlap.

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
