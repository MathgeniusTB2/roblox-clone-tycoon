import sys, os, bpy
cam_key = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "hero"
RENDER_DIR = "/working_dir/c_a2c257f1d10883ea/artifacts/file_generation/ttl=63d/intermediate/mountain_swarm_r5/renders_r6"
os.makedirs(RENDER_DIR, exist_ok=True)
MAP = {
    "hero":    ("Cam_Hero",        "render_hero.png",                56),
    "top":     ("Cam_Top",         "render_top.png",                 36),
    "rear":    ("Cam_Rear",        "render_rear.png",                36),
    "closeup": ("Cam_Closeup_Bay", "render_closeup_bay_buttons.png", 56),
}
cam_name, out_file, samples = MAP[cam_key]
scene = bpy.context.scene
scene.camera = bpy.data.objects[cam_name]
scene.cycles.samples = samples
scene.cycles.use_denoising = False
scene.render.filepath = os.path.join(RENDER_DIR, out_file)
bpy.ops.render.render(write_still=True)
print(f"[RENDER-R6] Done {out_file} ({samples} samples)")
