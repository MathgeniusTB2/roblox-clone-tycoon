# Art Direction Bible — Player Tycoon Base Hub (`base_hub`)

**Repository:** `MathgeniusTB2/roblox-clone-tycoon`  
**Source Ground Truth:** `src/ReplicatedStorage/Shared/GameConfig.luau` & `src/ServerScriptService/TycoonBuilder.server.luau` (`main` SHA `f2069ac2b109eff0ae748260bf5bc8c17a19a8dd`)  
**Target Style:** Stylized, Roblox-achievable *Warm Mediterranean Limestone × Brushed Brass Steampunk × Dark Slate Sky-Citadel*  
**Aspect Ratio Standard for Concept Sheets:** `16:9` (zero text clutter, grounded architectural craft, instant clone-clear spatial readability)

> **Image Generation Status (Round 1 Actor):** `image_gen:generate_image` is not exposed in this subagent runtime toolset, so **0 PNG concept sheets were generated in this turn**. Complete, self-contained, copy-paste-ready **16:9 concept art prompts** for Sheets 1–4 are provided in **Section 9** for immediate Coordinator rendering.

---

## 1. Core Visual Identity & Mood Pillars

1. **Sunlit Mediterranean Craft (Approachability & Warmth)**
   - Primary floating island decks, viaduct arches, and rear belvedere read like sun-baked travertine/limestone coastal architecture suspended in the sky.
   - Deep azure-teal ocean below (`OceanBase RGB(36, 138, 168)`), 14 distant Mediterranean cliff islands (`R=1240..2280`) crowned with cypress silhouettes and lighthouses, and 3 heroic sloops (`R=840`) trailing V-shaped foamy wakes anchor the scale and golden-hour wonder.
2. **Brushed Brass Precision (Clockwork Steampunk Identity)**
   - Structural belts, cannon embrasures, armillary rings, deck trims, bollards, stasis frames, and plaque borders use cohesive Brushed Brass `#D6AC4A` (`RGB(214, 172, 74)`).
   - Machinery feels handcrafted, nautical, and optimistic—never rusty, grimy, or dystopian.
3. **High-Contrast Dark Slate Clarity (Gameplay Figure-Ground Separation)**
   - Dark Slate `#363E4A` / `#303846` inlaid carpets, the `14`-stud-wide `CentralRunner`, and `#101622` signage frames cut crisp silhouettes against the bright limestone deck so players immediately spot paths, pads, clones, and unlockable kiosks.
4. **Ascendant Sky-Citadel Progression (Visible Power Fantasy)**
   - Every base sits inside a 4-base amphitheater ring at `BASE_RING_RADIUS = 640` studs, elevated at **`HUB_HEIGHT_Y = 148.0`** studs above `KILL_FLOOR_Y = 2.0`, facing inward (`CFrame.lookAt(center, Vector3.new(0, hubY, 0))`) toward the central 5-tier Sky-Tower:
     - **T1 Sunlit Basin** (`y = 24`)
     - **T2 Azure Aqueducts** (`y = 84`)
     - **T3 Clockwork Belfry** (`y = 152`)
     - **T4 Aether Shipyard** (`y = 256`)
     - **T5 Sun-Astrolabe** (`y = 404`)
     - **Astrolabe Crown** (`y = 740`)
   - Players progress visually from an open, serene starter sky-dock to a roaring, golden-crowned Sky-Citadel crowned by violet/gold Gem-tier monuments.

---

## 2. Exact Color Palette & Material Ratios

All transparent/glossy cyan elements enforce **`Reflectance = 0`** to prevent harsh sky-box washout and keep silhouettes crisp across lighting angles. Target surface-share percentages below are art-direction targets calibrated to preserve warm-cool figure-ground contrast on the floating island.

| Surface Role | Name | Hex | RGB | Roblox `Enum.Material` | Target % Surface Share | Notes / Rules |
| --- | --- | --- | --- | --- | --- | --- |
| Primary Deck & Viaduct | Warm Limestone | `#CCC2AE` | `RGB(204, 194, 174)` | `Limestone` | **38%** | Main Deck (`200 × 152`), Belvedere (`52 × 12`), North Apron (`24 × 10`), viaduct piers/roadbed |
| Carpets, Runner & Sub-Deck | Dark Slate | `#363E4A` / `#303846` | `RGB(50, 58, 74)` (SubDeck) | `Slate` | **24%** | Inlaid zone carpets, `CentralRunner`, SubDeck; staggered `Y` inlay `>= 0.03` studs |
| Underbelly Cliffs | Deep Basalt | `#323640`–`#525258` | `RGB(50, 54, 64)`–`RGB(82, 82, 88)` | `Basalt` | **16%** | 4-layer tapered `HubCliff_1..4`, 6 inverted-wedge `CliffShoulder`s, viaduct footings |
| Structural Trim & Machinery | Brushed Brass | `#D6AC4A` | `RGB(214, 172, 74)` | `Metal` | **11%** | HullBelt, trim rails, embrasures, armillary rings, bollards, plaque frames, turbines |
| Foliage & Ground Accents | Mediterranean Cypress Green | `#3E7648` | `RGB(62, 118, 72)` | `Grass` / `LeafyGrass` | **5%** | 4 `MossLedge` rims, rear Belvedere cypress urns, distant island flora |
| Vat Glass, Railings & Water | Cyan Glass / Water | `#76D4EE` | `RGB(118, 212, 238)` | `Glass` / `SmoothPlastic` | **3%** | **`Reflectance = 0`** mandatory; Grand Clone Vat glass, railings, dual-layer waterfalls |
| Signage Backplates | Deep UI Slate | `#101622` | `RGB(16, 22, 34)` | `SurfaceGui` (`LightInfluence = 0`) | **1%** | Rounded dark-slate backplates with wing-accent borders |
| Endgame / Gem Accents | Gem Violet & Sovereign Gold | `#BE80FF` / `#FFD656` | `RGB(190, 128, 255)` / `RGB(255, 214, 86)` | `Neon` / `SmoothPlastic` | **2%** | Reserved strictly for Gem-purchased, late-game, `Solar Crown`, and `Apex Sovereign` assets |

### Wing & Team Accent Swatches
- **Wing Accents (`GameConfig.BASE_ZONES`):**
  - `chamber` (**CLONE FOUNDRY**): Warm Gold `#F6C044` `RGB(246, 192, 68)`
  - `armory` (**ACROBAT ARMORY**): Sky Cyan `#44CEF2` `RGB(68, 206, 242)`
  - `launch` (**SKY LAUNCHERS**): Launch Amber `#F8843E` `RGB(248, 132, 62)`
  - `utility` (**VAULT & INDUSTRY**): Emerald Mint `#62E898` `RGB(98, 232, 152)`
- **Diegetic Launch Accent:** `CloneJumpPad` (`LAUNCH PAD -> T1`): Teal `Neon` `RGB(72, 212, 198)`
- **Plot / Team Colors (`plotColors`):**
  - **Blue:** `RGB(58, 128, 255)`
  - **Coral:** `RGB(242, 86, 108)`
  - **Mint:** `RGB(68, 212, 138)`
  - **Gold:** `RGB(242, 188, 64)`

---

## 3. Lighting, Atmosphere & Horizon Stack (`TycoonBuilder.server.luau:20-58`)

Use these exact verified engine settings as the baseline for all concept renders and Studio verification:

- **Core Lighting**
  - `LightingStyle`: `Enum.LightingStyle.Realistic`
  - `GlobalShadows`: `true`
  - `ShadowSoftness`: `0.65`
  - `ClockTime`: `15.2` (late warm golden afternoon; long sculpted shadows across limestone decks without darkening north-facing cannon embrasures)
  - `GeographicLatitude`: `22`
  - `Brightness`: `2.65`
  - `ExposureCompensation`: `-0.05`
  - `Ambient`: `RGB(98, 108, 126)` (cool atmospheric fill in shadows)
  - `OutdoorAmbient`: `RGB(150, 158, 176)`
  - `ColorShift_Top`: `RGB(255, 224, 174)` (warm sunlit gold)
  - `ColorShift_Bottom`: `RGB(88, 124, 162)` (cool sky/ocean bounce under floating cliff overhangs)
  - `EnvironmentDiffuseScale`: `0.92`
  - `EnvironmentSpecularScale`: `1.0`
- **Atmosphere**
  - `Density`: `0.25`
  - `Offset`: `0.08`
  - `Haze`: `1.55`
  - `Glare`: `0.0`
  - `Color`: `RGB(184, 214, 236)`
  - `Decay`: `RGB(122, 160, 198)`
- **Post-Processing**
  - `BloomEffect`: `Intensity = 0.06`, `Size = 10`, `Threshold = 2.4` (keeps sunlit limestone completely halo-free while allowing only `Neon` conduits, teal Jump Pad, and ignited `Solar Crown` to gently bloom)
  - `ColorCorrectionEffect`: `Saturation = 0.14`, `Contrast = 0.12`, `Brightness = -0.02`, `TintColor = RGB(255, 249, 238)`
- **Ocean & Horizon Framing**
  - `OceanBase`: `RGB(36, 138, 168)` with dual scrolling ripple textures (`RGB(168, 228, 250)` / `RGB(204, 244, 255)`)
  - **14 Mediterranean cliff islands** (`R = 1240..2280`) with cypress trees & lighthouses framing the skyline behind the amphitheater
  - **3 heroic sloops** (`R = 840`) with V-shaped foamy wakes giving immediate motion and nautical scale far below the `148`-stud deck height

---

## 4. Spawn Sightline, Leading Lines & Diegetic Wayfinding Rules

Zero floating UI clutter—players read the entire objective loop straight through architecture, color, and light from the very first frame.

1. **T-Shaped Deck & Anchored First-Frame Composition**
   - **Main Deck:** `200 × 152` studs (`X[-100..100], Z[-74..78]`, top surface `Y = 0`).
   - **Rear Belvedere Garden (south, behind spawn):** `52 × 12` studs (`X[-26..26], Z[78..90]`) with cypress urns, brass telescopes, and wood benches (frames the back edge without competing for forward attention).
   - **North Bridge Landing Apron:** `24 × 10` studs (`X[-12..12], Z[-84..-74]`) with `ReturnPad` at `(0, 0.25, -79)`.
   - **Moored Sky-Skiff:** Floating wooden/brass airship at `(+118, +6, +28)` tethered with 2 rope `Beam`s to a brass bollard at `(98, 1.6, 28)` — provides peripheral storybook framing on the right without blocking the north axis.
2. **Northbound Sightline Sequence (Spawn → Sky-Tower)**
   - **Spawn Point `(0, 0.6, 62)`:** Player stands on the `24`-stud-diameter **Astrolabe Brass/Marble Compass Medallion**, facing north (`-Z`).
   - **Central Promenade:** `14`-stud-wide Dark Slate `CentralRunner` lined with Brushed Brass rails and **4 pointing `GuideChevron`s** pulling the eye directly north.
   - **Centerpiece Threshold `(0, 0, 10)`:** Flush `gem_crown_aura` altar framed by the **44.5-stud-tall Solar Crown Arch** (`piers at ±16.5, Z = 10`, rotating 3-ring brass armillary core at `Y = 35`, teaser plaque at `Y = 15`). Even when dormant in Stage 1, the arch cleanly frames the next landmark beyond it like a telescope aperture.
   - **Primary Launch Goal `(0, 0, -24)`:** Glowing teal `Neon` **`LAUNCH PAD -> T1`** (`CloneJumpPad`, `RGB(72, 212, 198)`), sitting dead-center on the runner as the brightest cool focal point on the starter deck.
   - **North Cannon Battery (`SKY LAUNCHERS`, `Z = -52..-62`):** Curves gently outward on both sides of the central runner, keeping the viaduct mouth unobstructed.
   - **Sloped Stone Viaduct Causeway:** Descends from North Apron `(0, -0.05, -84)` at an exact **`21.3°`** slope down to the Harbor Ring (`R = 238, Y = 24`), reinforced with limestone piers, basalt footings, brass mid-ties, `T1GatePillar` / `T1GateLintel`, and an `ExpressPad` near the bridge end.
   - **Ultimate Horizon Anchor:** The towering 5-tier **Sky-Tower** (rising to `y = 404` T5 Sun-Astrolabe and `y = 740` Astrolabe Crown) rises straight across the bay on the player's axis.
3. **Diegetic Signage & Floor Conduits**
   - **Wing Color Coding:** All inlays, conduits, and plaque borders match the 4 wing accent colors strictly (Gold West, Cyan East, Amber North, Emerald SE).
   - **Rounded Signage Plaques:** Dark slate `#101622` + wing-accent border `SurfaceGui` with **`LightInfluence = 0`** so text stays crisp in both shadow and direct afternoon glare.
   - **40° Tilted Upgrade Pedestals:** Angled toward an approaching player's standing camera height (`~5` studs) for instant glanceability without screen-space popups.
   - **`StarterBeacon`:** Warm gold glow frame wrapping the FREE `chamber_unlock` pad at `(-26, 20)` so the player's eye pivots naturally from the central runner to their first zero-cost click.
   - **Floor Circuit Conduits:** Non-crossing (`0` crossings) color-coded recessed/inlaid strips (sky blue, brass, teal, amber, gold, emerald) connecting prerequisite pads directly to dependent machines—turning the floor itself into a legible physical tech tree.

---

## 5. The 4 Base Wings — Silhouette, Hero Props & Material Contrast

Exact local coordinates and footprints from `GameConfig.BASE_ZONES`:

| Wing ID | Label | Local Center `(cx, cz)` | Size `(sx × sz)` | Accent Color | Silhouette & Hero Props | Material Contrast | Upgrade Count |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `chamber` | **CLONE FOUNDRY** | `(-56, 12)` | `82 × 104` | Warm Gold `#F6C044` `RGB(246, 192, 68)` | Tall vertical glass-and-brass industry: **Grand Clone Vat** at `(-56, -24)` (`18`t × `11`w glass+brass cylinder with spinning hologram); **Clone Roles Dais** at `(-58, 72)` (Balanced / Harvester / Sprinter / Hunter); twin-arch swing rig (`12`t), `Triple Mega-Bay Rotunda` (`16.5`t ribbed brass dome), `Apex Sovereign Shrine` (`15`t obsidian-brass dais with 3 spinning gold halos), `Hive Overclock` tower. | Dark Slate carpet + Warm Limestone pads + Brushed Brass ribs + Cyan Glass (`Reflectance=0`) + Gold/Violet endgame neon. | **14 upgrades** (FREE `chamber_unlock` at `(-26, 20)` through Dasher T2, Leaper T3, Grappler T4, Apex T5, Mega Bay 8, Hive Overclock Gem) |
| `armory` | **ACROBAT ARMORY** | `(56, -12)` | `72 × 64` | Sky Cyan `#44CEF2` `RGB(68, 206, 242)` | Crisp, airy pavilion & sleek motion gear: **Armory Pavilion rack** at `(90, -12)` with **4 mannequin alcoves** (Strider, Dash, Leap, Grapple); low-to-medium shrine pedestals preserving sightlines toward the moored Sky-Skiff at `(+118, +6, +28)`. | Dark Slate floor + Sky Cyan accent strips + Brushed Brass racks + SmoothPlastic cyan/teal/violet/amber showcase glows. | **9 upgrades** (`self_speed` at `(28, 10)` & `self_dash` at `(50, 10)` through Leap, Impulse Coil, Thermal Flow, Grapple Hook, Long Tether) |
| `launch` | **SKY LAUNCHERS** | `(0, -58)` | `148 × 28` | Launch Amber `#F8843E` `RGB(248, 132, 62)` | Horizontal crescent fortress silhouette framing the north cliff edge: curved battery of brass-embrasure cannons (`launcher_t2` at `(-62, -52)`, `launcher_t3` at `(-28, -62)`, `launcher_t4` at `(28, -62)`, `launcher_t5` at `(62, -52)`) + central teal `CloneJumpPad` (`LAUNCH PAD -> T1`) at `(0, -24)` + Viaduct `ExpressPad`. | Heavy Basalt/Limestone embrasures + Brushed Brass barrels + Launch Amber glowing breach trims & trajectory cues. | **4 cannons** (`launcher_t2`, `launcher_t3`, `launcher_t4`, `launcher_t5`) |
| `utility` | **VAULT & INDUSTRY** | `(50, 44)` | `68 × 44` | Emerald Mint `#62E898` `RGB(98, 232, 152)` | Grounded, ornate clockwork-mercantile corner: **Grand Vault & Foundry facade** at `(+50, 73.5)` with spoked brass vault door; Orrery Table, Kinetic Reactor, Compound Mint, Steam Boiler, Gem Refinery, and the centered **`gem_crown_aura` Solar Crown** (`(0, 10)`, `240 Gems`). | Warm Limestone facade + Deep Basalt foundation + Brushed Brass spoked vault wheel & gears + Emerald Mint & Sovereign Gold emissives. | **7 upgrades** (`vault_tube_1` at `(28, 32)` `$35` & `vault_scout` at `(28, 54)` through Kinetic Reactor, Compound Vault, Turbine Drip, Gem Refiner, and centered `gem_crown_aura` Solar Crown) |

*(Total accounted upgrades: `14 + 9 + 4 + 7 = 34` upgrades.)*

---

## 6. Multi-Stage Base Evolution (4 Distinct Progression Stages — All 34 Upgrades)

Every player transforms the **exact same `200 × 152` island footprint** through 4 unmistakably legible skyline, lighting, and silhouette milestones:

| Stage | Upgrade Count & Tier | Skyline Height & Silhouette Density | Lighting, Emissive Intensity & Active VFX | Floor Conduits & Material Accents | Active Structures & Upgrades |
| --- | --- | --- | --- | --- | --- |
| **Stage 1: Humble Starter Sky-Dock** | **`0–2` upgrades** (`$0–$220`) | Open, breathable limestone deck with clear horizon lines. Dominant vertical mass is the **dormant `44.5`-stud Solar Crown Arch** (`piers ±16.5, Z=10`), framing the central Sky-Tower. Underbelly turbines spin slowly; dual waterfalls plunge `120` studs into mist. | Dormant Solar Crown (`PointLight` **off**, brass rings idle). Calm golden afternoon sunlight (`ClockTime 15.2`, subtle `Bloom 0.06`). Only two bright cues pull the eye: **gold `StarterBeacon`** on FREE `chamber_unlock` `(-26, 20)` and **teal `LAUNCH PAD -> T1`** `(0, -24)`. | Floor circuit conduits dark/dormant; only base architectural Warm Limestone `#CCC2AE`, Dark Slate `#363E4A`, and Brushed Brass `#D6AC4A` active. | Grand Clone Vat **dormant (`LOCKED`)**. Only **5 root pads visible**: `chamber_unlock` (FREE, gold glow), `self_speed` `(28, 10)`, `self_dash` `(50, 10)`, `vault_tube_1` `(28, 32)`, `vault_scout` `(28, 54)`. Moored Sky-Skiff & viaduct open to T1 Harbor Ring. |
| **Stage 2: Early Industrial Outpost** | **`3–14` upgrades** (Cash **T1–T2**) | Asymmetric industrial silhouette awakens on the West (Clone Foundry) and SE (Vault) decks while the East Armory displays crisp knee-to-chest shrine pedestals. North edge gains its first cannon (`launcher_t2` west embrasure). | **Grand Clone Vat ignites** with warm gold hologram + spinning figure. Subtle localized warm gold/emerald/cyan glows populate active kiosks (`PointLight` budget remains strictly ≤ 6). First clone launch arcs begin firing from west embrasure toward T2. | Wing-coded floor conduits **light up per unlocked link** (Gold west, Cyan east, Emerald SE, Amber north-west). Slight increase in dynamic motion (bellows, spinning reactor/orrery). | **West:** `chamber_unlock`, Vat ignition, `Fast Vat` bellows, `Clone Bay +1` stasis pod, Dasher (T2). **East:** `Dash Boots` + `Strider` shrines light up. **SE:** `Cash Drip I`, `Orrery Table`, `Kinetic Reactor` spinning. **North:** `Cannon -> T2` `(-62, -52)` active. |
| **Stage 3: Mid-to-Late Sky-Foundry** | **`15–28` upgrades** (Cash **T3–T4**) | Dense mid-rise brass-and-glass sky-foundry. West Wing rises to **`12`-stud-tall** `Leap` / `Grapple` twin-arch swing rig; North crescent gains symmetrical mid-battery framing (`T3` & `T4` bracketing the viaduct); SE Vault & Industry fills its `68 × 44` footprint completely. | Vibrant multi-hue wing accents (`#F6C044` gold, `#44CEF2` cyan, `#F8843E` amber, `#62E898` emerald) plus Armory violet/teal showcase highlights. **Echo-Link thermal pipe glows** feeding directly into the Vat. Visible player & clone launch traffic arcing dynamically toward T3–T4. | Majority of non-crossing floor circuit conduits active and pulsing cleanly across all 4 zones, creating a glowing brass-and-neon floor schematic. Early **violet/amber endgame trim** previews appear on high-tier Armory shrines. | **West:** `Echo-Link` thermal pipe, `Battery`, `Wind-Tunnel`, `Leap` / `Grapple` twin-arch swing rig (`12`t), Leaper (T3), Grappler (T4). **East:** Armory showcases glow cyan/teal/violet/amber (`Leap`, `Impulse Coil`, `Thermal Flow`, `Grapple Hook`, `Long Tether`). **SE:** `Compound Mint`, `Steam Boiler`, `Gem Refinery` (`Compound Vault`, `Turbine Drip`, `Gem Refiner`). **North:** `Cannon -> T3` `(-28, -62)` & `Cannon -> T4` `(28, -62)` bracket the north viaduct. |
| **Stage 4: Ascended Sky-Citadel** | **`29–34` upgrades** (Gems **T5 Endgame**) | Monumental stepped citadel skyline: **`16.5`-stud ribbed brass dome** (`Triple Mega-Bay Rotunda`), **`15`-stud obsidian-brass `Apex Sovereign Shrine`** with **3 spinning gold halos**, `Hive Overclock` tower, east-embrasure `Cannon -> T5`, all crowned centrally by the blazing **`44.5`-stud `Solar Crown`**. | **`Solar Crown` fully ignited** — `PointLight` **on**, rotating 3-ring brass armillary core at `Y = 35` blazing Sovereign Gold `#FFD656`, glowing sun-core altar at `(0, 0, 10)` casting warm radiant accent light (bounded by `Bloom Threshold = 2.4` so limestone stays crisp). Roaring cannon arcs on T5. | Full island circuit network **100% illuminated** (`0` crossings). **Gem Violet `#BE80FF`** & **Sovereign Gold `#FFD656`** trim harmonize across West, East, North, and SE monuments, tying all 4 wings into one unified sovereign palette. | **West:** `Apex Sovereign Shrine` (`15`t dais, 3 spinning gold halos), `Triple Mega-Bay Rotunda` (`16.5`t ribbed brass dome), `Hive Overclock` tower (Gem), Apex (T5), Mega Bay (8). **North:** `Cannon -> T5` `(62, -52)` roaring from east embrasure. **Center (`0, 10`):** `gem_crown_aura` **`Solar Crown`** (`240 Gems`) blazing gold. |

---

## 7. Roblox Studio Buildability, Grounding & Z-Fighting Rules

1. **Primitive & Material Budget**
   - Low-poly stylized `SmoothPlastic` / `Metal` / `Limestone` / `Slate` / `Basalt` primitives only; avoid high-tri imported meshes for repetitive trim or brackets.
   - Maintain **`Reflectance = 0`** on Glass/SmoothPlastic cyan (`#76D4EE`) elements (vat glass, railings, waterfalls) to prevent environment-map glare blowout.
2. **Shadow & Light Budget**
   - **`CastShadow = false`** on all small trims, rivets, conduit strips, bollards, and tiny props to preserve GPU shadow-map sharpness for hero silhouettes (`Solar Crown Arch`, `Grand Clone Vat`, `Triple Mega-Bay Rotunda`, `Apex Sovereign Shrine`).
   - **Max ~`6` `PointLight` slots per base** (4 bases simultaneously visible in the ring → `~24` base lights total). Prioritize: (1) `Solar Crown` center when unlocked, (2) `Grand Clone Vat`, (3) `LAUNCH PAD -> T1`, (4–6) rotating hero accents per wing stage.
3. **Zero Z-Fighting (Staggered Y Inlays)**
   - Every inlaid carpet, `CentralRunner`, conduit strip, compass medallion ring, and pad plinth **must separate vertically by `>= 0.03` studs** from the surface immediately beneath it:
     - Main Deck top surface: `Y = 0.00`
     - Zone Carpets / `CentralRunner`: `Y = +0.03` to `+0.06`
     - Floor Circuit Conduits / `GuideChevron`s: `Y = +0.09` to `+0.12`
     - Upgrade Pad Plinths / `ReturnPad` (`0, 0.25, -79`): `>= +0.15`
4. **Grounded Underbelly & Environmental Storytelling**
   - Floating island cliffs (`HubCliff_1..4`) must taper naturally under the `200 × 152` deck via 6 inverted-wedge `CliffShoulder`s and 4 `MossLedge` rims—no raw floating rectangular slabs.
   - **2 underside buoyancy turbines** (`±68, -22, 0`) must visually socket into recessed basalt/brass brackets rather than hovering disconnected.
   - **2 dual-layer cascading waterfalls** (`±84, -62, -70`) must originate inside carved limestone/slate spillways and plunge `120` studs smoothly into ocean mist clouds.
   - **Moored Sky-Skiff** (`+118, +6, +28`) must connect continuously via 2 rope `Beam`s to its deck bollard `(98, 1.6, 28)`.
5. **Signage & Readability**
   - All `SurfaceGui` signage uses rounded `#101622` dark-slate backplates, wing-colored borders, and **`LightInfluence = 0`**; upgrade pedestals are tilted **`40°`** toward approach vectors.
6. **Collision Hygiene**
   - Decorative trims, grass tufts, mist layers, rope `Beam`s, and hologram figures use `CanCollide = false` (and `CanTouch = false` / `CanQuery = false` where non-interactive) so fast players using Dash, Leap, and Grapple never snag on micro-geometry.

---

## 8. Stage 2 Implementation Checklist & Concrete Lighting/Material Delta Opportunities

### What Already Matches `TycoonBuilder.server.luau`
- Exact amphitheater world layout (`BASE_RING_RADIUS = 640`, `HUB_HEIGHT_Y = 148.0`, 4 inward-facing bases, 5-tier Sky-Tower + Astrolabe Crown horizon).
- Exact T-shaped deck (`200 × 152` main deck, `52 × 12` rear belvedere, `24 × 10` north apron), 4 cliff strata, 6 shoulders, 4 moss ledges, 2 turbines, 2 waterfalls, moored Sky-Skiff, and `21.3°` sloped stone viaduct.
- Exact `Lighting`, `Atmosphere`, `BloomEffect`, `ColorCorrectionEffect`, ocean ripple textures, 14 islands, and 3 sloops.
- Exact 4 wings (`chamber`, `armory`, `launch`, `utility`), hex colors, hero coordinates, 34 upgrades, `LightInfluence = 0` plaques, `40°` tilted pedestals, and `StarterBeacon`.

### High-Impact Stage 2 Delta Opportunities (Good → 10/10)
- [ ] **Structural Brackets Under Overhangs & Turbines:** Add angled Brushed Brass/Basalt gusset brackets under the `24 × 10` North Apron, rear `52 × 12` Belvedere, and both `±68, -22, 0` buoyancy turbines so floating mass feels authentically engineered from below.
- [ ] **Thicker Brass Rails & Rope Rigging Accents:** Slightly thicken perimeter brass handrail caps and add draped brass-ferrule rope accents near the Sky-Skiff bollard `(98, 1.6, 28)` and `T1GateLintel` so silhouettes remain legible from `640` studs across the bay.
- [ ] **Diegetic Pad Arrows & Micro-Motion Cues:** Add subtle recessed chevron inlays leading from `LAUNCH PAD -> T1` `(0, -24)` toward the curved North Cannon Battery and from `chamber_unlock` `(-26, 20)` into the `Grand Clone Vat` `(-56, -24)` to reinforce flow without adding text.
- [ ] **Horizon Contrast Polish:** Test slight warm/cool separation between the sunlit `Solar Crown` gold (`#FFD656`) and the cool distant `Atmosphere` `Decay` (`RGB(122, 160, 198)`) at Stage 4 so the `44.5`-stud arch pops cleanly even against the bright afternoon sky without lowering `Bloom Threshold` below `2.4`.
- [ ] **Clone-Clear Readability Audit:** Confirm during Stage 3–4 peak clutter that dark-slate `CentralRunner` borders (`#363E4A`) and `plotColors` team accents remain unobstructed for fast Dash/Leap/Grapple sightlines across the deck.
- [ ] **Z-Fighting & Light-Slot Verification Pass:** Audit every new inlay for `>= 0.03` stud vertical separation, verify `CastShadow = false` on all small trims, verify `Reflectance = 0` on all cyan Glass/SmoothPlastic parts, and assert active `PointLight` count stays `<= 6` per base across Stages 1–4.

---

## 9. Ready-to-Render 16:9 Concept Sheet Prompts (Quota Fallback)

> **Status:** `image_gen:generate_image` is unavailable in this subagent environment (and parent returned `PIVOT_REASON_AUREUS_IMAGE_GENERATION_OUT_OF_QUOTA`). Copy-paste any prompt below directly into the Coordinator's image renderer (`16:9`, no text overlays).

### Sheet 1 — Hero Establishing 3/4 Aerial View
> **Prompt (`16:9`):**  
> Stylized 3D game environment concept art, Roblox-achievable clean low-poly architectural craft, golden late-afternoon Mediterranean sunlight meeting refined brushed-brass steampunk sky-citadel. Hero 3/4 aerial establishing shot of a floating T-shaped sky-island hub suspended high above a sparkling azure-teal ocean (`#248AA8`). The main deck (`200x152` proportions) is paved in warm sunlit limestone (`#CCC2AE`) with inlaid dark slate zone carpets (`#363E4A`) and a brushed brass perimeter hull belt (`#D6AC4A`), flanked by a curved north cannon battery in warm amber (`#F8843E`), a west clone foundry dome and tall cyan glass vat accented in gold (`#F6C044`), an east acrobat armory pavilion in sky cyan (`#44CEF2`), a southeast clockwork vault corner in emerald mint (`#62E898`), and a towering 44.5-stud central brass armillary Solar Crown Arch. Beneath the island: four tapered layers of dark basalt floating cliffs (`#323640`–`#525258`) trimmed with Mediterranean cypress moss ledges (`#3E7648`), two spinning brass underside buoyancy turbines, and two cascading waterfalls plunging 120 studs into drifting mist clouds. A wooden-and-brass airship skiff floats moored by two taut ropes off the starboard bow. A graceful sloped stone viaduct causeway descends at a 21.3-degree angle from the north apron toward a distant, towering 5-tier central sky-tower across the bay, surrounded by distant cypress cliff islands, tiny white lighthouses, and three wooden sloops leaving foamy V-shaped wakes. Crisp atmospheric perspective, cool sky-blue shadow fill, warm golden top light, zero text, zero UI labels, no gritty grime, ultra-clean stylized game art.

### Sheet 2 — Spawn Sightline & Diegetic Wayfinding
> **Prompt (`16:9`):**  
> Stylized 3D game environment concept art, Roblox-achievable crisp architectural craft, eye-level player spawn perspective looking straight north down the center axis of a sunlit floating Mediterranean-brass sky-dock. Foreground shows the player standing on an ornate 24-stud circular brass-and-marble astrolabe compass medallion (with a stone belvedere implied just behind the camera edge). Stretching straight forward is a wide dark-slate central promenade (`#363E4A`) bordered with brushed brass rails (`#D6AC4A`) and four glowing recessed directional chevrons leading the eye forward. Midground is framed dead-center by a monumental 44.5-stud-tall brushed brass Solar Crown Arch with three delicate concentric armillary rings floating overhead. Beyond the arch glows a crisp teal neon launch pad (`#48D4C6`) resting flush on the slate runner, flanked symmetrically on left and right by curved brass-embrasure launch cannons in warm amber (`#F8843E`). At the left foreground edge a glowing gold starter beacon highlights a single tilted pedestal leading toward a tall glass-and-brass cylinder vat accented in gold (`#F6C044`); at right sits a sleek cyan-accented armory rack (`#44CEF2`). In the distance, a sloped stone viaduct descends over sparkling azure-teal ocean water straight toward a massive 5-tier clockwork sky-tower rising into pale blue golden-afternoon haze. Clean diegetic color coding, tilted dark-slate pedestals, soft realistic shadows, subtle selective bloom only on glowing neon strips, zero text clutter, zero HUD elements, cinematic composition.

### Sheet 3 — Multi-Stage Base Evolution Comparison (4-Stage Progression)
> **Prompt (`16:9`):**  
> Stylized 3D game environment concept art, clean horizontal 4-panel progression lineup showing the exact same floating T-shaped Mediterranean limestone, dark slate, and brushed brass sky-island hub transforming from left to right across 4 distinct tycoon evolution stages, viewed from the same consistent elevated 3/4 isometric camera angle over bright azure-teal ocean in warm late-afternoon light. Panel 1 (Far Left, Humble Starter Sky-Dock): wide open sunlit limestone deck, dormant unlit brass Solar Crown arch, inactive glass vat, bare north edge, only a glowing teal launch pad and one glowing gold starter pad, serene and spacious. Panel 2 (Center-Left, Early Industrial Outpost): west glass vat lights up with a warm gold hologram and bellows pod, cyan acrobat shrines glow on the east side, emerald clockwork orrery and kinetic reactor spin in the southeast corner, one amber brass cannon fires from the north-west embrasure, first recessed floor conduit strips illuminate. Panel 3 (Center-Right, Mid-to-Late Sky-Foundry): dense brass-and-glass industry fills the footprint, glowing thermal pipe feeds the vat, a 12-stud twin-arch swing rig rises in the west wing, compound mint and gem refinery populate the southeast, two amber cannons bracket the north viaduct, vibrant floor circuit conduits connect every wing, cyan/teal/violet/amber armory showcases gleam. Panel 4 (Far Right, Ascended Sky-Citadel): triumphant endgame monumentality featuring a 16.5-stud ribbed brass rotunda dome, a 15-stud obsidian-and-brass sovereign shrine ringed by three spinning gold halos, roaring east amber cannon, blazing fully ignited golden 44.5-stud central Solar Crown Arch casting warm radiant glow, and harmonious violet (`#BE80FF`) and sovereign gold (`#FFD656`) gem trim unifying the entire floating island. Cohesive Roblox-achievable low-poly craft, zero text, zero numbers, crisp architectural comparison.

### Sheet 4 — 4-Wing Color, Material & Silhouette Callout Sheet
> **Prompt (`16:9`):**  
> Stylized 3D game environment architectural callout sheet arranged as a clean 2x2 grid of four floating miniature cutaway vignettes on a soft pale sky-blue backdrop, showcasing the four distinct wing identities of a warm Mediterranean limestone, dark slate, and brushed brass Roblox sky-citadel tycoon hub. Top-Left vignette (Clone Foundry — Warm Gold `#F6C044`): tall 18-stud cyan glass and brushed brass cylinder clone vat with glowing golden hologram, brass bellows, ribbed dome rotunda silhouette, and obsidian-brass apex shrine with three floating gold halos. Top-Right vignette (Acrobat Armory — Sky Cyan `#44CEF2`): airy open pavilion rack with four clean mannequin alcoves on dark slate inlays, sleek brass-and-cyan jump/dash/grapple pedestals, and sky-cyan glowing circuit strips. Bottom-Left vignette (Sky Launchers — Launch Amber `#F8843E`): curved crescent stone-and-basalt embrasure battery holding stylized brushed-brass steampunk launch cannons glowing warm amber inside their barrels, paired with a teal neon jump pad. Bottom-Right vignette (Vault & Industry — Emerald Mint `#62E898`): ornate warm limestone vault facade with a massive spoked brushed-brass vault door, spinning brass orrery table, kinetic reactor, emerald-lit refinery tubes, and miniature floating gem accents in violet (`#BE80FF`) and sovereign gold (`#FFD656`). Consistent warm golden afternoon lighting, cool atmospheric shadow bounce, matte limestone, satin dark slate, brushed metal brass, non-reflective cyan glass, zero text, zero labels, ultra-clean stylized game art style guide.
