"""Build six lightweight, textured-ready GLB archetypes for OSM settlement cells."""
import bpy
import os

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
    for build in (residential, commercial, industrial, civic, religious, transport):
        build()
