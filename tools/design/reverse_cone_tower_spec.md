# Reverse-Cone Central Tower Architecture Specification

**Status:** Authoritative Design Spec (`gemini/tycoon-reverse-cone-spec`)  
**Scope:** Geometry, parabolic launcher arcs, 5-tier visual themes, structural support, Z-fighting tolerances, part budgets, and RL clone/player entrance invariants for the central inverted-taper tower.

---

## 1. Authoritative Dimensions & Progression

The central tower uses an **inverted tapered (reverse-cone)** silhouette where **T1** is the smallest base deck and each subsequent tier expands outward by a target geometric factor of **1.35×**:

$$R_i = \operatorname{round}\!\left(96 \times 1.35^{(i - 1)}\right) \quad \text{for } i \in \{1,2,3,4,5\}$$

### 1.1 Tier Geometry & Grid Reconciliation Table

| Tier | Theme | Deck `Y` (studs) | `ΔY` Floor Height | Slab Thick | Underside `Y` | Radius `R` (studs) | Exact `96×1.35^(i-1)` | Step Ratio `R_i/R_(i-1)` | Overhang `ΔR` | Deck Area `πR²` (sq studs) | Area Ratio vs T1 | `W×H` Grid | `CELL_STUDS=48` Square Half-Diag | Reconciliation Strategy |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | :--- |
| **T1** | Sunlit Clockwork Basin | 24 | 22 *(from Y=2)* | 14 | 10 | **96** | 96.00 | — | — | 28,952.92 | 1.00× | `6×6` | 203.65 | Logical-to-world pitch `~22.6` studs (compact basin cells inside `R=96`) |
| **T2** | Industrial Skyforge / Azure Aqueducts | 84 | 60 | 14 | 70 | **130** | 129.60 | 1.3542× | +34 | 53,092.92 | 1.83× | `7×7` | 237.59 | Logical-to-world pitch `~26.3` studs + recessed aqueduct corners |
| **T3** | Crimson Jade Pagoda Belfry | 152 | 68 | 16 | 136 | **175** | 174.96 | 1.3462× | +45 | 96,211.28 | 3.32× | `8×8` | 271.53 | Logical-to-world pitch `~30.9` studs + cantilevered eave balcony |
| **T4** | Aether Shipyard | 256 | 104 | 18 | 238 | **236** | 236.196 | 1.3486× | +61 | 174,974.14 | 6.04× | `9×9` | 305.47 | Radial overhang shipyard deck (`~37.1` stud pitch) |
| **T5** | Sun-Astrolabe Crown | 404 | 148 | 20 | 384 | **319** | 318.865 | 1.3517× | +83 | 319,691.61 | 11.04× | `9×9` | 305.47 | Full `CELL_STUDS=48` (`432×432`, corner `R=305.47 ≤ 319`) fits strictly inside deck |
| **Crown** | Astrolabe Crown Spire | **740** | 336 *(above T5)* | — | 432 *(bottom)* | **148** *(outer ring)* | — | — | — | — | — | — | — | Open concentric brass gimbal rings (center `Y=586`, outer `R=148`, inner `R=112`, tube radius `6` studs → bottom clearance `432` studs, `+28` above T5 deck `Y=404`, apex `740`) |

**Compressed Grid Perimeter Setback Note (`T1–T4`):** The `~pitch` values in the table above are rounded to `0.1` stud from the inscribed square bound `2 × R_tier / √(W² + H²)`. Implementations should apply **exact or floor-rounded pitch** plus a perimeter setback margin (e.g., `2–4` studs inside `R_tier`) so outer grid corners never clip the circular rim:
- **T1 (`R = 96`, `6×6`):** pitch `~22.6` studs → corner `R ≈ 95.9` (`95.88`, **`+0.12` studs** inside rim; exact `22.63`).
- **T2 (`R = 130`, `7×7`):** pitch `~26.3` studs → corner `R ≈ 130.2` (`130.18`, **`−0.18` studs** rounding overshoot; floor to `≤ 26.26` studs for flush fit).
- **T3 (`R = 175`, `8×8`):** pitch `~30.9` studs → corner `R ≈ 174.8` (`174.80`, **`+0.20` studs** inside rim; exact `30.94`).
- **T4 (`R = 236`, `9×9`):** pitch `~37.1` studs → corner `R ≈ 236.1` (`236.10`, **`−0.10` studs** rounding overshoot; floor to `≤ 37.08` studs for flush fit).
- **T5 (`R = 319`, `9×9`):** full `48.0`-stud pitch → corner `R = 305.47` (**`+13.53` studs** margin inside rim).

### 1.2 Progression Statistics
- **Monotone radii:** `96 < 130 < 175 < 236 < 319` studs (strictly increasing).
- **Mean step ratio:** `1.3501×` (bounds: `[1.35, 1.45]`).
- **Per-step ratio range:** `[1.3462×, 1.3542×]` (bounds: `[1.34, 1.46]`).
- **Harbor / water line:** `Y = 2` studs (`T1` deck sits `22` studs above water on reinforced masonry/truss piers terminating flush at `Y = 0` bedrock).
- **Cumulative overhang:** T5 extends `+223` studs beyond T1 (`319 - 96`).
- **Total tower height:** `740` studs from `Y=0` bedrock foundation to Astrolabe Crown apex (`336` studs above T5 deck).

---

## 2. Launcher & Cannon Arc Clearance Proof

### 2.1 Radial Corridor Geometry
- **Base Ring Radius:** `BASE_RING_RADIUS = 640` studs (4 player plots spaced symmetrically on the **cardinal axes** at `0°` East, `90°` North, `180°` West, and `270°` South).
- **Hub Deck Elevation:** `HUB_HEIGHT_Y = 148.0` studs.
- **Player Base Footprint:** `±100 × ±78` studs (200 × 156 total plot).
- **Base Inner Edge:** `640 - 100 = 540` studs from tower center.
- **Outer T5 Radius:** `R5 = 319` studs.
- **Clear Radial Corridor:** `540 - 319 = 221` studs (`≥ 200` studs minimum requirement — **+21 studs safety margin**).

### 2.2 Lane-aware Parabolic Arc and Swept Volume Contract

**Design target, not current game implementation.** In the current source, `WorldGenerator.server.luau:GetTierEntrancePos` returns `first.landing + (0,3.5,0)` and `landing = startPos + (0,3.5,0)`, so the actor target is **S surface +7 studs**, not the rim. `CrystalManager.server.luau` and `TycoonBuilder.server.luau` fire the player at that destination, and `CloneDirector.server.luau` uses the same global function. Today that function is not lane-aware. Both current actor controllers use the chord-height parabola below but choose a dynamic raycast-dependent boost; that heuristic does not certify these overhangs. Worldgen/launcher implementation must make the destination lane-aware, validate the origin/actor envelope and use the explicit shared tier boosts below for this cannon route only (not ordinary recovery arcs). Do not launch if the route/lane is invalid.

Use each base's local radial/tangential frame (rotate the entire frame by 0°, 90°, 180°, or 270°). Actual pad centers in `TycoonBuilder.server.luau` / `GameConfig.BASE_PADS` are `(r0,t0) = (616,0), (588,-62), (578,-28), (578,28), (588,62)` for T1–T5 respectively (the tangential sign may flip with handedness; rotate consistently). Start envelope and actor footprint are conservative implementation limits, not a claim that current avatar bounds or trigger positions are already validated. Move the root to a clear controlled launch position before starting the arc (or reject): `r0±6`, `t0±6`, absolute root `Y ∈ [156,160]` above the Y=148 base deck. Certify base access/launch props outside this swept path too. Use a root-centered axis-aligned box containing all actor collidable geometry: half-width 5 studs horizontally in both lane coordinates and half-height 7 studs vertically. If a larger actor cannot be accommodated, reject before launch. The apron surface is level with deck Y, with no raised trim or collidable details.

```
ROUTE_CONTRACT: S_RADIUS_INSET=14; ROOT_TARGET_Y_OFFSET=7; ORIGIN_RADIAL_HALF=6; ORIGIN_TANGENTIAL_HALF=6; ORIGIN_Y_MIN=156; ORIGIN_Y_MAX=160; DEPARTURE_R=530; ACTOR_HORIZONTAL_HALF=5; ACTOR_VERTICAL_HALF=7; FLIGHT_CLEARANCE_MIN=8; APRON_HEADROOM_MIN=24; EXCLUSION_RADIUS_MIN=54; EXCLUSION_HALF_ANGLE=22; SUPPORT_CENTER_MIN=30; SUPPORT_CENTER_MAX=60; SUPPORT_HORIZONTAL_HALF=4
```

For an admissible start `(r0,t0,y0)`, the **exact endpoint** is `(R_i−14,0,Y_i+7)` in its own lane, never an outer-rim stop. The shared boost is `h_i = [16,28,70,85,145]` studs. A single low T1 descent from the pad would clip its own base deck before leaving R=540, while increasing the boost breaches T2 underside clearance. Therefore use a **two-segment shared launch route**: (1) a level, controlled departure to `(530,0,y0)` outside the base (actor outer extent R=535 < 540), along the linear chord from the actual pad root, then (2) the inward parabola below from R=530 to the S root. For the level departure, keep the actor bottom ≥149 (above the Y=148 base deck and launch pad top; enforce no raised collidable obstacles in the departure swept volume). It is an airborne waypoint, not an extra platform. Keep the same launch session across both legs; do not release movement or trigger landing/room rewards at the waypoint.

$$r(u)=(1-u)530+u(R_i-14),\quad t(u)=0,\quad y(u)=(1-u)y_0+u(Y_i+7)+4h_i u(1-u),\quad u\in[0,1]$$

The departure duration is its 3D distance /250 clamped to [0.25,0.6] seconds, and the second leg uses the existing /250 clamp to [1.0,2.9] seconds. Total duration is their sum; the source controller must perform both legs atomically. T1 intentionally descends from the higher hub; the former 30-stud extra-apex criterion on every path conflicted with safe T2 underside clearance. Require T2 ≥4, T3–T4 ≥30, T5 ≥35 extra apex studs over the higher endpoint for all allowed origins; T1 requires monotone descent. These boosts replace both actor heuristics for this design's cannon launches only, preserving the common interpolation and duration.

**Swept slab proof:** for each higher tier, conservatively begin overlap at lane radial projection `r ≤ R_j+5`, ignoring tangential displacement (which can only increase actual distance). Maximize the concave y parabola over that entire remaining interval via endpoints and the clamped analytical vertex, not just its rim value. Subtract actor upper extent 7 and the 0.06-stud collar projection from slab underside; require **≥ 8 studs** remaining clearance. The second leg starts at the fixed departure radial waypoint. The highest origin bounds y throughout; the two allowed origin elevation extremes enclose every admissible second leg. The level departure is above the base floor and no tower slab can overlap it. Its swept lateral/radial envelope is bounded by its endpoint corners. On the target deck, the minimum root height during possible slab overlap must remain ≥ deck +7; contact at endpoint is intentional. The swept actor stays radially outside all lower slabs. The landing headroom prism (nominal apron clipped to the circular rim) is 28×28 with **≥ 24 studs** clear above deck.

**Sector proof:** every tower support, cable, corbel, guardrail, thematic prop and moving part's complete volume (including animation and thickness), outside radius 54, must stay outside all four cardinal **±22°** exclusion sectors at every height. Slabs and their ≤0.06 face offsets are the only sector exception below the crown, tested vertically above; no slab trim is raised in the apron. The crown ring envelope is a separate exception only within radius 154 and Y≥432, tested for disjointness from every swept path and landing prism. S/E/return markers inside these sectors must be flush or non-colliding; any optional physical gate frame must remain outside the complete protected prism and sweep, not block entry. All core geometry below the crown is inside radius 36, and the crown rings are within radius 154 and at Y≥432. The verifier proves all actor swept boxes and apron prisms inside the exclusion sectors, checks lower slabs/core/crown disjointness, and computes bracing placements against the sector. The geometry guarantee is conditional on this full-volume exclusion rule; downstream worldgen must check every actual collidable generated support and prop volume and native client sweeps before claiming implementation is safe. No game runtime or 3D collision test is claimed by the diagrams.

### 2.3 Verified Trajectory Table (nominal origin Y=158; clearance over all allowed origins)

| Launcher / Route | S Root Target `(R, Y)` | Boost `h` (studs) | Total distance (studs) | Total duration (s) | Nominal Apex `Y` | Nominal Apex Extra | Critical Higher Slab | Worst Root Y during overlap | Underside incl collar | Swept Clearance after actor | Status |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- | ---: | ---: | ---: | :---: |
| `CloneJumpPad → T1` | `(82, 31)` | 16 | 551.7 | 2.21 | 158.0 | +0.0 | T2 (`R=130`) | 52.9 | 69.94 | **+10.0** | PASS |
| `Launcher_T2 → T2` | `(116, 91)` | 28 | 504.3 | 2.02 | 162.5 | +4.5 | T3 (`R=175`) | 116.3 | 135.94 | **+12.6** | PASS |
| `Launcher_T3 → T3` | `(161, 159)` | 70 | 424.6 | 1.73 | 228.5 | +69.5 | T4 (`R=236`) | 206.8 | 237.94 | **+24.2** | PASS |
| `Launcher_T4 → T4` | `(222, 263)` | 85 | 381.0 | 1.55 | 303.6 | +40.6 | T5 (`R=319`) | 304.2 | 383.94 | **+72.7** | PASS |
| `Launcher_T5 → T5` | `(305, 411)` | 145 | 423.5 | 1.69 | 457.1 | +46.1 | None (top tier) | — | — | **Unobstructed** | PASS |
 
The nominal projections shown in the side profile terminate at S root, not the deck rim. The conservative four-lane swept clearance is at least 8 studs; the separate landing prism headroom is at least 24 studs. The exact origin/actor limits and same route parameters are mandatory for worldgen, player and clone launchers.

---

## 3. Five Distinct Floor Themes

Every tier maintains a cohesive **clockwork-celestial maritime citadel** silhouette anchored by the central bronze-and-steel truss core, while giving each deck an unmistakable color identity, material signature, and skyline landmark.

| Tier | Theme Name | Primary Hex | Accent Hex | Secondary / Trim | Silhouette & Architecture | Lighting Mood | Signature Props |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- | :--- |
| **T1** | **Sunlit Clockwork Basin** | `#D8C39E` *(Warm Limestone)* | `#C98A2E` *(Aged Brass)* | `#4E9EB3` *(Basin Water)* | Octagonal stepped masonry plinth, arched sluice colonnades, sunken tidal reflection pools | Warm golden-hour sunlight (`5200K`), crisp water caustics | Exposed brass gear trains, stone fountains, clockwork bollards |
| **T2** | **Industrial Skyforge / Azure Aqueducts** | `#4A5A6A` *(Riveted Slate-Steel)* | `#1F8AC0` *(Azure Aqueduct)* | `#B86B43` *(Copper Conduit)* | Ribbed iron gantry trusses, cantilevered elevated water flumes, riveted blast shields | Cool high-altitude daylight with glowing amber forge grates | Overhead copper pipes, flowing azure aqueduct troughs, forge chimneys |
| **T3** | **Crimson Jade Pagoda Belfry** | `#A83232` *(Vermilion Lacquer)* | `#2D8A68` *(Jade Roof Tile)* | `#6E5A3D` *(Weathered Bronze)* | Swept upturned pagoda eaves, timber bracket clusters, suspended perimeter bell arches | Rich late-afternoon slant with warm red lantern bounce | Hanging bronze temple bells, stone lanterns, carved jade railings |
| **T4** | **Aether Shipyard** | `#B86B22` *(Burnt Amber Timber)* | `#2CE6D2` *(Glowing Cyan-Coral)* | `#5C4332` *(Weathered Oak)* | Sweeping airship drydock ribs, timber mooring piers, jutting bow-sprit cranes | Crisp twilight blue ambient + vibrant cyan-coral beacon pools | Suspended keel frames, glowing grapple pylons, wind-vane masts |
| **T5** | **Sun-Astrolabe Crown** | `#F0ECE1` *(Alabaster Marble)* | `#E8B931` *(Gilded Gold Brass)* | `#3B5B92` *(Celestial Glass)* | Minimalist radial marble amphitheater crowned by rotating concentric brass gimbal rings | Bright zenithal sunbeams + starlight prism rim glow | Giant astrolabe rings (`Y=404..740`), inlaid zodiac floor dial, sky lenses |

### Theme Separation Verification
All 5 primary and accent hex colors are pairwise distinct in RGB space with minimum Euclidean RGB distance verified `≥ 45.0` (exact measured **primary min distance = `61.3`** between T3 `#A83232` and T4 `#B86B22`; exact measured **accent min distance = `56.4`** between T1 `#C98A2E` and T5 `#E8B931`; runner-up distances `82.1` primary T1–T5 and `89.1` accent T2–T3). All 5 secondary/trim hex colors are verified unique with **min secondary/trim RGB dist = `31.2`** (`31.21` between T3 `#6E5A3D` Weathered Bronze and T4 `#5C4332` Weathered Oak; runner-up `76.2` between T2–T3); the `45.0` minimum separation threshold applies strictly to **primary and accent** colors, while secondary/trim colors are verified distinct.

---

## 4. Structural Support & Anti-Z-Fight Specification

To prevent the inverted cone from appearing physically unsupported, every overhanging tier (`T2–T5`) is visibly anchored to the central load path.

### 4.1 Central Load Path & Overhang Bracing
- **Central Truss Core:** Octagonal lattice steel-and-bronze shaft extending continuously from `Y = 0` bedrock foundation (masonry water piers: **`8×8` studs** cross-section, terminating flush at `Y = 0`, below the `Y = 2` water line) to `Y = 404` (`T5` deck) and continuing as an open inner spire mast (**`R = 9` studs** for `Y = 404..740`) to the Astrolabe Crown apex at `Y = 740`. Core radius tapers mildly from `36` studs at `Y=0` to `28` studs at `Y=404`.
- **Astrolabe Crown Rings:** Concentric brass gimbal rings centered at **`Y = 586`**, outer ring **`R = 148` studs**, inner ring **`R = 112` studs**, tube radius **`6` studs** — giving bottom clearance `586 − 148 − 6 = 432` studs (`+28` studs above `T5` deck `Y = 404`) and apex `Y = 740` (`586 + 148 + 6`).
- **Anti-Z-Fight Face Separation:** Minimum **`0.06` studs** offset between all coplanar/overlapping trim panels, decals, deck inlays, aqueduct walls, and gusset plates.

### 4.2 Per-Tier Structural Support & Part Budget

| Tier | Cantilevered Struts | Stepped Corbels | Tension Cable Pairs | Truss Core Bays | Structural Parts | Theme / Prop Parts | **Total Part Budget** | Cap Status |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **Foundation / Core (`Y=0..24`)** | 0 | 8 *(water piers)* | 0 | 4 | 64 | 26 | **90** | OK |
| **T1** *(no overhang)* | 0 | 8 | 0 | 6 | 78 | 122 | **200** | OK |
| **T2** *(ΔR=+34)* | 8 | 16 | 8 | 6 | 128 | 152 | **280** | OK |
| **T3** *(ΔR=+45)* | 12 | 24 | 12 | 8 | 176 | 184 | **360** | OK |
| **T4** *(ΔR=+61)* | 16 | 32 | 16 | 10 | 232 | 228 | **460** | OK |
| **T5 + Crown** *(ΔR=+83)* | 20 | 40 | 20 | 12 | 290 | 260 | **550** | OK |
| **TOTAL TOWER** | **56** | **128** | **56 pairs (112 total)** | **46** | **968** | **972** | **1,940** | **≤ 2,200 cap** |

- **Strut Angles:** Angled cantilevered steel box struts connect each tier's outer rim soffit (`0.88 × R_i, Y_i − slab_thick_i`) back to the lower tier's inner collar (`0.65 × R_{i-1}, Y_{i-1}`) within **`35°–52°`** (computed: `T2=41.5°`, `T3=36.8°`, `T4=42.5°`, `T5=45.2°`).
- **Tension Cables:** Dual-anchored diagonal stay cables run from the upper central core / mast ring to the outer perimeter lugs of `T2–T5` (`8, 12, 16, 20` radial pairs — **56 cable pairs / 112 total**). Exact anchor elevations match `generate_diagrams.py` and `verify_reverse_cone_tower.py` (`cable_anchors = [(2, 136.0), (3, 238.0), (4, 384.0), (5, 515.0)]` — T3–T5 slab undersides at `Y = 136, 238, 384` plus the spire-mast ring at `Y = 515`), using `core_r(y) = 36 − 8·min(max(y, 0), 404)/404` for T2–T4 and `x_a = 9.0` for T5:
  - **T2:** anchor `(33.31, 136.0)` [T3 underside] → rim `(130, 84)` → `ΔR = 96.69`, `ΔY = 52.0`, angle **`28.3°`** (`28.27°`)
  - **T3:** anchor `(31.29, 238.0)` [T4 underside] → rim `(175, 152)` → `ΔR = 143.71`, `ΔY = 86.0`, angle **`30.9°`** (`30.90°`)
  - **T4:** anchor `(28.40, 384.0)` [T5 underside] → rim `(236, 256)` → `ΔR = 207.60`, `ΔY = 128.0`, angle **`31.7°`** (`31.66°`)
  - **T5:** anchor `(9.00, 515.0)` [spire-mast ring] → rim `(319, 404)` → `ΔR = 310.00`, `ΔY = 111.0`, angle **`19.7°`** (`19.70°`)
- **Off-lane placement:** No cardinal bracing. Distribute each existing strut/cable-pair count equally across four intercardinal quadrants, with center azimuths evenly spaced from **30° to 60°** relative to each quadrant's first cardinal axis (single member uses 45°). Corbel tiers use the same angular band and may stack in distinct elevations/radii. Outside exclusion radius 54, each structural member centerline has at most 4 studs horizontal half-width (Euclidean enclosing radius, including attachments); its complete bounds must remain outside reserved **±22°** sectors. Larger corbels or props must be segmented or shifted so their full occupied volume meets the same exclusion rule, not simply their center. The side diagram is an **off-lane support projection**, not a cardinal cut; no apparent projected line may be built in the lane. Part counts unchanged.

### 4.3 Explicit Vertical Face-Stack Offsets (Anti-Z-Fight)

For every tier deck at elevation `Y_i` with slab thickness `t_i`, adjacent horizontal trim/gusset planes are offset by exactly **`0.06` studs** to eliminate coplanar Z-fighting:

| Tier | Inlay / Trim Top (`Y_i + 0.06`) | Structural Slab Top (`Y_i`) | Structural Slab Bot (`Y_i − t_i`) | Gusset / Collar Bot (`Y_i − t_i − 0.06`) | Top Gap (studs) | Bottom Gap (studs) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **T1** | 24.06 | 24.00 | 10.00 | 9.94 | 0.06 | 0.06 |
| **T2** | 84.06 | 84.00 | 70.00 | 69.94 | 0.06 | 0.06 |
| **T3** | 152.06 | 152.00 | 136.00 | 135.94 | 0.06 | 0.06 |
| **T4** | 256.06 | 256.00 | 238.00 | 237.94 | 0.06 | 0.06 |
| **T5** | 404.06 | 404.00 | 384.00 | 383.94 | 0.06 | 0.06 |

---

## 5. RL Clone & Player Entrance Invariants

| Invariant | Specification |
| :--- | :--- |
| **Start Node `S`** | Positioned on each tier's outer landing deck collar facing inward toward the core center (4-fold radial symmetry matching base plot lanes; landing apron nominal half-width `14` studs, outer corners chamfered). |
| **Exit Node `E`** | Positioned on the opposite inner-to-core ascent gate or high-value vault chamber inside the deck perimeter, ensuring non-trivial path length across the `W×H` grid. |
| **Strict Upgrade Gates (`K0..K4 = 0%`)** | All tier progression gates require explicit tier unlocks: no unintended bypass jump or cross-tier clipping allowed between `T1–T5`. |
| **`policyGoal` & `returnPadPos`** | `policyGoal` points directly to the active tier's `E` node center (`Y = Y_tier + 3`); `returnPadPos` marker sits on the safe landing deck apron (`R = R_tier - 16`, `Y = Y_tier + 1`) clear of moving props and rails. |
| **Landing Deck Clearance** | Every `CloneJumpPad → T1` and `Launcher_T2..T5` arrival apron provides a `28 × 28` stud unobstructed landing zone with `≥ 24` studs vertical headroom, no raised inlays, and all non-entry guardrails outside cardinal ±22° sectors. |
| **Fall-Off Recovery** | Players or RL clones knocked off an overhanging rim drop into the harbor plane (`Y = 2`) and are immediately redirected/respawned at their tier's `returnPadPos` horizontal coordinates with actor root Y=deck+7 (the stored Y+1 is a marker, not actor center), without soft-locking beneath struts. |

### 5.1 Per-Tier `S`, `returnPadPos`, `E`, and `policyGoal` Coordinates

Canonical coordinates below are defined relative to each cardinal launch lane `θ_lane ∈ {0° East, 90° North, 180° West, 270° South}` (shown on the canonical `θ_lane = 0°` East `+X, Z=0` axis). Each `28 × 28` stud unobstructed landing apron spans `[R_tier − 28, R_tier]` radially (outer edge flush with the tier rim). `E` and `policyGoal` are defined **relative to each lane** at **`θ_lane + 180°`** (opposite that lane's entry `S` at `θ_lane`, rather than a fixed world-space `180°` West), so all 4 cardinal base lanes have identical `S ↔ E` path distance `R_S + R_E` (while `E` sits strictly inside `R_tier` and outside `core_r(Y)`). **Coordinate handedness:** `Plan: +X=East, +Z=North; Roblox XZ flips screen-up to -Z`, so implementers must invert the screen-up `Z` sign when placing `S`/`E` pads in Roblox Studio to avoid swapping North and South.

| Tier | Deck `R` | Deck `Y` | `S` Start `(R, Y, θ)` | `28×28` Apron Span `R` | `returnPadPos` `(R, Y, θ)` | `E` Exit `(R, Y, θ)` | `policyGoal` `(R, Y, θ)` | `S ↔ E` Path Dist |
| :--- | ---: | ---: | :---: | :---: | :---: | :---: | :---: | ---: |
| **T1** | 96 | 24 | `(82, 24, θ_lane)` | `68..96` | `(80, 25, θ_lane)` | `(62, 24, θ_lane+180°)` | `(62, 27, θ_lane+180°)` | 144 studs |
| **T2** | 130 | 84 | `(116, 84, θ_lane)` | `102..130` | `(114, 85, θ_lane)` | `(72, 84, θ_lane+180°)` | `(72, 87, θ_lane+180°)` | 188 studs |
| **T3** | 175 | 152 | `(161, 152, θ_lane)` | `147..175` | `(159, 153, θ_lane)` | `(88, 152, θ_lane+180°)` | `(88, 155, θ_lane+180°)` | 249 studs |
| **T4** | 236 | 256 | `(222, 256, θ_lane)` | `208..236` | `(220, 257, θ_lane)` | `(108, 256, θ_lane+180°)` | `(108, 259, θ_lane+180°)` | 330 studs |
| **T5** | 319 | 404 | `(305, 404, θ_lane)` | `291..319` | `(303, 405, θ_lane)` | `(132, 404, θ_lane+180°)` | `(132, 407, θ_lane+180°)` | 437 studs |

**Circular Rim Corner Chamfer Note:** A rectangular `28 × 28` landing apron centered at `R_tier − 14` with tangential half-width `±14` exceeds the circular deck perimeter at its outer corners (`sqrt(R_tier² + 14²)`):
- **T1 (`R = 96`):** `sqrt(96² + 14²) = 97.02` studs (**`+1.02` studs** overhang)
- **T2 (`R = 130`):** `sqrt(130² + 14²) = 130.75` studs (**`+0.75` studs** overhang)
- **T3 (`R = 175`):** `sqrt(175² + 14²) = 175.56` studs (**`+0.56` studs** overhang)
- **T4 (`R = 236`):** `sqrt(236² + 14²) = 236.41` studs (**`+0.41` studs** overhang)
- **T5 (`R = 319`):** `sqrt(319² + 14²) = 319.31` studs (**`+0.31` studs** overhang)

Implementations must apply **chamfered outer apron corners matching `R_tier` curvature** (the equivalent corner radial inset is `R_tier − sqrt(R_tier² − 14²)`: `1.03` studs on T1 down to `0.31` studs on T5). Keep S fixed at R_tier−14, and clip only the protruding corners. The actor footprint at S remains entirely inside the deck; clearance is checked conservatively using the unclipped prism.

**`returnPadPos` Intentional Apron Overlap:** `returnPadPos` (`R_tier − 16`, `Y_tier + 1`) **intentionally overlaps** the `[R_tier − 28, R_tier]` landing apron, sitting **`2` studs** inboard of the `S` start node center (`R_tier − 14`). Use actor root Y=deck+7 and keep the marker non-colliding. This keeps fall-off respawns directly inside the unobstructed `28 × 28` safe landing zone while remaining slightly behind `S` along the inward lane toward the core (in the top-down diagram it is plotted offset vertically only for visual legibility).
