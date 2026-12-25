#!/usr/bin/env python3
"""Strictly upgrade-gated parametric room builder for Apex Clone Tycoon v3 (T1..T5).

Ground-truth physics source: /home/james/Documents/Code/grapple-colony/src/colony_physics.hpp
  M_TO_STUDS = 3.57, CELL = 48.0 studs (13.445m), rooms are rw x rh cells (rw, rh in 1..4, area >= 2).

Verified physical upper bounds (colony_physics.hpp, optimal coyote + mash-dash):
  K0 Walk     : max_y =   0.0s ( 0.00m), flat gap =   4.1s ( 1.15m), step_up = 1.75s (0.49m)
  K1 Jumper   : max_y =  19.2s ( 5.37m), flat gap =  46.6s (13.04m, +lip 49.2s)
  K2 Dasher   : max_y =  64.6s (18.10m), flat gap = 213.8s (59.90m mash-dash!),
                dx@dy=58s = 70.0s (+lip 72.6s), dx@dy=60s = 63.6s (+lip 66.3s), dx@dy=62s = 60.4s (+lip 63.1s)
  K3 Leaper   : max_y = 105.3s (29.51m), flat gap = 279.0s (78.16m mash-dash!),
                dx@dy=80s = 140.8s (+lip 143.5s), dx@dy=88s = 132.7s (+lip 135.4s), dx@dy=92s = 120.5s (+lip 123.2s)
  K4 Grappler : tether = 22.0m (78.5s) [GameConfig: 24.0m (85.7s)], no reset_leap, no dash_cancel, dash_cd=1.00s
  K5 Apex     : tether = 32.0m (114.2s), grapple_reset_leap=1, dash_cancel=1, grapple_accel=16.0, dash_cd=0.55s

Exports:
  - tools/upgrade_gate_rooms.txt        (40 canonical 8-direction strict test rooms: T1..T5 x 8 dirs)
  - tools/upgrade_gate_mazes_3seeds.txt (full 3-seed random mazes: seeds 7, 42, 99)
  - tools/upgrade_gate_mazes_sized.txt  (3-seed random mazes filtered to each tier's minimum interior span)
Also verifies zero AABB overlap / Z-fighting (>= 0.25 stud separation on at least one axis for every pair).
"""
from __future__ import annotations

import json
import math
import random
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import room_maze_gen as rmg

M_TO_STUDS = 3.57
CELL = 48.0
MIN_SEP = 0.25  # studs: strict non-overlap / zero Z-fighting clearance

# Box kind matching col::BoxKind in world_defs.hpp
KIND_TERRAIN = 0
KIND_ACCENT = 1
KIND_ANCHOR = 2


# ---------- Parametric Gate Constants (in studs) ----------
GATE_PARAMS = {
    # T1 Jumper: K0 Walk max gap = 4.1s, step up = 1.75s
    1: dict(sp=18.0, gp=20.0, gap_min=14.0, gap_max=26.0, dy=0.0, step_dy=4.0, min_diag=30.0),
    # T2 Dasher: K1 Jumper max flat = 49.2s, max_y = 19.2s
    2: dict(sp=18.0, gp=22.0, gap_flat=58.0, gap_turn=48.0, dy_turn=24.0, min_diag=72.0),
    # T3 Leaper: K2 Dasher max@dy=60s = 66.3s (+lip), max_y = 64.6s (min_cd=96s covers diagonals too!)
    3: dict(sp=12.0, gp=26.0, gap=68.0, dy=60.0, dy_tight=66.0, gap_tight=44.0, min_cd=96.0),
    # T4 Grappler: K3 Leaper max@dy=92s = 123.2s (+lip), max_y = 105.3s
    4: dict(sp=18.0, gp=28.0, gap=140.0, dy=92.0, dy_tight=112.0, pylon_off=12.5, pylon_w=7.9, pylon_h=42.8, min_cd=163.0),
    # T5 Apex: K4 (both 22m & GameConfig 24m, no reset_leap, hang-recharge-dash) = UB 0_PROV & SCR 0/8!
    # mid_anchor -> goal edge > 32m, K3(22m) -> goal front > 26m (>> 24m)!
    5: dict(sp=18.0, gp=26.0, gap=160.0, dy=174.0, mid_frac=0.24, mid_ay=164.0, mid_sz=(8.9, 5.4, 8.9),
            cap_h=56.0, cap_gap=1.8, goal_anc_h=18.0, goal_anc_sz=(14.3, 5.7, 14.3), min_cd=182.0),
}

DIRS_8 = [
    ("E",  1.0,  0.0),
    ("W", -1.0,  0.0),
    ("S",  0.0,  1.0),
    ("N",  0.0, -1.0),
    ("SE", math.sqrt(0.5),  math.sqrt(0.5)),
    ("NE", math.sqrt(0.5), -math.sqrt(0.5)),
    ("SW", -math.sqrt(0.5),  math.sqrt(0.5)),
    ("NW", -math.sqrt(0.5), -math.sqrt(0.5)),
]


def add_box(boxes: list, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float,
            mat: str = "stone", kind: int = KIND_TERRAIN) -> None:
    boxes.append({
        "cx": round(cx, 3), "cy": round(cy, 3), "cz": round(cz, 3),
        "sx": round(sx, 3), "sy": round(sy, 3), "sz": round(sz, 3),
        "m": mat, "kind": kind,
    })


def aabb_min_sep(a: dict, b: dict) -> float:
    """Return signed separation distance (>0 separated, <0 overlapping) on the maximally separating axis."""
    dx = max(abs(a["cx"] - b["cx"]) - 0.5 * (a["sx"] + b["sx"]), 0.0)
    dy = max(abs(a["cy"] - b["cy"]) - 0.5 * (a["sy"] + b["sy"]), 0.0)
    dz = max(abs(a["cz"] - b["cz"]) - 0.5 * (a["sz"] + b["sz"]), 0.0)
    sep = max(dx, dy, dz)
    if sep > 0.0:
        return sep
    # Overlapping on all 3 axes -> return negative minimum penetration
    ox = 0.5 * (a["sx"] + b["sx"]) - abs(a["cx"] - b["cx"])
    oy = 0.5 * (a["sy"] + b["sy"]) - abs(a["cy"] - b["cy"])
    oz = 0.5 * (a["sz"] + b["sz"]) - abs(a["cz"] - b["cz"])
    return -min(ox, oy, oz)


def check_no_overlaps(boxes: list, room_label: str) -> list[str]:
    issues = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            sep = aabb_min_sep(boxes[i], boxes[j])
            if sep < MIN_SEP:
                issues.append(f"{room_label}: box {i}({boxes[i]['m']}) vs {j}({boxes[j]['m']}) sep={sep:.3f} < {MIN_SEP}")
    return issues


def half_extent_along(sx: float, sz: float, ux: float, uz: float) -> float:
    """Exact center-to-edge distance of an axis-aligned rectangle (sx, sz) along unit ray (ux, uz)."""
    tx = (0.5 * sx / abs(ux)) if abs(ux) > 1e-6 else 1e9
    tz = (0.5 * sz / abs(uz)) if abs(uz) > 1e-6 else 1e9
    return min(tx, tz)


def door_world_pos(r: int, c: int, side: str, base_y: float, inset: float = 0.0) -> tuple[float, float, float]:
    cx = (c + 0.5) * CELL
    cz = (r + 0.5) * CELL
    half = CELL * 0.5 - inset
    if side == "U":
        return (cx, base_y, cz - half)
    if side == "D":
        return (cx, base_y, cz + half)
    if side == "L":
        return (cx - half, base_y, cz)
    return (cx + half, base_y, cz)


def box_to_m(b: dict) -> dict:
    return {
        "x0": (b["cx"] - 0.5 * b["sx"]) / M_TO_STUDS,
        "x1": (b["cx"] + 0.5 * b["sx"]) / M_TO_STUDS,
        "y0": (b["cy"] - 0.5 * b["sy"]) / M_TO_STUDS,
        "y1": (b["cy"] + 0.5 * b["sy"]) / M_TO_STUDS,
        "z0": (b["cz"] - 0.5 * b["sz"]) / M_TO_STUDS,
        "z1": (b["cz"] + 0.5 * b["sz"]) / M_TO_STUDS,
        "kind": b["kind"],
    }


def build_core_gate_geometry(tier: int, sx: float, sz: float, ux: float, uz: float,
                             base_y: float, avail_cd: float, arch: str,
                             use_tight_fallback: bool = False) -> tuple[list, tuple, tuple, float, bool]:
    """Build exact parametric strictly upgrade-gated segment starting at (sx, base_y, sz) along (ux, uz).
    Returns: (boxes, start_feet_studs, goal_feet_studs, edge_gap_studs, needs_min_size).
    Note: start_feet_studs and goal_feet_studs use feet Y = surface_top + 0.18 studs (+0.05m), matching colony_physics.hpp.
    """
    boxes: list = []
    px, pz = -uz, ux
    needs_min_size = False

    if tier == 1:
        p = GATE_PARAMS[1]
        sp, gp = p["sp"], p["gp"]
        s_half = half_extent_along(sp, sp, ux, uz)
        g_half = half_extent_along(gp, gp, ux, uz)
        max_gap = avail_cd - s_half - g_half
        if max_gap >= 40.0:
            # Multi-hop stepping stones tuned to jumper.col1 100% sweet spot (gap 18..28s, generous 24x24 pads!)
            step_pad = 24.0
            m_half = half_extent_along(step_pad, step_pad, ux, uz)
            hops = max(2, int(math.ceil(avail_cd / (26.0 + 2.0 * m_half))))
            cd = avail_cd
            dy = p["step_dy"] if arch in ("twin_terrace", "split_mezzanine") else 0.0
            add_box(boxes, sx, base_y - 2.0, sz, sp, 4.0, sp, "sand", KIND_TERRAIN)
            gx, gz = sx + ux * cd, sz + uz * cd
            add_box(boxes, gx, base_y + dy - 2.0, gz, gp, 4.0, gp, "sand", KIND_TERRAIN)
            for i in range(1, hops):
                t = i / hops
                iy = base_y + dy * t
                add_box(boxes, sx + ux * cd * t, iy - 2.0, sz + uz * cd * t, step_pad, 4.0, step_pad, "sand", KIND_TERRAIN)
            edge_gap = round(cd / hops - 2.0 * m_half, 1)
            # Goal at surface + 0.18s (+0.05m feet Y)
            return boxes, (sx, base_y + 0.18, sz), (gx, base_y + dy + 0.18, gz), edge_gap, False
        # Single-gap jump (works even for tiny corner-turn span=33.9s -> gap ~15..24s!)
        if max_gap < 10.0:
            sp = gp = 12.0
            s_half = half_extent_along(sp, sp, ux, uz)
            g_half = s_half
        edge_gap = max(10.0, avail_cd - s_half - g_half)
        cd = s_half + edge_gap + g_half
        gx, gz = sx + ux * cd, sz + uz * cd
        add_box(boxes, sx, base_y - 2.0, sz, sp, 4.0, sp, "sand", KIND_TERRAIN)
        add_box(boxes, gx, base_y - 2.0, gz, gp, 4.0, gp, "sand", KIND_TERRAIN)
        return boxes, (sx, base_y + 0.18, sz), (gx, base_y + 0.18, gz), round(edge_gap, 1), False

    if tier == 2:
        p = GATE_PARAMS[2]
        sp, gp = p["sp"], p["gp"]
        s_half = half_extent_along(sp, sp, ux, uz)
        g_half = half_extent_along(gp, gp, ux, uz)
        if not use_tight_fallback and avail_cd >= s_half + p["gap_flat"] + g_half:
            edge_gap = min(72.0, max(p["gap_flat"], avail_cd - s_half - g_half))
            # For very long rooms (> 110s span), keep each dash hop <= 70s with flat steel island
            if avail_cd > 108.0:
                mid_pad = 20.0
                m_half = half_extent_along(mid_pad, mid_pad, ux, uz)
                hops = max(2, int(math.ceil(avail_cd / 90.0)))
                cd = avail_cd
                add_box(boxes, sx, base_y - 2.0, sz, sp, 4.0, sp, "sand", KIND_TERRAIN)
                gx, gz = sx + ux * cd, sz + uz * cd
                add_box(boxes, gx, base_y - 2.0, gz, gp, 4.0, gp, "steel", KIND_TERRAIN)
                for i in range(1, hops):
                    t = i / hops
                    add_box(boxes, sx + ux * cd * t, base_y - 2.0, sz + uz * cd * t, mid_pad, 4.0, mid_pad, "steel", KIND_TERRAIN)
                edge_gap = round(cd / hops - 2.0 * m_half, 1)
                if edge_gap < 56.0:
                    # Drop down to 2 hops or direct gap so EVERY hop is strictly >= 56s!
                    hops = max(1, int(avail_cd // (56.0 + 2.0 * m_half)))
                    boxes = boxes[:2]
                    for i in range(1, hops):
                        t = i / hops
                        add_box(boxes, sx + ux * cd * t, base_y - 2.0, sz + uz * cd * t, mid_pad, 4.0, mid_pad, "steel", KIND_TERRAIN)
                    edge_gap = round(cd / hops - 2.0 * m_half, 1)
                return boxes, (sx, base_y + 0.18, sz), (gx, base_y + 0.18, gz), edge_gap, False
            cd = s_half + edge_gap + g_half
            gx, gz = sx + ux * cd, sz + uz * cd
            add_box(boxes, sx, base_y - 2.0, sz, sp, 4.0, sp, "sand", KIND_TERRAIN)
            add_box(boxes, gx, base_y - 2.0, gz, gp, 4.0, gp, "steel", KIND_TERRAIN)
            return boxes, (sx, base_y + 0.18, sz), (gx, base_y + 0.18, gz), round(edge_gap, 1), False
        # Tight corner-turn / short span fallback: elevated Dash Deck dy=+22s (> K1 max_y=19.2s!) + gap~46..52s!
        dy = 22.0
        sp2, gp2 = 12.0, 18.0
        sh2, gh2 = half_extent_along(sp2, sp2, ux, uz), half_extent_along(gp2, gp2, ux, uz)
        edge_gap = max(24.0, min(52.0, avail_cd - sh2 - gh2))
        cd = sh2 + edge_gap + gh2
        gx, gz = sx + ux * cd, sz + uz * cd
        add_box(boxes, sx, base_y - 2.0, sz, sp2, 4.0, sp2, "sand", KIND_TERRAIN)
        add_box(boxes, gx, base_y + dy - 2.0, gz, gp2, 4.0, gp2, "steel", KIND_TERRAIN)
        return boxes, (sx, base_y + 0.18, sz), (gx, base_y + dy + 0.18, gz), round(edge_gap, 1), False

    if tier == 3:
        p = GATE_PARAMS[3]
        sp, gp = p["sp"], p["gp"]
        s_half = half_extent_along(sp, sp, ux, uz)
        g_half = half_extent_along(gp, gp, ux, uz)
        if not use_tight_fallback and avail_cd >= s_half + p["gap"] + g_half:
            edge_gap = p["gap"]
            dy = p["dy"]
            cd = s_half + edge_gap + g_half
            gx, gz = sx + ux * cd, sz + uz * cd
            add_box(boxes, sx, base_y - 2.0, sz, sp, 4.0, sp, "sand", KIND_TERRAIN)
            add_box(boxes, gx, base_y + dy - 2.0, gz, gp, 4.0, gp, "steel", KIND_TERRAIN)
            # Goal shifted slightly forward of goal center (-0.35 * g_half) matches leaper.col1 landing sweet spot
            return boxes, (sx, base_y + 0.18, sz), (gx - ux * g_half * 0.35, base_y + dy + 0.18, gz - uz * g_half * 0.35), round(edge_gap, 1), False
        # Tight room fallback (e.g. 1x2): pure vertical shaft dy=+66s (> K2 max_y=64.6s!)
        needs_min_size = True
        dy = p["dy_tight"]
        edge_gap = max(24.0, min(p["gap_tight"], avail_cd - s_half - g_half))
        cd = s_half + edge_gap + g_half
        gx, gz = sx + ux * cd, sz + uz * cd
        add_box(boxes, sx, base_y - 2.0, sz, sp, 4.0, sp, "sand", KIND_TERRAIN)
        add_box(boxes, gx, base_y + dy - 2.0, gz, gp, 4.0, gp, "steel", KIND_TERRAIN)
        return boxes, (sx, base_y + 0.18, sz), (gx, base_y + dy + 0.18, gz), round(edge_gap, 1), needs_min_size

    if tier == 4:
        p = GATE_PARAMS[4]
        sp, gp = p["sp"], p["gp"]
        s_half = half_extent_along(sp, sp, ux, uz)
        g_half = half_extent_along(gp, gp, ux, uz)
        if not use_tight_fallback and avail_cd >= s_half + p["gap"] + g_half:
            edge_gap = p["gap"]
            dy = p["dy"]
            cd = s_half + edge_gap + g_half
            gx, gz = sx + ux * cd, sz + uz * cd
            add_box(boxes, sx, base_y - 2.0, sz, sp, 4.0, sp, "sand", KIND_TERRAIN)
            add_box(boxes, gx, base_y + dy - 2.0, gz, gp, 4.0, gp, "steel", KIND_TERRAIN)
            # 3 twin side-pylon BOX_ANCHOR pairs flanking flight corridor (clear center, non-overlapping!)
            off_w, pw, ph = p["pylon_off"], p["pylon_w"], p["pylon_h"]
            for t in (0.35, 0.62, 0.87):
                ax_c, az_c = sx + ux * cd * t, sz + uz * cd * t
                ay_c = base_y + dy * t + 14.0
                for sgn in (-1.0, 1.0):
                    # Ensure horizontal clearance if pylon reaches near goal deck on steep diagonals
                    p_off = off_w
                    if t > 0.8 and (ay_c - 0.5 * ph) <= base_y + dy + 0.25:
                        p_off = max(off_w, 0.5 * gp + 0.5 * pw + 0.6)
                    # Wait: on straight corridor t=0.87 sits cleanly in front of deck; only widen if overlapping!
                    cand_b = {"cx": ax_c + px * sgn * off_w, "cy": ay_c, "cz": az_c + pz * sgn * off_w, "sx": pw, "sy": ph, "sz": pw}
                    goal_b = boxes[1]
                    if aabb_min_sep(cand_b, goal_b) < MIN_SEP:
                        # Lift cleanly above deck (keep top high) only on that tight corner
                        y_bot = base_y + dy + 0.5
                        y_top = max(ay_c + 0.5 * ph, y_bot + 28.0)
                        add_box(boxes, ax_c + px * sgn * off_w, 0.5 * (y_bot + y_top), az_c + pz * sgn * off_w,
                                pw, y_top - y_bot, pw, "anchor", KIND_ANCHOR)
                    else:
                        add_box(boxes, ax_c + px * sgn * off_w, ay_c, az_c + pz * sgn * off_w,
                                pw, ph, pw, "anchor", KIND_ANCHOR)
            return boxes, (sx, base_y + 0.18, sz), (gx, base_y + dy + 0.18, gz), round(edge_gap, 1), False
        # Tight room fallback (1x2, 2x2, 1x3, 2x3): vertical crane well dy=+112s (> K3 max_y=105.3s!)
        needs_min_size = True
        dy = p["dy_tight"]
        edge_gap = max(24.0, avail_cd - s_half - g_half)
        cd = s_half + edge_gap + g_half
        gx, gz = sx + ux * cd, sz + uz * cd
        add_box(boxes, sx, base_y - 2.0, sz, sp, 4.0, sp, "sand", KIND_TERRAIN)
        add_box(boxes, gx, base_y + dy - 2.0, gz, gp, 4.0, gp, "steel", KIND_TERRAIN)
        off_w, pw, ph = p["pylon_off"], p["pylon_w"], p["pylon_h"]
        for t in (0.35, 0.65, 0.92):
            ax_c, az_c = sx + ux * cd * t, sz + uz * cd * t
            y_top = base_y + dy * t + 14.0 + 0.5 * ph
            y_bot = base_y + dy * t + 14.0 - 0.5 * ph
            if t > 0.85:
                y_bot = max(y_bot, base_y + dy + 0.5)
                y_top = max(y_top, y_bot + 26.0)
            for sgn in (-1.0, 1.0):
                add_box(boxes, ax_c + px * sgn * off_w, 0.5 * (y_bot + y_top), az_c + pz * sgn * off_w,
                        pw, y_top - y_bot, pw, "anchor", KIND_ANCHOR)
        return boxes, (sx, base_y + 0.18, sz), (gx, base_y + dy + 0.18, gz), round(edge_gap, 1), needs_min_size

    # Tier 5 (Apex): Capped non-standable mid-anchor forcing grapple_reset_leap + >120s jump to goal anchor!
    p = GATE_PARAMS[5]
    sp, gp = p["sp"], p["gp"]
    s_half = half_extent_along(sp, sp, ux, uz)
    g_half = half_extent_along(gp, gp, ux, uz)
    dy = p["dy"]
    if not use_tight_fallback and avail_cd >= s_half + p["gap"] + g_half:
        edge_gap = p["gap"]
        cd = s_half + edge_gap + g_half
    else:
        needs_min_size = True
        edge_gap = max(120.0, avail_cd - s_half - g_half) if avail_cd >= 140.0 else max(30.0, avail_cd - s_half - g_half)
        cd = s_half + edge_gap + g_half
    gx, gz = sx + ux * cd, sz + uz * cd
    add_box(boxes, sx, base_y - 2.0, sz, sp, 4.0, sp, "sand", KIND_TERRAIN)
    add_box(boxes, gx, base_y + dy - 2.0, gz, gp, 4.0, gp, "gold", KIND_TERRAIN)

    # Capped mid-anchor at t = 0.22, ay = base_y + 160s (> K2 max_y 64.6s + GameConfig tether 85.7s = 150.3s!)
    msx, msy, msz = p["mid_sz"]
    amx, amz = sx + ux * cd * p["mid_frac"], sz + uz * cd * p["mid_frac"]
    amy = base_y + p["mid_ay"]
    add_box(boxes, amx, amy, amz, msx, msy, msz, "anchor", KIND_ANCHOR)
    # Tall non-standable cap spire sitting cap_gap=1.8s (0.5m << CAPSULE_HEIGHT 1.8m) above mid-anchor!
    # Blocks standing on mid-anchor OR swinging over top to reset leap/jumps in K4!
    cap_bot = amy + 0.5 * msy + p["cap_gap"]
    cap_h = p["cap_h"]
    add_box(boxes, amx, cap_bot + 0.5 * cap_h, amz, msx + 1.8, cap_h, msz + 1.8, "basalt", KIND_ACCENT)

    # Goal-side overhead anchor
    gsx, gsy, gsz = p["goal_anc_sz"]
    add_box(boxes, gx, base_y + dy + p["goal_anc_h"], gz, gsx, gsy, gsz, "anchor", KIND_ANCHOR)

    return boxes, (sx, base_y + 0.18, sz), (gx, base_y + dy + 0.18, gz), round(edge_gap, 1), needs_min_size


def build_directional_suite() -> list[dict]:
    """40 canonical strict upgrade-gate rooms covering all 5 tiers x 8 directions (4 cardinal + 4 diag)."""
    suite = []
    # Representative generous room spans for each tier's clean gate verification (covers diagonals too!)
    canon_cd = {1: 42.0, 2: 78.0, 3: 96.0, 4: 173.0, 5: 186.0}
    canon_sz = {1: (2, 2), 2: (3, 3), 3: (3, 3), 4: (4, 4), 5: (4, 4)}
    for tier in range(1, 6):
        base_y = 24.0 + (tier - 1) * 120.0
        for di, (dname, ux, uz) in enumerate(DIRS_8):
            boxes, start, goal, gap, nms = build_core_gate_geometry(
                tier, 0.0, 0.0, ux, uz, base_y, canon_cd[tier], f"dir_{dname}", False
            )
            label = f"T{tier}_dir_{dname}"
            issues = check_no_overlaps(boxes, label)
            if issues:
                raise RuntimeError("Overlap in directional suite: " + "; ".join(issues))
            n_anc = sum(1 for b in boxes if b["kind"] == KIND_ANCHOR)
            span = math.hypot(goal[0] - start[0], goal[2] - start[2])
            rw, rh = canon_sz[tier]
            suite.append({
                "tier": tier, "room_id": di, "rw": rw, "rh": rh,
                "archetype": f"dir_{dname}", "span_studs": round(span, 1),
                "gap_studs": gap, "needs_min_size": nms, "num_anchors": n_anc,
                "start_m": [round(v / M_TO_STUDS, 3) for v in start],
                "goal_m": [round(v / M_TO_STUDS, 3) for v in goal],
                "kill_y_m": round((base_y - 24.0) / M_TO_STUDS, 3),
                "boxes_studs": boxes,
                "boxes_m": [box_to_m(b) for b in boxes],
            })
    return suite


def build_room_from_maze(tier: int, rm: dict, base_y: float) -> dict:
    """Build strictly upgrade-gated interior for an arbitrary room in room_maze_gen.
    When the doorway-to-doorway span is shorter than the tier's required straight gate span,
    routes the required challenge across the room's longest interior corner-to-corner diagonal!
    """
    r0, c0, rw, rh = rm["r0"], rm["c0"], rm["rw"], rm["rh"]
    x0, x1 = c0 * CELL, (c0 + rw) * CELL
    z0, z1 = r0 * CELL, (r0 + rh) * CELL
    W, D = x1 - x0, z1 - z0
    din, dout = tuple(rm["door_in"]), tuple(rm["door_out"])
    start = door_world_pos(din[0], din[1], din[2], base_y, inset=9.0)
    goal_door = door_world_pos(dout[0], dout[1], dout[2], base_y, inset=9.0)

    dx, dz = goal_door[0] - start[0], goal_door[2] - start[2]
    span = math.hypot(dx, dz)

    # Check longest interior ray from `start` to opposite room corner (inset 10s from wall for pad clearance)
    far_x = x0 + 10.0 if abs(start[0] - x0) > abs(start[0] - x1) else x1 - 10.0
    far_z = z0 + 10.0 if abs(start[2] - z0) > abs(start[2] - z1) else z1 - 10.0
    fdx, fdz = far_x - start[0], far_z - start[2]
    far_span = math.hypot(fdx, fdz)

    p = GATE_PARAMS[tier]
    use_tight = False
    if tier == 1:
        tx, tz, avail_cd = dx, dz, span
    elif tier == 2:
        if span >= p["min_diag"]:
            tx, tz, avail_cd = dx, dz, span
        else:
            tx, tz, avail_cd = fdx, fdz, far_span
            use_tight = (far_span < p["min_diag"])
    else:
        min_cd = p["min_cd"]
        if span >= min_cd:
            tx, tz, avail_cd = dx, dz, span
        elif far_span >= min_cd:
            tx, tz, avail_cd = fdx, fdz, far_span
        else:
            tx, tz, avail_cd = fdx, fdz, far_span
            use_tight = True

    tl = math.hypot(tx, tz)
    ux, uz = (tx / tl, tz / tl) if tl > 1.0 else (1.0, 0.0)
    boxes, st, gl, gap, nms = build_core_gate_geometry(
        tier, start[0], start[2], ux, uz, base_y, avail_cd, rm["archetype"], use_tight
    )
    label = f"T{tier}_rm{rm['id']}_{rw}x{rh}"
    issues = check_no_overlaps(boxes, label)
    if issues:
        raise RuntimeError("Overlap in maze room: " + "; ".join(issues))

    n_anc = sum(1 for b in boxes if b["kind"] == KIND_ANCHOR)
    return {
        "tier": tier, "room_id": rm["id"], "rw": rw, "rh": rh,
        "archetype": rm["archetype"] + ("_SMALL" if nms else ""),
        "span_studs": round(avail_cd, 1),
        "gap_studs": gap, "needs_min_size": nms, "num_anchors": n_anc,
        "start_m": [round(v / M_TO_STUDS, 3) for v in st],
        "goal_m": [round(v / M_TO_STUDS, 3) for v in gl],
        "kill_y_m": round((base_y - 24.0) / M_TO_STUDS, 3),
        "boxes_studs": boxes,
        "boxes_m": [box_to_m(b) for b in boxes],
    }


def write_eval_txt(rooms: list[dict], dst: Path) -> None:
    lines = [str(len(rooms))]
    for er in rooms:
        lines.append(
            f"{er['tier']} {er['room_id']} {er['rw']} {er['rh']} {er['archetype']} "
            f"{er['span_studs']} {er['num_anchors']}"
        )
        lines.append(
            f"{er['start_m'][0]} {er['start_m'][1]} {er['start_m'][2]} "
            f"{er['goal_m'][0]} {er['goal_m'][1]} {er['goal_m'][2]} {er['kill_y_m']}"
        )
        lines.append(str(len(er["boxes_m"])))
        for b in er["boxes_m"]:
            lines.append(
                f"{b['x0']:.4f} {b['x1']:.4f} {b['y0']:.4f} {b['y1']:.4f} "
                f"{b['z0']:.4f} {b['z1']:.4f} {b['kind']}"
            )
    dst.write_text("\n".join(lines), encoding="utf-8")


def main():
    root = Path(__file__).resolve().parent

    # 1. Canonical 8-direction strict test suite (40 rooms)
    dir_suite = build_directional_suite()
    dir_txt = root / "upgrade_gate_rooms.txt"
    write_eval_txt(dir_suite, dir_txt)
    print(f"OK: Wrote {len(dir_suite)} directional rooms (0 overlaps) -> {dir_txt}")

    # 2. Full 3-seed random mazes (seeds 7, 42, 99)
    all_maze = []
    sized_maze = []
    small_counts = {t: 0 for t in range(1, 6)}
    tot_counts = {t: 0 for t in range(1, 6)}
    for seed in (7, 42, 99):
        rng = random.Random(seed)
        for tier, W, H, min_r, max_r, gf0, gf1, min_ds, base_y in rmg.TIER_SPECS:
            grid, rooms = rmg.generate_tier_maze(tier, W, H, min_r, max_r, gf0, gf1, min_ds, rng)
            for rm in rooms:
                er = build_room_from_maze(tier, asdict(rm), base_y)
                er["room_id"] = seed * 100 + rm.id
                all_maze.append(er)
                tot_counts[tier] += 1
                if er["needs_min_size"]:
                    small_counts[tier] += 1
                else:
                    sized_maze.append(er)

    maze_txt = root / "upgrade_gate_mazes_3seeds.txt"
    sized_txt = root / "upgrade_gate_mazes_sized.txt"
    write_eval_txt(all_maze, maze_txt)
    write_eval_txt(sized_maze, sized_txt)
    print(f"OK: Wrote {len(all_maze)} unfiltered 3-seed maze rooms (0 overlaps) -> {maze_txt}")
    print(f"OK: Wrote {len(sized_maze)} min-span-filtered maze rooms -> {sized_txt}")
    for t in range(1, 6):
        print(f"  T{t}: {tot_counts[t] - small_counts[t]}/{tot_counts[t]} rooms fit strict horizontal+vertical gate; {small_counts[t]} flagged NEEDS_MIN_SIZE")


if __name__ == "__main__":
    main()
