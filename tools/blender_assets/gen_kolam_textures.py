#!/usr/bin/env python3
"""Generate procedural PBR textures (Albedo + True RGB Tangent-Space Normal Maps) for the Kolam character."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(__file__), "textures")
os.makedirs(OUT_DIR, exist_ok=True)


def save_img(arr: np.ndarray, name: str) -> str:
    path = os.path.join(OUT_DIR, name)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(path, optimize=True)
    return path


def height_to_normal(height: np.ndarray, strength: float = 1.0) -> np.ndarray:
    """Convert a float32 heightmap (0..255) into a valid glTF RGB tangent-space normal map."""
    h = height.astype(np.float32) / 255.0
    # Periodic central differences
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(h)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    nx /= norm
    ny /= norm
    nz /= norm
    rgb = np.stack([(nx * 0.5 + 0.5) * 255.0, (ny * 0.5 + 0.5) * 255.0, (nz * 0.5 + 0.5) * 255.0], axis=-1)
    return rgb


def gen_fleece_textures(size: int = 256) -> None:
    rng = np.random.default_rng(42)
    yy, xx = np.mgrid[0:size, 0:size]
    knit = np.sin(xx * 0.75 + yy * 0.35) * 2.5 + np.sin(yy * 0.85) * 2.0
    noise = rng.normal(0, 2.8, (size, size))
    low_freq = np.array(Image.fromarray(rng.integers(0, 255, (48, 48), dtype=np.uint8)).resize((size, size), Image.BILINEAR), dtype=np.float32)
    mottle = (low_freq - 128.0) * 0.05

    base_r = 38.0 + knit + noise + mottle
    base_g = 41.0 + knit + noise + mottle
    base_b = 48.0 + knit + noise + mottle * 1.1
    save_img(np.stack([base_r, base_g, base_b], axis=-1), "hoodie_fleece_albedo.png")

    h_map = 128.0 + knit * 3.5 + noise * 1.8
    save_img(height_to_normal(h_map, strength=1.2), "hoodie_fleece_normal.png")


def gen_cargo_textures(size: int = 256) -> None:
    rng = np.random.default_rng(77)
    yy, xx = np.mgrid[0:size, 0:size]
    grid_x = np.cos(xx * 0.9) * 3.0
    grid_y = np.cos(yy * 0.9) * 3.0
    noise = rng.normal(0, 2.2, (size, size))

    val = 34.0 + grid_x + grid_y + noise
    save_img(np.stack([val, val + 3.0, val + 8.0], axis=-1), "cargo_ripstop_albedo.png")

    h_map = 128.0 + (grid_x + grid_y) * 3.0 + noise * 1.5
    save_img(height_to_normal(h_map, strength=1.4), "cargo_ripstop_normal.png")


def gen_wood_mask_textures(size: int = 384) -> None:
    rng = np.random.default_rng(108)
    yy, xx = np.mgrid[0:size, 0:size]
    warp = np.sin(yy * 0.04) * 7.0 + np.sin(xx * 0.08 + yy * 0.02) * 3.5
    grain = np.sin((xx + warp) * 0.30) * 12.0 + np.sin((xx + warp) * 0.75) * 5.0
    fine = rng.normal(0, 2.0, (size, size))

    r = 192.0 + grain * 0.75 + fine
    g = 52.0 + grain * 0.45 + fine
    b = 32.0 + grain * 0.25 + fine
    save_img(np.stack([r, g, b], axis=-1), "mask_wood_red_albedo.png")

    t = 1.0 - (yy / float(size - 1))
    fr = 228.0 + 25.0 * t + grain * 0.55 + fine
    fg = 72.0 + 135.0 * t + grain * 0.45 + fine
    fb = 18.0 + 28.0 * t + grain * 0.20 + fine
    save_img(np.stack([fr, fg, fb], axis=-1), "mask_flame_albedo.png")

    h_map = 128.0 + grain * 2.5 + fine
    save_img(height_to_normal(h_map, strength=1.1), "mask_wood_normal.png")


def gen_ear_disc_texture(size: int = 384) -> None:
    img = Image.new("RGB", (size, size), (218, 128, 32))
    dr = ImageDraw.Draw(img)
    cx = cy = size // 2
    for i in range(16):
        ang = i * (2 * np.pi / 16)
        px = cx + np.cos(ang) * size * 0.34
        py = cy + np.sin(ang) * size * 0.34
        r = size * 0.095
        dr.ellipse([px - r, py - r, px + r, py + r], fill=(246, 224, 170), outline=(92, 24, 16), width=3)
    dr.ellipse([cx - size * 0.26, cy - size * 0.26, cx + size * 0.26, cy + size * 0.26], fill=(208, 66, 28), outline=(245, 198, 64), width=6)
    for i in range(12):
        ang = i * (2 * np.pi / 12)
        px = cx + np.cos(ang) * size * 0.17
        py = cy + np.sin(ang) * size * 0.17
        r = size * 0.045
        dr.ellipse([px - r, py - r, px + r, py + r], fill=(245, 196, 62), outline=(92, 24, 16), width=2)
    dr.ellipse([cx - size * 0.10, cy - size * 0.10, cx + size * 0.10, cy + size * 0.10], fill=(182, 28, 22), outline=(248, 212, 84), width=4)
    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    img.save(os.path.join(OUT_DIR, "ear_mandala_albedo.png"), optimize=True)


def gen_skin_and_leather(size: int = 256) -> None:
    rng = np.random.default_rng(19)
    pores = rng.normal(0, 2.5, (size, size))
    skin = np.stack([166.0 + pores, 108.0 + pores * 0.8, 78.0 + pores * 0.7], axis=-1)
    save_img(skin, "skin_albedo.png")

    pebble = np.array(Image.fromarray(rng.integers(100, 156, (96, 96), dtype=np.uint8)).resize((size, size), Image.BILINEAR), dtype=np.float32)
    save_img(height_to_normal(pebble, strength=1.0), "leather_normal.png")


if __name__ == "__main__":
    gen_fleece_textures(256)
    gen_cargo_textures(256)
    gen_wood_mask_textures(384)
    gen_ear_disc_texture(384)
    gen_skin_and_leather(256)
    print("Generated Albedo + True RGB Tangent Normal Maps in:", OUT_DIR)
