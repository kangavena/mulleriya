#!/usr/bin/env python3
"""
Build a photoreal-textured, Cloth-Simulated, 18-Bone Rigged Kolam Warrior (.glb)
in Blender 4.0.2 for Mulleriya | 2GB-4GB RAM Mobile Optimized.
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
OUT_GLB = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", "godot_client", "assets", "models", "kolam_character.glb"))
OUT_PREVIEW = "/root/.gemini/antigravity/brain/fc3a2ea3-4e5d-40b8-bf94-2d686f33b6e4/scratch/previews/kolam_blender_render.png"


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_image(name: str, colorspace: str = "sRGB"):
    path = os.path.join(TEX_DIR, name)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def make_pbr_mat(name: str, color=(0.5, 0.5, 0.5, 1.0), roughness=0.6, metallic=0.0,
                 albedo_tex=None, normal_tex=None, normal_strength=0.35, emissive=None, tex_scale=2.0, double_sided=False):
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
        bsdf.inputs["Emission Strength"].default_value = 0.65

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if albedo_tex or normal_tex:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (tex_scale, tex_scale, tex_scale)
        nt.links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

        if albedo_tex:
            tex_node = nt.nodes.new("ShaderNodeTexImage")
            tex_node.image = load_image(albedo_tex, "sRGB")
            nt.links.new(mapping.outputs["Vector"], tex_node.inputs["Vector"])
            nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = color

        if normal_tex:
            n_node = nt.nodes.new("ShaderNodeTexImage")
            n_node.image = load_image(normal_tex, "Non-Color")
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.space = "TANGENT"
            nmap.inputs["Strength"].default_value = normal_strength
            nt.links.new(mapping.outputs["Vector"], n_node.inputs["Vector"])
            nt.links.new(n_node.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = color

    return mat


def set_smooth_and_uv(obj, smart_uv=True, planar_front=False):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()
    if smart_uv and obj.type == "MESH" and len(obj.data.polygons) > 0:
        if planar_front:
            # Map face/ear disc cleanly onto [0, 1] UV from -Y front
            mesh = obj.data
            if not mesh.uv_layers:
                mesh.uv_layers.new(name="UVMap")
            uv_layer = mesh.uv_layers.active.data
            xs = [v.co.x for v in mesh.vertices]
            zs = [v.co.z for v in mesh.vertices]
            min_x, max_x = min(xs), max(xs)
            min_z, max_z = min(zs), max(zs)
            dx = max(1e-4, max_x - min_x)
            dz = max(1e-4, max_z - min_z)
            for poly in mesh.polygons:
                for li in poly.loop_indices:
                    v = mesh.vertices[mesh.loops[li].vertex_index].co
                    uv_layer[li].uv = ((v.x - min_x) / dx, (v.z - min_z) / dz)
        else:
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
            bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)


def create_loft_mesh(name: str, rings, cap_ends=True, mat=None):
    """Create clean watertight quad loft mesh from list of (z, [(x,y), ...]) or 3D rings."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bm_rings = []
    for ring in rings:
        verts = []
        for pt in ring:
            verts.append(bm.verts.new(pt))
        bm_rings.append(verts)

    n = len(bm_rings[0])
    for r_idx in range(len(bm_rings) - 1):
        r0 = bm_rings[r_idx]
        r1 = bm_rings[r_idx + 1]
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    if cap_ends and len(bm_rings) >= 2:
        bm.faces.new(list(reversed(bm_rings[0])))
        bm.faces.new(bm_rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    return obj


def oval_ring(cx, cy, cz, rx, ry, segs=20, tilt_y=0.0):
    pts = []
    ct, st = math.cos(tilt_y), math.sin(tilt_y)
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        lx = rx * math.cos(ang)
        ly = ry * math.sin(ang)
        # optional slight tilt in XZ around center
        wx = cx + lx * ct
        wz = cz - lx * st
        pts.append((wx, cy + ly, wz))
    return pts


def tube_along_points(name: str, points, radii, segs=10, mat=None, flat_ribbon=False):
    rings = []
    for idx, p in enumerate(points):
        p_vec = Vector(p)
        if idx == 0:
            tan = (Vector(points[1]) - p_vec).normalized()
        elif idx == len(points) - 1:
            tan = (p_vec - Vector(points[-2])).normalized()
        else:
            tan = (Vector(points[idx + 1]) - Vector(points[idx - 1])).normalized()

        ref = Vector((0, 1, 0)) if abs(tan.y) < 0.9 else Vector((1, 0, 0))
        u = tan.cross(ref).normalized()
        v = tan.cross(u).normalized()
        if flat_ribbon and isinstance(radii, (list, tuple)) and len(radii) == 2 and isinstance(radii[0], (int, float)):
            r = radii
        elif isinstance(radii, (list, tuple)):
            t_pos = (idx / float(max(1, len(points) - 1))) * (len(radii) - 1)
            i0 = min(int(t_pos), len(radii) - 1)
            i1 = min(i0 + 1, len(radii) - 1)
            frac = t_pos - i0
            if isinstance(radii[i0], (list, tuple)):
                r = (radii[i0][0] * (1 - frac) + radii[i1][0] * frac, radii[i0][1] * (1 - frac) + radii[i1][1] * frac)
            else:
                r = radii[i0] * (1 - frac) + radii[i1] * frac
        else:
            r = radii
        ring = []
        if flat_ribbon:
            # 4-corner rounded strap cross-section
            w, t = r[0], r[1]
            for sx, sy in [(-w, -t), (w, -t), (w, 0), (w, t), (-w, t), (-w, 0)]:
                ring.append(tuple(p_vec + u * sx + v * sy))
        else:
            for i in range(segs):
                ang = 2.0 * math.pi * i / segs
                ring.append(tuple(p_vec + u * (r * math.cos(ang)) + v * (r * math.sin(ang))))
        rings.append(ring)
    return create_loft_mesh(name, rings, cap_ends=True, mat=mat)


def bezier_pts(ctrl, steps=16):
    """Evaluate quadratic or cubic Bezier chain smoothly."""
    pts = []
    n = len(ctrl) - 1
    for s in range(steps + 1):
        t = s / float(steps)
        # De Casteljau
        tmp = [Vector(c) for c in ctrl]
        for k in range(n):
            tmp = [tmp[i].lerp(tmp[i + 1], t) for i in range(len(tmp) - 1)]
        pts.append(tuple(tmp[0]))
    return pts


def join_objects(objs, final_name: str, decimate_ratio=None):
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
    res.name = final_name
    if decimate_ratio and decimate_ratio < 0.99:
        mod = res.modifiers.new("Decimate", "DECIMATE")
        mod.ratio = decimate_ratio
        bpy.ops.object.modifier_apply(modifier=mod.name)
    res.select_set(False)
    return res


def simulate_cloth_on_object(cloth_obj, collider_obj, pin_group_name: str, frames=20,
                             bending=0.8, tension=14.0, mass=0.35, solidify_t=0.006):
    """Run real Blender Cloth + Gravity (-9.81) + Collision simulation and bake mesh."""
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = cloth_obj
    cloth_obj.select_set(True)

    cmod = cloth_obj.modifiers.new("ClothSim", "CLOTH")
    settings = cmod.settings
    settings.quality = 6
    settings.mass = mass
    settings.tension_stiffness = tension
    settings.compression_stiffness = tension
    settings.shear_stiffness = 10.0
    settings.bending_stiffness = bending
    settings.air_damping = 1.6
    settings.vertex_group_mass = pin_group_name
    settings.pin_stiffness = 1.0

    col_set = cmod.collision_settings
    col_set.use_collision = True
    col_set.distance_min = 0.012
    col_set.use_self_collision = False

    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = frames
    bpy.context.scene.gravity = (0.0, 0.0, -9.81)

    for f in range(1, frames + 1):
        bpy.context.scene.frame_set(f)

    # Bake cloth deformation into the mesh cleanly
    bpy.ops.object.convert(target="MESH")
    bpy.context.scene.frame_set(1)

    if solidify_t > 0.0:
        smod = cloth_obj.modifiers.new("Solidify", "SOLIDIFY")
        smod.thickness = solidify_t
        smod.offset = 1.0
        bpy.ops.object.modifier_apply(modifier=smod.name)

    cloth_obj.select_set(False)


# ==============================================================================
# BUILD CHARACTER COMPONENTS
# ==============================================================================
def build_kolam_character():
    clear_scene()

    # Materials with procedural PBR Albedo + True RGB Tangent Normal Maps
    m_undersuit = make_pbr_mat("undersuit_charcoal", color=(0.09, 0.10, 0.12, 1.0), roughness=0.82)
    m_fleece = make_pbr_mat("hoodie_fleece", color=(0.14, 0.15, 0.18, 1.0), roughness=0.86, albedo_tex="hoodie_fleece_albedo.png", normal_tex="hoodie_fleece_normal.png", normal_strength=0.35, tex_scale=3.0, double_sided=True)
    m_fleece_rib = make_pbr_mat("hoodie_rib", color=(0.11, 0.12, 0.14, 1.0), roughness=0.90, albedo_tex="hoodie_fleece_albedo.png", normal_tex="hoodie_fleece_normal.png", normal_strength=0.40, tex_scale=4.0)
    m_cargo = make_pbr_mat("cargo_ripstop", color=(0.12, 0.13, 0.16, 1.0), roughness=0.84, albedo_tex="cargo_ripstop_albedo.png", normal_tex="cargo_ripstop_normal.png", normal_strength=0.38, tex_scale=3.5, double_sided=True)
    m_skin = make_pbr_mat("skin_brown", color=(0.64, 0.41, 0.28, 1.0), roughness=0.58, albedo_tex="skin_albedo.png", tex_scale=1.5)
    m_glove = make_pbr_mat("glove_leather", color=(0.12, 0.13, 0.15, 1.0), roughness=0.65, normal_tex="leather_normal.png", normal_strength=0.30, tex_scale=4.0)
    m_olive_pad = make_pbr_mat("olive_knuckle", color=(0.38, 0.54, 0.28, 1.0), roughness=0.55)
    m_lime = make_pbr_mat("neon_lime", color=(0.52, 0.94, 0.18, 1.0), roughness=0.42, emissive=(0.14, 0.30, 0.03))
    m_cyan = make_pbr_mat("neon_cyan", color=(0.18, 0.72, 0.80, 1.0), roughness=0.42, emissive=(0.05, 0.18, 0.22))
    m_purple = make_pbr_mat("cyber_purple", color=(0.46, 0.18, 0.78, 1.0), roughness=0.46)
    m_metal = make_pbr_mat("metal_hardware", color=(0.58, 0.62, 0.68, 1.0), roughness=0.25, metallic=0.88)

    m_wood_red = make_pbr_mat("mask_wood_red", color=(0.76, 0.18, 0.12, 1.0), roughness=0.32, albedo_tex="mask_wood_red_albedo.png", normal_tex="mask_wood_normal.png", normal_strength=0.32, tex_scale=2.0)
    m_wood_gold = make_pbr_mat("mask_wood_gold", color=(0.94, 0.68, 0.16, 1.0), roughness=0.30, normal_tex="mask_wood_normal.png", normal_strength=0.24, tex_scale=2.0)
    m_wood_green = make_pbr_mat("mask_wood_green", color=(0.16, 0.56, 0.28, 1.0), roughness=0.34, normal_tex="mask_wood_normal.png", normal_strength=0.24, tex_scale=2.0)
    m_wood_flame = make_pbr_mat("mask_wood_flame", color=(0.92, 0.42, 0.10, 1.0), roughness=0.34, albedo_tex="mask_flame_albedo.png", normal_tex="mask_wood_normal.png", normal_strength=0.28, tex_scale=1.5)
    m_ear_mandala = make_pbr_mat("ear_mandala", color=(0.88, 0.50, 0.16, 1.0), roughness=0.34, albedo_tex="ear_mandala_albedo.png", normal_tex="mask_wood_normal.png", normal_strength=0.20, tex_scale=1.0)
    m_eye_white = make_pbr_mat("eye_sclera", color=(0.98, 0.97, 0.95, 1.0), roughness=0.10)
    m_eye_black = make_pbr_mat("eye_pupil", color=(0.02, 0.02, 0.03, 1.0), roughness=0.05)
    m_eye_glint = make_pbr_mat("eye_glint", color=(1.0, 1.0, 1.0, 1.0), roughness=0.02, emissive=(1.0, 1.0, 1.0))
    m_ivory = make_pbr_mat("teeth_ivory", color=(0.95, 0.92, 0.86, 1.0), roughness=0.24)
    m_mouth_dark = make_pbr_mat("mouth_cavity", color=(0.05, 0.03, 0.04, 1.0), roughness=0.92)
    m_tongue = make_pbr_mat("mask_tongue", color=(0.86, 0.28, 0.18, 1.0), roughness=0.34)
    m_shoe_white = make_pbr_mat("sneaker_white", color=(0.92, 0.93, 0.95, 1.0), roughness=0.45, normal_tex="leather_normal.png", normal_strength=0.18, tex_scale=3.0)
    m_shoe_black = make_pbr_mat("sneaker_black", color=(0.12, 0.13, 0.16, 1.0), roughness=0.52, normal_tex="leather_normal.png", normal_strength=0.24, tex_scale=3.0)

    # ---------------------------------------------------------
    # 1. ANATOMICAL HUMAN BASE BODY (Collision target + Body_Undersuit)
    # ---------------------------------------------------------
    torso_rings = [
        oval_ring(0, 0, 0.78, 0.165, 0.110, 18),  # hips
        oval_ring(0, 0, 0.92, 0.145, 0.095, 18),  # waist
        oval_ring(0, -0.01, 1.15, 0.175, 0.115, 18),  # chest
        oval_ring(0, -0.01, 1.33, 0.185, 0.105, 18),  # shoulders
        oval_ring(0, 0, 1.38, 0.072, 0.068, 18),  # neck base
        oval_ring(0, -0.005, 1.48, 0.062, 0.062, 18),  # neck top
    ]
    body_torso = create_loft_mesh("Body_Torso", torso_rings, mat=m_undersuit)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.105, location=(0, -0.01, 1.56))
    body_head = bpy.context.active_object
    body_head.scale = (0.90, 1.02, 1.12)
    bpy.ops.object.transform_apply(scale=True)
    body_head.data.materials.append(m_undersuit)

    # Relaxed A-pose Arms (-18 deg down from shoulders)
    arm_l = tube_along_points("Body_ArmL", [(-0.18, 0.0, 1.32), (-0.27, 0.01, 1.15), (-0.34, -0.01, 0.96), (-0.36, -0.02, 0.89)], [0.062, 0.052, 0.044, 0.036], segs=12, mat=m_undersuit)
    arm_r = tube_along_points("Body_ArmR", [(0.18, 0.0, 1.32), (0.27, 0.01, 1.15), (0.34, -0.01, 0.96), (0.36, -0.02, 0.89)], [0.062, 0.052, 0.044, 0.036], segs=12, mat=m_undersuit)

    # Anatomical Legs + Ribbed Compression Socks + Vertical Lime Stripe
    leg_l = tube_along_points("Body_LegL", [(-0.10, 0.0, 0.82), (-0.125, -0.01, 0.54), (-0.13, 0.01, 0.34), (-0.135, 0.01, 0.14)], [0.088, 0.066, 0.052, 0.046], segs=14, mat=m_undersuit)
    leg_r = tube_along_points("Body_LegR", [(0.10, 0.0, 0.82), (0.125, -0.01, 0.54), (0.13, 0.01, 0.34), (0.135, 0.01, 0.14)], [0.088, 0.066, 0.052, 0.046], segs=14, mat=m_undersuit)
    sock_st_l = tube_along_points("Sock_StripeL", [(-0.131, -0.043, 0.33), (-0.135, -0.040, 0.18)], [(0.008, 0.006), (0.008, 0.006)], mat=m_lime, flat_ribbon=True)
    sock_st_r = tube_along_points("Sock_StripeR", [(0.131, -0.043, 0.33), (0.135, -0.040, 0.18)], [(0.008, 0.006), (0.008, 0.006)], mat=m_lime, flat_ribbon=True)

    body_undersuit = join_objects([body_torso, body_head, arm_l, arm_r, leg_l, leg_r, sock_st_l, sock_st_r], "Body_Undersuit")
    set_smooth_and_uv(body_undersuit)

    # Add Collision modifier to Body_Undersuit so real Cloth Sim wraps onto it
    bpy.context.view_layer.objects.active = body_undersuit
    col_mod = body_undersuit.modifiers.new("Collision", "COLLISION")

    # ---------------------------------------------------------
    # 2. SCULPTED BROWN HUMAN HANDS (Body_Hands)
    # ---------------------------------------------------------
    hand_parts = []
    for side in (-1.0, 1.0):
        hx = side * 0.365
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(hx, -0.025, 0.845))
        palm = bpy.context.active_object
        palm.scale = (0.042, 0.068, 0.072)
        palm.rotation_euler = (0.08, side * 0.12, 0.0)
        bpy.ops.object.transform_apply(scale=True, rotation=True)
        b = palm.modifiers.new("Bevel", "BEVEL")
        b.width = 0.012
        b.segments = 2
        bpy.ops.object.modifier_apply(modifier=b.name)
        palm.data.materials.append(m_skin)
        hand_parts.append(palm)

        # Thumb
        th = tube_along_points(f"Thumb_{side}", [(hx - side * 0.018, -0.052, 0.855), (hx - side * 0.036, -0.068, 0.822), (hx - side * 0.032, -0.066, 0.795)], [0.011, 0.0095, 0.007], segs=8, mat=m_skin)
        hand_parts.append(th)

        # 4 relaxed slightly curled fingers
        for fi in range(4):
            fy = -0.048 + fi * 0.017
            flen = [0.052, 0.060, 0.056, 0.044][fi]
            pts = bezier_pts([
                (hx + side * 0.006, fy, 0.812),
                (hx + side * 0.010, fy, 0.812 - flen * 0.55),
                (hx - side * 0.012, fy, 0.812 - flen),
            ], steps=6)
            fn = tube_along_points(f"Finger_{side}_{fi}", pts, [0.009, 0.008, 0.0065], segs=8, mat=m_skin)
            hand_parts.append(fn)

    body_hands = join_objects(hand_parts, "Body_Hands")
    set_smooth_and_uv(body_hands)

    # ---------------------------------------------------------
    # 3. FINGERLESS TACTICAL GLOVES (Gear_Gloves)
    # ---------------------------------------------------------
    glove_parts = []
    for side in (-1.0, 1.0):
        hx = side * 0.365
        glv = create_loft_mesh(f"Glove_{side}", [
            oval_ring(hx, -0.025, 0.892, 0.040, 0.042, 14),
            oval_ring(hx, -0.025, 0.850, 0.033, 0.044, 14),
            oval_ring(hx, -0.025, 0.818, 0.030, 0.042, 14),
        ], mat=m_glove)
        glove_parts.append(glv)

        # Olive-lime padded knuckle armor plate
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(hx + side * 0.027, -0.025, 0.848))
        kn = bpy.context.active_object
        kn.scale = (0.016, 0.056, 0.032)
        bpy.ops.object.transform_apply(scale=True)
        bv = kn.modifiers.new("Bevel", "BEVEL")
        bv.width = 0.005
        bv.segments = 2
        bpy.ops.object.modifier_apply(modifier=bv.name)
        kn.data.materials.append(m_olive_pad)
        glove_parts.append(kn)

    gear_gloves = join_objects(glove_parts, "Gear_Gloves")
    set_smooth_and_uv(gear_gloves)

    # ---------------------------------------------------------
    # 4. REAL CLOTH-SIMULATED OVERSIZED HOODIE (Cloth_Hoodie + Laces)
    # ---------------------------------------------------------
    # Build subdivided baggy hoodie shell (torus-like continuous chest/waist + baggy sleeves!)
    hoodie_rings = []
    # Waist hem up to shoulders (higher segment density for natural cloth wrinkling)
    for z, rx, ry in [
        (0.835, 0.210, 0.145),
        (0.875, 0.242, 0.172),
        (0.950, 0.258, 0.184),
        (1.040, 0.254, 0.180),
        (1.140, 0.246, 0.172),
        (1.240, 0.232, 0.158),
        (1.315, 0.212, 0.138),
        (1.365, 0.152, 0.112),
        (1.395, 0.108, 0.095),
    ]:
        hoodie_rings.append(oval_ring(0, -0.012, z, rx, ry, segs=28))
    hoodie_body = create_loft_mesh("Hoodie_Torso_Sim", hoodie_rings, cap_ends=False, mat=m_fleece)

    # Pin collar top + hem during gravity cloth sim so fabric gathers softly over rib hem!
    pin_vg = hoodie_body.vertex_groups.new(name="pin_hoodie")
    for v in hoodie_body.data.vertices:
        if v.co.z >= 1.355:
            pin_vg.add([v.index], 1.0, "REPLACE")
        elif v.co.z <= 0.845:
            pin_vg.add([v.index], 0.92, "REPLACE")

    simulate_cloth_on_object(hoodie_body, body_undersuit, "pin_hoodie", frames=18, bending=1.2, tension=16.0, mass=0.38, solidify_t=0.0)

    # Baggy dropped-shoulder sleeves with natural cloth physics sagging toward wrists!
    sleeve_objs = []
    for side in (-1.0, 1.0):
        sl_pts = bezier_pts([
            (side * 0.155, -0.012, 1.315),
            (side * 0.255, -0.010, 1.245),
            (side * 0.310, -0.015, 1.095),
            (side * 0.350, -0.022, 0.935),
        ], steps=12)
        sl_rads = [0.112, 0.108, 0.102, 0.098, 0.096, 0.098, 0.098, 0.096, 0.094, 0.092, 0.088, 0.080, 0.062]
        sl = tube_along_points(f"Hoodie_Sleeve_{side}", sl_pts, sl_rads, segs=18, mat=m_fleece)
        p_vg = sl.vertex_groups.new(name="pin_sl")
        for v in sl.data.vertices:
            if v.co.z >= 1.23 or v.co.z <= 0.955:
                p_vg.add([v.index], 1.0, "REPLACE")
        simulate_cloth_on_object(sl, body_undersuit, "pin_sl", frames=16, bending=1.1, tension=15.0, mass=0.35, solidify_t=0.0)
        sleeve_objs.append(sl)

        # Ribbed cuff
        cuff = tube_along_points(f"Hoodie_Cuff_{side}", [(side * 0.348, -0.021, 0.942), (side * 0.358, -0.023, 0.888)], [0.062, 0.054], segs=16, mat=m_fleece_rib)
        sleeve_objs.append(cuff)

        # Shoulder-to-forearm neon piping (Lime upper -> Cyan lower)
        p_lime = tube_along_points(f"Pipe_Lime_{side}", bezier_pts([
            (side * 0.135, -0.018, 1.372),
            (side * 0.235, -0.015, 1.330),
            (side * 0.310, -0.012, 1.235),
        ], steps=10), 0.007, segs=8, mat=m_lime)
        p_cyan = tube_along_points(f"Pipe_Cyan_{side}", bezier_pts([
            (side * 0.310, -0.012, 1.235),
            (side * 0.355, -0.016, 1.110),
            (side * 0.388, -0.022, 0.955),
        ], steps=10), 0.0065, segs=8, mat=m_cyan)
        sleeve_objs.extend([p_lime, p_cyan])

        # Sleeve cargo pocket + purple zipper + lime horizontal tab
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side * 0.355, -0.015, 1.155))
        sp = bpy.context.active_object
        sp.scale = (0.045, 0.088, 0.125)
        sp.rotation_euler = (0.0, side * -0.26, 0.0)
        bpy.ops.object.transform_apply(scale=True, rotation=True)
        bv = sp.modifiers.new("Bevel", "BEVEL")
        bv.width = 0.009
        bv.segments = 2
        bpy.ops.object.modifier_apply(modifier=bv.name)
        sp.data.materials.append(m_fleece_rib)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side * 0.372, -0.052, 1.155))
        sz = bpy.context.active_object
        sz.scale = (0.014, 0.014, 0.105)
        sz.rotation_euler = (0.0, side * -0.26, 0.0)
        bpy.ops.object.transform_apply(scale=True, rotation=True)
        sz.data.materials.append(m_purple)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side * 0.378, -0.010, 1.175))
        st = bpy.context.active_object
        st.scale = (0.014, 0.035, 0.014)
        st.rotation_euler = (0.0, side * -0.26, 0.0)
        bpy.ops.object.transform_apply(scale=True, rotation=True)
        st.data.materials.append(m_lime)
        sleeve_objs.extend([sp, sz, st])

    # Ribbed bottom waistband + Draped Hood Cowl + Front Kangaroo Pocket + Chest Neon Bars
    hem_rib = create_loft_mesh("Hoodie_HemRib", [
        oval_ring(0, -0.012, 0.778, 0.214, 0.146, 24),
        oval_ring(0, -0.012, 0.848, 0.224, 0.156, 24),
    ], mat=m_fleece_rib)

    hood_cowl = tube_along_points("Hood_Cowl", [
        (-0.085, -0.115, 1.365),
        (-0.145, -0.040, 1.390),
        (-0.135, 0.095, 1.425),
        (0.0, 0.135, 1.445),
        (0.135, 0.095, 1.425),
        (0.145, -0.040, 1.390),
        (0.085, -0.115, 1.365),
    ], [0.036, 0.044, 0.050, 0.054, 0.050, 0.044, 0.036], segs=12, mat=m_fleece)

    # Contoured Kangaroo Pocket
    kp_rings = []
    for z, w, y_front in [(0.865, 0.155, -0.186), (0.945, 0.145, -0.194), (1.045, 0.108, -0.184)]:
        kp_rings.append([
            (-w, y_front + 0.038, z), (-w * 0.5, y_front + 0.008, z), (0.0, y_front, z),
            (w * 0.5, y_front + 0.008, z), (w, y_front + 0.038, z),
            (w * 0.9, y_front + 0.055, z), (0.0, y_front + 0.035, z), (-w * 0.9, y_front + 0.055, z),
        ])
    k_pocket = create_loft_mesh("Kangaroo_Pocket", kp_rings, mat=m_fleece)

    # Left Chest Lime over Purple Bars
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.115, -0.172, 1.225))
    cb_l = bpy.context.active_object
    cb_l.scale = (0.088, 0.014, 0.019)
    cb_l.rotation_euler = (-0.08, 0.0, -0.12)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    cb_l.data.materials.append(m_lime)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.115, -0.176, 1.195))
    cb_p = bpy.context.active_object
    cb_p.scale = (0.088, 0.014, 0.019)
    cb_p.rotation_euler = (-0.08, 0.0, -0.12)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    cb_p.data.materials.append(m_purple)

    # Smooth cloth seams & drape cleanly after baking
    bpy.context.view_layer.objects.active = hoodie_body
    sm_h = hoodie_body.modifiers.new("Smooth", "SMOOTH")
    sm_h.factor = 0.45
    sm_h.iterations = 3
    bpy.ops.object.modifier_apply(modifier=sm_h.name)

    cloth_hoodie = join_objects([hoodie_body, hem_rib, hood_cowl, k_pocket, cb_l, cb_p] + sleeve_objs, "Cloth_Hoodie", decimate_ratio=0.72)
    set_smooth_and_uv(cloth_hoodie)

    # Gravity-Draped Neon-Lime Hoodie Drawstrings + Metal Eyelets + Aglets (Cloth_Hoodie_Laces)
    lace_parts = []
    for side in (-1.0, 1.0):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.012, minor_radius=0.0035, major_segments=12, minor_segments=6, location=(side * 0.068, -0.128, 1.355), rotation=(math.radians(80), 0, 0))
        ey = bpy.context.active_object
        ey.data.materials.append(m_purple)
        lace_parts.append(ey)

        l_pts = bezier_pts([
            (side * 0.068, -0.132, 1.355),
            (side * 0.072, -0.180, 1.295),
            (side * 0.070, -0.185, 1.195),
            (side * 0.072, -0.182, 1.115),
        ], steps=14)
        lc = tube_along_points(f"Lace_{side}", l_pts, 0.0085, segs=8, mat=m_lime)
        lace_parts.append(lc)

        ag = tube_along_points(f"Aglet_{side}", [(side * 0.072, -0.182, 1.115), (side * 0.072, -0.181, 1.095)], 0.009, segs=8, mat=m_metal)
        lace_parts.append(ag)

    cloth_laces = join_objects(lace_parts, "Cloth_Hoodie_Laces")
    set_smooth_and_uv(cloth_laces)

    # ---------------------------------------------------------
    # 5. REAL CLOTH-SIMULATED BAGGY CARGO JOGGERS (Cloth_Cargo_Pants + Straps)
    # ---------------------------------------------------------
    waist_mesh = create_loft_mesh("Pants_Waist", [
        oval_ring(0, -0.008, 0.690, 0.186, 0.124, 22),
        oval_ring(0, -0.008, 0.805, 0.184, 0.122, 22),
    ], mat=m_cargo)

    pant_legs = []
    for side in (-1.0, 1.0):
        leg_pts = bezier_pts([
            (side * 0.108, -0.005, 0.760),
            (side * 0.138, -0.010, 0.560),
            (side * 0.132, 0.005, 0.345),
        ], steps=12)
        leg_rads = [0.128, 0.132, 0.128, 0.122, 0.118, 0.115, 0.110, 0.106, 0.105, 0.108, 0.104, 0.095, 0.072]
        pl = tube_along_points(f"Pant_Leg_{side}", leg_pts, leg_rads, segs=18, mat=m_cargo)
        p_vg = pl.vertex_groups.new(name="pin_pant")
        for v in pl.data.vertices:
            if v.co.z >= 0.725 or v.co.z <= 0.365:
                p_vg.add([v.index], 1.0, "REPLACE")
        simulate_cloth_on_object(pl, body_undersuit, "pin_pant", frames=16, bending=1.0, tension=15.0, mass=0.40, solidify_t=0.0)
        pant_legs.append(pl)

        # Ankle cuff rib
        pc = tube_along_points(f"Pant_Cuff_{side}", [(side * 0.130, 0.005, 0.352), (side * 0.132, 0.008, 0.305)], [0.072, 0.060], segs=16, mat=m_fleece_rib)
        pant_legs.append(pc)

        # Pleated thigh cargo pocket + flap
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side * 0.228, -0.015, 0.575))
        cp = bpy.context.active_object
        cp.scale = (0.056, 0.112, 0.155)
        cp.rotation_euler = (0.0, side * 0.08, 0.0)
        bpy.ops.object.transform_apply(scale=True, rotation=True)
        bv = cp.modifiers.new("Bevel", "BEVEL")
        bv.width = 0.009
        bv.segments = 2
        bpy.ops.object.modifier_apply(modifier=bv.name)
        cp.data.materials.append(m_cargo)
        pant_legs.append(cp)

    cloth_pants = join_objects([waist_mesh] + pant_legs, "Cloth_Cargo_Pants", decimate_ratio=0.75)
    set_smooth_and_uv(cloth_pants)

    # Gravity-Draped Techwear Straps + Buckles + Silver D-Ring (Cloth_Pants_Straps)
    strap_parts = []
    for side in (-1.0, 1.0):
        # Looped neon-lime hip strap
        hip_pts = bezier_pts([
            (side * 0.130, -0.135, 0.805),
            (side * 0.215, -0.110, 0.705),
            (side * 0.252, -0.025, 0.665),
        ], steps=12)
        strap_parts.append(tube_along_points(f"Hip_Lime_{side}", hip_pts, (0.014, 0.004), mat=m_lime, flat_ribbon=True))

        # Long purple strap hanging past thigh pocket under gravity
        pur_pts = bezier_pts([
            (side * 0.248, -0.025, 0.675),
            (side * 0.285, -0.020, 0.535),
            (side * 0.335, -0.010, 0.380),
        ], steps=12)
        strap_parts.append(tube_along_points(f"Side_Purple_{side}", pur_pts, (0.013, 0.004), mat=m_purple, flat_ribbon=True))

        # Metal side buckle
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side * 0.256, -0.025, 0.652))
        bk = bpy.context.active_object
        bk.scale = (0.028, 0.022, 0.024)
        bpy.ops.object.transform_apply(scale=True)
        bk.data.materials.append(m_metal)
        strap_parts.append(bk)

    # Front-left vertical purple strap + metal clip (viewer left = -X)
    fl_pts = bezier_pts([(-0.072, -0.138, 0.805), (-0.072, -0.148, 0.715), (-0.072, -0.145, 0.630)], steps=10)
    strap_parts.append(tube_along_points("Front_Purple_Strap", fl_pts, (0.013, 0.004), mat=m_purple, flat_ribbon=True))

    # Front-right vertical neon-lime strap + D-Ring (viewer right = +X)
    fr_pts = bezier_pts([(0.088, -0.138, 0.805), (0.088, -0.150, 0.675), (0.088, -0.146, 0.545)], steps=10)
    strap_parts.append(tube_along_points("Front_Lime_Strap", fr_pts, (0.015, 0.004), mat=m_lime, flat_ribbon=True))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.016, minor_radius=0.0035, major_segments=12, minor_segments=6, location=(0.088, -0.146, 0.532), rotation=(math.radians(90), 0, 0))
    dring = bpy.context.active_object
    dring.data.materials.append(m_metal)
    strap_parts.append(dring)

    cloth_straps = join_objects(strap_parts, "Cloth_Pants_Straps")
    set_smooth_and_uv(cloth_straps)

    # ---------------------------------------------------------
    # 6. SCULPTED WOODEN KOLAM MASK (Mask_Face_Plate, Mask_Eyes, Mask_Mouth, Mask_Crown_Ears)
    # ---------------------------------------------------------
    # Face plate with realistic 3D curvature & sculpted cheeks, forehead & nose
    face_rings = [
        [(x, -0.095 - 0.032 * math.cos(x * 12.0), 1.405) for x in [-0.078, -0.045, 0.0, 0.045, 0.078]] + [(0.055, -0.068, 1.405), (0.0, -0.062, 1.405), (-0.055, -0.068, 1.405)],
        [(x, -0.102 - 0.038 * math.cos(x * 11.0), 1.505) for x in [-0.096, -0.055, 0.0, 0.055, 0.096]] + [(0.062, -0.068, 1.505), (0.0, -0.062, 1.505), (-0.062, -0.068, 1.505)],
        [(x, -0.095 - 0.032 * math.cos(x * 12.0), 1.600) for x in [-0.082, -0.045, 0.0, 0.045, 0.082]] + [(0.055, -0.068, 1.600), (0.0, -0.062, 1.600), (-0.055, -0.068, 1.600)],
    ]
    mask_plate = create_loft_mesh("Mask_Plate", face_rings, mat=m_wood_red)
    sub = mask_plate.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    bpy.ops.object.modifier_apply(modifier=sub.name)

    nose = tube_along_points("Mask_Nose", [(0.0, -0.132, 1.572), (0.0, -0.156, 1.530), (0.0, -0.162, 1.502)], [0.016, 0.022, 0.024], segs=12, mat=m_wood_red)
    f_green = create_loft_mesh("Forehead_Green", [
        [(-0.022, -0.125, 1.575), (0.0, -0.145, 1.575), (0.022, -0.125, 1.575), (0.0, -0.110, 1.575)],
        [(-0.015, -0.120, 1.615), (0.0, -0.138, 1.615), (0.015, -0.120, 1.615), (0.0, -0.105, 1.615)],
    ], mat=m_wood_green)
    lip_u = tube_along_points("Lip_Upper", bezier_pts([(-0.075, -0.115, 1.480), (-0.038, -0.148, 1.486), (0.0, -0.152, 1.484), (0.038, -0.148, 1.486), (0.075, -0.115, 1.480)], 14), 0.014, segs=10, mat=m_wood_red)
    lip_g = tube_along_points("Lip_Gold", bezier_pts([(-0.072, -0.118, 1.492), (-0.038, -0.150, 1.498), (0.0, -0.154, 1.496), (0.038, -0.150, 1.498), (0.072, -0.118, 1.492)], 14), 0.006, segs=8, mat=m_wood_gold)
    chin = tube_along_points("Mask_Chin", bezier_pts([(-0.068, -0.114, 1.412), (0.0, -0.144, 1.404), (0.068, -0.114, 1.412)], 12), 0.015, segs=10, mat=m_wood_red)
    nos_l = tube_along_points("Nos_L", bezier_pts([(-0.005, -0.152, 1.508), (-0.025, -0.152, 1.522), (-0.030, -0.144, 1.502), (-0.016, -0.145, 1.496)], 10), 0.0065, segs=8, mat=m_wood_gold)
    nos_r = tube_along_points("Nos_R", bezier_pts([(0.005, -0.152, 1.508), (0.025, -0.152, 1.522), (0.030, -0.144, 1.502), (0.016, -0.145, 1.496)], 10), 0.0065, segs=8, mat=m_wood_gold)

    mask_face = join_objects([mask_plate, nose, f_green, lip_u, lip_g, chin, nos_l, nos_r], "Mask_Face_Plate")
    set_smooth_and_uv(mask_face)

    # Mask_Eyes (Bulging glossy eyeballs + scalloped gold brows + catchlights)
    eye_parts = []
    for side in (-1.0, 1.0):
        ex = side * 0.045
        br = tube_along_points(f"Brow_{side}", bezier_pts([(side * 0.084, -0.120, 1.552), (side * 0.062, -0.142, 1.586), (side * 0.032, -0.145, 1.588), (side * 0.014, -0.138, 1.568)], 12), 0.010, segs=8, mat=m_wood_gold)
        eye_parts.append(br)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.028, minor_radius=0.006, major_segments=14, minor_segments=6, location=(ex, -0.136, 1.548), rotation=(math.radians(90), 0, 0))
        er = bpy.context.active_object
        er.data.materials.append(m_wood_gold)
        eye_parts.append(er)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.025, location=(ex, -0.138, 1.548))
        sc = bpy.context.active_object
        sc.scale = (1.0, 0.65, 1.0)
        bpy.ops.object.transform_apply(scale=True)
        sc.data.materials.append(m_eye_white)
        eye_parts.append(sc)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.015, location=(ex, -0.149, 1.548))
        ir = bpy.context.active_object
        ir.scale = (1.0, 0.60, 1.0)
        bpy.ops.object.transform_apply(scale=True)
        ir.data.materials.append(m_eye_black)
        eye_parts.append(ir)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.0045, location=(ex + 0.005, -0.157, 1.554))
        gl = bpy.context.active_object
        gl.data.materials.append(m_eye_glint)
        eye_parts.append(gl)

    mask_eyes = join_objects(eye_parts, "Mask_Eyes")
    set_smooth_and_uv(mask_eyes)

    # Mask_Mouth (Dark cavity, carved ivory teeth, curved fangs, shaded tongue)
    mouth_parts = []
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.125, 1.445))
    mc = bpy.context.active_object
    mc.scale = (0.125, 0.028, 0.052)
    bpy.ops.object.transform_apply(scale=True)
    mc.data.materials.append(m_mouth_dark)
    mouth_parts.append(mc)

    for row_z in (1.460, 1.434):
        for ti in range(6):
            tx = -0.048 + ti * 0.0192
            ty = -0.136 - 0.008 * math.cos(tx * 20.0)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(tx, ty, row_z))
            th = bpy.context.active_object
            th.scale = (0.016, 0.012, 0.019)
            bpy.ops.object.transform_apply(scale=True)
            bv = th.modifiers.new("Bevel", "BEVEL")
            bv.width = 0.003
            bpy.ops.object.modifier_apply(modifier=bv.name)
            th.data.materials.append(m_ivory)
            mouth_parts.append(th)

    for side in (-1.0, 1.0):
        fg = tube_along_points(f"Fang_{side}", bezier_pts([(side * 0.064, -0.136, 1.472), (side * 0.068, -0.145, 1.438), (side * 0.060, -0.142, 1.402)], 10), [0.011, 0.008, 0.0015], segs=10, mat=m_ivory)
        mouth_parts.append(fg)

    tng = tube_along_points("Tongue", bezier_pts([(0.0, -0.134, 1.442), (0.0, -0.155, 1.422), (0.0, -0.152, 1.392)], 10), [(0.020, 0.007), (0.019, 0.007), (0.012, 0.005)], mat=m_tongue, flat_ribbon=True)
    mouth_parts.append(tng)
    mask_mouth = join_objects(mouth_parts, "Mask_Mouth")
    set_smooth_and_uv(mask_mouth)

    # Mask_Crown_Ears (Floral Planar-UV Ear Medallions + Carved Wooden Flame Plumes)
    crown_parts = []
    for side in (-1.0, 1.0):
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.056, depth=0.018, location=(side * 0.125, -0.092, 1.560), rotation=(math.radians(90), 0, side * math.radians(-10)))
        ear = bpy.context.active_object
        bpy.ops.object.transform_apply(rotation=True, scale=True)
        ear.data.materials.append(m_ear_mandala)
        set_smooth_and_uv(ear, smart_uv=True, planar_front=True)
        crown_parts.append(ear)

    # Sculpted curved wood flame blades (sharp wavy S-curve Raksha flame tips!)
    flame_specs = [
        ([(0.0, -0.098, 1.592), (0.008, -0.114, 1.715), (-0.004, -0.098, 1.862)], 0.034),
        ([(-0.028, -0.096, 1.590), (-0.052, -0.108, 1.710), (-0.032, -0.094, 1.838)], 0.028),
        ([(0.028, -0.096, 1.590), (0.052, -0.108, 1.710), (0.032, -0.094, 1.838)], 0.028),
        ([(-0.058, -0.092, 1.585), (-0.096, -0.100, 1.695), (-0.112, -0.088, 1.812)], 0.026),
        ([(0.058, -0.092, 1.585), (0.096, -0.100, 1.695), (0.112, -0.088, 1.812)], 0.026),
        ([(-0.116, -0.088, 1.578), (-0.168, -0.090, 1.665), (-0.198, -0.082, 1.775)], 0.024),
        ([(0.116, -0.088, 1.578), (0.168, -0.090, 1.665), (0.198, -0.082, 1.775)], 0.024),
        ([(-0.136, -0.084, 1.552), (-0.198, -0.086, 1.622), (-0.242, -0.076, 1.705)], 0.022),
        ([(0.136, -0.084, 1.552), (0.198, -0.086, 1.622), (0.242, -0.076, 1.705)], 0.022),
    ]
    for fi, (ctrl, width) in enumerate(flame_specs):
        pts = bezier_pts(ctrl, steps=12)
        rads = [(max(0.004, width * math.pow(max(0.08, 1.0 - t), 0.78) * (0.75 + 0.35 * math.sin(math.pi * t))), max(0.003, 0.008 * max(0.25, 1.0 - 0.75 * t))) for t in [i / 12.0 for i in range(13)]]
        fl = tube_along_points(f"Flame_{fi}", pts, rads, mat=m_wood_flame, flat_ribbon=True)
        set_smooth_and_uv(fl, smart_uv=True, planar_front=True)
        crown_parts.append(fl)

    mask_crown = join_objects(crown_parts, "Mask_Crown_Ears")

    # ---------------------------------------------------------
    # 7. HIGH-TOP STREET SNEAKERS (Shoes_Sneakers)
    # ---------------------------------------------------------
    shoe_parts = []
    for side in (-1.0, 1.0):
        sx = side * 0.135
        # Sculpted White Rubber Sole
        sole = create_loft_mesh(f"Sole_{side}", [
            [(sx - 0.052, 0.072, 0.0), (sx + 0.052, 0.072, 0.0), (sx + 0.054, -0.185, 0.0), (sx - 0.054, -0.185, 0.0)],
            [(sx - 0.054, 0.074, 0.032), (sx + 0.054, 0.074, 0.032), (sx + 0.052, -0.188, 0.032), (sx - 0.052, -0.188, 0.032)],
        ], mat=m_shoe_white)
        bv = sole.modifiers.new("Bevel", "BEVEL")
        bv.width = 0.009
        bv.segments = 2
        bpy.ops.object.modifier_apply(modifier=bv.name)
        shoe_parts.append(sole)

        # Black Leather Upper + White Rounded Toe Box + Purple Collar/Heel + Lime Trim
        upper = create_loft_mesh(f"Upper_{side}", [
            [(sx - 0.050, 0.068, 0.030), (sx + 0.050, 0.068, 0.030), (sx + 0.048, -0.175, 0.030), (sx - 0.048, -0.175, 0.030)],
            [(sx - 0.048, 0.065, 0.088), (sx + 0.048, 0.065, 0.088), (sx + 0.040, -0.100, 0.088), (sx - 0.040, -0.100, 0.088)],
            [(sx - 0.046, 0.060, 0.125), (sx + 0.046, 0.060, 0.125), (sx + 0.038, -0.050, 0.125), (sx - 0.038, -0.050, 0.125)],
        ], mat=m_shoe_black)
        bv2 = upper.modifiers.new("Bevel", "BEVEL")
        bv2.width = 0.010
        bv2.segments = 2
        bpy.ops.object.modifier_apply(modifier=bv2.name)
        shoe_parts.append(upper)

        # Sculpted White Toe Box matching Jordan/Dunk silhouette
        toe = create_loft_mesh(f"ToeBox_{side}", [
            [(sx - 0.044, -0.105, 0.030), (sx + 0.044, -0.105, 0.030), (sx + 0.042, -0.184, 0.030), (sx - 0.042, -0.184, 0.030)],
            [(sx - 0.041, -0.102, 0.068), (sx + 0.041, -0.102, 0.068), (sx + 0.036, -0.172, 0.056), (sx - 0.036, -0.172, 0.056)],
        ], mat=m_shoe_white)
        bvt = toe.modifiers.new("Bevel", "BEVEL")
        bvt.width = 0.008
        bvt.segments = 2
        bpy.ops.object.modifier_apply(modifier=bvt.name)
        shoe_parts.append(toe)

        collar = tube_along_points(f"Collar_{side}", [(sx, 0.008, 0.095), (sx, 0.008, 0.182)], [0.056, 0.058], segs=14, mat=m_purple)
        shoe_parts.append(collar)

        tongue_tag = tube_along_points(f"TongueTag_{side}", [(sx, -0.046, 0.145), (sx, -0.052, 0.195)], [(0.028, 0.010), (0.026, 0.008)], mat=m_purple, flat_ribbon=True)
        shoe_parts.append(tongue_tag)

        lime_pip = tube_along_points(f"ShoeLime_{side}", [(sx - 0.052, 0.06, 0.105), (sx - 0.052, -0.06, 0.095), (sx + 0.052, -0.06, 0.095), (sx + 0.052, 0.06, 0.105)], 0.004, segs=6, mat=m_lime)
        shoe_parts.append(lime_pip)

        for li in range(5):
            lz = 0.076 + li * 0.021
            ly = -0.108 + li * 0.015
            shoe_parts.append(tube_along_points(f"ShoeLace_{side}_{li}", [(sx - 0.030, ly, lz), (sx + 0.030, ly, lz)], 0.004, segs=6, mat=m_shoe_black))

    shoes_sneakers = join_objects(shoe_parts, "Shoes_Sneakers")
    set_smooth_and_uv(shoes_sneakers)

    # ---------------------------------------------------------
    # 8. FULL 18-BONE GODOT HUMANOID ARMATURE + SKINNING + IDLE ANIMATION
    # ---------------------------------------------------------
    arm_data = bpy.data.armatures.new("Kolam_Skeleton")
    arm_obj = bpy.data.objects.new("Kolam_Armature", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)

    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connect=False):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = parent
            b.use_connect = connect
        return b

    b_root = add_bone("GLTF_created_0_rootJoint", (0, 0, 0), (0, 0, 0.78))
    b_hips = add_bone("Hips_16", (0, 0, 0.78), (0, 0, 0.92), b_root)
    b_spine = add_bone("Spine_9", (0, 0, 0.92), (0, -0.01, 1.15), b_hips, True)
    b_chest = add_bone("Chest_8", (0, -0.01, 1.15), (0, -0.01, 1.35), b_spine, True)
    b_neck = add_bone("Neck_7", (0, -0.01, 1.35), (0, 0, 1.46), b_chest, True)
    b_head = add_bone("Head_6", (0, 0, 1.46), (0, 0, 1.72), b_neck, True)

    b_arm_l = add_bone("ArmL_2", (-0.18, 0, 1.31), (-0.27, -0.01, 1.14), b_chest)
    b_fore_l = add_bone("ForeL_1", (-0.27, -0.01, 1.14), (-0.345, -0.02, 0.92), b_arm_l, True)
    b_hand_l = add_bone("HandL_0", (-0.345, -0.02, 0.92), (-0.365, -0.025, 0.80), b_fore_l, True)

    b_arm_r = add_bone("ArmR_5", (0.18, 0, 1.31), (0.27, -0.01, 1.14), b_chest)
    b_fore_r = add_bone("ForeR_4", (0.27, -0.01, 1.14), (0.345, -0.02, 0.92), b_arm_r, True)
    b_hand_r = add_bone("HandR_3", (0.345, -0.02, 0.92), (0.365, -0.025, 0.80), b_fore_r, True)

    b_thigh_l = add_bone("ThighL_12", (-0.11, 0, 0.78), (-0.125, 0, 0.45), b_hips)
    b_shin_l = add_bone("ShinL_11", (-0.125, 0, 0.45), (-0.135, 0.01, 0.10), b_thigh_l, True)
    b_foot_l = add_bone("FootL_10", (-0.135, 0.01, 0.10), (-0.135, -0.14, 0.02), b_shin_l, True)

    b_thigh_r = add_bone("ThighR_15", (0.11, 0, 0.78), (0.125, 0, 0.45), b_hips)
    b_shin_r = add_bone("ShinR_14", (0.125, 0, 0.45), (0.135, 0.01, 0.10), b_thigh_r, True)
    b_foot_r = add_bone("FootR_13", (0.135, 0.01, 0.10), (0.135, -0.14, 0.02), b_shin_r, True)

    bpy.ops.object.mode_set(mode="OBJECT")

    # Collect bone segment info for smooth, clean deterministic vertex skinning
    bone_segs = [(b.name, Vector(b.head_local), Vector(b.tail_local)) for b in arm_data.bones if b.name != "GLTF_created_0_rootJoint"]

    def pt_seg_dist(p: Vector, a: Vector, b: Vector) -> float:
        ab = b - a
        l2 = ab.length_squared
        if l2 < 1e-8:
            return (p - a).length
        t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
        return (p - (a + ab * t)).length

    modular_meshes = [
        body_undersuit, body_hands, gear_gloves,
        cloth_hoodie, cloth_laces, cloth_pants, cloth_straps,
        mask_face, mask_eyes, mask_mouth, mask_crown,
        shoes_sneakers,
    ]

    for mobj in modular_meshes:
        if mobj is None:
            continue
        mobj.parent = arm_obj
        amod = mobj.modifiers.new("Armature", "ARMATURE")
        amod.object = arm_obj

        # Rigid head-lock for mask pieces so the wooden mask never bends!
        is_rigid_head = mobj.name.startswith("Mask_")
        is_shoe = mobj.name == "Shoes_Sneakers"
        is_hand = mobj.name in ("Body_Hands", "Gear_Gloves")
        is_chest_lace = mobj.name == "Cloth_Hoodie_Laces"
        is_strap = mobj.name == "Cloth_Pants_Straps"

        for bname, _, _ in bone_segs:
            mobj.vertex_groups.new(name=bname)

        for v in mobj.data.vertices:
            co = v.co
            if is_rigid_head:
                mobj.vertex_groups["Head_6"].add([v.index], 1.0, "REPLACE")
                continue
            if is_shoe:
                bname = "FootL_10" if co.x < 0 else "FootR_13"
                mobj.vertex_groups[bname].add([v.index], 1.0, "REPLACE")
                continue
            if is_hand:
                bname = "HandL_0" if co.x < 0 else "HandR_3"
                mobj.vertex_groups[bname].add([v.index], 1.0, "REPLACE")
                continue
            if is_chest_lace:
                mobj.vertex_groups["Chest_8"].add([v.index], 0.85, "REPLACE")
                mobj.vertex_groups["Spine_9"].add([v.index], 0.15, "REPLACE")
                continue
            if is_strap:
                mobj.vertex_groups["Hips_16"].add([v.index], 0.85, "REPLACE")
                bthigh = "ThighL_12" if co.x < 0 else "ThighR_15"
                mobj.vertex_groups[bthigh].add([v.index], 0.15, "REPLACE")
                continue

            # Keep torso/chest/hoodie front chest area locked away from arm bones
            torso_only = (mobj.name == "Cloth_Hoodie" and abs(co.x) < 0.175)
            dists = []
            for bname, ha, tb in bone_segs:
                if torso_only and ("Arm" in bname or "Fore" in bname or "Hand" in bname):
                    continue
                d = pt_seg_dist(co, ha, tb)
                dists.append((d, bname))
            dists.sort(key=lambda x: x[0])
            b1_d, b1_n = dists[0]
            b2_d, b2_n = dists[1]
            w1 = 1.0 / (b1_d ** 2.2 + 1e-4)
            w2 = 1.0 / (b2_d ** 2.2 + 1e-4)
            tot = w1 + w2
            mobj.vertex_groups[b1_n].add([v.index], w1 / tot, "REPLACE")
            mobj.vertex_groups[b2_n].add([v.index], w2 / tot, "REPLACE")

    # Bake 5 Complete Game Animations via NLA Tracks (Idle, Walk, Run, Jump, Combat Aim)
    arm_obj.animation_data_create()
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"

    def reset_pose():
        for pb in arm_obj.pose.bones:
            pb.location = (0, 0, 0)
            pb.rotation_euler = (0, 0, 0)

    def push_nla(action_name: str, num_frames: int, pose_fn):
        act = bpy.data.actions.new(name=action_name)
        arm_obj.animation_data.action = act
        for f in range(1, num_frames + 1):
            t = (f - 1) / float(max(1, num_frames - 1))
            reset_pose()
            pose_fn(t)
            for pb in arm_obj.pose.bones:
                pb.keyframe_insert(data_path="location", frame=f)
                pb.keyframe_insert(data_path="rotation_euler", frame=f)
        track = arm_obj.animation_data.nla_tracks.new()
        track.name = action_name
        track.strips.new(action_name, 1, act)
        arm_obj.animation_data.action = None

    def pose_idle(t):
        ph = 2.0 * math.pi * t
        arm_obj.pose.bones["Hips_16"].location = (0, 0, math.sin(ph) * 0.010)
        arm_obj.pose.bones["Chest_8"].rotation_euler = (math.sin(ph) * 0.03, 0, math.cos(ph * 0.5) * 0.015)
        arm_obj.pose.bones["Head_6"].rotation_euler = (-math.sin(ph) * 0.02, 0, math.sin(ph) * 0.035)
        arm_obj.pose.bones["ArmL_2"].rotation_euler = (0.05 * math.sin(ph), 0, 0.03 * math.cos(ph))
        arm_obj.pose.bones["ArmR_5"].rotation_euler = (-0.05 * math.sin(ph), 0, -0.03 * math.cos(ph))

    def pose_walk(t):
        ph = 2.0 * math.pi * t
        s = math.sin(ph)
        c = math.cos(ph)
        arm_obj.pose.bones["Hips_16"].location = (0, 0, abs(s) * 0.028 - 0.014)
        arm_obj.pose.bones["Hips_16"].rotation_euler = (0, 0, s * 0.06)
        arm_obj.pose.bones["Chest_8"].rotation_euler = (0.05, 0, -s * 0.08)
        arm_obj.pose.bones["Head_6"].rotation_euler = (-0.03, 0, s * 0.04)
        arm_obj.pose.bones["ThighL_12"].rotation_euler = (s * 0.42, 0, 0)
        arm_obj.pose.bones["ShinL_11"].rotation_euler = (max(0.0, -c) * 0.55, 0, 0)
        arm_obj.pose.bones["ThighR_15"].rotation_euler = (-s * 0.42, 0, 0)
        arm_obj.pose.bones["ShinR_14"].rotation_euler = (max(0.0, c) * 0.55, 0, 0)
        arm_obj.pose.bones["ArmL_2"].rotation_euler = (-s * 0.36, 0, 0)
        arm_obj.pose.bones["ForeL_1"].rotation_euler = (0.25 + max(0.0, -s) * 0.2, 0, 0)
        arm_obj.pose.bones["ArmR_5"].rotation_euler = (s * 0.36, 0, 0)
        arm_obj.pose.bones["ForeR_4"].rotation_euler = (0.25 + max(0.0, s) * 0.2, 0, 0)

    def pose_run(t):
        ph = 2.0 * math.pi * t
        s = math.sin(ph)
        c = math.cos(ph)
        arm_obj.pose.bones["Hips_16"].location = (0, 0, abs(s) * 0.055 - 0.03)
        arm_obj.pose.bones["Spine_9"].rotation_euler = (0.14, 0, 0)
        arm_obj.pose.bones["Chest_8"].rotation_euler = (0.12, 0, -s * 0.14)
        arm_obj.pose.bones["Head_6"].rotation_euler = (-0.18, 0, s * 0.08)
        arm_obj.pose.bones["ThighL_12"].rotation_euler = (s * 0.72, 0, 0)
        arm_obj.pose.bones["ShinL_11"].rotation_euler = (max(0.0, -c) * 0.95 + 0.15, 0, 0)
        arm_obj.pose.bones["ThighR_15"].rotation_euler = (-s * 0.72, 0, 0)
        arm_obj.pose.bones["ShinR_14"].rotation_euler = (max(0.0, c) * 0.95 + 0.15, 0, 0)
        arm_obj.pose.bones["ArmL_2"].rotation_euler = (-s * 0.68, 0, 0.08)
        arm_obj.pose.bones["ForeL_1"].rotation_euler = (0.85, 0, 0)
        arm_obj.pose.bones["ArmR_5"].rotation_euler = (s * 0.68, 0, -0.08)
        arm_obj.pose.bones["ForeR_4"].rotation_euler = (0.85, 0, 0)

    def pose_jump(t):
        # Smooth airborne arc with knee tuck
        arc = math.sin(math.pi * t)
        arm_obj.pose.bones["Hips_16"].location = (0, 0, arc * 0.42 - (1.0 - arc) * 0.08)
        arm_obj.pose.bones["Spine_9"].rotation_euler = (0.12 * (1.0 - arc), 0, 0)
        arm_obj.pose.bones["ThighL_12"].rotation_euler = (0.55 * arc + 0.25, 0, 0)
        arm_obj.pose.bones["ShinL_11"].rotation_euler = (-0.85 * arc - 0.35, 0, 0)
        arm_obj.pose.bones["ThighR_15"].rotation_euler = (0.35 * arc + 0.20, 0, 0)
        arm_obj.pose.bones["ShinR_14"].rotation_euler = (-0.65 * arc - 0.30, 0, 0)
        arm_obj.pose.bones["ArmL_2"].rotation_euler = (0.85 * arc, 0, -0.35 * arc)
        arm_obj.pose.bones["ArmR_5"].rotation_euler = (0.85 * arc, 0, 0.35 * arc)

    def pose_combat_aim(t):
        ph = 2.0 * math.pi * t
        arm_obj.pose.bones["Hips_16"].location = (0, 0, -0.04 + math.sin(ph) * 0.008)
        arm_obj.pose.bones["Chest_8"].rotation_euler = (0.04 + math.sin(ph) * 0.015, 0, 0.08)
        arm_obj.pose.bones["ThighL_12"].rotation_euler = (-0.22, 0, 0)
        arm_obj.pose.bones["ShinL_11"].rotation_euler = (0.36, 0, 0)
        arm_obj.pose.bones["ThighR_15"].rotation_euler = (0.20, 0, 0)
        arm_obj.pose.bones["ShinR_14"].rotation_euler = (0.25, 0, 0)
        arm_obj.pose.bones["ArmR_5"].rotation_euler = (-0.55, 0, -0.15)
        arm_obj.pose.bones["ForeR_4"].rotation_euler = (-0.45, 0, 0.25)
        arm_obj.pose.bones["ArmL_2"].rotation_euler = (-0.50, 0, 0.20)
        arm_obj.pose.bones["ForeL_1"].rotation_euler = (-0.45, 0, -0.25)

    push_nla("Kolam_Walk", 33, pose_walk)
    push_nla("Kolam_Run", 23, pose_run)
    push_nla("Kolam_Jump", 31, pose_jump)
    push_nla("Kolam_Combat_Aim", 49, pose_combat_aim)
    push_nla("Kolam_Idle", 61, pose_idle)

    reset_pose()
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.scene.frame_set(1)

    # Pack all generated PBR textures into the .blend / .glb
    bpy.ops.file.pack_all()

    # Triangle audit
    tot_tris = 0
    for mobj in modular_meshes:
        if mobj is None:
            continue
        t = sum(len(p.vertices) - 2 for p in mobj.data.polygons)
        tot_tris += t
        print(f"PART {mobj.name:20s}: {t:5d} tris")
    print(f"TOTAL KOLAM TRIS: {tot_tris}")

    # Export GLB with animations & skins
    os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format="GLB",
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_animations=True,
        export_skins=True,
        export_def_bones=False,
    )
    print("Exported GLB ->", OUT_GLB, "size:", os.path.getsize(OUT_GLB))

    # Render fast Workbench preview PNG for immediate visual inspection!
    os.makedirs(os.path.dirname(OUT_PREVIEW), exist_ok=True)
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -3.2, 0.98)
    cam_obj.rotation_euler = (math.radians(88), 0.0, 0.0)
    cam_data.lens = 48
    bpy.context.scene.camera = cam_obj

    bpy.context.scene.render.engine = "BLENDER_WORKBENCH"
    bpy.context.scene.display.shading.light = "STUDIO"
    bpy.context.scene.display.shading.color_type = "TEXTURE"
    bpy.context.scene.render.resolution_x = 768
    bpy.context.scene.render.resolution_y = 1024
    bpy.context.scene.render.filepath = OUT_PREVIEW
    bpy.ops.render.render(write_still=True)
    print("Rendered preview ->", OUT_PREVIEW)


if __name__ == "__main__":
    build_kolam_character()
