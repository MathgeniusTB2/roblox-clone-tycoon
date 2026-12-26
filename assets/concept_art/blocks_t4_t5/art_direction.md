# Art Direction & Architectural Mood Spec — Tier 4 (`Aether Shipyard`) & Tier 5 (`Sun-Astrolabe`)

> **Task:** `tycoon-concept-blocks-t4-t5` · **Repo:** `MathgeniusTB2/roblox-clone-tycoon` (branch `gemini/tycoon-concept-blocks-t4-t5`)  
> **Ground-Truth Sources:** `src/ReplicatedStorage/Blocks/T4/PackA.luau` (`t4_a01..t4_a09`), `src/ReplicatedStorage/Blocks/T5/PackA.luau` (`t5_a01..t5_a10`), `WORLD_TIERS[4]` (`#F28E48` / `RGB(242,142,72)`), `WORLD_TIERS[5]` (`#FFD84E` / `RGB(255,216,78)`), `LightingStyle = Enum.LightingStyle.Realistic` (Rojo 7.8.1).  
> **Image Generation Tool Status:** Parent-session `image_gen:generate_image` returned an out-of-quota error (`PIVOT_REASON_AUREUS_IMAGE_GENERATION_OUT_OF_QUOTA`). Per the Image Quota Fallback protocol, all 3 cohesive 16:9 concept art views are perfected below as ready-to-render prompts for the Coordinator upon `in_review` handoff (see [Concept Sheet Manifest](#8-concept-sheet-manifest--ready-to-render-169-prompts)).

---

## 1. Design Vision & Emotional Arc

High-altitude progression from **Tier 4 (`y=256`)** to **Tier 5 (`y=404`)** delivers the game's climactic architectural contrast—moving players from heavy, riveted industrial flight mechanics into radiant, weightless celestial mastery.

| Attribute | Tier 4 — `Aether Shipyard` | Tier 5 — `Sun-Astrolabe` |
| --- | --- | --- |
| **Altitude & Envelope** | `y = 256` · `68×68` studs · `Y ∈ [-6, +38]` | `y = 404` · `68×68` studs · `Y ∈ [-6, +38]` |
| **Signature Tier Color** | `#F28E48` / `RGB(242, 142, 72)` (Copper-Amber) | `#FFD84E` / `RGB(255, 216, 78)` (Zenith Sun-Gold) |
| **Emotional Register** | Grounded industrial sky-dock verticality; tactile tension, heavy engineering, working warmth at dusk | Climactic celestial transcendence; serene monumental symmetry, precision clockwork, luminous clarity |
| **Dominant Form Language** | Rectilinear girders, diagonal A-frames, horizontal riveted cisterns, timber skiff hulls, taut guy-cables | Concentric rings, meridian arches, tilted ecliptic hoops, 8-pillar rotundas, faceted obsidian/glass mirrors, blade prows |
| **Grapple Anchor Silhouette** | Chunky suspended `Block` (`3.0×3.0×3.0`) crane-hook cube at `Y = 15.6..19.6` | Radiant floating `Ball` (`3.0×3.0×3.0`) solar-node orb at `Y = 14.4..26.0` |
| **Grapple Reach Alignment** | `GRAPPLE_DIST = 22.0 m` (`≈ 78.5` studs at `M_TO_STUDS = 3.57`) | Apex `GRAPPLE_DIST = 32.0 m` (`≈ 114.2` studs at `M_TO_STUDS = 3.57`) |
| **Sky & Atmosphere Feel** | Sunlit copper/peach sky-altitude dusk over warm golden-orange cloudbanks | High-altitude twilight-azure zenith melting into radiant solar-gold horizon |

---

## 2. Complete Color Palette & Whitelist Material Mapping

All room geometry MUST use **only** the 4 Roblox primitives (`Block`, `Wedge`, `Cyl`, `Ball`) and **only** the 14 whitelist materials (`sand, wood, slate, metal, steel, gold, dark, stone, water, leaf, glass, lantern, accent, anchor`). Contrast ratios below are computed via WCAG 2.1 relative luminance.

### 2.1 Tier 4 — `Aether Shipyard` Palette

*Primary Dark Structural Reference:* `dark` `#2A2524` · *Primary Walkable Deck Reference:* `metal` `#5E646C`

| Material (`m`) | Hex | RGB | Role in `T4/PackA` | Contrast vs `dark` | Contrast vs `metal` | Usage & Value Notes |
| --- | --- | --- | --- | :---: | :---: | --- |
| `metal` | `#5E646C` | `RGB(94, 100, 108)` | Primary deck plates, cross-walkways, catwalks, wharves | 2.53:1 | 1.00:1 | Mid-value cool gunmetal base keeps warm timber/brass accents readable |
| `steel` | `#8C95A0` | `RGB(140, 149, 160)` | A-frame legs, box-girder rails, jib booms, crane towers, gantry frames | 4.98:1 | 1.97:1 | Lighter brushed alloy separates load-bearing trusses from floor plates |
| `dark` | `#2A2524` | `RGB(42, 37, 36)` | Deep keels (`Y=-4.75`), plinths, saddle cradles, pit curbing, cables, smokestacks | 1.00:1 | 2.53:1 | Heavy grounded soot-iron; frames emissives and anchors for high contrast |
| `slate` | `#4A4E54` | `RGB(74, 78, 84)` | Secondary cargo crates, maintenance pads, foundry base deck (`t4_a05`) | 1.81:1 | 1.40:1 | Matte industrial charcoal breaks up large specular metal expanses |
| `wood` | `#8B5E3C` | `RGB(139, 94, 60)` | Sky-skiff hull, cradle ribs, cargo crates, crow's-nest deck, barge deck, pier | 2.71:1 | 1.07:1 | Warm weathered shipyard timber supplying organic warmth |
| `sand` | `#E6D3B3` | `RGB(230, 211, 179)` | Angled canvas sails (`t4_a02`, `c=false`) | 10.32:1 | 4.08:1 | Unbleached cream sailcloth; high silhouette readability against dusk sky |
| `gold` | `#D69E45` | `RGB(214, 158, 69)` | Brushed brass winch drums, mooring bollards, cistern drums, slew rings, rail trim | 6.36:1 | 2.51:1 | Warm metallic trim signifying mechanical focal points |
| `water` | `#3E6B7E` | `RGB(62, 107, 126)` | Recessed barge loading slip basin (`t4_a07`, `tr=0.25`, `c=false`) | 2.60:1 | 1.03:1 | Cool muted harbor teal; creates warm-vs-cool contrast under brass bollards |
| `glass` | `#8CB8CC` | `RGB(140, 184, 204)` | Crane operator cab windows (`t4_a09`, `tr=0.3`, `c=false`) | 7.09:1 | 2.80:1 | Tinted sky-reflective glazing; kept minimal to preserve industrial solidity |
| `lantern` | `#FFB347` | `RGB(255, 179, 71)` | Work-lamp globes, smokestack crowns, slag channels (`t4_a05`), firebox slits | 8.49:1 | 3.35:1 | Warm amber emissive; always seated in dark iron housings or recessed channels |
| `accent` | `#F28E48` | `RGB(242, 142, 72)` | Hazard strips (`c=false`), pit curbing lines, catwalk safety rails, jib underside strip | 6.29:1 | 2.49:1 | Exact `WORLD_TIERS[4]` copper-orange; strictly linear sightline guide rails |
| `anchor` | `#FFD24C` | `RGB(255, 210, 76)` | Suspended `3.0×3.0×3.0` `Block` crane-hook grapple nodes (`Y=15.6..19.6`) | **10.50:1** | **4.15:1** | Brightest structural element in T4; unambiguous pop against dark trusses |
| `stone` | `#6E6A65` | `RGB(110, 106, 101)` | Optional ballast weights / heavy masonry piers (Pack B/C expansion) | 2.82:1 | 1.11:1 | Warm concrete-gray ballast; avoid large flat expanses in T4 |
| `leaf` | `#556B4E` | `RGB(85, 107, 78)` | Minimal/unused in `T4/PackA` (reserve only for rare planter/cargo crate props) | 2.59:1 | 1.02:1 | Keep muted olive if ever used; never introduce lush jungle foliage |

### 2.2 Tier 5 — `Sun-Astrolabe` Palette

*Primary Dark Structural Reference:* `dark` `#1D202A` · *Primary Walkable Deck Reference:* `sand` `#EAE0CE`

| Material (`m`) | Hex | RGB | Role in `T5/PackA` | Contrast vs `dark` | Contrast vs `sand` | Usage & Value Notes |
| --- | --- | --- | --- | :---: | :---: | --- |
| `sand` | `#EAE0CE` | `RGB(234, 224, 206)` | Primary ivory marble cross-avenues, outer promenades, stepped dais | **12.42:1** | 1.00:1 | Luminous warm-ivory stone; immediately reads as walkable path from above |
| `dark` | `#1D202A` | `RGB(29, 32, 42)` | Obsidian inlays, recessed pool beds, corner bays, clockwork pit floor, plinths | 1.00:1 | **12.42:1** | Deep blue-black obsidian; maximum luxury contrast with gold & ivory |
| `slate` | `#3F4657` | `RGB(63, 70, 87)` | Secondary corner bays, structural keels (`Y=-5`), bridges, obelisk shafts, pylons | 1.72:1 | 7.21:1 | Cool twilight blue-slate; bridges obsidian shadow and sky tone |
| `gold` | `#E6B83A` | `RGB(230, 184, 58)` | Meridian arches, ecliptic rings, 8-pillar colonnade, cogs, blade, trim inlays | **8.73:1** | 1.42:1 | Polished sun-gold; dominant vertical and overhead hero silhouette material |
| `anchor` | `#FFF07A` | `RGB(255, 240, 122)` | Elevated `3.0×3.0×3.0` `Ball` solar-node grapple orbs (`Y=14.4..26.0`) | **13.93:1** | 1.12:1 | Requires dark sky/obsidian/gold halo backing (never bare `sand` marble) |
| `lantern` | `#FFD84E` | `RGB(255, 216, 78)` | Sun-gem core (`t5_a04`), eclipse corona (`t5_a06`), zenith stars, tripod braziers | 11.75:1 | 1.06:1 | Exact `WORLD_TIERS[5]` solar gold; heroic focal beacons |
| `accent` | `#FFBA2B` | `RGB(255, 186, 43)` | Boost pad discs (`Cyl`, `5.4×5.4`), sundial major ticks, star inlay dots, blade strip | 9.53:1 | 1.30:1 | Deeper radiant amber-gold; separates interactive pads from marble floor |
| `glass` | `#89C2E8` | `RGB(137, 194, 232)` | Mirror pool quadrants (`t5_a06`, `tr=0.34`), gear viewing decks (`t5_a10`, `tr=0.48`), balustrades (`t5_a03`, `tr=0.45`) | 8.47:1 | 1.47:1 | Sky-tinted crystalline glazing over dark obsidian beds creates mirror depth |
| `water` | `#4A88B8` | `RGB(74, 136, 184)` | Optional reflective basin accent (Pack B/C expansion; prefer `glass` for mirror pools) | 4.26:1 | 2.92:1 | Deep cerulean alternative when softer surface shimmer is desired |
| `stone` | `#9B968D` | `RGB(155, 150, 141)` | Optional weathered celestial plinths / relief carvings (Pack B/C) | 5.53:1 | 2.25:1 | Warm mid-tone limestone for transitional terraces |
| `metal` | `#B8C0CC` | `RGB(184, 192, 204)` | Optional silvered astronomical armillary trim (Pack B/C) | 8.86:1 | 1.40:1 | Keep subordinate to `gold` so T5 stays distinct from T4 steel |
| `steel` | `#7C889A` | `RGB(124, 136, 154)` | Optional structural sub-frames hidden beneath obsidian/gold shells | 4.52:1 | 2.75:1 | Minimal visible use in T5 |
| `wood` | `#7C5A3C` | `RGB(124, 90, 60)` | Unused in `T5/PackA` (reserve only for rare astrolabe desk/scroll props) | 2.62:1 | 4.74:1 | Avoid in structural architecture to preserve marble/gold purity |
| `leaf` | `#5E7B58` | `RGB(94, 123, 88)` | Unused in `T5/PackA` (reserve only for rare clipped sanctuary cypress accent) | 3.44:1 | 3.61:1 | Strictly geometric if ever introduced |

---

## 3. Lighting & Atmosphere Targets (`LightingStyle.Realistic`)

- **Engine Mode:** `LightingStyle = Enum.LightingStyle.Realistic` (Rojo 7.8.1). PBR metallic/roughness response is active, so `gold`, `steel`, and `metal` pick up crisp sky reflections while `dark`, `slate`, and `sand` anchor diffuse bounce.
- **Tier 4 (`Aether Shipyard`) Atmosphere:**
  - **Sky / Horizon:** Sunlit copper-peach dusk (`#E89862` horizon grading to `#6A7B96` upper sky); warm golden-orange cloudbank deck far below `y=256`.
  - **Key vs. Bounce Contrast:** Low-angle warm amber directional sun (`~22°` elevation, `#FFC890`) raking across A-frames and timber hulls; cool slate-blue skylight fill (`#8AA8C4`) inside recessed keel trenches and barge basins (`t4_a07`).
  - **Emissive Budget & Rules:**
    - `lantern` strictly on point fixtures (derrick crown globes `1.2–1.8`, thruster glows `1.9`, masthead beacons `1.6–2.4`, furnace firebox slits `3.2×5.2`, molten slag channels `2.6×14` inset between `dark` curbs).
    - `accent` strictly as thin non-collidable linear safety strips (`0.2–0.5` thick, `0.4–0.6` wide) along chasm rims, cross-aisles, and overhead girder undersides—never large solid glowing walls.
- **Tier 5 (`Sun-Astrolabe`) Atmosphere:**
  - **Sky / Horizon:** High-altitude twilight-azure zenith (`#1E325C` to `#2E5280`) fading into solar-gold horizon (`#FFD875`).
  - **Key vs. Bounce Contrast:** Crisp radiant zenith-warm sunlight (`~38°` elevation, `#FFF2C2`) catching beveled gold meridian edges and mirror pools; deep cool indigo ambient fill (`#4D6491`) carving crisp contact shadows beneath cantilevered balconies and sunken cogs.
  - **Emissive Budget & Rules:**
    - `lantern` concentrated into iconic celestial focal cores (central sun-gem `5.6` sphere in `t5_a04`, corona disk `14.4` in `t5_a06`, obelisk/pylon apex orbs `1.9–3.4`, tripod brazier flames).
    - `accent` reserved for `5.4×5.4` boost pad discs, sundial major hour ticks, blade centerline guides, and subtle portal jamb inlays.
- **Anti-Bloom-Washout Guardrail & Numeric Post-Processing Ceilings (`LightingStyle.Realistic`):** Never stack large flat `lantern` surfaces directly beneath `glass` or adjacent to wide `sand` marble aprons. Always insert a `dark` obsidian or iron collar (`0.6–1.4` studs wide) between bright emissives and adjacent reflective surfaces to preserve crisp geometric edges.
  - **T4 Ceilings:** `BloomEffect.Intensity = 0.28`, `Threshold = 1.15`, `Size = 18`; `Atmosphere.Density = 0.22`, `Haze = 1.4`; `ExposureCompensation = 0.05`.
  - **T5 Ceilings:** `BloomEffect.Intensity = 0.35`, `Threshold = 1.20`, `Size = 22`; `Atmosphere.Density = 0.16`, `Haze = 1.1`; `ExposureCompensation = 0.0` (prevents `#EAE0CE` marble and `#FFF07A` orbs from clipping).

---

## 4. Key Architectural Silhouettes & Modular Primitive Recipes (`PackA` Grounded)

Every preset fits `X, Z ∈ [-34, +34]` (`68×68` studs) and `Y ∈ [-6, +38]`, using **only** `Block` (`B`), `Wedge` (`W`), `Cyl` (`C`/`U`), and `Ball` (`S`).

### 4.1 Tier 4 — `Aether Shipyard` (`src/ReplicatedStorage/Blocks/T4/PackA.luau`)

| Preset ID & Name | Hero Silhouette & Primitive Breakdown | Anchors (`Block` `3×3×3`) |
| --- | --- | --- |
| `t4_a01` **Twin A-Frame Derrick** | Mirrored angled `steel` A-frame `Beam`s (`1.8×1.8`) rising from `dark` bolted bases (`4.2×2.2×4.2`) to `gold` apex blocks (`Y=27.5`); twin-rail overhead bridge (`32×2.2×1.6`) with `accent` strips; central `11×2×11` `wood` sling platform (`Y=4.5`) hung on `0.35` `dark` cables over `24×24` chasm. | `(-6, 17.5, 0)`, `(6, 17.5, 0)` |
| `t4_a02` **Sky-Skiff Drydock** | Recessed keel trench (`dark` floor at `Y=-4`) with angled `wood` cradle ribs; `wood` hull + pointed `Wedge` bow (`9.4×4.4×6.0`); twin `gold` `Cyl` rear thrusters (`3.4×2.8`) with `lantern` `Ball` exhausts; `22`-stud `wood` mast + angled `sand` canvas sails (`c=false`, tilted `-14°` and `-10°`). | `(11.5, 16.5, 0)`, `(-11.5, 17.2, 0)` |
| `t4_a03` **Pulley Cargo Bay** | Four stout `steel` corner columns (`2.6×24×2.6`) supporting twin `40`-stud box-girder rails (`Y=24.5`); massive horizontal `gold` `Cyl` winch drum (`9.5×5.4`) flanked by `dark` flanges (`6.8`); dangling `10×6×10` `wood` crate (`top Y=10.0`) over open `19×19` pit. | `(-11, 18.0, 0)`, `(11, 18.0, 0)` |
| `t4_a04` **Freight Catwalk Maze** | Ground cross-walk (`width 20`) over 4 sunken `dark` pits; stepped `steel`/`slate` stairs climbing to W Mid Catwalk (`Y=7.0`), NW Transfer Deck (`Y=10.5`), and NE Crane Loft (`Y=14.0`, open roof + `gold` console); N & E overhead swing trusses. | `(0, 19.2, -20)`, `(20, 18.2, 0)` |
| `t4_a05` **Foundry Smelter Deck** | Full `slate` casting deck with `metal` cross & twin recessed `lantern` slag channels (`2.6×0.3×14`, `dark` curbs); twin NW/NE `dark` `Cyl` smokestacks (`25×7.6`, `Y=32`) banded in `gold` with glowing firebox slits; overhead smelter catwalk (`bottom Y=14.3`). | `(0, 19.6, -17)`, `(0, 15.6, 16)` |
| `t4_a06` **Rigging Winch Tower** | Compact `8×8` plinth carrying `30`-stud `steel` hoist mast (`Y=33`) with `gold` rings & `2.4` `lantern` masthead; `16×16` `wood` crow's-nest (`bottom Y=14.9`, `top Y=16.5`); crossing upper yardarms (`Y=25.5`/`26.8`); 4 taut diagonal `0.45` `dark` guy-cables to `gold` corner bollards; `wood`/`gold` coiled rope drums. | `(-14, 19.2, 0)`, `(14, 19.2, 0)` |
| `t4_a07` **Barge Loading Slip** | W `wood` pier & E `metal` wharf flanking recessed `20×36` `water` basin (`tr=0.25`, `Y=-2.8`); `gold` `Cyl` mooring bollards; moored `dark`/`wood` barge (`13×2.4×22`) with centered `8×3.8×8` crate; overhead portal towers (`Y=18.2`) with `gold` crossbars. | `(0, 16.0, -8)`, `(0, 16.0, 8)` |
| `t4_a08` **Fuel Tank Platform** | Four quadrant horizontal riveted cisterns (`Cyl` `13.0×6.8` + `Ball` `6.6` endcaps + contrasting `ringMat` bands) alternating `gold`/`steel` on `10.6×2.8×6.2` `dark` bolted saddle cradles; overhead `metal` catwalk (`bottom Y=14.3`) + `25`-stud `gold` `Cyl` fuel manifold arch. | `(0, 18.6, -19)`, `(20, 16.4, 0)` |
| `t4_a09` **Hammerhead Overlook** | Solid NW `steel` crane tower (`6.8×20×6.8`) with `gold` slew ring (`8.8`); `48`-stud diagonal jib boom (`ry=-45°`) with `dark`/`gold` counterweight tail, `gold` stay cables, & `glass` operator cab (`tr=0.3`); NE overlook platform (`Y=11.5`); stacked `steel`/`metal`/`dark` iron ingot pyramids. | `(4, 18.0, 4)`, `(12, 17.8, -16)` |

### 4.2 Tier 5 — `Sun-Astrolabe` (`src/ReplicatedStorage/Blocks/T5/PackA.luau`)

| Preset ID & Name | Hero Silhouette & Primitive Breakdown | Anchors (`Ball` `3×3×3`) |
| --- | --- | --- |
| `t5_a01` **Sundial Terrace** | Cross `sand` marble base with inlaid `29`-stud `gold`/`dark` `Cyl` 12-hour sundial (`major` ticks in `accent`) & angled `gold`/`accent` gnomon (`rx=-28°`); 3 corner `slate`/`gold`/`lantern` obelisks; raised NE Solar Altar (`Y=13.0`) with vertical `gold` halo ring. | `(0, 22.5, -5)` |
| `t5_a02` **Meridian Arch Court** | Four corner `dark`/`gold` footing pedestals launching twin intersecting diagonal `gold` half-arches (`R=26.2`, `±45°`, 9 segments each) meeting at `gold` crown boss (`Y=27.4`) & `3.2` `lantern` `Ball`; N/S elevated crown balconies (`bottom Y=14.2`). | `(0, 20.5, 0)` |
| `t5_a03` **Celestial Bridge Gate** | Twin monumental pylon gates (`Z=±16`, `slate` shafts `21` tall + `gold` lintel `29×2.2×4.0` at `Y=24.9` + `accent` jamb strips); elevated `dark`/`gold` starlight walkway (`bottom Y=14.3`) with `glass` balustrades (`tr=0.45`). | `(0, 20.4, -16)`, `(0, 20.4, 16)` |
| `t5_a04` **Orrery Pedestal** | Stepped `dark`/`sand` marble dais (`18×1.2×18`, `13×1.2×13`); central `5.6` `lantern` `Ball` sun-gem at `Y=14.5`; tilted ecliptic `gold` ring (`R=10.5`, `28°` tilt) + vertical meridian ring (`R=11.6`) + non-solid orbiting `gold`/`glass`/`accent` planets; NE/SW corner balconies (`Y=14.5`/`17.5`). | `(13.5, 22.0, -13.5)`, `(-13.5, 23.5, 13.5)` |
| `t5_a05` **Equinox Spire Steps** | Central `slate` obelisk spire (`Y=35`) with 3 `gold` collars & `3.4` `lantern` `Ball`; 10 spiral ascending `6.8×1.2×6.8` `gold`/`slate` stair slabs (`R=13.8`, `Y=2.0→18.2`) leading to NE Summit Crown Deck (`Y=20.2`). | `(0, 25.0, 12.5)`, `(-12.5, 24.0, -12.5)` |
| `t5_a06` **Eclipse Mirror Pool** | Outer `sand` promenade around `32×32` recessed basin split by `slate`/`dark` cross-walk bridges; 4 quadrant `dark` obsidian floors topped with sky-tinted `glass` mirror plates (`tr=0.34`, `Y=-0.35`); suspended Solar Eclipse Corona (`Y=23.0`: `11.4` `dark` disc + `14.4` `lantern` ring + `15.8` `accent` outer halo + crossed `gold` bars). | `(0, 14.4, 0)` |
| `t5_a07` **Zenith Balance Blade** | Two `slate` A-frame blade cradle pylons straddling E-W corridor (`Z=±12`); narrow `31×1.6×3.4` `gold` speed-blade (`bottom Y=16.2`, `top Y=17.8`) with `accent` centerline & `Wedge` prows (`3.8×1.5×5.6`) off `dark`/`gold` tip decks. | `(-14, 24.5, -6)`, `(0, 26.0, 0)`, `(14, 24.5, 6)` |
| `t5_a08` **Star-Chart Rotunda** | `34`-stud inlaid `gold`/`dark` floor star-chart; open colonnade of 8 slender `18`-stud `gold` `Cyl` pillars (`R=20.0`, ports centered between pairs) + octagonal entablature (`Y=18.6`) + 4 diagonal dome meridian ribs rising to oculus apex (`Y=31.6`) + `3.2` `lantern` zenith star; central floating sanctuary slab (`top Y=15.2`). | `(0, 23.0, 0)` |
| `t5_a09` **Solar Brazier Plaza** | Central hearth medallion (`gold`/`dark`/`accent`); 4 corner tripod braziers (`slate` legs + `gold` `Cyl` bowls + `lantern` flame globes) at `(±20, ±20)`; N/S elevated perches (`bottom Y=14.35`); central anchor haloed by crossed diagonal `gold` diamond bars (`10.5×0.55×0.55`, `±45°/±35°`). | `(0, 20.5, 0)` |
| `t5_a10` **Astrolabe Gear Court** | `36×36` recessed `dark` clockwork pit (`Y=-5.0`) spanned by 4 sky-tinted `glass` viewing decks (`13.6×0.22×13.6`, `tr=0.48`); 2 giant interlocking sunken `gold`/`dark` cogs (`16.5` & `14.5` dia., 8 tooth blocks each at `Y=-2.6`); twin NE/SW elevated brass balconies (`Y=15.5`). | `(0, 20.5, 0)`, `(14, 21.5, -14)`, `(-14, 21.5, 14)` |

---

## 5. Unmistakable Grapple-Anchor Visual Language & Sightlines

| Feature | Tier 4 (`Aether Shipyard`) | Tier 5 (`Sun-Astrolabe`) |
| --- | --- | --- |
| **Anchor Primitive & Size** | `Block` (`3.0 × 3.0 × 3.0` studs) | `Ball` (`3.0 × 3.0 × 3.0` studs) |
| **Elevation Band (`Y`)** | `15.6 .. 19.6` studs (below overhead crane bridges at `22–28`) | `14.4 .. 26.0` studs (elevated cleanly above balconies & blade prows) |
| **Physical Framing Motif** | Vertical `0.40–0.45` `dark` or `gold` drop-hanger cable from overhead steel twin-rail truss, spreader bar, jib boom, or yardarm | Free-floating radiant orb framed symmetrically by crossed `gold` diamond bars (`t5_a09`), intersecting meridian arches (`t5_a02`), dome ribs (`t5_a08`), or eclipse corona (`t5_a06`) |
| **Negative-Space Backing Rule** | Backed by open copper dusk sky or shadowed `dark` structural recess (`10.50:1` contrast) | Backed by deep twilight-azure zenith sky or `dark` obsidian/corona silhouette (`13.93:1` contrast); **never** place bare `anchor` directly over pale `sand` marble (`1.12:1` washout) |
| **Approach Sightlines** | Linear industrial corridors marked on the floor by parallel `accent` hazard strips guiding the eye directly underneath overhead anchors | Radial/axial `sand` marble avenues inlaid with `gold` & `accent` centerline strips pointing straight into central/cardinal portal nodes |
| **Reach Validation (`M_TO_STUDS = 3.57`)** | `GRAPPLE_DIST = 22.0 m` (`≈ 78.5` studs): spans full `68`-stud room diagonal (`≈ 96` studs) in 1–2 crisp chain hops | `GRAPPLE_DIST = 32.0 m` (`≈ 114.2` studs): reaches corner-to-corner across the entire `68×68` room (`96.2` studs) in a single Apex sweep |
| **Anchor vs. Lantern Disambiguation** | Rectangular `Block` (`anchor`) is shape-distinct from round `lantern` globes; no conflation risk | Decorative `lantern` apex spheres (`#FFD84E`, `3.2–3.4`) sit **mounted directly on structural stone/gold plinths or obelisk tips**. Every grappleable `anchor` (`#FFF07A`, `3.0×3.0×3.0` `Ball`) floats **detached in open negative space** with a distinct bright pale-solar tint and, in Stage 2 Pack B/C, a standardized thin crossed `gold` diamond reticle/halo ring so high-speed players never mistake a lamp for a grapple point |

---

## 6. Grounding, Cantilever & Port Clearance Rules

1. **Deep Structural Keels (`Y ∈ [-6, -4]`):**
   - Full-base presets MUST include a recessed structural keel skirt (`T4`: `dark` perimeter keel `1.5–2.0` tall at `Y=-4.75`; `T5`: `slate`/`dark` sub-slab `44×2×44` at `Y=-5.0` or `-4.6`).
   - Open-pit/drydock presets MUST cap recessed floors solidly (`T4` drydock/slip floor at `Y=-4.0..-4.5`; `T5` gear pit at `Y=-5.0`).
2. **Zero Floating Unsupported Slabs:**
   - Every cantilevered deck, overlook, catwalk, or elevated crane loft MUST show visible load-bearing columns, A-frame legs, diagonal struts (`Beam`/`strut`), or bolted saddle cradles connecting directly to `Y=0` base geometry.
   - Exceptions are strictly limited to intentional celestial centerpiece motifs in T5 (`t5_a02` crown balconies, `t5_a08` inner sanctuary slab), which must remain visually framed inside encompassing arches or dome ribs. If a strict physical-grounding QA check is later enabled for Stage 2, builders should connect these slabs to their surrounding arch/rib ring with thin (`0.45`-stud) `gold` tension struts (`c=false`) rather than leaving unlinked geometry.
3. **Unobstructed Cardinal N/S/E/W Port Corridors (`Y=0`, `14`-stud clear overhead):**
   - All 4 cardinal port approaches remain flush at `Y=0` with **no** collidable walls, pillars, bollards, or crates blocking entry.
   - Any overhead bridge, catwalk, lintel, or soaring blade crossing a cardinal avenue MUST keep its **lowest underside at `Y ≥ 14.0`** (e.g., `t4_a05` catwalk bottom `14.3`, `t4_a06` lookout bottom `14.9`, `t5_a02` balcony bottom `14.2`, `t5_a03` walkway bottom `14.3`, `t5_a07` blade bottom `16.2`).
4. **No Hairline Wires:**
   - Minimum beam/cable thickness is **`0.35–0.45` studs** (`c=false` on decorative cables/guy-lines). Never emit sub-`0.25`-stud wire clutter that aliases or vanishes at mid-range camera distances.

---

## 7. Stage 2 Implementation Checklist (for `T4/PackA..C` & `T5/PackA..C` Builders)

- [ ] **Primitives only:** `Block`, `Wedge`, `Cyl`, `Ball` — no external meshes or unions.
- [ ] **Materials only:** exact 14-item whitelist (`sand, wood, slate, metal, steel, gold, dark, stone, water, leaf, glass, lantern, accent, anchor`).
- [ ] **Envelope:** `X, Z ∈ [-34, +34]` (`68×68`), `Y ∈ [-6, +38]`, flat cardinal ports at `Y=0`, overhead clearance `≥ 14.0` studs.
- [ ] **Euler Safety:** For diagonal beams/cables, use `r = {0, ry, rz}` (`Beam` helper in `T4/PackA.luau`) or `strut` helper (`T5/PackA.luau`) to keep XYZ/YXZ rotation parity.
- [ ] **T4 Visual Check:** Gunmetal/steel/dark industrial dominance, warm timber & brushed brass focal points, linear amber `accent` strips, `Block` `3×3×3` `anchor` at `Y=15.6..19.6` visibly hung from overhead steel.
- [ ] **T5 Visual Check:** Ivory `sand` marble avenues, deep `dark` obsidian inlays, polished `gold` arches/gears/rings, sky-tinted `glass` mirrors, `Ball` `3×3×3` `anchor` at `Y=14.4..26.0` backed by sky/dark contrast and golden halos.
- [ ] **Bloom Check:** Keep `lantern` focal and collared by `dark` trim; zero large emissive slabs adjacent to `sand` marble or `glass`.
- [ ] **Grounding Check:** Every elevated industrial platform has legs/A-frames/cradles reaching `Y=0`; recessed underside keel extends to `Y=-6..-4`.

---

## 8. Concept Sheet Manifest & Ready-to-Render 16:9 Prompts

*(Note: Parent-session `image_gen:generate_image` hit quota exhaustion `PIVOT_REASON_AUREUS_IMAGE_GENERATION_OUT_OF_QUOTA`. Coordinator should render these 3 prompts at `aspect_ratio="16:9"` with negative prompt: `text, labels, hex codes, coordinate numbers, UI, watermarks, hyper-realistic foliage, organic clutter, lens flare washout`.)*

### Sheet 1 — `t4_aether_shipyard_hero_16x9` (T4 Establishing Interior View)
- **Target Use:** Key art & lighting reference for `T4/PackA..C` (`Aether Shipyard`, `y=256`).
- **Prompt (16:9):**
  > Stylized low-to-mid-poly Roblox architectural concept art, wide 3/4 interior establishing shot of a dramatic high-altitude industrial sky-dock platform hovering above sunlit golden-orange dusk cloudbanks. Clearly modular geometric construction built strictly from clean blocks, wedges, cylinders, and spheres, with zero hyper-realistic foliage or organic noise. Left and right sides feature massive twin riveted brushed-steel A-frame derrick trusses bolted to dark soot-iron deck plinths, supporting an overhead twin-rail crane bridge lined with thin glowing copper-amber hazard strips. Centered in the recessed drydock cradle sits a sleek weathered-wood sky-skiff hull with a pointed wedge bow, twin brushed-brass cylindrical stern thrusters glowing warm amber, and tall angled unbleached cream canvas sails. Two unmistakable glowing bright gold-amber cube grapple anchors hang symmetrically from dark diagonal derrick cables high in the air against clear negative sky space. Foreground shows an unobstructed flat gunmetal deck corridor with parallel amber guide lines and stacked timber and charcoal-slate cargo crates. Warm low-angle copper-peach sunset key light raking across steel girders with cool slate-blue sky bounce inside the recessed keel trench, crisp physically based metallic sheen, zero text, zero UI, 16:9 cinematic framing.

### Sheet 2 — `t5_sun_astrolabe_hero_16x9` (T5 Establishing Interior View)
- **Target Use:** Key art & lighting reference for `T5/PackA..C` (`Sun-Astrolabe`, `y=404`).
- **Prompt (16:9):**
  > Stylized low-to-mid-poly Roblox architectural concept art, wide 3/4 interior establishing shot of a breathtaking high-altitude celestial sanctuary platform floating above a deep twilight-azure zenith and radiant solar-gold horizon. Clearly modular geometric construction built strictly from clean blocks, wedges, cylinders, and spheres, with zero organic clutter or realistic foliage. Crisp ivory-sand marble cross-avenues frame four recessed quadrant mirror pools built from deep blue-black obsidian beds topped with sky-tinted reflective glass plates. Around the perimeter stand eight slender polished sun-gold cylindrical pillars carrying an octagonal entablature and four sweeping golden dome meridian ribs converging on a glowing zenith star oculus. At center rises a monumental polished-gold orrery with tilted ecliptic and vertical meridian rings orbiting a luminous amber-gold sun sphere. Unmistakable elevated glowing pale solar-yellow spherical grapple anchors float detached in dark twilight sky pockets, clearly framed by crossed diagonal golden diamond reticle bars so they stand apart from mounted brazier flames. Four corner tripod braziers cast warm golden reflections across the obsidian inlays. High-contrast warm zenith sunlight versus cool indigo ambient shadows, crisp physically based gold reflections, controlled bloom with zero washout, zero text, zero UI, 16:9 cinematic framing.

### Sheet 3 — `t4_vs_t5_mood_palette_sightlines_16x9` (Architectural Comparison & Grapple Sheet)
- **Target Use:** Side-by-side material contrast, primitive kit, and grapple sightline guide for Stage 2 builders.
- **Prompt (16:9):**
  > Clean side-by-side stylized architectural concept & mood sheet designed for a low-to-mid-poly Roblox game, split sharply down the center. Left half presents the industrial copper-dusk sky-dock theme in gunmetal gray, brushed steel, dark soot-iron, warm weathered timber, cream sailcloth, brushed brass, and glowing copper-amber hazard strips; features clean axonometric vignettes of a heavy bolted steel A-frame truss, a cylindrical riveted fuel cistern on a dark saddle cradle, a wooden cargo barge floating in muted teal recessed water, and a chunky glowing gold-amber cube grapple anchor suspended by dark cables with dotted arc sightlines across a platform gap. Right half presents the celestial twilight-gold astrolabe theme in warm ivory marble, deep blue-black obsidian, twilight slate, polished sun-gold, sky-tinted mirror glass, and radiant solar gold; features clean geometric vignettes of intersecting golden meridian half-arches, sunken interlocking gold astrolabe gears under glass, a narrow soaring wedge-prow balance blade, and a radiant pale-yellow spherical grapple anchor haloed by crossed gold diamond reticle bars with long soaring dotted arc sightlines. Crisp neutral studio background dividing two neat material color-swatch strips along the bottom, strict block, wedge, cylinder, and sphere geometry, high visual clarity, zero text labels, zero hex codes, zero cluttered paragraphs, 16:9 presentation sheet.
