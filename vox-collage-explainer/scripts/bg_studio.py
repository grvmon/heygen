#!/usr/bin/env python3
"""Unified procedural light-cream VOX background studio for acre&key (9:16 & 4:5/1:1/16:9).

Combines ported mechanics from installed skills:
  - bengaluru-cadastre (from vox-ank): warm paper + architectural cadastre grid + coordinate ticks
  - drafting-halftone (from acre-vox-video): cotton fiber paper + drafting scale + corner halftone dots
  - blueprint-radial (from pinterest-video): 24px grid masked softly outward + subtle terracotta arc
  - torn-newsprint (from collage + gen_art): matte grain + seeded torn kraft edge + ink registration marks
"""

from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

CREAM_BASE = (247, 242, 232)   # #F7F2E8 warm editorial ivory (Lum ~0.88)
FROST_BASE = (249, 246, 239)   # #F9F6EF
OBSIDIAN = (43, 45, 49)        # #2B2D31
TERRACOTTA = (174, 80, 50)     # #AE5032
TAUPE = (165, 152, 138)        # #A5988A
KRAFT_LIGHT = (232, 217, 195)  # #E8D9C3

PRESETS = ('bengaluru-cadastre', 'drafting-halftone', 'blueprint-radial', 'torn-newsprint')


def _paper_canvas(w: int, h: int, base=CREAM_BASE, grain_std: float = 2.6, seed: int = 42) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.full((h, w, 3), base, dtype=np.float32)
    # Soft low-frequency organic cotton tooth + subtle micro-grain
    coarse = rng.normal(0, 1.8, (max(4, h // 16), max(4, w // 16), 1)).astype(np.float32)
    coarse_up = np.asarray(Image.fromarray(np.clip(coarse[:, :, 0] + 128, 0, 255).astype(np.uint8)).resize((w, h), Image.Resampling.BILINEAR), dtype=np.float32) - 128.0
    fine = rng.normal(0, grain_std, (h, w, 1)).astype(np.float32)
    arr = arr + coarse_up[:, :, None] * 0.8 + fine
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode='RGB')


def _draw_crosshair(draw: ImageDraw.ImageDraw, cx: int, cy: int, span: int = 12, color=(155, 142, 128, 120)):
    draw.line([(cx - span, cy), (cx + span, cy)], fill=color, width=1)
    draw.line([(cx, cy - span), (cx, cy + span)], fill=color, width=1)


def _bengaluru_cadastre(w: int, h: int, seed: int = 11) -> Image.Image:
    base = _paper_canvas(w, h, FROST_BASE, seed=seed).convert('RGBA')
    ov = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # Hairline editorial margin border (keeps top-right clear)
    m = max(34, int(w * 0.035))
    d.rectangle([m, m, w - m, h - m], outline=(165, 152, 138, 70), width=2)
    # Fine architectural cadastre grid
    step = 64
    for x in range(m, w - m + 1, step):
        d.line([(x, m), (x, h - m)], fill=(43, 45, 49, 14), width=1)
    for y in range(m, h - m + 1, step):
        d.line([(m, y), (w - m, y)], fill=(43, 45, 49, 14), width=1)
    # Cadastre plot subdivision hints (bottom-left & mid-left only, top-right clear for #ak-logo)
    d.rectangle([m + 64, int(h * 0.58), m + 320, int(h * 0.84)], outline=(174, 80, 50, 32), width=2)
    d.arc([m - 90, int(h * 0.72), m + 220, int(h * 0.96)], start=270, end=20, fill=(165, 152, 138, 85), width=2)
    for cx, cy in [(m + 64, int(h * 0.22)), (m + 64, int(h * 0.84)), (w - m - 64, int(h * 0.84))]:
        _draw_crosshair(d, cx, cy, 14, (43, 45, 49, 75))
    return Image.alpha_composite(base, ov).convert('RGB')


def _drafting_halftone(w: int, h: int, seed: int = 22) -> Image.Image:
    base = _paper_canvas(w, h, CREAM_BASE, seed=seed).convert('RGBA')
    ov = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    step = 32
    for x in range(32, w - 32, step):
        d.line([(x, 0), (x, h)], fill=(43, 45, 49, 12), width=1)
    for y in range(32, h - 32, step):
        d.line([(0, y), (w, y)], fill=(43, 45, 49, 12), width=1)
    # Left ruler tick margin
    for y in range(180, h - 180, 16):
        tick_w = 22 if (y % 64 == 0) else 10
        d.line([(16, y), (16 + tick_w, y)], fill=(43, 45, 49, 45), width=1)
    # Subtle fading terracotta halftone cluster in bottom-left & very top-left corner (avoids top-right logo)
    for gx in range(36, 280, 14):
        for gy in range(36, 210, 14):
            fade = max(0.0, 1.0 - (gx / 280.0 + gy / 210.0) * 0.55)
            if fade > 0.15:
                r = 2.0 * fade + 0.8
                d.ellipse([gx - r, gy - r, gx + r, gy + r], fill=(174, 80, 50, int(65 * fade)))
    for gx in range(36, 360, 16):
        for gy in range(h - 260, h - 40, 16):
            fade = max(0.0, 1.0 - ((gx / 360.0) + ((h - gy) / 260.0)) * 0.52)
            if fade > 0.15:
                r = 2.2 * fade + 0.8
                d.ellipse([gx - r, gy - r, gx + r, gy + r], fill=(43, 45, 49, int(52 * fade)))
    return Image.alpha_composite(base, ov).convert('RGB')


def _blueprint_radial(w: int, h: int, seed: int = 33) -> Image.Image:
    base = _paper_canvas(w, h, FROST_BASE, seed=seed).convert('RGBA')
    grid = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(grid)
    step = 28
    for x in range(0, w, step):
        d.line([(x, 0), (x, h)], fill=(43, 45, 49, 26), width=1)
    for y in range(0, h, step):
        d.line([(0, y), (w, y)], fill=(43, 45, 49, 26), width=1)
    # Radial mask fade from pinterest-video
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w * 0.5) / (w * 0.48)
    ny = (yy - h * 0.5) / (h * 0.46)
    dist = np.sqrt(nx * nx + ny * ny)
    alpha_mask = np.clip((1.0 - np.clip((dist - 0.45) / 0.55, 0.0, 1.0)) * 255.0, 0, 255).astype(np.uint8)
    g_arr = np.asarray(grid)
    g_arr = g_arr.copy()
    g_arr[:, :, 3] = (g_arr[:, :, 3].astype(np.float32) * (alpha_mask / 255.0)).astype(np.uint8)
    grid_faded = Image.fromarray(g_arr, mode='RGBA')
    # Subtle terracotta sweeping stage arc below middle
    arc_ov = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ad = ImageDraw.Draw(arc_ov)
    ad.arc([-int(w * 0.25), int(h * 0.62), int(w * 0.85), int(h * 1.18)], start=200, end=330, fill=(174, 80, 50, 42), width=18)
    return Image.alpha_composite(Image.alpha_composite(base, grid_faded), arc_ov).convert('RGB')


def _torn_newsprint(w: int, h: int, seed: int = 44) -> Image.Image:
    rng = np.random.default_rng(seed)
    base = _paper_canvas(w, h, CREAM_BASE, grain_std=3.0, seed=seed).convert('RGBA')
    ov = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # Editorial inset frame + seeded torn kraft paper tear strictly in bottom-right & tiny top-left
    m = max(38, int(w * 0.04))
    d.rectangle([m, m, w - m, h - m], outline=(174, 80, 50, 55), width=2)
    # Bottom-right torn kraft accent
    pts_br = [(w, h)]
    steps = 14
    for i in range(steps + 1):
        t = i / steps
        px = w - int(w * 0.34 * (1 - t)) + int(rng.integers(-7, 8))
        py = h - int(h * 0.14 * t) + int(rng.integers(-7, 8))
        pts_br.append((px, py))
    d.polygon(pts_br, fill=KRAFT_LIGHT + (235,), outline=(185, 168, 145, 220))
    # Tiny top-left kraft accent (completely clear of top-right #ak-logo)
    pts_tl = [(0, 0)]
    for i in range(10):
        t = i / 9.0
        px = int(w * 0.22 * (1 - t)) + int(rng.integers(-5, 6))
        py = int(h * 0.09 * t) + int(rng.integers(-5, 6))
        pts_tl.append((px, py))
    d.polygon(pts_tl, fill=KRAFT_LIGHT + (230,), outline=(185, 168, 145, 210))
    return Image.alpha_composite(base, ov).convert('RGB')


def generate_bg(preset: str, out_path: Path, width: int = 1080, height: int = 1920, seed: int = 42) -> Path:
    """Generate one clean light-cream VOX background plate matching acre&key color family."""
    builders = {
        'bengaluru-cadastre': _bengaluru_cadastre,
        'drafting-halftone': _drafting_halftone,
        'blueprint-radial': _blueprint_radial,
        'torn-newsprint': _torn_newsprint,
    }
    if preset not in builders:
        raise ValueError(f'unknown bg preset {preset!r}; choose from {PRESETS}')
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    im = builders[preset](width, height, seed=seed)
    if out.suffix.lower() in ('.jpg', '.jpeg'):
        im.save(out, quality=94, subsampling=0)
    else:
        im.save(out)
    return out
