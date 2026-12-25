"""
Swarm Module #10: ObsidianFortress — Standalone Hero Keep & 2 Roof Cannons.
Built for Blender 3.4.1 -> GLB export for Roblox Clone Tycoon Carved Floating Mountain Hub.

Exposes:
    build() -> creates and populates ONLY the 'ObsidianFortress' collection.
"""
import math
import os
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


def _add_box(bm, center, size, bevel=0.0):
    mat = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    if bevel > 0.0:
        verts = res["verts"]
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel,
            segments=1,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    return res["verts"]


def _add_cyl(bm, center, radius1, radius2, depth, segments=20, matrix=None):
    if matrix is None:
        matrix = Matrix.Translation(Vector(center))
    else:
        matrix = matrix @ Matrix.Translation(Vector(center))
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius1,
        radius2=radius2,
        depth=depth,
        matrix=matrix,
    )
    return res["verts"]


def _add_sphere(bm, center, radius, u_seg=14, v_seg=10, matrix=None):
    if matrix is None:
        matrix = Matrix.Translation(Vector(center))
    else:
        matrix = matrix @ Matrix.Translation(Vector(center))
    res = bmesh.ops.create_uvsphere(
        bm,
        u_segments=u_seg,
        v_segments=v_seg,
        radius=radius,
        matrix=matrix,
    )
    return res["verts"]


def _add_arrow_slit(bm_frame, bm_glow, bm_gold, center, normal_dir, width=0.30, height=1.12, depth=0.14):
    """Creates a framed glowing amber arrow-slit window oriented along normal_dir (+X,-X,+Y,-Y)."""
    cx, cy, cz = center
    nx, ny = normal_dir
    out = Vector((nx, ny, 0.0)).normalized()
    tangent = Vector((-ny, nx, 0.0)).normalized()

    def box_oriented(bm, off_n, off_t, off_z, sz_t, sz_n, sz_z, bevel=0.0):
        pos = Vector((cx, cy, cz)) + out * off_n + tangent * off_t + Vector((0, 0, off_z))
        # Build rotation matrix so local X = tangent, local Y = out, local Z = up
        rot = Matrix((
            (tangent.x, out.x, 0.0, 0.0),
            (tangent.y, out.y, 0.0, 0.0),
            (0.0,       0.0,   1.0, 0.0),
            (0.0,       0.0,   0.0, 1.0),
        ))
        xf = Matrix.Translation(pos) @ rot @ Matrix.Diagonal((sz_t, sz_n, sz_z, 1.0))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=xf)
        if bevel > 0.0:
            edges = list({e for v in res["verts"] for e in v.link_edges})
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)

    # Outer dark stone reveal frame (left, right, top arch bar, sill)
    frame_t = 0.09
    box_oriented(bm_frame, depth * 0.35, -(width * 0.5 + frame_t * 0.5), 0.0, frame_t, depth, height + 0.08, bevel=0.015)
    box_oriented(bm_frame, depth * 0.35, +(width * 0.5 + frame_t * 0.5), 0.0, frame_t, depth, height + 0.08, bevel=0.015)
    box_oriented(bm_frame, depth * 0.42, 0.0, +(height * 0.5 + 0.07), width + frame_t * 2.4, depth + 0.05, 0.14, bevel=0.02)
    box_oriented(bm_frame, depth * 0.42, 0.0, -(height * 0.5 + 0.06), width + frame_t * 2.4, depth + 0.06, 0.12, bevel=0.02)

    # Subtle warm gold sill & lintel lip
    box_oriented(bm_gold, depth * 0.55, 0.0, -(height * 0.5 + 0.10), width + frame_t * 2.8, depth + 0.08, 0.055)
    box_oriented(bm_gold, depth * 0.55, 0.0, +(height * 0.5 + 0.13), width + frame_t * 2.6, depth + 0.06, 0.050)

    # Recessed warm amber glowing slit core + arched crown piece
    box_oriented(bm_glow, 0.04, 0.0, -0.02, width, 0.08, height - 0.04)
    box_oriented(bm_glow, 0.04, 0.0, height * 0.5 - 0.08, width * 0.72, 0.08, 0.18)


def _add_torch_sconce(bm_iron, bm_glow, bm_gold, pos, normal_dir):
    """Wall-mounted iron torch sconce with warm amber flame."""
    nx, ny = normal_dir
    out = Vector((nx, ny, 0.0)).normalized()
    base = Vector(pos)
    # Wall bracket plate
    _add_cyl(bm_iron, (0, 0, 0), 0.10, 0.10, 0.06, segments=8,
             matrix=Matrix.Translation(base + out * 0.03) @ Euler((math.pi * 0.5, 0.0, math.atan2(ny, nx) - math.pi * 0.5)).to_matrix().to_4x4())
    # Angled torch shaft
    shaft_center = base + out * 0.22 + Vector((0, 0, 0.10))
    tilt = out * 0.42 + Vector((0, 0, 1.0))
    quat = Vector((0, 0, 1)).rotation_difference(tilt.normalized())
    _add_cyl(bm_iron, (0, 0, 0), 0.045, 0.065, 0.48, segments=8,
             matrix=Matrix.Translation(shaft_center) @ quat.to_matrix().to_4x4())
    # Gold cup ring
    cup_pos = shaft_center + tilt.normalized() * 0.24
    _add_cyl(bm_gold, (0, 0, 0), 0.095, 0.115, 0.08, segments=10,
             matrix=Matrix.Translation(cup_pos) @ quat.to_matrix().to_4x4())
    # Amber flame crystal
    flame_pos = cup_pos + Vector((0, 0, 0.17))
    _add_cyl(bm_glow, (0, 0, 0), 0.095, 0.015, 0.30, segments=8,
             matrix=Matrix.Translation(flame_pos))


def _build_cannon(col, idx, anchor_pos, target_pos, mat_iron, mat_wood, mat_gold, mat_obsidian_dark):
    """Builds a single dark-iron swivel roof cannon with stepped carriage & 3 raised gold bands."""
    ax, ay, az = anchor_pos
    pivot_z = az + 1.12
    pivot = Vector((ax, ay, pivot_z))
    target = Vector(target_pos)
    aim_vec = (target - pivot).normalized()

    # Horizontal yaw direction for swivel carriage
    yaw = math.atan2(aim_vec.y, aim_vec.x)
    rot_yaw = Matrix.Rotation(yaw, 4, "Z")

    bm_iron = bmesh.new()
    bm_wood = bmesh.new()
    bm_gold = bmesh.new()
    bm_bore = bmesh.new()

    # 1. Fixed circular iron swivel track ring seated strictly on az (Z = 20.2)
    _add_cyl(bm_iron, (ax, ay, az + 0.06), 1.06, 1.02, 0.12, segments=28)
    _add_cyl(bm_obsidian_dark if False else bm_bore, (ax, ay, az + 0.13), 0.86, 0.86, 0.04, segments=24)
    # Gold pivot pin ring at base center
    _add_cyl(bm_gold, (ax, ay, az + 0.155), 0.24, 0.24, 0.05, segments=18)

    # 2. Stepped wooden/iron swivel carriage (local frame: +X = forward toward portal, Z = up)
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

    # 4 heavy iron carriage wheels + gold axle hubs seated flush on swivel track top (z = 0.12)
    for wx in (-0.58, 0.58):
        for wy in (-0.56, 0.56):
            wheel_xf = (
                car_origin
                @ Matrix.Translation(Vector((wx, wy, 0.26)))
                @ Matrix.Rotation(math.pi * 0.5, 4, "X")
            )
            _add_cyl(bm_iron, (0, 0, 0), 0.18, 0.18, 0.14, segments=16, matrix=wheel_xf)
            _add_cyl(bm_gold, (0, 0, 0), 0.075, 0.075, 0.17, segments=12, matrix=wheel_xf)

    # 2 stepped dark-wood side cheek plates rising up to support trunnion pivot (z = 1.12)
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
        # Iron reinforcement strap across cheek front
        car_box(bm_iron, 0.28, ly + side * 0.09, 0.72, 0.10, 0.03, 0.62)
        car_box(bm_iron, -0.34, ly + side * 0.09, 0.64, 0.10, 0.03, 0.48)
        # Gold bolts/rivets along cheek plates
        for bx, bz in ((0.46, 0.49), (-0.48, 0.49), (0.28, 0.70), (-0.34, 0.70), (0.0, 1.05)):
            bolt_xf = (
                car_origin
                @ Matrix.Translation(Vector((bx, ly + side * 0.10, bz)))
                @ Matrix.Rotation(math.pi * 0.5, 4, "X")
            )
            _add_cyl(bm_gold, (0, 0, 0), 0.042, 0.042, 0.04, segments=10, matrix=bolt_xf)

    # Cross support transom beam beneath breech
    car_box(bm_wood, -0.45, 0.0, 0.54, 0.34, 0.80, 0.24, bevel=0.015)
    # Iron trunnion bracket caps directly under barrel trunnion pins
    for side in (-1.0, 1.0):
        car_box(bm_iron, 0.0, side * 0.46, 1.16, 0.28, 0.20, 0.10, bevel=0.01)

    # 3. Thick tapered dark-iron barrel aimed EXACTLY toward sky_portal!
    # Build along local +Z, then rotate local +Z -> aim_vec
    aim_quat = Vector((0.0, 0.0, 1.0)).rotation_difference(aim_vec)
    barrel_xf = Matrix.Translation(pivot) @ aim_quat.to_matrix().to_4x4()

    # Main tapered barrel body (2 smoothly joined frustums for authentic cast-iron curve)
    _add_cyl(bm_iron, (0, 0, -0.35), 0.50, 0.43, 1.60, segments=24, matrix=barrel_xf)
    _add_cyl(bm_iron, (0, 0, +1.15), 0.43, 0.35, 1.44, segments=24, matrix=barrel_xf)

    # Rounded rear breech cap & cascabel knob
    _add_sphere(bm_iron, (0, 0, -1.14), 0.49, u_seg=18, v_seg=10, matrix=barrel_xf)
    _add_cyl(bm_gold, (0, 0, -1.48), 0.18, 0.22, 0.12, segments=16, matrix=barrel_xf)
    _add_sphere(bm_iron, (0, 0, -1.62), 0.16, u_seg=14, v_seg=10, matrix=barrel_xf)

    # Side trunnion pins linking barrel to carriage cheeks
    trun_xf = barrel_xf @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    _add_cyl(bm_iron, (0, 0, 0), 0.115, 0.115, 1.18, segments=14, matrix=trun_xf)

    # EXACTLY 3 raised gold reinforcing bands spaced along the barrel
    gold_bands = [
        (-0.72, 0.545, 0.535, 0.16),  # Breech gold band
        (+0.18, 0.490, 0.478, 0.15),  # Mid gold band
        (+1.10, 0.432, 0.420, 0.14),  # Chase gold band
    ]
    for bz, r1, r2, bh in gold_bands:
        _add_cyl(bm_gold, (0, 0, bz), r1, r2, bh, segments=24, matrix=barrel_xf)

    # Flared muzzle ring (dark iron + subtle bevelled lip)
    _add_cyl(bm_iron, (0, 0, +1.92), 0.36, 0.50, 0.24, segments=24, matrix=barrel_xf)
    _add_cyl(bm_iron, (0, 0, +2.10), 0.50, 0.47, 0.16, segments=24, matrix=barrel_xf)
    # Recessed dark bore hole disk slightly inset inside muzzle face
    _add_cyl(bm_bore, (0, 0, +2.16), 0.25, 0.25, 0.08, segments=20, matrix=barrel_xf)

    tag = f"ObsidianFort_Cannon{idx + 1}"
    _make_mesh_obj(f"{tag}_Iron", bm_iron, mat_iron, col, smooth=True)
    _make_mesh_obj(f"{tag}_Wood", bm_wood, mat_wood, col, smooth=False)
    _make_mesh_obj(f"{tag}_Gold", bm_gold, mat_gold, col, smooth=True)
    _make_mesh_obj(f"{tag}_Bore", bm_bore, mat_obsidian_dark, col, smooth=True)


# ---------------------------------------------------------------------------
# MAIN BUILD FUNCTION
# ---------------------------------------------------------------------------
def build():
    col = get_or_create_collection("ObsidianFortress")

    cx, cy, fz = ANCHORS["obsidian_fortress"]["center"]
    portal_pos = ANCHORS["sky_portal"]["center"]

    # Materials
    mat_obs = make_mat("ObsidianFort_Stone", (0.11, 0.12, 0.155), roughness=0.40, metallic=0.22)
    mat_obs_dark = make_mat("ObsidianFort_Dark", (0.055, 0.060, 0.080), roughness=0.48, metallic=0.18)
    mat_obs_trim = make_mat("ObsidianFort_Trim", (0.18, 0.195, 0.24), roughness=0.36, metallic=0.26)
    mat_gold = make_mat("ObsidianFort_Gold", (0.96, 0.73, 0.17), roughness=0.24, metallic=0.92)
    mat_iron = make_mat("ObsidianFort_Iron", (0.14, 0.15, 0.185), roughness=0.33, metallic=0.86)
    mat_wood = make_mat("ObsidianFort_Wood", (0.23, 0.13, 0.07), roughness=0.72, metallic=0.05)
    mat_amber = make_mat(
        "ObsidianFort_AmberGlow",
        (1.0, 0.62, 0.14),
        roughness=0.20,
        metallic=0.0,
        emission_color=(1.0, 0.56, 0.09),
        emission_strength=6.5,
    )
    mat_gate_glow = make_mat(
        "ObsidianFort_GateGlow",
        (1.0, 0.48, 0.08),
        roughness=0.28,
        metallic=0.0,
        emission_color=(1.0, 0.46, 0.06),
        emission_strength=4.8,
    )

    bm_obs = bmesh.new()
    bm_dark = bmesh.new()
    bm_trim = bmesh.new()
    bm_gold = bmesh.new()
    bm_iron = bmesh.new()
    bm_amber = bmesh.new()
    bm_gate_glow = bmesh.new()

    # Keep dimensions (seated strictly on fz = 15.8; roof deck at fz + 4.4 = 20.2)
    W, D, H = 9.0, 6.2, 4.4
    roof_z = fz + H

    # 1. Stepped Foundation Plinth & Lower Gold Belt Course
    _add_box(bm_dark, (cx, cy, fz + 0.24), (W + 0.44, D + 0.44, 0.48), bevel=0.04)
    _add_box(bm_gold, (cx, cy, fz + 0.52), (W + 0.52, D + 0.52, 0.14), bevel=0.02)

    # 2. Main Keep Block (solid enclosing walls + roof floor at Z = 20.2)
    _add_box(bm_obs, (cx, cy, fz + H * 0.5), (W, D, H), bevel=0.04)
    # Recessed rooftop stone paving slab (flush top at roof_z = 20.2)
    _add_box(bm_dark, (cx, cy, roof_z - 0.05), (W - 0.72, D - 0.72, 0.12))

    # Mid-height & upper horizontal gold belt courses around main keep
    _add_box(bm_gold, (cx, cy, fz + 2.25), (W + 0.18, D + 0.18, 0.15), bevel=0.02)
    _add_box(bm_gold, (cx, cy, roof_z - 0.34), (W + 0.24, D + 0.24, 0.16), bevel=0.02)

    # Parapet overhang ledge running under crenellations
    parapet_lip_z = roof_z - 0.10
    _add_box(bm_trim, (cx, cy, parapet_lip_z), (W + 0.32, D + 0.32, 0.22), bevel=0.03)

    # Perimeter low parapet curb backing the merlons (sits flush on roof_z)
    par_t = 0.42
    par_h = 0.30
    _add_box(bm_obs, (cx, cy - D * 0.5 + par_t * 0.5, roof_z + par_h * 0.5), (W, par_t, par_h), bevel=0.02)
    _add_box(bm_obs, (cx, cy + D * 0.5 - par_t * 0.5, roof_z + par_h * 0.5), (W, par_t, par_h), bevel=0.02)
    _add_box(bm_obs, (cx - W * 0.5 + par_t * 0.5, cy, roof_z + par_h * 0.5), (par_t, D, par_h), bevel=0.02)
    _add_box(bm_obs, (cx + W * 0.5 - par_t * 0.5, cy, roof_z + par_h * 0.5), (par_t, D, par_h), bevel=0.02)

    # Stepped Merlons / Crenellations along Front (-Y) and Rear (+Y) curtain walls
    merlon_base_z = roof_z + par_h
    merlon_h = 0.46
    for sy in (-1.0, 1.0):
        wy = cy + sy * (D * 0.5 - par_t * 0.5)
        for i in range(7):
            mx = cx - 3.0 + i * 1.0
            _add_box(bm_obs, (mx, wy, merlon_base_z + merlon_h * 0.5), (0.62, par_t + 0.06, merlon_h), bevel=0.025)
            _add_box(bm_trim, (mx, wy, merlon_base_z + merlon_h + 0.055), (0.70, par_t + 0.14, 0.11), bevel=0.02)
            _add_box(bm_gold, (mx, wy + sy * (par_t * 0.5 + 0.04), merlon_base_z + merlon_h - 0.03), (0.58, 0.05, 0.055))

    # Stepped Merlons along Left (-X) and Right (+X) curtain walls (low profile so cannons clear cleanly!)
    for sx in (-1.0, 1.0):
        wx = cx + sx * (W * 0.5 - par_t * 0.5)
        for i in range(4):
            my = cy - 1.5 + i * 1.0
            _add_box(bm_obs, (wx, my, merlon_base_z + 0.21), (par_t + 0.06, 0.62, 0.42), bevel=0.025)
            _add_box(bm_trim, (wx, my, merlon_base_z + 0.47), (par_t + 0.14, 0.70, 0.10), bevel=0.02)

    # Vertical stone pilasters on front & rear walls for silhouette depth
    for px in (-2.9, -1.65, 1.65, 2.9):
        for sy in (-1.0, 1.0):
            _add_box(bm_dark, (cx + px, cy + sy * (D * 0.5 + 0.06), fz + 2.2), (0.34, 0.18, 4.1), bevel=0.02)

    # 3. 4 Stepped Corner Watchtowers projecting slightly outward
    tw_w = 2.15
    tw_h = 4.65
    tw_crown_z = fz + tw_h  # 20.45
    tw_top_z = tw_crown_z + 0.80  # 21.25
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            tx = cx + sx * (W * 0.5 - 0.15)
            ty = cy + sy * (D * 0.5 - 0.15)

            # Stepped lower battered plinth seated strictly on fz = 15.8
            _add_box(bm_dark, (tx, ty, fz + 0.42), (tw_w + 0.34, tw_w + 0.34, 0.84), bevel=0.04)
            _add_box(bm_gold, (tx, ty, fz + 0.88), (tw_w + 0.42, tw_w + 0.42, 0.16), bevel=0.02)

            # Main tower shaft
            _add_box(bm_obs, (tx, ty, fz + tw_h * 0.5), (tw_w, tw_w, tw_h), bevel=0.04)

            # Mid-height gold belt course
            _add_box(bm_gold, (tx, ty, fz + 2.85), (tw_w + 0.18, tw_w + 0.18, 0.16), bevel=0.02)

            # Vertical corner gold accent ribs on outer tower corners
            for rx in (-1.0, 1.0):
                for ry in (-1.0, 1.0):
                    if rx == sx or ry == sy:
                        _add_box(bm_gold, (tx + rx * (tw_w * 0.5 + 0.02), ty + ry * (tw_w * 0.5 + 0.02), fz + 2.65),
                                 (0.10, 0.10, 3.6))

            # Flared upper machicolation crown
            _add_box(bm_obs, (tx, ty, tw_crown_z + 0.40), (tw_w + 0.34, tw_w + 0.34, 0.80), bevel=0.03)
            _add_box(bm_gold, (tx, ty, tw_crown_z + 0.06), (tw_w + 0.42, tw_w + 0.42, 0.16), bevel=0.02)
            _add_box(bm_trim, (tx, ty, tw_top_z - 0.04), (tw_w + 0.44, tw_w + 0.44, 0.14), bevel=0.025)
            # Recessed dark tower roof floor
            _add_box(bm_dark, (tx, ty, tw_top_z - 0.18), (tw_w - 0.10, tw_w - 0.10, 0.18))

            # Tower Crenellations / Merlons around all 4 edges (corners + centered mid-merlon)
            cr = tw_w * 0.5 + 0.04
            mz = tw_top_z + 0.28
            for ox in (-cr, 0.0, cr):
                for oy in (-cr, 0.0, cr):
                    if abs(ox) < 0.01 and abs(oy) < 0.01:
                        continue
                    msx = 0.52 if abs(ox) > 0.1 else 0.56
                    msy = 0.52 if abs(oy) > 0.1 else 0.56
                    _add_box(bm_obs, (tx + ox, ty + oy, mz), (msx, msy, 0.54), bevel=0.025)
                    _add_box(bm_trim, (tx + ox, ty + oy, tw_top_z + 0.59), (msx + 0.08, msy + 0.08, 0.10), bevel=0.02)

            # Outward-facing glowing amber arrow slits on each tower (lower + upper turret levels)
            _add_arrow_slit(bm_dark, bm_amber, bm_gold,
                            (tx + sx * (tw_w * 0.5), ty, fz + 2.05), (sx, 0.0), width=0.26, height=0.88)
            _add_arrow_slit(bm_dark, bm_amber, bm_gold,
                            (tx, ty + sy * (tw_w * 0.5), fz + 2.05), (0.0, sy), width=0.26, height=0.88)
            _add_arrow_slit(bm_dark, bm_amber, bm_gold,
                            (tx + sx * (tw_w * 0.5), ty, fz + 3.68), (sx, 0.0), width=0.28, height=0.72)
            _add_arrow_slit(bm_dark, bm_amber, bm_gold,
                            (tx, ty + sy * (tw_w * 0.5), fz + 3.68), (0.0, sy), width=0.28, height=0.72)

    # 4. Front Arched Fortress Gate facing -Y with Iron Portcullis & Amber Torch Glow
    gy = cy - D * 0.5
    gate_w = 1.92
    gate_rect_h = 1.50
    gate_r = gate_w * 0.5

    # Gatehouse projecting frame piers (left, right, upper lintel wall)
    _add_box(bm_obs, (cx - 1.24, gy - 0.22, fz + 1.65), (0.58, 0.52, 3.30), bevel=0.03)
    _add_box(bm_obs, (cx + 1.24, gy - 0.22, fz + 1.65), (0.58, 0.52, 3.30), bevel=0.03)
    _add_box(bm_obs, (cx, gy - 0.22, fz + 2.98), (3.08, 0.54, 0.72), bevel=0.03)
    _add_box(bm_gold, (cx, gy - 0.26, fz + 3.38), (3.20, 0.60, 0.14), bevel=0.02)

    # Gate vertical gold trim strips
    for sx in (-1.0, 1.0):
        _add_box(bm_gold, (cx + sx * 1.00, gy - 0.44, fz + 0.80), (0.12, 0.12, 1.58), bevel=0.015)

    # Gold arched voussoirs framing the rounded gate top
    num_arch = 11
    arch_cz = fz + gate_rect_h
    for i in range(num_arch):
        ang = math.pi * (i + 0.5) / num_arch
        vx = cx + math.cos(ang) * (gate_r + 0.12)
        vz = arch_cz + math.sin(ang) * (gate_r + 0.12)
        xf = (
            Matrix.Translation(Vector((vx, gy - 0.42, vz)))
            @ Matrix.Rotation(ang - math.pi * 0.5, 4, "Y")
            @ Matrix.Diagonal((0.30, 0.22, 0.24, 1.0))
        )
        res = bmesh.ops.create_cube(bm_gold, size=1.0, matrix=xf)
        edges = list({e for v in res["verts"] for e in v.link_edges})
        bmesh.ops.bevel(bm_gold, geom=edges, offset=0.015, segments=1, affect="EDGES", clamp_overlap=True)

    # Dark inner recessed arch backing wall (deep inside doorway) + glowing amber interior portal glow
    _add_box(bm_gate_glow, (cx, gy - 0.04, fz + 0.90), (gate_w - 0.10, 0.10, 1.72))
    _add_cyl(bm_gate_glow, (0, 0, 0), gate_r - 0.06, gate_r - 0.06, 0.10, segments=20,
             matrix=Matrix.Translation(Vector((cx, gy - 0.04, arch_cz))) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))

    # Iron portcullis ribs (vertical spiked bars + horizontal crossbars recessed in front of warm glow)
    port_y = gy - 0.24
    for i in range(5):
        bx = cx - 0.72 + i * 0.36
        # Calculate arch ceiling height at bx
        dx = abs(bx - cx)
        top_h = arch_cz + math.sqrt(max(0.0, gate_r * gate_r - dx * dx)) - 0.04
        bot_z = fz + 0.28
        bar_len = top_h - bot_z
        _add_box(bm_iron, (bx, port_y, bot_z + bar_len * 0.5), (0.075, 0.075, bar_len))
        # Lower pointed iron spike tip
        _add_cyl(bm_iron, (0, 0, 0), 0.055, 0.01, 0.22, segments=6,
                 matrix=Matrix.Translation(Vector((bx, port_y, bot_z - 0.10))) @ Matrix.Rotation(math.pi, 4, "X"))
    for hz in (fz + 0.52, fz + 1.00, fz + 1.48, fz + 1.94):
        if hz <= arch_cz:
            hw = gate_w - 0.04
        else:
            dz = hz - arch_cz
            hw = 2.0 * math.sqrt(max(0.0, gate_r * gate_r - dz * dz)) - 0.04
        _add_box(bm_iron, (cx, port_y, hz), (hw, 0.09, 0.08))

    # Flanking gatehouse torch sconces with glowing amber flames
    _add_torch_sconce(bm_iron, bm_amber, bm_gold, (cx - 1.38, gy - 0.48, fz + 1.95), (0.0, -1.0))
    _add_torch_sconce(bm_iron, bm_amber, bm_gold, (cx + 1.38, gy - 0.48, fz + 1.95), (0.0, -1.0))

    # 5. Glowing Amber Arrow-Slit Windows on Curtain Walls
    # Front wall (-Y), flanking the gate
    for fx in (-2.28, +2.28):
        _add_arrow_slit(bm_dark, bm_amber, bm_gold, (cx + fx, gy, fz + 2.95), (0.0, -1.0), width=0.30, height=1.10)
    # Rear wall (+Y)
    for rx in (-2.4, -0.8, 0.8, 2.4):
        _add_arrow_slit(bm_dark, bm_amber, bm_gold, (cx + rx, cy + D * 0.5, fz + 2.85), (0.0, 1.0), width=0.30, height=1.12)
    # Left (-X) & Right (+X) side walls
    for sy_off in (-1.0, 1.0):
        _add_arrow_slit(bm_dark, bm_amber, bm_gold, (cx - W * 0.5, cy + sy_off, fz + 2.95), (-1.0, 0.0), width=0.28, height=1.08)
        _add_arrow_slit(bm_dark, bm_amber, bm_gold, (cx + W * 0.5, cy + sy_off, fz + 2.95), (1.0, 0.0), width=0.28, height=1.08)

    # Finalize Keep meshes
    _make_mesh_obj("ObsidianFort_Keep_Stone", bm_obs, mat_obs, col, smooth=False)
    _make_mesh_obj("ObsidianFort_Keep_Dark", bm_dark, mat_obs_dark, col, smooth=False)
    _make_mesh_obj("ObsidianFort_Keep_Trim", bm_trim, mat_obs_trim, col, smooth=False)
    _make_mesh_obj("ObsidianFort_Keep_Gold", bm_gold, mat_gold, col, smooth=False)
    _make_mesh_obj("ObsidianFort_Keep_Iron", bm_iron, mat_iron, col, smooth=False)
    _make_mesh_obj("ObsidianFort_ArrowSlits_Amber", bm_amber, mat_amber, col, smooth=False)
    _make_mesh_obj("ObsidianFort_Gate_Glow", bm_gate_glow, mat_gate_glow, col, smooth=False)

    # 6. EXACTLY 2 Large Dark-Iron Roof Cannons aimed cleanly at sky_portal
    _build_cannon(col, 0, CANNON_POSITIONS[0], portal_pos, mat_iron, mat_wood, mat_gold, mat_obs_dark)
    _build_cannon(col, 1, CANNON_POSITIONS[1], portal_pos, mat_iron, mat_wood, mat_gold, mat_obs_dark)

    return col


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = build()
    os.makedirs(GLB_DIR, exist_ok=True)
    out_path = os.path.join(GLB_DIR, "ObsidianFortress.glb")
    count = export_collection_glb("ObsidianFortress", out_path)
    print(f"[ObsidianFortress] Exported {count} mesh objects -> {out_path}")
