"""Procedural tileable PBR textures and smooth dithered sky compositing for Round 4."""

import os
import math
import numpy as np
from PIL import Image


def _seamless_noise(size: int, freq: int, rng: np.random.Generator) -> np.ndarray:
    """Bilinearly interpolated periodic value noise in [0, 1]."""
    grid = rng.random((freq, freq), dtype=np.float64)
    y = np.linspace(0, freq, size, endpoint=False)
    x = np.linspace(0, freq, size, endpoint=False)
    yi = np.floor(y).astype(np.int32) % freq
    xi = np.floor(x).astype(np.int32) % freq
    yf = (y - np.floor(y))[:, None]
    xf = (x - np.floor(x))[None, :]
    yf = yf * yf * (3.0 - 2.0 * yf)
    xf = xf * xf * (3.0 - 2.0 * xf)
    y1 = (yi + 1) % freq
    x1 = (xi + 1) % freq
    v00 = grid[yi[:, None], xi[None, :]]
    v10 = grid[yi[:, None], x1[None, :]]
    v01 = grid[y1[:, None], xi[None, :]]
    v11 = grid[y1[:, None], x1[None, :]]
    top = v00 * (1.0 - xf) + v10 * xf
    bot = v01 * (1.0 - xf) + v11 * xf
    return top * (1.0 - yf) + bot * yf


def _fbm(size: int, base_freq: int, octaves: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float64)
    amp = 0.5
    norm = 0.0
    freq = base_freq
    for _ in range(octaves):
        acc += amp * _seamless_noise(size, min(freq, size), rng)
        norm += amp
        amp *= 0.5
        freq *= 2
    return acc / max(norm, 1e-8)


def _aniso_brush(size: int, seed: int, horizontal: bool = True) -> np.ndarray:
    """Fine periodic directional brushed-metal streaks (no coarse sine-wave striping)."""
    rng = np.random.default_rng(seed)
    # High-freq across axis, low-freq along axis
    row_noise = rng.random(size, dtype=np.float64)
    # Mild box blur along the grain direction using 2-pass roll
    base = _seamless_noise(size, 8, rng)
    streak = np.repeat(row_noise[:, None], size, axis=1)
    if not horizontal:
        streak = streak.T
    # Smooth subtly with neighbor rows so it looks satin brushed, not noisy
    s = 0.55 * streak + 0.225 * np.roll(streak, 1, axis=0 if horizontal else 1) + 0.225 * np.roll(streak, -1, axis=0 if horizontal else 1)
    return 0.60 * s + 0.40 * base


def _height_to_normal(height: np.ndarray, strength: float = 2.0) -> np.ndarray:
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * strength
    nx = -dx
    ny = dy
    nz = np.ones_like(height)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
    rgb = np.stack([(nx * inv_len) * 0.5 + 0.5,
                    (ny * inv_len) * 0.5 + 0.5,
                    (nz * inv_len) * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def _save_rgb(path: str, arr_01: np.ndarray) -> str:
    img = Image.fromarray(np.clip(arr_01 * 255.0, 0, 255).astype(np.uint8), mode="RGB")
    img.save(path, format="PNG")
    return path


def _save_gray(path: str, arr_01: np.ndarray) -> str:
    img = Image.fromarray(np.clip(arr_01 * 255.0, 0, 255).astype(np.uint8), mode="L")
    img.save(path, format="PNG")
    return path


def _save_normal(path: str, height: np.ndarray, strength: float = 2.0) -> str:
    img = Image.fromarray(_height_to_normal(height, strength), mode="RGB")
    img.save(path, format="PNG")
    return path


def _mix_rgb(c0, c1, t: np.ndarray) -> np.ndarray:
    c0 = np.array(c0, dtype=np.float64)[None, None, :] / 255.0
    c1 = np.array(c1, dtype=np.float64)[None, None, :] / 255.0
    t3 = np.clip(t, 0.0, 1.0)[..., None]
    return c0 * (1.0 - t3) + c1 * t3


def _make_set(out_dir: str, name: str, albedo: np.ndarray, rough: np.ndarray,
              height: np.ndarray, normal_strength: float = 2.2) -> dict:
    p_alb = os.path.join(out_dir, f"{name}_albedo.png")
    p_rgh = os.path.join(out_dir, f"{name}_rough.png")
    p_nrm = os.path.join(out_dir, f"{name}_normal.png")
    _save_rgb(p_alb, albedo)
    _save_gray(p_rgh, rough)
    _save_normal(p_nrm, height, normal_strength)
    return {"albedo": p_alb, "roughness": p_rgh, "normal": p_nrm}


def _block_grid_mask(size: int, rows: int, cols: int, mortar_px: int = 3, stagger: bool = True) -> np.ndarray:
    """Returns 1.0 inside stone blocks, 0.0 in mortar grooves."""
    y = np.arange(size)[:, None]
    x = np.arange(size)[None, :]
    row_h = size // rows
    col_w = size // cols
    row_idx = y // row_h
    x_shift = (row_idx % 2) * (col_w // 2) if stagger else 0
    local_y = y % row_h
    local_x = (x + x_shift) % col_w
    dy = np.minimum(local_y, row_h - 1 - local_y)
    dx = np.minimum(local_x, col_w - 1 - local_x)
    d = np.minimum(dy, dx)
    return np.clip((d - mortar_px * 0.5) / max(mortar_px, 1), 0.0, 1.0)


def generate_all_textures(out_dir: str, size: int = 512) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    tex = {}

    # ------------------------------------------------------------------
    # Theme A: sunlit_clockwork
    # ------------------------------------------------------------------
    n = _fbm(size, 6, 4, 101)
    fine = _fbm(size, 24, 3, 102)
    mask = _block_grid_mask(size, 4, 2, mortar_px=4, stagger=True)
    h = mask * 0.65 + n * 0.25 + fine * 0.10
    alb = _mix_rgb((196, 184, 162), (228, 218, 198), np.clip(n * 0.7 + fine * 0.3, 0, 1))
    alb *= (0.80 + 0.20 * mask[..., None])
    rgh = np.clip(0.58 + (1.0 - mask) * 0.22 + (fine - 0.5) * 0.12, 0.50, 0.90)
    tex["limestone"] = _make_set(out_dir, "limestone", alb, rgh, h, 2.2)

    n = _fbm(size, 8, 4, 103)
    stripes = 0.5 + 0.5 * np.sin(np.linspace(0, 12 * math.pi, size)[:, None] + n * 2.5)
    h = n * 0.5 + stripes * 0.35 + fine * 0.15
    alb = _mix_rgb((184, 166, 138), (220, 204, 178), np.clip(stripes * 0.55 + n * 0.45, 0, 1))
    rgh = np.clip(0.54 + (n - 0.5) * 0.16, 0.46, 0.78)
    tex["travertine"] = _make_set(out_dir, "travertine", alb, rgh, h, 1.8)

    # R4 Brushed brass: ultra-fine satin anisotropic brush (NO diagonal sine-wave striping on cornice ledges!)
    n_b = _fbm(size, 6, 3, 104)
    brush_b = _aniso_brush(size, 105, horizontal=True)
    h = n_b * 0.35 + brush_b * 0.15 + 0.50
    alb = _mix_rgb((194, 152, 74), (228, 192, 106), np.clip(n_b * 0.65 + brush_b * 0.35, 0, 1))
    rgh = np.clip(0.36 + (1.0 - brush_b) * 0.05 + (n_b - 0.5) * 0.04, 0.34, 0.44)
    tex["brushed_brass"] = _make_set(out_dir, "brushed_brass", alb, rgh, h, 0.25)

    n_ab = _fbm(size, 8, 4, 106)
    h = n_ab * 0.65 + fine * 0.35
    alb = _mix_rgb((118, 92, 62), (168, 134, 86), n_ab)
    rgh = np.clip(0.39 + (1.0 - n_ab) * 0.10, 0.35, 0.50)
    tex["aged_bronze"] = _make_set(out_dir, "aged_bronze", alb, rgh, h, 0.9)

    # Matte ivory enamel (clock dial: flat smooth porcelain, zero bump)
    n_iv = _fbm(size, 6, 3, 107)
    h = np.full((size, size), 0.5, dtype=np.float64)
    alb = _mix_rgb((228, 221, 206), (242, 237, 226), n_iv)
    rgh = np.clip(0.60 + (n_iv - 0.5) * 0.06, 0.55, 0.70)
    tex["ivory_enamel"] = _make_set(out_dir, "ivory_enamel", alb, rgh, h, 0.0)

    # Slate roof
    n_sl = _fbm(size, 10, 4, 108)
    tile = _block_grid_mask(size, 8, 6, mortar_px=2, stagger=True)
    h = tile * 0.65 + n_sl * 0.25 + fine * 0.10
    alb = _mix_rgb((66, 82, 106), (104, 122, 148), np.clip(n_sl * 0.65 + tile * 0.35, 0, 1))
    alb *= (0.76 + 0.24 * tile[..., None])
    rgh = np.clip(0.58 + (1.0 - tile) * 0.20 + (n_sl - 0.5) * 0.12, 0.48, 0.84)
    tex["slate_roof"] = _make_set(out_dir, "slate_roof", alb, rgh, h, 2.4)

    # ------------------------------------------------------------------
    # Theme B: industrial_skyforge
    # ------------------------------------------------------------------
    n_bs = _fbm(size, 8, 4, 201)
    f_bs = _fbm(size, 28, 3, 202)
    panel = _block_grid_mask(size, 4, 4, mortar_px=4, stagger=False)
    bevel = _block_grid_mask(size, 4, 4, mortar_px=12, stagger=False)
    edge_wear = np.clip(panel - bevel, 0.0, 1.0)
    yy = (np.arange(size) % (size // 4))[:, None]
    xx = (np.arange(size) % (size // 4))[None, :]
    ps = size // 4
    rivets = np.zeros((size, size), dtype=np.float64)
    for ry in (16, ps - 16):
        for rx in (16, ps - 16, ps // 2):
            dist = np.sqrt((yy - ry) ** 2 + (xx - rx) ** 2)
            rivets = np.maximum(rivets, np.clip(1.0 - dist / 5.5, 0.0, 1.0))
    h = panel * 0.60 + rivets * 0.35 + n_bs * 0.15 + f_bs * 0.08
    alb = _mix_rgb((92, 98, 112), (126, 132, 146), np.clip(n_bs * 0.65 + f_bs * 0.35, 0, 1))
    alb = alb * (0.78 + 0.22 * panel[..., None]) + edge_wear[..., None] * 0.10
    riv_col = np.array([210, 138, 82], dtype=np.float64)[None, None, :] / 255.0
    alb = alb * (1.0 - rivets[..., None]) + riv_col * rivets[..., None]
    rgh = np.clip(0.58 + (1.0 - panel) * 0.18 + (f_bs - 0.5) * 0.10 - rivets * 0.12, 0.48, 0.86)
    tex["riveted_basalt"] = _make_set(out_dir, "riveted_basalt", alb, rgh, h, 3.0)

    # R5 Smooth satin gunmetal industrial steel (subtle machining micro-grain, clean riveted seams, NO harsh horizontal banding!)
    brush_st = _aniso_brush(size, 203, horizontal=True)
    n_st = _fbm(size, 10, 3, 210)
    # Soften streak contrast heavily so it reads as clean rolled industrial steel
    steel_grain = 0.22 * brush_st + 0.78 * n_st
    seam_mask = _block_grid_mask(size, 2, 2, mortar_px=3, stagger=False)
    # Subtle micro-rivets along horizontal seam edges
    s_y = np.arange(size)[:, None] % (size // 2)
    s_x = np.arange(size)[None, :] % (size // 8)
    sr_mask = np.zeros((size, size), dtype=np.float64)
    for ry in (10, size // 2 - 10):
        dist = np.sqrt((s_y - ry) ** 2 + (s_x - size // 16) ** 2)
        sr_mask = np.maximum(sr_mask, np.clip(1.0 - dist / 3.2, 0.0, 1.0))
    # Subtle warm heat-tint variation across vertical axis
    vt = np.linspace(0.0, 1.0, size)[:, None]
    heat_tint = np.sin(vt * math.pi) * 0.18
    h = seam_mask * 0.62 + sr_mask * 0.26 + steel_grain * 0.10 + 0.02
    alb = _mix_rgb((70, 78, 92), (108, 118, 134), np.clip(steel_grain, 0, 1))
    # Apply subtle bronze/blue heat tempering sheen
    alb[..., 0] = np.clip(alb[..., 0] + heat_tint * 0.04, 0, 1)
    alb[..., 2] = np.clip(alb[..., 2] + (1.0 - vt) * 0.025, 0, 1)
    alb *= (0.78 + 0.22 * seam_mask[..., None])
    alb = np.clip(alb + sr_mask[..., None] * 0.07, 0, 1)
    rgh = np.clip(0.39 + (1.0 - steel_grain) * 0.09 + (1.0 - seam_mask) * 0.15, 0.36, 0.60)
    tex["dark_steel"] = _make_set(out_dir, "dark_steel", alb, rgh, h, 0.90)

    # R4 Weathered copper (softened roughness 0.42 - 0.50 to kill specular firefly noise!)
    n_cp = _fbm(size, 8, 4, 204)
    brush_cp = _aniso_brush(size, 214, horizontal=True)
    h = n_cp * 0.45 + brush_cp * 0.35 + f_bs * 0.20
    alb = _mix_rgb((172, 108, 66), (218, 146, 88), np.clip(n_cp * 0.65 + brush_cp * 0.35, 0, 1))
    rgh = np.clip(0.42 + (1.0 - n_cp) * 0.06 + (1.0 - brush_cp) * 0.02, 0.42, 0.50)
    tex["weathered_copper"] = _make_set(out_dir, "weathered_copper", alb, rgh, h, 0.7)

    n_fb = _fbm(size, 8, 4, 205)
    brk = _block_grid_mask(size, 8, 4, mortar_px=3, stagger=True)
    h = brk * 0.7 + n_fb * 0.3
    alb = _mix_rgb((118, 72, 58), (164, 98, 74), np.clip(n_fb * 0.7 + brk * 0.3, 0, 1))
    alb *= (0.72 + 0.28 * brk[..., None])
    rgh = np.clip(0.68 + (1.0 - brk) * 0.18, 0.56, 0.90)
    tex["forge_brick"] = _make_set(out_dir, "forge_brick", alb, rgh, h, 2.5)

    # ------------------------------------------------------------------
    # Theme C: crimson_jade_pagoda
    # ------------------------------------------------------------------
    n_vm = _fbm(size, 8, 4, 301)
    h = n_vm * 0.35 + fine * 0.15
    alb = _mix_rgb((168, 42, 38), (206, 62, 52), n_vm)
    rgh = np.clip(0.44 + (n_vm - 0.5) * 0.10, 0.38, 0.56)
    tex["vermilion_lacquer"] = _make_set(out_dir, "vermilion_lacquer", alb, rgh, h, 0.9)

    n_jd = _fbm(size, 10, 4, 302)
    wave = 0.5 + 0.5 * np.sin(np.linspace(0, 24 * math.pi, size)[None, :])
    row_m = _block_grid_mask(size, 8, 12, mortar_px=2, stagger=False)
    h = wave * 0.50 + row_m * 0.35 + n_jd * 0.15
    alb = _mix_rgb((40, 118, 102), (76, 162, 138), np.clip(n_jd * 0.5 + wave * 0.5, 0, 1))
    alb *= (0.78 + 0.22 * row_m[..., None])
    rgh = np.clip(0.50 + (1.0 - wave) * 0.14, 0.45, 0.70)
    tex["jade_tile"] = _make_set(out_dir, "jade_tile", alb, rgh, h, 2.2)

    n_tc = _fbm(size, 6, 4, 303)
    tc_m = _block_grid_mask(size, 6, 6, mortar_px=3, stagger=True)
    h = tc_m * 0.6 + n_tc * 0.3 + fine * 0.1
    alb = _mix_rgb((166, 116, 94), (206, 148, 122), np.clip(n_tc * 0.65 + fine * 0.35, 0, 1))
    alb *= (0.78 + 0.22 * tc_m[..., None])
    rgh = np.clip(0.62 + (1.0 - tc_m) * 0.20, 0.52, 0.86)
    tex["terracotta_courtyard"] = _make_set(out_dir, "terracotta_courtyard", alb, rgh, h, 2.2)

    # R4 Dark timber: crisp plank seams + fine wood grain (no blurry horizontal stretching!)
    n_dt = _fbm(size, 8, 4, 304)
    grain_fine = _aniso_brush(size, 314, horizontal=True)
    plank_m = _block_grid_mask(size, 8, 1, mortar_px=3, stagger=False)
    row_id = np.arange(size)[:, None] // (size // 8)
    rng_p = np.random.default_rng(315)
    plank_tint = rng_p.uniform(0.88, 1.12, size=8)[row_id]
    h = plank_m * 0.62 + grain_fine * 0.26 + n_dt * 0.12
    alb = _mix_rgb((74, 52, 40), (112, 80, 60), np.clip(grain_fine * 0.55 + n_dt * 0.45, 0, 1))
    alb = np.clip(alb * plank_tint[..., None] * (0.74 + 0.26 * plank_m[..., None]), 0, 1)
    rgh = np.clip(0.58 + (1.0 - plank_m) * 0.18 + (1.0 - grain_fine) * 0.08, 0.48, 0.82)
    tex["dark_timber"] = _make_set(out_dir, "dark_timber", alb, rgh, h, 1.9)

    n_gr = _fbm(size, 10, 4, 305)
    f_gr = _fbm(size, 32, 3, 306)
    h = n_gr * 0.6 + f_gr * 0.4
    alb = _mix_rgb((148, 146, 144), (186, 182, 178), np.clip(n_gr * 0.6 + f_gr * 0.4, 0, 1))
    rgh = np.clip(0.64 + (f_gr - 0.5) * 0.16, 0.52, 0.84)
    tex["carved_granite"] = _make_set(out_dir, "carved_granite", alb, rgh, h, 2.0)

    # Gold trim (softened satin roughness 0.35 - 0.46)
    n_gl = _fbm(size, 8, 3, 307)
    brush_gl = _aniso_brush(size, 317, horizontal=True)
    h = n_gl * 0.3 + brush_gl * 0.15 + 0.55
    alb = _mix_rgb((204, 164, 74), (238, 200, 108), np.clip(n_gl * 0.65 + brush_gl * 0.35, 0, 1))
    rgh = np.clip(0.36 + (1.0 - n_gl) * 0.08, 0.35, 0.46)
    tex["gold_trim"] = _make_set(out_dir, "gold_trim", alb, rgh, h, 0.35)

    # R4 Warm vertical amber-to-ivory gradient for pagoda shoji & paper lanterns (no flat yellow quads!)
    v_grad = np.linspace(0.0, 1.0, size)[:, None]  # 0=top (warm ivory), 1=bottom (deep amber)
    n_sh = _fbm(size, 12, 3, 321)
    # Soft paper fiber + slight vertical glow curve
    t_sh = np.clip(np.power(v_grad, 0.85) * 0.82 + (n_sh - 0.5) * 0.16, 0.0, 1.0)
    alb_sh = _mix_rgb((252, 238, 198), (228, 146, 56), t_sh)
    rgh_sh = np.full((size, size), 0.72, dtype=np.float64)
    h_sh = 0.5 + (n_sh - 0.5) * 0.08
    tex["shoji_lantern"] = _make_set(out_dir, "shoji_lantern", alb_sh, rgh_sh, h_sh, 0.15)

    return tex


def composite_sky_and_save_jpg(rgba_png_path: str, out_jpg_path: str,
                               horizon_rgb: tuple, zenith_rgb: tuple,
                               seed: int = 42, quality: int = 94) -> dict:
    """Composite transparent RGBA render over float64 gradient sky with 1-LSB triangular dithering."""
    fg_img = Image.open(rgba_png_path).convert("RGBA")
    w, h = fg_img.size
    fg = np.asarray(fg_img, dtype=np.float64) / 255.0
    rgb_fg = fg[..., :3]
    alpha = fg[..., 3:4]

    t = np.linspace(0.0, 1.0, h, dtype=np.float64)[:, None, None]
    t_curve = np.power(t, 0.88)
    zen = np.array(zenith_rgb, dtype=np.float64)[None, None, :] / 255.0
    hor = np.array(horizon_rgb, dtype=np.float64)[None, None, :] / 255.0
    bg = zen * (1.0 - t_curve) + hor * t_curve
    bg = np.broadcast_to(bg, (h, w, 3)).copy()

    comp = rgb_fg * alpha + bg * (1.0 - alpha)

    rng = np.random.default_rng(seed)
    dither = (rng.random((h, w, 3)) + rng.random((h, w, 3)) - 1.0) * (1.0 / 255.0)
    comp_d = np.clip(comp + dither, 0.0, 1.0)
    out_u8 = np.rint(comp_d * 255.0).astype(np.uint8)

    out_img = Image.fromarray(out_u8, mode="RGB")
    out_img.save(out_jpg_path, format="JPEG", quality=quality, progressive=True, subsampling=0)
    return {
        "width": w,
        "height": h,
        "mean_std": float(np.std(out_u8)),
        "size_bytes": os.path.getsize(out_jpg_path),
    }
