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
    r_mat = Matrix.Rotation(rot_z, 3, "Z")
    corners_top = [Vector((cx, cy, z_top - 0.06)) + r_mat @ Vector((sx * hw, sy * hd, 0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    apex = Vector((cx, cy, z_top - 0.24))
    for i in range(4):
        add_strut(bm_t, corners_top[i], corners_top[(i + 1) % 4], 0.022, segs=6)
        add_strut(bm_t, corners_top[i], apex, 0.022, segs=6)
        mc = Matrix.Translation(corners_top[i] - Vector((0, 0, 0.012))) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((0.068, 0.068, 0.032, 1.0))
        bmesh.ops.create_cube(bm_col, size=1.0, matrix=mc)
    ma = Matrix.Translation(apex) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((0.074, 0.074, 0.044, 1.0))
    bmesh.ops.create_cube(bm_col, size=1.0, matrix=ma)
    make_obj(f"{name}_Truss", bm_t, mats["brass_brushed"], col, smooth=False)
    bmesh.ops.bevel(bm_col, geom=bm_col.edges[:], offset=0.007, segments=1, affect="EDGES", clamp_overlap=True)
    make_obj(f"{name}_Collars", bm_col, mats["brass_antique"], col, smooth=False)


def add_octagonal_turret(name, x, y, top_z, mats, col, look_angle=0.0):
    """Asymmetric faceted octagonal brass-and-glass astronomical turret (NO amber spheres!)."""
    add_basalt_cluster(f"{name}_Basalt", x, y, 1.05, mats["basalt_rock"], col, seed_idx=int(abs(x * 3 + y * 5)))
    add_prism(f"{name}_BaseOct", (x, y, 0.30), 0.50, 0.34, mats["obsidian_frame"], col, segs=8, r_top=0.44)

    # Tapered octagonal lattice pylon frame rising to turret cabin
    cabin_bot = top_z - 1.02
    bm_lat = bmesh.new()
    levels = 4
    z_vals = [0.44 + (cabin_bot - 0.44) * (i / levels) for i in range(levels + 1)]
    r_vals = [0.42 - 0.08 * (i / levels) for i in range(levels + 1)]
    for lvl in range(levels):
        z0, z1 = z_vals[lvl], z_vals[lvl + 1]
        r0, r1 = r_vals[lvl], r_vals[lvl + 1]
        for k in range(8):
            a = k * math.tau / 8.0
            a_next = (k + 1) * math.tau / 8.0
            p00 = Vector((x + r0 * math.cos(a), y + r0 * math.sin(a), z0))
            p01 = Vector((x + r0 * math.cos(a_next), y + r0 * math.sin(a_next), z0))
            p10 = Vector((x + r1 * math.cos(a), y + r1 * math.sin(a), z1))
            p11 = Vector((x + r1 * math.cos(a_next), y + r1 * math.sin(a_next), z1))
            add_strut(bm_lat, p00, p10, 0.028, segs=6)
            add_strut(bm_lat, p10, p11, 0.020, segs=6)
            if k % 2 == 0:
                add_strut(bm_lat, p00, p11, 0.015, segs=6)
                add_strut(bm_lat, p01, p10, 0.015, segs=6)
    make_obj(f"{name}_PylonLattice", bm_lat, mats["slate_steel"], col, smooth=False)

    # Central slender elevator core column (keeps lattice solid & readable)
    core_h = cabin_bot - 0.44
    add_prism(f"{name}_Core", (x, y, 0.44 + core_h * 0.5), 0.14, core_h, mats["obsidian_frame"], col, segs=8, bevel=0.0)

    # Faceted octagonal brass-and-glass gallery deck
    add_prism(f"{name}_GalleryFloor", (x, y, cabin_bot + 0.05), 0.46, 0.10, mats["brass_brushed"], col, segs=8)
    add_prism(f"{name}_GlassCabin", (x, y, cabin_bot + 0.30), 0.34, 0.42, mats["glass_sapphire"], col, segs=8, bevel=0.004)
    # Brass vertical mullions on glass cabin
    bm_mul = bmesh.new()
    for k in range(8):
        a = k * math.tau / 8.0
        mx, my = x + 0.35 * math.cos(a), y + 0.35 * math.sin(a)
        add_strut(bm_mul, Vector((mx, my, cabin_bot + 0.08)), Vector((mx, my, cabin_bot + 0.54)), 0.022, segs=6)
    make_obj(f"{name}_Mullions", bm_mul, mats["brass_brushed"], col, smooth=False)
    add_prism(f"{name}_UpperRing", (x, y, cabin_bot + 0.54), 0.40, 0.08, mats["brass_antique"], col, segs=8)

    # Faceted dark-slate slit dome (flat-faceted astronomical cupola)
    dome_z = cabin_bot + 0.58
    bm_d = bmesh.new()
    bmesh.ops.create_icosphere(bm_d, subdivisions=2, radius=0.38)
    for v in list(bm_d.verts):
        if v.co.z < -0.02:
            bm_d.verts.remove(v)
        else:
            v.co.z *= 0.92
    d_obj = make_obj(f"{name}_SlitDome", bm_d, mats["slate_steel"], col, smooth=False)
    d_obj.location = (x, y, dome_z)

    # Dark viewing slit recess + sleek protruding brass refractor telescope
    sx = x + 0.34 * math.cos(look_angle)
    sy = y + 0.34 * math.sin(look_angle)
    add_prism(f"{name}_SlitRecess", (sx, sy, dome_z + 0.16), 0.085, 0.28, mats["slit_dark"], col, segs=4, rot_z=look_angle, bevel=0.0)
    bm_tel = bmesh.new()
    tx = x + 0.42 * math.cos(look_angle)
    ty = y + 0.42 * math.sin(look_angle)
    m_tel = Matrix.Translation((tx, ty, dome_z + 0.18)) @ Matrix.Rotation(look_angle, 4, "Z") @ Matrix.Rotation(math.radians(66), 4, "Y")
    bmesh.ops.create_cone(bm_tel, cap_ends=True, segments=12, radius1=0.055, radius2=0.036, depth=0.52, matrix=m_tel)
    make_obj(f"{name}_Refractor", bm_tel, mats["brass_brushed"], col, smooth=True)
    # Fine brass lightning spire
    add_prism(f"{name}_Spire", (x, y, dome_z + 0.46), 0.018, 0.24, mats["brass_brushed"], col, segs=8, r_top=0.005, bevel=0.0)


# ---------------------------------------------------------------------------
# Main Build — Option B
# ---------------------------------------------------------------------------
def build_option_b():
    clear_scene()
    mats = build_materials()

    col_env = get_or_create_collection("Environment")
    col_harbor = get_or_create_collection("Harbor")
    col_tiers = get_or_create_collection("Tiers")
    col_turrets = get_or_create_collection("Octagonal_Turrets")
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
    add_ring_girder("Harbor_Promenade", 0.20, 2.29, 2.47, 0.08, mats["slate_steel"], col_harbor, segs=24)
    add_ring_girder("Harbor_BrassTrim", 0.25, 2.45, 2.49, 0.04, mats["brass_brushed"], col_harbor, segs=24)
    add_ring_girder("Harbor_GlowStrip", 0.245, 2.28, 2.30, 0.015, mats["guide_cyan"], col_harbor, segs=24)
    for i in range(12):
        a = i * math.tau / 12.0
        px, py = 2.38 * math.cos(a), 2.38 * math.sin(a)
        add_prism(f"Harbor_Pier_{i}", (px, py, 0.11), 0.075, 0.22, mats["obsidian_frame"], col_harbor, segs=8)
        if i % 3 == 0:
            add_basalt_cluster(f"Harbor_Basalt_{i}", px * 1.06, py * 1.06, 0.55, mats["basalt_rock"], col_harbor, seed_idx=i)

    # West (-X) Cantilevered Steel Causeway Bridge & Angled Suspension Gantry
    add_prism("West_Causeway_Deck", (-3.22, 0.0, 0.20), 0.30, 1.88, mats["slate_steel"], col_harbor, segs=4)
    # Replace with proper elongated box
    bpy.data.objects.remove(bpy.data.objects["West_Causeway_Deck"], do_unlink=True)
    bm_cw = bmesh.new()
    bmesh.ops.create_cube(bm_cw, size=1.0, matrix=Matrix.Translation((-3.22, 0.0, 0.20)) @ Matrix.Diagonal((1.88, 0.54, 0.08, 1.0)))
    make_obj("West_Causeway_Deck", bm_cw, mats["slate_steel"], col_harbor, smooth=False)
    # Causeway side rails & piers
    bm_cwr = bmesh.new()
    for sgn in (-1, 1):
        add_strut(bm_cwr, Vector((-4.12, sgn * 0.25, 0.34)), Vector((-2.28, sgn * 0.25, 0.34)), 0.025, segs=6)
        for xx in (-4.0, -3.4, -2.8):
            add_strut(bm_cwr, Vector((xx, sgn * 0.25, 0.02)), Vector((xx, sgn * 0.25, 0.34)), 0.036, segs=6)
    make_obj("West_Causeway_Frame", bm_cwr, mats["brass_brushed"], col_harbor, smooth=False)
    # Angled brass portal gantry with diagonal suspension cables
    add_beam("West_Gantry_L", Vector((-2.48, -0.40, 0.20)), Vector((-2.22, -0.26, 1.28)), 0.09, 0.09, mats["brass_brushed"], col_harbor)
    add_beam("West_Gantry_R", Vector((-2.48, 0.40, 0.20)), Vector((-2.22, 0.26, 1.28)), 0.09, 0.09, mats["brass_brushed"], col_harbor)
    add_beam("West_Gantry_Top", Vector((-2.22, -0.32, 1.28)), Vector((-2.22, 0.32, 1.28)), 0.08, 0.11, mats["obsidian_frame"], col_harbor)
    bm_cab = bmesh.new()
    bm_clev = bmesh.new()
    for sgn in (-1, 1):
        for xx in (-3.85, -3.15):
            p_top = Vector((-2.22, sgn * 0.26, 1.24))
            p_bot = Vector((xx, sgn * 0.25, 0.24))
            add_strut(bm_cab, p_top, p_bot, 0.012, segs=6)
            d_cab = (p_bot - p_top).normalized()
            add_clevis_bracket(bm_clev, p_top, d_cab, scale=0.72)
            add_clevis_bracket(bm_clev, p_bot, -d_cab, scale=0.72)
    make_obj("West_Gantry_Cables", bm_cab, mats["cable_steel"], col_harbor, smooth=False)
    bmesh.ops.bevel(bm_clev, geom=bm_clev.edges[:], offset=0.004, segments=1, affect="EDGES", clamp_overlap=True)
    make_obj("West_Gantry_Clevises", bm_clev, mats["brass_brushed"], col_harbor, smooth=False)

    # Inner bridge from Harbor Ring (X=-2.30) to T1 edge (X=-1.44)
    add_truss_pad("Causeway_Bridge_T1", (-1.87, 0.0, 0.24), 0.92, 0.46, mats["tier1_deck"], mats, col_harbor)

    # Minimalist Roblox player-scale figure (0.055 m tall, light cream capsule + head) on West causeway deck
    bm_fig = bmesh.new()
    fx, fy, fz = -3.08, 0.08, 0.24
    bmesh.ops.create_cone(bm_fig, cap_ends=True, segments=12, radius1=0.011, radius2=0.010, depth=0.036,
                          matrix=Matrix.Translation((fx, fy, fz + 0.020)))
    bmesh.ops.create_uvsphere(bm_fig, u_segments=12, v_segments=8, radius=0.010,
                              matrix=Matrix.Translation((fx, fy, fz + 0.046)))
    make_obj("Scale_Figure", bm_fig, mats["tier1_deck"], col_harbor, smooth=True)

    # Grounded Tiers — Outward-expanding angular ring girders + cantilevered truss pads
    tiers = [
        ("T1", 0.24, 1.44, 6, mats["tier1_deck"], 0.92),
        ("T2", 0.84, 1.68, 8, mats["tier2_deck"], 1.12),
        ("T3", 1.52, 1.92, 10, mats["tier3_deck"], 1.36),
        ("T4", 2.56, 2.16, 12, mats["tier4_deck"], 1.56),
        ("T5", 4.04, 2.16, 12, mats["tier5_deck"], 1.64),
    ]
    tier_meta = {}
    bm_cross = bmesh.new()
    bm_gussets = bmesh.new()
    for idx, (tname, z, half_s, pad_count, dmat, inner_r) in enumerate(tiers):
        add_ring_girder(f"{tname}_Girder", z - 0.06, inner_r, half_s, 0.10, mats["slate_steel"], col_tiers, segs=16)
        add_ring_girder(f"{tname}_BrassFlange", z - 0.125, inner_r * 0.99, half_s * 1.01, 0.04, mats["brass_brushed"], col_tiers, segs=16)
        # Open-center decorative brass gear ring on T2, T3, T4
        if idx in (1, 2, 3):
            add_toothed_gear_ring(f"{tname}_GearRing", z - 0.17, inner_r - 0.08, inner_r + 0.06, 0.045, 24 + idx * 4, mats["brass_antique"], col_tiers)

        # Diagonal steel cross-bracing & tension stays with chamfered brass collar gusset sockets!
        prev_z = 0.02 if idx == 0 else tiers[idx - 1][1]
        prev_r = half_s if idx == 0 else tiers[idx - 1][2]
        n_struts = 8
        for k in range(n_struts):
            a = k * math.tau / n_struts + idx * 0.15
            a_next = (k + 1) * math.tau / n_struts + idx * 0.15
            p0 = Vector((prev_r * 0.96 * math.cos(a), prev_r * 0.96 * math.sin(a), prev_z))
            p1 = Vector((half_s * 0.96 * math.cos(a), half_s * 0.96 * math.sin(a), z - 0.08))
            p1_n = Vector((half_s * 0.96 * math.cos(a_next), half_s * 0.96 * math.sin(a_next), z - 0.08))
            add_strut(bm_cross, p0, p1, 0.038, segs=6)
            add_strut(bm_cross, p0, p1_n, 0.022, segs=6)
            # Crisp chamfered brass gusset collar socket at slab joints
            for pt_g, rz_g in ((p0, a), (p1, a)):
                m_g = Matrix.Translation(pt_g) @ Matrix.Rotation(rz_g, 4, "Z") @ Matrix.Diagonal((0.105, 0.105, 0.075, 1.0))
                bmesh.ops.create_cube(bm_gussets, size=1.0, matrix=m_g)

        # Cantilevered truss pads anchored radially along ring girder
        pad_r = 0.5 * (inner_r + half_s)
        for p_i in range(pad_count):
            a = p_i * math.tau / pad_count + idx * 0.22
            if idx == 0 and abs(math.atan2(math.sin(a - math.pi), math.cos(a - math.pi))) < 0.35:
                continue
            px, py = pad_r * math.cos(a), pad_r * math.sin(a)
            add_truss_pad(f"{tname}_Pad_{p_i}", (px, py, z + 0.022), 0.42 + 0.03 * idx, 0.36 + 0.03 * idx, dmat, mats, col_tiers, rot_z=a)

        tier_meta[tname] = {"z": z, "half": half_s, "inner_r": inner_r}
    make_obj("Lattice_CrossBracing", bm_cross, mats["obsidian_frame"], col_tiers, smooth=False)
    bmesh.ops.bevel(bm_gussets, geom=bm_gussets.edges[:], offset=0.012, segments=1, affect="EDGES", clamp_overlap=True)
    make_obj("Lattice_GussetCollars", bm_gussets, mats["brass_brushed"], col_tiers, smooth=False)

    # T5 Perimeter guardrails & continuous radial walkway ring around open central sky-well
    add_ring_girder("T5_WalkwayRing", 4.04 + 0.010, 1.66, 2.14, 0.024, mats["slate_steel"], col_tiers, segs=32)
    add_ring_girder("T5_OuterRail_Top", 4.04 + 0.145, 2.14, 2.19, 0.028, mats["brass_brushed"], col_tiers, segs=32)
    add_ring_girder("T5_OuterRail_Mid", 4.04 + 0.075, 2.14, 2.19, 0.022, mats["guide_cyan"], col_tiers, segs=32)
    add_ring_girder("T5_InnerRail_Top", 4.04 + 0.135, 1.62, 1.67, 0.028, mats["brass_brushed"], col_tiers, segs=32)
    bm_t5p = bmesh.new()
    for p_i in range(24):
        pa = p_i * math.tau / 24.0
        for rr in (2.165, 1.645):
            m_p = Matrix.Translation((rr * math.cos(pa), rr * math.sin(pa), 4.04 + 0.072)) @ Matrix.Rotation(pa, 4, "Z") @ Matrix.Diagonal((0.036, 0.036, 0.14, 1.0))
            bmesh.ops.create_cube(bm_t5p, size=1.0, matrix=m_p)
    make_obj("T5_RailPosts", bm_t5p, mats["obsidian_frame"], col_tiers, smooth=False)

    # Twin External Double-Helix Spiral Ramp Ribbons strictly OUTSIDE diagonal cross-bracing (+0.14 m clear radial offset!)
    # Inner edge at T1: 1.71 - 0.13 = 1.58 > 1.38 + 0.14 (1.52); at T5: 2.43 - 0.13 = 2.30 > 2.07 + 0.14 (2.21)
    add_helix_ribbon("Helix_Alpha", z_start=0.24, z_end=4.04, r_start=1.71, r_end=2.43,
                     a_start=math.radians(175), a_turns=1.05, width=0.26, mats=mats, col=col_tiers, segs=112)
    add_helix_ribbon("Helix_Beta", z_start=0.24, z_end=4.04, r_start=1.71, r_end=2.43,
                     a_start=math.radians(-5), a_turns=1.05, width=0.26, mats=mats, col=col_tiers, segs=112)

    # 4 Asymmetric Faceted Octagonal Brass-and-Glass Astronomical Turrets
    # Heights per spec: 3.40, 4.55, 3.95, 4.85
    turret_specs = [
        ("Turret_NW", -2.30, 2.30, 4.85),
        ("Turret_NE", 2.30, 2.30, 4.55),
        ("Turret_SE", 2.30, -2.30, 3.95),
        ("Turret_SW", -2.30, -2.30, 3.40),
    ]
    bm_stays = bmesh.new()
    bm_stay_clev = bmesh.new()
    bm_walk_piers = bmesh.new()
    for tname, tx, ty, tz in turret_specs:
        look_in = math.atan2(-ty, -tx)
        add_octagonal_turret(tname, tx, ty, tz, mats, col_turrets, look_angle=look_in)
        # Low-profile radial causeway/bridge spoke connecting turret plinth to Harbor Promenade Ring
        dir_r = Vector((tx, ty, 0.0)).normalized()
        p_t = dir_r * (math.hypot(tx, ty) - 0.36)
        p_t.z = 0.24
        p_h = dir_r * 2.38
        p_h.z = 0.24
        add_beam(f"{tname}_Walk", p_t, p_h, 0.30, 0.09, mats["slate_steel"], col_harbor)
        side_w = dir_r.cross(Vector((0, 0, 1))).normalized()
        for sgn_w in (-1.0, 1.0):
            add_beam(f"{tname}_WalkRail_{int(sgn_w)}", p_t + side_w * (sgn_w * 0.14) + Vector((0, 0, 0.09)),
                     p_h + side_w * (sgn_w * 0.14) + Vector((0, 0, 0.09)), 0.032, 0.04, mats["brass_brushed"], col_harbor)
        p_mid_w = p_t.lerp(p_h, 0.5)
        add_strut(bm_walk_piers, Vector((p_mid_w.x, p_mid_w.y, 0.02)), Vector((p_mid_w.x, p_mid_w.y, 0.24)), 0.055, segs=8)
        # Thickened diagonal tension stay cable from turret mid-height to T4 ring WITH chamfered brass clevis brackets
        p_mid = Vector((tx, ty, min(tz - 0.85, 2.95)))
        ang_in = math.atan2(ty, tx)
        p_t4 = Vector((2.12 * math.cos(ang_in), 2.12 * math.sin(ang_in), 2.52))
        add_strut(bm_stays, p_mid, p_t4, 0.024, segs=8)
        d_stay = (p_t4 - p_mid).normalized()
        add_clevis_bracket(bm_stay_clev, p_mid, d_stay, scale=0.95)
        add_clevis_bracket(bm_stay_clev, p_t4, -d_stay, scale=1.05)
    make_obj("Turret_Walk_Piers", bm_walk_piers, mats["obsidian_frame"], col_harbor, smooth=False)
    make_obj("Turret_Tension_Stays", bm_stays, mats["cable_steel"], col_turrets, smooth=False)
    bmesh.ops.bevel(bm_stay_clev, geom=bm_stay_clev.edges[:], offset=0.006, segments=1, affect="EDGES", clamp_overlap=True)
    make_obj("Turret_Stay_Clevises", bm_stay_clev, mats["brass_brushed"], col_turrets, smooth=False)

    # Sun-Astrolabe Crown centered at (0, 0, 7.76)
    # Chunky engineered DUAL-GIMBAL armillary scaffold (2.1x-2.5x thickened struts + X-braces + brass gusset hubs!)
    crown_c = Vector((0.0, 0.0, 7.76))
    bm_aframe = bmesh.new()
    bm_hubs = bmesh.new()
    corner_angles = [math.radians(a) for a in (45, 135, 225, 315)]
    for i, a in enumerate(corner_angles):
        p_base1 = Vector((2.06 * math.cos(a - 0.14), 2.06 * math.sin(a - 0.14), 4.04))
        p_base2 = Vector((2.06 * math.cos(a + 0.14), 2.06 * math.sin(a + 0.14), 4.04))
        p_knee = Vector((1.72 * math.cos(a), 1.72 * math.sin(a), 5.85))
        p_pivot = Vector((1.30 * math.cos(a), 1.30 * math.sin(a), 7.76))
        add_strut(bm_aframe, p_base1, p_knee, 0.112, segs=8)
        add_strut(bm_aframe, p_base2, p_knee, 0.112, segs=8)
        add_strut(bm_aframe, p_knee, p_pivot, 0.104, segs=8)
        # Brass gusset hubs at bases, knee, and pivot
        for pt_h, sz_h in ((p_base1, 0.24), (p_base2, 0.24), (p_knee, 0.26), (p_pivot, 0.22)):
            m_h = Matrix.Translation(pt_h) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((sz_h, sz_h, sz_h * 0.72, 1.0))
            bmesh.ops.create_cube(bm_hubs, size=1.0, matrix=m_h)
        # Horizontal knee collar + X-diagonal cross-bracing between adjacent towers
        a_adj = corner_angles[(i + 1) % 4]
        p_adj_knee = Vector((1.72 * math.cos(a_adj), 1.72 * math.sin(a_adj), 5.85))
        p_adj_base = Vector((2.06 * math.cos(a_adj - 0.14), 2.06 * math.sin(a_adj - 0.14), 4.04))
        p_adj_piv = Vector((1.30 * math.cos(a_adj), 1.30 * math.sin(a_adj), 7.76))
        add_strut(bm_aframe, p_knee, p_adj_knee, 0.056, segs=8)
        add_strut(bm_aframe, p_base2, p_adj_knee, 0.040, segs=6)
        add_strut(bm_aframe, p_knee, p_adj_base, 0.040, segs=6)
        add_strut(bm_aframe, p_knee, p_adj_piv, 0.036, segs=6)
    make_obj("Crown_AFrame_Scaffold", bm_aframe, mats["obsidian_frame"], col_crown, smooth=False)
    bmesh.ops.bevel(bm_hubs, geom=bm_hubs.edges[:], offset=0.018, segments=1, affect="EDGES", clamp_overlap=True)
    make_obj("Crown_GussetHubs", bm_hubs, mats["brass_brushed"], col_crown, smooth=False)

    # Dual tilted gimbal structural rings (chunkier engineered silhouettes)
    add_torus("Crown_Gimbal_A", crown_c, 1.44, 0.068, mats["brass_brushed"], col_crown, major_segs=72, rot=(math.radians(32), math.radians(-24), 0))
    add_torus("Crown_Gimbal_B", crown_c, 1.36, 0.060, mats["obsidian_frame"], col_crown, major_segs=72, rot=(math.radians(-30), math.radians(28), math.radians(45)))

    # Grounded Astrolabe rings & Sun/Moons
    add_torus("AstroCradle", crown_c, 1.24, 0.048, mats["slate_steel"], col_crown, major_segs=72, rot=(0, 0, 0))
    add_torus("AstroOuter", crown_c, 1.28, 0.040, mats["brass_brushed"], col_crown, major_segs=72, rot=(math.radians(18), math.radians(14), 0))
    add_torus("AstroMeridian", crown_c, 1.02, 0.032, mats["guide_cyan"], col_crown, major_segs=64, rot=(math.radians(74), 0, math.radians(-34)))
    add_torus("AstroInner", crown_c, 0.76, 0.026, mats["brass_brushed"], col_crown, major_segs=56, rot=(math.radians(-48), math.radians(26), math.radians(22)))

    # ArmillarySun (d=0.32 -> r=0.16)
    bm_sun = bmesh.new()
    bmesh.ops.create_uvsphere(bm_sun, u_segments=28, v_segments=18, radius=0.16)
    sun_obj = make_obj("ArmillarySun", bm_sun, mats["sun_core"], col_crown, smooth=True)
    sun_obj.location = crown_c

    # 4 AstroMoons
    for i, off in enumerate([(1.04, 0.0, 0.14), (-0.86, 0.56, -0.18), (0.18, 1.00, 0.24), (-0.30, -0.96, -0.14)]):
        bm_m = bmesh.new()
        bmesh.ops.create_uvsphere(bm_m, u_segments=18, v_segments=12, radius=0.075)
        m_obj = make_obj(f"AstroMoon_{i}", bm_m, mats["moon_pearl"], col_crown, smooth=True)
        m_obj.location = crown_c + Vector(off)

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
    bg.inputs["Strength"].default_value = 0.98
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.74, 0.80, 0.88, 1.0)
    ramp.color_ramp.elements[1].position = 0.22
    ramp.color_ramp.elements[1].color = (0.56, 0.72, 0.90, 1.0)
    e2 = ramp.color_ramp.elements.new(0.55)
    e2.color = (0.24, 0.44, 0.76, 1.0)
    e3 = ramp.color_ramp.elements.new(1.0)
    e3.color = (0.10, 0.24, 0.56, 1.0)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])

    col_l = get_or_create_collection("Lighting")
    sun_data = bpy.data.lights.new("SunKey", type="SUN")
    sun_data.energy = 3.4
    sun_data.color = (1.0, 0.92, 0.80)
    sun_data.angle = math.radians(1.6)
    sun = bpy.data.objects.new("SunKey", sun_data)
    sun.rotation_euler = Euler((math.radians(50), math.radians(20), math.radians(-52)), "XYZ")
    col_l.objects.link(sun)

    fill_data = bpy.data.lights.new("FillBounce", type="AREA")
    fill_data.energy = 135.0
    fill_data.size = 11.0
    fill_data.color = (0.88, 0.91, 0.98)
    fill = bpy.data.objects.new("FillBounce", fill_data)
    fill.location = (-6.8, -4.8, 1.5)
    fill.rotation_euler = (Vector((0, 0, 2.4)) - fill.location).to_track_quat("-Z", "Y").to_euler()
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
        "option": "B",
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
    # Off-axis hero azimuth -161° (clears low SW turret completely!)
    az_h = math.radians(-161.0)
    cam_hero = make_camera("Cam_Hero", (15.0 * math.cos(az_h), 15.0 * math.sin(az_h), 3.35), (0.0, 0.0, 3.85), lens=26.0)
    cam_eye = make_camera("Cam_PlayerEye", (-4.02, -0.02, 0.54), (0.4, 0.0, 2.95), lens=18.0)
    az_o = math.radians(-156.0)
    cam_over = make_camera("Cam_Overview", (16.0 * math.cos(az_o), 16.0 * math.sin(az_o), 12.6), (0.0, 0.0, 3.6), lens=26.0)

    if not render_enabled:
        return
    for cam, out_path, spp, h_den, sharp in [
        (cam_hero, os.path.join(OUT_DIR, "option_b_hero.jpg"), 76, 5.5, 0.25),
        (cam_eye, os.path.join(OUT_DIR, "option_b_player_eye.jpg"), 76, 7.5, 0.25),
        (cam_over, os.path.join(OUT_DIR, "option_b_overview.jpg"), 76, 5.5, 0.25),
    ]:
        scene.camera = cam
        scene.cycles.samples = spp
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        denoise_image(out_path, h=h_den, sharpen=sharp)
        print(f"RENDERED: {out_path} ({spp} spp)")


def main():
    tier_meta = build_option_b()
    setup_world_and_lights()
    configure_cycles(960, 540)
    run_verification(tier_meta)
    render_views(render_enabled="--no-render" not in sys.argv)


if __name__ == "__main__":
    main()
