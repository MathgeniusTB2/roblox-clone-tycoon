"""
Swarm Module #14: SkyMaze_Islands
- Craggy faceted floating spire island at ANCHORS["sky_maze_tower"] = (36.5, 17.5, 20.5)
- Ornate 4-tier fantasy stone Sky Maze Tower (buttresses, cornices, recessed arched windows,
  battlement parapet gallery, pitched slate-blue conical roof, gold finial)
- Ornately framed glowing cyan portal ring at ANCHORS["sky_portal"] = (29.8, 12.2, 24.5)
- EXACTLY 4 crisp golden dotted parabolic launch arcs from CANNON_POSITIONS[0..3] muzzles
  converging directly into sky_portal.
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
import sys
import os

MOD_DIR = os.path.dirname(os.path.abspath(__file__))
if MOD_DIR not in sys.path:
    sys.path.insert(0, MOD_DIR)

from layout_spec import (
    ANCHORS, CANNON_POSITIONS, GLB_DIR,
    get_or_create_collection, link_to_collection, make_mat,
    set_flat, set_smooth, export_collection_glb
)

def _add_mesh(name, bm, mat, col, smooth=False):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat:
        obj.data.materials.append(mat)
    link_to_collection(obj, col)
    if smooth:
        set_smooth(obj)
    else:
        set_flat(obj)
    return obj

def _build_spire_island(col, cx, cy, top_z, mats):
    # Faceted tapered floating rock island plunging down to Z = 11.5
    bm = bmesh.new()
    rings = [
        (top_z,      4.9, 12, 0.0),
        (top_z - 1.4, 4.7, 12, 0.2),
        (top_z - 3.6, 3.5, 10, 0.5),
        (top_z - 6.6, 1.9, 8,  0.3),
        (11.5,        0.2, 6,  0.0),
    ]
    vert_rings = []
    for z, r, n, jitter in rings:
        vr = []
        for i in range(n):
            a = 2.0 * math.pi * i / n + (0.12 if z < top_z else 0.0)
            rr = r * (1.0 + 0.14 * math.sin(i * 2.7 + z * 0.4) * (1.0 if r > 0.5 else 0.0))
            vr.append(bm.verts.new((cx + rr * math.cos(a), cy + rr * math.sin(a), z)))
        vert_rings.append(vr)
    # Top cap
    bm.faces.new(vert_rings[0])
    # Side quads/tris
    for k in range(len(vert_rings) - 1):
        r0, r1 = vert_rings[k], vert_rings[k + 1]
        n0, n1 = len(r0), len(r1)
        for i in range(max(n0, n1)):
            v00 = r0[i % n0]
            v01 = r0[(i + 1) % n0]
            v10 = r1[(i * n1 // n0) % n1]
            v11 = r1[((i + 1) * n1 // n0) % n1]
            try:
                if v10 != v11:
                    bm.faces.new((v00, v10, v11, v01))
                else:
                    bm.faces.new((v00, v10, v01))
            except ValueError:
                pass
    _add_mesh("SkyIsland_RockSpire", bm, mats["rock"], col, smooth=False)

    # Thick beveled emerald grass cap flush at Z = 21.5
    bm_g = bmesh.new()
    bmesh.ops.create_cone(
        bm_g, cap_ends=True, cap_tris=False, segments=14,
        radius1=5.15, radius2=4.95, depth=0.75,
        matrix=Matrix.Translation((cx, cy, top_z - 0.375))
    )
    bmesh.ops.bevel(bm_g, geom=list(bm_g.edges), offset=0.14, segments=2, affect="EDGES", clamp_overlap=True)
    _add_mesh("SkyIsland_GrassCap", bm_g, mats["grass"], col, smooth=False)

    # 2 mini stylized pine trees
    for idx, (ox, oy, sc) in enumerate([(-3.5, -2.0, 0.85), (3.4, -2.4, 0.72)]):
        tx, ty, tz = cx + ox, cy + oy, top_z
        bm_t = bmesh.new()
        bmesh.ops.create_cone(
            bm_t, cap_ends=True, segments=6, radius1=0.22 * sc, radius2=0.12 * sc, depth=1.1 * sc,
            matrix=Matrix.Translation((tx, ty, tz + 0.55 * sc))
        )
        _add_mesh(f"SkyIsland_PineTrunk_{idx}", bm_t, mats["wood"], col)
        bm_c = bmesh.new()
        for tier, (hz, rr, hh) in enumerate([(1.15, 1.05, 1.45), (1.95, 0.82, 1.25), (2.65, 0.54, 1.05)]):
            bmesh.ops.create_cone(
                bm_c, cap_ends=True, segments=7, radius1=rr * sc, radius2=0.05 * sc, depth=hh * sc,
                matrix=Matrix.Translation((tx, ty, tz + hz * sc))
            )
        _add_mesh(f"SkyIsland_PineCanopy_{idx}", bm_c, mats["pine"], col)

def _build_tower(col, cx, cy, base_z, mats):
    tiers = [
        (0.0,  3.2, 3.05, 2.85, 8),
        (3.2,  3.1, 2.65, 2.45, 6),
        (6.3,  2.9, 2.28, 2.12, 6),
        (9.2,  2.7, 1.98, 1.90, 6),
    ]
    z = base_z
    for idx, (dz, h, r_bot, r_top, n_win) in enumerate(tiers):
        zt = base_z + dz
        # Main stone drum
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, segments=16, radius1=r_bot, radius2=r_top, depth=h,
            matrix=Matrix.Translation((cx, cy, zt + h * 0.5))
        )
        _add_mesh(f"SkyTower_Tier_{idx+1}", bm, mats["stone"], col, smooth=False)

        # Projecting carved cornice ring
        bm_c = bmesh.new()
        bmesh.ops.create_cone(
            bm_c, cap_ends=True, segments=16, radius1=r_top + 0.24, radius2=r_top + 0.28, depth=0.38,
            matrix=Matrix.Translation((cx, cy, zt + h - 0.12))
        )
        _add_mesh(f"SkyTower_Cornice_{idx+1}", bm_c, mats["trim"], col)

        # Vertical stone buttress ribs (4 cardinal + 4 diagonal on lower tiers)
        n_but = 8 if idx < 2 else 4
        bm_b = bmesh.new()
        for bi in range(n_but):
            ang = 2.0 * math.pi * bi / n_but + (math.pi / 4.0 if n_but == 4 else 0.0)
            br = (r_bot + r_top) * 0.5 + 0.08
            mat_b = (
                Matrix.Translation((cx + br * math.cos(ang), cy + br * math.sin(ang), zt + h * 0.48))
                @ Matrix.Rotation(ang, 4, "Z")
                @ Matrix.Diagonal((0.36, 0.34, h * 0.94, 1.0))
            )
            bmesh.ops.create_cube(bm_b, size=1.0, matrix=mat_b)
        _add_mesh(f"SkyTower_Buttress_{idx+1}", bm_b, mats["trim"], col)

        # Dark recessed arched window niches with faint warm glow
        bm_w = bmesh.new()
        bm_f = bmesh.new()
        for wi in range(n_win):
            ang = 2.0 * math.pi * wi / n_win + 0.25
            wr = (r_bot + r_top) * 0.5 - 0.04
            wz = zt + h * 0.52
            rot_m = Matrix.Rotation(ang, 4, "Z")
            pos_m = Matrix.Translation((cx + wr * math.cos(ang), cy + wr * math.sin(ang), wz))
            bmesh.ops.create_cube(bm_f, size=1.0, matrix=pos_m @ rot_m @ Matrix.Diagonal((0.26, 0.56, 1.05, 1.0)))
            bmesh.ops.create_cube(
                bm_w, size=1.0,
                matrix=Matrix.Translation((cx + (wr + 0.08) * math.cos(ang), cy + (wr + 0.08) * math.sin(ang), wz))
                @ rot_m @ Matrix.Diagonal((0.18, 0.38, 0.82, 1.0))
            )
        _add_mesh(f"SkyTower_WinFrame_{idx+1}", bm_f, mats["dark_stone"], col)
        _add_mesh(f"SkyTower_WinGlow_{idx+1}", bm_w, mats["win_glow"], col)
        z = zt + h

    # Crenellated battlement parapet gallery
    bm_p = bmesh.new()
    bmesh.ops.create_cone(
        bm_p, cap_ends=True, segments=16, radius1=2.25, radius2=2.32, depth=0.55,
        matrix=Matrix.Translation((cx, cy, z + 0.25))
    )
    for mi in range(12):
        ang = 2.0 * math.pi * mi / 12
        mr = 2.18
        bmesh.ops.create_cube(
            bm_p, size=1.0,
            matrix=Matrix.Translation((cx + mr * math.cos(ang), cy + mr * math.sin(ang), z + 0.82))
            @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal((0.36, 0.52, 0.65, 1.0))
        )
    _add_mesh("SkyTower_Parapet", bm_p, mats["trim"], col)

    # Pitched slate-blue conical turret roof + gold finial
    bm_r = bmesh.new()
    bmesh.ops.create_cone(
        bm_r, cap_ends=True, segments=16, radius1=2.45, radius2=0.14, depth=3.7,
        matrix=Matrix.Translation((cx, cy, z + 2.45))
    )
    _add_mesh("SkyTower_ConicalRoof", bm_r, mats["slate_blue"], col)

    bm_fin = bmesh.new()
    bmesh.ops.create_cone(
        bm_fin, cap_ends=True, segments=10, radius1=0.12, radius2=0.04, depth=1.35,
        matrix=Matrix.Translation((cx, cy, z + 4.85))
    )
    bmesh.ops.create_uvsphere(
        bm_fin, u_segments=10, v_segments=8, radius=0.22,
        matrix=Matrix.Translation((cx, cy, z + 5.05))
    )
    _add_mesh("SkyTower_GoldFinial", bm_fin, mats["gold"], col, smooth=True)

def _build_portal(col, center, radius, mats):
    cx, cy, cz = center
    # Portal faces slightly forward-left toward the 4 cannons
    rot_m = Euler((math.radians(90), 0.0, math.radians(-22)), "XYZ").to_matrix().to_4x4()
    base_m = Matrix.Translation((cx, cy, cz)) @ rot_m

    # Ornate segmented stone/gold outer frame ring
    bm_stone = bmesh.new()
    bm_gold = bmesh.new()
    segs = 32
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        am = 0.5 * (a0 + a1)
        seg_m = base_m @ Matrix.Translation((math.cos(am) * (radius + 0.42), math.sin(am) * (radius + 0.42), 0.0)) @ Matrix.Rotation(am, 4, "Z")
        bmesh.ops.create_cube(bm_stone, size=1.0, matrix=seg_m @ Matrix.Diagonal((0.46, 0.52, 0.58, 1.0)))
    # 4 cardinal gold rune brackets
    for bi in range(4):
        am = bi * math.pi * 0.5
        bm_m = base_m @ Matrix.Translation((math.cos(am) * (radius + 0.52), math.sin(am) * (radius + 0.52), 0.0)) @ Matrix.Rotation(am, 4, "Z")
        bmesh.ops.create_cube(bm_gold, size=1.0, matrix=bm_m @ Matrix.Diagonal((0.68, 0.85, 0.72, 1.0)))
    _add_mesh("SkyPortal_OuterStoneFrame", bm_stone, mats["trim"], col)
    _add_mesh("SkyPortal_GoldBrackets", bm_gold, mats["gold"], col)

    # Saturated glowing cyan-blue neon inner ring (torus built from bmesh circles)
    bm_neon = bmesh.new()
    maj_r, min_r = radius, 0.24
    ring_segs, tube_segs = 40, 12
    grid = []
    for i in range(ring_segs):
        th = 2.0 * math.pi * i / ring_segs
        ct, st = math.cos(th), math.sin(th)
        row = []
        for j in range(tube_segs):
            ph = 2.0 * math.pi * j / tube_segs
            rr = maj_r + min_r * math.cos(ph)
            zz = min_r * math.sin(ph)
            pt = base_m @ Vector((rr * ct, rr * st, zz))
            row.append(bm_neon.verts.new(pt))
        grid.append(row)
    for i in range(ring_segs):
        ni = (i + 1) % ring_segs
        for j in range(tube_segs):
            nj = (j + 1) % tube_segs
            bm_neon.faces.new((grid[i][j], grid[ni][j], grid[ni][nj], grid[i][nj]))
    _add_mesh("SkyPortal_CyanRing", bm_neon, mats["portal_neon"], col, smooth=True)

    # Shimmering translucent swirling blue energy disc
    bm_disc = bmesh.new()
    bmesh.ops.create_cone(
        bm_disc, cap_ends=True, segments=32, radius1=radius - 0.12, radius2=radius - 0.12, depth=0.06,
        matrix=base_m
    )
    _add_mesh("SkyPortal_EnergyDisc", bm_disc, mats["portal_disc"], col, smooth=True)

def _build_launch_arcs(col, portal_center, mats):
    target = Vector(portal_center)
    for idx, cpos in enumerate(CANNON_POSITIONS):
        p0 = Vector(cpos) + Vector((0.8, 0.3, 1.35))  # Right out of cannon muzzle
        arc_lift = 10.5 if idx < 2 else 7.8
        n_beads = 24
        bm_beads = bmesh.new()
        pts = []
        for i in range(n_beads + 1):
            t = i / n_beads
            # Smooth quadratic Bezier parabola peaking high toward portal center
            mid = (p0 + target) * 0.5 + Vector((0.0, -0.6, arc_lift))
            pt = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * mid + t ** 2 * target
            pts.append(pt)
            if i % 2 == 1 and i < n_beads:
                r = 0.24 if i < n_beads - 2 else 0.18
                bmesh.ops.create_uvsphere(
                    bm_beads, u_segments=8, v_segments=6, radius=r,
                    matrix=Matrix.Translation(pt)
                )
        _add_mesh(f"LaunchArc_{idx+1}_Beads", bm_beads, mats["arc_gold"], col, smooth=True)

        # Slender faint golden trajectory tube connecting beads
        bm_rib = bmesh.new()
        rib_r = 0.065
        prev_ring = None
        for i, pt in enumerate(pts):
            if i < len(pts) - 1:
                tan = (pts[i + 1] - pt).normalized()
            else:
                tan = (pt - pts[i - 1]).normalized()
            up = Vector((0, 0, 1)) if abs(tan.z) < 0.9 else Vector((1, 0, 0))
            side = tan.cross(up).normalized()
            norm = side.cross(tan).normalized()
            ring = []
            for j in range(6):
                a = 2.0 * math.pi * j / 6
                ring.append(bm_rib.verts.new(pt + (side * math.cos(a) + norm * math.sin(a)) * rib_r))
            if prev_ring is not None:
                for j in range(6):
                    nj = (j + 1) % 6
                    bm_rib.faces.new((prev_ring[j], prev_ring[nj], ring[nj], ring[j]))
            prev_ring = ring
        _add_mesh(f"LaunchArc_{idx+1}_Ribbon", bm_rib, mats["arc_ribbon"], col, smooth=True)

def build():
    col = get_or_create_collection("SkyMaze_Islands")
    mats = {
        "rock":        make_mat("SM_Rock",        (0.36, 0.31, 0.27), roughness=0.88),
        "grass":       make_mat("SM_Grass",       (0.18, 0.56, 0.22), roughness=0.72),
        "wood":        make_mat("SM_Wood",        (0.34, 0.22, 0.13), roughness=0.82),
        "pine":        make_mat("SM_Pine",        (0.12, 0.44, 0.19), roughness=0.74),
        "stone":       make_mat("SM_Stone",       (0.62, 0.61, 0.58), roughness=0.72),
        "trim":        make_mat("SM_Trim",        (0.76, 0.74, 0.68), roughness=0.58),
        "dark_stone":  make_mat("SM_DarkStone",   (0.16, 0.18, 0.22), roughness=0.68),
        "slate_blue":  make_mat("SM_SlateBlue",   (0.18, 0.32, 0.58), roughness=0.48),
        "gold":        make_mat("SM_Gold",        (0.95, 0.74, 0.18), roughness=0.26, metallic=0.88),
        "win_glow":    make_mat("SM_WinGlow",     (1.00, 0.80, 0.36), roughness=0.35, emission_color=(1.0, 0.76, 0.28), emission_strength=1.4),
        "portal_neon": make_mat("SM_PortalNeon",  (0.06, 0.78, 1.00), roughness=0.20, emission_color=(0.06, 0.78, 1.00), emission_strength=2.2),
        "portal_disc": make_mat("SM_PortalDisc",  (0.12, 0.65, 1.00), roughness=0.12, emission_color=(0.10, 0.64, 1.00), emission_strength=1.9, alpha=0.55),
        "arc_gold":    make_mat("SM_ArcGold",     (1.00, 0.82, 0.16), roughness=0.20, emission_color=(1.00, 0.80, 0.14), emission_strength=2.1),
        "arc_ribbon":  make_mat("SM_ArcRibbon",   (1.00, 0.84, 0.26), roughness=0.30, emission_color=(1.00, 0.80, 0.20), emission_strength=1.3, alpha=0.45),
    }

    tc = ANCHORS["sky_maze_tower"]
    cx, cy, _ = tc["center"]
    top_z = tc["floor_z"]
    _build_spire_island(col, cx, cy, top_z, mats)
    _build_tower(col, cx, cy, top_z, mats)

    pc = ANCHORS["sky_portal"]
    _build_portal(col, pc["center"], pc["radius"], mats)
    _build_launch_arcs(col, pc["center"], mats)
    return col

if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    os.makedirs(GLB_DIR, exist_ok=True)
    out = os.path.join(GLB_DIR, "SkyMaze_Islands.glb")
    cnt = export_collection_glb("SkyMaze_Islands", out)
    print(f"[SkyMaze_Islands] Exported {cnt} objects -> {out}")
