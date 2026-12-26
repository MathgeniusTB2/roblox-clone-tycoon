"""Option B: Arcane Slate & Bioluminescent Sanctuary — Carved Floating Spiral Mountain Hub.

Round 2 Blender 3.4.1 Cycles CPU + Freestyle cel-shaded concept massing render.
Macro Silhouette: Tall asymmetric split-spire jagged crystalline crag rising diagonally
with a deep bioluminescent central cleft, dark indigo-slate shard cliffs, cyan rune
conduit strips tracing the rising spiral causeway, richly shaded indigo-violet amethyst
crystal spires (zero white clipping), teal-domed BioFoundry, curved glowing waterfalls
with layered mist clouds, continuous trussed obsidian-and-cyan bridge connecting
sky_portal -> sky_maze_tower, and cantilevered slate artillery shelf for lower cannons.

Spatial Contract: locked coordinates from tools/mountain_swarm_r6/layout_spec.py
(embedded from specification; Z-up: -X Left, +X Right, -Y Front, +Y Rear).

CLI:
  /usr/bin/blender --background --python option_b.py -- [--stage {early,mid,late,ascended,all}]

Outputs (in assets/concept_art/spiral_mountain_hub/):
  - option_b_hero.jpg (640x360 progressive JPEG, <= 35,000 B, with 152x86 TOP VIEW inset)
  - option_b_evolution.jpg (640x360 progressive JPEG, <= 35,000 B, 2x2 EARLY/MID/LATE/ASCENDED grid)
"""

import argparse
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Vector
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/working_dir/c_1db8d120e5f93922/assets/concept_art/spiral_mountain_hub"
TMP_DIR = "/tmp/qa_probes/spiral_b"
MAX_JPEG_BYTES = 33800
FINAL_W, FINAL_H = 640, 360
HERO_RENDER_W, HERO_RENDER_H = 1280, 720
TOP_RENDER_W, TOP_RENDER_H = 440, 248
EVO_RENDER_W, EVO_RENDER_H = 640, 360
STAGES = ["early", "mid", "late", "ascended"]

# ---------------------------------------------------------------------------
# Locked Spatial Contract (layout_spec.py, Z-up)
# ---------------------------------------------------------------------------
CLONING_BAY = (0.0, -14.2, 0.0)
AMETHYST_VAULT = (-20.0, -8.0, 2.0)
BIO_FOUNDRY = (19.0, -8.0, 1.6)
RIGHT_LANDING_PAD = (25.5, -16.2, 1.6)
WIND_ARMORY = (-19.2, 3.8, 13.8)
CENTRAL_CRATER = (0.0, 3.5, 11.5)
CRATER_R = 8.2
CRATER_RING_ZS = [12.5, 15.2, 17.9]
CRATER_PYLONS = [(-7.8, 1.8, 14.8), (7.8, 1.8, 14.8), (-7.8, 5.4, 14.8), (7.8, 5.4, 14.8)]
OBSIDIAN_FORTRESS = (13.2, 8.2, 15.8)
VOLCANIC_SPIRE = (18.8, 0.5, 10.6)
SUMMIT_ASTROLABE = (0.0, 11.5, 21.8)
SKY_PORTAL = (29.8, 12.2, 24.5)
SKY_MAZE_TOWER = (36.5, 17.5, 20.5)

CANNON_POSITIONS = [
    (10.6, 8.2, 20.2),
    (15.8, 8.2, 20.2),
    (22.6, -1.2, 11.2),
    (26.2, -4.8, 10.6),
]

TIER_GATES = [
    ("T1_Green", (-11.8, -14.2, 1.8), (42, 218, 116), 0.35),
    ("T2_Cyan", (-10.2, -10.8, 5.6), (34, 224, 232), 0.85),
    ("T3_Blue", (9.2, -10.8, 9.0), (52, 124, 250), -0.35),
    ("T4_Orange", (-10.8, 1.8, 13.4), (248, 128, 30), 0.72),
    ("T5_Gold", (-7.8, 9.2, 18.8), (242, 210, 56), 0.42),
]

SPIRAL_PATH = [
    (-4.4, -14.8, 0.15),
    (-8.2, -15.0, 0.85),
    (-11.8, -14.2, 1.8),   # T1 Green
    (-13.8, -12.6, 3.6),
    (-10.2, -10.8, 5.6),   # T2 Cyan
    (-3.2, -11.4, 6.8),
    (3.8, -11.4, 7.8),
    (9.2, -10.8, 9.0),     # T3 Blue
    (10.8, -3.2, 10.6),
    (5.2, 2.2, 11.8),
    (-4.5, 2.2, 12.6),
    (-10.8, 1.8, 13.4),    # T4 Orange
    (-13.2, 5.5, 15.8),
    (-11.2, 8.8, 17.5),
    (-7.8, 9.2, 18.8),     # T5 Gold
    (-4.5, 10.8, 20.6),
    (-1.6, 11.5, 21.8),
]

SATELLITE_ISLETS = [
    (-31.0, -5.0, 5.5, 4.2),
    (-28.5, 8.0, 11.5, 3.8),
    (35.8, -11.6, 0.8, 3.7),
    (36.0, 1.5, 8.5, 3.6),
]

STAGE_ORDER = {"early": 0, "mid": 1, "late": 2, "ascended": 3}


# ---------------------------------------------------------------------------
# Helpers: Noise-Free Flat Cel Shaders & Crystalline Geometry
# ---------------------------------------------------------------------------

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def srgb_to_linear(c):
    def ch(x):
        x = max(0.0, min(1.0, x))
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (ch(c[0]), ch(c[1]), ch(c[2]), 1.0)


def make_cel_mat(name, rgb255, emit_fill=0.46, shadow_tint=(0.70, 0.76, 0.96)):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    base = tuple(v / 255.0 for v in rgb255)
    fill = (base[0] * shadow_tint[0], base[1] * shadow_tint[1], base[2] * shadow_tint[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    emit = nt.nodes.new("ShaderNodeEmission")
    diff.inputs["Color"].default_value = srgb_to_linear(base)
    diff.inputs["Roughness"].default_value = 1.0
    emit.inputs["Color"].default_value = srgb_to_linear(fill)
    emit.inputs["Strength"].default_value = 1.0
    mix.inputs["Fac"].default_value = emit_fill
    nt.links.new(diff.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_emit_mat(name, rgb255, strength=1.08):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = srgb_to_linear(tuple(v / 255.0 for v in rgb255))
    emit.inputs["Strength"].default_value = strength
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_fade_beam_mat(name, rgb255, strength=1.18):
    """Vertical emission beam that softly fades to transparent toward its top (Generated Z)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    el_mid = cr.elements.new(0.42)
    el_mid.color = (0.72, 0.72, 0.72, 1.0)
    cr.elements[1].position = 0.94
    cr.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = srgb_to_linear(tuple(v / 255.0 for v in rgb255))
    emit.inputs["Strength"].default_value = strength
    mix = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def get_or_make_col(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def make_mesh_obj(name, bm, mat, col):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.data.materials.append(mat)
    link_obj(obj, col)
    return obj


def add_box(name, center, size, mat, col, rot=(0.0, 0.0, 0.0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.rotate(bm, matrix=Euler(rot, "XYZ").to_matrix(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=center, verts=bm.verts)
    return make_mesh_obj(name, bm, mat, col)


def add_prism(name, center_z0, rx, ry, height, segs, mat, col, top_scale=1.0, rot_z=0.0):
    bm = bmesh.new()
    bot, top = [], []
    for i in range(segs):
        a = rot_z + 2.0 * math.pi * i / segs
        bot.append(bm.verts.new((center_z0[0] + rx * math.cos(a), center_z0[1] + ry * math.sin(a), center_z0[2])))
        top.append(bm.verts.new((center_z0[0] + rx * top_scale * math.cos(a),
                                 center_z0[1] + ry * top_scale * math.sin(a),
                                 center_z0[2] + height)))
    bm.faces.new(bot[::-1])
    bm.faces.new(top)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    return make_mesh_obj(name, bm, mat, col)


def add_prism_oriented(name, center, rx, ry, height, segs, rot, mat, col, top_scale=1.0):
    """Create a prism centered at (0,0,0), rotate in bmesh, then translate to center."""
    bm = bmesh.new()
    bot, top = [], []
    hz = height * 0.5
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        bot.append(bm.verts.new((rx * math.cos(a), ry * math.sin(a), -hz)))
        top.append(bm.verts.new((rx * top_scale * math.cos(a), ry * top_scale * math.sin(a), hz)))
    bm.faces.new(bot[::-1])
    bm.faces.new(top)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    bmesh.ops.rotate(bm, matrix=Euler(rot, "XYZ").to_matrix(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=center, verts=bm.verts)
    return make_mesh_obj(name, bm, mat, col)


def add_crystal_shard(name, base_pos, radius, height, rot, mat, col, segs=6):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=radius, radius2=radius * 0.14, depth=height)
    bmesh.ops.rotate(bm, matrix=Euler(rot, "XYZ").to_matrix(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(base_pos[0], base_pos[1], base_pos[2] + height * 0.45), verts=bm.verts)
    return make_mesh_obj(name, bm, mat, col)


def add_sphere(name, center, scale, mat, col, segs=10, rings=6):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    bmesh.ops.translate(bm, vec=center, verts=bm.verts)
    return make_mesh_obj(name, bm, mat, col)


def add_torus(name, center, major_r, minor_r, mat, col, rot=(0.0, 0.0, 0.0), major_seg=24, minor_seg=6):
    bm = bmesh.new()
    rings = []
    rmat = Euler(rot, "XYZ").to_matrix()
    ctr = Vector(center)
    for i in range(major_seg):
        theta = 2.0 * math.pi * i / major_seg
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(minor_seg):
            phi = 2.0 * math.pi * j / minor_seg
            cp, sp = math.cos(phi), math.sin(phi)
            p = Vector(((major_r + minor_r * cp) * ct, (major_r + minor_r * cp) * st, minor_r * sp))
            ring.append(bm.verts.new(ctr + rmat @ p))
        rings.append(ring)
    for i in range(major_seg):
        ni = (i + 1) % major_seg
        for j in range(minor_seg):
            nj = (j + 1) % minor_seg
            bm.faces.new([rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]])
    return make_mesh_obj(name, bm, mat, col)


def add_beam_between(name, p0, p1, width, thickness, mat, col):
    v0, v1 = Vector(p0), Vector(p1)
    diff = v1 - v0
    length = diff.length
    if length < 1e-4:
        return None
    mid = (v0 + v1) * 0.5
    quat = Vector((0, 0, 1)).rotation_difference(diff.normalized())
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(width, thickness, length), verts=bm.verts)
    bmesh.ops.rotate(bm, matrix=quat.to_matrix(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=mid, verts=bm.verts)
    return make_mesh_obj(name, bm, mat, col)


def add_dome(name, center, rx, ry, rz, mat, col, segs=16, rings=8):
    bm = bmesh.new()
    grid = []
    for r in range(rings + 1):
        phi = (math.pi * 0.5) * r / rings
        cp, sp = math.cos(phi), math.sin(phi)
        row = []
        for s in range(segs):
            th = 2.0 * math.pi * s / segs
            row.append(bm.verts.new((center[0] + rx * cp * math.cos(th),
                                     center[1] + ry * cp * math.sin(th),
                                     center[2] + rz * sp)))
        grid.append(row)
    for r in range(rings):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new([grid[r][s], grid[r][ns], grid[r + 1][ns], grid[r + 1][s]])
    bm.faces.new(grid[0][::-1])
    return make_mesh_obj(name, bm, mat, col)


def add_rune_causeway_span(name, p0, p1, deck_w, mat_deck, mat_rune, mat_strut, col, truss_drop=2.8, thick_scale=1.0):
    """Elevated arcane slate causeway with glowing cyan rune edge conduits & diagonal shard trusses."""
    v0, v1 = Vector(p0), Vector(p1)
    span = v1 - v0
    horiz = Vector((span.x, span.y, 0.0))
    if horiz.length < 0.1:
        return
    fwd = horiz.normalized()
    right = Vector((-fwd.y, fwd.x, 0.0))
    yaw = math.atan2(fwd.y, fwd.x)
    pitch = -math.atan2(span.z, max(0.01, horiz.length))
    mid = (v0 + v1) * 0.5
    seg_len = span.length + 0.25

    deck_h = 0.62 * thick_scale
    add_box(f"{name}_Deck", mid, (seg_len, deck_w, deck_h), mat_deck, col, rot=(0.0, pitch, yaw))
    # Crisp luminous cyan rune edge strips on BOTH sides so full T1 -> T5 climb reads at a glance
    for side in (-1.0, 1.0):
        off = right * (side * (deck_w * 0.45))
        add_box(f"{name}_Rune_{int(side+2)}", mid + off + Vector((0, 0, deck_h * 0.50)),
                (seg_len, 0.26 * thick_scale, 0.20 * thick_scale), mat_rune, col, rot=(0.0, pitch, yaw))
        if truss_drop > 0.0:
            # Diagonal shard bracket truss underneath
            p_top = mid + off + Vector((0, 0, -0.22 * thick_scale))
            p_bot = v0 + off * 0.55 + Vector((0, 0, -truss_drop))
            add_beam_between(f"{name}_Truss_{int(side+2)}", p_bot, p_top,
                             0.40 * thick_scale, 0.40 * thick_scale, mat_strut, col)
    if thick_scale > 1.2:
        # Heavy structural lower spine chord + counter-diagonal truss stringers + thick side rails
        off_l = right * (-deck_w * 0.44)
        off_r = right * (deck_w * 0.44)
        c0 = v0 + Vector((0, 0, -truss_drop * 0.65))
        c1 = v1 + Vector((0, 0, -truss_drop * 0.55))
        add_beam_between(f"{name}_ChordL", c0 + off_l, c1 + off_l, 0.78, 0.78, mat_strut, col)
        add_beam_between(f"{name}_ChordR", c0 + off_r, c1 + off_r, 0.78, 0.78, mat_strut, col)
        add_beam_between(f"{name}_CrossL", v1 + off_l + Vector((0, 0, -0.35)), c0 + off_l, 0.62, 0.62, mat_strut, col)
        add_beam_between(f"{name}_CrossR", v1 + off_r + Vector((0, 0, -0.35)), c0 + off_r, 0.62, 0.62, mat_strut, col)
        add_beam_between(f"{name}_CrossBL", v0 + off_l + Vector((0, 0, -0.35)), c1 + off_l, 0.58, 0.58, mat_strut, col)
        add_beam_between(f"{name}_CrossBR", v0 + off_r + Vector((0, 0, -0.35)), c1 + off_r, 0.58, 0.58, mat_strut, col)
        # Side deck box-girder fascia for solid structural silhouette
        for side_lbl, off_s in (("L", off_l), ("R", off_r)):
            add_beam_between(f"{name}_Girder{side_lbl}", v0 + off_s + Vector((0, 0, -0.25)),
                             v1 + off_s + Vector((0, 0, -0.25)), 0.58, 0.92, mat_strut, col)
        # Raised reinforced slate side rails with thin subtle cyan accent strip
        rail_h = Vector((0, 0, 1.52))
        add_beam_between(f"{name}_RailL", v0 + off_l + rail_h, v1 + off_l + rail_h, 0.44, 0.44, mat_strut, col)
        add_beam_between(f"{name}_RailR", v0 + off_r + rail_h, v1 + off_r + rail_h, 0.44, 0.44, mat_strut, col)
        add_beam_between(f"{name}_RailStripL", v0 + off_l + rail_h + Vector((0, 0, 0.24)), v1 + off_l + rail_h + Vector((0, 0, 0.24)), 0.16, 0.16, mat_rune, col)
        add_beam_between(f"{name}_RailStripR", v0 + off_r + rail_h + Vector((0, 0, 0.24)), v1 + off_r + rail_h + Vector((0, 0, 0.24)), 0.16, 0.16, mat_rune, col)
        for s_idx, t_post in enumerate((0.12, 0.37, 0.63, 0.88)):
            bp = v0.lerp(v1, t_post)
            add_beam_between(f"{name}_PostL_{s_idx}", bp + off_l + Vector((0, 0, -0.65)), bp + off_l + rail_h + Vector((0, 0, 0.24)), 0.48, 0.48, mat_strut, col)
            add_beam_between(f"{name}_PostR_{s_idx}", bp + off_r + Vector((0, 0, -0.65)), bp + off_r + rail_h + Vector((0, 0, 0.24)), 0.48, 0.48, mat_strut, col)
            if s_idx == 1:
                arch_top = bp + Vector((0, 0, 2.75))
                add_beam_between(f"{name}_ArchL", bp + off_l + rail_h, arch_top, 0.42, 0.42, mat_strut, col)
                add_beam_between(f"{name}_ArchR", bp + off_r + rail_h, arch_top, 0.42, 0.42, mat_strut, col)


def add_jagged_crag_block(name, cx, cy, z_bot, z_top, rx, ry, mat_slate, mat_moss, col,
                          segs=9, tilt_x=0.0, top_taper=1.0, seed=1):
    """Angular faceted crystalline crag mass (asymmetric shard-tower silhouette, NOT a round disc)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bot_v, top_v = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs + rng.uniform(-0.14, 0.14)
        jag = rng.uniform(0.76, 1.24)
        bot_v.append(bm.verts.new((cx + rx * 0.88 * jag * math.cos(a),
                                   cy + ry * 0.88 * jag * math.sin(a), z_bot)))
        top_v.append(bm.verts.new((cx + tilt_x + rx * top_taper * jag * math.cos(a),
                                   cy + ry * top_taper * jag * math.sin(a), z_top)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new([bot_v[i], bot_v[j], top_v[j], top_v[i]])
    bm.faces.new(bot_v[::-1])
    bm.faces.new(top_v)
    top_pts = [(v.co.x, v.co.y, v.co.z) for v in top_v]
    make_mesh_obj(f"{name}_Slate", bm, mat_slate, col)

    # Bioluminescent teal-moss faceted top cap
    bm_m = bmesh.new()
    mb, mt = [], []
    for vx, vy, vz in top_pts:
        mb.append(bm_m.verts.new((vx, vy, vz - 0.1)))
        mt.append(bm_m.verts.new((cx + tilt_x + (vx - cx - tilt_x) * 1.03,
                                  cy + (vy - cy) * 1.03, vz + 0.58)))
    for i in range(segs):
        j = (i + 1) % segs
        bm_m.faces.new([mb[i], mb[j], mt[j], mt[i]])
    bm_m.faces.new(mb[::-1])
    bm_m.faces.new(mt)
    make_mesh_obj(f"{name}_Moss", bm_m, mat_moss, col)


def add_curved_waterfall(name, start, drop_h, out_dir, width, mat_water, mat_foam, mat_mist, col):
    sx, sy, sz = start
    dx, dy = out_dir
    dlen = max(0.01, math.hypot(dx, dy))
    dx, dy = dx / dlen, dy / dlen
    rx, ry = -dy, dx

    segs = 11
    bm = bmesh.new()
    prev_l = prev_r = None
    for i in range(segs + 1):
        t = i / segs
        reach = 3.6 * (t ** 0.80)
        z = sz - drop_h * (t ** 1.48)
        w = width * (0.82 + 0.55 * t)
        cx, cy = sx + dx * reach, sy + dy * reach
        vl = bm.verts.new((cx - rx * w * 0.5, cy - ry * w * 0.5, z))
        vr = bm.verts.new((cx + rx * w * 0.5, cy + ry * w * 0.5, z))
        if prev_l is not None:
            bm.faces.new([prev_l, prev_r, vr, vl])
        prev_l, prev_r = vl, vr
    make_mesh_obj(f"{name}_Ribbon", bm, mat_water, col)
    add_sphere(f"{name}_Crest", (sx + dx * 0.25, sy + dy * 0.25, sz + 0.12),
               (width * 0.72, 0.70, 0.50), mat_foam, col, 10, 6)

    bx, by, bz = sx + dx * 3.6, sy + dy * 3.6, sz - drop_h
    for idx, (ox, oy, oz, px, py, pz, rz) in enumerate([
        (0.0, 0.0, 0.0, 2.15, 1.75, 1.18, 0.22),
        (-1.42, -0.42, -0.20, 1.62, 1.38, 0.94, 0.88),
        (1.45, -0.22, -0.18, 1.68, 1.42, 0.96, 1.44),
        (-0.45, 0.80, 0.36, 1.40, 1.22, 0.88, 2.12),
        (0.82, 0.56, 0.40, 1.34, 1.16, 0.84, 2.75),
        (-0.78, -0.18, 0.48, 1.02, 0.92, 0.76, 1.92),
        (0.88, -0.10, 0.50, 0.96, 0.88, 0.72, 3.05),
    ]):
        bm_p = bmesh.new()
        bmesh.ops.create_icosphere(bm_p, subdivisions=1, radius=1.0)
        rng_p = random.Random(400 + idx * 19)
        for v in bm_p.verts:
            jit = rng_p.uniform(0.84, 1.16)
            v.co.x *= px * jit
            v.co.y *= py * jit
            v.co.z *= pz * (jit * 0.94 if v.co.z < 0 else jit * 1.06)
        bmesh.ops.rotate(bm_p, matrix=Euler((0.18 * (idx % 3 - 1), 0.14 * ((idx + 1) % 3 - 1), rz), "XYZ").to_matrix(), verts=bm_p.verts)
        bmesh.ops.translate(bm_p, vec=(bx + ox, by + oy, bz + oz), verts=bm_p.verts)
        make_mesh_obj(f"{name}_Mist_{idx}", bm_p, mat_mist if idx % 2 == 0 else mat_foam, col)


def add_crystal_islet(name, pos, rad, mat_slate, mat_dark, mat_moss, mat_crys_a, mat_crys_b, col, seed=1):
    """Multi-cluster faceted jagged rock shards & crystal-ringed islet (NO inverted cones!)."""
    x, y, z = pos
    # Angular clustered slate boulders
    add_jagged_crag_block(f"{name}_Main", x, y, z - rad * 1.05, z + 0.1, rad * 0.92, rad * 0.80,
                          mat_slate, mat_moss, col, segs=7, tilt_x=0.35, seed=seed * 13)
    add_crystal_shard(f"{name}_UnderA", (x - rad * 0.45, y + 0.3, z - rad * 1.25),
                      rad * 0.42, rad * 1.15, (math.pi + 0.22, -0.25, 0.4), mat_dark, col, segs=5)
    add_crystal_shard(f"{name}_UnderB", (x + rad * 0.42, y - 0.25, z - rad * 1.10),
                      rad * 0.36, rad * 0.95, (math.pi - 0.18, 0.22, 1.1), mat_slate, col, segs=5)
    # Glowing crystal ring halo (thickened so it survives 640x360 JPEG cleanly) + indigo amethyst cluster
    add_torus(f"{name}_Halo", (x, y, z - rad * 0.25), rad * 1.14, 0.28, mat_crys_a, col,
              rot=(0.14, -0.18, seed * 0.5), major_seg=20, minor_seg=6)
    add_crystal_shard(f"{name}_Spire0", (x - 0.4, y + 0.1, z + 0.4), 0.72, 3.2, (0.08, -0.15, 0.3), mat_crys_b, col, 6)
    add_crystal_shard(f"{name}_Spire1", (x + 0.65, y - 0.3, z + 0.3), 0.50, 2.2, (-0.12, 0.22, 1.0), mat_crys_a, col, 6)


def add_tier_gate(name, pos, rgb, yaw, mat_slate, col):
    mat_glow = make_emit_mat(f"{name}_Glow", rgb, strength=1.08)
    mat_frame = make_cel_mat(f"{name}_Frame", tuple(int(c * 0.55) for c in rgb), emit_fill=0.45)
    gx, gy, gz = pos
    rmat = Euler((0.0, 0.0, yaw), "XYZ").to_matrix()

    def wp(lx, ly, lz):
        return Vector((gx, gy, gz)) + rmat @ Vector((lx, ly, lz))

    for side in (-1.65, 1.65):
        add_box(f"{name}_Pillar_{side:.1f}", wp(side, 0.0, 2.3), (0.78, 0.85, 4.6), mat_frame, col, (0, 0, yaw))
        add_box(f"{name}_Base_{side:.1f}", wp(side, 0.0, 0.28), (1.22, 1.24, 0.56), mat_slate, col, (0, 0, yaw))
    # Pointed Gothic-arcane arch top
    add_beam_between(f"{name}_ArchL", wp(-1.75, 0.0, 4.4), wp(0.0, 0.0, 6.45), 0.78, 0.82, mat_frame, col)
    add_beam_between(f"{name}_ArchR", wp(1.75, 0.0, 4.4), wp(0.0, 0.0, 6.45), 0.78, 0.82, mat_frame, col)
    add_beam_between(f"{name}_GlowL", wp(-1.25, 0.0, 4.2), wp(0.0, 0.0, 5.85), 0.36, 0.36, mat_glow, col)
    add_beam_between(f"{name}_GlowR", wp(1.25, 0.0, 4.2), wp(0.0, 0.0, 5.85), 0.36, 0.36, mat_glow, col)
    add_box(f"{name}_Gem", wp(0.0, 0.0, 6.65), (0.92, 0.92, 1.1), mat_glow, col, (0.0, math.pi * 0.25, yaw))


def add_cannon(name, pos, yaw, pitch, mat_body, mat_cyan, col):
    x, y, z = pos
    add_prism(f"{name}_Base", (x, y, z - 0.55), 1.05, 1.05, 0.75, 6, mat_body, col, top_scale=0.84)
    add_sphere(f"{name}_Turret", (x, y, z + 0.35), (0.82, 0.82, 0.65), mat_body, col, 8, 5)
    fwd = Vector((math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch)))
    p0 = Vector((x, y, z + 0.55))
    p1 = p0 + fwd * 2.65
    add_beam_between(f"{name}_Barrel", p0, p1, 0.56, 0.56, mat_body, col)
    add_beam_between(f"{name}_Ring", p1 - fwd * 0.28, p1 + fwd * 0.16, 0.82, 0.82, mat_cyan, col)


def add_arc_tracers(name, start, end, peak_boost, count, mat_bead, col, radius=0.44, lateral_bow=(0.0, 0.0), end_frac=0.76):
    """Bold dotted parabolic arc tracers spaced uniformly by arc length with end clearance."""
    v0, v1 = Vector(start), Vector(end)
    bx, by = lateral_bow
    samples = 64
    pts = []
    cum = [0.0]
    for s in range(samples + 1):
        t = s / samples
        parab = 4.0 * t * (1.0 - t)
        p = v0.lerp(v1, t)
        p.x += bx * parab
        p.y += by * parab
        p.z += peak_boost * parab
        pts.append(p)
        if s > 0:
            cum.append(cum[-1] + (pts[-1] - pts[-2]).length)
    total_len = cum[-1]
    if total_len < 1e-4:
        return
    start_s = total_len * 0.08
    end_s = total_len * end_frac
    idx = 0
    for i in range(count):
        frac = (i / max(1, count - 1)) if count > 1 else 0.5
        target = start_s + (end_s - start_s) * frac
