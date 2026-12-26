"""
World Tower — Option A: Sunlit Aqueduct Sky-Citadel (Radial Mediterranean Viaducts)
================================================================================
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


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def set_smooth(obj, smooth=True):
    mesh = obj.data
    if not mesh or not hasattr(mesh, "polygons"):
        return
    vals = [smooth] * len(mesh.polygons)
    mesh.polygons.foreach_set("use_smooth", vals)
    mesh.update()


def make_mesh_obj(name, bm, mat=None, col=None, smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if col is None:
        col = bpy.context.scene.collection
    col.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    if smooth:
        safe_auto_smooth(mesh, 42.0)
    return obj


# ---------------------------------------------------------------------------
# Procedural Materials — Mediterranean Limestone, Turquoise Tile, Terracotta
# ---------------------------------------------------------------------------
def build_materials():
    mats = {}

    def pbr(name, color, rough=0.65, metal=0.0, spec=0.5, noise_scale=18.0,
            noise_var=0.07, bump_strength=0.06, emission=None, em_str=0.0,
            coat=0.0, alpha=1.0):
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
            noise.inputs["Detail"].default_value = 6.0
            noise.inputs["Roughness"].default_value = 0.62
            nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

            ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
            ao.samples = 8
            ao.inputs["Distance"].default_value = 0.25

            ramp = nt.nodes.new("ShaderNodeValToRGB")
            c0 = (max(0, color[0] - noise_var), max(0, color[1] - noise_var), max(0, color[2] - noise_var), 1.0)
            c1 = (min(1, color[0] + noise_var), min(1, color[1] + noise_var), min(1, color[2] + noise_var), 1.0)
            ramp.color_ramp.elements[0].position = 0.28
            ramp.color_ramp.elements[0].color = c0
            ramp.color_ramp.elements[1].position = 0.72
            ramp.color_ramp.elements[1].color = c1
            nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

            mix = nt.nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MULTIPLY"
            mix.inputs["Fac"].default_value = 0.32
            nt.links.new(ramp.outputs["Color"], mix.inputs["Color1"])
            nt.links.new(ao.outputs["Color"], mix.inputs["Color2"])
            nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])

            if bump_strength > 0:
                bump = nt.nodes.new("ShaderNodeBump")
                bump.inputs["Strength"].default_value = bump_strength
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
        if alpha < 1.0:
            set_bsdf(bsdf, "Alpha", alpha)
        mats[name] = mat
        return mat

    # Core architectural stones (deepened for rich crisp contrast against cerulean sky)
    pbr("travertine", (0.64, 0.52, 0.39), rough=0.68, noise_scale=14.0, noise_var=0.06, bump_strength=0.10)
    pbr("travertine_dark", (0.40, 0.31, 0.22), rough=0.78, noise_scale=16.0, noise_var=0.07, bump_strength=0.12)
    pbr("sandstone_warm", (0.66, 0.45, 0.27), rough=0.72, noise_scale=12.0, noise_var=0.06, bump_strength=0.09)
    pbr("marble_white", (0.72, 0.67, 0.58), rough=0.46, spec=0.52, coat=0.12, noise_scale=10.0, noise_var=0.03, bump_strength=0.04)

    # Signature accent materials
    pbr("turquoise_tile", (0.11, 0.59, 0.68), rough=0.26, spec=0.65, coat=0.45, noise_scale=28.0, noise_var=0.05, bump_strength=0.05)
    pbr("terracotta", (0.76, 0.31, 0.19), rough=0.74, noise_scale=22.0, noise_var=0.06, bump_strength=0.07)
    pbr("sail_cream", (0.93, 0.88, 0.78), rough=0.84, noise_scale=26.0, noise_var=0.04, bump_strength=0.04)
    pbr("gold_brushed", (0.88, 0.69, 0.27), rough=0.26, metal=0.92, spec=0.7, noise_scale=30.0, noise_var=0.04, bump_strength=0.02)
    pbr("brass_dark", (0.58, 0.44, 0.20), rough=0.34, metal=0.88, spec=0.6, noise_scale=28.0, noise_var=0.05, bump_strength=0.03)
    pbr("slit_dark", (0.04, 0.05, 0.08), rough=0.42, spec=0.2, noise_var=0.0, bump_strength=0.0)
    pbr("cypress_green", (0.18, 0.38, 0.19), rough=0.82, noise_scale=35.0, noise_var=0.08, bump_strength=0.12)

    # Grounded tier deck materials (exact RGB / 255)
    pbr("tier1_deck", (224 / 255.0, 194 / 255.0, 146 / 255.0), rough=0.58, noise_scale=16.0, noise_var=0.05, bump_strength=0.06)
    pbr("tier2_deck", (82 / 255.0, 198 / 255.0, 224 / 255.0), rough=0.28, spec=0.6, coat=0.35, noise_scale=20.0, noise_var=0.04, bump_strength=0.04)
    pbr("tier3_deck", (172 / 255.0, 168 / 255.0, 214 / 255.0), rough=0.44, spec=0.55, noise_scale=18.0, noise_var=0.04, bump_strength=0.05)
    pbr("tier4_deck", (242 / 255.0, 142 / 255.0, 72 / 255.0), rough=0.48, spec=0.52, noise_scale=18.0, noise_var=0.05, bump_strength=0.05)
    pbr("tier5_deck", (255 / 255.0, 216 / 255.0, 78 / 255.0), rough=0.32, metal=0.25, spec=0.65, coat=0.25, noise_scale=20.0, noise_var=0.04, bump_strength=0.04)

    # Emissive accents
    pbr("water_channel", (0.14, 0.72, 0.88), rough=0.06, spec=0.8, coat=0.6,
        noise_scale=24.0, noise_var=0.04, bump_strength=0.04,
        emission=(0.12, 0.68, 0.86), em_str=1.2)
    pbr("lantern_glow", (1.0, 0.82, 0.44), rough=0.2, noise_var=0.0,
        emission=(1.0, 0.78, 0.36), em_str=4.5)
    pbr("sun_core", (1.0, 0.90, 0.52), rough=0.15, noise_var=0.0,
        emission=(1.0, 0.86, 0.42), em_str=8.0)
    pbr("moon_pearl", (0.86, 0.94, 1.0), rough=0.18, metal=0.15, coat=0.5, noise_var=0.0,
        emission=(0.68, 0.86, 1.0), em_str=1.6)

    # Procedural reflective turquoise ocean with radial harbor foam/ripples (NO TexWave BANDS)
    ocean = bpy.data.materials.new("ocean")
    ocean.use_nodes = True
    nt = ocean.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Distance from origin for harbor ripple/foam variation
    vec_len = nt.nodes.new("ShaderNodeVectorMath")
    vec_len.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], vec_len.inputs[0])

    # Multi-scale noise wave bump (organic, zero banding)
    n_big = nt.nodes.new("ShaderNodeTexNoise")
    n_big.inputs["Scale"].default_value = 0.55
    n_big.inputs["Detail"].default_value = 5.0
    n_big.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], n_big.inputs["Vector"])

    n_med = nt.nodes.new("ShaderNodeTexNoise")
    n_med.inputs["Scale"].default_value = 3.2
    n_med.inputs["Detail"].default_value = 6.0
    n_med.inputs["Roughness"].default_value = 0.60
    nt.links.new(tc.outputs["Object"], n_med.inputs["Vector"])

    mix_n = nt.nodes.new("ShaderNodeMixRGB")
    mix_n.inputs["Fac"].default_value = 0.42
    nt.links.new(n_big.outputs["Fac"], mix_n.inputs["Color1"])
    nt.links.new(n_med.outputs["Fac"], mix_n.inputs["Color2"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.06
    nt.links.new(mix_n.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Shallow turquoise near tower -> deeper azure far out
    depth_ramp = nt.nodes.new("ShaderNodeValToRGB")
    depth_ramp.color_ramp.elements[0].position = 0.0
    depth_ramp.color_ramp.elements[0].color = (0.10, 0.58, 0.68, 1.0)
    e1 = depth_ramp.color_ramp.elements.new(0.20)
    e1.color = (0.06, 0.44, 0.60, 1.0)
    depth_ramp.color_ramp.elements[2].position = 0.85
    depth_ramp.color_ramp.elements[2].color = (0.04, 0.28, 0.48, 1.0)
    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 1.8
    map_r.inputs["From Max"].default_value = 18.0
    nt.links.new(vec_len.outputs["Value"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], depth_ramp.inputs["Fac"])

    # Subtle translucent radial shoreline foam around Harbor Ring (R=2.38)
    foam_sub = nt.nodes.new("ShaderNodeMath")
    foam_sub.operation = "SUBTRACT"
    foam_sub.inputs[1].default_value = 2.42
    nt.links.new(vec_len.outputs["Value"], foam_sub.inputs[0])

    foam_abs = nt.nodes.new("ShaderNodeMath")
    foam_abs.operation = "ABSOLUTE"
    nt.links.new(foam_sub.outputs["Value"], foam_abs.inputs[0])

    foam_add = nt.nodes.new("ShaderNodeMath")
    foam_add.operation = "ADD"
    nt.links.new(foam_abs.outputs["Value"], foam_add.inputs[0])
    foam_noise_scale = nt.nodes.new("ShaderNodeMath")
    foam_noise_scale.operation = "MULTIPLY"
    foam_noise_scale.inputs[1].default_value = 0.28
    nt.links.new(n_med.outputs["Fac"], foam_noise_scale.inputs[0])
    nt.links.new(foam_noise_scale.outputs["Value"], foam_add.inputs[1])

    foam_ramp = nt.nodes.new("ShaderNodeValToRGB")
    foam_ramp.color_ramp.elements[0].position = 0.14
    foam_ramp.color_ramp.elements[0].color = (0.86, 0.96, 0.98, 1.0)
    foam_ramp.color_ramp.elements[1].position = 0.36
    foam_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(foam_add.outputs["Value"], foam_ramp.inputs["Fac"])

    col_mix = nt.nodes.new("ShaderNodeMixRGB")
    col_mix.blend_type = "MIX"
    nt.links.new(foam_ramp.outputs["Color"], col_mix.inputs["Fac"])
    nt.links.new(depth_ramp.outputs["Color"], col_mix.inputs["Color1"])
    col_mix.inputs["Color2"].default_value = (0.82, 0.95, 0.98, 1.0)

    # Soft horizon fade into sky color (eliminates visible edge on circular ocean disc)
    hz_map = nt.nodes.new("ShaderNodeMapRange")
    hz_map.inputs["From Min"].default_value = 26.0
    hz_map.inputs["From Max"].default_value = 128.0
    hz_map.clamp = True
    nt.links.new(vec_len.outputs["Value"], hz_map.inputs["Value"])

    hz_mix = nt.nodes.new("ShaderNodeMixRGB")
    hz_mix.blend_type = "MIX"
    nt.links.new(hz_map.outputs["Result"], hz_mix.inputs["Fac"])
    nt.links.new(col_mix.outputs["Color"], hz_mix.inputs["Color1"])
    hz_mix.inputs["Color2"].default_value = (0.76, 0.85, 0.92, 1.0)
    nt.links.new(hz_mix.outputs["Color"], bsdf.inputs["Base Color"])

    r_mix = nt.nodes.new("ShaderNodeMapRange")
    r_mix.inputs["From Min"].default_value = 26.0
    r_mix.inputs["From Max"].default_value = 128.0
    r_mix.inputs["To Min"].default_value = 0.12
    r_mix.inputs["To Max"].default_value = 0.92
    r_mix.clamp = True
    nt.links.new(vec_len.outputs["Value"], r_mix.inputs["Value"])
    nt.links.new(r_mix.outputs["Result"], bsdf.inputs["Roughness"])

    em_mix = nt.nodes.new("ShaderNodeMapRange")
    em_mix.inputs["From Min"].default_value = 32.0
    em_mix.inputs["From Max"].default_value = 128.0
    em_mix.inputs["To Min"].default_value = 0.0
    em_mix.inputs["To Max"].default_value = 0.88
    em_mix.clamp = True
    nt.links.new(vec_len.outputs["Value"], em_mix.inputs["Value"])
    set_bsdf(bsdf, ["Emission Color", "Emission"], (0.76, 0.85, 0.92, 1.0))
    nt.links.new(em_mix.outputs["Result"], bsdf.inputs["Emission Strength"])

    set_bsdf(bsdf, ["Specular IOR Level", "Specular"], 0.65)
    set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], 0.35)
    mats["ocean"] = ocean
    return mats


# ---------------------------------------------------------------------------
# Geometry primitives
# ---------------------------------------------------------------------------
def add_box(bm, center, size, rot_z=0.0):
    mat = Matrix.Translation(center) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def add_beveled_box(name, center, size, mat, col, rot=(0, 0, 0), bevel=0.015):
    bm = bmesh.new()
    m = Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    obj = make_mesh_obj(name, bm, mat, col, smooth=False)
    obj.location = center
    obj.rotation_euler = rot
    return obj


def add_cylinder(name, center, radius, height, mat, col, segs=24, radius_top=None, smooth=True):
    bm = bmesh.new()
    r2 = radius if radius_top is None else radius_top
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=r2, depth=height)
    obj = make_mesh_obj(name, bm, mat, col, smooth=smooth)
    obj.location = center
    return obj


def add_ring_band(name, center, r_in, r_out, height, mat, col, segs=48, arc_start=0.0, arc_end=math.tau, smooth=True):
    bm = bmesh.new()
    full = abs(arc_end - arc_start) >= math.tau - 1e-4
    steps = segs if full else segs + 1
    z0, z1 = -height * 0.5, height * 0.5
    rings = []
    for i in range(steps):
        t = i / segs if full else i / segs
        a = arc_start + (arc_end - arc_start) * t
        ca, sa = math.cos(a), math.sin(a)
        v0 = bm.verts.new((r_in * ca, r_in * sa, z0))
        v1 = bm.verts.new((r_out * ca, r_out * sa, z0))
        v2 = bm.verts.new((r_out * ca, r_out * sa, z1))
        v3 = bm.verts.new((r_in * ca, r_in * sa, z1))
        rings.append((v0, v1, v2, v3))
    n = len(rings)
    for i in range(n if full else n - 1):
        a = rings[i]
        b = rings[(i + 1) % n]
        bm.faces.new((a[0], b[0], b[1], a[1]))
        bm.faces.new((a[1], b[1], b[2], a[2]))
        bm.faces.new((a[2], b[2], b[3], a[3]))
        bm.faces.new((a[3], b[3], b[0], a[0]))
    if not full:
        bm.faces.new((rings[0][0], rings[0][1], rings[0][2], rings[0][3]))
        bm.faces.new((rings[-1][3], rings[-1][2], rings[-1][1], rings[-1][0]))
    obj = make_mesh_obj(name, bm, mat, col, smooth=smooth)
    obj.location = center
    return obj


def add_torus(name, center, major_r, minor_r, mat, col, major_segs=64, minor_segs=14, rot=(0, 0, 0)):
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
    obj = make_mesh_obj(name, bm, mat, col, smooth=True)
    obj.location = center
    obj.rotation_euler = rot
    return obj


def add_arch_ribbon(name, pts, width, thickness, mat, col, up_hint=Vector((0, 0, 1)), smooth=True):
    """Extrude a rectangular beam along a 3D polyline."""
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            tangent = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tangent = (pts[-1] - pts[-2]).normalized()
        else:
            tangent = (pts[i + 1] - pts[i - 1]).normalized()
        side = tangent.cross(up_hint)
        if side.length < 1e-4:
            side = tangent.cross(Vector((1, 0, 0)))
        side.normalize()
        up = side.cross(tangent).normalized()
        hw, ht = width * 0.5, thickness * 0.5
        v0 = bm.verts.new(p - side * hw - up * ht)
        v1 = bm.verts.new(p + side * hw - up * ht)
        v2 = bm.verts.new(p + side * hw + up * ht)
        v3 = bm.verts.new(p - side * hw + up * ht)
        rings.append((v0, v1, v2, v3))
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((a[k], b[k], b[k2], a[k2]))
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    return make_mesh_obj(name, bm, mat, col, smooth=smooth)


def add_curved_viaduct_arcade(name, r_bot, r_top, z_bot, z_top, segs_total, arch_count, mat_stone, mat_dark, col, thickness=0.14, phase_offset=0.0):
    """Build a smooth curved Roman/Mediterranean aqueduct arcade ring with flared piers seated on stepped corbels on the lower ring slab."""
    bm_stone = bmesh.new()
    bm_trim = bmesh.new()
    h = z_top - z_bot
    arch_span = math.tau / arch_count
    pier_ang = arch_span * 0.16
    half_t = thickness * 0.5
    sub = 12  # smooth semicircular curve per arch bay

    for i in range(arch_count):
        a0 = i * arch_span + phase_offset
        ca0, sa0 = math.cos(a0), math.sin(a0)
        # Flared solid pier tapering radially from r_bot (flush on lower slab) to r_top (supporting upper slab)
        pw_bot = r_bot * pier_ang * 0.52
        pw_top = r_top * pier_ang * 0.52
        t_dir = Vector((-sa0, ca0, 0.0))
        r_dir = Vector((ca0, sa0, 0.0))
        p_b = r_dir * r_bot + Vector((0, 0, z_bot))
        p_t = r_dir * r_top + Vector((0, 0, z_top))
        b_ht = half_t + 0.016
        ring_b = [
            bm_stone.verts.new(p_b - r_dir * b_ht - t_dir * pw_bot),
            bm_stone.verts.new(p_b + r_dir * b_ht - t_dir * pw_bot),
            bm_stone.verts.new(p_b + r_dir * b_ht + t_dir * pw_bot),
            bm_stone.verts.new(p_b - r_dir * b_ht + t_dir * pw_bot),
        ]
        ring_t = [
            bm_stone.verts.new(p_t - r_dir * b_ht - t_dir * pw_top),
            bm_stone.verts.new(p_t + r_dir * b_ht - t_dir * pw_top),
            bm_stone.verts.new(p_t + r_dir * b_ht + t_dir * pw_top),
            bm_stone.verts.new(p_t - r_dir * b_ht + t_dir * pw_top),
        ]
        for k in range(4):
            k2 = (k + 1) % 4
            bm_stone.faces.new((ring_b[k], ring_b[k2], ring_t[k2], ring_t[k]))
        bm_stone.faces.new((ring_b[3], ring_b[2], ring_b[1], ring_b[0]))
        bm_stone.faces.new((ring_t[0], ring_t[1], ring_t[2], ring_t[3]))

        # Stepped stone corbel bracket/plinth resting strictly flush on lower ring slab (zero floating feet!)
        add_box(bm_trim, (r_bot * ca0, r_bot * sa0, z_bot + 0.025), (thickness + 0.095, r_bot * pier_ang * 1.48, 0.052), rot_z=a0)
        add_box(bm_trim, ((r_bot + (r_top - r_bot) * 0.14) * ca0, (r_bot + (r_top - r_bot) * 0.14) * sa0, z_bot + 0.072),
                (thickness + 0.068, r_bot * pier_ang * 1.28, 0.044), rot_z=a0)
        # Impost capital molding at top of pier
        add_box(bm_trim, (r_top * ca0, r_top * sa0, z_top - 0.040), (thickness + 0.056, r_top * pier_ang * 1.30, 0.050), rot_z=a0)

        # Continuous smooth curved spandrel wall between pier i and pier i+1 following the radial flare!
        ang_start = a0 + pier_ang * 0.44
        ang_end = (i + 1) * arch_span + phase_offset - pier_ang * 0.44
        z_spring = z_bot + h * 0.24
        arch_rise = h * 0.64
        seg_top = z_top - 0.015
        cols = []
        for s in range(sub + 1):
            t = s / sub
            ang = ang_start + (ang_end - ang_start) * t
            z_intr = min(seg_top - 0.035, z_spring + arch_rise * math.sin(t * math.pi))
            frac_intr = max(0.0, min(1.0, (z_intr - z_bot) / max(1e-4, h)))
            r_intr = r_bot + (r_top - r_bot) * frac_intr
            r_t_seg = r_bot + (r_top - r_bot) * ((seg_top - z_bot) / max(1e-4, h))
            ca, sa = math.cos(ang), math.sin(ang)
            v_ib = bm_stone.verts.new(((r_intr - half_t) * ca, (r_intr - half_t) * sa, z_intr))
            v_ob = bm_stone.verts.new(((r_intr + half_t) * ca, (r_intr + half_t) * sa, z_intr))
            v_ot = bm_stone.verts.new(((r_t_seg + half_t) * ca, (r_t_seg + half_t) * sa, seg_top))
            v_it = bm_stone.verts.new(((r_t_seg - half_t) * ca, (r_t_seg - half_t) * sa, seg_top))
            cols.append((v_ib, v_ob, v_ot, v_it))
        for s in range(sub):
            a_col, b_col = cols[s], cols[s + 1]
            for k in range(4):
                k2 = (k + 1) % 4
                bm_stone.faces.new((a_col[k], b_col[k], b_col[k2], a_col[k2]))
        bm_stone.faces.new((cols[0][3], cols[0][2], cols[0][1], cols[0][0]))
        bm_stone.faces.new((cols[-1][0], cols[-1][1], cols[-1][2], cols[-1][3]))

    bmesh.ops.recalc_face_normals(bm_stone, faces=bm_stone.faces[:])
    bmesh.ops.recalc_face_normals(bm_trim, faces=bm_trim.faces[:])
    make_mesh_obj(name, bm_stone, mat_stone, col, smooth=False)
    make_mesh_obj(name + "_Trim", bm_trim, mat_dark, col, smooth=False)


def add_coffered_pad(name, center, w, d, thickness, deck_mat, stone_mat, trim_mat, col, rot_z=0.0):
    """Build a floating terrace pad with staggered non-Z-fighting coffered ribs & crisp cornice clearance."""
    cx, cy, z_top = center
    # Top deck slab
    add_beveled_box(f"{name}_Deck", (cx, cy, z_top - thickness * 0.30), (w, d, thickness * 0.60),
                    deck_mat, col, rot=(0, 0, rot_z), bevel=0.012)
    # Perimeter cornice molding below deck (strictly below deck bottom, zero coplanar plane)
    add_beveled_box(f"{name}_Cornice", (cx, cy, z_top - thickness * 0.88), (w * 1.04, d * 1.04, thickness * 0.40),
                    stone_mat, col, rot=(0, 0, rot_z), bevel=0.01)
    # Coffered underside ribs — staggered X vs Y heights by 0.014 m so ZERO coplanar crossing artifacts!
    bm_ribs = bmesh.new()
    rib_h_x = thickness * 0.82
    rib_h_y = thickness * 0.66
    rib_z_base = z_top - thickness * 1.12
    for offset in (-w * 0.34, 0.0, w * 0.34):
        ox = offset * math.cos(rot_z)
        oy = offset * math.sin(rot_z)
        add_box(bm_ribs, (cx + ox, cy + oy, rib_z_base - rib_h_x * 0.5), (0.046, d * 0.86, rib_h_x), rot_z=rot_z)
    for offset in (-d * 0.34, 0.0, d * 0.34):
        ox = -offset * math.sin(rot_z)
        oy = offset * math.cos(rot_z)
        add_box(bm_ribs, (cx + ox, cy + oy, rib_z_base - rib_h_y * 0.5), (w * 0.86, 0.046, rib_h_y), rot_z=rot_z)
    # Lower stepped soffit plate dropped cleanly below rib undersides (-0.014 m gap)
    add_box(bm_ribs, (cx, cy, rib_z_base - rib_h_x - 0.022), (w * 0.70, d * 0.70, 0.036), rot_z=rot_z)
    make_mesh_obj(f"{name}_CofferRibs", bm_ribs, trim_mat, col, smooth=False)


def add_rotunda_tower(name, x, y, top_z, mats, col, look_angle=0.0):
    """Stepped white-travertine & turquoise-domed corner observatory rotunda with wide viewing slits & brass telescope."""
    z_ocean = 0.02
    base_r = 0.42
    # Ocean plinth & stepped podium
    add_cylinder(f"{name}_OceanPlinth", (x, y, z_ocean + 0.14), base_r * 1.28, 0.32, mats["travertine_dark"], col, segs=24, radius_top=base_r * 1.12)
    add_cylinder(f"{name}_Podium", (x, y, 0.36), base_r * 1.05, 0.28, mats["travertine"], col, segs=24)

    # Lower fluted drum from Z=0.50 up to mid_z
    body_bot = 0.50
    drum_top = top_z - 0.92
    drum_h = max(1.2, drum_top - body_bot)
    add_cylinder(f"{name}_LowerDrum", (x, y, body_bot + drum_h * 0.5), base_r * 0.82, drum_h, mats["travertine"], col, segs=20, radius_top=base_r * 0.72)

    # Fluted pilasters around the drum
    bm_pil = bmesh.new()
    for i in range(8):
        a = i * math.tau / 8.0
        px, py = x + base_r * 0.82 * math.cos(a), y + base_r * 0.82 * math.sin(a)
        add_box(bm_pil, (px, py, body_bot + drum_h * 0.5), (0.075, 0.095, drum_h * 0.96), rot_z=a)
    make_mesh_obj(f"{name}_Pilasters", bm_pil, mats["marble_white"], col, smooth=False)

    # Mid-level terracotta & gold belt courses
    mid_z = body_bot + drum_h * 0.48
    add_cylinder(f"{name}_BeltMid", (x, y, mid_z), base_r * 0.90, 0.09, mats["sandstone_warm"], col, segs=24)
    add_cylinder(f"{name}_Balcony", (x, y, drum_top + 0.04), base_r * 0.98, 0.10, mats["marble_white"], col, segs=24)
    add_ring_band(f"{name}_Balustrade", (x, y, drum_top + 0.15), base_r * 0.88, base_r * 0.95, 0.14, mats["travertine"], col, segs=24)

    # Observatory upper drum with wide dark viewing slits
    obs_bot = drum_top + 0.10
    obs_h = 0.48
    add_cylinder(f"{name}_ObsDrum", (x, y, obs_bot + obs_h * 0.5), base_r * 0.70, obs_h, mats["marble_white"], col, segs=20)
    # Recessed dark viewing slit facing inward/look_angle
    for offset in (0.0, math.pi * 0.5):
        a = look_angle + offset
        sx, sy = x + base_r * 0.68 * math.cos(a), y + base_r * 0.68 * math.sin(a)
        add_beveled_box(f"{name}_Slit_{int(math.degrees(offset))}", (sx, sy, obs_bot + obs_h * 0.52),
                        (0.10, 0.22, obs_h * 0.78), mats["slit_dark"], col, rot=(0, 0, a), bevel=0.005)
    # Brass refractor telescope peeking out toward tower center
    tx = x + base_r * 0.76 * math.cos(look_angle)
    ty = y + base_r * 0.76 * math.sin(look_angle)
    bm_tel = bmesh.new()
    m_rot = Matrix.Translation((tx, ty, obs_bot + obs_h * 0.56)) @ Matrix.Rotation(look_angle, 4, "Z") @ Matrix.Rotation(math.radians(68), 4, "Y")
    bmesh.ops.create_cone(bm_tel, cap_ends=True, segments=14, radius1=0.055, radius2=0.038, depth=0.42, matrix=m_rot)
    make_mesh_obj(f"{name}_Telescope", bm_tel, mats["brass_dark"], col, smooth=True)

    # Ribbed turquoise ceramic dome
    dome_z = obs_bot + obs_h - 0.02
    dome_r = base_r * 0.76
    bm_dome = bmesh.new()
    bmesh.ops.create_uvsphere(bm_dome, u_segments=24, v_segments=14, radius=dome_r)
    for v in list(bm_dome.verts):
        if v.co.z < -0.02:
            bm_dome.verts.remove(v)
        else:
            v.co.z *= 0.88
    dome_obj = make_mesh_obj(f"{name}_Dome", bm_dome, mats["turquoise_tile"], col, smooth=True)
    dome_obj.location = (x, y, dome_z)
    # Gold dome ribs & finial
    add_ring_band(f"{name}_DomeRim", (x, y, dome_z + 0.01), dome_r * 0.94, dome_r * 1.04, 0.06, mats["gold_brushed"], col, segs=24)
    add_cylinder(f"{name}_Finial", (x, y, dome_z + dome_r * 0.88 + 0.12), 0.035, 0.24, mats["gold_brushed"], col, segs=12, radius_top=0.008)

    # Terracotta accent lantern light inside loggia
    lx, ly = x + base_r * 0.82 * math.cos(look_angle), y + base_r * 0.82 * math.sin(look_angle)
    add_cylinder(f"{name}_Lamp", (lx, ly, mid_z + 0.10), 0.04, 0.08, mats["lantern_glow"], col, segs=10)


def add_catenary_sail(name, p0, p1, sag, width, mat, col, segs=12):
    """Draped catenary fabric sail between two arch anchor points."""
    bm = bmesh.new()
    axis = (p1 - p0).normalized()
    side = axis.cross(Vector((0, 0, 1)))
    if side.length < 1e-4:
        side = Vector((1, 0, 0))
    side.normalize()
    rows = []
    for i in range(segs + 1):
        t = i / segs
        pos = p0.lerp(p1, t)
        pos.z -= sag * math.sin(t * math.pi)
        w = width * (0.45 + 0.55 * math.sin(t * math.pi))
        v0 = bm.verts.new(pos - side * (w * 0.5))
        v1 = bm.verts.new(pos + side * (w * 0.5))
        rows.append((v0, v1))
    for i in range(segs):
        bm.faces.new((rows[i][0], rows[i + 1][0], rows[i + 1][1], rows[i][1]))
    obj = make_mesh_obj(name, bm, mat, col, smooth=True)
    mod = obj.modifiers.new("Solid", "SOLIDIFY")
    mod.thickness = 0.015
    return obj


def add_stair_ramp(name, p_start, p_end, width, mat_deck, mat_rail, col, support_z=None, mat_pier=None):
    """Programmatically connect exact (x, y, z_top) source edge to destination edge with arched support."""
    pts = []
    segs = 10
    for i in range(segs + 1):
        t = i / segs
        p = p_start.lerp(p_end, t)
        p.z += 0.04 * math.sin(t * math.pi)
        pts.append(p)
    add_arch_ribbon(f"{name}_Deck", pts, width, 0.06, mat_deck, col, smooth=False)
    # Side parapets
    horiz = Vector((p_end.x - p_start.x, p_end.y - p_start.y, 0.0))
    if horiz.length > 1e-4:
        side = horiz.normalized().cross(Vector((0, 0, 1))).normalized()
        for s_idx, sgn in enumerate((-1.0, 1.0)):
            rpts = [p + side * (sgn * width * 0.46) + Vector((0, 0, 0.075)) for p in pts]
            add_arch_ribbon(f"{name}_Rail_{s_idx}", rpts, 0.035, 0.09, mat_rail, col, smooth=False)
    # Vertical pier supports down to support_z so zero ramps float
    if support_z is not None and mat_pier is not None:
        for frac in (0.33, 0.67):
            p = p_start.lerp(p_end, frac)
            h = p.z - support_z
            if h > 0.08:
                add_cylinder(f"{name}_Pier_{int(frac*100)}", (p.x, p.y, support_z + h * 0.5),
                             0.045, h, mat_pier, col, segs=12)


# ---------------------------------------------------------------------------
# Main Build — Option A
# ---------------------------------------------------------------------------
def build_option_a():
    clear_scene()
    mats = build_materials()

    col_env = get_or_create_collection("Environment")
    col_harbor = get_or_create_collection("Harbor")
    col_tiers = get_or_create_collection("Tiers")
    col_towers = get_or_create_collection("Corner_Observatories")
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
    ocean = make_mesh_obj("Ocean", bm_oc, mats["ocean"], col_env, smooth=True)
    ocean.location = (0.0, 0.0, 0.02)

    # Harbor Promenade Ring (R=2.38, Z=0.24, width=0.18)
    add_ring_band("Harbor_Promenade", (0, 0, 0.24 - 0.04), 2.29, 2.47, 0.08, mats["travertine"], col_harbor, segs=64)
    add_ring_band("Harbor_Curb", (0, 0, 0.24 + 0.015), 2.44, 2.48, 0.05, mats["marble_white"], col_harbor, segs=64)
    add_ring_band("Harbor_Apron_Base", (0, 0, 0.11), 2.25, 2.52, 0.20, mats["travertine_dark"], col_harbor, segs=64)
    # Promenade arched piers into ocean
    for i in range(16):
        a = i * math.tau / 16.0
        px, py = 2.38 * math.cos(a), 2.38 * math.sin(a)
        add_cylinder(f"Harbor_Pier_{i}", (px, py, 0.10), 0.065, 0.22, mats["travertine_dark"], col_harbor, segs=12)
        if i % 2 == 0 and abs(a - math.pi) > 0.25:
            add_cylinder(f"Harbor_Bollard_{i}", (px * 1.02, py * 1.02, 0.34), 0.032, 0.16, mats["sandstone_warm"], col_harbor, segs=10)
            add_cylinder(f"Harbor_Lamp_{i}", (px * 1.02, py * 1.02, 0.44), 0.026, 0.05, mats["lantern_glow"], col_harbor, segs=10)

    # West (-X) Causeway Bridge into T1 entrance (R=2.38 outward to X=-4.10)
    add_beveled_box("West_Causeway_Deck", (-3.22, 0.0, 0.20), (1.88, 0.56, 0.08), mats["travertine"], col_harbor, bevel=0.01)
    for sgn in (-1, 1):
        add_beveled_box(f"West_Causeway_Rail_{sgn}", (-3.22, sgn * 0.26, 0.30), (1.86, 0.05, 0.13), mats["marble_white"], col_harbor, bevel=0.008)
    for x in (-3.95, -3.35, -2.75):
        for sgn in (-1, 1):
            add_cylinder(f"Causeway_Pier_{x:.1f}_{sgn}", (x, sgn * 0.24, 0.10), 0.055, 0.22, mats["travertine_dark"], col_harbor, segs=12)
            add_cylinder(f"Causeway_Lamp_{x:.1f}_{sgn}", (x, sgn * 0.26, 0.41), 0.026, 0.055, mats["lantern_glow"], col_harbor, segs=10)
    # West entry aqueduct gateway arch spanning causeway (ONE solid extruded arch with clean crest clearance!)
    gx = -2.52
    gr_mid = 0.30
    g_hw = 0.056  # radial half-thickness
    g_hx = 0.110  # X half-depth
    g_z_spring = 0.62
    for sgn in (-1, 1):
        py = sgn * gr_mid
        add_beveled_box(f"West_Gateway_Pier_{sgn}", (gx, py, 0.43), (0.23, 0.14, 0.38), mats["marble_white"], col_harbor, bevel=0.012)
        add_beveled_box(f"West_Gateway_Impost_{sgn}", (gx, py, g_z_spring - 0.01), (0.27, 0.18, 0.055), mats["travertine_dark"], col_harbor, bevel=0.010)
    bm_wg = bmesh.new()
    segs_wg = 24
    rings_wg = []
    for i in range(segs_wg + 1):
        a = math.pi * (i / segs_wg)
        if i == 0 or i == segs_wg:
            y_in, z_in = (gr_mid - g_hw) * math.cos(a), g_z_spring - 0.045
            y_out, z_out = (gr_mid + g_hw) * math.cos(a), g_z_spring - 0.045
        else:
            y_in, z_in = (gr_mid - g_hw) * math.cos(a), g_z_spring + (gr_mid - g_hw) * math.sin(a)
            y_out, z_out = (gr_mid + g_hw) * math.cos(a), g_z_spring + (gr_mid + g_hw) * math.sin(a)
        rings_wg.append((
            bm_wg.verts.new((gx - g_hx, y_in, z_in)),
            bm_wg.verts.new((gx + g_hx, y_in, z_in)),
            bm_wg.verts.new((gx + g_hx, y_out, z_out)),
            bm_wg.verts.new((gx - g_hx, y_out, z_out)),
        ))
    for i in range(len(rings_wg) - 1):
        a0, b0 = rings_wg[i], rings_wg[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm_wg.faces.new((a0[k], b0[k], b0[k2], a0[k2]))
    bm_wg.faces.new((rings_wg[0][3], rings_wg[0][2], rings_wg[0][1], rings_wg[0][0]))
    bm_wg.faces.new((rings_wg[-1][0], rings_wg[-1][1], rings_wg[-1][2], rings_wg[-1][3]))
    bmesh.ops.recalc_face_normals(bm_wg, faces=bm_wg.faces[:])
    bmesh.ops.bevel(bm_wg, geom=bm_wg.edges[:], offset=0.006, segments=1, affect="EDGES", clamp_overlap=True)
    make_mesh_obj("West_Gateway_Arch", bm_wg, mats["travertine"], col_harbor, smooth=True)

    # Causeway bridge inner segment from Harbor Ring (X=-2.29) to T1 west edge (X=-1.44)
    add_stair_ramp("Causeway_to_T1", Vector((-2.32, 0.0, 0.24)), Vector((-1.40, 0.0, 0.24)),
                   0.42, mats["tier1_deck"], mats["marble_white"], col_harbor, support_z=0.02, mat_pier=mats["travertine_dark"])

    # Minimalist Roblox player-scale figure (0.055 m tall, light cream capsule + head) on West causeway deck
    bm_fig = bmesh.new()
    fx, fy, fz = -3.08, 0.08, 0.24
    bmesh.ops.create_cone(bm_fig, cap_ends=True, segments=12, radius1=0.011, radius2=0.010, depth=0.036,
                          matrix=Matrix.Translation((fx, fy, fz + 0.020)))
    bmesh.ops.create_uvsphere(bm_fig, u_segments=12, v_segments=8, radius=0.010,
                              matrix=Matrix.Translation((fx, fy, fz + 0.046)))
    make_mesh_obj("Scale_Figure", bm_fig, mats["marble_white"], col_harbor, smooth=True)

    # Grounded Tiers (outward expanding, open-air center sky-well!)
    tiers = [
        ("T1", 0.24, 1.44, 6, mats["tier1_deck"], 0.88),
        ("T2", 0.84, 1.68, 8, mats["tier2_deck"], 1.08),
        ("T3", 1.52, 1.92, 10, mats["tier3_deck"], 1.32),
        ("T4", 2.56, 2.16, 12, mats["tier4_deck"], 1.52),
        ("T5", 4.04, 2.16, 12, mats["tier5_deck"], 1.62),
    ]

    tier_meta = {}
    for idx, (tname, z, half_s, pad_count, dmat, inner_r) in enumerate(tiers):
        ring_r = half_s
        # Radial curved viaduct ring supporting the entire tier (strict >= 0.015 m vertical separation!)
        add_ring_band(f"{tname}_Viaduct_Deck", (0, 0, z - 0.045), inner_r, ring_r, 0.09, mats["travertine"], col_tiers, segs=56)
        add_ring_band(f"{tname}_Viaduct_Cornice", (0, 0, z - 0.130), inner_r * 0.975, ring_r * 1.022, 0.052, mats["marble_white"], col_tiers, segs=56)

        # Arcade viaduct arches connecting this tier down to previous tier (or seabed for T1)
        prev_z = 0.02 if idx == 0 else tiers[idx - 1][1]
        arch_r_top = ring_r - 0.10
        arch_r_bot = arch_r_top if idx == 0 else (tiers[idx - 1][2] - 0.11)
        n_arches = 8 if idx < 2 else 10
        phase = 0.5 * (math.tau / n_arches) if idx in (0, 1, 2) else 0.0
        add_curved_viaduct_arcade(f"{tname}_Arcade", arch_r_bot, arch_r_top, prev_z, z - 0.08, 48, n_arches,
                                  mats["travertine"], mats["travertine_dark"], col_tiers, thickness=0.11, phase_offset=phase)

        # Outer stone diagonal flying buttress struts anchoring outward-expanding rings
        if idx > 0:
            prev_r = tiers[idx - 1][2] - 0.10
            for k in range(6):
                a = k * math.tau / 6.0 + idx * 0.25
                p0 = Vector((prev_r * math.cos(a), prev_r * math.sin(a), prev_z))
                p1 = Vector(((ring_r - 0.06) * math.cos(a), (ring_r - 0.06) * math.sin(a), z - 0.09))
                pm = p0.lerp(p1, 0.5)
                pm.z -= 0.06
                pts_b = [p0.lerp(pm, t) for t in (0, 0.5, 1.0)] + [pm.lerp(p1, t) for t in (0.5, 1.0)]
                add_arch_ribbon(f"{tname}_FlyButtress_{k}", pts_b, 0.09, 0.09, mats["marble_white"], col_tiers, smooth=False)

        # Cyan aqueduct water trough inlaid along T2 and T3 viaduct rings
        if idx in (1, 2):
            add_ring_band(f"{tname}_WaterChannel", (0, 0, z + 0.008), ring_r - 0.24, ring_r - 0.10, 0.025, mats["water_channel"], col_tiers, segs=56)

        # Articulated coffered terrace pads placed radially along the tier ring (leaving wide open sky-well!)
        pad_r = 0.5 * (inner_r + ring_r)
        pad_anchors = []
        for p_i in range(pad_count):
            a = p_i * math.tau / pad_count + idx * 0.18
            # Keep West entrance clear on T1
            if idx == 0 and abs(math.atan2(math.sin(a - math.pi), math.cos(a - math.pi))) < 0.35:
                continue
            px, py = pad_r * math.cos(a), pad_r * math.sin(a)
            pw = 0.44 + 0.04 * idx
            pd = 0.38 + 0.03 * idx
            add_coffered_pad(f"{tname}_Pad_{p_i}", (px, py, z + 0.022), pw, pd, 0.09, dmat,
                             mats["travertine"], mats["travertine_dark"], col_tiers, rot_z=a)
            pad_anchors.append((a, Vector((px, py, z))))

        # Small Mediterranean cypress accents on T1 & T2
        if idx in (0, 1):
            for c_i in range(4):
                ca = c_i * math.tau / 4.0 + math.pi * 0.25 + idx * 0.4
                cx, cy = (ring_r - 0.08) * math.cos(ca), (ring_r - 0.08) * math.sin(ca)
                add_cylinder(f"{tname}_Planter_{c_i}", (cx, cy, z + 0.06), 0.09, 0.12, mats["terracotta"], col_tiers, segs=12)
                add_cylinder(f"{tname}_Cypress_{c_i}", (cx, cy, z + 0.24), 0.055, 0.28, mats["cypress_green"], col_tiers, segs=10, radius_top=0.012)

        tier_meta[tname] = {"z": z, "half": half_s, "ring_r": ring_r, "inner_r": inner_r, "pads": pad_anchors}

    # Vertical water cascades connecting T3 -> T2 -> T1 -> Harbor
    for c_i, ca in enumerate((math.radians(38), math.radians(-118))):
        for z_top_w, z_bot_w, rw in ((1.52, 0.84, 1.72), (0.84, 0.24, 1.54)):
            wx, wy = rw * math.cos(ca), rw * math.sin(ca)
            add_beveled_box(f"Waterfall_{c_i}_{z_top_w:.2f}", (wx, wy, 0.5 * (z_top_w + z_bot_w)),
                            (0.03, 0.16, z_top_w - z_bot_w), mats["water_channel"], col_tiers, rot=(0, 0, ca), bevel=0.005)

    # Programmatically computed curved ramp staircases between EVERY consecutive tier
    ramp_specs = [
        ("T1", "T2", math.radians(142), math.radians(88)),
        ("T2", "T3", math.radians(55), math.radians(8)),
        ("T3", "T4", math.radians(-35), math.radians(-88)),
        ("T4", "T5", math.radians(-105), math.radians(-155)),
    ]
    for src, dst, a0, a1 in ramp_specs:
        z0, r0 = tier_meta[src]["z"], tier_meta[src]["ring_r"] - 0.10
        z1, r1 = tier_meta[dst]["z"], tier_meta[dst]["ring_r"] - 0.10
        segs = 18
        pts = []
        for s in range(segs + 1):
            t = s / segs
            ang = a0 + (a1 - a0) * t
            rad = r0 + (r1 - r0) * t + 0.08 * math.sin(t * math.pi)
            zz = z0 + (z1 - z0) * t
            pts.append(Vector((rad * math.cos(ang), rad * math.sin(ang), zz)))
        add_arch_ribbon(f"Ramp_{src}_{dst}", pts, 0.24, 0.06, mats["sandstone_warm"], col_tiers, smooth=True)
        # Articulated step risers along top surface of ramp
        bm_steps = bmesh.new()
        for s in range(segs):
            pm = pts[s].lerp(pts[s + 1], 0.5)
            ang_m = math.atan2(pm.y, pm.x)
            add_box(bm_steps, pm + Vector((0, 0, 0.032)), (0.21, 0.075, 0.028), rot_z=ang_m)
        make_mesh_obj(f"Ramp_{src}_{dst}_Steps", bm_steps, mats["travertine"], col_tiers, smooth=False)
        # Slender stone side parapets / balustrades with vertical baluster posts
        bm_rposts = bmesh.new()
        for sgn_i, sgn in enumerate((-1.0, 1.0)):
            rpts = []
            for p_idx, p in enumerate(pts):
                radial = Vector((p.x, p.y, 0.0)).normalized()
                rp = p + radial * (sgn * 0.115) + Vector((0, 0, 0.092))
                rpts.append(rp)
                if p_idx % 2 == 0:
                    ang_p = math.atan2(p.y, p.x)
                    add_box(bm_rposts, p + radial * (sgn * 0.115) + Vector((0, 0, 0.052)), (0.026, 0.026, 0.082), rot_z=ang_p)
            add_arch_ribbon(f"Ramp_{src}_{dst}_Rail_{sgn_i}", rpts, 0.034, 0.034, mats["marble_white"], col_tiers, smooth=True)
        make_mesh_obj(f"Ramp_{src}_{dst}_Balusters", bm_rposts, mats["travertine_dark"], col_tiers, smooth=False)
        # Support piers every quarter span down to source tier z
        for frac in (0.25, 0.5, 0.75):
            idx_p = int(frac * segs)
            p = pts[idx_p]
            h = p.z - z0
            if h > 0.06:
                add_cylinder(f"Ramp_{src}_{dst}_Pier_{int(frac*100)}", (p.x, p.y, z0 + h * 0.5),
                             0.042, h, mats["travertine"], col_tiers, segs=12)
        # Crisp small landing platform & parapet cap where the upper ramp meets T5 parapet
        if src == "T4" and dst == "T5":
            p_end = pts[-1]
            ang_end = math.atan2(p_end.y, p_end.x)
            add_beveled_box("Landing_T4_T5_Platform", (p_end.x, p_end.y, z1 - 0.015),
                            (0.34, 0.34, 0.075), mats["travertine"], col_tiers, rot=(0, 0, ang_end), bevel=0.012)
            add_beveled_box("Landing_T4_T5_ParapetCap", (p_end.x + 0.14 * math.cos(ang_end), p_end.y + 0.14 * math.sin(ang_end), z1 + 0.11),
                            (0.085, 0.38, 0.065), mats["marble_white"], col_tiers, rot=(0, 0, ang_end), bevel=0.010)
            for sgn_l in (-1.0, 1.0):
                tx_l, ty_l = -math.sin(ang_end), math.cos(ang_end)
                add_beveled_box(f"Landing_T4_T5_Post_{int(sgn_l)}",
                                (p_end.x + 0.14 * math.cos(ang_end) + sgn_l * 0.15 * tx_l,
                                 p_end.y + 0.14 * math.sin(ang_end) + sgn_l * 0.15 * ty_l,
                                 z1 + 0.055),
                                (0.055, 0.055, 0.11), mats["travertine_dark"], col_tiers, rot=(0, 0, ang_end), bevel=0.008)

    # Draped catenary terracotta & cream sails between outer arches (clear of West player-eye intrados sightline)
    sail_angles = [math.radians(a) for a in (15, 75, 225, 285, 345)]
    for i, a in enumerate(sail_angles):
        a2 = a + math.radians(32)
        p0 = Vector((2.16 * math.cos(a), 2.16 * math.sin(a), 2.40))
        p1 = Vector((2.16 * math.cos(a2), 2.16 * math.sin(a2), 2.40))
        add_catenary_sail(f"Sail_T4_{i}", p0, p1, sag=0.22, width=0.26,
                          mat=mats["terracotta"] if i % 2 == 0 else mats["sail_cream"], col=col_tiers)

    # 4 Asymmetric Stepped White-Travertine & Turquoise-Domed Rotunda Towers
    # Heights per spec: 3.55, 4.10, 4.65, 3.85
    tower_specs = [
        ("Tower_NW", -2.35, 2.35, 4.65),
        ("Tower_NE", 2.35, 2.35, 4.10),
        ("Tower_SE", 2.35, -2.35, 3.85),
        ("Tower_SW", -2.35, -2.35, 3.55),
    ]
    for tname, tx, ty, tz in tower_specs:
        look_in = math.atan2(-ty, -tx)
        add_rotunda_tower(tname, tx, ty, tz, mats, col_towers, look_angle=look_in)
        # Connect each rotunda base solidly to the Harbor Promenade Ring with a low-profile radial causeway spoke
        p_t = Vector((tx, ty, 0.24)).normalized() * (math.hypot(tx, ty) - 0.36)
        p_t.z = 0.24
        p_h = Vector((tx, ty, 0.24)).normalized() * 2.38
        p_h.z = 0.24
        add_stair_ramp(f"{tname}_Walk", p_t, p_h, 0.34, mats["travertine"], mats["marble_white"], col_harbor, support_z=0.02, mat_pier=mats["travertine_dark"])

    # T5 Continuous balustrade guardrails & radial sandstone walkway ring around open central sky-well
    add_ring_band("T5_WalkwayRing", (0, 0, 4.04 + 0.012), 1.64, 2.14, 0.024, mats["sandstone_warm"], col_tiers, segs=56)
    add_ring_band("T5_OuterBalustrade_Top", (0, 0, 4.04 + 0.145), 2.12, 2.19, 0.032, mats["marble_white"], col_tiers, segs=56)
    add_ring_band("T5_InnerBalustrade_Top", (0, 0, 4.04 + 0.135), 1.60, 1.66, 0.030, mats["marble_white"], col_tiers, segs=56)
    bm_bal = bmesh.new()
    for p_i in range(28):
        pa = p_i * math.tau / 28.0
        for rr in (2.155, 1.63):
            add_box(bm_bal, (rr * math.cos(pa), rr * math.sin(pa), 4.04 + 0.072), (0.042, 0.042, 0.14), rot_z=pa)
    make_mesh_obj("T5_Balusters", bm_bal, mats["travertine_dark"], col_tiers, smooth=False)

    # Sun-Astrolabe Crown centered at (0, 0, 7.76)
    crown_c = Vector((0.0, 0.0, 7.76))
    # Tripartite (3-rib) graceful arched limestone-and-gold aqueduct crown cradle (enriched mid-collar!)
    add_ring_band("Crown_MidCollar", (0, 0, 5.85), 1.72, 1.88, 0.082, mats["marble_white"], col_crown, segs=48)
    add_ring_band("Crown_MidCollar_Gold", (0, 0, 5.85), 1.885, 1.935, 0.040, mats["gold_brushed"], col_crown, segs=48)
    add_ring_band("Crown_MidCollar_GoldTop", (0, 0, 5.902), 1.73, 1.89, 0.024, mats["gold_brushed"], col_crown, segs=48)
    add_ring_band("Crown_MidCollar_GoldBot", (0, 0, 5.798), 1.73, 1.89, 0.024, mats["gold_brushed"], col_crown, segs=48)
    # Sculpted decorative finials & small arched struts around the crown mid-ring
    for f_i in range(6):
        fa = math.radians(30.0 + f_i * 60.0)
        fx, fy = 1.91 * math.cos(fa), 1.91 * math.sin(fa)
        # Decorative gold finial spire & orb
        add_cylinder(f"Crown_MidFinialBase_{f_i}", (fx, fy, 5.92), 0.048, 0.06, mats["gold_brushed"], col_crown, segs=12)
        add_cylinder(f"Crown_MidFinialSpire_{f_i}", (fx, fy, 6.03), 0.026, 0.16, mats["gold_brushed"], col_crown, segs=10, radius_top=0.006)
        bm_fo = bmesh.new()
        bmesh.ops.create_uvsphere(bm_fo, u_segments=12, v_segments=8, radius=0.032)
        fo = make_mesh_obj(f"Crown_MidFinialOrb_{f_i}", bm_fo, mats["moon_pearl"], col_crown, smooth=True)
        fo.location = (fx, fy, 6.12)
        # Small arched strut spanning cleanly beneath collar between stations
        if f_i % 2 == 1:
            fa_l = fa - math.radians(24.0)
            fa_r = fa + math.radians(24.0)
            pts_as = []
            for s in range(11):
                t = s / 10.0
                ang_s = fa_l + (fa_r - fa_l) * t
                zz_s = 5.79 - 0.18 * math.sin(t * math.pi)
                pts_as.append(Vector((1.80 * math.cos(ang_s), 1.80 * math.sin(ang_s), zz_s)))
            add_arch_ribbon(f"Crown_MidArchStrut_{f_i}", pts_as, 0.055, 0.055, mats["gold_brushed"], col_crown, smooth=True)
    for k in range(3):
        a = math.radians(62.0 + k * 120.0)
        p_base = Vector((1.92 * math.cos(a), 1.92 * math.sin(a), 4.04))
        p_mid1 = Vector((1.84 * math.cos(a), 1.84 * math.sin(a), 5.65))
        p_mid2 = Vector((1.48 * math.cos(a), 1.48 * math.sin(a), 6.92))
        p_top = Vector((1.24 * math.cos(a), 1.24 * math.sin(a), 7.76))
        # Buttress pedestal on T5
        add_beveled_box(f"Crown_Pedestal_{k}", (p_base.x, p_base.y, 4.24), (0.34, 0.34, 0.42),
                        mats["travertine"], col_crown, rot=(0, 0, a), bevel=0.02)
        # Graceful flying buttress diagonal prop into the lower third of each rib
        p_butt = Vector((1.82 * math.cos(a), 1.82 * math.sin(a), 5.35))
        p_foot = Vector((2.10 * math.cos(a), 2.10 * math.sin(a), 4.04))
        pts_fb = [p_foot.lerp(p_butt, t) for t in (0.0, 0.33, 0.67, 1.0)]
        add_arch_ribbon(f"Crown_FlyButtress_{k}", pts_fb, 0.11, 0.12, mats["sandstone_warm"], col_crown, smooth=False)
        # Smooth cubic bezier rib polyline
        pts_rib = []
        for s in range(21):
            t = s / 20.0
            u = 1.0 - t
            pt = (p_base * (u ** 3) + p_mid1 * (3 * u ** 2 * t) +
                  p_mid2 * (3 * u * t ** 2) + p_top * (t ** 3))
            pts_rib.append(pt)
        add_arch_ribbon(f"Crown_Rib_Stone_{k}", pts_rib, 0.14, 0.16, mats["travertine"], col_crown, smooth=True)
        # Gold inlay spine running up outer edge of each rib
        pts_gold = [p + Vector((math.cos(a), math.sin(a), 0)) * 0.085 for p in pts_rib]
        add_arch_ribbon(f"Crown_Rib_Gold_{k}", pts_gold, 0.055, 0.06, mats["gold_brushed"], col_crown, smooth=True)

    # Ornate AstroCradle (R=1.24) + Grounded Astrolabe rings & Sun/Moons
    add_torus("AstroCradle", crown_c, 1.24, 0.065, mats["marble_white"], col_crown, major_segs=72, rot=(0, 0, 0))
    add_torus("AstroOuter", crown_c, 1.28, 0.042, mats["gold_brushed"], col_crown, major_segs=72, rot=(math.radians(24), math.radians(12), 0))
    add_torus("AstroMeridian", crown_c, 1.02, 0.036, mats["turquoise_tile"], col_crown, major_segs=64, rot=(math.radians(78), 0, math.radians(38)))
    add_torus("AstroInner", crown_c, 0.76, 0.028, mats["gold_brushed"], col_crown, major_segs=56, rot=(math.radians(-42), math.radians(28), math.radians(14)))

    # ArmillarySun (d=0.32 -> radius=0.16)
    bm_sun = bmesh.new()
    bmesh.ops.create_uvsphere(bm_sun, u_segments=28, v_segments=18, radius=0.16)
    sun_obj = make_mesh_obj("ArmillarySun", bm_sun, mats["sun_core"], col_crown, smooth=True)
    sun_obj.location = crown_c

    # 4 AstroMoons
    moon_coords = [
        (1.02, 0.0, 0.16),
        (-0.88, 0.52, -0.18),
        (0.24, 1.00, 0.22),
        (-0.28, -0.98, -0.12),
    ]
    for i, off in enumerate(moon_coords):
        bm_m = bmesh.new()
        bmesh.ops.create_uvsphere(bm_m, u_segments=18, v_segments=12, radius=0.075)
        m_obj = make_mesh_obj(f"AstroMoon_{i}", bm_m, mats["moon_pearl"], col_crown, smooth=True)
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
    bg.inputs["Strength"].default_value = 0.95
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Smooth multi-stop vertical sky gradient (zero horizon banding)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    e0 = ramp.color_ramp.elements[0]
    e0.position = 0.0
    e0.color = (0.76, 0.85, 0.92, 1.0)
    e1 = ramp.color_ramp.elements[1]
    e1.position = 0.22
    e1.color = (0.64, 0.82, 0.96, 1.0)
    e2 = ramp.color_ramp.elements.new(0.55)
    e2.color = (0.30, 0.56, 0.86, 1.0)
    e3 = ramp.color_ramp.elements.new(1.0)
    e3.color = (0.14, 0.34, 0.68, 1.0)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])

    # Key sun angled to avoid blown-out white glare on upper-left overview ocean
    col_l = get_or_create_collection("Lighting")
    sun_data = bpy.data.lights.new("SunKey", type="SUN")
    sun_data.energy = 2.5
    sun_data.color = (1.0, 0.90, 0.76)
    sun_data.angle = math.radians(1.8)
    sun = bpy.data.objects.new("SunKey", sun_data)
    sun.rotation_euler = Euler((math.radians(52), math.radians(18), math.radians(-58)), "XYZ")
    col_l.objects.link(sun)

    # Soft cool fill sky bounce for crisp undersides
    fill_data = bpy.data.lights.new("FillBounce", type="AREA")
    fill_data.energy = 90.0
    fill_data.size = 10.0
    fill_data.color = (0.66, 0.82, 1.0)
    fill = bpy.data.objects.new("FillBounce", fill_data)
    fill.location = (-6.5, -5.0, 1.6)
    d = Vector((0, 0, 2.2)) - fill.location
    fill.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    col_l.objects.link(fill)


def make_camera(name, loc, target, lens=28.0):
    col = get_or_create_collection("Cameras")
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.05
    cam_data.clip_end = 250.0
    cam = bpy.data.objects.new(name, cam_data)
    cam.location = loc
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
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
    scene.view_settings.look = "Medium High Contrast" if "Medium High Contrast" in ("None", "Medium High Contrast") else "None"
    scene.view_settings.exposure = -0.45


def denoise_image(path, h=5, sharpen=0.22):
    import cv2
    import numpy as np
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
    total_objs = 0
    total_verts = 0
    total_faces = 0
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
        intruded = False
        for v in me.vertices:
            co = mw @ v.co
            min_co.x = min(min_co.x, co.x)
            min_co.y = min(min_co.y, co.y)
            min_co.z = min(min_co.z, co.z)
            max_co.x = max(max_co.x, co.x)
            max_co.y = max(max_co.y, co.y)
            max_co.z = max(max_co.z, co.z)
            if 0.60 <= co.z <= 6.20 and math.hypot(co.x, co.y) < 0.45:
                intruded = True
        if intruded:
            center_intruders.append(obj.name)
        obj.evaluated_get(depsgraph).to_mesh_clear()

    footprints = {k: round(v["half"] * 2.0, 2) for k, v in tier_meta.items()}
    report = {
        "option": "A",
        "objects": total_objs,
        "verts": total_verts,
        "faces": total_faces,
        "bbox_min": [round(min_co.x, 3), round(min_co.y, 3), round(min_co.z, 3)],
        "bbox_max": [round(max_co.x, 3), round(max_co.y, 3), round(max_co.z, 3)],
        "tier_footprints_m": footprints,
        "outward_expanding": (footprints["T1"] < footprints["T2"] < footprints["T3"] < footprints["T4"] <= footprints["T5"]),
        "center_skywell_intruders": center_intruders,
    }
    print("VERIFY_REPORT:", json.dumps(report))


def render_views(render_enabled=True):
    scene = bpy.context.scene
    # Off-axis hero azimuth -158° (clears SW corner tower at -135° completely!)
    az_h = math.radians(-158.0)
    cam_hero = make_camera("Cam_Hero", (14.8 * math.cos(az_h), 14.8 * math.sin(az_h), 3.45), (0.0, 0.0, 3.85), lens=26.0)
    # Player eye standing ON West causeway deck looking east & up through open center + crown
    cam_eye = make_camera("Cam_PlayerEye", (-4.00, 0.02, 0.55), (0.4, 0.0, 2.95), lens=18.0)
    # Elevated off-axis overview
    az_o = math.radians(-152.0)
    cam_over = make_camera("Cam_Overview", (16.8 * math.cos(az_o), 16.8 * math.sin(az_o), 13.0), (0.0, 0.0, 3.8), lens=26.0)

    if not render_enabled:
        return

    views = [
        (cam_hero, os.path.join(OUT_DIR, "option_a_hero.jpg"), 76, 5.5, 0.25),
        (cam_eye, os.path.join(OUT_DIR, "option_a_player_eye.jpg"), 76, 7.5, 0.25),
        (cam_over, os.path.join(OUT_DIR, "option_a_overview.jpg"), 76, 5.5, 0.25),
    ]
    for cam, out_path, spp, h_den, sharp in views:
        scene.camera = cam
        scene.cycles.samples = spp
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        denoise_image(out_path, h=h_den, sharpen=sharp)
        print(f"RENDERED: {out_path} ({spp} spp)")


def main():
    tier_meta = build_option_a()
    setup_world_and_lights()
    configure_cycles(960, 540)
    run_verification(tier_meta)
    no_render = "--no-render" in sys.argv
    render_views(render_enabled=not no_render)


if __name__ == "__main__":
    main()
