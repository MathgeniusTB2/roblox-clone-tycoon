# T1–T3 Modular Maze & Parkour Kit — Concept Massing Options (Round 6)

Three distinct, cel-shaded Blender 3D massing directions for **T1 (Jump)**, **T2 (Dash)**, and **T3 (Leap)** built in Blender 3.4.1 (Blender 3.4 & 5.x compatible APIs).

- **Scale:** `1 BU ≈ 3 Roblox studs` (`GameConfig.CELL_STUDS = 48 ≈ 16 BU`), anchored by **3 minimalist blocky Roblox avatar scale proxies** (`~1.82 BU` / `~5.5 studs` tall, bright flat-lit coral-white / gold- or coral-accented silhouettes with enlarged contrasting floor marker rings — `r = 1.24 BU`, tube `0.22 BU` — for crisp `800×450` readability) placed at T1, T2 staging/leap approach, and T3 open landing balcony/deck.
- **Shared tier accent anchors:** T1 Jump `RGB(224, 194, 146)`, T2 Dash `RGB(82, 198, 224)`, T3 Leap `RGB(172, 168, 214)`.
- **Render pipeline:** Cycles CPU (`samples = 36`, `max_bounces = 1`, `diffuse_bounces = 0`, hard `0°` sun key, `Standard` view transform) + **Freestyle dark ink outlines** (`thickness = 1.45` at master resolution, crease/silhouette/contour/border). Noise-free cel-shaded output is achieved directly through flat-lit `Diffuse + Emission` mix shaders and direct lighting (Blender 3.4.1 in this environment reports no compiled OIDN denoiser).
- **Framing & packing:** Master renders generated at **`1280×720`** (16:9) and downsampled via Pillow `Image.Resampling.LANCZOS` to **`800×450`** progressive optimized JPEGs (`q = 90–92`, strictly `<= 35,840 B` each). Hero views use tight vertex-projected 3/4 framing (`lens = 42 mm`; `fill = 0.88` for A/B, tightened to `fill = 0.95` for C); top-down views use **orthographic projection** (`ORTHO`, slight `7°` tilt — notably so Option B's turbine stack bands read clearly).
- **Notes on presentation:** (a) Stage 1 beauty renders intentionally omit in-image T1/T2/T3 corner callouts (deferred to the Stage 2 modular breakdown); (b) Option B's top-down uses a slight `7°` orthographic tilt so the twin-stack turbine copper/exhaust bands read clearly.

---

## Option A — Sunlit Limestone & Brass Courtyard
- **Files:** `option_a.py` | `option_a_hero.jpg` | `option_a_topdown.jpg`
- **Geometry stats:** `151` objects · `4,580` verts · `4,272` faces · bbox `(-22.9, -18.4, -8.1)` to `(32.3, 24.3, 43.7)`
- **Spatial layout:** **L-shaped winding courtyard terrace** (T1 front-left → 2 separated stepping blocks → stepped corner jump room back-left → straight east narrow dash beam → T2 landing courtyard → angled leap column up into T3's cantilevered SW landing balcony & belfry upper-right).
- **Modeled features (verified in Round 6 renders):**
  - **T1 Courtyard Maze:** Square cutaway limestone courtyard with a lowered north archway lip (`T1_WallN` height `3.6`, arch `5.4 × 2.8`), east doorway, low south/west parapet walls, corner pillars with brass caps, interior maze walls, stepped jump ledges, two glowing amber-gold jump pads, and a stepped limestone plinth underside.
  - **Separated Stepping Blocks & Corner Jump Room:** Corner jump room, dash span, T2 deck, and T3 belfry expose an open gap containing **two clearly separated floating stepping blocks** (`BridgeStep1` and `BridgeStep2`), **each topped with a glowing amber jump pad**, now clearly visible in **both** `option_a_hero.jpg` (camera vector `(-0.42, -0.98, 0.50)`, `fill = 0.88`, `lens = 42.0`) and `option_a_topdown.jpg`.
  - **Dash Span:** Narrow brass-and-cyan dash beam framed by **two rounded Roman aqueduct arches built from 11 discrete voussoir wedge segments with brass keystones** and **three glowing cyan dash rings** (`DashRing_0..2`).
  - **T2 → T3 Transition & Cantilevered Landing Balcony:** Cutaway landing courtyard with a glowing lavender leap launch pad, brass trim ring, angled lavender leap column, and **three glowing leap rings** (`LeapRing_0..2`) arriving directly onto a **projecting limestone/brass cantilevered SW landing balcony** (`T3_RecvBalcony`, `T3_RecvTrim`, glowing lavender `T3_LeapRecvPad`, brass collar ring `T3_LeapRecvRing`, short cantilevered walkway `T3_RecvBridge`, and twin underside brass struts) positioned **cleanly outside T3's octagonal roof edge** in both hero and top-down views.
  - **T3 Clockwork Belfry:** Single open **octagonal belfry tower** (`(23.0, 16.0, 19.5)`, 8 corner columns, luminous lavender inner core, tapered slate dome, brass cupola, and tapered brass spire) fitted with **three extruded toothed brass gear wheels** (two tilted exterior spoked gears plus one flat rim gear).
  - **Scale Proxies:** 3 blocky coral-white/coral-accented Roblox avatars (`Avatar_T1`, `Avatar_T2`, `Avatar_T3`, `~1.82 BU` tall) inside **enlarged golden circular floor marker rings** (`r = 1.24 BU`, tube `0.22 BU`). `Avatar_T1` is nudged to `(t1x - 0.15, t1y - 3.9, t1z)` (`yaw = 28°`) cleanly clear of `T1_PadRing` and the low south wall; `Avatar_T3` stands exposed on the open cantilevered SW landing balcony.
  - **Atmosphere & Clouds:** Cerulean-to-ice vertical sky gradient (`meanLum = 178.1`, `warmth = -72.8`) and sepia-navy ink outlines (`RGB(36, 30, 48)`). **Cloud counts:** `5` low-poly white cloud puffs in the full scene/top-down view (all uncropped); hero framing shows tight cloud margins with zero clipping. Orthographic top-down uses `fill = 0.73`.

---

## Option B — Basalt & Molten-Copper Industrial Foundry
- **Files:** `option_b.py` | `option_b_hero.jpg` | `option_b_topdown.jpg`
- **Geometry stats:** `175` objects · `2,316` verts · `1,916` faces · bbox `(-26.7, -23.9, -7.4)` to `(15.2, 22.6, 46.6)`
- **Spatial layout:** **Offset Z-switchback industrial deck** (T1 front-center hex bay → copper/steel launch stub gantry → angled back-left dash rail → T2 far-left staging deck → angled right-up leap thruster into T3's cantilevered receiving balcony & twin-stack turbine spires).
- **Modeled features (verified in Round 6 renders):**
  - **T1 Foundry Bay:** **6-sided hexagonal cutaway bay** with slatted basalt slag-grate back walls, low cutaway front lips, copper corner buttresses, glowing molten-amber slag floor core, interior angled steel baffle walls, stepped hex underside plinth, and **two satellite hex jump pads** on thickened gusseted copper brackets.
  - **Launch Stub Gantry & Dash Rail:** Sturdy **copper/steel launch stub gantry landing** (`T1_LaunchLanding`, `T1_LaunchTrim`, `T1_LaunchGlow`, inclined ramp girders, twin steel support legs, and copper collar) connecting T1 smoothly into the narrow riveted copper-and-cyan dash rail, framed by **three diagonal A-frame steel gantry arches** and **three cyan hexagonal dash chevron rings**.
  - **T2 → T3 Transition & Receiving Balcony:** Unobstructed hexagonal staging deck and glowing lavender leap pad trimmed with an amber hex ring, angled lavender thruster column with three alternating lavender/amber hex rings arriving directly onto a **cantilevered SW basalt/copper receiving balcony** (`T3_RecvBalcony`, twin underside copper struts, glowing lavender `T3_LeapRecvPad`, and amber hex trim ring `T3_LeapRecvRing`).
  - **T3 Twin-Stack Turbine Belfry & Rear Deck Details:** Two tall octagonal-ribbed basalt/steel/copper stacks with base collars, mid copper band rings, open glowing intake rings (lavender left, amber right), **4 vertical copper cooling fins per upper stack**, upper **copper exhaust bands**, **glowing cyan (left) / amber (right) vent collars**, copper lightning-rod finials, and upper riveted cross-trusses. The T3 rear deck carries a **central steel/cyan valve manifold with copper wheel**, **twin copper pipe runs** feeding both stacks, a **raised rear steel gantry walkway**, and **riveted copper/steel edge railings**.
  - **Scale Proxies:** 3 blocky coral-white/gold-trimmed Roblox avatars (`Avatar_T1`, `Avatar_T2`, `Avatar_T3`, `~1.82 BU` tall) inside **enlarged hexagonal floor marker rings** (`r = 1.24 BU`, tube `0.22 BU`).
  - **Atmosphere & Clouds:** Cooled/softened **dusk sky gradient** from pale warm golden-apricot horizon through dusty rose-plum to soft muted slate-twilight zenith (`bottom (248,212,182) → mid (196,152,158) → top (108,102,134)`, `strength = 0.88`; `meanLum = 158.1`, `warmth = +39.0`) paired with enriched molten copper `(228, 126, 56)` so copper trims and glowing amber/cyan accents pop crisply while staying distinct from A's cerulean day and C's cool indigo twilight. Top-down backdrop softened to `(226, 200, 188)` (`strength = 0.96`; `meanLum = 191.4`, `warmth = +45.4`). Iron-charcoal ink outlines (`RGB(24, 18, 24)`). **Cloud counts:** `4` softened warm low-poly cloud puffs (`(248, 228, 218)`) visible in both hero and top-down views (zero border cropping).

---

## Option C — Crimson-Terracotta & Jade Sky-Sanctum
- **Files:** `option_c.py` | `option_c_hero.jpg` | `option_c_topdown.jpg`
- **Geometry stats:** `207` objects · `3,548` verts · `2,876` faces · bbox `(-31.8, -22.6, -7.6)` to `(25.5, 28.2, 47.3)`
- **Spatial layout:** **Sweeping diagonal curved-path sanctum** viewed from a broadside ~65° off-axis hero angle (T1 front-right circular courtyard → 3 separated torii gates → T2 mid-left leap garden → diagonal leap beam → exposed SE lavender entry terrace → T3 4-tier pagoda spire upper-left).
- **Modeled features (verified in Round 6 renders):**
  - **T1 Zen-Courtyard Maze:** Circular cutaway terracotta deck with jade rim, tapered stone/crimson underside, curved low cinnabar perimeter walls, **two circular moon-gate doorways**, two inner concentric arc maze walls, central glowing amber jump pad, and two lantern plinths.
  - **Diagonal Dash Rail & Torii Arches:** Narrow 3-segment jade-lacquered dash rail with glowing cyan strip and gold trim, flanked by **three fully separated vermilion curved torii-style gatehouse arches** (zero overlap in hero view) and **three cyan diamond boost rings**.
  - **T2 → T3 Transition & Exposed Entry Terrace:** Circular jade-rimmed leap garden with curved screen wall, glowing lavender leap pad, and angled leap beam with three diamond boost rings terminating on an **exposed glowing lavender leap entry terrace** (`T3_EntryTerrace`, jade rim, gold diamond trim, and short jade bridge) positioned **cleanly outside T3's flared pagoda eaves**.
  - **T3 4-Tier Pagoda-Belfry Spire:** Positioned at `(-24.2, 20.6, 20.5)` with tightened lowest flared eave (`eave_r = 8.4`); four stacked open crimson-pillar tiers with multi-ring curved jade-teal eaves (upturned corners with gold finials), hanging glowing lantern cages under all 4 corners of every tier, alternating terracotta/lavender cores, and a tapered gold finial spire ringed by 3 small gold diamonds.
  - **Scale Proxies:** 3 blocky coral-white/gold-trimmed Roblox avatars (`Avatar_T1`, `Avatar_T2`, `Avatar_T3`, `~1.82 BU` tall) inside **enlarged diamond floor marker rings** (`r = 1.24 BU`, tube `0.22 BU`), with `Avatar_T3` on the exposed SE entry terrace.
  - **Atmosphere & Clouds:** Tightened hero camera framing (`fill = 0.95`, vector `(-0.25, -0.97, 0.34)`, `lens = 42.0`) matches the visual fill of Options A and B while keeping all `4` rose-cream low-poly cloud puffs pulled cleanly inward (`(-26.5, 2.0, 6.0)`, `(23.5, 6.0, 4.0)`, `(-2.0, 24.0, 14.0)`, `(26.5, -11.5, 0.5)`) with **zero border cropping**. Cool **twilight indigo-violet to soft rose-lavender hero sky gradient** (`meanLum = 121.7`, `stdLum = 28.8`, `warmth = -34.0`) and **twilight periwinkle-violet top-down backdrop** (`meanLum = 174.2`, `stdLum = 21.1`, `warmth = -44.1`, `dRGB = 55.10` vs Option A top-down). Deep plum ink outlines (`RGB(34, 14, 24)`).

---

## Measured Image Metrics (`800×450`, progressive optimized JPEG from `1280×720` LANCZOS, limit `35,840 B`)

| File | Dims | Bytes | JPEG `q` | Mean RGB | Mean Lum | stdLum | Warmth (`R−B`) | Status |
|---|---|---:|---:|---|---:|---:|---:|---|
| `option_a_hero.jpg` | `800×450` | `34,023` | `90` | `(147.5, 183.0, 220.3)` | `178.1` | `33.6` | `-72.8` | PASS |
| `option_a_topdown.jpg` | `800×450` | `34,115` | `92` | `(192.5, 219.0, 237.2)` | `215.1` | `24.5` | `-44.6` | PASS |
| `option_b_hero.jpg` | `800×450` | `34,338` | `90` | `(186.7, 150.7, 147.7)` | `158.1` | `28.8` | `+39.0` | PASS |
| `option_b_topdown.jpg` | `800×450` | `35,020` | `92` | `(217.3, 185.8, 171.9)` | `191.4` | `28.9` | `+45.4` | PASS |
| `option_c_hero.jpg` | `800×450` | `34,616` | `90` | `(119.3, 119.2, 153.3)` | `121.7` | `28.8` | `-34.0` | PASS |
| `option_c_topdown.jpg` | `800×450` | `30,606` | `92` | `(183.2, 166.1, 227.4)` | `174.2` | `21.1` | `-44.1` | PASS |

### Pairwise `dRGB` Separation

| Pair | Hero `dRGB` | Top-Down `dRGB` |
|---|---:|---:|
| Option A vs Option B | `88.65` | `76.78` |
| Option A vs Option C | `96.73` | `55.10` |
| Option B vs Option C | `74.56` | `67.00` |

*(Hero `dRGB` from `check_t1_t3_blender.py --require-guide`; top-down `dRGB` computed via NumPy float64 RGB Euclidean distance across the final `800×450` JPEGs.)*

## Director Selection Snapshot & Stage 2 Next Step
- **Option A** — Best fit if the game targets a **bright, classic daylight adventure** look with rounded voussoir Roman arches, unmistakable toothed brass gears, dual separated stepping-block jumps clearly visible in both views, an exposed cantilevered SW leap balcony with `Avatar_T3`, and ultra-clean courtyard readability.
- **Option B** — Best fit if you want a **high-contrast industrial foundry** silhouette against a cooled golden-apricot to muted slate-twilight dusk sky that lets molten-copper trims and amber/cyan accents pop, featuring bold hex bays, a connected launch stub gantry, A-frame steel gantries, a cantilevered receiving balcony, and crisp twin-stack turbine details (top-down uses a slight `7°` orthographic tilt so the turbine stack bands read clearly).
- **Option C** — Best fit if you want a **distinctive stylized sky-sanctum** twilight mood with tight hero presence matching A and B, flowing circular/diagonal geometry, cleanly separated vermilion torii gates, luminous jade pagoda roofs with clear eave clearance to an exposed leap entry terrace, warm lantern accents, and distinct periwinkle-violet top-down plan separation (`dRGB = 55.10` vs Option A).

**Stage 2 handoff:** Once a winning option is selected, Stage 2 will expand it with an **annotated modular-piece breakdown sheet** (including the T1/T2/T3 corner callouts intentionally omitted from Stage 1 beauty renders, plus individual wall, arch/gantry/torii, deck, jump/dash/leap pad, and belfry modules) alongside **exact Roblox stud grid dimensions** mapped to `GameConfig.CELL_STUDS = 48` (`1 BU ≈ 3 studs`).
