"""
Swarm Module #11: VolcanicSpire — Standalone Hero Magma Spire & 2 Ridge Cannons.
Built for Blender 3.4.1 -> GLB export for Roblox Clone Tycoon Carved Floating Mountain Hub.

Exposes:
    build() -> creates and populates ONLY the 'VolcanicSpire' collection centered at
               ANCHORS["volcanic_spire"]["center"] = (18.8, 0.5, 10.6), plus
               EXACTLY 2 dark-iron ridge cannons at CANNON_POSITIONS[2] and [3]
               aimed cleanly toward ANCHORS["sky_portal"]["center"] = (29.8, 12.2, 24.5).
"""
import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

_MOD_DIR = os.path.dirname(os.path.abspath(__file__))
if _MOD_DIR not in sys.path:
    sys.path.insert(0, _MOD_DIR)

from layout_spec import (
    ANCHORS,
    CANNON_POSITIONS,
    GLB_DIR,
    get_or_create_collection,
    link_to_collection,
    make_mat,
    set_flat,
    set_smooth,
    export_collection_glb,
)


# ---------------------------------------------------------------------------
# GEOMETRY HELPERS (bmesh, Blender 3.4.1 compatible)
# ---------------------------------------------------------------------------
def _make_mesh_obj(name, bm, mat, col, smooth=False):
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


def _add_cyl(bm, center, r1, r2, depth, segments=16, matrix=None):
    xf = Matrix.Translation(Vector(center))
    if matrix is not None:
        xf = matrix @ xf
    return bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=r1,
        radius2=r2,
        depth=depth,
        matrix=xf,
    )


def _add_sphere(bm, center, radius, u_seg=18, v_seg=12, matrix=None):
    xf = Matrix.Translation(Vector(center))
    if matrix is not None:
        xf = matrix @ xf
    return bmesh.ops.create_uvsphere(
        bm,
        u_segments=u_seg,
        v_segments=v_seg,
        radius=radius,
        matrix=xf,
    )


def _add_lofted_tube(bm, points, radii, segments=8, cap_ends=True, twist=0.0):
    """Lofts a tube/ribbon along a 3D polyline using parallel-transport-like frames."""
    n = len(points)
    if n < 2:
        return []
    rings = []
    up_ref = Vector((0.0, 0.0, 1.0))
    for i, pt in enumerate(points):
        p = Vector(pt)
        if i == 0:
            tangent = (Vector(points[1]) - p).normalized()
        elif i == n - 1:
            tangent = (p - Vector(points[-2])).normalized()
        else:
            tangent = (Vector(points[i + 1]) - Vector(points[i - 1])).normalized()
        if tangent.length < 1e-6:
            tangent = Vector((0.0, 0.0, 1.0))
        ref = up_ref if abs(tangent.dot(up_ref)) < 0.92 else Vector((1.0, 0.0, 0.0))
        side = tangent.cross(ref).normalized()
        normal = side.cross(tangent).normalized()

        rx, ry = radii[i] if isinstance(radii[i], (tuple, list)) else (radii[i], radii[i])
        t_twist = twist * (i / max(1, n - 1))
        ring = []
        for s in range(segments):
            ang = 2.0 * math.pi * s / segments + t_twist
            offset = side * (math.cos(ang) * rx) + normal * (math.sin(ang) * ry)
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    created_faces = []
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segments):
            sn = (s + 1) % segments
            created_faces.append(bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])))
    if cap_ends:
        created_faces.append(bm.faces.new(rings[0][::-1]))
        created_faces.append(bm.faces.new(rings[-1]))
    return created_faces


def _add_torus(bm, center, major_r, minor_r, major_seg=48, minor_seg=12, matrix=None):
    """Creates a crisp closed torus ring in bmesh."""
    xf = Matrix.Translation(Vector(center))
    if matrix is not None:
        xf = matrix @ xf
    rings = []
    for i in range(major_seg):
        theta = 2.0 * math.pi * i / major_seg
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(minor_seg):
            phi = 2.0 * math.pi * j / minor_seg
            cp, sp = math.cos(phi), math.sin(phi)
            r = major_r + minor_r * cp
            local = Vector((r * ct, r * st, minor_r * sp))
            ring.append(bm.verts.new(xf @ local))
        rings.append(ring)
    for i in range(major_seg):
        inext = (i + 1) % major_seg
        for j in range(minor_seg):
            jnext = (j + 1) % minor_seg
            bm.faces.new((rings[i][j], rings[inext][j], rings[inext][jnext], rings[i][jnext]))


def _add_jagged_rib(bm, cx, cy, z_base, height, base_ang, r_inner_base, r_outer_base,
                    r_inner_top, r_outer_top, width_ang, rng, levels=7, twist_rad=0.0):
    """
    Creates a sharply faceted, asymmetrically jagged obsidian/basalt rock rib
    curving inward as it rises from z_base to z_base + height.
    Cross-section is a 6-point sharp ridge fin (wide inner shoulders, razor outer spine).
    """
    rings = []
    for li in range(levels):
        t = li / (levels - 1)
        # Concave volcanic spire profile tapering sharply upward
        ease = t ** 0.85
        z = z_base + height * t
        ang = base_ang + twist_rad * (t ** 1.15)
        jitter_ang = rng.uniform(-0.04, 0.04) * (1.0 - 0.5 * t)
        a = ang + jitter_ang

        # Notched / stepped jagged silhouette along the outer spine
        notch = 1.0 + rng.uniform(-0.18, 0.24) * math.sin(t * math.pi * 2.5 + rng.uniform(0, 1.5))
        if li == levels - 1:
            # Sharp crystalline peak tip
            r_in = r_inner_top
            r_out = r_outer_top * rng.uniform(0.92, 1.14)
            w = width_ang * 0.22
        else:
            r_in = r_inner_base * (1.0 - ease) + r_inner_top * ease
            r_out = (r_outer_base * (1.0 - ease) + r_outer_top * ease) * notch
            w = width_ang * (1.0 - 0.68 * (t ** 1.1))

        # Slight outward flare right at the rock shelf foot
        if li == 0:
            r_out *= 1.18
            w *= 1.12

        def polar(r, da):
            ca, sa = math.cos(a + da), math.sin(a + da)
            return Vector((cx + r * ca, cy + r * sa, z))

        r_mid = r_in * 0.42 + r_out * 0.58
        r_shoulder = r_in * 0.72 + r_out * 0.28
        # 6-point angular fin cross section (sharp outer crest + beveled sides + inner core hug)
        pts = [
            polar(r_in, -w * 0.55),
            polar(r_shoulder, -w * 0.98 * rng.uniform(0.9, 1.12)),
            polar(r_mid, -w * 0.52),
            polar(r_out, rng.uniform(-w * 0.14, w * 0.14)),
            polar(r_mid, w * 0.52),
            polar(r_shoulder, w * 0.98 * rng.uniform(0.9, 1.12)),
            polar(r_in, w * 0.55),
        ]
        # Vertical micro-jaggedness on intermediate outer spine vertices
        if 0 < li < levels - 1:
            pts[3].z += rng.uniform(-0.16, 0.22)
        rings.append([bm.verts.new(p) for p in pts])

    m = len(rings[0])
    for li in range(levels - 1):
        r0, r1 = rings[li], rings[li + 1]
        for s in range(m):
            sn = (s + 1) % m
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])


# ---------------------------------------------------------------------------
# VOLCANIC SHELF & POOLED MAGMA BASE (Z ~ 10.65)
# ---------------------------------------------------------------------------
def _build_volcanic_shelf(col, cx, cy, fz, mats, rng):
    bm_basalt_dark = bmesh.new()
    bm_basalt_mid = bmesh.new()
    bm_lava_hot = bmesh.new()
    bm_lava_river = bmesh.new()

    # 1. Deep seated basalt foundation disk (sinks to fz - 0.65 so zero floating edge)
    segs = 20
    top_ring = []
    bot_ring = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        # Asymmetrically organic cracked shelf outline (slightly extended on -Y front!)
        front_bias = 0.55 if math.sin(ang) < -0.2 else 0.0
        rad = 3.95 + front_bias + rng.uniform(-0.32, 0.36)
        px = cx + rad * math.cos(ang)
        py = cy + rad * math.sin(ang)
        top_ring.append(bm_basalt_dark.verts.new(Vector((px, py, fz + 0.04 + rng.uniform(-0.03, 0.04)))))
        bot_ring.append(bm_basalt_dark.verts.new(Vector((cx + (rad + 0.35) * math.cos(ang),
                                                         cy + (rad + 0.35) * math.sin(ang),
                                                         fz - 0.62))))
    for i in range(segs):
        inext = (i + 1) % segs
        bm_basalt_dark.faces.new((bot_ring[i], bot_ring[inext], top_ring[inext], top_ring[i]))
    bm_basalt_dark.faces.new(top_ring)
    bm_basalt_dark.faces.new(bot_ring[::-1])

    # 2. Glowing pooled molten lava bed across cracked shelf at Z = fz + 0.05 (10.65)
    # Slightly inset pool disc + radiating magma lake lobes toward -Y front and right
    pool_specs = [
        (0.0, 0.0, 2.38, 0.05),       # Central magma base pool
        (-0.55, -1.65, 1.38, 0.052),  # Front-left lava pool
        (0.72, -1.85, 1.25, 0.054),   # Front-right lava pool
        (-1.75, -0.55, 0.95, 0.051),  # West lobe pool
        (1.68, -0.78, 0.92, 0.053),   # East lobe pool
    ]
    for ox, oy, rad, dz in pool_specs:
        _add_cyl(bm_lava_hot, (cx + ox, cy + oy, fz + dz - 0.035), rad, rad * 0.96, 0.07, segments=18)

    # 3. Raised cracked dark-basalt crust islands over the lava pool (creates authentic fissure cracks!)
    plate_count = 14
    for i in range(plate_count):
        ang = 2.0 * math.pi * i / plate_count + rng.uniform(-0.14, 0.14)
        dist = rng.uniform(2.05, 3.35)
        px = cx + dist * math.cos(ang)
        py = cy + dist * math.sin(ang)
        # Leave clear glowing canyon channel on front -Y face
        if -2.05 < ang < -1.05 or (math.pi * 1.35 < ang < math.pi * 1.65):
            dist += 0.25
        sx = rng.uniform(0.85, 1.48)
        sy = rng.uniform(0.65, 1.22)
        sz = rng.uniform(0.16, 0.34)
        rot = Matrix.Rotation(ang + rng.uniform(-0.35, 0.35), 4, "Z") @ Matrix.Rotation(rng.uniform(-0.08, 0.08), 4, "X")
        xf = Matrix.Translation(Vector((px, py, fz + 0.06 + sz * 0.42))) @ rot @ Matrix.Diagonal((sx, sy, sz, 1.0))
        target_bm = bm_basalt_dark if i % 3 != 0 else bm_basalt_mid
        res = bmesh.ops.create_cube(target_bm, size=1.0, matrix=xf)
        edges = list({e for v in res["verts"] for e in v.link_edges})
        bmesh.ops.bevel(target_bm, geom=edges, offset=0.05, segments=1, affect="EDGES", clamp_overlap=True)

    # 4. Crisp branching glowing magma fissure veins radiating across shelf at Z = 10.65–10.68
    fissure_paths = [
        # Front-center main river spilling out toward hero camera (-Y)
        [(0.0, -1.0, 0.075), (-0.18, -1.85, 0.072), (0.12, -2.65, 0.068), (-0.22, -3.55, 0.064), (0.05, -4.15, 0.058)],
        # Front-left crack
        [(-0.75, -0.95, 0.074), (-1.42, -1.72, 0.070), (-1.92, -2.45, 0.066), (-2.55, -3.15, 0.060)],
        # Front-right crack
        [(0.78, -0.92, 0.074), (1.35, -1.68, 0.070), (2.05, -2.30, 0.066), (2.78, -2.92, 0.060)],
        # Secondary left fork
        [(-1.42, -1.72, 0.069), (-0.98, -2.75, 0.065), (-1.35, -3.65, 0.058)],
        # Secondary right fork
        [(1.35, -1.68, 0.069), (1.05, -2.85, 0.065), (1.42, -3.72, 0.058)],
        # Side-west crack
        [(-1.55, -0.15, 0.072), (-2.55, -0.45, 0.068), (-3.45, -0.15, 0.060)],
        # Side-east crack (stops safely clear of Cannon 3 & Art_Cannon3)
        [(1.55, 0.12, 0.072), (2.48, -0.22, 0.068), (3.18, -0.62, 0.060)],
        # Rear-left & rear-right cracks
        [(-1.12, 1.35, 0.070), (-1.95, 2.25, 0.065), (-2.65, 2.85, 0.058)],
        [(1.08, 1.42, 0.070), (1.88, 2.38, 0.065), (2.45, 3.05, 0.058)],
    ]
    for path in fissure_paths:
        world_pts = [(cx + ox, cy + oy, fz + oz) for ox, oy, oz in path]
        radii = []
        for idx in range(len(path)):
            t = idx / max(1, len(path) - 1)
            w = 0.24 * (1.0 - 0.62 * t)
            radii.append((w, 0.042))
        _add_lofted_tube(bm_lava_river, world_pts, radii, segments=6, cap_ends=True)

    # 5. Low jagged volcanic rim boulders framing the cracked shelf
    for i in range(10):
        ang = 2.0 * math.pi * i / 10.0 + rng.uniform(-0.18, 0.18)
        # Keep clear of front-center river mouth and cannons (+X/-Y)
        dist = rng.uniform(3.15, 3.85)
        bx = cx + dist * math.cos(ang)
        by = cy + dist * math.sin(ang)
        # Avoid crowding Cannon 3 at (22.6, -1.2)
        if (Vector((bx, by)) - Vector((CANNON_POSITIONS[2][0], CANNON_POSITIONS[2][1]))).length < 1.85:
            continue
        _add_jagged_rib(
            bm_basalt_dark if i % 2 == 0 else bm_basalt_mid,
            cx, cy, fz - 0.05,
            height=rng.uniform(0.95, 2.15),
            base_ang=ang,
            r_inner_base=dist - 0.65,
            r_outer_base=dist + 0.35,
            r_inner_top=dist - 0.55,
            r_outer_top=dist - 0.12,
            width_ang=rng.uniform(0.18, 0.26),
            rng=rng,
            levels=4,
            twist_rad=rng.uniform(-0.08, 0.08),
        )

    _make_mesh_obj("VolcanicSpire_Shelf_Dark", bm_basalt_dark, mats["basalt_dark"], col, smooth=False)
    _make_mesh_obj("VolcanicSpire_Shelf_Mid", bm_basalt_mid, mats["basalt_mid"], col, smooth=False)
    _make_mesh_obj("VolcanicSpire_Lava_Pools", bm_lava_hot, mats["lava_hot"], col, smooth=True)
    _make_mesh_obj("VolcanicSpire_Lava_Fissures", bm_lava_river, mats["lava_river"], col, smooth=True)


# ---------------------------------------------------------------------------
# JAGGED DARK-BASALT SPIRE, INNER MAGMA CORE & LAVA RIVERS (Z = 10.6 -> 17.6)
# ---------------------------------------------------------------------------
def _build_spire_body(col, cx, cy, fz, mats, rng):
    bm_dark = bmesh.new()
    bm_mid = bmesh.new()
    bm_metal = bmesh.new()
    bm_gold = bmesh.new()
    bm_core = bmesh.new()
    bm_lava = bmesh.new()

    spire_h = 7.0  # Z = 10.6 -> 17.6

    # 1. Inner carved molten magma core (tapered, subtly twisted, glowing fiercely between ribs)
    core_levels = 12
    core_segs = 14
    core_rings = []
    for li in range(core_levels):
        t = li / (core_levels - 1)
        z = fz + 0.05 + (spire_h - 0.15) * t
        # Slightly wider molten belly at bottom, tapering sharply to fiery throat at top
        base_r = 1.82 * ((1.0 - t) ** 0.72) + 0.34
        twist = 0.55 * t
        ring = []
        for s in range(core_segs):
            ang = 2.0 * math.pi * s / core_segs + twist
            # Subtle vertical magma ridges carved along core
            flute = 1.0 + 0.12 * math.sin(ang * 5.0 + t * 3.0) + rng.uniform(-0.04, 0.04)
            r = base_r * flute
            ring.append(bm_core.verts.new(Vector((cx + r * math.cos(ang), cy + r * math.sin(ang), z))))
        core_rings.append(ring)
    for li in range(core_levels - 1):
        r0, r1 = core_rings[li], core_rings[li + 1]
        for s in range(core_segs):
            sn = (s + 1) % core_segs
            bm_core.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    bm_core.faces.new(core_rings[0][::-1])
    bm_core.faces.new(core_rings[-1])

    # 2. Primary clustered, sharply faceted, asymmetrically jagged obsidian/basalt rock ribs
    # Arranged with wider dramatic lava-revealing channels facing the -Y hero camera!
    primary_ribs = [
        # (angle_deg, height, r_in_base, r_out_base, r_in_top, r_out_top, width_ang, twist)
        (-138, 6.85, 1.38, 2.75, 0.48, 0.92, 0.25,  0.14),  # Front-left hero rib
        (-102, 5.95, 1.32, 2.65, 0.52, 0.88, 0.22, -0.10),  # Front-left-center jagged buttress
        ( -62, 6.65, 1.35, 2.82, 0.48, 0.95, 0.24,  0.12),  # Front-right hero rib
        ( -24, 7.05, 1.42, 2.90, 0.46, 0.96, 0.26, -0.14),  # Right-front main spire rib
        (  16, 6.75, 1.38, 2.70, 0.46, 0.90, 0.24,  0.10),  # East rib
        (  56, 7.12, 1.40, 2.82, 0.45, 0.92, 0.25, -0.12),  # Rear-right tall horn rib
        ( 100, 6.90, 1.38, 2.76, 0.48, 0.90, 0.26,  0.10),  # Rear peak rib
        ( 142, 6.70, 1.36, 2.72, 0.46, 0.88, 0.24, -0.14),  # Rear-left rib
        ( 178, 6.95, 1.40, 2.85, 0.46, 0.92, 0.25,  0.12),  # West hero rib
    ]
    for idx, (deg, h, rib_in_b, rib_out_b, rib_in_t, rib_out_t, wa, tw) in enumerate(primary_ribs):
        target_bm = bm_dark if idx % 3 != 1 else bm_mid
        _add_jagged_rib(
            target_bm, cx, cy, fz - 0.12, h,
            math.radians(deg), rib_in_b, rib_out_b, rib_in_t, rib_out_t,
            wa, rng, levels=8, twist_rad=tw,
        )

    # 3. Secondary asymmetric jagged flanking buttress shards (lower-mid tiers)
    secondary_shards = [
        (-158, 3.85, 1.95, 3.25, 1.15, 1.65, 0.22, -0.08),
        (-118, 3.30, 1.85, 3.12, 1.22, 1.62, 0.19,  0.06),
        ( -82, 2.75, 1.82, 3.05, 1.28, 1.65, 0.18, -0.05),
        ( -42, 3.95, 1.92, 3.32, 1.18, 1.70, 0.21,  0.09),
        (  -4, 3.55, 1.90, 3.18, 1.20, 1.62, 0.20, -0.06),
        (  38, 4.10, 1.95, 3.25, 1.15, 1.68, 0.22,  0.08),
        (  80, 3.60, 1.90, 3.15, 1.20, 1.62, 0.21, -0.07),
        ( 122, 4.25, 1.95, 3.30, 1.12, 1.66, 0.23,  0.09),
        ( 162, 3.45, 1.88, 3.10, 1.18, 1.60, 0.20, -0.06),
    ]
    for idx, (deg, h, r_ib, r_ob, r_it, r_ot, wa, tw) in enumerate(secondary_shards):
        target_bm = bm_mid if idx % 2 == 0 else bm_dark
        _add_jagged_rib(
            target_bm, cx, cy, fz - 0.18, h,
            math.radians(deg), r_ib, r_ob, r_it, r_ot,
            wa, rng, levels=5, twist_rad=tw,
        )

    # 4. Ornate dark-obsidian & gold forged retaining clasps encircling the spire
    band_specs = [
        (0.55, 2.48, 2.38, 0.28, 0.08),   # Lower base band
        (2.45, 1.88, 1.80, 0.22, 0.07),   # Mid collar band
        (4.85, 1.22, 1.14, 0.20, 0.065),  # Upper throat band
    ]
    for bz, r1, r2, bh, gold_h in band_specs:
        _add_cyl(bm_metal, (cx, cy, fz + bz), r1, r2, bh, segments=9)
        _add_cyl(bm_gold, (cx, cy, fz + bz + bh * 0.5 + gold_h * 0.4), r2 + 0.03, r2 + 0.02, gold_h, segments=9)
        _add_cyl(bm_gold, (cx, cy, fz + bz - bh * 0.5 - gold_h * 0.4), r1 + 0.03, r1 + 0.02, gold_h, segments=9)
        # Raised gold buckle bosses between basalt ribs
        for k in range(6):
            a = math.radians(-120 + k * 60)
            bx = cx + (r1 + 0.05) * math.cos(a)
            by = cy + (r1 + 0.05) * math.sin(a)
            xf = Matrix.Translation(Vector((bx, by, fz + bz))) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((0.14, 0.26, bh * 1.12, 1.0))
            bmesh.ops.create_cube(bm_gold, size=1.0, matrix=xf)

    # 5. Glowing orange-red molten lava rivers winding organically down the visible -Y face & sides!
    river_angles_deg = [-90, -120, -45, -160, 0, 75, 155]
    for ridx, base_deg in enumerate(river_angles_deg):
        is_hero_front = base_deg in (-90, -120, -45)
        pts = []
        radii = []
        steps = 11
        for si in range(steps):
            t = si / (steps - 1)  # 0 = top throat, 1 = spilling onto cracked shelf
            z = fz + 6.75 * (1.0 - t) + 0.09 * t
            # Organic S-curve meander around basalt ribs
            meander = math.sin(t * math.pi * 2.2 + ridx * 1.3) * (0.20 if is_hero_front else 0.14)
            ang = math.radians(base_deg) + meander
            # Hugging just outside the magma core so lava visibly pours between dark ribs
            base_rad = (0.58 + 1.55 * (t ** 0.85))
            if is_hero_front:
                base_rad += 0.22 * (1.0 - 0.35 * t)
            if t > 0.82:
                # Flare out horizontally onto shelf at Z = 10.65
                spill = (t - 0.82) / 0.18
                base_rad += spill * (1.15 if is_hero_front else 0.75)
                z = fz + 0.09 + (1.0 - spill) * 0.45
            pts.append((cx + base_rad * math.cos(ang), cy + base_rad * math.sin(ang), z))
            w = (0.14 + 0.20 * t) * (1.28 if is_hero_front else 0.92)
            d = 0.09 + 0.05 * t
            radii.append((w, d))
        _add_lofted_tube(bm_lava, pts, radii, segments=7, cap_ends=True)

    _make_mesh_obj("VolcanicSpire_Basalt_Dark", bm_dark, mats["basalt_dark"], col, smooth=False)
    _make_mesh_obj("VolcanicSpire_Basalt_Mid", bm_mid, mats["basalt_mid"], col, smooth=False)
    _make_mesh_obj("VolcanicSpire_Armor_Metal", bm_metal, mats["obsidian_metal"], col, smooth=False)
    _make_mesh_obj("VolcanicSpire_Armor_Gold", bm_gold, mats["gold"], col, smooth=True)
    _make_mesh_obj("VolcanicSpire_Magma_Core", bm_core, mats["lava_hot"], col, smooth=True)
    _make_mesh_obj("VolcanicSpire_Lava_Rivers", bm_lava, mats["lava_river"], col, smooth=True)


# ---------------------------------------------------------------------------
# PRONGED CLAW CRADLE, BLAZING PLASMA ORB & FIERY HALO RING (Z = 18.6)
# ---------------------------------------------------------------------------
def _build_crown_and_orb(col, cx, cy, fz, mats):
    orb_center = Vector((cx, cy, 18.6))
    cradle_z = fz + 6.85  # Z = 17.45

    bm_metal = bmesh.new()
    bm_gold = bmesh.new()
    bm_core = bmesh.new()
    bm_shell = bmesh.new()
    bm_ember = bmesh.new()

    # 1. Forged dark obsidian collar crown seat at top of spire (Z = 17.25 -> 17.65)
    _add_cyl(bm_metal, (cx, cy, cradle_z - 0.12), 1.02, 0.88, 0.36, segments=12)
    _add_cyl(bm_gold, (cx, cy, cradle_z + 0.08), 0.94, 0.98, 0.09, segments=12)
    _add_cyl(bm_gold, (cx, cy, cradle_z - 0.28), 1.08, 1.02, 0.08, segments=12)
    # Recessed inner fiery cup glow under the orb
    _add_cyl(bm_shell, (cx, cy, cradle_z + 0.12), 0.72, 0.78, 0.06, segments=16)

    # 2. EXACTLY 4 sweeping curved dark-obsidian & gold claw prongs embracing the plasma orb
    for i in range(4):
        ang = math.radians(45 + i * 90)
        ca, sa = math.cos(ang), math.sin(ang)
        prong_pts = []
        prong_radii = []
        gold_pts = []
        gold_radii = []
        steps = 11
        for si in range(steps):
            t = si / (steps - 1)
            # Sweeps outward from collar, curves gracefully around orb at Z=18.6, tips pinch slightly inward
            rad = 0.80 + 0.62 * math.sin(t * math.pi * 0.88) - 0.22 * (t ** 2.2)
            z = (cradle_z - 0.05) + 2.38 * (t ** 0.92)
            p = Vector((cx + rad * ca, cy + rad * sa, z))
            prong_pts.append(p)
            rx = 0.18 * (1.0 - 0.78 * (t ** 1.15)) + 0.025
            ry = 0.13 * (1.0 - 0.78 * (t ** 1.15)) + 0.02
            prong_radii.append((rx, ry))

            # Inlaid gold spine running cleanly along the outer edge of each curved prong
            gp = Vector((cx + (rad + rx * 0.62) * ca, cy + (rad + rx * 0.62) * sa, z))
            gold_pts.append(gp)
            gr = 0.058 * (1.0 - 0.70 * t) + 0.015
            gold_radii.append((gr, gr * 0.75))

        _add_lofted_tube(bm_metal, prong_pts, prong_radii, segments=6, cap_ends=True)
        _add_lofted_tube(bm_gold, gold_pts, gold_radii, segments=6, cap_ends=True)
        # Small glowing claw-tip socket jewel near top curve
        tip_pt = prong_pts[-2] + Vector((0, 0, 0.04))
        _add_sphere(bm_gold, tip_pt, 0.075, u_seg=10, v_seg=8)

    # 3. Blazing glowing orange-gold plasma energy orb at (18.8, 0.5, 18.6)
    _add_sphere(bm_core, orb_center, 0.62, u_seg=28, v_seg=18)
    # Translucent outer fiery plasma aura shell
    _add_sphere(bm_shell, orb_center, 0.88, u_seg=28, v_seg=18)

    # 4. Crisp thin orbiting fiery halo ring (+ thinner counter-tilted secondary arc ring)
    halo_xf1 = Matrix.Translation(orb_center) @ Euler((math.radians(24), math.radians(-18), 0.0)).to_matrix().to_4x4()
    _add_torus(bm_shell, (0, 0, 0), major_r=1.48, minor_r=0.056, major_seg=56, minor_seg=12, matrix=halo_xf1)
    _add_torus(bm_ember, (0, 0, 0), major_r=1.48, minor_r=0.024, major_seg=56, minor_seg=10, matrix=halo_xf1)

    halo_xf2 = Matrix.Translation(orb_center) @ Euler((math.radians(-32), math.radians(26), 0.0)).to_matrix().to_4x4()
    _add_torus(bm_ember, (0, 0, 0), major_r=1.22, minor_r=0.032, major_seg=48, minor_seg=10, matrix=halo_xf2)

    # Orbiting fiery ember diamonds along the main halo ring
    for k in range(8):
        theta = 2.0 * math.pi * k / 8.0
        ep_local = Vector((1.48 * math.cos(theta), 1.48 * math.sin(theta), 0.0))
        ep_world = halo_xf1 @ ep_local
        sz = 0.095 if k % 2 == 0 else 0.068
        xf = Matrix.Translation(ep_world) @ Euler((0.4 * k, 0.7 * k, 0.3 * k)).to_matrix().to_4x4() @ Matrix.Diagonal((sz, sz, sz * 1.45, 1.0))
        bmesh.ops.create_icosphere(bm_core, subdivisions=1, radius=1.0, matrix=xf)

    # Rising stylized volcanic ember sparks floating around the spire throat
    spark_offsets = [
        (-0.85, -1.15, 16.2, 0.065),
        ( 0.92, -0.95, 16.8, 0.055),
        (-0.62, -0.78, 19.7, 0.058),
        ( 0.78, -0.55, 20.1, 0.052),
        ( 0.15, -1.35, 17.9, 0.060),
    ]
    for ox, oy, oz, sr in spark_offsets:
        xf = Matrix.Translation(Vector((cx + ox, cy + oy, oz))) @ Matrix.Diagonal((sr, sr, sr * 1.5, 1.0))
        bmesh.ops.create_icosphere(bm_ember, subdivisions=1, radius=1.0, matrix=xf)

    _make_mesh_obj("VolcanicSpire_Claw_Cradle_Metal", bm_metal, mats["obsidian_metal"], col, smooth=False)
    _make_mesh_obj("VolcanicSpire_Claw_Cradle_Gold", bm_gold, mats["gold"], col, smooth=True)
    _make_mesh_obj("VolcanicSpire_Plasma_Orb_Core", bm_core, mats["plasma_core"], col, smooth=True)
    _make_mesh_obj("VolcanicSpire_Plasma_Orb_Halo", bm_shell, mats["plasma_shell"], col, smooth=True)
    _make_mesh_obj("VolcanicSpire_Plasma_Embers", bm_ember, mats["ember_glow"], col, smooth=True)


# ---------------------------------------------------------------------------
# 2 LARGE DARK-IRON RIDGE CANNONS (matching ObsidianFortress cannons 1:1!)
# ---------------------------------------------------------------------------
def _build_ridge_cannon(col, cannon_num, anchor_pos, target_pos, mats):
    """Builds a dark-iron swivel ridge cannon with stepped carriage, 3 gold bands & flared muzzle."""
    ax, ay, az = anchor_pos
    pivot_z = az + 1.12
    pivot = Vector((ax, ay, pivot_z))
    target = Vector(target_pos)
    aim_vec = (target - pivot).normalized()

    yaw = math.atan2(aim_vec.y, aim_vec.x)
    rot_yaw = Matrix.Rotation(yaw, 4, "Z")

    bm_iron = bmesh.new()
    bm_wood = bmesh.new()
    bm_gold = bmesh.new()
    bm_bore = bmesh.new()
    bm_plinth = bmesh.new()

    # Grounded octagonal basalt/iron masonry plinth skirt dropping 0.65m into the ridge so zero floating
    _add_cyl(bm_plinth, (ax, ay, az - 0.31), 1.38, 1.16, 0.64, segments=8)
    _add_cyl(bm_iron, (ax, ay, az + 0.06), 1.06, 1.02, 0.12, segments=28)
    _add_cyl(bm_bore, (ax, ay, az + 0.13), 0.86, 0.86, 0.04, segments=24)
    _add_cyl(bm_gold, (ax, ay, az + 0.155), 0.24, 0.24, 0.05, segments=18)

    car_origin = Matrix.Translation(Vector((ax, ay, az))) @ rot_yaw

    def car_box(bm, lx, ly, lz, sx, sy, sz, bevel=0.015):
        xf = car_origin @ Matrix.Translation(Vector((lx, ly, lz))) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=xf)
        if bevel > 0.0:
            edges = list({e for v in res["verts"] for e in v.link_edges})
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)

    # Lower swivel sled deck
    car_box(bm_wood, 0.0, 0.0, 0.28, 1.72, 1.18, 0.18, bevel=0.02)
    car_box(bm_iron, 0.0, 0.0, 0.17, 1.76, 1.22, 0.06, bevel=0.01)

    # 4 heavy iron carriage wheels + gold axle hubs seated flush on swivel track top
    for wx in (-0.58, 0.58):
        for wy in (-0.56, 0.56):
            wheel_xf = (
                car_origin
                @ Matrix.Translation(Vector((wx, wy, 0.26)))
                @ Matrix.Rotation(math.pi * 0.5, 4, "X")
            )
            _add_cyl(bm_iron, (0, 0, 0), 0.18, 0.18, 0.14, segments=16, matrix=wheel_xf)
            _add_cyl(bm_gold, (0, 0, 0), 0.075, 0.075, 0.17, segments=12, matrix=wheel_xf)

    # 2 stepped dark-wood side cheek plates rising up to support trunnion pivot
    cheek_steps = [
        (-0.02, 0.49, 1.56, 0.24),
        (-0.08, 0.70, 1.30, 0.22),
        (-0.14, 0.89, 1.02, 0.20),
        (-0.04, 1.05, 0.74, 0.18),
    ]
    for side in (-1.0, 1.0):
        ly = side * 0.46
        for lx, lz, sx, sz in cheek_steps:
            car_box(bm_wood, lx, ly, lz, sx, 0.17, sz, bevel=0.015)
        car_box(bm_iron, 0.28, ly + side * 0.09, 0.72, 0.10, 0.03, 0.62)
        car_box(bm_iron, -0.34, ly + side * 0.09, 0.64, 0.10, 0.03, 0.48)
        for bx, bz in ((0.46, 0.49), (-0.48, 0.49), (0.28, 0.70), (-0.34, 0.70), (0.0, 1.05)):
            bolt_xf = (
                car_origin
                @ Matrix.Translation(Vector((bx, ly + side * 0.10, bz)))
                @ Matrix.Rotation(math.pi * 0.5, 4, "X")
            )
            _add_cyl(bm_gold, (0, 0, 0), 0.042, 0.042, 0.04, segments=10, matrix=bolt_xf)

    # Cross support transom beam beneath breech + trunnion bracket caps
    car_box(bm_wood, -0.45, 0.0, 0.54, 0.34, 0.80, 0.24, bevel=0.015)
    for side in (-1.0, 1.0):
        car_box(bm_iron, 0.0, side * 0.46, 1.16, 0.28, 0.20, 0.10, bevel=0.01)

    # Thick tapered dark-iron barrel aimed EXACTLY toward sky_portal!
    aim_quat = Vector((0.0, 0.0, 1.0)).rotation_difference(aim_vec)
    barrel_xf = Matrix.Translation(pivot) @ aim_quat.to_matrix().to_4x4()

    _add_cyl(bm_iron, (0, 0, -0.35), 0.50, 0.43, 1.60, segments=24, matrix=barrel_xf)
    _add_cyl(bm_iron, (0, 0, +1.15), 0.43, 0.35, 1.44, segments=24, matrix=barrel_xf)

    # Rounded rear breech cap & cascabel knob
    _add_sphere(bm_iron, (0, 0, -1.14), 0.49, u_seg=18, v_seg=10, matrix=barrel_xf)
    _add_cyl(bm_gold, (0, 0, -1.48), 0.18, 0.22, 0.12, segments=16, matrix=barrel_xf)
    _add_sphere(bm_iron, (0, 0, -1.62), 0.16, u_seg=14, v_seg=10, matrix=barrel_xf)

    # Side trunnion pins
    trun_xf = barrel_xf @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    _add_cyl(bm_iron, (0, 0, 0), 0.115, 0.115, 1.18, segments=14, matrix=trun_xf)

    # EXACTLY 3 raised gold reinforcing bands spaced along the barrel
    gold_bands = [
        (-0.72, 0.545, 0.535, 0.16),
        (+0.18, 0.490, 0.478, 0.15),
        (+1.10, 0.432, 0.420, 0.14),
    ]
    for bz, r1, r2, bh in gold_bands:
        _add_cyl(bm_gold, (0, 0, bz), r1, r2, bh, segments=24, matrix=barrel_xf)

    # Flared muzzle ring + recessed dark bore disk
    _add_cyl(bm_iron, (0, 0, +1.92), 0.36, 0.50, 0.24, segments=24, matrix=barrel_xf)
    _add_cyl(bm_iron, (0, 0, +2.10), 0.50, 0.47, 0.16, segments=24, matrix=barrel_xf)
    _add_cyl(bm_bore, (0, 0, +2.16), 0.25, 0.25, 0.08, segments=20, matrix=barrel_xf)

    tag = f"VolcanicSpire_Cannon{cannon_num}"
    _make_mesh_obj(f"{tag}_Plinth", bm_plinth, mats["basalt_dark"], col, smooth=False)
    _make_mesh_obj(f"{tag}_Iron", bm_iron, mats["iron_cannon"], col, smooth=True)
    _make_mesh_obj(f"{tag}_Wood", bm_wood, mats["wood_carriage"], col, smooth=False)
    _make_mesh_obj(f"{tag}_Gold", bm_gold, mats["gold"], col, smooth=True)
    _make_mesh_obj(f"{tag}_Bore", bm_bore, mats["bore_dark"], col, smooth=True)


# ---------------------------------------------------------------------------
# MAIN BUILD FUNCTION
# ---------------------------------------------------------------------------
def build():
    col = get_or_create_collection("VolcanicSpire")
    rng = random.Random(1105)

    cx, cy, fz = ANCHORS["volcanic_spire"]["center"]
    portal_pos = ANCHORS["sky_portal"]["center"]

    mats = {
        "basalt_dark":    make_mat("VS_Basalt_Dark",    (0.11, 0.10, 0.12), roughness=0.86, metallic=0.08),
        "basalt_mid":     make_mat("VS_Basalt_Mid",     (0.19, 0.16, 0.17), roughness=0.82, metallic=0.05),
        "obsidian_metal": make_mat("VS_Obsidian_Metal", (0.09, 0.08, 0.11), roughness=0.32, metallic=0.78),
        "gold":           make_mat("VS_Gold_Trim",      (0.95, 0.72, 0.18), roughness=0.26, metallic=0.88),
        "iron_cannon":    make_mat("VS_Iron_Cannon",    (0.16, 0.16, 0.19), roughness=0.38, metallic=0.82),
        "wood_carriage":  make_mat("VS_Wood_Carriage",  (0.22, 0.14, 0.09), roughness=0.76, metallic=0.0),
        "bore_dark":      make_mat("VS_Bore_Dark",      (0.03, 0.03, 0.03), roughness=0.95, metallic=0.10),
        "lava_river":     make_mat(
            "VS_Lava_River",
            (1.00, 0.24, 0.03),
            roughness=0.35,
            metallic=0.0,
            emission_color=(1.00, 0.28, 0.04),
            emission_strength=2.2,
        ),
        "lava_hot":       make_mat(
            "VS_Lava_Hot",
            (1.00, 0.56, 0.08),
            roughness=0.28,
            metallic=0.0,
            emission_color=(1.00, 0.58, 0.08),
            emission_strength=2.2,
        ),
        "plasma_core":    make_mat(
            "VS_Plasma_Core",
            (1.00, 0.90, 0.45),
            roughness=0.10,
            metallic=0.0,
            emission_color=(1.00, 0.86, 0.35),
            emission_strength=4.5,
        ),
        "plasma_shell":   make_mat(
            "VS_Plasma_Shell",
            (1.00, 0.52, 0.06),
            roughness=0.15,
            metallic=0.0,
            emission_color=(1.00, 0.48, 0.06),
            emission_strength=3.0,
            alpha=0.58,
        ),
        "ember_glow":     make_mat(
            "VS_Ember_Glow",
            (1.00, 0.72, 0.14),
            roughness=0.20,
            metallic=0.0,
            emission_color=(1.00, 0.68, 0.12),
            emission_strength=3.2,
        ),
    }

    _build_volcanic_shelf(col, cx, cy, fz, mats, rng)
    _build_spire_body(col, cx, cy, fz, mats, rng)
    _build_crown_and_orb(col, cx, cy, fz, mats)

    # EXACTLY 2 dark-iron lower-right ridge cannons aimed toward sky_portal
    _build_ridge_cannon(col, 3, CANNON_POSITIONS[2], portal_pos, mats)
    _build_ridge_cannon(col, 4, CANNON_POSITIONS[3], portal_pos, mats)

    return col


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(GLB_DIR, exist_ok=True)
    build()
    out_glb = os.path.join(GLB_DIR, "VolcanicSpire.glb")
    exported = export_collection_glb("VolcanicSpire", out_glb)
    print(f"[VolcanicSpire] Exported {exported} objects -> {out_glb}")
