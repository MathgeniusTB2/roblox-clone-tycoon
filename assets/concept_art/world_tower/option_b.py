#!/usr/bin/env python3
"""Apex Clone Tycoon — Option B: Twilight Verdigris Art-Deco Spire (Round 7 Polish).

Blender 3.4.1+ / 5.x compatible.
Features:
- Monolithic tapering octagonal/diamond ziggurat central tower (T1-T5) with recessed T4-T5 window bays
- Warm amber glowing light ribs FLUSH inside octagonal buttresses (zero boxy protruding T4 fins)
- 4 TRUE lower Observatory Towers at (±2.54, ±2.54), Z=6.05 (chamfered charcoal-basalt stepped
  skyscrapers, monumental thickened bronze sky-bridges to Harbor Ring & T2/T4, stepped observation decks,
  ribbed verdigris domelets + glowing amber beacon lanterns)
- Thick monumental Art-Deco sunburst tiara Summit Crown (Z=7.76) mounted directly atop T5 core
- Seamless circular ocean disk (r=400, 64 segs) with isotropic 2-octave Noise ripples & radial horizon fade
- Deep indigo-teal twilight sky with warm peach-coral horizon rim glow for vivid amber contrast
"""
import argparse
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

SCALE = 0.01
SEA_Z = 0.02
HARBOR_R = 2.38
HARBOR_Z = 0.24
HARBOR_W = 0.22
CORNER_XY = 2.54
CORNER_TOP_Z = 6.05
CROWN_CENTER_Z = 7.76

TIER_DEFS = [
    ("T1", 0.24, 1.44, 0.60),
    ("T2", 0.84, 1.68, 0.68),
    ("T3", 1.52, 1.92, 1.04),
    ("T4", 2.56, 2.16, 1.48),
    ("T5", 4.04, 2.16, 1.32),
]


def _clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _get_col(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def _link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def _set_input(node, names, val):
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = val
            return


def _make_mat(name, color, roughness=0.42, metallic=0.0, specular=0.45,
              emission=None, emission_strength=0.0, alpha=1.0, bump_scale=0.0, bump_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_input(bsdf, ["Base Color"], (*color, 1.0))
    _set_input(bsdf, ["Roughness"], roughness)
    _set_input(bsdf, ["Metallic"], metallic)
    _set_input(bsdf, ["Specular IOR Level", "Specular"], specular)
    _set_input(bsdf, ["Alpha"], alpha)
    if emission is not None and emission_strength > 0.0:
        _set_input(bsdf, ["Emission Color", "Emission"], (*emission, 1.0))
        _set_input(bsdf, ["Emission Strength"], emission_strength)
    if bump_scale > 0.0 and bump_strength > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 4.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.02
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_water_mat(name, deep_color=(0.02, 0.09, 0.18), shallow_color=(0.06, 0.22, 0.32),
                    horizon_color=(0.34, 0.26, 0.34)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_input(bsdf, ["Roughness"], 0.36)
    _set_input(bsdf, ["Specular IOR Level", "Specular"], 0.26)
    _set_input(bsdf, ["Metallic"], 0.04)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    math_len = nt.nodes.new("ShaderNodeVectorMath")
    math_len.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], math_len.inputs[0])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 2.0
    mr.inputs["From Max"].default_value = 16.0
    mr.clamp = True
    nt.links.new(math_len.outputs["Value"], mr.inputs["Value"])

    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.inputs["Color1"].default_value = (*shallow_color, 1.0)
    mix.inputs["Color2"].default_value = (*deep_color, 1.0)
    nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])

    # Smooth radial horizon fog/fade blend (35..120 units)
    hmr = nt.nodes.new("ShaderNodeMapRange")
    hmr.inputs["From Min"].default_value = 35.0
    hmr.inputs["From Max"].default_value = 120.0
    hmr.clamp = True
    nt.links.new(math_len.outputs["Value"], hmr.inputs["Value"])

    hmix = nt.nodes.new("ShaderNodeMixRGB")
    hmix.inputs["Color2"].default_value = (*horizon_color, 1.0)
    nt.links.new(hmr.outputs["Result"], hmix.inputs["Fac"])
    nt.links.new(mix.outputs["Color"], hmix.inputs["Color1"])

    # Soft procedural shore foam band near R=1.4..3.7 (replaces flat sticker collar discs)
    f_warp = nt.nodes.new("ShaderNodeTexNoise")
    f_warp.inputs["Scale"].default_value = 3.8
    f_warp.inputs["Detail"].default_value = 4.0
    f_warp.inputs["Roughness"].default_value = 0.60
    nt.links.new(tc.outputs["Object"], f_warp.inputs["Vector"])

    f_warp_mr = nt.nodes.new("ShaderNodeMapRange")
    f_warp_mr.inputs["From Min"].default_value = 0.0
    f_warp_mr.inputs["From Max"].default_value = 1.0
    f_warp_mr.inputs["To Min"].default_value = -0.35
    f_warp_mr.inputs["To Max"].default_value = 0.35
    nt.links.new(f_warp.outputs["Fac"], f_warp_mr.inputs["Value"])

    f_r_pert = nt.nodes.new("ShaderNodeMath")
    f_r_pert.operation = "ADD"
    nt.links.new(math_len.outputs["Value"], f_r_pert.inputs[0])
    nt.links.new(f_warp_mr.outputs["Result"], f_r_pert.inputs[1])

    f_in = nt.nodes.new("ShaderNodeMapRange")
    f_in.inputs["From Min"].default_value = 1.32
    f_in.inputs["From Max"].default_value = 1.85
    f_in.clamp = True
    nt.links.new(f_r_pert.outputs["Value"], f_in.inputs["Value"])

    f_out = nt.nodes.new("ShaderNodeMapRange")
    f_out.inputs["From Min"].default_value = 2.85
    f_out.inputs["From Max"].default_value = 3.75
    f_out.inputs["To Min"].default_value = 1.0
    f_out.inputs["To Max"].default_value = 0.0
    f_out.clamp = True
    nt.links.new(f_r_pert.outputs["Value"], f_out.inputs["Value"])

    f_band = nt.nodes.new("ShaderNodeMath")
    f_band.operation = "MULTIPLY"
    nt.links.new(f_in.outputs["Result"], f_band.inputs[0])
    nt.links.new(f_out.outputs["Result"], f_band.inputs[1])

    f_froth = nt.nodes.new("ShaderNodeTexNoise")
    f_froth.inputs["Scale"].default_value = 11.5
    f_froth.inputs["Detail"].default_value = 4.5
    f_froth.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], f_froth.inputs["Vector"])

    f_froth_mr = nt.nodes.new("ShaderNodeMapRange")
    f_froth_mr.inputs["From Min"].default_value = 0.42
    f_froth_mr.inputs["From Max"].default_value = 0.78
    f_froth_mr.inputs["To Min"].default_value = 0.0
    f_froth_mr.inputs["To Max"].default_value = 0.28
    f_froth_mr.clamp = True
    nt.links.new(f_froth.outputs["Fac"], f_froth_mr.inputs["Value"])

    f_fac = nt.nodes.new("ShaderNodeMath")
    f_fac.operation = "MULTIPLY"
    nt.links.new(f_band.outputs["Value"], f_fac.inputs[0])
    nt.links.new(f_froth_mr.outputs["Result"], f_fac.inputs[1])

    f_mix = nt.nodes.new("ShaderNodeMixRGB")
    f_mix.inputs["Color2"].default_value = (0.48, 0.64, 0.70, 1.0)
    nt.links.new(f_fac.outputs["Value"], f_mix.inputs["Fac"])
    nt.links.new(hmix.outputs["Color"], f_mix.inputs["Color1"])
    nt.links.new(f_mix.outputs["Color"], bsdf.inputs["Base Color"])

    # 2-octave isotropic Noise ripples (ZERO Wave BANDS)
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 18.0
    n_macro.inputs["Detail"].default_value = 3.0
    n_macro.inputs["Roughness"].default_value = 0.55
    n_macro.inputs["Distortion"].default_value = 1.2
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 68.0
    n_micro.inputs["Detail"].default_value = 2.5
    n_micro.inputs["Roughness"].default_value = 0.50
    n_micro.inputs["Distortion"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    mul_micro = nt.nodes.new("ShaderNodeMath")
    mul_micro.operation = "MULTIPLY"
    mul_micro.inputs[1].default_value = 0.35
    nt.links.new(n_micro.outputs["Fac"], mul_micro.inputs[0])

    add_h = nt.nodes.new("ShaderNodeMath")
    add_h.operation = "ADD"
    nt.links.new(n_macro.outputs["Fac"], add_h.inputs[0])
    nt.links.new(mul_micro.outputs["Value"], add_h.inputs[1])

    # Noise-driven roughness variation (0.28 -> 0.44)
    rn = nt.nodes.new("ShaderNodeTexNoise")
    rn.inputs["Scale"].default_value = 2.2
    rn.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], rn.inputs["Vector"])
    rmr = nt.nodes.new("ShaderNodeMapRange")
    rmr.inputs["From Min"].default_value = 0.25
    rmr.inputs["From Max"].default_value = 0.75
    rmr.inputs["To Min"].default_value = 0.28
    rmr.inputs["To Max"].default_value = 0.44
    rmr.clamp = True
    nt.links.new(rn.outputs["Fac"], rmr.inputs["Value"])
    nt.links.new(rmr.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.055
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(add_h.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _mesh_obj(name, bm, mat, col, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    if mat is not None:
        obj.data.materials.append(mat)
    return _link_obj(obj, col)


def _cyl(name, center, r_bot, r_top, height, mat, col, segs=8, rot=(0, 0, 0), smooth=False):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=r_bot, radius2=r_top, depth=height
    )
    m = Matrix.Translation(center) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return _mesh_obj(name, bm, mat, col, smooth=smooth)


def _box(name, center, size, mat, col, rot_z=0.0, rot_y=0.0, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    m = Matrix.Translation(center) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Rotation(rot_y, 4, "Y")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return _mesh_obj(name, bm, mat, col, smooth=False)


def _ring(name, center, r_in, r_out, height, mat, col, segs=8, rot_z=math.pi / 8.0, smooth=False):
    bm = bmesh.new()
    z0, z1 = -height * 0.5, height * 0.5
    v_bi, v_bo, v_ti, v_to = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs + rot_z
        ca, sa = math.cos(a), math.sin(a)
        v_bi.append(bm.verts.new((r_in * ca, r_in * sa, z0)))
        v_bo.append(bm.verts.new((r_out * ca, r_out * sa, z0)))
        v_ti.append(bm.verts.new((r_in * ca, r_in * sa, z1)))
        v_to.append(bm.verts.new((r_out * ca, r_out * sa, z1)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((v_bi[i], v_bo[i], v_bo[j], v_bi[j]))
        bm.faces.new((v_to[i], v_ti[i], v_ti[j], v_to[j]))
        bm.faces.new((v_bo[i], v_to[i], v_to[j], v_bo[j]))
        bm.faces.new((v_ti[i], v_bi[i], v_bi[j], v_ti[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.translate(bm, vec=center, verts=bm.verts)
    return _mesh_obj(name, bm, mat, col, smooth=smooth)


def _torus(name, center, major_r, minor_r, mat, col, maj_segs=32, min_segs=10, rot=(0, 0, 0)):
    bm = bmesh.new()
    verts_grid = []
    for i in range(maj_segs):
        th = 2.0 * math.pi * i / maj_segs
        ct, st = math.cos(th), math.sin(th)
        ring = []
        for j in range(min_segs):
            ph = 2.0 * math.pi * j / min_segs
            cp, sp = math.cos(ph), math.sin(ph)
            ring.append(bm.verts.new(((major_r + minor_r * cp) * ct, (major_r + minor_r * cp) * st, minor_r * sp)))
        verts_grid.append(ring)
    for i in range(maj_segs):
        ni = (i + 1) % maj_segs
        for j in range(min_segs):
            nj = (j + 1) % min_segs
            bm.faces.new((verts_grid[i][j], verts_grid[ni][j], verts_grid[ni][nj], verts_grid[i][nj]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = Matrix.Translation(center) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return _mesh_obj(name, bm, mat, col, smooth=True)


def _dome_solid(name, center, radius, height, mat, col, segs=16, rings=10):
    bm = bmesh.new()
    base_ring = [bm.verts.new((radius * math.cos(2 * math.pi * i / segs),
                               radius * math.sin(2 * math.pi * i / segs), 0.0)) for i in range(segs)]
    prev = base_ring
    for r_i in range(1, rings):
        t = (r_i / rings) * (math.pi * 0.5)
        rr = radius * math.cos(t)
        zz = height * math.sin(t)
        cur = [bm.verts.new((rr * math.cos(2 * math.pi * i / segs),
                             rr * math.sin(2 * math.pi * i / segs), zz)) for i in range(segs)]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((prev[i], prev[j], cur[j], cur[i]))
        prev = cur
    apex = bm.verts.new((0.0, 0.0, height))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((prev[i], prev[j], apex))
    bm.faces.new(list(reversed(base_ring)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.translate(bm, vec=center, verts=bm.verts)
    return _mesh_obj(name, bm, mat, col, smooth=True)


def _sphere(name, center, radius, mat, col, segs=20, rings=14):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    bmesh.ops.translate(bm, vec=center, verts=bm.verts)
    return _mesh_obj(name, bm, mat, col, smooth=True)


def _beam_between(name, p0, p1, thick, mat, col):
    v0, v1 = Vector(p0), Vector(p1)
    diff = v1 - v0
    length = diff.length
    mid = (v0 + v1) * 0.5
    q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(thick, thick, length), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ q.to_matrix().to_4x4(), verts=bm.verts)
    return _mesh_obj(name, bm, mat, col, smooth=False)


def _setup_world_and_lights():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Deco_Twilight_Sky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.02
    mr.inputs["From Max"].default_value = 0.88
    mr.clamp = True
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.interpolation = "B_SPLINE"
    elems = cr.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = (0.86, 0.42, 0.34, 1.0)  # Warm peach-coral twilight rim glow
    elems[1].position = 1.0
    elems[1].color = (0.02, 0.07, 0.16, 1.0)  # Deep midnight indigo zenith
    e1 = cr.color_ramp.elements.new(0.20)
    e1.color = (0.18, 0.28, 0.42, 1.0)        # Deep slate-teal transition
    e2 = cr.color_ramp.elements.new(0.52)
    e2.color = (0.05, 0.16, 0.28, 1.0)        # Rich indigo-teal mid-sky
    nt.links.new(mr.outputs["Result"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm peach-gold low key sun so dark basalt facets read crisply
    sun_d = bpy.data.lights.new("Twilight_Key", type="SUN")
    sun_d.energy = 3.1
    sun_d.color = (1.0, 0.78, 0.56)
    sun_d.angle = math.radians(5.2)
    sun = bpy.data.objects.new("Twilight_Key", sun_d)
    sun.rotation_euler = (math.radians(66), math.radians(8), math.radians(-42))
    bpy.context.scene.collection.objects.link(sun)

    # Cool teal rim fill
    rim_d = bpy.data.lights.new("Twilight_Rim", type="SUN")
    rim_d.energy = 1.4
    rim_d.color = (0.44, 0.78, 0.88)
    rim_d.angle = math.radians(14.0)
    rim = bpy.data.objects.new("Twilight_Rim", rim_d)
    rim.rotation_euler = (math.radians(58), math.radians(0), math.radians(138))
    bpy.context.scene.collection.objects.link(rim)


def _build_skiff(cx, cy, yaw, mat_hull, mat_trim, mat_glow, col):
    _box("Harbor_Skiff_Hull", (cx, cy, 0.068), (0.20, 0.58, 0.088), mat_hull, col, rot_z=yaw, bevel=0.025)
    _box("Harbor_Skiff_Deck", (cx, cy, 0.115), (0.14, 0.44, 0.02), mat_trim, col, rot_z=yaw)
    _sphere("Harbor_Skiff_Beacon", (cx, cy + 0.20, 0.16), 0.030, mat_glow, col, segs=12, rings=8)


def _build_scale_figure(name, cx, cy, base_z, mat_fig, col):
    _cyl(f"{name}_Body", (cx, cy, base_z + 0.032), 0.016, 0.012, 0.055, mat_fig, col, segs=8)
    _sphere(f"{name}_Head", (cx, cy, base_z + 0.072), 0.013, mat_fig, col, segs=10, rings=8)


def build_scene():
    _clear_scene()
    _setup_world_and_lights()

    col_env = _get_col("Environment")
    col_harbor = _get_col("Harbor_Ring")
    col_core = _get_col("Central_Tower")
    col_obs = _get_col("Corner_Observatories")
    col_crown = _get_col("Summit_Crown")

    m_water = _make_water_mat("Mat_Water_B")
    m_basalt = _make_mat("Mat_Basalt_B", (0.14, 0.16, 0.19), roughness=0.38, metallic=0.12, specular=0.52, bump_scale=20.0, bump_strength=0.03)
    m_slate = _make_mat("Mat_Slate_B", (0.22, 0.25, 0.29), roughness=0.42, metallic=0.18, specular=0.50)
    m_verdigris = _make_mat("Mat_Verdigris_B", (0.22, 0.56, 0.50), roughness=0.36, metallic=0.62, specular=0.55)
    m_bronze = _make_mat("Mat_Bronze_B", (0.76, 0.56, 0.28), roughness=0.24, metallic=0.88, specular=0.65)
    m_amber = _make_mat("Mat_AmberGlow_B", (1.0, 0.36, 0.04), roughness=0.18, emission=(1.0, 0.36, 0.04), emission_strength=1.5)
    m_win_glass = _make_mat("Mat_WindowGlass_B", (0.06, 0.12, 0.16), roughness=0.14, metallic=0.45, specular=0.75)
    m_fig = _make_mat("Mat_Figure_B", (0.82, 0.72, 0.52), roughness=0.50)

    # Massive circular ocean disk (r=400, 64 segs) at Z=SEA_Z
    bm_sea = bmesh.new()
    bmesh.ops.create_circle(bm_sea, cap_ends=True, cap_tris=False, segments=64, radius=400.0)
    bmesh.ops.translate(bm_sea, vec=(0.0, 0.0, SEA_Z), verts=bm_sea.verts)
    _mesh_obj("Ocean_Plane", bm_sea, m_water, col_env, smooth=True)

    # Octagonal Harbor Ring (R=2.38, Z=0.24, W=0.22)
    _ring("Harbor_Promenade", (0.0, 0.0, HARBOR_Z - 0.05), HARBOR_R - HARBOR_W * 0.5,
          HARBOR_R + HARBOR_W * 0.5, 0.10, m_slate, col_harbor, segs=32, rot_z=0.0, smooth=True)
    _ring("Harbor_Trim_Outer", (0.0, 0.0, HARBOR_Z + 0.025), HARBOR_R + HARBOR_W * 0.42,
          HARBOR_R + HARBOR_W * 0.50, 0.05, m_bronze, col_harbor, segs=32, rot_z=0.0, smooth=True)

    for i in range(8):
        a = i * math.pi / 4.0
        px, py = HARBOR_R * math.cos(a), HARBOR_R * math.sin(a)
        _cyl(f"Harbor_Pier_{i}", (px, py, (SEA_Z + HARBOR_Z - 0.04) * 0.5),
             0.17, 0.14, HARBOR_Z - 0.04 - SEA_Z, m_basalt, col_harbor, segs=8)
        _cyl(f"Harbor_BeaconBase_{i}", (px, py, HARBOR_Z + 0.12), 0.040, 0.028, 0.24, m_bronze, col_harbor, segs=8)
        _sphere(f"Harbor_Beacon_{i}", (px, py, HARBOR_Z + 0.26), 0.038, m_amber, col_harbor, segs=10, rings=8)

    # Central plinth (procedural shore foam is in Mat_Water_B)
    _cyl("Central_Sea_Plinth", (0.0, 0.0, SEA_Z + 0.11), 1.56, 1.48, 0.22, m_basalt, col_core, segs=8, rot=(0, 0, math.pi / 8.0))

    # West Causeway + Stepped Art-Deco Entry Pylons + Skiff + Figures
    _box("West_Causeway_Deck", (-3.32, 0.0, HARBOR_Z - 0.04), (1.72, 0.58, 0.08), m_slate, col_harbor)
    for sy in (-0.26, 0.26):
        _box(f"West_Causeway_Rail_{'L' if sy < 0 else 'R'}", (-3.32, sy, HARBOR_Z + 0.05), (1.72, 0.045, 0.10), m_bronze, col_harbor)
    for sy in (-0.30, 0.30):
        side_lbl = 'L' if sy < 0 else 'R'
        _box(f"West_Pylon_Base_{side_lbl}", (-4.02, sy, HARBOR_Z + 0.30), (0.24, 0.18, 0.60), m_basalt, col_harbor, bevel=0.015)
        _box(f"West_Pylon_Top_{side_lbl}", (-4.02, sy, HARBOR_Z + 0.72), (0.16, 0.12, 0.28), m_verdigris, col_harbor, bevel=0.01)
        # Stepped brass Art-Deco cap
        _box(f"West_Pylon_Cap1_{side_lbl}", (-4.02, sy, HARBOR_Z + 0.89), (0.20, 0.16, 0.06), m_bronze, col_harbor, bevel=0.008)
        _box(f"West_Pylon_Cap2_{side_lbl}", (-4.02, sy, HARBOR_Z + 0.95), (0.12, 0.10, 0.07), m_bronze, col_harbor, bevel=0.006)
        # Subtle amber slit sconces on inner and outer faces
        _box(f"West_Pylon_Glow_{side_lbl}", (-4.02, sy * 0.78, HARBOR_Z + 0.50), (0.04, 0.025, 0.52), m_amber, col_harbor)
        _box(f"West_Pylon_Sconce_{side_lbl}", (-4.14, sy, HARBOR_Z + 0.52), (0.022, 0.042, 0.34), m_amber, col_harbor)
    _build_skiff(-4.35, -0.78, math.radians(24), m_basalt, m_bronze, m_amber, col_harbor)
    _build_scale_figure("Figure_1", -3.72, -0.05, HARBOR_Z, m_fig, col_harbor)
    _build_scale_figure("Figure_2", -3.50, 0.08, HARBOR_Z, m_fig, col_harbor)

    # Central Monolithic Tapering Octagonal Ziggurat (T1-T5)
    # T1-T4 taper slightly inside the canonical deck rings; T5 rises into a stepped Art-Deco pyramid core!
    ziggurat_radii = [1.34, 1.38, 1.44, 1.50, 1.24]
    for idx, (tname, z0, r, h) in enumerate(TIER_DEFS):
        _cyl(f"{tname}_Deck", (0.0, 0.0, z0 - 0.06), r + 0.02, r - 0.02, 0.12, m_slate, col_core, segs=8, rot=(0, 0, math.pi / 8.0))
        _ring(f"{tname}_Parapet", (0.0, 0.0, z0 + 0.05), r - 0.10, r - 0.02, 0.10, m_bronze, col_core, segs=8, rot_z=math.pi / 8.0)
        zr = ziggurat_radii[idx]
        # Octagonal basalt core
        _cyl(f"{tname}_Core", (0.0, 0.0, z0 + h * 0.5), zr, zr * 0.90, h, m_basalt, col_core, segs=8, rot=(0, 0, math.pi / 8.0))
        # Verdigris frieze collar
        _ring(f"{tname}_VerdigrisFrieze", (0.0, 0.0, z0 + h - 0.08), zr * 0.84, zr * 0.96, 0.14, m_verdigris, col_core, segs=8, rot_z=math.pi / 8.0)
        # 8 Octagonal Buttresses with FLUSH amber glowing ribs (NO protruding boxy grey T4 fins!)
        for k in range(8):
            a = k * (math.pi / 4.0) + math.pi / 8.0
            bx, by = (zr * 0.94) * math.cos(a), (zr * 0.94) * math.sin(a)
            _box(f"{tname}_Buttress_{k}", (bx, by, z0 + h * 0.5), (0.20, 0.16, h), m_slate, col_core, rot_z=a, bevel=0.015)
            # Flush amber glow strip embedded inside the outer face of each buttress
            gx, gy = (zr * 0.94 + 0.092) * math.cos(a), (zr * 0.94 + 0.092) * math.sin(a)
            _box(f"{tname}_AmberRib_{k}", (gx, gy, z0 + h * 0.5), (0.028, 0.048, h * 0.86), m_amber, col_core, rot_z=a)
        # Subtle recessed vertical window-bay strips (dark glass + brass mullions) on T4-T5 frustum facets
        if tname in ("T4", "T5"):
            face_ap = (zr * 0.95) * math.cos(math.pi / 8.0)
            win_w = 0.24 if tname == "T4" else 0.19
            for k in range(8):
                fa = k * (math.pi / 4.0)
                wx, wy = face_ap * math.cos(fa), face_ap * math.sin(fa)
                _box(f"{tname}_WinBay_{k}", (wx, wy, z0 + h * 0.46), (0.045, win_w, h * 0.70), m_win_glass, col_core, rot_z=fa)
                # Center & side slender vertical brass mullions
                for mo in (-win_w * 0.48, 0.0, win_w * 0.48):
                    mx = wx - mo * math.sin(fa) + 0.018 * math.cos(fa)
                    my = wy + mo * math.cos(fa) + 0.018 * math.sin(fa)
                    _box(f"{tname}_WinMullion_{k}_{mo:.2f}", (mx, my, z0 + h * 0.46), (0.022, 0.020, h * 0.72), m_bronze, col_core, rot_z=fa)
        # Rooftop skylight, brass vent & lantern trim props on bare T3/T4 flat deck slabs
        if tname in ("T3", "T4"):
            deck_r = zr + 0.24 if tname == "T3" else zr + 0.30
            for k in range(8):
                pa = k * (math.pi / 4.0)
                px, py = deck_r * math.cos(pa), deck_r * math.sin(pa)
                if k % 2 == 0:
                    # Low stepped Art-Deco skylight with dark glass top & bronze frame
                    _box(f"{tname}_SkylightFrame_{k}", (px, py, z0 + 0.045), (0.16, 0.20, 0.09), m_bronze, col_core, rot_z=pa, bevel=0.008)
                    _box(f"{tname}_SkylightGlass_{k}", (px, py, z0 + 0.092), (0.11, 0.15, 0.02), m_win_glass, col_core, rot_z=pa)
                else:
                    # Verdigris deck vent housing + amber trim lantern bollard
                    _cyl(f"{tname}_Vent_{k}", (px, py, z0 + 0.055), 0.058, 0.044, 0.11, m_verdigris, col_core, segs=8)
                    _cyl(f"{tname}_VentCap_{k}", (px, py, z0 + 0.12), 0.068, 0.054, 0.025, m_bronze, col_core, segs=8)
                    bx_l = (r - 0.16) * math.cos(pa)
                    by_l = (r - 0.16) * math.sin(pa)
                    _cyl(f"{tname}_DeckPost_{k}", (bx_l, by_l, z0 + 0.09), 0.022, 0.018, 0.18, m_bronze, col_core, segs=8)
                    _sphere(f"{tname}_DeckLamp_{k}", (bx_l, by_l, z0 + 0.195), 0.028, m_amber, col_core, segs=10, rings=8)

    # T5 Soaring Stepped Art-Deco Pyramid Core (Z=5.36 -> 7.22)
    step_defs = [
        (5.36, 1.06, 0.62, m_basalt),
        (5.98, 0.82, 0.56, m_verdigris),
        (6.54, 0.58, 0.50, m_basalt),
        (7.04, 0.36, 0.42, m_bronze),
    ]
    for i, (zs, rr, hh, mm) in enumerate(step_defs):
        _cyl(f"T5_Step_{i}", (0.0, 0.0, zs + hh * 0.5), rr, rr * 0.88, hh, mm, col_core, segs=8, rot=(0, 0, math.pi / 8.0))
        _ring(f"T5_StepTrim_{i}", (0.0, 0.0, zs + hh - 0.03), rr * 0.82, rr * 0.94, 0.06, m_bronze, col_core, segs=8, rot_z=math.pi / 8.0)
        # Recessed dark-glass vertical window slits + vertical bronze mullion fins
        face_ap = (rr * 0.94) * math.cos(math.pi / 8.0)
        win_w = max(0.065, rr * 0.22)
        mull_offs = (-win_w * 0.48, 0.0, win_w * 0.48) if i <= 1 else (0.0,)
        for k in range(8):
            fa = k * (math.pi / 4.0)
            wx, wy = face_ap * math.cos(fa), face_ap * math.sin(fa)
            _box(f"T5_Step_{i}_WinSlit_{k}", (wx, wy, zs + hh * 0.46), (0.042, win_w, hh * 0.68), m_win_glass, col_core, rot_z=fa)
            for mo in mull_offs:
                mx = wx - mo * math.sin(fa) + 0.016 * math.cos(fa)
                my = wy + mo * math.cos(fa) + 0.016 * math.sin(fa)
                _box(f"T5_Step_{i}_WinMullion_{k}_{mo:.2f}", (mx, my, zs + hh * 0.46), (0.020, 0.018, hh * 0.72), m_bronze, col_core, rot_z=fa)

    # Monumental Art-Deco Sunburst Tiara Summit Crown (Z=7.76) — solidly anchored atop T5!
    _cyl("Crown_Base_Collar", (0.0, 0.0, 7.36), 0.40, 0.28, 0.32, m_bronze, col_crown, segs=16)
    _cyl("Crown_Central_Spire", (0.0, 0.0, 8.20), 0.14, 0.018, 1.96, m_bronze, col_crown, segs=8)
    _sphere("Crown_Amber_Core", (0.0, 0.0, CROWN_CENTER_Z), 0.32, m_amber, col_crown, segs=24, rings=16)
    # Chunky beveled concentric bronze halo at R=0.84
    _torus("Crown_Halo_Outer", (0.0, 0.0, CROWN_CENTER_Z), 0.84, 0.068, m_bronze, col_crown, maj_segs=32, min_segs=10)
    _torus("Crown_Halo_Inner", (0.0, 0.0, CROWN_CENTER_Z), 0.56, 0.042, m_verdigris, col_crown, maj_segs=32, min_segs=10)
    # 12 Bold Art-Deco Sunburst Rays radiating horizontally from pedestal/core through the halo
    for k in range(12):
        a = k * (math.pi / 6.0)
        rx, ry = 0.72 * math.cos(a), 0.72 * math.sin(a)
        _box(f"Crown_Ray_{k}", (rx, ry, CROWN_CENTER_Z), (0.68, 0.055, 0.068), m_bronze, col_crown, rot_z=a, bevel=0.01)
    # 8 Upward-angled vertical sunburst crown fins (30°-60° elevation) so tiara reads monumentally from hero & player_eye!
    for k in range(8):
        a = k * (math.pi / 4.0) + math.pi / 8.0
        elev = math.radians(42.0 if k % 2 == 0 else 58.0)
        fin_len = 0.92 if k % 2 == 0 else 0.78
        dist = 0.58 if k % 2 == 0 else 0.46
        fx = dist * math.cos(elev) * math.cos(a)
        fy = dist * math.cos(elev) * math.sin(a)
        fz = CROWN_CENTER_Z + dist * math.sin(elev)
        _box(f"Crown_TiaraFin_{k}", (fx, fy, fz), (fin_len, 0.042, 0.095),
             m_bronze if k % 2 == 0 else m_verdigris, col_crown, rot_z=a, rot_y=-elev, bevel=0.008)
    # 4 Welded bronze crown sockets at exact halo mid-radius 0.84
    for idx, a in enumerate((0.0, math.pi * 0.5, math.pi, math.pi * 1.5)):
        sx, sy = 0.84 * math.cos(a), 0.84 * math.sin(a)
        _sphere(f"Sunburst_{idx}_CrownSocket", (sx, sy, CROWN_CENTER_Z), 0.082, m_bronze, col_crown, segs=12, rings=8)

    # 4 TRUE Lower Observatory Towers at (±2.54, ±2.54), Z = 6.05
    corners = [(-CORNER_XY, -CORNER_XY), (CORNER_XY, -CORNER_XY), (CORNER_XY, CORNER_XY), (-CORNER_XY, CORNER_XY)]
    for i, (cx, cy) in enumerate(corners):
        t = f"Obs_Tower_{i}"
        _box(f"{t}_Plinth", (cx, cy, SEA_Z + 0.18), (0.86, 0.86, 0.36), m_basalt, col_obs, bevel=0.04)
        # Thick chamfered stepped Art-Deco skyscraper shaft
        _box(f"{t}_LowerShaft", (cx, cy, 1.85), (0.72, 0.72, 2.98), m_basalt, col_obs, bevel=0.06)
        _box(f"{t}_MidShaft", (cx, cy, 4.02), (0.58, 0.58, 1.48), m_slate, col_obs, bevel=0.05)
        # Vertical fluted bronze ribs on LowerShaft and MidShaft faces
        for off in (-0.18, 0.0, 0.18):
            _box(f"{t}_LoRibX_{off:.2f}_P", (cx + off, cy + 0.365, 1.85), (0.042, 0.032, 2.92), m_bronze, col_obs)
            _box(f"{t}_LoRibX_{off:.2f}_N", (cx + off, cy - 0.365, 1.85), (0.042, 0.032, 2.92), m_bronze, col_obs)
            _box(f"{t}_LoRibY_{off:.2f}_P", (cx + 0.365, cy + off, 1.85), (0.032, 0.042, 2.92), m_bronze, col_obs)
            _box(f"{t}_LoRibY_{off:.2f}_N", (cx - 0.365, cy + off, 1.85), (0.032, 0.042, 2.92), m_bronze, col_obs)
        for off in (-0.14, 0.14):
            _box(f"{t}_MiRibX_{off:.2f}_P", (cx + off, cy + 0.295, 4.02), (0.034, 0.028, 1.42), m_bronze, col_obs)
            _box(f"{t}_MiRibX_{off:.2f}_N", (cx + off, cy - 0.295, 4.02), (0.034, 0.028, 1.42), m_bronze, col_obs)
            _box(f"{t}_MiRibY_{off:.2f}_P", (cx + 0.295, cy + off, 4.02), (0.028, 0.034, 1.42), m_bronze, col_obs)
            _box(f"{t}_MiRibY_{off:.2f}_N", (cx - 0.295, cy + off, 4.02), (0.028, 0.034, 1.42), m_bronze, col_obs)
        # Horizontal bronze belt courses breaking up both shafts
        for bz, bsz in ((0.95, 0.78), (1.85, 0.78), (2.75, 0.78), (3.30, 0.76), (3.85, 0.64), (4.42, 0.64)):
            _box(f"{t}_Belt_{bz:.2f}", (cx, cy, bz), (bsz, bsz, 0.065), m_bronze, col_obs, bevel=0.01)
        # Corner amber vertical fins flush against lower shaft + chamfered verdigris corner pilasters & amber slit caps
        for sx in (-1, 1):
            for sy in (-1, 1):
                _box(f"{t}_Glow_{sx}_{sy}", (cx + sx * 0.34, cy + sy * 0.34, 1.92), (0.045, 0.045, 2.50), m_amber, col_obs)
                # Chamfered bronze cap collar atop lower amber glow strip
                _box(f"{t}_GlowCap_{sx}_{sy}", (cx + sx * 0.34, cy + sy * 0.34, 3.20), (0.068, 0.068, 0.075), m_bronze, col_obs, bevel=0.008)
                # Chamfered vertical verdigris corner pilasters hugging MidShaft
                _box(f"{t}_MidPilaster_{sx}_{sy}", (cx + sx * 0.275, cy + sy * 0.275, 4.02), (0.076, 0.076, 1.44), m_verdigris, col_obs, bevel=0.014)
                # Subtle glowing amber slit caps at top of each MidShaft pilaster
                _box(f"{t}_MidAmberCap_{sx}_{sy}", (cx + sx * 0.285, cy + sy * 0.285, 4.58), (0.042, 0.042, 0.24), m_amber, col_obs, bevel=0.005)
        # Stepped Art-Deco observation deck
        _box(f"{t}_ObsDeck", (cx, cy, 4.86), (0.82, 0.82, 0.20), m_bronze, col_obs, bevel=0.03)
        _ring(f"{t}_ObsRail", (cx, cy, 5.04), 0.34, 0.42, 0.14, m_verdigris, col_obs, segs=8, rot_z=math.pi / 8.0)
        # Ribbed verdigris domelet + glowing amber beacon lantern (top hits Z=6.05!)
        _cyl(f"{t}_LanternDrum", (cx, cy, 5.18), 0.28, 0.28, 0.28, m_basalt, col_obs, segs=12)
        _dome_solid(f"{t}_VerdigrisDome", (cx, cy, 5.32), 0.30, 0.38, m_verdigris, col_obs, segs=16, rings=10)
        _sphere(f"{t}_Beacon", (cx, cy, 5.82), 0.10, m_amber, col_obs, segs=14, rings=10)
        _cyl(f"{t}_SpireCap", (cx, cy, 5.98), 0.048, 0.012, 0.14, m_bronze, col_obs, segs=8)

        # Engineered Art-Deco trussed sky-bridges tying observatory into Harbor Ring AND T2 / T4!
        in_dir = Vector((-cx, -cy, 0.0)).normalized()
        harbor_pt = Vector((cx, cy, HARBOR_Z)) + in_dir * (Vector((cx, cy, 0.0)).length - HARBOR_R)
        _beam_between(f"{t}_HarborBridge", (cx, cy, HARBOR_Z), harbor_pt, 0.18, m_bronze, col_obs)

        for bname, r_in, z_lvl in (("SkyBridge_T2", 1.48, 0.90), ("SkyBridge_T4", 1.60, 2.66)):
            p_obs = Vector((cx, cy, z_lvl)) + in_dir * 0.34
            p_in = Vector((in_dir.x * (-r_in), in_dir.y * (-r_in), z_lvl))
            b_vec = p_in - p_obs
            b_len = b_vec.length
            b_mid = (p_obs + p_in) * 0.5
            yaw_b = math.atan2(in_dir.y, in_dir.x)
            side_b = Vector((-in_dir.y, in_dir.x, 0.0))
            # Level horizontal bronze deck slab
            _box(f"{t}_{bname}", b_mid, (b_len, 0.22, 0.068), m_bronze, col_obs, rot_z=yaw_b, bevel=0.008)
            # Horizontal side railings + vertical stanchions
            for s_side in (-1, 1):
                r_lbl = "L" if s_side < 0 else "R"
                r_off = side_b * (s_side * 0.098)
                _box(f"{t}_{bname}_Rail_{r_lbl}", b_mid + r_off + Vector((0.0, 0.0, 0.11)),
                     (b_len, 0.022, 0.024), m_bronze, col_obs, rot_z=yaw_b)
                for st_i, st_f in enumerate((0.18, 0.50, 0.82)):
                    st_p = p_obs + b_vec * st_f + r_off + Vector((0.0, 0.0, 0.055))
                    _cyl(f"{t}_{bname}_Stanchion_{r_lbl}_{st_i}", st_p, 0.014, 0.012, 0.10, m_bronze, col_obs, segs=6)
            # Small stepped bronze corbel brackets supporting each horizontal landing
            for end_lbl, end_p, step_dir in (("Out", p_obs, in_dir), ("In", p_in, -in_dir)):
                _box(f"{t}_{bname}_Bracket1_{end_lbl}", end_p + step_dir * 0.06 + Vector((0.0, 0.0, -0.065)),
                     (0.22, 0.24, 0.06), m_verdigris, col_obs, rot_z=yaw_b, bevel=0.008)
                _box(f"{t}_{bname}_Bracket2_{end_lbl}", end_p + step_dir * 0.02 + Vector((0.0, 0.0, -0.135)),
                     (0.14, 0.20, 0.08), m_basalt, col_obs, rot_z=yaw_b, bevel=0.008)
            # Portal collars framing each landing
            _box(f"{t}_{bname}_CollarOut", p_obs + in_dir * 0.04 + Vector((0.0, 0.0, 0.10)), (0.14, 0.26, 0.26), m_verdigris, col_obs, rot_z=yaw_b, bevel=0.014)
            _box(f"{t}_{bname}_CollarIn", p_in - in_dir * 0.04 + Vector((0.0, 0.0, 0.10)), (0.14, 0.26, 0.26), m_verdigris, col_obs, rot_z=yaw_b, bevel=0.014)

    # Inner Harbor-to-T1 bronze bridges (E, N, S)
    for idx, a in enumerate((0.0, math.pi * 0.5, math.pi * 1.5)):
        p0 = (1.36 * math.cos(a), 1.36 * math.sin(a), HARBOR_Z)
        p1 = ((HARBOR_R - HARBOR_W * 0.4) * math.cos(a), (HARBOR_R - HARBOR_W * 0.4) * math.sin(a), HARBOR_Z)
        _beam_between(f"Inner_Bridge_{idx}", p0, p1, 0.22, m_slate, col_harbor)


def _create_camera(name, location, target, lens=35.0):
    cam_d = bpy.data.cameras.new(name)
    cam_d.lens = lens
    cam_d.clip_end = 600.0
    cam = bpy.data.objects.new(name, cam_d)
    cam.location = Vector(location)
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(cam)
    return cam


def _configure_cycles(samples=96, res_x=896, res_y=504):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.sample_clamp_direct = 4.5
    scene.cycles.sample_clamp_indirect = 1.5
    scene.cycles.use_denoising = False
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0.0


def render_views(out_dir, samples=96):
    os.makedirs(out_dir, exist_ok=True)
    _configure_cycles(samples=samples)
    views = {
        "option_b_hero.png": ((-17.4, -8.4, 6.0), (0.0, 0.0, 3.85), 32.0),
        "option_b_player_eye.png": ((-11.4, -4.4, 1.05), (0.0, 0.0, 3.95), 24.0),
        "option_b_overview.png": ((9.4, 8.6, 16.5), (0.0, 0.0, 3.10), 30.0),
    }
    scene = bpy.context.scene
    for fname, (loc, tgt, lens) in views.items():
        cam = _create_camera(fname, loc, tgt, lens)
        scene.camera = cam
        scene.render.filepath = os.path.join(out_dir, fname)
        bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="/tmp/qa_probes/r6_raw")
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--no-render", action="store_true")
    args = parser.parse_args(argv)
    build_scene()
    if not args.no_render:
        render_views(args.output_dir, samples=args.samples)


if __name__ == "__main__":
    main()
