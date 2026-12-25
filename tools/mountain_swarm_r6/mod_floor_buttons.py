"""
Swarm Builder #4: FloorUpgradeButtons (Standalone Hero Asset Collection)
Builds ALL 28 classic raised Roblox Tycoon floor upgrade buttons from layout_spec.FLOOR_BUTTONS.

Each button is a chunky, production-grade Roblox tycoon floor pressure pad:
  1. Chamfered dark-slate metallic circular outer base (radius, height=0.20, z: floor_z-0.04 -> floor_z+0.16)
  2. Crisp thin bright-white glowing accent collar ring (around radius*0.80, z: floor_z+0.16)
  3. SOLID raised beveled glowing neon inner pressure disc (radius*0.72, height=0.18, proud top at floor_z+0.30)
  4. 4 subtle thin metallic corner rivets/notches around the outer base rim
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from layout_spec import (
    BUTTON_COLORS,
    FLOOR_BUTTONS,
    GLB_DIR,
    get_or_create_collection,
    link_to_collection,
    make_mat,
    set_smooth,
)

COLLECTION_NAME = "FloorUpgradeButtons"
RING_SEGMENTS = 36

# Reverse lookup so materials get clean semantic names when rgb comes from BUTTON_COLORS
_RGB_TO_NAME = {tuple(round(c, 3) for c in v): k for k, v in BUTTON_COLORS.items()}


def _build_revolved_profile(bm, profile, segments, mat_index, close_bottom=False, close_top=False):
    """Revolves a list of (radius, z) points around local Z axis with clean outward normals."""
    rings = []
    for r, z in profile:
        ring = []
        for i in range(segments):
            ang = (2.0 * math.pi * i) / segments
            v = bm.verts.new((r * math.cos(ang), r * math.sin(ang), z))
            ring.append(v)
        rings.append(ring)

    # Connect adjacent rings
    n_rings = len(rings)
    for k in range(n_rings - 1):
        r0 = rings[k]
        r1 = rings[k + 1]
        for i in range(segments):
            ni = (i + 1) % segments
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.material_index = mat_index
            f.smooth = True

    if close_bottom:
        c_bot = bm.verts.new((0.0, 0.0, profile[0][1]))
        r0 = rings[0]
        for i in range(segments):
            ni = (i + 1) % segments
            f = bm.faces.new((r0[ni], r0[i], c_bot))
            f.material_index = mat_index
            f.smooth = False

    if close_top:
        c_top = bm.verts.new((0.0, 0.0, profile[-1][1]))
        rl = rings[-1]
        for i in range(segments):
            ni = (i + 1) % segments
            f = bm.faces.new((rl[i], rl[ni], c_top))
            f.material_index = mat_index
            f.smooth = False


def _build_closed_ring_profile(bm, profile, segments, mat_index):
    """Revolves a closed cross-section loop of (radius, z) points around local Z axis."""
    rings = []
    for r, z in profile:
        ring = []
        for i in range(segments):
            ang = (2.0 * math.pi * i) / segments
            v = bm.verts.new((r * math.cos(ang), r * math.sin(ang), z))
            ring.append(v)
        rings.append(ring)

    n_rings = len(rings)
    for k in range(n_rings):
        r0 = rings[k]
        r1 = rings[(k + 1) % n_rings]
        for i in range(segments):
            ni = (i + 1) % segments
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.material_index = mat_index
            f.smooth = True


def _add_rim_rivet(bm, angle, r_center, radial_len, tang_w, z_bot, z_top, mat_index):
    """Adds a single thin beveled metallic corner rivet/tick on the outer rim."""
    hl = radial_len * 0.5
    hw = tang_w * 0.5
    taper = 0.78  # slight top chamfer

    # Local box corners (x along radial, y along tangent)
    bot_local = [
        Vector((-hl, -hw, z_bot)),
        Vector(( hl, -hw, z_bot)),
        Vector(( hl,  hw, z_bot)),
        Vector((-hl,  hw, z_bot)),
    ]
    top_local = [
        Vector((-hl * taper, -hw * taper, z_top)),
        Vector(( hl * taper, -hw * taper, z_top)),
        Vector(( hl * taper,  hw * taper, z_top)),
        Vector((-hl * taper,  hw * taper, z_top)),
    ]

    rot = Matrix.Rotation(angle, 4, "Z")
    offset = Vector((r_center * math.cos(angle), r_center * math.sin(angle), 0.0))

    vb = [bm.verts.new(offset + (rot @ p)) for p in bot_local]
    vt = [bm.verts.new(offset + (rot @ p)) for p in top_local]

    # Top face
    f_top = bm.faces.new((vt[0], vt[1], vt[2], vt[3]))
    f_top.material_index = mat_index
    f_top.smooth = False
    # Bottom face
    f_bot = bm.faces.new((vb[3], vb[2], vb[1], vb[0]))
    f_bot.material_index = mat_index
    f_bot.smooth = False
    # Side faces
    for i in range(4):
        ni = (i + 1) % 4
        f_side = bm.faces.new((vb[i], vb[ni], vt[ni], vt[i]))
        f_side.material_index = mat_index
        f_side.smooth = False


def _get_button_materials(rgb):
    """Creates/retrieves the 4 calibrated materials for a button of the given RGB color."""
    mat_base = make_mat(
        "Mat_Btn_Base_DarkSlate",
        base_color=(0.075, 0.088, 0.110),
        roughness=0.35,
        metallic=0.65,
    )
    mat_collar = make_mat(
        "Mat_Btn_Collar_White",
        base_color=(0.96, 0.98, 1.00),
        roughness=0.20,
        metallic=0.10,
        emission_color=(0.92, 0.96, 1.00),
        emission_strength=1.6,
    )
    color_key = _RGB_TO_NAME.get(
        tuple(round(c, 3) for c in rgb[:3]),
        f"{int(rgb[0]*255):02X}{int(rgb[1]*255):02X}{int(rgb[2]*255):02X}",
    )
    mat_neon = make_mat(
        f"Mat_Btn_Neon_{color_key}",
        base_color=rgb[:3],
        roughness=0.22,
        metallic=0.05,
        emission_color=rgb[:3],
        emission_strength=1.9,
    )
    mat_rivet = make_mat(
        "Mat_Btn_Rivet_Steel",
        base_color=(0.40, 0.44, 0.50),
        roughness=0.28,
        metallic=0.88,
    )
    return mat_base, mat_collar, mat_neon, mat_rivet


def create_tycoon_button(name, x, y, floor_z, rgb, radius):
    """
    Creates a single hero-grade raised Roblox Tycoon floor upgrade button at (x, y, floor_z).
    Origin is placed strictly at (x, y, floor_z) with bottom skirt embedded to floor_z - 0.04.
    """
    bm = bmesh.new()

    # 1. Chamfered dark-slate metallic circular outer base (mat_index = 0)
    #    Bottom: -0.04 (flush/embedded into deck), Top: +0.16 (total height = 0.20)
    base_profile = [
        (radius * 1.000, -0.040),
        (radius * 1.000,  0.095),
        (radius * 0.975,  0.130),
        (radius * 0.935,  0.155),
        (radius * 0.895,  0.160),
        (radius * 0.715,  0.160),
    ]
    _build_revolved_profile(
        bm, base_profile, RING_SEGMENTS, mat_index=0, close_bottom=True, close_top=True
    )

    # 2. Crisp thin bright-white glowing accent collar ring (mat_index = 1)
    #    Centered around radius*0.77..0.82 (outer near radius*0.815), seated at z = +0.16
    collar_profile = [
        (radius * 0.725, 0.155),
        (radius * 0.815, 0.155),
        (radius * 0.815, 0.185),
        (radius * 0.800, 0.202),
        (radius * 0.742, 0.202),
        (radius * 0.725, 0.185),
    ]
    _build_closed_ring_profile(bm, collar_profile, RING_SEGMENTS, mat_index=1)

    # 3. SOLID raised beveled glowing neon inner pressure disc (mat_index = 2)
    #    NOT a hollow torus! Solid capped cylinder: radius*0.72, height=0.18 (+0.12 -> +0.30 proud top)
    disc_profile = [
        (radius * 0.720, 0.120),
        (radius * 0.720, 0.245),
        (radius * 0.706, 0.272),
        (radius * 0.676, 0.292),
        (radius * 0.635, 0.300),
    ]
    _build_revolved_profile(
        bm, disc_profile, RING_SEGMENTS, mat_index=2, close_bottom=True, close_top=True
    )

    # 4. Four subtle thin metallic corner rivets/notches around the outer base rim (mat_index = 3)
    for i in range(4):
        ang = math.radians(45.0 + 90.0 * i)
        _add_rim_rivet(
            bm,
            angle=ang,
            r_center=radius * 0.895,
            radial_len=radius * 0.085,
            tang_w=radius * 0.055,
            z_bot=0.145,
            z_top=0.178,
            mat_index=3,
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(f"Mesh_{name}")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = (x, y, floor_z)

    for mat in _get_button_materials(rgb):
        obj.data.materials.append(mat)

    mesh.update()
    return obj


def build():
    """Creates ONLY the FloorUpgradeButtons collection with all 28 buttons from FLOOR_BUTTONS."""
    col = get_or_create_collection(COLLECTION_NAME)
    created = []
    for btn_name, x, y, floor_z, color_key, radius in FLOOR_BUTTONS:
        if isinstance(color_key, str):
            rgb = BUTTON_COLORS[color_key]
        else:
            rgb = color_key
        obj = create_tycoon_button(f"Btn_{btn_name}", x, y, floor_z, rgb, radius)
        link_to_collection(obj, col)
        created.append(obj)
    return created


if __name__ == "__main__":
    from layout_spec import export_collection_glb

    bpy.ops.wm.read_factory_settings(use_empty=True)
    buttons = build()

    # Exact verification against FLOOR_BUTTONS
    assert len(buttons) == 28, f"Expected 28 buttons, got {len(buttons)}"
    for obj, (btn_name, x, y, floor_z, color_key, radius) in zip(buttons, FLOOR_BUTTONS):
        lx, ly, lz = obj.location
        assert abs(lx - x) < 1e-6 and abs(ly - y) < 1e-6 and abs(lz - floor_z) < 1e-6, (
            f"Mismatch on {btn_name}: got {(lx, ly, lz)} vs expected {(x, y, floor_z)}"
        )

    os.makedirs(GLB_DIR, exist_ok=True)
    out_glb = os.path.join(GLB_DIR, f"{COLLECTION_NAME}.glb")
    exported_count = export_collection_glb(COLLECTION_NAME, out_glb)
    file_size = os.path.getsize(out_glb) if os.path.exists(out_glb) else 0
    print(f"[mod_floor_buttons] Built {len(buttons)} buttons | Exported {exported_count} objects -> {out_glb} ({file_size:,} bytes)")
