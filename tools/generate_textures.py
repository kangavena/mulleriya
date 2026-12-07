#!/usr/bin/env python3
"""
Generate seamless 512x512 PBR texture sets (Albedo + Normal + Roughness) for Mulleriya.
Ensures authentic real-world surface detail for Sri Lankan terrain, landmarks, vehicles, and troops.
"""

import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE = 512


def tileable_fbm(seed: int, base_freq: int = 4, octaves: int = 5) -> np.ndarray:
    """Periodic tileable 2D multi-octave noise using FFT-filtered or periodic trig harmonics."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE * (2.0 * np.pi)
    acc = np.zeros((SIZE, SIZE), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    for o in range(octaves):
        f = base_freq * (2 ** o)
        # Sum 4 rotated periodic wavelets per octave for rich isotropic seamless noise
        oct_v = np.zeros((SIZE, SIZE), dtype=np.float32)
        for _ in range(4):
            kx = int(rng.integers(1, max(2, f))) * int(rng.choice([-1, 1]))
            ky = int(rng.integers(1, max(2, f))) * int(rng.choice([-1, 1]))
            ph = float(rng.uniform(0, 2.0 * np.pi))
            oct_v += np.sin(kx * x + ky * y + ph)
        acc += amp * (oct_v / 4.0)
        norm += amp
        amp *= 0.52
    # Add fine micro-grain
    micro = rng.normal(0.0, 0.08, (SIZE, SIZE)).astype(np.float32)
    out = (acc / norm) * 0.5 + 0.5 + micro
    return np.clip(out, 0.0, 1.0)


def height_to_normal(height: np.ndarray, strength: float = 3.5) -> Image.Image:
    """Compute OpenGL-convention tangent-space normal map from seamless height field."""
    # Roll for seamless wrap-around gradient
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(height)
    length = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    r = np.clip((nx / length * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    g = np.clip((ny / length * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    b = np.clip((nz / length * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(np.stack([r, g, b], axis=-1), mode="RGB")


def save_pbr(out_dir: str, name: str, albedo_rgb: np.ndarray, height: np.ndarray, rough, normal_strength: float = 3.5):
    if np.ndim(rough) == 0:
        rough = np.full((SIZE, SIZE), float(rough), dtype=np.float32)
    Image.fromarray(np.clip(albedo_rgb, 0, 255).astype(np.uint8), mode="RGB").save(os.path.join(out_dir, f"{name}_albedo.png"))
    height_to_normal(height, strength=normal_strength).save(os.path.join(out_dir, f"{name}_normal.png"))
    Image.fromarray(np.clip(rough * 255.0, 0, 255).astype(np.uint8), mode="L").save(os.path.join(out_dir, f"{name}_rough.png"))


def make_brick_grid(cols: int, rows: int, mortar: float = 0.08, seed: int = 1):
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    row_f = y * rows
    row_i = np.floor(row_f).astype(int)
    row_frac = row_f - row_i
    col_f = x * cols + (row_i % 2) * 0.5
    col_i = np.floor(col_f).astype(int)
    col_frac = col_f - col_i
    in_mortar = (row_frac < mortar) | (row_frac > 1.0 - mortar * 0.5) | (col_frac < mortar * 0.5) | (col_frac > 1.0 - mortar * 0.5)
    # Per-brick deterministic shade
    rng = np.random.default_rng(seed)
    table = rng.uniform(-0.12, 0.12, (rows + 2, cols + 2))
    shade = table[row_i % rows, col_i % cols]
    return (~in_mortar).astype(np.float32), shade


def generate_all(out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    n1 = tileable_fbm(101, 5, 5)
    n2 = tileable_fbm(202, 10, 5)
    n3 = tileable_fbm(303, 18, 4)

    # 1. Rich Natural Tropical Grass (deep olive-emerald, non-neon)
    h = n1 * 0.5 + n2 * 0.35 + n3 * 0.15
    albedo = np.stack([
        38 + h * 38 + (n3 - 0.5) * 16,
        72 + h * 46 + (n2 - 0.5) * 20,
        28 + h * 20,
    ], axis=-1)
    save_pbr(out_dir, "terrain_grass", albedo, h, 0.88 - h * 0.14, 3.6)

    # 2. Rainforest Jungle Floor
    h = n2 * 0.6 + n3 * 0.4
    albedo = np.stack([
        34 + h * 36,
        74 + h * 42,
        28 + h * 20,
    ], axis=-1)
    save_pbr(out_dir, "terrain_jungle", albedo, h, 0.90 - h * 0.12, 3.6)

    # 3. Coastal Beach Sand (with wind ripple)
    y_g, x_g = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE * (2.0 * np.pi)
    ripple = np.sin(y_g * 22.0 + n1 * 3.2) * 0.5 + 0.5
    h = ripple * 0.45 + n3 * 0.55
    albedo = np.stack([
        198 + h * 36,
        176 + h * 32,
        132 + h * 26,
    ], axis=-1)
    save_pbr(out_dir, "terrain_sand", albedo, h, 0.88 - h * 0.1, 2.4)

    # 4. Highland & Coastal Granite Rock
    h = np.abs(n1 - 0.5) * 1.45 + n2 * 0.5 + n3 * 0.25
    h = np.clip(h, 0, 1)
    albedo = np.stack([
        64 + h * 48,
        58 + h * 44,
        52 + h * 40,
    ], axis=-1)
    save_pbr(out_dir, "terrain_rock", albedo, h, 0.84 - h * 0.22, 6.0)

    # 5. Paved Asphalt Road
    h = n3 * 0.7 + n2 * 0.3
    albedo = np.stack([
        48 + h * 26,
        50 + h * 26,
        54 + h * 26,
    ], axis=-1)
    save_pbr(out_dir, "terrain_asphalt", albedo, h, 0.78 - h * 0.12, 3.0)

    # 6. Colombo Kotuwa Red Colonial Brick
    brick, bshade = make_brick_grid(8, 16, 0.11, seed=11)
    h = brick * (0.75 + bshade + (n3 - 0.5) * 0.2) + (1.0 - brick) * 0.22
    brick_rgb = np.stack([
        158 + bshade * 120 + (n2 - 0.5) * 28,
        62 + bshade * 55 + (n2 - 0.5) * 16,
        46 + bshade * 40,
    ], axis=-1)
    mortar_rgb = np.stack([206 + n3 * 22, 198 + n3 * 20, 184 + n3 * 18], axis=-1)
    albedo = brick[..., None] * brick_rgb + (1.0 - brick[..., None]) * mortar_rgb
    save_pbr(out_dir, "colonial_brick", albedo, h, 0.85 - brick * 0.1, 4.5)

    # 7. Galle & Jaffna Coral Fort Stone
    stone, sshade = make_brick_grid(5, 8, 0.09, seed=22)
    moss = np.clip((n1 - 0.56) * 2.5, 0.0, 0.65)
    h = stone * (0.72 + sshade + n3 * 0.22) + (1.0 - stone) * 0.18
    stone_rgb = np.stack([
        166 + sshade * 110 - moss * 75 + (n2 - 0.5) * 25,
        154 + sshade * 100 - moss * 30 + (n2 - 0.5) * 25,
        130 + sshade * 85 - moss * 70,
    ], axis=-1)
    mortar_rgb = np.stack([112 + n3 * 25, 108 + n3 * 22, 95 + n3 * 18], axis=-1)
    albedo = stone[..., None] * stone_rgb + (1.0 - stone[..., None]) * mortar_rgb
    save_pbr(out_dir, "coral_fort_stone", albedo, h, 0.90 - stone * 0.08, 5.4)

    # 8. Sinhalese Terracotta Clay Roof Tiles (Ulu)
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    tile_wave = np.sin(x * 2.0 * np.pi * 16.0) * 0.5 + 0.5
    row_step = 1.0 - (y * 12.0 % 1.0) * 0.55
    h = np.clip(tile_wave * 0.55 + row_step * 0.45 + (n3 - 0.5) * 0.12, 0, 1)
    albedo = np.stack([
        152 + h * 58 - (1.0 - row_step) * 30,
        74 + h * 34 - (1.0 - row_step) * 18,
        42 + h * 20,
    ], axis=-1)
    save_pbr(out_dir, "terracotta_roof", albedo, h, 0.72, 4.2)

    # 9. Tropical Stucco Plaster (Temples / Libraries / Heritage)
    h = n1 * 0.4 + n2 * 0.4 + n3 * 0.2
    albedo = np.stack([
        228 + (h - 0.5) * 26,
        222 + (h - 0.5) * 26,
        208 + (h - 0.5) * 26,
    ], axis=-1)
    save_pbr(out_dir, "stucco_plaster", albedo, h, 0.84, 2.2)

    # 10. Corrugated Port Container Steel
    rib = np.sin(x * 2.0 * np.pi * 24.0) * 0.5 + 0.5
    h = rib * 0.85 + n3 * 0.15
    albedo = np.stack([
        42 + h * 32 + (n1 - 0.5) * 18,
        96 + h * 40 + (n1 - 0.5) * 18,
        136 + h * 46,
    ], axis=-1)
    save_pbr(out_dir, "corrugated_steel", albedo, h, 0.42 + n2 * 0.18, 4.0)

    # 11. Teak / Jak Tropical Timber
    plank_idx = np.floor(y * 8.0).astype(int)
    seam = ((y * 8.0) % 1.0 < 0.05).astype(np.float32)
    grain = np.sin(x * 2.0 * np.pi * 3.0 + n2 * 8.0 + plank_idx * 1.7) * 0.5 + 0.5
    h = (1.0 - seam) * (0.4 + grain * 0.5 + n3 * 0.1)
    albedo = np.stack([
        (110 + grain * 48) * (1.0 - seam * 0.65),
        (72 + grain * 32) * (1.0 - seam * 0.65),
        (42 + grain * 18) * (1.0 - seam * 0.65),
    ], axis=-1)
    save_pbr(out_dir, "wood_timber", albedo, h, 0.76 - grain * 0.12, 3.2)

    # 12. Palm Trunk Bark (Coconut & Palmyra)
    ring = ((y * 18.0 + np.sin(x * 6.283) * 0.3) % 1.0)
    h = ring * 0.65 + n3 * 0.35
    albedo = np.stack([
        98 + h * 42,
        82 + h * 36,
        66 + h * 28,
    ], axis=-1)
    save_pbr(out_dir, "palm_bark", albedo, h, 0.90, 4.8)

    # 13. Tropical Foliage / Palm Fronds (deep tropical emerald)
    vein = np.abs(np.sin((x + y * 0.25) * 2.0 * np.pi * 18.0))
    h = vein * 0.55 + n2 * 0.45
    albedo = np.stack([
        28 + h * 30,
        82 + h * 46,
        24 + h * 18,
    ], axis=-1)
    save_pbr(out_dir, "palm_frond", albedo, h, 0.56, 3.4)

    # 14. Tactical Tropical Camo (Player & Soldier Armor)
    c_blob = tileable_fbm(555, 6, 4)
    camo = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    m0 = c_blob < 0.38
    m1 = (c_blob >= 0.38) & (c_blob < 0.58)
    m2 = (c_blob >= 0.58) & (c_blob < 0.76)
    m3 = c_blob >= 0.76
    camo[m0] = [44, 62, 38]     # Jungle olive
    camo[m1] = [68, 86, 52]     # Moss green
    camo[m2] = [108, 92, 64]    # Khaki tan
    camo[m3] = [32, 36, 30]     # Charcoal
    weave = (np.sin(x * 6.283 * 90) * np.sin(y * 6.283 * 90)) * 6.0
    camo += weave[..., None]
    save_pbr(out_dir, "camo_tactical", camo, n3 * 0.6 + c_blob * 0.4, 0.82, 2.0)

    # 15. Lotus Tower Metallic Petal Cladding
    panel_x = ((x * 10.0) % 1.0 < 0.04)
    panel_y = ((y * 14.0) % 1.0 < 0.04)
    seam = (panel_x | panel_y).astype(np.float32)
    h = (1.0 - seam) * (0.7 + n3 * 0.2)
    albedo = np.stack([
        214 - seam * 80 + (n2 - 0.5) * 18,
        54 - seam * 20 + (n2 - 0.5) * 12,
        128 - seam * 40 + (n2 - 0.5) * 14,
    ], axis=-1)
    save_pbr(out_dir, "lotus_metal", albedo, h, 0.28 + seam * 0.4, 2.6)

    # 16. Ratnapura / Kandy / Matara Clock Dial Texture
    clk = Image.new("RGB", (SIZE, SIZE), (242, 236, 218))
    draw = ImageDraw.Draw(clk)
    cx, cy = SIZE // 2, SIZE // 2
    draw.ellipse([18, 18, SIZE - 18, SIZE - 18], outline=(38, 32, 24), width=16)
    draw.ellipse([38, 38, SIZE - 38, SIZE - 38], outline=(168, 128, 42), width=6)
    for k in range(12):
        ang = k * (2.0 * math.pi / 12.0)
        x0 = cx + math.sin(ang) * 172
        y0 = cy - math.cos(ang) * 172
        x1 = cx + math.sin(ang) * 206
        y1 = cy - math.cos(ang) * 206
        draw.line([(x0, y0), (x1, y1)], fill=(25, 25, 28), width=10 if k % 3 == 0 else 6)
    draw.line([(cx, cy), (cx + 115, cy - 65)], fill=(20, 20, 22), width=14)
    draw.line([(cx, cy), (cx - 10, cy - 165)], fill=(20, 20, 22), width=9)
    draw.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(180, 138, 40))
    clk.save(os.path.join(out_dir, "clock_face_albedo.png"))

    # 17. Water Normal Map (Tropical Ocean & Kandy Lake)
    wh = tileable_fbm(808, 7, 5) * 0.65 + tileable_fbm(909, 14, 4) * 0.35
    height_to_normal(wh, strength=4.2).save(os.path.join(out_dir, "water_normal.png"))

    # 18. Sri Lankan Vehicle Paint (Glossy Bajaj Red Tuk-Tuk)
    tt = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    tt[:, :] = [182, 20, 24]
    tt[210:245, :] = [235, 185, 32]
    tt[0:95, :] = [24, 26, 30]
    tt += (n3[..., None] - 0.5) * 8.0
    save_pbr(out_dir, "tuktuk_paint", tt, n3 * 0.2, 0.22, 1.0)

    # 19. Colombo Skyscraper Glass Facade
    wx = ((x * 12.0) % 1.0 > 0.14).astype(np.float32)
    wy = ((y * 18.0) % 1.0 > 0.22).astype(np.float32)
    win = wx * wy
    lit = ((np.sin(x * 73.0) * np.cos(y * 91.0)) > 0.25).astype(np.float32) * win
    sky_rgb = np.stack([
        34 + win * 22 + lit * 165,
        42 + win * 28 + lit * 110,
        54 + win * 34 + lit * 45,
    ], axis=-1)
    save_pbr(out_dir, "skyscraper_glass", sky_rgb, 1.0 - win * 0.3, 0.18 + (1.0 - win) * 0.5, 2.0)

    print(f"Generated 18 high-res PBR texture sets in {out_dir}")


if __name__ == "__main__":
    generate_all("/www/wwwroot/mulleriya/godot_client/assets/textures")
