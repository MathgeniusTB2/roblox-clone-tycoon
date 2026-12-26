# Apex Clone Tycoon — Central Sky-Tower Concept Art Options Guide (Stage 1)

> **Purpose:** Three genuinely distinct, Stage-2-ready visual directions (**Option A**, **Option B**, **Option C**) for the **Central 5-Tier Sky-Tower (T1–T5)**, **Harbor Ring (`R = 238, Y = 24`)**, **4 Corner Observatory Towers (`±254, ±254`)**, and **Summit Crown (`Y = 776`)**. Pick one option before Stage 2 Blender 3D modeling begins.
> **Canonical Baseline:** Grounded directly in `src/ReplicatedStorage/Shared/GameConfig.luau` and `src/ServerScriptService/WorldGenerator.server.luau` (existing `art_direction.md` serves as the baseline palette/measurement reference for Option A).

---

## 1. Concept Sheet Inventory (`16:9` Compressed JPEG, All `<= 35 KB`)

| File | Option & View | Resolution | Exact Size | Key Elements Shown |
| :--- | :--- | :---: | :---: | :--- |
| `option_a_establishing.jpg` | **Option A — Hero Establishing** | `640×360` | `32,693 B` (`31.93 KB`) | Golden-hour circular limestone harbor quay, stacked T1–T5 sunlit coastal tiers, 4 domed corner brass observatory towers, concentric armillary sphere crown |
| `option_a_detail.jpg` | **Option A — T3–T5 & Crown Detail** | `640×360` | `34,204 B` (`33.40 KB`) | Lavender-slate clockwork bell arches & gears, copper-orange gantry cranes, flanking coral-orange grapple orbs + taut cables, gilded obelisks & brass armillary crown |
| `option_b_establishing.jpg` | **Option B — Hero Establishing** | `640×360` | `34,073 B` (`33.27 KB`) | Blue-hour volcanic bastion harbor ring with amber forge braziers, floating Gothic aqueduct islands, 4 needle-like cathedral corner spires + flying buttresses, glowing cyan prism halo crown |
| `option_b_detail.jpg` | **Option B — T3–T5 & Crown Detail** | `640×360` | `34,327 B` (`33.52 KB`) | Pointed Gothic arches & teal rose windows, forged-iron suspension chain gantries, fiery amber grapple lantern orbs, runed obsidian pinnacle spires & cyan prism lighthouse |
| `option_c_establishing.jpg` | **Option C — Hero Establishing** | `640×360` | `34,058 B` (`33.26 KB`) | Rosy-gold alpine dawn ivory marble lotus harbor ring, floating jade garden islands with waterfalls, vermilion belfry pagodas, aerial wind-shipyard cranes, golden lotus sundial crown |
| `option_c_detail.jpg` | **Option C — T3–T5 & Crown Detail** | `640×360` | `34,332 B` (`33.53 KB`) | Sweeping celadon-jade curved roof eaves, vermilion lacquer belfries, bronze aerial shipyard cranes & glowing vermilion grapple lanterns, gilded stupa spires & lotus crown |

---

## 2. Side-by-Side Comparison

| Dimension | Option A: Mediterranean Solarpunk Brass Observatory | Option B: Neo-Gothic Obsidian & Aether Cathedral | Option C: Cloud-Jade & Porcelain Pagoda Citadel |
| :--- | :--- | :--- | :--- |
| **Silhouette & Architectural Grammar** | Rounded Romanesque/Renaissance stone arches, domed corner towers, clean geometric trusses, concentric sphere crown | Dramatic vertical needles, pointed Gothic lancet arches, sweeping flying buttresses, faceted crystal prism inside a flat halo ring | Horizontal sweeping upturned curved eaves, stacked multi-tier pagoda beacons, curved bridge arches, blooming lotus crown |
| **Primary Palette (Hex)** | Limestone `#D8CEBA`, Brass `#D6AC4A`, Steel `#4C566A`, Turquoise `#52C6E0`, Copper `#F28E48`, Solar Gold `#FFD84E` | Obsidian `#262B38`, Patinated Copper `#B8734A`, Verdigris `#40B8A8`, Electric Cyan `#3CE8FF`, Forge Amber `#FF8C38` | Ivory Marble `#F2ECE0`, Celadon Jade `#4FA88B`, Vermilion `#D64F3B`, Bronze `#C8984C`, Mist Gold `#FFE082` |
| **Lighting & Mood** | Crisp 4 PM golden-hour sunlight (`ClockTime = 16.3`), warm key vs. cool cerulean sky fill; adventurous & optimistic | Blue-hour twilight moonlight (`ClockTime = 19.2`), cool slate sky vs. blazing amber braziers & cyan neon; dramatic & mysterious | Soft rosy-gold alpine dawn (`ClockTime = 6.4`), pastel mist & luminous ivory stone; serene, monumental & iconic |
| **T1 → T5 Progression Readability** | **Very High** — clear hue shift (sand → teal → lavender → copper-orange → solar gold) directly matches `GameConfig.WORLD_TIERS` | **High** — dramatic vertical spires read cleanly, though dark obsidian stone risks merging shadows on mid-tiers without tuned rim/fill lighting | **Very High** — stepped horizontal jade roofs + vertical vermilion accents separate every tier sharply against soft pastel dawn clouds |
| **Blender 3D Modularity** | **Easiest / Lowest Risk** — straight bevels, cylinders, arch segments, brass ribs & flat decks map 1:1 to existing `WorldGenerator` parts | **Moderate–High** — pointed Gothic tracery, flying buttresses & rose windows require more custom curved meshes & higher triangle budget | **Moderate** — upturned curved eaves require modular corner/edge roof-tile trim kits, though pillars/balustrades/bridges repeat cleanly |
| **Roblox Studio Performance** | **Excellent** — low tri-count modular kits, matte `Limestone`/`Slate`/`Metal`, minimal dynamic lights needed | **Good (Careful)** — relies more on Neon/PointLight practicals (`braziers`, `rose windows`, `runes`) and careful `OutdoorAmbient` tuning | **Excellent** — bright diffuse `SmoothPlastic`/`Limestone` reads crisply even on lower Roblox graphics levels |
| **Key Trade-off** | Most cohesive with current `src/` code & `art_direction.md`, less visually surprising than B or C | Strongest dramatic contrast & memorable night-sky hook, but darker palette requires careful visibility tuning for fast grapple gameplay | Most distinctive silhouette in Roblox tycoon genre, but curved-eave trim kits add ~20–30% more Blender modeling effort than Option A |

---

## 3. Canonical Scale & Geometry Mapping (`GameConfig.luau` / `WorldGenerator.server.luau`)

All three options preserve the exact verified world dimensions (`CELL_STUDS = 48`, `M_TO_STUDS = 3.57`):

| Landmark | Exact World Coords | Option A Mapping | Option B Mapping | Option C Mapping |
| :--- | :--- | :--- | :--- | :--- |
| **Sea Surface** | `y = 2.0` | Sunlit turquoise Mediterranean bay | Dark stormy slate-blue twilight sea | Calm mirror-mist alpine lake/sea |
| **Harbor Ring** | `R = 238, y = 24` (`32` segs) | Limestone quay, globe lamps, cypress planters | Volcanic octagonal bastion, amber forge braziers | Ivory marble lotus quay, stone lanterns |
| **T1** (`6×6`, grounded) | `y = 24, r = 144` | Sunlit Basin limestone piers & arches | Basalt cloisters on pointed Gothic piers | Porcelain garden pavilions on stone piers |
| **T2** (`7×7`, floating) | `y = 84, r = 168` | Turquoise aqueducts + cyan keel lanterns | Spiked aqueduct islands + cyan aether channels | Jade-roofed islands + cascading waterfalls |
| **T3** (`8×8`, leap) | `y = 152, r = 192` | Lavender-slate clockwork bell frames | Cathedral belfries + glowing teal rose windows | Vermilion lacquer belfry pagodas |
| **T4** (`9×9`, grapple) | `y = 256, r = 216` | Copper-orange gantry cranes + coral orbs | Forged-iron chain gantries + amber lantern orbs | Silk-rigged bronze cranes + vermilion orbs |
| **T5** (`9×9`, apex) | `y = 404, r = 216` | Gilded basalt obelisks (`~y=640`) | Runed obsidian pinnacle spires (`~y=640`) | Ivory marble terraces + gilded stupa spires |
| **4 Corner Towers** | `(±254, ±254)`, `y = 2 → 736` | Domed brass-and-steel observatory shafts | Needle-like obsidian spires + flying buttresses | Multi-tiered slender bronze pagoda beacons |
| **Summit Crown** | `(0, 776, 0)` + 4 moons (`r = 112`) | Concentric brass armillary sphere + sun core | Faceted cyan prism lighthouse + bronze halo ring | Floating golden lotus celestial sundial |

---

## 4. Director Selection Guide

- **Pick Option A** if you want the **fastest Stage 2 Blender → Roblox turnaround** with 100% continuity against existing `GameConfig.WORLD_TIERS` colors, `WorldGenerator.server.luau` materials, and the approved `art_direction.md` baseline.
- **Pick Option B** if you want **maximum dramatic visual contrast** (moody blue-hour silhouette + glowing cyan crystal crown + blazing amber grapple beacons) and are willing to tune `OutdoorAmbient` + rim lighting so high-speed parkour corridors stay crystal clear.
- **Pick Option C** if you want the **most iconic, unforgettable silhouette** in the Roblox tycoon space (sweeping jade curved eaves, waterfalls, golden lotus crown) and bright daytime readability that shines on both desktop and mobile graphics settings.
