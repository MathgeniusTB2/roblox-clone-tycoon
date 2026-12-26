"""Option C — Brutalist Volcanic Ziggurat Caldera Mountain (Round 3, from scratch).

Blender 3.4 & 5.x compatible headless generator producing:
  - option_c_hero.jpg       (640x360 progressive RGB JPEG, <= 35,000 B)
  - option_c_evolution.jpg  (640x360 2x2 grid: EARLY, MID, LATE, ASCENDED)

Usage:
  blender --background --python option_c.py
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
OUT_HERO = os.path.join(SCRIPT_DIR, "option_c_hero.jpg")
OUT_EVO = os.path.join(SCRIPT_DIR, "option_c_evolution.jpg")

STAGES = ("EARLY", "MID", "LATE", "ASCENDED")
# UPPER-WEST / NORTH-WEST (-X, +Y) — completely clear of east-flank exhaust stacks (+X)
SKY_PORTAL_POS = Vector((-8.5, 8.5, 10.6))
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
    color=(0.18, 0.16, 0.16),
    roughness: float = 0.62,
    metallic: float = 0.0,
    emission=None,
    emission_strength: float = 0.0,
    specular: float = 0.48,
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
    segments: int = 6,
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
    major_seg: int = 24,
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


def add_hex_bastion_ring(
    bm_wall: bmesh.types.BMesh,
    bm_copper: bmesh.types.BMesh,
    bm_slit: bmesh.types.BMesh,
    center: Vector,
    radius: float,
    height: float,
    thickness: float = 1.05,
    sides: int = 6,
) -> None:
    """Open hexagonal ziggurat wall enclosing the molten caldera core with forge slits & bastions."""
    for i in range(sides):
        a0 = (i / sides) * math.tau
        a1 = ((i + 1) / sides) * math.tau
        am = (a0 + a1) * 0.5
        edge_len = 2.0 * radius * math.sin(math.pi / sides) * 1.08
        pos = center + Vector((radius * math.cos(am), radius * math.sin(am), 0.0))
        rot = Euler((0.0, 0.0, am + math.pi * 0.5), 'XYZ')
        add_box(bm_wall, pos, (edge_len, thickness, height), rot)
        # Riveted copper cornice cap
        add_box(bm_copper, pos + Vector((0, 0, height * 0.5 + 0.12)), (edge_len * 1.02, thickness * 1.10, 0.22), rot)
        # Corner bastion buttress
        cp = center + Vector(((radius + 0.22) * math.cos(a0), (radius + 0.22) * math.sin(a0), -0.05))
        add_box(bm_wall, cp, (0.95, 0.95, height * 1.08), Euler((0, 0, a0)))
        # Glowing recessed forge slits
        out_dir = Vector((math.cos(am), math.sin(am), 0.0))
        for off in (-0.32, 0.32):
            tan_dir = Vector((-math.sin(am), math.cos(am), 0.0))
            sp = pos + out_dir * (thickness * 0.51) + tan_dir * (edge_len * off * 0.55)
            add_box(bm_slit, sp, (edge_len * 0.18, 0.10, height * 0.30), rot)


def add_cw_armored_ramp(
    bm_stone: bmesh.types.BMesh,
    bm_copper: bmesh.types.BMesh,
    bm_glow: bmesh.types.BMesh,
    theta_start: float,
    theta_end: float,
    steps: int,
    r_func,
    z_func,
    width: float = 1.15,
    include_glow: bool = False,
) -> None:
    """CW armored stone-and-copper spiral rampway with heavy side embrasures."""
    for i in range(steps):
        t0, t1 = i / steps, (i + 1) / steps
        th0 = theta_start + (theta_end - theta_start) * t0
        th1 = theta_start + (theta_end - theta_start) * t1
        p0 = Vector((r_func(t0) * math.cos(th0), r_func(t0) * math.sin(th0), z_func(t0)))
        p1 = Vector((r_func(t1) * math.cos(th1), r_func(t1) * math.sin(th1), z_func(t1)))
        mid = (p0 + p1) * 0.5
        seg = p1 - p0
        seg_len = seg.length
        yaw = math.atan2(seg.y, seg.x)
        pitch = -math.atan2(seg.z, math.hypot(seg.x, seg.y))
        rot = Euler((0.0, pitch, yaw), 'XYZ')
        rad = Vector((mid.x, mid.y, 0.0)).normalized()

        add_box(bm_stone, mid, (seg_len * 1.08, width, 0.38), rot)
        # Outer armored copper bulkhead parapet
        add_box(bm_copper, mid + rad * (width * 0.48) + Vector((0, 0, 0.24)), (seg_len * 1.06, 0.20, 0.42), rot)
        if include_glow:
            add_box(bm_glow, mid + rad * (width * 0.60) + Vector((0, 0, 0.22)), (seg_len * 1.02, 0.08, 0.11), rot)
        if i % 3 == 0:
            add_box(bm_stone, mid + Vector((0, 0, -0.78)), (0.58, 0.58, 1.35), Euler((0, 0, yaw)))


# ---------------------------------------------------------------------------
# Stage geometry builder
# ---------------------------------------------------------------------------
def build_option_c(stage: str) -> dict:
    assert stage in STAGES
    stage_idx = STAGES.index(stage)
    clear_scene()
    rng = random.Random(303)

    # Materials — RICH ORANGE-AMBER molten core (NOT butter-yellow!)
    m_basalt = make_material("VolcanicBasalt", (0.14, 0.13, 0.14), roughness=0.76, metallic=0.12)
    m_basalt_mid = make_material("BasaltBlocks", (0.21, 0.19, 0.19), roughness=0.68, metallic=0.18)
    m_iron = make_material("ForgedIron", (0.18, 0.20, 0.23), roughness=0.44, metallic=0.82)
    m_copper = make_material("HammeredCopper", (0.72, 0.34, 0.15), roughness=0.34, metallic=0.86)
    m_brass = make_material("ExhaustBrass", (0.78, 0.56, 0.20), roughness=0.32, metallic=0.86)
    m_magma = make_material(
        "MoltenCrucible",
        (0.85, 0.14, 0.01),
        roughness=0.18,
        emission=(1.0, 0.18, 0.01),
        emission_strength=1.95,
    )
    m_forge_slit = make_material(
        "ForgeSlit",
        (0.92, 0.18, 0.02),
        roughness=0.20,
        emission=(1.0, 0.20, 0.02),
        emission_strength=1.85,
    )
    m_vortex = make_material(
        "StargateVortex",
        (0.08, 0.015, 0.012),
        roughness=0.16,
        emission=(0.18, 0.025, 0.008),
        emission_strength=0.90,
    )
    m_vortex_amber = make_material(
        "StargateAmberRing",
        (1.0, 0.34, 0.04),
        roughness=0.12,
        emission=(1.0, 0.36, 0.03),
        emission_strength=2.95,
    )

    col_root = make_collection("OptionC_Hub")
    col_early = make_collection("Stage_EARLY", col_root)
    col_mid = make_collection("Stage_MID", col_root)
    col_late = make_collection("Stage_LATE", col_root)
    col_asc = make_collection("Stage_ASCENDED", col_root)

    # ---------------- EARLY (~46% height: Z -5.6 to ~2.8) ----------------
    bm_bs_e = bmesh.new()
    bm_ir_e = bmesh.new()
    bm_cp_e = bmesh.new()
    bm_mg_e = bmesh.new()

    # Floating hexagonal basalt underside pedestal
    add_cylinder(bm_bs_e, Vector((0, 0, -4.1)), 0.45, 2.75, 2.8, 6)
    add_cylinder(bm_bs_e, Vector((0, 0, -1.8)), 2.75, 5.85, 2.2, 6)
    add_cylinder(bm_bs_e, Vector((0, 0, -0.15)), 5.85, 6.45, 1.35, 6)
    # Jagged volcanic rock spurs hanging beneath
    for i in range(6):
        a = i * (math.tau / 6.0) + 0.5
        rad = rng.uniform(2.6, 4.4)
        h = rng.uniform(2.0, 3.4)
        add_cylinder(bm_bs_e, Vector((rad * math.cos(a), rad * math.sin(a), -1.8 - h * 0.4)), 0.14, 0.85, h, 6)

    # First stepped hexagonal bastion ring enclosing shallow molten crucible pit
    add_hex_bastion_ring(bm_bs_e, bm_cp_e, bm_mg_e, Vector((0, 0, 1.15)), radius=5.45, height=1.35, thickness=1.15, sides=6)
    # Molten rich orange-amber caldera core
    add_cylinder(bm_mg_e, Vector((0, 0, 1.05)), 4.6, 4.5, 0.35, 18)

    # Starter south landing dock & armored staircase
    add_box(bm_ir_e, Vector((0.0, -6.5, 0.55)), (3.4, 1.85, 0.65))
    for s in range(4):
        add_box(bm_bs_e, Vector((0.0, -5.6 + s * 0.32, 0.90 + s * 0.22)), (1.7, 0.38, 0.25))

    # Starter CW rampway stub (going clockwise: decreasing angle!)
    add_cw_armored_ramp(
        bm_bs_e,
        bm_cp_e,
        bm_mg_e,
        theta_start=-math.pi * 0.52,
        theta_end=-math.pi * 0.88,
        steps=8,
        r_func=lambda t: 6.4 - 0.3 * t,
        z_func=lambda t: 0.95 + 1.05 * t,
        width=1.15,
    )

    if stage_idx == 0:
        add_cylinder(bm_cp_e, Vector((0, 0, 1.55)), 1.65, 1.35, 0.85, 6)
        add_cylinder(bm_mg_e, Vector((0, 0, 2.25)), 0.65, 0.45, 0.65, 6)

    finish_bmesh(bm_bs_e, "EarlyBasaltBase", m_basalt, col_early)
    finish_bmesh(bm_ir_e, "EarlyIronDock", m_iron, col_early)
    finish_bmesh(bm_cp_e, "EarlyCopperTrim", m_copper, col_early)
    finish_bmesh(bm_mg_e, "EarlyMagmaCore", m_magma, col_early)

    # ---------------- MID (~70% height: Z to ~6.6) ----------------
    if stage_idx >= 1:
        bm_bs_m = bmesh.new()
        bm_bm_m = bmesh.new()
        bm_cp_m = bmesh.new()
        bm_sl_m = bmesh.new()

        # Stepped ziggurat bastion tiers
        add_hex_bastion_ring(bm_bs_m, bm_cp_m, bm_sl_m, Vector((0, 0, 2.85)), radius=4.65, height=1.85, thickness=1.05, sides=6)
        add_hex_bastion_ring(bm_bm_m, bm_cp_m, bm_sl_m, Vector((0, 0, 4.75)), radius=3.85, height=1.80, thickness=0.98, sides=6)

        # Continuing CW armored stone-and-copper spiral rampway
        add_cw_armored_ramp(
            bm_bm_m,
            bm_cp_m,
            bm_sl_m,
            theta_start=-math.pi * 0.88,
            theta_end=-math.pi * 2.15,
            steps=24,
            r_func=lambda t: 6.1 - 1.95 * t,
            z_func=lambda t: 2.0 + 3.45 * t,
            width=1.12,
            include_glow=(stage_idx == 3),
        )

        # Inner glowing molten column rising inside caldera
        add_cylinder(bm_sl_m, Vector((0, 0, 3.35)), 2.85, 2.35, 3.9, 12)

        finish_bmesh(bm_bs_m, "MidZigguratLower", m_basalt, col_mid)
        finish_bmesh(bm_bm_m, "MidZigguratUpper", m_basalt_mid, col_mid)
        finish_bmesh(bm_cp_m, "MidCopperRamp", m_copper, col_mid)
        finish_bmesh(bm_sl_m, "MidForgeSlits", m_forge_slit, col_mid)

    # ---------------- LATE (~90% height: upper caldera rim + east brass exhaust stacks + NW stargate portal) ----------------
    if stage_idx >= 2:
        bm_bm_l = bmesh.new()
        bm_ir_l = bmesh.new()
        bm_cp_l = bmesh.new()
        bm_br_l = bmesh.new()
        bm_sl_l = bmesh.new()
        bm_vx_l = bmesh.new()

        # Upper caldera bastion rim
        add_hex_bastion_ring(bm_bm_l, bm_cp_l, bm_sl_l, Vector((0, 0, 6.75)), radius=3.15, height=1.95, thickness=0.92, sides=6)
        # Upper CW armored ramp completing ascent
        add_cw_armored_ramp(
            bm_bm_l,
            bm_cp_l,
            bm_sl_l,
            theta_start=-math.pi * 2.15,
            theta_end=-math.pi * 2.95,
            steps=16,
            r_func=lambda t: 4.15 - 1.05 * t,
            z_func=lambda t: 5.45 + 2.35 * t,
            width=1.02,
            include_glow=(stage_idx == 3),
        )

        # EAST FLANK (+X): Twin flared brass exhaust stacks (completely separated from NW sky_portal!)
        for sy, tilt in ((-1.15, 0.08), (1.15, -0.06)):
            base_p = Vector((6.25, sy, 3.8))
            st_rot = Euler((tilt, 0.08, 0.0), 'XYZ')
            add_box(bm_ir_l, base_p + Vector((0, 0, -1.2)), (2.1, 1.55, 2.8))
            add_cylinder(bm_br_l, base_p + Vector((0.35, 0, 1.95)), 0.72, 0.56, 3.8, 12, st_rot)
            # Flared upper nozzle crown
            nozzle_c = base_p + Vector((0.52, 0, 4.15))
            add_cylinder(bm_cp_l, nozzle_c, 0.58, 0.96, 0.85, 12, st_rot)
            # Dark recessed flue mouth + brass rim collar + glowing orange vent ring + brass grate bars
            top_c = base_p + Vector((0.56, 0, 4.58))
            add_cylinder(bm_ir_l, top_c + Vector((0, 0, -0.04)), 0.78, 0.78, 0.10, 12, st_rot)
            add_torus(bm_br_l, top_c + Vector((0, 0, 0.03)), 0.88, 0.09, 16, 8, st_rot)
            add_torus(bm_sl_l, top_c + Vector((0, 0, 0.04)), 0.60, 0.075, 16, 8, st_rot)
            add_torus(bm_sl_l, top_c + Vector((0, 0, 0.05)), 0.30, 0.055, 12, 8, st_rot)
            for gi in range(3):
                ga = (gi / 3.0) * math.pi
                g_rot = (st_rot.to_matrix().to_4x4() @ Euler((0.0, 0.0, ga)).to_matrix().to_4x4()).to_euler()
                add_box(bm_br_l, top_c + Vector((0, 0, 0.06)), (1.58, 0.09, 0.08), g_rot)

        # BESPOKE sky_portal — Heavy Octagonal Iron-and-Copper Stargate Ring at UPPER-WEST/NW (-8.5, 8.5, 10.6)
        pp = SKY_PORTAL_POS
        prot = Euler((0.0, 0.0, 0.42), 'XYZ')
        p_mat = Matrix.Translation(pp) @ prot.to_matrix().to_4x4()
        bm_vx_amb = bmesh.new()

        oct_r = 2.55
        for i in range(8):
            a = (i / 8.0) * math.tau
            pos = p_mat @ Vector((oct_r * math.cos(a), 0.0, oct_r * math.sin(a)))
            r_seg = (prot.to_matrix().to_4x4() @ Euler((0.0, -a, 0.0)).to_matrix().to_4x4()).to_euler()
            add_box(bm_ir_l, pos, (0.76, 0.95, 2.08), r_seg)
            # Riveted copper outer collar plate
            pos_out = p_mat @ Vector(((oct_r + 0.34) * math.cos(a), 0.0, (oct_r + 0.34) * math.sin(a)))
            add_box(bm_cp_l, pos_out, (0.20, 0.72, 1.48), r_seg)

        # Deep crimson-obsidian recessed aperture + concentric glowing amber-orange inner vortex rings
        v_rot = (prot.to_matrix().to_4x4() @ Euler((math.pi * 0.5, 0.0, 0.0)).to_matrix().to_4x4()).to_euler()
        add_cylinder(bm_vx_l, p_mat @ Vector((0.0, 0.08, 0.0)), 2.06, 2.06, 0.18, 12, v_rot)
        add_torus(bm_cp_l, p_mat @ Vector((0.0, -0.05, 0.0)), 2.16, 0.14, 16, 8, v_rot)
        add_torus(bm_vx_amb, p_mat @ Vector((0.0, -0.10, 0.0)), 1.66, 0.11, 20, 8, v_rot)
        add_torus(bm_vx_amb, p_mat @ Vector((0.0, -0.16, 0.0)), 1.12, 0.085, 18, 8, v_rot)
        add_torus(bm_br_l, p_mat @ Vector((0.0, -0.20, 0.0)), 0.68, 0.06, 16, 8, v_rot)
        add_cylinder(bm_vx_amb, p_mat @ Vector((0.0, -0.22, 0.0)), 0.28, 0.28, 0.08, 12, v_rot)
        # 4 heavy copper/iron anchor clamp struts
        for a in (math.pi * 0.25, math.pi * 0.75, math.pi * 1.25, math.pi * 1.75):
            sp = p_mat @ Vector((3.08 * math.cos(a), 0.0, 3.08 * math.sin(a)))
            add_box(bm_br_l, sp, (0.58, 0.58, 0.58), prot)

        finish_bmesh(bm_bm_l, "LateUpperCaldera", m_basalt_mid, col_late)
        finish_bmesh(bm_ir_l, "LateIronBastions", m_iron, col_late)
        finish_bmesh(bm_cp_l, "LateCopperPlating", m_copper, col_late)
        finish_bmesh(bm_br_l, "LateBrassStacks", m_brass, col_late, smooth=True)
        finish_bmesh(bm_sl_l, "LateForgeGlow", m_forge_slit, col_late)
        finish_bmesh(bm_vx_l, "SkyPortal_Vortex_C", m_vortex, col_late)
        finish_bmesh(bm_vx_amb, "SkyPortal_VortexRings_Amber_C", m_vortex_amber, col_late, smooth=True)

    # ---------------- ASCENDED (100% height: colossal tiered hex copper furnace crown ring + 4 iron gantry arms + forge beacon) ----------------
    if stage_idx >= 3:
        bm_cp_a = bmesh.new()
        bm_ir_a = bmesh.new()
        bm_br_a = bmesh.new()
        bm_mg_a = bmesh.new()

        crown_z = 8.45
        # Tiered hexagonal hammered-copper furnace crown ring
        add_torus(bm_cp_a, Vector((0, 0, crown_z)), 2.95, 0.38, 6, 8)
        add_torus(bm_br_a, Vector((0, 0, crown_z + 0.52)), 2.65, 0.22, 6, 8)
        add_torus(bm_ir_a, Vector((0, 0, crown_z - 0.42)), 3.15, 0.24, 6, 8)

        # 4 angled forged-iron gantry arms lifting the glowing orange-amber forge beacon
        beacon_c = Vector((0.0, 0.0, crown_z + 4.35))
        for i in range(4):
            ang = i * (math.pi * 0.5) + math.pi * 0.25
            base = Vector((2.95 * math.cos(ang), 2.95 * math.sin(ang), crown_z + 0.15))
            top = Vector((0.92 * math.cos(ang), 0.92 * math.sin(ang), beacon_c.z + 0.18))
            mid = (base + top) * 0.5
            vec = top - base
            yaw = math.atan2(vec.y, vec.x)
            pitch = -math.atan2(vec.z, math.hypot(vec.x, vec.y))
            rot = Euler((0.0, pitch, yaw), 'XYZ')
            add_box(bm_ir_a, mid, (vec.length * 1.04, 0.34, 0.42), rot)
            add_box(bm_cp_a, mid + Vector((0, 0, 0.20)), (vec.length * 0.85, 0.18, 0.14), rot)
            # Heavy anchor block
            add_box(bm_br_a, base, (0.72, 0.72, 0.72), Euler((0, 0, ang)))

        # Glowing orange-amber forge beacon suspended squarely between the 4 gantry arms
        add_cylinder(bm_mg_a, beacon_c, 0.96, 0.96, 1.35, 6)
        add_torus(bm_cp_a, beacon_c + Vector((0, 0, 0.72)), 1.08, 0.14, 6, 8)
        add_torus(bm_cp_a, beacon_c + Vector((0, 0, -0.72)), 1.08, 0.14, 6, 8)
        # Crown exhaust vent cap
        add_cylinder(bm_ir_a, beacon_c + Vector((0, 0, 1.15)), 1.25, 0.58, 0.55, 6)

        finish_bmesh(bm_cp_a, "AscendedCopperCrown", m_copper, col_asc)
        finish_bmesh(bm_ir_a, "AscendedIronGantries", m_iron, col_asc)
        finish_bmesh(bm_br_a, "AscendedBrassRings", m_brass, col_asc)
        finish_bmesh(bm_mg_a, "AscendedForgeBeacon", m_magma, col_asc)

    # Lighting: cool slate dusk key + underside sky-blue rim + strong warm orange-amber caldera bounce
    key = bpy.data.lights.new("DuskKey", type='SUN')
    key.energy = 3.5
    key.color = (0.78, 0.86, 1.0)
    key.angle = math.radians(2.2)
    key_obj = bpy.data.objects.new("DuskKey", key)
    key_obj.rotation_euler = Euler((math.radians(50), math.radians(18), math.radians(-34)), 'XYZ')
    bpy.context.scene.collection.objects.link(key_obj)

    fill = bpy.data.lights.new("SlateFill", type='AREA')
    fill.energy = 520.0
    fill.color = (0.64, 0.76, 1.0)
    fill.size = 15.0
    fill_obj = bpy.data.objects.new("SlateFill", fill)
    fill_obj.location = Vector((-14.0, -14.0, 9.0))
    fill_obj.rotation_euler = (Vector((0, 0, 4.5)) - fill_obj.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(fill_obj)

    rim = bpy.data.lights.new("CopperRim", type='AREA')
    rim.energy = 420.0
    rim.color = (1.0, 0.62, 0.34)
    rim.size = 12.0
    rim_obj = bpy.data.objects.new("CopperRim", rim)
    rim_obj.location = Vector((14.0, 10.0, 11.0))
    rim_obj.rotation_euler = (Vector((0, 0, 6.0)) - rim_obj.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(rim_obj)

    # Cool sky-blue underside rim light so dark basalt spurs, carved tiers & south stairs pop cleanly
    under_rim = bpy.data.lights.new("CoolUndersideRim", type='AREA')
    under_rim.energy = 680.0
    under_rim.color = (0.56, 0.78, 1.0)
    under_rim.size = 16.0
    under_obj = bpy.data.objects.new("CoolUndersideRim", under_rim)
    under_obj.location = Vector((-12.0, -10.0, -7.5))
    under_obj.rotation_euler = (Vector((0.0, -1.5, 0.5)) - under_obj.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(under_obj)

    # Warm amber point lights illuminating inner caldera walls
    for z_pt, energy in ((2.6, 560.0), (5.8, 490.0)):
        pt = bpy.data.lights.new(f"CalderaAmber_{z_pt}", type='POINT')
        pt.energy = energy
        pt.color = (1.0, 0.34, 0.06)
        pt.shadow_soft_size = 1.4
        pt_obj = bpy.data.objects.new(f"CalderaAmber_{z_pt}", pt)
        pt_obj.location = Vector((0.0, -0.4, z_pt))
        bpy.context.scene.collection.objects.link(pt_obj)

    world = bpy.data.worlds.new("WorldC")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.34, 0.42, 0.62, 1.0)
        bg.inputs["Strength"].default_value = 0.88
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
    dist = 36.0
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


def build_sky_gradient_c(w: int, h: int) -> np.ndarray:
    """Smooth float64 dithered steel-blue-to-slate-indigo dusk gradient (lifted for crisp basalt figure-ground separation)."""
    y = np.linspace(0.0, 1.0, h, dtype=np.float64)[:, None]
    x = np.linspace(0.0, 1.0, w, dtype=np.float64)[None, :]

    top = np.array([34.0, 48.0, 88.0], dtype=np.float64)
    mid = np.array([62.0, 86.0, 130.0], dtype=np.float64)
    bot = np.array([116.0, 134.0, 166.0], dtype=np.float64)

    t1 = np.clip(y / 0.56, 0.0, 1.0)[..., None]
    t2 = np.clip((y - 0.56) / 0.44, 0.0, 1.0)[..., None]
    sky = np.where(y[..., None] < 0.56, top * (1.0 - t1) + mid * t1, mid * (1.0 - t2) + bot * t2)

    glow = np.exp(-(((x - 0.50) / 0.42) ** 2 + ((y - 0.72) / 0.28) ** 2))[..., None]
    sky = sky + glow * np.array([38.0, 24.0, 14.0], dtype=np.float64)

    rng = np.random.default_rng(31)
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
    draw.rounded_rectangle(rect, radius=6, fill=(24, 14, 18, 224), outline=(238, 124, 46, 235), width=1)
    draw.text((x + px, y + py - bbox[1]), text, font=font, fill=(255, 240, 224, 255))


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
    meta = build_option_c(stage)
    apply_camera(cam_loc, cam_target, lens_mm)
    configure_cycles(res, samples)
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp_png = tf.name
    try:
        bpy.context.scene.render.filepath = tmp_png
        bpy.ops.render.render(write_still=True)
        img, vfill = composite_over_sky(tmp_png, build_sky_gradient_c)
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
    hero_view = Vector((-0.34, -0.86, 0.38)).normalized()
    evo_view = Vector((-0.34, -0.86, 0.38)).normalized()

    if meta_only:
        stages_meta = {s: build_option_c(s) for s in STAGES}
        print("QA_META:" + json.dumps({"option": "C", "stages": stages_meta, "sky_portal_pos": [round(x, 3) for x in SKY_PORTAL_POS]}))
        return

    # Compute LOCKED cameras from ASCENDED mesh vertices
    build_option_c("ASCENDED")
    asc_pts = gather_scene_points()
    evo_cam_loc, evo_cam_target, evo_lens = compute_camera_fit(asc_pts, evo_view, aspect=QUAD_SIZE[0] / QUAD_SIZE[1], fill_target=0.76, lens_mm=40.0)
    hero_cam_loc, hero_cam_target, hero_lens = compute_camera_fit(asc_pts, hero_view, aspect=HERO_SIZE[0] / HERO_SIZE[1], fill_target=0.73, lens_mm=40.0)

    evo_canvas = Image.new("RGBA", HERO_SIZE, (24, 34, 62, 255))
    draw = ImageDraw.Draw(evo_canvas)
    font = load_label_font(12)
    stages_meta = {}

    positions = [(0, 0), (QUAD_SIZE[0], 0), (0, QUAD_SIZE[1]), (QUAD_SIZE[0], QUAD_SIZE[1])]
    for stage, (qx, qy) in zip(STAGES, positions):
        qimg, meta, _ = render_stage_to_image(stage, QUAD_SIZE, EVO_SAMPLES, evo_cam_loc, evo_cam_target, evo_lens)
        stages_meta[stage] = meta
        evo_canvas.paste(qimg.convert("RGBA"), (qx, qy))
        add_corner_pill(draw, qx + 8, qy + 8, stage, font)

    draw.line([(QUAD_SIZE[0], 0), (QUAD_SIZE[0], HERO_SIZE[1])], fill=(224, 134, 68, 120), width=1)
    draw.line([(0, QUAD_SIZE[1]), (HERO_SIZE[0], QUAD_SIZE[1])], fill=(224, 134, 68, 120), width=1)
    evo_bytes = save_progressive_jpeg(evo_canvas.convert("RGB"), OUT_EVO)

    hero_img, hero_meta, hero_vfill = render_stage_to_image("ASCENDED", HERO_SIZE, HERO_SAMPLES, hero_cam_loc, hero_cam_target, hero_lens)
    hero_bytes = save_progressive_jpeg(hero_img, OUT_HERO)

    out_meta = {
        "option": "C",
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
