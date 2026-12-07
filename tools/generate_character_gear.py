#!/usr/bin/env python3
"""
Generate sculpted 3D BoneAttachment3D headgear and armor gear (.gltf) matching
the 6 signature Sri Lankan characters from the reference design sheet.
Coordinates calibrated directly to henry_soldier Head_6 and Chest_8 bone frames:
  Head_6 local: center (HCX=+0.018, y=0.111, HCZ=-0.036), eyes y=0.088 z=-0.142, brow y=0.125, crown y=+0.214
  Chest_8 local: torso center x=+0.005, torso y=+0.03..+0.24, front z=-0.130, hip belt y=-0.19..-0.23
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_builder import GLBScene, MeshBuilder

TEX_DIR = "/www/wwwroot/mulleriya/godot_client/assets/textures"
OUT_DIR = "/www/wwwroot/mulleriya/godot_client/assets/models/gear"

HCX = 0.018
HCZ = -0.036
CCX = 0.005


def gear_mats(s: GLBScene):
    return {
        "dark_metal": s.add_pbr_material("dark_metal", base_color=(0.09, 0.10, 0.13, 1.0), metallic=0.6, roughness=0.36),
        "hood_black": s.add_pbr_material("hood_black", base_color=(0.07, 0.08, 0.10, 1.0), metallic=0.04, roughness=0.72),
        "gold": s.add_pbr_material("gold", base_color=(0.94, 0.74, 0.18, 1.0), metallic=0.85, roughness=0.26),
        "crimson": s.add_pbr_material("crimson", base_color=(0.38, 0.04, 0.08, 1.0), metallic=0.20, roughness=0.44),
        "red_bright": s.add_pbr_material("red_bright", base_color=(0.78, 0.08, 0.10, 1.0), metallic=0.10, roughness=0.40),
        "orange_flame": s.add_pbr_material("orange_flame", base_color=(0.96, 0.42, 0.05, 1.0), metallic=0.05, roughness=0.42),
        "yellow_bright": s.add_pbr_material("yellow_bright", base_color=(0.96, 0.78, 0.10, 1.0), metallic=0.05, roughness=0.42),
        "white": s.add_pbr_material("white", base_color=(0.96, 0.96, 0.98, 1.0), metallic=0.02, roughness=0.35),
        "cyan_glow": s.add_pbr_material("cyan_glow", base_color=(0.12, 0.88, 0.96, 1.0), metallic=0.2, roughness=0.25),
        "blue": s.add_pbr_material("blue", base_color=(0.12, 0.36, 0.78, 1.0), metallic=0.08, roughness=0.48),
        "emerald": s.add_pbr_material("emerald", base_color=(0.05, 0.46, 0.30, 1.0), metallic=0.05, roughness=0.60),
        "purple": s.add_pbr_material("purple", base_color=(0.30, 0.13, 0.50, 1.0), metallic=0.05, roughness=0.58),
        "tan": s.add_pbr_material("tan", base_color=(0.56, 0.44, 0.30, 1.0), metallic=0.05, roughness=0.72),
        "visor_dark": s.add_pbr_material("visor_dark", base_color=(0.04, 0.07, 0.14, 1.0), metallic=0.92, roughness=0.10),
    }


def save(s: GLBScene, filename: str):
    path = os.path.join(OUT_DIR, filename)
    s.save_gltf(path, tex_rel_prefix="../../textures")


def build_all():
    os.makedirs(OUT_DIR, exist_ok=True)

    # 1. Shadow Lanka Tactical Headset + Boom Mic
    s = GLBScene(TEX_DIR)
    m = gear_mats(s)
    dark, cyan = MeshBuilder(), MeshBuilder()
    dark.add_sphere(HCX - 0.098, 0.092, HCZ, 0.028, 0.045, 0.042, 10, 8)
    dark.add_sphere(HCX + 0.098, 0.092, HCZ, 0.028, 0.045, 0.042, 10, 8)
    cyan.add_sphere(HCX - 0.112, 0.092, HCZ, 0.012, 0.024, 0.024, 8, 6)
    cyan.add_sphere(HCX + 0.112, 0.092, HCZ, 0.012, 0.024, 0.024, 8, 6)
    for k in range(9):
        ang = -1.35 + k * 0.3375
        dark.add_box(HCX + math.sin(ang) * 0.102, 0.116 + math.cos(ang) * 0.102, HCZ, 0.022, 0.016, 0.024)
    dark.add_box(HCX - 0.068, 0.040, HCZ - 0.060, 0.011, 0.011, 0.108)
    dark.add_sphere(HCX - 0.032, 0.036, HCZ - 0.110, 0.013, 0.011, 0.016, 6, 6)
    s.add_mesh_node("GearHeadset", [(dark, m["dark_metal"]), (cyan, m["cyan_glow"])])
    save(s, "gear_headset.gltf")

    # 2. Rajarata Nilame Helmet (Crimson + Gold Crest + Dark Visor cleanly enclosing head)
    s = GLBScene(TEX_DIR)
    m = gear_mats(s)
    crim, gold, visor = MeshBuilder(), MeshBuilder(), MeshBuilder()
    crim.add_sphere(HCX, 0.108, HCZ - 0.005, 0.110, 0.124, 0.136, 16, 12)
    crim.add_tapered_prism(HCX, 0.005, HCZ - 0.015, 0.172, 0.180, 0.188, 0.198, 0.092)
    gold.add_box(HCX, 0.218, HCZ, 0.030, 0.044, 0.205)
    gold.add_sphere(HCX - 0.106, 0.098, HCZ, 0.019, 0.034, 0.034, 8, 6)
    gold.add_sphere(HCX + 0.106, 0.098, HCZ, 0.019, 0.034, 0.034, 8, 6)
    gold.add_box(HCX, 0.138, HCZ - 0.116, 0.132, 0.014, 0.032)
    visor.add_box(HCX, 0.092, HCZ - 0.118, 0.124, 0.048, 0.036)
    s.add_mesh_node("GearNilameHelmet", [(crim, m["crimson"]), (gold, m["gold"]), (visor, m["visor_dark"])])
    save(s, "gear_nilame_helmet.gltf")

    # 3. Rajarata Nilame Armor Plates & Skirt Tassets (slim plate carrier + visible crimson/gold flared thigh tassets)
    s = GLBScene(TEX_DIR)
    m = gear_mats(s)
    crim, gold, tan, red = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()
    for sx in (-0.182, 0.182):
        crim.add_sphere(CCX + sx, 0.182, -0.025, 0.078, 0.058, 0.092, 12, 8)
        gold.add_box(CCX + sx, 0.210, -0.025, 0.090, 0.014, 0.100)
    # Slim flush tan plate carrier
    tan.add_box(CCX, 0.095, -0.100, 0.210, 0.185, 0.042)
    for sx in (-0.078, 0.078):
        tan.add_box(CCX + sx, 0.205, -0.040, 0.042, 0.032, 0.120)
    for px in (-0.066, -0.022, 0.022, 0.066):
        tan.add_box(CCX + px, 0.045, -0.128, 0.035, 0.082, 0.028)
    red.add_box(CCX, 0.145, -0.125, 0.056, 0.030, 0.010)
    gold.add_box(CCX, 0.145, -0.123, 0.066, 0.038, 0.008)
    # Prominent Nilame waist belt + flared outer hip tassets (outside thighs)
    gold.add_box(CCX, -0.175, -0.025, 0.295, 0.036, 0.235)
    tasset_panels = [
        (-0.095, -0.142, 0.082, 0.036),
        (0.0,    -0.152, 0.092, 0.036),
        (0.095,  -0.142, 0.082, 0.036),
        (-0.152, -0.035, 0.038, 0.120),
        (0.152,  -0.035, 0.038, 0.120),
    ]
    for fx, fz, bw, bd in tasset_panels:
        crim.add_tapered_prism(CCX + fx, -0.295, fz, bw, bd, bw * 1.12, bd * 1.05, 0.205)
        gold.add_box(CCX + fx, -0.392, fz, bw * 1.10, 0.016, bd * 1.08)
    s.add_mesh_node("GearNilameArmor", [(crim, m["crimson"]), (gold, m["gold"]), (tan, m["tan"]), (red, m["red_bright"])])
    save(s, "gear_nilame_armor.gltf")

    # 4. Kolam / Raksha Fiery Devil Mask (Head_6: matte black hoodie cowl + sculpted crimson demon mask + arched brows + fanned flame crown)
    s = GLBScene(TEX_DIR)
    m = gear_mats(s)
    red, orange, yellow, white, hood, dark = (
        MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()
    )
    hood.add_sphere(HCX, 0.115, HCZ + 0.012, 0.110, 0.122, 0.120, 14, 10)
    red.add_sphere(HCX, 0.096, HCZ - 0.080, 0.090, 0.095, 0.062, 14, 10)
    for sx in (-1.0, 1.0):
        ex = sx * 0.036
        yellow.add_sphere(HCX + ex, 0.106, HCZ - 0.130, 0.022, 0.020, 0.016, 10, 8)
        dark.add_sphere(HCX + ex, 0.106, HCZ - 0.143, 0.010, 0.010, 0.008, 8, 6)
        dark.add_box(HCX + sx * 0.025, 0.125, HCZ - 0.133, 0.022, 0.009, 0.014)
        dark.add_box(HCX + sx * 0.044, 0.133, HCZ - 0.130, 0.022, 0.009, 0.014)
        yellow.add_tapered_prism(HCX + sx * 0.078, 0.172, HCZ - 0.068, 0.022, 0.022, 0.005, 0.005, 0.082, rot_y=sx * 0.25)
    dark.add_box(HCX, 0.048, HCZ - 0.128, 0.082, 0.026, 0.020)
    for fx in (-0.030, -0.010, 0.010, 0.030):
        white.add_tapered_prism(HCX + fx, 0.044, HCZ - 0.137, 0.009, 0.009, 0.002, 0.002, 0.018)
    for i in range(-4, 5):
        ang = i * 0.30
        cx = HCX + math.sin(ang) * 0.122
        cy = 0.188 + math.cos(ang) * 0.056
        mb = red if abs(i) == 4 else (orange if abs(i) % 2 == 0 else yellow)
        mb.add_tapered_prism(cx, cy, HCZ - 0.048, 0.038, 0.020, 0.005, 0.008, 0.105, rot_y=ang * 0.5)
    s.add_mesh_node("GearRakshaMask", [
        (red, m["red_bright"]), (orange, m["orange_flame"]),
        (yellow, m["yellow_bright"]), (white, m["white"]),
        (hood, m["hood_black"]), (dark, m["dark_metal"]),
    ])
    save(s, "gear_raksha_mask.gltf")

    # 5. Batik Strike Cap (Head_6) + Slim Tactical Plate Carrier (Chest_8)
    s = GLBScene(TEX_DIR)
    m = gear_mats(s)
    blue, orange = MeshBuilder(), MeshBuilder()
    blue.add_sphere(HCX, 0.148, HCZ - 0.006, 0.108, 0.074, 0.132, 14, 10)
    orange.add_box(HCX, 0.134, HCZ - 0.128, 0.122, 0.013, 0.082)
    s.add_mesh_node("GearBatikCap", [(blue, m["blue"]), (orange, m["orange_flame"])])
    save(s, "gear_batik_cap.gltf")

    s = GLBScene(TEX_DIR)
    m = gear_mats(s)
    tan, blue, red, gold = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()
    tan.add_box(CCX, 0.095, -0.100, 0.210, 0.185, 0.042)
    for sx in (-0.078, 0.078):
        tan.add_box(CCX + sx, 0.205, -0.040, 0.042, 0.032, 0.120)
    for px in (-0.064, 0.0, 0.064):
        blue.add_box(CCX + px, 0.045, -0.128, 0.046, 0.082, 0.028)
    red.add_box(CCX, 0.145, -0.125, 0.056, 0.030, 0.010)
    gold.add_box(CCX, 0.145, -0.123, 0.066, 0.038, 0.008)
    s.add_mesh_node("GearTacticalVest", [(tan, m["tan"]), (blue, m["blue"]), (red, m["red_bright"]), (gold, m["gold"])])
    save(s, "gear_tactical_vest.gltf")

    # 6. Kandurata Highland Winter Parka Hood (clean seamless emerald outer hood covering hair + smooth dark-purple neck collar)
    s = GLBScene(TEX_DIR)
    m = gear_mats(s)
    emerald, purp = MeshBuilder(), MeshBuilder()
    emerald.add_sphere(HCX, 0.132, HCZ + 0.006, 0.114, 0.114, 0.132, 16, 12)
    emerald.add_box(HCX, 0.190, HCZ - 0.068, 0.155, 0.045, 0.070)
    for sx in (-0.095, 0.095):
        emerald.add_box(HCX + sx, 0.105, HCZ - 0.035, 0.026, 0.155, 0.085)
    purp.add_cylinder(HCX, -0.022, HCZ + 0.005, 0.080, 0.090, 0.048, segments=14)
    s.add_mesh_node("GearHighlandHood", [(emerald, m["emerald"]), (purp, m["purple"])])
    save(s, "gear_highland_hood.gltf")

    # 7. Tuk-Tuk Crew Panel Cap + Sleek Sporty Wraparound Sunglasses aligned cleanly on eyes
    s = GLBScene(TEX_DIR)
    m = gear_mats(s)
    red, blue, yellow, visor = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()
    red.add_sphere(HCX, 0.148, HCZ - 0.006, 0.108, 0.074, 0.132, 14, 10)
    blue.add_box(HCX, 0.134, HCZ - 0.130, 0.124, 0.013, 0.084)
    yellow.add_box(HCX, 0.172, HCZ - 0.114, 0.052, 0.034, 0.018)
    visor.add_box(HCX, 0.088, HCZ - 0.132, 0.128, 0.032, 0.030)
    s.add_mesh_node("GearCrewCapShades", [(red, m["red_bright"]), (blue, m["blue"]), (yellow, m["yellow_bright"]), (visor, m["visor_dark"])])
    save(s, "gear_crew_cap_shades.gltf")

    print("Generated 8 refined modular 3D character gear pieces in", OUT_DIR)


if __name__ == "__main__":
    build_all()
