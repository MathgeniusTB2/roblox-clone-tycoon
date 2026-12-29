"""Blender: import this file and call configure(bpy.context.scene) last, before each render.
CLI: python3 tools/verify_visual.py cycles|capture|art image1.png [image2.png ...]
Requires Pillow for CLI only. No network access. Never resize an existing preview.
"""
import hashlib
import json
import sys
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def configure(scene):
    import bpy

    r = scene.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
    r.image_settings.file_format = "PNG"
    c = scene.cycles
    c.samples = 192
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.019
    enum_ids = (
        [item.identifier for item in c.bl_rna.properties["denoiser"].enum_items]
        if "denoiser" in c.bl_rna.properties
        else []
    )
    if "OPENIMAGEDENOISE" in enum_ids:
        c.use_denoising = True
        c.denoiser = "OPENIMAGEDENOISE"
        c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        for layer in scene.view_layers:
            if hasattr(layer.cycles, "use_denoising"):
                layer.cycles.use_denoising = True
    else:
        c.use_denoising = False
        for layer in scene.view_layers:
            if hasattr(layer.cycles, "use_denoising"):
                layer.cycles.use_denoising = False
    if record not in bpy.app.handlers.render_write:
        bpy.app.handlers.render_write.append(record)


def record(scene, *unused):
    import bpy

    path = Path(bpy.path.abspath(scene.render.filepath))
    if not path.is_file():
        return
    c = scene.cycles
    data = dict(
        sha256=digest(path),
        samples=c.samples,
        denoiser=c.denoiser if c.use_denoising else "NONE",
        threshold=c.adaptive_threshold if c.use_adaptive_sampling else 0,
    )
    Path(str(path) + ".json").write_text(json.dumps(data))


def measure(mode, path):
    from PIL import Image, ImageStat

    path = Path(path)
    with Image.open(path) as im:
        if im.format != "PNG":
            raise ValueError("Lossless PNG required")
        im.verify()
    with Image.open(path) as im:
        im.load()
        width, height = im.size
        if min(im.size) < 1080 or max(im.size) < 1920:
            raise ValueError("Native 1080p or higher required")
        if ImageStat.Stat(im.convert("L")).stddev[0] < 2:
            raise ValueError("Blank or nearly uniform frame")
        if "A" in im.getbands() and im.getchannel("A").getextrema()[1] == 0:
            raise ValueError("Transparent frame")
        meta = [
            int(v)
            for k, v in im.info.items()
            if k.startswith("cycles.") and k.endswith(".samples")
        ]
    out = dict(
        name=path.name,
        width=width,
        height=height,
        sha256=digest(path),
        mode=mode,
    )
    if mode == "cycles":
        settings = json.loads(Path(str(path) + ".json").read_text())
        if not meta or min(meta) != settings["samples"] or out["sha256"] != settings["sha256"]:
            raise ValueError("Missing or mismatched Cycles metadata")
        if min(meta) < 128 or settings["denoiser"] not in ("OPENIMAGEDENOISE", "NONE") or settings["threshold"] > 0.02:
            raise ValueError("Render again with configure(scene)")
        out.update(settings)
    elif meta or mode not in ("capture", "art"):
        raise ValueError("Use cycles for Blender, capture for native game/UI, art for native 2D artwork")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    print(
        "VISUAL_PREFLIGHT "
        + json.dumps([measure(sys.argv[1], p) for p in sys.argv[2:]], separators=(",", ":"))
    )
