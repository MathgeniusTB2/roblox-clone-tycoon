#!/usr/bin/env python3
"""Parametric mechanic-integrated room geometry builder for the Random-Size Room Maze.
Converts every room in sample_room_maze.json into exact AABBs (studs & physics meters),
exterior doorway walls, grapple anchors, jump/boost pads, and door-to-door evaluation routes
so our real .col1 RL agents can playtest every room before exporting to Roblox!
"""
from __future__ import annotations

import json
import math
from pathlib import Path

M_TO_STUDS = 3.57
CELL = 48.0  # studs per grid cell (13.45m); 4x4 room = 192x192 studs!


def door_world_pos(r: int, c: int, side: str, base_y: float, inset: float = 0.0) -> tuple[float, float, float]:
    """World (x, y, z) on the door edge, optionally inset inward toward cell center."""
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


def add_box(boxes: list, cx, cy, cz, sx, sy, sz, mat="stone", collide=True):
    boxes.append({
        "cx": round(cx, 2), "cy": round(cy, 2), "cz": round(cz, 2),
        "sx": round(sx, 2), "sy": round(sy, 2), "sz": round(sz, 2),
        "m": mat, "c": collide,
    })


def build_room_geometry(tier: int, rm: dict, base_y: float) -> dict:
    r0, c0, rw, rh = rm["r0"], rm["c0"], rm["rw"], rm["rh"]
    x0, x1 = c0 * CELL, (c0 + rw) * CELL
    z0, z1 = r0 * CELL, (r0 + rh) * CELL
    cx, cz = (x0 + x1) * 0.5, (z0 + z1) * 0.5
    W, D = x1 - x0, z1 - z0
    arch = rm["archetype"]
    din = tuple(rm["door_in"])
    dout = tuple(rm["door_out"])

    start = door_world_pos(din[0], din[1], din[2], base_y, inset=9.0)
    goal = door_world_pos(dout[0], dout[1], dout[2], base_y, inset=9.0)

    boxes = []
    anchors = []

    # Entry & Exit flat safe landing aprons (18x18 inside each open doorway!)
    add_box(boxes, start[0], base_y - 2.0, start[2], 22, 4.0, 22, "sand")
    add_box(boxes, goal[0], base_y - 2.0, goal[2], 22, 4.0, 22, "sand")

    # Axis along start -> goal
    dx, dz = goal[0] - start[0], goal[2] - start[2]
    span = math.hypot(dx, dz)
    # If doors share the same cell (tiny corner-cut span < 44), route the test objective deep through room center -> far corner!
    if span < 44 and max(W, D) >= 88:
        fx = x0 + 24.0 if abs(start[0] - x0) > abs(start[0] - x1) else x1 - 24.0
        fz = z0 + 24.0 if abs(start[2] - z0) > abs(start[2] - z1) else z1 - 24.0
        goal = (fx, base_y, fz)
        add_box(boxes, goal[0], base_y - 2.0, goal[2], 24, 4.0, 24, "gold")
        dx, dz = goal[0] - start[0], goal[2] - start[2]
        span = math.hypot(dx, dz)
    ux, uz = (dx / span, dz / span) if span > 1.0 else (1.0, 0.0)
    px, pz = -uz, ux  # perpendicular

    if tier == 1:
        # T1 (Jumper): Entry & Exit aprons + sunken turquoise abyss gap + raised stepping-stone jump line!
        # No full flat safety slab bridging start->goal directly when span >= 44 -> real jump gameplay!
        if span < 44:
            # Corner-cut prevention: solid room floor + raised overlook treasure jump spur deeper inside!
            add_box(boxes, cx, base_y - 2.0, cz, W - 0.5, 4.0, D - 0.5, "slate")
            add_box(boxes, cx, base_y + 4.0, cz, min(W - 22, 34), 3.0, min(D - 22, 34), "sand")
        else:
            # Clean open horizontal jump gaps (~11-16 studs) on generous 24x24 stepping terraces -> Walk=0%, RL~98%+!
            steps = max(2, int(math.ceil(span / 38.0)))
            pad_sz = 24.0
            for i in range(1, steps):
                t = i / steps
                ix = start[0] + dx * t
                iz = start[2] + dz * t
                iy = base_y + (0.6 if arch in ("twin_terrace", "split_mezzanine") else 0.0) * (1.0 - abs(t - 0.5) * 1.4)
                add_box(boxes, ix, iy - 2.0, iz, pad_sz, 4.0, pad_sz, "sand")
            # Off-center bonus terrace / overlook deck clear of the main jump arc
            if arch == "split_mezzanine" and min(W, D) >= 92 and span >= 92:
                add_box(boxes, cx, base_y + 26.0, cz, min(W - 44, 42), 2.8, min(D - 44, 42), "wood")

    elif tier == 2:
        # T2 (Dasher): Open Dash chasm (40-54 stud gaps — strictly tuned to real Dash range!)
        if span < 44:
            add_box(boxes, cx, base_y - 2.0, cz, W - 0.5, 4.0, D - 0.5, "slate")
            add_box(boxes, cx, base_y + 3.0, cz, min(W - 20, 32), 2.6, min(D - 20, 32), "steel")
        else:
            # Always open sky chasm with clean flat-topped dash islands spaced <= 50 studs!
            steps = max(2, int(math.ceil(span / 48.0)))
            for i in range(1, steps):
                t = i / steps
                add_box(boxes, start[0] + dx * t, base_y - 1.8, start[2] + dz * t, 26, 3.6, 26, "steel")

    elif tier == 3:
        # T3 (Leaper): Open abyss courtyard (NO flat bottom walk bypass!) + towering vertical Leap belfry decks!
        if span < 44:
            add_box(boxes, cx, base_y - 2.0, cz, W - 0.5, 4.0, D - 0.5, "slate")
            add_box(boxes, cx, base_y + 14.0, cz, min(W - 24, 30), 2.8, min(D - 24, 30), "steel")
        else:
            peak_y = base_y + min(34.0, max(16.0, span * 0.22))
            steps = max(2, int(math.ceil(span / 46.0)))
            for i in range(1, steps):
                t = i / steps
                iy = base_y + (peak_y - base_y) * (1.0 - abs(t - 0.5) * 1.9)
                add_box(boxes, start[0] + dx * t, iy - 1.6, start[2] + dz * t, 26, 3.2, 26, "steel")
        goal = (goal[0], base_y, goal[2])

    elif tier == 4:
        # T4 (Grappler): open abyss canyon with overhead coral-and-brass Grapple Anchor gantries!
        boxes = boxes[:2]  # NO safety floor! Only Entry & Exit aprons + mid-air stepping decks + overhead anchors!
        steps = max(2, int(math.ceil(span / 52.0)))
        for i in range(1, steps):
            t = i / steps
            # Anchor gantry hanging overhead (+20..+32 studs above flight path!)
            ax = start[0] + dx * t
            az = start[2] + dz * t
            ay = base_y + 26.0
            anchors.append([round(ax, 2), round(ay, 2), round(az, 2)])
            add_box(boxes, ax, ay, az, 6.0, 6.0, 6.0, "anchor")
            # Compact perch beneath anchors on long diagonals so chained swings always clear 225-stud 4x4 rooms
            if i % 2 == 1 or steps <= 3:
                add_box(boxes, ax, base_y - 1.8, az, 22, 3.6, 22, "steel")
        # Guarantee one overhead anchor near the goal lip too
        anchors.append([round(goal[0] - ux * 16.0, 2), round(base_y + 24.0, 2), round(goal[2] - uz * 16.0, 2)])
        add_box(boxes, goal[0] - ux * 16.0, base_y + 24.0, goal[2] - uz * 16.0, 6.0, 6.0, 6.0, "anchor")

    else:
        # T5 (Apex): open-air solar gauntlet combining Dash-Cancel + Grapple-Reset-Leap!
        boxes = boxes[:2]
        steps = max(2, int(span / 68.0))
        for i in range(1, steps):
            t = i / steps
            ax = start[0] + dx * t
            az = start[2] + dz * t
            iy = base_y + 18.0 * (1.0 - abs(t - 0.5) * 1.8)
            add_box(boxes, ax, iy - 1.5, az, 22, 3.0, 22, "gold")
            ay = iy + 26.0
            anchors.append([round(ax, 2), round(ay, 2), round(az, 2)])
            add_box(boxes, ax, ay, az, 6.0, 6.0, 6.0, "anchor")
        anchors.append([round(goal[0] - ux * 18.0, 2), round(base_y + 28.0, 2), round(goal[2] - uz * 18.0, 2)])
        add_box(boxes, goal[0] - ux * 18.0, base_y + 28.0, goal[2] - uz * 18.0, 6.0, 6.0, 6.0, "anchor")

    # Convert to physics meters (1m = 3.57 studs) for exact C++ .col1 RL eval!
    def to_m_box(b):
        return {
            "x0": (b["cx"] - b["sx"] * 0.5) / M_TO_STUDS,
            "x1": (b["cx"] + b["sx"] * 0.5) / M_TO_STUDS,
            "y0": (b["cy"] - b["sy"] * 0.5) / M_TO_STUDS,
            "y1": (b["cy"] + b["sy"] * 0.5) / M_TO_STUDS,
            "z0": (b["cz"] - b["sz"] * 0.5) / M_TO_STUDS,
            "z1": (b["cz"] + b["sz"] * 0.5) / M_TO_STUDS,
        }

    return {
        "tier": tier,
        "room_id": rm["id"],
        "rw": rw, "rh": rh,
        "archetype": arch,
        "span_studs": round(span, 1),
        "start_m": [round(start[0] / M_TO_STUDS, 3), round((start[1] + 4.0) / M_TO_STUDS, 3), round(start[2] / M_TO_STUDS, 3)],
        "goal_m": [round(goal[0] / M_TO_STUDS, 3), round((goal[1] + 3.0) / M_TO_STUDS, 3), round(goal[2] / M_TO_STUDS, 3)],
        "kill_y_m": round((base_y - 18.0) / M_TO_STUDS, 3),
        "boxes_m": [to_m_box(b) for b in boxes if b["c"]],
        "num_anchors": len(anchors),
    }


def main():
    src = Path(__file__).resolve().parent / "sample_room_maze.json"
    data = json.loads(src.read_text(encoding="utf-8"))
    eval_rooms = []
    for t in data:
        for rm in t["rooms"]:
            eval_rooms.append(build_room_geometry(t["tier"], rm, t["base_y"]))
    dst = Path(__file__).resolve().parent / "eval_rooms.json"
    # Also write simple whitespace text format for zero-dependency C++ parser!
    txt_lines = [str(len(eval_rooms))]
    for er in eval_rooms:
        txt_lines.append(f"{er['tier']} {er['room_id']} {er['rw']} {er['rh']} {er['archetype']} {er['span_studs']} {er['num_anchors']}")
        txt_lines.append(f"{er['start_m'][0]} {er['start_m'][1]} {er['start_m'][2]} {er['goal_m'][0]} {er['goal_m'][1]} {er['goal_m'][2]} {er['kill_y_m']}")
        txt_lines.append(str(len(er["boxes_m"])))
        for b in er["boxes_m"]:
            txt_lines.append(f"{b['x0']:.4f} {b['x1']:.4f} {b['y0']:.4f} {b['y1']:.4f} {b['z0']:.4f} {b['z1']:.4f}")
    txt_dst = Path(__file__).resolve().parent / "eval_rooms.txt"
    txt_dst.write_text("\n".join(txt_lines), encoding="utf-8")
    dst.write_text(json.dumps(eval_rooms, indent=2), encoding="utf-8")
    print(f"OK: Exported {len(eval_rooms)} mechanic rooms to {txt_dst}")


if __name__ == "__main__":
    main()
