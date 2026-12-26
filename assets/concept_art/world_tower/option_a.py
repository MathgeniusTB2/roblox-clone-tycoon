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
