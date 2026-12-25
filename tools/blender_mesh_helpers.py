"""Clean bmesh architectural & terrain helpers for Blender 5.x -> Roblox glTF.

Coordinate convention:
  All public functions take Roblox baseCF local coordinates (rx, ry, rz):
    +X = East (Armory), -X = West (Foundry)
    +Y = Up
    -Z = North (toward Tower/Viaduct), +Z = South (Spawn)
  Internally converted to Blender Z-up via r2b(rx, ry, rz) = (rx, -rz, ry),
  which round-trips 1:1 back to (rx, ry, rz) on glTF export with export_yup=True.
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Optional, Sequence, Tuple

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

Vec3 = Tuple[float, float, float]


def r2b(rx: float, ry: float, rz: float) -> Vector:
    """Convert Roblox (X, Y-up, Z-south) to Blender (X, Y-north, Z-up)."""
    return Vector((rx, -rz, ry))


def ensure_collection(name: str, parent: Optional[bpy.types.Collection] = None) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def build_palette() -> Dict[str, bpy.types.Material]:
    """Create shared Mediterranean Sky-Citadel PBR material palette."""
    specs = {
        # name: (base_rgb, roughness, metallic, emission_strength, alpha)
        "Limestone":     ((0.86, 0.82, 0.74), 0.68, 0.00, 0.0, 1.0),
        "LimestoneWarm": ((0.94, 0.89, 0.78), 0.62, 0.00, 0.0, 1.0),
        "WhiteMarble":   ((0.96, 0.96, 0.97), 0.28, 0.04, 0.0, 1.0),
        "BasaltCliff":   ((0.30, 0.31, 0.35), 0.88, 0.00, 0.0, 1.0),
        "VolcanicIron":  ((0.14, 0.14, 0.17), 0.45, 0.78, 0.0, 1.0),
        "Obsidian":      ((0.08, 0.08, 0.11), 0.22, 0.18, 0.0, 1.0),
        "Verdigris":     ((0.18, 0.52, 0.46), 0.48, 0.55, 0.0, 1.0),
        "CrimsonVelvet": ((0.64, 0.10, 0.16), 0.72, 0.05, 0.0, 1.0),
        "CobaltBlue":    ((0.10, 0.34, 0.78), 0.45, 0.10, 0.0, 1.0),
        "CelestialIndigo":((0.12, 0.14, 0.34), 0.30, 0.25, 0.0, 1.0),
        "Gold24K":       ((0.98, 0.78, 0.20), 0.20, 0.94, 0.0, 1.0),
        "CliffSand":     ((0.68, 0.61, 0.50), 0.85, 0.00, 0.0, 1.0),
        "MossGrass":     ((0.20, 0.54, 0.24), 0.80, 0.00, 0.0, 1.0),
        "DarkSlate":     ((0.18, 0.21, 0.27), 0.55, 0.12, 0.0, 1.0),
        "Steel":         ((0.26, 0.30, 0.38), 0.42, 0.65, 0.0, 1.0),
        "BrushedBrass":  ((0.84, 0.66, 0.26), 0.28, 0.85, 0.0, 1.0),
        "Copper":        ((0.80, 0.44, 0.22), 0.30, 0.85, 0.0, 1.0),
        "WarmTimber":    ((0.46, 0.30, 0.18), 0.72, 0.00, 0.0, 1.0),
        "Terracotta":    ((0.78, 0.34, 0.20), 0.65, 0.00, 0.0, 1.0),
        "EmeraldMarble": ((0.10, 0.36, 0.28), 0.30, 0.10, 0.0, 1.0),
        "SailFabric":    ((0.96, 0.94, 0.88), 0.78, 0.00, 0.0, 1.0),
        "BannerCyan":    ((0.14, 0.76, 0.94), 0.72, 0.00, 0.0, 1.0),
        "Bougainvillea": ((0.88, 0.16, 0.48), 0.75, 0.00, 0.0, 1.0),
        "CyanGlass":     ((0.22, 0.86, 0.94), 0.12, 0.05, 0.40, 0.58),
        "BioGlass":      ((0.14, 0.88, 0.68), 0.12, 0.05, 0.45, 0.58),
        "TurquoiseWater":((0.06, 0.46, 0.60), 0.12, 0.05, 0.25, 0.90),
        "OceanDeep":     ((0.03, 0.25, 0.38), 0.22, 0.04, 0.00, 1.00),
        "GlowGold":      ((1.00, 0.82, 0.22), 0.20, 0.10, 4.2, 1.0),
        "GlowCyan":      ((0.16, 0.90, 1.00), 0.20, 0.05, 3.8, 1.0),
        "GlowViolet":    ((0.74, 0.34, 1.00), 0.20, 0.05, 4.2, 1.0),
        "GlowEmerald":   ((0.20, 0.96, 0.54), 0.20, 0.05, 3.6, 1.0),
        "GlowAmber":     ((1.00, 0.48, 0.10), 0.20, 0.05, 4.0, 1.0),
    }
    mats: Dict[str, bpy.types.Material] = {}
    for name, (rgb, rough, metal, emit, alpha) in specs.items():
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        if bsdf is None:
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
        if emit > 0.0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit
        mats[name] = mat
    return mats


def _finalize_bm(
    bm: bmesh.types.BMesh,
    name: str,
    col: bpy.types.Collection,
    mat: bpy.types.Material,
    bevel_width: float = 0.0,
    bevel_segments: int = 1,
    smooth: bool = False,
) -> bpy.types.Object:
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel_width > 0.0 and len(bm.edges) > 0:
        bmesh.ops.bevel(
            bm,
            geom=bm.edges[:],
            offset=bevel_width,
            segments=bevel_segments,
            affect="EDGES",
            clamp_overlap=True,
        )
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def make_box(
    col: bpy.types.Collection,
    name: str,
    center: Vec3,
    size: Vec3,
    mat: bpy.types.Material,
    rot_deg: Vec3 = (0.0, 0.0, 0.0),
    bevel: float = 0.0,
) -> bpy.types.Object:
    """Watertight box centered at Roblox (rx, ry, rz) with Roblox size (sx, sy, sz)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    # Scale in Blender space: (sx, sz, sy)
    s_mat = Matrix.Diagonal((size[0], size[2], size[1], 1.0))
    # Rotate: Roblox (rx, ry_yaw, rz) -> Blender (rx, -rz, ry_yaw)
    r_mat = Euler((math.radians(rot_deg[0]), math.radians(-rot_deg[2]), math.radians(rot_deg[1])), "XYZ").to_matrix().to_4x4()
    t_mat = Matrix.Translation(r2b(*center))
    bmesh.ops.transform(bm, matrix=t_mat @ r_mat @ s_mat, verts=bm.verts[:])
    return _finalize_bm(bm, name, col, mat, bevel_width=bevel)


def make_cylinder(
    col: bpy.types.Collection,
    name: str,
    center: Vec3,
    radius_bottom: float,
    radius_top: float,
    height: float,
    mat: bpy.types.Material,
    segments: int = 16,
    rot_deg: Vec3 = (0.0, 0.0, 0.0),
    smooth: bool = True,
) -> bpy.types.Object:
    """Vertical cone/cylinder centered at Roblox (rx, ry, rz) with total height along +Y."""
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius_bottom,
        radius2=radius_top,
        depth=height,
    )
    r_mat = Euler((math.radians(rot_deg[0]), math.radians(-rot_deg[2]), math.radians(rot_deg[1])), "XYZ").to_matrix().to_4x4()
    t_mat = Matrix.Translation(r2b(*center))
    bmesh.ops.transform(bm, matrix=t_mat @ r_mat, verts=bm.verts[:])
    return _finalize_bm(bm, name, col, mat, smooth=smooth)


def make_sphere(
    col: bpy.types.Collection,
    name: str,
    center: Vec3,
    radius: float,
    mat: bpy.types.Material,
    scale: Vec3 = (1.0, 1.0, 1.0),
    u_segs: int = 16,
    v_segs: int = 10,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=radius)
    s_mat = Matrix.Diagonal((scale[0], scale[2], scale[1], 1.0))
    t_mat = Matrix.Translation(r2b(*center))
    bmesh.ops.transform(bm, matrix=t_mat @ s_mat, verts=bm.verts[:])
    return _finalize_bm(bm, name, col, mat, smooth=True)


def make_torus_ring(
    col: bpy.types.Collection,
    name: str,
    center: Vec3,
    major_r: float,
    minor_r: float,
    mat: bpy.types.Material,
    major_segs: int = 20,
    minor_segs: int = 8,
    rot_deg: Vec3 = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    """Watertight torus ring lying flat in horizontal XZ plane by default (rot_deg rotates it)."""
    bm = bmesh.new()
    rings: List[List[bmesh.types.BMVert]] = []
    for i in range(major_segs):
        theta = (i / major_segs) * math.tau
        ct, st = math.cos(theta), math.sin(theta)
        ring: List[bmesh.types.BMVert] = []
        for j in range(minor_segs):
            phi = (j / minor_segs) * math.tau
            cp, sp = math.cos(phi), math.sin(phi)
            r = major_r + minor_r * cp
            x = r * ct
            y = r * st
            z = minor_r * sp
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for i in range(major_segs):
        ni = (i + 1) % major_segs
        for j in range(minor_segs):
            nj = (j + 1) % minor_segs
            bm.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))

    r_mat = Euler((math.radians(rot_deg[0]), math.radians(-rot_deg[2]), math.radians(rot_deg[1])), "XYZ").to_matrix().to_4x4()
    t_mat = Matrix.Translation(r2b(*center))
    bmesh.ops.transform(bm, matrix=t_mat @ r_mat, verts=bm.verts[:])
    return _finalize_bm(bm, name, col, mat, smooth=True)


def make_tapered_crag(
    col: bpy.types.Collection,
    name: str,
    center_xz: Tuple[float, float],
    top_y: float,
    rx: float,
    rz: float,
    depth: float,
    mat_cliff: bpy.types.Material,
    mat_top: bpy.types.Material,
    mat_brass: Optional[bpy.types.Material] = None,
    seed: int = 42,
    sides: int = 12,
) -> List[bpy.types.Object]:
    """Sculpted faceted floating limestone/basalt crag with flat walkable cap at exact top_y."""
    rng = random.Random(seed)
    cx, cz = center_xz
    objs: List[bpy.types.Object] = []

    # 1. Flat architectural top slab (top surface strictly at top_y!)
    slab_h = 2.6
    bm_top = bmesh.new()
    top_ring_hi: List[bmesh.types.BMVert] = []
    top_ring_lo: List[bmesh.types.BMVert] = []
    radii: List[float] = []
    for i in range(sides):
        ang = (i / sides) * math.tau + math.pi / sides
        wobble = 1.0 + rng.uniform(-0.07, 0.07)
        radii.append(wobble)
        px = cx + math.cos(ang) * rx * wobble
        pz = cz + math.sin(ang) * rz * wobble
        top_ring_hi.append(bm_top.verts.new(r2b(px, top_y, pz)))
        top_ring_lo.append(bm_top.verts.new(r2b(px * 0.985 + cx * 0.015, top_y - slab_h, pz * 0.985 + cz * 0.015)))

    bm_top.faces.new(top_ring_hi)
    bm_top.faces.new(list(reversed(top_ring_lo)))
    for i in range(sides):
        ni = (i + 1) % sides
        bm_top.faces.new((top_ring_hi[i], top_ring_hi[ni], top_ring_lo[ni], top_ring_lo[i]))
    objs.append(_finalize_bm(bm_top, f"{name}_Deck", col, mat_top, bevel_width=0.18))

    # 2. Multi-tiered organic tapered floating rock underbelly
    bm_rock = bmesh.new()
    # Profile layers: (y_offset_below_top, scale_xy, jitter)
    layers = [
        (-slab_h + 0.1, 0.97, 0.04),
        (-depth * 0.22, 0.88, 0.11),
        (-depth * 0.48, 0.66, 0.14),
        (-depth * 0.76, 0.36, 0.16),
        (-depth * 0.96, 0.12, 0.10),
    ]
    rings: List[List[bmesh.types.BMVert]] = []
    for li, (dy, sc, jit) in enumerate(layers):
        ring: List[bmesh.types.BMVert] = []
        for i in range(sides):
            ang = (i / sides) * math.tau + math.pi / sides
            w = radii[i] * sc * (1.0 + rng.uniform(-jit, jit))
            px = cx + math.cos(ang) * rx * w
            pz = cz + math.sin(ang) * rz * w
            py = top_y + dy + (0.0 if li == 0 else rng.uniform(-1.2, 1.2))
            ring.append(bm_rock.verts.new(r2b(px, py, pz)))
        rings.append(ring)

    bm_rock.faces.new(rings[0])
    apex = bm_rock.verts.new(r2b(cx + rng.uniform(-2.0, 2.0), top_y - depth - 2.0, cz + rng.uniform(-2.0, 2.0)))
    for li in range(len(rings) - 1):
        r0, r1 = rings[li], rings[li + 1]
        for i in range(sides):
            ni = (i + 1) % sides
            bm_rock.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    last = rings[-1]
    for i in range(sides):
        ni = (i + 1) % sides
        bm_rock.faces.new((last[i], last[ni], apex))
    objs.append(_finalize_bm(bm_rock, f"{name}_Crag", col, mat_cliff, smooth=False))
    return objs


def make_barrel_vault(
    col: bpy.types.Collection,
    name: str,
    center_base: Vec3,
    radius: float,
    length: float,
    thickness: float,
    mat: bpy.types.Material,
    segments: int = 12,
) -> bpy.types.Object:
    """Watertight upper half-cylinder conservatory roof running along Z, springing from center_base.Y."""
    cx, cy, cz = center_base
    half_l = length * 0.5
    bm = bmesh.new()
    outer_f: List[bmesh.types.BMVert] = []
    outer_b: List[bmesh.types.BMVert] = []
    inner_f: List[bmesh.types.BMVert] = []
    inner_b: List[bmesh.types.BMVert] = []
    r_in = max(0.2, radius - thickness)
    for i in range(segments + 1):
        a = (i / segments) * math.pi
        ca, sa = -math.cos(a), math.sin(a)
        outer_f.append(bm.verts.new(r2b(cx + ca * radius, cy + sa * radius, cz - half_l)))
        outer_b.append(bm.verts.new(r2b(cx + ca * radius, cy + sa * radius, cz + half_l)))
        inner_f.append(bm.verts.new(r2b(cx + ca * r_in,   cy + sa * r_in,   cz - half_l)))
        inner_b.append(bm.verts.new(r2b(cx + ca * r_in,   cy + sa * r_in,   cz + half_l)))

    for i in range(segments):
        # Outer & inner arch skin
        bm.faces.new((outer_f[i], outer_f[i + 1], outer_b[i + 1], outer_b[i]))
        bm.faces.new((inner_b[i], inner_b[i + 1], inner_f[i + 1], inner_f[i]))
        # Front & back arch rim caps
        bm.faces.new((outer_f[i + 1], outer_f[i], inner_f[i], inner_f[i + 1]))
        bm.faces.new((outer_b[i], outer_b[i + 1], inner_b[i + 1], inner_b[i]))
    # Left & right springing edge caps
    bm.faces.new((outer_f[0], outer_b[0], inner_b[0], inner_f[0]))
    bm.faces.new((outer_b[-1], outer_f[-1], inner_f[-1], inner_b[-1]))
    return _finalize_bm(bm, name, col, mat, smooth=True)


def make_stairs(
    col: bpy.types.Collection,
    name: str,
    start: Vec3,
    end: Vec3,
    width: float,
    mat_step: bpy.types.Material,
    mat_rail: bpy.types.Material,
    steps: Optional[int] = None,
) -> List[bpy.types.Object]:
    """Clean stepped stone staircase with side stringers/rails from start to end."""
    objs: List[bpy.types.Object] = []
    dx, dy, dz = end[0] - start[0], end[1] - start[1], end[2] - start[2]
    horiz = math.hypot(dx, dz)
    if horiz < 0.5:
        return objs
    yaw_deg = math.degrees(math.atan2(dx, -dz))  # 0 deg faces -Z (North)
    n_steps = steps or max(4, int(abs(dy) / 1.15))
    step_d = horiz / n_steps
    step_h = dy / n_steps

    bm = bmesh.new()
    for i in range(n_steps):
        frac = (i + 0.5) / n_steps
        sx = start[0] + dx * frac
        sz = start[2] + dz * frac
        top_step_y = start[1] + step_h * (i + 1)
        thick = max(abs(step_h) + 1.2, 1.8)
        cy = top_step_y - thick * 0.5
        bmesh.ops.create_cube(bm, size=1.0)
        new_verts = bm.verts[-8:]
        s_mat = Matrix.Diagonal((width, step_d * 1.08, thick, 1.0))
        r_mat = Euler((0.0, 0.0, math.radians(-yaw_deg)), "XYZ").to_matrix().to_4x4()
        t_mat = Matrix.Translation(r2b(sx, cy, sz))
        bmesh.ops.transform(bm, matrix=t_mat @ r_mat @ s_mat, verts=new_verts)
    objs.append(_finalize_bm(bm, f"{name}_Steps", col, mat_step))

    # Sloped side brass rails
    slope_len = math.hypot(horiz, dy)
    pitch_deg = math.degrees(math.atan2(dy, horiz))
    ux, uz = -dz / horiz, dx / horiz  # perpendicular right vector in XZ
    mid = ((start[0] + end[0]) * 0.5, (start[1] + end[1]) * 0.5 + 2.4, (start[2] + end[2]) * 0.5)
    for side_i, sgn in enumerate((-1.0, 1.0)):
        rx = mid[0] + ux * sgn * (width * 0.48)
        rz = mid[2] + uz * sgn * (width * 0.48)
        objs.append(
            make_box(
                col,
                f"{name}_Rail_{side_i}",
                (rx, mid[1], rz),
                (0.45, 0.45, slope_len),
                mat_rail,
                rot_deg=(pitch_deg, -yaw_deg, 0.0),
            )
        )
    return objs


def make_column(
    col: bpy.types.Collection,
    name: str,
    base_pos: Vec3,
    height: float,
    radius: float,
    mat_stone: bpy.types.Material,
    mat_brass: bpy.types.Material,
) -> List[bpy.types.Object]:
    bx, by, bz = base_pos
    objs = [
        make_box(col, f"{name}_Plinth", (bx, by + 0.55, bz), (radius * 2.7, 1.1, radius * 2.7), mat_stone, bevel=0.08),
        make_cylinder(col, f"{name}_Shaft", (bx, by + height * 0.5, bz), radius, radius * 0.88, height - 1.6, mat_stone, segments=12),
        make_box(col, f"{name}_Cap", (bx, by + height - 0.45, bz), (radius * 2.8, 0.9, radius * 2.8), mat_brass, bevel=0.06),
    ]
    return objs


def make_arch(
    col: bpy.types.Collection,
    name: str,
    center_base: Vec3,
    span: float,
    leg_h: float,
    thick: float,
    depth: float,
    mat_stone: bpy.types.Material,
    mat_brass: bpy.types.Material,
    yaw_deg: float = 0.0,
    segments: int = 10,
) -> List[bpy.types.Object]:
    """Freestanding arched gateway/conservatory rib centered at center_base, facing local -Z rotated by yaw_deg."""
    cx, cy, cz = center_base
    half_s = span * 0.5
    rad = math.radians(yaw_deg)
    cos_y, sin_y = math.cos(rad), math.sin(rad)

    def loc(lx: float, ly: float, lz: float) -> Vec3:
        wx = cx + lx * cos_y + lz * sin_y
        wz = cz - lx * sin_y + lz * cos_y
        return (wx, cy + ly, wz)

    objs: List[bpy.types.Object] = []
    for sgn, tag in ((-1.0, "L"), (1.0, "R")):
        objs.append(make_box(col, f"{name}_Pier_{tag}", loc(sgn * half_s, leg_h * 0.5, 0.0), (thick, leg_h, depth), mat_stone, rot_deg=(0.0, yaw_deg, 0.0), bevel=0.08))
    # Semicircular arch segments
    arc_r = half_s
    seg_len = (math.pi * arc_r / segments) * 1.08
    for i in range(segments):
        a = ((i + 0.5) / segments) * math.pi
        lx = -math.cos(a) * arc_r
        ly = leg_h + math.sin(a) * arc_r
        tilt = math.degrees(a - math.pi * 0.5)
        objs.append(
            make_box(
                col,
                f"{name}_Voussoir_{i}",
                loc(lx, ly, 0.0),
                (seg_len, thick * 0.92, depth * 0.95),
                mat_brass if (i == 0 or i == segments - 1 or i == segments // 2) else mat_stone,
                rot_deg=(0.0, yaw_deg, -tilt),
            )
        )
    return objs


def make_curved_tube(
    col: bpy.types.Collection,
    name: str,
    points: Sequence[Vec3],
    radius: float,
    mat: bpy.types.Material,
    bevel_res: int = 4,
    rings_mat: Optional[bpy.types.Material] = None,
) -> List[bpy.types.Object]:
    """Smooth Bezier-swept pneumatic tube converted cleanly to watertight mesh."""
    curve_data = bpy.data.curves.new(f"{name}_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 8
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = bevel_res
    curve_data.use_fill_caps = True

    spline = curve_data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for i, pt in enumerate(points):
        bp = r2b(*pt)
        spline.points[i].co = (bp.x, bp.y, bp.z, 1.0)

    c_obj = bpy.data.objects.new(name, curve_data)
    col.objects.link(c_obj)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = c_obj.evaluated_get(depsgraph)
    raw_mesh = bpy.data.meshes.new_from_object(eval_obj)
    bpy.data.objects.remove(c_obj, do_unlink=True)
    bpy.data.curves.remove(curve_data)

    bm = bmesh.new()
    bm.from_mesh(raw_mesh)
    bpy.data.meshes.remove(raw_mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-3)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    objs = [obj]

    if rings_mat is not None and len(points) >= 3:
        for i in range(1, len(points) - 1):
            p_prev, p_cur, p_next = Vector(points[i - 1]), Vector(points[i]), Vector(points[i + 1])
            d = (p_next - p_prev).normalized()
            yaw = math.degrees(math.atan2(d.x, -d.z))
            pitch = math.degrees(math.asin(max(-1.0, min(1.0, d.y))))
            objs.append(
                make_torus_ring(
                    col,
                    f"{name}_Collar_{i}",
                    points[i],
                    major_r=radius * 1.18,
                    minor_r=radius * 0.24,
                    mat=rings_mat,
                    major_segs=14,
                    minor_segs=6,
                    rot_deg=(90.0 - pitch, -yaw, 0.0),
                )
            )
    return objs


def make_cypress(col: bpy.types.Collection, name: str, base_pos: Vec3, mats: Dict[str, bpy.types.Material], scale: float = 1.0) -> List[bpy.types.Object]:
    bx, by, bz = base_pos
    objs = [
        make_box(col, f"{name}_Urn", (bx, by + 0.9 * scale, bz), (3.2 * scale, 1.8 * scale, 3.2 * scale), mats["Terracotta"], bevel=0.12),
        make_box(col, f"{name}_Rim", (bx, by + 1.9 * scale, bz), (3.6 * scale, 0.35 * scale, 3.6 * scale), mats["BrushedBrass"]),
        make_cylinder(col, f"{name}_Trunk", (bx, by + 3.0 * scale, bz), 0.45 * scale, 0.35 * scale, 2.4 * scale, mats["WarmTimber"], segments=8),
        make_sphere(col, f"{name}_Leaf1", (bx, by + 5.2 * scale, bz), 1.75 * scale, mats["MossGrass"], scale=(1.0, 1.35, 1.0), u_segs=10, v_segs=8),
        make_sphere(col, f"{name}_Leaf2", (bx, by + 7.4 * scale, bz), 1.30 * scale, mats["MossGrass"], scale=(1.0, 1.40, 1.0), u_segs=10, v_segs=8),
        make_sphere(col, f"{name}_Leaf3", (bx, by + 9.2 * scale, bz), 0.80 * scale, mats["MossGrass"], scale=(1.0, 1.45, 1.0), u_segs=8, v_segs=6),
    ]
    return objs


def make_spiral_ramp(
    col: bpy.types.Collection,
    name: str,
    center_xz: Tuple[float, float],
    deg_start: float,
    deg_end: float,
    r_start: float,
    r_end: float,
    y_start: float,
    y_end: float,
    width: float,
    thickness: float,
    mat_deck: bpy.types.Material,
    mat_rail: bpy.types.Material,
    mat_glow: bpy.types.Material,
    segments: int = 16,
) -> Tuple[List[bpy.types.Object], List[Vec3]]:
    """Watertight continuous helical spiral ramp with outer parapet, glowing bot lane, and waypoints.
    Angle convention in Roblox XZ: 0 deg = +X (East), 90 deg = +Z (South), 180 deg = -X (West), 270 deg = -Z (North).
    """
    cx, cz = center_xz
    hw = width * 0.5
    waypoints: List[Vec3] = []

    def sample(f: float) -> Tuple[float, float, float, float]:
        ang = math.radians(deg_start + (deg_end - deg_start) * f)
        r = r_start + (r_end - r_start) * f
        y = y_start + (y_end - y_start) * f
        return ang, r, y, r

    bm_deck = bmesh.new()
    bm_rail = bmesh.new()
    bm_glow = bmesh.new()

    def build_ribbon(bm: bmesh.types.BMesh, r_off_in: float, r_off_out: float, y_lo_off: float, y_hi_off: float):
        rings = []
        for i in range(segments + 1):
            f = i / segments
            ang, r, y, _ = sample(f)
            ca, sa = math.cos(ang), math.sin(ang)
            ri, ro = r + r_off_in, r + r_off_out
            v0 = bm.verts.new(r2b(cx + ca * ri, y + y_hi_off, cz + sa * ri))
            v1 = bm.verts.new(r2b(cx + ca * ro, y + y_hi_off, cz + sa * ro))
            v2 = bm.verts.new(r2b(cx + ca * ro, y + y_lo_off, cz + sa * ro))
            v3 = bm.verts.new(r2b(cx + ca * ri, y + y_lo_off, cz + sa * ri))
            rings.append((v0, v1, v2, v3))
        bm.faces.new((rings[0][0], rings[0][3], rings[0][2], rings[0][1]))
        bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
        for i in range(segments):
            a0, a1, a2, a3 = rings[i]
            b0, b1, b2, b3 = rings[i + 1]
            bm.faces.new((a0, a1, b1, b0))  # top
            bm.faces.new((a1, a2, b2, b1))  # outer
            bm.faces.new((a2, a3, b3, b2))  # bottom
            bm.faces.new((a3, a0, b0, b3))  # inner

    build_ribbon(bm_deck, -hw, hw, -thickness, 0.0)
    build_ribbon(bm_rail, hw - 0.7, hw + 0.3, -0.3, 2.2)
    build_ribbon(bm_glow, -1.4, 1.4, 0.02, 0.22)

    for i in range(segments + 1):
        f = i / segments
        ang, r, y, _ = sample(f)
        waypoints.append((round(cx + math.cos(ang) * r, 2), round(y, 2), round(cz + math.sin(ang) * r, 2)))

    objs = [
        _finalize_bm(bm_deck, f"{name}_Deck", col, mat_deck),
        _finalize_bm(bm_rail, f"{name}_Parapet", col, mat_rail),
        _finalize_bm(bm_glow, f"{name}_BotTrack", col, mat_glow),
    ]
    return objs, waypoints


def validate_collection(col: bpy.types.Collection) -> Dict[str, int]:
    """Return triangle count, object count, and non-manifold edge count for a collection."""
    tris = 0
    non_manifold = 0
    objs = [o for o in col.objects if o.type == "MESH"]
    for obj in objs:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        tris += len(bm.faces)
        for e in bm.edges:
            if not e.is_manifold:
                non_manifold += 1
        bm.free()
    return {"objects": len(objs), "triangles": tris, "non_manifold_edges": non_manifold}
