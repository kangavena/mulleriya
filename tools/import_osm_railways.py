#!/usr/bin/env python3
"""Import Sri Lankan mapped railway alignments into the game's GPS projection."""
import json
import math
import sys

import osmium

LON_MIN, LON_MAX = 79.64, 81.89
LAT_MIN, LAT_MAX = 5.91, 9.84
LON_CENTER = (LON_MIN + LON_MAX) * 0.5
LAT_CENTER = (LAT_MIN + LAT_MAX) * 0.5
SCALE = 920.0
INCLUDE = {"rail", "narrow_gauge", "light_rail", "tram"}


def project(lon: float, lat: float) -> tuple[float, float]:
    return (lon - LON_CENTER) * SCALE, (LAT_CENTER - lat) * SCALE


class Railways(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.routes = []

    def way(self, way):
        kind = way.tags.get("railway", "")
        if kind not in INCLUDE:
            return
        points = []
        previous = None
        for node in way.nodes:
            if not node.location.valid():
                continue
            lon, lat = node.lon, node.lat
            if not (LON_MIN <= lon <= LON_MAX and LAT_MIN <= lat <= LAT_MAX):
                continue
            x, z = project(lon, lat)
            if previous is None or math.hypot(x - previous[0], z - previous[1]) >= 2.0:
                points.append({"x": round(x, 1), "z": round(z, 1)})
                previous = (x, z)
        if len(points) >= 2:
            self.routes.append({
                "id": int(way.id),
                "kind": kind,
                "name": way.tags.get("name", ""),
                "bridge": way.tags.get("bridge", "no") not in {"no", ""},
                "tunnel": way.tags.get("tunnel", "no") not in {"no", ""},
                "usage": way.tags.get("usage", ""),
                "points": points,
            })


def main(pbf_path: str, output_path: str):
    handler = Railways()
    handler.apply_file(pbf_path, locations=True, idx="flex_mem")
    with open(output_path, "w", encoding="utf-8") as out:
        json.dump({
            "source": "OpenStreetMap contributors (ODbL)",
            "routes": handler.routes,
        }, out, separators=(",", ":"))
    print("OSM railways exported", len(handler.routes), "routes to", output_path)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python3 tools/import_osm_railways.py <sri-lanka.osm.pbf> <srilanka_railways.json>")
    main(sys.argv[1], sys.argv[2])
