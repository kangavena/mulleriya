"""Fit Quaternius Universal Base Characters Standard (CC0) to the Mulleriya rest pose."""

import json
import tempfile
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "third_party/quaternius/standard/Universal Base Characters[Standard]"
)
STYLES = ["Buzzed", "BuzzedFemale", "SimpleParted", "Buns", "Long", "Beard"]


def import_parts(path):
    # Several URIs in the Standard distribution contain a redundant _png suffix.
    doc = json.loads(path.read_text())
    for item in doc["images"]:
        if not (path.parent / item["uri"]).exists():
            item["uri"] = item["uri"].replace("_png.png", ".png")
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".gltf", mode="w") as tmp:
        json.dump(doc, tmp)
        tmp.flush()
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=tmp.name, import_pack_images=False)
    return list(set(bpy.data.objects) - before)


def generate(female, mats, rig):
    gender = "Female" if female else "Male"
    upper, wrist = (0.152, 0.641) if female else (0.212, 0.706)
    shoulder = 1.418 if female else 1.456
    height = 0.947 if female else 1
    breadth = 0.887 if female else 1
    objects = []
    textures = {}

    def prepare(material):
        for node in material.node_tree.nodes:
            if node.type != "TEX_IMAGE" or not node.image:
                continue
            image = node.image
            key = (Path(image.filepath).name, image.colorspace_settings.name)
            if key not in textures:
                if image.size[0] == 0:
                    raise ValueError(image.filepath)
                limit = 1024 if "Superhero" in key[0] else 512
                if image.size[0] > limit:
                    image.scale(limit, limit)
                image.pack()
                textures[key] = image
            node.image = textures[key]
        tree = material.node_tree
        bs = tree.nodes.get("Principled BSDF")
        color = bs.inputs["Base Color"]
        source = color.links[0].from_node
        if source.type == "MIX":
            tex = next(
                link.from_node
                for socket in source.inputs
                for link in socket.links
                if link.from_node.type == "TEX_IMAGE"
            )
            tree.links.new(tex.outputs["Color"], color)
            source = tex
        if "Hair" in material.name:
            tint = tree.nodes.new("ShaderNodeMix")
            tint.data_type = "RGBA"
            tint.blend_type = "MULTIPLY"
            tint.inputs[0].default_value = 1
            tint.inputs[7].default_value = (0.105, 0.065, 0.05, 1)
            tree.links.new(source.outputs[0], tint.inputs[6])
            tree.links.new(tint.outputs[2], color)
        if not bs.inputs["Roughness"].is_linked:
            tex = tree.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images["leather roughness"]
            tree.links.new(tex.outputs[0], bs.inputs["Roughness"])

    def fitted(v, arm):
        x, y, z = v
        sign = -1 if x < 0 else 1
        # Rotate the T-pose arms down, preserving the original shoulder blend weights.
        t = (abs(x) - upper) / (wrist - upper)
        drop = shoulder - z
        ax = 0.19 + 0.151 * min(t, 1) - 0.93 * drop
        az = 1.428 - 0.54 * max(0, t) - 0.26 * drop
        ay = y - 0.069 - 0.021 * t
        spread = max(0, min(1, (0.92 - z) / 0.76))
        bx = x * (0.96 if not female else 0.99) + sign * min(1, abs(x) / 0.07) * 0.065 * spread
        by = y - 0.038
        bz = z * (1.025 if female else 1) - 0.04
        return Vector(
            (
                bx * (1 - arm) + sign * ax * breadth * arm,
                by * (1 - arm) + ay * arm,
                height * (bz * (1 - arm) + az * arm),
            )
        )

    def build(name, source, coords, entries, materials, weights):
        used = sorted({i for face, _ in entries for i in face.vertices})
        offsets = {v: i for i, v in enumerate(used)}
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(
            [coords[v] for v in used], [], [[offsets[i] for i in face.vertices] for face, _ in entries]
        )
        uv = mesh.uv_layers.new()
        original = source.data.uv_layers.active.data
        for mat in materials:
            mesh.materials.append(mat)
        for out, (face, material) in zip(mesh.polygons, entries):
            out.use_smooth = True
            out.material_index = material
            for a, b in zip(out.loop_indices, face.loop_indices):
                uv.data[a].uv = original[b].uv
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.parent = rig
        obj.modifiers.new("Armature", "ARMATURE").object = rig
        for idx in used:
            for joint, w in weights[idx].items():
                group = obj.vertex_groups.get(joint) or obj.vertex_groups.new(name=joint)
                group.add([offsets[idx]], w, "REPLACE")
        objects.append(obj)

    paths = [(SOURCE / "Base Characters/Godot - UE" / f"Superhero_{gender}_FullBody.gltf", None)]
    hair = SOURCE / "Hairstyles/Rigged to Head Bone/glTF (Godot -Unreal)"
    paths.extend((hair / f"Hair_{style}.gltf", style) for style in STYLES)
    paths.extend((hair / f"Eyebrows_{kind}.gltf", kind) for kind in ("Regular", "Female"))
    for path, style in paths:
        imported = import_parts(path)
        for obj in imported:
            if obj.type != "MESH" or not obj.data.materials:
                continue
            mat = obj.data.materials[0]
            is_body = "Superhero" in mat.name
            if not style and not is_body and "Eyes" not in mat.name:
                continue
            prepare(mat)
            raw = [obj.matrix_world @ v.co for v in obj.data.vertices]
            if not is_body:
                name = "Base_Head_Eyes"
                if style:
                    name = "Base_Head_" + style
                    source_female = style in ("Female", "BuzzedFemale", "Buns", "Long")
                    for v in raw:
                        v.z += 0.043 * (int(source_female) - int(female))
                        if source_female != female:
                            v.x *= 1.025
                            v.y *= 1.045
                build(
                    name,
                    obj,
                    [fitted(v, 0) for v in raw],
                    [(f, 0) for f in obj.data.polygons],
                    [mat],
                    [{"Head_6": 1}] * len(raw),
                )
                continue

            coords = []
            weights = []
            regions = {"Base_Head": [], "Base_Top": [], "Base_Hands": [], "Base_Legs": []}
            for vert, v in zip(obj.data.vertices, raw):
                groups = {obj.vertex_groups[g.group].name.lower(): g.weight for g in vert.groups}
                side = "L" if v.x < 0 else "R"
                arm, fore, hand, thigh, shin = (
                    ("ArmL_2", "ForeL_1", "HandL_0", "ThighL_12", "ShinL_11")
                    if side == "L"
                    else ("ArmR_5", "ForeR_4", "HandR_3", "ThighR_15", "ShinR_14")
                )
                table = {
                    "pelvis": "Hips_16",
                    "spine_01": "Spine_9",
                    "spine_02": "Spine_9",
                    "spine_03": "Chest_8",
                    "neck_01": "Neck_7",
                    "head": "Head_6",
                    "clavicle": "Chest_8",
                    "upperarm": arm,
                    "lowerarm": fore,
                    "thigh": thigh,
                    "calf": shin,
                    "foot": shin,
                    "ball": shin,
                }
                mapped = {}
                for joint, w in groups.items():
                    key = joint[:-2] if joint.endswith(("_l", "_r")) else joint
                    bone = table.get(key, hand if abs(v.x) > 0.35 else "Chest_8")
                    mapped[bone] = mapped.get(bone, 0) + w
                a = sum(mapped.get(k, 0) for k in (arm, fore, hand))
                coords.append(fitted(v, min(1, a)))
                weights.append(mapped or {"Chest_8": 1})
            # Cut neckline, cuffs, waist and ankles on shared edge loops. BMesh
            # interpolates source UVs and weights along each new boundary.
            for v, co in zip(obj.data.vertices, coords):
                v.co = co
            obj.vertex_groups.clear()
            for i, links in enumerate(weights):
                for joint, w in links.items():
                    group = obj.vertex_groups.get(joint) or obj.vertex_groups.new(name=joint)
                    group.add([i], w, "REPLACE")
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.00001)
            shoulders = [
                v for v in bm.verts if 1.30 < v.co.z / height < 1.54 and abs(v.co.x) / breadth > 0.11
            ]
            for _ in range(5):
                bmesh.ops.smooth_vert(
                    bm, verts=shoulders, factor=0.46, use_axis_x=True, use_axis_y=True, use_axis_z=True
                )
            for level in (
                0.15,
                0.22,
                0.802,
                0.81,
                0.865,
                0.885,
                0.905,
                1.226,
                1.237,
                1.247,
                1.49,
                1.508,
                1.525,
            ):
                bmesh.ops.bisect_plane(
                    bm,
                    geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                    plane_co=(0, 0, level * height),
                    plane_no=(0, 0, 1),
                    dist=0.000001,
                )
            bm.to_mesh(obj.data)
            bm.free()
            coords = [v.co.copy() for v in obj.data.vertices]
            weights = [
                {obj.vertex_groups[g.group].name: g.weight for g in v.groups} for v in obj.data.vertices
            ]
            for f in obj.data.polygons:
                c = sum((coords[i] for i in f.vertices), Vector()) / len(f.vertices)
                x, z = abs(c.x) / breadth, c.z / height
                if z < 0.15:
                    continue
                if z > 1.525:
                    region, index = "Base_Head", 0
                elif x > 0.259 and z < 0.905 and z > 0.61:
                    region, index = "Base_Hands", 0
                elif z < 0.885:
                    region, index = "Base_Legs", 2 if 0.22 < z < 0.865 else 3
                else:
                    region = "Base_Top"
                    index = (
                        0
                        if x > 0.211 and z < 1.226
                        else (3 if z > 1.49 or z < 0.905 or x > 0.211 and z < 1.247 else 1)
                    )
                    if z > 1.508 or x > 0.211 and 1.226 < z < 1.237:
                        index = 4
                regions[region].append((f, index))
            for name, entries in regions.items():
                build(
                    name,
                    obj,
                    coords,
                    entries,
                    [mat, mats["ocean"], mats["denim"], mats["ink"], mats["amber"]],
                    weights,
                )
        for obj in imported:
            bpy.data.objects.remove(obj, do_unlink=True)
    return objects
