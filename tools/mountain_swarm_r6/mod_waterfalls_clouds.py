"""
Swarm Module #2: Waterfalls_Clouds & SatelliteIslets
Builds ONLY the 'Waterfalls_Clouds' collection:
  1. Twin Multi-Layered Curved Waterfalls strictly from layout_spec.WATERFALLS
     (rich azure-blue core, foam edge strips, vertical velocity streak ribs,
      crest foam lip, connecting ledge pools, and billowing splash-mist puffs).
  2. 4 Flanking Satellite Floating Rock Islets strictly from layout_spec.SATELLITE_ISLETS
     (tapered angular faceted rock mass, thick beveled emerald grass cap,
      and 1-2 stylized mini pine trees on each).
  3. Soft Low Volumetric-Style Cloud Banks cradling LOW below the mountain
     underside (Z = -18.0 to -8.0) plus light wispy horizon tufts far left/right.
     NO giant opaque matte white balls behind the Wind Armory or Sky Maze Tower.
"""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix

MODULES_DIR = os.path.dirname(os.path.abspath(__file__))
if MODULES_DIR not in sys.path:
    sys.path.insert(0, MODULES_DIR)

from layout_spec import (
    GLB_DIR,
    WATERFALLS,
    SATELLITE_ISLETS,
    get_or_create_collection,
    link_to_collection,
    make_mat,
    set_flat,
    set_smooth,
    export_collection_glb,
)

COLLECTION_NAME = "Waterfalls_Clouds"


# ---------------------------------------------------------------------------
# MATERIALS
# ---------------------------------------------------------------------------
def _build_materials():
    return {
        "water_core": make_mat(
            "Mat_Waterfall_AzureCore",
            base_color=(0.08, 0.56, 0.96),
            roughness=0.14,
            metallic=0.0,
            emission_color=(0.12, 0.68, 1.00),
            emission_strength=0.45,
            alpha=0.88,
        ),
        "water_pool": make_mat(
            "Mat_Waterfall_Pool",
            base_color=(0.12, 0.66, 0.94),
            roughness=0.12,
            metallic=0.0,
            emission_color=(0.16, 0.72, 0.98),
            emission_strength=0.35,
            alpha=0.85,
        ),
        "water_streak": make_mat(
            "Mat_Waterfall_Streak",
            base_color=(0.74, 0.93, 1.00),
            roughness=0.25,
            metallic=0.0,
            emission_color=(0.78, 0.95, 1.00),
            emission_strength=0.58,
            alpha=0.78,
        ),
        "water_foam": make_mat(
            "Mat_Waterfall_Foam",
            base_color=(0.94, 0.98, 1.00),
            roughness=0.42,
            metallic=0.0,
            emission_color=(0.95, 0.98, 1.00),
            emission_strength=0.52,
            alpha=0.88,
        ),
        "mist_puff": make_mat(
            "Mat_Waterfall_Mist",
            base_color=(0.97, 0.99, 1.00),
            roughness=0.88,
            metallic=0.0,
            emission_color=(0.96, 0.98, 1.00),
            emission_strength=0.45,
            alpha=0.82,
        ),
        "cloud_cream": make_mat(
            "Mat_Cloud_WarmCream",
            base_color=(0.99, 0.98, 0.96),
            roughness=0.90,
            metallic=0.0,
            emission_color=(0.99, 0.98, 0.95),
            emission_strength=0.35,
            alpha=0.92,
        ),
        "cloud_wisp": make_mat(
            "Mat_Cloud_Wisp",
            base_color=(0.99, 0.98, 0.96),
            roughness=0.90,
            metallic=0.0,
            emission_color=(0.99, 0.98, 0.96),
            emission_strength=0.35,
            alpha=0.80,
        ),
        "islet_rock": make_mat(
            "Mat_Islet_Rock",
            base_color=(0.47, 0.40, 0.33),
            roughness=0.88,
            metallic=0.0,
        ),
        "islet_rock_dark": make_mat(
            "Mat_Islet_RockDark",
            base_color=(0.35, 0.30, 0.25),
            roughness=0.92,
            metallic=0.0,
        ),
        "islet_grass": make_mat(
            "Mat_Islet_Grass",
            base_color=(0.24, 0.65, 0.24),
            roughness=0.78,
            metallic=0.0,
        ),
        "pine_bark": make_mat(
            "Mat_Islet_PineBark",
            base_color=(0.34, 0.22, 0.13),
            roughness=0.90,
            metallic=0.0,
        ),
        "pine_leaf": make_mat(
            "Mat_Islet_PineLeaf",
            base_color=(0.15, 0.48, 0.20),
            roughness=0.76,
            metallic=0.0,
        ),
        "pine_leaf_hi": make_mat(
            "Mat_Islet_PineLeafHi",
            base_color=(0.22, 0.58, 0.24),
            roughness=0.74,
            metallic=0.0,
        ),
    }


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------
def _new_mesh_obj(name, bm, mat, col, smooth=True):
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


def _add_puff(bm, center, radii, subdivisions=2, noise_amp=0.14, rng=None):
    """Adds a softly squashed organic icosphere puff into an existing bmesh."""
    ret = bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    verts = ret["verts"]
    cx, cy, cz = center
    rx, ry, rz = radii
    for v in verts:
        p = v.co
        # Flatten underside slightly for volumetric cumulus feel
        z_scale = rz * (0.68 if p.z < 0.0 else 1.0)
        n = 1.0
        if rng is not None and noise_amp > 0.0:
            n += (
                noise_amp * math.sin(p.x * 2.9 + cx * 0.37) * math.cos(p.y * 2.5 + cy * 0.29)
                + (noise_amp * 0.55) * rng.uniform(-1.0, 1.0)
            )
        v.co = Vector((
            cx + p.x * rx * n,
            cy + p.y * ry * n,
            cz + p.z * z_scale * n,
        ))


# ---------------------------------------------------------------------------
# 1. TWIN MULTI-LAYERED CURVED WATERFALLS
# ---------------------------------------------------------------------------
def _sample_wf_center(top, bot, t, bow_amount):
    """Smooth gravity-accelerated arched waterfall spine facing outward (-Y)."""
    horiz = top.lerp(bot, t)
    # Parabolic/sine forward arch so water spills cleanly off the cliff lip
    arch = math.sin(t * math.pi) * bow_amount + (1.0 - (1.0 - t) ** 2.2) * (bow_amount * 0.35)
    # Ensure start & end anchor cleanly near top/bot
    if t == 0.0:
        arch = 0.0
    elif t == 1.0:
        arch *= 0.25
    # Outward direction biased toward hero camera (-Y)
    fwd = Vector((bot.x - top.x, bot.y - top.y, 0.0))
    if fwd.length < 0.01:
        fwd = Vector((0.0, -1.0, 0.0))
    else:
        fwd.normalize()
    # Gravity fall curve: gentle slope at lip, steeper drop toward bottom
    z = top.z + (bot.z - top.z) * (t ** 1.48)
    return Vector((horiz.x + fwd.x * arch, horiz.y + fwd.y * arch, z))


def _wf_basis(top, bot):
    """Returns (lateral_right, outward_front) horizontal unit vectors."""
    fwd = Vector((bot.x - top.x, bot.y - top.y, 0.0))
    if fwd.length < 0.01:
        fwd = Vector((0.0, -1.0, 0.0))
    else:
        fwd.normalize()
    # Keep lateral perpendicular in XY plane
    lat = Vector((-fwd.y, fwd.x, 0.0)).normalized()
    return lat, fwd


def _build_ribbon_strip(bm, top, bot, u0, u1, base_width, n_steps, n_across, bow_amount,
                        fwd_offset_fn=None, width_flare=0.22, thickness=0.22, closed_back=True,
                        phase=0.0):
    """Builds a slightly convex thick ribbon strip from u0..u1 across the waterfall width."""
    lat, fwd = _wf_basis(top, bot)
    front_rows = []
    back_rows = []
    for i in range(n_steps + 1):
        t = i / n_steps
        c = _sample_wf_center(top, bot, t, bow_amount)
        # Water fans gently wider near the plunge
        w = base_width * (1.0 + width_flare * (t ** 1.25))
        # Taper lip smoothly so top edge blends softly
        row_f = []
        row_b = []
        for j in range(n_across + 1):
            s = j / n_across
            u = u0 + (u1 - u0) * s  # -0.5..+0.5 domain
            # Gentle rounded arch across width + subtle vertical wave ripple
            bulge = (1.0 - (2.0 * u) ** 2) * 0.18
            ripple = 0.06 * math.sin(t * 14.0 + u * 16.0 + phase) * math.sin(t * math.pi)
            off = fwd_offset_fn(t, u) if fwd_offset_fn else 0.0
            pos_f = c + lat * (u * w) + fwd * (bulge + ripple + off)
            row_f.append(bm.verts.new(pos_f))
            if closed_back:
                pos_b = pos_f - fwd * thickness
                row_b.append(bm.verts.new(pos_b))
        front_rows.append(row_f)
        if closed_back:
            back_rows.append(row_b)

    for i in range(n_steps):
        for j in range(n_across):
            bm.faces.new((
                front_rows[i][j],
                front_rows[i][j + 1],
                front_rows[i + 1][j + 1],
                front_rows[i + 1][j],
            ))
            if closed_back:
                bm.faces.new((
                    back_rows[i][j],
                    back_rows[i + 1][j],
                    back_rows[i + 1][j + 1],
                    back_rows[i][j + 1],
                ))

    if closed_back:
        # Close left/right sides and top/bottom caps
        for i in range(n_steps):
            bm.faces.new((front_rows[i][0], front_rows[i + 1][0], back_rows[i + 1][0], back_rows[i][0]))
            bm.faces.new((front_rows[i][-1], back_rows[i][-1], back_rows[i + 1][-1], front_rows[i + 1][-1]))
        for j in range(n_across):
            bm.faces.new((front_rows[0][j], back_rows[0][j], back_rows[0][j + 1], front_rows[0][j + 1]))
            bm.faces.new((front_rows[-1][j], front_rows[-1][j + 1], back_rows[-1][j + 1], back_rows[-1][j]))


def _build_single_waterfall(wf, mats, col, rng):
    name = wf["name"]
    top = Vector(wf["top"])
    bot = Vector(wf["bot"])
    width = wf["width"]
    is_lower = "Lower" in name
    drop_h = max(1.0, top.z - bot.z)
    bow = min(1.85, max(0.85, drop_h * 0.14))
    n_steps = 22 if is_lower else 18

    # 1. Azure-blue main core ribbon
    bm_core = bmesh.new()
    _build_ribbon_strip(
        bm_core, top, bot,
        u0=-0.5, u1=0.5,
        base_width=width,
        n_steps=n_steps,
        n_across=10,
        bow_amount=bow,
        fwd_offset_fn=lambda t, u: 0.0,
        width_flare=0.26 if is_lower else 0.18,
        thickness=0.38,
        closed_back=True,
        phase=rng.uniform(0.0, 6.28),
    )
    _new_mesh_obj(f"{name}_Core", bm_core, mats["water_core"], col, smooth=True)

    # 2. Left & right bright translucent white foam edge strips
    bm_foam = bmesh.new()
    for side in (-1.0, 1.0):
        u_outer = side * 0.54
        u_inner = side * 0.34
        u0, u1 = (u_outer, u_inner) if side < 0 else (u_inner, u_outer)
        _build_ribbon_strip(
            bm_foam, top, bot,
            u0=u0, u1=u1,
            base_width=width,
            n_steps=n_steps,
            n_across=3,
            bow_amount=bow,
            fwd_offset_fn=lambda t, u, s=side: 0.14 + 0.07 * math.sin(t * 18.0 + s * 1.4),
            width_flare=0.28 if is_lower else 0.20,
            thickness=0.24,
            closed_back=True,
            phase=rng.uniform(0.0, 6.28),
        )
    # Crest foam roll right at the cliff lip
    lat, fwd = _wf_basis(top, bot)
    crest_count = 7
    for k in range(crest_count):
        u = -0.45 + 0.90 * (k / (crest_count - 1))
        p = _sample_wf_center(top, bot, 0.05 + 0.03 * math.sin(k * 1.7), bow) + lat * (u * width) + fwd * 0.16
        r_lat = width * rng.uniform(0.14, 0.20)
        r_fwd = rng.uniform(0.26, 0.38)
        r_z = rng.uniform(0.20, 0.30)
        _add_puff(bm_foam, p, (r_lat, r_fwd, r_z), subdivisions=2, noise_amp=0.14, rng=rng)
    _new_mesh_obj(f"{name}_FoamEdges", bm_foam, mats["water_foam"], col, smooth=True)

    # 3. Vertical velocity streak ribs down the face of the cascade
    bm_streaks = bmesh.new()
    n_streaks = 6 if is_lower else 5
    for k in range(n_streaks):
        uc = -0.34 + 0.68 * (k / (n_streaks - 1)) + rng.uniform(-0.03, 0.03)
        half_u = rng.uniform(0.025, 0.045)
        phase = rng.uniform(0.0, 6.28)
        _build_ribbon_strip(
            bm_streaks, top, bot,
            u0=uc - half_u, u1=uc + half_u,
            base_width=width,
            n_steps=n_steps,
            n_across=2,
            bow_amount=bow,
            fwd_offset_fn=lambda t, u, ph=phase: 0.19 + 0.06 * math.sin(t * 20.0 + ph),
            width_flare=0.25 if is_lower else 0.18,
            thickness=0.12,
            closed_back=True,
            phase=phase,
        )
    _new_mesh_obj(f"{name}_VelocityStreaks", bm_streaks, mats["water_streak"], col, smooth=True)

    # 4. Billowing white splash-mist puff cluster at the bottom drop
    bm_mist = bmesh.new()
    plunge = _sample_wf_center(top, bot, 1.0, bow)
    base_scale = 1.45 if is_lower else 1.05
    n_puffs = 16 if is_lower else 11
    for k in range(n_puffs):
        angle = (k / n_puffs) * math.tau + rng.uniform(-0.25, 0.25)
        dist = rng.uniform(0.15, width * (0.72 if is_lower else 0.58))
        px = plunge.x + lat.x * math.cos(angle) * dist + fwd.x * (0.35 + abs(math.sin(angle)) * 0.75 * base_scale)
        py = plunge.y + lat.y * math.cos(angle) * dist + fwd.y * (0.35 + abs(math.sin(angle)) * 0.75 * base_scale)
        pz = plunge.z + rng.uniform(-0.35, 1.15 if is_lower else 0.85) * base_scale
        rx = rng.uniform(0.85, 1.55) * base_scale
        ry = rng.uniform(0.75, 1.35) * base_scale
        rz = rng.uniform(0.60, 1.15) * base_scale
        _add_puff(bm_mist, (px, py, pz), (rx, ry, rz), subdivisions=2, noise_amp=0.15, rng=rng)

    # Extra central churning foam core puffs right where the sheet hits
    for k in range(5):
        u = -0.4 + 0.8 * (k / 4.0)
        p = plunge + lat * (u * width * 0.85) + fwd * rng.uniform(0.1, 0.55)
        p.z += rng.uniform(0.1, 0.65) * base_scale
        _add_puff(bm_mist, p, (0.95 * base_scale, 0.90 * base_scale, 0.72 * base_scale),
                  subdivisions=2, noise_amp=0.12, rng=rng)
    _new_mesh_obj(f"{name}_SplashMist", bm_mist, mats["mist_puff"], col, smooth=True)


def _build_connecting_pool(name, start_xyz, end_xyz, width, mats, col, rng):
    """Subtle curved translucent stream bed connecting Upper bot -> Lower top."""
    p0 = Vector(start_xyz)
    p1 = Vector(end_xyz)
    dir_v = (p1 - p0)
    dir_xy = Vector((dir_v.x, dir_v.y, 0.0)).normalized()
    lat = Vector((-dir_xy.y, dir_xy.x, 0.0)).normalized()

    bm = bmesh.new()
    steps = 6
    rows_top = []
    rows_bot = []
    for i in range(steps + 1):
        t = i / steps
        c = p0.lerp(p1, t)
        w = width * (0.96 + 0.14 * math.sin(t * math.pi))
        rt, rb = [], []
        for s in (-0.5, -0.25, 0.0, 0.25, 0.5):
            pt = c + lat * (s * w)
            rt.append(bm.verts.new((pt.x, pt.y, pt.z)))
            rb.append(bm.verts.new((pt.x, pt.y, pt.z - 0.26)))
        rows_top.append(rt)
        rows_bot.append(rb)
    for i in range(steps):
        for j in range(4):
            bm.faces.new((rows_top[i][j], rows_top[i][j + 1], rows_top[i + 1][j + 1], rows_top[i + 1][j]))
            bm.faces.new((rows_bot[i][j], rows_bot[i + 1][j], rows_bot[i + 1][j + 1], rows_bot[i][j + 1]))
    _new_mesh_obj(name, bm, mats["water_pool"], col, smooth=True)

    # Foam rim tufts flanking the connecting stream
    bm_f = bmesh.new()
    for i in range(steps + 1):
        t = i / steps
        c = p0.lerp(p1, t)
        w = width * (0.96 + 0.14 * math.sin(t * math.pi))
        for side in (-1.0, 1.0):
            pf = c + lat * (side * (w * 0.48))
            _add_puff(bm_f, (pf.x, pf.y, pf.z + 0.06), (0.34, 0.34, 0.18), subdivisions=1, noise_amp=0.14, rng=rng)
    _new_mesh_obj(f"{name}_Foam", bm_f, mats["water_foam"], col, smooth=True)


def build_waterfalls(mats, col):
    rng = random.Random(202605)
    for wf in WATERFALLS:
        _build_single_waterfall(wf, mats, col, rng)

    # Connecting ledge streams between Upper -> Lower pairs
    wf_map = {w["name"]: w for w in WATERFALLS}
    _build_connecting_pool(
        "WF_Left_Connector",
        (wf_map["WF_Left_Upper"]["bot"][0], wf_map["WF_Left_Upper"]["bot"][1], wf_map["WF_Left_Upper"]["bot"][2] - 0.05),
        (wf_map["WF_Left_Lower"]["top"][0], wf_map["WF_Left_Lower"]["top"][1], wf_map["WF_Left_Lower"]["top"][2] + 0.02),
        width=2.6, mats=mats, col=col, rng=rng,
    )
    # Right connector stays cleanly underneath RIGHT_BRIDGE_PATH (~0.95..1.45)
    _build_connecting_pool(
        "WF_Right_Connector",
        (wf_map["WF_Right_Upper"]["bot"][0], wf_map["WF_Right_Upper"]["bot"][1], wf_map["WF_Right_Upper"]["bot"][2] - 0.08),
        (wf_map["WF_Right_Lower"]["top"][0], wf_map["WF_Right_Lower"]["top"][1], wf_map["WF_Right_Lower"]["top"][2] + 0.02),
        width=2.7, mats=mats, col=col, rng=rng,
    )


# ---------------------------------------------------------------------------
# 2. FOUR FLANKING SATELLITE FLOATING ROCK ISLETS
# ---------------------------------------------------------------------------
def _build_mini_pine(bm_bark, bm_leaf, bm_leaf_hi, base_pos, height, radius, rng):
    """Adds a stylized low-poly mini pine tree planted cleanly into base_pos."""
    bx, by, bz = base_pos
    trunk_h = height * 0.42
    trunk_r_bot = radius * 0.16
    trunk_r_top = radius * 0.09
    mat_trunk = Matrix.Translation((bx, by, bz + trunk_h * 0.5))
    bmesh.ops.create_cone(
        bm_bark,
        cap_ends=True,
        cap_tris=False,
        segments=7,
        radius1=trunk_r_bot,
        radius2=trunk_r_top,
        depth=trunk_h,
        matrix=mat_trunk,
    )

    tiers = [
        (0.30, 1.00, 0.46, bm_leaf),
        (0.56, 0.78, 0.42, bm_leaf_hi),
        (0.80, 0.54, 0.36, bm_leaf),
    ]
    for z_frac, r_frac, h_frac, target_bm in tiers:
        th = height * h_frac
        tr = radius * r_frac
        tz = bz + height * z_frac + th * 0.5 - 0.08
        rot = Matrix.Rotation(rng.uniform(0.0, math.tau), 4, "Z")
        mat_t = Matrix.Translation((bx, by, tz)) @ rot
        ret = bmesh.ops.create_cone(
            target_bm,
            cap_ends=True,
            cap_tris=True,
            segments=7,
            radius1=tr,
            radius2=tr * 0.08,
            depth=th,
            matrix=mat_t,
        )
        # Subtle star-flare irregularity on base ring for stylized silhouette
        for v in ret["verts"]:
            if v.co.z < tz:
                ang = math.atan2(v.co.y - by, v.co.x - bx)
                flare = 1.0 + 0.14 * math.sin(ang * 3.5)
                v.co.x = bx + (v.co.x - bx) * flare
                v.co.y = by + (v.co.y - by) * flare
                v.co.z -= 0.06 * rng.uniform(0.0, 1.0)


def _build_single_islet(idx, islet, mats, col, rng):
    cx, cy, cz = islet["pos"]
    sx, sy, sz = islet["scale"]
    name_base = f"SatelliteIslet_{idx + 1}"

    # 1. Tapered angular faceted floating rock mass
    bm_rock = bmesh.new()
    rings = [
        (0.02, 0.96),
        (-0.18, 0.90),
        (-0.42, 0.68),
        (-0.68, 0.42),
        (-0.88, 0.20),
    ]
    n_seg = 9
    ring_verts = []
    for r_idx, (zf, rf) in enumerate(rings):
        row = []
        for s in range(n_seg):
            ang = (s / n_seg) * math.tau + (0.18 if r_idx % 2 else 0.0)
            jit = rng.uniform(0.84, 1.14)
            rx = sx * rf * jit
            ry = sy * rf * jit
            z_off = sz * zf + rng.uniform(-0.12, 0.12) * sz * (0.25 if r_idx == 0 else 0.5)
            row.append(bm_rock.verts.new((cx + math.cos(ang) * rx, cy + math.sin(ang) * ry, cz + z_off)))
        ring_verts.append(row)

    # Top flat ring closure
    bm_rock.faces.new(ring_verts[0])
    # Side faceted strata quads
    for r_idx in range(len(ring_verts) - 1):
        r0 = ring_verts[r_idx]
        r1 = ring_verts[r_idx + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm_rock.faces.new((r0[s], r1[s], r1[sn], r0[sn]))

    # Sharp tapered tip underneath
    tip = bm_rock.verts.new((cx + rng.uniform(-0.22, 0.22) * sx, cy + rng.uniform(-0.22, 0.22) * sy, cz - sz))
    last = ring_verts[-1]
    for s in range(n_seg):
        sn = (s + 1) % n_seg
        bm_rock.faces.new((last[s], tip, last[sn]))

    _new_mesh_obj(f"{name_base}_Rock", bm_rock, mats["islet_rock"], col, smooth=False)

    # 2. Secondary craggy dark rock shoulder facet for richer silhouette
    bm_dark = bmesh.new()
    ang_side = rng.uniform(0.0, math.tau)
    ox = cx + math.cos(ang_side) * sx * 0.42
    oy = cy + math.sin(ang_side) * sy * 0.42
    oz = cz - sz * 0.24
    ret = bmesh.ops.create_icosphere(bm_dark, subdivisions=1, radius=1.0)
    for v in ret["verts"]:
        v.co = Vector((
            ox + v.co.x * sx * 0.42 * rng.uniform(0.85, 1.15),
            oy + v.co.y * sy * 0.38 * rng.uniform(0.85, 1.15),
            oz + v.co.z * sz * 0.26 * (1.3 if v.co.z < 0 else 0.7),
        ))
    _new_mesh_obj(f"{name_base}_RockFacet", bm_dark, mats["islet_rock_dark"], col, smooth=False)

    # 3. Thick beveled emerald grass cap overhanging the rock top
    bm_grass = bmesh.new()
    cap_top_z = cz + 0.56
    cap_mid_z = cz + 0.34
    cap_bot_z = cz - 0.14
    r_top, r_mid, r_bot = [], [], []
    for s in range(n_seg):
        ang = (s / n_seg) * math.tau
        jit = rng.uniform(0.92, 1.12)
        c_a = math.cos(ang)
        s_a = math.sin(ang)
        # Match rock footprint and overhang cleanly
        r_top.append(bm_grass.verts.new((cx + c_a * sx * 0.94 * jit, cy + s_a * sy * 0.94 * jit, cap_top_z)))
        r_mid.append(bm_grass.verts.new((cx + c_a * sx * 1.07 * jit, cy + s_a * sy * 1.07 * jit, cap_mid_z)))
        r_bot.append(bm_grass.verts.new((cx + c_a * sx * 1.02 * jit, cy + s_a * sy * 1.02 * jit, cap_bot_z)))

    bm_grass.faces.new(r_top)
    bm_grass.faces.new(list(reversed(r_bot)))
    for s in range(n_seg):
        sn = (s + 1) % n_seg
        bm_grass.faces.new((r_top[s], r_mid[s], r_mid[sn], r_top[sn]))
        bm_grass.faces.new((r_mid[s], r_bot[s], r_bot[sn], r_mid[sn]))
    _new_mesh_obj(f"{name_base}_GrassCap", bm_grass, mats["islet_grass"], col, smooth=False)

    # 4. 1-2 stylized mini pine trees planted firmly on top of each grass cap
    bm_bark = bmesh.new()
    bm_leaf = bmesh.new()
    bm_leaf_hi = bmesh.new()
    tree_count = 2 if idx in (0, 2) else 1
    if tree_count == 2:
        t_specs = [
            ((-sx * 0.24, sy * 0.14, cap_top_z - 0.08), 3.3, 1.18),
            ((sx * 0.28, -sy * 0.18, cap_top_z - 0.08), 2.4, 0.92),
        ]
    else:
        t_specs = [
            ((rng.uniform(-0.18, 0.18) * sx, rng.uniform(-0.12, 0.16) * sy, cap_top_z - 0.08), 3.1, 1.12),
        ]
    for (dx, dy, tz), th, tr in t_specs:
        _build_mini_pine(bm_bark, bm_leaf, bm_leaf_hi, (cx + dx, cy + dy, tz), th, tr, rng)

    _new_mesh_obj(f"{name_base}_PineTrunks", bm_bark, mats["pine_bark"], col, smooth=False)
    _new_mesh_obj(f"{name_base}_PineCanopyA", bm_leaf, mats["pine_leaf"], col, smooth=False)
    _new_mesh_obj(f"{name_base}_PineCanopyB", bm_leaf_hi, mats["pine_leaf_hi"], col, smooth=False)


def build_satellite_islets(mats, col):
    rng = random.Random(202611)
    for idx, islet in enumerate(SATELLITE_ISLETS):
        _build_single_islet(idx, islet, mats, col, rng)


# ---------------------------------------------------------------------------
# 3. SOFT LOW VOLUMETRIC-STYLE CLOUD BANKS (Z = -18.0 to -8.0 + far wisps)
# ---------------------------------------------------------------------------
def _add_cloud_cluster(bm, center, spread_xy, puff_count, scale_range, z_jitter, rng):
    cx, cy, cz = center
    for k in range(puff_count):
        ang = rng.uniform(0.0, math.tau)
        dist = rng.uniform(0.0, 1.0) ** 0.72
        px = cx + math.cos(ang) * spread_xy[0] * dist
        py = cy + math.sin(ang) * spread_xy[1] * dist
        # Keep center puffs slightly taller than perimeter for soft cumulus mounding
        pz = cz + (1.0 - dist * 0.65) * rng.uniform(-z_jitter * 0.5, z_jitter)
        s = rng.uniform(scale_range[0], scale_range[1])
        rx = s * rng.uniform(1.15, 1.55)
        ry = s * rng.uniform(0.95, 1.32)
        rz = s * rng.uniform(0.50, 0.74)
        _add_puff(bm, (px, py, pz), (rx, ry, rz), subdivisions=2, noise_amp=0.11, rng=rng)


def build_clouds(mats, col):
    rng = random.Random(202699)

    # Main low cradling cloud sea strictly under Z = -8.0 down to -18.0
    bm_low = bmesh.new()
    low_clusters = [
        # Center-front cradle beneath Cloning Bay & bottom waterfalls
        ((0.0, -24.0, -14.5),    (16.0, 9.0),  11, (3.0, 4.8), 2.0),
        ((-18.5, -18.0, -12.8),  (12.0, 8.5),  10, (2.6, 4.4), 1.9),
        ((13.0, -19.5, -13.0),   (12.5, 8.5),  10, (2.8, 4.6), 1.9),
        # Deeper central underbelly blanket
        ((-6.0, -4.0, -15.8),    (18.0, 14.0), 12, (3.4, 5.4), 1.8),
        ((12.0, -2.0, -15.5),    (17.0, 13.0), 11, (3.2, 5.2), 1.8),
        ((0.0, 14.0, -14.8),     (20.0, 12.0), 11, (3.2, 5.2), 1.9),
        # Flanking low rings under Amethyst Vault, Bio-Foundry & outer islets
        ((-32.0, -8.5, -11.5),   (11.0, 9.0),   9, (2.4, 4.2), 1.7),
        ((-36.0, 7.0, -10.8),    (10.5, 8.5),   8, (2.2, 3.8), 1.5),
        ((32.5, -11.0, -11.8),   (11.5, 9.0),   9, (2.4, 4.2), 1.7),
        ((39.0, 4.5, -10.6),     (10.5, 8.5),   8, (2.2, 3.8), 1.5),
        # Extra soft low rim accents framing the hero underside
        ((-25.0, -27.5, -14.2),  (9.5, 6.5),    7, (2.3, 3.8), 1.5),
        ((24.5, -26.5, -14.0),   (9.5, 6.5),    7, (2.3, 3.8), 1.5),
    ]
    for center, spread, count, srange, zjit in low_clusters:
        _add_cloud_cluster(bm_low, center, spread, count, srange, zjit, rng)

    # Clamp strictly into Z = [-18.0, -8.0] so nothing ever creeps up into landmarks
    for v in bm_low.verts:
        if v.co.z > -8.0:
            v.co.z = -8.0
        elif v.co.z < -18.0:
            v.co.z = -18.0
    _new_mesh_obj("CloudBank_LowCradle", bm_low, mats["cloud_cream"], col, smooth=True)

    # Light wispy horizon tufts FAR left & FAR right (clear of Wind Armory & Sky Maze Tower!)
    bm_wisp = bmesh.new()
    wisp_clusters = [
        # Far left horizon wisps (Wind Armory is at X=-19.2, keep |X| > 42)
        ((-46.0, 12.0, -5.5),  (7.5, 4.0), 6, (1.6, 2.8), 1.0),
        ((-50.0, -2.0, -7.2),  (6.5, 3.5), 5, (1.4, 2.5), 0.9),
        # Far right horizon wisps (Sky Maze Tower is at X=36.5, Y=17.5, keep clear & low)
        ((50.0, 2.0, -6.5),    (7.5, 4.0), 6, (1.6, 2.7), 1.0),
        ((52.0, 14.0, -5.0),   (7.0, 3.8), 5, (1.5, 2.5), 0.9),
    ]
    for center, spread, count, srange, zjit in wisp_clusters:
        _add_cloud_cluster(bm_wisp, center, spread, count, srange, zjit, rng)
    _new_mesh_obj("CloudWisps_FarHorizon", bm_wisp, mats["cloud_wisp"], col, smooth=True)


# ---------------------------------------------------------------------------
# PUBLIC ENTRY POINT
# ---------------------------------------------------------------------------
def build():
    col = get_or_create_collection(COLLECTION_NAME)
    mats = _build_materials()
    build_waterfalls(mats, col)
    build_satellite_islets(mats, col)
    build_clouds(mats, col)
    return col


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    os.makedirs(GLB_DIR, exist_ok=True)
    out_glb = os.path.join(GLB_DIR, "Waterfalls_Clouds.glb")
    exported = export_collection_glb(COLLECTION_NAME, out_glb)
    print(f"[mod_waterfalls_clouds] Exported {exported} objects to {out_glb}")
