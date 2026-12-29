#!/usr/bin/env python3
"""Deterministic economy & progression simulator for Apex Clone Tycoon.

Compares CURRENT (live GameConfig.luau baseline) vs PROPOSED redesigned economy
across 4 active archetypes plus an AFK interest probe over 3 Ascensions.
Pure Python 3 stdlib only.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class PadDef:
    pad_id: str
    branch: str
    cash_cost: float
    gem_cost: float = 0.0
    req_any: Tuple[str, ...] = ()
    effect: str = ""
    # Archetype preference weights (higher = bought earlier when affordable)
    tags: Tuple[str, ...] = ()
    req: Optional[str] = None
    drip_rate: float = 0.0


@dataclass(frozen=True)
class EconomyConfig:
    name: str
    room_clear_cash: Tuple[float, ...]
    room_clear_gems: Tuple[float, ...]
    first_clear_mult: float
    clone_clear_mult: float
    clone_gem_mult: float
    room_clear_cd_player: float
    room_clear_cd_clone: float
    combo_step: float
    combo_cap: float
    streak_per_grab: float
    streak_tier_bonus: Tuple[float, ...]
    streak_cap: float
    bank_efficiency: float
    death_streak_loss: float
    tier_mastery_cash_mult: float
    tier_mastery_gem_mult: float
    ascend_min_lifetime: float
    shard_mult: float
    interest_rate_per_min: float
    interest_cap_per_min: Optional[float]  # None = uncapped (used when tier_mult is None)
    interest_requires_kinetic: bool
    kinetic_window_sec: float
    pads: Tuple[PadDef, ...]
    interest_cap_tier_mult: Optional[float] = None  # Fraction of ROOM_CLEAR_CASH[tier] * shard_mult per min
    ascend_shard_exp: float = 0.5  # Exponent for shard curve: floor((lifetime / min_life) ** exp)
    rooms_per_tier: Tuple[int, ...] = (6, 7, 7, 7, 6)
    shift_interval_sec: float = 600.0
    storm_interval_sec: float = 135.0
    storm_duration_sec: float = 70.0
    surge_interval_sec: float = 150.0
    player_clear_cd_floor: float = 6.0


@dataclass(frozen=True)
class ArchetypeProfile:
    name: str
    description: str
    # Base player clear speed multiplier (higher = faster clear)
    player_skill: float
    # Target heat before banking (0.0 .. 4.0)
    target_heat: float
    # Probability of Abyss fall per player clear attempt when pushing heat
    base_fall_prob: float
    # Relative priority weights for branch tags
    branch_weights: Dict[str, float]
    # How often player actively runs (1.0 = active, 0.0 = AFK at Hub)
    active_ratio: float = 1.0
    # Whether this is a passive AFK interest exploit probe
    is_afk_probe: bool = False
    # If True and is_afk_probe is True, clone swarm keeps running while parked AFK
    afk_keep_clones: bool = False


# ---------------------------------------------------------------------------
# CURRENT vs PROPOSED configurations
# ---------------------------------------------------------------------------

def build_current_config() -> EconomyConfig:
    pads = (
        # Clones (West, 14 pads)
        PadDef("chamber_unlock", "clones", 0, 0, ("self_dash", "self_speed"), "unlock 2 jumper clones, 5.5s", ("clones", "core")),
        PadDef("chamber_cap_1", "clones", 180, 0, (), "max 3 clones", ("clones",), req="chamber_unlock"),
        PadDef("chamber_rate_1", "clones", 650, 0, (), "spawn rate 4.2s", ("clones",), req="chamber_unlock"),
        PadDef("chamber_tier_dash", "clones", 950, 0, (), "clone tier T2", ("clones", "tier"), req="chamber_cap_1"),
        PadDef("chamber_life_1", "clones", 2100, 0, (), "clone life 1.45x", ("clones",), req="chamber_rate_1"),
        PadDef("chamber_echo_link", "clones", 2400, 0, (), "echo link synergy", ("clones", "core"), req="chamber_rate_1"),
        PadDef("chamber_magnet_1", "clones", 3200, 0, (), "clone magnet 1.4x (weak post-clutter)", ("clones", "filler"), req="chamber_tier_dash"),
        PadDef("chamber_tier_leap", "clones", 7800, 0, (), "clone tier T3", ("clones", "tier"), req="chamber_magnet_1"),
        PadDef("chamber_cap_2", "clones", 11500, 0, (), "max 5 clones", ("clones",), req="chamber_tier_leap"),
        PadDef("chamber_speed_1", "clones", 16500, 0, (), "clone speed 1.25x", ("clones",), req="chamber_life_1"),
        PadDef("chamber_tier_grap", "clones", 36000, 0, (), "clone tier T4", ("clones", "tier"), req="chamber_cap_2"),
        PadDef("chamber_tier_apex", "clones", 0, 85, (), "clone tier T5", ("clones", "tier", "gem"), req="chamber_tier_grap"),
        PadDef("chamber_cap_3", "clones", 0, 135, (), "max 8 clones", ("clones", "gem"), req="chamber_tier_apex"),
        PadDef("chamber_overclock", "clones", 0, 185, (), "3.2s, 1.75x life, 1.25x spd", ("clones", "gem"), req="chamber_cap_3"),
        # Acrobat (East, 9 pads)
        PadDef("self_dash", "acrobat", 220, 0, (), "dash unlock", ("acrobat", "core")),
        PadDef("self_speed", "acrobat", 460, 0, (), "speed 1.3x", ("acrobat",)),
        PadDef("self_dash_cd", "acrobat", 1350, 0, (), "dash CD 0.65x", ("acrobat",), req="self_dash"),
        PadDef("self_magnet", "acrobat", 2600, 0, (), "magnet 1.55x drop / +24% pad (weak)", ("acrobat", "filler"), req="self_speed"),
        PadDef("self_leap", "acrobat", 3900, 0, (), "leap unlock", ("acrobat", "core"), req="self_dash"),
        PadDef("self_combo", "acrobat", 7800, 0, (), "combo +0.30 mult / +6s win", ("acrobat", "streak"), req="self_leap"),
        PadDef("self_air_boost", "acrobat", 13500, 0, (), "air boost 1.2x", ("acrobat",), req="self_dash_cd"),
        PadDef("self_grapple", "acrobat", 21500, 0, (), "grapple unlock", ("acrobat", "core"), req="self_leap"),
        PadDef("self_tether", "acrobat", 72000, 0, (), "tether unlock (T5)", ("acrobat", "tier"), req="self_grapple"),
        # Launchers (North, 4 pads)
        PadDef("launcher_t2", "launchers", 1400, 0, ("chamber_tier_dash", "self_dash"), "unlock T2 rooms", ("launchers", "tier")),
        PadDef("launcher_t3", "launchers", 12500, 0, ("chamber_tier_leap", "self_leap"), "unlock T3 rooms", ("launchers", "tier")),
        PadDef("launcher_t4", "launchers", 52000, 0, ("chamber_tier_grap", "self_grapple"), "unlock T4 rooms", ("launchers", "tier")),
        PadDef("launcher_t5", "launchers", 0, 115, ("chamber_tier_apex", "self_tether"), "unlock T5 rooms", ("launchers", "tier", "gem")),
        # Vault & Industry (SE, 7 pads)
        PadDef("vault_tube_1", "vault", 35, 0, ("self_dash", "self_speed"), "+$4/s flat drip", ("vault", "drip"), drip_rate=4.0),
        PadDef("vault_scout", "vault", 420, 0, ("self_dash", "self_speed"), "+50% 1st/Shift", ("vault", "core")),
        PadDef("vault_tube_2", "vault", 4200, 0, (), "+$32/s flat drip", ("vault", "drip"), req="vault_tube_1", drip_rate=32.0),
        PadDef("vault_interest", "vault", 14000, 0, (), "+5%/min uncapped compound interest", ("vault", "interest"), req="vault_scout"),
        PadDef("vault_tube_3", "vault", 44000, 0, (), "+$160/s flat drip", ("vault", "drip"), req="vault_tube_2", drip_rate=160.0),
        PadDef("gem_refiner", "vault", 46000, 0, (), "+30% gems", ("vault", "gem_boost"), req="vault_interest"),
        PadDef("gem_crown_aura", "vault", 0, 240, ("chamber_tier_apex", "self_tether"), "+45% all", ("vault", "gem")),
    )
    return EconomyConfig(
        name="CURRENT",
        room_clear_cash=(60.0, 240.0, 960.0, 3800.0, 14000.0),
        room_clear_gems=(0.0, 1.0, 3.0, 7.0, 16.0),
        first_clear_mult=2.2,
        clone_clear_mult=0.25,
        clone_gem_mult=0.20,
        room_clear_cd_player=20.0,
        room_clear_cd_clone=28.0,
        combo_step=0.125,
        combo_cap=0.75,
        streak_per_grab=0.25,
        streak_tier_bonus=(0.25, 0.50, 0.75, 1.00, 1.25),
        streak_cap=4.0,
        bank_efficiency=0.65,
        death_streak_loss=0.50,
        tier_mastery_cash_mult=3.0,
        tier_mastery_gem_mult=2.0,
        ascend_min_lifetime=100000.0,
        shard_mult=0.50,
        interest_rate_per_min=0.05,
        interest_cap_per_min=None,
        interest_requires_kinetic=False,
        kinetic_window_sec=0.0,
        pads=pads,
    )


def build_proposed_config() -> EconomyConfig:
    """Exact mirror of the rebalanced src/ReplicatedStorage/Shared/GameConfig.luau."""
    pads = (
        # Clones (West, 14 pads) — gated behind first personal movement gear AND priced at $850
        PadDef("chamber_unlock", "clones", 850, 0, ("self_dash", "self_speed"), "unlock 2 jumper clones, 5.5s", ("clones", "core")),
        PadDef("chamber_cap_1", "clones", 1100, 0, (), "max 3 clones", ("clones",), req="chamber_unlock"),
        PadDef("chamber_rate_1", "clones", 2600, 0, (), "spawn rate 4.2s", ("clones",), req="chamber_unlock"),
        PadDef("chamber_tier_dash", "clones", 7500, 0, (), "clone tier T2", ("clones", "tier"), req="chamber_cap_1"),
        PadDef("chamber_echo_link", "clones", 14000, 0, (), "echo link synergy", ("clones", "core"), req="chamber_rate_1"),
        PadDef("chamber_magnet_1", "clones", 24000, 0, (), "clone magnet 1.4x", ("clones",), req="chamber_tier_dash"),
        PadDef("chamber_life_1", "clones", 11000, 0, (), "clone life 1.45x", ("clones",), req="chamber_rate_1"),
        PadDef("chamber_tier_leap", "clones", 82000, 0, (), "clone tier T3", ("clones", "tier"), req="chamber_magnet_1"),
        PadDef("chamber_cap_2", "clones", 130000, 0, (), "max 5 clones", ("clones",), req="chamber_tier_leap"),
        PadDef("chamber_speed_1", "clones", 190000, 0, (), "clone speed 1.25x", ("clones",), req="chamber_life_1"),
        PadDef("chamber_tier_grap", "clones", 820000, 0, (), "clone tier T4", ("clones", "tier"), req="chamber_cap_2"),
        PadDef("chamber_tier_apex", "clones", 0, 240, (), "clone tier T5", ("clones", "tier", "gem"), req="chamber_tier_grap"),
        PadDef("chamber_cap_3", "clones", 0, 280, (), "max 8 clones", ("clones", "gem"), req="chamber_tier_apex"),
        PadDef("chamber_overclock", "clones", 0, 340, (), "3.2s, 1.75x life, 1.25x spd", ("clones", "gem"), req="chamber_cap_3"),
        # Acrobat (East, 9 pads) — roots reachable from manual T1 runs
        PadDef("self_dash", "acrobat", 480, 0, (), "dash unlock", ("acrobat", "core")),
        PadDef("self_speed", "acrobat", 720, 0, (), "speed 1.3x", ("acrobat",)),
        PadDef("self_dash_cd", "acrobat", 3200, 0, (), "dash CD 0.65x", ("acrobat",), req="self_dash"),
        PadDef("self_magnet", "acrobat", 12000, 0, (), "magnet 1.55x drop / +24% pad", ("acrobat",), req="self_speed"),
        PadDef("self_leap", "acrobat", 20000, 0, (), "leap unlock", ("acrobat", "core"), req="self_dash"),
        PadDef("self_combo", "acrobat", 85000, 0, (), "combo +0.30 mult / +6s win", ("acrobat", "streak"), req="self_leap"),
        PadDef("self_air_boost", "acrobat", 140000, 0, (), "air boost 1.2x", ("acrobat",), req="self_dash_cd"),
        PadDef("self_grapple", "acrobat", 300000, 0, (), "grapple unlock", ("acrobat", "core"), req="self_leap"),
        PadDef("self_tether", "acrobat", 1800000, 0, (), "tether unlock (T5)", ("acrobat", "tier"), req="self_grapple"),
        # Launchers (North, 4 pads)
        PadDef("launcher_t2", "launchers", 8000, 0, ("chamber_tier_dash", "self_dash"), "unlock T2 rooms", ("launchers", "tier")),
        PadDef("launcher_t3", "launchers", 85000, 0, ("chamber_tier_leap", "self_leap"), "unlock T3 rooms", ("launchers", "tier")),
        PadDef("launcher_t4", "launchers", 960000, 0, ("chamber_tier_grap", "self_grapple"), "unlock T4 rooms", ("launchers", "tier")),
        PadDef("launcher_t5", "launchers", 0, 360, ("chamber_tier_apex", "self_tether"), "unlock T5 rooms", ("launchers", "tier", "gem")),
        # Vault & Industry (SE, 7 pads) — passive drip gated behind first personal movement gear
        PadDef("vault_tube_1", "vault", 520, 0, ("self_dash", "self_speed"), "+$6/s flat drip", ("vault", "drip"), drip_rate=6.0),
        PadDef("vault_scout", "vault", 1600, 0, ("self_dash", "self_speed"), "+50% 1st/Shift", ("vault", "core")),
        PadDef("vault_tube_2", "vault", 24000, 0, (), "+$65/s flat drip", ("vault", "drip"), req="vault_tube_1", drip_rate=65.0),
        PadDef("vault_interest", "vault", 195000, 0, (), "+5%/m compound interest", ("vault", "interest"), req="vault_scout"),
        PadDef("vault_tube_3", "vault", 780000, 0, (), "+$750/s flat drip", ("vault", "drip"), req="vault_tube_2", drip_rate=750.0),
        PadDef("gem_refiner", "vault", 960000, 0, (), "+30% gems", ("vault", "gem_boost"), req="vault_interest"),
        PadDef("gem_crown_aura", "vault", 0, 420, ("chamber_tier_apex", "self_tether"), "+45% all", ("vault", "gem")),
    )
    return EconomyConfig(
        name="PROPOSED",
        room_clear_cash=(80.0, 800.0, 8000.0, 80000.0, 800000.0),
        room_clear_gems=(0.0, 1.0, 3.0, 7.0, 16.0),
        first_clear_mult=2.2,
        clone_clear_mult=0.25,
        clone_gem_mult=0.20,
        room_clear_cd_player=20.0,
        room_clear_cd_clone=28.0,
        combo_step=0.125,
        combo_cap=0.75,
        streak_per_grab=0.25,
        streak_tier_bonus=(0.25, 0.50, 0.75, 1.00, 1.25),
        streak_cap=4.0,
        bank_efficiency=0.65,
        death_streak_loss=0.50,
        tier_mastery_cash_mult=3.0,
        tier_mastery_gem_mult=2.0,
        ascend_min_lifetime=18000000.0,
        shard_mult=0.50,
        interest_rate_per_min=0.05,
        interest_cap_per_min=None,
        interest_requires_kinetic=False,
        kinetic_window_sec=0.0,
        pads=pads,
    )

ARCHETYPES: Tuple[ArchetypeProfile, ...] = (
    ArchetypeProfile(
        name="active_parkour",
        description="Prioritizes Acrobat movement & fast manual clears, moderate banking",
        player_skill=1.25,
        target_heat=1.5,
        base_fall_prob=0.04,
        branch_weights={"acrobat": 1.6, "launchers": 1.5, "vault": 1.0, "clones": 0.9},
    ),
    ArchetypeProfile(
        name="swarm_builder",
        description="Prioritizes Clone Foundry & echo_link, steady low-risk clears",
        player_skill=0.85,
        target_heat=1.0,
        base_fall_prob=0.02,
        branch_weights={"clones": 1.7, "launchers": 1.4, "vault": 1.1, "acrobat": 0.8},
    ),
    ArchetypeProfile(
        name="risk_streak",
        description="Pushes high heat 3.0x-5.0x with occasional Abyss fall (50% unbanked loss)",
        player_skill=1.05,
        target_heat=3.5,
        base_fall_prob=0.11,
        branch_weights={"acrobat": 1.3, "launchers": 1.5, "vault": 1.2, "clones": 1.1},
    ),
    ArchetypeProfile(
        name="hybrid_optimal",
        description="Balances Acrobat + Swarm + Launchers + Vault strategically",
        player_skill=1.15,
        target_heat=2.25,
        base_fall_prob=0.05,
        branch_weights={"launchers": 1.8, "vault": 1.4, "clones": 1.3, "acrobat": 1.3},
    ),
    ArchetypeProfile(
        name="afk_interest_probe",
        description="Grinds for vault_interest/dividend, then parks at Hub AFK (clones off; isolates kinetic gate)",
        player_skill=1.0,
        target_heat=1.0,
        base_fall_prob=0.03,
        branch_weights={"vault": 5.0, "launchers": 1.5, "clones": 1.0, "acrobat": 1.0},
        active_ratio=0.0,
        is_afk_probe=True,
        afk_keep_clones=False,
    ),
    ArchetypeProfile(
        name="afk_clones_on_probe",
        description="Grinds for vault_interest/dividend, then parks at Hub AFK (clones stay active)",
        player_skill=1.0,
        target_heat=1.0,
        base_fall_prob=0.03,
        branch_weights={"vault": 5.0, "launchers": 1.5, "clones": 1.0, "acrobat": 1.0},
        active_ratio=0.0,
        is_afk_probe=True,
        afk_keep_clones=True,
    ),
)


# ---------------------------------------------------------------------------
# Simulation engine
# ---------------------------------------------------------------------------

def deterministic_rand(seed: int) -> float:
    """Simple deterministic LCG uniform [0, 1)."""
    x = (seed * 1664525 + 1013904223) & 0xFFFFFFFF
    return x / 4294967296.0


PERK_ORDER: Tuple[Tuple[str, int], ...] = (
    ("perk_dash", 1),
    ("perk_shift", 2),
    ("perk_relic_slot", 2),
    ("perk_golden", 3),
)


def simulate(
    cfg: EconomyConfig,
    arch: ArchetypeProfile,
    minutes: int = 120,
    dt: float = 1.0,
    max_ascensions: int = 3,
) -> Dict:
    if dt <= 0:
        raise ValueError(f"dt must be > 0, got {dt}")
    total_seconds = int(round(minutes * 60))
    steps = int(round(total_seconds / dt))

    cash = 0.0
    gems = 0.0
    lifetime_cash = 0.0
    astral_shards = 0
    total_shards_earned = 0
    ascension_count = 0
    perks: List[str] = []

    owned: set[str] = set()
    cleared_first_tier: Dict[int, int] = {t: 0 for t in range(1, 6)}
    mastered_tiers: set[int] = set()

    # Streak/heat banking state
    unbanked_heat = 0.0
    unbanked_raw_cash = 0.0
    flow_stacks = 0

    # Income breakdown trackers (total across run)
    income_room_cash = 0.0
    income_clone_cash = 0.0
    income_bank_bonus = 0.0
    income_drip_cash = 0.0
    income_interest_cash = 0.0

    # Post-interest probe trackers
    interest_acquired_at: Optional[float] = None
    post_interest_room_cash = 0.0
    post_interest_afk_cash = 0.0
    # Active T4/T5 dividend effectiveness trackers
    dividend_t4_t5_cash = 0.0
    room_cash_t4_t5 = 0.0

    # Early pacing trackers
    manual_clears = 0
    manual_clears_at_first_gear: Optional[int] = None
    manual_clears_at_chamber: Optional[int] = None
    manual_clears_at_vault_tube_1: Optional[int] = None

    # Timers
    player_cd_timer = 0.0
    clone_cd_timer = 0.0
    last_kinetic_time = -9999.0

    # Milestones (in minutes)
    milestones: Dict[str, Optional[float]] = {
        "first_self_gear": None,
        "chamber_unlock": None,
        "vault_tube_1": None,
        "t2_unlock": None,
        "t3_unlock": None,
        "t4_unlock": None,
        "t5_unlock": None,
        "asc_1": None,
        "asc_2": None,
        "asc_3": None,
        "perk_golden": None,
        "monument_6star": None,
        "monument_10star": None,
        "all_cash_pads": None,
        "all_gem_pads": None,
    }
    tier_unlock_ascension: Dict[str, Optional[int]] = {
        "t2_unlock": None,
        "t3_unlock": None,
        "t4_unlock": None,
        "t5_unlock": None,
    }

    def highest_unlocked_tier() -> int:
        if "launcher_t5" in owned:
            return 5
        if "launcher_t4" in owned:
            return 4
        if "launcher_t3" in owned:
            return 3
        if "launcher_t2" in owned:
            return 2
        return 1

    def highest_clone_tier() -> int:
        if "chamber_tier_apex" in owned:
            return 5
        if "chamber_tier_grap" in owned:
            return 4
        if "chamber_tier_leap" in owned:
            return 3
        if "chamber_tier_dash" in owned:
            return 2
        return 1

    def clone_count() -> int:
        if "chamber_unlock" not in owned:
            return 0
        if "chamber_cap_3" in owned:
            return 8
        if "chamber_cap_2" in owned:
            return 5
        if "chamber_cap_1" in owned:
            return 3
        return 2

    def shard_mult_val() -> float:
        return 1.0 + total_shards_earned * cfg.shard_mult

    def cash_mult_global() -> float:
        m = shard_mult_val()
        if "gem_crown_aura" in owned:
            m *= 1.45
        return m

    def relay_mult() -> float:
        # Strictly applies to active room-clear Cash (not clone clears, bank bonus, or tier mastery)
        m = 1.0
        if "vault_relay_1" in owned:
            m *= 1.08
        if "vault_relay_2" in owned:
            m *= 1.15
        return m

    def gem_mult_global() -> float:
        m = 1.0
        if "gem_refiner" in owned:
            m *= 1.30
        if "gem_crown_aura" in owned:
            m *= 1.45
        if "perk_golden" in perks:
            m *= 1.50
        return m

    def drip_rate_per_sec() -> float:
        return sum(p.drip_rate for p in cfg.pads if p.pad_id in owned)

    def player_speed_factor() -> float:
        f = arch.player_skill
        if "self_speed" in owned:
            f *= 1.30
        if "self_dash" in owned:
            f *= 1.15
        if "self_dash_cd" in owned:
            f *= 1.10
        if "self_leap" in owned:
            f *= 1.15
        if "self_air_boost" in owned:
            f *= 1.20
        if "self_grapple" in owned:
            f *= 1.20
        if "self_tether" in owned:
            f *= 1.25
        return f

    def bank_eff_val() -> float:
        eff = cfg.bank_efficiency
        if "self_momentum_aura" in owned:
            eff += 0.15
        return eff

    def can_buy(pad: PadDef) -> bool:
        if pad.pad_id in owned:
            return False
        if pad.req is not None and pad.req not in owned:
            return False
        if pad.req_any and not any(r in owned for r in pad.req_any):
            return False
        # Prevent skipping intermediate launcher tiers in simulation
        if pad.pad_id == "launcher_t3" and "launcher_t2" not in owned:
            return False
        if pad.pad_id == "launcher_t4" and "launcher_t3" not in owned:
            return False
        if pad.pad_id == "launcher_t5" and "launcher_t4" not in owned:
            return False
        return cash >= pad.cash_cost and gems >= pad.gem_cost

    def buy_score(pad: PadDef) -> float:
        w = arch.branch_weights.get(pad.branch, 1.0)
        if "tier" in pad.tags:
            w *= 1.8
        if "interest" in pad.tags and arch.is_afk_probe:
            w *= 10.0
        if "gem_boost" in pad.tags:
            w *= 1.5
        if "filler" in pad.tags:
            w *= 0.6
        # Slight bias toward cheaper pads early
        eff_cost = pad.cash_cost + pad.gem_cost * 250.0 + 1.0
        return w / (eff_cost ** 0.15)

    def try_buy_pads(t_sec: float) -> None:
        nonlocal cash, gems, interest_acquired_at
        # Always grab free chamber_unlock first
        for _ in range(len(cfg.pads)):
            affordable = [p for p in cfg.pads if can_buy(p)]
            if not affordable:
                break
            if arch.is_afk_probe and ("vault_interest" in owned or "vault_dividend" in owned):
                # Once probe owns interest/dividend, stop buying and stay AFK
                break
            affordable.sort(key=buy_score, reverse=True)
            chosen = affordable[0]
            cash -= chosen.cash_cost
            gems -= chosen.gem_cost
            owned.add(chosen.pad_id)
            if chosen.pad_id in ("vault_interest", "vault_dividend") and interest_acquired_at is None:
                interest_acquired_at = t_sec

    def try_ascend(t_min: float) -> None:
        nonlocal cash, gems, astral_shards, total_shards_earned, ascension_count
        nonlocal unbanked_heat, unbanked_raw_cash, flow_stacks
        nonlocal player_cd_timer, clone_cd_timer, last_kinetic_time
        if arch.is_afk_probe:
            return
        if lifetime_cash < cfg.ascend_min_lifetime:
            return
        earned_total = int(math.floor((lifetime_cash / cfg.ascend_min_lifetime) ** cfg.ascend_shard_exp))
        gain = earned_total - total_shards_earned
        # Ascend as soon as at least 1 new shard is available (up to max_ascensions)
        if gain >= 1 and ascension_count < max_ascensions:
            astral_shards += gain
            total_shards_earned += gain
            ascension_count += 1
            for perk_id, cost in PERK_ORDER:
                if perk_id not in perks and astral_shards >= cost:
                    astral_shards -= cost
                    perks.append(perk_id)
                    if perk_id == "perk_golden" and milestones["perk_golden"] is None:
                        milestones["perk_golden"] = round(t_min, 2)
            if total_shards_earned >= 6 and milestones["monument_6star"] is None:
                milestones["monument_6star"] = round(t_min, 2)
            if total_shards_earned >= 10 and milestones["monument_10star"] is None:
                milestones["monument_10star"] = round(t_min, 2)
            cash = 0.0
            gems = 0.0
            owned.clear()
            chamber_pad = next((p for p in cfg.pads if p.pad_id == "chamber_unlock"), None)
            if chamber_pad is not None and chamber_pad.cash_cost == 0 and chamber_pad.gem_cost == 0 and not chamber_pad.req and not chamber_pad.req_any:
                owned.add("chamber_unlock")
            if "perk_dash" in perks:
                owned.add("self_dash")
            cleared_first_tier.clear()
            for t in range(1, 6):
                cleared_first_tier[t] = 0
            mastered_tiers.clear()
            unbanked_heat = 0.0
            unbanked_raw_cash = 0.0
            flow_stacks = 0
            player_cd_timer = 0.0
            clone_cd_timer = 0.0
            last_kinetic_time = -9999.0
            key = f"asc_{ascension_count}"
            if ascension_count <= 3 and milestones.get(key) is None:
                milestones[key] = round(t_min, 2)

    all_cash_pad_ids = {p.pad_id for p in cfg.pads if p.cash_cost > 0 and p.gem_cost == 0}
    all_gem_pad_ids = {p.pad_id for p in cfg.pads if p.gem_cost > 0}
    ever_owned_cash: set[str] = set()
    ever_owned_gem: set[str] = set()

    for step in range(steps):
        t_sec = step * dt
        t_min = t_sec / 60.0

        has_interest_pad = ("vault_interest" in owned) or ("vault_dividend" in owned)
        is_parked_afk = arch.is_afk_probe and has_interest_pad

        # 1. Flat drip tubes (CURRENT only)
        if drip_rate_per_sec() > 0:
            drip_gain = drip_rate_per_sec() * dt * shard_mult_val()
            cash += drip_gain
            lifetime_cash += drip_gain
            income_drip_cash += drip_gain
            if is_parked_afk:
                post_interest_afk_cash += drip_gain

        # 2. Compound interest / Kinetic dividend
        if has_interest_pad:
            kinetic_ok = (not cfg.interest_requires_kinetic) or ((t_sec - last_kinetic_time) <= cfg.kinetic_window_sec)
            if kinetic_ok:
                # Per-tick compounding matching per-minute rate
                rate_dt = (1.0 + cfg.interest_rate_per_min) ** (dt / 60.0) - 1.0
                raw_int = cash * rate_dt
                if cfg.interest_cap_tier_mult is not None:
                    cur_ti = highest_unlocked_tier() - 1
                    cap_per_min = cfg.room_clear_cash[cur_ti] * shard_mult_val() * cfg.interest_cap_tier_mult
                    cap_dt = cap_per_min * (dt / 60.0)
                    raw_int = min(raw_int, cap_dt)
                elif cfg.interest_cap_per_min is not None:
                    cap_dt = cfg.interest_cap_per_min * (dt / 60.0)
                    raw_int = min(raw_int, cap_dt)
                cash += raw_int
                lifetime_cash += raw_int
                income_interest_cash += raw_int
                if not is_parked_afk and highest_unlocked_tier() >= 4:
                    dividend_t4_t5_cash += raw_int
                if is_parked_afk:
                    post_interest_afk_cash += raw_int

        # 3. World Shift reset (every 600s) grants fresh first clears
        if step > 0 and (t_sec % cfg.shift_interval_sec) < 1e-6:
            for t in range(1, 6):
                cleared_first_tier[t] = 0
            if "perk_shift" in perks:
                tier = highest_unlocked_tier()
                shift_bounty = cfg.room_clear_cash[tier - 1] * 1.50 * cash_mult_global()
                cash += shift_bounty
                lifetime_cash += shift_bounty
                income_room_cash += shift_bounty
                if interest_acquired_at is not None:
                    post_interest_room_cash += shift_bounty

        # 4. Storm / Surge average multipliers
        in_storm = (t_sec % cfg.storm_interval_sec) < cfg.storm_duration_sec
        in_surge = (t_sec % cfg.surge_interval_sec) < 30.0
        storm_cash_mult = 1.35 if in_storm else 1.0
        storm_gem_mult = 1.35 if in_storm else 1.0
        surge_cash_mult = 1.50 if in_surge else 1.0
        surge_gem_mult = 1.40 if in_surge else 1.0

        # 5. Active player clears (unless parked AFK) — remainder carryover avoids dt quantization
        if not is_parked_afk:
            player_cd_timer -= dt
            p_loop_guard = 0
            while player_cd_timer <= 0.0 and p_loop_guard < 100:
                p_loop_guard += 1
                tier = highest_unlocked_tier()
                ti = tier - 1
                raw_cash = cfg.room_clear_cash[ti]
                raw_gems = cfg.room_clear_gems[ti]

                # First clear bonus
                first_mult = 1.0
                if cleared_first_tier[tier] < cfg.rooms_per_tier[ti]:
                    cleared_first_tier[tier] += 1
                    first_mult = cfg.first_clear_mult
                    if "vault_scout" in owned:
                        first_mult *= 1.50
                    if cleared_first_tier[tier] == cfg.rooms_per_tier[ti] and tier not in mastered_tiers:
                        mastered_tiers.add(tier)
                        cash_m = raw_cash * cfg.tier_mastery_cash_mult * cash_mult_global()
                        gem_m = max(2.0, raw_gems * cfg.tier_mastery_gem_mult) * gem_mult_global()
                        cash += cash_m
                        lifetime_cash += cash_m
                        gems += gem_m
                        income_room_cash += cash_m
                        if interest_acquired_at is not None:
                            post_interest_room_cash += cash_m

                # Combo
                c_cap = cfg.combo_cap + (0.30 if "self_combo" in owned else 0.0)
                combo_mult = 1.0 + min(c_cap, flow_stacks * cfg.combo_step)
                flow_stacks = min(int(round(c_cap / cfg.combo_step)), flow_stacks + 1)

                explore_mult = first_mult * storm_cash_mult * surge_cash_mult
                payout_cash = raw_cash * combo_mult * explore_mult * cash_mult_global() * relay_mult()
                payout_gems = raw_gems * storm_gem_mult * surge_gem_mult * gem_mult_global()

                cash += payout_cash
                lifetime_cash += payout_cash
                gems += payout_gems
                income_room_cash += payout_cash
                if tier >= 4:
                    room_cash_t4_t5 += payout_cash
                manual_clears += 1
                last_kinetic_time = t_sec
                if interest_acquired_at is not None:
                    post_interest_room_cash += payout_cash

                # Streak / Heat accumulation
                unbanked_heat = min(cfg.streak_cap, unbanked_heat + cfg.streak_tier_bonus[ti])
                unbanked_raw_cash += raw_cash

                # Abyss death check (deterministic pseudo-random)
                fall_p = arch.base_fall_prob * (0.85 if "self_grapple" in owned else 1.0)
                if deterministic_rand(step * 31 + p_loop_guard * 3 + tier * 7 + ascension_count * 13) < fall_p:
                    unbanked_heat *= (1.0 - cfg.death_streak_loss)
                    unbanked_raw_cash *= (1.0 - cfg.death_streak_loss)
                    flow_stacks = 0

                # Banking when heat hits archetype target
                if unbanked_heat >= arch.target_heat:
                    bonus_mult = 1.0 + unbanked_heat
                    bank_cash = (bonus_mult - 1.0) * bank_eff_val() * unbanked_raw_cash * cash_mult_global()
                    cash += bank_cash
                    lifetime_cash += bank_cash
                    income_bank_bonus += bank_cash
                    if unbanked_heat >= 0.9:
                        gems += max(1.0, raw_gems * 0.25) * gem_mult_global()
                    unbanked_heat = 0.0
                    unbanked_raw_cash = 0.0

                # Next player clear interval scaled by speed factor (physical min traversal floor)
                player_cd = max(cfg.player_clear_cd_floor, cfg.room_clear_cd_player / player_speed_factor())
                player_cd_timer += player_cd

        # 6. Clone swarm clears (run passively when chamber is unlocked; disabled only on interest-only AFK probe)
        if (not is_parked_afk or arch.afk_keep_clones) and clone_count() > 0:
            clone_cd_timer -= dt
            c_loop_guard = 0
            while clone_cd_timer <= 0.0 and c_loop_guard < 100:
                c_loop_guard += 1
                ctier = min(highest_clone_tier(), highest_unlocked_tier())
                cti = ctier - 1
                cc = clone_count()
                c_mult = cfg.clone_clear_mult
                if "chamber_echo_link" in owned:
                    c_mult *= 1.15
                if "chamber_pickup_aura" in owned:
                    c_mult *= 1.15
                if "chamber_speed_1" in owned:
                    c_mult *= 1.10
                if "chamber_overclock" in owned:
                    c_mult *= 1.25

                clone_cash = cc * cfg.room_clear_cash[cti] * c_mult * cash_mult_global() * 0.45
                clone_gems = cc * cfg.room_clear_gems[cti] * cfg.clone_gem_mult * gem_mult_global() * 0.35

                cash += clone_cash
                lifetime_cash += clone_cash
                gems += clone_gems
                income_clone_cash += clone_cash
                if interest_acquired_at is not None:
                    post_interest_room_cash += clone_cash

                cd_base = cfg.room_clear_cd_clone
                if "chamber_rate_1" in owned:
                    cd_base *= 0.85
                if "chamber_overclock" in owned:
                    cd_base *= 0.78
                clone_cd = max(12.0, cd_base)
                clone_cd_timer += clone_cd

        # 7. Spend on pads
        try_buy_pads(t_sec)

        ever_owned_cash.update(owned & all_cash_pad_ids)
        ever_owned_gem.update(owned & all_gem_pad_ids)

        # 8. Track milestones
        if milestones["first_self_gear"] is None and ("self_dash" in owned or "self_speed" in owned):
            milestones["first_self_gear"] = round(t_min, 2)
            manual_clears_at_first_gear = manual_clears
        if milestones["chamber_unlock"] is None and "chamber_unlock" in owned:
            milestones["chamber_unlock"] = round(t_min, 2)
            manual_clears_at_chamber = manual_clears
        if milestones["vault_tube_1"] is None and "vault_tube_1" in owned:
            milestones["vault_tube_1"] = round(t_min, 2)
            manual_clears_at_vault_tube_1 = manual_clears
        if milestones["t2_unlock"] is None and "launcher_t2" in owned:
            milestones["t2_unlock"] = round(t_min, 2)
            tier_unlock_ascension["t2_unlock"] = ascension_count
        if milestones["t3_unlock"] is None and "launcher_t3" in owned:
            milestones["t3_unlock"] = round(t_min, 2)
            tier_unlock_ascension["t3_unlock"] = ascension_count
        if milestones["t4_unlock"] is None and "launcher_t4" in owned:
            milestones["t4_unlock"] = round(t_min, 2)
            tier_unlock_ascension["t4_unlock"] = ascension_count
        if milestones["t5_unlock"] is None and "launcher_t5" in owned:
            milestones["t5_unlock"] = round(t_min, 2)
            tier_unlock_ascension["t5_unlock"] = ascension_count
        if milestones["all_cash_pads"] is None and ever_owned_cash == all_cash_pad_ids:
            milestones["all_cash_pads"] = round(t_min, 2)
        if milestones["all_gem_pads"] is None and ever_owned_gem == all_gem_pad_ids:
            milestones["all_gem_pads"] = round(t_min, 2)

        # 9. Ascension check
        try_ascend(t_min)

    total_income = income_room_cash + income_clone_cash + income_bank_bonus + income_drip_cash + income_interest_cash
    total_income_safe = max(1.0, total_income)
    kinetic_share = (income_room_cash + income_bank_bonus) / total_income_safe
    clone_share = income_clone_cash / total_income_safe
    interest_share = (income_drip_cash + income_interest_cash) / total_income_safe
    active_share = kinetic_share + clone_share
    afk_share = interest_share

    post_total = post_interest_room_cash + post_interest_afk_cash
    post_afk_share = (post_interest_afk_cash / post_total) if post_total > 0 else 0.0

    # Sanity checks
    assert math.isfinite(cash) and math.isfinite(gems) and math.isfinite(lifetime_cash)
    assert cash >= 0 and gems >= 0 and lifetime_cash >= 0

    return {
        "mode": cfg.name,
        "archetype": arch.name,
        "minutes": minutes,
        "dt": dt,
        "max_ascensions": max_ascensions,
        "final_cash": round(cash, 2),
        "final_gems": round(gems, 2),
        "lifetime_cash": round(lifetime_cash, 2),
        "ascension_count": ascension_count,
        "astral_shards": astral_shards,
        "total_shards_earned": total_shards_earned,
        "perks": list(perks),
        "perk_count": len(perks),
        "highest_tier": highest_unlocked_tier(),
        "milestones": milestones,
        "tier_unlock_ascension": tier_unlock_ascension,
        "early_pacing": {
            "manual_clears_at_first_gear": manual_clears_at_first_gear,
            "manual_clears_at_chamber": manual_clears_at_chamber,
            "manual_clears_at_vault_tube_1": manual_clears_at_vault_tube_1,
        },
        "income_breakdown": {
            "room_cash": round(income_room_cash, 2),
            "clone_cash": round(income_clone_cash, 2),
            "bank_bonus": round(income_bank_bonus, 2),
            "drip_cash": round(income_drip_cash, 2),
            "interest_cash": round(income_interest_cash, 2),
        },
        "kinetic_share_pct": round(kinetic_share * 100.0, 2),
        "clone_share_pct": round(clone_share * 100.0, 2),
        "interest_share_pct": round(interest_share * 100.0, 2),
        "active_share_pct": round(active_share * 100.0, 2),
        "afk_share_pct": round(afk_share * 100.0, 2),
        "post_interest_afk_share_pct": round(post_afk_share * 100.0, 2),
        "interest_acquired_min": round(interest_acquired_at / 60.0, 2) if interest_acquired_at is not None else None,
        "t4_t5_dividend_vs_room_pct": round((dividend_t4_t5_cash / room_cash_t4_t5) * 100.0, 2) if room_cash_t4_t5 > 0 else 0.0,
        "pad_totals": {
            "count": len(cfg.pads),
            "total_cash_cost": sum(p.cash_cost for p in cfg.pads),
            "total_gem_cost": sum(p.gem_cost for p in cfg.pads),
        },
    }



# ---------------------------------------------------------------------------
# DAG, early-gate, and GameConfig.luau verification
# ---------------------------------------------------------------------------

def validate_pad_dag(pads: Tuple[PadDef, ...]) -> Dict:
    """Validate that req / req_any form a valid DAG with zero broken IDs or unreachable nodes."""
    by_id = {p.pad_id: p for p in pads}
    broken_refs: List[str] = []
    for p in pads:
        if p.req is not None and p.req not in by_id:
            broken_refs.append(f"{p.pad_id}.req->{p.req}")
        for r in p.req_any:
            if r not in by_id:
                broken_refs.append(f"{p.pad_id}.reqAny->{r}")

    # Reachability via fixed-point iteration from roots
    reachable: set[str] = set()
    changed = True
    while changed:
        changed = False
        for p in pads:
            if p.pad_id in reachable:
                continue
            req_ok = (p.req is None) or (p.req in reachable)
            any_ok = (not p.req_any) or any(r in reachable for r in p.req_any)
            if req_ok and any_ok:
                reachable.add(p.pad_id)
                changed = True
    unreachable = sorted(set(by_id.keys()) - reachable)

    # Cycle detection (DFS over directed dependency edges)
    deps = {}
    for p in pads:
        d = []
        if p.req is not None and p.req in by_id:
            d.append(p.req)
        d.extend(r for r in p.req_any if r in by_id)
        deps[p.pad_id] = d

    state: Dict[str, int] = {}
    cycles: List[str] = []

    def dfs(node: str) -> None:
        state[node] = 1
        for nxt in deps.get(node, []):
            st = state.get(nxt, 0)
            if st == 1:
                cycles.append(f"{node}->{nxt}")
            elif st == 0:
                dfs(nxt)
        state[node] = 2

    for pid in by_id:
        if state.get(pid, 0) == 0:
            dfs(pid)

    return {
        "pad_count": len(pads),
        "broken_refs": broken_refs,
        "unreachable": unreachable,
        "cycles": cycles,
        "valid": (not broken_refs and not unreachable and not cycles),
    }


def validate_early_economy_gates(cfg: EconomyConfig) -> Dict:
    """Verify course-before-automation gating and exponential tier inflation."""
    by_id = {p.pad_id: p for p in cfg.pads}
    chamber = by_id.get("chamber_unlock")
    vault1 = by_id.get("vault_tube_1")
    ratios = [
        round(cfg.room_clear_cash[i] / cfg.room_clear_cash[i - 1], 2)
        for i in range(1, len(cfg.room_clear_cash))
    ]
    chamber_gated = bool(
        chamber
        and chamber.cash_cost > 0
        and any(r in ("self_dash", "self_speed") for r in chamber.req_any)
    )
    vault1_gated = bool(
        vault1
        and vault1.cash_cost > 0
        and any(r in ("self_dash", "self_speed") for r in vault1.req_any)
    )
    inflation_ok = all(8.0 <= r <= 12.0 for r in ratios)
    return {
        "chamber_cost": chamber.cash_cost if chamber else None,
        "chamber_req_any": list(chamber.req_any) if chamber else [],
        "chamber_gated": chamber_gated,
        "vault_tube_1_cost": vault1.cash_cost if vault1 else None,
        "vault_tube_1_req_any": list(vault1.req_any) if vault1 else [],
        "vault_tube_1_gated": vault1_gated,
        "room_clear_ratios": ratios,
        "inflation_in_8x_12x": inflation_ok,
    }


def format_pacing_arc(results: List[Dict]) -> str:
    lines = ["Early Arc & Per-Tier Stage Durations:"]
    for r in results:
        if r["archetype"] in ("afk_interest_probe", "afk_clones_on_probe"):
            continue
        m = r["milestones"]
        ep = r["early_pacing"]
        t1_dur = m["t2_unlock"]
        t2_dur = (m["t3_unlock"] - m["t2_unlock"]) if (m["t3_unlock"] is not None and m["t2_unlock"] is not None) else None
        t3_dur = (m["t4_unlock"] - m["t3_unlock"]) if (m["t4_unlock"] is not None and m["t3_unlock"] is not None) else None
        t4_dur = (m["t5_unlock"] - m["t4_unlock"]) if (m["t5_unlock"] is not None and m["t4_unlock"] is not None) else None
        lines.append(
            f"  [{r['mode']:<8}] {r['archetype']:<15} | "
            f"1stGear={fmt_m(m['first_self_gear'])}({ep['manual_clears_at_first_gear'] or '-'}clr) "
            f"Chamber={fmt_m(m['chamber_unlock'])}({ep['manual_clears_at_chamber'] or '-'}clr) "
            f"Tube1={fmt_m(m['vault_tube_1'])}({ep['manual_clears_at_vault_tube_1'] or '-'}clr) | "
            f"T1={fmt_m(t1_dur)} T2={fmt_m(t2_dur)} T3={fmt_m(t3_dur)} T4={fmt_m(t4_dur)}"
        )
    return "\n".join(lines)

def fmt_m(val: Optional[float], decimals: int = 2) -> str:
    """Format an optional minute value safely without raising TypeError on None."""
    if val is None:
        return "-"
    return f"{val:.{decimals}f}m"


def format_table(results: List[Dict]) -> str:
    lines = []
    header = (
        f"{'Mode':<9} {'Archetype':<19} {'T2 (Asc)':>10} {'T3 (Asc)':>10} {'T4 (Asc)':>10} {'T5 (Asc)':>10} "
        f"{'Asc1':>6} {'Asc2':>6} {'Asc3':>6} {'Gems':>6} {'Prks':>4} "
        f"{'Kin%':>6} {'Cln%':>6} {'Int%':>6} {'Lifetime$':>14}"
    )
    lines.append(header)
    lines.append("-" * len(header))
    for r in results:
        m = r["milestones"]
        ta = r["tier_unlock_ascension"]

        def fmt_tier(key: str) -> str:
            v = m[key]
            a = ta[key]
            if v is None:
                return "-"
            return f"{v:.1f}m(A{a})"

        lines.append(
            f"{r['mode']:<9} {r['archetype']:<19} "
            f"{fmt_tier('t2_unlock'):>10} {fmt_tier('t3_unlock'):>10} {fmt_tier('t4_unlock'):>10} {fmt_tier('t5_unlock'):>10} "
            f"{fmt_m(m['asc_1'], 1):>6} {fmt_m(m['asc_2'], 1):>6} {fmt_m(m['asc_3'], 1):>6} {fmt_m(m['all_gem_pads'], 1):>6} "
            f"{r['perk_count']:>4} "
            f"{r['kinetic_share_pct']:>5.1f}% {r['clone_share_pct']:>5.1f}% {r['interest_share_pct']:>5.1f}% "
            f"{r['lifetime_cash']:>14,.0f}"
        )
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Apex Clone Tycoon Economy Simulator")
    parser.add_argument("--mode", choices=("current", "proposed", "both"), default="both")
    parser.add_argument("--minutes", type=int, default=120)
    parser.add_argument("--dt", type=float, default=1.0, help="Simulation step in seconds (default: 1.0)")
    parser.add_argument("--max-ascensions", type=int, default=3, help="Max ascensions for main table (default: 3)")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of tables")
    args = parser.parse_args(argv)

    configs: List[EconomyConfig] = []
    if args.mode in ("current", "both"):
        configs.append(build_current_config())
    if args.mode in ("proposed", "both"):
        configs.append(build_proposed_config())

    results: List[Dict] = []
    for cfg in configs:
        for arch in ARCHETYPES:
            results.append(simulate(cfg, arch, minutes=args.minutes, dt=args.dt, max_ascensions=args.max_ascensions))

    # Extended late-perk & Stage 4 Monument check (max_ascensions=10) for PROPOSED active archetypes
    extended_results: List[Dict] = []
    if args.mode in ("proposed", "both"):
        pro_cfg = build_proposed_config()
        for arch in ARCHETYPES:
            if not arch.is_afk_probe:
                extended_results.append(simulate(pro_cfg, arch, minutes=args.minutes, dt=args.dt, max_ascensions=10))

    if args.json:
        payload = {
            "minutes": args.minutes,
            "dt": args.dt,
            "max_ascensions": args.max_ascensions,
            "mode": args.mode,
            "results": results,
            "extended_monument_check": extended_results,
        }
        print(json.dumps(payload, indent=2))
        return 0

    print(f"=== Apex Clone Tycoon Economy Simulation ({args.minutes} min, dt={args.dt:g}s) ===")
    for cfg in configs:
        total_cash = sum(p.cash_cost for p in cfg.pads)
        total_gems = sum(p.gem_cost for p in cfg.pads)
        print(f"  [{cfg.name}] {len(cfg.pads)} pads | Total Cash: ${total_cash:,.0f} | Total Gems: {total_gems:,.0f}◆ | Ascend Min: ${cfg.ascend_min_lifetime:,.0f}")
    print()
    print(format_table(results))
    print()
    print("Dual AFK Probe Detail:")
    for r in results:
        if r["archetype"] in ("afk_interest_probe", "afk_clones_on_probe"):
            print(
                f"  [{r['mode']}] {r['archetype']:<20} | acquired at {fmt_m(r['interest_acquired_min'])} | "
                f"Kin={r['kinetic_share_pct']:.2f}% Cln={r['clone_share_pct']:.2f}% Int={r['interest_share_pct']:.2f}% | "
                f"interest earned: ${r['income_breakdown']['interest_cash']:,.0f} | "
                f"clone cash: ${r['income_breakdown']['clone_cash']:,.0f} | "
                f"lifetime: ${r['lifetime_cash']:,.0f}"
            )
    pro_active = [
        r for r in results
        if r["mode"] == "PROPOSED" and r["archetype"] not in ("afk_interest_probe", "afk_clones_on_probe")
    ]
    if pro_active:
        print()
        print("PROPOSED Pacing & Spread Summary (exact ratios):")
        t5_vals = [r["milestones"]["t5_unlock"] for r in pro_active if r["milestones"]["t5_unlock"] is not None]
        asc3_vals = [r["milestones"]["asc_3"] for r in pro_active if r["milestones"]["asc_3"] is not None]
        if t5_vals:
            print(f"  T5 unlock spread:   {max(t5_vals):.2f}m / {min(t5_vals):.2f}m = {max(t5_vals)/min(t5_vals):.2f}x")
        if asc3_vals:
            print(f"  Asc3 spread:        {max(asc3_vals):.2f}m / {min(asc3_vals):.2f}m = {max(asc3_vals)/min(asc3_vals):.2f}x")
        print("  Ascension deltas & T4/T5 kinetic dividend vs room-clear Cash:")
        for r in pro_active:
            m = r["milestones"]
            d1 = m["asc_1"]
            d2 = (m["asc_2"] - m["asc_1"]) if (m["asc_2"] is not None and m["asc_1"] is not None) else None
            d3 = (m["asc_3"] - m["asc_2"]) if (m["asc_3"] is not None and m["asc_2"] is not None) else None
            t4t5 = (m["t5_unlock"] - m["t4_unlock"]) if (m["t5_unlock"] is not None and m["t4_unlock"] is not None) else None
            print(
                f"    {r['archetype']:<16} | T4->T5={fmt_m(t4t5)} | "
                f"Asc0->1={fmt_m(d1)} | Asc1->2={fmt_m(d2)} | Asc2->3={fmt_m(d3)} | "
                f"T4/T5 div={r['t4_t5_dividend_vs_room_pct']:.2f}%"
            )
    if extended_results:
        print()
        print(f"PROPOSED Extended Late-Perk & Monument Check ({args.minutes} min, dt={args.dt:g}s, max_ascensions=10):")
        for r in extended_results:
            m = r["milestones"]
            print(
                f"    {r['archetype']:<16} | Asc={r['ascension_count']:>2} | Stars={r['total_shards_earned']:>2}★ | "
                f"perk_golden={fmt_m(m['perk_golden'])} | 6★={fmt_m(m['monument_6star'])} | 10★+={fmt_m(m['monument_10star'])} | "
                f"Perks={len(r['perks'])} ({','.join(r['perks']) or '-'})"
            )
    print()
    print(format_pacing_arc(results))
    print()
    print("DAG & Early-Economy Gate Checks:")
    for cfg in configs:
        dag = validate_pad_dag(cfg.pads)
        gates = validate_early_economy_gates(cfg)
        print(
            f"  [{cfg.name:<8}] DAG valid={dag['valid']} (pads={dag['pad_count']}, "
            f"broken={len(dag['broken_refs'])}, unreachable={len(dag['unreachable'])}, cycles={len(dag['cycles'])}) | "
            f"chamber_gated={gates['chamber_gated']} (${gates['chamber_cost']:,.0f}) | "
            f"vault1_gated={gates['vault_tube_1_gated']} (${gates['vault_tube_1_cost']:,.0f}) | "
            f"ratios={gates['room_clear_ratios']} (8x-12x={gates['inflation_in_8x_12x']})"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
