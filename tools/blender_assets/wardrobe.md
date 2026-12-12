# Mulleriya wardrobe

Run the following from the repository root with Blender 4.0.2 and Godot 4.7.2.

```sh
blender -b --python-exit-code 1 -P tools/blender_assets/build_kolam_blender.py
cd godot_client
godot --headless --import
XDG_DATA_HOME="$(mktemp -d)" godot --headless --script res://tests/wardrobe.gd
```

The generator overwrites the two Blender scenes, four GLBs and four preview renders. Keep edits in the generator or save hand-edited scenes separately. In the Blender scenes, unhide the Base_ objects and hide the costume objects to inspect the starter mesh. Each variant uses matching rest transforms within its own body type.

| Body | Starter | Kit 01 |
| --- | --- | --- |
| Male | avatar_male.glb | kolam_character.glb |
| Female | avatar_female.glb | kolam_female.glb |

Each complete GLB works on its own. Mixed outfits replace whole regions on the starter skeleton. The slot order in Wardrobe.gd and Studio is mask, hoodie, gloves, cargo pants and sneakers. The mask includes its underlying head and neck. Gloves include exposed fingers. Shoes are separate from socks.

In Studio select a model under Main Characters. Use Starter outfit or Full kit, then switch pieces. Save look stores the body and five toggles in this browser. The lower outliner is for inspecting individual meshes. In the game the Characters menu saves its own selection on the device. Classic presets remain available.

Snapshot byte 24 carries the appearance code. Zero selects legacy visuals. Codes 1–32 select male and 33–64 select female. Subtract one and read the low five bits for clothing. The server keeps the first appearance received per connection. Clients and servers must both run the update for other players to see the look. These codes are cosmetic preferences only. No payment or purchase verification is implemented.
