# Mulleriya full-island rebuild plan

## Current map status

- Geographic layer: 9 provinces, source-aligned geoBoundaries mask, stitched OSM coastline with 236 closed rings, compact province ownership lookup, 17,596 road routes (including 24 tagged bridges and 2 tunnels), 665 railway segments, 10,815 OSM waterways, OSM landcover ways, and merged major lake layers.
- Landmark layer: 61 reference-placed landmark entries have matching GLB assets. These are reference-guided, gameplay-scale models, not photogrammetric survey replicas.
- Settlement layer: about 3.4 million OSM footprints are represented by 69,218 5 m-cell building instances using representative OSM dimensions, orientation, and use with 15 UV-mapped PBR GLB archetypes, including a province-inspired residential style for each province. Rebuilding every individual building and local street block accurately remains unfinished.
- Vegetation layer: 7,000 province-balanced, instanced trees and tea bushes use OSM forest, plantation, scrub, wetland, and park ways and assembled multipolygon relations as placement signals.
- Verification so far: `tools/validate_srilanka_map.py` passes for all provinces, landmarks, PBR assets, roads, settlements, and vegetation; the headless dedicated server starts, and a local ENet client successfully received 48 outpost states. Full attack/defend gameplay and movement synchronization still need a playable-client pass.
- Final APK/browser release and full per-province play/multiplayer verification are intentionally deferred until the remaining map/model work is complete.

## Stage 1. Geographic foundation

- Keep the authentic 9-province GPS projection and coastline as the single source of truth.
- Validate every landmark against its province and terrain height.
- Export the main A-road network, important bridges, river corridors and coastal routes into world data.
- Render roads at runtime from the same GPS centerlines used by the map textures.

## Stage 2. Landmark reconstruction

Rebuild each province as a self-contained batch using public reference photographs and official site information.

1. Western Province — Colombo, Galle Face, Lotus Tower, Fort, Kelaniya, Kalutara and surrounding city structures.
2. Southern Province — Galle Fort, Lighthouse, Matara, Hambantota, Yala and coastal settlements.
3. Central Province — Kandy, Temple of the Tooth, lake edge, Nuwara Eliya and Sigiriya region.
4. Northern Province — Jaffna Fort, Nallur, library, Mannar, Vavuniya and Elephant Pass.
5. Eastern Province — Trincomalee Fort, oil tanks, Batticaloa lagoon bridge and Arugam Bay.
6. North Central Province — Anuradhapura, Ruwanwelisaya, tanks and Polonnaruwa.
7. North Western Province — Kurunegala, Athugala, Puttalam and Kalpitiya.
8. Uva Province — Ella, Nine Arch Bridge, Badulla, Dunhinda and Kataragama.
9. Sabaragamuwa Province — Ratnapura, gem pits, Sinharaja and river valleys.

Every model receives separate geometry parts, UV coordinates, albedo, normal and roughness materials. Spawn points, bots, loot, vehicles and outposts are checked against the model footprint.

## Stage 3. World detail

- Add province-specific architecture, vegetation, water bodies, bridges, rail corridors and road junctions.
- Keep the mobile renderer within the Godot compatibility constraints with distance culling and chunked terrain.
- Keep all models usable in the browser build and dedicated server.

## Stage 4. Verification and release

- Run `python3 tools/validate_srilanka_map.py` to check all province boundaries, landmark GLB/PBR/UV assets, settlement coverage, roads, and vegetation data.
- Run map integrity tests for all 9 provinces and all landmark assets.
- Play each province in defend and attack modes.
- Test walk, sprint, jump, vehicles, bots, loot, spawn clearance and multiplayer synchronization.
- Rebuild the browser package, deploy the live folder, verify the URL, then push the commit.

The work proceeds continuously through these stages. Intermediate commits stay small enough to roll back while the live link remains usable.
