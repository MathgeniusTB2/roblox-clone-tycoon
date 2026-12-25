"""
Module #8: BioFoundry — Standalone Hero Industrial Cave & Cantilevered Landing Pad
Roblox Clone Tycoon Carved Floating Mountain Hub (Round 5).

Creates ONLY the `BioFoundry` collection centered at:
  - ANCHORS["bio_foundry"]       = (19.0, -8.0, 1.6)
  - ANCHORS["right_landing_pad"] = (25.5, -16.2, 1.6)
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from layout_spec import (
    ANCHORS,
    GLB_DIR,
    get_or_create_collection,
    link_to_collection,
    make_mat,
    set_flat,
    set_smooth,
    export_collection_glb,
)


# ---------------------------------------------------------------------------
# GEOMETRY HELPERS
# ---------------------------------------------------------------------------
def _new_mesh_obj(name, bm, mat, col, smooth=False):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    link_to_collection(obj, col)
    if smooth:
        set_smooth(obj)
    else:
        set_flat(obj)
    return obj


def _add_box(name, center, size, mat, col, rot=(0.0, 0.0, 0.0), bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=bm.edges[:],
            offset=bevel,
            segments=2,
            affect="EDGES",
            clamp_overlap=True,
        )
    xform = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xform, verts=bm.verts)
    return _new_mesh_obj(name, bm, mat, col, smooth=False)


def _add_cyl(name, center, radius, height, mat, col, segs=24, rot=(0.0, 0.0, 0.0), smooth=True, cap=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=cap,
        cap_tris=False,
        segments=segs,
        radius1=radius,
        radius2=radius,
        depth=height,
    )
    xform = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xform, verts=bm.verts)
    return _new_mesh_obj(name, bm, mat, col, smooth=smooth)


def _add_cone(name, center, r1, r2, height, mat, col, segs=24, rot=(0.0, 0.0, 0.0), smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=r1,
        radius2=r2,
        depth=height,
    )
    xform = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xform, verts=bm.verts)
    return _new_mesh_obj(name, bm, mat, col, smooth=smooth)


def _add_ring(name, center, r_inner, r_outer, thickness, mat, col, segs=48, arc_start=0.0, arc_end=2.0 * math.pi, rot=(0.0, 0.0, 0.0)):
    """Creates a flat annular ring (or arc segment) centered at `center`, top at z + thickness/2."""
    bm = bmesh.new()
    is_full = abs((arc_end - arc_start) - 2.0 * math.pi) < 1e-4
    steps = segs if is_full else max(4, segs)
    hz = thickness * 0.5

    ring_verts = []
    count = steps if is_full else steps + 1
    for i in range(count):
        t = i / steps
        ang = arc_start + t * (arc_end - arc_start)
        ca, sa = math.cos(ang), math.sin(ang)
        vi_b = bm.verts.new((r_inner * ca, r_inner * sa, -hz))
        vo_b = bm.verts.new((r_outer * ca, r_outer * sa, -hz))
        vo_t = bm.verts.new((r_outer * ca, r_outer * sa, hz))
        vi_t = bm.verts.new((r_inner * ca, r_inner * sa, hz))
        ring_verts.append((vi_b, vo_b, vo_t, vi_t))

    for i in range(steps):
        j = (i + 1) % count
        a0, a1, a2, a3 = ring_verts[i]
        b0, b1, b2, b3 = ring_verts[j]
        bm.faces.new((a3, a2, b2, b3))  # top
        bm.faces.new((a1, a0, b0, b1))  # bottom
        bm.faces.new((a2, a1, b1, b2))  # outer
        bm.faces.new((a0, a3, b3, b0))  # inner

    if not is_full:
        a0, a1, a2, a3 = ring_verts[0]
        bm.faces.new((a0, a1, a2, a3))
        z0, z1, z2, z3 = ring_verts[-1]
        bm.faces.new((z3, z2, z1, z0))

    xform = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xform, verts=bm.verts)
    return _new_mesh_obj(name, bm, mat, col, smooth=False)


def _add_tube_along_points(name, points, radius, mat, col, segs=12, smooth=True):
    """Sweeps a circular cross-section cleanly along a polyline using parallel-transport frames."""
    pts = [Vector(p) for p in points]
    if len(pts) < 2:
        return None
    bm = bmesh.new()

    tangents = []
    for i in range(len(pts)):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == len(pts) - 1:
            t = pts[-1] - pts[-2]
        else:
            t = (pts[i + 1] - pts[i - 1])
        tangents.append(t.normalized() if t.length > 1e-6 else Vector((0, 0, 1)))

    # Initial frame
    t0 = tangents[0]
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    normal = t0.cross(ref).normalized()
    binormal = t0.cross(normal).normalized()

    rings = []
    for i, p in enumerate(pts):
        ti = tangents[i]
        if i > 0:
            prev_t = tangents[i - 1]
            rot_axis = prev_t.cross(ti)
            if rot_axis.length > 1e-6:
                angle = prev_t.angle(ti)
                rot_mat = Matrix.Rotation(angle, 3, rot_axis.normalized())
                normal = (rot_mat @ normal).normalized()
                binormal = ti.cross(normal).normalized()
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            offset = (normal * math.cos(ang) + binormal * math.sin(ang)) * radius
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    bm.faces.new(reversed(rings[0]))
    bm.faces.new(rings[-1])
    return _new_mesh_obj(name, bm, mat, col, smooth=smooth)


def _eval_cubic_bezier(p0, p1, p2, p3, steps=16):
    p0, p1, p2, p3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
    out = []
    for i in range(steps + 1):
        t = i / steps
        u = 1.0 - t
        p = (u**3) * p0 + 3 * (u**2) * t * p1 + 3 * u * (t**2) * p2 + (t**3) * p3
        out.append(p)
    return out


def _add_strut(name, p_start, p_end, size_xy, mat, col):
    """Builds a rectangular structural beam spanning from p_start to p_end."""
    p0, p1 = Vector(p_start), Vector(p_end)
    vec = p1 - p0
    length = vec.length
    if length < 1e-4:
        return None
    mid = (p0 + p1) * 0.5
    quat = Vector((0, 0, 1)).rotation_difference(vec.normalized())
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((size_xy[0], size_xy[1], length)), verts=bm.verts)
    xform = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xform, verts=bm.verts)
    return _new_mesh_obj(name, bm, mat, col, smooth=False)


def _add_gear(name, center, pitch_r, teeth, thickness, phase_rad, mat_brass, mat_steel, col):
    """Creates a clean brass toothed gear facing -Y (axis along Y)."""
    module = (2.0 * pitch_r) / teeth
    r_outer = pitch_r + 0.85 * module
    r_root = pitch_r - 1.05 * module
    r_hub = r_root * 0.34
    hy = thickness * 0.5

    bm = bmesh.new()
    # Profile points in XZ plane (facing -Y)
    prof = []
    step_ang = (2.0 * math.pi) / teeth
    for i in range(teeth):
        a0 = phase_rad + i * step_ang
        # Valley -> flank -> tip -> tip -> flank
        pts_local = [
            (r_root, a0 - 0.30 * step_ang),
            (r_root, a0 - 0.19 * step_ang),
            (r_outer, a0 - 0.11 * step_ang),
            (r_outer, a0 + 0.11 * step_ang),
            (r_root, a0 + 0.19 * step_ang),
            (r_root, a0 + 0.30 * step_ang),
        ]
        for r, ang in pts_local:
            prof.append((r * math.cos(ang), r * math.sin(ang)))

    n = len(prof)
    front_v = [bm.verts.new((x, -hy, z)) for (x, z) in prof]
    back_v = [bm.verts.new((x, hy, z)) for (x, z) in prof]

    # Side perimeter faces
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front_v[i], front_v[j], back_v[j], back_v[i]))
    # Front/back faces (ngons triangulate cleanly in glTF export)
    bm.faces.new(front_v)
    bm.faces.new(reversed(back_v))

    xform = Matrix.Translation(Vector(center))
    bmesh.ops.transform(bm, matrix=xform, verts=bm.verts)
    _new_mesh_obj(name, bm, mat_brass, col, smooth=False)

    # Recessed dark-steel inner rim & brass hub + spokes for industrial hero detail
    cx, cy, cz = center
    _add_cyl(
        f"{name}_Web",
        (cx, cy, cz),
        r_root * 0.78,
        thickness + 0.04,
        mat_steel,
        col,
        segs=24,
        rot=(math.pi * 0.5, 0.0, 0.0),
        smooth=False,
    )
    _add_cyl(
        f"{name}_Hub",
        (cx, cy - 0.02, cz),
        r_hub,
        thickness + 0.14,
        mat_brass,
        col,
        segs=18,
        rot=(math.pi * 0.5, 0.0, 0.0),
        smooth=False,
    )
    _add_cyl(
        f"{name}_Axle",
        (cx, cy - 0.05, cz),
        r_hub * 0.42,
        thickness + 0.24,
        mat_steel,
        col,
        segs=12,
        rot=(math.pi * 0.5, 0.0, 0.0),
        smooth=False,
    )
    for sp in range(4):
        ang = phase_rad + sp * (math.pi * 0.5)
        sx = cx + math.cos(ang) * (r_root * 0.48)
        sz = cz + math.sin(ang) * (r_root * 0.48)
        _add_box(
            f"{name}_Spoke_{sp}",
            (sx, cy - 0.025, sz),
            (r_root * 0.62, thickness + 0.08, module * 0.72),
            mat_brass,
            col,
            rot=(0.0, -ang, 0.0),
        )


# ---------------------------------------------------------------------------
# SUB-BUILDERS
# ---------------------------------------------------------------------------
def _build_floor_and_walkway(col, mats):
    """Flat stone industrial cave floor at Z=1.6 + seamless walkway to landing pad."""
    fz = ANCHORS["bio_foundry"]["floor_z"]  # 1.6
    slab_h = 0.90
    slab_cz = fz - slab_h * 0.5  # top strictly at 1.60

    # Main flat stone industrial cave floor (X=14.0..24.4, Y=-12.6..-3.2)
    _add_box(
        "BF_CaveFloor_Main",
        (19.2, -7.9, slab_cz),
        (10.4, 9.4, slab_h),
        mats["stone_floor"],
        col,
    )
    # Stone apron skirt under front edge for thick carved rock feel (stops strictly below Z=1.60)
    _add_box(
        "BF_CaveFloor_ApronTrim",
        (19.2, -12.62, fz - 0.16),
        (10.52, 0.22, 0.30),
        mats["steel_dark"],
        col,
    )
    # Right side walkway seamlessly connecting cave floor (Y=-12.6) to landing pad (Y=-16.2)
    # Spans X=21.6..26.8, Y=-16.4..-12.2 so Bio_PadUnlock (22.8, -14.8, 1.6) sits solidly on flat stone!
    _add_box(
        "BF_PadWalkway_Deck",
        (24.2, -14.3, slab_cz),
        (5.2, 4.2, slab_h),
        mats["stone_floor"],
        col,
    )
    # Heavy dark-steel edge girders flanking the walkway (flush/below top deck along pad side)
    _add_box(
        "BF_PadWalkway_EdgeLeft",
        (21.55, -14.3, fz - 0.18),
        (0.24, 4.25, 0.52),
        mats["steel_dark"],
        col,
    )
    _add_box(
        "BF_PadWalkway_EdgeRight",
        (26.82, -13.6, fz - 0.18),
        (0.24, 2.85, 0.52),
        mats["steel_dark"],
        col,
    )
    # Subtle flush emerald guide strip down the walkway centerline leading to the pad
    _add_box(
        "BF_PadWalkway_GuideStrip",
        (24.2, -13.8, fz + 0.008),
        (0.22, 2.6, 0.016),
        mats["emerald_ring"],
        col,
    )
    # Side floor curb on far right & rear (clear of bridge, walkway, and all 4 buttons)
    _add_box(
        "BF_CaveFloor_CurbRight",
        (24.25, -8.0, fz + 0.14),
        (0.32, 8.8, 0.28),
        mats["stone_trim"],
        col,
        bevel=0.04,
    )
    # Steel underside support bracket holding the walkway into the cliff below
    _add_strut("BF_Walkway_SupportL", (22.0, -15.6, fz - 0.85), (19.8, -11.4, fz - 3.6), (0.42, 0.42), mats["steel_dark"], col)
    _add_strut("BF_Walkway_SupportR", (25.6, -13.0, fz - 0.85), (21.6, -9.8, fz - 3.6), (0.42, 0.42), mats["steel_dark"], col)


def _build_bulkhead(col, mats):
    """Rear industrial bulkhead wall with riveted dark-steel panels and brass trim."""
    fz = ANCHORS["bio_foundry"]["floor_z"]  # 1.6

    # Main masonry/steel rear bulkhead
    _add_box(
        "BF_Bulkhead_Wall",
        (19.1, -3.75, fz + 3.4),
        (9.6, 0.90, 6.8),
        mats["stone_trim"],
        col,
    )
    # Recessed dark-steel industrial plating across the rear interior face
    for idx, px in enumerate([16.3, 19.1, 21.8]):
        _add_box(
            f"BF_Bulkhead_Panel_{idx}",
            (px, -4.22, fz + 3.2),
            (2.35, 0.18, 5.8),
            mats["steel_panel"],
            col,
        )
    # Vertical structural pilasters framing the bulkhead
    for idx, px in enumerate([14.55, 17.7, 20.5, 23.45]):
        _add_box(
            f"BF_Bulkhead_Pilaster_{idx}",
            (px, -4.28, fz + 3.5),
            (0.42, 0.42, 7.0),
            mats["steel_dark"],
            col,
            bevel=0.04,
        )
    # Upper horizontal steel cornice beam & brass accent rail
    _add_box(
        "BF_Bulkhead_Cornice",
        (19.05, -4.40, fz + 6.75),
        (9.9, 0.72, 0.56),
        mats["steel_dark"],
        col,
        bevel=0.05,
    )
    _add_box(
        "BF_Bulkhead_BrassRail",
        (19.05, -4.55, fz + 6.32),
        (9.4, 0.16, 0.16),
        mats["brass"],
        col,
    )
    # Low reinforced side wing walls (keep front open for hero camera)
    _add_box(
        "BF_SideWall_Right",
        (23.85, -5.8, fz + 2.8),
        (0.55, 4.4, 5.6),
        mats["stone_trim"],
        col,
    )


def _build_bio_vat(idx, cx, cy, fz, radius, height, col, mats):
    """Builds one hero glowing lime-green cylindrical glass bio-vat with brass caps & steel stanchions."""
    prefix = f"BF_BioVat_{idx}"

    # 1. Heavy stone & steel base plinth seated cleanly on Z = fz
    plinth_h = 0.48
    _add_cyl(
        f"{prefix}_Plinth",
        (cx, cy, fz + plinth_h * 0.5),
        radius + 0.28,
        plinth_h,
        mats["steel_dark"],
        col,
        segs=16,
        smooth=False,
    )

    # 2. Ornate bottom brass/copper stepped end cap
    bot_z = fz + plinth_h
    cap_h = 0.42
    _add_cyl(
        f"{prefix}_BotCap_Brass",
        (cx, cy, bot_z + cap_h * 0.5),
        radius + 0.16,
        cap_h,
        mats["brass"],
        col,
        segs=28,
    )
    _add_cyl(
        f"{prefix}_BotCap_CopperLip",
        (cx, cy, bot_z + cap_h + 0.08),
        radius + 0.21,
        0.14,
        mats["copper"],
        col,
        segs=28,
    )

    # 3. Glass shell & deeply saturated glowing lime liquid core
    glass_bot = bot_z + cap_h + 0.14
    glass_h = height - plinth_h - cap_h * 2.0 - 0.30
    glass_cz = glass_bot + glass_h * 0.5
    # Core slightly inset & slightly shorter than full glass so meniscus/top reads clearly
    core_h = glass_h * 0.88
    core_cz = glass_bot + core_h * 0.5 + 0.06
    _add_cyl(
        f"{prefix}_LimeCore",
        (cx, cy, core_cz),
        radius * 0.80,
        core_h,
        mats["lime_core"],
        col,
        segs=28,
    )
    # Floating chartreuse bubbles inside the liquid core
    bubble_offsets = [
        (-0.34, -0.32, 0.22, 0.11),
        (0.28, -0.40, 0.48, 0.09),
        (-0.18, -0.46, 0.72, 0.13),
        (0.36, -0.20, 0.84, 0.08),
    ]
    for b_i, (bx, by, bz_frac, br) in enumerate(bubble_offsets):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=br * (radius / 1.0))
        bmesh.ops.transform(
            bm,
            matrix=Matrix.Translation((cx + bx * radius, cy + by * radius, glass_bot + core_h * bz_frac)),
            verts=bm.verts,
        )
        _new_mesh_obj(f"{prefix}_Bubble_{b_i}", bm, mats["lime_bubble"], col, smooth=True)

    # Outer translucent glass cylinder
    _add_cyl(
        f"{prefix}_Glass",
        (cx, cy, glass_cz),
        radius * 0.98,
        glass_h,
        mats["glass_lime"],
        col,
        segs=32,
        cap=False,
    )

    # 4. Vertical dark-steel stanchions (4) + brass clamp rings
    st_r = radius + 0.12
    for s_i in range(4):
        ang = math.radians(45 + 90 * s_i)
        sx = cx + math.cos(ang) * st_r
        sy = cy + math.sin(ang) * st_r
        _add_cyl(
            f"{prefix}_Stanchion_{s_i}",
            (sx, sy, glass_cz),
            0.075,
            glass_h + 0.34,
            mats["steel_dark"],
            col,
            segs=10,
            smooth=False,
        )
    # Mid brass reinforcement band
    _add_ring(
        f"{prefix}_MidBand",
        (cx, cy, glass_cz),
        radius * 0.97,
        radius + 0.17,
        0.13,
        mats["brass"],
        col,
        segs=32,
    )

    # 5. Ornate top brass/copper end cap + pressure dome + valve port
    top_z = glass_bot + glass_h
    _add_cyl(
        f"{prefix}_TopCap_CopperLip",
        (cx, cy, top_z + 0.08),
        radius + 0.21,
        0.14,
        mats["copper"],
        col,
        segs=28,
    )
    _add_cyl(
        f"{prefix}_TopCap_Brass",
        (cx, cy, top_z + 0.15 + cap_h * 0.45),
        radius + 0.14,
        cap_h * 0.9,
        mats["brass"],
        col,
        segs=28,
    )
    _add_cone(
        f"{prefix}_TopDome",
        (cx, cy, top_z + 0.15 + cap_h * 0.9 + 0.16),
        radius * 0.72,
        radius * 0.30,
        0.32,
        mats["copper"],
        col,
        segs=24,
    )
    # Top pipe stub collar (return anchor coordinate for piping network)
    stub_top_z = top_z + 0.15 + cap_h * 0.9 + 0.48
    _add_cyl(
        f"{prefix}_TopPort",
        (cx, cy, stub_top_z - 0.10),
        0.22,
        0.28,
        mats["brass"],
        col,
        segs=16,
    )

    # 6. Front analog pressure gauge mounted on bottom brass cap
    gy = cy - (radius + 0.22)
    gz = bot_z + cap_h * 0.52
    _add_cyl(
        f"{prefix}_GaugeBezel",
        (cx, gy, gz),
        0.16,
        0.09,
        mats["brass"],
        col,
        segs=16,
        rot=(math.pi * 0.5, 0.0, 0.0),
    )
    _add_cyl(
        f"{prefix}_GaugeFace",
        (cx, gy - 0.035, gz),
        0.12,
        0.04,
        mats["lime_core"],
        col,
        segs=16,
        rot=(math.pi * 0.5, 0.0, 0.0),
    )

    return Vector((cx, cy, stub_top_z)), Vector((cx, cy, bot_z + 0.22))


def _build_piping_and_gears(vat_anchors, col, mats):
    """Curved copper/brass piping network connecting all 3 vats + 2 interlocking brass gears."""
    fz = ANCHORS["bio_foundry"]["floor_z"]
    v1_top, v1_bot = vat_anchors[0]
    v2_top, v2_bot = vat_anchors[1]
    v3_top, v3_bot = vat_anchors[2]

    wall_y = -4.55
    header_z = fz + 5.75  # 7.35

    # Vertical curved copper risers from each vat top cap back to rear bulkhead manifold
    for idx, vt in enumerate([v1_top, v2_top, v3_top]):
        pts = _eval_cubic_bezier(
            vt,
            (vt.x, vt.y, header_z + 0.10),
            (vt.x, wall_y + 0.35, header_z + 0.15),
            (vt.x, wall_y, header_z),
            steps=14,
        )
        _add_tube_along_points(f"BF_Pipe_Riser_{idx}", pts, 0.145, mats["copper"], col, segs=12)
        # Brass flange collar at bend entry & bulkhead
        _add_cyl(f"BF_Pipe_FlangeTop_{idx}", (vt.x, vt.y, vt.z + 0.06), 0.21, 0.10, mats["brass"], col, segs=16)
        _add_cyl(
            f"BF_Pipe_FlangeWall_{idx}",
            (vt.x, wall_y + 0.12, header_z),
            0.21,
            0.10,
            mats["brass"],
            col,
            segs=16,
            rot=(math.pi * 0.5, 0.0, 0.0),
        )

    # Main upper horizontal copper manifold spanning across all 3 vats on the rear bulkhead
    _add_tube_along_points(
        "BF_Pipe_UpperManifold",
        [(15.2, wall_y, header_z), (22.9, wall_y, header_z)],
        0.165,
        mats["copper"],
        col,
        segs=14,
    )
    # Brass mounting clamps along upper manifold
    for mx in [15.6, 17.7, 20.5, 22.6]:
        _add_cyl(
            f"BF_Pipe_Clamp_{mx:.1f}",
            (mx, wall_y, header_z),
            0.23,
            0.16,
            mats["brass"],
            col,
            segs=16,
            rot=(0.0, math.pi * 0.5, 0.0),
        )

    # Secondary curved brass arch pipe connecting Vat 1 -> Vat 2 overhead
    arch_pts = _eval_cubic_bezier(
        (v1_top.x + 0.45, v1_top.y + 0.20, v1_top.z - 0.15),
        (v1_top.x + 0.70, v1_top.y + 0.20, header_z + 0.65),
        (v2_top.x - 0.70, v2_top.y + 0.20, header_z + 0.65),
        (v2_top.x - 0.45, v2_top.y + 0.20, v2_top.z - 0.15),
        steps=18,
    )
    _add_tube_along_points("BF_Pipe_BrassArch", arch_pts, 0.10, mats["brass"], col, segs=10)

    # Lower horizontal copper transfer pipes tying all 3 vats at their base caps
    low_z = fz + 0.74
    _add_tube_along_points(
        "BF_Pipe_Lower_1_2",
        [(v1_bot.x + 0.85, v1_bot.y + 0.35, low_z), (17.75, -5.55, low_z), (v2_bot.x - 0.80, v2_bot.y + 0.35, low_z)],
        0.13,
        mats["copper"],
        col,
        segs=12,
    )
    _add_tube_along_points(
        "BF_Pipe_Lower_2_3",
        [(v2_bot.x + 0.80, v2_bot.y + 0.35, low_z), (20.4, -5.55, low_z), (v3_bot.x - 0.75, v3_bot.y + 0.35, low_z)],
        0.13,
        mats["copper"],
        col,
        segs=12,
    )
    # Left & Right vertical drop pipes along bulkhead down to floor
    for name, px in [("LeftDrop", 15.2), ("RightDrop", 22.9)]:
        drop_pts = _eval_cubic_bezier(
            (px, wall_y, header_z),
            (px, wall_y, header_z - 0.8),
            (px, wall_y, fz + 2.5),
            (px, wall_y, fz + 0.15),
            steps=10,
        )
        _add_tube_along_points(f"BF_Pipe_{name}", drop_pts, 0.15, mats["copper"], col, segs=12)
        _add_cyl(f"BF_Pipe_{name}_Base", (px, wall_y, fz + 0.14), 0.28, 0.28, mats["steel_dark"], col, segs=12)

    # 2 Interlocking Brass Toothed Gears mounted cleanly on the rear industrial bulkhead
    # Exact pitch math: same module `m` so teeth mesh perfectly!
    teeth_a, teeth_b = 12, 8
    pitch_a = 1.02
    module = (2.0 * pitch_a) / teeth_a
    pitch_b = (teeth_b * module) / 2.0
    dist_ab = pitch_a + pitch_b

    ga_x, ga_z = 21.65, fz + 4.45
    link_ang = math.radians(156.0)  # Gear B sits down-left of Gear A toward center
    gb_x = ga_x + math.cos(link_ang) * dist_ab
    gb_z = ga_z + math.sin(link_ang) * dist_ab
    gear_y = -4.46

    # Bulkhead steel mounting plate behind the gears
    _add_box("BF_GearMount_Plate", (0.5 * (ga_x + gb_x), -4.30, 0.5 * (ga_z + gb_z)), (3.8, 0.16, 2.8), mats["steel_dark"], col)

    phase_a = link_ang
    phase_b = (link_ang + math.pi) + (math.pi / teeth_b)
    _add_gear("BF_Gear_Large", (ga_x, gear_y, ga_z), pitch_a, teeth_a, 0.26, phase_a, mats["brass"], mats["steel_dark"], col)
    _add_gear("BF_Gear_Small", (gb_x, gear_y, gb_z), pitch_b, teeth_b, 0.26, phase_b, mats["brass"], mats["steel_dark"], col)


def _build_control_console(col, mats):
    """Industrial control console with angled glowing lime-green power bar display."""
    fz = ANCHORS["bio_foundry"]["floor_z"]
    cx, cy = 22.05, -9.15
    yaw = math.radians(-26.0)  # angled slightly toward the center/front camera

    def _xf(lx, ly, lz, lrot=(0.0, 0.0, 0.0)):
        rot_z = Matrix.Rotation(yaw, 4, "Z")
        world_p = Vector((cx, cy, fz)) + (rot_z @ Vector((lx, ly, lz)))
        final_e = (Euler(lrot, "XYZ").to_matrix() @ rot_z.to_3x3()).to_euler("XYZ")
        # Apply yaw around world Z first, then local pitch/roll
        e_mat = rot_z.to_3x3() @ Euler(lrot, "XYZ").to_matrix()
        return world_p, e_mat.to_euler("XYZ")

    # Pedestal base anchored firmly on Z=fz
    p, r = _xf(0, 0, 0.14)
    _add_box("BF_Console_Base", p, (1.52, 0.96, 0.28), mats["steel_dark"], col, rot=r, bevel=0.03)
    p, r = _xf(0, 0, 0.62)
    _add_box("BF_Console_Body", p, (1.36, 0.78, 0.76), mats["steel_panel"], col, rot=r, bevel=0.03)
    # Brass corner strips on body
    for sx in (-0.67, 0.67):
        p, r = _xf(sx, -0.37, 0.62)
        _add_box(f"BF_Console_Trim_{sx:.2f}", p, (0.08, 0.08, 0.76), mats["brass"], col, rot=r)

    # Angled upper control deck & glowing lime-green power bar display
    tilt = math.radians(32.0)
    p, r = _xf(0, 0.04, 1.12, lrot=(tilt, 0.0, 0.0))
    _add_box("BF_Console_Hood", p, (1.46, 0.92, 0.24), mats["steel_dark"], col, rot=r, bevel=0.03)

    # Recessed dark screen bezel on tilted front surface
    p, r = _xf(0, -0.02, 1.24, lrot=(tilt, 0.0, 0.0))
    _add_box("BF_Console_ScreenFrame", p, (1.18, 0.56, 0.06), mats["obsidian_dark"], col, rot=r)

    # 5 ascending glowing lime-green power bars on the screen
    for i in range(5):
        bx = -0.40 + i * 0.20
        bar_len = 0.14 + i * 0.062
        bar_y_off = -0.02 - 0.18 + bar_len * 0.5
        p, r = _xf(bx, bar_y_off, 1.275, lrot=(tilt, 0.0, 0.0))
        bar_mat = mats["lime_core"] if i < 4 else mats["lime_bubble"]
        _add_box(f"BF_Console_PowerBar_{i}", p, (0.12, bar_len, 0.03), bar_mat, col, rot=r)

    # Lower brass lip with tactile buttons & throttle lever
    p, r = _xf(-0.32, -0.44, 0.98)
    _add_box("BF_Console_LipBtn_G", p, (0.14, 0.12, 0.06), mats["lime_core"], col, rot=r)
    p, r = _xf(-0.10, -0.44, 0.98)
    _add_box("BF_Console_LipBtn_Y", p, (0.14, 0.12, 0.06), mats["brass"], col, rot=r)
    p, r = _xf(0.38, -0.40, 1.06, lrot=(-0.45, 0.0, 0.0))
    _add_cyl("BF_Console_Lever", p, 0.028, 0.26, mats["copper"], col, segs=10, rot=r)
    p, r = _xf(0.38, -0.45, 1.18)
    _add_cyl("BF_Console_LeverKnob", p, 0.055, 0.08, mats["lime_core"], col, segs=12, rot=r)

    # Copper power conduit snaking along the floor from console to Vat 3
    conduit_pts = _eval_cubic_bezier(
        (cx - 0.1, cy + 0.4, fz + 0.08),
        (cx - 0.15, -7.8, fz + 0.08),
        (21.7, -7.2, fz + 0.08),
        (21.7, -6.5, fz + 0.18),
        steps=10,
    )
    _add_tube_along_points("BF_Console_Conduit", conduit_pts, 0.065, mats["copper"], col, segs=10)


def _build_r6_worker(name, pos_xy, fz, yaw_rad, col, mats, left_arm_pitch=-0.25, right_arm_pitch=0.35, has_wrench=False):
    """Articulated chunky Roblox R6 industrial worker figure standing cleanly on Z = fz."""
    cx, cy = pos_xy
    rot_z = Matrix.Rotation(yaw_rad, 4, "Z")

    def _xf(lx, ly, lz, lrot=(0.0, 0.0, 0.0)):
        wp = Vector((cx, cy, fz)) + (rot_z @ Vector((lx, ly, lz)))
        e = (rot_z.to_3x3() @ Euler(lrot, "XYZ").to_matrix()).to_euler("XYZ")
        return wp, e

    # Legs (bottom strictly at Z = fz + 0.0)
    leg_w, leg_d, leg_h = 0.34, 0.36, 0.80
    for side, lx in [("L", -0.19), ("R", 0.19)]:
        p, r = _xf(lx, 0.0, leg_h * 0.5)
        _add_box(f"{name}_Leg_{side}", p, (leg_w, leg_d, leg_h), mats["worker_pants"], col, rot=r, bevel=0.03)
        # Boot cuff
        p, r = _xf(lx, -0.02, 0.12)
        _add_box(f"{name}_Boot_{side}", p, (leg_w + 0.02, leg_d + 0.06, 0.24), mats["steel_dark"], col, rot=r, bevel=0.02)

    # Chunky torso + lime-green high-vis industrial vest
    torso_w, torso_d, torso_h = 0.74, 0.42, 0.78
    torso_cz = leg_h + torso_h * 0.5
    p, r = _xf(0.0, 0.0, torso_cz)
    _add_box(f"{name}_Torso", p, (torso_w, torso_d, torso_h), mats["worker_vest"], col, rot=r, bevel=0.04)
    # Vest dark chest harness straps & belt
    p, r = _xf(0.0, 0.0, leg_h + 0.07)
    _add_box(f"{name}_Belt", p, (torso_w + 0.04, torso_d + 0.04, 0.12), mats["steel_dark"], col, rot=r)
    p, r = _xf(0.0, -0.22, torso_cz + 0.08)
    _add_box(f"{name}_VestStripe", p, (torso_w - 0.08, 0.03, 0.12), mats["lime_core"], col, rot=r)

    # Arms articulated at shoulders
    arm_w, arm_d, arm_h = 0.30, 0.32, 0.72
    sh_z = leg_h + torso_h - 0.14
    for side, sx, pitch in [("L", -0.54, left_arm_pitch), ("R", 0.54, right_arm_pitch)]:
        # Pivot at shoulder
        offset_local = Euler((pitch, 0.0, 0.0), "XYZ").to_matrix() @ Vector((0.0, 0.0, -arm_h * 0.42))
        p, r = _xf(sx, offset_local.y, sh_z + offset_local.z, lrot=(pitch, 0.0, 0.0))
        _add_box(f"{name}_Arm_{side}", p, (arm_w, arm_d, arm_h), mats["worker_shirt"], col, rot=r, bevel=0.03)
        # Glove hand
        hand_off = Euler((pitch, 0.0, 0.0), "XYZ").to_matrix() @ Vector((0.0, 0.0, -arm_h * 0.85))
        p, r = _xf(sx, hand_off.y, sh_z + hand_off.z, lrot=(pitch, 0.0, 0.0))
        _add_box(f"{name}_Hand_{side}", p, (arm_w - 0.02, arm_d - 0.02, 0.18), mats["worker_skin"], col, rot=r, bevel=0.02)

    if has_wrench:
        # Small brass wrench held in right hand
        hand_off = Euler((right_arm_pitch, 0.0, 0.0), "XYZ").to_matrix() @ Vector((0.0, 0.0, -arm_h * 0.88))
        wp, wr = _xf(0.54, hand_off.y - 0.18, sh_z + hand_off.z + 0.04, lrot=(math.radians(72), 0.0, 0.0))
        _add_box(f"{name}_Wrench", wp, (0.07, 0.05, 0.44), mats["brass"], col, rot=wr)

    # Head (classic chunky R6) + hardhat + glowing lime industrial goggles
    head_cz = leg_h + torso_h + 0.28
    p, r = _xf(0.0, 0.0, head_cz)
    _add_box(f"{name}_Head", p, (0.48, 0.48, 0.48), mats["worker_skin"], col, rot=r, bevel=0.06)

    # Hardhat dome + brim
    p, r = _xf(0.0, 0.0, head_cz + 0.24)
    _add_cyl(f"{name}_HelmetBrim", p, 0.34, 0.06, mats["steel_dark"], col, segs=16, rot=r)
    p, r = _xf(0.0, 0.0, head_cz + 0.34)
    _add_cone(f"{name}_HelmetDome", p, 0.29, 0.20, 0.20, mats["steel_panel"], col, segs=16, rot=r)
    p, r = _xf(0.0, -0.26, head_cz + 0.30)
    _add_box(f"{name}_HelmetLamp", p, (0.14, 0.08, 0.08), mats["lime_core"], col, rot=r)

    # Industrial goggles across front of face (-Y in local space)
    p, r = _xf(0.0, -0.24, head_cz + 0.06)
    _add_box(f"{name}_GoggleBand", p, (0.50, 0.06, 0.14), mats["brass"], col, rot=r)
    for side, gx in [("L", -0.11), ("R", 0.11)]:
        p, r = _xf(gx, -0.27, head_cz + 0.06, lrot=(math.pi * 0.5, 0.0, 0.0))
        _add_cyl(f"{name}_GoggleLens_{side}", p, 0.078, 0.05, mats["lime_core"], col, segs=12, rot=r)


def _build_landing_pad(col, mats):
    """Clean cantilevered concentric green circular landing pad at (25.5, -16.2, 1.6), NO wooden crane."""
    px, py, pz = ANCHORS["right_landing_pad"]["center"]  # (25.5, -16.2, 1.6)
    rad = ANCHORS["right_landing_pad"]["radius"]  # 4.0

    # Top deck strictly at Z = 1.60
    deck_h = 0.58
    _add_cyl(
        "BF_LandingPad_Deck",
        (px, py, pz - deck_h * 0.5),
        rad - 0.12,
        deck_h,
        mats["pad_surface"],
        col,
        segs=48,
        smooth=False,
    )
    # Heavy dark-steel outer rim bezel
    _add_ring(
        "BF_LandingPad_OuterRim",
        (px, py, pz - 0.24),
        rad - 0.22,
        rad,
        0.58,
        mats["steel_dark"],
        col,
        segs=48,
    )
    # Subtle beveled top metal collar lip
    _add_ring(
        "BF_LandingPad_RimLip",
        (px, py, pz + 0.015),
        rad - 0.20,
        rad - 0.02,
        0.04,
        mats["steel_panel"],
        col,
        segs=48,
    )

    # Subtle flat concentric glowing emerald landing rings (clearly distinct from clickable buttons!)
    _add_ring(
        "BF_LandingPad_Ring_Outer",
        (px, py, pz + 0.012),
        3.22,
        3.46,
        0.022,
        mats["emerald_ring"],
        col,
        segs=48,
    )
    _add_ring(
        "BF_LandingPad_Ring_Mid",
        (px, py, pz + 0.012),
        2.15,
        2.34,
        0.022,
        mats["emerald_ring"],
        col,
        segs=48,
    )
    _add_ring(
        "BF_LandingPad_Ring_Inner",
        (px, py, pz + 0.012),
        1.08,
        1.24,
        0.022,
        mats["emerald_ring"],
        col,
        segs=40,
    )
    # Segmented outer beacon arc dashes for landing pad aerospace look
    for i in range(4):
        a0 = math.radians(20 + i * 90)
        a1 = math.radians(70 + i * 90)
        _add_ring(
            f"BF_LandingPad_BeaconArc_{i}",
            (px, py, pz + 0.040),
            rad - 0.16,
            rad - 0.06,
            0.026,
            mats["emerald_ring"],
            col,
            segs=12,
            arc_start=a0,
            arc_end=a1,
        )
    # Flat center cross marker (distinct from round floor upgrade buttons)
    _add_box("BF_LandingPad_CrossX", (px, py, pz + 0.012), (1.15, 0.16, 0.02), mats["emerald_ring"], col)
    _add_box("BF_LandingPad_CrossY", (px, py, pz + 0.012), (0.16, 1.15, 0.02), mats["emerald_ring"], col)

    # Heavy dark-steel underside support ring & cliff-anchored cantilevered truss bracket
    under_z = pz - deck_h - 0.24
    _add_ring(
        "BF_LandingPad_UnderRing",
        (px, py, under_z),
        2.45,
        3.25,
        0.48,
        mats["steel_dark"],
        col,
        segs=24,
    )
    _add_cyl(
        "BF_LandingPad_UnderHub",
        (px, py, under_z - 0.18),
        1.10,
        0.72,
        mats["steel_dark"],
        col,
        segs=16,
        smooth=False,
    )
    # 3 heavy cantilevered steel struts anchored cleanly back & down into the cliff rock
    anchors_cliff = [
        (20.0, -10.8, pz - 4.4),
        (21.6, -9.2, pz - 4.8),
        (19.4, -12.6, pz - 4.2),
    ]
    starts_pad = [
        (px - 2.3, py + 0.6, under_z - 0.12),
        (px + 0.6, py + 2.4, under_z - 0.12),
        (px - 1.0, py - 2.2, under_z - 0.12),
    ]
    for i, (ps, pe) in enumerate(zip(starts_pad, anchors_cliff)):
        _add_strut(f"BF_LandingPad_Cantilever_{i}", ps, pe, (0.56, 0.56), mats["steel_dark"], col)
    # Cross-brace ribs radially under the pad
    for i in range(6):
        ang = math.radians(i * 60)
        ex = px + math.cos(ang) * (rad - 0.28)
        ey = py + math.sin(ang) * (rad - 0.28)
        _add_strut(f"BF_LandingPad_RadialRib_{i}", (px, py, under_z - 0.08), (ex, ey, pz - 0.30), (0.34, 0.42), mats["steel_panel"], col)


# ---------------------------------------------------------------------------
# MAIN BUILD ENTRYPOINT
# ---------------------------------------------------------------------------
def build():
    col = get_or_create_collection("BioFoundry")

    mats = {
        "stone_floor":   make_mat("BF_StoneFloor",   (0.36, 0.38, 0.39), roughness=0.84, metallic=0.05),
        "stone_trim":    make_mat("BF_StoneTrim",    (0.26, 0.28, 0.30), roughness=0.82, metallic=0.08),
        "steel_dark":    make_mat("BF_SteelDark",    (0.16, 0.18, 0.21), roughness=0.40, metallic=0.82),
        "steel_panel":   make_mat("BF_SteelPanel",   (0.24, 0.27, 0.31), roughness=0.44, metallic=0.72),
        "obsidian_dark": make_mat("BF_ScreenDark",   (0.04, 0.06, 0.05), roughness=0.22, metallic=0.35),
        "pad_surface":   make_mat("BF_PadSurface",   (0.22, 0.25, 0.27), roughness=0.58, metallic=0.42),
        "brass":         make_mat("BF_Brass",        (0.84, 0.64, 0.24), roughness=0.28, metallic=0.90),
        "copper":        make_mat("BF_Copper",       (0.79, 0.42, 0.20), roughness=0.32, metallic=0.88),
        "glass_lime":    make_mat("BF_GlassLime",    (0.55, 0.96, 0.46), roughness=0.10, metallic=0.05, alpha=0.24),
        "lime_core":     make_mat("BF_LimeCore",     (0.24, 0.98, 0.14), roughness=0.18, emission_color=(0.28, 1.00, 0.14), emission_strength=1.8),
        "lime_bubble":   make_mat("BF_LimeBubble",   (0.68, 1.00, 0.42), roughness=0.15, emission_color=(0.68, 1.00, 0.42), emission_strength=2.0),
        "emerald_ring":  make_mat("BF_EmeraldRing",  (0.08, 0.90, 0.42), roughness=0.25, emission_color=(0.10, 0.94, 0.44), emission_strength=1.15),
        "worker_vest":   make_mat("BF_WorkerVest",   (0.20, 0.72, 0.24), roughness=0.65, metallic=0.0),
        "worker_shirt":  make_mat("BF_WorkerShirt",  (0.18, 0.22, 0.24), roughness=0.72, metallic=0.0),
        "worker_pants":  make_mat("BF_WorkerPants",  (0.13, 0.15, 0.18), roughness=0.78, metallic=0.0),
        "worker_skin":   make_mat("BF_WorkerSkin",   (0.88, 0.72, 0.56), roughness=0.62, metallic=0.0),
    }

    fz = ANCHORS["bio_foundry"]["floor_z"]

    # 1. Flat stone industrial cave floor & seamless walkway to right landing pad
    _build_floor_and_walkway(col, mats)

    # 2. Rear industrial bulkhead wall
    _build_bulkhead(col, mats)

    # 3. 3 Glowing Lime-Green Cylindrical Glass Bio-Vats
    vat_specs = [
        (1, 16.4, -6.55, 1.10, 4.65),
        (2, 19.05, -6.25, 1.00, 4.25),
        (3, 21.65, -6.55, 0.92, 3.85),
    ]
    vat_anchors = []
    for idx, vx, vy, vr, vh in vat_specs:
        vat_anchors.append(_build_bio_vat(idx, vx, vy, fz, vr, vh, col, mats))

    # 4. Curved Copper/Brass Piping Network + 2 Interlocking Brass Toothed Gears
    _build_piping_and_gears(vat_anchors, col, mats)

    # 5. Control Console with angled glowing lime-green power bar display
    _build_control_console(col, mats)

    # 6. 2 Articulated Chunky R6 Worker Figures standing cleanly on Z = 1.6
    _build_r6_worker(
        "BF_Worker_1",
        (17.75, -9.05),
        fz,
        math.radians(155.0),
        col,
        mats,
        left_arm_pitch=-0.30,
        right_arm_pitch=0.62,
        has_wrench=True,
    )
    _build_r6_worker(
        "BF_Worker_2",
        (20.65, -8.85),
        fz,
        math.radians(-62.0),
        col,
        mats,
        left_arm_pitch=0.45,
        right_arm_pitch=0.28,
        has_wrench=False,
    )

    # 7. Clean Cantilevered Concentric Green Circular Landing Pad (NO wooden crane!)
    _build_landing_pad(col, mats)

    return col


if __name__ == "__main__":
    os.makedirs(GLB_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    out_glb = os.path.join(GLB_DIR, "BioFoundry.glb")
    exported_count = export_collection_glb("BioFoundry", out_glb)
    print(f"[BioFoundry] Exported {exported_count} objects -> {out_glb}")
