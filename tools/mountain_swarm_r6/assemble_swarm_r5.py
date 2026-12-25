"""
Assembler & Lighting Rig for the 14-Module Carved-Mountain Swarm (Round 5).
Builds mountain_r5.blend by importing every independent building module via build(),
configures the guaranteed vivid cerulean camera-ray sky shader, golden key + cool rear
rim lighting, local colored biome fill lights, Cycles CPU adaptive sampling, and
Compositor FOG_GLOW + Despeckle nodes.

Usage:
  blender --background --python assemble_swarm_r5.py              # builds .blend only
  blender --background mountain_r5.blend --python render_cam.py -- hero|top|rear|closeup
"""
import os
import sys
import math
import bpy
from mathutils import Vector

MODULES_DIR = "/working_dir/c_a2c257f1d10883ea/artifacts/file_generation/ttl=63d/intermediate/mountain_swarm_r5/modules"
SWARM_ROOT = "/working_dir/c_a2c257f1d10883ea/artifacts/file_generation/ttl=63d/intermediate/mountain_swarm_r5"
BLEND_OUT = f"{SWARM_ROOT}/mountain_r5.blend"
RENDER_DIR = f"{SWARM_ROOT}/renders"

if MODULES_DIR not in sys.path:
    sys.path.insert(0, MODULES_DIR)

MODULE_NAMES = [
    "mod_terrain",
    "mod_waterfalls_clouds",
    "mod_cloning_bay",
    "mod_floor_buttons",
    "mod_spiral_gates",
    "mod_clones",
    "mod_amethyst_vault",
    "mod_bio_foundry",
    "mod_wind_armory",
    "mod_obsidian_fortress",
    "mod_volcanic_spire",
    "mod_central_crater",
    "mod_summit_astrolabe",
    "mod_sky_maze",
]

def setup_world_and_lighting():
    scene = bpy.context.scene
    world = bpy.data.worlds.get("SwarmSkyWorld") or bpy.data.worlds.new("SwarmSkyWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    lp = nt.nodes.new("ShaderNodeLightPath")

    # Camera rays: GUARANTEED vivid daylight cerulean sky gradient (independent of camera pitch!)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.00
    cr.elements[0].color = (0.76, 0.89, 1.00, 1.0)
    cr.elements[1].position = 0.36
    cr.elements[1].color = (0.48, 0.77, 0.99, 1.0)
    e2 = cr.elements.new(0.68)
    e2.color = (0.18, 0.54, 0.95, 1.0)
    e3 = cr.elements.new(1.00)
    e3.color = (0.07, 0.33, 0.84, 1.0)

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 1.05

    # Lighting rays: balanced cool-sky ambient bounce so shadows keep depth & richness
    bg_lit = nt.nodes.new("ShaderNodeBackground")
    bg_lit.inputs["Color"].default_value = (0.58, 0.74, 0.95, 1.0)
    bg_lit.inputs["Strength"].default_value = 0.68

    nt.links.new(tc.outputs["Window"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_lit.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    # Lights collection
    col = bpy.data.collections.new("Lighting_Cameras")
    scene.collection.children.link(col)

    def add_sun(name, loc, target, energy, color, angle_deg):
        ldata = bpy.data.lights.new(name=name, type="SUN")
        ldata.energy = energy
        ldata.color = color
        ldata.angle = math.radians(angle_deg)
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        lobj.location = loc
        direction = Vector(target) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        col.objects.link(lobj)

    def add_point(name, loc, energy, color, radius=2.2):
        ldata = bpy.data.lights.new(name=name, type="POINT")
        ldata.energy = energy
        ldata.color = color
        ldata.shadow_soft_size = radius
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        lobj.location = loc
        col.objects.link(lobj)

    # Warm golden upper-left key sun + cool rear rim sun (dimensional 360 rear!)
    add_sun("Sun_Key_Warm", (-48.0, -42.0, 56.0), (0.0, 2.0, 10.0), 4.8, (1.0, 0.90, 0.72), 2.5)
    add_sun("Sun_Rim_RearCool", (28.0, 52.0, 32.0), (0.0, 4.0, 10.0), 2.1, (0.72, 0.88, 1.0), 6.0)

    # Targeted biome accent fill lights
    add_point("Fill_CloningBay_Cyan",   (0.0, -13.0, 3.8),  320, (0.28, 0.88, 1.0), 2.8)
    add_point("Fill_Vault_Purple",      (-19.5, -8.5, 4.8), 260, (0.76, 0.38, 1.0), 2.2)
    add_point("Fill_Vault_Gold",        (-17.0, -8.2, 3.5), 140, (1.0, 0.82, 0.32), 1.6)
    add_point("Fill_BioFoundry_Lime",   (19.0, -8.6, 4.4),  300, (0.38, 1.0, 0.32), 2.4)
    add_point("Fill_Crater_Cyan",       (0.0, 3.5, 11.5),   420, (0.26, 0.88, 1.0), 4.2)
    add_point("Fill_Crater_Amber",      (0.0, 3.5, 17.5),   280, (1.0, 0.82, 0.38), 3.0)
    add_point("Fill_Volcano_Lava",      (18.8, -2.5, 14.2), 450, (1.0, 0.42, 0.12), 2.8)

    # Cameras (Hero framing includes right landing pad, islets, Astrolabe beam & Sky Maze!)
    def add_cam(name, loc, target, lens=30.0):
        cdata = bpy.data.cameras.new(name=name)
        cdata.lens = lens
        cdata.clip_end = 500.0
        cobj = bpy.data.objects.new(name=name, object_data=cdata)
        cobj.location = loc
        direction = Vector(target) - Vector(loc)
        cobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        col.objects.link(cobj)
        return cobj

    hero = add_cam("Cam_Hero",    (3.5, -84.0, 26.5), (2.5, 2.5, 12.2), lens=31.0)
    add_cam("Cam_Top",            (2.0, -16.0, 92.0), (2.0, 1.0, 10.0), lens=30.0)
    add_cam("Cam_Rear",           (-8.0, 74.0, 30.0), (0.0, 2.0, 12.0), lens=31.0)
    add_cam("Cam_Closeup_Bay",    (-2.8, -31.8, 7.6), (-0.8, -13.5, 2.4), lens=38.0)
    scene.camera = hero

def setup_render_and_compositor():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False  # Ubuntu Blender 3.4.1 has no OIDN
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.samples = 56
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "High Contrast"
    scene.view_settings.exposure = -0.35

    # Compositor: subtle Pixar/Roblox neon Fog Glow + gentle Despeckle
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.15
    glare.mix = -0.32
    glare.size = 7
    desp = nt.nodes.new("CompositorNodeDespeckle")
    desp.threshold = 0.55
    desp.threshold_neighbor = 0.55
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], desp.inputs["Image"])
    nt.links.new(desp.outputs["Image"], comp.inputs["Image"])

def main():
    os.makedirs(RENDER_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for mod_name in MODULE_NAMES:
        mod = __import__(mod_name)
        mod.build()
        print(f"[ASSEMBLER] Built {mod_name}")
    setup_world_and_lighting()
    setup_render_and_compositor()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    total_objs = len(bpy.data.objects)
    total_meshes = sum(1 for o in bpy.data.objects if o.type == "MESH")
    total_tris = sum(sum(max(0, len(p.vertices) - 2) for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print(f"[ASSEMBLER] Saved {BLEND_OUT} | collections={len(bpy.data.collections)} | objects={total_objs} | meshes={total_meshes} | tris={total_tris}")

if __name__ == "__main__":
    main()
