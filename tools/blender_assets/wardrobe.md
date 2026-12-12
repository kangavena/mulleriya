# Mulleriya wardrobe

The starter bodies, eyes, brows and hairstyles are adapted from [Quaternius Universal Base Characters Standard](https://quaternius.com/packs/universalbasecharacters.html) (CC0). Extract the Standard archive under `tools/third_party/quaternius/standard/`, retaining its top-level `Universal Base Characters[Standard]` folder. The original archive used here has SHA-256 `fdbf1804c90dfc1ea03e992bff7da2dfd1a79318e13270a660180f9308455f40`.

The Blender generator fits the source T-pose to the existing 18-joint animation skeleton and splits the mesh into compatible regions. The starter GLBs include alternative head meshes. Select exactly one hairstyle or none, one eyebrow pair, and an optional beard. The in-game and web wardrobe hide these pieces under the mask. The source rig and original files remain in the extracted archive.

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

Snapshot byte 25 stores one plus the style value. Zero requests the default. The low three style bits select shaved, buzzed, short crop, side part, buns or long hair. Bit 3 enables the beard and bit 4 selects soft brows.

Snapshot byte 24 carries the appearance code. Zero selects legacy visuals. Codes 1–32 select male and 33–64 select female. Subtract one and read the low five bits for clothing. The server keeps the first appearance received per connection. Clients and servers must both run the update for other players to see the look. These codes are cosmetic preferences only. No payment or purchase verification is implemented.
