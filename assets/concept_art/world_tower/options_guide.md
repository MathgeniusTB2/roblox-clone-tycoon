# World Tower — Architectural Concept Guide (Round 5 Polish)

Three genuinely distinct, open-air, outward-expanding Blender Python concept massing scripts (no shared massing rig across A/B/C), compatible with both Blender 3.4.1 and 5.x, verified headlessly with Cycles CPU + OpenCV NL-means denoising.

- **Comparison Sheet:** `options_comparison_sheet.jpg` (`2944×1850`, `3×3` labeled grid: `HERO`, `OVERVIEW`, `PLAYER EYE` across Options A/B/C, JPEG `q=90`, `subsampling=0`)
- **Per-Option Renders (`960×540`, `16:9`):**
  - `option_a_hero.jpg` (76 spp), `option_a_player_eye.jpg` (76 spp), `option_a_overview.jpg` (76 spp)
  - `option_b_hero.jpg` (76 spp), `option_b_player_eye.jpg` (76 spp), `option_b_overview.jpg` (76 spp)
  - `option_c_hero.jpg` (76 spp), `option_c_player_eye.jpg` (76 spp), `option_c_overview.jpg` (76 spp)

---

## Grounded World Specs Preserved (`GameConfig.luau` / `WorldGenerator.server.luau`, `SCALE = 0.01`)

| Element | Height / Center | Footprint / Size | Palette Token |
| :--- | :--- | :--- | :--- |
| Ocean / Kill floor | `Z = 0.02` | Circular disc `R = 140 m` (64 radial segments) | Procedural multi-scale noise + radial harbor foam + soft sky horizon fade |
| Harbor Promenade Ring | `Z = 0.24` | `R = 2.38`, width `0.18` | Option-specific stone / steel / cedar + West (`-X`) causeway + 4 radial corner tower spokes + `0.055 m` scale figure |
| **T1 — Sunlit Basin** | `Z = 0.24` | `6×6` (`2.88 m`, half `1.44`) | `RGB(224, 194, 146)` |
| **T2 — Azure Aqueducts** | `Z = 0.84` | `7×7` (`3.36 m`, half `1.68`) | `RGB(82, 198, 224)` |
| **T3 — Clockwork Belfry** | `Z = 1.52` | `8×8` (`3.84 m`, half `1.92`) | `RGB(172, 168, 214)` |
| **T4 — Aether Shipyard** | `Z = 2.56` | `9×9` (`4.32 m`, half `2.16`) | `RGB(242, 142, 72)` |
| **T5 — Sun-Astrolabe** | `Z = 4.04` | `9×9` (`4.32 m`, half `2.16`) | `RGB(255, 216, 78)` |
| **Sun-Astrolabe Crown** | `(0, 0, 7.76)` | `AstroCradle R=1.24`, `AstroOuter R=1.28`, `AstroMeridian R=1.02`, `AstroInner R=0.76` (Option C scaled `1.12×` to fill apex) | Unique cradle per option |

---

## Side-by-Side Comparison

| Attribute | Option A — Sunlit Aqueduct Sky-Citadel | Option B — Brass Orrery Lattice | Option C — Aether Shipyard & Shoji Sanctum |
| :--- | :--- | :--- | :--- |
| **Script** | `option_a.py` | `option_b.py` | `option_c.py` |
| **Macro Typology** | Flared curved Roman/Mediterranean limestone viaducts seated on stepped stone corbels | Slate-indigo & brushed-brass cantilever trusses with chamfered gusset collars | Stepped cedar & vermilion-lacquer pagoda sky-dock wings on footed angled timber piers |
| **Vertical Circulation** | Curved stone aqueduct staircases with step risers, baluster posts, marble coping rails & T4→T5 landing cap | Smooth **112-segment** twin external double-helix spiral ramp ribbons with brass mounting collars | Sweeping arched **vermilion torii sky-bridges** connecting exact tier edges |
| **Corner Observatories** | 4 stepped travertine & turquoise-domed rotundas (`3.55, 3.85, 4.10, 4.65 m`) on `0.34 m` radial stone spokes | 4 faceted octagonal brass-and-glass turrets (`3.40, 3.95, 4.55, 4.85 m`) on `0.30 m` railed radial spokes | 4 varied-height stacked pagoda beacon lanterns (`3.50, 3.80, 4.25, 4.90 m`) on `0.34 m` radial spokes |
| **Crown Cradle (`Z = 7.76`)** | 3-rib tripartite arch cradle (`62°+120°k`) with enriched mid-collar (gold fillets, arched struts, 6 pearl-orb finials) | Thickened dual-gimbal A-frame truss with X-braces & brass gusset hubs | Twin-crescent vermilion-and-gold cradle with **6 gold clamping collars**, stepped vermilion rafter brackets & **hanging warm lanterns** + `1.12×` astrolabe |
| **Hero Signature Props** | Cyan water channels, vertical cascades, draped sails, cleared West gateway arch | Chamfered **brass anchor clevis brackets** on all guy-cables, beveled strut collars, toothed open gear rings | **2 sculpted sky-airships** clearly flanking open sky (`114°, r=3.92 m` & `-68°, r=3.76 m`) + raised Moon-Gate lintel on stone pilasters |

---

## Headless Blender Verification Metrics (Round 5)

| Option | Objects | Vertices | Faces | Bounding Box Min (m) | Bounding Box Max (m) | Outward Expanding | Sky-Well Intruders (`R<0.45, Z∈[0.60,6.20]`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Option A** | 437 | 31,032 | 27,738 | `[-4.16, -2.888, -0.01]` | `[2.888, 2.888, 8.793]` | `true` (`2.88→3.36→3.84→4.32→4.32`) | `0` (`[]`) |
| **Option B** | 277 | 41,364 | 38,290 | `[-4.16, -2.852, -0.117]` | `[2.888, 2.854, 8.772]` | `true` (`2.88→3.36→3.84→4.32→4.32`) | `0` (`[]`) |
| **Option C** | 280 | 26,636 | 23,069 | `[-4.16, -4.608, -0.068]` | `[2.92, 4.778, 8.903]` | `true` (`2.88→3.36→3.84→4.32→4.32`) | `0` (`[]`) |

---

## Rendering & Post-Processing Pipeline

- **Engine:** Cycles CPU (`use_denoising = False` for Blender 3.4.1 compatibility), `use_adaptive_sampling = True`, `adaptive_threshold = 0.025`, `sample_clamp_direct = 8.0`, `sample_clamp_indirect = 3.5`, `max_bounces = 6`.
- **Samples & Post-Denoise:**
  - `hero` / `overview`: `76 spp` + `cv2.fastNlMeansDenoisingColored(img, None, h=5.5, hColor=5.5, templateWindowSize=7, searchWindowSize=21)` + unsharp mask (`0.25`).
  - `player_eye`: `76 spp` + `cv2.fastNlMeansDenoisingColored(img, None, h=7.5, hColor=7.5, templateWindowSize=7, searchWindowSize=21)` + unsharp mask (`0.25`).
- **Player-Eye Cameras (pulled back along West causeway for open sky & clean framing):**
  - Option A: `(-4.00, 0.02, 0.55)` → `(0.4, 0.0, 2.95)` (`18 mm`)
  - Option B: `(-4.02, -0.02, 0.54)` → `(0.4, 0.0, 2.95)` (`18 mm`)
  - Option C: `(-4.02, 0.0, 0.54)` → `(0.4, 0.0, 2.95)` (`18 mm`)

---

## Round 5 Polish Fixes Completed

1. **Option C (Sole Blocking Defect Eliminated):** Replaced dangling outer vertical timber piers (`idx > 0`) with paired angled timber struts solidly seated at **both** ends — bottom tips embedded inside lower ring beams on square granite footing pads (`Timber_Footing_Pads`), top tips flush inside upper deck beams (**zero floating/dangling struts**); anchored `SkyDockBrace_*` struts solidly onto T3 & T4 ring beams; raised `MoonGate_Lintel` onto two flanking stone side pilasters & corbel brackets for a crisp keystone shadow reveal; repositioned both docked airships (`114°, r=3.92 m` & `-68°, r=3.76 m`) into clear open sky flanking the hero view and clear of the West arch sightline.
2. **Option A:** Rotated the 3 crown ribs from `30°+120°k` to `62°+120°k` so none creates a vertical spine behind the glowing astrolabe sun core in `hero`; added `Landing_T4_T5_Platform` + `Landing_T4_T5_ParapetCap` where `Ramp_T4_T5` meets T5's parapet; cleared the upper-left arch intrados terracotta sail patch in `player_eye`.
3. **Option B:** Pulled `Cam_PlayerEye` back to `(-4.02, -0.02, 0.54)` so foreground brass-edged brackets frame cleanly instead of slicing across frame edges; neutralized `FillBounce` to crisp cool-white `(0.88, 0.91, 0.98)` (`135 W`) and tuned `brass_brushed` to reduce olive/green bounce under the spiral ramp.
4. **Shared (All 3 Options):** Bumped `hero` & `overview` to `76 spp`, switched to gentler NL-means (`h=5.5` hero/overview, `h=7.5` player_eye) + `0.25` unsharp mask, pulled all `player_eye` cameras back along the West causeway deck, added a subtle `0.055 m` minimalist Roblox player-scale figure (`Scale_Figure`) on the West causeway deck, and rebuilt `options_comparison_sheet.jpg`.
