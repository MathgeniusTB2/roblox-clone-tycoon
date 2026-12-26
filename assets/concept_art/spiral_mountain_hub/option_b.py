"""Option B — Shattered Split-Spire Astral Citadel (Round 3, from scratch).

Blender 3.4 & 5.x compatible headless generator producing:
  - option_b_hero.jpg       (640x360 progressive RGB JPEG, <= 35,000 B)
  - option_b_evolution.jpg  (640x360 2x2 grid: EARLY, MID, LATE, ASCENDED)

Usage:
  blender --background --python option_b.py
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
OUT_HERO = os.path.join(SCRIPT_DIR, "option_b_hero.jpg")
OUT_EVO = os.path.join(SCRIPT_DIR, "option_b_evolution.jpg")

STAGES = ("EARLY", "MID", "LATE", "ASCENDED")
SKY_PORTAL_POS = Vector((-13.0, -4.5, 8.5))  # WEST (-X)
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
    color=(0.2, 0.24, 0.3),
    roughness: float = 0.55,
    metallic: float = 0.0,
    emission=None,
    emission_strength: float = 0.0,
    specular: float = 0.5,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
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
    segments: int = 12,
    rot: Euler | None = None,
) -> None:
    mat = Matrix.Translation(center)
    if rot is not None:
        mat = mat @ rot.to_matrix().to_4x4()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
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
    minor_seg: int = 8,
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
            ring.append(bm.verts.new(xform @ Vector((r * cu, r * su, minor_r * sv))))
        rings.append(ring)
    for i in range(major_seg):
        r0, r1 = rings[i], rings[(i + 1) % n_rings]
        for j in range(minor_seg):
            j1 = (j + 1) % minor_seg
            bm.faces.new((r0[j], r1[j], r1[j1], r0[j1]))
    if not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])


def add_shard(bm: bmesh.types.BMesh, center: Vector, radius: float, height: float, rot: Euler | None = None, segs: int = 6) -> None:
    """Hexagonal faceted crystal shard (tapered top & bottom)."""
    mat = Matrix.Translation(center)
    if rot is not None:
        mat = mat @ rot.to_matrix().to_4x4()
    add_cylinder(bm, center + Vector((0, 0, height * 0.22)), radius, radius * 0.08, height * 0.56, segs, rot)
    add_cylinder(bm, center - Vector((0, 0, height * 0.22)), radius * 0.14, radius, height * 0.44, segs, rot)


def add_helix_ramp(
    bm_deck: bmesh.types.BMesh,
    bm_rail: bmesh.types.BMesh,
    bm_glow: bmesh.types.BMesh,
    theta_start: float,
    theta_end: float,
    steps: int,
    z0: float,
    z1: float,
    radius_base: float,
    phase: float,
    include_gold_rail: bool = False,
    truss_every: int = 4,
) -> None:
    """Double-helix crossover astral sky-ramp weaving around/between the split twin peaks."""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        th = theta_start + (theta_end - theta_start) * t
        r = radius_base * (1.0 - 0.34 * t) + 0.55 * math.sin(th * 2.0 + phase)
        z = z0 + (z1 - z0) * t
        pts.append(Vector((r * math.cos(th), r * math.sin(th), z)))

    for i in range(steps):
        p0, p1 = pts[i], pts[i + 1]
        mid = (p0 + p1) * 0.5
        seg = p1 - p0
        seg_len = seg.length
        yaw = math.atan2(seg.y, seg.x)
        pitch = -math.atan2(seg.z, math.hypot(seg.x, seg.y))
        rot = Euler((0.0, pitch, yaw), 'XYZ')
        add_box(bm_deck, mid, (seg_len * 1.06, 0.72, 0.20), rot)
        add_box(bm_rail, mid + Vector((0, 0, 0.18)), (seg_len * 1.05, 0.80, 0.08), rot)
        if include_gold_rail:
            rad = Vector((mid.x, mid.y, 0.0)).normalized()
            add_box(bm_glow, mid + rad * 0.44 + Vector((0, 0, 0.20)), (seg_len * 1.04, 0.08, 0.10), rot)
        if i % truss_every == 0:
            add_box(bm_rail, mid + Vector((0, 0, -0.45)), (0.18, 0.62, 0.70), Euler((0, 0, yaw)))


# ---------------------------------------------------------------------------
# Stage geometry builder
# ---------------------------------------------------------------------------
def build_option_b(stage: str) -> dict:
    assert stage in STAGES
    stage_idx = STAGES.index(stage)
    clear_scene()
    rng = random.Random(202)

    # Materials
    m_slate = make_material("ObsidianSlate", (0.17, 0.20, 0.26), roughness=0.58, metallic=0.18)
    m_slate_lt = make_material("SlateEdge", (0.31, 0.37, 0.46), roughness=0.45, metallic=0.25)
    m_silver = make_material("AstralSilver", (0.64, 0.74, 0.84), roughness=0.30, metallic=0.78)
    m_gold = make_material("AstralGold", (0.88, 0.69, 0.24), roughness=0.26, metallic=0.88)
    m_cyan = make_material("TealCrystal", (0.08, 0.82, 0.90), roughness=0.18, emission=(0.08, 0.86, 0.96), emission_strength=2.9)
    m_cyan_soft = make_material("CyanRibbon", (0.14, 0.70, 0.84), roughness=0.22, emission=(0.14, 0.76, 0.92), emission_strength=1.9)
    m_indigo_vortex = make_material("IndigoVortex", (0.015, 0.02, 0.14), roughness=0.14, emission=(0.02, 0.04, 0.24), emission_strength=0.95)
    m_slot_glow = make_material("DoorSlotGlow", (0.40, 0.92, 1.0), roughness=0.18, emission=(0.32, 0.88, 1.0), emission_strength=3.4)

    col_root = make_collection("OptionB_Hub")
    col_early = make_collection("Stage_EARLY", col_root)
    col_mid = make_collection("Stage_MID", col_root)
    col_late = make_collection("Stage_LATE", col_root)
    col_asc = make_collection("Stage_ASCENDED", col_root)

    # ---------------- EARLY (~48% height: Z -5.8 to ~3.0) ----------------
    bm_sl_e = bmesh.new()
    bm_ed_e = bmesh.new()
    bm_cy_e = bmesh.new()
    bm_gd_e = bmesh.new()

    # Split lower obsidian roots (left/west and right/east separated by chasm)
    for sx, h_mod in ((-2.45, 0.2), (2.45, -0.3)):
        add_cylinder(bm_sl_e, Vector((sx, 0.0, -3.2 + h_mod)), 0.32, 2.55, 5.2, 8)
        add_cylinder(bm_sl_e, Vector((sx * 1.15, -0.6, -1.0)), 2.55, 3.25, 2.2, 9)
        add_cylinder(bm_ed_e, Vector((sx * 1.02, 0.0, 0.45)), 3.35, 3.05, 0.65, 10)
        # Underside stalactite shards
        add_cylinder(bm_sl_e, Vector((sx * 0.72, -1.3, -2.5)), 0.12, 0.78, 3.0, 7)
        add_cylinder(bm_sl_e, Vector((sx * 1.25, 1.1, -2.2)), 0.10, 0.68, 2.7, 7)

    # Starter fissure ribs glowing between the halves (NOT a flat slab)
    for k in range(3):
        z = -1.6 + k * 0.9
        add_box(bm_cy_e, Vector((0.0, -0.6 + k * 0.45, z)), (1.45, 0.22, 0.32))
    # Starter west/east landing ledges
    add_box(bm_ed_e, Vector((-4.8, -1.9, 0.75)), (2.4, 1.6, 0.42))
    add_box(bm_ed_e, Vector((4.8, -1.7, 0.75)), (2.2, 1.5, 0.42))
    # Starter crossover bridge
    add_box(bm_gd_e, Vector((0.0, -1.5, 0.95)), (3.4, 0.72, 0.20))

    # Starter low crystal pylons
    add_shard(bm_cy_e, Vector((-2.9, -0.4, 1.65)), 0.45, 2.2, Euler((0.08, -0.14, 0.3)))
    add_shard(bm_cy_e, Vector((2.8, 0.3, 1.45)), 0.42, 1.9, Euler((-0.06, 0.16, 0.8)))

    if stage_idx == 0:
        add_box(bm_ed_e, Vector((-2.5, 0.0, 1.6)), (1.7, 1.7, 1.9))
        add_box(bm_ed_e, Vector((2.5, 0.0, 1.35)), (1.5, 1.5, 1.4))
        add_shard(bm_cy_e, Vector((0.0, 0.0, 2.15)), 0.40, 2.1, Euler((0, 0, 0)))

    finish_bmesh(bm_sl_e, "EarlyObsidianBase", m_slate, col_early)
    finish_bmesh(bm_ed_e, "EarlySlateLedges", m_slate_lt, col_early)
    finish_bmesh(bm_cy_e, "EarlyCrystals", m_cyan, col_early)
    finish_bmesh(bm_gd_e, "EarlyGoldBridge", m_gold, col_early)

    # ---------------- MID (~72% height: Z to ~7.5) ----------------
    if stage_idx >= 1:
        bm_sl_m = bmesh.new()
        bm_ed_m = bmesh.new()
        bm_cy_m = bmesh.new()
        bm_cs_m = bmesh.new()
        bm_gd_m = bmesh.new()
        bm_slot_m = bmesh.new()

        # Twin rising faceted obsidian towers flanking the luminous chasm
        west_tiers = [(-2.65, 0.1, 2.6, 2.2, 2.0, 3.8), (-2.35, 0.2, 5.4, 1.85, 1.65, 2.8)]
        east_tiers = [(2.65, -0.1, 2.3, 2.1, 1.9, 3.3), (2.40, 0.0, 4.8, 1.72, 1.55, 2.4)]
        for x, y, z, r1, r2, h in west_tiers + east_tiers:
            add_cylinder(bm_sl_m, Vector((x, y, z)), r1, r2, h, 8)
            # Glowing arched doorway slots
            add_box(bm_slot_m, Vector((x, y - r1 * 0.88, z - 0.3)), (0.28, 0.14, 0.62))
            add_box(bm_slot_m, Vector((x + (0.65 if x < 0 else -0.65), y - r1 * 0.72, z + 0.55)), (0.24, 0.14, 0.48))
            # Crystal observation balconies
            b_side = -1.0 if x < 0 else 1.0
            add_box(bm_ed_m, Vector((x + b_side * (r1 + 0.42), y - 0.3, z + 0.4)), (0.95, 0.90, 0.22))
            add_box(bm_cs_m, Vector((x + b_side * (r1 + 0.82), y - 0.3, z + 0.58)), (0.12, 0.88, 0.26))

        # Deep carved luminous chasm: vertical glowing crystal ribs & stepped energy bridges (NO flat slab!)
        for k in range(6):
            yk = -1.4 + k * 0.55
            zk = 1.6 + (k % 3) * 1.45
            add_box(bm_cy_m, Vector((0.0, yk, zk)), (0.18, 0.26, 2.6 + (k % 2) * 0.8), Euler((0.0, rng.uniform(-0.14, 0.14), 0.0)))
        for z_b in (2.2, 3.8, 5.4):
            # Stepped energy bridge spanning West <-> East peaks
            add_box(bm_ed_m, Vector((0.0, -0.15, z_b)), (3.35, 0.68, 0.18))
            add_box(bm_cs_m, Vector((0.0, -0.45, z_b + 0.16)), (3.15, 0.08, 0.14))
            add_box(bm_cs_m, Vector((0.0, 0.15, z_b + 0.16)), (3.15, 0.08, 0.14))

        # First half of double-helix crossover sky-ramp
        add_helix_ramp(bm_ed_m, bm_sl_m, bm_gd_m, -2.2, 1.4, 24, 0.95, 4.95, 5.3, phase=0.0, include_gold_rail=(stage_idx == 3))
        add_helix_ramp(bm_ed_m, bm_sl_m, bm_cy_m, 0.9, 4.5, 24, 1.15, 5.15, 5.3, phase=math.pi, include_gold_rail=(stage_idx == 3))

        finish_bmesh(bm_sl_m, "MidTwinTowers_Slate", m_slate, col_mid)
        finish_bmesh(bm_ed_m, "MidBridgesAndBalconies", m_slate_lt, col_mid)
        finish_bmesh(bm_cy_m, "MidChasmRibs_Cyan", m_cyan, col_mid)
        finish_bmesh(bm_cs_m, "MidEnergyRails", m_cyan_soft, col_mid)
        finish_bmesh(bm_gd_m, "MidGoldRails", m_gold, col_mid)
        finish_bmesh(bm_slot_m, "MidDoorSlots", m_slot_glow, col_mid)

    # ---------------- LATE (~90% height: upper twin peaks + monolith sky_portal on WEST) ----------------
    if stage_idx >= 2:
        bm_sl_l = bmesh.new()
        bm_sv_l = bmesh.new()
        bm_cy_l = bmesh.new()
        bm_gd_l = bmesh.new()
        bm_vx_l = bmesh.new()
        bm_slot_l = bmesh.new()

        # Upper asymmetric peaks (West peak taller than East)
        add_cylinder(bm_sl_l, Vector((-2.15, 0.15, 8.2)), 1.68, 1.18, 3.6, 8)
        add_cylinder(bm_sl_l, Vector((2.20, -0.05, 7.2)), 1.52, 1.08, 3.1, 8)
        # Silver spire buttress ribs
        for x, z, h in ((-2.15, 8.2, 3.8), (2.20, 7.2, 3.3)):
            for i in range(4):
                a = i * (math.pi * 0.5) + 0.4
                add_box(bm_sv_l, Vector((x + 1.28 * math.cos(a), 1.28 * math.sin(a), z)), (0.18, 0.24, h), Euler((0, 0, a)))
            add_box(bm_slot_l, Vector((x, -1.28, z + 0.2)), (0.26, 0.16, 0.85))

        # Upper half of double-helix crossover sky-ramp
        add_helix_ramp(bm_sv_l, bm_sl_l, bm_gd_l, 1.4, 4.9, 22, 4.95, 8.65, 3.8, phase=0.0, include_gold_rail=(stage_idx == 3))
        add_helix_ramp(bm_sv_l, bm_sl_l, bm_cy_l, 4.5, 7.9, 22, 5.15, 8.50, 3.8, phase=math.pi, include_gold_rail=(stage_idx == 3))

        # East flank crystal condenser spire array
        add_cylinder(bm_sl_l, Vector((7.6, 1.4, 5.8)), 0.42, 1.35, 1.8, 8)
        add_shard(bm_cy_l, Vector((7.6, 1.4, 7.65)), 0.44, 2.8, Euler((0.0, -0.08, 0.2)))
        add_torus(bm_gd_l, Vector((7.6, 1.4, 7.2)), 0.92, 0.08, 20, 8, Euler((0.35, 0.22, 0.0)))

        # BESPOKE sky_portal — Diamond/Hexagonal Levitating Crystal Monolith Gate on WEST (-X)
        pp = SKY_PORTAL_POS
        prot = Euler((0.0, 0.0, 0.32), 'XYZ')
        p_mat = Matrix.Translation(pp) @ prot.to_matrix().to_4x4()

        # Hexagonal outer stone/obsidian frame built from 6 crisp monolith slabs
        hex_r = 2.65
        for i in range(6):
            a = (i / 6.0) * math.tau + math.pi / 6.0
            pos = p_mat @ Vector((hex_r * math.cos(a), 0.0, hex_r * math.sin(a)))
            rot_seg = prot.to_matrix().to_4x4() @ Euler((0.0, -a, 0.0), 'XYZ').to_matrix().to_4x4()
            add_box(bm_sl_l, pos, (0.72, 0.85, 2.92), rot_seg.to_euler())
            # Cyan edge trim
            pos_in = p_mat @ Vector(((hex_r - 0.38) * math.cos(a), 0.0, (hex_r - 0.38) * math.sin(a)))
            add_box(bm_cy_l, pos_in, (0.14, 0.92, 2.42), rot_seg.to_euler())

        # Deep midnight-indigo recessed vortex + 2 concentric glowing cyan inner rings inside hex gate
        v_rot = (prot.to_matrix().to_4x4() @ Euler((math.pi * 0.5, 0.0, 0.0)).to_matrix().to_4x4()).to_euler()
        add_cylinder(bm_vx_l, p_mat @ Vector((0.0, 0.08, 0.0)), 2.12, 2.12, 0.16, 6, v_rot)
        add_torus(bm_sv_l, p_mat @ Vector((0.0, -0.05, 0.0)), 2.24, 0.11, 6, 8, v_rot)
        add_torus(bm_cy_l, p_mat @ Vector((0.0, -0.11, 0.0)), 1.66, 0.095, 18, 8, v_rot)
        add_torus(bm_slot_l, p_mat @ Vector((0.0, -0.17, 0.0)), 1.02, 0.08, 18, 8, v_rot)
        add_shard(bm_slot_l, p_mat @ Vector((0.0, -0.20, 0.0)), 0.24, 0.72, prot, segs=4)
        # Levitating lower crystal ballast shard
        add_shard(bm_cy_l, pp + Vector((0, 0, -3.55)), 0.52, 1.85, prot)

        # 4 glowing crystal receiver sockets around gate
        for sx, sz in ((-2.95, 1.25), (2.95, 1.25), (-2.95, -1.25), (2.95, -1.25)):
            spos = p_mat @ Vector((sx, 0.0, sz))
            add_shard(bm_cy_l, spos, 0.24, 1.05, prot)
            add_box(bm_gd_l, spos, (0.36, 0.36, 0.22), prot)

        finish_bmesh(bm_sl_l, "LateUpperPeaks_Slate", m_slate, col_late)
        finish_bmesh(bm_sv_l, "LateSilverButtresses", m_silver, col_late, smooth=True)
        finish_bmesh(bm_cy_l, "LateCrystalArray", m_cyan, col_late)
        finish_bmesh(bm_gd_l, "LateGoldRings", m_gold, col_late, smooth=True)
        finish_bmesh(bm_vx_l, "SkyPortal_Vortex_B", m_indigo_vortex, col_late)
        finish_bmesh(bm_slot_l, "LateDoorSlots", m_slot_glow, col_late)

    # ---------------- ASCENDED (100% height: twin-needle crystalline star-spire + vertical cyan vortex halo) ----------------
    if stage_idx >= 3:
        bm_sv_a = bmesh.new()
        bm_cy_a = bmesh.new()
        bm_gd_a = bmesh.new()
        bm_halo_a = bmesh.new()

        # Soaring twin-needle crystalline star-spires crowning West & East peaks
        add_cylinder(bm_sv_a, Vector((-2.15, 0.15, 12.6)), 0.72, 0.06, 5.8, 6, Euler((0.0, 0.05, 0.0)))
        add_cylinder(bm_cy_a, Vector((-2.15, 0.15, 12.1)), 0.88, 0.12, 3.6, 6, Euler((0.0, 0.05, 0.52)))
        add_cylinder(bm_sv_a, Vector((2.20, -0.05, 11.4)), 0.65, 0.06, 5.2, 6, Euler((0.0, -0.06, 0.0)))
        add_cylinder(bm_cy_a, Vector((2.20, -0.05, 10.9)), 0.80, 0.11, 3.2, 6, Euler((0.0, -0.06, 0.52)))

        # 3D beveled layered crystalline halo with inner floating arc segments
        halo_c = Vector((0.0, 0.05, 10.85))
        halo_mat = Matrix.Translation(halo_c) @ Euler((math.pi * 0.5, 0.0, 0.12), 'XYZ').to_matrix().to_4x4()
        halo_rot = halo_mat.to_euler()
        # Outer beveled faceted silver-crystalline frame ring (6-sided minor profile for crisp facets)
        add_torus(bm_sv_a, halo_c, 1.92, 0.17, 16, 6, halo_rot)
        # Mid luminous cyan layered ring offset in depth
        add_torus(bm_cy_a, halo_mat @ Vector((0.0, 0.0, -0.14)), 1.66, 0.11, 18, 6, halo_rot)
        add_torus(bm_halo_a, halo_mat @ Vector((0.0, 0.0, 0.12)), 1.62, 0.075, 18, 6, halo_rot)
        # Outer tilted astral gold collar
        add_torus(bm_gd_a, halo_c, 2.28, 0.085, 32, 8, Euler((math.pi * 0.5, 0.25, 0.12)))
        # 4 inner floating curved arc segments
        for ai in range(4):
            a_off = ai * (math.pi * 0.5) + 0.18
            arc_rot = (halo_mat @ Euler((0.0, 0.0, a_off)).to_matrix().to_4x4()).to_euler()
            add_torus(bm_cy_a, halo_c, 1.24, 0.065, 8, 6, arc_rot, arc=math.pi * 0.30)
            # Small silver connector facets between outer & inner rings
            node_p = halo_mat @ Vector((1.84 * math.cos(a_off), 1.84 * math.sin(a_off), 0.0))
            add_box(bm_sv_a, node_p, (0.28, 0.20, 0.30), arc_rot)
        # Inner hovering astral diamond core
        add_shard(bm_halo_a, halo_c, 0.52, 2.1, Euler((0.0, 0.0, 0.4)), segs=4)

        # Diagonal crystal crown ribs framing the halo
        for sx in (-1.0, 1.0):
            add_shard(bm_cy_a, halo_c + Vector((sx * 2.15, 0.0, 1.55)), 0.22, 1.9, Euler((0.0, sx * -0.45, 0.0)))
            add_shard(bm_cy_a, halo_c + Vector((sx * 2.05, 0.0, -1.35)), 0.20, 1.6, Euler((0.0, sx * 0.45, 0.0)))

        finish_bmesh(bm_sv_a, "AscendedTwinNeedles_Silver", m_silver, col_asc)
        finish_bmesh(bm_cy_a, "AscendedCrystalShards", m_cyan, col_asc)
        finish_bmesh(bm_gd_a, "AscendedAstralRing_Gold", m_gold, col_asc, smooth=True)
        finish_bmesh(bm_halo_a, "AscendedVortexHalo", m_slot_glow, col_asc, smooth=False)

    # Lighting (dramatic twilight key + crisp cyan chasm bounce + silver rim)
    key = bpy.data.lights.new("MoonKey", type='SUN')
    key.energy = 3.2
    key.color = (0.78, 0.88, 1.0)
    key.angle = math.radians(2.0)
    key_obj = bpy.data.objects.new("MoonKey", key)
    key_obj.rotation_euler = Euler((math.radians(52), math.radians(-18), math.radians(-42)), 'XYZ')
    bpy.context.scene.collection.objects.link(key_obj)

    rim = bpy.data.lights.new("AquaRim", type='AREA')
    rim.energy = 520.0
    rim.color = (0.28, 0.88, 1.0)
    rim.size = 14.0
    rim_obj = bpy.data.objects.new("AquaRim", rim)
    rim_obj.location = Vector((12.0, 15.0, 12.0))
    rim_obj.rotation_euler = (Vector((0, 0, 5.0)) - rim_obj.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(rim_obj)

    fill = bpy.data.lights.new("CobaltFill", type='AREA')
    fill.energy = 340.0
    fill.color = (0.48, 0.64, 0.96)
    fill.size = 14.0
    fill_obj = bpy.data.objects.new("CobaltFill", fill)
    fill_obj.location = Vector((-13.0, -14.0, 8.0))
    fill_obj.rotation_euler = (Vector((0, 0, 5.0)) - fill_obj.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(fill_obj)

    if stage_idx >= 1:
        chasm_pt = bpy.data.lights.new("ChasmGlow", type='POINT')
        chasm_pt.energy = 450.0
        chasm_pt.color = (0.14, 0.92, 1.0)
        chasm_pt.shadow_soft_size = 1.6
        chasm_obj = bpy.data.objects.new("ChasmGlow", chasm_pt)
        chasm_obj.location = Vector((0.0, -0.4, 4.2))
        bpy.context.scene.collection.objects.link(chasm_obj)

    world = bpy.data.worlds.new("WorldB")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.16, 0.30, 0.56, 1.0)
        bg.inputs["Strength"].default_value = 0.62
    bpy.context.scene.world = world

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
    lens_mm: float = 40.0,
    sensor_width: float = 36.0,
) -> tuple[Vector, Vector, float]:
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    center = Vector(((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5))

    vdir = view_dir.normalized()
    hfov = 2.0 * math.atan((sensor_width * 0.5) / lens_mm)
    vfov = 2.0 * math.atan(math.tan(hfov * 0.5) / aspect)
    tan_h, tan_v = math.tan(hfov * 0.5), math.tan(vfov * 0.5)

    target = center.copy()
    dist = 34.0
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
        dist *= max(v_span / fill_target, u_span / 0.88)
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


def build_sky_gradient_b(w: int, h: int) -> np.ndarray:
    """Smooth float64 dithered deep-cobalt-to-aqua twilight gradient with soft horizon glow."""
    y = np.linspace(0.0, 1.0, h, dtype=np.float64)[:, None]
    x = np.linspace(0.0, 1.0, w, dtype=np.float64)[None, :]

    top = np.array([10.0, 18.0, 50.0], dtype=np.float64)
    mid = np.array([22.0, 50.0, 96.0], dtype=np.float64)
    bot = np.array([58.0, 136.0, 160.0], dtype=np.float64)

    t1 = np.clip(y / 0.56, 0.0, 1.0)[..., None]
    t2 = np.clip((y - 0.56) / 0.44, 0.0, 1.0)[..., None]
    sky = np.where(y[..., None] < 0.56, top * (1.0 - t1) + mid * t1, mid * (1.0 - t2) + bot * t2)

    glow = np.exp(-(((x - 0.52) / 0.36) ** 2 + ((y - 0.68) / 0.28) ** 2))[..., None]
    sky = sky + glow * np.array([20.0, 52.0, 58.0], dtype=np.float64)

    rng = np.random.default_rng(19)
    return np.clip(sky + rng.uniform(-0.48, 0.48, size=sky.shape), 0.0, 255.0)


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
    draw.rounded_rectangle(rect, radius=6, fill=(8, 16, 38, 224), outline=(58, 212, 232, 235), width=1)
    draw.text((x + px, y + py - bbox[1]), text, font=font, fill=(238, 252, 255, 255))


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
    meta = build_option_b(stage)
    apply_camera(cam_loc, cam_target, lens_mm)
    configure_cycles(res, samples)
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp_png = tf.name
    try:
        bpy.context.scene.render.filepath = tmp_png
        bpy.ops.render.render(write_still=True)
        img, vfill = composite_over_sky(tmp_png, build_sky_gradient_b)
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
    hero_view = Vector((-0.24, -0.94, 0.28)).normalized()
    evo_view = Vector((-0.26, -0.92, 0.30)).normalized()

    if meta_only:
        stages_meta = {s: build_option_b(s) for s in STAGES}
        print("QA_META:" + json.dumps({"option": "B", "stages": stages_meta, "sky_portal_pos": [round(x, 3) for x in SKY_PORTAL_POS]}))
        return

    # Compute LOCKED cameras from ASCENDED mesh vertices
    build_option_b("ASCENDED")
    asc_pts = gather_scene_points()
    evo_cam_loc, evo_cam_target, evo_lens = compute_camera_fit(asc_pts, evo_view, aspect=QUAD_SIZE[0] / QUAD_SIZE[1], fill_target=0.76, lens_mm=40.0)
    hero_cam_loc, hero_cam_target, hero_lens = compute_camera_fit(asc_pts, hero_view, aspect=HERO_SIZE[0] / HERO_SIZE[1], fill_target=0.73, lens_mm=40.0)

    evo_canvas = Image.new("RGBA", HERO_SIZE, (10, 18, 42, 255))
    draw = ImageDraw.Draw(evo_canvas)
    font = load_label_font(12)
    stages_meta = {}

    positions = [(0, 0), (QUAD_SIZE[0], 0), (0, QUAD_SIZE[1]), (QUAD_SIZE[0], QUAD_SIZE[1])]
    for stage, (qx, qy) in zip(STAGES, positions):
        qimg, meta, _ = render_stage_to_image(stage, QUAD_SIZE, EVO_SAMPLES, evo_cam_loc, evo_cam_target, evo_lens)
        stages_meta[stage] = meta
        evo_canvas.paste(qimg.convert("RGBA"), (qx, qy))
        add_corner_pill(draw, qx + 8, qy + 8, stage, font)

    draw.line([(QUAD_SIZE[0], 0), (QUAD_SIZE[0], HERO_SIZE[1])], fill=(90, 200, 224, 120), width=1)
    draw.line([(0, QUAD_SIZE[1]), (HERO_SIZE[0], QUAD_SIZE[1])], fill=(90, 200, 224, 120), width=1)
    evo_bytes = save_progressive_jpeg(evo_canvas.convert("RGB"), OUT_EVO)

    hero_img, hero_meta, hero_vfill = render_stage_to_image("ASCENDED", HERO_SIZE, HERO_SAMPLES, hero_cam_loc, hero_cam_target, hero_lens)
    hero_bytes = save_progressive_jpeg(hero_img, OUT_HERO)

    out_meta = {
        "option": "B",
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
