# Map data sources

- Sri Lanka main road geometry is derived from the [Geofabrik Sri Lanka OpenStreetMap extract](https://download.geofabrik.de/asia/sri-lanka.html). Road bridge, tunnel, layer, class, and surface tags are kept on the road sidecar; the renderer raises bridge decks above water and adds parapets.
- OpenStreetMap data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the Open Database License (ODbL).
- The mobile settlement layer is derived from OSM building footprints using `tools/import_osm_buildings.py`. It groups the compressed island's footprints into 10 m game cells and preserves local density, known storeys, orientation, use class, and province. Current data represents about 3.4 million source footprints as 24,195 GLB archetype instances across ten building styles, including four province-specific residential forms; it is not a one-to-one survey model of every OSM building.
- Rivers, canals, streams, and large mapped lake/reservoir outlines are extracted with `tools/import_osm_waterways.py`; waterway lines are merged into spatial meshes at runtime.
- Mapped OSM forest/wood, plantation/orchard, scrub/grass, wetland, and public green-space ways and assembled multipolygon relations are rasterized by `tools/import_osm_landcover.py`. The map places 7,000 province-balanced, sector-instanced palms, tropical trees, and tea bushes; landcover, elevation, and provincial vegetation patterns guide species, while tree positions remain gameplay samples rather than mapped individual trees.
- Railway centerlines are extracted with `tools/import_osm_railways.py`; the game renders sector-merged rails and sleepers and raises mapped bridge segments slightly above terrain.
- Province boundaries are derived from the [geoBoundaries Sri Lanka ADM1 release](https://www.geoboundaries.org/api/), sourced from OpenStreetMap / Wambacher (2017), ODbL 1.0.
- The high-resolution land-only coastline is stitched from OSM `natural=coastline` ways with `tools/import_osm_coastline.py`. Closed rings preserve the Jaffna peninsula, islands, and coastal lagoon outlines; it drives terrain and ocean edges independently from ADM1 province ownership.
- Terrain elevations use public [SRTM 1 arc-second tiles](https://elevation-tiles-prod.s3.amazonaws.com/skadi/), distributed by AWS Terrain Tiles.
- Province masks use a 960×1600 geoBoundaries raster in the same 920 units/degree projection as the game. The runtime lookup is stored as compact province-index bytes in `srilanka_province_lookup.bin`; it is not clipped by the coastline raster, so narrow peninsulas remain assigned to their provinces.
- The map currently contains 61 reference-placed landmark anchors, 17,596 road routes (11 named national corridors plus 17,585 OSM roads, tracks, and paths, including 24 tagged bridges and 2 tunnels), and 665 mapped railway segments. All 61 landmarks sample land pixels and their expected province lookup IDs. The world remains compressed to 2400×4000 game units, so location and route geometry are geographic projections while buildings and landmark meshes are gameplay-scale approximations.
- Province boundaries, landmark coordinates, river routes, and major lake approximations are maintained in `tools/srilanka_geo.py` and exported to the Godot world data.

To regenerate the settlement data from a Geofabrik extract, install the Python `osmium` package and run:

```sh
python3 tools/import_osm_buildings.py sri-lanka-latest.osm.pbf godot_client/assets/data/srilanka_buildings.json
python3 tools/import_osm_waterways.py sri-lanka-latest.osm.pbf godot_client/assets/data/srilanka_waterways.json
python3 tools/import_osm_railways.py sri-lanka-latest.osm.pbf godot_client/assets/data/srilanka_railways.json
python3 tools/import_osm_coastline.py sri-lanka-latest.osm.pbf godot_client/assets/data/srilanka_coastline.png
python3 tools/import_osm_landcover.py sri-lanka-latest.osm.pbf godot_client/assets/data/srilanka_landcover.png
```
