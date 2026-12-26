# Apex Clone Tycoon — Holistic Core Loop, Fun & Simplification Blueprint

> **Status:** Round 2 Design Blueprint (Read-Only Specification — Zero Code / Physics / `.rbxl` Edits)  
> **Repo:** `MathgeniusTB2/roblox-clone-tycoon`  
> **North Star:** *One tight engine where kinetic movement skill, live RL clones you can watch and race, greedy unbanked heat, a skyline-transforming citadel, and shared 10-minute sky-shifts reinforce each other every second.*

---

## 1. Executive Thesis & Core Loop Diagram (One Tight Engine)

Apex Clone Tycoon already owns a rare structural advantage: **players and AI clones run the exact same 50 Hz physics kernel (`MotionController.stepTick`, 1:1 port of `grapple-colony/src/colony_physics.hpp`)**. That means clones are not fake progress bars or decorative NPCs—they are *living kinematic mirrors* running baked `.col1` RL policies (`jumper`, `dasher`, `leaper`, `grappler`, `apex`) through the same strict upgrade-gated 5-tier maze the player climbs.

Right now, however, the game *presents* its strongest mechanics as loosely taped parallel systems: room-clear banking, event-driven pickup bursts (`SurgeShard` / `VaultDrop`), duplicate clone role controls (`SpecConsole` + HUD `specBtn`), 9 rolling quest types, and a pad-by-pad horizontal base with small local toggles. **Fun dies when players have to scan four stacked top-center pills and split `kitLbl`/`flowLbl` readouts to understand why a jump mattered.**

**The Design Thesis:** Collapse the experience into **one tight reinforcing engine**:
1. **Skill creates Heat:** Clearing distinct maze rooms via `ClearPad_` builds combo, flow, and *unbanked tower heat* (up to `5.0x`).
2. **Clones amplify Heat & teach routes:** Clones physically race the same 50 Hz rules from `Launcher_T{n}`, paying `0.25x` Cash / `0.20x` Gems and feeding `echoLink` heat while you are off-hub—while silently demonstrating the exact dash/leap/grapple lines needed to survive.
3. **Banking transforms your Citadel:** Returning to the Hub or pressing `B` (`RecallToBase`) banks heat safely, triggers pad purchases, and visibly *evolves the architectural silhouette, lighting, and sky presence of your base* across **4 distinct stages (Early → Mid → Late → Ascended)**—not just flipping tiny emissive strips.
4. **Shared Sky Events spike the risk:** Every `135s` Storm, `150s` `Core Surge`, `beacon_t3`/`beacon_t5` Sky Beacon, and `600s` atomic World Shift creates a reason to stay out *one more room* before banking.
5. **Ascension crowns the Citadel (never wipes your pride):** Prestige resets pads back to bare slate *only* in economy/mechanical power—while leaving behind a permanent, escalating **Astral Obelisk & Constellation sky-architecture** proportional to `astralShards` / `ascensionCount`.

### Integrated Core Loop (Micro / Meso / Macro)

```text
+------------------------------------------------------------------------------+
| MACRO LOOP (Multi-Hour: 30m - 4h+)                                           |
|  Master T3-T5 & Equip Relics (3-4 slots)                                     |
|        |                                                                     |
|        v                                                                     |
|  Hit $100K Lifetime Cash -> ASCEND -> floor(sqrt(life / 100K)) Astral Shards |
|        |                                (+50% global mult/shard + Perks)     |
|        v                                                                     |
|  CITADEL EVOLVES PERMANENTLY (Astral Obelisk, Constellation Arcs, Gilded Rim)|
|  -> Faster climb -> Deeper T4/T5 heat runs -> Higher Shard yield             |
+------------------------------------------------------------------------------+
                                     ^
                                     | banks into lifetimeCash & Gems
+------------------------------------------------------------------------------+
| MESO LOOP (2 - 10 Minutes)                                                   |
|  Unlock next Upgrade Gate (Armory / Clone Foundry / Sky Cannon)              |
|        |                                                                     |
|        v                                                                     |
|  Base crosses Transformation Stage (Early -> Mid -> Late -> Ascended)        |
|        |                                                                     |
|        v                                                                     |
|  World Shift (600s) / Storm (135s) / Core Surge (150s) / Sky Beacons (T3/T5) |
|        |---> Shift Bounty + Relic roll (playerDisc >= 4 or total >= 8)       |
|        +---> Atomic maze swap resets First-Clear (2.2x) across fresh layout  |
+------------------------------------------------------------------------------+
                                     ^
                                     | compounds every 10-30s
+------------------------------------------------------------------------------+
| MICRO LOOP (10 - 30 Seconds)                                                 |
|  Launch (LAUNCH PAD -> T1 or Launcher_T2..T5) -> S of Tier Maze              |
|        |                                                                     |
|        v                                                                     |
|  Clear distinct Room via ClearPad_ (50 Hz jump/dash/leap/grapple skill)      |
|    - +Combo (+0.125 -> +0.75, 22s)   - +Heat (+0.25 T1 .. +1.25 T5, cap 4.0) |
|    - Live RL Clones trigger echoLink (+0.05 heat x4 procs while off-hub)     |
|        |                                                                     |
|        +---> GREED: Push deeper / chain AscentRing_T{1..4} / hit Surge       |
|        |       (Risk: Abyss death = -50% unbanked streak + flowStacks = 0)   |
|        +---> BANK: Return to Hub or Recall (B) on safe ground (> killY+18)   |
|                -> Cash + Gems -> NextAffBeacon pulls you to next base pad    |
+------------------------------------------------------------------------------+
```

---

## 2. Current Codebase Audit (Strengths, Friction & Hidden Gems)

| Area / File | What Already Sings (Keep & Amplify) | Concrete Friction / Emotional Dead Spot |
|---|---|---|
| **Physics & Movement**<br>`MotionController.luau`, `PlayerAbilities.client.luau`, `CloneDirector.server.luau` | Exact 1:1 `colony_physics.hpp` port at `FIXED_DT=0.02`. Tight `COYOTE_TIME=0.40`, crisp `DASH_SPEED=41.67`, `LEAP_VEL=40.0`, spring grapple (`22.0` → `32.0` with `tetherBoost` + `dashCancel` + `grappleResetLeap`). Zero-latency client prediction matches clone `maxVelErr=0.000000 m/s`. | **`PlatformStand=true` pauses default Roblox `Animate` walk/idle animations** (`HANDOFF.md`), making the player look stiff/frozen during grounded runs and idle contemplation at the Hub. Must add lightweight procedural rig tilt/bob or limb sway *without* touching `MotionController.stepTick`. |
| **World & Maze**<br>`WorldGenerator.server.luau`, `GameConfig.WORLD_TIERS` | 5 distinct vertical biomes (`y=24/84/152/256/404`) with random-size non-overlapping rooms (`rw,rh` in `1..4`), guaranteed BFS connectivity, strict upgrade gating (`K_{t-1}=0%`), `HarborPromenade` (`R=238, Y=24`), 4 observatory pylons (`±254, ±254`) cradling `SunAstrolabe` (`Y=776`), and `600s` atomic swaps with 4 physics/economy modifiers. | **Visual readability & framing** (`HANDOFF.md` neutral judge 4.5/10): tiers need structural brackets tying them to the 4 corner pillars, clearer diegetic pad arrows/icons, thicker T5 grapple cables, cleaner `HarborPromenade`/island undersides, and horizon haze. |
| **Economy & Banking**<br>`CrystalManager.server.luau`, `GameConfig.ECONOMY` | `ClearPad_` is an awesome anti-AFK primary loop: moving to *different* rooms grows combo (`+0.125` up to `+0.75`, `22s`), tower heat (`+0.25` T1 .. `+1.25` T5, cap `4.0` = `5.0x` total), and `FIRST_CLEAR_MULT=2.2`. Abyss death cuts **50% unbanked streak** + resets `flowStacks=0` (mitigated by `phoenix_coil` 1 fall / 75s). Tier Mastery pays `3.0x` Cash / `2.0x` Gems (min 2) + T3+ Relic. **Already clean:** `crystalsFolder:ClearAllChildren()` (lines 202–207) and line 563 (`NO random socket spawning!`) already disable random ambient crystal clutter—only event-driven `SurgeShard` and `VaultDrop` spawn. Clone-clear toasts also already render friendly biome names via line 551: `tag = (sourceLabel or "Clone") .. " cleared " .. bm.name`. | Keep `SurgeShard`/`VaultDrop` strictly event-only (with tight magnet auto-pull so pickup friction never stalls a jump chain). Audit & prune any unused legacy `cash`/`gems` payout fields in `GameConfig.RARITIES` once verified unreferenced by live `CrystalManager`. |
| **Base & Landmarks**<br>`TycoonBuilder.server.luau`, `BasePropBuilder.luau`, `BasePropAnimator.client.luau` | All 34 pads across 4 wings (`chamber` 14, `armory` 9, `launch` 4, `utility` 7) have bespoke sculpted 3D models (`BasePropBuilder.buildProp`), `SurfaceGui` plaques (`LightInfluence=0`), cannon barrel scaling T2→T5 (`buildCannonRig`), and `applyReactiveLandmarks` toggling `ArmoryGlow_*`, `VaultStage_1..5`, `VaultBeacon`, `SolarCrownAssembly`, and local `Conduits`. | **Flat horizontal growth & tragic Ascension wipe:** Buying pads fills a horizontal deck with small local toggles, never delivering a cohesive **macro skyline transformation**. Worse, `BasePropBuilder.resetReactiveLandmarks` destroys all `CannonRig_T*` and resets `ownedPads = {}`, wiping the base back to bare slate with **zero persistent monument** proving your Astral Shards (and needs a `persistPrestige` split so plot disconnects still wipe cleanly). |
| **Clones, Events & Quests**<br>`CloneDirector`, `EventDirector`, `GuardianManager`, `QuestManager` | Clones route directly to unlocked `Launcher_T{n}` cannons using the same launch arc (`clamp(dist/250, 1.0, 2.9)`). `echoLink` rewards playing while clones work. Storms (`135s`/`70s`), `Core Surge` (`150s`), Sky Beacons (`8s` cap, `guard_t3`/`guard_t5`), and 3-slot quests create lively pacing. | **Duplicate Role UI:** Players can switch Clone Roles (`balanced`, `harvester`, `sprinter`, `hunter`) at both `SpecConsole` (`-58, 0, 72`) AND the HUD `specBtn`. **Quest overlap:** The 3-slot rolling picker in `QuestManager.server.luau` can occasionally roll overlapping `clear_rooms` + `clear_tier` simultaneously, reducing variety across the 3 active slots. |
| **HUD & Cognitive Load**<br>`HudController.client.luau` | Crisp brass-slate aesthetic, `TAB` drawer (`dStats` showing `★N (xM)` plus Relics/Perks/Ascension), dynamic `ClearPad_` value previews computed via `updateClearPadVisual` from internal `StateSyncRE` inputs (`modCash`, `stormCash`, `solarAura`, `surveyLens`, `exploreMult`), and directional arrow on `surgeLbl`. | **Real rendered HUD clutter:** 4 stacked top-center pills (`worldLbl`, `eventLbl`, `surgeLbl`, `alertLbl`) eat the upper-center sky sightline; bottom-left carries duplicate `specBtn` beside `infoLbl`/`recallBtn`; and active multiplier state is **split across two separate rendered labels** (`kitLbl` showing `Active Mult` and `flowLbl` showing `STREAK`/`FLOW`) while `dStats` stays drawer-only. |

---

## 3. Player Journey: First 60 Seconds, 15 Minutes, & Multi-Hour Replayability

### First 60 Seconds (Zero-Tutorial Physical Hook)
*Goal: Player clears their first room AND watches their first AI clone launch before the 60-second mark, with zero modal popups or walls of text.*

| Time | Player Beat | World / Diegetic Pull (No Tutorial Text) | Mechanical Payoff |
|---|---|---|---|
| **0–5s** | Spawn on `Base_1` (`Y=148`) | Camera frames a **3-point hero sightline**: immediate foreground `NextAffBeacon` (12-stud yellow shaft on FREE `chamber_unlock`), left-mid `CloneChamberVat`, straight-ahead `CloneJumpPad` (`LAUNCH PAD -> T1`), and towering above it the sunlit T1–T5 spiral capped by `SunAstrolabe` (`Y=776`). | `infoLbl` shows one concise prompt: `Step on FREE yellow pad`. |
| **5–15s** | Step on `chamber_unlock` (`$0`) | Vat lights up, brass `Conduits` ignite toward `chamber_rate_1`/`chamber_cap_1`, and a **Starter Runner (`jumper`) clone physically spawns and sprints onto `CloneJumpPad`**, firing a real parabolic arc to T1 `S`. | Immediate "wow, my base makes living teammates!" moment. |
| **15–25s** | Follow the clone onto `CloneJumpPad` | Player rides the exact same arc to T1 `Sunlit Basin` (`S`), landing right behind their clone with `NextAffBeacon` now pointing to `vault_tube_1` (`$35`) once they return. | Player witnesses their clone jumping across gaps using identical 50 Hz physics. |
| **25–45s** | Clear 1–2 T1 rooms via `ClearPad_` | Yellow `1ST CLEAR` billboard flips green `CLEARED ✓`, floating `+$132` (`60 * 2.2`). `flowLbl` appears compactly showing `STREAK x1.25`. | First dopamine pop + instant understanding that *moving to a new room* builds heat. |
| **45–60s** | Return / press `B` (`RecallToBase`) | Safe bank burst triggers at Hub; `$132+` affords `vault_tube_1` (`$35`) immediately and puts `chamber_cap_1` (`$180`) within 1 more room! | Core micro loop (**Launch → Clear → Bank → Build**) completed in <60s. |

### Minutes 1–15 (The Risk-Reward Mastery Arc)
- **Minutes 1–3 (`Early -> Mid` Spark):** Buy `vault_tube_1` (`$35`), `chamber_cap_1` (`$180`), and `self_dash` (`$220`). Pressing `Q` feels transformative immediately (zero-g burst at `DASH_SPEED=41.67`). First player decision: push `chamber_tier_dash` (`$950`) or `vault_scout` (`$420` for `+50%` First-Clear/Shift).
- **Minutes 3–6 (First Cannon & Heat Tension):** Unlock `launcher_t2` (`$1,400`, requires `chamber_tier_dash` OR `self_dash`). Stepping into `Launcher_T2` fires a bigger barrel rig with `LaunchBurst` FX straight to T2 `Azure Aqueducts` (`y=84`). Clones automatically upgrade their routing to `Launcher_T2`! First time the player pushes `2.0x+` unbanked streak and hears/feels the stakes of an Abyss fall losing **50% unbanked streak**—making `RecallToBase (B)` a real tactical button.
- **Minutes 6–10 (`echoLink` + First Storm/Surge):** Unlock `chamber_echo_link` (`$2,400`). Now watching your clones clear rooms off-hub feeds **up to 4 procs of `+0.05` heat** directly into your live run. First Storm (`135s` interval) hits T1–T3 (`2x Cash`) or T3–T5 (`2x Gems`), followed by a `Core Surge` mini-boss (`150s` interval) drawing players and their clones upward.
- **Minute 10 (The First World Shift Payoff):** At `600s`, the world executes an **atomic synchronous swap** with a new modifier (`golden_tide`, `aether_gust`, `starlight`, or `low_grav_gale`). The Shift Bounty pays out based on `playerClearedBlocks` vs `discoveredBlocks`, rolls a **Relic** (guaranteed eligibility at `playerDisc >= 4` or total `>= 8`), rescues everyone safely, and **refreshes `FIRST_CLEAR_MULT=2.2` across a brand-new maze seed** so you immediately crave another run.

### Multi-Hour / Endgame Replayability
- **T3–T5 Climb & Strict Gate Mastery:** `self_leap` (`$3,900`) unlocks T3 `Clockwork Belfry` (`y=152`, twin-barrel cannon); `self_grapple` (`$21,500`) unlocks T4 `Aether Shipyard` (`y=256`, blast-shielded cannon); `self_tether` (`$72,000`) + `chamber_tier_apex` (`85◆`) unlock T5 `Sun-Astrolabe` (`y=404`, triple-accelerator rail cannon + `dashCancel` + `grappleResetLeap`).
- **Relic Synergy Builds (3 base slots, 4 with `perk_relic_slot`):**
  - *Speedrun / Mastery Build:* `wind_feather` (+15% speed) + `gilded_compass` (+35% First-Clear/Shift/Streak) + `phoenix_coil` (saves 1 fall/75s) → aggressive `5.0x` heat dives.
  - *Gem-Farm / Crown Build:* `sun_lens` (+25% Gems) + `clock_gear` (-18% clone CD) + `magnet_core` (+18% ClearPad) → races toward `gem_crown_aura` (`240◆`).
- **Why Players Ascend & Return:** At `$100,000` lifetime cash, `floor(sqrt(lifetimeCash / 100000))` Astral Shards grant `+50%` global mult each and unlock permanent Constellation Perks (`perk_dash` `1★`, `perk_relic_slot` `2★`, `perk_shift` `2★`, `perk_golden` `3★`). Paired with the **permanent Ascended Citadel monument** (Section 4), every Ascension visibly upgrades your home skyline forever—giving speedrunners, collectors, and social show-offs a lasting trophy.

---

## 4. First-Class Emotional Payoff: Multi-Stage Base Transformation Blueprint

Base growth is NOT cosmetic polish—it is the **emotional scoreboard of your session**. Currently, `BasePropBuilder.applyReactiveLandmarks` toggles local Armory glows, Vault bars, `SolarCrownAssembly`, and floor `Conduits`. We elevate those exact existing hooks into **4 unmistakable architectural, lighting, FX, and audio stages** visible from spawn, the `HarborPromenade`, and T1–T3 aerial approaches.

### 4-Stage Transformation Matrix

| Stage | Progression Trigger (Exact State) | Architectural Silhouette / Landmark Change | Reactive Lighting, FX & Audio | Clone & World Interaction | Emotional Signal ("What You Feel & Show Friends") |
|---|---|---|---|---|---|
| **Stage 1: Outpost**<br>*(Early)* | `ownedCount: 0..8`<br>(`T1` active, `astralShards == 0`) | Bare slate & brass `Floor` + `BelvedereDeck` + dormant `SolarCrownAssembly`. One lit `CloneChamberVat`, small T1 `CloneJumpPad`, unlit `ArmoryPavilion` shrines, dim `VaultBeacon`. | Cool slate ambient; single active `NextAffBeacon` yellow shaft; quiet mechanical hum at Vat. Only 1–2 local `Conduits` dimly lit. | 2–3 `jumper` clones jog to `CloneJumpPad`. `MooredSkySkiff` floats quietly at the dock. | *"A humble sky-dock with potential—and my first clone is already running for me!"* |
| **Stage 2: Workshop**<br>*(Mid)* | `ownedCount: 9..19`<br>OR `launcher_t2`/`launcher_t3` owned | North **Sky Battery** rises with scaled `CannonRig_T2` & twin-barrel `CannonRig_T3`. `VaultStage_1..3` brass bullion stacked visibly; `ArmoryGlow_Boots`/`Dash`/`Leap` light full-height shrine columns. **New:** Mid-deck brass **Wing Archways** snap up framing the Foundry and Armory entries (reusing `BasePropBuilder` local offsets). | `VaultBeacon` flips **Gold → Emerald** at `vCount >= 3`. Wing `Conduits` pulse Neon continuously along completed branches. Soft upward embers around `chamber_echo_link`. Crisp chord stinger when crossing into Stage 2. | 3–5 `dasher`/`leaper` clones stream North to `Launcher_T2`/`T3` instead of T1. Cannons fire `LaunchBurst` (`:Emit(16)`) with brass thump. | *"This place is alive—my cannons are booming, gold is stacked, and I built a real launch deck!"* |
| **Stage 3: Citadel**<br>*(Late)* | `ownedCount: 20..34`<br>OR `gem_crown_aura` owned OR `launcher_t5` owned | **Full skyline transformation:** `chamber_overclock` Tesla Spire (`20` studs) leads NW; `gem_refiner` Prism Tower + vertical violet beam leads SE; blast-shielded `CannonRig_T4` and triple-ring `CannonRig_T5` crown North. **`SolarCrownAssembly` ignites** (`CrownCore` Neon Gold + `PointLight` on + spinning `CrownRing_*` halos). **New:** Elevated golden **Crown Tether Beams** visually connect the `SolarCrownAssembly` down to the Vault, Vat, and T5 Cannon. | Full warm-gold + violet-prism rim lighting across the deck. `BasePropAnimator` ramps halo/coil rotation speeds and adds subtle synchronized pulse across `Conduits` when `streakMult >= 2.0` (the base *physically glows with your active heat!*). Resonant chime loop. | Up to 8 `grappler`/`apex` clones launch in formation from T4/T5 rail cannons with golden trails. Visitors on the `HarborPromenade` can spot your ignited Crown from `R=238` studs away. | *"I own the sky. Look at my golden crown, my Tesla spire, and my squad launching to the Astrolabe."* |
| **Stage 4: Ascended Citadel**<br>*(Prestige / Persistent)* | `ascensionCount >= 1` OR `astralShards >= 1`<br>*(Scales visually at 1★, 3★, 6★, 10★+)* | **Solves the Ascension Wipe Problem (see below):** Even on a fresh post-Ascension reset (`ownedCount == 0`), a **persistent `AstralMonument` sub-folder** remains intact on `NorthApron` / `BelvedereDeck` edges and above the `SolarCrownAssembly`:<br>• **1★+:** Crystalline **Astral Obelisk** flanking the `BelvedereDeck` spawn sightline + permanent gilded brass trim on `Floor` edges.<br>• **3★+:** Overhead **Constellation Sky-Arcs** (thin translucent Neon star-ribs matching unlocked `CONSTELLATION_PERKS`, e.g., Cyan for `perk_dash`, Emerald for `perk_shift`, Gold for `perk_golden`).<br>• **6★+:** **Dual Floating Orrery Rings** orbiting the dormant `SolarCrownAssembly` so even a "reset" base reads as a veteran monument.<br>• **10★+:** Radiant **Apex Star-Beacon** spire tip piercing upward toward `SunAstrolabe`. | Cool starlight-gold prestige aura distinct from Stage 3 solar gold. Every purchased Constellation Perk permanently lights its corresponding star node in the sky-arc above the base. Soft celestial harp swell on Ascension trigger. | Post-Ascension clones immediately inherit `perk_dash` visual cyan trails (when owned). Other players visiting the amphitheater (`BASE_RING_RADIUS=640`) can read your Ascension tier at a glance without opening a menu. | *"I didn't lose my house—I leveled up my citadel into a permanent monument among the stars."* |

### Solving the Ascension Wipe vs. Disconnect Cleanup Contract (`BasePropBuilder.resetReactiveLandmarks`)
Currently, `BasePropBuilder.resetReactiveLandmarks(baseFolder)` destroys `CannonRig_T*` and passes `{ ownedPads = {} }` to `applyReactiveLandmarks`, erasing every visual sign of progress—making no distinction between a player **ascending** vs. a player **disconnecting and vacating the plot**.
- **Explicit `persistPrestige: boolean` Contract:** Split `resetReactiveLandmarks(baseFolder, opts)` (or separate `ascendReset(baseFolder, st)` vs. `clearPlot(baseFolder)`):
  - **`AscendNowRE` (`persistPrestige = true`):** Same player prestiges → resets economy pads (`ownedPads = {}`, destroys `CannonRig_T*`), while **preserving and upgrading** `AstralMonument`, Constellation sky-arcs, and gilded harbor trim based on the player's updated `astralShards`, `ascensionCount`, and `perks`. Calls `applyReactiveLandmarks(baseFolder, { ownedPads = {}, astralShards = st.astralShards, ascensionCount = st.ascensionCount, perks = st.perks, persistPrestige = true })`.
  - **`PlayerRemoving` → `resetBase` (`persistPrestige = false`):** Player vacates the plot → **wipes** `AstralMonument`, Constellation sky-arcs, gilded prestige trim, and all `CannonRig_T*` cleanly so the next joining player never inherits a departed player's monument! Calls `applyReactiveLandmarks(baseFolder, { ownedPads = {}, astralShards = 0, ascensionCount = 0, perks = {}, persistPrestige = false })`.
- **Stage Transition Celebration:** Whenever a player crosses Stage 1→2, 2→3, or triggers Ascension → Stage 4, fire a 1.2s camera-friendly world pulse (ring expansion + chime + single toast `BASE EVOLVED: CITADEL`).

---

## 5. Movement, RL Clones & Shared Server Moments Synergy

### Why Shared 50 Hz Physics Changes Everything
Because `PlayerAbilities.client.luau` and `CloneDirector.server.luau` both execute `MotionController.stepTick`:
1. **Clones as Silent Tutorials (Zero Text):** When a new player lands at T1 `S`, they watch their `jumper` clone clear the first gap using exact coyote-time + double-jump physics. On T2–T5, `dasher`/`leaper`/`grappler`/`apex` clones physically trace valid routes through randomized rooms. *Show, don't lecture.*
2. **Clones as Pacing Partners (`echoLink`):** `chamber_echo_link` turns your clone army into a live *risk-reward accelerator*. Staying out in the maze while clones score clears triggers up to `4` procs of `+0.05` heat—meaning high-tier players race *alongside* their clones to compound both `echoLink` heat and room-clear combo before banking.
3. **Clone Roles Made Readable & Meaningful:**
   - `Balanced`: Default all-rounder for steady clears.
   - `Harvester` (`payout=1.25`, `speed=0.90`, `magnet=1.35`): Best paired with Storms (`2x Cash`) and T1–T3 farming.
   - `Sprinter` (`speed=1.25`, `rate=0.80`, `life=0.85`): Best for rapid `echoLink` heat ticks and fresh 10-minute World Shifts.
   - `Sky Hunter` (`gemMult=1.45`, `tether=1.25`, `life=1.05`): Best for T4–T5 Gem pushes toward `chamber_tier_apex` (`85◆`) and `gem_crown_aura` (`240◆`).

### Turning Solo Parkour into Shared Server Moments
- **Random Storms (`135s` interval, `70s` dur):** Instead of a passive HUD label, Storms act as *risk magnets*: `2x Cash` pulls mid-game players into T1–T3 chains; `2x Gems` drags veterans up to T4–T5; `Low Gravity` and `Tailwind` make previously tight jumps feel heroic.
- **Core Surge (`150s` interval, co-op HP scaling):** Gives the whole server a shared vertical landmark to converge on, with `surgeLbl`'s directional arrow guiding players cleanly through the 3D maze.
- **Sky Beacons (`beacon_t3`, `beacon_t5`, 8s capture):** Protected by `guard_t3`/`guard_t5` Tier Guardians; capturing them anchors the server's mid- and late-game social contest.
- **10-Minute World Shift (`600s` atomic swap):** Acts as a natural **session rhythm metronome**—giving every player a crisp "one more shift!" stopping or continuing point with a Shift Bounty payoff and Relic roll.

---

## 6. Explicit Cut / Simplify Pass (Anti-Bloat Table)

Every item below is a verified friction source in the live codebase. Cutting or collapsing these raises fun-per-minute *without* touching a single physics constant.

| Action | Target Item (Exact File / Symbol) | Why It Hurts Fun Right Now | Expected Fun Gain |
|---|---|---|---|
| **PRESERVE & TUNE** | Event-only pickups (`SurgeShard` / `VaultDrop`)<br>(`CrystalManager.server.luau`) | **Already clean:** `crystalsFolder:ClearAllChildren()` (lines 202–207) and line 563 (`NO random socket spawning!`) already eliminated ambient crystal spawning—there is no ambient clutter competing with `ClearPad_`. Only event-driven `SurgeShard` and `VaultDrop` spawn. **Action:** Preserve this event-only rule and evaluate whether pickup friction benefits from tighter magnet auto-pull so bursts never stall a jump chain. | Clean sightlines straight to `ClearPad_` and upgrade gates while keeping boss/event bursts snappy to collect. |
| **AUDIT & PRUNE** | Unused legacy `cash`/`gems` fields in `GameConfig.RARITIES`<br>(`GameConfig.luau`, `CrystalManager.server.luau`) | Legacy rarity payout fields risk misleading contributors or causing dead economy tuning paths if no longer read. **Action:** Audit & prune unused legacy rarity payout fields *only if verified unused* by live `CrystalManager.server.luau` (coordinated with shared-config freeze rule). | Single source of truth for room-clear payouts; removes dead tuning knobs. |
| **MERGE / COLLAPSE** | Duplicate Clone Role selector: `SpecConsole` (`-58, 0, 72`) **vs** HUD `specBtn`<br>(`TycoonBuilder.server.luau`, `HudController.client.luau`) | Two competing controls for the exact same `SetChamberSpecRE` remote add mental friction and HUD clutter on the bottom-left. **Fix:** Keep `SpecConsole` as the *diegetic world control* (with a glowing overhead role icon/color) and **remove `specBtn`** from the always-on HUD (optionally moving a compact role toggle *inside* the `TAB` `drawer` for quick remote swapping). | Reclaims bottom-left screen space and makes the Clone Foundry feel physically important. |
| **MERGE / COLLAPSE** | 4 stacked top-center HUD pills (`worldLbl`, `eventLbl`, `surgeLbl`, `alertLbl`)<br>(`HudController.client.luau`) | Stacking 4 separate bordered boxes down to `Y=112..140` eats the exact upper-center sky sightline where T3–T5 and the `SunAstrolabe` live! **Fix:** Merge `worldLbl` + `eventLbl` into **one compact slim top-center bar** (`WorldName · 9:42 · Storm/Clear`); show `surgeLbl` *only* during active Surge right beneath it; replace persistent `alertLbl` with a crisp 3s top-edge ribbon or center-low toast. | Unblocks the vertical sky sightline to `SunAstrolabe` (`Y=776`) and cuts top-center HUD chrome by ~50%. |
| **MERGE / SIMPLIFY** | Split rendered multiplier labels: `kitLbl` (`Active Mult`) **vs** `flowLbl` (`STREAK`/`FLOW`)<br>(`HudController.client.luau`) | Internal `StateSyncRE` inputs (`modCash`, `stormCash`, `solarAura`, `surveyLens`, `exploreMult`) are *not* rendered as separate HUD labels—they already feed `updateClearPadVisual` for diegetic pad text. The **real** rendered duplication is splitting active payout state across `kitLbl` (`Active Mult`) and `flowLbl` (`STREAK`/`FLOW`), while `dStats` (`★N (xM)`) sits in the drawer. **Fix:** Merge `kitLbl` + `flowLbl` into **one compact active-pay/heat chip** (e.g., `PAY x4.2 · BANK (B)` when streak ≥ `1.15`, or `PAY x1.8`), keeping `dStats` inside the `TAB` `drawer` as the single detailed multiplier breakdown. | Instant risk-reward legibility in 1 glance during mid-air dashes/grapples; eliminates redundant corner readouts. |
| **DEDUPLICATE / FOCUS** | Overlapping rolling quests in 3-slot picker (`clear_rooms` + `clear_tier`)<br>(`QuestManager.server.luau`) | The 3-slot rolling picker occasionally rolls overlapping `clear_rooms` and `clear_tier` simultaneously, making two slots feel like the same chore while crowding out event/movement variety. **Fix:** Add simple **family deduplication** so the 3 active slots stay distinct (e.g., 1 Clear/Mastery family, 1 Heat/Bank/Flow family, 1 Active Event/Movement family such as `zip_rings` / `surge_hit` / `beacon_cap`), gating T3+ quests cleanly until T2+ is unlocked. | Every active quest slot feels distinct and aligns naturally with what the player is *already doing*. |
| **POLISH (LOW-COST)** | Stiff avatar during `PlatformStand=true` (`HANDOFF.md`)<br>(`PlayerAbilities.client.luau`) | Default Roblox `Animate` pauses while `PlatformStand=true`, making grounded runs and Hub standing look frozen. **Fix:** Add lightweight visual-only procedural stride bob/lean (R15/R6 Motor6D or root visual offset on client) keyed strictly to `MotionController` horizontal velocity & grounded state—**zero physics changes**. | Running, jumping, dashing, and banking immediately feel joyful and alive. |

---

## 7. Phase 2 Implementation Roadmap (Zero Physics Changes)

All slices strictly obey `AGENTS.md` ownership boundaries and **do NOT modify `GameConfig.PHYSICS` or `MotionController.stepTick`**. Each slice can run independently on its own branch with offline `rojo build -o ApexCloneTycoon.next.rbxl` verification.

| Slice Order | Ownership Slice (`AGENTS.md`) | Concrete Files | Exact Deliverable | Dependencies / Parallelizable? |
|---|---|---|---|---|
| **Slice 1**<br>*(Highest Emotional ROI)* | **Economy & tycoon base** | `src/ServerScriptService/BasePropBuilder.luau`<br>`src/ServerScriptService/TycoonBuilder.server.luau`<br>`src/StarterPlayer/StarterPlayerScripts/BasePropAnimator.client.luau` | Implement 4-stage Base Transformation (`Outpost` / `Workshop` / `Citadel` / `Ascended`), Wing Archways, Crown Tether Beams, heat-reactive `Conduits` pulse, and `resetReactiveLandmarks(baseFolder, opts)` with `persistPrestige: boolean` contract: `AscendNowRE` (`true`) preserves/upgrades `AstralMonument` + Constellation Sky-Arcs + gilded trim; `PlayerRemoving` → `resetBase` (`false`) wipes them cleanly so the next player never inherits a departed player's monument. | **Parallelizable now.** Zero conflict with HUD or Physics. |
| **Slice 2**<br>*(Highest Clarity ROI)* | **HUD & client FX** | `src/StarterPlayer/StarterPlayerScripts/HudController.client.luau` | Collapse top-center 4 pills (`worldLbl`, `eventLbl`, `surgeLbl`, `alertLbl`) into 1 slim bar + conditional Surge; merge `kitLbl` (`Active Mult`) + `flowLbl` (`STREAK`/`FLOW`) into one compact active-pay/heat chip (`PAY xN.N`, keeping `dStats` `★N (xM)` in `TAB` `drawer` as the single itemized breakdown); remove duplicate `specBtn` from always-on HUD (move optional compact selector inside `TAB` `drawer`); add stage-evolution toast banner. | **Parallelizable now.** Reads existing `StateSyncRE` / `EventSyncRE` fields. |
| **Slice 3**<br>*(Anti-Clutter & Prestige State)* | **Economy & tycoon base** *(or coordinated PR after Slice 1)* | `src/ServerScriptService/CrystalManager.server.luau` | **Preserve** already-disabled ambient crystal spawning (lines 202–207, 563) and already-friendly `bm.name` clone-clear toasts (line 551); tune magnet auto-pull on event-only `SurgeShard` & `VaultDrop` so bursts never stall movement; wire `AscendNowRE` caller to `persistPrestige = true` (passing `astralShards`, `ascensionCount`, `perks`) and `PlayerRemoving` → `resetBase` caller to `persistPrestige = false`; emit `baseStage` in `StateSyncRE`. | **Sequential after Slice 1** (shares `Economy & tycoon base` slice) so `applyReactiveLandmarks` & `resetReactiveLandmarks` signatures stay in sync. |
| **Slice 4**<br>*(Loop Alignment)* | **Gameplay systems** | `src/ServerScriptService/QuestManager.server.luau`<br>`src/ServerScriptService/EventDirector.server.luau` | Add **family deduplication** to the 3-slot rolling quest picker (preventing overlapping `clear_rooms` + `clear_tier` simultaneously; targeting 1 Clear/Mastery, 1 Heat/Bank/Flow, 1 Active Event/Zip-Ring); gate T3+ quests cleanly; keep Storm/Surge/Beacon pacing untouched. | **Parallelizable with Slices 1 & 2.** |
| **Slice 5**<br>*(Kinesthetic Polish)* | **Physics & movement** *(visual-only)* | `src/StarterPlayer/StarterPlayerScripts/PlayerAbilities.client.luau` | Add client-side visual-only procedural run/idle/air lean/bob while `PlatformStand=true` (zero changes to `MotionController.luau`, `GameConfig.PHYSICS`, or `CloneDirector` physics). | **Parallelizable with Slices 1, 2, & 4.** |
| **Slice 6**<br>*(World Sightline Framing)* | **World & maze gen** *(tracked alongside `HANDOFF.md` visual judge)* | `src/ServerScriptService/WorldGenerator.server.luau` | Tier-to-pillar structural brackets, cleaner `HarborPromenade`/island undersides, thicker T5 grapple cables, diegetic pad arrows/icons, and horizon haze framing the `SunAstrolabe`. | **Parallelizable with Slices 1, 2, 4, & 5.** |

> **Shared Config Rule (`AGENTS.md`):** Keep `GameConfig.luau`, `PolicyRunner.luau`, and `Policies/` **frozen** for Phase 2 unless a single coordinator approves a tiny display-only label tweak.

---

## 8. Measurable Fun Criteria & Verification Plan

### Quantitative Targets (Live Studio Playtest + Offline Checks)

| Criterion | Target Threshold | How to Verify | Pass/Fail Signal |
|---|---|---|---|
| **Time-to-First-Clone-Launch** | **≤ 15s** from spawn | Fresh save in Studio Play (`TestBot` or manual) | Player steps on FREE `chamber_unlock` (`NextAffBeacon`), first `jumper` clone spawns and fires from `CloneJumpPad` to T1 `S`. |
| **Time-to-First-Room-Clear** | **≤ 45s** from spawn | Fresh save in Studio Play | Player clears first T1 `ClearPad_`, sees green `CLEARED ✓` flip + `+$132` pop (`60 * 2.2`). |
| **Time-to-First-Bank-and-Build** | **≤ 60s** from spawn | Fresh save in Studio Play | Player returns to Hub / presses `B` and purchases `vault_tube_1` (`$35`) immediately. |
| **HUD Label Budget** | **≤ 5** always-on HUD boxes on screen during parkour *(down from ~11)* | Screenshot audit (`HudController.client.luau`) | Top-center ≤ 1 slim bar (2 when Surge active); zero `specBtn` overlap; `kitLbl` + `flowLbl` merged into one active-pay/heat chip (`PAY xN.N`, with `dStats` `★N (xM)` inside `TAB` `drawer`); `SunAstrolabe` (`Y=776`) sky sightline unobstructed. |
| **Risk-Reward Banking Tension** | Abyss fall at `streak >= 2.0x` visibly deducts **50% unbanked streak** & resets `flowStacks=0` (or triggers `phoenix_coil` save) | Controlled fall test in T2/T3 | Player immediately feels stakes; `PAY xN.N · BANK (B)` updates cleanly on fall and on safe bank. |
| **Base Transformation Readability** | All **4 stages** (`Outpost` / `Workshop` / `Citadel` / `Ascended`) visually distinct from spawn AND `HarborPromenade` (`R=238, Y=24`) | Fresh neutral judge screenshot comparison across the 4 JSON fixtures below | Judge correctly orders Stage 1→2→3→4 *blind* with zero UI labels visible. |
| **Ascension Persistence Check (`persistPrestige = true`)** | Post-Ascension (`ownedPads = {}`, `astralShards >= 1`), `AstralMonument` + Constellation sky-arcs + gilded rim **persist and upgrade** | Trigger `AscendNowRE` with Stage 4 fixture in Studio Play | `Base_1.AstralMonument` persists & scales after `resetReactiveLandmarks(..., { persistPrestige = true })`; **never** reverts to bare Stage 1 Outpost. |
| **Disconnect Plot-Wipe Check (`persistPrestige = false`)** | When an ascended player leaves, the vacated plot resets cleanly (`ownedPads = {}`, `astralShards = 0`, `perks = {}`) | Trigger `PlayerRemoving` → `resetBase` on an occupied Stage 4 plot, then join with a fresh account | `Base_1.AstralMonument`, Constellation sky-arcs, gilded trim, and all `CannonRig_T*` are **wiped** (`0` leftover prestige parts); next player never inherits a departed player's monument. |
| **Physics & Clone Parity Invariant** | **0** changes to `GameConfig.PHYSICS` / `MotionController.stepTick`; `maxVelErr=0.000000 m/s`; `0` console errors; `0` dead-clone leaks; `0` Z-fighting | `git diff` on `GameConfig.luau` & `MotionController.luau`; offline `timeout 30 rojo build -o ApexCloneTycoon.next.rbxl`; `python3 tools/validate_blocks.py`; Studio `stagger4x` 35s run | Exact physics parity preserved; clean Rojo build; clones clear T1–T5 with zero leaks. |
| **Clone-Clear Toast Regression** | Friendly biome names preserved (already live via `CrystalManager.server.luau` line 551: `bm.name`) | Observe `ClaimPopRE` / `RareAlertRE` during `stagger4x` | All clone-clear notices continue displaying friendly `bm.name` (e.g., `Azure Aqueducts`). |

### Stage 1–4 JSON Test Fixtures (Blind-Judge Visual Ordering & Regression)

```json
{
  "stage_1_outpost": {
    "ownedPads": ["chamber_unlock"],
    "astralShards": 0,
    "ascensionCount": 0,
    "perks": []
  },
  "stage_2_workshop": {
    "ownedPads": [
      "chamber_unlock",
      "vault_tube_1",
      "chamber_rate_1",
      "chamber_cap_1",
      "self_dash",
      "vault_scout",
      "chamber_tier_dash",
      "launcher_t2",
      "chamber_echo_link"
    ],
    "astralShards": 0,
    "ascensionCount": 0,
    "perks": []
  },
  "stage_3_citadel": {
    "ownedPads": [
      "chamber_unlock",
      "vault_tube_1",
      "chamber_rate_1",
      "chamber_cap_1",
      "self_dash",
      "vault_scout",
      "chamber_tier_dash",
      "launcher_t2",
      "chamber_echo_link",
      "self_leap",
      "self_grapple",
      "self_tether",
      "chamber_tier_apex",
      "chamber_overclock",
      "gem_refiner",
      "launcher_t5",
      "gem_crown_aura"
    ],
    "astralShards": 0,
    "ascensionCount": 0,
    "perks": []
  },
  "stage_4_ascended_citadel": {
    "ownedPads": [],
    "astralShards": 6,
    "ascensionCount": 2,
    "perks": ["perk_dash", "perk_shift", "perk_golden"]
  }
}
```
*Note: `stage_4_ascended_citadel` intentionally sets `ownedPads: []` to prove `persistPrestige = true` keeps the `AstralMonument`, Constellation sky-arcs (`perk_dash` Cyan, `perk_shift` Emerald, `perk_golden` Gold), and dual floating orrery rings (`6★+`) intact after Ascension. Running `PlayerRemoving` → `resetBase` (`persistPrestige = false`) against this exact fixture must leave zero prestige parts behind.*

### Offline Verification Gate (Safe for Parallel Workers)
1. `timeout 30 rojo build -o ApexCloneTycoon.next.rbxl` exits `0`.
2. `python3 tools/validate_blocks.py` exits `0` (whenever touching `Blocks/` or `WorldGenerator.server.luau`).
3. Verify `GameConfig.PHYSICS` and `src/ReplicatedStorage/Shared/MotionController.luau` have empty diffs (`git diff --stat`).

### Live Studio Verification Gate (Single Integrator Only)
1. Follow `AGENTS.md` Studio swap (`Lighting.LightingStyle = Enum.LightingStyle.Realistic` + save).
2. Manually test `WASD`, `Space` double-jump, `Q` dash, `E` leap, `R`/`F` grapple, `B` recall, `LAUNCH PAD -> T1`, and `Launcher_T2..T5` for both players and clones.
3. Capture blind-judge screenshots for Stage 1 / Stage 2 / Stage 3 / Stage 4 (Ascended post-reset) from spawn and `HarborPromenade`, confirming neutral visual judge passes cleanly, `PlayerRemoving` wipes prestige monuments cleanly, zero console errors, and zero clone leaks.
