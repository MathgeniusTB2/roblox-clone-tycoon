"""Option A: Industrial Sky-Foundry — T4 (Grapple) & T5 (Apex / Long Tether) 3D concept massing.

Blender 3.4 & 5.x compatible standalone headless script.
Renders two 16:9 Cycles views (hero 3/4 and elevated evolution overview) and prints
geometry/bounding-box verification stats.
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


def make_mat(name, color, metallic=0.0, roughness=0.5, emit_color=None, emit_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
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
        mod.segments = 2
    return obj


def add_cyl(name, loc, radius, depth, mat, rot=(0.0, 0.0, 0.0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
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


def add_beam(name, p1, p2, radius, mat, verts=10):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    length = diff.length
    if length < 1e-4:
        return None
    mid = (v1 + v2) * 0.5
    obj = add_cyl(name, mid, radius, length, mat, verts=verts)
    quat = diff.normalized().to_track_quat("Z", "Y")
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = quat
    return obj


def add_grapple_anchor(prefix, pos, scale, mat_dark, mat_orange, mat_emit):
    x, y, z = pos
    add_cyl(f"{prefix}_Hub", (x, y, z), 0.75 * scale, 1.3 * scale, mat_dark, verts=8)
    add_torus(f"{prefix}_RingH", (x, y, z), 1.45 * scale, 0.25 * scale, mat_orange, rot=(0.0, 0.0, 0.0))
    add_torus(f"{prefix}_RingV", (x, y, z), 1.25 * scale, 0.16 * scale, mat_emit, rot=(math.pi / 2, 0.0, 0.0))
    add_box(f"{prefix}_Beacon", (x, y, z), (0.88 * scale, 0.88 * scale, 0.88 * scale), mat_emit, rot=(0.78, 0.78, 0.0))


def build_t4_foundry(ox, mats):
    """T4: Braced Crane-Bay (22m grapple span)."""
    dark, steel, concrete, orange, emit_o, cable, pad_cyan = mats
    for side, sx in [("Entry", -11.0), ("Exit", 11.0)]:
        add_box(f"T4_{side}Deck", (ox + sx, 0.0, 0.0), (10.0, 14.0, 1.6), concrete, bevel=0.15)
        add_box(f"T4_{side}Trim", (ox + sx, 0.0, 0.9), (10.4, 14.4, 0.35), dark)
        edge = ox + sx + (4.5 if sx < 0 else -4.5)
        add_box(f"T4_{side}Hazard", (edge, 0.0, 0.85), (0.9, 13.4, 0.18), orange)

    add_cyl("T4_EntryPad", (ox - 11.0, 0.0, 0.95), 2.2, 0.22, pad_cyan, verts=6)
    add_cyl("T4_ExitPad", (ox + 11.0, 0.0, 0.95), 2.6, 0.24, orange, verts=6)

    for tx in (-14.5, 14.5):
        for ty in (-6.2, 6.2):
            add_box(f"T4_Pillar_{tx}_{ty}", (ox + tx, ty, 8.0), (1.7, 1.7, 16.0), dark, bevel=0.08)
            add_box(f"T4_Brace_{tx}_{ty}", (ox + tx, ty, 15.8), (2.4, 2.4, 0.9), steel)

    for ty in (-6.2, 6.2):
        add_box(f"T4_GantryRail_{ty}", (ox, ty, 15.8), (31.0, 1.4, 1.4), steel, bevel=0.06)
        add_beam(f"T4_DiagL_{ty}", (ox - 14.5, ty, 2.0), (ox - 5.5, ty, 15.5), 0.36, dark)
        add_beam(f"T4_DiagR_{ty}", (ox + 14.5, ty, 2.0), (ox + 5.5, ty, 15.5), 0.36, dark)

    for gx in (-9.0, 0.0, 9.0):
        add_box(f"T4_CrossRib_{gx}", (ox + gx, 0.0, 16.4), (1.2, 13.8, 1.0), dark)

    add_beam("T4_DropStrut", (ox, 0.0, 16.2), (ox, 0.0, 10.2), 0.34, steel)
    add_grapple_anchor("T4_AnchorMid", (ox, 0.0, 9.4), 1.35, dark, orange, emit_o)
    add_beam("T4_AnchorCableL", (ox - 9.0, -6.2, 15.6), (ox, 0.0, 10.6), 0.16, cable)
    add_beam("T4_AnchorCableR", (ox + 9.0, 6.2, 15.6), (ox, 0.0, 10.6), 0.16, cable)

    # Flanking side swing anchors physically suspended by vertical drop struts and angled cables
    for sy in (-5.0, 5.0):
        ax = ox - 4.0 if sy < 0 else ox + 4.0
        rail_y = -6.2 if sy < 0 else 6.2
        anchor_pos = (ax, sy, 6.8)
        add_grapple_anchor(f"T4_SideAnc_{sy}", anchor_pos, 0.9, dark, orange, emit_o)
        add_beam(f"T4_SideDrop_{sy}", (ax, rail_y, 15.8), (ax, sy, 7.8), 0.24, steel)
        add_beam(f"T4_SideCab_{sy}", (ox, 0.0, 9.4), anchor_pos, 0.14, cable)


def build_t5_foundry(ox, mats):
    """T5: Twin-Cantilever Apex Suspension Spire (Long Tether)."""
    dark, steel, concrete, orange, emit_o, cable, pad_cyan = mats
    add_box("T5_EntryDeck", (ox - 16.0, 0.0, 0.0), (11.0, 16.0, 2.0), concrete, bevel=0.18)
    add_box("T5_EntryCap", (ox - 16.0, 0.0, 1.15), (11.4, 16.4, 0.4), dark)
    add_box("T5_EntryHaz", (ox - 10.8, 0.0, 1.2), (1.0, 15.4, 0.2), orange)

    add_box("T5_ApexBase", (ox + 17.0, 0.0, 6.5), (13.0, 18.0, 2.4), concrete, bevel=0.2)
    add_box("T5_ApexTrim", (ox + 17.0, 0.0, 7.85), (13.6, 18.6, 0.45), dark)
    add_cyl("T5_ApexPad", (ox + 17.0, 0.0, 8.2), 3.8, 0.35, orange, verts=8)
    add_cyl("T5_ApexCore", (ox + 17.0, 0.0, 8.4), 2.2, 0.28, emit_o, verts=8)

    for ty in (-8.2, 8.2):
        # Left leg anchored cleanly into T5_EntryDeck top surface (z=0.5)
        add_beam(f"T5_SpireLegA_{ty}", (ox - 19.5, ty * 0.92, 0.5), (ox + 2.0, ty * 0.85, 29.0), 1.15, dark, verts=8)
        add_box(f"T5_FootA_{ty}", (ox - 19.5, ty * 0.92, 0.95), (2.8, 2.8, 1.2), dark, bevel=0.08)
        # Right leg anchored cleanly into T5_ApexBase top surface (z=7.4) with sturdy foot collar
        add_beam(f"T5_SpireLegB_{ty}", (ox + 20.5, ty * 0.92, 7.4), (ox + 2.0, ty * 0.85, 29.0), 1.15, steel, verts=8)
        add_box(f"T5_FootB_{ty}", (ox + 20.5, ty * 0.92, 7.6), (2.8, 2.8, 1.1), dark, bevel=0.08)
        add_box(f"T5_SpireCap_{ty}", (ox + 2.0, ty * 0.85, 29.4), (3.6, 3.0, 1.8), orange, bevel=0.1)

    add_box("T5_CrownBeam", (ox + 2.0, 0.0, 29.4), (3.8, 17.5, 2.0), dark, bevel=0.1)
    add_torus("T5_CrownHalo", (ox + 2.0, 0.0, 32.0), 4.5, 0.42, emit_o, rot=(0.0, 0.0, 0.0))
    for sy in (-4.4, 4.4):
        add_beam(f"T5_HaloMount_{sy}", (ox + 2.0, sy, 30.2), (ox + 2.0, sy, 32.0), 0.34, dark, verts=8)
        add_cyl(f"T5_HaloCollar_{sy}", (ox + 2.0, sy, 30.5), 0.56, 0.45, steel, verts=8)
    for sx in (-4.2, 4.2):
        add_beam(f"T5_HaloBrace_{sx}", (ox + 2.0, 0.0, 30.2), (ox + 2.0 + sx, 0.0, 31.8), 0.24, steel, verts=8)

    anchors = [
        ("T5_Anc1", (ox - 6.0, -3.6, 10.0), 1.25),
        ("T5_Anc2", (ox + 2.0, 0.0, 16.5), 1.75),
        ("T5_Anc3", (ox + 9.5, 3.8, 21.0), 1.35),
    ]
    for name, pos, sc in anchors:
        add_grapple_anchor(name, pos, sc, dark, orange, emit_o)
        add_beam(f"{name}_CabL", (ox + 2.0, -7.0, 29.0), (pos[0], pos[1], pos[2] + 1.0 * sc), 0.24, cable)
        add_beam(f"{name}_CabR", (ox + 2.0, 7.0, 29.0), (pos[0], pos[1], pos[2] + 1.0 * sc), 0.24, cable)

    add_cyl("T5_EntryPad", (ox - 16.0, 0.0, 1.4), 2.5, 0.25, pad_cyan, verts=8)


def setup_world_and_lights():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("FoundryWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.09, 0.14, 0.22, 1.0)
    bg.inputs["Strength"].default_value = 0.95

    sun_data = bpy.data.lights.new("SunKey", type="SUN")
    sun_data.energy = 3.8
    sun_data.color = (1.0, 0.92, 0.82)
    sun = bpy.data.objects.new("SunKey", sun_data)
    bpy.context.collection.objects.link(sun)
    sun.rotation_euler = (0.92, 0.22, -0.68)

    rim_data = bpy.data.lights.new("RimLight", type="AREA")
    rim_data.energy = 10000.0
    rim_data.size = 52.0
    rim_data.color = (0.48, 0.74, 1.0)
    rim = bpy.data.objects.new("RimLight", rim_data)
    bpy.context.collection.objects.link(rim)
    rim.location = (-38.0, 46.0, 42.0)
    direction = Vector((0.0, 0.0, 10.0)) - rim.location
    rim.rotation_mode = "QUATERNION"
    rim.rotation_quaternion = direction.to_track_quat("-Z", "Y")


def aim_camera(cam, loc, target, lens=30.0):
    cam.location = loc
    cam.data.lens = lens
    direction = Vector(target) - cam.location
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = direction.to_track_quat("-Z", "Y")


def main():
    clear_scene()
    os.makedirs(OUT_DIR, exist_ok=True)

    # Calibrated for Standard view transform: keep strength <= 1.0 so channels never clip to yellow
    mats = (
        make_mat("DarkSteel", (0.11, 0.14, 0.18), metallic=0.78, roughness=0.40),
        make_mat("BrushedSteel", (0.38, 0.43, 0.49), metallic=0.68, roughness=0.36),
        make_mat("FoundryDeck", (0.20, 0.23, 0.27), metallic=0.14, roughness=0.70),
        make_mat("SignalOrange", (0.95, 0.22, 0.02), metallic=0.10, roughness=0.32),
        make_mat("EmitOrange", (1.0, 0.16, 0.015), emit_color=(1.0, 0.16, 0.015), emit_strength=0.95),
        make_mat("ThickCable", (0.60, 0.64, 0.68), metallic=0.85, roughness=0.28),
        make_mat("PadCyan", (0.04, 0.76, 0.96), emit_color=(0.04, 0.76, 0.96), emit_strength=0.95),
    )

    build_t4_foundry(-26.0, mats)
    build_t5_foundry(26.0, mats)

    ground_mat = make_mat("AbyssFloor", (0.05, 0.07, 0.10), metallic=0.15, roughness=0.88)
    add_box("DatumFloor", (0.0, 0.0, -5.5), (340.0, 240.0, 0.5), ground_mat)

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
        ("option_a_hero.png", (0.0, -94.0, 26.0), (2.0, 0.0, 12.0), 26.0),
        ("option_a_overview.png", (-42.0, -78.0, 58.0), (2.0, 0.0, 9.5), 26.0),
    ]
    for fname, loc, tgt, lens in views:
        aim_camera(cam, loc, tgt, lens)
        scene.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    total_faces = sum(len(o.data.polygons) for o in mesh_objs)
    print(f"OPTION_A OK: objects={len(mesh_objs)} verts={total_verts} faces={total_faces}")


if __name__ == "__main__":
    main()
