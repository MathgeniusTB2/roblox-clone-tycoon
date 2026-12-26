#!/usr/bin/env python3
"""Apex Clone Tycoon — Option A: Sunlit Solarpunk Citadel (Round 7 Polish).

Blender 3.4.1+ / 5.x compatible.
Features:
- Open classical terraced limestone amphitheater central tower (T1-T5) with organic varied Solarpunk greenery
- Smooth-shaded golden-domed T5 rotunda with ribbed meridians
- 4 TRUE lower Observatory Towers at (±2.54, ±2.54), Z=5.45 (slotted white+brass domes,
  widened curved brass refractor housing ring, recessed telescope slits, refractor barrels, viewing balconies)
- Sweeping Roman arched viaducts connecting observatories to widened Harbor Ring (R=2.38, W=0.22)
- Curved ribbed Mediterranean awning canopies hugging T2-T4 curvature on brass brackets
- Anchored Summit Crown (Z=7.76): central marble+brass pedestal runs straight through solar orb
  and top armillary ring into a welded brass collar hub supporting Crown_Finial_Top (zero floating parts)
- Seamless circular ocean disk (r=400, 64 segs) with isotropic 2-octave Noise ripples & radial horizon fade
- Rich cerulean Mediterranean sky dome (Map Range + B_SPLINE ColorRamp) for crisp white marble contrast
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
CORNER_TOP_Z = 5.45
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


def _make_mat(name, color, roughness=0.45, metallic=0.0, specular=0.45,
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


def _make_water_mat(name, deep_color=(0.05, 0.32, 0.50), shallow_color=(0.14, 0.56, 0.70),
                    horizon_color=(0.36, 0.68, 0.94)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_input(bsdf, ["Roughness"], 0.36)
    _set_input(bsdf, ["Specular IOR Level", "Specular"], 0.26)
    _set_input(bsdf, ["Metallic"], 0.03)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    math_len = nt.nodes.new("ShaderNodeVectorMath")
    math_len.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], math_len.inputs[0])

    # Shallow -> deep radial gradient near the tower
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 2.0
    mr.inputs["From Max"].default_value = 16.0
    mr.clamp = True
    nt.links.new(math_len.outputs["Value"], mr.inputs["Value"])

    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.inputs["Color1"].default_value = (*shallow_color, 1.0)
    mix.inputs["Color2"].default_value = (*deep_color, 1.0)
    nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])

    # Smooth radial horizon fog/fade blend (35..120 units) so sea melts seamlessly into sky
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
    f_froth_mr.inputs["To Max"].default_value = 0.36
    f_froth_mr.clamp = True
    nt.links.new(f_froth.outputs["Fac"], f_froth_mr.inputs["Value"])

    f_fac = nt.nodes.new("ShaderNodeMath")
    f_fac.operation = "MULTIPLY"
    nt.links.new(f_band.outputs["Value"], f_fac.inputs[0])
    nt.links.new(f_froth_mr.outputs["Result"], f_fac.inputs[1])

    f_mix = nt.nodes.new("ShaderNodeMixRGB")
    f_mix.inputs["Color2"].default_value = (0.76, 0.90, 0.94, 1.0)
    nt.links.new(f_fac.outputs["Value"], f_mix.inputs["Fac"])
    nt.links.new(hmix.outputs["Color"], f_mix.inputs["Color1"])
    nt.links.new(f_mix.outputs["Color"], bsdf.inputs["Base Color"])

    # 2-octave isotropic Noise ripples (ZERO Wave BANDS -> zero diagonal moiré/corduroy stripes)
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

    # Noise-driven roughness variation (0.28 -> 0.44) to suppress overview glare hotspot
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
    bump.inputs["Strength"].default_value = 0.05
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


def _cyl(name, center, r_bot, r_top, height, mat, col, segs=24, rot=(0, 0, 0), smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=r_bot, radius2=r_top, depth=height
    )
    m = Matrix.Translation(center) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return _mesh_obj(name, bm, mat, col, smooth=smooth)


def _box(name, center, size, mat, col, rot_z=0.0, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    m = Matrix.Translation(center) @ Matrix.Rotation(rot_z, 4, "Z")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return _mesh_obj(name, bm, mat, col, smooth=False)


def _ring(name, center, r_in, r_out, height, mat, col, segs=48, smooth=True):
    bm = bmesh.new()
    z0, z1 = -height * 0.5, height * 0.5
    v_bi, v_bo, v_ti, v_to = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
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


def _torus(name, center, major_r, minor_r, mat, col, maj_segs=48, min_segs=14, rot=(0, 0, 0)):
    bm = bmesh.new()
    verts_grid = []
    for i in range(maj_segs):
        th = 2.0 * math.pi * i / maj_segs
        ct, st = math.cos(th), math.sin(th)
        ring = []
        for j in range(min_segs):
            ph = 2.0 * math.pi * j / min_segs
            cp, sp = math.cos(ph), math.sin(ph)
            x = (major_r + minor_r * cp) * ct
            y = (major_r + minor_r * cp) * st
            z = minor_r * sp
            ring.append(bm.verts.new((x, y, z)))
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


def _dome_solid(name, center, radius, height, mat, col, segs=32, rings=12):
    bm = bmesh.new()
    # Closed solid dome with flat bottom at center.z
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


def _sphere(name, center, radius, mat, col, segs=24, rings=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    bmesh.ops.translate(bm, vec=center, verts=bm.verts)
    return _mesh_obj(name, bm, mat, col, smooth=True)


def _tube_along_points(name, pts, radius, mat, col, segs=10):
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        p = Vector(p)
        if i == 0:
            tan = (Vector(pts[1]) - p).normalized()
        elif i == len(pts) - 1:
            tan = (p - Vector(pts[i - 1])).normalized()
        else:
            tan = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        ref = Vector((0, 0, 1)) if abs(tan.z) < 0.92 else Vector((1, 0, 0))
        u = tan.cross(ref).normalized()
        v = tan.cross(u).normalized()
        ring = []
        for s in range(segs):
            a = 2 * math.pi * s / segs
            ring.append(bm.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * radius))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][ns], rings[i + 1][ns], rings[i + 1][s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mesh_obj(name, bm, mat, col, smooth=True)


def _arched_viaduct(name, p_start, p_end, z_deck, width, mat_stone, mat_trim, col, arches=3):
    ps = Vector((p_start[0], p_start[1], 0.0))
    pe = Vector((p_end[0], p_end[1], 0.0))
    diff = pe - ps
    length = diff.length
    ang = math.atan2(diff.y, diff.x)
    mid = (ps + pe) * 0.5
    # Deck beam
    _box(f"{name}_Deck", (mid.x, mid.y, z_deck - 0.045), (length, width, 0.09), mat_stone, col, rot_z=ang)
    # Parapets
    perp = Vector((-math.sin(ang), math.cos(ang), 0.0))
    for side in (-1, 1):
        off = perp * (side * (width * 0.44))
        _box(f"{name}_Rail_{side}", (mid.x + off.x, mid.y + off.y, z_deck + 0.05),
             (length, 0.032, 0.10), mat_trim, col, rot_z=ang)
    # Piers down to sea level
    for i in range(1, arches):
        t = i / arches
        p = ps.lerp(pe, t)
        ph = z_deck - SEA_Z
        _box(f"{name}_Pier_{i}", (p.x, p.y, SEA_Z + ph * 0.5), (0.14, width * 0.92, ph), mat_stone, col, rot_z=ang)
    # Arch ribs between piers
    for i in range(arches):
        t0, t1 = i / arches, (i + 1) / arches
        pts = []
        for s in range(9):
            ts = t0 + (t1 - t0) * (s / 8.0)
            p = ps.lerp(pe, ts)
            arch_z = z_deck - 0.24 + 0.17 * math.sin(math.pi * s / 8.0)
            pts.append((p.x, p.y, max(SEA_Z + 0.06, arch_z)))
        _tube_along_points(f"{name}_Arch_{i}", pts, 0.042, mat_trim, col, segs=8)


def _curved_awning(name, center_z, r_inner, r_outer, ang_center, ang_span, z_drop, mat_cloth, mat_brass, col):
    bm = bmesh.new()
    segs_a = 10
    segs_r = 5
    grid_top = []
    grid_bot = []
    thick = 0.022
    for ir in range(segs_r + 1):
        fr = ir / segs_r
        r = r_inner + (r_outer - r_inner) * fr
        # Smooth Mediterranean scallop arc drop
        z = center_z - z_drop * (fr ** 1.35) + 0.05 * math.sin(math.pi * fr)
        row_t, row_b = [], []
        for ia in range(segs_a + 1):
            fa = ia / segs_a - 0.5
            a = ang_center + fa * ang_span
            row_t.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z + thick * 0.5)))
            row_b.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z - thick * 0.5)))
        grid_top.append(row_t)
        grid_bot.append(row_b)
    for ir in range(segs_r):
        for ia in range(segs_a):
            bm.faces.new((grid_top[ir][ia], grid_top[ir + 1][ia], grid_top[ir + 1][ia + 1], grid_top[ir][ia + 1]))
            bm.faces.new((grid_bot[ir][ia + 1], grid_bot[ir + 1][ia + 1], grid_bot[ir + 1][ia], grid_bot[ir][ia]))
    for ia in range(segs_a):
        bm.faces.new((grid_top[0][ia], grid_top[0][ia + 1], grid_bot[0][ia + 1], grid_bot[0][ia]))
        bm.faces.new((grid_top[-1][ia + 1], grid_top[-1][ia], grid_bot[-1][ia], grid_bot[-1][ia + 1]))
    for ir in range(segs_r):
        bm.faces.new((grid_top[ir + 1][0], grid_top[ir][0], grid_bot[ir][0], grid_bot[ir + 1][0]))
        bm.faces.new((grid_top[ir][-1], grid_top[ir + 1][-1], grid_bot[ir + 1][-1], grid_bot[ir][-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _mesh_obj(name, bm, mat_cloth, col, smooth=True)
    # 3 Brass curved support ribs anchored to tier wall
    for k in (-0.42, 0.0, 0.42):
        a = ang_center + k * ang_span
        pts = [
            (r_inner * math.cos(a), r_inner * math.sin(a), center_z - 0.14),
            ((r_inner + 0.5 * (r_outer - r_inner)) * math.cos(a),
             (r_inner + 0.5 * (r_outer - r_inner)) * math.sin(a), center_z - 0.35 * z_drop),
            (r_outer * math.cos(a), r_outer * math.sin(a), center_z - z_drop),
        ]
        _tube_along_points(f"{name}_Rib_{int((k + 0.5) * 10)}", pts, 0.016, mat_brass, col, segs=8)


def _setup_world_and_lights():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Solarpunk_Sky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.05

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    # Map Z direction gently so horizon melts smoothly with zero narrow arc band
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.02
    mr.inputs["From Max"].default_value = 0.88
    mr.clamp = True
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.interpolation = "B_SPLINE"
    elems = cr.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = (0.36, 0.68, 0.94, 1.0)  # Rich cerulean horizon for crisp white marble pop
    elems[1].position = 1.0
    elems[1].color = (0.08, 0.28, 0.70, 1.0)  # Deep Mediterranean cobalt zenith
    e1 = cr.color_ramp.elements.new(0.22)
    e1.color = (0.24, 0.56, 0.90, 1.0)        # Clear cerulean mid-low sky
    e2 = cr.color_ramp.elements.new(0.55)
    e2.color = (0.14, 0.42, 0.84, 1.0)        # Rich cerulean mid-sky
    nt.links.new(mr.outputs["Result"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm morning key sun (softened exposure for crisp marble shadows without blowout)
    sun_d = bpy.data.lights.new("Morning_Sun", type="SUN")
    sun_d.energy = 2.65
    sun_d.color = (1.0, 0.93, 0.80)
    sun_d.angle = math.radians(4.8)
    sun = bpy.data.objects.new("Morning_Sun", sun_d)
    sun.rotation_euler = (math.radians(52), math.radians(10), math.radians(-38))
    bpy.context.scene.collection.objects.link(sun)

    # Cool sky fill sun (opposite side)
    fill_d = bpy.data.lights.new("Sky_Fill", type="SUN")
    fill_d.energy = 0.52
    fill_d.color = (0.64, 0.82, 1.0)
    fill_d.angle = math.radians(14.0)
    fill = bpy.data.objects.new("Sky_Fill", fill_d)
    fill.rotation_euler = (math.radians(65), math.radians(0), math.radians(135))
    bpy.context.scene.collection.objects.link(fill)


def _shrub_cluster(name, center, base_r, sx, sy, sz, yaw, seed, mat, col):
    """Irregular faceted Mediterranean shrub cluster (replaces uniform round golf-ball spheres)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=base_r)
    for i, v in enumerate(bm.verts):
        p = v.co
        bump = (
            0.22 * math.sin(p.x * 23.0 + seed * 1.7 + i * 0.13)
            + 0.18 * math.cos(p.y * 27.0 + seed * 2.3)
            + 0.14 * math.sin(p.z * 31.0 - seed * 1.1)
        )
        v.co.x *= sx * (1.0 + bump)
        v.co.y *= sy * (1.0 + bump * 0.85)
        v.co.z *= sz * (0.92 + 0.18 * math.sin(p.x * 19.0 + p.y * 17.0 + seed))
    m = Matrix.Translation(center) @ Matrix.Rotation(yaw, 4, "Z")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return _mesh_obj(name, bm, mat, col, smooth=False)


def _build_skiff(cx, cy, yaw, mat_hull, mat_trim, mat_sail, col):
    bm = bmesh.new()
    segs = 10
    length = 0.62
    width = 0.22
    pts = []
    for i in range(segs + 1):
        t = (i / segs) * 2.0 - 1.0
        y = t * (length * 0.5)
        w = width * 0.5 * math.sqrt(max(0.0, 1.0 - t * t))
        pts.append((y, w))
    top_l, top_r, bot_l, bot_r = [], [], [], []
    for y, w in pts:
        top_l.append(bm.verts.new((-w, y, 0.095)))
        top_r.append(bm.verts.new((w, y, 0.095)))
        bot_l.append(bm.verts.new((-w * 0.65, y, 0.025)))
        bot_r.append(bm.verts.new((w * 0.65, y, 0.025)))
    for i in range(segs):
        bm.faces.new((top_l[i], top_r[i], top_r[i + 1], top_l[i + 1]))
        bm.faces.new((bot_r[i], bot_l[i], bot_l[i + 1], bot_r[i + 1]))
        bm.faces.new((bot_l[i], top_l[i], top_l[i + 1], bot_l[i + 1]))
        bm.faces.new((top_r[i], bot_r[i], bot_r[i + 1], top_r[i + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = Matrix.Translation((cx, cy, 0.0)) @ Matrix.Rotation(yaw, 4, "Z")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    _mesh_obj("Harbor_Skiff_Hull", bm, mat_hull, col, smooth=True)
    _cyl("Harbor_Skiff_Mast", (cx, cy, 0.24), 0.012, 0.009, 0.34, mat_trim, col, segs=8)
    _box("Harbor_Skiff_Sail", (cx, cy + 0.04, 0.26), (0.012, 0.22, 0.20), mat_sail, col, rot_z=yaw)


def _build_scale_figure(name, cx, cy, base_z, mat_fig, col):
    _cyl(f"{name}_Body", (cx, cy, base_z + 0.032), 0.016, 0.012, 0.055, mat_fig, col, segs=10)
    _sphere(f"{name}_Head", (cx, cy, base_z + 0.072), 0.013, mat_fig, col, segs=10, rings=8)


def build_scene():
    _clear_scene()
    _setup_world_and_lights()

    col_env = _get_col("Environment")
    col_harbor = _get_col("Harbor_Ring")
    col_core = _get_col("Central_Tower")
    col_obs = _get_col("Corner_Observatories")
    col_crown = _get_col("Summit_Crown")

    # Materials
    m_water = _make_water_mat("Mat_Water_A", (0.05, 0.32, 0.50), (0.14, 0.56, 0.70))
    m_marble = _make_mat("Mat_Marble_A", (0.92, 0.89, 0.82), roughness=0.38, specular=0.45, bump_scale=18.0, bump_strength=0.025)
    m_limestone = _make_mat("Mat_Limestone_A", (0.85, 0.79, 0.68), roughness=0.52, specular=0.35, bump_scale=22.0, bump_strength=0.03)
    m_brass = _make_mat("Mat_Brass_A", (0.84, 0.66, 0.28), roughness=0.22, metallic=0.90, specular=0.65)
    m_bronze_dark = _make_mat("Mat_BronzeDark_A", (0.38, 0.26, 0.12), roughness=0.28, metallic=0.88, specular=0.62)
    m_gold = _make_mat("Mat_Gold_A", (0.94, 0.76, 0.28), roughness=0.18, metallic=0.94, specular=0.70)
    m_glass = _make_mat("Mat_Glass_A", (0.14, 0.56, 0.68), roughness=0.14, metallic=0.18, specular=0.72, alpha=1.0)
    m_awning = _make_mat("Mat_Awning_A", (0.62, 0.20, 0.10), roughness=0.58, specular=0.25)
    m_slit = _make_mat("Mat_Slit_A", (0.07, 0.11, 0.16), roughness=0.25, metallic=0.35)
    m_orb = _make_mat("Mat_SolarOrb_A", (1.0, 0.88, 0.54), roughness=0.12, emission=(1.0, 0.82, 0.42), emission_strength=4.2)
    m_green = _make_mat("Mat_TerraceGreen_A", (0.09, 0.28, 0.11), roughness=0.72, specular=0.18)
    m_olive = _make_mat("Mat_OliveLeaf_A", (0.16, 0.34, 0.13), roughness=0.68, specular=0.20)
    m_cypress = _make_mat("Mat_Cypress_A", (0.06, 0.22, 0.09), roughness=0.74, specular=0.15)
    m_fig = _make_mat("Mat_Figure_A", (0.14, 0.24, 0.36), roughness=0.55)

    # Massive circular ocean disk (r=400, 64 segs) at Z=SEA_Z so no diagonal slab edge ever appears
    bm_sea = bmesh.new()
    bmesh.ops.create_circle(bm_sea, cap_ends=True, cap_tris=False, segments=64, radius=400.0)
    bmesh.ops.translate(bm_sea, vec=(0.0, 0.0, SEA_Z), verts=bm_sea.verts)
    _mesh_obj("Ocean_Plane", bm_sea, m_water, col_env, smooth=True)

    # Harbor Ring (R=2.38, Z=0.24, W=0.22)
    _ring("Harbor_Promenade", (0.0, 0.0, HARBOR_Z - 0.05), HARBOR_R - HARBOR_W * 0.5,
          HARBOR_R + HARBOR_W * 0.5, 0.10, m_marble, col_harbor, segs=64)
    _ring("Harbor_Curb_Outer", (0.0, 0.0, HARBOR_Z + 0.025), HARBOR_R + HARBOR_W * 0.42,
          HARBOR_R + HARBOR_W * 0.50, 0.05, m_brass, col_harbor, segs=64)
    _ring("Harbor_Curb_Inner", (0.0, 0.0, HARBOR_Z + 0.025), HARBOR_R - HARBOR_W * 0.50,
          HARBOR_R - HARBOR_W * 0.44, 0.05, m_brass, col_harbor, segs=64)

    # 8 Grounded sea piers (procedural shore foam is in Mat_Water_A)
    for i in range(8):
        a = i * math.pi / 4.0
        px, py = HARBOR_R * math.cos(a), HARBOR_R * math.sin(a)
        _cyl(f"Harbor_Pier_{i}", (px, py, (SEA_Z + HARBOR_Z - 0.04) * 0.5),
             0.16, 0.13, HARBOR_Z - 0.04 - SEA_Z, m_limestone, col_harbor, segs=16)
        # Brass promenade lantern bollard
        _cyl(f"Harbor_Bollard_{i}", (px * 1.01, py * 1.01, HARBOR_Z + 0.11), 0.032, 0.024, 0.22, m_brass, col_harbor, segs=12)
        _sphere(f"Harbor_Lamp_{i}", (px * 1.01, py * 1.01, HARBOR_Z + 0.24), 0.042, m_orb, col_harbor, segs=12, rings=8)

    # Central T1 plinth
    _cyl("Central_Sea_Plinth", (0.0, 0.0, SEA_Z + 0.11), 1.54, 1.48, 0.22, m_limestone, col_core, segs=48)

    # West Causeway Entry Bridge + Classical Arch Gate + Skiff + Figures
    _box("West_Causeway_Deck", (-3.32, 0.0, HARBOR_Z - 0.04), (1.72, 0.56, 0.08), m_marble, col_harbor)
    for sy in (-0.25, 0.25):
        _box(f"West_Causeway_Rail_{'L' if sy < 0 else 'R'}", (-3.32, sy, HARBOR_Z + 0.05), (1.72, 0.045, 0.10), m_brass, col_harbor)
    for px in (-3.10, -4.02):
        for sy in (-0.20, 0.20):
            _cyl(f"Causeway_Pier_{px:.1f}_{sy:.1f}", (px, sy, SEA_Z + 0.10), 0.075, 0.065, 0.20, m_limestone, col_harbor, segs=12)
    # Entry arch gate at X=-4.02
    for sy in (-0.28, 0.28):
        _cyl(f"West_Gate_Col_{'L' if sy < 0 else 'R'}", (-4.02, sy, HARBOR_Z + 0.34), 0.065, 0.055, 0.68, m_marble, col_harbor, segs=16)
    _torus("West_Gate_Arch", (-4.02, 0.0, HARBOR_Z + 0.68), 0.28, 0.052, m_brass, col_harbor,
           maj_segs=28, min_segs=10, rot=(0.0, math.pi * 0.5, 0.0))
    _box("West_Gate_Lintel", (-4.02, 0.0, HARBOR_Z + 0.99), (0.14, 0.76, 0.08), m_marble, col_harbor)
    _build_skiff(-4.36, -0.78, math.radians(28), m_marble, m_brass, m_awning, col_harbor)
    _build_scale_figure("Figure_1", -3.72, -0.06, HARBOR_Z, m_fig, col_harbor)
    _build_scale_figure("Figure_2", -3.52, 0.09, HARBOR_Z, m_fig, col_harbor)

    # Central 5-Tier Classical Amphitheater Tower
    for idx, (tname, z0, r, h) in enumerate(TIER_DEFS):
        _cyl(f"{tname}_Deck", (0.0, 0.0, z0 - 0.06), r + 0.03, r, 0.12, m_marble, col_core, segs=48)
        _ring(f"{tname}_Balustrade", (0.0, 0.0, z0 + 0.055), r - 0.06, r, 0.11, m_limestone, col_core, segs=48)
        _ring(f"{tname}_Garden", (0.0, 0.0, z0 + 0.015), r - 0.28, r - 0.09, 0.03, m_green, col_core, segs=48)

        # Irregular faceted/layered dark-emerald shrub clusters spilling over outer balustrade ledges of T1-T4
        if tname in ("T1", "T2", "T3", "T4"):
            n_clusters = 12 if idx < 2 else 16
            for g_i in range(n_clusters):
                jitter = math.sin(g_i * 2.3 + idx * 1.7)
                a = 2.0 * math.pi * g_i / n_clusters + (idx * 0.21) + jitter * 0.065
                r_off = 0.015 + 0.045 * (0.5 + 0.5 * math.cos(g_i * 1.9 + idx * 2.1))
                gx = (r + r_off) * math.cos(a)
                gy = (r + r_off) * math.sin(a)
                g_mat = m_olive if g_i % 3 == 0 else (m_cypress if g_i % 5 == 0 else m_green)
                seed = idx * 31.0 + g_i * 7.3
                rad_main = 0.105 + 0.045 * (0.5 + 0.5 * math.sin(g_i * 3.1 + idx * 1.3))
                z_main = z0 + 0.08 + 0.05 * (0.5 + 0.5 * math.cos(g_i * 2.7 + idx * 0.9))
                sx_m = 0.92 + 0.34 * (0.5 + 0.5 * math.sin(seed * 1.1))
                sy_m = 0.85 + 0.30 * (0.5 + 0.5 * math.cos(seed * 1.7))
                sz_m = 0.62 + 0.36 * (0.5 + 0.5 * math.sin(seed * 0.7))
                _shrub_cluster(f"{tname}_Foliage_{g_i}", (gx, gy, z_main), rad_main,
                               sx_m, sy_m, sz_m, a + jitter * 0.5, seed, g_mat, col_core)
                # Secondary layered shoulder tuft for asymmetric cascading silhouette
                if g_i % 2 == 0:
                    sa = a + 0.095 * (1 if g_i % 4 == 0 else -1)
                    sx_p = (r + r_off - 0.04) * math.cos(sa)
                    sy_p = (r + r_off - 0.04) * math.sin(sa)
                    _shrub_cluster(f"{tname}_Tuft_{g_i}", (sx_p, sy_p, z_main + 0.032), rad_main * 0.68,
                                   1.15, 0.88, 0.72, sa, seed + 13.7, m_olive, col_core)
                # Hanging emerald ivy drape varying in drop depth down the rim face
                hx = (r + 0.052 + 0.018 * (g_i % 2)) * math.cos(a + 0.045)
                hy = (r + 0.052 + 0.018 * (g_i % 2)) * math.sin(a + 0.045)
                z_drape = z0 + 0.012 - 0.045 * (0.5 + 0.5 * math.sin(g_i * 2.1 + idx))
                _shrub_cluster(f"{tname}_Drape_{g_i}", (hx, hy, z_drape), 0.072 + 0.025 * (g_i % 2),
                               1.05, 0.90, 0.82, a, seed + 29.3, m_cypress if g_i % 2 == 0 else m_green, col_core)
                # Varied Mediterranean cypress accent every 4th cluster
                if g_i % 4 == 0:
                    c_ang = a + 0.11 + 0.04 * jitter
                    cx_p = (r - 0.12) * math.cos(c_ang)
                    cy_p = (r - 0.12) * math.sin(c_ang)
                    c_h = 0.36 + 0.16 * (0.5 + 0.5 * math.cos(g_i * 1.4 + idx))
                    _cyl(f"{tname}_Cypress_{g_i}", (cx_p, cy_p, z0 + 0.08 + c_h * 0.5),
                         0.068 + 0.016 * (g_i % 2), 0.014, c_h, m_cypress, col_core, segs=8)

        # Core recessed glazed drum + brass conservatory mullions
        core_r = r * (0.72 if idx < 4 else 0.76)
        _cyl(f"{tname}_CoreGlass", (0.0, 0.0, z0 + h * 0.5), core_r, core_r * 0.97, h, m_glass, col_core, segs=36)
        # Fluted cream-marble colonnade
        col_r = r - 0.16
        n_cols = 12 if idx < 2 else 16
        # Horizontal brass mullion rings around glass drum
        if h < 0.8:
            m_fracs = (0.50,)
        elif h < 1.2:
            m_fracs = (0.33, 0.67)
        else:
            m_fracs = (0.25, 0.50, 0.75)
        for m_i, mf in enumerate(m_fracs):
            r_mf = core_r * (1.0 - 0.03 * mf)
            _ring(f"{tname}_GlassMullionH_{m_i}", (0.0, 0.0, z0 + h * mf),
                  r_mf - 0.008, r_mf + 0.018, 0.026, m_brass, col_core, segs=36)
        # Vertical brass mullion ribs centered in bays between colonnade columns
        for m_i in range(n_cols):
            ma = 2.0 * math.pi * (m_i + 0.5) / n_cols
            mr_bot = core_r * 1.005
            mr_top = core_r * 0.975
            _cyl(f"{tname}_GlassMullionV_{m_i}",
                 (0.5 * (mr_bot + mr_top) * math.cos(ma), 0.5 * (mr_bot + mr_top) * math.sin(ma), z0 + h * 0.5),
                 0.018, 0.016, h * 0.98, m_brass, col_core, segs=8)
        for c_i in range(n_cols):
            a = 2.0 * math.pi * c_i / n_cols
            cx, cy = col_r * math.cos(a), col_r * math.sin(a)
            _cyl(f"{tname}_Col_{c_i}", (cx, cy, z0 + h * 0.5), 0.062, 0.054, h, m_marble, col_core, segs=12)
            _cyl(f"{tname}_Cap_{c_i}", (cx, cy, z0 + h - 0.04), 0.058, 0.082, 0.08, m_brass, col_core, segs=12)
        # Cornice ring
        _ring(f"{tname}_Cornice", (0.0, 0.0, z0 + h - 0.03), core_r, r + 0.02, 0.07, m_marble, col_core, segs=48)

        # Curved ribbed Mediterranean awning canopies on T2, T3, T4 (NO stiff sideways flags!)
        if tname in ("T2", "T3", "T4"):
            aw_count = 4
            aw_span = math.radians(38)
            for k in range(aw_count):
                ac = k * (math.pi * 0.5) + math.pi * 0.25
                _curved_awning(f"{tname}_Awning_{k}", z0 + h - 0.12, r - 0.05, r + 0.36,
                               ac, aw_span, 0.20, m_awning, m_brass, col_core)

    # Smooth-shaded Golden-Domed T5 Rotunda (Z=5.36 -> 6.72)
    rot_base_z = 5.36
    _cyl("T5_Drum", (0.0, 0.0, rot_base_z + 0.22), 1.48, 1.42, 0.44, m_marble, col_core, segs=48)
    _ring("T5_Drum_Cornice", (0.0, 0.0, rot_base_z + 0.44), 1.32, 1.54, 0.09, m_brass, col_core, segs=48)
    _dome_solid("T5_Golden_Dome", (0.0, 0.0, rot_base_z + 0.44), 1.42, 1.08, m_gold, col_core, segs=48, rings=18)
    # Meridian brass ribs hugging the dome
    for k in range(12):
        a = 2.0 * math.pi * k / 12
        pts = []
        for s in range(11):
            ph = (s / 10.0) * (math.pi * 0.5)
            rr = 1.435 * math.cos(ph)
            zz = rot_base_z + 0.44 + 1.095 * math.sin(ph)
            pts.append((rr * math.cos(a), rr * math.sin(a), zz))
        _tube_along_points(f"T5_Dome_Rib_{k}", pts, 0.022, m_brass, col_core, segs=8)

    # Anchored Summit Crown centered at (0, 0, 7.76) — SOLID pedestal straight through orb & halo to finial!
    _cyl("Crown_Pedestal_Base", (0.0, 0.0, 6.84), 0.56, 0.34, 0.36, m_marble, col_crown, segs=32)
    _ring("Crown_Pedestal_Collar", (0.0, 0.0, 7.02), 0.20, 0.40, 0.08, m_bronze_dark, col_crown, segs=32)
    # Continuous central spire mast from T5 dome apex (6.72) straight through solar orb (7.76) to finial hub (8.72)
    _cyl("Crown_Central_Mast", (0.0, 0.0, 7.72), 0.085, 0.055, 2.02, m_brass, col_crown, segs=20)
    # Solar orb anchored cleanly on central mast
    _sphere("Crown_Solar_Orb", (0.0, 0.0, CROWN_CENTER_Z), 0.34, m_orb, col_crown, segs=32, rings=20)
    # Armillary rings (+25% minor radius for crisp sky silhouette)
    _torus("Crown_Halo_Horiz", (0.0, 0.0, CROWN_CENTER_Z), 0.78, 0.060, m_brass, col_crown, maj_segs=48, min_segs=14)
    _torus("Crown_Halo_Vert_X", (0.0, 0.0, CROWN_CENTER_Z), 0.78, 0.048, m_gold, col_crown,
           maj_segs=48, min_segs=12, rot=(math.pi * 0.5, 0.0, 0.0))
    _torus("Crown_Halo_Vert_Y", (0.0, 0.0, CROWN_CENTER_Z), 0.78, 0.048, m_gold, col_crown,
           maj_segs=48, min_segs=12, rot=(0.0, math.pi * 0.5, 0.0))
    # 4 Welded darkened bronze collar sockets at exact halo mid-radius 0.78
    for idx, a in enumerate((0.0, math.pi * 0.5, math.pi, math.pi * 1.5)):
        sx, sy = 0.78 * math.cos(a), 0.78 * math.sin(a)
        _sphere(f"Armillary_{idx}_CrownSocket", (sx, sy, CROWN_CENTER_Z), 0.076, m_bronze_dark, col_crown, segs=14, rings=10)
    # Welded top darkened bronze collar hub at top of armillary rings (Z = 7.76 + 0.78 = 8.54)
    _cyl("Crown_Top_Collar_Hub", (0.0, 0.0, CROWN_CENTER_Z + 0.80), 0.145, 0.098, 0.18, m_bronze_dark, col_crown, segs=24)
    _cyl("Crown_Finial_Top", (0.0, 0.0, CROWN_CENTER_Z + 1.12), 0.075, 0.012, 0.56, m_gold, col_crown, segs=16)

    # 4 TRUE Lower Observatory Towers at (±2.54, ±2.54), Z = 5.45 (NO corner-to-crown cage wires!)
    corners = [(-CORNER_XY, -CORNER_XY), (CORNER_XY, -CORNER_XY), (CORNER_XY, CORNER_XY), (-CORNER_XY, CORNER_XY)]
    for i, (cx, cy) in enumerate(corners):
        t = f"Obs_Tower_{i}"
        # Sea base (procedural shore foam is in Mat_Water_A)
        _cyl(f"{t}_BasePlinth", (cx, cy, SEA_Z + 0.16), 0.48, 0.42, 0.32, m_limestone, col_obs, segs=24)
        # Fluted cream-marble lighthouse shaft
        shaft_bot = SEA_Z + 0.32
        shaft_top = 4.35
        _cyl(f"{t}_Shaft", (cx, cy, (shaft_bot + shaft_top) * 0.5), 0.38, 0.31, shaft_top - shaft_bot, m_marble, col_obs, segs=24)
        for z_band in (0.95, 1.85, 2.75, 3.65):
            _ring(f"{t}_Band_{z_band:.2f}", (cx, cy, z_band), 0.31, 0.41, 0.08, m_brass, col_obs, segs=24)
        # Fluted pilasters
        for k in range(8):
            a = 2 * math.pi * k / 8
            _cyl(f"{t}_Flute_{k}", (cx + 0.33 * math.cos(a), cy + 0.33 * math.sin(a), (shaft_bot + shaft_top) * 0.5),
                 0.036, 0.030, shaft_top - shaft_bot, m_marble, col_obs, segs=8)
        # Circular viewing balcony & balustrade
        _cyl(f"{t}_Balcony", (cx, cy, 4.42), 0.34, 0.48, 0.14, m_marble, col_obs, segs=28)
        _ring(f"{t}_BalconyRail", (cx, cy, 4.56), 0.43, 0.48, 0.14, m_brass, col_obs, segs=28)
        # Observatory drum
        _cyl(f"{t}_Drum", (cx, cy, 4.68), 0.37, 0.37, 0.30, m_marble, col_obs, segs=28)
        # Slotted white-and-brass Observatory Dome (reaching ~5.28, finial hits 5.45!)
        _dome_solid(f"{t}_Dome", (cx, cy, 4.82), 0.38, 0.44, m_marble, col_obs, segs=28, rings=12)
        # Recessed telescope slit framed by a widened curved brass refractor housing ring
        out_ang = math.atan2(cy, cx)
        sx, sy = cx + 0.22 * math.cos(out_ang), cy + 0.22 * math.sin(out_ang)
        _box(f"{t}_TelescopeSlit", (sx, sy, 5.05), (0.24, 0.095, 0.28), m_slit, col_obs, rot_z=out_ang)
        hx, hy = cx + 0.28 * math.cos(out_ang), cy + 0.28 * math.sin(out_ang)
        _torus(f"{t}_SlitHousingRing", (hx, hy, 5.05), 0.135, 0.028, m_brass, col_obs,
               maj_segs=20, min_segs=10, rot=(0.0, math.radians(66), out_ang))
        # Brass refractor telescope barrel emerging cleanly from housing ring
        bx, by = cx + 0.36 * math.cos(out_ang), cy + 0.36 * math.sin(out_ang)
        _cyl(f"{t}_TelescopeBarrel", (bx, by, 5.09), 0.042, 0.030, 0.30, m_brass, col_obs, segs=12,
             rot=(0.0, math.radians(52), out_ang))
        # Brass dome collar + finial cap reaching Z=5.45
        _ring(f"{t}_DomeCollar", (cx, cy, 4.84), 0.35, 0.41, 0.06, m_brass, col_obs, segs=28)
        _cyl(f"{t}_Finial", (cx, cy, 5.34), 0.034, 0.008, 0.22, m_brass, col_obs, segs=12)

        # Sweeping Roman arched viaduct connecting observatory to Harbor Ring
        to_h = Vector((cx, cy, 0.0)).normalized() * (HARBOR_R + HARBOR_W * 0.4)
        _arched_viaduct(f"Viaduct_{i}", (cx, cy), (to_h.x, to_h.y), HARBOR_Z, 0.26, m_marble, m_brass, col_obs, arches=2)

    # Subtle T1-to-Harbor radial walkways (E, N, S — W has causeway)
    for idx, a in enumerate((0.0, math.pi * 0.5, math.pi * 1.5)):
        p0 = (1.42 * math.cos(a), 1.42 * math.sin(a))
        p1 = ((HARBOR_R - HARBOR_W * 0.4) * math.cos(a), (HARBOR_R - HARBOR_W * 0.4) * math.sin(a))
        _arched_viaduct(f"Inner_Bridge_{idx}", p0, p1, HARBOR_Z, 0.28, m_marble, m_brass, col_harbor, arches=2)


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
    scene.view_settings.exposure = -0.15


def render_views(out_dir, samples=96):
    os.makedirs(out_dir, exist_ok=True)
    _configure_cycles(samples=samples)
    views = {
        "option_a_hero.png": ((-17.4, -8.4, 6.0), (0.0, 0.0, 3.85), 32.0),
        "option_a_player_eye.png": ((-11.4, -4.4, 1.05), (0.0, 0.0, 3.95), 24.0),
        "option_a_overview.png": ((9.4, 8.6, 16.5), (0.0, 0.0, 3.10), 30.0),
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
