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
    # Reserve clear breathing room at both ends so spheres do not bunch into cannon or portal ring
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
        r = radius * (1.0 - 0.32 * max(0.0, (frac - 0.5) / 0.5))
        add_sphere(f"{name}_{i}", p, (r, r, r), mat_bead, col, segs=8, rings=5)


def add_sail_windmill(name, pos, mat_wall, mat_wood, mat_sail, mat_gold, col):
    """Tapered white-limestone tower + projecting timber hub + 4 graceful curved sail-clad blades."""
    wx, wy, wz = pos
    # Deepened stepped foundation + tapered limestone keel/root extending into left mountain flank
    add_prism(f"{name}_KeelTip", (wx + 2.6, wy - 0.1, wz - 11.4), 2.1, 1.9, 3.2, 8, mat_wall, col, top_scale=1.45, rot_z=0.25)
    add_prism(f"{name}_KeelMid", (wx + 1.6, wy - 0.2, wz - 8.6), 3.6, 3.3, 3.2, 10, mat_wall, col, top_scale=1.28, rot_z=0.18)
    add_prism(f"{name}_FoundationSub", (wx + 0.6, wy - 0.3, wz - 6.0), 5.6, 5.2, 3.0, 12, mat_wall, col, top_scale=0.90)
    add_prism(f"{name}_Foundation", (wx, wy, wz - 3.6), 4.6, 4.4, 3.8, 12, mat_wall, col, top_scale=0.94)
    add_prism(f"{name}_Collar", (wx, wy, wz - 0.35), 5.05, 4.82, 0.72, 12, mat_wall, col, top_scale=0.92)
    add_prism(f"{name}_CollarTrim", (wx, wy, wz + 0.18), 4.70, 4.50, 0.32, 12, mat_gold, col, top_scale=0.95)
    # Short buttressed bridge span anchoring WindArmory cleanly into left cliff face
    add_arched_bridge(f"{name}_CliffBridge", (wx + 3.2, wy - 0.2, wz - 0.1), (wx + 10.2, wy - 0.5, wz - 0.5),
                      2.6, 0.52, 2, mat_sail, mat_wall, col, pier_drop=3.4)
    add_beam_between(f"{name}_KeelStrut", (wx + 1.8, wy - 0.2, wz - 8.2), (wx + 10.4, wy - 0.4, wz - 2.2), 1.8, 1.5, mat_wall, col)
    for bi, (ox, oy, ang) in enumerate([(2.9, -2.4, -0.55), (3.8, 0.2, 0.05), (1.8, -3.5, -1.05)]):
        add_box(f"{name}_Buttress_{bi}", (wx + ox, wy + oy, wz - 2.6), (1.8, 1.35, 4.2),
                mat_wall, col, rot=(0.0, 0.22, ang))
        add_box(f"{name}_ButtressCap_{bi}", (wx + ox + 0.15, wy + oy, wz - 0.45), (2.0, 1.48, 0.42),
                mat_wall, col, rot=(0.0, 0.0, ang))
    add_prism(f"{name}_Tower", (wx, wy, wz), 2.75, 2.75, 7.6, 12, mat_wall, col, top_scale=0.66)
    add_dome(f"{name}_Roof", (wx, wy, wz + 7.55), 2.05, 2.05, 1.85, mat_gold, col, segs=12, rings=6)

    # Prominent hub spaced clearly 2.45 units off front tower face so blades NEVER clip wall
    hub = Vector((wx + 0.15, wy - 2.65, wz + 5.75))
    add_beam_between(f"{name}_Axle", (wx, wy - 0.8, wz + 5.75), hub, 0.65, 0.65, mat_wood, col)
    add_sphere(f"{name}_Hub", hub, (0.72, 0.72, 0.72), mat_gold, col, segs=10, rings=6)

    # 4 graceful curved cambered white canvas sails on dark timber spars
    for i in range(4):
        base_ang = i * (math.pi * 0.5) + 0.62
        rad_dir = Vector((math.cos(base_ang), 0.0, math.sin(base_ang)))
        tang_dir = Vector((-math.sin(base_ang), 0.0, math.cos(base_ang)))
        spar_end = hub + rad_dir * 5.3
        add_beam_between(f"{name}_Spar_{i}", hub, spar_end, 0.24, 0.24, mat_wood, col)

        # Curved multi-panel cambered sail cloth offset slightly forward in -Y
        bm = bmesh.new()
        prev_a = prev_b = None
        for s in range(6):
            t = 0.22 + 0.78 * (s / 5.0)
            w = 0.42 + 1.32 * math.sin(math.pi * ((s + 0.6) / 6.2))
            curve_y = -0.35 - 0.50 * math.sin(math.pi * (s / 5.0))
            p_inner = hub + rad_dir * (5.3 * t) + Vector((0, curve_y, 0))
            p_outer = p_inner + tang_dir * w + Vector((0, 0.28, 0))
            va = bm.verts.new(p_inner)
            vb = bm.verts.new(p_outer)
            if prev_a is not None:
                bm.faces.new([prev_a, prev_b, vb, va])
            prev_a, prev_b = va, vb
        make_mesh_obj(f"{name}_Sail_{i}", bm, mat_sail, col)


# ---------------------------------------------------------------------------
# Scene Assembly
# ---------------------------------------------------------------------------

def build_scene():
    clear_scene()
    c_early = get_or_make_col("stage_early")
    c_mid = get_or_make_col("stage_mid")
    c_late = get_or_make_col("stage_late")
    c_asc = get_or_make_col("stage_ascended")

    # Warm sunlit limestone + emerald grass + sky-friendly cel palette
    m_lime = make_cel_mat("Limestone", (230, 216, 190), emit_fill=0.46)
    m_lime_mid = make_cel_mat("LimestoneMid", (206, 190, 162), emit_fill=0.44)
    m_lime_sh = make_cel_mat("LimestoneShade", (164, 150, 128), emit_fill=0.40)
    m_grass = make_cel_mat("Grass", (78, 168, 86), emit_fill=0.48)
    m_grass_hi = make_cel_mat("GrassHi", (104, 188, 98), emit_fill=0.50)
    m_foliage = make_cel_mat("Foliage", (58, 142, 72), emit_fill=0.46)
    m_path = make_cel_mat("SpiralPaving", (246, 236, 212), emit_fill=0.56)
    m_parapet = make_cel_mat("Parapet", (218, 204, 178), emit_fill=0.50)
    m_water = make_emit_mat("Water", (66, 208, 240), strength=1.06)
    m_foam = make_emit_mat("Foam", (222, 246, 252), strength=1.04)
    m_mist = make_cel_mat("Mist", (214, 238, 248), emit_fill=0.68)
    m_glass = make_emit_mat("Glass", (76, 198, 234), strength=1.05)
    m_bronze = make_cel_mat("Bronze", (142, 108, 66), emit_fill=0.42)
    m_gold = make_cel_mat("Gold", (236, 192, 62), emit_fill=0.56)
    m_gold_emit = make_emit_mat("GoldEmit", (250, 214, 86), strength=1.18)
    m_teal = make_cel_mat("TealCopper", (46, 156, 148), emit_fill=0.46)
    m_slate = make_cel_mat("SlateKeep", (82, 98, 122), emit_fill=0.44)
    m_wood = make_cel_mat("Timber", (112, 78, 48), emit_fill=0.42)
    m_sail = make_cel_mat("Sail", (244, 238, 224), emit_fill=0.62)
    m_amethyst_d = make_cel_mat("AmethystDeep", (96, 52, 168), emit_fill=0.48)
    m_amethyst_m = make_cel_mat("AmethystMid", (138, 86, 212), emit_fill=0.52)
    m_portal_glow = make_emit_mat("PortalGlow", (92, 238, 252), strength=1.22)
    m_tracer = make_emit_mat("TracerGold", (255, 196, 58), strength=1.28)
    m_beam = make_fade_beam_mat("SummitBeam", (255, 232, 142), strength=1.22)
    m_az_ring = make_emit_mat("LandingRing", (76, 206, 246), strength=1.12)

    # ===== STAGE: EARLY =====
    # Asymmetric sunlit amphitheater terraced mountain (sculpted curved bluff shelves)
    add_rounded_cliff_underside("Underside", 0.0, -2.0, -1.6, 26.5, 20.5, 12.2, m_lime_mid, m_lime_sh, c_early)
    tiers = [
        ("AmpT0", -0.8, -3.5, -2.0, 1.4, 25.2, 19.2, 0.24, 1.4, 11),
        ("AmpT1", -1.4, -1.8, 1.4, 5.2, 20.4, 15.8, 0.26, 1.2, 22),
        ("AmpT2", 0.6, 0.4, 5.2, 9.0, 16.0, 12.6, 0.22, 1.1, 33),
        ("AmpT3", -0.6, 3.0, 9.0, 12.6, 12.4, 10.2, 0.16, 0.9, 44),
        ("AmpT4", 0.2, 6.2, 12.6, 16.6, 9.4, 8.2, 0.10, 0.7, 55),
        ("AmpT5", 0.0, 9.4, 16.6, 21.6, 6.6, 6.0, 0.06, 0.5, 66),
    ]
    for nm, cx, cy, zb, zt, rx, ry, sc, wa, sd in tiers:
        add_sculpted_amphitheater_tier(nm, cx, cy, zb, zt, rx, ry, m_lime, m_grass if sd % 2 else m_grass_hi,
                                       c_early, front_scoop=sc, wave_amp=wa, seed=sd)

    # CloningBay conservatory pod at (0, -14.2, 0)
    add_prism("CloningPlinth", (CLONING_BAY[0], CLONING_BAY[1], CLONING_BAY[2] - 0.5),
              5.6, 5.0, 1.85, 14, m_lime_mid, c_early, top_scale=0.95)
    add_dome("CloningDome", (CLONING_BAY[0], CLONING_BAY[1], CLONING_BAY[2] + 1.3),
             4.6, 4.1, 4.1, m_glass, c_early, segs=18, rings=9)
    for i in range(6):
        a = math.pi * (i / 5.0) - math.pi * 0.5
        add_torus(f"CloningRib_{i}", (CLONING_BAY[0], CLONING_BAY[1], CLONING_BAY[2] + 1.3),
                  4.65, 0.16, m_bronze, c_early, rot=(math.pi * 0.5, 0.0, a), major_seg=20, minor_seg=6)

    # T1_Green gate + grounded lower starting ramp ONLY (NO crane arm!)
    add_tier_gate(*TIER_GATES[0], m_lime_mid, c_early)
    for i in range(3):
        add_arched_bridge(f"EarlyRamp_{i}", SPIRAL_PATH[i], SPIRAL_PATH[i + 1],
                          2.8, 0.55, 2, m_path, m_parapet, c_early, pier_drop=2.2)

    # Small rounded sunlit cypress/shrub clusters on base terrace
    for idx, (tx, ty, tz, tr) in enumerate([
        (-7.6, -15.6, 2.5, 1.35), (7.6, -14.8, 2.4, 1.25),
        (-16.2, -13.5, 2.6, 1.45), (12.8, -14.0, 2.5, 1.20),
        (-4.5, -10.8, 6.2, 1.15), (4.8, -11.0, 6.1, 1.10),
    ]):
        add_sphere(f"EarlyTree_{idx}", (tx, ty, tz), (tr, tr * 0.92, tr * 1.18), m_foliage, c_early, 10, 6)

    # ===== STAGE: MID =====
    # Curved parabolic waterfalls pouring from carved spillway notches into layered mist puffs
    add_curved_waterfall("WaterfallL", (-16.2, -12.6, 5.2), 11.4, (-0.55, -0.84), 2.35, m_water, m_foam, m_mist, c_mid)
    add_curved_waterfall("WaterfallR", (13.8, -13.0, 4.8), 11.0, (0.48, -0.88), 2.25, m_water, m_foam, m_mist, c_mid)

    # Carved spillway lip stones
    add_box("NotchL", (-16.0, -12.4, 5.0), (3.4, 1.4, 0.9), m_lime_mid, c_mid, rot=(0, 0, -0.58))
    add_box("NotchR", (13.6, -12.8, 4.6), (3.2, 1.4, 0.9), m_lime_mid, c_mid, rot=(0, 0, 0.50))

    # AmethystVault (-20, -8, 2)
    ax, ay, az = AMETHYST_VAULT
    add_prism("AmethystBase", (ax, ay, az - 1.4), 5.2, 4.8, 3.0, 10, m_lime_mid, c_mid, top_scale=0.92)
    for i, (ox, oy, h, r, tilt, mat) in enumerate([
        (0.0, 0.0, 6.2, 1.35, (0.06, 0.04, 0.2), m_amethyst_m),
        (-1.6, -0.6, 4.6, 1.05, (0.14, -0.22, 0.6), m_amethyst_d),
        (1.6, -0.4, 4.4, 1.0, (-0.12, 0.24, -0.4), m_amethyst_d),
        (-0.8, 1.2, 5.0, 1.1, (-0.18, -0.1, 0.9), m_amethyst_m),
        (0.9, 1.1, 3.9, 0.92, (0.16, 0.14, 1.2), m_amethyst_m),
    ]):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=r, radius2=0.14, depth=h)
        bmesh.ops.rotate(bm, matrix=Euler(tilt, "XYZ").to_matrix(), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(ax + ox, ay + oy, az + 1.2 + h * 0.5), verts=bm.verts)
        make_mesh_obj(f"AmethystCrystal_{i}", bm, mat, c_mid)

    # BioFoundry (19, -8, 1.6)
    bx, by, bz = BIO_FOUNDRY
    add_prism("BioBase", (bx, by, bz - 1.2), 5.0, 4.6, 2.8, 12, m_lime_mid, c_mid, top_scale=0.94)
    add_dome("BioDome", (bx, by, bz + 1.6), 4.0, 3.8, 3.4, m_teal, c_mid, segs=16, rings=8)
    add_prism("BioFinial", (bx, by, bz + 4.9), 0.72, 0.72, 1.65, 8, m_gold, c_mid, top_scale=0.18)

    # RightLandingPad (25.5, -16.2, 1.6) connected solidly by arched bridge
    lx, ly, lz = RIGHT_LANDING_PAD
    add_prism("LandingBase", (lx, ly, lz - 1.4), 4.6, 4.2, 1.8, 12, m_lime_mid, c_mid, top_scale=0.95)
    add_torus("LandingRing", (lx, ly, lz + 0.48), 3.15, 0.24, m_az_ring, c_mid, major_seg=24, minor_seg=8)
    add_arched_bridge("LandingBridge", (18.5, -11.5, 2.0), (lx - 1.6, ly + 1.6, lz + 0.2),
                      2.6, 0.48, 2, m_path, m_parapet, c_mid, pier_drop=2.8)

    # T2_Cyan & T3_Blue gates + mid Roman aqueduct spiral ramp spans
    add_tier_gate(*TIER_GATES[1], m_lime_mid, c_mid)
    add_tier_gate(*TIER_GATES[2], m_lime_mid, c_mid)
    for i in range(3, 9):
        add_arched_bridge(f"MidRamp_{i}", SPIRAL_PATH[i], SPIRAL_PATH[i + 1],
                          2.8, 0.56, 2, m_path, m_parapet, c_mid, pier_drop=3.2)

    # Multi-cluster sculpted floating satellite islets (varied silhouettes/toppers seated flush on grass cap)
    for i, (ix, iy, iz, ir) in enumerate(SATELLITE_ISLETS):
        add_sculpted_islet(f"Islet_{i}", (ix, iy, iz), ir, m_lime, m_lime_sh, m_grass, m_foliage, c_mid, seed=i + 1)
        top_z = iz + 0.50
        if i == 0:
            # Miniature stone arch
            add_box(f"Islet_{i}_ArchL", (ix - 0.95, iy, top_z + 1.05), (0.55, 0.55, 2.1), m_lime_mid, c_mid)
            add_box(f"Islet_{i}_ArchR", (ix + 0.95, iy, top_z + 1.05), (0.55, 0.55, 2.1), m_lime_mid, c_mid)
            add_box(f"Islet_{i}_ArchTop", (ix, iy, top_z + 2.2), (2.7, 0.65, 0.55), m_lime, c_mid)
        elif i == 1:
            # Tall cypress / pine tuft
            add_prism(f"Islet_{i}_Trunk", (ix + 0.4, iy - 0.2, top_z), 0.28, 0.28, 1.3, 6, m_wood, c_mid, top_scale=0.75)
            add_prism(f"Islet_{i}_Cypress0", (ix + 0.4, iy - 0.2, top_z + 1.1), 1.05, 1.05, 2.6, 7, m_foliage, c_mid, top_scale=0.42)
            add_prism(f"Islet_{i}_Cypress1", (ix + 0.4, iy - 0.2, top_z + 2.9), 0.72, 0.72, 2.4, 7, m_grass_hi, c_mid, top_scale=0.12)
        elif i == 2:
            # Brass lantern / crystal pedestal
            add_prism(f"Islet_{i}_Ped", (ix - 0.2, iy + 0.2, top_z), 0.72, 0.72, 1.6, 8, m_lime_mid, c_mid, top_scale=0.72)
            add_prism(f"Islet_{i}_Collar", (ix - 0.2, iy + 0.2, top_z + 1.55), 0.62, 0.62, 0.35, 8, m_gold, c_mid, top_scale=1.1)
            add_sphere(f"Islet_{i}_Lantern", (ix - 0.2, iy + 0.2, top_z + 2.35), (0.58, 0.58, 0.78), m_gold_emit, c_mid, 8, 6)
        else:
            # Stepped garden terrace seated solidly on the grass cap
            add_prism(f"Islet_{i}_Step1", (ix, iy, top_z - 0.15), ir * 0.72, ir * 0.64, 0.95, 10, m_lime_mid, c_mid, top_scale=0.92)
            add_prism(f"Islet_{i}_Step2", (ix + 0.20, iy - 0.12, top_z + 0.72), ir * 0.48, ir * 0.42, 0.80, 10, m_grass_hi, c_mid, top_scale=0.90)
            add_sphere(f"Islet_{i}_Shrub", (ix + 0.20, iy - 0.12, top_z + 1.82), (0.85, 0.78, 0.95), m_foliage, c_mid, 8, 6)

    # ===== STAGE: LATE =====
    # Upper Roman aqueduct spiral ramp spans
    for i in range(9, len(SPIRAL_PATH) - 1):
        add_arched_bridge(f"LateRamp_{i}", SPIRAL_PATH[i], SPIRAL_PATH[i + 1],
                          2.7, 0.56, 2, m_path, m_parapet, c_late, pier_drop=3.4)

    # CentralCrater water pool, rings & 4 corner pylons
    cx, cy, cz = CENTRAL_CRATER
    add_prism("CraterWater", (cx, cy, cz + 0.9), CRATER_R * 0.72, CRATER_R * 0.65, 0.45, 16, m_water, c_late)
    for ri, rz in enumerate(CRATER_RING_ZS):
        add_torus(f"CraterRing_{ri}", (cx, cy, rz), CRATER_R * (0.98 - ri * 0.14), 0.30,
                  m_gold if ri == 1 else m_lime_mid, c_late, major_seg=26, minor_seg=8)
    for pi, (px, py, pz) in enumerate(CRATER_PYLONS):
        add_prism(f"CraterPylon_{pi}", (px, py, pz - 2.6), 0.72, 0.72, 3.6, 8, m_bronze, c_late, top_scale=0.68)
        add_sphere(f"CraterPylonCap_{pi}", (px, py, pz + 1.2), (0.58, 0.58, 0.58), m_gold_emit, c_late, 8, 5)

    # WindArmory (-19.2, 3.8, 13.8) with curved sail-clad blades spaced off tower face
    add_sail_windmill("WindArmory", WIND_ARMORY, m_lime, m_wood, m_sail, m_gold, c_late)

    # ObsidianFortress (13.2, 8.2, 15.8) — seated solidly with stepped plinth, tapered buttresses & high-contrast facade
    fx, fy, fz = OBSIDIAN_FORTRESS
    add_box("FortPlinth", (fx, fy, fz - 1.1), (7.6, 6.2, 2.8), m_lime_mid, c_late)
    # Stepped foundation plinth + tapered stone buttresses anchoring deeply into curved mountain slope
    add_box("FortPlinthStep", (fx - 0.15, fy - 0.1, fz - 3.0), (8.2, 6.8, 1.8), m_lime_mid, c_late)
    add_prism("FortFoundation", (fx - 0.25, fy - 0.15, fz - 8.2), 4.65, 3.85, 5.4, 8, m_lime_sh, c_late, top_scale=0.92, rot_z=0.39)
    add_prism("FortButtressLL", (fx - 2.95, fy - 2.15, fz - 8.8), 1.65, 1.55, 7.6, 6, m_lime_mid, c_late, top_scale=0.72, rot_z=0.25)
    add_prism("FortButtressLR", (fx + 2.75, fy - 2.15, fz - 7.8), 1.45, 1.38, 6.6, 6, m_lime_mid, c_late, top_scale=0.76, rot_z=0.15)
    add_box("FortKeep", (fx, fy, fz + 2.5), (6.8, 5.4, 6.4), m_slate, c_late)
    # Recessed wall relief, stone pilasters, and mid-height cornice trim band
    add_box("FortCenterRecess", (fx, fy - 2.68, fz + 3.45), (3.85, 0.24, 4.15), m_lime_sh, c_late)
    add_box("FortMidBand", (fx, fy - 2.74, fz + 4.02), (6.95, 0.42, 0.36), m_lime_mid, c_late)
    add_box("FortCorniceGold", (fx, fy - 2.78, fz + 5.55), (7.10, 0.46, 0.28), m_gold, c_late)
    for pi_i, p_ox in enumerate((-1.82, 1.82)):
        add_box(f"FortPilaster_{pi_i}", (fx + p_ox, fy - 2.82, fz + 2.62), (0.48, 0.56, 6.2), m_lime_mid, c_late)
        add_box(f"FortPilasterCap_{pi_i}", (fx + p_ox, fy - 2.86, fz + 5.62), (0.64, 0.66, 0.30), m_gold, c_late)
    # Bolder center wall architectural details for crisp 640x360 readability
    add_box("FortArchFrame", (fx, fy - 2.74, fz + 1.75), (3.15, 0.52, 3.6), m_lime, c_late)
    add_box("FortArchRecess", (fx, fy - 2.84, fz + 1.62), (2.10, 0.42, 2.95), m_slate, c_late)
    add_box("FortArchLintel", (fx, fy - 2.88, fz + 3.62), (3.55, 0.62, 0.56), m_gold, c_late)
    add_torus("FortEmblemRing", (fx, fy - 2.88, fz + 4.78), 0.92, 0.18, m_gold, c_late,
              rot=(math.pi * 0.5, 0.0, 0.0), major_seg=14, minor_seg=6)
    add_prism_oriented("FortEmblemGlow", (fx, fy - 2.84, fz + 4.78), 0.72, 0.72, 0.28, 12,
                       (math.pi * 0.5, 0.0, 0.0), m_gold_emit, c_late)
    for bi, bx in enumerate((-2.08, 2.08)):
        add_box(f"FortBanner_{bi}", (fx + bx, fy - 2.88, fz + 3.55), (0.82, 0.18, 2.85), m_teal, c_late)
        add_box(f"FortBannerTrim_{bi}", (fx + bx, fy - 2.94, fz + 2.22), (0.86, 0.16, 0.28), m_gold, c_late)
        add_box(f"FortBannerRod_{bi}", (fx + bx, fy - 2.92, fz + 5.02), (1.12, 0.24, 0.22), m_gold, c_late)
    for ti, (ox, oy) in enumerate([(-3.2, -2.5), (3.2, -2.5), (-3.2, 2.5), (3.2, 2.5)]):
        add_prism(f"FortTurret_{ti}", (fx + ox, fy + oy, fz - 1.6), 1.38, 1.38, 8.7, 8, m_slate, c_late, top_scale=0.92)
        add_prism(f"FortRoof_{ti}", (fx + ox, fy + oy, fz + 7.1), 1.58, 1.58, 2.25, 8, m_gold, c_late, top_scale=0.12)

    # VolcanicSpire (18.8, 0.5, 10.6) — crafted stepped landmark with collars & radial vents
    vx, vy, vz = VOLCANIC_SPIRE
    add_prism("SpireBase", (vx, vy, vz - 2.2), 3.7, 3.7, 2.6, 10, m_lime_mid, c_late, top_scale=0.88)
    add_prism("SpireCollarLow", (vx, vy, vz + 0.25), 3.15, 3.15, 0.62, 10, m_lime, c_late, top_scale=0.92)
    add_prism("SpireShaft", (vx, vy, vz + 0.8), 2.5, 2.5, 5.9, 10, m_teal, c_late, top_scale=0.58)
    add_prism("SpireCollarMid", (vx, vy, vz + 3.45), 2.42, 2.42, 0.52, 10, m_gold, c_late, top_scale=0.92)
    add_prism("SpireCollarHi", (vx, vy, vz + 5.75), 1.98, 1.98, 0.46, 10, m_lime, c_late, top_scale=0.96)
    for vi in range(4):
        va = vi * (math.pi * 0.5) + 0.42
        vox, voy = math.cos(va) * 2.15, math.sin(va) * 2.15
        add_box(f"SpireVentFin_{vi}", (vx + vox, vy + voy, vz + 3.2), (0.95, 0.36, 4.2), m_lime_mid, c_late, rot=(0.0, 0.0, va))
        add_box(f"SpireVentSlit_{vi}", (vx + vox * 1.06, vy + voy * 1.06, vz + 4.45), (0.34, 0.22, 1.45), m_gold_emit, c_late, rot=(0.0, 0.0, va))
    add_prism("SpireCrown", (vx, vy, vz + 6.7), 1.78, 1.78, 1.15, 10, m_gold_emit, c_late, top_scale=1.18)

    # Solid cantilevered lower-right bastion shelf with sculpted faceted limestone underside & buttresses
    add_box("CannonBastion", (21.6, -2.2, 9.5), (12.2, 7.4, 1.7), m_lime_mid, c_late, rot=(0.0, 0.0, -0.45))
    add_box("CannonBastionTop", (21.6, -2.2, 10.45), (11.6, 6.8, 0.45), m_grass, c_late, rot=(0.0, 0.0, -0.45))
    add_prism("CannonBastionRockMain", (20.8, -1.8, 4.6), 5.6, 3.8, 4.3, 8, m_lime_mid, c_late, top_scale=1.18, rot_z=-0.45)
    add_prism("CannonBastionRockKeel", (20.2, -1.4, 1.8), 3.1, 2.4, 3.0, 7, m_lime_sh, c_late, top_scale=1.65, rot_z=-0.35)
    add_prism("CannonBastionRockLobe", (24.0, -3.2, 6.2), 3.2, 2.6, 2.7, 7, m_lime_sh, c_late, top_scale=1.28, rot_z=-0.55)
    add_beam_between("CannonStrut0", (13.8, 0.2, 3.8), (22.6, -1.2, 9.4), 1.9, 1.6, m_lime_sh, c_late)
    add_beam_between("CannonStrut1", (16.2, -3.6, 3.4), (25.8, -4.6, 9.2), 1.7, 1.5, m_lime_sh, c_late)

    # All 4 cannons
    add_cannon("Cannon0", CANNON_POSITIONS[0], 0.32, 0.42, m_slate, m_gold, c_late)
    add_cannon("Cannon1", CANNON_POSITIONS[1], 0.28, 0.44, m_slate, m_gold, c_late)
    add_cannon("Cannon2", CANNON_POSITIONS[2], 1.15, 0.62, m_slate, m_gold, c_late)
    add_cannon("Cannon3", CANNON_POSITIONS[3], 1.24, 0.64, m_slate, m_gold, c_late)

    # T4_Orange & T5_Gold gates (with buttressed landing terrace giving T5_Gold breathing room from summit drum)
    t5x, t5y, t5z = TIER_GATES[4][1]
    add_box("T5Terrace", (t5x, t5y, t5z - 0.55), (5.2, 3.8, 1.1), m_lime_mid, c_late, rot=(0.0, 0.0, 0.42))
    add_box("T5TerraceCap", (t5x, t5y, t5z + 0.04), (5.5, 4.1, 0.24), m_path, c_late, rot=(0.0, 0.0, 0.42))
    add_beam_between("T5ButtressL", (t5x - 1.6, t5y - 0.8, t5z - 3.6), (t5x - 1.4, t5y - 0.5, t5z - 0.3), 1.05, 1.05, m_lime_sh, c_late)
    add_beam_between("T5ButtressR", (t5x + 1.4, t5y - 0.6, t5z - 3.4), (t5x + 1.2, t5y - 0.3, t5z - 0.3), 1.05, 1.05, m_lime_sh, c_late)
    add_tier_gate(*TIER_GATES[3], m_lime_mid, c_late)
    add_tier_gate(*TIER_GATES[4], m_lime_mid, c_late)

    # ===== STAGE: ASCENDED =====
    # SummitAstrolabe (0, 11.5, 21.8) + sunbeam spire
    sx, sy, sz = SUMMIT_ASTROLABE
    add_prism("AstroDais", (sx, sy, sz - 0.6), 4.2, 4.0, 1.2, 12, m_path, c_asc, top_scale=0.90)
    add_torus("AstroRing0", (sx, sy, sz + 4.4), 3.4, 0.30, m_gold, c_asc, rot=(1.15, 0.25, 0.0))
    add_torus("AstroRing1", (sx, sy, sz + 4.4), 2.5, 0.26, m_gold_emit, c_asc, rot=(0.45, 1.18, 0.35))
    add_sphere("AstroCore", (sx, sy, sz + 4.4), (0.92, 0.92, 0.92), m_gold_emit, c_asc, 12, 8)
    c_beam = get_or_make_col("Stage_Ascended_Beam")
    add_prism("SummitBeam", (sx, sy, sz + 4.8), 0.72, 0.72, 8.6, 10, m_beam, c_beam, top_scale=0.08)
    add_prism("SummitBeamTip", (sx, sy, sz + 4.8), 0.38, 0.38, 10.2, 10, m_beam, c_beam, top_scale=0.04)

    # SkyPortal (29.8, 12.2, 24.5) grounded on solid plinth
    px, py, pz = SKY_PORTAL
    add_box("SkyPortalPlinth", (px, py, pz - 3.6), (4.8, 3.6, 1.8), m_lime_mid, c_asc)
    add_beam_between("SkyPortalLegL", (px - 1.4, py, pz - 3.0), (px - 1.2, py, pz - 1.8), 0.72, 0.72, m_parapet, c_asc)
    add_beam_between("SkyPortalLegR", (px + 1.4, py, pz - 3.0), (px + 1.2, py, pz - 1.8), 0.72, 0.72, m_parapet, c_asc)
    add_torus("SkyPortalFrame", (px, py, pz), 2.95, 0.42, m_lime, c_asc, rot=(math.pi * 0.5, 0.0, -0.35))
    add_prism_oriented("SkyPortalDisc", (px, py, pz), 2.45, 2.45, 0.32, 16,
                       (math.pi * 0.5, 0.0, -0.35), m_portal_glow, c_asc)

    # SkyMazeTower (36.5, 17.5, 20.5) on sculpted rock terrace
    mx, my, mz = SKY_MAZE_TOWER
    add_sphere("MazeRock", (mx, my, mz - 3.0), (5.8, 5.2, 4.2), m_lime_mid, c_asc, 12, 7)
    add_prism("MazeTerrace", (mx, my, mz - 0.5), 5.6, 5.0, 1.35, 12, m_grass, c_asc, top_scale=0.96)
    add_prism("MazeTowerPlinth", (mx, my, mz + 0.45), 3.35, 3.35, 0.90, 12, m_lime_mid, c_asc, top_scale=0.92)
    add_prism("MazeTowerBody", (mx, my, mz + 0.8), 2.95, 2.95, 7.6, 12, m_path, c_asc, top_scale=0.78)
    add_prism("MazeCollarLow", (mx, my, mz + 1.45), 3.16, 3.16, 0.42, 12, m_gold, c_asc, top_scale=0.96)
    add_prism("MazeCollarMid", (mx, my, mz + 4.75), 2.82, 2.82, 0.42, 12, m_teal, c_asc, top_scale=0.96)
    add_prism("MazeCollarTop", (mx, my, mz + 7.95), 2.66, 2.66, 0.46, 12, m_lime_mid, c_asc, top_scale=1.06)
    for ri in range(4):
        ra = ri * (math.pi * 0.5) + 0.35
        rc, rs = math.cos(ra), math.sin(ra)
        add_box(f"MazeRib_{ri}", (mx + rc * 2.62, my + rs * 2.62, mz + 4.45),
                (0.70, 0.50, 6.6), m_lime_mid, c_asc, rot=(0.0, 0.0, ra))
        wa = ra + math.pi * 0.25
        wc, ws = math.cos(wa), math.sin(wa)
        add_box(f"MazeWindow_{ri}", (mx + wc * 2.48, my + ws * 2.48, mz + 5.55),
                (0.28, 0.48, 2.25), m_portal_glow, c_asc, rot=(0.0, 0.0, wa))
    for si in range(9):
        t0, t1 = si / 9.0, (si + 1) / 9.0
        a0, a1 = -1.6 + t0 * 5.2, -1.6 + t1 * 5.2
        r0, r1 = 2.96 - 0.58 * t0, 2.96 - 0.58 * t1
        p0 = (mx + math.cos(a0) * r0, my + math.sin(a0) * r0, mz + 1.65 + t0 * 6.0)
        p1 = (mx + math.cos(a1) * r1, my + math.sin(a1) * r1, mz + 1.65 + t1 * 6.0)
        add_beam_between(f"MazeSpiral_{si}", p0, p1, 0.22, 0.22, m_gold, c_asc)
    add_prism("MazeTowerRoof", (mx, my, mz + 8.35), 3.15, 3.15, 2.65, 12, m_gold, c_asc, top_scale=0.14)

    # SOLID CONTINUOUS arched stone viaduct bridge linking sky_portal plinth DIRECTLY into sky_maze_tower!
    add_arched_bridge("SkyPortalBridge", (px + 1.2, py + 0.5, pz - 3.1), (mx - 2.2, my - 1.4, mz + 0.5),
                      3.2, 0.72, 3, m_path, m_lime_mid, c_asc, pier_drop=3.8)

    # Bold evenly-spaced dotted cannon arc tracer beads sweeping gracefully into SkyPortal disc face
    cannon_aims = [(0.32, 0.42), (0.28, 0.44), (1.15, 0.62), (1.24, 0.64)]
    muzzles = []
    for (cx_, cy_, cz_), (cyaw, cpitch) in zip(CANNON_POSITIONS, cannon_aims):
        fwd_c = Vector((math.cos(cyaw) * math.cos(cpitch), math.sin(cyaw) * math.cos(cpitch), math.sin(cpitch)))
        muzzles.append(Vector((cx_, cy_, cz_ + 0.55)) + fwd_c * 2.82)
    add_arc_tracers("Arc0", muzzles[0], (px - 2.15, py - 0.45, pz + 1.35), 6.6, 8, m_tracer, c_asc, radius=0.45)
    add_arc_tracers("Arc1", muzzles[1], (px - 1.45, py - 0.15, pz + 0.48), 4.6, 7, m_tracer, c_asc, radius=0.43)
    add_arc_tracers("Arc2", muzzles[2], (px - 5.20, py - 3.20, pz - 4.20), 4.2, 6, m_tracer, c_asc, radius=0.45, lateral_bow=(0.8, -0.6), end_frac=0.58)
    add_arc_tracers("Arc3", muzzles[3], (px - 4.00, py - 3.20, pz - 5.60), 4.6, 6, m_tracer, c_asc, radius=0.43, lateral_bow=(1.4, -1.0), end_frac=0.58)

    return {"early": c_early, "mid": c_mid, "late": c_late, "ascended": c_asc, "beam": c_beam}


def set_stage_visibility(cols, stage_name):
    cutoff = STAGE_ORDER[stage_name]
    for st, col in cols.items():
        show = STAGE_ORDER.get(st, STAGE_ORDER["ascended"]) <= cutoff
        col.hide_render = not show
        col.hide_viewport = not show


def build_sky_solarpunk():
    """Crisp daylight cerulean sky (#4B93D4 -> #C4E4F8) mapped to downward-pitched hero rays."""
    world = bpy.data.worlds.new("SkySolarpunk")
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
    ramp.color_ramp.elements[0].color = srgb_to_linear((196 / 255, 228 / 255, 248 / 255))
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = srgb_to_linear((75 / 255, 147 / 255, 212 / 255))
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

    # Key sunlight (front-left high angle for warm sunlit amphitheater shading)
    sun_data = bpy.data.lights.new("SunKey", type="SUN")
    sun_data.energy = 2.6
    sun_data.color = (1.0, 0.96, 0.88)
    sun_data.angle = math.radians(2.0)
    sun_obj = bpy.data.objects.new("SunKey", sun_data)
    sun_obj.rotation_euler = (math.radians(52), math.radians(-16), math.radians(-28))
    bpy.context.scene.collection.objects.link(sun_obj)

    # Crisp Freestyle dark ink outlines (exclude soft-fading beam collection)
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
    ls.linestyle.color = (0.11, 0.14, 0.18)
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
    build_sky_solarpunk()
    scene = bpy.context.scene
    setup_lighting_and_render(scene, HERO_RENDER_W, HERO_RENDER_H, samples=48, freestyle_thickness=1.45)

    # Higher elevation pitch so mid-level spiral ramp sweeps cleanly across mountain face with beam headroom
    cam_hero = add_camera("CamHero", (3.5, -112.0, 44.0), (4.5, 1.5, 9.0), lens=36.5)
    cam_evo = add_camera("CamEvo", (3.6, -112.0, 44.0), (4.2, 1.5, 9.0), lens=42.5)
    cam_top = add_camera("CamTop", (3.0, 0.2, 100.0), (3.0, 0.2, 8.0), ortho=True, ortho_scale=100.0)

    if args.stage != "all":
        set_stage_visibility(cols, args.stage)
        png = os.path.join(TMP_DIR, f"stage_{args.stage}.png")
        render_to_png(scene, cam_hero, HERO_RENDER_W, HERO_RENDER_H, png, samples=48, thickness=1.45)
        im = Image.open(png).convert("RGB").resize((FINAL_W, FINAL_H), Image.Resampling.LANCZOS)
        save_jpeg_under_budget(im, os.path.join(OUT_DIR, f"option_a_{args.stage}.jpg"))
        return

    # 1. Hero (ascended)
    set_stage_visibility(cols, "ascended")
    hero_png = os.path.join(TMP_DIR, "hero.png")
    render_to_png(scene, cam_hero, HERO_RENDER_W, HERO_RENDER_H, hero_png, samples=48, thickness=1.45)

    # 2. TOP VIEW ortho inset (136x77) cleanly in upper-left sky corner
    top_png = os.path.join(TMP_DIR, "top.png")
    render_to_png(scene, cam_top, TOP_RENDER_W, TOP_RENDER_H, top_png, samples=24, thickness=1.15)

    hero_im = Image.open(hero_png).convert("RGB").resize((FINAL_W, FINAL_H), Image.Resampling.LANCZOS)
    in_w, in_h = 136, 77
    top_im = Image.open(top_png).convert("RGB").resize((in_w, in_h), Image.Resampling.LANCZOS)

    draw_h = ImageDraw.Draw(hero_im)
    ix, iy = 8, 8
    draw_h.rectangle([ix - 2, iy - 2, ix + in_w + 1, iy + in_h + 1], fill=(20, 30, 44))
    hero_im.paste(top_im, (ix, iy))
    font_sm = get_font(9)
    draw_h.rectangle([ix + 3, iy + 3, ix + 60, iy + 16], fill=(18, 30, 48))
    draw_h.text((ix + 6, iy + 4), "TOP VIEW", fill=(244, 249, 255), font=font_sm)
    save_jpeg_under_budget(hero_im, os.path.join(OUT_DIR, "option_a_hero.jpg"))

    # 3. 4-stage Evolution 2x2 grid (640x360) with tighter cam_evo framing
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
        pdraw.rectangle([6, 6, 6 + tw + 12, 24], fill=(20, 34, 54))
        pdraw.text((12, 8), label, fill=(246, 250, 255), font=font_b)
        panel_imgs.append(pim)

    sheet = Image.new("RGB", (FINAL_W, FINAL_H), (18, 28, 42))
    for pim, (px, py) in zip(panel_imgs, [(2, 2), (322, 2), (2, 181), (322, 181)]):
        sheet.paste(pim, (px, py))
    save_jpeg_under_budget(sheet, os.path.join(OUT_DIR, "option_a_evolution.jpg"))


if __name__ == "__main__":
    main()
