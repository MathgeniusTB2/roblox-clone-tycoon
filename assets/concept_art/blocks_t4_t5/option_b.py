#!/usr/bin/env python3
"""
Option B: Twilight Cobalt Staggered Cantilevered Towers
T4 Aether Shipyard (Grapple) -> T5 Sun-Astrolabe (Apex / Long Tether)

Self-contained headless Blender Python script (compatible with Blender 3.4 & 5.x).
Usage:
    blender --background --python option_b.py -- --out_dir /path/to/renders
"""

import argparse
import json
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix


# ---------------------------------------------------------------------------
# Grounding Constants (src/ReplicatedStorage/Shared/GameConfig.luau)
# ---------------------------------------------------------------------------
CELL_STUDS = 48
M_TO_STUDS = 3.57
T4_COLOR = (242 / 255.0, 142 / 255.0, 72 / 255.0)   # #F28E48
T5_COLOR = (255 / 255.0, 216 / 255.0, 78 / 255.0)   # #FFD84E
CYAN_T4 = (0.0, 0.941, 1.0)                         # #00F0FF
MAGENTA_T5 = (1.0, 0.14, 0.86)                      # electric magenta


# ---------------------------------------------------------------------------
# CLI & Compatibility Helpers
# ---------------------------------------------------------------------------
def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    default_out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "renders")
    parser.add_argument("--out_dir", default=default_out)
    parser.add_argument("--samples", type=int, default=160)
    return parser.parse_args(argv)


def srgb_to_linear(rgb):
    """Convert sRGB (0..1) triplet to scene-linear RGB for Principled BSDF sockets."""
    def _c(x):
        x = max(0.0, min(1.0, x))
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (_c(rgb[0]), _c(rgb[1]), _c(rgb[2]))


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_bsdf(bsdf, names, value):
    for name in names:
        sock = bsdf.inputs.get(name)
        if sock is not None:
            sock.default_value = value
            return True
    return False


def make_mat(name, color, metallic=0.0, roughness=0.42, emission=None, emission_strength=0.0, coat=0.0, is_linear=False):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    lin_col = color if is_linear else srgb_to_linear(color)
    set_bsdf(bsdf, ["Base Color"], (*lin_col, 1.0))
    set_bsdf(bsdf, ["Metallic"], metallic)
    set_bsdf(bsdf, ["Roughness"], roughness)
    if coat > 0.0:
        set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], coat)
    if emission is not None and emission_strength > 0.0:
        lin_em = emission if is_linear else srgb_to_linear(emission)
        set_bsdf(bsdf, ["Emission Color", "Emission"], (*lin_em, 1.0))
        set_bsdf(bsdf, ["Emission Strength"], emission_strength)
    return mat


def link_obj(name, mesh, mat=None, smooth=False):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    return obj


def add_box(name, size, location, rot=(0, 0, 0), mat=None, bevel_width=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel_width > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_width, segments=2, affect='EDGES', clamp_overlap=True)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = link_obj(name, mesh, mat, smooth=(bevel_width > 0.0))
    obj.location = location
    obj.rotation_euler = rot
    return obj


def add_cylinder(name, r1, r2, height, location, segs=16, mat=None, rot=(0, 0, 0), smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=height)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = link_obj(name, mesh, mat, smooth=smooth)
    obj.location = location
    obj.rotation_euler = rot
    return obj


def add_beam(name, p0, p1, radius, segs=8, mat=None):
    v0 = Vector(p0)
    v1 = Vector(p1)
    diff = v1 - v0
    length = diff.length
    if length < 1e-4:
        return None
    mid = (v0 + v1) * 0.5
    rot = diff.normalized().to_track_quat('Z', 'Y').to_euler()
    return add_cylinder(name, radius, radius, length, mid, segs=segs, mat=mat, rot=rot, smooth=False)


def add_torus(name, major_r, minor_r, location, rot=(0, 0, 0), major_segs=48, minor_segs=14, mat=None, smooth=True):
    bm = bmesh.new()
    verts_grid = []
    for i in range(major_segs):
        theta = 2.0 * math.pi * i / major_segs
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(minor_segs):
            phi = 2.0 * math.pi * j / minor_segs
            cp, sp = math.cos(phi), math.sin(phi)
            r = major_r + minor_r * cp
            ring.append(bm.verts.new((r * ct, r * st, minor_r * sp)))
        verts_grid.append(ring)
    for i in range(major_segs):
        ni = (i + 1) % major_segs
        for j in range(minor_segs):
            nj = (j + 1) % minor_segs
            bm.faces.new((verts_grid[i][j], verts_grid[ni][j], verts_grid[ni][nj], verts_grid[i][nj]))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = link_obj(name, mesh, mat, smooth=smooth)
    obj.location = location
    obj.rotation_euler = rot
    return obj


def add_diamond_crystal(name, center, radius, half_h, mat):
    bm = bmesh.new()
    top = bm.verts.new((0, 0, half_h))
    bot = bm.verts.new((0, 0, -half_h))
    ring = []
    for i in range(4):
        a = i * math.pi / 2.0 + math.pi / 4.0
        ring.append(bm.verts.new((radius * math.cos(a), radius * math.sin(a), 0.0)))
    for i in range(4):
        ni = (i + 1) % 4
        bm.faces.new((top, ring[i], ring[ni]))
        bm.faces.new((bot, ring[ni], ring[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = link_obj(name, mesh, mat, smooth=False)
    obj.location = center
    return obj


def add_truss_bridge(name, p0, p1, width, height, bays, mat_steel, mat_deck):
    v0 = Vector(p0)
    v1 = Vector(p1)
    forward = (v1 - v0).normalized()
    up = Vector((0, 0, 1))
    right = forward.cross(up).normalized()
    # Deck slab
    mid = (v0 + v1) * 0.5
    length = (v1 - v0).length
    yaw = math.atan2(forward.y, forward.x)
    pitch = -math.asin(max(-1.0, min(1.0, forward.z)))
    add_box(f"{name}_Deck", (length, width, 0.34), mid, rot=(0, pitch, yaw), mat=mat_deck, bevel_width=0.03)

    # Top and bottom chords + diagonals on both sides
    for side, s_label in [(-1.0, "L"), (1.0, "R")]:
        off = right * (side * width * 0.5)
        add_beam(f"{name}_Bot_{s_label}", v0 + off, v1 + off, 0.12, mat=mat_steel)
        add_beam(f"{name}_Top_{s_label}", v0 + off + up * height, v1 + off + up * height, 0.10, mat=mat_steel)
        for i in range(bays + 1):
            t = i / bays
            bp = v0.lerp(v1, t) + off
            tp = bp + up * height
            add_beam(f"{name}_Post_{s_label}_{i}", bp, tp, 0.08, mat=mat_steel)
            if i < bays:
                t_next = (i + 1) / bays
                bp_n = v0.lerp(v1, t_next) + off
                tp_n = bp_n + up * height
                if i % 2 == 0:
                    add_beam(f"{name}_Diag_{s_label}_{i}", bp, tp_n, 0.07, mat=mat_steel)
                else:
                    add_beam(f"{name}_Diag_{s_label}_{i}", tp, bp_n, 0.07, mat=mat_steel)


def add_gimbal_crystal_anchor(name, mount_pos, arm_vec, mat_steel, mat_crystal, crystal_r=0.58, crystal_h=1.12, arm_radius=0.13):
    """Diamond crystal pinned inside a structural gimbal ring on a steel mast arm."""
    m0 = Vector(mount_pos)
    c = m0 + Vector(arm_vec)
    add_beam(f"{name}_Arm", m0, c, arm_radius, segs=8, mat=mat_steel)
    # Outer gimbal rings (two orthogonal structural rings)
    add_torus(f"{name}_Gimbal_A", crystal_r * 1.45, 0.10, c, rot=(math.pi / 2, 0, math.radians(35)), major_segs=32, minor_segs=10, mat=mat_steel)
    add_torus(f"{name}_Gimbal_B", crystal_r * 1.25, 0.08, c, rot=(math.radians(35), math.radians(60), 0), major_segs=32, minor_segs=10, mat=mat_steel)
    add_diamond_crystal(f"{name}_Crystal", c, crystal_r, crystal_h, mat_crystal)


def add_scale_dummy(name, pos, mat_body, mat_accent):
    x, y, z = pos
    add_box(f"{name}_LegL", (0.20, 0.22, 0.52), (x - 0.12, y, z + 0.26), mat=mat_body, bevel_width=0.02)
    add_box(f"{name}_LegR", (0.20, 0.22, 0.52), (x + 0.12, y, z + 0.26), mat=mat_body, bevel_width=0.02)
    add_box(f"{name}_Torso", (0.46, 0.24, 0.52), (x, y, z + 0.78), mat=mat_accent, bevel_width=0.03)
    add_box(f"{name}_ArmL", (0.16, 0.18, 0.48), (x - 0.34, y, z + 0.78), mat=mat_body, bevel_width=0.02)
    add_box(f"{name}_ArmR", (0.16, 0.18, 0.48), (x + 0.34, y, z + 0.78), mat=mat_body, bevel_width=0.02)
    add_cylinder(f"{name}_Head", 0.17, 0.17, 0.34, (x, y, z + 1.22), segs=18, mat=mat_accent, smooth=True)


def add_skeletal_pylon(name, base_xy, z_bottom, z_top, base_w, top_w, mat_steel, mat_trim):
    bx, by = base_xy
    levels = 5
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    pts_grid = []
    for li in range(levels + 1):
        t = li / levels
        z = z_bottom + (z_top - z_bottom) * t
        w = base_w + (top_w - base_w) * t
        pts_grid.append([Vector((bx + sx * w * 0.5, by + sy * w * 0.5, z)) for sx, sy in corners])

    for li in range(levels):
        for ci in range(4):
            nc = (ci + 1) % 4
            add_beam(f"{name}_Leg_{li}_{ci}", pts_grid[li][ci], pts_grid[li + 1][ci], 0.16, mat=mat_steel)
            add_beam(f"{name}_Ring_{li}_{ci}", pts_grid[li + 1][ci], pts_grid[li + 1][nc], 0.09, mat=mat_steel)
            add_beam(f"{name}_X1_{li}_{ci}", pts_grid[li][ci], pts_grid[li + 1][nc], 0.065, mat=mat_steel)
            add_beam(f"{name}_X2_{li}_{ci}", pts_grid[li][nc], pts_grid[li + 1][ci], 0.065, mat=mat_steel)
    add_box(f"{name}_Cap", (top_w * 1.25, top_w * 1.25, 0.38), (bx, by, z_top + 0.19), mat=mat_trim, bevel_width=0.04)


# ---------------------------------------------------------------------------
# Scene Assembly: Option B — Twilight Cobalt Staggered Cantilevered Towers
# ---------------------------------------------------------------------------
def build_scene():
    mats = {
        "cobalt": make_mat("Cobalt_Hull", (0.16, 0.25, 0.44), metallic=0.58, roughness=0.36, coat=0.16),
        "basalt": make_mat("Slate_Basalt", (0.20, 0.22, 0.30), metallic=0.25, roughness=0.62),
        "seam": make_mat("Deck_Seam", (0.09, 0.11, 0.16), metallic=0.35, roughness=0.72),
        "paint_orange": make_mat("Runway_Orange_Matte", T4_COLOR, metallic=0.02, roughness=0.78),
        "paint_cyan": make_mat("Runway_Cyan_Matte", (0.08, 0.66, 0.78), metallic=0.02, roughness=0.78),
        "steel": make_mat("Bridge_Steel", (0.44, 0.50, 0.62), metallic=0.84, roughness=0.30),
        "gold": make_mat("Solar_Gold", (1.0, 0.78, 0.24), metallic=0.96, roughness=0.17, coat=0.25),
        "gold_glow": make_mat("Solar_Disc_Trim", (1.0, 0.76, 0.22), metallic=0.86, roughness=0.18, emission=(1.0, 0.72, 0.18), emission_strength=0.45, coat=0.20),
        "solar_core": make_mat("Solar_Core_Amber", (1.0, 0.72, 0.18), metallic=0.15, roughness=0.18, emission=(1.0, 0.72, 0.18), emission_strength=3.8),
        "t4_amber": make_mat("T4_Amber", T4_COLOR, metallic=0.18, roughness=0.28, emission=T4_COLOR, emission_strength=0.45),
        "cyan": make_mat("T4_Cyan_Crystal", CYAN_T4, metallic=0.05, roughness=0.12, emission=CYAN_T4, emission_strength=5.2),
        "magenta": make_mat("T5_Magenta_Crystal", MAGENTA_T5, metallic=0.05, roughness=0.12, emission=MAGENTA_T5, emission_strength=5.2),
        "dummy_body": make_mat("Dummy_Body", (0.24, 0.34, 0.54), metallic=0.1, roughness=0.45),
        "dummy_accent": make_mat("Dummy_Accent", T4_COLOR, metallic=0.15, roughness=0.35),
    }

    # Diagonal staggered spine: T4 (-11, -8, 0) -> Mid Pylon Gantry (0, 0, 7.5) -> T5 (11.5, 8.5, 12.5)
    # 1. T4 Launch Hull (z = 0.0)
    t4_c = Vector((-11.0, -7.8, 0.0))
    # Articulated T4 foundation plinth (bottom z = -3.60)
    add_box("T4_Base_FootPlate", (8.3, 6.9, 0.45), t4_c + Vector((0, 0, -3.375)), mat=mats["basalt"], bevel_width=0.06)
    add_box("T4_Base_Foot", (7.4, 6.0, 1.35), t4_c + Vector((0, 0, -2.50)), mat=mats["basalt"], bevel_width=0.08)
    add_box("T4_Base_TrimCobalt", (7.62, 6.22, 0.28), t4_c + Vector((0, 0, -2.18)), mat=mats["cobalt"], bevel_width=0.04)
    add_box("T4_Base_TrimSteel", (7.78, 6.38, 0.14), t4_c + Vector((0, 0, -1.86)), mat=mats["steel"], bevel_width=0.025)
    for gi, (gx, gy) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
        p_bot = t4_c + Vector((gx * 3.85, gy * 3.15, -3.20))
        p_top = t4_c + Vector((gx * 3.40, gy * 2.75, -1.45))
        add_beam(f"T4_Base_Gusset_{gi}", p_bot, p_top, 0.14, segs=6, mat=mats["steel"])
    add_box("T4_Hull_Lower", (9.2, 7.6, 1.4), t4_c + Vector((0, 0, -1.1)), mat=mats["cobalt"], bevel_width=0.12)
    add_box("T4_Deck_Main", (10.6, 8.4, 0.65), t4_c + Vector((0, 0, -0.325)), mat=mats["basalt"], bevel_width=0.08)
    add_box("T4_Amber_Band", (10.75, 8.55, 0.22), t4_c + Vector((0, 0, -0.68)), mat=mats["t4_amber"])

    # Recessed/flush deck panel seam strips across T4_Deck_Main (breaks broad flat surface)
    for sx in [-3.4, -1.1, 1.2, 3.5]:
        add_box(f"T4_DeckSeam_X_{sx:.1f}", (0.09, 8.0, 0.04), t4_c + Vector((sx, 0.0, 0.004)), mat=mats["seam"])
    for sy in [-2.6, 0.0, 2.6]:
        add_box(f"T4_DeckSeam_Y_{sy:.1f}", (10.2, 0.09, 0.04), t4_c + Vector((0.0, sy, 0.004)), mat=mats["seam"])

    # Painted matte orange/cyan runway edge markings & launch chevron strips along T4 deck
    for sy, slbl in [(-3.72, "S"), (3.72, "N")]:
        add_box(f"T4_RunwayEdge_Orange_{slbl}", (9.6, 0.26, 0.03), t4_c + Vector((0.0, sy, 0.006)), mat=mats["paint_orange"])
        add_box(f"T4_RunwayEdge_Cyan_{slbl}", (7.2, 0.14, 0.032), t4_c + Vector((0.4, sy * 0.89, 0.007)), mat=mats["paint_cyan"])
    # Forward-pointing launch chevrons leading toward Bridge_T4_Mid (+X)
    for ci, cx in enumerate([-1.8, 0.3, 2.4]):
        mat_chev = mats["paint_orange"] if ci % 2 == 0 else mats["paint_cyan"]
        for sgn, s_lbl in [(-1.0, "R"), (1.0, "L")]:
            add_box(
                f"T4_Chevron_{ci}_{s_lbl}", (1.35, 0.24, 0.032),
                t4_c + Vector((cx, sgn * 0.62, 0.007)),
                rot=(0, 0, sgn * math.radians(-32)), mat=mat_chev
            )

    # Two low bolted cable-conduit boxes along the T4 deck edges (rooted cleanly on deck)
    for bi, (bx, by) in enumerate([(-3.9, 3.25), (2.2, -3.25)]):
        add_box(f"T4_ConduitBox_{bi}", (1.85, 0.72, 0.38), t4_c + Vector((bx, by, 0.19)), mat=mats["cobalt"], bevel_width=0.04)
        add_box(f"T4_ConduitLid_{bi}", (1.68, 0.56, 0.10), t4_c + Vector((bx, by, 0.40)), mat=mats["steel"], bevel_width=0.02)
        for bolt_i, off_x in enumerate([-0.68, 0.68]):
            add_cylinder(f"T4_ConduitBolt_{bi}_{bolt_i}", 0.06, 0.06, 0.08, t4_c + Vector((bx + off_x, by, 0.45)), segs=6, mat=mats["gold"], smooth=False)
        add_box(f"T4_ConduitStrip_{bi}", (1.42, 0.10, 0.05), t4_c + Vector((bx, by - (0.36 if by > 0 else -0.36), 0.22)), mat=mats["paint_orange"])

    # Sleek, full-width tapered beveled launch-prow deck nose on the south-east front face (-Y edge)
    bm_prow = bmesh.new()
    prow_z_bot, prow_z_top = -0.64, 0.0
    back_hw, front_hw = 5.26, 3.55
    back_y, front_y = -4.15, -6.15
    # Bottom ring then top ring (tapered ship-hull prow)
    vb = [
        bm_prow.verts.new((-back_hw, back_y, prow_z_bot)),
        bm_prow.verts.new((back_hw, back_y, prow_z_bot)),
        bm_prow.verts.new((front_hw, front_y, prow_z_bot + 0.12)),
        bm_prow.verts.new((-front_hw, front_y, prow_z_bot + 0.12)),
    ]
    vt = [
        bm_prow.verts.new((-back_hw, back_y, prow_z_top)),
        bm_prow.verts.new((back_hw, back_y, prow_z_top)),
        bm_prow.verts.new((front_hw, front_y, prow_z_top)),
        bm_prow.verts.new((-front_hw, front_y, prow_z_top)),
    ]
    bm_prow.faces.new((vb[3], vb[2], vb[1], vb[0]))
    bm_prow.faces.new((vt[0], vt[1], vt[2], vt[3]))
    for i in range(4):
        ni = (i + 1) % 4
        bm_prow.faces.new((vb[i], vb[ni], vt[ni], vt[i]))
    bmesh.ops.recalc_face_normals(bm_prow, faces=bm_prow.faces)
    bmesh.ops.bevel(bm_prow, geom=list(bm_prow.edges), offset=0.055, segments=1, affect='EDGES', clamp_overlap=True)
    prow_mesh = bpy.data.meshes.new("T4_Cantilever_Fin")
    bm_prow.to_mesh(prow_mesh)
    bm_prow.free()
    prow_obj = link_obj("T4_Cantilever_Fin", prow_mesh, mats["cobalt"], smooth=False)
    prow_obj.location = t4_c

    # Subtle amber edge strips framing the full-width tapered launch-prow nose
    add_box("T4_Cantilever_AmberFront", (front_hw * 1.98, 0.22, 0.16), t4_c + Vector((0.0, front_y - 0.04, -0.34)), mat=mats["t4_amber"])
    for sgn, slbl in [(-1.0, "L"), (1.0, "R")]:
        side_p0 = Vector((sgn * back_hw, back_y, -0.36))
        side_p1 = Vector((sgn * front_hw, front_y, -0.34))
        side_mid = (side_p0 + side_p1) * 0.5
        side_len = (side_p1 - side_p0).length
        side_yaw = math.atan2(side_p1.y - side_p0.y, side_p1.x - side_p0.x)
        add_box(f"T4_Cantilever_AmberSide_{slbl}", (side_len, 0.20, 0.16), t4_c + side_mid, rot=(0, 0, side_yaw), mat=mats["t4_amber"])
    # Clean steel bumper lip on prow front edge + twin underside diagonal bracing struts into T4_Hull_Lower
    add_box("T4_Cantilever_Cap", (front_hw * 1.92, 0.24, 0.14), t4_c + Vector((0.0, front_y + 0.12, 0.06)), mat=mats["steel"], bevel_width=0.025)
    add_beam("T4_Cantilever_Strut_A", t4_c + Vector((-2.6, -3.6, -1.65)), t4_c + Vector((-2.2, -5.65, -0.46)), 0.14, segs=8, mat=mats["steel"])
    add_beam("T4_Cantilever_Strut_B", t4_c + Vector((2.6, -3.6, -1.65)), t4_c + Vector((2.2, -5.65, -0.46)), 0.14, segs=8, mat=mats["steel"])
    # Scale dummy in open T4 corner
    add_scale_dummy("ScaleDummy_T4", (t4_c.x - 3.6, t4_c.y - 2.6, 0.0), mats["dummy_body"], mats["dummy_accent"])

    # 2. Twin Skeletal Pylon Masts (z = -3.6 -> 8.8) & Mid Gantry (z = 7.5)
    pylon_a_xy = (-2.6, 2.4)
    pylon_b_xy = (2.6, -2.4)
    # Articulated Mid_Pier_Plinth (rotated -42 deg, bottom z = -3.60)
    mp_rot = (0, 0, math.radians(-42))
    mp_c, mp_s = math.cos(math.radians(-42)), math.sin(math.radians(-42))
    def mp_pt(lx, ly, lz):
        return (lx * mp_c - ly * mp_s, lx * mp_s + ly * mp_c, lz)
    add_box("Mid_Pier_FootPlate", (9.6, 9.0, 0.50), (0.0, 0.0, -3.35), rot=mp_rot, mat=mats["basalt"], bevel_width=0.07)
    add_box("Mid_Pier_Plinth", (8.6, 8.0, 1.15), (0.0, 0.0, -2.55), rot=mp_rot, mat=mats["basalt"], bevel_width=0.08)
    add_box("Mid_Pier_TrimCobalt", (8.88, 8.28, 0.24), (0.0, 0.0, -2.22), rot=mp_rot, mat=mats["cobalt"], bevel_width=0.04)
    add_box("Mid_Pier_TrimSteel", (8.72, 8.12, 0.14), (0.0, 0.0, -1.92), rot=mp_rot, mat=mats["steel"], bevel_width=0.025)
    for gi, (gx, gy) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
        add_beam(f"Mid_Pier_Gusset_{gi}", mp_pt(gx * 4.55, gy * 4.25, -3.15), mp_pt(gx * 3.90, gy * 3.60, -1.90), 0.16, segs=6, mat=mats["steel"])
    add_skeletal_pylon("Pylon_A", pylon_a_xy, -2.0, 8.8, 2.6, 1.25, mats["steel"], mats["cobalt"])
    add_skeletal_pylon("Pylon_B", pylon_b_xy, -2.0, 8.8, 2.6, 1.25, mats["steel"], mats["cobalt"])
    # Elevated gantry walkway bridging twin pylons at z = 7.5 (cantilevered deck slab)
    gantry_yaw = math.radians(-42)
    add_box("Mid_Gantry_Deck", (8.2, 3.6, 0.65), (0.0, 0.0, 7.175), rot=(0, 0, gantry_yaw), mat=mats["cobalt"], bevel_width=0.07)
    add_box("Mid_Gantry_Glow", (8.35, 3.72, 0.16), (0.0, 0.0, 7.05), rot=(0, 0, gantry_yaw), mat=mats["t4_amber"])

    # Guardrails / parapets along both long edges of Mid_Gantry_Deck (top z = 7.5)
    g_cos, g_sin = math.cos(gantry_yaw), math.sin(gantry_yaw)
    def gantry_pt(lx, ly, lz):
        return (lx * g_cos - ly * g_sin, lx * g_sin + ly * g_cos, lz)
    for side, s_lbl in [(-1.0, "S"), (1.0, "N")]:
        ly = side * 1.66
        add_beam(f"Mid_Gantry_RailTop_{s_lbl}", gantry_pt(-3.9, ly, 8.42), gantry_pt(3.9, ly, 8.42), 0.065, segs=8, mat=mats["steel"])
        add_beam(f"Mid_Gantry_RailMid_{s_lbl}", gantry_pt(-3.9, ly, 7.96), gantry_pt(3.9, ly, 7.96), 0.048, segs=8, mat=mats["steel"])
        for pi, lx in enumerate([-3.8, -1.9, 0.0, 1.9, 3.8]):
            add_beam(f"Mid_Gantry_Post_{s_lbl}_{pi}", gantry_pt(lx, ly, 7.45), gantry_pt(lx, ly, 8.46), 0.055, segs=8, mat=mats["steel"])

    # Mid_SubDeck with 4 direct solid vertical steel support piers anchored down to Mid_Pier_Plinth
    sub_c = Vector((-1.4, -0.6, 3.6))
    sub_yaw = math.radians(34)
    add_box("Mid_SubDeck", (5.2, 4.2, 0.55), sub_c, rot=(0, 0, sub_yaw), mat=mats["basalt"], bevel_width=0.06)
    sc, ss = math.cos(sub_yaw), math.sin(sub_yaw)
    for idx, (lx, ly) in enumerate([(-1.95, -1.45), (1.95, -1.45), (1.95, 1.45), (-1.95, 1.45)]):
        px = sub_c.x + lx * sc - ly * ss
        py = sub_c.y + lx * ss + ly * sc
        add_cylinder(f"Mid_SubDeck_Pier_{idx}", 0.24, 0.20, 5.4, (px, py, 0.85), segs=12, mat=mats["steel"], smooth=True)
        add_cylinder(f"Mid_SubDeck_PierFoot_{idx}", 0.42, 0.36, 0.24, (px, py, -1.58), segs=12, mat=mats["cobalt"], smooth=True)
        add_cylinder(f"Mid_SubDeck_PierCap_{idx}", 0.34, 0.40, 0.22, (px, py, 3.30), segs=12, mat=mats["cobalt"], smooth=True)

    # Clean steel connecting stair linking Mid_SubDeck (z = 3.875) up to Mid_Gantry_Deck (z = 7.50)
    st_p0 = Vector((-0.6, -1.8, 3.86))
    st_p1 = Vector((1.2, -1.55, 7.22))
    st_fwd = (st_p1 - st_p0).normalized()
    st_side = st_fwd.cross(Vector((0, 0, 1))).normalized()
    for sgn, slbl in [(-1.0, "L"), (1.0, "R")]:
        soff = st_side * (sgn * 0.55)
        add_beam(f"Mid_Stair_Stringer_{slbl}", st_p0 + soff, st_p1 + soff, 0.085, segs=8, mat=mats["steel"])
        add_beam(f"Mid_Stair_Handrail_{slbl}", st_p0 + soff + Vector((0, 0, 0.82)), st_p1 + soff + Vector((0, 0, 0.82)), 0.048, segs=8, mat=mats["steel"])
        for pi in [0.0, 0.5, 1.0]:
            bp = st_p0.lerp(st_p1, pi) + soff
            add_beam(f"Mid_Stair_Post_{slbl}_{int(pi*2)}", bp, bp + Vector((0, 0, 0.84)), 0.042, segs=8, mat=mats["steel"])
    stair_yaw = math.atan2(st_fwd.y, st_fwd.x)
    for ti in range(9):
        frac = (ti + 0.5) / 9.0
        tp = st_p0.lerp(st_p1, frac)
        add_box(f"Mid_Stair_Tread_{ti:02d}", (0.34, 1.08, 0.08), tp, rot=(0, 0, stair_yaw), mat=mats["steel"], bevel_width=0.015)

    # 3. T5 Octagonal Observatory Tower & Monumental Upright Gold Solar-Disc Ring (z = 12.5, tip ~21.4)
    t5_c = Vector((11.2, 8.0, 12.5))
    # Articulated T5 octagonal foundation plinth (bottom z = -3.60)
    add_cylinder("T5_Base_FootPlate", 5.15, 4.95, 0.55, (t5_c.x, t5_c.y, -3.325), segs=8, mat=mats["basalt"], smooth=False)
    add_cylinder("T5_Base_Plinth", 4.55, 4.10, 1.25, (t5_c.x, t5_c.y, -2.45), segs=8, mat=mats["basalt"], smooth=False)
    add_cylinder("T5_Base_TrimCobalt", 4.38, 4.38, 0.28, (t5_c.x, t5_c.y, -2.22), segs=8, mat=mats["cobalt"], smooth=False)
    add_cylinder("T5_Base_TrimSteel", 4.24, 3.88, 0.24, (t5_c.x, t5_c.y, -1.72), segs=8, mat=mats["steel"], smooth=False)
    for gi in range(8):
        ga = gi * math.pi / 4.0 + math.pi / 8.0
        p_bot = (t5_c.x + math.cos(ga) * 4.55, t5_c.y + math.sin(ga) * 4.55, -3.05)
        p_top = (t5_c.x + math.cos(ga) * 2.95, t5_c.y + math.sin(ga) * 2.95, -1.35)
        add_beam(f"T5_Base_Gusset_{gi}", p_bot, p_top, 0.14, segs=6, mat=mats["steel"])
    add_cylinder("T5_Core_Shaft", 2.8, 2.35, 13.8, (t5_c.x, t5_c.y, 4.4), segs=8, mat=mats["cobalt"], smooth=False)
    # Articulated horizontal metallic band ribs / truss collar rings + vertical structural fins
    for rz in [0.2, 2.2, 4.2, 6.2, 8.2, 10.0]:
        t_frac = (rz - (-2.5)) / 13.8
        shaft_r = 2.8 + (2.35 - 2.8) * t_frac
        add_cylinder(f"T5_Shaft_Belt_{rz:.1f}", shaft_r + 0.34, shaft_r + 0.34, 0.32, (t5_c.x, t5_c.y, rz), segs=8, mat=mats["steel"], smooth=False)
        add_torus(f"T5_Shaft_CollarLip_{rz:.1f}", shaft_r + 0.36, 0.065, (t5_c.x, t5_c.y, rz + 0.16), major_segs=8, minor_segs=8, mat=mats["cobalt"], smooth=False)
    for fi in range(8):
        fa = fi * math.pi / 4.0 + math.pi / 8.0
        fx = t5_c.x + math.cos(fa) * 2.66
        fy = t5_c.y + math.sin(fa) * 2.66
        add_beam(f"T5_Shaft_VertRib_{fi}", (t5_c.x + math.cos(fa) * 2.92, t5_c.y + math.sin(fa) * 2.92, -1.6),
                 (t5_c.x + math.cos(fa) * 2.48, t5_c.y + math.sin(fa) * 2.48, 10.6), 0.10, segs=6, mat=mats["steel"])
    # Cantilevered octagonal observatory deck at z = 12.5 with panel seams & matte orange/gold markings
    add_cylinder("T5_Observatory_Under", 3.4, 5.5, 1.45, (t5_c.x, t5_c.y, 11.25), segs=8, mat=mats["cobalt"], smooth=False)
    add_cylinder("T5_Observatory_Deck", 5.8, 5.6, 0.72, (t5_c.x, t5_c.y, 12.14), segs=8, mat=mats["basalt"], smooth=False)
    add_torus("T5_Deck_GoldTrim", 5.75, 0.18, (t5_c.x, t5_c.y, 12.35), major_segs=8, minor_segs=10, mat=mats["gold"], smooth=False)
    add_torus("T5_Deck_OrangeBand", 4.92, 0.075, (t5_c.x, t5_c.y, 12.505), major_segs=8, minor_segs=6, mat=mats["paint_orange"], smooth=False)
    for si, sdeg in enumerate([0, 45, 90, 135]):
        add_box(f"T5_Deck_Seam_{si}", (10.3, 0.09, 0.03), (t5_c.x, t5_c.y, 12.506), rot=(0, 0, math.radians(sdeg)), mat=mats["seam"])
    for gi, goff in enumerate([-0.75, 0.75]):
        add_box(
            f"T5_Deck_GoldGuide_{gi}", (2.4, 0.18, 0.035),
            (t5_c.x - 3.35 + goff * 0.45, t5_c.y - 2.45 - goff * 0.6, 12.51),
            rot=(0, 0, math.radians(36)), mat=mats["gold"]
        )
    # Small glowing gold cupola
    add_cylinder("T5_Cupola", 2.6, 1.6, 1.3, (t5_c.x, t5_c.y, 13.15), segs=8, mat=mats["cobalt"], smooth=False)

    # Monumental Upright Gold Solar-Disc Ring (center z = 16.9, outer tip ~21.4)
    disc_center = (t5_c.x, t5_c.y, 16.9)
    disc_yaw = math.radians(-35)
    add_torus("T5_SolarDisc_Outer", 4.15, 0.30, disc_center, rot=(math.pi / 2, 0, disc_yaw), major_segs=64, minor_segs=16, mat=mats["gold"])
    add_torus("T5_SolarDisc_FlangeOut", 4.44, 0.08, disc_center, rot=(math.pi / 2, 0, disc_yaw), major_segs=64, minor_segs=10, mat=mats["gold"])
    add_torus("T5_SolarDisc_FlangeIn", 3.86, 0.08, disc_center, rot=(math.pi / 2, 0, disc_yaw), major_segs=64, minor_segs=10, mat=mats["gold"])
    add_torus("T5_SolarDisc_Inner", 3.32, 0.14, disc_center, rot=(math.pi / 2, 0, disc_yaw), major_segs=56, minor_segs=12, mat=mats["gold_glow"])
    # Support cradle legs firmly rooted on T5 observatory deck
    for sign in [-1, 1]:
        ox = sign * 2.4 * math.cos(disc_yaw)
        oy = sign * 2.4 * math.sin(disc_yaw)
        add_beam(f"T5_DiscCradle_{sign}", (t5_c.x + ox, t5_c.y + oy, 12.45), (t5_c.x + ox * 0.65, t5_c.y + oy * 0.65, 13.85), 0.24, mat=mats["steel"])
    # Subtle radial solar spokes with sculpted rim clamp collars
    for k in range(8):
        ang = k * math.pi / 4.0
        p_in = (disc_center[0] + math.cos(ang) * 3.35 * math.cos(disc_yaw),
                disc_center[1] + math.cos(ang) * 3.35 * math.sin(disc_yaw),
                disc_center[2] + math.sin(ang) * 3.35)
        p_out = (disc_center[0] + math.cos(ang) * 4.05 * math.cos(disc_yaw),
                 disc_center[1] + math.cos(ang) * 4.05 * math.sin(disc_yaw),
                 disc_center[2] + math.sin(ang) * 4.05)
        add_beam(f"T5_DiscSpoke_{k}", p_in, p_out, 0.09, mat=mats["gold"])
        add_box(f"T5_DiscClamp_{k}", (0.28, 0.28, 0.36), p_out, rot=(0.0, -ang, disc_yaw), mat=mats["steel"], bevel_width=0.03)
    # Central warm luminous solar-amber core diamond suspended by vertical gold needle (distinct from magenta interactive anchors)
    add_beam("T5_Disc_Spindle", (t5_c.x, t5_c.y, 13.2), (t5_c.x, t5_c.y, 21.15), 0.11, mat=mats["gold"])
    add_diamond_crystal("T5_Core_Crystal", disc_center, 0.72, 1.35, mats["solar_core"])

    # 4. Steel Truss Bridges connecting staggered spine
    add_truss_bridge("Bridge_T4_Mid", (-6.2, -4.4, 0.15), (-1.8, -0.8, 3.65), 2.1, 1.25, 6, mats["steel"], mats["basalt"])
    add_truss_bridge("Bridge_Mid_T5", (1.6, 1.0, 7.2), (7.6, 5.4, 12.15), 2.3, 1.45, 7, mats["steel"], mats["basalt"])

    # 5. Dual-coded Grapple Anchors (Cyan = T4, Electric Magenta = T5) cleanly separated
    a_t4_base = (-9.0, -5.0, 0.0)
    add_box("Anchor_T4_Cyan_A_BasePlate", (1.02, 1.02, 0.16), (a_t4_base[0], a_t4_base[1], 0.08), mat=mats["steel"], bevel_width=0.03)
    add_cylinder("Anchor_T4_Cyan_A_Collar", 0.28, 0.18, 0.30, (a_t4_base[0], a_t4_base[1], 0.24), segs=12, mat=mats["cobalt"], smooth=True)
    for bi, (bx, by) in enumerate([(-0.36, -0.36), (0.36, -0.36), (0.36, 0.36), (-0.36, 0.36)]):
        add_cylinder(f"Anchor_T4_Cyan_A_Bolt_{bi}", 0.06, 0.06, 0.10, (a_t4_base[0] + bx, a_t4_base[1] + by, 0.18), segs=6, mat=mats["gold"], smooth=False)
    add_gimbal_crystal_anchor("Anchor_T4_Cyan_A", a_t4_base, (1.4, -1.2, 3.4), mats["steel"], mats["cyan"], 0.56, 1.1, arm_radius=0.175)
    add_gimbal_crystal_anchor("Anchor_T4_Cyan_B", (pylon_b_xy[0], pylon_b_xy[1], 5.6), (1.8, -1.6, 1.2), mats["steel"], mats["cyan"], 0.58, 1.15)
    add_gimbal_crystal_anchor("Anchor_T5_Magenta_A", (pylon_a_xy[0], pylon_a_xy[1], 8.6), (-2.9, -0.2, 1.6), mats["steel"], mats["magenta"], 0.78, 1.53, arm_radius=0.176)
    add_gimbal_crystal_anchor("Anchor_T5_Magenta_B", (t5_c.x - 4.2, t5_c.y + 3.2, 12.4), (-2.0, 1.4, 2.8), mats["steel"], mats["magenta"], 0.80, 1.60, arm_radius=0.176)


# ---------------------------------------------------------------------------
# Lighting, World (FIXED low peach horizon band), Camera & Render
# ---------------------------------------------------------------------------
def setup_world_and_lights():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Twilight_Cobalt_Sky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    map_r = nt.nodes.new("ShaderNodeMapRange")
    # Tightly map horizon Z [-0.36 .. -0.02] -> [0 .. 1] so the bright peach horizon glow sits
    # cleanly LOW behind the mid-tower gap, leaving the ENTIRE T5 gold solar-disc ring against rich cobalt!
    map_r.inputs["From Min"].default_value = -0.36
    map_r.inputs["From Max"].default_value = -0.02
    map_r.inputs["To Min"].default_value = 0.0
    map_r.inputs["To Max"].default_value = 1.0
    map_r.clamp = True

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.04, 0.07, 0.19, 1.0)  # deep cobalt nadir for overview
    e_h0 = ramp.color_ramp.elements.new(0.36)
    e_h0.color = (0.14, 0.16, 0.34, 1.0)
    e_peach = ramp.color_ramp.elements.new(0.50)
    e_peach.color = (0.62, 0.32, 0.24, 1.0)  # crisp bright peach twilight band LOW behind mid-tower gap
    e_v = ramp.color_ramp.elements.new(0.68)
    e_v.color = (0.16, 0.15, 0.36, 1.0)  # dusk violet transition
    ramp.color_ramp.elements[-1].position = 1.0
    ramp.color_ramp.elements[-1].color = (0.04, 0.10, 0.30, 1.0)  # rich cool cobalt behind ENTIRE T5 ring

    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.15
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm crisp twilight key sun grazing the towers & solar-disc gold ring
    sun_data = bpy.data.lights.new("Key_Sun", type='SUN')
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.86, 0.68)
    sun_data.angle = math.radians(2.2)
    sun = bpy.data.objects.new("Key_Sun", sun_data)
    bpy.context.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(66), math.radians(10), math.radians(-26))

    # Cool cobalt fill light so basalt/cobalt hulls NEVER crush to black
    fill_data = bpy.data.lights.new("Cool_Fill", type='AREA')
    fill_data.energy = 1900.0
    fill_data.size = 24.0
    fill_data.color = (0.55, 0.72, 1.0)
    fill = bpy.data.objects.new("Cool_Fill", fill_data)
    bpy.context.collection.objects.link(fill)
    fill.location = (-20.0, -24.0, 14.0)
    direction = Vector((0.0, 0.0, 8.0)) - fill.location
    fill.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

    # Subtle opposite rim light for clean overview separation
    rim_data = bpy.data.lights.new("Rim_Fill", type='AREA')
    rim_data.energy = 1400.0
    rim_data.size = 22.0
    rim_data.color = (0.68, 0.80, 1.0)
    rim = bpy.data.objects.new("Rim_Fill", rim_data)
    bpy.context.collection.objects.link(rim)
    rim.location = (22.0, -20.0, 16.0)
    direction2 = Vector((0.0, 0.0, 9.0)) - rim.location
    rim.rotation_euler = direction2.to_track_quat('-Z', 'Y').to_euler()

    # Warm directional rim highlight aimed at T5 burnished gold solar-disc ring
    gold_rim_data = bpy.data.lights.new("Gold_Rim", type='AREA')
    gold_rim_data.energy = 1100.0
    gold_rim_data.size = 10.0
    gold_rim_data.color = (1.0, 0.88, 0.62)
    gold_rim = bpy.data.objects.new("Gold_Rim", gold_rim_data)
    bpy.context.collection.objects.link(gold_rim)
    gold_rim.location = (18.5, 1.0, 21.5)
    direction3 = Vector((11.2, 8.0, 16.9)) - gold_rim.location
    gold_rim.rotation_euler = direction3.to_track_quat('-Z', 'Y').to_euler()


def point_camera(cam, loc, target, lens=28.0):
    cam.location = Vector(loc)
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    cam.data.clip_end = 500.0


def configure_cycles(samples):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.008
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    scene.cycles.transmission_bounces = 1
    scene.cycles.transparent_max_bounces = 2
    scene.cycles.sample_clamp_direct = 5.0
    scene.cycles.sample_clamp_indirect = 1.5
    scene.cycles.filter_glossy = 1.5

    denoiser_items = [i.identifier for i in scene.cycles.bl_rna.properties["denoiser"].enum_items]
    if "OPENIMAGEDENOISE" in denoiser_items:
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    else:
        scene.cycles.use_denoising = False

    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    vt_items = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    if "Filmic" in vt_items:
        scene.view_settings.view_transform = 'Filmic'
    look_items = [i.identifier for i in scene.view_settings.bl_rna.properties["look"].enum_items]
    for candidate in ["Medium High Contrast", "Filmic - Medium High Contrast"]:
        if candidate in look_items:
            scene.view_settings.look = candidate
            break
    scene.view_settings.exposure = 0.25


def denoise_png(png_path):
    """Post-render OpenCV NLM denoise to eliminate Cycles CPU fireflies/grain while keeping crisp edges."""
    try:
        import cv2
        img = cv2.imread(png_path, cv2.IMREAD_COLOR)
        if img is None:
            return False
        if hasattr(cv2, "fastNlMeansDenoisingColored"):
            out = cv2.fastNlMeansDenoisingColored(img, None, h=6, hColor=6, templateWindowSize=7, searchWindowSize=21)
        else:
            out = cv2.bilateralFilter(img, d=5, sigmaColor=16, sigmaSpace=16)
        cv2.imwrite(png_path, out)
        return True
    except ImportError:
        return False


def compute_stats(tol=0.15):
    bpy.context.view_layer.update()
    objs = [o for o in bpy.data.objects if o.type == 'MESH']
    verts = sum(len(o.data.vertices) for o in objs)
    faces = sum(len(o.data.polygons) for o in objs)

    aabbs = {}
    xs, ys, zs = [], [], []
    for o in objs:
        mw = o.matrix_world
        pts = [mw @ v.co for v in o.data.vertices]
        if not pts:
            continue
        omin = (min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))
        omax = (max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))
        aabbs[o.name] = (omin, omax)
        xs.extend((omin[0], omax[0]))
        ys.extend((omin[1], omax[1]))
        zs.extend((omin[2], omax[2]))

    bmin = [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)]
    bmax = [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]
    dims = [round(bmax[0] - bmin[0], 3), round(bmax[1] - bmin[1], 3), round(bmax[2] - bmin[2], 3)]

    def touches(a, b):
        amin, amax = a
        bmin_, bmax_ = b
        return (
            amin[0] - tol <= bmax_[0] and bmin_[0] - tol <= amax[0] and
            amin[1] - tol <= bmax_[1] and bmin_[1] - tol <= amax[1] and
            amin[2] - tol <= bmax_[2] and bmin_[2] - tol <= amax[2]
        )

    names = sorted(aabbs.keys())
    ground_z = min(aabbs[n][0][2] for n in names)
    queue = [n for n in names if aabbs[n][0][2] <= ground_z + 0.25]
    visited = set(queue)
    while queue:
        cur = queue.pop(0)
        ca = aabbs[cur]
        for nxt in names:
            if nxt not in visited and touches(ca, aabbs[nxt]):
                visited.add(nxt)
                queue.append(nxt)
    floating_flags = sorted(set(names) - visited)

    return {
        "option": "option_b",
        "title": "Twilight Cobalt Staggered Cantilevered Towers",
        "object_count": len(objs),
        "vertex_count": verts,
        "face_count": faces,
        "bbox_min": bmin,
        "bbox_max": bmax,
        "bbox_dims": {"dx": dims[0], "dy": dims[1], "dz": dims[2]},
        "contact_tolerance_m": tol,
        "floating_objects": floating_flags,
        "zero_floating": len(floating_flags) == 0,
    }


def save_compressed_jpg(png_path, jpg_path, max_bytes=35000):
    try:
        from PIL import Image
    except ImportError:
        return None
    img = Image.open(png_path).convert("RGB").resize((640, 360), Image.Resampling.LANCZOS)
    for q in [86, 80, 74, 68, 62, 56, 50, 44, 38]:
        img.save(jpg_path, format="JPEG", quality=q, optimize=True, progressive=True)
        if os.path.getsize(jpg_path) <= max_bytes:
            return os.path.getsize(jpg_path)
    return os.path.getsize(jpg_path)


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)

    clear_scene()
    build_scene()
    setup_world_and_lights()
    configure_cycles(args.samples)

    cam_data = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    stats = compute_stats()
    print("MASSING_STATS " + json.dumps(stats))

    # Hero shot: off-axis 3/4 view staggering T4, Mid, and T5 left-to-right across the 16:9 frame with margin beneath T4_Base_FootPlate & T5 solar-disc ring against cool cobalt sky
    point_camera(cam, (9.5, -42.5, 13.0), (-0.8, 0.0, 8.2), lens=23.5)
    hero_png = os.path.join(args.out_dir, "option_b_hero.png")
    bpy.context.scene.render.filepath = hero_png
    bpy.ops.render.render(write_still=True)
    denoise_png(hero_png)
    save_compressed_jpg(hero_png, os.path.join(args.out_dir, "option_b_hero.jpg"))

    # Overview shot: WIDE elevated 3/4 side-diagonal azimuth PERPENDICULAR to the diagonal spine
    # so all 3 staggered decks, both truss bridges, twin pylons & solar-disc spire separate cleanly!
    point_camera(cam, (26.0, -33.5, 24.0), (0.0, 0.0, 8.0), lens=25.0)
    over_png = os.path.join(args.out_dir, "option_b_overview.png")
    bpy.context.scene.render.filepath = over_png
    bpy.ops.render.render(write_still=True)
    denoise_png(over_png)
    save_compressed_jpg(over_png, os.path.join(args.out_dir, "option_b_overview.jpg"))


if __name__ == "__main__":
    main()
