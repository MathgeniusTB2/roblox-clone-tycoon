"""Option B: Basalt & Molten-Copper Industrial Foundry — T1-T3 Modular Maze & Parkour Kit.

Blender 3.4 & 5.x compatible Cycles CPU + Freestyle cel-shaded concept massing render.
Scale: 1 Blender Unit ~= 3 Roblox studs (GameConfig.CELL_STUDS = 48 ~= 16 BU).
Outputs:
  - option_b_hero.jpg (640x360, <= 35,840 B)
  - option_b_topdown.jpg (640x360, <= 35,840 B, orthographic plan)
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


def make_cel_mat(name, rgb255, emit_fill=0.34, shadow_tint=(0.82, 0.74, 0.70)):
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


def setup_sky_gradient(bottom_rgb, mid_rgb, top_rgb, strength=1.18):
    world = bpy.data.worlds.new("FoundrySky")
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


def setup_render(samples=24, ink_rgb=(24, 20, 26), line_thickness=1.30):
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


def add_sun(name, rot_deg, energy, color_rgb=(255, 226, 188), angle_deg=1.5):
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


def add_cyl(name, radius, depth, loc, mat, segs=12, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=radius, depth=depth,
    )
    return link_mesh(name, bm, mat, loc, rot)


def add_frustum(name, r1, r2, depth, loc, mat, segs=6, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=r1, radius2=r2, depth=depth,
    )
    return link_mesh(name, bm, mat, loc, rot)


def add_beam_between(name, p0, p1, radius, mat, segs=6):
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-4:
        return None
    mid = (v0 + v1) * 0.5
    q = Vector((0, 0, 1)).rotation_difference(dv.normalized())
    return add_cyl(name, radius, length, mid, mat, segs=segs, rot=q.to_euler())


def add_hex_ring(name, radius, tube_r, loc, mat, rot=(0, 0, 0)):
    """Sharp 6-sided hexagonal dash chevron ring."""
    bm = bmesh.new()
    segs = 6
    tube_segs = 6
    rings = []
    for i in range(segs):
        theta = 2.0 * math.pi * i / segs + math.pi / 6.0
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


def add_a_frame_gantry(prefix, center, yaw, span_w, height, mat_steel, mat_copper):
    """TRUE diagonal A-frame steel gantry arch framing the industrial dash rail."""
    c = Vector(center)
    rot_m = Matrix.Rotation(yaw, 3, "Z")

    def wp(lx, ly, lz):
        return c + rot_m @ Vector((lx, ly, lz))

    hw = span_w * 0.5
    top_hw = span_w * 0.24
    # Left & right inclined steel legs
    add_beam_between(f"{prefix}_LegL", wp(0.0, -hw, -1.8), wp(0.0, -top_hw, height), 0.42, mat_steel, segs=6)
    add_beam_between(f"{prefix}_LegR", wp(0.0, hw, -1.8), wp(0.0, top_hw, height), 0.42, mat_steel, segs=6)
    # Crossbar & copper apex collar
    add_beam_between(f"{prefix}_TopBar", wp(0.0, -top_hw - 0.5, height), wp(0.0, top_hw + 0.5, height), 0.48, mat_copper, segs=6)
    add_beam_between(f"{prefix}_MidBraceL", wp(0.0, -hw * 0.78, height * 0.38), wp(0.0, -top_hw * 1.15, height * 0.85), 0.24, mat_copper, segs=6)
    add_beam_between(f"{prefix}_MidBraceR", wp(0.0, hw * 0.78, height * 0.38), wp(0.0, top_hw * 1.15, height * 0.85), 0.24, mat_copper, segs=6)


def add_cloud_puff(name, loc, scale, mat):
    bm = bmesh.new()
    blobs = [
        (0.0, 0.0, 0.0, 2.3, 1.6, 1.0),
        (-1.9, 0.15, -0.25, 1.5, 1.2, 0.8),
        (1.9, -0.1, -0.2, 1.65, 1.25, 0.85),
        (-0.4, 0.4, 0.6, 1.3, 1.05, 0.7),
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
        add_hex_ring(f"{prefix}_Marker", 1.24, 0.22, (base.x, base.y, base.z + 0.14), mat_marker)

    part("LegL", (0.32, 0.34, 0.64), (0.0, -0.19, 0.32), mat_accent)
    part("LegR", (0.32, 0.34, 0.64), (0.0, 0.19, 0.32), mat_accent)
    part("Torso", (0.42, 0.74, 0.70), (0.0, 0.0, 0.99), mat_body)
    part("ArmL", (0.30, 0.28, 0.62), (0.0, -0.51, 1.01), mat_body)
    part("ArmR", (0.30, 0.28, 0.62), (0.0, 0.51, 1.01), mat_body)
    part("Head", (0.50, 0.50, 0.50), (0.0, 0.0, 1.59), mat_body)


# ---------------------------------------------------------------------------
# Option B Assembly: Offset Z-Switchback Basalt & Molten-Copper Foundry
# ---------------------------------------------------------------------------

def build_option_b():
    clear_scene()
    setup_render(samples=36, ink_rgb=(24, 18, 24), line_thickness=1.45)
    # Pale warm golden-apricot horizon fading up into dusty rose-plum / soft muted slate-twilight zenith
    setup_sky_gradient(
        bottom_rgb=(248, 212, 182),
        mid_rgb=(196, 152, 158),
        top_rgb=(108, 102, 134),
        strength=0.88,
    )

    # Strong warm sun (0 deg hard graphic cel shadow) + soft cool-rose/amber rim fill
    add_sun("KeySun", (48, 22, -32), energy=2.95, color_rgb=(255, 232, 192), angle_deg=0.0)
    add_sun("AmberRim", (130, -24, 148), energy=1.20, color_rgb=(255, 216, 182), angle_deg=0.0)

    # Palette — crisp mid-slate basalt + molten copper + bright emissive accents
    m_basalt = make_cel_mat("BasaltSlate", (98, 102, 116), emit_fill=0.38, shadow_tint=(0.76, 0.72, 0.78))
    m_basalt_hi = make_cel_mat("BasaltDeck", (134, 136, 148), emit_fill=0.40, shadow_tint=(0.82, 0.78, 0.80))
    m_copper = make_cel_mat("MoltenCopper", (228, 126, 56), emit_fill=0.34, shadow_tint=(0.82, 0.62, 0.50))
    m_steel = make_cel_mat("GantrySteel", (112, 118, 132), emit_fill=0.36, shadow_tint=(0.74, 0.74, 0.82))
    m_sand_t1 = make_cel_mat("T1GoldTrim", (224, 194, 146), emit_fill=0.36, shadow_tint=(0.82, 0.76, 0.72))
    m_cloud = make_cel_mat("WarmCloud", (248, 228, 218), emit_fill=0.62, shadow_tint=(0.88, 0.80, 0.82))

    m_slag = make_emissive_mat("SlagAmber", (252, 148, 42), strength=1.75)
    m_dash = make_emissive_mat("DashCyan", (82, 198, 224), strength=1.90)
    m_leap = make_emissive_mat("LeapViolet", (172, 168, 214), strength=1.80)

    # --- 1. T1 TRUE 6-Sided Hexagonal Cutaway Foundry Bay (Front-Center) ---
    t1x, t1y, t1z = 4.0, -14.0, 0.0
    hex_r = 9.4
    # Stepped hexagonal basalt underside plinth
    add_frustum("T1_HexDeck", hex_r, hex_r, 1.8, (t1x, t1y, t1z - 0.9), m_basalt_hi, segs=6)
    add_frustum("T1_HexTrim", hex_r + 0.45, hex_r + 0.45, 0.55, (t1x, t1y, t1z - 0.2), m_copper, segs=6)
    add_frustum("T1_HexSub1", hex_r * 0.78, hex_r * 0.90, 2.4, (t1x, t1y, t1z - 3.0), m_basalt, segs=6)
    add_frustum("T1_HexKeel", hex_r * 0.34, hex_r * 0.62, 3.2, (t1x, t1y, t1z - 5.8), m_copper, segs=6)

    # Glowing molten slag grate floor ring visible inside cutaway bay
    add_frustum("T1_SlagCore", 3.6, 3.6, 0.16, (t1x, t1y, t1z + 0.08), m_slag, segs=6)
    add_frustum("T1_JumpPadCenter", 2.0, 2.0, 0.35, (t1x, t1y, t1z + 0.26), m_sand_t1, segs=6)

    # 6 perimeter vertices with open slag-grate walls on 4 sides (2 sides low cutaway)
    pts = [
        Vector((t1x + (hex_r - 0.8) * math.cos(math.pi / 3.0 * i),
                t1y + (hex_r - 0.8) * math.sin(math.pi / 3.0 * i),
                t1z))
        for i in range(6)
    ]
    for i in range(6):
        p0, p1 = pts[i], pts[(i + 1) % 6]
        edge_v = p1 - p0
        yaw = math.atan2(edge_v.y, edge_v.x)
        mid = (p0 + p1) * 0.5
        # Corner riveted buttress column
        add_frustum(f"T1_Buttress_{i}", 0.95, 0.82, 4.8 if i in (1, 2, 3, 4) else 2.6,
                    (p0.x, p0.y, t1z + (2.4 if i in (1, 2, 3, 4) else 1.3)), m_copper, segs=6)
        if i in (0, 1, 2):  # taller back/side slatted foundry walls
            for frac in (0.22, 0.42, 0.62, 0.82):
                sp = p0.lerp(p1, frac)
                add_box(f"T1_Slat_{i}_{frac:.2f}", (0.35, 0.45, 3.6), (sp.x, sp.y, t1z + 1.8), m_basalt, rot=(0, 0, yaw))
            add_box(f"T1_TopBeam_{i}", (edge_v.length, 0.85, 0.65), (mid.x, mid.y, t1z + 3.9), m_copper, rot=(0, 0, yaw))
        else:  # low cutaway lip on camera-facing edges
            add_box(f"T1_LowLip_{i}", (edge_v.length, 0.75, 1.3), (mid.x, mid.y, t1z + 0.65), m_basalt, rot=(0, 0, yaw))

    # Interior angled baffle maze walls
    add_box("T1_Baffle1", (5.2, 0.95, 2.8), (t1x + 2.2, t1y + 1.8, t1z + 1.4), m_steel, rot=(0, 0, math.radians(-30)))
    add_box("T1_Baffle2", (4.8, 0.95, 2.8), (t1x - 2.6, t1y - 1.2, t1z + 1.4), m_steel, rot=(0, 0, math.radians(30)))

    # 2 Satellite hex jump pads on thick gusseted copper brackets
    for idx, (ox, oy, oz) in enumerate(((12.5, -15.5, 1.6), (-7.2, -11.0, 3.2))):
        ax_anchor = t1x + (5.2 if idx == 0 else -5.2)
        add_beam_between(f"T1_SatArm_{idx}", (ax_anchor, t1y - 1.0, t1z - 0.5), (ox, oy, oz - 0.5), 0.88, m_copper, segs=6)
        add_beam_between(f"T1_SatStrut_{idx}", (ax_anchor, t1y - 1.0, t1z - 2.6), (ox, oy, oz - 0.9), 0.56, m_copper, segs=6)
        add_frustum(f"T1_SatPad_{idx}", 2.8, 3.1, 1.0, (ox, oy, oz - 0.5), m_basalt_hi, segs=6)
        add_frustum(f"T1_SatGlow_{idx}", 1.7, 1.7, 0.25, (ox, oy, oz + 0.12), m_sand_t1 if idx == 0 else m_slag, segs=6)

    # --- 2. Z-Switchback Narrow Riveted Copper-and-Cyan Girder Dash Rail ---
    r0 = Vector((-3.5, -6.5, 6.4))
    r1 = Vector((-16.5, 6.5, 10.6))
    rv = r1 - r0
    r_yaw = math.atan2(rv.y, rv.x)
    r_pitch = -math.asin(rv.z / rv.length)
    r_mid = (r0 + r1) * 0.5

    # Launch stub gantry landing connecting T1 hex bay smoothly into DashRail start (no floating gap)
    lp_stub = Vector((-1.4, -8.6, 5.2))
    add_box("T1_LaunchLanding", (3.6, 3.0, 0.85), lp_stub, m_basalt_hi, rot=(0.0, 0.0, r_yaw))
    add_box("T1_LaunchTrim", (3.9, 3.3, 0.42), lp_stub + Vector((0.0, 0.0, -0.35)), m_copper, rot=(0.0, 0.0, r_yaw))
    add_box("T1_LaunchGlow", (2.8, 0.95, 0.24), lp_stub + Vector((0.0, 0.0, 0.52)), m_dash, rot=(0.0, 0.0, r_yaw))
    # Sturdy inclined ramp girders from T1 NW deck edge into launch landing and up to r0
    add_beam_between("T1_LaunchRamp", (1.6, -11.4, 0.8), lp_stub + Vector((0.6, -0.6, -0.1)), 0.72, m_copper, segs=6)
    add_beam_between("T1_LaunchLegL", (0.2, -10.8, 0.0), lp_stub + Vector((-0.9, -0.9, -0.3)), 0.42, m_steel, segs=6)
    add_beam_between("T1_LaunchLegR", (1.8, -9.2, 0.0), lp_stub + Vector((0.9, 0.9, -0.3)), 0.42, m_steel, segs=6)
    add_beam_between("T1_LaunchCollar", lp_stub + Vector((-0.6, 0.6, 0.0)), r0, 0.76, m_copper, segs=6)
    add_beam_between("T1_LaunchGlowBridge", lp_stub + Vector((-0.5, 0.5, 0.48)), r0 + Vector((0.0, 0.0, 0.42)), 0.34, m_dash, segs=6)

    # Narrow girder deck + glowing cyan rail + underside truss
    add_box("DashRail_Deck", (rv.length, 2.2, 0.85), r_mid, m_copper, rot=(0.0, r_pitch, r_yaw))
    add_box("DashRail_Cyan", (rv.length - 0.4, 0.95, 0.28), r_mid + Vector((0, 0, 0.52)), m_dash, rot=(0.0, r_pitch, r_yaw))
    add_box("DashRail_SideL", (rv.length, 0.30, 1.15), r_mid + Vector((-0.82, -0.82, 0.12)), m_basalt, rot=(0.0, r_pitch, r_yaw))
    add_box("DashRail_SideR", (rv.length, 0.30, 1.15), r_mid + Vector((0.82, 0.82, 0.12)), m_basalt, rot=(0.0, r_pitch, r_yaw))

    # 3 TRUE diagonal A-frame steel gantry arches + hexagonal dash chevron rings
    for k, frac in enumerate((0.18, 0.50, 0.82)):
        gp = r0.lerp(r1, frac)
        add_a_frame_gantry(f"Gantry_{k}", gp, r_yaw, 8.6, 8.4, m_steel, m_copper)
        add_hex_ring(
            f"DashHexRing_{k}", 2.65, 0.26,
            gp + Vector((0, 0, 2.6)),
            m_dash,
            rot=(0.0, math.pi * 0.5, r_yaw),
        )

    # --- 3. T2 Foundry Leap Staging Deck (Far-Left) ---
    t2x, t2y, t2z = -20.5, 10.5, 11.0
    add_frustum("T2_Deck", 6.8, 6.8, 1.7, (t2x, t2y, t2z - 0.85), m_basalt_hi, segs=6)
    add_frustum("T2_Trim", 7.2, 7.2, 0.5, (t2x, t2y, t2z - 0.15), m_copper, segs=6)
    add_frustum("T2_Sub", 4.6, 6.2, 2.8, (t2x, t2y, t2z - 3.0), m_basalt, segs=6)
    add_frustum("T2_Keel", 1.8, 4.0, 2.6, (t2x, t2y, t2z - 5.6), m_copper, segs=6)

    # Cutaway industrial maze screen walls on T2
    add_box("T2_Screen1", (5.8, 0.9, 3.0), (t2x - 2.6, t2y + 3.4, t2z + 1.5), m_steel, rot=(0, 0, math.radians(24)))
    add_box("T2_Screen2", (0.9, 5.2, 2.8), (t2x - 4.8, t2y - 0.6, t2z + 1.4), m_basalt, rot=(0, 0, math.radians(-18)))
    add_cyl("T2_LeapPad", 2.7, 0.55, (t2x + 0.8, t2y + 0.8, t2z + 0.28), m_leap, segs=6)
    add_hex_ring("T2_LeapTrim", 3.15, 0.28, (t2x + 0.8, t2y + 0.8, t2z + 0.5), m_slag)

    # --- 4. T2 -> T3 Angled Violet-Amber Leap Thruster Column & Rings ---
    recv_pt = Vector((-10.2, 10.6, 21.5))
    lp0 = Vector((t2x + 0.8, t2y + 0.8, t2z + 0.9))
    lp1 = recv_pt + Vector((0.0, 0.0, 0.45))
    lv = lp1 - lp0
    lq = Vector((0, 0, 1)).rotation_difference(lv.normalized())
    add_cyl("LeapThrusterCol", 0.58, lv.length, (lp0 + lp1) * 0.5, m_leap, segs=6, rot=lq.to_euler())
    for k, frac in enumerate((0.20, 0.48, 0.76)):
        rp = lp0.lerp(lp1, frac)
        add_hex_ring(f"LeapRing_{k}", 1.9 + k * 0.35, 0.24, rp, m_leap if k % 2 == 0 else m_slag, rot=lq.to_euler())

    # --- 5. T3 Twin-Stack Turbine Belfry Spires (Upper-Left-Center) ---
    t3x, t3y, t3z = -5.5, 17.0, 21.5
    # Heavy industrial deck connecting both turbine stacks
    add_box("T3_BaseDeck", (16.5, 10.5, 2.2), (t3x, t3y, t3z - 1.1), m_basalt_hi)
    add_box("T3_BaseCopper", (17.2, 11.2, 0.65), (t3x, t3y, t3z - 0.15), m_copper)
    add_box("T3_SubHull", (12.6, 8.2, 2.8), (t3x, t3y, t3z - 3.6), m_basalt)
    add_frustum("T3_SubKeel", 2.2, 5.2, 3.2, (t3x, t3y, t3z - 6.6), m_copper, segs=6)

    # Cantilevered SW receiving balcony + glowing lavender pad/ring where T2->T3 thruster arrives
    add_frustum("T3_RecvBalcony", 3.3, 3.5, 1.0, (recv_pt.x, recv_pt.y, recv_pt.z - 0.5), m_basalt_hi, segs=6)
    add_frustum("T3_RecvTrim", 3.65, 3.65, 0.36, (recv_pt.x, recv_pt.y, recv_pt.z - 0.12), m_copper, segs=6)
    add_beam_between("T3_RecvStrutL", (t3x - 5.2, t3y - 4.0, t3z - 3.2), (recv_pt.x - 0.9, recv_pt.y - 0.4, recv_pt.z - 0.8), 0.46, m_copper, segs=6)
    add_beam_between("T3_RecvStrutR", (t3x - 2.6, t3y - 4.6, t3z - 3.2), (recv_pt.x + 1.1, recv_pt.y - 0.2, recv_pt.z - 0.8), 0.46, m_copper, segs=6)
    add_cyl("T3_LeapRecvPad", 2.15, 0.45, (recv_pt.x, recv_pt.y, recv_pt.z + 0.22), m_leap, segs=6)
    add_hex_ring("T3_LeapRecvRing", 2.55, 0.24, (recv_pt.x, recv_pt.y, recv_pt.z + 0.42), m_slag)

    # Twin tall riveted turbine stacks side-by-side with cooling fins, bands & glowing vent collars
    for side, sx in (("L", -4.6), ("R", 4.6)):
        cx = t3x + sx
        add_frustum(f"T3_Stack_{side}_Bot", 3.5, 3.2, 8.5, (cx, t3y, t3z + 4.25), m_basalt, segs=8)
        add_frustum(f"T3_Stack_{side}_BaseCollar", 3.9, 3.9, 0.55, (cx, t3y, t3z + 0.55), m_copper, segs=8)
        add_frustum(f"T3_Stack_{side}_Band1", 3.85, 3.85, 0.9, (cx, t3y, t3z + 3.2), m_copper, segs=8)
        add_frustum(f"T3_Stack_{side}_Band2", 3.7, 3.7, 0.9, (cx, t3y, t3z + 8.6), m_copper, segs=8)
        # Open glowing turbine intake ring
        add_frustum(f"T3_Stack_{side}_Glow", 2.65, 2.65, 2.2, (cx, t3y, t3z + 10.1), m_leap if side == "L" else m_slag, segs=8)
        # Upper exhaust stack + cooling fins + copper bands + glowing vent collar
        add_frustum(f"T3_Stack_{side}_Top", 2.4, 3.1, 8.0, (cx, t3y, t3z + 15.2), m_steel, segs=8)
        add_frustum(f"T3_Stack_{side}_TopBand1", 2.95, 2.95, 0.55, (cx, t3y, t3z + 13.8), m_copper, segs=8)
        add_frustum(f"T3_Stack_{side}_TopBand2", 3.2, 3.2, 0.55, (cx, t3y, t3z + 16.5), m_copper, segs=8)
        add_frustum(f"T3_Stack_{side}_VentCollar", 2.95, 3.15, 0.85, (cx, t3y, t3z + 18.2), m_dash if side == "L" else m_slag, segs=8)
        for fi in range(4):
            fang = math.pi * 0.25 + fi * math.pi * 0.5
            fx = cx + 2.95 * math.cos(fang)
            fy = t3y + 2.95 * math.sin(fang)
            add_box(f"T3_Stack_{side}_Fin_{fi}", (0.85, 0.26, 4.6), (fx, fy, t3z + 15.2), m_copper, rot=(0.0, 0.0, fang))
        add_frustum(f"T3_Stack_{side}_Crown", 2.9, 2.7, 1.2, (cx, t3y, t3z + 19.6), m_copper, segs=8)
        # Copper lightning rod finial
        add_cyl(f"T3_Rod_{side}", 0.25, 4.4, (cx, t3y, t3z + 22.0), m_copper, segs=6)
        add_frustum(f"T3_Tip_{side}", 0.65, 0.08, 1.3, (cx, t3y, t3z + 24.4), m_slag, segs=6)

    # T3 rear deck detail density: central valve manifold, copper pipe run, raised gantry walkway & riveted edge railings
    add_frustum("T3_ManifoldBase", 1.75, 1.55, 1.1, (t3x, t3y + 3.2, t3z + 0.55), m_steel, segs=8)
    add_frustum("T3_ManifoldCore", 1.15, 1.15, 0.75, (t3x, t3y + 3.2, t3z + 1.35), m_dash, segs=8)
    add_hex_ring("T3_ManifoldWheel", 1.15, 0.16, (t3x, t3y + 3.2, t3z + 1.95), m_copper)
    # Copper pipe run connecting manifold to both stacks
    add_beam_between("T3_PipeL", (t3x - 4.4, t3y + 2.6, t3z + 0.9), (t3x - 0.8, t3y + 3.2, t3z + 0.9), 0.34, m_copper, segs=6)
    add_beam_between("T3_PipeR", (t3x + 4.4, t3y + 2.6, t3z + 0.9), (t3x + 0.8, t3y + 3.2, t3z + 0.9), 0.34, m_copper, segs=6)
    # Raised gantry walkway along rear edge
    add_box("T3_RearGantry", (14.2, 1.35, 0.32), (t3x, t3y + 4.45, t3z + 0.75), m_steel)
    for gx in (-6.2, -3.1, 0.0, 3.1, 6.2):
        add_box(f"T3_GantryPost_{gx:.1f}", (0.36, 0.36, 1.45), (t3x + gx, t3y + 4.95, t3z + 0.72), m_copper)
    add_box("T3_RearRailTop", (13.4, 0.22, 0.22), (t3x, t3y + 4.95, t3z + 1.42), m_steel)
    # Side riveted edge railings (east & front-right corner)
    for gy in (-3.6, 0.0, 3.6):
        add_box(f"T3_EastPost_{gy:.1f}", (0.36, 0.36, 1.25), (t3x + 7.9, t3y + gy, t3z + 0.62), m_copper)
    add_box("T3_EastRailTop", (0.22, 7.6, 0.22), (t3x + 7.9, t3y, t3z + 1.22), m_steel)
    for gx in (1.2, 4.6, 7.8):
        add_box(f"T3_FrontPost_{gx:.1f}", (0.36, 0.36, 1.15), (t3x + gx, t3y - 4.95, t3z + 0.58), m_copper)
    add_box("T3_FrontRailTop", (6.8, 0.22, 0.22), (t3x + 4.5, t3y - 4.95, t3z + 1.12), m_steel)

    # Upper riveted cross-trusses linking twin stacks
    for tz in (t3z + 7.2, t3z + 13.0, t3z + 17.5):
        add_box(f"T3_CrossBeam_{tz:.0f}", (9.4, 2.4, 0.9), (t3x, t3y, tz), m_copper)
    add_beam_between("T3_CrossDiag1", (t3x - 3.8, t3y, t3z + 7.2), (t3x + 3.8, t3y, t3z + 13.0), 0.38, m_steel, segs=6)
    add_beam_between("T3_CrossDiag2", (t3x + 3.8, t3y, t3z + 7.2), (t3x - 3.8, t3y, t3z + 13.0), 0.38, m_steel, segs=6)
    add_beam_between("T3_CrossDiag3", (t3x - 3.6, t3y, t3z + 13.0), (t3x + 3.6, t3y, t3z + 17.5), 0.34, m_copper, segs=6)

    # Blocky Roblox Avatar Scale Proxies (~1.82 BU tall) with contrasting floor marker rings
    m_av_body = make_emissive_mat("AvatarCoralWhite", (255, 250, 246), strength=1.55)
    m_av_accent = make_emissive_mat("AvatarGoldTrim", (252, 202, 68), strength=1.32)
    m_av_marker = make_emissive_mat("AvatarMarker", (255, 236, 174), strength=1.30)
    add_avatar_proxy("Avatar_T1", (t1x - 1.8, t1y - 3.8, t1z), math.radians(40), m_av_body, m_av_accent, m_av_marker)
    add_avatar_proxy("Avatar_T2", (t2x - 1.8, t2y - 2.6, t2z), math.radians(20), m_av_body, m_av_accent, m_av_marker)
    add_avatar_proxy("Avatar_T3", (t3x - 0.6, t3y - 3.8, t3z + 0.2), math.radians(-10), m_av_body, m_av_accent, m_av_marker)

    # Warm sunlit cloud puffs (pulled cleanly inside frame in both hero & top-down views)
    clouds = [
        (20.0, 12.0, 2.0, 2.5),
        (-28.0, 2.0, -2.0, 2.6),
        (10.0, 19.5, 11.0, 2.2),
        (-18.0, 19.0, 16.0, 1.9),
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

    build_option_b()
    n_obj, n_vert, n_face = get_mesh_stats()
    mn, mx = get_cluster_bbox()
    print(f"[OPTION B] objects={n_obj} verts={n_vert} faces={n_face}")
    print(f"[OPTION B] bbox_min=({mn.x:.1f},{mn.y:.1f},{mn.z:.1f}) bbox_max=({mx.x:.1f},{mx.y:.1f},{mx.z:.1f})")

    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    # 1. Hero 3/4 view (shifted left/higher & broadside so T2 hex deck & leap pad are fully visible)
    frame_perspective_tight(cam_obj, Vector((-0.34, -1.04, 0.42)), mn, mx, fill=0.88, lens=42.0)
    hero_png = os.path.join(TMP_DIR, "r2_option_b_hero.png")
    hero_jpg = os.path.join(OUT_DIR, "option_b_hero.jpg")
    bpy.context.scene.render.filepath = hero_png
    bpy.ops.render.render(write_still=True)
    hb, hq = pack_jpeg(hero_png, hero_jpg)
    print(f"[OPTION B] hero -> {hero_jpg} ({hb} B, q={hq})")

    # 2. True Orthographic Top-Down plan view (7 deg tilt so turbine stack bands read clearly)
    setup_sky_gradient(bottom_rgb=(226, 200, 188), mid_rgb=(226, 200, 188), top_rgb=(226, 200, 188), strength=0.96)
    frame_ortho_topdown(cam_obj, mn, mx, fill=0.80, tilt_deg=7.0)
    top_png = os.path.join(TMP_DIR, "r2_option_b_topdown.png")
    top_jpg = os.path.join(OUT_DIR, "option_b_topdown.jpg")
    bpy.context.scene.render.filepath = top_png
    bpy.ops.render.render(write_still=True)
    tb, tq = pack_jpeg(top_png, top_jpg)
    print(f"[OPTION B] topdown -> {top_jpg} ({tb} B, q={tq})")


if __name__ == "__main__":
    main()
