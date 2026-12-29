"""Option B: Solar Citadel — T4 (Grapple) & T5 (Apex / Long Tether) 3D concept massing.

Blender 3.4 & 5.x compatible standalone headless script.
Warm ceramic ivory, brushed gold trim, deep navy structural contrast, and electric cyan
high-contrast grapple anchor cores.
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


def add_cyl(name, loc, r, h, mat, rot=(0.0, 0.0, 0.0), verts=8):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def add_box(name, loc, scale, mat, rot=(0.0, 0.0, 0.0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    if bevel > 0.0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    return obj


def add_torus(name, loc, major_r, minor_r, mat, rot=(0.0, 0.0, 0.0), maj_seg=28, min_seg=10):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=maj_seg, minor_segments=min_seg,
        major_radius=major_r, minor_radius=minor_r,
        location=loc, rotation=rot,
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def add_beam(name, p1, p2, radius, mat, verts=12):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    if diff.length < 1e-4:
        return None
    mid = (v1 + v2) * 0.5
    obj = add_cyl(name, mid, radius, diff.length, mat, verts=verts)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = diff.normalized().to_track_quat("Z", "Y")
    return obj


def add_halo_anchor(prefix, pos, sc, navy, gold, cyan_emit):
    x, y, z = pos
    add_torus(f"{prefix}_NavyHalo", (x, y, z), 2.0 * sc, 0.28 * sc, navy, rot=(math.pi / 2, 0.0, 0.0))
    add_torus(f"{prefix}_GoldRing", (x, y, z), 1.48 * sc, 0.16 * sc, gold, rot=(0.0, 0.0, 0.0))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.88 * sc, location=(x, y, z))
    core = bpy.context.active_object
    core.name = f"{prefix}_Core"
    core.scale = (0.85, 0.85, 1.35)
    core.data.materials.append(cyan_emit)


def build_t4_citadel(ox, mats):
    """T4: Twin-Arch Sunlit Courtyard (22m grapple lane)."""
    ivory, sandstone, gold, navy, cyan_emit, tether_emit = mats
    for side, sx in [("Entry", -11.5), ("Exit", 11.5)]:
        add_cyl(f"T4_{side}Island", (ox + sx, 0.0, 0.0), 7.2, 1.8, ivory, verts=8)
        add_cyl(f"T4_{side}Trim", (ox + sx, 0.0, 0.95), 7.5, 0.35, gold, verts=8)
        add_cyl(f"T4_{side}BaseCone", (ox + sx, 0.0, -2.1), 4.8, 2.4, sandstone, verts=8)
        add_cyl(f"T4_{side}Pad", (ox + sx, 0.0, 1.18), 2.4, 0.18, navy, verts=8)
        add_cyl(f"T4_{side}PadGlow", (ox + sx, 0.0, 1.28), 1.6, 0.12, cyan_emit, verts=8)

    for sx in (-11.5, 11.5):
        add_torus(f"T4_Arch_{sx}", (ox + sx, 0.0, 6.8), 6.2, 0.65, ivory, rot=(math.pi / 2, 0.0, math.pi / 2))
        add_torus(f"T4_ArchGold_{sx}", (ox + sx, 0.0, 6.8), 6.75, 0.18, gold, rot=(math.pi / 2, 0.0, math.pi / 2))

    # Central hovering grapple pylon ring + two side guide anchors physically tethered to arches & center
    add_halo_anchor("T4_MidHalo", (ox, 0.0, 8.8), 1.4, navy, gold, cyan_emit)
    add_beam("T4_TetherL", (ox - 11.5, 0.0, 12.6), (ox, 0.0, 11.0), 0.16, tether_emit)
    add_beam("T4_TetherR", (ox + 11.5, 0.0, 12.6), (ox, 0.0, 11.0), 0.16, tether_emit)

    side_l = (ox - 4.2, -5.2, 5.8)
    side_r = (ox + 4.2, 5.2, 5.8)
    add_halo_anchor("T4_SideHaloL", side_l, 0.78, navy, gold, cyan_emit)
    add_halo_anchor("T4_SideHaloR", side_r, 0.78, navy, gold, cyan_emit)
    add_beam("T4_SideL_Arch", (ox - 11.5, -5.6, 9.6), side_l, 0.14, gold)
    add_beam("T4_SideL_Mid", side_l, (ox, 0.0, 8.8), 0.14, tether_emit)
    add_beam("T4_SideR_Arch", (ox + 11.5, 5.6, 9.6), side_r, 0.14, gold)
    add_beam("T4_SideR_Mid", side_r, (ox, 0.0, 8.8), 0.14, tether_emit)


def build_t5_citadel(ox, mats):
    """T5: Tiered Solar Observatory Drum & Apex Sky-Crown."""
    ivory, sandstone, gold, navy, cyan_emit, tether_emit = mats
    cx = ox + 17.5

    add_cyl("T5_EntryDeck", (ox - 16.5, 0.0, 0.0), 7.6, 2.0, ivory, verts=8)
    add_cyl("T5_EntryRim", (ox - 16.5, 0.0, 1.08), 7.9, 0.35, gold, verts=8)
    add_cyl("T5_EntryPad", (ox - 16.5, 0.0, 1.32), 2.5, 0.18, cyan_emit, verts=8)
    socket_pos = (ox - 11.0, -0.8, 2.4)
    add_cyl("T5_EntrySocketBase", (ox - 11.0, -0.8, 1.55), 0.95, 1.4, navy, verts=8)
    add_cyl("T5_EntrySocketRing", (ox - 11.0, -0.8, 2.25), 1.08, 0.25, gold, verts=8)
    add_cyl("T5_EntrySocketCap", socket_pos, 0.62, 0.28, cyan_emit, verts=8)

    add_cyl("T5_ApexUnder", (cx, 0.0, 3.0), 6.5, 5.0, sandstone, verts=12)
    add_cyl("T5_ApexMid", (cx, 0.0, 6.5), 10.2, 2.2, ivory, verts=12)
    add_cyl("T5_ApexGoldRim", (cx, 0.0, 7.68), 10.6, 0.45, gold, verts=12)
    add_cyl("T5_ApexCrownBase", (cx, 0.0, 8.0), 4.8, 0.35, navy, verts=12)
    add_cyl("T5_ApexCrownGlow", (cx, 0.0, 8.22), 3.1, 0.25, cyan_emit, verts=12)

    for i in range(4):
        ang = math.radians(45 + i * 90)
        bx = cx + math.cos(ang) * 9.0
        by = math.sin(ang) * 9.0
        tx = cx + math.cos(ang) * 7.2
        ty = math.sin(ang) * 7.2
        add_beam(f"T5_Wing_{i}", (bx, by, 7.5), (tx, ty, 28.5), 0.78, ivory, verts=8)
        add_beam(f"T5_WingTrim_{i}", (bx, by, 7.7), (tx, ty, 28.5), 0.26, gold, verts=8)
        nx = cx + math.cos(ang) * 6.0
        ny = math.sin(ang) * 6.0
        add_beam(f"T5_CrownPost_{i}", (nx, ny, 25.0), (tx, ty, 28.5), 0.28, gold, verts=8)

    add_torus("T5_CrownNavy", (cx, 0.0, 25.0), 6.0, 0.36, navy, rot=(0.0, 0.0, 0.0))
    add_torus("T5_CrownOuter", (cx, 0.0, 28.5), 7.2, 0.50, gold, rot=(0.0, 0.0, 0.0))
    add_torus("T5_CrownInner", (cx, 0.0, 32.8), 4.6, 0.34, cyan_emit, rot=(0.0, 0.0, 0.0))
    for i in range(4):
        ang = math.radians(i * 90)
        px = cx + math.cos(ang) * 7.0
        py = math.sin(ang) * 7.0
        ux = cx + math.cos(ang) * 4.6
        uy = math.sin(ang) * 4.6
        add_beam(f"T5_GimbalStrut_{i}", (px, py, 28.6), (ux, uy, 32.8), 0.20, gold, verts=8)

    p1 = (ox - 6.0, -3.2, 9.2)
    p2 = (ox + 1.5, 2.2, 15.6)
    p3 = (ox + 8.5, -1.6, 20.5)
    for name, pos, sc in [("T5_Halo1", p1, 1.25), ("T5_Halo2", p2, 1.65), ("T5_Halo3", p3, 1.45)]:
        add_halo_anchor(name, pos, sc, navy, gold, cyan_emit)

    # Terminate upper tether cleanly on a visible gold collar on the front-left of T5_CrownOuter
    crown_socket = (cx - 5.1, -5.1, 28.5)
    add_cyl("T5_CrownSocket", crown_socket, 0.72, 0.9, navy, verts=8)
    add_beam("T5_Arc01", socket_pos, p1, 0.17, tether_emit)
    add_beam("T5_Arc12", p1, p2, 0.17, tether_emit)
    add_beam("T5_Arc23", p2, p3, 0.18, tether_emit)
    add_beam("T5_Arc3C", p3, crown_socket, 0.20, tether_emit)


def setup_world_and_lights():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("CitadelWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.14, 0.30, 0.58, 1.0)
    bg.inputs["Strength"].default_value = 0.90

    sun_data = bpy.data.lights.new("SunKey", type="SUN")
    sun_data.energy = 4.2
    sun_data.color = (1.0, 0.95, 0.86)
    sun = bpy.data.objects.new("SunKey", sun_data)
    bpy.context.collection.objects.link(sun)
    sun.rotation_euler = (0.78, -0.35, 0.62)

    fill_data = bpy.data.lights.new("SkyFill", type="AREA")
    fill_data.energy = 7200.0
    fill_data.size = 52.0
    fill_data.color = (0.68, 0.84, 1.0)
    fill = bpy.data.objects.new("SkyFill", fill_data)
    bpy.context.collection.objects.link(fill)
    fill.location = (-36.0, -40.0, 38.0)
    d = Vector((0.0, 0.0, 10.0)) - fill.location
    fill.rotation_mode = "QUATERNION"
    fill.rotation_quaternion = d.to_track_quat("-Z", "Y")


def aim_camera(cam, loc, target, lens=28.0):
    cam.location = loc
    cam.data.lens = lens
    d = Vector(target) - cam.location
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = d.to_track_quat("-Z", "Y")


def main():
    clear_scene()
    os.makedirs(OUT_DIR, exist_ok=True)

    mats = (
        make_mat("IvoryCeramic", (0.91, 0.89, 0.84), metallic=0.04, roughness=0.36),
        make_mat("SandstoneTrim", (0.76, 0.69, 0.56), metallic=0.0, roughness=0.66),
        make_mat("RoyalGold", (0.86, 0.64, 0.16), metallic=0.88, roughness=0.25),
        make_mat("DeepNavy", (0.06, 0.10, 0.20), metallic=0.40, roughness=0.34),
        make_mat("CyanCore", (0.0, 0.78, 1.0), emit_color=(0.0, 0.78, 1.0), emit_strength=0.95),
        make_mat("TetherCyan", (0.08, 0.86, 1.0), emit_color=(0.08, 0.86, 1.0), emit_strength=0.95),
    )

    build_t4_citadel(-26.0, mats)
    build_t5_citadel(26.0, mats)

    sea_mat = make_mat("CloudSea", (0.11, 0.21, 0.36), metallic=0.06, roughness=0.82)
    add_box("DatumSea", (0.0, 0.0, -5.5), (340.0, 240.0, 0.5), sea_mat)

    setup_world_and_lights()

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.012
    scene.cycles.sample_clamp_direct = 2.4
    scene.cycles.sample_clamp_indirect = 0.9
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.image_settings.file_format = "PNG"

    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    views = [
        ("option_b_hero.png", (0.0, -94.0, 26.0), (2.0, 0.0, 12.0), 26.0),
        ("option_b_overview.png", (-42.0, -78.0, 58.0), (2.0, 0.0, 9.5), 26.0),
    ]
    for fname, loc, tgt, lens in views:
        aim_camera(cam, loc, tgt, lens)
        scene.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    total_faces = sum(len(o.data.polygons) for o in mesh_objs)
    print(f"OPTION_B OK: objects={len(mesh_objs)} verts={total_verts} faces={total_faces}")


if __name__ == "__main__":
    main()
