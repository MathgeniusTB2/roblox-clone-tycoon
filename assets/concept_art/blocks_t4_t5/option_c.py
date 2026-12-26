#!/usr/bin/env python3
"""
Option C: Brutalist Volcanic Forge Stepped Fortress Bridge
T4 Aether Shipyard (Grapple) -> T5 Sun-Astrolabe (Apex / Long Tether)

Self-contained headless Blender Python script (compatible with Blender 3.4 & 5.x).
Usage:
    blender --background --python option_c.py -- --out_dir /path/to/renders
"""

import argparse
import json
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector


# ---------------------------------------------------------------------------
# Grounding Constants (src/ReplicatedStorage/Shared/GameConfig.luau)
# ---------------------------------------------------------------------------
CELL_STUDS = 48
M_TO_STUDS = 3.57
T4_COLOR = (242 / 255.0, 142 / 255.0, 72 / 255.0)   # #F28E48
T5_COLOR = (255 / 255.0, 216 / 255.0, 78 / 255.0)   # #FFD84E
ICE_CYAN = (0.22, 0.949, 1.0)                       # #38F2FF (T4 anchors)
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


def make_mat(name, color, metallic=0.0, roughness=0.5, emission=None, emission_strength=0.0, is_linear=False):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    lin_col = color if is_linear else srgb_to_linear(color)
    set_bsdf(bsdf, ["Base Color"], (*lin_col, 1.0))
    set_bsdf(bsdf, ["Metallic"], metallic)
    set_bsdf(bsdf, ["Roughness"], roughness)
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


def add_box(name, size, location, rot=(0, 0, 0), mat=None, bevel_width=0.0, bevel_segments=2, smooth=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel_width > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_width, segments=bevel_segments, affect='EDGES', clamp_overlap=True)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    use_smooth = (bevel_width > 0.0) if smooth is None else smooth
    obj = link_obj(name, mesh, mat, smooth=use_smooth)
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


def add_torus(name, major_r, minor_r, location, rot=(0, 0, 0), major_segs=48, minor_segs=12, mat=None, smooth=True):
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


def add_scale_dummy(name, pos, mat_body, mat_accent):
    x, y, z = pos
    add_box(f"{name}_LegL", (0.20, 0.22, 0.52), (x - 0.12, y, z + 0.26), mat=mat_body, bevel_width=0.02)
    add_box(f"{name}_LegR", (0.20, 0.22, 0.52), (x + 0.12, y, z + 0.26), mat=mat_body, bevel_width=0.02)
    add_box(f"{name}_Torso", (0.46, 0.24, 0.52), (x, y, z + 0.78), mat=mat_accent, bevel_width=0.03)
    add_box(f"{name}_ArmL", (0.16, 0.18, 0.48), (x - 0.34, y, z + 0.78), mat=mat_body, bevel_width=0.02)
    add_box(f"{name}_ArmR", (0.16, 0.18, 0.48), (x + 0.34, y, z + 0.78), mat=mat_body, bevel_width=0.02)
    add_cylinder(f"{name}_Head", 0.17, 0.17, 0.34, (x, y, z + 1.22), segs=18, mat=mat_accent, smooth=True)


def add_brazier(name, pos, mat_bronze, mat_ember):
    x, y, z = pos
    add_box(f"{name}_Ped", (0.85, 0.85, 0.9), (x, y, z + 0.45), mat=mat_bronze, bevel_width=0.05)
    add_cylinder(f"{name}_Bowl", 0.45, 0.72, 0.55, (x, y, z + 1.15), segs=8, mat=mat_bronze, smooth=False)
    add_cylinder(f"{name}_Ember", 0.52, 0.38, 0.26, (x, y, z + 1.44), segs=8, mat=mat_ember, smooth=False)


def add_mechanical_shackle_ring(name, mount_pos, boom_tip, yaw_deg, mats, cross_hoop=False, ring_mat_key="ice_cyan", boom_radius=0.20):
    """
    Industrial mechanical grapple ring / forged shackle target hoop:
    - Solid forged-copper cantilever boom from mount_pos -> boom_tip
    - Top/bottom clevis shackle brackets bolted onto the boom
    - Chunky dark-bronze OCTAGONAL beveled outer ring frame (hollow open center!)
    - 4 sleek cardinal collar clamps around the frame perimeter
    - Crisp recessed glowing inner target rings on BOTH faces (ice-cyan #38F2FF for T4, magenta #FF24DB for T5)
    """
    m0 = Vector(mount_pos)
    bt = Vector(boom_tip)
    ring_mat = mats[ring_mat_key]
    add_beam(f"{name}_Boom", m0, bt, boom_radius, segs=8, mat=mats["copper"])
    add_box(f"{name}_MountPlate", (0.65, 0.65, 0.55), m0, mat=mats["dark_bronze"], bevel_width=0.04)

    # Ring center drops straight beneath clevis shackle bracket
    rc = bt + Vector((0.0, 0.0, -1.25))
    yaw = math.radians(yaw_deg)
    nx, ny = -math.sin(yaw), math.cos(yaw)
    tx, ty = math.cos(yaw), math.sin(yaw)

    # Top clevis shackle bracket linking boom tip to top of octagonal ring
    add_box(f"{name}_ClevisTop", (0.58, 0.48, 0.55), bt + Vector((0, 0, -0.22)), rot=(0, 0, yaw), mat=mats["dark_bronze"], bevel_width=0.04)
    add_cylinder(f"{name}_ClevisPin", 0.14, 0.14, 0.72, bt + Vector((0, 0, -0.28)), rot=(math.pi / 2, 0, yaw), segs=12, mat=mats["copper"])
    # Bottom clevis counter-lug
    add_box(f"{name}_ClevisBot", (0.52, 0.42, 0.38), rc + Vector((0, 0, -1.08)), rot=(0, 0, yaw), mat=mats["dark_bronze"], bevel_width=0.03)

    # Chunky dark-bronze OCTAGONAL outer ring frame (hollow, slightly slimmer for razor-clean silhouette)
    add_torus(
        f"{name}_OctFrame", 1.02, 0.18, rc,
        rot=(math.pi / 2.0, 0.0, yaw), major_segs=8, minor_segs=6, mat=mats["dark_bronze"], smooth=False
    )
    # 4 sleek low-profile cardinal collar clamps hugging the octagonal frame (no cluttered outer lumps)
    for k in range(4):
        ang = k * math.pi / 2.0 + math.pi / 4.0
        gx = rc.x + math.cos(ang) * 1.05 * tx
        gy = rc.y + math.cos(ang) * 1.05 * ty
        gz = rc.z + math.sin(ang) * 1.05
        add_box(
            f"{name}_Gusset_{k}", (0.16, 0.34, 0.12), (gx, gy, gz),
            rot=(0.0, -ang, yaw), mat=mats["copper"], bevel_width=0.015, bevel_segments=1, smooth=False
        )

    # Recessed glowing inner target rings on BOTH faces (hollow open center!)
    for sign, lbl in [(-1.0, "F"), (1.0, "B")]:
        add_torus(
            f"{name}_TargetRing_{lbl}", 0.80, 0.105,
            (rc.x + nx * sign * 0.12, rc.y + ny * sign * 0.12, rc.z),
            rot=(math.pi / 2.0, 0.0, yaw), major_segs=24, minor_segs=10, mat=ring_mat, smooth=True
        )

    if cross_hoop:
        # Optional perpendicular secondary target ring for strong 360-degree overview read
        add_torus(
            f"{name}_OctFrame_Cross", 0.82, 0.13, rc,
            rot=(math.pi / 2.0, 0.0, yaw + math.pi / 2.0), major_segs=8, minor_segs=6, mat=mats["dark_bronze"], smooth=False
        )
        add_torus(
            f"{name}_TargetRing_Cross", 0.68, 0.08, rc,
            rot=(math.pi / 2.0, 0.0, yaw + math.pi / 2.0), major_segs=24, minor_segs=10, mat=ring_mat, smooth=True
        )


def add_ramp_treads(name, center, length, width, thickness, pitch_deg, count, mat_tread):
    """Adds stepped structural tread ribs bolted along the upper face of an angled forge ramp."""
    cx, cy, cz = center
    pitch_r = math.radians(pitch_deg)
    cp, sp = math.cos(pitch_r), math.sin(pitch_r)
    for i in range(count):
        t = (i + 0.5) / count - 0.5
        s = t * (length - 0.8)
        # Local offset along sloped ramp surface (up = thickness * 0.5)
        ox = s * cp + (thickness * 0.5 + 0.06) * sp
        oz = -s * sp + (thickness * 0.5 + 0.06) * cp
        add_box(
            f"{name}_Tread_{i:02d}",
            (0.42, width * 0.94, 0.22),
            (cx + ox, cy, cz + oz),
            rot=(0.0, pitch_r, 0.0),
            mat=mat_tread,
            bevel_width=0.03,
        )


def add_monolith_pilasters(name, center_x, center_y, z_bot, z_top, width, depth, count, mat_basalt, mat_vent):
    h = z_top - z_bot
    zc = (z_bot + z_top) * 0.5
    for side in [-1.0, 1.0]:
        for i in range(count):
            t = (i / (count - 1) - 0.5) if count > 1 else 0.0
            px = center_x + t * width * 0.88
            py = center_y + side * (depth * 0.5 + 0.22)
            add_box(f"{name}_Pil_{side}_{i}", (0.72, 0.68, h), (px, py, zc), mat=mat_basalt, bevel_width=0.04)
            # Wall-anchored stepped lower buttress pier (flush footing anchored into rock, no loose wedged blocks!)
            add_box(f"{name}_ButBase_{side}_{i}", (0.86, 0.92, h * 0.24),
                    (px, py + side * 0.24, z_bot + h * 0.12 - 0.18), mat=mat_basalt, bevel_width=0.04)
            add_box(f"{name}_ButStep_{side}_{i}", (0.76, 0.66, h * 0.26),
                    (px, py + side * 0.14, z_bot + h * 0.33), mat=mat_basalt, bevel_width=0.03)
        # Dim recessed ember vent strip along wall face
        if h > 2.0:
            add_box(f"{name}_Vent_{side}", (width * 0.72, 0.14, 0.34), (center_x, center_y + side * (depth * 0.5 + 0.02), z_bot + h * 0.62), mat=mat_vent)


# ---------------------------------------------------------------------------
# Scene Assembly: Option C — Brutalist Volcanic Forge Stepped Fortress Bridge
# ---------------------------------------------------------------------------
def build_scene():
    mats = {
        "basalt": make_mat("Basalt_Monolith", (0.068, 0.068, 0.078), metallic=0.14, roughness=0.62, is_linear=True),
        "obsidian": make_mat("Obsidian_Ziggurat", (0.042, 0.044, 0.054), metallic=0.28, roughness=0.38, is_linear=True),
        "dark_bronze": make_mat("Dark_Bronze", (0.28, 0.22, 0.16), metallic=0.86, roughness=0.34),
        "rim_bronze": make_mat("Forged_Rim_Bronze", (0.48, 0.35, 0.22), metallic=0.82, roughness=0.32),
        "tread_bronze": make_mat("Tread_Bronze", (0.24, 0.20, 0.16), metallic=0.58, roughness=0.64),
        "copper": make_mat("Forged_Copper", (0.72, 0.38, 0.20), metallic=0.88, roughness=0.28),
        "paint_copper": make_mat("Deck_Copper_Matte", (0.78, 0.42, 0.20), metallic=0.14, roughness=0.72),
        "paint_amber": make_mat("Deck_Amber_Matte", T4_COLOR, metallic=0.06, roughness=0.74),
        "gold": make_mat("Gilded_Brass", (1.0, 0.81, 0.28), metallic=0.90, roughness=0.30),
        "gold_trim": make_mat("Gilded_Brass_Trim", (1.0, 0.79, 0.26), metallic=0.86, roughness=0.34),
        "gold_glow": make_mat("Solar_Gold_Glow", T5_COLOR, metallic=0.72, roughness=0.24, emission=(1.0, 0.72, 0.20), emission_strength=0.95),
        "ember_vent": make_mat("Recessed_Ember", (0.95, 0.24, 0.03), metallic=0.0, roughness=0.4, emission=(1.0, 0.24, 0.03), emission_strength=2.2),
        "lava": make_mat("Magma_River", (0.85, 0.10, 0.01), metallic=0.0, roughness=0.28, emission=(1.0, 0.18, 0.02), emission_strength=2.6),
        "ice_cyan": make_mat("Ice_Cyan_Ring", ICE_CYAN, metallic=0.08, roughness=0.12, emission=ICE_CYAN, emission_strength=5.4),
        "magenta_t5": make_mat("Magenta_T5_Ring", MAGENTA_T5, metallic=0.08, roughness=0.12, emission=MAGENTA_T5, emission_strength=5.4),
        "dummy_body": make_mat("Dummy_Body", (0.28, 0.34, 0.44), metallic=0.1, roughness=0.45),
        "dummy_accent": make_mat("Dummy_Accent", T4_COLOR, metallic=0.15, roughness=0.35),
    }

    # 1. Beveled Stepped Volcanic Rock Plinth + Dual Recessed Glowing Magma Channels (z = -3.4)
    add_box("Gorge_Plinth_Lower", (41.2, 28.4, 1.3), (0.0, 0.0, -4.65), mat=mats["basalt"], bevel_width=0.035, bevel_segments=1, smooth=False)
    # Crisp thin forged-bronze perimeter trim rails along upper outer edges of Gorge_Plinth_Lower
    for sy, slbl in [(-1.0, "S"), (1.0, "N")]:
        add_box(f"Gorge_Plinth_Rail_{slbl}", (41.48, 0.22, 0.18), (0.0, sy * 14.22, -4.02), mat=mats["rim_bronze"], bevel_width=0.02, bevel_segments=1, smooth=False)
    for sx, slbl in [(-1.0, "W"), (1.0, "E")]:
        add_box(f"Gorge_Plinth_Rail_{slbl}", (0.22, 28.66, 0.18), (sx * 20.62, 0.0, -4.02), mat=mats["rim_bronze"], bevel_width=0.02, bevel_segments=1, smooth=False)
    add_box("Gorge_Floor", (39.0, 26.4, 1.2), (0.0, 0.0, -4.0), mat=mats["obsidian"], bevel_width=0.025, bevel_segments=1, smooth=False)
    # Stepped corner buttresses & perimeter bumper piers articulating the outer rock plinth
    for ci, (sx, sy) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
        add_box(f"Gorge_CornerBut_Base_{ci}", (3.2, 3.2, 1.55), (sx * 19.6, sy * 13.2, -4.52), mat=mats["basalt"], bevel_width=0.04, bevel_segments=1, smooth=False)
        add_box(f"Gorge_CornerBut_Top_{ci}", (2.4, 2.4, 0.95), (sx * 19.3, sy * 12.9, -3.55), mat=mats["obsidian"], bevel_width=0.03, bevel_segments=1, smooth=False)
    for pi, px in enumerate([-13.0, -6.5, 0.0, 6.5, 13.0]):
        for sy, slbl in [(-1.0, "S"), (1.0, "N")]:
            add_box(f"Gorge_RimPier_{slbl}_{pi}", (1.6, 0.9, 1.38), (px, sy * 13.85, -4.45), mat=mats["basalt"], bevel_width=0.03, bevel_segments=1, smooth=False)
            add_box(f"Gorge_RimCap_{slbl}_{pi}", (1.35, 0.72, 0.24), (px, sy * 13.65, -3.68), mat=mats["dark_bronze"], bevel_width=0.02, bevel_segments=1, smooth=False)

    # Recessed lava channels sitting BELOW surrounding dark volcanic stone curbs & embankment walls
    add_box("Lava_River_North", (33.4, 3.6, 0.32), (0.0, 6.2, -3.42), mat=mats["lava"])
    add_box("Lava_River_South", (33.4, 3.6, 0.32), (0.0, -6.2, -3.42), mat=mats["lava"])

    # Stepped outer volcanic embankment walls + inner curb ledges framing both recessed rivers (crisp chiseled chamfers)
    for sy, lbl in [(1.0, "N"), (-1.0, "S")]:
        add_box(f"Gorge_Embank_{lbl}", (38.8, 4.1, 1.65), (0.0, sy * 10.75, -2.92), mat=mats["basalt"], bevel_width=0.025, bevel_segments=1, smooth=False)
        add_box(f"Gorge_OuterCurb_{lbl}", (36.8, 0.95, 1.05), (0.0, sy * 8.38, -3.05), mat=mats["obsidian"], bevel_width=0.02, bevel_segments=1, smooth=False)
        add_box(f"Gorge_InnerCurb_{lbl}", (34.4, 0.85, 0.95), (0.0, sy * 4.02, -3.10), mat=mats["obsidian"], bevel_width=0.02, bevel_segments=1, smooth=False)
        # Subtle glowing molten crevice ledge recessed along the inner embankment base
        add_box(f"Gorge_LavaGlowLip_{lbl}", (33.0, 0.24, 0.16), (0.0, sy * 7.88, -3.26), mat=mats["ember_vent"])

    # Stepped end-cap rock dams closing both ends of the lava channels
    for sx, lbl in [(-1.0, "W"), (1.0, "E")]:
        add_box(f"Gorge_EndDam_{lbl}", (2.4, 25.8, 1.55), (sx * 17.9, 0.0, -2.98), mat=mats["basalt"], bevel_width=0.025, bevel_segments=1, smooth=False)

    # Central basalt gorge spine island dividing the dual magma rivers
    add_box("Gorge_Spine_Island", (32.8, 7.2, 1.5), (0.0, 0.0, -2.95), mat=mats["basalt"], bevel_width=0.025, bevel_segments=1, smooth=False)

    # 2. T4 Bastion Fortress Deck (z = 0.0, x = -11.5)
    add_box("T4_Bastion_Base", (9.6, 11.4, 3.6), (-11.5, 0.0, -1.8), mat=mats["basalt"], bevel_width=0.06)
    add_box("T4_Bastion_Belt", (9.9, 11.7, 0.42), (-11.5, 0.0, -0.35), mat=mats["copper"], bevel_width=0.025)
    # Recessed seam strips & matte forged-copper/amber launch chevrons on T4 bastion deck (z = 0.0)
    for sx in [-14.2, -11.5, -8.8]:
        add_box(f"T4_DeckSeam_X_{sx:.1f}", (0.10, 10.6, 0.03), (sx, 0.0, 0.005), mat=mats["obsidian"])
    for sy in [-3.15, 3.15]:
        add_box(f"T4_DeckSeam_Y_{sy:.1f}", (9.0, 0.10, 0.03), (-11.5, sy, 0.005), mat=mats["obsidian"])
        add_box(f"T4_LaunchEdge_{sy:.1f}", (7.6, 0.24, 0.034), (-11.0, sy * 0.88, 0.007), mat=mats["paint_copper"])
    for ci, cx in enumerate([-13.0, -11.0, -9.0]):
        mat_chev = mats["paint_amber"] if ci % 2 == 0 else mats["paint_copper"]
        for sgn, s_lbl in [(-1.0, "R"), (1.0, "L")]:
            add_box(
                f"T4_Chevron_{ci}_{s_lbl}", (1.55, 0.26, 0.036),
                (cx, sgn * 0.72, 0.009),
                rot=(0, 0, sgn * math.radians(-32)), mat=mat_chev
            )
    add_monolith_pilasters("T4_Wall", -11.5, 0.0, -3.4, 0.0, 9.2, 11.4, 4, mats["basalt"], mats["ember_vent"])
    # Corner forge braziers
    for sy in [-4.8, 4.8]:
        add_brazier(f"T4_Brazier_{sy}", (-15.2, sy, 0.0), mats["dark_bronze"], mats["ember_vent"])
    # ScaleDummy_T4 on open south-east T4 bastion corner, unobstructed away from front brazier
    add_scale_dummy("ScaleDummy_T4", (-10.2, -4.1, 0.0), mats["dummy_body"], mats["dummy_accent"])

    # 3. Crane Chasm Bridge Span (z = 0.0 -> 4.2, x = -6.7 -> -2.2) with stepped structural treads
    add_box("Chasm_Ramp", (7.8, 6.4, 1.4), (-4.2, 0.0, 1.8), rot=(0, math.radians(-30), 0), mat=mats["basalt"], bevel_width=0.04)
    add_ramp_treads("Chasm_Ramp", (-4.2, 0.0, 1.8), 7.8, 6.4, 1.4, -30.0, 8, mats["tread_bronze"])
    add_box("Chasm_Ramp_RailN", (7.6, 0.48, 0.8), (-4.2, 3.1, 2.55), rot=(0, math.radians(-30), 0), mat=mats["dark_bronze"])
    add_box("Chasm_Ramp_RailS", (7.6, 0.48, 0.8), (-4.2, -3.1, 2.55), rot=(0, math.radians(-30), 0), mat=mats["dark_bronze"])
    # Monumental forged-copper twin crane arms straddling the chasm
    for sy, label in [(-4.4, "S"), (4.4, "N")]:
        add_box(f"Crane_Pier_{label}", (2.4, 2.4, 11.8), (-3.8, sy, 2.4), mat=mats["basalt"], bevel_width=0.05)
        add_box(f"Crane_Belt_{label}", (2.7, 2.7, 0.45), (-3.8, sy, 6.8), mat=mats["copper"], bevel_width=0.02)
        if sy < 0:
            # Offset south (mid-right in hero view) boom outward so cyan shackle hangs clear of Crane_Pier_S
            add_beam(f"Crane_Boom_{label}", (-3.8, sy, 8.2), (-0.4, -5.6, 10.1), 0.34, segs=8, mat=mats["copper"])
            add_beam(f"Crane_Strut_{label}", (-3.8, sy, 5.2), (-1.2, -5.2, 9.6), 0.18, segs=8, mat=mats["dark_bronze"])
        else:
            add_beam(f"Crane_Boom_{label}", (-3.8, sy, 8.2), (-0.8, sy * 0.62, 9.6), 0.34, segs=8, mat=mats["copper"])
            add_beam(f"Crane_Strut_{label}", (-3.8, sy, 5.2), (-1.4, sy * 0.72, 9.3), 0.18, segs=8, mat=mats["dark_bronze"])

    # 4. Mid Anvil Terrace (z = 7.0, x = 2.0)
    add_box("Mid_Anvil_Base", (7.4, 9.2, 9.9), (2.2, 0.0, 1.45), mat=mats["basalt"], bevel_width=0.06)
    add_box("Mid_Anvil_Belt", (7.8, 9.6, 0.46), (2.2, 0.0, 6.55), mat=mats["copper"], bevel_width=0.025)
    add_box("Mid_Anvil_Top", (8.4, 10.0, 0.55), (2.2, 0.0, 6.725), mat=mats["obsidian"], bevel_width=0.03)
    add_monolith_pilasters("Mid_Wall", 2.2, 0.0, -3.2, 6.6, 7.0, 9.2, 3, mats["basalt"], mats["ember_vent"])
    add_box("Ramp_Mid_T5", (7.2, 5.6, 1.3), (5.8, 0.0, 9.0), rot=(0, math.radians(-32), 0), mat=mats["basalt"], bevel_width=0.04)
    add_ramp_treads("Ramp_Mid_T5", (5.8, 0.0, 9.0), 7.2, 5.6, 1.3, -32.0, 7, mats["tread_bronze"])
    for sy in [-3.2, 3.2]:
        add_brazier(f"Mid_Brazier_{sy}", (5.6, sy, 7.0), mats["dark_bronze"], mats["ember_vent"])

    # 5. T5 Stepped Obsidian & Gilded-Brass Ziggurat (z = 11.5, x = 11.6) + Armillary Orrery (~18.3)
    tx = 11.6
    add_box("T5_Zig_Step0", (10.2, 11.2, 10.5), (tx, 0.0, 1.75), mat=mats["basalt"], bevel_width=0.06)
    add_monolith_pilasters("T5_Wall", tx, 0.0, -3.2, 7.0, 9.8, 11.2, 4, mats["basalt"], mats["ember_vent"])
    add_box("T5_Zig_Step1", (8.6, 9.4, 2.2), (tx, 0.0, 8.1), mat=mats["obsidian"], bevel_width=0.05)
    add_box("T5_Zig_Trim1", (8.9, 9.7, 0.34), (tx, 0.0, 9.15), mat=mats["gold_trim"], bevel_width=0.02)
    add_box("T5_Zig_Step2", (6.8, 7.4, 2.2), (tx, 0.0, 10.3), mat=mats["obsidian"], bevel_width=0.04)
    add_box("T5_Zig_Trim2", (7.1, 7.7, 0.36), (tx, 0.0, 11.42), mat=mats["gold_trim"], bevel_width=0.02)
    for sy in [-3.1, 3.1]:
        add_brazier(f"T5_Brazier_{sy}", (tx - 3.0, sy, 11.45), mats["dark_bronze"], mats["ember_vent"])

    # Concentric Armillary Orrery crowning T5 (center z = 15.2, top ~18.3) — molten solar gold only, NO cyan!
    oc = (tx, 0.0, 15.1)
    add_cylinder("T5_Orrery_Pedestal", 2.0, 1.3, 1.8, (tx, 0.0, 12.35), segs=8, mat=mats["dark_bronze"], smooth=False)
    add_torus("T5_Orrery_Outer", 3.05, 0.22, oc, rot=(math.pi / 2, 0, 0), major_segs=48, minor_segs=12, mat=mats["gold"])
    add_torus("T5_Orrery_Mid", 2.40, 0.16, oc, rot=(math.radians(52), math.radians(38), 0), major_segs=40, minor_segs=10, mat=mats["copper"])
    add_torus("T5_Orrery_Inner", 1.72, 0.12, oc, rot=(math.radians(-42), math.radians(24), 0), major_segs=36, minor_segs=10, mat=mats["gold"])
    add_torus("T5_Orrery_GoldRing", 2.80, 0.10, oc, rot=(0, 0, 0), major_segs=44, minor_segs=10, mat=mats["gold_glow"])
    add_beam("T5_Orrery_Spindle", (tx, 0.0, 12.4), (tx, 0.0, 18.25), 0.14, mat=mats["gold"])

    # 6. Heavy Mechanical Grapple Rings / Forged Shackle Target Hoops spanning T4 -> Mid -> T5
    # Dual-coded: T4-side shackles = #38F2FF ice-cyan; T5-side apex shackles = #FF24DB electric magenta
    add_mechanical_shackle_ring("Shackle_T4_Bastion", (-11.5, -5.6, -0.35), (-11.5, -7.8, 1.45), 14.0, mats, cross_hoop=True, ring_mat_key="ice_cyan")
    add_mechanical_shackle_ring("Shackle_Crane_S", (-3.8, -4.4, 8.2), (-0.4, -5.6, 10.1), 12.0, mats, cross_hoop=True, ring_mat_key="ice_cyan")
    add_mechanical_shackle_ring("Shackle_Crane_N", (-3.8, 4.4, 8.2), (-0.8, 2.7, 9.6), -12.0, mats, cross_hoop=True, ring_mat_key="ice_cyan")
    add_mechanical_shackle_ring("Shackle_Mid_Approach", (2.2, -4.5, 7.0), (2.2, -7.2, 9.2), 18.0, mats, cross_hoop=True, ring_mat_key="magenta_t5")
    add_mechanical_shackle_ring("Shackle_T5_Approach", (7.6, 3.8, 10.6), (4.8, 6.2, 12.6), -24.0, mats, cross_hoop=True, ring_mat_key="magenta_t5", boom_radius=0.26)


# ---------------------------------------------------------------------------
# Lighting, World, Camera & Render
# ---------------------------------------------------------------------------
def setup_world_and_lights():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Volcanic_Forge_Sky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = -0.22
    map_r.inputs["From Max"].default_value = 0.36
    map_r.clamp = True

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.13, 0.09, 0.10, 1.0)  # lifted volcanic ash nadir for crisp dark-plinth silhouette
    e_h0 = ramp.color_ramp.elements.new(0.36)
    e_h0.color = (0.64, 0.22, 0.06, 1.0)  # fiery ember-amber/crimson horizon band
    e1 = ramp.color_ramp.elements.new(0.58)
    e1.color = (0.34, 0.11, 0.08, 1.0)
    ramp.color_ramp.elements[-1].position = 1.0
    ramp.color_ramp.elements[-1].color = (0.08, 0.07, 0.11, 1.0)  # volcanic ash dusk zenith

    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.85
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm crisp forge key sun (dialed down so volcanic basalt stays rich charcoal)
    sun_data = bpy.data.lights.new("Key_Sun", type='SUN')
    sun_data.energy = 2.6
    sun_data.color = (1.0, 0.84, 0.64)
    sun_data.angle = math.radians(1.8)
    sun = bpy.data.objects.new("Key_Sun", sun_data)
    bpy.context.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(58), math.radians(14), math.radians(-32))

    # Restrained cool steel-blue fill from front so basalt stays dark obsidian/charcoal (zero gray washout)
    fill_data = bpy.data.lights.new("Cool_Fill", type='AREA')
    fill_data.energy = 650.0
    fill_data.size = 24.0
    fill_data.color = (0.58, 0.74, 0.96)
    fill = bpy.data.objects.new("Cool_Fill", fill_data)
    bpy.context.collection.objects.link(fill)
    fill.location = (-12.0, -26.0, 14.0)
    direction = Vector((0.0, 0.0, 6.0)) - fill.location
    fill.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

    # Balanced cool slate-blue rear rim fill so opposite-azimuth rear monoliths remain legible
    rear_data = bpy.data.lights.new("Rear_Slate_Fill", type='AREA')
    rear_data.energy = 3200.0
    rear_data.size = 28.0
    rear_data.color = (0.58, 0.76, 1.0)
    rear = bpy.data.objects.new("Rear_Slate_Fill", rear_data)
    bpy.context.collection.objects.link(rear)
    rear.location = (20.0, 24.0, 14.5)
    direction_r = Vector((2.0, 0.0, 4.2)) - rear.location
    rear.rotation_euler = direction_r.to_track_quat('-Z', 'Y').to_euler()

    # Secondary cool north-west rim fill for clean relief across ziggurat & buttresses
    nw_data = bpy.data.lights.new("Rear_NW_Rim", type='AREA')
    nw_data.energy = 1600.0
    nw_data.size = 20.0
    nw_data.color = (0.56, 0.75, 1.0)
    nw = bpy.data.objects.new("Rear_NW_Rim", nw_data)
    bpy.context.collection.objects.link(nw)
    nw.location = (-14.0, 24.0, 13.0)
    direction_nw = Vector((-1.0, 0.0, 4.2)) - nw.location
    nw.rotation_euler = direction_nw.to_track_quat('-Z', 'Y').to_euler()

    # Subtle low slate-blue bay bounce light revealing chamfered depth between rear pilasters
    bay_data = bpy.data.lights.new("Rear_Bay_Bounce", type='AREA')
    bay_data.energy = 750.0
    bay_data.size = 20.0
    bay_data.color = (0.48, 0.66, 0.92)
    bay = bpy.data.objects.new("Rear_Bay_Bounce", bay_data)
    bpy.context.collection.objects.link(bay)
    bay.location = (4.0, 20.0, 2.0)
    direction_b = Vector((4.0, 0.0, 4.0)) - bay.location
    bay.rotation_euler = direction_b.to_track_quat('-Z', 'Y').to_euler()

    # Warm underglow bounced from magma rivers
    lava_fill = bpy.data.lights.new("Magma_Bounce", type='AREA')
    lava_fill.energy = 950.0
    lava_fill.size = 18.0
    lava_fill.color = (1.0, 0.36, 0.08)
    lf = bpy.data.objects.new("Magma_Bounce", lava_fill)
    bpy.context.collection.objects.link(lf)
    lf.location = (0.0, 0.0, -2.5)
    lf.rotation_euler = (math.pi, 0.0, 0.0)


def point_camera(cam, loc, target, lens=26.0):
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
    scene.view_settings.exposure = 0.0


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
        "option": "option_c",
        "title": "Brutalist Volcanic Forge Stepped Fortress Bridge",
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

    # Hero shot: low-to-mid 3/4 view showcasing ENTIRE basalt plinth with comfortable margins, stepped bridge, magma rivers, twin crane arms, shackle rings
    point_camera(cam, (-30.5, -45.5, 16.0), (0.0, 0.0, 2.2), lens=21.5)
    hero_png = os.path.join(args.out_dir, "option_c_hero.png")
    bpy.context.scene.render.filepath = hero_png
    bpy.ops.render.render(write_still=True)
    denoise_png(hero_png)
    save_compressed_jpg(hero_png, os.path.join(args.out_dir, "option_c_hero.jpg"))

    # Opposite-azimuth elevated overview shot keeping ENTIRE basalt plinth inside frame with dual magma rivers, pilasters, ziggurat & armillary
    point_camera(cam, (33.0, 42.5, 31.5), (0.0, 0.0, 1.5), lens=21.5)
    over_png = os.path.join(args.out_dir, "option_c_overview.png")
    bpy.context.scene.render.filepath = over_png
    bpy.ops.render.render(write_still=True)
    denoise_png(over_png)
    save_compressed_jpg(over_png, os.path.join(args.out_dir, "option_c_overview.jpg"))


if __name__ == "__main__":
    main()
