# Carved Floating Spiral Mountain Hub — Stage 1 Concept Art Guide (Round 4)

Three distinct, ground-up procedural 3D massing directions for the central floating hub of a vertical tycoon/builder game. Each concept runs from its own portable Blender 3.4 & 5.x script, composites transparent Cycles geometry over a smooth float64 dithered atmospheric gradient, and tracks four transformative growth stages (`EARLY -> MID -> LATE -> ASCENDED`) from a **locked evolution camera** so vertical growth reads unmistakably across every quadrant.

---

## Visual & Gameplay Direction Comparison

| Dimension | Option A — Sunlit Sky-Terrace Amphitheater | Option B — Shattered Split-Spire Astral Citadel | Option C — Brutalist Volcanic Ziggurat Caldera |
|---|---|---|---|
| **Core Fantasy** | Bright classical marble-and-terracotta sky sanctuary | High-contrast astral observatory torn open by a crystal rift | Heavy industrial-volcanic forge mountain powered by molten amber |
| **Silhouette Read** | Broad conical limestone peak crowned by radiating curved solar-sail fins | Tall twin-needle obsidian spires framing a 3D beveled crystalline halo | Stepped hexagonal basalt ziggurat topped by a 4-arm iron gantry & forge beacon |
| **Traversal Flow** | **CCW spiral viaduct** — continuous, readable climb from south dock to summit | **Double-helix crossover sky-ramp** — alternating arcs weaving across both peaks | **CW armored rampway** — heavy riveted procession wrapping around the caldera |
| **Sky Portal Placement & Design** | **Far-East (+X)** classical triumphal arch with stepped pediment & sapphire-cyan-gold vortex rings | **West (-X)** levitating hexagonal monolith gate with midnight-indigo & dual cyan vortex rings | **Upper-West / NW (-X, +Y)** octagonal iron-copper stargate with crimson-obsidian & amber vortex rings |
| **Player Sightlines** | Strong daylight figure-ground contrast; clear path reading from landing apron to dome | Vertical chasm beacon acts as a magnetic compass between the two peaks | Cool sky-blue underside rim lighting separates basalt spurs, stairs & forge slits cleanly |
| **Landmark Memory** | Golden armillary sphere, curved solar sails & tethered west garden islet | Split-peak beveled crystalline halo + floating arc segments framed by twin needles | Fiery orange-amber crucible, grated brass exhaust stacks & NW stargate |
| **Palette & Mood** | Warm travertine, terracotta, brass, cypress green, sky-blue daylight | Obsidian slate, teal crystal, astral gold, deep indigo twilight | Volcanic basalt, hammered copper, forged iron, orange-amber dusk against steel-blue sky |

---

## 15 Modular Zone Mapping

| # | Zone | Option A (Sky-Terrace) | Option B (Split-Spire) | Option C (Volcanic Ziggurat) |
|---:|---|---|---|---|
| 1 | Underside Root Mass | Tapered travertine island + stalactite roots | Split dual obsidian roots flanking fissure | Hexagonal basalt underside + volcanic spurs |
| 2 | Starter Landing Apron | South stone courtyard & dock trim | West/East starter obsidian ledges | South forged-iron landing dock |
| 3 | Entry Stairway | Recessed south stepped stone stairs | Crossover starter gold bridge | Armored south stepped bastion stairs |
| 4 | Lower Perimeter Tier | Broad amphitheater ring + cypress/olive groves | Split-base crystal anchor ledges | Hex bastion ring enclosing shallow crucible |
| 5 | Primary Traversal Ramp | CCW terracotta viaduct (finished `MID` terrace cap) | Double-helix crossover sky-ramp with trusses | CW armored stone-and-copper spiral ramp |
| 6 | Mid Cliff Core | Carved limestone amphitheater steps | Twin rising faceted obsidian towers | Two-tier stepped hexagonal basalt ziggurat |
| 7 | Central Landmark Spine | Warm lantern windows & mist-tapered waterfall | Carved luminous chasm with vertical crystal ribs | Molten orange-amber crucible core column |
| 8 | Secondary Crossing / Balcony | West sky-barge dock + arched tether bridge | Projecting crystal observation balconies & energy bridges | Recessed forge slits & corner bastion buttresses |
| 9 | Flank Satellite / Utility | Far-west floating garden islet with cypress | East crystal condenser spire array | East-flank twin brass stacks with rim grates & vent rings |
| 10 | Upper Summit Plaza | Marble summit terrace with brass rim | Asymmetric upper twin spires + buttress ribs | Upper caldera bastion rim |
| 11 | Sky Portal Gate | Far-East pedimented triumphal arch (`+X`) | West hexagonal monolith gate (`-X`) | Upper-West/NW octagonal stargate ring (`-X, +Y`) |
| 12 | Portal Receiver Nodes | 4 outer brass receiver sockets | 4 glowing crystal receiver sockets | 4 heavy copper/iron anchor clamp struts |
| 13 | Ascended Monument Base | Stepped circular marble plinth & 8-column colonnade | Twin crystal spire bases | Tiered hexagonal hammered-copper crown ring |
| 14 | Ascended Hero Feature | Golden armillary sphere dome + sun core | 3D beveled crystalline halo + floating arc segments & diamond | 4 angled iron gantry arms lifting orange-amber forge beacon |
| 15 | Ascended Energy Accent | 6 curved solar-sail fins + glowing viaduct rails | Diagonal crystal crown ribs + energized helix rails | Energized amber-copper ramp rails + glowing caldera lights |

---

## Evolution Progression (`EARLY -> MID -> LATE -> ASCENDED`)

All three concepts implement true vertical and silhouette growth captured from a **locked camera** computed against the `ASCENDED` mesh vertices.

| Option | Stage | Mountain Summit Height (excl. portal) | Full Scene BBox Height (incl. portal) | Full Height % | Triangles |
|---|---|---:|---:|---:|---:|
| **A** | `EARLY` / `MID` / `LATE` / `ASCENDED` | `9.49 / 12.70 / 15.03 / 20.34` | `9.49 / 12.70 / 17.69 / 20.34` | `46.7% / 62.4% / 87.0% / 100%` | `2,148 / 4,908 / 9,520 / 17,960` |
| **B** | `EARLY` / `MID` / `LATE` / `ASCENDED` | `9.30 / 12.90 / 16.20 / 21.60` | `9.30 / 12.90 / 17.61 / 21.60` | `43.1% / 59.7% / 81.5% / 100%` | `504 / 2,220 / 5,092 / 8,060` |
| **C** | `EARLY` / `MID` / `LATE` / `ASCENDED` | `8.07 / 11.40 / 13.34 / 19.73` | `8.07 / 11.40 / 19.09 / 19.73` | `40.9% / 57.8% / 96.8% / 100%` | `936 / 2,332 / 6,364 / 7,508` |

- **`EARLY` (`40.9–46.7%` full height):** Compact floating island root, starter landing apron, stub of the signature traversal ramp, and a modest summit marker.
- **`MID` (`57.8–62.4%` full height):** Core mountain rises steeply; amphitheater steps + finished `MID` landing terrace cap (A), twin chasm towers + vertical crystal ribs (B), or stepped hexagonal ziggurat tiers + molten column (C).
- **`LATE` (`81.5–96.8%` full height):** Upper peak/caldera, flank utility/satellite structures, and the bespoke floating `sky_portal` locked into its option-specific quadrant.
- **`ASCENDED` (`100%` height):** Bespoke crowning monument unique to each option plus energized rampway rails. On **Option C**, the crowning 4-arm iron gantry & forge beacon rises **`+6.39` units (`+47.9%`)** above the `LATE` caldera rim (its full scene bbox only shifts `19.09 -> 19.73` because the elevated NW stargate already sets the `LATE` upper bound).

---

## Honest Stage 1 Scope

These assets are **procedural Blender massing concepts** built with `bmesh`, Principled BSDF materials, and transparent-film Cycles compositing over float64 dithered gradients. They validate **silhouette readability, traversal directionality, stage growth pacing, portal separation, and palette contrast** at thumbnail/concept resolution (`640×360`). Stage 2/3 production would replace massing blocks with sculpted rock trims, PBR normal/roughness maps, modular kitbash meshes, animated VFX (waterfalls, steam plumes, vortex shaders), and hero foliage cards.

---

## Stage 2 Recommendation

**Recommended Primary Direction: Option A (Sunlit Sky-Terrace Amphitheater Mountain)** for the default player-facing hub, because its daylight cerulean contrast, pedimented triumphal portal, and continuous CCW terracotta spiral give the fastest onboarding read and strongest warm-vs-cool separation for a long-session tycoon game. **Option B (Split-Spire Astral Citadel)** is the strongest nocturnal/sci-fantasy alternative, and **Option C (Brutalist Volcanic Ziggurat)** fits a heavy industrial/foundry tone.

---
*QA & Technical Footnote (Round 4 — PASSED via `/tmp/qa_probes/qa_spiral_hub_r4.py`):*
- *Render:* Blender `3.4.1` Cycles CPU (`film_transparent=True`, Filmic Medium High Contrast, 64 hero / 40 evo samples), progressive RGB JPEG `640×360` (`Q<=96`, `<=35,000 B`).
- *Assets:* `option_a_hero` `33,608 B` (`lum 131.07`, `vfill 0.7222`), `option_a_evo` `32,739 B` (`lum 129.15`); `option_b_hero` `32,814 B` (`lum 74.39`, `vfill 0.7333`), `option_b_evo` `32,833 B` (`lum 73.15`); `option_c_hero` `31,327 B` (`lum 95.99`, `vfill 0.7333`), `option_c_evo` `32,910 B` (`lum 95.88`).
- *Clipping & Separation:* Max `white_clip% = 0.0004%` (req `<0.15%`); `sky_portal` pairwise distances `A–B = 26.31`, `A–C = 23.45`, `B–C = 13.92` (req `>12.0`); hero pairwise MAE `A–B = 63.80`, `A–C = 43.80`, `B–C = 34.47`.
- *Locked Evo Cameras:* `A loc=[20.5387, -45.7166, 23.832] f=42.0`, `B loc=[-18.1375, -47.7458, 21.2832] f=40.0`, `C loc=[-20.0478, -43.038, 24.3148] f=40.0` (identical across all 4 stages).
