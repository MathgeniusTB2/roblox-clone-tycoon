"""
Module #13: SummitAstrolabe — Standalone Hero Summit Landmark.
Builds ONLY the 'SummitAstrolabe' collection centered at
ANCHORS["summit_astrolabe"]["center"] = (0.0, 11.5, 21.8).

Blender 3.4.1 compatible. Exports SummitAstrolabe.glb when run directly.
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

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


def _new_mesh_obj(name, bm, mat, col, smooth=False, location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    if mat is not None:
        obj.data.materials.append(mat)
    link_to_collection(obj, col)
    if smooth:
        set_smooth(obj)
    else:
        set_flat(obj)
    return obj


def _make_beveled_disc_bm(radius, z_bot, z_top, segs=48, bevel_h=0.05, bevel_r=0.05):
    """Creates a clean closed circular stepped tier with a crisp top chamfer."""
    bm = bmesh.new()
    profile = [
        (0.001, z_bot),
        (radius, z_bot),
        (radius, max(z_bot + 0.01, z_top - bevel_h)),
        (max(0.01, radius - bevel_r), z_top),
        (0.001, z_top),
    ]
    rings = []
    for r, z in profile:
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)

    for ri in range(len(rings) - 1):
        r0 = rings[ri]
        r1 = rings[ri + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    # Cap bottom and top cleanly
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    return bm


def _make_chamfered_ring_bm(radius_inner, radius_outer, height, chamfer=0.035, segs=64):
    """
    Creates a thick machined/chamfered cylindrical band centered at origin
    with axis along Z. Great for armillary rings and dais gold trims.
    """
    bm = bmesh.new()
    hh = height * 0.5
    c = min(chamfer, (radius_outer - radius_inner) * 0.35, hh * 0.45)

    profile = [
        (radius_inner + c, -hh),
        (radius_outer - c, -hh),
        (radius_outer, -hh + c),
        (radius_outer, hh - c),
        (radius_outer - c, hh),
        (radius_inner + c, hh),
        (radius_inner, hh - c),
        (radius_inner, -hh + c),
    ]

    rings = []
    for r, z in profile:
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)

    n_prof = len(profile)
    for pi in range(n_prof):
        p0 = rings[pi]
        p1 = rings[(pi + 1) % n_prof]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((p0[i], p0[ni], p1[ni], p1[i]))
    return bm


def _make_box_bm(sx, sy, sz, center=(0.0, 0.0, 0.0)):
    bm = bmesh.new()
    mat = Matrix.Translation(center) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    return bm


def _make_fluted_shaft_bm(r_bot, r_top, z_bot, z_top, flutes=12, segs_per_flute=2):
    """Creates a classical stone column shaft with crisp alternating fluting."""
    bm = bmesh.new()
    segs = flutes * segs_per_flute
    z_levels = [z_bot, z_bot + 0.12, z_top - 0.12, z_top]
    rings = []
    for zi, z in enumerate(z_levels):
        t = (z - z_bot) / max(1e-6, (z_top - z_bot))
        base_r = r_bot * (1.0 - t) + r_top * t
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            # Subtle flute indentation along middle of shaft
            if zi in (1, 2) and (i % segs_per_flute == 1):
                r = base_r * 0.90
            else:
                r = base_r
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)

    for ri in range(len(rings) - 1):
        r0 = rings[ri]
        r1 = rings[ri + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return bm


def _make_beam_cylinder_bm(r_bot, r_top, z_bot, z_top, segs=36):
    """Open-ended tapered cylinder for soft translucent vertical ascension beam."""
    bm = bmesh.new()
    ring_bot = []
    ring_top = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        ring_bot.append(bm.verts.new((r_bot * ca, r_bot * sa, z_bot)))
        ring_top.append(bm.verts.new((r_top * ca, r_top * sa, z_top)))
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new((ring_bot[i], ring_bot[ni], ring_top[ni], ring_top[i]))
    return bm


def _make_translucent_mat(name, base_color, emission_color, emission_strength, alpha):
    mat = make_mat(
        name,
        base_color=base_color,
        roughness=0.15,
        metallic=0.0,
        emission_color=emission_color,
        emission_strength=emission_strength,
        alpha=alpha,
    )
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "shadow_method"):
        mat.shadow_method = "NONE"
    return mat


def _build_dais(col, cx, cy, z0, mats):
    """
    Ornate 3-tier circular marble & gold stepped dais rising from Z=21.8 to Z=22.7.
    """
    tiers = [
        ("Dais_Tier1_Marble", 4.60, z0 + 0.00, z0 + 0.30, 0.05, 0.06, 48),
        ("Dais_Tier2_Marble", 3.95, z0 + 0.30, z0 + 0.60, 0.05, 0.06, 48),
        ("Dais_Tier3_Marble", 3.30, z0 + 0.60, z0 + 0.90, 0.04, 0.05, 48),
    ]
    for name, radius, zb, zt, bh, br, segs in tiers:
        bm = _make_beveled_disc_bm(radius, zb, zt, segs=segs, bevel_h=bh, bevel_r=br)
        _new_mesh_obj(name, bm, mats["marble_light"], col, smooth=False, location=(cx, cy, 0.0))

        # Crisp metallic gold trim ring crowning each tier edge
        bm_trim = _make_chamfered_ring_bm(radius - 0.14, radius + 0.04, 0.075, chamfer=0.018, segs=48)
        _new_mesh_obj(
            f"{name}_GoldTrim",
            bm_trim,
            mats["gold"],
            col,
            smooth=True,
            location=(cx, cy, zt - 0.025),
        )

    top_z = z0 + 0.90  # 22.70

    # Recessed dark-slate compass inlay ring on the top dais platform
    bm_inlay = _make_chamfered_ring_bm(1.15, 2.55, 0.03, chamfer=0.008, segs=48)
    _new_mesh_obj(
        "Dais_CompassInlay_Slate",
        bm_inlay,
        mats["marble_dark"],
        col,
        smooth=False,
        location=(cx, cy, top_z + 0.008),
    )

    # Outer gold ring around the compass inlay
    bm_inlay_gold = _make_chamfered_ring_bm(2.50, 2.64, 0.045, chamfer=0.012, segs=48)
    _new_mesh_obj(
        "Dais_CompassRing_Gold",
        bm_inlay_gold,
        mats["gold"],
        col,
        smooth=True,
        location=(cx, cy, top_z + 0.018),
    )

    # 8 radial gold meridian inlay spokes across the top dais surface
    for i in range(8):
        angle = i * (math.pi / 4.0)
        is_cardinal = (i % 2 == 0)
        spoke_len = 2.05 if is_cardinal else 1.75
        spoke_w = 0.12 if is_cardinal else 0.07
        bm_spoke = _make_box_bm(spoke_len, spoke_w, 0.035, center=(1.52, 0.0, 0.0))
        _new_mesh_obj(
            f"Dais_Spoke_{i}",
            bm_spoke,
            mats["gold"],
            col,
            smooth=False,
            location=(cx, cy, top_z + 0.016),
            rotation=(0.0, 0.0, angle),
        )

    # Central pedestal emitter socket where the ascension beam emerges
    bm_sock_base = _make_beveled_disc_bm(1.18, top_z, top_z + 0.22, segs=32, bevel_h=0.05, bevel_r=0.06)
    _new_mesh_obj("Dais_CoreSocket_Slate", bm_sock_base, mats["stone_slate"], col, smooth=False, location=(cx, cy, 0.0))

    bm_sock_gold = _make_chamfered_ring_bm(0.76, 1.14, 0.16, chamfer=0.03, segs=36)
    _new_mesh_obj("Dais_CoreSocket_Gold", bm_sock_gold, mats["gold"], col, smooth=True, location=(cx, cy, top_z + 0.22))

    bm_sock_glow = _make_beveled_disc_bm(0.74, top_z + 0.04, top_z + 0.18, segs=32, bevel_h=0.02, bevel_r=0.02)
    _new_mesh_obj("Dais_CoreEmitter_Glow", bm_sock_glow, mats["sun_core"], col, smooth=True, location=(cx, cy, 0.0))


def _build_corner_pillars(col, cx, cy, base_z, meridian_z, mats):
    """
    4 classical stone corner pillars around the dais perimeter (45, 135, 225, 315 deg)
    with gold plinth bases and capitals supporting the outer horizontal meridian band.
    """
    pillar_r = 2.94
    pillar_h = meridian_z - base_z  # 26.20 - 22.70 = 3.50
    angles_deg = [45, 135, 225, 315]

    for idx, deg in enumerate(angles_deg):
        rad = math.radians(deg)
        px = cx + pillar_r * math.cos(rad)
        py = cy + pillar_r * math.sin(rad)

        # 1. Square stone plinth base
        bm_plinth = _make_box_bm(0.72, 0.72, 0.22, center=(0.0, 0.0, base_z + 0.11))
        _new_mesh_obj(
            f"Pillar_{idx}_Plinth",
            bm_plinth,
            mats["stone_slate"],
            col,
            smooth=False,
            location=(px, py, 0.0),
            rotation=(0.0, 0.0, rad),
        )

        # 2. Gold torus base collar
        bm_base_gold = _make_chamfered_ring_bm(0.16, 0.34, 0.14, chamfer=0.03, segs=24)
        _new_mesh_obj(
            f"Pillar_{idx}_BaseGold",
            bm_base_gold,
            mats["gold"],
            col,
            smooth=True,
            location=(px, py, base_z + 0.29),
        )

        # 3. Classical fluted stone shaft
        bm_shaft = _make_fluted_shaft_bm(0.24, 0.20, base_z + 0.34, meridian_z - 0.42, flutes=10, segs_per_flute=2)
        _new_mesh_obj(
            f"Pillar_{idx}_Shaft",
            bm_shaft,
            mats["stone_slate"],
            col,
            smooth=False,
            location=(px, py, 0.0),
            rotation=(0.0, 0.0, rad),
        )

        # 4. Gold necking ring
        bm_neck = _make_chamfered_ring_bm(0.17, 0.27, 0.10, chamfer=0.02, segs=24)
        _new_mesh_obj(
            f"Pillar_{idx}_NeckGold",
            bm_neck,
            mats["gold"],
            col,
            smooth=True,
            location=(px, py, meridian_z - 0.44),
        )

        # 5. Flared stone capital
        bm_cap_stone = _make_beveled_disc_bm(0.32, meridian_z - 0.40, meridian_z - 0.22, segs=16, bevel_h=0.06, bevel_r=0.04)
        _new_mesh_obj(
            f"Pillar_{idx}_Capital",
            bm_cap_stone,
            mats["marble_light"],
            col,
            smooth=False,
            location=(px, py, 0.0),
            rotation=(0.0, 0.0, rad),
        )

        # 6. Square gold abacus cap directly supporting the meridian band
        bm_abacus = _make_box_bm(0.62, 0.62, 0.14, center=(0.0, 0.0, meridian_z - 0.15))
        _new_mesh_obj(
            f"Pillar_{idx}_AbacusGold",
            bm_abacus,
            mats["gold"],
            col,
            smooth=False,
            location=(px, py, 0.0),
            rotation=(0.0, 0.0, rad),
        )


def _build_armillary_sphere(col, cx, cy, center_z, dais_top_z, mats):
    """
    Grand Golden Armillary Sphere centered at (cx, cy, 26.2), radius 3.0:
      - Outer horizontal meridian band + dark celestial inlay track + degree studs
      - 3 thick intersecting chamfered metallic gold rings at skewed celestial angles
      - Lower gold cradle arcs anchoring into dais socket
      - Central glowing golden-white sun core sphere + soft corona
      - Diagonal brass celestial pointer arrow
    """
    center = (cx, cy, center_z)

    # --- 1. Outer horizontal meridian band (radius ~3.0) ---
    bm_merid = _make_chamfered_ring_bm(2.68, 3.06, 0.34, chamfer=0.04, segs=64)
    _new_mesh_obj("Armillary_MeridianBand_Gold", bm_merid, mats["gold"], col, smooth=True, location=center)

    # Upper & lower raised lips for silhouette richness
    for side, z_off in (("Top", 0.16), ("Bot", -0.16)):
        bm_lip = _make_chamfered_ring_bm(2.62, 3.12, 0.09, chamfer=0.02, segs=64)
        _new_mesh_obj(
            f"Armillary_MeridianLip_{side}",
            bm_lip,
            mats["gold"],
            col,
            smooth=True,
            location=(cx, cy, center_z + z_off),
        )

    # Dark slate celestial track inlaid around outer face of meridian band
    bm_track = _make_chamfered_ring_bm(3.03, 3.09, 0.12, chamfer=0.015, segs=64)
    _new_mesh_obj("Armillary_MeridianTrack_Slate", bm_track, mats["marble_dark"], col, smooth=True, location=center)

    # 24 small brass degree boss studs around the meridian band
    bm_studs = bmesh.new()
    for i in range(24):
        a = 2.0 * math.pi * i / 24.0
        sx = 3.11 * math.cos(a)
        sy = 3.11 * math.sin(a)
        rot_m = Matrix.Rotation(a, 4, "Z")
        mat_s = Matrix.Translation((sx, sy, 0.0)) @ rot_m @ Matrix.Diagonal((0.06, 0.06, 0.08, 1.0))
        bmesh.ops.create_cube(bm_studs, size=1.0, matrix=mat_s)
    _new_mesh_obj("Armillary_MeridianStuds", bm_studs, mats["brass"], col, smooth=False, location=center)

    # --- 2. Three thick intersecting chamfered metallic gold rings ---
    # Staggered radii avoid coplanar Z-fighting while reading as a grand nested sphere.
    ring_specs = [
        ("Armillary_Ring_OuterEcliptic", 2.38, 2.66, 0.24, (math.radians(66), math.radians(16), math.radians(12))),
        ("Armillary_Ring_MidColure",     2.12, 2.40, 0.22, (math.radians(108), math.radians(-38), math.radians(52))),
        ("Armillary_Ring_InnerEquinox",  1.86, 2.12, 0.20, (math.radians(42), math.radians(54), math.radians(-28))),
    ]
    for name, r_in, r_out, h, rot in ring_specs:
        bm_r = _make_chamfered_ring_bm(r_in, r_out, h, chamfer=0.036, segs=64)
        _new_mesh_obj(name, bm_r, mats["gold"], col, smooth=True, location=center, rotation=rot)

        # Contrasting brass rivet ring detail on outer edge
        bm_trim = _make_chamfered_ring_bm(r_out - 0.02, r_out + 0.045, h * 0.36, chamfer=0.012, segs=48)
        _new_mesh_obj(f"{name}_Trim", bm_trim, mats["brass"], col, smooth=True, location=center, rotation=rot)

    # --- 3. Lower cradle ring anchoring the sphere into the dais core ---
    cradle_rot = (math.radians(90), 0.0, 0.0)
    bm_cradle = _make_chamfered_ring_bm(2.58, 2.80, 0.16, chamfer=0.025, segs=48)
    # Keep only the lower semicircle cradle so it doesn't clutter the top beam
    to_del = [v for v in bm_cradle.verts if v.co.y > 0.22]
    if to_del:
        bmesh.ops.delete(bm_cradle, geom=to_del, context="VERTS")
    _new_mesh_obj("Armillary_LowerCradle_A", bm_cradle, mats["brass"], col, smooth=True, location=center, rotation=cradle_rot)

    bm_cradle_b = _make_chamfered_ring_bm(2.58, 2.80, 0.16, chamfer=0.025, segs=48)
    to_del_b = [v for v in bm_cradle_b.verts if v.co.y > 0.22]
    if to_del_b:
        bmesh.ops.delete(bm_cradle_b, geom=to_del_b, context="VERTS")
    _new_mesh_obj(
        "Armillary_LowerCradle_B",
        bm_cradle_b,
        mats["brass"],
        col,
        smooth=True,
        location=center,
        rotation=(math.radians(90), 0.0, math.radians(90)),
    )

    # Short vertical gold pedestal post under the cradle meeting the dais socket
    post_h = (center_z - 2.60) - (dais_top_z + 0.16)
    if post_h > 0.1:
        bm_post = bmesh.new()
        bmesh.ops.create_cone(
            bm_post,
            cap_ends=True,
            cap_tris=False,
            segments=20,
            radius1=0.38,
            radius2=0.26,
            depth=post_h,
            matrix=Matrix.Translation((0.0, 0.0, dais_top_z + 0.16 + post_h * 0.5)),
        )
        _new_mesh_obj("Armillary_PedestalSupport", bm_post, mats["gold"], col, smooth=True, location=(cx, cy, 0.0))

    # --- 4. Central glowing golden-white sun core sphere ---
    bm_sun = bmesh.new()
    bmesh.ops.create_uvsphere(bm_sun, u_segments=28, v_segments=18, radius=0.68)
    _new_mesh_obj("Armillary_SunCore", bm_sun, mats["sun_core"], col, smooth=True, location=center)

    bm_corona = bmesh.new()
    bmesh.ops.create_uvsphere(bm_corona, u_segments=24, v_segments=16, radius=0.96)
    _new_mesh_obj("Armillary_SunCorona", bm_corona, mats["sun_corona"], col, smooth=True, location=center)

    # --- 5. Diagonal brass celestial pointer arrow ---
    # Tilted from lower-left-front toward upper-right-back to read crisply on hero camera
    arrow_rot = (math.radians(14), math.radians(44), math.radians(-18))

    # Tapered shaft along local Z
    bm_arrow_shaft = bmesh.new()
    bmesh.ops.create_cone(
        bm_arrow_shaft,
        cap_ends=True,
        cap_tris=False,
        segments=16,
        radius1=0.10,
        radius2=0.065,
        depth=7.4,
    )
    _new_mesh_obj("Armillary_PointerShaft", bm_arrow_shaft, mats["brass"], col, smooth=True, location=center, rotation=arrow_rot)

    # Sculpted broadhead spear tip at local +Z end
    bm_tip = bmesh.new()
    bmesh.ops.create_cone(
        bm_tip,
        cap_ends=True,
        cap_tris=False,
        segments=4,
        radius1=0.34,
        radius2=0.01,
        depth=0.95,
        matrix=Matrix.Translation((0.0, 0.0, 3.85)) @ Matrix.Diagonal((1.0, 0.36, 1.0, 1.0)),
    )
    _new_mesh_obj("Armillary_PointerHead", bm_tip, mats["gold"], col, smooth=False, location=center, rotation=arrow_rot)

    # Decorative diamond counterweight collar at local -Z end
    bm_tail = bmesh.new()
    bmesh.ops.create_cone(
        bm_tail,
        cap_ends=True,
        cap_tris=False,
        segments=4,
        radius1=0.30,
        radius2=0.08,
        depth=0.72,
        matrix=Matrix.Translation((0.0, 0.0, -3.55)) @ Matrix.Diagonal((1.0, 0.32, 1.0, 1.0)),
    )
    _new_mesh_obj("Armillary_PointerTail", bm_tail, mats["gold"], col, smooth=False, location=center, rotation=arrow_rot)

    # Decorative brass collar rings clamping arrow near outer armillary rim
    for z_pos in (-2.55, 2.55):
        bm_collar = _make_chamfered_ring_bm(0.06, 0.22, 0.16, chamfer=0.025, segs=20)
        bmesh.ops.translate(bm_collar, verts=bm_collar.verts, vec=(0.0, 0.0, z_pos))
        _new_mesh_obj(
            f"Armillary_PointerCollar_{'Top' if z_pos > 0 else 'Bot'}",
            bm_collar,
            mats["gold"],
            col,
            smooth=True,
            location=center,
            rotation=arrow_rot,
        )


def _build_ascension_beam(col, cx, cy, z_bot, z_top, mats):
    """
    Multi-layered nested translucent golden vertical ascension beam
    shooting cleanly straight up from the dais core (Z=22.7) to Z=52.0.
    """
    layers = [
        ("AscensionBeam_Core", 0.38, 0.52, mats["beam_core"]),
        ("AscensionBeam_Mid",  0.72, 1.02, mats["beam_mid"]),
        ("AscensionBeam_Halo", 1.24, 1.78, mats["beam_halo"]),
    ]
    for name, rb, rt, mat in layers:
        bm = _make_beam_cylinder_bm(rb, rt, z_bot, z_top, segs=36)
        _new_mesh_obj(name, bm, mat, col, smooth=True, location=(cx, cy, 0.0))

    # Subtle glowing horizontal energy accent rings near the beam emitter mouth
    for i, (zr, ri, ro) in enumerate([
        (z_bot + 0.45, 0.62, 0.86),
        (z_bot + 1.25, 0.78, 0.98),
    ]):
        bm_e = _make_chamfered_ring_bm(ri, ro, 0.07, chamfer=0.015, segs=36)
        _new_mesh_obj(f"AscensionBeam_Ring_{i}", bm_e, mats["beam_mid"], col, smooth=True, location=(cx, cy, zr))


def build():
    """Builds the SummitAstrolabe collection centered at ANCHORS['summit_astrolabe']."""
    col = get_or_create_collection("SummitAstrolabe")
    cx, cy, z0 = ANCHORS["summit_astrolabe"]["center"]
    dais_top_z = z0 + 0.90  # 22.70
    meridian_z = 26.20
    beam_top_z = 52.00

    mats = {
        "marble_light": make_mat("Astro_Marble_Light", (0.90, 0.88, 0.83), roughness=0.38, metallic=0.05),
        "marble_dark":  make_mat("Astro_Marble_Dark",  (0.18, 0.22, 0.30), roughness=0.35, metallic=0.10),
        "stone_slate":  make_mat("Astro_Stone_Slate",  (0.36, 0.42, 0.52), roughness=0.58, metallic=0.04),
        "gold":         make_mat("Astro_Gold",         (0.98, 0.76, 0.20), roughness=0.22, metallic=0.92),
        "brass":        make_mat("Astro_Brass",        (0.86, 0.62, 0.16), roughness=0.32, metallic=0.88),
        "sun_core": make_mat(
            "Astro_Sun_Core",
            base_color=(1.00, 0.94, 0.72),
            roughness=0.12,
            metallic=0.0,
            emission_color=(1.00, 0.88, 0.48),
            emission_strength=4.5,
        ),
        "sun_corona": _make_translucent_mat(
            "Astro_Sun_Corona",
            base_color=(1.00, 0.82, 0.32),
            emission_color=(1.00, 0.80, 0.28),
            emission_strength=1.8,
            alpha=0.32,
        ),
        "beam_core": _make_translucent_mat(
            "Astro_Beam_Core",
            base_color=(1.00, 0.90, 0.52),
            emission_color=(1.00, 0.88, 0.45),
            emission_strength=1.6,
            alpha=0.44,
        ),
        "beam_mid": _make_translucent_mat(
            "Astro_Beam_Mid",
            base_color=(1.00, 0.82, 0.30),
            emission_color=(1.00, 0.78, 0.24),
            emission_strength=1.6,
            alpha=0.33,
        ),
        "beam_halo": _make_translucent_mat(
            "Astro_Beam_Halo",
            base_color=(1.00, 0.76, 0.22),
            emission_color=(1.00, 0.72, 0.18),
            emission_strength=1.6,
            alpha=0.25,
        ),
    }

    _build_dais(col, cx, cy, z0, mats)
    _build_corner_pillars(col, cx, cy, dais_top_z, meridian_z, mats)
    _build_armillary_sphere(col, cx, cy, meridian_z, dais_top_z, mats)
    _build_ascension_beam(col, cx, cy, dais_top_z, beam_top_z, mats)
    return col


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(GLB_DIR, exist_ok=True)
    col = build()
    out_glb = os.path.join(GLB_DIR, "SummitAstrolabe.glb")
    exported = export_collection_glb(col.name, out_glb)
    print(f"[SummitAstrolabe] Exported {exported} objects -> {out_glb}")
