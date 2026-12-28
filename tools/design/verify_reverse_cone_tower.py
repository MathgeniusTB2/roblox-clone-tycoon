#!/usr/bin/env python3
"""Deterministic verifier for the Reverse-Cone Central Tower spec & diagrams."""

from __future__ import annotations

import importlib.util
import math
import pathlib
import re
import struct
import sys
import zlib

# --- Authoritative Invariant Constants ---
BASE_RADIUS_T1 = 96
GROWTH_FACTOR = 1.35
BASE_RING_RADIUS = 640.0
BASE_HALF_WIDTH = 100.0
HUB_HEIGHT_Y = 148.0
WATER_LINE_Y = 2.0
ASTROLABE_CROWN_Y = 740.0
ASTROLABE_CROWN_CENTER_Y = 586.0
ASTROLABE_CROWN_OUTER_R = 148.0
ASTROLABE_CROWN_INNER_R = 112.0
ASTROLABE_CROWN_TUBE_R = 6.0
ARC_BOOSTS = (16.0, 28.0, 70.0, 85.0, 145.0)
LAUNCH_ORIGINS = ((616,0),(588,-62),(578,-28),(578,28),(588,62))
ROUTE_CONTRACT = dict(S_RADIUS_INSET=14, ROOT_TARGET_Y_OFFSET=7,
    ORIGIN_RADIAL_HALF=6, ORIGIN_TANGENTIAL_HALF=6, ORIGIN_Y_MIN=156, ORIGIN_Y_MAX=160, DEPARTURE_R=530,
    ACTOR_HORIZONTAL_HALF=5, ACTOR_VERTICAL_HALF=7, FLIGHT_CLEARANCE_MIN=8,
    APRON_HEADROOM_MIN=24, EXCLUSION_RADIUS_MIN=54, EXCLUSION_HALF_ANGLE=22,
    SUPPORT_CENTER_MIN=30, SUPPORT_CENTER_MAX=60, SUPPORT_HORIZONTAL_HALF=4)

MIN_FACE_GAP = 0.06
PART_BUDGET_CAP = 2200
FOUNDATION_STRUCTURAL = 64
FOUNDATION_THEME = 26
FOUNDATION_BUDGET = FOUNDATION_STRUCTURAL + FOUNDATION_THEME
MIN_RGB_DIST = 45.0

TIERS = [
    {
        "id": "T1",
        "radius": 96,
        "y": 24.0,
        "slab_thick": 14.0,
        "grid": (6, 6),
        "theme": "Sunlit Clockwork Basin",
        "primary": "#D8C39E",
        "accent": "#C98A2E",
        "secondary": "#4E9EB3",
        "arc_boost": ARC_BOOSTS[0],
        "struts": 0,
        "corbels": 8,
        "cables": 0,
        "core_bays": 6,
        "structural_parts": 78,
        "theme_parts": 122,
        "part_budget": 200,
    },
    {
        "id": "T2",
        "radius": 130,
        "y": 84.0,
        "slab_thick": 14.0,
        "grid": (7, 7),
        "theme": "Industrial Skyforge / Azure Aqueducts",
        "primary": "#4A5A6A",
        "accent": "#1F8AC0",
        "secondary": "#B86B43",
        "arc_boost": ARC_BOOSTS[1],
        "struts": 8,
        "corbels": 16,
        "cables": 8,
        "core_bays": 6,
        "structural_parts": 128,
        "theme_parts": 152,
        "part_budget": 280,
    },
    {
        "id": "T3",
        "radius": 175,
        "y": 152.0,
        "slab_thick": 16.0,
        "grid": (8, 8),
        "theme": "Crimson Jade Pagoda Belfry",
        "primary": "#A83232",
        "accent": "#2D8A68",
        "secondary": "#6E5A3D",
        "arc_boost": ARC_BOOSTS[2],
        "struts": 12,
        "corbels": 24,
        "cables": 12,
        "core_bays": 8,
        "structural_parts": 176,
        "theme_parts": 184,
        "part_budget": 360,
    },
    {
        "id": "T4",
        "radius": 236,
        "y": 256.0,
        "slab_thick": 18.0,
        "grid": (9, 9),
        "theme": "Aether Shipyard",
        "primary": "#B86B22",
        "accent": "#2CE6D2",
        "secondary": "#5C4332",
        "arc_boost": ARC_BOOSTS[3],
        "struts": 16,
        "corbels": 32,
        "cables": 16,
        "core_bays": 10,
        "structural_parts": 232,
        "theme_parts": 228,
        "part_budget": 460,
    },
    {
        "id": "T5",
        "radius": 319,
        "y": 404.0,
        "slab_thick": 20.0,
        "grid": (9, 9),
        "theme": "Sun-Astrolabe Crown",
        "primary": "#F0ECE1",
        "accent": "#E8B931",
        "secondary": "#3B5B92",
        "arc_boost": ARC_BOOSTS[4],
        "struts": 20,
        "corbels": 40,
        "cables": 20,
        "core_bays": 12,
        "structural_parts": 290,
        "theme_parts": 260,
        "part_budget": 550,
    },
]


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    if len(h) != 6:
        raise ValueError(f"Invalid hex color: {h!r}")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_dist(c1: tuple[int, int, int], c2: tuple[int, int, int]) -> float:
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(c1, c2)))


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def _strip_md(cell: str) -> str:
    return cell.strip().strip("*`").strip()


def _parse_int(cell: str) -> int:
    s = _strip_md(cell).replace(",", "")
    m = re.search(r"-?\d+", s)
    if not m:
        raise ValueError(f"No integer found in {cell!r}")
    return int(m.group(0))


def _parse_float(cell: str) -> float:
    s = _strip_md(cell).replace(",", "")
    m = re.search(r"[+-]?\d+(?:\.\d+)?", s)
    if not m:
        raise ValueError(f"No float found in {cell!r}")
    return float(m.group(0))


def _parse_hex(cell: str) -> str:
    m = re.search(r"#[0-9A-Fa-f]{6}", cell)
    if not m:
        raise ValueError(f"No hex color found in {cell!r}")
    return m.group(0).upper()


def split_markdown_sections(text: str) -> dict[str, str]:
    """Slice markdown by ## / ### headings, keyed by section number (e.g. '1.1', '2.1', '3')."""
    sections: dict[str, list[str]] = {}
    current_key = "_preamble"
    sections[current_key] = []
    heading_re = re.compile(r"^(#{2,3})\s+(\d+(?:\.\d+)?)\.?\s+(.*)$")
    any_heading_re = re.compile(r"^#{2,3}\s+")
    for line in text.splitlines():
        m = heading_re.match(line)
        if m:
            current_key = m.group(2)
            sections.setdefault(current_key, []).append(line)
        elif any_heading_re.match(line):
            title_slug = line.lstrip("#").strip().lower()
            current_key = f"_sub:{title_slug}"
            sections.setdefault(current_key, []).append(line)
        else:
            sections.setdefault(current_key, []).append(line)
    return {k: "\n".join(v) for k, v in sections.items()}


def parse_and_crosscheck_spec(
    spec_path: pathlib.Path, assert_ok
) -> tuple[float, float, int, int, dict[str, dict], dict[str, dict], dict[str, dict]]:
    """Parse reverse_cone_tower_spec.md with section-scoped assertions & zero drift."""
    text = spec_path.read_text(encoding="utf-8")
    sections = split_markdown_sections(text)

    def require_sec(key: str) -> str:
        s = sections.get(key, "")
        assert_ok(bool(s.strip()), f"Spec missing required section §{key}")
        return s

    sec_1_1 = require_sec("1.1")
    sec_2_1 = require_sec("2.1")
    sec_2_2 = require_sec("2.2")
    sec_2_3 = require_sec("2.3")
    sec_5 = require_sec("5")
    # The prose and diagram acceptance must not disagree with the machine contract.
    match = re.findall(r"^ROUTE_CONTRACT: (.+)$", sec_2_2, re.M)
    expected = "; ".join(f"{k}={v}" for k,v in ROUTE_CONTRACT.items())
    assert_ok(match == [expected], "Spec §2.2 route contract differs from verifier")
    assert_ok(sec_2_2.count("(R_i−14,0,Y_i+7)") == 1 and
              "u(R_i-14)" in sec_2_2 and "u(Y_i+7)" in sec_2_2 and "(1-u)530" in sec_2_2 and "(530,0,y0)" in sec_2_2 and
              "never an outer-rim stop" in sec_2_2,
              "Spec §2.2 must terminate at S root, not rim")
    assert_ok("(616,0), (588,-62), (578,-28), (578,28), (588,62)" in sec_2_2 and
              "h_i = [16,28,70,85,145]" in sec_2_2,
              "Spec §2.2 launch origins or boosts drift")
    assert_ok("≥ 8 studs" in sec_2_2 and "≥ 24 studs" in sec_2_2 and "±22°" in sec_2_2,
              "Spec §2.2 clearance/exclusion obligation missing")
    limits = re.findall(r"≥\s*(\d+(?:\.\d+)?)\x60?\s*studs", sec_5)
    assert_ok("24" in limits and all(float(n)>=24 for n in limits),
              "Spec §5 landing apron headroom below 24 studs")
    assert_ok("±22°" in sec_5 and "no raised inlays" in sec_5,
              "Spec §5 must require off-lane guardrails and flat apron")
    assert_ok(not re.search(r"stops?[- ]before[- ]S|stop[s]? at (?:the )?(?:outer )?rim|ends? at (?:the )?(?:outer )?rim",sec_2_2,re.I),
              "Spec §2.2 contradicts S endpoint")

    sec_3 = require_sec("3")
    sec_4_1 = require_sec("4.1")
    sec_4_2 = require_sec("4.2")
    assert_ok("**30° to 60°**" in sec_4_2 and "**±22°**" in sec_4_2 and
              "at most 4 studs horizontal half-width" in sec_4_2 and
              "outside exclusion radius 54" in sec_4_2.lower(),
              "Spec §4.2 support placement/volume contract missing")
    sec_4_3 = require_sec("4.3")
    sec_5_1 = require_sec("5.1")

    sec_3_sep = sections.get("_sub:theme separation verification", "")
    assert_ok(bool(sec_3_sep.strip()), "Spec §3 missing '### Theme Separation Verification' sub-section")
    sec_3_full = sec_3 + "\n" + sec_3_sep

    m_ring = re.search(r"BASE_RING_RADIUS\s*=\s*(\d+(?:\.\d+)?)", sec_2_1)
    assert_ok(m_ring is not None, "Spec §2.1 missing BASE_RING_RADIUS")
    if m_ring:
        spec_ring = float(m_ring.group(1))
        assert_ok(spec_ring == BASE_RING_RADIUS, f"Spec §2.1 BASE_RING_RADIUS={spec_ring} != {BASE_RING_RADIUS}")

    assert_ok("cardinal axes" in sec_2_1.lower(), "Spec §2.1 missing explicit 'cardinal axes' commitment")
    assert_ok("or diagonal axes" not in sec_2_1.lower(), "Spec §2.1 must not hedge with 'or diagonal axes'")

    m_hub = re.search(r"HUB_HEIGHT_Y\s*=\s*(\d+(?:\.\d+)?)", sec_2_1)
    assert_ok(m_hub is not None, "Spec §2.1 missing HUB_HEIGHT_Y")
    if m_hub:
        spec_hub = float(m_hub.group(1))
        assert_ok(spec_hub == HUB_HEIGHT_Y, f"Spec §2.1 HUB_HEIGHT_Y={spec_hub} != {HUB_HEIGHT_Y}")

    m_gap = re.search(r"Minimum\s+\*\*`(\d+(?:\.\d+)?)`\s+studs\*\*", sec_4_1)
    assert_ok(m_gap is not None, "Spec §4.1 missing anti-Z-fight minimum gap")
    spec_gap = float(m_gap.group(1)) if m_gap else -1.0
    assert_ok(spec_gap == MIN_FACE_GAP, f"Spec §4.1 MIN_FACE_GAP={spec_gap} != {MIN_FACE_GAP}")

    m_ang = re.search(r"within\s+\*\*`(\d+)°–(\d+)°`\*\*", sec_4_2)
    assert_ok(m_ang is not None, "Spec §4.2 missing strut angle band")
    ang_lo, ang_hi = (int(m_ang.group(1)), int(m_ang.group(2))) if m_ang else (0, 0)

    dim_rows: dict[str, dict] = {}
    for line in sec_1_1.splitlines():
        if re.match(r"^\|\s*\*\*T[1-5]\*\*\s*\|", line):
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cols) == 15:
                tid = _strip_md(cols[0])
                g_m = re.search(r"(\d+)\s*[×x]\s*(\d+)", cols[12])
                step_cell = _strip_md(cols[8])
                over_cell = _strip_md(cols[9])
                dim_rows[tid] = {
                    "y": float(_parse_int(cols[2])),
                    "dy": float(_parse_int(cols[3])),
                    "slab_thick": float(_parse_int(cols[4])),
                    "underside": float(_parse_int(cols[5])),
                    "radius": _parse_int(cols[6]),
                    "exact": _parse_float(cols[7]),
                    "step_ratio": None if step_cell in ("—", "-", "–") else _parse_float(step_cell),
                    "overhang": None if over_cell in ("—", "-", "–") else _parse_int(over_cell),
                    "area": _parse_float(cols[10]),
                    "area_ratio": _parse_float(cols[11]),
                    "grid": (int(g_m.group(1)), int(g_m.group(2))) if g_m else (0, 0),
                    "half_diag": _parse_float(cols[13]),
                    "reconcile": _strip_md(cols[14]),
                }

    assert_ok(len(dim_rows) == 5, f"Parsed {len(dim_rows)} tier dimension rows from §1.1 (expected 5)")
    t1_area = math.pi * (TIERS[0]["radius"] ** 2)
    for idx, t in enumerate(TIERS):
        tid = t["id"]
        if tid in dim_rows:
            d = dim_rows[tid]
            expected_dy = (t["y"] - WATER_LINE_Y) if idx == 0 else (t["y"] - TIERS[idx - 1]["y"])
            expected_exact = BASE_RADIUS_T1 * (GROWTH_FACTOR ** idx)
            expected_area = math.pi * (t["radius"] ** 2)
            expected_area_ratio = expected_area / t1_area
            expected_step = None if idx == 0 else (t["radius"] / TIERS[idx - 1]["radius"])
            expected_over = None if idx == 0 else (t["radius"] - TIERS[idx - 1]["radius"])
            gw, gh = t["grid"]
            expected_half_diag = math.hypot(gw * 48.0, gh * 48.0) / 2.0

            assert_ok(d["radius"] == t["radius"], f"Spec §1.1 {tid} radius={d['radius']} != {t['radius']}")
            assert_ok(d["y"] == t["y"], f"Spec §1.1 {tid} y={d['y']} != {t['y']}")
            assert_ok(d["dy"] == expected_dy, f"Spec §1.1 {tid} ΔY={d['dy']} != {expected_dy}")
            assert_ok(d["slab_thick"] == t["slab_thick"], f"Spec §1.1 {tid} slab_thick={d['slab_thick']} != {t['slab_thick']}")
            assert_ok(d["underside"] == t["y"] - t["slab_thick"], f"Spec §1.1 {tid} underside={d['underside']} != {t['y']-t['slab_thick']}")
            assert_ok(abs(d["exact"] - expected_exact) <= 0.01, f"Spec §1.1 {tid} exact={d['exact']} != {expected_exact:.3f}")
            if expected_step is None:
                assert_ok(d["step_ratio"] is None, f"Spec §1.1 {tid} step_ratio expected '—', got {d['step_ratio']}")
            else:
                assert_ok(
                    d["step_ratio"] is not None and abs(d["step_ratio"] - expected_step) <= 0.001,
                    f"Spec §1.1 {tid} step_ratio={d['step_ratio']} != {expected_step:.4f}",
                )
            if expected_over is None:
                assert_ok(d["overhang"] is None, f"Spec §1.1 {tid} overhang expected '—', got {d['overhang']}")
            else:
                assert_ok(d["overhang"] == expected_over, f"Spec §1.1 {tid} overhang={d['overhang']} != {expected_over}")
            assert_ok(abs(d["area"] - expected_area) <= 0.05, f"Spec §1.1 {tid} area={d['area']} != {expected_area:.2f}")
            assert_ok(abs(d["area_ratio"] - expected_area_ratio) <= 0.01, f"Spec §1.1 {tid} area_ratio={d['area_ratio']} != {expected_area_ratio:.2f}")
            assert_ok(d["grid"] == t["grid"], f"Spec §1.1 {tid} grid={d['grid']} != {t['grid']}")
            assert_ok(abs(d["half_diag"] - expected_half_diag) <= 0.02, f"Spec §1.1 {tid} half_diag={d['half_diag']} != {expected_half_diag:.2f}")
            if tid in ("T1", "T2", "T3", "T4"):
                m_pitch = re.search(r"~(\d+(?:\.\d+)?)", d["reconcile"])
                assert_ok(m_pitch is not None, f"Spec §1.1 {tid} missing compressed pitch in reconciliation column: {d['reconcile']!r}")
                if m_pitch:
                    spec_pitch = float(m_pitch.group(1))
                    expected_pitch = (2.0 * t["radius"]) / math.hypot(gw, gh)
                    assert_ok(
                        abs(spec_pitch - expected_pitch) <= 0.06,
                        f"Spec §1.1 {tid} compressed pitch ~{spec_pitch:.1f} != computed {expected_pitch:.2f}",
                    )
                    corner_r = (gw * spec_pitch) / 2.0 * math.sqrt(2.0)
                    assert_ok(
                        f"{corner_r:.2f}" in sec_1_1,
                        f"Spec §1.1 missing compressed grid corner radius {corner_r:.2f} for {tid}",
                    )

    assert_ok(
        "perimeter setback" in sec_1_1.lower(),
        "Spec §1.1 missing explicit 'perimeter setback' note for compressed T1–T4 grid pitches",
    )

    crown_row = None
    for line in sec_1_1.splitlines():
        if re.match(r"^\|\s*\*\*Crown\*\*\s*\|", line):
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cols) == 15:
                crown_row = {
                    "y": float(_parse_int(cols[2])),
                    "dy": float(_parse_int(cols[3])),
                    "radius": _parse_int(cols[6]),
                }
            break
    assert_ok(crown_row is not None, "Spec §1.1 missing **Crown** row")
    if crown_row is not None:
        assert_ok(
            crown_row["y"] == ASTROLABE_CROWN_Y,
            f"Spec §1.1 Crown Y={crown_row['y']} != {ASTROLABE_CROWN_Y}",
        )
        assert_ok(
            crown_row["dy"] == ASTROLABE_CROWN_Y - TIERS[-1]["y"],
            f"Spec §1.1 Crown ΔY={crown_row['dy']} != {ASTROLABE_CROWN_Y - TIERS[-1]['y']}",
        )
        assert_ok(
            crown_row["radius"] == 148,
            f"Spec §1.1 Crown R={crown_row['radius']} != 148",
        )

    traj_rows: dict[str, dict] = {}
    for line in sec_2_3.splitlines():
        if re.match(r"^\|\s*`(CloneJumpPad|Launcher_T[2-5])\s*→\s*T[1-5]`\s*\|", line):
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            assert_ok(len(cols) == 12, f"Spec §2.3 unexpected column count ({len(cols)} != 12): {line}")
            if len(cols) == 12:
                m_tid = re.search(r"→\s*(T[1-5])", cols[0])
                tid = m_tid.group(1)
                m_tgt = re.search(r"\(\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*\)", cols[1])
                assert_ok(m_tgt is not None, f"Spec §2.3 {tid} unparseable Target (R, Y): {cols[1]!r}")
                crit_cell = _strip_md(cols[7])
                if crit_cell.lower().startswith("none"):
                    crit_tid, crit_r = None, None
                else:
                    m_crit = re.search(r"(T[1-5])\s*\(\s*`?R\s*=\s*(\d+(?:\.\d+)?)`?\s*\)", crit_cell)
                    assert_ok(m_crit is not None, f"Spec §2.3 {tid} unparseable Critical Overhang Rim: {crit_cell!r}")
                    crit_tid = m_crit.group(1) if m_crit else None
                    crit_r = float(m_crit.group(2)) if m_crit else None
                y_arc_cell = _strip_md(cols[8])
                underside_cell = _strip_md(cols[9])
                clr_cell = _strip_md(cols[10])
                clr_val = None if "unobstructed" in clr_cell.lower() else _parse_float(clr_cell)
                traj_rows[tid] = {
                    "target_r": float(m_tgt.group(1)) if m_tgt else -1.0,
                    "target_y": float(m_tgt.group(2)) if m_tgt else -1.0,
                    "boost": _parse_float(cols[2]),
                    "dist": _parse_float(cols[3]),
                    "dur": _parse_float(cols[4]),
                    "apex": _parse_float(cols[5]),
                    "apex_extra": _parse_float(cols[6]),
                    "crit_tid": crit_tid,
                    "crit_r": crit_r,
                    "y_arc_rim": None if y_arc_cell in ("—", "-", "–") else _parse_float(y_arc_cell),
                    "underside_rim": None if underside_cell in ("—", "-", "–") else _parse_float(underside_cell),
                    "headroom": clr_val,
                }
    assert_ok(len(traj_rows) == 5, f"Parsed {len(traj_rows)} trajectory rows from §2.3 (expected 5)")

    theme_rows: dict[str, dict] = {}
    for line in sec_3.splitlines():
        if re.match(r"^\|\s*\*\*T[1-5]\*\*\s*\|", line):
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cols) == 8:
                tid = _strip_md(cols[0])
                theme_rows[tid] = {
                    "theme": _strip_md(cols[1]),
                    "primary": _parse_hex(cols[2]),
                    "accent": _parse_hex(cols[3]),
                    "secondary": _parse_hex(cols[4]),
                }

    assert_ok(len(theme_rows) == 5, f"Parsed {len(theme_rows)} theme rows from §3 (expected 5)")
    parsed_secondaries: list[str] = []
    for t in TIERS:
        tid = t["id"]
        if tid in theme_rows:
            th = theme_rows[tid]
            assert_ok(th["theme"] == t["theme"], f"Spec §3 {tid} theme={th['theme']!r} != {t['theme']!r}")
            assert_ok(th["primary"] == t["primary"].upper(), f"Spec §3 {tid} primary={th['primary']} != {t['primary']}")
            assert_ok(th["accent"] == t["accent"].upper(), f"Spec §3 {tid} accent={th['accent']} != {t['accent']}")
            assert_ok(th["secondary"] == t["secondary"].upper(), f"Spec §3 {tid} secondary={th['secondary']} != {t['secondary']}")
            parsed_secondaries.append(th["secondary"])
    if len(parsed_secondaries) == 5:
        assert_ok(len(set(parsed_secondaries)) == 5, f"Spec §3 secondary/trim hex colors not unique: {parsed_secondaries}")

    budget_rows: dict[str, dict] = {}
    total_row: dict | None = None
    for line in sec_4_2.splitlines():
        if re.match(r"^\|\s*\*\*(Foundation|T[1-5]|TOTAL TOWER)", line):
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cols) == 9 and "°" not in cols[3] and "θ_lane" not in cols[3]:
                label = _strip_md(cols[0])
                row_data = {
                    "struts": _parse_int(cols[1]),
                    "corbels": _parse_int(cols[2]),
                    "cables": _parse_int(cols[3]),
                    "core_bays": _parse_int(cols[4]),
                    "structural_parts": _parse_int(cols[5]),
                    "theme_parts": _parse_int(cols[6]),
                    "part_budget": _parse_int(cols[7]),
                    "cap_cell": cols[8],
                }
                if label.startswith("Foundation"):
                    budget_rows["FOUNDATION"] = row_data
                elif label.startswith("TOTAL TOWER"):
                    total_row = row_data
                else:
                    tid = re.match(r"^(T[1-5])", label).group(1)
                    budget_rows[tid] = row_data

    assert_ok("FOUNDATION" in budget_rows, "Spec §4.2 missing Foundation row")
    if "FOUNDATION" in budget_rows:
        fb = budget_rows["FOUNDATION"]
        assert_ok(fb["structural_parts"] == FOUNDATION_STRUCTURAL, f"Spec §4.2 Foundation structural={fb['structural_parts']} != {FOUNDATION_STRUCTURAL}")
        assert_ok(fb["theme_parts"] == FOUNDATION_THEME, f"Spec §4.2 Foundation theme={fb['theme_parts']} != {FOUNDATION_THEME}")
        assert_ok(fb["structural_parts"] + fb["theme_parts"] == fb["part_budget"], "Spec §4.2 Foundation structural+theme != total")
        assert_ok(fb["part_budget"] == FOUNDATION_BUDGET, f"Spec §4.2 Foundation budget={fb['part_budget']} != {FOUNDATION_BUDGET}")

    for t in TIERS:
        tid = t["id"]
        assert_ok(tid in budget_rows, f"Spec §4.2 missing {tid} row")
        if tid in budget_rows:
            b = budget_rows[tid]
            assert_ok(b["struts"] == t["struts"], f"Spec §4.2 {tid} struts={b['struts']} != {t['struts']}")
            assert_ok(b["corbels"] == t["corbels"], f"Spec §4.2 {tid} corbels={b['corbels']} != {t['corbels']}")
            assert_ok(b["cables"] == t["cables"], f"Spec §4.2 {tid} cables={b['cables']} != {t['cables']}")
            assert_ok(b["core_bays"] == t["core_bays"], f"Spec §4.2 {tid} core_bays={b['core_bays']} != {t['core_bays']}")
            assert_ok(b["structural_parts"] == t["structural_parts"], f"Spec §4.2 {tid} structural={b['structural_parts']} != {t['structural_parts']}")
            assert_ok(b["theme_parts"] == t["theme_parts"], f"Spec §4.2 {tid} theme={b['theme_parts']} != {t['theme_parts']}")
            assert_ok(b["structural_parts"] + b["theme_parts"] == b["part_budget"], f"Spec §4.2 {tid} structural+theme != total")
            assert_ok(b["part_budget"] == t["part_budget"], f"Spec §4.2 {tid} budget={b['part_budget']} != {t['part_budget']}")

    assert_ok(total_row is not None, "Spec §4.2 missing TOTAL TOWER row")
    if total_row:
        expected_struct = FOUNDATION_STRUCTURAL + sum(t["structural_parts"] for t in TIERS)
        expected_theme = FOUNDATION_THEME + sum(t["theme_parts"] for t in TIERS)
        expected_total = FOUNDATION_BUDGET + sum(t["part_budget"] for t in TIERS)
        assert_ok(total_row["structural_parts"] == expected_struct, f"Spec §4.2 total structural={total_row['structural_parts']} != {expected_struct}")
        assert_ok(total_row["theme_parts"] == expected_theme, f"Spec §4.2 total theme={total_row['theme_parts']} != {expected_theme}")
        assert_ok(total_row["structural_parts"] + total_row["theme_parts"] == total_row["part_budget"], "Spec §4.2 total structural+theme != total")
        assert_ok(total_row["part_budget"] == expected_total, f"Spec §4.2 total parts={total_row['part_budget']} != {expected_total}")
        m_cap = re.search(r"2,?200", total_row["cap_cell"])
        assert_ok(m_cap is not None, f"Spec §4.2 TOTAL cap cell unexpected: {total_row['cap_cell']!r}")

    # §4.2 Tension stay cable anchors and exact angles
    expected_cable_anchors = [(2, 136.0), (3, 238.0), (4, 384.0), (5, 515.0)]
    m_ca = re.search(r"cable_anchors\s*=\s*\[([^\]]+)\]", sec_4_2)
    assert_ok(m_ca is not None, "Spec §4.2 missing cable_anchors list")
    if m_ca:
        parsed_ca = [(int(a), float(b)) for a, b in re.findall(r"\(\s*(\d+)\s*,\s*(\d+(?:\.\d+)?)\s*\)", m_ca.group(1))]
        assert_ok(
            parsed_ca == expected_cable_anchors,
            f"Spec §4.2 cable_anchors={parsed_ca} != {expected_cable_anchors}",
        )
    expected_cable_angles = {2: 28.27, 3: 30.90, 4: 31.66, 5: 19.70}
    for idx_t, y_anchor in expected_cable_anchors:
        t = TIERS[idx_t - 1]
        x_a = 9.0 if y_anchor > 404.0 else (36.0 - 8.0 * min(max(y_anchor, 0.0), 404.0) / 404.0)
        dr = float(t["radius"]) - x_a
        dy = y_anchor - float(t["y"])
        computed_ang = math.degrees(math.atan2(dy, dr))
        assert_ok(
            abs(computed_ang - expected_cable_angles[idx_t]) <= 0.01,
            f"Computed T{idx_t} cable angle {computed_ang:.4f}° != expected {expected_cable_angles[idx_t]:.2f}°",
        )
        m_line = re.search(
            rf"-\s*\*\*T{idx_t}:\*\*.*?\(`?(\d+\.\d+)°`?\)",
            sec_4_2,
        )
        assert_ok(m_line is not None, f"Spec §4.2 missing T{idx_t} cable angle detail line")
        if m_line:
            spec_ang = float(m_line.group(1))
            assert_ok(
                abs(spec_ang - computed_ang) <= 0.015,
                f"Spec §4.2 T{idx_t} cable angle={spec_ang:.2f}° != computed {computed_ang:.2f}°",
            )
            assert_ok(
                f"(`{expected_cable_angles[idx_t]:.2f}°`)" in sec_4_2
                or f"({expected_cable_angles[idx_t]:.2f}°)" in sec_4_2,
                f"Spec §4.2 missing exact rounded angle ({expected_cable_angles[idx_t]:.2f}°) for T{idx_t}",
            )

    face_stack_rows: dict[str, dict] = {}
    for line in sec_4_3.splitlines():
        if re.match(r"^\|\s*\*\*T[1-5]\*\*\s*\|", line):
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cols) == 7:
                tid = _strip_md(cols[0])
                face_stack_rows[tid] = {
                    "inlay_top": _parse_float(cols[1]),
                    "slab_top": _parse_float(cols[2]),
                    "slab_bot": _parse_float(cols[3]),
                    "collar_bot": _parse_float(cols[4]),
                    "top_gap": _parse_float(cols[5]),
                    "bot_gap": _parse_float(cols[6]),
                }
    assert_ok(len(face_stack_rows) == 5, f"Parsed {len(face_stack_rows)} vertical face-stack rows from §4.3 (expected 5)")

    assert_ok(
        "θ_lane + 180°" in sec_5_1 and "relative to each lane" in sec_5_1.lower(),
        "Spec §5.1 missing explicit lane-relative E symmetry wording ('relative to each lane' / 'θ_lane + 180°')",
    )

    def _parse_ryt(cell: str) -> tuple[float, float, float]:
        m = re.search(
            r"\(\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*,\s*(θ_lane(?:\s*\+\s*180°)?|\d+(?:\.\d+)?°)\s*\)",
            cell,
        )
        if not m:
            raise ValueError(f"Unparseable (R, Y, θ) tuple in {cell!r}")
        th_tok = m.group(3).replace(" ", "")
        if th_tok == "θ_lane":
            th_val = 0.0
        elif th_tok == "θ_lane+180°":
            th_val = 180.0
        else:
            th_val = float(th_tok.rstrip("°"))
        return float(m.group(1)), float(m.group(2)), th_val

    coord_rows: dict[str, dict] = {}
    for line in sec_5_1.splitlines():
        if re.match(r"^\|\s*\*\*T[1-5]\*\*\s*\|", line):
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cols) == 9 and ("θ_lane" in cols[3] or "°" in cols[3]):
                tid = _strip_md(cols[0])
                m_span = re.search(r"(\d+)\.\.(\d+)", cols[4])
                assert_ok(m_span is not None, f"Spec §5.1 {tid} unparseable apron span: {cols[4]!r}")
                coord_rows[tid] = {
                    "deck_r": float(_parse_int(cols[1])),
                    "deck_y": float(_parse_int(cols[2])),
                    "s": _parse_ryt(cols[3]),
                    "apron": (int(m_span.group(1)), int(m_span.group(2))) if m_span else (0, 0),
                    "return_pad": _parse_ryt(cols[5]),
                    "e": _parse_ryt(cols[6]),
                    "policy_goal": _parse_ryt(cols[7]),
                    "se_dist": _parse_int(cols[8]),
                }
    assert_ok(len(coord_rows) == 5, f"Parsed {len(coord_rows)} coordinate rows from §5.1 (expected 5)")

    crown_bottom_y = ASTROLABE_CROWN_CENTER_Y - ASTROLABE_CROWN_OUTER_R - ASTROLABE_CROWN_TUBE_R
    crown_apex_y = ASTROLABE_CROWN_CENTER_Y + ASTROLABE_CROWN_OUTER_R + ASTROLABE_CROWN_TUBE_R
    assert_ok(
        crown_bottom_y == 432.0 and crown_bottom_y > TIERS[-1]["y"],
        f"Astrolabe Crown bottom {crown_bottom_y:.1f} must equal 432.0 and clear T5 deck Y={TIERS[-1]['y']:.1f}",
    )
    assert_ok(
        crown_apex_y == ASTROLABE_CROWN_Y,
        f"Astrolabe Crown apex {crown_apex_y:.1f} != {ASTROLABE_CROWN_Y:.1f}",
    )
    assert_ok(
        "586" in sec_1_1 and "112" in sec_1_1 and "432" in sec_1_1 and "+28" in sec_1_1,
        "Spec §1.1 missing Astrolabe Crown ring dimensions (center Y=586, inner R=112, bottom clearance 432, +28 above T5)",
    )
    assert_ok(
        "586" in sec_4_1 and "112" in sec_4_1 and "432" in sec_4_1 and "+28" in sec_4_1,
        "Spec §4.1 missing Astrolabe Crown ring dimensions (center Y=586, inner R=112, bottom clearance 432, +28 above T5)",
    )
    assert_ok(
        "r = 9" in sec_4_1.lower() and "8×8" in sec_4_1,
        "Spec §4.1 missing explicit upper spire mast radius (R=9) or water pier cross-section (8×8)",
    )

    assert_ok(
        "chamfer" in sec_5_1.lower() and "radial inset" in sec_5_1.lower(),
        "Spec §5.1 missing chamfered outer apron corners / radial inset wording",
    )
    for t in TIERS:
        tid = t["id"]
        rt = float(t["radius"])
        corner_r = math.hypot(rt, 14.0)
        overhang = corner_r - rt
        assert_ok(
            f"+{overhang:.2f}" in sec_5_1,
            f"Spec §5.1 missing computed 28×28 apron corner overhang +{overhang:.2f} for {tid} (R={rt:.0f})",
        )

    assert_ok(
        "intentionally overlaps" in sec_5_1.lower() and "r_tier − 16" in sec_5_1.lower() and "2` studs" in sec_5_1.lower(),
        "Spec §5.1 missing explicit returnPadPos intentional apron overlap note (R_tier − 16, 2 studs inside S)",
    )

    m_rgb_p = re.search(r"primary min distance\s*=\s*`(\d+(?:\.\d+)?)`", sec_3_full)
    m_rgb_a = re.search(r"accent min distance\s*=\s*`(\d+(?:\.\d+)?)`", sec_3_full)
    assert_ok(m_rgb_p is not None and m_rgb_a is not None, "Spec §3 missing exact measured RGB min distances")
    spec_rgb_p = float(m_rgb_p.group(1)) if m_rgb_p else -1.0
    spec_rgb_a = float(m_rgb_a.group(1)) if m_rgb_a else -1.0

    return spec_rgb_p, spec_rgb_a, ang_lo, ang_hi, traj_rows, face_stack_rows, coord_rows


def check_png(path: pathlib.Path) -> tuple[int, int, int, float]:
    """Validate PNG signature, ALL chunk CRCs, IHDR/IDAT/IEND order, size >= 1920x1080, and pixel variance."""
    if not path.is_file():
        raise AssertionError(f"Missing PNG: {path}")
    data = path.read_bytes()
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise AssertionError(f"Invalid PNG signature: {path}")

    pos = 8
    seen_ihdr = False
    seen_idat = False
    seen_iend = False
    idat_chunks: list[bytes] = []
    width = height = 0

    while pos < len(data):
        if pos + 12 > len(data):
            raise AssertionError(f"Truncated PNG chunk header at byte {pos}: {path}")
        chunk_len, chunk_type = struct.unpack(">I4s", data[pos:pos + 8])
        chunk_end = pos + 8 + chunk_len + 4
        if chunk_end > len(data):
            raise AssertionError(f"Truncated PNG chunk {chunk_type!r}: {path}")
        chunk_data = data[pos + 8:pos + 8 + chunk_len]
        crc_expected = struct.unpack(">I", data[pos + 8 + chunk_len:chunk_end])[0]
        crc_actual = zlib.crc32(chunk_type + chunk_data) & 0xFFFFFFFF
        if crc_expected != crc_actual:
            raise AssertionError(f"PNG CRC mismatch in chunk {chunk_type!r} at byte {pos}: {path}")

        if not seen_ihdr:
            if chunk_type != b"IHDR" or chunk_len != 13:
                raise AssertionError(f"First PNG chunk must be 13-byte IHDR: {path}")
            width, height, bit_depth, color_type, comp, filt, interlace = struct.unpack(
                ">IIBBBBB", chunk_data
            )
            seen_ihdr = True
        elif chunk_type == b"IDAT":
            seen_idat = True
            idat_chunks.append(chunk_data)
        elif chunk_type == b"IEND":
            seen_iend = True
            if chunk_end != len(data):
                raise AssertionError(f"Trailing bytes after IEND in PNG: {path}")
            break
        pos = chunk_end

    if not (seen_ihdr and seen_idat and seen_iend):
        raise AssertionError(f"PNG missing required chunk(s) (IHDR/IDAT/IEND): {path}")
    if width < 1920 or height < 1080:
        raise AssertionError(f"PNG resolution below 1920x1080: {width}x{height} ({path})")
    if abs((width / height) - (16.0 / 9.0)) > 0.01:
        raise AssertionError(f"PNG aspect ratio is not 16:9: {width}x{height} ({width / height:.4f}) ({path})")

    pixel_std = 0.0
    try:
        from PIL import Image  # type: ignore

        with Image.open(path) as img:
            rgb = img.convert("RGB")
            sample = rgb.resize((320, 180))
            raw = list(sample.getdata())
            flat = [ch for px in raw for ch in px]
            mean = sum(flat) / len(flat)
            var = sum((v - mean) ** 2 for v in flat) / len(flat)
            pixel_std = math.sqrt(var)
    except ImportError:
        decompressed = zlib.decompress(b"".join(idat_chunks))
        step = max(1, len(decompressed) // 8192)
        sample_bytes = decompressed[::step]
        mean = sum(sample_bytes) / len(sample_bytes)
        var = sum((v - mean) ** 2 for v in sample_bytes) / len(sample_bytes)
        pixel_std = math.sqrt(var)

    if pixel_std <= 5.0:
        raise AssertionError(f"PNG appears blank/low-variance (std={pixel_std:.2f}): {path}")

    return width, height, len(data), pixel_std


def load_diagram_module(repo_root: pathlib.Path, assert_ok):
    """Load assets/reverse_cone_concepts/generate_diagrams.py via importlib.util for shared constants."""
    mod_path = repo_root / "assets" / "reverse_cone_concepts" / "generate_diagrams.py"
    assert_ok(mod_path.is_file(), f"Missing diagram generator: {mod_path}")
    if not mod_path.is_file():
        return None
    spec = importlib.util.spec_from_file_location("reverse_cone_generate_diagrams", mod_path)
    assert_ok(spec is not None and spec.loader is not None, f"Could not create module spec for {mod_path}")
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    required_attrs = (
        "FIG_W_PX",
        "FIG_H_PX",
        "SIDE_AX_BOX",
        "SIDE_XLIM",
        "SIDE_YLIM",
        "TOP_AX_BOX",
        "TOP_XLIM",
        "TOP_YLIM",
        "CABLE_ANCHORS",
        "PIER_HALF_W",
        "ASTROLABE_CENTER_Y",
        "ASTROLABE_OUTER_R",
        "ASTROLABE_INNER_R",
        "SPIRE_MAST_R",
        "core_r",
        "ROUTE_CONTRACT",
        "LAUNCH_ORIGINS",
    )
    missing = [a for a in required_attrs if not hasattr(mod, a)]
    assert_ok(not missing, f"generate_diagrams.py missing shared constant(s): {missing}")
    if missing:
        return None
    assert_ok(mod.ROUTE_CONTRACT == ROUTE_CONTRACT, "Generator route contract mismatch")
    assert_ok(tuple(mod.LAUNCH_ORIGINS) == LAUNCH_ORIGINS, "Generator launch origin mismatch")
    assert_ok(tuple(t["boost"] for t in mod.TIERS) == ARC_BOOSTS, "Generator tier boost mismatch")
    # Cross-check shared geometry constants against authoritative verifier constants
    assert_ok(mod.PIER_HALF_W == 4.0, f"PIER_HALF_W={mod.PIER_HALF_W} != 4.0 (8×8 water piers)")
    assert_ok(
        mod.ASTROLABE_INNER_R == ASTROLABE_CROWN_INNER_R,
        f"ASTROLABE_INNER_R={mod.ASTROLABE_INNER_R} != {ASTROLABE_CROWN_INNER_R}",
    )
    assert_ok(
        mod.ASTROLABE_OUTER_R == ASTROLABE_CROWN_OUTER_R,
        f"ASTROLABE_OUTER_R={mod.ASTROLABE_OUTER_R} != {ASTROLABE_CROWN_OUTER_R}",
    )
    assert_ok(
        mod.ASTROLABE_CENTER_Y == ASTROLABE_CROWN_CENTER_Y,
        f"ASTROLABE_CENTER_Y={mod.ASTROLABE_CENTER_Y} != {ASTROLABE_CROWN_CENTER_Y}",
    )
    assert_ok(
        list(mod.CABLE_ANCHORS) == [(2, 136.0), (3, 238.0), (4, 384.0), (5, 515.0)],
        f"CABLE_ANCHORS={mod.CABLE_ANCHORS} != [(2, 136.0), (3, 238.0), (4, 384.0), (5, 515.0)]",
    )
    return mod


def check_diagram_features(
    repo_root: pathlib.Path, side_png: pathlib.Path, top_png: pathlib.Path, assert_ok
) -> None:
    """Verify T2-T5 stay cables, R=112 inner Astrolabe ring, and flush 28x28 aprons using shared diagram constants."""
    try:
        from PIL import Image  # type: ignore
    except ImportError:
        assert_ok(False, "PIL/Pillow required to verify actual diagrams")
        return

    gd = load_diagram_module(repo_root, assert_ok)
    if gd is None:
        return

    fig_w = float(gd.FIG_W_PX)
    fig_h = float(gd.FIG_H_PX)
    sx0, sy0, sw, sh = gd.SIDE_AX_BOX
    s_xmin, s_xmax = gd.SIDE_XLIM
    s_ymin, s_ymax = gd.SIDE_YLIM

    def side_px(data_x: float, data_y: float) -> tuple[int, int]:
        px = fig_w * (sx0 + sw * (data_x - s_xmin) / (s_xmax - s_xmin))
        py = fig_h * (1.0 - (sy0 + sh * (data_y - s_ymin) / (s_ymax - s_ymin)))
        return int(round(px)), int(round(py))

    route_colors=["#FB923C","#38BDF8","#4ADE80","#2DD4BF","#FDE047"]
    def near_color(img, px,py, color, radius=3):
        return any(rgb_dist(img.getpixel((px+dx,py+dy)),color)<32 for dx in range(-radius,radius+1) for dy in range(-radius,radius+1))
    root_hits=0
    curve_hits=0
    cable_hits: list[str] = []
    with Image.open(side_png) as img:
        rgb = img.convert("RGB")
        for i,t in enumerate(TIERS):
            target_r=t["radius"]-ROUTE_CONTRACT["S_RADIUS_INSET"]
            target_y=t["y"]+ROUTE_CONTRACT["ROOT_TARGET_Y_OFFSET"]
            color=hex_to_rgb(route_colors[i])
            if near_color(rgb,*side_px(target_r,target_y),color,radius=2):
                root_hits+=1
            # Actual rendered curve should pass multiple independent positions,
            # not merely have a labeled endpoint.
            n=0
            for u in (.13,.29,.53,.67,.84):
                rr=(1-u)*ROUTE_CONTRACT["DEPARTURE_R"]+u*target_r
                yy=(1-u)*gd.LAUNCH_Y+u*target_y+4*t["arc_boost"]*u*(1-u)
                n+=near_color(rgb,*side_px(rr,yy),color)
            if n>=3: curve_hits+=1
        assert_ok(root_hits==5 and curve_hits==5,
                  f"Side profile actual S endpoints {root_hits}/5 or safe route traces {curve_hits}/5 missing")
        for idx_t, y_anchor in gd.CABLE_ANCHORS:
            t = TIERS[idx_t - 1]
            x_a = float(gd.SPIRE_MAST_R) if y_anchor > 404 else float(gd.core_r(y_anchor))
            found_sides = 0
            for side in (-1, 1):
                bright_pts = 0
                for k in range(15, 86, 5):
                    frac = k / 100.0
                    dx = side * (x_a + (t["radius"] - x_a) * frac)
                    dy = y_anchor + (t["y"] - y_anchor) * frac
                    px, py = side_px(dx, dy)
                    is_bright = False
                    for ox in range(-2, 3):
                        for oy in range(-2, 3):
                            r, g, b = rgb.getpixel((px + ox, py + oy))
                            if r >= 185 and g >= 195 and b >= 205:
                                is_bright = True
                                break
                        if is_bright:
                            break
                    if is_bright:
                        bright_pts += 1
                if bright_pts >= 4:
                    found_sides += 1
            assert_ok(
                found_sides == 2,
                f"Side profile T{idx_t} dashed tension stay cables not clearly visible on both sides (found={found_sides}/2)",
            )
            cable_hits.append(f"T{idx_t}={found_sides}/2")

        # Verify Astrolabe inner gimbal ring R=112 centered at (0, 586)
        inner_hits = 0
        sample_angles = (0, 90, 180, 270, 50, 130, 230, 310)
        for deg in sample_angles:
            rad = math.radians(deg)
            rx = gd.ASTROLABE_INNER_R * math.cos(rad)
            ry = gd.ASTROLABE_CENTER_Y + gd.ASTROLABE_INNER_R * math.sin(rad)
            px, py = side_px(rx, ry)
            hit = False
            for ox in range(-2, 3):
                for oy in range(-2, 3):
                    r, g, b = rgb.getpixel((px + ox, py + oy))
                    if r >= 190 and g >= 130 and b <= 80:
                        hit = True
                        break
                if hit:
                    break
            if hit:
                inner_hits += 1
        assert_ok(
            inner_hits >= 6,
            f"Side profile Astrolabe inner gimbal ring R=112 not clearly detected (hits={inner_hits}/{len(sample_angles)})",
        )

    tx0, ty0, tw, th = gd.TOP_AX_BOX
    t_xmin, t_xmax = gd.TOP_XLIM
    t_ymin, t_ymax = gd.TOP_YLIM
    ax_w_px = fig_w * tw
    ax_h_px = fig_h * th
    sq_px = min(ax_w_px, ax_h_px)
    ax_x0 = fig_w * tx0 + (ax_w_px - sq_px) / 2.0
    ax_y_bot = fig_h * (1.0 - ty0) - (ax_h_px - sq_px) / 2.0

    def top_px(data_x: float, data_y: float) -> tuple[int, int]:
        px = ax_x0 + sq_px * (data_x - t_xmin) / (t_xmax - t_xmin)
        py = ax_y_bot - sq_px * (data_y - t_ymin) / (t_ymax - t_ymin)
        return int(round(px)), int(round(py))

    apron_centers = [(305, 0), (0, 305), (-305, 0), (0, -305)]
    apron_ok = 0
    sector_hits=0
    with Image.open(top_png) as img:
        rgb = img.convert("RGB")
        # Verify the cyan wedge actually exists on each lane in the PNG
        # while adjacent bracing-sector face remains the tier's primary color.
        for lane in (0,90,180,270):
            inside=math.radians(lane+8)
            outside=math.radians(lane+30)
            p_in=rgb.getpixel(top_px(280*math.cos(inside),280*math.sin(inside)))
            p_out=rgb.getpixel(top_px(280*math.cos(outside),280*math.sin(outside)))
            if rgb_dist(p_in,(196,224,230))<20 and rgb_dist(p_out,(240,236,225))<20:
                sector_hits+=1
        assert_ok(sector_hits==4, f"Top diagram actual reservation wedges {sector_hits}/4 missing")
        for cx, cy in apron_centers:
            cyan_hits = 0
            for ox in (-9, -6, 6, 9):
                for oy in (-9, -6, 6, 9):
                    px, py = top_px(cx + ox, cy + oy)
                    r, g, b = rgb.getpixel((px, py))
                    if b >= 90 and b > r + 40:
                        cyan_hits += 1
            if cyan_hits >= 8:
                apron_ok += 1
    assert_ok(
        apron_ok == 4,
        f"Top-down 28x28 flush landing aprons missing inside R=319 (detected={apron_ok}/4)",
    )
    print(
        f"[PASS] Diagram features: stay cables [{', '.join(cable_hits)}], "
        f"inner Astrolabe R=112={inner_hits}/{len(sample_angles)}, flush 28x28 aprons={apron_ok}/4, S roots & curves={root_hits}/{curve_hits}, wedges={sector_hits}/4"
    )


def main() -> int:
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    spec_path = repo_root / "tools" / "design" / "reverse_cone_tower_spec.md"
    failures: list[str] = []

    def assert_ok(cond: bool, msg: str) -> None:
        if not cond:
            failures.append(msg)

    assert_ok(spec_path.is_file() and spec_path.stat().st_size > 2000, f"Spec missing or too small: {spec_path}")
    spec_rgb_p, spec_rgb_a, ang_lo, ang_hi, traj_rows, face_stack_rows, coord_rows = parse_and_crosscheck_spec(spec_path, assert_ok)
    print(f"[PASS] Spec cross-check: parsed §1.1, §2.1, §2.3, §3, §4.2 (sub-cols), §4.3, §5.1 (angle_band={ang_lo}–{ang_hi}°)")

    radii = [t["radius"] for t in TIERS]
    expected_radii = [round(BASE_RADIUS_T1 * (GROWTH_FACTOR ** i)) for i in range(len(TIERS))]
    assert_ok(radii == expected_radii, f"Radii mismatch: {radii} != {expected_radii}")
    assert_ok(all(radii[i] < radii[i + 1] for i in range(4)), f"Radii not strictly monotone: {radii}")

    ratios = [radii[i] / radii[i - 1] for i in range(1, 5)]
    mean_ratio = sum(ratios) / len(ratios)
    assert_ok(1.35 <= mean_ratio <= 1.45, f"Mean ratio {mean_ratio:.4f} outside [1.35, 1.45]")
    for idx, r in enumerate(ratios, start=2):
        assert_ok(1.34 <= r <= 1.46, f"Step ratio T{idx}/T{idx-1}={r:.4f} outside [1.34, 1.46]")

    areas = [math.pi * r * r for r in radii]
    assert_ok(all(areas[i] < areas[i + 1] for i in range(4)), "Areas not strictly increasing")
    ys = [t["y"] for t in TIERS]
    assert_ok(all(ys[i] < ys[i + 1] for i in range(4)) and ys[-1] < ASTROLABE_CROWN_Y, "Elevations invalid")

    print(
        f"[PASS] Progression: radii={radii}, ratios={[round(r, 4) for r in ratios]}, "
        f"mean={mean_ratio:.4f}, areas={[round(a) for a in areas]}"
    )

    base_inner = BASE_RING_RADIUS - BASE_HALF_WIDTH
    corridor = base_inner - radii[-1]
    assert_ok(BASE_RING_RADIUS == 640.0, f"Unexpected BASE_RING_RADIUS={BASE_RING_RADIUS}")
    assert_ok(base_inner == 540.0, f"Unexpected base inner edge={base_inner}")
    assert_ok(corridor >= 200.0, f"Corridor {corridor} < 200 studs")

    # Four symmetric lanes are checked explicitly. Concavity makes the full
    # overlap interval maximum analytic; origin extremes cover continuous bounds.
    rc = ROUTE_CONTRACT
    half = rc["ACTOR_HORIZONTAL_HALF"]
    vhalf = rc["ACTOR_VERTICAL_HALF"]
    sector = rc["EXCLUSION_HALF_ANGLE"]
    arc_summaries = []
    max_angle = 0.0
    for i, tier in enumerate(TIERS):
        tid = tier["id"]
        deck_r, deck_y = float(tier["radius"]), float(tier["y"])
        rt, yt = deck_r - rc["S_RADIUS_INSET"], deck_y + rc["ROOT_TARGET_Y_OFFSET"]
        r0, t0 = LAUNCH_ORIGINS[i]
        boost = float(tier["arc_boost"])
        nominal_y = (rc["ORIGIN_Y_MIN"] + rc["ORIGIN_Y_MAX"]) / 2
        depart=rc["DEPARTURE_R"]
        d1=math.hypot(r0-depart,t0)
        d2=math.hypot(depart-rt,yt-nominal_y)
        dist=d1+d2
        dur=clamp(d1/250,.25,.6)+clamp(d2/250,1,2.9)
        assert_ok(depart+half<BASE_RING_RADIUS-BASE_HALF_WIDTH and depart-half>radii[-1],
                  "Departure waypoint must be outside both base and tower")
        assert_ok(rc["ORIGIN_Y_MIN"]-vhalf>=HUB_HEIGHT_Y+1,
                  "Level departure clips base deck or pad top")

        def height(u, y0):
            return (1-u)*y0 + u*yt + 4*boost*u*(1-u)
        def vertex(y0):
            return clamp(.5+(yt-y0)/(8*boost),0,1)

        apex = height(vertex(nominal_y), nominal_y)
        apex_extra = apex - max(nominal_y, yt)
        tier_min_clr = None
        crit_info = None
        # Bound each actor box corner in local radial/tangential coordinates
        # (a rotation maps local x/z to all four world cardinal lanes).
        for lane in (0,90,180,270):
            angle = math.radians(lane)
            cs,sn = math.cos(angle), math.sin(angle)
            for rstart in (r0-rc["ORIGIN_RADIAL_HALF"],r0+rc["ORIGIN_RADIAL_HALF"]):
                for tstart in (t0-rc["ORIGIN_TANGENTIAL_HALF"],t0+rc["ORIGIN_TANGENTIAL_HALF"]):
                    for ystart in (rc["ORIGIN_Y_MIN"],rc["ORIGIN_Y_MAX"]):
                        v=vertex(ystart)
                        actual_extra=height(v,ystart)-max(ystart,yt)
                        if i==0:
                            assert_ok(yt-ystart+4*boost <= 0, f"{tid} must descend monotonically")
                        else:
                            required=(0,4,30,30,35)[i]
                            assert_ok(actual_extra >= required,f"{tid} apex extra {actual_extra:.2f} < {required}")
                        # Angle of each swept box corner is bounded by the
                        # angular extremes at either end of its line segment.
                        for r,t in ((rstart,tstart),(depart,0),(rt,0), (deck_r-28,14),(deck_r,-14),(deck_r-28,-14),(deck_r,14)):
                            for dx in (-half,half):
                                for dz in (-half,half):
                                    x,z=r+dx,t+dz
                                    wx,wz=x*cs-z*sn,x*sn+z*cs
                                    actual=(math.degrees(math.atan2(wz,wx))-lane+180)%360-180
                                    max_angle=max(max_angle,abs(actual))
                                    assert_ok(abs(actual)<sector, f"{tid} lane {lane} {actual:.2f}° exits reserved sector")
                                    assert_ok(math.hypot(wx,wz)>rc["EXCLUSION_RADIUS_MIN"], f"{tid} lane {lane} enters excluded core radius")
                        # A horizontal overlap is possible only once the
                        # radial projection reaches slab radius + body extent.
                        for high in TIERS[i+1:]:
                            rh=float(high["radius"])
                            first=clamp((depart-rh-half)/(depart-rt),0,1)
                            u=clamp(v,first,1)
                            y_arc=height(u,ystart)
                            underside=float(high["y"])-float(high["slab_thick"])-MIN_FACE_GAP
                            headroom=underside-y_arc-vhalf
                            assert_ok(headroom>=rc["FLIGHT_CLEARANCE_MIN"],f"{tid}/{high['id']} lane {lane} swept clearance {headroom:.2f} < 8")
                            if tier_min_clr is None or headroom<tier_min_clr:
                                tier_min_clr=headroom
                                crit_info=(high["id"],rh,y_arc,underside)
                        entry=clamp((depart-deck_r-half)/(depart-rt),0,1)
                        assert_ok(min(height(entry,ystart),yt)-vhalf>=deck_y,
                                  f"{tid} lane {lane} actor clips its own slab")
                        for low in TIERS[:i]:
                            assert_ok(rt-half>float(low["radius"]),f"{tid} lane {lane} actor crosses lower deck")
                        # Crown rings occupy radius <=154 and Y>=432;
                        # no path may occupy both those bounds.
                        assert_ok(rt-half>154 or height(v,ystart)+vhalf<432,
                                  f"{tid} lane {lane} path overlaps crown envelope")
        # Full landing prism, including conservative box corner expansion.
        for high in TIERS[i+1:]:
            upper=float(high["y"])-float(high["slab_thick"])-MIN_FACE_GAP
            assert_ok(upper-deck_y>=rc["APRON_HEADROOM_MIN"],
                      f"{tid}/{high['id']} apron headroom below 24")
        assert_ok(deck_r-28>36, f"{tid} apron overlaps core")
        assert_ok(deck_r-28>154 or deck_y+rc["APRON_HEADROOM_MIN"]<432,
                  f"{tid} apron overlaps crown exception")
        assert_ok(math.hypot(rt+half,half)<deck_r, f"{tid} S actor footprint not inside deck")
        assert_ok(rt-2-half>deck_r-28, f"{tid} return actor footprint not inside apron")
        assert_ok(1.25<=dur<=3.5,f"{tid} two-segment duration outside clamps")

        assert_ok(tid in traj_rows, f"Spec §2.3 missing row for {tid}")
        if tid in traj_rows:
            tr = traj_rows[tid]
            assert_ok(abs(tr["target_r"] - rt) <= 0.1, f"Spec §2.3 {tid} target_r={tr['target_r']} != {rt}")
            assert_ok(abs(tr["target_y"] - yt) <= 0.1, f"Spec §2.3 {tid} target_y={tr['target_y']} != {yt}")
            assert_ok(abs(tr["boost"] - boost) <= 0.1, f"Spec §2.3 {tid} boost={tr['boost']} != {boost}")
            assert_ok(abs(tr["dist"] - round(dist, 1)) <= 0.15, f"Spec §2.3 {tid} dist={tr['dist']} != {dist:.1f}")
            assert_ok(abs(tr["dur"] - round(dur, 2)) <= 0.015, f"Spec §2.3 {tid} dur={tr['dur']} != {dur:.2f}")
            assert_ok(abs(tr["apex"] - round(apex, 1)) <= 0.15, f"Spec §2.3 {tid} apex={tr['apex']} != {apex:.1f}")
            assert_ok(abs(tr["apex_extra"] - round(apex_extra, 1)) <= 0.15, f"Spec §2.3 {tid} apex_extra={tr['apex_extra']} != {apex_extra:.1f}")
            if tier_min_clr is None:
                assert_ok(tr["crit_tid"] is None and tr["crit_r"] is None, f"Spec §2.3 {tid} expected None critical rim, got {tr['crit_tid']} ({tr['crit_r']})")
                assert_ok(tr["y_arc_rim"] is None, f"Spec §2.3 {tid} expected '—' Y_arc at rim, got {tr['y_arc_rim']}")
                assert_ok(tr["underside_rim"] is None, f"Spec §2.3 {tid} expected '—' Underside Y, got {tr['underside_rim']}")
                assert_ok(tr["headroom"] is None, f"Spec §2.3 {tid} expected Unobstructed, got {tr['headroom']}")
            else:
                exp_ctid, exp_cr, exp_yarc, exp_under = crit_info
                assert_ok(tr["crit_tid"] == exp_ctid, f"Spec §2.3 {tid} crit_tid={tr['crit_tid']} != {exp_ctid}")
                assert_ok(tr["crit_r"] is not None and abs(tr["crit_r"] - exp_cr) <= 0.1, f"Spec §2.3 {tid} crit_r={tr['crit_r']} != {exp_cr}")
                assert_ok(tr["y_arc_rim"] is not None and abs(tr["y_arc_rim"] - round(exp_yarc, 1)) <= 0.15, f"Spec §2.3 {tid} y_arc_rim={tr['y_arc_rim']} != {exp_yarc:.1f}")
                assert_ok(tr["underside_rim"] is not None and abs(tr["underside_rim"] - round(exp_under, 1)) <= 0.15, f"Spec §2.3 {tid} underside_rim={tr['underside_rim']} != {exp_under:.1f}")
                assert_ok(
                    tr["headroom"] is not None and abs(tr["headroom"] - round(tier_min_clr, 1)) <= 0.15,
                    f"Spec §2.3 {tid} headroom={tr['headroom']} != {tier_min_clr:.1f}",
                )

        clr_str = "unobstructed" if tier_min_clr is None else f"+{tier_min_clr:.1f}"
        arc_summaries.append(f"{tid}(h={boost:.0f},dur={dur:.2f}s,apex={apex:.1f},extra=+{apex_extra:.1f},clr={clr_str})")

    # Check every allocated member center and conservative thickness at the
    # first possible radius of sector intrusion. This is a design constraint,
    # not a claim generated runtime supports were inspected.
    for tier in TIERS:
        for family in ("struts","corbels","cables"):
            count=int(tier[family])
            assert_ok(count%4==0,f"{tier['id']} {family} not fourfold")
            per=count//4
            for lane in (0,90,180,270):
                for k in range(per):
                    theta=45 if per==1 else rc["SUPPORT_CENTER_MIN"]+(rc["SUPPORT_CENTER_MAX"]-rc["SUPPORT_CENTER_MIN"])*k/(per-1)
                    width=rc["SUPPORT_HORIZONTAL_HALF"]
                    # A center at r<54 can protrude only if r>=54-width.
                    delta=math.degrees(math.asin(width/(rc["EXCLUSION_RADIUS_MIN"]-width)))
                    assert_ok(theta-delta>sector and theta+delta<90-sector,
                              f"{tier['id']} {family} quadrant {lane} touches protected sector")
    print(f"[PASS] Level departure clears base; four-lane swept geometry: body/apron max angle {max_angle:.2f}° < {sector}°, all support volume bounds outside sectors; landing headroom ≥24")
    print(f"[PASS] Corridor={corridor:.0f} studs (>=200); arcs: " + ", ".join(arc_summaries))

    names = [t["theme"] for t in TIERS]
    primaries = [t["primary"] for t in TIERS]
    accents = [t["accent"] for t in TIERS]
    secondaries = [t["secondary"] for t in TIERS]
    assert_ok(len(set(names)) == 5, "Theme names not unique")
    assert_ok(len(set(primaries)) == 5, "Primary hex colors not unique")
    assert_ok(len(set(accents)) == 5, "Accent hex colors not unique")
    assert_ok(len(set(secondaries)) == 5, "Secondary/Trim hex colors not unique")

    min_p_dist = min(
        rgb_dist(hex_to_rgb(primaries[i]), hex_to_rgb(primaries[j]))
        for i in range(5)
        for j in range(i + 1, 5)
    )
    min_a_dist = min(
        rgb_dist(hex_to_rgb(accents[i]), hex_to_rgb(accents[j]))
        for i in range(5)
        for j in range(i + 1, 5)
    )
    min_s_dist = min(
        rgb_dist(hex_to_rgb(secondaries[i]), hex_to_rgb(secondaries[j]))
        for i in range(5)
        for j in range(i + 1, 5)
    )
    assert_ok(min_p_dist >= MIN_RGB_DIST, f"Primary min RGB dist {min_p_dist:.1f} < {MIN_RGB_DIST}")
    assert_ok(min_a_dist >= MIN_RGB_DIST, f"Accent min RGB dist {min_a_dist:.1f} < {MIN_RGB_DIST}")
    assert_ok(abs(round(min_p_dist, 1) - spec_rgb_p) <= 0.1, f"Spec primary RGB dist {spec_rgb_p} != measured {min_p_dist:.1f}")
    assert_ok(abs(round(min_a_dist, 1) - spec_rgb_a) <= 0.1, f"Spec accent RGB dist {spec_rgb_a} != measured {min_a_dist:.1f}")
    print(
        f"[PASS] Themes: 5 unique (P/A/S); min primary RGB dist={min_p_dist:.1f} (spec={spec_rgb_p:.1f}), "
        f"min accent RGB dist={min_a_dist:.1f} (spec={spec_rgb_a:.1f}), "
        f"min secondary RGB dist={min_s_dist:.1f}"
    )

    total_core_bays = sum(t["core_bays"] for t in TIERS) + 4
    total_struct = FOUNDATION_STRUCTURAL + sum(t["structural_parts"] for t in TIERS)
    total_theme = FOUNDATION_THEME + sum(t["theme_parts"] for t in TIERS)
    total_parts = FOUNDATION_BUDGET + sum(t["part_budget"] for t in TIERS)
    assert_ok(total_struct + total_theme == total_parts, "Structural + Theme parts != Total parts")
    assert_ok(total_core_bays > 0, "Truss core bays must be > 0")
    assert_ok(total_parts <= PART_BUDGET_CAP, f"Total parts {total_parts} > cap {PART_BUDGET_CAP}")

    strut_angles = []
    min_observed_gap = float("inf")
    for i, t in enumerate(TIERS):
        tid = t["id"]
        inlay_top_y = t["y"] + MIN_FACE_GAP
        slab_top_y = t["y"]
        slab_bot_y = t["y"] - t["slab_thick"]
        collar_bot_y = slab_bot_y - MIN_FACE_GAP
        top_gap = inlay_top_y - slab_top_y
        bot_gap = slab_bot_y - collar_bot_y
        min_observed_gap = min(min_observed_gap, top_gap, bot_gap)
        assert_ok(top_gap >= 0.06 - 1e-9, f"{tid} inlay/slab gap {top_gap:.4f} < 0.06 studs")
        assert_ok(bot_gap >= 0.06 - 1e-9, f"{tid} slab/collar gap {bot_gap:.4f} < 0.06 studs")
        assert_ok(slab_top_y - slab_bot_y >= 14.0, f"{tid} slab thickness < 14 studs")

        assert_ok(tid in face_stack_rows, f"Spec §4.3 missing face-stack row for {tid}")
        if tid in face_stack_rows:
            fs = face_stack_rows[tid]
            assert_ok(abs(fs["inlay_top"] - inlay_top_y) <= 1e-3, f"Spec §4.3 {tid} inlay_top={fs['inlay_top']} != {inlay_top_y:.2f}")
            assert_ok(abs(fs["slab_top"] - slab_top_y) <= 1e-3, f"Spec §4.3 {tid} slab_top={fs['slab_top']} != {slab_top_y:.2f}")
            assert_ok(abs(fs["slab_bot"] - slab_bot_y) <= 1e-3, f"Spec §4.3 {tid} slab_bot={fs['slab_bot']} != {slab_bot_y:.2f}")
            assert_ok(abs(fs["collar_bot"] - collar_bot_y) <= 1e-3, f"Spec §4.3 {tid} collar_bot={fs['collar_bot']} != {collar_bot_y:.2f}")
            assert_ok(abs(fs["top_gap"] - top_gap) <= 1e-3, f"Spec §4.3 {tid} top_gap={fs['top_gap']} != {top_gap:.2f}")
            assert_ok(abs(fs["bot_gap"] - bot_gap) <= 1e-3, f"Spec §4.3 {tid} bot_gap={fs['bot_gap']} != {bot_gap:.2f}")

        if i > 0:
            prev = TIERS[i - 1]
            assert_ok(t["struts"] > 0 and t["corbels"] > 0 and t["cables"] > 0, f"{tid} missing overhang bracing")
            dx = 0.88 * t["radius"] - 0.65 * prev["radius"]
            dy = (t["y"] - t["slab_thick"]) - prev["y"]
            ang_deg = math.degrees(math.atan2(dy, dx))
            strut_angles.append(f"{tid}={ang_deg:.1f}°")
            assert_ok(
                ang_lo <= ang_deg <= ang_hi,
                f"{tid} strut angle {ang_deg:.2f}° outside spec band [{ang_lo}°, {ang_hi}°]",
            )

    total_cable_pairs = sum(t['cables'] for t in TIERS)
    print(
        f"[PASS] Structure: T2-T5 braced (struts={sum(t['struts'] for t in TIERS)}, "
        f"corbels={sum(t['corbels'] for t in TIERS) + 8}, cables={total_cable_pairs} pairs ({total_cable_pairs * 2} total)), "
        f"angles=[{', '.join(strut_angles)}], core_bays={total_core_bays}, "
        f"min_gap={min_observed_gap:.2f} studs, parts={total_struct}+{total_theme}={total_parts}/{PART_BUDGET_CAP}"
    )

    coord_summaries = []
    for t in TIERS:
        tid = t["id"]
        rt = float(t["radius"])
        yt = float(t["y"])
        core_at_y = 36.0 - (8.0 * min(max(yt, 0.0), 404.0) / 404.0)
        assert_ok(tid in coord_rows, f"Spec §5.1 missing row for {tid}")
        if tid in coord_rows:
            c = coord_rows[tid]
            sr, sy, sth = c["s"]
            a0, a1 = c["apron"]
            rr, ry, rth = c["return_pad"]
            er, ey, eth = c["e"]
            gr, gy, gth = c["policy_goal"]
            assert_ok(c["deck_r"] == rt, f"Spec §5.1 {tid} deck_r={c['deck_r']} != {rt}")
            assert_ok(c["deck_y"] == yt, f"Spec §5.1 {tid} deck_y={c['deck_y']} != {yt}")
            assert_ok(sr == rt - 14.0 and sy == yt and sth == 0.0, f"Spec §5.1 {tid} S={c['s']} != ({rt-14:.0f}, {yt:.0f}, 0°)")
            assert_ok(a0 == int(rt - 28) and a1 == int(rt) and (a1 - a0) == 28, f"Spec §5.1 {tid} apron={c['apron']} != ({int(rt-28)}, {int(rt)})")
            assert_ok(rr == rt - 16.0 and ry == yt + 1.0 and rth == 0.0, f"Spec §5.1 {tid} returnPadPos={c['return_pad']} != ({rt-16:.0f}, {yt+1:.0f}, 0°)")
            assert_ok(core_at_y < er < rt, f"Spec §5.1 {tid} E radius={er} not strictly between core({core_at_y:.1f}) and rim({rt})")
            assert_ok(ey == yt and eth == 180.0, f"Spec §5.1 {tid} E={c['e']} expected Y={yt:.0f}, θ=180°")
            assert_ok(gr == er and gy == yt + 3.0 and gth == 180.0, f"Spec §5.1 {tid} policyGoal={c['policy_goal']} != ({er:.0f}, {yt+3:.0f}, 180°)")
            assert_ok(c["se_dist"] == int(sr + er), f"Spec §5.1 {tid} S↔E dist={c['se_dist']} != {int(sr+er)}")
            coord_summaries.append(f"{tid}(S={sr:.0f},E={er:.0f},ret={rr:.0f},goalY={gy:.0f})")
    print("[PASS] §5.1 Coords: " + ", ".join(coord_summaries))

    pngs = [
        repo_root / "assets" / "reverse_cone_concepts" / "reverse_cone_side_profile.png",
        repo_root / "assets" / "reverse_cone_concepts" / "reverse_cone_top_down.png",
    ]
    png_info = []
    for p in pngs:
        try:
            w, h, nbytes, pstd = check_png(p)
            png_info.append(f"{p.name}={w}x{h} ({nbytes} bytes, std={pstd:.1f})")
        except AssertionError as exc:
            failures.append(str(exc))
    if not any("PNG" in f for f in failures):
        print("[PASS] PNGs: " + ", ".join(png_info))
        check_diagram_features(repo_root, pngs[0], pngs[1], assert_ok)

    if failures:
        print("\nFAILURES:", file=sys.stderr)
        for f in failures:
            print(f"  - {f}", file=sys.stderr)
        return 1

    print("[PASS] ALL REVERSE-CONE TOWER CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
