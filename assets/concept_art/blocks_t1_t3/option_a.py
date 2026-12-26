"""Option A: Sunlit Limestone & Brass Courtyard — T1-T3 Modular Maze & Parkour Kit.

Blender 3.4 & 5.x compatible Cycles CPU + Freestyle cel-shaded concept massing render.
Scale: 1 Blender Unit ~= 3 Roblox studs (GameConfig.CELL_STUDS = 48 ~= 16 BU).
Outputs:
  - option_a_hero.jpg (640x360, <= 35,840 B)
  - option_a_topdown.jpg (640x360, <= 35,840 B, orthographic plan)
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from PIL import Image

OUT_DIR = "/working_dir/c_1664ca8c453ea05d/assets/concept_art/blocks_t1_t3"
TMP_DIR = "/tmp/qa_probes"
MAX_JPEG_BYTES = 35840
RENDER_W, RENDER_H = 1280, 720
FINAL_W, FINAL_H = 800, 450


# ---------------------------------------------------------------------------
# Scene, Cel-Shaded Material & Lighting Helpers (Blender 3.4 & 5.x safe)
# ---------------------------------------------------------------------------

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def srgb_to_linear(c):
    def ch(x):
        x = max(0.0, min(1.0, x))
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (ch(c[0]), ch(c[1]), ch(c[2]), 1.0)


def make_cel_mat(name, rgb255, emit_fill=0.30, shadow_tint=(0.76, 0.80, 0.92)):
    """Flat graphic cel-friendly shader: Diffuse + soft tinted self-lit fill.
    Uses only Diffuse/Emission/MixShader so it works identically in Blender 3.4-5.x
    and produces clean noise-free surfaces in Cycles CPU without OIDN.
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    base = tuple(v / 255.0 for v in rgb255)
    fill = (
        base[0] * shadow_tint[0],
        base[1] * shadow_tint[1],
        base[2] * shadow_tint[2],
    )

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    emit = nt.nodes.new("ShaderNodeEmission")

    diff.inputs["Color"].default_value = srgb_to_linear(base)
    diff.inputs["Roughness"].default_value = 1.0
    emit.inputs["Color"].default_value = srgb_to_linear(fill)
    emit.inputs["Strength"].default_value = 1.0
    mix.inputs["Fac"].default_value = emit_fill

    nt.links.new(diff.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_emissive_mat(name, rgb255, strength=1.9):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = srgb_to_linear(tuple(v / 255.0 for v in rgb255))
    emit.inputs["Strength"].default_value = strength
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def setup_sky_gradient(bottom_rgb, mid_rgb, top_rgb, strength=1.15):
    world = bpy.data.worlds.new("CelSky")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    mapr = nt.nodes.new("ShaderNodeMapRange")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    texcoord = nt.nodes.new("ShaderNodeTexCoord")

    # Generated.Z is world ray Z (-0.55 bottom of hero frame to +0.05 top)
    mapr.clamp = True
    mapr.inputs["From Min"].default_value = -0.58
    mapr.inputs["From Max"].default_value = 0.02
    mapr.inputs["To Min"].default_value = 0.0
    mapr.inputs["To Max"].default_value = 1.0

    # Crisp daylight sky gradient (non-blown-out cerulean blue -> soft ice horizon)
    elems = ramp.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = srgb_to_linear(tuple(v / 255.0 for v in bottom_rgb))
    elems[1].position = 1.0
    elems[1].color = srgb_to_linear(tuple(v / 255.0 for v in top_rgb))
    mid = ramp.color_ramp.elements.new(0.45)
    mid.color = srgb_to_linear(tuple(v / 255.0 for v in mid_rgb))

    bg.inputs["Strength"].default_value = strength
    nt.links.new(texcoord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mapr.inputs["Value"])
    nt.links.new(mapr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def setup_render(samples=24, ink_rgb=(36, 30, 44), line_thickness=1.25):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.max_bounces = 1
    scene.cycles.diffuse_bounces = 0
    scene.cycles.glossy_bounces = 0
    scene.cycles.transmission_bounces = 0
    scene.cycles.volume_bounces = 0
    scene.cycles.transparent_max_bounces = 2
    scene.cycles.sample_clamp_indirect = 2.0

    # Gracefully enable OIDN only if compiled into this Blender binary
    try:
        enum_ids = [i.identifier for i in scene.cycles.bl_rna.properties["denoiser"].enum_items]
        if "OPENIMAGEDENOISE" in enum_ids:
            scene.cycles.use_denoising = True
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
        else:
            scene.cycles.use_denoising = False
    except Exception:
        scene.cycles.use_denoising = False

    scene.render.resolution_x = RENDER_W
    scene.render.resolution_y = RENDER_H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    # Freestyle crisp dark ink outlines
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    vl = bpy.context.view_layer
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(130.0)
    if len(fs.linesets) == 0:
        ls = fs.linesets.new("InkOutline")
    else:
        ls = fs.linesets[0]
        ls.name = "InkOutline"
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_edge_mark = False
    ls.select_contour = True
    ls.select_external_contour = True
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("InkStyle")
    ls.linestyle.thickness = line_thickness
    ls.linestyle.color = tuple(v / 255.0 for v in ink_rgb)
    ls.linestyle.alpha = 1.0


def add_sun(name, rot_deg, energy, color_rgb=(255, 248, 232), angle_deg=1.5):
    ld = bpy.data.lights.new(name=name, type="SUN")
    ld.energy = energy
    ld.color = tuple(v / 255.0 for v in color_rgb)
    ld.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name=name, object_data=ld)
    bpy.context.collection.objects.link(obj)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    return obj


# ---------------------------------------------------------------------------
# Geometry Primitives
# ---------------------------------------------------------------------------

def link_mesh(name, bm, mat, location=(0, 0, 0), rotation=(0, 0, 0), smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    if mat is not None:
        obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    return obj


def add_box(name, size, loc, mat, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    return link_mesh(name, bm, mat, loc, rot)


def add_cyl(name, radius, depth, loc, mat, segs=16, rot=(0, 0, 0), smooth=False):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=radius,
        radius2=radius,
        depth=depth,
    )
    return link_mesh(name, bm, mat, loc, rot, smooth=smooth)


def add_frustum(name, r1, r2, depth, loc, mat, segs=8, rot=(0, 0, 0)):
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
    return link_mesh(name, bm, mat, loc, rot)


def add_ring(name, major_r, minor_r, loc, mat, major_seg=24, minor_seg=8, rot=(0, 0, 0)):
    bm = bmesh.new()
    verts_rings = []
    for i in range(major_seg):
        theta = 2.0 * math.pi * i / major_seg
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(minor_seg):
            phi = 2.0 * math.pi * j / minor_seg
            cp, sp = math.cos(phi), math.sin(phi)
            r = major_r + minor_r * cp
            ring.append(bm.verts.new((r * ct, r * st, minor_r * sp)))
        verts_rings.append(ring)
    for i in range(major_seg):
        ni = (i + 1) % major_seg
        for j in range(minor_seg):
            nj = (j + 1) % minor_seg
            bm.faces.new((verts_rings[i][j], verts_rings[ni][j], verts_rings[ni][nj], verts_rings[i][nj]))
    return link_mesh(name, bm, mat, loc, rot)


def add_arch_wall(name, width, depth, height, arch_w, arch_h, loc, mat, rot_z=0.0, segs=10):
    """Builds a solid wall slab along X with a true rounded Roman archway cutout."""
    bm = bmesh.new()
    hw = width * 0.5
    hd = depth * 0.5
    aw = arch_w * 0.5
    r = aw
    spring_z = max(0.5, arch_h - r)

    # Left & right solid jamb blocks up to full height
    def box_part(x0, x1, z0, z1):
        if x1 <= x0 + 1e-4 or z1 <= z0 + 1e-4:
            return
        cx = 0.5 * (x0 + x1)
        cz = 0.5 * (z0 + z1)
        sx = x1 - x0
        sz = z1 - z0
        m = Matrix.Translation((cx, 0.0, cz)) @ Matrix.Diagonal((sx, depth, sz, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)

    box_part(-hw, -aw, 0.0, height)
    box_part(aw, hw, 0.0, height)

    # Spandrel segments above the semicircular arch opening
    for i in range(segs):
        a0 = math.pi * (1.0 - i / segs)
        a1 = math.pi * (1.0 - (i + 1) / segs)
        x0, z0 = r * math.cos(a0), spring_z + r * math.sin(a0)
        x1, z1 = r * math.cos(a1), spring_z + r * math.sin(a1)
        vf = [
            bm.verts.new((x0, -hd, z0)),
            bm.verts.new((x1, -hd, z1)),
            bm.verts.new((x1, -hd, height)),
            bm.verts.new((x0, -hd, height)),
        ]
        vb = [
            bm.verts.new((x0, hd, z0)),
            bm.verts.new((x1, hd, z1)),
            bm.verts.new((x1, hd, height)),
            bm.verts.new((x0, hd, height)),
        ]
        bm.faces.new(vf)
        bm.faces.new(vb[::-1])
        bm.faces.new((vf[0], vf[1], vb[1], vb[0]))  # soffit
        bm.faces.new((vf[3], vb[3], vb[2], vf[2]))  # top
        if i == 0:
            bm.faces.new((vf[0], vb[0], vb[3], vf[3]))
        if i == segs - 1:
            bm.faces.new((vf[1], vf[2], vb[2], vb[1]))

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    return link_mesh(name, bm, mat, loc, (0.0, 0.0, rot_z))


def add_toothed_gear(name, outer_r, inner_r, thickness, teeth, loc, mat, rot=(0, 0, 0)):
    """True extruded toothed brass gear wheel with open spokes/hub silhouette."""
    bm = bmesh.new()
    root_r = outer_r * 0.84
    n = teeth * 4
    pts = []
    for i in range(n):
        phase = i % 4
        ang = 2.0 * math.pi * i / n
        if phase in (1, 2):
            r = outer_r
            ang += (0.08 if phase == 1 else -0.08) * (2.0 * math.pi / n)
        else:
            r = root_r
        pts.append((r * math.cos(ang), r * math.sin(ang)))

    half_t = thickness * 0.5
    front_out = [bm.verts.new((x, y, half_t)) for x, y in pts]
    back_out = [bm.verts.new((x, y, -half_t)) for x, y in pts]
    front_in = [bm.verts.new((inner_r * math.cos(2.0 * math.pi * i / n), inner_r * math.sin(2.0 * math.pi * i / n), half_t)) for i in range(n)]
    back_in = [bm.verts.new((inner_r * math.cos(2.0 * math.pi * i / n), inner_r * math.sin(2.0 * math.pi * i / n), -half_t)) for i in range(n)]

    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((front_in[i], front_out[i], front_out[ni], front_in[ni]))
        bm.faces.new((back_out[i], back_in[i], back_in[ni], back_out[ni]))
        bm.faces.new((front_out[i], back_out[i], back_out[ni], front_out[ni]))
        bm.faces.new((back_in[i], front_in[i], front_in[ni], back_in[ni]))

    # Add 4 cross spokes + central hub
    hub_r = inner_r * 0.42
    m_hub = Matrix.Translation((0, 0, 0))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=hub_r, radius2=hub_r, depth=thickness * 1.35, matrix=m_hub)
    spoke_len = inner_r * 2.02
    spoke_w = outer_r * 0.14
    for s_ang in (0.0, math.pi * 0.5):
        m_sp = Matrix.Rotation(s_ang, 4, "Z") @ Matrix.Diagonal((spoke_len, spoke_w, thickness * 0.72, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m_sp)

    return link_mesh(name, bm, mat, loc, rot)


def add_cloud_puff(name, loc, scale, mat):
    """Low-poly stylized faceted cloud tuft (floating sky-island backdrop)."""
    bm = bmesh.new()
    blobs = [
        (0.0, 0.0, 0.0, 2.2, 1.6, 1.1),
        (-1.8, 0.2, -0.25, 1.5, 1.25, 0.85),
        (1.85, -0.1, -0.2, 1.6, 1.3, 0.9),
        (-0.5, 0.5, 0.65, 1.35, 1.1, 0.75),
        (0.75, -0.35, 0.55, 1.2, 1.0, 0.68),
    ]
    for bx, by, bz, sx, sy, sz in blobs:
        m = Matrix.Translation((bx * scale, by * scale, bz * scale)) @ Matrix.Diagonal((sx * scale, sy * scale, sz * scale, 1.0))
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=m)
    return link_mesh(name, bm, mat, loc)


def add_stepped_plinth_base(prefix, cx, cy, top_z, w, d, mat_upper, mat_lower):
    """Clean tapered/stepped limestone architectural plinth underside."""
    add_box(f"{prefix}_Deck", (w, d, 1.6), (cx, cy, top_z - 0.8), mat_upper)
    add_box(f"{prefix}_Sub1", (w * 0.84, d * 0.84, 2.0), (cx, cy, top_z - 2.6), mat_lower)
    add_box(f"{prefix}_Sub2", (w * 0.60, d * 0.60, 2.4), (cx, cy, top_z - 4.8), mat_lower)
    add_box(f"{prefix}_Keel", (w * 0.34, d * 0.34, 2.2), (cx, cy, top_z - 7.0), mat_upper)


def add_roman_arch_voussoirs(prefix, center, radius, pier_h, thickness, depth, mat_stone, mat_brass, segs=11):
    """True rounded Roman aqueduct arch built from wedge/voussoir segments on twin piers."""
    cx, cy, cz = center
    # Twin sturdy piers along Y spanning the dash beam
    pier_w = depth
    for side, sy in (("S", -radius - thickness * 0.45), ("N", radius + thickness * 0.45)):
        add_box(f"{prefix}_Pier_{side}", (pier_w, thickness * 1.15, pier_h), (cx, cy + sy, cz + pier_h * 0.5), mat_stone)
        add_box(f"{prefix}_Base_{side}", (pier_w + 0.45, thickness * 1.45, 0.55), (cx, cy + sy, cz + 0.28), mat_brass)
        add_box(f"{prefix}_Impost_{side}", (pier_w + 0.45, thickness * 1.45, 0.45), (cx, cy + sy, cz + pier_h + 0.12), mat_brass)

    # Semicircular arch ring built from discrete tapered voussoir wedges
    spring_z = cz + pier_h + 0.25
    r_in = radius
    r_out = radius + thickness
    gap = 0.015  # subtle mortar gap so Freestyle outlines each voussoir
    for i in range(segs):
        a0 = math.pi * (i / segs) + gap
        a1 = math.pi * ((i + 1) / segs) - gap
        is_key = (i == segs // 2)
        ro = r_out + (0.38 if is_key else 0.0)
        dx = (pier_w + (0.28 if is_key else 0.0)) * 0.5
        bm = bmesh.new()
        y0i, z0i = r_in * math.cos(a0), r_in * math.sin(a0)
        y1i, z1i = r_in * math.cos(a1), r_in * math.sin(a1)
        y0o, z0o = ro * math.cos(a0), ro * math.sin(a0)
        y1o, z1o = ro * math.cos(a1), ro * math.sin(a1)
        v_neg = [
            bm.verts.new((-dx, y0i, z0i)),
            bm.verts.new((-dx, y1i, z1i)),
            bm.verts.new((-dx, y1o, z1o)),
            bm.verts.new((-dx, y0o, z0o)),
        ]
        v_pos = [
            bm.verts.new((dx, y0i, z0i)),
            bm.verts.new((dx, y1i, z1i)),
            bm.verts.new((dx, y1o, z1o)),
            bm.verts.new((dx, y0o, z0o)),
        ]
        bm.faces.new(v_neg)
        bm.faces.new(v_pos[::-1])
        for k in range(4):
            nk = (k + 1) % 4
            bm.faces.new((v_neg[k], v_pos[k], v_pos[nk], v_neg[nk]))
        link_mesh(
            f"{prefix}_Voussoir_{i}",
            bm,
            mat_brass if is_key else mat_stone,
            (cx, cy, spring_z),
        )


def add_avatar_proxy(prefix, loc, yaw, mat_body, mat_accent, mat_marker=None):
    """Minimalist blocky ~1.65 BU tall Roblox avatar silhouette with floor marker ring for crisp scale readability."""
    base = Vector(loc)
    rot_m = Matrix.Rotation(yaw, 3, "Z")

    def part(name, size, offset, mat):
        pos = base + rot_m @ Vector(offset)
        add_box(f"{prefix}_{name}", size, pos, mat, rot=(0.0, 0.0, yaw))

    if mat_marker is not None:
        add_ring(f"{prefix}_Marker", 1.24, 0.22, (base.x, base.y, base.z + 0.14), mat_marker, major_seg=18)

    # Legs (0.0 -> 0.64), Torso (0.64 -> 1.34), Head (1.34 -> 1.82) (~5.5 studs / 1.82 BU)
    part("LegL", (0.32, 0.34, 0.64), (0.0, -0.19, 0.32), mat_accent)
    part("LegR", (0.32, 0.34, 0.64), (0.0, 0.19, 0.32), mat_accent)
    part("Torso", (0.42, 0.74, 0.70), (0.0, 0.0, 0.99), mat_body)
    part("ArmL", (0.30, 0.28, 0.62), (0.0, -0.51, 1.01), mat_body)
    part("ArmR", (0.30, 0.28, 0.62), (0.0, 0.51, 1.01), mat_body)
    part("Head", (0.50, 0.50, 0.50), (0.0, 0.0, 1.59), mat_body)



# ---------------------------------------------------------------------------
# Option A Assembly: L-Shaped Sunlit Limestone & Brass Courtyard
# ---------------------------------------------------------------------------

def build_option_a():
    clear_scene()
    setup_render(samples=36, ink_rgb=(36, 30, 48), line_thickness=1.45)
    setup_sky_gradient(
        bottom_rgb=(218, 238, 252),
        mid_rgb=(96, 162, 230),
        top_rgb=(36, 94, 184),
        strength=0.92,
    )

    # Strong crisp daylight key (0 deg hard graphic cel shadow) + cool sky bounce rim
    add_sun("KeySun", (52, 18, -38), energy=2.55, color_rgb=(255, 244, 218), angle_deg=0.0)
    add_sun("RimFill", (128, -28, 145), energy=0.72, color_rgb=(194, 222, 255), angle_deg=0.0)

    # Palette (crisp stylized cel tones)
    m_lime = make_cel_mat("Limestone", (236, 218, 184), emit_fill=0.34, shadow_tint=(0.74, 0.78, 0.90))
    m_sand = make_cel_mat("Sandstone", (218, 182, 130), emit_fill=0.30, shadow_tint=(0.70, 0.68, 0.80))
    m_floor = make_cel_mat("CourtFloor", (224, 194, 146), emit_fill=0.35, shadow_tint=(0.78, 0.76, 0.88))
    m_brass = make_cel_mat("PolishedBrass", (216, 168, 66), emit_fill=0.30, shadow_tint=(0.76, 0.64, 0.56))
    m_slate = make_cel_mat("CorniceSlate", (142, 156, 178), emit_fill=0.30, shadow_tint=(0.68, 0.72, 0.88))
    m_cloud = make_cel_mat("CloudWhite", (248, 250, 255), emit_fill=0.62, shadow_tint=(0.86, 0.92, 1.0))

    m_jump = make_emissive_mat("JumpAmber", (248, 196, 76), strength=1.55)
    m_dash = make_emissive_mat("DashCyan", (82, 198, 224), strength=1.85)
    m_leap = make_emissive_mat("LeapLavender", (172, 168, 214), strength=1.75)

    # --- 1. T1 Cutaway Roman Courtyard Maze (Front-Left) ---
    t1x, t1y, t1z = -15.0, -11.0, 0.0
    add_stepped_plinth_base("T1", t1x, t1y, t1z, 15.0, 14.0, m_floor, m_sand)

    # Low cutaway perimeter walls with arched doorways on East & North
    add_arch_wall("T1_WallN", 14.8, 1.3, 3.6, 5.4, 2.8, (t1x, t1y + 6.35, t1z), m_lime, rot_z=0.0)
    add_arch_wall("T1_WallE", 13.8, 1.3, 4.4, 4.8, 3.4, (t1x + 6.85, t1y, t1z), m_lime, rot_z=math.pi * 0.5)
    # Cutaway low parapet walls on South & West so interior maze is wide open to camera
    add_box("T1_LowW", (1.2, 13.6, 2.0), (t1x - 6.8, t1y, t1z + 1.0), m_lime)
    add_box("T1_LowS", (14.4, 1.2, 1.4), (t1x, t1y - 6.3, t1z + 0.7), m_sand)

    # Corner pillars & brass caps
    for sx in (-6.8, 6.8):
        for sy in (-6.3, 6.3):
            add_box(f"T1_Pil_{sx:.0f}_{sy:.0f}", (1.8, 1.8, 5.6), (t1x + sx, t1y + sy, t1z + 2.8), m_lime)
            add_box(f"T1_Cap_{sx:.0f}_{sy:.0f}", (2.2, 2.2, 0.55), (t1x + sx, t1y + sy, t1z + 5.75), m_brass)

    # Interior maze partition walls + stepping jump ledges
    add_box("T1_Maze1", (6.2, 1.0, 3.0), (t1x - 2.6, t1y + 0.6, t1z + 1.5), m_sand)
    add_box("T1_Maze2", (1.0, 5.4, 3.0), (t1x + 1.8, t1y - 2.2, t1z + 1.5), m_sand)
    add_box("T1_Ledge1", (3.6, 3.2, 1.2), (t1x - 3.6, t1y - 3.0, t1z + 0.6), m_lime)
    add_box("T1_Ledge2", (3.4, 3.0, 2.4), (t1x + 4.0, t1y - 3.2, t1z + 1.2), m_lime)
    add_box("T1_Ledge3", (3.8, 3.4, 3.4), (t1x + 3.8, t1y + 3.2, t1z + 1.7), m_lime)

    # Glowing amber-gold T1 Jump Pads
    add_cyl("T1_Pad1", 1.7, 0.35, (t1x - 3.6, t1y - 3.0, t1z + 1.38), m_jump, segs=16)
    add_cyl("T1_Pad2", 1.6, 0.35, (t1x + 3.8, t1y + 3.2, t1z + 3.58), m_jump, segs=16)
    add_ring("T1_PadRing", 2.05, 0.22, (t1x - 3.6, t1y - 3.0, t1z + 1.35), m_brass, major_seg=20)

    # --- 2. Corner Stepped Jump Room (L-Bend Back-Left) ---
    cx, cy, cz = -15.0, 10.0, 5.5
    add_stepped_plinth_base("Corner", cx, cy, cz, 12.0, 11.5, m_floor, m_sand)
    # Two clearly separated floating jump stepping blocks bridging T1 (north edge y=-4.0) -> Corner (south edge y=4.25)
    add_box("BridgeStep1", (3.8, 2.6, 1.0), (-15.0, -1.7, 2.0), m_lime)
    add_cyl("BridgeStep1_Pad", 1.08, 0.28, (-15.0, -1.7, 2.64), m_jump, segs=12)
    add_box("BridgeStep2", (3.6, 2.6, 1.0), (-15.0, 1.9, 3.8), m_lime)
    add_cyl("BridgeStep2_Pad", 1.08, 0.28, (-15.0, 1.9, 4.44), m_jump, segs=12)

    # Corner cutaway walls + colonnade pillars
    add_arch_wall("Corner_WallW", 11.2, 1.2, 4.6, 4.4, 3.3, (cx - 5.3, cy, cz), m_lime, rot_z=math.pi * 0.5)
    add_box("Corner_WallN", (11.6, 1.2, 3.2), (cx, cy + 5.15, cz + 1.6), m_lime)
    for ox in (-4.4, -1.2, 2.0, 4.8):
        add_cyl(f"Corner_Col_{ox:.1f}", 0.55, 4.8, (cx + ox, cy + 5.15, cz + 2.4), m_sand, segs=12)
    add_box("Corner_Lintel", (11.6, 1.5, 0.8), (cx, cy + 5.15, cz + 5.1), m_brass)
    add_box("Corner_MazeMid", (1.0, 4.8, 2.6), (cx + 0.6, cy - 0.8, cz + 1.3), m_sand)
    add_box("Corner_StepUp", (3.4, 3.2, 1.8), (cx + 3.4, cy - 1.2, cz + 0.9), m_lime)
    add_cyl("Corner_LaunchPad", 1.5, 0.35, (cx + 3.4, cy - 1.2, cz + 1.98), m_dash, segs=16)

    # --- 3. Narrow Glowing Cyan-and-Brass Dash Beam + Twin Aqueduct Arches ---
    beam_y, beam_z = 10.0, 9.2
    # Main narrow dash rail spanning open sky from Corner (+X) to T2
    add_box("DashBeam_Core", (17.5, 2.1, 0.95), (-0.5, beam_y, beam_z), m_brass)
    add_box("DashBeam_GlowStrip", (17.2, 1.05, 0.25), (-0.5, beam_y, beam_z + 0.58), m_dash)
    add_box("DashBeam_TrimS", (17.5, 0.28, 1.25), (-0.5, beam_y - 1.1, beam_z + 0.1), m_lime)
    add_box("DashBeam_TrimN", (17.5, 0.28, 1.25), (-0.5, beam_y + 1.1, beam_z + 0.1), m_lime)

    # Twin rounded Roman aqueduct arches (voussoir wedges, NO flat rectangular lintels)
    for idx, ax in enumerate((-4.2, 3.2)):
        add_roman_arch_voussoirs(
            f"AqueductArch_{idx}",
            (ax, beam_y, beam_z - 5.2),
            radius=2.9,
            pier_h=6.6,
            thickness=1.15,
            depth=1.8,
            mat_stone=m_lime,
            mat_brass=m_brass,
            segs=11,
        )

    # 3 crisp glowing cyan dash rings framing the narrow cyan-and-brass dash beam
    for idx, rx in enumerate((-5.8, -0.5, 4.8)):
        add_ring(
            f"DashRing_{idx}",
            2.35, 0.28,
            (rx, beam_y, beam_z + 2.3),
            m_dash,
            major_seg=20,
            rot=(0.0, math.pi * 0.5, 0.0),
        )

    # --- 4. T2 Cutaway Landing & Leap Pad Courtyard (Right-Mid) ---
    t2x, t2y, t2z = 12.2, 10.0, 9.0
    add_stepped_plinth_base("T2", t2x, t2y, t2z, 11.5, 11.5, m_floor, m_slate)
    add_arch_wall("T2_WallN", 11.0, 1.2, 4.4, 4.4, 3.2, (t2x, t2y + 5.15, t2z), m_lime, rot_z=0.0)
    add_box("T2_WallE", (1.2, 11.0, 3.0), (t2x + 5.15, t2y, t2z + 1.5), m_lime)
    add_box("T2_LowS", (11.0, 1.1, 1.6), (t2x, t2y - 5.15, t2z + 0.8), m_sand)
    add_box("T2_MazeWall", (4.5, 0.9, 2.5), (t2x - 2.2, t2y - 2.4, t2z + 1.25), m_sand)

    # T2 -> T3 Unmistakable Vertical Leap Launch Pad & Luminous Column/Rings
    add_cyl("T2_LeapPad", 2.5, 0.55, (t2x + 0.6, t2y + 0.2, t2z + 0.28), m_leap, segs=20)
    add_ring("T2_LeapPadTrim", 2.85, 0.28, (t2x + 0.6, t2y + 0.2, t2z + 0.4), m_brass, major_seg=24)

    # Angled leap column connecting T2 pad smoothly to T3 cantilevered landing balcony
    t3x, t3y, t3z = 23.0, 16.0, 19.5
    recv_pt = Vector((17.0, 8.2, t3z))
    p0 = Vector((t2x + 0.6, t2y + 0.2, t2z + 0.9))
    p1 = recv_pt + Vector((0.0, 0.0, 0.45))
    vec = p1 - p0
    mid_pt = (p0 + p1) * 0.5
    q = Vector((0, 0, 1)).rotation_difference(vec.normalized())
    add_cyl("LeapColumn", 0.52, vec.length, mid_pt, m_leap, segs=12, rot=q.to_euler())
    for k, frac in enumerate((0.28, 0.54, 0.80)):
        rp = p0.lerp(p1, frac)
        add_ring(f"LeapRing_{k}", 1.85 + k * 0.30, 0.26, rp, m_leap if k != 1 else m_dash, major_seg=20, rot=q.to_euler())

    # --- 5. T3 Single Open Octagonal Clockwork Belfry Tower (Upper-Right) ---
    add_frustum("T3_PlinthTop", 6.8, 7.6, 2.0, (t3x, t3y, t3z - 1.0), m_lime, segs=8)
    add_frustum("T3_PlinthMid", 4.6, 6.4, 3.0, (t3x, t3y, t3z - 3.5), m_sand, segs=8)
    add_frustum("T3_PlinthTip", 1.8, 4.0, 3.2, (t3x, t3y, t3z - 6.6), m_brass, segs=8)

    # Projecting cantilevered SW landing balcony + glowing lavender receiving pad/collar ring outside roof edge
    add_frustum("T3_RecvBalcony", 3.1, 3.3, 1.0, (recv_pt.x, recv_pt.y, recv_pt.z - 0.5), m_lime, segs=8)
    add_frustum("T3_RecvTrim", 3.45, 3.45, 0.36, (recv_pt.x, recv_pt.y, recv_pt.z - 0.14), m_brass, segs=8)
    add_cyl("T3_LeapRecvPad", 1.85, 0.44, (recv_pt.x, recv_pt.y, recv_pt.z + 0.22), m_leap, segs=16)
    add_ring("T3_LeapRecvRing", 2.25, 0.22, (recv_pt.x, recv_pt.y, recv_pt.z + 0.42), m_brass, major_seg=20)
    # Short cantilevered walkway bridge + underside brass support struts linking balcony to T3 plinth
    b_dir = Vector((t3x - recv_pt.x, t3y - recv_pt.y, 0.0))
    b_yaw = math.atan2(b_dir.y, b_dir.x)
    b_mid = (recv_pt + Vector((t3x, t3y, t3z))) * 0.5
    add_box("T3_RecvBridge", (b_dir.length - 1.8, 2.8, 0.8), (b_mid.x, b_mid.y, t3z - 0.4), m_lime, rot=(0.0, 0.0, b_yaw))
    add_box("T3_RecvBridgeTrim", (b_dir.length - 1.8, 3.2, 0.34), (b_mid.x, b_mid.y, t3z - 0.18), m_brass, rot=(0.0, 0.0, b_yaw))
    for s_name, s_off in (("L", Vector((-1.1, 0.9, 0.0))), ("R", Vector((1.1, -0.7, 0.0)))):
        p_a = Vector((t3x, t3y, t3z - 3.6)) + s_off * 1.4
        p_b = recv_pt + Vector((0.0, 0.0, -0.8)) + s_off * 0.9
        dv = p_b - p_a
        qs = Vector((0, 0, 1)).rotation_difference(dv.normalized())
        add_cyl(f"T3_RecvStrut_{s_name}", 0.42, dv.length, (p_a + p_b) * 0.5, m_brass, segs=8, rot=qs.to_euler())

    # Open octagonal belfry gallery (8 corner columns so chamber is airy & readable)
    chamber_h = 11.0
    col_r = 5.4
    for i in range(8):
        ang = math.pi * 2.0 * i / 8.0 + math.pi / 8.0
        px = t3x + col_r * math.cos(ang)
        py = t3y + col_r * math.sin(ang)
        add_cyl(f"T3_Col_{i}", 0.58, chamber_h, (px, py, t3z + chamber_h * 0.5), m_lime, segs=8)
    add_frustum("T3_BaseRim", 6.6, 6.6, 1.2, (t3x, t3y, t3z + 0.6), m_brass, segs=8)
    add_frustum("T3_Cornice", 6.4, 7.2, 1.6, (t3x, t3y, t3z + chamber_h + 0.8), m_lime, segs=8)
    add_frustum("T3_Dome", 6.0, 2.0, 4.2, (t3x, t3y, t3z + chamber_h + 3.6), m_slate, segs=8)
    add_frustum("T3_Cupola", 2.2, 2.2, 2.6, (t3x, t3y, t3z + chamber_h + 6.8), m_brass, segs=8)
    add_frustum("T3_Spire", 1.8, 0.18, 5.2, (t3x, t3y, t3z + chamber_h + 10.6), m_brass, segs=8)

    # Interior luminous clockwork core
    add_cyl("T3_Core", 1.9, 8.6, (t3x, t3y, t3z + 5.2), m_leap, segs=8)

    # ACTUAL toothed brass gear wheels mounted visibly on the exterior at distinct tilted angles
    add_toothed_gear(
        "T3_Gear_Main", 4.6, 3.0, 0.85, 12,
        (t3x - 3.6, t3y - 4.4, t3z + 6.2),
        m_brass,
        rot=(math.radians(78), math.radians(12), math.radians(-32)),
    )
    add_toothed_gear(
        "T3_Gear_Side", 3.4, 2.1, 0.72, 10,
        (t3x + 4.8, t3y - 2.6, t3z + 9.2),
        m_brass,
        rot=(math.radians(66), math.radians(-24), math.radians(38)),
    )
    add_toothed_gear(
        "T3_Gear_Flat", 6.8, 5.2, 0.55, 16,
        (t3x, t3y, t3z + 1.8),
        m_brass,
        rot=(0.0, 0.0, math.radians(15)),
    )

    # --- 6. Blocky Roblox Avatar Scale Proxies (~1.82 BU tall) ---
    m_av_body = make_emissive_mat("AvatarCoralWhite", (255, 250, 246), strength=1.55)
    m_av_accent = make_emissive_mat("AvatarCoralAccent", (240, 96, 68), strength=1.32)
    m_av_marker = make_emissive_mat("AvatarMarker", (252, 222, 118), strength=1.30)
    add_avatar_proxy("Avatar_T1", (t1x - 0.15, t1y - 3.9, t1z), math.radians(28), m_av_body, m_av_accent, m_av_marker)
    add_avatar_proxy("Avatar_T2", (t2x - 2.6, t2y + 0.4, t2z), math.radians(20), m_av_body, m_av_accent, m_av_marker)
    add_avatar_proxy("Avatar_T3", (recv_pt.x + 1.9, recv_pt.y - 1.1, recv_pt.z + 0.08), math.radians(140), m_av_body, m_av_accent, m_av_marker)

    # --- 7. Stylized Low-Poly Cloud Tufts ---
    clouds = [
        (-28.0, 18.0, -4.0, 2.3),
        (-2.0, 25.0, 3.0, 2.4),
        (29.0, 1.0, 8.0, 2.1),
        (-4.0, -16.5, -7.2, 1.8),
        (24.0, 25.0, 16.0, 2.1),
    ]
    for idx, (cxp, cyp, czp, sc) in enumerate(clouds):
        add_cloud_puff(f"Cloud_{idx}", (cxp, cyp, czp), sc, m_cloud)


# ---------------------------------------------------------------------------
# Auto-Framing, Rendering & JPEG Packing
# ---------------------------------------------------------------------------

def get_cluster_bbox(exclude_prefix="Cloud_"):
    bpy.context.view_layer.update()
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or obj.name.startswith(exclude_prefix):
            continue
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            mn.x, mn.y, mn.z = min(mn.x, wc.x), min(mn.y, wc.y), min(mn.z, wc.z)
            mx.x, mx.y, mx.z = max(mx.x, wc.x), max(mx.y, wc.y), max(mx.z, wc.z)
    return mn, mx


def get_mesh_stats():
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    verts = sum(len(o.data.vertices) for o in objs)
    faces = sum(len(o.data.polygons) for o in objs)
    return len(objs), verts, faces


def aim_camera(cam_obj, pos, target):
    cam_obj.location = Vector(pos)
    direction = Vector(target) - Vector(pos)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def get_cluster_verts(exclude_prefix="Cloud_"):
    bpy.context.view_layer.update()
    pts = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or obj.name.startswith(exclude_prefix):
            continue
        mw = obj.matrix_world
        for v in obj.data.vertices:
            pts.append(mw @ v.co)
    return pts


def frame_perspective_tight(cam_obj, direction_vec, mn, mx, fill=0.84, lens=42.0):
    pts = get_cluster_verts()
    d = direction_vec.normalized()
    cam_obj.data.type = "PERSP"
    cam_obj.data.lens = lens
    cam_obj.data.sensor_width = 36.0
    fov_x = 2.0 * math.atan(36.0 / (2.0 * lens))
    fov_y = 2.0 * math.atan((36.0 * (9.0 / 16.0)) / (2.0 * lens))
    center = (mn + mx) * 0.5
    dist = 42.0
    for _ in range(20):
        aim_camera(cam_obj, center + d * dist, center)
        bpy.context.view_layer.update()
        inv = cam_obj.matrix_world.inverted()
        nxs, nys = [], []
        for c in pts:
            lc = inv @ c
            depth = max(1.0, -lc.z)
            nxs.append(lc.x / (depth * math.tan(fov_x * 0.5)))
            nys.append(lc.y / (depth * math.tan(fov_y * 0.5)))
        span_x = max(nxs) - min(nxs)
        span_y = max(nys) - min(nys)
        span = max(span_x, span_y) * 0.5
        if span == 0:
            break
        # Recenter target slightly for balanced margin
        mid_nx = 0.5 * (max(nxs) + min(nxs))
        mid_ny = 0.5 * (max(nys) + min(nys))
        right = cam_obj.matrix_world.to_3x3() @ Vector((1, 0, 0))
        up = cam_obj.matrix_world.to_3x3() @ Vector((0, 1, 0))
        center += right * (mid_nx * dist * math.tan(fov_x * 0.5) * 0.35)
        center += up * (mid_ny * dist * math.tan(fov_y * 0.5) * 0.35)
        dist *= span / fill
    aim_camera(cam_obj, center + d * dist, center)


def frame_ortho_topdown(cam_obj, mn, mx, fill=0.84, tilt_deg=7.0):
    pts = get_cluster_verts()
    center = (mn + mx) * 0.5
    tilt = math.radians(tilt_deg)
    d = Vector((0.0, -math.sin(tilt), math.cos(tilt))).normalized()
    cam_obj.data.type = "ORTHO"
    cam_obj.data.clip_start = 0.5
    cam_obj.data.clip_end = 400.0
    aim_camera(cam_obj, center + d * 120.0, center)
    bpy.context.view_layer.update()
    inv = cam_obj.matrix_world.inverted()
    xs = [(inv @ c).x for c in pts]
    ys = [(inv @ c).y for c in pts]
    mid_x = 0.5 * (max(xs) + min(xs))
    mid_y = 0.5 * (max(ys) + min(ys))
    right = cam_obj.matrix_world.to_3x3() @ Vector((1, 0, 0))
    up = cam_obj.matrix_world.to_3x3() @ Vector((0, 1, 0))
    center += right * mid_x + up * mid_y
    aim_camera(cam_obj, center + d * 120.0, center)
    span_x = max(xs) - min(xs)
    span_y = max(ys) - min(ys)
    aspect = 16.0 / 9.0
    cam_obj.data.ortho_scale = max(span_x / fill, (span_y * aspect) / fill)


def pack_jpeg(png_path, jpg_path, max_bytes=MAX_JPEG_BYTES):
    im = Image.open(png_path).convert("RGB")
    im = im.resize((FINAL_W, FINAL_H), Image.Resampling.LANCZOS)
    best_q = 40
    for q in range(94, 34, -2):
        im.save(jpg_path, "JPEG", quality=q, optimize=True, progressive=True, subsampling=2)
        if os.path.getsize(jpg_path) <= max_bytes:
            best_q = q
            break
    return os.path.getsize(jpg_path), best_q


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(TMP_DIR, exist_ok=True)

    build_option_a()
    n_obj, n_vert, n_face = get_mesh_stats()
    mn, mx = get_cluster_bbox()
    print(f"[OPTION A] objects={n_obj} verts={n_vert} faces={n_face}")
    print(f"[OPTION A] bbox_min=({mn.x:.1f},{mn.y:.1f},{mn.z:.1f}) bbox_max=({mx.x:.1f},{mx.y:.1f},{mx.z:.1f})")

    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    # 1. Hero 3/4 view (slightly elevated oblique broadside so both stepping blocks & amber pads read cleanly)
    frame_perspective_tight(cam_obj, Vector((-0.42, -0.98, 0.50)), mn, mx, fill=0.88, lens=42.0)
    hero_png = os.path.join(TMP_DIR, "r2_option_a_hero.png")
    hero_jpg = os.path.join(OUT_DIR, "option_a_hero.jpg")
    bpy.context.scene.render.filepath = hero_png
    bpy.ops.render.render(write_still=True)
    hb, hq = pack_jpeg(hero_png, hero_jpg)
    print(f"[OPTION A] hero -> {hero_jpg} ({hb} B, q={hq})")

    # 2. True Orthographic Top-Down plan view (generous breathing room around T1 bottom wall)
    setup_sky_gradient(bottom_rgb=(196, 228, 252), mid_rgb=(196, 228, 252), top_rgb=(196, 228, 252), strength=1.0)
    frame_ortho_topdown(cam_obj, mn, mx, fill=0.73, tilt_deg=7.0)
    top_png = os.path.join(TMP_DIR, "r2_option_a_topdown.png")
    top_jpg = os.path.join(OUT_DIR, "option_a_topdown.jpg")
    bpy.context.scene.render.filepath = top_png
    bpy.ops.render.render(write_still=True)
    tb, tq = pack_jpeg(top_png, top_jpg)
    print(f"[OPTION A] topdown -> {top_jpg} ({tb} B, q={tq})")


if __name__ == "__main__":
    main()
