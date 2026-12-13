#!/usr/bin/env python3
"""Import Sri Lanka OSM river lines and major lake/reservoir water polygons."""
import json
import math
import sys

import osmium

WORLD_W, WORLD_H = 2400.0, 4000.0
LON_MIN, LON_MAX = 79.64, 81.89
LAT_MIN, LAT_MAX = 5.91, 9.84
LON_CENTER = (LON_MIN + LON_MAX) * 0.5
LAT_CENTER = (LAT_MIN + LAT_MAX) * 0.5
SCALE = 920.0
LINE_TYPES = {"river", "canal", "stream"}


def project(lon: float, lat: float) -> tuple[float, float]:
    return (lon - LON_CENTER) * SCALE, (LAT_CENTER - lat) * SCALE


class Water(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.routes = []
        self.lakes = []
        self.route_nodes = 0

    def way(self, way):
        waterway = way.tags.get("waterway", "")
        if waterway in LINE_TYPES:
            points = []
            previous = None
            for node in way.nodes:
                if not node.location.valid():
                    continue
                lon, lat = node.lon, node.lat
                if not (LON_MIN <= lon <= LON_MAX and LAT_MIN <= lat <= LAT_MAX):
                    continue
                point = project(lon, lat)
                if previous is None or math.hypot(point[0] - previous[0], point[1] - previous[1]) >= 0.75:
                    points.append(point)
                    previous = point
            if len(points) >= 2:
                self.routes.append({
                    "id": int(way.id), "type": waterway,
                    "name": way.tags.get("name", ""),
                    "points": [[round(x, 1), round(z, 1)] for x, z in points],
                })
                self.route_nodes += len(points)

        natural = way.tags.get("natural", "")
        water = way.tags.get("water", "")
        if natural != "water" and water not in {"lake", "reservoir"}:
            return
        points = []
        for node in way.nodes:
            if not node.location.valid():
                return
            if LON_MIN <= node.lon <= LON_MAX and LAT_MIN <= node.lat <= LAT_MAX:
                points.append(project(node.lon, node.lat))
        if len(points) < 4:
            return
        min_x, max_x = min(p[0] for p in points), max(p[0] for p in points)
        min_z, max_z = min(p[1] for p in points), max(p[1] for p in points)
        rx, rz = (max_x - min_x) * 0.5, (max_z - min_z) * 0.5
        if max(rx, rz) < 7.0 or min(rx, rz) < 2.0:
            return
        cx, cz = (min_x + max_x) * 0.5, (min_z + max_z) * 0.5
        if not (-WORLD_W * 0.5 <= cx <= WORLD_W * 0.5 and -WORLD_H * 0.5 <= cz <= WORLD_H * 0.5):
            return
        self.lakes.append({
            "id": "osm_water_%d" % int(way.id),
            "name": way.tags.get("name", "Water body"),
            "x": round(cx, 1), "z": round(cz, 1),
            "rx": round(min(rx, 250.0), 1), "rz": round(min(rz, 250.0), 1),
            "kind": water or "lake",
        })


def main(pbf_path: str, output_path: str):
    handler = Water()
    handler.apply_file(pbf_path, locations=True, idx="flex_mem")
    with open(output_path, "w", encoding="utf-8") as out:
        json.dump({
            "source": "OpenStreetMap contributors (ODbL)",
            "routes": handler.routes,
            "lakes": handler.lakes,
        }, out, separators=(",", ":"))
    print("OSM water:", len(handler.routes), "river/canal/stream routes,",
          handler.route_nodes, "route vertices,", len(handler.lakes), "large water polygons ->", output_path)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python3 tools/import_osm_waterways.py <sri-lanka.osm.pbf> <srilanka_waterways.json>")
    main(sys.argv[1], sys.argv[2])
