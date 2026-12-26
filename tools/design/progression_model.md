# Apex Clone Tycoon — Progression & Economy Model

Generated from live `main` baseline facts and verified by `tools/design/economy_sim.py` (120 min, `dt = 1s`, pure Python 3 stdlib).

---

## 1. Diagnosis of Current Economy (`GameConfig.ECONOMY` + `BASE_PADS`)

- **Exact Tech Tree Totals (34 pads):** Cash sum = **`$379,165`** (Clones `$81,280`, Acrobat `$123,330`, Launchers `$65,900`, Vault `$108,655`); Gem sum = **`760◆`** (`85 + 135 + 185 + 115 + 240`).
- **Critical Exploit — Uncapped Compound Interest (`vault_interest`):** `+5%/min` compounding (`1.05^t`) with no cap and no kinetic activity requirement eclipses room-clear income completely.
  - In `economy_sim.py --mode current`, `afk_interest_probe` buys `vault_interest` at **`10.52m`** and earns **`$10,054,783`** sitting idle at Hub (**`99.44%`** of lifetime Cash `$10,362,656`).
  - Even active players get **`91.8%–94.8%`** of their lifetime Cash from passive interest/drip (`$1.86B–$4.33B` total), reducing active kinetic parkour to **`4.7%–7.2%`** (and clones to **`0.5%–1.0%`**).
- **Premature Ascension Threshold (`ASCEND_MIN_LIFETIME = $100,000`):** Every archetype hits `Asc1` (`9.5m–12.1m`) before reaching `T4` (`18.2m–33.1m`) or `T5` (`24.1m–33.6m`).
- **Late-Game Gem Cliff:** `760◆` required vs. `ROOM_CLEAR_GEMS = {0, 1, 3, 7, 16}` (`0◆` in T1 means new players cannot discover Gems until T2; low clone gem multiplier `0.20` widens the gap for swarm builders).
- **Filler & Weak Post-Refactor Nodes:**
  - `vault_tube_1/2/3` (`$4/s`, `$32/s`, `$160/s`) encourage idle waiting and lose relevance rapidly vs. room clears (`$60–$14,000`).
  - `chamber_magnet_1` (`$3,200`) and `self_magnet` (`$2,600`) became low-value after ambient crystal clutter removal.
  - `GameConfig.RARITIES` still retains unused legacy `cash`/`gems` payout fields (boss drops compute from `ROOM_CLEAR_CASH`/`GEMS`).

---

## 2. Redesigned Economy Parameters (`CURRENT` vs `PROPOSED`)

| Parameter | CURRENT | PROPOSED | Rationale |
|---|---:|---:|---|
| `ROOM_CLEAR_CASH` | `{60, 240, 960, 3800, 14000}` | `{85, 290, 1080, 4400, 17500}` | Keeps FTUE `T2` unlock smooth at `3.0–5.1m` under honest `dt = 1s` timing |
| `ROOM_CLEAR_GEMS` | `{0, 1, 3, 7, 16}` | `{1, 2, 5, 10, 22}` | Smooth geometric-like curve (`2.0× / 2.5× / 2.0× / 2.2×`); introduces `1◆` in T1 and removes the old `T4→T5` cliff |
| `CLONE_CLEAR_MULT` | `0.25` | `0.28` | Keeps swarm build competitive (`8.9%–11.8%` of active lifetime income) |
| `CLONE_GEM_MULT` | `0.20` | `0.30` | Closes Gem gap for `swarm_builder` |
| `ASCEND_MIN_LIFETIME` | `$100,000` | `$6,500,000` | Ensures all 4 active archetypes unlock `T2–T5` during `Asc0` with a `2.9–3.3m` victory lap before `Asc1` |
| `SHARD_MULT` | `0.50` (+50%/shard) | `0.95` (+95%/shard) | Drives snappy compounding so `Asc1→Asc2` and `Asc2→Asc3` are strictly faster than `Asc0→Asc1` |
| `ASCEND_SHARD_EXP` | `0.50` (`sqrt`) | `0.75` (`x^0.75`) | Smooths shard thresholds alongside `SHARD_MULT = 0.95` so prestige runs accelerate instead of decelerating |
| Interest / Dividend | `+5%/min` uncapped, always on | `+3.0%/min`, capped `2.15 × ROOM_CLEAR_CASH[max_tier] × shard_mult / min`, **60s kinetic window only** | Scales meaningfully for active T4/T5 (`4.19%–4.70%` of room cadence) while cutting `afk_interest_probe` to **`0.21%`** and `afk_clones_on_probe` to **`0.05%`** |
| `player_clear_cd_floor` | `6.0s` (hardcoded) | `6.0s` (exposed on `EconomyConfig`) | Physical minimum room traversal time floor (remainder carryover, no `dt` quantization) |
| Simulation Step `dt` | `10.0s` (quantized) | **`1.0s` (remainder carryover)** | `while timer <= 0: ... timer += cooldown` eliminates discrete `10s/20s` cooldown distortion |
| Tech Tree Totals | 34 pads, `$379,165`, `760◆` | **33 pads, `$328,510`, `1,340◆`** | Trims dead drip/filler; balances smoothed Gem curve and `T4→T5` pacing |

**Ascension Formula (accelerating prestige curve):**
```text
totalShardsEarnedTarget = floor((lifetimeCash / 6500000) ** 0.75)
shardsOnAscend = max(0, totalShardsEarnedTarget - totalShardsEarned)
globalMult = 1.0 + totalShardsEarned * 0.95
```

**Kinetic Dividend Formula (`vault_dividend`):**
```text
if (now - lastRoomClearTs) <= 60.0:
    capPerMin = ROOM_CLEAR_CASH[maxUnlockedTier] * shardMult * 2.15
    dividend = min(cash * ((1.03 ** (dt / 60.0)) - 1.0), capPerMin * (dt / 60.0))
else:
    dividend = 0.0
```

**Proposed Gem Pad Rebalance (`1,340◆` total, vs. `760◆` CURRENT under higher smoothed gem income):**
- `chamber_tier_apex`: `85◆` → **`360◆`** (gates `T4 → T5` so no archetype skips T4)
- `chamber_cap_3`: `135◆` → **`120◆`**
- `chamber_overclock`: `185◆` → **`160◆`**
- `launcher_t5`: `115◆` → **`480◆`** (gates `T4 → T5` so every archetype spends `>= 3.27m` in T4)
- `gem_crown_aura`: `240◆` → **`220◆`** (`req="launcher_t5"`, `req_any=()` — T5 capstone Gem sink earned by clearing T5 `Sun-Astrolabe`)

**Other Key Cost Adjustments:** `launcher_t2`: `$1,400 → $1,700`; `self_tether`: `$72,000 → $75,000`.

**Constellation Perks (preserved at `1/2/2/3 = 8★` total) & Relic Note:**
- `try_ascend()` purchases perks in deterministic order when `astral_shards` allows: `perk_dash` (`1★`, persists `self_dash` across resets), `perk_shift` (`2★`, `+50%` shift bounty on World Shift), `perk_relic_slot` (`2★`), `perk_golden` (`3★`, `+50%` gem yield).
- **`perk_relic_slot` & RNG-gated Relics:** Because Relic drops in live `CrystalManager` are RNG-gated, Relics and the extra slot granted by `perk_relic_slot` are intentionally excluded from the deterministic base-curve simulation (`economy_sim.py`) to keep baseline pacing variance at zero; when equipped in live play, Relics add only bounded, situational upside on top of the verified core loop.

---

## 3. Explicit Cuts, Merges & Transforms

| Old Pad ID(s) | Action | New Pad ID | Cost | New Effect & Rationale |
|---|---|---|---|---|
| `vault_tube_1` (`$35`), `vault_tube_2` (`$4,200`), `vault_tube_3` (`$44,000`) | **Cut & Merge (3 → 2)** | `vault_relay_1`, `vault_relay_2` | `$600`, `$18,000` | `+8%` and `+15%` **active room-clear Cash only** (not clone clears, bank bonuses, or tier mastery) |
| `vault_interest` (`$14,000`) | **Transform** | `vault_dividend` | `$14,000` | `+3.0%/min`, capped `2.15 × ROOM_CLEAR_CASH[max_tier] × shard_mult / min`, active only within `60s` of a player room clear (`$0` AFK) |
| `chamber_magnet_1` (`$3,200`) | **Transform** | `chamber_pickup_aura` | `$2,800` | `+15%` clone clear Cash (replaces low-value magnet after clutter removal) |
| `self_magnet` (`$2,600`) | **Transform** | `self_momentum_aura` | `$2,800` | `+15%` bank efficiency (`0.65 → 0.80`) & `+20%` streak pickup radius |
| `GameConfig.RARITIES` `cash`/`gems` | **Deprecate / Remove** | (compute from `ROOM_CLEAR_*`) | — | Eliminates dead legacy payout fields |

---

## 4. Multi-Stage Base Evolution Tie-Ins

| Stage | Name | Trigger Condition | Visual & Structural Evolution |
|---|---|---|---|
| **Stage 1** | **Outpost** | Start (`$0`, T1 unlocked) | Open starter pad, basic Clone Chamber stub, single Launcher deck |
| **Stage 2** | **Workshop** | `launcher_t2` + ≥ 6 owned pads | Expanded West Clone Foundry bays, East Acrobat training gantry, Vault relay pylons |
| **Stage 3** | **Citadel** | `launcher_t4` + ≥ 18 owned pads | Elevated North Launcher spire, gleaming SE Gem Refiner dome, tethered sky-bridges |
| **Stage 4** | **Ascended Monument** | `ascensionCount >= 1` | Persistent Astral Obelisk scaled by total Stars: **`1★`** glow ring → **`3★`** floating rings → **`6★`** halo spire → **`10★+`** crown aura |

- **Ascension Reset vs. Disconnect Cleanup:** Ascending resets transient run state (`cash`, `gems`, `owned` except `chamber_unlock`, `masteredTiers`, `unbankedHeat`, `unbankedRawCash`, `flowStacks`, `player_cd_timer`, `clone_cd_timer`, `last_kinetic_time`) while **persisting** `astralShards`, `totalShardsEarned`, `lifetimeCash`, `perks`, `relics`, `equippedRelics`, and `ascensionCount`. Disconnect plot cleanup only despawns the player's workspace tycoon model and cancels active clones/loops — **never** clears saved data.

---

## 5. Playstyle Parity & Simulation Results (`economy_sim.py`, 120 min, `dt = 1s`)

Income is reported as an honest **3-way split** (`Kin% + Cln% + Int% ≈ 100%`):
- **`Kin%`** = `(room_cash + bank_bonus) / total_income` (active kinetic room clears + banked combo bonuses)
- **`Cln%`** = `clone_cash / total_income` (passive clone clears)
- **`Int%`** = `(interest_cash + drip_cash) / total_income` (vault dividend/interest + passive drip)

| Mode | Archetype | T2 (Asc) | T3 (Asc) | T4 (Asc) | T5 (Asc) | Asc1 | Asc2 | Asc3 | Gems | Prks | Kin% | Cln% | Int% | Lifetime Cash |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| CURRENT | `active_parkour` | 2.7m(A0) | 9.6m(A0) | 23.8m(A2) | 24.1m(A2) | 10.2m | 18.3m | 24.1m | 30.9m | 2 | 4.7% | 0.5% | 94.8% | `$4,325,011,578` |
| CURRENT | `swarm_builder` | 3.4m(A0) | 11.3m(A0) | 33.1m(A2) | 33.6m(A2) | 12.1m | 24.2m | 33.8m | 42.7m | 2 | 7.2% | 1.0% | 91.8% | `$1,860,843,686` |
| CURRENT | `risk_streak` | 5.4m(A0) | 10.5m(A0) | 18.2m(A1) | 30.7m(A3) | 11.6m | 18.5m | 24.2m | 32.5m | 2 | 5.2% | 0.5% | 94.3% | `$4,118,333,489` |
| CURRENT | `hybrid_optimal` | 2.6m(A0) | 8.9m(A0) | 23.6m(A2) | 29.0m(A3) | 9.5m | 18.7m | 24.2m | 30.5m | 2 | 4.7% | 0.5% | 94.8% | `$4,279,966,407` |
| CURRENT | `afk_interest_probe` | 4.4m(A0) | 10.2m(A0) | - | - | - | - | - | - | 0 | 0.6% | 0.0% | **99.4%** | `$10,362,656` |
| CURRENT | `afk_clones_on_probe` | 4.4m(A0) | 10.2m(A0) | - | - | - | - | - | - | 0 | 0.4% | 0.7% | **98.9%** | `$14,396,912` |
| **PROPOSED** | `active_parkour` | **3.1m(A0)** | **8.4m(A0)** | **10.3m(A0)** | **14.1m(A0)** | 17.3m | 27.2m | 35.2m | **14.5m** | 2 | **88.2%** | **9.4%** | **2.4%** | `$508,268,258` |
| **PROPOSED** | `swarm_builder` | **4.8m(A0)** | **10.0m(A0)** | **15.1m(A0)** | **18.3m(A0)** | 21.2m | 34.8m | 45.1m | **18.9m** | 2 | **85.2%** | **11.8%** | **3.0%** | `$350,859,501` |
| **PROPOSED** | `risk_streak` | **5.1m(A0)** | **9.0m(A0)** | **11.3m(A0)** | **15.3m(A0)** | 18.2m | 29.2m | 38.2m | **15.8m** | 2 | **88.8%** | **8.9%** | **2.3%** | `$512,500,222` |
| **PROPOSED** | `hybrid_optimal` | **3.0m(A0)** | **8.1m(A0)** | **10.4m(A0)** | **14.3m(A0)** | 17.6m | 28.1m | 36.9m | **14.8m** | 2 | **88.2%** | **9.4%** | **2.4%** | `$493,519,866` |
| **PROPOSED** | `afk_interest_probe` | 3.9m(A0) | 10.1m(A0) | - | - | - | - | - | - | 0 | **92.9%** | **6.9%** | **0.2%** | `$88,894` |
| **PROPOSED** | `afk_clones_on_probe` | 3.9m(A0) | 10.1m(A0) | - | - | - | - | - | - | 0 | **17.0%** | **82.9%** | **0.1%** | `$484,857` |

- **Dual AFK Exploit Elimination:**
  - **Interest-only AFK (`afk_interest_probe`, clones off):** Acquired at `10.58m` (`PROPOSED`) vs `10.52m` (`CURRENT`). Total interest dropped from **`$10,054,783`** (`Kin=0.55% Cln=0.02% Int=99.44%`) to **`$186`** (`Kin=92.88% Cln=6.91% Int=0.21%`; clone cash `$6,143`, lifetime `$88,894`) — a **`54,058×` reduction**.
  - **Clones-on AFK (`afk_clones_on_probe`, clones active):** Keeps passive clones running while parked at Hub (`last_kinetic_time` ages out past 60s). Total interest dropped from **`$13,986,202`** (`Kin=0.40% Cln=0.73% Int=98.88%`; clone cash `$104,445`, lifetime `$14,396,912`) to **`$225`** (`Kin=17.03% Cln=82.92% Int=0.05%`; clone cash `$402,067`, lifetime `$484,857`) — a **`62,161×` reduction**, transparently distinguishing passive clone clears (`82.92%`) from active kinetic play (`17.03%`).
- **Active Dividend Value:** While actively playing T4/T5, `vault_dividend` contributes **`4.19%–4.70%`** of room-clear Cash cadence (`4.19%` `active_parkour`, `4.49%` `swarm_builder`, `4.70%` `risk_streak`, `4.28%` `hybrid_optimal`).
- **Accelerating Prestige Pacing (PROPOSED):** Subsequent ascensions are strictly faster than `Asc0→Asc1` for all 4 active archetypes:
  - `active_parkour`: `T4->T5=3.80m` | `Asc0->1=17.30m` | `Asc1->2=9.88m` | `Asc2->3=8.04m` | `T4/T5 div=4.19%`
  - `swarm_builder`: `T4->T5=3.27m` | `Asc0->1=21.20m` | `Asc1->2=13.55m` | `Asc2->3=10.35m` | `T4/T5 div=4.49%`
  - `risk_streak`: `T4->T5=4.05m` | `Asc0->1=18.25m` | `Asc1->2=10.95m` | `Asc2->3=8.98m` | `T4/T5 div=4.70%`
  - `hybrid_optimal`: `T4->T5=3.94m` | `Asc0->1=17.62m` | `Asc1->2=10.48m` | `Asc2->3=8.78m` | `T4/T5 div=4.28%`
- **Tier Pacing & Victory Lap (PROPOSED):** All 4 active archetypes unlock `T2` in **`3.0–5.1m`** (inside `2.5–5.5m`), spend **`3.27–4.05m`** in T4 before `T5`, unlock `T2–T5` in `Asc0`, complete `all_gem_pads` strictly **after** `T5` (`+0.4m` to `+0.6m` clearing T5 `Sun-Astrolabe` for `gem_crown_aura`), and enjoy a `2.9–3.3m` T5 victory lap before `Asc1`.
- **Archetype Spread (PROPOSED, exact stdout ratios):** `T5` unlock spread = **`18.32m / 14.10m = 1.30x`** (`<= 1.6x`); `Asc3` spread = **`45.10m / 35.22m = 1.28x`** (`<= 1.5x`). Every archetype finishes `all_gem_pads` **>2× faster** in `PROPOSED` than in `CURRENT`.

### Extended Late-Perk & Stage 4 Monument Check (`120 min, dt=1s, max_ascensions=10`)

| Archetype | Asc | Stars | `perk_golden` (`3★`) | `6★` Halo Spire | `10★+` Crown Aura | Perks Acquired |
|---|---:|---:|---:|---:|---:|---|
| `active_parkour` | 10 | `10★` | `68.90m` | `56.10m` | `77.83m` | 4 (`perk_dash,perk_shift,perk_relic_slot,perk_golden`) |
| `swarm_builder` | 10 | `10★` | `85.38m` | `70.42m` | `96.12m` | 4 (`perk_dash,perk_shift,perk_relic_slot,perk_golden`) |
| `risk_streak` | 10 | `10★` | `75.27m` | `61.30m` | `85.38m` | 4 (`perk_dash,perk_shift,perk_relic_slot,perk_golden`) |
| `hybrid_optimal` | 10 | `10★` | `72.58m` | `59.40m` | `81.95m` | 4 (`perk_dash,perk_shift,perk_relic_slot,perk_golden`) |

---

## 6. Backward-Compatible `SaveManager` Migration (`v2 → v3`)

Schema key bump: `ApexCloneTycoon_v2` → `ApexCloneTycoon_v3` (reads `v2` automatically if `v3` is absent, writes `v3` only).
*Note: `migrate_v2_to_v3` is verified against the standalone Python reference contract in `/tmp/qa_probes/test_economy_sim.py` pending Luau integration in `SaveManager.server.luau`.*

### `v3` Preserved & Initialized Fields

| Category | Fields |
|---|---|
| **Preserved verbatim (zero loss)** | `gems`, `crystals`, `spec`, `relics`, `equippedRelics`, `astralShards`, `totalShardsEarned`, `lifetimeCash`, `perks`, `unbankedHeat`, `unbankedRawCash`, `gemFrac`, `cloneGemFrac`, `worldSeed`, `discoveredBlocks`, `playerClearedBlocks`, `masteredTiers`, `roomClearCd`, `lastClearedRoomId`, `totalPlayerClears`, `bestStreak`, `ascensionCount`, `ts` |
| **Initialized on migration (if absent)** | `lastRoomClearTs` (server-authoritative kinetic dividend timestamp, initialized to `0.0`) |
| **Remapped / Refunded** | `owned` (`chamber_magnet_1 → chamber_pickup_aura`, `self_magnet → self_momentum_aura`, `vault_interest → vault_dividend`; `vault_tube_1/2/3` removed & refunded into `cash`) |

```python
import copy, math

LEGACY_PAD_REMAP = {
    "chamber_magnet_1": "chamber_pickup_aura",  # direct transform, no charge
    "self_magnet":      "self_momentum_aura",   # direct transform, no charge
    "vault_interest":   "vault_dividend",       # direct transform, no charge
}
LEGACY_PAD_REFUND = {
    "vault_tube_1": 35,
    "vault_tube_2": 4200,
    "vault_tube_3": 44000,
}

def _sanitize_nonneg_num(val, default=0.0):
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return default
    f = float(val)
    return f if math.isfinite(f) and f >= 0.0 else default

def _sanitize_nonneg_int(val, default=0):
    return int(math.floor(_sanitize_nonneg_num(val, float(default))))

def migrate_v2_to_v3(old):
    data = copy.deepcopy(old)
    if old.get("schemaVersion") == 3:
        data["cash"] = _sanitize_nonneg_num(data.get("cash", 0.0))
        data["gems"] = _sanitize_nonneg_num(data.get("gems", 0.0))
        data["lifetimeCash"] = _sanitize_nonneg_num(data.get("lifetimeCash", 0.0))
        data["ascensionCount"] = _sanitize_nonneg_int(data.get("ascensionCount", 0))
        data["astralShards"] = _sanitize_nonneg_int(data.get("astralShards", 0))
        data["totalShardsEarned"] = _sanitize_nonneg_int(data.get("totalShardsEarned", 0))
        data["lastRoomClearTs"] = _sanitize_nonneg_num(data.get("lastRoomClearTs", 0.0))
        return data
    data["schemaVersion"] = 3
    new_owned = {}
    refund = 0.0
    for pad_id, is_owned in old.get("owned", {}).items():
        if not is_owned:
            continue
        if pad_id in LEGACY_PAD_REMAP:
            new_owned[LEGACY_PAD_REMAP[pad_id]] = True
        elif pad_id in LEGACY_PAD_REFUND:
            r = _sanitize_nonneg_num(LEGACY_PAD_REFUND[pad_id])
            if math.isfinite(refund + r):
                refund += r
        else:
            new_owned[pad_id] = True
    data["owned"] = new_owned
    total_cash = _sanitize_nonneg_num(old.get("cash", 0.0)) + refund
    data["cash"] = total_cash if math.isfinite(total_cash) and total_cash >= 0.0 else 0.0
    data["gems"] = _sanitize_nonneg_num(old.get("gems", 0.0))
    data["lifetimeCash"] = _sanitize_nonneg_num(old.get("lifetimeCash", 0.0))
    data["ascensionCount"] = _sanitize_nonneg_int(old.get("ascensionCount", 0))
    data["astralShards"] = _sanitize_nonneg_int(old.get("astralShards", 0))
    data["totalShardsEarned"] = _sanitize_nonneg_int(old.get("totalShardsEarned", 0))
    data["lastRoomClearTs"] = _sanitize_nonneg_num(old.get("lastRoomClearTs", 0.0))
    return data
```

- **Idempotency:** Migrating a `v3` payload is a strict no-op (with finite non-negative guard).
- **Fairness:** Players who owned `vault_tube_1/2/3` receive up to `$48,235` Cash refund — enough to immediately buy `vault_relay_1` (`$600`) and `vault_relay_2` (`$18,000`) with `$29,635` left over.

---

## 7. Anti-Exploit & Guardrails

1. **Zero physics changes:** Do **not** modify `GameConfig.PHYSICS`, `MotionController.stepTick`, or `ApexCloneTycoon.rbxl`.
2. **Primary income strictly room clears:** Interest+drip `Int%` stays `< 1.0%` on both `afk_interest_probe` (`0.21%`) and `afk_clones_on_probe` (`0.05%`), and `<= 3.0%` across all active archetypes (`2.3%–3.0%` kinetic dividend share; `85.2%–88.8%` kinetic `Kin%` + `8.9%–11.8%` clone `Cln%`).
3. **Server-authoritative kinetic window:** `lastRoomClearTs` updated only on validated server room clears (never client remotes).
4. **Atomic streak/bank writes:** Update `unbankedHeat` and `unbankedRawCash` together on bank or Abyss death to prevent double-bank races.
5. **Non-negative, finite clamping:** Reject `NaN`/`Inf`/negative balances in `SaveManager` load, migration, and payout paths.
