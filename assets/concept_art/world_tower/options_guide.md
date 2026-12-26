# Apex Clone Tycoon — Central 5-Tier Sky-Tower Director Decision Brief (Round 8)

All three concept directions share identical canonical gameplay footprints (`SCALE = 0.01`, `SEA_Z = 0.02`, Harbor Ring `R = 2.38, Z = 0.24`, Tiers `T1–T5`, Summit Crown `Z = 7.76`). Round 8 removes flat geometry foam collars in favor of a subtle procedural shore-foam band in the ocean shader, tunes lighting exposure and Filmic saturation across all three options, replaces diagonal sky-bridge ramps in Option B with level railed bridges, adds docking railings/bollards/gangways to Option C, and upgrades `options_comparison_sheet.jpg` to a `1×3` side-by-side Hero strip.

## 1. Director Decision Matrix

| Criterion | **Option A — Sunlit Solarpunk Citadel** (`option_a.py`) | **Option B — Twilight Verdigris Art-Deco Spire** (`option_b.py`) | **Option C — Sunset Terracotta Sky-Pagoda** (`option_c.py`) |
| :--- | :--- | :--- | :--- |
| **Architectural Fantasy** | Bright Mediterranean marble amphitheater, conservatory glass core, hanging gardens & brass armillary dome | Monumental charcoal-basalt & verdigris Art-Deco ziggurat with glowing deep-amber vertical light ribs | Imperial crimson-lacquer & jade-eave sky-pagoda harbouring cantilevered airship docks at sunset |
| **5-Tier Readability & Sightlines** | **High** — Open colonnades and irregular dark-emerald shrubs separate T1–T5; deep terracotta awnings accent T2–T4 ledges | **Very High** — Crisp stepped octagonal decks and flush vermilion-amber ribs create clear floor-by-floor cadence | **High** — Upturned jade eaves frame each tier cleanly; T4 airship piers give immediate mid-tower landmarking |
| **Signature Landmark / Hook** | Golden-domed T5 rotunda crowned by thickened brass armillary & solar orb | Sunburst tiara crown atop a stepped T5 skyscraper pyramid with dark-glass mullioned slits | **Twin tethered stylized airships** moored on East/West cantilevered timber-and-copper piers at T4 |
| **Traversal Feel** | Sunlit harbour promenade + arched viaducts; welcoming resort-city flow | Level, horizontal railed bronze sky-bridges with stepped brackets linking T2 & T4 to corner skyscrapers | Adventure-hub energy with curved Torii arrival, railed airship piers with bollards & braced gangways, and warm paper lanterns |
| **Asset Weight (Blender)** | `662` objs / `33,955` verts / `35,442` faces | **Lightest**: `726` objs / `16,228` verts / `14,699` faces | **Heaviest**: `888` objs / `35,454` verts / `31,587` faces |
| **Best Fit / Use Case** | Bright, family-friendly daylight tycoon/builder tone where greenery & marble clarity drive retention | Sleek, high-contrast prestige/progression tone with the lowest vertex count for mobile LOD scaling | **High-hook adventure/social hub** where players immediately remember the airships and lantern-lit skyline |
| **Key Trade-offs** | Lower emissive drama in daylight; irregular faceted shrubs still require instancing work for mobile | Dark basalt surfaces can lose shadow separation on dim displays; sky-bridge decks are straight/utilitarian | Highest object count (`888` parts) requires static mesh merging/batching (lanterns, columns, pier rails) for Roblox/mobile perf |

## 2. Stage 2 Selection Callout

- **Choose Option C (`option_c.py`) for maximum store-page hook and memorability.** The twin T4 airships with nearly horizontal nose tethers (`dz = 0.02–0.06`), railed docking piers, dressed corner pagodas, Torii arrival, and warm orange paper lanterns (`emission = 1.25`) give the strongest silhouette identity. Budget a Stage 2 mesh-merge pass to combine the `88` lanterns and `32` corner columns into shared static chunks.
- **Choose Option B (`option_b.py`) if runtime vertex budget and modular kitbashing are top priorities.** At `16,228` verts (`~54%` fewer than A/C) with repeatable Art-Deco vertical ribs, chamfered verdigris pilasters, T3/T4 rooftop skylights/vents, and level railed sky-bridges, it adapts cleanly across tycoon upgrade tiers and day/dusk lighting swaps.
- **Choose Option A (`option_a.py`) if a bright, optimistic daylight palette best fits your audience.** Lowered sun/fill exposure (`2.65` / `0.52`), deeper terracotta awnings `(0.62, 0.20, 0.10)`, and irregular dark-emerald shrub clusters eliminate prior blowout and pastel golf-ball silhouettes.

## 3. Honest Limitations & Technical Notes

- **Web-preview JPEG cap (`<= 35,840 B`)**: All deliverables are compressed as progressive `4:2:0` JPEGs for MCP transport. Single-view renders retain `q = 85–92`, whereas the `1×3` comparison strip packs three detailed hero panels into the same `35 KB` cap and lands at `q = 69` (still much cleaner than Round 7's `3×3` matrix at `q = 56`, though softer than full `896×504` PNG renders).
- **Cycles CPU denoising**: `OPENIMAGEDENOISE` is unavailable in this VM's Blender 3.4.1 build. Renders use OpenCV `fastNlMeansDenoisingColored(h=5.2, hColor=4.8, 7, 21)`, leaving slight residual grain in shadowed recesses and soft blurring on thin mullions.
- **Overview glare**: A soft upper-left ocean sun reflection remains visible from the elevated overview angle across all three options.
- **Mobile/Roblox batching**: Option C (`888` objects) and Option B (`726` objects) are unmerged concept-art assemblies and must be batched/instanced before production import.

---

## Appendix: Verified Round 8 QA Stats & Deliverables

| Option | Objects | Verts | Faces | `min_z` | `max_z` | `bad_z` | Obs Z | Crown Anchored | Gap | Foam Collars | Wave Nodes |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | :---: |
| **A** | 662 | 33,955 | 35,442 | 0.020 | 9.16 | `0` | 5.45 | `True` | `0.000` | `0` | `False` |
| **B** | 726 | 16,228 | 14,699 | 0.020 | 9.18 | `0` | 6.05 | `True` | `0.000` | `0` | `False` |
| **C** | 888 | 35,454 | 31,587 | 0.020 | 8.51 | `0` | 5.30 | `True` | `0.000` | `0` | `False` |

*Option C checks: `0` open eave boundary edges; `88/88` corded barrel lanterns; mooring mast top `Z = 4.140`, West nose `Z = 4.160` (`dz = 0.020`), East nose `Z = 4.200` (`dz = 0.060`).*

| Deliverable | Dimensions | Bytes | JPEG Quality | View |
| :--- | :---: | ---: | ---: | :--- |
| `option_a_hero.jpg` | 800×450 | 34,178 | 92 | Elevated establishing (`32mm`) |
| `option_a_player_eye.jpg` | 800×450 | 34,266 | 90 | Grounded West-dock (`24mm`) |
| `option_a_overview.jpg` | 800×450 | 35,789 | 92 | Opposite 3/4 overview (`30mm`) |
| `option_b_hero.jpg` | 800×450 | 35,640 | 90 | Elevated establishing (`32mm`) |
| `option_b_player_eye.jpg` | 800×450 | 34,561 | 85 | Grounded West-dock (`24mm`) |
| `option_b_overview.jpg` | 800×450 | 35,710 | 90 | Opposite 3/4 overview (`30mm`) |
| `option_c_hero.jpg` | 800×450 | 33,771 | 89 | Elevated establishing (`32mm`) |
| `option_c_player_eye.jpg` | 800×450 | 35,365 | 85 | Grounded West-dock (`24mm`) |
| `option_c_overview.jpg` | 800×450 | 33,846 | 89 | Opposite 3/4 overview (`30mm`) |
| `options_comparison_sheet.jpg` | 800×450 | 35,359 | 69 | `1×3` side-by-side Hero strip (`A \| B \| C`) |
