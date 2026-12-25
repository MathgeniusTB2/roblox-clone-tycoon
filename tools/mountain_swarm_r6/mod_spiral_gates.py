"""
Swarm Builder #5: SpiralPath_Gates
Builds the continuous stone-paved Spiral Viaduct (Catmull-Rom along SPIRAL_PATH),
the curved stone Arch Bridge (RIGHT_BRIDGE_PATH), and the 5 ornate color-coded
Tier Portal Archways (T1-T5 at TIER_GATES) into the single collection
`SpiralPath_Gates`.
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from layout_spec import (
    GLB_DIR,
    SPIRAL_PATH,
    RIGHT_BRIDGE_PATH,
    TIER_GATES,
    get_or_create_collection,
    link_to_collection,
    make_mat,
    set_flat,
    set_smooth,
    export_collection_glb,
)

COLLECTION_NAME = "SpiralPath_Gates"

# Tier colors matching SPIRAL_PATH color keys
TIER_COLOR_MAP = {
    "gray":   (0.58, 0.64, 0.72),
    "green":  (0.08, 0.92, 0.34),
    "cyan":   (0.04, 0.85, 0.96),
    "blue":   (0.10, 0.42, 0.98),
    "orange": (0.98, 0.40, 0.05),
    "gold":   (1.00, 0.80, 0.08),
}


# ---------------------------------------------------------------------------
# SPLINE & GEOMETRY HELPERS
# ---------------------------------------------------------------------------
def catmull_rom_point(p0, p1, p2, p3, t):
    """Uniform Catmull-Rom interpolation between p1 and p2 for t in [0, 1]."""
    t2 = t * t
    t3 = t2 * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def sample_catmull_rom(pts, samples_per_seg=10, tags=None):
    """
    Returns list of (pos_Vector, tangent_Vector_xy, right_Vector_xy, arc_len, tag).
    Horizontal tangent/right keep the viaduct deck strictly level side-to-side.
    """
    vecs = [Vector(p[:3]) for p in pts]
    n = len(vecs)
    if n < 2:
        return []

    raw_pos = []
    raw_tags = []
    for i in range(n - 1):
        p0 = vecs[i - 1] if i > 0 else (2.0 * vecs[0] - vecs[1])
        p1 = vecs[i]
        p2 = vecs[i + 1]
        p3 = vecs[i + 2] if (i + 2) < n else (2.0 * vecs[-1] - vecs[-2])
        steps = samples_per_seg
        tag = tags[i] if tags is not None else None
        for s in range(steps):
            t = s / float(steps)
            raw_pos.append(catmull_rom_point(p0, p1, p2, p3, t))
            raw_tags.append(tag)
    raw_pos.append(vecs[-1])
    raw_tags.append(tags[-1] if tags is not None else None)

    out = []
    arc = 0.0
    m = len(raw_pos)
    for i in range(m):
        if i > 0:
            arc += (raw_pos[i] - raw_pos[i - 1]).length
        prev_p = raw_pos[max(0, i - 1)]
        next_p = raw_pos[min(m - 1, i + 1)]
        diff = next_p - prev_p
        tang_xy = Vector((diff.x, diff.y, 0.0))
        if tang_xy.length < 1e-6:
            tang_xy = Vector((1.0, 0.0, 0.0))
        else:
            tang_xy.normalize()
        # Right-hand horizontal perpendicular vector
        right_xy = Vector((tang_xy.y, -tang_xy.x, 0.0))
        out.append((raw_pos[i], tang_xy, right_xy, arc, raw_tags[i]))
    return out


def create_mesh_obj(name, bm, col, mat=None, flat=True):
    """Finalizes a bmesh into a clean Blender object linked ONLY to `col`."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col)
    if mat is not None:
        if len(obj.data.materials) == 0:
            obj.data.materials.append(mat)
        else:
            obj.data.materials[0] = mat
    if flat:
        set_flat(obj)
    else:
        set_smooth(obj)
    return obj


def loft_profile_along_samples(samples, profile_fn, close_ends=True):
    """
    Lofts a closed 2D profile [(right_off, z_off), ...] along sampled curve points.
    Returns a bmesh with quads connecting consecutive cross-sections.
    """
    bm = bmesh.new()
    rings = []
    for idx, (pos, tang, right, arc, tag) in enumerate(samples):
        prof = profile_fn(idx, arc, len(samples))
        ring = []
        for r_off, z_off in prof:
            wp = pos + right * r_off + Vector((0.0, 0.0, z_off))
            ring.append(bm.verts.new(wp))
        rings.append(ring)

    if len(rings) < 2:
        return bm

    plen = len(rings[0])
    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for j in range(plen):
            jn = (j + 1) % plen
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))

    if close_ends:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def add_box_to_bm(bm, center, size, rot_matrix=None):
    """Adds an axis-aligned or rotated box centered at `center` with `(sx, sy, sz)`."""
    sx, sy, sz = size
    mat_scale = Matrix.Diagonal((sx, sy, sz, 1.0))
    mat_rot = rot_matrix.to_4x4() if rot_matrix is not None else Matrix.Identity(4)
    mat_trans = Matrix.Translation(Vector(center))
    xform = mat_trans @ mat_rot @ mat_scale
    bmesh.ops.create_cube(bm, size=1.0, matrix=xform)


# ---------------------------------------------------------------------------
# MATERIALS
# ---------------------------------------------------------------------------
def build_materials():
    mats = {
        "deck_stone":   make_mat("M_Viaduct_DeckStone",   (0.64, 0.61, 0.56), roughness=0.72),
        "body_stone":   make_mat("M_Viaduct_BodyStone",   (0.46, 0.44, 0.41), roughness=0.82),
        "trim_stone":   make_mat("M_Viaduct_TrimStone",   (0.72, 0.69, 0.63), roughness=0.66),
        "dark_stone":   make_mat("M_Viaduct_DarkStone",   (0.35, 0.34, 0.32), roughness=0.86),
        "gate_stone":   make_mat("M_Gate_Stone",          (0.60, 0.58, 0.54), roughness=0.68),
        "gate_trim":    make_mat("M_Gate_TrimStone",      (0.78, 0.74, 0.66), roughness=0.55),
        "brass":        make_mat("M_Gate_Brass",          (0.84, 0.68, 0.28), roughness=0.32, metallic=0.82),
    }
    for cname, rgb in TIER_COLOR_MAP.items():
        mats[f"chev_{cname}"] = make_mat(
            f"M_Chevron_{cname}",
            rgb,
            roughness=0.25,
            emission_color=rgb,
            emission_strength=1.65,
        )
    for g in TIER_GATES:
        gid = g["id"]
        rgb = g["color"][:3]
        mats[f"rim_{gid}"] = make_mat(
            f"M_PortalRim_{gid}",
            rgb,
            roughness=0.18,
            emission_color=rgb,
            emission_strength=2.6,
        )
        mats[f"curtain_{gid}"] = make_mat(
            f"M_PortalCurtain_{gid}",
            rgb,
            roughness=0.12,
            emission_color=rgb,
            emission_strength=2.0,
            alpha=0.22,
        )
        mats[f"emblem_{gid}"] = make_mat(
            f"M_PortalEmblem_{gid}",
            rgb,
            roughness=0.22,
            metallic=0.25,
            emission_color=rgb,
            emission_strength=2.1,
        )
    return mats


# ---------------------------------------------------------------------------
# 1. CONTINUOUS STONE-PAVED SPIRAL VIADUCT
# ---------------------------------------------------------------------------
def build_spiral_viaduct(col, mats):
    tags = [p[3] for p in SPIRAL_PATH]
    samples = sample_catmull_rom(SPIRAL_PATH, samples_per_seg=10, tags=tags)

    # Walkable flat stone deck: width 2.80 (-1.40 to +1.40), slight edge bevel,
    # solid masonry underside thickness = 1.10 descending to z - 1.10.
    deck_half = 1.40
    deck_outer = 1.46
    thickness = 1.10

    def deck_profile(idx, arc, total):
        return [
            (-deck_half, 0.0),
            ( deck_half, 0.0),
            ( deck_outer, -0.06),
            ( deck_outer, -0.26),
            ( 1.38, -0.34),
            ( 1.28, -thickness),
            (-1.28, -thickness),
            (-1.38, -0.34),
            (-deck_outer, -0.26),
            (-deck_outer, -0.06),
        ]

    bm_deck = loft_profile_along_samples(samples, deck_profile, close_ends=True)
    create_mesh_obj("SpiralViaduct_Deck", bm_deck, col, mats["deck_stone"], flat=True)

    # Low stepped stone parapet curbs cleanly OUTSIDE the 2.80 walkable deck
    # Inner face at 1.42 (zero clipping with clones on 2.80 deck), height 0.42
    def curb_profile(side):
        s = side  # +1 right, -1 left
        pts = [
            (s * 1.42, -0.08),
            (s * 1.66, -0.08),
            (s * 1.66,  0.30),
            (s * 1.71,  0.34),
            (s * 1.71,  0.42),
            (s * 1.40,  0.42),
            (s * 1.40,  0.34),
            (s * 1.42,  0.30),
        ]
        if side < 0:
            pts.reverse()
        return pts

    bm_curb_l = loft_profile_along_samples(samples, lambda i, a, t: curb_profile(-1), close_ends=True)
    bm_curb_r = loft_profile_along_samples(samples, lambda i, a, t: curb_profile(+1), close_ends=True)
    create_mesh_obj("SpiralViaduct_Parapet_L", bm_curb_l, col, mats["trim_stone"], flat=True)
    create_mesh_obj("SpiralViaduct_Parapet_R", bm_curb_r, col, mats["trim_stone"], flat=True)

    # Masonry underside string-course molding strip for crisp visual definition
    def molding_profile(side):
        s = side
        pts = [
            (s * 1.24, -1.10),
            (s * 1.40, -1.10),
            (s * 1.42, -0.94),
            (s * 1.32, -0.84),
            (s * 1.24, -0.84),
        ]
        if side < 0:
            pts.reverse()
        return pts

    bm_mold_l = loft_profile_along_samples(samples, lambda i, a, t: molding_profile(-1), close_ends=True)
    bm_mold_r = loft_profile_along_samples(samples, lambda i, a, t: molding_profile(+1), close_ends=True)
    create_mesh_obj("SpiralViaduct_UndersideTrim_L", bm_mold_l, col, mats["dark_stone"], flat=True)
    create_mesh_obj("SpiralViaduct_UndersideTrim_R", bm_mold_r, col, mats["dark_stone"], flat=True)

    # Inlaid glowing directional chevron arrow strips along center of deck
    # Grouped by tier color into one mesh per color.
    chevron_bms = {c: bmesh.new() for c in TIER_COLOR_MAP}
    total_arc = samples[-1][3]
    spacing = 1.65
    next_arc = 0.85

    # Pre-collect gate positions to avoid placing a chevron directly underneath a thick threshold edge
    gate_positions = [Vector(g["pos"]) for g in TIER_GATES]

    for i in range(len(samples) - 1):
        p0, t0, r0, a0, tag0 = samples[i]
        p1, t1, r1, a1, tag1 = samples[i + 1]
        while next_arc <= a1 and next_arc < total_arc - 0.5:
            if a1 - a0 < 1e-6:
                break
            frac = max(0.0, min(1.0, (next_arc - a0) / (a1 - a0)))
            pos = p0.lerp(p1, frac)
            tang3 = (p1 - p0)
            if tang3.length < 1e-6:
                tang3 = Vector((1.0, 0.0, 0.0))
            else:
                tang3.normalize()
            right = r0.lerp(r1, frac).normalized()
            up = right.cross(tang3).normalized()
            if up.z < 0:
                up = -up

            # Skip if right on top of a gate center (portal rim already highlights it)
            if any((pos - gp).length < 0.72 for gp in gate_positions):
                next_arc += spacing
                continue

            cname = tag0 if tag0 in chevron_bms else "gray"
            bm_c = chevron_bms[cname]

            # Build crisp extruded V-chevron pointing forward along tang3
            # Slightly proud of deck surface (+0.020) and embedded below (-0.015) -> ZERO Z-fighting!
            half_w = 0.62
            tip_len = 0.42
            band = 0.19
            z_bot = -0.015
            z_top = 0.022

            # Outer V and inner V points in (tang, right) coordinates
            poly_2d = [
                (tip_len, 0.0),                # front apex
                (0.0, half_w),                 # outer right wing
                (-band, half_w),               # outer right back
                (tip_len - band * 1.45, 0.0),  # inner apex
                (-band, -half_w),              # outer left back
                (0.0, -half_w),                # outer left wing
            ]
            v_bot = [bm_c.verts.new(pos + tang3 * u + right * v + up * z_bot) for (u, v) in poly_2d]
            v_top = [bm_c.verts.new(pos + tang3 * u + right * v + up * z_top) for (u, v) in poly_2d]

            # Top cap as two clean quads (left arm, right arm) so zero concave n-gon artifacts
            bm_c.faces.new((v_top[0], v_top[1], v_top[2], v_top[3]))
            bm_c.faces.new((v_top[0], v_top[3], v_top[4], v_top[5]))
            bm_c.faces.new((v_bot[3], v_bot[2], v_bot[1], v_bot[0]))
            bm_c.faces.new((v_bot[5], v_bot[4], v_bot[3], v_bot[0]))
            np = len(poly_2d)
            for k in range(np):
                kn = (k + 1) % np
                bm_c.faces.new((v_bot[k], v_bot[kn], v_top[kn], v_top[k]))

            next_arc += spacing

    for cname, bm_c in chevron_bms.items():
        if len(bm_c.verts) > 0:
            create_mesh_obj(f"SpiralViaduct_Chevrons_{cname}", bm_c, col, mats[f"chev_{cname}"], flat=True)
        else:
            bm_c.free()

    # Solid tapered masonry support piers descending neatly into the cliff below
    bm_piers = bmesh.new()
    bm_pier_trim = bmesh.new()

    pier_arcs = [4.0, 9.8, 15.6, 21.8, 28.0, 34.0, 40.2, 46.5, 52.8, 59.0]
    for target_arc in pier_arcs:
        if target_arc > total_arc - 2.0:
            continue
        # Find closest sample
        best = min(samples, key=lambda s: abs(s[3] - target_arc))
        pos, tang, right, arc, tag = best
        # Skip piers directly across the front Cloning Bay apron opening
        if pos.y < -13.0 and abs(pos.x) < 5.5:
            continue

        top_z = pos.z - thickness + 0.08
        # Descend deep enough to seat securely into the carved mountain terrain
        pier_h = max(6.5, min(14.5, pos.z + 4.5))
        bot_z = top_z - pier_h

        rot = Matrix((
            (tang.x, right.x, 0.0),
            (tang.y, right.y, 0.0),
            (0.0,    0.0,     1.0),
        ))

        # Capital collar snugly meeting viaduct underside
        cap_h = 0.55
        add_box_to_bm(
            bm_pier_trim,
            Vector((pos.x, pos.y, top_z - cap_h * 0.5)),
            (1.95, 2.75, cap_h),
            rot,
        )

        # Tapered masonry shaft (wider at base for rock-solid seating)
        shaft_top = top_z - cap_h
        shaft_verts_top = [
            Vector((pos.x, pos.y, shaft_top)) + rot @ Vector((sx, sy, 0.0))
            for sx, sy in [(-0.76, -1.18), (0.76, -1.18), (0.76, 1.18), (-0.76, 1.18)]
        ]
        flare = 1.32
        shaft_verts_bot = [
            Vector((pos.x, pos.y, bot_z)) + rot @ Vector((sx * flare, sy * flare, 0.0))
            for sx, sy in [(-0.76, -1.18), (0.76, -1.18), (0.76, 1.18), (-0.76, 1.18)]
        ]
        vt = [bm_piers.verts.new(v) for v in shaft_verts_top]
        vb = [bm_piers.verts.new(v) for v in shaft_verts_bot]
        for k in range(4):
            kn = (k + 1) % 4
            bm_piers.faces.new((vt[k], vt[kn], vb[kn], vb[k]))
        bm_piers.faces.new(vt)
        bm_piers.faces.new(list(reversed(vb)))

        # Mid-shaft architectural trim band
        for band_frac in (0.38, 0.72):
            bz = shaft_top - (shaft_top - bot_z) * band_frac
            s_cur = 1.0 + (flare - 1.0) * band_frac
            add_box_to_bm(
                bm_pier_trim,
                Vector((pos.x, pos.y, bz)),
                (1.66 * s_cur, 2.52 * s_cur, 0.32),
                rot,
            )

    create_mesh_obj("SpiralViaduct_Piers", bm_piers, col, mats["body_stone"], flat=True)
    create_mesh_obj("SpiralViaduct_PierTrims", bm_pier_trim, col, mats["dark_stone"], flat=True)


# ---------------------------------------------------------------------------
# 2. SMOOTH CURVED STONE ARCH BRIDGE (RIGHT_BRIDGE_PATH)
# ---------------------------------------------------------------------------
def build_right_arch_bridge(col, mats):
    samples = sample_catmull_rom(RIGHT_BRIDGE_PATH, samples_per_seg=12)
    total_arc = samples[-1][3]
    deck_half = 1.40
    deck_outer = 1.48

    def arch_underside_depth(u):
        """
        Smooth parabolic arch over the right waterfall:
        Deep solid masonry abutments at u=0 and u=1 (depth ~3.4) so ZERO floating caps;
        graceful thin arch crown at u=0.5 (depth ~0.72).
        """
        arch = 4.0 * u * (1.0 - u)  # 0 at ends, 1 at center
        return 3.45 - 2.72 * (arch ** 0.78)

    # Main bridge deck + curved spandrel wall underside
    def bridge_profile(idx, arc, total):
        u = arc / total_arc if total_arc > 1e-6 else 0.5
        depth = arch_underside_depth(u)
        return [
            (-deck_half, 0.0),
            ( deck_half, 0.0),
            ( deck_outer, -0.06),
            ( deck_outer, -0.24),
            ( 1.38, -0.32),
            ( 1.32, -depth),
            (-1.32, -depth),
            (-1.38, -0.32),
            (-deck_outer, -0.24),
            (-deck_outer, -0.06),
        ]

    bm_bridge = loft_profile_along_samples(samples, bridge_profile, close_ends=True)
    create_mesh_obj("RightArchBridge_Body", bm_bridge, col, mats["deck_stone"], flat=True)

    # Curved stone arch voussoir trim rib along both front & back lower edges
    def arch_rib_profile(side):
        s = side
        def prof(idx, arc, total):
            u = arc / total_arc if total_arc > 1e-6 else 0.5
            depth = arch_underside_depth(u)
            pts = [
                (s * 1.28, -depth - 0.02),
                (s * 1.48, -depth - 0.02),
                (s * 1.50, -depth + 0.34),
                (s * 1.28, -depth + 0.38),
            ]
            if side < 0:
                pts.reverse()
            return pts
        return prof

    bm_rib_l = loft_profile_along_samples(samples, arch_rib_profile(-1), close_ends=True)
    bm_rib_r = loft_profile_along_samples(samples, arch_rib_profile(+1), close_ends=True)
    create_mesh_obj("RightArchBridge_ArchTrim_L", bm_rib_l, col, mats["trim_stone"], flat=True)
    create_mesh_obj("RightArchBridge_ArchTrim_R", bm_rib_r, col, mats["trim_stone"], flat=True)

    # Low stepped stone parapets cleanly outside the 2.80 walkable deck
    def curb_profile(side):
        s = side
        pts = [
            (s * 1.42, -0.08),
            (s * 1.68, -0.08),
            (s * 1.68,  0.30),
            (s * 1.74,  0.35),
            (s * 1.74,  0.44),
            (s * 1.40,  0.44),
            (s * 1.40,  0.35),
            (s * 1.42,  0.30),
        ]
        if side < 0:
            pts.reverse()
        return pts

    bm_pl = loft_profile_along_samples(samples, lambda i, a, t: curb_profile(-1), close_ends=True)
    bm_pr = loft_profile_along_samples(samples, lambda i, a, t: curb_profile(+1), close_ends=True)
    create_mesh_obj("RightArchBridge_Parapet_L", bm_pl, col, mats["trim_stone"], flat=True)
    create_mesh_obj("RightArchBridge_Parapet_R", bm_pr, col, mats["trim_stone"], flat=True)

    # Decorative masonry buttress bollards at both ends (u=0 and u=1)
    bm_posts = bmesh.new()
    for end_idx in (0, len(samples) - 1):
        pos, tang, right, arc, tag = samples[end_idx]
        rot = Matrix((
            (tang.x, right.x, 0.0),
            (tang.y, right.y, 0.0),
            (0.0,    0.0,     1.0),
        ))
        for side in (-1.0, 1.0):
            base_c = pos + right * (side * 1.56)
            add_box_to_bm(bm_posts, base_c + Vector((0, 0, 0.28)), (0.58, 0.44, 0.72), rot)
            add_box_to_bm(bm_posts, base_c + Vector((0, 0, 0.68)), (0.68, 0.52, 0.14), rot)
    create_mesh_obj("RightArchBridge_EndPosts", bm_posts, col, mats["gate_trim"], flat=True)


# ---------------------------------------------------------------------------
# 3. FIVE ORNATE COLOR-CODED TIER PORTAL ARCHWAYS (T1-T5)
# ---------------------------------------------------------------------------
def build_tier_gate(gate, col, mats):
    gid = gate["id"]
    gname = gate["name"]
    pos = Vector(gate["pos"])
    yaw = gate["yaw"]
    rot_z = Matrix.Rotation(yaw, 3, "Z")

    def to_world(lx, ly, lz):
        return pos + rot_z @ Vector((lx, ly, lz))

    bm_stone = bmesh.new()
    bm_trim = bmesh.new()
    bm_brass = bmesh.new()
    bm_rim = bmesh.new()
    bm_curtain = bmesh.new()
    bm_emblem = bmesh.new()

    # Clear opening: width 3.10 (y = ±1.55), wider than the 2.80 deck
    # Spring-line height: 3.15, arch radius: 1.55 -> inner apex: 4.70
    inner_half = 1.55
    spring_z = 3.15
    pillar_w = 0.86
    pillar_depth = 1.12
    pillar_cy = inner_half + pillar_w * 0.5  # 1.98

    # Flat stone threshold pad centered beneath archway (never buried, never clipping clones!)
    add_box_to_bm(bm_stone, to_world(0.0, 0.0, -0.26), (2.45, 5.10, 0.56), rot_z)
    add_box_to_bm(bm_trim,  to_world(0.0, 0.0,  0.03), (2.25, 4.90, 0.06), rot_z)

    # Wide stepped stone pilasters with beveled/stepped caps
    for side in (-1.0, 1.0):
        py = side * pillar_cy
        # Broad plinth base
        add_box_to_bm(bm_trim,  to_world(0.0, py, 0.28), (pillar_depth + 0.28, pillar_w + 0.24, 0.52), rot_z)
        add_box_to_bm(bm_stone, to_world(0.0, py, 0.60), (pillar_depth + 0.14, pillar_w + 0.12, 0.16), rot_z)
        # Main stone shaft
        add_box_to_bm(bm_stone, to_world(0.0, py, 1.90), (pillar_depth, pillar_w, 2.46), rot_z)
        # Decorative mid-pilaster band
        add_box_to_bm(bm_trim,  to_world(0.0, py, 1.95), (pillar_depth + 0.12, pillar_w + 0.10, 0.20), rot_z)
        # Capital cornice
        add_box_to_bm(bm_trim,  to_world(0.0, py, 3.22), (pillar_depth + 0.22, pillar_w + 0.20, 0.20), rot_z)
        add_box_to_bm(bm_trim,  to_world(0.0, py, 3.40), (pillar_depth + 0.34, pillar_w + 0.30, 0.16), rot_z)
        # Brass accent collar
        add_box_to_bm(bm_brass, to_world(0.0, py, 3.10), (pillar_depth + 0.14, pillar_w + 0.12, 0.08), rot_z)

    # Curved voussoir arch ring (13 alternating beveled stone wedges)
    num_voussoirs = 13
    r_in = inner_half
    r_out = inner_half + 0.88
    for i in range(num_voussoirs):
        a0 = math.pi * (i / num_voussoirs)
        a1 = math.pi * ((i + 1) / num_voussoirs)
        amid = 0.5 * (a0 + a1)
        is_keystone = (i == num_voussoirs // 2)
        ro = r_out + (0.28 if is_keystone else (0.06 if i % 2 == 0 else 0.0))
        dx = (pillar_depth + (0.22 if is_keystone else 0.04)) * 0.5
        target_bm = bm_trim if (is_keystone or i % 2 == 0) else bm_stone

        # Slight inset gap between wedges so individual stone blocks read clearly
        da = 0.012
        aa0 = a0 + da
        aa1 = a1 - da
        pts_yz = [
            (math.cos(aa0) * r_in, spring_z + math.sin(aa0) * r_in),
            (math.cos(aa1) * r_in, spring_z + math.sin(aa1) * r_in),
            (math.cos(aa1) * ro,   spring_z + math.sin(aa1) * ro),
            (math.cos(aa0) * ro,   spring_z + math.sin(aa0) * ro),
        ]
        v_front = [target_bm.verts.new(to_world(-dx, y, z)) for (y, z) in pts_yz]
        v_back  = [target_bm.verts.new(to_world( dx, y, z)) for (y, z) in pts_yz]
        target_bm.faces.new(v_front)
        target_bm.faces.new(list(reversed(v_back)))
        for k in range(4):
            kn = (k + 1) % 4
            target_bm.faces.new((v_front[k], v_back[k], v_back[kn], v_front[kn]))

    # Deeply saturated glowing neon portal rim around inner arch + down inner pilaster faces
    rim_r_in = inner_half - 0.16
    rim_r_out = inner_half + 0.03
    rim_dx = 0.24
    rim_segs = 28
    for i in range(rim_segs):
        a0 = math.pi * (i / rim_segs)
        a1 = math.pi * ((i + 1) / rim_segs)
        pts_yz = [
            (math.cos(a0) * rim_r_in,  spring_z + math.sin(a0) * rim_r_in),
            (math.cos(a1) * rim_r_in,  spring_z + math.sin(a1) * rim_r_in),
            (math.cos(a1) * rim_r_out, spring_z + math.sin(a1) * rim_r_out),
            (math.cos(a0) * rim_r_out, spring_z + math.sin(a0) * rim_r_out),
        ]
        vf = [bm_rim.verts.new(to_world(-rim_dx, y, z)) for (y, z) in pts_yz]
        vb = [bm_rim.verts.new(to_world( rim_dx, y, z)) for (y, z) in pts_yz]
        bm_rim.faces.new(vf)
        bm_rim.faces.new(list(reversed(vb)))
        for k in range(4):
            kn = (k + 1) % 4
            bm_rim.faces.new((vf[k], vb[k], vb[kn], vf[kn]))

    # Straight vertical neon rim legs down both inner pilasters
    for side in (-1.0, 1.0):
        ry = side * (inner_half - 0.065)
        add_box_to_bm(bm_rim, to_world(0.0, ry, spring_z * 0.5 + 0.03), (rim_dx * 2.0, 0.19, spring_z + 0.04), rot_z)

    # Faint translucent energy curtain filling the portal opening (Alpha=0.22, Emission=2.0)
    curt_r = inner_half - 0.14
    curt_dx = 0.03
    curt_segs = 24
    perim_yz = [(-curt_r, 0.06)]
    for i in range(curt_segs + 1):
        a = math.pi * (1.0 - i / curt_segs)
        perim_yz.append((math.cos(a) * curt_r, spring_z + math.sin(a) * curt_r))
    perim_yz.append((curt_r, 0.06))

    center_f = bm_curtain.verts.new(to_world(-curt_dx, 0.0, 2.0))
    center_b = bm_curtain.verts.new(to_world( curt_dx, 0.0, 2.0))
    vf_ring = [bm_curtain.verts.new(to_world(-curt_dx, y, z)) for (y, z) in perim_yz]
    vb_ring = [bm_curtain.verts.new(to_world( curt_dx, y, z)) for (y, z) in perim_yz]
    np = len(perim_yz)
    for k in range(np):
        kn = (k + 1) % np
        bm_curtain.faces.new((center_f, vf_ring[k], vf_ring[kn]))
        bm_curtain.faces.new((center_b, vb_ring[kn], vb_ring[k]))
        bm_curtain.faces.new((vf_ring[k], vb_ring[k], vb_ring[kn], vf_ring[kn]))

    # Top keystone emblem: geometric faceted diamond shield on both front & back faces
    emb_z = spring_z + r_out - 0.24
    emb_dx = pillar_depth * 0.5 + 0.16
    for fx in (-1.0, 1.0):
        ex = fx * emb_dx
        # Brass/stone shield bezel behind the glowing diamond
        bez_rot = rot_z @ Matrix.Rotation(math.radians(45), 3, "X")
        add_box_to_bm(bm_brass,  to_world(ex - fx * 0.04, 0.0, emb_z), (0.14, 0.84, 0.84), bez_rot)
        add_box_to_bm(bm_emblem, to_world(ex + fx * 0.06, 0.0, emb_z), (0.16, 0.60, 0.60), bez_rot)

    prefix = f"Gate_{gid}_{gname}"
    create_mesh_obj(f"{prefix}_Stone",   bm_stone,   col, mats["gate_stone"],        flat=True)
    create_mesh_obj(f"{prefix}_Trim",    bm_trim,    col, mats["gate_trim"],         flat=True)
    create_mesh_obj(f"{prefix}_Brass",   bm_brass,   col, mats["brass"],             flat=True)
    create_mesh_obj(f"{prefix}_Rim",     bm_rim,     col, mats[f"rim_{gid}"],        flat=False)
    create_mesh_obj(f"{prefix}_Curtain", bm_curtain, col, mats[f"curtain_{gid}"],    flat=False)
    create_mesh_obj(f"{prefix}_Emblem",  bm_emblem,  col, mats[f"emblem_{gid}"],     flat=True)


# ---------------------------------------------------------------------------
# PUBLIC ENTRY POINT
# ---------------------------------------------------------------------------
def build():
    col = get_or_create_collection(COLLECTION_NAME)
    mats = build_materials()
    build_spiral_viaduct(col, mats)
    build_right_arch_bridge(col, mats)
    for gate in TIER_GATES:
        build_tier_gate(gate, col, mats)
    return col


if __name__ == "__main__":
    # Clear default scene cleanly
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(GLB_DIR, exist_ok=True)
    build()
    out_glb = os.path.join(GLB_DIR, f"{COLLECTION_NAME}.glb")
    exported = export_collection_glb(COLLECTION_NAME, out_glb)
    print(f"[SpiralPath_Gates] Exported {exported} objects to {out_glb}")
