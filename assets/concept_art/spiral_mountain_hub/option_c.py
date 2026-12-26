"""Option C: Painted Volcanic Terracotta & Gilded Foundry — Carved Floating Spiral Mountain Hub.

Round 2 Blender 3.4.1 Cycles CPU + Freestyle cel-shaded concept massing render.
Macro Silhouette: Heavy stepped brutalist canyon mesa with angular red-ochre buttresses,
thick carved basalt/sandstone parapets framing an unmistakably stepped ascending spiral
viaduct, flared brass-and-iron smokestacks, curved magma & cooling-water spillways with
layered steam/mist puffs, bold royal-blue T3_Blue arch, dark-bronze-haloed T4_Orange
and T5_Gold gates, continuous steel-truss bridge connecting sky_portal -> sky_maze_tower,
and cantilevered terracotta-and-iron artillery deck for lower-right cannons.

Spatial Contract: locked coordinates from tools/mountain_swarm_r6/layout_spec.py
(embedded from specification; Z-up: -X Left, +X Right, -Y Front, +Y Rear).

CLI:
  /usr/bin/blender --background --python option_c.py -- [--stage {early,mid,late,ascended,all}]

Outputs (in assets/concept_art/spiral_mountain_hub/):
  - option_c_hero.jpg (640x360 progressive JPEG, <= 35,000 B, with 152x86 TOP VIEW inset)
  - option_c_evolution.jpg (640x360 progressive JPEG, <= 35,000 B, 2x2 EARLY/MID/LATE/ASCENDED grid)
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
TMP_DIR = "/tmp/qa_probes/spiral_c"
MAX_JPEG_BYTES = 34000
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
RIGHT_LANDING_PAD = (27.4, -17.4, 1.6)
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
    (10.0, 5.2, 23.6),
    (16.4, 5.0, 23.6),
    (22.6, -1.2, 11.2),
    (26.2, -4.8, 10.6),
]

# T3_Blue bold royal blue; T4_Orange vivid orange vs T5_Gold bright lemon-gold (all with dark bronze halos!)
TIER_GATES = [
    ("T1_Green", (-11.8, -14.8, 2.1), (44, 214, 106), 0.35),
    ("T2_Cyan", (-10.2, -13.6, 6.0), (30, 220, 232), 0.72),
    ("T3_Blue", (9.2, -9.8, 9.8), (28, 96, 255), -0.35),
    ("T4_Orange", (-10.8, 1.8, 13.4), (255, 108, 16), 0.72),
    ("T5_Gold", (-7.8, 9.2, 18.8), (255, 234, 54), 0.42),
]

SPIRAL_PATH = [
    (-4.4, -15.2, 0.35),
    (-8.2, -15.6, 1.15),
    (-11.8, -14.8, 2.1),   # T1 Green
    (-14.6, -13.8, 4.1),
    (-10.2, -13.6, 6.0),   # T2 Cyan
    (-3.2, -13.6, 7.4),
    (3.8, -12.4, 8.7),
    (9.2, -9.8, 9.8),      # T3 Blue
    (10.8, -5.8, 11.6),
    (5.2, -4.8, 13.1),
    (-4.5, -4.2, 13.3),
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
    (31.5, -9.5, 2.5, 4.0),
    (36.0, 1.5, 8.5, 3.6),
]

STAGE_ORDER = {"early": 0, "mid": 1, "late": 2, "ascended": 3}


# ---------------------------------------------------------------------------
# Helpers: Noise-Free Flat Cel Shaders & Brutalist Mesa Geometry
# ---------------------------------------------------------------------------

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def srgb_to_linear(c):
    def ch(x):
        x = max(0.0, min(1.0, x))
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (ch(c[0]), ch(c[1]), ch(c[2]), 1.0)


def make_cel_mat(name, rgb255, emit_fill=0.46, shadow_tint=(0.82, 0.72, 0.68)):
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


def make_emit_mat(name, rgb255, strength=1.15):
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


def make_fade_beam_mat(name, rgb255, strength=1.22):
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


def add_bevel_box(name, center, size, mat, col, rot=(0.0, 0.0, 0.0), offset=0.45, segments=1):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=offset, segments=segments, affect="EDGES", clamp_overlap=True)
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


def add_stepped_viaduct_span(name, p0, p1, deck_w, mat_deck, mat_parapet, mat_pier, col, pier_drop=3.0):
    """Unmistakably stepped brutalist spiral viaduct framed by thick carved stone parapets & piers."""
    v0, v1 = Vector(p0), Vector(p1)
    span = v1 - v0
    horiz = Vector((span.x, span.y, 0.0))
    if horiz.length < 0.1:
        return
    fwd = horiz.normalized()
    right = Vector((-fwd.y, fwd.x, 0.0))
    yaw = math.atan2(fwd.y, fwd.x)

    # Stepped carved slabs (reads crisply as a stepped ascending foundry viaduct!)
    steps = 4
    step_len = span.length / steps + 0.18
    for s in range(steps):
        tm = (s + 0.5) / steps
        c = v0.lerp(v1, tm)
        add_box(f"{name}_Step_{s}", c, (step_len, deck_w, 0.72), mat_deck, col, rot=(0.0, 0.0, yaw))
        # Thick dark-basalt/iron parapet walls framing both sides of the viaduct
        for side in (-1.0, 1.0):
            off = right * (side * (deck_w * 0.44))
            add_box(f"{name}_Par_{s}_{int(side+2)}", c + off + Vector((0, 0, 0.62)),
                    (step_len, 0.42, 0.92), mat_parapet, col, rot=(0.0, 0.0, yaw))
    # Heavy industrial buttress pier + cantilevered bracket under midpoint
    mid = (v0 + v1) * 0.5
    add_box(f"{name}_Pier", mid + Vector((0, 0, -pier_drop * 0.5)),
            (1.35, deck_w * 0.78, pier_drop), mat_pier, col, rot=(0.0, 0.0, yaw))
    add_beam_between(f"{name}_Cantilever", mid + Vector((0, 2.2, -pier_drop * 0.82)),
                     mid + Vector((0, -deck_w * 0.36, -0.35)), 0.65, 0.65, mat_parapet, col)


def add_steel_truss_bridge(name, p0, p1, deck_w, mat_deck, mat_iron, mat_brass, col, pier_drop=3.4):
    """SOLID continuous steel-truss viaduct bridge linking sky_portal plinth DIRECTLY into sky_maze_tower."""
    v0, v1 = Vector(p0), Vector(p1)
    span = v1 - v0
    horiz = Vector((span.x, span.y, 0.0))
    fwd = horiz.normalized()
    right = Vector((-fwd.y, fwd.x, 0.0))
    yaw = math.atan2(fwd.y, fwd.x)
    pitch = -math.atan2(span.z, max(0.01, horiz.length))
    mid = (v0 + v1) * 0.5
    total_len = span.length + 0.5

    # Continuous solid roadway deck + dark iron side girders
    add_box(f"{name}_Deck", mid, (total_len, deck_w, 0.78), mat_deck, col, rot=(0.0, pitch, yaw))
    for side in (-1.0, 1.0):
        off = right * (side * (deck_w * 0.46))
        add_box(f"{name}_Girder_{int(side+2)}", mid + off + Vector((0, 0, 0.52)),
                (total_len, 0.46, 0.96), mat_iron, col, rot=(0.0, pitch, yaw))
        # Diagonal industrial truss braces underneath deck
        for b in range(3):
            t0, t1 = b / 3.0, (b + 1) / 3.0
            a = v0.lerp(v1, t0) + off + Vector((0, 0, -0.3))
            c = v0.lerp(v1, t1) + off + Vector((0, 0, -pier_drop * 0.65))
            add_beam_between(f"{name}_BraceA_{b}_{int(side+2)}", a, c, 0.36, 0.36, mat_iron, col)
            a2 = v0.lerp(v1, t1) + off + Vector((0, 0, -0.3))
            c2 = v0.lerp(v1, t0) + off + Vector((0, 0, -pier_drop * 0.65))
            add_beam_between(f"{name}_BraceB_{b}_{int(side+2)}", a2, c2, 0.36, 0.36, mat_brass, col)
        # Bottom chord beam
        add_beam_between(f"{name}_Chord_{int(side+2)}",
                         v0 + off + Vector((0, 0, -pier_drop * 0.65)),
                         v1 + off + Vector((0, 0, -pier_drop * 0.65)),
                         0.44, 0.44, mat_iron, col)


def add_mesa_block(name, center, size, mat_wall, mat_cap, mat_buttress, col, rot_z=0.0):
    """Heavy brutalist canyon mesa slab with sandstone plateau cap & angular red-ochre buttresses."""
    cx, cy, cz = center
    sx, sy, sz = size
    add_box(f"{name}_Wall", (cx, cy, cz), (sx, sy, sz), mat_wall, col, rot=(0, 0, rot_z))
    add_box(f"{name}_Cap", (cx, cy, cz + sz * 0.5 + 0.34), (sx + 0.8, sy + 0.8, 0.68), mat_cap, col, rot=(0, 0, rot_z))
    # Angular sloping corner buttresses giving brutalist canyon mass
    rmat = Euler((0, 0, rot_z), "XYZ").to_matrix()
    for bi, (bx, by) in enumerate([(-0.46, -0.46), (0.46, -0.46), (-0.46, 0.46), (0.46, 0.46)]):
        p = Vector((cx, cy, cz - 0.2)) + rmat @ Vector((bx * sx, by * sy, 0.0))
        add_box(f"{name}_But_{bi}", p, (2.4, 2.2, sz * 1.05), mat_buttress, col, rot=(0.10 * (1 if by > 0 else -1), 0.10 * (-1 if bx > 0 else 1), rot_z))


def add_curved_spillway(name, start, drop_h, out_dir, width, mat_flow, mat_crest, mat_steam, col):
    """Multi-segment parabolic magma/cooling-water ribbon ending in layered rounded steam puffs."""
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
        reach = 3.8 * (t ** 0.78)
        z = sz - drop_h * (t ** 1.48)
        w = width * (0.86 + 0.52 * t)
        cx, cy = sx + dx * reach, sy + dy * reach
        vl = bm.verts.new((cx - rx * w * 0.5, cy - ry * w * 0.5, z))
        vr = bm.verts.new((cx + rx * w * 0.5, cy + ry * w * 0.5, z))
        if prev_l is not None:
            bm.faces.new([prev_l, prev_r, vr, vl])
        prev_l, prev_r = vl, vr
    make_mesh_obj(f"{name}_Ribbon", bm, mat_flow, col)
    add_box(f"{name}_Crest", (sx + dx * 0.16, sy + dy * 0.16, sz - 0.06),
            (width * 0.92, 0.85, 0.24), mat_crest, col, rot=(0.24, 0.0, math.atan2(dy, dx) - math.pi * 0.5))

    bx, by, bz = sx + dx * 3.8, sy + dy * 3.8, sz - drop_h
    for idx, (ox, oy, oz, px, py, pz, rz) in enumerate([
        (0.0, 0.0, 0.0, 2.25, 1.85, 1.22, 0.18),
        (-1.48, -0.45, -0.22, 1.68, 1.40, 0.96, 0.82),
        (1.48, -0.25, -0.18, 1.72, 1.44, 0.98, 1.38),
        (-0.48, 0.85, 0.36, 1.44, 1.22, 0.90, 2.08),
        (0.88, 0.58, 0.42, 1.38, 1.20, 0.86, 2.68),
        (-0.82, -0.16, 0.50, 1.04, 0.94, 0.78, 1.86),
        (0.92, -0.08, 0.52, 0.98, 0.90, 0.74, 2.98),
    ]):
        bm_p = bmesh.new()
        bmesh.ops.create_icosphere(bm_p, subdivisions=1, radius=1.0)
        rng_p = random.Random(500 + idx * 23)
        for v in bm_p.verts:
            jit = rng_p.uniform(0.84, 1.16)
            v.co.x *= px * jit
            v.co.y *= py * jit
            v.co.z *= pz * (jit * 0.94 if v.co.z < 0 else jit * 1.06)
        bmesh.ops.rotate(bm_p, matrix=Euler((0.18 * (idx % 3 - 1), 0.14 * ((idx + 1) % 3 - 1), rz), "XYZ").to_matrix(), verts=bm_p.verts)
        bmesh.ops.translate(bm_p, vec=(bx + ox, by + oy, bz + oz), verts=bm_p.verts)
        make_mesh_obj(f"{name}_Steam_{idx}", bm_p, mat_steam if idx % 2 == 0 else mat_crest, col)


def add_mesa_islet(name, pos, rad, mat_terra, mat_buttress, mat_cap, mat_iron, mat_brass, mat_magma, col, seed=1):
    """Distinct stepped/beveled canyon mesa satellite islets with varied silhouettes and foundry props."""
    x, y, z = pos
    if seed == 1:
        # Sculpted stepped ore-dock mesa with angled keel, overhang cap, gantry frame & ember beacon
        add_bevel_box(f"{name}_Core", (x, y, z - rad * 0.28), (rad * 2.05, rad * 1.48, rad * 0.62),
                      mat_terra, col, rot=(0, 0, 0.28), offset=0.45)
        add_prism(f"{name}_Keel", (x - rad * 0.22, y + rad * 0.1, z - rad * 1.38),
                  rad * 0.92, rad * 0.70, rad * 1.05, 7, mat_buttress, col, top_scale=1.45, rot_z=0.32)
        add_bevel_box(f"{name}_Overhang", (x + rad * 0.35, y - rad * 0.12, z - rad * 0.62),
                      (rad * 1.05, rad * 0.85, rad * 0.48), mat_terra, col, rot=(0, 0, -0.18), offset=0.28)
        add_bevel_box(f"{name}_Top", (x - 0.1, y, z + 0.18), (rad * 2.18, rad * 1.62, 0.48),
                      mat_cap, col, rot=(0, 0, 0.28), offset=0.22)
        add_bevel_box(f"{name}_HopperA", (x - 1.35, y - 0.2, z + 1.15), (1.42, 1.24, 1.55), mat_iron, col, rot=(0, 0, 0.22), offset=0.18)
        add_bevel_box(f"{name}_HopperB", (x + 0.75, y + 0.25, z + 0.90), (1.20, 1.02, 1.05), mat_brass, col, rot=(0, 0, -0.28), offset=0.14)
        add_beam_between(f"{name}_GantryL", (x - 1.4, y - 0.1, z + 1.7), (x - 0.2, y - 0.1, z + 3.85), 0.28, 0.28, mat_iron, col)
        add_beam_between(f"{name}_GantryArm", (x - 0.2, y - 0.1, z + 3.85), (x + 2.35, y - 0.2, z + 3.15), 0.26, 0.26, mat_brass, col)
        add_sphere(f"{name}_Beacon", (x + 2.35, y - 0.2, z + 2.95), (0.42, 0.42, 0.42), mat_magma, col, 8, 5)
    elif seed == 2:
        # Tall narrow spire mesa with single tall flared chimney & ember cap
        add_bevel_box(f"{name}_Core", (x, y, z - rad * 0.55), (rad * 1.35, rad * 1.25, rad * 1.15),
                      mat_terra, col, rot=(0, 0, -0.35), offset=0.45)
        add_bevel_box(f"{name}_Sub", (x + rad * 0.18, y - rad * 0.15, z - rad * 1.25),
                      (rad * 0.85, rad * 0.80, rad * 0.85), mat_buttress, col, rot=(0, 0, 0.4), offset=0.32)
        add_bevel_box(f"{name}_Top", (x, y, z + 0.22), (rad * 1.45, rad * 1.35, 0.48),
                      mat_cap, col, rot=(0, 0, -0.35), offset=0.22)
        add_prism(f"{name}_Chimney", (x, y, z + 0.45), 0.68, 0.68, 4.1, 8, mat_iron, col, top_scale=1.22)
        add_prism(f"{name}_Flare", (x, y, z + 4.45), 0.86, 0.86, 0.65, 8, mat_brass, col, top_scale=1.25)
        add_sphere(f"{name}_Glow", (x, y, z + 5.25), (0.62, 0.62, 0.42), mat_magma, col, 8, 5)
    elif seed == 3:
        # Low octagonal foundry beacon pad with glowing lantern pedestal
        add_prism(f"{name}_Core", (x, y, z - rad * 0.65), rad * 0.92, rad * 0.84, rad * 0.72, 8, mat_terra, col, top_scale=1.18)
        add_prism(f"{name}_Under", (x, y, z - rad * 1.05), rad * 0.56, rad * 0.52, rad * 0.50, 8, mat_buttress, col, top_scale=1.35)
        add_prism(f"{name}_Top", (x, y, z + 0.02), rad * 1.12, rad * 1.02, 0.44, 8, mat_cap, col, top_scale=0.96)
        add_prism(f"{name}_Ped", (x - 0.2, y, z + 0.44), 0.78, 0.78, 1.55, 8, mat_iron, col, top_scale=0.72)
        add_prism(f"{name}_Collar", (x - 0.2, y, z + 1.95), 0.68, 0.68, 0.36, 8, mat_brass, col, top_scale=1.15)
        add_sphere(f"{name}_Beacon", (x - 0.2, y, z + 2.75), (0.64, 0.64, 0.72), mat_magma, col, 8, 6)
    else:
        # Stepped double-tier bastion with angled crane/antenna mast + short vent
        add_bevel_box(f"{name}_Core", (x, y, z - rad * 0.42), (rad * 1.72, rad * 1.42, rad * 0.82),
                      mat_terra, col, rot=(0, 0, 0.55), offset=0.42)
        add_bevel_box(f"{name}_Tier2", (x - 0.4, y + 0.2, z + 0.32), (rad * 1.15, rad * 0.98, 0.95),
                      mat_buttress, col, rot=(0, 0, 0.55), offset=0.28)
        add_bevel_box(f"{name}_Top", (x - 0.4, y + 0.2, z + 0.95), (rad * 1.24, rad * 1.06, 0.38),
                      mat_cap, col, rot=(0, 0, 0.55), offset=0.18)
        add_beam_between(f"{name}_Mast", (x - 0.6, y + 0.2, z + 1.1), (x + 0.8, y - 0.2, z + 4.4), 0.38, 0.38, mat_brass, col)
        add_sphere(f"{name}_MastTip", (x + 0.8, y - 0.2, z + 4.55), (0.42, 0.42, 0.42), mat_magma, col, 8, 5)
        add_prism(f"{name}_Vent", (x + 1.1, y - 0.4, z + 0.1), 0.46, 0.46, 1.35, 8, mat_iron, col, top_scale=1.18)


def add_tier_gate(name, pos, rgb, yaw, mat_bronze_dark, col):
    """Heavy industrial foundry gate framed in dark bronze halo so T3_Blue, T4_Orange & T5_Gold pop sharply!"""
    mat_glow = make_emit_mat(f"{name}_Glow", rgb, strength=1.24)
    mat_outer = mat_bronze_dark  # Strong dark bronze trim halo separates Orange & Gold from terracotta!
    gx, gy, gz = pos
    rmat = Euler((0.0, 0.0, yaw), "XYZ").to_matrix()

    def wp(lx, ly, lz):
        return Vector((gx, gy, gz)) + rmat @ Vector((lx, ly, lz))

    for side in (-1.85, 1.85):
        # Thick dark-bronze outer column frame
        add_box(f"{name}_OuterP_{side:.1f}", wp(side, 0.0, 2.45), (1.18, 1.16, 4.9), mat_outer, col, (0, 0, yaw))
        # High-saturation color inset column facing hero camera
        add_box(f"{name}_InnerP_{side:.1f}", wp(side * 0.80, -0.35, 2.4), (0.58, 0.62, 4.3), mat_glow, col, (0, 0, yaw))

    # Chunky arched industrial lintel + bold color inner arch
    for s in range(7):
        ang = math.pi * (s + 0.5) / 7.0
        lx = -math.cos(ang) * 1.85
        lz = 4.55 + math.sin(ang) * 1.65
        add_box(f"{name}_OuterA_{s}", wp(lx, 0.0, lz), (1.15, 1.18, 0.92), mat_outer, col, (0.0, ang - math.pi * 0.5, yaw))
        lx_i = -math.cos(ang) * 1.38
        lz_i = 4.45 + math.sin(ang) * 1.25
        add_box(f"{name}_InnerA_{s}", wp(lx_i, -0.35, lz_i), (0.72, 0.58, 0.54), mat_glow, col, (0.0, ang - math.pi * 0.5, yaw))

    add_box(f"{name}_KeyHalo", wp(0.0, 0.0, 6.6), (1.55, 1.25, 1.25), mat_outer, col, (0, 0, yaw))
    add_box(f"{name}_KeyGlow", wp(0.0, -0.45, 6.6), (0.98, 0.56, 0.82), mat_glow, col, (0, 0, yaw))


def add_cannon(name, pos, yaw, pitch, mat_iron, mat_brass, col):
    x, y, z = pos
    add_prism(f"{name}_Base", (x, y, z - 0.55), 1.12, 1.12, 0.78, 8, mat_iron, col, top_scale=0.86)
    add_sphere(f"{name}_Turret", (x, y, z + 0.35), (0.88, 0.88, 0.68), mat_iron, col, 8, 5)
    fwd = Vector((math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch)))
    p0 = Vector((x, y, z + 0.55))
    p1 = p0 + fwd * 2.65
    add_beam_between(f"{name}_Barrel", p0, p1, 0.64, 0.64, mat_iron, col)
    add_beam_between(f"{name}_Muzzle", p1 - fwd * 0.25, p1 + fwd * 0.25, 0.90, 0.90, mat_brass, col)


def add_arc_tracers(name, start, end, peak_boost, count, mat_bead, col, radius=0.46, lateral_bow=(0.0, 0.0), end_frac=0.76):
    """Bold dotted parabolic arc tracers spaced uniformly by arc length with gentle portal taper."""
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
        r = radius * (1.0 - 0.34 * max(0.0, (frac - 0.5) / 0.5))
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

    # Warm painted volcanic terracotta + basalt iron + gilded brass palette
    m_terra = make_cel_mat("Terracotta", (172, 78, 48), emit_fill=0.46)
    m_terra_dk = make_cel_mat("TerracottaDark", (126, 52, 34), emit_fill=0.44)
    m_sand = make_cel_mat("SandstoneCap", (214, 168, 118), emit_fill=0.50)
    m_deck = make_cel_mat("ViaductDeck", (226, 194, 148), emit_fill=0.54)
    m_iron = make_cel_mat("DarkIron", (42, 36, 40), emit_fill=0.42)
    m_bronze_dk = make_cel_mat("DarkBronzeHalo", (58, 36, 28), emit_fill=0.42)
    m_brass = make_cel_mat("GildedBrass", (226, 174, 54), emit_fill=0.54)
    m_brass_em = make_emit_mat("BrassEmit", (250, 218, 86), strength=1.18)
    m_magma = make_emit_mat("Magma", (255, 118, 22), strength=1.22)
    m_magma_cr = make_emit_mat("MagmaCrest", (255, 192, 72), strength=1.16)
    m_steam = make_cel_mat("Steam", (236, 216, 196), emit_fill=0.68)
    m_cool_w = make_emit_mat("CoolingWater", (56, 206, 228), strength=1.08)
    m_cool_m = make_cel_mat("CoolingMist", (206, 236, 242), emit_fill=0.66)
    m_verdigris = make_cel_mat("VerdigrisDome", (46, 152, 142), emit_fill=0.48)
    m_ame_deep = make_cel_mat("AmethystDeep", (88, 44, 156), emit_fill=0.46)
    m_ame_mid = make_cel_mat("AmethystMid", (134, 76, 204), emit_fill=0.50)
    m_tracer = make_emit_mat("TracerGoldWhite", (255, 244, 168), strength=1.30)
    m_beam = make_fade_beam_mat("FoundryBeam", (255, 228, 128), strength=1.22)

    # ===== STAGE: EARLY =====
    # Heavy stepped brutalist canyon mesa underside (beveled basalt slabs + glowing lava seams + buttress ribs)
    add_bevel_box("MesaUnder0", (0.0, -1.5, -5.2), (34.0, 24.0, 7.2), m_terra_dk, c_early, rot=(0, 0, 0.04), offset=1.1)
    add_bevel_box("MesaUnder1", (0.0, -0.5, -10.0), (20.0, 14.0, 4.4), m_iron, c_early, rot=(0, 0, -0.05), offset=0.85)
    add_bevel_box("MesaUnder2", (0.0, -0.2, -12.6), (11.5, 8.8, 2.2), m_terra_dk, c_early, rot=(0, 0, 0.02), offset=0.55)
    add_box("LavaSeam0", (-5.5, -13.6, -4.4), (10.2, 0.65, 0.95), m_magma, c_early)
    add_box("LavaSeam1", (6.0, -13.5, -5.0), (8.6, 0.65, 0.95), m_magma, c_early)
    add_bevel_box("UnderColL", (-13.0, -4.0, -8.0), (4.6, 4.6, 8.8), m_iron, c_early, offset=0.45)
    add_bevel_box("UnderColR", (13.0, -3.5, -8.4), (4.8, 4.8, 9.2), m_iron, c_early, offset=0.45)

    # Stepped angular red-ochre canyon mesa blocks
    add_mesa_block("Mesa0", (0.0, -3.0, -0.2), (46.0, 32.0, 3.2), m_terra, m_sand, m_terra_dk, c_early, rot_z=0.03)
    # Carved vertical canyon buttresses & recessed fissures breaking up Mesa0 straight front wall
    for bi, bx_off in enumerate((-17.5, -10.8, -4.6, 4.8, 10.6, 17.6)):
        by_off = -19.0 + bx_off * 0.03
        add_box(f"Mesa0FrontBut_{bi}", (bx_off, by_off, -0.35), (2.45, 1.45, 3.55), m_terra_dk, c_early, rot=(0.08, 0.0, 0.03))
        add_box(f"Mesa0FrontCap_{bi}", (bx_off, by_off - 0.15, 1.55), (2.72, 1.68, 0.42), m_sand, c_early, rot=(0.0, 0.0, 0.03))
        if bi < 5:
            fx_mid = bx_off + 3.0 if bi != 2 else 0.0
            add_box(f"Mesa0Fissure_{bi}", (fx_mid, -19.15 + fx_mid * 0.03, -0.45), (0.72, 0.65, 2.75), m_iron, c_early, rot=(0.0, 0.0, 0.03))
    add_mesa_block("Mesa1", (-1.8, -0.8, 3.4), (36.0, 25.0, 3.8), m_terra, m_sand, m_terra_dk, c_early, rot_z=-0.04)
    add_mesa_block("Mesa2", (1.2, 1.4, 7.2), (28.0, 20.0, 3.8), m_terra_dk, m_sand, m_iron, c_early, rot_z=0.05)
    add_mesa_block("Mesa3", (-0.8, 3.8, 11.0), (21.5, 16.5, 3.6), m_terra, m_sand, m_terra_dk, c_early, rot_z=-0.03)
    add_mesa_block("Mesa4", (0.4, 6.8, 14.8), (16.2, 13.0, 3.8), m_terra_dk, m_sand, m_iron, c_early, rot_z=0.02)
    add_mesa_block("Mesa5", (0.0, 9.8, 19.2), (11.6, 9.8, 4.6), m_iron, m_brass, m_terra_dk, c_early, rot_z=0.0)

    # CloningBay riveted foundry glass dome at (0, -14.2, 0) — recessed cleanly behind Mesa0 front wall (no dark triangle!)
    add_prism("CloningPlinth", (CLONING_BAY[0], CLONING_BAY[1] + 0.55, CLONING_BAY[2] + 0.85),
              5.3, 4.15, 0.95, 8, m_iron, c_early, top_scale=0.94)
    add_dome("CloningDome", (CLONING_BAY[0], CLONING_BAY[1] + 0.35, CLONING_BAY[2] + 1.5),
             4.5, 3.9, 3.9, m_verdigris, c_early, segs=14, rings=7)
    for i in range(6):
        a = math.pi * (i / 5.0) - math.pi * 0.5
        add_torus(f"CloningRib_{i}", (CLONING_BAY[0], CLONING_BAY[1] + 0.35, CLONING_BAY[2] + 1.5),
                  4.55, 0.20, m_iron, c_early, rot=(math.pi * 0.5, 0.0, a), major_seg=18, minor_seg=6)

    # T1_Green gate + grounded lower starting viaduct ONLY (NO crane arm!)
    add_tier_gate(*TIER_GATES[0], m_bronze_dk, c_early)
    for i in range(3):
        add_stepped_viaduct_span(f"EarlyViaduct_{i}", SPIRAL_PATH[i], SPIRAL_PATH[i + 1],
                                 2.9, m_deck, m_iron, m_terra_dk, c_early, pier_drop=2.4)

    # ===== STAGE: MID =====
    # Recessed stone/iron sluice channels framing MagmaSpill (left) and CoolSpill (right) over Mesa0 outer edge
    add_box("MagmaSluiceFloor", (-16.6, -15.2, 4.45), (3.1, 6.2, 0.48), m_iron, c_mid, rot=(0.08, 0.0, -0.52))
    add_box("MagmaSluiceWallL", (-18.1, -14.8, 4.95), (0.62, 6.4, 1.15), m_terra_dk, c_mid, rot=(0.0, 0.0, -0.52))
    add_box("MagmaSluiceWallR", (-15.1, -15.6, 4.95), (0.62, 6.4, 1.15), m_terra_dk, c_mid, rot=(0.0, 0.0, -0.52))
    add_box("MagmaSluiceCollar", (-17.2, -16.2, 4.85), (3.4, 0.55, 0.95), m_brass, c_mid, rot=(0.0, 0.0, -0.52))
    add_curved_spillway("MagmaSpill", (-17.5, -16.5, 4.65), 11.2, (-0.52, -0.85), 2.30, m_magma, m_magma_cr, m_steam, c_mid)

    add_box("CoolSluiceFloor", (14.4, -15.4, 4.30), (3.4, 6.2, 0.48), m_iron, c_mid, rot=(0.08, 0.0, 0.46))
    add_box("CoolNotchWallL", (12.6, -15.0, 4.80), (0.72, 6.4, 1.25), m_terra_dk, c_mid, rot=(0.0, 0.0, 0.46))
    add_box("CoolNotchWallR", (16.1, -15.6, 4.80), (0.72, 6.4, 1.25), m_terra_dk, c_mid, rot=(0.0, 0.0, 0.46))
    add_box("CoolSluiceCollar", (14.9, -16.4, 4.72), (3.8, 0.55, 1.10), m_brass, c_mid, rot=(0.0, 0.0, 0.46))
    add_curved_spillway("CoolSpill", (15.1, -16.7, 4.50), 10.9, (0.46, -0.89), 2.75, m_cool_w, m_steam, m_cool_m, c_mid)

    # AmethystVault (-20, -8, 2) inside basalt bunker
    ax, ay, az = AMETHYST_VAULT
    add_box("AmethystBunker", (ax, ay, az), (9.2, 8.2, 3.0), m_iron, c_mid)
    for i, (ox, oy, h, r, tilt, mat) in enumerate([
        (0.0, 0.0, 6.2, 1.35, (0.06, 0.04, 0.2), m_ame_mid),
        (-1.6, -0.6, 4.6, 1.05, (0.14, -0.22, 0.6), m_ame_deep),
        (1.6, -0.4, 4.4, 1.0, (-0.12, 0.24, -0.4), m_ame_deep),
        (-0.8, 1.2, 5.0, 1.1, (-0.18, -0.1, 0.9), m_ame_mid),
    ]):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=r, radius2=0.14, depth=h)
        bmesh.ops.rotate(bm, matrix=Euler(tilt, "XYZ").to_matrix(), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(ax + ox, ay + oy, az + 1.4 + h * 0.5), verts=bm.verts)
        make_mesh_obj(f"AmethystCrystal_{i}", bm, mat, c_mid)

    # BioFoundry (19, -8, 1.6) — verdigris boiler dome + brass chimney
    bx, by, bz = BIO_FOUNDRY
    add_prism("BioBase", (bx, by, bz - 1.2), 5.0, 4.6, 2.8, 8, m_iron, c_mid, top_scale=0.94)
    add_dome("BioDome", (bx, by, bz + 1.6), 4.0, 3.8, 3.3, m_verdigris, c_mid, segs=14, rings=7)
    add_prism("BioStack", (bx + 2.2, by + 1.0, bz + 2.4), 0.72, 0.72, 4.2, 8, m_brass, c_mid, top_scale=1.28)

    # RightLandingPad (27.4, -17.4, 1.6) with solid steel-truss bridge clearly separated from BioFoundry
    lx, ly, lz = RIGHT_LANDING_PAD
    add_prism("LandingBase", (lx, ly, lz - 1.4), 4.6, 4.2, 1.8, 8, m_iron, c_mid, top_scale=0.95)
    add_torus("LandingRing", (lx, ly, lz + 0.52), 3.15, 0.28, m_brass, c_mid, major_seg=8, minor_seg=6)
    add_steel_truss_bridge("LandingBridge", (21.6, -13.4, 1.95), (lx - 1.6, ly + 1.4, lz + 0.3),
                           2.6, m_deck, m_iron, m_brass, c_mid, pier_drop=2.6)

    # T2_Cyan & BOLD royal-blue T3_Blue gates + mid stepped spiral viaduct
    add_tier_gate(*TIER_GATES[1], m_bronze_dk, c_mid)
    add_tier_gate(*TIER_GATES[2], m_bronze_dk, c_mid)
    for i in range(3, 9):
        add_stepped_viaduct_span(f"MidViaduct_{i}", SPIRAL_PATH[i], SPIRAL_PATH[i + 1],
                                 2.9, m_deck, m_iron, m_terra_dk, c_mid, pier_drop=3.2)

    # Stepped/beveled canyon mesa satellite islets (varied silhouettes & foundry props)
    for i, (ix, iy, iz, ir) in enumerate(SATELLITE_ISLETS):
        add_mesa_islet(f"Islet_{i}", (ix, iy, iz), ir, m_terra, m_terra_dk, m_sand, m_iron, m_brass, m_magma, c_mid, seed=i + 1)

    # ===== STAGE: LATE =====
    for i in range(9, len(SPIRAL_PATH) - 1):
        add_stepped_viaduct_span(f"LateViaduct_{i}", SPIRAL_PATH[i], SPIRAL_PATH[i + 1],
                                 2.8, m_deck, m_iron, m_terra_dk, c_late, pier_drop=3.4)

    # CentralCrater molten caldera forge rings & 4 iron smelter pylons
    cx, cy, cz = CENTRAL_CRATER
    add_prism("CraterMagma", (cx, cy, cz + 0.8), CRATER_R * 0.72, CRATER_R * 0.65, 0.44, 12, m_magma, c_late)
    for ri, rz in enumerate(CRATER_RING_ZS):
        add_torus(f"CraterRing_{ri}", (cx, cy, rz), CRATER_R * (0.98 - ri * 0.14), 0.34,
                  m_brass if ri == 1 else m_iron, c_late)
    for pi, (px, py, pz) in enumerate(CRATER_PYLONS):
        add_prism(f"CraterSmelter_{pi}", (px, py, pz - 2.6), 0.82, 0.82, 3.8, 8, m_iron, c_late, top_scale=1.18)
        add_sphere(f"CraterGlow_{pi}", (px, py, pz + 1.4), (0.62, 0.62, 0.56), m_magma, c_late, 8, 5)

    # WindArmory (-19.2, 3.8, 13.8) — blocky forge tower + broad forged-gold angled fan blades
    wx, wy, wz = WIND_ARMORY
    add_bevel_box("WindKeel0", (wx + 0.4, wy, wz - 4.7), (7.2, 6.8, 2.8), m_terra, c_late, offset=0.50)
    add_bevel_box("WindKeel1", (wx + 1.0, wy - 0.1, wz - 7.1), (5.4, 5.2, 2.8), m_terra_dk, c_late, offset=0.45)
    add_bevel_box("WindKeel2", (wx + 1.6, wy - 0.2, wz - 9.4), (3.8, 3.8, 2.8), m_terra, c_late, offset=0.40)
    add_box("WindCliffBridge", (wx + 6.4, wy - 0.2, wz - 1.0), (5.8, 2.8, 0.95), m_iron, c_late)
    add_beam_between("WindStrut0", (wx + 2.2, wy - 1.4, wz - 6.8), (wx + 9.2, wy - 1.2, wz - 2.0), 0.72, 0.72, m_brass, c_late)
    add_beam_between("WindStrut1", (wx + 2.2, wy + 1.2, wz - 6.8), (wx + 9.2, wy + 1.0, wz - 2.0), 0.72, 0.72, m_iron, c_late)
    add_bevel_box("WindBase", (wx, wy, wz - 1.8), (8.6, 8.0, 3.8), m_terra_dk, c_late, offset=0.55)
    add_prism("WindTower", (wx, wy, wz), 2.8, 2.8, 7.6, 8, m_iron, c_late, top_scale=0.68)
    add_prism("WindCap", (wx, wy, wz + 7.55), 3.05, 3.05, 1.4, 8, m_brass, c_late, top_scale=0.25)
    hub = Vector((wx + 0.15, wy - 2.8, wz + 5.75))
    add_beam_between("WindAxle", (wx, wy - 0.8, wz + 5.75), hub, 0.78, 0.78, m_iron, c_late)
    # Brass hub collar properly oriented in bmesh (zero double-transform!)
    add_prism_oriented("WindHubCollar", (hub.x, hub.y + 0.18, hub.z), 1.38, 1.38, 0.68, 12,
                       (math.pi * 0.5, 0.0, 0.0), m_brass, c_late, top_scale=0.88)
    add_sphere("WindHub", hub + Vector((0.0, -0.35, 0.0)), (0.72, 0.52, 0.72), m_brass_em, c_late, 10, 6)
    for i in range(4):
        ang = i * (math.pi * 0.5) + 0.35
        dir_r = Vector((math.cos(ang), 0.0, math.sin(ang)))
        dir_t = Vector((-math.sin(ang), 0.0, math.cos(ang)))
        spoke_end = hub + dir_r * 6.85
        add_beam_between(f"WindSpoke_{i}", hub, spoke_end, 0.28, 0.28, m_iron, c_late)
        # Tapered, pitched sail-blade (narrow at hub, flared toward tip)
        p_in = hub + dir_r * 1.35 + Vector((0.0, -0.32, 0.0))
        p_out = hub + dir_r * 6.75 + Vector((0.0, -0.58, 0.0))
        w_in, w_out = 0.62, 1.95
        pitch_v = Vector((0.0, -0.26, 0.0))
        bm_s = bmesh.new()
        v0 = bm_s.verts.new(p_in - dir_t * (w_in * 0.25))
        v1 = bm_s.verts.new(p_in + dir_t * (w_in * 0.75) + pitch_v)
        v2 = bm_s.verts.new(p_out + dir_t * (w_out * 0.85) + pitch_v * 1.45)
        v3 = bm_s.verts.new(p_out - dir_t * (w_out * 0.15))
        f_top = bm_s.faces.new((v0, v1, v2, v3))
        bmesh.ops.solidify(bm_s, geom=[f_top], thickness=0.14)
        make_mesh_obj(f"WindBlade_{i}", bm_s, m_brass, c_late)
        # Thin trailing-edge dark terracotta trim rib
        add_beam_between(f"WindBladeTip_{i}", p_out - dir_t * (w_out * 0.15),
                         p_out + dir_t * (w_out * 0.85) + pitch_v * 1.45, 0.18, 0.20, m_terra_dk, c_late)

    # ObsidianFortress (13.2, 8.2, 15.8) — brutalist dark-iron foundry bastion with glowing furnace doorway & brass trim
    fx, fy, fz = OBSIDIAN_FORTRESS
    add_box("FortPlinth", (fx, fy, fz - 0.8), (7.6, 6.2, 2.2), m_terra_dk, c_late)
    add_box("FortKeep", (fx, fy, fz + 2.8), (6.8, 5.6, 5.8), m_iron, c_late)
    add_box("FortBand", (fx, fy, fz + 4.45), (7.15, 5.95, 0.68), m_brass, c_late)
    add_box("FortBandLow", (fx, fy, fz + 0.52), (7.10, 5.90, 0.42), m_brass, c_late)
    # Recessed glowing amber furnace/foundry doorway + vertical grate bars
    add_box("FortDoorFrame", (fx, fy - 2.84, fz + 2.15), (3.15, 0.48, 3.25), m_brass, c_late)
    add_box("FortDoorGlow", (fx, fy - 2.94, fz + 2.02), (2.25, 0.28, 2.55), m_magma, c_late)
    add_box("FortDoorCore", (fx, fy - 3.00, fz + 1.85), (1.75, 0.16, 1.85), m_magma_cr, c_late)
    for gi, gx_off in enumerate((-0.62, 0.0, 0.62)):
        add_box(f"FortGrate_{gi}", (fx + gx_off, fy - 3.12, fz + 2.02), (0.20, 0.18, 2.62), m_iron, c_late)
    # Upper ember foundry crest slit above trim band
    add_box("FortCrestFrame", (fx, fy - 2.86, fz + 5.15), (1.85, 0.36, 0.72), m_brass, c_late)
    add_box("FortCrestGlow", (fx, fy - 2.96, fz + 5.15), (1.28, 0.18, 0.38), m_magma_cr, c_late)
    for ti, (ox, oy) in enumerate([(-3.2, -2.5), (3.2, -2.5), (-3.2, 2.5), (3.2, 2.5)]):
        add_box(f"FortTurret_{ti}", (fx + ox, fy + oy, fz + 3.4), (2.2, 2.2, 7.8), m_iron, c_late)
        add_box(f"FortTurretBand_{ti}", (fx + ox, fy + oy, fz + 5.2), (2.42, 2.42, 0.36), m_brass, c_late)
        add_prism(f"FortFlaredRoof_{ti}", (fx + ox, fy + oy, fz + 7.25), 1.45, 1.45, 1.85, 8, m_brass, c_late, top_scale=1.22)

    # VolcanicSpire shifted slightly left/back clear of cannon tracer arc — crafted stepped foundry landmark
    vx, vy, vz = VOLCANIC_SPIRE[0] - 1.5, VOLCANIC_SPIRE[1] + 0.8, VOLCANIC_SPIRE[2]
    add_bevel_box("SpireBase", (vx, vy, vz - 0.8), (6.4, 6.0, 3.0), m_terra_dk, c_late, offset=0.45)
    add_prism("SpireCollarLow", (vx, vy, vz + 0.6), 2.95, 2.95, 0.56, 10, m_brass, c_late, top_scale=0.92)
    add_prism("SpireStack", (vx, vy, vz + 1.05), 2.35, 2.35, 5.75, 10, m_iron, c_late, top_scale=0.66)
    add_prism("SpireCollarMid", (vx, vy, vz + 3.55), 2.28, 2.28, 0.50, 10, m_brass, c_late, top_scale=0.92)
    add_prism("SpireCollarHi", (vx, vy, vz + 5.80), 1.92, 1.92, 0.44, 10, m_terra_dk, c_late, top_scale=0.96)
    for vi in range(4):
        va = vi * (math.pi * 0.5) + 0.42
        vox, voy = math.cos(va) * 2.05, math.sin(va) * 2.05
        add_box(f"SpireVentFin_{vi}", (vx + vox, vy + voy, vz + 3.35), (0.90, 0.36, 4.1), m_iron, c_late, rot=(0.0, 0.0, va))
        add_box(f"SpireVentSlit_{vi}", (vx + vox * 1.06, vy + voy * 1.06, vz + 4.55), (0.32, 0.24, 1.45), m_magma, c_late, rot=(0.0, 0.0, va))
    add_prism("SpireFlare", (vx, vy, vz + 6.7), 1.82, 1.82, 1.65, 10, m_brass, c_late, top_scale=1.42)
    add_sphere("SpireMagma", (vx, vy, vz + 8.6), (1.6, 1.6, 0.68), m_magma, c_late, 10, 6)

    # Solid cantilevered terracotta-and-iron artillery deck with visible angled underside support struts!
    add_box("CannonDeck", (21.6, -2.2, 9.5), (12.4, 7.6, 1.75), m_terra_dk, c_late, rot=(0.0, 0.0, -0.45))
    add_box("CannonDeckTrim", (21.6, -2.2, 10.42), (12.8, 8.0, 0.42), m_iron, c_late, rot=(0.0, 0.0, -0.45))
    add_beam_between("CannonButtress0", (13.6, 0.2, 3.6), (22.6, -1.2, 9.3), 2.0, 1.8, m_iron, c_late)
    add_beam_between("CannonButtress1", (16.2, -3.5, 3.2), (25.8, -4.6, 9.1), 1.9, 1.6, m_iron, c_late)
    add_beam_between("CannonStrutFrontA", (15.2, -6.2, 3.8), (19.6, -4.8, 8.85), 0.72, 0.72, m_brass, c_late)
    add_beam_between("CannonStrutFrontB", (17.8, -6.8, 3.5), (23.2, -5.6, 8.85), 0.72, 0.72, m_iron, c_late)
    add_beam_between("CannonStrutFrontC", (19.6, -6.2, 3.6), (26.4, -5.8, 8.85), 0.68, 0.68, m_brass, c_late)

    # Supporting iron turret pedestals under raised upper cannons so they visibly flank ObsidianFortress
    add_prism("Cannon0Pedestal", (CANNON_POSITIONS[0][0], CANNON_POSITIONS[0][1], CANNON_POSITIONS[0][2] - 4.2),
              1.65, 1.65, 3.8, 8, m_iron, c_late, top_scale=0.88)
    add_prism("Cannon1Pedestal", (CANNON_POSITIONS[1][0], CANNON_POSITIONS[1][1], CANNON_POSITIONS[1][2] - 4.2),
              1.65, 1.65, 3.8, 8, m_iron, c_late, top_scale=0.88)
    add_cannon("Cannon0", CANNON_POSITIONS[0], 0.32, 0.42, m_iron, m_brass, c_late)
    add_cannon("Cannon1", CANNON_POSITIONS[1], 0.28, 0.44, m_iron, m_brass, c_late)
    add_cannon("Cannon2", CANNON_POSITIONS[2], 1.15, 0.62, m_iron, m_brass, c_late)
    add_cannon("Cannon3", CANNON_POSITIONS[3], 1.24, 0.64, m_iron, m_brass, c_late)

    # T4_Orange & T5_Gold with heavy dark bronze trim halos
    add_tier_gate(*TIER_GATES[3], m_bronze_dk, c_late)
    add_tier_gate(*TIER_GATES[4], m_bronze_dk, c_late)

    # ===== STAGE: ASCENDED =====
    sx, sy, sz = SUMMIT_ASTROLABE
    add_prism("AstroDais", (sx, sy, sz - 0.6), 4.2, 4.0, 1.2, 8, m_iron, c_asc, top_scale=0.90)
    add_torus("AstroRing0", (sx, sy, sz + 4.4), 3.4, 0.34, m_brass, c_asc, rot=(1.15, 0.25, 0.0))
    add_torus("AstroRing1", (sx, sy, sz + 4.4), 2.5, 0.28, m_brass_em, c_asc, rot=(0.45, 1.18, 0.35))
    add_sphere("AstroCore", (sx, sy, sz + 4.4), (0.94, 0.94, 0.94), m_brass_em, c_asc, 10, 6)
    c_beam = get_or_make_col("Stage_Ascended_Beam")
    add_prism("SummitBeam", (sx, sy, sz + 4.8), 0.72, 0.72, 8.6, 8, m_beam, c_beam, top_scale=0.08)
    add_prism("SummitBeamTip", (sx, sy, sz + 4.8), 0.38, 0.38, 10.2, 8, m_beam, c_beam, top_scale=0.04)

    # Grounded SkyPortal + SkyMazeTower + SOLID continuous steel-truss viaduct bridge!
    px, py, pz = SKY_PORTAL
    add_box("SkyPortalPlinth", (px, py, pz - 3.6), (5.0, 3.8, 1.85), m_iron, c_asc)
    add_beam_between("SkyPortalLegL", (px - 1.4, py, pz - 3.0), (px - 1.2, py, pz - 1.8), 0.78, 0.78, m_brass, c_asc)
    add_beam_between("SkyPortalLegR", (px + 1.4, py, pz - 3.0), (px + 1.2, py, pz - 1.8), 0.78, 0.78, m_brass, c_asc)
    add_torus("SkyPortalFrame", (px, py, pz), 2.95, 0.48, m_iron, c_asc, rot=(math.pi * 0.5, 0.0, -0.35), major_seg=8)
    add_prism_oriented("SkyPortalDisc", (px, py, pz), 2.45, 2.45, 0.32, 8,
                       (math.pi * 0.5, 0.0, -0.35), m_brass_em, c_asc)

    mx, my, mz = SKY_MAZE_TOWER
    # Shift flared smokestack further outward (+X/+Y) so cannon tracer arc reads cleanly
    stack_x, stack_y = mx + 3.1, my + 2.0
    add_bevel_box("MazeMesa", (mx + 1.3, my + 1.0, mz - 1.6), (12.0, 10.0, 4.2), m_terra_dk, c_asc, offset=0.85)
    add_bevel_box("MazeMesaSub", (mx + 1.1, my + 0.9, mz - 4.4), (8.0, 6.8, 2.8), m_iron, c_asc, offset=0.75)
    add_bevel_box("MazeCap", (mx + 1.3, my + 1.0, mz + 0.55), (12.6, 10.6, 0.68), m_sand, c_asc, offset=0.26)
    add_prism("MazeTowerPlinth", (stack_x, stack_y, mz + 0.45), 3.30, 3.30, 0.90, 8, m_iron, c_asc, top_scale=0.92)
    add_prism("MazeTowerBody", (stack_x, stack_y, mz + 0.8), 2.85, 2.85, 7.6, 8, m_terra, c_asc, top_scale=0.80)
    add_prism("MazeCollarLow", (stack_x, stack_y, mz + 1.45), 3.08, 3.08, 0.42, 8, m_brass, c_asc, top_scale=0.96)
    add_prism("MazeCollarMid", (stack_x, stack_y, mz + 4.75), 2.74, 2.74, 0.42, 8, m_iron, c_asc, top_scale=0.96)
    add_prism("MazeCollarTop", (stack_x, stack_y, mz + 7.95), 2.58, 2.58, 0.46, 8, m_brass, c_asc, top_scale=1.06)
    for ri in range(4):
        ra = ri * (math.pi * 0.5) + 0.35
        rc, rs = math.cos(ra), math.sin(ra)
        add_box(f"MazeRib_{ri}", (stack_x + rc * 2.54, stack_y + rs * 2.54, mz + 4.45),
                (0.72, 0.52, 6.6), m_iron, c_asc, rot=(0.0, 0.0, ra))
        wa = ra + math.pi * 0.25
        wc, ws = math.cos(wa), math.sin(wa)
        add_box(f"MazeWindow_{ri}", (stack_x + wc * 2.40, stack_y + ws * 2.40, mz + 5.55),
                (0.30, 0.48, 2.25), m_magma_cr, c_asc, rot=(0.0, 0.0, wa))
    for si in range(9):
        t0, t1 = si / 9.0, (si + 1) / 9.0
        a0, a1 = -1.6 + t0 * 5.2, -1.6 + t1 * 5.2
        r0, r1 = 2.86 - 0.54 * t0, 2.86 - 0.54 * t1
        p0 = (stack_x + math.cos(a0) * r0, stack_y + math.sin(a0) * r0, mz + 1.65 + t0 * 6.0)
        p1 = (stack_x + math.cos(a1) * r1, stack_y + math.sin(a1) * r1, mz + 1.65 + t1 * 6.0)
        add_beam_between(f"MazeSpiral_{si}", p0, p1, 0.22, 0.22, m_brass_em, c_asc)
    add_prism("MazeCrownBase", (stack_x, stack_y, mz + 8.35), 2.75, 2.75, 0.72, 8, m_brass, c_asc, top_scale=1.08)
    for ci in range(8):
        ca = ci * (math.pi * 0.25)
        add_box(f"MazeMerlon_{ci}", (stack_x + math.cos(ca) * 2.55, stack_y + math.sin(ca) * 2.55, mz + 9.40),
                (0.76, 0.56, 0.85), m_brass, c_asc, rot=(0.0, 0.0, ca))
    add_prism("MazeCrownTier", (stack_x, stack_y, mz + 9.05), 1.92, 1.92, 1.15, 8, m_iron, c_asc, top_scale=0.86)
    add_prism("MazeCrownCap", (stack_x, stack_y, mz + 10.18), 2.08, 2.08, 0.42, 8, m_brass, c_asc, top_scale=0.72)
    add_prism("MazeSpire", (stack_x, stack_y, mz + 10.55), 0.78, 0.78, 2.35, 8, m_brass_em, c_asc, top_scale=0.10)

    # SOLID continuous steel-truss viaduct bridge connecting sky_portal plinth DIRECTLY into sky_maze_tower!
    add_steel_truss_bridge("SkyPortalBridge", (px + 1.2, py + 0.5, pz - 3.1), (mx - 2.2, my - 1.4, mz + 0.6),
                           3.3, m_deck, m_iron, m_brass, c_asc, pier_drop=3.4)

    # Bold bright gold-white dotted cannon arc tracers sweeping gracefully toward SkyPortal (Arc2/Arc3 clear of disc & bracket)
    cannon_aims = [(0.32, 0.42), (0.28, 0.44), (1.15, 0.62), (1.24, 0.64)]
    muzzles = []
    for (cx_, cy_, cz_), (cyaw, cpitch) in zip(CANNON_POSITIONS, cannon_aims):
        fwd_c = Vector((math.cos(cyaw) * math.cos(cpitch), math.sin(cyaw) * math.cos(cpitch), math.sin(cpitch)))
        muzzles.append(Vector((cx_, cy_, cz_ + 0.55)) + fwd_c * 2.85)
    add_arc_tracers("Arc0", muzzles[0], (px - 2.15, py - 0.45, pz + 1.35), 6.0, 9, m_tracer, c_asc, radius=0.47)
    add_arc_tracers("Arc1", muzzles[1], (px - 1.45, py - 0.15, pz + 0.48), 4.2, 8, m_tracer, c_asc, radius=0.45)
    add_arc_tracers("Arc2", muzzles[2], (px - 5.20, py - 3.20, pz - 4.20), 4.2, 6, m_tracer, c_asc, radius=0.47, lateral_bow=(0.8, -0.6), end_frac=0.58)
    add_arc_tracers("Arc3", muzzles[3], (px - 4.00, py - 3.20, pz - 5.60), 4.6, 6, m_tracer, c_asc, radius=0.45, lateral_bow=(1.4, -1.0), end_frac=0.58)

    return {"early": c_early, "mid": c_mid, "late": c_late, "ascended": c_asc, "beam": c_beam}


def set_stage_visibility(cols, stage_name):
    cutoff = STAGE_ORDER[stage_name]
    for st, col in cols.items():
        show = STAGE_ORDER.get(st, STAGE_ORDER["ascended"]) <= cutoff
        col.hide_render = not show
        col.hide_viewport = not show


def build_sky_foundry():
    """Luminous golden-hour apricot horizon (#F5B87A) fading up to cool slate zenith (#485B78) for downward hero rays."""
    world = bpy.data.worlds.new("SkyFoundry")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -0.34
    mr.inputs["From Max"].default_value = 0.00
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = srgb_to_linear((245 / 255, 184 / 255, 122 / 255))
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = srgb_to_linear((72 / 255, 91 / 255, 120 / 255))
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

    sun_data = bpy.data.lights.new("SunGolden", type="SUN")
    sun_data.energy = 2.6
    sun_data.color = (1.0, 0.90, 0.74)
    sun_data.angle = math.radians(2.0)
    sun_obj = bpy.data.objects.new("SunGolden", sun_data)
    sun_obj.rotation_euler = (math.radians(54), math.radians(-18), math.radians(-30))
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
    fs.crease_angle = math.radians(122)
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("InkStyle")
    ls.linestyle.color = (0.09, 0.06, 0.05)
    ls.linestyle.thickness = freestyle_thickness


def add_camera(name, loc, target, lens=38.0, ortho=False, ortho_scale=88.0):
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


def render_to_png(scene, cam, w, h, path, samples=48, thickness=1.45):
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
    build_sky_foundry()
    scene = bpy.context.scene
    setup_lighting_and_render(scene, HERO_RENDER_W, HERO_RENDER_H, samples=48, freestyle_thickness=1.45)

    # Higher elevation pitch so mid-level spiral ramp sweeps cleanly across mesa face with beam headroom
    cam_hero = add_camera("CamHero", (3.5, -112.0, 44.5), (4.5, 1.5, 8.8), lens=36.5)
    cam_evo = add_camera("CamEvo", (3.6, -112.0, 44.5), (4.2, 1.5, 8.8), lens=42.5)
    cam_top = add_camera("CamTop", (3.0, 0.2, 100.0), (3.0, 0.2, 8.0), ortho=True, ortho_scale=104.0)

    if args.stage != "all":
        set_stage_visibility(cols, args.stage)
        png = os.path.join(TMP_DIR, f"stage_{args.stage}.png")
        render_to_png(scene, cam_hero, HERO_RENDER_W, HERO_RENDER_H, png, samples=48, thickness=1.45)
        im = Image.open(png).convert("RGB").resize((FINAL_W, FINAL_H), Image.Resampling.LANCZOS)
        save_jpeg_under_budget(im, os.path.join(OUT_DIR, f"option_c_{args.stage}.jpg"))
        return

    set_stage_visibility(cols, "ascended")
    hero_png = os.path.join(TMP_DIR, "hero.png")
    render_to_png(scene, cam_hero, HERO_RENDER_W, HERO_RENDER_H, hero_png, samples=48, thickness=1.45)

    top_png = os.path.join(TMP_DIR, "top.png")
    render_to_png(scene, cam_top, TOP_RENDER_W, TOP_RENDER_H, top_png, samples=24, thickness=1.15)

    hero_im = Image.open(hero_png).convert("RGB").resize((FINAL_W, FINAL_H), Image.Resampling.LANCZOS)
    in_w, in_h = 152, 86
    top_im = Image.open(top_png).convert("RGB").resize((in_w, in_h), Image.Resampling.LANCZOS)

    draw_h = ImageDraw.Draw(hero_im)
    ix, iy = 10, 10
    draw_h.rectangle([ix - 2, iy - 2, ix + in_w + 1, iy + in_h + 1], fill=(28, 22, 22))
    hero_im.paste(top_im, (ix, iy))
    font_sm = get_font(9)
    draw_h.rectangle([ix + 3, iy + 3, ix + 60, iy + 16], fill=(34, 24, 24))
    draw_h.text((ix + 6, iy + 4), "TOP VIEW", fill=(252, 242, 228), font=font_sm)
    save_jpeg_under_budget(hero_im, os.path.join(OUT_DIR, "option_c_hero.jpg"))

    panel_imgs = []
    for st in STAGES:
        set_stage_visibility(cols, st)
        spng = os.path.join(TMP_DIR, f"evo_{st}.png")
        render_to_png(scene, cam_evo, EVO_RENDER_W, EVO_RENDER_H, spng, samples=24, thickness=1.15)
        pim = Image.open(spng).convert("RGB").resize((316, 177), Image.Resampling.LANCZOS)
        pdraw = ImageDraw.Draw(pim)
        label = st.upper()
        font_b = get_font(11)
        tw = int(pdraw.textlength(label, font=font_b))
        pdraw.rectangle([6, 6, 6 + tw + 12, 24], fill=(38, 28, 28))
        pdraw.text((12, 8), label, fill=(254, 244, 232), font=font_b)
        panel_imgs.append(pim)

    sheet = Image.new("RGB", (FINAL_W, FINAL_H), (28, 22, 22))
    for pim, (px, py) in zip(panel_imgs, [(2, 2), (322, 2), (2, 181), (322, 181)]):
        sheet.paste(pim, (px, py))
    save_jpeg_under_budget(sheet, os.path.join(OUT_DIR, "option_c_evolution.jpg"))


if __name__ == "__main__":
    main()
