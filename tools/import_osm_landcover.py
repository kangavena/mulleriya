#!/usr/bin/env python3
"""Rasterize mapped Sri Lankan forest, plantation, scrub, wetland, and park areas."""
import sys

import osmium
import numpy as np
from PIL import Image, ImageDraw

LON_MIN, LON_MAX = 79.64, 81.89
LAT_MIN, LAT_MAX = 5.91, 9.84
LON_CENTER = (LON_MIN + LON_MAX) * 0.5
LAT_CENTER = (LAT_MIN + LAT_MAX) * 0.5
SCALE = 920.0
WIDTH, HEIGHT = 1024, 1536

# Pixel classes consumed by tools/srilanka_geo.py:
# 0 unclassified, 1 forest/wood, 2 plantation/orchard, 3 scrub/grass,
# 4 wetland, 5 public green space.
PRIORITY = {1: 1, 2: 2, 3: 3, 5: 4, 4: 5}


def class_for(tags):
    natural = tags.get("natural", "")
    landuse = tags.get("landuse", "")
    crop = tags.get("crop", "") or tags.get("plant", "")
    wetland = tags.get("wetland", "")
    if natural == "wetland" or wetland or landuse == "salt_pond":
        return 4
    if landuse in {"forest", "wood"} or natural in {"wood", "tree_row"}:
        return 1
    if landuse in {"plantation", "orchard", "vineyard"} or crop in {"tea", "rubber", "coconut", "palm_oil"}:
        return 2
    if natural in {"scrub", "heath", "grassland"} or landuse in {"grass", "meadow", "recreation_ground"}:
        return 3
    if tags.get("leisure", "") in {"park", "garden", "nature_reserve"}:
        return 5
    return 0


class Cover(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.pixels = np.zeros((HEIGHT, WIDTH), dtype=np.uint8)
        self.priority = np.zeros((HEIGHT, WIDTH), dtype=np.uint8)
        self.counts = {i: 0 for i in range(1, 6)}

    def way(self, way):
        kind = class_for(way.tags)
        if not kind:
            return
        points = []
        for node in way.nodes:
            if not node.location.valid():
                continue
            lon, lat = node.lon, node.lat
            if not (LON_MIN <= lon <= LON_MAX and LAT_MIN <= lat <= LAT_MAX):
                continue
            px = round((lon - LON_MIN) / (LON_MAX - LON_MIN) * (WIDTH - 1))
            py = round((LAT_MAX - lat) / (LAT_MAX - LAT_MIN) * (HEIGHT - 1))
            points.append((px, py))
        if len(points) < 3:
            return
        # Rasterize each polygon into its local bounding rectangle rather than
        # clearing a full-island image for every way.
        x0 = max(0, min(p[0] for p in points))
        y0 = max(0, min(p[1] for p in points))
        x1 = min(WIDTH - 1, max(p[0] for p in points))
        y1 = min(HEIGHT - 1, max(p[1] for p in points))
        local = Image.new("L", (x1 - x0 + 1, y1 - y0 + 1), 0)
        ImageDraw.Draw(local).polygon([(x - x0, y - y0) for x, y in points], fill=1)
        pixels = np.asarray(local, dtype=np.uint8) > 0
        rank = PRIORITY[kind]
        current_priority = self.priority[y0:y1 + 1, x0:x1 + 1]
        take = pixels & (current_priority <= rank)
        if not np.any(take):
            return
        current = self.pixels[y0:y1 + 1, x0:x1 + 1]
        current[take] = kind
        current_priority[take] = rank
        self.counts[kind] += 1


def main(pbf_path, output_path):
    handler = Cover()
    handler.apply_file(pbf_path, locations=True, idx="flex_mem")
    Image.fromarray(handler.pixels, mode="L").save(output_path, optimize=True)
    pixels = handler.pixels
    totals = {kind: int(np.count_nonzero(pixels == kind)) for kind in range(1, 6)}
    print("OSM landcover polygons:", handler.counts, "raster pixels:", totals, "->", output_path)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python3 tools/import_osm_landcover.py <sri-lanka.osm.pbf> <srilanka_landcover.png>")
    main(sys.argv[1], sys.argv[2])
