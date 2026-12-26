"""Theme B: industrial_skyforge (Round 4 final rebuild)."""

import math
from kit_common import (
    make_pbr_material,
    make_emissive_material,
    make_solid_material,
    create_mesh_object,
    add_box,
    add_cylinder,
    add_aligned_prism,
    add_hollow_ring,
    add_beam_between,
    add_spoke_ring_assembly,
)


THEME_NAME = "industrial_skyforge"
SKY_HORIZON = (224, 232, 244)  # #E0E8F4 cool pale sky mist (pops copper & dark steel!)
SKY_ZENITH = (64, 86, 128)     # #405680 deep slate-indigo dusk zenith


def _add_collar_bolts(bm, cx: float, cy: float, cz: float, radius: float,
                      count: int, bolt_r: float, bolt_h: float, mat_idx: int):
    """Ring of actual 3D hexagonal bolt heads seated on a horizontal copper flange collar."""
    for i in range(count):
        a = (2.0 * math.pi * i) / count
        bx = cx + math.cos(a) * radius
        by = cy + math.sin(a) * radius
        add_cylinder(bm, (bx, by, cz), bolt_r, bolt_r, bolt_h, segments=6, mat_idx=mat_idx)


def _add_radial_collar_bolts(bm, cx: float, cy: float, cz: float, radius: float,
                             count: int, bolt_r: float, bolt_len: float, mat_idx: int):
    """Ring of actual 3D hexagonal bolt heads protruding radially from a collar rim."""
    for i in range(count):
        a = (2.0 * math.pi * i) / count
        bx = cx + math.cos(a) * radius
        by = cy + math.sin(a) * radius
        add_cylinder(bm, (bx, by, cz), bolt_r, bolt_r, bolt_len, segments=6, mat_idx=mat_idx,
                     rot_euler=(0.0, math.pi * 0.5, a))


def _add_pipe_flange(bm, cx: float, cy: float, cz: float, r_out: float, r_in: float,
                     thickness: float, axis: str, bolt_count: int, collar_mi: int, bolt_mi: int):
    """3D bolted copper flange collar ring along 'X', 'Y', or 'Z' axis with hex bolt heads."""
    if axis == "Y":
        rot = (math.pi * 0.5, 0.0, 0.0)
    elif axis == "X":
        rot = (0.0, math.pi * 0.5, 0.0)
    else:
        rot = (0.0, 0.0, 0.0)
    add_hollow_ring(bm, (cx, cy, cz), r_out, r_in, thickness, segments=20, mat_idx=collar_mi, rot_euler=rot)
    r_bolt = 0.5 * (r_out + r_in) + 0.012
    for i in range(bolt_count):
        a = (2.0 * math.pi * i) / bolt_count
        if axis == "Y":
            pos = (cx + math.cos(a) * r_bolt, cy - thickness * 0.5 - 0.015, cz + math.sin(a) * r_bolt)
        elif axis == "X":
            pos = (cx + thickness * 0.5 + 0.015, cy + math.cos(a) * r_bolt, cz + math.sin(a) * r_bolt)
        else:
            pos = (cx + math.cos(a) * r_bolt, cy + math.sin(a) * r_bolt, cz + thickness * 0.5 + 0.015)
        add_cylinder(bm, pos, 0.022, 0.022, 0.042, segments=6, mat_idx=bolt_mi, rot_euler=rot)


def build_theme(textures: dict) -> dict:
    m_basalt = make_pbr_material("sf_basalt", textures["riveted_basalt"], metallic=0.10, specular=0.26, normal_strength=0.82)
    m_steel = make_pbr_material("sf_steel", textures["dark_steel"], metallic=0.76, specular=0.30, normal_strength=0.34)
    m_copper = make_pbr_material("sf_copper", textures["weathered_copper"], metallic=0.78, specular=0.28, normal_strength=0.26)
    m_brick = make_pbr_material("sf_brick", textures["forge_brick"], metallic=0.0, specular=0.24, normal_strength=0.78)
    m_vent_dark = make_solid_material("sf_vent_dark", (24, 28, 36), roughness=0.82, metallic=0.12, specular=0.12)

    # Distinct R5 emissives: industrial_skyforge uses Molten Amber-Orange plasma-steam core!
    m_jump = make_emissive_material("sf_jump_amber", (238, 148, 72), strength=1.50)
    m_dash = make_emissive_material("sf_dash_cyan", (68, 192, 224), strength=1.50)
    m_slag = make_emissive_material("sf_slag_amber", (238, 142, 64), strength=1.55)
    m_leap = make_emissive_material("sf_leap_plasma", (245, 162, 68), strength=1.60)

    pieces = {}

    # 1. t1_foundry_bay (R4: aligned hex slab matches hex railing & bollards at 0 deg — ZERO wedges poking out!)
    def _foundry_bay(bm, gi):
        mb, ms, mc, msl = gi(m_basalt), gi(m_steel), gi(m_copper), gi(m_slag)
        # Use add_aligned_prism (phase_rad=0.0) to match add_hollow_ring EXACTLY!
        add_aligned_prism(bm, (0, 0, -0.05), 8.28, 8.12, 0.60, segments=6, mat_idx=mb, phase_rad=0.0)
        add_hollow_ring(bm, (0, 0, 0.29), 5.65, 5.10, 0.08, segments=6, mat_idx=msl)
        add_hollow_ring(bm, (0, 0, 0.34), 5.82, 5.62, 0.14, segments=6, mat_idx=mc)
        add_hollow_ring(bm, (0, 0, 0.38), 8.14, 7.52, 0.26, segments=6, mat_idx=ms)
        # 6 outer copper bollards placed squarely on hexagon corners + connecting tension rails
        bollard_pts = []
        for i in range(6):
            ang = math.radians(i * 60)
            px, py = math.cos(ang) * 7.82, math.sin(ang) * 7.82
            add_cylinder(bm, (px, py, 0.68), 0.38, 0.30, 0.68, segments=8, mat_idx=mc)
            add_cylinder(bm, (px, py, 1.05), 0.34, 0.28, 0.10, segments=8, mat_idx=ms)
            bollard_pts.append((px, py))
        for i in range(6):
            p0 = bollard_pts[i]
            p1 = bollard_pts[(i + 1) % 6]
            add_beam_between(bm, (p0[0], p0[1], 0.88), (p1[0], p1[1], 0.88), 0.08, 0.08, mc)
            add_beam_between(bm, (p0[0], p0[1], 0.64), (p1[0], p1[1], 0.64), 0.06, 0.06, ms)
        add_aligned_prism(bm, (-5.12, -1.92, 0.33), 1.48, 1.38, 0.16, segments=6, mat_idx=ms, phase_rad=0.0)
        add_hollow_ring(bm, (-5.12, -1.92, 0.42), 1.38, 1.12, 0.08, segments=6, mat_idx=mc)
        add_aligned_prism(bm, (0, 2.2, 0.33), 3.65, 3.45, 0.16, segments=6, mat_idx=mb, phase_rad=0.0)

    pieces["t1_foundry_bay"] = create_mesh_object("t1_foundry_bay", _foundry_bay, uv_scale=0.30)

    # 2. t1_launch_gantry
    def _launch_gantry(bm, gi):
        ms, mc, mb, msl = gi(m_steel), gi(m_copper), gi(m_basalt), gi(m_slag)
        gx, gy = 2.2, -5.0
        add_box(bm, (gx, gy, 0.38), (1.92, 1.38, 0.28), mb)
        add_box(bm, (gx, gy, 0.56), (1.98, 1.44, 0.09), mc)
        for sx in (-0.92, 0.92):
            add_box(bm, (gx + sx, gy, 0.65), (0.12, 1.40, 0.12), ms)
        for sx in (-0.84, 0.84):
            px = gx + sx
            py = gy - 0.50
            add_box(bm, (px, py, 1.34), (0.20, 0.22, 1.88), ms)
            add_box(bm, (px, py, 1.34), (0.28, 0.08, 1.84), ms)
            for fz in (0.64, 1.34, 2.08):
                add_box(bm, (px, py, fz), (0.34, 0.32, 0.10), mc)
            add_beam_between(bm, (px, py + 0.08, 1.98), (px, gy + 0.56, 0.60), 0.12, 0.12, ms)
            add_box(bm, (px, gy + 0.56, 0.60), (0.26, 0.26, 0.14), mc)
        add_beam_between(bm, (gx - 0.94, gy - 0.50, 2.18), (gx + 0.94, gy - 0.50, 2.18), 0.26, 0.22, mc)
        add_beam_between(bm, (gx - 0.90, gy - 0.50, 1.86), (gx + 0.90, gy - 0.50, 1.86), 0.14, 0.14, ms)
        add_beam_between(bm, (gx - 0.82, gy - 0.50, 1.88), (gx - 0.18, gy - 0.50, 2.16), 0.08, 0.08, ms)
        add_beam_between(bm, (gx - 0.18, gy - 0.50, 1.88), (gx - 0.82, gy - 0.50, 2.16), 0.08, 0.08, ms)
        add_beam_between(bm, (gx + 0.82, gy - 0.50, 1.88), (gx + 0.18, gy - 0.50, 2.16), 0.08, 0.08, ms)
        add_beam_between(bm, (gx + 0.18, gy - 0.50, 1.88), (gx + 0.82, gy - 0.50, 2.16), 0.08, 0.08, ms)
        for sx in (-0.64, 0.64):
            add_beam_between(bm, (gx + sx * 1.30, gy - 0.50, 1.38), (gx + sx * 0.72, gy - 0.50, 1.88), 0.10, 0.08, mc)
        add_cylinder(bm, (gx, gy - 0.50, 2.38), 0.22, 0.18, 0.18, segments=12, mat_idx=ms)
        add_cylinder(bm, (gx, gy - 0.50, 2.54), 0.13, 0.13, 0.18, segments=12, mat_idx=msl)
        add_hollow_ring(bm, (gx, gy - 0.50, 2.54), 0.19, 0.14, 0.06, segments=12, mat_idx=mc)
        add_cylinder(bm, (gx, gy - 0.50, 2.66), 0.19, 0.06, 0.12, segments=12, mat_idx=mc)

    pieces["t1_launch_gantry"] = create_mesh_object("t1_launch_gantry", _launch_gantry, uv_scale=0.38)

    # 3. t1_jump_pad
    def _jump_pad(bm, gi):
        ms, mc, mb, mj = gi(m_steel), gi(m_copper), gi(m_basalt), gi(m_jump)
        cx, cy = 4.2, -4.4
        add_aligned_prism(bm, (cx, cy, 0.34), 1.40, 1.28, 0.18, segments=6, mat_idx=mb, phase_rad=0.0)
        add_aligned_prism(bm, (cx, cy, 0.49), 1.22, 1.12, 0.14, segments=6, mat_idx=ms, phase_rad=0.0)
        add_hollow_ring(bm, (cx, cy, 0.59), 1.08, 0.74, 0.12, segments=6, mat_idx=mc)
        add_cylinder(bm, (cx, cy, 0.57), 0.72, 0.68, 0.09, segments=12, mat_idx=mj)
        for k in range(6):
            a = math.radians(k * 60)
            bx = cx + math.cos(a) * 1.16
            by = cy + math.sin(a) * 1.16
            add_cylinder(bm, (bx, by, 0.61), 0.09, 0.09, 0.14, segments=6, mat_idx=mc)
            p0 = (cx + math.cos(a) * 1.32, cy + math.sin(a) * 1.32, 0.32)
            p1 = (cx + math.cos(a) * 1.02, cy + math.sin(a) * 1.02, 0.62)
            add_beam_between(bm, p0, p1, 0.14, 0.12, ms)

    pieces["t1_jump_pad"] = create_mesh_object("t1_jump_pad", _jump_pad, uv_scale=0.42)

    # 4. t2_deck
    def _t2_deck(bm, gi):
        mb, ms, mc, msl = gi(m_basalt), gi(m_steel), gi(m_copper), gi(m_slag)
        cx, cy = 3.8, -2.0
        add_box(bm, (cx, cy, 3.575), (2.9, 2.5, 0.45), mb)
        add_box(bm, (cx, cy, 3.66), (3.04, 2.64, 0.12), mc)
        add_box(bm, (cx, cy - 1.24, 3.44), (3.00, 0.16, 0.24), ms)
        add_box(bm, (cx, cy + 1.24, 3.44), (3.00, 0.16, 0.24), ms)
        for sx in (-1.12, 1.12):
            for sy in (-0.94, 0.94):
                px, py = cx + sx, cy + sy
                add_box(bm, (px, py, 0.22), (0.72, 0.72, 0.48), ms)
                add_box(bm, (px, py, 0.48), (0.56, 0.56, 0.10), mc)
                add_box(bm, (px, py, 1.93), (0.28, 0.28, 2.86), ms)
                add_box(bm, (px, py, 1.93), (0.40, 0.10, 2.84), ms)
                add_box(bm, (px, py, 1.93), (0.10, 0.40, 2.84), ms)
                add_box(bm, (px, py, 3.24), (0.52, 0.52, 0.22), mc)
        add_beam_between(bm, (cx - 1.12, cy - 0.94, 0.85), (cx + 1.12, cy - 0.94, 3.15), 0.12, 0.12, mc)
        add_beam_between(bm, (cx + 1.12, cy - 0.94, 0.85), (cx - 1.12, cy - 0.94, 3.15), 0.12, 0.12, mc)
        add_beam_between(bm, (cx - 1.12, cy + 0.94, 0.85), (cx + 1.12, cy + 0.94, 3.15), 0.12, 0.12, mc)
        for sy in (-1.18, 1.18):
            for rx in (-1.20, 0.0, 1.20):
                add_cylinder(bm, (cx + rx, cy + sy, 4.22), 0.055, 0.055, 0.82, segments=10, mat_idx=ms)
            add_box(bm, (cx, cy + sy, 4.62), (2.68, 0.09, 0.08), mc)
            add_box(bm, (cx, cy + sy, 4.24), (2.68, 0.07, 0.06), ms)
        for ry in (-0.6, 0.6):
            add_cylinder(bm, (cx + 1.32, cy + ry, 4.22), 0.055, 0.055, 0.82, segments=10, mat_idx=ms)
        add_box(bm, (cx + 1.32, cy, 4.632), (0.09, 2.24, 0.08), mc)
        add_box(bm, (cx, cy - 1.33, 3.57), (1.80, 0.04, 0.08), msl)

    pieces["t2_deck"] = create_mesh_object("t2_deck", _t2_deck, uv_scale=0.38)

    # 5. t2_dash_rail
    def _dash_rail(bm, gi):
        ms, mc, mb, md = gi(m_steel), gi(m_copper), gi(m_basalt), gi(m_dash)
        cy = -2.0
        add_box(bm, (0.10, cy, 3.60), (4.80, 1.28, 0.34), mb)
        add_box(bm, (0.10, cy, 3.80), (4.80, 0.42, 0.06), md)
        for sy in (-0.62, 0.62):
            add_box(bm, (0.10, cy + sy, 3.82), (4.84, 0.16, 0.14), mc)
        for ax in (-1.95, 0.10, 2.15):
            for sy in (-1.18, 1.18):
                add_box(bm, (ax, cy + sy, 0.24), (0.56, 0.56, 0.52), ms)
                add_beam_between(bm, (ax, cy + sy, 0.48), (ax, cy + sy * 0.60, 3.45), 0.22, 0.22, ms)
            add_beam_between(bm, (ax, cy - 0.72, 3.42), (ax, cy + 0.72, 3.42), 0.24, 0.24, mc)
            add_beam_between(bm, (ax, cy - 0.92, 1.65), (ax, cy - 0.56, 3.42), 0.12, 0.12, mc)
            add_beam_between(bm, (ax, cy + 0.92, 1.65), (ax, cy + 0.56, 3.42), 0.12, 0.12, mc)

    pieces["t2_dash_rail"] = create_mesh_object("t2_dash_rail", _dash_rail, uv_scale=0.38)

    # 6. t2_dash_chevron (R6: >= 520 tris — beveled riveted hexagonal arch frames + copper corner gussets)
    def _dash_chevron(bm, gi):
        ms, mc, md = gi(m_steel), gi(m_copper), gi(m_dash)
        for rx in (-1.40, 0.10, 1.60):
            # Outer dark-steel beveled arch backing + raised copper inner frame
            add_hollow_ring(bm, (rx, -2.0, 4.94), 1.04, 0.80, 0.20,
                            segments=6, mat_idx=ms, rot_euler=(0, math.pi * 0.5, 0))
            add_hollow_ring(bm, (rx, -2.0, 4.94), 0.96, 0.78, 0.26,
                            segments=6, mat_idx=mc, rot_euler=(0, math.pi * 0.5, 0))
            add_hollow_ring(bm, (rx, -2.0, 4.94), 0.78, 0.68, 0.16,
                            segments=6, mat_idx=md, rot_euler=(0, math.pi * 0.5, 0))
            # 6 copper corner gusset plates + steel rivets on each hexagonal arch
            for k in range(6):
                a = math.radians(k * 60)
                gy = -2.0 + math.cos(a) * 0.93
                gz = 4.94 + math.sin(a) * 0.93
                add_box(bm, (rx, gy, gz), (0.30, 0.16, 0.16), mc, rot_euler=(a, 0, 0))
                add_cylinder(bm, (rx - 0.16, gy, gz), 0.032, 0.032, 0.05,
                             segments=6, mat_idx=ms, rot_euler=(0, math.pi * 0.5, 0))
                add_cylinder(bm, (rx + 0.16, gy, gz), 0.032, 0.032, 0.05,
                             segments=6, mat_idx=ms, rot_euler=(0, math.pi * 0.5, 0))
            # Stepped base mounting saddle
            add_box(bm, (rx, -2.0, 3.92), (0.36, 0.68, 0.22), mc)
            add_box(bm, (rx, -2.0, 3.84), (0.44, 0.76, 0.08), ms)

    pieces["t2_dash_chevron"] = create_mesh_object("t2_dash_chevron", _dash_chevron, uv_scale=0.42)

    # 7. t3_leap_thruster (R4/R6: molten amber-orange plasma-steam core + 0.45 BU outward clearance)
    def _leap_thruster(bm, gi):
        ms, mc, mb, msl, mp = gi(m_steel), gi(m_copper), gi(m_basalt), gi(m_slag), gi(m_leap)
        cx, cy = -5.12, -1.92
        add_aligned_prism(bm, (cx, cy, 0.66), 1.14, 0.94, 0.62, segments=6, mat_idx=mb, phase_rad=0.0)
        # Riveted copper turbine nozzle shroud
        add_aligned_prism(bm, (cx, cy, 1.24), 0.96, 0.72, 0.54, segments=6, mat_idx=mc, phase_rad=0.0)
        add_hollow_ring(bm, (cx, cy, 1.56), 0.88, 0.50, 0.18, segments=6, mat_idx=ms)
        _add_collar_bolts(bm, cx, cy, 1.66, 0.72, 12, 0.042, 0.06, mc)
        for k in range(6):
            a = math.radians(k * 60 + 30)
            vx = cx + math.cos(a) * 0.98
            vy = cy + math.sin(a) * 0.98
            add_box(bm, (vx, vy, 1.06), (0.36, 0.14, 1.04), ms, rot_euler=(0, 0, a))
            add_cylinder(bm, (cx + math.cos(a) * 1.10, cy + math.sin(a) * 1.10, 1.38),
                         0.05, 0.05, 0.08, segments=6, mat_idx=mc, rot_euler=(0, math.pi * 0.5, a))
        # Molten amber-orange plasma-steam core
        add_cylinder(bm, (cx, cy, 4.10), 0.36, 0.28, 6.24, segments=24, mat_idx=mp)
        # Hexagonal baffle rings with bolt studs
        for idx, rz in enumerate((2.50, 4.25, 5.95)):
            r_out = 0.90 - idx * 0.04
            add_hollow_ring(bm, (cx, cy, rz), r_out, r_out - 0.18, 0.20, segments=6, mat_idx=mc)
            add_hollow_ring(bm, (cx, cy, rz + 0.11), r_out + 0.02, r_out - 0.12, 0.06, segments=6, mat_idx=msl)
            _add_collar_bolts(bm, cx, cy, rz + 0.11, r_out - 0.05, 12, 0.036, 0.05, ms)
            for k in range(6):
                a = math.radians(k * 60)
                add_box(bm, (cx + math.cos(a) * (r_out + 0.04), cy + math.sin(a) * (r_out + 0.04), rz),
                        (0.20, 0.14, 0.28), ms, rot_euler=(0, 0, a))

    pieces["t3_leap_thruster"] = create_mesh_object("t3_leap_thruster", _leap_thruster, uv_scale=0.38)

    # 8. t3_recv_balcony (R6: clean flat horizontal landing bridge/collar bracket to offset receiving ring)
    def _recv_balcony(bm, gi):
        mb, ms, mc = gi(m_basalt), gi(m_steel), gi(m_copper)
        add_box(bm, (-3.1, 0.4, 7.21), (2.7, 2.5, 0.38), mb)
        add_box(bm, (-3.1, 0.4, 7.28), (2.82, 2.62, 0.12), mc)
        for sy in (-0.8, 0.8):
            add_beam_between(bm, (-4.1, 0.4 + sy, 7.06), (-1.4, 1.5 + sy * 0.6, 4.95), 0.24, 0.24, ms)
        # Clean flat horizontal landing bridge + copper edge curbs + underside collar bracket
        add_beam_between(bm, (-4.10, -0.82, 7.24), (-4.70, -1.48, 7.24), 0.92, 0.22, ms)
        add_beam_between(bm, (-4.10, -0.82, 7.36), (-4.70, -1.48, 7.36), 1.00, 0.06, mc)
        add_beam_between(bm, (-3.85, -0.60, 6.86), (-4.68, -1.46, 7.12), 0.28, 0.24, mc)
        add_hollow_ring(bm, (-5.12, -1.92, 7.18), 0.92, 0.48, 0.34, segments=6, mat_idx=ms)
        add_hollow_ring(bm, (-5.12, -1.92, 7.36), 0.98, 0.52, 0.10, segments=6, mat_idx=mc)
        for px, py in ((-4.3, 1.5), (-3.3, 1.5), (-2.3, 1.5), (-4.3, 0.45), (-4.3, -0.55)):
            add_cylinder(bm, (px, py, 7.80), 0.055, 0.055, 0.80, segments=10, mat_idx=ms)
        add_box(bm, (-3.3, 1.5, 8.20), (2.25, 0.09, 0.08), mc)
        add_box(bm, (-4.3, 0.45, 8.212), (0.09, 2.12, 0.08), mc)

    pieces["t3_recv_balcony"] = create_mesh_object("t3_recv_balcony", _recv_balcony, uv_scale=0.38)

    # 9. t3_turbine_stacks (R6: zero black louver corner dots, clean manifold flange clearance, centered valve wheel, detailed front blockhouse facade!)
    def _turbine_stacks(bm, gi):
        mb, ms, mc, m_br, msl = gi(m_basalt), gi(m_steel), gi(m_copper), gi(m_brick), gi(m_slag)
        mvd = gi(m_vent_dark)
        cx, cy = 0.0, 2.2
        add_box(bm, (cx, cy, 3.92), (4.5, 3.3, 7.35), mb)
        add_box(bm, (cx, cy, 1.15), (4.76, 3.56, 0.32), ms)
        add_box(bm, (cx, cy, 7.62), (4.72, 3.52, 0.28), mc)
        for fx in (-1.25, 0.0, 1.25):
            add_box(bm, (cx + fx, cy - 1.66, 3.10), (0.66, 0.14, 1.55), m_br)
            add_box(bm, (cx + fx, cy - 1.72, 3.10), (0.34, 0.08, 1.18), msl)

        # Clean non-overlapping louvered steel/copper vent builder:
        # inner recessed cavity + non-overlapping perimeter rails + 4 raised corner gusset cap blocks (+0.01 BU)!
        def _add_louver_vent(vx: float, vy: float, vz: float, vw: float, vh: float,
                             slats: int, normal_sign: float = -1.0, frame_t: float = 0.07):
            # Recessed dark backing cavity plate strictly inside the frame
            add_box(bm, (vx, vy, vz), (vw - frame_t * 1.4, 0.08, vh - frame_t * 1.4), mvd)
            fy = vy + normal_sign * 0.036
            fd = 0.11
            # Non-overlapping horizontal top & bottom rails (shortened by 2*frame_t)
            inner_w = max(vw - 2.0 * frame_t, 0.12)
            inner_h = max(vh - 2.0 * frame_t, 0.12)
            add_box(bm, (vx, fy, vz + vh * 0.5 - frame_t * 0.5), (inner_w, fd, frame_t), ms)
            add_box(bm, (vx, fy, vz - vh * 0.5 + frame_t * 0.5), (inner_w, fd, frame_t), ms)
            # Non-overlapping vertical left & right rails (shortened by 2*frame_t)
            add_box(bm, (vx - vw * 0.5 + frame_t * 0.5, fy, vz), (frame_t, fd, inner_h), ms)
            add_box(bm, (vx + vw * 0.5 - frame_t * 0.5, fy, vz), (frame_t, fd, inner_h), ms)
            # 4 dedicated raised corner gusset/cap blocks (+0.012 BU proud of rails, zero overlap/black dots!)
            c_sz = frame_t + 0.016
            cy_cap = fy + normal_sign * 0.012
            for sx_c in (-1, 1):
                for sz_c in (-1, 1):
                    px_c = vx + sx_c * (vw * 0.5 - frame_t * 0.5)
                    pz_c = vz + sz_c * (vh * 0.5 - frame_t * 0.5)
                    add_box(bm, (px_c, cy_cap, pz_c), (c_sz, fd + 0.02, c_sz), ms)
            # Crisp angled copper louver slats set in front of the dark cavity
            step = (vh - frame_t * 3.0) / max(slats - 1, 1)
            z0 = vz - (vh - frame_t * 3.0) * 0.5
            for lv in range(slats):
                add_box(bm, (vx, vy + normal_sign * 0.056, z0 + lv * step),
                        (inner_w - 0.02, 0.085, 0.048), mc,
                        rot_euler=(-normal_sign * 0.48, 0, 0))

        # Detailed front blockhouse facade (-Y face between t2_deck and t3_turbine_stacks)
        fy_front = cy - 1.66
        add_box(bm, (cx, cy - 1.70, 5.80), (3.4, 0.28, 0.68), ms)
        add_box(bm, (cx, cy - 1.85, 5.80), (3.2, 0.12, 0.20), mc)
        # Bolted steel trim panels flanking center upper bay
        for px_tr in (-1.36, 1.36):
            add_box(bm, (cx + px_tr, fy_front - 0.04, 6.72), (0.86, 0.10, 0.96), ms)
            add_box(bm, (cx + px_tr, fy_front - 0.095, 6.72), (0.68, 0.04, 0.78), mb)
            for sx_b in (-0.34, 0.34):
                for sz_b in (-0.38, 0.38):
                    add_cylinder(bm, (cx + px_tr + sx_b, fy_front - 0.11, 6.72 + sz_b),
                                 0.030, 0.030, 0.05, segments=6, mat_idx=mc,
                                 rot_euler=(math.pi * 0.5, 0, 0))
        # Central recessed louvered steel/copper vent on front blockhouse
        _add_louver_vent(cx, fy_front - 0.02, 6.74, 1.18, 0.92, 5, normal_sign=-1.0, frame_t=0.08)
        # Two flanking vertical copper pipe risers with flanged collars on front facade
        for px_p in (-0.82, 0.82):
            add_cylinder(bm, (cx + px_p, fy_front - 0.18, 5.45), 0.10, 0.10, 4.10, segments=16, mat_idx=mc)
            for fz_p in (3.65, 5.05, 6.45, 7.38):
                _add_pipe_flange(bm, cx + px_p, fy_front - 0.18, fz_p, 0.18, 0.10, 0.08, "Z", 6, mc, ms)
        # Lower bolted steel trim sill plate across facade
        add_box(bm, (cx, fy_front - 0.04, 4.55), (3.60, 0.10, 0.24), ms)
        for bx_s in (-1.55, -0.95, 0.95, 1.55):
            add_cylinder(bm, (cx + bx_s, fy_front - 0.10, 4.55),
                         0.032, 0.032, 0.05, segments=6, mat_idx=mc,
                         rot_euler=(math.pi * 0.5, 0, 0))

        # Front manifold pipe offset cleanly forward (cy - 1.24) clear of turbine vertical copper ribs!
        man_y = cy - 1.24
        add_cylinder(bm, (cx, man_y, 8.75), 0.105, 0.105, 2.44,
                     segments=20, mat_idx=mc, rot_euler=(0, math.pi * 0.5, 0))
        # Central vertical dark-steel support pipe STOPPING BELOW horizontal pipe underside (z=8.645)!
        add_cylinder(bm, (cx, man_y, 8.10), 0.085, 0.085, 0.96, segments=16, mat_idx=ms)
        _add_pipe_flange(bm, cx, man_y, 7.72, 0.20, 0.09, 0.09, "Z", 6, mc, ms)
        # Bolted copper collar flange mating vertical support cleanly into bottom underside of horizontal pipe
        _add_pipe_flange(bm, cx, man_y, 8.61, 0.18, 0.09, 0.07, "Z", 6, mc, ms)
        # Central tee hub seated around horizontal pipe at (cx, man_y, 8.75)
        add_cylinder(bm, (cx, man_y, 8.75), 0.15, 0.15, 0.22,
                     segments=16, mat_idx=ms, rot_euler=(0, math.pi * 0.5, 0))
        _add_pipe_flange(bm, cx - 0.13, man_y, 8.75, 0.18, 0.10, 0.06, "X", 6, mc, ms)
        _add_pipe_flange(bm, cx + 0.13, man_y, 8.75, 0.18, 0.10, 0.06, "X", 6, mc, ms)
        # Forward T-collar flange (-Y) + clean horizontal stub axle so valve wheel floats freely in front of pipe!
        _add_pipe_flange(bm, cx, man_y - 0.145, 8.75, 0.14, 0.06, 0.055, "Y", 6, mc, ms)
        add_cylinder(bm, (cx, man_y - 0.30, 8.75), 0.044, 0.040, 0.28,
                     segments=12, mat_idx=ms, rot_euler=(math.pi * 0.5, 0, 0))
        add_cylinder(bm, (cx, man_y - 0.43, 8.75), 0.068, 0.062, 0.06,
                     segments=12, mat_idx=mc, rot_euler=(math.pi * 0.5, 0, 0))
        add_hollow_ring(bm, (cx, man_y - 0.42, 8.75), 0.22, 0.16, 0.05,
                        segments=20, mat_idx=mc, rot_euler=(math.pi * 0.5, 0, 0))
        for sp_k in range(4):
            a_sp = math.radians(sp_k * 90 + 45)
            add_beam_between(bm, (cx, man_y - 0.42, 8.75),
                             (cx + math.cos(a_sp) * 0.18, man_y - 0.42, 8.75 + math.sin(a_sp) * 0.18),
                             0.028, 0.028, mc)

        # Bolted copper mounting flange collars where branch stubs run back into BOTH steel turbine cylinders!
        for sx in (-1.22, 1.22):
            tx = cx + sx
            # Elbow junction block on front manifold end
            add_box(bm, (tx, man_y, 8.75), (0.28, 0.28, 0.28), ms)
            _add_pipe_flange(bm, tx - sx * 0.14, man_y, 8.75, 0.185, 0.10, 0.06, "X", 6, mc, ms)
            # Horizontal copper branch stub running straight back into curved turbine cylinder
            add_cylinder(bm, (tx, cy - 1.04, 8.75), 0.105, 0.105, 0.42,
                         segments=16, mat_idx=mc, rot_euler=(math.pi * 0.5, 0, 0))
            # Large bolted copper mounting flange collar seated flush against the curved turbine cylinder!
            _add_pipe_flange(bm, tx, cy - 0.99, 8.75, 0.22, 0.10, 0.08, "Y", 8, mc, ms)

        # Twin 32-segment smooth turbine stacks
        for sx in (-1.22, 1.22):
            tx = cx + sx
            # Satin gunmetal steel cylinder Z=7.60..13.70
            add_cylinder(bm, (tx, cy, 10.65), 1.02, 0.80, 6.10, segments=32, mat_idx=ms)

            # Base copper flange collar Z=8.03..8.39 + 16 3D hex bolt heads (top & rim!)
            add_hollow_ring(bm, (tx, cy, 8.21), 1.16, 0.86, 0.36, segments=32, mat_idx=mc)
            _add_collar_bolts(bm, tx, cy, 8.42, 1.07, 16, 0.042, 0.07, ms)
            _add_radial_collar_bolts(bm, tx, cy, 8.21, 1.165, 16, 0.036, 0.06, ms)

            # Mid-height copper reinforcement flange collar Z=10.55..10.85 + 14 3D hex bolt heads
            add_hollow_ring(bm, (tx, cy, 10.70), 1.04, 0.82, 0.30, segments=32, mat_idx=mc)
            _add_collar_bolts(bm, tx, cy, 10.88, 0.96, 14, 0.038, 0.06, ms)
            _add_radial_collar_bolts(bm, tx, cy, 10.70, 1.045, 14, 0.032, 0.055, ms)

            # Top exhaust copper collar Z=13.49..13.87 + 12 3D hex bolt heads
            add_hollow_ring(bm, (tx, cy, 13.68), 0.96, 0.60, 0.38, segments=32, mat_idx=mc)
            _add_collar_bolts(bm, tx, cy, 13.90, 0.86, 12, 0.036, 0.06, ms)

            # 4 beveled riveted copper vertical ribs with visible steel rivet studs
            for k in range(4):
                a = math.radians(k * 90 + 45)
                fx = tx + math.cos(a) * 0.87
                fy = cy + math.sin(a) * 0.87
                add_box(bm, (fx, fy, 10.93), (0.44, 0.14, 5.66), mc, rot_euler=(0, 0, a))
                add_box(bm, (tx + math.cos(a) * 0.95, cy + math.sin(a) * 0.95, 10.93),
                        (0.32, 0.09, 5.62), mc, rot_euler=(0, 0, a))
                for rz in (8.85, 9.45, 10.05, 11.35, 11.95, 12.55, 13.15):
                    add_cylinder(bm, (tx + math.cos(a) * 1.11, cy + math.sin(a) * 1.11, rz),
                                 0.030, 0.030, 0.055, segments=6, mat_idx=ms,
                                 rot_euler=(0, math.pi * 0.5, a))

            # Clean louver vents on front-facing cylinder flanks (-Y side)
            _add_louver_vent(tx, cy - 0.965, 9.60, 0.62, 0.96, 5, normal_sign=-1.0, frame_t=0.07)
            _add_louver_vent(tx, cy - 0.885, 11.98, 0.56, 0.80, 4, normal_sign=-1.0, frame_t=0.065)

            # Central spire mast + anchored halo ring
            add_cylinder(bm, (tx, cy, 14.35), 0.12, 0.06, 1.85, segments=16, mat_idx=ms)
            add_spoke_ring_assembly(bm, (tx, cy, 14.55), 0.82, 0.66, 0.12, 0.10, 4, 0.07, mc, ms, segments=28)

        # Rear elevation (+Y face) with clean non-overlapping louver vents & bolted copper pipe mounting collars!
        ry = cy + 1.65
        for vx in (-1.25, 1.25):
            _add_louver_vent(cx + vx, ry + 0.06, 2.35, 1.06, 1.36, 5, normal_sign=1.0, frame_t=0.085)
        for px in (-0.42, 0.42):
            add_cylinder(bm, (cx + px, ry + 0.34, 4.55), 0.18, 0.18, 6.20, segments=20, mat_idx=mc)
            # Bolted copper flange collars along rear vertical pipes
            for fz in (1.58, 3.05, 4.65, 6.15, 7.50):
                _add_pipe_flange(bm, cx + px, ry + 0.34, fz, 0.29, 0.17, 0.11, "Z", 8, mc, ms)
        add_cylinder(bm, (cx, ry + 0.42, 4.65), 0.14, 0.14, 3.20,
                     segments=16, mat_idx=mc, rot_euler=(0, math.pi * 0.5, 0))
        for vx in (-1.52, -0.82, 0.0, 0.82, 1.52):
            _add_pipe_flange(bm, cx + vx, ry + 0.42, 4.65, 0.24, 0.13, 0.09, "X", 6, mc, ms)
        # Rear horizontal pipe wall-return flange brackets
        for wx_f in (-1.52, 1.52):
            add_cylinder(bm, (cx + wx_f, ry + 0.22, 4.65), 0.13, 0.13, 0.40,
                         segments=14, mat_idx=mc, rot_euler=(math.pi * 0.5, 0, 0))
            _add_pipe_flange(bm, cx + wx_f, ry + 0.07, 4.65, 0.25, 0.12, 0.08, "Y", 8, mc, ms)
        for wx in (-1.35, 1.35):
            add_box(bm, (cx + wx, ry + 0.08, 5.65), (0.58, 0.12, 1.22), m_br)
            add_box(bm, (cx + wx, ry + 0.15, 5.65), (0.28, 0.06, 0.92), msl)
        add_beam_between(bm, (cx - 1.95, ry + 0.24, 1.40), (cx + 1.95, ry + 0.24, 7.35), 0.14, 0.14, ms)
        add_beam_between(bm, (cx + 1.95, ry + 0.24, 1.40), (cx - 1.95, ry + 0.24, 7.35), 0.14, 0.14, ms)
        add_box(bm, (cx, ry + 0.68, 3.40), (4.10, 0.86, 0.16), ms)
        add_box(bm, (cx, ry + 1.08, 3.45), (4.14, 0.10, 0.10), mc)
        for rx in (-1.95, -0.65, 0.65, 1.95):
            add_cylinder(bm, (cx + rx, ry + 1.08, 3.88), 0.05, 0.05, 0.82, segments=10, mat_idx=ms)
            add_beam_between(bm, (cx + rx, ry + 1.05, 3.36), (cx + rx, ry + 0.08, 2.55), 0.12, 0.12, ms)
        add_box(bm, (cx, ry + 1.08, 4.28), (4.06, 0.08, 0.08), mc)

    pieces["t3_turbine_stacks"] = create_mesh_object(
        "t3_turbine_stacks", _turbine_stacks, uv_scale=0.32, smooth=True, auto_smooth_deg=35.0
    )

    return {
        "theme": THEME_NAME,
        "pieces": pieces,
        "sky_horizon": SKY_HORIZON,
        "sky_zenith": SKY_ZENITH,
        "avatars": [
            ("avatar_t1", (0.55, -6.15, 0.25), 25.0),
            ("avatar_t2", (3.8, -2.0, 3.80), -90.0),
            ("avatar_t3", (-3.1, 0.4, 7.40), 15.0),
        ],
        # R6: Cleanly frames louver vent caps, offset manifold pipe, centered valve wheel & bolted flanges!
        "closeup_cam": ((2.15, -5.65, 10.18), (0.0, 1.9, 9.82), 36.0),
        "topdown_cam": ((0.0, -0.2, 35.5), (0.0, 0.2, 1.8), 35.0),
        "lighting": dict(sun_energy=2.62, sun_color=(1.0, 0.92, 0.84), sun_rot_deg=(48, 0, 42),
                         world_strength=1.08, world_color=(0.76, 0.80, 0.90),
                         fill_energy=1.18, rim_energy=0.95, back_energy=1.32),
    }
