#!/usr/bin/env python3
"""Generate reverse-cone tower concept diagrams (1920x1080 lossless PNG)."""

from __future__ import annotations

import math
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, Rectangle, Wedge

OUT_DIR = pathlib.Path(__file__).resolve().parent
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Palette
BG = "#0B1220"
PANEL_BG = "#111A2B"
PANEL_BORDER = "#24344D"
GRID_COL = "#1A273D"
TEXT_MAIN = "#F1F5F9"
TEXT_MUTED = "#94A3B8"
CYAN = "#38BDF8"
GOLD = "#E8B931"
WATER = "#0EA5E9"
BEDROCK = "#64748B"

TIERS = [
    {"id": "T1", "y": 24.0,  "thick": 14.0, "r": 96.0,  "grid": "6×6", "name": "Sunlit Clockwork Basin",
     "primary": "#D8C39E", "accent": "#C98A2E", "trim": "#4E9EB3", "boost": 16.0, "parts": 200,
     "desc": "Colonnade · gears · basin"},
    {"id": "T2", "y": 84.0,  "thick": 14.0, "r": 130.0, "grid": "7×7", "name": "Industrial Skyforge / Azure Aqueducts",
     "primary": "#4A5A6A", "accent": "#1F8AC0", "trim": "#B86B43", "boost": 28.0, "parts": 280,
     "desc": "Steel arches · aqueduct · pipe"},
    {"id": "T3", "y": 152.0, "thick": 16.0, "r": 175.0, "grid": "8×8", "name": "Crimson Jade Pagoda Belfry",
     "primary": "#A83232", "accent": "#2D8A68", "trim": "#6E5A3D", "boost": 70.0, "parts": 360,
     "desc": "Upturned eaves · jade · bells"},
    {"id": "T4", "y": 256.0, "thick": 18.0, "r": 236.0, "grid": "9×9", "name": "Aether Shipyard",
     "primary": "#B86B22", "accent": "#2CE6D2", "trim": "#5C4332", "boost": 85.0, "parts": 460,
     "desc": "Airship ribs · grapple pylons"},
    {"id": "T5", "y": 404.0, "thick": 20.0, "r": 319.0, "grid": "9×9", "name": "Sun-Astrolabe Crown",
     "primary": "#F0ECE1", "accent": "#E8B931", "trim": "#3B5B92", "boost": 145.0, "parts": 550,
     "desc": "Alabaster · armillary · spire"},
]

ROUTE_CONTRACT = dict(S_RADIUS_INSET=14, ROOT_TARGET_Y_OFFSET=7,
    ORIGIN_RADIAL_HALF=6, ORIGIN_TANGENTIAL_HALF=6, ORIGIN_Y_MIN=156, ORIGIN_Y_MAX=160, DEPARTURE_R=530,
    ACTOR_HORIZONTAL_HALF=5, ACTOR_VERTICAL_HALF=7, FLIGHT_CLEARANCE_MIN=8,
    APRON_HEADROOM_MIN=24, EXCLUSION_RADIUS_MIN=54, EXCLUSION_HALF_ANGLE=22,
    SUPPORT_CENTER_MIN=30, SUPPORT_CENTER_MAX=60, SUPPORT_HORIZONTAL_HALF=4)
LAUNCH_ORIGINS = ((616,0),(588,-62),(578,-28),(578,28),(588,62))
LAUNCH_Y = (ROUTE_CONTRACT["ORIGIN_Y_MIN"]+ROUTE_CONTRACT["ORIGIN_Y_MAX"])/2

BASE_RING_RADIUS = 640.0
BASE_HALF_W = 100.0
BASE_HALF_H = 78.0
HUB_Y = 148.0
CROWN_Y = 740.0
WATER_Y = 2.0
PIER_HALF_W = 4.0
ASTROLABE_CENTER_Y = 586.0
ASTROLABE_OUTER_R = 148.0
ASTROLABE_INNER_R = 112.0
CORE_R_BASE = 36.0
CORE_R_TOP = 28.0
SPIRE_MAST_R = 9.0
CABLE_ANCHORS = [(2, 136.0), (3, 238.0), (4, 384.0), (5, 515.0)]

# Shared figure & axes layout metadata (imported by verify_reverse_cone_tower.py)
FIG_W_PX = 1920
FIG_H_PX = 1080
FIG_DPI = 100
SIDE_AX_BOX = (0.055, 0.085, 0.695, 0.775)
SIDE_XLIM = (-600.0, 815.0)
SIDE_YLIM = (-38.0, 805.0)
TOP_AX_BOX = (0.045, 0.082, 0.565, 0.785)
TOP_XLIM = (-890.0, 890.0)
TOP_YLIM = (-890.0, 890.0)


def core_r(y: float) -> float:
    return CORE_R_BASE - ((CORE_R_BASE - CORE_R_TOP) * min(max(y, 0.0), 404.0) / 404.0)


def setup_fonts():
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.unicode_minus": False,
    })


def draw_side_profile() -> pathlib.Path:
    fig = plt.figure(figsize=(FIG_W_PX / FIG_DPI, FIG_H_PX / FIG_DPI), dpi=FIG_DPI, facecolor=BG)

    # Header
    fig.text(0.036, 0.935, "REVERSE-CONE CENTRAL TOWER — SIDE PROFILE & LAUNCHER ARC CLEARANCE",
             fontsize=20, fontweight="bold", color=TEXT_MAIN)
    fig.text(0.036, 0.903, "Inverted Taper (1.35×/tier)  |  T1–T5 Elevations: Y = 24, 84, 152, 256, 404  |  "
             "Off-lane bracing projection  |  Level departure to R530, then S root: R−14, Y+7",
             fontsize=10.6, color=TEXT_MUTED)

    # Main axis
    ax = fig.add_axes(list(SIDE_AX_BOX), facecolor="#0D1626")
    ax.set_xlim(*SIDE_XLIM)
    ax.set_ylim(*SIDE_YLIM)
    ax.set_xticks([-600, -400, -200, 0, 200, 400, 600, 800])
    ax.grid(True, color=GRID_COL, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_color(PANEL_BORDER)
        spine.set_linewidth(1.2)
    ax.tick_params(colors=TEXT_MUTED, labelsize=9.5)
    ax.set_xlabel("Radial Distance from Tower Center  (studs)", color=TEXT_MUTED, fontsize=11, labelpad=8)
    ax.set_ylabel("Elevation Y  (studs)", color=TEXT_MUTED, fontsize=11, labelpad=8)

    # Subtle harbor water band (Y=0..2) and crisp Y=0 bedrock line
    ax.axhspan(-38, 0, color="#0A101B", zorder=0.5)
    ax.axhspan(0, WATER_Y, color="#0C3B5E", alpha=0.55, zorder=1)
    ax.axhline(0, color=BEDROCK, linewidth=1.6, linestyle="-", zorder=2.2)
    ax.axhline(WATER_Y, color=WATER, linewidth=1.8, linestyle="-", zorder=2.5)
    ax.text(-585, -19, "HARBOR / WATER LINE (Y = 2 studs)  ·  Piers flush on Y = 0 bedrock",
            color="#7DD3FC", fontsize=9.0, fontweight="bold", va="center",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#0D1626", edgecolor="none", alpha=0.85), zorder=10)

    # Central masonry piers (8×8 cross-section per §4.1) terminating CLEANLY FLUSH at Y = 0
    pier_xs = [-82, -52, 52, 82]
    for px in pier_xs:
        ax.add_patch(Rectangle((px - PIER_HALF_W, 0), 2 * PIER_HALF_W, 10, facecolor="#9E8B6E", edgecolor="#5C4F3A",
                               linewidth=0.9, zorder=3))
        # Subtle stone cap foot flush at Y=0
        ax.plot([px - 5.5, px + 5.5], [0, 0], color="#CBD5E1", linewidth=1.8, zorder=4)

    # Central truss core (R=36 at Y=0 -> R=28 at Y=404) via module-level core_r(y)

    # Core outline and lattice bays
    ys_core = np.linspace(0, 404, 15)
    for k in range(len(ys_core) - 1):
        y0, y1 = ys_core[k], ys_core[k + 1]
        r0, r1 = core_r(y0), core_r(y1)
        ax.plot([-r0, r1], [y0, y1], color="#64748B", linewidth=0.9, alpha=0.75, zorder=2.5)
        ax.plot([r0, -r1], [y0, y1], color="#64748B", linewidth=0.9, alpha=0.75, zorder=2.5)
        ax.plot([-r1, r1], [y1, y1], color="#7E8FA6", linewidth=0.85, alpha=0.8, zorder=2.5)
    ax.plot([-core_r(0), -core_r(404)], [0, 404], color="#94A3B8", linewidth=1.6, zorder=3)
    ax.plot([core_r(0), core_r(404)], [0, 404], color="#94A3B8", linewidth=1.6, zorder=3)

    # Stepped corbels underneath T2-T5
    for i in range(1, len(TIERS)):
        t = TIERS[i]
        prev = TIERS[i - 1]
        y_bot = t["y"] - t["thick"]
        steps = 4
        dy_step = (y_bot - prev["y"]) * 0.62 / steps
        for s in range(steps):
            frac = 1.0 - (s / steps)
            w = core_r(y_bot - s * dy_step) + (t["r"] * 0.80 - core_r(y_bot)) * frac
            rect = Rectangle((-w, y_bot - (s + 1) * dy_step), 2 * w, dy_step,
                             facecolor="#334155", edgecolor="#64748B", linewidth=0.65, alpha=0.78, zorder=2)
            ax.add_patch(rect)

    # Cantilevered struts (connecting outer rim soffit 0.88*R_i back to lower tier inner collar 0.65*R_{i-1})
    for i in range(1, len(TIERS)):
        t = TIERS[i]
        prev = TIERS[i - 1]
        x_top = 0.88 * t["r"]
        y_top = t["y"] - t["thick"]
        x_bot = 0.65 * prev["r"]
        y_bot = prev["y"]
        for side in (-1, 1):
            ax.plot([side * x_bot, side * x_top], [y_bot, y_top],
                    color="#E2E8F0", linewidth=2.2, alpha=0.90, zorder=3.8, solid_capstyle="round")
            ax.plot([side * x_bot, side * x_top], [y_bot, y_top],
                    color="#475569", linewidth=0.75, alpha=0.80, zorder=3.9)

    # Tension stay cables (from upper tier core collar / mast ring down to outer rim perimeter lugs)
    # 56 pairs / 112 total across T2-T5: 8, 12, 16, 20
    for idx_t, y_anchor in CABLE_ANCHORS:
        t = TIERS[idx_t - 1]
        x_a = SPIRE_MAST_R if y_anchor > 404 else core_r(y_anchor)
        for side in (-1, 1):
            # Crisp halo so dashed cables remain clear; keep T5 cables subtly behind golden armillary rings
            halo_lw = 2.0 if idx_t == 5 else 2.6
            halo_alpha = 0.45 if idx_t == 5 else 0.55
            halo_z = 6.72 if idx_t == 5 else 7.65
            cable_lw = 1.45 if idx_t == 5 else 1.55
            cable_z = 6.80 if idx_t == 5 else 7.75
            cable_dash = (0, (6, 3.8)) if idx_t == 5 else (0, (5, 3))
            cable_alpha = 0.94 if idx_t == 5 else 0.97
            ax.plot([side * x_a, side * t["r"]], [y_anchor, t["y"]],
                    color="#0B1220", linewidth=halo_lw, alpha=halo_alpha, zorder=halo_z)
            ax.plot([side * x_a, side * t["r"]], [y_anchor, t["y"]],
                    color="#E2E8F0", linewidth=cable_lw, linestyle=cable_dash, alpha=cable_alpha, zorder=cable_z)
            # Endpoint lug markers (upper core/mast collar + outer perimeter rim lug)
            if idx_t == 5:
                # Extra dark halo & higher zorder so (±9, 515) separates cleanly from golden gimbal rings/ellipses
                ax.scatter([side * x_a], [y_anchor], s=56, color="#0B1220", edgecolor="#0B1220",
                           linewidth=0.5, zorder=8.4)
                ax.scatter([side * x_a], [y_anchor], s=22, color="#F8FAFC", edgecolor="#0B1220",
                           linewidth=0.8, zorder=8.55)
            else:
                ax.scatter([side * x_a], [y_anchor], s=18, color="#F8FAFC", edgecolor="#0B1220",
                           linewidth=0.6, zorder=7.9)
            ax.scatter([side * t["r"]], [t["y"] + 1.0], s=22, color="#E2E8F0", edgecolor="#0B1220",
                       linewidth=0.7, zorder=7.9)

    # Draw tier decks & architectural silhouettes
    for t in TIERS:
        y_top = t["y"]
        thick = t["thick"]
        r = t["r"]
        y_bot = y_top - thick
        # Main deck slab
        ax.add_patch(Rectangle((-r, y_bot), 2 * r, thick,
                               facecolor=t["primary"], edgecolor=t["accent"], linewidth=1.8, zorder=6))
        # Subtle anti-Z-fight trim line at top edge
        ax.plot([-r, r], [y_top - 0.5, y_top - 0.5], color=t["accent"], linewidth=1.2, zorder=6.5)

        # Signature minimalist silhouettes above each deck
        if t["id"] == "T1":
            for gx in (-86, -74, 74, 86):
                ax.add_patch(Circle((gx, y_top + 7.5), 4.5, facecolor="none", edgecolor=t["accent"], linewidth=1.0, alpha=0.72, zorder=7))
        elif t["id"] == "T2":
            for side in (-1, 1):
                # Riveted steel aqueduct deck truss & taller piers (de-emphasized so struts/cables/corbels dominate)
                pier_positions = (48, 82, 116)
                for gx in pier_positions:
                    ax.plot([side * gx, side * gx], [y_top, y_top + 25], color="#94A3B8", linewidth=1.9, alpha=0.72, zorder=7)
                    ax.add_patch(Rectangle((side * gx - 3, y_top), 6, 4.5, facecolor="#334155", edgecolor="#CBD5E1", lw=0.55, alpha=0.74, zorder=7.1))
                # Segmental riveted steel aqueduct arches between piers
                for x0_a, x1_a in ((48, 82), (82, 116)):
                    cx_a = side * 0.5 * (x0_a + x1_a)
                    rx_a = 0.5 * (x1_a - x0_a)
                    th_a = np.linspace(0, math.pi, 24)
                    ax.plot(cx_a + rx_a * np.cos(th_a), y_top + 11.0 + 11.5 * np.sin(th_a),
                            color="#CBD5E1", linewidth=1.6, alpha=0.74, zorder=7.2)
                    ax.plot(cx_a + (rx_a - 2.2) * np.cos(th_a), y_top + 11.0 + 9.2 * np.sin(th_a),
                            color="#475569", linewidth=1.0, alpha=0.72, zorder=7.1)
                # Angled skyforge cantilever brackets under outer aqueduct
                ax.plot([side * 102, side * 127], [y_top + 2, y_top + 23], color="#94A3B8", linewidth=1.4, alpha=0.72, zorder=6.9)
                ax.plot([side * 66, side * 48], [y_top + 2, y_top + 20], color="#64748B", linewidth=1.2, alpha=0.72, zorder=6.9)
                # Elevated stone/steel trough + bright azure water channel strip
                x_left = min(side * 42, side * 129)
                ax.add_patch(Rectangle((x_left, y_top + 23), 87, 6.2, facecolor="#334155", edgecolor="#94A3B8", lw=0.8, alpha=0.76, zorder=7.3))
                ax.add_patch(Rectangle((x_left + 1.5, y_top + 25.0), 84, 3.2, facecolor="#38BDF8", edgecolor="#0284C7", lw=0.45, alpha=0.78, zorder=7.5))
                # Copper conduit pipe & industrial steam stack tucked cleanly inboard of T2 stay cable
                ax.plot([side * 42, side * 126], [y_top + 20.5, y_top + 20.5], color=t["trim"], linewidth=1.7, alpha=0.76, zorder=7.4)
                ax.add_patch(Rectangle((side * 56 - 3.8, y_top), 7.6, 30.5, facecolor="#5C3A28", edgecolor=t["trim"], lw=0.8, alpha=0.74, zorder=6.7))
                ax.add_patch(Rectangle((side * 56 - 4.9, y_top + 29.8), 9.8, 3.0, facecolor=t["trim"], edgecolor="#FDBA74", lw=0.55, alpha=0.76, zorder=7.6))
                ax.add_patch(Circle((side * 59, y_top + 45.0), 2.8, facecolor="#CBD5E1", edgecolor="none", alpha=0.34, zorder=6.6))
                ax.add_patch(Circle((side * 65, y_top + 49.5), 3.5, facecolor="#E2E8F0", edgecolor="none", alpha=0.25, zorder=6.6))
                # Glowing amber forge vent slit on deck flank
                ax.add_patch(Rectangle((side * 96 - 6, y_top - 9), 12, 3.2, facecolor="#F59E0B", edgecolor="#78350F", lw=0.55, alpha=0.78, zorder=7.5))
        elif t["id"] == "T3":
            for side in (-1, 1):
                # Swept pagoda eave tucked cleanly inboard below stay cable path to R=175 rim lug
                eave = Polygon([
                    (side * 106, y_top),
                    (side * 165, y_top),
                    (side * 167, y_top + 3.0),
                    (side * 147, y_top + 7.0),
                    (side * 122, y_top + 13.0),
                    (side * 106, y_top + 16.0),
                ], closed=True, facecolor=t["accent"], edgecolor="#164E3A", linewidth=1.0, zorder=6.8)
                ax.add_patch(eave)
                # Subtle outer upturned eave finial strictly outboard of the R=175 cable lug
                finial = Polygon([
                    (side * 179, y_top),
                    (side * 202, y_top + 2.8),
                    (side * 208, y_top + 10.5),
                    (side * 188, y_top + 6.0),
                ], closed=True, facecolor=t["accent"], edgecolor="#164E3A", linewidth=0.9, zorder=6.8)
                ax.add_patch(finial)
                # Hanging bell cleanly beneath rim
                ax.add_patch(Circle((side * 170, y_top - 10), 4.0, facecolor="#D97706", edgecolor="#78350F", zorder=7))
        elif t["id"] == "T4":
            for side in (-1, 1):
                # Airship drydock ribs & glowing grapple pylon
                for rx in (110, 150, 190):
                    theta = np.linspace(0, math.pi * 0.72, 20)
                    ax.plot(side * (rx + 18 * np.cos(theta)), y_top + 32 * np.sin(theta),
                            color="#D97706", linewidth=2.0, alpha=0.85, zorder=6.8)
                ax.plot([side * 224, side * 224], [y_top, y_top + 42], color="#92400E", linewidth=2.2, zorder=7)
                ax.add_patch(Circle((side * 224, y_top + 44), 5.0, facecolor=t["accent"], edgecolor="#FFFFFF",
                                    linewidth=0.7, zorder=8))

    # Astrolabe Crown Spire & concentric gimbal rings (Y=404 -> Y=740)
    ax.add_patch(Rectangle((-SPIRE_MAST_R, 404), 2 * SPIRE_MAST_R, CROWN_Y - 404, facecolor="#B8860B", edgecolor="#FDE047",
                           linewidth=1.0, zorder=5))
    cx, cy, R_ast = 0.0, ASTROLABE_CENTER_Y, ASTROLABE_OUTER_R
    th = np.linspace(0, 2 * math.pi, 200)
    # Outer brass gimbal ring R=148
    ax.plot(cx + R_ast * np.cos(th), cy + R_ast * np.sin(th), color=GOLD, linewidth=3.0, zorder=7)
    # Concentric inner brass gimbal ring R=112 (spec §1.1/§4.1)
    ax.plot(cx + ASTROLABE_INNER_R * np.cos(th), cy + ASTROLABE_INNER_R * np.sin(th),
            color="#F59E0B", linewidth=2.0, alpha=0.88, zorder=6.95)
    ax.plot(cx + 0.88 * R_ast * np.cos(th), cy + 0.42 * R_ast * np.sin(th), color="#FACC15", linewidth=1.8, zorder=7)
    # Tilted ellipses
    for ang_deg in (36, -36):
        rad = math.radians(ang_deg)
        ex = 0.94 * R_ast * np.cos(th)
        ey = 0.46 * R_ast * np.sin(th)
        xr = ex * math.cos(rad) - ey * math.sin(rad)
        yr = ex * math.sin(rad) + ey * math.cos(rad)
        ax.plot(cx + xr, cy + yr, color=GOLD, linewidth=2.0, alpha=0.92, zorder=7)
    ax.add_patch(Circle((cx, cy), 34, facecolor="#1E3A8A", edgecolor="#93C5FD", linewidth=2.2, zorder=8))
    ax.add_patch(Circle((cx, cy), 22, facecolor="#3B82F6", edgecolor="none", alpha=0.55, zorder=8.2))
    # Subtle brass/metallic collar seams where the blue lens meets the R=9 spire mast
    for collar_y in (cy - 36.0, cy + 31.0):
        ax.add_patch(Rectangle((-12.5, collar_y), 25.0, 5.2,
                               facecolor="#B8860B", edgecolor="#FEF08A", linewidth=0.95, zorder=8.5))
        ax.plot([-12.5, 12.5], [collar_y + 2.6, collar_y + 2.6],
                color="#78350F", linewidth=0.8, alpha=0.85, zorder=8.6)
    # Starburst apex at Y=740
    ax.scatter([0], [CROWN_Y], marker=(8, 1, 0), s=650, color="#FEF08A", edgecolor=GOLD, linewidth=1.2, zorder=10)
    ax.annotate("ASTROLABE CROWN\nAPEX Y = 740 studs\n(continuous central spire)",
                xy=(-14, CROWN_Y), xytext=(-320, 725),
                ha="center", va="center", color="#FDE047", fontsize=9.8, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=GOLD, lw=1.8, shrinkA=6, shrinkB=4),
                zorder=15)

    # Compact single-instance T1-T5 pill labels centered cleanly on-deck (R/Y shown on left leaders)
    for t in TIERS:
        if t["id"] in ("T1", "T2", "T3"):
            label_txt = f"{t['id']} · {t['grid']}"
        else:
            label_txt = f"{t['id']}  |  R={int(t['r'])}  |  {t['grid']}"
        y_mid = (t["y"] - t["thick"] / 2.0) - (0.5 if t["id"] == "T1" else 0.0)
        fs_pill = 6.9 if t["id"] == "T1" else (7.6 if t["id"] in ("T2", "T3") else 8.8)
        pad_pill = 0.14 if t["id"] == "T1" else (0.18 if t["id"] in ("T2", "T3") else 0.22)
        ax.text(0, y_mid, label_txt,
                ha="center", va="center", fontsize=fs_pill, fontweight="bold", color="#F8FAFC",
                bbox=dict(boxstyle=f"round,pad={pad_pill}", facecolor="#0B1322",
                          edgecolor=t["accent"], linewidth=1.15, alpha=0.99),
                zorder=25)

    # Left elevation leader labels
    left_label_y = {"T1": 28, "T2": 84, "T3": 152, "T4": 256, "T5": 404}
    for t in TIERS:
        ly = left_label_y[t["id"]]
        ax.annotate(f"{t['id']}: Y = {int(t['y'])}  |  R = {int(t['r'])}",
                    xy=(-t["r"] - 2, t["y"] - t["thick"] * 0.3), xytext=(-470, ly),
                    ha="center", va="center", color=t["accent"] if t["id"] != "T3" else "#FCA5A5",
                    fontsize=9.4, fontweight="bold",
                    arrowprops=dict(arrowstyle="-|>", color=t["accent"] if t["id"] != "T3" else "#F87171",
                                    lw=1.15, shrinkA=4, shrinkB=2),
                    zorder=16)

    # Player Base Plot
    base_rect = Rectangle((BASE_RING_RADIUS - BASE_HALF_W, 0), 2 * BASE_HALF_W, HUB_Y,
                          facecolor="#1E293B", edgecolor="#CBD5E1", linewidth=1.6, zorder=4)
    ax.add_patch(base_rect)
    ax.text(BASE_RING_RADIUS, HUB_Y * 0.50,
            "PLAYER BASE\nPLOT\n±100 × ±78\n(R = 540..740)",
            ha="center", va="center", color=TEXT_MAIN, fontsize=9.8, fontweight="bold", zorder=6)

    # Cannon Hub Marker
    ax.scatter([BASE_RING_RADIUS], [HUB_Y], s=75, color="#FFFFFF", edgecolor=CYAN, linewidth=2.0, zorder=12)
    ax.annotate("BASE CENTER\nR=640, Y=148",
                xy=(BASE_RING_RADIUS, HUB_Y + 4), xytext=(702, 245),
                ha="center", va="center", color="#F8FAFC", fontsize=9.0, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="#0E223A", edgecolor=CYAN, lw=1.3),
                arrowprops=dict(arrowstyle="-|>", color=CYAN, lw=1.5),
                zorder=15)

    # 221 STUDS CLEAR CORRIDOR dimension arrow
    ax.plot([319, 319], [404, 588], color=CYAN, linewidth=0.9, linestyle=":", alpha=0.8, zorder=2)
    ax.plot([540, 540], [148, 588], color=CYAN, linewidth=0.9, linestyle=":", alpha=0.8, zorder=2)
    ax.annotate("", xy=(540, 578), xytext=(319, 578),
                arrowprops=dict(arrowstyle="<|-|>", color=CYAN, lw=1.6), zorder=10)
    ax.text((319 + 540) / 2.0, 594, "221 STUDS\nCLEAR CORRIDOR\n(540 − 319 ≥ 200)",
            ha="center", va="bottom", color="#7DD3FC", fontsize=8.8, fontweight="bold", zorder=11)

    # Lane projection of launch arcs from actual pads to S root, Y+7
    arc_colors = ["#FB923C", "#38BDF8", "#4ADE80", "#2DD4BF", "#FDE047"]
    # (label, text_x, text_y, anchor_r_on_curve, fontsize, pad)
    arc_labels = [
        (338, 50, 338, 7.7, 0.20),
        (448, 107, 440, 7.7, 0.20),
        (405, 251, 405, 7.7, 0.20),
        (415, 328, 415, 7.7, 0.20),
        (412, 392, 412, 7.7, 0.20),
    ]
    u = np.linspace(0, 1, 200)
    for idx, t in enumerate(TIERS):
        sr, st = LAUNCH_ORIGINS[idx]
        tr = t["r"]-ROUTE_CONTRACT["S_RADIUS_INSET"]
        ty = t["y"]+ROUTE_CONTRACT["ROOT_TARGET_Y_OFFSET"]
        depart=ROUTE_CONTRACT["DEPARTURE_R"]
        r_arc = (1-u)*depart + u*tr
        y_arc = (1-u)*LAUNCH_Y + u*ty + 4*t["boost"]*u*(1-u)
        col = arc_colors[idx]
        lw = 2.8 if idx == 4 else 2.2
        ax.plot([sr,depart],[LAUNCH_Y,LAUNCH_Y],color=col,linewidth=1.3,linestyle=(0,(3,2)),zorder=8)
        ax.plot(r_arc, y_arc, color=col, linewidth=lw, zorder=9 if idx == 4 else 8)
        ax.scatter([tr], [ty], s=40, color=col, edgecolor="#0B1220", linewidth=0.9, zorder=11)
        ax.scatter([sr], [LAUNCH_Y], s=13, color=col, edgecolor="#0B1220", linewidth=.5, zorder=11)
        # Show the side projection of the reserved landing prism.
        ax.add_patch(Rectangle((t["r"]-28,t["y"]),28,24,fill=False,edgecolor=col,
                         linestyle=(0,(2,2)),linewidth=1.0,zorder=10))
        lx, ly, anchor_r, fs, pad_v = arc_labels[idx]
        dur=min(.6,max(.25,math.hypot(sr-depart,st)/250))+min(2.9,max(1,math.hypot(depart-tr,ty-LAUNCH_Y)/250))
        lbl_txt=f"→{t['id']} ({dur:.2f}s, h={t['boost']:.0f})"
        u_a = (depart-anchor_r)/(depart-tr)
        ay = (1-u_a)*LAUNCH_Y + u_a*ty + 4*t["boost"]*u_a*(1-u_a)
        ax.annotate(lbl_txt, xy=(anchor_r, ay), xytext=(lx, ly),
                    ha="center", va="center", color=col, fontsize=fs, fontweight="bold",
                    bbox=dict(boxstyle=f"round,pad={pad_v}", facecolor="#0B1322", edgecolor=col, lw=1.0, alpha=0.98),
                    arrowprops=dict(arrowstyle="-", color=col, lw=1.0, alpha=0.85, shrinkA=0, shrinkB=1),
                    zorder=16)

        if idx == 4:
            apex_idx = int(np.argmax(y_arc))
            ax.scatter([r_arc[apex_idx]], [y_arc[apex_idx]], marker="D", s=46,
                       color="#FEF08A", edgecolor="#0B1220", linewidth=0.9, zorder=12)
            ax.annotate(f"T5 Apex Y={y_arc[apex_idx]:.1f}\n(+{y_arc[apex_idx]-411:.1f} above S root)",
                        xy=(r_arc[apex_idx], y_arc[apex_idx] + 4), xytext=(456, 492),
                        ha="center", va="center", color="#FEF08A", fontsize=8.3, fontweight="bold",
                        bbox=dict(boxstyle="round,pad=0.26", facecolor="#1E1B08", edgecolor=GOLD, lw=1.1),
                        arrowprops=dict(arrowstyle="-|>", color=GOLD, lw=1.2),
                        zorder=16)

    ax.annotate("LEVEL DEPARTURE\nR530 · actor ≥ Y156",xy=(530,LAUNCH_Y),xytext=(450,208),
                color="#CBD5E1",fontsize=7.3,fontweight="bold",ha="center",va="center",
                bbox=dict(boxstyle="round,pad=.22",facecolor="#0B1526",edgecolor="#64748B",lw=.8),
                arrowprops=dict(arrowstyle="-",color="#94A3B8",lw=1.0),zorder=15)
    # Structural element legend (top-left inside axis)
    leg_box = FancyBboxPatch((-580, 530), 380, 130, boxstyle="round,pad=0.02,rounding_size=8",
                             facecolor="#0F1B2E", edgecolor="#334155", linewidth=1.1, alpha=0.96, zorder=14)
    ax.add_patch(leg_box)
    ax.text(-564, 636, "OFF-LANE BRACING (radial projection)", color=TEXT_MAIN, fontsize=7.7, fontweight="bold", zorder=15)
    # 1 Struts
    ax.plot([-562, -522], [612, 612], color="#E2E8F0", lw=2.6, zorder=15)
    ax.text(-512, 612, "Cantilevered Struts  (56 total)", color=TEXT_MUTED, fontsize=8.2, va="center", zorder=15)
    # 2 Corbels
    ax.add_patch(Rectangle((-562, 583), 40, 12, facecolor="#334155", edgecolor="#64748B", lw=0.8, zorder=15))
    ax.text(-512, 589, "Anchored Stepped Corbels  (128)", color=TEXT_MUTED, fontsize=8.2, va="center", zorder=15)
    # 3 Cables (Item 6 consistent wording!)
    ax.plot([-562, -522], [566, 566], color="#CBD5E1", lw=1.2, linestyle=(0, (4, 3)), zorder=15)
    ax.text(-512, 566, "Tension Stay Cables (56 pairs / 112 total)", color=TEXT_MUTED, fontsize=7.9, va="center", zorder=15)
    # 4 Spire
    ax.plot([-562, -522], [543, 543], color=GOLD, lw=2.0, zorder=15)
    ax.scatter([-522], [543], marker="*", s=55, color="#FEF08A", edgecolor=GOLD, zorder=16)
    ax.text(-512, 543, "Continuous Spire Mast (Y=404→740)", color=TEXT_MUTED, fontsize=8.2, va="center", zorder=15)

    # §5.1 Entrance Invariants compact callout chip (left clear zone between T5 label and legend)
    ent_box = FancyBboxPatch((-580, 444), 296, 68, boxstyle="round,pad=0.02,rounding_size=7",
                             facecolor="#0F1B2E", edgecolor="#38BDF8", linewidth=1.0, alpha=0.95, zorder=14)
    ax.add_patch(ent_box)
    ax.text(-568, 498, "§5.1 ENTRANCE INVARIANTS (per tier)", color="#7DD3FC", fontsize=7.6, fontweight="bold", va="center", zorder=15)
    ax.text(-568, 480, "• S root: R−14, Y+7 (28×28 apron)", color="#E2E8F0", fontsize=7.0, va="center", zorder=15)
    ax.text(-568, 466, "• Apron prism: ≥24 st above deck", color="#E2E8F0", fontsize=7.0, va="center", zorder=15)
    ax.text(-568, 452, "• returnPadPos: R_tier−16 (2 st inboard)", color="#BEF264", fontsize=7.0, va="center", zorder=15)

    # Right info panel
    panel = fig.add_axes([0.77, 0.085, 0.198, 0.775], facecolor=PANEL_BG)
    panel.set_xticks([]); panel.set_yticks([])
    panel.set_xlim(0, 1); panel.set_ylim(0, 1)
    for spine in panel.spines.values():
        spine.set_color(PANEL_BORDER)
        spine.set_linewidth(1.2)

    panel.text(0.065, 0.945, "FLOOR THEMES & MOTIFS", color=TEXT_MAIN, fontsize=11.0, fontweight="bold")
    panel.plot([0.065, 0.935], [0.925, 0.925], color=PANEL_BORDER, lw=1.0)

    for idx, t in enumerate(reversed(TIERS)):
        yy = 0.842 - idx * 0.101
        panel.add_patch(Rectangle((0.060, yy - 0.031), 0.066, 0.066, facecolor=t["primary"], edgecolor="#E2E8F0", lw=0.6))
        panel.add_patch(Rectangle((0.132, yy - 0.031), 0.042, 0.066, facecolor=t["accent"], edgecolor="#E2E8F0", lw=0.6))
        panel.add_patch(Rectangle((0.180, yy - 0.031), 0.034, 0.066, facecolor=t["trim"], edgecolor="#E2E8F0", lw=0.6))
        display_name = "Skyforge / Aqueducts" if t["id"] == "T2" else t["name"]
        panel.text(0.232, yy + 0.019, f"{t['id']} — {display_name}", color=TEXT_MAIN, fontsize=8.4, fontweight="bold")
        panel.text(0.232, yy - 0.006, f"R={int(t['r'])} Y={int(t['y'])}  {t['primary']}·{t['accent']}·{t['trim']}",
                   color=TEXT_MUTED, fontsize=6.6)
        panel.text(0.232, yy - 0.031, t["desc"], color="#CBD5E1", fontsize=7.6, style="italic", alpha=0.95)

    panel.plot([0.065, 0.935], [0.368, 0.368], color=PANEL_BORDER, lw=1.0)
    panel.text(0.065, 0.333, "STRUCTURAL & CLEARANCE", color=TEXT_MAIN, fontsize=10.6, fontweight="bold")

    bullets = [
        "Mean Step: 1.3501× (bounds 1.35–1.45)",
        "Step Range: 1.3462–1.3542× (tol 1.34–1.46)",
        "Strut Angles: 36.8°–45.2° (35°–52° band)",
        "Bracing: 56 struts · 128 corbels · 56 pr",
        "Core: R36→R28 (Y=0→404); piers Y=0",
        "T5 apex: 457.1 (+46.1 above S root)",
        "Swept min: +10.0 st after actor & collar",
        "Apron ≥24 st; no supports in ±22° lanes",
        "Parts: 90+1,850 = 1,940 / 2,200 cap",
        "RGB Min (P/A/T): 61.3 / 56.4 (≥45) / 31.2",
    ]
    for bi, txt in enumerate(bullets):
        panel.text(0.065, 0.292 - bi * 0.0292, f"• {txt}", color="#CBD5E1", fontsize=7.85)

    out_path = OUT_DIR / "reverse_cone_side_profile.png"
    fig.savefig(out_path, dpi=100, facecolor=BG)
    plt.close(fig)
    return out_path


def draw_top_down() -> pathlib.Path:
    fig = plt.figure(figsize=(FIG_W_PX / FIG_DPI, FIG_H_PX / FIG_DPI), dpi=FIG_DPI, facecolor=BG)

    # Header
    fig.text(0.036, 0.935, "REVERSE-CONE CENTRAL TOWER — TOP-DOWN CONCENTRIC BLUEPRINT",
             fontsize=20, fontweight="bold", color=TEXT_MAIN)
    fig.text(0.036, 0.903, "Cardinal Axes (0° E / 90° N / 180° W / 270° S)  |  Concentric Rings T1–T5 (R = 96..319)  |  "
             "T5 9×9 Grid Inscribed  |  Reserved ±22° no-build sectors  |  S / E / returnPadPos",
             fontsize=11.0, color=TEXT_MUTED)

    # Main axis — square aspect ratio for true concentric geometry
    ax = fig.add_axes(list(TOP_AX_BOX), facecolor="#0D1626")
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlim(*TOP_XLIM)
    ax.set_ylim(*TOP_YLIM)
    ax.grid(True, color=GRID_COL, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_color(PANEL_BORDER)
        spine.set_linewidth(1.2)
    ax.tick_params(colors=TEXT_MUTED, labelsize=9.0)
    ax.set_xlabel("X  (studs)", color=TEXT_MUTED, fontsize=11, labelpad=6)
    ax.set_ylabel("Z  (studs)", color=TEXT_MUTED, fontsize=11, labelpad=6)

    # BASE_RING_RADIUS = 640 dashed circle
    ring = Circle((0, 0), BASE_RING_RADIUS, fill=False, edgecolor=CYAN,
                  linestyle=(0, (6, 5)), linewidth=1.6, alpha=0.85, zorder=2)
    ax.add_patch(ring)
    ax.text(460, 520, "BASE_RING_RADIUS = 640", color=CYAN, fontsize=9.0, fontweight="bold",
            ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.28", facecolor="#0E223A", edgecolor=CYAN, lw=1.1), zorder=15)

    # Concentric tier discs (draw T5 down to T1)
    for t in reversed(TIERS):
        ax.add_patch(Circle((0, 0), t["r"], facecolor=t["primary"], edgecolor=t["accent"],
                            linewidth=2.4, zorder=3 + (5 - int(t["id"][1])) * 0.2))

    # Reserved four cardinal sectors (no full-volume supports or props).
    for deg in (0,90,180,270):
        ax.add_patch(Wedge((0,0),319,deg-ROUTE_CONTRACT["EXCLUSION_HALF_ANGLE"],deg+ROUTE_CONTRACT["EXCLUSION_HALF_ANGLE"],width=319-ROUTE_CONTRACT["EXCLUSION_RADIUS_MIN"],
                           facecolor="#38BDF8",edgecolor="#7DD3FC",alpha=.24,
                           linewidth=1.1,zorder=7.1))
        for local in np.linspace(ROUTE_CONTRACT["SUPPORT_CENTER_MIN"],ROUTE_CONTRACT["SUPPORT_CENTER_MAX"],5):
            th=math.radians(deg+local)
            ax.scatter([319*math.cos(th)],[319*math.sin(th)],s=11,
                       facecolor="#1E293B",edgecolor="#CBD5E1",linewidth=.4,zorder=8.3)
    ax.text(0,-372,"Cyan sectors: full support/prop volume excluded",ha="center",va="center",
            color="#7DD3FC",fontsize=7.7,fontweight="bold",
            bbox=dict(boxstyle="round,pad=.22",facecolor="#0B1526",edgecolor="#38BDF8",lw=.8),zorder=15)
    # Central core ring (R36 -> R28 avg 32)
    ax.add_patch(Circle((0, 0), 36, facecolor="#1E293B", edgecolor="#94A3B8", linewidth=1.8, zorder=7))
    ax.add_patch(Circle((0, 0), 24, facecolor="#0B1220", edgecolor=GOLD, linewidth=1.2, linestyle="--", zorder=7.5))

    # T5 9×9 @ 48s square (432×432, half-side 216, half-diag 305.5 <= 319)
    half_sq = 9 * 48 / 2.0  # 216.0
    # Crisp, balanced 9×9 interior grid lines (48-stud cell pitch)
    for gi in range(1, 9):
        gpos = -half_sq + gi * 48.0
        ax.plot([gpos, gpos], [-half_sq, half_sq], color="#334155", linewidth=0.72,
                linestyle=(0, (3, 3)), alpha=0.46, zorder=7.65)
        ax.plot([-half_sq, half_sq], [gpos, gpos], color="#334155", linewidth=0.72,
                linestyle=(0, (3, 3)), alpha=0.46, zorder=7.65)
    # Finer, lighter outer dashed border so it doesn't compete with the T5 R=319 gold rim
    sq_halo = Rectangle((-half_sq, -half_sq), 2 * half_sq, 2 * half_sq,
                        fill=False, edgecolor="#FFFFFF", linewidth=0.45, alpha=0.22, zorder=7.85)
    ax.add_patch(sq_halo)
    sq = Rectangle((-half_sq, -half_sq), 2 * half_sq, 2 * half_sq,
                   fill=False, edgecolor="#1E293B", linewidth=1.15, linestyle=(0, (4, 3)), alpha=0.70, zorder=7.95)
    ax.add_patch(sq)

    # 4 Cardinal Player Base Plots (Item 1: labels COMPLETELY OUTSIDE plot rectangles with rounded pills!)
    plots = [
        ("NORTH BASE (90°)\n±100×±78", -BASE_HALF_H, 540, 2 * BASE_HALF_H, 2 * BASE_HALF_W, (0, 640), (0, 810), "90° N", (0, 870)),
        ("SOUTH BASE (270°)\n±100×±78", -BASE_HALF_H, -740, 2 * BASE_HALF_H, 2 * BASE_HALF_W, (0, -640), (0, -810), "270° S", (0, -870)),
        ("WEST BASE (180°)\n±100×±78", -740, -BASE_HALF_H, 2 * BASE_HALF_W, 2 * BASE_HALF_H, (-640, 0), (-640, -148), "180° W", (-805, 45)),
        ("EAST BASE (0°)\n±100×±78", 540, -BASE_HALF_H, 2 * BASE_HALF_W, 2 * BASE_HALF_H, (640, 0), (640, -148), "0° E", (805, 45)),
    ]
    for lbl, x0, y0, w, h, hub_pt, lbl_pt, deg_txt, deg_pt in plots:
        ax.add_patch(Rectangle((x0, y0), w, h, facecolor="#14233C", edgecolor=CYAN,
                               linewidth=2.0, zorder=5))
        ax.scatter([hub_pt[0]], [hub_pt[1]], s=65, color="#FFFFFF", edgecolor=CYAN, linewidth=2.0, zorder=9)
        ax.text(lbl_pt[0], lbl_pt[1], lbl, ha="center", va="center", color="#E2E8F0",
                fontsize=7.9, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.30", facecolor="#0B1526", edgecolor=CYAN, lw=1.0, alpha=0.96),
                zorder=16)
        ax.text(deg_pt[0], deg_pt[1], deg_txt, ha="center", va="center", color=TEXT_MUTED,
                fontsize=8.3, fontweight="bold", zorder=12)

    # 4 Cardinal S (Start Node) 28×28 unobstructed landing aprons flush inside T5 rim (R=291..319)
    s_aprons = [
        # (center_x, center_y) at R = R5 - 14 = 305 so outer edge sits flush at R = 319
        (305, 0),    # 0° East
        (0, 305),    # 90° North
        (-305, 0),   # 180° West
        (0, -305),   # 270° South
    ]
    for sx, sy in s_aprons:
        # 28×28 unobstructed landing apron to exact scale (flush with R=319 outer rim)
        ang=math.atan2(sy,sx); c=math.cos(ang); ss=math.sin(ang)
        rcorner=math.sqrt(319**2-14**2)
        local=[(291,-14),(rcorner,-14),(319,0),(rcorner,14),(291,14)]
        # Arc at outer edge approximated with 16 chords entirely within rim.
        local=[(291,-14)]+[(319*math.cos(a),319*math.sin(a)) for a in np.linspace(-math.asin(14/319),math.asin(14/319),17)]+[(291,14)]
        pts=[(x*c-y*ss,x*ss+y*c) for x,y in local]
        ax.add_patch(Polygon(pts,closed=True,facecolor="#0C4A6E",edgecolor="#38BDF8",
                            linewidth=1.5,alpha=.92,zorder=9.8))
        # Subtle inner safe-zone dashed outline (24×24 inside 28×28 apron)
        ax.add_patch(Rectangle((sx - 11.5, sy - 11.5), 23, 23,
                               fill=False, edgecolor="#E0F2FE",
                               linewidth=0.7, linestyle=(0, (2, 2)), alpha=0.85, zorder=9.9))
        # Clean centered 'S' marker badge strictly inside the apron (never straddling R=319)
        ax.text(sx, sy, "S", ha="center", va="center", color="#FFFFFF",
                fontsize=7.2, fontweight="bold", zorder=11)

    # E (Exit / policyGoal) canonical solid crimson diamond for East 0° lane at θ_lane+180° (-62, 0)
    ex, ey = -132, 0
    ax.scatter([ex], [ey], marker="D", s=110, color="#EF4444", edgecolor="#FFFFFF", linewidth=1.2, zorder=11)
    ax.text(ex, ey, "E", ha="center", va="center", color="#FFFFFF", fontsize=6.6, fontweight="bold", zorder=12)
    # Subtle faded/ghosted E markers on the other 3 cardinal axes (paired at θ_lane + 180°)
    # East-axis ghosted E is offset to z=-28 with a tiny dashed leader so it clears the cyan T2 target dot at (+130, 0)
    ghost_e_positions = [
        (132, -28, True),   # West lane E at 0° East, vertically offset for crisp separation from T2 dot
        (0, -132, False),   # North lane E at 270° South
        (0, 132, False),    # South lane E at 90° North
    ]
    for gex, gey, draw_leader in ghost_e_positions:
        if draw_leader:
            # Clear dark halo + crisp dashed leader back to (132, 0), stopping cleanly below the cyan T2 dot at (130, 0)
            ax.plot([gex, gex], [gey + 9, -4.5], color="#0B1220", linewidth=2.6, alpha=0.65, zorder=10.15)
            ax.plot([gex, gex], [gey + 9, -4.5], color="#FECACA", linewidth=1.25,
                    linestyle=(0, (2.2, 2.0)), alpha=0.92, zorder=10.25)
            ax.scatter([gex], [-4.5], s=10, color="#FECACA", edgecolor="#0B1220", linewidth=0.4, alpha=0.90, zorder=10.28)
            # Route the offset label cleanly out into the empty corridor east of T5 rim so tier rings stay uncluttered
            ax.annotate("ghost E\n(z=−28 offset)",
                        xy=(gex + 8, gey - 2), xytext=(435, -110),
                        ha="center", va="center", color="#FECACA", fontsize=6.8, fontweight="bold",
                        bbox=dict(boxstyle="round,pad=0.24", facecolor="#1C0E12", edgecolor="#991B1B", lw=0.9, alpha=0.96),
                        arrowprops=dict(arrowstyle="-", color="#FCA5A5", lw=0.95,
                                        linestyle=(0, (3, 2.5)), alpha=0.80, shrinkA=4, shrinkB=2),
                        zorder=15.5)
        ax.scatter([gex], [gey], marker="D", s=115, facecolor="none", edgecolor="#0B1220",
                   linewidth=2.4, alpha=0.75, zorder=10.3)
        ax.scatter([gex], [gey], marker="D", s=95, facecolor="#EF4444", edgecolor="#FFFFFF",
                   linewidth=1.15, alpha=0.55, linestyle="--", zorder=10.4)
        ax.text(gex, gey, "E", ha="center", va="center", color="#FFFFFF", fontsize=5.8,
                fontweight="bold", alpha=0.88, zorder=10.6)

    # East approach: 5 subtle converging launch sightlines + crisp target dots at true anchor (R_i, 0)
    launch_colors = ["#FB923C", "#38BDF8", "#4ADE80", "#2DD4BF", "#FDE047"]
    tick_heights = [16.0, 30.0, 16.0, 30.0]  # subtle radial stagger above +X ray for T1–T4
    for idx, t in enumerate(TIERS):
        sr,st=LAUNCH_ORIGINS[idx]
        target=t["r"]-ROUTE_CONTRACT["S_RADIUS_INSET"]
        ax.plot([sr,ROUTE_CONTRACT["DEPARTURE_R"],target], [st,0,0], color=launch_colors[idx], linewidth=1.35, alpha=0.85, zorder=8.4)
        ax.scatter([target], [0], s=22, color=launch_colors[idx], edgecolor="#0B1220", linewidth=0.6, zorder=9)
        if idx < 4:
            th_y = tick_heights[idx]
            ax.plot([target,target], [3.5, th_y], color=launch_colors[idx], linewidth=0.95, alpha=0.90, zorder=8.8)
            ax.text(target, th_y + 3.0, t["id"], ha="center", va="bottom", color=launch_colors[idx],
                    fontsize=5.6, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.08", facecolor="#0B1220", edgecolor="none", alpha=0.82),
                    zorder=10.5)

    # returnPadPos marker on East T5 apron — distinct hollow lime-gold square clearly separated below S apron
    # (R = R_tier - 16 = 303, shown offset vertically at z=-46 so S apron bottom y=-14 and marker never crowd)
    ax.plot([303, 303], [-37.0, -15.5], color="#0B1220", linewidth=2.6, alpha=0.70, zorder=10.45)
    ax.plot([303, 303], [-37.0, -15.5], color="#BEF264", linewidth=1.25,
            linestyle=(0, (2.2, 1.8)), alpha=0.95, zorder=10.55)
    ax.scatter([303], [-15.5], s=12, color="#BEF264", edgecolor="#0B1220", linewidth=0.5, alpha=0.95, zorder=10.65)
    ax.scatter([303], [-46], marker="s", s=110, facecolor="none", edgecolor="#0B1220", linewidth=3.4, zorder=10.8)
    ax.scatter([303], [-46], marker="s", s=86, facecolor="#0B1220", edgecolor="#BEF264", linewidth=2.0, zorder=11.0)

    # Clean legend box in empty top-right quadrant explaining the 4 colored +X (0°) lane dots
    lane_box = FancyBboxPatch((330, 628), 520, 222, boxstyle="round,pad=0.02,rounding_size=14",
                              facecolor="#0F1B2E", edgecolor="#334155", linewidth=1.2, alpha=0.96, zorder=14)
    ax.add_patch(lane_box)
    ax.text(358, 818, "+X (0° EAST) LANE TARGETS", color=TEXT_MAIN, fontsize=8.8, fontweight="bold", va="center", zorder=15)
    ax.text(358, 783, "Lower-tier S root targets along 0° axis:", color=TEXT_MUTED, fontsize=7.6, va="center", zorder=15)
    lane_entries = [
        ("#FB923C", "T1  S target   R = 82"),
        ("#38BDF8", "T2  S target   R = 116"),
        ("#4ADE80", "T3  S target   R = 161"),
        ("#2DD4BF", "T4  S target   R = 222"),
    ]
    for li, (lcol, ltxt) in enumerate(lane_entries):
        ly_pos = 744 - li * 30
        ax.scatter([375], [ly_pos], s=38, color=lcol, edgecolor="#0B1220", linewidth=0.7, zorder=15)
        ax.text(402, ly_pos, ltxt, color="#CBD5E1", fontsize=8.0, fontweight="bold", va="center", zorder=15)

    # Compact in-plot ENTRANCE & EXIT SYMBOL KEY in empty top-left quadrant (mirroring lane_box)
    sym_box = FancyBboxPatch((-855, 628), 525, 222, boxstyle="round,pad=0.02,rounding_size=14",
                             facecolor="#0F1B2E", edgecolor="#334155", linewidth=1.2, alpha=0.96, zorder=14)
    ax.add_patch(sym_box)
    ax.text(-827, 818, "ENTRANCE & EXIT SYMBOL KEY", color=TEXT_MAIN, fontsize=8.6, fontweight="bold", va="center", zorder=15)
    # Row 1: Blue 28x28 square S icon
    ax.add_patch(Rectangle((-822, 761), 28, 28, facecolor="#0C4A6E", edgecolor="#38BDF8", linewidth=1.2, alpha=0.92, zorder=15))
    ax.text(-808, 775, "S", ha="center", va="center", color="#FFFFFF", fontsize=6.5, fontweight="bold", zorder=16)
    ax.text(-776, 775, "4× S  Landing apron (flush rim)", color="#CBD5E1", fontsize=7.6, fontweight="bold", va="center", zorder=15)
    # Row 2: Solid red diamond E
    ax.scatter([-808], [735], marker="D", s=85, color="#EF4444", edgecolor="#FFFFFF", linewidth=1.0, zorder=15)
    ax.text(-808, 735, "E", ha="center", va="center", color="#FFFFFF", fontsize=5.8, fontweight="bold", zorder=16)
    ax.text(-776, 735, "1× solid E  Canonical 0° exit (θ+180°)", color="#CBD5E1", fontsize=7.5, fontweight="bold", va="center", zorder=15)
    # Row 3: Faded dashed red diamond E
    ax.scatter([-808], [696], marker="D", s=80, facecolor="#EF4444", edgecolor="#FFFFFF",
               linewidth=1.0, alpha=0.55, linestyle="--", zorder=15)
    ax.text(-808, 696, "E", ha="center", va="center", color="#FFFFFF", fontsize=5.5, fontweight="bold", alpha=0.88, zorder=16)
    ax.text(-776, 696, "3× ghosted E  Other exits (θ+180°)", color="#CBD5E1", fontsize=7.5, fontweight="bold", va="center", zorder=15)
    # Row 4: Hollow lime square returnPadPos
    ax.scatter([-808], [658], marker="s", s=78, facecolor="#0B1220", edgecolor="#BEF264", linewidth=1.8, zorder=15)
    ax.text(-776, 658, "returnPadPos (R−16, 2 st in; offset)", color="#CBD5E1", fontsize=7.4, fontweight="bold", va="center", zorder=15)

    # De-clutter East approach — S and returnPadPos leader lines routed cleanly ABOVE / BELOW corridor!
    ax.annotate("S (Start Node)\n28×28 Landing Apron\n(R = 291..319, flush)",
                xy=(305, 14), xytext=(455, 290),
                ha="center", va="center", color="#E0F2FE", fontsize=8.1, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.30", facecolor="#0B223A", edgecolor=CYAN, lw=1.2),
                arrowprops=dict(arrowstyle="-|>", color=CYAN, lw=1.4,
                                connectionstyle="arc3,rad=0.18", shrinkA=6, shrinkB=2),
                zorder=16)
    ax.annotate("returnPadPos\n(R = R_tier − 16, 0°;\n2 st inboard; offset)",
                xy=(303, -55), xytext=(455, -262),
                ha="center", va="center", color="#ECFCCB", fontsize=8.1, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.30", facecolor="#1A2408", edgecolor="#BEF264", lw=1.25),
                arrowprops=dict(arrowstyle="-|>", color="#BEF264", lw=1.45,
                                connectionstyle="arc3,rad=-0.18", shrinkA=6, shrinkB=2),
                zorder=16)

    # Red E (Exit / policyGoal) box placed cleanly LEFT; arrow curved cleanly below/right of 221 STUDS CLEAR CORRIDOR
    ax.annotate("E Exit (T5, R=132)\npolicyGoal · Inner Vault Gate",
                xy=(ex - 6, ey - 6), xytext=(-540, -355),
                ha="center", va="center", color="#FEE2E2", fontsize=8.2, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.30", facecolor="#3B1014", edgecolor="#EF4444", lw=1.3),
                arrowprops=dict(arrowstyle="-|>", color="#EF4444", lw=1.5,
                                connectionstyle="arc3,rad=0.22", shrinkA=6, shrinkB=2),
                zorder=16)

    # CORE callout cleanly RIGHT of South 270° S marker
    ax.annotate("CORE\nR36→R28\n(avg 32)",
                xy=(20, -28), xytext=(265, -460),
                ha="center", va="center", color="#FEF08A", fontsize=8.2, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.28", facecolor="#1F1A07", edgecolor=GOLD, lw=1.15),
                arrowprops=dict(arrowstyle="-|>", color=GOLD, lw=1.2,
                                connectionstyle="arc3,rad=0.14", shrinkA=6, shrinkB=2),
                zorder=16)

    # Relocated yellow T5 grid callout box cleanly BELOW red E arrow with explicit 'studs' units
    ax.annotate("T5: 9×9 @ 48 studs (half-diag 305.5 ≤ 319)\nT1–T4: compressed pitch ~22.6–37.1 studs",
                xy=(-216, -216), xytext=(-445, -495),
                ha="center", va="center", color="#FEF08A", fontsize=7.2, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.28", facecolor="#1C1909", edgecolor=GOLD, lw=1.15),
                arrowprops=dict(arrowstyle="-|>", color=GOLD, lw=1.2,
                                connectionstyle="arc3,rad=-0.12", shrinkA=6, shrinkB=2),
                zorder=16)

    # Round 9: Left-side ring radius callouts (T1–T5) shifted cleanly inside BASE_RING_RADIUS=640
    ring_callouts = [
        ("T5  R=319", (-180, 263), (-375, 420), GOLD),
        ("T4  R=236", (-140, 190), (-420, 335), "#2CE6D2"),
        ("T3  R=175", (-108, 138), (-445, 250), "#4ADE80"),
        ("T2  R=130", (-86, 98),   (-455, 165), "#38BDF8"),
        ("T1  R=96",  (-66, 68),   (-445, 82),  "#D8C39E"),
    ]
    for txt, xy, xytext, col in ring_callouts:
        ax.annotate(txt, xy=xy, xytext=xytext,
                    ha="center", va="center", color=col, fontsize=8.0, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.22", facecolor="#0B1424", edgecolor=col, lw=1.0),
                    arrowprops=dict(arrowstyle="-|>", color=col, lw=1.1, shrinkA=4, shrinkB=2),
                    zorder=16)

    # 221 STUDS CLEAR CORRIDOR arrow on West side (cleanly below West label pill)
    ax.annotate("", xy=(-319, -205), xytext=(-540, -205),
                arrowprops=dict(arrowstyle="<|-|>", color=CYAN, lw=1.5), zorder=10)
    ax.text(-429.5, -225, "221 STUDS\nCLEAR CORRIDOR", ha="center", va="top",
            color="#7DD3FC", fontsize=7.6, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.26", facecolor="#0D1626", edgecolor="none", alpha=0.94), zorder=12)

    # Right summary panel
    panel = fig.add_axes([0.625, 0.082, 0.343, 0.785], facecolor=PANEL_BG)
    panel.set_xticks([]); panel.set_yticks([])
    panel.set_xlim(0, 1); panel.set_ylim(0, 1)
    for spine in panel.spines.values():
        spine.set_color(PANEL_BORDER)
        spine.set_linewidth(1.2)

    panel.text(0.055, 0.945, "TIER GEOMETRY, AREAS & BUDGETS", color=TEXT_MAIN, fontsize=11.0, fontweight="bold")
    cols = [("Tier", 0.055), ("R", 0.19), ("ΔR", 0.29), ("Y", 0.40), ("Area (sq st)", 0.52),
            ("Grid", 0.69), ("Parts", 0.79), ("Swatches", 0.875)]
    for cname, cxp in cols:
        panel.text(cxp, 0.892, cname, color=CYAN, fontsize=8.0 if cname == "Swatches" else 8.4, fontweight="bold", ha="left")
    panel.plot([0.05, 0.95], [0.873, 0.873], color=PANEL_BORDER, lw=1.0)

    # Foundation row (Y=0–24, 90 parts)
    fy = 0.840
    panel.text(0.055, fy, "Found.", color="#CBD5E1", fontsize=8.2, fontweight="bold", va="center")
    panel.text(0.19, fy, "—", color=TEXT_MUTED, fontsize=8.2, va="center")
    panel.text(0.29, fy, "—", color=TEXT_MUTED, fontsize=8.2, va="center")
    panel.text(0.40, fy, "0–24", color="#CBD5E1", fontsize=7.6, va="center")
    panel.text(0.52, fy, "—", color=TEXT_MUTED, fontsize=8.2, va="center")
    panel.text(0.69, fy, "—", color=TEXT_MUTED, fontsize=8.2, va="center")
    panel.text(0.79, fy, "90", color="#CBD5E1", fontsize=8.2, va="center")
    panel.add_patch(Rectangle((0.885, fy - 0.014), 0.032, 0.028, facecolor="#64748B", edgecolor="#E2E8F0", lw=0.5))
    panel.add_patch(Rectangle((0.922, fy - 0.014), 0.032, 0.028, facecolor="#9E8B6E", edgecolor="#E2E8F0", lw=0.5))

    areas_str = ["28,953", "53,093", "96,211", "174,974", "319,692"]
    dr_str = ["—", "+34", "+45", "+61", "+83"]
    for i, t in enumerate(TIERS):
        ry = 0.788 - i * 0.050
        panel.text(0.055, ry, t["id"], color=TEXT_MAIN, fontsize=8.5, fontweight="bold", va="center")
        panel.text(0.19, ry, f"{int(t['r'])}", color="#CBD5E1", fontsize=8.3, va="center")
        panel.text(0.29, ry, dr_str[i], color=CYAN if i > 0 else TEXT_MUTED, fontsize=8.3, va="center")
        panel.text(0.40, ry, f"{int(t['y'])}", color="#CBD5E1", fontsize=8.3, va="center")
        panel.text(0.52, ry, areas_str[i], color="#CBD5E1", fontsize=8.3, va="center")
        panel.text(0.69, ry, t["grid"], color="#CBD5E1", fontsize=8.3, va="center")
        panel.text(0.79, ry, f"{t['parts']}", color="#CBD5E1", fontsize=8.3, va="center")
        panel.add_patch(Rectangle((0.875, ry - 0.014), 0.023, 0.028, facecolor=t["primary"], edgecolor="#E2E8F0", lw=0.5))
        panel.add_patch(Rectangle((0.903, ry - 0.014), 0.023, 0.028, facecolor=t["accent"], edgecolor="#E2E8F0", lw=0.5))
        panel.add_patch(Rectangle((0.931, ry - 0.014), 0.023, 0.028, facecolor=t["trim"], edgecolor="#E2E8F0", lw=0.5))

    # Bold TOTAL row
    panel.plot([0.05, 0.95], [0.556, 0.556], color=PANEL_BORDER, lw=0.9)
    ty = 0.528
    panel.text(0.055, ty, "TOTAL", color="#FDE047", fontsize=8.5, fontweight="bold", va="center")
    panel.text(0.40, ty, "0–740", color="#E2E8F0", fontsize=7.6, fontweight="bold", va="center")
    panel.text(0.79, ty, "1,940 / 2,200", color="#FDE047", fontsize=7.9, fontweight="bold", va="center")

    panel.plot([0.05, 0.95], [0.495, 0.495], color=PANEL_BORDER, lw=1.0)
    panel.text(0.055, 0.464, "THEME PALETTE & HEX CODES (Primary / Accent / Trim)", color=TEXT_MAIN, fontsize=8.8, fontweight="bold")
    for i, t in enumerate(TIERS):
        py = 0.415 - i * 0.048
        panel.add_patch(Rectangle((0.055, py - 0.014), 0.025, 0.028, facecolor=t["primary"], edgecolor="#E2E8F0", lw=0.5))
        panel.add_patch(Rectangle((0.085, py - 0.014), 0.025, 0.028, facecolor=t["accent"], edgecolor="#E2E8F0", lw=0.5))
        panel.add_patch(Rectangle((0.115, py - 0.014), 0.025, 0.028, facecolor=t["trim"], edgecolor="#E2E8F0", lw=0.5))
        display_name = "Skyforge / Aqueducts" if t["id"] == "T2" else t["name"]
        panel.text(0.156, py, f"{t['id']}: {display_name}", color=TEXT_MAIN, fontsize=8.2, fontweight="bold", va="center")
        panel.text(0.950, py, f"{t['primary']} / {t['accent']} / {t['trim']}", color=TEXT_MUTED, fontsize=7.3, ha="right", va="center")

    panel.plot([0.05, 0.95], [0.184, 0.184], color=PANEL_BORDER, lw=1.0)
    panel.text(0.055, 0.151, "RADIAL & ENTRANCE INVARIANTS", color=TEXT_MAIN, fontsize=10.3, fontweight="bold")
    inv_lines = [
        "Cardinal Axes: 0° E, 90° N, 180° W, 270° S (4-base ring)",
        "Base Inner = 540 st  |  Corridor = 221 st (≥ 200 min)",
        "Core: R36→R28 (Y=0→404); continuous spire to Y=740",
        "Entry: 28×28 apron; S=root Y+7; ±22° sector clear",
        "Parts: 90 + 1,850 = 1,940 / 2,200 cap (968S + 972T)",
    ]
    for ii, txt in enumerate(inv_lines):
        panel.text(0.055, 0.114 - ii * 0.0242, f"• {txt}", color="#CBD5E1", fontsize=8.25)

    # Schematic S/E note + handedness mapping (crisp legible 1-line footer)
    fig.text(0.045, 0.017, "Schematic: 4× S on T5 cardinal aprons · 1× canonical E + 3× ghosted E (θ_lane+180°, R=132; East offset z=−28)  |  Plan: +X=E, +Z=N (Roblox XZ flips up to −Z)",
             fontsize=8.0, fontweight="bold", color="#94A3B8",
             bbox=dict(boxstyle="round,pad=0.25", facecolor="#0F1B2E", edgecolor="#334155", lw=0.9))

    out_path = OUT_DIR / "reverse_cone_top_down.png"
    fig.savefig(out_path, dpi=100, facecolor=BG)
    plt.close(fig)
    return out_path


def main():
    setup_fonts()
    p1 = draw_side_profile()
    p2 = draw_top_down()
    print(f"Wrote {p1} ({p1.stat().st_size} bytes)")
    print(f"Wrote {p2} ({p2.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
