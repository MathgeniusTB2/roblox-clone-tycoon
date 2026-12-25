#!/usr/bin/env python3
"""
Fresh, blank-canvas 3D level designer & dual-target compiler for Apex Clone Tycoon.

World concept: "The Sunken Clockwork Viaduct & Fractured Sun-Astrolabe"
  T1 (6.0..11.5m)   - Lock-Gate Basin        (Runner: jump + double-jump)
  T2 (13.0..26.5m)  - Broken Aqueduct        (Dasher: + Dash across 14.5m chasms)
  T3 (40.5..54.0m)  - Fractured Belfry       (Leaper: + Leap +14.0m vertical rises)
  T4 (60.0..76.0m)  - Crane Shipyard         (Grappler: + Grapple 30m abyss swings)
  T5 (95.0..108.0m) - Fractured Sun-Astrolabe (Apex: + 32m Grapple + reset-leap + dash-cancel)

Generates:
  1. /home/james/Documents/Code/grapple-colony/src/parkour_map.hpp
  2. /home/james/Documents/Code/roblox-clone-tycoon/src/ReplicatedStorage/Shared/ParkourMapData.luau
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

S = 3.57          # 1 physics meter = 3.57 Roblox studs
GRAV_STUDS = 196.2
KILL_FLOOR_M = 0.5
KILL_FLOOR_STUDS = 2.0

DOCK_OUTER_M = 42.0   # +-42.0m = +-149.94 studs
DOCK_TOP_M = 6.0      # 6.0m = 21.42 studs
BASE_RING_RADIUS_STUDS = 415  # Hub front edge at 368 studs (103.1m) -> clears ALL 73 boxes (max 102m) for unobstructed Hero sightline!

CPP_OUT = Path("/home/james/Documents/Code/grapple-colony/src/parkour_map.hpp")
LUAU_OUT = Path(__file__).resolve().parent.parent / "src/ReplicatedStorage/Shared/ParkourMapData.luau"

CPP_MATS = {
    "MAT_SANDSTONE": 0,
    "MAT_BRICK": 1,
    "MAT_CONCRETE": 2,
    "MAT_METAL": 3,
    "MAT_SLATE": 4,
    "MAT_ANCHOR": 5,
    "MAT_GOLD": 6,
    "MAT_TRIM": 7,
}

ALL_MATS = set(CPP_MATS.keys()) | {
    "MAT_OBSIDIAN",
    "MAT_STONE",
    "MAT_STEEL",
    "MAT_WATER",
    "MAT_CLIFF",
    "MAT_LEAF",
    "MAT_LANTERN",
}

BIOMES = {
    1: "basin",
    2: "aqueduct",
    3: "belfry",
    4: "shipyard",
    5: "astrolabe",
}


@dataclass
class Box:
    tier: int
    mat: str
    cx: float
    cy: float
    cz: float
    sx: float
    sy: float
    sz: float
    shape: str = "Block"
    rx: float = 0.0
    ry: float = 0.0
    rz: float = 0.0
    decorative: bool = False
    name: Optional[str] = None
    biome: Optional[str] = None
    moving: Optional[dict] = None
    walkable_deck: bool = False

    @property
    def x0(self) -> float: return self.cx - self.sx * 0.5
    @property
    def x1(self) -> float: return self.cx + self.sx * 0.5
    @property
    def y0(self) -> float: return self.cy - self.sy * 0.5
    @property
    def y1(self) -> float: return self.cy + self.sy * 0.5
    @property
    def z0(self) -> float: return self.cz - self.sz * 0.5
    @property
    def z1(self) -> float: return self.cz + self.sz * 0.5


class WorldBuilder:
    def __init__(self) -> None:
        self.col_boxes: list[Box] = []
        self.dec_boxes: list[Box] = []
        self.moving_boxes: list[Box] = []
        self.sockets: list[dict] = []
        self.boost_pads: list[dict] = []
        self.zip_rings: list[dict] = []
        self.beacons: list[dict] = []
        self.guardians: list[dict] = []
        self.tier_gates: list[dict] = []
        self.anchor_supports: list[tuple[float, float, float]] = []  # endpoints of struts/cables/supports
        self.decks_by_name: dict[str, Box] = {}

    def _add(self, b: Box) -> Box:
        assert b.mat in ALL_MATS, f"Unknown material {b.mat}"
        assert b.sx > 0 and b.sy > 0 and b.sz > 0, f"Non-positive box size on {b.name}: {b}"
        assert b.shape in ("Block", "Cylinder", "Sphere", "Wedge"), f"Bad shape {b.shape}"
        assert 1 <= b.tier <= 5, f"Bad tier {b.tier}"
        if b.biome is None:
            b.biome = BIOMES[b.tier]
        if b.moving is not None:
            assert not b.decorative, "Moving platforms should be collidable in Luau"
            self.moving_boxes.append(b)
        elif b.decorative:
            self.dec_boxes.append(b)
        else:
            assert b.mat in CPP_MATS, f"Collision mat {b.mat} must be in CPP_MATS!"
            assert b.shape == "Block", f"Collision box {b.name} must be Block!"
            assert b.rx == 0 and b.ry == 0 and b.rz == 0, f"Collision box {b.name} must be axis-aligned!"
            self.col_boxes.append(b)
        if b.name:
            assert b.name not in self.decks_by_name, f"Duplicate named box {b.name}"
            self.decks_by_name[b.name] = b
        return b

    def aabb(self, tier: int, mat: str, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float,
             name: Optional[str] = None, biome: Optional[str] = None, walkable: bool = False) -> Box:
        assert x1 > x0 and y1 > y0 and z1 > z0, f"Invalid AABB {name}: {(x0,y0,z0)}..{(x1,y1,z1)}"
        b = Box(
            tier=tier, mat=mat,
            cx=(x0 + x1) * 0.5, cy=(y0 + y1) * 0.5, cz=(z0 + z1) * 0.5,
            sx=x1 - x0, sy=y1 - y0, sz=z1 - z0,
            shape="Block", decorative=False, name=name, biome=biome, walkable_deck=walkable,
        )
        return self._add(b)

    def dec(self, tier: int, mat: str, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float,
            shape: str = "Block", rx: float = 0.0, ry: float = 0.0, rz: float = 0.0,
            biome: Optional[str] = None, name: Optional[str] = None) -> Box:
        b = Box(
            tier=tier, mat=mat, cx=cx, cy=cy, cz=cz, sx=sx, sy=sy, sz=sz,
            shape=shape, rx=rx, ry=ry, rz=rz, decorative=True, biome=biome, name=name,
        )
        return self._add(b)

    def moving(self, tier: int, mat: str, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float,
               axis: str, amp: float, speed: float, phase: float, name: str) -> Box:
        assert axis in ("X", "Y", "Z")
        b = Box(
            tier=tier, mat=mat, cx=cx, cy=cy, cz=cz, sx=sx, sy=sy, sz=sz,
            shape="Block", decorative=False, name=name,
            moving={"axis": axis, "amp": amp, "speed": speed, "phase": phase},
        )
        return self._add(b)

    def strut(self, tier: int, mat: str, p0: tuple[float, float, float], p1: tuple[float, float, float],
              thickness: float = 0.8, height: Optional[float] = None, biome: Optional[str] = None,
              register_support: bool = True) -> Box:
        """Align a decorative Block along its local Z axis from p0 to p1 in physics meters."""
        dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        length = math.sqrt(dx * dx + dy * dy + dz * dz)
        assert length > 0.05, f"Degenerate strut from {p0} to {p1}"
        # Matches Roblox CFrame.Angles(rx, ry, rz) local Z alignment:
        ry = math.degrees(math.atan2(dx, dz))
        rx = math.degrees(-math.atan2(dy, math.hypot(dx, dz)))
        h = thickness if height is None else height
        if register_support:
            self.anchor_supports.append(p0)
            self.anchor_supports.append(p1)
        return self.dec(
            tier, mat,
            (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5, (p0[2] + p1[2]) * 0.5,
            thickness, h, length,
            shape="Block", rx=rx, ry=ry, rz=0.0, biome=biome,
        )

    def deck_pillar(self, tier: int, mat: str, x: float, z: float, y_bot: float, y_top: float,
                    w: float = 2.6, d: Optional[float] = None, cap: bool = True) -> None:
        dd = w if d is None else d
        h = y_top - y_bot
        if h <= 0.2:
            return
        self.dec(tier, mat, x, (y_bot + y_top) * 0.5, z, w, h, dd)
        if cap:
            self.dec(tier, "MAT_STONE" if mat != "MAT_GOLD" else "MAT_OBSIDIAN",
                     x, y_top - 0.6, z, w + 1.0, 1.2, dd + 1.0)
            self.dec(tier, "MAT_TRIM", x, y_top - 1.3, z, w + 0.35, 0.3, dd + 0.35)

    def add_arch_span(self, tier: int, mat: str, p0: tuple[float, float], p1: tuple[float, float],
                      y_base: float, y_deck: float, width: float = 2.4, segments: int = 18) -> None:
        """Build a smooth vaulted masonry arch with overlapping voussoirs and spandrel walls."""
        x0, z0 = p0
        x1, z1 = p1
        span_len = math.hypot(x1 - x0, z1 - z0)
        arch_rise = max(2.2, (y_deck - y_base) * 0.76)
        pts = []
        for i in range(segments + 1):
            t = i / segments
            x = x0 + (x1 - x0) * t
            z = z0 + (z1 - z0) * t
            y = y_base + arch_rise * math.sin(math.pi * t)
            pts.append((x, y, z))
        for i in range(segments):
            pa, pb = pts[i], pts[i + 1]
            dx, dy, dz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
            seg_l = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
            pad = 0.25 / seg_l
            ea = (pa[0] - dx * pad, pa[1] - dy * pad, pa[2] - dz * pad)
            eb = (pb[0] + dx * pad, pb[1] + dy * pad, pb[2] + dz * pad)
            self.strut(tier, mat, ea, eb, thickness=width, height=1.35, register_support=False)
            # Recessed smooth masonry spandrel fill up to deck soffit
            mx = (pa[0] + pb[0]) * 0.5
            my = (pa[1] + pb[1]) * 0.5
            mz = (pa[2] + pb[2]) * 0.5
            gap = y_deck - my
            if gap > 0.65:
                ry = math.degrees(math.atan2(x1 - x0, z1 - z0))
                self.dec(tier, mat, mx, my + gap * 0.5, mz, width * 0.78, gap, max(0.95, span_len / segments * 1.18), ry=ry)
        # Central bronze keystone tucked cleanly inside arch ring (zero awkward protruding bottom nub!)
        mid = pts[segments // 2]
        self.dec(tier, "MAT_GOLD", mid[0], mid[1] + 0.35, mid[2], width + 0.3, 1.35, 1.1, ry=math.degrees(math.atan2(x1 - x0, z1 - z0)))

    def add_tree(self, tier: int, x: float, y_top: float, z: float, scale: float = 1.0) -> None:
        """Sculpted limestone planter urn + smooth rotated 8-tier Mediterranean cypress (unified foliage!)."""
        self.dec(tier, "MAT_STONE", x, y_top + 0.55 * scale, z, 3.1 * scale, 1.1 * scale, 3.1 * scale)
        self.dec(tier, "MAT_GOLD",  x, y_top + 1.18 * scale, z, 3.35 * scale, 0.22 * scale, 3.35 * scale)
        self.dec(tier, "MAT_OBSIDIAN", x, y_top + 1.15 * scale, z, 2.5 * scale, 0.24 * scale, 2.5 * scale)
        self.dec(tier, "MAT_CLIFF", x, y_top + 2.0 * scale, z, 0.62 * scale, 1.9 * scale, 0.62 * scale, shape="Cylinder")
        tiers = (
            (2.85, 2.35, 0.95), (3.65, 2.05, 0.95), (4.40, 1.75, 0.95),
            (5.10, 1.45, 0.95), (5.75, 1.15, 0.95), (6.35, 0.85, 0.95), (6.90, 0.52, 0.95),
        )
        for idx, (hy, wd, dp) in enumerate(tiers):
            # Two cross-rotated smooth cylinders/blocks create rounded octagonal cypress silhouette
            self.dec(tier, "MAT_LEAF", x, y_top + hy * scale, z, wd * scale, dp * scale, wd * scale, shape="Cylinder", ry=idx * 22.0)

    def add_lantern(self, tier: int, x: float, y_top: float, z: float, color_mat: str = "MAT_TRIM") -> None:
        # Warm glowing glass cage lantern post (bright amber lantern core + slim iron bars + cap!)
        self.dec(tier, "MAT_OBSIDIAN", x, y_top + 1.85, z, 0.38, 3.7, 0.38, shape="Cylinder")
        self.dec(tier, "MAT_GOLD",     x, y_top + 3.62, z, 1.12, 0.24, 1.12)
        self.dec(tier, "MAT_LANTERN",  x, y_top + 4.30, z, 0.88, 1.12, 0.88)
        for ox, oz in ((-0.48, -0.48), (0.48, -0.48), (-0.48, 0.48), (0.48, 0.48)):
            self.dec(tier, "MAT_OBSIDIAN", x + ox, y_top + 4.30, z + oz, 0.11, 1.18, 0.11)
        self.dec(tier, "MAT_OBSIDIAN", x, y_top + 4.95, z, 1.32, 0.26, 1.32)
        self.dec(tier, "MAT_GOLD",     x, y_top + 5.18, z, 0.68, 0.28, 0.68)

    def add_catenary_cable(self, tier: int, mat: str, p0: tuple[float, float, float],
                           p1: tuple[float, float, float], sag: float = 3.2, segs: int = 8,
                           thickness: float = 0.48) -> None:
        """Multi-segment parabolic catenary cable with brass end shackles (replaces taut spiderweb lines!)."""
        pts = []
        for i in range(segs + 1):
            t = i / segs
            x = p0[0] + (p1[0] - p0[0]) * t
            z = p0[2] + (p1[2] - p0[2]) * t
            y = p0[1] + (p1[1] - p0[1]) * t - 4.0 * sag * t * (1.0 - t)
            pts.append((x, y, z))
        for i in range(segs):
            self.strut(tier, mat, pts[i], pts[i + 1], thickness=thickness, height=thickness, register_support=False)
        self.dec(tier, "MAT_GOLD", p0[0], p0[1], p0[2], 1.15, 0.9, 1.15)
        self.dec(tier, "MAT_GOLD", p1[0], p1[1], p1[2], 1.15, 0.9, 1.15)

    def add_socket(self, deck_name: str, ox: float = 0.0, oz: float = 0.0) -> None:
        d = self.decks_by_name[deck_name]
        x = d.cx + ox
        z = d.cz + oz
        assert d.x0 + 1.4 <= x <= d.x1 - 1.4 and d.z0 + 1.4 <= z <= d.z1 - 1.4, \
            f"Socket on {deck_name} out of bounds: ({x}, {z}) vs [{d.x0},{d.x1}]x[{d.z0},{d.z1}]"
        self.sockets.append({"tier": d.tier, "x": x, "y": d.y1 + 0.14, "z": z, "deck": deck_name})

    def _solve_arc(self, p0: tuple[float, float, float], p1: tuple[float, float, float], T: float) -> dict:
        x0, y0, z0 = p0[0] * S, p0[1] * S, p0[2] * S
        x1, y1, z1 = p1[0] * S, p1[1] * S, p1[2] * S
        vx = (x1 - x0) / T
        vz = (z1 - z0) / T
        vy = (y1 - y0 + 0.5 * GRAV_STUDS * T * T) / T
        pwr = math.sqrt(vx * vx + vy * vy + vz * vz)
        return {
            "x": x0, "y": y0, "z": z0,
            "dx": vx / pwr, "dy": vy / pwr, "dz": vz / pwr,
            "power": pwr,
            "tx": x1, "ty": y1, "tz": z1,
            "T": T,
        }

    def add_boost_pad(self, src_deck: str, sox: float, soz: float,
                      dst_deck: str, dox: float = 0.0, doz: float = 0.0,
                      T: float = 1.0, kind: str = "jump") -> None:
        sd = self.decks_by_name[src_deck]
        dd = self.decks_by_name[dst_deck]
        p0 = (sd.cx + sox, sd.y1 + 0.35, sd.cz + soz)
        p1 = (dd.cx + dox, dd.y1 + 1.15, dd.cz + doz)
        arc = self._solve_arc(p0, p1, T)
        arc["kind"] = kind
        arc["src_deck"] = src_deck
        arc["dst_deck"] = dst_deck
        self.boost_pads.append(arc)

    def add_zip_ring(self, tier: int, pos_m: tuple[float, float, float],
                     dst_deck: str, dox: float = 0.0, doz: float = 0.0,
                     T: float = 1.1) -> None:
        dd = self.decks_by_name[dst_deck]
        p1 = (dd.cx + dox, dd.y1 + 1.25, dd.cz + doz)
        arc = self._solve_arc(pos_m, p1, T)
        arc["tier"] = tier
        arc["dst_deck"] = dst_deck
        self.zip_rings.append(arc)


def build_world() -> WorldBuilder:
    wb = WorldBuilder()

    # =========================================================================
    # T1: LOCK-GATE BASIN (y = 6.0m .. 11.5m) — Runner (jump + double-jump)
    # 4 cardinal Hub Docks (outer face = +-42.0m = +-149.94 studs, top = 6.0m)
    # =========================================================================
    wb.aabb(1, "MAT_SANDSTONE", 22, 2, -6, 42, 6, 6, name="dock_e", walkable=True)
    wb.aabb(1, "MAT_SANDSTONE", -42, 2, -6, -22, 6, 6, name="dock_w", walkable=True)
    wb.aabb(1, "MAT_SANDSTONE", -6, 2, 22, 6, 6, 42, name="dock_s", walkable=True)
    wb.aabb(1, "MAT_SANDSTONE", -6, 2, -42, 6, 6, -22, name="dock_n", walkable=True)

    # Asymmetrical L-shaped basin causeways framing a dramatic OPEN central crimson abyss cistern
    wb.aabb(1, "MAT_SANDSTONE", 12, 2.5, -24, 24, 6.0, -6, name="t1_cause_ne", walkable=True)
    wb.aabb(1, "MAT_BRICK",     6, 2.5, 6, 24, 6.0, 22, name="t1_cause_se", walkable=True)
    wb.aabb(1, "MAT_SANDSTONE", -26, 2.5, 6, -6, 6.0, 20, name="t1_cause_sw", walkable=True)
    wb.aabb(1, "MAT_BRICK",     -24, 2.5, -24, -6, 6.0, -10, name="t1_cause_nw", walkable=True)

    # West-South & East-South playful Runner stepping piers connecting the whole basin!
    wb.aabb(1, "MAT_SANDSTONE", -18, 3.0, -6, -10, 6.0, 2, name="t1_west_step")
    wb.aabb(1, "MAT_BRICK",     10, 3.0, -2, 18, 6.0, 6, name="t1_east_step")
    wb.aabb(1, "MAT_SANDSTONE", -32, 3.5, 22, -16, 7.5, 36, name="t1_sw_plaza", walkable=True)
    wb.aabb(1, "MAT_BRICK",     16, 3.5, 24, 30, 7.5, 38, name="t1_se_plaza", walkable=True)

    # Ki -> Sho -> Ketsu MAIN T1 GATE PATH (dock_n -> pier_1 -> pier_2 -> safe_step -> gate_deck)
    # Every gap <= 5.5m horiz, <= 2.0m vert (super comfy Runner double-jump flow!)
    wb.aabb(1, "MAT_SANDSTONE", -4, 4.0, -17, 4, 7.2, -9, name="t1_pier_1")
    wb.aabb(1, "MAT_BRICK",     8, 5.2, -17, 16, 8.6, -9, name="t1_pier_2")
    wb.aabb(1, "MAT_SANDSTONE", 16, 6.5, -29, 26, 10.0, -21, name="t1_step_mid")
    # Sluice Gatehouse Overlook (T1 goal + T2 Dash takeoff terrace!)
    wb.aabb(1, "MAT_SANDSTONE", 18, 8.0, -40, 34, 11.5, -24, name="t1_gate_deck", walkable=True)

    # Ten (Risk-Reward Twist): skinny elevated brass-trimmed sluice beam straight from dock_n -> gate_deck!
    wb.aabb(1, "MAT_TRIM",      6, 8.6, -34, 18, 9.6, -31.8, name="t1_shortcut_beam")

    # South connector stair to SE bastion + NW step for alternate scenic loop
    wb.aabb(1, "MAT_SANDSTONE", -36, 4.5, -26, -26, 8.0, -14, name="t1_nw_overlook", walkable=True)

    # T1 Moving platform (fun optional Cistern Barge gliding across the south abyss moat!)
    wb.moving(1, "MAT_METAL", -4, 6.2, 16, 7.5, 1.4, 5.5, "X", 7.0, 1.05, 0.0, name="t1_cistern_barge")

    # =========================================================================
    # T2: BROKEN AQUEDUCT (y = 13.0m .. 26.5m) — Dasher (+ Dash across 14.5m chasms!)
    # Sweeps C-shaped from EAST -> NORTH -> WEST (dramatic curved sky-canal!)
    # =========================================================================
    # T2 Gate Chasm: from t1_gate_deck (x1=34, y=11.5) -> t2_intake (x0=48.5, y=13.0)
    # Gap = 14.5m horizontal, +1.5m vertical (Runner MAX flat = 11.7m -> IMPOSSIBLE; Dasher = 20+m!)
    wb.aabb(2, "MAT_CONCRETE",  48.5, 9.5, -40, 64.5, 13.0, -24, name="t2_intake", walkable=True)

    # Sweeping Aqueduct Bridge Spans (11-12.5m Dash chasms, flowing elevation wave!)
    # Sweeps cleanly around the North & East Base footprints; t2_span_3 arches HIGH OVER the North EntryBridge!
    wb.aabb(2, "MAT_CONCRETE",  50, 12.0, -66, 66, 15.5, -51, name="t2_span_1", walkable=True)   # 11m gap north
    wb.aabb(2, "MAT_CONCRETE",  20, 15.5, -74, 36, 19.0, -58, name="t2_span_2", walkable=True)   # 14m? no, 14m diag -> check below
    wb.aabb(2, "MAT_CONCRETE",  -6, 18.0, -56, 10, 21.0, -40, name="t2_span_3", walkable=True)   # arches overhead y0=18m!

    # Ten (Cracked Canal Split!): Wide Safe Inner Ledge vs Exposed High Water-Weir!
    wb.aabb(2, "MAT_CONCRETE", -34, 19.0, -68, -17, 22.5, -54, name="t2_split_safe", walkable=True)
    wb.aabb(2, "MAT_TRIM",     -34, 22.2, -82, -16, 23.6, -77.5, name="t2_split_weir")  # skinny risk-reward!

    # West Aqueduct Reservoir (Ketsu + T3 Leap takeoff terrace!)
    wb.aabb(2, "MAT_CONCRETE", -68, 22.5, -56, -44, 26.5, -36, name="t2_reservoir", walkable=True)

    # Alternate East & South Aqueduct Outposts (strictly clear of East/South Hub footprints!)
    wb.aabb(2, "MAT_CONCRETE",  54, 13.0, 18, 70, 16.5, 34, name="t2_outpost_e", walkable=True)
    wb.aabb(2, "MAT_CONCRETE",  34, 16.0, 38, 50, 19.5, 54, name="t2_outpost_se", walkable=True)
    wb.aabb(2, "MAT_CONCRETE",  18, 17.5, 48, 34, 21.0, 62, name="t2_canal_south", walkable=True)

    # T2 Mid-span connector & high viewing balcony
    wb.aabb(2, "MAT_CONCRETE",  34, 18.5, -52, 46, 21.0, -42, name="t2_mid_balcony")
    wb.aabb(2, "MAT_CONCRETE", -48, 19.5, -82, -36, 22.5, -70, name="t2_nw_elbow")

    # T2 Moving Ferries (non-gate fun player rides, clear of Hub Base footprints!)
    wb.moving(2, "MAT_METAL", 48, 15.0, 26, 6.5, 1.4, 6.5, "Z", 5.5, 1.15, 0.7, name="t2_canal_ferry")
    wb.moving(2, "MAT_METAL", 36, 18.5, 32, 6.5, 1.4, 6.5, "Y", 5.0, 1.0, 1.4, name="t2_lock_lift")

    # =========================================================================
    # T3: FRACTURED BELFRY & TWIN SPIRES (y = 40.5m .. 54.0m) — Leaper (+14.0m rise!)
    # Towers over WEST -> SOUTH-WEST -> SOUTH canyon rim!
    # =========================================================================
    # T3 Gate Vertical Leap: from t2_reservoir (z1=-36, y=26.5) -> t3_balcony (z0=-27.5, y=40.5)
    # Rise = +14.0m, horizontal edge gap = 8.5m! (Dasher max Y = 12.5m -> IMPOSSIBLE; Leaper = 15.9..18.6m!)
    wb.aabb(3, "MAT_SLATE", -72, 36.5, -27.5, -44, 40.5, -7.5, name="t3_balcony", walkable=True)

    # Sho: Ascending Bell-Stairs & Choir Lofts sweeping South along the West rim
    wb.aabb(3, "MAT_SLATE", -74, 39.5, 6, -54, 43.0, 22, name="t3_west_loft", walkable=True)
    wb.aabb(3, "MAT_SLATE", -68, 42.0, 32, -48, 45.5, 48, name="t3_sw_spire_base", walkable=True)

    # Ten: Open Monumental BELFRY ARENA (34m x 30m!) — houses beacon_t3 + guard_t3 (ZERO pillars inside!)
    wb.aabb(3, "MAT_SLATE", -41, 43.0, 41, -7, 47.0, 71, name="t3_arena", walkable=True)

    # High Exposed Obsidian-Slate Spire Shortcut Beam wrapping North side of arena
    wb.aabb(3, "MAT_TRIM",  -46, 49.0, 24, -22, 50.4, 28, name="t3_shortcut_beam")
    wb.aabb(3, "MAT_SLATE", -22, 47.5, 18, -6, 51.0, 32, name="t3_choir_arch")

    # Secondary North-West Belfry Vista Bastion (great Zip-Ring hub & sockets!)
    wb.aabb(3, "MAT_SLATE", -92, 43.0, -56, -74, 46.5, -36, name="t3_nw_watch", walkable=True)
    wb.aabb(3, "MAT_SLATE", -52, 48.0, 76, -34, 51.5, 92, name="t3_south_buttress", walkable=True)

    # Ketsu: T3 Launch Terrace (T4 Grapple takeoff deck!)
    wb.aabb(3, "MAT_SLATE", 2, 50.0, 52, 20, 54.0, 72, name="t3_launch", walkable=True)

    # T3 Extra East-side Belfry Outpost Balcony (for Zip-Ring circuit variety)
    wb.aabb(3, "MAT_SLATE", 34, 44.0, -18, 52, 47.5, 2, name="t3_east_bell", walkable=True)

    # T3 Moving Platforms
    wb.moving(3, "MAT_METAL", -76, 44.5, -31, 7.0, 1.4, 7.0, "Y", 7.0, 0.9, 0.4, name="t3_choir_elevator")
    wb.moving(3, "MAT_METAL", -38, 48.8, 35, 6.5, 1.4, 5.5, "X", 7.5, 1.1, 2.0, name="t3_pendulum_stone")

    # =========================================================================
    # T4: CANTILEVERED CRANE SHIPYARD (y = 60.0m .. 76.0m) — Grappler (30m swings!)
    # Sweeps dramatically across SOUTH-EAST -> EAST -> NORTH-EAST!
    # =========================================================================
    # T4 Gate Abyss Swing: from t3_launch (x1=20, y=54.0, z=62) -> t4_quay (x0=50, y=60.0)
    # Gap = 30.0m horizontal, +6.0m rise! (Leaper max horiz @+6m ~ 25m -> IMPOSSIBLE!)
    # Overhead MAT_ANCHOR gantry hook at x=34..38, y=63..67, z=60..64 (~17m from t3_launch edge!)
    wb.aabb(4, "MAT_ANCHOR", 34, 63.0, 60, 38, 67.0, 64, name="t4_gate_anchor")
    wb.aabb(4, "MAT_METAL",  50, 56.0, 48, 74, 60.0, 76, name="t4_quay", walkable=True)

    # Sho: Ascending Shipyard Catwalks & Suspended Grapple Barges arcing North along +X
    wb.aabb(4, "MAT_ANCHOR", 70, 66.5, 36, 74, 70.5, 40, name="t4_anchor_1")
    wb.aabb(4, "MAT_METAL",  76, 60.0, 14, 96, 64.0, 34, name="t4_barge_1", walkable=True)
    wb.aabb(4, "MAT_ANCHOR", 84, 71.0, -4, 88, 75.0, 0, name="t4_anchor_2")
    wb.aabb(4, "MAT_METAL",  78, 64.5, -24, 98, 68.5, -6, name="t4_barge_2", walkable=True)

    # Ten: Safe Gantry Deck vs Exposed High Crane Jib Beam!
    wb.aabb(4, "MAT_METAL",  82, 68.5, -66, 102, 72.5, -46, name="t4_north_gantry", walkable=True)
    wb.aabb(4, "MAT_TRIM",   64, 72.5, -52, 76, 74.0, -48.6, name="t4_jib_beam")
    wb.aabb(4, "MAT_ANCHOR", 68, 80.0, -56, 72, 84.0, -52, name="t4_anchor_jib")

    # West-South Shipyard Auxiliary Crane Deck (creates dramatic vertical counterweight silhouette!)
    wb.aabb(4, "MAT_METAL", -18, 63.0, 78, 2, 67.0, 96, name="t4_south_crane", walkable=True)
    wb.aabb(4, "MAT_METAL",  22, 65.0, 82, 42, 69.0, 100, name="t4_se_dock", walkable=True)
    wb.aabb(4, "MAT_ANCHOR", 10, 74.0, 86, 14, 78.0, 90, name="t4_anchor_south")
    wb.aabb(4, "MAT_METAL",  38, 66.0, -82, 58, 70.0, -64, name="t4_ne_overlook", walkable=True)

    # Ketsu: T4 Launch Drydock (T5 Apex takeoff!)
    wb.aabb(4, "MAT_METAL",  56, 72.0, -44, 78, 76.0, -24, name="t4_launch", walkable=True)

    # T4 Moving Platforms
    wb.moving(4, "MAT_STEEL", 88, 66.5, 4, 7.5, 1.5, 7.5, "Z", 6.0, 1.1, 0.3, name="t4_cargo_shuttle")
    wb.moving(4, "MAT_STEEL", 66, 71.5, -62, 6.5, 1.4, 6.5, "X", 7.0, 1.0, 1.8, name="t4_drydock_boom")

    # =========================================================================
    # T5: FRACTURED SUN-ASTROLABE (y = 95.0m .. 108.0m) — Apex (32m Grapple + Reset-Leap!)
    # Tilted golden crown floating monumentally over the center-NE!
    # =========================================================================
    # T5 Gate Vault: from t4_launch (x0=56, y=76.0, z=-34) -> t5_entry (x1=28, y=95.0)
    # Gap = 28.0m horizontal, +19.0m rise!
    # t5_gate_anchor sits at x=36..40, y=99..103, z=-36..-32:
    #   From t4_launch standing edge (56, 77, -34) to nearest anchor face (40, 99, -34):
    #   dist = sqrt(16^2 + 22^2) = 27.20m -> OUT of Grappler (22-24m) range, DEAD INSIDE Apex (32m)!
    wb.aabb(5, "MAT_ANCHOR", 36, 99.0, -36, 40, 103.0, -32, name="t5_gate_anchor")
    wb.aabb(5, "MAT_GOLD",   10, 91.0, -46, 28, 95.0, -22, name="t5_entry", walkable=True)

    # Sho: Spiral Solar Stepping Blades rising toward the golden Summit Sanctuary
    wb.aabb(5, "MAT_GOLD",  -14, 94.5, -58, 4, 98.5, -42, name="t5_blade_n", walkable=True)
    wb.aabb(5, "MAT_GOLD",  -36, 98.0, -40, -18, 102.0, -22, name="t5_blade_nw", walkable=True)
    wb.aabb(5, "MAT_GOLD",  -32, 101.5, -10, -14, 105.5, 8, name="t5_blade_w", walkable=True)

    # Ten: Exposed Astrolabe Grapple Shortcut Arc (skip straight to Crown Arena!)
    wb.aabb(5, "MAT_ANCHOR", 2, 111.0, -22, 6, 115.0, -18, name="t5_crown_anchor")
    wb.aabb(5, "MAT_TRIM",   -16, 104.0, -20, -4, 105.4, -17, name="t5_solar_beam")

    # East-South Crown Counter-Wings (dramatic golden silhouette!)
    wb.aabb(5, "MAT_GOLD",   38, 97.5, -6, 56, 101.5, 12, name="t5_wing_e", walkable=True)
    wb.aabb(5, "MAT_GOLD",   18, 101.0, 28, 36, 105.0, 46, name="t5_wing_se", walkable=True)
    wb.aabb(5, "MAT_ANCHOR", 28, 110.0, 14, 32, 114.0, 18, name="t5_wing_anchor")

    # Ketsu: SOLAR CROWN ARENA (38m x 38m open gilded deck!) — houses beacon_t5 + guard_t5!
    wb.aabb(5, "MAT_GOLD",  -11, 104.0, -17, 27, 108.0, 21, name="t5_arena", walkable=True)

    # T5 Moving Counterweight
    wb.moving(5, "MAT_GOLD", -18, 104.5, 22, 7.5, 1.5, 7.5, "Y", 6.5, 0.95, 1.1, name="t5_astrolabe_lift")

    # Extra scenic T1..T5 collision ledges to keep rich vertical parkour density (~82 total col boxes)
    wb.aabb(1, "MAT_SANDSTONE", -18, 2.5, -36, -10, 6.0, -28, name="t1_nw_barge")
    wb.aabb(1, "MAT_BRICK",     26, 2.5, 10, 36, 6.0, 18, name="t1_east_pier")
    wb.aabb(2, "MAT_CONCRETE", -24, 15.0, -44, -12, 18.0, -34, name="t2_inner_weir")
    wb.aabb(2, "MAT_CONCRETE", -32, 17.5, 44, -16, 20.5, 56, name="t2_sw_arch_deck")
    wb.aabb(3, "MAT_SLATE",     12, 41.5, -52, 26, 45.0, -38, name="t3_ne_spire_deck")
    wb.aabb(3, "MAT_SLATE",     26, 46.5, 20, 42, 50.0, 36, name="t3_se_choir")
    wb.aabb(4, "MAT_METAL",    -42, 61.5, 62, -24, 65.5, 78, name="t4_sw_winch")
    wb.aabb(5, "MAT_GOLD",      0, 97.5, 36, 14, 101.0, 48, name="t5_south_altar")

    # =========================================================================
    # TIER GATES (exact start/goal coordinates for RX 6900 XT RL training!)
    # =========================================================================
    wb.tier_gates = [
        {"tier": 1, "start": (0.0, 6.0, -28.0),    "goal": (26.0, 11.5, -32.0), "max_ticks": 900},
        {"tier": 2, "start": (28.0, 11.5, -32.0),  "goal": (56.5, 13.0, -32.0), "max_ticks": 900},
        {"tier": 3, "start": (-56.0, 26.5, -45.0), "goal": (-58.0, 40.5, -17.5),"max_ticks": 900},
        {"tier": 4, "start": (12.0, 54.0, 62.0),   "goal": (60.0, 60.0, 62.0),  "max_ticks": 1000},
        {"tier": 5, "start": (65.0, 76.0, -34.0),  "goal": (19.0, 95.0, -34.0), "max_ticks": 1100},
    ]

    # =========================================================================
    # BEACONS & GUARDIANS (strictly centered on clear open T3 & T5 arenas!)
    # =========================================================================
    t3a = wb.decks_by_name["t3_arena"]
    t5a = wb.decks_by_name["t5_arena"]
    wb.beacons = [
        {
            "id": "beacon_t3", "name": "Belfry Resonance", "tier": 3,
            "x": t3a.cx * S, "y": (t3a.y1 + 0.5) * S, "z": t3a.cz * S,
            "cashPerTick": 180, "gemChance": 0.25,
            "deck": "t3_arena",
        },
        {
            "id": "beacon_t5", "name": "Solar Crown", "tier": 5,
            "x": t5a.cx * S, "y": (t5a.y1 + 0.5) * S, "z": t5a.cz * S,
            "cashPerTick": 650, "gemChance": 0.55,
            "deck": "t5_arena",
        },
    ]
    wb.guardians = [
        {
            "id": "guard_t3", "name": "Bell-Warden Sentinel", "tier": 3,
            "x": t3a.cx * S, "y": (t3a.y1 + 7.5) * S, "z": t3a.cz * S,
            "radius": 10.0 * S, "shards": 5, "cooldown": 95,
            "deck": "t3_arena",
        },
        {
            "id": "guard_t5", "name": "Astrolabe Archon", "tier": 5,
            "x": t5a.cx * S, "y": (t5a.y1 + 8.5) * S, "z": t5a.cz * S,
            "radius": 12.0 * S, "shards": 7, "cooldown": 120,
            "deck": "t5_arena",
        },
    ]

    # =========================================================================
    # CRYSTAL SOCKETS (48 well-spaced sockets across all 5 tiers!)
    # =========================================================================
    socket_specs = [
        # T1 (10)
        ("dock_e", -3, 0), ("dock_w", 3, 0), ("dock_s", 0, -3), ("dock_n", 0, -3),
        ("t1_cause_ne", 0, 0), ("t1_cause_se", 2, -2), ("t1_cause_sw", -2, 0),
        ("t1_cause_nw", 0, 0), ("t1_gate_deck", 0, 0), ("t1_sw_plaza", 0, 0),
        # T2 (10)
        ("t2_intake", 0, 0), ("t2_span_1", 0, 0), ("t2_span_2", 0, 0), ("t2_span_3", 0, 0),
        ("t2_split_safe", 0, 0), ("t2_split_weir", -4, 0), ("t2_split_weir", 4, 0),
        ("t2_reservoir", 0, 0), ("t2_outpost_e", 0, 0), ("t2_outpost_se", 0, 0),
        # T3 (10)
        ("t3_balcony", -6, 0), ("t3_balcony", 6, 0), ("t3_west_loft", 0, 0),
        ("t3_sw_spire_base", 0, 0), ("t3_arena", -9, -8), ("t3_arena", 9, 8),
        ("t3_shortcut_beam", 0, 0), ("t3_nw_watch", 0, 0), ("t3_launch", 0, 0),
        ("t3_east_bell", 0, 0),
        # T4 (9)
        ("t4_quay", 0, 0), ("t4_barge_1", 0, 0), ("t4_barge_2", 0, 0),
        ("t4_north_gantry", 0, 0), ("t4_jib_beam", 0, 0), ("t4_south_crane", 0, 0),
        ("t4_se_dock", 0, 0), ("t4_ne_overlook", 0, 0), ("t4_launch", 0, 0),
        # T5 (9)
        ("t5_entry", 0, 0), ("t5_blade_n", 0, 0), ("t5_blade_nw", 0, 0),
        ("t5_blade_w", 0, 0), ("t5_wing_e", 0, 0), ("t5_wing_se", 0, 0),
        ("t5_arena", -11, -10), ("t5_arena", 11, -10), ("t5_arena", 0, 12),
    ]
    for dname, ox, oz in socket_specs:
        wb.add_socket(dname, ox, oz)

    # =========================================================================
    # BOOST / JUMP PADS (8 solved ballistic arcs!)
    # =========================================================================
    wb.add_boost_pad("t1_se_plaza", 0, 0, "t2_outpost_se", 0, 0, T=1.05, kind="jump")
    wb.add_boost_pad("t1_sw_plaza", 0, 0, "t2_sw_arch_deck", 0, 0, T=1.10, kind="jump")
    wb.add_boost_pad("t1_nw_overlook", 0, 0, "t2_reservoir", 4, 4, T=1.15, kind="jump")
    wb.add_boost_pad("t2_split_weir", 5, 0, "t2_reservoir", 4, -5, T=0.80, kind="boost")
    wb.add_boost_pad("t2_canal_south", 0, 0, "t3_launch", 0, -3, T=1.25, kind="jump")
    wb.add_boost_pad("t3_east_bell", 0, 0, "t4_barge_2", 0, 0, T=1.20, kind="jump")
    wb.add_boost_pad("t3_south_buttress", 0, 0, "t4_south_crane", 0, 0, T=1.10, kind="jump")
    wb.add_boost_pad("t4_ne_overlook", 0, 0, "t5_blade_n", 0, 0, T=1.30, kind="jump")

    # =========================================================================
    # HOLLOW GLOWING ZIP-RINGS (14 fast-travel aerial sky-highways!)
    # =========================================================================
    wb.add_zip_ring(1, (20, 13.5, 16),   "t2_outpost_e",   0, 0, T=1.05)
    wb.add_zip_ring(1, (-34, 15.0, -20), "t2_reservoir",   6, 4, T=1.05)
    wb.add_zip_ring(2, (62, 22.0, -56),  "t2_span_2",      0, 0, T=0.85)
    wb.add_zip_ring(2, (48, 28.0, -40),  "t3_ne_spire_deck", 0, 0, T=1.20)
    wb.add_zip_ring(2, (58, 28.0, 22),   "t3_east_bell",   0, 0, T=1.20)
    wb.add_zip_ring(2, (-22, 32.0, 52),  "t3_arena",       6, -6, T=1.00)
    wb.add_zip_ring(3, (-72, 50.0, 20),  "t3_sw_spire_base", 0, 0, T=0.85)
    wb.add_zip_ring(3, (-56, 56.0, -28), "t4_sw_winch",    0, 0, T=1.35)
    wb.add_zip_ring(3, (-22, 58.0, 68),  "t4_south_crane", 0, 0, T=1.15)
    wb.add_zip_ring(3, (36, 56.0, 26),   "t4_barge_1",     0, 0, T=1.15)
    wb.add_zip_ring(4, (86, 74.0, -18),  "t4_north_gantry", 0, 0, T=0.95)
    wb.add_zip_ring(4, (28, 78.0, 82),   "t5_south_altar", 0, 0, T=1.40)
    wb.add_zip_ring(4, (54, 86.0, -12),  "t5_wing_e",      0, 0, T=1.25)
    wb.add_zip_ring(5, (-22, 112.0, -24),"t5_arena",       -6, -4, T=0.95)

    # =========================================================================
    # SCULPTED NON-COLLIDING ARCHITECTURE (CanCollide = false, 1:1 GPU parity!)
    # =========================================================================

    # --- 0. REFINED STEPPED BUTTRESS PIERS (tucked cleanly inside silhouette, no giant foreground bar!) ---
    mega_legs = [
        (1, "MAT_STONE",    22, -28, -8, 11.5, 3.0),
        (2, "MAT_STONE",   -52, -44, -8, 22.5, 3.4),
        (3, "MAT_OBSIDIAN",-24,  48, -8, 43.0, 3.6),
        (4, "MAT_STEEL",    60,  58, -8, 56.0, 3.4),
    ]
    for tier, mat, lx, lz, y0, y1, w in mega_legs:
        wb.deck_pillar(tier, mat, lx, lz, y0, y1, w=w, cap=True)
        # Wide stepped basalt bedrock foundation emerging cleanly out of the Abyss Sea!
        wb.dec(tier, "MAT_CLIFF", lx, 0.8, lz, w + 7.5, 4.6, w + 7.5)
        wb.dec(tier, "MAT_STONE", lx, 3.6, lz, w + 4.4, 1.8, w + 4.4)
        # Stepped horizontal collar bands every 12m for sculpted masonry/industrial detail!
        yb = y0 + 10.0
        while yb < y1 - 6.0:
            wb.dec(tier, "MAT_GOLD" if tier >= 3 else "MAT_STONE", lx, yb, lz, w + 1.2, 0.85, w + 1.2)
            yb += 12.0
        # Flared stone/steel root buttress braces anchored onto the bedrock plinth!
        for dx, dz in ((-1 if lx > 0 else 1, 0), (0, -1 if lz > 0 else 1)):
            wb.strut(tier, "MAT_OBSIDIAN", (lx + dx * 5.0, 2.0, lz + dz * 5.0), (lx, 18.0, lz),
                     thickness=1.4, height=1.8, register_support=False)

    # Ground EVERY static deck with 100% consistent, low-clutter architectural engineering!
    #   T1 & T2: Grounded tapered stone piers + stepped rocky islets
    #   T3:      4 Monumental Cathedral Buttress Towers + sweeping arched flying-buttresses (ZERO prison-bar column forest!)
    #   T4:      Unified Sky-Barge ironclad hull + 4 oversized brass ducted gyro-turbine pods on outriggers
    #   T5:      Gilded Celestial Orrery keel + carved brass spot-lantern housings + radial forged-brass trusses
    def add_t3_cathedral_keel(d: Box) -> None:
        # Clean vaulted obsidian-slate & brass corbelled under-deck with flying-buttress struts into central spine!
        wb.dec(3, "MAT_OBSIDIAN", d.cx, d.y0 - 1.2, d.cz, d.sx * 0.86, 2.4, d.sz * 0.86)
        wb.dec(3, "MAT_GOLD",     d.cx, d.y0 - 2.55, d.cz, d.sx * 0.80, 0.45, d.sz * 0.80)
        wb.dec(3, "MAT_SLATE",    d.cx, d.y0 - 3.65, d.cz, d.sx * 0.56, 1.8, d.sz * 0.56)
        # 4 corner diagonal steel/stone brackets visually locking the keel onto a brass gyro-ring stabilizer
        wb.dec(3, "MAT_GOLD",     d.cx, d.y0 - 4.7, d.cz, min(d.sx, d.sz) * 0.52, 0.55, min(d.sx, d.sz) * 0.52, shape="Cylinder")
        wb.dec(3, "MAT_TRIM",     d.cx, d.y0 - 5.1, d.cz, min(d.sx, d.sz) * 0.34, 0.40, min(d.sx, d.sz) * 0.34, shape="Cylinder")

    def add_monumental_pier(px: float, pz: float, y_top: float, w: float = 3.8) -> None:
        # Stepped wide tapered masonry buttress tower (only 4 hero towers for entire T3!)
        wb.dec(3, "MAT_CLIFF", px, 0.6, pz, w + 9.0, 4.8, w + 9.0)
        wb.dec(3, "MAT_STONE", px, 3.8, pz, w + 5.2, 2.4, w + 5.2)
        h = y_top - 4.0
        wb.dec(3, "MAT_OBSIDIAN", px, 4.0 + h * 0.35, pz, w * 1.18, h * 0.7, w * 1.18)
        wb.dec(3, "MAT_SLATE",    px, 4.0 + h * 0.78, pz, w * 0.96, h * 0.44, w * 0.96)
        for frac in (0.28, 0.56, 0.84):
            wb.dec(3, "MAT_GOLD", px, 4.0 + h * frac, pz, w * 1.28, 0.72, w * 1.28)
        for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            wb.strut(3, "MAT_STONE", (px + dx * 3.8, 3.5, pz + dz * 3.8), (px, 14.5, pz), thickness=1.4, height=1.6, register_support=False)

    def add_sky_barge_hull(tier: int, d: Box, hull_mat: str, trim_mat: str, compact: bool = False) -> None:
        # Tapered underside keel + brass armor waist belt (side-mounted ring belt on compact to clear t3_arena beacon!)
        if compact:
            wb.dec(tier, trim_mat, d.cx, d.y0 + 0.55, d.cz, d.sx + 0.9, 0.55, d.sz + 0.9)
        else:
            wb.dec(tier, hull_mat, d.cx, d.y0 - 1.25, d.cz, d.sx * 0.88, 2.5, d.sz * 0.88)
            wb.dec(tier, trim_mat, d.cx, d.y0 - 2.55, d.cz, d.sx * 0.84, 0.45, d.sz * 0.84)
            wb.dec(tier, "MAT_OBSIDIAN", d.cx, d.y0 - 3.65, d.cz, d.sx * 0.64, 1.9, d.sz * 0.64)
        # 4 corner Ducted-Fan Repulsor Nacelles (T4) OR tapered gilded lantern housings (T5)!
        pod_r = min(2.4, min(d.sx, d.sz) * 0.14)
        for sx in (-1, 1):
            for sz in (-1, 1):
                ox = d.cx + sx * (d.sx * 0.48 + 1.0)
                oz = d.cz + sz * (d.sz * 0.48 + 1.0)
                hx = d.cx + sx * (d.sx * 0.34)
                hz = d.cz + sz * (d.sz * 0.34)
                py_s = d.y0 + 0.9 if compact else d.y0 - 0.95
                wb.strut(tier, "MAT_STEEL" if tier == 4 else "MAT_GOLD",
                         (hx, d.y0 + 0.9 if compact else d.y0 - 1.5, hz), (ox, py_s, oz), thickness=0.85, height=0.95, register_support=False)
                # Deep ducted cylindrical cowling + brass rim collar + dark rotor cross-vanes
                wb.dec(tier, "MAT_OBSIDIAN", ox, py_s, oz, pod_r * 2.1, 2.2 if not compact else 1.6, pod_r * 2.1, shape="Cylinder")
                wb.dec(tier, trim_mat, ox, py_s + (0.85 if not compact else 0.6), oz, pod_r * 2.38, 0.42, pod_r * 2.38, shape="Cylinder")
                wb.dec(tier, trim_mat, ox, py_s - (0.85 if not compact else 0.6), oz, pod_r * 2.25, 0.35, pod_r * 2.25, shape="Cylinder")
                if tier == 4:
                    # Dark rotor blades recessed inside the bottom exhaust ring
                    wb.dec(4, "MAT_STEEL", ox, py_s - (1.0 if not compact else 0.72), oz, pod_r * 1.85, 0.22, 0.42)
                    wb.dec(4, "MAT_STEEL", ox, py_s - (1.0 if not compact else 0.72), oz, 0.42, 0.22, pod_r * 1.85)
                    wb.dec(4, "MAT_TRIM",  ox, py_s - (1.12 if not compact else 0.80), oz, pod_r * 1.25, 0.24, pod_r * 1.25, shape="Cylinder")
                else:
                    # Tapered gilded spot-lantern lens under T5 decks (no flat yellow coasters!)
                    wb.dec(5, "MAT_OBSIDIAN", ox, py_s - 1.15, oz, pod_r * 1.35, 0.55, pod_r * 1.35, shape="Cylinder")
                    wb.dec(5, "MAT_LANTERN",  ox, py_s - 1.45, oz, pod_r * 0.90, 0.45, pod_r * 0.90, shape="Sphere")

    def add_deck_dressing(d: Box) -> None:
        """Non-colliding architectural trim: corner bollards, edge striping, lanterns, railings & cargo props."""
        if d.name in ("t3_arena", "t5_arena"):
            # Keep arena interiors completely unobstructed for Beacon/Guardian combat!
            for sx in (-1, 1):
                for sz in (-1, 1):
                    bx = d.cx + sx * (d.sx * 0.5 - 1.2)
                    bz = d.cz + sz * (d.sz * 0.5 - 1.2)
                    wb.dec(d.tier, "MAT_GOLD" if d.tier == 5 else "MAT_OBSIDIAN", bx, d.y1 + 1.8, bz, 1.4, 3.6, 1.4)
                    wb.dec(d.tier, "MAT_TRIM", bx, d.y1 + 3.9, bz, 1.0, 1.0, 1.0, shape="Sphere")
            return
        if d.tier == 3:
            # Corner Gothic bollards + warm brass edge lanterns + low side trim curbs
            for sx in (-1, 1):
                for sz in (-1, 1):
                    wb.dec(3, "MAT_OBSIDIAN", d.cx + sx * (d.sx * 0.46), d.y1 + 0.9, d.cz + sz * (d.sz * 0.46), 1.1, 1.8, 1.1)
                    wb.dec(3, "MAT_GOLD",     d.cx + sx * (d.sx * 0.46), d.y1 + 1.9, d.cz + sz * (d.sz * 0.46), 1.35, 0.3, 1.35)
            wb.add_lantern(3, d.cx - d.sx * 0.42, d.y1, d.cz + d.sz * 0.42, "MAT_GOLD")
            wb.add_lantern(3, d.cx + d.sx * 0.42, d.y1, d.cz - d.sz * 0.42, "MAT_GOLD")
        elif d.tier == 4:
            # Layered steel deck plating + amber/charcoal industrial edge trim + corner bollards + railing segments + work lamps!
            for sx in (-1, 1):
                wb.dec(4, "MAT_GOLD", d.cx + sx * (d.sx * 0.5 - 0.6), d.y1 + 0.08, d.cz, 0.75, 0.16, d.sz - 2.4)
                wb.dec(4, "MAT_OBSIDIAN", d.cx + sx * (d.sx * 0.5 - 1.35), d.y1 + 0.07, d.cz, 0.45, 0.14, d.sz - 2.4)
            # Corner bollards & short side safety rails (leave center clear for jumps!)
            for sx in (-1, 1):
                for sz in (-1, 1):
                    bx = d.cx + sx * (d.sx * 0.46)
                    bz = d.cz + sz * (d.sz * 0.46)
                    wb.dec(4, "MAT_STEEL", bx, d.y1 + 0.9, bz, 0.95, 1.8, 0.95)
                    wb.dec(4, "MAT_GOLD",  bx, d.y1 + 1.9, bz, 1.1, 0.25, 1.1)
                # Partial rail along 30% corner span on Z ends
                rx = d.cx + sx * (d.sx * 0.30)
                for sz in (-1, 1):
                    rz = d.cz + sz * (d.sz * 0.48)
                    wb.dec(4, "MAT_STEEL", rx, d.y1 + 1.2, rz, d.sx * 0.24, 0.24, 0.24)
            # Subtle riveted inner walkway strip + warm work-lamp + corner crate/barrel on every T4 deck!
            wb.dec(4, "MAT_SLATE", d.cx, d.y1 + 0.04, d.cz, d.sx * 0.72, 0.08, d.sz * 0.72)
            wb.add_lantern(4, d.cx - d.sx * 0.42, d.y1, d.cz - d.sz * 0.42, "MAT_GOLD")
            cx, cz = d.cx + d.sx * 0.30, d.cz - d.sz * 0.32
            wb.dec(4, "MAT_BRICK", cx, d.y1 + 0.85, cz, 2.2, 1.7, 1.6, ry=12.0)
            wb.dec(4, "MAT_GOLD",  cx, d.y1 + 1.75, cz, 2.3, 0.18, 1.7, ry=12.0)
            wb.dec(4, "MAT_STEEL", cx - 1.9, d.y1 + 0.75, cz + 0.8, 1.2, 1.5, 1.2, shape="Cylinder")
        elif d.tier == 5:
            # Gilded corner obelisk finials & subtle recessed floor trim
            for sx in (-1, 1):
                for sz in (-1, 1):
                    bx = d.cx + sx * (d.sx * 0.44)
                    bz = d.cz + sz * (d.sz * 0.44)
                    wb.dec(5, "MAT_GOLD", bx, d.y1 + 1.35, bz, 0.85, 2.7, 0.85)
                    wb.dec(5, "MAT_TRIM", bx, d.y1 + 3.0,  bz, 0.75, 0.75, 0.75, shape="Sphere")

    for d in wb.col_boxes:
        if d.name in ("dock_e", "dock_w", "dock_s", "dock_n", "t1_shortcut_beam",
                      "t2_split_weir", "t3_shortcut_beam", "t4_jib_beam", "t5_solar_beam"):
            continue
        if d.mat == "MAT_ANCHOR":
            continue
        if d.tier == 1:
            wb.deck_pillar(1, "MAT_CLIFF", d.cx, d.cz, -5.0, d.y0, w=min(d.sx, d.sz) * 0.42, cap=False)
            wb.dec(1, "MAT_CLIFF", d.cx, 0.45, d.cz, min(d.sx, d.sz) * 0.56, 2.4, min(d.sx, d.sz) * 0.56)
        elif d.tier == 2:
            if d.name == "t2_span_3":
                wb.deck_pillar(2, "MAT_STONE", d.x0 - 1.5, d.cz, -4.0, d.y0, w=2.8, cap=True)
                wb.deck_pillar(2, "MAT_STONE", d.x1 + 1.5, d.cz, -4.0, d.y0, w=2.8, cap=True)
                wb.dec(2, "MAT_CLIFF", d.x0 - 1.5, 0.5, d.cz, 6.8, 3.2, 6.8)
                wb.dec(2, "MAT_CLIFF", d.x1 + 1.5, 0.5, d.cz, 6.8, 3.2, 6.8)
            else:
                wb.deck_pillar(2, "MAT_STONE", d.cx, d.cz, -4.0, d.y0, w=3.0, cap=True)
                wb.dec(2, "MAT_CLIFF", d.cx, 0.5, d.cz, 7.6, 3.2, 7.6)
        elif d.tier == 3:
            if d.name == "t3_arena":
                add_monumental_pier(d.cx - 12.0, d.cz - 10.0, d.y0, w=3.6)
                add_monumental_pier(d.cx + 7.5,  d.cz + 10.0, d.y0, w=3.6)
            elif d.name == "t3_east_bell":
                # Single monumental masonry pier shifted north clear of +X bridge corridor + 4 heavy corner corbel brackets!
                px, pz = d.cx, d.cz - 5.5
                add_monumental_pier(px, pz, d.y0, w=3.4)
                for sx in (-1, 1):
                    for sz in (-1, 1):
                        wb.strut(3, "MAT_STONE", (px, d.y0 - 12.5, pz), (d.cx + sx * (d.sx * 0.42), d.y0 - 0.8, d.cz + sz * (d.sz * 0.42)), thickness=1.25, height=1.35, register_support=False)
            elif d.name == "t3_balcony":
                add_monumental_pier(d.cx, d.cz, d.y0, w=3.4)
                for sx in (-1, 1):
                    wb.strut(3, "MAT_STONE", (d.cx, d.y0 - 11.0, d.cz), (d.cx + sx * 10.5, d.y0 - 0.8, d.cz), thickness=1.2, height=1.3, register_support=False)
            elif d.name in ("t3_nw_watch", "t3_ne_spire_deck", "t3_south_buttress"):
                # Ground outer corner T3 bastions cleanly so ZERO decks float ungrounded in mid-air!
                add_monumental_pier(d.cx, d.cz, d.y0, w=3.0)
                for sx in (-1, 1):
                    wb.strut(3, "MAT_STONE", (d.cx, d.y0 - 9.5, d.cz), (d.cx + sx * 6.5, d.y0 - 0.8, d.cz), thickness=1.0, height=1.1, register_support=False)
            else:
                add_t3_cathedral_keel(d)
                # Diagonal flying-buttress girders visually tying EVERY inner T3 deck to its nearest grounded bastion/spine!
                target_map = {
                    "t3_west_loft":     (-58.0, 36.5, -17.5),
                    "t3_sw_spire_base": (-36.0, 32.0, 46.0),
                    "t3_choir_arch":    (2.0, 38.0, 1.0),
                    "t3_launch":        (-16.5, 36.0, 66.0),
                    "t3_se_choir":      (2.0, 38.0, 1.0),
                }
                if d.name in target_map:
                    tp = target_map[d.name]
                    wb.strut(3, "MAT_STEEL", tp, (d.cx, d.y0 - 2.0, d.cz), thickness=1.2, height=1.4, register_support=False)
            add_deck_dressing(d)
        elif d.tier == 4:
            # EVERY single T4 shipyard deck (including t4_sw_winch & t4_north_gantry!) gets unified Sky-Barge hull + 4 corner gyro-turbines!
            add_sky_barge_hull(4, d, "MAT_STEEL", "MAT_GOLD", compact=(d.name == "t4_sw_winch"))
            add_deck_dressing(d)
        elif d.tier == 5:
            add_sky_barge_hull(5, d, "MAT_OBSIDIAN", "MAT_GOLD")
            add_deck_dressing(d)

    # --- 1. T1 LOCK-GATE BASIN: Sluice Arches, Waterfalls, Canal Barge, Trees, Lanterns ---
    # Sluice gatehouse decorative twin portal framing t1_gate_deck north/east vista (stays clear of dock corridors!)
    gd = wb.decks_by_name["t1_gate_deck"]
    for pz in (gd.z0 + 1.5, gd.z1 - 1.5):
        wb.dec(1, "MAT_BRICK", gd.x0 + 1.8, gd.y1 + 4.8, pz, 2.2, 9.6, 2.2)
    wb.dec(1, "MAT_SANDSTONE", gd.x0 + 1.8, gd.y1 + 9.9, gd.cz, 2.8, 1.4, gd.sz - 1.2)
    wb.dec(1, "MAT_TRIM", gd.x0 + 1.8, gd.y1 + 9.1, gd.cz, 1.1, 0.45, gd.sz - 3.6)

    # Central Basin stone-rimmed cistern pool (grounded cleanly so water sits inside masonry!)
    wb.dec(1, "MAT_STONE", 0, 1.3, 0, 17.5, 2.6, 17.5)
    for rx, rz, sx, sz in ((0, 8.6, 18.2, 1.4), (0, -8.6, 18.2, 1.4), (8.6, 0, 1.4, 18.2), (-8.6, 0, 1.4, 18.2)):
        wb.dec(1, "MAT_SANDSTONE", rx, 2.8, rz, sx, 1.2, sz)
    wb.dec(1, "MAT_WATER", 0, 2.9, 0, 15.8, 0.5, 15.8)
    wb.dec(1, "MAT_WATER", -5.0, 5.2, -13.0, 4.2, 7.2, 0.5)
    wb.dec(1, "MAT_WATER", 12.0, 5.2, -13.0, 3.6, 7.2, 0.5)

    # Sunken wooden/steel cargo barge sitting in the SE moat edge
    wb.dec(1, "MAT_METAL", -10, 4.2, 27, 8.5, 1.5, 4.2, ry=16.0)
    wb.dec(1, "MAT_BRICK", -11.5, 5.4, 27.4, 2.4, 1.4, 2.4, ry=16.0)

    # Warm lush terrace planters & lanterns around T1 bastions (strictly outside cardinal hub lanes!)
    for tx, ty, tz, sc in (
        (21, 6.0, -21, 0.9), (21, 6.0, 19, 1.0), (-22, 6.0, 17, 0.95),
        (-21, 6.0, -21, 0.85), (-28, 7.5, 32, 1.1), (26, 7.5, 34, 1.05),
    ):
        wb.add_tree(1, tx, ty, tz, scale=sc)
    for lx, ly, lz in (
        (14, 6.0, -8), (-12, 6.0, 8), (8, 6.0, 10), (31, 11.5, -38), (31, 11.5, -26),
        (-34, 8.0, -23), (26, 7.5, 26),
    ):
        wb.add_lantern(1, lx, ly, lz, "MAT_GOLD")

    # Under-dock arch brackets keeping the 4 cardinal docks looking deeply engineered
    for cx, cz, axis in ((32, 0, "X"), (-32, 0, "X"), (0, 32, "Z"), (0, -32, "Z")):
        if axis == "X":
            wb.dec(1, "MAT_STONE", cx, 0.5, cz, 20.0, 3.0, 10.5)
            wb.dec(1, "MAT_TRIM", cx, 2.1, cz + 5.6, 18.0, 0.35, 0.35)
            wb.dec(1, "MAT_TRIM", cx, 2.1, cz - 5.6, 18.0, 0.35, 0.35)
        else:
            wb.dec(1, "MAT_STONE", cx, 0.5, cz, 10.5, 3.0, 20.0)
            wb.dec(1, "MAT_TRIM", cx + 5.6, 2.1, cz, 0.35, 0.35, 18.0)
            wb.dec(1, "MAT_TRIM", cx - 5.6, 2.1, cz, 0.35, 0.35, 18.0)

    # --- 2. T2 BROKEN AQUEDUCT: Smooth 16-Seg Vaulted Stone Arches & Railings ---
    aq_spans = [
        ((56.5, -38), (58, -52), 7.5, 13.0),
        ((58, -62),   (34, -66), 9.0, 15.5),
        ((24, -62),   (11, -48), 14.0, 19.0),
        ((-8, -48),   (-19, -58), 18.0, 21.0),
        ((-32, -58),  (-46, -48), 17.5, 22.5),
    ]
    for p0, p1, yb, yd in aq_spans:
        wb.add_arch_span(2, "MAT_STONE", p0, p1, yb, yd, width=2.8, segments=14)

    # Extra decorative stone parapet crenellations & side lanterns on Aqueduct decks
    for nm in ("t2_intake", "t2_span_1", "t2_span_2", "t2_span_3", "t2_split_safe"):
        d = wb.decks_by_name[nm]
        for k in range(3):
            ox = -d.sx * 0.34 + k * d.sx * 0.34
            wb.dec(2, "MAT_STONE", d.cx + ox, d.y1 + 0.55, d.z0 + 0.5, 2.2, 1.1, 0.9)

    # Grounded Central Clockwork Spine rising out of a GRAND octagonal sea-fortress plinth!
    wb.dec(1, "MAT_CLIFF", 0.0, 0.2, 0.0, 28.0, 5.2, 28.0, shape="Cylinder")
    wb.dec(1, "MAT_STONE", 0.0, 2.6, 0.0, 21.0, 2.2, 21.0)
    wb.dec(1, "MAT_STONE", 0.0, 2.6, 0.0, 21.0, 2.2, 21.0, ry=45.0)
    wb.dec(1, "MAT_GOLD",  0.0, 3.8, 0.0, 19.6, 0.35, 19.6, shape="Cylinder")
    for ba in range(8):
        ang = ba * (math.pi * 0.25)
        bx, bz = math.cos(ang) * 11.5, math.sin(ang) * 11.5
        wb.dec(1, "MAT_OBSIDIAN", bx, 2.2, bz, 2.2, 4.4, 2.2, ry=math.degrees(ang))
        if ba % 2 == 0:
            wb.add_lantern(1, math.cos(ang) * 9.5, 3.7, math.sin(ang) * 9.5, "MAT_GOLD")
    wb.dec(3, "MAT_OBSIDIAN", 2.0, 52.0, 1.0, 4.8, 102.0, 4.8)
    for hy in range(18, 100, 14):
        wb.dec(5 if hy > 74 else 3, "MAT_GOLD", 2.0, float(hy), 1.0, 6.8, 1.15, 6.8)
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        wb.strut(2, "MAT_OBSIDIAN", (sx * 8.5, 3.2, sz * 8.5), (2.0, 24.0, 1.0), thickness=1.4, height=1.6, register_support=False)
        wb.strut(5, "MAT_GOLD", (2.0, 78.0, 1.0), (8.0 + sx * 16.0, 104.0, 2.0 + sz * 16.0), thickness=1.35, height=1.5, register_support=False)

    # Flowing turquoise water channels recessed neatly along T2 Aqueduct deck flanks w/ open spout exit!
    for nm in ("t2_intake", "t2_span_1", "t2_span_2", "t2_split_safe"):
        d = wb.decks_by_name[nm]
        wb.dec(2, "MAT_WATER", d.cx, d.y1 + 0.09, d.z0 + 1.8, d.sx - 1.4, 0.28, 2.2)
        wb.dec(2, "MAT_STONE", d.cx, d.y1 + 0.26, d.z0 + 0.6, d.sx - 1.2, 0.56, 0.45)

    # Clean Symmetrical West Aqueduct Gatehouse (buttresses tucked strictly flush to deck!)
    res = wb.decks_by_name["t2_reservoir"]
    for side in (-1, 1):
        px = res.cx + side * 10.2
        wb.dec(2, "MAT_STONE", px, res.y1 + 6.5, res.z0 + 2.0, 2.8, 13.0, 3.0)
        wb.dec(2, "MAT_GOLD",  px, res.y1 + 12.6, res.z0 + 2.0, 3.3, 0.55, 3.5)
        wb.dec(2, "MAT_CONCRETE", px, res.y1 + 13.2, res.z0 + 2.0, 3.6, 0.65, 3.8)
    wb.dec(2, "MAT_STONE", res.cx, res.y1 + 14.0, res.z0 + 2.0, 23.6, 1.8, 3.2)
    wb.dec(2, "MAT_GOLD",  res.cx, res.y1 + 15.05, res.z0 + 2.0, 24.0, 0.35, 3.5)
    wb.add_arch_span(2, "MAT_STONE", (res.cx - 10.0, res.z0 + 2.0), (res.cx + 10.0, res.z0 + 2.0),
                     res.y1 + 8.8, res.y1 + 13.2, width=2.8, segments=18)
    # Sculpted stone overflow sluice spout exiting cleanly past parapet crenellations!
    wb.dec(2, "MAT_STONE", -25.0, 22.1, -80.4, 6.2, 0.85, 2.8)
    wb.dec(2, "MAT_WATER", -25.0, 22.8, -79.2, 4.8, 0.65, 5.2)
    wb.dec(2, "MAT_WATER", -25.0, 11.8, -81.8, 4.8, 22.4, 0.85)
    # Recessed stone rim around t2_span_3 blue water edge (fixes raw corner blue strip!)
    t2s3 = wb.decks_by_name["t2_span_3"]
    wb.dec(2, "MAT_STONE", t2s3.cx, t2s3.y1 + 0.25, t2s3.z0 + 2.8, t2s3.sx - 1.2, 0.55, 0.45)
    # Second East waterfall pouring cleanly off a stone spout on t2_intake!
    wb.dec(2, "MAT_STONE", 56.5, 12.5, -23.0, 5.8, 0.8, 2.4)
    wb.dec(2, "MAT_WATER", 56.5, 13.0, -23.4, 4.4, 0.55, 2.6)
    wb.dec(2, "MAT_WATER", 56.5, 6.8, -22.2, 4.4, 12.4, 0.8)

    # Aqueduct curb stones & side bollards
    for nm in ("t2_intake", "t2_span_1", "t2_span_2", "t2_span_3", "t2_outpost_e", "t2_outpost_se"):
        d = wb.decks_by_name[nm]
        for sx in (-1, 1):
            wb.add_lantern(2, d.cx + sx * (d.sx * 0.42), d.y1, d.z1 - 1.5, "MAT_TRIM")

    # --- 3. T3 FRACTURED BELFRY: True Open-Arch Gothic Bell Towers w/ 8-Ring Cast Bronze Bells & Recessed Lancets! ---
    def add_belfry_spire(x: float, z: float, y_base: float, height: float, w: float = 5.4) -> None:
        lower_h = height * 0.58
        belfry_h = height * 0.36
        # Grounded shaft + corner buttress pilasters
        wb.dec(3, "MAT_OBSIDIAN", x, y_base + lower_h * 0.5, z, w * 0.86, lower_h, w * 0.86)
        for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            wb.dec(3, "MAT_SLATE", x + sx * w * 0.44, y_base + lower_h * 0.5, z + sz * w * 0.44,
                   w * 0.28, lower_h, w * 0.28)
        # Recessed dark Gothic lancet slits framed cleanly by stone mullions (no floating yellow bars!)
        for sx, sz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            # Deep inset stone surround + dark slit opening + slim brass center mullion
            wb.dec(3, "MAT_SLATE", x + sx * w * 0.43, y_base + lower_h * 0.54, z + sz * w * 0.43,
                   0.35 if sx else 1.8, lower_h * 0.42, 1.8 if sx else 0.35)
            wb.dec(3, "MAT_OBSIDIAN", x + sx * w * 0.45, y_base + lower_h * 0.54, z + sz * w * 0.45,
                   0.28 if sx else 1.05, lower_h * 0.36, 1.05 if sx else 0.28)
            wb.dec(3, "MAT_STEEL", x + sx * w * 0.46, y_base + lower_h * 0.54, z + sz * w * 0.46,
                   0.18 if sx else 0.16, lower_h * 0.35, 0.16 if sx else 0.18)
        belt_y = y_base + lower_h
        wb.dec(3, "MAT_GOLD", x, belt_y, z, w * 1.22, 0.95, w * 1.22)
        # OPEN 4-PIER BELFRY CHAMBER
        for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            wb.dec(3, "MAT_SLATE", x + sx * w * 0.42, belt_y + belfry_h * 0.5, z + sz * w * 0.42,
                   w * 0.24, belfry_h, w * 0.24)
        # Smooth 12-tier flared cast-bronze bell seated FLUSH into visible low timber yoke headstock + bell rope!
        bell_top = belt_y + belfry_h * 0.72
        wb.dec(3, "MAT_BRICK", x, bell_top + 0.35, z, w * 0.88, 0.95, 1.35)
        for csx in (-0.8, 0.8):
            wb.dec(3, "MAT_STEEL", x + csx, bell_top - 0.10, z, 0.30, 1.75, 0.38)
        wb.dec(3, "MAT_GOLD", x, bell_top - 0.15, z, w * 0.28, 0.9, w * 0.28, shape="Cylinder")
        bell_profile = (
            (-0.62, 0.23, 0.42), (-0.98, 0.27, 0.42), (-1.34, 0.30, 0.42),
            (-1.70, 0.33, 0.42), (-2.06, 0.36, 0.42), (-2.42, 0.39, 0.42),
            (-2.78, 0.43, 0.42), (-3.12, 0.48, 0.42), (-3.44, 0.54, 0.38),
            (-3.72, 0.60, 0.34), (-3.96, 0.66, 0.28), (-4.14, 0.70, 0.22),
        )
        for off_y, frac_w, h_seg in bell_profile:
            wb.dec(3, "MAT_GOLD", x, bell_top + off_y, z, w * frac_w, h_seg, w * frac_w, shape="Cylinder")
        wb.dec(3, "MAT_OBSIDIAN", x, bell_top - 4.45, z, 0.82, 0.82, 0.82, shape="Sphere")
        wb.dec(3, "MAT_SANDSTONE", x + 0.7, bell_top - 5.2, z + 0.7, 0.22, 8.2, 0.22, shape="Cylinder")
        # Upper cornice + clean 4-sided pyramid slate steeple + brass finial!
        roof_y = belt_y + belfry_h
        wb.dec(3, "MAT_GOLD", x, roof_y + 0.48, z, w * 1.28, 0.88, w * 1.28)
        for ry in (0.0, 90.0, 180.0, 270.0):
            wb.dec(3, "MAT_OBSIDIAN", x, roof_y + 3.4, z, w * 0.98, 5.2, w * 0.98, shape="Wedge", ry=ry)
        wb.dec(3, "MAT_GOLD", x, roof_y + 7.2, z, 0.42, 3.4, 0.42, shape="Cylinder")
        wb.dec(3, "MAT_TRIM", x, roof_y + 9.0, z, 1.05, 1.05, 1.05, shape="Sphere")

    # Place Twin Bell Towers OUTSIDE the open t3_arena so beacon_t3 & guard_t3 are 100% clear!
    add_belfry_spire(-50.0, 68.0, 44.0, 26.0, w=5.6)   # West-South Grand Spire
    add_belfry_spire(-2.0,  78.0, 46.0, 22.0, w=4.8)   # South-East Chime Spire
    add_belfry_spire(-86.0, -48.0, 44.0, 18.0, w=4.6)  # Northwest Watch Spire

    # Grounded flying buttresses connecting bell towers into nearby decks (no floating shard debris!)
    wb.strut(3, "MAT_SLATE", (-50.0, 58.0, 68.0), (-58.0, 45.5, 44.0), thickness=1.6, height=2.0, register_support=False)
    wb.strut(3, "MAT_SLATE", (-2.0, 58.0, 78.0), (10.0, 53.5, 68.0), thickness=1.5, height=1.8, register_support=False)

    # Hanging giant bronze bell flanking t3_arena outside its edge!
    wb.dec(3, "MAT_GOLD", -45.0, 59.0, 56.0, 4.4, 4.8, 4.4, shape="Cylinder")
    wb.strut(3, "MAT_STEEL", (-50.0, 66.0, 68.0), (-45.0, 61.5, 56.0), thickness=0.7, register_support=False)
    wb.strut(3, "MAT_STEEL", (-48.0, 47.0, 46.0), (-45.0, 61.5, 56.0), thickness=0.7, register_support=False)

    # --- 4. T4 CANTILEVERED CRANE SHIPYARD: Open Cross-Braced Lattice Cranes & Rigging! ---
    def add_lattice_boom(p0: tuple[float, float, float], p1: tuple[float, float, float],
                         sep: float = 0.85, bays: int = 5) -> None:
        # Twin parallel chord rails + X-brace diagonal truss struts!
        dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        hl = math.hypot(dx, dz) or 1.0
        px, pz = -dz / hl * sep, dx / hl * sep
        a0, a1 = (p0[0] + px, p0[1], p0[2] + pz), (p1[0] + px, p1[1], p1[2] + pz)
        b0, b1 = (p0[0] - px, p0[1], p0[2] - pz), (p1[0] - px, p1[1], p1[2] - pz)
        wb.strut(4, "MAT_STEEL", a0, a1, thickness=0.55, height=0.55, register_support=False)
        wb.strut(4, "MAT_STEEL", b0, b1, thickness=0.55, height=0.55, register_support=False)
        for bi in range(bays):
            t0, t1 = bi / bays, (bi + 1) / bays
            la = (a0[0] + (a1[0]-a0[0])*t0, a0[1] + (a1[1]-a0[1])*t0, a0[2] + (a1[2]-a0[2])*t0)
            lb = (b0[0] + (b1[0]-b0[0])*t0, b0[1] + (b1[1]-b0[1])*t0, b0[2] + (b1[2]-b0[2])*t0)
            na = (a0[0] + (a1[0]-a0[0])*t1, a0[1] + (a1[1]-a0[1])*t1, a0[2] + (a1[2]-a0[2])*t1)
            nb = (b0[0] + (b1[0]-b0[0])*t1, b0[1] + (b1[1]-b0[1])*t1, b0[2] + (b1[2]-b0[2])*t1)
            wb.strut(4, "MAT_STEEL", la, nb, thickness=0.35, height=0.35, register_support=False)
            wb.strut(4, "MAT_STEEL", lb, na, thickness=0.35, height=0.35, register_support=False)

    def add_crane_gantry(anchor_name: str, base_p1: tuple[float, float, float],
                         base_p2: tuple[float, float, float], mast_top: tuple[float, float, float]) -> None:
        anc = wb.decks_by_name[anchor_name]
        ap = (anc.cx, anc.y1, anc.cz)
        ap_bot = (anc.cx, anc.y0, anc.cz)
        # Heavy steel A-frame legs with winch base housings, gusset brackets & cable drum!
        wb.dec(4, "MAT_OBSIDIAN", base_p1[0], base_p1[1] + 1.0, base_p1[2], 2.8, 2.0, 2.8)
        wb.dec(4, "MAT_OBSIDIAN", base_p2[0], base_p2[1] + 1.0, base_p2[2], 2.8, 2.0, 2.8)
        # Winch drum + brass flange caps between crane legs
        wx, wy, wz = (base_p1[0] + base_p2[0]) * 0.5, (base_p1[1] + base_p2[1]) * 0.5 + 1.3, (base_p1[2] + base_p2[2]) * 0.5
        wb.dec(4, "MAT_STEEL", wx, wy, wz, 2.4, 2.0, 2.4, shape="Cylinder", rz=90.0)
        wb.dec(4, "MAT_GOLD",  wx, wy, wz, 2.8, 0.35, 2.8, shape="Cylinder", rz=90.0)
        wb.strut(4, "MAT_STEEL", base_p1, mast_top, thickness=1.15, height=1.15)
        wb.strut(4, "MAT_STEEL", base_p2, mast_top, thickness=1.15, height=1.15)
        # Cross brace halfway down A-frame + gusset collar at apex!
        mid1 = ((base_p1[0] + mast_top[0]) * 0.5, (base_p1[1] + mast_top[1]) * 0.5, (base_p1[2] + mast_top[2]) * 0.5)
        mid2 = ((base_p2[0] + mast_top[0]) * 0.5, (base_p2[1] + mast_top[1]) * 0.5, (base_p2[2] + mast_top[2]) * 0.5)
        wb.strut(4, "MAT_STEEL", mid1, mid2, thickness=0.85, height=0.85)
        wb.dec(4, "MAT_OBSIDIAN", mast_top[0], mast_top[1], mast_top[2], 2.6, 1.8, 2.6)
        # Open cross-braced lattice jib boom jutting over the grapple anchor!
        boom_end = (anc.cx, mast_top[1] - 1.5, anc.cz)
        add_lattice_boom(mast_top, boom_end, sep=0.8, bays=5)
        # Pulley sheave + thicker tensioned steel hoist cable dropping straight into MAT_ANCHOR!
        wb.dec(4, "MAT_GOLD", boom_end[0], boom_end[1] - 0.5, boom_end[2], 1.6, 0.8, 1.6, shape="Cylinder")
        wb.strut(4, "MAT_STEEL", boom_end, ap, thickness=0.52)
        wb.anchor_supports.append(ap_bot)
        # Subtle warm brass/amber beacon cap
        wb.dec(4, "MAT_GOLD", mast_top[0], mast_top[1] + 1.1, mast_top[2], 1.9, 0.75, 1.9)
        wb.dec(4, "MAT_ANCHOR", mast_top[0], mast_top[1] + 1.9, mast_top[2], 0.95, 0.95, 0.95, shape="Sphere")

    add_crane_gantry("t4_gate_anchor", (54, 60.0, 52), (54, 60.0, 72), (52, 82.0, 62))
    add_crane_gantry("t4_anchor_1",    (80, 64.0, 20), (92, 64.0, 28), (84, 83.0, 26))
    add_crane_gantry("t4_anchor_2",    (82, 68.5, -18), (94, 68.5, -10), (88, 86.0, -14))
    add_crane_gantry("t4_anchor_jib",  (76, 76.0, -40), (62, 76.0, -40), (70, 94.0, -38))
    add_crane_gantry("t4_anchor_south",(28, 69.0, 86), (36, 69.0, 96), (26, 88.0, 90))

    # Matching cohesive Double-A-Frame Shipyard Derrick on t4_north_gantry (replaces mismatched tower crane!)
    wb.dec(4, "MAT_OBSIDIAN", 86, 73.5, -62, 2.8, 2.0, 2.8)
    wb.dec(4, "MAT_OBSIDIAN", 98, 73.5, -50, 2.8, 2.0, 2.8)
    wb.dec(4, "MAT_STEEL", 92, 73.8, -56, 2.6, 2.2, 2.6, shape="Cylinder", rz=90.0)
    wb.dec(4, "MAT_GOLD",  92, 73.8, -56, 3.0, 0.4, 3.0, shape="Cylinder", rz=90.0)
    wb.strut(4, "MAT_STEEL", (86, 73.5, -62), (90, 90.0, -56), thickness=1.15, height=1.15, register_support=False)
    wb.strut(4, "MAT_STEEL", (98, 73.5, -50), (90, 90.0, -56), thickness=1.15, height=1.15, register_support=False)
    wb.strut(4, "MAT_STEEL", (88, 81.8, -59), (94, 81.8, -53), thickness=0.85, height=0.85, register_support=False)
    add_lattice_boom((90, 90.0, -56), (92, 87.5, -52), sep=0.85, bays=4)
    wb.dec(4, "MAT_GOLD", 90, 90.8, -56, 2.0, 0.85, 2.0)
    wb.dec(4, "MAT_ANCHOR", 90, 91.7, -56, 1.0, 1.0, 1.0, shape="Sphere")
    # Cargo crate suspended directly OVER t4_north_gantry deck (not hanging off over empty void!)
    wb.strut(4, "MAT_STEEL", (92, 87.0, -52), (92, 77.6, -52), thickness=0.45, register_support=False)
    wb.dec(4, "MAT_OBSIDIAN", 92, 77.2, -52, 1.2, 0.85, 1.2)
    wb.dec(4, "MAT_BRICK", 92, 75.4, -52, 3.6, 2.2, 2.8)
    wb.dec(4, "MAT_GOLD",  92, 75.4, -52, 3.8, 0.3, 3.0)

    # Handcrafted wooden/brass Sky-Skiff hulls resting in drydock cradles on T4 decks!
    def add_sky_skiff(cx: float, y_deck: float, cz: float, yaw: float = 0.0) -> None:
        # Timber cradle blocks
        for ox in (-3.2, 3.2):
            wb.dec(4, "MAT_OBSIDIAN", cx + ox, y_deck + 0.5, cz, 1.2, 1.0, 3.6, ry=yaw)
        # Flared wooden keel + brass hull strakes + bowsprit + mast + billowing sail + stern lantern!
        rad = math.radians(yaw)
        fx, fz = math.cos(rad), math.sin(rad)
        wb.dec(4, "MAT_BRICK", cx, y_deck + 1.4, cz, 9.6, 1.6, 2.8, ry=yaw)
        wb.dec(4, "MAT_BRICK", cx, y_deck + 2.4, cz, 11.4, 1.0, 3.6, ry=yaw)
        wb.dec(4, "MAT_GOLD",  cx, y_deck + 2.95, cz, 11.6, 0.25, 3.8, ry=yaw)
        # Tapered bowsprit & raised stern cabin + billowing 2-panel canvas sails (NO blank vertical tan cardboard!)
        wb.dec(4, "MAT_GOLD",  cx + fx * 6.8, y_deck + 2.8, cz + fz * 6.8, 3.8, 0.45, 0.45, ry=yaw, rz=12.0)
        wb.dec(4, "MAT_OBSIDIAN", cx - fx * 3.8, y_deck + 3.5, cz - fz * 3.8, 3.0, 1.6, 3.2, ry=yaw)
        wb.dec(4, "MAT_LANTERN",  cx - fx * 5.2, y_deck + 4.4, cz - fz * 5.2, 0.78, 0.78, 0.78, shape="Sphere")
        wb.dec(4, "MAT_CLIFF", cx, y_deck + 5.8, cz, 0.55, 6.8, 0.55, shape="Cylinder")
        wb.dec(4, "MAT_GOLD",  cx, y_deck + 7.6, cz, 0.35, 0.35, 5.2, ry=yaw)
        wb.dec(4, "MAT_GOLD",  cx, y_deck + 4.2, cz, 0.32, 0.32, 4.8, ry=yaw)
        wb.dec(4, "MAT_SANDSTONE", cx + fx * 0.65, y_deck + 6.7, cz + fz * 0.65, 0.25, 1.7, 4.6, ry=yaw, rz=-14.0)
        wb.dec(4, "MAT_SANDSTONE", cx + fx * 0.65, y_deck + 5.1, cz + fz * 0.65, 0.25, 1.7, 4.4, ry=yaw, rz=14.0)

    add_sky_skiff(64.0, 60.0, 67.0, yaw=0.0)
    add_sky_skiff(88.0, 64.0, 20.0, yaw=18.0)

    # Sagged multi-segment catenary suspension cables anchored with brass shackles (no straight spiderweb!)
    for nm in ("t3_balcony", "t3_east_bell", "t4_quay", "t4_barge_1", "t4_barge_2", "t4_launch", "t4_north_gantry"):
        d = wb.decks_by_name[nm]
        spine_y = min(98.0, d.y0 - 4.0)
        wb.add_catenary_cable(d.tier, "MAT_STEEL", (2.0, spine_y, 1.0), (d.cx, d.y0 - 1.2, d.cz), sag=4.2, segs=7, thickness=0.58)
    ng = wb.decks_by_name["t4_north_gantry"]
    tl = wb.decks_by_name["t4_launch"]
    wb.strut(4, "MAT_STEEL", (tl.cx + 4.0, tl.y0 - 1.0, tl.z0), (ng.cx - 4.0, ng.y0 - 1.0, ng.z1), thickness=1.05, height=1.2, register_support=False)
    wb.strut(4, "MAT_STEEL", (tl.cx - 4.0, tl.y0 - 1.0, tl.z0), (ng.cx + 4.0, ng.y0 - 1.0, ng.z1), thickness=1.05, height=1.2, register_support=False)

    # Stacked cargo crates + wooden barrel clusters on Shipyard decks!
    for cx, cy, cz, ry, mat in (
        (68, 62.0, 72, 0.0, "MAT_BRICK"),
        (68, 62.0, 52, 8.0, "MAT_CONCRETE"),
        (92, 66.0, 30, 0.0, "MAT_STEEL"),
        (96, 74.5, -61, -12.0, "MAT_METAL"),
        (36, 71.0, 96, 15.0, "MAT_BRICK"),
    ):
        wb.dec(4, mat, cx, cy, cz, 4.6, 3.4, 2.8, ry=ry)
        wb.dec(4, "MAT_GOLD", cx, cy + 1.8, cz, 4.7, 0.28, 2.9, ry=ry)
        wb.dec(4, "MAT_METAL", cx + 1.2, cy + 2.9, cz - 0.5, 2.4, 2.0, 2.0, ry=ry + 24.0)
        wb.dec(4, "MAT_BRICK", cx - 2.9, cy - 0.3, cz + 1.5, 1.8, 2.4, 1.8, shape="Cylinder")

    # --- 5. T5 FRACTURED SUN-ASTROLABE: Ultra-Smooth 96/108-Seg Double-Beveled Dual Rings & Armillary Sun Core! ---
    t5a = wb.decks_by_name["t5_arena"]
    acx, acy, acz = t5a.cx, t5a.y1 + 2.0, t5a.cz

    def add_smooth_halo(radius: float, segs: int, tilt_x_deg: float, tilt_z_deg: float,
                        mat: str, trim_mat: str, thick: float) -> list[tuple[float, float, float]]:
        rx = math.radians(tilt_x_deg)
        rz = math.radians(tilt_z_deg)
        ring_pts: list[tuple[float, float, float]] = []
        for i in range(segs):
            a = (i / segs) * 2.0 * math.pi
            x, y, z = math.cos(a) * radius, 0.0, math.sin(a) * radius
            y1 = y * math.cos(rx) - z * math.sin(rx)
            z1 = y * math.sin(rx) + z * math.cos(rx)
            x2 = x * math.cos(rz) - y1 * math.sin(rz)
            y2 = x * math.sin(rz) + y1 * math.cos(rz)
            ring_pts.append((acx + x2, acy + y2, acz + z1))
        for i in range(segs):
            p0, p1 = ring_pts[i], ring_pts[(i + 1) % segs]
            dx, dy, dz = p1[0]-p0[0], p1[1]-p0[1], p1[2]-p0[2]
            L = math.sqrt(dx*dx + dy*dy + dz*dz)
            pad = 0.85 / L
            ep0 = (p0[0]-dx*pad, p0[1]-dy*pad, p0[2]-dz*pad)
            ep1 = (p1[0]+dx*pad, p1[1]+dy*pad, p1[2]+dz*pad)
            wb.strut(5, mat, ep0, ep1, thickness=thick, height=thick * 1.28, register_support=False)
            wb.strut(5, trim_mat, (ep0[0], ep0[1] - thick * 0.72, ep0[2]),
                     (ep1[0], ep1[1] - thick * 0.72, ep1[2]), thickness=thick * 0.42, register_support=False)
            wb.strut(5, trim_mat, (ep0[0], ep0[1] + thick * 0.72, ep0[2]),
                     (ep1[0], ep1[1] + thick * 0.72, ep1[2]), thickness=thick * 0.36, register_support=False)
        return ring_pts

    inner_pts = add_smooth_halo(56.0, 96, 16.0, -10.0, "MAT_GOLD", "MAT_TRIM", 2.0)
    outer_pts = add_smooth_halo(68.0, 108, -16.0, 22.0, "MAT_OBSIDIAN", "MAT_GOLD", 2.6)

    for li in range(0, 96, 6):
        p = inner_pts[li]
        wb.dec(5, "MAT_GOLD", p[0], p[1] + 1.4, p[2], 1.2, 2.2, 1.2)
    for li in range(0, 108, 6):
        p = outer_pts[li]
        wb.dec(5, "MAT_GOLD", p[0], p[1] + 1.6, p[2], 1.5, 2.6, 1.5)

    for ti in (0, 24, 48, 72):
        p_in = inner_pts[ti]
        p_out = min(outer_pts, key=lambda q: (q[0]-p_in[0])**2 + (q[1]-p_in[1])**2 + (q[2]-p_in[2])**2)
        wb.strut(5, "MAT_GOLD", p_in, p_out, thickness=1.45, height=1.45, register_support=False)
        wb.dec(5, "MAT_GOLD", p_out[0], p_out[1], p_out[2], 5.6, 5.6, 1.9, shape="Cylinder")
        wb.dec(5, "MAT_OBSIDIAN", p_out[0], p_out[1], p_out[2], 3.4, 3.4, 2.3, shape="Cylinder")
        # Two-segment forged-brass outrigger arm running UNDER t5_arena keel before sweeping UP to inner ring!
        dx_a, dz_a = p_in[0] - t5a.cx, p_in[2] - t5a.cz
        dl = math.hypot(dx_a, dz_a) or 1.0
        elbow = (t5a.cx + (dx_a / dl) * 23.0, t5a.y0 - 3.6, t5a.cz + (dz_a / dl) * 23.0)
        wb.strut(5, "MAT_GOLD", (t5a.cx, t5a.y0 - 3.6, t5a.cz), elbow, thickness=1.15, height=1.25, register_support=False)
        wb.strut(5, "MAT_GOLD", elbow, p_in, thickness=1.15, height=1.25, register_support=False)

    # Radial forged-brass trusses linking EVERY T5 crown island straight to t5_arena & the inner gold ring!
    for nm in ("t5_entry", "t5_blade_n", "t5_blade_nw", "t5_blade_w", "t5_wing_e", "t5_wing_se", "t5_south_altar"):
        d = wb.decks_by_name[nm]
        # Connect to t5_arena underside
        wb.strut(5, "MAT_GOLD", (t5a.cx, t5a.y0 - 2.0, t5a.cz), (d.cx, d.y0 - 2.0, d.cz), thickness=0.9, height=1.0, register_support=False)
        # Connect outer edge to nearest inner ring point
        p_in = min(inner_pts, key=lambda q: (q[0]-d.cx)**2 + (q[1]-d.y0)**2 + (q[2]-d.cz)**2)
        wb.strut(5, "MAT_OBSIDIAN", (d.cx, d.y0 - 2.0, d.cz), p_in, thickness=0.85, height=0.95, register_support=False)

    # Support all 3 T5 MAT_ANCHOR blocks visibly with glowing gold-cyan cables anchored to decks & halos!
    def tether_anchor_to(anchor_name: str, targets: list[tuple[float, float, float]]) -> None:
        anc = wb.decks_by_name[anchor_name]
        ap = (anc.cx, anc.y1, anc.cz)
        ab = (anc.cx, anc.y0, anc.cz)
        for tgt in targets:
            wb.strut(5, "MAT_TRIM", tgt, ap, thickness=0.6)
        wb.dec(5, "MAT_GOLD", anc.cx, anc.y1 + 0.8, anc.cz, anc.sx + 1.0, 0.9, anc.sz + 1.0)
        wb.dec(5, "MAT_GOLD", anc.cx, anc.y0 - 0.8, anc.cz, anc.sx + 1.0, 0.9, anc.sz + 1.0)
        wb.anchor_supports.append(ab)

    # Nearest points on halos/decks for clean tensioned suspension!
    def nearest_pt(pts: list[tuple[float, float, float]], p: tuple[float, float, float]) -> tuple[float, float, float]:
        return min(pts, key=lambda q: (q[0]-p[0])**2 + (q[1]-p[1])**2 + (q[2]-p[2])**2)

    a_gate = wb.decks_by_name["t5_gate_anchor"]
    # Anchor gate cable strictly onto the outer halo ring (no stray diagonal into empty sky!)
    tether_anchor_to("t5_gate_anchor", [
        nearest_pt(inner_pts, (a_gate.cx, a_gate.cy, a_gate.cz)),
        (24.0, 95.0, -34.0),  # backstay straight into t5_entry!
        nearest_pt(outer_pts, (a_gate.cx, a_gate.cy, a_gate.cz)),
    ])
    a_crn = wb.decks_by_name["t5_crown_anchor"]
    tether_anchor_to("t5_crown_anchor", [
        nearest_pt(inner_pts, (a_crn.cx, a_crn.cy, a_crn.cz)),
        (a_crn.cx, 95.0, -30.0),
    ])
    a_wng = wb.decks_by_name["t5_wing_anchor"]
    tether_anchor_to("t5_wing_anchor", [
        nearest_pt(inner_pts, (a_wng.cx, a_wng.cy, a_wng.cz)),
        (44.0, 101.5, 4.0),
        (28.0, 105.0, 34.0),
    ])

    # Sculpted Celestial Observatory Finial Spire & radiant Armillary Sun-Core behind NW corner of t5_arena!
    sx, sz = -18.0, -24.0
    wb.dec(5, "MAT_OBSIDIAN", sx, 102.5, sz, 6.8, 4.0, 6.8)
    wb.dec(5, "MAT_GOLD", sx, 105.0, sz, 5.4, 1.4, 5.4)
    wb.dec(5, "MAT_OBSIDIAN", sx, 110.5, sz, 3.2, 10.0, 3.2, shape="Cylinder")
    wb.dec(5, "MAT_GOLD", sx, 117.5, sz, 1.6, 10.0, 1.6, shape="Cylinder")
    wb.dec(5, "MAT_GOLD", sx, 123.5, sz, 5.0, 0.75, 5.0)
    wb.dec(5, "MAT_TRIM", sx, 126.5, sz, 3.6, 3.6, 3.6, shape="Sphere")
    wb.dec(5, "MAT_GOLD", sx, 126.5, sz, 6.4, 0.45, 0.45, rz=45.0)
    wb.dec(5, "MAT_GOLD", sx, 126.5, sz, 6.4, 0.45, 0.45, rz=-45.0)

    # Grand Grounded Armillary Sun-Core with glowing solar heart inside brass meridian ribs!
    arm_x, arm_y, arm_z = acx, acy + 27.0, acz
    wb.dec(5, "MAT_LANTERN", arm_x, arm_y, arm_z, 5.8, 5.8, 5.8, shape="Sphere")
    wb.dec(5, "MAT_GOLD", arm_x, arm_y, arm_z, 12.2, 0.9, 12.2, shape="Cylinder", rx=32.0, rz=18.0)
    wb.dec(5, "MAT_GOLD", arm_x, arm_y, arm_z, 10.4, 0.75, 10.4, shape="Cylinder", rx=-28.0, rz=-24.0)
    # 4 sweeping arched brass suspension ribs linking Armillary Sun-Core directly to the inner Astrolabe Ring!
    for ti in (0, 24, 48, 72):
        p_ring = inner_pts[ti]
        mid = ((arm_x + p_ring[0]) * 0.5, (arm_y + p_ring[1]) * 0.5 + 8.0, (arm_z + p_ring[2]) * 0.5)
        wb.strut(5, "MAT_GOLD", (arm_x, arm_y, arm_z), mid, thickness=0.72, height=0.82, register_support=False)
        wb.strut(5, "MAT_GOLD", mid, p_ring, thickness=0.72, height=0.82, register_support=False)

    return wb


def world_aabb(b: Box) -> tuple[float, float, float, float, float, float]:
    """Compute true rotated world-space AABB matching Roblox CFrame.Angles(rx, ry, rz) (X then Y then Z)."""
    if b.rx == 0 and b.ry == 0 and b.rz == 0:
        return (b.x0, b.y0, b.z0, b.x1, b.y1, b.z1)
    rx, ry, rz = math.radians(b.rx), math.radians(b.ry), math.radians(b.rz)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    # R = Rx @ Ry @ Rz
    m = (
        (cy * cz, -cy * sz, sy),
        (cx * sz + sx * sy * cz, cx * cz - sx * sy * sz, -sx * cy),
        (sx * sz - cx * sy * cz, sx * cz + cx * sy * sz, cx * cy),
    )
    hx, hy, hz = b.sx * 0.5, b.sy * 0.5, b.sz * 0.5
    ex = abs(m[0][0]) * hx + abs(m[0][1]) * hy + abs(m[0][2]) * hz
    ey = abs(m[1][0]) * hx + abs(m[1][1]) * hy + abs(m[1][2]) * hz
    ez = abs(m[2][0]) * hx + abs(m[2][1]) * hy + abs(m[2][2]) * hz
    return (b.cx - ex, b.cy - ey, b.cz - ez, b.cx + ex, b.cy + ey, b.cz + ez)


def verify_world(wb: WorldBuilder) -> None:
    print(f"[verify] col={len(wb.col_boxes)} dec={len(wb.dec_boxes)} moving={len(wb.moving_boxes)} "
          f"sockets={len(wb.sockets)} boost={len(wb.boost_pads)} zip={len(wb.zip_rings)}")

    # 1. Collision box budget
    assert 60 <= len(wb.col_boxes) <= 110, f"NUM_MAP_BOXES={len(wb.col_boxes)} out of [60, 110]!"

    # 2. Exact 4 cardinal T1 Hub Docks at +-42.0m (+-149.94 studs), top=6.0m
    dock_checks = [
        ("dock_e", lambda b: abs(b.x1 - DOCK_OUTER_M) < 1e-4 and abs(b.y1 - DOCK_TOP_M) < 1e-4 and b.z0 < -3 < 3 < b.z1),
        ("dock_w", lambda b: abs(b.x0 + DOCK_OUTER_M) < 1e-4 and abs(b.y1 - DOCK_TOP_M) < 1e-4 and b.z0 < -3 < 3 < b.z1),
        ("dock_s", lambda b: abs(b.z1 - DOCK_OUTER_M) < 1e-4 and abs(b.y1 - DOCK_TOP_M) < 1e-4 and b.x0 < -3 < 3 < b.x1),
        ("dock_n", lambda b: abs(b.z0 + DOCK_OUTER_M) < 1e-4 and abs(b.y1 - DOCK_TOP_M) < 1e-4 and b.x0 < -3 < 3 < b.x1),
    ]
    for dname, fn in dock_checks:
        assert fn(wb.decks_by_name[dname]), f"Dock {dname} failed geometry check!"

    # 3. Zero obstacles blocking the 4 cardinal Hub approach corridors OR sitting low over the 4 Hub Base footprints!
    hub_r = BASE_RING_RADIUS_STUDS / S  # ~71.7m
    hub_min, hub_max = hub_r - 13.5, hub_r + 14.5
    all_parts = wb.col_boxes + wb.dec_boxes + wb.moving_boxes
    for b in all_parts:
        if b.name in ("dock_e", "dock_w", "dock_s", "dock_n") or b.mat == "MAT_WATER":
            continue
        bx0, by0, bz0, bx1, by1, bz1 = world_aabb(b)
        # Bridge corridor clearance (42..58.8m, |perp|<5.5m, 6.05 < y < 17.5m)
        if by1 > 6.05 and by0 < 17.5:
            if bz0 < 5.5 and bz1 > -5.5:
                if (bx1 > 28.0 and bx0 < hub_min) or (bx0 < -28.0 and bx1 > -hub_min):
                    raise AssertionError(f"Obstacle {b.name or b.mat} blocks +-X Hub corridor: {b}")
            if bx0 < 5.5 and bx1 > -5.5:
                if (bz1 > 28.0 and bz0 < hub_min) or (bz0 < -28.0 and bz1 > -hub_min):
                    raise AssertionError(f"Obstacle {b.name or b.mat} blocks +-Z Hub corridor: {b}")
        # Hub Base footprint clearance (y <= 27.0m = 96 studs clear sky above all 4 player bases!)
        if by1 > 0.5 and by0 < 27.0:
            if bz0 < 15.0 and bz1 > -15.0:
                if (bx1 > hub_min and bx0 < hub_max) or (bx0 < -hub_min and bx1 > -hub_max):
                    raise AssertionError(f"Obstacle {b.name or b.mat} intrudes on +-X Hub Base footprint: {b}")
            if bx0 < 15.0 and bx1 > -15.0:
                if (bz1 > hub_min and bz0 < hub_max) or (bz0 < -hub_min and bz1 > -hub_max):
                    raise AssertionError(f"Obstacle {b.name or b.mat} intrudes on +-Z Hub Base footprint: {b}")

    # 4. Zero pillars or decorations impaling beacons/guardians & shard orbits strictly inside decks!
    for bc in wb.beacons:
        d = wb.decks_by_name[bc["deck"]]
        bx, by, bz = bc["x"] / S, bc["y"] / S, bc["z"] / S
        assert d.x0 + 6 <= bx <= d.x1 - 6 and d.z0 + 6 <= bz <= d.z1 - 6, f"Beacon {bc['id']} too close to edge!"
        for b in wb.col_boxes + wb.dec_boxes:
            if b.name == bc["deck"]:
                continue
            bx0, by0, bz0, bx1, by1, bz1 = world_aabb(b)
            if by1 > d.y1 + 0.3 and by0 < d.y1 + 14.0:
                dx = max(bx0 - bx, 0.0, bx - bx1)
                dz = max(bz0 - bz, 0.0, bz - bz1)
                if math.hypot(dx, dz) < 11.5:
                    raise AssertionError(f"Box {b.name or b.mat} impales beacon {bc['id']} clear zone! ({b.cx:.1f},{b.cy:.1f},{b.cz:.1f})")

    for gd in wb.guardians:
        d = wb.decks_by_name[gd["deck"]]
        gx, gy, gz = gd["x"] / S, gd["y"] / S, gd["z"] / S
        r = gd["radius"] / S
        assert d.x0 + r + 1.5 <= gx <= d.x1 - r - 1.5 and d.z0 + r + 1.5 <= gz <= d.z1 - r - 1.5, \
            f"Guardian {gd['id']} orbit radius {r:.1f}m escapes deck {gd['deck']}!"
        for b in wb.col_boxes + wb.dec_boxes:
            if b.name == gd["deck"]:
                continue
            bx0, by0, bz0, bx1, by1, bz1 = world_aabb(b)
            if by1 > d.y1 + 0.3 and by0 < gy + 4.0:
                dx = max(bx0 - gx, 0.0, gx - bx1)
                dz = max(bz0 - gz, 0.0, gz - bz1)
                if math.hypot(dx, dz) < r + 0.5:
                    raise AssertionError(f"Box {b.name or b.mat} intersects guardian {gd['id']} orbit!")

    # 5. Every static MAT_ANCHOR physically supported or tethered!
    for b in wb.col_boxes:
        if b.mat == "MAT_ANCHOR":
            supported = any(
                b.x0 - 2.0 <= px <= b.x1 + 2.0 and b.y0 - 2.0 <= py <= b.y1 + 2.0 and b.z0 - 2.0 <= pz <= b.z1 + 2.0
                for (px, py, pz) in wb.anchor_supports
            )
            assert supported, f"MAT_ANCHOR {b.name} has NO visible support/cable endpoint!"

    # 6. Every socket sits cleanly on top of its walkable deck
    for sk in wb.sockets:
        d = wb.decks_by_name[sk["deck"]]
        assert abs(sk["y"] - (d.y1 + 0.14)) < 1e-4
        assert d.x0 < sk["x"] < d.x1 and d.z0 < sk["z"] < d.z1

    # 7. Every boostPad & zipRing ballistic target sits on a real deck
    for bp in wb.boost_pads:
        d = wb.decks_by_name[bp["dst_deck"]]
        tx, ty, tz = bp["tx"] / S, bp["ty"] / S, bp["tz"] / S
        assert d.x0 <= tx <= d.x1 and d.z0 <= tz <= d.z1 and abs(ty - (d.y1 + 1.15)) < 0.05
    for zr in wb.zip_rings:
        d = wb.decks_by_name[zr["dst_deck"]]
        tx, ty, tz = zr["tx"] / S, zr["ty"] / S, zr["tz"] / S
        assert d.x0 <= tx <= d.x1 and d.z0 <= tz <= d.z1 and abs(ty - (d.y1 + 1.25)) < 0.05

    # 8. Every TIER_GATE start & goal sits cleanly on top of a real collision box!
    def box_under(x: float, y: float, z: float) -> Optional[Box]:
        for b in wb.col_boxes:
            if b.x0 <= x <= b.x1 and b.z0 <= z <= b.z1 and abs(b.y1 - y) < 0.15:
                return b
        return None

    for g in wb.tier_gates:
        sb = box_under(*g["start"])
        gb = box_under(*g["goal"])
        assert sb is not None, f"T{g['tier']} gate start {g['start']} not on any collision box!"
        assert gb is not None, f"T{g['tier']} gate goal {g['goal']} not on any collision box!"

    # 9. Zero crazy/swapped-axis decorative parts far from the megastructure
    for b in wb.dec_boxes:
        assert abs(b.cx) < 160 and abs(b.cz) < 160 and -20 < b.cy < 175, f"Out-of-bounds prop {b}"

    # 10. Physics gating math verification!
    t1d, t2i = wb.decks_by_name["t1_gate_deck"], wb.decks_by_name["t2_intake"]
    t2_gap_x = t2i.x0 - t1d.x1
    t2_dy = t2i.y1 - t1d.y1
    assert t2_gap_x >= 13.5 and t2_gap_x <= 16.5, f"T2 Dash gap {t2_gap_x:.2f}m out of sweet spot"
    print(f"[gate] T2 Dash gap: {t2_gap_x:.2f}m horiz, +{t2_dy:.2f}m vert (Runner max flat=11.7m, Dasher max=21.3m)")

    t2r, t3b = wb.decks_by_name["t2_reservoir"], wb.decks_by_name["t3_balcony"]
    t3_gap_z = t3b.z0 - t2r.z1
    t3_dy = t3b.y1 - t2r.y1
    assert 13.0 <= t3_dy <= 15.5 and 6.0 <= t3_gap_z <= 11.0, f"T3 Leap gap {t3_gap_z:.2f}m / +{t3_dy:.2f}m bad"
    print(f"[gate] T3 Leap gap: {t3_gap_z:.2f}m horiz, +{t3_dy:.2f}m vert (Dasher max Y=12.5m, Leaper max=18.6m)")

    t3l, t4q, t4a = wb.decks_by_name["t3_launch"], wb.decks_by_name["t4_quay"], wb.decks_by_name["t4_gate_anchor"]
    t4_gap_x = t4q.x0 - t3l.x1
    t4_dy = t4q.y1 - t3l.y1
    t4_anc_d = math.hypot(t4a.x0 - t3l.x1, t4a.y0 - (t3l.y1 + 1.0))
    assert t4_gap_x >= 28.0 and t4_anc_d <= 20.0, f"T4 Grapple gap={t4_gap_x:.2f} anc={t4_anc_d:.2f}"
    print(f"[gate] T4 Grapple gap: {t4_gap_x:.2f}m horiz, +{t4_dy:.2f}m vert, anchor={t4_anc_d:.2f}m (Leaper horiz<26m, Grappler dist=22-24m)")

    t4l, t5e, t5a = wb.decks_by_name["t4_launch"], wb.decks_by_name["t5_entry"], wb.decks_by_name["t5_gate_anchor"]
    t5_gap_x = t4l.x0 - t5e.x1
    t5_dy = t5e.y1 - t4l.y1
    t5_anc_d = math.hypot(t4l.x0 - t5a.x1, t5a.y0 - (t4l.y1 + 1.0))
    assert t5_gap_x >= 26.0 and t5_dy >= 18.0 and 24.5 <= t5_anc_d <= 30.0, \
        f"T5 Apex gap={t5_gap_x:.2f}, dy={t5_dy:.2f}, anc_d={t5_anc_d:.2f}"
    print(f"[gate] T5 Apex gap: {t5_gap_x:.2f}m horiz, +{t5_dy:.2f}m vert, anchor={t5_anc_d:.2f}m (Grappler dist=22-24m, Apex dist=32m)")

    print("[verify] ALL ASSERTIONS PASSED!")


def fmt_f(v: float) -> str:
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    if "." not in s:
        s += ".0"
    return s


def emit_cpp(wb: WorldBuilder) -> None:
    lines = [
        "#pragma once",
        "// Auto-generated by fresh_level_designer.py — 1:1 identical geometry to ParkourMapData.luau!",
        "// World: The Sunken Clockwork Viaduct & Fractured Sun-Astrolabe",
        "#include <cstdint>",
        "",
        "namespace pmap {",
        "",
        f"constexpr float KILL_FLOOR_Y = {fmt_f(KILL_FLOOR_M)}f;",
        "",
        "enum MatKind : int {",
        "  MAT_SANDSTONE = 0, MAT_BRICK = 1, MAT_CONCRETE = 2, MAT_METAL = 3,",
        "  MAT_SLATE = 4, MAT_ANCHOR = 5, MAT_GOLD = 6, MAT_TRIM = 7,",
        "};",
        "",
        "struct PBox {",
        "  float x0, y0, z0, x1, y1, z1;",
        "  int tier;",
        "  int mat;",
        "};",
        "",
        f"constexpr int NUM_MAP_BOXES = {len(wb.col_boxes)};",
        "",
        "constexpr PBox MAP_BOXES[NUM_MAP_BOXES] = {",
    ]
    for b in wb.col_boxes:
        cmt = f" // {b.name}" if b.name else ""
        lines.append(
            f"  {{{fmt_f(b.x0)}f, {fmt_f(b.y0)}f, {fmt_f(b.z0)}f, "
            f"{fmt_f(b.x1)}f, {fmt_f(b.y1)}f, {fmt_f(b.z1)}f, {b.tier}, {CPP_MATS[b.mat]}}}, {cmt}".rstrip()
        )
    lines += [
        "};",
        "",
        "struct GateTest {",
        "  int tier;",
        "  float start[3];",
        "  float goal[3];",
        "  int max_ticks;",
        "};",
        "",
        "constexpr GateTest TIER_GATES[5] = {",
    ]
    for g in wb.tier_gates:
        sx, sy, sz = g["start"]
        gx, gy, gz = g["goal"]
        lines.append(
            f"  {{{g['tier']}, {{{fmt_f(sx)}f, {fmt_f(sy)}f, {fmt_f(sz)}f}}, "
            f"{{{fmt_f(gx)}f, {fmt_f(gy)}f, {fmt_f(gz)}f}}, {g['max_ticks']}}},"
        )
    lines += ["};", "", "} // namespace pmap", ""]
    CPP_OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"[emit] Wrote {CPP_OUT} ({len(lines)} lines, {len(wb.col_boxes)} boxes)")


def emit_luau(wb: WorldBuilder) -> None:
    def r(v: float) -> str:
        return f"{v:.2f}"

    lines = [
        "--!strict",
        "-- Auto-generated by fresh_level_designer.py — 1:1 collision parity with parkour_map.hpp!",
        "-- World: The Sunken Clockwork Viaduct & Fractured Sun-Astrolabe",
        "",
        "local ParkourMapData = {}",
        f"ParkourMapData.killFloorY = {fmt_f(KILL_FLOOR_STUDS)}",
        "",
        "ParkourMapData.boxes = {",
    ]
    for b in wb.col_boxes + wb.moving_boxes + wb.dec_boxes:
        parts = [
            f"tier={b.tier}",
            f'mat="{b.mat}"',
            f'shape="{b.shape}"',
            f'biome="{b.biome}"',
        ]
        if b.name:
            parts.append(f'name="{b.name}"')
        parts += [
            f"cx={r(b.cx * S)}", f"cy={r(b.cy * S)}", f"cz={r(b.cz * S)}",
            f"sx={r(b.sx * S)}", f"sy={r(b.sy * S)}", f"sz={r(b.sz * S)}",
            f"rx={r(b.rx)}", f"ry={r(b.ry)}", f"rz={r(b.rz)}",
        ]
        if b.moving is not None:
            m = b.moving
            parts.append(
                f'moving={{axis="{m["axis"]}",amp={r(m["amp"] * S)},speed={r(m["speed"])},phase={r(m["phase"])}}}'
            )
        else:
            parts.append("moving=nil")
        parts.append(f"decorative={'true' if b.decorative else 'false'}")
        lines.append("\t{" + ", ".join(parts) + "},")
    lines += ["}", "", "ParkourMapData.sockets = {"]
    for sk in wb.sockets:
        lines.append(f"\t{{tier={sk['tier']}, x={r(sk['x'] * S)}, y={r(sk['y'] * S)}, z={r(sk['z'] * S)}}},")
    lines += ["}", "", "ParkourMapData.boostPads = {"]
    for bp in wb.boost_pads:
        lines.append(
            f"\t{{x={r(bp['x'])}, y={r(bp['y'])}, z={r(bp['z'])}, "
            f"dx={bp['dx']:.5f}, dy={bp['dy']:.5f}, dz={bp['dz']:.5f}, "
            f"power={r(bp['power'])}, tx={r(bp['tx'])}, ty={r(bp['ty'])}, tz={r(bp['tz'])}, "
            f'T={bp["T"]:.3f}, kind="{bp["kind"]}"}},'
        )
    lines += ["}", "", "ParkourMapData.relays = {}", "", "ParkourMapData.zipRings = {"]
    for zr in wb.zip_rings:
        lines.append(
            f"\t{{x={r(zr['x'])}, y={r(zr['y'])}, z={r(zr['z'])}, "
            f"dx={zr['dx']:.5f}, dy={zr['dy']:.5f}, dz={zr['dz']:.5f}, "
            f"power={r(zr['power'])}, tier={zr['tier']}, "
            f"tx={r(zr['tx'])}, ty={r(zr['ty'])}, tz={r(zr['tz'])}, T={zr['T']:.3f}}},"
        )
    lines += ["}", "", "ParkourMapData.beacons = {"]
    for bc in wb.beacons:
        lines.append(
            f'\t{{id="{bc["id"]}", name="{bc["name"]}", tier={bc["tier"]}, '
            f"x={r(bc['x'])}, y={r(bc['y'])}, z={r(bc['z'])}, "
            f"cashPerTick={bc['cashPerTick']}, gemChance={bc['gemChance']:.2f}}},"
        )
    lines += ["}", "", "ParkourMapData.guardians = {"]
    for gd in wb.guardians:
        lines.append(
            f'\t{{id="{gd["id"]}", name="{gd["name"]}", tier={gd["tier"]}, '
            f"x={r(gd['x'])}, y={r(gd['y'])}, z={r(gd['z'])}, "
            f"radius={r(gd['radius'])}, shards={gd['shards']}, cooldown={gd['cooldown']}}},"
        )
    lines += ["}", "", "return ParkourMapData", ""]
    LUAU_OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"[emit] Wrote {LUAU_OUT} ({len(lines)} lines)")


def main() -> None:
    wb = build_world()
    verify_world(wb)
    emit_cpp(wb)
    emit_luau(wb)
    print(f"[meta] Recommended BASE_RING_RADIUS = {BASE_RING_RADIUS_STUDS} studs; "
          f"T1 dock outer face = +-{DOCK_OUTER_M * S:.2f} studs (top = {DOCK_TOP_M * S:.2f} studs)")


if __name__ == "__main__":
    main()
