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

    def area(self, area):
        kind = class_for(area.tags)
        if not kind:
            return
        source_outers = list(area.outer_rings())
        outers = [self.project_ring(ring) for ring in source_outers]
        inners = [self.project_ring(inner) for outer in source_outers for inner in area.inner_rings(outer)]
        outers = [ring for ring in outers if len(ring) >= 3]
        inners = [ring for ring in inners if len(ring) >= 3]
        all_points = [point for ring in outers + inners for point in ring]
        if not outers or not all_points:
            return
        # Area callbacks include closed ways and assembled multipolygon
        # relations. Rasterize each feature into its clipped local bounding box.
        x0 = max(0, min(p[0] for p in all_points))
        y0 = max(0, min(p[1] for p in all_points))
        x1 = min(WIDTH - 1, max(p[0] for p in all_points))
        y1 = min(HEIGHT - 1, max(p[1] for p in all_points))
        if x1 < x0 or y1 < y0:
            return
        local = Image.new("L", (x1 - x0 + 1, y1 - y0 + 1), 0)
        drawer = ImageDraw.Draw(local)
        for ring in outers:
            drawer.polygon([(x - x0, y - y0) for x, y in ring], fill=1)
        for ring in inners:
            drawer.polygon([(x - x0, y - y0) for x, y in ring], fill=0)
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

    @staticmethod
    def project_ring(ring):
        points = []
        for node in ring:
            if not node.location.valid():
                continue
            px = round((node.lon - LON_MIN) / (LON_MAX - LON_MIN) * (WIDTH - 1))
            py = round((LAT_MAX - node.lat) / (LAT_MAX - LAT_MIN) * (HEIGHT - 1))
            points.append((px, py))
        return points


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
