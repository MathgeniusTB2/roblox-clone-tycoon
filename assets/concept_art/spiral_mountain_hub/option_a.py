"""Option A: Sunlit Solarpunk Citadel — Carved Floating Spiral Mountain Player Hub.

Round 2 Blender 3.4.1 Cycles CPU + Freestyle cel-shaded concept massing render.
Macro Silhouette: Broad asymmetric sunlit amphitheater terraced mountain carved into
warm limestone cliffs with emerald grass ledges, open Roman aqueduct arches supporting
the rising spiral viaduct, sculpted faceted cliff underside, cambered sail-clad
windmill blades, curved parabolic waterfalls with layered mist clouds, continuous
arched sky_portal -> sky_maze_tower bridge, and cantilevered lower-right cannon bastion.

Spatial Contract: locked coordinates from tools/mountain_swarm_r6/layout_spec.py
(embedded from specification; Z-up: -X Left, +X Right, -Y Front, +Y Rear).

CLI:
  /usr/bin/blender --background --python option_a.py -- [--stage {early,mid,late,ascended,all}]

Outputs (in assets/concept_art/spiral_mountain_hub/):
  - option_a_hero.jpg (640x360 progressive JPEG, <= 35,000 B, with 152x86 TOP VIEW inset)
  - option_a_evolution.jpg (640x360 progressive JPEG, <= 35,000 B, 2x2 EARLY/MID/LATE/ASCENDED grid)
"""

import argparse
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/working_dir/c_1db8d120e5f93922/assets/concept_art/spiral_mountain_hub"
TMP_DIR = "/tmp/qa_probes/spiral_a"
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
RIGHT_LANDING_PAD = (25.5, -16.2, 1.6)
WIND_ARMORY = (-20.4, 3.8, 14.2)
CENTRAL_CRATER = (0.0, 3.5, 11.5)
CRATER_FLOOR_Z = 4.8
CRATER_RIM_Z = 11.8
CRATER_R = 8.2
CRATER_RING_ZS = [12.5, 15.2, 17.9]
CRATER_PYLONS = [(-7.8, 1.8, 14.8), (7.8, 1.8, 14.8), (-7.8, 5.4, 14.8), (7.8, 5.4, 14.8)]
OBSIDIAN_FORTRESS = (13.2, 8.2, 15.8)
VOLCANIC_SPIRE = (18.8, 0.5, 10.6)
SUMMIT_ASTROLABE = (0.0, 11.5, 21.8)
SKY_PORTAL = (29.8, 12.2, 24.5)
SKY_MAZE_TOWER = (36.5, 17.5, 20.5)
SKY_MAZE_FLOOR_Z = 21.4

CANNON_POSITIONS = [
    (10.6, 8.2, 20.2),
    (15.8, 8.2, 20.2),
    (22.6, -1.2, 11.2),
    (26.2, -4.8, 10.6),
]

TIER_GATES = [
    ("T1_Green", (-11.8, -14.2, 1.8), (48, 204, 102), 0.35),
    ("T2_Cyan", (-10.4, -10.8, 5.8), (30, 210, 224), 0.72),
    ("T3_Blue", (9.2, -8.4, 9.4), (42, 112, 244), -0.35),
    ("T4_Orange", (-10.8, 1.2, 13.5), (248, 126, 26), 0.72),
    ("T5_Gold", (-8.4, 5.4, 19.6), (246, 214, 48), 0.42),
]

SPIRAL_PATH = [
    (-4.4, -14.8, 0.15),
    (-8.2, -15.0, 0.85),
    (-11.8, -14.2, 1.8),   # T1 Green
    (-14.0, -12.6, 3.8),
    (-10.4, -10.8, 5.8),   # T2 Cyan
    (-3.2, -12.0, 7.0),
    (3.8, -11.6, 8.2),
    (9.2, -8.4, 9.4),      # T3 Blue
    (10.8, -3.4, 11.2),
    (5.2, -2.4, 12.6),
    (-4.5, -1.6, 13.1),
    (-10.8, 1.2, 13.5),    # T4 Orange
    (-13.2, 4.4, 16.0),
    (-11.2, 5.8, 18.0),
    (-8.4, 5.4, 19.6),     # T5 Gold
    (-4.8, 8.8, 20.8),
    (-1.6, 11.2, 21.8),
]

SATELLITE_ISLETS = [
    (-31.0, -5.0, 5.5, 4.2),
    (-31.4, 8.2, 11.4, 3.8),
    (31.5, -9.5, 2.5, 4.0),
    (36.0, 1.5, 8.5, 3.6),
]

STAGE_ORDER = {"early": 0, "mid": 1, "late": 2, "ascended": 3}


# ---------------------------------------------------------------------------
# Helpers: Scene, Noise-Free Flat Cel Shaders, Geometry Primitives
# ---------------------------------------------------------------------------

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def srgb_to_linear(c):
    def ch(x):
        x = max(0.0, min(1.0, x))
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (ch(c[0]), ch(c[1]), ch(c[2]), 1.0)


def make_cel_mat(name, rgb255, emit_fill=0.46, shadow_tint=(0.76, 0.84, 0.96)):
    """Pure flat Diffuse + Emission shader — zero procedural bump/grain textures."""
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


def make_emit_mat(name, rgb255, strength=1.18):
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


def make_mesh_obj(name, bm, mat, col, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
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


def add_sphere(name, center, scale, mat, col, segs=12, rings=8, smooth=False):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    bmesh.ops.translate(bm, vec=center, verts=bm.verts)
    return make_mesh_obj(name, bm, mat, col, smooth=smooth)


def add_torus(name, center, major_r, minor_r, mat, col, rot=(0.0, 0.0, 0.0), major_seg=28, minor_seg=8):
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


def add_dome(name, center, rx, ry, rz, mat, col, segs=18, rings=9):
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


def add_arched_bridge(name, p0, p1, deck_w, deck_h, arch_count, mat_deck, mat_arch, col, pier_drop=0.0):
    """Continuous solid arched stone viaduct connecting p0 and p1 with zero gaps."""
    v0, v1 = Vector(p0), Vector(p1)
    span = v1 - v0
    horiz = Vector((span.x, span.y, 0.0))
    total_len = horiz.length
    if total_len < 0.1:
        return
    fwd = horiz.normalized()
    right = Vector((-fwd.y, fwd.x, 0.0))
    yaw = math.atan2(fwd.y, fwd.x)

    # Continuous solid deck slab
    segs = max(6, arch_count * 4)
    for i in range(segs):
        t0, t1 = i / segs, (i + 1) / segs
        a = v0.lerp(v1, t0)
        b = v0.lerp(v1, t1)
        mid = (a + b) * 0.5
        seg_len = (b - a).length + 0.12
        pitch = -math.atan2(b.z - a.z, max(0.01, Vector((b.x - a.x, b.y - a.y)).length))
        add_box(f"{name}_Deck_{i}", (mid.x, mid.y, mid.z), (seg_len, deck_w, deck_h),
                mat_deck, col, rot=(0.0, pitch, yaw))
        # Twin side parapets for crisp architectural framing
        for side in (-1.0, 1.0):
            off = right * (side * (deck_w * 0.44))
            add_box(f"{name}_Par_{i}_{int(side+2)}", (mid.x + off.x, mid.y + off.y, mid.z + deck_h * 0.5 + 0.36),
                    (seg_len, 0.32, 0.72), mat_arch, col, rot=(0.0, pitch, yaw))

    # Open Roman arch ribs & piers directly under the deck
    for i in range(arch_count):
        t0, t1 = i / arch_count, (i + 1) / arch_count
        tm = (t0 + t1) * 0.5
        c_top = v0.lerp(v1, tm)
        p_l = v0.lerp(v1, t0)
        p_r = v0.lerp(v1, t1)
        span_len = (p_r - p_l).length
        arch_depth = max(1.6, span_len * 0.45)
        for side in (-1.0, 1.0):
            off = right * (side * (deck_w * 0.34))
            # Pier column at start of each arch
            pier_h = max(arch_depth + 0.6, pier_drop)
            add_box(f"{name}_Pier_{i}_{int(side+2)}",
                    (p_l.x + off.x, p_l.y + off.y, p_l.z - pier_h * 0.5),
                    (0.75, 0.68, pier_h), mat_arch, col, rot=(0.0, 0.0, yaw))
            if i == arch_count - 1:
                add_box(f"{name}_PierEnd_{int(side+2)}",
                        (p_r.x + off.x, p_r.y + off.y, p_r.z - pier_h * 0.5),
                        (0.85, 0.68, pier_h), mat_arch, col, rot=(0.0, 0.0, yaw))
            # Curved arch voussoir segments underneath deck
            arch_segs = 5
            for s in range(arch_segs):
                a0 = math.pi * (s / arch_segs)
                a1 = math.pi * ((s + 1) / arch_segs)
                am = (a0 + a1) * 0.5
                dx = -math.cos(am) * (span_len * 0.46)
                dz = math.sin(am) * arch_depth - arch_depth - 0.15
                pos = c_top + fwd * dx + off + Vector((0, 0, dz))
                seg_l = span_len * 0.32
                add_box(f"{name}_Arch_{i}_{s}_{int(side+2)}", pos, (seg_l, 0.58, 0.48),
                        mat_arch, col, rot=(0.0, am - math.pi * 0.5, yaw))


def add_sculpted_amphitheater_tier(name, cx, cy, z_bot, z_top, rx, ry, mat_cliff, mat_grass,
                                   col, segs=22, front_scoop=0.22, wave_amp=1.35, seed=7):
    """Asymmetric amphitheater cliff shelf (flat top, sculpted curved bluff wall — NOT a wedding-cake disc)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bot_v, mid_v, top_v = [], [], []
    z_mid = z_bot + (z_top - z_bot) * 0.56
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        # Carve an open sunlit amphitheater bowl on the -Y front side
        scoop = 1.0
        if sa < 0.0:
            scoop = 1.0 - front_scoop * ((-sa) ** 1.35)
        wobble = (wave_amp * math.sin(a * 3.0 + seed * 0.7)
                  + 0.65 * math.cos(a * 5.0 - seed * 0.4)
                  + rng.uniform(-0.35, 0.35))
        r_x = rx * scoop + wobble
        r_y = ry * scoop + wobble * 0.85
        # Slight inward taper near bottom for sculpted limestone strata
        bot_v.append(bm.verts.new((cx + r_x * 0.88 * ca, cy + r_y * 0.88 * sa, z_bot)))
        mid_v.append(bm.verts.new((cx + r_x * 1.02 * ca, cy + r_y * 1.02 * sa, z_mid)))
        top_v.append(bm.verts.new((cx + r_x * 0.99 * ca, cy + r_y * 0.99 * sa, z_top)))

    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new([bot_v[i], bot_v[j], mid_v[j], mid_v[i]])
        bm.faces.new([mid_v[i], mid_v[j], top_v[j], top_v[i]])
    bm.faces.new(bot_v[::-1])
    bm.faces.new(top_v)
    make_mesh_obj(f"{name}_Cliff", bm, mat_cliff, col)

    # Lush emerald grass cap overhanging slightly like terraced turf
    bm_g = bmesh.new()
    gb, gt = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        scoop = 1.0 - front_scoop * ((-sa) ** 1.35) if sa < 0.0 else 1.0
        wobble = (wave_amp * math.sin(a * 3.0 + seed * 0.7)
                  + 0.65 * math.cos(a * 5.0 - seed * 0.4))
        r_x = rx * scoop + wobble + 0.48
        r_y = ry * scoop + wobble * 0.85 + 0.48
        gb.append(bm_g.verts.new((cx + r_x * ca, cy + r_y * sa, z_top - 0.12)))
        gt.append(bm_g.verts.new((cx + (r_x - 0.18) * ca, cy + (r_y - 0.18) * sa, z_top + 0.62)))
    for i in range(segs):
        j = (i + 1) % segs
        bm_g.faces.new([gb[i], gb[j], gt[j], gt[i]])
    bm_g.faces.new(gb[::-1])
    bm_g.faces.new(gt)
    make_mesh_obj(f"{name}_Grass", bm_g, mat_grass, col)


def add_rounded_cliff_underside(name, cx, cy, z_top, rx, ry, depth, mat_main, mat_shade, col):
    """Sculpted rounded multi-lobe faceted limestone underside (NO flat inverted cones!)."""
    rings = [
        (0.00, 1.00, 1.00),
        (0.24, 0.90, 0.88),
        (0.50, 0.72, 0.70),
        (0.76, 0.48, 0.46),
        (0.95, 0.24, 0.22),
        (1.00, 0.10, 0.10),
    ]
    segs = 20
    bm = bmesh.new()
    grid = []
    for ri, (frac, sx, sy) in enumerate(rings):
        z = z_top - depth * frac
        row = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            lobe = 1.0 + 0.12 * math.sin(a * 3.0 + ri * 0.4) + 0.08 * math.cos(a * 5.0)
            row.append(bm.verts.new((cx + rx * sx * lobe * math.cos(a),
                                     cy + ry * sy * lobe * math.sin(a),
                                     z + 0.45 * math.sin(a * 4.0) * (1.0 - frac))))
        grid.append(row)
    for r in range(len(rings) - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new([grid[r][ns], grid[r][s], grid[r + 1][s], grid[r + 1][ns]])
    bm.faces.new(grid[-1][::-1])
    make_mesh_obj(name, bm, mat_main, col)

    # Secondary rounded rock shelves tucked under the flanks for organic sculpted weight
    for i, (ox, oy, oz, sr) in enumerate([
        (-13.5, -3.0, -3.8, 7.6),
        (14.5, -4.5, -4.2, 7.2),
        (-2.5, -10.0, -5.2, 8.8),
        (4.0, 5.5, -6.5, 9.2),
    ]):
        add_sphere(f"{name}_Lobe_{i}", (cx + ox, cy + oy, oz), (sr, sr * 0.85, sr * 0.56),
                   mat_shade if i % 2 == 0 else mat_main, col, segs=12, rings=7)


def add_curved_waterfall(name, start, drop_h, out_dir, width, mat_water, mat_foam, mat_mist, col):
    """Multi-segment parabolic curved water ribbon terminating in layered rounded mist clouds."""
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
        w = width * (0.85 + 0.55 * t)
        cx = sx + dx * reach
        cy = sy + dy * reach
        vl = bm.verts.new((cx - rx * w * 0.5, cy - ry * w * 0.5, z))
        vr = bm.verts.new((cx + rx * w * 0.5, cy + ry * w * 0.5, z))
        if prev_l is not None:
            bm.faces.new([prev_l, prev_r, vr, vl])
        prev_l, prev_r = vl, vr
    make_mesh_obj(f"{name}_Ribbon", bm, mat_water, col)

    # Foam crest lip where water leaves carved notch
    add_sphere(f"{name}_Crest", (sx + dx * 0.3, sy + dy * 0.3, sz + 0.12),
               (width * 0.72, 0.72, 0.52), mat_foam, col, segs=10, rings=6)

    # Layered stylized low-poly faceted mist/splash clusters matching the carved rock aesthetic
    bx, by, bz = sx + dx * 3.8, sy + dy * 3.8, sz - drop_h
    puffs = [
        (0.0, 0.0, 0.0, 2.25, 1.85, 1.25, 0.15),
        (-1.45, -0.5, -0.22, 1.68, 1.42, 0.98, 0.72),
        (1.52, -0.3, -0.18, 1.78, 1.48, 1.02, 1.28),
        (-0.55, 0.85, 0.38, 1.48, 1.25, 0.92, 2.05),
        (0.85, 0.65, 0.44, 1.38, 1.20, 0.88, 2.65),
        (0.0, -0.88, 0.18, 1.52, 1.30, 0.82, 0.44),
        (-0.85, -0.1, 0.52, 1.05, 0.95, 0.78, 1.80),
        (0.95, -0.05, 0.56, 0.98, 0.90, 0.72, 2.95),
    ]
    for idx, (ox, oy, oz, px, py, pz, rz) in enumerate(puffs):
        bm_p = bmesh.new()
        bmesh.ops.create_icosphere(bm_p, subdivisions=1, radius=1.0)
        rng_p = random.Random(300 + idx * 17)
        for v in bm_p.verts:
            jit = rng_p.uniform(0.84, 1.16)
            v.co.x *= px * jit
            v.co.y *= py * jit
            v.co.z *= pz * (jit * 0.94 if v.co.z < 0 else jit * 1.06)
        bmesh.ops.rotate(bm_p, matrix=Euler((0.18 * (idx % 3 - 1), 0.14 * ((idx + 1) % 3 - 1), rz), "XYZ").to_matrix(), verts=bm_p.verts)
        bmesh.ops.translate(bm_p, vec=(bx + ox, by + oy, bz + oz), verts=bm_p.verts)
        make_mesh_obj(f"{name}_Mist_{idx}", bm_p, mat_mist if idx % 2 == 0 else mat_foam, col, smooth=False)


def add_sculpted_islet(name, pos, rad, mat_rock, mat_shade, mat_grass, mat_foliage, col, seed=1):
    """Multi-cluster sculpted floating limestone rock mass with varied silhouettes per seed."""
    rng = random.Random(100 + seed * 37)
    x, y, z = pos
    sx = rng.uniform(0.84, 1.18)
    sy = rng.uniform(0.80, 1.15)
    sz = rng.uniform(0.56, 0.86)
    rz = seed * 0.67 + rng.uniform(-0.25, 0.25)
    # Main rounded floating boulder with per-islet proportion variation
    add_sphere(f"{name}_Core", (x, y, z - rad * (0.36 + sz * 0.16)),
               (rad * sx, rad * sy, rad * sz), mat_rock, col, segs=10 + (seed % 3), rings=6)
    # Asymmetric flanking sub-boulders & lower keel rock
    for sub_i in range(2 + (seed % 2)):
        ang = rz + sub_i * (2.05 + rng.uniform(-0.35, 0.35))
        dist = rad * rng.uniform(0.32, 0.56)
        sub_r = rad * rng.uniform(0.34, 0.58)
        sub_z = z - rad * rng.uniform(0.52, 0.96)
        add_sphere(f"{name}_Sub_{sub_i}",
                   (x + math.cos(ang) * dist, y + math.sin(ang) * dist, sub_z),
                   (sub_r * rng.uniform(0.85, 1.2), sub_r * rng.uniform(0.8, 1.15), sub_r * rng.uniform(0.7, 1.1)),
                   mat_shade if sub_i % 2 == 0 else mat_rock, col, segs=8 + (sub_i % 3), rings=5)
    cap_sides = 8 + (seed % 4)
    add_prism(f"{name}_Cap", (x, y, z - 0.15), rad * sx * 1.02, rad * sy * 0.94,
              rng.uniform(0.62, 0.88), cap_sides, mat_grass, col,
              top_scale=rng.uniform(0.90, 0.98), rot_z=rz)
    # Varied foliage clusters (only on non-tower sides so silhouettes read distinctly)
    tree_ang = rz + rng.uniform(0.0, math.pi * 2.0)
    add_sphere(f"{name}_Tree0",
               (x + math.cos(tree_ang) * rad * 0.22, y + math.sin(tree_ang) * rad * 0.18, z + rng.uniform(1.15, 1.55)),
               (rng.uniform(0.95, 1.45), rng.uniform(0.90, 1.30), rng.uniform(0.82, 1.25)),
               mat_foliage, col, 9, 6)
    if seed % 2 == 1:
        add_sphere(f"{name}_Tree1",
                   (x - math.cos(tree_ang) * rad * 0.34, y - math.sin(tree_ang) * rad * 0.24, z + rng.uniform(0.95, 1.22)),
                   (rng.uniform(0.72, 1.02), rng.uniform(0.68, 0.95), rng.uniform(0.66, 0.90)),
                   mat_foliage, col, 8, 5)


def add_tier_gate(name, pos, rgb, yaw, mat_stone, col):
    mat_glow = make_emit_mat(f"{name}_Glow", rgb, strength=1.18)
    mat_trim = make_cel_mat(f"{name}_Trim", tuple(int(c * 0.62) for c in rgb), emit_fill=0.45)
    gx, gy, gz = pos
    rmat = Euler((0.0, 0.0, yaw), "XYZ").to_matrix()

    def wp(lx, ly, lz):
        return Vector((gx, gy, gz)) + rmat @ Vector((lx, ly, lz))

    for side in (-1.65, 1.65):
        add_box(f"{name}_Pillar_{side:.1f}", wp(side, 0.0, 2.15), (0.85, 0.92, 4.3), mat_trim, col, (0, 0, yaw))
        add_box(f"{name}_Base_{side:.1f}", wp(side, 0.0, 0.28), (1.28, 1.32, 0.56), mat_stone, col, (0, 0, yaw))
    # Curved Roman arch top
    for s in range(7):
        ang = math.pi * (s + 0.5) / 7.0
        lx = -math.cos(ang) * 1.65
        lz = 4.15 + math.sin(ang) * 1.55
        add_box(f"{name}_Arch_{s}", wp(lx, 0.0, lz), (0.92, 0.92, 0.72), mat_trim, col, (0.0, ang - math.pi * 0.5, yaw))
    # Glowing inner portal ribbon
    for s in range(7):
        ang = math.pi * (s + 0.5) / 7.0
        lx = -math.cos(ang) * 1.25
        lz = 4.10 + math.sin(ang) * 1.18
        add_box(f"{name}_Glow_{s}", wp(lx, 0.0, lz), (0.58, 0.34, 0.42), mat_glow, col, (0.0, ang - math.pi * 0.5, yaw))
    add_box(f"{name}_Keystone", wp(0.0, 0.0, 6.05), (1.05, 1.05, 0.95), mat_glow, col, (0.0, math.pi * 0.25, yaw))


def add_cannon(name, pos, yaw, pitch, mat_body, mat_brass, col):
    x, y, z = pos
    add_prism(f"{name}_Base", (x, y, z - 0.55), 1.08, 1.08, 0.75, 10, mat_body, col, top_scale=0.86)
    add_sphere(f"{name}_Turret", (x, y, z + 0.35), (0.86, 0.86, 0.68), mat_body, col, 10, 6)
    fwd = Vector((math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch)))
    p0 = Vector((x, y, z + 0.55))
    p1 = p0 + fwd * 2.55
    add_beam_between(f"{name}_Barrel", p0, p1, 0.62, 0.62, mat_body, col)
    add_beam_between(f"{name}_Muzzle", p1 - fwd * 0.25, p1 + fwd * 0.22, 0.82, 0.82, mat_brass, col)


def add_arc_tracers(name, start, end, peak_boost, count, mat_bead, col, radius=0.44, lateral_bow=(0.0, 0.0), end_frac=0.76):
    """Bold dotted parabolic arc tracers spaced uniformly by arc length."""
