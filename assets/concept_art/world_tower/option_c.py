"""
World Tower — Option C: Aether Shipyard & Shoji Sanctum (Stepped Pagoda Sky-Docks)
==================================================================================
From-scratch Blender Python concept massing script (Blender 3.4 & 5.x compatible).

Grounded World Specs (GameConfig.luau / WorldGenerator.server.luau, SCALE = 0.01):
  - Ocean / Kill floor:       Z = 0.02
  - T1 Sunlit Basin:          Z = 0.24, 6x6 (2.88 m, half 1.44), RGB(224,194,146)
  - T2 Azure Aqueducts:       Z = 0.84, 7x7 (3.36 m, half 1.68), RGB(82,198,224)
  - T3 Clockwork Belfry:      Z = 1.52, 8x8 (3.84 m, half 1.92), RGB(172,168,214)
  - T4 Aether Shipyard:       Z = 2.56, 9x9 (4.32 m, half 2.16), RGB(242,142,72)
  - T5 Sun-Astrolabe:         Z = 4.04, 9x9 (4.32 m, half 2.16), RGB(255,216,78)
  - Harbor Promenade Ring:    R = 2.38, Z = 0.24, width 0.18, West (-X) causeway
  - Sun-Astrolabe Crown:      center (0, 0, 7.76), Cradle R=1.24, Outer R=1.28,
                              Meridian R=1.02, Inner R=0.76, Sun d=0.32, 4 Moons
"""

import os
import sys
import math
import json
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

OUT_DIR = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------------------
# Compatibility helpers (Blender 3.4 & 5.x)
# ---------------------------------------------------------------------------
def set_bsdf(bsdf, names, value):
    for n in (names if isinstance(names, (list, tuple)) else [names]):
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return bsdf.inputs[n]
    return None


def safe_auto_smooth(mesh, angle_deg=38.0):
    if hasattr(mesh, "use_auto_smooth"):
        mesh.use_auto_smooth = True
        if hasattr(mesh, "auto_smooth_angle"):
            mesh.auto_smooth_angle = math.radians(angle_deg)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_or_create_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def set_smooth(obj, smooth=True):
    me = obj.data
    if not me or not hasattr(me, "polygons"):
        return
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    me.update()


def make_obj(name, bm, mat, col, smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    if smooth:
        safe_auto_smooth(me, 38.0)
    return obj


# ---------------------------------------------------------------------------
# Procedural Materials — Cedar, Vermilion Lacquer, Shoji, Slate Tile, Canvas
# ---------------------------------------------------------------------------
def build_materials():
    mats = {}

    def pbr(name, color, rough=0.55, metal=0.0, spec=0.5, noise_scale=20.0,
            noise_var=0.05, bump_str=0.05, coat=0.0, emission=None, em_str=0.0):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        if noise_var > 0:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = noise_scale
            noise.inputs["Detail"].default_value = 5.0
            noise.inputs["Roughness"].default_value = 0.6
            nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position = 0.25
            ramp.color_ramp.elements[0].color = (max(0, color[0] - noise_var), max(0, color[1] - noise_var), max(0, color[2] - noise_var), 1.0)
            ramp.color_ramp.elements[1].position = 0.75
            ramp.color_ramp.elements[1].color = (min(1, color[0] + noise_var), min(1, color[1] + noise_var), min(1, color[2] + noise_var), 1.0)
            nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

            if bump_str > 0:
                bump = nt.nodes.new("ShaderNodeBump")
                bump.inputs["Strength"].default_value = bump_str
                bump.inputs["Distance"].default_value = 0.015
                nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
                nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        else:
            bsdf.inputs["Base Color"].default_value = (*color, 1.0)

        set_bsdf(bsdf, "Roughness", rough)
        set_bsdf(bsdf, "Metallic", metal)
        set_bsdf(bsdf, ["Specular IOR Level", "Specular"], spec)
        if coat > 0:
            set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], coat)
        if emission is not None and em_str > 0:
            set_bsdf(bsdf, ["Emission Color", "Emission"], (*emission, 1.0))
            set_bsdf(bsdf, "Emission Strength", em_str)
        mats[name] = mat
        return mat

    pbr("cedar_wood", (0.37, 0.20, 0.11), rough=0.68, noise_scale=22.0, noise_var=0.06, bump_str=0.07)
    pbr("cedar_dark", (0.14, 0.09, 0.07), rough=0.62, noise_scale=26.0, noise_var=0.04, bump_str=0.05)
    pbr("vermilion", (0.76, 0.15, 0.11), rough=0.30, spec=0.62, coat=0.45, noise_scale=24.0, noise_var=0.04, bump_str=0.025)
    pbr("roof_slate", (0.16, 0.23, 0.30), rough=0.46, spec=0.55, coat=0.18, noise_scale=30.0, noise_var=0.04, bump_str=0.06)
    pbr("stone_granite", (0.58, 0.56, 0.52), rough=0.72, noise_scale=16.0, noise_var=0.06, bump_str=0.10)
    pbr("stone_dark", (0.34, 0.33, 0.31), rough=0.78, noise_scale=18.0, noise_var=0.05, bump_str=0.12)
    pbr("gold_leaf", (0.90, 0.70, 0.24), rough=0.26, metal=0.92, spec=0.75, noise_scale=34.0, noise_var=0.04, bump_str=0.02)
    pbr("canvas_cream", (0.91, 0.85, 0.73), rough=0.78, noise_scale=28.0, noise_var=0.05, bump_str=0.05)
    pbr("rope_hemp", (0.56, 0.44, 0.28), rough=0.88, noise_var=0.04, bump_str=0.06)

    # Glowing shoji washi paper
    pbr("shoji_glow", (0.99, 0.90, 0.70), rough=0.55, noise_var=0.03,
        emission=(1.0, 0.82, 0.48), em_str=3.2)

    # Grounded tier deck materials (exact RGB / 255)
    pbr("tier1_deck", (224 / 255.0, 194 / 255.0, 146 / 255.0), rough=0.60, noise_scale=18.0, noise_var=0.05, bump_str=0.06)
    pbr("tier2_deck", (82 / 255.0, 198 / 255.0, 224 / 255.0), rough=0.30, spec=0.6, coat=0.35, noise_scale=20.0, noise_var=0.04, bump_str=0.04)
    pbr("tier3_deck", (172 / 255.0, 168 / 255.0, 214 / 255.0), rough=0.45, noise_scale=18.0, noise_var=0.04, bump_str=0.05)
    pbr("tier4_deck", (242 / 255.0, 142 / 255.0, 72 / 255.0), rough=0.48, noise_scale=18.0, noise_var=0.05, bump_str=0.05)
    pbr("tier5_deck", (255 / 255.0, 216 / 255.0, 78 / 255.0), rough=0.30, metal=0.28, coat=0.25, noise_scale=20.0, noise_var=0.04, bump_str=0.04)

    pbr("sun_core", (1.0, 0.90, 0.50), rough=0.14, noise_var=0.0, emission=(1.0, 0.84, 0.38), em_str=8.2)
    pbr("moon_pearl", (0.94, 0.92, 0.86), rough=0.20, metal=0.15, coat=0.45, noise_var=0.0, emission=(0.95, 0.86, 0.68), em_str=1.6)

    # Reflective coastal turquoise ocean with radial harbor ripple/foam variation
    ocean = bpy.data.materials.new("ocean")
    ocean.use_nodes = True
    nt = ocean.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    vlen = nt.nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], vlen.inputs[0])

    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.58
    n1.inputs["Detail"].default_value = 5.0
    n1.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 3.5
    n2.inputs["Detail"].default_value = 6.0
    n2.inputs["Roughness"].default_value = 0.60
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    mix_n = nt.nodes.new("ShaderNodeMixRGB")
    mix_n.inputs["Fac"].default_value = 0.42
    nt.links.new(n1.outputs["Fac"], mix_n.inputs["Color1"])
    nt.links.new(n2.outputs["Fac"], mix_n.inputs["Color2"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.055
    nt.links.new(mix_n.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 1.8
    map_r.inputs["From Max"].default_value = 18.0
    nt.links.new(vlen.outputs["Value"], map_r.inputs["Value"])

    d_ramp = nt.nodes.new("ShaderNodeValToRGB")
    d_ramp.color_ramp.elements[0].position = 0.0
    d_ramp.color_ramp.elements[0].color = (0.09, 0.54, 0.64, 1.0)
    em = d_ramp.color_ramp.elements.new(0.24)
    em.color = (0.06, 0.40, 0.56, 1.0)
    d_ramp.color_ramp.elements[2].position = 0.85
    d_ramp.color_ramp.elements[2].color = (0.04, 0.24, 0.44, 1.0)
    nt.links.new(map_r.outputs["Result"], d_ramp.inputs["Fac"])

    f_sub = nt.nodes.new("ShaderNodeMath")
    f_sub.operation = "SUBTRACT"
    f_sub.inputs[1].default_value = 2.40
    nt.links.new(vlen.outputs["Value"], f_sub.inputs[0])
    f_abs = nt.nodes.new("ShaderNodeMath")
    f_abs.operation = "ABSOLUTE"
    nt.links.new(f_sub.outputs["Value"], f_abs.inputs[0])
    f_ns = nt.nodes.new("ShaderNodeMath")
    f_ns.operation = "MULTIPLY"
    f_ns.inputs[1].default_value = 0.28
    nt.links.new(n2.outputs["Fac"], f_ns.inputs[0])
    f_add = nt.nodes.new("ShaderNodeMath")
    f_add.operation = "ADD"
    nt.links.new(f_abs.outputs["Value"], f_add.inputs[0])
    nt.links.new(f_ns.outputs["Value"], f_add.inputs[1])

    f_ramp = nt.nodes.new("ShaderNodeValToRGB")
    f_ramp.color_ramp.elements[0].position = 0.13
    f_ramp.color_ramp.elements[0].color = (0.86, 0.94, 0.96, 1.0)
    f_ramp.color_ramp.elements[1].position = 0.35
    f_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(f_add.outputs["Value"], f_ramp.inputs["Fac"])

    cmix = nt.nodes.new("ShaderNodeMixRGB")
    nt.links.new(f_ramp.outputs["Color"], cmix.inputs["Fac"])
    nt.links.new(d_ramp.outputs["Color"], cmix.inputs["Color1"])
    cmix.inputs["Color2"].default_value = (0.86, 0.94, 0.96, 1.0)

    hz_map = nt.nodes.new("ShaderNodeMapRange")
    hz_map.inputs["From Min"].default_value = 26.0
    hz_map.inputs["From Max"].default_value = 128.0
    hz_map.clamp = True
    nt.links.new(vlen.outputs["Value"], hz_map.inputs["Value"])

    hz_mix = nt.nodes.new("ShaderNodeMixRGB")
    hz_mix.blend_type = "MIX"
    nt.links.new(hz_map.outputs["Result"], hz_mix.inputs["Fac"])
    nt.links.new(cmix.outputs["Color"], hz_mix.inputs["Color1"])
    hz_mix.inputs["Color2"].default_value = (0.86, 0.80, 0.74, 1.0)
    nt.links.new(hz_mix.outputs["Color"], bsdf.inputs["Base Color"])

    r_mix = nt.nodes.new("ShaderNodeMapRange")
    r_mix.inputs["From Min"].default_value = 26.0
    r_mix.inputs["From Max"].default_value = 128.0
    r_mix.inputs["To Min"].default_value = 0.13
    r_mix.inputs["To Max"].default_value = 0.92
    r_mix.clamp = True
    nt.links.new(vlen.outputs["Value"], r_mix.inputs["Value"])
    nt.links.new(r_mix.outputs["Result"], bsdf.inputs["Roughness"])

    em_mix = nt.nodes.new("ShaderNodeMapRange")
    em_mix.inputs["From Min"].default_value = 32.0
    em_mix.inputs["From Max"].default_value = 128.0
    em_mix.inputs["To Min"].default_value = 0.0
    em_mix.inputs["To Max"].default_value = 0.88
    em_mix.clamp = True
    nt.links.new(vlen.outputs["Value"], em_mix.inputs["Value"])
    set_bsdf(bsdf, ["Emission Color", "Emission"], (0.86, 0.80, 0.74, 1.0))
    nt.links.new(em_mix.outputs["Result"], bsdf.inputs["Emission Strength"])

    set_bsdf(bsdf, ["Specular IOR Level", "Specular"], 0.65)
    set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], 0.35)
    mats["ocean"] = ocean
    return mats


# ---------------------------------------------------------------------------
# Geometry Helpers
# ---------------------------------------------------------------------------
def add_box(bm, center, size, rot_z=0.0):
    m = Matrix.Translation(center) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def add_strut(bm, p0, p1, radius, segs=8):
    vec = p1 - p0
    length = vec.length
    if length < 1e-4:
        return
    q = Vector((0, 0, 1)).rotation_difference(vec.normalized())
    m = Matrix.Translation(0.5 * (p0 + p1)) @ q.to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=radius, radius2=radius, depth=length, matrix=m)


def add_beveled_box(name, center, size, mat, col, rot=(0, 0, 0), bevel=0.012):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    obj = make_obj(name, bm, mat, col, smooth=False)
    obj.location = center
    obj.rotation_euler = rot
    return obj


def add_ring_band(name, z, r_in, r_out, height, mat, col, segs=48):
    bm = bmesh.new()
    z0, z1 = z - height * 0.5, z + height * 0.5
    rings = []
    for i in range(segs):
        a = math.tau * i / segs
        ca, sa = math.cos(a), math.sin(a)
        rings.append((
            bm.verts.new((r_in * ca, r_in * sa, z0)),
            bm.verts.new((r_out * ca, r_out * sa, z0)),
            bm.verts.new((r_out * ca, r_out * sa, z1)),
            bm.verts.new((r_in * ca, r_in * sa, z1)),
        ))
    for i in range(segs):
        a = rings[i]
        b = rings[(i + 1) % segs]
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((a[k], b[k], b[k2], a[k2]))
    return make_obj(name, bm, mat, col, smooth=True)


def add_torus(name, center, major_r, minor_r, mat, col, major_segs=64, minor_segs=12, rot=(0, 0, 0)):
    bm = bmesh.new()
    verts = []
    for i in range(major_segs):
        u = math.tau * i / major_segs
        cu, su = math.cos(u), math.sin(u)
        ring = []
        for j in range(minor_segs):
            v = math.tau * j / minor_segs
            cv, sv = math.cos(v), math.sin(v)
            r = major_r + minor_r * cv
            ring.append(bm.verts.new((r * cu, r * su, minor_r * sv)))
        verts.append(ring)
    for i in range(major_segs):
        i2 = (i + 1) % major_segs
        for j in range(minor_segs):
            j2 = (j + 1) % minor_segs
            bm.faces.new((verts[i][j], verts[i2][j], verts[i2][j2], verts[i][j2]))
    obj = make_obj(name, bm, mat, col, smooth=True)
    obj.location = center
    obj.rotation_euler = rot
    return obj


def add_ribbon(name, pts, width, thickness, mat, col, smooth=True, side_hint=None):
    bm = bmesh.new()
    rings = []
    n_pts = len(pts)
    prev_side = None
    for i, p in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        if side_hint is not None:
            s = side_hint - tang * side_hint.dot(tang)
            if s.length < 1e-4:
                s = prev_side if prev_side is not None else Vector((1, 0, 0))
            side = s.normalized()
        elif prev_side is not None:
            s = prev_side - tang * prev_side.dot(tang)
            side = s.normalized() if s.length > 1e-4 else prev_side
        else:
            side = tang.cross(Vector((0, 0, 1)))
            if side.length < 1e-4:
                side = tang.cross(Vector((1, 0, 0)))
            side.normalize()
        prev_side = side
        up = side.cross(tang).normalized()
        hw, ht = width * 0.5, thickness * 0.5
        rings.append((
            bm.verts.new(p - side * hw - up * ht),
            bm.verts.new(p + side * hw - up * ht),
            bm.verts.new(p + side * hw + up * ht),
            bm.verts.new(p - side * hw + up * ht),
        ))
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((a[k], b[k], b[k2], a[k2]))
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return make_obj(name, bm, mat, col, smooth=smooth)


def add_dougong_pad(name, center, w, d, deck_mat, mats, col, rot_z=0.0):
    """Sky-dock wing pad supported by bold stepped dougong timber corbel brackets underneath."""
    cx, cy, z_top = center
    add_beveled_box(f"{name}_Deck", (cx, cy, z_top - 0.035), (w, d, 0.07), deck_mat, col, rot=(0, 0, rot_z), bevel=0.008)
    # Stepped dougong timber corbel bracket stack beneath pad
    bm_d = bmesh.new()
    for lvl, (sc, hh) in enumerate(((0.94, 0.055), (0.76, 0.065), (0.58, 0.075), (0.40, 0.085))):
        zz = z_top - 0.09 - lvl * 0.068
        add_box(bm_d, (cx, cy, zz), (w * sc, d * sc, hh), rot_z=rot_z)
        # Cross bracket arm
        if lvl in (0, 2):
            add_box(bm_d, (cx, cy, zz), (w * (sc + 0.14), d * 0.22, hh * 0.8), rot_z=rot_z)
            add_box(bm_d, (cx, cy, zz), (w * 0.22, d * (sc + 0.14), hh * 0.8), rot_z=rot_z)
    make_obj(f"{name}_Dougong", bm_d, mats["cedar_wood"], col, smooth=False)


def add_pagoda_roof(bm, cx, cy, z_base, half_w, height, curve_lift=0.08):
    """4-sided swept curved pagoda roof shell."""
    rings = []
    steps = 5
    for s in range(steps + 1):
        t = s / steps
        r = half_w * (1.0 - 0.82 * t)
        zz = z_base + height * (t ** 1.35) + curve_lift * ((1.0 - t) ** 2.2)
        c0 = bm.verts.new((cx - r, cy - r, zz))
        c1 = bm.verts.new((cx + r, cy - r, zz))
        c2 = bm.verts.new((cx + r, cy + r, zz))
        c3 = bm.verts.new((cx - r, cy + r, zz))
        rings.append((c0, c1, c2, c3))
    for s in range(steps):
        a, b = rings[s], rings[s + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    bm.faces.new(rings[-1])


def add_pagoda_lantern_tower(name, x, y, top_z, tiers_n, mats, col):
    """Stacked pagoda beacon lantern with SOLID continuous timber core framing & dark cedar lattice mullions."""
    # Broad stone island foundation in ocean
    add_beveled_box(f"{name}_Island", (x, y, 0.14), (1.06, 1.06, 0.28), mats["stone_granite"], col, bevel=0.03)
    add_beveled_box(f"{name}_Plinth", (x, y, 0.34), (0.82, 0.82, 0.16), mats["stone_dark"], col, bevel=0.02)

    body_bot = 0.42
    body_top = top_z - 0.62
    total_h = body_top - body_bot
    story_h = total_h / tiers_n

    # SOLID continuous corner posts + per-story recessed core (so upper shoji lanterns glow brightly!)
    bm_frame = bmesh.new()
    core_w = 0.56
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_box(bm_frame, (x + sx * core_w * 0.44, y + sy * core_w * 0.44, body_bot + total_h * 0.5), (0.068, 0.068, total_h + 0.08))

    bm_shoji = bmesh.new()
    bm_mull = bmesh.new()
    bm_roof = bmesh.new()
    bm_ver = bmesh.new()

    for i in range(tiers_n):
        z0 = body_bot + i * story_h
        z1 = z0 + story_h
        w_story = 0.56 - 0.025 * i
        # Recessed dark inner core strictly inside this story's glowing shoji skin
        add_box(bm_frame, (x, y, z0 + story_h * 0.5), (w_story * 0.78, w_story * 0.78, story_h + 0.02))
        # Glowing shoji window panels projecting cleanly past the recessed core
        add_box(bm_shoji, (x, y, z0 + story_h * 0.46), (w_story * 0.96, w_story * 0.96, story_h * 0.68))
        # Crisp dark cedar lattice mullions proud of shoji (+0.012 m clearance)
        for m_off in (-0.12, 0.0, 0.12):
            add_box(bm_mull, (x + m_off, y, z0 + story_h * 0.46), (0.020, w_story * 1.00, story_h * 0.70))
            add_box(bm_mull, (x, y + m_off, z0 + story_h * 0.46), (w_story * 1.00, 0.020, story_h * 0.70))
        for hz in (z0 + story_h * 0.28, z0 + story_h * 0.46, z0 + story_h * 0.64):
            add_box(bm_mull, (x, y, hz), (w_story * 1.02, w_story * 1.02, 0.020))

        # Vermilion lacquer balcony rail collar
        add_box(bm_ver, (x, y, z0 + 0.06), (w_story * 1.24, w_story * 1.24, 0.06))
        # Flaring curved slate-blue pagoda roof eaves per story
        add_pagoda_roof(bm_roof, x, y, z1 - 0.14, half_w=w_story * 0.94, height=0.22, curve_lift=0.06)

    make_obj(f"{name}_TimberCore", bm_frame, mats["cedar_dark"], col, smooth=False)

    # Grand top crown roof & gilded finial
    add_pagoda_roof(bm_roof, x, y, body_top - 0.06, half_w=0.62, height=0.40, curve_lift=0.09)
    make_obj(f"{name}_Shoji", bm_shoji, mats["shoji_glow"], col, smooth=False)
    make_obj(f"{name}_Mullions", bm_mull, mats["cedar_dark"], col, smooth=False)
    make_obj(f"{name}_Vermilion", bm_ver, mats["vermilion"], col, smooth=False)
    roof_obj = make_obj(f"{name}_Roofs", bm_roof, mats["roof_slate"], col, smooth=False)
    mod = roof_obj.modifiers.new("Solid", "SOLIDIFY")
    mod.thickness = 0.032

    bm_fin = bmesh.new()
    bmesh.ops.create_cone(bm_fin, cap_ends=True, segments=12, radius1=0.045, radius2=0.008, depth=0.34,
                          matrix=Matrix.Translation((x, y, body_top + 0.48)))
    make_obj(f"{name}_Finial", bm_fin, mats["gold_leaf"], col, smooth=True)


def add_torii_sky_bridge(name, p_start, p_end, width, mats, col, support_z=None):
    """Sweeping arched vermilion torii sky-bridge connecting exact source/dest pad coords."""
    segs = 12
    pts = []
    for i in range(segs + 1):
        t = i / segs
        p = p_start.lerp(p_end, t)
        p.z += 0.12 * math.sin(t * math.pi)
        pts.append(p)
    add_ribbon(f"{name}_Deck", pts, width, 0.055, mats["cedar_wood"], col, smooth=True)
    horiz = Vector((p_end.x - p_start.x, p_end.y - p_start.y, 0.0))
    if horiz.length > 1e-4:
        side = horiz.normalized().cross(Vector((0, 0, 1))).normalized()
        for idx_s, sgn in enumerate((-1.0, 1.0)):
            rpts = [p + side * (sgn * width * 0.48) + Vector((0, 0, 0.08)) for p in pts]
            add_ribbon(f"{name}_Rail_{idx_s}", rpts, 0.032, 0.085, mats["vermilion"], col, smooth=True)
        # Overhead miniature torii arch at midpoint
        pm = pts[segs // 2]
        bm_t = bmesh.new()
        for sgn in (-1.0, 1.0):
            add_strut(bm_t, pm + side * (sgn * width * 0.50), pm + side * (sgn * width * 0.50) + Vector((0, 0, 0.46)), 0.026, segs=8)
        add_strut(bm_t, pm - side * (width * 0.72) + Vector((0, 0, 0.46)), pm + side * (width * 0.72) + Vector((0, 0, 0.46)), 0.030, segs=8)
        make_obj(f"{name}_Torii", bm_t, mats["vermilion"], col, smooth=False)
    if support_z is not None:
        bm_p = bmesh.new()
        for frac in (0.33, 0.67):
            p = pts[int(frac * segs)]
            if p.z - support_z > 0.08:
                add_strut(bm_p, Vector((p.x, p.y, support_z)), p, 0.036, segs=8)
        make_obj(f"{name}_Piers", bm_p, mats["cedar_dark"], col, smooth=False)


def add_sculpted_airship(name, dock_edge_pt, yaw_rad, mats, col, scale=1.0):
    """Multi-ribbed paneled cream-and-vermilion sky-airship with keel gondola, tail fins, propeller, rigging & solid gangplank."""
    rot_m = Matrix.Rotation(yaw_rad, 4, "Z")
    fwd = (rot_m @ Vector((1, 0, 0))).normalized()
    side = (rot_m @ Vector((0, 1, 0))).normalized()

    # Center hull parallel to dock edge, offset comfortably outward
    ship_len = 1.68 * scale
    hull_r = 0.30 * scale
    # Place ship center so gondola deck is reachable by a flush continuous gangplank
    gondola_offset = 0.72 * scale
    ship_c = dock_edge_pt + side * gondola_offset + Vector((0, 0, 0.56 * scale))

    # 1. Streamlined teardrop dirigible envelope with circumferential dark fabric rib bands
    bm_hull = bmesh.new()
    bm_ribs = bmesh.new()
    bm_stripe = bmesh.new()
    u_segs, v_segs = 28, 22
    rings = []
    for i in range(u_segs + 1):
        t = i / u_segs
        x_loc = (t - 0.5) * ship_len
        # Classic dirigible profile: blunt nose (+X), gently tapering stern (-X)
        prof = math.sin(t * math.pi) ** 0.72 * (0.72 + 0.36 * (1.0 - t) ** 0.55)
        r_cur = max(0.015, hull_r * prof)
        ring = []
        for j in range(v_segs):
            a = math.tau * j / v_segs
            # Slight faceted paneling ripple between ribs
            rib_mod = 1.0 - 0.03 * abs(math.sin(t * math.pi * 6.0))
            p_loc = Vector((x_loc, r_cur * rib_mod * math.cos(a), r_cur * rib_mod * math.sin(a)))
            ring.append(bm_hull.verts.new(ship_c + (rot_m @ p_loc)))
        rings.append(ring)

        # Circumferential dark fabric rib band every 5th station
        if i in (4, 9, 14, 19, 24):
            for j in range(v_segs):
                a = math.tau * j / v_segs
                a2 = math.tau * (j + 1) / v_segs
                p0 = ship_c + (rot_m @ Vector((x_loc, (r_cur + 0.012) * math.cos(a), (r_cur + 0.012) * math.sin(a))))
                p1 = ship_c + (rot_m @ Vector((x_loc, (r_cur + 0.012) * math.cos(a2), (r_cur + 0.012) * math.sin(a2))))
                add_strut(bm_ribs, p0, p1, 0.014 * scale, segs=6)

    for i in range(u_segs):
        for j in range(v_segs):
            j2 = (j + 1) % v_segs
            bm_hull.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]))

    # Vermilion dorsal stripe & nose cap
    nose_p = ship_c + fwd * (ship_len * 0.48)
    m_nose = Matrix.Translation(nose_p) @ rot_m @ Matrix.Rotation(math.radians(90), 4, "Y")
    bmesh.ops.create_cone(bm_stripe, cap_ends=True, segments=16, radius1=0.14 * scale, radius2=0.02 * scale, depth=0.22 * scale, matrix=m_nose)

    # Vertical & horizontal tail fins with vermilion trim
    stern_c = ship_c - fwd * (ship_len * 0.36)
    for f_rot in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
        m_fin = Matrix.Translation(stern_c) @ rot_m @ Matrix.Rotation(f_rot, 4, "X") @ Matrix.Translation((0, 0, hull_r * 0.92)) @ Matrix.Diagonal((0.36 * scale, 0.028 * scale, 0.28 * scale, 1.0))
        bmesh.ops.create_cube(bm_stripe, size=1.0, matrix=m_fin)

    make_obj(f"{name}_Envelope", bm_hull, mats["canvas_cream"], col, smooth=True)
    make_obj(f"{name}_RibBands", bm_ribs, mats["cedar_dark"], col, smooth=False)
    make_obj(f"{name}_VermilionTrim", bm_stripe, mats["vermilion"], col, smooth=False)

    # 2. Wooden keel gondola slung cleanly beneath envelope
    gond_c = ship_c - Vector((0, 0, hull_r + 0.25 * scale))
    gond_len, gond_w, gond_h = 0.88 * scale, 0.28 * scale, 0.18 * scale
    add_beveled_box(f"{name}_Gondola", gond_c, (gond_len, gond_w, gond_h), mats["cedar_wood"], col, rot=(0, 0, yaw_rad), bevel=0.015)
    # Gondola glowing cabin windows
    add_beveled_box(f"{name}_CabinGlow", gond_c + Vector((0, 0, 0.03 * scale)), (gond_len * 0.62, gond_w * 1.02, gond_h * 0.42),
                    mats["shoji_glow"], col, rot=(0, 0, yaw_rad), bevel=0.004)
    # Stern 4-blade wooden propeller
    prop_c = gond_c - fwd * (gond_len * 0.54)
    bm_prop = bmesh.new()
    for pa in (0.0, math.pi * 0.5):
        mp = Matrix.Translation(prop_c) @ rot_m @ Matrix.Rotation(pa, 4, "X") @ Matrix.Diagonal((0.025 * scale, 0.24 * scale, 0.042 * scale, 1.0))
        bmesh.ops.create_cube(bm_prop, size=1.0, matrix=mp)
    make_obj(f"{name}_Propeller", bm_prop, mats["gold_leaf"], col, smooth=False)

    # Rigging cables connecting gondola to hull rib anchors
    bm_rig = bmesh.new()
    for sx in (-0.32, 0.0, 0.32):
        for sy in (-0.12, 0.12):
            p_g = gond_c + fwd * (sx * scale) + side * (sy * scale) + Vector((0, 0, gond_h * 0.45))
            p_h = ship_c + fwd * (sx * 1.3 * scale) + side * (sy * 1.8 * scale) - Vector((0, 0, hull_r * 0.72))
            add_strut(bm_rig, p_g, p_h, 0.009 * scale, segs=6)

    # Mooring ropes tied taut to T4 dock edge
    for sx in (-0.42, 0.42):
        p_ship = gond_c + fwd * (sx * scale) - side * (gond_w * 0.5)
        p_dock = dock_edge_pt + fwd * (sx * 0.9 * scale) + Vector((0, 0, 0.08))
        add_strut(bm_rig, p_ship, p_dock, 0.012, segs=6)
    make_obj(f"{name}_Rigging", bm_rig, mats["rope_hemp"], col, smooth=False)

    # 3. SOLID CONTINUOUS BOARDING GANGPLANK anchored flush onto BOTH T4 dock edge AND gondola deck!
    gond_deck_edge = gond_c - side * (gond_w * 0.45) + Vector((0, 0, gond_h * 0.46))
    dock_anchor = dock_edge_pt + Vector((0, 0, 0.01))
    add_ribbon(f"{name}_Gangplank", [dock_anchor, gond_deck_edge], 0.20, 0.045, mats["cedar_wood"], col, smooth=False)
    bm_gr = bmesh.new()
    for sgn in (-1.0, 1.0):
        off = fwd * (sgn * 0.095) + Vector((0, 0, 0.08))
        add_strut(bm_gr, dock_anchor + off, gond_deck_edge + off, 0.016, segs=6)
    make_obj(f"{name}_GangplankRails", bm_gr, mats["vermilion"], col, smooth=False)


def add_moon_gate_portal(x, y, mats, col):
    """Upgraded Moon-Gate portal: ONE continuous solid extruded stone arch with clean vertical keystone clearance."""
    r_mid = 0.54
    arch_w = 0.16   # radial thickness
    arch_d = 0.30   # X depth
    r_in = r_mid - arch_w * 0.5
    r_out = r_mid + arch_w * 0.5
    z_spring = 0.72
    z_impost_top = z_spring + 0.04  # arch legs embed +0.04 m deep into impost plinths!

    # Solid flared stone plinths + impost capitals flanking the West causeway
    for sgn in (-1, 1):
        py = y + sgn * r_mid
        add_beveled_box(f"MoonGate_PlinthBase_{sgn}", (x, py, 0.30), (0.40, 0.34, 0.16), mats["stone_dark"], col, bevel=0.018)
        add_beveled_box(f"MoonGate_PlinthShaft_{sgn}", (x, py, 0.53), (0.34, 0.24, 0.36), mats["stone_granite"], col, bevel=0.016)
        add_beveled_box(f"MoonGate_ImpostCap_{sgn}", (x, py, z_impost_top - 0.04), (0.42, 0.30, 0.08), mats["stone_dark"], col, bevel=0.014)

    # ONE continuous solid extruded curved arch mesh (clean outer/inner arc normals, zero wedges, zero twist!)
    bm_arch = bmesh.new()
    segs = 32
    hx = arch_d * 0.5
    rings = []
    arch_angles = [math.pi * (i / segs) for i in range(segs + 1)]
    for i, a in enumerate(arch_angles):
        if i == 0 or i == segs:
            y_in, z_in = y + r_in * math.cos(a), z_spring - 0.08
            y_out, z_out = y + r_out * math.cos(a), z_spring - 0.08
        else:
            y_in, z_in = y + r_in * math.cos(a), z_spring + r_in * math.sin(a)
            y_out, z_out = y + r_out * math.cos(a), z_spring + r_out * math.sin(a)
        rings.append((
            bm_arch.verts.new((x - hx, y_in, z_in)),
            bm_arch.verts.new((x + hx, y_in, z_in)),
            bm_arch.verts.new((x + hx, y_out, z_out)),
            bm_arch.verts.new((x - hx, y_out, z_out)),
        ))
    for i in range(len(rings) - 1):
        a0, b0 = rings[i], rings[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm_arch.faces.new((a0[k], b0[k], b0[k2], a0[k2]))
    bm_arch.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm_arch.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    bmesh.ops.recalc_face_normals(bm_arch, faces=bm_arch.faces[:])
    bmesh.ops.bevel(bm_arch, geom=bm_arch.edges[:], offset=0.008, segments=1, affect="EDGES", clamp_overlap=True)
    make_obj("MoonGate_ArchRing", bm_arch, mats["stone_granite"], col, smooth=True)

    # Dark granite keystone seated proud at arch apex WITH wide crisp shadow reveal below lintel!
    z_apex = z_spring + r_mid
    add_beveled_box("MoonGate_Keystone", (x, y, z_apex + 0.005), (arch_d + 0.04, 0.18, 0.18), mats["stone_dark"], col, bevel=0.014)

    # Two crisp flanking stone side pilasters & corbel brackets supporting the elevated lintel
    z_lintel_bot = z_apex + 0.225
    for sgn in (-1, 1):
        py = y + sgn * (r_out - 0.02)
        pil_h = z_lintel_bot - z_impost_top + 0.02
        add_beveled_box(f"MoonGate_SidePilaster_{sgn}", (x, py, z_impost_top + pil_h * 0.5 - 0.01),
                        (0.24, 0.13, pil_h), mats["stone_granite"], col, bevel=0.012)
        add_beveled_box(f"MoonGate_LintelBracket_{sgn}", (x, py, z_lintel_bot - 0.03),
                        (0.36, 0.19, 0.065), mats["stone_dark"], col, bevel=0.010)

    # Stepped capstone lintel + curved slate-blue eave roof cleanly elevated above keystone
    add_beveled_box("MoonGate_Lintel", (x, y, z_apex + 0.265), (0.44, 1.48, 0.08), mats["stone_dark"], col, bevel=0.015)
    add_beveled_box("MoonGate_EaveVermilion", (x, y, z_apex + 0.335), (0.50, 1.66, 0.055), mats["vermilion"], col, bevel=0.01)
    bm_mr = bmesh.new()
    add_pagoda_roof(bm_mr, x, y, z_apex + 0.335, half_w=0.34, height=0.22, curve_lift=0.05)
    mr_obj = make_obj("MoonGate_RoofCore", bm_mr, mats["roof_slate"], col, smooth=False)
    mr_obj.scale = (1.0, 2.62, 1.0)
    mr_obj.location = (0, y * (1.0 - 2.62), 0)


# ---------------------------------------------------------------------------
# Main Build — Option C
# ---------------------------------------------------------------------------
def build_option_c():
    clear_scene()
    mats = build_materials()

    col_env = get_or_create_collection("Environment")
    col_harbor = get_or_create_collection("Harbor")
    col_tiers = get_or_create_collection("Tiers")
    col_pagodas = get_or_create_collection("Pagoda_Lanterns")
    col_ships = get_or_create_collection("Sky_Airships")
    col_crown = get_or_create_collection("Astrolabe_Crown")

    # Circular Ocean disc at Z = 0.02 (R = 140 m, 64 radial segments — zero rectangular corners!)
    bm_oc = bmesh.new()
    segs_oc = 64
    radii_oc = [3.0, 6.0, 12.0, 24.0, 48.0, 80.0, 115.0, 140.0]
    v_center = bm_oc.verts.new((0.0, 0.0, 0.0))
    rings_oc = []
    for rad_oc in radii_oc:
        ring = [bm_oc.verts.new((rad_oc * math.cos(i * math.tau / segs_oc), rad_oc * math.sin(i * math.tau / segs_oc), 0.0)) for i in range(segs_oc)]
        rings_oc.append(ring)
    for i in range(segs_oc):
        i2 = (i + 1) % segs_oc
        bm_oc.faces.new((v_center, rings_oc[0][i], rings_oc[0][i2]))
    for ri in range(len(rings_oc) - 1):
        r0_v, r1_v = rings_oc[ri], rings_oc[ri + 1]
        for i in range(segs_oc):
            i2 = (i + 1) % segs_oc
            bm_oc.faces.new((r0_v[i], r1_v[i], r1_v[i2], r0_v[i2]))
    ocean = make_obj("Ocean", bm_oc, mats["ocean"], col_env, smooth=True)
    ocean.location = (0.0, 0.0, 0.02)

    # Harbor Promenade Ring (R=2.38, Z=0.24, width=0.18)
    add_ring_band("Harbor_Promenade", 0.20, 2.29, 2.47, 0.08, mats["cedar_wood"], col_harbor, segs=60)
    add_ring_band("Harbor_VermilionEdge", 0.25, 2.44, 2.48, 0.045, mats["vermilion"], col_harbor, segs=60)
    for i in range(16):
        a = i * math.tau / 16.0
        px, py = 2.38 * math.cos(a), 2.38 * math.sin(a)
        bm_p = bmesh.new()
        add_strut(bm_p, Vector((px, py, 0.02)), Vector((px, py, 0.24)), 0.072, segs=8)
        make_obj(f"Harbor_Piling_{i}", bm_p, mats["stone_dark"], col_harbor, smooth=False)

    # West (-X) Causeway Bridge + Upgraded Moon-Gate Portal
    add_beveled_box("West_Causeway_Deck", (-3.22, 0.0, 0.20), (1.88, 0.56, 0.08), mats["cedar_wood"], col_harbor, bevel=0.01)
    for sgn in (-1, 1):
        add_beveled_box(f"West_Causeway_Rail_{sgn}", (-3.22, sgn * 0.26, 0.30), (1.86, 0.045, 0.12), mats["vermilion"], col_harbor, bevel=0.008)
        for xx in (-3.95, -3.35, -2.75):
            bm_cp = bmesh.new()
            add_strut(bm_cp, Vector((xx, sgn * 0.24, 0.02)), Vector((xx, sgn * 0.24, 0.34)), 0.048, segs=8)
            make_obj(f"Causeway_Pier_{xx:.1f}_{sgn}", bm_cp, mats["stone_dark"], col_harbor, smooth=False)

    # Minimalist Roblox player-scale figure (0.055 m tall, light cream capsule + head) on West causeway deck
    bm_fig = bmesh.new()
    fx, fy, fz = -3.08, 0.08, 0.24
    bmesh.ops.create_cone(bm_fig, cap_ends=True, segments=12, radius1=0.011, radius2=0.010, depth=0.036,
                          matrix=Matrix.Translation((fx, fy, fz + 0.020)))
    bmesh.ops.create_uvsphere(bm_fig, u_segments=12, v_segments=8, radius=0.010,
                              matrix=Matrix.Translation((fx, fy, fz + 0.046)))
    make_obj("Scale_Figure", bm_fig, mats["canvas_cream"], col_harbor, smooth=True)

    add_moon_gate_portal(-2.46, 0.0, mats, col_harbor)
    add_torii_sky_bridge("Causeway_to_T1", Vector((-2.32, 0.0, 0.24)), Vector((-1.40, 0.0, 0.24)), 0.44, mats, col_harbor, support_z=0.02)

    # Grounded Tiers — Outward-expanding cedar & vermilion sky-dock wings with dougong brackets!
    tiers = [
        ("T1", 0.24, 1.44, 6, mats["tier1_deck"], 0.90),
        ("T2", 0.84, 1.68, 8, mats["tier2_deck"], 1.12),
        ("T3", 1.52, 1.92, 10, mats["tier3_deck"], 1.36),
        ("T4", 2.56, 2.16, 12, mats["tier4_deck"], 1.58),
        ("T5", 4.04, 2.16, 10, mats["tier5_deck"], 1.66),
    ]
    tier_meta = {}
    bm_masts = bmesh.new()
    bm_feet = bmesh.new()
    for idx, (tname, z, half_s, pad_count, dmat, inner_r) in enumerate(tiers):
        # Continuous cedar deck ring connecting all sky-dock wings cleanly
        add_ring_band(f"{tname}_RingBeam", z - 0.055, inner_r, half_s, 0.09, mats["cedar_wood"], col_tiers, segs=48)
        add_ring_band(f"{tname}_VermilionTrim", z - 0.115, inner_r * 0.98, half_s * 1.02, 0.045, mats["vermilion"], col_tiers, segs=48)

        # Heavy timber frame piers tying each tier SOLIDLY to lower ring slab footing pads & upper deck beam
        # (ZERO dangling vertical struts outside the lower rim!)
        prev_z = 0.02 if idx == 0 else tiers[idx - 1][1]
        for k in range(8):
            a = k * math.tau / 8.0 + idx * 0.12
            ca, sa = math.cos(a), math.sin(a)
            tan_v = Vector((-sa, ca, 0.0))
            px_top, py_top = (half_s - 0.16) * ca, (half_s - 0.16) * sa
            if idx == 0:
                # T1 piers extend straight down into the seabed
                add_strut(bm_masts, Vector((px_top, py_top, prev_z)), Vector((px_top, py_top, z - 0.055)), 0.062, segs=8)
                add_box(bm_feet, (px_top, py_top, 0.06), (0.16, 0.16, 0.08), rot_z=a)
            else:
                prev_r_anchor = tiers[idx - 1][2] - 0.22
                z_bot = prev_z - 0.045  # seated solidly inside lower RingBeam!
                z_top = z - 0.055       # seated flush inside upper RingBeam!
                # Square granite/timber footing pad seated on lower ring slab
                pad_c = Vector((prev_r_anchor * ca, prev_r_anchor * sa, prev_z - 0.020))
                add_box(bm_feet, pad_c, (0.18, 0.24, 0.070), rot_z=a)
                # Paired angled timber struts BOTH anchored solidly at bottom footing pad AND top upper deck beam!
                p_bot_o = Vector((prev_r_anchor * ca, prev_r_anchor * sa, z_bot)) + tan_v * 0.055
                p_bot_i = Vector((prev_r_anchor * ca, prev_r_anchor * sa, z_bot)) - tan_v * 0.055
                p_top_o = Vector(((half_s - 0.15) * ca, (half_s - 0.15) * sa, z_top)) + tan_v * 0.050
                p_top_i = Vector(((half_s - 0.28) * ca, (half_s - 0.28) * sa, z_top)) - tan_v * 0.050
                add_strut(bm_masts, p_bot_o, p_top_o, 0.054, segs=8)
                add_strut(bm_masts, p_bot_i, p_top_i, 0.044, segs=8)

        # Stepped dougong sky-dock wing pads
        pad_r = 0.5 * (inner_r + half_s)
        for p_i in range(pad_count):
            a = p_i * math.tau / pad_count + idx * 0.16
            if idx == 0 and abs(math.atan2(math.sin(a - math.pi), math.cos(a - math.pi))) < 0.35:
                continue
            px, py = pad_r * math.cos(a), pad_r * math.sin(a)
            add_dougong_pad(f"{tname}_Pad_{p_i}", (px, py, z + 0.028), 0.44 + 0.03 * idx, 0.38 + 0.03 * idx, dmat, mats, col_tiers, rot_z=a)

        tier_meta[tname] = {"z": z, "half": half_s, "inner_r": inner_r}
    make_obj("Timber_Frame_Masts", bm_masts, mats["cedar_dark"], col_tiers, smooth=False)
    make_obj("Timber_Footing_Pads", bm_feet, mats["stone_dark"], col_tiers, smooth=False)

    # Programmatically computed sweeping arched vermilion torii sky-bridges between EVERY tier
    bridge_specs = [
        ("T1", "T2", math.radians(145), math.radians(95)),
        ("T2", "T3", math.radians(55), math.radians(5)),
        ("T3", "T4", math.radians(-40), math.radians(-92)),
        ("T4", "T5", math.radians(-145), math.radians(-198)),
    ]
    for src, dst, a0, a1 in bridge_specs:
        z0, r0 = tier_meta[src]["z"], tier_meta[src]["half"] - 0.10
        z1, r1 = tier_meta[dst]["z"], tier_meta[dst]["half"] - 0.10
        p0 = Vector((r0 * math.cos(a0), r0 * math.sin(a0), z0))
        p1 = Vector((r1 * math.cos(a1), r1 * math.sin(a1), z1))
        add_torii_sky_bridge(f"Bridge_{src}_{dst}", p0, p1, 0.28, mats, col_tiers, support_z=z0)

    # Protruding T4 timber sky-dock spars holding 2 sculpted Sky-Airships CLEARLY OUT in open sky!
    # Diagonal timber knee braces anchor solidly into T3 & T4 ring beams (ZERO dangling struts!)
    for s_name, a_deg, spar_r, ship_scale, yaw_off in (("North", 114.0, 3.92, 1.12, 0.0), ("East", -68.0, 3.76, 1.06, 0.0)):
        sa = math.radians(a_deg)
        p_t4 = Vector((2.10 * math.cos(sa), 2.10 * math.sin(sa), 2.56))
        p_mid = Vector((0.5 * (2.10 + spar_r) * math.cos(sa), 0.5 * (2.10 + spar_r) * math.sin(sa), 2.56))
        p_tip = Vector((spar_r * math.cos(sa), spar_r * math.sin(sa), 2.56))
        add_torii_sky_bridge(f"SkyDockSpar_{s_name}", p_t4, p_tip, 0.34, mats, col_ships, support_z=None)
        # Diagonal outrigger timber knee-brace struts anchored solidly to T4 ring beam & T3 ring beam!
        bm_sp = bmesh.new()
        p_t4_anchor = Vector((1.98 * math.cos(sa), 1.98 * math.sin(sa), 2.48))
        p_t3_anchor = Vector((1.78 * math.cos(sa), 1.78 * math.sin(sa), 1.48))
        add_strut(bm_sp, p_t3_anchor, p_tip, 0.048, segs=8)
        add_strut(bm_sp, p_t4_anchor, p_mid, 0.040, segs=8)
        tan_s = Vector((-math.sin(sa), math.cos(sa), 0.0))
        for sgn_k in (-1.0, 1.0):
            add_strut(bm_sp, p_t3_anchor + tan_s * (sgn_k * 0.14), p_tip + tan_s * (sgn_k * 0.12), 0.032, segs=8)
        make_obj(f"SkyDockBrace_{s_name}", bm_sp, mats["cedar_dark"], col_ships, smooth=False)
        add_sculpted_airship(f"Airship_{s_name}", p_tip, yaw_rad=sa - math.pi * 0.5 + yaw_off, mats=mats, col=col_ships, scale=ship_scale)

    # T5 Perimeter guardrails/parapets & radial connecting walkways (top Z=4.054, strictly 0.014 m BELOW pad overlay Z=4.068!)
    add_ring_band("T5_OuterRail_Top", 4.04 + 0.14, 2.14, 2.20, 0.032, mats["vermilion"], col_tiers, segs=48)
    add_ring_band("T5_OuterRail_Mid", 4.04 + 0.075, 2.14, 2.20, 0.024, mats["gold_leaf"], col_tiers, segs=48)
    add_ring_band("T5_InnerRail_Top", 4.04 + 0.13, 1.62, 1.67, 0.030, mats["vermilion"], col_tiers, segs=48)
    bm_t5p = bmesh.new()
    for p_i in range(24):
        pa = p_i * math.tau / 24.0
        for rr in (2.17, 1.645):
            add_box(bm_t5p, (rr * math.cos(pa), rr * math.sin(pa), 4.04 + 0.07), (0.035, 0.035, 0.15), rot_z=pa)
    make_obj("T5_RailPosts", bm_t5p, mats["cedar_dark"], col_tiers, smooth=False)
    add_ring_band("T5_WalkwayRing", 4.04 + 0.002, 1.66, 2.14, 0.024, mats["cedar_wood"], col_tiers, segs=48)

    # 4 Varied-Height Stacked Pagoda Beacon Lanterns (solid continuous timber cores + lit upper shoji!)
    # Heights per spec: 3.50, 4.25, 4.90, 3.80
    pagoda_specs = [
        ("Pagoda_NW", -2.30, 2.30, 4.90, 5),
        ("Pagoda_NE", 2.30, 2.30, 4.25, 4),
        ("Pagoda_SE", 2.30, -2.30, 3.80, 3),
        ("Pagoda_SW", -2.30, -2.30, 3.50, 3),
    ]
    for pname, px, py, pz, n_tiers in pagoda_specs:
        add_pagoda_lantern_tower(pname, px, py, pz, n_tiers, mats, col_pagodas)
        p_t = Vector((px, py, 0.24)).normalized() * (math.hypot(px, py) - 0.44)
        p_t.z = 0.24
        p_h = Vector((px, py, 0.24)).normalized() * 2.38
        p_h.z = 0.24
        add_torii_sky_bridge(f"{pname}_Walk", p_t, p_h, 0.34, mats, col_harbor, support_z=0.02)

    # Sun-Astrolabe Crown centered at (0, 0, 7.76)
    # SCULPTURAL TWIN-CRESCENT vermilion-and-gold floating torii sanctuary cradle (zero twisting, zero Z-fighting!)
    crown_c = Vector((0.0, 0.0, 7.76))
    for k, a_deg in enumerate((115.0, 295.0)):
        a = math.radians(a_deg)
        rad_dir = Vector((math.cos(a), math.sin(a), 0.0))
        tan_side = Vector((-math.sin(a), math.cos(a), 0.0))  # constant side_hint perpendicular to radial arch plane!
        p0 = Vector((1.96 * math.cos(a), 1.96 * math.sin(a), 4.04))
        p1 = Vector((2.32 * math.cos(a), 2.32 * math.sin(a), 5.85))
        p2 = Vector((1.88 * math.cos(a), 1.88 * math.sin(a), 7.55))
        p3 = Vector((1.18 * math.cos(a), 1.18 * math.sin(a), 8.28))
        pts_c = []
        for s in range(29):
            t = s / 28.0
            u = 1.0 - t
            pt = (p0 * (u ** 3) + p1 * (3 * u ** 2 * t) + p2 * (3 * u * t ** 2) + p3 * (t ** 3))
            pts_c.append(pt)
        rib_w, rib_t = 0.17, 0.22
        add_ribbon(f"Crown_Crescent_{k}", pts_c, rib_w, rib_t, mats["vermilion"], col_crown, smooth=True, side_hint=tan_side)
        # Gold trim band strictly offset OUTWARD along curve normal by +0.015 m clear radial gap (ZERO coplanar Z-fighting!)
        gold_w, gold_t = 0.070, 0.056
        out_offset = (rib_t * 0.5) + 0.015 + (gold_t * 0.5)
        pts_g = []
        for i, p in enumerate(pts_c):
            if i == 0:
                tang = (pts_c[1] - pts_c[0]).normalized()
            elif i == len(pts_c) - 1:
                tang = (pts_c[-1] - pts_c[-2]).normalized()
            else:
                tang = (pts_c[i + 1] - pts_c[i - 1]).normalized()
            n_out = tan_side.cross(tang).normalized()
            if n_out.dot(rad_dir) < 0:
                n_out = -n_out
            pts_g.append(p + n_out * out_offset)
        add_ribbon(f"Crown_CrescentGold_{k}", pts_g, gold_w, gold_t, mats["gold_leaf"], col_crown, smooth=True, side_hint=tan_side)
        # Heavy carved stone-and-timber pedestal anchor on T5
        add_beveled_box(f"Crown_Pedestal_{k}", (p0.x, p0.y, 4.22), (0.38, 0.38, 0.40), mats["cedar_dark"], col_crown, rot=(0, 0, a), bevel=0.02)

        # Segmented gold clamping collar bands, stepped vermilion joinery brackets & hanging warm lanterns
        bm_cc_gold = bmesh.new()
        bm_cc_verm = bmesh.new()
        bm_cc_lant = bmesh.new()
        bm_cc_trim = bmesh.new()
        for ci, c_idx in enumerate((4, 8, 12, 16, 20, 24)):
            pc = pts_c[c_idx]
            tang_c = (pts_c[c_idx + 1] - pts_c[c_idx - 1]).normalized()
            n_out = tan_side.cross(tang_c).normalized()
            if n_out.dot(rad_dir) < 0:
                n_out = -n_out
            q_c = Vector((0, 0, 1)).rotation_difference(tang_c)
            rot_c = q_c.to_matrix().to_4x4()
            # Gold clamping collar band wrapping the crescent rib cleanly
            m_col = Matrix.Translation(pc) @ rot_c @ Matrix.Diagonal((rib_w + 0.068, rib_t + 0.072, 0.088, 1.0))
            bmesh.ops.create_cube(bm_cc_gold, size=1.0, matrix=m_col)
            # Stepped vermilion timber joinery / rafter brackets projecting inward & outward
            for sgn_br, b_len in ((-1.0, 0.14), (1.0, 0.10)):
                p_br = pc + n_out * (sgn_br * (rib_t * 0.5 + b_len * 0.45))
                m_br = Matrix.Translation(p_br) @ rot_c @ Matrix.Diagonal((rib_w * 0.85, b_len, 0.056, 1.0))
                bmesh.ops.create_cube(bm_cc_verm, size=1.0, matrix=m_br)
            # Hanging warm shoji lanterns suspended cleanly beneath brackets at 3 hero stations per arm
            if ci in (1, 3, 5):
                p_hook = pc - n_out * (rib_t * 0.5 + 0.16)
                p_l = p_hook - Vector((0, 0, 0.18))
                add_strut(bm_cc_trim, p_hook, p_l + Vector((0, 0, 0.06)), 0.008, segs=6)
                add_box(bm_cc_trim, p_l + Vector((0, 0, 0.062)), (0.105, 0.105, 0.022), rot_z=a)
                add_box(bm_cc_trim, p_l - Vector((0, 0, 0.062)), (0.095, 0.095, 0.022), rot_z=a)
                m_lg = Matrix.Translation(p_l) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((0.082, 0.082, 0.115, 1.0))
                bmesh.ops.create_cube(bm_cc_lant, size=1.0, matrix=m_lg)
        bmesh.ops.bevel(bm_cc_gold, geom=bm_cc_gold.edges[:], offset=0.006, segments=1, affect="EDGES", clamp_overlap=True)
        make_obj(f"Crown_Collars_{k}", bm_cc_gold, mats["gold_leaf"], col_crown, smooth=False)
        make_obj(f"Crown_Brackets_{k}", bm_cc_verm, mats["vermilion"], col_crown, smooth=False)
        make_obj(f"Crown_Lanterns_{k}", bm_cc_lant, mats["shoji_glow"], col_crown, smooth=False)
        make_obj(f"Crown_LanternTrim_{k}", bm_cc_trim, mats["cedar_dark"], col_crown, smooth=False)

    # Overhead curved vermilion torii kasagi lintel wings crowning the sanctuary!
    for k, z_bar, span, rad in ((0, 8.38, 1.56, 0.09), (1, 8.08, 1.28, 0.06)):
        pts_k = []
        a = math.radians(115.0)
        tan_k = Vector((-math.sin(a), math.cos(a), 0.0))
        for s in range(19):
            t = (s / 18.0) * 2.0 - 1.0
            pt = Vector((t * span * math.cos(a), t * span * math.sin(a), z_bar + 0.22 * (t ** 2)))
            pts_k.append(pt)
        add_ribbon(f"Crown_ToriiLintel_{k}", pts_k, rad * 1.6, rad * 1.3,
                   mats["vermilion"] if k == 0 else mats["gold_leaf"], col_crown, smooth=True, side_hint=tan_k)

    # Grounded Astrolabe rings & Sun/Moons (scaled +12% larger to fill upper apex heroically!)
    ast_s = 1.12
    add_torus("AstroCradle", crown_c, 1.24 * ast_s, 0.056, mats["vermilion"], col_crown, major_segs=72, rot=(0, 0, 0))
    add_torus("AstroOuter", crown_c, 1.28 * ast_s, 0.044, mats["gold_leaf"], col_crown, major_segs=72, rot=(math.radians(22), math.radians(-16), 0))
    add_torus("AstroMeridian", crown_c, 1.02 * ast_s, 0.036, mats["cedar_dark"], col_crown, major_segs=64, rot=(math.radians(76), 0, math.radians(25)))
    add_torus("AstroInner", crown_c, 0.76 * ast_s, 0.030, mats["gold_leaf"], col_crown, major_segs=56, rot=(math.radians(-40), math.radians(22), math.radians(10)))

    bm_sun = bmesh.new()
    bmesh.ops.create_uvsphere(bm_sun, u_segments=28, v_segments=18, radius=0.16 * ast_s)
    sun_obj = make_obj("ArmillarySun", bm_sun, mats["sun_core"], col_crown, smooth=True)
    sun_obj.location = crown_c

    for i, off in enumerate([(1.00, 0.0, 0.16), (-0.88, 0.50, -0.16), (0.22, 1.00, 0.22), (-0.26, -0.98, -0.14)]):
        bm_m = bmesh.new()
        bmesh.ops.create_uvsphere(bm_m, u_segments=18, v_segments=12, radius=0.075 * ast_s)
        m_obj = make_obj(f"AstroMoon_{i}", bm_m, mats["moon_pearl"], col_crown, smooth=True)
        m_obj.location = crown_c + Vector(off) * ast_s

    return tier_meta


# ---------------------------------------------------------------------------
# Sky, Lighting, Cameras, Cycles Render & Denoise
# ---------------------------------------------------------------------------
def setup_world_and_lights():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("SkyWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.96
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Warm late-afternoon sunlit sky gradient (zero horizon banding)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.86, 0.80, 0.74, 1.0)
    ramp.color_ramp.elements[1].position = 0.22
    ramp.color_ramp.elements[1].color = (0.72, 0.80, 0.92, 1.0)
    e2 = ramp.color_ramp.elements.new(0.55)
    e2.color = (0.34, 0.56, 0.84, 1.0)
    e3 = ramp.color_ramp.elements.new(1.0)
    e3.color = (0.16, 0.34, 0.66, 1.0)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])

    col_l = get_or_create_collection("Lighting")
    sun_data = bpy.data.lights.new("SunKey", type="SUN")
    sun_data.energy = 3.3
    sun_data.color = (1.0, 0.90, 0.78)
    sun_data.angle = math.radians(1.8)
    sun = bpy.data.objects.new("SunKey", sun_data)
    sun.rotation_euler = Euler((math.radians(52), math.radians(16), math.radians(-62)), "XYZ")
    col_l.objects.link(sun)

    fill_data = bpy.data.lights.new("FillBounce", type="AREA")
    fill_data.energy = 140.0
    fill_data.size = 11.0
    fill_data.color = (0.72, 0.82, 0.98)
    fill = bpy.data.objects.new("FillBounce", fill_data)
    fill.location = (-6.5, -5.0, 1.6)
    fill.rotation_euler = (Vector((0, 0, 2.3)) - fill.location).to_track_quat("-Z", "Y").to_euler()
    col_l.objects.link(fill)


def make_camera(name, loc, target, lens=26.0):
    col = get_or_create_collection("Cameras")
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.05
    cam_data.clip_end = 250.0
    cam = bpy.data.objects.new(name, cam_data)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(cam)
    return cam


def configure_cycles(res_x=960, res_y=540):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.sample_clamp_direct = 8.0
    scene.cycles.sample_clamp_indirect = 3.5
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 4
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = -0.10


def denoise_image(path, h=5, sharpen=0.22):
    import cv2
    img = cv2.imread(path)
    if img is None:
        return
    den = cv2.fastNlMeansDenoisingColored(img, None, h=h, hColor=h, templateWindowSize=7, searchWindowSize=21)
    if sharpen > 0:
        blur = cv2.GaussianBlur(den, (0, 0), 1.0)
        den = cv2.addWeighted(den, 1.0 + sharpen, blur, -sharpen, 0)
    cv2.imwrite(path, den, [int(cv2.IMWRITE_JPEG_QUALITY), 92])


def run_verification(tier_meta):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_objs = total_verts = total_faces = 0
    min_co = Vector((1e9, 1e9, 1e9))
    max_co = Vector((-1e9, -1e9, -1e9))
    center_intruders = []
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.name == "Ocean":
            continue
        total_objs += 1
        me = obj.evaluated_get(depsgraph).to_mesh()
        total_verts += len(me.vertices)
        total_faces += len(me.polygons)
        mw = obj.matrix_world
        hit = False
        for v in me.vertices:
            co = mw @ v.co
            min_co.x, min_co.y, min_co.z = min(min_co.x, co.x), min(min_co.y, co.y), min(min_co.z, co.z)
            max_co.x, max_co.y, max_co.z = max(max_co.x, co.x), max(max_co.y, co.y), max(max_co.z, co.z)
            if 0.60 <= co.z <= 6.20 and math.hypot(co.x, co.y) < 0.45:
                hit = True
        if hit:
            center_intruders.append(obj.name)
        obj.evaluated_get(depsgraph).to_mesh_clear()

    fp = {k: round(v["half"] * 2.0, 2) for k, v in tier_meta.items()}
    print("VERIFY_REPORT:", json.dumps({
        "option": "C",
        "objects": total_objs,
        "verts": total_verts,
        "faces": total_faces,
        "bbox_min": [round(min_co.x, 3), round(min_co.y, 3), round(min_co.z, 3)],
        "bbox_max": [round(max_co.x, 3), round(max_co.y, 3), round(max_co.z, 3)],
        "tier_footprints_m": fp,
        "outward_expanding": (fp["T1"] < fp["T2"] < fp["T3"] < fp["T4"] <= fp["T5"]),
        "center_skywell_intruders": center_intruders,
    }))


def render_views(render_enabled=True):
    scene = bpy.context.scene
    # Off-axis hero azimuth -154° (clears low SW pagoda & showcases twin airships + Moon-Gate + twin-crescent crown!)
    az_h = math.radians(-154.0)
    cam_hero = make_camera("Cam_Hero", (15.2 * math.cos(az_h), 15.2 * math.sin(az_h), 3.45), (0.0, 0.0, 3.90), lens=26.0)
    cam_eye = make_camera("Cam_PlayerEye", (-4.02, 0.0, 0.54), (0.4, 0.0, 2.95), lens=18.0)
    az_o = math.radians(-148.0)
    cam_over = make_camera("Cam_Overview", (17.2 * math.cos(az_o), 17.2 * math.sin(az_o), 13.2), (0.0, 0.0, 3.8), lens=26.0)

    if not render_enabled:
        return
    for cam, out_path, spp, h_den, sharp in [
        (cam_hero, os.path.join(OUT_DIR, "option_c_hero.jpg"), 76, 5.5, 0.25),
        (cam_eye, os.path.join(OUT_DIR, "option_c_player_eye.jpg"), 76, 7.5, 0.25),
        (cam_over, os.path.join(OUT_DIR, "option_c_overview.jpg"), 76, 5.5, 0.25),
    ]:
        scene.camera = cam
        scene.cycles.samples = spp
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        denoise_image(out_path, h=h_den, sharpen=sharp)
        print(f"RENDERED: {out_path} ({spp} spp)")


def main():
    tier_meta = build_option_c()
    setup_world_and_lights()
    configure_cycles(960, 540)
    run_verification(tier_meta)
    render_views(render_enabled="--no-render" not in sys.argv)


if __name__ == "__main__":
    main()
