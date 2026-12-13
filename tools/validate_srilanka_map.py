#!/usr/bin/env python3
"""Validate the checked-in Sri Lanka world data and referenced model assets."""
from __future__ import annotations

import json
import struct
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "godot_client/assets/data"
MODELS = ROOT / "godot_client/assets/models"
EXPECTED_PROVINCES = {
    "uthura", "wayamba", "uthuru_mada", "nagenahira", "madhyama",
    "basnahira", "sabaragamuwa", "uva", "dakuna",
}
SETTLEMENT_MODELS = (
    "settlement_residential", "settlement_commercial", "settlement_industrial",
    "settlement_civic", "settlement_religious", "settlement_transport",
    "settlement_residential_north", "settlement_residential_highland",
    "settlement_residential_urban", "settlement_residential_south",
    "settlement_residential_wayamba", "settlement_residential_dryzone",
    "settlement_residential_eastern", "settlement_residential_sabaragamuwa",
    "settlement_residential_uva",
)


def fail(message: str) -> None:
    raise SystemExit(f"MAP CHECK FAILED: {message}")


def read_glb(path: Path) -> dict:
    blob = path.read_bytes()
    if len(blob) < 20:
        fail(f"truncated GLB: {path.name}")
    magic, version, declared_length = struct.unpack_from("<III", blob, 0)
    if magic != 0x46546C67 or version != 2 or declared_length != len(blob):
        fail(f"invalid GLB header: {path.name}")
    json_length, chunk_type = struct.unpack_from("<II", blob, 12)
    if chunk_type != 0x4E4F534A:
        fail(f"GLB JSON chunk missing: {path.name}")
    return json.loads(blob[20:20 + json_length].decode("utf-8").rstrip(" \t\r\n\0"))


def sample_grid(array: np.ndarray, x: float, z: float, world_w: float, world_h: float) -> np.ndarray:
    px = int(round((x + world_w * 0.5) / world_w * (array.shape[1] - 1)))
    pz = int(round((z + world_h * 0.5) / world_h * (array.shape[0] - 1)))
    return array[max(0, pz - 2):pz + 3, max(0, px - 2):px + 3]


def validate_pbr_model(path: Path, label: str) -> None:
    if not path.is_file():
        fail(f"{label}: missing model {path.name}")
    glb = read_glb(path)
    primitives = [primitive for mesh in glb.get("meshes", []) for primitive in mesh.get("primitives", [])]
    if not primitives or not glb.get("materials"):
        fail(f"{label}: model has no mesh primitives or materials")
    if any("TEXCOORD_0" not in primitive.get("attributes", {}) for primitive in primitives):
        fail(f"{label}: model mesh is missing UV coordinates")
    for material in glb["materials"]:
        pbr = material.get("pbrMetallicRoughness", {})
        if not (pbr.get("baseColorTexture") and material.get("normalTexture")
                and pbr.get("metallicRoughnessTexture")):
            fail(f"{label}: material {material.get('name', '<unnamed>')} lacks a PBR texture channel")


def main() -> None:
    world = json.loads((DATA / "srilanka_world.json").read_text(encoding="utf-8"))
    world_w, world_h = float(world["world_w"]), float(world["world_h"])
    province_ids = {province["id"] for province in world["provinces"]}
    if len(province_ids) != 9 or province_ids != EXPECTED_PROVINCES:
        fail(f"expected all 9 provinces, got {sorted(province_ids)}")

    coast = np.asarray(Image.open(DATA / "srilanka_coastline.png").convert("L"))
    boundary = np.asarray(Image.open(DATA / "srilanka_province_boundary.png").convert("L"))
    lookup_w, lookup_h = int(world["prov_lookup_w"]), int(world["prov_lookup_h"])
    lookup = np.frombuffer((DATA / world["prov_lookup_file"]).read_bytes(), dtype=np.uint8)
    if lookup.size != lookup_w * lookup_h:
        fail("province lookup dimensions do not match its binary data")

    landmark_ids = set()
    for landmark in world["landmarks"]:
        landmark_id = landmark["id"]
        if landmark_id in landmark_ids:
            fail(f"duplicate landmark id {landmark_id}")
        landmark_ids.add(landmark_id)
        if landmark["province"] not in province_ids:
            fail(f"{landmark_id}: unknown province {landmark['province']}")
        x, z = float(landmark["x"]), float(landmark["z"])
        if not (abs(x) <= world_w * 0.5 and abs(z) <= world_h * 0.5):
            fail(f"{landmark_id}: outside map bounds")
        if not np.any(sample_grid(coast, x, z, world_w, world_h) == 255):
            fail(f"{landmark_id}: no coastline land pixel nearby")
        province_value = next(i + 1 for i, p in enumerate(world["provinces"]) if p["id"] == landmark["province"])
        if not np.any(sample_grid(boundary, x, z, world_w, world_h) == province_value):
            fail(f"{landmark_id}: province raster mismatch")
        validate_pbr_model(MODELS / f"{landmark['model']}.glb", landmark_id)

    roads = world["roads"]
    for route_index, route in enumerate(roads):
        if len(route) < 2:
            fail(f"road route {route_index} has fewer than two points")
        for point in route:
            if not (-world_w * 0.5 - 1 <= float(point["x"]) <= world_w * 0.5 + 1
                    and -world_h * 0.5 - 1 <= float(point["z"]) <= world_h * 0.5 + 1):
                fail(f"road route {route_index} has a point outside map bounds")
    osm_roads = json.loads((DATA / world["osm_roads_file"]).read_text(encoding="utf-8"))
    road_types = Counter(route["type"] for route in osm_roads)
    if len(roads) < len(osm_roads) or not {"motorway", "primary", "residential", "track", "footway"}.issubset(road_types):
        fail("OSM route layer is incomplete or missing expected road/path classes")
    bridge_count = sum(bool(route.get("bridge")) for route in osm_roads)
    tunnel_count = sum(bool(route.get("tunnel")) for route in osm_roads)

    building_data = json.loads((DATA / "srilanka_buildings.json").read_text(encoding="utf-8"))
    if float(building_data.get("cell_m", 0.0)) != 5.0:
        fail(f"settlement layer should use 5 m cells, got {building_data.get('cell_m')}")
    buildings = building_data["buildings"]
    if not buildings or any(len(row) < 10 for row in buildings):
        fail("building rows are empty or missing province/dimension fields")
    if any(float(row[8]) <= 0.0 or float(row[9]) <= 0.0 for row in buildings):
        fail("building rows contain invalid footprint dimensions")
    residential_provinces = {row[7] for row in buildings if row[4] == 0 and row[7] >= 0}
    if residential_provinces != set(range(9)):
        fail(f"residential regional styles are missing provinces: {sorted(set(range(9)) - residential_provinces)}")
    for model_name in SETTLEMENT_MODELS:
        validate_pbr_model(MODELS / f"{model_name}.glb", model_name)

    expected_trees = 7000
    if len(world["trees"]) != expected_trees:
        fail(f"expected {expected_trees} tree placements, found {len(world['trees'])}")
    tree_provinces: Counter[int] = Counter()
    province_lookup = lookup.reshape((lookup_h, lookup_w))
    for tree in world["trees"]:
        x, z = float(tree["x"]), float(tree["z"])
        if not np.any(sample_grid(coast, x, z, world_w, world_h) == 255):
            fail(f"vegetation at ({x:.1f}, {z:.1f}) is outside the coastline")
        province_sample = sample_grid(province_lookup, x, z, world_w, world_h)
        province_value = int(province_sample[province_sample > 0][0]) if np.any(province_sample > 0) else 0
        if province_value == 0:
            fail(f"vegetation at ({x:.1f}, {z:.1f}) has no province assignment")
        tree_provinces[province_value - 1] += 1
    if set(tree_provinces) != set(range(9)):
        fail(f"vegetation is not distributed across all provinces: {dict(tree_provinces)}")
    if not (DATA / "srilanka_heightmap.bin").is_file():
        fail("terrain heightmap is missing")

    print(
        "Sri Lanka map integrity OK: "
        f"{len(province_ids)} provinces, {len(world['landmarks'])} PBR landmark GLBs, "
        f"{len(SETTLEMENT_MODELS)} PBR settlement GLBs, "
        f"{len(roads)} road routes ({bridge_count} bridges, {tunnel_count} tunnels), "
        f"{len(osm_roads)} OSM ways: {dict(sorted(road_types.items()))}, "
        f"{len(buildings)} settlement cells, {len(world['trees'])} land vegetation placements "
        f"across provinces: {dict(sorted(tree_provinces.items()))}."
    )


if __name__ == "__main__":
    main()
