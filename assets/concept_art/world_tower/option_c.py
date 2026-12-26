#!/usr/bin/env python3
"""Apex Clone Tycoon — Option C: Sunset Terracotta & Imperial Jade Sky-Pagoda (Round 7 Polish).

Blender 3.4.1+ / 5.x compatible.
Features:
- Gracefully tapering octagonal temple cluster (T1-T5) with 100% manifold closed jade-green eaves (0 boundary edges)
- 4 TRUE lower Watch-Observatory Pagodas at (±2.54, ±2.54), Z=5.30 with ONLY 3 clean bold upturned jade eaves
  (NO 6 noisy kebab collars!), moon-gate bridges to Harbor Ring, open brass lantern galleries + slotted bronze domes
- T4 Landmark (BOLD & UNMISTAKABLE): twin chunky cantilevered timber-and-copper airship docking piers extending
  East/West from T4, each mooring a handcrafted stylized airship (blimp + trim bands + diagonal rigging + gondola + fins)
- Warm amber-gold lanterns (smaller, softer) on thick visible dark-iron cords (r=0.022) + eave collar caps (100% matched)
- Anchored copper lotus-petal Summit Crown (Z=7.76) framing golden solar orb atop red-lacquer spire
- Seamless circular ocean disk (r=400, 64 segs) in deep twilight blue-violet with warm coral-gold glints
- True warm coral-apricot & golden-amber sunset sky melting smoothly to dusky rose-violet zenith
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
CORNER_TOP_Z = 5.30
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


def _make_water_mat(name, deep_color=(0.04, 0.10, 0.16), shallow_color=(0.10, 0.17, 0.24),
                    horizon_color=(0.48, 0.32, 0.32)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_input(bsdf, ["Roughness"], 0.34)
    _set_input(bsdf, ["Specular IOR Level", "Specular"], 0.34)
    _set_input(bsdf, ["Metallic"], 0.05)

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
    f_froth_mr.inputs["To Max"].default_value = 0.30
    f_froth_mr.clamp = True
    nt.links.new(f_froth.outputs["Fac"], f_froth_mr.inputs["Value"])

    f_fac = nt.nodes.new("ShaderNodeMath")
    f_fac.operation = "MULTIPLY"
    nt.links.new(f_band.outputs["Value"], f_fac.inputs[0])
    nt.links.new(f_froth_mr.outputs["Result"], f_fac.inputs[1])

    f_mix = nt.nodes.new("ShaderNodeMixRGB")
    f_mix.inputs["Color2"].default_value = (0.72, 0.62, 0.58, 1.0)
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


def _cyl(name, center, r_bot, r_top, height, mat, col, segs=16, rot=(0, 0, 0), smooth=True):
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


def _ring(name, center, r_in, r_out, height, mat, col, segs=32, rot_z=0.0, smooth=True):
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


def _sphere(name, center, radius, mat, col, segs=20, rings=14):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    bmesh.ops.translate(bm, vec=center, verts=bm.verts)
    return _mesh_obj(name, bm, mat, col, smooth=True)


def _dome_solid(name, center, radius, height, mat, col, segs=20, rings=10):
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


def _tube_between(name, p0, p1, radius, mat, col, segs=8):
    v0, v1 = Vector(p0), Vector(p1)
    diff = v1 - v0
    length = diff.length
    if length < 1e-5:
        return None
    mid = (v0 + v1) * 0.5
    q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=length)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ q.to_matrix().to_4x4(), verts=bm.verts)
    return _mesh_obj(name, bm, mat, col, smooth=True)


def _closed_pagoda_eave(name, cx, cy, z_base, r_in, r_out, height, upturn, mat, col, sides=8, mat_rib=None):
    """100% manifold, closed solid octagonal concave pagoda eave (0 boundary edges!) + optional hip ridge ribs."""
    bm = bmesh.new()
    thick = 0.062
    # 4 radial profile rings: inner, 2 intermediate concave curve rings, outer flaring tip
    fracs = [0.0, 0.36, 0.72, 1.0]
    top_rings = []
    bot_rings = []
    for fr in fracs:
        rr = r_in + (r_out - r_in) * fr
        # Smooth subtle concave sweep dropping from height to upturn with soft tip flare
        z_curve = height * ((1.0 - fr) ** 1.75) + upturn * (fr ** 2.4)
        th = thick * (1.0 - 0.35 * fr)
        t_ring, b_ring = [], []
        for i in range(sides):
            a = 2.0 * math.pi * i / sides + math.pi / sides
            ca, sa = math.cos(a), math.sin(a)
            t_ring.append(bm.verts.new((rr * ca, rr * sa, z_curve)))
            b_ring.append(bm.verts.new((rr * ca, rr * sa, z_curve - th)))
        top_rings.append(t_ring)
        bot_rings.append(b_ring)

    n_r = len(fracs)
    for k in range(n_r - 1):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((top_rings[k][i], top_rings[k + 1][i], top_rings[k + 1][j], top_rings[k][j]))
            bm.faces.new((bot_rings[k + 1][i], bot_rings[k][i], bot_rings[k][j], bot_rings[k + 1][j]))
    # Close inner and outer vertical rim caps so mesh is 100% manifold (0 boundary edges)
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((bot_rings[0][i], top_rings[0][i], top_rings[0][j], bot_rings[0][j]))
        bm.faces.new((top_rings[-1][i], bot_rings[-1][i], bot_rings[-1][j], top_rings[-1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.translate(bm, vec=(cx, cy, z_base), verts=bm.verts)
    obj = _mesh_obj(name, bm, mat, col, smooth=False)

    # 8 dark-bronze corner hip ridge ribs flaring softly at the tips
    if mat_rib is not None:
        rbm = bmesh.new()
        for i in range(sides):
            a = 2.0 * math.pi * i / sides + math.pi / sides
            ca, sa = math.cos(a), math.sin(a)
            pts = []
            for fr in (0.0, 0.36, 0.72, 1.0):
                rr = r_in + (r_out + 0.025 - r_in) * fr
                zc = height * ((1.0 - fr) ** 1.75) + (upturn + 0.032) * (fr ** 2.4) + 0.018
                pts.append(Vector((cx + rr * ca, cy + rr * sa, z_base + zc)))
            for s in range(len(pts) - 1):
                p0, p1 = pts[s], pts[s + 1]
                diff = p1 - p0
                mid = (p0 + p1) * 0.5
                q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
                tmp = bmesh.new()
                bmesh.ops.create_cube(tmp, size=1.0)
                bmesh.ops.scale(tmp, vec=(0.030, 0.030, diff.length + 0.02), verts=tmp.verts)
                bmesh.ops.transform(tmp, matrix=Matrix.Translation(mid) @ q.to_matrix().to_4x4(), verts=tmp.verts)
                vmap = {v: rbm.verts.new(v.co) for v in tmp.verts}
                for f in tmp.faces:
                    rbm.faces.new([vmap[v] for v in f.verts])
                tmp.free()
        bmesh.ops.recalc_face_normals(rbm, faces=rbm.faces)
        _mesh_obj(f"{name}_HipRibs", rbm, mat_rib, col, smooth=False)
    return obj


def _hanging_lantern(tag, x, y, z_eave, mat_iron, mat_glow, col):
    """Physically attached warm orange-amber barrel paper lantern with eave collar, iron cord (r=0.022), and top/bottom caps."""
    cord_len = 0.16
    r_lan = 0.052
    z_scale = 1.35
    half_h = r_lan * z_scale
    z_body = z_eave - 0.015 - cord_len - half_h
    _cyl(f"Lantern_Collar_{tag}", (x, y, z_eave - 0.015), 0.042, 0.038, 0.030, mat_iron, col, segs=10)
    _cyl(f"Lantern_Cord_{tag}", (x, y, z_eave - 0.015 - cord_len * 0.5), 0.022, 0.022, cord_len, mat_iron, col, segs=8)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=r_lan)
    bmesh.ops.scale(bm, vec=(1.0, 1.0, z_scale), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(x, y, z_body), verts=bm.verts)
    _mesh_obj(f"Lantern_Body_{tag}", bm, mat_glow, col, smooth=True)
    _cyl(f"Lantern_CapTop_{tag}", (x, y, z_body + half_h - 0.004), 0.042, 0.030, 0.022, mat_iron, col, segs=10)
    _cyl(f"Lantern_CapBot_{tag}", (x, y, z_body - half_h + 0.004), 0.028, 0.040, 0.022, mat_iron, col, segs=10)
