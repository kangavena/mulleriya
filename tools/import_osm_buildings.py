#!/usr/bin/env python3
"""Reduce OSM building footprints to a mobile-friendly Sri Lanka settlement layer.

Input: Geofabrik Sri Lanka OSM PBF (ODbL). Output uses the same compressed map
projection as tools/srilanka_geo.py and groups footprints into 5 m game cells.
Each occupied cell carries the local footprint count, representative footprint
dimensions and orientation, tallest known storey count, and dominant use class.
"""
import json
import math
import sys
from collections import Counter

import osmium
import os
import numpy as np
from PIL import Image

WORLD_W, WORLD_H = 2400.0, 4000.0
# 10 m cells retain town silhouettes while opening playable space between homes.
CELL = float(os.environ.get("MULLERIYA_BUILDING_CELL", "10"))
LON_MIN, LON_MAX = 79.64, 81.89
LAT_MIN, LAT_MAX = 5.91, 9.84
LON_CENTER = (LON_MIN + LON_MAX) * 0.5
LAT_CENTER = (LAT_MIN + LAT_MAX) * 0.5
SCALE = 920.0

# These ids map to the compact palette in IslandTerrainBuilder.gd.
KIND_IDS = {
    "residential": 0, "commercial": 1, "industrial": 2,
    "civic": 3, "religious": 4, "transport": 5,
}
KIND_BY_TAG = {
    "commercial": 1, "retail": 1, "office": 1, "hotel": 1,
    "industrial": 2, "warehouse": 2, "manufacture": 2,
    "school": 3, "university": 3, "college": 3, "hospital": 3,
    "government": 3, "civic": 3, "public": 3, "stadium": 3,
    "temple": 4, "church": 4, "mosque": 4, "monastery": 4,
    "train_station": 5, "transportation": 5, "hangar": 5,
}
KIND_PRIORITY = {0: 0, 1: 1, 2: 2, 5: 3, 3: 4, 4: 5}


def project(lon: float, lat: float) -> tuple[float, float]:
    return (lon - LON_CENTER) * SCALE, (LAT_CENTER - lat) * SCALE


def levels(tags) -> int:
    raw = tags.get("building:levels") or tags.get("building:levels:underground")
    if raw:
        try:
            return max(1, min(30, round(float(raw))))
        except ValueError:
            pass
    raw_height = tags.get("height", "")
    try:
        return max(1, min(30, round(float(raw_height.replace("m", "").strip()) / 3.2)))
    except (ValueError, AttributeError):
        return 1


class Buildings(osmium.SimpleHandler):
    def __init__(self, province_mask=None):
        super().__init__()
        self.cells: dict[tuple[int, int], dict] = {}
        self.seen = 0
        self.province_mask = province_mask

    def province_at(self, x, z):
        if self.province_mask is None:
            return -1
        height, width = self.province_mask.shape
        ix = int(round((x + WORLD_W * 0.5) / WORLD_W * (width - 1)))
        iz = int(round((z + WORLD_H * 0.5) / WORLD_H * (height - 1)))
        value = int(self.province_mask[iz, ix])
        return value - 1 if value > 0 else -1

    def way(self, way):
        if not way.tags.get("building"):
            return
        points = []
        for node in way.nodes:
            if not node.location.valid():
                return
            lon, lat = node.lon, node.lat
            if not (LON_MIN <= lon <= LON_MAX and LAT_MIN <= lat <= LAT_MAX):
                continue
            points.append(project(lon, lat))
        if len(points) < 3:
            return
        cx = sum(p[0] for p in points) / len(points)
        cz = sum(p[1] for p in points) / len(points)
        if not (-WORLD_W * 0.5 <= cx < WORLD_W * 0.5 and -WORLD_H * 0.5 <= cz < WORLD_H * 0.5):
            return
        gx = int((cx + WORLD_W * 0.5) // CELL)
        gz = int((cz + WORLD_H * 0.5) // CELL)
        tags = way.tags
        raw_kind = tags.get("building", "yes")
        kind = KIND_BY_TAG.get(raw_kind, KIND_BY_TAG.get(tags.get("amenity", ""), 0))
        floors = levels(tags)
        province_id = self.province_at(cx, cz)
        # Keep the meaningful civic/industrial use when several footprints share a cell.
        # Preserve the dominant axis and aspect ratio of an actual OSM footprint.
        longest = (0.0, 0.0)
        for i, point in enumerate(points):
            following = points[(i + 1) % len(points)]
            dx, dz = following[0] - point[0], following[1] - point[1]
            length = dx * dx + dz * dz
            if length > longest[0]:
                longest = (length, math.atan2(dz, dx))
        angle = longest[1]
        cosine, sine = math.cos(angle), math.sin(angle)
        along = [p[0] * cosine + p[1] * sine for p in points]
        across = [-p[0] * sine + p[1] * cosine for p in points]
        span_a = max(along) - min(along)
        span_b = max(across) - min(across)
        aspect = max(span_a, span_b) / max(min(span_a, span_b), 0.01)
        footprint_area = abs(sum(
            points[i][0] * points[(i + 1) % len(points)][1]
            - points[(i + 1) % len(points)][0] * points[i][1]
            for i in range(len(points))
        )) * 0.5

        cell = self.cells.setdefault((gx, gz), {
            "n": 0, "levels": 1, "kind": 0, "priority": -1,
            "score": -1.0, "x": cx, "z": cz, "aspect": 1.0, "angle": 0.0,
            "span_long": 0.0, "span_short": 0.0, "province": province_id,
        })
        cell["n"] += 1
        cell["levels"] = max(cell["levels"], floors)
        score = KIND_PRIORITY[kind] * 1_000_000.0 + floors * 10_000.0 + footprint_area * 100.0 + len(points)
        if score > cell["score"]:
            cell["kind"] = kind
            cell["score"] = score
            cell["x"], cell["z"] = cx, cz
            cell["aspect"], cell["angle"] = min(6.0, aspect), angle
            cell["span_long"], cell["span_short"] = max(span_a, span_b), min(span_a, span_b)
            cell["province"] = province_id
        self.seen += 1


def main(pbf_path: str, output_path: str):
    boundary_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "godot_client", "assets", "data", "srilanka_province_boundary.png"))
    province_mask = np.asarray(Image.open(boundary_path).convert("L"), dtype=np.uint8) if os.path.exists(boundary_path) else None
    handler = Buildings(province_mask)
    handler.apply_file(pbf_path, locations=True, idx="flex_mem")
    result = []
    kinds = Counter()
    for (gx, gz), cell in sorted(handler.cells.items()):
        kinds[cell["kind"]] += 1
        # x, z, count, floors, use, aspect, angle, province, long/short footprint spans.
        result.append([
            round(cell["x"], 1), round(cell["z"], 1),
            min(255, cell["n"]), cell["levels"], cell["kind"],
            round(cell["aspect"], 2), round(cell["angle"], 3), cell["province"],
            round(cell["span_long"], 3), round(cell["span_short"], 3),
        ])
    with open(output_path, "w", encoding="utf-8") as out:
        json.dump({"source": "OpenStreetMap contributors (ODbL)", "cell_m": CELL,
                   "footprints_seen": handler.seen, "buildings": result},
                  out, separators=(",", ":"))
    print("OSM building cells:", len(result), "from", handler.seen,
          "footprints; use classes:", dict(kinds), "->", output_path)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python3 tools/import_osm_buildings.py <sri-lanka.osm.pbf> <srilanka_buildings.json>")
    main(sys.argv[1], sys.argv[2])
