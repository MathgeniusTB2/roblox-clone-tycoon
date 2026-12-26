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
        while idx < samples - 1 and cum[idx + 1] < target:
            idx += 1
        seg = max(1e-6, cum[idx + 1] - cum[idx])
        alpha = (target - cum[idx]) / seg
        p = pts[idx].lerp(pts[idx + 1], alpha)
        r = radius * (1.0 - 0.30 * max(0.0, (frac - 0.5) / 0.5))
        add_sphere(f"{name}_{i}", p, (r, r, r), mat_bead, col, segs=8, rings=5)


# ---------------------------------------------------------------------------
# Scene Assembly
# ---------------------------------------------------------------------------

def build_scene():
    clear_scene()
    c_early = get_or_make_col("stage_early")
    c_mid = get_or_make_col("stage_mid")
    c_late = get_or_make_col("stage_late")
    c_asc = get_or_make_col("stage_ascended")

    # Rich cool twilight slate + teal moss + indigo-violet amethyst (crisp mid-tone separation, ZERO white clipping!)
    m_slate = make_cel_mat("Slate", (118, 142, 192), emit_fill=0.56)
    m_slate_mid = make_cel_mat("SlateMid", (76, 98, 142), emit_fill=0.49)
    m_slate_dark = make_cel_mat("SlateDark", (30, 42, 68), emit_fill=0.38)
    m_moss = make_cel_mat("BioMoss", (62, 182, 182), emit_fill=0.58)
    m_moss_hi = make_cel_mat("BioMossHi", (94, 218, 212), emit_fill=0.61)
    m_deck = make_cel_mat("CausewayDeck", (162, 192, 228), emit_fill=0.68)
    m_cyan = make_emit_mat("RuneCyan", (46, 222, 236), strength=0.98)
    m_rune_soft = make_cel_mat("RuneTealSoft", (74, 186, 210), emit_fill=0.62)
    m_cyan_pad = make_cel_mat("PadCyanSoft", (56, 176, 200), emit_fill=0.60)
    m_water = make_emit_mat("BioWater", (54, 206, 230), strength=0.94)
    m_foam = make_cel_mat("BioFoam", (176, 228, 240), emit_fill=0.68)
    m_mist = make_cel_mat("BioMist", (148, 204, 226), emit_fill=0.64)
    m_teal = make_cel_mat("BioTealDome", (58, 186, 196), emit_fill=0.56)
    # Richly shaded indigo-violet amethyst (values kept well below 230 so zero white clipping!)
    m_ame_deep = make_cel_mat("AmethystDeep", (98, 58, 178), emit_fill=0.50)
    m_ame_mid = make_cel_mat("AmethystMid", (140, 86, 220), emit_fill=0.52)
    m_ame_hi = make_cel_mat("AmethystLilac", (178, 132, 240), emit_fill=0.54)
    m_gold = make_cel_mat("ArcaneGold", (218, 178, 72), emit_fill=0.54)
    m_astro_gold = make_emit_mat("AstroGoldLuminous", (248, 220, 126), strength=1.18)
    m_gold_emit = make_emit_mat("GoldEmit", (236, 198, 92), strength=1.08)
    m_tracer = make_emit_mat("TracerCyan", (96, 242, 255), strength=1.18)
    m_beam = make_fade_beam_mat("BeamGold", (242, 218, 134), strength=1.18)

    # ===== STAGE: EARLY =====
    # Tall asymmetric split-spire jagged crystalline crag with deep central cleft!
    # Western lower-mid shard ridge
    add_jagged_crag_block("CragBase", -0.5, -2.5, -3.2, 1.3, 24.0, 17.5, m_slate_mid, m_moss, c_early, segs=10, tilt_x=0.8, seed=10)
    add_jagged_crag_block("CragWestLow", -11.5, -2.2, 0.8, 7.6, 12.2, 12.0, m_slate, m_moss_hi, c_early, segs=8, tilt_x=-2.2, top_taper=0.86, seed=21)
    add_jagged_crag_block("CragWestMid", -12.5, 4.2, 7.2, 13.8, 9.6, 8.8, m_slate_mid, m_moss, c_early, segs=8, tilt_x=-2.8, top_taper=0.80, seed=32)

    # Eastern towering jagged crystalline monolith ridge (tapered facets, NOT boxy tilted slabs!)
    add_jagged_crag_block("CragEastLow", 10.5, -1.5, 0.8, 9.8, 11.4, 10.6, m_slate, m_moss, c_early, segs=7, tilt_x=1.6, top_taper=0.76, seed=43)
    add_jagged_crag_block("CragEastMid", 9.8, 4.8, 9.2, 16.6, 9.4, 8.6, m_slate_mid, m_moss_hi, c_early, segs=7, tilt_x=1.8, top_taper=0.68, seed=54)
    # Continuous tapered dark-slate spire core anchoring CragSummit down to lower crags (zero sky gap in EARLY/MID!)
    add_jagged_crag_block("CragSummitCoreLow", 0.0, 7.2, -2.5, 9.2, 9.8, 8.6, m_slate_dark, m_slate_mid, c_early, segs=8, tilt_x=0.2, top_taper=0.78, seed=60)
    add_jagged_crag_block("CragSummitCoreHi", 0.0, 8.6, 8.2, 13.8, 8.2, 7.2, m_slate_dark, m_slate_mid, c_early, segs=8, tilt_x=0.4, top_taper=0.86, seed=62)
    add_crystal_shard("SummitCoreButtL", (-5.2, 6.4, 2.0), 2.8, 13.5, (0.06, 0.12, 0.4), m_slate_mid, c_early, segs=5)
    add_crystal_shard("SummitCoreButtR", (5.4, 6.8, 2.2), 2.9, 13.8, (0.05, -0.14, 1.1), m_slate_dark, c_early, segs=5)
    add_jagged_crag_block("CragSummit", 0.0, 9.6, 12.0, 21.6, 7.8, 6.8, m_slate, m_moss_hi, c_early, segs=7, tilt_x=0.5, top_taper=0.84, seed=65)
    # Sculpted flanking crystalline buttress shards breaking up eastern monolith silhouettes
    add_crystal_shard("EastLowFacetL", (5.2, -7.2, -0.4), 2.8, 6.2, (0.08, 0.14, 0.25), m_slate_mid, c_early, segs=5)
    add_crystal_shard("EastLowFacetR", (15.8, -6.2, 1.2), 3.6, 8.8, (0.06, -0.18, 0.72), m_slate_dark, c_early, segs=5)
    add_crystal_shard("EastMidFacetL", (5.4, 0.2, 9.0), 2.8, 7.8, (0.10, 0.12, 0.42), m_slate, c_early, segs=5)
    add_crystal_shard("EastMidFacetR", (14.4, 2.2, 9.2), 3.1, 8.4, (0.05, -0.16, 1.15), m_slate_dark, c_early, segs=5)

    # Deepened sculpted tapered crystalline underside keel (not flat with stubby nubs)
    for idx, (ox, oy, oz, rad, h, rot, mat) in enumerate([
        (0.0, -0.4, -14.8, 13.2, 18.2, (math.pi + 0.05, 0.08, 0.3), m_slate_dark),
        (-10.8, -3.5, -11.6, 7.8, 14.8, (math.pi + 0.14, -0.22, 0.8), m_slate_mid),
        (11.6, -3.2, -12.0, 8.2, 15.6, (math.pi - 0.12, 0.20, 1.4), m_slate),
        (-4.5, 4.8, -15.4, 6.4, 13.2, (math.pi + 0.10, -0.12, 2.1), m_ame_deep),
        (5.8, 4.2, -16.0, 5.8, 13.8, (math.pi - 0.10, 0.15, 0.5), m_ame_deep),
    ]):
        add_crystal_shard(f"UnderShard_{idx}", (ox, oy, oz), rad, h, rot, mat, c_early, segs=6)

    # Architectural edge breakup, terrace cornice bands & lit rune trim ribs on right-center cliff faces
    add_box("EastLowBandA", (11.0, -9.4, 5.2), (10.4, 1.2, 0.55), m_slate_dark, c_early, rot=(0.0, 0.0, -0.14))
    add_box("EastLowBandB", (11.4, -8.8, 7.6), (8.4, 1.1, 0.48), m_moss, c_early, rot=(0.0, 0.0, -0.12))
    add_box("EastLowRibL", (7.6, -9.8, 5.4), (0.58, 0.65, 6.2), m_slate_dark, c_early, rot=(0.0, 0.08, -0.12))
    add_box("EastLowRibR", (13.4, -8.8, 5.6), (0.58, 0.65, 5.8), m_slate_dark, c_early, rot=(0.0, 0.08, -0.12))
    add_box("EastLowRuneStrip", (7.6, -10.1, 5.4), (0.24, 0.22, 5.4), m_cyan, c_early, rot=(0.0, 0.08, -0.12))
    add_box("EastMidBandA", (10.4, -1.8, 12.8), (8.8, 1.3, 0.58), m_slate, c_early, rot=(0.0, 0.0, -0.10))
    add_box("EastMidBandB", (10.6, -1.4, 14.9), (7.0, 1.1, 0.46), m_moss_hi, c_early, rot=(0.0, 0.0, -0.10))
    add_box("EastMidRibL", (8.0, -2.1, 13.0), (0.55, 0.62, 5.2), m_slate, c_early, rot=(0.0, 0.10, -0.10))
    add_box("EastMidRuneStrip", (8.0, -2.4, 13.0), (0.22, 0.20, 4.6), m_cyan, c_early, rot=(0.0, 0.10, -0.10))

    # Recessed wall-hugging bioluminescent rock fissures embedded inside the central cleft (NO stilt struts!)
    add_box("CleftFissureBase", (-0.4, -4.8, 3.2), (1.85, 2.4, 4.2), m_slate_dark, c_early, rot=(0.0, 0.0, 0.12))
    add_box("CleftFissureGlowA", (-0.6, -5.8, 3.4), (0.48, 0.35, 3.8), m_cyan, c_early, rot=(0.0, -0.14, 0.08))
    add_box("CleftFissureGlowB", (0.25, -5.1, 6.2), (0.42, 0.32, 3.6), m_cyan, c_early, rot=(0.0, 0.16, -0.06))
    add_box("CleftFissureGlowC", (-0.35, -3.9, 8.6), (0.36, 0.28, 3.2), m_rune_soft, c_early, rot=(0.0, -0.10, 0.04))
    add_box("CleftSeamBase", (-0.4, -6.0, 1.6), (2.6, 0.55, 0.42), m_cyan, c_early, rot=(0.0, 0.0, 0.08))

    # CloningBay arcane glass dome at (0, -14.2, 0)
    add_prism("CloningPlinth", (CLONING_BAY[0], CLONING_BAY[1], CLONING_BAY[2] - 0.5),
              5.4, 4.8, 1.8, 8, m_slate_dark, c_early, top_scale=0.92)
    add_dome("CloningDome", (CLONING_BAY[0], CLONING_BAY[1], CLONING_BAY[2] + 1.25),
             4.4, 3.9, 4.2, m_teal, c_early, segs=14, rings=7)
    add_torus("CloningRune", (CLONING_BAY[0], CLONING_BAY[1], CLONING_BAY[2] + 1.35),
              4.75, 0.22, m_cyan, c_early, major_seg=22, minor_seg=6)

    # T1_Green gate + grounded lower starting ramp ONLY (NO floating crane arm!)
    add_tier_gate(*TIER_GATES[0], m_slate_dark, c_early)
    for i in range(3):
        add_rune_causeway_span(f"EarlyCauseway_{i}", SPIRAL_PATH[i], SPIRAL_PATH[i + 1],
                               2.8, m_deck, m_cyan, m_slate_dark, c_early, truss_drop=0.0)

    # ===== STAGE: MID =====
    # Curved bioluminescent cyan waterfalls pouring into layered mist clouds
    add_curved_waterfall("WaterfallL", (-16.2, -12.4, 5.2), 11.4, (-0.55, -0.84), 2.25, m_water, m_foam, m_mist, c_mid)
    add_curved_waterfall("WaterfallR", (13.8, -12.8, 4.8), 11.0, (0.48, -0.88), 2.15, m_water, m_foam, m_mist, c_mid)

    # AmethystVault (-20, -8, 2) — dramatic richly shaded indigo-violet crystal spires!
    ax, ay, az = AMETHYST_VAULT
    add_jagged_crag_block("AmethystBase", ax, ay, az - 1.6, az + 1.5, 5.4, 4.8, m_slate_dark, m_moss, c_mid, segs=7, seed=71)
    for i, (ox, oy, h, r, tilt, mat) in enumerate([
        (0.0, 0.0, 7.6, 1.48, (0.05, 0.04, 0.2), m_ame_mid),
        (-1.8, -0.6, 5.6, 1.12, (0.15, -0.24, 0.6), m_ame_deep),
        (1.7, -0.5, 5.2, 1.05, (-0.14, 0.26, -0.4), m_ame_hi),
        (-0.8, 1.3, 6.2, 1.15, (-0.18, -0.10, 0.9), m_ame_hi),
        (1.0, 1.1, 4.4, 0.96, (0.18, 0.16, 1.2), m_ame_deep),
    ]):
        add_crystal_shard(f"AmethystSpire_{i}", (ax + ox, ay + oy, az + 1.0), r, h, tilt, mat, c_mid, segs=6)

    # BioFoundry (19, -8, 1.6) — luminous teal-domed alchemical sanctuary
    bx, by, bz = BIO_FOUNDRY
    add_prism("BioBase", (bx, by, bz - 1.2), 5.0, 4.6, 2.8, 8, m_slate_dark, c_mid, top_scale=0.92)
    add_dome("BioDome", (bx, by, bz + 1.6), 4.1, 3.8, 3.5, m_teal, c_mid, segs=14, rings=7)
    add_torus("BioRing", (bx, by, bz + 2.8), 4.45, 0.22, m_cyan, c_mid, rot=(0.25, -0.22, 0.0))
    add_crystal_shard("BioFinial", (bx, by, bz + 4.8), 0.65, 2.2, (0, 0, 0.4), m_cyan, c_mid, 6)

    # RightLandingPad (25.5, -16.2, 1.6)
    lx, ly, lz = RIGHT_LANDING_PAD
    add_prism("LandingBase", (lx, ly, lz - 1.4), 4.5, 4.1, 1.8, 6, m_slate_dark, c_mid, top_scale=0.94)
    add_torus("LandingRune", (lx, ly, lz + 0.52), 3.1, 0.24, m_cyan, c_mid, major_seg=6, minor_seg=6)
    add_rune_causeway_span("LandingBridge", (18.5, -11.5, 2.0), (lx - 1.5, ly + 1.5, lz + 0.25),
                           2.5, m_deck, m_rune_soft, m_slate_dark, c_mid, truss_drop=2.6)

    # T2_Cyan & T3_Blue gates + mid spiral rune causeway (widened & brighter cyan strip for instant T1->T5 readability)
    add_tier_gate(*TIER_GATES[1], m_slate_dark, c_mid)
    add_tier_gate(*TIER_GATES[2], m_slate_dark, c_mid)
    for i in range(3, 9):
        add_rune_causeway_span(f"MidCauseway_{i}", SPIRAL_PATH[i], SPIRAL_PATH[i + 1],
                               3.1, m_deck, m_cyan, m_slate_dark, c_mid, truss_drop=3.2)

    # Faceted jagged rock shards & crystal-ringed satellite islets
    for i, (ix, iy, iz, ir) in enumerate(SATELLITE_ISLETS):
        add_crystal_islet(f"Islet_{i}", (ix, iy, iz), ir, m_slate, m_slate_dark, m_moss,
                          m_cyan if i % 2 else m_ame_mid, m_ame_hi if i % 2 else m_ame_deep, c_mid, seed=i + 1)

    # ===== STAGE: LATE =====
    for i in range(9, len(SPIRAL_PATH) - 1):
        add_rune_causeway_span(f"LateCauseway_{i}", SPIRAL_PATH[i], SPIRAL_PATH[i + 1],
                               2.9, m_deck, m_cyan, m_slate_dark, c_late, truss_drop=3.4)

    # CentralCrater glowing arcane chasm rings & 4 dark obelisk pylons
    cx, cy, cz = CENTRAL_CRATER
    add_prism("CraterPool", (cx, cy, cz + 0.8), CRATER_R * 0.72, CRATER_R * 0.64, 0.42, 12, m_cyan, c_late)
    for ri, rz in enumerate(CRATER_RING_ZS):
        add_torus(f"CraterRing_{ri}", (cx, cy, rz), CRATER_R * (0.98 - ri * 0.14), 0.28,
                  m_cyan if ri == 0 else (m_gold if ri == 1 else m_ame_hi), c_late)
    for pi, (px, py, pz) in enumerate(CRATER_PYLONS):
        add_crystal_shard(f"CraterPylon_{pi}", (px, py, pz - 2.6), 0.78, 4.8, (0, 0, 0.3), m_slate_dark, c_late, 6)
        add_sphere(f"CraterOrb_{pi}", (px, py, pz + 2.4), (0.58, 0.58, 0.58), m_cyan, c_late, 8, 5)

    # WindArmory (-19.2, 3.8, 13.8) — tall angular slate spire + stylized arcane crystal-blade turbine
    wx, wy, wz = WIND_ARMORY
    add_jagged_crag_block("WindBase", wx, wy, wz - 3.6, wz + 0.2, 4.6, 4.2, m_slate_dark, m_moss, c_late, segs=7, seed=82)
    add_prism("WindSpire", (wx, wy, wz), 2.5, 2.5, 8.2, 6, m_slate, c_late, top_scale=0.48)
    hub = Vector((wx + 0.2, wy - 2.8, wz + 5.9))
    add_beam_between("WindAxle", (wx, wy - 0.8, wz + 5.9), hub, 0.72, 0.72, m_slate_dark, c_late)
    add_prism_oriented("WindCoreCollar", (hub.x, hub.y + 0.16, hub.z), 1.45, 1.45, 0.62, 6,
                       (math.pi * 0.5, 0.0, 0.0), m_gold, c_late, top_scale=0.86)
    add_sphere("WindCore", hub + Vector((0.0, -0.32, 0.0)), (0.92, 0.62, 0.92), m_cyan, c_late, 10, 6)
    add_torus("WindHaloInner", hub + Vector((0.0, -0.1, 0.0)), 1.95, 0.18, m_cyan, c_late, rot=(math.pi * 0.5, 0.0, 0.0), major_seg=18)
    for i in range(4):
        ang = i * (math.pi * 0.5) + 0.42
        dir_r = Vector((math.cos(ang), 0.0, math.sin(ang)))
        spar_end = hub + dir_r * 5.8 + Vector((0.0, -0.16, 0.0))
        add_beam_between(f"WindBladeSpar_{i}", hub + Vector((0.0, -0.16, 0.0)), spar_end,
                         0.20, 0.20, m_slate_dark, c_late)
        blade_mid = hub + dir_r * 3.85 + Vector((0.0, -0.24, 0.0))
        add_box(f"WindBlade_{i}", blade_mid, (4.3, 0.20, 1.38),
                m_ame_hi if i % 2 == 0 else m_cyan, c_late, rot=(0.24, -ang, 0.0))

    # ObsidianFortress (13.2, 8.2, 15.8) — jagged dark-obsidian cathedral spire
    fx, fy, fz = OBSIDIAN_FORTRESS
    add_prism("FortBase", (fx, fy, fz - 0.4), 4.6, 4.0, 6.2, 6, m_slate_dark, c_late, top_scale=0.80)
    add_crystal_shard("FortCrown", (fx, fy, fz + 5.6), 2.6, 5.8, (0, 0, 0.5), m_ame_deep, c_late, 6)
    for ti, (ox, oy) in enumerate([(-3.2, -2.2), (3.2, -2.2), (-2.8, 2.2), (2.8, 2.2)]):
        add_crystal_shard(f"FortShard_{ti}", (fx + ox, fy + oy, fz + 0.2), 1.15, 7.6, (0, 0, ti * 0.5), m_ame_mid if ti % 2 else m_slate, c_late, 5)

    # VolcanicSpire (18.8, 0.5, 10.6) — crafted stepped arcane crystal pylon with collars & vents
    vx, vy, vz = VOLCANIC_SPIRE
    add_prism("SpireBase", (vx, vy, vz - 2.2), 3.7, 3.7, 2.6, 6, m_slate_dark, c_late, top_scale=0.86)
    add_prism("SpireCollarLow", (vx, vy, vz + 0.2), 3.05, 3.05, 0.58, 6, m_slate_mid, c_late, top_scale=0.92)
    add_prism("SpireShaft", (vx, vy, vz + 0.72), 2.3, 2.3, 5.95, 6, m_slate, c_late, top_scale=0.54)
    add_prism("SpireCollarMid", (vx, vy, vz + 3.35), 2.35, 2.35, 0.48, 6, m_ame_mid, c_late, top_scale=0.92)
    add_prism("SpireCollarHi", (vx, vy, vz + 5.65), 1.92, 1.92, 0.42, 6, m_slate, c_late, top_scale=0.96)
    for vi in range(4):
        va = vi * (math.pi * 0.5) + 0.40
        vox, voy = math.cos(va) * 2.05, math.sin(va) * 2.05
        add_box(f"SpireVentFin_{vi}", (vx + vox, vy + voy, vz + 3.1), (0.88, 0.34, 4.0), m_slate_dark, c_late, rot=(0.0, 0.0, va))
        add_box(f"SpireVentGlow_{vi}", (vx + vox * 1.06, vy + voy * 1.06, vz + 4.35), (0.30, 0.22, 1.4), m_cyan, c_late, rot=(0.0, 0.0, va))
    add_torus("SpireRing", (vx, vy, vz + 6.9), 2.25, 0.30, m_cyan, c_late)

    # Solid cantilevered slate artillery shelf connecting BOTH lower-right cannons into eastern flank!
    add_box("CannonShelf", (21.6, -2.2, 9.5), (12.4, 7.4, 1.6), m_slate_dark, c_late, rot=(0.0, 0.0, -0.45))
    add_box("CannonShelfEdge", (21.6, -2.2, 10.38), (12.0, 7.0, 0.36), m_cyan_pad, c_late, rot=(0.0, 0.0, -0.45))
    add_beam_between("CannonStrut0", (13.6, 0.2, 3.6), (22.6, -1.2, 9.3), 1.6, 1.4, m_slate_mid, c_late)
    add_beam_between("CannonStrut1", (16.2, -3.5, 3.2), (25.8, -4.6, 9.1), 1.5, 1.3, m_slate_mid, c_late)

    add_cannon("Cannon0", CANNON_POSITIONS[0], 0.32, 0.42, m_slate_dark, m_cyan, c_late)
    add_cannon("Cannon1", CANNON_POSITIONS[1], 0.28, 0.44, m_slate_dark, m_cyan, c_late)
    add_cannon("Cannon2", CANNON_POSITIONS[2], 1.15, 0.62, m_slate_dark, m_cyan, c_late)
    add_cannon("Cannon3", CANNON_POSITIONS[3], 1.24, 0.64, m_slate_dark, m_cyan, c_late)

    add_tier_gate(*TIER_GATES[3], m_slate_dark, c_late)
    add_tier_gate(*TIER_GATES[4], m_slate_dark, c_late)

    # ===== STAGE: ASCENDED =====
    sx, sy, sz = SUMMIT_ASTROLABE
    add_prism("AstroDais", (sx, sy, sz - 0.6), 4.0, 3.8, 1.2, 8, m_slate_dark, c_asc, top_scale=0.88)
    add_torus("AstroRing0", (sx, sy, sz + 4.4), 3.4, 0.34, m_astro_gold, c_asc, rot=(1.15, 0.25, 0.0))
    add_torus("AstroRing1", (sx, sy, sz + 4.4), 2.5, 0.26, m_cyan, c_asc, rot=(0.45, 1.18, 0.35))
    add_sphere("AstroCore", (sx, sy, sz + 4.4), (0.88, 0.88, 0.88), m_gold_emit, c_asc, 10, 6)
    c_beam = get_or_make_col("Stage_Ascended_Beam")
    add_prism("SummitBeam", (sx, sy, sz + 4.8), 0.68, 0.68, 8.6, 8, m_beam, c_beam, top_scale=0.08)
    add_prism("SummitBeamTip", (sx, sy, sz + 4.8), 0.36, 0.36, 10.2, 8, m_beam, c_beam, top_scale=0.04)

    # Grounded SkyPortal + SkyMazeTower + SOLID CONTINUOUS trussed crystal bridge!
    px, py, pz = SKY_PORTAL
    add_box("SkyPortalPlinth", (px, py, pz - 3.6), (4.8, 3.6, 1.8), m_slate_dark, c_asc)
    add_beam_between("SkyPortalLegL", (px - 1.4, py, pz - 3.0), (px - 1.2, py, pz - 1.8), 0.85, 0.85, m_slate, c_asc)
    add_beam_between("SkyPortalLegR", (px + 1.4, py, pz - 3.0), (px + 1.2, py, pz - 1.8), 0.85, 0.85, m_slate, c_asc)
    add_torus("SkyPortalFrame", (px, py, pz), 2.95, 0.44, m_slate, c_asc, rot=(math.pi * 0.5, 0.0, -0.35), major_seg=6)
    add_prism_oriented("SkyPortalDisc", (px, py, pz), 2.45, 2.45, 0.32, 6,
                       (math.pi * 0.5, 0.0, -0.35), m_cyan, c_asc)

    mx, my, mz = SKY_MAZE_TOWER
    add_jagged_crag_block("MazeRock", mx, my, mz - 4.2, mz + 0.4, 5.4, 4.8, m_slate_dark, m_moss, c_asc, segs=7, seed=93)
    add_prism("MazeTowerPlinth", (mx, my, mz + 0.35), 3.15, 3.15, 1.05, 6, m_slate_mid, c_asc, top_scale=0.92)
    add_prism("MazeTowerBody", (mx, my, mz + 1.1), 2.72, 2.72, 7.2, 6, m_slate_dark, c_asc, top_scale=0.68)
    add_prism("MazeCollarLow", (mx, my, mz + 1.45), 2.96, 2.96, 0.42, 6, m_slate, c_asc, top_scale=0.96)
    add_prism("MazeCollarMid", (mx, my, mz + 4.75), 2.58, 2.58, 0.42, 6, m_cyan, c_asc, top_scale=0.96)
    add_prism("MazeCollarTop", (mx, my, mz + 7.95), 2.48, 2.48, 0.48, 6, m_slate, c_asc, top_scale=1.08)
    for ri in range(4):
        ra = ri * (math.pi * 0.5) + 0.35
        rc, rs = math.cos(ra), math.sin(ra)
        add_box(f"MazeRib_{ri}", (mx + rc * 2.40, my + rs * 2.40, mz + 4.45),
                (0.70, 0.52, 6.6), m_slate_mid, c_asc, rot=(0.0, 0.0, ra))
        wa = ra + math.pi * 0.25
        wc, ws = math.cos(wa), math.sin(wa)
        add_box(f"MazeWindow_{ri}", (mx + wc * 2.28, my + ws * 2.28, mz + 5.55),
                (0.28, 0.48, 2.25), m_cyan, c_asc, rot=(0.0, 0.0, wa))
    for si in range(9):
        t0, t1 = si / 9.0, (si + 1) / 9.0
        a0, a1 = -1.6 + t0 * 5.2, -1.6 + t1 * 5.2
        r0, r1 = 2.74 - 0.62 * t0, 2.74 - 0.62 * t1
        p0 = (mx + math.cos(a0) * r0, my + math.sin(a0) * r0, mz + 1.65 + t0 * 6.0)
        p1 = (mx + math.cos(a1) * r1, my + math.sin(a1) * r1, mz + 1.65 + t1 * 6.0)
        add_beam_between(f"MazeSpiral_{si}", p0, p1, 0.22, 0.22, m_ame_hi, c_asc)
    add_crystal_shard("MazeTowerCap", (mx, my, mz + 8.35), 2.4, 3.8, (0, 0, 0.4), m_cyan, c_asc, 6)

    # SOLID continuous thickened & reinforced trussed crystal bridge linking sky_portal plinth -> sky_maze_tower!
    add_rune_causeway_span("SkyPortalBridge", (px + 1.2, py + 0.5, pz - 3.1), (mx - 2.2, my - 1.4, mz + 0.5),
                           4.0, m_deck, m_rune_soft, m_slate_dark, c_asc, truss_drop=3.8, thick_scale=1.95)

    # Bold cyan-white glowing cannon arc tracers terminating cleanly in front of SkyPortalDisc face
    cannon_aims = [(0.32, 0.42), (0.28, 0.44), (1.15, 0.62), (1.24, 0.64)]
    muzzles = []
    for (cx_, cy_, cz_), (cyaw, cpitch) in zip(CANNON_POSITIONS, cannon_aims):
        fwd_c = Vector((math.cos(cyaw) * math.cos(cpitch), math.sin(cyaw) * math.cos(cpitch), math.sin(cpitch)))
        muzzles.append(Vector((cx_, cy_, cz_ + 0.85)) + fwd_c * 3.05)
    p_norm = Vector((-0.34, -0.94, 0.0))
    p_front = Vector((px, py, pz)) + p_norm * 2.15
    add_arc_tracers("Arc0", muzzles[0], p_front + Vector((-1.35, 0.0, 1.05)), 6.2, 9, m_tracer, c_asc, radius=0.43)
    add_arc_tracers("Arc1", muzzles[1], p_front + Vector((-0.85, 0.0, 0.35)), 4.6, 8, m_tracer, c_asc, radius=0.42)
    add_arc_tracers("Arc2", muzzles[2], p_front + Vector((-4.60, -1.20, -4.20)), 4.2, 6, m_tracer, c_asc, radius=0.43, lateral_bow=(0.8, -0.6), end_frac=0.58)
    add_arc_tracers("Arc3", muzzles[3], p_front + Vector((-3.40, -1.20, -5.60)), 4.6, 6, m_tracer, c_asc, radius=0.42, lateral_bow=(1.4, -1.0), end_frac=0.58)

    return {"early": c_early, "mid": c_mid, "late": c_late, "ascended": c_asc, "beam": c_beam}


def set_stage_visibility(cols, stage_name):
    cutoff = STAGE_ORDER[stage_name]
    for st, col in cols.items():
        show = STAGE_ORDER.get(st, STAGE_ORDER["ascended"]) <= cutoff
        col.hide_render = not show
        col.hide_viewport = not show


def build_sky_twilight():
    """Deep twilight indigo / cool violet-cobalt sky with subtle cool cyan-teal horizon glow (#1A1946 -> #2B2E6E -> #314C8C -> #2A768A)."""
    world = bpy.data.worlds.new("SkyTwilight")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.34
    mr.inputs["From Max"].default_value = 0.14
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = srgb_to_linear((59 / 255, 143 / 255, 168 / 255))   # #3B8FA8 lifted cool cyan-teal horizon glow
    cr.elements[1].position = 0.34
    cr.elements[1].color = srgb_to_linear((65 / 255, 98 / 255, 178 / 255))    # #4162B2 lifted cool cobalt-indigo
    el2 = cr.elements.new(0.68)
    el2.color = srgb_to_linear((49 / 255, 57 / 255, 132 / 255))               # #313984 deep twilight indigo
    el3 = cr.elements.new(1.0)
    el3.color = srgb_to_linear((30 / 255, 30 / 255, 84 / 255))                # #1E1E54 deep violet-indigo zenith
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def setup_lighting_and_render(scene, w, h, samples=48, freestyle_thickness=1.45):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 1
    scene.cycles.diffuse_bounces = 0
    scene.cycles.glossy_bounces = 0
    scene.cycles.transmission_bounces = 0
    scene.cycles.volume_bounces = 0
    scene.cycles.transparent_max_bounces = 4

    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0

    sun_data = bpy.data.lights.new("SunDusk", type="SUN")
    sun_data.energy = 2.5
    sun_data.color = (0.86, 0.93, 1.0)
    sun_data.angle = math.radians(2.2)
    sun_obj = bpy.data.objects.new("SunDusk", sun_data)
    sun_obj.rotation_euler = (math.radians(58), math.radians(14), math.radians(-38))
    bpy.context.scene.collection.objects.link(sun_obj)

    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = freestyle_thickness
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    ls = fs.linesets[0] if fs.linesets else fs.linesets.new("Ink")
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    if "Stage_Ascended_Beam" in bpy.data.collections:
        ls.select_by_collection = True
        ls.collection = bpy.data.collections["Stage_Ascended_Beam"]
        ls.collection_negation = "EXCLUSIVE"
    fs.crease_angle = math.radians(146)
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("InkStyle")
    ls.linestyle.color = (0.18, 0.34, 0.50)
    ls.linestyle.thickness = freestyle_thickness


def add_camera(name, loc, target, lens=38.0, ortho=False, ortho_scale=100.0):
    cd = bpy.data.cameras.new(name)
    cd.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cd.ortho_scale = ortho_scale
    else:
        cd.lens = lens
    cd.clip_end = 400.0
    cam = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return cam


def save_jpeg_under_budget(img, out_path, max_bytes=MAX_JPEG_BYTES):
    img = img.convert("RGB")
    for q in range(88, 28, -3):
        img.save(out_path, format="JPEG", quality=q, optimize=True, progressive=True)
        sz = os.path.getsize(out_path)
        if sz <= max_bytes:
            print(f"[SAVED] {out_path} ({img.size[0]}x{img.size[1]}, q={q}, {sz} B)")
            return sz
    img.save(out_path, format="JPEG", quality=26, optimize=True, progressive=True)
    sz = os.path.getsize(out_path)
    print(f"[SAVED] {out_path} ({img.size[0]}x{img.size[1]}, q=26, {sz} B)")
    return sz


def get_font(size):
    for fp in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def render_to_png(scene, cam, w, h, path, samples=48, thickness=1.22):
    scene.camera = cam
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.cycles.samples = samples
    scene.render.line_thickness = thickness
    vl = scene.view_layers[0]
    if vl.freestyle_settings.linesets:
        vl.freestyle_settings.linesets[0].linestyle.thickness = thickness
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(TMP_DIR, exist_ok=True)

    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all", choices=["early", "mid", "late", "ascended", "all"])
    args = ap.parse_args(argv)

    cols = build_scene()
    build_sky_twilight()
    scene = bpy.context.scene
    setup_lighting_and_render(scene, HERO_RENDER_W, HERO_RENDER_H, samples=48, freestyle_thickness=1.22)

    cam_hero = add_camera("CamHero", (3.5, -114.0, 34.0), (4.5, 2.0, 9.6), lens=36.5)
    cam_evo = add_camera("CamEvo", (3.6, -114.0, 34.0), (4.2, 2.0, 9.6), lens=42.5)
    cam_top = add_camera("CamTop", (3.0, 0.2, 100.0), (3.0, 0.2, 8.0), ortho=True, ortho_scale=100.0)

    if args.stage != "all":
        set_stage_visibility(cols, args.stage)
        png = os.path.join(TMP_DIR, f"stage_{args.stage}.png")
        render_to_png(scene, cam_hero, HERO_RENDER_W, HERO_RENDER_H, png, samples=48, thickness=1.22)
        im = Image.open(png).convert("RGB").resize((FINAL_W, FINAL_H), Image.Resampling.LANCZOS)
        save_jpeg_under_budget(im, os.path.join(OUT_DIR, f"option_b_{args.stage}.jpg"))
        return

    set_stage_visibility(cols, "ascended")
    hero_png = os.path.join(TMP_DIR, "hero.png")
    render_to_png(scene, cam_hero, HERO_RENDER_W, HERO_RENDER_H, hero_png, samples=48, thickness=1.22)

    top_png = os.path.join(TMP_DIR, "top.png")
    render_to_png(scene, cam_top, TOP_RENDER_W, TOP_RENDER_H, top_png, samples=24, thickness=0.95)

    hero_im = Image.open(hero_png).convert("RGB").resize((FINAL_W, FINAL_H), Image.Resampling.LANCZOS)
    in_w, in_h = 152, 86
    top_im = Image.open(top_png).convert("RGB").resize((in_w, in_h), Image.Resampling.LANCZOS)

    draw_h = ImageDraw.Draw(hero_im)
    ix, iy = 10, 10
    draw_h.rectangle([ix - 2, iy - 2, ix + in_w + 1, iy + in_h + 1], fill=(16, 20, 36))
    hero_im.paste(top_im, (ix, iy))
    font_sm = get_font(9)
    draw_h.rectangle([ix + 3, iy + 3, ix + 60, iy + 16], fill=(16, 22, 42))
    draw_h.text((ix + 6, iy + 4), "TOP VIEW", fill=(236, 246, 255), font=font_sm)
    save_jpeg_under_budget(hero_im, os.path.join(OUT_DIR, "option_b_hero.jpg"))

    panel_imgs = []
    for st in STAGES:
        set_stage_visibility(cols, st)
        spng = os.path.join(TMP_DIR, f"evo_{st}.png")
        render_to_png(scene, cam_evo, EVO_RENDER_W, EVO_RENDER_H, spng, samples=24, thickness=0.95)
        pim = Image.open(spng).convert("RGB").resize((316, 177), Image.Resampling.LANCZOS)
        pdraw = ImageDraw.Draw(pim)
        label = st.upper()
        font_b = get_font(11)
        tw = int(pdraw.textlength(label, font=font_b))
        pdraw.rectangle([6, 6, 6 + tw + 12, 24], fill=(22, 28, 52))
        pdraw.text((12, 8), label, fill=(242, 248, 255), font=font_b)
        panel_imgs.append(pim)

    sheet = Image.new("RGB", (FINAL_W, FINAL_H), (14, 18, 34))
    for pim, (px, py) in zip(panel_imgs, [(2, 2), (322, 2), (2, 181), (322, 181)]):
        sheet.paste(pim, (px, py))
    save_jpeg_under_budget(sheet, os.path.join(OUT_DIR, "option_b_evolution.jpg"))


if __name__ == "__main__":
    main()
