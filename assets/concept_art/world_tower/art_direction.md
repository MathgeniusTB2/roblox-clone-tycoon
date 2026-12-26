# Apex Clone Tycoon — World Tower & Harbor Art Direction Spec (Round 1)

> **Scope:** Stage-2-actionable visual direction for the central sky-tower (T1–T5), circular Harbor Sea-Wall Promenade, 4 Hub viaducts, 4 Corner Brass Observatory Towers, and Sun-Astrolabe Crown.
> **Aesthetic:** Stylized architectural fantasy-industrial ("solarpunk brass observatory meets floating aqueduct citadel") — crisp silhouettes, readable planes, warm golden-hour sunlight, and atmospheric horizon haze built strictly for Roblox Studio.
> **Status:** Spec grounded directly in `src/ReplicatedStorage/Shared/GameConfig.luau` and `src/ServerScriptService/WorldGenerator.server.luau` (`MathgeniusTB2/roblox-clone-tycoon`). **Concept art image generation is BLOCKED on image-generation quota (`PIVOT_REASON_AUREUS_IMAGE_GENERATION_OUT_OF_QUOTA`); exact 16:9 generation briefs included in §6.**

---

## 1. Canonical World Architecture & Scale (Verified Against Code)

All measurements are in Roblox **studs** (`M_TO_STUDS = 3.57`, `CELL_STUDS = 48` — a `4×4` room is `192×192` studs).

| Element | Grid / Footprint | Base Y / Altitude | Radius / Coords | Source & Discrepancy Note |
| :--- | :--- | :--- | :--- | :--- |
| **Kill Floor / Sea Surface** | Open ocean plane | `y = 2.0` | World-wide | `GameConfig.MAP.KILL_FLOOR_Y = 2.0` |
| **Harbor Sea-Wall Promenade** | 32-segment circular quay | `y = 24.0` | `R = 238.0` | `WorldGenerator.server.luau` (`ringR = 238.0, segs = 32`); direct causeway to T1 Room 0 Entrance `S` |
| **4 Base Hubs** | T-shaped (`-100..100` × `-74..78`, belvedere `z=90`) | `y = 148.0` | `R = 640.0` | `GameConfig.MAP.BASE_RING_RADIUS = 640`, `HUB_HEIGHT_Y = 148.0`; `21.3°` sloping viaducts down to Harbor Ring |
| **T1 — Sunlit Basin** | `6×6` (`288×288` max) | `y = 24` | `r = 144` | `GameConfig.WORLD_TIERS[1]`; grounded limestone sea piers (`pTop = 19.6` down to `y = 0`) |
| **T2 — Azure Aqueducts** | `7×7` (`336×336` max) | `y = 84` | `r = 168` | `GameConfig.WORLD_TIERS[2]`; floating basalt rock roots + hollow perimeter rim skirt |
| **T3 — Clockwork Belfry** | `8×8` (`384×384` max) | `y = 152` | `r = 192` | `GameConfig.WORLD_TIERS[3]`; `dy = +60` Leap GoalDecks crowned by brass bell frames |
| **T4 — Aether Shipyard** | `9×9` (`432×432` max) | `y = 256` | `r = 216` | `GameConfig.WORLD_TIERS[4]`; `dy = +92` twin grapple-anchor pylons (`7.9×42.8×7.9`) + crossbar gantries |
| **T5 — Sun-Astrolabe** | `9×9` (`432×432` max) | `y = 404` | `r = 216` | `GameConfig.WORLD_TIERS[5]`; `dy = +174` gilded obelisk mid-anchors (apex spire rises to `~y = 640`) |
| **4 Corner Observatory Towers** | Buttressed plinth `40×32×40`, shaft `Ø 19.5` | `y = 2` → `~736` | **`(±254, ±254)`** *(built)* | *Code vs. comment discrepancy:* `WorldGenerator.server.luau` line 11 comment states `(±248, ±248)`, while line 459 builds at **`±254.0`**. Brass collar bands at `y = 84, 152, 256, 404, 560, 668`. |
| **Sun-Astrolabe Crown** | Concentric rings (`r = 76 / 102 / 124 / 128`) | **`y = 776.0`** *(built)* | `(0, 776, 0)` | *Code vs. comment discrepancy:* line 11 comment states `y = 555`, while line 456 builds **`crownY = 776.0`** to clear T5 obelisk spires (`~y = 640`). `ArmillarySun` `32³`, `SunCorona` `46³`, 4 orbiting `AstroMoon`s (`r = 112`). |

**Stage 2 Alignment Decision:** Keep built `±254` corner tower centers and `y = 776` crown height as the true geometry baseline (brief references `±248` and `y = 555 / 740`). Add visible flying-buttress/truss brackets bridging each tier's perimeter edge into the 4 tower collar bands (`y = 84, 152, 256, 404`) so the floating stack reads as an engineered whole.

---

## 2. Color Palette & Token Sheet

### 2.1 Core Architectural Constants (`WorldGenerator.server.luau`)

| Token | Hex | RGB | Primary Usage |
| :--- | :--- | :--- | :--- |
| `BRASS` | `#D6AC4A` | `(214, 172, 74)` | Observatory ribs/bands/arches, doorway lintels, pier collars, crown armillary rings, T5 decks |
| `LIMESTONE` | `#D8CEBA` | `(216, 206, 186)` | Harbor Promenade deck, T1 floor & causeway, observatory plinth mid-tier |
| `SLATE` | `#404858` | `(64, 72, 88)` | T3 floor masonry, dark structural trim contrast |
| `STEEL` | `#4C566A` | `(76, 86, 106)` | T2/T3/T4 GoalDecks, T4 floor/gantries, observatory shafts, inner/cradle armillary rings, lantern posts |
| `BASALT` | `#3A3E48` | `(58, 62, 72)` | Tapered floating-island rock roots (`PadRockB`), sea-pier footings, observatory bases |

### 2.2 Secondary Grounding & Atmosphere Tokens

| Token | Hex | RGB | Primary Usage |
| :--- | :--- | :--- | :--- |
| Sea Pier Limestone | `#B2AA9A` | `(178, 170, 154)` | T1 `SeaPier` columns (distinct slightly weathered tone vs. deck `#D8CEBA`) |
| Harbor Pier Limestone | `#A8A092` | `(168, 160, 146)` | `HarborPier` columns beneath `R=238` promenade |
| Footing Basalt | `#545456` | `(84, 84, 86)` | Partially submerged `PierFoot` / `HarborFoot` plinths |
| Rock Collar Mid | `#666462` | `(102, 100, 98)` | `PadRockA` upper octagonal basalt root transition |
| Sea Foam Ring | `#E0F6FF` | `(224, 246, 255)` | Translucent (`0.65`) flat collar foam around every sea-pier footing |
| Warm Wall Stone (T1–T2) | `#CCC2AE` | `(204, 194, 174)` | Lower-tier maze walls |
| Dark Alloy Wall (T3–T5) | `#3A4252` | `(58, 66, 82)` | Upper-tier maze walls & perimeter rim skirts |
| Keel Lantern (T2–T4) | `#62D4E8` | `(98, 212, 232)` | Cyan glass lantern hanging below floating basalt roots |
| Keel Lantern (T5) | `#FCD476` | `(252, 212, 118)` | Warm solar gold glass lantern below T5 pads |
| Grapple Anchor Core | `#FF7634` | `(255, 118, 52)` | High-visibility coral-orange neon bands on T4/T5 grapple pylons |
| Harbor Warm Lamp | `#FFD680` | `(255, 214, 128)` | Quay parapet globes & observatory cap finials |
| Sky-Dock Baffle Glass | `#A8E0F2` | `(168, 224, 242)` | Anti-bypass glass baffles (`Transparency = 0.58`) |

### 2.3 Vertical Tier Progression Tokens (`GameConfig.WORLD_TIERS`)

| Tier | Name | Accent Hex | RGB | Floor Color & Material | Wall Color & Material | Mood Shift (Bottom → Top) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **T1** | Sunlit Basin | `#E0C292` | `(224, 194, 146)` | `#D8CEBA` Limestone | `#CCC2AE` Limestone | Mediterranean sunlit harbor quay, cypress bollards, warm limestone & foam |
| **T2** | Azure Aqueducts | `#52C6E0` | `(82, 198, 224)` | `#8EB2C4` Slate | `#CCC2AE` Limestone | Open-sky floating basalt islands, crisp turquoise trim & cyan keel lanterns |
| **T3** | Clockwork Belfry | `#ACA8D6` | `(172, 168, 214)` | `#404858` Slate | `#3A4252` Metal | Lavender-slate astronomical masonry, brass bell frames, tall vertical arches |
| **T4** | Aether Shipyard | `#F28E48` | `(242, 142, 72)` | `#4C566A` Steel | `#3A4252` Metal | Industrial copper-orange gantry cranes, steel catwalks, bold coral grapple tethers |
| **T5** | Sun-Astrolabe | `#FFD84E` | `(255, 216, 78)` | `#BA984A` Metal | `#3A4252` Metal | Gilded solar sanctum, dark basalt obelisk spires banded in bright gold, radiant crown |

---

## 3. Lighting & Atmosphere Setup (Roblox Studio)

Target **golden-hour coastal-altitude clarity** — strong warm key vs. cool sky fill so silhouettes pop cleanly across the `640`-stud amphitheater radius without muddying T4/T5 readability.

| Property | Recommended Value | Rationale |
| :--- | :--- | :--- |
| `Lighting.Technology` / `LightingStyle` | `Future` / `Realistic` (preserve soft shadows; `CastShadow = false` on small trim/foam/lanterns as built) | Crisp golden sunlight on limestone & brass with smooth FPS at 640-stud draw distance |
| `Lighting.ClockTime` | `16.3` (~4:18 PM golden hour) | Raking warm sunlight carves relief on T1–T5 vertical tiers & corner towers without crushing backs to black |
| `Lighting.GeographicLatitude` | `32` | Low-mid diagonal light angle across the circular amphitheater |
| `Lighting.Brightness` | `2.6` | Bright enough for stylized readability; avoids blowing out T5 gold or Neon pads |
| `Lighting.Ambient` / `OutdoorAmbient` | `#5B6D82` / `#7C92AB` | Cool slate-blue shadow fill so warm `#D6AC4A` brass & `#E0C292` stone separate cleanly |
| `Lighting.ColorShift_Top` | `#FFE6B8` | Subtle warm sunlit highlight wash |
| `Atmosphere.Density` | `0.24` | Light aerial perspective separating foreground hub (`640s`), tower (`0`), and sea horizon |
| `Atmosphere.Offset` | `0.18` | Keeps upper T5/Crown (`y=404..776`) crisp while softening sea horizon |
| `Atmosphere.Color` | `#C7DFEE` | Pale azure-gold horizon mist |
| `Atmosphere.Decay` | `#7AA3C4` | Deepens upper-altitude sky toward cerulean behind the golden crown |
| `Atmosphere.Glare` | `0.18` | Subtle sun bloom around `ArmillarySun` without washing out T4/T5 corridors |
| `Atmosphere.Haze` | `1.15` | Clean stylized horizon band |
| `BloomEffect` | `Intensity = 0.28`, `Size = 24`, `Threshold = 1.15` | Keeps Neon pads/lanterns/sun core glowing gently without halo clutter |
| `ColorCorrectionEffect` | `Saturation = 0.08`, `Contrast = 0.06`, `TintColor = #FFF8EC` | Subtle crisp painterly warmth |

---

## 4. Silhouette, Structural Grounding & Readability Rules

1. **Structural Tier-to-Tower Brackets (Stage 2 Priority):**
   - Connect every tier (`T1–T5`) visibly into the 4 corner observatory tower collar bands (`y = 84, 152, 256, 404`) using angled flying-buttress/truss brackets (dark `#4C566A` steel struts framed with `#D6AC4A` brass gussets). This eliminates the "floating pancake" silhouette while keeping inter-tier sky chasms wide open.
2. **Harbor Quay & Sea-Pier Grounding:**
   - Every T1 `SeaPier` (`4.8×pH×4.8`) and `HarborPier` (`6.8×pH×6.8`) must visually seat into a wider `BASALT` footing plinth (`8.2–10.0` studs) emerging from the turquoise sea (`y = 2.0`), ringed by a crisp `0.35`-tall translucent `#E0F6FF` foam collar (`Transparency = 0.65`).
   - Stepped stone quay edges, harbor bollards, cypress planters, and warm `#FFD680` globe lamps frame `R = 238` into an inviting Mediterranean sky-dock.
3. **Tapered Basalt Floating-Island Roots (T2–T5):**
   - Preserve open sky chasms beneath T2–T5! Never add solid full-footprint under-slabs. Use the hollow perimeter rim skirt (`2.4` thick) plus individual stepped tapered roots (`PadCollar` brass → `PadRockA` `#666462` rotated `45°` → `PadRockB` `#3A3E48` → `KeelLantern` glass orb on spans `>= 22`).
4. **High-Contrast T4/T5 Grapple Cables & Anchors:**
   - Current `ApexTensionCable` thickness (`0.45 × 0.45`) is too thin at 640-stud amphitheater viewing distance. Stage 2 should thicken primary visual guide-cables to **`1.2–1.6` studs** with glowing amber/solar-gold trim bands (`#F28E48` on T4, `#FFD84E` on T5) and ensure coral-orange grapple pylons read instantaneously against `#4C566A` steel.
5. **Diegetic Wayfinding & Launch Pad Signage:**
   - Boost pads, ascent pads, and return drop pads should pair concentric brass/neon housings with clean **diegetic directional chevron arrows / floor ring ticks** indicating launch direction and target tier accent color (`T2 #52C6E0`, `T3 #ACA8D6`, `T4 #F28E48`, `T5 #FFD84E`).
6. **Zero-Z-Fighting Modularity:**
   - Maintain butt-jointed walls strictly between taller corner pillars (`pillarH = 11.8 > wallH = 10.2`), flush non-overlapping doorway thresholds, and crisp `16`-stud brass arch frames.

---

## 5. Roblox Material Mapping

Use clean, low-noise material separation achievable with stock Roblox Studio `Part`, `WedgePart`, and `Cylinder` primitives:

| Roblox Material | Target Elements | Reflectance | Transparency | Buildability Notes |
| :--- | :--- | :--- | :--- | :--- |
| `Enum.Material.Limestone` | Harbor Promenade, T1 floors/causeway, T1–T2 walls, sea piers, observatory mid-plinths | `0.0` | `0.0` | Warm architectural stone; keep flat broad planes uncluttered |
| `Enum.Material.Basalt` | Submerged footings, T2–T5 tapered root lower cones, T5 obelisk shafts, observatory base plinths | `0.0` | `0.0` | Dark cool anchor tone that grounds bright brass & stone |
| `Enum.Material.Rock` | `PadRockA` upper floating-island root collar | `0.0` | `0.0` | Slight faceted texture transition between brass collar and basalt point |
| `Enum.Material.Slate` | T2–T4 platform deck floors | `0.0` | `0.0` | Clean matte mid-dark walking surface so Neon pads & players pop |
| `Enum.Material.Metal` | Brass trim/collars/arches/armillary rings, Steel shafts/gantries/GoalDecks, wall caps | `0.12–0.18` (brass), `0.05–0.08` (steel) | `0.0` | Conservative reflectance prevents specular sky blow-out |
| `Enum.Material.SmoothPlastic` | Pier foam rings, clean trim accents | `0.0` | `0.65` (foam) | Flat stylized value read; zero noisy grain |
| `Enum.Material.Glass` | Keel lanterns, anti-bypass baffles, `SunCorona`, observatory cap finials | `0.05` | `0.22–0.68` | Reserve higher transparency (`0.58–0.68`) for baffles and corona halo |
| `Enum.Material.Neon` | Boost pads, ClearPads, grapple anchor cores, harbor lamps, zip-rings, `ArmillarySun` | `0.0` | `0.10–0.36` | Always house inside dark metal/brass bezels so Neon reads as diegetic fixture, never floating glare |
| `Enum.Material.WoodPlanks` / `Brick` / `Grass` | T1 bonus mezzanines, cypress planter boxes & topiary foliage | `0.0` | `0.0` | Sparse warm organic relief limited to T1 & Harbor Promenade |

---

## 6. Concept Art Sheet Briefs (Pending Image Generation Quota)

> **Note:** No image files were generated in this turn because `image_gen:generate_image` returned out-of-quota (`PIVOT_REASON_AUREUS_IMAGE_GENERATION_OUT_OF_QUOTA`). Below are the exact, cohesive 16:9 generation prompts ready to run once quota resets:

1. **Sheet 1 — Hero Establishing Shot (`16:9`):**
   - *Composition:* Wide three-quarter heroic establishing view from near a Hub viaduct (`y≈148`, `R≈640`) looking across an open amphitheater sky-dock toward the complete T1–T5 central sky-tower, circular Harbor Sea-Wall Promenade (`R=238`), graceful `21.3°` sloping viaduct bridge, 4 monumental corner brass observatory towers (`±254`) tied into each tier with flying-buttress steel/brass truss brackets, and the golden Sun-Astrolabe Crown (`y=776`) glowing high against crisp golden-hour-to-cerulean horizon haze.
   - *Style:* Stylized clean architectural game concept art, Roblox-Studio-buildable crisp planes (Parts, Cylinders, Wedges), warm golden-hour key light (`#FFE6B8`), cool slate-blue shadows (`#5B6D82`), turquoise sea (`y=2`) with white pier foam rings, painterly-clean silhouette clarity, no photorealistic surface clutter or text.
2. **Sheet 2 — Harbor Promenade, Grounding & Lower Tiers T1–T2 (`16:9`):**
   - *Composition:* Mid-low architectural angle beside the circular Harbor Sea-Wall Promenade (`R=238, y=24`), showing stepped limestone quay, bollards, cypress planters, warm globe lamps (`#FFD680`), grounded basalt footings plunging into sunlit turquoise sea with crisp foam rings (`#E0F6FF`), direct stone bridge to T1 Sunlit Basin (`#E0C292`), and T2 Azure Aqueducts (`#52C6E0`) hovering above on sculpted tapered basalt roots (`#666462` / `#3A3E48`) with brass collars and glowing cyan keel lanterns (`#62D4E8`); sloping viaduct arriving from side and structural brackets meeting corner observatory tower base.
   - *Style:* Same cohesive stylized Roblox-achievable golden-hour game-art rendering, clean crisp geometry, strong value separation, no text labels.
3. **Sheet 3 — Upper Tiers T3–T5 & Sun-Astrolabe Crown Mood & Material Sheet (`16:9`):**
   - *Composition:* Dramatic upward three-quarter architectural view showcasing T3 Clockwork Belfry (lavender-slate `#ACA8D6` & `#404858` masonry, brass bell arches), T4 Aether Shipyard (steel `#4C566A` gantries, amber-copper `#F28E48` cranes, thick glowing coral-orange grapple cables/anchors), T5 Sun-Astrolabe gilded sanctum (`#FFD84E` gold obelisks & brass decks), and the monumental concentric rotating brass armillary Sun-Astrolabe Crown cradled by swept brass arches from the 4 corner observatory tower spires against a golden-to-deep-cerulean high-altitude sky.
   - *Style:* Same cohesive stylized Roblox-achievable game-art rendering, clean crisp silhouette planes, luminous but restrained glow on beacons/cables, no text labels.
