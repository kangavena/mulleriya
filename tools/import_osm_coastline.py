#!/usr/bin/env python3
"""Stitch OSM coastline ways and rasterize the Sri Lanka land mask."""
import sys
from collections import defaultdict

import osmium
import numpy as np
from PIL import Image, ImageDraw

LON_MIN, LON_MAX = 79.64, 81.89
LAT_MIN, LAT_MAX = 5.91, 9.84
LON_CENTER = (LON_MIN + LON_MAX) * 0.5
LAT_CENTER = (LAT_MIN + LAT_MAX) * 0.5
WORLD_W, WORLD_H, SCALE = 2400.0, 4000.0, 920.0
WIDTH, HEIGHT = 1024, 1536


class Coast(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.ways = []

    def way(self, way):
        if way.tags.get("natural") != "coastline":
            return
        points = []
        for node in way.nodes:
            if not node.location.valid():
                return
            points.append((int(node.ref), float(node.lon), float(node.lat)))
        if len(points) < 2:
            return
        if any(LON_MIN <= lon <= LON_MAX and LAT_MIN <= lat <= LAT_MAX for _, lon, lat in points):
            self.ways.append(points)


def rings_from_ways(ways):
    at_node = defaultdict(list)
    for wi, way in enumerate(ways):
        at_node[way[0][0]].append(wi)
        at_node[way[-1][0]].append(wi)
    unused = set(range(len(ways)))
    rings = []
    open_chains = 0
    while unused:
        first = min(unused)
        start_node = ways[first][0][0]
        node = start_node
        coords = []
        closed = False
        for _ in range(len(ways) + 1):
            choices = [wi for wi in at_node[node] if wi in unused]
            if not choices:
                closed = node == start_node
                break
            wi = choices[0]
            unused.remove(wi)
            way = ways[wi]
            forward = way[0][0] == node
            ordered = way if forward else list(reversed(way))
            coords.extend((lon, lat) for _, lon, lat in (ordered if not coords else ordered[1:]))
            node = ordered[-1][0]
            if node == start_node:
                closed = True
                break
        if closed and len(coords) >= 4:
            rings.append(coords)
        else:
            open_chains += 1
    return rings, open_chains


def project(lon, lat):
    x = (lon - LON_CENTER) * SCALE
    z = (LAT_CENTER - lat) * SCALE
    return ((x + WORLD_W * .5) / WORLD_W * (WIDTH - 1),
            (z + WORLD_H * .5) / WORLD_H * (HEIGHT - 1))


def render(rings, output):
    land = np.zeros((HEIGHT, WIDTH), dtype=np.bool_)
    for ring in rings:
        coordinates = [project(lon, lat) for lon, lat in ring]
        layer = Image.new("1", (WIDTH, HEIGHT), 0)
        ImageDraw.Draw(layer).polygon(coordinates, fill=1)
        land ^= np.asarray(layer, dtype=np.bool_)
    Image.fromarray(land.astype(np.uint8) * 255, mode="L").save(output)
    return int(land.sum())


def main(pbf_path, output_path):
    handler = Coast()
    handler.apply_file(pbf_path, locations=True, idx="flex_mem")
    rings, open_chains = rings_from_ways(handler.ways)
    if open_chains:
        raise SystemExit("Refusing incomplete OSM shoreline: %d unclosed coastline chains" % open_chains)
    if not rings:
        raise SystemExit("No closed OSM coastline rings found")
    land_pixels = render(rings, output_path)
    print("OSM coast: %d ways -> %d closed rings, %d land pixels -> %s" %
          (len(handler.ways), len(rings), land_pixels, output_path))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python3 tools/import_osm_coastline.py <sri-lanka.osm.pbf> <srilanka_coastline.png>")
    main(sys.argv[1], sys.argv[2])
