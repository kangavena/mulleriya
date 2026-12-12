#!/usr/bin/env python3
"""Generate compact, realistic PBR Albedo + True RGB Tangent-Space Normal Maps for Western Province landmarks."""
import os
import numpy as np
from PIL import Image, ImageDraw

OUT_DIR = os.path.join(os.path.dirname(__file__), "textures_western")
os.makedirs(OUT_DIR, exist_ok=True)


def save_img(arr: np.ndarray, name: str) -> None:
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, name), optimize=True)


def height_to_normal(height: np.ndarray, strength: float = 1.2) -> np.ndarray:
    h = height.astype(np.float32) / 255.0
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(h)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    return np.stack([(nx / norm * 0.5 + 0.5) * 255, (ny / norm * 0.5 + 0.5) * 255, (nz / norm * 0.5 + 0.5) * 255], axis=-1)


def gen_all(size: int = 256):
    rng = np.random.default_rng(2026)
    yy, xx = np.mgrid[0:size, 0:size]

    # 1. Cargills Red Brick & White Mortar Courses
    row_h, col_w = 16, 32
    row = yy // row_h
    off_x = (xx + (row % 2) * (col_w // 2)) % col_w
    mortar = ((yy % row_h) < 2) | (off_x < 2)
    noise = rng.normal(0, 7.0, (size, size))
    brick_var = rng.uniform(-14, 14, (size // row_h + 1, size // col_w + 2))[row, (xx + (row % 2) * (col_w // 2)) // col_w]
    r = np.where(mortar, 218.0, 168.0 + brick_var + noise * 0.8)
    g = np.where(mortar, 212.0, 56.0 + brick_var * 0.4 + noise * 0.5)
    b = np.where(mortar, 202.0, 44.0 + brick_var * 0.3 + noise * 0.5)
    save_img(np.stack([r, g, b], axis=-1), "cargills_brick_albedo.png")
    h_brick = np.where(mortar, 92.0, 156.0 + noise * 2.0)
    save_img(height_to_normal(h_brick, 1.4), "cargills_brick_normal.png")

    # 2. Sinhalese / Kandyan Curved Clay Roof Tiles (Terracotta & Seema Malaka Slate Blue)
    tile_w, tile_h = 16, 24
    wave = np.sin(xx * (2 * np.pi / tile_w))
    step = (yy % tile_h) / float(tile_h)
    tile_hmap = 128.0 + wave * 32.0 - (step > 0.86).astype(np.float32) * 45.0 + noise * 1.2
    shade = wave * 12.0 - (step > 0.86).astype(np.float32) * 25.0 + noise * 0.6
    # Terracotta
    save_img(np.stack([168.0 + shade, 68.0 + shade * 0.5, 42.0 + shade * 0.35], axis=-1), "terracotta_tile_albedo.png")
    # Seema Malaka Blue-Slate Roof Tile
    save_img(np.stack([42.0 + shade * 0.6, 66.0 + shade * 0.7, 98.0 + shade * 0.9], axis=-1), "slate_blue_tile_albedo.png")
    save_img(height_to_normal(tile_hmap, 1.3), "roof_tile_normal.png")

    # 3. Ceylon Granite Stone Blocks & White Lime Stucco
    blk_h, blk_w = 32, 64
    brow = yy // blk_h
    boff = (xx + (brow % 2) * (blk_w // 2)) % blk_w
    seams = ((yy % blk_h) < 2) | (boff < 2)
    gran_n = rng.normal(0, 6.0, (size, size))
    g_val = np.where(seams, 88.0, 128.0 + gran_n)
    save_img(np.stack([g_val * 0.98, g_val * 0.96, g_val * 0.93], axis=-1), "granite_albedo.png")
    save_img(height_to_normal(np.where(seams, 85.0, 145.0 + gran_n * 2.5), 1.3), "granite_normal.png")

    stucco_n = rng.normal(0, 3.0, (size, size))
    save_img(np.stack([236.0 + stucco_n, 232.0 + stucco_n, 224.0 + stucco_n], axis=-1), "white_stucco_albedo.png")
    save_img(height_to_normal(128.0 + stucco_n * 3.0, 0.8), "stucco_normal.png")

    # 4. Skyscraper Glass Curtain Wall Grid (with lit floor variation!)
    win_w, win_h = 16, 16
    mullion = ((xx % win_w) < 2) | ((yy % win_h) < 3)
    cell_seed = rng.uniform(0, 1, (size // win_h + 1, size // win_w + 1))[yy // win_h, xx // win_w]
    warm_lit = cell_seed > 0.78
    gr = np.where(mullion, 165.0, np.where(warm_lit, 210.0, 34.0 + cell_seed * 24.0))
    gg = np.where(mullion, 172.0, np.where(warm_lit, 195.0, 92.0 + cell_seed * 45.0))
    gb = np.where(mullion, 180.0, np.where(warm_lit, 140.0, 128.0 + cell_seed * 52.0))
    save_img(np.stack([gr, gg, gb], axis=-1), "curtain_glass_albedo.png")
    save_img(height_to_normal(np.where(mullion, 175.0, 110.0), 1.2), "curtain_glass_normal.png")

    # 5. Lotus Tower Facade & Teak Timber & Corrugated Metal
    rib = np.sin(xx * (2 * np.pi / 16))
    save_img(np.stack([228.0 + rib * 10.0, 74.0 + rib * 8.0, 126.0 + rib * 10.0], axis=-1), "lotus_cladding_albedo.png")
    save_img(height_to_normal(128.0 + rib * 28.0, 1.1), "corrugated_normal.png")

    wood_grain = np.sin((xx + np.sin(yy * 0.05) * 6.0) * 0.35) * 10.0 + rng.normal(0, 2.5, (size, size))
    save_img(np.stack([82.0 + wood_grain * 0.6, 48.0 + wood_grain * 0.4, 28.0 + wood_grain * 0.25], axis=-1), "teak_wood_albedo.png")
    save_img(height_to_normal(128.0 + wood_grain * 2.5, 1.0), "teak_wood_normal.png")

    tarmac = 72.0 + rng.normal(0, 5.5, (size, size))
    save_img(np.stack([tarmac, tarmac + 2.0, tarmac + 5.0], axis=-1), "tarmac_albedo.png")
    save_img(height_to_normal(128.0 + rng.normal(0, 10.0, (size, size)), 0.9), "tarmac_normal.png")


if __name__ == "__main__":
    gen_all(256)
    print("Generated all Western Province PBR textures in:", OUT_DIR)
