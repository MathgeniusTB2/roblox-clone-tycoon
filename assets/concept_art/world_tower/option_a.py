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
