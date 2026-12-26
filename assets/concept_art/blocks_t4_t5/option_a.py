#!/usr/bin/env python3
"""
Option A: Sunlit Solarpunk Terraced Spiral
T4 Aether Shipyard (Grapple) -> T5 Sun-Astrolabe (Apex / Long Tether)

Self-contained headless Blender Python script (compatible with Blender 3.4 & 5.x).
Usage:
    blender --background --python option_a.py -- --out_dir /path/to/renders
"""

import argparse
import json
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


# ---------------------------------------------------------------------------
# Grounding Constants (src/ReplicatedStorage/Shared/GameConfig.luau)
# ---------------------------------------------------------------------------
CELL_STUDS = 48
M_TO_STUDS = 3.57
CELL_METERS = CELL_STUDS / M_TO_STUDS  # ~13.45 m
T4_COLOR = (242 / 255.0, 142 / 255.0, 72 / 255.0)   # #F28E48
T5_COLOR = (255 / 255.0, 216 / 255.0, 78 / 255.0)   # #FFD84E
CYAN_GRAPPLE = (0.0, 0.941, 1.0)                    # #00F0FF
MAGENTA_T5 = (1.0, 0.14, 0.86)                      # #FF24DB (T5 apex anchors)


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


def make_mat(name, color, metallic=0.0, roughness=0.45, emission=None, emission_strength=0.0, coat=0.0, is_linear=False):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    lin_col = color if is_linear else srgb_to_linear(color)
    set_bsdf(bsdf, ["Base Color"], (*lin_col, 1.0))
    set_bsdf(bsdf, ["Metallic"], metallic)
    set_bsdf(bsdf, ["Roughness"], roughness)
    if coat > 0.0:
        set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], coat)
        set_bsdf(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.12)
    if emission is not None and emission_strength > 0.0:
        lin_em = emission if is_linear else srgb_to_linear(emission)
        set_bsdf(bsdf, ["Emission Color", "Emission"], (*lin_em, 1.0))
        set_bsdf(bsdf, ["Emission Strength"], emission_strength)
    return mat


def make_limestone_mat(name, base_col=(0.90, 0.85, 0.75), dark_col=(0.73, 0.67, 0.57), roughness=0.62):
    """Subtle macro procedural limestone with very low high-frequency noise so shading stays silky."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.55
    noise.inputs["Detail"].default_value = 2.0
    noise.inputs["Roughness"].default_value = 0.45
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*srgb_to_linear(dark_col), 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*srgb_to_linear(base_col), 1.0)
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ["Roughness"], roughness)
    set_bsdf(bsdf, ["Specular IOR Level", "Specular"], 0.35)
    return mat


def make_water_mat(name):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.6
    noise.inputs["Detail"].default_value = 3.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.3
    ramp.color_ramp.elements[0].color = (*srgb_to_linear((0.03, 0.24, 0.44)), 1.0)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (*srgb_to_linear((0.05, 0.40, 0.56)), 1.0)
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ["Roughness"], 0.08)
    set_bsdf(bsdf, ["Metallic"], 0.05)
    set_bsdf(bsdf, ["Emission Color", "Emission"], (*srgb_to_linear((0.03, 0.22, 0.38)), 1.0))
    set_bsdf(bsdf, ["Emission Strength"], 0.20)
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


def add_cylinder(name, radius_bottom, radius_top, height, location, segs=24, mat=None, rot=(0, 0, 0), smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=radius_bottom,
        radius2=radius_top,
        depth=height,
    )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = link_obj(name, mesh, mat, smooth=smooth)
    obj.location = location
    obj.rotation_euler = rot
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


def add_torus(name, major_r, minor_r, location, rot=(0, 0, 0), major_segs=48, minor_segs=16, mat=None, smooth=True):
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


def add_arc_deck(name, inner_r, outer_r, a_start_deg, a_end_deg, z_bottom, z_top, segs=24, mat=None):
    bm = bmesh.new()
    a0 = math.radians(a_start_deg)
    a1 = math.radians(a_end_deg)
    cols = []
    for i in range(segs + 1):
        t = i / segs
        a = a0 + (a1 - a0) * t
        ca, sa = math.cos(a), math.sin(a)
        v_ib = bm.verts.new((inner_r * ca, inner_r * sa, z_bottom))
        v_ob = bm.verts.new((outer_r * ca, outer_r * sa, z_bottom))
        v_ot = bm.verts.new((outer_r * ca, outer_r * sa, z_top))
        v_it = bm.verts.new((inner_r * ca, inner_r * sa, z_top))
        cols.append((v_ib, v_ob, v_ot, v_it))
    for i in range(segs):
        a = cols[i]
        b = cols[i + 1]
        bm.faces.new((a[0], b[0], b[1], a[1]))  # bottom
        bm.faces.new((a[3], a[2], b[2], b[3]))  # top
        bm.faces.new((a[1], b[1], b[2], a[2]))  # outer
        bm.faces.new((a[0], a[3], b[3], b[0]))  # inner
    bm.faces.new((cols[0][0], cols[0][1], cols[0][2], cols[0][3]))
    bm.faces.new((cols[-1][0], cols[-1][3], cols[-1][2], cols[-1][1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh, mat, smooth=False)


def add_ramp_arc(name, inner_r, outer_r, a_start_deg, a_end_deg, z0, z1, thickness, segs=24, mat=None):
    bm = bmesh.new()
    a0 = math.radians(a_start_deg)
    a1 = math.radians(a_end_deg)
    cols = []
    for i in range(segs + 1):
        t = i / segs
        a = a0 + (a1 - a0) * t
        z = z0 + (z1 - z0) * t
        ca, sa = math.cos(a), math.sin(a)
        v_ib = bm.verts.new((inner_r * ca, inner_r * sa, z - thickness))
        v_ob = bm.verts.new((outer_r * ca, outer_r * sa, z - thickness))
        v_ot = bm.verts.new((outer_r * ca, outer_r * sa, z))
        v_it = bm.verts.new((inner_r * ca, inner_r * sa, z))
        cols.append((v_ib, v_ob, v_ot, v_it))
    for i in range(segs):
        a = cols[i]
        b = cols[i + 1]
        bm.faces.new((a[0], b[0], b[1], a[1]))
        bm.faces.new((a[3], a[2], b[2], b[3]))
        bm.faces.new((a[1], b[1], b[2], a[2]))
        bm.faces.new((a[0], a[3], b[3], b[0]))
    bm.faces.new((cols[0][0], cols[0][1], cols[0][2], cols[0][3]))
    bm.faces.new((cols[-1][0], cols[-1][3], cols[-1][2], cols[-1][1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh, mat, smooth=False)


def add_airfoil_sail(name, base_pos, height, chord_base, yaw_deg=0.0, tilt_deg=12.0, mat=None, mast_mat=None):
    """Sculpted tapered airfoil wing-sail with rooted brass mast."""
    bm = bmesh.new()
    levels = 10
    profile_pts = 16
    rings = []
    for li in range(levels + 1):
        t = li / levels
        z = t * height
        chord = chord_base * (1.0 - 0.62 * (t ** 1.35))
        thick = chord * (0.14 * (1.0 - 0.4 * t))
        sweep = 1.6 * (t ** 1.7)
        ring = []
        for pi in range(profile_pts):
            ang = 2.0 * math.pi * pi / profile_pts
            # Simple cambered teardrop airfoil
            x = (math.cos(ang) * 0.5 + 0.5) * chord - 0.25 * chord + sweep
            camber = 0.08 * chord * math.sin(ang) * (1.0 - t * 0.5)
            y = math.sin(ang) * thick * (0.7 + 0.3 * math.cos(ang * 0.5)) + camber
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for li in range(levels):
        for pi in range(profile_pts):
            np = (pi + 1) % profile_pts
            bm.faces.new((rings[li][pi], rings[li][np], rings[li + 1][np], rings[li + 1][pi]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    sail = link_obj(name, mesh, mat, smooth=True)
    sail.location = (base_pos[0], base_pos[1], base_pos[2] + 0.1)
    sail.rotation_euler = (math.radians(tilt_deg), 0.0, math.radians(yaw_deg))

    # Rooted brass mast spine hugging the leading edge inside the airfoil
    mast_x = base_pos[0] + math.cos(math.radians(yaw_deg)) * (0.05 * chord_base)
    mast_y = base_pos[1] + math.sin(math.radians(yaw_deg)) * (0.05 * chord_base)
    mast = add_cylinder(
        f"{name}_Mast",
        0.16, 0.06, height * 0.94,
        (mast_x, mast_y, base_pos[2] + height * 0.45),
        segs=16, mat=mast_mat, smooth=True
    )
    mast.rotation_euler = (math.radians(tilt_deg), 0.0, math.radians(yaw_deg))

    # Bronze/brass stepped collar base anchoring sail cleanly to deck
    add_cylinder(
        f"{name}_CollarBase",
        0.78, 0.62, 0.36,
        (base_pos[0] + math.cos(math.radians(yaw_deg)) * 0.25 * chord_base,
         base_pos[1] + math.sin(math.radians(yaw_deg)) * 0.25 * chord_base,
         base_pos[2] + 0.16),
        segs=16, mat=mast_mat, smooth=True
    )
    add_cylinder(
        f"{name}_CollarRim",
        0.56, 0.44, 0.42,
        (base_pos[0] + math.cos(math.radians(yaw_deg)) * 0.22 * chord_base,
         base_pos[1] + math.sin(math.radians(yaw_deg)) * 0.22 * chord_base,
         base_pos[2] + 0.44),
        segs=16, mat=mast_mat, smooth=True
    )

    # Subtle bronze structural rib bands across the airfoil wing-sail
    yaw_r = math.radians(yaw_deg)
    tilt_r = math.radians(tilt_deg)
    sail_rot_mat = Euler((tilt_r, 0.0, yaw_r)).to_matrix()
    for ri, t in enumerate([0.28, 0.54, 0.78]):
        chord = chord_base * (1.0 - 0.62 * (t ** 1.35))
        thick = chord * (0.14 * (1.0 - 0.4 * t))
        sweep = 1.6 * (t ** 1.7)
        local_center = Vector((0.25 * chord + sweep, 0.02 * chord, t * height + 0.1))
        world_center = Vector(base_pos) + sail_rot_mat @ local_center
        rib = add_box(
            f"{name}_Rib_{ri}",
            (chord * 0.98, thick * 2.18, 0.13),
            world_center,
            rot=(tilt_r, 0.0, yaw_r),
            mat=mast_mat,
            bevel_width=0.02,
        )
    return sail


def add_clustered_shrub(name, base_pos, radius, mat_foliage, mat_foliage_light=None, mat_terracotta=None, mat_stone=None, mat_soil=None):
    """Layered terracotta planter bed with crisp multi-tiered faceted cypress/botanical tufts."""
    bx, by, bz = base_pos
    # Outer low stone planter base seated on terrace
    if mat_stone is not None:
        add_cylinder(f"{name}_StoneBase", radius * 1.32, radius * 1.40, 0.30, (bx, by, bz + 0.15), segs=8, mat=mat_stone, smooth=False)
    # Terracotta stepped inner rim & lip
    if mat_terracotta is not None:
        add_cylinder(f"{name}_TerracottaBody", radius * 1.18, radius * 1.26, 0.36, (bx, by, bz + 0.42), segs=8, mat=mat_terracotta, smooth=False)
        add_cylinder(f"{name}_TerracottaRim", radius * 1.32, radius * 1.32, 0.12, (bx, by, bz + 0.62), segs=8, mat=mat_terracotta, smooth=False)
    # Dark soil bed inside planter
    soil_z = bz + 0.56
    if mat_soil is not None:
        add_cylinder(f"{name}_Soil", radius * 1.08, radius * 1.08, 0.12, (bx, by, soil_z), segs=8, mat=mat_soil, smooth=False)

    f_dark = mat_foliage
    f_light = mat_foliage_light if mat_foliage_light is not None else mat_foliage

    # Central tall multi-tiered faceted cypress tuft (alternating dark/light emerald tiers)
    tiers = [
        (0.0, 0.0, 0.24, radius * 0.58, radius * 0.36, 0.48, f_dark),
        (0.0, 0.0, 0.62, radius * 0.48, radius * 0.26, 0.46, f_light),
        (0.0, 0.0, 0.98, radius * 0.34, radius * 0.06, 0.46, f_dark),
    ]
    for ti, (ox, oy, oz, r1, r2, h, mat_t) in enumerate(tiers):
        add_cylinder(
            f"{name}_Cypress_{ti}", r1, r2, h,
            (bx + ox, by + oy, soil_z + oz),
            segs=7, mat=mat_t, rot=(0, 0, ti * 0.42), smooth=False
        )

    # Secondary faceted botanical accent tufts nestled around the cypress base
    sub_tufts = [
        (radius * 0.52, radius * 0.20, 0.20, radius * 0.34, radius * 0.18, 0.34, f_light),
        (-radius * 0.48, radius * 0.28, 0.18, radius * 0.32, radius * 0.16, 0.32, f_dark),
        (radius * 0.08, -radius * 0.50, 0.19, radius * 0.33, radius * 0.15, 0.34, f_light),
        (-radius * 0.28, -radius * 0.38, 0.26, radius * 0.26, radius * 0.08, 0.36, f_dark),
    ]
    for si, (ox, oy, oz, r1, r2, h, mat_t) in enumerate(sub_tufts):
        add_cylinder(
            f"{name}_Tuft_{si}", r1, r2, h,
            (bx + ox, by + oy, soil_z + oz),
            segs=6, mat=mat_t, rot=(0.08 * (si - 1.5), 0.06 * (si % 2 - 0.5), si * 0.6), smooth=False
        )
    return None


def add_scale_dummy(name, pos, mat_body, mat_accent):
    """Stylized ~1.4m Roblox-proportion scale figure rooted cleanly at pos.z."""
    x, y, z = pos
    # Legs (0.0 -> 0.52)
    add_box(f"{name}_LegL", (0.20, 0.22, 0.52), (x - 0.12, y, z + 0.26), mat=mat_body, bevel_width=0.02)
    add_box(f"{name}_LegR", (0.20, 0.22, 0.52), (x + 0.12, y, z + 0.26), mat=mat_body, bevel_width=0.02)
    # Torso (0.52 -> 1.04)
    add_box(f"{name}_Torso", (0.46, 0.24, 0.52), (x, y, z + 0.78), mat=mat_accent, bevel_width=0.03)
    # Arms
    add_box(f"{name}_ArmL", (0.16, 0.18, 0.48), (x - 0.34, y, z + 0.78), mat=mat_body, bevel_width=0.02)
    add_box(f"{name}_ArmR", (0.16, 0.18, 0.48), (x + 0.34, y, z + 0.78), mat=mat_body, bevel_width=0.02)
    # Head (1.04 -> 1.40)
    add_cylinder(f"{name}_Head", 0.17, 0.17, 0.34, (x, y, z + 1.22), segs=18, mat=mat_accent, smooth=True)


def add_double_halo_anchor(name, base_pos, post_height, yaw_deg, mats, omnidirectional_cross=False, ring_mat_key="cyan"):
    """
    Deep navy/dark-bronze solid halo collar with proud glowing grapple rings on BOTH faces.
    Dual-coded: #00F0FF cyan (T4) -> #FF24DB electric magenta (T5).
    When omnidirectional_cross=True, adds a perpendicular/tilted cross-hoop so the ring
    silhouette reads unmistakably from both hero AND opposite-azimuth overview cameras.
    """
    bx, by, bz = base_pos
    post_h = post_height
    ring_mat = mats[ring_mat_key]
    add_cylinder(f"{name}_Base", 0.48, 0.36, 0.45, (bx, by, bz + 0.225), segs=16, mat=mats["brass"], smooth=True)
    add_cylinder(f"{name}_Post", 0.19, 0.15, post_h, (bx, by, bz + post_h * 0.5), segs=16, mat=mats["navy"], smooth=True)

    ring_z = bz + post_h + 0.78
    yaw = math.radians(yaw_deg)

    # Primary upright halo collar (deep navy outer)
    collar = add_torus(
        f"{name}_Collar_A", 0.88, 0.16, (bx, by, ring_z),
        rot=(math.pi / 2.0, 0.0, yaw), major_segs=24, minor_segs=8, mat=mats["navy"]
    )
    # Proud glowing grapple rings on BOTH faces of the collar
    nx, ny = -math.sin(yaw), math.cos(yaw)
    for sign, label in [(-1.0, "F"), (1.0, "B")]:
        add_torus(
            f"{name}_Ring_{label}", 0.88, 0.068,
            (bx + nx * sign * 0.13, by + ny * sign * 0.13, ring_z),
            rot=(math.pi / 2.0, 0.0, yaw), major_segs=24, minor_segs=8, mat=ring_mat
        )

    if omnidirectional_cross:
        # Cross-hoop perpendicular + tilted upward-facing halo so NEVER edge-on from any azimuth
        add_torus(
            f"{name}_Collar_B", 0.76, 0.13, (bx, by, ring_z),
            rot=(math.pi / 2.0, 0.0, yaw + math.pi / 2.0), major_segs=24, minor_segs=8, mat=mats["navy"]
        )
        add_torus(
            f"{name}_Ring_Cross", 0.76, 0.062, (bx, by, ring_z),
            rot=(math.pi / 2.0, 0.0, yaw + math.pi / 2.0), major_segs=24, minor_segs=8, mat=ring_mat
        )
        # Tilted upward-facing ring for elevated overview readability
        add_torus(
            f"{name}_Ring_Tilt", 1.02, 0.062, (bx, by, ring_z),
            rot=(math.radians(28), math.radians(15), yaw), major_segs=24, minor_segs=8, mat=ring_mat
        )
    return collar


def add_fluted_column(name, base_pos, height, radius, mat_gold, mat_stone, mat_bronze=None):
    x, y, z = base_pos
    bronze = mat_bronze if mat_bronze is not None else mat_gold
    # Classical stepped stone base plinth + bronze torus collar
    add_cylinder(f"{name}_PlinthBase", radius * 1.85, radius * 1.85, 0.34, (x, y, z + 0.17), segs=8, mat=mat_stone, smooth=False)
    add_cylinder(f"{name}_PlinthStep", radius * 1.56, radius * 1.42, 0.32, (x, y, z + 0.48), segs=8, mat=mat_stone, smooth=False)
    add_torus(f"{name}_BaseCollar", radius * 1.24, radius * 0.22, (x, y, z + 0.72), major_segs=12, minor_segs=6, mat=bronze, smooth=True)
    add_torus(f"{name}_BaseAstragal", radius * 1.08, radius * 0.12, (x, y, z + 0.94), major_segs=12, minor_segs=6, mat=mat_gold, smooth=True)

    # Fluted tapered gold shaft
    shaft_h = max(0.8, height - 1.66)
    shaft_zc = z + 0.80 + shaft_h * 0.5
    add_cylinder(f"{name}_Shaft", radius * 1.02, radius * 0.90, shaft_h, (x, y, shaft_zc), segs=12, mat=mat_gold, smooth=True)
    # 8 crisp vertical flute ribs merged into a single mesh per column
    bm_flutes = bmesh.new()
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        rx = math.cos(ang) * radius * 0.96
        ry = math.sin(ang) * radius * 0.96
        xf = Matrix.Translation((rx, ry, 0.0)) @ Matrix.Rotation(ang, 4, 'Z')
        bmesh.ops.create_cone(
            bm_flutes, cap_ends=True, cap_tris=False, segments=6,
            radius1=radius * 0.16, radius2=radius * 0.13, depth=shaft_h - 0.16, matrix=xf
        )
    flutes_mesh = bpy.data.meshes.new(f"{name}_Flutes")
    bm_flutes.to_mesh(flutes_mesh)
    bm_flutes.free()
    flutes_obj = link_obj(f"{name}_Flutes", flutes_mesh, mat_gold, smooth=False)
    flutes_obj.location = (x, y, shaft_zc)

    # Classical bronze collar necking + flared stone echinus & abacus capital
    cap_z = z + height
    add_torus(f"{name}_CapNecking", radius * 1.06, radius * 0.13, (x, y, cap_z - 0.84), major_segs=12, minor_segs=6, mat=bronze, smooth=True)
    add_torus(f"{name}_CapCollar", radius * 1.22, radius * 0.17, (x, y, cap_z - 0.62), major_segs=12, minor_segs=6, mat=mat_gold, smooth=True)
    add_cylinder(f"{name}_CapEchinus", radius * 1.18, radius * 1.62, 0.34, (x, y, cap_z - 0.40), segs=8, mat=bronze, smooth=False)
    add_cylinder(f"{name}_CapAbacus", radius * 1.82, radius * 1.82, 0.24, (x, y, cap_z - 0.12), segs=8, mat=mat_stone, smooth=False)


# ---------------------------------------------------------------------------
# Scene Assembly: Option A — Sunlit Solarpunk Terraced Spiral
# ---------------------------------------------------------------------------
def build_scene():
    mats = {
        "limestone": make_limestone_mat("Limestone", (0.91, 0.86, 0.76), (0.74, 0.68, 0.58), roughness=0.58),
        "limestone_dark": make_limestone_mat("Limestone_Dark", (0.70, 0.64, 0.56), (0.54, 0.49, 0.43), roughness=0.66),
        "brass": make_mat("Gilded_Brass", (0.88, 0.68, 0.28), metallic=0.86, roughness=0.30),
        "solar_gold": make_mat("Solar_Gold", (1.0, 0.80, 0.26), metallic=0.88, roughness=0.29),
        "solar_gold_glow": make_mat("Solar_Gold_Glow", T5_COLOR, metallic=0.65, roughness=0.24, emission=T5_COLOR, emission_strength=0.65),
        "t4_amber": make_mat("T4_Amber", T4_COLOR, metallic=0.18, roughness=0.28, emission=T4_COLOR, emission_strength=0.42),
        "navy": make_mat("Deep_Navy_Bronze", (0.10, 0.16, 0.30), metallic=0.48, roughness=0.38),
        "sail": make_mat("Sail_Ivory", (0.97, 0.94, 0.87), metallic=0.04, roughness=0.38, coat=0.22),
        "cyan": make_mat("Cyan_Grapple", CYAN_GRAPPLE, metallic=0.08, roughness=0.14, emission=CYAN_GRAPPLE, emission_strength=4.5),
        "magenta": make_mat("Magenta_T5_Grapple", MAGENTA_T5, metallic=0.08, roughness=0.14, emission=MAGENTA_T5, emission_strength=4.8),
        "water": make_water_mat("Sapphire_Pool"),
        "foliage": make_mat("Terrace_Foliage_Dark", (0.14, 0.44, 0.22), metallic=0.0, roughness=0.68),
        "foliage_light": make_mat("Terrace_Foliage_Light", (0.28, 0.64, 0.30), metallic=0.0, roughness=0.62),
        "terracotta": make_mat("Planter_Terracotta", (0.72, 0.34, 0.22), metallic=0.02, roughness=0.68),
        "soil": make_mat("Planter_Soil", (0.24, 0.16, 0.11), metallic=0.0, roughness=0.88),
        "dummy_body": make_mat("Dummy_Body", (0.16, 0.22, 0.34), metallic=0.10, roughness=0.46),
        "dummy_accent": make_mat("Dummy_Accent", (0.88, 0.20, 0.24), metallic=0.12, roughness=0.34),
    }

    # 1. Stepped faceted limestone & gilded-brass retaining ring (z = -2.2 .. 0.0)
    add_cylinder("Foundation_Pool_Floor", 11.4, 11.4, 1.2, (0, 0, -2.0), segs=16, mat=mats["limestone_dark"], smooth=False)
    add_cylinder("Foundation_Pool_Water", 10.6, 10.6, 0.35, (0, 0, -1.25), segs=32, mat=mats["water"], smooth=True)
    add_arc_deck("Foundation_Rim_Lower", 9.6, 12.6, 0, 360, -2.3, -0.6, segs=16, mat=mats["limestone_dark"])
    add_arc_deck("Foundation_Rim_Upper", 9.9, 12.2, 0, 360, -0.6, 0.05, segs=16, mat=mats["limestone"])
    add_torus("Foundation_Rim_BrassTrim", 11.95, 0.16, (0, 0, 0.04), major_segs=32, minor_segs=10, mat=mats["brass"], smooth=True)

    # Horizontal stone belt course & subtle undercut brass drip trim around lower drum wall
    add_arc_deck("Foundation_Belt_Lower", 12.35, 12.78, 0, 360, -2.18, -1.96, segs=16, mat=mats["limestone"])
    add_arc_deck("Foundation_Belt_Mid", 12.32, 12.72, 0, 360, -0.78, -0.58, segs=16, mat=mats["limestone"])
    add_torus("Foundation_DripTrim_Brass", 12.56, 0.09, (0, 0, -0.82), major_segs=16, minor_segs=8, mat=mats["brass"], smooth=False)

    # 16 Foundation pilasters grounded to rim base + recessed relief panels between them
    for i in range(16):
        ang = 2.0 * math.pi * i / 16
        px, py = math.cos(ang) * 12.15, math.sin(ang) * 12.15
        p = add_box(f"Foundation_Pilaster_{i:02d}", (0.72, 0.55, 2.55), (px, py, -1.1), rot=(0, 0, ang), mat=mats["brass"], bevel_width=0.04)
        # Recessed relief panel framed between pilasters on outer drum wall face
        mid_ang = ang + math.pi / 16.0
        rx, ry = math.cos(mid_ang) * 12.36, math.sin(mid_ang) * 12.36
        add_box(f"Foundation_ReliefFrame_{i:02d}", (0.18, 2.55, 1.02), (rx, ry, -1.38), rot=(0, 0, mid_ang), mat=mats["limestone"], bevel_width=0.03)
        add_box(f"Foundation_ReliefArch_{i:02d}", (0.24, 1.95, 0.16), (rx, ry, -0.92), rot=(0, 0, mid_ang), mat=mats["brass"], bevel_width=0.02)

    # 2. T4 Launch Dock (z = 0.0) around south-west arc (-150° to -40°)
    add_arc_deck("T4_Dock_Deck", 6.2, 11.8, -155, -35, -0.8, 0.0, segs=22, mat=mats["limestone"])
    add_arc_deck("T4_Dock_AccentBand", 11.15, 12.02, -155, -35, -0.22, 0.24, segs=22, mat=mats["t4_amber"])
    add_arc_deck("T4_Dock_AmberRail", 11.45, 11.72, -155, -35, 0.62, 0.78, segs=22, mat=mats["t4_amber"])
    for rdeg in range(-150, -34, 24):
        ra = math.radians(rdeg)
        add_cylinder(f"T4_RailPost_{rdeg}", 0.10, 0.10, 0.78, (11.58 * math.cos(ra), 11.58 * math.sin(ra), 0.39), segs=8, mat=mats["brass"])
    add_arc_deck("T4_Dock_InnerCurb", 6.1, 6.5, -155, -35, 0.0, 0.42, segs=22, mat=mats["brass"])

    # Rooted stone support piers under T4 dock (seated cleanly inside slab, no z-fighting)
    for deg in [-145, -115, -85, -50]:
        a = math.radians(deg)
        add_cylinder(f"T4_Pier_{deg}", 0.95, 0.85, 1.85, (9.0 * math.cos(a), 9.0 * math.sin(a), -1.125), segs=12, mat=mats["limestone_dark"], smooth=False)

    # Stylized ~1.4m Roblox-proportion ScaleDummy_T4 standing clearly visible in sunlight on T4 dock
    da = math.radians(-110)
    add_scale_dummy("ScaleDummy_T4", (9.6 * math.cos(da), 9.6 * math.sin(da), 0.0), mats["dummy_body"], mats["dummy_accent"])

    # 3. Ascending Curved Viaduct Ramp (z = 0.0 -> 4.5, -35° -> 48°)
    add_ramp_arc("Spiral_Viaduct_A", 6.4, 9.8, -35, 48, 0.0, 4.5, 0.65, segs=24, mat=mats["limestone"])
    add_ramp_arc("Spiral_Viaduct_A_Trim", 9.65, 10.05, -35, 48, 0.08, 4.58, 0.35, segs=24, mat=mats["brass"])
    for idx, deg in enumerate([-12, 14, 38]):
        a = math.radians(deg)
        h = 0.0 + (4.5 * ((deg - (-35)) / 83.0)) + 1.05
        add_fluted_column(f"Viaduct_Col_{idx}", (8.1 * math.cos(a), 8.1 * math.sin(a), -1.4), h, 0.46, mats["solar_gold"], mats["limestone"], mat_bronze=mats["brass"])

    # 4. Mid Terrace (z = 4.5 -> 6.8, 48° -> 132°)
    add_arc_deck("Mid_Terrace_Platform", 5.8, 10.8, 48, 128, 3.85, 4.5, segs=20, mat=mats["limestone"])
    add_arc_deck("Mid_Terrace_Upper", 5.4, 9.6, 82, 148, 6.1, 6.8, segs=18, mat=mats["limestone"])
    add_arc_deck("Mid_Terrace_UpperRim", 9.45, 9.75, 82, 148, 6.45, 6.88, segs=18, mat=mats["brass"])
    # Smooth stepped apron aligned flush with Spiral_Ramp_B & Mid_Terrace_Upper radii (zero overhang shelf or jagged notch)
    apron_steps = 12
    for si in range(apron_steps):
        frac = (si + 1) / (apron_steps + 1.0)
        step_z_top = 4.5 + (6.8 - 4.5) * frac
        step_z_bot = 4.5 + (6.8 - 4.5) * max(0.0, (si - 1) / (apron_steps + 1.0)) - 0.18
        step_a0 = 56.0 + si * 2.25
        step_a1 = 84.0
        add_arc_deck(f"Mid_Terrace_ApronStep_{si:02d}", 5.80, 9.58, step_a0, step_a1, step_z_bot, step_z_top, segs=12, mat=mats["limestone"])
    add_ramp_arc("Spiral_Ramp_B", 5.80, 9.58, 56, 90, 4.5, 6.8, 0.65, segs=24, mat=mats["limestone"])
    add_ramp_arc("Spiral_Ramp_B_OuterCurb", 9.48, 9.74, 56, 86, 4.54, 6.84, 0.34, segs=24, mat=mats["brass"])
    add_arc_deck("Mid_Terrace_BrassEdge", 10.4, 10.9, 48, 128, 4.35, 4.65, segs=20, mat=mats["brass"])
    for idx, deg in enumerate([60, 88, 118]):
        a = math.radians(deg)
        top_z = 4.5 if deg < 85 else 6.8
        add_fluted_column(f"Mid_Col_{idx}", (8.4 * math.cos(a), 8.4 * math.sin(a), -1.4), top_z + 1.12, 0.52, mats["solar_gold"], mats["limestone"], mat_bronze=mats["brass"])

    # Layered terracotta planter beds with multi-tiered faceted cypress/botanical tufts
    for idx, (deg, pr) in enumerate([(52, 8.2), (102, 6.7), (134, 6.7)]):
        a = math.radians(deg)
        tz = 4.5 if deg < 82 else 6.8
        px, py = pr * math.cos(a), pr * math.sin(a)
        add_clustered_shrub(
            f"Planter_{idx}", (px, py, tz), 0.78,
            mats["foliage"], mat_foliage_light=mats["foliage_light"],
            mat_terracotta=mats["terracotta"], mat_stone=mats["limestone_dark"], mat_soil=mats["soil"]
        )

    # 5. Upper Ascending Ramp (z = 6.8 -> 11.0, 148° -> 215°)
    add_ramp_arc("Spiral_Viaduct_B", 5.8, 8.9, 148, 222, 6.8, 11.0, 0.6, segs=20, mat=mats["limestone"])
    add_ramp_arc("Spiral_Viaduct_B_Trim", 8.75, 9.1, 148, 222, 6.9, 11.1, 0.32, segs=20, mat=mats["solar_gold"])
    for idx, deg in enumerate([166, 198]):
        a = math.radians(deg)
        tz = 6.8 + 4.2 * ((deg - 148) / 74.0)
        add_fluted_column(f"UpperRamp_Col_{idx}", (7.3 * math.cos(a), 7.3 * math.sin(a), -1.4), tz + 1.10, 0.50, mats["solar_gold"], mats["limestone"], mat_bronze=mats["brass"])

    # 6. T5 Astrolabe Central Crown Tower & Upper Ring Gallery (z = 11.0, finial ~18.5)
    # 8 Fluted solar-gold columns rising straight from the pool floor island up under z=10.35
    add_cylinder("T5_Central_Island", 4.9, 4.5, 2.2, (0, 0, -0.9), segs=16, mat=mats["limestone_dark"], smooth=False)
    add_cylinder("T5_Central_Core", 2.8, 2.4, 10.65, (0, 0, 5.125), segs=8, mat=mats["limestone"], smooth=False)
    # Horizontal stone belt courses, undercut brass drip trim, and pilaster relief ribs on octagonal drum wall
    for bz, br in [(1.45, 2.82), (5.80, 2.66), (9.45, 2.50)]:
        add_cylinder(f"T5_Core_Belt_{bz:.1f}", br + 0.14, br + 0.14, 0.32, (0, 0, bz), segs=8, mat=mats["limestone_dark"], smooth=False)
        add_torus(f"T5_Core_BrassDrip_{bz:.1f}", br + 0.14, 0.085, (0, 0, bz - 0.18), major_segs=8, minor_segs=8, mat=mats["brass"], smooth=False)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8
        # Drum wall pilaster relief aligned with each gold column
        add_box(f"T5_Core_Pilaster_{k}", (0.36, 0.42, 9.6), (2.68 * math.cos(ang), 2.68 * math.sin(ang), 5.0), rot=(0, 0, ang), mat=mats["limestone_dark"], bevel_width=0.03)
        # Sculpted fluted T5 gold column with stepped stone/bronze base & collar capital
        cx, cy = 4.1 * math.cos(ang), 4.1 * math.sin(ang)
        add_fluted_column(f"T5_GoldCol_{k}", (cx, cy, -0.1), 10.45, 0.36, mats["solar_gold"], mats["limestone"], mat_bronze=mats["brass"])

    # Upper Ring Gallery (z = 11.0) with radial brass paving seams & low stepped outer curb
    add_arc_deck("T5_Ring_Gallery", 2.4, 6.2, 0, 360, 10.2, 11.0, segs=28, mat=mats["limestone"])
    add_arc_deck("T5_Gallery_StepCurb", 5.82, 6.22, 0, 360, 10.98, 11.18, segs=28, mat=mats["limestone_dark"])
    add_torus("T5_Gallery_GoldRim", 6.22, 0.22, (0, 0, 11.05), major_segs=32, minor_segs=8, mat=mats["solar_gold"])
    add_torus("T5_Gallery_InnerRim", 2.42, 0.16, (0, 0, 11.05), major_segs=24, minor_segs=8, mat=mats["brass"])
    add_torus("T5_Gallery_MidSeam", 4.30, 0.055, (0, 0, 11.005), major_segs=28, minor_segs=6, mat=mats["brass"])
    for k in range(8):
        ang = k * math.pi / 4.0 + math.pi / 8.0
        add_box(
            f"T5_Gallery_Seam_{k}",
            (3.25, 0.085, 0.04),
            (4.18 * math.cos(ang), 4.18 * math.sin(ang), 11.012),
            rot=(0, 0, ang),
            mat=mats["brass"],
        )

    # Trunnion-mounted interlocking astrolabe rings (z = 14.2, finial ~18.5)
    astrolabe_z = 14.1
    # Heavy trunnion piers rooted on T5 ring gallery
    for sign, label in [(-1, "L"), (1, "R")]:
        add_box(f"T5_TrunnionPier_{label}", (0.72, 0.72, 3.3), (sign * 3.85, 0.0, 12.65), mat=mats["brass"], bevel_width=0.06)
        add_cylinder(f"T5_TrunnionAxle_{label}", 0.22, 0.22, 1.0, (sign * 3.55, 0.0, astrolabe_z), rot=(0, math.pi / 2, 0), segs=12, mat=mats["solar_gold"])

    # Interlocking solar-gold astrolabe rings (warm solar gold only — NO cyan outside grapple anchors!)
    add_torus("T5_Astrolabe_Outer", 3.35, 0.20, (0, 0, astrolabe_z), rot=(math.pi / 2, 0, 0), major_segs=36, minor_segs=10, mat=mats["solar_gold"])
    add_torus("T5_Astrolabe_Mid", 2.65, 0.16, (0, 0, astrolabe_z), rot=(math.radians(62), math.radians(28), 0), major_segs=32, minor_segs=8, mat=mats["brass"])
    add_torus("T5_Astrolabe_Inner", 1.95, 0.13, (0, 0, astrolabe_z), rot=(math.radians(28), math.radians(-52), 0), major_segs=28, minor_segs=8, mat=mats["solar_gold"])
    add_torus("T5_Astrolabe_Equatorial", 3.10, 0.10, (0, 0, astrolabe_z), rot=(0, 0, 0), major_segs=32, minor_segs=8, mat=mats["solar_gold_glow"])

    # Central gilded finial spire (top ~18.5)
    add_cylinder("T5_Astrolabe_Spindle", 0.18, 0.10, 7.2, (0, 0, 14.5), segs=12, mat=mats["solar_gold"])
    add_cylinder("T5_Astrolabe_CoreOrb", 0.58, 0.58, 0.9, (0, 0, astrolabe_z), segs=14, mat=mats["t4_amber"])
    add_cylinder("T5_Finial_Cone", 0.34, 0.03, 1.55, (0, 0, 17.85), segs=12, mat=mats["solar_gold"])

    # 7. Sculpted Tapered Airfoil Wing-Sails
    add_airfoil_sail("T4_Sail_A", (-9.4, -5.8, 0.0), 7.8, 2.5, yaw_deg=35, tilt_deg=10, mat=mats["sail"], mast_mat=mats["brass"])
    add_airfoil_sail("T4_Sail_B", (4.6, -9.8, 0.0), 6.9, 2.2, yaw_deg=-25, tilt_deg=-8, mat=mats["sail"], mast_mat=mats["brass"])
    add_airfoil_sail("Mid_Sail", (1.8, 9.6, 4.5), 7.4, 2.35, yaw_deg=142, tilt_deg=11, mat=mats["sail"], mast_mat=mats["brass"])

    # 8. Dual-coded Grapple Rings on Deep Navy Halo Collars: #00F0FF Cyan (T4) -> #FF24DB Magenta (T5)
    # All 4 anchors sit on outer rims with clear sky/stone sightlines (zero pillar occlusion!)
    add_double_halo_anchor("Grapple_T4_Dock", (-2.8, -10.0, 0.0), 2.3, 18.0, mats, omnidirectional_cross=True, ring_mat_key="cyan")
    add_double_halo_anchor("Grapple_LowerMid", (9.1, 1.5, 2.38), 2.2, 72.0, mats, omnidirectional_cross=True, ring_mat_key="cyan")
    add_double_halo_anchor("Grapple_MidTerrace", (-8.5, 2.25, 7.68), 2.0, 155.0, mats, omnidirectional_cross=True, ring_mat_key="magenta")
    add_double_halo_anchor("Grapple_T5_Approach", (-5.85, 0.0, 11.0), 2.0, -25.0, mats, omnidirectional_cross=True, ring_mat_key="magenta")


# ---------------------------------------------------------------------------
# Lighting, World, Camera & Render
# ---------------------------------------------------------------------------
def setup_world_and_lights():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Solarpunk_Sky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = -0.18
    map_r.inputs["From Max"].default_value = 0.42
    map_r.clamp = True

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.08, 0.22, 0.52, 1.0)  # rich azure nadir for overview
    e_h = ramp.color_ramp.elements.new(0.32)
    e_h.color = (0.62, 0.70, 0.78, 1.0)  # crisp sunlit horizon glow
    e_mid = ramp.color_ramp.elements.new(0.55)
    e_mid.color = (0.11, 0.32, 0.78, 1.0)  # rich cerulean mid-sky
    ramp.color_ramp.elements[-1].position = 1.0
    ramp.color_ramp.elements[-1].color = (0.03, 0.16, 0.62, 1.0)  # rich deep cerulean zenith

    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.85
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm crisp key sun
    sun_data = bpy.data.lights.new("Key_Sun", type='SUN')
    sun_data.energy = 4.6
    sun_data.color = (1.0, 0.95, 0.84)
    sun_data.angle = math.radians(1.6)
    sun = bpy.data.objects.new("Key_Sun", sun_data)
    bpy.context.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(52), math.radians(16), math.radians(-38))

    # Gentle cool sky fill area light for silky noise-free shaded limestone
    fill_data = bpy.data.lights.new("Fill_Sky", type='AREA')
    fill_data.energy = 900.0
    fill_data.size = 18.0
    fill_data.color = (0.72, 0.86, 1.0)
    fill = bpy.data.objects.new("Fill_Sky", fill_data)
    bpy.context.collection.objects.link(fill)
    fill.location = (-18.0, 14.0, 16.0)
    direction = Vector((0.0, 0.0, 5.0)) - fill.location
    fill.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

    # Warm sandstone/gold bounce fill from shaded side so gold columns stay rich warm brushed gold
    bounce_data = bpy.data.lights.new("Warm_Gold_Bounce", type='AREA')
    bounce_data.energy = 680.0
    bounce_data.size = 20.0
    bounce_data.color = (1.0, 0.88, 0.68)
    bounce = bpy.data.objects.new("Warm_Gold_Bounce", bounce_data)
    bpy.context.collection.objects.link(bounce)
    bounce.location = (16.0, -18.0, 7.0)
    direction_b = Vector((0.0, 0.0, 6.0)) - bounce.location
    bounce.rotation_euler = direction_b.to_track_quat('-Z', 'Y').to_euler()


def point_camera(cam, loc, target, lens=32.0):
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

    # Guard denoiser availability (Blender 3.4 build may lack OIDN)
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
    scene.view_settings.exposure = -0.25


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
        "option": "option_a",
        "title": "Sunlit Solarpunk Terraced Spiral",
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

    # Hero shot (generous margin around bottom foundation rim and top finial ~18.6; clear gap beside T5 left pier)
    point_camera(cam, (-6.0, -38.0, 12.4), (0.0, 0.0, 7.2), lens=25.0)
    hero_png = os.path.join(args.out_dir, "option_a_hero.png")
    bpy.context.scene.render.filepath = hero_png
    bpy.ops.render.render(write_still=True)
    denoise_png(hero_png)
    save_compressed_jpg(hero_png, os.path.join(args.out_dir, "option_a_hero.jpg"))

    # Opposite-azimuth elevated overview shot showing full spiral & omnidirectional lower-mid anchor
    point_camera(cam, (26.5, 25.5, 24.5), (0.0, 0.0, 6.2), lens=25.0)
    over_png = os.path.join(args.out_dir, "option_a_overview.png")
    bpy.context.scene.render.filepath = over_png
    bpy.ops.render.render(write_still=True)
    denoise_png(over_png)
    save_compressed_jpg(over_png, os.path.join(args.out_dir, "option_a_overview.jpg"))


if __name__ == "__main__":
    main()
