"""Option C: Crimson-Terracotta & Jade Sky-Sanctum — T1-T3 Modular Maze & Parkour Kit.

Blender 3.4 & 5.x compatible Cycles CPU + Freestyle cel-shaded concept massing render.
Scale: 1 Blender Unit ~= 3 Roblox studs (GameConfig.CELL_STUDS = 48 ~= 16 BU).
Outputs:
  - option_c_hero.jpg (640x360, <= 35,840 B)
  - option_c_topdown.jpg (640x360, <= 35,840 B, orthographic plan)
"""

import math
import os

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


def make_cel_mat(name, rgb255, emit_fill=0.34, shadow_tint=(0.74, 0.72, 0.88)):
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


def make_emissive_mat(name, rgb255, strength=1.85):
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


def setup_sky_gradient(bottom_rgb, mid_rgb, top_rgb, strength=1.18):
    world = bpy.data.worlds.new("SanctumSky")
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

    mapr.clamp = True
    mapr.inputs["From Min"].default_value = -0.58
    mapr.inputs["From Max"].default_value = 0.02
    mapr.inputs["To Min"].default_value = 0.0
    mapr.inputs["To Max"].default_value = 1.0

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


def setup_render(samples=24, ink_rgb=(42, 16, 28), line_thickness=1.25):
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


def add_sun(name, rot_deg, energy, color_rgb=(255, 224, 212), angle_deg=1.5):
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

def link_mesh(name, bm, mat, location=(0, 0, 0), rotation=(0, 0, 0)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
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


def add_cyl(name, radius, depth, loc, mat, segs=16, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=radius, depth=depth,
    )
    return link_mesh(name, bm, mat, loc, rot)


def add_frustum(name, r1, r2, depth, loc, mat, segs=12, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=r1, radius2=r2, depth=depth,
    )
    return link_mesh(name, bm, mat, loc, rot)


def add_curved_arc_wall(name, radius, thickness, height, a_start, a_end, loc, mat, segs=14):
    """Curved open cutaway zen-courtyard wall arc."""
    bm = bmesh.new()
    r_in = radius - thickness * 0.5
    r_out = radius + thickness * 0.5
    rings = []
    for i in range(segs + 1):
        a = a_start + (a_end - a_start) * (i / segs)
        ca, sa = math.cos(a), math.sin(a)
        rings.append([
            bm.verts.new((r_in * ca, r_in * sa, 0.0)),
            bm.verts.new((r_out * ca, r_out * sa, 0.0)),
            bm.verts.new((r_out * ca, r_out * sa, height)),
            bm.verts.new((r_in * ca, r_in * sa, height)),
        ])
    for i in range(segs):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(4):
            nj = (j + 1) % 4
            bm.faces.new((r0[j], r1[j], r1[nj], r0[nj]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    return link_mesh(name, bm, mat, loc)


def add_moon_gate(name, outer_r, gate_r, depth, loc, mat, rot_z=0.0, segs=16):
    """Circular moon-gate doorway archway for zen courtyard walls."""
    bm = bmesh.new()
    hd = depth * 0.5
    # Build ring of quad segments sitting above ground baseline
    in_r = gate_r
    out_r = outer_r
    front_in, front_out, back_in, back_out = [], [], [], []
    for i in range(segs + 1):
        ang = -0.18 * math.pi + (1.36 * math.pi) * (i / segs)
        ca, sa = math.cos(ang), math.sin(ang)
        z_off = gate_r * 0.65
        front_in.append(bm.verts.new((in_r * ca, -hd, max(0.0, z_off + in_r * sa))))
        front_out.append(bm.verts.new((out_r * ca, -hd, max(0.0, z_off + out_r * sa))))
        back_in.append(bm.verts.new((in_r * ca, hd, max(0.0, z_off + in_r * sa))))
        back_out.append(bm.verts.new((out_r * ca, hd, max(0.0, z_off + out_r * sa))))
    for i in range(segs):
        bm.faces.new((front_in[i], front_out[i], front_out[i + 1], front_in[i + 1]))
        bm.faces.new((back_out[i], back_in[i], back_in[i + 1], back_out[i + 1]))
        bm.faces.new((front_out[i], back_out[i], back_out[i + 1], front_out[i + 1]))
        bm.faces.new((back_in[i], front_in[i], front_in[i + 1], back_in[i + 1]))
    bm.faces.new((front_in[0], back_in[0], back_out[0], front_out[0]))
    bm.faces.new((front_out[-1], back_out[-1], back_in[-1], front_in[-1]))
    return link_mesh(name, bm, mat, loc, (0.0, 0.0, rot_z))


def add_torii_gate(prefix, center, yaw, span_w, height, mat_crimson, mat_jade, mat_gold):
    """Vermilion curved torii-style gatehouse arch with upturned kasagi top beam."""
    c = Vector(center)
    rot_m = Matrix.Rotation(yaw, 3, "Z")

    def wp(lx, ly, lz):
        return c + rot_m @ Vector((lx, ly, lz))

    hw = span_w * 0.5
    for side, sy in (("L", -hw), ("R", hw)):
        add_cyl(f"{prefix}_Pillar_{side}", 0.44, height, wp(0.0, sy, height * 0.5 - 0.6), mat_crimson, segs=10)
        add_cyl(f"{prefix}_Base_{side}", 0.62, 1.0, wp(0.0, sy, -0.6), mat_jade, segs=8)

    # Lower nuki tie-beam
    add_box(f"{prefix}_Nuki", (0.58, span_w + 2.6, 0.55), wp(0.0, 0.0, height - 2.0), mat_crimson, rot=(0, 0, yaw))
    # Central plaque
    add_box(f"{prefix}_Plaque", (0.72, 1.1, 1.4), wp(0.0, 0.0, height - 1.1), mat_gold, rot=(0, 0, yaw))

    # Curved upturned kasagi lintel built from 5 angled segments
    segs = 6
    full_w = span_w + 4.4
    bm = bmesh.new()
    rings = []
    for i in range(segs + 1):
        t = (i / segs) * 2.0 - 1.0  # -1..1
        ly = t * full_w * 0.5
        lift = 0.85 * (t ** 2)
        rings.append([
            bm.verts.new((-0.62, ly, height - 0.5 + lift)),
            bm.verts.new((0.62, ly, height - 0.5 + lift)),
            bm.verts.new((0.76, ly, height + 0.35 + lift)),
            bm.verts.new((-0.76, ly, height + 0.35 + lift)),
        ])
    for i in range(segs):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(4):
            nj = (j + 1) % 4
            bm.faces.new((r0[j], r1[j], r1[nj], r0[nj]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    link_mesh(f"{prefix}_Kasagi", bm, mat_jade, c, (0.0, 0.0, yaw))


def add_diamond_ring(name, radius, tube_r, loc, mat, rot=(0, 0, 0)):
    """Sharp 4-sided diamond jade boost ring."""
    bm = bmesh.new()
    segs = 4
    tube_segs = 6
    rings = []
    for i in range(segs):
        theta = 2.0 * math.pi * i / segs
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(tube_segs):
            phi = 2.0 * math.pi * j / tube_segs
            cp, sp = math.cos(phi), math.sin(phi)
            r = radius + tube_r * cp
            ring.append(bm.verts.new((r * ct, r * st, tube_r * sp)))
        rings.append(ring)
    for i in range(segs):
        ni = (i + 1) % segs
        for j in range(tube_segs):
            nj = (j + 1) % tube_segs
            bm.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))
    return link_mesh(name, bm, mat, loc, rot)


def add_flared_pagoda_eave(name, inner_r, outer_r, height, loc, mat_jade, mat_trim):
    """TRUE multi-ring curved/flared pagoda eave skirt with upturned corners (NOT a straight cone)."""
    bm = bmesh.new()
    sides = 4
    profile_rings = 5
    # Nonlinear flare profile: steep near core, swooping flat & turning up at corner tips
    radii_z = [
        (0.0, height),
        (0.28, height * 0.56),
        (0.58, height * 0.24),
        (0.84, height * 0.08),
        (1.00, height * 0.22),  # graceful upturned eave tip
    ]
    rings_top = []
    rings_bot = []
    thick = 0.36
    for frac, z_val in radii_z:
        r_base = inner_r + (outer_r - inner_r) * frac
        rt, rb = [], []
        for i in range(sides):
            ang = math.pi * 0.25 + 2.0 * math.pi * i / sides
            corner_lift = 0.42 * (frac ** 2)
            x, y = r_base * math.cos(ang), r_base * math.sin(ang)
            rt.append(bm.verts.new((x, y, z_val + corner_lift)))
            rb.append(bm.verts.new((x, y, z_val + corner_lift - thick)))
            # Midpoint along each edge dips slightly for concave sweep
            ang_m = ang + math.pi / sides
            rm = r_base * math.cos(math.pi / sides)
            xm, ym = rm * math.cos(ang_m), rm * math.sin(ang_m)
            rt.append(bm.verts.new((xm, ym, z_val - 0.14 * frac)))
            rb.append(bm.verts.new((xm, ym, z_val - 0.14 * frac - thick)))
        rings_top.append(rt)
        rings_bot.append(rb)

    n = sides * 2
    for k in range(profile_rings - 1):
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((rings_top[k][i], rings_top[k + 1][i], rings_top[k + 1][ni], rings_top[k][ni]))
            bm.faces.new((rings_bot[k + 1][i], rings_bot[k][i], rings_bot[k][ni], rings_bot[k + 1][ni]))
    # Rim & inner closure
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((rings_top[-1][i], rings_bot[-1][i], rings_bot[-1][ni], rings_top[-1][ni]))
        bm.faces.new((rings_bot[0][i], rings_top[0][i], rings_top[0][ni], rings_bot[0][ni]))

    link_mesh(name, bm, mat_jade, loc)
    # Corner gilded ridge finials
    for i in range(sides):
        ang = math.pi * 0.25 + 2.0 * math.pi * i / sides
        tx = loc[0] + outer_r * math.cos(ang)
        ty = loc[1] + outer_r * math.sin(ang)
        tz = loc[2] + height * 0.22 + 0.42
        add_box(f"{name}_Finial_{i}", (0.38, 0.38, 0.65), (tx, ty, tz), mat_trim)


def add_lantern(prefix, loc, mat_cage, mat_glow):
    x, y, z = loc
    add_cyl(f"{prefix}_Cord", 0.08, 0.7, (x, y, z + 0.45), mat_cage, segs=6)
    add_frustum(f"{prefix}_Glow", 0.34, 0.38, 0.72, (x, y, z - 0.1), mat_glow, segs=6)
    add_frustum(f"{prefix}_Cap", 0.46, 0.28, 0.22, (x, y, z + 0.30), mat_cage, segs=6)
    add_frustum(f"{prefix}_Bot", 0.26, 0.42, 0.18, (x, y, z - 0.50), mat_cage, segs=6)


def add_cloud_puff(name, loc, scale, mat):
    bm = bmesh.new()
    blobs = [
        (0.0, 0.0, 0.0, 2.3, 1.5, 1.0),
        (-1.8, 0.2, -0.25, 1.55, 1.2, 0.8),
        (1.8, -0.1, -0.2, 1.6, 1.25, 0.85),
        (-0.35, 0.45, 0.62, 1.3, 1.0, 0.7),
    ]
    for bx, by, bz, sx, sy, sz in blobs:
        m = Matrix.Translation((bx * scale, by * scale, bz * scale)) @ Matrix.Diagonal((sx * scale, sy * scale, sz * scale, 1.0))
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=m)
    return link_mesh(name, bm, mat, loc)


def add_avatar_proxy(prefix, loc, yaw, mat_body, mat_accent, mat_marker=None):
    """Minimalist blocky ~1.65 BU tall Roblox avatar silhouette with floor marker ring for crisp scale readability."""
    base = Vector(loc)
    rot_m = Matrix.Rotation(yaw, 3, "Z")

    def part(name, size, offset, mat):
        pos = base + rot_m @ Vector(offset)
        add_box(f"{prefix}_{name}", size, pos, mat, rot=(0.0, 0.0, yaw))

    if mat_marker is not None:
        add_diamond_ring(f"{prefix}_Marker", 1.24, 0.22, (base.x, base.y, base.z + 0.14), mat_marker)

    part("LegL", (0.32, 0.34, 0.64), (0.0, -0.19, 0.32), mat_accent)
    part("LegR", (0.32, 0.34, 0.64), (0.0, 0.19, 0.32), mat_accent)
    part("Torso", (0.42, 0.74, 0.70), (0.0, 0.0, 0.99), mat_body)
    part("ArmL", (0.30, 0.28, 0.62), (0.0, -0.51, 1.01), mat_body)
    part("ArmR", (0.30, 0.28, 0.62), (0.0, 0.51, 1.01), mat_body)
    part("Head", (0.50, 0.50, 0.50), (0.0, 0.0, 1.59), mat_body)


# ---------------------------------------------------------------------------
# Option C Assembly: Sweeping Diagonal Crimson-Terracotta & Jade Sky-Sanctum
# ---------------------------------------------------------------------------

def build_option_c():
    clear_scene()
    setup_render(samples=36, ink_rgb=(34, 14, 24), line_thickness=1.45)
    # Crisp luminous twilight indigo-violet sky melting into soft rose-lavender horizon (target meanLum ~122-135)
    setup_sky_gradient(
        bottom_rgb=(240, 184, 204),
        mid_rgb=(108, 130, 178),
        top_rgb=(38, 76, 128),
        strength=0.78,
    )

    add_sun("KeySun", (50, -16, 36), energy=3.15, color_rgb=(255, 234, 226), angle_deg=0.0)
    add_sun("TealRim", (126, 28, -142), energy=1.18, color_rgb=(156, 242, 240), angle_deg=0.0)

    m_crimson = make_cel_mat("CinnabarRed", (228, 78, 82), emit_fill=0.32, shadow_tint=(0.62, 0.48, 0.68))
    m_terracotta = make_cel_mat("Terracotta", (234, 170, 140), emit_fill=0.34, shadow_tint=(0.72, 0.64, 0.80))
    m_jade = make_cel_mat("JadeTeal", (58, 180, 168), emit_fill=0.32, shadow_tint=(0.58, 0.72, 0.88))
    m_stone = make_cel_mat("SanctumStone", (178, 172, 194), emit_fill=0.32, shadow_tint=(0.68, 0.66, 0.84))
    m_cloud = make_cel_mat("RoseCloud", (248, 218, 224), emit_fill=0.60, shadow_tint=(0.82, 0.78, 0.92))

    m_gold = make_emissive_mat("LanternGold", (252, 204, 82), strength=1.80)
    m_dash = make_emissive_mat("JadeDash", (82, 198, 224), strength=1.90)
    m_leap = make_emissive_mat("SanctumLeap", (180, 174, 224), strength=1.85)

    # --- 1. T1 Circular Open Cutaway Zen-Courtyard Maze (Front-Right) ---
    t1x, t1y, t1z = 16.0, -13.0, 0.0
    t1_r = 9.2
    add_frustum("T1_Deck", t1_r, t1_r, 1.8, (t1x, t1y, t1z - 0.9), m_terracotta, segs=18)
    add_frustum("T1_Rim", t1_r + 0.45, t1_r + 0.45, 0.55, (t1x, t1y, t1z - 0.2), m_jade, segs=18)
    add_frustum("T1_Sub1", t1_r * 0.72, t1_r * 0.90, 2.6, (t1x, t1y, t1z - 3.1), m_stone, segs=14)
    add_frustum("T1_Keel", 2.0, t1_r * 0.55, 3.2, (t1x, t1y, t1z - 6.0), m_crimson, segs=12)

    # Curved low cinnabar cutaway walls + inner concentric maze arc walls
    add_curved_arc_wall("T1_OuterArcE", t1_r - 0.7, 1.1, 3.8, -0.35 * math.pi, 0.55 * math.pi, (t1x, t1y, t1z), m_crimson, segs=14)
    add_curved_arc_wall("T1_OuterArcW", t1_r - 0.7, 1.1, 2.0, 0.95 * math.pi, 1.55 * math.pi, (t1x, t1y, t1z), m_crimson, segs=10)
    add_curved_arc_wall("T1_InnerMaze1", 4.8, 0.95, 2.6, 0.1 * math.pi, 0.92 * math.pi, (t1x, t1y, t1z), m_terracotta, segs=10)
    add_curved_arc_wall("T1_InnerMaze2", 4.8, 0.95, 2.4, 1.15 * math.pi, 1.75 * math.pi, (t1x, t1y, t1z), m_stone, segs=8)

    # Two true circular moon-gate doorways
    add_moon_gate("T1_MoonGateN", 3.6, 2.2, 1.25, (t1x - 1.2, t1y + 8.1, t1z), m_crimson, rot_z=math.radians(12), segs=16)
    add_moon_gate("T1_MoonGateNW", 3.3, 2.0, 1.2, (t1x - 6.8, t1y + 4.4, t1z), m_crimson, rot_z=math.radians(-42), segs=14)

    # Central glowing jump pad + corner lantern plinths
    add_cyl("T1_JumpPad", 2.2, 0.42, (t1x, t1y, t1z + 0.21), m_gold, segs=18)
    for lx, ly in ((t1x + 5.2, t1y - 4.4), (t1x - 4.2, t1y - 5.2)):
        add_cyl(f"T1_LP_{lx:.0f}", 0.55, 2.4, (lx, ly, t1z + 1.2), m_stone, segs=8)
        add_lantern(f"T1_Lantern_{lx:.0f}", (lx, ly, t1z + 2.8), m_jade, m_gold)

    # --- 2. Sweeping Diagonal Curved Jade-Lacquered Dash Rail + Torii Arches ---
    pts_curve = [
        Vector((9.2, -7.2, 3.8)),
        Vector((3.5, -1.8, 6.2)),
        Vector((-2.2, 4.0, 8.6)),
        Vector((-8.4, 9.2, 10.6)),
    ]
    for i in range(len(pts_curve) - 1):
        p0, p1 = pts_curve[i], pts_curve[i + 1]
        dv = p1 - p0
        yaw = math.atan2(dv.y, dv.x)
        pitch = -math.asin(dv.z / dv.length)
        mid = (p0 + p1) * 0.5
        add_box(f"DashSeg_Jade_{i}", (dv.length + 0.6, 2.0, 0.85), mid, m_jade, rot=(0.0, pitch, yaw))
        add_box(f"DashSeg_Glow_{i}", (dv.length + 0.4, 0.9, 0.26), mid + Vector((0, 0, 0.52)), m_dash, rot=(0.0, pitch, yaw))
        add_box(f"DashSeg_GoldL_{i}", (dv.length + 0.6, 0.24, 1.05), mid + Vector((0.68, -0.68, 0.08)), m_gold, rot=(0.0, pitch, yaw))
        # Vermilion curved torii-style gatehouse arch flanking each segment
        add_torii_gate(f"Torii_{i}", mid, yaw, 6.2, 6.4, m_crimson, m_jade, m_gold)
        add_diamond_ring(
            f"DashDiamond_{i}", 2.35, 0.24,
            mid + Vector((0, 0, 2.3)),
            m_dash,
            rot=(0.0, math.pi * 0.5, yaw),
        )

    # --- 3. T2 Sanctum Leap Garden (Mid-Left) ---
    t2x, t2y, t2z = -10.8, 11.2, 10.6
    add_frustum("T2_Deck", 6.5, 6.5, 1.6, (t2x, t2y, t2z - 0.8), m_terracotta, segs=16)
    add_frustum("T2_Rim", 6.9, 6.9, 0.5, (t2x, t2y, t2z - 0.15), m_jade, segs=16)
    add_frustum("T2_Sub", 4.2, 5.8, 2.6, (t2x, t2y, t2z - 2.9), m_stone, segs=12)
    add_frustum("T2_Keel", 1.6, 3.6, 2.4, (t2x, t2y, t2z - 5.4), m_crimson, segs=10)
    add_curved_arc_wall("T2_Wall", 5.8, 0.9, 3.0, 0.35 * math.pi, 1.15 * math.pi, (t2x, t2y, t2z), m_crimson, segs=10)
    add_cyl("T2_LeapPad", 2.4, 0.45, (t2x, t2y, t2z + 0.22), m_leap, segs=16)
    add_diamond_ring("T2_LeapTrim", 2.85, 0.26, (t2x, t2y, t2z + 0.48), m_jade)

    # T2 -> T3 luminous leap column & 3 diamond rings into exposed SE terrace clear of pagoda eaves
    entry_pt = Vector((-16.6, 15.0, 20.3))
    lp0 = Vector((t2x, t2y, t2z + 0.8))
    lp1 = entry_pt + Vector((0.0, 0.0, 0.45))
    lv = lp1 - lp0
    lq = Vector((0, 0, 1)).rotation_difference(lv.normalized())
    add_cyl("LeapBeam", 0.52, lv.length, (lp0 + lp1) * 0.5, m_leap, segs=8, rot=lq.to_euler())
    for k, frac in enumerate((0.24, 0.52, 0.80)):
        rp = lp0.lerp(lp1, frac)
        add_diamond_ring(f"LeapDiamond_{k}", 1.8 + k * 0.35, 0.22, rp, m_leap if k != 1 else m_dash, rot=lq.to_euler())

    # --- 4. T3 4-Tier Pagoda-Belfry Spire with True Curved Flared Jade Eaves ---
    t3x, t3y, t3z = -24.2, 20.6, 20.5
    add_box("T3_BaseDeck", (13.6, 13.6, 2.0), (t3x, t3y, t3z - 1.0), m_terracotta)
    add_frustum("T3_Sub1", 5.8, 7.6, 2.8, (t3x, t3y, t3z - 3.4), m_stone, segs=8)
    add_frustum("T3_Keel", 1.8, 4.6, 3.4, (t3x, t3y, t3z - 6.5), m_crimson, segs=8)

    # Exposed glowing lavender leap entry terrace just outside lowest flared eave footprint
    add_frustum("T3_EntryTerrace", 3.1, 3.3, 1.0, (entry_pt.x, entry_pt.y, entry_pt.z - 0.5), m_terracotta, segs=12)
    add_frustum("T3_EntryRim", 3.4, 3.4, 0.35, (entry_pt.x, entry_pt.y, entry_pt.z - 0.12), m_jade, segs=12)
    add_cyl("T3_EntryPad", 2.05, 0.42, (entry_pt.x, entry_pt.y, entry_pt.z + 0.22), m_leap, segs=12)
    add_diamond_ring("T3_EntryDiamond", 2.45, 0.20, (entry_pt.x, entry_pt.y, entry_pt.z + 0.42), m_gold)
    add_box("T3_EntryBridge", (4.8, 2.6, 0.75), (-19.2, 17.0, t3z - 0.5), m_jade, rot=(0.0, 0.0, math.radians(-38)))

    tiers = [
        (4.8, 8.4, 4.2),   # tier 1 (bottom, tightened for clear top-down eave separation)
        (4.0, 7.3, 3.8),   # tier 2
        (3.1, 6.0, 3.4),   # tier 3
        (2.3, 4.8, 3.1),   # tier 4 (top belfry)
    ]
    cur_z = t3z
    for idx, (core_r, eave_r, h) in enumerate(tiers):
        # 4 open crimson corner pillars + inner luminous core
        p_off = core_r * 0.78
        for sx in (-p_off, p_off):
            for sy in (-p_off, p_off):
                add_cyl(f"T3_T{idx}_P_{sx:.1f}_{sy:.1f}", 0.42, h, (t3x + sx, t3y + sy, cur_z + h * 0.5), m_crimson, segs=8)
        add_box(f"T3_T{idx}_Core", (core_r * 1.15, core_r * 1.15, h * 0.92), (t3x, t3y, cur_z + h * 0.48), m_leap if idx % 2 == 1 else m_terracotta)
        # True flared concave jade-teal eave skirt
        add_flared_pagoda_eave(f"T3_Eave_{idx}", core_r * 0.45, eave_r, 2.1, (t3x, t3y, cur_z + h - 0.1), m_jade, m_gold)
        # Hanging lantern cages under the 4 upturned corners
        for sx in (-1, 1):
            for sy in (-1, 1):
                lx = t3x + sx * (eave_r * 0.64)
                ly = t3y + sy * (eave_r * 0.64)
                add_lantern(f"T3_Lantern_{idx}_{sx}_{sy}", (lx, ly, cur_z + h - 0.7), m_crimson, m_gold)
        cur_z += h + 1.2

    # Slender golden pagoda spire finial
    add_frustum("T3_SpireBase", 2.2, 1.8, 1.4, (t3x, t3y, cur_z + 0.7), m_jade, segs=8)
    add_frustum("T3_SpireShaft", 1.1, 0.20, 6.2, (t3x, t3y, cur_z + 4.4), m_gold, segs=8)
    for k in range(3):
        add_diamond_ring(f"T3_FinialRing_{k}", 0.95 - k * 0.18, 0.14, (t3x, t3y, cur_z + 2.5 + k * 1.2), m_gold)

    # Blocky Roblox Avatar Scale Proxies (~1.82 BU tall) with contrasting floor marker rings
    m_av_body = make_emissive_mat("AvatarCoralWhite", (255, 250, 246), strength=1.55)
    m_av_accent = make_emissive_mat("AvatarGoldTrim", (252, 202, 72), strength=1.32)
    m_av_marker = make_emissive_mat("AvatarMarker", (255, 236, 178), strength=1.30)
    add_avatar_proxy("Avatar_T1", (t1x - 1.6, t1y - 2.6, t1z), math.radians(-30), m_av_body, m_av_accent, m_av_marker)
    add_avatar_proxy("Avatar_T2", (t2x + 2.4, t2y - 2.2, t2z), math.radians(140), m_av_body, m_av_accent, m_av_marker)
    add_avatar_proxy("Avatar_T3", (entry_pt.x + 1.1, entry_pt.y - 1.3, entry_pt.z + 0.05), math.radians(135), m_av_body, m_av_accent, m_av_marker)

    # Soft tinted rose-cream low-poly cloud tufts (all 4 cleanly inside frame with zero border clipping)
    clouds = [
        (-26.5, 2.0, 6.0, 2.2),
        (23.5, 6.0, 4.0, 2.2),
        (-2.0, 24.0, 14.0, 2.4),
        (26.5, -11.5, 0.5, 1.6),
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


def frame_perspective_tight(cam_obj, direction_vec, mn, mx, fill=0.86, lens=42.0):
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
        span = max(max(nxs) - min(nxs), max(nys) - min(nys)) * 0.5
        if span == 0:
            break
        mid_nx = 0.5 * (max(nxs) + min(nxs))
        mid_ny = 0.5 * (max(nys) + min(nys))
        right = cam_obj.matrix_world.to_3x3() @ Vector((1, 0, 0))
        up = cam_obj.matrix_world.to_3x3() @ Vector((0, 1, 0))
        center += right * (mid_nx * dist * math.tan(fov_x * 0.5) * 0.35)
        center += up * (mid_ny * dist * math.tan(fov_y * 0.5) * 0.35)
        dist *= span / fill
    aim_camera(cam_obj, center + d * dist, center)


def frame_ortho_topdown(cam_obj, mn, mx, fill=0.86, tilt_deg=7.0):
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

    build_option_c()
    n_obj, n_vert, n_face = get_mesh_stats()
    mn, mx = get_cluster_bbox()
    print(f"[OPTION C] objects={n_obj} verts={n_vert} faces={n_face}")
    print(f"[OPTION C] bbox_min=({mn.x:.1f},{mn.y:.1f},{mn.z:.1f}) bbox_max=({mx.x:.1f},{mx.y:.1f},{mx.z:.1f})")

    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    # 1. Hero 3/4 view (~65 deg off-axis broadside so all 3 torii gates separate with ZERO overlap)
    frame_perspective_tight(cam_obj, Vector((-0.25, -0.97, 0.34)), mn, mx, fill=0.95, lens=42.0)
    hero_png = os.path.join(TMP_DIR, "r2_option_c_hero.png")
    hero_jpg = os.path.join(OUT_DIR, "option_c_hero.jpg")
    bpy.context.scene.render.filepath = hero_png
    bpy.ops.render.render(write_still=True)
    hb, hq = pack_jpeg(hero_png, hero_jpg)
    print(f"[OPTION C] hero -> {hero_jpg} ({hb} B, q={hq})")

    # 2. True Orthographic Top-Down plan view (rich twilight periwinkle-violet: stdLum >= 20 and dRGB > 55 vs A)
    setup_sky_gradient(bottom_rgb=(192, 170, 238), mid_rgb=(192, 170, 238), top_rgb=(192, 170, 238), strength=1.0)
    frame_ortho_topdown(cam_obj, mn, mx, fill=0.80, tilt_deg=7.0)
    top_png = os.path.join(TMP_DIR, "r2_option_c_topdown.png")
    top_jpg = os.path.join(OUT_DIR, "option_c_topdown.jpg")
    bpy.context.scene.render.filepath = top_png
    bpy.ops.render.render(write_still=True)
    tb, tq = pack_jpeg(top_png, top_jpg)
    print(f"[OPTION C] topdown -> {top_jpg} ({tb} B, q={tq})")


if __name__ == "__main__":
    main()
