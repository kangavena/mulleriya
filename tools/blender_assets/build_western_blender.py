import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures_western")
OUT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", "godot_client", "assets", "models"))
os.makedirs(OUT_DIR, exist_ok=True)
PREVIEW_DIR = os.getenv("WESTERN_PREVIEW", "/tmp/mulleriya-western")
os.makedirs(PREVIEW_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_tex(name: str, cs: str = "sRGB"):
    img = bpy.data.images.load(os.path.join(TEX_DIR, name), check_existing=True)
    img.colorspace_settings.name = cs
    return img


def make_mat(
    name: str,
    color=(0.7, 0.7, 0.7, 1.0),
    roughness=0.65,
    metallic=0.0,
    albedo_tex=None,
    normal_tex=None,
    normal_strength=0.32,
    emissive=None,
    tex_scale=1.0,
    double_sided=False,
):
    mat = bpy.data.materials.new(name=name)
    mat.diffuse_color = color
    mat.use_backface_culling = not double_sided
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emissive is not None:
        bsdf.inputs["Emission Color"].default_value = (*emissive, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.6
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if albedo_tex or normal_tex:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (tex_scale, tex_scale, tex_scale)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        if albedo_tex:
            tx = nt.nodes.new("ShaderNodeTexImage")
            tx.image = load_tex(albedo_tex, "sRGB")
            nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"])
            nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = color
        if normal_tex:
            ntx = nt.nodes.new("ShaderNodeTexImage")
            ntx.image = load_tex(normal_tex, "Non-Color")
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.space = "TANGENT"
            nmap.inputs["Strength"].default_value = normal_strength
            nt.links.new(mp.outputs["Vector"], ntx.inputs["Vector"])
            nt.links.new(ntx.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = color
    return mat


def shared_mats():
    return {
        "granite": make_mat(
            "granite",
            (0.48, 0.47, 0.45, 1),
            0.84,
            0.0,
            "granite_albedo.png",
            "granite_normal.png",
            0.35,
            tex_scale=0.35,
        ),
        "stucco": make_mat(
            "white_stucco",
            (0.92, 0.90, 0.86, 1),
            0.58,
            0.0,
            "white_stucco_albedo.png",
            "stucco_normal.png",
            0.22,
            tex_scale=0.35,
        ),
        "cream": make_mat(
            "cream_trim", (0.85, 0.81, 0.72, 1), 0.62, 0.0, None, "stucco_normal.png", 0.16, tex_scale=0.35
        ),
        "brick": make_mat(
            "cargills_brick",
            (0.68, 0.22, 0.18, 1),
            0.74,
            0.0,
            "cargills_brick_albedo.png",
            "cargills_brick_normal.png",
            0.38,
            tex_scale=0.45,
        ),
        "terracotta": make_mat(
            "terracotta_tile",
            (0.68, 0.28, 0.17, 1),
            0.68,
            0.0,
            "terracotta_tile_albedo.png",
            "roof_tile_normal.png",
            0.38,
            tex_scale=0.55,
        ),
        "slate_blue": make_mat(
            "slate_blue_tile",
            (0.18, 0.28, 0.42, 1),
            0.62,
            0.05,
            "slate_blue_tile_albedo.png",
            "roof_tile_normal.png",
            0.35,
            tex_scale=0.55,
        ),
        "teak": make_mat(
            "teak_wood",
            (0.34, 0.20, 0.12, 1),
            0.72,
            0.0,
            "teak_wood_albedo.png",
            "teak_wood_normal.png",
            0.28,
            tex_scale=0.4,
        ),
        "curtain_glass": make_mat(
            "curtain_glass",
            (0.16, 0.38, 0.52, 1),
            0.16,
            0.35,
            "curtain_glass_albedo.png",
            "curtain_glass_normal.png",
            0.30,
            tex_scale=0.14,
        ),
        "glass_tint": make_mat("glass_tint", (0.14, 0.42, 0.56, 1), 0.12, 0.25),
        "lotus_pink": make_mat(
            "lotus_cladding",
            (0.88, 0.26, 0.46, 1),
            0.32,
            0.12,
            "lotus_cladding_albedo.png",
            "corrugated_normal.png",
            0.26,
            tex_scale=0.4,
        ),
        "lotus_light": make_mat("lotus_light", (0.94, 0.42, 0.58, 1), 0.30, 0.10),
        "crimson_petal": make_mat(
            "nelum_crimson", (0.66, 0.16, 0.18, 1), 0.38, 0.08, None, "stucco_normal.png", 0.20, tex_scale=0.3
        ),
        "gold": make_mat("gold_trim", (0.92, 0.72, 0.22, 1), 0.22, 0.88),
        "steel": make_mat("structural_steel", (0.66, 0.69, 0.73, 1), 0.36, 0.78),
        "dark_metal": make_mat("dark_metal", (0.22, 0.24, 0.27, 1), 0.42, 0.72),
        "tarmac": make_mat(
            "tarmac_apron",
            (0.28, 0.29, 0.31, 1),
            0.88,
            0.0,
            "tarmac_albedo.png",
            "tarmac_normal.png",
            0.24,
            tex_scale=0.25,
        ),
        "water": make_mat("beira_water", (0.08, 0.30, 0.40, 1), 0.08, 0.12),
        "grass": make_mat("galle_grass", (0.22, 0.48, 0.20, 1), 0.88, 0.0),
        "bo_leaves": make_mat("bo_leaves", (0.18, 0.48, 0.18, 1), 0.78, 0.0),
        "red_paint": make_mat(
            "red_paint", (0.76, 0.20, 0.16, 1), 0.48, 0.25, None, "corrugated_normal.png", 0.26, tex_scale=0.5
        ),
        "blue_paint": make_mat(
            "blue_paint",
            (0.16, 0.36, 0.66, 1),
            0.48,
            0.25,
            None,
            "corrugated_normal.png",
            0.26,
            tex_scale=0.5,
        ),
        "yellow_paint": make_mat(
            "yellow_paint",
            (0.88, 0.68, 0.14, 1),
            0.46,
            0.25,
            None,
            "corrugated_normal.png",
            0.22,
            tex_scale=0.5,
        ),
        "teal_paint": make_mat(
            "teal_paint",
            (0.14, 0.48, 0.46, 1),
            0.48,
            0.25,
            None,
            "corrugated_normal.png",
            0.26,
            tex_scale=0.5,
        ),
        "beacon": make_mat("beacon_glow", (1.0, 0.30, 0.42, 1), 0.20, 0.0, emissive=(1.0, 0.25, 0.38)),
        "window_dark": make_mat("window_dark", (0.12, 0.18, 0.26, 1), 0.18, 0.25),
        "clock_face": make_mat("clock_face", (0.95, 0.92, 0.82, 1), 0.35, 0.0),
    }


def apply_box_uv(obj, scale=0.1):
    """Deterministic world-space triplanar-style box UV projection — fast and distortion-free."""
    if obj.type != "MESH":
        return
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data
    for poly in mesh.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                uv_layer[li].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                uv_layer[li].uv = (co.y * scale, co.z * scale)
            else:
                uv_layer[li].uv = (co.x * scale, co.z * scale)


def export_and_preview(model_name: str, objs):
    bpy.ops.file.pack_all()
    tot_tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs if o and o.type == "MESH")
    out_glb = os.path.join(OUT_DIR, f"{model_name}.glb")
    bpy.ops.export_scene.gltf(filepath=out_glb, export_format="GLB")
    print(model_name, tot_tris)
    scene = bpy.context.scene
    points = [o.matrix_world @ Vector(v) for o in objs for v in o.bound_box]
    bpy.ops.object.camera_add(location=(40, -95, 42))
    cam = bpy.context.object
    scene.camera = cam
    cam.data.type = "ORTHO"
    rot = (-cam.location).to_track_quat("-Z", "Y")
    cam.rotation_euler = rot.to_euler()
    axes = list(zip(*(rot.inverted() @ v for v in points)))
    cam.location = rot @ Vector([(min(a) + max(a)) / 2 for a in axes]) + cam.location
    cam.data.clip_end = 400
    cam.data.ortho_scale = 1.09 * max((max(a) - min(a)) * k for a, k in zip(axes, [1, 1.4]))
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.render_aa = "FXAA"
    scene.render.resolution_x = 560
    scene.render.resolution_y = 400
    scene.render.filepath = os.path.join(PREVIEW_DIR, model_name + ".png")
    bpy.ops.render.render(write_still=True)


def build_lotus_tower():
    """Game-scale profile based on worldradiomap.com/lk/colombo_img/lotus_02.jpg."""
    global mats, objects
    import numpy as np

    clear_scene()
    # Seamless enamel panels with recessed joints and brushed surface variation.
    y, x = np.indices((128, 128))
    joint = np.minimum(x, y) < 2
    grain = np.random.default_rng(42).normal(0, 0.012, x.shape)
    height = grain - joint * 0.35
    dx, dy = [np.roll(height, 1, axis=a) - np.roll(height, -1, axis=a) for a in (1, 0)]
    one = np.ones_like(height)

    def texture(name, rgb, linear=True):
        img = bpy.data.images.new(name, 128, 128)
        if linear:
            img.colorspace_settings.name = "Non-Color"
        img.pixels.foreach_set(np.stack((*rgb, one), axis=-1).clip(0, 1).astype("f").ravel())
        img.pack()
        return img

    normal = texture("Panel relief", (0.5 + dx, 0.5 + dy, one))
    mats = {}
    for key, color, rough, metal in [
        ("Jade", "15a756", 0.48, 0.13),
        ("Leaf", "087443", 0.39, 0.24),
        ("Berry", "991446", 0.26, 0.48),
        ("Rose", "da226c", 0.28, 0.44),
        ("Pink", "f44899", 0.25, 0.42),
        ("Glass", "174059", 0.17, 0.54),
        ("Pearl", "eeeae1", 0.39, 0.26),
        ("Stone", "94928c", 0.68, 0.04),
        ("Steel", "b9c3cf", 0.32, 0.68),
        ("Signal", "ea4132", 0.38, 0.22),
    ]:
        mat = bpy.data.materials.new(key)
        mats[key] = mat
        mat.use_nodes = True
        nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
        shader = nodes.get("Principled BSDF")
        shader.inputs["Metallic"].default_value = metal
        rgb = [v / 255 for v in bytes.fromhex(color)]
        mat.diffuse_color = (*[v**2.2 for v in rgb], 1)
        bump = nodes.new("ShaderNodeNormalMap")
        bump.inputs["Strength"].default_value = 0.32
        link(bump.outputs[0], shader.inputs["Normal"])
        for img, socket in [
            (
                texture(key + " finish", [v * (1 + grain - joint * 0.18) for v in rgb], False),
                shader.inputs["Base Color"],
            ),
            (texture(key + " roughness", [rough + grain + 0.14 * joint] * 3), shader.inputs["Roughness"]),
            (normal, bump.inputs["Color"]),
        ]:
            node = nodes.new("ShaderNodeTexImage")
            node.image = img
            link(node.outputs[0], socket)

    objs = []

    def shell(name, profile, n=48, petals=False):
        # Each row specifies elevation, radius and finish of the band above it.
        verts, faces, finishes = [], [], []
        for j, (z, r, finish) in enumerate(profile):
            for i in range(n):
                a = math.tau * i / n
                verts.append((r * math.cos(a), r * math.sin(a), z))
                if j:
                    p = (j - 1) * n + i
                    q = (j - 1) * n + (i + 1) % n
                    faces.append((p, q, q + n, p + n))
                    finishes.append(profile[j - 1][2])
        for end, row in [(tuple(reversed(range(n))), 0), (tuple(range(len(verts) - n, len(verts))), -1)]:
            faces.append(end)
            finishes.append(profile[row][2])
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        objs.append(obj)
        keys = list(dict.fromkeys(finishes))
        for key in keys:
            mesh.materials.append(mats[key])
        uv = mesh.uv_layers.new()
        for f, key in zip(mesh.polygons, finishes):
            f.material_index = keys.index(key)
            f.use_smooth = not petals and len(f.vertices) == 4 and abs(f.normal.z) < 0.75
            for k, idx in enumerate(f.loop_indices):
                v = mesh.vertices[mesh.loops[idx].vertex_index].co
                u = (f.index % n + int(k in (1, 2))) * 0.5
                uv.data[idx].uv = (u, v.z * 0.65) if abs(f.normal.z) < 0.75 else (v.x, v.y)
        return obj

    shell(
        "Circular concourse",
        [
            (0, 13, "Stone"),
            (0.32, 13, "Pearl"),
            (0.55, 12, "Glass"),
            (2.5, 12, "Steel"),
            (2.65, 13, "Glass"),
            (4.1, 13, "Pearl"),
            (4.25, 13.7, "Pearl"),
            (4.55, 13.7, "Stone"),
            (5, 11, "Stone"),
        ],
        64,
    )
    shell(
        "Tapered green shaft",
        [
            (4.95, 4, "Leaf"),
            (6, 3.55, "Jade"),
            (14, 3, "Jade"),
            (32, 2.52, "Jade"),
            (49, 2.32, "Jade"),
            (52, 2.37, "Pearl"),
            (52.22, 2.38, "Jade"),
            (53.5, 2.43, "Steel"),
            (53.7, 2.47, "Jade"),
            (56, 2.82, "Leaf"),
            (60, 4, "Leaf"),
        ],
    )
    shell(
        "Observation galleries",
        [
            (58, 3.2, "Glass"),
            (62, 5.25, "Glass"),
            (63.9, 5.49, "Steel"),
            (64.06, 5.49, "Glass"),
            (65.2, 5.1, "Glass"),
            (67, 3.85, "Pearl"),
            (68.1, 2.7, "Pearl"),
        ],
    )

    # Staggered pointed lobes with a raised central fold and diamond facets.
    for tier, (offset, rows) in enumerate(
        [
            (0, [(56, 2.84, 0.04), (58, 3.84, 0.52), (60, 4.76, 0.97), (62, 5.41, 0.54), (63.8, 5.58, 0.02)]),
            (
                0.5,
                [
                    (58.4, 4.18, 0.03),
                    (60.5, 5.04, 0.55),
                    (62.2, 5.58, 1),
                    (63.8, 5.69, 0.99),
                    (65.5, 5.1, 0.5),
                    (67.6, 3.5, 0.02),
                ],
            ),
            (0, [(55, 2.68, 0.04), (57, 3.42, 1), (58, 4.02, 0.68), (59.8, 4.88, 0.02)]),
        ]
    ):
        verts, faces = [], []
        for i in range(12):
            for j, (z, r, w) in enumerate(rows):
                for k in range(-2, 3):
                    a = math.tau * (i + offset + k * w * 0.25) / 12
                    radius = r + 0.18 * w * (1 - abs(k) / 2)
                    p = len(verts)
                    verts.append((radius * math.cos(a), radius * math.sin(a), z))
                    if j and k > -2:
                        faces.extend([(p - 6, p - 5, p), (p - 6, p, p - 1)])
        mesh = bpy.data.meshes.new("Folded panels")
        mesh.from_pydata(verts, [], faces)
        obj = bpy.data.objects.new(["Lower corolla", "Upper corolla", "Sepals"][tier], mesh)
        bpy.context.collection.objects.link(obj)
        objs.append(obj)
        for key in [("Berry", "Rose"), ("Rose", "Pink"), ("Leaf", "Jade")][tier]:
            mesh.materials.append(mats[key])
        uv = mesh.uv_layers.new()
        for f in mesh.polygons:
            f.material_index = int((f.index // 2) % 4 in (1, 2))
            for idx in f.loop_indices:
                p = mesh.loops[idx].vertex_index
                uv.data[idx].uv = (p % 5 * 0.5, verts[p][2] * 0.5)

    shell(
        "Antenna housing",
        [
            (67.6, 2.55, "Pearl"),
            (68.6, 2.55, "Steel"),
            (68.75, 2.94, "Pearl"),
            (69, 2.94, "Pearl"),
            (69, 2.12, "Pearl"),
            (71.1, 2.12, "Steel"),
            (71.25, 2.25, "Pearl"),
            (71.4, 2.25, "Pearl"),
        ],
        32,
    )
    shell(
        "Broadcast mast",
        [
            (71.4, 0.74, "Steel"),
            (79, 0.62, "Pearl"),
            (79.4, 1, "Pearl"),
            (79.8, 1, "Pearl"),
            (80, 0.4, "Pearl"),
            (89, 0.32, "Steel"),
            (89.3, 0.51, "Pearl"),
            (89.6, 0.24, "Pearl"),
            (95, 0.18, "Steel"),
            (95.2, 0.33, "Steel"),
            (95.4, 0.12, "Steel"),
            (99.25, 0.08, "Signal"),
            (99.6, 0.09, "Signal"),
        ],
        16,
    )
    bpy.context.view_layer.update()
    objects = objs
    part("Concourse piers")
    for i in range(48):
        x, y, _ = polar(0, 0, 13.21, i * tau / 48, 0)
        post("Pearl" if i % 3 == 0 else "Steel", x, y, 0.29, 0.15 if i % 3 == 0 else 0.058, 3.83)
    box("Pearl", 0, -13, 3.37, 7, 5, 0.31)
    for s in (-1, 1):
        post("Steel", s * 3, -15, 0, 0.15, 3.4)
    flush()
    if os.getenv("LOTUS_BLEND"):
        bpy.ops.wm.save_as_mainfile(filepath=os.environ["LOTUS_BLEND"])
    export_and_preview("lotus_tower", objs)


from math import sin, cos, pi, tau
import numpy as np


def surface(mat):
    nt = mat.node_tree
    shader = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    grain = np.random.default_rng(7).normal(0, 0.035, (64, 64, 1))

    def tile(label, values, socket):
        img = bpy.data.images.new(mat.name + label, width=64, height=64)
        if label != "Albedo":
            img.colorspace_settings.name = "Non-Color"
        rgba = np.ones((64, 64, 4))
        rgba[:, :, :3] = np.clip(values, 0, 1)
        img.pixels.foreach_set(rgba.astype("f").ravel())
        img.pack()
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = img
        nt.links.new(node.outputs[0], socket)

    base = shader.inputs["Base Color"]
    if not base.is_linked:
        tile("Albedo", np.array(base.default_value[:3]) ** 0.4545 + grain, base)
    rough = shader.inputs["Roughness"]
    tile("Rough", rough.default_value + grain, rough)
    if not shader.inputs["Normal"].is_linked:
        n = nt.nodes.new("ShaderNodeNormalMap")
        tile(
            "Normal",
            np.concatenate([0.5 + grain, 0.5 + np.roll(grain, 1, 0), np.ones_like(grain)], 2),
            n.inputs["Color"],
        )
        nt.links.new(n.outputs[0], shader.inputs["Normal"])


def start():
    global mats, objects
    clear_scene()
    mats = shared_mats()
    for m in mats.values():
        surface(m)
    objects = []
    part("Structure")


def part(name):
    global verts, faces, keys, title
    title = name
    verts, faces, keys = [], [], []


def flush():
    if not faces:
        return
    mesh = bpy.data.meshes.new(title)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    names = list(dict.fromkeys(keys))
    for k in names:
        mesh.materials.append(mats[k])
    for p, k in zip(mesh.polygons, keys):
        p.material_index = names.index(k)
    obj = bpy.data.objects.new(title, mesh)
    bpy.context.collection.objects.link(obj)
    apply_box_uv(obj, 0.45)
    objects.append(obj)
    part("Detail")


def finish(name):
    flush()
    export_and_preview(name, objects)


def loft(m, rows):
    n = len(rows[0])
    offset = len(verts)
    for row in rows:
        verts.extend(row)
    faces.append(tuple(reversed(range(offset, offset + n))))
    for j in range(len(rows) - 1):
        for i in range(n):
            a = offset + i
            b = offset + (i + 1) % n
            faces.append((a, b, b + n, a + n))
        offset += n
    faces.append(tuple(range(offset, offset + n)))
    keys.extend([m] * (2 + n * (len(rows) - 1)))


def rectangle(x, y, z, w, d):
    return [(x + i * w / 2, y + j * d / 2, z) for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]


def box(m, x, y, z, w, d, h):
    loft(m, [rectangle(x, y, v, w, d) for v in (z, z + h)])


def beam(m, p, q, w, d=None):
    rot = (Vector(q) - Vector(p)).to_track_quat("Z", "Y")
    loft(m, [[Vector(a) + rot @ Vector(v) for v in rectangle(0, 0, 0, w, d or w)] for a in (p, q)])


def polar(x, y, r, a, z):
    return (x + r * cos(a), y + r * sin(a), z)


def turn(m, x, y, profile, n=32):
    loft(m, [[polar(x, y, r, i * tau / n, z) for i in range(n)] for z, r in profile])


def post(m, x, y, z, r, h, n=12):
    turn(m, x, y, [(z, r), (z + h, r)], n)


stone = "granite"
white = "stucco"
glass = "curtain_glass"
dark = "window_dark"
metal = "steel"
gold = "gold"
tile = "terracotta"
wood = "teak"
red = "brick"


def column(x, y, z, h, r, m):
    turn(
        m,
        x,
        y,
        [
            (z, r * 1.6),
            (z + 0.21, r * 1.6),
            (z + 0.36, r),
            (z + h - 0.46, r * 0.82),
            (z + h - 0.23, r * 1.5),
            (z + h, r * 1.5),
        ],
        12,
    )
    box(m, x, y, z + h - 0.16, 3.4 * r, 3.4 * r, 0.16)


def roof(x, y, z, w, d, h, m):
    loft(
        m,
        [
            rectangle(x, y, z, w, d),
            rectangle(x, y, z + h * 0.32, w * 0.7, d * 0.68),
            rectangle(x, y, z + h, w * 0.47, 0.18),
        ],
    )
    beam(gold, (x - w * 0.25, y, z + h), (x + w * 0.25, y, z + h), 0.15)
    for s in (-1, 1):
        for t in (-1, 1):
            a = (x + s * w * 0.5, y + t * d * 0.5, z)
            b = (x + s * w * 0.35, y + t * d * 0.34, z + 0.32 * h)
            beam("cream", a, b, 0.13)
            beam("cream", b, (x + s * w * 0.235, y, z + h), 0.13)
            beam(gold, a, (a[0] + s * 0.24, a[1] + t * 0.24, z + 0.5), 0.14)
        turn(gold, x + s * w * 0.235, y, [(z + h, 0.14), (z + h + 0.68, 0.015)], 8)


def steps(x, y, w, n):
    for i in range(n):
        box(stone, x, y - 0.34 * i, 0, w, 0.35, 0.15 * (i + 1))


def stupa(x, y, r):
    def profile(m, values):
        turn(m, x, y, [(a * r, b * r) for a, b in values], 48)

    profile(
        white,
        [(0, 1.14), (0.09, 1.14), (0.1, 1.08), (0.19, 1.08), (0.21, 1), (0.4, 1)]
        + [(0.4 + sin(i * 0.125), cos(i * 0.125)) for i in range(1, 12)],
    )
    box(white, x, y, 1.34 * r, r * 0.53, r * 0.53, 0.27 * r)
    profile(
        white,
        [(1.6, 0.24), (1.72, 0.18)]
        + [(1.72 + i * 0.035, (0.176 - i * 0.009) * (0.84 if i % 2 else 1)) for i in range(1, 18)],
    )
    profile(gold, [(2.31, 0.04), (2.37, 0.065), (2.49, 0.008)])


def dome(x, y, z, r):
    turn(white, x, y, [(z + r * sin(i * 0.13), r * cos(i * 0.13)) for i in range(13)], 40)
    post(gold, x, y, z + r, 0.12, 0.8)


def tree(x, y):
    post(wood, x, y, 0, 0.4, 4)
    for i in range(9):
        a = i * 2.4
        u, v, h = polar(x, y, 2.1, a, 4 + i % 3)
        beam(wood, (x, y, 2), (u, v, h), 0.27)
        turn("bo_leaves", u, v, [(h - 1, 0.55), (h, 2.1), (h + 1, 1.8), (h + 1.65, 0.4)], 9)


def lettering(text, x, y, z, width, m):
    bpy.ops.object.text_add(location=(x, y, z), rotation=(pi / 2, 0, 0))
    ob = bpy.context.object
    ob.data.body = text
    ob.data.align_x = "CENTER"
    ob.data.align_y = "CENTER"
    ob.data.extrude = 0.025
    ob.data.materials.append(mats[m])
    bpy.context.view_layer.update()
    ob.scale = (width / ob.dimensions.x,) * 3
    bpy.ops.object.convert(target="MESH")
    apply_box_uv(ob)
    ob.name = "Detail Sign"
    objects.append(ob)


def kotuwa():
    start()
    box(stone, 0, 0, -1, 35, 16, 1.08)
    box(red, 0, 1, 0, 33, 12, 9)
    box(red, 0, -6, 4, 33, 4, 5)
    for i in range(-5, 7):
        x = i * 3 - 1.5
        box(red, x, -7.4, 0, 0.68, 1, 4.2)
        box("cream", x, -7.4, 2.52, 0.9, 1.18, 0.26)
        box(stone, x, -7.4, 0, 0.85, 1.14, 0.42)
    flush()
    for i in range(-5, 6):
        x = 3 * i
        box(dark, x, -5.04, 0.1, 2.4, 0.15, 3.55)
        for j in range(14):
            a, b = j * pi / 14, (j + 1) * pi / 14
            beam(
                "cream",
                (x + 1.24 * cos(a), -7.91, 2.72 + 1.24 * sin(a)),
                (x + 1.24 * cos(b), -7.91, 2.72 + 1.24 * sin(b)),
                0.21,
                0.23,
            )
        for s in (-1, 1):
            u = x + s * 0.51
            box("cream", u, -8, 5.25, 0.98, 0.25, 2.6)
            box(dark, u, -8.14, 5.4, 0.75, 0.09, 2.23)
            box("cream", u, -8.2, 6.85, 0.78, 0.09, 0.07)
            beam("cream", (x, -8.15, 8.36), (x + s * 1.17, -8.15, 7.83), 0.17)
        box("cream", x, -8, 5.12, 2.28, 0.6, 0.16)
        box(red, x, -7.8, 9, 0.5, 0.5, 0.93)
        post("cream", x, -7.8, 9.92, 0.17, 0.3)
    for z in [4.24, 4.88, 8.64, 9.64]:
        box("cream", 0, -7.86, z, 34, 0.6, 0.15)
    for i in range(-39, 40):
        post("cream", i * 0.42, -7.83, 9, 0.064, 0.66, 6)
    for s in (-1, 1):
        for j in range(-2, 3):
            for z in [1, 5.35]:
                box("cream", s * 16.52, j * 2.7, z, 0.22, 1.8, 2.55)
                box(dark, s * 16.65, j * 2.7, z + 0.15, 0.1, 1.54, 2.26)
    box(red, 0, -8, 8.65, 5, 0.82, 1.94)
    lettering("CARGILLS", 0, -8.43, 9.64, 4.55, "cream")
    for s in (-1, 1):
        beam("cream", (0, -8.28, 11.46), (3 * s, -8.28, 10.36), 0.29)
    finish("kotuwa_fort_building")


def town():
    start()
    box(white, 0, 1, -1, 36, 13, 10)
    box(white, 0, -4, 8.8, 14, 10, 1.1)
    steps(0, -11, 14, 7)
    box(stone, 0, -7.05, 0, 14, 3.55, 1.05)
    for i in range(6):
        column(i * 2.4 - 6, -8, 1, 7.9, 0.41, white)
    post(white, 0, 0, 9, 4.32, 4, 40)
    dome(0, 0, 13, 4.24)
    flush()
    for i in range(24):
        x, y, _ = polar(0, 0, 4.3, tau * i / 24, 10)
        post(dark, x, y, 10, 0.23, 2.2)
        column(x * 1.05, y * 1.05, 9.7, 3.1, 0.12, white)
    for z in (9.6, 12.76):
        post(white, 0, 0, z, 4.8, 0.26, 48)
    for z in (0.88, 4.8, 8.57):
        box(white, 0, 1, z, 36.6, 13.55, 0.28)
    for i in range(-7, 8):
        for z in (1, 5.15):
            box(dark, i * 2.36, -5.55, z, 1.14, 0.18, 2.92)
            box(white, i * 2.36, -5.7, z + 2, 1.2, 0.14, 0.12)
        column(i * 2.36 + 1, -5.65, 1, 7.6, 0.18, white)
    for s in (-1, 1):
        beam(white, (0, -8.9, 11.52), (s * 7, -8.9, 9.68), 0.34)
    loft(white, [rectangle(0, -6.8, 9.8, 14, 4), rectangle(0, -6.8, 11.5, 0.1, 4)])
    finish("town_hall")


def halls():
    start()
    box(stone, 0, 1, -1, 29, 13, 2.35)
    steps(0, -8.38, 7, 9)
    for x in range(-12, 13, 3):
        for y in (-4, -1, 3, 6):
            column(x, y, 1.35, 5, 0.31, stone)
    box(wood, 0, 1, 6.35, 27, 12, 0.54)
    roof(0, 1, 6.9, 31, 15, 5, tile)
    flush()
    for y in (-4, 6):
        for x in range(-12, 13, 3):
            for s in (-1, 1):
                beam(wood, (x, y, 5.36), (x + s * 1.28, y, 6.39), 0.19)
    for s in (-1, 1):
        box(stone, s * 9, -8.4, 0, 8, 2.8, 0.45)
        box("water", s * 9, -8.4, 0.45, 7.6, 2.4, 0.04)
        for i in range(5):
            post(white, s * (6 + i * 1.5), -8.4, 0.5, 0.063, 0.76)
    finish("independence_hall")

    start()
    box("water", 0, 0, -1, 39, 24, 1.09)
    box(wood, 0, 0, 0.1, 36, 1.9, 0.34)
    box(wood, 0, -8, 0.1, 2, 8, 0.34)
    for x, w in [(-14, 8), (0, 14), (14, 8)]:
        box(stone, x, 0, 0, w, 11, 0.46)
        if x == 14:
            stupa(x, -1, 2.35)
            tree(16, 3)
            continue
        for s in (-1, 1):
            for i in range(-2, 3):
                column(x + i * (w - 2) / 4, s * 3.4, 0.46, 3.35, 0.14, wood)
        roof(x, 0, 3.8, w + 0.65, 9, w * 0.22, "slate_blue")
    flush()
    for u in [-14, 0, 14]:
        for i in range(-3, 4):
            if i == 0:
                continue
            turn(
                gold,
                u + i,
                -4.95,
                [
                    (0.46, 0.38),
                    (0.65, 0.39),
                    (0.79, 0.2),
                    (1.2, 0.23),
                    (1.26, 0.1),
                    (1.41, 0.15),
                    (1.58, 0.03),
                ],
                10,
            )
    finish("gangaramaya_lake")

    start()
    box(stone, 0, 0, -1, 35, 20, 1.58)
    steps(-7, -11, 5, 4)
    stupa(9, 1, 6.5)
    box("cream", -7, 1, 0.58, 13, 10, 4.55)
    for i in range(-3, 4):
        column(-7 + i * 2.25, -5, 0.58, 4.54, 0.23, wood)
    roof(-7, 1, 5.1, 18, 14, 3.2, tile)
    roof(-7, 1, 7.1, 13, 10, 3.5, tile)
    flush()
    for i in range(-2, 3):
        box(wood, -7 + i * 2.3, -4.13, 0.58, 1.8, 0.28, 3.6)
        box(gold, -7 + i * 2.3, -4.32, 3.9, 1.99, 0.23, 0.26)
    for i in range(25):
        post(gold, -15 + i * 0.66, -5.94, 5, 0.08, 0.42)
    finish("kelaniya_vihara")

    start()
    stupa(-3, 1, 7.8)
    tree(10, 0)
    for i in range(32):
        x, y, _ = polar(-3, 1, 9.4, i * tau / 32, 0)
        column(x, y, 0, 2.6, 0.19, white)
    post(white, -3, 1, 2.6, 10, 0.28, 48)
    box(stone, 10, 0, -1, 7, 8, 1.5)
    flush()
    for s in (-1, 1):
        for i in range(11):
            column(7 + i * 0.6, s * 3.9, 0.5, 0.98, 0.085, white)
        box(white, 10, s * 3.9, 1.47, 6.5, 0.31, 0.14)
    finish("kalutara_bodhiya")


def skyline():
    start()
    box(stone, -11, 0, -1, 24, 14, 5)
    for x in (-17, -6):
        turn(glass, x, 0, [(4, 4.78), (43, 4.78), (43.5, 4.5), (45, 4.5)], 24)
    box(glass, 7, 0, -1, 7, 9, 59)
    for i in range(32):
        box(glass, 22 - i * 0.46, 0, i * 1.6, 6.6, 8, 1.63)
    flush()
    for x in (-17, -6):
        for i in range(40):
            post(metal, x, 0, 4 + i, 4.84, 0.15, 24)
        for i in range(12):
            u, v, _ = polar(x, 0, 4.8, tau * i / 12, 0)
            post(metal, u, v, 4, 0.065, 39, 5)
    for i in range(36):
        box(white, 7, 0, i * 1.6, 7.36, 9.4, 0.19)
        if i < 32:
            box(white, 22 - i * 0.46, 0, i * 1.6, 7.2, 8.5, 0.19)
    for y in (-4.78, 4.78):
        for i in range(7):
            for s in (-1, 1):
                beam(white, (7 + 3 * s, y, i * 8), (7 - 3 * s, y, i * 8 + 8), 0.28)
    finish("colombo_skyline")
    start()
    turn("crimson_petal", 0, 0, [(-1, 12), (1, 12), (2, 10), (4, 10), (5, 11)], 48)
    turn(glass, 0, 0, [(5, 10), (8, 11), (13, 14)], 64)
    box(metal, 0, -11, 3.8, 14, 7, 0.29)
    for x in (-6, 6):
        column(x, -14, 0, 3.8, 0.18, metal)
    flush()
    for z, r in [(1, 12), (2, 10.2), (3, 10.2), (4, 10.2), (5, 11), (13, 14.2)]:
        post(metal, 0, 0, z, r, 0.16, 64)
    for i in range(32):
        a = tau * i / 32
        for sign in (-1, 1):
            p = polar(0, 0, 10.3, a, 5)
            for k in range(1, 9):
                t = k / 8
                q = polar(0, 0, 10.3 + 4.4 * t**1.4, a + sign * 0.43 * t, 5 + 8.8 * t)
                beam("crimson_petal" if sign == 1 else metal, p, q, 0.18)
                p = q
        beam(metal, polar(0, 0, 10.25, a, 5), polar(0, 0, 14.12, a, 13), 0.082)
    finish("nelum_pokuna")


def coast():
    start()
    box("grass", 4, 0, -1, 27, 26, 1.08)
    box("water", -15, 0, -1, 11, 26, 1.03)
    box(stone, -7, 0, 0, 5, 26, 0.17)
    box(stone, -14, 0, 0.1, 12, 3, 0.29)
    post(metal, 3, 1, 0, 0.13, 14)
    for y in (-10, -6, 6, 10):
        box(wood, -4, y, 0, 1.7, 2, 1.22)
        for t in (-1, 1):
            post(wood, -4, y + t * 0.88, 1.22, 0.058, 1.11)
        roof(-4, y, 2.32, 2.4, 2.6, 0.68, "red_paint")
    flush()
    for s in (-1, 1):
        for x in range(-20, -8):
            post(white, x, s * 1.45, 0.39, 0.052, 0.96, 6)
        for z in (0.82, 1.34):
            box(white, -14.5, s * 1.45, z, 11, 0.08, 0.066)
        for y in (3, 7, 11):
            post("dark_metal", -9, y * s, 0.17, 0.073, 3.25)
            post("clock_face", -9, y * s, 3.42, 0.19, 0.4)
    for i in range(12):
        box(
            [gold, "grass", "yellow_paint"][i] if i < 3 else "crimson_petal",
            3.24 + i * 0.44,
            1 + 0.2 * sin(i * 0.75),
            11.1,
            0.46,
            0.085,
            2.51,
        )
    for z in (11, 13.61):
        box(gold, 5.67, 1, z, 5.4, 0.09, 0.11)
    finish("galle_face_promenade")
    start()
    box("tarmac", 0, 0, -1, 42, 24, 1.1)
    for x in (-12, 10):
        for u in (-2, 2):
            for s in (-1, 1):
                beam("blue_paint", (x + u, 3 + s * 3, 0), (x + u, 3 + s, 10), 0.56)
        box("blue_paint", x, 3, 9.7, 5, 18, 0.64)
        box("cream", x, -3, 8.21, 2.1, 2.54, 1.56)
    for row in range(3):
        for i in range(7):
            for h in range((i + row) % 3 + 1):
                box(
                    ["red_paint", "blue_paint", "teal_paint", "yellow_paint"][(row + h + i) % 4],
                    -3 + i * 2,
                    -6 + row * 5,
                    0.1 + h * 1.93,
                    1.87,
                    4.86,
                    1.9,
                )
    flush()
    for x in (-12, 10):
        for u in (-2, 2):
            beam("blue_paint", (x + u, 4, 10), (x + u, 4, 16), 0.37)
            for y in (-6, 0, 11):
                beam(metal, (x + u, 4, 16), (x + u, y, 10), 0.1)
            for y in range(-5, 11):
                beam(metal, (x + u, y, 10.3), (x + u, y + 1, 11), 0.08)
            box("blue_paint", x + u, 3, 11, 0.2, 18, 0.16)
    finish("port_terminal")


def airport():
    start()
    box("tarmac", 0, 0, -1, 41, 26, 1.08)
    box(glass, 0, 2, 0, 38, 12, 7.8)
    for z in (3.85, 7.8):
        box(white, 0, 2, z, 39, 13, 0.44)
    box(white, 0, -7, 3.62, 36, 6, 0.47)
    for x in range(-16, 17, 4):
        column(x, -9, 0.08, 3.55, 0.18, white)
    for x in range(-16, 17, 8):
        roof(x, 2, 8.22, 8, 12, 1.51, tile)
    flush()
    for i in range(-18, 19):
        box(metal, i, -4.08, 0, 0.085, 0.19, 7.8)
    box(white, 0, -4.3, 8.07, 30, 0.46, 1.44)
    lettering("BANDARANAIKE INTERNATIONAL AIRPORT", 0, -4.56, 8.79, 28, "blue_paint")
    for i in range(-17, 18, 3):
        box("yellow_paint", i, -11, 0.09, 1.7, 0.1, 0.02)
    finish("airfield_hangar")


if __name__ == "__main__":
    build_lotus_tower()
    if "--lotus-only" not in sys.argv:
        kotuwa()
        town()
        halls()
        skyline()
        coast()
        airport()
