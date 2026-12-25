"""
Multi-Vat Spiral Ascent Citadel - Procedural Blender Architectural Builder
Built from scratch in bpy + bmesh directly from the Spiral Ascent Citadel concept art.

Usage:
  blender --background --gpu-backend opengl --python tools/build_base_from_art.py -- --validate --export --render
"""

import argparse
import math
import os
import sys
import time
import bpy
import bmesh
from mathutils import Matrix, Vector

# ---------------------------------------------------------------------------
# Paths & Constants
# ---------------------------------------------------------------------------
REPO_ROOT = "/home/james/Documents/Code/roblox-clone-tycoon"
EXPORT_ROOT = os.path.join(REPO_ROOT, "assets", "base_meshes_v2")
GLB_DIR = os.path.join(EXPORT_ROOT, "glb")
BLEND_PATH = os.path.join(EXPORT_ROOT, "sky_citadel_v2.blend")
RENDER_DIR = "/home/james/.gemini/antigravity/brain/791c59cd-9e2b-4815-b831-7b98ff298d9d"

LAND_COLLECTIONS = [
    "00_Land_Starter",
    "01_Land_Foundry_T1T2",
    "02_Land_Armory_T2T3",
    "03_Land_Vault_T1T3",
    "04_Land_BatteryMid_T2T3",
    "05_Land_FoundryUpper_T3T5",
    "06_Land_BatteryHigh_T4T5",
    "07_Land_Summit_T5",
]

UPGRADE_COLLECTIONS = [
    "11_Upgrades_T1",
    "12_Upgrades_T2",
    "13_Upgrades_T3",
    "14_Upgrades_T4",
    "15_Upgrades_T5",
]

ALL_GAME_COLLECTIONS = LAND_COLLECTIONS + UPGRADE_COLLECTIONS
BACKDROP_COLLECTION = "99_Backdrop_Env"

# Distant Enemy Tower coordinates (North-East, framed in upper-right sky)
ENEMY_TOWER_POS = Vector((265.0, 175.0, 58.0))


# ---------------------------------------------------------------------------
# Deterministic Noise Helpers (no external deps)
# ---------------------------------------------------------------------------
def hash_f(x: float, y: float, z: float = 0.0, seed: float = 0.0) -> float:
    v = math.sin(x * 12.9898 + y * 78.233 + z * 37.719 + seed * 53.123) * 43758.5453
    return v - math.floor(v)


def ridged_rock(angle: float, z_norm: float, seed: float = 1.0) -> float:
    """Organic angular Mediterranean limestone cliff displacement."""
    a = angle
    h1 = math.sin(a * 3.0 + seed * 1.7) * 0.42
    h2 = math.cos(a * 5.0 - seed * 2.3 + z_norm * 2.4) * 0.28
    h3 = (1.0 - abs(math.sin(a * 7.0 + seed * 3.1 + z_norm * 1.6))) * 0.22
    h4 = math.sin(a * 11.0 + z_norm * 5.0 + seed) * 0.10
    strata = math.sin(z_norm * math.pi * 6.0 + seed) * 0.06
    return h1 + h2 + h3 + h4 + strata


# ---------------------------------------------------------------------------
# Master Parametric Spiral Path (Unified Cloning Bay -> Summit Approach)
# ---------------------------------------------------------------------------
def spiral_params(t: float):
    """
    Returns (pos: Vector, tangent: Vector, outward: Vector, angle: float, radius: float)
    t in [0.0, 1.0]: 1.5 counter-clockwise turns from SW Cloning Bay (Z=2) to NE Summit (Z=107).
    """
    ang_start = math.radians(-155.0)
    ang_span = math.radians(540.0)  # 1.5 full turns
    ang = ang_start + t * ang_span
    r = 62.0 - 31.0 * t
    z = 2.0 + 105.0 * t

    pos = Vector((r * math.cos(ang), r * math.sin(ang), z))

    # Derivative wrt t
    dr = -31.0
    dz = 105.0
    dx = dr * math.cos(ang) - r * ang_span * math.sin(ang)
    dy = dr * math.sin(ang) + r * ang_span * math.cos(ang)
    tangent = Vector((dx, dy, dz)).normalized()
    outward = Vector((math.cos(ang), math.sin(ang), 0.0)).normalized()
    return pos, tangent, outward, ang, r


# ---------------------------------------------------------------------------
# Scene, Collection & Material Setup
# ---------------------------------------------------------------------------
MATS = {}
COLS = {}


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    for name in ALL_GAME_COLLECTIONS + [BACKDROP_COLLECTION]:
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
        COLS[name] = col


def make_pbr_mat(name, base_color, roughness=0.65, metallic=0.0, emission=0.0,
                 emission_color=None, noise_scale=0.0, bump_strength=0.0,
                 wave_strata=False):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    if emission > 0.0:
        ec = emission_color if emission_color else base_color
        bsdf.inputs["Emission Color"].default_value = (*ec, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission

    if noise_scale > 0.0 or wave_strata:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-700, 0)

        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = (-450, 120)
        noise.inputs["Scale"].default_value = noise_scale if noise_scale > 0 else 0.08
        noise.inputs["Detail"].default_value = 5.0
        noise.inputs["Roughness"].default_value = 0.6
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

        if wave_strata:
            wave = nt.nodes.new("ShaderNodeTexWave")
            wave.location = (-450, -140)
            wave.wave_type = 'BANDS'
            wave.bands_direction = 'Z'
            wave.inputs["Scale"].default_value = 0.14
            wave.inputs["Distortion"].default_value = 4.5
            wave.inputs["Detail"].default_value = 4.0
            nt.links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])

            mix_fac = nt.nodes.new("ShaderNodeMath")
            mix_fac.operation = 'MULTIPLY_ADD'
            mix_fac.location = (-250, -40)
            mix_fac.inputs[1].default_value = 0.55
            nt.links.new(wave.outputs["Fac"], mix_fac.inputs[0])
            nt.links.new(noise.outputs["Fac"], mix_fac.inputs[2])
            fac_out = mix_fac.outputs["Value"]
        else:
            fac_out = noise.outputs["Fac"]

        # Subtle color variation (gentle limestone warmth, no harsh stripes)
        mix_col = nt.nodes.new("ShaderNodeMix")
        mix_col.data_type = 'RGBA'
        mix_col.location = (-100, 180)
        darker = tuple(max(0.0, c * 0.84) for c in base_color)
        lighter = tuple(min(1.0, c * 1.10) for c in base_color)
        mix_col.inputs["A"].default_value = (*darker, 1.0)
        mix_col.inputs["B"].default_value = (*lighter, 1.0)
        nt.links.new(fac_out, mix_col.inputs["Factor"])
        nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])

        if bump_strength > 0.0:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.location = (-80, -140)
            bump.inputs["Strength"].default_value = bump_strength
            bump.inputs["Distance"].default_value = 0.28
            nt.links.new(fac_out, bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    MATS[name] = mat
    return mat


def init_materials():
    make_pbr_mat("Limestone_Cliff", (0.64, 0.50, 0.33), roughness=0.86,
                 noise_scale=0.04, bump_strength=0.35, wave_strata=True)
    make_pbr_mat("Limestone_Light", (0.83, 0.75, 0.61), roughness=0.70,
                 noise_scale=0.10, bump_strength=0.14)
    make_pbr_mat("Limestone_Trim", (0.72, 0.63, 0.48), roughness=0.74,
                 noise_scale=0.14, bump_strength=0.12)
    make_pbr_mat("Marble_Cream", (0.92, 0.88, 0.80), roughness=0.28,
                 noise_scale=0.10, bump_strength=0.05)
    make_pbr_mat("Terracotta_Roof", (0.68, 0.25, 0.12), roughness=0.60,
                 noise_scale=0.22, bump_strength=0.18)
    make_pbr_mat("Dark_Timber", (0.25, 0.14, 0.08), roughness=0.78,
                 noise_scale=0.25, bump_strength=0.16)
    make_pbr_mat("Sail_Cream", (0.95, 0.92, 0.85), roughness=0.68)
    make_pbr_mat("Copper_Patina", (0.22, 0.58, 0.52), roughness=0.34, metallic=0.78,
                 noise_scale=0.18, bump_strength=0.10)
    make_pbr_mat("Brass_Gilded", (0.90, 0.70, 0.22), roughness=0.22, metallic=0.92)
    make_pbr_mat("Iron_Dark", (0.17, 0.19, 0.22), roughness=0.40, metallic=0.88)
    make_pbr_mat("Glow_Cyan", (0.14, 0.90, 0.98), roughness=0.15, emission=5.2)
    make_pbr_mat("Glow_Gold", (1.00, 0.84, 0.28), roughness=0.18, emission=5.8)
    make_pbr_mat("Glow_Amethyst", (0.64, 0.18, 0.98), roughness=0.15, emission=5.0)
    make_pbr_mat("Water_Turquoise", (0.10, 0.76, 0.82), roughness=0.10, emission=0.55,
                 noise_scale=0.15, bump_strength=0.10)
    make_pbr_mat("Water_Foam", (0.94, 0.98, 1.00), roughness=0.35, emission=0.45)
    make_pbr_mat("Foliage_Cypress", (0.10, 0.28, 0.11), roughness=0.80,
                 noise_scale=0.4, bump_strength=0.18)
    make_pbr_mat("Foliage_Moss", (0.24, 0.44, 0.15), roughness=0.84,
                 noise_scale=0.3, bump_strength=0.20)
    make_pbr_mat("Banner_Crimson", (0.70, 0.11, 0.13), roughness=0.62)
    make_pbr_mat("Glass_Vat", (0.35, 0.90, 0.96), roughness=0.08, metallic=0.12, emission=1.8)
    make_pbr_mat("Ocean_Deep", (0.04, 0.28, 0.54), roughness=0.34,
                 noise_scale=0.015, bump_strength=0.14)
    make_pbr_mat("Cloud_White", (0.98, 0.97, 0.95), roughness=0.95, emission=0.55)


# ---------------------------------------------------------------------------
# Watertight BMesh Builder (Guaranteed 0 Non-Manifold Edges)
# ---------------------------------------------------------------------------
class MeshBuilder:
    """Accumulates closed, 2-manifold geometry with per-face material indices."""

    def __init__(self, name: str, col_name: str):
        self.name = name
        self.col_name = col_name
        self.bm = bmesh.new()
        self.mat_list = []
        self.mat_index_map = {}

    def mat_idx(self, mat_name: str) -> int:
        if mat_name not in self.mat_index_map:
            idx = len(self.mat_list)
            self.mat_index_map[mat_name] = idx
            self.mat_list.append(MATS[mat_name])
        return self.mat_index_map[mat_name]

    def _tag_faces(self, faces, mat_name: str):
        mi = self.mat_idx(mat_name)
        for f in faces:
            f.material_index = mi

    def add_box(self, center, size, mat_name, rot_euler=(0.0, 0.0, 0.0), rot_mat=None):
        """Closed rectangular box."""
        sx, sy, sz = size
        m_scale = Matrix.Diagonal((sx, sy, sz, 1.0))
        if rot_mat is not None:
            m_rot = rot_mat.to_4x4()
        else:
            m_rot = (Matrix.Rotation(rot_euler[2], 4, 'Z') @
                     Matrix.Rotation(rot_euler[1], 4, 'Y') @
                     Matrix.Rotation(rot_euler[0], 4, 'X'))
        m_loc = Matrix.Translation(Vector(center))
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=m_loc @ m_rot @ m_scale)
        verts = set(res["verts"])
        faces = [f for f in self.bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat_name)

    def add_cylinder(self, center, r_bot, r_top, height, segs, mat_name,
                     rot_euler=(0.0, 0.0, 0.0), rot_mat=None):
        """Closed capped cylinder or frustum centered at `center`."""
        if rot_mat is not None:
            m_rot = rot_mat.to_4x4()
        else:
            m_rot = (Matrix.Rotation(rot_euler[2], 4, 'Z') @
                     Matrix.Rotation(rot_euler[1], 4, 'Y') @
                     Matrix.Rotation(rot_euler[0], 4, 'X'))
        m_loc = Matrix.Translation(Vector(center))
        res = bmesh.ops.create_cone(
            self.bm,
            cap_ends=True,
            cap_tris=False,
            segments=segs,
            radius1=max(0.01, r_bot),
            radius2=max(0.01, r_top),
            depth=height,
            matrix=m_loc @ m_rot,
        )
        verts = set(res["verts"])
        faces = [f for f in self.bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat_name)

    def add_sphere(self, center, radius, mat_name, segs=10, rings=6, scale=(1.0, 1.0, 1.0)):
        """Closed UV sphere / ellipsoid."""
        m_loc = Matrix.Translation(Vector(center))
        m_scale = Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        res = bmesh.ops.create_uvsphere(
            self.bm,
            u_segments=segs,
            v_segments=rings,
            radius=radius,
            matrix=m_loc @ m_scale,
        )
        verts = set(res["verts"])
        faces = [f for f in self.bm.faces if all(v in verts for v in f.verts)]
        self._tag_faces(faces, mat_name)

    def add_dome(self, center, radius, height, mat_name, segs=14, rings=5):
        """Closed dome (hemisphere/onion dome with flat bottom cap)."""
        cx, cy, cz = center
        mi = self.mat_idx(mat_name)
        ring_verts = []
        for ir in range(rings):
            phi = (ir / rings) * (math.pi * 0.5)
            r = radius * math.cos(phi)
            z = cz + height * math.sin(phi)
            rv = []
            for ia in range(segs):
                a = 2.0 * math.pi * ia / segs
                rv.append(self.bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z)))
            ring_verts.append(rv)
        apex = self.bm.verts.new((cx, cy, cz + height))
        # Bottom cap
        f_bot = self.bm.faces.new(list(reversed(ring_verts[0])))
        f_bot.material_index = mi
        # Side quads
        for ir in range(rings - 1):
            r0, r1 = ring_verts[ir], ring_verts[ir + 1]
            for ia in range(segs):
                ib = (ia + 1) % segs
                f = self.bm.faces.new((r0[ia], r0[ib], r1[ib], r1[ia]))
                f.material_index = mi
        # Top cap tris
        top_r = ring_verts[-1]
        for ia in range(segs):
            ib = (ia + 1) % segs
            f = self.bm.faces.new((top_r[ia], top_r[ib], apex))
            f.material_index = mi

    def add_torus(self, center, major_r, minor_r, mat_name, major_segs=18, minor_segs=8,
                  rot_mat=None):
        """Closed watertight torus."""
        mi = self.mat_idx(mat_name)
        c = Vector(center)
        rm = rot_mat if rot_mat is not None else Matrix.Identity(3)
        rings = []
        for i in range(major_segs):
            u = 2.0 * math.pi * i / major_segs
            cu, su = math.cos(u), math.sin(u)
            ring = []
            for j in range(minor_segs):
                v = 2.0 * math.pi * j / minor_segs
                cv, sv = math.cos(v), math.sin(v)
                rr = major_r + minor_r * cv
                local = Vector((rr * cu, rr * su, minor_r * sv))
                p = c + (rm @ local)
                ring.append(self.bm.verts.new(p))
            rings.append(ring)
        for i in range(major_segs):
            r0 = rings[i]
            r1 = rings[(i + 1) % major_segs]
            for j in range(minor_segs):
                jn = (j + 1) % minor_segs
                f = self.bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                f.material_index = mi

    def add_extruded_poly(self, pts_2d, z_bot, z_top, mat_name, mat_top=None):
        """Closed prism from a 2D CCW polygon."""
        n = len(pts_2d)
        mi = self.mat_idx(mat_name)
        mi_top = self.mat_idx(mat_top) if mat_top else mi
        v_bot = [self.bm.verts.new((x, y, z_bot)) for x, y in pts_2d]
        v_top = [self.bm.verts.new((x, y, z_top)) for x, y in pts_2d]
        f_bot = self.bm.faces.new(list(reversed(v_bot)))
        f_bot.material_index = mi
        f_top = self.bm.faces.new(v_top)
        f_top.material_index = mi_top
        for i in range(n):
            j = (i + 1) % n
            f = self.bm.faces.new((v_bot[i], v_bot[j], v_top[j], v_top[i]))
            f.material_index = mi

    def add_lofted_tube(self, profiles, mat_name, closed_loop=False):
        """
        Loft a sequence of equal-length 3D vertex rings into a closed watertight solid.
        If closed_loop is False, caps the start and end rings.
        """
        mi = self.mat_idx(mat_name)
        n_prof = len(profiles)
        n_ring = len(profiles[0])
        v_rings = [[self.bm.verts.new(p) for p in prof] for prof in profiles]
        limit = n_prof if closed_loop else n_prof - 1
        for i in range(limit):
            r0 = v_rings[i]
            r1 = v_rings[(i + 1) % n_prof]
            for j in range(n_ring):
                jn = (j + 1) % n_ring
                f = self.bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
                f.material_index = mi
        if not closed_loop:
            f0 = self.bm.faces.new(list(reversed(v_rings[0])))
            f0.material_index = mi
            f1 = self.bm.faces.new(v_rings[-1])
            f1.material_index = mi

    def add_sculpted_rock(self, center_xy, z_bot, z_top, r_bot, r_top, mat_name,
                          mat_top=None, n_ang=18, n_rings=6, seed=1.0,
                          taper_bottom=False, flat_top=True, xy_scale=(1.0, 1.0),
                          irregularity=0.22):
        """
        Watertight sculpted Mediterranean limestone rock crag or cliff buttress.
        Uses ridged-rock displacement + stepped strata; never smooth cylinders!
        """
        cx, cy = center_xy
        mi = self.mat_idx(mat_name)
        mi_top = self.mat_idx(mat_top) if mat_top else mi
        sx, sy = xy_scale

        rings = []
        for ir in range(n_rings):
            u = ir / (n_rings - 1)  # 0 at bottom, 1 at top
            z = z_bot + (z_top - z_bot) * u
            if taper_bottom:
                # Organic floating-island stalactite crag taper
                if u < 0.18:
                    r_base = r_bot * (0.18 + 3.2 * u)
                elif u < 0.72:
                    r_base = r_bot * (0.75 + 0.35 * ((u - 0.18) / 0.54))
                else:
                    r_base = r_top * (1.06 - 0.06 * ((u - 0.72) / 0.28))
            else:
                # Stepped limestone strata taper
                r_base = r_bot * (1.0 - u) + r_top * u
                step = math.sin(u * math.pi * 4.0) * 0.04 * r_base
                r_base += step

            ring = []
            for ia in range(n_ang):
                a = 2.0 * math.pi * ia / n_ang
                disp = ridged_rock(a, u, seed) * irregularity
                if flat_top and ir == n_rings - 1:
                    disp *= 0.65
                r = max(1.5, r_base * (1.0 + disp))
                z_jit = 0.0 if (flat_top and ir == n_rings - 1) else (
                    math.sin(a * 4.0 + seed) * 1.4 * (1.0 - u)
                )
                x = cx + r * math.cos(a) * sx
                y = cy + r * math.sin(a) * sy
                ring.append(self.bm.verts.new((x, y, z + z_jit)))
            rings.append(ring)

        # Bottom cap (apex tip for floating crag, flat cap otherwise)
        if taper_bottom:
            apex = self.bm.verts.new((cx + math.sin(seed) * 4.0, cy + math.cos(seed) * 4.0, z_bot - 14.0))
            r0 = rings[0]
            for ia in range(n_ang):
                ib = (ia + 1) % n_ang
                f = self.bm.faces.new((r0[ib], r0[ia], apex))
                f.material_index = mi
        else:
            f_bot = self.bm.faces.new(list(reversed(rings[0])))
            f_bot.material_index = mi

        # Sides
        for ir in range(n_rings - 1):
            r0, r1 = rings[ir], rings[ir + 1]
            for ia in range(n_ang):
                ib = (ia + 1) % n_ang
                f = self.bm.faces.new((r0[ia], r0[ib], r1[ib], r1[ia]))
                f.material_index = mi

        # Top cap
        f_top = self.bm.faces.new(rings[-1])
        f_top.material_index = mi_top

    def add_arch_gate(self, center, tangent, width, height, depth, pillar_w,
                      mat_stone, mat_trim, mat_glow=None, segs=8):
        """
        Watertight open-air stone archway straddling a ramp or path.
        `tangent` points along the path; arch spans perpendicular to tangent.
        """
        c = Vector(center)
        fwd = Vector((tangent.x, tangent.y, 0.0)).normalized()
        up = Vector((0.0, 0.0, 1.0))
        right = fwd.cross(up).normalized()
        rot_m = Matrix((right, fwd, up)).transposed()

        half_w = width * 0.5
        pillar_h = height * 0.58
        arch_r = half_w - pillar_w * 0.35

        # Left & Right stone pillars + plinths + capitals
        for side in (-1.0, 1.0):
            p_base = c + right * (side * (half_w - pillar_w * 0.5))
            self.add_box(p_base + Vector((0, 0, pillar_h * 0.5)),
                         (pillar_w, depth, pillar_h), mat_stone, rot_mat=rot_m)
            self.add_box(p_base + Vector((0, 0, 0.9)),
                         (pillar_w + 1.2, depth + 1.2, 1.8), mat_trim, rot_mat=rot_m)
            self.add_box(p_base + Vector((0, 0, pillar_h)),
                         (pillar_w + 1.0, depth + 1.0, 1.4), mat_trim, rot_mat=rot_m)

        # Semicircular voussoir arch segments (closed lofted arch)
        arch_center = c + Vector((0, 0, pillar_h))
        r_in = max(2.0, half_w - pillar_w)
        r_out = half_w + 0.6
        profiles = []
        for i in range(segs + 1):
            a = math.pi * (i / segs)
            ca, sa = math.cos(a), math.sin(a)
            p_in = arch_center + right * (r_in * ca) + up * (r_in * sa)
            p_out = arch_center + right * (r_out * ca) + up * (r_out * sa)
            hd = depth * 0.5
            prof = [
                p_in - fwd * hd,
                p_out - fwd * hd,
                p_out + fwd * hd,
                p_in + fwd * hd,
            ]
            profiles.append(prof)
        self.add_lofted_tube(profiles, mat_stone, closed_loop=False)

        # Keystone at apex
        apex_p = arch_center + up * ((r_in + r_out) * 0.5)
        self.add_box(apex_p, (pillar_w * 0.85, depth + 1.0, (r_out - r_in) + 1.4),
                     mat_trim, rot_mat=rot_m)

        # Optional glowing inner energy arch trim
        if mat_glow:
            g_profs = []
            rg_in = r_in - 0.55
            rg_out = r_in + 0.15
            for i in range(segs + 1):
                a = math.pi * (i / segs)
                ca, sa = math.cos(a), math.sin(a)
                pi_v = arch_center + right * (rg_in * ca) + up * (rg_in * sa)
                po_v = arch_center + right * (rg_out * ca) + up * (rg_out * sa)
                g_profs.append([
                    pi_v - fwd * 0.45,
                    po_v - fwd * 0.45,
                    po_v + fwd * 0.45,
                    pi_v + fwd * 0.45,
                ])
            self.add_lofted_tube(g_profs, mat_glow, closed_loop=False)

    def add_cypress_tree(self, base_pos, height=13.0, radius=2.1):
        """Slender Mediterranean cypress tree (trunk + 3 tiered dark-green cones)."""
        bx, by, bz = base_pos
        self.add_cylinder((bx, by, bz + height * 0.15), radius * 0.24, radius * 0.16,
                          height * 0.30, 6, "Dark_Timber")
        self.add_cylinder((bx, by, bz + height * 0.45), radius, radius * 0.45,
                          height * 0.42, 7, "Foliage_Cypress")
        self.add_cylinder((bx, by, bz + height * 0.72), radius * 0.75, radius * 0.22,
                          height * 0.38, 7, "Foliage_Cypress")
        self.add_cylinder((bx, by, bz + height * 0.92), radius * 0.32, 0.08,
                          height * 0.22, 6, "Foliage_Cypress")

    def add_moss_cluster(self, center, radius=3.5, count=3, seed=1.0):
        """Organic cluster of olive/moss bushes tucked on cliff ledges."""
        cx, cy, cz = center
        for i in range(count):
            a = 2.0 * math.pi * i / count + seed
            d = radius * 0.42 if i > 0 else 0.0
            r = radius * (0.75 - 0.12 * i)
            self.add_sphere(
                (cx + math.cos(a) * d, cy + math.sin(a) * d, cz + r * 0.45),
                r, "Foliage_Moss", segs=8, rings=5, scale=(1.15, 1.0, 0.65)
            )

    def add_banner(self, top_center, normal_xy, width=3.4, length=9.5, mat_name="Banner_Crimson"):
        """Hanging medieval/Mediterranean cloth pennant with brass rod (closed solid)."""
        c = Vector(top_center)
        n = Vector((normal_xy[0], normal_xy[1], 0.0)).normalized()
        up = Vector((0.0, 0.0, 1.0))
        right = up.cross(n).normalized()
        rot_m = Matrix((right, n, up)).transposed()
        # Brass mounting bar
        self.add_cylinder(c, 0.25, 0.25, width + 1.0, 6, "Brass_Gilded",
                          rot_mat=rot_m @ Matrix.Rotation(math.pi * 0.5, 3, 'Y'))
        # Main banner slab
        self.add_box(c - Vector((0, 0, length * 0.5)), (width, 0.35, length),
                     mat_name, rot_mat=rot_m)
        # Gold trim bar near bottom
        self.add_box(c - Vector((0, 0, length - 0.9)), (width + 0.1, 0.45, 0.7),
                     "Brass_Gilded", rot_mat=rot_m)

    def finalize(self):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for mat in self.mat_list:
            mesh.materials.append(mat)
        obj = bpy.data.objects.new(self.name, mesh)
        COLS[self.col_name].objects.link(obj)
        return obj


# ---------------------------------------------------------------------------
# Reusable Architectural Component Builders
# ---------------------------------------------------------------------------
def build_spiral_ramp_segment(mb: MeshBuilder, t0: float, t1: float, steps: int = 12,
                              width: float = 18.0, add_windows: bool = True,
                              add_viaduct: bool = True):
    """
    Wide, open-air terraced stone Spiral Upgrade Ramp carved into the cliffside:
    - Paved travertine roadbed (18 studs wide)
    - Thick retaining wall descending deep into the cliff rock
    - Perimeter outer stone balustrade + stone bollards
    - Arched masonry viaduct piers along the outer face
    - Recessed glowing arched windows in the retaining wall
    - Inlaid glowing cyan chevron guide markers along the ramp center
    """
    half_w = width * 0.5
    deck_thick = 2.6
    wall_drop = 15.0  # Extends down into the mountain so there is never a gap

    # 1. Roadbed + retaining wall solid loft
    deck_profiles = []
    bal_profiles = []
    for i in range(steps + 1):
        t = t0 + (t1 - t0) * (i / steps)
        pos, tang, out, _, _ = spiral_params(t)
        p_in = pos - out * (half_w + 3.0)  # Embedded 3 studs into cliff rock
        p_out = pos + out * half_w

        # Closed 4-vert cross-section for roadbed + deep retaining wall
        deck_profiles.append([
            p_in + Vector((0, 0, -wall_drop)),
            p_out + Vector((0, 0, -wall_drop)),
            p_out + Vector((0, 0, 0.0)),
            p_in + Vector((0, 0, 0.0)),
        ])

        # Outer stone parapet / balustrade wall (height 2.8, thickness 1.4)
        b_in = pos + out * (half_w - 1.4)
        b_out = pos + out * (half_w + 0.1)
        bal_profiles.append([
            b_in + Vector((0, 0, -0.3)),
            b_out + Vector((0, 0, -0.3)),
            b_out + Vector((0, 0, 2.7)),
            b_in + Vector((0, 0, 2.7)),
        ])

    mb.add_lofted_tube(deck_profiles, "Limestone_Light", closed_loop=False)
    mb.add_lofted_tube(bal_profiles, "Limestone_Trim", closed_loop=False)

    # 2. Balustrade posts, arched masonry buttress piers, glowing windows & chevron guides
    for i in range(steps):
        t_mid = t0 + (t1 - t0) * ((i + 0.5) / steps)
        pos, tang, out, _, _ = spiral_params(t_mid)
        fwd_xy = Vector((tang.x, tang.y, 0.0)).normalized()
        up = Vector((0, 0, 1))
        rot_m = Matrix((out, fwd_xy, up)).transposed()

        # Balustrade pillar cap
        p_post = pos + out * (half_w - 0.65) + Vector((0, 0, 1.8))
        mb.add_box(p_post, (2.0, 2.0, 3.6), "Limestone_Light", rot_mat=rot_m)

        # Inlaid cyan guide bar along ramp centerline
        if i % 2 == 0:
            mb.add_box(pos + Vector((0, 0, 0.22)), (3.8, 1.4, 0.45), "Glow_Cyan", rot_mat=rot_m)

        # Arched masonry viaduct buttress pier on outer retaining face
        if add_viaduct and i % 2 == 0:
            pier_p = pos + out * (half_w + 1.0) + Vector((0, 0, -9.5))
            mb.add_box(pier_p, (3.2, 3.4, 19.0), "Limestone_Trim", rot_mat=rot_m)
            # Corbel arch cap under roadbed
            mb.add_box(pos + out * (half_w + 0.8) + Vector((0, 0, -1.6)),
                       (3.8, 6.2, 2.8), "Limestone_Light", rot_mat=rot_m)

        # Recessed glowing arched window in outer retaining wall
        if add_windows and i % 2 == 1:
            win_p = pos + out * (half_w + 0.15) + Vector((0, 0, -6.5))
            mb.add_box(win_p, (0.9, 3.4, 5.2), "Limestone_Trim", rot_mat=rot_m)
            mb.add_box(win_p + out * 0.28, (0.5, 2.1, 3.8), "Glow_Gold", rot_mat=rot_m)


def build_clone_vat(mb: MeshBuilder, base_pos, scale=1.0, rot_z=0.0):
    """
    Copper/Teal Bio-Foundry Clone Vat:
    - Octagonal stone & copper plinth
    - Glowing cyan bio-fluid core inside glass vat shell
    - Ribbed copper vertical struts & domed teal cap with brass finial
    """
    bx, by, bz = base_pos
    s = scale
    # Stone & copper base plinth
    mb.add_cylinder((bx, by, bz + 1.6 * s), 7.2 * s, 6.6 * s, 3.2 * s, 10, "Limestone_Trim")
    mb.add_cylinder((bx, by, bz + 3.8 * s), 6.2 * s, 5.8 * s, 1.4 * s, 10, "Copper_Patina")
    # Glowing cyan bio-fluid core
    mb.add_cylinder((bx, by, bz + 10.6 * s), 4.6 * s, 4.6 * s, 12.2 * s, 12, "Glow_Cyan")
    # Translucent outer vat collar rings (top & bottom brass bands)
    mb.add_cylinder((bx, by, bz + 5.0 * s), 5.4 * s, 5.4 * s, 1.0 * s, 12, "Brass_Gilded")
    mb.add_cylinder((bx, by, bz + 16.4 * s), 5.4 * s, 5.4 * s, 1.0 * s, 12, "Brass_Gilded")
    # 4 vertical copper containment struts
    for k in range(4):
        a = rot_z + k * (math.pi * 0.5)
        sx = bx + math.cos(a) * 5.2 * s
        sy = by + math.sin(a) * 5.2 * s
        mb.add_box((sx, sy, bz + 10.6 * s), (1.1 * s, 1.1 * s, 12.6 * s),
                   "Copper_Patina", rot_euler=(0, 0, a))
    # Copper dome cap + brass finial
    mb.add_dome((bx, by, bz + 16.9 * s), 5.6 * s, 3.8 * s, "Copper_Patina", segs=12, rings=4)
    mb.add_cylinder((bx, by, bz + 21.8 * s), 0.7 * s, 0.2 * s, 2.6 * s, 6, "Brass_Gilded")


def build_cannon_bastion_platform(mb: MeshBuilder, center, radius=11.5, drop_h=22.0):
    """Crenellated circular castle bastion jutting from the East cliff."""
    cx, cy, cz = center
    # Cylindrical stone bastion drum descending into cliff
    mb.add_cylinder((cx, cy, cz - drop_h * 0.5), radius * 0.92, radius, drop_h, 12, "Limestone_Light")
    # Stone cornice ring
    mb.add_cylinder((cx, cy, cz + 0.5), radius + 0.9, radius + 0.9, 1.4, 12, "Limestone_Trim")
    # 8 crenellated merlons around the outer perimeter
    for k in range(8):
        a = math.radians(-110.0 + k * 32.0)
        mx = cx + math.cos(a) * (radius - 0.8)
        my = cy + math.sin(a) * (radius - 0.8)
        mb.add_box((mx, my, cz + 2.6), (2.2, 3.6, 3.2), "Limestone_Light", rot_euler=(0, 0, a))


def build_cannon(mb: MeshBuilder, center, tier=2):
    """Heavy medieval-arcane cannon aimed directly at the Distant Enemy Tower."""
    c = Vector(center)
    to_enemy = ENEMY_TOWER_POS - c
    yaw = math.atan2(to_enemy.y, to_enemy.x)
    elev = math.radians(20.0 + tier * 2.0)

    # Rotating stone/brass turntable base
    mb.add_cylinder((c.x, c.y, c.z + 1.2), 4.6, 4.2, 2.4, 10, "Iron_Dark")
    mb.add_cylinder((c.x, c.y, c.z + 2.5), 3.6, 3.4, 0.8, 10, "Brass_Gilded")

    # Side carriage cheeks
    fwd = Vector((math.cos(yaw), math.sin(yaw), 0.0))
    right = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
    up = Vector((0, 0, 1))
    rot_yaw = Matrix((fwd, right, up)).transposed()
    for s in (-1.0, 1.0):
        mb.add_box(c + right * (s * 2.1) + Vector((0, 0, 4.2)), (5.4, 1.1, 3.4),
                   "Dark_Timber" if tier <= 3 else "Iron_Dark", rot_mat=rot_yaw)

    # Cannon barrel oriented along yaw & elevation
    barrel_len = 9.5 + tier * 1.4
    b_dir = Vector((math.cos(yaw) * math.cos(elev), math.sin(yaw) * math.cos(elev), math.sin(elev))).normalized()
    b_up = right.cross(b_dir).normalized()
    # Cylinder local Z aligns with b_dir
    rot_barrel = Matrix((right, b_up, b_dir)).transposed()
    b_center = c + Vector((0, 0, 5.2)) + b_dir * (barrel_len * 0.35)

    r_breech = 1.65 + tier * 0.14
    r_muzzle = 1.15 + tier * 0.10
    mb.add_cylinder(b_center, r_breech, r_muzzle, barrel_len, 10,
                    "Iron_Dark" if tier < 5 else "Brass_Gilded", rot_mat=rot_barrel)
    # Brass reinforcing bands
    for frac in (-0.32, 0.08, 0.44):
        band_p = b_center + b_dir * (barrel_len * frac)
        mb.add_cylinder(band_p, r_breech * 1.05, r_breech * 1.05, 0.9, 10,
                        "Brass_Gilded", rot_mat=rot_barrel)
    # Glowing arcane core / muzzle ring for T4-T5
    if tier >= 4:
        muzzle_p = b_center + b_dir * (barrel_len * 0.48)
        mb.add_cylinder(muzzle_p, r_muzzle * 1.25, r_muzzle * 1.25, 1.0, 10,
                        "Glow_Cyan" if tier == 5 else "Glow_Gold", rot_mat=rot_barrel)


def build_zip_ring(mb: MeshBuilder, center, tangent_dir, radius=6.8):
    """Glowing cyan Zip-Ring with brass emitter brackets (cleanly spaced, zero clipping)."""
    c = Vector(center)
    fwd = Vector(tangent_dir).normalized()
    up = Vector((0, 0, 1))
    right = fwd.cross(up).normalized()
    up_ortho = right.cross(fwd).normalized()
    # Torus lies in local XY plane -> align local Z with fwd
    rot_m = Matrix((right, up_ortho, fwd)).transposed()
    mb.add_torus(c, radius, 0.72, "Glow_Cyan", major_segs=18, minor_segs=6, rot_mat=rot_m)
    mb.add_torus(c, radius + 0.95, 0.42, "Brass_Gilded", major_segs=18, minor_segs=6, rot_mat=rot_m)
    # 4 brass node clasps
    for k in range(4):
        a = k * (math.pi * 0.5)
        p = c + (right * math.cos(a) + up_ortho * math.sin(a)) * (radius + 0.95)
        mb.add_box(p, (1.5, 1.5, 1.5), "Brass_Gilded", rot_mat=rot_m)


def build_grapple_ring(mb: MeshBuilder, anchor_wall_pos, ring_pos):
    """Overhead Brass Grapple Ring suspended from a cantilevered wall bracket."""
    p_wall = Vector(anchor_wall_pos)
    p_ring = Vector(ring_pos)
    arm_vec = p_ring - p_wall
    arm_len = arm_vec.length
    if arm_len > 0.5:
        d = arm_vec.normalized()
        up = Vector((0, 0, 1))
        right = d.cross(up)
        if right.length < 0.01:
            right = Vector((1, 0, 0))
        right.normalize()
        u2 = right.cross(d).normalized()
        rot_arm = Matrix((right, u2, d)).transposed()
        mb.add_cylinder((p_wall + p_ring) * 0.5, 0.45, 0.35, arm_len, 6, "Iron_Dark", rot_mat=rot_arm)
        mb.add_box(p_wall, (2.2, 2.2, 2.8), "Iron_Dark")
    # Hanging brass grapple ring (vertical orientation)
    ring_c = p_ring - Vector((0, 0, 2.4))
    rot_ring = Matrix.Rotation(math.pi * 0.5, 3, 'X')
    mb.add_torus(ring_c, 2.3, 0.48, "Brass_Gilded", major_segs=14, minor_segs=6, rot_mat=rot_ring)
    mb.add_sphere(p_ring, 0.9, "Glow_Gold", segs=8, rings=5)


# ---------------------------------------------------------------------------
# Collection Builders (00..07 Land, 11..15 Upgrades, 99 Backdrop)
# ---------------------------------------------------------------------------
def build_00_land_starter():
    mb = MeshBuilder("Land_Starter", "00_Land_Starter")

    # 1. Main Floating Mediterranean Limestone Island Base (Z=-92 to Z=0)
    mb.add_sculpted_rock(
        center_xy=(0.0, -8.0), z_bot=-78.0, z_top=0.0,
        r_bot=78.0, r_top=104.0,
        mat_name="Limestone_Cliff", mat_top="Limestone_Light",
        n_ang=28, n_rings=7, seed=1.37,
        taper_bottom=True, flat_top=True, xy_scale=(1.06, 0.96), irregularity=0.16
    )

    # Additional jagged limestone stalactite crags beneath island for dramatic silhouette
    for cx, cy, r_b, z_b, sd in [
        (-48.0, -48.0, 28.0, -56.0, 2.1),
        (52.0, -42.0, 30.0, -60.0, 3.4),
        (-10.0, 42.0, 34.0, -64.0, 4.7),
        (40.0, 28.0, 26.0, -52.0, 5.9),
    ]:
        mb.add_sculpted_rock(
            (cx, cy), z_b, -2.0, r_b * 0.7, r_b,
            "Limestone_Cliff", n_ang=12, n_rings=4, seed=sd,
            taper_bottom=True, flat_top=True, irregularity=0.24
        )

    # 2. Central Starter Carved Limestone Cliff Mountain Core (Z=-4 to Z=38)
    mb.add_sculpted_rock(
        (0.0, 8.0), -4.0, 38.0, 54.0, 36.0,
        "Limestone_Cliff", mat_top="Limestone_Cliff",
        n_ang=20, n_rings=6, seed=7.2, taper_bottom=False, flat_top=False, irregularity=0.26
    )
    # Rugged craggy limestone shoulder outcrops so mountain looks organically carved, not a mesa
    mb.add_sculpted_rock(
        (-18.0, 14.0), 16.0, 44.0, 24.0, 12.0,
        "Limestone_Cliff", n_ang=12, n_rings=4, seed=7.9, flat_top=False, irregularity=0.28
    )
    mb.add_sculpted_rock(
        (16.0, 18.0), 14.0, 42.0, 22.0, 11.0,
        "Limestone_Cliff", n_ang=12, n_rings=4, seed=8.3, flat_top=False, irregularity=0.28
    )
    # West Cloning Bay rock shoulder
    mb.add_sculpted_rock(
        (-58.0, -24.0), -4.0, 2.0, 24.0, 22.0,
        "Limestone_Cliff", mat_top="Limestone_Light",
        n_ang=14, n_rings=3, seed=8.5, flat_top=True, irregularity=0.14
    )

    # 3. Astrolabe Spawn Plaza (SW Harbor, X=-44, Y=-68, Z=0)
    sp = Vector((-44.0, -68.0, 0.0))
    mb.add_cylinder(sp + Vector((0, 0, 0.45)), 21.0, 20.5, 0.9, 20, "Marble_Cream")
    mb.add_torus(sp + Vector((0, 0, 0.95)), 18.2, 0.55, "Brass_Gilded", major_segs=24, minor_segs=6)
    mb.add_torus(sp + Vector((0, 0, 0.95)), 11.4, 0.45, "Brass_Gilded", major_segs=20, minor_segs=6)
    mb.add_torus(sp + Vector((0, 0, 0.95)), 5.2, 0.35, "Brass_Gilded", major_segs=16, minor_segs=6)
    # 8 compass rays inlaid on Astrolabe
    for k in range(8):
        a = k * (math.pi * 0.25)
        mb.add_box(sp + Vector((math.cos(a) * 11.5, math.sin(a) * 11.5, 0.95)),
                   (13.0, 0.75, 0.35), "Brass_Gilded", rot_euler=(0, 0, a))
    # 4 low stone harbor lanterns around Spawn
    for a_deg in (-160, -110, -55, 15):
        a = math.radians(a_deg)
        lp = sp + Vector((math.cos(a) * 21.8, math.sin(a) * 21.8, 0.0))
        mb.add_box(lp + Vector((0, 0, 2.4)), (2.0, 2.0, 4.8), "Limestone_Trim")
        mb.add_box(lp + Vector((0, 0, 5.5)), (1.4, 1.4, 1.6), "Glow_Gold")
        mb.add_cylinder(lp + Vector((0, 0, 6.9)), 1.6, 0.3, 1.2, 4, "Copper_Patina",
                        rot_euler=(0, 0, math.pi * 0.25))

    # 4. Starter Spiral Upgrade Ramp Segment (t=0.00 to 0.24)
    build_spiral_ramp_segment(mb, 0.00, 0.24, steps=10, width=18.0, add_windows=True, add_viaduct=True)

    # 5. Recessed Expansion Socket Frames (subtle architectural pads on starter plateau)
    for sx, sy in [(8.0, -76.0), (58.0, -40.0), (-74.0, -12.0)]:
        mb.add_box((sx, sy, 0.35), (16.0, 12.0, 0.7), "Limestone_Trim")

    # 6. Starter West Waterfall cascading off the SW cliff edge
    wf_profs = []
    wf_pts = [
        (-74.0, -46.0, 1.0),
        (-84.0, -56.0, 0.0),
        (-92.0, -64.0, -12.0),
        (-96.0, -68.0, -34.0),
        (-98.0, -70.0, -62.0),
    ]
    for p in wf_pts:
        pv = Vector(p)
        side = Vector((-0.7, 0.7, 0.0)) * 3.8
        thick = Vector((0.7, 0.7, 0.0)) * 1.1
        wf_profs.append([pv - side, pv + side, pv + side + thick, pv - side + thick])
    mb.add_lofted_tube(wf_profs, "Water_Turquoise", closed_loop=False)
    mb.add_sphere((-84.0, -56.0, 0.2), 4.2, "Water_Foam", segs=8, rings=5, scale=(1.3, 1.1, 0.45))

    # 7. Starter Cypress Trees & Moss Clusters
    for tx, ty, tz, th in [
        (-72.0, -56.0, 0.0, 13.0),
        (-20.0, -82.0, 0.0, 11.5),
        (-80.0, -32.0, 0.0, 14.0),
        (36.0, -68.0, 0.0, 12.5),
    ]:
        mb.add_cypress_tree((tx, ty, tz), height=th, radius=2.1)
    for mx, my, mz, mr, sd in [
        (-66.0, -62.0, 0.0, 4.2, 1.1),
        (-22.0, -56.0, 0.0, 3.8, 2.3),
        (34.0, -54.0, 0.0, 4.0, 3.5),
    ]:
        mb.add_moss_cluster((mx, my, mz), radius=mr, count=3, seed=sd)

    mb.finalize()


def build_01_land_foundry_t1t2():
    mb = MeshBuilder("Land_Foundry_T1T2", "01_Land_Foundry_T1T2")

    # West Bio-Foundry stone terrace & cliff buttress
    mb.add_sculpted_rock(
        (-74.0, -10.0), -18.0, 3.0, 26.0, 24.0,
        "Limestone_Cliff", mat_top="Limestone_Light",
        n_ang=14, n_rings=4, seed=11.4, flat_top=True, irregularity=0.16
    )
    # Stone retaining parapet along West Foundry edge
    mb.add_box((-92.0, -10.0, 4.4), (2.2, 26.0, 2.8), "Limestone_Trim")
    # Copper bio-conduit channel connecting Vat #2 terrace into Cloning Bay
    mb.add_box((-66.0, -18.0, 3.2), (16.0, 4.2, 1.2), "Copper_Patina", rot_euler=(0, 0, math.radians(-30)))
    mb.add_box((-66.0, -18.0, 3.8), (15.0, 1.6, 0.5), "Glow_Cyan", rot_euler=(0, 0, math.radians(-30)))

    # Spiral Upgrade Ramp continuation (t=0.24 to 0.44)
    build_spiral_ramp_segment(mb, 0.24, 0.44, steps=10, width=18.0, add_windows=True, add_viaduct=True)

    # Greenery along the West Foundry terrace
    mb.add_cypress_tree((-86.0, -24.0, 2.5), height=14.0, radius=2.2)
    mb.add_moss_cluster((-84.0, 4.0, 2.8), radius=4.0, count=3, seed=4.2)

    mb.finalize()


def build_02_land_armory_t2t3():
    mb = MeshBuilder("Land_Armory_T2T3", "02_Land_Armory_T2T3")

    # 1. Mid-Front Sculpted Cliff Shelf for Wind-Temple Armory & Acrobat Terrace (Z=34)
    # Positioned cleanly on the mid-cliff shoulder (-34, -26, 34) so Spawn POV stays wide open!
    mb.add_sculpted_rock(
        (-34.0, -26.0), 14.0, 34.0, 18.0, 18.0,
        "Limestone_Cliff", mat_top="Limestone_Light",
        n_ang=14, n_rings=4, seed=14.8, flat_top=True, irregularity=0.18
    )
    # Stone parapet around the Armory terrace
    for k in range(5):
        a = math.radians(-165.0 + k * 28.0)
        px = -34.0 + math.cos(a) * 16.5
        py = -26.0 + math.sin(a) * 16.5
        mb.add_box((px, py, 35.4), (2.0, 5.2, 2.8), "Limestone_Trim", rot_euler=(0, 0, a))

    # 2. Open-Air Timber & White-Sail Wind-Temple Armory Pavilion on the terrace (Z=34..50)
    ac = Vector((-34.0, -26.0, 34.0))
    # Raised stone training deck
    mb.add_box(ac + Vector((0, 0, 0.8)), (20.0, 14.5, 1.6), "Marble_Cream",
               rot_euler=(0, 0, math.radians(-22)))
    rot_arm = Matrix.Rotation(math.radians(-22), 3, 'Z')
    # 6 tall dark timber pergola posts
    for sx in (-8.2, 0.0, 8.2):
        for sy in (-5.6, 5.6):
            p = ac + rot_arm @ Vector((sx, sy, 8.2))
            mb.add_box(p, (1.3, 1.3, 14.0), "Dark_Timber", rot_mat=rot_arm)
    # Timber roof beams
    for sy in (-5.6, 5.6):
        mb.add_box(ac + rot_arm @ Vector((0, sy, 15.2)), (19.5, 1.4, 1.4), "Dark_Timber", rot_mat=rot_arm)
    for sx in (-8.2, 0.0, 8.2):
        mb.add_box(ac + rot_arm @ Vector((sx, 0, 15.6)), (1.3, 13.6, 1.2), "Dark_Timber", rot_mat=rot_arm)
    # Billowing white-cream Mediterranean sailcloth canopies (closed curved slabs)
    for sx_off in (-4.1, 4.1):
        sail_profs = []
        for i in range(6):
            u = i / 5.0
            y_l = -5.4 + 10.8 * u
            z_sag = 15.8 + math.sin(u * math.pi) * 2.2
            p0 = ac + rot_arm @ Vector((sx_off - 3.5, y_l, z_sag))
            p1 = ac + rot_arm @ Vector((sx_off + 3.5, y_l, z_sag))
            sail_profs.append([p0, p1, p1 + Vector((0, 0, 0.45)), p0 + Vector((0, 0, 0.45))])
        mb.add_lofted_tube(sail_profs, "Sail_Cream", closed_loop=False)

    # 3. Cliffside Sky-Skiff Pier (SE Cliff Edge, X=52, Y=-82, Z=0)
    pier_dir = Vector((0.45, -0.89, 0.0)).normalized()
    pier_right = Vector((pier_dir.y, -pier_dir.x, 0.0))
    pier_rot = Matrix((pier_right, pier_dir, Vector((0, 0, 1)))).transposed()
    pier_start = Vector((44.0, -74.0, 0.4))
    pier_len = 28.0
    # Timber deck planks
    mb.add_box(pier_start + pier_dir * (pier_len * 0.5), (10.5, pier_len, 1.2),
               "Dark_Timber", rot_mat=pier_rot)
    # Supporting timber pilings & cross-braces
    for d in (4.0, 12.0, 20.0, 26.5):
        for s in (-4.2, 4.2):
            p = pier_start + pier_dir * d + pier_right * s
            mb.add_cylinder(p - Vector((0, 0, 5.0)), 0.75, 0.75, 12.0, 6, "Dark_Timber")
            # Mooring bollards above deck
            mb.add_cylinder(p + Vector((0, 0, 1.6)), 0.65, 0.75, 2.2, 6, "Brass_Gilded")

    # Hanging banner & greenery on Armory cliff
    mb.add_banner(ac + Vector((-6.0, -13.0, 0.0)), (-0.4, -0.9), width=3.4, length=10.5)
    mb.add_moss_cluster(ac + Vector((12.0, -8.0, 0.2)), radius=3.5, count=3, seed=6.1)

    mb.finalize()


def build_03_land_vault_t1t3():
    mb = MeshBuilder("Land_Vault_T1T3", "03_Land_Vault_T1T3")

    # 1. Stepped Marble Podium & Courtyard for Grand Bank Vault (X=8, Y=-76, Z=0)
    bc = Vector((8.0, -76.0, 0.0))
    mb.add_box(bc + Vector((0, 0, 0.6)), (34.0, 28.0, 1.2), "Limestone_Light")
    mb.add_box(bc + Vector((0, 0, 1.5)), (31.0, 25.0, 0.9), "Marble_Cream")
    mb.add_box(bc + Vector((0, 0, 2.2)), (28.5, 22.5, 0.7), "Marble_Cream")

    # 2. East-Southeast Sculpted Cliff Crag for Amethyst Gem Mine & Refinery (X=68, Y=-34)
    mb.add_sculpted_rock(
        (66.0, -30.0), -6.0, 26.0, 28.0, 20.0,
        "Limestone_Cliff", mat_top="Limestone_Light",
        n_ang=16, n_rings=5, seed=21.7, flat_top=True, irregularity=0.22
    )
    # Flat stone terrace in front of mine & refinery
    mb.add_sculpted_rock(
        (78.0, -38.0), -18.0, 1.0, 22.0, 22.0,
        "Limestone_Cliff", mat_top="Limestone_Light",
        n_ang=14, n_rings=4, seed=23.2, flat_top=True, irregularity=0.14
    )

    # 3. Twin Harbor Gate Towers Base Piers & Arched Sea-Gate Bridge (SE Harbor, X=26, Y=-94)
    gc = Vector((26.0, -94.0, 0.0))
    g_rot = Matrix.Rotation(math.radians(18.0), 3, 'Z')
    # Left & right stone foundation piers descending into cliff
    for s in (-11.0, 11.0):
        p = gc + g_rot @ Vector((s, 0.0, -4.0))
        mb.add_box(p, (10.5, 10.5, 16.0), "Limestone_Light", rot_mat=g_rot)
    # Arched stone bridge connecting the twin towers
    mb.add_arch_gate(gc + Vector((0, 0, 0.0)), g_rot @ Vector((0, 1, 0)),
                     width=15.0, height=13.5, depth=6.5, pillar_w=2.8,
                     mat_stone="Limestone_Light", mat_trim="Limestone_Trim", segs=8)

    # 4. East Cascading Turquoise Waterfall spilling past the Gem Refinery cliff
    wf_profs = []
    wf_pts = [
        (82.0, -46.0, 2.0),
        (92.0, -54.0, 0.5),
        (98.0, -60.0, -14.0),
        (101.0, -64.0, -38.0),
        (102.0, -66.0, -65.0),
    ]
    for p in wf_pts:
        pv = Vector(p)
        side = Vector((0.6, 0.8, 0.0)) * 4.2
        thick = Vector((0.8, -0.6, 0.0)) * 1.1
        wf_profs.append([pv - side, pv + side, pv + side + thick, pv - side + thick])
    mb.add_lofted_tube(wf_profs, "Water_Turquoise", closed_loop=False)
    mb.add_sphere((88.0, -50.0, 1.0), 4.6, "Water_Foam", segs=8, rings=5, scale=(1.3, 1.1, 0.45))

    mb.add_cypress_tree((56.0, -60.0, 0.0), height=13.5, radius=2.1)
    mb.add_moss_cluster((72.0, -52.0, 0.8), radius=3.8, count=3, seed=7.7)

    mb.finalize()


def build_04_land_battery_mid_t2t3():
    mb = MeshBuilder("Land_BatteryMid_T2T3", "04_Land_BatteryMid_T2T3")

    # Mid-elevation sculpted limestone cliff mountain (Z=24 to Z=70)
    mb.add_sculpted_rock(
        (4.0, 6.0), 22.0, 72.0, 48.0, 32.0,
        "Limestone_Cliff", mat_top="Limestone_Cliff",
        n_ang=20, n_rings=6, seed=31.4, flat_top=False, irregularity=0.24
    )
    # Craggy peak shoulder for Stage 2 silhouette
    mb.add_sculpted_rock(
        (-8.0, 14.0), 50.0, 78.0, 22.0, 10.0,
        "Limestone_Cliff", n_ang=12, n_rings=4, seed=33.1, flat_top=False, irregularity=0.26
    )

    # Crenellated T2 Cannon Bastion (East mid-lower cliff, Z=30)
    build_cannon_bastion_platform(mb, (68.0, -6.0, 30.0), radius=11.5, drop_h=24.0)
    # Crenellated T3 Cannon Bastion (East-NE mid cliff, Z=48)
    build_cannon_bastion_platform(mb, (58.0, 24.0, 48.0), radius=11.5, drop_h=26.0)

    # Spiral Ramp continuation (t=0.44 to 0.58 - stays solidly grounded on mid-cliff!)
    build_spiral_ramp_segment(mb, 0.44, 0.58, steps=8, width=18.0, add_windows=True, add_viaduct=True)

    # Crimson banners & Mediterranean greenery
    mb.add_banner((44.0, -28.0, 38.0), (0.7, -0.7), width=3.4, length=10.5)
    mb.add_banner((18.0, -48.0, 56.0), (0.3, -0.95), width=3.4, length=10.5)
    mb.add_cypress_tree((54.0, -20.0, 28.0), height=12.0, radius=1.9)
    mb.add_moss_cluster((44.0, 14.0, 46.0), radius=4.2, count=3, seed=9.1)

    mb.finalize()


def build_05_land_foundry_upper_t3t5():
    mb = MeshBuilder("Land_FoundryUpper_T3T5", "05_Land_FoundryUpper_T3T5")

    # Sculpted West-Northwest cliff shoulder supporting Triple Mega-Bay Vat Rotunda (Z=22)
    mb.add_sculpted_rock(
        (-68.0, 18.0), -10.0, 22.0, 28.0, 24.0,
        "Limestone_Cliff", mat_top="Limestone_Light",
        n_ang=16, n_rings=4, seed=41.2, flat_top=True, irregularity=0.18
    )
    # Circular marble foundation terrace for Rotunda
    mb.add_cylinder((-68.0, 18.0, 23.0), 21.0, 20.2, 2.2, 16, "Limestone_Light")

    # Grand stone chute/ramp descending from Mega-Bay Rotunda directly into Unified Cloning Bay!
    chute_profs = []
    for i in range(7):
        u = i / 6.0
        p = Vector((-68.0, 18.0, 22.5)).lerp(Vector((-62.0, -22.0, 3.0)), u)
        side = Vector((1.0, 0.15, 0.0)).normalized() * 6.5
        chute_profs.append([
            p - side - Vector((0, 0, 5.0)),
            p + side - Vector((0, 0, 5.0)),
            p + side,
            p - side,
        ])
    mb.add_lofted_tube(chute_profs, "Limestone_Light", closed_loop=False)
    # Glowing cyan guide strip down the chute
    for i in range(5):
        u = (i + 0.5) / 5.0
        p = Vector((-68.0, 18.0, 22.8)).lerp(Vector((-62.0, -22.0, 3.3)), u)
        mb.add_box(p, (2.4, 3.2, 0.5), "Glow_Cyan", rot_euler=(math.radians(26), 0, math.radians(-8)))

    mb.add_cypress_tree((-88.0, 12.0, 20.0), height=14.0, radius=2.1)
    mb.add_moss_cluster((-54.0, 32.0, 21.0), radius=4.0, count=3, seed=12.3)

    mb.finalize()


def build_06_land_battery_high_t4t5():
    mb = MeshBuilder("Land_BatteryHigh_T4T5", "06_Land_BatteryHigh_T4T5")

    # Upper sculpted limestone cliff mountain (Z=60 to Z=106)
    mb.add_sculpted_rock(
        (2.0, 4.0), 58.0, 106.0, 38.0, 28.0,
        "Limestone_Cliff", mat_top="Limestone_Light",
        n_ang=20, n_rings=5, seed=51.8, flat_top=True, irregularity=0.19
    )

    # Crenellated T4 Cannon Bastion (East high cliff, Z=72)
    build_cannon_bastion_platform(mb, (48.0, -14.0, 72.0), radius=11.0, drop_h=24.0)
    # Crenellated T5 Apex Cannon Bastion (NE upper cliff, Z=92)
    build_cannon_bastion_platform(mb, (42.0, 16.0, 92.0), radius=11.0, drop_h=22.0)

    # Upper Spiral Upgrade Ramp (t=0.58 to 1.00)
    build_spiral_ramp_segment(mb, 0.58, 1.00, steps=16, width=18.0, add_windows=True, add_viaduct=True)

    # High cliff banners & cypress
    mb.add_banner((-6.0, -40.0, 86.0), (-0.15, -0.98), width=3.6, length=11.0)
    mb.add_banner((26.0, -30.0, 96.0), (0.65, -0.75), width=3.6, length=11.0)
    mb.add_cypress_tree((-28.0, -20.0, 76.0), height=11.5, radius=1.8)

    mb.finalize()


def build_07_land_summit_t5():
    mb = MeshBuilder("Land_Summit_T5", "07_Land_Summit_T5")

    # Summit limestone peak (Z=94 to Z=114)
    mb.add_sculpted_rock(
        (0.0, 2.0), 92.0, 114.0, 31.0, 29.0,
        "Limestone_Cliff", mat_top="Marble_Cream",
        n_ang=20, n_rings=4, seed=62.5, flat_top=True, irregularity=0.12
    )
    # Circular Marble Summit Plaza with gilded rim (Z=114..116)
    mb.add_cylinder((0.0, 2.0, 115.0), 28.5, 28.0, 2.0, 24, "Marble_Cream")
    mb.add_torus((0.0, 2.0, 116.1), 27.6, 0.65, "Brass_Gilded", major_segs=24, minor_segs=6)

    # Perimeter stone balustrade pillars around Summit Plaza
    for k in range(16):
        a = 2.0 * math.pi * k / 16
        px = 0.0 + math.cos(a) * 26.8
        py = 2.0 + math.sin(a) * 26.8
        mb.add_box((px, py, 117.6), (1.8, 1.8, 3.2), "Marble_Cream", rot_euler=(0, 0, a))

    # Grand Marble Staircase connecting top of Spiral Ramp (t=1.0, Z=107) to Summit Plaza (Z=115)
    p_end, tang, out, _, _ = spiral_params(1.0)
    for s in range(6):
        u = (s + 0.5) / 6.0
        sp = p_end.lerp(Vector((16.0, 14.0, 115.0)), u)
        mb.add_box(sp - Vector((0, 0, 1.0)), (12.0, 3.2, 2.4), "Marble_Cream",
                   rot_euler=(0, 0, math.radians(35)))

    mb.finalize()


def build_11_upgrades_t1():
    mb = MeshBuilder("Upgrades_T1", "11_Upgrades_T1")

    # 1. Clone Vat #1 (Unified Cloning Bay starter vat, SW foot of spiral)
    build_clone_vat(mb, (-66.0, -34.0, 2.0), scale=1.05, rot_z=0.3)

    # 2. T1 Launch Ring (glowing cyan portal arch straddling spiral ramp at t=0.14)
    p1, tang1, _, _, _ = spiral_params(0.14)
    mb.add_arch_gate(p1, tang1, width=19.5, height=18.0, depth=4.4, pillar_w=3.0,
                     mat_stone="Limestone_Light", mat_trim="Brass_Gilded",
                     mat_glow="Glow_Cyan", segs=10)
    # Floating inner cyan launch ring torus (coplanar with arch opening)
    fwd1 = Vector((tang1.x, tang1.y, 0.0)).normalized()
    right1 = fwd1.cross(Vector((0, 0, 1))).normalized()
    rot1 = Matrix((right1, Vector((0, 0, 1)), fwd1)).transposed()
    mb.add_torus(p1 + Vector((0, 0, 10.4)), 6.2, 0.55, "Glow_Cyan",
                 major_segs=18, minor_segs=6, rot_mat=rot1)

    # 3. mine_t1: Timber-framed Amethyst Mine Tunnel carved into SE cliff (X=64, Y=-42, Z=0)
    mc = Vector((66.0, -42.0, 0.0))
    m_rot = Matrix.Rotation(math.radians(-42.0), 3, 'Z')
    # Heavy stone & timber mine portal frame
    for s in (-5.2, 5.2):
        mb.add_box(mc + m_rot @ Vector((s, 0.0, 5.2)), (2.0, 4.2, 10.4), "Dark_Timber", rot_mat=m_rot)
    mb.add_box(mc + m_rot @ Vector((0.0, 0.0, 10.8)), (13.6, 4.6, 2.0), "Dark_Timber", rot_mat=m_rot)
    # Dark interior recess block
    mb.add_box(mc + m_rot @ Vector((0.0, 1.4, 5.0)), (8.6, 2.4, 9.6), "Iron_Dark", rot_mat=m_rot)
    # Glowing Amethyst crystal clusters peeking out of the mine entrance
    for ox, oy, oz, h, rx in [
        (-3.2, -1.8, 2.2, 4.8, 0.22),
        (-1.5, -2.2, 1.6, 3.6, -0.15),
        (3.4, -1.6, 2.5, 5.4, -0.25),
        (2.0, -2.4, 1.4, 3.2, 0.18),
    ]:
        mb.add_cylinder(mc + m_rot @ Vector((ox, oy, oz)), 1.0, 0.15, h, 6,
                        "Glow_Amethyst", rot_mat=m_rot @ Matrix.Rotation(rx, 3, 'Y'))

    mb.finalize()


def build_12_upgrades_t2():
    mb = MeshBuilder("Upgrades_T2", "12_Upgrades_T2")

    # 1. Clone Vat #2 (Bio-Foundry West bay in Unified Cloning Bay)
    build_clone_vat(mb, (-76.0, -14.0, 3.0), scale=1.08, rot_z=0.6)

    # 2. Grand Bank Vault (TRUE spacious walk-in classical marble temple at X=8, Y=-76, Z=2.5)
    # Footprint 26x20 studs, height 23 studs (4x player height = spacious walk-in!)
    bc = Vector((8.0, -76.0, 2.5))
    # Rear & side thick marble walls (leaving front portico wide open!)
    mb.add_box(bc + Vector((0, 8.8, 7.2)), (24.0, 2.0, 14.4), "Marble_Cream")   # Back wall
    mb.add_box(bc + Vector((-11.0, 1.2, 7.2)), (2.0, 15.2, 14.4), "Marble_Cream")  # West wall
    mb.add_box(bc + Vector((11.0, 1.2, 7.2)), (2.0, 15.2, 14.4), "Marble_Cream")   # East wall
    # Front wall flanks leaving a generous 10-stud-wide, 11-stud-tall open walk-in doorway!
    mb.add_box(bc + Vector((-8.2, -6.2, 7.2)), (5.6, 1.8, 14.4), "Marble_Cream")
    mb.add_box(bc + Vector((8.2, -6.2, 7.2)), (5.6, 1.8, 14.4), "Marble_Cream")
    mb.add_box(bc + Vector((0.0, -6.2, 12.6)), (11.0, 1.8, 3.6), "Marble_Cream")
    # Gilded bronze doorway frame
    mb.add_box(bc + Vector((-5.2, -6.4, 5.5)), (0.9, 2.1, 11.0), "Brass_Gilded")
    mb.add_box(bc + Vector((5.2, -6.4, 5.5)), (0.9, 2.1, 11.0), "Brass_Gilded")
    mb.add_box(bc + Vector((0.0, -6.4, 10.9)), (11.3, 2.1, 1.0), "Brass_Gilded")
    # Interior vaulted gold treasury stack visible through the open walk-in doorway!
    mb.add_box(bc + Vector((0.0, 3.5, 1.6)), (10.0, 5.0, 3.2), "Brass_Gilded")
    mb.add_box(bc + Vector((0.0, 3.5, 4.2)), (7.0, 3.6, 2.4), "Glow_Gold")
    # 6 Front Fluted Classical Marble Columns along the portico
    for cx_off in (-11.2, -6.8, -2.4, 2.4, 6.8, 11.2):
        mb.add_cylinder(bc + Vector((cx_off, -9.8, 7.2)), 1.05, 0.92, 14.2, 10, "Marble_Cream")
        mb.add_box(bc + Vector((cx_off, -9.8, 0.5)), (2.5, 2.5, 1.0), "Marble_Cream")
        mb.add_box(bc + Vector((cx_off, -9.8, 14.4)), (2.6, 2.6, 1.0), "Brass_Gilded")
    # Entablature frieze
    mb.add_box(bc + Vector((0.0, -0.5, 15.6)), (26.4, 22.6, 2.2), "Marble_Cream")
    mb.add_box(bc + Vector((0.0, -0.5, 16.9)), (27.4, 23.6, 0.8), "Brass_Gilded")
    # Triangular Classical Pediment & Terracotta Pitched Roof (extruded gable prism)
    gable_profs = []
    for y_off in (-11.8, 10.8):
        gable_profs.append([
            bc + Vector((-14.2, y_off, 17.2)),
            bc + Vector((14.2, y_off, 17.2)),
            bc + Vector((0.0, y_off, 24.4)),
        ])
    mb.add_lofted_tube(gable_profs, "Terracotta_Roof", closed_loop=False)
    # Front marble pediment face inset
    mb.add_box(bc + Vector((0.0, -11.4, 19.6)), (12.0, 0.8, 2.6), "Brass_Gilded")

    # 3. Dasher Gate (open-air turquoise Upgrade Arch on spiral ramp at t=0.30)
    p2, tang2, _, _, _ = spiral_params(0.30)
    mb.add_arch_gate(p2, tang2, width=19.5, height=18.5, depth=4.4, pillar_w=3.0,
                     mat_stone="Limestone_Light", mat_trim="Copper_Patina",
                     mat_glow="Glow_Cyan", segs=10)

    # 4. T2 Cannon mounted on T2 Bastion
    build_cannon(mb, (68.0, -6.0, 30.8), tier=2)

    # 5. mine_t2: Iron Minecart Tracks & Loaded Amethyst Ore Cart
    mc = Vector((66.0, -42.0, 0.6))
    m_rot = Matrix.Rotation(math.radians(-42.0), 3, 'Z')
    for s in (-1.8, 1.8):
        mb.add_box(mc + m_rot @ Vector((s, -9.0, 0.2)), (0.35, 18.0, 0.35), "Iron_Dark", rot_mat=m_rot)
    # Ore cart sitting on rails outside mine
    cart_p = mc + m_rot @ Vector((0.0, -11.0, 2.0))
    mb.add_box(cart_p, (4.4, 6.2, 2.8), "Dark_Timber", rot_mat=m_rot)
    mb.add_box(cart_p + Vector((0, 0, 1.2)), (4.8, 6.6, 0.5), "Iron_Dark", rot_mat=m_rot)
    for wx in (-2.0, 2.0):
        for wy in (-2.0, 2.0):
            mb.add_cylinder(cart_p + m_rot @ Vector((wx, wy, -1.3)), 0.85, 0.85, 0.45, 8,
                            "Iron_Dark", rot_mat=m_rot @ Matrix.Rotation(math.pi * 0.5, 3, 'Y'))
    # Heaped glowing amethyst crystals in ore cart
    for ox, oy, h in [(-1.0, -0.8, 2.6), (0.8, 0.6, 3.0), (0.0, -0.2, 3.4)]:
        mb.add_cylinder(cart_p + m_rot @ Vector((ox, oy, 2.2)), 0.9, 0.15, h, 6, "Glow_Amethyst")

    # 6. Moored Mediterranean Sky-Skiff at the SE Sky-Skiff Pier (X=66, Y=-94, Z=2)
    sc = Vector((68.0, -96.0, 2.0))
    s_rot = Matrix.Rotation(math.radians(28.0), 3, 'Z')
    # Sculpted boat hull (lofted 5 cross-sections)
    hull_profs = []
    hull_stations = [
        (-11.0, 0.6, 0.4, 2.8),
        (-6.0, 3.8, 1.8, 1.4),
        (0.0, 4.6, 2.4, 1.0),
        (6.0, 3.6, 1.8, 1.4),
        (11.5, 0.6, 0.4, 3.2),
    ]
    for lx, w_top, w_bot, z_keel in hull_stations:
        pts = [
            sc + s_rot @ Vector((lx, -w_bot, z_keel)),
            sc + s_rot @ Vector((lx, w_bot, z_keel)),
            sc + s_rot @ Vector((lx, w_top, 4.8)),
            sc + s_rot @ Vector((lx, -w_top, 4.8)),
        ]
        hull_profs.append(pts)
    mb.add_lofted_tube(hull_profs, "Dark_Timber", closed_loop=False)
    # Brass sky-thruster trim & mast
    mb.add_cylinder(sc + s_rot @ Vector((0.0, 0.0, 12.0)), 0.55, 0.35, 16.0, 8, "Dark_Timber")
    # Billowing white-cream Mediterranean Lateen Sail (closed curved slab)
    sail_profs = []
    for i in range(6):
        u = i / 5.0
        lx = -7.0 + 15.0 * u
        h_s = 12.0 * math.sin(u * math.pi * 0.85 + 0.15)
        billow = 2.6 * math.sin(u * math.pi)
        p_bot = sc + s_rot @ Vector((lx, billow * 0.5, 6.2))
        p_top = sc + s_rot @ Vector((lx, billow, 6.2 + h_s))
        th = s_rot @ Vector((0.0, 0.45, 0.0))
        sail_profs.append([p_bot, p_top, p_top + th, p_bot + th])
    mb.add_lofted_tube(sail_profs, "Sail_Cream", closed_loop=False)

    # 7. Wind-Temple Armory Weapon Racks on the mid-cliff terrace
    ac = Vector((-34.0, -26.0, 35.6))
    for rx in (-5.5, 5.5):
        mb.add_box(ac + Vector((rx, 0.0, 2.2)), (1.2, 5.0, 4.4), "Dark_Timber")
        mb.add_box(ac + Vector((rx, 0.0, 2.8)), (1.6, 4.4, 0.6), "Brass_Gilded")

    mb.finalize()


def build_13_upgrades_t3():
    mb = MeshBuilder("Upgrades_T3", "13_Upgrades_T3")

    # 1. Clone Vat #3 (Third vat in Unified Cloning Bay)
    build_clone_vat(mb, (-56.0, -48.0, 2.0), scale=1.05, rot_z=0.9)

    # 2. Twin Harbor Gate Towers Upper Crenellated Keeps & Terracotta Roofs (X=26, Y=-94)
    gc = Vector((26.0, -94.0, 0.0))
    g_rot = Matrix.Rotation(math.radians(18.0), 3, 'Z')
    for s in (-11.0, 11.0):
        tp = gc + g_rot @ Vector((s, 0.0, 14.0))
        mb.add_box(tp, (9.2, 9.2, 20.0), "Limestone_Light", rot_mat=g_rot)
        # Glowing arched tower window facing outward
        mb.add_box(tp + g_rot @ Vector((0.0, -4.6, 2.5)), (2.4, 0.8, 4.2), "Glow_Gold", rot_mat=g_rot)
        # Crenellated cornice
        mb.add_box(tp + Vector((0, 0, 10.6)), (10.4, 10.4, 1.8), "Limestone_Trim", rot_mat=g_rot)
        # Pyramidal Mediterranean Terracotta Roof
        mb.add_cylinder(tp + Vector((0, 0, 15.6)), 7.2, 0.25, 8.4, 4, "Terracotta_Roof",
                        rot_mat=g_rot @ Matrix.Rotation(math.pi * 0.25, 3, 'Z'))
        mb.add_cylinder(tp + Vector((0, 0, 20.8)), 0.4, 0.1, 2.4, 6, "Brass_Gilded")
        mb.add_banner(tp + g_rot @ Vector((0.0, -5.0, 6.0)),
                      (g_rot @ Vector((0.0, -1.0, 0.0))).xy, width=2.8, length=8.0)

    # 3. T3 Heavy Cannon on T3 Bastion
    build_cannon(mb, (58.0, 24.0, 48.8), tier=3)

    # 4. mine_t3: Heavy Brass & Iron Rotary Bore Drill Rig at Amethyst Mine mouth
    mc = Vector((66.0, -42.0, 2.0))
    m_rot = Matrix.Rotation(math.radians(-42.0), 3, 'Z')
    drill_base = mc + m_rot @ Vector((7.5, -5.0, 2.8))
    mb.add_box(drill_base, (5.2, 7.0, 5.6), "Iron_Dark", rot_mat=m_rot)
    mb.add_cylinder(drill_base + m_rot @ Vector((0.0, 4.8, 0.8)), 2.2, 0.2, 6.8, 8,
                    "Brass_Gilded", rot_mat=m_rot @ Matrix.Rotation(-math.pi * 0.5, 3, 'X'))
    mb.add_cylinder(drill_base + Vector((0, 0, 4.4)), 1.4, 1.4, 3.2, 8, "Copper_Patina")

    # 5. Movement Kit: 4 Glowing Cyan Zip-Rings arcing cleanly across the Acrobat Parkour Terrace
    # Spaced 18-22 studs apart with generous clearance from cliff & arches!
    zip_pts = [
        (Vector((-12.0, -56.0, 44.0)), Vector((0.92, -0.10, 0.35))),
        (Vector((8.0, -58.0, 51.0)), Vector((0.88, 0.25, 0.35))),
        (Vector((28.0, -50.0, 58.0)), Vector((0.68, 0.62, 0.38))),
        (Vector((44.0, -34.0, 65.0)), Vector((0.35, 0.88, 0.32))),
    ]
    for zc, zdir in zip_pts:
        build_zip_ring(mb, zc, zdir, radius=6.4)

    # 6. Overhead Brass Grapple Rings on cantilevered cliff brackets (solidly anchored deep inside cliff rock)
    build_grapple_ring(mb, (-4.0, -14.0, 56.0), (-20.0, -44.0, 56.0))
    build_grapple_ring(mb, (6.0, -14.0, 66.0), (22.0, -48.0, 66.0))

    mb.finalize()


def build_14_upgrades_t4():
    mb = MeshBuilder("Upgrades_T4", "14_Upgrades_T4")

    # 1. Grappler Arch / Battery Gate (stone & brass arch on spiral ramp at t=0.66)
    p4, tang4, _, _, _ = spiral_params(0.66)
    mb.add_arch_gate(p4, tang4, width=19.5, height=19.0, depth=4.6, pillar_w=3.2,
                     mat_stone="Limestone_Light", mat_trim="Brass_Gilded",
                     mat_glow="Glow_Cyan", segs=10)

    # 2. T4 Heavy Cannon on T4 Bastion
    build_cannon(mb, (48.0, -14.0, 72.8), tier=4)

    # 3. gem_refiner: Towering Glowing Purple Amethyst Refinery Spire on East-SE cliff promontory
    rc = Vector((70.0, -28.0, 22.0))
    # Octagonal stone & iron containment pedestal seated solidly on the SE crag
    mb.add_cylinder(rc + Vector((0, 0, 2.5)), 11.8, 10.0, 9.0, 8, "Limestone_Trim")
    mb.add_cylinder(rc + Vector((0, 0, 8.2)), 9.2, 8.0, 2.6, 8, "Iron_Dark")
    # Glowing amethyst crystal energy chamber
    mb.add_cylinder(rc + Vector((0, 0, 20.5)), 5.5, 4.5, 22.0, 8, "Glow_Amethyst")
    # 4 heavy copper-iron containment buttress ribs
    for k in range(4):
        a = k * (math.pi * 0.5) + math.pi * 0.25
        rx = rc.x + math.cos(a) * 6.5
        ry = rc.y + math.sin(a) * 6.5
        mb.add_box((rx, ry, rc.z + 18.5), (1.9, 2.5, 23.0), "Iron_Dark", rot_euler=(0, 0, a))
    # Brass collar rings around crystal spire
    for hz in (13.0, 22.5, 31.0):
        mb.add_torus(rc + Vector((0, 0, hz)), 6.3, 0.72, "Brass_Gilded", major_segs=14, minor_segs=6)
    # Crowned amethyst crystal spire & radiant purple energy plume
    mb.add_cylinder(rc + Vector((0, 0, 38.5)), 4.6, 0.2, 15.0, 6, "Glow_Amethyst")
    mb.add_cylinder(rc + Vector((0, 0, 49.0)), 1.6, 0.1, 13.0, 6, "Glow_Amethyst")

    # 4. Upper Movement-Kit Zip-Rings & Brass Grapple Rings (cleanly clear of all arches!)
    build_zip_ring(mb, Vector((-22.0, -48.0, 76.0)), Vector((0.85, 0.20, 0.45)), radius=6.4)
    build_zip_ring(mb, Vector((18.0, -46.0, 96.0)), Vector((0.55, 0.65, 0.45)), radius=6.4)
    build_grapple_ring(mb, (-22.0, -8.0, 86.0), (-40.0, -24.0, 86.0))
    build_grapple_ring(mb, (14.0, -14.0, 102.0), (30.0, -32.0, 102.0))

    mb.finalize()


def build_15_upgrades_t5():
    mb = MeshBuilder("Upgrades_T5", "15_Upgrades_T5")

    # 1. Triple Mega-Bay Vat Rotunda (Vats #4-#6) & Overclock Tesla Spire (West Upper, X=-68, Y=18, Z=24)
    mc = Vector((-68.0, 18.0, 24.0))
    # Circular marble base + 8 arched colonnade pillars
    mb.add_cylinder(mc + Vector((0, 0, 1.0)), 18.5, 18.0, 2.0, 16, "Marble_Cream")
    for k in range(8):
        a = 2.0 * math.pi * k / 8
        px = mc.x + math.cos(a) * 15.8
        py = mc.y + math.sin(a) * 15.8
        mb.add_box((px, py, mc.z + 10.0), (2.8, 2.8, 16.5), "Limestone_Light", rot_euler=(0, 0, a))
        # Glowing cyan window bay between pillars
        a2 = a + math.pi / 8
        wx = mc.x + math.cos(a2) * 14.5
        wy = mc.y + math.sin(a2) * 14.5
        mb.add_box((wx, wy, mc.z + 9.0), (1.2, 7.0, 12.0), "Glass_Vat", rot_euler=(0, 0, a2))
    # 3 Internal glowing Mega-Vats (#4, #5, #6) visible inside the Rotunda
    for k in range(3):
        a = 2.0 * math.pi * k / 3 + 0.4
        vx = mc.x + math.cos(a) * 7.2
        vy = mc.y + math.sin(a) * 7.2
        mb.add_cylinder((vx, vy, mc.z + 9.5), 4.2, 4.2, 15.0, 10, "Glow_Cyan")
        mb.add_cylinder((vx, vy, mc.z + 17.2), 4.6, 4.6, 1.0, 10, "Brass_Gilded")
    # Grand entablature ring + ribbed Verdigris Copper Dome
    mb.add_cylinder(mc + Vector((0, 0, 19.2)), 18.2, 18.2, 2.4, 16, "Brass_Gilded")
    mb.add_dome(mc + Vector((0, 0, 20.4)), 17.0, 14.5, "Copper_Patina", segs=16, rings=5)
    # Overclock Tesla Spire atop the dome!
    sp_base = mc + Vector((0, 0, 34.8))
    mb.add_cylinder(sp_base + Vector((0, 0, 6.5)), 2.2, 0.5, 13.0, 8, "Brass_Gilded")
    for hz, rr in [(3.5, 4.6), (7.5, 3.6), (11.0, 2.6)]:
        mb.add_torus(sp_base + Vector((0, 0, hz)), rr, 0.52, "Glow_Gold", major_segs=14, minor_segs=6)
    mb.add_sphere(sp_base + Vector((0, 0, 14.2)), 2.8, "Glow_Gold", segs=10, rings=6)

    # 2. Golden Apex Arch (gilded triumphal arch on spiral ramp at t=0.80)
    p5, tang5, _, _, _ = spiral_params(0.80)
    mb.add_arch_gate(p5, tang5, width=20.0, height=20.0, depth=5.0, pillar_w=3.4,
                     mat_stone="Marble_Cream", mat_trim="Brass_Gilded",
                     mat_glow="Glow_Gold", segs=10)

    # 3. T5 Apex Rail-Cannon on T5 Bastion
    build_cannon(mb, (42.0, 16.0, 92.8), tier=5)

    # 4. Celestial Summit Observatory (Z=116 to Z=162 + Sky-Beam!)
    oc = Vector((0.0, 2.0, 116.0))
    # Stepped circular marble temple drum
    mb.add_cylinder(oc + Vector((0, 0, 1.5)), 17.5, 16.5, 3.0, 18, "Marble_Cream")
    mb.add_cylinder(oc + Vector((0, 0, 11.0)), 11.2, 10.6, 16.5, 16, "Limestone_Light")
    # 10 classical marble columns around the Observatory rotunda
    for k in range(10):
        a = 2.0 * math.pi * k / 10
        cx = oc.x + math.cos(a) * 14.6
        cy = oc.y + math.sin(a) * 14.6
        mb.add_cylinder((cx, cy, oc.z + 11.0), 1.15, 1.0, 16.5, 8, "Marble_Cream")
        mb.add_box((cx, cy, oc.z + 19.4), (2.6, 2.6, 1.1), "Brass_Gilded")
    # Upper gilded entablature & marble observatory drum
    mb.add_cylinder(oc + Vector((0, 0, 20.6)), 16.2, 16.2, 2.4, 18, "Marble_Cream")
    mb.add_torus(oc + Vector((0, 0, 22.0)), 16.4, 0.75, "Brass_Gilded", major_segs=20, minor_segs=6)
    mb.add_cylinder(oc + Vector((0, 0, 26.5)), 11.8, 10.5, 9.5, 16, "Marble_Cream")

    # World-Shift Orrery (3 intersecting gilded celestial rings + radiant sun core)
    orrery_c = oc + Vector((0, 0, 38.5))
    mb.add_torus(orrery_c, 12.0, 0.75, "Brass_Gilded", major_segs=20, minor_segs=6,
                 rot_mat=Matrix.Rotation(math.radians(28), 3, 'X'))
    mb.add_torus(orrery_c, 9.6, 0.65, "Brass_Gilded", major_segs=18, minor_segs=6,
                 rot_mat=Matrix.Rotation(math.radians(-42), 3, 'Y') @ Matrix.Rotation(math.radians(35), 3, 'X'))
    mb.add_torus(orrery_c, 7.2, 0.55, "Glow_Gold", major_segs=16, minor_segs=6,
                 rot_mat=Matrix.Rotation(math.radians(65), 3, 'X'))
    mb.add_sphere(orrery_c, 3.4, "Glow_Gold", segs=10, rings=6)

    # Solar Crown (radiant gilded crown at Z=168) + Vertical Sky-Beam shooting into the sky!
    crown_c = oc + Vector((0, 0, 52.0))
    mb.add_torus(crown_c, 10.2, 0.9, "Glow_Gold", major_segs=18, minor_segs=6)
    for k in range(8):
        a = 2.0 * math.pi * k / 8
        sp_p = crown_c + Vector((math.cos(a) * 10.2, math.sin(a) * 10.2, 4.0))
        mb.add_cylinder(sp_p, 1.3, 0.15, 7.5, 5, "Glow_Gold")
    # Radiant vertical Solar Sky-Beam
    mb.add_cylinder(crown_c + Vector((0, 0, 44.0)), 3.2, 4.6, 92.0, 12, "Glow_Gold")

    # 5. 3 Relic Shrines arranged in a front semicircle on the Summit Plaza (facing camera!)
    for a_deg in (-130.0, -90.0, -50.0):
        a = math.radians(a_deg)
        sc = oc + Vector((math.cos(a) * 21.5, math.sin(a) * 21.5, 0.0))
        mb.add_cylinder(sc + Vector((0, 0, 1.8)), 3.4, 2.8, 3.6, 8, "Marble_Cream")
        mb.add_cylinder(sc + Vector((0, 0, 4.0)), 3.1, 3.1, 0.8, 8, "Brass_Gilded")
        mb.add_sphere(sc + Vector((0, 0, 7.0)), 1.9, "Glow_Gold", segs=8, rings=5)
        mb.add_torus(sc + Vector((0, 0, 7.0)), 3.0, 0.28, "Brass_Gilded",
                     major_segs=12, minor_segs=5, rot_mat=Matrix.Rotation(math.radians(55), 3, 'X'))

    mb.finalize()


def build_99_backdrop():
    mb = MeshBuilder("Backdrop_Env", BACKDROP_COLLECTION)

    # Deep Mediterranean Ocean seamless circular disc far below (Z=-165, radius 4500)
    mb.add_cylinder((0.0, 0.0, -170.0), 4500.0, 4500.0, 10.0, 48, "Ocean_Deep")

    # Distant Enemy Tower on a floating limestone crag (NE horizon)
    et = ENEMY_TOWER_POS
    mb.add_sculpted_rock(
        (et.x, et.y), et.z - 52.0, et.z, 26.0, 32.0,
        "Limestone_Cliff", mat_top="Limestone_Light",
        n_ang=14, n_rings=4, seed=91.3, taper_bottom=True, flat_top=True, irregularity=0.24
    )
    # Tall fortress tower silhouette
    mb.add_box(et + Vector((0, 0, 24.0)), (18.0, 18.0, 48.0), "Limestone_Light")
    mb.add_box(et + Vector((0, 0, 50.0)), (21.5, 21.5, 5.0), "Limestone_Trim")
    for sx in (-8.5, 0.0, 8.5):
        for sy in (-8.5, 8.5):
            mb.add_box(et + Vector((sx, sy, 54.5)), (3.8, 3.8, 4.0), "Limestone_Light")
    mb.add_box(et + Vector((0, -9.2, 30.0)), (4.0, 1.0, 8.0), "Glow_Gold")
    mb.add_cylinder(et + Vector((0, 0, 61.0)), 0.6, 0.3, 14.0, 6, "Iron_Dark")
    mb.add_box(et + Vector((4.8, 0, 65.5)), (9.0, 0.4, 3.8), "Banner_Crimson")

    # Soft multi-puff sunlit Mediterranean clouds far along the horizon (no harsh disc shadows)
    for cx, cy, cz, sc in [
        (-420.0, 380.0, 12.0, 1.0),
        (360.0, 420.0, 22.0, 1.15),
        (-120.0, 520.0, 28.0, 1.2),
        (520.0, 220.0, 14.0, 0.95),
    ]:
        mb.add_sphere((cx, cy, cz), 36.0 * sc, "Cloud_White", segs=10, rings=6, scale=(1.8, 1.1, 0.55))
        mb.add_sphere((cx + 38.0 * sc, cy - 10.0 * sc, cz + 6.0 * sc), 28.0 * sc, "Cloud_White", segs=10, rings=6, scale=(1.5, 1.0, 0.55))
        mb.add_sphere((cx - 34.0 * sc, cy + 8.0 * sc, cz + 4.0 * sc), 26.0 * sc, "Cloud_White", segs=10, rings=6, scale=(1.4, 1.0, 0.55))

    mb.finalize()


# ---------------------------------------------------------------------------
# Validation (0 non-manifold edges & < 10,000 triangles per collection)
# ---------------------------------------------------------------------------
def validate_collections():
    print("\n=== VALIDATION REPORT ===")
    all_ok = True
    total_tris = 0
    for col_name in ALL_GAME_COLLECTIONS:
        col = COLS[col_name]
        col_tris = 0
        col_nm = 0
        for obj in col.objects:
            if obj.type != 'MESH':
                continue
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            bm.edges.ensure_lookup_table()
            nm = sum(1 for e in bm.edges if not e.is_manifold)
            bmesh.ops.triangulate(bm, faces=bm.faces[:])
            tris = len(bm.faces)
            bm.free()
            col_tris += tris
            col_nm += nm
        total_tris += col_tris
        status = "OK" if (col_nm == 0 and col_tris < 10000) else "FAIL"
        if status != "OK":
            all_ok = False
        print(f"  {col_name:<28} tris={col_tris:5d} / 10000   non_manifold={col_nm:3d}   [{status}]")
    print(f"  TOTAL GAME TRIS: {total_tris}")
    print("=========================\n")
    if not all_ok:
        raise RuntimeError("Validation failed: non-manifold edges or triangle budget exceeded!")


# ---------------------------------------------------------------------------
# Export (.blend + per-collection GLBs)
# ---------------------------------------------------------------------------
def export_assets():
    os.makedirs(GLB_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"Saved .blend -> {BLEND_PATH}")

    for col_name in ALL_GAME_COLLECTIONS:
        glb_path = os.path.join(GLB_DIR, f"{col_name}.glb")
        bpy.ops.export_scene.gltf(
            filepath=glb_path,
            export_format='GLB',
            collection=col_name,
            export_apply=True,
            export_yup=True,
        )
    print(f"Exported {len(ALL_GAME_COLLECTIONS)} GLBs -> {GLB_DIR}")


# ---------------------------------------------------------------------------
# Lighting, World & Rendering (BLENDER_EEVEE + AgX + Preetham Sky)
# ---------------------------------------------------------------------------
def setup_lighting_and_render():
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 32

    # AgX color management
    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Punchy'
    except Exception:
        scene.view_settings.look = 'None'
    scene.view_settings.exposure = -0.15

    # Warm Afternoon Preetham Sky World with crisp Mediterranean azure saturation
    world = bpy.data.worlds.new("MediterraneanSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'PREETHAM'
    sky.sun_direction = Vector((-0.62, -0.58, 0.53)).normalized()
    sky.turbidity = 1.8
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 1.45
    hsv.inputs["Value"].default_value = 1.05
    bg.inputs["Strength"].default_value = 0.90
    nt.links.new(sky.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm Golden Afternoon Sun Lamp
    sun_data = bpy.data.lights.new("MediterraneanSun", type='SUN')
    sun_data.energy = 3.8
    sun_data.color = (1.0, 0.93, 0.80)
    sun_data.angle = math.radians(1.5)
    sun_obj = bpy.data.objects.new("MediterraneanSun", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(52), math.radians(12), math.radians(-38))

    # Subtle cool sky bounce fill from opposite side so cliff shadows stay readable
    fill_data = bpy.data.lights.new("SkyFill", type='SUN')
    fill_data.energy = 0.65
    fill_data.color = (0.72, 0.85, 1.0)
    fill_obj = bpy.data.objects.new("SkyFill", fill_data)
    scene.collection.objects.link(fill_obj)
    fill_obj.rotation_euler = (math.radians(65), math.radians(0), math.radians(135))

    # Camera
    cam_data = bpy.data.cameras.new("RenderCam")
    cam_data.clip_start = 0.5
    cam_data.clip_end = 3500.0
    cam_obj = bpy.data.objects.new("RenderCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def point_camera(cam_obj, loc, target, lens=40.0):
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    cam_obj.data.lens = lens


def set_visible_collections(visible_names):
    vis_set = set(visible_names)
    for name, col in COLS.items():
        hide = name not in vis_set
        col.hide_render = hide
        col.hide_viewport = hide


def render_all_stages():
    os.makedirs(RENDER_DIR, exist_ok=True)
    cam_obj = setup_lighting_and_render()
    scene = bpy.context.scene

    hero_loc = (-158.0, -245.0, 148.0)
    hero_target = (8.0, -6.0, 46.0)

    stages = [
        (
            "art_stage1_starter.png",
            ["00_Land_Starter", "11_Upgrades_T1", BACKDROP_COLLECTION],
            (-168.0, -285.0, 128.0), (14.0, -6.0, 10.0), 35.0
        ),
        (
            "art_stage2_midgame.png",
            [
                "00_Land_Starter", "01_Land_Foundry_T1T2", "02_Land_Armory_T2T3",
                "03_Land_Vault_T1T3", "04_Land_BatteryMid_T2T3",
                "11_Upgrades_T1", "12_Upgrades_T2", "13_Upgrades_T3",
                BACKDROP_COLLECTION,
            ],
            (-182.0, -305.0, 136.0), (14.0, -6.0, 26.0), 34.0
        ),
        (
            "art_stage3_endgame.png",
            ALL_GAME_COLLECTIONS + [BACKDROP_COLLECTION],
            (-210.0, -360.0, 158.0), (12.0, -4.0, 68.0), 30.0
        ),
        (
            "art_spawn_pov.png",
            ALL_GAME_COLLECTIONS + [BACKDROP_COLLECTION],
            (-54.0, -84.0, 6.8), (12.0, -30.0, 34.0), 20.0
        ),
    ]

    for filename, vis, loc, tgt, lens in stages:
        set_visible_collections(vis)
        point_camera(cam_obj, loc, tgt, lens=lens)
        out_path = os.path.join(RENDER_DIR, filename)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"Rendered -> {out_path}")

    # Restore all collections visible for the saved .blend if needed
    set_visible_collections(ALL_GAME_COLLECTIONS + [BACKDROP_COLLECTION])


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--export", action="store_true")
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args(argv)

    reset_scene()
    init_materials()

    # Build all 8 Land + 5 Upgrade + 1 Backdrop collections
    build_00_land_starter()
    build_01_land_foundry_t1t2()
    build_02_land_armory_t2t3()
    build_03_land_vault_t1t3()
    build_04_land_battery_mid_t2t3()
    build_05_land_foundry_upper_t3t5()
    build_06_land_battery_high_t4t5()
    build_07_land_summit_t5()

    build_11_upgrades_t1()
    build_12_upgrades_t2()
    build_13_upgrades_t3()
    build_14_upgrades_t4()
    build_15_upgrades_t5()

    build_99_backdrop()

    if args.validate:
        validate_collections()
    if args.export:
        export_assets()
    if args.render:
        render_all_stages()

    print(f"Done in {time.time() - t0:.2f}s")


if __name__ == "__main__":
    main()
