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


def _build_airship(tag, cx, cy, cz, yaw, mat_hull, mat_stripe, mat_wood, mat_copper, col):
    """Clean, smooth, unmistakable stylized airship hull (blimp + stripe + gondola + tail fins). Returns nose world pos."""
    bm = bmesh.new()
    segs_u, segs_v = 28, 18
    rx, ry, rz = 0.34, 0.90, 0.30
    bmesh.ops.create_uvsphere(bm, u_segments=segs_u, v_segments=segs_v, radius=1.0)
    for v in bm.verts:
        taper = 1.0 - 0.16 * max(0.0, -v.co.y)
        v.co.x *= rx * taper
        v.co.y *= ry
        v.co.z *= rz * taper
    m = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(yaw, 4, "Z")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    _mesh_obj(f"Airship_Hull_{tag}", bm, mat_hull, col, smooth=True)

    # Decorative jade/crimson mid-stripe band + forward nose & aft trim bands
    _torus(f"Airship_Stripe_{tag}", (cx, cy, cz), 0.335, 0.028, mat_stripe, col,
           maj_segs=28, min_segs=8, rot=(math.pi * 0.5, 0.0, yaw))
    nose_dir = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
    rear_dir = -nose_dir
    side_dir = Vector((math.cos(yaw), math.sin(yaw), 0.0))
    nb_pos = Vector((cx, cy, cz)) + nose_dir * 0.48
    ab_pos = Vector((cx, cy, cz)) + rear_dir * 0.48
    _torus(f"Airship_NoseBand_{tag}", nb_pos, 0.282, 0.022, mat_stripe, col,
           maj_segs=24, min_segs=8, rot=(math.pi * 0.5, 0.0, yaw))
    _torus(f"Airship_AftBand_{tag}", ab_pos, 0.242, 0.020, mat_copper, col,
           maj_segs=24, min_segs=8, rot=(math.pi * 0.5, 0.0, yaw))
    # Tail fins (horizontal + vertical)
    fin_pos = Vector((cx, cy, cz)) + rear_dir * 0.66
    _box(f"Airship_FinH_{tag}", fin_pos, (0.56, 0.28, 0.032), mat_stripe, col, rot_z=yaw)
    _box(f"Airship_FinV_{tag}", fin_pos, (0.032, 0.28, 0.50), mat_stripe, col, rot_z=yaw)
    # Underslung wooden gondola + 2 solid hanger struts + 4 thin diagonal rigging lines
    g_pos = Vector((cx, cy, cz - 0.40))
    _box(f"Airship_Gondola_{tag}", g_pos, (0.20, 0.44, 0.14), mat_wood, col, rot_z=yaw, bevel=0.025)
    for sy in (-0.14, 0.14):
        sx = -sy * math.sin(yaw)
        sy_w = sy * math.cos(yaw)
        _cyl(f"Airship_Strut_{tag}_{sy:.2f}", (cx + sx, cy + sy_w, cz - 0.29), 0.018, 0.018, 0.22, mat_copper, col, segs=8)
    for s_side in (-1, 1):
        for s_end in (-1, 1):
            p_gond = g_pos + side_dir * (s_side * 0.09) + nose_dir * (s_end * 0.19) + Vector((0, 0, 0.06))
            p_hull = Vector((cx, cy, cz - 0.08)) + side_dir * (s_side * 0.26) + nose_dir * (s_end * 0.42)
            _tube_between(f"Airship_Rig_{tag}_{s_side}_{s_end}", p_gond, p_hull, 0.008, mat_copper, col, segs=6)
    # Nose mooring cone
    n_pos = Vector((cx, cy, cz)) + nose_dir * 0.92
    _sphere(f"Airship_Nose_{tag}", n_pos, 0.072, mat_copper, col, segs=12, rings=8)
    return n_pos


def _setup_world_and_lights():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Pagoda_Sunset_Sky")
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
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.02
    mr.inputs["From Max"].default_value = 0.88
    mr.clamp = True
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.interpolation = "B_SPLINE"
    elems = cr.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = (1.0, 0.62, 0.34, 1.0)   # Rich warm coral-apricot golden sunset horizon
    elems[1].position = 1.0
    elems[1].color = (0.28, 0.16, 0.34, 1.0)  # Dusky rose-violet zenith
    e1 = cr.color_ramp.elements.new(0.24)
    e1.color = (0.96, 0.48, 0.36, 1.0)        # Coral-peach mid-low sky
    e2 = cr.color_ramp.elements.new(0.58)
    e2.color = (0.58, 0.28, 0.40, 1.0)        # Warm dusky rose transition
    nt.links.new(mr.outputs["Result"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Golden-amber sunset key sun (softened angle to reduce ocean glare hotspot)
    sun_d = bpy.data.lights.new("Sunset_Sun", type="SUN")
    sun_d.energy = 3.5
    sun_d.color = (1.0, 0.74, 0.48)
    sun_d.angle = math.radians(5.0)
    sun = bpy.data.objects.new("Sunset_Sun", sun_d)
    sun.rotation_euler = (math.radians(64), math.radians(8), math.radians(-38))
    bpy.context.scene.collection.objects.link(sun)

    # Soft rose-lavender sky fill
    fill_d = bpy.data.lights.new("Sunset_Fill", type="SUN")
    fill_d.energy = 1.05
    fill_d.color = (0.86, 0.66, 0.78)
    fill_d.angle = math.radians(14.0)
    fill = bpy.data.objects.new("Sunset_Fill", fill_d)
    fill.rotation_euler = (math.radians(58), math.radians(0), math.radians(142))
    bpy.context.scene.collection.objects.link(fill)


def _build_skiff(cx, cy, yaw, mat_wood, mat_red, mat_gold, col):
    _box("Harbor_Skiff_Hull", (cx, cy, 0.068), (0.20, 0.58, 0.088), mat_wood, col, rot_z=yaw, bevel=0.025)
    _box("Harbor_Skiff_Canopy", (cx, cy, 0.16), (0.18, 0.30, 0.08), mat_red, col, rot_z=yaw, bevel=0.02)
    _sphere("Harbor_Skiff_Lantern", (cx, cy + 0.22, 0.15), 0.026, mat_gold, col, segs=10, rings=8)


def _build_scale_figure(name, cx, cy, base_z, mat_fig, col):
    _cyl(f"{name}_Body", (cx, cy, base_z + 0.032), 0.016, 0.012, 0.055, mat_fig, col, segs=8)
    _sphere(f"{name}_Head", (cx, cy, base_z + 0.072), 0.013, mat_fig, col, segs=10, rings=8)


def _sculpted_lotus_petal(name, base_pos, yaw, pitch, mat, col):
    """Tapered curved lotus petal: narrow base, wider curved belly, pointed tip."""
    bm = bmesh.new()
    # (u along length, half_width, thickness, outward curve)
    profile = [
        (0.00, 0.045, 0.018, 0.00),
        (0.14, 0.105, 0.026, 0.04),
        (0.28, 0.115, 0.024, 0.07),
        (0.42, 0.068, 0.016, 0.04),
        (0.54, 0.008, 0.006, -0.02),
    ]
    rings = []
    for u, hw, th, curve in profile:
        v0 = bm.verts.new((curve - th * 0.5, -hw, u))
        v1 = bm.verts.new((curve + th * 0.5, -hw * 0.55, u))
        v2 = bm.verts.new((curve + th * 0.5, hw * 0.55, u))
        v3 = bm.verts.new((curve - th * 0.5, hw, u))
        rings.append((v0, v1, v2, v3))
    for i in range(len(rings) - 1):
        for s in range(4):
            ns = (s + 1) % 4
            bm.faces.new((rings[i][s], rings[i][ns], rings[i + 1][ns], rings[i + 1][s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = Matrix.Translation(base_pos) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(pitch, 4, "Y")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return _mesh_obj(name, bm, mat, col, smooth=True)


def build_scene():
    _clear_scene()
    _setup_world_and_lights()

    col_env = _get_col("Environment")
    col_harbor = _get_col("Harbor_Ring")
    col_core = _get_col("Central_Tower")
    col_obs = _get_col("Corner_Observatories")
    col_crown = _get_col("Summit_Crown")
    col_air = _get_col("Airships")

    m_water = _make_water_mat("Mat_Water_C")
    m_lacquer = _make_mat("Mat_Lacquer_C", (0.64, 0.16, 0.13), roughness=0.32, specular=0.55)
    m_lacquer_dark = _make_mat("Mat_LacquerDark_C", (0.36, 0.08, 0.06), roughness=0.36, specular=0.46)
    m_plaster = _make_mat("Mat_Plaster_C", (0.86, 0.74, 0.58), roughness=0.55, specular=0.30, bump_scale=24.0, bump_strength=0.025)
    m_jade = _make_mat("Mat_Jade_C", (0.11, 0.44, 0.34), roughness=0.26, specular=0.62)
    m_copper = _make_mat("Mat_Copper_C", (0.78, 0.48, 0.24), roughness=0.26, metallic=0.86, specular=0.65)
    m_wood = _make_mat("Mat_Wood_C", (0.34, 0.20, 0.12), roughness=0.62, specular=0.25)
    m_basalt = _make_mat("Mat_Basalt_C", (0.16, 0.16, 0.19), roughness=0.52, specular=0.32)
    m_iron = _make_mat("Mat_Iron_C", (0.10, 0.10, 0.12), roughness=0.45, metallic=0.82)
    m_airhull = _make_mat("Mat_AirshipHull_C", (0.92, 0.84, 0.70), roughness=0.42, specular=0.35)
    m_lantern = _make_mat("Mat_Lantern_C", (0.95, 0.32, 0.06), roughness=0.28, emission=(0.95, 0.32, 0.06), emission_strength=1.25)
    m_orb = _make_mat("Mat_SolarOrb_C", (1.0, 0.78, 0.32), roughness=0.15, emission=(1.0, 0.74, 0.26), emission_strength=3.8)
    m_fig = _make_mat("Mat_Figure_C", (0.16, 0.14, 0.18), roughness=0.55)

    # Massive circular ocean disk (r=400, 64 segs) at Z=SEA_Z
    bm_sea = bmesh.new()
    bmesh.ops.create_circle(bm_sea, cap_ends=True, cap_tris=False, segments=64, radius=400.0)
    bmesh.ops.translate(bm_sea, vec=(0.0, 0.0, SEA_Z), verts=bm_sea.verts)
    _mesh_obj("Ocean_Plane", bm_sea, m_water, col_env, smooth=True)

    # Harbor Ring (R=2.38, Z=0.24, W=0.22)
    _ring("Harbor_Promenade", (0.0, 0.0, HARBOR_Z - 0.05), HARBOR_R - HARBOR_W * 0.5,
          HARBOR_R + HARBOR_W * 0.5, 0.10, m_plaster, col_harbor, segs=32, smooth=True)
    _ring("Harbor_Rail_Outer", (0.0, 0.0, HARBOR_Z + 0.03), HARBOR_R + HARBOR_W * 0.42,
          HARBOR_R + HARBOR_W * 0.50, 0.06, m_lacquer, col_harbor, segs=32, smooth=True)

    for i in range(8):
        a = i * math.pi / 4.0
        px, py = HARBOR_R * math.cos(a), HARBOR_R * math.sin(a)
        _cyl(f"Harbor_Pier_{i}", (px, py, (SEA_Z + HARBOR_Z - 0.04) * 0.5),
             0.17, 0.14, HARBOR_Z - 0.04 - SEA_Z, m_wood, col_harbor, segs=12)
        _cyl(f"Harbor_Post_{i}", (px, py, HARBOR_Z + 0.12), 0.036, 0.030, 0.24, m_lacquer, col_harbor, segs=8)
        _sphere(f"Harbor_Lamp_{i}", (px, py, HARBOR_Z + 0.26), 0.032, m_lantern, col_harbor, segs=10, rings=8)

    # Central stone plinth (procedural shore foam is in Mat_Water_C)
    _cyl("Central_Sea_Plinth", (0.0, 0.0, SEA_Z + 0.11), 1.56, 1.48, 0.22, m_wood, col_core, segs=8, rot=(0, 0, math.pi / 8.0))

    # West Causeway + Upgraded Torii Gate (stepped basalt plinths, splayed pillars, curved upturned kasagi)
    _box("West_Causeway_Deck", (-3.32, 0.0, HARBOR_Z - 0.04), (1.72, 0.58, 0.08), m_wood, col_harbor)
    for sy in (-0.26, 0.26):
        _box(f"West_Causeway_Rail_{'L' if sy < 0 else 'R'}", (-3.32, sy, HARBOR_Z + 0.05), (1.72, 0.045, 0.10), m_lacquer, col_harbor)
    for sy in (-0.32, 0.32):
        side_lbl = 'L' if sy < 0 else 'R'
        splay = math.radians(6.0 if sy < 0 else -6.0)
        _box(f"Torii_Plinth1_{side_lbl}", (-4.02, sy, HARBOR_Z + 0.04), (0.22, 0.22, 0.08), m_basalt, col_harbor, bevel=0.01)
        _box(f"Torii_Plinth2_{side_lbl}", (-4.02, sy, HARBOR_Z + 0.11), (0.16, 0.16, 0.07), m_basalt, col_harbor, bevel=0.008)
        _cyl(f"Torii_Col_{side_lbl}", (-4.02, sy * 0.94, HARBOR_Z + 0.52), 0.064, 0.052, 0.84, m_lacquer, col_harbor,
             segs=12, rot=(splay, 0.0, 0.0))
    _box("Torii_TieBeam", (-4.02, 0.0, HARBOR_Z + 0.72), (0.085, 0.86, 0.060), m_lacquer, col_harbor)
    # Curved upturned kasagi top beam built from 10 smooth segments (11 stations)
    kbm = bmesh.new()
    ys = [-0.58 + 1.16 * i / 10.0 for i in range(11)]
    rings = []
    for yv in ys:
        lift = 0.095 * ((abs(yv) / 0.58) ** 2.2)
        zc = HARBOR_Z + 0.91 + lift
        hw, hh = 0.078, 0.042
        rings.append([
            kbm.verts.new((-4.02 - hw, yv, zc - hh)),
            kbm.verts.new((-4.02 + hw, yv, zc - hh)),
            kbm.verts.new((-4.02 + hw, yv, zc + hh)),
            kbm.verts.new((-4.02 - hw, yv, zc + hh)),
        ])
    for i in range(len(rings) - 1):
        for s in range(4):
            ns = (s + 1) % 4
            kbm.faces.new((rings[i][s], rings[i][ns], rings[i + 1][ns], rings[i + 1][s]))
    kbm.faces.new(list(reversed(rings[0])))
    kbm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(kbm, faces=kbm.faces)
    _mesh_obj("Torii_Kasagi", kbm, m_jade, col_harbor, smooth=False)
    _build_skiff(-4.36, -0.78, math.radians(26), m_wood, m_lacquer, m_lantern, col_harbor)
    _build_scale_figure("Figure_1", -3.72, -0.05, HARBOR_Z, m_fig, col_harbor)
    _build_scale_figure("Figure_2", -3.50, 0.08, HARBOR_Z, m_fig, col_harbor)

    # Central 5-Tier Tapering Octagonal Temple Cluster (0 boundary edges on ALL eaves!)
    core_radii = [1.28, 1.24, 1.22, 1.18, 1.06]
    eave_out_radii = [1.66, 1.88, 2.10, 2.24, 1.88]
    for idx, (tname, z0, r, h) in enumerate(TIER_DEFS):
        _cyl(f"{tname}_Deck", (0.0, 0.0, z0 - 0.06), r + 0.02, r - 0.02, 0.12, m_wood, col_core, segs=8, rot=(0, 0, math.pi / 8.0))
        _ring(f"{tname}_Rail", (0.0, 0.0, z0 + 0.05), r - 0.10, r - 0.02, 0.10, m_lacquer, col_core, segs=8, rot_z=math.pi / 8.0)
        cr = core_radii[idx]
        _cyl(f"{tname}_Wall", (0.0, 0.0, z0 + h * 0.5), cr, cr * 0.96, h, m_plaster, col_core, segs=8, rot=(0, 0, math.pi / 8.0))
        # Red-lacquer corner columns
        for k in range(8):
            a = k * (math.pi / 4.0) + math.pi / 8.0
            cx, cy = (cr * 0.98) * math.cos(a), (cr * 0.98) * math.sin(a)
            _cyl(f"{tname}_Col_{k}", (cx, cy, z0 + h * 0.5), 0.068, 0.060, h, m_lacquer, col_core, segs=10)
        # Closed manifold concave jade eave roof + dark-bronze corner hip ridge ribs
        er = eave_out_radii[idx]
        ez = z0 + h - 0.18
        _closed_pagoda_eave(f"{tname}_JadeEave", 0.0, 0.0, ez, cr * 0.85, er, 0.30, 0.09, m_jade, col_core, sides=8, mat_rib=m_iron)
        # Hanging warm amber paper lanterns with thick iron cords & collar caps (100% matched)
        for k in range(8):
            a = k * (math.pi / 4.0) + math.pi / 8.0
            lx, ly = (er - 0.10) * math.cos(a), (er - 0.10) * math.sin(a)
            _hanging_lantern(f"{tname}_{k}", lx, ly, ez + 0.04, m_iron, m_lantern, col_core)

    # Upper T5 Sanctum Pavilion leading directly into anchored Lotus Crown
    _cyl("T5_Sanctum_Wall", (0.0, 0.0, 5.76), 0.86, 0.80, 0.78, m_lacquer, col_core, segs=8, rot=(0, 0, math.pi / 8.0))
    _closed_pagoda_eave("T5_Upper_JadeEave", 0.0, 0.0, 6.08, 0.55, 1.38, 0.34, 0.11, m_jade, col_core, sides=8, mat_rib=m_iron)
    _cyl("T5_Spire_Base", (0.0, 0.0, 6.80), 0.42, 0.24, 1.12, m_lacquer, col_core, segs=16)

    # Anchored Sculpted Copper Lotus-Petal Summit Crown (Z=7.76)
    _cyl("Crown_Pedestal", (0.0, 0.0, 7.36), 0.32, 0.22, 0.32, m_copper, col_crown, segs=20)
    _cyl("Crown_Central_Spire", (0.0, 0.0, 7.92), 0.09, 0.02, 1.18, m_copper, col_crown, segs=16)
    _sphere("Crown_Solar_Orb", (0.0, 0.0, CROWN_CENTER_Z), 0.32, m_orb, col_crown, segs=24, rings=16)
    _torus("Crown_Halo", (0.0, 0.0, CROWN_CENTER_Z), 0.69, 0.045, m_copper, col_crown, maj_segs=36, min_segs=10)
    # 8 Sculpted curved copper lotus petals cradling the solar orb
    for k in range(8):
        a = k * (math.pi / 4.0)
        bx, by = 0.28 * math.cos(a), 0.28 * math.sin(a)
        _sculpted_lotus_petal(f"Crown_LotusPetal_{k}", (bx, by, CROWN_CENTER_Z - 0.36), a, math.radians(40), m_copper, col_crown)
    # 4 Welded sockets at exact expected halo mid-radius 0.69
    for idx, a in enumerate((0.0, math.pi * 0.5, math.pi, math.pi * 1.5)):
        sx, sy = 0.69 * math.cos(a), 0.69 * math.sin(a)
        _sphere(f"Lotus_{idx}_CrownSocket", (sx, sy, CROWN_CENTER_Z), 0.068, m_copper, col_crown, segs=12, rings=8)

    # T4 BOLD LANDMARK: Twin Cantilevered Airship Docking Piers + Tethered Stylized Airships (East & West)
    for side_label, sx in (("West", -1), ("East", 1)):
        pier_x = sx * 2.55
        _box(f"T4_Airship_Pier_{side_label}", (pier_x, 0.0, 3.06), (1.90, 0.46, 0.14), m_wood, col_air, bevel=0.02)
        _box(f"T4_Airship_PierTrim_{side_label}", (pier_x, 0.0, 3.16), (1.90, 0.50, 0.05), m_copper, col_air)
        # Timber/copper side railings along both edges of each pier
        for sy in (-0.21, 0.21):
            r_side = "S" if sy < 0 else "N"
            _box(f"T4_Pier_RailTop_{side_label}_{r_side}", (pier_x, sy, 3.36), (1.84, 0.036, 0.036), m_copper, col_air)
            for p_i, px_off in enumerate((-0.78, -0.32, 0.16, 0.64)):
                _cyl(f"T4_Pier_Post_{side_label}_{r_side}_{p_i}", (pier_x + px_off, sy, 3.26), 0.024, 0.020, 0.20, m_wood, col_air, segs=8)
        # Pair of copper-capped mooring bollards near outer end of pier
        for sy in (-0.15, 0.15):
            b_side = "S" if sy < 0 else "N"
            _cyl(f"T4_Pier_Bollard_{side_label}_{b_side}", (sx * 3.16, sy, 3.26), 0.038, 0.032, 0.18, m_iron, col_air, segs=10)
            _cyl(f"T4_Pier_BollardCap_{side_label}_{b_side}", (sx * 3.16, sy, 3.355), 0.048, 0.042, 0.026, m_copper, col_air, segs=10)
        # Diagonal timber support struts down to T4 wall
        for sy in (-0.18, 0.18):
            _beam_x = sx * 1.85
            _box(f"T4_Airship_Strut_{side_label}_{sy:.2f}", (_beam_x, sy, 2.74), (1.15, 0.09, 0.09), m_wood, col_air,
                 rot_y=sx * math.radians(-30))
        # Mooring nose pylon raised slightly so nose tethers sit nearly horizontal (tip at Z = 3.64 + 0.50 = 4.14)
        tip_x = sx * 3.44
        mast_tip = Vector((tip_x, 0.0, 4.14))
        _cyl(f"T4_Mooring_Mast_{side_label}", (tip_x, 0.0, 3.64), 0.075, 0.055, 1.00, m_copper, col_air, segs=12)
        _sphere(f"T4_Mooring_Knob_{side_label}", mast_tip, 0.068, m_iron, col_air, segs=12, rings=8)
        # East airship nudged outward slightly so BOTH airships read clearly in option_c_hero.jpg
        yaw = -math.pi * 0.5 if sx < 0 else math.pi * 0.5
        ship_x = sx * (4.82 if sx < 0 else 5.14)
        ship_z = 4.16 if sx < 0 else 4.20
        nose_pos = _build_airship(side_label, ship_x, 0.0, ship_z, yaw,
                                  m_airhull, m_jade if sx < 0 else m_lacquer, m_wood, m_copper, col_air)
        # Short level boarding gangway extending from pier edge to bow ladder line (zero steep upward piercing)
        gp_start_x = sx * 3.34
        gp_end_x = sx * 3.88
        gp_mid_x = 0.5 * (gp_start_x + gp_end_x)
        gp_len = abs(gp_end_x - gp_start_x)
        _box(f"T4_Gangplank_Deck_{side_label}", (gp_mid_x, 0.0, 3.16), (gp_len, 0.28, 0.055), m_wood, col_air)
        for sy in (-0.125, 0.125):
            r_side = "S" if sy < 0 else "N"
            _box(f"T4_Gangplank_Rail_{side_label}_{r_side}", (gp_mid_x, sy, 3.285),
                 (gp_len, 0.026, 0.026), m_copper, col_air)
            _cyl(f"T4_Gangplank_Post_{side_label}_{r_side}", (gp_end_x, sy, 3.225),
                 0.018, 0.016, 0.13, m_wood, col_air, segs=8)
        _box(f"T4_Gangplank_Brace_{side_label}", (sx * 3.56, 0.0, 3.04), (0.52, 0.06, 0.06), m_wood, col_air,
             rot_y=sx * math.radians(26))
        # Physical dark-iron tether cable connecting mast tip directly to airship nose mooring ring
        _tube_between(f"Airship_Tether_{side_label}", mast_tip, nose_pos, 0.022, m_iron, col_air, segs=8)

    # 4 TRUE Lower Watch-Observatory Pagodas at (±2.54, ±2.54), Z = 5.30 — ONLY 3 clean bold concave jade eaves!
    corners = [(-CORNER_XY, -CORNER_XY), (CORNER_XY, -CORNER_XY), (CORNER_XY, CORNER_XY), (-CORNER_XY, CORNER_XY)]
    for i, (cx, cy) in enumerate(corners):
        t = f"Obs_Tower_{i}"
        _cyl(f"{t}_Base", (cx, cy, SEA_Z + 0.18), 0.48, 0.44, 0.36, m_wood, col_obs, segs=8, rot=(0, 0, math.pi / 8.0))
        _cyl(f"{t}_Shaft", (cx, cy, 2.38), 0.38, 0.32, 4.04, m_lacquer, col_obs, segs=8, rot=(0, 0, math.pi / 8.0))
        # 8 thin dark-red corner columns matching the central pagoda's rhythm
        for k in range(8):
            a = k * (math.pi / 4.0) + math.pi / 8.0
            _cyl(f"{t}_ShaftCol_{k}", (cx + 0.35 * math.cos(a), cy + 0.35 * math.sin(a), 2.38),
                 0.036, 0.030, 4.00, m_lacquer_dark, col_obs, segs=8)
        # Horizontal cream-plaster collar bands between the eaves
        for z_b in (0.86, 1.32, 2.08, 2.62, 3.40, 3.92):
            f_z = (z_b - 0.36) / 4.04
            r_sh = 0.38 + (0.32 - 0.38) * f_z
            _ring(f"{t}_CollarBand_{z_b:.2f}", (cx, cy, z_b),
                  r_sh - 0.015, r_sh + 0.036, 0.095, m_plaster, col_obs, segs=8, rot_z=math.pi / 8.0, smooth=False)
        # Recessed dark timber window slots on the octagonal shaft faces
        for w_i, z_w in enumerate((0.95, 2.15, 3.45)):
            f_z = (z_w - 0.36) / 4.04
            r_sh = 0.38 + (0.32 - 0.38) * f_z
            face_ap = r_sh * math.cos(math.pi / 8.0)
            for k in range(8):
                fa = k * (math.pi / 4.0)
                _box(f"{t}_WinSlot_{w_i}_{k}",
                     (cx + face_ap * math.cos(fa), cy + face_ap * math.sin(fa), z_w),
                     (0.046, 0.11, 0.34), m_wood, col_obs, rot_z=fa)
        # ONLY 3 clean, bold tiered concave jade eaves with corner hip ribs
        for e_i, (ez, er_out) in enumerate(((1.45, 0.86), (2.75, 0.80), (4.05, 0.74))):
            _closed_pagoda_eave(f"{t}_Eave_{e_i}", cx, cy, ez, 0.28, er_out, 0.26, 0.09, m_jade, col_obs, sides=8, mat_rib=m_iron)
            for k in (0, 2, 4, 6):
                a = k * (math.pi / 4.0) + math.pi / 8.0
                _hanging_lantern(f"{t}_E{e_i}_{k}", cx + (er_out - 0.08) * math.cos(a),
                                 cy + (er_out - 0.08) * math.sin(a), ez + 0.04, m_iron, m_lantern, col_obs)
        # Open brass lantern observatory gallery + miniature slotted bronze dome (top hits Z=5.30!)
        _cyl(f"{t}_GalleryDeck", (cx, cy, 4.44), 0.34, 0.46, 0.12, m_copper, col_obs, segs=16)
        for k in range(6):
            a = 2 * math.pi * k / 6
            _cyl(f"{t}_GalleryPost_{k}", (cx + 0.38 * math.cos(a), cy + 0.38 * math.sin(a), 4.66),
                 0.026, 0.024, 0.34, m_copper, col_obs, segs=8)
        _sphere(f"{t}_GalleryLantern", (cx, cy, 4.66), 0.10, m_lantern, col_obs, segs=12, rings=8)
        _dome_solid(f"{t}_ObsDome", (cx, cy, 4.82), 0.36, 0.34, m_copper, col_obs, segs=20, rings=10)
        _cyl(f"{t}_Finial", (cx, cy, 5.22), 0.032, 0.008, 0.16, m_copper, col_obs, segs=10)

        # Arched crimson-and-jade Moon-Gate bridge to Harbor Ring
        in_dir = Vector((-cx, -cy, 0.0)).normalized()
        to_h = Vector((cx, cy, 0.0)) + in_dir * (Vector((cx, cy, 0.0)).length - HARBOR_R)
        mid = (Vector((cx, cy, 0.0)) + to_h) * 0.5
        ang = math.atan2(-cy, -cx)
        _box(f"{t}_MoonBridge_Deck", (mid.x, mid.y, HARBOR_Z + 0.02), (0.98, 0.28, 0.08), m_wood, col_obs, rot_z=ang)
        _torus(f"{t}_MoonGate_Ring", (mid.x, mid.y, HARBOR_Z + 0.36), 0.30, 0.045, m_lacquer, col_obs,
               maj_segs=28, min_segs=10, rot=(math.pi * 0.5, 0.0, ang + math.pi * 0.5))

    # Inner Harbor-to-T1 bridges (E, N, S)
    for idx, a in enumerate((0.0, math.pi * 0.5, math.pi * 1.5)):
        mx = 0.5 * (1.42 + HARBOR_R - HARBOR_W * 0.4) * math.cos(a)
        my = 0.5 * (1.42 + HARBOR_R - HARBOR_W * 0.4) * math.sin(a)
        _box(f"Inner_Bridge_{idx}", (mx, my, HARBOR_Z - 0.02), (0.92, 0.28, 0.08), m_wood, col_harbor, rot_z=a)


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
    scene.view_settings.exposure = -0.05


def render_views(out_dir, samples=96):
    os.makedirs(out_dir, exist_ok=True)
    _configure_cycles(samples=samples)
    views = {
        "option_c_hero.png": ((-16.2, -10.2, 6.1), (0.0, 0.0, 3.85), 32.0),
        "option_c_player_eye.png": ((-11.4, -4.4, 1.05), (0.0, 0.0, 3.95), 24.0),
        "option_c_overview.png": ((9.4, 8.6, 16.5), (0.0, 0.0, 3.10), 30.0),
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
