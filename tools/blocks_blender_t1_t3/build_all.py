"""Build all 3 approved modular tycoon block themes and emit manifest.json + 12 renders (v5)."""

import argparse
import json
import os
import sys
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import theme_a_clockwork
import theme_b_skyforge
import theme_c_pagoda


def _parse_args():
    argv = sys.argv
    if '--' in argv:
        argv = argv[argv.index('--') + 1:]
    else:
        argv = []
    default_root = os.path.abspath(os.path.join(SCRIPT_DIR, '..', '..'))
    p = argparse.ArgumentParser()
    p.add_argument('--out', default=default_root, help='Artifact root directory')
    p.add_argument('--samples', type=int, default=160, help='Cycles CPU samples')
    p.add_argument('--skip-render', action='store_true', help='Skip Cycles rendering')
    p.add_argument('--only', default='', help='Optional single theme filter')
    return p.parse_args(argv)


def _check_oidn_hint():
    """Probe whether OpenImageDenoise is built into this Blender binary."""
    try:
        enum_items = bpy.context.scene.cycles.bl_rna.properties['denoiser'].enum_items
        return 'OPENIMAGEDENOISE' in [i.identifier for i in enum_items]
    except Exception:
        return False


def main():
    args = _parse_args()
    out_root = os.path.abspath(args.out)
    assets_dir = os.path.join(out_root, 'assets', 'block_meshes_t1_t3')
    renders_dir = os.path.join(out_root, 'renders')
    os.makedirs(assets_dir, exist_ok=True)
    os.makedirs(renders_dir, exist_ok=True)

    oidn_ok = _check_oidn_hint()
    print(
        f'Blender {bpy.app.version_string} | OIDN={oidn_ok} | '
        f'DenoiseFallback={"none" if oidn_ok else "cv2.fastNlMeansDenoisingColored"} | samples={args.samples}',
        flush=True,
    )

    builders = [
        ('sunlit_clockwork', theme_a_clockwork.build_theme),
        ('industrial_skyforge', theme_b_skyforge.build_theme),
        ('crimson_jade_pagoda', theme_c_pagoda.build_theme),
    ]
    if args.only:
        builders = [(n, fn) for n, fn in builders if n == args.only]

    manifest_path = os.path.join(assets_dir, 'manifest.json')
    manifest = {
        'blender_version': bpy.app.version_string,
        'cell_studs': 48.0,
        'studs_per_bu': 3.0,
        'avatar_height_bu': 1.82,
        'oidn_available': oidn_ok,
        'render_samples': args.samples,
        'themes': {},
    }
    if args.only and os.path.exists(manifest_path):
        with open(manifest_path, 'r', encoding='utf-8') as f:
            manifest = json.load(f)

    for name, fn in builders:
        prev_renders = {}
        if name in manifest.get('themes', {}):
            prev_renders = dict(manifest['themes'][name].get('renders') or {})
        print(f'=== Building theme: {name} (samples={args.samples}, skip_render={args.skip_render}) ===', flush=True)
        res = fn(assets_dir, renders_dir, samples=args.samples, skip_render=args.skip_render)
        # Ensure all 4 render keys always point to actual JPG files on disk (never wipe to {})
        final_renders = dict(prev_renders)
        final_renders.update(res.get('renders') or {})
        for angle in ('hero', 'opposite', 'closeup', 'topdown'):
            expected_jpg = os.path.join(renders_dir, f'{name}_{angle}.jpg')
            if (angle not in final_renders or not final_renders[angle] or not os.path.exists(final_renders[angle])) and os.path.exists(expected_jpg):
                final_renders[angle] = expected_jpg
        res['renders'] = final_renders
        manifest['themes'][name] = res
        print(
            f'  [{name}] glbs={res["glb_count"]} '
            f'coplanar_overlaps={res["coplanar_overlap_count"]} '
            f'max_anchor_err={res["max_anchor_bbox_err"]} '
            f'renders={len(res["renders"])}',
            flush=True,
        )

    manifest['total_glb_count'] = sum(t['glb_count'] for t in manifest['themes'].values())
    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, indent=2)
    print(f'Wrote manifest: {manifest_path} (total_glb_count={manifest["total_glb_count"]})', flush=True)


if __name__ == '__main__':
    main()
