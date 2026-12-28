#!/usr/bin/env python3
"""Source-bound Blender hub render profile; run with system Python.

Example (from trusted main checkout):
python tools/visual/render_hub.py --repo /path/to/exact-candidate-checkout \
    --source-sha <full-head-sha> --blender /path/to/blender \
    --pillow /path/to/extracted-pinned-wheel --out-dir /path/to/new-output

This renders concepts, not Roblox pixels or a visual acceptance score.
Reviewed owner-owned candidate Python is executable code: run only in a
disposable, unprivileged environment with no credentials, never on a production
server. This is not a sandbox for arbitrary or hostile source.
"""
from __future__ import annotations

import argparse
import errno
from contextlib import contextmanager
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import signal
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zlib

PROFILE = "tycoon-hub-native-v5"
SOURCE_DIR = "assets/concept_art/spiral_mountain_hub"
OPTIONS = ("a", "b", "c")
STAGES = ("EARLY", "MID", "LATE", "ASCENDED")
BLENDER_BUILD = "4b433dc91dcc"
BLENDER_ARCHIVE_SHA256 = "1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad"
PILLOW_WHEEL_SHA256 = "106064daa23a745510dabce1d84f29137a37224831d88eb4ce94bb187b1d7e5f"
MAX_FILE = 8 * 1024 * 1024
MAX_TOTAL = 48 * 1024 * 1024


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def git(repo, *args):
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1")
    return subprocess.check_output(["git", "-C", str(repo), *args], env=env, timeout=15)


def exact_sources(repo, revision, options):
    """Authenticate raw commit/tree/blob bytes and reject dirty source paths."""
    fmt = git(repo, "rev-parse", "--show-object-format").decode().strip()
    require(fmt in ("sha1", "sha256"), "unsupported Git object format")
    width = hashlib.new(fmt).digest_size
    require(re.fullmatch(r"[0-9a-f]{" + str(width * 2) + "}", revision), "full lowercase source SHA required")
    require(git(repo, "rev-parse", "HEAD").decode().strip() == revision, "checkout HEAD differs from requested SHA")

    def raw(kind, oid):
        require(git(repo, "cat-file", "-t", oid).decode().strip() == kind, f"not a {kind}: {oid}")
        data = git(repo, "cat-file", kind, oid)
        framed = kind.encode() + b" " + str(len(data)).encode() + b"\x00" + data
        require(hashlib.new(fmt, framed).hexdigest() == oid, f"corrupt Git {kind}: {oid}")
        return data

    first = raw("commit", revision).split(b"\n", 1)[0]
    require(first.startswith(b"tree "), "commit tree header missing")
    root = first[5:].decode("ascii")

    def resolve_blob(path):
        target = root
        parts = path.split("/")
        for i, part in enumerate(parts):
            entries = raw("tree", target)
            off = 0
            candidates = []
            while off < len(entries):
                sep = entries.index(b" ", off)
                end = entries.index(b"\x00", sep)
                mode, name = entries[off:sep], entries[sep + 1:end]
                oid = entries[end + 1:end + 1 + width].hex()
                require(len(oid) == width * 2, "truncated Git tree")
                if name == part.encode():
                    candidates.append((mode, oid))
                off = end + 1 + width
            require(len(candidates) == 1, f"missing or ambiguous path: {path}")
            mode, target = candidates[0]
            require(mode in ((b"100644", b"100755") if i == len(parts) - 1 else (b"40000",)), f"unexpected Git mode for {path}")
        data = raw("blob", target)
        disk = repo / path
        require(disk.is_file() and disk.resolve() == disk.absolute() and disk.read_bytes() == data, f"dirty/missing/symlink source: {path}")
        require(0 < len(data) <= 512 * 1024, f"unexpected source size: {path}")
        return data, {"path": path, "git_blob": target, "sha256": sha256(data), "bytes": len(data)}

    return {name: resolve_blob(f"{SOURCE_DIR}/{name}") for name in
            [*(f"option_{x}.py" for x in options), "options_guide.md"]}


def source_contract(source, option):
    # Validate entry points, not a fragile whitelist of main's implementation.
    # The actual main, including its camera logic, will execute at render time.
    required = ("main", f"build_option_{option}", "gather_scene_points", "compute_camera_fit",
                "apply_camera", "configure_cycles", "composite_over_sky",
                f"build_sky_gradient_{option}", "render_stage_to_image")
    defs = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)]
    for name in required:
        require(sum(n.name == name for n in defs) == 1, f"expected exactly one function {name}")


def run_source_main(ns, option, render):
    """Intercept the actual main's stage calls, validate order and dimensions."""
    main = ns["main"]
    ns = main.__globals__  # runpy returns a copy; patch real function globals.
    require(tuple(ns["STAGES"]) == STAGES, "unsupported stage vocabulary")
    hero, quad = tuple(ns["HERO_SIZE"]), tuple(ns["QUAD_SIZE"])
    for size in (hero, quad):
        require(len(size) == 2 and all(type(v) is int and 0 < v <= 1920 for v in size)
                and size[0] * 9 == size[1] * 16, "unsupported source aspect/size (16:9 required)")
    require(hero == (quad[0] * 2, quad[1] * 2), "unsupported source hero/evolution dimensions")
    expected = [("evo", stage, quad) for stage in STAGES] + [("hero", "ASCENDED", hero)]
    original = ns["render_stage_to_image"]
    require(callable(original) and original.__globals__ is ns, "unsupported stage globals")
    seen = []

    def stage_hook(stage, res, samples, cam_loc, cam_target, lens_mm):
        index = len(seen)
        require(index < len(expected), "extra source stage call")
        camera, wanted_stage, wanted_res = expected[index]
        require(stage == wanted_stage and tuple(res) == wanted_res,
                f"unexpected source stage order/size at {index}: {stage} {res}")
        require(type(samples) is int and samples > 0, "invalid source sample count")
        seen.append((camera, stage))
        return render(ns, original, option, camera, stage, tuple(res), samples,
                      cam_loc, cam_target, lens_mm)

    ns["render_stage_to_image"] = stage_hook
    try:
        main()
        require(seen == [(camera, stage) for camera, stage, _ in expected], "missing source stage calls")
        require(ns["render_stage_to_image"] is stage_hook, "source replaced stage interception")
    finally:
        ns["render_stage_to_image"] = original


def render_snapshot(scene, threads):
    """Read the actual scene at render_pre, not after source composition."""
    import math
    require(scene.render.engine == "CYCLES" and scene.cycles.device == "CPU"
            and scene.cycles.denoiser == "OPENIMAGEDENOISE" and scene.cycles.denoising_input_passes == "RGB_ALBEDO_NORMAL"
            and scene.cycles.use_adaptive_sampling and scene.cycles.use_denoising and scene.cycles.samples == 192
            and abs(scene.cycles.adaptive_threshold - .02) < 1e-6 and scene.cycles.seed == 42
            and scene.render.threads_mode == "FIXED" and scene.render.threads == threads,
            "unexpected render-time sampling/denoiser settings")
    require((scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage) == (1920, 1080, 100)
            and scene.render.pixel_aspect_x == scene.render.pixel_aspect_y == 1
            and not scene.render.use_border and scene.render.film_transparent
            and scene.render.image_settings.file_format == "PNG"
            and scene.render.image_settings.color_mode == "RGBA"
            and scene.render.image_settings.color_depth == "8", "unexpected render-time native image format")
    require(scene.camera is not None, "missing actual rendered camera")
    matrix = [list(row) for row in scene.camera.matrix_world]
    location = list(scene.camera.matrix_world.translation)
    lens = scene.camera.data.lens
    require(len(matrix) == 4 and all(len(row) == 4 for row in matrix) and len(location) == 3
            and all(math.isfinite(x) for x in (*location, lens, *(x for row in matrix for x in row)))
            and lens > 0, "invalid rendered camera transform")
    return {"actual_camera_position": location, "actual_camera_matrix": matrix,
            "actual_camera_lens": lens, "render_observation": "bpy.app.handlers.render_pre",
            "render_pixel_aspect": [1, 1]}


def worker(args):
    """Run the exact source's main and legacy stage pipeline in pinned Blender."""
    import bpy
    sys.path.insert(0, str(args.pillow))
    import PIL
    from PIL import Image
    require(bpy.app.version[:3] == (4, 5, 18) and bpy.app.build_hash.decode() == BLENDER_BUILD, "unexpected Blender build")
    require(PIL.__version__ == "11.3.0", "unexpected Pillow version")
    data = args.source.read_bytes()
    require(sha256(data) == args.source_hash, "source bytes changed before render")
    source_contract(data, args.option)
    ns = runpy.run_path(str(args.source), run_name="_source_bound_option")
    ns = ns["main"].__globals__
    # Source JPEG assembly may write legacy files only inside the disposable
    # source directory; none are copied to evidence. The source bytes stay intact.
    for key in ("OUT_HERO", "OUT_EVO"):
        location = Path(ns[key]).resolve()
        require(location.parent == args.source.parent.resolve() and location.suffix == ".jpg",
                "unexpected legacy output destination")

    def native_stage(globals_, original, option, camera, stage, res, samples,
                     cam_loc, cam_target, lens_mm):
        import math
        camera_position, camera_target = list(cam_loc), list(cam_target)
        require(len(camera_position) == len(camera_target) == 3
                and all(math.isfinite(x) for x in (*camera_position, *camera_target, lens_mm))
                and lens_mm > 0, "invalid actual source camera arguments")
        prefix = frame_name(option, camera, stage)
        raw = args.out_dir / (prefix + "_native.png")
        composite = args.out_dir / (prefix + "_composite.png")
        config = globals_["configure_cycles"]
        compose = globals_["composite_over_sky"]
        require(callable(config) and callable(compose)
                and config.__globals__ is globals_ and compose.__globals__ is globals_,
                "unsupported stage helper globals")
        configured = composited = 0
        details = {}
        starts = []
        finishes = []
        handler_errors = []
        render_path = None

        @bpy.app.handlers.persistent
        def observe_pre(scene):
            nonlocal render_path
            starts.append(time.monotonic())
            try:
                require(configured == 1 and len(starts) == 1 and composited == 0,
                        "unexpected/extra source stage render")
                details.update(render_snapshot(scene, args.threads))
                render_path = Path(scene.render.filepath).resolve()
            except Exception as exc:
                # Blender may log handler exceptions without cancelling the
                # render. Record them and fail closed before retaining evidence.
                handler_errors.append(str(exc))

        @bpy.app.handlers.persistent
        def observe_post(_scene):
            finishes.append(time.monotonic())
            if len(starts) != 1 or len(finishes) != 1:
                handler_errors.append("unexpected/extra render completion")


        def configure_hook(actual_res, actual_samples):
            nonlocal configured
            require(configured == 0 and tuple(actual_res) == res and actual_samples == samples,
                    "unexpected source stage configuration call")
            configured += 1
            config((1920, 1080), 192)
            scene = bpy.context.scene
            scene.cycles.use_adaptive_sampling = True
            scene.cycles.adaptive_threshold = 0.02
            scene.cycles.samples = 192
            scene.cycles.use_denoising = True
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
            scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
            scene.cycles.seed = 42
            scene.render.threads_mode = "FIXED"
            scene.render.threads = args.threads

        def composite_hook(png_path, sky_builder):
            nonlocal composited
            require(configured == 1 and composited == 0, "unexpected source stage compositor call")
            composited += 1
            require(not handler_errors and len(starts) == len(finishes) == 1 and render_path is not None,
                    f"missing or invalid render-time event: {handler_errors}")
            native = Path(png_path)
            require(native.is_file() and native.resolve() == native.absolute()
                    and native.resolve().is_relative_to(args.source.parent.resolve())
                    and render_path == native.resolve()
                    and 33 < native.stat().st_size <= MAX_FILE, "unexpected actual native render path")
            details.update(render_seconds=round(finishes[0] - starts[0], 3),
                           render_event_count=len(starts), render_completed_count=len(finishes))
            native_data = native.read_bytes()
            raw.write_bytes(native_data)
            img, vfill = compose(png_path, sky_builder)
            require(img.mode == "RGB" and img.size == (1920, 1080), "source compositor changed native-sized RGB contract")
            img.save(composite, format="PNG")
            require(native.read_bytes() == native_data and raw.read_bytes() == native_data,
                    "source compositor changed native image")
            details["vfill"] = vfill
            # Only source's legacy JPEG assembly receives the resized image.
            # Both evidence PNGs have already been saved at full native size.
            return img.resize(res, Image.Resampling.LANCZOS), vfill

        globals_["configure_cycles"] = configure_hook
        globals_["composite_over_sky"] = composite_hook
        bpy.app.handlers.render_pre.append(observe_pre)
        bpy.app.handlers.render_post.append(observe_post)
        try:
            legacy_img, meta, legacy_vfill = original(stage, res, samples, cam_loc, cam_target, lens_mm)
            require(not handler_errors and len(starts) == len(finishes) == 1
                    and observe_pre in bpy.app.handlers.render_pre and observe_post in bpy.app.handlers.render_post,
                    f"source stage render observer bypassed/replaced: {handler_errors}")
            require(configured == composited == 1 and globals_["configure_cycles"] is configure_hook
                    and globals_["composite_over_sky"] is composite_hook,
                    "source stage bypassed/replaced native interception")
        finally:
            for handlers, callback in ((bpy.app.handlers.render_pre, observe_pre), (bpy.app.handlers.render_post, observe_post)):
                if callback in handlers:
                    handlers.remove(callback)
            globals_["configure_cycles"] = config
            globals_["composite_over_sky"] = compose
        images = {file.name: verify_image(file, mode) for file, mode in ((raw, "RGBA"), (composite, "RGB"))}
        require(sha256(args.source.read_bytes()) == args.source_hash, "source changed during render")
        receipt = {"profile": PROFILE, "source_sha256": args.source_hash, "option": option,
                   "camera": camera, "stage": stage, "blender_build": bpy.app.build_hash.decode(),
                   "pillow": PIL.__version__, "threads": args.threads, "resolution": [1920, 1080],
                   "engine": "CYCLES", "device": "CPU", "samples": 192, "adaptive_threshold": .02,
                   "denoiser": "OPENIMAGEDENOISE", "denoising_input_passes": "RGB_ALBEDO_NORMAL", "seed": 42,
                   "camera_position": camera_position, "camera_target": camera_target, "lens": lens_mm,
                   "source_legacy_resolution": list(res), "source_legacy_samples": samples,
                   "legacy_jpeg_excluded": True, "geometry_meta": meta, "images": images, **details}
        (args.out_dir / (prefix + "_receipt.json")).write_text(json.dumps(receipt, allow_nan=False, indent=2) + "\n")
        return legacy_img, meta, legacy_vfill

    run_source_main(ns, args.option, native_stage)


def frame_name(option, camera, stage):
    return f"option_{option}_{camera}_{stage.lower()}"


def verify_image(path, mode):
    """Independently check PNG chunks, CRC, bounded complete pixel stream and hash."""
    require(path.is_file() and path.resolve() == path.absolute(), f"missing/symlink image {path.name}")
    size = path.stat().st_size
    require(33 < size <= MAX_FILE, f"native image outside size bound: {path.name}")
    raw = path.read_bytes()
    require(raw[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR", f"not PNG: {path.name}")
    width, height, depth, color = struct.unpack(">IIBB", raw[16:26])
    require((width, height, depth, color) == (1920, 1080, 8, 6 if mode == "RGBA" else 2)
            and raw[26:29] == b"\x00\x00\x00", f"wrong PNG dimensions/mode: {path.name}")
    pos, compressed, ended = 8, bytearray(), False
    seen_header = seen_idat = closed_idat = False
    while pos + 12 <= len(raw):
        length = struct.unpack_from(">I", raw, pos)[0]
        kind = raw[pos + 4:pos + 8]
        end = pos + 8 + length
        require(end + 4 <= len(raw), f"truncated PNG chunk: {path.name}")
        require(zlib.crc32(raw[pos + 4:end]) & 0xffffffff == struct.unpack_from(">I", raw, end)[0],
                f"PNG CRC mismatch: {path.name}")
        pos = end + 4
        require(re.fullmatch(rb"[A-Za-z]{4}", kind) and 65 <= kind[2] <= 90,
                f"invalid PNG chunk name: {path.name}")
        if kind == b"IHDR":
            require(not seen_header and end == 29 and length == 13, f"duplicate/misordered PNG header: {path.name}")
            seen_header = True
        elif kind == b"IDAT":
            require(seen_header and not closed_idat, f"misordered PNG data: {path.name}")
            seen_idat = True
            compressed.extend(raw[end - length:end])
        elif kind == b"IEND":
            require(seen_header and seen_idat and length == 0 and pos == len(raw), f"invalid PNG end: {path.name}")
            ended = True
            break
        else:
            # Profile outputs truecolor RGB(A) directly, without PLTE. Reject
            # all unexpected critical chunks rather than bypassing a decoder.
            require(seen_header and 97 <= kind[0] <= 122, f"unexpected critical PNG chunk: {path.name}")
            if seen_idat:
                closed_idat = True
    require(ended and compressed, f"missing PNG image/end: {path.name}")
    stride = 1 + width * (4 if mode == "RGBA" else 3)
    decoder = zlib.decompressobj()
    pixels = decoder.decompress(compressed, stride * height + 1)
    require(len(pixels) == stride * height and decoder.eof and not decoder.unused_data
            and not decoder.unconsumed_tail and all(v <= 4 for v in pixels[::stride]),
            f"invalid bounded PNG pixel stream: {path.name}")
    if mode == "RGBA":
        # PNG filtering is component-wise. Reconstruct alpha alone, using
        # reconstructed left/above/upper-left alpha, until nonzero alpha.
        prev = bytearray(width)
        opaque = False
        for y in range(height):
            start = y * stride
            filt = pixels[start]
            row = bytearray(pixels[start + 4:start + stride:4])
            for x, value in enumerate(row):
                left = row[x - 1] if x else 0
                above = prev[x]
                corner = prev[x - 1] if x else 0
                if filt == 1:
                    value += left
                elif filt == 2:
                    value += above
                elif filt == 3:
                    value += (left + above) // 2
                elif filt == 4:
                    predict = left + above - corner
                    a, b, c = abs(predict-left), abs(predict-above), abs(predict-corner)
                    value += left if a <= b and a <= c else above if b <= c else corner
                row[x] = value & 255
                if row[x]:
                    opaque = True
                    break
            if opaque:
                break
            prev = row
        require(opaque, f"all-transparent native PNG: {path.name}")
    return {"sha256": sha256(raw), "bytes": size, "mode": mode}


class RenderCancelled(RuntimeError):
    def __init__(self, signum):
        self.signum = signum
        super().__init__(f"render cancelled by {signal.Signals(signum).name}")


@contextmanager
def cancellation_signals():
    """Scope cooperative cancellation to the orchestrator, including cleanup."""
    pending = []
    previous = {}

    def request(signum, _frame):
        # Do not raise asynchronously inside Popen, mkdir or cleanup. The main
        # loop observes this flag within 250 ms while a renderer is running.
        if not pending:
            pending.append(signum)

    def check():
        if pending:
            raise RenderCancelled(pending[0])

    try:
        for signum in (signal.SIGTERM, signal.SIGHUP):
            previous[signum] = signal.getsignal(signum)
            signal.signal(signum, request)
        yield check
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)


def run_group(command, cwd, env, timeout, check):
    """Bound an owned session and reap its process group even on cancellation."""
    proc = None
    deadline = time.monotonic() + timeout
    try:
        check()
        proc = subprocess.Popen(command, cwd=cwd, env=env, start_new_session=True)
        while True:
            check()
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(command, timeout)
            try:
                code = proc.wait(timeout=min(.25, remaining))
            except subprocess.TimeoutExpired:
                continue
            check()
            return code
    finally:
        if proc is not None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()


def orchestrate(args):
    with cancellation_signals() as check:
        orchestrate_checked(args, check)


def orchestrate_checked(args, check):
    repo = args.repo.resolve()
    options = OPTIONS if args.option == "all" else (args.option,)
    sources = exact_sources(repo, args.source_sha, options)
    for opt in options:
        source_contract(sources[f"option_{opt}.py"][0], opt)
    check()
    if args.check_only:
        print("PASS source SHA and required source entry points", args.source_sha)
        return
    require(args.blender.is_file() and args.pillow.is_dir(), "Blender and extracted Pillow wheel required")
    out = args.out_dir.resolve()
    require(not out.exists(), "output directory must not exist")
    require(not out.is_relative_to(repo), "render outside source checkout")
    # Track only directories this invocation actually creates. Never remove
    # pre-existing output/parents or a sibling created by another process.
    missing = []
    path = out
    while not path.exists():
        missing.append(path)
        path = path.parent
    created = []
    try:
        for path in reversed(missing):
            check()
            path.mkdir()
            created.append(path)
        require(out in created, "output directory already exists")
        render_owned_output(args, repo, options, sources, out, check)
        check()
    except BaseException:
        if out in created:
            shutil.rmtree(out)
        for path in reversed(created):
            if path != out:
                try:
                    path.rmdir()  # Only an empty, created-by-us parent.
                except OSError as exc:
                    if exc.errno not in (errno.ENOENT, errno.ENOTEMPTY, errno.EEXIST):
                        raise
        raise


def render_owned_output(args, repo, options, sources, out, check):
    check()
    script = Path(__file__).resolve()
    profile_hash = sha256(script.read_bytes())
    with args.blender.open("rb") as binary:
        executable_hash = hashlib.file_digest(binary, "sha256").hexdigest()
    results = []
    with tempfile.TemporaryDirectory(prefix="hub-frame-source-") as tmp:
        temp = Path(tmp)
        # Copy exact source bytes into a disposable directory; no credentials
        # passed to Blender. This is not a sandbox for hostile Python.
        for name, (data, _) in sources.items():
            (temp / name).write_bytes(data)
        env = {"PATH": "/usr/bin:/bin", "HOME": str(temp), "TMPDIR": str(temp),
               "XDG_CACHE_HOME": str(temp / "cache"), "XDG_CONFIG_HOME": str(temp / "config"),
               "LANG": "C.UTF-8"}
        start = time.monotonic()
        for opt in options:
            source = temp / f"option_{opt}.py"
            h = sources[source.name][1]["sha256"]
            remaining = 1080 - (time.monotonic() - start)
            require(remaining > 0, "overall render timeout")
            command = [str(args.blender.resolve()), "-b", "--factory-startup", "--disable-autoexec", "-noaudio",
                       "--python-exit-code", "1", "--python", str(script), "--", "--worker",
                       "--source", str(source), "--source-hash", h, "--option", opt,
                       "--pillow", str(args.pillow.resolve()), "--out-dir", str(temp), "--threads", str(args.threads)]
            require(sha256(source.read_bytes()) == h, "candidate previously changed source")
            print("Rendering source main", opt, flush=True)
            code = run_group(command, temp, env, min(500, remaining), check)
            require(code == 0, f"Blender exited {code}: {opt}")
            for camera, stage in [("evo", stage) for stage in STAGES] + [("hero", "ASCENDED")]:
                check()
                prefix = frame_name(opt, camera, stage)
                receipt = temp / (prefix + "_receipt.json")
                require(receipt.is_file() and receipt.stat().st_size <= 128 * 1024, "missing/oversize frame receipt")
                detail = json.loads(receipt.read_text())
                require(all(detail.get(k) == v for k, v in {
                    "profile": PROFILE, "source_sha256": h, "option": opt, "camera": camera, "stage": stage,
                    "blender_build": BLENDER_BUILD, "pillow": "11.3.0", "threads": args.threads,
                    "resolution": [1920, 1080], "engine": "CYCLES", "device": "CPU", "samples": 192,
                    "adaptive_threshold": .02, "denoiser": "OPENIMAGEDENOISE",
                    "denoising_input_passes": "RGB_ALBEDO_NORMAL", "seed": 42,
                    "render_observation": "bpy.app.handlers.render_pre", "render_pixel_aspect": [1, 1],
                    "render_event_count": 1, "render_completed_count": 1,
                }.items()), "unexpected frame receipt settings")
                expected = {}
                for suffix, mode in (("native", "RGBA"), ("composite", "RGB")):
                    file = temp / f"{prefix}_{suffix}.png"
                    expected[file.name] = verify_image(file, mode)
                require(expected == detail["images"], "receipt/output hash mismatch")
                # Only the exact declared frame files are copied to artifact folder.
                for name in (*expected, receipt.name):
                    (out / name).write_bytes((temp / name).read_bytes())
                results.append({"frame": prefix, "receipt_sha256": sha256((out / receipt.name).read_bytes()),
                                "images": expected})
                require(sum(p.stat().st_size for p in out.iterdir()) <= MAX_TOTAL, "artifact size cap exceeded")
        require(sha256(script.read_bytes()) == profile_hash, "renderer changed during run")
        for name, (data, info) in sources.items():
            require((temp / name).read_bytes() == data, f"source changed during render: {name}")
        # Reverify the checkout against the original authenticated Git tree.
        require(exact_sources(repo, args.source_sha, options) == sources, "checkout changed during render")
    # Check final artifact contents after all subprocesses finish.
    expected_names = set()
    for result in results:
        check()
        receipt_name = result["frame"] + "_receipt.json"
        require(sha256((out / receipt_name).read_bytes()) == result["receipt_sha256"], "prior receipt changed")
        expected_names.add(receipt_name)
        for name, expected in result["images"].items():
            require(verify_image(out / name, expected["mode"]) == expected, "prior render changed")
            expected_names.add(name)
    require({p.name for p in out.iterdir()} == expected_names, "unexpected artifact files")
    # Archive hashes are expected installation pins. An existing local binary
    # is not that archive; record the actual executable hash separately.
    manifest = {"profile": PROFILE, "profile_sha256": profile_hash, "source_commit": args.source_sha,
                "sources": [info for _, info in sources.values()], "expected_blender_archive_sha256": BLENDER_ARCHIVE_SHA256,
                "expected_pillow_wheel_sha256": PILLOW_WHEEL_SHA256, "blender_executable_sha256": executable_hash,
                "frame_count": len(results), "frames": results,
                "not_roblox": True, "scope": "native Blender concept render from actual source main and separate source-authored sky composite, not quality acceptance",
                "guide_status": "guide bytes recorded; geometry/guide parity and visual quality require independent review"}
    manifest_data = (json.dumps(manifest, allow_nan=False, indent=2) + "\n").encode()
    require(sum(p.stat().st_size for p in out.iterdir()) + len(manifest_data) <= MAX_TOTAL,
            "artifact cap exceeded before manifest publication")
    check()
    (out / "manifest.json").write_bytes(manifest_data)
    check()
    print("PASS source-bound native render", len(results), "frames")


def main():
    inside = "--" in sys.argv and "--worker" in sys.argv[sys.argv.index("--") + 1:]
    parser = argparse.ArgumentParser(description=__doc__)
    if inside:
        parser.add_argument("--worker", action="store_true", required=True)
        parser.add_argument("--source", type=Path, required=True)
        parser.add_argument("--source-hash", required=True)
        parser.add_argument("--option", choices=OPTIONS, required=True)
    else:
        parser.add_argument("--repo", type=Path, required=True)
        parser.add_argument("--source-sha", required=True)
        parser.add_argument("--option", choices=(*OPTIONS, "all"), default="all")
        parser.add_argument("--check-only", action="store_true")
        parser.add_argument("--blender", type=Path)
    parser.add_argument("--pillow", type=Path)
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--threads", type=int, choices=range(1, 9), default=4)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if inside else None)
    if not getattr(args, "check_only", False):
        require(args.pillow and args.out_dir and (inside or args.blender), "missing render paths")
    if inside:
        worker(args)
    else:
        try:
            orchestrate(args)
        except RenderCancelled as exc:
            print(str(exc), file=sys.stderr)
            raise SystemExit(128 + exc.signum)


if __name__ == "__main__":
    main()
