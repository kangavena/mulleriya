#!/usr/bin/env python3
"""
Build ALL 12 Western Province (Basnahira) Sri Lanka landmarks in Blender 4.0.2
with authentic Sri Lankan architectural research, true RGB Tangent Normal Maps,
clean UVs, modular parts, and 2GB-4GB RAM mobile poly budgets (~1,500-5,500 tris each).
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures_western")
OUT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", "godot_client", "assets", "models"))
PREVIEW_DIR = "/root/.gemini/antigravity/brain/fc3a2ea3-4e5d-40b8-bf94-2d686f33b6e4/scratch/previews/western_blender"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_tex(name: str, cs: str = "sRGB"):
    img = bpy.data.images.load(os.path.join(TEX_DIR, name), check_existing=True)
    img.colorspace_settings.name = cs
    return img


def make_mat(name: str, color=(0.7, 0.7, 0.7, 1.0), roughness=0.65, metallic=0.0,
             albedo_tex=None, normal_tex=None, normal_strength=0.32, emissive=None, tex_scale=1.0, double_sided=False):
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
        "granite": make_mat("granite", (0.48, 0.47, 0.45, 1), 0.84, 0.0, "granite_albedo.png", "granite_normal.png", 0.35, tex_scale=0.35),
        "stucco": make_mat("white_stucco", (0.92, 0.90, 0.86, 1), 0.58, 0.0, "white_stucco_albedo.png", "stucco_normal.png", 0.22, tex_scale=0.35),
        "cream": make_mat("cream_trim", (0.85, 0.81, 0.72, 1), 0.62, 0.0, None, "stucco_normal.png", 0.16, tex_scale=0.35),
        "brick": make_mat("cargills_brick", (0.68, 0.22, 0.18, 1), 0.74, 0.0, "cargills_brick_albedo.png", "cargills_brick_normal.png", 0.38, tex_scale=0.45),
        "terracotta": make_mat("terracotta_tile", (0.68, 0.28, 0.17, 1), 0.68, 0.0, "terracotta_tile_albedo.png", "roof_tile_normal.png", 0.38, tex_scale=0.55),
        "slate_blue": make_mat("slate_blue_tile", (0.18, 0.28, 0.42, 1), 0.62, 0.05, "slate_blue_tile_albedo.png", "roof_tile_normal.png", 0.35, tex_scale=0.55),
        "teak": make_mat("teak_wood", (0.34, 0.20, 0.12, 1), 0.72, 0.0, "teak_wood_albedo.png", "teak_wood_normal.png", 0.28, tex_scale=0.4),
        "curtain_glass": make_mat("curtain_glass", (0.16, 0.38, 0.52, 1), 0.16, 0.35, "curtain_glass_albedo.png", "curtain_glass_normal.png", 0.30, tex_scale=0.14),
        "glass_tint": make_mat("glass_tint", (0.14, 0.42, 0.56, 1), 0.12, 0.25),
        "lotus_pink": make_mat("lotus_cladding", (0.88, 0.26, 0.46, 1), 0.32, 0.12, "lotus_cladding_albedo.png", "corrugated_normal.png", 0.26, tex_scale=0.4),
        "lotus_light": make_mat("lotus_light", (0.94, 0.42, 0.58, 1), 0.30, 0.10),
        "crimson_petal": make_mat("nelum_crimson", (0.66, 0.16, 0.18, 1), 0.38, 0.08, None, "stucco_normal.png", 0.20, tex_scale=0.3),
        "gold": make_mat("gold_trim", (0.92, 0.72, 0.22, 1), 0.22, 0.88),
        "steel": make_mat("structural_steel", (0.66, 0.69, 0.73, 1), 0.36, 0.78),
        "dark_metal": make_mat("dark_metal", (0.22, 0.24, 0.27, 1), 0.42, 0.72),
        "tarmac": make_mat("tarmac_apron", (0.28, 0.29, 0.31, 1), 0.88, 0.0, "tarmac_albedo.png", "tarmac_normal.png", 0.24, tex_scale=0.25),
        "water": make_mat("beira_water", (0.08, 0.30, 0.40, 1), 0.08, 0.12),
        "grass": make_mat("galle_grass", (0.22, 0.48, 0.20, 1), 0.88, 0.0),
        "bo_leaves": make_mat("bo_leaves", (0.18, 0.48, 0.18, 1), 0.78, 0.0),
        "red_paint": make_mat("red_paint", (0.76, 0.20, 0.16, 1), 0.48, 0.25, None, "corrugated_normal.png", 0.26, tex_scale=0.5),
        "blue_paint": make_mat("blue_paint", (0.16, 0.36, 0.66, 1), 0.48, 0.25, None, "corrugated_normal.png", 0.26, tex_scale=0.5),
        "yellow_paint": make_mat("yellow_paint", (0.88, 0.68, 0.14, 1), 0.46, 0.25, None, "corrugated_normal.png", 0.22, tex_scale=0.5),
        "teal_paint": make_mat("teal_paint", (0.14, 0.48, 0.46, 1), 0.48, 0.25, None, "corrugated_normal.png", 0.26, tex_scale=0.5),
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


def join_part(objs, name: str, uv_scale=0.1, smooth_angle=35):
    objs = [o for o in objs if o is not None]
    if not objs:
        return None
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    res = bpy.context.active_object
    res.name = name
    bpy.ops.object.shade_smooth()
    apply_box_uv(res, scale=uv_scale)
    res.select_set(False)
    return res


def add_box(name, loc, size, mat, rot=(0, 0, 0), bevel_w=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel_w > 0:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width = bevel_w
        b.segments = 1
        bpy.ops.object.modifier_apply(modifier=b.name)
    o.data.materials.append(mat)
    return o


def add_cyl(name, loc, r1, r2, depth, segs, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=r1, radius2=r2, depth=depth, location=(loc[0], loc[1], loc[2] + depth * 0.5), rotation=rot)
    o = bpy.context.active_object
    o.name = name
    if rot != (0, 0, 0):
        o.location = loc
    o.data.materials.append(mat)
    return o


def add_loft(name, rings, mat, cap=True):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bm_rings = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(bm_rings[0])
    for ri in range(len(bm_rings) - 1):
        r0, r1 = bm_rings[ri], bm_rings[ri + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    if cap:
        bm.faces.new(list(reversed(bm_rings[0])))
        bm.faces.new(bm_rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    return o


def add_lathe(name, profile_rz, segs, mat, cx=0, cy=0):
    rings = []
    for r, z in profile_rz:
        rings.append([(cx + r * math.cos(2 * math.pi * i / segs), cy + r * math.sin(2 * math.pi * i / segs), z) for i in range(segs)])
    return add_loft(name, rings, mat, cap=True)


def add_curved_petal(name, ang, r_base, z_base, height, width, thickness, lean_out, mat, steps=6):
    """Sculpted curved 3D architectural lotus petal with rib ridge."""
    ca, sa = math.cos(ang), math.sin(ang)
    tx, ty = -sa, ca  # tangential
    rings = []
    for s in range(steps + 1):
        t = s / float(steps)
        z = z_base + t * height
        r_mid = r_base + lean_out * math.sin(t * math.pi * 0.85)
        w = width * math.sin(math.pi * (0.12 + 0.80 * t)) * (1.0 - 0.55 * t * t)
        th = thickness * (1.0 - 0.5 * t)
        cx, cy = ca * r_mid, sa * r_mid
        rings.append([
            (cx - tx * w, cy - ty * w, z),
            (cx + ca * th * 0.6, cy + sa * th * 0.6, z),
            (cx + tx * w, cy + ty * w, z),
            (cx - ca * th * 0.4, cy - sa * th * 0.4, z),
        ])
    return add_loft(name, rings, mat, cap=True)


def export_and_preview(model_name: str, objs):
    bpy.ops.file.pack_all()
    tot_tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs if o and o.type == "MESH")
    out_glb = os.path.join(OUT_DIR, f"{model_name}.glb")
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format="GLB",
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    sz_kb = os.path.getsize(out_glb) / 1024.0

    # Quick angled Workbench render to visually inspect every landmark
    all_pts = [o.matrix_world @ v.co for o in objs if o and o.type == "MESH" for v in o.data.vertices]
    xs = [p.x for p in all_pts]; ys = [p.y for p in all_pts]; zs = [p.z for p in all_pts]
    cx, cy, cz = (min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5
    span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), 4.0)

    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = (cx + span * 1.15, cy - span * 1.25, cz + span * 0.68)
    direction = Vector((cx, cy, cz)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam

    bpy.context.scene.render.engine = "BLENDER_WORKBENCH"
    bpy.context.scene.display.shading.light = "STUDIO"
    bpy.context.scene.display.shading.color_type = "TEXTURE"
    bpy.context.scene.render.resolution_x = 512
    bpy.context.scene.render.resolution_y = 512
    bpy.context.scene.render.filepath = os.path.join(PREVIEW_DIR, f"{model_name}.png")
    bpy.ops.render.render(write_still=True)

    print(f"BUILT {model_name:24s} | {tot_tris:5d} tris | {sz_kb:6.1f} KB")


# ==============================================================================
# 1. LOTUS TOWER (Nelum Kuluna) — Folded Lotus Base, Fluted Stem, Blooming Crown
# ==============================================================================
def build_lotus_tower():
    """Game-scale profile based on worldradiomap.com/lk/colombo_img/lotus_02.jpg."""
    import numpy as np
    clear_scene()
    # Seamless enamel panels with recessed joints and brushed surface variation.
    y, x = np.indices((128, 128))
    joint = np.minimum(x, y) < 2
    grain = np.random.default_rng(42).normal(0, .012, x.shape)
    height = grain - joint * .35
    dx, dy = [np.roll(height, 1, axis=a) - np.roll(height, -1, axis=a) for a in (1, 0)]
    one = np.ones_like(height)

    def texture(name, rgb, linear=True):
        img = bpy.data.images.new(name, 128, 128)
        if linear:
            img.colorspace_settings.name = 'Non-Color'
        img.pixels.foreach_set(np.stack((*rgb, one), axis=-1).clip(0, 1).astype('f').ravel())
        img.pack()
        return img

    normal = texture('Panel relief', (.5 + dx, .5 + dy, one))
    mats = {}
    for key, color, rough, metal in [
        ('Jade','15a756',.48,.13), ('Leaf','087443',.39,.24),
        ('Berry','991446',.26,.48), ('Rose','da226c',.28,.44),
        ('Pink','f44899',.25,.42), ('Glass','174059',.17,.54),
        ('Pearl','eeeae1',.39,.26), ('Stone','94928c',.68,.04),
        ('Steel','b9c3cf',.32,.68), ('Signal','ea4132',.38,.22)]:
        mat = bpy.data.materials.new(key)
        mats[key] = mat
        mat.use_nodes = True
        nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
        shader = nodes.get('Principled BSDF')
        shader.inputs['Metallic'].default_value = metal
        rgb = [v / 255 for v in bytes.fromhex(color)]
        mat.diffuse_color = (*[v ** 2.2 for v in rgb], 1)
        bump = nodes.new('ShaderNodeNormalMap')
        bump.inputs['Strength'].default_value = .32
        link(bump.outputs[0], shader.inputs['Normal'])
        for img, socket in [
            (texture(key+' finish', [v * (1 + grain - joint*.18) for v in rgb], False), shader.inputs['Base Color']),
            (texture(key+' roughness', [rough + grain + .14*joint]*3), shader.inputs['Roughness']),
            (normal, bump.inputs['Color'])]:
            node = nodes.new('ShaderNodeTexImage')
            node.image = img
            link(node.outputs[0], socket)

    objs = []
    def shell(name, profile, n=48, petals=False):
        # Each row specifies elevation, radius and finish of the band above it.
        verts, faces, finishes = [], [], []
        for j, (z, r, finish) in enumerate(profile):
            for i in range(n):
                a = math.tau*i/n
                verts.append((r*math.cos(a), r*math.sin(a), z))
                if j:
                    p = (j-1)*n+i
                    q = (j-1)*n+(i+1)%n
                    faces.append((p,q,q+n,p+n))
                    finishes.append(profile[j-1][2])
        for end, row in [(tuple(reversed(range(n))), 0), (tuple(range(len(verts)-n,len(verts))), -1)]:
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
            f.use_smooth = not petals and len(f.vertices)==4 and abs(f.normal.z)<.75
            for k, idx in enumerate(f.loop_indices):
                v = mesh.vertices[mesh.loops[idx].vertex_index].co
                u = (f.index%n + int(k in (1,2))) * .5
                uv.data[idx].uv = (u, v.z*.65) if abs(f.normal.z)<.75 else (v.x,v.y)
        return obj

    shell('Circular concourse', [(0,13,'Stone'),(.32,13,'Pearl'),(.55,12,'Glass'),
          (2.5,12,'Steel'),(2.65,13,'Glass'),(4.1,13,'Pearl'),(4.25,13.7,'Pearl'),
          (4.55,13.7,'Stone'),(5,11,'Stone')],64)
    shell('Tapered green shaft', [(4.95,4,'Leaf'),(6,3.55,'Jade'),(14,3,'Jade'),
          (32,2.52,'Jade'),(49,2.32,'Jade'),(52,2.37,'Pearl'),(52.22,2.38,'Jade'),
          (53.5,2.43,'Steel'),(53.7,2.47,'Jade'),(56,2.82,'Leaf'),(60,4,'Leaf')])
    shell('Observation galleries', [(58,3.2,'Glass'),(62,5.25,'Glass'),(63.9,5.49,'Steel'),
          (64.06,5.49,'Glass'),(65.2,5.1,'Glass'),(67,3.85,'Pearl'),(68.1,2.7,'Pearl')])

    # Staggered pointed lobes with a raised central fold and diamond facets.
    for tier, (offset, rows) in enumerate([
        (0, [(56,2.84,.04),(58,3.84,.52),(60,4.76,.97),(62,5.41,.54),(63.8,5.58,.02)]),
        (.5, [(58.4,4.18,.03),(60.5,5.04,.55),(62.2,5.58,1),(63.8,5.69,.99),(65.5,5.1,.5),(67.6,3.5,.02)]),
        (0, [(55,2.68,.04),(57,3.42,1),(58,4.02,.68),(59.8,4.88,.02)])]):
        verts, faces = [], []
        for i in range(12):
            for j,(z,r,w) in enumerate(rows):
                for k in range(-2,3):
                    a = math.tau*(i+offset+k*w*.25)/12
                    radius = r + .18*w*(1-abs(k)/2)
                    p = len(verts)
                    verts.append((radius*math.cos(a),radius*math.sin(a),z))
                    if j and k>-2:
                        faces.extend([(p-6,p-5,p),(p-6,p,p-1)])
        mesh = bpy.data.meshes.new('Folded panels')
        mesh.from_pydata(verts,[],faces)
        obj = bpy.data.objects.new(['Lower corolla','Upper corolla','Sepals'][tier],mesh)
        bpy.context.collection.objects.link(obj)
        objs.append(obj)
        for key in [('Berry','Rose'),('Rose','Pink'),('Leaf','Jade')][tier]:
            mesh.materials.append(mats[key])
        uv = mesh.uv_layers.new()
        for f in mesh.polygons:
            f.material_index = int((f.index//2)%4 in (1,2))
            for idx in f.loop_indices:
                p = mesh.loops[idx].vertex_index
                uv.data[idx].uv = (p%5*.5,verts[p][2]*.5)

    shell('Antenna housing', [(67.6,2.55,'Pearl'),(68.6,2.55,'Steel'),(68.75,2.94,'Pearl'),
          (69,2.94,'Pearl'),(69,2.12,'Pearl'),(71.1,2.12,'Steel'),(71.25,2.25,'Pearl'),
          (71.4,2.25,'Pearl')],32)
    shell('Broadcast mast', [(71.4,.74,'Steel'),(79,.62,'Pearl'),(79.4,1,'Pearl'),
          (79.8,1,'Pearl'),(80,.4,'Pearl'),(89,.32,'Steel'),(89.3,.51,'Pearl'),
          (89.6,.24,'Pearl'),(95,.18,'Steel'),(95.2,.33,'Steel'),(95.4,.12,'Steel'),
          (99.25,.08,'Signal'),(99.6,.09,'Signal')],16)
    bpy.context.view_layer.update()
    if os.getenv('LOTUS_BLEND'):
        bpy.ops.wm.save_as_mainfile(filepath=os.environ['LOTUS_BLEND'])
    export_and_preview("lotus_tower", objs)


# ==============================================================================
# 2. COLOMBO SKYLINE — WTC Twin Towers + Leaning Altair + One Galle Face
# ==============================================================================
def build_colombo_skyline():
    clear_scene(); m = shared_mats(); objs = []
    # Granite plaza
    objs.append(join_part([add_box("Plaza", (0, 0, 0.6), (52, 24, 1.2), m["granite"], bevel_w=0.15)], "Skyline_Plaza"))

    # WTC Colombo 39-storey chamfered Twin Towers + Echelon Podium + Skybridge
    wtc_parts = [
        add_box("WTC_Pod", (-9.5, -5.0, 3.8), (19.5, 11.5, 5.2), m["cream"], bevel_w=0.15),
        add_box("WTC_A", (-14.0, -5.0, 29.0), (7.4, 7.4, 46.0), m["curtain_glass"], bevel_w=0.4),
        add_box("WTC_B", (-5.0, -5.0, 29.0), (7.4, 7.4, 46.0), m["curtain_glass"], bevel_w=0.4),
        add_box("WTC_Bridge", (-9.5, -5.0, 22.0), (4.2, 4.0, 3.2), m["steel"]),
        add_cyl("WTC_SpireA", (-14.0, -5.0, 52.0), 0.35, 0.05, 6.0, 8, m["steel"]),
        add_cyl("WTC_SpireB", (-5.0, -5.0, 52.0), 0.35, 0.05, 6.0, 8, m["steel"]),
    ]
    for z in range(12, 50, 5):
        wtc_parts.append(add_box(f"BandA_{z}", (-14.0, -5.0, z), (7.7, 7.7, 0.45), m["steel"]))
        wtc_parts.append(add_box(f"BandB_{z}", (-5.0, -5.0, z), (7.7, 7.7, 0.45), m["steel"]))
    objs.append(join_part(wtc_parts, "WTC_Twin_Towers", uv_scale=0.08))

    # Moshe Safdie's Altair Colombo — Vertical Tower + 14-deg Leaning Diagrid Tower + Sky Garden Crown!
    alt_parts = [
        add_box("Alt_Pod", (11.5, -4.5, 3.8), (12.0, 10.5, 5.2), m["granite"], bevel_w=0.15),
        add_box("Alt_Vert", (14.2, -4.5, 28.0), (5.2, 7.2, 43.0), m["curtain_glass"], bevel_w=0.25),
        add_loft("Alt_Lean", [
            [(5.5, -7.8, 6.4), (10.5, -7.8, 6.4), (10.5, -1.2, 6.4), (5.5, -1.2, 6.4)],
            [(7.8, -7.8, 25.0), (12.2, -7.8, 25.0), (12.2, -1.2, 25.0), (7.8, -1.2, 25.0)],
            [(10.2, -7.6, 44.5), (14.2, -7.6, 44.5), (14.2, -1.4, 44.5), (10.2, -1.4, 44.5)],
        ], m["curtain_glass"]),
        add_box("Alt_Crown", (13.2, -4.5, 50.8), (8.2, 7.4, 2.6), m["steel"]),
        add_box("Alt_Garden", (13.2, -4.5, 52.3), (7.4, 6.6, 0.6), m["grass"]),
    ]
    objs.append(join_part(alt_parts, "Altair_Diagrid_Tower", uv_scale=0.08))

    # Waterfront Commercial Hotel + Cylindrical Helipad Tower
    wing_parts = [
        add_box("Hotel_West", (-20.8, 5.0, 17.5), (9.4, 8.6, 33.0), m["stucco"], bevel_w=0.25),
        add_cyl("East_Cyl", (20.8, 4.2, 1.2), 4.8, 4.8, 36.0, 16, m["curtain_glass"]),
        add_cyl("East_Heli", (20.8, 4.2, 37.2), 4.6, 4.6, 0.5, 16, m["granite"]),
    ]
    for z in range(7, 32, 4):
        wing_parts.append(add_box(f"HW_{z}", (-20.8, 5.0, z), (9.7, 7.2, 1.3), m["curtain_glass"]))
    for z in range(6, 35, 5):
        wing_parts.append(add_cyl(f"ER_{z}", (20.8, 4.2, z), 5.05, 5.05, 0.4, 16, m["steel"]))
    objs.append(join_part(wing_parts, "Waterfront_Towers", uv_scale=0.08))
    export_and_preview("colombo_skyline", objs)


# ==============================================================================
# 3. NELUM POKUNA THEATRE — Polonnaruwa Lotus Pond Inspiration + 12 Crimson Petals
# ==============================================================================
def build_nelum_pokuna():
    clear_scene(); m = shared_mats(); objs = []
    base_parts = [
        add_cyl("Terrace", (0, 0, 0), 14.8, 14.5, 0.9, 24, m["granite"]),
        add_cyl("PondWater", (0, 0, 0.9), 13.4, 13.4, 0.25, 24, m["water"]),
        add_cyl("PondInner", (0, 0, 0.9), 11.4, 11.0, 0.9, 16, m["stucco"]),
    ]
    objs.append(join_part(base_parts, "Lotus_Pond_Basin"))

    foyer_parts = [
        add_cyl("GlassDrum", (0, 0, 1.8), 8.2, 8.0, 5.8, 24, m["glass_tint"]),
        add_cyl("DrumCrown", (0, 0, 7.6), 8.9, 8.9, 0.7, 24, m["stucco"]),
        add_cyl("FlyTower", (0, 0, 8.3), 5.6, 5.2, 2.3, 16, m["crimson_petal"]),
        add_cyl("RoofGold", (0, 0, 10.6), 3.4, 3.0, 0.5, 16, m["gold"]),
        add_box("Canopy", (0, -10.8, 4.2), (7.6, 4.4, 0.45), m["stucco"], bevel_w=0.08),
    ]
    objs.append(join_part(foyer_parts, "Foyer_And_FlyTower"))

    petal_parts = []
    for i in range(12):
        ang = i * (2 * math.pi / 12)
        petal_parts.append(add_curved_petal(f"NP_Outer_{i}", ang, 8.8, 1.5, 7.2, 1.75, 0.9, 1.6, m["crimson_petal"]))
        petal_parts.append(add_curved_petal(f"NP_Inner_{i}", ang + math.pi / 12, 7.6, 2.8, 5.4, 1.4, 0.7, 1.1, m["lotus_light"]))
    objs.append(join_part(petal_parts, "Folded_Lotus_Shell"))
    export_and_preview("nelum_pokuna", objs)


# ==============================================================================
# 4. COLOMBO TOWN HALL — White House Beaux-Arts Dome & Corinthian Portico
# ==============================================================================
def build_town_hall():
    clear_scene(); m = shared_mats(); objs = []
    plinth = [
        add_box("Plinth", (0, 0, 0.65), (25.0, 17.0, 1.3), m["granite"], bevel_w=0.12),
        add_box("S1", (0, -9.6, 0.225), (8.6, 3.4, 0.45), m["granite"]),
        add_box("S2", (0, -9.0, 0.675), (7.8, 2.2, 0.45), m["granite"]),
        add_box("S3", (0, -8.4, 1.125), (7.0, 1.2, 0.45), m["granite"]),
    ]
    objs.append(join_part(plinth, "Granite_Plinth_Stairs"))

    body = [
        add_box("MainBlock", (0, 0, 4.6), (21.0, 12.2, 6.6), m["stucco"], bevel_w=0.14),
        add_box("Belt", (0, 0, 4.4), (21.5, 12.7, 0.35), m["cream"]),
        add_box("Cornice", (0, 0, 8.15), (22.0, 13.2, 0.55), m["cream"], bevel_w=0.08),
        add_box("Parapet", (0, 0, 8.8), (21.4, 12.6, 0.75), m["stucco"]),
        add_box("PortDeck", (0, -7.2, 1.5), (8.4, 3.2, 0.4), m["granite"]),
        add_box("PortEntab", (0, -7.3, 8.15), (8.6, 3.2, 0.75), m["cream"]),
        add_loft("Pediment", [
            [(-4.3, -8.9, 8.55), (4.3, -8.9, 8.55), (4.3, -5.8, 8.55), (-4.3, -5.8, 8.55)],
            [(-0.08, -8.9, 10.4), (0.08, -8.9, 10.4), (0.08, -5.8, 10.4), (-0.08, -5.8, 10.4)],
        ], m["stucco"]),
    ]
    for cx in (-3.2, -1.1, 1.1, 3.2):
        body.append(add_cyl(f"Col_{cx}", (cx, -8.2, 1.7), 0.34, 0.28, 6.1, 12, m["stucco"]))
    for wx in [-8.0 + i * 3.2 for i in range(6)]:
        for wz in (2.8, 6.0):
            body.append(add_box(f"WF_{wx}_{wz}", (wx, -6.12, wz), (1.1, 0.25, 1.9), m["window_dark"]))
            body.append(add_box(f"WB_{wx}_{wz}", (wx, 6.12, wz), (1.1, 0.25, 1.9), m["window_dark"]))
    objs.append(join_part(body, "Beaux_Arts_Wings_Portico"))

    dome_parts = [
        add_cyl("Drum", (0, 0, 9.15), 5.0, 4.9, 2.5, 12, m["stucco"]),
        add_lathe("Dome", [(4.6, 11.65), (4.45, 12.8), (3.85, 14.0), (2.6, 15.1), (1.0, 15.8)], 24, m["stucco"]),
        add_cyl("Cupola", (0, 0, 15.8), 0.95, 0.85, 1.3, 12, m["cream"]),
        add_cyl("Finial", (0, 0, 17.1), 0.42, 0.05, 1.8, 10, m["gold"]),
    ]
    for i in range(12):
        a = i * (2 * math.pi / 12)
        dome_parts.append(add_box(f"DP_{i}", (math.cos(a) * 4.95, math.sin(a) * 4.95, 10.4), (0.4, 0.4, 2.4), m["cream"], rot=(0, 0, a)))
    objs.append(join_part(dome_parts, "Capitol_Dome_Cupola"))
    export_and_preview("town_hall", objs)


# ==============================================================================
# 5. INDEPENDENCE MEMORIAL HALL — Kandyan Magul Maduwa Pillars & Curved Roofs
# ==============================================================================
def build_independence_hall():
    clear_scene(); m = shared_mats(); objs = []
    terrace = [
        add_box("P1", (0, 0, 0.6), (23.5, 17.5, 1.2), m["granite"], bevel_w=0.12),
        add_box("P2", (0, 0, 1.65), (19.8, 13.8, 0.9), m["granite"], bevel_w=0.10),
        add_box("Stair1", (0, -9.0, 0.25), (6.6, 2.2, 0.5), m["granite"]),
        add_box("Stair2", (0, -8.3, 0.72), (5.8, 1.4, 0.45), m["granite"]),
        add_box("Stair3", (0, -7.2, 1.4), (5.0, 1.0, 0.6), m["granite"]),
        # Guardian Lion Pedestals flanking stairs
        add_box("LionL", (-3.8, -8.6, 1.4), (1.1, 1.4, 1.3), m["cream"], bevel_w=0.1),
        add_box("LionR", (3.8, -8.6, 1.4), (1.1, 1.4, 1.3), m["cream"], bevel_w=0.1),
        # Central D.S. Senanayake Memorial Pedestal
        add_box("Dais", (0, 0, 2.5), (3.2, 3.2, 0.8), m["granite"]),
        add_box("StatueBase", (0, 0, 3.5), (1.6, 1.6, 1.2), m["cream"]),
    ]
    objs.append(join_part(terrace, "Terrace_Lions_Dais"))

    cols = []
    col_coords = [(-7.2 + ix * 3.6, -4.5 + iy * 3.0) for ix in range(5) for iy in range(4) if (ix in (0, 4) or iy in (0, 3))]
    for ci, (cx, cy) in enumerate(col_coords):
        cols.append(add_box(f"CB_{ci}", (cx, cy, 2.35), (1.05, 1.05, 0.5), m["cream"], bevel_w=0.06))
        cols.append(add_cyl(f"CS_{ci}", (cx, cy, 2.6), 0.36, 0.32, 4.7, 8, m["cream"]))
        cols.append(add_box(f"CC_{ci}", (cx, cy, 7.5), (1.1, 1.1, 0.45), m["cream"], bevel_w=0.06))
    cols.append(add_box("Architrave", (0, 0, 8.0), (17.6, 11.6, 0.65), m["teak"]))
    objs.append(join_part(cols, "Kandyan_Pillars"))

    # Two-tiered sweeping Kandyan clay-tiled roof (with concave slope profile!)
    roofs = [
        add_loft("RoofT1", [
            [(-10.5, -7.5, 8.2), (10.5, -7.5, 8.2), (10.5, 7.5, 8.2), (-10.5, 7.5, 8.2)],
            [(-8.4, -5.8, 9.2), (8.4, -5.8, 9.2), (8.4, 5.8, 9.2), (-8.4, 5.8, 9.2)],
            [(-6.2, -4.1, 10.8), (6.2, -4.1, 10.8), (6.2, 4.1, 10.8), (-6.2, 4.1, 10.8)],
        ], m["terracotta"]),
        add_box("Clerestory", (0, 0, 11.35), (11.6, 7.4, 1.1), m["stucco"]),
        add_loft("RoofT2", [
            [(-6.8, -4.6, 11.8), (6.8, -4.6, 11.8), (6.8, 4.6, 11.8), (-6.8, 4.6, 11.8)],
            [(-4.6, -3.0, 12.7), (4.6, -3.0, 12.7), (4.6, 3.0, 12.7), (-4.6, 3.0, 12.7)],
            [(-2.4, -1.2, 13.8), (2.4, -1.2, 13.8), (2.4, 1.2, 13.8), (-2.4, 1.2, 13.8)],
        ], m["terracotta"]),
        add_box("Ridge", (0, 0, 14.0), (4.6, 0.55, 0.5), m["terracotta"]),
        add_cyl("FinL", (-1.8, 0, 14.25), 0.30, 0.04, 1.4, 10, m["gold"]),
        add_cyl("FinR", (1.8, 0, 14.25), 0.30, 0.04, 1.4, 10, m["gold"]),
    ]
    objs.append(join_part(roofs, "Kandyan_Tiled_Roofs"))
    export_and_preview("independence_hall", objs)


# ==============================================================================
# 6. COLOMBO FORT / CARGILLS "RED PALACE" (kotuwa_fort_building)
# ==============================================================================
def build_kotuwa_fort():
    clear_scene(); m = shared_mats(); objs = []
    main = [
        add_box("Plinth", (0, 0, 0.4), (30.5, 13.5, 0.8), m["granite"]),
        add_box("Hall", (0, 0, 5.3), (28.0, 10.4, 9.0), m["brick"]),
        add_box("MidBand", (0, 0, 5.1), (28.6, 11.0, 0.5), m["stucco"]),
        add_box("TopBand", (0, 0, 9.9), (29.2, 11.6, 0.6), m["stucco"], bevel_w=0.08),
        add_box("VerFloor", (0, -6.2, 0.4), (28.6, 3.2, 0.8), m["granite"]),
        add_box("VerBeam", (0, -7.2, 9.6), (28.2, 1.1, 0.55), m["stucco"]),
        add_loft("MainRoof", [
            [(-15.2, -8.4, 10.2), (15.2, -8.4, 10.2), (15.2, 6.2, 10.2), (-15.2, 6.2, 10.2)],
            [(-11.2, -2.0, 13.8), (11.2, -2.0, 13.8), (11.2, -0.2, 13.8), (-11.2, -0.2, 13.8)],
        ], m["terracotta"]),
    ]
    for px in [-13.2 + i * 4.4 for i in range(7)]:
        main.append(add_box(f"Pier_{px}", (px, -7.2, 5.2), (0.85, 0.95, 8.8), m["stucco"], bevel_w=0.06))
        main.append(add_box(f"Tie_{px}", (px, -6.1, 9.6), (0.6, 2.2, 0.45), m["stucco"]))
    for wx in [-11.0 + i * 4.4 for i in range(6)]:
        for wz in (3.0, 7.5):
            main.append(add_box(f"WF_{wx}_{wz}", (wx, -5.22, wz), (1.5, 0.25, 2.2), m["window_dark"]))
            main.append(add_box(f"WB_{wx}_{wz}", (wx, 5.22, wz), (1.5, 0.25, 2.2), m["window_dark"]))
    objs.append(join_part(main, "Red_Palace_Colonnade"))

    turret = [
        add_box("Turret", (0, 0, 14.4), (5.2, 5.2, 7.2), m["brick"]),
        add_box("TurTrim", (0, 0, 18.25), (5.7, 5.7, 0.5), m["stucco"]),
        add_loft("TurRoof", [
            [(-2.9, -2.9, 18.5), (2.9, -2.9, 18.5), (2.9, 2.9, 18.5), (-2.9, 2.9, 18.5)],
            [(-0.2, -0.2, 21.8), (0.2, -0.2, 21.8), (0.2, 0.2, 21.8), (-0.2, 0.2, 21.8)],
        ], m["terracotta"]),
        add_cyl("TurFin", (0, 0, 21.8), 0.25, 0.04, 1.4, 8, m["gold"]),
        add_cyl("DialF", (0, -2.65, 16.0), 1.1, 1.1, 0.2, 16, m["clock_face"], rot=(math.radians(90), 0, 0)),
        add_cyl("DialB", (0, 2.65, 16.0), 1.1, 1.1, 0.2, 16, m["clock_face"], rot=(math.radians(90), 0, 0)),
        add_cyl("DialL", (-2.65, 0, 16.0), 1.1, 1.1, 0.2, 16, m["clock_face"], rot=(0, math.radians(90), 0)),
        add_cyl("DialR", (2.65, 0, 16.0), 1.1, 1.1, 0.2, 16, m["clock_face"], rot=(0, math.radians(90), 0)),
    ]
    objs.append(join_part(turret, "Clock_Turret"))

    stalls = []
    for sx, sy in [(-16.5, -11.0), (-9.0, -12.5), (9.5, -12.5), (16.5, -10.5)]:
        stalls.append(add_box(f"St_{sx}", (sx, sy, 1.1), (4.2, 3.0, 2.2), m["teak"]))
        stalls.append(add_loft(f"StR_{sx}", [
            [(sx - 2.4, sy - 1.8, 2.2), (sx + 2.4, sy - 1.8, 2.2), (sx + 2.4, sy + 1.8, 2.2), (sx - 2.4, sy + 1.8, 2.2)],
            [(sx - 0.4, sy - 0.4, 3.2), (sx + 0.4, sy - 0.4, 3.2), (sx + 0.4, sy + 0.4, 3.2), (sx - 0.4, sy + 0.4, 3.2)],
        ], m["terracotta"]))
    stalls.append(add_box("CrL", (-5.5, -10.5, 0.6), (2.6, 1.1, 1.2), m["dark_metal"], bevel_w=0.06))
    stalls.append(add_box("CrR", (5.5, -10.5, 0.6), (2.6, 1.1, 1.2), m["dark_metal"], bevel_w=0.06))
    objs.append(join_part(stalls, "Pettah_Market_Stalls"))
    export_and_preview("kotuwa_fort_building", objs)


# ==============================================================================
# 7. GALLE FACE GREEN PROMENADE — Sea Wall, Colonial Pavilion, Lion Flagpoles & Kiosks
# ==============================================================================
def build_galle_face():
    clear_scene(); m = shared_mats(); objs = []
    ground = [
        add_box("Lawn", (0, 1.0, 0.4), (38.0, 20.0, 0.8), m["grass"]),
        add_box("Walk", (0, -10.5, 0.48), (39.0, 4.5, 0.96), m["cream"]),
        add_box("SeaWall", (0, -12.2, 1.1), (40.0, 1.8, 2.2), m["granite"], bevel_w=0.1),
        add_box("SeaRail", (0, -12.2, 2.95), (37.0, 0.42, 0.25), m["stucco"]),
    ]
    for px in range(-18, 20, 4):
        ground.append(add_box(f"Post_{px}", (px, -12.2, 2.6), (0.72, 0.82, 0.85), m["stucco"]))
    objs.append(join_part(ground, "SeaWall_And_Lawn"))

    pav = [
        add_box("PavBase", (0, 1.8, 1.15), (11.6, 11.6, 0.7), m["stucco"], bevel_w=0.1),
        add_box("PavBeam", (0, 1.8, 6.4), (10.2, 10.2, 0.6), m["stucco"]),
        add_loft("PavR1", [
            [(-6.4, -4.6, 6.7), (6.4, -4.6, 6.7), (6.4, 8.2, 6.7), (-6.4, 8.2, 6.7)],
            [(-2.4, -0.6, 9.2), (2.4, -0.6, 9.2), (2.4, 4.2, 9.2), (-2.4, 4.2, 9.2)],
        ], m["terracotta"]),
        add_loft("PavR2", [
            [(-2.6, -0.8, 9.2), (2.6, -0.8, 9.2), (2.6, 4.4, 9.2), (-2.6, 4.4, 9.2)],
            [(-0.2, 1.6, 10.6), (0.2, 1.6, 10.6), (0.2, 2.0, 10.6), (-0.2, 2.0, 10.6)],
        ], m["terracotta"]),
        add_cyl("PavFin", (0, 1.8, 10.6), 0.32, 0.05, 1.5, 10, m["gold"]),
    ]
    for cx, cy in [(-4.2, -2.2), (4.2, -2.2), (-4.2, 5.8), (4.2, 5.8)]:
        pav.append(add_cyl(f"PC_{cx}_{cy}", (cx, cy, 1.5), 0.42, 0.36, 4.6, 12, m["stucco"]))
    objs.append(join_part(pav, "Colonial_Pavilion"))

    poles_kiosks = []
    for fx in (-14.0, 14.0):
        poles_kiosks.append(add_cyl(f"PB_{fx}", (fx, -6.0, 0.8), 0.9, 0.8, 0.9, 8, m["granite"]))
        poles_kiosks.append(add_cyl(f"PM_{fx}", (fx, -6.0, 1.7), 0.18, 0.10, 13.5, 10, m["steel"]))
        poles_kiosks.append(add_box(f"Flag_{fx}", (fx + 1.9, -6.0, 13.8), (3.6, 0.12, 2.0), m["red_paint"]))
        poles_kiosks.append(add_box(f"FlagBorder_{fx}", (fx + 1.9, -6.0, 13.8), (3.7, 0.14, 0.25), m["gold"]))
    for kx in (-12.5, 12.5):
        poles_kiosks.append(add_box(f"Kiosk_{kx}", (kx, 7.2, 1.95), (4.0, 3.0, 2.3), m["cream"]))
        poles_kiosks.append(add_loft(f"KR_{kx}", [
            [(kx - 2.4, 5.3, 3.1), (kx + 2.4, 5.3, 3.1), (kx + 2.4, 9.1, 3.1), (kx - 2.4, 9.1, 3.1)],
            [(kx - 0.4, 6.8, 4.2), (kx + 0.4, 6.8, 4.2), (kx + 0.4, 7.6, 4.2), (kx - 0.4, 7.6, 4.2)],
        ], m["terracotta"]))
    objs.append(join_part(poles_kiosks, "Flagpoles_And_Kiosks"))
    export_and_preview("galle_face_promenade", objs)


# ==============================================================================
# 8. SEEMA MALAKA (gangaramaya_lake) — Geoffrey Bawa's 3 Floating Beira Lake Pavilions!
# ==============================================================================
def build_gangaramaya_lake():
    clear_scene(); m = shared_mats(); objs = []
    # Three authentic connected platforms over Beira Lake + boardwalk bridges!
    piers = [
        add_box("MainDeck", (0, 0, 0.6), (13.0, 13.0, 1.2), m["granite"], bevel_w=0.1),
        add_box("WestDeck", (-12.5, 0, 0.55), (7.5, 7.5, 1.1), m["granite"], bevel_w=0.1),
        add_box("EastDeck", (12.5, 0, 0.55), (7.5, 7.5, 1.1), m["granite"], bevel_w=0.1),
        add_box("BridgeW", (-7.6, 0, 0.85), (2.8, 2.6, 0.45), m["teak"]),
        add_box("BridgeE", (7.6, 0, 0.85), (2.8, 2.6, 0.45), m["teak"]),
    ]
    objs.append(join_part(piers, "Beira_Lake_Platforms"))

    # Central Geoffrey Bawa Assembly Pavilion (Dark Teak Pillars + Low Blue-Slate Roof!)
    main_pav = [
        add_box("InnerDais", (0, 0, 1.35), (9.5, 9.5, 0.35), m["cream"]),
        add_box("BuddhaBase", (0, 0, 2.0), (2.2, 2.2, 0.9), m["gold"]),
        add_loft("SlateR1", [
            [(-6.8, -6.8, 4.6), (6.8, -6.8, 4.6), (6.8, 6.8, 4.6), (-6.8, 6.8, 4.6)],
            [(-3.8, -3.8, 6.0), (3.8, -3.8, 6.0), (3.8, 3.8, 6.0), (-3.8, 3.8, 6.0)],
        ], m["slate_blue"]),
        add_box("Clere", (0, 0, 6.35), (6.8, 6.8, 0.7), m["teak"]),
        add_loft("SlateR2", [
            [(-4.2, -4.2, 6.7), (4.2, -4.2, 6.7), (4.2, 4.2, 6.7), (-4.2, 4.2, 6.7)],
            [(-0.3, -0.3, 8.2), (0.3, -0.3, 8.2), (0.3, 0.3, 8.2), (-0.3, 0.3, 8.2)],
        ], m["slate_blue"]),
        add_cyl("Kotha", (0, 0, 8.2), 0.3, 0.05, 1.1, 8, m["gold"]),
    ]
    for px in (-4.2, 0.0, 4.2):
        for py in (-4.2, 4.2):
            main_pav.append(add_box(f"TC_{px}_{py}", (px, py, 3.0), (0.42, 0.42, 3.2), m["teak"]))
    objs.append(join_part(main_pav, "Central_Bawa_Pavilion"))

    # Flanking Pavilions & Perimeter Seated Golden Buddha Statues
    flank = []
    for sx in (-12.5, 12.5):
        flank.append(add_loft(f"FlankR_{sx}", [
            [(sx - 3.6, -3.6, 3.8), (sx + 3.6, -3.6, 3.8), (sx + 3.6, 3.6, 3.8), (sx - 3.6, 3.6, 3.8)],
            [(sx - 0.3, -0.3, 5.4), (sx + 0.3, -0.3, 5.4), (sx + 0.3, 0.3, 5.4), (sx - 0.3, 0.3, 5.4)],
        ], m["slate_blue"]))
        for dx in (-2.4, 2.4):
            for dy in (-2.4, 2.4):
                flank.append(add_box(f"FC_{sx}_{dx}_{dy}", (sx + dx, dy, 2.5), (0.32, 0.32, 2.6), m["teak"]))
        flank.append(add_cyl(f"Bud_{sx}", (sx, 0, 1.1), 0.75, 0.35, 1.5, 10, m["gold"]))
    objs.append(join_part(flank, "Flanking_Lake_Shrines"))
    export_and_preview("gangaramaya_lake", objs)


# ==============================================================================
# 9. KELANIYA RAJA MAHA VIHARA — Authentic Dhanyakara (Paddy-Heap) Stupa + Image House
# ==============================================================================
def build_kelaniya_vihara():
    clear_scene(); m = shared_mats(); objs = []
    terrace = [
        add_box("Terrace", (0, 0, 0.8), (23.0, 23.0, 1.6), m["stucco"], bevel_w=0.14),
        add_box("EntryStair", (0, -12.4, 0.7), (5.0, 2.2, 1.4), m["granite"]),
    ]
    for lx, ly in [(-10.5, -10.5), (10.5, -10.5), (-10.5, 10.5), (10.5, 10.5)]:
        terrace.append(add_box(f"Lamp_{lx}_{ly}", (lx, ly, 2.7), (0.7, 0.7, 2.2), m["stucco"]))
    objs.append(join_part(terrace, "Vihara_Terrace"))

    # Authentic Dhanyakara (broad, lower inverted paddy-mound profile!)
    stupa = [
        add_lathe("DhanyakaraDome", [
            (8.8, 1.6), (8.7, 2.1), (8.2, 2.2), (8.1, 2.7), (7.6, 2.8), (7.5, 3.3),
            (7.1, 4.6), (5.8, 6.5), (3.8, 8.0), (1.7, 9.0)
        ], 24, m["stucco"]),
        add_box("Harmika", (0, 0, 9.7), (2.7, 2.7, 1.4), m["cream"], bevel_w=0.06),
        add_cyl("Devata", (0, 0, 10.4), 0.95, 0.90, 0.9, 14, m["gold"]),
        add_cyl("KotKerella", (0, 0, 11.3), 0.95, 0.20, 3.3, 14, m["gold"]),
        add_cyl("Tip", (0, 0, 14.6), 0.16, 0.03, 1.0, 10, m["gold"]),
    ]
    objs.append(join_part(stupa, "Dhanyakara_Stupa"))

    shrine = [
        add_box("ShPlinth", (-13.5, 0, 0.6), (8.5, 11.5, 1.2), m["granite"]),
        add_box("ShWalls", (-13.5, 0, 2.9), (7.2, 9.8, 3.4), m["stucco"]),
        add_box("MakaraTorana", (-9.8, 0, 3.1), (0.5, 2.6, 3.2), m["gold"]),
        add_loft("ShRoof1", [
            [(-18.2, -5.8, 4.6), (-8.8, -5.8, 4.6), (-8.8, 5.8, 4.6), (-18.2, 5.8, 4.6)],
            [(-15.2, -3.2, 6.8), (-11.8, -3.2, 6.8), (-11.8, 3.2, 6.8), (-15.2, 3.2, 6.8)],
        ], m["terracotta"]),
        add_loft("ShRoof2", [
            [(-15.4, -3.4, 6.8), (-11.6, -3.4, 6.8), (-11.6, 3.4, 6.8), (-15.4, 3.4, 6.8)],
            [(-13.6, -1.0, 8.0), (-13.4, -1.0, 8.0), (-13.4, 1.0, 8.0), (-13.6, 1.0, 8.0)],
        ], m["terracotta"]),
    ]
    for cy in [-4.0 + i * 2.65 for i in range(4)]:
        shrine.append(add_cyl(f"VC_{cy}", (-9.4, cy, 1.2), 0.24, 0.22, 3.4, 10, m["teak"]))
    objs.append(join_part(shrine, "Vihara_Mandiraya"))
    export_and_preview("kelaniya_vihara", objs)


# ==============================================================================
# 10. KALUTARA BODHIYA & HOLLOW CHAITYA — Walk-in Hollow Dome + Visible Inner Stupa!
# ==============================================================================
def build_kalutara_bodhiya():
    clear_scene(); m = shared_mats(); objs = []
    terrace = [
        add_box("TBase", (0, 0, 0.75), (24.0, 24.0, 1.5), m["stucco"], bevel_w=0.14),
        add_cyl("TUpper", (0, 0, 1.5), 10.6, 10.4, 0.8, 24, m["cream"]),
    ]
    objs.append(join_part(terrace, "Chaitya_Terrace"))

    # Hollow Chaitya built with arched walk-in portals & visible miniature golden inner stupa!
    hollow_dome = [
        add_lathe("HollowShell", [
            (9.2, 4.8), (8.7, 6.2), (7.6, 8.0), (5.8, 10.0), (3.6, 11.4), (1.7, 12.2)
        ], 24, m["stucco"]),
        # 4 wide structural piers between the 4 walk-in portals (letting you look inside!)
        add_box("PierNE", (6.1, 6.1, 3.6), (3.0, 3.0, 2.7), m["stucco"]),
        add_box("PierNW", (-6.1, 6.1, 3.6), (3.0, 3.0, 2.7), m["stucco"]),
        add_box("PierSE", (6.1, -6.1, 3.6), (3.0, 3.0, 2.7), m["stucco"]),
        add_box("PierSW", (-6.1, -6.1, 3.6), (3.0, 3.0, 2.7), m["stucco"]),
        # Miniature Inner Solid Stupa nestled inside the hollow dome!
        add_lathe("InnerStupa", [(2.2, 2.3), (2.1, 3.1), (1.6, 4.0), (0.6, 4.6)], 16, m["gold"]),
        add_cyl("InnerSpire", (0, 0, 4.6), 0.35, 0.05, 1.6, 10, m["gold"]),
        # Outer Harmika & Golden Spire
        add_box("Harmika", (0, 0, 12.95), (3.0, 3.0, 1.5), m["cream"], bevel_w=0.06),
        add_cyl("Spire", (0, 0, 13.7), 1.15, 0.18, 4.4, 14, m["gold"]),
        add_cyl("Tip", (0, 0, 18.1), 0.16, 0.03, 0.9, 10, m["gold"]),
    ]
    for px, py, rz in [(0, -9.0, 0), (0, 9.0, 0), (-9.0, 0, math.radians(90)), (9.0, 0, math.radians(90))]:
        hollow_dome.append(add_box(f"Arch_{px}_{py}", (px, py, 4.6), (3.2, 1.4, 0.7), m["cream"], rot=(0, 0, rz)))
    objs.append(join_part(hollow_dome, "Hollow_Chaitya_Dome"))

    # Sacred Bodhiya Terrace with Golden Ran Veta Fence & Multi-Canopy Bo Tree
    bo = [
        add_box("BoTer", (14.5, 0, 0.8), (8.2, 8.2, 1.6), m["stucco"], bevel_w=0.1),
        add_box("FenceN", (14.5, 3.8, 2.0), (7.6, 0.25, 0.85), m["gold"]),
        add_box("FenceS", (14.5, -3.8, 2.0), (7.6, 0.25, 0.85), m["gold"]),
        add_box("FenceE", (18.3, 0, 2.0), (0.25, 7.6, 0.85), m["gold"]),
        add_box("FenceW", (10.7, 0, 2.0), (0.25, 7.6, 0.85), m["gold"]),
        add_lathe("BoTrunk", [(0.95, 1.6), (0.65, 3.2), (0.55, 5.2)], 10, m["teak"], cx=14.5, cy=0),
    ]
    for lx, ly, lz, rad in [(14.5, 0, 6.8, 3.4), (12.2, 1.5, 5.9, 2.4), (16.6, -1.4, 6.1, 2.5)]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=rad, location=(lx, ly, lz))
        lf = bpy.context.active_object; lf.scale = (1.15, 1.15, 0.72); bpy.ops.object.transform_apply(scale=True)
        lf.data.materials.append(m["bo_leaves"]); bo.append(lf)
    objs.append(join_part(bo, "Sacred_Bodhiya"))
    export_and_preview("kalutara_bodhiya", objs)


# ==============================================================================
# 11. COLOMBO PORT CONTAINER TERMINAL (port_terminal) — Twin STS Gantry Cranes + Containers
# ==============================================================================
def build_port_terminal():
    clear_scene(); m = shared_mats(); objs = []
    quay = [
        add_box("Quay", (0, 0, 0.25), (44.0, 32.0, 0.5), m["tarmac"]),
        add_box("Curb", (0, -15.6, 0.35), (44.0, 0.9, 0.7), m["granite"]),
    ]
    for bx in range(-18, 19, 9):
        quay.append(add_cyl(f"Bol_{bx}", (bx, -15.6, 0.7), 0.28, 0.24, 0.65, 8, m["yellow_paint"]))
    objs.append(join_part(quay, "Quay_Apron"))

    conts = []
    specs = [
        (-12, -8, 1.9, "red_paint"), (-12, -8, 4.65, "blue_paint"), (-12, -8, 7.4, "yellow_paint"),
        (-4, -8, 1.9, "yellow_paint"), (-4, -8, 4.65, "red_paint"),
        (4, -8, 1.9, "blue_paint"), (4, -8, 4.65, "teal_paint"), (12, -8, 1.9, "red_paint"),
        (6, 2, 1.9, "teal_paint"), (6, 2, 4.65, "red_paint"), (6, 2, 7.4, "blue_paint"),
        (-6, 7, 1.9, "blue_paint"), (-6, 7, 4.65, "yellow_paint"),
        (13, 5, 1.9, "yellow_paint"), (13, 5, 4.65, "blue_paint"),
        (-14, 2, 1.9, "teal_paint"), (-14, 2, 4.65, "red_paint"),
    ]
    for ci, (cx, cy, cz, mk) in enumerate(specs):
        conts.append(add_box(f"C_{ci}", (cx, cy, cz), (6.2, 2.55, 2.75), m[mk], bevel_w=0.06))
    objs.append(join_part(conts, "Container_Stacks"))

    # Twin Harbor Ship-to-Shore (STS) Gantry Cranes
    cranes = []
    for gx in (-11.5, 10.5):
        for lx, ly in [(gx - 3.0, -10.0), (gx - 3.0, 10.0), (gx + 3.0, -10.0), (gx + 3.0, 10.0)]:
            cranes.append(add_box(f"Leg_{gx}_{lx}_{ly}", (lx, ly, 10.4), (0.95, 0.95, 19.8), m["red_paint"]))
        cranes.append(add_box(f"TieF_{gx}", (gx, -10.0, 10.0), (7.0, 0.65, 0.7), m["red_paint"]))
        cranes.append(add_box(f"TieB_{gx}", (gx, 10.0, 10.0), (7.0, 0.65, 0.7), m["red_paint"]))
        cranes.append(add_box(f"Portal_{gx}", (gx, 0, 20.9), (8.2, 22.0, 1.3), m["red_paint"]))
        cranes.append(add_box(f"Boom_{gx}", (gx, -3.5, 22.2), (2.8, 30.0, 1.35), m["yellow_paint"]))
        cranes.append(add_box(f"Cab_{gx}", (gx, -9.0, 19.6), (2.4, 2.8, 1.9), m["dark_metal"]))
        cranes.append(add_loft(f"Apex_{gx}", [
            [(gx - 2.0, -3.0, 22.9), (gx + 2.0, -3.0, 22.9), (gx + 2.0, 3.0, 22.9), (gx - 2.0, 3.0, 22.9)],
            [(gx - 0.5, -0.5, 26.5), (gx + 0.5, -0.5, 26.5), (gx + 0.5, 0.5, 26.5), (gx - 0.5, 0.5, 26.5)],
        ], m["red_paint"]))
    objs.append(join_part(cranes, "STS_Gantry_Cranes"))
    export_and_preview("port_terminal", objs)


# ==============================================================================
# 12. NEGOMBO / KATUNAYAKE AIRFIELD HANGAR + ATC TOWER (airfield_hangar)
# ==============================================================================
def build_airfield_hangar():
    clear_scene(); m = shared_mats(); objs = []
    apron = [
        add_box("Apron", (0, 0, 0.22), (36.0, 26.0, 0.44), m["tarmac"]),
        add_box("LineF", (-2.0, -11.8, 0.48), (18.5, 1.0, 0.08), m["yellow_paint"]),
        add_box("LineC", (-2.0, -3.0, 0.48), (0.65, 16.0, 0.08), m["yellow_paint"]),
    ]
    objs.append(join_part(apron, "Tarmac_Apron"))

    # Ribbed Barrel-Vault Corrugated Steel Hangar (open front & rear for tactical entry!)
    arch_profile = [
        (-10.0, 0.44), (-10.0, 5.4), (-8.4, 8.4), (-4.8, 10.4), (0.0, 11.0), (4.8, 10.4), (8.4, 8.4), (10.0, 5.4), (10.0, 0.44),
        (8.9, 0.44), (8.9, 5.2), (7.5, 7.6), (4.2, 9.3), (0.0, 9.8), (-4.2, 9.3), (-7.5, 7.6), (-8.9, 5.2), (-8.9, 0.44),
    ]
    hangar_parts = [
        add_loft("HangarShell", [[(-2.0 + x, -11.0, z) for x, z in arch_profile], [(-2.0 + x, 11.0, z) for x, z in arch_profile]], m["steel"]),
    ]
    for ry in [-10.5 + i * 5.25 for i in range(5)]:
        hangar_parts.append(add_loft(f"Rib_{ry}", [[(-2.0 + x * 1.04, ry - 0.3, z) for x, z in arch_profile], [(-2.0 + x * 1.04, ry + 0.3, z) for x, z in arch_profile]], m["dark_metal"]))
    for dx in (-8.8, 4.8):
        for dy in (-11.2, 11.2):
            hangar_parts.append(add_box(f"Door_{dx}_{dy}", (dx, dy, 4.25), (3.8, 0.45, 7.6), m["blue_paint"], bevel_w=0.05))
    objs.append(join_part(hangar_parts, "Steel_Barrel_Hangar"))

    atc = [
        add_box("OpsAnnex", (12.0, 2.0, 3.25), (7.5, 13.0, 5.6), m["stucco"]),
        add_cyl("ATCTower", (12.0, -3.5, 6.0), 2.1, 1.8, 4.5, 8, m["stucco"]),
        add_cyl("ATCCab", (12.0, -3.5, 10.5), 2.4, 3.2, 2.6, 8, m["glass_tint"]),
        add_cyl("ATCRoof", (12.0, -3.5, 13.1), 3.6, 3.3, 0.6, 8, m["dark_metal"]),
        add_cyl("RadarMast", (12.0, -3.5, 13.7), 0.25, 0.2, 1.8, 8, m["dark_metal"]),
        add_box("RadarBar", (12.0, -3.5, 15.6), (3.2, 0.35, 0.55), m["stucco"]),
    ]
    objs.append(join_part(atc, "Katunayake_ATC_Annex"))
    export_and_preview("airfield_hangar", objs)


if __name__ == "__main__":
    if "--lotus-only" in sys.argv:
        build_lotus_tower()
    else:
        for fn in [
            build_lotus_tower,
            build_colombo_skyline,
            build_nelum_pokuna,
            build_town_hall,
            build_independence_hall,
            build_kotuwa_fort,
            build_galle_face,
            build_gangaramaya_lake,
            build_kelaniya_vihara,
            build_kalutara_bodhiya,
            build_port_terminal,
            build_airfield_hangar,
        ]:
            fn()
        print("ALL 12 WESTERN PROVINCE LANDMARKS REBUILT IN BLENDER!")
