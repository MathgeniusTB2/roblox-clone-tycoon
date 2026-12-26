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
