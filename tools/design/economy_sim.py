#!/usr/bin/env python3
"""
Deterministic economy & progression simulator for Apex Clone Tycoon.

Compares:
  1. `current`    - verbatim baseline from GameConfig audit (34 pads)
  2. `redesigned` - balanced Gem curve, smoothed Ascension shard curve,
                    cleaned 32-pad tech tree (no dead magnet nodes; Apex gated
                    on launcher_t5), and kinetic-gated passive income caps.

Pure Python 3 stdlib only. Zero external dependencies.
Usage:
    python3 tools/design/economy_sim.py
    python3 tools/design/economy_sim.py --json
"""

from __future__ import annotations

import argparse
import json
import math
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class PadDef:
    pad_id: str
    branch: str
    currency: str  # "cash" or "gems"
    cost: float
    req_all: Tuple[str, ...] = ()
    req_any: Tuple[str, ...] = ()
    tier_hint: int = 1
    note: str = ""


@dataclass(frozen=True)
class EconomyConfig:
    name: str
    room_clear_cash: Tuple[float, ...]
    room_clear_gems: Tuple[float, ...]
    first_clear_cash_mult: float
    first_clear_gem_mult: float
    clone_clear_mult: float
    clone_gem_mult: float
    room_clear_cd_player: float
    room_clear_cd_clone: float
    combo_step: float
    combo_cap: float
    combo_window: float
    streak_per_grab: float
    streak_tier_bonus: float
    streak_boss_drop_heat_per_tier: float
    streak_cap: float
    streak_bank_factor: float
    streak_early_bank_factor: float  # applied when max_tier() <= 2
    streak_min_gem_heat: float
    tier_mastery_cash_mult: float
    tier_mastery_gem_mult: float
    ascend_min_lifetime: float
    ascend_min_player_clears: int
    ascend_min_tier_first: int
    shard_exponent: float
    shard_mult: float
    vault_tube_rates: Dict[str, float]
    vault_interest_rate_per_min: float
    vault_interest_cap_min: float
    vault_interest_cap_mult: float
    kinetic_window_sec: float  # 0.0 disables kinetic decay (baseline)
    idle_passive_mult: float   # passive rate multiplier when idle beyond window
    core_surge_interval: float
    storm_interval: float
    storm_duration: float
    pads: Tuple[PadDef, ...]


@dataclass(frozen=True)
class PlaystyleProfile:
    name: str
    description: str
    branch_weights: Dict[str, float]
    preferred_spec: str
    # Base player manual clear frequency multiplier (1.0 = normal active play)
    manual_clear_rate: float
    # Base average combo multiplier fraction of cap reached
    combo_utilization: float
    # Heat threshold at which player banks streak vs pushing higher
    bank_heat_threshold: float
    # Probability per minute of an abyss death while carrying unbanked heat
    abyss_death_prob_per_min: float
    # Quest completion rate multiplier
    quest_rate: float
    # Core Surge participation share (damage %)
    surge_participation: float
    # Whether the playstyle actively chases Storm bonuses
    storm_opportunism: float
    # Passive-only flag (determines manual actions / branch purchase behavior only;
    # Ascension eligibility is enforced purely by EconomyConfig mechanics)
    is_passive_only: bool = False


# ---------------------------------------------------------------------------
# Baseline (Current) Economy — verbatim audit constants (34 pads)
# ---------------------------------------------------------------------------

CURRENT_PADS: Tuple[PadDef, ...] = (
    # Branch 1: Clones (14 pads)
    PadDef("chamber_unlock", "clones", "cash", 0, (), (), 1),
    PadDef("chamber_cap_1", "clones", "cash", 180, ("chamber_unlock",), (), 1),
    PadDef("chamber_rate_1", "clones", "cash", 650, ("chamber_cap_1",), (), 1),
    PadDef("chamber_tier_dash", "clones", "cash", 950, ("chamber_cap_1",), (), 2),
    PadDef("chamber_echo_link", "clones", "cash", 2400, ("chamber_rate_1",), (), 2),
    PadDef("chamber_life_1", "clones", "cash", 2100, ("chamber_rate_1",), (), 2),
    PadDef("chamber_magnet_1", "clones", "cash", 3200, ("chamber_life_1",), (), 2, "dead magnet node"),
    PadDef("chamber_tier_leap", "clones", "cash", 7800, ("chamber_tier_dash",), (), 3),
    PadDef("chamber_cap_2", "clones", "cash", 11500, ("chamber_tier_leap",), (), 3),
    PadDef("chamber_speed_1", "clones", "cash", 16500, ("chamber_cap_2",), (), 3),
    PadDef("chamber_tier_grap", "clones", "cash", 36000, ("chamber_tier_leap",), (), 4),
    PadDef("chamber_tier_apex", "clones", "gems", 85, ("chamber_tier_grap",), (), 5),
    PadDef("chamber_cap_3", "clones", "gems", 135, ("chamber_tier_apex",), (), 5),
    PadDef("chamber_overclock", "clones", "gems", 185, ("chamber_cap_3",), (), 5),
    # Branch 2: Acrobat (9 pads)
    PadDef("self_dash", "acrobat", "cash", 220, (), (), 1),
    PadDef("self_speed", "acrobat", "cash", 460, ("self_dash",), (), 1),
    PadDef("self_dash_cd", "acrobat", "cash", 1350, ("self_speed",), (), 2),
    PadDef("self_magnet", "acrobat", "cash", 2600, ("self_speed",), (), 2, "dead magnet node"),
    PadDef("self_leap", "acrobat", "cash", 3900, ("self_dash_cd",), (), 3),
    PadDef("self_combo", "acrobat", "cash", 7800, ("self_leap",), (), 3),
    PadDef("self_air_boost", "acrobat", "cash", 13500, ("self_combo",), (), 3),
    PadDef("self_grapple", "acrobat", "cash", 21500, ("self_leap",), (), 4),
    PadDef("self_tether", "acrobat", "cash", 72000, ("self_grapple",), (), 4),
    # Branch 3: Launchers (4 pads, reqAny)
    PadDef("launcher_t2", "launchers", "cash", 1400, (), ("chamber_tier_dash", "self_dash"), 2),
    PadDef("launcher_t3", "launchers", "cash", 12500, ("launcher_t2",), ("chamber_tier_leap", "self_leap"), 3),
    PadDef("launcher_t4", "launchers", "cash", 52000, ("launcher_t3",), ("chamber_tier_grap", "self_grapple"), 4),
    PadDef("launcher_t5", "launchers", "gems", 115, ("launcher_t4",), (), 5),
    # Branch 4: Industry & Vault (7 pads)
    PadDef("vault_tube_1", "vault", "cash", 35, (), (), 1),
    PadDef("vault_scout", "vault", "cash", 420, ("vault_tube_1",), (), 1),
    PadDef("vault_tube_2", "vault", "cash", 4200, ("vault_scout",), (), 2),
    PadDef("vault_interest", "vault", "cash", 14000, ("vault_tube_2",), (), 3),
    PadDef("vault_tube_3", "vault", "cash", 44000, ("vault_interest",), (), 4),
    PadDef("gem_refiner", "vault", "cash", 46000, ("vault_interest",), (), 4),
    PadDef("gem_crown_aura", "vault", "gems", 240, ("gem_refiner",), (), 5),
)

CURRENT_ECONOMY = EconomyConfig(
    name="current",
    room_clear_cash=(60, 240, 960, 3800, 14000),
    room_clear_gems=(0, 1, 3, 7, 16),
    first_clear_cash_mult=2.2,
    first_clear_gem_mult=1.5,
    clone_clear_mult=0.25,
    clone_gem_mult=0.20,
    room_clear_cd_player=20.0,
    room_clear_cd_clone=28.0,
    combo_step=0.125,
    combo_cap=0.75,
    combo_window=22.0,
    streak_per_grab=0.25,
    streak_tier_bonus=0.25,
    streak_boss_drop_heat_per_tier=0.01,
    streak_cap=4.0,
    streak_bank_factor=0.65,
    streak_early_bank_factor=0.65,
    streak_min_gem_heat=0.9,
    tier_mastery_cash_mult=3.0,
    tier_mastery_gem_mult=2.0,
    ascend_min_lifetime=100000.0,
    ascend_min_player_clears=0,
    ascend_min_tier_first=1,
    shard_exponent=0.50,
    shard_mult=0.50,
    vault_tube_rates={"vault_tube_1": 4.0, "vault_tube_2": 32.0, "vault_tube_3": 160.0},
    vault_interest_rate_per_min=0.05,
    vault_interest_cap_min=2500.0,
    vault_interest_cap_mult=1.5,
    kinetic_window_sec=0.0,
    idle_passive_mult=1.0,
    core_surge_interval=150.0,
    storm_interval=135.0,
    storm_duration=70.0,
    pads=CURRENT_PADS,
)


# ---------------------------------------------------------------------------
# Redesigned Economy — 32 purposeful pads (13+8+4+7), spaced T4->T5,
# Apex gated on launcher_t5, smoothed Ascensions, kinetic-gated passive caps
# ---------------------------------------------------------------------------

REDESIGNED_PADS: Tuple[PadDef, ...] = (
    # Branch 1: Clones (13 pads — repurposed chamber_magnet_1, merged echo_link into chamber_sync, cut chamber_speed_1)
    PadDef("chamber_unlock", "clones", "cash", 0, (), (), 1),
    PadDef("chamber_cap_1", "clones", "cash", 150, ("chamber_unlock",), (), 1),
    PadDef("chamber_rate_1", "clones", "cash", 560, ("chamber_cap_1",), (), 1),
    PadDef("chamber_tier_dash", "clones", "cash", 880, ("chamber_cap_1",), (), 2),
    PadDef("chamber_life_1", "clones", "cash", 1850, ("chamber_rate_1",), (), 2),
    PadDef("chamber_sync", "clones", "cash", 2700, ("chamber_rate_1",), (), 2, "merged echo_link + cd"),
    PadDef("chamber_scavenger", "clones", "cash", 3200, ("chamber_life_1",), (), 2, "repurposed chamber_magnet_1"),
    PadDef("chamber_tier_leap", "clones", "cash", 6800, ("chamber_tier_dash",), (), 3),
    PadDef("chamber_cap_2", "clones", "cash", 10200, ("chamber_tier_leap",), (), 3),
    PadDef("chamber_tier_grap", "clones", "cash", 32000, ("chamber_tier_leap",), (), 4),
    PadDef("chamber_tier_apex", "clones", "gems", 80, ("chamber_tier_grap", "launcher_t5"), (), 5, "gated on launcher_t5"),
    PadDef("chamber_cap_3", "clones", "gems", 85, ("chamber_tier_apex",), (), 5),
    PadDef("chamber_overclock", "clones", "gems", 95, ("chamber_cap_3",), (), 5),
    # Branch 2: Acrobat (8 pads — repurposed self_magnet into self_flow, cut self_air_boost)
    PadDef("self_dash", "acrobat", "cash", 180, (), (), 1),
    PadDef("self_speed", "acrobat", "cash", 420, ("self_dash",), (), 1),
    PadDef("self_dash_cd", "acrobat", "cash", 1200, ("self_speed",), (), 2),
    PadDef("self_flow", "acrobat", "cash", 2400, ("self_speed",), (), 2, "repurposed self_magnet"),
    PadDef("self_leap", "acrobat", "cash", 3600, ("self_dash_cd",), (), 3),
    PadDef("self_combo", "acrobat", "cash", 7200, ("self_leap",), (), 3),
    PadDef("self_grapple", "acrobat", "cash", 19500, ("self_leap",), (), 4),
    PadDef("self_tether", "acrobat", "cash", 58000, ("self_grapple",), (), 4),
    # Branch 3: Launchers (4 pads, reqAny preserved)
    PadDef("launcher_t2", "launchers", "cash", 1250, (), ("chamber_tier_dash", "self_dash"), 2),
    PadDef("launcher_t3", "launchers", "cash", 10500, ("launcher_t2",), ("chamber_tier_leap", "self_leap"), 3),
    PadDef("launcher_t4", "launchers", "cash", 24000, ("launcher_t3",), ("chamber_tier_grap", "self_grapple"), 4),
    PadDef("launcher_t5", "launchers", "gems", 180, ("launcher_t4",), (), 5),
    # Branch 4: Industry & Vault (7 pads — compact, kinetic-gated passive caps)
    PadDef("vault_tube_1", "vault", "cash", 35, (), (), 1),
    PadDef("vault_scout", "vault", "cash", 380, ("vault_tube_1",), (), 1),
    PadDef("vault_tube_2", "vault", "cash", 3600, ("vault_scout",), (), 2),
    PadDef("vault_interest", "vault", "cash", 12500, ("vault_tube_2",), (), 3),
    PadDef("vault_tube_3", "vault", "cash", 38000, ("vault_interest",), (), 4),
    PadDef("gem_refiner", "vault", "cash", 38000, ("vault_interest",), (), 4),
    PadDef("gem_crown_aura", "vault", "gems", 115, ("gem_refiner",), (), 5),
)

REDESIGNED_ECONOMY = EconomyConfig(
    name="redesigned",
    room_clear_cash=(75, 280, 1050, 4100, 15000),
    room_clear_gems=(0, 1, 2, 4, 14),
    first_clear_cash_mult=2.2,
    first_clear_gem_mult=1.25,
    clone_clear_mult=0.68,
    clone_gem_mult=0.25,
    room_clear_cd_player=20.0,
    room_clear_cd_clone=22.0,
    combo_step=0.125,
    combo_cap=0.75,
    combo_window=22.0,
    streak_per_grab=0.25,
    streak_tier_bonus=0.25,
    streak_boss_drop_heat_per_tier=0.01,
    streak_cap=4.0,
    streak_bank_factor=0.45,
    streak_early_bank_factor=0.32,
    streak_min_gem_heat=0.80,
    tier_mastery_cash_mult=3.0,
    tier_mastery_gem_mult=2.0,
    ascend_min_lifetime=500000.0,
    ascend_min_player_clears=12,
    ascend_min_tier_first=5,
    shard_exponent=0.85,
    shard_mult=0.45,
    vault_tube_rates={"vault_tube_1": 4.0, "vault_tube_2": 26.0, "vault_tube_3": 115.0},
    vault_interest_rate_per_min=0.04,
    vault_interest_cap_min=2000.0,
    vault_interest_cap_mult=1.25,
    kinetic_window_sec=90.0,
    idle_passive_mult=0.20,
    core_surge_interval=150.0,
    storm_interval=135.0,
    storm_duration=70.0,
    pads=REDESIGNED_PADS,
)


PLAYSTYLES: Tuple[PlaystyleProfile, ...] = (
    PlaystyleProfile(
        name="active_parkour",
        description="Prioritizes Acrobat movement, manual room clears, high combo, fewer clones.",
        branch_weights={"acrobat": 1.65, "launchers": 1.45, "clones": 0.70, "vault": 0.85},
        preferred_spec="sprinter",
        manual_clear_rate=1.28,
        combo_utilization=0.92,
        bank_heat_threshold=1.35,
        abyss_death_prob_per_min=0.04,
        quest_rate=1.05,
        surge_participation=0.35,
        storm_opportunism=0.60,
    ),
    PlaystyleProfile(
        name="swarm_investor",
        description="Prioritizes Clones, harvester spec, vault/tube support, moderate manual clears.",
        branch_weights={"clones": 1.70, "vault": 1.50, "launchers": 1.35, "acrobat": 0.65},
        preferred_spec="harvester",
        manual_clear_rate=0.82,
        combo_utilization=0.62,
        bank_heat_threshold=1.00,
        abyss_death_prob_per_min=0.02,
        quest_rate=0.95,
        surge_participation=0.30,
        storm_opportunism=0.50,
    ),
    PlaystyleProfile(
        name="streak_risk",
        description="Pushes high-heat unbanked runs, hunter spec, Core Surge/Storm opportunism, occasional abyss loss.",
        branch_weights={"acrobat": 1.30, "launchers": 1.45, "clones": 1.05, "vault": 1.15},
        preferred_spec="hunter",
        manual_clear_rate=1.08,
        combo_utilization=0.85,
        bank_heat_threshold=2.60,
        abyss_death_prob_per_min=0.085,
        quest_rate=1.10,
        surge_participation=0.45,
        storm_opportunism=0.95,
    ),
    PlaystyleProfile(
        name="hybrid",
        description="Balanced Acrobat + Clones + Events/Quests + strategic streak banking.",
        branch_weights={"acrobat": 1.25, "clones": 1.25, "launchers": 1.50, "vault": 1.15},
        preferred_spec="balanced",
        manual_clear_rate=1.08,
        combo_utilization=0.82,
        bank_heat_threshold=1.65,
        abyss_death_prob_per_min=0.035,
        quest_rate=1.20,
        surge_participation=0.40,
        storm_opportunism=0.75,
    ),
)

PASSIVE_ONLY_PROFILE = PlaystyleProfile(
    name="passive_afk",
    description="AFK control case: buys only vault tubes/interest and basic clones, zero manual room clears.",
    branch_weights={"vault": 2.0, "clones": 0.4, "launchers": 0.0, "acrobat": 0.0},
    preferred_spec="harvester",
    manual_clear_rate=0.0,
    combo_utilization=0.0,
    bank_heat_threshold=0.0,
    abyss_death_prob_per_min=0.0,
    quest_rate=0.0,
    surge_participation=0.0,
    storm_opportunism=0.0,
    is_passive_only=True,
)


# ---------------------------------------------------------------------------
# Simulation State & Logic
# ---------------------------------------------------------------------------

def total_shards_for_lifetime(cfg: EconomyConfig, lifetime_cash: float) -> int:
    if lifetime_cash < cfg.ascend_min_lifetime:
        return 0
    return int(math.floor((lifetime_cash / cfg.ascend_min_lifetime) ** cfg.shard_exponent))


def compute_shard_thresholds(cfg: EconomyConfig, max_shards: int = 8) -> List[Dict[str, int]]:
    """Compute exact minimum lifetimeCash thresholds for total shards 1..max_shards."""
    rows: List[Dict[str, int]] = []
    for n in range(1, max_shards + 1):
        threshold = int(round(cfg.ascend_min_lifetime * (n ** (1.0 / cfg.shard_exponent))))
        rows.append({"shards": n, "lifetime_cash": threshold})
    return rows


def compute_base_stage(owned: set) -> int:
    """Multi-Stage Base Evolution Stages 0..5."""
    n = len(owned)
    if "launcher_t5" in owned and "chamber_tier_apex" in owned:
        return 5
    if "launcher_t4" in owned and n >= 18:
        return 4
    if "launcher_t3" in owned and n >= 12:
        return 3
    if "launcher_t2" in owned and n >= 7:
        return 2
    if "chamber_unlock" in owned and ("vault_tube_1" in owned or "self_dash" in owned) and n >= 3:
        return 1
    return 0


def simulate_run(
    cfg: EconomyConfig,
    profile: PlaystyleProfile,
    seed: int = 42,
    max_minutes: int = 240,
    dt_sec: float = 15.0,
    enable_ascensions: bool = True,
) -> Dict:
    rng = random.Random(seed)

    cash = 0.0
    gems = 0.0
    lifetime_cash = 0.0
    total_shards_earned = 0
    astral_shards = 0
    ascension_count = 0
    player_clears_this_run = 0
    last_manual_clear_sec = -9999.0
    perks: set = set()
    owned: set = set()
    first_clears_used: Dict[int, int] = {t: 0 for t in range(1, 6)}
    mastered_tiers: set = set()
    room_counts = {1: 6, 2: 7, 3: 7, 4: 7, 5: 6}

    unbanked_heat = 0.0
    unbanked_raw_cash = 0.0
    gem_frac = 0.0
    clone_gem_frac = 0.0

    # Income breakdown (lifetime)
    inc_active_clears = 0.0
    inc_clone_clears = 0.0
    inc_streak = 0.0
    inc_events_quests = 0.0
    inc_passive = 0.0

    milestones: Dict[str, Optional[float]] = {
        "launcher_t2": None,
        "launcher_t3": None,
        "launcher_t4": None,
        "launcher_t5": None,
        "chamber_tier_apex": None,
        "gem_crown_aura": None,
        "ascension_1": None,
        "ascension_2": None,
        "ascension_3": None,
        "t5_mastery": None,
        "stage_1": None,
        "stage_2": None,
        "stage_3": None,
        "stage_4": None,
        "stage_5": None,
    }
    unlock_times: List[float] = [0.0]
    gem_wait_minutes = 0.0
    abyss_deaths = 0
    current_stage = 0
    last_surge_t = 0.0
    last_storm_t = 0.0
    storm_active_until = 0.0
    storm_type = "none"
    quest_timer = 0.0
    relics: set = set()
    relic_pool = ["wind_feather", "sun_lens", "clock_gear", "magnet_core", "gilded_compass", "phoenix_coil"]
    last_phoenix_save_t = -999.0

    def max_tier() -> int:
        if "launcher_t5" in owned:
            return 5
        if "launcher_t4" in owned:
            return 4
        if "launcher_t3" in owned:
            return 3
        if "launcher_t2" in owned:
            return 2
        return 1

    def clone_cap() -> int:
        if "chamber_unlock" not in owned:
            return 0
        if "chamber_cap_3" in owned:
            return 8
        if "chamber_cap_2" in owned:
            return 5
        if "chamber_cap_1" in owned:
            return 3
        return 1

    def clone_tier() -> int:
        if "chamber_tier_apex" in owned:
            return 5
        if "chamber_tier_grap" in owned:
            return 4
        if "chamber_tier_leap" in owned:
            return 3
        if "chamber_tier_dash" in owned:
            return 2
        return 1

    def is_eligible(p: PadDef) -> bool:
        if p.pad_id in owned:
            return False
        if not all(r in owned for r in p.req_all):
            return False
        if p.req_any and not any(r in owned for r in p.req_any):
            return False
        return True

    def add_gems(raw: float) -> float:
        nonlocal gems, gem_frac
        mult = 1.0
        if "gem_refiner" in owned:
            mult += 0.30
        if "sun_lens" in relics:
            mult += 0.25
        if "perk_golden" in perks:
            mult += 0.50
        if "gem_crown_aura" in owned:
            mult *= 1.45
        val = raw * mult + gem_frac
        whole = math.floor(val)
        gem_frac = val - whole
        gems += whole
        return whole

    def add_cash(raw: float, bucket: str) -> float:
        nonlocal cash, lifetime_cash
        nonlocal inc_active_clears, inc_clone_clears, inc_streak, inc_events_quests, inc_passive
        crown = 1.45 if "gem_crown_aura" in owned else 1.0
        shard_m = 1.0 + total_shards_earned * cfg.shard_mult
        gain = raw * crown * shard_m
        cash += gain
        lifetime_cash += gain
        if bucket == "active":
            inc_active_clears += gain
        elif bucket == "clone":
            inc_clone_clears += gain
        elif bucket == "streak":
            inc_streak += gain
        elif bucket == "events":
            inc_events_quests += gain
        elif bucket == "passive":
            inc_passive += gain
        return gain

    def try_buy_pads(t_min: float) -> None:
        nonlocal cash, gems, current_stage
        bought = True
        while bought:
            bought = False
            elig = [p for p in cfg.pads if is_eligible(p)]
            if profile.is_passive_only:
                elig = [p for p in elig if p.branch in ("vault", "clones") and p.cost <= 15000]
            affordable = [
                p for p in elig
                if (p.currency == "cash" and cash >= p.cost) or (p.currency == "gems" and gems >= p.cost)
            ]
            if not affordable:
                break

            def score(p: PadDef) -> float:
                w = profile.branch_weights.get(p.branch, 1.0)
                if p.pad_id.startswith("launcher_"):
                    w *= 1.65
                if p.pad_id in ("chamber_unlock", "vault_tube_1", "self_dash"):
                    w *= 2.0
                return w / max(1.0, p.cost if p.currency == "cash" else p.cost * 150.0)

            pick = max(affordable, key=score)
            if pick.currency == "cash":
                cash -= pick.cost
            else:
                gems -= pick.cost
            owned.add(pick.pad_id)
            unlock_times.append(t_min)
            if pick.pad_id in milestones and milestones[pick.pad_id] is None:
                milestones[pick.pad_id] = round(t_min, 2)
            st = compute_base_stage(owned)
            if st > current_stage:
                for s in range(current_stage + 1, st + 1):
                    key = f"stage_{s}"
                    if milestones[key] is None:
                        milestones[key] = round(t_min, 2)
                current_stage = st
            bought = True

    def try_ascend(t_min: float) -> None:
        nonlocal ascension_count, total_shards_earned, astral_shards, cash, gems
        nonlocal owned, first_clears_used, mastered_tiers, unbanked_heat, unbanked_raw_cash
        nonlocal current_stage, player_clears_this_run
        # Anti-exploit check is enforced purely by config mechanics (NOT by profile flags)
        if player_clears_this_run < cfg.ascend_min_player_clears:
            return
        possible = total_shards_for_lifetime(cfg, lifetime_cash)
        pending = possible - total_shards_earned
        if pending <= 0 or ascension_count >= 3:
            return
        should = False
        if ascension_count == 0 and pending >= 1 and max_tier() >= cfg.ascend_min_tier_first:
            should = True
        elif ascension_count == 1 and pending >= 2:
            should = True
        elif ascension_count == 2 and pending >= 2:
            should = True
        if not should:
            return
        ascension_count += 1
        total_shards_earned += pending
        astral_shards += pending
        perk_order = [("perk_dash", 1), ("perk_relic_slot", 2), ("perk_shift", 2), ("perk_golden", 3)]
        for pid, pcost in perk_order:
            if pid not in perks and astral_shards >= pcost:
                astral_shards -= pcost
                perks.add(pid)
        key = f"ascension_{ascension_count}"
        if milestones[key] is None:
            milestones[key] = round(t_min, 2)
        cash = 0.0
        gems = 0.0
        owned = {"self_dash"} if "perk_dash" in perks else set()
        first_clears_used = {t: 0 for t in range(1, 6)}
        mastered_tiers = set()
        unbanked_heat = 0.0
        unbanked_raw_cash = 0.0
        player_clears_this_run = 0
        current_stage = compute_base_stage(owned)
        unlock_times.append(t_min)

    steps = int((max_minutes * 60.0) / dt_sec)
    for step in range(1, steps + 1):
        t_sec = step * dt_sec
        t_min = t_sec / 60.0
        tier = max_tier()
        t_idx = tier - 1

        # Storm schedule
        if t_sec - last_storm_t >= cfg.storm_interval:
            last_storm_t = t_sec
            storm_active_until = t_sec + cfg.storm_duration
            storm_type = rng.choice(["cash_low", "gem_high", "low_grav", "tailwind"])
        storm_on = t_sec <= storm_active_until
        storm_cash_m = 1.0
        storm_gem_m = 1.0
        if storm_on and profile.storm_opportunism > 0:
            if storm_type == "cash_low" and tier <= 3:
                storm_cash_m = 1.0 + (1.0 * profile.storm_opportunism)
            elif storm_type == "gem_high" and tier >= 3:
                storm_gem_m = 1.0 + (1.0 * profile.storm_opportunism)
            elif storm_type == "low_grav":
                storm_cash_m = 1.0 + (0.25 * profile.storm_opportunism)
                storm_gem_m = 1.0 + (0.25 * profile.storm_opportunism)
            elif storm_type == "tailwind":
                storm_cash_m = 1.0 + (0.20 * profile.storm_opportunism)

        # Spec modifiers
        spec = profile.preferred_spec
        spec_payout = 1.25 if spec == "harvester" else (1.05 if spec == "hunter" else 1.0)
        spec_gem = 1.45 if spec == "hunter" else 1.0
        spec_speed = 1.25 if spec == "sprinter" else (1.10 if spec == "hunter" else (0.90 if spec == "harvester" else 1.0))

        # 1) Manual player room clears (ClearPad_)
        if profile.manual_clear_rate > 0:
            speed_m = 1.0
            if "self_speed" in owned:
                speed_m *= 1.22
            if "self_dash" in owned:
                speed_m *= 1.15
            if "self_dash_cd" in owned:
                speed_m *= 1.12
            if "self_leap" in owned:
                speed_m *= 1.12
            if "self_grapple" in owned:
                speed_m *= 1.15
            if "self_tether" in owned:
                speed_m *= 1.10
            if "wind_feather" in relics:
                speed_m *= 1.15  # matches GameConfig.RELICS.wind_feather (+15% speed)
            if "self_air_boost" in owned:  # legacy current-only
                speed_m *= 1.06

            eff_clears_per_min = min(3.0, 1.35 * profile.manual_clear_rate * math.sqrt(speed_m * spec_speed))
            expected_clears = eff_clears_per_min * (dt_sec / 60.0)
            n_clears = int(expected_clears) + (1 if rng.random() < (expected_clears % 1.0) else 0)

            combo_bonus = cfg.combo_cap + (0.30 if "self_combo" in owned else 0.0)
            combo_mult = 1.0 + combo_bonus * profile.combo_utilization

            for _ in range(n_clears):
                player_clears_this_run += 1
                last_manual_clear_sec = t_sec
                is_first = first_clears_used[tier] < room_counts[tier]
                base_c = cfg.room_clear_cash[t_idx]
                base_g = cfg.room_clear_gems[t_idx]
                if is_first:
                    first_clears_used[tier] += 1
                    c_pay = base_c * cfg.first_clear_cash_mult
                    g_pay = base_g * cfg.first_clear_gem_mult + (1.0 if "perk_golden" in perks else 0.0)
                    if "vault_scout" in owned:
                        c_pay *= 1.35
                    if "gilded_compass" in relics:
                        c_pay *= 1.35
                    if first_clears_used[tier] >= room_counts[tier] and tier not in mastered_tiers:
                        mastered_tiers.add(tier)
                        c_pay += base_c * cfg.tier_mastery_cash_mult
                        g_pay += max(2.0, base_g * cfg.tier_mastery_gem_mult)
                        if tier == 5 and milestones["t5_mastery"] is None:
                            milestones["t5_mastery"] = round(t_min, 2)
                else:
                    c_pay = base_c
                    g_pay = base_g

                c_pay *= combo_mult * storm_cash_m
                g_pay *= spec_gem * storm_gem_m
                add_cash(c_pay, "active")
                add_gems(g_pay)
                heat_gain = cfg.streak_per_grab + (tier - 1) * 0.08
                if "chamber_sync" in owned and clone_cap() > 0:
                    heat_gain += 0.10
                elif "chamber_echo_link" in owned and clone_cap() > 0:  # legacy current-only
                    heat_gain += 0.05
                unbanked_heat = min(cfg.streak_cap, unbanked_heat + heat_gain)
                unbanked_raw_cash += c_pay

            # Abyss death check while holding heat
            if unbanked_heat > 0.25 and rng.random() < profile.abyss_death_prob_per_min * (dt_sec / 60.0):
                if "phoenix_coil" in relics and (t_sec - last_phoenix_save_t >= 75.0):
                    last_phoenix_save_t = t_sec
                else:
                    unbanked_heat *= 0.5
                    unbanked_raw_cash *= 0.5
                    abyss_deaths += 1

            # Streak banking check
            if unbanked_heat >= profile.bank_heat_threshold:
                bonus_mult = 1.0 + min(cfg.streak_cap, unbanked_heat)
                base_bank = cfg.streak_early_bank_factor if tier <= 2 else cfg.streak_bank_factor
                bank_eff = base_bank + (0.10 if "self_flow" in owned else 0.0)
                if "gilded_compass" in relics:
                    bank_eff *= 1.25
                bank_cash = unbanked_raw_cash * (bonus_mult - 1.0) * bank_eff
                add_cash(bank_cash, "streak")
                if unbanked_heat >= cfg.streak_min_gem_heat:
                    add_gems(unbanked_heat * 0.75)
                unbanked_heat = 0.0
                unbanked_raw_cash = 0.0

        # 2) Clone room clears
        cc = clone_cap()
        if cc > 0:
            ct = min(tier, clone_tier())
            ct_idx = ct - 1
            cd_m = 1.0
            if "chamber_sync" in owned:
                cd_m *= 0.85
            if "chamber_overclock" in owned:
                cd_m *= 0.75
            if "clock_gear" in relics:
                cd_m *= 0.82  # matches GameConfig.RELICS.clock_gear (-18% clone spawn CD)
            clones_per_min = cc * (60.0 / max(10.0, cfg.room_clear_cd_clone * cd_m)) * 0.65
            c_raw = cfg.room_clear_cash[ct_idx] * cfg.clone_clear_mult * spec_payout * clones_per_min * (dt_sec / 60.0)
            if "chamber_scavenger" in owned:
                c_raw *= 1.25
            add_cash(c_raw, "clone")
            g_raw = cfg.room_clear_gems[ct_idx] * cfg.clone_gem_mult * spec_gem * clones_per_min * (dt_sec / 60.0)
            clone_gem_frac += g_raw
            if clone_gem_frac >= 1.0:
                w = math.floor(clone_gem_frac)
                clone_gem_frac -= w
                add_gems(w)

        # 3) Passive vault tubes & interest (kinetic-gated in redesigned)
        if cfg.kinetic_window_sec > 0.0:
            is_kinetically_active = (t_sec - last_manual_clear_sec) <= cfg.kinetic_window_sec
            passive_mult = 1.0 if is_kinetically_active else cfg.idle_passive_mult
        else:
            passive_mult = 1.0
        tube_rate = sum(rate for pid, rate in cfg.vault_tube_rates.items() if pid in owned)
        if tube_rate > 0:
            add_cash(tube_rate * dt_sec * passive_mult, "passive")
        if "vault_interest" in owned:
            cap = max(cfg.vault_interest_cap_min, cfg.vault_interest_cap_mult * cfg.room_clear_cash[t_idx])
            interest_base = min(cash, cap)
            add_cash(interest_base * cfg.vault_interest_rate_per_min * (dt_sec / 60.0) * passive_mult, "passive")

        # 4) Events (Core Surge) & Rolling Quests
        if profile.surge_participation > 0 or profile.quest_rate > 0:
            if profile.surge_participation > 0 and t_sec - last_surge_t >= cfg.core_surge_interval:
                last_surge_t = t_sec
                cash_pool = 3.0 * cfg.room_clear_cash[t_idx]
                gem_pool = max(3.0, 2.0 * cfg.room_clear_gems[t_idx])
                share = profile.surge_participation
                add_cash(cash_pool * share, "events")
                add_gems(gem_pool * share)
                if share >= 0.25 and len(relics) < len(relic_pool) and rng.random() < 0.45:
                    relics.add(rng.choice(relic_pool))
                elif share >= 0.25:
                    add_gems(3.0)
            if profile.quest_rate > 0:
                quest_timer += dt_sec
                if quest_timer >= (165.0 / max(0.25, profile.quest_rate)):
                    quest_timer = 0.0
                    q_cash = cfg.room_clear_cash[t_idx] * rng.uniform(1.8, 3.2)
                    if "perk_shift" in perks:
                        q_cash *= 1.15
                    q_gem = max(1.0, cfg.room_clear_gems[t_idx] * rng.uniform(1.0, 1.8))
                    add_cash(q_cash, "events")
                    add_gems(q_gem)

        # Gem-wall diagnostic
        elig_now = [p for p in cfg.pads if is_eligible(p)]
        if elig_now and not profile.is_passive_only:
            cash_elig = [p for p in elig_now if p.currency == "cash"]
            gem_elig = [p for p in elig_now if p.currency == "gems"]
            if gem_elig and all(gems < p.cost for p in gem_elig):
                if not cash_elig or all(cash >= p.cost for p in cash_elig):
                    gem_wait_minutes += dt_sec / 60.0

        try_buy_pads(t_min)
        if enable_ascensions:
            try_ascend(t_min)

    gaps = [unlock_times[i] - unlock_times[i - 1] for i in range(1, len(unlock_times))]
    longest_gap = max(gaps) if gaps else float(max_minutes)

    total_inc = inc_active_clears + inc_clone_clears + inc_streak + inc_events_quests + inc_passive
    active_derived_share = (
        (inc_active_clears + inc_streak + inc_events_quests) / total_inc if total_inc > 0 else 0.0
    )
    passive_share = inc_passive / total_inc if total_inc > 0 else 0.0

    return {
        "economy": cfg.name,
        "playstyle": profile.name,
        "enable_ascensions": enable_ascensions,
        "milestones": milestones,
        "lifetime_cash": round(lifetime_cash),
        "total_shards_earned": total_shards_earned,
        "ascension_count": ascension_count,
        "pads_owned_end": len(owned),
        "longest_unlock_gap_min": round(longest_gap, 1),
        "gem_wait_min": round(gem_wait_minutes, 1),
        "abyss_deaths": abyss_deaths,
        "income_shares": {
            "active_clears_pct": round(100.0 * inc_active_clears / max(1.0, total_inc), 1),
            "clone_clears_pct": round(100.0 * inc_clone_clears / max(1.0, total_inc), 1),
            "streak_pct": round(100.0 * inc_streak / max(1.0, total_inc), 1),
            "events_quests_pct": round(100.0 * inc_events_quests / max(1.0, total_inc), 1),
            "passive_pct": round(100.0 * passive_share, 1),
            "active_derived_total_pct": round(100.0 * active_derived_share, 1),
        },
    }


def summarize_economy(cfg: EconomyConfig, seed: int = 42, max_minutes: int = 240) -> Dict:
    single_runs = [
        simulate_run(cfg, p, seed=seed, max_minutes=max_minutes, enable_ascensions=False)
        for p in PLAYSTYLES
    ]
    asc_runs = [
        simulate_run(cfg, p, seed=seed, max_minutes=max_minutes, enable_ascensions=True)
        for p in PLAYSTYLES
    ]
    passive_run = simulate_run(cfg, PASSIVE_ONLY_PROFILE, seed=seed, max_minutes=max_minutes, enable_ascensions=True)

    a1_times = [r["milestones"]["ascension_1"] for r in asc_runs if r["milestones"]["ascension_1"] is not None]
    t5_single_times = [r["milestones"]["launcher_t5"] for r in single_runs if r["milestones"]["launcher_t5"] is not None]
    t5_asc_times = [r["milestones"]["launcher_t5"] for r in asc_runs if r["milestones"]["launcher_t5"] is not None]

    a1_spread = round(max(a1_times) / min(a1_times), 2) if len(a1_times) >= 2 else None
    t5_single_spread = round(max(t5_single_times) / min(t5_single_times), 2) if len(t5_single_times) >= 2 else None
    t5_asc_spread = round(max(t5_asc_times) / min(t5_asc_times), 2) if len(t5_asc_times) >= 2 else None

    shard_thresholds = compute_shard_thresholds(cfg, max_shards=8)

    return {
        "economy": cfg.name,
        "pad_count": len(cfg.pads),
        "branch_counts": {
            b: sum(1 for p in cfg.pads if p.branch == b)
            for b in ("clones", "acrobat", "launchers", "vault")
        },
        "t5_gem_wall_total": int(sum(p.cost for p in cfg.pads if p.currency == "gems")),
        "shard_thresholds": shard_thresholds,
        "shard_8_lifetime_cash": shard_thresholds[-1]["lifetime_cash"],
        "a1_playstyle_spread": a1_spread,
        "t5_single_playstyle_spread": t5_single_spread,
        "t5_playstyle_spread": t5_asc_spread,
        "single_runs": single_runs,
        "runs": asc_runs,
        "passive_afk_control": passive_run,
    }


def fmt_min(val: Optional[float]) -> str:
    return f"{val:.1f}m" if val is not None else ">240m"


def fmt_spread(val: Optional[float]) -> str:
    return f"{val:.2f}x" if val is not None else "n/a"


def fmt_delta(a: Optional[float], b: Optional[float]) -> str:
    if a is None or b is None:
        return "n/a"
    return f"{(b - a):.1f}m"


def print_report(cur: Dict, red: Dict) -> None:
    print("=" * 102)
    print("APEX CLONE TYCOON — ECONOMY & PROGRESSION SIMULATION (seed=42, horizon=240m)")
    print("=" * 102)
    for summary in (cur, red):
        bc = summary["branch_counts"]
        print(
            f"\n--- {summary['economy'].upper()} ECONOMY "
            f"(pads={summary['pad_count']} [clones={bc['clones']}, acrobat={bc['acrobat']}, "
            f"launchers={bc['launchers']}, vault={bc['vault']}], "
            f"T5 gem wall={summary['t5_gem_wall_total']} Gems, "
            f"8th shard=${summary['shard_8_lifetime_cash']:,}) ---"
        )

        # Table A: Clean Single-Run Pacing (no Ascension resets)
        print("\n  [A] Single-Run Progression (enable_ascensions=False)")
        header_a = (
            f"  {'Playstyle':<16} {'T2':>6} {'T3':>6} {'T4':>6} {'T5':>6} "
            f"{'T4->T5':>6} {'Apex':>6} {'Crown':>6} {'GemW':>6} {'Gap':>6}"
        )
        print(header_a)
        print("  " + "-" * (len(header_a) - 2))
        for r in summary["single_runs"]:
            m = r["milestones"]
            print(
                f"  {r['playstyle']:<16} "
                f"{fmt_min(m['launcher_t2']):>6} {fmt_min(m['launcher_t3']):>6} "
                f"{fmt_min(m['launcher_t4']):>6} {fmt_min(m['launcher_t5']):>6} "
                f"{fmt_delta(m['launcher_t4'], m['launcher_t5']):>6} "
                f"{fmt_min(m['chamber_tier_apex']):>6} {fmt_min(m['gem_crown_aura']):>6} "
                f"{r['gem_wait_min']:>5.1f}m {r['longest_unlock_gap_min']:>5.1f}m"
            )
        hyb_s = next(r for r in summary["single_runs"] if r["playstyle"] == "hybrid")
        hsm = hyb_s["milestones"]
        print(
            f"  Single-run T5 Launcher spread: {fmt_spread(summary['t5_single_playstyle_spread'])} | "
            f"Base Evolution (hybrid): "
            f"S1={fmt_min(hsm['stage_1'])} -> S2={fmt_min(hsm['stage_2'])} -> "
            f"S3={fmt_min(hsm['stage_3'])} -> S4={fmt_min(hsm['stage_4'])} -> "
            f"S5={fmt_min(hsm['stage_5'])}"
        )

        # Table B: With Ascensions
        print("\n  [B] Full Loop With Ascensions (enable_ascensions=True)")
        header_b = (
            f"  {'Playstyle':<16} {'T2':>6} {'T3':>6} {'T4':>6} {'T5':>6} "
            f"{'T4->T5':>6} {'Apex':>6} {'Asc1':>6} {'Asc2':>6} {'Asc3':>6} "
            f"{'A1->A2':>6} {'A2->A3':>6} {'Act%':>5} {'Pas%':>5}"
        )
        print(header_b)
        print("  " + "-" * (len(header_b) - 2))
        for r in summary["runs"]:
            m = r["milestones"]
            inc = r["income_shares"]
            print(
                f"  {r['playstyle']:<16} "
                f"{fmt_min(m['launcher_t2']):>6} {fmt_min(m['launcher_t3']):>6} "
                f"{fmt_min(m['launcher_t4']):>6} {fmt_min(m['launcher_t5']):>6} "
                f"{fmt_delta(m['launcher_t4'], m['launcher_t5']):>6} "
                f"{fmt_min(m['chamber_tier_apex']):>6} "
                f"{fmt_min(m['ascension_1']):>6} {fmt_min(m['ascension_2']):>6} {fmt_min(m['ascension_3']):>6} "
                f"{fmt_delta(m['ascension_1'], m['ascension_2']):>6} "
                f"{fmt_delta(m['ascension_2'], m['ascension_3']):>6} "
                f"{inc['active_derived_total_pct']:>4.1f}% {inc['passive_pct']:>4.1f}%"
            )
        p = summary["passive_afk_control"]
        print(
            f"  {'passive_afk':<16} (control, same try_ascend: lifetime=${p['lifetime_cash']:,}, "
            f"ascensions={p['ascension_count']}, shards={p['total_shards_earned']}, "
            f"pads={p['pads_owned_end']}, passive_share={p['income_shares']['passive_pct']}%)"
        )
        print(
            f"  Playstyle spread (with ascensions): "
            f"Ascension 1 = {fmt_spread(summary['a1_playstyle_spread'])} | "
            f"T5 Launcher = {fmt_spread(summary['t5_playstyle_spread'])}"
        )

        # Shard thresholds
        st_str = " | ".join(f"S{row['shards']}=${row['lifetime_cash']:,}" for row in summary["shard_thresholds"])
        print(f"  Shard thresholds: {st_str}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Apex Clone Tycoon Economy Simulator")
    parser.add_argument("--json", action="store_true", help="Print JSON summary instead of tables")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed")
    parser.add_argument("--minutes", type=int, default=240, help="Simulation horizon in minutes")
    args = parser.parse_args()

    cur = summarize_economy(CURRENT_ECONOMY, seed=args.seed, max_minutes=args.minutes)
    red = summarize_economy(REDESIGNED_ECONOMY, seed=args.seed, max_minutes=args.minutes)

    if args.json:
        print(json.dumps({"current": cur, "redesigned": red}, indent=2))
    else:
        print_report(cur, red)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
