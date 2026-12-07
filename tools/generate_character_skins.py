#!/usr/bin/env python3
"""
Bake 6 high-detail Sri Lankan character outfit textures matched to the user's reference sheet
directly onto henry_soldier's UV atlas by mapping each UV triangle back to its 3D (x, y, z) body zones,
while preserving original fabric folds, skin tone, and seam padding.
"""

import json
import os
import struct
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt

GLTF_PATH = "/www/wwwroot/mulleriya/godot_client/assets/models/henry_soldier/scene.gltf"
BIN_PATH = "/www/wwwroot/mulleriya/godot_client/assets/models/henry_soldier/scene.bin"
BASE_TEX = "/www/wwwroot/mulleriya/godot_client/assets/models/henry_soldier/textures/tripo_mat_90f538f5_baseColor.png"
OUT_DIR = "/www/wwwroot/mulleriya/godot_client/assets/textures/characters"


def read_accessor(g, bin_data, acc_idx):
    acc = g["accessors"][acc_idx]
    bv = g["bufferViews"][acc["bufferView"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    count = acc["count"]
    ctype = acc["componentType"]
    atype = acc["type"]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[atype]
    fmt = {5126: "f", 5125: "I", 5123: "H"}[ctype]
    stride = bv.get("byteStride", ncomp * struct.calcsize(fmt))
    arr = np.zeros((count, ncomp), dtype=np.float32 if fmt == "f" else np.int64)
    for i in range(count):
        arr[i] = struct.unpack_from("<" + fmt * ncomp, bin_data, off + i * stride)
    return arr if ncomp > 1 else arr[:, 0]


def rasterize_xyz_atlas(size=1024):
    g = json.load(open(GLTF_PATH))
    bin_data = open(BIN_PATH, "rb").read()
    prim = g["meshes"][0]["primitives"][0]
    pos = read_accessor(g, bin_data, prim["attributes"]["POSITION"])
    uv = read_accessor(g, bin_data, prim["attributes"]["TEXCOORD_0"])
    idx = read_accessor(g, bin_data, prim["indices"]).reshape(-1, 3)

    xyz_map = np.zeros((size, size, 3), dtype=np.float32)
    valid = np.zeros((size, size), dtype=bool)

    px_u = uv[:, 0] * (size - 1)
    px_v = uv[:, 1] * (size - 1)

    for tri in idx:
        i0, i1, i2 = int(tri[0]), int(tri[1]), int(tri[2])
        u0, v0 = px_u[i0], px_v[i0]
        u1, v1 = px_u[i1], px_v[i1]
        u2, v2 = px_u[i2], px_v[i2]

        umin = max(0, int(np.floor(min(u0, u1, u2))))
        umax = min(size - 1, int(np.ceil(max(u0, u1, u2))))
        vmin = max(0, int(np.floor(min(v0, v1, v2))))
        vmax = min(size - 1, int(np.ceil(max(v0, v1, v2))))
        if umax < umin or vmax < vmin:
            continue

        denom = (v1 - v2) * (u0 - u2) + (u2 - u1) * (v0 - v2)
        if abs(denom) < 1e-6:
            continue

        uu, vv = np.meshgrid(np.arange(umin, umax + 1), np.arange(vmin, vmax + 1))
        w0 = ((v1 - v2) * (uu - u2) + (u2 - u1) * (vv - v2)) / denom
        w1 = ((v2 - v0) * (uu - u2) + (u0 - u2) * (vv - v2)) / denom
        w2 = 1.0 - w0 - w1
        m = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if not np.any(m):
            continue

        p_interp = (
            w0[m, None] * pos[i0]
            + w1[m, None] * pos[i1]
            + w2[m, None] * pos[i2]
        )
        ys_idx = vv[m]
        xs_idx = uu[m]
        xyz_map[ys_idx, xs_idx] = p_interp
        valid[ys_idx, xs_idx] = True

    # Nearest-neighbor gutter padding to eliminate mipmap UV bleeding seams
    _, nn_idx = distance_transform_edt(~valid, return_indices=True)
    xyz_map = xyz_map[nn_idx[0], nn_idx[1]]
    return xyz_map


def recolor_preserving_shade(base_rgb, luma, mask, target_rgb, shade_strength=0.65):
    tr = np.array(target_rgb, dtype=np.float32)
    # Normalize luma around ~0.42..1.15 so dark green vest doesn't darken bright yellow/white
    norm_l = np.clip(0.58 + (luma - np.mean(luma[mask]) if np.any(mask) else 0.0) * 1.45, 0.38, 1.18)
    shaded = tr * ((1.0 - shade_strength) + shade_strength * norm_l[..., None])
    out = base_rgb.copy()
    out[mask] = np.clip(shaded[mask], 0, 255)
    return out


def generate_all():
    os.makedirs(OUT_DIR, exist_ok=True)
    base_img = Image.open(BASE_TEX).convert("RGB")
    W, H = base_img.size
    base = np.array(base_img, dtype=np.float32)
    luma = (0.299 * base[..., 0] + 0.587 * base[..., 1] + 0.114 * base[..., 2]) / 255.0

    xyz = rasterize_xyz_atlas(W)
    X, Y, Z = xyz[..., 0], xyz[..., 1], xyz[..., 2]

    # Anatomical masks (front is -Z, back is +Z, arms extend along +/-X)
    is_boots = Y < 0.22
    is_kneepads = (Y >= 0.42) & (Y <= 0.56) & (Z < -0.02) & (np.abs(X) < 0.25)
    is_pants = (Y >= 0.22) & (Y < 0.96) & (~is_kneepads) & (np.abs(X) < 0.28)
    is_belt_waist = (Y >= 0.94) & (Y <= 1.06) & (np.abs(X) < 0.24)
    is_torso = (Y >= 1.05) & (Y <= 1.56) & (np.abs(X) <= 0.23)
    is_vest_front = is_torso & (Z < -0.06) & (Y >= 1.10) & (Y <= 1.40) & (np.abs(X) <= 0.16)
    is_backpack = is_torso & (Z > 0.11) & (Y >= 1.08) & (Y <= 1.48) & (np.abs(X) <= 0.16)
    is_sleeves = (Y >= 1.05) & (Y <= 1.56) & (np.abs(X) > 0.23) & (np.abs(X) < 0.68)
    is_forearms = (Y >= 1.05) & (Y <= 1.56) & (np.abs(X) >= 0.42) & (np.abs(X) < 0.70)
    is_gloves = (Y >= 1.05) & (Y <= 1.56) & (np.abs(X) >= 0.70)
    is_head = Y > 1.56
    is_hair = is_head & ((Y > 1.71) | (Z > 0.01))
    is_face = is_head & (~is_hair)

    # Sri Lankan warm skin tone & clothing helper
    sri_skin = np.array([186.0, 128.0, 92.0], dtype=np.float32)

    # ------------------------------------------------------------------
    # 01. SHADOW LANKA (Black tactical tee + Cyan Lanka map + Dark cargos + Bare tan forearms)
    # ------------------------------------------------------------------
    c1 = base.copy()
    c1 = recolor_preserving_shade(c1, luma, is_torso | (is_sleeves & ~is_forearms), (24, 28, 34))
    # Bare Sri Lankan forearms below short tactical t-shirt sleeves
    c1 = recolor_preserving_shade(c1, luma, is_forearms | is_face, sri_skin, 0.45)
    c1 = recolor_preserving_shade(c1, luma, is_hair | is_gloves | is_boots, (18, 20, 25))
    c1 = recolor_preserving_shade(c1, luma, is_pants | is_belt_waist, (36, 42, 52))
    c1 = recolor_preserving_shade(c1, luma, is_kneepads, (22, 24, 28))
    # Glowing cyan sleeve rings & chest Sri Lanka teardrop emblem
    cyan_ring = (np.abs(np.abs(X) - 0.41) < 0.015) & is_sleeves
    c1[cyan_ring] = [30, 225, 245]
    # Stylized cyan Sri Lanka outline silhouette on front chest
    lanka_dot = is_torso & (Z < -0.09) & (((X * 1.35) ** 2 + ((Y - 1.32) * 0.85) ** 2) < 0.0022)
    c1[lanka_dot] = [35, 230, 255]
    Image.fromarray(c1.astype(np.uint8)).save(os.path.join(OUT_DIR, "char_01_shadow.png"))

    # ------------------------------------------------------------------
    # 02. RAJARATA NILAME (Crimson-maroon & Gold Filigree Armor + Tan Plate Carrier + SL Flag)
    # ------------------------------------------------------------------
    c2 = base.copy()
    c2 = recolor_preserving_shade(c2, luma, is_torso | is_sleeves | is_gloves | is_kneepads, (118, 24, 38))
    c2 = recolor_preserving_shade(c2, luma, is_pants | is_boots, (58, 34, 28))
    c2 = recolor_preserving_shade(c2, luma, is_backpack, (95, 72, 46))
    c2 = recolor_preserving_shade(c2, luma, is_vest_front, (148, 120, 84))
    c2 = recolor_preserving_shade(c2, luma, is_head, (110, 22, 36))
    # Gold Nilame filigree borders along collar, waist sash, shoulders, & bracers
    gold_trim = (
        (is_belt_waist)
        | (is_torso & (np.abs(Y - 1.48) < 0.025))
        | (is_sleeves & ((np.abs(np.abs(X) - 0.32) < 0.02) | (np.abs(np.abs(X) - 0.66) < 0.02)))
        | (is_kneepads & (np.abs(Y - 0.54) < 0.02))
    )
    c2[gold_trim] = [235, 188, 58]
    # Mini Sri Lanka flag patch on upper chest
    sl_flag = is_torso & (Z < -0.10) & (np.abs(X) < 0.035) & (Y >= 1.38) & (Y <= 1.42)
    c2[sl_flag] = [175, 28, 38]
    Image.fromarray(c2.astype(np.uint8)).save(os.path.join(OUT_DIR, "char_02_nilame.png"))

    # ------------------------------------------------------------------
    # 03. KOLAM / RAKSHA STREET (Matte Black Hoodie + Neon Lime Strings & Straps + Purple Trim)
    # ------------------------------------------------------------------
    c3 = base.copy()
    c3 = recolor_preserving_shade(c3, luma, is_torso | is_sleeves | is_pants | is_belt_waist, (26, 30, 38))
    c3 = recolor_preserving_shade(c3, luma, is_gloves | is_kneepads, (20, 22, 28))
    c3 = recolor_preserving_shade(c3, luma, is_boots, (36, 40, 48))
    c3 = recolor_preserving_shade(c3, luma, is_head, (185, 28, 32))
    # Neon lime-green drawstrings & cargo straps
    lime = (
        (is_torso & (Z < -0.07) & (np.abs(np.abs(X) - 0.045) < 0.012) & (Y > 1.18))
        | (is_pants & (np.abs(np.abs(X) - 0.14) < 0.016) & (Y > 0.55) & (Y < 0.90))
        | ((Y >= 0.21) & (Y <= 0.25) & (np.abs(X) < 0.26))
        | (is_boots & (Y < 0.06))
    )
    purple = (
        (is_sleeves & (np.abs(np.abs(X) - 0.42) < 0.025))
        | (is_torso & (Z < -0.07) & (np.abs(X) < 0.08) & (Y > 1.24) & (Y < 1.27))
    )
    c3[lime] = [132, 245, 42]
    c3[purple] = [148, 52, 220]
    Image.fromarray(c3.astype(np.uint8)).save(os.path.join(OUT_DIR, "char_03_raksha.png"))

    # ------------------------------------------------------------------
    # 04. BATIK STRIKE (Blue & Orange Sri Lankan Batik Camo + Coyote Vest)
    # ------------------------------------------------------------------
    c4 = base.copy()
    batik_wave = np.sin(X * 38.0 + np.cos(Y * 26.0) * 2.2) + np.cos((Y + Z) * 32.0)
    is_orange = batik_wave > 0.45
    is_white_line = (batik_wave > 0.22) & (batik_wave <= 0.45)
    camo_area = is_torso | is_sleeves | is_pants
    c4 = recolor_preserving_shade(c4, luma, camo_area & (~is_orange) & (~is_white_line), (36, 98, 168))
    c4 = recolor_preserving_shade(c4, luma, camo_area & is_orange, (226, 108, 28))
    c4 = recolor_preserving_shade(c4, luma, camo_area & is_white_line, (215, 222, 232))
    c4 = recolor_preserving_shade(c4, luma, is_vest_front | is_belt_waist | is_backpack, (132, 104, 72))
    c4 = recolor_preserving_shade(c4, luma, is_kneepads, (44, 48, 56))
    c4 = recolor_preserving_shade(c4, luma, is_boots | is_gloves, (88, 64, 46))
    c4 = recolor_preserving_shade(c4, luma, is_face, sri_skin, 0.45)
    c4 = recolor_preserving_shade(c4, luma, is_hair, (36, 98, 168))
    Image.fromarray(c4.astype(np.uint8)).save(os.path.join(OUT_DIR, "char_04_batik.png"))

    # ------------------------------------------------------------------
    # 05. KANDURATA HIGHLAND (Emerald Green + Deep Royal Purple Parka & Climbing Rig)
    # ------------------------------------------------------------------
    c5 = base.copy()
    c5 = recolor_preserving_shade(c5, luma, is_torso | is_sleeves | is_pants, (18, 152, 102))
    # Purple shoulder yoke, climbing harness chest straps, lower leg cuffs, and hood rim
    purp_zone = (
        (is_torso & (Y > 1.38))
        | (is_torso & (np.abs(np.abs(X) - 0.08) < 0.025))
        | (is_belt_waist)
        | (is_pants & (Y < 0.56))
        | is_backpack
        | is_gloves
    )
    c5 = recolor_preserving_shade(c5, luma, purp_zone, (96, 48, 148))
    c5 = recolor_preserving_shade(c5, luma, is_kneepads | is_boots, (28, 36, 42))
    c5 = recolor_preserving_shade(c5, luma, is_face, sri_skin, 0.45)
    c5 = recolor_preserving_shade(c5, luma, is_hair, (18, 138, 92))
    Image.fromarray(c5.astype(np.uint8)).save(os.path.join(OUT_DIR, "char_05_highland.png"))

    # ------------------------------------------------------------------
    # 06. TUK-TUK CREW (Canary Yellow Jacket Center + Crimson Red Sleeves + Royal Blue Cargos)
    # ------------------------------------------------------------------
    c6 = base.copy()
    c6 = recolor_preserving_shade(c6, luma, is_torso, (242, 196, 26))
    c6 = recolor_preserving_shade(c6, luma, is_sleeves | (is_torso & (Y > 1.44)), (214, 34, 42))
    c6 = recolor_preserving_shade(c6, luma, is_pants | is_belt_waist | is_kneepads | (is_sleeves & (np.abs(X) > 0.62)), (32, 92, 186))
    c6 = recolor_preserving_shade(c6, luma, is_gloves, (38, 42, 48))
    c6 = recolor_preserving_shade(c6, luma, is_boots, (225, 228, 234))
    c6 = recolor_preserving_shade(c6, luma, is_boots & (Y < 0.08), (214, 34, 42))
    c6 = recolor_preserving_shade(c6, luma, is_face, sri_skin, 0.45)
    c6 = recolor_preserving_shade(c6, luma, is_hair, (214, 34, 42))
    # Colorful crew jacket chest stripes
    c6[is_torso & (Z < -0.09) & (np.abs(X) < 0.02)] = [214, 34, 42]
    Image.fromarray(c6.astype(np.uint8)).save(os.path.join(OUT_DIR, "char_06_tuktuk.png"))

    print("Generated all 6 custom Sri Lankan character textures in", OUT_DIR)


if __name__ == "__main__":
    generate_all()
