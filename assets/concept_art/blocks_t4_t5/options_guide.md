# T4 & T5 Modular Room Kit Concept Options

Headless Blender 3.4.1 / 5.x compatible architectural massing showcase for **T4 Aether Shipyard** and **T5 Sun-Astrolabe**, featuring three genuinely distinct 3D spatial topologies, strong verticality (T4 → T5 apex), zero floating pads/anchors, a stylized `~1.4m` Roblox-proportion scale figure on every T4 launch deck, and exact `src/ReplicatedStorage/Shared/GameConfig.luau` grounding.

All renders are `CYCLES` CPU `960x540` @ `96` samples (`use_adaptive_sampling = True`, `adaptive_threshold = 0.015`, `sample_clamp_direct = 8.0`, `sample_clamp_indirect = 4.0`, `filter_glossy = 1.0`, `use_denoising = False`), filtered on `960x540` with an edge-preserving OpenCV bilateral filter (`d=9, sigmaColor=36, sigmaSpace=7` on Option A for smooth limestone piers; `d=7, sigmaColor=28, sigmaSpace=5` on Options B and C) to eliminate Cycles speckle/grain while preserving crisp silhouettes, then `LANCZOS`-downsampled to progressive RGB `640x360` JPEGs (`subsampling=2`, `optimize=True`, `<= 35,840 bytes`) with zero UI/text overlays.

## Grounding Constants (`GameConfig.luau`)

| Parameter | T4 Aether Shipyard | T5 Sun-Astrolabe |
| :--- | :--- | :--- |
| Grid cell scale | `CELL_STUDS = 48` (`M_TO_STUDS = 3.57`, 1 cell ≈ `13.45 m`) | `CELL_STUDS = 48` (`M_TO_STUDS = 3.57`, 1 cell ≈ `13.45 m`) |
| Elevation (`y`) | `y = 256` | `y = 404` |
| Layout grid | `W=9, H=9`, `minRooms=6, maxRooms=8`, `radius = 216` | `W=9, H=9`, `minRooms=5, maxRooms=7`, `radius = 216` |
| Signature color | `RGB(242, 142, 72)` (`#F28E48`) | `RGB(255, 216, 78)` (`#FFD84E`) |
| Traversal mechanic | **Grapple** (`GRAPPLE_DIST = 22.0m`, `GRAPPLE_ACCEL = 11.0`) | **Apex / Long Tether** (`grappleDist = 32.0m`, `grappleAccel = 16.0`, `dashCd = 0.55`, `dashCancel = true`, `grappleResetLeap = true`) |

## Option Comparison

| Dimension | Option A: Sunlit Solarpunk Terraced Spiral | Option B: Twilight Cobalt Staggered Cantilevered Towers | Option C: Brutalist Volcanic Forge Stepped Fortress Bridge |
| :--- | :--- | :--- | :--- |
| **Script** | `option_a.py` | `option_b.py` | `option_c.py` |
| **Renders** | `option_a_hero.jpg`, `option_a_overview.jpg` | `option_b_hero.jpg`, `option_b_overview.jpg` | `option_c_hero.jpg`, `option_c_overview.jpg` |
| **3D Spatial Topology** | Curved ascending **spiral** sweeping around a central sunlit turquoise pool & void | Elongated **diagonal staggered multi-tower skyline** connected by steel truss bridges | Wide monumental **stepped diagonal fortress ramp** over dual glowing lava channels |
| **Verticality (`z`)** | T4 dock `z=0.0` → viaduct `z=4.5` → mid terrace `z=6.8` → T5 astrolabe `z=11.0` (finial `z=18.49`) | T4 hull `z=0.0` → twin pylons `z=8.8` → gantry `z=7.5` → T5 solar-disc spires `z=12.5` (tip `z=21.43`) | T4 bastion `z=0.0` → crane chasm `z=4.2` → anvil `z=7.0` → T5 ziggurat `z=11.5` (orrery `z=18.27`) |
| **Bounding Box (`dx × dy × dz`)** | `22.9 × 22.9 × 23.64` (`[-11.45, -11.45, -5.15]`..`[11.45, 11.45, 18.49]`) | `32.22 × 23.94 × 25.23` (`[-16.11, -11.97, -3.8]`..`[16.11, 11.97, 21.43]`) | `36.0 × 26.0 × 22.37` (`[-18.0, -13.0, -4.1]`..`[18.0, 13.0, 18.27]`) |
| **Mesh Complexity (`MASSING_STATS`)** | `273` objects / `10,724` verts / `9,316` faces | `570` objects / `11,582` verts / `8,384` faces | `180` objects / `5,370` verts / `5,184` faces |
| **Sky & Mood** | Rich cerulean zenith to warm horizon (`bg=0.50`), crisp sunlit ivory & brass shadows | `ShaderNodeMapRange`-mapped warm peach/magenta twilight glow behind mid-frame silhouettes to cobalt zenith (`bg=0.72`), lifted cobalt & slate-blue rim | `ShaderNodeMapRange`-mapped deep charcoal → fiery ember-amber/crimson horizon glow → dark smoky indigo (`bg=0.95`), visible in both hero & opposite-azimuth overview |
| **Grapple Anchor Style** | `#00F0FF` cyan rings mounted proudly on both faces of deep navy/dark-bronze solid halo collars | Dual-coded cyan (T4) & rich electric magenta (T5) diamond crystals pinned inside structural gimbal rings | Enlarged (`1.2×`) luminous ice-cyan (`#38F2FF`) orbs inside dark-bronze octagonal cages on forged-copper arms |
| **Grounding & Scale** | Spiral piers & central T5 column seated on multi-tier faceted limestone & brass retaining ring; `1.4m` Roblox dummy on T4 deck | All pylons & towers seated on steel foundation plate; zero floating pads/anchors; `1.4m` dummy on T4 | Articulated monolithic bastion, ramp piers & ziggurat seated on volcanic floor slab; opposite diagonal overview (`(-26.0, 29.0, 27.5)`); `1.4m` dummy on open T4 corner |
| **Best Strength** | Airy daylight readability, iconic terraced spiral flow, crisp stepped basin & gilded trims, sculpted wing-sails | Highest silhouette drama, clearest dual-color T4/T5 tether coding, vivid peach/magenta twilight horizon separation | Monumental articulated basalt fortress walls with dim ember vents (`2.2`), cyan-over-magma hierarchy, opposite-side overview clarity |
| **Key Trade-off** | Higher curved-segment part count; cyan collars rely on dark backing for daylight contrast | Skeletal truss count (`570` objects) should be merged/instanced for Roblox mobile draw calls | Heavy brutalist volcanic tone feels more industrial/forge-like than celestial for a "Sun-Astrolabe" T5 |

## Modular Piece Inventory & Roblox Collision Notes

### Option A — Sunlit Solarpunk Terraced Spiral
- **Deck**: Circular ivory/terracotta pontoon dock (`T4_Deck_*`) & turquoise-inlaid citadel disc (`T5_Lower_Disc`, `T5_Turquoise_Inlay`), grounded by multi-tier faceted limestone & gilded-brass retaining ring (`Foundation_Rim_Lower/Mid/Top/Brass/Inner_Brass`, `Foundation_Pilaster_*`).
- **Gantry**: Curved brass crane booms with knee braces (`Anchor_*_boom`, `Anchor_*_brace`) & sculpted tapered airfoil wing-sails (`T4_Sail_A/B`, `Mid_Sail`).
- **Anchor**: `#00F0FF` double-sided cyan ring inside deep navy/dark-bronze backing collar (`Anchor_*_collar`, `Anchor_*_cyan_ring_f/b`).
- **Bridge**: Curved ascending spiral decks (`Viaduct_Low`, `Viaduct_Step`, `Spiral_Upper`) with brass parapet rails & grounded piers.
- **Astrolabe**: 8 fluted solar-gold columns, upper ring gallery, trunnion-mounted interlocking rings & finial beacon (`T5_Astrolabe_*`).

### Option B — Twilight Cobalt Staggered Cantilevered Towers
- **Deck**: Chamfered lifted-cobalt launch hull (`T4_Launch_Hull`), amber-trimmed mid gantry (`T4_Gantry_Deck`), octagonal observatory (`T5_Observatory_Deck`).
- **Gantry**: Twin grounded skeletal pylon masts (`Pylon_Left`, `Pylon_Right`) with overhead crossbars and `Gantry_Support_Tower`.
- **Anchor**: Cyan (T4) & magenta (T5) diamond crystals pinned inside dual-axis structural gimbals on mast arms (`Anchor_*_crystal`, `Anchor_*_gimbal_*`).
- **Bridge**: Grounded diagonal steel truss walkways with amber/gold edge trims (`Bridge_Launch_Mid`, `Bridge_Gantry_T5`).
- **Astrolabe**: Twin inclined steel/gold spires bracing a monumental upright gold solar-disc ring with cyan inner ring (`T5_Solar_Disc_*`).

### Option C — Brutalist Volcanic Forge Stepped Fortress Bridge
- **Deck**: Beveled obsidian/basalt bastion (`T4_Bastion_*`) with corner buttresses, clear corner scale dummy (`ScaleDummy_T4`), mid anvil terrace (`Mid_Anvil_*`), dual recessed lava rivers (`Lava_River_*`).
- **Wall Articulation**: Stepped vertical basalt pilasters, diagonal buttresses, horizontal belt courses, and dim recessed ember vents (`emission_strength = 2.2`) on `Mid_Anvil_Base` and all four faces of `T5_Foundation`.
- **Gantry**: Monumental forged-copper twin crane arms straddling the chasm (`Crane_Arm_L/R`, `Crane_Arch_Top`) + corner forge braziers (`*_Brazier_*`).
- **Anchor**: Ice-white/cyan orbs inside dark-bronze octagonal cages on forged-copper cantilever arms (`Orb_*_arm`, `Orb_*_cage_*`, `Orb_*_orb`).
- **Bridge**: Steep stepped basalt ramp monoliths (`Ramp_Step_*`, `Ramp_Pier_*`) lit by recessed molten-amber forge slits & ember kerbs.
- **Astrolabe**: Stepped obsidian/gilded-brass ziggurat (`T5_Ziggurat_*`) crowned by trunnion-anchored concentric armillary orrery (`T5_Orrery_*`).

> **Roblox Implementation Note (`CanCollide = false`):** Set `CanCollide = false` (and `CanTouch = false` / `CanQuery = false` unless needed for grapple raycasting) on all decorative non-walkable rings, astrolabe/orrery gimbal hoops, wing-sail fins, halo collars, emissive lava strips, and tether markers so player collisions stay crisp on decks, ramps, and solid structural piers.

## Asset Checklist

- **Option A**: `option_a.py` · `option_a_hero.jpg` · `option_a_overview.jpg`
- **Option B**: `option_b.py` · `option_b_hero.jpg` · `option_b_overview.jpg`
- **Option C**: `option_c.py` · `option_c_hero.jpg` · `option_c_overview.jpg`

## Recommendation

**Recommended: Option A (`Sunlit Solarpunk Terraced Spiral`)** for the core visual direction, pairing its iconic ascending spiral topology, crisp multi-tier faceted basin ring, daylight clarity, and sculpted wing-sails with **Option B's dual-color anchor coding** (cyan primary vs. magenta/gold long-tether accent on T5 `grappleDist = 32.0m` spans). Option A creates the cleanest spatial narrative from T4 (`y = 256`) to the elevated T5 apex (`y = 404`), and its dark navy/bronze halo collars ensure `#00F0FF` grapple beacons pop unmistakably during high-speed chaining (`GRAPPLE_ACCEL = 11.0` → `16.0`, `dashCd = 0.55`, `grappleResetLeap = true`). For maximum mobile Roblox triangle economy (`5,184` faces with full wall articulation), **Option C** remains the lightest massing base if a darker volcanic forge aesthetic is ever preferred.
