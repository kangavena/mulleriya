"""Build six lightweight, textured-ready GLB archetypes for OSM settlement cells."""
import bpy
import os
import sys

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "godot_client", "assets", "models"))


def material(name, color, roughness=0.82):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    return mat


PLASTER = material("island plaster", (0.72, 0.66, 0.53))
WHITE = material("painted lime", (0.86, 0.82, 0.70))
BRICK = material("laterite brick", (0.42, 0.20, 0.12))
TILE = material("clay roof tile", (0.38, 0.13, 0.075))
TIN = material("weathered corrugated metal", (0.29, 0.34, 0.34), 0.62)
GLASS = material("dark window glass", (0.075, 0.14, 0.16), 0.28)
WOOD = material("painted timber", (0.24, 0.15, 0.085))
GOLD = material("temple brass", (0.72, 0.48, 0.14), 0.4)
BLUE = material("shopfront blue", (0.12, 0.30, 0.42), 0.42)


def clear():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def box(name, loc, dims, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    return obj


def roof(name, loc, dims, mat, rotation_x=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    obj.rotation_euler[0] = rotation_x
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    return obj


def cone(name, loc, r1, r2, depth, mat, vertices=12):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=r1, radius2=r2, depth=depth, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def finish(name):
    # One mesh object with multiple material primitives is compatible with
    # MultiMesh instancing while retaining separate PBR surfaces.
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    meshes[0].name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT, name + ".glb"),
        export_format="GLB",
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
    )


def residential():
    clear()
    box("raised concrete plinth", (0, 0, 0.25), (7.5, 6.5, 0.5), BRICK)
    box("single storey plaster house", (0, 0, 2.0), (6.8, 5.8, 3.2), PLASTER)
    roof("front veranda", (0, -3.25, 1.65), (7.2, 1.2, 0.25), TILE)
    box("veranda posts", (-2.8, -3.35, 1.35), (0.18, 0.18, 2.5), WOOD)
    box("veranda post", (2.8, -3.35, 1.35), (0.18, 0.18, 2.5), WOOD)
    for x in (-2.0, 0.0, 2.0):
        box("front window", (x, -2.94, 2.05), (0.78, 0.12, 1.05), GLASS)
    roof("front sloped roof plane", (0, 4.42, -1.65), (8.3, 3.9, 0.3), TILE, -0.46)
    roof("rear sloped roof plane", (0, 4.42, 1.65), (8.3, 3.9, 0.3), TILE, 0.46)
    box("roof ridge", (0, 4.72, 0), (8.35, 0.22, 0.28), BRICK)
    finish("settlement_residential")


def residential_north():
    clear()
    box("raised northern house plinth", (0, 0, 0.3), (7.8, 7.0, 0.6), BRICK)
    box("courtyard house lime walls", (0, 0.0, 2.15), (6.9, 6.0, 3.1), WHITE)
    box("shaded entrance veranda", (0, -3.1, 1.7), (7.5, 1.4, 0.25), TILE)
    for x in (-2.8, 2.8): box("veranda timber post", (x, -3.45, 1.4), (.2, .2, 2.5), WOOD)
    for x in (-2.1, 0, 2.1): box("deep set shutter window", (x, -3.05, 2.1), (.7, .12, 1.0), WOOD)
    roof("red clay pitched roof", (0, 4.1, 0), (8.3, 7.4, .3), TILE)
    box("courtyard compound wall", (0, 0, .8), (8.1, .2, .6), PLASTER)
    finish("settlement_residential_north")


def residential_highland():
    clear()
    box("stone bungalow plinth", (0, 0, .4), (8.0, 7.2, .8), BRICK)
    box("upcountry bungalow body", (0, 0, 2.7), (7.2, 6.4, 3.8), WOOD)
    box("lime wall panels", (0, .1, 2.5), (6.8, 5.9, 3.2), PLASTER)
    roof("wide bungalow eaves", (0, 4.7, 0), (8.4, 7.5, .35), TILE)
    for x in (-3, -1.5, 0, 1.5, 3):
        box("deep verandah column", (x, -3.4, 2.2), (.22, .22, 3.6), WOOD)
        box("verandah balustrade", (x, -3.4, 1.1), (.12, .12, .65), WHITE)
    box("stone chimney", (2.5, 1.7, 5.5), (.7, .8, 2.0), BRICK)
    finish("settlement_residential_highland")


def residential_urban():
    clear()
    box("urban row house ground", (0, 0, 1.6), (7.7, 6.4, 2.6), BRICK)
    box("urban row house first floor", (0, 0, 4.0), (7.5, 6.2, 2.4), PLASTER)
    box("urban row house upper floor", (0, 0, 6.25), (7.3, 6.0, 2.1), WHITE)
    box("shopfront glazing", (0, -3.25, 1.3), (5.8, .12, 1.8), GLASS)
    for y,z,width in [(-3.2, 3.8, 6.9), (-3.15, 6.0, 6.6)]:
        box("projecting concrete balcony", (0, y, z), (width, .5, .22), BRICK)
        for x in (-2.8, -1.4, 0, 1.4, 2.8): box("balcony rail post", (x, y-.1, z+.35), (.08, .08, .65), WOOD)
    for z in (4.8, 7.0):
        for x in (-2.2, 0, 2.2): box("urban window", (x, -3.14, z), (1.0, .12, .8), GLASS)
    box("flat roof parapet", (0, 0, 7.55), (7.6, 6.3, .35), WHITE)
    finish("settlement_residential_urban")


def residential_south():
    clear()
    box("coastal house foundation", (0, 0, .3), (7.7, 6.8, .6), BRICK)
    box("coastal lime plaster walls", (0, 0, 2.1), (6.9, 5.9, 3.0), WHITE)
    box("shaded coastal veranda", (0, -3.15, 1.8), (7.6, 1.3, .25), TILE)
    for x in (-2.7, -1.0, 1.0, 2.7): box("veranda post", (x, -3.45, 1.45), (.18, .18, 2.6), WOOD)
    for x in (-2.2, 0, 2.2): box("timber shutter", (x, -3.02, 2.0), (.72, .12, .95), WOOD)
    roof("coastal terracotta roof", (0, 4.0, 0), (8.3, 7.4, .32), TILE)
    cone("air vent finial", (0, 0, 5.0), .4, .1, 1.0, WHITE, 8)
    finish("settlement_residential_south")


def residential_wayamba():
    clear()
    box("laterite plinth", (0, 0, .35), (7.8, 6.8, .7), BRICK)
    box("rural plaster house", (0, 0, 2.0), (6.7, 5.7, 2.9), PLASTER)
    box("deep shaded front veranda", (0, -3.1, 1.65), (7.4, 1.4, .25), TILE)
    for x in (-2.8, -1.0, 1.0, 2.8):
        box("timber veranda post", (x, -3.45, 1.35), (.18, .18, 2.5), WOOD)
    roof("broad clay roof front", (0, 3.75, 0), (8.5, 6.7, .3), TILE)
    box("roof ridge", (0, 4.0, 0), (8.5, .2, .3), BRICK)
    for x in (-2.1, 0, 2.1):
        box("shuttered window", (x, -2.91, 2.0), (.75, .12, .95), WOOD)
    finish("settlement_residential_wayamba")


def residential_dryzone():
    clear()
    box("dry zone raised plinth", (0, 0, .35), (8.0, 7.0, .7), BRICK)
    box("thick limewashed walls", (0, 0, 2.15), (6.8, 5.8, 3.0), WHITE)
    roof("deep overhanging clay roof", (0, 3.8, 0), (8.5, 7.2, .35), TILE)
    box("front veranda slab", (0, -3.15, 1.55), (7.6, 1.2, .22), TILE)
    for x in (-2.7, 0, 2.7):
        box("veranda support", (x, -3.45, 1.3), (.2, .2, 2.4), WOOD)
    for x in (-2.0, 0, 2.0):
        box("deep shaded window", (x, -2.96, 2.05), (.8, .12, 1.0), WOOD)
    box("small courtyard screen wall", (0, 3.0, .75), (5.8, .18, .8), BRICK)
    finish("settlement_residential_dryzone")


def residential_eastern():
    clear()
    box("raised coastal piers", (0, 0, .55), (7.5, 6.2, .65), BRICK)
    box("coastal house walls", (0, 0, 2.25), (6.6, 5.6, 2.8), WHITE)
    roof("wide rain-shedding roof", (0, 3.7, 0), (8.4, 6.8, .32), TILE)
    box("shaded front verandah", (0, -3.0, 1.8), (7.5, 1.25, .22), TILE)
    for x in (-2.8, -1.0, 1.0, 2.8):
        box("verandah timber post", (x, -3.35, 1.55), (.17, .17, 2.7), WOOD)
    for x in (-2.0, 0, 2.0):
        box("louvered opening", (x, -2.86, 2.2), (.82, .12, 1.1), WOOD)
    box("gable vent", (0, -2.89, 3.75), (1.2, .12, .45), BLUE)
    finish("settlement_residential_eastern")


def residential_sabaragamuwa():
    clear()
    box("stone raised foundation", (0, 0, .55), (7.7, 6.8, 1.1), BRICK)
    box("wet zone house body", (0, 0, 2.55), (6.7, 5.8, 3.0), PLASTER)
    roof("steep rain roof", (0, 3.8, 0), (8.3, 7.1, .34), TILE, .08)
    box("continuous covered veranda", (0, -3.15, 1.95), (7.8, 1.35, .25), TILE)
    for x in (-3.0, -1.5, 0, 1.5, 3.0):
        box("carved timber veranda post", (x, -3.48, 1.65), (.2, .2, 2.9), WOOD)
    for x in (-2.1, 0, 2.1):
        box("timber shutter window", (x, -2.96, 2.55), (.8, .12, 1.0), WOOD)
    box("upper timber gable", (0, 2.92, 4.25), (3.0, .16, .8), BRICK)
    finish("settlement_residential_sabaragamuwa")


def residential_uva():
    clear()
    box("hill house stone plinth", (0, 0, .6), (7.8, 6.9, 1.2), BRICK)
    box("hill house plaster body", (0, 0, 2.65), (6.8, 5.8, 3.0), WHITE)
    roof("steep gabled tile roof", (0, 3.7, 0), (8.4, 7.0, .34), TILE)
    box("front veranda", (0, -3.1, 1.95), (7.6, 1.3, .24), TILE)
    for x in (-2.8, -.95, .95, 2.8):
        box("timber veranda column", (x, -3.4, 1.65), (.2, .2, 2.9), WOOD)
    box("gable vent", (0, -2.94, 4.15), (1.2, .12, .5), BLUE)
    for x in (-2.0, 0, 2.0):
        box("shaded timber window", (x, -2.94, 2.6), (.82, .12, .95), WOOD)
    box("stone chimney", (2.65, 1.6, 5.0), (.65, .65, 1.4), BRICK)
    finish("settlement_residential_uva")


def commercial():
    clear()
    box("shop base", (0, 0, 0.25), (7.8, 6.5, 0.5), BRICK)
    box("two storey shop building", (0, 0, 3.35), (7.2, 5.8, 5.7), WHITE)
    box("shop canopy", (0, -3.15, 1.6), (7.6, 0.8, 0.2), BLUE)
    for x in (-2.3, 0, 2.3):
        box("shopfront glazing", (x, -2.94, 1.05), (1.8, 0.12, 1.55), GLASS)
        box("upper window", (x, -2.94, 3.65), (1.25, 0.12, 1.35), GLASS)
    box("flat parapet", (0, 0, 6.35), (7.5, 6.1, 0.35), PLASTER)
    finish("settlement_commercial")


def industrial():
    clear()
    box("warehouse base", (0, 0, 0.25), (8.0, 7.8, 0.5), BRICK)
    box("warehouse shell", (0, 0, 3.25), (7.6, 7.4, 5.5), TIN)
    roof("large metal roof", (0, 0, 6.2), (8.2, 8.0, 0.35), TIN)
    box("loading bay", (0, -3.78, 2.15), (3.0, 0.12, 3.8), WOOD)
    for x in (-3.0, 3.0):
        box("high clerestory", (x, -3.79, 4.8), (1.4, 0.1, 0.7), GLASS)
    finish("settlement_industrial")


def civic():
    clear()
    box("school plinth", (0, 0, 0.3), (8.0, 7.0, 0.6), BRICK)
    box("long civic hall", (0, 0, 2.5), (7.5, 6.4, 4.0), WHITE)
    for x in (-3.0, -1.5, 0, 1.5, 3.0):
        box("front colonnade", (x, -3.3, 2.1), (0.22, 0.22, 3.4), WOOD)
        box("high window", (x, -3.27, 3.0), (0.72, 0.12, 1.0), GLASS)
    roof("veranda roof", (0, -3.6, 3.85), (8.2, 1.2, 0.25), TILE)
    roof("hall roof", (0, 0, 4.65), (8.2, 7.1, 0.32), TILE)
    box("entry pediment", (0, -3.35, 4.35), (2.3, 0.3, 1.1), WHITE)
    finish("settlement_civic")


def religious():
    clear()
    box("temple plinth", (0, 0, 0.3), (8.0, 7.2, 0.6), BRICK)
    box("temple shrine hall", (0, 0, 2.3), (6.6, 5.6, 3.4), WHITE)
    roof("temple tiled roof", (0, 0, 4.2), (7.4, 6.3, 0.3), TILE)
    for x in (-2.5, 0, 2.5):
        box("temple entrance post", (x, -2.9, 1.8), (0.25, 0.25, 2.8), GOLD)
    cone("small shrine dome", (0, 0.8, 5.2), 1.3, 0.15, 2.2, WHITE, 24)
    cone("small shrine finial", (0, 0.8, 6.6), 0.35, 0.02, 1.2, GOLD, 12)
    finish("settlement_religious")


def transport():
    clear()
    box("station platform", (0, 0, 0.25), (8.0, 7.0, 0.5), BRICK)
    box("station hall", (0, 0.9, 2.1), (7.6, 4.7, 3.2), PLASTER)
    for x in (-2.6, -0.9, 0.9, 2.6):
        box("station opening", (x, -1.5, 1.6), (0.75, 0.12, 2.2), GLASS)
        box("platform canopy support", (x, -3.0, 1.75), (0.18, 0.18, 3.0), WOOD)
    roof("platform canopy", (0, -3.0, 3.3), (8.2, 2.2, 0.25), TIN)
    roof("station roof", (0, 0.9, 4.0), (8.1, 5.2, 0.3), TILE)
    finish("settlement_transport")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    builders = {
        build.__name__: build
        for build in (residential, commercial, industrial, civic, religious, transport, residential_north, residential_highland, residential_urban, residential_south, residential_wayamba, residential_dryzone, residential_eastern, residential_sabaragamuwa, residential_uva)
    }
    requested = set(sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else set()
    unknown = requested - builders.keys()
    if unknown:
        raise SystemExit("Unknown settlement archetype(s): " + ", ".join(sorted(unknown)))
    for name, build in builders.items():
        if not requested or name in requested:
            build()
