"""Build the 5-Story Vertical Multi-Vat Spiral Base Tower in Blender 5.x.

ZERO flat side-islands: every single district, building, and upgrade is built
DIRECTLY INTO the rising concentric floors of a monumental floating Sky-Tower!
  - Floor 0 (Y=0,    R=74): Arrival Harbor, Astrolabe Spawn, Viaduct, T1 Launch Ring,
                            and Unified Cloning Bay (Vat #1..#3 + Mega-Bay Rotunda).
  - Floor 1 (Y=+30,  R=64): Carved Amethyst Gem Mine Complex + Walk-In Grand Bank Temple
                            built directly into the SE tower terrace, plus Bio-Foundry Spiral Turn 1.
  - Floor 2 (Y=+62,  R=54): Sky-White & Cobalt Wind-Temple Armory + High-Altitude Sky-Skiff Dock
                            cantilevering off Floor 2, plus T2/T3 Crenellated Castle Bastions.
  - Floor 3 (Y=+94,  R=44): Upper Volcanic Forge Artillery (T4/T5 Bastions), Grappler & Apex
                            Spiral Arches, and Overclock Tesla Spire jutting from the tower crown.
  - Floor 4 (Y=+126, R=32): Celestial Indigo & Sun-Gold Summit Observatory (World-Shift Orrery,
                            3 Relic Shrines, Blazing Solar Crown & Sky-Beam).

Usage (local AMD GPU via EEVEE OpenGL, ~4s for 4 renders):
  timeout 90 env -u WAYLAND_DISPLAY -u EGL_PLATFORM blender --background --gpu-backend opengl \
    --python tools/build_base_blender.py -- --validate --export --render
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import bpy
import bmesh

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from blender_mesh_helpers import (  # noqa: E402
    Vec3,
    _finalize_bm,
    build_palette,
    ensure_collection,
    make_arch,
    make_box,
    make_column,
    make_curved_tube,
    make_cylinder,
    make_cypress,
    make_sphere,
    make_spiral_ramp,
    make_stairs,
    make_tapered_crag,
    make_torus_ring,
    r2b,
    validate_collection,
)

ASSETS_DIR = REPO_ROOT / "assets" / "base_meshes"
GLB_DIR = ASSETS_DIR / "glb"
RENDER_DIR = Path("/home/james/.gemini/antigravity/brain/791c59cd-9e2b-4815-b831-7b98ff298d9d")


def polar(deg: float, r: float, y: float) -> Vec3:
    """Roblox XZ polar around Tower center (0, 0): 0=East(+X), 90=South(+Z), 180=West(-X), 270=North(-Z)."""
    a = math.radians(deg)
    return (round(math.cos(a) * r, 2), round(y, 2), round(math.sin(a) * r, 2))


def make_tower_drum(
    col: bpy.types.Collection,
    name: str,
    y_bot: float,
    y_top: float,
    r_bot: float,
    r_top: float,
    mat_wall: bpy.types.Material,
    mat_deck: bpy.types.Material,
    mat_trim: bpy.types.Material,
    sides: int = 16,
    seed: int = 101,
    buttresses: int = 8,
):
    """Sculpted monumental tower story with faceted masonry ribs, buttresses & non-overlapping deck."""
    rng = random.Random(seed)
    bm = bmesh.new()
    rows = 3
    rings = []
    for ri in range(rows + 1):
        f = ri / rows
        y = y_bot + (y_top - 0.8 - y_bot) * f
        r_base = r_bot + (r_top - r_bot) * f
        ring = []
        for si in range(sides):
            ang = (si / sides) * math.tau
            jit = 1.0 + (0.0 if ri == rows else rng.uniform(-0.04, 0.04))
            r = r_base * jit
            ring.append(bm.verts.new(r2b(math.cos(ang) * r, y, math.sin(ang) * r)))
        rings.append(ring)
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    for ri in range(rows):
        for si in range(sides):
            nsi = (si + 1) % sides
            bm.faces.new((rings[ri][si], rings[ri][nsi], rings[ri + 1][nsi], rings[ri + 1][si]))
    _finalize_bm(bm, f"{name}_Drum", col, mat_wall, smooth=False)

    # Walkable terrace overhang deck strictly ABOVE drum cap (zero Z-fighting!)
    make_cylinder(col, f"{name}_Deck", (0, y_top + 0.4, 0), r_top + 2.0, r_top + 1.6, 2.2, mat_deck, segments=sides, smooth=False)
    make_torus_ring(col, f"{name}_Cornice", (0, y_top + 1.6, 0), r_top + 1.6, 0.75, mat_trim, major_segs=sides * 2, minor_segs=6)

    # Architectural stone pilasters/buttresses around the tower story for vertical rhythm
    h = y_top - y_bot
    ym = (y_bot + y_top) * 0.5
    rm = (r_bot + r_top) * 0.5
    for bi in range(buttresses):
        ang = math.radians(bi * (360.0 / buttresses) + 22.5)
        bx, bz = math.cos(ang) * (rm + 1.2), math.sin(ang) * (rm + 1.2)
        make_box(col, f"{name}_Rib_{bi}", (bx, ym, bz), (3.4, h - 1.5, 4.2), mat_wall, rot_deg=(0, math.degrees(ang) + 90, 0), bevel=0.2)


def make_cantilever_balcony(
    col: bpy.types.Collection,
    name: str,
    deg: float,
    r_center: float,
    y_top: float,
    w_rad: float,
    w_tan: float,
    mat_deck: bpy.types.Material,
    mat_corbel: bpy.types.Material,
    mat_trim: bpy.types.Material,
):
    """Cantilevered architectural balcony/terrace jutting boldly off a tower floor (supported by tapered stone corbel!)."""
    cx, cy, cz = polar(deg, r_center, y_top)
    make_box(col, f"{name}_Deck", (cx, cy - 1.2, cz), (w_rad, 2.4, w_tan), mat_deck, rot_deg=(0, -deg, 0), bevel=0.2)
    make_box(col, f"{name}_Trim", (cx, cy + 0.25, cz), (w_rad + 0.6, 0.55, w_tan + 0.6), mat_trim, rot_deg=(0, -deg, 0))
    # Tapered stone support bracket underneath tying solidly into the tower drum
    bx, _, bz = polar(deg, r_center - w_rad * 0.22, y_top - 8.0)
    make_box(col, f"{name}_Corbel", (bx, y_top - 8.5, bz), (w_rad * 0.65, 13.0, w_tan * 0.72), mat_corbel, rot_deg=(0, -deg, 0), bevel=0.3)


def make_battlement_turret(
    col: bpy.types.Collection,
    name: str,
    center: Vec3,
    radius: float,
    height: float,
    mat_wall: bpy.types.Material,
    mat_trim: bpy.types.Material,
    mat_glow: bpy.types.Material,
):
    cx, cy, cz = center
    make_cylinder(col, f"{name}_Body", (cx, cy - height * 0.5, cz), radius * 1.06, radius, height, mat_wall, segments=12, smooth=False)
    make_cylinder(col, f"{name}_Deck", (cx, cy + 0.35, cz), radius * 0.96, radius * 0.96, 0.8, mat_wall, segments=12, smooth=False)
    make_torus_ring(col, f"{name}_Trim", (cx, cy - 1.4, cz), radius * 1.03, 0.60, mat_trim, major_segs=16, minor_segs=6)
    make_torus_ring(col, f"{name}_Glow", (cx, cy - 3.6, cz), radius * 1.05, 0.42, mat_glow, major_segs=16, minor_segs=6)
    for mi in range(8):
        ang = math.radians(mi * 45.0)
        mx, mz = cx + math.cos(ang) * (radius - 0.9), cz + math.sin(ang) * (radius - 0.9)
        make_box(col, f"{name}_Merlon_{mi}", (mx, cy + 1.9, mz), (3.0, 2.8, 1.8), mat_wall, rot_deg=(0, math.degrees(ang) + 90, 0))


# ==============================================================================
# SINGLE SOURCE OF TRUTH: 3D PAD COORDINATES STACKED ACROSS ALL 5 TOWER FLOORS!
# ==============================================================================
PAD_LAYOUT = [
    # --- 7 PURCHASABLE TOWER FLOOR & BALCONY EXPANSIONS ---
    {"id": "land_foundry",       "tier": 1, "land": "00_Land_Starter",           "pos": polar(150, 62,  0.0), "kind": "land", "zone": "chamber"},
    {"id": "land_vault",         "tier": 1, "land": "00_Land_Starter",           "pos": polar( 55, 62,  0.0), "kind": "land", "zone": "utility"},
    {"id": "land_armory",        "tier": 2, "land": "03_Land_Vault_T1T3",        "pos": polar( 15, 60, 30.0), "kind": "land", "zone": "armory"},
    {"id": "land_battery_mid",   "tier": 2, "land": "01_Land_Foundry_T1T2",      "pos": polar(235, 68, 30.0), "kind": "land", "zone": "launch"},
    {"id": "land_foundry_upper", "tier": 3, "land": "01_Land_Foundry_T1T2",      "pos": polar(175, 66,  0.0), "kind": "land", "zone": "chamber"},
    {"id": "land_battery_high",  "tier": 4, "land": "04_Land_BatteryMid_T2T3",   "pos": polar(340, 56, 62.0), "kind": "land", "zone": "launch"},
    {"id": "land_summit",        "tier": 5, "land": "06_Land_BatteryHigh_T4T5",  "pos": polar( 90, 40, 94.0), "kind": "land", "zone": "utility"},

    # --- TIER 1 UPGRADES (Floor 0 Arrival & Unified Cloning Bay + Floor 1 Gem Mine & Bank) ---
    {"id": "chamber_unlock",     "tier": 1, "land": "00_Land_Starter",           "pos": polar(145, 58,  0.0), "kind": "vat",      "zone": "chamber"},
    {"id": "vault_tube_1",       "tier": 1, "land": "00_Land_Starter",           "pos": polar( 50, 54,  0.0), "kind": "mine_t1",  "zone": "utility"},
    {"id": "self_speed",         "tier": 1, "land": "00_Land_Starter",           "pos": polar(325, 56,  0.0), "kind": "selfGear", "zone": "armory"},
    {"id": "chamber_cap_1",      "tier": 1, "land": "01_Land_Foundry_T1T2",      "pos": polar(162, 66,  0.0), "kind": "vat",      "zone": "chamber"},
    {"id": "chamber_rate_1",     "tier": 1, "land": "01_Land_Foundry_T1T2",      "pos": polar(165, 76,  8.0), "kind": "gate",     "zone": "chamber", "deg": 165},
    {"id": "vault_scout",        "tier": 1, "land": "03_Land_Vault_T1T3",        "pos": polar( 62, 68, 30.0), "kind": "utility",  "zone": "utility"},

    # --- TIER 2 UPGRADES (Floor 1 Bio-Foundry Helix + Floor 1 Gem Mine Cart + Floor 2 Wind-Temple Armory) ---
    {"id": "self_dash",          "tier": 2, "land": "00_Land_Starter",           "pos": polar(305, 56,  0.0), "kind": "selfGear", "zone": "armory"},
    {"id": "chamber_tier_dash",  "tier": 2, "land": "01_Land_Foundry_T1T2",      "pos": polar(196, 73, 17.5), "kind": "gate",     "zone": "chamber", "deg": 196},
    {"id": "chamber_life_1",     "tier": 2, "land": "01_Land_Foundry_T1T2",      "pos": polar(228, 70, 27.0), "kind": "gate",     "zone": "chamber", "deg": 228},
    {"id": "chamber_echo_link",  "tier": 2, "land": "01_Land_Foundry_T1T2",      "pos": polar(130, 62,  0.0), "kind": "utility",  "zone": "chamber"},
    {"id": "self_dash_cd",       "tier": 2, "land": "02_Land_Armory_T2T3",       "pos": polar( 10, 64, 62.0), "kind": "selfGear", "zone": "armory"},
    {"id": "self_magnet",        "tier": 2, "land": "02_Land_Armory_T2T3",       "pos": polar(352, 64, 62.0), "kind": "selfGear", "zone": "armory"},
    {"id": "vault_tube_2",       "tier": 2, "land": "03_Land_Vault_T1T3",        "pos": polar( 36, 74, 30.0), "kind": "mine_t2",  "zone": "utility"},
    {"id": "launcher_t2",        "tier": 2, "land": "04_Land_BatteryMid_T2T3",   "pos": polar(248, 78, 36.0), "kind": "launcher", "zone": "launch"},

    # --- TIER 3 UPGRADES (Vat #3 at Unified Bay + Floor 2 Spiral + Floor 2 Armory + T3 Bastion) ---
    {"id": "chamber_cap_2",      "tier": 3, "land": "05_Land_FoundryUpper_T3T5", "pos": polar(178, 70,  0.0), "kind": "vat",      "zone": "chamber"},
    {"id": "chamber_magnet_1",   "tier": 3, "land": "04_Land_BatteryMid_T2T3",   "pos": polar(272, 64, 41.0), "kind": "gate",     "zone": "chamber", "deg": 272},
    {"id": "chamber_tier_leap",  "tier": 3, "land": "04_Land_BatteryMid_T2T3",   "pos": polar(314, 59, 53.0), "kind": "gate",     "zone": "chamber", "deg": 314},
    {"id": "self_leap",          "tier": 3, "land": "02_Land_Armory_T2T3",       "pos": polar(352, 78, 62.0), "kind": "selfGear", "zone": "armory"},
    {"id": "self_air_boost",     "tier": 3, "land": "02_Land_Armory_T2T3",       "pos": polar( 10, 78, 62.0), "kind": "selfGear", "zone": "armory"},
    {"id": "self_combo",         "tier": 3, "land": "02_Land_Armory_T2T3",       "pos": polar(336, 76, 62.0), "kind": "selfGear", "zone": "armory"},
    {"id": "vault_interest",     "tier": 3, "land": "03_Land_Vault_T1T3",        "pos": polar( 62, 82, 30.0), "kind": "utility",  "zone": "utility"},
    {"id": "launcher_t3",        "tier": 3, "land": "04_Land_BatteryMid_T2T3",   "pos": polar(292, 70, 56.0), "kind": "launcher", "zone": "launch"},

    # --- TIER 4 UPGRADES (Floor 3 Upper Spiral + Steam Gem Drill & Amethyst Spire + T4 Bastion) ---
    {"id": "chamber_speed_1",    "tier": 4, "land": "06_Land_BatteryHigh_T4T5",  "pos": polar(375, 51, 70.0), "kind": "gate",     "zone": "chamber", "deg": 375},
    {"id": "chamber_tier_grap",  "tier": 4, "land": "06_Land_BatteryHigh_T4T5",  "pos": polar(430, 46, 84.0), "kind": "gate",     "zone": "chamber", "deg": 430},
    {"id": "self_grapple",       "tier": 4, "land": "02_Land_Armory_T2T3",       "pos": polar(336, 62, 62.0), "kind": "selfGear", "zone": "armory"},
    {"id": "vault_tube_3",       "tier": 4, "land": "03_Land_Vault_T1T3",        "pos": polar( 26, 86, 30.0), "kind": "mine_t3",  "zone": "utility"},
    {"id": "gem_refiner",        "tier": 4, "land": "03_Land_Vault_T1T3",        "pos": polar( 42, 92, 30.0), "kind": "gemspire", "zone": "utility"},
    {"id": "launcher_t4",        "tier": 4, "land": "06_Land_BatteryHigh_T4T5",  "pos": polar(324, 62, 80.0), "kind": "launcher", "zone": "launch"},

    # --- TIER 5 UPGRADES (Mega-Bay Rotunda at Floor 0 + Floor 3 Overclock Spire + Apex Gate + T5 + Floor 4 Summit!) ---
    {"id": "chamber_cap_3",      "tier": 5, "land": "05_Land_FoundryUpper_T3T5", "pos": polar(152, 82,  0.0), "kind": "megavat",  "zone": "chamber"},
    {"id": "chamber_overclock",  "tier": 5, "land": "05_Land_FoundryUpper_T3T5", "pos": polar(195, 52, 94.0), "kind": "overclock","zone": "chamber"},
    {"id": "chamber_tier_apex",  "tier": 5, "land": "06_Land_BatteryHigh_T4T5",  "pos": polar(486, 40, 96.0), "kind": "gate",     "zone": "chamber", "deg": 486},
    {"id": "self_tether",        "tier": 5, "land": "02_Land_Armory_T2T3",       "pos": polar(322, 62, 62.0), "kind": "selfGear", "zone": "armory"},
    {"id": "launcher_t5",        "tier": 5, "land": "06_Land_BatteryHigh_T4T5",  "pos": polar(256, 56, 98.0), "kind": "launcher", "zone": "launch"},
    {"id": "gem_crown_aura",     "tier": 5, "land": "07_Land_Summit_T5",         "pos": (  0, 126,  0),      "kind": "crown",    "zone": "utility"},
]


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ==============================================================================
# 00: FLOOR 0 TOWER BASE & ARRIVAL HARBOR (NO FLAT SPRAWL — IMMEDIATE TOWER!)
# ==============================================================================
def build_00_starter(mats: Dict[str, bpy.types.Material]) -> bpy.types.Collection:
    col = ensure_collection("00_Land_Starter")

    # Compact floating rock root & Floor 0 ring deck (R=76)
    make_tapered_crag(col, "TowerRootCrag", (0, 0), 0.0, 76.0, 76.0, 96.0, mats["BasaltCliff"], mats["LimestoneWarm"], None, seed=11, sides=16)

    # Starter Tower Keep Core (Y=0 -> +28, R=48 -> 44) — immediately feels like a real TOWER at $0!
    make_tower_drum(col, "TowerFloor0_Core", -0.4, 28.0, 48.0, 44.0, mats["Limestone"], mats["LimestoneWarm"], mats["BrushedBrass"], sides=16, seed=12, buttresses=8)

    # South Arrival Spawn Terrace jutting slightly off Floor 0 at (0, 0, 72) — open sky view!
    make_cantilever_balcony(col, "SpawnBalcony", 90.0, 72.0, 0.0, 28.0, 44.0, mats["WhiteMarble"], mats["BasaltCliff"], mats["Gold24K"])
    make_cylinder(col, "SpawnBrassOuter", (0, 0.35, 72), 11.5, 11.5, 0.42, mats["Gold24K"], segments=24)
    make_cylinder(col, "SpawnSlateInner", (0, 0.50, 72), 9.6, 9.6, 0.30, mats["DarkSlate"], segments=24)
    for mi in range(4):
        make_box(col, f"SpawnStar_{mi}", (0, 0.70, 72), (17.5, 0.18, 1.2), mats["Gold24K"], rot_deg=(0, mi * 45.0, 0))
    for sgn in (-1.0, 1.0):
        make_cypress(col, f"HarborCypress_{sgn}", (sgn * 18.0, 0.0, 68), mats, scale=1.35)

    # Starter curved bot track hugging Floor 0 Tower base from Vat #1 (145 deg) -> T1 Ring (270 deg)
    make_spiral_ramp(col, "StarterBotCurve", (0, 0), 145, 268, 58.0, 58.0, 0.18, 0.18, 7.6, 0.30, mats["DarkSlate"], mats["BrushedBrass"], mats["GlowCyan"], segments=14)

    # Sculpted Heroic T1 Launch Ring at North Gate (0, 0, -68)
    make_cylinder(col, "T1PadBase", (0, 0.65, -68), 9.0, 8.2, 1.3, mats["WhiteMarble"], segments=8, smooth=False)
    make_cylinder(col, "T1PadGlow", (0, 1.35, -68), 6.6, 6.6, 0.35, mats["GlowCyan"], segments=8, smooth=False)
    make_torus_ring(col, "T1LaunchArch", (0, 9.0, -68), 8.0, 0.82, mats["BrushedBrass"], major_segs=18, minor_segs=8, rot_deg=(90, 0, 0))
    make_torus_ring(col, "T1LaunchPortal", (0, 9.0, -68), 6.8, 0.48, mats["GlowCyan"], major_segs=18, minor_segs=8, rot_deg=(90, 0, 0))

    # Grand Arched Viaduct Bridge leading North from the Tower toward the Citadel
    make_box(col, "ViaductDeck", (0, -1.8, -134), (24.0, 3.6, 118.0), mats["LimestoneWarm"], bevel=0.18)
    make_box(col, "ViaductRunner", (0, 0.18, -134), (10.0, 0.32, 114.0), mats["DarkSlate"])
    for sx in (-11.2, 11.2):
        make_box(col, f"ViaductRail_{sx}", (sx, 1.9, -134), (1.3, 3.4, 118.0), mats["Limestone"])
        make_box(col, f"ViaductCap_{sx}", (sx, 3.8, -134), (1.6, 0.55, 118.0), mats["BrushedBrass"])
    for pz in (-98, -134, -170):
        for sx in (-8.2, 8.2):
            make_box(col, f"ViaductPier_{pz}_{sx}", (sx, -34.0, pz), (5.5, 66.0, 7.5), mats["Limestone"])
        make_arch(col, f"ViaductSpan_{pz}", (0, -16.0, pz), 16.4, 9.0, 3.0, 6.8, mats["LimestoneWarm"], mats["BrushedBrass"])

    return col


# ==============================================================================
# 01: FLOOR 0 -> FLOOR 1 BIO-FOUNDRY SPIRAL & UNIFIED CLONING BAY (COPPER / TEAL)
# ==============================================================================
def build_01_foundry(mats: Dict[str, bpy.types.Material]) -> Tuple[bpy.types.Collection, List[Vec3]]:
    col = ensure_collection("01_Land_Foundry_T1T2")

    # Cantilevered Unified Cloning Bay Terrace tucked right onto West side of Floor 0 (160 deg)
    make_cantilever_balcony(col, "CloningBayTerrace", 160.0, 74.0, -0.08, 34.0, 48.0, mats["Verdigris"], mats["BasaltCliff"], mats["Copper"])

    # WIDE 15-STUD OPEN-AIR SPIRAL RAMP TURN 1 wrapping tightly around the Tower (142 -> 244 deg, Y=0 -> +30)!
    _, wp1 = make_spiral_ramp(
        col, "Helix_BioFoundry", (0, 0),
        deg_start=142.0, deg_end=244.0,
        r_start=78.0, r_end=68.0,
        y_start=0.0, y_end=30.0,
        width=15.0, thickness=4.0,
        mat_deck=mats["Verdigris"], mat_rail=mats["Copper"], mat_glow=mats["GlowEmerald"],
        segments=18,
    )
    for deg, r, y in [(154, 77.0, 3.5), (180, 74.5, 11.2), (208, 71.8, 19.5), (234, 69.2, 27.2)]:
        make_arch(col, f"BioRib_{deg}", polar(deg, r, y), 17.4, 8.2, 1.4, 1.6, mats["Copper"], mats["Verdigris"], yaw_deg=deg, segments=8)

    # Demo bots marching up Turn 1 of the Tower Spiral!
    for ci, (deg, r, y, cmat) in enumerate([(150, 77.4, 2.2, mats["GlowGold"]), (184, 74.0, 12.4, mats["GlowCyan"]), (218, 70.8, 22.5, mats["GlowEmerald"])]):
        bx, by, bz = polar(deg, r, y)
        make_box(col, f"BioBotBody_{ci}", (bx, by + 2.2, bz), (2.4, 3.4, 1.5), cmat, bevel=0.14)
        make_sphere(col, f"BioBotHead_{ci}", (bx, by + 4.8, bz), 1.1, mats["WhiteMarble"], u_segs=10, v_segs=8)

    # Clone Roles Dais beside Unified Cloning Bay
    dx, _, dz = polar(128, 70, 0)
    make_box(col, "SpecDais", (dx, 0.6, dz), (24.0, 1.2, 8.0), mats["Verdigris"], rot_deg=(0, 38, 0), bevel=0.10)

    return col, wp1


# ==============================================================================
# 03: FLOOR 1 (+30Y) GRAND BANK BUILDING & AMETHYST GEM MINE BALCONY!
# ==============================================================================
def build_03_vault(mats: Dict[str, bpy.types.Material]) -> bpy.types.Collection:
    col = ensure_collection("03_Land_Vault_T1T3")

    # FLOOR 1 TOWER STORY (Y=+28 -> +62, R=56 -> 50) — raises the Tower to 2 full stories!
    make_tower_drum(col, "TowerFloor1_Story", 27.6, 62.0, 56.0, 50.0, mats["CliffSand"], mats["LimestoneWarm"], mats["Gold24K"], sides=16, seed=31, buttresses=8)

    # Massive SE Cantilevered Grand Bank & Gem Mine Terrace jutting off FLOOR 1 at Y=+30!
    make_cantilever_balcony(col, "BankFloor1Terrace", 48.0, 76.0, 30.0, 58.0, 78.0, mats["EmeraldMarble"], mats["BasaltCliff"], mats["Gold24K"])
    # Grand curved stone stairs climbing directly from Floor 0 Harbor (80 deg, R=64, Y=0) -> Floor 1 Bank Terrace (64 deg, R=66, Y=30)!
    make_stairs(col, "HarborToBankStairs", polar(78, 64, 0), polar(64, 68, 30), 11.0, mats["WhiteMarble"], mats["Gold24K"], steps=20)

    # TRUE BUILDING-SIZED WALK-IN GRAND BANK TEMPLE perched majestically on FLOOR 1 (+30Y)!
    bx, by, bz = polar(60, 76, 30.0)
    yaw_b = -60.0
    make_box(col, "BankPlinth", (bx, by + 1.5, bz), (38.0, 3.0, 44.0), mats["WhiteMarble"], rot_deg=(0, yaw_b, 0), bevel=0.18)
    make_box(col, "BankBackHall", (bx + 6.0, by + 13.5, bz + 8.0), (22.0, 21.0, 34.0), mats["LimestoneWarm"], rot_deg=(0, yaw_b, 0))
    # 6 Monumental 24K Gold Columns along the front portico facing the tower promenade!
    for ci in range(6):
        ang = math.radians(46.0 + ci * 5.2)
        cx, cz = math.cos(ang) * 62.0, math.sin(ang) * 62.0
        make_column(col, f"BankGoldCol_{ci}", (cx, by + 3.0, cz), 19.5, 1.3, mats["Gold24K"], mats["WhiteMarble"])
    make_box(col, "BankEntablature", (bx, by + 24.0, bz), (40.0, 2.6, 46.0), mats["WhiteMarble"], rot_deg=(0, yaw_b, 0), bevel=0.12)
    make_box(col, "BankRoofL", (bx - 4.0, by + 29.0, bz - 4.0), (22.0, 1.6, 48.0), mats["Terracotta"], rot_deg=(0, yaw_b, 20.0))
    make_box(col, "BankRoofR", (bx + 6.0, by + 29.0, bz + 6.0), (22.0, 1.6, 48.0), mats["Terracotta"], rot_deg=(0, yaw_b, -20.0))
    make_torus_ring(col, "BankGearCrest", polar(58, 59, by + 27.0), 4.8, 0.72, mats["GlowGold"], major_segs=18, minor_segs=6, rot_deg=(90, 58, 0))

    # Golden Streak-Banking Arc firing upward from Spawn (0, 4, 72) right up to the Floor 1 Bank Crest!
    make_curved_tube(col, "StreakArcPreview", [(6, 4, 68), (22, 22, 60), (34, 40, 54), polar(58, 59, by + 27.0)], 0.55, mats["GlowGold"], bevel_res=3)

    return col


# ==============================================================================
# 02: FLOOR 2 (+62Y) SKY-WHITE & COBALT WIND-TEMPLE ARMORY & AIRSHIP DOCK!
# ==============================================================================
def build_02_armory(mats: Dict[str, bpy.types.Material]) -> bpy.types.Collection:
    col = ensure_collection("02_Land_Armory_T2T3")

    # Massive East Cantilevered Wind-Temple Terrace jutting dramatically off FLOOR 2 at Y=+62!
    make_cantilever_balcony(col, "WindFloor2Terrace", 0.0, 70.0, 62.0, 56.0, 74.0, mats["CobaltBlue"], mats["BasaltCliff"], mats["WhiteMarble"])
    # Wide staircase + glowing cyan Dash-Gap shortcut climbing from Floor 1 (+30Y) -> Floor 2 Armory (+62Y)!
    make_stairs(col, "Floor1ToArmoryStairs", polar(24, 66, 30), polar(12, 66, 62), 10.0, mats["WhiteMarble"], mats["CobaltBlue"], steps=22)

    # Monumental Open-Air Sailcloth & Cobalt Wind-Temple Pavilion perched at +62Y!
    for cz in (-28, -10, 8, 26):
        make_column(col, f"WindColOut_{cz}", (92, 62.0, cz), 20.0, 1.25, mats["WhiteMarble"], mats["CobaltBlue"])
        make_column(col, f"WindColIn_{cz}",  (76, 62.0, cz), 18.0, 1.10, mats["WhiteMarble"], mats["CobaltBlue"])
    make_box(col, "WindSailWing", (84, 82.5, -1), (24.0, 0.9, 64.0), mats["SailFabric"], rot_deg=(0, 0, -14.0))
    make_box(col, "WindSailTrim", (84, 83.4, -1), (3.4, 1.1, 66.0), mats["CobaltBlue"], rot_deg=(0, 0, -14.0))
    for bz in (-24, 0, 22):
        make_cylinder(col, f"WindMast_{bz}", (92, 89.0, bz), 0.38, 0.24, 11.0, mats["WhiteMarble"], segments=8)
        make_box(col, f"WindPennant_{bz}", (97.0, 92.0, bz), (9.5, 3.2, 0.35), mats["BannerCyan"], rot_deg=(0, 14.0, 0))

    # High-Altitude Sky-Skiff Airship Dock jutting out into the sky at Y=+62!
    make_box(col, "SkiffPier", (108, 61.4, 0), (28.0, 1.5, 13.0), mats["WarmTimber"], bevel=0.10)
    sx, sy, sz = 130.0, 63.5, 0.0
    make_box(col, "SkiffHull", (sx, sy, sz), (10.5, 5.2, 28.0), mats["CobaltBlue"], rot_deg=(0, 14, 0), bevel=0.50)
    make_box(col, "SkiffTrim", (sx, sy + 2.4, sz), (11.2, 0.70, 28.6), mats["Gold24K"], rot_deg=(0, 14, 0))
    make_cylinder(col, "SkiffMast", (sx, sy + 12.5, sz - 2.0), 0.65, 0.42, 21.0, mats["WhiteMarble"], segments=8)
    make_box(col, "SkiffSail", (sx + 1.4, sy + 14.2, sz + 2.2), (0.50, 15.0, 13.5), mats["SailFabric"], rot_deg=(0, 26, 0))

    # 2 Glowing Electric-Cyan Zip-Rings launching players from Floor 0 -> Floor 1 -> Floor 2 Armory!
    make_torus_ring(col, "ZipRing_F0toF1", polar(28, 72, 20), 6.5, 0.65, mats["GlowCyan"], major_segs=18, minor_segs=8, rot_deg=(82, 28, 0))
    make_torus_ring(col, "ZipRing_F1toF2", polar(14, 72, 50), 6.5, 0.65, mats["GlowCyan"], major_segs=18, minor_segs=8, rot_deg=(78, 14, 0))

    return col


# ==============================================================================
# 04: FLOOR 1 -> FLOOR 2 SPIRAL TURN 2 & T2/T3 CASTLE CANNON BASTIONS (Y=+30 -> +62)
# ==============================================================================
def build_04_battery_mid(mats: Dict[str, bpy.types.Material]) -> Tuple[bpy.types.Collection, List[Vec3]]:
    col = ensure_collection("04_Land_BatteryMid_T2T3")

    # WIDE 14-STUD SPIRAL RAMP TURN 2 wrapping around Floor 1->2 (244 -> 355 deg, Y=+30 -> +62)!
    _, wp2 = make_spiral_ramp(
        col, "Helix_MidTower", (0, 0),
        deg_start=244.0, deg_end=355.0,
        r_start=68.0, r_end=56.0,
        y_start=30.0, y_end=62.0,
        width=14.0, thickness=3.8,
        mat_deck=mats["LimestoneWarm"], mat_rail=mats["BrushedBrass"], mat_glow=mats["GlowAmber"],
        segments=18,
    )

    make_battlement_turret(col, "BastionT2", polar(248, 78, 36.0), 14.5, 42.0, mats["DarkSlate"], mats["BrushedBrass"], mats["GlowCyan"])
    make_battlement_turret(col, "BastionT3", polar(292, 70, 56.0), 14.5, 60.0, mats["DarkSlate"], mats["BrushedBrass"], mats["GlowViolet"])

    return col, wp2


# ==============================================================================
# 05: UPPER BIO-CONSERVATORY CANOPY & FLOOR 0 MEGA-VAT ROTUNDA PLATFORM
# ==============================================================================
def build_05_foundry_upper(mats: Dict[str, bpy.types.Material]) -> bpy.types.Collection:
    col = ensure_collection("05_Land_FoundryUpper_T3T5")

    make_cantilever_balcony(col, "MegaBayTerrace", 154.0, 84.0, -0.14, 30.0, 42.0, mats["Verdigris"], mats["BasaltCliff"], mats["Copper"])
    for ci in range(6):
        deg = 148.0 + ci * 16.0
        pos = polar(deg, 76.5 - ci * 1.4, 13.0 + ci * 4.5)
        make_box(col, f"BioGlassRoof_{ci}", pos, (17.0, 0.70, 18.0), mats["BioGlass"], rot_deg=(12.0, deg, 0.0))
        make_arch(col, f"BioConsRib_{ci}", polar(deg, 76.5 - ci * 1.4, 2.5 + ci * 4.5), 18.0, 8.8, 1.2, 1.4, mats["Copper"], mats["Gold24K"], yaw_deg=deg, segments=8)

    return col


# ==============================================================================
# 06: FLOOR 3 (+94Y) UPPER TOWER STORY, SPIRAL TURN 3, T4/T5 BASTIONS & GRAPPLE RING LINE!
# ==============================================================================
def build_06_battery_high(mats: Dict[str, bpy.types.Material]) -> Tuple[bpy.types.Collection, List[Vec3]]:
    col = ensure_collection("06_Land_BatteryHigh_T4T5")

    # FLOOR 2 -> FLOOR 3 TOWER STORY (Y=+62 -> +94, R=48 -> 42) + FLOOR 3 -> SUMMIT DRUM (Y=+94 -> +126, R=40 -> 32)!
    make_tower_drum(col, "TowerFloor2_Story", 61.6, 94.0, 48.0, 42.0, mats["VolcanicIron"], mats["DarkSlate"], mats["GlowAmber"], sides=16, seed=61, buttresses=8)
    make_tower_drum(col, "TowerFloor3_Crown", 93.6, 126.0, 40.0, 32.0, mats["CelestialIndigo"], mats["CelestialIndigo"], mats["Gold24K"], sides=16, seed=62, buttresses=8)

    # WIDE 13-STUD SPIRAL RAMP TURN 3 wrapping around Floor 2->3->Summit (355 -> 505 deg = FULL 363-DEG TOWER SPIRAL!, Y=+62 -> +104)!
    _, wp3 = make_spiral_ramp(
        col, "Helix_UpperTower", (0, 0),
        deg_start=355.0, deg_end=505.0,
        r_start=56.0, r_end=40.0,
        y_start=62.0, y_end=104.0,
        width=13.0, thickness=3.6,
        mat_deck=mats["LimestoneWarm"], mat_rail=mats["Gold24K"], mat_glow=mats["GlowGold"],
        segments=20,
    )

    make_battlement_turret(col, "BastionT4", polar(324, 62, 80.0), 13.5, 36.0, mats["VolcanicIron"], mats["Gold24K"], mats["GlowAmber"])
    make_battlement_turret(col, "BastionT5", polar(256, 56, 98.0), 13.5, 34.0, mats["VolcanicIron"], mats["Gold24K"], mats["GlowGold"])

    # Twin Harbor Gate Towers framing North Viaduct (X=±20, Z=-84)
    for sgn, tag in ((-1.0, "W"), (1.0, "E")):
        tx = sgn * 20.0
        make_box(col, f"GateTowerBase_{tag}", (tx, 20.0, -84), (11.0, 40.0, 11.0), mats["LimestoneWarm"], bevel=0.20)
        make_box(col, f"GateTowerTrim_{tag}", (tx, 40.6, -84), (12.4, 1.6, 12.4), mats["BrushedBrass"])
        make_cylinder(col, f"GateTowerRoof_{tag}", (tx, 48.0, -84), 8.2, 0.5, 12.5, mats["Terracotta"], segments=4, rot_deg=(0, 45, 0), smooth=False)
        make_sphere(col, f"GateTowerBeacon_{tag}", (tx, 55.0, -84), 1.5, mats["GlowGold"], u_segs=10, v_segs=8)
    make_arch(col, "GateBridgeArch", (0, 12.0, -84), 31.0, 9.0, 2.8, 5.2, mats["LimestoneWarm"], mats["BrushedBrass"])

    # 4 Cleanly Spaced Brass Grapple Rings climbing straight up the South Face of the Tower from Spawn (Y=24 -> 56 -> 88 -> 118)!
    for gi, (deg, r, y) in enumerate([(96, 62, 26), (82, 58, 58), (96, 50, 90), (88, 42, 118)]):
        gp = polar(deg, r, y)
        make_torus_ring(col, f"TowerGrappleRing_{gi}", gp, 5.6, 0.72, mats["Gold24K"], major_segs=18, minor_segs=8, rot_deg=(90, 0, 0))
        make_sphere(col, f"TowerGrappleCore_{gi}", gp, 1.35, mats["GlowAmber"], u_segs=8, v_segs=6)

    return col, wp3


# ==============================================================================
# 07: FLOOR 4 (+126Y) CELESTIAL SUMMIT OBSERVATORY CROWNING THE 5-STORY TOWER!
# ==============================================================================
def build_07_summit(mats: Dict[str, bpy.types.Material]) -> bpy.types.Collection:
    col = ensure_collection("07_Land_Summit_T5")

    make_cylinder(col, "SummitGoldRim", (0, 126.5, 0), 34.5, 34.5, 0.85, mats["Gold24K"], segments=24)
    make_cylinder(col, "SummitIndigoFloor", (0, 126.9, 0), 31.5, 31.5, 0.45, mats["CelestialIndigo"], segments=24)
    p_end = polar(505, 40, 104)
    make_stairs(col, "HelixToSummitBridge", p_end, polar(125, 30, 126), 9.0, mats["WhiteMarble"], mats["Gold24K"], steps=14)

    # Live 3D World-Shift Orrery on North Summit Overlook
    make_cylinder(col, "OrreryPedestal", (0, 129.4, -22), 4.4, 3.8, 5.0, mats["CelestialIndigo"], segments=12)
    make_sphere(col, "OrrerySun", (0, 137.0, -22), 3.4, mats["GlowCyan"], u_segs=14, v_segs=10)
    make_torus_ring(col, "OrreryOrbit1", (0, 137.0, -22), 7.0, 0.36, mats["Gold24K"], major_segs=20, minor_segs=6, rot_deg=(24, 0, 15))
    make_torus_ring(col, "OrreryOrbit2", (0, 137.0, -22), 9.2, 0.32, mats["GlowViolet"], major_segs=20, minor_segs=6, rot_deg=(-20, 30, -18))

    # 3 Physical Relic Pedestals proudly visible along the South Summit Rim!
    for ri, (rx, rz, rmat) in enumerate([(-16, 20, mats["GlowCyan"]), (0, 24, mats["GlowGold"]), (16, 20, mats["GlowViolet"])]):
        make_cylinder(col, f"RelicPed_{ri}", (rx, 129.2, rz), 3.4, 2.8, 4.8, mats["CelestialIndigo"], segments=8, smooth=False)
        make_cylinder(col, f"RelicCrystal_{ri}", (rx, 135.2, rz), 1.7, 0.32, 5.8, rmat, segments=6, smooth=False)

    return col


# ==============================================================================
# TIER-SEPARATED UPGRADE PROPS (FULL TOWER SCALE)
# ==============================================================================
def build_upgrade_props(mats: Dict[str, bpy.types.Material]) -> Dict[int, bpy.types.Collection]:
    tier_cols = {
        1: ensure_collection("11_Upgrades_T1"),
        2: ensure_collection("12_Upgrades_T2"),
        3: ensure_collection("13_Upgrades_T3"),
        4: ensure_collection("14_Upgrades_T4"),
        5: ensure_collection("15_Upgrades_T5"),
    }
    zone_mat = {
        "chamber": mats["GlowEmerald"],
        "armory":  mats["GlowCyan"],
        "launch":  mats["GlowAmber"],
        "utility": mats["GlowGold"],
    }

    for p in PAD_LAYOUT:
        if p["kind"] == "land":
            continue
        t = p["tier"]
        col = tier_cols[t]
        pid = p["id"]
        px, py, pz = p["pos"]
        before_objs = set(col.objects)
        accent = mats["GlowViolet"] if t == 5 and p["zone"] != "launch" else zone_mat[p["zone"]]

        if p["kind"] == "vat":
            make_torus_ring(col, f"{pid}_Pit", (px, py + 0.7, pz), 7.4, 0.85, mats["Copper"], major_segs=18, minor_segs=6)
            make_cylinder(col, f"{pid}_Base", (px, py + 1.8, pz), 6.2, 5.8, 3.0, mats["Verdigris"], segments=16)
            make_cylinder(col, f"{pid}_Glass", (px, py + 10.6, pz), 5.0, 5.0, 15.0, mats["BioGlass"], segments=16)
            make_cylinder(col, f"{pid}_Core", (px, py + 10.6, pz), 2.0, 2.0, 11.4, mats["GlowCyan"], segments=12)
            make_cylinder(col, f"{pid}_Cap", (px, py + 18.8, pz), 6.6, 5.8, 2.0, mats["Copper"], segments=16)

        elif p["kind"] == "megavat":
            make_cylinder(col, f"{pid}_RotBase", (px, py + 1.5, pz), 12.2, 11.6, 3.0, mats["Verdigris"], segments=16)
            for vi in range(3):
                ang = math.radians(vi * 120.0 + 30.0)
                vx, vz = px + math.cos(ang) * 5.8, pz + math.sin(ang) * 5.8
                make_cylinder(col, f"{pid}_Pod_{vi}", (vx, py + 10.2, vz), 3.5, 3.5, 14.5, mats["BioGlass"], segments=12)
                make_cylinder(col, f"{pid}_Core_{vi}", (vx, py + 10.2, vz), 1.4, 1.4, 11.4, mats["GlowEmerald"], segments=10)
            make_cylinder(col, f"{pid}_Cornice", (px, py + 18.2, pz), 13.2, 13.2, 1.8, mats["Copper"], segments=18)
            make_sphere(col, f"{pid}_Dome", (px, py + 19.2, pz), 11.6, mats["Verdigris"], scale=(1.0, 0.72, 1.0), u_segs=16, v_segs=10)
            make_sphere(col, f"{pid}_Finial", (px, py + 29.0, pz), 2.2, mats["GlowGold"], u_segs=12, v_segs=8)

        elif p["kind"] == "gate":
            gate_glow = {1: mats["GlowEmerald"], 2: mats["GlowCyan"], 3: mats["GlowViolet"], 4: mats["GlowAmber"], 5: mats["GlowGold"]}[t]
            gate_frame = mats["Copper"] if t <= 2 else (mats["DarkSlate"] if t <= 4 else mats["CelestialIndigo"])
            gate_trim = mats["Verdigris"] if t <= 2 else (mats["BrushedBrass"] if t <= 4 else mats["Gold24K"])
            yaw = float(p.get("deg", 180.0))
            make_arch(col, f"{pid}_Arch", (px, py, pz), 14.5, 8.5, 2.0, 2.6, gate_frame, gate_trim, yaw_deg=yaw, segments=8)
            make_torus_ring(col, f"{pid}_Portal", (px, py + 7.8, pz), 5.8, 0.50, gate_glow, major_segs=16, minor_segs=6, rot_deg=(90, yaw, 0))

        elif p["kind"] == "mine_t1":
            # Amethyst Gem Mine Tunnel carved right into the lower Tower cliff face!
            make_box(col, f"{pid}_RockArch", (px, py + 6.8, pz), (16.5, 13.6, 11.5), mats["BasaltCliff"], rot_deg=(0, -40, 0), bevel=0.35)
            make_box(col, f"{pid}_TunnelVoid", (px + 2.8, py + 5.2, pz + 3.4), (9.2, 9.6, 1.6), mats["Obsidian"], rot_deg=(0, -40, 0))
            for sgn in (-4.8, 4.8):
                make_box(col, f"{pid}_TimberPost_{sgn}", (px + 2.8 + sgn * 0.75, py + 5.6, pz + 3.4 - sgn * 0.65), (1.6, 11.0, 1.6), mats["WarmTimber"], rot_deg=(0, -40, 0))
            make_box(col, f"{pid}_TimberBeam", (px + 3.0, py + 11.2, pz + 3.6), (12.8, 1.8, 2.0), mats["WarmTimber"], rot_deg=(0, -40, 0))
            for ci, (cx, cy, cz) in enumerate([(1.2, 2.6, 4.8), (4.5, 3.2, 2.2), (2.8, 8.8, 3.6)]):
                make_cylinder(col, f"{pid}_GemVein_{ci}", (px + cx, py + cy, pz + cz), 1.5, 0.25, 4.5, mats["GlowViolet"], segments=6, rot_deg=(20, ci * 40, 15), smooth=False)

        elif p["kind"] == "mine_t2":
            make_box(col, f"{pid}_TrackBed", (px, py + 0.4, pz), (14.0, 0.8, 10.0), mats["DarkSlate"])
            make_box(col, f"{pid}_CartBody", (px, py + 3.2, pz), (8.6, 4.4, 5.8), mats["Steel"], bevel=0.18)
            for ci, ox in enumerate((-2.2, 0.0, 2.2)):
                make_cylinder(col, f"{pid}_CartGem_{ci}", (px + ox, py + 6.4, pz), 1.6, 0.30, 4.4, mats["GlowViolet"], segments=6, rot_deg=(12 * (ci - 1), 30 * ci, 0), smooth=False)
            make_arch(col, f"{pid}_HoistFrame", (px, py, pz), 12.0, 9.5, 1.2, 1.4, mats["WarmTimber"], mats["BrushedBrass"], yaw_deg=0.0, segments=6)

        elif p["kind"] == "mine_t3":
            make_box(col, f"{pid}_DrillBase", (px, py + 1.0, pz), (14.0, 2.0, 14.0), mats["Obsidian"], bevel=0.20)
            make_cylinder(col, f"{pid}_DrillCone", (px, py + 8.6, pz), 4.4, 0.6, 12.5, mats["BrushedBrass"], segments=12, rot_deg=(180, 0, 0))
            make_cylinder(col, f"{pid}_CoreGlow", (px, py + 10.5, pz), 2.5, 2.5, 9.5, mats["GlowViolet"], segments=10)
            make_cylinder(col, f"{pid}_Stack", (px + 4.4, py + 13.0, pz - 3.0), 1.6, 1.2, 17.5, mats["VolcanicIron"], segments=10)

        elif p["kind"] == "crown":
            make_cylinder(col, "SolarAltarBase", (px, py + 1.2, pz), 13.0, 12.0, 2.4, mats["CelestialIndigo"], segments=16)
            make_torus_ring(col, "SolarRing1", (px, py + 21.0, pz), 15.0, 1.05, mats["Gold24K"], major_segs=24, minor_segs=8, rot_deg=(75, 0, 15))
            make_torus_ring(col, "SolarRing2", (px, py + 21.0, pz), 11.8, 0.85, mats["GlowGold"], major_segs=24, minor_segs=8, rot_deg=(18, 35, 65))
            make_torus_ring(col, "SolarRing3", (px, py + 21.0, pz), 18.0, 0.72, mats["Gold24K"], major_segs=24, minor_segs=8, rot_deg=(90, 45, 0))
            make_sphere(col, "SolarCore", (px, py + 21.0, pz), 5.6, mats["GlowGold"], u_segs=16, v_segs=12)
            make_cylinder(col, "SolarSkyBeam", (px, py + 80.0, pz), 3.0, 1.4, 118.0, mats["GlowGold"], segments=12)

        elif p["kind"] == "gemspire":
            make_cylinder(col, f"{pid}_Base", (px, py + 3.0, pz), 6.5, 5.4, 6.0, mats["CelestialIndigo"], segments=8, smooth=False)
            make_cylinder(col, f"{pid}_Crystal", (px, py + 18.0, pz), 4.6, 0.5, 25.0, mats["GlowViolet"], segments=6, smooth=False)
            make_cylinder(col, f"{pid}_Beam", (px, py + 72.0, pz), 1.6, 0.75, 92.0, mats["GlowViolet"], segments=10)

        elif p["kind"] == "launcher":
            b_len = {2: 14.0, 3: 17.0, 4: 20.0, 5: 23.5}[t]
            b_rad = {2: 2.0, 3: 2.4, 4: 2.9, 5: 3.4}[t]
            elev = {2: 24.0, 3: 28.0, 4: 34.0, 5: 40.0}[t]
            tier_glow = {2: mats["GlowCyan"], 3: mats["GlowViolet"], 4: mats["GlowAmber"], 5: mats["GlowGold"]}[t]
            make_cylinder(col, f"{pid}_Turret", (px, py + 1.5, pz), 7.2, 6.6, 3.0, mats["VolcanicIron"], segments=12)
            for sgn in (-3.8, 3.8):
                make_box(col, f"{pid}_Cheek_{sgn}", (px + sgn, py + 3.8, pz), (1.8, 4.4, 7.2), mats["Obsidian"])
            make_cylinder(col, f"{pid}_Barrel", (px, py + 7.2, pz - b_len * 0.32), b_rad, b_rad * 0.82, b_len, mats["VolcanicIron"], segments=14, rot_deg=(90 - elev, 0, 0))
            make_torus_ring(col, f"{pid}_Muzzle", (px, py + 7.2 + math.sin(math.radians(elev)) * b_len * 0.45, pz - math.cos(math.radians(elev)) * b_len * 0.72), b_rad * 1.15, 0.55, tier_glow, major_segs=14, minor_segs=6, rot_deg=(90 - elev, 0, 0))

        elif p["kind"] == "overclock":
            make_box(col, f"{pid}_Ped", (px, py + 0.7, pz), (11.5, 1.4, 11.5), mats["Verdigris"], bevel=0.14)
            make_cylinder(col, f"{pid}_Core", (px, py + 18.0, pz), 2.6, 1.5, 33.0, mats["Copper"], segments=12)
            for ti, ty in enumerate((9.0, 15.0, 21.0, 27.0)):
                make_torus_ring(col, f"{pid}_Coil_{ti}", (px, py + ty, pz), 5.8 - ti * 0.65, 0.58, mats["GlowGold"], major_segs=16, minor_segs=6)
            make_sphere(col, f"{pid}_Orb", (px, py + 36.0, pz), 3.8, mats["GlowGold"], u_segs=14, v_segs=10)

        else:
            ped_mat = mats["CobaltBlue"] if p["zone"] == "armory" else (mats["Obsidian"] if p["zone"] == "utility" else mats["Verdigris"])
            make_box(col, f"{pid}_Ped", (px, py + 0.65, pz), (8.8, 1.3, 8.8), ped_mat, bevel=0.14)
            make_box(col, f"{pid}_Trim", (px, py + 1.40, pz), (7.8, 0.28, 7.8), accent)
            if pid == "self_tether":
                make_cylinder(col, f"{pid}_Mast", (px, py + 11.5, pz), 2.1, 1.1, 20.0, mats["WhiteMarble"], segments=4, smooth=False)
                make_box(col, f"{pid}_Boom", (px + 3.2, py + 21.0, pz), (8.8, 1.3, 1.5), mats["CobaltBlue"])
                make_sphere(col, f"{pid}_Anchor", (px + 7.0, py + 16.2, pz), 1.8, mats["GlowCyan"], u_segs=10, v_segs=8)
            elif p["zone"] == "armory":
                make_box(col, f"{pid}_Rack", (px, py + 4.6, pz), (5.2, 6.2, 2.2), mats["WhiteMarble"], bevel=0.10)
                make_torus_ring(col, f"{pid}_Halo", (px, py + 6.4, pz), 3.0, 0.38, accent, major_segs=14, minor_segs=6, rot_deg=(90, 0, 0))
            else:
                make_cylinder(col, f"{pid}_Drum", (px, py + 5.2, pz), 2.8, 2.8, 7.4, mats["Gold24K"], segments=14)
                make_cylinder(col, f"{pid}_Cap", (px, py + 9.2, pz), 3.2, 3.2, 0.95, mats["Terracotta"], segments=14)

        for o in set(col.objects) - before_objs:
            o["parent_land"] = p["land"]

    return tier_cols


def build_render_backdrop(mats: Dict[str, bpy.types.Material]) -> bpy.types.Collection:
    col = ensure_collection("99_RenderBackdrop")
    make_box(col, "OceanPlane", (0, -108.0, -60), (4200.0, 2.0, 4200.0), mats["OceanDeep"])
    make_tapered_crag(col, "DistantTowerCrag", (0, -480), -28.0, 62.0, 62.0, 80.0, mats["BasaltCliff"], mats["Limestone"], None, seed=99, sides=12)
    make_cylinder(col, "DistantTowerBody1", (0, 16.0, -480), 38.0, 32.0, 88.0, mats["LimestoneWarm"], segments=16)
    make_cylinder(col, "DistantTowerBody2", (0, 92.0, -480), 28.0, 22.0, 72.0, mats["Limestone"], segments=16)
    make_torus_ring(col, "DistantTowerCrown", (0, 148.0, -480), 24.0, 2.0, mats["Gold24K"], major_segs=20, minor_segs=8, rot_deg=(75, 0, 20))
    make_sphere(col, "DistantTowerSun", (0, 148.0, -480), 8.5, mats["GlowGold"], u_segs=14, v_segs=10)
    return col


def setup_lighting_and_render(scene: bpy.types.Scene, use_eevee_gpu: bool = True):
    if use_eevee_gpu:
        scene.render.engine = "BLENDER_EEVEE"
        if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 32
    else:
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 28
        scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -0.35

    world = bpy.data.worlds.new("SkyCitadelWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "PREETHAM"
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(32.0)
        sky.sun_rotation = math.radians(145.0)
    bg.inputs["Strength"].default_value = 0.24
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_data = bpy.data.lights.new("Sun", type="SUN")
    sun_data.energy = 2.8
    sun_data.color = (1.0, 0.94, 0.82)
    sun_obj = bpy.data.objects.new("Sun", sun_data)
    sun_obj.rotation_euler = (math.radians(46), math.radians(18), math.radians(-35))
    scene.collection.objects.link(sun_obj)


def set_camera(scene: bpy.types.Scene, pos_r: Vec3, look_r: Vec3, lens: float = 28.0):
    cam = bpy.data.objects.get("MockupCam")
    if cam is None:
        cam_data = bpy.data.cameras.new("MockupCam")
        cam = bpy.data.objects.new("MockupCam", cam_data)
        scene.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.clip_end = 4000.0
    bp, bt = r2b(*pos_r), r2b(*look_r)
    cam.location = bp
    cam.rotation_euler = (bt - bp).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam


def set_stage_visibility(active_names: List[str]):
    active_set = set(active_names)
    for col in bpy.data.collections:
        hide = col.name not in active_set
        col.hide_render = hide
        col.hide_viewport = hide
        for obj in col.objects:
            parent_land = obj.get("parent_land")
            obj_hide = hide or (parent_land is not None and parent_land not in active_set)
            obj.hide_render = obj_hide
            obj.hide_viewport = obj_hide


def export_collection_glb(col: bpy.types.Collection, out_path: Path):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in col.objects:
        if obj.type == "MESH":
            obj.select_set(True)
    if not bpy.context.selected_objects:
        return
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--export", action="store_true")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args(argv)

    clear_scene()
    mats = build_palette()

    c0 = build_00_starter(mats)
    c1, wp1 = build_01_foundry(mats)
    c2 = build_02_armory(mats)
    c3 = build_03_vault(mats)
    c4, wp2 = build_04_battery_mid(mats)
    c5 = build_05_foundry_upper(mats)
    c6, wp3 = build_06_battery_high(mats)
    c7 = build_07_summit(mats)
    land_cols = [c0, c1, c2, c3, c4, c5, c6, c7]
    tier_cols = build_upgrade_props(mats)
    backdrop_col = build_render_backdrop(mats)
    all_export_cols = land_cols + [tier_cols[t] for t in (1, 2, 3, 4, 5)]

    stats: Dict[str, Dict[str, int]] = {}
    if args.validate:
        print("=== BLENDER MESH VALIDATION REPORT (5-STORY VERTICAL SPIRAL TOWER) ===")
        for col in all_export_cols:
            st = validate_collection(col)
            stats[col.name] = st
            print(f"  {col.name:28s} | objs={st['objects']:3d} | tris={st['triangles']:5d} | non_manifold={st['non_manifold_edges']}")

    if args.export:
        GLB_DIR.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS_DIR / "sky_crag_master.blend"))
        for col in all_export_cols:
            col.hide_viewport = False
            col.hide_render = False
            export_collection_glb(col, GLB_DIR / f"{col.name}.glb")
        manifest = {
            "design": "5-Story Vertical Multi-Vat Spiral Base Tower (Zero Flat Sprawl + Exclusive Gem Mine)",
            "coordinate_system": "Roblox baseCF local studs (+X East, +Y Up, -Z North)",
            "collections": stats,
            "clone_helix_waypoints": {"turn1_foundry": wp1, "turn2_mid": wp2, "turn3_apex": wp3},
            "pads": PAD_LAYOUT,
        }
        (ASSETS_DIR / "base_manifest.json").write_text(json.dumps(manifest, indent=2))
        print(f"Exported {len(all_export_cols)} GLBs + sky_crag_master.blend + base_manifest.json to {ASSETS_DIR}")

    if args.render:
        RENDER_DIR.mkdir(parents=True, exist_ok=True)
        scene = bpy.context.scene
        setup_lighting_and_render(scene, use_eevee_gpu=not args.cpu)

        # Stage 1: Starter ($0 — 1-Story Tower Keep!)
        set_stage_visibility(["00_Land_Starter", "11_Upgrades_T1", backdrop_col.name])
        set_camera(scene, (175, 118, 195), (0, 16, 0), lens=30.0)
        scene.render.filepath = str(RENDER_DIR / "tower_stage1_starter.png")
        bpy.ops.render.render(write_still=True)

        # Stage 2: Mid-Game (T2-T3 — 3-Story Tower with Floor 1 Bank/Mine + Floor 2 Wind-Temple!)
        set_stage_visibility([
            "00_Land_Starter", "01_Land_Foundry_T1T2", "02_Land_Armory_T2T3",
            "03_Land_Vault_T1T3", "04_Land_BatteryMid_T2T3",
            "11_Upgrades_T1", "12_Upgrades_T2", "13_Upgrades_T3",
            backdrop_col.name,
        ])
        set_camera(scene, (230, 152, 235), (0, 44, 0), lens=28.0)
        scene.render.filepath = str(RENDER_DIR / "tower_stage2_midgame.png")
        bpy.ops.render.render(write_still=True)

        # Stage 3: Endgame (T5 Apex — Full 5-Story Sky-Tower rising to +126Y Summit!)
        set_stage_visibility([c.name for c in all_export_cols] + [backdrop_col.name])
        set_camera(scene, (275, 185, 275), (0, 68, 0), lens=28.0)
        scene.render.filepath = str(RENDER_DIR / "tower_stage3_endgame.png")
        bpy.ops.render.render(write_still=True)

        # Spawn Eye-Level POV (looking up the 5-Story Spiral Tower & Grapple Ring line from Spawn!)
        set_camera(scene, (0, 8.0, 82), (0, 68, 0), lens=20.0)
        scene.render.filepath = str(RENDER_DIR / "tower_spawn_pov.png")
        bpy.ops.render.render(write_still=True)
        print("Rendered 4 5-Story Vertical Spiral Tower GPU mockups successfully!")


if __name__ == "__main__":
    main()
