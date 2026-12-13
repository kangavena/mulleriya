# Map data sources

- Sri Lanka main road geometry is derived from the [Geofabrik Sri Lanka OpenStreetMap extract](https://download.geofabrik.de/asia/sri-lanka.html). Road bridge, tunnel, layer, class, and surface tags are kept on the road sidecar; the renderer raises bridge decks above water and adds parapets.
- OpenStreetMap data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the Open Database License (ODbL).
- The mobile settlement layer is derived from OSM building footprints using `tools/import_osm_buildings.py`. It groups the compressed island's footprints into 5 m game cells and preserves local density, known storeys, representative footprint dimensions, orientation, use class, and province. Current data represents about 3.4 million source footprints as 69,218 instances using 15 UV-mapped PBR GLB archetypes, including one residential visual style assigned to each province; these compact province-inspired styles are not claims that local housing is uniform or one-to-one survey models of every OSM building.
- Rivers, canals, streams, and large mapped lake/reservoir outlines are extracted with `tools/import_osm_waterways.py`; waterway lines are merged into spatial meshes at runtime.
- Mapped OSM forest/wood, plantation/orchard, scrub/grass, wetland, and public green-space ways and assembled multipolygon relations are rasterized by `tools/import_osm_landcover.py`. The map places 7,000 province-balanced, sector-instanced palms, tropical trees, and tea bushes; landcover, elevation, and provincial vegetation patterns guide species, while tree positions remain gameplay samples rather than mapped individual trees.
- Railway centerlines are extracted with `tools/import_osm_railways.py`; the game renders sector-merged rails and sleepers and raises mapped bridge segments slightly above terrain.
- Province boundaries are derived from the [geoBoundaries Sri Lanka ADM1 release](https://www.geoboundaries.org/api/), sourced from OpenStreetMap / Wambacher (2017), ODbL 1.0.
- The high-resolution land-only coastline is stitched from OSM `natural=coastline` ways with `tools/import_osm_coastline.py`. Closed rings preserve the Jaffna peninsula, islands, and coastal lagoon outlines; it drives terrain and ocean edges independently from ADM1 province ownership.
- Terrain elevations use public [SRTM 1 arc-second tiles](https://elevation-tiles-prod.s3.amazonaws.com/skadi/), distributed by AWS Terrain Tiles.
- Province masks use a 960×1600 geoBoundaries raster in the same 920 units/degree projection as the game. The runtime lookup is stored as compact province-index bytes in `srilanka_province_lookup.bin`; it is not clipped by the coastline raster, so narrow peninsulas remain assigned to their provinces.
- The map currently contains 61 reference-placed landmark anchors, 17,596 road routes (11 named national corridors plus 17,585 OSM roads, tracks, and paths, including 24 tagged bridges and 2 tunnels), and 665 mapped railway segments. All 61 landmarks sample land pixels and their expected province lookup IDs. The world remains compressed to 2400×4000 game units, so location and route geometry are geographic projections while buildings and landmark meshes are gameplay-scale approximations.
- Province boundaries, landmark coordinates, river routes, and major lake approximations are maintained in `tools/srilanka_geo.py` and exported to the Godot world data.

Residential style references include University of Moratuwa work on North Central dry-zone vernacular housing ([study](https://dl.lib.uom.lk/server/api/core/bitstreams/d8f91c02-f6d9-4ebc-8181-f43d7c042a76/content#page=47)), the Sri Lankan shelter tradition overview ([Defence Ministry publication](https://www.defence.lk/upload/ebooks/The%20Sri%20Lankan%20Tradition%20for%20Shelter.pdf)), and the Batticaloa development plan's account of Eastern Province traditional and colonial-era houses ([UDA plan](https://www.uda.gov.lk/attachments/devplan_detailed/Development%20Plans%202019-2030/Batticaloa/Batticaloa1.pdf#page=119)). Regional profiles are visual variation cues; current OSM use, footprint, height, and orientation data still determine each settlement cell.

To regenerate the settlement data from a Geofabrik extract, install the Python `osmium` package and run:

```sh
python3 tools/import_osm_buildings.py sri-lanka-latest.osm.pbf godot_client/assets/data/srilanka_buildings.json
python3 tools/import_osm_waterways.py sri-lanka-latest.osm.pbf godot_client/assets/data/srilanka_waterways.json
python3 tools/import_osm_railways.py sri-lanka-latest.osm.pbf godot_client/assets/data/srilanka_railways.json
python3 tools/import_osm_coastline.py sri-lanka-latest.osm.pbf godot_client/assets/data/srilanka_coastline.png
python3 tools/import_osm_landcover.py sri-lanka-latest.osm.pbf godot_client/assets/data/srilanka_landcover.png
```

After rebuilding the settlement archetypes in Blender, generate and pack the PBR material maps with:

```sh
blender -b --python tools/blender_assets/build_settlement_typologies.py
blender -b --python tools/blender_assets/optimize_landmark_glbs.py -- godot_client/assets/models/settlement_*.glb
```
