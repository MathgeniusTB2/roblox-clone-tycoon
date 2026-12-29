"""Option C: Obsidian Monolith — T4 (Grapple) & T5 (Apex / Long Tether) 3D concept massing.

Blender 3.4 & 5.x compatible standalone headless script.
Angular volcanic basalt monoliths, neon lime grapple anchors, and electric magenta
T5 Apex energy conduits for maximal silhouette drama at dusk.
"""
import math
import os

import bpy
from mathutils import Vector

OUT_DIR = os.environ.get("CONCEPT_OUT_DIR", os.path.dirname(os.path.abspath(__file__)))
SAMPLES = int(os.environ.get("CONCEPT_SAMPLES", "64"))
RES_X = int(os.environ.get("CONCEPT_RES_X", "960"))
RES_Y = int(os.environ.get("CONCEPT_RES_Y", "540"))


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, metallic=0.0, roughness=0.45, emit_color=None, emit_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emit_color is not None and emit_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emit_color, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit_strength
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = (*emit_color, 1.0)
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def add_box(name, loc, scale, mat, rot=(0.0, 0.0, 0.0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    if bevel > 0.0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 1
    return obj


def add_cone(name, loc, r1, r2, h, mat, rot=(0.0, 0.0, 0.0), verts=4):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def add_beam(name, p1, p2, radius, mat, verts=6):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    if diff.length < 1e-4:
        return None
    mid = (v1 + v2) * 0.5
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=diff.length, location=mid)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = diff.normalized().to_track_quat("Z", "Y")
    return obj


def add_square_frame(prefix, center, half_size, thickness, mat):
    """Axis-aligned closed square beam frame with overlapped corners (zero gaps)."""
    cx, cy, cz = center
    span = half_size * 2.0 + thickness
    add_box(f"{prefix}_N", (cx, cy + half_size, cz), (span, thickness, thickness), mat)
    add_box(f"{prefix}_S", (cx, cy - half_size, cz), (span, thickness, thickness), mat)
    add_box(f"{prefix}_E", (cx + half_size, cy, cz), (thickness, span, thickness), mat)
    add_box(f"{prefix}_W", (cx - half_size, cy, cz), (thickness, span, thickness), mat)


def add_diamond_frame_vertical(prefix, center, radius, thickness, mat):
    """Closed vertical diamond frame (XZ plane) using 4 solid overlapping beams."""
    cx, cy, cz = center
    pts = [
        (cx, cy, cz + radius),
        (cx + radius, cy, cz),
        (cx, cy, cz - radius),
        (cx - radius, cy, cz),
    ]
    for i in range(4):
        add_beam(f"{prefix}_S{i}", pts[i], pts[(i + 1) % 4], thickness, mat, verts=4)


def add_prism_anchor(prefix, pos, sc, obsidian, lime_emit, magenta_emit=None):
    x, y, z = pos
    add_diamond_frame_vertical(f"{prefix}_Frame", (x, y, z), 2.1 * sc, 0.24 * sc, obsidian)
    add_box(f"{prefix}_Core", (x, y, z), (1.25 * sc, 1.25 * sc, 1.25 * sc), lime_emit, rot=(0.785, 0.615, 0.0))
    if magenta_emit is not None:
        # Coplanar outer diamond frame with corner pins — zero interpenetration with inner frame
        outer_r = 2.72 * sc
        inner_r = 2.1 * sc
        add_diamond_frame_vertical(f"{prefix}_Accent", (x, y, z), outer_r, 0.19 * sc, magenta_emit)
        for dx, dz in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            add_beam(
                f"{prefix}_Pin_{dx}_{dz}",
                (x + dx * inner_r, y, z + dz * inner_r),
                (x + dx * outer_r, y, z + dz * outer_r),
                0.13 * sc,
                obsidian,
                verts=4,
            )


def build_t4_monolith(ox, mats):
    """T4: Split-Chasm Basalt Gate (22m grapple gap)."""
    obsidian, slate, lime_emit, magenta_emit, edge_light = mats
    for side, sx in [("Entry", -11.5), ("Exit", 11.5)]:
        add_box(f"T4_{side}Slab", (ox + sx, 0.0, 0.0), (10.5, 13.0, 2.2), obsidian, bevel=0.1)
        add_box(f"T4_{side}Top", (ox + sx, 0.0, 1.2), (9.8, 12.2, 0.3), slate)
        add_box(f"T4_{side}Edge", (ox + sx + (4.7 if sx < 0 else -4.7), 0.0, 1.38), (0.45, 11.8, 0.15), lime_emit)

    for sx, tilt in [(-15.0, -0.18), (15.0, 0.18)]:
        for ty in (-6.8, 6.8):
            add_cone(f"T4_Obelisk_{sx}_{ty}", (ox + sx, ty, 7.2), 2.1, 0.75, 14.5, obsidian, rot=(0.0, tilt, 0.785), verts=4)
            add_beam(f"T4_Vein_{sx}_{ty}", (ox + sx, ty * 0.92, 1.5), (ox + sx + tilt * 5.0, ty * 0.92, 13.5), 0.16, lime_emit)

    mid_pos = (ox, 0.0, 8.8)
    low_pos = (ox - 4.0, -4.5, 5.8)
    add_prism_anchor("T4_AncMid", mid_pos, 1.35, obsidian, lime_emit)
    add_prism_anchor("T4_AncLow", low_pos, 0.85, obsidian, lime_emit)
    add_beam("T4_BeamA", (ox - 12.8, 0.0, 1.6), mid_pos, 0.14, edge_light)
    add_beam("T4_BeamB", mid_pos, (ox + 12.8, 0.0, 1.6), 0.14, edge_light)
    # Physical tethers securing T4_AncLow to entry slab edge and main center anchor
    add_beam("T4_LowTethA", (ox - 6.8, -4.5, 1.4), low_pos, 0.13, edge_light)
    add_beam("T4_LowTethB", low_pos, mid_pos, 0.13, edge_light)


def build_t5_monolith(ox, mats):
    """T5: Inverted-Pyramid Apex Core & Angled Conduit Obelisks."""
    obsidian, slate, lime_emit, magenta_emit, edge_light = mats
    cx = ox + 17.0

    # Entry stepped slab with unmistakable elevated anchor socket planted inside the slab
    add_box("T5_EntrySlab", (ox - 16.5, 0.0, 0.0), (11.0, 15.0, 2.2), obsidian, bevel=0.12)
    add_box("T5_EntryTop", (ox - 16.5, 0.0, 1.15), (10.4, 14.2, 0.28), slate)
    add_box("T5_EntryPad", (ox - 16.5, 0.0, 1.38), (4.6, 4.6, 0.25), lime_emit, rot=(0.0, 0.0, 0.785))
    socket_pos = (ox - 12.2, -1.2, 2.45)
    add_box("T5_EntrySocketBase", (ox - 12.2, -1.2, 1.65), (1.8, 1.8, 1.3), slate)
    add_box("T5_EntrySocketCap", socket_pos, (1.15, 1.15, 0.42), lime_emit)

    # Dramatic floating inverted pyramid Apex platform
    add_cone("T5_ApexInvPyr", (cx, 0.0, 4.8), 1.5, 11.5, 9.2, obsidian, rot=(0.0, 0.0, 0.785), verts=4)
    add_box("T5_ApexDeck", (cx, 0.0, 9.6), (16.2, 16.2, 0.9), slate, bevel=0.1)
    add_box("T5_ApexPad", (cx, 0.0, 10.22), (5.8, 5.8, 0.28), magenta_emit, rot=(0.0, 0.0, 0.785))

    top_r = 6.0
    bot_r = 11.2
    for i in range(4):
        ang = math.radians(45 + i * 90)
        bx = cx + math.cos(ang) * bot_r
        by = math.sin(ang) * bot_r
        tx = cx + math.cos(ang) * top_r
        ty = math.sin(ang) * top_r
        add_beam(f"T5_Obelisk_{i}", (bx, by, 7.5), (tx, ty, 30.0), 1.25, obsidian, verts=4)
        add_beam(f"T5_Conduit_{i}", (bx * 0.99 + cx * 0.01, by * 0.94, 8.2), (tx, ty * 0.92, 29.0), 0.24, magenta_emit, verts=4)

    top_half = top_r * math.cos(math.pi / 4)
    add_square_frame("T5_ApexHaloM", (cx, 0.0, 29.6), top_half, 0.85, magenta_emit)

    low_z = 25.5
    frac = (low_z - 7.5) / (30.0 - 7.5)
    ob_r_at_low = bot_r + (top_r - bot_r) * frac
    low_half = ob_r_at_low * math.cos(math.pi / 4)
    add_square_frame("T5_ApexHaloL", (cx, 0.0, low_z), low_half, 0.56, lime_emit)
    for i in range(4):
        ang = math.radians(45 + i * 90)
        ox_p = cx + math.cos(ang) * ob_r_at_low
        oy_p = math.sin(ang) * ob_r_at_low
        add_box(f"T5_HaloBracket_{i}", (ox_p, oy_p, low_z), (1.35, 1.35, 1.1), obsidian)

    p1 = (ox - 6.0, -3.5, 9.6)
    p2 = (ox + 1.5, 2.5, 16.2)
    p3 = (ox + 8.8, -1.8, 21.8)
    for name, pos, sc, dual in [
        ("T5_Prism1", p1, 1.20, False),
        ("T5_Prism2", p2, 1.55, True),
        ("T5_Prism3", p3, 1.30, True),
    ]:
        add_prism_anchor(name, pos, sc, obsidian, lime_emit, magenta_emit if dual else None)

    add_beam("T5_Teth01", socket_pos, p1, 0.16, lime_emit)
    add_beam("T5_Teth12", p1, p2, 0.18, lime_emit)
    add_beam("T5_Teth23", p2, p3, 0.20, magenta_emit)
    add_beam("T5_Teth3A", p3, (cx - top_half, -top_half, 29.6), 0.22, magenta_emit)


def setup_world_and_lights():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("MonolithWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.09, 0.08, 0.16, 1.0)
    bg.inputs["Strength"].default_value = 0.90

    key_data = bpy.data.lights.new("DuskKey", type="SUN")
    key_data.energy = 3.6
    key_data.color = (0.98, 0.88, 0.96)
    key = bpy.data.objects.new("DuskKey", key_data)
    bpy.context.collection.objects.link(key)
    key.rotation_euler = (0.95, 0.30, -0.58)

    rim_data = bpy.data.lights.new("RimLime", type="AREA")
    rim_data.energy = 6200.0
    rim_data.size = 52.0
    rim_data.color = (0.58, 0.94, 0.86)
    rim = bpy.data.objects.new("RimLime", rim_data)
    bpy.context.collection.objects.link(rim)
    rim.location = (-36.0, 44.0, 40.0)
    d = Vector((0.0, 0.0, 10.0)) - rim.location
    rim.rotation_mode = "QUATERNION"
    rim.rotation_quaternion = d.to_track_quat("-Z", "Y")


def aim_camera(cam, loc, target, lens=28.0):
    cam.location = loc
    cam.data.lens = lens
    d = Vector(target) - cam.location
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = d.to_track_quat("-Z", "Y")


def main():
    clear_scene()
    os.makedirs(OUT_DIR, exist_ok=True)

    # Calibrated for Standard view transform: keep strength <= 1.0 so lime stays vivid green-lime and magenta stays electric magenta
    mats = (
        make_mat("Obsidian", (0.08, 0.09, 0.12), metallic=0.42, roughness=0.38),
        make_mat("BasaltSlate", (0.18, 0.20, 0.26), metallic=0.20, roughness=0.54),
        make_mat("NeonLime", (0.20, 1.0, 0.02), emit_color=(0.20, 1.0, 0.02), emit_strength=0.95),
        make_mat("NeonMagenta", (1.0, 0.04, 0.32), emit_color=(1.0, 0.04, 0.32), emit_strength=0.95),
        make_mat("EdgeLime", (0.18, 0.92, 0.03), emit_color=(0.18, 0.92, 0.03), emit_strength=0.90),
    )

    build_t4_monolith(-26.0, mats)
    build_t5_monolith(26.0, mats)

    chasm_mat = make_mat("VolcanicChasm", (0.04, 0.04, 0.07), metallic=0.10, roughness=0.90)
    add_box("DatumChasm", (0.0, 0.0, -5.5), (340.0, 240.0, 0.5), chasm_mat)

    setup_world_and_lights()

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.012
    scene.cycles.sample_clamp_direct = 2.4
    scene.cycles.sample_clamp_indirect = 0.8
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.image_settings.file_format = "PNG"

    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    views = [
        ("option_c_hero.png", (0.0, -94.0, 26.0), (2.0, 0.0, 12.0), 26.0),
        ("option_c_overview.png", (-42.0, -78.0, 58.0), (2.0, 0.0, 9.5), 26.0),
    ]
    for fname, loc, tgt, lens in views:
        aim_camera(cam, loc, tgt, lens)
        scene.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    total_faces = sum(len(o.data.polygons) for o in mesh_objs)
    print(f"OPTION_C OK: objects={len(mesh_objs)} verts={total_verts} faces={total_faces}")


if __name__ == "__main__":
    main()
