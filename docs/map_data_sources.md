# Map data sources

- Sri Lanka main road geometry is derived from the [Geofabrik Sri Lanka OpenStreetMap extract](https://download.geofabrik.de/asia/sri-lanka.html).
- OpenStreetMap data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the Open Database License (ODbL).
- The mobile settlement layer is derived from OSM building footprints using `tools/import_osm_buildings.py`. It groups the compressed island's footprints into 20 m game cells and preserves local density, known storeys, and major use classes. Current data represents about 3.4 million source footprints as 8,290 game-scale building masses; it is not a one-to-one survey model of every OSM building.
- Rivers, canals, streams, and large mapped lake/reservoir outlines are extracted with `tools/import_osm_waterways.py`; waterway lines are merged into spatial meshes at runtime.
- Railway centerlines are extracted with `tools/import_osm_railways.py`; the game renders sector-merged rails and sleepers and raises mapped bridge segments slightly above terrain.
- Province boundaries and the coastline are derived from the [geoBoundaries Sri Lanka ADM1 release](https://www.geoboundaries.org/api/), sourced from OpenStreetMap / Wambacher (2017), ODbL 1.0.
- The land-only coastline comes from [Natural Earth 1:10m Admin 0](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-0-countries/), public domain. It drives terrain and ocean edges; province ownership follows the higher-resolution ADM1 polygons independently.
- Terrain elevations use public [SRTM 1 arc-second tiles](https://elevation-tiles-prod.s3.amazonaws.com/skadi/), distributed by AWS Terrain Tiles.
- Province masks use a 960×1600 geoBoundaries raster in the same 920 units/degree projection as the game. The runtime lookup is stored as compact province-index bytes in `srilanka_province_lookup.bin`; the lower-resolution Natural Earth coastline is kept separate so it cannot erase narrow peninsulas from province ownership.
- The map currently contains 52 reference-placed landmark anchors, 14,352 road routes (11 named national corridors plus the OSM road extract), and 665 mapped railway segments. The world remains compressed to 2400×4000 game units, so location and route geometry are geographic projections while buildings and landmark meshes are gameplay-scale approximations.
- Province boundaries, landmark coordinates, river routes, and major lake approximations are maintained in `tools/srilanka_geo.py` and exported to the Godot world data.

To regenerate the settlement data from a Geofabrik extract, install the Python `osmium` package and run:

```sh
python3 tools/import_osm_buildings.py sri-lanka-latest.osm.pbf godot_client/assets/data/srilanka_buildings.json
python3 tools/import_osm_waterways.py sri-lanka-latest.osm.pbf godot_client/assets/data/srilanka_waterways.json
python3 tools/import_osm_railways.py sri-lanka-latest.osm.pbf godot_client/assets/data/srilanka_railways.json
```
