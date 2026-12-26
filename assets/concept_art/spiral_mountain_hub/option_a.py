"""Option A — Sunlit Sky-Terrace Amphitheater Mountain (Round 3, from scratch).

Blender 3.4 & 5.x compatible headless generator producing:
  - option_a_hero.jpg       (640x360 progressive RGB JPEG, <= 35,000 B)
  - option_a_evolution.jpg  (640x360 2x2 grid: EARLY, MID, LATE, ASCENDED)

Usage:
  blender --background --python option_a.py
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import tempfile

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector
import numpy as np
from PIL import Image, ImageDraw, ImageFont


# ---------------------------------------------------------------------------
# Paths & constants
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_HERO = os.path.join(SCRIPT_DIR, "option_a_hero.jpg")
OUT_EVO = os.path.join(SCRIPT_DIR, "option_a_evolution.jpg")

STAGES = ("EARLY", "MID", "LATE", "ASCENDED")
SKY_PORTAL_POS = Vector((13.0, -0.5, 8.0))  # FAR-EAST (+X)
HERO_SIZE = (640, 360)
QUAD_SIZE = (320, 180)
HERO_SAMPLES = 64
EVO_SAMPLES = 40
MAX_JPEG_BYTES = 35000


# ---------------------------------------------------------------------------
# Portable Blender 3.4 / 5.x helpers
# ---------------------------------------------------------------------------
def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_bsdf_input(bsdf, names, value) -> None:
    if isinstance(names, str):
        names = (names,)
    for n in names:
        sock = bsdf.inputs.get(n)
        if sock is not None:
            sock.default_value = value
            return


def make_material(
    name: str,
    color=(0.8, 0.8, 0.8),
    roughness: float = 0.55,
    metallic: float = 0.0,
    emission=None,
    emission_strength: float = 0.0,
    specular: float = 0.45,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf_input(bsdf, "Base Color", (*color, 1.0))
    set_bsdf_input(bsdf, "Roughness", roughness)
    set_bsdf_input(bsdf, "Metallic", metallic)
    set_bsdf_input(bsdf, ("Specular IOR Level", "Specular"), specular)
    if emission is not None and emission_strength > 0.0:
        set_bsdf_input(bsdf, ("Emission Color", "Emission"), (*emission, 1.0))
        set_bsdf_input(bsdf, "Emission Strength", emission_strength)
    return mat


def make_collection(name: str, parent=None) -> bpy.types.Collection:
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def finish_bmesh(
    bm: bmesh.types.BMesh,
    name: str,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    smooth: bool = False,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = smooth
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def add_cylinder(
    bm: bmesh.types.BMesh,
    center: Vector,
    r_bottom: float,
    r_top: float,
    height: float,
    segments: int = 16,
    rot: Euler | None = None,
    cap_ends: bool = True,
) -> None:
    mat = Matrix.Translation(center)
    if rot is not None:
        mat = mat @ rot.to_matrix().to_4x4()
    bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segments,
        radius1=r_bottom,
        radius2=r_top,
        depth=height,
        matrix=mat,
    )


def add_box(
    bm: bmesh.types.BMesh,
    center: Vector,
    size: tuple[float, float, float],
    rot: Euler | None = None,
) -> None:
    sx, sy, sz = size
    mat = Matrix.Translation(center)
    if rot is not None:
        mat = mat @ rot.to_matrix().to_4x4()
    mat = mat @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def add_torus(
    bm: bmesh.types.BMesh,
    center: Vector,
    major_r: float,
    minor_r: float,
    major_seg: int = 32,
    minor_seg: int = 10,
    rot: Euler | None = None,
    arc: float = math.tau,
) -> None:
    xform = Matrix.Translation(center)
    if rot is not None:
        xform = xform @ rot.to_matrix().to_4x4()
    closed = abs(arc - math.tau) < 1e-4
    n_rings = major_seg if closed else major_seg + 1
    rings = []
    for i in range(n_rings):
        u = (i / major_seg) * arc
        cu, su = math.cos(u), math.sin(u)
        ring = []
        for j in range(minor_seg):
            v = (j / minor_seg) * math.tau
            cv, sv = math.cos(v), math.sin(v)
            r = major_r + minor_r * cv
            p = Vector((r * cu, r * su, minor_r * sv))
            ring.append(bm.verts.new(xform @ p))
        rings.append(ring)
    seg_count = major_seg if closed else major_seg
    for i in range(seg_count):
        r0 = rings[i]
        r1 = rings[(i + 1) % n_rings]
        for j in range(minor_seg):
            j1 = (j + 1) % minor_seg
            bm.faces.new((r0[j], r1[j], r1[j1], r0[j1]))
    if not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])


def add_lathe_rock(
    bm: bmesh.types.BMesh,
    profile: list[tuple[float, float]],
    segments: int,
    rng: random.Random,
    noise_amp: float = 0.08,
    cap_top: bool = True,
    cap_bottom: bool = True,
    phase: float = 0.0,
) -> None:
    rings = []
    for rz, z in profile:
        ring = []
        for i in range(segments):
            ang = (i / segments) * math.tau
            n = (
                math.sin(ang * 3.0 + z * 0.55 + phase) * 0.5
                + math.cos(ang * 5.0 - z * 0.8 + phase * 1.7) * 0.3
                + rng.uniform(-0.2, 0.2)
            )
            r = max(0.08, rz * (1.0 + noise_amp * n))
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segments):
            i1 = (i + 1) % segments
            bm.faces.new((r0[i], r0[i1], r1[i1], r1[i]))
    if cap_bottom and profile[0][0] > 0.05:
        bm.faces.new(rings[0][::-1])
    if cap_top and profile[-1][0] > 0.05:
        bm.faces.new(rings[-1])


def add_cypress_tree(
    bm_foliage: bmesh.types.BMesh,
    bm_trunk: bmesh.types.BMesh,
    pos: Vector,
    height: float = 1.65,
    radius: float = 0.36,
) -> None:
    """Layered tapered cypress canopy (NOT a plain sphere)."""
    trunk_h = height * 0.28
    add_cylinder(bm_trunk, pos + Vector((0, 0, trunk_h * 0.5)), radius * 0.22, radius * 0.14, trunk_h, 8)
    tiers = [
        (0.24, 0.52, 1.00, 0.68),
        (0.45, 0.72, 0.82, 0.48),
        (0.65, 0.88, 0.62, 0.28),
        (0.80, 1.02, 0.38, 0.06),
    ]
    for z0_f, z1_f, r0_f, r1_f in tiers:
        zc = pos.z + height * (z0_f + z1_f) * 0.5
        h = height * (z1_f - z0_f)
        add_cylinder(
            bm_foliage,
            Vector((pos.x, pos.y, zc)),
            radius * r0_f,
            radius * r1_f,
            h,
            9,
        )


def add_olive_tree(
    bm_foliage: bmesh.types.BMesh,
    bm_trunk: bmesh.types.BMesh,
    pos: Vector,
    scale: float = 1.0,
) -> None:
    trunk_h = 0.58 * scale
    add_cylinder(bm_trunk, pos + Vector((0, 0, trunk_h * 0.5)), 0.11 * scale, 0.07 * scale, trunk_h, 7)
    # Layered flattened octagonal canopy whorls
    for dx, dy, dz, rx, h in (
        (0.0, 0.0, 0.68, 0.56, 0.28),
        (0.18, -0.10, 0.80, 0.40, 0.24),
        (-0.16, 0.14, 0.84, 0.36, 0.22),
    ):
        add_cylinder(
            bm_foliage,
            pos + Vector((dx * scale, dy * scale, dz * scale)),
            rx * scale,
            rx * 0.72 * scale,
            h * scale,
            9,
        )


def add_spiral_viaduct(
    bm_deck: bmesh.types.BMesh,
    bm_rail: bmesh.types.BMesh,
    bm_glow: bmesh.types.BMesh,
    bm_arch: bmesh.types.BMesh,
    theta_start: float,
    theta_end: float,
    steps: int,
    r_func,
    z_func,
    width: float = 1.05,
    thick: float = 0.38,
    include_glow: bool = False,
    pillar_every: int = 4,
) -> None:
    """CCW helical terracotta viaduct with parapet walls, underside piers & optional gold energy rails."""
    deck_rings = []
    for i in range(steps + 1):
        t = i / steps
        th = theta_start + (theta_end - theta_start) * t
        r = r_func(t)
        z = z_func(t)
        ct, st = math.cos(th), math.sin(th)
        radial = Vector((ct, st, 0.0))
        center = Vector((r * ct, r * st, z))
        p_in = center - radial * (width * 0.5)
        p_out = center + radial * (width * 0.5)
        v0 = bm_deck.verts.new(p_in)
        v1 = bm_deck.verts.new(p_out)
        v2 = bm_deck.verts.new(p_out + Vector((0, 0, -thick)))
        v3 = bm_deck.verts.new(p_in + Vector((0, 0, -thick)))
        deck_rings.append((v0, v1, v2, v3, center, radial, th))

    for i in range(steps):
        a0, a1, a2, a3, ca, ra, tha = deck_rings[i]
        b0, b1, b2, b3, cb, rb, thb = deck_rings[i + 1]
        bm_deck.faces.new((a0, a1, b1, b0))  # top
        bm_deck.faces.new((a1, a2, b2, b1))  # outer
        bm_deck.faces.new((a2, a3, b3, b2))  # bottom
        bm_deck.faces.new((a3, a0, b0, b3))  # inner

        seg_dir = cb - ca
        seg_len = seg_dir.length
        yaw = math.atan2(seg_dir.y, seg_dir.x)
        pitch = -math.atan2(seg_dir.z, math.hypot(seg_dir.x, seg_dir.y))
        rot = Euler((0.0, pitch, yaw), 'XYZ')
        mid = (ca + cb) * 0.5
        rad_m = (ra + rb).normalized()

        # Outer parapet wall
        add_box(bm_rail, mid + rad_m * (width * 0.44) + Vector((0, 0, 0.22)), (seg_len * 1.04, 0.14, 0.44), rot)
        # Inner low curb
        add_box(bm_rail, mid - rad_m * (width * 0.44) + Vector((0, 0, 0.12)), (seg_len * 1.04, 0.11, 0.24), rot)

        if include_glow:
            add_box(bm_glow, mid + rad_m * (width * 0.52) + Vector((0, 0, 0.16)), (seg_len * 1.02, 0.06, 0.09), rot)

        # Support piers every N segments
        if i % pillar_every == 0 and i > 1:
            pier_h = 1.65
            add_box(
                bm_arch,
                ca - ra * (width * 0.15) + Vector((0, 0, -thick - pier_h * 0.5)),
                (0.46, 0.46, pier_h),
                Euler((0.0, 0.0, tha), 'XYZ'),
            )
            # Warm lantern window slit on outer pier
            add_box(
                bm_glow,
                ca + ra * (width * 0.48) + Vector((0, 0, -0.18)),
                (0.18, 0.08, 0.22),
                Euler((0.0, 0.0, tha), 'XYZ'),
            )


def add_arched_colonnade(
    bm_stone: bmesh.types.BMesh,
    bm_gold: bmesh.types.BMesh,
    center: Vector,
    radius: float,
    col_count: int = 8,
    col_h: float = 1.95,
    col_r: float = 0.16,
) -> None:
    """Classical circular colonnade with lintel ring & archivolts."""
    for i in range(col_count):
        ang = (i / col_count) * math.tau
        pos = center + Vector((radius * math.cos(ang), radius * math.sin(ang), col_h * 0.5))
        add_cylinder(bm_stone, pos, col_r * 1.12, col_r * 0.92, col_h, 12)
        # Capital & plinth
        add_box(bm_gold, center + Vector((radius * math.cos(ang), radius * math.sin(ang), 0.12)), (0.44, 0.44, 0.24), Euler((0, 0, ang)))
        add_box(bm_gold, center + Vector((radius * math.cos(ang), radius * math.sin(ang), col_h - 0.1)), (0.42, 0.42, 0.2), Euler((0, 0, ang)))
        # Curved arch lintel bridging to next column
        ang2 = ((i + 1) / col_count) * math.tau
        mid_ang = (ang + ang2) * 0.5
        span = 2.0 * radius * math.sin(math.pi / col_count)
        for s in range(5):
            u = (s / 4.0) - 0.5
            a = mid_ang + u * (math.tau / col_count) * 0.78
            arch_z = center.z + col_h + 0.38 * math.cos(u * math.pi)
            p = Vector((center.x + radius * math.cos(a), center.y + radius * math.sin(a), arch_z))
            add_box(bm_stone, p, (span * 0.25, 0.30, 0.24), Euler((0, 0, a + math.pi * 0.5)))
    # Upper cornice ring
    add_torus(bm_stone, center + Vector((0, 0, col_h + 0.48)), radius, 0.20, 32, 10)
    add_torus(bm_gold, center + Vector((0, 0, col_h + 0.66)), radius * 1.03, 0.08, 32, 8)


# ---------------------------------------------------------------------------
# Stage geometry builder
# ---------------------------------------------------------------------------
def build_option_a(stage: str) -> dict:
    assert stage in STAGES
    stage_idx = STAGES.index(stage)  # 0..3
    clear_scene()
    rng = random.Random(101)

    # Materials
    m_limestone = make_material("Limestone", (0.83, 0.77, 0.66), roughness=0.72)
    m_travertine = make_material("TravertineDark", (0.64, 0.57, 0.46), roughness=0.80)
    m_marble = make_material("SunMarble", (0.91, 0.87, 0.79), roughness=0.45)
    m_terracotta = make_material("Terracotta", (0.71, 0.28, 0.14), roughness=0.62)
    m_terracotta_lt = make_material("TerracottaTrim", (0.82, 0.38, 0.20), roughness=0.58)
    m_brass = make_material("GoldenBrass", (0.87, 0.65, 0.22), roughness=0.28, metallic=0.88)
    m_gold_glow = make_material("GoldCoreGlow", (1.0, 0.82, 0.36), roughness=0.2, emission=(1.0, 0.78, 0.28), emission_strength=3.6)
    m_lantern = make_material("WarmLantern", (1.0, 0.72, 0.28), roughness=0.2, emission=(1.0, 0.68, 0.22), emission_strength=3.0)
    m_cypress = make_material("CypressLeaf", (0.20, 0.36, 0.16), roughness=0.78)
    m_olive = make_material("OliveLeaf", (0.34, 0.45, 0.22), roughness=0.75)
    m_bark = make_material("Bark", (0.34, 0.25, 0.17), roughness=0.85)
    m_water = make_material("CeruleanWater", (0.18, 0.64, 0.90), roughness=0.18, emission=(0.14, 0.56, 0.88), emission_strength=1.15)
    m_water_mist = make_material("WaterfallMist", (0.58, 0.84, 0.98), roughness=0.55, emission=(0.45, 0.78, 0.96), emission_strength=0.65)
    bsdf_mist = m_water_mist.node_tree.nodes.get("Principled BSDF")
    if bsdf_mist is not None:
        set_bsdf_input(bsdf_mist, "Alpha", 0.34)
    if hasattr(m_water_mist, 'blend_method'):
        m_water_mist.blend_method = 'BLEND'
    m_vortex = make_material("PortalVortex", (0.015, 0.04, 0.16), roughness=0.16, emission=(0.02, 0.08, 0.32), emission_strength=1.15)
    m_vortex_cyan = make_material("PortalVortexCyan", (0.18, 0.82, 1.0), roughness=0.10, emission=(0.24, 0.86, 1.0), emission_strength=3.6)
    m_vortex_gold = make_material("PortalVortexGold", (1.0, 0.78, 0.24), roughness=0.18, metallic=0.65, emission=(1.0, 0.76, 0.26), emission_strength=2.4)
    m_sail = make_material("SolarSail", (0.95, 0.80, 0.45), roughness=0.32, metallic=0.38, emission=(0.95, 0.74, 0.30), emission_strength=0.45)

    col_root = make_collection("OptionA_Hub")
    col_early = make_collection("Stage_EARLY", col_root)
    col_mid = make_collection("Stage_MID", col_root)
    col_late = make_collection("Stage_LATE", col_root)
    col_asc = make_collection("Stage_ASCENDED", col_root)

    # ---------------- EARLY (~47% height: Z from -5.8 to ~2.4) ----------------
    bm_rock_e = bmesh.new()
    bm_terr_e = bmesh.new()
    bm_tc_e = bmesh.new()
    bm_tc_trim_e = bmesh.new()
    bm_brass_e = bmesh.new()
    bm_glow_e = bmesh.new()
    bm_cyp_e = bmesh.new()
    bm_oliv_e = bmesh.new()
    bm_bark_e = bmesh.new()

    # Tapered floating island underside
    base_profile = [
        (0.32, -5.6),
        (1.35, -4.4),
        (2.85, -3.1),
        (4.65, -1.7),
        (6.40, -0.5),
        (7.25, 0.3),
        (6.85, 1.0),
    ]
    add_lathe_rock(bm_rock_e, base_profile, 24, rng, noise_amp=0.11, phase=0.2)

    # Hanging stalactite roots beneath island
    for i in range(6):
        ang = i * (math.tau / 6.0) + 0.3
        rad = rng.uniform(2.2, 4.4)
        h = rng.uniform(1.8, 3.3)
        add_cylinder(
            bm_rock_e,
            Vector((rad * math.cos(ang), rad * math.sin(ang), -1.6 - h * 0.45)),
            0.08,
            rng.uniform(0.45, 0.78),
            h,
            8,
        )

    # Main carved travertine amphitheater starter terrace
    add_cylinder(bm_terr_e, Vector((0, 0, 1.25)), 6.7, 6.2, 0.68, 28)
    add_cylinder(bm_terr_e, Vector((0, 0, 1.95)), 5.3, 4.85, 0.82, 26)
    # Recessed south landing courtyard / dock apron
    add_box(bm_terr_e, Vector((0.0, -5.8, 1.15)), (3.4, 2.2, 0.55))
    add_box(bm_tc_e, Vector((0.0, -6.55, 1.48)), (3.2, 0.55, 0.16))
    # Starter stepped staircase leading from south dock up to tier 1
    for s in range(5):
        add_box(bm_terr_e, Vector((0.0, -4.85 + s * 0.36, 1.42 + s * 0.18)), (1.55, 0.40, 0.22))

    # Starter terracotta ramp stub (CCW from south)
    add_spiral_viaduct(
        bm_tc_e,
        bm_tc_trim_e,
        bm_glow_e,
        bm_terr_e,
        theta_start=-math.pi * 0.48,
        theta_end=-math.pi * 0.08,
        steps=10,
        r_func=lambda t: 6.15 - 0.5 * t,
        z_func=lambda t: 1.50 + 1.05 * t,
        width=1.0,
        include_glow=False,
    )

    # Small starter sun-obelisk pedestal on EARLY summit
    if stage_idx == 0:
        add_cylinder(bm_terr_e, Vector((0, 0, 2.55)), 2.2, 1.8, 0.48, 18)
        add_cylinder(bm_brass_e, Vector((0, 0, 3.05)), 0.52, 0.28, 0.65, 12)
        add_box(bm_glow_e, Vector((0, 0, 3.58)), (0.36, 0.36, 0.36), Euler((0.6, 0.5, 0.7)))

    # Scale cues: cypress & olive trees on starter terrace
    for x, y, z, h in (
        (-4.5, -2.5, 1.55, 1.85),
        (-3.6, -3.5, 1.55, 1.50),
        (4.3, -2.6, 1.55, 1.75),
        (-4.2, 2.4, 1.55, 1.65),
    ):
        add_cypress_tree(bm_cyp_e, bm_bark_e, Vector((x, y, z)), h, 0.35)
    for x, y, z, sc in (
        (2.8, -4.2, 1.55, 1.05),
        (-2.5, 4.1, 1.55, 0.95),
    ):
        add_olive_tree(bm_oliv_e, bm_bark_e, Vector((x, y, z)), sc)

    finish_bmesh(bm_rock_e, "BaseIsland_Travertine", m_travertine, col_early)
    finish_bmesh(bm_terr_e, "EarlyTerraces_Limestone", m_limestone, col_early)
    finish_bmesh(bm_tc_e, "EarlyRamp_Terracotta", m_terracotta, col_early)
    finish_bmesh(bm_tc_trim_e, "EarlyRampTrim", m_terracotta_lt, col_early)
    finish_bmesh(bm_brass_e, "EarlyBrass", m_brass, col_early, smooth=True)
    finish_bmesh(bm_glow_e, "EarlyLanterns", m_lantern, col_early)
    finish_bmesh(bm_cyp_e, "EarlyCypress", m_cypress, col_early)
    finish_bmesh(bm_oliv_e, "EarlyOlive", m_olive, col_early)
    finish_bmesh(bm_bark_e, "EarlyBark", m_bark, col_early)

    # ---------------- MID (~71% height: climbs to Z ~ 6.9) ----------------
    if stage_idx >= 1:
        bm_rock_m = bmesh.new()
        bm_terr_m = bmesh.new()
        bm_tc_m = bmesh.new()
        bm_tc_trim_m = bmesh.new()
        bm_glow_m = bmesh.new()
        bm_water_m = bmesh.new()
        bm_cyp_m = bmesh.new()
        bm_oliv_m = bmesh.new()
        bm_bark_m = bmesh.new()

        mid_profile = [
            (4.85, 2.0),
            (4.55, 3.2),
            (3.95, 4.4),
            (3.45, 5.5),
            (3.15, 6.2),
        ]
        add_lathe_rock(bm_rock_m, mid_profile, 22, rng, noise_amp=0.07, phase=1.4)

        # Carved limestone amphitheater steps
        for k, (r, z, h) in enumerate(((4.55, 3.0, 0.58), (3.95, 4.25, 0.58), (3.45, 5.45, 0.58))):
            add_cylinder(bm_terr_m, Vector((0, 0, z)), r, r * 0.96, h, 24)
            # Recessed arched doorway / lantern windows facing front-south
            for a_deg in (-125, -92, -55, -18, 22):
                a = math.radians(a_deg)
                p = Vector((r * 0.99 * math.cos(a), r * 0.99 * math.sin(a), z))
                add_box(bm_glow_m, p, (0.30, 0.14, 0.42), Euler((0, 0, a + math.pi * 0.5)))

        # Continuing CCW terracotta spiral viaduct
        add_spiral_viaduct(
            bm_tc_m,
            bm_tc_trim_m,
            bm_glow_m,
            bm_terr_m,
            theta_start=-math.pi * 0.08,
            theta_end=math.pi * 1.12,
            steps=26,
            r_func=lambda t: 5.65 - 1.75 * t,
            z_func=lambda t: 2.55 + 3.15 * t,
            width=1.02,
            include_glow=(stage_idx == 3),
        )

        # Clean finished stone landing terrace cap at MID ramp terminus (no dangling stub!)
        if stage_idx == 1:
            end_th = math.pi * 1.12
            end_r = 3.90
            end_z = 5.70
            cap_p = Vector((end_r * math.cos(end_th), end_r * math.sin(end_th), end_z))
            cap_rot = Euler((0.0, 0.0, end_th), 'XYZ')
            # Main terrace landing slab integrated into the cone flank
            add_box(bm_terr_m, cap_p + Vector((0.35 * math.cos(end_th), 0.35 * math.sin(end_th), -0.18)), (1.75, 1.55, 0.42), cap_rot)
            add_box(bm_terr_m, cap_p + Vector((0.35 * math.cos(end_th), 0.35 * math.sin(end_th), -0.68)), (1.35, 1.25, 0.65), cap_rot)
            # Finished low parapet trim & corner lantern finial
            add_box(bm_tc_trim_m, cap_p + Vector((0.98 * math.cos(end_th), 0.98 * math.sin(end_th), 0.16)), (0.20, 1.48, 0.30), cap_rot)
            add_box(bm_terr_m, cap_p + Vector((0.95 * math.cos(end_th), 0.95 * math.sin(end_th), 0.38)), (0.28, 0.28, 0.56), cap_rot)
            add_box(bm_glow_m, cap_p + Vector((0.95 * math.cos(end_th), 0.95 * math.sin(end_th), 0.72)), (0.20, 0.20, 0.22), cap_rot)

        # Mid waterfall spilling from east-south cliff edge with tapered translucent mist fade
        bm_mist_m = bmesh.new()
        add_cylinder(bm_water_m, Vector((4.4, -1.95, 3.15)), 0.72, 0.58, 0.22, 12)
        add_box(bm_water_m, Vector((4.62, -2.08, 1.35)), (0.90, 0.16, 3.6), Euler((0.0, 0.10, -0.45)))
        add_box(bm_mist_m, Vector((4.86, -2.20, -1.10)), (0.76, 0.14, 2.35), Euler((0.0, 0.14, -0.45)))
        add_cylinder(bm_mist_m, Vector((5.05, -2.28, -2.25)), 0.26, 0.58, 1.15, 12)
        add_cylinder(bm_mist_m, Vector((5.08, -2.30, -2.95)), 0.10, 0.34, 0.70, 12)

        # Layered cypress & olive trees across mid terraces
        for x, y, z, h in (
            (3.6, -2.1, 3.28, 1.60),
            (-3.4, -2.3, 3.28, 1.70),
            (-2.6, 2.7, 4.52, 1.50),
            (2.8, 2.3, 4.52, 1.55),
            (-1.9, -2.8, 5.72, 1.35),
        ):
            add_cypress_tree(bm_cyp_m, bm_bark_m, Vector((x, y, z)), h, 0.31)
        for x, y, z, sc in (
            (1.6, -3.5, 3.28, 0.90),
            (-2.8, 0.6, 4.52, 0.85),
        ):
            add_olive_tree(bm_oliv_m, bm_bark_m, Vector((x, y, z)), sc)

        finish_bmesh(bm_rock_m, "MidPeak_Limestone", m_limestone, col_mid)
        finish_bmesh(bm_terr_m, "MidAmphitheater_Marble", m_marble, col_mid)
        finish_bmesh(bm_tc_m, "MidViaduct_Terracotta", m_terracotta, col_mid)
        finish_bmesh(bm_tc_trim_m, "MidViaductTrim", m_terracotta_lt, col_mid)
        finish_bmesh(bm_glow_m, "MidLanterns", m_lantern, col_mid)
        finish_bmesh(bm_water_m, "Waterfall_Cerulean", m_water, col_mid, smooth=True)
        finish_bmesh(bm_mist_m, "Waterfall_Mist", m_water_mist, col_mid, smooth=True)
        finish_bmesh(bm_cyp_m, "MidCypress", m_cypress, col_mid)
        finish_bmesh(bm_oliv_m, "MidOlive", m_olive, col_mid)
        finish_bmesh(bm_bark_m, "MidBark", m_bark, col_mid)

    # ---------------- LATE (~90% height: peak + classical triumphal-arch sky_portal) ----------------
    if stage_idx >= 2:
        bm_rock_l = bmesh.new()
        bm_marble_l = bmesh.new()
        bm_tc_l = bmesh.new()
        bm_tc_trim_l = bmesh.new()
        bm_brass_l = bmesh.new()
        bm_glow_l = bmesh.new()
        bm_vortex_l = bmesh.new()
        bm_cyp_l = bmesh.new()
        bm_bark_l = bmesh.new()

        late_profile = [
            (3.25, 5.9),
            (2.85, 7.1),
            (2.55, 8.2),
            (2.35, 8.9),
        ]
        add_lathe_rock(bm_rock_l, late_profile, 22, rng, noise_amp=0.05, phase=2.6)
        add_cylinder(bm_marble_l, Vector((0, 0, 9.05)), 2.95, 2.75, 0.56, 28)
        add_cylinder(bm_brass_l, Vector((0, 0, 9.36)), 2.82, 2.76, 0.14, 28)

        # Upper CCW viaduct connecting cleanly to summit plaza
        add_spiral_viaduct(
            bm_tc_l,
            bm_tc_trim_l,
            bm_glow_l,
            bm_marble_l,
            theta_start=math.pi * 1.12,
            theta_end=math.pi * 1.92,
            steps=20,
            r_func=lambda t: 3.90 - 1.15 * t,
            z_func=lambda t: 5.70 + 3.25 * t,
            width=0.95,
            include_glow=(stage_idx == 3),
        )

        # West-side sky-barge dock & classical terrace balcony
        add_box(bm_marble_l, Vector((-5.8, -0.5, 4.9)), (2.4, 1.5, 0.44))
        add_box(bm_tc_l, Vector((-6.7, -0.5, 5.18)), (0.7, 1.35, 0.14))
        add_cylinder(bm_brass_l, Vector((-6.7, -1.0, 5.55)), 0.10, 0.08, 0.72, 10)
        add_cylinder(bm_brass_l, Vector((-6.7, 0.0, 5.55)), 0.10, 0.08, 0.72, 10)

        # Small floating satellite garden islet on far-west
        add_cylinder(bm_rock_l, Vector((-8.8, 2.2, 6.6)), 0.45, 1.55, 1.65, 12)
        add_cylinder(bm_marble_l, Vector((-8.8, 2.2, 7.52)), 1.62, 1.48, 0.28, 16)
        add_cypress_tree(bm_cyp_l, bm_bark_l, Vector((-8.8, 2.2, 7.65)), 1.55, 0.30)

        # Clean stone/timber arched tether bridge connecting west sky-barge dock to garden islet
        b_start = Vector((-6.65, -0.15, 5.12))
        b_end = Vector((-8.35, 1.55, 7.42))
        b_steps = 9
        for bi in range(b_steps):
            t0 = bi / b_steps
            t1 = (bi + 1) / b_steps
            tm = (t0 + t1) * 0.5
            p0 = b_start.lerp(b_end, t0) + Vector((0, 0, math.sin(t0 * math.pi) * 0.42))
            p1 = b_start.lerp(b_end, t1) + Vector((0, 0, math.sin(t1 * math.pi) * 0.42))
            pm = (p0 + p1) * 0.5
            seg = p1 - p0
            yaw = math.atan2(seg.y, seg.x)
            pitch = -math.atan2(seg.z, math.hypot(seg.x, seg.y))
            rot_b = Euler((0.0, pitch, yaw), 'XYZ')
            add_box(bm_marble_l, pm, (seg.length * 1.12, 0.56, 0.16), rot_b)
            # Timber/terracotta side handrails
            perp = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
            for sgn in (-1.0, 1.0):
                add_box(bm_tc_l, pm + perp * (0.28 * sgn) + Vector((0, 0, 0.18)), (seg.length * 1.10, 0.07, 0.20), rot_b)
            # Arched underside stone rib
            add_box(bm_rock_l, pm + Vector((0, 0, -0.16)), (seg.length * 1.08, 0.30, 0.16), rot_b)

        # BESPOKE sky_portal — Classical Stone Triumphal-Arch Aqueduct Portal on FAR-EAST (+X)
        pp = SKY_PORTAL_POS
        prot = Euler((0.0, 0.0, -0.22), 'XYZ')
        p_mat = Matrix.Translation(pp) @ prot.to_matrix().to_4x4()
        bm_vx_cyan = bmesh.new()
        bm_vx_gold = bmesh.new()

        # Floating plinth base beneath triumphal arch
        add_box(bm_marble_l, pp + Vector((0, 0, -2.55)), (4.6, 1.65, 0.52), prot)
        add_box(bm_rock_l, pp + Vector((0, 0, -3.15)), (3.4, 1.15, 0.75), prot)
        # Left & right triumphal piers
        for sx in (-1.65, 1.65):
            pier_pos = p_mat @ Vector((sx, 0.0, -0.25))
            add_box(bm_marble_l, pier_pos, (1.05, 1.25, 4.15), prot)
            # Fluted brass pilasters
            add_box(bm_brass_l, p_mat @ Vector((sx, -0.66, -0.25)), (0.20, 0.12, 3.65), prot)
            add_box(bm_brass_l, p_mat @ Vector((sx, 0.66, -0.25)), (0.20, 0.12, 3.65), prot)
        # Grand entablature + stepped classical pediment cap
        add_box(bm_marble_l, p_mat @ Vector((0.0, 0.0, 2.15)), (4.92, 1.60, 0.74), prot)
        add_box(bm_brass_l, p_mat @ Vector((0.0, 0.0, 1.80)), (5.04, 1.68, 0.14), prot)
        add_box(bm_marble_l, p_mat @ Vector((0.0, 0.0, 2.60)), (5.16, 1.72, 0.22), prot)
        # Stepped triangular classical pediment tiers + terracotta gable trim
        for step_w, step_z, step_h in ((4.25, 2.86, 0.28), (3.15, 3.12, 0.28), (2.05, 3.38, 0.26), (0.98, 3.60, 0.22)):
            add_box(bm_marble_l, p_mat @ Vector((0.0, 0.0, step_z)), (step_w, 1.38, step_h), prot)
            add_box(bm_tc_l, p_mat @ Vector((0.0, 0.0, step_z + step_h * 0.45)), (step_w + 0.16, 1.48, 0.09), prot)
        # Brass corner acroteria & apex finial
        for sx in (-2.28, 2.28):
            add_box(bm_brass_l, p_mat @ Vector((sx, 0.0, 2.88)), (0.28, 0.36, 0.36), prot)
        add_cylinder(bm_brass_l, p_mat @ Vector((0.0, 0.0, 3.88)), 0.18, 0.05, 0.42, 10)
        # Semi-circular arch ring inside the triumphal opening
        add_torus(bm_marble_l, p_mat @ Vector((0.0, 0.0, 0.35)), 1.35, 0.22, 24, 8, Euler((math.pi * 0.5, 0.0, -0.22)))
        # Deep sapphire/navy recessed aperture + concentric bright cyan/gold inner vortex rings
        v_rot = Euler((math.pi * 0.5, 0.0, -0.22), 'XYZ')
        add_cylinder(bm_vortex_l, p_mat @ Vector((0.0, 0.08, -0.10)), 1.24, 1.24, 0.16, 28, v_rot)
        add_torus(bm_brass_l, p_mat @ Vector((0.0, -0.06, -0.10)), 1.28, 0.10, 28, 8, v_rot)
        add_torus(bm_vx_cyan, p_mat @ Vector((0.0, -0.10, -0.10)), 1.04, 0.075, 28, 8, v_rot)
        add_torus(bm_vx_gold, p_mat @ Vector((0.0, -0.14, -0.10)), 0.78, 0.048, 28, 8, v_rot)
        add_torus(bm_vx_cyan, p_mat @ Vector((0.0, -0.18, -0.10)), 0.52, 0.055, 24, 8, v_rot)
        add_cylinder(bm_vx_cyan, p_mat @ Vector((0.0, -0.20, -0.10)), 0.18, 0.18, 0.06, 16, v_rot)
        # 4 outer brass receiver sockets
        for sx, sz in ((-2.28, -1.65), (2.28, -1.65), (-2.28, 1.95), (2.28, 1.95)):
            spos = p_mat @ Vector((sx, 0.0, sz))
            add_cylinder(bm_brass_l, spos, 0.26, 0.18, 0.42, 10, Euler((0.0, math.pi * 0.5 if sx > 0 else -math.pi * 0.5, -0.22)))
            add_box(bm_vx_cyan, p_mat @ Vector((sx + (0.24 if sx > 0 else -0.24), 0.0, sz)), (0.14, 0.14, 0.14), prot)

        finish_bmesh(bm_rock_l, "LatePeak_Limestone", m_limestone, col_late)
        finish_bmesh(bm_marble_l, "LateMarble", m_marble, col_late)
        finish_bmesh(bm_tc_l, "LateViaduct_Terracotta", m_terracotta, col_late)
        finish_bmesh(bm_tc_trim_l, "LateViaductTrim", m_terracotta_lt, col_late)
        finish_bmesh(bm_brass_l, "LateBrass", m_brass, col_late, smooth=True)
        finish_bmesh(bm_glow_l, "LateLanterns", m_lantern, col_late)
        finish_bmesh(bm_vortex_l, "SkyPortal_Vortex_A", m_vortex, col_late, smooth=True)
        finish_bmesh(bm_vx_cyan, "SkyPortal_VortexRings_Cyan_A", m_vortex_cyan, col_late, smooth=True)
        finish_bmesh(bm_vx_gold, "SkyPortal_VortexRings_Gold_A", m_vortex_gold, col_late, smooth=True)
        finish_bmesh(bm_cyp_l, "LateCypress", m_cypress, col_late)
        finish_bmesh(bm_bark_l, "LateBark", m_bark, col_late)

    # ---------------- ASCENDED (100% height: bespoke armillary sphere dome pavilion + solar-sail fins) ----------------
    if stage_idx >= 3:
        bm_stone_a = bmesh.new()
        bm_brass_a = bmesh.new()
        bm_sail_a = bmesh.new()
        bm_core_a = bmesh.new()

        plinth_z = 9.38
        # Circular stepped marble pavilion plinth
        add_cylinder(bm_stone_a, Vector((0, 0, plinth_z + 0.18)), 2.55, 2.38, 0.36, 28)
        add_cylinder(bm_stone_a, Vector((0, 0, plinth_z + 0.44)), 2.25, 2.15, 0.22, 28)

        # 8-column classical arched colonnade
        col_base = Vector((0, 0, plinth_z + 0.54))
        add_arched_colonnade(bm_stone_a, bm_brass_a, col_base, radius=1.88, col_count=8, col_h=1.95, col_r=0.14)

        # Ribbed open golden-brass hemisphere dome ribs
        dome_c = col_base + Vector((0, 0, 2.48))
        for i in range(8):
            ang = (i / 8.0) * math.tau
            add_torus(
                bm_brass_a,
                dome_c,
                major_r=1.86,
                minor_r=0.075,
                major_seg=18,
                minor_seg=8,
                rot=Euler((math.pi * 0.5, 0.0, ang)),
                arc=math.pi,
            )
        # Crown cupola ring
        add_torus(bm_brass_a, dome_c + Vector((0, 0, 1.85)), 0.42, 0.09, 20, 8)

        # Grand golden-brass armillary sphere hovering above/within cupola
        arm_c = dome_c + Vector((0, 0, 1.48))
        add_torus(bm_brass_a, arm_c, 1.18, 0.065, 32, 8, Euler((0.42, 0.25, 0.0)))
        add_torus(bm_brass_a, arm_c, 1.02, 0.055, 32, 8, Euler((-0.78, 0.55, 0.4)))
        add_torus(bm_brass_a, arm_c, 0.86, 0.050, 28, 8, Euler((1.15, -0.35, 0.8)))
        # Glowing sun-core inside armillary sphere
        bmesh.ops.create_icosphere(
            bm_core_a,
            subdivisions=2,
            radius=0.38,
            matrix=Matrix.Translation(arm_c),
        )

        # 6 radiating smooth curved tapered solar-sail fins fanning outward from colonnade cornice
        for i in range(6):
            ang = (i / 6.0) * math.tau + 0.25
            rad = Vector((math.cos(ang), math.sin(ang), 0.0))
            tan = Vector((-math.sin(ang), math.cos(ang), 0.0))
            n_seg = 10
            top_verts = []
            bot_verts = []
            for seg in range(n_seg + 1):
                u = seg / n_seg
                r_out = 2.02 + u * 2.95
                z_mid = dome_c.z + 0.18 + math.sin(u * math.pi * 0.72) * 1.18
                half_h = 0.44 * (1.0 - 0.68 * u)
                p_top = rad * r_out + Vector((0, 0, z_mid + half_h))
                p_bot = rad * r_out + Vector((0, 0, z_mid - half_h))
                top_verts.append((bm_sail_a.verts.new(p_top + tan * 0.03), bm_sail_a.verts.new(p_top - tan * 0.03)))
                bot_verts.append((bm_sail_a.verts.new(p_bot + tan * 0.03), bm_sail_a.verts.new(p_bot - tan * 0.03)))
                if seg < n_seg:
                    u2 = (seg + 1) / n_seg
                    r2 = 2.02 + u2 * 2.95
                    z2 = dome_c.z + 0.18 + math.sin(u2 * math.pi * 0.72) * 1.18 - 0.44 * (1.0 - 0.68 * u2)
                    p1_s = rad * r_out + Vector((0, 0, z_mid - half_h))
                    p2_s = rad * r2 + Vector((0, 0, z2))
                    sv = p2_s - p1_s
                    pitch = -math.atan2(sv.z, math.hypot(sv.x, sv.y))
                    add_box(bm_brass_a, (p1_s + p2_s) * 0.5, (sv.length * 1.05, 0.09, 0.09), Euler((0.0, pitch, ang), 'XYZ'))
            for seg in range(n_seg):
                t0a, t0b = top_verts[seg]
                t1a, t1b = top_verts[seg + 1]
                b0a, b0b = bot_verts[seg]
                b1a, b1b = bot_verts[seg + 1]
                bm_sail_a.faces.new((b0a, b1a, t1a, t0a))
                bm_sail_a.faces.new((t0b, t1b, b1b, b0b))
                bm_sail_a.faces.new((t0a, t1a, t1b, t0b))
                bm_sail_a.faces.new((b0b, b1b, b1a, b0a))
            bm_sail_a.faces.new((top_verts[-1][0], bot_verts[-1][0], bot_verts[-1][1], top_verts[-1][1]))
            bm_sail_a.faces.new((bot_verts[0][0], top_verts[0][0], top_verts[0][1], bot_verts[0][1]))

        finish_bmesh(bm_stone_a, "AscendedPavilion_Marble", m_marble, col_asc)
        finish_bmesh(bm_brass_a, "AscendedArmillary_Brass", m_brass, col_asc, smooth=True)
        finish_bmesh(bm_sail_a, "AscendedSolarSails", m_sail, col_asc)
        finish_bmesh(bm_core_a, "AscendedSunCore", m_gold_glow, col_asc, smooth=True)

    # Lighting
    sun_data = bpy.data.lights.new("SunKey", type='SUN')
    sun_data.energy = 3.8
    sun_data.color = (1.0, 0.94, 0.84)
    sun_data.angle = math.radians(2.2)
    sun_obj = bpy.data.objects.new("SunKey", sun_data)
    sun_obj.rotation_euler = Euler((math.radians(48), math.radians(16), math.radians(-38)), 'XYZ')
    bpy.context.scene.collection.objects.link(sun_obj)

    fill_data = bpy.data.lights.new("SkyFill", type='AREA')
    fill_data.energy = 320.0
    fill_data.color = (0.62, 0.82, 1.0)
    fill_data.size = 14.0
    fill_obj = bpy.data.objects.new("SkyFill", fill_data)
    fill_obj.location = Vector((-12.0, -14.0, 12.0))
    fill_obj.rotation_euler = (Vector((0, 0, 4.0)) - fill_obj.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(fill_obj)

    rim_data = bpy.data.lights.new("RimLight", type='AREA')
    rim_data.energy = 260.0
    rim_data.color = (1.0, 0.90, 0.72)
    rim_data.size = 10.0
    rim_obj = bpy.data.objects.new("RimLight", rim_data)
    rim_obj.location = Vector((14.0, 14.0, 11.0))
    rim_obj.rotation_euler = (Vector((0, 0, 5.0)) - rim_obj.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(rim_obj)

    # Neutral soft ambient world (film_transparent hides sky visually, light stays clean)
    world = bpy.data.worlds.new("WorldA")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.58, 0.75, 0.95, 1.0)
        bg.inputs["Strength"].default_value = 0.65
    bpy.context.scene.world = world

    # Compute mesh stats & bounding box
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    bmin = Vector((1e9, 1e9, 1e9))
    bmax = Vector((-1e9, -1e9, -1e9))
    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        total_tris += len(mesh.loop_triangles)
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            for ax in range(3):
                bmin[ax] = min(bmin[ax], wc[ax])
                bmax[ax] = max(bmax[ax], wc[ax])

    return {
        "stage": stage,
        "tris": total_tris,
        "bbox_min": [round(x, 3) for x in bmin],
        "bbox_max": [round(x, 3) for x in bmax],
        "sky_portal_pos": [round(x, 3) for x in SKY_PORTAL_POS],
    }


# ---------------------------------------------------------------------------
# Camera fitting (vertex-tight framing, ~68-76% vertical fill, zero cropping)
# ---------------------------------------------------------------------------
def gather_scene_points() -> list[Vector]:
    pts = []
    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        mw = obj.matrix_world
        for v in obj.data.vertices:
            pts.append(mw @ v.co)
    return pts


def compute_camera_fit(
    pts: list[Vector],
    view_dir: Vector,
    aspect: float = 16.0 / 9.0,
    fill_target: float = 0.72,
    lens_mm: float = 42.0,
    sensor_width: float = 36.0,
) -> tuple[Vector, Vector, float]:
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    center = Vector(((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5))

    vdir = view_dir.normalized()
    hfov = 2.0 * math.atan((sensor_width * 0.5) / lens_mm)
    vfov = 2.0 * math.atan(math.tan(hfov * 0.5) / aspect)
    tan_h = math.tan(hfov * 0.5)
    tan_v = math.tan(vfov * 0.5)

    # Iteratively center & fit distance directly against projected mesh vertices
    target = center.copy()
    dist = 32.0
    for _ in range(10):
        cam_pos = target + vdir * dist
        rot_q = (target - cam_pos).to_track_quat('-Z', 'Y')
        inv_q = rot_q.inverted()
        us = []
        vs = []
        for p in pts:
            lc = inv_q @ (p - cam_pos)
            depth = max(0.5, -lc.z)
            us.append(lc.x / (depth * tan_h))
            vs.append(lc.y / (depth * tan_v))
        u_min, u_max = min(us), max(us)
        v_min, v_max = min(vs), max(vs)
        u_span = (u_max - u_min) * 0.5
        v_span = (v_max - v_min) * 0.5
        # Scale distance to hit fill_target vertically (or cap horizontal at 0.88)
        scale_v = v_span / fill_target
        scale_h = u_span / 0.88
        dist *= max(scale_v, scale_h)
        # Re-center target slightly in camera plane
        du = (u_min + u_max) * 0.5
        dv = (v_min + v_max) * 0.5
        right = rot_q @ Vector((1.0, 0.0, 0.0))
        up = rot_q @ Vector((0.0, 1.0, 0.0))
        target = target + right * (du * dist * tan_h) + up * (dv * dist * tan_v)

    cam_loc = target + vdir * dist
    return cam_loc, target, lens_mm


def apply_camera(cam_loc: Vector, cam_target: Vector, lens_mm: float, sensor_width: float = 36.0) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("CamMain")
    cam_data.lens = lens_mm
    cam_data.sensor_width = sensor_width
    cam_data.clip_start = 0.1
    cam_data.clip_end = 250.0
    cam_obj = bpy.data.objects.new("CamMain", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    cam_obj.location = cam_loc
    cam_obj.rotation_euler = (cam_target - cam_loc).to_track_quat('-Z', 'Y').to_euler()
    return cam_obj


# ---------------------------------------------------------------------------
# Cycles render + smooth float64 dithered sky composite
# ---------------------------------------------------------------------------
def configure_cycles(res: tuple[int, int], samples: int) -> None:
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    scene.cycles.transmission_bounces = 1
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.sample_clamp_direct = 2.4
    scene.cycles.sample_clamp_indirect = 1.0
    scene.cycles.use_denoising = False

    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'

    scene.view_settings.view_transform = 'Filmic'
    for look in ('Medium High Contrast', 'AgX - Medium High Contrast', 'None'):
        try:
            scene.view_settings.look = look
            break
        except Exception:
            continue
    scene.view_settings.exposure = 0.0


def build_sky_gradient_a(w: int, h: int) -> np.ndarray:
    """Smooth float64 dithered deep-cerulean-to-sky-blue atmospheric gradient."""
    y = np.linspace(0.0, 1.0, h, dtype=np.float64)[:, None]
    x = np.linspace(0.0, 1.0, w, dtype=np.float64)[None, :]

    top = np.array([16.0, 58.0, 124.0], dtype=np.float64)
    mid = np.array([54.0, 126.0, 198.0], dtype=np.float64)
    bot = np.array([154.0, 204.0, 232.0], dtype=np.float64)

    t1 = np.clip(y / 0.58, 0.0, 1.0)[..., None]
    t2 = np.clip((y - 0.58) / 0.42, 0.0, 1.0)[..., None]
    sky = np.where(y[..., None] < 0.58, top * (1.0 - t1) + mid * t1, mid * (1.0 - t2) + bot * t2)

    glow = np.exp(-(((x - 0.22) / 0.42) ** 2 + ((y - 0.28) / 0.36) ** 2))[..., None]
    sky = sky + glow * np.array([28.0, 22.0, 10.0], dtype=np.float64)

    rng = np.random.default_rng(7)
    dither = rng.uniform(-0.48, 0.48, size=sky.shape)
    return np.clip(sky + dither, 0.0, 255.0)


def composite_over_sky(png_path: str, sky_builder) -> tuple[Image.Image, float]:
    fg = np.asarray(Image.open(png_path).convert("RGBA"), dtype=np.float64)
    h, w, _ = fg.shape
    alpha_mask = fg[..., 3] > 20
    ys = np.where(alpha_mask.any(axis=1))[0]
    vfill = float((ys[-1] - ys[0] + 1) / h) if len(ys) > 0 else 0.0
    sky = sky_builder(w, h)
    alpha = fg[..., 3:4] / 255.0
    comp = fg[..., :3] * alpha + sky * (1.0 - alpha)
    return Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8), mode="RGB"), round(vfill, 4)


def save_progressive_jpeg(img: Image.Image, out_path: str, max_bytes: int = MAX_JPEG_BYTES) -> int:
    for sub in (0, 1):
        for q in range(96, 38, -2):
            img.save(out_path, format="JPEG", quality=q, optimize=True, progressive=True, subsampling=sub)
            sz = os.path.getsize(out_path)
            if sz <= max_bytes:
                return sz
    img.save(out_path, format="JPEG", quality=36, optimize=True, progressive=True, subsampling=2)
    return os.path.getsize(out_path)


def add_corner_pill(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, font) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    px, py = 7, 4
    rect = (x, y, x + tw + px * 2, y + th + py * 2)
    draw.rounded_rectangle(rect, radius=6, fill=(10, 22, 42, 220), outline=(228, 184, 86, 235), width=1)
    draw.text((x + px, y + py - bbox[1]), text, font=font, fill=(250, 246, 236, 255))


def load_label_font(size: int = 12):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def render_stage_to_image(
    stage: str,
    res: tuple[int, int],
    samples: int,
    cam_loc: Vector,
    cam_target: Vector,
    lens_mm: float,
) -> tuple[Image.Image, dict, float]:
    meta = build_option_a(stage)
    apply_camera(cam_loc, cam_target, lens_mm)
    configure_cycles(res, samples)
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp_png = tf.name
    try:
        bpy.context.scene.render.filepath = tmp_png
        bpy.ops.render.render(write_still=True)
        img, vfill = composite_over_sky(tmp_png, build_sky_gradient_a)
    finally:
        if os.path.exists(tmp_png):
            os.remove(tmp_png)
    meta["evo_cam_loc"] = [round(x, 4) for x in cam_loc]
    meta["evo_cam_target"] = [round(x, 4) for x in cam_target]
    meta["evo_lens"] = round(lens_mm, 3)
    meta["vfill"] = vfill
    return img, meta, vfill


def main() -> None:
    meta_only = "--meta-only" in sys.argv
    hero_view = Vector((0.30, -0.92, 0.34)).normalized()
    evo_view = Vector((0.32, -0.90, 0.36)).normalized()

    if meta_only:
        stages_meta = {s: build_option_a(s) for s in STAGES}
        print("QA_META:" + json.dumps({"option": "A", "stages": stages_meta, "sky_portal_pos": [round(x, 3) for x in SKY_PORTAL_POS]}))
        return

    # Compute LOCKED cameras from ASCENDED mesh vertices
    build_option_a("ASCENDED")
    asc_pts = gather_scene_points()
    evo_cam_loc, evo_cam_target, evo_lens = compute_camera_fit(asc_pts, evo_view, aspect=QUAD_SIZE[0] / QUAD_SIZE[1], fill_target=0.76, lens_mm=42.0)
    hero_cam_loc, hero_cam_target, hero_lens = compute_camera_fit(asc_pts, hero_view, aspect=HERO_SIZE[0] / HERO_SIZE[1], fill_target=0.72, lens_mm=42.0)

    # Render evolution 2x2 grid (EARLY, MID, LATE, ASCENDED) with LOCKED camera
    evo_canvas = Image.new("RGBA", HERO_SIZE, (14, 28, 52, 255))
    draw = ImageDraw.Draw(evo_canvas)
    font = load_label_font(12)
    stages_meta = {}

    positions = [(0, 0), (QUAD_SIZE[0], 0), (0, QUAD_SIZE[1]), (QUAD_SIZE[0], QUAD_SIZE[1])]
    for stage, (qx, qy) in zip(STAGES, positions):
        qimg, meta, _ = render_stage_to_image(stage, QUAD_SIZE, EVO_SAMPLES, evo_cam_loc, evo_cam_target, evo_lens)
        stages_meta[stage] = meta
        evo_canvas.paste(qimg.convert("RGBA"), (qx, qy))
        add_corner_pill(draw, qx + 8, qy + 8, stage, font)

    # Crisp thin quadrant divider lines
    draw.line([(QUAD_SIZE[0], 0), (QUAD_SIZE[0], HERO_SIZE[1])], fill=(215, 195, 150, 120), width=1)
    draw.line([(0, QUAD_SIZE[1]), (HERO_SIZE[0], QUAD_SIZE[1])], fill=(215, 195, 150, 120), width=1)
    evo_bytes = save_progressive_jpeg(evo_canvas.convert("RGB"), OUT_EVO)

    # Render hero ASCENDED tightly (~72% vertical fill, zero cropping)
    hero_img, hero_meta, hero_vfill = render_stage_to_image("ASCENDED", HERO_SIZE, HERO_SAMPLES, hero_cam_loc, hero_cam_target, hero_lens)
    hero_bytes = save_progressive_jpeg(hero_img, OUT_HERO)

    out_meta = {
        "option": "A",
        "hero_path": OUT_HERO,
        "evo_path": OUT_EVO,
        "hero_bytes": hero_bytes,
        "evo_bytes": evo_bytes,
        "hero_vfill": hero_vfill,
        "hero_cam_loc": [round(x, 4) for x in hero_cam_loc],
        "hero_cam_target": [round(x, 4) for x in hero_cam_target],
        "hero_lens": round(hero_lens, 3),
        "evo_cam_loc": [round(x, 4) for x in evo_cam_loc],
        "evo_cam_target": [round(x, 4) for x in evo_cam_target],
        "evo_lens": round(evo_lens, 3),
        "sky_portal_pos": [round(x, 3) for x in SKY_PORTAL_POS],
        "stages": stages_meta,
    }
    print("QA_META:" + json.dumps(out_meta))


if __name__ == "__main__":
    main()
