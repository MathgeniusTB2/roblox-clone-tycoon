"""
World Tower — Option B: Brass Orrery Lattice (Double-Helix Cantilever Frame)
============================================================================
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


def safe_auto_smooth(mesh, angle_deg=36.0):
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
        safe_auto_smooth(me, 36.0)
    return obj


# ---------------------------------------------------------------------------
# Procedural Materials — Slate-Indigo Steel, Brushed Brass, Basalt, Glass
# ---------------------------------------------------------------------------
def build_materials():
    mats = {}

    def pbr(name, color, rough=0.45, metal=0.0, spec=0.55, noise_scale=24.0,
            noise_var=0.05, bump_str=0.04, coat=0.0, emission=None, em_str=0.0, alpha=1.0):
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
            noise.inputs["Roughness"].default_value = 0.58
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
                bump.inputs["Distance"].default_value = 0.012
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
        if alpha < 1.0:
            set_bsdf(bsdf, "Alpha", alpha)
        mats[name] = mat
        return mat

    pbr("slate_steel", (0.17, 0.22, 0.33), rough=0.38, metal=0.72, spec=0.65, noise_scale=28.0, noise_var=0.04, bump_str=0.03)
    pbr("obsidian_frame", (0.08, 0.09, 0.13), rough=0.28, metal=0.80, spec=0.7, coat=0.3, noise_scale=32.0, noise_var=0.02, bump_str=0.02)
    pbr("brass_brushed", (0.84, 0.62, 0.30), rough=0.25, metal=0.90, spec=0.75, noise_scale=42.0, noise_var=0.04, bump_str=0.02)
    pbr("brass_antique", (0.58, 0.42, 0.18), rough=0.36, metal=0.88, spec=0.65, noise_scale=36.0, noise_var=0.05, bump_str=0.03)
    pbr("cable_steel", (0.34, 0.39, 0.48), rough=0.34, metal=0.90, noise_var=0.02, bump_str=0.01)
    pbr("basalt_rock", (0.16, 0.17, 0.20), rough=0.78, metal=0.05, noise_scale=9.0, noise_var=0.05, bump_str=0.14)
    pbr("glass_sapphire", (0.14, 0.34, 0.56), rough=0.12, metal=0.15, spec=0.85, coat=0.6, noise_var=0.0, bump_str=0.0)
    pbr("slit_dark", (0.03, 0.04, 0.07), rough=0.40, spec=0.15, noise_var=0.0, bump_str=0.0)

    # Grounded tier deck materials (exact RGB / 255)
    pbr("tier1_deck", (224 / 255.0, 194 / 255.0, 146 / 255.0), rough=0.52, metal=0.10, noise_scale=22.0, noise_var=0.04, bump_str=0.05)
    pbr("tier2_deck", (82 / 255.0, 198 / 255.0, 224 / 255.0), rough=0.28, metal=0.20, coat=0.35, noise_scale=24.0, noise_var=0.04, bump_str=0.04)
    pbr("tier3_deck", (172 / 255.0, 168 / 255.0, 214 / 255.0), rough=0.36, metal=0.32, noise_scale=22.0, noise_var=0.04, bump_str=0.04)
    pbr("tier4_deck", (242 / 255.0, 142 / 255.0, 72 / 255.0), rough=0.40, metal=0.28, noise_scale=22.0, noise_var=0.04, bump_str=0.04)
    pbr("tier5_deck", (255 / 255.0, 216 / 255.0, 78 / 255.0), rough=0.26, metal=0.55, coat=0.25, noise_scale=24.0, noise_var=0.03, bump_str=0.03)

    # Emissive accents
    pbr("guide_cyan", (0.28, 0.86, 1.0), rough=0.15, noise_var=0.0, emission=(0.24, 0.84, 1.0), em_str=3.2)
    pbr("lantern_amber", (1.0, 0.72, 0.28), rough=0.20, noise_var=0.0, emission=(1.0, 0.68, 0.24), em_str=4.2)
    pbr("sun_core", (1.0, 0.88, 0.46), rough=0.12, noise_var=0.0, emission=(1.0, 0.82, 0.36), em_str=8.5)
    pbr("moon_pearl", (0.80, 0.90, 1.0), rough=0.18, metal=0.25, coat=0.5, noise_var=0.0, emission=(0.62, 0.82, 1.0), em_str=1.8)

    # Reflective deep-teal-turquoise ocean with radial harbor ripple/foam variation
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
    n1.inputs["Scale"].default_value = 0.62
    n1.inputs["Detail"].default_value = 5.0
    n1.inputs["Roughness"].default_value = 0.56
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 3.8
    n2.inputs["Detail"].default_value = 6.0
    n2.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    mix_n = nt.nodes.new("ShaderNodeMixRGB")
    mix_n.inputs["Fac"].default_value = 0.40
    nt.links.new(n1.outputs["Fac"], mix_n.inputs["Color1"])
    nt.links.new(n2.outputs["Fac"], mix_n.inputs["Color2"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.085
    bump.inputs["Distance"].default_value = 0.055
    nt.links.new(mix_n.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 1.6
    map_r.inputs["From Max"].default_value = 18.0
    nt.links.new(vlen.outputs["Value"], map_r.inputs["Value"])

    d_ramp = nt.nodes.new("ShaderNodeValToRGB")
    d_ramp.color_ramp.elements[0].position = 0.0
    d_ramp.color_ramp.elements[0].color = (0.08, 0.48, 0.58, 1.0)
    em = d_ramp.color_ramp.elements.new(0.24)
    em.color = (0.05, 0.34, 0.50, 1.0)
    d_ramp.color_ramp.elements[2].position = 0.85
    d_ramp.color_ramp.elements[2].color = (0.03, 0.18, 0.36, 1.0)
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
    f_ramp.color_ramp.elements[0].position = 0.12
    f_ramp.color_ramp.elements[0].color = (0.78, 0.92, 0.96, 1.0)
    f_ramp.color_ramp.elements[1].position = 0.34
    f_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(f_add.outputs["Value"], f_ramp.inputs["Fac"])

    cmix = nt.nodes.new("ShaderNodeMixRGB")
    nt.links.new(f_ramp.outputs["Color"], cmix.inputs["Fac"])
    nt.links.new(d_ramp.outputs["Color"], cmix.inputs["Color1"])
    cmix.inputs["Color2"].default_value = (0.78, 0.92, 0.96, 1.0)

    hz_map = nt.nodes.new("ShaderNodeMapRange")
    hz_map.inputs["From Min"].default_value = 26.0
    hz_map.inputs["From Max"].default_value = 128.0
    hz_map.clamp = True
    nt.links.new(vlen.outputs["Value"], hz_map.inputs["Value"])

    hz_mix = nt.nodes.new("ShaderNodeMixRGB")
    hz_mix.blend_type = "MIX"
    nt.links.new(hz_map.outputs["Result"], hz_mix.inputs["Fac"])
    nt.links.new(cmix.outputs["Color"], hz_mix.inputs["Color1"])
    hz_mix.inputs["Color2"].default_value = (0.74, 0.80, 0.88, 1.0)
    nt.links.new(hz_mix.outputs["Color"], bsdf.inputs["Base Color"])

    r_mix = nt.nodes.new("ShaderNodeMapRange")
    r_mix.inputs["From Min"].default_value = 26.0
    r_mix.inputs["From Max"].default_value = 128.0
    r_mix.inputs["To Min"].default_value = 0.14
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
    set_bsdf(bsdf, ["Emission Color", "Emission"], (0.74, 0.80, 0.88, 1.0))
    nt.links.new(em_mix.outputs["Result"], bsdf.inputs["Emission Strength"])

    set_bsdf(bsdf, ["Specular IOR Level", "Specular"], 0.65)
    set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], 0.32)
    mats["ocean"] = ocean
    return mats


# ---------------------------------------------------------------------------
# Structural Geometry Builders
# ---------------------------------------------------------------------------
def add_strut(bm, p0, p1, radius, segs=8):
    vec = p1 - p0
    length = vec.length
    if length < 1e-4:
        return
    mid = 0.5 * (p0 + p1)
    q = Vector((0, 0, 1)).rotation_difference(vec.normalized())
    m = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=radius, radius2=radius, depth=length, matrix=m)


def add_clevis_bracket(bm, pos, direction, scale=1.0):
    """Crisp chamfered brass anchor clevis bracket (base flange + twin ear cheeks + cross-pin) for guy-cable terminations."""
    d = direction.normalized()
    q = Vector((0, 0, 1)).rotation_difference(d)
    rot_m = q.to_matrix().to_4x4()
    # Mounting flange plate seated on ring/turret edge
    m_plate = Matrix.Translation(pos) @ rot_m @ Matrix.Diagonal((0.11 * scale, 0.08 * scale, 0.042 * scale, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m_plate)
    # Twin clevis ear tabs flanking the cable axis
    for sgn in (-1.0, 1.0):
        m_ear = Matrix.Translation(pos) @ rot_m @ Matrix.Translation((sgn * 0.032 * scale, 0.0, 0.046 * scale)) @ Matrix.Diagonal((0.022 * scale, 0.062 * scale, 0.072 * scale, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m_ear)
    # Cross-pin cylinder
    m_pin = Matrix.Translation(pos + d * (0.058 * scale)) @ rot_m @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.016 * scale, radius2=0.016 * scale, depth=0.10 * scale, matrix=m_pin)


def add_beam(name, p0, p1, width, thickness, mat, col):
    vec = p1 - p0
    length = vec.length
    if length < 1e-4:
        return None
    bm = bmesh.new()
    m_diag = Matrix.Diagonal((width, thickness, length, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m_diag)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(width, thickness) * 0.14, segments=1, affect="EDGES", clamp_overlap=True)
    obj = make_obj(name, bm, mat, col, smooth=False)
    obj.location = 0.5 * (p0 + p1)
    obj.rotation_euler = Vector((0, 0, 1)).rotation_difference(vec.normalized()).to_euler()
    return obj


def add_prism(name, center, r, h, mat, col, segs=8, r_top=None, rot_z=0.0, bevel=0.012):
    bm = bmesh.new()
    r2 = r if r_top is None else r_top
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r2, depth=h)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
    obj = make_obj(name, bm, mat, col, smooth=False)
    obj.location = center
    obj.rotation_euler = (0, 0, rot_z)
    return obj


def add_ring_girder(name, z, r_in, r_out, height, mat, col, segs=16):
    """Angular octagonal/hexadecagonal structural ring girder."""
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
    return make_obj(name, bm, mat, col, smooth=False)


def add_toothed_gear_ring(name, z, r_in, r_out, height, teeth, mat, col):
    """Open-center decorative brass gear ring (keeps central sky-well wide open)."""
    bm = bmesh.new()
    add_z = height * 0.5
    segs = teeth * 2
    tooth_h = (r_out - r_in) * 0.42
    rings = []
    for i in range(segs):
        a = math.tau * i / segs
        r_ext = r_out + (tooth_h if i % 2 == 0 else 0.0)
        ca, sa = math.cos(a), math.sin(a)
        rings.append((
            bm.verts.new((r_in * ca, r_in * sa, z - add_z)),
            bm.verts.new((r_ext * ca, r_ext * sa, z - add_z)),
            bm.verts.new((r_ext * ca, r_ext * sa, z + add_z)),
            bm.verts.new((r_in * ca, r_in * sa, z + add_z)),
        ))
    for i in range(segs):
        a = rings[i]
        b = rings[(i + 1) % segs]
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((a[k], b[k], b[k2], a[k2]))
    return make_obj(name, bm, mat, col, smooth=False)


def add_torus(name, center, major_r, minor_r, mat, col, major_segs=68, minor_segs=12, rot=(0, 0, 0)):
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


def add_basalt_cluster(name, x, y, scale, mat, col, seed_idx=0):
    """Smooth-shaded beveled basalt rock root cluster anchoring harbor piers."""
    bm = bmesh.new()
    offsets = [
        (0.0, 0.0, 0.36, 0.42, 0.72),
        (0.28, 0.14, 0.24, 0.28, 0.48),
        (-0.22, 0.22, 0.20, 0.26, 0.42),
        (0.10, -0.28, 0.22, 0.25, 0.46),
    ]
    for i, (ox, oy, oz, rad, h) in enumerate(offsets):
        ang = seed_idx * 1.1 + i * 1.6
        rx = ox * math.cos(ang) - oy * math.sin(ang)
        ry = ox * math.sin(ang) + oy * math.cos(ang)
        m = Matrix.Translation((rx * scale, ry * scale, (oz - 0.12) * scale)) @ Matrix.Rotation(ang, 4, "Z")
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6 + (i % 2), radius1=rad * scale, radius2=rad * 0.62 * scale, depth=h * scale, matrix=m)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.028 * scale, segments=2, affect="EDGES", clamp_overlap=True)
    obj = make_obj(name, bm, mat, col, smooth=True)
    obj.location = (x, y, 0.02)
    return obj


def add_helix_ribbon(name, z_start, z_end, r_start, r_end, a_start, a_turns, width, mats, col, segs=112):
    """Twin external double-helix spiral ramp ribbon with smooth undersides & beveled mounting collars."""
    bm_deck = bmesh.new()
    bm_str = bmesh.new()
    bm_glow = bmesh.new()
    pts = []
    for i in range(segs + 1):
        t = i / segs
        a = a_start + math.tau * a_turns * t
        r = r_start + (r_end - r_start) * t
        z = z_start + (z_end - z_start) * t
        pts.append((a, r, Vector((r * math.cos(a), r * math.sin(a), z))))

    def sweep(bm, offset_r, offset_z, w, h):
        rings = []
        for a, r, p in pts:
            rad = Vector((math.cos(a), math.sin(a), 0.0))
            c = p + rad * offset_r + Vector((0, 0, offset_z))
            hw, hh = w * 0.5, h * 0.5
            rings.append((
                bm.verts.new(c - rad * hw - Vector((0, 0, hh))),
                bm.verts.new(c + rad * hw - Vector((0, 0, hh))),
                bm.verts.new(c + rad * hw + Vector((0, 0, hh))),
                bm.verts.new(c - rad * hw + Vector((0, 0, hh))),
            ))
        for i in range(len(rings) - 1):
            a0, b0 = rings[i], rings[i + 1]
            for k in range(4):
                k2 = (k + 1) % 4
                bm.faces.new((a0[k], b0[k], b0[k2], a0[k2]))

    sweep(bm_deck, 0.0, 0.0, width, 0.055)
    sweep(bm_str, -width * 0.48, 0.02, 0.045, 0.115)
    sweep(bm_str, width * 0.48, 0.02, 0.045, 0.115)
    sweep(bm_glow, width * 0.48, 0.088, 0.022, 0.022)

    deck_obj = make_obj(f"{name}_Deck", bm_deck, mats["slate_steel"], col, smooth=True)
    safe_auto_smooth(deck_obj.data, 52.0)
    str_obj = make_obj(f"{name}_Stringers", bm_str, mats["brass_brushed"], col, smooth=True)
    safe_auto_smooth(str_obj.data, 52.0)
    make_obj(f"{name}_GuideGlow", bm_glow, mats["guide_cyan"], col, smooth=True)

    # Diagonal support struts tying ribbon straight back to inner structural ring nodes + beveled brass collar gussets
    bm_struts = bmesh.new()
    bm_collars = bmesh.new()
    step_s = max(4, segs // 14)
    for i in range(0, segs + 1, step_s):
        a, r, p = pts[i]
        p_in = Vector(((r - 0.52) * math.cos(a), (r - 0.52) * math.sin(a), max(0.24, p.z - 0.48)))
        add_strut(bm_struts, p, p_in, 0.026, segs=8)
        for pt_c in (p - Vector((0, 0, 0.032)), p_in):
            mc = Matrix.Translation(pt_c) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((0.086, 0.086, 0.048, 1.0))
            bmesh.ops.create_cube(bm_collars, size=1.0, matrix=mc)
        if i == 0:
            add_strut(bm_struts, p, Vector((p.x, p.y, 0.02)), 0.042, segs=8)
    make_obj(f"{name}_Struts", bm_struts, mats["brass_antique"], col, smooth=False)
    bmesh.ops.bevel(bm_collars, geom=bm_collars.edges[:], offset=0.008, segments=1, affect="EDGES", clamp_overlap=True)
    make_obj(f"{name}_StrutCollars", bm_collars, mats["brass_brushed"], col, smooth=False)


def add_truss_pad(name, center, w, d, deck_mat, mats, col, rot_z=0.0):
    """Cantilevered deck pad with triangulated brass truss frame and beveled mounting collars beneath it."""
    cx, cy, z_top = center
    # Deck plate
    bm_d = bmesh.new()
    m = Matrix.Translation((cx, cy, z_top - 0.03)) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((w, d, 0.06, 1.0))
    bmesh.ops.create_cube(bm_d, size=1.0, matrix=m)
    bmesh.ops.bevel(bm_d, geom=bm_d.edges[:], offset=0.008, segments=1, affect="EDGES", clamp_overlap=True)
    make_obj(f"{name}_Deck", bm_d, deck_mat, col, smooth=False)

    # Under-deck triangulated brass truss cage + beveled mounting collars/gussets at deck junctions
    bm_t = bmesh.new()
    bm_col = bmesh.new()
    hw, hd = w * 0.46, d * 0.46
