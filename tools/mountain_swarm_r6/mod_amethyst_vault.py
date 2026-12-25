"""
Swarm Builder #7 — AmethystVault (Standalone Hero Cave & Vault Building)
Roblox Clone Tycoon Carved Floating Mountain Hub (Round 5).

Creates ONLY the `AmethystVault` collection centered at ANCHORS["amethyst_vault"] = (-20.0, -8.0, 2.0).
Features:
  - Flat stone cave apron floor at Z = 2.0 extending smoothly forward to Y = -12.2
    (clear walkable space for Vault_Unlock, Vault_Collect, and Vault_Drill floor buttons).
  - Massive Circular Steel Bank Vault Door at (-18.6, -5.8, 3.8) facing -Y toward hero camera:
    thick chamfered steel bulkhead ring, heavy bolted door, subtle glowing brass/gold rim,
    6-spoke central locking wheel, locking lugs, and thick double side hinges.
  - Rich glowing hexagonal amethyst purple, violet, and cyan-emerald crystal clusters
    (Emission Strength = 1.6), ALL firmly anchored into the cave floor & walls (zero floating shards).
  - Faceted gleaming golden coin mound & stacked gold bars beside the vault door.
  - Secondary round dark-iron tunnel entrance arch on left cave wall with warm mining lantern.
  - Small dark-iron minecart on short timber rails + slatted wooden crate + timber sign board.
  - 2 articulated chunky R6 worker figures in yellow hard hats & dark work vests standing on Z = 2.0.
"""
import os
import sys
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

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

COL_NAME = "AmethystVault"
FLOOR_Z = ANCHORS["amethyst_vault"]["floor_z"]  # 2.0
VAULT_CENTER = Vector(ANCHORS["amethyst_vault"]["center"])  # (-20.0, -8.0, 2.0)
DOOR_CENTER = Vector((-18.6, -5.8, 3.8))


# ---------------------------------------------------------------------------
# MATERIALS
# ---------------------------------------------------------------------------
def build_materials():
    return {
        "stone_floor": make_mat("AV_StoneFloor", (0.31, 0.30, 0.33), roughness=0.78, metallic=0.05),
        "stone_flag":  make_mat("AV_StoneFlag",  (0.37, 0.35, 0.38), roughness=0.74, metallic=0.06),
        "stone_dark":  make_mat("AV_StoneDark",  (0.20, 0.19, 0.22), roughness=0.88, metallic=0.04),
        "rock_wall":   make_mat("AV_RockWall",   (0.29, 0.25, 0.23), roughness=0.86, metallic=0.03),
        "rock_warm":   make_mat("AV_RockWarm",   (0.36, 0.30, 0.26), roughness=0.84, metallic=0.02),
        "rock_deep":   make_mat("AV_RockDeep",   (0.06, 0.05, 0.07), roughness=0.95, metallic=0.0),
        "steel_main":  make_mat("AV_SteelMain",  (0.34, 0.37, 0.42), roughness=0.34, metallic=0.88),
        "steel_dark":  make_mat("AV_SteelDark",  (0.18, 0.20, 0.24), roughness=0.40, metallic=0.86),
        "steel_light": make_mat("AV_SteelLight", (0.50, 0.54, 0.60), roughness=0.28, metallic=0.92),
        "iron_dark":   make_mat("AV_IronDark",   (0.14, 0.14, 0.16), roughness=0.52, metallic=0.78),
        "brass_rim":   make_mat(
            "AV_BrassRim", (0.90, 0.68, 0.22), roughness=0.26, metallic=0.90,
            emission_color=(1.00, 0.78, 0.25), emission_strength=0.55,
        ),
        "gold_bright": make_mat(
            "AV_GoldBright", (1.00, 0.78, 0.14), roughness=0.20, metallic=0.96,
            emission_color=(1.00, 0.72, 0.12), emission_strength=0.22,
        ),
        "gold_bar":    make_mat(
            "AV_GoldBar", (0.96, 0.72, 0.12), roughness=0.22, metallic=0.95,
            emission_color=(1.00, 0.74, 0.14), emission_strength=0.18,
        ),
        "amethyst":    make_mat(
            "AV_Amethyst", (0.64, 0.18, 0.96), roughness=0.14, metallic=0.12,
            emission_color=(0.72, 0.20, 1.00), emission_strength=1.6,
        ),
        "violet":      make_mat(
            "AV_Violet", (0.45, 0.14, 0.88), roughness=0.16, metallic=0.10,
            emission_color=(0.56, 0.22, 1.00), emission_strength=1.6,
        ),
        "emerald":     make_mat(
            "AV_Emerald", (0.06, 0.90, 0.68), roughness=0.14, metallic=0.10,
            emission_color=(0.08, 0.96, 0.76), emission_strength=1.6,
        ),
        "wood_main":   make_mat("AV_WoodMain",   (0.42, 0.26, 0.14), roughness=0.80, metallic=0.0),
        "wood_dark":   make_mat("AV_WoodDark",   (0.26, 0.16, 0.09), roughness=0.84, metallic=0.0),
        "wood_sign":   make_mat("AV_WoodSign",   (0.54, 0.36, 0.19), roughness=0.76, metallic=0.0),
        "lantern_glow": make_mat(
            "AV_LanternGlow", (1.00, 0.78, 0.28), roughness=0.25, metallic=0.0,
            emission_color=(1.00, 0.74, 0.20), emission_strength=2.2,
        ),
        "led_cyan": make_mat(
            "AV_LedCyan", (0.12, 0.92, 1.00), roughness=0.20, metallic=0.0,
            emission_color=(0.12, 0.92, 1.00), emission_strength=1.8,
        ),
        # R6 Worker materials
        "skin":        make_mat("AV_WorkerSkin", (0.94, 0.76, 0.58), roughness=0.58, metallic=0.0),
        "hardhat":     make_mat("AV_HardHat",    (0.98, 0.78, 0.08), roughness=0.28, metallic=0.08),
        "vest_dark":   make_mat("AV_VestDark",   (0.16, 0.18, 0.22), roughness=0.68, metallic=0.05),
        "vest_stripe": make_mat(
            "AV_VestStripe", (0.98, 0.86, 0.18), roughness=0.35, metallic=0.0,
            emission_color=(0.98, 0.86, 0.18), emission_strength=0.28,
        ),
        "shirt_blue":  make_mat("AV_ShirtBlue",  (0.22, 0.42, 0.68), roughness=0.68, metallic=0.0),
        "pants_dark":  make_mat("AV_PantsDark",  (0.18, 0.20, 0.25), roughness=0.72, metallic=0.0),
        "boots":       make_mat("AV_Boots",      (0.11, 0.10, 0.09), roughness=0.65, metallic=0.05),
    }


# ---------------------------------------------------------------------------
# GEOMETRY HELPERS
# ---------------------------------------------------------------------------
def _finish_obj(bm, name, col, mat, smooth=False, bevel_width=0.0, bevel_segs=1):
    if bevel_width > 0.0 and len(bm.edges) > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_width,
            segments=bevel_segs,
            affect="EDGES",
            clamp_overlap=True,
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    link_to_collection(obj, col)
    if smooth:
        set_smooth(obj)
    else:
        set_flat(obj)
    return obj


def add_box(name, col, mat, center, size, rot=(0, 0, 0), bevel=0.0, smooth=False):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm, geom=list(bm.edges), offset=bevel, segments=1,
            affect="EDGES", clamp_overlap=True,
        )
    mat_xf = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=mat_xf, verts=bm.verts)
    return _finish_obj(bm, name, col, mat, smooth=smooth)


def add_cylinder(name, col, mat, center, radius, depth, segments=24, rot=(0, 0, 0), bevel=0.0, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=radius, radius2=radius, depth=depth,
    )
    if bevel > 0.0:
        cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        if cap_edges:
            bmesh.ops.bevel(
                bm, geom=cap_edges, offset=bevel, segments=2,
                affect="EDGES", clamp_overlap=True,
            )
    mat_xf = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=mat_xf, verts=bm.verts)
    return _finish_obj(bm, name, col, mat, smooth=smooth)


def add_torus_ring(name, col, mat, center, major_r, minor_r, major_seg=32, minor_seg=12, rot=(0, 0, 0), smooth=True):
    bm = bmesh.new()
    rings = []
    for i in range(major_seg):
        theta = 2.0 * math.pi * i / major_seg
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(minor_seg):
            phi = 2.0 * math.pi * j / minor_seg
            cp, sp = math.cos(phi), math.sin(phi)
            r = major_r + minor_r * cp
            ring.append(bm.verts.new((r * ct, r * st, minor_r * sp)))
        rings.append(ring)
    for i in range(major_seg):
        r0 = rings[i]
        r1 = rings[(i + 1) % major_seg]
        for j in range(minor_seg):
            jn = (j + 1) % minor_seg
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    mat_xf = Matrix.Translation(Vector(center)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=mat_xf, verts=bm.verts)
    return _finish_obj(bm, name, col, mat, smooth=smooth)


def add_crystal_spire(bm, base_pos, direction, length, radius, sides=6, tip_ratio=0.34, embed=0.22):
    """Appends a sharp hexagonal prism crystal spire firmly anchored into `base_pos`."""
    d = Vector(direction).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.92 else Vector((1, 0, 0))
    u = d.cross(up).normalized()
    v = d.cross(u).normalized()

    p_bot = Vector(base_pos) - d * embed
    p_shoulder = Vector(base_pos) + d * (length * (1.0 - tip_ratio))
    p_tip = Vector(base_pos) + d * length

    bot_verts = []
    top_verts = []
    for i in range(sides):
        ang = 2.0 * math.pi * i / sides
        offset = u * math.cos(ang) + v * math.sin(ang)
        bot_verts.append(bm.verts.new(p_bot + offset * (radius * 1.06)))
        top_verts.append(bm.verts.new(p_shoulder + offset * (radius * 0.88)))
    v_tip = bm.verts.new(p_tip)

    for i in range(sides):
        inext = (i + 1) % sides
        bm.faces.new((bot_verts[i], bot_verts[inext], top_verts[inext], top_verts[i]))
        bm.faces.new((top_verts[i], top_verts[inext], v_tip))
    bm.faces.new(list(reversed(bot_verts)))


def add_gold_ingot(bm, center, yaw=0.0, scale=1.0):
    """Appends a chamfered trapezoidal gold bar centered on its bottom face at `center`."""
    bx, by, tx, ty, h = 0.24 * scale, 0.12 * scale, 0.19 * scale, 0.09 * scale, 0.09 * scale
    verts_local = [
        (-bx, -by, 0.0), (bx, -by, 0.0), (bx, by, 0.0), (-bx, by, 0.0),
        (-tx, -ty, h),   (tx, -ty, h),   (tx, ty, h),   (-tx, ty, h),
    ]
    xf = Matrix.Translation(Vector(center)) @ Euler((0, 0, yaw), "XYZ").to_matrix().to_4x4()
    vs = [bm.verts.new(xf @ Vector(co)) for co in verts_local]
    faces = [
        (3, 2, 1, 0),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    for f in faces:
        bm.faces.new([vs[i] for i in f])


# ---------------------------------------------------------------------------
# 1. FLAT STONE CAVE APRON FLOOR (Z = 2.0, extends forward to Y = -12.2)
# ---------------------------------------------------------------------------
def build_cave_floor(col, mats):
    # Rounded stone deck polygon extending smoothly from rear Y = -4.2 to front Y = -12.35
    # Generous clearance around Vault_Unlock (-16.8,-10.8), Vault_Collect (-19.8,-11.4), Vault_Drill (-22.8,-10.8)
    outline_xy = [
        (-25.2, -5.0),
        (-25.5, -8.2),
        (-24.9, -10.8),
        (-23.6, -12.15),
        (-21.6, -12.40),
        (-19.8, -12.42),
        (-17.8, -12.25),
        (-15.7, -11.55),
        (-15.1, -9.4),
        (-15.0, -6.2),
        (-15.6, -4.4),
        (-24.6, -4.2),
    ]
    # Structural thick stone slab — top kept at Z = 1.96 so flagstones sit flush at exact Z = 2.00 (no Z-fighting)
    bm = bmesh.new()
    top_z = FLOOR_Z - 0.04
    bot_z = FLOOR_Z - 0.95
    top_vs = [bm.verts.new((x, y, top_z)) for x, y in outline_xy]
    bot_vs = [bm.verts.new((x * 1.0 + (x - (-20.0)) * -0.02, y * 1.0 + (y - (-8.0)) * -0.02, bot_z)) for x, y in outline_xy]
    bm.faces.new(top_vs)
    bm.faces.new(list(reversed(bot_vs)))
    n = len(outline_xy)
    for i in range(n):
        inext = (i + 1) % n
        bm.faces.new((bot_vs[i], bot_vs[inext], top_vs[inext], top_vs[i]))
    _finish_obj(bm, "AV_ApronBaseSlab", col, mats["stone_dark"], smooth=False, bevel_width=0.06, bevel_segs=1)

    # Flush walkable stone surface slab strictly at Z = 2.0
    bm_top = bmesh.new()
    inner_xy = [(x + ((-20.0 - x) * 0.025), y + ((-8.2 - y) * 0.02)) for x, y in outline_xy]
    tv = [bm_top.verts.new((x, y, FLOOR_Z)) for x, y in inner_xy]
    bv = [bm_top.verts.new((x, y, FLOOR_Z - 0.06)) for x, y in inner_xy]
    bm_top.faces.new(tv)
    bm_top.faces.new(list(reversed(bv)))
    for i in range(n):
        inext = (i + 1) % n
        bm_top.faces.new((bv[i], bv[inext], tv[inext], tv[i]))
    _finish_obj(bm_top, "AV_ApronFloor", col, mats["stone_floor"], smooth=False, bevel_width=0.02, bevel_segs=1)

    # Subtle inset decorative stone apron edging blocks at rear/side rim (Z = 2.002 to 2.08, well clear of buttons)
    curb_pts = [
        (-25.1, -9.8, 0.22),
        (-24.8, -10.8, 0.55),
        (-15.5, -10.6, -0.45),
        (-15.2, -9.2, -0.10),
    ]
    for idx, (cx, cy, yaw) in enumerate(curb_pts):
        add_box(
            f"AV_ApronCurb_{idx}", col, mats["stone_flag"],
            (cx, cy, FLOOR_Z + 0.04), (0.34, 1.05, 0.14),
            rot=(0, 0, yaw), bevel=0.025,
        )

    # Raised beveled vault entry threshold plate sitting flush on Z = 2.0 directly beneath the vault door
    add_box(
        "AV_VaultThreshold", col, mats["steel_dark"],
        (DOOR_CENTER.x, DOOR_CENTER.y - 0.42, FLOOR_Z + 0.04),
        (4.2, 1.45, 0.08),
        bevel=0.02,
    )


# ---------------------------------------------------------------------------
# 2. CAVE ROCK ALCOVE, REAR WALL & BROW ARCH
# ---------------------------------------------------------------------------
def _add_faceted_rock(bm, center, scale, seed=0, squash_z=1.0):
    rng = random.Random(seed)
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=2, radius=1.0)
    for v in tmp.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        jag = 0.80 + 0.34 * rng.random() + 0.08 * math.sin(nx * 3.1 + nz * 2.7 + seed)
        v.co = Vector((
            nx * scale[0] * jag,
            ny * scale[1] * jag,
            nz * scale[2] * jag * squash_z,
        ))
        v.co += Vector(center)
    # Copy tmp into bm
    vmap = [bm.verts.new(v.co) for v in tmp.verts]
    for f in tmp.faces:
        bm.faces.new([vmap[v.index] for v in f.verts])
    tmp.free()


def build_cave_alcove(col, mats):
    bm_wall = bmesh.new()
    bm_warm = bmesh.new()

    # Solid dark rear rock curtain directly behind the vault door & tunnel
    _add_faceted_rock(bm_wall, (-19.2, -4.35, 4.4), (5.2, 1.45, 3.6), seed=11)
    _add_faceted_rock(bm_wall, (-16.2, -4.85, 4.2), (2.2, 1.40, 3.2), seed=17)
    _add_faceted_rock(bm_wall, (-23.2, -4.95, 4.1), (2.5, 1.45, 3.3), seed=23)

    # Left cave wall wrapping forward around the secondary tunnel entrance
    _add_faceted_rock(bm_warm, (-24.9, -6.5, 3.8), (1.45, 1.65, 2.8), seed=31)
    _add_faceted_rock(bm_wall, (-25.2, -8.3, 3.2), (1.15, 1.25, 1.9), seed=37)

    # Right cave wall buttress framing the vault door & gold mound
    _add_faceted_rock(bm_warm, (-15.3, -6.2, 3.6), (1.25, 1.55, 2.6), seed=41)
    _add_faceted_rock(bm_wall, (-15.1, -7.8, 2.85), (0.95, 1.15, 1.55), seed=47)

    # Cave brow / upper rock arch overhang (high enough so vault door is 100% unobstructed from hero camera!)
    brow_rocks = [
        (-23.2, -6.0, 6.8, (2.2, 1.8, 1.35), 53),
        (-20.4, -5.8, 7.1, (2.5, 1.9, 1.35), 59),
        (-17.8, -5.7, 7.0, (2.3, 1.8, 1.30), 61),
        (-15.6, -6.1, 6.4, (1.7, 1.6, 1.20), 67),
    ]
    for cx, cy, cz, sc, sd in brow_rocks:
        _add_faceted_rock(bm_wall if sd % 2 == 1 else bm_warm, (cx, cy, cz), sc, seed=sd)

    # Low rock accents sunk firmly into the cave floor edges (clear of buttons)
    _add_faceted_rock(bm_warm, (-24.4, -9.8, 2.15), (0.75, 0.65, 0.55), seed=71)
    _add_faceted_rock(bm_wall, (-15.4, -9.0, 2.18), (0.68, 0.62, 0.52), seed=73)

    _finish_obj(bm_wall, "AV_CaveWallMain", col, mats["rock_wall"], smooth=False)
    _finish_obj(bm_warm, "AV_CaveWallWarm", col, mats["rock_warm"], smooth=False)

    # Clean flat recessed dark stone masonry backing directly behind vault bulkhead ring
    add_box(
        "AV_VaultBackingWall", col, mats["rock_deep"],
        (DOOR_CENTER.x, DOOR_CENTER.y + 0.35, DOOR_CENTER.z + 0.15),
        (5.0, 0.65, 4.3),
        bevel=0.05,
    )


# ---------------------------------------------------------------------------
# 3. MASSIVE CIRCULAR STEEL BANK VAULT DOOR at (-18.6, -5.8, 3.8) facing -Y
# ---------------------------------------------------------------------------
def build_vault_door(col, mats):
    cx, cy, cz = DOOR_CENTER.x, DOOR_CENTER.y, DOOR_CENTER.z
    rot_y_face = (math.radians(90.0), 0.0, 0.0)  # aligns cylinder/torus axis to Y

    # Massive outer steel bulkhead collar (flat backing frame + chamfered outer ring)
    add_cylinder(
        "AV_VaultBulkheadBase", col, mats["steel_dark"],
        (cx, cy + 0.12, cz), radius=2.12, depth=0.68, segments=32,
        rot=rot_y_face, bevel=0.06, smooth=True,
    )
    add_torus_ring(
        "AV_VaultOuterBezel", col, mats["steel_main"],
        (cx, cy - 0.18, cz), major_r=1.86, minor_r=0.22,
        major_seg=36, minor_seg=14, rot=rot_y_face, smooth=True,
    )

    # Glowing subtle brass/gold recessed rim separating outer frame and round door
    add_torus_ring(
        "AV_VaultBrassRim", col, mats["brass_rim"],
        (cx, cy - 0.28, cz), major_r=1.58, minor_r=0.065,
        major_seg=36, minor_seg=12, rot=rot_y_face, smooth=True,
    )

    # Inner heavy round bolted steel door slab
    add_cylinder(
        "AV_VaultDoorDisc", col, mats["steel_main"],
        (cx, cy - 0.26, cz), radius=1.52, depth=0.36, segments=32,
        rot=rot_y_face, bevel=0.05, smooth=True,
    )
    # Recessed face dish / layered steel ring on door front
    add_torus_ring(
        "AV_VaultDoorInnerRing", col, mats["steel_light"],
        (cx, cy - 0.44, cz), major_r=1.22, minor_r=0.075,
        major_seg=32, minor_seg=10, rot=rot_y_face, smooth=True,
    )
    add_cylinder(
        "AV_VaultDoorFacePlate", col, mats["steel_dark"],
        (cx, cy - 0.41, cz), radius=1.18, depth=0.08, segments=28,
        rot=rot_y_face, bevel=0.02, smooth=True,
    )

    # 16 Perimeter hex bolts on outer bulkhead ring
    bm_bolts = bmesh.new()
    for i in range(16):
        ang = 2.0 * math.pi * i / 16.0
        bx = cx + math.cos(ang) * 1.88
        bz = cz + math.sin(ang) * 1.88
        b_tmp = bmesh.new()
        bmesh.ops.create_cone(
            b_tmp, cap_ends=True, cap_tris=False, segments=6,
            radius1=0.085, radius2=0.075, depth=0.14,
        )
        xf = Matrix.Translation((bx, cy - 0.36, bz)) @ Euler(rot_y_face, "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(b_tmp, matrix=xf, verts=b_tmp.verts)
        vmap = [bm_bolts.verts.new(v.co) for v in b_tmp.verts]
        for f in b_tmp.faces:
            bm_bolts.faces.new([vmap[v.index] for v in f.verts])
        b_tmp.free()

    # 12 Bolts on the door face
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0 + math.radians(15.0)
        bx = cx + math.cos(ang) * 1.38
        bz = cz + math.sin(ang) * 1.38
        b_tmp = bmesh.new()
        bmesh.ops.create_cone(
            b_tmp, cap_ends=True, cap_tris=False, segments=6,
            radius1=0.062, radius2=0.056, depth=0.10,
        )
        xf = Matrix.Translation((bx, cy - 0.45, bz)) @ Euler(rot_y_face, "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(b_tmp, matrix=xf, verts=b_tmp.verts)
        vmap = [bm_bolts.verts.new(v.co) for v in b_tmp.verts]
        for f in b_tmp.faces:
            bm_bolts.faces.new([vmap[v.index] for v in f.verts])
        b_tmp.free()
    _finish_obj(bm_bolts, "AV_VaultBolts", col, mats["steel_light"], smooth=False)

    # 6 Radial locking bolt bars peeking out from inner ring toward bulkhead
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0 + math.radians(30.0)
        bx = cx + math.cos(ang) * 1.34
        bz = cz + math.sin(ang) * 1.34
        add_cylinder(
            f"AV_VaultLockBolt_{i}", col, mats["brass_rim"],
            (bx, cy - 0.43, bz), radius=0.055, depth=0.42, segments=12,
            rot=(0.0, math.radians(90.0) - ang, 0.0), smooth=True,
        )

    # 6-SPOKE CENTRAL LOCKING WHEEL (prominently proud of door face)
    wheel_y = cy - 0.66
    add_torus_ring(
        "AV_VaultWheelRim", col, mats["brass_rim"],
        (cx, wheel_y, cz), major_r=0.72, minor_r=0.068,
        major_seg=32, minor_seg=12, rot=rot_y_face, smooth=True,
    )
    add_cylinder(
        "AV_VaultWheelHub", col, mats["steel_light"],
        (cx, wheel_y + 0.06, cz), radius=0.22, depth=0.34, segments=20,
        rot=rot_y_face, bevel=0.03, smooth=True,
    )
    add_cylinder(
        "AV_VaultWheelHubCap", col, mats["brass_rim"],
        (cx, wheel_y - 0.09, cz), radius=0.14, depth=0.08, segments=18,
        rot=rot_y_face, bevel=0.02, smooth=True,
    )
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        sx = cx + math.cos(ang) * 0.40
        sz = cz + math.sin(ang) * 0.40
        add_cylinder(
            f"AV_VaultWheelSpoke_{i}", col, mats["steel_light"],
            (sx, wheel_y, sz), radius=0.048, depth=0.66, segments=12,
            rot=(0.0, math.radians(90.0) - ang, 0.0), smooth=True,
        )
        hx = cx + math.cos(ang) * 0.80
        hz = cz + math.sin(ang) * 0.80
        add_cylinder(
            f"AV_VaultWheelKnob_{i}", col, mats["brass_rim"],
            (hx, wheel_y, hz), radius=0.052, depth=0.18, segments=12,
            rot=(0.0, math.radians(90.0) - ang, 0.0), bevel=0.015, smooth=True,
        )

    # THICK DOUBLE SIDE HINGES (on +X right side of the vault door)
    hx_base = cx + 1.62
    for idx, hz in enumerate((cz + 0.82, cz - 0.82)):
        # Heavy mounting bracket from bulkhead onto door edge
        add_box(
            f"AV_VaultHingeArm_{idx}", col, mats["steel_dark"],
            (hx_base - 0.14, cy - 0.42, hz), (0.64, 0.28, 0.34),
            bevel=0.03,
        )
        add_box(
            f"AV_VaultHingePlate_{idx}", col, mats["steel_light"],
            (hx_base + 0.20, cy - 0.30, hz), (0.28, 0.36, 0.44),
            bevel=0.03,
        )
        # Vertical hinge knuckle cylinder
        add_cylinder(
            f"AV_VaultHingePin_{idx}", col, mats["brass_rim"],
            (hx_base + 0.24, cy - 0.44, hz), radius=0.11, depth=0.58, segments=16,
            bevel=0.02, smooth=True,
        )
    # Continuous thick hinge spine rod linking top & bottom hinges
    add_cylinder(
        "AV_VaultHingeSpine", col, mats["steel_light"],
        (hx_base + 0.24, cy - 0.44, cz), radius=0.068, depth=2.12, segments=14,
        smooth=True,
    )

    # Upper vault lock status plaque & glowing cyan indicator bar
    add_box(
        "AV_VaultTopPlaque", col, mats["steel_dark"],
        (cx, cy - 0.34, cz + 2.08), (1.10, 0.26, 0.30),
        bevel=0.03,
    )
    add_box(
        "AV_VaultTopLed", col, mats["led_cyan"],
        (cx, cy - 0.46, cz + 2.08), (0.68, 0.08, 0.09),
        bevel=0.015,
    )


# ---------------------------------------------------------------------------
# 4. SECONDARY ROUND DARK-IRON TUNNEL ENTRANCE ARCH (left cave wall)
# ---------------------------------------------------------------------------
def build_left_tunnel_arch(col, mats):
    # Angled toward front-right so the hero camera reads the dark mine tunnel cleanly
    tc = Vector((-22.9, -7.0, FLOOR_Z + 1.25))
    yaw = math.radians(32.0)  # faces (+sin32, -cos32, 0) toward front-right
    xf = Matrix.Translation(tc) @ Euler((0, 0, yaw), "XYZ").to_matrix().to_4x4()

    def place_local(obj_fn, name, mat, loc, *args, rot_local=(0, 0, 0), **kwargs):
        w_loc = xf @ Vector(loc)
        e_rot = (Euler((0, 0, yaw), "XYZ").to_matrix() @ Euler(rot_local, "XYZ").to_matrix()).to_euler("XYZ")
        return obj_fn(name, col, mat, w_loc, *args, rot=tuple(e_rot), **kwargs)

    # Dark recessed tunnel interior cylinder
    place_local(
        add_cylinder, "AV_TunnelInterior", mats["rock_deep"],
        (0.0, 0.42, -0.05), 1.12, 0.90, segments=22,
        rot_local=(math.radians(90.0), 0, 0), smooth=True,
    )
    # Thick chamfered dark-iron arch collar
    place_local(
        add_torus_ring, "AV_TunnelArchRing", mats["iron_dark"],
        (0.0, 0.0, 0.0), 1.20, 0.22, major_seg=28, minor_seg=12,
        rot_local=(math.radians(90.0), 0, 0), smooth=True,
    )
    # Inner steel trim ring
    place_local(
        add_torus_ring, "AV_TunnelArchTrim", mats["steel_main"],
        (0.0, -0.10, 0.0), 1.04, 0.065, major_seg=28, minor_seg=10,
        rot_local=(math.radians(90.0), 0, 0), smooth=True,
    )
    # Sturdy iron base plinths anchoring arch squarely into Z = 2.0
    for side in (-1.0, 1.0):
        place_local(
            add_box, f"AV_TunnelPlinth_{'L' if side < 0 else 'R'}", mats["iron_dark"],
            (side * 1.14, 0.0, -0.82), (0.48, 0.56, 0.96),
            bevel=0.03,
        )
    # 7 Iron rivets around upper arch face
    for i in range(7):
        ang = math.radians(15.0 + i * 25.0)
        rx = math.cos(ang) * 1.20
        rz = math.sin(ang) * 1.20
        place_local(
            add_cylinder, f"AV_TunnelRivet_{i}", mats["steel_light"],
            (rx, -0.22, rz), 0.055, 0.08, segments=8,
            rot_local=(math.radians(90.0), 0, 0), smooth=False,
        )
    # Warm mining lantern hanging from the top keystone of the tunnel arch
    place_local(
        add_cylinder, "AV_TunnelLanternCap", mats["iron_dark"],
        (0.0, -0.28, 1.08), 0.14, 0.09, segments=10, smooth=False,
    )
    place_local(
        add_cylinder, "AV_TunnelLanternGlow", mats["lantern_glow"],
        (0.0, -0.28, 0.92), 0.10, 0.22, segments=10, smooth=True,
    )
    place_local(
        add_cylinder, "AV_TunnelLanternBot", mats["iron_dark"],
        (0.0, -0.28, 0.79), 0.12, 0.06, segments=10, smooth=False,
    )


# ---------------------------------------------------------------------------
# 5. GLOWING AMETHYST, VIOLET & EMERALD CRYSTAL CLUSTERS (ZERO floating!)
# ---------------------------------------------------------------------------
def build_crystals(col, mats):
    bm_ame = bmesh.new()
    bm_vio = bmesh.new()
    bm_eme = bmesh.new()

    # Hero Amethyst & Violet cluster between tunnel arch & vault door (left side of door!)
    left_floor = [
        # (bm, base_pos, direction, length, radius)
        (bm_ame, (-21.05, -6.55, FLOOR_Z), (0.14, -0.18, 0.97), 2.15, 0.34),
        (bm_vio, (-21.45, -6.75, FLOOR_Z), (-0.28, -0.22, 0.93), 1.75, 0.28),
        (bm_ame, (-20.72, -6.82, FLOOR_Z), (0.34, -0.26, 0.90), 1.38, 0.24),
        (bm_vio, (-21.25, -7.10, FLOOR_Z), (-0.12, -0.34, 0.93), 1.15, 0.21),
        (bm_ame, (-20.88, -6.30, FLOOR_Z), (0.08, -0.05, 0.99), 1.65, 0.25),
    ]
    # Front-left dramatic Cyan-Emerald crystal cluster (clear of minecart & Vault_Drill!)
    emerald_left = [
        (bm_eme, (-24.15, -8.35, FLOOR_Z), (0.28, -0.22, 0.93), 2.05, 0.32),
        (bm_eme, (-24.48, -8.65, FLOOR_Z), (-0.18, -0.26, 0.95), 1.55, 0.25),
        (bm_eme, (-23.85, -8.62, FLOOR_Z), (0.42, -0.30, 0.85), 1.25, 0.21),
        (bm_vio, (-24.30, -8.02, FLOOR_Z), (0.12, -0.18, 0.97), 1.18, 0.20),
    ]
    # Right-side Amethyst + Emerald cluster tucked beside vault right wall (clear of Vault_Unlock!)
    right_floor = [
        (bm_ame, (-16.10, -6.55, FLOOR_Z), (-0.20, -0.22, 0.95), 1.92, 0.30),
        (bm_vio, (-15.72, -6.88, FLOOR_Z), (-0.34, -0.24, 0.91), 1.48, 0.24),
        (bm_eme, (-16.32, -6.98, FLOOR_Z), (-0.12, -0.34, 0.93), 1.12, 0.20),
        (bm_ame, (-15.88, -7.28, FLOOR_Z), (-0.28, -0.26, 0.92), 0.95, 0.18),
    ]
    # Small grounded emerald & amethyst accents near far-left apron corner (well outside Vault_Drill!)
    far_left_accent = [
        (bm_eme, (-24.62, -9.95, FLOOR_Z), (0.24, -0.20, 0.95), 1.15, 0.20),
        (bm_ame, (-24.78, -9.62, FLOOR_Z), (0.14, -0.26, 0.95), 0.88, 0.16),
    ]
    # Wall-embedded brow spires (firmly sunk 0.35m into the cave rock wall!)
    wall_spires = [
        (bm_ame, (-21.35, -5.35, 5.45), (-0.12, -0.78, 0.61), 1.18, 0.22),
        (bm_vio, (-20.92, -5.30, 5.65), (0.18, -0.82, 0.54), 0.96, 0.18),
        (bm_eme, (-16.05, -5.40, 5.48), (-0.22, -0.78, 0.58), 1.12, 0.21),
        (bm_ame, (-15.65, -5.50, 5.18), (-0.35, -0.80, 0.48), 0.88, 0.17),
        (bm_vio, (-24.10, -5.85, 5.05), (0.28, -0.78, 0.56), 1.05, 0.19),
    ]

    for bm, pos, direction, length, radius in (left_floor + emerald_left + right_floor + far_left_accent):
        add_crystal_spire(bm, pos, direction, length, radius, sides=6, tip_ratio=0.33, embed=0.28)
    for bm, pos, direction, length, radius in wall_spires:
        add_crystal_spire(bm, pos, direction, length, radius, sides=6, tip_ratio=0.36, embed=0.38)

    _finish_obj(bm_ame, "AV_Crystals_Amethyst", col, mats["amethyst"], smooth=False)
    _finish_obj(bm_vio, "AV_Crystals_Violet",   col, mats["violet"],   smooth=False)
    _finish_obj(bm_eme, "AV_Crystals_Emerald",  col, mats["emerald"],  smooth=False)


# ---------------------------------------------------------------------------
# 6. GOLD TREASURE MOUND & STACKED GOLD BARS
# ---------------------------------------------------------------------------
def build_gold_treasure(col, mats):
    rng = random.Random(2025)
    mound_pos = Vector((-16.65, -7.85, FLOOR_Z))

    # Faceted golden coin mound core sunk into Z = 2.0
    bm_mound = bmesh.new()
    bmesh.ops.create_icosphere(bm_mound, subdivisions=2, radius=1.0)
    for v in bm_mound.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        bump = 0.88 + 0.22 * rng.random()
        if nz < 0.0:
            v.co = Vector((nx * 1.08, ny * 0.96, nz * 0.18))
        else:
            v.co = Vector((nx * 1.08 * bump, ny * 0.96 * bump, nz * 0.72 * bump))
        v.co += mound_pos + Vector((0, 0, -0.02))
    _finish_obj(bm_mound, "AV_GoldCoinMound", col, mats["gold_bright"], smooth=False)

    # Chunky faceted coins crowning the mound & spilled onto the stone floor
    bm_coins = bmesh.new()
    for i in range(28):
        ang = rng.uniform(0, 2.0 * math.pi)
        rad = rng.uniform(0.10, 0.98)
        lx = math.cos(ang) * rad
        ly = math.sin(ang) * rad * 0.90
        lz = max(0.02, 0.56 * math.sqrt(max(0.0, 1.0 - (rad / 1.06) ** 2)))
        c_tmp = bmesh.new()
        bmesh.ops.create_cone(
            c_tmp, cap_ends=True, cap_tris=False, segments=8,
            radius1=0.095, radius2=0.095, depth=0.036,
        )
        xf = (
            Matrix.Translation(mound_pos + Vector((lx, ly, lz)))
            @ Euler((rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), rng.uniform(0, 6.28)), "XYZ").to_matrix().to_4x4()
        )
        bmesh.ops.transform(c_tmp, matrix=xf, verts=c_tmp.verts)
        vmap = [bm_coins.verts.new(v.co) for v in c_tmp.verts]
        for f in c_tmp.faces:
            bm_coins.faces.new([vmap[v.index] for v in f.verts])
        c_tmp.free()

    # Loose coins scattered neatly on Z = 2.0 near front of mound
    for lx, ly in [(-0.85, -0.82), (-0.62, -0.96), (-0.30, -1.04), (0.18, -0.98), (0.48, -0.85), (-1.12, -0.45)]:
        c_tmp = bmesh.new()
        bmesh.ops.create_cone(
            c_tmp, cap_ends=True, cap_tris=False, segments=8,
            radius1=0.09, radius2=0.09, depth=0.035,
        )
        xf = Matrix.Translation(mound_pos + Vector((lx, ly, 0.018)))
        bmesh.ops.transform(c_tmp, matrix=xf, verts=c_tmp.verts)
        vmap = [bm_coins.verts.new(v.co) for v in c_tmp.verts]
        for f in c_tmp.faces:
            bm_coins.faces.new([vmap[v.index] for v in f.verts])
        c_tmp.free()
    _finish_obj(bm_coins, "AV_GoldCoins", col, mats["gold_bright"], smooth=False)

    # Stacked gold bar pyramid beside the vault door & coin mound
    bm_bars = bmesh.new()
    base_p = Vector((-17.45, -7.20, FLOOR_Z))
    # Bottom row (3 bars)
    for dx in (-0.28, 0.0, 0.28):
        add_gold_ingot(bm_bars, base_p + Vector((dx, 0.0, 0.0)), yaw=math.radians(90.0), scale=1.05)
    # Middle row (2 bars)
    for dx in (-0.14, 0.14):
        add_gold_ingot(bm_bars, base_p + Vector((dx, 0.0, 0.094)), yaw=math.radians(90.0), scale=1.05)
    # Top bar (1 bar)
    add_gold_ingot(bm_bars, base_p + Vector((0.0, 0.0, 0.188)), yaw=math.radians(90.0), scale=1.05)

    # Second neat small stack slightly forward-right
    base_p2 = Vector((-16.25, -8.85, FLOOR_Z))
    for dx in (-0.16, 0.16):
        add_gold_ingot(bm_bars, base_p2 + Vector((dx, 0.0, 0.0)), yaw=math.radians(-28.0), scale=1.0)
    add_gold_ingot(bm_bars, base_p2 + Vector((0.0, 0.0, 0.09)), yaw=math.radians(-28.0), scale=1.0)

    _finish_obj(bm_bars, "AV_GoldBars", col, mats["gold_bar"], smooth=False)


# ---------------------------------------------------------------------------
# 7. MINECART ON SHORT TIMBER RAILS, WOODEN CRATE & TIMBER SIGN BOARD
# ---------------------------------------------------------------------------
def build_mine_props(col, mats):
    # Track oriented outward from left tunnel arch toward cave apron center-left
    cart_origin = Vector((-21.95, -8.35, FLOOR_Z))
    track_yaw = math.radians(32.0)
    xf = Matrix.Translation(cart_origin) @ Euler((0, 0, track_yaw), "XYZ").to_matrix().to_4x4()

    def track_box(name, mat, loc, size, bevel=0.015):
        w_loc = xf @ Vector(loc)
        add_box(name, col, mat, w_loc, size, rot=(0, 0, track_yaw), bevel=bevel)

    def track_cyl(name, mat, loc, r, d, segs=14, rot_local=(0, 0, 0)):
        w_loc = xf @ Vector(loc)
        e_rot = (Euler((0, 0, track_yaw), "XYZ").to_matrix() @ Euler(rot_local, "XYZ").to_matrix()).to_euler("XYZ")
        add_cylinder(name, col, mat, w_loc, r, d, segments=segs, rot=tuple(e_rot), smooth=True)

    # 5 chunky timber sleepers flat on Z = 2.0
    for i, ty in enumerate((-1.15, -0.58, 0.0, 0.58, 1.15)):
        track_box(f"AV_RailSleeper_{i}", mats["wood_dark"], (0.0, ty, 0.045), (1.06, 0.16, 0.09), bevel=0.012)

    # 2 parallel steel rails resting squarely on the sleepers
    for side in (-1.0, 1.0):
        track_box(f"AV_SteelRail_{'L' if side < 0 else 'R'}", mats["steel_main"], (side * 0.36, 0.0, 0.12), (0.065, 2.72, 0.075), bevel=0.008)

    # Dark-iron minecart centered at (0, -0.15) along the rails
    cart_y = -0.15
    for side in (-1.0, 1.0):
        for wy in (cart_y - 0.34, cart_y + 0.34):
            track_cyl(
                f"AV_CartWheel_{side}_{wy}", mats["iron_dark"],
                (side * 0.36, wy, 0.28), 0.145, 0.08, segs=16,
                rot_local=(0.0, math.radians(90.0), 0.0),
            )
    # Axle rods
    for wy in (cart_y - 0.34, cart_y + 0.34):
        track_cyl(
            f"AV_CartAxle_{wy}", mats["steel_dark"],
            (0.0, wy, 0.28), 0.036, 0.86, segs=10,
            rot_local=(0.0, math.radians(90.0), 0.0),
        )
    # Cart chassis + iron tub body
    track_box("AV_CartChassis", mats["iron_dark"], (0.0, cart_y, 0.39), (0.76, 1.06, 0.12), bevel=0.02)
    track_box("AV_CartBody", mats["iron_dark"], (0.0, cart_y, 0.68), (0.86, 1.18, 0.48), bevel=0.03)
    # Rolled steel rim lip on cart top
    for sx in (-0.43, 0.43):
        track_box(f"AV_CartRimX_{sx}", mats["steel_light"], (sx, cart_y, 0.92), (0.07, 1.24, 0.06), bevel=0.01)
    for sy in (cart_y - 0.59, cart_y + 0.59):
        track_box(f"AV_CartRimY_{sy}", mats["steel_light"], (0.0, sy, 0.92), (0.90, 0.07, 0.06), bevel=0.01)

    # Ore load inside cart (amethyst crystal chunks + gold nuggets!)
    bm_ore_a = bmesh.new()
    for lx, ly, lz, sc in [(-0.18, cart_y + 0.12, 0.88, 0.22), (0.16, cart_y - 0.14, 0.88, 0.20), (0.02, cart_y + 0.02, 0.92, 0.25)]:
        add_crystal_spire(bm_ore_a, xf @ Vector((lx, ly, lz)), (0.12, -0.10, 0.98), sc * 1.9, sc * 0.68, sides=6, embed=0.08)
    _finish_obj(bm_ore_a, "AV_CartOre_Amethyst", col, mats["amethyst"], smooth=False)

    bm_ore_g = bmesh.new()
    for lx, ly in [(-0.20, cart_y - 0.22), (0.22, cart_y + 0.20)]:
        add_gold_ingot(bm_ore_g, xf @ Vector((lx, ly, 0.91)), yaw=track_yaw + 0.4, scale=0.82)
    _finish_obj(bm_ore_g, "AV_CartOre_Gold", col, mats["gold_bright"], smooth=False)

    # Slatted wooden crate (sits cleanly at left edge, clear of Vault_Drill at -22.8,-10.8)
    crate_pos = Vector((-24.25, -9.35, FLOOR_Z + 0.38))
    crate_yaw = math.radians(18.0)
    add_box("AV_WoodCrateCore", col, mats["wood_main"], crate_pos, (0.72, 0.72, 0.74), rot=(0, 0, crate_yaw), bevel=0.02)
    for cz in (-0.31, 0.31):
        add_box(f"AV_WoodCrateBand_{cz}", col, mats["wood_dark"], crate_pos + Vector((0, 0, cz)), (0.78, 0.78, 0.10), rot=(0, 0, crate_yaw), bevel=0.015)

    # Timber sign board facing -Y hero camera near front-left edge (clear of Vault_Drill!)
    sign_pos = Vector((-24.55, -10.85, FLOOR_Z))
    sign_yaw = math.radians(-16.0)
    sxf = Matrix.Translation(sign_pos) @ Euler((0, 0, sign_yaw), "XYZ").to_matrix().to_4x4()
    for side in (-1.0, 1.0):
        add_box(
            f"AV_SignPost_{'L' if side < 0 else 'R'}", col, mats["wood_dark"],
            sxf @ Vector((side * 0.46, 0.0, 0.54)), (0.14, 0.14, 1.12),
            rot=(0, 0, sign_yaw), bevel=0.015,
        )
    add_box(
        "AV_SignBoard", col, mats["wood_sign"],
        sxf @ Vector((0.0, -0.05, 0.88)), (1.18, 0.12, 0.62),
        rot=(0, 0, sign_yaw), bevel=0.02,
    )
    add_box(
        "AV_SignFrameTop", col, mats["wood_dark"],
        sxf @ Vector((0.0, -0.07, 1.19)), (1.26, 0.16, 0.08),
        rot=(0, 0, sign_yaw), bevel=0.01,
    )
    add_box(
        "AV_SignFrameBot", col, mats["wood_dark"],
        sxf @ Vector((0.0, -0.07, 0.57)), (1.26, 0.16, 0.08),
        rot=(0, 0, sign_yaw), bevel=0.01,
    )
    # Glowing gold emblem bar on the timber signboard
    add_box(
        "AV_SignEmblem", col, mats["gold_bright"],
        sxf @ Vector((0.0, -0.12, 0.88)), (0.58, 0.04, 0.24),
        rot=(0, 0, sign_yaw), bevel=0.01,
    )


# ---------------------------------------------------------------------------
# 8. 2 ARTICULATED CHUNKY R6 WORKER FIGURES (yellow hard hats, dark vests)
# ---------------------------------------------------------------------------
def build_r6_worker(name_prefix, col, mats, base_pos, yaw=0.0, right_arm_pitch=0.0, left_arm_pitch=0.0, hold_pickaxe=False):
    """Articulated chunky Roblox R6 worker standing with boot soles at exact `base_pos.z`."""
    xf = Matrix.Translation(Vector(base_pos)) @ Euler((0, 0, yaw), "XYZ").to_matrix().to_4x4()

    def part(suffix, mat, loc, size, rot_local=(0, 0, 0), bevel=0.022):
        w_loc = xf @ Vector(loc)
        e_rot = (Euler((0, 0, yaw), "XYZ").to_matrix() @ Euler(rot_local, "XYZ").to_matrix()).to_euler("XYZ")
        return add_box(f"{name_prefix}_{suffix}", col, mat, w_loc, size, rot=tuple(e_rot), bevel=bevel)

    # Legs & boots (sole strictly at local Z = 0.0)
    for side, tag in ((-0.155, "L"), (0.155, "R")):
        part(f"Boot_{tag}", mats["boots"], (side, 0.02, 0.08), (0.28, 0.34, 0.16), bevel=0.02)
        part(f"Leg_{tag}",  mats["pants_dark"], (side, 0.0, 0.38), (0.27, 0.28, 0.46), bevel=0.022)

    # Torso (shirt + dark work vest + hi-vis yellow stripes)
    part("Torso", mats["shirt_blue"], (0.0, 0.0, 0.88), (0.60, 0.31, 0.56), bevel=0.025)
    part("Vest",  mats["vest_dark"],  (0.0, 0.0, 0.88), (0.63, 0.34, 0.48), bevel=0.022)
    part("StripeL", mats["vest_stripe"], (-0.19, 0.0, 0.88), (0.08, 0.36, 0.46), bevel=0.008)
    part("StripeR", mats["vest_stripe"], (0.19, 0.0, 0.88),  (0.08, 0.36, 0.46), bevel=0.008)

    # Arms (pivoted near shoulders at local Z = 1.06)
    for side, tag, pitch in ((-0.43, "L", left_arm_pitch), (0.43, "R", right_arm_pitch)):
        shoulder = Vector((side, 0.0, 1.08))
        arm_offset = Euler((pitch, 0.0, 0.0), "XYZ").to_matrix() @ Vector((0.0, 0.0, -0.22))
        part(f"Arm_{tag}", mats["shirt_blue"], shoulder + arm_offset, (0.24, 0.26, 0.48), rot_local=(pitch, 0.0, 0.0), bevel=0.022)
        hand_offset = Euler((pitch, 0.0, 0.0), "XYZ").to_matrix() @ Vector((0.0, 0.0, -0.46))
        part(f"Hand_{tag}", mats["skin"], shoulder + hand_offset, (0.21, 0.22, 0.14), rot_local=(pitch, 0.0, 0.0), bevel=0.018)

    # Optional tiny chunky pickaxe held in right hand
    if hold_pickaxe:
        shoulder = Vector((0.43, 0.0, 1.08))
        grip = shoulder + (Euler((right_arm_pitch, 0.0, 0.0), "XYZ").to_matrix() @ Vector((0.0, 0.12, -0.46)))
        part("PickHandle", mats["wood_main"], grip + Vector((0.0, 0.18, 0.08)), (0.06, 0.68, 0.06), rot_local=(-0.45, 0.0, 0.0), bevel=0.008)
        part("PickHead", mats["steel_light"], grip + Vector((0.0, 0.46, 0.22)), (0.44, 0.09, 0.09), rot_local=(-0.45, 0.0, 0.0), bevel=0.012)

    # Head & yellow safety hard hat
    part("Head", mats["skin"], (0.0, 0.0, 1.38), (0.42, 0.42, 0.40), bevel=0.045)
    # Eyes facing +Y in local space (so yaw=0 looks toward +Y vault door)
    part("EyeL", mats["boots"], (-0.09, 0.215, 1.40), (0.055, 0.025, 0.075), bevel=0.005)
    part("EyeR", mats["boots"], (0.09, 0.215, 1.40),  (0.055, 0.025, 0.075), bevel=0.005)

    # Yellow Hard Hat dome + brim + top safety ridge
    hat_loc = xf @ Vector((0.0, 0.0, 1.59))
    add_cylinder(f"{name_prefix}_HatBrim", col, mats["hardhat"], hat_loc, 0.285, 0.055, segments=16, bevel=0.012, smooth=True)
    add_cylinder(f"{name_prefix}_HatDome", col, mats["hardhat"], hat_loc + Vector((0.0, 0.0, 0.10)), 0.23, 0.19, segments=16, bevel=0.045, smooth=True)
    part("HatRidge", mats["hardhat"], (0.0, 0.0, 1.78), (0.09, 0.36, 0.06), bevel=0.012)


# ---------------------------------------------------------------------------
# PUBLIC MODULE ENTRYPOINT
# ---------------------------------------------------------------------------
def build():
    col = get_or_create_collection(COL_NAME)
    mats = build_materials()

    build_cave_floor(col, mats)
    build_cave_alcove(col, mats)
    build_vault_door(col, mats)
    build_left_tunnel_arch(col, mats)
    build_crystals(col, mats)
    build_gold_treasure(col, mats)
    build_mine_props(col, mats)

    # 2 articulated chunky R6 workers standing cleanly on Z = 2.0
    # Worker 1 inspecting the bank vault door & locking wheel
    build_r6_worker(
        "AV_Worker1", col, mats,
        base_pos=(-19.45, -7.85, FLOOR_Z),
        yaw=math.radians(-28.0),
        right_arm_pitch=math.radians(-68.0),
        left_arm_pitch=math.radians(-12.0),
        hold_pickaxe=False,
    )
    # Worker 2 inspecting the gold treasure mound & holding a pickaxe
    build_r6_worker(
        "AV_Worker2", col, mats,
        base_pos=(-17.85, -8.65, FLOOR_Z),
        yaw=math.radians(-52.0),
        right_arm_pitch=math.radians(-52.0),
        left_arm_pitch=math.radians(-18.0),
        hold_pickaxe=True,
    )

    return col


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    os.makedirs(GLB_DIR, exist_ok=True)
    out_glb = os.path.join(GLB_DIR, f"{COL_NAME}.glb")
    exported = export_collection_glb(COL_NAME, out_glb)
    print(f"[AmethystVault] Exported {exported} objects -> {out_glb}")
