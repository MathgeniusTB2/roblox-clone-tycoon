"""
Swarm Builder #9 — WindArmory
Stepped Blue-and-White Medieval Stone Citadel & 3 Classic 4-Blade Cloth-Sail Windmills.

Anchor: ANCHORS["wind_armory"] = (-19.2, 3.8, 13.8), floor_z = 13.8, radius = 5.8
Coordinate convention (Blender Z-up):
  -X = Left, +X = Right, -Y = Front (hero camera side), +Y = Rear, +Z = Up
"""
import os
import sys
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

_MOD_DIR = os.path.dirname(os.path.abspath(__file__))
if _MOD_DIR not in sys.path:
    sys.path.insert(0, _MOD_DIR)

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
# MATERIALS (crisp, saturated stylized Roblox palette matching P4 v5)
# ---------------------------------------------------------------------------
def _init_materials():
    return {
        "plaster": make_mat("WA_WhitePlaster", (0.94, 0.93, 0.90), roughness=0.72),
        "stone": make_mat("WA_StonePlinth", (0.68, 0.69, 0.72), roughness=0.80),
        "stone_dark": make_mat("WA_StoneDark", (0.48, 0.50, 0.55), roughness=0.84),
        "blue": make_mat("WA_CobaltBlue", (0.14, 0.34, 0.78), roughness=0.48),
        "roof_blue": make_mat("WA_SlateBlueRoof", (0.16, 0.38, 0.76), roughness=0.46),
        "roof_trim": make_mat("WA_RoofTrim", (0.86, 0.89, 0.94), roughness=0.55),
        "timber": make_mat("WA_DarkOak", (0.28, 0.17, 0.10), roughness=0.70),
        "wood_light": make_mat("WA_SailWood", (0.48, 0.31, 0.17), roughness=0.65),
        "gold": make_mat("WA_GoldBrass", (0.96, 0.74, 0.18), roughness=0.28, metallic=0.85),
        "iron": make_mat("WA_DarkIron", (0.22, 0.24, 0.28), roughness=0.42, metallic=0.75),
        "sail": make_mat("WA_ClothSail", (0.97, 0.95, 0.88), roughness=0.85),
        "win_glow": make_mat(
            "WA_WindowGlow",
            (1.00, 0.78, 0.34),
            roughness=0.25,
            emission_color=(1.00, 0.72, 0.22),
            emission_strength=3.6,
        ),
        "shutter": make_mat("WA_BlueShutter", (0.11, 0.29, 0.68), roughness=0.50),
    }


# ---------------------------------------------------------------------------
# GEOMETRY HELPERS
# ---------------------------------------------------------------------------
def _new_obj(name, bm, mat, col, smooth=False, loc=(0, 0, 0), rot=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if mat is not None:
        obj.data.materials.append(mat)
    link_to_collection(obj, col)
    if smooth:
        set_smooth(obj)
    else:
        set_flat(obj)
    return obj


def _add_box(name, size, loc, mat, col, bevel=0.0, rot=(0, 0, 0)):
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel,
            segments=2,
            affect="EDGES",
            clamp_overlap=True,
        )
    return _new_obj(name, bm, mat, col, smooth=False, loc=loc, rot=rot)


def _add_cyl(name, r1, r2, depth, segs, loc, mat, col, rot=(0, 0, 0), smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=r1,
        radius2=r2,
        depth=depth,
    )
    return _new_obj(name, bm, mat, col, smooth=smooth, loc=loc, rot=rot)


def _add_gable_roof(name, width_x, depth_y, height_z, overhang_x, overhang_y, thickness, loc, mat, col):
    """Pitched gabled roof with ridge running along Y axis (gable facing -Y / +Y)."""
    hx = width_x * 0.5 + overhang_x
    hy = depth_y * 0.5 + overhang_y
    bm = bmesh.new()
    # Two thick sloped slabs meeting at ridge (0, *, height_z)
    for side in (-1, 1):
        # Bottom outer, bottom inner-top, top inner-top, top outer
        p_out_b = Vector((side * hx, 0.0, -thickness * 0.45))
        p_in_b = Vector((0.0, 0.0, height_z - thickness * 0.35))
        slope_dir = (p_in_b - p_out_b).normalized()
        n = Vector((-side * slope_dir.z, 0.0, side * slope_dir.x)).normalized()
        if n.z < 0:
            n = -n
        v0 = bm.verts.new((side * hx, -hy, -thickness * 0.45))
        v1 = bm.verts.new((0.0, -hy, height_z - thickness * 0.35))
        v2 = bm.verts.new((0.0, hy, height_z - thickness * 0.35))
        v3 = bm.verts.new((side * hx, hy, -thickness * 0.45))
        v4 = bm.verts.new(v0.co + n * thickness)
        v5 = bm.verts.new(v1.co + n * thickness)
        v6 = bm.verts.new(v2.co + n * thickness)
        v7 = bm.verts.new(v3.co + n * thickness)
        # Ensure consistent outward winding
        bm.faces.new((v0, v1, v2, v3))
        bm.faces.new((v7, v6, v5, v4))
        bm.faces.new((v0, v4, v5, v1))
        bm.faces.new((v3, v2, v6, v7))
        bm.faces.new((v0, v3, v7, v4))
        bm.faces.new((v1, v5, v6, v2))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _new_obj(name, bm, mat, col, smooth=False, loc=loc)


def _add_gable_wall(name, width_x, height_z, depth_y, loc, mat, col):
    """Triangular masonry/plaster gable infill below pitched roof."""
    hx = width_x * 0.5
    hy = depth_y * 0.5
    bm = bmesh.new()
    v0 = bm.verts.new((-hx, -hy, 0.0))
    v1 = bm.verts.new((hx, -hy, 0.0))
    v2 = bm.verts.new((0.0, -hy, height_z))
    v3 = bm.verts.new((-hx, hy, 0.0))
    v4 = bm.verts.new((hx, hy, 0.0))
    v5 = bm.verts.new((0.0, hy, height_z))
    bm.faces.new((v0, v1, v2))
    bm.faces.new((v5, v4, v3))
    bm.faces.new((v0, v3, v4, v1))
    bm.faces.new((v1, v4, v5, v2))
    bm.faces.new((v2, v5, v3, v0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _new_obj(name, bm, mat, col, smooth=False, loc=loc)


def _add_arch_window(name, center, width, height, face_yaw, mats, col, with_shutters=True):
    """
    Warm glowing recessed arched window with blue surround, sill, timber mullions,
    and optional cobalt-blue shutters. Built in local coords facing -Y, then rotated by face_yaw.
    """
    rot_m = Matrix.Rotation(face_yaw, 4, "Z")
    c = Vector(center)

    def place_part(pname, bm, mat, local_pos=(0, 0, 0), local_rot=(0, 0, 0), smooth=False):
        world_pos = c + (rot_m @ Vector(local_pos))
        eul = Euler(local_rot, "XYZ")
        final_rot = (rot_m @ eul.to_matrix().to_4x4()).to_euler("XYZ")
        return _new_obj(pname, bm, mat, col, smooth=smooth, loc=world_pos, rot=final_rot)

    hw = width * 0.5
    rect_h = max(height - hw, height * 0.55)
    arch_r = hw

    # Build arched glass polygon facing -Y
    bm_g = bmesh.new()
    pts = [(-hw, 0.0)]
    segs = 10
    for i in range(segs + 1):
        ang = math.pi * (i / segs)
        pts.append((math.cos(ang) * arch_r, rect_h + math.sin(ang) * arch_r))
    pts.append((hw, 0.0))
    # Extrude slightly in Y
    front_v = [bm_g.verts.new((px, -0.02, pz - height * 0.45)) for px, pz in pts]
    back_v = [bm_g.verts.new((px, 0.08, pz - height * 0.45)) for px, pz in pts]
    bm_g.faces.new(front_v)
    bm_g.faces.new(list(reversed(back_v)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm_g.faces.new((front_v[i], back_v[i], back_v[j], front_v[j]))
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    place_part(f"{name}_Glow", bm_g, mats["win_glow"], local_pos=(0, -0.01, 0))

    # Stone / blue outer frame arch trim (sides + top arch ring)
    frame_t = 0.09
    for side in (-1, 1):
        bm_f = bmesh.new()
        bmesh.ops.create_cube(bm_f, size=1.0, matrix=Matrix.Diagonal((frame_t, 0.14, rect_h + 0.04, 1.0)))
        place_part(
            f"{name}_Frame_{'L' if side < 0 else 'R'}",
            bm_f,
            mats["blue"],
            local_pos=(side * (hw + frame_t * 0.4), -0.04, rect_h * 0.5 - height * 0.45),
        )
    # Arch ring segments
    for i in range(segs):
        a0 = math.pi * (i / segs)
        a1 = math.pi * ((i + 1) / segs)
        am = 0.5 * (a0 + a1)
        seg_len = (a1 - a0) * (arch_r + frame_t * 0.45) * 1.15
        bm_a = bmesh.new()
        bmesh.ops.create_cube(bm_a, size=1.0, matrix=Matrix.Diagonal((seg_len, 0.14, frame_t, 1.0)))
        place_part(
            f"{name}_Arch_{i}",
            bm_a,
            mats["blue"],
            local_pos=(
                math.cos(am) * (arch_r + frame_t * 0.45),
                -0.04,
                rect_h + math.sin(am) * (arch_r + frame_t * 0.45) - height * 0.45,
            ),
            local_rot=(0.0, -(am - math.pi * 0.5), 0.0),
        )

    # Stone sill
    bm_s = bmesh.new()
    bmesh.ops.create_cube(bm_s, size=1.0, matrix=Matrix.Diagonal((width + 0.30, 0.24, 0.11, 1.0)))
    place_part(f"{name}_Sill", bm_s, mats["stone"], local_pos=(0.0, -0.07, -height * 0.45 - 0.04))

    # Timber mullions (cross)
    bm_mv = bmesh.new()
    bmesh.ops.create_cube(bm_mv, size=1.0, matrix=Matrix.Diagonal((0.05, 0.07, rect_h + arch_r * 0.92, 1.0)))
    place_part(f"{name}_MullionV", bm_mv, mats["timber"], local_pos=(0.0, -0.04, (rect_h + arch_r * 0.92) * 0.5 - height * 0.45))
    bm_mh = bmesh.new()
    bmesh.ops.create_cube(bm_mh, size=1.0, matrix=Matrix.Diagonal((width * 0.98, 0.07, 0.05, 1.0)))
    place_part(f"{name}_MullionH", bm_mh, mats["timber"], local_pos=(0.0, -0.04, rect_h * 0.52 - height * 0.45))

    # Optional blue shutters
    if with_shutters:
        sh_w = width * 0.38
        for side in (-1, 1):
            bm_sh = bmesh.new()
            bmesh.ops.create_cube(bm_sh, size=1.0, matrix=Matrix.Diagonal((sh_w, 0.06, rect_h, 1.0)))
            place_part(
                f"{name}_Shutter_{'L' if side < 0 else 'R'}",
                bm_sh,
                mats["shutter"],
                local_pos=(side * (hw + frame_t + sh_w * 0.52), -0.05, rect_h * 0.5 - height * 0.45),
                local_rot=(0.0, 0.0, side * math.radians(14)),
            )


def _add_arched_door(name, center, width, height, mats, col):
    """Arched dark-oak wooden front door facing -Y with stone surround and gold keystone."""
    cx, cy, cz = center
    hw = width * 0.5
    rect_h = height - hw
    arch_r = hw
    segs = 12

    # Dark oak recessed door panel
    bm_d = bmesh.new()
    pts = [(-hw, 0.0)]
    for i in range(segs + 1):
        ang = math.pi * (i / segs)
        pts.append((math.cos(ang) * arch_r, rect_h + math.sin(ang) * arch_r))
    pts.append((hw, 0.0))
    fv = [bm_d.verts.new((cx + px, cy - 0.03, cz + pz)) for px, pz in pts]
    bv = [bm_d.verts.new((cx + px, cy + 0.14, cz + pz)) for px, pz in pts]
    bm_d.faces.new(fv)
    bm_d.faces.new(list(reversed(bv)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm_d.faces.new((fv[i], bv[i], bv[j], fv[j]))
    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
    _new_obj(f"{name}_Panel", bm_d, mats["timber"], col)

    # Vertical plank grooves / straps
    for xoff in (-0.36, -0.12, 0.12, 0.36):
        if abs(xoff) < hw - 0.08:
            _add_box(f"{name}_Plank_{xoff:.2f}", (0.04, 0.06, rect_h + 0.2), (cx + xoff, cy - 0.045, cz + rect_h * 0.55), mats["wood_light"], col)
    # Iron hinge bands
    for zoff in (0.42, 1.05):
        _add_box(f"{name}_Strap_{zoff:.2f}", (width * 0.92, 0.06, 0.07), (cx, cy - 0.055, cz + zoff), mats["iron"], col)
    # Gold ring handle
    _add_cyl(f"{name}_Handle", 0.08, 0.08, 0.06, 12, (cx + 0.28, cy - 0.08, cz + 0.85), mats["gold"], col, rot=(math.pi * 0.5, 0, 0))

    # Cobalt blue & stone arched door surround
    frame_t = 0.22
    for side in (-1, 1):
        _add_box(
            f"{name}_Jamb_{'L' if side < 0 else 'R'}",
            (frame_t, 0.28, rect_h + 0.08),
            (cx + side * (hw + frame_t * 0.45), cy - 0.08, cz + rect_h * 0.5),
            mats["blue"],
            col,
            bevel=0.02,
        )
    for i in range(segs):
        a0 = math.pi * (i / segs)
        a1 = math.pi * ((i + 1) / segs)
        am = 0.5 * (a0 + a1)
        seg_len = (a1 - a0) * (arch_r + frame_t * 0.45) * 1.18
        _add_box(
            f"{name}_ArchSeg_{i}",
            (seg_len, 0.28, frame_t),
            (cx + math.cos(am) * (arch_r + frame_t * 0.45), cy - 0.08, cz + rect_h + math.sin(am) * (arch_r + frame_t * 0.45)),
            mats["stone"] if i % 2 == 0 else mats["blue"],
            col,
            bevel=0.015,
            rot=(0.0, -(am - math.pi * 0.5), 0.0),
        )
    # Gold keystone at crown of arch
    _add_box(
        f"{name}_GoldKeystone",
        (0.32, 0.36, 0.38),
        (cx, cy - 0.11, cz + rect_h + arch_r + frame_t * 0.52),
        mats["gold"],
        col,
        bevel=0.03,
    )


def _add_windmill_rotor(name, hub_pos, blade_len, yaw_rad, initial_roll_rad, mats, col):
    """
    Classic 4-blade cloth-sail windmill rotor:
    - Brass & dark-oak central hub projecting along local -Y (rotated by yaw_rad)
    - 4 crossed wooden lattice spar frames (main spar + 4 crossbars + outer edge rail)
    - 4 wide slightly angled cream/white cloth canvas sails
    """
    hub_v = Vector(hub_pos)
    yaw_m = Matrix.Rotation(yaw_rad, 4, "Z")

    def place_local(obj_name, bm, mat, lp, lr=(0, 0, 0), smooth=False):
        # Rotor faces -Y in local space before yaw_rad
        wp = hub_v + (yaw_m @ Vector(lp))
        eul = Euler(lr, "XYZ")
        rot = (yaw_m @ eul.to_matrix().to_4x4()).to_euler("XYZ")
        return _new_obj(obj_name, bm, mat, col, smooth=smooth, loc=wp, rot=rot)

    # Axle shaft protruding from tower wall (-Y local)
    bm_shaft = bmesh.new()
    bmesh.ops.create_cone(bm_shaft, cap_ends=True, cap_tris=False, segments=14, radius1=0.20, radius2=0.18, depth=0.72)
    place_local(f"{name}_Shaft", bm_shaft, mats["timber"], (0.0, 0.24, 0.0), (math.pi * 0.5, 0.0, 0.0), smooth=True)

    # Brass collar behind hub
    bm_col = bmesh.new()
    bmesh.ops.create_cone(bm_col, cap_ends=True, cap_tris=False, segments=16, radius1=0.28, radius2=0.28, depth=0.16)
    place_local(f"{name}_BrassCollar", bm_col, mats["gold"], (0.0, 0.02, 0.0), (math.pi * 0.5, 0.0, 0.0), smooth=True)

    # Central wooden/brass hub cap
    bm_hub = bmesh.new()
    bmesh.ops.create_cone(bm_hub, cap_ends=True, cap_tris=False, segments=16, radius1=0.30, radius2=0.22, depth=0.26)
    place_local(f"{name}_Hub", bm_hub, mats["timber"], (0.0, -0.14, 0.0), (math.pi * 0.5, 0.0, 0.0), smooth=True)

    bm_cap = bmesh.new()
    bmesh.ops.create_uvsphere(bm_cap, u_segments=12, v_segments=8, radius=0.15)
    place_local(f"{name}_HubBrassCap", bm_cap, mats["gold"], (0.0, -0.26, 0.0), smooth=True)

    # Build the 4 blades in a single combined mesh per material (wood frame + cream cloth sail)
    # so the rotor stays ultra-clean and crisp.
    sail_inner = 0.22 * blade_len
    sail_outer = 0.98 * blade_len
    sail_w = 0.30 * blade_len
    pitch = math.radians(14.0)  # slight aerodynamic twist/angle on canvas sails

    bm_wood = bmesh.new()
    bm_sail = bmesh.new()

    for i in range(4):
        ang = initial_roll_rad + i * (math.pi * 0.5)
        # Rotate around local Y axis (facing -Y)
        m_blade = Matrix.Translation((0.0, -0.14, 0.0)) @ Matrix.Rotation(ang, 4, "Y")

        # Main wooden spar (runs from 0 to blade_len along +Z in blade frame)
        m_spar = m_blade @ Matrix.Translation((0.0, 0.0, blade_len * 0.5)) @ Matrix.Diagonal((0.11, 0.11, blade_len, 1.0))
        bmesh.ops.create_cube(bm_wood, size=1.0, matrix=m_spar)

        # Sail lattice pitch transform (angled slightly around blade Z axis)
        m_sail_frame = m_blade @ Matrix.Rotation(pitch, 4, "Z")

        # Leading & trailing outer frame rails
        m_edge = (
            m_sail_frame
            @ Matrix.Translation((sail_w, 0.0, 0.5 * (sail_inner + sail_outer)))
            @ Matrix.Diagonal((0.055, 0.055, sail_outer - sail_inner, 1.0))
        )
        bmesh.ops.create_cube(bm_wood, size=1.0, matrix=m_edge)

        # 5 cross-bars (lattice rungs)
        for j in range(5):
            rz = sail_inner + (sail_outer - sail_inner) * (j / 4.0)
            m_rung = (
                m_sail_frame
                @ Matrix.Translation((sail_w * 0.5, 0.0, rz))
                @ Matrix.Diagonal((sail_w, 0.05, 0.055, 1.0))
            )
            bmesh.ops.create_cube(bm_wood, size=1.0, matrix=m_rung)

        # Wide cream/white cloth canvas sail (thin slab slightly offset in front of lattice)
        m_canvas = (
            m_sail_frame
            @ Matrix.Translation((sail_w * 0.51, -0.025, 0.5 * (sail_inner + sail_outer)))
            @ Matrix.Diagonal((sail_w * 0.94, 0.032, (sail_outer - sail_inner) * 0.97, 1.0))
        )
        bmesh.ops.create_cube(bm_sail, size=1.0, matrix=m_canvas)

    place_local(f"{name}_WoodFrame", bm_wood, mats["wood_light"], (0.0, 0.0, 0.0))
    place_local(f"{name}_ClothSails", bm_sail, mats["sail"], (0.0, 0.0, 0.0))


def _add_wing_tower(name, base_xyz, radius, body_h, roof_h, segs, mats, col):
    """Octagonal/cylindrical medieval white plaster wing tower with blue bands, pilasters, and pitched blue roof."""
    bx, by, bz = base_xyz
    # Stone base skirt
    _add_cyl(f"{name}_Base", radius * 1.12, radius * 1.08, 0.72, segs, (bx, by, bz + 0.36), mats["stone"], col, smooth=False)
    _add_cyl(f"{name}_BaseTrim", radius * 1.11, radius * 1.11, 0.16, segs, (bx, by, bz + 0.76), mats["stone_dark"], col, smooth=False)
    # White plaster tower body
    _add_cyl(f"{name}_Body", radius, radius * 0.94, body_h, segs, (bx, by, bz + 0.80 + body_h * 0.5), mats["plaster"], col, smooth=False)
    # Cobalt blue mid-belt and cornice bands
    _add_cyl(f"{name}_MidBand", radius * 1.03, radius * 1.03, 0.22, segs, (bx, by, bz + 0.80 + body_h * 0.48), mats["blue"], col, smooth=False)
    eave_z = bz + 0.80 + body_h
    _add_cyl(f"{name}_Cornice", radius * 1.10, radius * 1.14, 0.30, segs, (bx, by, eave_z + 0.10), mats["blue"], col, smooth=False)
    _add_cyl(f"{name}_WhiteEave", radius * 1.16, radius * 1.16, 0.14, segs, (bx, by, eave_z + 0.28), mats["roof_trim"], col, smooth=False)
    # Slate blue conical/faceted roof
    _add_cyl(f"{name}_Roof", radius * 1.24, 0.12, roof_h, segs, (bx, by, eave_z + 0.34 + roof_h * 0.5), mats["roof_blue"], col, smooth=False)
    # Gold finial spire
    top_z = eave_z + 0.34 + roof_h
    _add_cyl(f"{name}_FinialStem", 0.09, 0.04, 0.55, 8, (bx, by, top_z + 0.26), mats["gold"], col, smooth=True)
    bm_orb = bmesh.new()
    bmesh.ops.create_uvsphere(bm_orb, u_segments=10, v_segments=6, radius=0.14)
    _new_obj(f"{name}_FinialOrb", bm_orb, mats["gold"], col, smooth=True, loc=(bx, by, top_z + 0.56))
    return eave_z


# ---------------------------------------------------------------------------
# MAIN MODULE BUILDER
# ---------------------------------------------------------------------------
def build():
    col = get_or_create_collection("WindArmory")
    mats = _init_materials()

    ax, ay, az = ANCHORS["wind_armory"]["center"]  # (-19.2, 3.8, 13.8)
    fz = ANCHORS["wind_armory"]["floor_z"]  # 13.8

    # All local coordinates relative to (ax, ay, fz)
    def wp(lx, ly, lz):
        return (ax + lx, ay + ly, fz + lz)

    # 1. CLEAN STEPPED STONE PLINTH BASE (no crenellated castle wall!)
    _add_box("WA_Plinth_Lower", (9.2, 6.2, 0.60), wp(0.0, 0.25, 0.30), mats["stone_dark"], col, bevel=0.06)
    _add_box("WA_Plinth_Upper", (8.6, 5.6, 0.42), wp(0.0, 0.25, 0.72), mats["stone"], col, bevel=0.05)

    # Front stone entrance steps descending gently toward -Y (stops well clear of floor buttons at world Y=-0.2/-0.4)
    num_steps = 4
    for i in range(num_steps):
        t = i / (num_steps - 1)
        sw = 2.9 + i * 0.26
        sd = 0.52
        sh = 0.90 - i * 0.22
        sy = -2.45 - i * 0.44
        _add_box(f"WA_FrontStep_{i}", (sw, sd, sh), wp(0.0, sy, sh * 0.5), mats["stone"], col, bevel=0.03)
    # Low stone cheek walls flanking the steps
    for side in (-1, 1):
        _add_box(
            f"WA_StepCheek_{'L' if side < 0 else 'R'}",
            (0.32, 1.85, 0.88),
            wp(side * 1.72, -2.95, 0.44),
            mats["stone_dark"],
            col,
            bevel=0.03,
        )
        _add_box(
            f"WA_StepCap_{'L' if side < 0 else 'R'}",
            (0.42, 1.92, 0.14),
            wp(side * 1.72, -2.95, 0.92),
            mats["blue"],
            col,
            bevel=0.02,
        )

    deck_z = 0.93

    # 2. MAIN CHAPEL HALL (front-central whitewashed body with blue pilasters & pitched slate-blue roof)
    hall_w, hall_d, hall_h = 5.4, 4.4, 3.25
    hall_y = 0.35
    _add_box("WA_MainHall_Body", (hall_w, hall_d, hall_h), wp(0.0, hall_y, deck_z + hall_h * 0.5), mats["plaster"], col, bevel=0.04)
    # Cobalt-blue corner pilasters
    for sx in (-1, 1):
        for sy in (-1, 1):
            _add_box(
                f"WA_HallPilaster_{sx}_{sy}",
                (0.42, 0.42, hall_h + 0.12),
                wp(sx * (hall_w * 0.5 - 0.10), hall_y + sy * (hall_d * 0.5 - 0.10), deck_z + hall_h * 0.5),
                mats["blue"],
                col,
                bevel=0.02,
            )
    # Timber beams across front facade
    _add_box("WA_HallBeam_Mid", (hall_w + 0.12, 0.16, 0.18), wp(0.0, hall_y - hall_d * 0.5 - 0.02, deck_z + hall_h * 0.72), mats["timber"], col)
    _add_box("WA_HallCornice", (hall_w + 0.38, hall_d + 0.38, 0.24), wp(0.0, hall_y, deck_z + hall_h + 0.05), mats["blue"], col, bevel=0.02)

    # Gable infill & pitched slate-blue roof
    gable_h = 1.95
    _add_gable_wall("WA_HallGableWall", hall_w, gable_h, hall_d, wp(0.0, hall_y, deck_z + hall_h), mats["plaster"], col)
    _add_gable_roof("WA_HallRoof", hall_w, hall_d, gable_h, 0.45, 0.48, 0.26, wp(0.0, hall_y, deck_z + hall_h + 0.05), mats["roof_blue"], col)
    # Roof ridge beam
    _add_box("WA_HallRidge", (0.28, hall_d + 1.02, 0.26), wp(0.0, hall_y, deck_z + hall_h + gable_h + 0.12), mats["roof_trim"], col, bevel=0.02)

    # Front arched dark-oak door with gold keystone (faces -Y)
    _add_arched_door("WA_FrontDoor", wp(0.0, hall_y - hall_d * 0.5, deck_z), 1.48, 2.28, mats, col)

    # Flanking warm glowing arched windows on front hall
    for side in (-1, 1):
        _add_arch_window(
            f"WA_HallWin_Front_{'L' if side < 0 else 'R'}",
            wp(side * 1.72, hall_y - hall_d * 0.5, deck_z + 1.38),
            0.78,
            1.28,
            0.0,
            mats,
            col,
            with_shutters=True,
        )
    # Small circular rose/gable window above door
    _add_arch_window("WA_HallGableWin", wp(0.0, hall_y - hall_d * 0.5, deck_z + hall_h + 0.72), 0.72, 0.92, 0.0, mats, col, with_shutters=False)

    # 3. STEPPED CENTRAL HIGH TOWER (multi-tiered chapel-like belfry tower rising above wings)
    ct_y = 0.95
    # Lower tier (white plaster square with blue corner trim)
    ct1_w, ct1_d, ct1_h = 3.2, 3.0, 2.85
    ct1_base = deck_z + hall_h + 0.45
    _add_box("WA_CenterTower_T1", (ct1_w, ct1_d, ct1_h), wp(0.0, ct_y, ct1_base + ct1_h * 0.5), mats["plaster"], col, bevel=0.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _add_box(
                f"WA_CT1_Pilaster_{sx}_{sy}",
                (0.34, 0.34, ct1_h + 0.08),
                wp(sx * (ct1_w * 0.5 - 0.08), ct_y + sy * (ct1_d * 0.5 - 0.08), ct1_base + ct1_h * 0.5),
                mats["blue"],
                col,
                bevel=0.02,
            )
    # Blue stepped cornice band
    ct2_base = ct1_base + ct1_h
    _add_box("WA_CT1_Cornice", (ct1_w + 0.42, ct1_d + 0.42, 0.28), wp(0.0, ct_y, ct2_base + 0.08), mats["blue"], col, bevel=0.02)

    # Upper tier (slightly narrower octagonal/stepped white cap housing main windmill)
    ct2_h = 2.15
    _add_box("WA_CenterTower_T2", (2.55, 2.45, ct2_h), wp(0.0, ct_y, ct2_base + 0.22 + ct2_h * 0.5), mats["plaster"], col, bevel=0.04)
    # Vertical timber accents
    for sx in (-1, 1):
        _add_box(f"WA_CT2_Timber_{sx}", (0.22, 0.22, ct2_h), wp(sx * 1.18, ct_y - 1.14, ct2_base + 0.22 + ct2_h * 0.5), mats["timber"], col)
    # Glowing arched window on lower central tower sides
    _add_arch_window("WA_CT1_Win_L", wp(-ct1_w * 0.5, ct_y, ct1_base + 1.28), 0.72, 1.18, math.radians(-90), mats, col, with_shutters=False)
    _add_arch_window("WA_CT1_Win_R", wp(ct1_w * 0.5, ct_y, ct1_base + 1.28), 0.72, 1.18, math.radians(90), mats, col, with_shutters=False)
    _add_arch_window("WA_CT1_Win_F", wp(0.0, ct_y - ct1_d * 0.5, ct1_base + 1.32), 0.80, 1.28, 0.0, mats, col, with_shutters=True)

    # Pitched blue cap roof on central high tower
    ct_eave_z = ct2_base + 0.22 + ct2_h
    _add_box("WA_CT2_Cornice", (2.95, 2.85, 0.26), wp(0.0, ct_y, ct_eave_z + 0.08), mats["blue"], col, bevel=0.02)
    _add_cyl("WA_CenterTower_Roof", 2.02, 0.14, 2.35, 8, wp(0.0, ct_y, ct_eave_z + 0.20 + 1.175), mats["roof_blue"], col, smooth=False)
    _add_cyl("WA_CenterTower_Spire", 0.11, 0.04, 0.75, 8, wp(0.0, ct_y, ct_eave_z + 2.85), mats["gold"], col, smooth=True)
    bm_ct_orb = bmesh.new()
    bmesh.ops.create_uvsphere(bm_ct_orb, u_segments=12, v_segments=8, radius=0.18)
    _new_obj("WA_CenterTower_Orb", bm_ct_orb, mats["gold"], col, smooth=True, loc=wp(0.0, ct_y, ct_eave_z + 3.25))

    # 4. FLANKING LEFT & RIGHT WING CONNECTORS & TOWERS
    # Left wing (slightly forward-left, houses 2nd windmill!)
    lw_pos = wp(-3.45, -0.05, deck_z)
    _add_box("WA_LeftConnector", (1.65, 2.35, 2.35), wp(-2.60, 0.25, deck_z + 1.18), mats["plaster"], col, bevel=0.03)
    _add_gable_roof("WA_LeftConnector_Roof", 2.35, 1.80, 0.95, 0.25, 0.28, 0.18, wp(-2.60, 0.25, deck_z + 2.35), mats["roof_blue"], col)
    lw_eave = _add_wing_tower("WA_LeftTower", lw_pos, 1.38, 3.35, 1.95, 8, mats, col)
    _add_arch_window("WA_LeftTower_Win", wp(-3.45, -0.05 - 1.38, deck_z + 2.10), 0.66, 1.08, math.radians(-16), mats, col, with_shutters=True)

    # Right wing (slightly stepped back-right, houses 3rd windmill!)
    rw_pos = wp(3.35, 0.85, deck_z)
    _add_box("WA_RightConnector", (1.65, 2.25, 2.45), wp(2.55, 0.65, deck_z + 1.22), mats["plaster"], col, bevel=0.03)
    _add_gable_roof("WA_RightConnector_Roof", 2.25, 1.75, 0.95, 0.25, 0.28, 0.18, wp(2.55, 0.65, deck_z + 2.45), mats["roof_blue"], col)
    rw_eave = _add_wing_tower("WA_RightTower", rw_pos, 1.32, 3.85, 1.90, 8, mats, col)
    _add_arch_window("WA_RightTower_Win", wp(3.35, 0.85 - 1.32, deck_z + 2.25), 0.66, 1.08, math.radians(12), mats, col, with_shutters=True)

    # 5. THREE CLASSIC 4-BLADE CLOTH-SAIL WINDMILLS (matching P4 v5!)
    # Windmill 1 — Central High Tower (largest hero rotor)
    _add_windmill_rotor(
        "WA_Windmill_Center",
        wp(0.0, ct_y - 1.32, ct2_base + 1.92),
        blade_len=3.20,
        yaw_rad=math.radians(4.0),
        initial_roll_rad=math.radians(32.0),
        mats=mats,
        col=col,
    )
    # Windmill 2 — Left Wing Tower
    _add_windmill_rotor(
        "WA_Windmill_Left",
        wp(-3.45 - 0.30, -0.05 - 1.34, lw_eave - fz - 0.55),
        blade_len=2.65,
        yaw_rad=math.radians(-18.0),
        initial_roll_rad=math.radians(18.0),
        mats=mats,
        col=col,
    )
    # Windmill 3 — Right Wing Tower
    _add_windmill_rotor(
        "WA_Windmill_Right",
        wp(3.35 + 0.16, 0.85 - 1.30, rw_eave - fz - 0.55),
        blade_len=2.55,
        yaw_rad=math.radians(14.0),
        initial_roll_rad=math.radians(42.0),
        mats=mats,
        col=col,
    )

    return col


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    os.makedirs(GLB_DIR, exist_ok=True)
    out_glb = os.path.join(GLB_DIR, "WindArmory.glb")
    exported_count = export_collection_glb("WindArmory", out_glb)
    print(f"[WindArmory] Exported {exported_count} objects to {out_glb}")
