"""
Module 03: CloningBay — Standalone Hero Building (Round 5 Swarm)
Builds the ornate gold-ribbed glass dome, curved back stone bulkhead,
4 flanking cyan cylindrical vats + 1 elevated central Mega-Bay (each with
gold caps, brass stanchions, glowing cyan liquid core, and suspended blocky
clone silhouette), tiled stone floor apron, and flat inlaid cyan conduits.

Exports ONLY the `CloningBay` collection to `GLB_DIR/CloningBay.glb`.
ZERO CURVE bevel objects (all curved ribs/rings are explicit lofted bmesh).
Blender 3.4.1 compatible.
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix

# Ensure sibling layout_spec is importable when run standalone via Blender CLI
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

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
# EXPLICIT BMESH HELPERS (twist-free, pinch-free, Blender 3.4.1 safe)
# ---------------------------------------------------------------------------

def _new_mesh_obj(name, bm, mat, col, smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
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


def _make_lofted_tube(name, points, up_hints, profile_pts, mat, col, closed=False, smooth=True):
    """
    Lofts an explicit 2D cross-section profile along a 3D polyline using
    explicit normal/binormal frames (ZERO curve bevel twist/pinch).

    points: list of Vector
    up_hints: list of Vector (unit reference normal pointing radially outward or +Z)
    profile_pts: list of (u, v) offsets in local (normal, binormal) plane
    """
    bm = bmesh.new()
    n_pts = len(points)
    n_prof = len(profile_pts)
    rings = []

    for i in range(n_pts):
        if closed:
            t = (points[(i + 1) % n_pts] - points[(i - 1) % n_pts]).normalized()
        elif i == 0:
            t = (points[1] - points[0]).normalized()
        elif i == n_pts - 1:
            t = (points[-1] - points[-2]).normalized()
        else:
            t = (points[i + 1] - points[i - 1]).normalized()

        hint = up_hints[i].normalized()
        # Orthogonalize hint against tangent
        n_vec = hint - t * hint.dot(t)
        if n_vec.length < 1e-5:
            fallback = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
            n_vec = fallback - t * fallback.dot(t)
        n_vec.normalize()
        b_vec = t.cross(n_vec).normalized()

        ring = []
        p = points[i]
        for u, v in profile_pts:
            co = p + n_vec * u + b_vec * v
            ring.append(bm.verts.new(co))
        rings.append(ring)

    seg_count = n_pts if closed else n_pts - 1
    for i in range(seg_count):
        r0 = rings[i]
        r1 = rings[(i + 1) % n_pts]
        for j in range(n_prof):
            jn = (j + 1) % n_prof
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    if not closed:
        bm.faces.new(reversed(rings[0]))
        bm.faces.new(rings[-1])

    return _new_mesh_obj(name, bm, mat, col, smooth=smooth)


def _oct_profile(rx, ry=None):
    """Clean octagonal/chamfered cross-section in local (normal, binormal) plane."""
    if ry is None:
        ry = rx
    s = 0.7071
    return [
        (rx, 0.0), (rx * s, ry * s), (0.0, ry), (-rx * s, ry * s),
        (-rx, 0.0), (-rx * s, -ry * s), (0.0, -ry), (rx * s, -ry * s),
    ]


def _beveled_rect_profile(half_n, half_b, chamfer=0.05):
    """Architectural molded rib cross-section."""
    hn, hb, c = half_n, half_b, min(chamfer, half_n * 0.45, half_b * 0.45)
    return [
        (hn - c, -hb), (hn, -hb + c),
        (hn, hb - c), (hn - c, hb),
        (-hn + c, hb), (-hn, hb - c),
        (-hn, -hb + c), (-hn + c, -hb),
    ]


def _make_cylinder(name, center, radius, height, segments, mat, col, z_base=True, smooth=True):
    bm = bmesh.new()
    z_shift = height * 0.5 if z_base else 0.0
    m = Matrix.Translation((center[0], center[1], center[2] + z_shift))
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=height,
        matrix=m,
    )
    return _new_mesh_obj(name, bm, mat, col, smooth=smooth)


def _make_frustum(name, center, r1, r2, height, segments, mat, col, smooth=True):
    bm = bmesh.new()
    m = Matrix.Translation((center[0], center[1], center[2] + height * 0.5))
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=r1,
        radius2=r2,
        depth=height,
        matrix=m,
    )
    return _new_mesh_obj(name, bm, mat, col, smooth=smooth)


def _make_box(name, center, size, mat, col, bevel_width=0.0, rot_euler=None):
    bm = bmesh.new()
    sx, sy, sz = size
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
    if bevel_width > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_width,
            segments=2,
            affect="EDGES",
            clamp_overlap=True,
        )
    if rot_euler is not None:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(rot_euler[2], 3, "Z"))
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(rot_euler[1], 3, "Y"))
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(rot_euler[0], 3, "X"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)
    return _new_mesh_obj(name, bm, mat, col, smooth=False)


def _make_flat_ribbon(name, centerline_xy, half_width, z_bottom, z_top, mat, col):
    """Builds a clean flat inlaid ribbon strip with exact top & bottom Z (no Z-fighting)."""
    bm = bmesh.new()
    n = len(centerline_xy)
    top_l, top_r, bot_l, bot_r = [], [], [], []
    for i in range(n):
        p = Vector((centerline_xy[i][0], centerline_xy[i][1], 0.0))
        if i == 0:
            t = Vector((centerline_xy[1][0] - centerline_xy[0][0], centerline_xy[1][1] - centerline_xy[0][1], 0.0))
        elif i == n - 1:
            t = Vector((centerline_xy[-1][0] - centerline_xy[-2][0], centerline_xy[-1][1] - centerline_xy[-2][1], 0.0))
        else:
            t = Vector((centerline_xy[i + 1][0] - centerline_xy[i - 1][0], centerline_xy[i + 1][1] - centerline_xy[i - 1][1], 0.0))
        t.normalize()
        perp = Vector((-t.y, t.x, 0.0))
        pl = p + perp * half_width
        pr = p - perp * half_width
        top_l.append(bm.verts.new((pl.x, pl.y, z_top)))
        top_r.append(bm.verts.new((pr.x, pr.y, z_top)))
        bot_l.append(bm.verts.new((pl.x, pl.y, z_bottom)))
        bot_r.append(bm.verts.new((pr.x, pr.y, z_bottom)))

    for i in range(n - 1):
        # Top
        bm.faces.new((top_r[i], top_r[i + 1], top_l[i + 1], top_l[i]))
        # Bottom
        bm.faces.new((bot_l[i], bot_l[i + 1], bot_r[i + 1], bot_r[i]))
        # Sides
        bm.faces.new((bot_r[i], bot_r[i + 1], top_r[i + 1], top_r[i]))
        bm.faces.new((top_l[i], top_l[i + 1], bot_l[i + 1], bot_l[i]))

    bm.faces.new((bot_l[0], bot_r[0], top_r[0], top_l[0]))
    bm.faces.new((top_l[-1], top_r[-1], bot_r[-1], bot_l[-1]))
    return _new_mesh_obj(name, bm, mat, col, smooth=False)


def _make_annulus(name, center_xy, r_in, r_out, z_bottom, z_top, segments, mat, col):
    bm = bmesh.new()
    cx, cy = center_xy
    ti, to, bi, bo = [], [], [], []
    for i in range(segments):
        a = (2.0 * math.pi * i) / segments
        ca, sa = math.cos(a), math.sin(a)
        ti.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z_top)))
        to.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z_top)))
        bi.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z_bottom)))
        bo.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z_bottom)))
    for i in range(segments):
        jn = (i + 1) % segments
        bm.faces.new((ti[i], to[i], to[jn], ti[jn]))
        bm.faces.new((bi[jn], bo[jn], bo[i], bi[i]))
        bm.faces.new((to[i], bo[i], bo[jn], to[jn]))
        bm.faces.new((bi[i], ti[i], ti[jn], bi[jn]))
    return _new_mesh_obj(name, bm, mat, col, smooth=True)


# ---------------------------------------------------------------------------
# MATERIALS
# ---------------------------------------------------------------------------

def _init_materials():
    return {
        "gold": make_mat(
            "CB_Gold", (0.94, 0.72, 0.18), roughness=0.22, metallic=0.88
        ),
        "brass": make_mat(
            "CB_Brass", (0.78, 0.56, 0.18), roughness=0.30, metallic=0.82
        ),
        "gold_dark": make_mat(
            "CB_GoldDark", (0.48, 0.36, 0.14), roughness=0.42, metallic=0.72
        ),
        "stone_main": make_mat(
            "CB_StoneMain", (0.58, 0.55, 0.50), roughness=0.78, metallic=0.04
        ),
        "stone_alt": make_mat(
            "CB_StoneAlt", (0.52, 0.50, 0.46), roughness=0.82, metallic=0.04
        ),
        "stone_dark": make_mat(
            "CB_StoneDark", (0.34, 0.34, 0.36), roughness=0.80, metallic=0.08
        ),
        "stone_trim": make_mat(
            "CB_StoneTrim", (0.68, 0.64, 0.56), roughness=0.68, metallic=0.05
        ),
        "dome_glass": make_mat(
            "CB_DomeGlass",
            (0.32, 0.86, 0.98),
            roughness=0.06,
            metallic=0.10,
            alpha=0.28,
            transmission=0.15,
            emission_color=(0.14, 0.72, 0.95),
            emission_strength=0.12,
        ),
        "vat_glass": make_mat(
            "CB_VatGlass",
            (0.50, 0.94, 1.00),
            roughness=0.05,
            metallic=0.10,
            alpha=0.26,
            transmission=0.12,
        ),
        "cyan_liquid": make_mat(
            "CB_CyanLiquid",
            (0.05, 0.82, 0.98),
            roughness=0.18,
            metallic=0.0,
            emission_color=(0.06, 0.88, 1.00),
            emission_strength=1.8,
        ),
        "cyan_conduit": make_mat(
            "CB_CyanConduit",
            (0.08, 0.88, 1.00),
            roughness=0.20,
            metallic=0.0,
            emission_color=(0.10, 0.92, 1.00),
            emission_strength=1.8,
        ),
        "clone_body": make_mat(
            "CB_CloneSilhouette",
            (0.24, 0.44, 0.54),
            roughness=0.45,
            metallic=0.15,
            emission_color=(0.18, 0.58, 0.74),
            emission_strength=0.35,
        ),
        "bubble": make_mat(
            "CB_Bubble",
            (0.75, 0.98, 1.00),
            roughness=0.10,
            metallic=0.0,
            emission_color=(0.65, 0.98, 1.00),
            emission_strength=1.2,
        ),
    }


# ---------------------------------------------------------------------------
# COMPONENT BUILDERS
# ---------------------------------------------------------------------------

def _build_floor_apron(col, mats):
    """
    Tiled stone floor apron across X in [-8.2, 8.2], Y in [-21.4, -8.8].
    Deck top strictly at z = 0.0, underside down to z = -1.2.
    Zero Z-fighting, zero raised curbs cutting across button/clone zones.
    """
    x0, x1 = -8.2, 8.2
    y0, y1 = -21.4, -8.8
    w = x1 - x0
    d = y1 - y0
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5

    # Solid structural stone foundation slab (top sits at z = -0.04 under tiles)
    _make_box(
        "CB_ApronFoundation",
        (cx, cy, -0.62),
        (w, d, 1.16),
        mats["stone_dark"],
        col,
        bevel_width=0.08,
    )

    # Subtle outer bevel lip around perimeter (sits flush at z = 0.0, never raised)
    _make_box(
        "CB_ApronBorderBase",
        (cx, cy, -0.22),
        (w + 0.36, d + 0.36, 0.36),
        mats["stone_dark"],
        col,
        bevel_width=0.06,
    )

    # Subtle chamfered stone tile grid (top strictly at z = 0.0!)
    # Combined into two meshes (main & alt) to keep draw calls clean & fast
    bm_a = bmesh.new()
    bm_b = bmesh.new()
    cols = 10
    rows = 8
    tx = w / cols
    ty = d / rows
    gap = 0.045
    tile_h = 0.06
    tile_cz = -tile_h * 0.5  # top strictly at 0.0!

    for ix in range(cols):
        for iy in range(rows):
            tcx = x0 + (ix + 0.5) * tx
            tcy = y0 + (iy + 0.5) * ty
            bm = bm_a if (ix + iy) % 2 == 0 else bm_b
            b_sub = bmesh.new()
            bmesh.ops.create_cube(
                b_sub,
                size=1.0,
                matrix=Matrix.Diagonal((tx - gap, ty - gap, tile_h, 1.0)),
            )
            bmesh.ops.bevel(
                b_sub,
                geom=list(b_sub.edges),
                offset=0.022,
                segments=1,
                affect="EDGES",
                clamp_overlap=True,
            )
            bmesh.ops.translate(b_sub, verts=b_sub.verts, vec=(tcx, tcy, tile_cz))
            # Merge into batch bmesh
            vert_map = {}
            for v in b_sub.verts:
                vert_map[v.index] = bm.verts.new(v.co)
            for f in b_sub.faces:
                bm.faces.new([vert_map[v.index] for v in f.verts])
            b_sub.free()

    _new_mesh_obj("CB_FloorTiles_A", bm_a, mats["stone_main"], col, smooth=False)
    _new_mesh_obj("CB_FloorTiles_B", bm_b, mats["stone_alt"], col, smooth=False)


def _build_inlaid_conduits(col, mats):
    """
    Flat inlaid glowing cyan floor conduit ribbons at z = 0.015 with thin dark
    brass/gold channel borders at z = 0.008 (ZERO raised bulky pipes!).
    """
    pad_xy = (0.0, -14.8)
    z_bot_trim, z_top_trim = 0.001, 0.009
    z_bot_glow, z_top_glow = 0.002, 0.015

    # Central luminous pad in front of Mega-Bay
    _make_cylinder("CB_ConduitPad_Trim", (pad_xy[0], pad_xy[1], z_bot_trim), 1.24, z_top_trim - z_bot_trim, 32, mats["gold_dark"], col)
    _make_annulus("CB_ConduitPad_GoldRing", pad_xy, 1.02, 1.18, 0.002, 0.014, 32, mats["gold"], col)
    _make_annulus("CB_ConduitPad_GlowRing", pad_xy, 0.68, 0.98, z_bot_glow, z_top_glow, 32, mats["cyan_conduit"], col)
    _make_cylinder("CB_ConduitPad_Core", (pad_xy[0], pad_xy[1], z_bot_glow), 0.42, z_top_glow - z_bot_glow, 24, mats["cyan_conduit"], col)

    # Radial spokes from central pad to all 4 flanking vats + central Mega-Bay
    vat_targets = [
        ("MegaBay", (0.0, -11.0)),
        ("Vat_L_In", (-2.0, -11.4)),
        ("Vat_R_In", (2.0, -11.4)),
        ("Vat_L_Out", (-3.8, -12.8)),
        ("Vat_R_Out", (3.8, -12.8)),
    ]
    for label, tgt in vat_targets:
        pts = [pad_xy, tgt]
        _make_flat_ribbon(f"CB_Conduit_{label}_Trim", pts, 0.19, z_bot_trim, z_top_trim, mats["gold_dark"], col)
        _make_flat_ribbon(f"CB_Conduit_{label}_Glow", pts, 0.10, z_bot_glow, z_top_glow, mats["cyan_conduit"], col)

    # Straight front trunk running to Y = -21.2 right between front buttons (x=-2.2, +2.2)
    front_pts = [pad_xy, (0.0, -21.2)]
    _make_flat_ribbon("CB_Conduit_Front_Trim", front_pts, 0.28, z_bot_trim, z_top_trim, mats["gold_dark"], col)
    _make_flat_ribbon("CB_Conduit_Front_Glow", front_pts, 0.15, z_bot_glow, z_top_glow, mats["cyan_conduit"], col)
    # Double side accent strips flanking main front trunk
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        ax = sgn * 0.42
        accent_pts = [(ax, -16.1), (ax, -21.2)]
        _make_flat_ribbon(f"CB_Conduit_FrontAccent_{side}", accent_pts, 0.045, z_bot_glow, z_top_glow, mats["cyan_conduit"], col)

    # Leftward trunk curving smoothly straight toward T1 Green (-5.0, -15.5)
    left_pts = []
    p0 = Vector((-1.15, -14.8))
    p1 = Vector((-2.4, -14.85))
    p2 = Vector((-3.8, -15.15))
    p3 = Vector((-5.0, -15.5))
    for i in range(15):
        t = i / 14.0
        mt = 1.0 - t
        p = (mt ** 3) * p0 + 3 * (mt ** 2) * t * p1 + 3 * mt * (t ** 2) * p2 + (t ** 3) * p3
        left_pts.append((p.x, p.y))
    _make_flat_ribbon("CB_Conduit_LeftT1_Trim", left_pts, 0.24, z_bot_trim, z_top_trim, mats["gold_dark"], col)
    _make_flat_ribbon("CB_Conduit_LeftT1_Glow", left_pts, 0.12, z_bot_glow, z_top_glow, mats["cyan_conduit"], col)


def _build_back_bulkhead(center, R, col, mats):
    """
    Solid curved back stone bulkhead behind the vats (Y ≈ -8.75 at apex, inner radius 5.45,
    outer radius 6.18) with stepped gold cornice band. Never overlaps any vat!
    """
    cx, cy, cz = center
    r_in = 5.45
    r_out = 6.18
    h_wall = 2.65
    segs = 32

    def make_arc_wall(name, r0, r1, z0, z1, a_start, a_end, mat):
        bm = bmesh.new()
        bi, bo, ti, to = [], [], [], []
        for i in range(segs + 1):
            a = a_start + (a_end - a_start) * (i / segs)
            ca, sa = math.cos(a), math.sin(a)
            bi.append(bm.verts.new((cx + r0 * ca, cy + r0 * sa, z0)))
            bo.append(bm.verts.new((cx + r1 * ca, cy + r1 * sa, z0)))
            ti.append(bm.verts.new((cx + r0 * ca, cy + r0 * sa, z1)))
            to.append(bm.verts.new((cx + r1 * ca, cy + r1 * sa, z1)))
        for i in range(segs):
            # Inner face (normals toward dome center)
            bm.faces.new((bi[i + 1], bi[i], ti[i], ti[i + 1]))
            # Outer face
            bm.faces.new((bo[i], bo[i + 1], to[i + 1], to[i]))
            # Top
            bm.faces.new((ti[i], to[i], to[i + 1], ti[i + 1]))
            # Bottom
            bm.faces.new((bi[i + 1], bo[i + 1], bo[i], bi[i]))
        # End caps
        bm.faces.new((bi[0], bo[0], to[0], ti[0]))
        bm.faces.new((bo[-1], bi[-1], ti[-1], to[-1]))
        return _new_mesh_obj(name, bm, mat, col, smooth=False)

    a0, a1 = math.radians(6.0), math.radians(174.0)
    make_arc_wall("CB_BackBulkhead_Wall", r_in, r_out, 0.0, h_wall, a0, a1, mats["stone_main"])
    # Lower recessed stone plinth skirt
    make_arc_wall("CB_BackBulkhead_Skirt", r_in - 0.14, r_out + 0.08, 0.0, 0.42, a0, a1, mats["stone_dark"])
    # Upper stone cornice cap
    make_arc_wall("CB_BackBulkhead_Cornice", r_in - 0.12, r_out + 0.10, h_wall, h_wall + 0.24, a0, a1, mats["stone_trim"])
    # Gold trim strip below cornice
    make_arc_wall("CB_BackBulkhead_GoldTrim", r_in - 0.16, r_out + 0.12, h_wall - 0.14, h_wall + 0.02, a0, a1, mats["gold"])

    # Vertical stone buttress pilasters along rear interior for crisp architectural rhythm
    for deg in (36.0, 63.0, 90.0, 117.0, 144.0):
        a = math.radians(deg)
        px = cx + (r_in - 0.06) * math.cos(a)
        py = cy + (r_in - 0.06) * math.sin(a)
        _make_box(
            f"CB_Bulkhead_Pilaster_{int(deg)}",
            (px, py, h_wall * 0.5),
            (0.28, 0.24, h_wall),
            mats["stone_trim"],
            col,
            bevel_width=0.03,
            rot_euler=(0.0, 0.0, a + math.pi * 0.5),
        )


def _build_dome(center, R, col, mats):
    """
    Ornate Gold-Ribbed Glass Dome (rear hemisphere + wide open front -Y archway).
    ALL ribs & bands built with explicit lofted vertex rings — ZERO curve bevel!
    """
    cx, cy, cz = center
    c_vec = Vector((cx, cy, cz))

    # 1. Translucent cyan-tinted glass hemisphere shell (rear half, az in [0, pi])
    bm = bmesh.new()
    az_segs = 32
    el_segs = 16
    r_glass = R - 0.08
    grid = []
    for ie in range(el_segs + 1):
        phi = (math.pi * 0.5) * (ie / el_segs)
        cp, sp = math.cos(phi), math.sin(phi)
        row = []
        for ia in range(az_segs + 1):
            az = math.pi * (ia / az_segs)
            ca, sa = math.cos(az), math.sin(az)
            co = c_vec + Vector((r_glass * cp * ca, r_glass * cp * sa, r_glass * sp))
            row.append(bm.verts.new(co))
        grid.append(row)

    for ie in range(el_segs):
        for ia in range(az_segs):
            v00 = grid[ie][ia]
            v10 = grid[ie][ia + 1]
            v11 = grid[ie + 1][ia + 1]
            v01 = grid[ie + 1][ia]
            bm.faces.new((v00, v10, v11, v01))

    _new_mesh_obj("CB_DomeGlassShell", bm, mats["dome_glass"], col, smooth=True)

    # 2. Hero Front Open Archway (thick double-molded golden arch rib at Y = cy)
    arch_pts = []
    arch_normals = []
    arch_segs = 36
    for i in range(arch_segs + 1):
        t = math.pi * (i / arch_segs)  # 0 (right +X) -> pi (left -X)
        d = Vector((math.cos(t), 0.0, math.sin(t)))
        arch_pts.append(c_vec + d * R)
        arch_normals.append(d)

    # Outer main ornate golden arch
    _make_lofted_tube(
        "CB_FrontArch_Outer",
        arch_pts,
        arch_normals,
        _beveled_rect_profile(0.28, 0.34, chamfer=0.07),
        mats["gold"],
        col,
        closed=False,
        smooth=False,
    )
    # Inner stepped brass flange
    inner_arch_pts = [c_vec + n * (R - 0.24) for n in arch_normals]
    _make_lofted_tube(
        "CB_FrontArch_Inner",
        inner_arch_pts,
        arch_normals,
        _beveled_rect_profile(0.11, 0.22, chamfer=0.03),
        mats["brass"],
        col,
        closed=False,
        smooth=False,
    )

    # Subtle forward lip accent along the arch rim (clean beveled trim)
    lip_arch_pts = [c_vec + n * (R + 0.14) + Vector((0.0, -0.22, 0.0)) for n in arch_normals]
    _make_lofted_tube(
        "CB_FrontArch_Lip",
        lip_arch_pts,
        arch_normals,
        _oct_profile(0.09, 0.09),
        mats["gold"],
        col,
        closed=False,
        smooth=True,
    )

    # 3. Left & Right massive carved arch base plinths at (-R, cy) and (+R, cy)
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        px = cx + sgn * R
        _make_box(f"CB_ArchPlinth_{side}_Base", (px, cy, 0.35), (1.28, 1.38, 0.70), mats["stone_dark"], col, bevel_width=0.06)
        _make_box(f"CB_ArchPlinth_{side}_Mid", (px, cy, 0.92), (1.06, 1.16, 0.56), mats["stone_trim"], col, bevel_width=0.05)
        _make_box(f"CB_ArchPlinth_{side}_Collar", (px, cy, 1.24), (1.16, 1.24, 0.18), mats["gold"], col, bevel_width=0.04)

    # 4. Radial golden meridian arch ribs across the rear hemisphere
    rib_azimuths_deg = (22.5, 45.0, 67.5, 90.0, 112.5, 135.0, 157.5)
    rib_segs = 22
    rib_prof = _beveled_rect_profile(0.14, 0.13, chamfer=0.035)
    for deg in rib_azimuths_deg:
        az = math.radians(deg)
        ca, sa = math.cos(az), math.sin(az)
        pts, norms = [], []
        for i in range(rib_segs + 1):
            phi = (math.pi * 0.47) * (i / rib_segs)
            cp, sp = math.cos(phi), math.sin(phi)
            n = Vector((cp * ca, cp * sa, sp))
            pts.append(c_vec + n * (R + 0.02))
            norms.append(n)
        _make_lofted_tube(
            f"CB_DomeRib_{int(round(deg))}",
            pts,
            norms,
            rib_prof,
            mats["gold"],
            col,
            closed=False,
            smooth=False,
        )

    # 5. Horizontal curved latitude gold trim bands across rear hemisphere
    band_prof = _beveled_rect_profile(0.10, 0.11, chamfer=0.025)
    for elev_deg in (26.5, 52.0):
        phi = math.radians(elev_deg)
        cp, sp = math.cos(phi), math.sin(phi)
        pts, norms = [], []
        segs = 32
        for i in range(segs + 1):
            az = math.pi * (i / segs)
            ca, sa = math.cos(az), math.sin(az)
            n = Vector((cp * ca, cp * sa, sp))
            pts.append(c_vec + n * (R + 0.02))
            norms.append(n)
        _make_lofted_tube(
            f"CB_DomeBand_{int(round(elev_deg))}",
            pts,
            norms,
            band_prof,
            mats["gold"],
            col,
            closed=False,
            smooth=False,
        )

    # 6. Golden Finial Cap at Dome Crown
    crown_z = cz + R - 0.12
    _make_frustum("CB_Finial_Collar", (cx, cy, crown_z - 0.12), 0.92, 0.72, 0.28, 16, mats["gold"], col, smooth=False)
    _make_frustum("CB_Finial_Dome", (cx, cy, crown_z + 0.14), 0.64, 0.24, 0.42, 16, mats["gold"], col, smooth=True)
    _make_cylinder("CB_Finial_Ring", (cx, cy, crown_z + 0.50), 0.28, 0.12, 16, mats["brass"], col, smooth=True)
    _make_frustum("CB_Finial_Spire", (cx, cy, crown_z + 0.60), 0.16, 0.02, 0.68, 12, mats["gold"], col, smooth=True)
    # Glowing cyan jewel orb at apex collar
    bm_orb = bmesh.new()
    bmesh.ops.create_uvsphere(bm_orb, u_segments=16, v_segments=10, radius=0.19)
    bmesh.ops.translate(bm_orb, verts=bm_orb.verts, vec=(cx, cy, crown_z + 0.72))
    _new_mesh_obj("CB_Finial_Orb", bm_orb, mats["cyan_liquid"], col, smooth=True)


def _build_clone_silhouette(prefix, center_xy, z_mid, scale, col, mats):
    """Builds a dim blocky Roblox-style clone silhouette suspended inside a vat."""
    cx, cy = center_xy
    s = scale
    # Torso
    _make_box(f"{prefix}_Torso", (cx, cy, z_mid + 0.06 * s), (0.38 * s, 0.20 * s, 0.46 * s), mats["clone_body"], col, bevel_width=0.02 * s)
    # Head
    _make_box(f"{prefix}_Head", (cx, cy, z_mid + 0.44 * s), (0.26 * s, 0.24 * s, 0.26 * s), mats["clone_body"], col, bevel_width=0.04 * s)
    # Left & Right Arms (slightly floated outward)
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        _make_box(
            f"{prefix}_Arm_{side}",
            (cx + sgn * 0.28 * s, cy, z_mid + 0.04 * s),
            (0.15 * s, 0.16 * s, 0.42 * s),
            mats["clone_body"],
            col,
            bevel_width=0.02 * s,
        )
    # Left & Right Legs
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        _make_box(
            f"{prefix}_Leg_{side}",
            (cx + sgn * 0.105 * s, cy, z_mid - 0.36 * s),
            (0.16 * s, 0.18 * s, 0.42 * s),
            mats["clone_body"],
            col,
            bevel_width=0.02 * s,
        )


def _build_vat(prefix, pos_xyz, glass_r, vat_h, is_mega, col, mats):
    """
    Builds a single cyan cylindrical cloning vat:
    - ornate chamfered gold metal base & top cap
    - deeply saturated glowing cyan liquid core (Emission Strength = 1.8)
    - translucent glass cylinder shell
    - 4 vertical brass stanchions
    - dim blocky clone silhouette suspended inside
    """
    x, y, z0 = pos_xyz
    cap_r = glass_r + 0.14
    base_h = 0.46 if is_mega else 0.40
    top_h = 0.40 if is_mega else 0.34
    core_z0 = z0 + base_h
    core_h = vat_h - base_h - top_h
    core_r = glass_r * 0.80

    # Ornate chamfered gold base
    _make_frustum(f"{prefix}_BaseStep1", (x, y, z0), cap_r + 0.06, cap_r, base_h * 0.45, 24, mats["gold_dark"], col, smooth=False)
    _make_frustum(f"{prefix}_BaseStep2", (x, y, z0 + base_h * 0.45), cap_r, glass_r + 0.07, base_h * 0.55, 24, mats["gold"], col, smooth=False)
    # Glowing cyan base accent ring
    _make_annulus(f"{prefix}_BaseGlow", (x, y), glass_r + 0.02, glass_r + 0.09, z0 + base_h - 0.06, z0 + base_h + 0.02, 24, mats["cyan_liquid"], col)

    # Glowing cyan liquid core (Emission Strength = 1.8)
    _make_cylinder(f"{prefix}_LiquidCore", (x, y, core_z0 + 0.04), core_r, core_h - 0.08, 24, mats["cyan_liquid"], col, smooth=True)

    # Subtle glass cylinder shell
    _make_cylinder(f"{prefix}_GlassShell", (x, y, core_z0), glass_r, core_h, 24, mats["vat_glass"], col, smooth=True)

    # Vertical brass stanchions (4 evenly around the perimeter)
    stanchion_r = glass_r + 0.055
    stanchion_thick = 0.055 if is_mega else 0.045
    for idx in range(4):
        ang = math.radians(45.0 + idx * 90.0)
        sx = x + stanchion_r * math.cos(ang)
        sy = y + stanchion_r * math.sin(ang)
        _make_cylinder(
            f"{prefix}_Stanchion_{idx}",
            (sx, sy, core_z0 - 0.04),
            stanchion_thick,
            core_h + 0.08,
            10,
            mats["brass"],
            col,
            smooth=True,
        )
        # Small brass knuckle ring at mid-height
        _make_cylinder(
            f"{prefix}_StanchionRing_{idx}",
            (sx, sy, core_z0 + core_h * 0.5 - 0.04),
            stanchion_thick * 1.45,
            0.08,
            10,
            mats["gold"],
            col,
            smooth=True,
        )

    # Ornate chamfered gold top cap
    top_z0 = z0 + vat_h - top_h
    _make_frustum(f"{prefix}_TopStep1", (x, y, top_z0), glass_r + 0.07, cap_r, top_h * 0.52, 24, mats["gold"], col, smooth=False)
    _make_frustum(f"{prefix}_TopStep2", (x, y, top_z0 + top_h * 0.52), cap_r, glass_r * 0.65, top_h * 0.48, 24, mats["gold"], col, smooth=False)
    _make_cylinder(f"{prefix}_TopCrown", (x, y, top_z0 + top_h), glass_r * 0.34, 0.14 if is_mega else 0.10, 16, mats["brass"], col, smooth=True)
    _make_frustum(f"{prefix}_TopFinial", (x, y, top_z0 + top_h + (0.14 if is_mega else 0.10)), glass_r * 0.18, 0.03, 0.22 if is_mega else 0.16, 12, mats["gold"], col, smooth=True)

    # Dim blocky clone silhouette suspended inside
    clone_scale = 1.28 if is_mega else 1.0
    _build_clone_silhouette(f"{prefix}_Clone", (x, y), core_z0 + core_h * 0.46, clone_scale, col, mats)

    # Subtle rising bubbles inside the liquid core
    bubble_offsets = [
        (0.28 * core_r, -0.35 * core_r, 0.22, 0.055),
        (-0.32 * core_r, -0.25 * core_r, 0.68, 0.045),
        (0.18 * core_r, 0.28 * core_r, 0.78, 0.038),
    ]
    for bi, (bx, by, bz_frac, br) in enumerate(bubble_offsets):
        bm_b = bmesh.new()
        bmesh.ops.create_uvsphere(bm_b, u_segments=10, v_segments=6, radius=br * (1.2 if is_mega else 1.0))
        bmesh.ops.translate(bm_b, verts=bm_b.verts, vec=(x + bx, y + by, core_z0 + core_h * bz_frac))
        _new_mesh_obj(f"{prefix}_Bubble_{bi}", bm_b, mats["bubble"], col, smooth=True)


def _build_all_vats(col, mats):
    # 4 flanking cyan cylindrical vats at Z = 0.0
    flanking_coords = [
        ("CB_Vat_L_Out", (-3.8, -12.8, 0.0)),
        ("CB_Vat_L_In",  (-2.0, -11.4, 0.0)),
        ("CB_Vat_R_In",  (2.0, -11.4, 0.0)),
        ("CB_Vat_R_Out", (3.8, -12.8, 0.0)),
    ]
    for name, pos in flanking_coords:
        _build_vat(name, pos, glass_r=0.66, vat_h=3.30, is_mega=False, col=col, mats=mats)

    # Elevated central Mega-Bay at (0.0, -11.0, 0.45) on tiered dais from z=0.0 to z=0.45
    mx, my, mz = 0.0, -11.0, 0.45
    _make_frustum("CB_MegaDais_Step1", (mx, my, 0.0), 1.16, 1.10, 0.22, 16, mats["stone_dark"], col, smooth=False)
    _make_frustum("CB_MegaDais_Step2", (mx, my, 0.22), 1.08, 1.02, 0.16, 16, mats["stone_trim"], col, smooth=False)
    _make_cylinder("CB_MegaDais_GoldTrim", (mx, my, 0.38), 1.04, 0.07, 16, mats["gold"], col, smooth=False)

    # Slightly larger central Mega-Bay vat sitting cleanly at z = 0.45 (total top ~4.45 < dome ceiling 5.31)
    _build_vat("CB_MegaBay", (mx, my, mz), glass_r=0.86, vat_h=3.68, is_mega=True, col=col, mats=mats)


# ---------------------------------------------------------------------------
# PUBLIC ENTRY POINT
# ---------------------------------------------------------------------------

def build():
    """Builds the standalone CloningBay collection centered at ANCHORS['cloning_bay']."""
    col = get_or_create_collection("CloningBay")
    mats = _init_materials()
    center = ANCHORS["cloning_bay"]["center"]  # (0.0, -14.2, 0.0)
    radius = 6.2

    _build_floor_apron(col, mats)
    _build_inlaid_conduits(col, mats)
    _build_back_bulkhead(center, radius, col, mats)
    _build_dome(center, radius, col, mats)
    _build_all_vats(col, mats)

    return col


if __name__ == "__main__":
    # Clear default scene cleanly
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = build()
    os.makedirs(GLB_DIR, exist_ok=True)
    out_path = os.path.join(GLB_DIR, "CloningBay.glb")
    exported = export_collection_glb("CloningBay", out_path)
    print(f"[CloningBay] Exported {exported} mesh objects -> {out_path}")
