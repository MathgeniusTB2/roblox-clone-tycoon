"""Theme C: crimson_jade_pagoda (Round 4 final rebuild)."""

import math
import bmesh
from mathutils import Vector
from kit_common import (
    make_pbr_material,
    make_emissive_material,
    make_emissive_textured_material,
    create_mesh_object,
    add_box,
    add_box_vertical_uv,
    add_cylinder,
    add_cylinder_vertical_uv,
    add_hollow_ring,
    add_torus,
    add_beam_between,
)


THEME_NAME = "crimson_jade_pagoda"
SKY_HORIZON = (238, 192, 206)  # #EEC0CE luminous rose-blush horizon
SKY_ZENITH = (64, 52, 114)     # #403472 deep twilight indigo zenith


def _add_curved_wall_arc(bm, r_mid: float, thick: float, start_deg: float, end_deg: float,
                         z0: float, z1: float, segs: int, mat_idx: int):
    """Build a single continuous, watertight curved arc prism (zero overlapping boxes or coplanar Z-fights)."""
    r_in = r_mid - thick * 0.5
    r_out = r_mid + thick * 0.5
    rings = []
    for i in range(segs + 1):
        t = i / segs
        a = math.radians(start_deg + (end_deg - start_deg) * t)
        ca, sa = math.cos(a), math.sin(a)
        v_in_b = bm.verts.new((ca * r_in, sa * r_in, z0))
        v_out_b = bm.verts.new((ca * r_out, sa * r_out, z0))
        v_out_t = bm.verts.new((ca * r_out, sa * r_out, z1))
        v_in_t = bm.verts.new((ca * r_in, sa * r_in, z1))
        rings.append((v_in_b, v_out_b, v_out_t, v_in_t))

    created = []
    for i in range(segs):
        a0, a1, a2, a3 = rings[i]
        b0, b1, b2, b3 = rings[i + 1]
        created.append(bm.faces.new((a1, b1, b2, a2)))  # outer face
        created.append(bm.faces.new((b0, a0, a3, b3)))  # inner face
        created.append(bm.faces.new((a3, a2, b2, b3)))  # top cap
        created.append(bm.faces.new((a0, b0, b1, a1)))  # bottom cap
    # End caps
    s0, s1, s2, s3 = rings[0]
    e0, e1, e2, e3 = rings[-1]
    created.append(bm.faces.new((s0, s3, s2, s1)))
    created.append(bm.faces.new((e0, e1, e2, e3)))
    for f in created:
        f.material_index = mat_idx
    bmesh.ops.recalc_face_normals(bm, faces=created)


def _add_pagoda_lantern(bm, pos, timber_mi, gold_mi, glow_mi, arm_anchor):
    """Sculpted ribbed oval/hexagonal lantern with vertical amber-to-ivory emissive gradient."""
    x, y, z = pos
    mid = (0.5 * (arm_anchor[0] + x), 0.5 * (arm_anchor[1] + y), max(arm_anchor[2], z + 0.40))
    add_beam_between(bm, arm_anchor, mid, 0.08, 0.08, timber_mi)
    add_beam_between(bm, mid, (x, y, z + 0.32), 0.07, 0.07, timber_mi)
    add_cylinder(bm, (x, y, z + 0.24), 0.14, 0.18, 0.09, segments=12, mat_idx=timber_mi)
    add_cylinder(bm, (x, y, z - 0.24), 0.18, 0.14, 0.09, segments=12, mat_idx=timber_mi)
    # Explicit vertical UV for warm amber-to-ivory paper gradient
    add_cylinder_vertical_uv(bm, (x, y, z + 0.10), 0.21, 0.15, 0.20, segments=12, mat_idx=glow_mi, cap_ends=False)
    add_cylinder_vertical_uv(bm, (x, y, z - 0.10), 0.15, 0.21, 0.20, segments=12, mat_idx=glow_mi, cap_ends=False)
    add_hollow_ring(bm, (x, y, z), 0.23, 0.19, 0.04, segments=12, mat_idx=gold_mi)
    add_cylinder(bm, (x, y, z - 0.34), 0.04, 0.015, 0.14, segments=8, mat_idx=gold_mi)


def _add_sorin_finial(bm, cx: float, cy: float, z_base: float, mg: int, mtm: int):
    """5-tier stacked bronze sōrin lotus finial with jewel crown replacing the old 3-ring arrow."""
    # Square bronze dew-basin base (roban) + inverted bowl (fukubachi)
    add_box(bm, (cx, cy, z_base + 0.12), (0.78, 0.78, 0.20), mtm)
    add_cylinder(bm, (cx, cy, z_base + 0.30), 0.38, 0.26, 0.20, segments=16, mat_idx=mg)
    # Central bronze pillar shaft
    add_cylinder(bm, (cx, cy, z_base + 1.85), 0.11, 0.055, 3.30, segments=16, mat_idx=mg)
    # 5 stacked graduated bronze lotus/ring tiers (kurin)
    for tier in range(5):
        tz = z_base + 0.62 + tier * 0.42
        r_out = 0.56 - tier * 0.075
        add_hollow_ring(bm, (cx, cy, tz), r_out, r_out - 0.14, 0.10, segments=16, mat_idx=mg)
        add_torus(bm, (cx, cy, tz), r_out - 0.02, 0.036, major_seg=24, minor_seg=8, mat_idx=mtm)
        # Small lotus petal flanges on each tier
        for p in range(4):
            a = math.radians(p * 90 + tier * 22.5)
            add_box(bm, (cx + math.cos(a) * (r_out + 0.03), cy + math.sin(a) * (r_out + 0.03), tz + 0.03),
                    (0.11, 0.08, 0.09), mg, rot_euler=(0, -0.35, a))
    # Flame crown neck (suien) + jewel orb (hōju)
    add_cylinder(bm, (cx, cy, z_base + 2.86), 0.18, 0.08, 0.32, segments=12, mat_idx=mg)
    add_cylinder(bm, (cx, cy, z_base + 3.16), 0.22, 0.22, 0.16, segments=16, mat_idx=mg)
    add_cylinder(bm, (cx, cy, z_base + 3.36), 0.20, 0.04, 0.28, segments=16, mat_idx=mg)


def build_theme(textures: dict) -> dict:
    m_verm = make_pbr_material("pg_vermilion", textures["vermilion_lacquer"], metallic=0.0, specular=0.28, normal_strength=0.42)
    m_jade = make_pbr_material("pg_jade", textures["jade_tile"], metallic=0.05, specular=0.28, normal_strength=0.76)
    m_terra = make_pbr_material("pg_terracotta", textures["terracotta_courtyard"], metallic=0.0, specular=0.24, normal_strength=0.76)
    m_timber = make_pbr_material("pg_timber", textures["dark_timber"], metallic=0.0, specular=0.22, normal_strength=0.64)
    m_granite = make_pbr_material("pg_granite", textures["carved_granite"], metallic=0.0, specular=0.24, normal_strength=0.70)
    m_gold = make_pbr_material("pg_gold", textures["gold_trim"], metallic=0.80, specular=0.30, normal_strength=0.22)

    # Distinct R5 emissives: crimson_jade_pagoda uses Jade-Turquoise lantern-spirit core!
    m_jump = make_emissive_material("pg_jump_gold", (228, 188, 128), strength=1.45)
    m_dash = make_emissive_material("pg_dash_cyan", (68, 192, 224), strength=1.48)
    m_leap = make_emissive_material("pg_leap_jade_spirit", (92, 224, 186), strength=1.58)
    # Warm vertical amber-to-ivory emissive gradient for shoji & paper lanterns (tuned to 0.88 so gradient shows cleanly!)
    m_shoji = make_emissive_textured_material("pg_shoji_gradient", textures["shoji_lantern"], strength=0.88, roughness=0.72)

    pieces = {}

    # 1. t1_zen_courtyard (R5: continuous watertight curved wall-arc + jade crest-cap meshes — ZERO overlapping boxes/black notches!)
    def _courtyard(bm, gi):
        mt, mj, mgr, mg, mv = gi(m_terra), gi(m_jade), gi(m_granite), gi(m_gold), gi(m_verm)
        add_cylinder(bm, (0, 0, -0.05), 8.85, 8.55, 0.60, segments=32, mat_idx=mt)
        add_hollow_ring(bm, (0, 0, 0.34), 8.52, 7.92, 0.18, segments=32, mat_idx=mgr)
        add_hollow_ring(bm, (0, 0, 0.29), 5.65, 5.20, 0.08, segments=32, mat_idx=mj)
        add_cylinder(bm, (0, 2.2, 0.32), 3.65, 3.45, 0.14, segments=20, mat_idx=mgr)
        add_cylinder(bm, (-5.12, -1.92, 0.32), 1.45, 1.32, 0.14, segments=16, mat_idx=mgr)
        add_hollow_ring(bm, (-5.12, -1.92, 0.39), 1.34, 1.10, 0.08, segments=16, mat_idx=mg)

        # Moon gates sit at (+/-4.95, 5.95) -> angles 129.8 deg and 50.2 deg.
        # Build each flanking wing as ONE continuous watertight curved arc wall + overhanging jade cap + gold crest ridge!
        wall_arcs = (
            (142.0, 166.0, 8),  # West outer wall wing
            (103.5, 118.0, 6),  # Inner-west wall wing
            (62.0, 76.5, 6),    # Inner-east wall wing
            (14.0, 38.0, 8),    # East outer wall wing
        )
        for start_deg, end_deg, segs in wall_arcs:
            # Vermilion masonry arc wall (z=0.25..1.52)
            _add_curved_wall_arc(bm, 7.68, 0.34, start_deg, end_deg, 0.25, 1.52, segs, mv)
            # Continuous jade roof-tile crest cap overhanging cleanly (z=1.52..1.70)
            _add_curved_wall_arc(bm, 7.68, 0.58, start_deg - 0.6, end_deg + 0.6, 1.52, 1.70, segs, mj)
            # Continuous gold ridge bead seated flush along top centerline (z=1.70..1.78)
            _add_curved_wall_arc(bm, 7.68, 0.16, start_deg - 0.3, end_deg + 0.3, 1.70, 1.78, segs, mg)

    pieces["t1_zen_courtyard"] = create_mesh_object("t1_zen_courtyard", _courtyard, uv_scale=0.30)

    # 2. t1_moon_gate (R4: clean open walk-through circular moon-gate + low stepped granite threshold!)
    def _moon_gate(bm, gi):
        mv, mgr, mj, mg = gi(m_verm), gi(m_granite), gi(m_jade), gi(m_gold)
        for gx, gy, yaw in ((-4.95, 5.95, 0.58), (4.95, 5.95, -0.58)):
            # Clean open circular ring
            add_hollow_ring(bm, (gx, gy, 1.56), 1.42, 1.06, 0.34, segments=32,
                            mat_idx=mgr, rot_euler=(math.pi * 0.5, 0, yaw))
            add_hollow_ring(bm, (gx, gy, 1.56), 1.50, 1.28, 0.44, segments=32,
                            mat_idx=mv, rot_euler=(math.pi * 0.5, 0, yaw))
            # Low stepped carved-granite threshold directly beneath opening
            add_box(bm, (gx, gy, 0.36), (2.40, 0.86, 0.22), mgr, rot_euler=(0, 0, yaw))
            add_box(bm, (gx, gy, 0.50), (1.88, 0.62, 0.14), mgr, rot_euler=(0, 0, yaw))
            # Side pier plinths framing the moon-gate ring cleanly
            add_box(bm, (gx - math.cos(yaw) * 1.46, gy - math.sin(yaw) * 1.46, 0.84),
                    (0.42, 0.52, 1.12), mv, rot_euler=(0, 0, yaw))
            add_box(bm, (gx + math.cos(yaw) * 1.46, gy + math.sin(yaw) * 1.46, 0.84),
                    (0.42, 0.52, 1.12), mv, rot_euler=(0, 0, yaw))
            # Cap jade eave + gold ridge
            add_box(bm, (gx, gy, 3.06), (2.36, 0.78, 0.18), mj, rot_euler=(0, 0, yaw))
            add_box(bm, (gx, gy, 3.18), (2.52, 0.22, 0.12), mg, rot_euler=(0, 0, yaw))

    pieces["t1_moon_gate"] = create_mesh_object("t1_moon_gate", _moon_gate, uv_scale=0.36)

    # 3. t1_jump_pad (R6: >= 280 tris — beveled outer trim studs & stepped inner collar ring)
    def _jump_pad(bm, gi):
        mj, mv, mg, mjg = gi(m_jade), gi(m_verm), gi(m_gold), gi(m_jump)
        cx, cy = 4.2, -4.4
        add_cylinder(bm, (cx, cy, 0.36), 1.34, 1.20, 0.22, segments=16, mat_idx=mv)
        add_hollow_ring(bm, (cx, cy, 0.53), 1.18, 0.80, 0.14, segments=16, mat_idx=mj)
        add_hollow_ring(bm, (cx, cy, 0.60), 0.96, 0.74, 0.08, segments=16, mat_idx=mg)
        add_cylinder(bm, (cx, cy, 0.51), 0.76, 0.72, 0.09, segments=16, mat_idx=mjg)
        for k in range(8):
            a = math.radians(k * 45)
            add_cylinder(bm, (cx + math.cos(a) * 1.14, cy + math.sin(a) * 1.14, 0.625),
                         0.072, 0.052, 0.06, segments=6, mat_idx=mg)
            if k % 2 == 1:
                add_box(bm, (cx + math.cos(a) * 1.20, cy + math.sin(a) * 1.20, 0.48),
                        (0.24, 0.20, 0.26), mv, rot_euler=(0, 0, a))

    pieces["t1_jump_pad"] = create_mesh_object("t1_jump_pad", _jump_pad, uv_scale=0.40)

    # 4. t2_deck
    def _t2_deck(bm, gi):
        mv, mj, mgr, mtm, mg = gi(m_verm), gi(m_jade), gi(m_granite), gi(m_timber), gi(m_gold)
        cx, cy = 3.8, -2.0
        add_box(bm, (cx, cy, 3.575), (2.86, 2.46, 0.45), mtm)
        add_box(bm, (cx, cy, 3.66), (3.08, 2.68, 0.12), mj)
        add_box(bm, (cx, cy, 3.30), (2.70, 2.30, 0.14), mv)
        for sx in (-1.06, 1.06):
            for sy in (-0.90, 0.90):
                px, py = cx + sx, cy + sy
                add_cylinder(bm, (px, py, 0.27), 0.36, 0.30, 0.58, segments=16, mat_idx=mgr)
                add_hollow_ring(bm, (px, py, 0.58), 0.30, 0.18, 0.08, segments=16, mat_idx=mg)
                add_cylinder(bm, (px, py, 1.89), 0.21, 0.19, 2.58, segments=16, mat_idx=mv)
                add_box(bm, (px, py, 3.12), (0.48, 0.48, 0.14), mtm)
                add_box(bm, (px, py, 3.24), (0.66, 0.66, 0.12), mg)
        add_beam_between(bm, (cx - 1.06, cy - 0.90, 1.65), (cx + 1.06, cy - 0.90, 1.65), 0.16, 0.18, mv)
        add_beam_between(bm, (cx - 1.06, cy + 0.90, 1.65), (cx + 1.06, cy + 0.90, 1.65), 0.16, 0.18, mv)
        for sy in (-1.12, 1.12):
            for rx in (-1.12, -0.38, 0.38, 1.12):
                add_box(bm, (cx + rx, cy + sy, 4.18), (0.10, 0.10, 0.72), mv)
                add_box(bm, (cx + rx, cy + sy, 3.83), (0.18, 0.18, 0.08), mg)
            add_box(bm, (cx, cy + sy, 4.56), (2.68, 0.16, 0.10), mtm)
            add_box(bm, (cx, cy + sy, 4.20), (2.56, 0.08, 0.08), mg)
        for ry in (-0.56, 0.0, 0.56):
            add_box(bm, (cx + 1.28, cy + ry, 4.18), (0.10, 0.10, 0.72), mv)
            add_box(bm, (cx + 1.28, cy + ry, 3.83), (0.18, 0.18, 0.08), mg)
        add_box(bm, (cx + 1.28, cy, 4.574), (0.16, 2.08, 0.10), mtm)

    pieces["t2_deck"] = create_mesh_object("t2_deck", _t2_deck, uv_scale=0.38)

    # 5. t2_dash_rail (R6: >= 260 tris — beveled jade rail cap, carved vermilion support brackets, gold end medallions)
    def _dash_rail(bm, gi):
        mv, mj, mtm, mg, md = gi(m_verm), gi(m_jade), gi(m_timber), gi(m_gold), gi(m_dash)
        cy = -2.0
        add_box(bm, (0.10, cy, 3.60), (4.80, 1.26, 0.34), mtm)
        add_box(bm, (0.10, cy, 3.80), (4.80, 0.42, 0.06), md)
        for sy in (-0.62, 0.62):
            # Two-step beveled jade rail cap
            add_box(bm, (0.10, cy + sy, 3.81), (4.84, 0.16, 0.09), mj)
            add_box(bm, (0.10, cy + sy, 3.87), (4.76, 0.11, 0.045), mg)
        # Carved vermilion crossbeams + angled knee brackets + gold end medallions
        for tx in (-1.6, -0.4, 0.8, 2.0):
            add_box(bm, (tx, cy, 3.38), (0.18, 1.48, 0.18), mv)
            for sy in (-1, 1):
                add_beam_between(bm, (tx, cy + sy * 0.56, 3.28), (tx, cy + sy * 0.72, 3.74), 0.10, 0.09, mv)
                add_cylinder(bm, (tx, cy + sy * 0.76, 3.58), 0.068, 0.056, 0.05,
                             segments=8, mat_idx=mg, rot_euler=(math.pi * 0.5, 0, 0))
        # Decorative gold end medallions at both ends of dash rail
        for ex in (-2.30, 2.50):
            for sy in (-0.62, 0.62):
                add_cylinder(bm, (ex, cy + sy, 3.82), 0.105, 0.092, 0.07,
                             segments=8, mat_idx=mg, rot_euler=(0, math.pi * 0.5, 0))

    pieces["t2_dash_rail"] = create_mesh_object("t2_dash_rail", _dash_rail, uv_scale=0.38)

    # 6. t2_torii_arch
    def _torii_arch(bm, gi):
        mv, mj, mgr, mg, md = gi(m_verm), gi(m_jade), gi(m_granite), gi(m_gold), gi(m_dash)
        cy = -2.0
        for ax in (-1.60, 0.10, 1.80):
            for sy in (-1.02, 1.02):
                add_cylinder(bm, (ax, cy + sy, 0.28), 0.30, 0.24, 0.60, segments=12, mat_idx=mgr)
                add_cylinder(bm, (ax, cy + sy, 3.16), 0.17, 0.15, 5.20, segments=12, mat_idx=mv)
            add_box(bm, (ax, cy, 5.18), (0.20, 2.48, 0.18), mv)
            add_box(bm, (ax, cy, 5.76), (0.34, 2.94, 0.22), mv)
            add_box(bm, (ax, cy, 5.92), (0.44, 3.12, 0.14), mj)
            add_box(bm, (ax, cy, 5.47), (0.24, 0.34, 0.42), mg)
            add_hollow_ring(bm, (ax, cy, 4.52), 0.56, 0.44, 0.12,
                            segments=4, mat_idx=md, rot_euler=(0, math.pi * 0.5, 0))

    pieces["t2_torii_arch"] = create_mesh_object("t2_torii_arch", _torii_arch, uv_scale=0.38)

    # 7. t3_leap_beam (R6: >= 1,600 tris — layered octagonal gold filigree rings, sculpted lotus petal collar base, smooth beveled inner core shroud, 0.45 BU outward clearance)
    def _leap_beam(bm, gi):
        mj, mg, mv, mp = gi(m_jade), gi(m_gold), gi(m_verm), gi(m_leap)
        cx, cy = -5.12, -1.92
        # Stepped octagonal vermilion & gold plinth base
        add_cylinder(bm, (cx, cy, 0.54), 1.18, 0.94, 0.40, segments=16, mat_idx=mv)
        add_hollow_ring(bm, (cx, cy, 0.78), 1.08, 0.56, 0.14, segments=16, mat_idx=mg)
        add_hollow_ring(bm, (cx, cy, 0.90), 0.98, 0.52, 0.10, segments=16, mat_idx=mj)
        # Sculpted double-tier lotus petal collar base (8 outer + 8 staggered inner petals)
        for tier_idx, (rad_p, z_p, tilt, p_h, p_w, p_m) in enumerate((
            (0.92, 1.16, -0.44, 0.62, 0.24, mj),
            (0.76, 1.38, -0.26, 0.52, 0.20, mv),
        )):
            for k in range(8):
                a = math.radians(k * 45 + tier_idx * 22.5)
                px = cx + math.cos(a) * rad_p
                py = cy + math.sin(a) * rad_p
                add_box(bm, (px, py, z_p), (0.30, p_w, p_h), p_m, rot_euler=(0, tilt, a))
                # Sculpted gold petal rib & tip jewel
                add_box(bm, (cx + math.cos(a) * (rad_p + 0.08), cy + math.sin(a) * (rad_p + 0.08), z_p + p_h * 0.44),
                        (0.14, 0.12, 0.16), mg, rot_euler=(0, tilt, a))
        # Smooth beveled inner core shroud rings
        for sz_sh in (1.58, 3.25, 5.05, 6.65):
            add_hollow_ring(bm, (cx, cy, sz_sh), 0.44, 0.34, 0.16, segments=24, mat_idx=mg)
            add_torus(bm, (cx, cy, sz_sh), 0.43, 0.032, major_seg=24, minor_seg=8, mat_idx=mj)
        # Jade-turquoise lantern-spirit energy column
        add_cylinder(bm, (cx, cy, 4.18), 0.34, 0.27, 6.56, segments=28, mat_idx=mp)
        # Layered ornate octagonal gold filigree rings
        for idx, rz in enumerate((2.35, 4.15, 5.88)):
            r_out = 0.88 - idx * 0.05
            rot_o = idx * math.pi * 0.125
            add_hollow_ring(bm, (cx, cy, rz), r_out, r_out - 0.14, 0.14,
                            segments=8, mat_idx=mg, rot_euler=(0, 0, rot_o))
            add_hollow_ring(bm, (cx, cy, rz + 0.09), r_out - 0.04, r_out - 0.14, 0.07,
                            segments=8, mat_idx=mj, rot_euler=(0, 0, rot_o))
            add_torus(bm, (cx, cy, rz - 0.09), r_out - 0.05, 0.034,
                      major_seg=24, minor_seg=8, mat_idx=mg)
            for k in range(8):
                a = math.radians(k * 45) + rot_o
                add_box(bm, (cx + math.cos(a) * (r_out + 0.03), cy + math.sin(a) * (r_out + 0.03), rz),
                        (0.14, 0.10, 0.18), mv if k % 2 == 0 else mg, rot_euler=(0, 0, a))

    pieces["t3_leap_beam"] = create_mesh_object("t3_leap_beam", _leap_beam, uv_scale=0.38, smooth=True, auto_smooth_deg=35.0)

    # 8. t3_entry_terrace (R7: shifted outward cleanly for wide eave clearance + explicit timber bridge landing tab from pagoda wall)
    def _entry_terrace(bm, gi):
        mv, mj, mtm, mg = gi(m_verm), gi(m_jade), gi(m_timber), gi(m_gold)
        dz = 0.26
        tx = -3.62
        add_box(bm, (tx, 0.4, 7.21 + dz), (2.46, 2.36, 0.38), mtm)
        add_box(bm, (tx, 0.4, 7.28 + dz), (2.64, 2.54, 0.12), mj)
        # Explicit short timber bridge landing tab connecting pagoda wall cleanly out to terrace
        add_box(bm, (-1.82, 0.4, 7.21 + dz), (1.16, 1.04, 0.32), mtm)
        add_box(bm, (-1.82, 0.4, 7.28 + dz), (1.20, 1.12, 0.10), mj)
        add_box(bm, (-1.82, -0.14, 7.29 + dz), (1.18, 0.10, 0.12), mg)
        add_box(bm, (-1.82, 0.94, 7.29 + dz), (1.18, 0.10, 0.12), mg)
        # Underside cantilevered support struts lowered cleanly beneath lower eave clearance
        for sy in (-0.64, 0.0, 0.64):
            add_beam_between(bm, (tx - 0.15, 0.4 + sy, 7.02 + dz), (-1.75, 1.35 + sy * 0.42, 6.22), 0.20, 0.22, mv)
        # Clean flat horizontal landing bridge + jade edge curbs + underside collar bracket
        add_beam_between(bm, (tx - 0.78, -0.78, 7.24 + dz), (-4.72, -1.48, 7.24 + dz), 0.92, 0.22, mv)
        add_beam_between(bm, (tx - 0.78, -0.78, 7.36 + dz), (-4.72, -1.48, 7.36 + dz), 1.00, 0.06, mj)
        add_beam_between(bm, (tx - 0.52, -0.58, 6.86 + dz), (-4.70, -1.46, 7.12 + dz), 0.26, 0.22, mtm)
        add_hollow_ring(bm, (-5.12, -1.92, 7.18 + dz), 0.90, 0.46, 0.32, segments=16, mat_idx=mj)
        add_hollow_ring(bm, (-5.12, -1.92, 7.36 + dz), 0.96, 0.52, 0.10, segments=16, mat_idx=mg)
        # Balcony railing posts WITH gold/timber base flange post shoes where every post meets deck!
        for px, py in ((tx - 1.08, 1.44), (tx - 0.12, 1.44), (tx + 0.84, 1.44), (tx - 1.08, 0.45), (tx - 1.08, -0.50)):
            add_box(bm, (px, py, 7.78 + dz), (0.10, 0.10, 0.76), mv)
            add_box(bm, (px, py, 7.42 + dz), (0.20, 0.20, 0.08), mg)
            add_box(bm, (px, py, 7.47 + dz), (0.15, 0.15, 0.06), mtm)
        add_box(bm, (tx - 0.12, 1.44, 8.16 + dz), (2.10, 0.14, 0.10), mtm)
        add_box(bm, (tx - 1.08, 0.45, 8.174 + dz), (0.14, 1.88, 0.10), mtm)

    pieces["t3_entry_terrace"] = create_mesh_object("t3_entry_terrace", _entry_terrace, uv_scale=0.55)

    # 9. t3_pagoda_spire (R4: hip ridges seated strictly ON TOP of roof hip edges, gradient shoji/lanterns, 5-tier sōrin finial!)
    def _pagoda_spire(bm, gi):
        mv, mj, mgr, mtm = gi(m_verm), gi(m_jade), gi(m_granite), gi(m_timber)
        mg, msh = gi(m_gold), gi(m_shoji)
        cx, cy = 0.0, 2.2
        add_box(bm, (cx, cy, 0.85), (4.6, 4.6, 1.20), mgr)
        add_box(bm, (cx, cy, 1.48), (4.76, 4.76, 0.14), mg)

        tier_specs = [
            (1.50, 3.60, 2.50, 5.10, True),
            (4.15, 3.00, 2.25, 4.35, True),
            (6.55, 2.42, 2.00, 3.55, True),
            (8.70, 1.90, 1.85, 2.98, False),
        ]
        for idx, (zb, cw, ch, ew, has_lantern) in enumerate(tier_specs):
            zc = zb + ch * 0.5
            add_box(bm, (cx, cy, zc), (cw, cw, ch), mv)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    add_box(bm, (cx + sx * cw * 0.5, cy + sy * cw * 0.5, zc),
                            (0.24, 0.24, ch + 0.04), mtm)

            # Warm vertical amber-to-ivory gradient shoji windows with clean non-overlapping outer rails,
            # 4 raised dark-wood corner joinery blocks (+0.01 BU), and fine 3x2 muntin lattice!
            win_w = cw * 0.52
            win_h = ch * 0.62
            ft = 0.048
            def _add_shoji_window(wx, wy, wz, normal_axis, sign):
                if normal_axis == "Y":
                    add_box_vertical_uv(bm, (wx, wy, wz), (win_w, 0.06, win_h), msh)
                    y_f = wy + sign * 0.036   # +0.006 clear of paper front face (+0.030)
                    y_h = wy + sign * 0.044   # horizontal muntins & outer rails proud of verticals
                    y_c = wy + sign * 0.055   # corner joinery cap blocks +0.011 proud of outer rails!
                    # Non-overlapping outer wood frame rails
                    add_box(bm, (wx, y_h, wz + win_h * 0.5), (win_w - ft * 0.9, 0.036, ft), mtm)
                    add_box(bm, (wx, y_h, wz - win_h * 0.5), (win_w - ft * 0.9, 0.036, ft), mtm)
                    add_box(bm, (wx - win_w * 0.5, y_h, wz), (ft, 0.036, win_h - ft * 0.9), mtm)
                    add_box(bm, (wx + win_w * 0.5, y_h, wz), (ft, 0.036, win_h - ft * 0.9), mtm)
                    # 4 raised dark-wood corner joinery blocks (+0.01 BU proud, ZERO corner dots!)
                    for sx_c in (-1, 1):
                        for sz_c in (-1, 1):
                            add_box(bm, (wx + sx_c * win_w * 0.5, y_c, wz + sz_c * win_h * 0.5),
                                    (ft + 0.022, 0.048, ft + 0.022), mtm)
                    # 2 fine inner vertical muntins (3 columns)
                    for col_off in (-win_w / 6.0, win_w / 6.0):
                        add_box(bm, (wx + col_off, y_f, wz), (0.026, 0.028, win_h - ft), mtm)
                    # 1 fine inner horizontal muntin (2 rows)
                    add_box(bm, (wx, y_h, wz), (win_w - ft, 0.026, 0.026), mtm)
                else:
                    add_box_vertical_uv(bm, (wx, wy, wz), (0.06, win_w, win_h), msh)
                    x_f = wx + sign * 0.036
                    x_h = wx + sign * 0.044
                    x_c = wx + sign * 0.055
                    add_box(bm, (x_h, wy, wz + win_h * 0.5), (0.036, win_w - ft * 0.9, ft), mtm)
                    add_box(bm, (x_h, wy, wz - win_h * 0.5), (0.036, win_w - ft * 0.9, ft), mtm)
                    add_box(bm, (x_h, wy - win_w * 0.5, wz), (0.036, ft, win_h - ft * 0.9), mtm)
                    add_box(bm, (x_h, wy + win_w * 0.5, wz), (0.036, ft, win_h - ft * 0.9), mtm)
                    for sy_c in (-1, 1):
                        for sz_c in (-1, 1):
                            add_box(bm, (x_c, wy + sy_c * win_w * 0.5, wz + sz_c * win_h * 0.5),
                                    (0.048, ft + 0.022, ft + 0.022), mtm)
                    for col_off in (-win_w / 6.0, win_w / 6.0):
                        add_box(bm, (x_f, wy + col_off, wz), (0.028, 0.026, win_h - ft), mtm)
                    add_box(bm, (x_h, wy, wz), (0.026, win_w - ft, 0.026), mtm)

            _add_shoji_window(cx, cy - cw * 0.505, zc, "Y", -1.0)
            _add_shoji_window(cx + cw * 0.505, cy, zc, "X", 1.0)
            _add_shoji_window(cx - cw * 0.505, cy, zc, "X", -1.0)

            # Rear elevation (+Y face) with matching fine muntin lattice
            ry = cy + cw * 0.505
            _add_shoji_window(cx, ry, zc, "Y", 1.0)
            for px in (-cw * 0.34, cw * 0.34):
                add_box(bm, (cx + px, ry + 0.06, zc), (0.18, 0.16, ch * 0.92), mv)
            add_box(bm, (cx, ry + 0.24, zc + ch * 0.36), (cw * 0.72, 0.44, 0.14), mj, rot_euler=(0.24, 0, 0))
            if idx <= 1:
                for rx_r in (-cw * 0.34, cw * 0.34):
                    add_box(bm, (cx + rx_r, ry + 0.08, zb + ch * 0.22), (cw * 0.18, 0.14, ch * 0.34), mgr)

            # Stepped timber corbel brackets under eaves
            eave_z = zb + ch
            add_box(bm, (cx, cy, eave_z - 0.12), (cw + 0.44, cw + 0.44, 0.16), mtm)
            add_box(bm, (cx, cy, eave_z), (cw + 0.84, cw + 0.84, 0.14), mv)
            # Jade-tiled hipped roof eave (4-sided pyramid cone rotated pi/4 so corners sit at +/-45 deg!)
            cone_h = 0.42
            r_bot = ew * 0.70
            r_top = cw * 0.62
            add_cylinder(bm, (cx, cy, eave_z + 0.24), r_bot, r_top, cone_h,
                         segments=4, mat_idx=mj, rot_euler=(0, 0, math.pi * 0.25))

            # EXACT hip-edge coordinates along 45-degree diagonals (offset strictly ABOVE jade slope!)
            inv_sqrt2 = math.sqrt(0.5)
            d_top = r_top * inv_sqrt2
            d_bot = r_bot * inv_sqrt2
            z_top = eave_z + 0.24 + cone_h * 0.5 + 0.055
            z_bot = eave_z + 0.24 - cone_h * 0.5 + 0.055

            for sx in (-1, 1):
                for sy in (-1, 1):
                    # Multi-segment smoothly curved upturned gold hip ridge (8 overlapping smooth segments)
                    n_seg = 8
                    d_end = d_bot + 0.22
                    pts = []
                    for s_i in range(n_seg + 1):
                        t = s_i / float(n_seg)
                        d_cur = d_top + (d_end - d_top) * t
                        # Gentle catenary sag on main slope curving smoothly upward at corner eave tip!
                        z_lin = z_top + (z_bot - z_top) * min(t / 0.82, 1.0)
                        z_lift = 0.24 * max(0.0, (t - 0.58) / 0.42) ** 2.0 - 0.04 * math.sin(math.pi * min(t / 0.80, 1.0))
                        pts.append((cx + sx * d_cur, cy + sy * d_cur, z_lin + z_lift))
                    for s_i in range(n_seg):
                        w_seg = 0.148 - 0.032 * (s_i / float(n_seg))
                        h_seg = 0.118 - 0.024 * (s_i / float(n_seg))
                        add_beam_between(bm, pts[s_i], pts[s_i + 1], w_seg, h_seg, mg)
                    # Upper hip collar cap where ridge meets upper wall corner
                    add_box(bm, pts[0], (0.20, 0.20, 0.14), mg, rot_euler=(0, 0, math.pi * 0.25))
                    # Sculpted gold lotus tip finial cap at upturned corner tip
                    add_cylinder(bm, (pts[-1][0], pts[-1][1], pts[-1][2] + 0.02),
                                 0.085, 0.052, 0.12, segments=8, mat_idx=mg)
                    # Dark timber eave support bracket flush underneath roof corner
                    p_br_in = (cx + sx * (cw * 0.48), cy + sy * (cw * 0.48), eave_z - 0.04)
                    p_br_out = (cx + sx * (d_bot * 0.94), cy + sy * (d_bot * 0.94), eave_z + 0.06)
                    add_beam_between(bm, p_br_in, p_br_out, 0.12, 0.12, mtm)

                    # Symmetric hanging lantern on 3 outer corners (omit SW/terrace-side corner so zero deck/railing clip!)
                    if has_lantern and not (sx == -1 and sy == -1):
                        lx = cx + sx * (d_bot + 0.28)
                        ly = cy + sy * (d_bot + 0.28)
                        lz = eave_z - 0.46
                        anchor = (cx + sx * (d_bot * 0.92), cy + sy * (d_bot * 0.92), eave_z + 0.06)
                        _add_pagoda_lantern(bm, (lx, ly, lz), mtm, mg, msh, anchor)

        # Distinct R5 5-tier stacked bronze sōrin lotus finial with jewel crown
        _add_sorin_finial(bm, cx, cy, 10.95, mg, mtm)

    pieces["t3_pagoda_spire"] = create_mesh_object(
        "t3_pagoda_spire", _pagoda_spire, uv_scale=0.34, custom_uv_mats=[m_shoji]
    )

    return {
        "theme": THEME_NAME,
        "pieces": pieces,
        "sky_horizon": SKY_HORIZON,
        "sky_zenith": SKY_ZENITH,
        "avatars": [
            ("avatar_t1", (1.4, -5.8, 0.25), 25.0),
            ("avatar_t2", (3.8, -2.0, 3.80), -90.0),
            ("avatar_t3", (-3.62, 0.4, 7.66), 15.0),
        ],
        "closeup_cam": ((2.4, -6.2, 9.7), (0.0, 1.4, 7.6), 40.0),
        "topdown_cam": ((0.0, -0.2, 37.5), (0.0, 0.2, 1.8), 35.0),
        # R6: Boosted key-to-fill contrast for crisp silhouette separation (hero/opposite std >= 42)
        "lighting": dict(sun_energy=3.15, sun_color=(1.0, 0.93, 0.86), sun_rot_deg=(46, 0, 36),
                         world_strength=0.88, world_color=(0.76, 0.68, 0.86),
                         fill_energy=0.78, rim_energy=0.92, back_energy=1.18),
    }
