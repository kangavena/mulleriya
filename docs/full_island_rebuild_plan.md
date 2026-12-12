# Mulleriya full-island rebuild plan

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

- Run map integrity tests for all 9 provinces and all landmark assets.
- Play each province in defend and attack modes.
- Test walk, sprint, jump, vehicles, bots, loot, spawn clearance and multiplayer synchronization.
- Rebuild the browser package, deploy the live folder, verify the URL, then push the commit.

The work proceeds continuously through these stages. Intermediate commits stay small enough to roll back while the live link remains usable.
