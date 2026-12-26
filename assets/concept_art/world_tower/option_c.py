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
