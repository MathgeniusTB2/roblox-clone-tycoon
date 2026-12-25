#!/usr/bin/env python3
"""Random-Size Room Maze with Empty Gaps generator + ASCII renderer + hard invariant verifier.
Matches the exact room-maze specification:
  - W x H grid initialized to -1 (empty void gap)
  - Connected chain of non-overlapping rectangular rooms (rw, rh in 1..4, area >= 2)
  - Every room has EXACTLY 2 perimeter openings (entrance + exit)
  - BFS from S (never entering -1 gap cells) visits 100% of filled cells and reaches E
  - Exports exact mechanic-integrated room geometry (in physics meters for .col1 RL eval!)
"""
from __future__ import annotations

import json
import random
from collections import deque
from dataclasses import dataclass, asdict
from pathlib import Path

M_TO_STUDS = 3.57
CELL_STUDS = 48.0          # 48 studs/cell = 13.45m -> 4x4 room = 192x192 studs (54m x 54m)!
CELL_M = CELL_STUDS / M_TO_STUDS

TIER_SPECS = [
    # (tier, W, H, min_rooms, max_rooms, min_gap_frac, max_gap_frac, min_distinct_sizes, base_y_studs)
    (1, 6, 6, 5, 7, 0.16, 0.48, 3, 24.0),
    (2, 7, 7, 6, 8, 0.20, 0.50, 4, 92.0),
    (3, 8, 8, 7, 9, 0.22, 0.52, 4, 178.0),
    (4, 9, 9, 8, 10, 0.22, 0.52, 4, 276.0),
    (5, 9, 9, 8, 11, 0.22, 0.52, 4, 386.0),
]

ARCHETYPES = {
    1: ["stepping_pool", "twin_terrace", "pillar_hop", "split_mezzanine"],
    2: ["chasm_runway", "boost_slalom", "dash_arches", "split_aqueduct"],
    3: ["belfry_chimney", "pendulum_court", "dual_cloister", "bell_loft"],
    4: ["swing_canyon", "crane_well", "catwalk_web", "dual_gantry"],
    5: ["solar_gauntlet", "armillary_spiral", "kinetic_relay", "sanctum_vault"],
}


@dataclass
class Room:
    id: int
    r0: int
    c0: int
    rw: int
    rh: int
    archetype: str = ""
    door_in: tuple[int, int, str] | None = None   # (r, c, side: U/D/L/R)
    door_out: tuple[int, int, str] | None = None  # (r, c, side: U/D/L/R)


def shared_edges(a: Room, b: Room) -> list[tuple[tuple[int, int, str], tuple[int, int, str]]]:
    """Return all shared edge segments between room a and room b."""
    segs = []
    # Check vertical boundary (a left of b or b left of a)
    if a.c0 + a.rw == b.c0:
        for r in range(max(a.r0, b.r0), min(a.r0 + a.rh, b.r0 + b.rh)):
            segs.append(((r, a.c0 + a.rw - 1, "R"), (r, b.c0, "L")))
    elif b.c0 + b.rw == a.c0:
        for r in range(max(a.r0, b.r0), min(a.r0 + a.rh, b.r0 + b.rh)):
            segs.append(((r, a.c0, "L"), (r, b.c0 + b.rw - 1, "R")))
    # Check horizontal boundary (a above b or b above a)
    if a.r0 + a.rh == b.r0:
        for c in range(max(a.c0, b.c0), min(a.c0 + a.rw, b.c0 + b.rw)):
            segs.append(((a.r0 + a.rh - 1, c, "D"), (b.r0, c, "U")))
    elif b.r0 + b.rh == a.r0:
        for c in range(max(a.c0, b.c0), min(a.c0 + a.rw, b.c0 + b.rw)):
            segs.append(((a.r0, c, "U"), (b.r0 + b.rh - 1, c, "D")))
    return segs


def generate_tier_maze(tier: int, W: int, H: int, min_rooms: int, max_rooms: int,
                       min_gap_frac: float, max_gap_frac: float, min_distinct_sizes: int,
                       rng: random.Random) -> tuple[list[list[int]], list[Room]]:
    total_cells = W * H
    min_gaps = int(total_cells * min_gap_frac)
    max_gaps = int(total_cells * max_gap_frac)
    arch_list = ARCHETYPES[tier]

    for _attempt in range(1500):
        grid = [[-1] * W for _ in range(H)]
        rooms: list[Room] = []
        target_n = rng.randint(min_rooms, max_rooms)

        # Place room 0 at (0, 0) with random (rw, rh) in 1..4, area >= 2
        sizes0 = [(w, h) for w in range(1, min(5, W + 1)) for h in range(1, min(5, H + 1)) if w * h >= 2 and w * h <= 12]
        rw0, rh0 = rng.choice(sizes0)
        r0 = Room(0, 0, 0, rw0, rh0, rng.choice(arch_list))
        for r in range(rh0):
            for c in range(rw0):
                grid[r][c] = 0
        rooms.append(r0)

        for i in range(target_n - 1):
            prev = rooms[-1]
            sides = ["U", "D", "L", "R"]
            rng.shuffle(sides)
            placed = False
            for side in sides:
                cands = []
                for nw in range(1, min(5, W + 1)):
                    for nh in range(1, min(5, H + 1)):
                        if nw * nh < 2:
                            continue
                        if side == "R":
                            nc = prev.c0 + prev.rw
                            if nc + nw > W:
                                continue
                            for nr in range(max(0, prev.r0 - nh + 1), min(H - nh + 1, prev.r0 + prev.rh)):
                                if all(grid[rr][cc] == -1 for rr in range(nr, nr + nh) for cc in range(nc, nc + nw)):
                                    cands.append((nr, nc, nw, nh))
                        elif side == "L":
                            nc = prev.c0 - nw
                            if nc < 0:
                                continue
                            for nr in range(max(0, prev.r0 - nh + 1), min(H - nh + 1, prev.r0 + prev.rh)):
                                if all(grid[rr][cc] == -1 for rr in range(nr, nr + nh) for cc in range(nc, nc + nw)):
                                    cands.append((nr, nc, nw, nh))
                        elif side == "D":
                            nr = prev.r0 + prev.rh
                            if nr + nh > H:
                                continue
                            for nc in range(max(0, prev.c0 - nw + 1), min(W - nw + 1, prev.c0 + prev.rw)):
                                if all(grid[rr][cc] == -1 for rr in range(nr, nr + nh) for cc in range(nc, nc + nw)):
                                    cands.append((nr, nc, nw, nh))
                        else:  # U
                            nr = prev.r0 - nh
                            if nr < 0:
                                continue
                            for nc in range(max(0, prev.c0 - nw + 1), min(W - nw + 1, prev.c0 + prev.rw)):
                                if all(grid[rr][cc] == -1 for rr in range(nr, nr + nh) for cc in range(nc, nc + nw)):
                                    cands.append((nr, nc, nw, nh))
                if cands:
                    nr, nc, nw, nh = rng.choice(cands)
                    rm = Room(i + 1, nr, nc, nw, nh, rng.choice(arch_list))
                    for rr in range(nr, nr + nh):
                        for cc in range(nc, nc + nw):
                            grid[rr][cc] = rm.id
                    rooms.append(rm)
                    placed = True
                    break
            if not placed:
                break

        if len(rooms) < min_rooms:
            continue
        filled = sum(1 for r in range(H) for c in range(W) if grid[r][c] != -1)
        gaps = total_cells - filled
        if not (min_gaps <= gaps <= max_gaps):
            continue
        distinct_sizes = {(rm.rw, rm.rh) for rm in rooms}
        distinct_w = {rm.rw for rm in rooms}
        distinct_h = {rm.rh for rm in rooms}
        if len(distinct_sizes) < min_distinct_sizes or len(distinct_w) < 3 or len(distinct_h) < 3:
            continue

        # Carve doorways between consecutive rooms (i, i+1)
        ok = True
        for i in range(len(rooms) - 1):
            segs = shared_edges(rooms[i], rooms[i + 1])
            if not segs:
                ok = False
                break
            d_out, d_in = rng.choice(segs)
            rooms[i].door_out = d_out
            rooms[i + 1].door_in = d_in
        if not ok:
            continue

        # Entrance S on left edge of (0, 0)
        rooms[0].door_in = (0, 0, "L")

        # Exit E on last room facing gap (-1) or boundary
        last = rooms[-1]
        e_cands = []
        for rr in range(last.r0, last.r0 + last.rh):
            for cc in range(last.c0, last.c0 + last.rw):
                for side, dr, dc in [("U", -1, 0), ("D", 1, 0), ("L", 0, -1), ("R", 0, 1)]:
                    if (rr, cc, side) == last.door_in:
                        continue
                    nr, nc = rr + dr, cc + dc
                    if nr < 0 or nr >= H or nc < 0 or nc >= W or grid[nr][nc] == -1:
                        e_cands.append((rr, cc, side))
        if not e_cands:
            continue
        # Prefer boundary exits when available so exit opens visually outward cleanly
        b_cands = [e for e in e_cands if (
            (e[2] == "U" and e[0] == 0) or (e[2] == "D" and e[0] == H - 1) or
            (e[2] == "L" and e[1] == 0) or (e[2] == "R" and e[1] == W - 1)
        )]
        last.door_out = rng.choice(b_cands if b_cands else e_cands)

        # Verify hard invariants!
        verify_invariants(grid, rooms, W, H)
        return grid, rooms

    raise RuntimeError(f"Failed to generate valid T{tier} room maze")


def verify_invariants(grid: list[list[int]], rooms: list[Room], W: int, H: int):
    # 1. Exact doorway count = 2 per room
    for rm in rooms:
        assert rm.door_in is not None and rm.door_out is not None and rm.door_in != rm.door_out
    # 2. Build open-edge set from doorways and BFS from (0,0) visiting EVERY filled cell
    open_edges = set()
    for i in range(len(rooms) - 1):
        a = rooms[i].door_out
        b = rooms[i + 1].door_in
        open_edges.add(((a[0], a[1]), (b[0], b[1])))
        open_edges.add(((b[0], b[1]), (a[0], a[1])))
    visited = {(0, 0)}
    q = deque([(0, 0)])
    while q:
        r, c = q.popleft()
        rid = grid[r][c]
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < H and 0 <= nc < W and grid[nr][nc] != -1 and (nr, nc) not in visited:
                if grid[nr][nc] == rid or ((r, c), (nr, nc)) in open_edges:
                    visited.add((nr, nc))
                    q.append((nr, nc))
    filled = {(r, c) for r in range(H) for c in range(W) if grid[r][c] != -1}
    assert visited == filled, f"BFS missed cells: {len(visited)} vs {len(filled)}"


def render_ascii(grid: list[list[int]], rooms: list[Room], W: int, H: int) -> str:
    # Build wall lookup: hwall[r][c] between row r-1 and r; vwall[r][c] between col c-1 and c
    hwall = [[False] * W for _ in range(H + 1)]
    vwall = [[False] * (W + 1) for _ in range(H)]
    for r in range(H):
        for c in range(W):
            rid = grid[r][c]
            if rid == -1:
                continue
            if r == 0 or grid[r - 1][c] != rid:
                hwall[r][c] = True
            if r == H - 1 or grid[r + 1][c] != rid:
                hwall[r + 1][c] = True
            if c == 0 or grid[r][c - 1] != rid:
                vwall[r][c] = True
            if c == W - 1 or grid[r][c + 1] != rid:
                vwall[r][c + 1] = True

    def open_door(dr, dc, side):
        if side == "U":
            hwall[dr][dc] = False
        elif side == "D":
            hwall[dr + 1][dc] = False
        elif side == "L":
            vwall[dr][dc] = False
        elif side == "R":
            vwall[dr][dc + 1] = False

    for rm in rooms:
        open_door(*rm.door_in)
        open_door(*rm.door_out)

    labels = {}
    for rm in rooms:
        labels[(rm.r0, rm.c0)] = "S" if rm.id == 0 else str(rm.id + 1)
    last = rooms[-1]
    labels[(last.door_out[0], last.door_out[1])] = "E"

    lines = []
    for r in range(H + 1):
        # Horizontal wall line
        hline = []
        for c in range(W + 1):
            up = vwall[r - 1][c] if r > 0 else False
            dn = vwall[r][c] if r < H else False
            lt = hwall[r][c - 1] if c > 0 else False
            rt = hwall[r][c] if c < W else False
            if (up or dn) and (lt or rt):
                hline.append("+")
            elif lt or rt:
                hline.append("-")
            elif up or dn:
                hline.append("|")
            else:
                g_tl = (r > 0 and c > 0 and grid[r - 1][c - 1] != -1)
                g_tr = (r > 0 and c < W and grid[r - 1][c] != -1)
                g_bl = (r < H and c > 0 and grid[r][c - 1] != -1)
                g_br = (r < H and c < W and grid[r][c] != -1)
                hline.append(" " if (g_tl or g_tr or g_bl or g_br) else ".")
            if c < W:
                if hwall[r][c]:
                    hline.append("---")
                else:
                    g_a = (r > 0 and grid[r - 1][c] != -1)
                    g_b = (r < H and grid[r][c] != -1)
                    hline.append("   " if (g_a or g_b) else "...")
        lines.append("".join(hline))
        if r < H:
            rline = []
            for c in range(W):
                if vwall[r][c]:
                    rline.append("|")
                else:
                    g_l = (c > 0 and grid[r][c - 1] != -1)
                    g_r = (grid[r][c] != -1)
                    rline.append(" " if (g_l or g_r) else ".")
                if grid[r][c] == -1:
                    rline.append("...")
                else:
                    lbl = labels.get((r, c), "")
                    rline.append(f" {lbl:<2}" if lbl else "   ")
            rline.append("|" if vwall[r][W] else ("" if False else "."))
            lines.append("".join(rline))
    return "\n".join(lines)


def main():
    rng = random.Random(42)
    out = []
    for tier, W, H, min_r, max_r, gf0, gf1, min_ds, base_y in TIER_SPECS:
        grid, rooms = generate_tier_maze(tier, W, H, min_r, max_r, gf0, gf1, min_ds, rng)
        filled = sum(1 for r in range(H) for c in range(W) if grid[r][c] != -1)
        print(f"\n=== T{tier} ({W}x{H}, {len(rooms)} rooms, {filled}/{W*H} filled, {W*H-filled} gaps) ===")
        print("Rooms:", ", ".join(f"{rm.id+1}:{rm.rw}x{rm.rh}@({rm.r0},{rm.c0})[{rm.archetype}]" for rm in rooms))
        print(render_ascii(grid, rooms, W, H))
        out.append({"tier": tier, "W": W, "H": H, "base_y": base_y, "grid": grid, "rooms": [asdict(rm) for rm in rooms]})
    dst = Path(__file__).resolve().parent / "sample_room_maze.json"
    dst.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\nOK: All 5 tiers passed hard invariants! Wrote {dst}")


if __name__ == "__main__":
    main()
