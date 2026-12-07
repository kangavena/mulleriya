#!/usr/bin/env python3
"""
Generate detailed, multi-material, PBR-textured 3D models (.gltf + .bin) for Mulleriya:
- All 9 Sri Lankan provinces' iconic landmarks (Colombo Kotuwa, Galle Face, Lotus Tower,
  Galle Fort, Lighthouse, Jaffna Fort, Nallur Gopuram, Jaffna Library, Kandy Maligawa,
  Ratnapura Clock Tower, Ruwanwelisaya Stupa, Nine Arch Bridge, Sigiriya, Athugala, etc.)
- Articulated Tactical Soldier, Weapons, C-130 Transport Plane, Parachute
- Driveable Sri Lankan Vehicles (Tuk-Tuk, CTB Express Bus, Trail Bike)
- Tropical Foliage (Coconut Palm, Palmyra Palm, Rainforest Tree, Tea Bush) & Tactical Props
"""

import math
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from glb_builder import GLBScene, MeshBuilder

TEX_DIR = "/www/wwwroot/mulleriya/godot_client/assets/textures"
OUT_DIR = "/www/wwwroot/mulleriya/godot_client/assets/models"


def shared_mats(scene: GLBScene):
    return {
        "brick": scene.add_pbr_material("brick", "colonial_brick_albedo.png", "colonial_brick_normal.png", "colonial_brick_rough.png", roughness=0.82),
        "coral": scene.add_pbr_material("coral", "coral_fort_stone_albedo.png", "coral_fort_stone_normal.png", "coral_fort_stone_rough.png", roughness=0.88),
        "roof": scene.add_pbr_material("roof", "terracotta_roof_albedo.png", "terracotta_roof_normal.png", "terracotta_roof_rough.png", roughness=0.72),
        "stucco": scene.add_pbr_material("stucco", "stucco_plaster_albedo.png", "stucco_plaster_normal.png", "stucco_plaster_rough.png", roughness=0.84),
        "steel": scene.add_pbr_material("steel", "corrugated_steel_albedo.png", "corrugated_steel_normal.png", "corrugated_steel_rough.png", metallic=0.65, roughness=0.45),
        "wood": scene.add_pbr_material("wood", "wood_timber_albedo.png", "wood_timber_normal.png", "wood_timber_rough.png", roughness=0.76),
        "rock": scene.add_pbr_material("rock", "terrain_rock_albedo.png", "terrain_rock_normal.png", "terrain_rock_rough.png", roughness=0.86),
        "grass": scene.add_pbr_material("grass", "terrain_grass_albedo.png", "terrain_grass_normal.png", "terrain_grass_rough.png", roughness=0.85),
        "asphalt": scene.add_pbr_material("asphalt", "terrain_asphalt_albedo.png", "terrain_asphalt_normal.png", "terrain_asphalt_rough.png", roughness=0.78),
        "clock": scene.add_pbr_material("clock", "clock_face_albedo.png", roughness=0.35),
        "lotus": scene.add_pbr_material("lotus", "lotus_metal_albedo.png", "lotus_metal_normal.png", "lotus_metal_rough.png", metallic=0.78, roughness=0.28, emissive=(0.18, 0.04, 0.12)),
        "gold": scene.add_pbr_material("gold", base_color=(0.94, 0.76, 0.24, 1.0), metallic=0.88, roughness=0.22, emissive=(0.12, 0.08, 0.0)),
        "dark_metal": scene.add_pbr_material("dark_metal", base_color=(0.15, 0.17, 0.20, 1.0), metallic=0.82, roughness=0.34),
        "glass": scene.add_pbr_material("glass", base_color=(0.32, 0.62, 0.78, 1.0), metallic=0.15, roughness=0.12),
        "camo": scene.add_pbr_material("camo", "camo_tactical_albedo.png", "camo_tactical_normal.png", "camo_tactical_rough.png", roughness=0.82),
        "tuktuk": scene.add_pbr_material("tuktuk", "tuktuk_paint_albedo.png", "tuktuk_paint_normal.png", "tuktuk_paint_rough.png", metallic=0.35, roughness=0.36),
        "bark": scene.add_pbr_material("bark", "palm_bark_albedo.png", "palm_bark_normal.png", "palm_bark_rough.png", roughness=0.90),
        "frond": scene.add_pbr_material("frond", "palm_frond_albedo.png", "palm_frond_normal.png", "palm_frond_rough.png", roughness=0.62, double_sided=True),
        "sand": scene.add_pbr_material("sand", "terrain_sand_albedo.png", "terrain_sand_normal.png", "terrain_sand_rough.png", roughness=0.88),
        "skyglass": scene.add_pbr_material("skyglass", "skyscraper_glass_albedo.png", "skyscraper_glass_normal.png", "skyscraper_glass_rough.png", metallic=0.65, roughness=0.22, emissive=(0.14, 0.08, 0.03)),
        "red_accent": scene.add_pbr_material("red_accent", base_color=(0.76, 0.14, 0.14, 1.0), metallic=0.25, roughness=0.42),
        "blue_accent": scene.add_pbr_material("blue_accent", base_color=(0.12, 0.45, 0.85, 1.0), metallic=0.35, roughness=0.40),
        "yellow_accent": scene.add_pbr_material("yellow_accent", base_color=(0.94, 0.72, 0.12, 1.0), metallic=0.20, roughness=0.45),
        "skin": scene.add_pbr_material("skin", base_color=(0.56, 0.37, 0.26, 1.0), metallic=0.0, roughness=0.72),
    }


def save_model(scene: GLBScene, filename: str):
    scene.save_gltf(os.path.join(OUT_DIR, filename))


# ==============================================================================
# 1. SRI LANKAN ICONIC LANDMARKS
# ==============================================================================

def build_kotuwa_fort():
    """Colombo Kotuwa (Fort) red-and-white colonial colonnade + market stalls."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    brick, stucco, roof, wood, clock, dark = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()

    # Main 2-story colonial hall (28m x 12m x 10m)
    brick.add_box(0, 4.5, 0, 28, 9, 10)
    # White cornice trim bands & pillars along front & back colonnade
    stucco.add_box(0, 4.4, 0, 28.5, 0.5, 10.4)
    stucco.add_box(0, 9.1, 0, 28.8, 0.6, 10.6)
    for i in range(6):
        ax = -11.5 + i * 4.6
        # Arched front arcade veranda
        stucco.add_arch_span(ax, 0, 6.2, 4.4, 4.4, 1.2, 1.5, rot_y=0.0)
        stucco.add_arch_span(ax, 4.5, 6.2, 4.4, 4.2, 1.0, 1.4, rot_y=0.0)
    # Veranda roof slab
    roof.add_tapered_prism(0, 9.2, 0.5, 30.0, 13.5, 22.0, 4.0, 3.8)
    # Central Kotuwa Clock Turret
    brick.add_box(0, 13.5, 0, 5.0, 7.0, 5.0)
    stucco.add_box(0, 17.2, 0, 5.5, 0.6, 5.5)
    roof.add_tapered_prism(0, 17.5, 0, 5.6, 5.6, 0.4, 0.4, 3.6)
    # 4 Clock Dials
    for ang in (0, math.pi * 0.5, math.pi, math.pi * 1.5):
        cx = math.sin(ang) * 2.58
        cz = math.cos(ang) * 2.58
        clock.add_clock_disc(cx, 15.2, cz, 1.15, rot_y=ang)
    # Surrounding Kotuwa street market stalls & tactical cover crates
    for sx, sz in [(-18, 12), (-10, 14), (11, 14), (18, 11)]:
        wood.add_box(sx, 1.2, sz, 4.2, 2.4, 3.0)
        roof.add_tapered_prism(sx, 2.5, sz, 4.8, 3.6, 1.0, 1.0, 1.1)
    dark.add_box(-6, 0.65, 11, 2.8, 1.3, 1.1)
    dark.add_box(6, 0.65, 11, 2.8, 1.3, 1.1)

    s.add_mesh_node("KotuwaFort", [
        (brick, m["brick"]), (stucco, m["stucco"]), (roof, m["roof"]),
        (wood, m["wood"]), (clock, m["clock"]), (dark, m["dark_metal"]),
    ])
    save_model(s, "kotuwa_fort_building.gltf")


def build_galle_face():
    """Galle Face Green coastal promenade, sea balustrade, pavilion & flagpoles."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    coral, grass, roof, stucco, steel, gold = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()

    # Coastal raised lawn & sea-wall promenade
    grass.add_box(0, 0.4, 0, 38, 0.8, 22)
    coral.add_box(0, 1.1, -11.5, 40, 2.2, 2.2)
    for px in range(-18, 20, 4):
        stucco.add_box(px, 2.5, -11.5, 0.8, 0.9, 1.2)
    # Grand Galle Face Pavilion Gazebo
    stucco.add_box(0, 0.8, 2, 11, 0.6, 11)
    for cx, cz in [(-4.2, -2.2), (4.2, -2.2), (-4.2, 6.2), (4.2, 6.2)]:
        stucco.add_cylinder(cx, 1.1, cz, 0.45, 0.4, 4.8, segments=12)
    roof.add_tapered_prism(0, 5.9, 2, 13.0, 13.0, 1.5, 1.5, 3.4)
    gold.add_cylinder(0, 9.3, 2, 0.35, 0.05, 1.6, segments=10)
    # Ceremonial Flagpoles & Street Kiosks
    for fx in (-14, 14):
        steel.add_cylinder(fx, 0.8, -6, 0.18, 0.1, 14.0, segments=10)
        gold.add_sphere(fx, 15.0, -6, 0.32, 0.32, 0.32, 10, 8)
    for kx in (-12, 12):
        coral.add_box(kx, 1.6, 8, 4.0, 2.2, 3.0)
        roof.add_tapered_prism(kx, 2.7, 8, 4.6, 3.6, 0.8, 0.8, 1.0)

    s.add_mesh_node("GalleFace", [
        (coral, m["coral"]), (grass, m["grass"]), (roof, m["roof"]),
        (stucco, m["stucco"]), (steel, m["steel"]), (gold, m["gold"]),
    ])
    save_model(s, "galle_face_promenade.gltf")


def build_lotus_tower():
    """Colombo Lotus Tower (Nelum Kuluna) — iconic blooming lotus skyscraper."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, lotus, glass, gold, dark = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()

    # Octagonal stepped podium base
    stucco.add_cylinder(0, 0, 0, 14.0, 12.5, 5.0, segments=8)
    glass.add_cylinder(0, 5.0, 0, 10.5, 9.5, 4.0, segments=8)
    # Tapered concrete stem (72m game scale!)
    stucco.add_lathe(0, 9.0, 0, [(5.2, 0), (4.1, 18), (3.4, 36), (3.2, 46)], segments=16, uv_scale=(3, 6))
    # Blooming 8-petal Lotus Crown
    lotus.add_lathe(0, 52.0, 0, [(3.3, 0), (8.2, 6.0), (9.0, 11.0), (6.5, 15.0), (2.4, 17.5)], segments=16, uv_scale=(4, 2))
    glass.add_cylinder(0, 59.0, 0, 8.6, 8.2, 3.2, segments=16)
    for p in range(8):
        ang = p * (2.0 * math.pi / 8.0)
        px = math.cos(ang) * 7.2
        pz = math.sin(ang) * 7.2
        lotus.add_tapered_prism(px, 53.0, pz, 3.6, 1.6, 2.2, 0.7, 13.0, rot_y=-ang)
    # Upper spire & golden beacon mast
    stucco.add_cylinder(0, 69.5, 0, 2.2, 0.8, 16.0, segments=12)
    gold.add_cylinder(0, 85.5, 0, 0.55, 0.1, 12.0, segments=10)
    dark.add_box(-10, 0.7, 10, 3.5, 1.4, 1.8)
    dark.add_box(10, 0.7, -10, 3.5, 1.4, 1.8)

    s.add_mesh_node("LotusTower", [
        (stucco, m["stucco"]), (lotus, m["lotus"]), (glass, m["glass"]),
        (gold, m["gold"]), (dark, m["dark_metal"]),
    ])
    save_model(s, "lotus_tower.gltf")


def build_galle_fort_bastion():
    """Galle Dutch Fort & Trinco Fort Frederick ramparts, gatehouse & watchtower."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    coral, grass, roof, stucco, wood = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()

    # Star-shaped / corner rampart enclosure with open walkable center
    coral.add_tapered_prism(0, 0, -14, 34, 6.5, 32, 4.5, 5.5)
    coral.add_tapered_prism(-15, 0, 0, 6.5, 28, 4.5, 26, 5.5)
    coral.add_tapered_prism(15, 0, 0, 6.5, 28, 4.5, 26, 5.5)
    # Front wall with grand arched Dutch Fort Gatehouse
    coral.add_arch_span(0, 0, 14, 10.0, 7.2, 5.5, 3.2)
    coral.add_tapered_prism(-10.5, 0, 14, 12, 5.5, 11, 4.0, 5.5)
    coral.add_tapered_prism(10.5, 0, 14, 12, 5.5, 11, 4.0, 5.5)
    # Rampart grass top & stone battlements
    grass.add_box(0, 5.6, -14, 30, 0.3, 3.8)
    for bx in range(-14, 16, 4):
        coral.add_box(bx, 6.3, -15.8, 2.0, 1.2, 0.9)
    # Corner Bastion Watchtower + Colonial Barracks
    coral.add_tapered_prism(14, 0, -14, 8, 8, 7, 7, 8.5)
    stucco.add_box(14, 9.8, -14, 4.5, 2.6, 4.5)
    roof.add_tapered_prism(14, 11.1, -14, 5.5, 5.5, 0.5, 0.5, 2.2)
    # Inner courtyard Dutch barracks
    stucco.add_box(-5, 2.2, -2, 12, 4.4, 7)
    roof.add_tapered_prism(-5, 4.4, -2, 13.2, 8.2, 9.5, 1.0, 2.6)
    wood.add_box(6, 0.7, 4, 2.6, 1.4, 2.6)

    s.add_mesh_node("GalleFortBastion", [
        (coral, m["coral"]), (grass, m["grass"]), (roof, m["roof"]),
        (stucco, m["stucco"]), (wood, m["wood"]),
    ])
    save_model(s, "galle_fort_bastion.gltf")


def build_lighthouse():
    """Galle Lighthouse overlooking the southern coast."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, coral, dark, glass, gold = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()

    coral.add_cylinder(0, 0, 0, 6.5, 5.8, 3.0, segments=16)
    stucco.add_lathe(0, 3.0, 0, [(4.4, 0), (3.6, 10), (2.9, 22), (3.4, 23)], segments=20, uv_scale=(2, 4))
    dark.add_cylinder(0, 26.0, 0, 3.9, 3.9, 0.8, segments=20)
    glass.add_cylinder(0, 26.8, 0, 2.6, 2.6, 3.2, segments=16)
    gold.add_sphere(0, 28.4, 0, 1.2, 1.2, 1.2, 12, 8)
    dark.add_lathe(0, 30.0, 0, [(3.0, 0), (2.2, 1.5), (0.3, 3.2)], segments=16)
    stucco.add_box(-7, 2.0, 0, 6.5, 4.0, 6.0)

    s.add_mesh_node("Lighthouse", [
        (stucco, m["stucco"]), (coral, m["coral"]), (dark, m["dark_metal"]),
        (glass, m["glass"]), (gold, m["gold"]),
    ])
    save_model(s, "lighthouse.gltf")


def build_jaffna_fort():
    """Jaffna Dutch Fort coral ramparts & inner colonial command hall."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    coral, grass, roof, stucco = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()

    for ang in [0, math.pi * 0.5, math.pi, math.pi * 1.5]:
        c, sn = math.cos(ang), math.sin(ang)
        if abs(ang) > 0.1:
            coral.add_tapered_prism(sn * 15, 0, c * 15, 28, 5.5, 26, 4.0, 5.0, rot_y=ang)
        else:
            coral.add_arch_span(0, 0, 15, 9.0, 6.5, 5.0, 2.8)
            coral.add_tapered_prism(-10, 0, 15, 11, 5.0, 10, 3.8, 5.0)
            coral.add_tapered_prism(10, 0, 15, 11, 5.0, 10, 3.8, 5.0)
        # Corner star bastion
        bx, bz = math.cos(ang + 0.785) * 20, math.sin(ang + 0.785) * 20
        coral.add_tapered_prism(bx, 0, bz, 8, 8, 6.5, 6.5, 5.8, rot_y=ang + 0.785)
        grass.add_box(bx, 5.9, bz, 5.8, 0.3, 5.8, rot_y=ang + 0.785)

    stucco.add_box(0, 2.4, -2, 13, 4.8, 8)
    roof.add_tapered_prism(0, 4.8, -2, 14.5, 9.2, 9.5, 1.2, 2.8)
    s.add_mesh_node("JaffnaFort", [(coral, m["coral"]), (grass, m["grass"]), (roof, m["roof"]), (stucco, m["stucco"])])
    save_model(s, "jaffna_fort.gltf")


def build_nallur_gopuram():
    """Nallur golden stepped Dravidian gopuram & striped temple courtyard."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    gold, red, stucco, roof = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()

    # Stepped perimeter walls with red & white sacred bands
    for side_z in (-14, 14):
        if side_z < 0:
            stucco.add_box(0, 1.5, side_z, 28, 3.0, 1.5)
            red.add_box(0, 2.4, side_z, 28.2, 0.8, 1.6)
        else:
            stucco.add_box(-9.5, 1.5, side_z, 9, 3.0, 1.5)
            stucco.add_box(9.5, 1.5, side_z, 9, 3.0, 1.5)
    # Main Grand Golden Gopuram Gate Tower (5 stepped tiers + vaulted kalasa crown)
    stucco.add_arch_span(0, 0, 13.5, 8.5, 6.2, 4.5, 2.6)
    for tier in range(5):
        y = 6.2 + tier * 2.4
        w = 8.4 - tier * 1.15
        d = 4.6 - tier * 0.55
        gold.add_tapered_prism(0, y, 13.5, w, d, w * 0.88, d * 0.88, 2.2)
    gold.add_cylinder(0, 18.2, 13.5, 1.4, 1.1, 1.8, segments=12, axis="x")
    for kx in (-1.2, 0.0, 1.2):
        gold.add_cylinder(kx, 20.0, 13.5, 0.28, 0.04, 1.3, segments=10)
    # Inner sanctum hall & brass Kodi Maram flagstaff
    stucco.add_box(0, 2.2, -3, 12, 4.4, 10)
    roof.add_tapered_prism(0, 4.4, -3, 13, 11, 8, 6, 2.2)
    gold.add_cylinder(0, 0, 5, 0.25, 0.14, 13.0, segments=12)

    s.add_mesh_node("NallurGopuram", [(gold, m["gold"]), (red, m["red_accent"]), (stucco, m["stucco"]), (roof, m["roof"])])
    save_model(s, "nallur_gopuram.gltf")


def build_jaffna_library():
    """Jaffna Public Library Indo-Saracenic white dome & arched verandas."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, gold, glass = MeshBuilder(), MeshBuilder(), MeshBuilder()

    stucco.add_box(0, 4.2, 0, 24, 8.4, 12)
    for i in range(5):
        stucco.add_arch_span(-8.8 + i * 4.4, 0, 6.6, 4.2, 4.6, 1.2, 1.4)
    # Central fluted dome + 4 corner cupolas
    stucco.add_cylinder(0, 8.4, 0, 5.2, 4.8, 2.5, segments=16)
    stucco.add_lathe(0, 10.9, 0, [(4.8, 0), (4.6, 2.0), (3.2, 4.2), (1.0, 5.5), (0.05, 6.2)], segments=20)
    gold.add_cylinder(0, 17.1, 0, 0.3, 0.05, 1.8, segments=10)
    for cx, cz in [(-10, -4.5), (10, -4.5), (-10, 4.5), (10, 4.5)]:
        stucco.add_cylinder(cx, 8.4, cz, 1.6, 1.4, 2.2, segments=12)
        stucco.add_sphere(cx, 11.2, cz, 1.5, 1.6, 1.5, 12, 8)
    glass.add_box(0, 4.5, 5.9, 18, 2.8, 0.2)

    s.add_mesh_node("JaffnaLibrary", [(stucco, m["stucco"]), (gold, m["gold"]), (glass, m["glass"])])
    save_model(s, "jaffna_library.gltf")


def build_kandy_maligawa():
    """Kandy Dalada Maligawa Octagonal Paththirippuwa, Golden Canopy & Walakulu Wall."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, roof, gold, wood = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()

    # Lakefront Walakulu wave stone wall
    stucco.add_box(0, 1.1, 14, 34, 2.2, 1.4)
    for wx in range(-15, 17, 3):
        stucco.add_box(wx, 2.5, 14, 1.6, 0.8, 1.5)
    # Octagonal Paththirippuwa Pavilion
    stucco.add_cylinder(-8, 0, 6, 5.5, 5.5, 3.8, segments=8)
    wood.add_cylinder(-8, 3.8, 6, 5.0, 5.0, 3.4, segments=8)
    roof.add_cylinder(-8, 7.2, 6, 6.6, 2.2, 2.8, segments=8)
    roof.add_cylinder(-8, 10.0, 6, 3.2, 0.3, 2.4, segments=8)
    gold.add_cylinder(-8, 12.4, 6, 0.35, 0.05, 1.8, segments=10)
    # Main Sacred Sanctuary & Golden Canopy
    stucco.add_box(5, 3.0, -3, 18, 6.0, 12)
    roof.add_tapered_prism(5, 6.0, -3, 20.5, 14.5, 12.0, 6.0, 3.2)
    gold.add_tapered_prism(5, 9.2, -3, 12.5, 6.5, 4.0, 1.0, 2.8)
    for px in range(-2, 13, 3):
        wood.add_cylinder(px, 0, 3.5, 0.35, 0.3, 6.0, segments=10)

    s.add_mesh_node("KandyMaligawa", [(stucco, m["stucco"]), (roof, m["roof"]), (gold, m["gold"]), (wood, m["wood"])])
    save_model(s, "kandy_maligawa.gltf")


def build_clock_tower(is_ratnapura: bool = False):
    """Sri Lankan Colonial Clock Tower (Ratnapura Clock Tower & Provincial Town Towers)."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, brick, roof, clock, gold = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()

    # Roundabout stepped stone plaza
    stucco.add_cylinder(0, 0, 0, 12.0, 11.2, 1.2, segments=20)
    # Arched clock tower base
    for ang in (0, math.pi * 0.5, math.pi, math.pi * 1.5):
        cx, cz = math.sin(ang) * 2.8, math.cos(ang) * 2.8
        brick.add_arch_span(cx, 1.2, cz, 5.6, 5.5, 1.2, 1.7, rot_y=ang)
    # Mid tower shaft
    shaft = brick if is_ratnapura else stucco
    shaft.add_box(0, 10.5, 0, 5.2, 8.0, 5.2)
    stucco.add_box(0, 14.6, 0, 5.8, 0.6, 5.8)
    # Clock belfry chamber
    stucco.add_box(0, 17.2, 0, 4.8, 4.6, 4.8)
    for ang in (0, math.pi * 0.5, math.pi, math.pi * 1.5):
        cx, cz = math.sin(ang) * 2.66, math.cos(ang) * 2.66
        clock.add_clock_disc(cx, 17.4, cz, 1.38, rot_y=ang)
    # Steep Sri Lankan terracotta spire & golden finial
    roof.add_tapered_prism(0, 19.5, 0, 5.6, 5.6, 0.35, 0.35, 4.8)
    gold.add_cylinder(0, 24.3, 0, 0.25, 0.04, 2.2, segments=10)
    # Surrounding town shops for urban street combat
    for sx, sz in [(-14, -8), (14, -8), (-14, 10), (14, 10)]:
        stucco.add_box(sx, 2.4, sz, 7.0, 4.8, 6.0)
        roof.add_tapered_prism(sx, 4.8, sz, 7.8, 6.8, 4.0, 1.0, 1.8)

    s.add_mesh_node("ClockTower", [
        (stucco, m["stucco"]), (brick, m["brick"]), (roof, m["roof"]),
        (clock, m["clock"]), (gold, m["gold"]),
    ])
    save_model(s, "ratnapura_clock_tower.gltf" if is_ratnapura else "clock_tower_plaza.gltf")


def build_stupa_complex():
    """Anuradhapura Ruwanwelisaya Great Stupa & Elephant Wall."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, coral, gold = MeshBuilder(), MeshBuilder(), MeshBuilder()

    # Salapathala Maluwa square terrace & parapet
    coral.add_box(0, 1.0, 0, 38, 2.0, 38)
    for sx in range(-18, 20, 4):
        stucco.add_box(sx, 2.4, 18.8, 2.2, 1.2, 0.9)
        stucco.add_box(sx, 2.4, -18.8, 2.2, 1.2, 0.9)
    # Three circular basal terraces (Pesa Valalu)
    stucco.add_cylinder(0, 2.0, 0, 14.5, 14.0, 1.4, segments=28)
    stucco.add_cylinder(0, 3.4, 0, 13.4, 12.9, 1.4, segments=28)
    stucco.add_cylinder(0, 4.8, 0, 12.3, 11.8, 1.4, segments=28)
    # Bubbulakara Great White Dome
    dome_prof = []
    for i in range(13):
        t = (i / 12.0) * (math.pi * 0.5)
        dome_prof.append((max(0.05, math.cos(t) * 11.6), math.sin(t) * 11.6))
    stucco.add_lathe(0, 6.2, 0, dome_prof, segments=28, uv_scale=(4, 2))
    # Hataras Kotuwa & Golden Kot Keralla Spire
    stucco.add_box(0, 18.4, 0, 4.2, 2.2, 4.2)
    gold.add_cylinder(0, 19.5, 0, 1.6, 1.6, 1.2, segments=16)
    gold.add_lathe(0, 20.7, 0, [(1.5, 0), (0.9, 3.0), (0.35, 6.0), (0.04, 7.5)], segments=16)

    s.add_mesh_node("RuwanwelisayaStupa", [(stucco, m["stucco"]), (coral, m["coral"]), (gold, m["gold"])])
    save_model(s, "stupa_complex.gltf")


def build_nine_arch_bridge():
    """Ella / Demodara Nine Arch Viaduct spanning a mountain gorge."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    coral, brick, steel, wood = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()

    # 5 dramatic tall stone-brick viaduct arches walkable on top & underneath
    for i in range(5):
        ax = -20.0 + i * 10.0
        coral.add_arch_span(ax, 0, 0, 10.0, 16.0, 5.5, 3.6)
        brick.add_box(ax, 16.4, 0, 10.0, 0.8, 5.8)
        # Parapet guard walls along deck
        coral.add_box(ax, 17.3, 2.6, 10.0, 1.0, 0.5)
        coral.add_box(ax, 17.3, -2.6, 10.0, 1.0, 0.5)
    # Approach ramp slopes so players can run onto the viaduct!
    coral.add_tapered_prism(-31.0, 0, 0, 14.0, 5.5, 6.0, 5.5, 16.4)
    coral.add_tapered_prism(31.0, 0, 0, 14.0, 5.5, 6.0, 5.5, 16.4)
    # Railway rails & timber sleepers
    for sx in range(-24, 25, 2):
        wood.add_box(sx, 16.88, 0, 0.4, 0.16, 3.2)
    steel.add_box(0, 17.02, -0.9, 50.0, 0.18, 0.16)
    steel.add_box(0, 17.02, 0.9, 50.0, 0.18, 0.16)

    s.add_mesh_node("NineArchBridge", [(coral, m["coral"]), (brick, m["brick"]), (steel, m["dark_metal"]), (wood, m["wood"])])
    save_model(s, "nine_arch_bridge.gltf")


def build_sigiriya_rock():
    """Sigiriya Lion Rock Fortress with Lion Paws terrace & summit brick ruins."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    rock, brick, coral = MeshBuilder(), MeshBuilder(), MeshBuilder()

    rock.add_displaced_rock(0, 0, 0, 18.0, 32.0, 15.0, seed=77, flat_top=True, seg_u=24, seg_v=12)
    # Lion Paw Terrace & Zigzag Staircase
    brick.add_box(0, 12.0, 13.5, 10.0, 4.0, 6.0)
    for step in range(8):
        coral.add_box(-3.0 + step * 0.8, 2.0 + step * 1.4, 15.5 - step * 0.3, 3.2, 1.6, 2.2)
    # Summit Royal Palace brick walls & pool
    brick.add_box(-4, 32.8, -2, 8, 1.8, 6)
    brick.add_box(5, 32.6, 2, 6, 1.4, 5)

    s.add_mesh_node("SigiriyaRock", [(rock, m["rock"]), (brick, m["brick"]), (coral, m["coral"])])
    save_model(s, "sigiriya_rock.gltf")


def build_athugala_monolith():
    """Kurunegala Athugala (Elephant Rock) sculpted granite ridge."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    rock, stucco, gold = MeshBuilder(), MeshBuilder(), MeshBuilder()

    rock.add_displaced_rock(0, 0, 0, 22.0, 24.0, 13.0, seed=404, flat_top=True, seg_u=24, seg_v=12)
    # Summit stupa & viewing parapet
    stucco.add_box(0, 24.2, 0, 12, 0.8, 8)
    stucco.add_cylinder(0, 24.6, 0, 2.2, 1.8, 3.2, segments=14)
    gold.add_cylinder(0, 27.8, 0, 0.25, 0.04, 1.5, segments=10)

    s.add_mesh_node("AthugalaMonolith", [(rock, m["rock"]), (stucco, m["stucco"]), (gold, m["gold"])])
    save_model(s, "athugala_monolith.gltf")


def build_port_terminal():
    """Colombo & Hambantota Port Container Terminal with Gantry Crane."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    steel, red, blue, yellow, asphalt = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()

    asphalt.add_box(0, 0.2, 0, 44, 0.4, 32)
    # Dense Stacked Shipping Containers for tactical CQB corridors (Colombo Port)
    containers = [
        (-12, 1.6, -8, red), (-12, 4.4, -8, blue), (-12, 7.2, -8, yellow),
        (-4, 1.6, -8, yellow), (-4, 4.4, -8, red),
        (4, 1.6, -8, blue), (4, 4.4, -8, steel), (12, 1.6, -8, red),
        (6, 1.6, 2, steel), (6, 4.4, 2, red), (6, 7.2, 2, blue),
        (-6, 1.6, 7, blue), (-6, 4.4, 7, yellow),
        (13, 1.6, 5, yellow), (13, 4.4, 5, blue),
        (-14, 1.6, 2, steel), (-14, 4.4, 2, red),
    ]
    for cx, cy, cz, mb in containers:
        mb.add_box(cx, cy, cz, 6.2, 2.8, 2.6)
    # Tall Harbor Gantry Crane
    for lx, lz in [(-14, -10), (-14, 10), (-8, -10), (-8, 10)]:
        red.add_box(lx, 10.0, lz, 0.9, 20.0, 0.9)
    red.add_box(-11, 20.4, 0, 8.0, 1.2, 22.0)
    yellow.add_box(-11, 21.4, -6, 2.6, 1.2, 28.0)

    s.add_mesh_node("PortTerminal", [
        (steel, m["steel"]), (red, m["red_accent"]), (blue, m["blue_accent"]),
        (yellow, m["yellow_accent"]), (asphalt, m["asphalt"]),
    ])
    save_model(s, "port_terminal.gltf")


def build_oil_tank_farm():
    """Trincomalee China Bay Oil Tank Farm."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, steel, dark = MeshBuilder(), MeshBuilder(), MeshBuilder()

    for tx, tz in [(-11, -10), (11, -10), (-11, 10), (11, 10)]:
        stucco.add_cylinder(tx, 0, tz, 6.8, 6.8, 9.5, segments=24)
        steel.add_cylinder(tx, 9.5, tz, 7.0, 0.8, 1.8, segments=24)
    # Connecting overhead pipe catwalk
    dark.add_box(0, 8.2, -10, 18.0, 0.8, 1.2)
    dark.add_box(0, 8.2, 10, 18.0, 0.8, 1.2)
    dark.add_box(-11, 8.2, 0, 1.2, 0.8, 18.0)

    s.add_mesh_node("OilTankFarm", [(stucco, m["stucco"]), (steel, m["steel"]), (dark, m["dark_metal"])])
    save_model(s, "oil_tank_farm.gltf")


def build_wind_turbine_farm():
    """Puttalam Wind Farm turbines + coastal control station."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, blue, steel = MeshBuilder(), MeshBuilder(), MeshBuilder()

    for wx, wz in [(-12, -6), (12, 6), (0, -14)]:
        stucco.add_cylinder(wx, 0, wz, 1.2, 0.65, 24.0, segments=14)
        stucco.add_box(wx, 24.5, wz + 0.8, 1.6, 1.6, 3.4)
        for b in range(3):
            ang = b * (2.0 * math.pi / 3.0)
            bx = wx + math.sin(ang) * 5.0
            by = 24.5 + math.cos(ang) * 5.0
            blue.add_box(bx, by, wz + 2.6, 0.6, 9.2, 0.18, rot_y=0.0)
    steel.add_box(0, 2.0, 8, 8.0, 4.0, 6.0)

    s.add_mesh_node("WindTurbineFarm", [(stucco, m["stucco"]), (blue, m["blue_accent"]), (steel, m["steel"])])
    save_model(s, "wind_turbine_farm.gltf")


def build_smaller_landmarks():
    """Remaining distinct province landmarks: Tea Factory, Gem Pits, Airfield, Bridge, Wewa, Citadel, Waterfall, Watchtower."""
    # Tea Factory
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, steel, roof = MeshBuilder(), MeshBuilder(), MeshBuilder()
    stucco.add_box(0, 4.0, 0, 22, 8, 11)
    steel.add_box(0, 9.2, 0, 22.6, 2.4, 11.6)
    roof.add_tapered_prism(0, 10.4, 0, 23.6, 12.6, 16.0, 1.0, 3.0)
    s.add_mesh_node("TeaFactory", [(stucco, m["stucco"]), (steel, m["steel"]), (roof, m["roof"])])
    save_model(s, "tea_factory_tower.gltf")

    # Gem Pit Camp (Ratnapura Pathal)
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    wood, blue, sand, roof = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()
    sand.add_box(0, 0.4, 0, 24, 0.8, 22)
    for px, pz in [(-4, -4), (4, -4), (-4, 4), (4, 4)]:
        wood.add_cylinder(px, 0.8, pz, 0.3, 0.28, 7.0, segments=10)
    wood.add_box(0, 7.6, 0, 9.0, 0.6, 9.0)
    roof.add_tapered_prism(0, 7.9, 0, 10.5, 10.5, 1.2, 1.2, 2.6)
    # Glowing sapphire gem cache crates!
    blue.add_box(-8, 1.3, 6, 2.4, 1.4, 2.4)
    blue.add_box(8, 1.3, -6, 2.4, 1.4, 2.4)
    s.add_mesh_node("GemPitCamp", [(wood, m["wood"]), (blue, m["blue_accent"]), (sand, m["sand"]), (roof, m["roof"])])
    save_model(s, "gem_pit_camp.gltf")

    # Airfield Hangar (Negombo)
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    steel, asphalt, yellow = MeshBuilder(), MeshBuilder(), MeshBuilder()
    asphalt.add_box(0, 0.2, 0, 36, 0.4, 26)
    steel.add_arch_span(0, 0, 0, 20.0, 10.5, 22.0, 8.5)
    yellow.add_box(0, 0.45, 11.5, 18.0, 0.15, 1.2)
    s.add_mesh_node("AirfieldHangar", [(steel, m["steel"]), (asphalt, m["asphalt"]), (yellow, m["yellow_accent"])])
    save_model(s, "airfield_hangar.gltf")

    # Bridge Checkpoint (Elephant Pass / Batticaloa)
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    asphalt, steel, yellow, coral = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()
    asphalt.add_box(0, 0.8, 0, 38, 1.6, 10)
    for gx in (-12, 12):
        steel.add_arch_span(gx, 1.6, 0, 8.0, 6.2, 11.0, 3.2)
    coral.add_box(0, 1.6, -5.2, 38, 1.8, 0.8)
    coral.add_box(0, 1.6, 5.2, 38, 1.8, 0.8)
    yellow.add_box(0, 1.65, 0, 36, 0.1, 0.4)
    s.add_mesh_node("BridgeCheckpoint", [(asphalt, m["asphalt"]), (steel, m["steel"]), (yellow, m["yellow_accent"]), (coral, m["coral"])])
    save_model(s, "bridge_checkpoint.gltf")

    # Wewa Bund (Anuradhapura Tissa Wewa)
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    coral, grass, blue = MeshBuilder(), MeshBuilder(), MeshBuilder()
    coral.add_tapered_prism(0, 0, 0, 36, 10, 34, 6, 3.6)
    grass.add_box(0, 3.7, 0, 33, 0.3, 5.5)
    blue.add_box(0, 1.8, -11, 34, 0.4, 14)
    s.add_mesh_node("WewaBund", [(coral, m["coral"]), (grass, m["grass"]), (blue, m["blue_accent"])])
    save_model(s, "wewa_bund.gltf")

    # Ancient Citadel (Polonnaruwa)
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    brick, coral = MeshBuilder(), MeshBuilder()
    coral.add_box(0, 1.0, 0, 26, 2.0, 22)
    brick.add_box(-6, 5.0, -4, 6, 8, 10)
    brick.add_box(6, 5.0, -4, 6, 8, 10)
    brick.add_box(0, 4.0, 7, 14, 6, 4)
    for px in range(-8, 10, 4):
        coral.add_box(px, 3.8, 1.5, 0.9, 4.0, 0.9)
    s.add_mesh_node("AncientCitadel", [(brick, m["brick"]), (coral, m["coral"])])
    save_model(s, "ancient_citadel.gltf")

    # Waterfall Outpost (Dunhinda)
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    rock, blue, wood = MeshBuilder(), MeshBuilder(), MeshBuilder()
    rock.add_displaced_rock(-6, 0, -6, 14, 22, 10, seed=55, flat_top=True)
    blue.add_box(-4, 10.0, 2.5, 5.5, 19.0, 1.2)
    blue.add_box(0, 0.4, 9.0, 18.0, 0.5, 12.0)
    wood.add_box(10, 1.4, 4, 6.0, 2.8, 5.0)
    s.add_mesh_node("WaterfallOutpost", [(rock, m["rock"]), (blue, m["blue_accent"]), (wood, m["wood"])])
    save_model(s, "waterfall_outpost.gltf")

    # Independence Memorial Hall (Colombo 07 - Stepped granite base, Kandyan pillars, tiered roof)
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, roof, gold, rock = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()
    rock.add_box(0, 0.8, 0, 22, 1.6, 16)
    rock.add_box(0, 2.0, 0, 18, 0.8, 12)
    for px in (-7, -3.5, 0, 3.5, 7):
        for pz in (-4.5, 4.5):
            stucco.add_box(px, 5.2, pz, 0.75, 5.6, 0.75)
    roof.add_tapered_prism(0, 8.0, 0, 20, 14, 12, 8, 2.8)
    roof.add_tapered_prism(0, 10.8, 0, 11, 7, 4, 3, 2.2)
    gold.add_cylinder(0, 13.0, 0, 0.4, 0.08, 1.8, segments=10)
    s.add_mesh_node("IndependenceHall", [(stucco, m["stucco"]), (roof, m["brick"]), (gold, m["gold"]), (rock, m["rock"])])
    save_model(s, "independence_hall.gltf")

    # Seema Malaka / Gangaramaya Pavilion on Beira Lake
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, roof, gold, wood = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()
    stucco.add_box(0, 0.6, 0, 18, 1.2, 18)
    for px in (-6, 0, 6):
        for pz in (-6, 6):
            wood.add_box(px, 3.2, pz, 0.55, 4.0, 0.55)
    roof.add_tapered_prism(0, 5.2, 0, 16, 16, 10, 10, 2.4)
    roof.add_tapered_prism(0, 7.6, 0, 9, 9, 2, 2, 2.2)
    gold.add_sphere(0, 10.0, 0, 0.55, 0.75, 0.55, 10, 8)
    s.add_mesh_node("GangaramayaLake", [(stucco, m["stucco"]), (roof, m["brick"]), (gold, m["gold"]), (wood, m["wood"])])
    save_model(s, "gangaramaya_lake.gltf")

    # Kelaniya Raja Maha Vihara (White Stupa + Kandyan Shrine)
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, gold, roof = MeshBuilder(), MeshBuilder(), MeshBuilder()
    stucco.add_box(0, 0.9, 0, 22, 1.8, 22)
    stucco.add_lathe(0, 1.8, 0, [(7.5, 0.0), (7.2, 3.0), (5.5, 6.2), (2.2, 8.2), (1.0, 9.5)], segments=20)
    gold.add_cylinder(0, 11.3, 0, 0.9, 0.12, 3.8, segments=12)
    roof.add_tapered_prism(-12, 3.5, 0, 8, 10, 4, 6, 2.4)
    stucco.add_box(-12, 2.0, 0, 7, 3.0, 9)
    s.add_mesh_node("KelaniyaVihara", [(stucco, m["stucco"]), (gold, m["gold"]), (roof, m["brick"])])
    save_model(s, "kelaniya_vihara.gltf")

    # Kalutara Bodhiya & Hollow Chaitya
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, gold, frond = MeshBuilder(), MeshBuilder(), MeshBuilder()
    stucco.add_box(0, 0.8, 0, 24, 1.6, 24)
    stucco.add_lathe(0, 1.6, 0, [(8.5, 0.0), (8.2, 3.8), (6.0, 7.8), (2.4, 10.2), (1.1, 11.8)], segments=22)
    gold.add_cylinder(0, 13.4, 0, 1.0, 0.14, 4.5, segments=12)
    frond.add_sphere(12, 5.5, 0, 4.5, 3.5, 4.5, 10, 8)
    s.add_mesh_node("KalutaraBodhiya", [(stucco, m["stucco"]), (gold, m["gold"]), (frond, m["frond"])])
    save_model(s, "kalutara_bodhiya.gltf")

    # Nelum Pokuna Theatre (Lotus-petal performing arts centre, Colombo 07)
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, lotus, glass = MeshBuilder(), MeshBuilder(), MeshBuilder()
    stucco.add_cylinder(0, 0.5, 0, 14, 13, 1.0, segments=16)
    lotus.add_lathe(0, 1.0, 0, [(10.5, 0.0), (12.5, 3.5), (9.0, 6.2), (6.5, 7.0)], segments=16)
    glass.add_cylinder(0, 6.5, 0, 6.2, 5.5, 2.2, segments=12)
    s.add_mesh_node("NelumPokuna", [(stucco, m["stucco"]), (lotus, m["red_accent"]), (glass, m["glass"])])
    save_model(s, "nelum_pokuna.gltf")

    # Colombo Town Hall (White domed colonial landmark)
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, gold, rock = MeshBuilder(), MeshBuilder(), MeshBuilder()
    rock.add_box(0, 0.6, 0, 24, 1.2, 16)
    stucco.add_box(0, 4.2, 0, 20, 6.0, 12)
    stucco.add_lathe(0, 7.2, 0, [(4.8, 0.0), (4.6, 2.0), (3.2, 4.0), (1.0, 5.0)], segments=16)
    gold.add_cylinder(0, 12.2, 0, 0.35, 0.08, 1.8, segments=8)
    s.add_mesh_node("TownHall", [(stucco, m["stucco"]), (gold, m["gold"]), (rock, m["rock"])])
    save_model(s, "town_hall.gltf")

    # Jungle Watchtower (Sinharaja)
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    wood, roof, sand = MeshBuilder(), MeshBuilder(), MeshBuilder()
    for lx, lz in [(-3, -3), (3, -3), (-3, 3), (3, 3)]:
        wood.add_cylinder(lx, 0, lz, 0.35, 0.28, 12.0, segments=10)
    wood.add_box(0, 8.0, 0, 7.6, 0.6, 7.6)
    wood.add_box(0, 12.0, 0, 7.0, 0.5, 7.0)
    roof.add_tapered_prism(0, 12.3, 0, 8.5, 8.5, 0.8, 0.8, 2.8)
    sand.add_box(-6, 0.8, 6, 5.0, 1.6, 1.2)
    s.add_mesh_node("JungleWatchtower", [(wood, m["wood"]), (roof, m["roof"]), (sand, m["sand"])])
    save_model(s, "jungle_watchtower.gltf")


# ==============================================================================
# 2. VEHICLES, PLANE & PARACHUTE (with articulated nodes!)
# ==============================================================================

def build_tuktuk():
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    body_red, body_dark, glass, gold, chrome = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()

    # Sleek Curved Bajaj-style Sri Lankan Three-Wheeler
    body_red.add_tapered_prism(0, 0.34, 0.25, 1.48, 2.05, 1.38, 1.85, 0.78)   # Rear passenger hull
    body_red.add_tapered_prism(0, 0.36, -0.82, 1.10, 0.72, 0.78, 0.56, 0.52)  # Curved front apron
    body_red.add_tapered_prism(0, 0.88, -0.96, 0.78, 0.36, 0.62, 0.24, 0.36)  # Upper windshield cowl
    body_red.add_tapered_prism(0, 0.52, -1.20, 0.36, 0.42, 0.28, 0.32, 0.24)  # Front wheel fender
    # Tilted Panoramic Windshield & Frame
    glass.add_tapered_prism(0, 1.24, -0.86, 1.14, 0.14, 1.08, 0.08, 0.52)
    body_dark.add_box(-0.56, 1.44, -0.78, 0.07, 0.54, 0.07)
    body_dark.add_box(0.56, 1.44, -0.78, 0.07, 0.54, 0.07)
    body_dark.add_box(-0.62, 1.44, 1.10, 0.08, 0.64, 0.08)
    body_dark.add_box(0.62, 1.44, 1.10, 0.08, 0.64, 0.08)
    # Curved Black Vinyl Canopy Roof
    body_dark.add_tapered_prism(0, 1.68, 0.14, 1.42, 2.25, 1.20, 1.92, 0.24)
    # Twin Bright Headlights + Bumper + License Plate
    gold.add_cylinder(-0.24, 0.80, -1.18, 0.10, 0.10, 0.10, segments=12, axis="z")
    gold.add_cylinder(0.24, 0.80, -1.18, 0.10, 0.10, 0.10, segments=12, axis="z")
    chrome.add_box(0, 0.46, -1.38, 0.75, 0.10, 0.08)
    chrome.add_box(0, 0.85, 1.32, 0.62, 0.14, 0.06)  # Rear spare trim
    s.add_mesh_node("Body", [(body_red, m["tuktuk"]), (body_dark, m["dark_metal"]), (glass, m["glass"]), (gold, m["gold"]), (chrome, m["steel"])])

    for wname, wx, wz in [("WheelF", 0.0, -1.16), ("WheelBL", -0.72, 0.92), ("WheelBR", 0.72, 0.92)]:
        w = MeshBuilder()
        w.add_cylinder(-0.09, 0, 0, 0.31, 0.31, 0.18, segments=16, axis="x")
        w.add_cylinder(-0.10, 0, 0, 0.16, 0.16, 0.20, segments=12, axis="x")
        s.add_mesh_node(wname, [(w, m["dark_metal"])], translation=(wx, 0.31, wz))

    save_model(s, "tuktuk.gltf")


def build_express_bus():
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    red, yellow, glass, dark = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()

    red.add_box(0, 1.8, 0, 2.5, 2.4, 8.2)
    yellow.add_box(0, 1.2, 0, 2.54, 0.35, 8.25)
    glass.add_box(0, 2.2, -4.12, 2.2, 0.95, 0.08)
    glass.add_box(1.27, 2.2, 0, 0.06, 0.85, 6.8)
    glass.add_box(-1.27, 2.2, 0, 0.06, 0.85, 6.8)
    dark.add_box(0, 0.65, -4.2, 2.55, 0.55, 0.35)  # Reinforced front ram shield
    s.add_mesh_node("Body", [(red, m["red_accent"]), (yellow, m["yellow_accent"]), (glass, m["glass"]), (dark, m["dark_metal"])])

    for wname, wx, wz in [("WheelFL", -1.2, -2.5), ("WheelFR", 1.2, -2.5), ("WheelBL", -1.2, 2.5), ("WheelBR", 1.2, 2.5)]:
        w = MeshBuilder()
        w.add_cylinder(-0.15, 0, 0, 0.52, 0.52, 0.30, segments=16, axis="x")
        s.add_mesh_node(wname, [(w, m["dark_metal"])], translation=(wx, 0.52, wz))

    save_model(s, "express_bus.gltf")


def build_trail_bike():
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    blue, dark, gold = MeshBuilder(), MeshBuilder(), MeshBuilder()

    dark.add_box(0, 0.75, 0, 0.35, 0.5, 1.35)
    blue.add_tapered_prism(0, 1.05, -0.25, 0.42, 0.65, 0.28, 0.45, 0.32)
    dark.add_box(0, 1.15, -0.62, 0.85, 0.08, 0.10)
    gold.add_cylinder(0, 1.02, -0.78, 0.12, 0.12, 0.14, segments=12, axis="z")
    s.add_mesh_node("Body", [(blue, m["blue_accent"]), (dark, m["dark_metal"]), (gold, m["gold"])])

    for wname, wz in [("WheelF", -0.82), ("WheelB", 0.78)]:
        w = MeshBuilder()
        w.add_cylinder(-0.07, 0, 0, 0.38, 0.38, 0.14, segments=16, axis="x")
        s.add_mesh_node(wname, [(w, m["dark_metal"])], translation=(0, 0.38, wz))

    save_model(s, "trail_bike.gltf")


def build_c130_plane():
    """Tactical C-130 Air-Drop Transport Plane with 4 spinning propellers."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    steel, dark, glass, yellow = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()

    # Fuselage & cockpit nose cone
    steel.add_lathe(0, 0, 0, [(0.1, -16), (2.2, -12), (2.6, -6), (2.6, 8), (1.8, 15), (0.3, 18)], segments=20, axis="z")
    # High swept wings
    steel.add_tapered_prism(0, 1.8, -1.5, 36.0, 4.8, 34.0, 2.2, 0.65)
    # Tail stabilizers
    steel.add_tapered_prism(0, 1.6, 15.0, 12.0, 2.6, 10.0, 1.4, 0.45)
    steel.add_tapered_prism(0, 2.2, 15.0, 0.5, 4.5, 0.3, 2.2, 6.2)
    glass.add_box(0, 0.8, -13.2, 2.2, 0.9, 1.6)
    yellow.add_box(0, 0.1, 2.0, 5.4, 0.25, 2.0)  # Squadron markings
    s.add_mesh_node("Fuselage", [(steel, m["steel"]), (dark, m["dark_metal"]), (glass, m["glass"]), (yellow, m["yellow_accent"])])

    for idx, px in enumerate([-11.5, -5.5, 5.5, 11.5]):
        prop = MeshBuilder()
        prop.add_cylinder(0, 0, 0, 0.45, 0.2, 1.0, segments=12, axis="z")
        prop.add_box(0, 0, -0.2, 4.2, 0.32, 0.12)
        prop.add_box(0, 0, -0.2, 0.32, 4.2, 0.12)
        s.add_mesh_node(f"Prop{idx+1}", [(prop, m["dark_metal"])], translation=(px, 1.6, -4.2))

    save_model(s, "c130_plane.gltf")


def build_parachute():
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    canopy, cords = MeshBuilder(), MeshBuilder()
    # Smooth Curved Ram-Air Canopy Wing (no gaps!)
    pts = []
    for i in range(9):
        t = (i - 4) / 4.0
        x = t * 3.4
        y = 4.4 - 0.85 * (t * t)
        z_half = 1.45 - 0.30 * (t * t)
        pts.append(((x, y, -z_half), (x, y, z_half)))
    for i in range(8):
        f0, b0 = pts[i]
        f1, b1 = pts[i + 1]
        u0, u1 = i / 8.0, (i + 1) / 8.0
        canopy.add_triangle(f0, b0, b1, uv0=(u0, 0), uv1=(u0, 1), uv2=(u1, 1))
        canopy.add_triangle(f0, b1, f1, uv0=(u0, 0), uv1=(u1, 1), uv2=(u1, 0))
        canopy.add_triangle(b1, b0, f0, uv0=(u1, 1), uv1=(u0, 1), uv2=(u0, 0))
        canopy.add_triangle(f1, b1, f0, uv0=(u1, 0), uv1=(u1, 1), uv2=(u0, 0))
    for cx, cz in [(-2.6, -1.0), (2.6, -1.0), (-2.6, 1.0), (2.6, 1.0)]:
        cords.add_cylinder(cx * 0.45, 1.9, cz * 0.45, 0.03, 0.03, 3.8, segments=6)
    s.add_mesh_node("Parachute", [(canopy, m["yellow_accent"]), (cords, m["dark_metal"])])
    save_model(s, "parachute.gltf")


# ==============================================================================
# 3. ARTICULATED TACTICAL SOLDIER & WEAPONS
# ==============================================================================

def build_soldier():
    """High-detail tactical commando matching the splash-art silhouette."""
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)

    torso = MeshBuilder()
    dark = MeshBuilder()
    # Athletic sculpted chest + waist + tactical plate carrier + 3 mag pouches + radio antenna
    torso.add_lathe(0, 0.0, 0, [(0.17, 0.0), (0.21, 0.24), (0.24, 0.48), (0.18, 0.58)], segments=14, uv_scale=(2, 2))
    dark.add_tapered_prism(0, 0.16, 0.0, 0.36, 0.28, 0.39, 0.30, 0.36)   # Plate carrier vest
    for px in (-0.10, 0.0, 0.10):
        dark.add_box(px, 0.23, -0.16, 0.08, 0.14, 0.06)                  # Front mag pouches
    dark.add_box(0, 0.06, 0.0, 0.38, 0.08, 0.26)                         # Tactical utility belt
    torso.add_tapered_prism(0, 0.14, 0.18, 0.28, 0.14, 0.24, 0.11, 0.38) # Backpack
    dark.add_cylinder(-0.12, 0.48, 0.20, 0.012, 0.008, 0.26, segments=6) # Comms antenna
    torso.add_sphere(-0.26, 0.50, 0, 0.10, 0.09, 0.10, 10, 8)            # Shoulder cap L
    torso.add_sphere(0.26, 0.50, 0, 0.10, 0.09, 0.10, 10, 8)             # Shoulder cap R
    s.add_mesh_node("Torso", [(torso, m["camo"]), (dark, m["dark_metal"])], translation=(0, 0.88, 0))

    # Head with tactical balaclava mask + sculpted helmet + earmuffs + goggles + NVG mount
    mask = MeshBuilder()
    mask.add_sphere(0, 0.14, 0, 0.125, 0.145, 0.135, 14, 10)
    helmet = MeshBuilder()
    helmet.add_sphere(0, 0.20, 0.01, 0.168, 0.135, 0.178, 14, 8)
    goggles = MeshBuilder()
    goggles.add_box(0, 0.17, -0.13, 0.20, 0.068, 0.06)
    goggles.add_box(0, 0.26, -0.145, 0.075, 0.048, 0.055)
    goggles.add_sphere(-0.155, 0.14, 0.02, 0.04, 0.065, 0.055, 8, 6)     # Comms headset L
    goggles.add_sphere(0.155, 0.14, 0.02, 0.04, 0.065, 0.055, 8, 6)      # Comms headset R
    s.add_mesh_node("Head", [(mask, m["dark_metal"]), (helmet, m["camo"]), (goggles, m["steel"])], translation=(0, 1.48, 0))

    for name, sx in [("ArmL", -0.27), ("ArmR", 0.27)]:
        arm = MeshBuilder()
        arm.add_lathe(0, -0.44, 0, [(0.058, 0.0), (0.072, 0.22), (0.082, 0.44)], segments=12)
        glove = MeshBuilder()
        glove.add_sphere(0, -0.46, 0, 0.062, 0.068, 0.068, 10, 8)
        s.add_mesh_node(name, [(arm, m["camo"]), (glove, m["dark_metal"])], translation=(sx, 1.38, 0))

    for name, sx in [("LegL", -0.12), ("LegR", 0.12)]:
        leg = MeshBuilder()
        leg.add_lathe(0, -0.76, 0, [(0.075, 0.0), (0.092, 0.36), (0.112, 0.76)], segments=12)
        boot = MeshBuilder()
        boot.add_tapered_prism(0, -0.84, -0.04, 0.14, 0.25, 0.12, 0.20, 0.15)
        boot.add_sphere(0, -0.36, -0.085, 0.075, 0.075, 0.045, 10, 6)   # 3D Kneepad
        boot.add_box(0, -0.22, 0.0, 0.19, 0.06, 0.19)                    # Thigh holster strap
        s.add_mesh_node(name, [(leg, m["camo"]), (boot, m["dark_metal"])], translation=(sx, 0.88, 0))

    save_model(s, "soldier.gltf")


def build_weapons():
    # Detailed T-56 / Tactical Assault Rifle with Holo Sight & Handguard
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    dark, wood, glass = MeshBuilder(), MeshBuilder(), MeshBuilder()
    dark.add_box(0, 0.02, -0.04, 0.068, 0.12, 0.48)
    dark.add_box(0, 0.03, -0.40, 0.058, 0.085, 0.32)    # Ribbed rail handguard
    dark.add_cylinder(0, 0.035, -0.78, 0.018, 0.018, 0.42, segments=10, axis="z")
    dark.add_box(0, 0.11, -0.05, 0.048, 0.06, 0.11)     # Holo sight housing
    glass.add_box(0, 0.11, -0.05, 0.038, 0.042, 0.12)
    dark.add_box(0, -0.14, -0.10, 0.045, 0.22, 0.085)   # Magazine
    dark.add_box(0, -0.10, 0.11, 0.045, 0.13, 0.055)    # Pistol grip
    wood.add_tapered_prism(0, -0.04, 0.34, 0.062, 0.28, 0.052, 0.24, 0.11)  # Buttstock
    s.add_mesh_node("T56Rifle", [(dark, m["dark_metal"]), (wood, m["wood"]), (glass, m["glass"])])
    save_model(s, "t56_rifle.gltf")

    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    camo, dark, glass = MeshBuilder(), MeshBuilder(), MeshBuilder()
    camo.add_box(0, 0, 0.1, 0.08, 0.14, 0.68)
    dark.add_cylinder(0, 0.03, -0.85, 0.022, 0.018, 0.62, segments=10, axis="z")
    dark.add_cylinder(0, 0.13, -0.05, 0.035, 0.035, 0.32, segments=12, axis="z")
    glass.add_cylinder(0, 0.13, -0.06, 0.030, 0.030, 0.33, segments=10, axis="z")
    s.add_mesh_node("SniperAWM", [(camo, m["camo"]), (dark, m["dark_metal"]), (glass, m["glass"])])
    save_model(s, "sniper_awm.gltf")

    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    dark = MeshBuilder()
    dark.add_box(0, 0, 0, 0.07, 0.13, 0.38)
    dark.add_cylinder(0, 0.03, -0.36, 0.020, 0.020, 0.22, segments=10, axis="z")
    dark.add_box(0, -0.15, -0.06, 0.04, 0.20, 0.06)
    s.add_mesh_node("MP5SMG", [(dark, m["dark_metal"])])
    save_model(s, "mp5_smg.gltf")

    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    dark = MeshBuilder()
    dark.add_box(0, 0.04, -0.04, 0.04, 0.06, 0.24)
    dark.add_box(0, -0.05, 0.05, 0.04, 0.13, 0.06)
    s.add_mesh_node("Pistol", [(dark, m["dark_metal"])])
    save_model(s, "pistol.gltf")


# ==============================================================================
# 4. TROPICAL SRI LANKAN FLORA & TACTICAL PROPS
# ==============================================================================

def build_flora_and_props():
    # Realistic Arched Coconut Palm with curved trunk + 12 segmented drooping fronds!
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    bark, frond = MeshBuilder(), MeshBuilder()
    prev_x, prev_y = 0.0, 0.0
    for seg in range(7):
        t0, t1 = seg / 7.0, (seg + 1) / 7.0
        nx = math.sin(t1 * 1.4) * 0.75
        ny = t1 * 9.5
        r0 = 0.34 * (1.0 - t0 * 0.52)
        r1 = 0.34 * (1.0 - t1 * 0.52)
        bark.add_cylinder(prev_x, prev_y, 0.0, r0, r1, ny - prev_y, segments=8)
        prev_x, prev_y = nx, ny
    top_x, top_y = prev_x, prev_y
    for i in range(12):
        ang = i * (2.0 * math.pi / 12.0) + (0.26 if i % 2 else 0.0)
        ca, sa = math.cos(ang), math.sin(ang)
        px, pz = -sa, ca
        lift = 1.25 if i % 2 == 0 else 0.72
        droop = 1.85 if i % 2 == 0 else 2.45
        stations = []
        for s_idx in range(6):
            t = s_idx / 5.0
            dist = 0.15 + t * 4.45
            fy = top_y + 0.12 + math.sin(t * 2.15) * lift - (t * t) * droop
            hw = max(0.05, 0.74 * math.sin(t * 2.45 + 0.35))
            cx = top_x + ca * dist
            cz = sa * dist
            L = (cx - px * hw, fy - hw * 0.24, cz - pz * hw)
            M = (cx, fy + 0.05, cz)
            R = (cx + px * hw, fy - hw * 0.24, cz + pz * hw)
            stations.append((L, M, R))
        for s_idx in range(5):
            L0, M0, R0 = stations[s_idx]
            L1, M1, R1 = stations[s_idx + 1]
            u0, u1 = s_idx / 5.0, (s_idx + 1) / 5.0
            frond.add_triangle(L0, M0, M1, uv0=(0, u0), uv1=(0.5, u0), uv2=(0.5, u1))
            frond.add_triangle(L0, M1, L1, uv0=(0, u0), uv1=(0.5, u1), uv2=(0, u1))
            frond.add_triangle(M0, R0, R1, uv0=(0.5, u0), uv1=(1, u0), uv2=(1, u1))
            frond.add_triangle(M0, R1, M1, uv0=(0.5, u0), uv1=(1, u1), uv2=(0.5, u1))
            # Underside faces so palms silhouette lushly from ground view
            frond.add_triangle(M1, M0, L0, uv0=(0.5, u1), uv1=(0.5, u0), uv2=(0, u0))
            frond.add_triangle(L1, M1, L0, uv0=(0, u1), uv1=(0.5, u1), uv2=(0, u0))
            frond.add_triangle(R1, R0, M0, uv0=(1, u1), uv1=(1, u0), uv2=(0.5, u0))
            frond.add_triangle(M1, R1, M0, uv0=(0.5, u1), uv1=(1, u1), uv2=(0.5, u0))
    s.add_mesh_node("CoconutPalm", [(bark, m["bark"]), (frond, m["frond"])])
    save_model(s, "coconut_palm.gltf")

    # Palmyra Palm (Northern Jaffna iconic fan silhouette)
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    bark, frond = MeshBuilder(), MeshBuilder()
    bark.add_lathe(0, 0, 0, [(0.42, 0), (0.30, 5.0), (0.22, 10.8)], segments=10, uv_scale=(1, 6))
    for i in range(12):
        ang = i * (2.0 * math.pi / 12.0)
        frond.add_tapered_prism(math.cos(ang) * 1.35, 10.6, math.sin(ang) * 1.35, 2.4, 1.1, 1.1, 0.45, 0.16, rot_y=-ang)
    s.add_mesh_node("PalmyraPalm", [(bark, m["bark"]), (frond, m["frond"])])
    save_model(s, "palmyra_palm.gltf")

    # Sculpted Organic Rainforest Tree (no smooth spheres!)
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    bark, frond = MeshBuilder(), MeshBuilder()
    bark.add_lathe(0, 0, 0, [(0.65, 0), (0.42, 2.2), (0.28, 4.8)], segments=10)
    frond.add_displaced_rock(0, 4.2, 0, 3.2, 3.6, 3.2, seed=12, flat_top=False, seg_u=14, seg_v=8)
    frond.add_displaced_rock(-1.7, 3.8, 1.1, 2.1, 2.5, 2.1, seed=13, flat_top=False, seg_u=12, seg_v=6)
    frond.add_displaced_rock(1.8, 4.0, -1.0, 2.2, 2.6, 2.2, seed=14, flat_top=False, seg_u=12, seg_v=6)
    s.add_mesh_node("TropicalTree", [(bark, m["bark"]), (frond, m["frond"])])
    save_model(s, "tropical_tree.gltf")

    # Colombo Skyscrapers Cluster (for Colombo Skyline / Galle Face backdrop!)
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    sky, dark = MeshBuilder(), MeshBuilder()
    for bx, bz, bw, bd, bh in [
        (-16, -8, 9, 9, 44), (-4, -10, 8, 8, 52), (10, -7, 9, 9, 40),
        (20, 4, 10, 8, 34), (-22, 6, 8, 8, 30),
    ]:
        sky.add_box(bx, bh * 0.5, bz, bw, bh, bd, uv_tile=0.06)
        dark.add_box(bx, bh + 1.0, bz, bw * 0.7, 2.0, bd * 0.7)
    s.add_mesh_node("ColomboSkyline", [(sky, m["skyglass"]), (dark, m["dark_metal"])])
    save_model(s, "colombo_skyline.gltf")

    # Coastal Granite Boulders
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    rock = MeshBuilder()
    rock.add_displaced_rock(0, -0.4, 0, 3.8, 2.8, 3.2, seed=81, flat_top=False, seg_u=14, seg_v=8)
    rock.add_displaced_rock(3.2, -0.3, 1.6, 2.4, 1.9, 2.2, seed=82, flat_top=False, seg_u=12, seg_v=6)
    s.add_mesh_node("CoastalRock", [(rock, m["rock"])])
    save_model(s, "coastal_rock.gltf")

    # Road Guardrail + Tropical Street Lamp
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    steel, gold = MeshBuilder(), MeshBuilder()
    steel.add_box(0, 0.75, 0, 14.0, 0.32, 0.14)
    for gx in range(-6, 7, 3):
        steel.add_box(gx, 0.42, 0, 0.14, 0.85, 0.14)
    steel.add_cylinder(-5, 0, -0.4, 0.12, 0.08, 6.2, segments=8)
    steel.add_box(-5, 6.1, 0.6, 0.16, 0.14, 1.4)
    gold.add_box(-5, 5.98, 1.1, 0.25, 0.10, 0.45)
    s.add_mesh_node("RoadGuardrail", [(steel, m["steel"]), (gold, m["gold"])])
    save_model(s, "road_guardrail.gltf")

    # Tea Bush
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    frond = MeshBuilder()
    frond.add_sphere(0, 0.65, 0, 1.4, 0.85, 1.4, 10, 6)
    s.add_mesh_node("TeaBush", [(frond, m["frond"])])
    save_model(s, "tea_bush.gltf")

    # Supply / Loot Crate & Tactical Sandbags & Outpost Beacon
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    wood, gold, red = MeshBuilder(), MeshBuilder(), MeshBuilder()
    wood.add_box(0, 0.55, 0, 1.4, 1.1, 1.4)
    gold.add_box(0, 1.12, 0, 1.46, 0.14, 1.46)
    red.add_box(0, 0.55, 0.72, 0.5, 0.5, 0.06)
    s.add_mesh_node("LootCrate", [(wood, m["wood"]), (gold, m["gold"]), (red, m["red_accent"])])
    save_model(s, "loot_crate.gltf")

    # Outpost Flagpole & Beacon Pad
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    coral, steel, gold = MeshBuilder(), MeshBuilder(), MeshBuilder()
    coral.add_cylinder(0, 0, 0, 3.8, 3.4, 0.5, segments=16)
    steel.add_cylinder(0, 0.5, 0, 0.16, 0.11, 10.5, segments=10)
    gold.add_sphere(0, 11.2, 0, 0.38, 0.38, 0.38, 10, 8)
    s.add_mesh_node("OutpostBase", [(coral, m["coral"]), (steel, m["steel"]), (gold, m["gold"])])
    flag = MeshBuilder()
    flag.add_box(1.4, 0.0, 0, 2.8, 1.6, 0.10)
    s.add_mesh_node("FlagBanner", [(flag, m["gold"])], translation=(0, 9.6, 0))
    save_model(s, "outpost_flag.gltf")

    # Sandbag Barricade
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    sand = MeshBuilder()
    for row in range(3):
        for col in range(3):
            sx = (col - 1) * 1.15 + (0.3 if row == 1 else 0.0)
            sand.add_sphere(sx, 0.25 + row * 0.36, 0, 0.58, 0.22, 0.36, 10, 6)
    s.add_mesh_node("SandbagWall", [(sand, m["sand"])])
    save_model(s, "sandbag_wall.gltf")

    # 3D Ground Pickups (Medkit, Armor Vest, Ammo, Airdrop, Frag Grenade)
    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    stucco, red = MeshBuilder(), MeshBuilder()
    stucco.add_box(0, 0.22, 0, 0.72, 0.42, 0.52)
    red.add_box(0, 0.44, 0, 0.36, 0.05, 0.12)
    red.add_box(0, 0.44, 0, 0.12, 0.05, 0.36)
    s.add_mesh_node("PickupMedkit", [(stucco, m["stucco"]), (red, m["red_accent"])])
    save_model(s, "pickup_medkit.gltf")

    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    blue, dark = MeshBuilder(), MeshBuilder()
    blue.add_tapered_prism(0, 0.05, 0, 0.52, 0.26, 0.58, 0.28, 0.62)
    dark.add_box(0, 0.36, -0.14, 0.38, 0.32, 0.06)
    s.add_mesh_node("PickupArmor", [(blue, m["blue_accent"]), (dark, m["dark_metal"])])
    save_model(s, "pickup_armor.gltf")

    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    camo, gold = MeshBuilder(), MeshBuilder()
    camo.add_box(0, 0.22, 0, 0.64, 0.38, 0.42)
    gold.add_box(0, 0.42, 0, 0.66, 0.07, 0.18)
    s.add_mesh_node("PickupAmmo", [(camo, m["camo"]), (gold, m["gold"])])
    save_model(s, "pickup_ammo.gltf")

    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    red, gold, dark = MeshBuilder(), MeshBuilder(), MeshBuilder()
    red.add_box(0, 0.75, 0, 1.8, 1.5, 1.8)
    gold.add_box(0, 1.54, 0, 1.9, 0.18, 1.9)
    dark.add_box(0, 0.75, 0.92, 1.4, 0.25, 0.08)
    s.add_mesh_node("AirdropCrate", [(red, m["red_accent"]), (gold, m["gold"]), (dark, m["dark_metal"])])
    save_model(s, "airdrop_crate.gltf")

    s = GLBScene(TEX_DIR)
    m = shared_mats(s)
    camo, gold = MeshBuilder(), MeshBuilder()
    camo.add_sphere(0, 0.12, 0, 0.10, 0.13, 0.10, 10, 8)
    gold.add_box(0, 0.26, 0, 0.06, 0.06, 0.06)
    s.add_mesh_node("Grenade", [(camo, m["camo"]), (gold, m["gold"])])
    save_model(s, "grenade.gltf")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    build_kotuwa_fort()
    build_galle_face()
    build_lotus_tower()
    build_galle_fort_bastion()
    build_lighthouse()
    build_jaffna_fort()
    build_nallur_gopuram()
    build_jaffna_library()
    build_kandy_maligawa()
    build_clock_tower(is_ratnapura=True)
    build_clock_tower(is_ratnapura=False)
    build_stupa_complex()
    build_nine_arch_bridge()
    build_sigiriya_rock()
    build_athugala_monolith()
    build_port_terminal()
    build_oil_tank_farm()
    build_wind_turbine_farm()
    build_smaller_landmarks()
    build_tuktuk()
    build_express_bus()
    build_trail_bike()
    build_c130_plane()
    build_parachute()
    build_soldier()
    build_weapons()
    build_flora_and_props()
    models = sorted(f for f in os.listdir(OUT_DIR) if f.endswith(".gltf"))
    print(f"Generated {len(models)} PBR-textured 3D models in {OUT_DIR}:")
    print(", ".join(models))


if __name__ == "__main__":
    main()
