"""
Swarm Module #12: CentralCrater
Standalone hero centerpiece for the Carved Floating Mountain Hub:
  - 3 ornate stacked floating golden crater rings (chamfered metallic gold rims,
    glowing cyan-gold inner energy channel strip, 8 notched flange accents each)
  - 4 anchored glowing cyan grapple pylons (2 Left, 2 Right) at exact CRATER_PYLONS
  - Jagged branching glowing cyan lightning arcs connecting all 4 pylons to the
    outer rims of the bottom and middle golden rings (Emission Strength = 2.4)

Blender 3.4.1 compatible. Exports ONLY the `CentralCrater` collection.
"""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from layout_spec import (
    ANCHORS,
    CRATER_PYLONS,
    CRATER_RINGS_Z,
    GLB_DIR,
    export_collection_glb,
    get_or_create_collection,
    link_to_collection,
    make_mat,
    set_flat,
    set_smooth,
)

COLLECTION_NAME = "CentralCrater"


# ---------------------------------------------------------------------------
# MATERIALS
# ---------------------------------------------------------------------------
def build_materials():
    return {
        "gold": make_mat(
            "Crater_OrnateGold",
            base_color=(0.95, 0.72, 0.16),
            roughness=0.22,
            metallic=0.92,
        ),
        "gold_dark": make_mat(
            "Crater_BrassDark",
            base_color=(0.68, 0.48, 0.14),
            roughness=0.34,
            metallic=0.86,
        ),
        "slate": make_mat(
            "Crater_DarkSlate",
            base_color=(0.14, 0.17, 0.22),
            roughness=0.78,
            metallic=0.08,
        ),
        "slate_trim": make_mat(
            "Crater_SlateTrim",
            base_color=(0.21, 0.25, 0.31),
            roughness=0.66,
            metallic=0.14,
        ),
        "energy_strip": make_mat(
            "Crater_CyanGoldEnergy",
            base_color=(0.40, 0.90, 0.85),
            roughness=0.20,
            metallic=0.15,
            emission_color=(0.22, 0.88, 0.92),
            emission_strength=1.7,
        ),
        "cyan_crystal": make_mat(
            "Crater_CyanCrystal",
            base_color=(0.10, 0.90, 1.00),
            roughness=0.12,
            metallic=0.05,
            emission_color=(0.06, 0.88, 1.00),
            emission_strength=2.6,
        ),
        "lightning": make_mat(
            "Crater_CyanLightning",
            base_color=(0.25, 0.96, 1.00),
            roughness=0.10,
            metallic=0.0,
            emission_color=(0.10, 0.94, 1.00),
            emission_strength=2.4,
        ),
    }


# ---------------------------------------------------------------------------
# GEOMETRY HELPERS
# ---------------------------------------------------------------------------
def _finish_mesh(bm, name, mat, col, smooth=False):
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


def _spin_profile_ring(name, center, profile_rz, n_segs, mat, col, smooth=False):
    """Spins a closed 2D (radius, z_offset) profile around the vertical Z axis at center."""
    cx, cy, cz = center
    bm = bmesh.new()
    n_pts = len(profile_rz)
    rings = []
    for i in range(n_segs):
        ang = (2.0 * math.pi * i) / n_segs
        ca, sa = math.cos(ang), math.sin(ang)
        verts = []
        for r, dz in profile_rz:
            verts.append(bm.verts.new((cx + r * ca, cy + r * sa, cz + dz)))
        rings.append(verts)
    for i in range(n_segs):
        ni = (i + 1) % n_segs
        for j in range(n_pts):
            nj = (j + 1) % n_pts
            bm.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))
    return _finish_mesh(bm, name, mat, col, smooth=smooth)


def _add_local_box(bm, matrix, center_local, size_local, bevel=0.0):
    """Adds an oriented box into bm in local coordinates transformed by matrix."""
    sx, sy, sz = size_local
    mat_scale = Matrix.Diagonal((sx, sy, sz, 1.0))
    mat_trans = Matrix.Translation(Vector(center_local))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=matrix @ mat_trans @ mat_scale)
    if bevel > 0.0:
        verts = res["verts"]
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel,
            segments=1,
            affect="EDGES",
            clamp_overlap=True,
        )
    return res["verts"]


# ---------------------------------------------------------------------------
# 1. ORNATE STACKED FLOATING GOLDEN CRATER RINGS
# ---------------------------------------------------------------------------
def build_hero_ring(idx, center_xy, z, radius, radial_w, height, col, mats):
    """
    Sculpted chamfered metallic gold hero ring with:
      - Stepped bevelled outer & inner shoulders (never a plain skinny torus)
      - Recessed cyan-gold inner energy channel strip + thin outer accent strip
      - 8 notched flange accents spaced evenly around the ring
    """
    cx, cy = center_xy
    center = (cx, cy, z)
    hw = radial_w * 0.5
    hh = height * 0.5
    ch = min(radial_w, height) * 0.20

    # Closed CCW cross-section profile (r, dz) around ring centerline
    profile_gold = [
        # Bottom inner bevel to flat bottom
        (radius - hw + ch * 0.9, -hh),
        (radius + hw - ch * 0.9, -hh),
        # Lower outer chamfer
        (radius + hw, -hh + ch * 0.9),
        # Lower outer ridge
        (radius + hw, -hh * 0.34),
        # Recessed outer groove
        (radius + hw - ch * 0.55, -hh * 0.22),
        (radius + hw - ch * 0.55, hh * 0.22),
        # Upper outer ridge
        (radius + hw, hh * 0.34),
        # Upper outer chamfer
        (radius + hw, hh - ch * 0.9),
        (radius + hw - ch * 0.9, hh),
        # Flat top crown with slight raised lip
        (radius + hw * 0.28, hh),
        (radius + hw * 0.16, hh + ch * 0.28),
        (radius - hw * 0.16, hh + ch * 0.28),
        (radius - hw * 0.28, hh),
        # Upper inner chamfer
        (radius - hw + ch * 0.9, hh),
        (radius - hw, hh - ch * 0.9),
        # Upper inner shoulder
        (radius - hw, hh * 0.38),
        # Inner energy channel recess
        (radius - hw + ch * 0.65, hh * 0.24),
        (radius - hw + ch * 0.65, -hh * 0.24),
        # Lower inner shoulder
        (radius - hw, -hh * 0.38),
        (radius - hw, -hh + ch * 0.9),
    ]

    _spin_profile_ring(
        f"CraterRing_{idx}_GoldBody",
        center,
        profile_gold,
        n_segs=48,
        mat=mats["gold"],
        col=col,
        smooth=False,
    )

    # Inner glowing cyan-gold energy channel strip
    r_in_strip = radius - hw + ch * 0.42
    profile_inner_glow = [
        (r_in_strip - 0.03, -hh * 0.24),
        (r_in_strip + 0.06, -hh * 0.24),
        (r_in_strip + 0.06, hh * 0.24),
        (r_in_strip - 0.03, hh * 0.24),
    ]
    _spin_profile_ring(
        f"CraterRing_{idx}_InnerEnergy",
        center,
        profile_inner_glow,
        n_segs=48,
        mat=mats["energy_strip"],
        col=col,
        smooth=True,
    )

    # Thin outer glowing accent strip seated cleanly inside outer groove
    r_out_strip = radius + hw - ch * 0.32
    profile_outer_glow = [
        (r_out_strip - 0.04, -hh * 0.17),
        (r_out_strip + 0.04, -hh * 0.17),
        (r_out_strip + 0.04, hh * 0.17),
        (r_out_strip - 0.04, hh * 0.17),
    ]
    _spin_profile_ring(
        f"CraterRing_{idx}_OuterEnergy",
        center,
        profile_outer_glow,
        n_segs=48,
        mat=mats["energy_strip"],
        col=col,
        smooth=True,
    )

    # 8 notched flange accents per ring
    bm_flange = bmesh.new()
    bm_pip = bmesh.new()
    n_flanges = 8
    arc_w = radial_w * 0.62
    for k in range(n_flanges):
        ang = (2.0 * math.pi * k) / n_flanges + math.radians(22.5)
        rot = Matrix.Rotation(ang, 4, "Z")
        base_m = Matrix.Translation((cx, cy, z)) @ rot

        # Main notched collar wrapping around the ring cross-section
        _add_local_box(
            bm_flange,
            base_m,
            center_local=(radius, 0.0, 0.0),
            size_local=(radial_w + 0.14, arc_w, height + 0.10),
            bevel=0.04,
        )
        # Upper and lower twin notched tabs for sculpted silhouette
        for sgn in (-1.0, 1.0):
            _add_local_box(
                bm_flange,
                base_m,
                center_local=(radius + hw * 0.58, 0.0, sgn * (hh + 0.09)),
                size_local=(radial_w * 0.44, arc_w * 0.68, 0.13),
                bevel=0.025,
            )
            _add_local_box(
                bm_flange,
                base_m,
                center_local=(radius - hw * 0.52, 0.0, sgn * (hh + 0.07)),
                size_local=(radial_w * 0.36, arc_w * 0.56, 0.11),
                bevel=0.02,
            )

        # Tiny glowing cyan-gold pip on outer face of each flange
        _add_local_box(
            bm_pip,
            base_m,
            center_local=(radius + hw + 0.08, 0.0, 0.0),
            size_local=(0.07, arc_w * 0.36, height * 0.28),
            bevel=0.015,
        )

    _finish_mesh(bm_flange, f"CraterRing_{idx}_Flanges", mats["gold_dark"], col, smooth=False)
    _finish_mesh(bm_pip, f"CraterRing_{idx}_FlangePips", mats["energy_strip"], col, smooth=False)


# ---------------------------------------------------------------------------
# 2. ANCHORED GLOWING CYAN GRAPPLE PYLONS (2 Left, 2 Right)
# ---------------------------------------------------------------------------
def build_grapple_pylon(idx, pos, target_xy, col, mats):
    """
    Heavy dark-slate rocky wall-mount bracket + brass frame + glowing cyan
    crystalline core emitter aimed straight inward toward the floating rings.
    Local convention: +Y points horizontally inward toward the crater center.
    Returns (emitter_tip_world, inward_dir).
    """
    px, py, pz = pos
    tx, ty = target_xy
    inward = Vector((tx - px, ty - py, 0.0)).normalized()
    up = Vector((0.0, 0.0, 1.0))
    right = inward.cross(up).normalized()

    # Build rotation matrix whose columns are (right, inward, up)
    rot_m = Matrix((
        (right.x, inward.x, up.x, px),
        (right.y, inward.y, up.y, py),
        (right.z, inward.z, up.z, pz),
        (0.0, 0.0, 0.0, 1.0),
    ))

    # --- A. Dark-slate rocky wall-mount bracket ---
    bm_slate = bmesh.new()
    # Rear anchor block embedding deeply into the crater cliff wall
    _add_local_box(
        bm_slate, rot_m,
        center_local=(0.0, -0.55, 0.0),
        size_local=(1.85, 1.35, 2.55),
        bevel=0.14,
    )
    # Stepped chamfered stone backplate facing the rings
    _add_local_box(
        bm_slate, rot_m,
        center_local=(0.0, 0.14, 0.0),
        size_local=(1.55, 0.42, 2.15),
        bevel=0.10,
    )
    # Four angled stone buttress ribs anchoring top/bottom/sides
    for sx in (-0.82, 0.82):
        _add_local_box(
            bm_slate, rot_m,
            center_local=(sx, -0.18, 0.0),
            size_local=(0.38, 0.90, 1.95),
            bevel=0.07,
        )
    for sz in (-1.12, 1.12):
        _add_local_box(
            bm_slate, rot_m,
            center_local=(0.0, -0.15, sz),
            size_local=(1.40, 0.86, 0.36),
            bevel=0.07,
        )
    _finish_mesh(bm_slate, f"CraterPylon_{idx}_SlateBracket", mats["slate"], col, smooth=False)

    # --- B. Brass / Gold Frame Housing ---
    bm_brass = bmesh.new()
    # Outer metallic bezel collar
    _add_local_box(
        bm_brass, rot_m,
        center_local=(0.0, 0.40, 0.0),
        size_local=(1.26, 0.28, 1.78),
        bevel=0.05,
    )
    # Left & Right heavy brass side rails projecting inward
    for sx in (-0.54, 0.54):
        _add_local_box(
            bm_brass, rot_m,
            center_local=(sx, 0.66, 0.0),
            size_local=(0.24, 0.56, 1.56),
            bevel=0.04,
        )
    # Top & Bottom brass cap clamps
    for sz in (-0.82, 0.82):
        _add_local_box(
            bm_brass, rot_m,
            center_local=(0.0, 0.64, sz),
            size_local=(1.32, 0.52, 0.26),
            bevel=0.04,
        )
    # 4 corner grapple prongs aimed inward toward the rings
    for sx in (-0.42, 0.42):
        for sz in (-0.52, 0.52):
            _add_local_box(
                bm_brass, rot_m,
                center_local=(sx, 0.96, sz),
                size_local=(0.15, 0.36, 0.16),
                bevel=0.025,
            )
    _finish_mesh(bm_brass, f"CraterPylon_{idx}_BrassFrame", mats["gold_dark"], col, smooth=False)

    # --- C. Glowing Cyan Crystalline Core Emitter ---
    bm_crys = bmesh.new()
    # Main recessed glowing vertical crystal core
    _add_local_box(
        bm_crys, rot_m,
        center_local=(0.0, 0.56, 0.0),
        size_local=(0.68, 0.36, 1.24),
        bevel=0.08,
    )
    # Forward projecting faceted emitter diamond/tip
    tip_local = Vector((0.0, 1.04, 0.0))
    _add_local_box(
        bm_crys, rot_m,
        center_local=(0.0, 0.86, 0.0),
        size_local=(0.36, 0.46, 0.56),
        bevel=0.09,
    )
    # Rotate a small octahedral emitter node at the very tip
    res = bmesh.ops.create_icosphere(
        bm_crys,
        subdivisions=1,
        radius=0.22,
        matrix=rot_m @ Matrix.Translation(tip_local) @ Matrix.Diagonal((0.9, 1.35, 1.1, 1.0)),
    )
    _ = res
    _finish_mesh(bm_crys, f"CraterPylon_{idx}_CyanCore", mats["cyan_crystal"], col, smooth=False)

    emitter_tip_world = rot_m @ tip_local
    return emitter_tip_world, inward


# ---------------------------------------------------------------------------
# 3. JAGGED BRANCHING GLOWING CYAN LIGHTNING ARCS
# ---------------------------------------------------------------------------
def _orthonormal_perp_basis(direction):
    d = direction.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    u = d.cross(ref).normalized()
    v = d.cross(u).normalized()
    return u, v


def _add_tube_along_polyline(bm, pts, radii, sides=6):
    """Appends a capped polygonal tube with per-vertex radius along pts into bm."""
    if len(pts) < 2:
        return
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            tangent = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tangent = (pts[-1] - pts[-2]).normalized()
        else:
            tangent = (pts[i + 1] - pts[i - 1]).normalized()
        if tangent.length < 1e-6:
            tangent = Vector((1.0, 0.0, 0.0))
        u, v = _orthonormal_perp_basis(tangent)
        r = radii[i]
        ring = []
        for s in range(sides):
            ang = (2.0 * math.pi * s) / sides
            offset = (u * math.cos(ang) + v * math.sin(ang)) * r
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    # End caps
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def _generate_jagged_pts(start, end, n_segs, jitter, rng, arch_z=0.0):
    chord = end - start
    u, v = _orthonormal_perp_basis(chord)
    pts = []
    for i in range(n_segs + 1):
        t = i / n_segs
        base = start.lerp(end, t)
        if 0 < i < n_segs:
            env = math.sin(math.pi * t)
            off_u = rng.uniform(-1.0, 1.0) * jitter * env
            off_v = rng.uniform(-1.0, 1.0) * jitter * env
            base += u * off_u + v * off_v + Vector((0.0, 0.0, arch_z * env))
        pts.append(base)
    return pts


def build_lightning_arc(name, start, end, col, mat, seed, r_start=0.095, r_end=0.062, n_segs=10, jitter=0.34, arch_z=0.0, branches=2):
    """Builds a jagged multi-segment electric bolt with forked mini-branches."""
    rng = random.Random(seed)
    bm = bmesh.new()

    pts = _generate_jagged_pts(start, end, n_segs, jitter, rng, arch_z=arch_z)
    radii = []
    for i in range(len(pts)):
        t = i / (len(pts) - 1)
        pulse = 1.0 + 0.24 * math.sin(t * math.pi * 5.0 + seed)
        radii.append((r_start * (1.0 - t) + r_end * t) * pulse)

    _add_tube_along_polyline(bm, pts, radii, sides=6)

    # Forked mini-branches shooting off intermediate main-bolt vertices
    chord_dir = (end - start).normalized()
    u, v = _orthonormal_perp_basis(chord_dir)
    for b in range(branches):
        anchor_idx = rng.randint(2, max(2, len(pts) - 3))
        b_start = pts[anchor_idx]
        b_len = (end - start).length * rng.uniform(0.24, 0.42)
        side_ang = rng.uniform(0.0, 2.0 * math.pi)
        spread = (u * math.cos(side_ang) + v * math.sin(side_ang)) * rng.uniform(0.55, 0.95)
        b_dir = (chord_dir * rng.uniform(0.45, 0.85) + spread).normalized()
        b_end = b_start + b_dir * b_len

        b_pts = _generate_jagged_pts(b_start, b_end, n_segs=4, jitter=0.22, rng=rng)
        b_radii = [
            (0.048 * (1.0 - k / (len(b_pts) - 1)) + 0.014 * (k / (len(b_pts) - 1)))
            for k in range(len(b_pts))
        ]
        _add_tube_along_polyline(bm, b_pts, b_radii, sides=5)

    return _finish_mesh(bm, name, mat, col, smooth=False)


# ---------------------------------------------------------------------------
# PUBLIC MODULE ENTRYPOINT
# ---------------------------------------------------------------------------
def build():
    """Creates ONLY the `CentralCrater` collection centered at ANCHORS['central_crater']."""
    col = get_or_create_collection(COLLECTION_NAME)
    mats = build_materials()

    cx, cy, _cz = ANCHORS["central_crater"]["center"]
    center_xy = (cx, cy)

    # 1. Three ornate stacked floating golden crater rings (tapering bottom -> top)
    ring_specs = [
        # (z, radius, radial_width, height)
        (CRATER_RINGS_Z[0], 4.6, 0.86, 0.68),  # Bottom hero ring (largest)
        (CRATER_RINGS_Z[1], 3.8, 0.76, 0.60),  # Middle hero ring
        (CRATER_RINGS_Z[2], 3.0, 0.66, 0.52),  # Top hero ring (smallest)
    ]
    for idx, (rz, rad, rw, rh) in enumerate(ring_specs):
        build_hero_ring(idx, center_xy, rz, rad, rw, rh, col, mats)

    # 2. Four anchored glowing cyan grapple pylons (2 Left, 2 Right)
    pylon_tips = []
    for idx, p_pos in enumerate(CRATER_PYLONS):
        tip_world, _inward = build_grapple_pylon(idx, p_pos, center_xy, col, mats)
        pylon_tips.append(tip_world)

    # 3. Jagged branching cyan lightning arcs from ALL 4 pylons to outer rims of
    #    both the bottom ring (Z=12.4, R=4.6) and middle ring (Z=15.2, R=3.8)
    bot_z, bot_r, bot_rw, _ = ring_specs[0]
    mid_z, mid_r, mid_rw, _ = ring_specs[1]

    for idx, tip in enumerate(pylon_tips):
        dir_xy = Vector((tip.x - cx, tip.y - cy, 0.0)).normalized()
        bot_anchor = Vector((
            cx + dir_xy.x * (bot_r + bot_rw * 0.42),
            cy + dir_xy.y * (bot_r + bot_rw * 0.42),
            bot_z,
        ))
        mid_anchor = Vector((
            cx + dir_xy.x * (mid_r + mid_rw * 0.42),
            cy + dir_xy.y * (mid_r + mid_rw * 0.42),
            mid_z,
        ))

        # Primary heavy arc to bottom hero ring
        build_lightning_arc(
            f"CraterLightning_Pylon{idx}_ToBottomRing",
            start=tip,
            end=bot_anchor,
            col=col,
            mat=mats["lightning"],
            seed=1200 + idx * 17,
            r_start=0.105,
            r_end=0.068,
            n_segs=10,
            jitter=0.36,
            arch_z=0.18,
            branches=3,
        )
        # Secondary energetic arc to middle hero ring
        build_lightning_arc(
            f"CraterLightning_Pylon{idx}_ToMiddleRing",
            start=tip,
            end=mid_anchor,
            col=col,
            mat=mats["lightning"],
            seed=1300 + idx * 23,
            r_start=0.088,
            r_end=0.056,
            n_segs=9,
            jitter=0.30,
            arch_z=0.22,
            branches=2,
        )

    return col


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(GLB_DIR, exist_ok=True)
    build()
    out_glb = os.path.join(GLB_DIR, f"{COLLECTION_NAME}.glb")
    exported_count = export_collection_glb(COLLECTION_NAME, out_glb)
    print(f"[CentralCrater] Built and exported {exported_count} objects -> {out_glb}")
