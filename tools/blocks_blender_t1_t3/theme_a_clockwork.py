"""Theme A: sunlit_clockwork (Round 4 final rebuild)."""

import math
from kit_common import (
    make_pbr_material,
    make_emissive_material,
    create_mesh_object,
    add_box,
    add_cylinder,
    add_flat_dial_disc,
    add_hollow_ring,
    add_torus,
    add_beam_between,
    add_toothed_gear,
)


THEME_NAME = "sunlit_clockwork"
SKY_HORIZON = (182, 220, 248)  # #B6DCF8
SKY_ZENITH = (68, 130, 204)    # #4482CC


def _add_clock_dial(bm, cx: float, face_y: float, face_z: float,
                    facing_sign: float, mb: int, mz: int, mi_iv: int):
    """Build a crisp 48-segment ornate clock dial with 60 minute ticks, dual concentric rings,
    and sculpted spade-tipped clockwork hands.
    facing_sign: -1.0 faces -Y (front/hero), +1.0 faces +Y (rear/opposite).
    """
    # Flat radial-quad ivory enamel disc (48 segments, silky smooth porcelain)
    add_flat_dial_disc(bm, (cx, face_y, face_z), 0.84, 0.10,
                       segments=48, mat_idx=mi_iv, rot_euler=(math.pi * 0.5, 0, 0))
    # 48-segment outer brass bezel + inner stepped bronze bezel ring
    add_hollow_ring(bm, (cx, face_y + facing_sign * 0.06, face_z), 1.05, 0.82, 0.16,
                    segments=48, mat_idx=mb, rot_euler=(math.pi * 0.5, 0, 0))
    add_hollow_ring(bm, (cx, face_y + facing_sign * 0.145, face_z), 0.96, 0.83, 0.06,
                    segments=48, mat_idx=mz, rot_euler=(math.pi * 0.5, 0, 0))
    # Dual concentric brass dial rings on the ivory face
    add_hollow_ring(bm, (cx, face_y + facing_sign * 0.058, face_z), 0.77, 0.742, 0.028,
                    segments=48, mat_idx=mb, rot_euler=(math.pi * 0.5, 0, 0))
    add_hollow_ring(bm, (cx, face_y + facing_sign * 0.058, face_z), 0.52, 0.495, 0.028,
                    segments=48, mat_idx=mb, rot_euler=(math.pi * 0.5, 0, 0))

    # 60 crisp minute tick marks (12 raised hour ticks + 48 fine minute ticks)
    for m_idx in range(60):
        ang = math.radians(m_idx * 6.0)
        if m_idx % 5 == 0:
            is_card = (m_idx % 15 == 0)
            r_mid = 0.64
            tx = cx + math.sin(ang) * r_mid
            tz = face_z + math.cos(ang) * r_mid
            add_box(bm, (tx, face_y + facing_sign * 0.078, tz),
                    (0.048 if is_card else 0.032, 0.052, 0.175 if is_card else 0.130),
                    mz, rot_euler=(0, ang, 0))
        else:
            r_mid = 0.715
            tx = cx + math.sin(ang) * r_mid
            tz = face_z + math.cos(ang) * r_mid
            add_box(bm, (tx, face_y + facing_sign * 0.064, tz),
                    (0.012, 0.028, 0.052),
                    mz, rot_euler=(0, ang, 0))

    # Sculpted spade-tipped hour hand (~1:50 -> hour pointing ~2 o'clock)
    def _add_spade_hand(ang_rad: float, length: float, shaft_w: float, spade_r: float, y_off: float):
        dx = math.sin(ang_rad)
        dz = math.cos(ang_rad)
        hy = face_y + facing_sign * y_off
        # Counterweight tail
        add_beam_between(bm, (cx - dx * 0.14, hy, face_z - dz * 0.14),
                         (cx + dx * (length * 0.76), hy, face_z + dz * (length * 0.76)),
                         shaft_w, 0.034, mz)
        # Sculpted spade collar & diamond tip
        sx = cx + dx * (length * 0.76)
        sz = face_z + dz * (length * 0.76)
        add_cylinder(bm, (sx, hy, sz), spade_r, spade_r, 0.038,
                     segments=12, mat_idx=mb, rot_euler=(math.pi * 0.5, 0, 0))
        # Hollow center diamond-spade loop
        add_hollow_ring(bm, (cx + dx * (length * 0.80), hy + facing_sign * 0.004, face_z + dz * (length * 0.80)),
                        spade_r * 1.18, spade_r * 0.58, 0.034,
                        segments=4, mat_idx=mz, rot_euler=(math.pi * 0.5, ang_rad, 0))
        # Fine needle tip
        add_beam_between(bm, (cx + dx * (length * 0.84), hy, face_z + dz * (length * 0.84)),
                         (cx + dx * length, hy, face_z + dz * length),
                         shaft_w * 0.55, 0.028, mz)

    # Note: facing_sign reverses left/right visually from front vs rear
    _add_spade_hand(-facing_sign * math.radians(52.0), 0.46, 0.044, 0.058, 0.106)   # Hour hand
    _add_spade_hand(facing_sign * math.radians(24.0), 0.68, 0.030, 0.048, 0.132)    # Minute hand

    # Layered central brass boss
    add_cylinder(bm, (cx, face_y + facing_sign * 0.118, face_z), 0.105, 0.095, 0.09,
                 segments=24, mat_idx=mb, rot_euler=(math.pi * 0.5, 0, 0))
    add_cylinder(bm, (cx, face_y + facing_sign * 0.168, face_z), 0.052, 0.042, 0.04,
                 segments=16, mat_idx=mz, rot_euler=(math.pi * 0.5, 0, 0))


def _add_armillary_finial(bm, cx: float, cy: float, z_base: float, mb: int, mz: int):
    """Brass armillary sphere / sun-dial weathervane spire replacing the old 3-ring arrow."""
    # Pedestal collar
    add_cylinder(bm, (cx, cy, z_base + 0.18), 0.28, 0.16, 0.36, segments=16, mat_idx=mz)
    add_hollow_ring(bm, (cx, cy, z_base + 0.34), 0.30, 0.16, 0.08, segments=24, mat_idx=mb)
    # Central gnomon / weathervane needle
    add_cylinder(bm, (cx, cy, z_base + 1.45), 0.075, 0.032, 2.55, segments=16, mat_idx=mb)
    # Sun-burst orb at center of armillary
    center_z = z_base + 1.38
    add_cylinder(bm, (cx, cy, center_z), 0.16, 0.16, 0.16, segments=16, mat_idx=mb)
    # 3 intersecting meridian / ecliptic brass rings
    add_torus(bm, (cx, cy, center_z), 0.78, 0.052, major_seg=32, minor_seg=10,
              mat_idx=mb, rot_euler=(0.0, 0.0, 0.0))                          # Equatorial ring
    add_torus(bm, (cx, cy, center_z), 0.72, 0.048, major_seg=32, minor_seg=10,
              mat_idx=mz, rot_euler=(math.pi * 0.5, 0.0, math.radians(35)))   # Meridian 1
    add_torus(bm, (cx, cy, center_z), 0.72, 0.048, major_seg=32, minor_seg=10,
              mat_idx=mb, rot_euler=(math.pi * 0.5, 0.0, math.radians(-55)))  # Meridian 2
    # Tilted ecliptic band
    add_torus(bm, (cx, cy, center_z), 0.84, 0.036, major_seg=32, minor_seg=8,
              mat_idx=mb, rot_euler=(math.radians(23.5), 0.0, math.radians(15)))
    # Cardinal crossbars (N/S/E/W arrows)
    for ang_deg in (0, 90, 180, 270):
        a = math.radians(ang_deg)
        p0 = (cx + math.cos(a) * 0.76, cy + math.sin(a) * 0.76, center_z)
        p1 = (cx + math.cos(a) * 1.16, cy + math.sin(a) * 1.16, center_z)
        add_beam_between(bm, p0, p1, 0.055, 0.055, mz)
        # Small arrow fin at tip
        add_box(bm, (cx + math.cos(a) * 1.12, cy + math.sin(a) * 1.12, center_z),
                (0.14, 0.06, 0.14), mb, rot_euler=(0, math.pi * 0.25, a))
    # Sun finial tip
    add_cylinder(bm, (cx, cy, z_base + 2.82), 0.14, 0.02, 0.34, segments=12, mat_idx=mb)


def build_theme(textures: dict) -> dict:
    m_limestone = make_pbr_material("cw_limestone", textures["limestone"], metallic=0.0, specular=0.26, normal_strength=0.78)
    m_travertine = make_pbr_material("cw_travertine", textures["travertine"], metallic=0.0, specular=0.28, normal_strength=0.70)
    # Soft satin brass (low normal strength so cornice ledges show zero striping!)
    m_brass = make_pbr_material("cw_brass", textures["brushed_brass"], metallic=0.80, specular=0.30, normal_strength=0.12)
    m_bronze = make_pbr_material("cw_bronze", textures["aged_bronze"], metallic=0.68, specular=0.28, normal_strength=0.30)
    m_ivory = make_pbr_material("cw_ivory", textures["ivory_enamel"], metallic=0.0, specular=0.16, normal_strength=0.0)
    m_slate = make_pbr_material("cw_slate", textures["slate_roof"], metallic=0.0, specular=0.24, normal_strength=0.76)

    # Distinct R4 emissives: sunlit_clockwork uses Cerulean-Cyan harmonic core!
    m_jump = make_emissive_material("cw_jump_glow", (228, 188, 128), strength=1.40)
    m_dash = make_emissive_material("cw_dash_cyan", (68, 192, 224), strength=1.45)
    m_leap = make_emissive_material("cw_leap_cerulean", (98, 210, 238), strength=1.58)

    pieces = {}

    # 1. t1_courtyard
    def _courtyard(bm, gi):
        ml, mt, mb, mz = gi(m_limestone), gi(m_travertine), gi(m_brass), gi(m_bronze)
        add_cylinder(bm, (0, 0, -0.05), 8.2, 7.9, 0.60, segments=28, mat_idx=ml)
        add_hollow_ring(bm, (0, 0, 0.34), 7.9, 7.25, 0.18, segments=28, mat_idx=mt)
        add_hollow_ring(bm, (0, 0, 0.29), 5.06, 4.76, 0.08, segments=28, mat_idx=mb)
        add_cylinder(bm, (0, 1.4, 0.31), 3.6, 3.45, 0.12, segments=20, mat_idx=mt)
        add_cylinder(bm, (-5.85, 0.40, 0.32), 1.45, 1.32, 0.14, segments=16, mat_idx=mt)
        add_hollow_ring(bm, (-5.85, 0.40, 0.39), 1.34, 1.12, 0.08, segments=16, mat_idx=mb)
        for i in range(12):
            ang = math.radians(i * 30.0)
            if -75 <= (i * 30.0 if i * 30.0 <= 180 else i * 30.0 - 360) <= -25:
                continue
            px, py = math.cos(ang) * 7.52, math.sin(ang) * 7.52
            add_box(bm, (px, py, 0.68), (0.48, 0.48, 0.56), ml, rot_euler=(0, 0, ang))
            add_box(bm, (px, py, 1.00), (0.58, 0.58, 0.10), mb, rot_euler=(0, 0, ang))
            nxt = (i + 1) % 12
            ang2 = math.radians(nxt * 30.0)
            if -75 <= (nxt * 30.0 if nxt * 30.0 <= 180 else nxt * 30.0 - 360) <= -25:
                continue
            p0 = (px, py, 0.78)
            p1 = (math.cos(ang2) * 7.52, math.sin(ang2) * 7.52, 0.78)
            add_beam_between(bm, p0, p1, 0.16, 0.14, mz)

    pieces["t1_courtyard"] = create_mesh_object("t1_courtyard", _courtyard, uv_scale=0.28)

    # 2. t1_step_blocks (R5: beveled limestone treads, brushed brass step nosings, recessed side trim mouldings, corner studs)
    def _step_blocks(bm, gi):
        ml, mt, mb, mz = gi(m_limestone), gi(m_travertine), gi(m_brass), gi(m_bronze)
        specs = [
            (1.80, -5.20, 0.25, 0.44, 1.38, 1.08, ml, mt),
            (3.10, -4.80, 0.25, 0.66, 1.28, 1.02, mt, ml),
        ]
        for cx, cy, z_bot, height, wx, wy, body_m, trim_m in specs:
            # Grounded stepped base plinth + upper transition collar
            add_box(bm, (cx, cy, z_bot + 0.055), (wx + 0.14, wy + 0.14, 0.11), trim_m)
            add_box(bm, (cx, cy, z_bot + 0.125), (wx + 0.06, wy + 0.06, 0.05), mb)
            # Core body recessed slightly so corner pilasters & side mouldings cast crisp shadows
            body_h = height - 0.16
            body_z = z_bot + 0.11 + body_h * 0.5
            add_box(bm, (cx, cy, body_z), (wx - 0.06, wy - 0.06, body_h), body_m)
            # 4 corner bronze pilasters
            for sx in (-1, 1):
                for sy in (-1, 1):
                    px = cx + sx * (wx * 0.5 - 0.05)
                    py = cy + sy * (wy * 0.5 - 0.05)
                    add_box(bm, (px, py, body_z), (0.12, 0.12, body_h + 0.02), mz)
            # Recessed side trim moulding rails on front/back/left/right
            add_box(bm, (cx, cy - (wy * 0.5 - 0.01), body_z), (wx - 0.26, 0.05, body_h * 0.48), trim_m)
            add_box(bm, (cx, cy + (wy * 0.5 - 0.01), body_z), (wx - 0.26, 0.05, body_h * 0.48), trim_m)
            add_box(bm, (cx - (wx * 0.5 - 0.01), cy, body_z), (0.05, wy - 0.26, body_h * 0.48), trim_m)
            add_box(bm, (cx + (wx * 0.5 - 0.01), cy, body_z), (0.05, wy - 0.26, body_h * 0.48), trim_m)
            # Overhanging beveled limestone tread slab (two-stepped profile)
            tread_z = z_bot + height
            add_box(bm, (cx, cy, tread_z - 0.045), (wx + 0.08, wy + 0.08, 0.06), trim_m)
            add_box(bm, (cx, cy, tread_z + 0.005), (wx + 0.02, wy + 0.02, 0.048), ml)
            # Brushed brass step nosing strips around top perimeter
            nose_z = tread_z + 0.005
            add_box(bm, (cx, cy - (wy * 0.5 + 0.035), nose_z), (wx + 0.11, 0.065, 0.062), mb)
            add_box(bm, (cx, cy + (wy * 0.5 + 0.035), nose_z), (wx + 0.11, 0.065, 0.062), mb)
            add_box(bm, (cx - (wx * 0.5 + 0.035), cy, nose_z), (0.065, wy + 0.01, 0.062), mb)
            add_box(bm, (cx + (wx * 0.5 + 0.035), cy, nose_z), (0.065, wy + 0.01, 0.062), mb)
            # Corner brass anchor studs
            for sx in (-1, 1):
                for sy in (-1, 1):
                    add_cylinder(bm, (cx + sx * (wx * 0.5 - 0.11), cy + sy * (wy * 0.5 - 0.11), tread_z + 0.038),
                                 0.036, 0.032, 0.032, segments=6, mat_idx=mb)

    pieces["t1_step_blocks"] = create_mesh_object("t1_step_blocks", _step_blocks, uv_scale=0.38)

    # 3. t1_jump_pad (R6: >= 280 tris — stepped inner collar ring & beveled outer trim studs)
    def _jump_pad(bm, gi):
        ml, mb, mz, mj = gi(m_limestone), gi(m_brass), gi(m_bronze), gi(m_jump)
        cx, cy = 4.55, -4.65
        add_cylinder(bm, (cx, cy, 0.36), 1.32, 1.18, 0.22, segments=16, mat_idx=ml)
        add_hollow_ring(bm, (cx, cy, 0.53), 1.16, 0.80, 0.14, segments=16, mat_idx=mb)
        # Stepped inner collar ring framing the luminous jump core
        add_hollow_ring(bm, (cx, cy, 0.595), 0.96, 0.78, 0.08, segments=16, mat_idx=mz)
        add_cylinder(bm, (cx, cy, 0.51), 0.78, 0.74, 0.08, segments=16, mat_idx=mj)
        for k in range(8):
            a = math.radians(k * 45)
            # 8 beveled outer trim studs seated around the perimeter collar
            sx = cx + math.cos(a) * 1.14
            sy = cy + math.sin(a) * 1.14
            add_cylinder(bm, (sx, sy, 0.625), 0.075, 0.055, 0.06, segments=6, mat_idx=mb)
            if k % 2 == 1:
                add_box(bm, (cx + math.cos(a) * 1.20, cy + math.sin(a) * 1.20, 0.48),
                        (0.26, 0.22, 0.28), mz, rot_euler=(0, 0, a))

    pieces["t1_jump_pad"] = create_mesh_object("t1_jump_pad", _jump_pad, uv_scale=0.40)

    # 4. t2_deck
    def _t2_deck(bm, gi):
        ml, mt, mb, mz = gi(m_limestone), gi(m_travertine), gi(m_brass), gi(m_bronze)
        cx, cy = 3.8, -2.0
        add_box(bm, (cx, cy, 3.575), (2.8, 2.4, 0.45), ml)
        add_box(bm, (cx, cy, 3.66), (2.94, 2.54, 0.12), mb)
        add_box(bm, (cx, cy, 3.30), (2.56, 2.16, 0.14), mt)
        for sx in (-1.05, 1.05):
            for sy in (-0.88, 0.88):
                px, py = cx + sx, cy + sy
                add_box(bm, (px, py, 0.30), (0.68, 0.68, 0.64), mt)
                add_box(bm, (px, py, 0.68), (0.56, 0.56, 0.14), mb)
                add_cylinder(bm, (px, py, 1.99), 0.24, 0.22, 2.54, segments=12, mat_idx=ml)
                add_box(bm, (px, py, 3.24), (0.50, 0.50, 0.22), mz)
        add_beam_between(bm, (cx - 1.05, cy - 0.88, 1.95), (cx + 1.05, cy - 0.88, 1.95), 0.16, 0.22, mt)
        add_beam_between(bm, (cx - 1.05, cy + 0.88, 1.95), (cx + 1.05, cy + 0.88, 1.95), 0.16, 0.22, mt)
        for sy in (-1.10, 1.10):
            for rx in (-1.1, -0.35, 0.4, 1.15):
                add_cylinder(bm, (cx + rx, cy + sy, 4.18), 0.06, 0.06, 0.72, segments=10, mat_idx=mb)
            add_box(bm, (cx + 0.02, cy + sy, 4.56), (2.68, 0.14, 0.10), mt)
        for ry in (-0.55, 0.0, 0.55):
            add_cylinder(bm, (cx + 1.28, cy + ry, 4.18), 0.06, 0.06, 0.72, segments=10, mat_idx=mb)
        add_box(bm, (cx + 1.28, cy, 4.574), (0.14, 2.06, 0.10), mt)

    pieces["t2_deck"] = create_mesh_object("t2_deck", _t2_deck, uv_scale=0.36)

    # 5. t2_dash_span
    def _dash_span(bm, gi):
        ml, mt, mb, md = gi(m_limestone), gi(m_travertine), gi(m_brass), gi(m_dash)
        cy = -2.0
        add_box(bm, (0.10, cy, 3.62), (4.80, 1.32, 0.36), ml)
        add_box(bm, (0.10, cy, 3.81), (4.80, 0.44, 0.06), md)
        for sy in (-0.64, 0.64):
            add_box(bm, (0.10, cy + sy, 3.84), (4.84, 0.14, 0.10), mb)
        pier_xs = (-2.15, -0.65, 0.85, 2.35)
        for px in pier_xs:
            add_box(bm, (px, cy, 0.32), (0.64, 1.48, 0.64), mt)
            add_box(bm, (px, cy, 1.96), (0.48, 1.26, 2.66), ml)
            add_box(bm, (px, cy, 3.34), (0.62, 1.42, 0.16), mb)
        for i in range(3):
            x0, x1 = pier_xs[i], pier_xs[i + 1]
            mid_x = 0.5 * (x0 + x1)
            r = 0.52
            z_spring = 2.62
            for v in range(11):
                t = (v + 0.5) / 11.0
                ang = math.pi * (1.0 - t)
                vx = mid_x + math.cos(ang) * r
                vz = z_spring + math.sin(ang) * r
                is_key = (v == 5)
                vw = 0.24 if is_key else 0.17
                vh = 0.30 if is_key else 0.22
                add_box(bm, (vx, cy, vz), (vw, 1.38 if is_key else 1.28, vh),
                        mb if is_key else mt, rot_euler=(0, ang - math.pi * 0.5, 0))

    pieces["t2_dash_span"] = create_mesh_object("t2_dash_span", _dash_span, uv_scale=0.36)

    # 6. t2_dash_ring
    def _dash_ring(bm, gi):
        mb, md = gi(m_brass), gi(m_dash)
        for rx in (-1.40, 0.10, 1.60):
            add_hollow_ring(bm, (rx, -2.0, 4.92), 0.96, 0.78, 0.18,
                            segments=32, mat_idx=mb, rot_euler=(0, math.pi * 0.5, 0))
            add_torus(bm, (rx, -2.0, 4.92), 0.76, 0.055,
                      major_seg=32, minor_seg=10, mat_idx=md, rot_euler=(0, math.pi * 0.5, 0))
            add_box(bm, (rx, -2.0, 3.92), (0.28, 0.56, 0.22), mb)

    pieces["t2_dash_ring"] = create_mesh_object("t2_dash_ring", _dash_ring, uv_scale=0.42, smooth=True, auto_smooth_deg=35.0)

    # 7. t3_leap_beam (R7: aligned squarely on -X edge of t3_recv_balcony at (-5.85, 0.40))
    def _leap_beam(bm, gi):
        ml, mb, mz, mp = gi(m_limestone), gi(m_brass), gi(m_bronze), gi(m_leap)
        cx, cy = -5.85, 0.40
        add_cylinder(bm, (cx, cy, 0.58), 1.04, 0.90, 0.48, segments=16, mat_idx=ml)
        # Gear collar base
        add_toothed_gear(bm, (cx, cy, 0.88), 1.18, 0.16, 16, mb, mz)
        add_hollow_ring(bm, (cx, cy, 1.04), 0.92, 0.56, 0.14, segments=24, mat_idx=mz)
        for k in range(4):
            a = math.radians(k * 90 + 45)
            p0 = (cx + math.cos(a) * 0.96, cy + math.sin(a) * 0.96, 0.50)
            p1 = (cx + math.cos(a) * 0.66, cy + math.sin(a) * 0.66, 1.46)
            add_beam_between(bm, p0, p1, 0.13, 0.13, mz)
        # Cerulean-cyan harmonic energy column
        add_cylinder(bm, (cx, cy, 4.06), 0.32, 0.26, 6.28, segments=24, mat_idx=mp)
        # Sculpted tilted brass astrolabe gimbal rings + cardinal trunnions
        gimbal_specs = [
            (2.35, 0.88, (math.radians(24), math.radians(12), 0.0)),
            (4.15, 0.78, (math.radians(-28), math.radians(18), math.radians(35))),
            (5.85, 0.68, (math.radians(22), math.radians(-22), math.radians(-20))),
        ]
        for gz, gr, rot_e in gimbal_specs:
            add_torus(bm, (cx, cy, gz), gr, 0.055, major_seg=32, minor_seg=10, mat_idx=mb, rot_euler=rot_e)
            add_torus(bm, (cx, cy, gz), gr * 0.84, 0.036, major_seg=28, minor_seg=8,
                      mat_idx=mz, rot_euler=(-rot_e[0], -rot_e[1], rot_e[2] + math.pi * 0.5))
            for k in range(4):
                a = math.radians(k * 90)
                add_box(bm, (cx + math.cos(a) * (gr + 0.05), cy + math.sin(a) * (gr + 0.05), gz),
                        (0.14, 0.10, 0.14), mz, rot_euler=(0, 0, a))

    pieces["t3_leap_beam"] = create_mesh_object("t3_leap_beam", _leap_beam, uv_scale=0.38, smooth=True, auto_smooth_deg=35.0)

    # 8. t3_recv_balcony (R7: explicit flat rectangular stone/brass bridge flange off flat west edge to t3_leap_beam — ZERO corner overlap!)
    def _recv_balcony(bm, gi):
        ml, mt, mb, mz = gi(m_limestone), gi(m_travertine), gi(m_brass), gi(m_bronze)
        add_box(bm, (-3.1, 0.4, 7.22), (2.7, 2.5, 0.36), ml)
        add_box(bm, (-3.1, 0.4, 7.28), (2.82, 2.62, 0.12), mb)
        for sy in (-0.75, 0.0, 0.75):
            add_beam_between(bm, (-4.1, 0.4 + sy, 7.06), (-1.4, 1.4 + sy * 0.6, 5.20), 0.28, 0.34, mt)
        # Explicit flat rectangular stone/brass bridge flange projecting purely along -X off the flat west side edge
        add_box(bm, (-4.92, 0.40, 7.22), (0.98, 1.04, 0.24), ml)
        add_box(bm, (-4.92, 0.40, 7.36), (1.02, 1.12, 0.06), mb)
        add_box(bm, (-4.92, -0.14, 7.38), (0.96, 0.08, 0.08), mz)
        add_box(bm, (-4.92, 0.94, 7.38), (0.96, 0.08, 0.08), mz)
        add_beam_between(bm, (-4.38, 0.40, 6.88), (-5.35, 0.40, 7.12), 0.32, 0.22, mz)
        # Circular brass top landing ring seated cleanly at (-5.85, 0.40)
        add_hollow_ring(bm, (-5.85, 0.40, 7.18), 0.88, 0.46, 0.32, segments=24, mat_idx=mb)
        add_hollow_ring(bm, (-5.85, 0.40, 7.36), 0.94, 0.50, 0.10, segments=24, mat_idx=mt)
        # North & South railings (leaves flat west edge open for clean bridge walk-off!)
        for px, py in ((-4.3, 1.5), (-3.4, 1.5), (-2.4, 1.5), (-4.3, -0.7), (-3.4, -0.7), (-2.4, -0.7)):
            add_cylinder(bm, (px, py, 7.78), 0.06, 0.06, 0.76, segments=10, mat_idx=mb)
        add_box(bm, (-3.35, 1.5, 8.16), (2.25, 0.14, 0.10), mt)
        add_box(bm, (-3.35, -0.7, 8.16), (2.25, 0.14, 0.10), mt)

    pieces["t3_recv_balcony"] = create_mesh_object("t3_recv_balcony", _recv_balcony, uv_scale=0.36)

    # 9. t3_clockwork_belfry (R4: 48-seg smooth bezel, 60 ticks, spade hands, flat cornice normals, gear brackets, armillary spire)
    def _belfry(bm, gi):
        ml, mt, mb, mz = gi(m_limestone), gi(m_travertine), gi(m_brass), gi(m_bronze)
        mi_iv, mi_sl = gi(m_ivory), gi(m_slate)
        cx, cy = 0.0, 2.2
        # Grounded plinth base
        add_cylinder(bm, (cx, cy, 0.85), 2.55, 2.38, 1.20, segments=8, mat_idx=mt)
        add_hollow_ring(bm, (cx, cy, 1.48), 2.48, 1.60, 0.16, segments=8, mat_idx=mb)
        # Main octagonal masonry shaft
        add_cylinder(bm, (cx, cy, 4.95), 2.12, 2.02, 7.00, segments=8, mat_idx=ml)
        for k in range(8):
            a = math.radians(k * 45 + 22.5)
            add_box(bm, (cx + math.cos(a) * 1.98, cy + math.sin(a) * 1.98, 4.95),
                    (0.24, 0.24, 7.04), mz, rot_euler=(0, 0, a))
        # Upper cornice gallery (crisp flat octagonal ledges, zero striping)
        add_cylinder(bm, (cx, cy, 8.75), 2.28, 2.38, 0.60, segments=8, mat_idx=mt)
        add_hollow_ring(bm, (cx, cy, 9.08), 2.48, 1.42, 0.14, segments=8, mat_idx=mb)
        # Tall clock face chamber (flat face aligned to -Y/+Y)
        add_cylinder(bm, (cx, cy, 10.50), 1.88, 1.84, 2.76, segments=8, mat_idx=ml,
                     rot_euler=(0, 0, math.pi / 8.0))
        # Upper brass cornice collar (16 segments, flat caps)
        add_hollow_ring(bm, (cx, cy, 11.90), 2.08, 1.40, 0.14, segments=16, mat_idx=mb)

        # Front HERO clock dial (-Y face) & matching REAR dial (+Y face)
        _add_clock_dial(bm, cx, cy - 1.82, 10.49, -1.0, mb, mz, mi_iv)
        _add_clock_dial(bm, cx, cy + 1.82, 10.49, 1.0, mb, mz, mi_iv)

        # 3 toothed brass gears with sturdy visible mounting brackets behind each gear!
        # Gear 1 (+X side)
        add_box(bm, (cx + 1.96, cy - 0.40, 6.20), (0.34, 0.62, 0.72), mz)
        add_box(bm, (cx + 1.96, cy - 0.40, 5.72), (0.36, 0.46, 0.30), ml)
        add_cylinder(bm, (cx + 2.00, cy - 0.40, 6.20), 0.12, 0.12, 0.78,
                     segments=16, mat_idx=mz, rot_euler=(0, math.pi * 0.5, 0))
        add_hollow_ring(bm, (cx + 1.96, cy - 0.40, 6.20), 0.28, 0.12, 0.18,
                        segments=20, mat_idx=mb, rot_euler=(0, math.pi * 0.5, 0))
        add_toothed_gear(bm, (cx + 2.34, cy - 0.40, 6.20), 1.02, 0.20, 14, mb, mz,
                         rot_euler=(0, math.pi * 0.5, 0))

        # Gear 2 (-X side)
        add_box(bm, (cx - 1.98, cy + 0.55, 5.10), (0.34, 0.56, 0.66), mz)
        add_box(bm, (cx - 1.98, cy + 0.55, 4.66), (0.34, 0.42, 0.28), ml)
        add_cylinder(bm, (cx - 2.02, cy + 0.55, 5.10), 0.11, 0.11, 0.76,
                     segments=16, mat_idx=mz, rot_euler=(0, math.pi * 0.5, 0))
        add_toothed_gear(bm, (cx - 2.32, cy + 0.55, 5.10), 0.82, 0.18, 12, mb, mz,
                         rot_euler=(0, math.pi * 0.5, 0))

        # Gear 3 (front-right lower)
        add_box(bm, (cx + 0.90, cy - 1.78, 7.65), (0.48, 0.28, 0.54), mz)
        add_cylinder(bm, (cx + 0.90, cy - 1.82, 7.65), 0.09, 0.09, 0.56,
                     segments=16, mat_idx=mz, rot_euler=(math.pi * 0.5, 0, 0))
        add_toothed_gear(bm, (cx + 0.90, cy - 2.06, 7.65), 0.64, 0.16, 10, mb, mz,
                         rot_euler=(math.pi * 0.5, 0, 0))

        # Rear elevation lower shaft windows (+Y face)
        ry = cy + 1.86
        add_box(bm, (cx, ry, 5.00), (1.30, 0.26, 5.20), mt)
        for wz in (3.2, 5.2, 7.2):
            add_box(bm, (cx, ry + 0.08, wz), (0.64, 0.18, 1.18), mi_sl)
            add_box(bm, (cx, ry + 0.12, wz + 0.62), (0.82, 0.24, 0.14), mb)
            add_box(bm, (cx, ry + 0.12, wz - 0.62), (0.80, 0.22, 0.12), mb)

        # Slate dome / cupola
        add_cylinder(bm, (cx, cy, 12.42), 1.96, 1.38, 1.10, segments=24, mat_idx=mi_sl)
        add_cylinder(bm, (cx, cy, 13.32), 1.38, 0.54, 0.90, segments=24, mat_idx=mi_sl)

        # Distinct R4 brass armillary sphere / sun-dial weathervane spire
        _add_armillary_finial(bm, cx, cy, 13.70, mb, mz)

    # Smooth curved bezel & dome with sharp 35-deg auto-smooth keeping flat cornice ledges crisp!
    pieces["t3_clockwork_belfry"] = create_mesh_object(
        "t3_clockwork_belfry", _belfry, uv_scale=0.32, smooth=True, auto_smooth_deg=35.0
    )

    return {
        "theme": THEME_NAME,
        "pieces": pieces,
        "sky_horizon": SKY_HORIZON,
        "sky_zenith": SKY_ZENITH,
        "avatars": [
            ("avatar_t1", (1.4, -5.8, 0.25), 25.0),
            ("avatar_t2", (3.8, -2.0, 3.80), -90.0),
            ("avatar_t3", (-3.1, 0.4, 7.40), 15.0),
        ],
        "closeup_cam": ((1.95, -5.85, 10.65), (0.0, 1.0, 10.42), 42.0),
        "topdown_cam": ((0.0, -0.2, 34.5), (0.0, 0.2, 1.8), 35.0),
        "lighting": dict(sun_energy=2.55, sun_color=(1.0, 0.96, 0.88), sun_rot_deg=(46, 0, 38),
                         world_strength=0.92, world_color=(0.74, 0.84, 0.96),
                         fill_energy=0.95, rim_energy=0.80, back_energy=1.15),
    }
