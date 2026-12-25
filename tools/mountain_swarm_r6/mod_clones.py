"""
Module 06: Clones — Chunky Articulated Roblox R6 Walking Squads (Round 5 Swarm)
Builds 36 stylized blocky Roblox R6 clones (height ~2.18) grouped into 7 strict
exit-side progression stages:
  1. Inside Cloning Bay dome (5 warm-gray clones stepping out from the 4 vats + Mega-Bay)
  2. Approach to T1 Green gate (4 warm-gray clones; ZERO green clones before T1!)
  3. Post-T1 -> T2 (5 vivid Emerald Green clones)
  4. Post-T2 -> T3 (6 vivid Cyan clones + shoulder pauldrons)
  5. Post-T3 -> T4 (6 deep Cobalt Blue clones + pauldrons + metallic trim)
  6. Post-T4 -> T5 (5 deep saturated Fiery Orange clones + pauldrons + metallic trim)
  7. Post-T5 -> Summit Astrolabe (5 radiant shiny Gold clones + pauldrons + metallic trim)

Every clone's lowest foot vertex is mathematically snapped flush to the deck Z
surface after stride rotation (zero sinking, zero floating, zero curb clipping).
Exports ONLY the `Clones` collection to `GLB_DIR/Clones.glb`.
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
    SPIRAL_PATH,
    get_or_create_collection,
    link_to_collection,
    make_mat,
    set_flat,
    export_collection_glb,
)


# ---------------------------------------------------------------------------
# MATERIALS (glossy stylized plastic/armor, metallic trim on T3-T5, emissive visor/core)
# ---------------------------------------------------------------------------

def _init_materials():
    """Creates per-tier armor, secondary limb, trim, and emissive visor/core materials."""
    tiers = {
        "gray": {
            "armor": (0.64, 0.62, 0.59),
            "limb": (0.48, 0.46, 0.44),
            "trim": (0.30, 0.30, 0.32),
            "emit": (0.20, 0.88, 1.00),
            "emit_str": 0.42,
            "rough": 0.28,
            "metal": 0.05,
            "trim_metal": 0.25,
            "pauldrons": False,
        },
        "green": {
            "armor": (0.06, 0.82, 0.26),
            "limb": (0.04, 0.58, 0.18),
            "trim": (0.14, 0.24, 0.16),
            "emit": (0.28, 1.00, 0.45),
            "emit_str": 0.40,
            "rough": 0.28,
            "metal": 0.08,
            "trim_metal": 0.25,
            "pauldrons": False,
        },
        "cyan": {
            "armor": (0.04, 0.80, 0.96),
            "limb": (0.03, 0.54, 0.72),
            "trim": (0.18, 0.24, 0.30),
            "emit": (0.38, 0.96, 1.00),
            "emit_str": 0.42,
            "rough": 0.26,
            "metal": 0.14,
            "trim_metal": 0.40,
            "pauldrons": True,
        },
        "blue": {
            "armor": (0.08, 0.32, 0.95),
            "limb": (0.05, 0.20, 0.68),
            "trim": (0.22, 0.26, 0.38),
            "emit": (0.36, 0.72, 1.00),
            "emit_str": 0.42,
            "rough": 0.26,
            "metal": 0.26,
            "trim_metal": 0.55,
            "pauldrons": True,
        },
        "orange": {
            "armor": (0.98, 0.34, 0.03),
            "limb": (0.76, 0.22, 0.02),
            "trim": (0.20, 0.14, 0.12),
            "emit": (1.00, 0.62, 0.14),
            "emit_str": 0.45,
            "rough": 0.26,
            "metal": 0.34,
            "trim_metal": 0.62,
            "pauldrons": True,
        },
        "gold": {
            "armor": (1.00, 0.76, 0.06),
            "limb": (0.86, 0.58, 0.04),
            "trim": (0.96, 0.90, 0.72),
            "emit": (1.00, 0.92, 0.40),
            "emit_str": 0.45,
            "rough": 0.22,
            "metal": 0.72,
            "trim_metal": 0.85,
            "pauldrons": True,
        },
    }

    mats = {}
    visor_dark = make_mat(
        "Clone_Visor_Dark",
        (0.06, 0.08, 0.11),
        roughness=0.14,
        metallic=0.35,
    )
    for key, spec in tiers.items():
        mats[key] = {
            "armor": make_mat(
                f"Clone_{key}_Armor",
                spec["armor"],
                roughness=spec["rough"],
                metallic=spec["metal"],
            ),
            "limb": make_mat(
                f"Clone_{key}_Limb",
                spec["limb"],
                roughness=spec["rough"] + 0.02,
                metallic=spec["metal"] * 0.85,
            ),
            "trim": make_mat(
                f"Clone_{key}_Trim",
                spec["trim"],
                roughness=0.30,
                metallic=spec["trim_metal"],
            ),
            "emit": make_mat(
                f"Clone_{key}_Glow",
                spec["emit"],
                roughness=0.18,
                metallic=0.05,
                emission_color=spec["emit"],
                emission_strength=spec["emit_str"],
            ),
            "visor_dark": visor_dark,
            "pauldrons": spec["pauldrons"],
        }
    return mats


# ---------------------------------------------------------------------------
# GEOMETRY HELPERS (single multi-material bmesh per clone, crisp bevels)
# ---------------------------------------------------------------------------

def _add_beveled_box(bm, size_xyz, mat_idx, local_mat, bevel_width=0.03, bevel_segs=1):
    """Appends a beveled box transformed by local_mat into bm with given material_index."""
    sx, sy, sz = size_xyz
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
    if bevel_width > 0.0:
        bmesh.ops.bevel(
            tmp,
            geom=list(tmp.edges),
            offset=bevel_width,
            segments=bevel_segs,
            affect="EDGES",
            clamp_overlap=True,
        )
    bmesh.ops.transform(tmp, matrix=local_mat, verts=tmp.verts)
    for f in tmp.faces:
        f.material_index = mat_idx

    # Copy into target bmesh
    vert_map = {}
    for v in tmp.verts:
        vert_map[v.index] = bm.verts.new(v.co)
    for f in tmp.faces:
        nf = bm.faces.new([vert_map[v.index] for v in f.verts])
        nf.material_index = mat_idx
    tmp.free()


def _pivot_swing_matrix(pivot_xyz, swing_rad, offset_from_pivot):
    """
    Rotates a limb around a horizontal X-axis pivot (natural forward/backward stride).
    Local forward direction is -Y; positive swing_rad rotates bottom toward -Y (forward).
    """
    px, py, pz = pivot_xyz
    ox, oy, oz = offset_from_pivot
    return (
        Matrix.Translation((px, py, pz))
        @ Matrix.Rotation(-swing_rad, 4, "X")
        @ Matrix.Translation((ox, oy, oz))
    )


def _build_r6_clone(name, pos_xyz, yaw_rad, stride_phase, tier_key, tier_mats, col, scale=1.0):
    """
    Builds a chunky authentic Roblox R6 clone facing local -Y (rotated by yaw_rad around Z).
    Material slots: 0=armor, 1=limb, 2=trim, 3=emit, 4=visor_dark.
    Height ≈ 2.18 (at scale=1.0), lowest vertex snapped strictly to pos_xyz[2].
    """
    bm = bmesh.new()

    # Natural walking swing angles (radians)
    leg_swing = math.radians(22.0) * math.sin(stride_phase)
    arm_swing = math.radians(24.0) * math.sin(stride_phase)
    torso_yaw = math.radians(3.5) * math.sin(stride_phase)
    head_pitch = math.radians(2.0) * math.cos(stride_phase * 2.0)

    # Subtle forward lean for energetic march
    body_lean = Matrix.Rotation(math.radians(3.0), 4, "X")

    # 1. Legs: 0.42 x 0.48 x 0.88 (chunky wide Roblox R6 legs)
    hip_z = 0.84
    _add_beveled_box(
        bm,
        (0.42, 0.48, 0.88),
        mat_idx=1,
        local_mat=_pivot_swing_matrix((-0.25, 0.0, hip_z), leg_swing, (0.0, 0.0, -0.40)),
        bevel_width=0.035,
    )
    _add_beveled_box(
        bm,
        (0.42, 0.48, 0.88),
        mat_idx=1,
        local_mat=_pivot_swing_matrix((0.25, 0.0, hip_z), -leg_swing, (0.0, 0.0, -0.40)),
        bevel_width=0.035,
    )

    # Subtle chunky boot cuffs on both legs for crisp ground contact silhouette
    _add_beveled_box(
        bm,
        (0.45, 0.52, 0.22),
        mat_idx=2,
        local_mat=_pivot_swing_matrix((-0.25, 0.0, hip_z), leg_swing, (0.0, -0.02, -0.73)),
        bevel_width=0.025,
    )
    _add_beveled_box(
        bm,
        (0.45, 0.52, 0.22),
        mat_idx=2,
        local_mat=_pivot_swing_matrix((0.25, 0.0, hip_z), -leg_swing, (0.0, -0.02, -0.73)),
        bevel_width=0.025,
    )

    # 2. Torso: 0.96 x 0.56 x 0.96 (wide sturdy armored torso with bevel)
    torso_mat = Matrix.Translation((0.0, 0.0, 1.24)) @ Matrix.Rotation(torso_yaw, 4, "Z") @ body_lean
    _add_beveled_box(bm, (0.96, 0.56, 0.96), mat_idx=0, local_mat=torso_mat, bevel_width=0.05, bevel_segs=2)

    # Belt / waist trim band
    _add_beveled_box(
        bm,
        (1.00, 0.60, 0.14),
        mat_idx=2,
        local_mat=torso_mat @ Matrix.Translation((0.0, 0.0, -0.36)),
        bevel_width=0.02,
    )

    # Chest core emblem (facing local -Y)
    _add_beveled_box(
        bm,
        (0.42, 0.08, 0.30),
        mat_idx=2,
        local_mat=torso_mat @ Matrix.Translation((0.0, -0.27, 0.10)),
        bevel_width=0.02,
    )
    _add_beveled_box(
        bm,
        (0.30, 0.07, 0.19),
        mat_idx=3,
        local_mat=torso_mat @ Matrix.Translation((0.0, -0.30, 0.10)),
        bevel_width=0.015,
    )

    # Compact backpack / power pack on rear (+Y) for silhouette richness from all angles
    _add_beveled_box(
        bm,
        (0.54, 0.18, 0.56),
        mat_idx=2,
        local_mat=torso_mat @ Matrix.Translation((0.0, 0.32, 0.04)),
        bevel_width=0.03,
    )

    # 3. Arms: 0.38 x 0.44 x 0.88 swinging opposite to legs
    sh_z = 1.60
    left_arm_mat = Matrix.Rotation(torso_yaw, 4, "Z") @ _pivot_swing_matrix((-0.69, 0.0, sh_z), -arm_swing, (0.0, 0.0, -0.36))
    right_arm_mat = Matrix.Rotation(torso_yaw, 4, "Z") @ _pivot_swing_matrix((0.69, 0.0, sh_z), arm_swing, (0.0, 0.0, -0.36))
    _add_beveled_box(bm, (0.38, 0.44, 0.88), mat_idx=1, local_mat=left_arm_mat, bevel_width=0.035)
    _add_beveled_box(bm, (0.38, 0.44, 0.88), mat_idx=1, local_mat=right_arm_mat, bevel_width=0.035)

    # T2+ Shoulder Pauldrons (chunky armor plates over shoulders!)
    if tier_mats["pauldrons"]:
        pauldron_size = (0.48, 0.58, 0.28) if tier_key in ("cyan", "blue") else (0.52, 0.62, 0.32)
        for sgn, arm_mat in ((-1.0, left_arm_mat), (1.0, right_arm_mat)):
            p_mat = (
                arm_mat
                @ Matrix.Translation((sgn * 0.03, 0.0, 0.36))
                @ Matrix.Rotation(sgn * math.radians(-10.0), 4, "Y")
            )
            _add_beveled_box(bm, pauldron_size, mat_idx=0, local_mat=p_mat, bevel_width=0.045, bevel_segs=2)
            # Subtle trim ridge on pauldron
            _add_beveled_box(
                bm,
                (pauldron_size[0] + 0.04, pauldron_size[1] * 0.45, 0.09),
                mat_idx=2,
                local_mat=p_mat @ Matrix.Translation((0.0, 0.0, pauldron_size[2] * 0.42)),
                bevel_width=0.015,
            )

    # T4 & T5 chest shoulder collar trim
    if tier_key in ("orange", "gold"):
        _add_beveled_box(
            bm,
            (0.84, 0.52, 0.12),
            mat_idx=2,
            local_mat=torso_mat @ Matrix.Translation((0.0, 0.0, 0.46)),
            bevel_width=0.025,
        )

    # 4. Head: 0.58 x 0.58 x 0.58 rounded cube with dark glowing visor facing local -Y
    head_mat = (
        Matrix.Translation((0.0, -0.02, 1.94))
        @ Matrix.Rotation(torso_yaw * 0.6, 4, "Z")
        @ Matrix.Rotation(head_pitch, 4, "X")
    )
    _add_beveled_box(bm, (0.58, 0.58, 0.58), mat_idx=0, local_mat=head_mat, bevel_width=0.085, bevel_segs=2)

    # Dark visor housing bezel
    _add_beveled_box(
        bm,
        (0.48, 0.09, 0.16),
        mat_idx=4,
        local_mat=head_mat @ Matrix.Translation((0.0, -0.265, 0.04)),
        bevel_width=0.02,
    )
    # Sleek glowing visor strip
    _add_beveled_box(
        bm,
        (0.40, 0.05, 0.085),
        mat_idx=3,
        local_mat=head_mat @ Matrix.Translation((0.0, -0.30, 0.04)),
        bevel_width=0.012,
    )

    # Gold crown/crest accent for T5 Gold elite clones
    if tier_key == "gold":
        _add_beveled_box(
            bm,
            (0.14, 0.44, 0.15),
            mat_idx=2,
            local_mat=head_mat @ Matrix.Translation((0.0, 0.02, 0.31)),
            bevel_width=0.025,
        )

    # Scale if requested (keeps feet at z=0 after grounding)
    if scale != 1.0:
        bmesh.ops.scale(bm, vec=(scale, scale, scale), verts=bm.verts)

    # Rotate by yaw around Z so local -Y points along travel direction
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(yaw_rad, 3, "Z"))

    # Snap lowest foot vertex strictly flush to local z = 0.0 BEFORE translating to pos_xyz
    min_z = min(v.co.z for v in bm.verts)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(pos_xyz[0], pos_xyz[1], pos_xyz[2] - min_z))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(tier_mats["armor"])
    obj.data.materials.append(tier_mats["limb"])
    obj.data.materials.append(tier_mats["trim"])
    obj.data.materials.append(tier_mats["emit"])
    obj.data.materials.append(tier_mats["visor_dark"])

    link_to_collection(obj, col)
    set_flat(obj)
    return obj


# ---------------------------------------------------------------------------
# PATH INTERPOLATION (strictly aligned with SPIRAL_PATH deck Z)
# ---------------------------------------------------------------------------

def _yaw_from_dir(dx, dy):
    """Returns Z-rotation yaw aligning local -Y forward vector to (dx, dy)."""
    return math.atan2(dx, -dy)


def _sample_spiral_path(t):
    """
    Smoothly linearly interpolates position (x, y, z) and forward unit tangent (fx, fy)
    along SPIRAL_PATH for continuous segment index t in [0, len(SPIRAL_PATH)-1].
    """
    n = len(SPIRAL_PATH)
    t_clamped = max(0.0, min(float(n - 1), float(t)))
    idx = min(int(math.floor(t_clamped)), n - 2)
    frac = t_clamped - idx

    p0 = SPIRAL_PATH[idx]
    p1 = SPIRAL_PATH[idx + 1]
    x = p0[0] + (p1[0] - p0[0]) * frac
    y = p0[1] + (p1[1] - p0[1]) * frac
    z = p0[2] + (p1[2] - p0[2]) * frac

    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return (x, y, z), (0.0, -1.0)
    return (x, y, z), (dx / length, dy / length)


def _place_squad_on_path(prefix, tier_key, t_values, lateral_offsets, phase_base, mats, col):
    objs = []
    for i, t in enumerate(t_values):
        (x, y, z), (fx, fy) = _sample_spiral_path(t)
        lat = lateral_offsets[i] if i < len(lateral_offsets) else 0.0
        # Left perpendicular in XY plane: (-fy, fx)
        px = x - fy * lat
        py = y + fx * lat
        yaw = _yaw_from_dir(fx, fy)
        phase = phase_base + i * 1.15
        obj = _build_r6_clone(
            f"{prefix}_{i + 1:02d}",
            (px, py, z),
            yaw,
            phase,
            tier_key,
            mats[tier_key],
            col,
            scale=1.0,
        )
        objs.append(obj)
    return objs


# ---------------------------------------------------------------------------
# PUBLIC ENTRY POINT
# ---------------------------------------------------------------------------

def build():
    """Builds the standalone Clones collection with 36 R6 clones across 7 stages."""
    col = get_or_create_collection("Clones")
    mats = _init_materials()

    # 1. Inside Cloning Bay dome (5 warm-gray clones) — stepping forward/leftward
    #    from directly in front of the 4 flanking cyan vats + 1 central Mega-Bay (Z = 0.0)
    bay_spawns = [
        # (name, (x, y, z), target_xy, phase)
        ("Clone_Bay_VatLOut", (-3.55, -14.20, 0.0), (-5.00, -15.50), 0.4),
        ("Clone_Bay_VatLIn",  (-1.85, -13.05, 0.0), (-3.80, -14.80), 1.6),
        ("Clone_Bay_Mega",    (0.00,  -13.25, 0.0), (-1.40, -15.20), 2.8),
        ("Clone_Bay_VatRIn",  (1.85,  -13.10, 0.0), (-0.40, -15.10), 4.0),
        ("Clone_Bay_VatROut", (3.55,  -14.35, 0.0), (1.10,  -15.65), 5.2),
    ]
    for name, pos, (tx, ty), phase in bay_spawns:
        yaw = _yaw_from_dir(tx - pos[0], ty - pos[1])
        _build_r6_clone(name, pos, yaw, phase, "gray", mats["gray"], col, scale=1.0)

    # 2. Approach to T1 Green (4 warm-gray clones, strictly BEFORE T1 at index 2.0)
    _place_squad_on_path(
        "Clone_PreT1_Gray",
        "gray",
        t_values=[0.08, 0.56, 1.05, 1.56],
        lateral_offsets=[-0.22, 0.22, -0.20, 0.18],
        phase_base=0.6,
        mats=mats,
        col=col,
    )

    # 3. Post-T1 -> T2 (5 vivid Emerald Green clones, strictly AFTER T1 at index 2.0)
    _place_squad_on_path(
        "Clone_T1_Green",
        "green",
        t_values=[2.32, 2.92, 3.52, 4.10, 4.64],
        lateral_offsets=[0.18, -0.20, 0.20, -0.18, 0.16],
        phase_base=1.1,
        mats=mats,
        col=col,
    )

    # 4. Post-T2 -> T3 (6 vivid Cyan clones, strictly AFTER T2 at index 5.0)
    _place_squad_on_path(
        "Clone_T2_Cyan",
        "cyan",
        t_values=[5.28, 5.92, 6.56, 7.22, 7.88, 8.54],
        lateral_offsets=[-0.20, 0.22, -0.22, 0.20, -0.18, 0.18],
        phase_base=2.0,
        mats=mats,
        col=col,
    )

    # 5. Post-T3 -> T4 (6 deep Cobalt Blue clones, strictly AFTER T3 at index 9.0)
    _place_squad_on_path(
        "Clone_T3_Blue",
        "blue",
        t_values=[9.30, 9.95, 10.60, 11.25, 11.90, 12.56],
        lateral_offsets=[0.20, -0.22, 0.22, -0.20, 0.18, -0.16],
        phase_base=0.3,
        mats=mats,
        col=col,
    )

    # 6. Post-T4 -> T5 (5 deep saturated Fiery Orange clones, strictly AFTER T4 at index 13.0)
    _place_squad_on_path(
        "Clone_T4_Orange",
        "orange",
        t_values=[13.34, 13.94, 14.52, 15.10, 15.66],
        lateral_offsets=[-0.18, 0.20, -0.20, 0.18, -0.14],
        phase_base=1.7,
        mats=mats,
        col=col,
    )

    # 7. Post-T5 -> Summit Astrolabe (5 radiant shiny Gold clones marching to golden dais)
    _place_squad_on_path(
        "Clone_T5_Gold",
        "gold",
        t_values=[16.30, 16.70, 17.10, 17.48, 17.86],
        lateral_offsets=[0.20, -0.22, 0.18, -0.18, 0.00],
        phase_base=0.9,
        mats=mats,
        col=col,
    )

    return col


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = build()
    os.makedirs(GLB_DIR, exist_ok=True)
    out_path = os.path.join(GLB_DIR, "Clones.glb")
    exported = export_collection_glb("Clones", out_path)
    print(f"[Clones] Exported {exported} mesh objects -> {out_path}")
