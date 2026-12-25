"""
Swarm Builder #1: MountainTerrain & Foliage
Carved floating mountain hub for Roblox Clone Tycoon (Blender 3.4.1 compatible).

Exports ONLY two collections:
  - MountainTerrain
  - Foliage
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
    CANNON_POSITIONS,
    FLOOR_BUTTONS,
    GLB_DIR,
    RIGHT_BRIDGE_PATH,
    SPIRAL_PATH,
    TIER_GATES,
    export_collection_glb,
    get_or_create_collection,
    link_to_collection,
    make_mat,
    set_flat,
)


# ---------------------------------------------------------------------------
# MATERIALS
# ---------------------------------------------------------------------------
def build_materials():
    return {
        "rock_mid": make_mat("Terrain_Rock_Mid", (0.37, 0.31, 0.26), roughness=0.86),
        "rock_dark": make_mat("Terrain_Rock_Dark", (0.21, 0.18, 0.17), roughness=0.90),
        "rock_warm": make_mat("Terrain_Rock_Warm", (0.49, 0.40, 0.32), roughness=0.84),
        "rock_obsidian": make_mat("Terrain_Rock_Obsidian", (0.16, 0.14, 0.17), roughness=0.78),
        "rock_lava_seam": make_mat(
            "Terrain_Lava_Seam",
            (0.95, 0.30, 0.04),
            roughness=0.45,
            emission_color=(1.0, 0.34, 0.05),
            emission_strength=3.2,
        ),
        "grass_top": make_mat("Terrain_Grass_Top", (0.29, 0.56, 0.21), roughness=0.82),
        "grass_alt": make_mat("Terrain_Grass_Alt", (0.38, 0.60, 0.24), roughness=0.84),
        "dirt_path": make_mat("Terrain_Dirt_Path", (0.50, 0.42, 0.32), roughness=0.88),
        "stone_deck": make_mat("Terrain_Stone_Deck", (0.57, 0.55, 0.51), roughness=0.74),
        "stone_trim": make_mat("Terrain_Stone_Trim", (0.34, 0.33, 0.31), roughness=0.80),
        "cave_floor_amethyst": make_mat("Terrain_Cave_Amethyst", (0.31, 0.27, 0.30), roughness=0.86),
        "cave_floor_bio": make_mat("Terrain_Cave_Bio", (0.26, 0.29, 0.25), roughness=0.84),
        "pine_dark": make_mat("Foliage_Pine_Dark", (0.13, 0.35, 0.16), roughness=0.76),
        "pine_mid": make_mat("Foliage_Pine_Mid", (0.19, 0.46, 0.19), roughness=0.74),
        "pine_light": make_mat("Foliage_Pine_Light", (0.27, 0.55, 0.22), roughness=0.74),
        "trunk": make_mat("Foliage_Trunk", (0.31, 0.20, 0.12), roughness=0.88),
        "tuft": make_mat("Foliage_Tuft", (0.32, 0.62, 0.22), roughness=0.80),
        "boulder": make_mat("Foliage_Boulder", (0.43, 0.38, 0.34), roughness=0.86),
    }


# ---------------------------------------------------------------------------
# GEOMETRY PRIMITIVES (pure bmesh, flat-shaded angular style)
# ---------------------------------------------------------------------------
def _finish_mesh(name, bm, col, mat):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    link_to_collection(obj, col)
    set_flat(obj)
    return obj


def make_faceted_tier(
    name,
    col,
    mat,
    cx,
    cy,
    rx_top,
    ry_top,
    rx_bot,
    ry_bot,
    z_top,
    z_bot,
    segs=12,
    jitter=0.12,
    mid_bulge=0.04,
    rot_z=0.0,
    seed=1,
    flatten_top=True,
    z_rings=3,
):
    """Creates a multi-ring stepped angular cliff tier with flat top if requested."""
    rng = random.Random(seed)
    bm = bmesh.new()
    rings = []
    for r_idx in range(z_rings + 1):
        t = r_idx / float(z_rings)
        z = z_top * (1.0 - t) + z_bot * t
        bulge = 1.0 + mid_bulge * math.sin(t * math.pi)
        rx = (rx_top * (1.0 - t) + rx_bot * t) * bulge
        ry = (ry_top * (1.0 - t) + ry_bot * t) * bulge
        ring_verts = []
        for i in range(segs):
            ang = rot_z + (2.0 * math.pi * i) / segs
            # Consistent azimuthal crag + per-ring strata jitter
            crag = 1.0 + jitter * math.sin(ang * 3.0 + seed * 1.7) * 0.55
            j = rng.uniform(-jitter * 0.55, jitter * 0.55)
            rad_scale = max(0.45, crag + j)
            x = cx + math.cos(ang) * rx * rad_scale
            y = cy + math.sin(ang) * ry * rad_scale
            zv = z
            if not (flatten_top and r_idx == 0) and r_idx < z_rings:
                zv += rng.uniform(-0.22, 0.22) * (z_top - z_bot) / max(1, z_rings)
            ring_verts.append(bm.verts.new((x, y, zv)))
        rings.append(ring_verts)

    for r_idx in range(z_rings):
        r0 = rings[r_idx]
        r1 = rings[r_idx + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    return _finish_mesh(name, bm, col, mat)


def make_beveled_box(name, col, mat, x0, x1, y0, y1, z_top, z_bot, bevel=0.35, segments=1):
    """Creates a clean solid beveled rectangular slab whose exact top is z_top."""
    bm = bmesh.new()
    cx = 0.5 * (x0 + x1)
    cy = 0.5 * (y0 + y1)
    cz = 0.5 * (z_top + z_bot)
    sx = abs(x1 - x0)
    sy = abs(y1 - y0)
    sz = abs(z_top - z_bot)
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
    if bevel > 0.0:
        side_edges = [
            e for e in bm.edges
            if not (
                abs(e.verts[0].co.z - z_top) < 1e-4 and abs(e.verts[1].co.z - z_top) < 1e-4
                and segments == 0
            )
        ]
        bmesh.ops.bevel(
            bm,
            geom=side_edges,
            offset=bevel,
            offset_type="OFFSET",
            segments=max(1, segments),
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    # Clamp max Z strictly to z_top to preserve exact floor height
    for v in bm.verts:
        if v.co.z > z_top:
            v.co.z = z_top
        elif v.co.z < z_bot:
            v.co.z = z_bot
    return _finish_mesh(name, bm, col, mat)


def make_grass_cap(name, col, grass_mat, rock_mat, cx, cy, rx, ry, z_top, skirt_depth=2.2, segs=16, jitter=0.11, seed=1):
    """
    Thick beveled grass terrace cap blended downward into a rock skirt so it
    NEVER appears as a thin floating green pancake.
    """
    rng = random.Random(seed)
    lip_h = min(0.55, skirt_depth * 0.30)
    overhang = 1.06

    # Top grass cap (beveled thick green mantle)
    bm_g = bmesh.new()
    top_ring = []
    edge_ring = []
    bot_ring = []
    for i in range(segs):
        ang = (2.0 * math.pi * i) / segs
        crag = 1.0 + jitter * math.sin(ang * 3.0 + seed * 1.9) * 0.6 + rng.uniform(-jitter * 0.45, jitter * 0.45)
        cos_a, sin_a = math.cos(ang), math.sin(ang)
        top_ring.append(bm_g.verts.new((cx + cos_a * rx * crag * 0.94, cy + sin_a * ry * crag * 0.94, z_top)))
        edge_ring.append(bm_g.verts.new((cx + cos_a * rx * crag * overhang, cy + sin_a * ry * crag * overhang, z_top - lip_h * 0.45)))
        dip = lip_h + rng.uniform(0.0, 0.32)
        bot_ring.append(bm_g.verts.new((cx + cos_a * rx * crag * (overhang - 0.03), cy + sin_a * ry * crag * (overhang - 0.03), z_top - dip)))
    bm_g.faces.new(top_ring)
    for i in range(segs):
        ni = (i + 1) % segs
        bm_g.faces.new((top_ring[i], top_ring[ni], edge_ring[ni], edge_ring[i]))
        bm_g.faces.new((edge_ring[i], edge_ring[ni], bot_ring[ni], bot_ring[i]))
    bm_g.faces.new(list(reversed(bot_ring)))
    grass_obj = _finish_mesh(f"{name}_GrassCap", bm_g, col, grass_mat)

    # Thick rock collar plunging deeply downward from just inside the grass lip
    bm_r = bmesh.new()
    r_top = []
    r_mid = []
    r_bot = []
    for i in range(segs):
        ang = (2.0 * math.pi * i) / segs
        crag = 1.0 + jitter * math.sin(ang * 3.0 + seed * 1.9) * 0.6 + rng.uniform(-jitter * 0.45, jitter * 0.45)
        cos_a, sin_a = math.cos(ang), math.sin(ang)
        r_top.append(bm_r.verts.new((cx + cos_a * rx * crag * 1.01, cy + sin_a * ry * crag * 1.01, z_top - lip_h * 0.65)))
        mid_s = 1.05 + rng.uniform(-0.04, 0.08)
        r_mid.append(bm_r.verts.new((cx + cos_a * rx * crag * mid_s, cy + sin_a * ry * crag * mid_s, z_top - skirt_depth * 0.55)))
        bot_s = 0.88 + rng.uniform(-0.08, 0.06)
        r_bot.append(bm_r.verts.new((cx + cos_a * rx * crag * bot_s, cy + sin_a * ry * crag * bot_s, z_top - skirt_depth)))
    bm_r.faces.new(r_top)
    for i in range(segs):
        ni = (i + 1) % segs
        bm_r.faces.new((r_top[i], r_top[ni], r_mid[ni], r_mid[i]))
        bm_r.faces.new((r_mid[i], r_mid[ni], r_bot[ni], r_bot[i]))
    bm_r.faces.new(list(reversed(r_bot)))
    rock_obj = _finish_mesh(f"{name}_RockSkirt", bm_r, col, rock_mat)
    return grass_obj, rock_obj


def make_jagged_spire(name, col, mat, cx, cy, z_base, z_tip, rx, ry, segs=7, lean_x=0.0, lean_y=0.0, seed=1, ridges=3):
    """
    Faceted tapered jagged rock spire (pointing UP if z_tip > z_base, DOWN if z_tip < z_base).
    Avoids smooth cones via radial ridge displacement and twist per tier.
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    height = z_tip - z_base
    layers = 4
    rings = []
    for li in range(layers):
        t = li / float(layers)
        scale = (1.0 - t) ** 0.78
        z = z_base + height * t
        ox = cx + lean_x * (t ** 1.15) + rng.uniform(-0.18, 0.18) * rx * t
        oy = cy + lean_y * (t ** 1.15) + rng.uniform(-0.18, 0.18) * ry * t
        twist = t * 0.42
        ring = []
        for i in range(segs):
            ang = twist + (2.0 * math.pi * i) / segs
            ridge = 1.0 + 0.24 * math.sin(ang * ridges + seed)
            j = rng.uniform(0.84, 1.18)
            x = ox + math.cos(ang) * rx * scale * ridge * j
            y = oy + math.sin(ang) * ry * scale * ridge * j
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    tip_v = bm.verts.new((cx + lean_x, cy + lean_y, z_tip))
    for li in range(layers - 1):
        r0 = rings[li]
        r1 = rings[li + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            if height >= 0:
                bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            else:
                bm.faces.new((r0[ni], r0[i], r1[i], r1[ni]))
    last_r = rings[-1]
    for i in range(segs):
        ni = (i + 1) % segs
        if height >= 0:
            bm.faces.new((last_r[i], last_r[ni], tip_v))
        else:
            bm.faces.new((last_r[ni], last_r[i], tip_v))
    if height >= 0:
        bm.faces.new(list(reversed(rings[0])))
    else:
        bm.faces.new(rings[0])
    return _finish_mesh(name, bm, col, mat)


def make_rock_boulder(name, col, mat, cx, cy, cz, rx, ry, rz, seed=1):
    """Faceted stylized boulder using subdivided icosphere displaced deterministically."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        d = 0.78 + 0.36 * abs(math.sin(nx * 2.7 + seed) * math.cos(ny * 2.3 - seed * 0.5))
        d *= rng.uniform(0.86, 1.12)
        z_mod = nz * rz * d
        if nz < -0.3:
            z_mod *= 0.65  # Slightly flatter resting base
        v.co = Vector((cx + nx * rx * d, cy + ny * ry * d, cz + z_mod))
    return _finish_mesh(name, bm, col, mat)


def make_ring_shaft(
    name,
    col,
    mat,
    cx,
    cy,
    r_inner_bot,
    r_inner_top,
    r_outer_bot,
    r_outer_top,
    z_bot,
    z_top,
    segs=24,
    jitter_outer=0.14,
    jitter_inner=0.06,
    seed=7,
):
    """Hollow rocky crater shaft ring: strictly open inside."""
    rng = random.Random(seed)
    bm = bmesh.new()
    z_levels = [z_bot, z_bot + (z_top - z_bot) * 0.36, z_bot + (z_top - z_bot) * 0.72, z_top]
    inner_rings = []
    outer_rings = []
    for li, z in enumerate(z_levels):
        t = li / float(len(z_levels) - 1)
        ri = r_inner_bot * (1.0 - t) + r_inner_top * t
        ro = r_outer_bot * (1.0 - t) + r_outer_top * t
        in_r = []
        out_r = []
        for i in range(segs):
            ang = (2.0 * math.pi * i) / segs
            ca, sa = math.cos(ang), math.sin(ang)
            ji = 1.0 + jitter_inner * math.sin(ang * 5.0 + seed) + rng.uniform(-jitter_inner * 0.45, jitter_inner * 0.45)
            jo = 1.0 + jitter_outer * math.sin(ang * 4.0 + seed * 1.3) + rng.uniform(-jitter_outer * 0.45, jitter_outer * 0.45)
            in_r.append(bm.verts.new((cx + ca * ri * ji, cy + sa * ri * ji, z)))
            out_r.append(bm.verts.new((cx + ca * ro * jo, cy + sa * ro * jo, z)))
        inner_rings.append(in_r)
        outer_rings.append(out_r)

    for li in range(len(z_levels) - 1):
        ir0, ir1 = inner_rings[li], inner_rings[li + 1]
        or0, or1 = outer_rings[li], outer_rings[li + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            # Outer wall
            bm.faces.new((or0[i], or0[ni], or1[ni], or1[i]))
            # Inner wall (facing inward into shaft)
            bm.faces.new((ir0[ni], ir0[i], ir1[i], ir1[ni]))

    # Top flat rim cap
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new((inner_rings[-1][i], outer_rings[-1][i], outer_rings[-1][ni], inner_rings[-1][ni]))
    # Bottom ring cap
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new((outer_rings[0][i], inner_rings[0][i], inner_rings[0][ni], outer_rings[0][ni]))
    return _finish_mesh(name, bm, col, mat)


# ---------------------------------------------------------------------------
# MOUNTAIN TERRAIN SECTIONS
# ---------------------------------------------------------------------------
def build_floating_underside(col, mats):
    """Tapered jagged floating rocky underside plunging down to Z = -18.0."""
    # Upper structural bedrock belly bridging full island footprint
    make_faceted_tier(
        "Under_Belly_Upper", col, mats["rock_mid"],
        0.5, -1.0, 26.5, 20.5, 22.8, 17.5, -0.3, -5.8,
        segs=18, jitter=0.14, mid_bulge=0.04, seed=101, z_rings=3
    )
    # Mid stratified taper
    make_faceted_tier(
        "Under_Belly_Mid", col, mats["rock_dark"],
        0.5, -0.5, 21.8, 16.8, 12.2, 9.6, -4.8, -11.8,
        segs=16, jitter=0.18, mid_bulge=-0.04, seed=102, z_rings=3
    )
    # Core deep plunging jagged spire (exact tip at Z = -18.0!)
    make_jagged_spire(
        "Under_Core_Spire_Main", col, mats["rock_dark"],
        0.0, -1.0, -9.2, -18.0, 10.5, 8.6,
        segs=9, lean_x=0.6, lean_y=-0.8, seed=103, ridges=4
    )
    # Secondary jagged hanging fangs surrounding core (NO smooth cones)
    fangs = [
        ("Under_Fang_L1", -13.5, -9.5, -2.5, -13.2, 5.8, 5.0, -1.0, -0.8, 201),
        ("Under_Fang_L2", -19.8, -7.8, -1.2, -11.8, 5.2, 4.6, -1.4, 0.2, 202),
        ("Under_Fang_L3", -16.2, 4.0, -1.5, -12.6, 6.2, 5.6, -0.9, 1.0, 203),
        ("Under_Fang_R1", 13.8, -10.2, -2.5, -13.6, 6.0, 5.2, 0.9, -0.7, 204),
        ("Under_Fang_R2", 21.0, -8.5, -1.2, -11.2, 5.2, 4.8, 1.2, -0.2, 205),
        ("Under_Fang_R3", 16.8, 5.2, -1.8, -12.8, 6.0, 5.4, 1.0, 0.9, 206),
        ("Under_Fang_Front", -0.5, -14.8, -1.8, -12.2, 6.8, 4.8, 0.0, -1.4, 207),
        ("Under_Fang_BackL", -8.5, 11.2, -2.5, -14.2, 6.4, 5.6, -0.6, 1.2, 208),
        ("Under_Fang_BackR", 7.8, 12.0, -2.5, -14.6, 6.6, 5.8, 0.7, 1.1, 209),
        ("Under_Fang_MidL", -7.5, -3.5, -8.2, -16.2, 5.4, 4.6, -0.5, -0.5, 210),
        ("Under_Fang_MidR", 7.2, -2.8, -8.2, -16.0, 5.2, 4.6, 0.6, -0.4, 211),
        ("Under_Fang_RearC", 0.0, 14.8, -3.5, -15.4, 6.5, 5.2, 0.2, 1.4, 212),
    ]
    for name, cx, cy, zb, zt, rx, ry, lx, ly, sd in fangs:
        mat = mats["rock_mid"] if sd % 3 == 0 else mats["rock_dark"]
        make_jagged_spire(name, col, mat, cx, cy, zb, zt, rx, ry, segs=7, lean_x=lx, lean_y=ly, seed=sd, ridges=3)

    # Extra faceted bedrock strata ledges clinging around underside edge
    edge_crags = [
        ("Under_Strata_FL", -9.5, -17.5, -0.6, -4.8, 4.2, 3.2, 301),
        ("Under_Strata_FR", 9.8, -16.8, -0.6, -4.8, 4.2, 3.2, 302),
        ("Under_Strata_W", -24.5, -3.5, 0.5, -4.8, 4.5, 5.5, 303),
        ("Under_Strata_E", 25.0, -5.0, 0.4, -4.8, 4.5, 5.2, 304),
        ("Under_Strata_NW", -17.0, 12.5, 0.5, -5.2, 6.0, 5.0, 305),
        ("Under_Strata_NE", 16.5, 13.5, 0.5, -5.2, 6.0, 5.0, 306),
    ]
    for name, cx, cy, zt, zb, rx, ry, sd in edge_crags:
        make_faceted_tier(name, col, mats["rock_warm"], cx, cy, rx, ry, rx * 0.7, ry * 0.7, zt, zb, segs=9, jitter=0.20, seed=sd, z_rings=2)


def build_cloning_bay_apron(col, mats):
    """Exact flat deck: X in [-8.8, 8.8], Y in [-21.6, -8.5], top strictly at Z = 0.0."""
    make_beveled_box(
        "CloningBay_Apron_Deck", col, mats["stone_deck"],
        -8.8, 8.8, -21.6, -8.5, 0.0, -0.85,
        bevel=0.18, segments=1,
    )
    # Thick carved rock foundation underneath apron
    make_beveled_box(
        "CloningBay_Apron_Base", col, mats["stone_trim"],
        -9.1, 9.1, -21.9, -8.2, -0.75, -2.4,
        bevel=0.35, segments=1,
    )
    make_faceted_tier(
        "CloningBay_Foundation_Rock", col, mats["rock_mid"],
        0.0, -14.8, 10.6, 7.6, 8.4, 5.8, -2.0, -7.2,
        segs=12, jitter=0.16, seed=320, z_rings=2
    )
    # Front-left rock shoulder supporting Gate_T1_Pad (-9.2, -16.8, 0.3)
    make_beveled_box(
        "Gate_T1_Pad_Shelf", col, mats["stone_trim"],
        -10.9, -8.2, -18.3, -15.2, 0.3, -2.8,
        bevel=0.22, segments=1,
    )
    # Stepped carved retaining wall rising behind the Cloning Bay toward the central cliff
    make_faceted_tier(
        "CloningBay_Back_Cliff", col, mats["rock_mid"],
        0.0, -7.6, 10.8, 3.8, 11.8, 4.4, 6.2, -0.5,
        segs=12, jitter=0.14, seed=322, z_rings=3
    )


def build_amethyst_vault_cave(col, mats):
    """
    Amethyst Vault cave floor at (-20.0, -8.0, 2.0), wide open on -Y front face!
    Covers all 3 Vault buttons at Y in [-11.4, -10.8], X in [-22.8, -16.8].
    """
    cx, cy, fz = ANCHORS["amethyst_vault"]["center"]
    # Flat floor slab & deep support rock
    make_beveled_box(
        "AmethystVault_Floor", col, mats["cave_floor_amethyst"],
        -27.2, -13.4, -13.2, -1.8, fz, fz - 1.2,
        bevel=0.25, segments=1,
    )
    make_faceted_tier(
        "AmethystVault_Floor_Rock", col, mats["rock_mid"],
        cx, cy + 0.3, 8.2, 6.4, 6.8, 5.2, fz - 0.8, -6.4,
        segs=12, jitter=0.16, seed=401, z_rings=3
    )
    # Carved grass rim lip along the outer left/front-left apron edge
    make_grass_cap(
        "AmethystVault_RimGrass_L", col, mats["grass_top"], mats["rock_mid"],
        -26.8, -9.2, 2.2, 3.8, fz + 0.2, skirt_depth=2.8, segs=10, jitter=0.16, seed=402
    )
    # Rear cave wall (+Y side, behind the vault door & crystals)
    make_faceted_tier(
        "AmethystVault_RearWall", col, mats["rock_dark"],
        -20.2, -2.0, 7.6, 2.8, 8.0, 3.2, 13.8, fz - 0.4,
        segs=12, jitter=0.15, seed=403, z_rings=3
    )
    # Left flanking cave buttress (leaves wide front opening!)
    make_faceted_tier(
        "AmethystVault_Pillar_L", col, mats["rock_mid"],
        -26.2, -7.2, 2.6, 4.4, 3.0, 4.8, 13.6, fz - 0.4,
        segs=10, jitter=0.18, seed=404, z_rings=3
    )
    # Right flanking cave buttress (kept slightly recessed so Vault_Unlock is clear)
    make_faceted_tier(
        "AmethystVault_Pillar_R", col, mats["rock_mid"],
        -13.9, -5.8, 2.2, 3.4, 2.6, 3.8, 12.2, fz - 0.4,
        segs=10, jitter=0.18, seed=405, z_rings=3
    )
    # Overhanging sculpted rocky brow roof above cave (clear Z = 2.0..9.2 on -Y front!)
    make_faceted_tier(
        "AmethystVault_Roof_Overhang", col, mats["rock_warm"],
        -20.2, -6.2, 7.8, 4.8, 7.2, 3.9, 13.9, 9.2,
        segs=12, jitter=0.16, seed=406, z_rings=2
    )


def build_bio_foundry_cave(col, mats):
    """
    Bio-Foundry cave floor at (19.0, -8.0, 1.6), wide open on -Y front face!
    Also supports Right Landing Pad at (25.5, -16.2, 1.6) & all 4 Bio buttons.
    """
    cx, cy, fz = ANCHORS["bio_foundry"]["center"]
    make_beveled_box(
        "BioFoundry_Floor", col, mats["cave_floor_bio"],
        12.8, 27.0, -13.6, -1.8, fz, fz - 1.2,
        bevel=0.25, segments=1,
    )
    make_faceted_tier(
        "BioFoundry_Floor_Rock", col, mats["rock_mid"],
        cx + 0.5, cy + 0.2, 8.6, 6.8, 7.2, 5.4, fz - 0.8, -6.4,
        segs=12, jitter=0.16, seed=451, z_rings=3
    )
    # Spur terrace supporting Right Landing Pad (25.5, -16.2, 1.6) & Bio_PadUnlock (22.8, -14.8, 1.6)
    make_faceted_tier(
        "RightLandingPad_Terrace", col, mats["rock_mid"],
        24.6, -15.4, 5.2, 4.6, 3.8, 3.4, fz, -5.8,
        segs=10, jitter=0.14, seed=452, z_rings=3
    )
    make_grass_cap(
        "BioFoundry_OuterGrass_R", col, mats["grass_alt"], mats["rock_mid"],
        26.8, -10.8, 3.2, 4.2, fz + 0.15, skirt_depth=2.8, segs=12, jitter=0.14, seed=453
    )
    # Rear cave wall (+Y)
    make_faceted_tier(
        "BioFoundry_RearWall", col, mats["rock_dark"],
        19.6, -2.0, 7.8, 2.8, 8.2, 3.2, 10.7, fz - 0.4,
        segs=12, jitter=0.15, seed=454, z_rings=3
    )
    # Left buttress (kept back at Y ~ -5.8 so Bio_Bridge button & bridge entry stay clear)
    make_faceted_tier(
        "BioFoundry_Pillar_L", col, mats["rock_mid"],
        13.2, -5.8, 2.2, 3.4, 2.6, 3.8, 10.4, fz - 0.4,
        segs=10, jitter=0.18, seed=455, z_rings=3
    )
    # Right buttress
    make_faceted_tier(
        "BioFoundry_Pillar_R", col, mats["rock_mid"],
        25.8, -6.4, 2.4, 4.0, 2.9, 4.4, 10.6, fz - 0.4,
        segs=10, jitter=0.18, seed=456, z_rings=3
    )
    # Cave roof overhang supporting Volcanic Ridge above (open front Z = 1.6..8.2!)
    make_faceted_tier(
        "BioFoundry_Roof_Overhang", col, mats["rock_warm"],
        19.8, -6.2, 7.8, 4.4, 7.2, 3.6, 10.6, 8.2,
        segs=12, jitter=0.16, seed=457, z_rings=2
    )


def build_central_crater(col, mats):
    """
    Central Crater vertical rocky shaft at (0.0, 3.5), floor_z = 4.5, rim_z = 11.8, radius = 8.2.
    Deep carved recessed rocky basin — NO solid floor blocking inside above Z = 4.5!
    """
    cx, cy, _ = ANCHORS["central_crater"]["center"]
    fz = ANCHORS["central_crater"]["floor_z"]
    rz = ANCHORS["central_crater"]["rim_z"]
    rad = ANCHORS["central_crater"]["radius"]

    # Deep solid basin floor strictly at Z = 4.5 (extends down to underside)
    make_faceted_tier(
        "CentralCrater_BasinFloor", col, mats["rock_dark"],
        cx, cy, rad + 0.8, rad + 0.8, rad + 1.8, rad + 1.8, fz, -5.8,
        segs=20, jitter=0.06, seed=501, z_rings=2
    )
    # Hollow vertical rocky ring shaft wall (open inside!)
    make_ring_shaft(
        "CentralCrater_ShaftWall", col, mats["rock_mid"],
        cx, cy,
        r_inner_bot=rad - 0.55,
        r_inner_top=rad + 0.15,
        r_outer_bot=rad + 4.4,
        r_outer_top=rad + 3.4,
        z_bot=fz - 0.8,
        z_top=rz,
        segs=24,
        jitter_outer=0.12,
        jitter_inner=0.05,
        seed=502,
    )
    # Lower outer buttress rock linking crater shaft cleanly down to lower tiers
    make_ring_shaft(
        "CentralCrater_OuterButtress", col, mats["rock_warm"],
        cx, cy,
        r_inner_bot=rad + 0.2,
        r_inner_top=rad + 0.4,
        r_outer_bot=rad + 6.2,
        r_outer_top=rad + 4.2,
        z_bot=1.5,
        z_top=8.8,
        segs=18,
        jitter_outer=0.16,
        jitter_inner=0.05,
        seed=503,
    )
    # Front -Y viewing ledge lip at exact Z = 11.8 so Crater Rim buttons
    # (-5.6,-1.2), (0.0,-2.0), (5.6,-1.2) sit flush on solid carved rock while center stays open!
    make_beveled_box(
        "CentralCrater_FrontRimLedge", col, mats["stone_trim"],
        -6.9, 6.9, -3.4, -0.3, rz, rz - 1.35,
        bevel=0.22, segments=1,
    )
    # Slight tapered rock bracket under front rim ledge so it reads carved into the wall
    make_faceted_tier(
        "CentralCrater_FrontRimCorbel", col, mats["rock_mid"],
        0.0, -3.4, 7.6, 2.6, 5.4, 1.8, rz - 1.2, 6.4,
        segs=10, jitter=0.10, seed=504, z_rings=2
    )
    # Side grass rims along crater left/right upper shoulders
    make_grass_cap(
        "Crater_ShoulderGrass_L", col, mats["grass_top"], mats["rock_mid"],
        -11.2, 4.8, 3.8, 4.8, rz + 0.1, skirt_depth=2.6, segs=12, jitter=0.12, seed=505
    )
    make_grass_cap(
        "Crater_ShoulderGrass_R", col, mats["grass_top"], mats["rock_mid"],
        11.2, 3.5, 3.6, 4.6, rz + 0.1, skirt_depth=2.6, segs=12, jitter=0.12, seed=506
    )


def build_wind_armory_plateau(col, mats):
    """Wind Armory grass plateau at (-19.2, 3.8, 13.8), radius ~ 6.2."""
    cx, cy, fz = ANCHORS["wind_armory"]["center"]
    # Supporting cliff massif rising from above Amethyst Vault up to Z = 13.8
    make_faceted_tier(
        "WindArmory_Cliff_Core", col, mats["rock_mid"],
        cx, cy, 6.8, 6.6, 8.2, 7.6, fz - 0.5, 8.4,
        segs=14, jitter=0.14, seed=601, z_rings=3
    )
    make_faceted_tier(
        "WindArmory_Cliff_Lower", col, mats["rock_dark"],
        cx - 0.4, cy + 1.2, 7.8, 7.0, 8.4, 7.4, 9.4, 1.0,
        segs=12, jitter=0.16, seed=602, z_rings=3
    )
    # Thick beveled grass cap strictly at Z = 13.8 (extended slightly forward for Wind_Mill1/2!)
    make_grass_cap(
        "WindArmory_Plateau", col, mats["grass_top"], mats["rock_warm"],
        cx, cy - 0.4, 6.6, 6.8, fz, skirt_depth=3.0, segs=16, jitter=0.10, seed=603
    )
    # Flat dirt pad patch slightly flush (no Z-fight: -0.002? Better to make a recessed/flush cap under windmills)
    # Keep top exact Z = 13.8 by using a crisp grass plateau without overlapping coplanar faces.


def build_obsidian_fortress_terrace(col, mats):
    """Obsidian Fortress rocky terrace at (13.2, 8.2, 15.8)."""
    cx, cy, fz = ANCHORS["obsidian_fortress"]["center"]
    make_beveled_box(
        "ObsidianFortress_Deck", col, mats["rock_obsidian"],
        7.8, 18.8, 3.6, 13.6, fz, fz - 1.4,
        bevel=0.45, segments=1,
    )
    make_faceted_tier(
        "ObsidianFortress_Cliff_Upper", col, mats["rock_obsidian"],
        cx, cy, 7.2, 6.6, 8.4, 7.8, fz - 0.8, 9.2,
        segs=14, jitter=0.16, seed=651, z_rings=3
    )
    make_faceted_tier(
        "ObsidianFortress_Cliff_Lower", col, mats["rock_dark"],
        cx + 0.8, cy + 0.6, 8.2, 7.4, 8.8, 7.8, 10.2, 2.0,
        segs=12, jitter=0.16, seed=652, z_rings=3
    )
    # Small accent grass shelves along rear-right rim of fortress cliff
    make_grass_cap(
        "ObsidianFortress_RearGrass", col, mats["grass_alt"], mats["rock_dark"],
        17.8, 12.2, 4.4, 4.0, 14.2, skirt_depth=3.0, segs=12, jitter=0.14, seed=653
    )


def build_volcanic_ridge_shelf(col, mats):
    """
    Volcanic Ridge shelf at (18.8, 0.5, 10.6) extending toward (26.2, -4.8, 10.6).
    Covers volcanic_spire, Art_Cannon3, Art_Cannon4, and CANNON_POSITIONS[3].
    """
    vx, vy, fz = ANCHORS["volcanic_spire"]["center"]
    make_faceted_tier(
        "VolcanicRidge_MainShelf", col, mats["rock_obsidian"],
        vx, vy, 5.6, 5.2, 6.2, 5.8, fz, 5.2,
        segs=12, jitter=0.15, seed=701, z_rings=3
    )
    # Diagonal extension shelf out to (26.2, -4.8, 10.6)
    make_faceted_tier(
        "VolcanicRidge_LowerSpur", col, mats["rock_obsidian"],
        23.4, -3.6, 5.6, 4.8, 4.6, 4.2, fz, 7.4,
        segs=12, jitter=0.14, seed=702, z_rings=2
    )
    # Subtle glowing lava seam fissures sculpted into the ridge
    make_faceted_tier(
        "VolcanicRidge_LavaSeam_A", col, mats["rock_lava_seam"],
        17.6, 3.2, 1.8, 0.55, 1.4, 0.45, 13.8, 10.55,
        segs=6, jitter=0.15, rot_z=math.radians(-42), seed=703, z_rings=2
    )
    make_faceted_tier(
        "VolcanicRidge_LavaSeam_B", col, mats["rock_lava_seam"],
        21.2, -1.6, 2.2, 0.35, 1.8, 0.30, fz + 0.02, fz - 0.15,
        segs=6, jitter=0.15, rot_z=math.radians(-35), seed=704, z_rings=1
    )
    # Jagged volcanic rock ridges framing the rear/side of the ridge
    for i, (rx, ry, zt, rad_x, rad_y, sd) in enumerate([
        (16.2, 2.8, 14.8, 2.2, 2.0, 710),
        (17.8, 4.4, 15.6, 2.4, 2.0, 711),
        (24.4, 1.8, 13.2, 2.1, 1.8, 712),
    ]):
        make_jagged_spire(
            f"Volcanic_Crag_{i}", col, mats["rock_obsidian"],
            rx, ry, fz - 0.6, zt, rad_x, rad_y, segs=6, lean_x=0.25, lean_y=-0.15, seed=sd, ridges=3
        )


def build_summit_astrolabe_dais(col, mats):
    """Summit Astrolabe dais base at (0.0, 11.5, 21.8)."""
    cx, cy, fz = ANCHORS["summit_astrolabe"]["center"]
    # Stepped summit mountain core rising behind central crater
    make_faceted_tier(
        "Summit_Core_Upper", col, mats["rock_warm"],
        cx, cy + 1.0, 7.6, 6.2, 10.6, 8.2, fz - 0.4, 14.6,
        segs=16, jitter=0.13, seed=751, z_rings=3
    )
    make_faceted_tier(
        "Summit_Core_Mid", col, mats["rock_mid"],
        cx, cy + 1.5, 11.2, 8.8, 14.8, 10.4, 15.6, 7.8,
        segs=16, jitter=0.15, seed=752, z_rings=3
    )
    # Thick beveled grass summit cap strictly at Z = 21.8 (covers Astro buttons at Y=9.6..15.2!)
    make_grass_cap(
        "Summit_Astrolabe_Plateau", col, mats["grass_top"], mats["rock_warm"],
        cx, cy + 0.6, 6.6, 5.8, fz, skirt_depth=2.8, segs=16, jitter=0.09, seed=753
    )


def build_rear_360_and_peaks(col, mats):
    """
    Full 360° rear (+Y) completion: broad stepped grass terrace shoulders blended into cliffs
    and tapered jagged upward-pointing rocky summit peaks framing behind the Astrolabe.
    """
    # Rear massif anchoring left, center, and right back slopes down to underside
    make_faceted_tier(
        "Rear_Massif_Center", col, mats["rock_mid"],
        0.0, 15.8, 16.5, 9.2, 18.8, 10.5, 13.5, -3.5,
        segs=16, jitter=0.15, seed=801, z_rings=3
    )
    make_faceted_tier(
        "Rear_Massif_Left", col, mats["rock_mid"],
        -13.8, 13.4, 9.8, 8.4, 11.4, 9.2, 14.8, -1.8,
        segs=14, jitter=0.16, seed=802, z_rings=3
    )
    make_faceted_tier(
        "Rear_Massif_Right", col, mats["rock_dark"],
        13.2, 14.8, 9.4, 7.8, 11.0, 8.8, 13.6, -1.8,
        segs=14, jitter=0.16, seed=803, z_rings=3
    )

    # Thick beveled grass terrace caps around rear (NEVER thin floating green pancakes!)
    rear_terraces = [
        ("Rear_Grass_NW_High", -10.8, 12.6, 6.2, 4.8, 16.4, 3.6, 811, mats["grass_top"]),
        ("Rear_Grass_NW_Low", -18.5, 11.8, 5.4, 4.6, 12.6, 3.4, 812, mats["grass_alt"]),
        ("Rear_Grass_N_Mid", -2.5, 19.8, 8.4, 4.8, 15.2, 3.8, 813, mats["grass_top"]),
        ("Rear_Grass_NE_Mid", 8.8, 18.8, 6.6, 4.6, 13.8, 3.5, 814, mats["grass_alt"]),
        ("Rear_Grass_NE_Low", 18.5, 15.8, 5.2, 4.2, 10.6, 3.2, 815, mats["grass_top"]),
    ]
    for name, cx, cy, rx, ry, zt, sk, sd, gm in rear_terraces:
        make_grass_cap(name, col, gm, mats["rock_mid"], cx, cy, rx, ry, zt, skirt_depth=sk, segs=12, jitter=0.13, seed=sd)

    # Tapered jagged upward-pointing rocky summit peaks framing behind Astrolabe (Y ~ 16.8..21.5)
    peaks = [
        ("Summit_Peak_CenterL", -5.2, 17.8, 14.8, 29.8, 4.4, 3.8, -0.8, 0.8, 851, mats["rock_warm"]),
        ("Summit_Peak_CenterR", 5.6, 17.4, 14.8, 28.6, 4.2, 3.6, 0.9, 0.7, 852, mats["rock_mid"]),
        ("Summit_Peak_BackTall", -0.6, 20.6, 13.8, 31.2, 4.6, 4.0, -0.3, 1.0, 853, mats["rock_warm"]),
        ("Summit_Peak_LeftShoulder", -10.8, 16.6, 14.2, 24.4, 3.8, 3.2, -1.2, 0.5, 854, mats["rock_mid"]),
        ("Summit_Peak_RightShoulder", 10.6, 16.2, 13.6, 23.2, 3.8, 3.2, 1.1, 0.6, 855, mats["rock_obsidian"]),
        ("Summit_Peak_FarLeft", -15.4, 14.4, 12.0, 19.6, 3.2, 2.8, -0.8, 0.4, 856, mats["rock_mid"]),
    ]
    for name, cx, cy, zb, zt, rx, ry, lx, ly, sd, mat in peaks:
        make_jagged_spire(name, col, mat, cx, cy, zb, zt, rx, ry, segs=7, lean_x=lx, lean_y=ly, seed=sd, ridges=3)


def build_gate_pad_supports(col, mats):
    """Ensures every gate upgrade pad (T2-T5) sits on a solid rock shoulder."""
    pads = [
        ("Gate_T2_Pad_Rock", -12.6, -5.8, 5.6, 1.8, 2.0, 901),
        ("Gate_T3_Pad_Rock", 11.4, -3.6, 9.0, 1.9, 2.2, 902),
        ("Gate_T4_Pad_Rock", -13.2, 2.2, 13.4, 1.9, 2.2, 903),
        ("Gate_T5_Pad_Rock", -9.8, 10.6, 18.8, 1.9, 2.2, 904),
    ]
    for name, cx, cy, zt, rx, ry, sd in pads:
        make_faceted_tier(name, col, mats["rock_mid"], cx, cy, rx, ry, rx * 1.25, ry * 1.25, zt, zt - 3.6, segs=10, jitter=0.10, seed=sd, z_rings=2)


# ---------------------------------------------------------------------------
# FOLIAGE (24 varied layered pine trees + boulders + grass tufts)
# ---------------------------------------------------------------------------
def _is_clear_for_foliage(x, y, z, min_btn=2.2, min_gate=2.8, min_path=2.0):
    # Keep Cloning Bay apron & front camera sightline clear
    if -9.4 <= x <= 9.4 and -22.2 <= y <= -8.0 and z < 3.0:
        return False
    # Keep Amethyst Vault front mouth open
    if -25.5 <= x <= -14.2 and -14.5 <= y <= -6.0 and z < 10.0:
        return False
    # Keep Bio-Foundry front mouth open
    if 13.5 <= x <= 25.0 and -14.8 <= y <= -6.0 and z < 9.5:
        return False
    # Keep inside Central Crater shaft clear
    if math.hypot(x - 0.0, y - 3.5) < 8.6 and z < 14.0:
        return False
    # Keep Summit Astrolabe dais center clear
    if math.hypot(x - 0.0, y - 11.5) < 4.9 and z > 19.5:
        return False
    # Keep cannons clear
    for cx, cy, cz in CANNON_POSITIONS:
        if math.hypot(x - cx, y - cy) < 2.2 and abs(z - cz) < 3.0:
            return False
    # Keep every button clear
    for _, bx, by, bz, _, br in FLOOR_BUTTONS:
        if math.hypot(x - bx, y - by) < (min_btn + br) and abs(z - bz) < 3.5:
            return False
    # Keep every tier gate clear
    for g in TIER_GATES:
        gx, gy, gz = g["pos"]
        if math.hypot(x - gx, y - gy) < min_gate and abs(z - gz) < 4.0:
            return False
    # Keep spiral path & right bridge clear
    for wx, wy, wz, _ in SPIRAL_PATH:
        if math.hypot(x - wx, y - wy) < min_path and abs(z - wz) < 3.5:
            return False
    for wx, wy, wz in RIGHT_BRIDGE_PATH:
        if math.hypot(x - wx, y - wy) < min_path and abs(z - wz) < 3.5:
            return False
    return True


def make_pine_tree(name, col, mats, x, y, z, height=3.4, radius=1.15, tilt_x=0.0, tilt_y=0.0, tiers=3, seed=1):
    rng = random.Random(seed)
    bm = bmesh.new()
    # Tapered hexagonal trunk (material index 0)
    trunk_h = height * 0.34
    t_r0 = radius * 0.17
    t_r1 = radius * 0.10
    segs = 6
    b0 = [bm.verts.new((math.cos(2 * math.pi * i / segs) * t_r0, math.sin(2 * math.pi * i / segs) * t_r0, -0.15)) for i in range(segs)]
    b1 = [bm.verts.new((math.cos(2 * math.pi * i / segs) * t_r1, math.sin(2 * math.pi * i / segs) * t_r1, trunk_h)) for i in range(segs)]
    for i in range(segs):
        ni = (i + 1) % segs
        f = bm.faces.new((b0[i], b0[ni], b1[ni], b1[i]))
        f.material_index = 0
    f_bot = bm.faces.new(list(reversed(b0)))
    f_bot.material_index = 0

    # Layered flared pine canopy tiers (material index 1)
    canopy_segs = 7
    tier_start = height * 0.22
    tier_span = height * 0.78
    for ti in range(tiers):
        tf = ti / float(tiers)
        z0 = tier_start + tier_span * (tf * 0.68)
        z1 = tier_start + tier_span * (tf * 0.68 + (0.48 if tiers == 3 else 0.42))
        if ti == tiers - 1:
            z1 = height
        r_out = radius * (1.08 - tf * 0.34)
        rot = rng.uniform(0.0, 2.0 * math.pi)
        ring_bot = []
        ring_in = []
        for i in range(canopy_segs):
            ang = rot + (2.0 * math.pi * i) / canopy_segs
            r_j = r_out * rng.uniform(0.88, 1.12)
            ring_bot.append(bm.verts.new((math.cos(ang) * r_j, math.sin(ang) * r_j, z0 + rng.uniform(-0.08, 0.08))))
            ring_in.append(bm.verts.new((math.cos(ang) * r_j * 0.24, math.sin(ang) * r_j * 0.24, z0 + 0.08)))
        apex = bm.verts.new((rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), z1))
        for i in range(canopy_segs):
            ni = (i + 1) % canopy_segs
            f1 = bm.faces.new((ring_bot[i], ring_bot[ni], apex))
            f1.material_index = 1
            f2 = bm.faces.new((ring_bot[ni], ring_bot[i], ring_in[i], ring_in[ni]))
            f2.material_index = 1

    # Transform to world position with slight natural tilt
    mat_xf = Matrix.Translation((x, y, z)) @ Matrix.Rotation(tilt_x, 4, "X") @ Matrix.Rotation(tilt_y, 4, "Y")
    bmesh.ops.transform(bm, matrix=mat_xf, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    pine_mat = [mats["pine_dark"], mats["pine_mid"], mats["pine_light"]][seed % 3]
    obj.data.materials.append(mats["trunk"])
    obj.data.materials.append(pine_mat)
    link_to_collection(obj, col)
    set_flat(obj)
    return obj


def make_grass_tuft(name, col, mat, x, y, z, scale=1.0, seed=1):
    rng = random.Random(seed)
    bm = bmesh.new()
    blades = 5
    for i in range(blades):
        ang = (2.0 * math.pi * i) / blades + rng.uniform(-0.3, 0.3)
        h = rng.uniform(0.45, 0.85) * scale
        w = 0.14 * scale
        lean = rng.uniform(0.18, 0.42) * scale
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = -sa * w, ca * w
        v0 = bm.verts.new((-px, -py, -0.05))
        v1 = bm.verts.new((px, py, -0.05))
        v2 = bm.verts.new((ca * lean, sa * lean, h))
        bm.faces.new((v0, v1, v2))
    bmesh.ops.transform(bm, matrix=Matrix.Translation((x, y, z)), verts=bm.verts)
    return _finish_mesh(name, bm, col, mat)


def build_foliage(col, mats):
    """Places 24 varied stylized pine trees + boulders + grass tufts cleanly across terraces."""
    pine_candidates = [
        # Left Wind Armory outer rear/left rim (6)
        (-24.4, 2.8, 13.8, 3.6, 1.15),
        (-24.8, 6.2, 13.8, 4.1, 1.28),
        (-22.8, 8.8, 13.8, 3.2, 1.05),
        (-20.2, 9.6, 13.8, 3.8, 1.20),
        (-16.8, 8.6, 13.8, 2.9, 0.96),
        (-24.2, 0.4, 13.8, 2.7, 0.92),
        # Left rear terrace NW_High (4)
        (-14.2, 11.4, 16.4, 4.3, 1.30),
        (-11.8, 13.6, 16.4, 3.7, 1.16),
        (-8.6, 14.8, 16.4, 3.1, 1.02),
        (-15.0, 14.4, 16.4, 3.5, 1.12),
        # Left rear terrace NW_Low (4)
        (-17.8, 10.6, 12.6, 3.8, 1.22),
        (-21.2, 11.8, 12.6, 4.4, 1.34),
        (-19.8, 14.4, 12.6, 3.3, 1.08),
        (-22.8, 13.2, 12.6, 2.9, 0.96),
        # Center-north rear terrace N_Mid (3)
        (-6.8, 20.6, 15.2, 4.2, 1.30),
        (-2.2, 22.0, 15.2, 3.5, 1.12),
        (3.4, 21.4, 15.2, 3.9, 1.20),
        # Right rear terrace NE_Mid (3)
        (6.8, 19.6, 13.8, 3.8, 1.20),
        (11.4, 19.8, 13.8, 4.3, 1.32),
        (13.2, 17.8, 13.8, 3.1, 1.00),
        # Right rear terrace NE_Low & Obsidian rear grass (2)
        (17.2, 14.8, 10.6, 3.6, 1.15),
        (21.2, 15.4, 10.6, 4.0, 1.26),
        # Bio-Foundry outer right grass rim (2)
        (27.8, -10.2, 1.75, 3.0, 1.00),
        (27.2, -12.6, 1.75, 2.5, 0.88),
        # Backup candidates in case any filter out
        (-26.8, -9.6, 2.2, 2.8, 0.95),
        (19.6, 12.8, 14.2, 3.2, 1.04),
    ]

    placed_pines = 0
    for idx, (x, y, z, h, r) in enumerate(pine_candidates):
        if placed_pines >= 24:
            break
        if not _is_clear_for_foliage(x, y, z):
            continue
        rng = random.Random(1200 + idx)
        make_pine_tree(
            f"PineTree_{placed_pines + 1:02d}",
            col,
            mats,
            x, y, z,
            height=h * rng.uniform(0.92, 1.08),
            radius=r * rng.uniform(0.92, 1.08),
            tilt_x=rng.uniform(-0.05, 0.05),
            tilt_y=rng.uniform(-0.05, 0.05),
            tiers=3 if idx % 4 != 0 else 4,
            seed=1200 + idx,
        )
        placed_pines += 1

    # Small faceted rock boulders scattered on terrace edges
    boulder_spots = [
        (-26.4, -8.2, 2.35, 0.95, 0.78, 0.68),
        (-24.6, 1.4, 13.85, 0.88, 0.72, 0.56),
        (-13.8, 7.2, 11.95, 1.05, 0.84, 0.65),
        (12.2, 2.0, 11.95, 0.92, 0.74, 0.58),
        (26.6, -8.8, 1.80, 0.96, 0.82, 0.62),
        (-8.6, 18.8, 15.25, 1.15, 0.92, 0.76),
        (5.6, 18.6, 13.85, 1.08, 0.86, 0.68),
        (19.4, 13.6, 14.25, 0.94, 0.80, 0.62),
        (-16.2, 12.2, 12.65, 0.98, 0.76, 0.64),
        (16.8, 16.4, 10.65, 1.02, 0.85, 0.70),
    ]
    b_idx = 0
    for idx, (x, y, z, rx, ry, rz) in enumerate(boulder_spots):
        if _is_clear_for_foliage(x, y, z, min_btn=1.8, min_gate=2.2, min_path=1.6):
            b_idx += 1
            make_rock_boulder(f"Boulder_{b_idx:02d}", col, mats["boulder"], x, y, z + rz * 0.3, rx, ry, rz, seed=1400 + idx)

    # Stylized grass tufts near terrace edges & tree bases
    tuft_spots = [
        (-23.4, 3.6, 13.8), (-23.6, 7.0, 13.8), (-19.2, 8.8, 13.8),
        (-13.4, 12.2, 16.4), (-10.4, 14.0, 16.4), (-18.6, 11.2, 12.6),
        (-20.4, 13.0, 12.6), (-5.2, 20.0, 15.2), (-0.8, 21.4, 15.2),
        (7.8, 19.2, 13.8), (11.8, 18.4, 13.8), (18.2, 15.0, 10.6),
        (26.8, -11.4, 1.75), (26.2, -9.6, 1.75), (-26.8, -10.2, 2.2),
        (-11.8, 5.2, 11.9), (11.6, 4.2, 11.9), (18.8, 12.2, 14.2),
    ]
    t_idx = 0
    for idx, (x, y, z) in enumerate(tuft_spots):
        if _is_clear_for_foliage(x, y, z, min_btn=1.7, min_gate=2.1, min_path=1.5):
            t_idx += 1
            make_grass_tuft(f"GrassTuft_{t_idx:02d}", col, mats["tuft"], x, y, z, scale=0.85 + (idx % 3) * 0.18, seed=1500 + idx)

    return placed_pines, b_idx, t_idx


# ---------------------------------------------------------------------------
# PUBLIC ENTRYPOINT
# ---------------------------------------------------------------------------
def build():
    mats = build_materials()
    terrain_col = get_or_create_collection("MountainTerrain")
    foliage_col = get_or_create_collection("Foliage")

    build_floating_underside(terrain_col, mats)
    build_cloning_bay_apron(terrain_col, mats)
    build_amethyst_vault_cave(terrain_col, mats)
    build_bio_foundry_cave(terrain_col, mats)
    build_central_crater(terrain_col, mats)
    build_wind_armory_plateau(terrain_col, mats)
    build_obsidian_fortress_terrace(terrain_col, mats)
    build_volcanic_ridge_shelf(terrain_col, mats)
    build_summit_astrolabe_dais(terrain_col, mats)
    build_rear_360_and_peaks(terrain_col, mats)
    build_gate_pad_supports(terrain_col, mats)

    pines, boulders, tufts = build_foliage(foliage_col, mats)
    return {
        "terrain_objects": len(terrain_col.objects),
        "foliage_objects": len(foliage_col.objects),
        "pines": pines,
        "boulders": boulders,
        "tufts": tufts,
    }


def _count_tris(col_name):
    col = bpy.data.collections.get(col_name)
    if not col:
        return 0, 0
    objs = 0
    tris = 0
    for obj in col.objects:
        if obj.type == "MESH":
            objs += 1
            mesh = obj.data
            mesh.calc_loop_triangles()
            tris += len(mesh.loop_triangles)
    return objs, tris


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stats = build()
    os.makedirs(GLB_DIR, exist_ok=True)
    t_path = os.path.join(GLB_DIR, "MountainTerrain.glb")
    f_path = os.path.join(GLB_DIR, "Foliage.glb")
    export_collection_glb("MountainTerrain", t_path)
    export_collection_glb("Foliage", f_path)
    t_objs, t_tris = _count_tris("MountainTerrain")
    f_objs, f_tris = _count_tris("Foliage")
    print(f"[mod_terrain] MountainTerrain: {t_objs} objs, {t_tris} tris -> {t_path}")
    print(f"[mod_terrain] Foliage: {f_objs} objs, {f_tris} tris -> {f_path} (pines={stats['pines']}, boulders={stats['boulders']}, tufts={stats['tufts']})")
