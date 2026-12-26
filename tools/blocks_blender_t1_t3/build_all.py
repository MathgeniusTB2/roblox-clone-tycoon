"""Build all 3 Round 7 modular kits, generate PBR textures, export 27 GLBs, render 12 RGBA frames, composite sky JPEGs, and write exact binary-verified manifest.json."""

import json
import os
import sys
import time
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

BASE_DIR = "/working_dir/c_1db8d120e5f93922/blocks_t1_t3_r7"
TEX_DIR = os.path.join(BASE_DIR, "textures")
MESH_DIR = os.path.join(BASE_DIR, "assets", "block_meshes_t1_t3")
RENDER_DIR = os.path.join(BASE_DIR, "renders")
RAW_RGBA_DIR = os.path.join(BASE_DIR, "renders", "_raw_rgba")

from pbr_textures import generate_all_textures, composite_sky_and_save_jpg
from kit_common import (
    reset_scene,
    build_avatar_proxy,
    setup_transparent_cycles,
    add_three_point_lighting,
    frame_camera_to_objects,
    aim_camera,
    export_piece_glb,
    inspect_glb_stats,
)
import theme_a_clockwork
import theme_b_skyforge
import theme_c_pagoda


def _render_view(scene, out_png: str, samples: int):
    scene.cycles.samples = int(samples)
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)


def main():
    t0 = time.time()
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(MESH_DIR, exist_ok=True)
    os.makedirs(RENDER_DIR, exist_ok=True)
    os.makedirs(RAW_RGBA_DIR, exist_ok=True)

    print("[TEX] Generating Round 7 procedural PBR textures...")
    textures = generate_all_textures(TEX_DIR, size=512)
    print(f"[TEX] Generated {len(textures)} texture sets in {TEX_DIR}")

    base_samples = int(os.environ.get("BLENDER_SAMPLES", "36"))
    topdown_samples = int(os.environ.get("BLENDER_TOPDOWN_SAMPLES", "48"))
    closeup_samples = int(os.environ.get("BLENDER_CLOSEUP_SAMPLES", "56"))
    theme_modules = [theme_a_clockwork, theme_b_skyforge, theme_c_pagoda]

    manifest_path = os.path.join(MESH_DIR, "manifest.json")
    manifest = {
        "kit_version": "r7",
        "blender_version": bpy.app.version_string,
        "resolution": [1280, 720],
        "samples": base_samples,
        "topdown_samples": topdown_samples,
        "closeup_samples": closeup_samples,
        "sample_clamp_direct": 2.4,
        "sample_clamp_indirect": 1.0,
        "scale": "1 BU = ~3 Roblox studs",
        "themes": {},
    }

    for mod in theme_modules:
        ts = time.time()
        scene = reset_scene()
        info = mod.build_theme(textures)
        tname = info["theme"]
        pieces = info["pieces"]
        theme_mesh_dir = os.path.join(MESH_DIR, tname)
        os.makedirs(theme_mesh_dir, exist_ok=True)

        # Export all 9 modular pieces (NO avatar proxies included)
        piece_meta = {}
        total_tris = 0
        for pname, obj in pieces.items():
            glb_path = os.path.join(theme_mesh_dir, f"{pname}.glb")
            stat = export_piece_glb(obj, glb_path)
            # Re-read exact stats from GLB on disk for 100% manifest parity
            stat_disk = inspect_glb_stats(glb_path)
            piece_meta[pname] = stat_disk
            total_tris += stat_disk["triangles"]
            print(f"[EXPORT] {tname}/{pname}.glb  tris={stat_disk['triangles']}  bytes={stat_disk['bytes']}  img={stat_disk['embedded_images']}")

        # Add 3 high-contrast blocky avatar scale proxies for renders ONLY
        proxy_objs = []
        for av_name, loc, yaw in info["avatars"]:
            proxy_objs.append(build_avatar_proxy(av_name, loc, yaw))

        all_render_objs = list(pieces.values()) + proxy_objs

        # Transparent Cycles CPU setup (NO OIDN, tightened clamp 2.4 / 1.0)
        setup_transparent_cycles(scene, width=1280, height=720, samples=base_samples)
        add_three_point_lighting(scene, **info["lighting"])

        cam_data = bpy.data.cameras.new("RenderCam")
        cam_obj = bpy.data.objects.new("RenderCam", cam_data)
        scene.collection.objects.link(cam_obj)
        scene.camera = cam_obj

        # 1. Hero 3/4 view (avatars visible, tighter ~80-84% framing with margin)
        for po in proxy_objs:
            po.hide_render = False
        frame_camera_to_objects(cam_obj, all_render_objs, (0.78, -1.00, 0.44),
                                fill_v=0.80, fill_h=0.84, lens_mm=38.0)
        _render_view(scene, os.path.join(RAW_RGBA_DIR, f"{tname}_hero.png"), base_samples)

        # 2. Opposite rear 3/4 view (avatars visible, tighter ~80-84% framing with margin)
        frame_camera_to_objects(cam_obj, all_render_objs, (-0.72, 1.00, 0.44),
                                fill_v=0.80, fill_h=0.84, lens_mm=38.0)
        _render_view(scene, os.path.join(RAW_RGBA_DIR, f"{tname}_opposite.png"), base_samples)

        # 3. Close-up detail shot (HIDE proxy avatars so zero cropped photobombing!)
        for po in proxy_objs:
            po.hide_render = True
        cl_loc, cl_tgt, cl_lens = info["closeup_cam"]
        aim_camera(cam_obj, cl_loc, cl_tgt, lens_mm=cl_lens)
        _render_view(scene, os.path.join(RAW_RGBA_DIR, f"{tname}_closeup.png"), closeup_samples)

        # 4. Top-down architectural plan view (avatars visible, higher samples for smooth tile shadows)
        for po in proxy_objs:
            po.hide_render = False
        td_loc, td_tgt, td_lens = info["topdown_cam"]
        aim_camera(cam_obj, td_loc, td_tgt, lens_mm=td_lens)
        _render_view(scene, os.path.join(RAW_RGBA_DIR, f"{tname}_topdown.png"), topdown_samples)

        # Composite RGBA frames over smooth dithered sky gradient -> progressive JPEGs
        hor = tuple(info["sky_horizon"])
        zen = tuple(info["sky_zenith"])
        for view_idx, view in enumerate(("hero", "opposite", "closeup", "topdown")):
            in_png = os.path.join(RAW_RGBA_DIR, f"{tname}_{view}.png")
            out_jpg = os.path.join(RENDER_DIR, f"{tname}_{view}.jpg")
            composite_sky_and_save_jpg(in_png, out_jpg, hor, zen, seed=100 + view_idx, quality=94)

        elapsed = round(time.time() - ts, 2)
        manifest["themes"][tname] = {
            "pieces": piece_meta,
            "total_triangles": total_tris,
            "sky_horizon": list(hor),
            "sky_zenith": list(zen),
            "renders": [
                f"{tname}_hero.jpg",
                f"{tname}_opposite.jpg",
                f"{tname}_closeup.jpg",
                f"{tname}_topdown.jpg",
            ],
            "build_render_seconds": elapsed,
        }
        print(f"[THEME DONE] {tname}  total_tris={total_tris}  time={elapsed}s")

    manifest["total_seconds"] = round(time.time() - t0, 2)
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[ALL DONE] manifest={manifest_path}  total_time={manifest['total_seconds']}s")


if __name__ == "__main__":
    main()
