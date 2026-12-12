"""Generate the modular Kolam costume and its rig with Blender 4."""

import bpy
import math
import os
import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT_GLB = os.path.abspath(os.path.join(ROOT, "../../godot_client/assets/models/kolam_character.glb"))
OUT_PREVIEW = os.path.join(ROOT, "kolam_preview.png")
S = 0.00082


def materials():
    # Tileable weave and lacquer, packed into the GLB.
    y, x = np.indices((128, 128))
    noise = np.random.default_rng(42).standard_normal(x.shape)
    weave = np.sin(x * math.pi / 2) * np.cos(y * math.pi / 2)
    one = np.ones_like(x)

    def image(name, rgb, linear=True):
        im = bpy.data.images.new(name, 128, 128)
        if linear:
            im.colorspace_settings.name = "Non-Color"
        im.pixels.foreach_set(np.stack((*rgb, one), axis=-1).clip(0, 1).astype("f").ravel())
        im.pack()
        return im

    result = {}
    for kind, rough, pattern, palette in [
        (
            "cotton",
            0.84,
            0.045 * noise + 0.08 * weave,
            "hood:292931 rib:1a191f cargo:212126 pocket:303036 lime:c3f756 violet:8745a5 ocean:24636b ink:192330 denim:334254 amber:ffae47",
        ),
        (
            "leather",
            0.52,
            0.045 * noise,
            "boot:18171c plum:633573 sand:e3dbce skin:b97257 pad:483f36 lip:813d32 hair:211717",
        ),
        (
            "lacquer",
            0.34,
            0.04 * noise + 0.055 * np.sin(x * 0.49 + np.sin(y * 0.098) * 2),
            "red:a92b18 dark:52170f gold:f9ac32 orange:df5719 cream:ffe2b6 green:566728 pink:ea6042",
        ),
        ("polish", 0.2, 0.015 * noise, "black:110c0a shine:fff6e5 metal:969089"),
    ]:
        normal = image(kind + " normal", (0.5 + pattern, 0.5 + np.roll(pattern, 1, 1), one))
        gloss = image(kind + " roughness", [rough + pattern * 0.4] * 3)
        for item in palette.split():
            key, code = item.split(":")
            color = [v / 255 for v in bytes.fromhex(code)]
            tex = image(key + " albedo", [v * (1 + pattern) for v in color], False)
            m = result[key] = bpy.data.materials.new(key)
            m.use_nodes = True
            m.diffuse_color = (*[v**2.2 for v in color], 1)
            nodes, link = m.node_tree.nodes, m.node_tree.links.new
            bs = nodes.get("Principled BSDF")
            bs.inputs["Metallic"].default_value = 0.8 if key == "metal" else 0
            nm = nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 0.45
            link(nm.outputs[0], bs.inputs["Normal"])
            for img, socket in [
                (tex, bs.inputs["Base Color"]),
                (normal, nm.inputs["Color"]),
                (gloss, bs.inputs["Roughness"]),
            ]:
                node = nodes.new("ShaderNodeTexImage")
                node.image = img
                link(node.outputs[0], socket)
    return result


def build_kolam_character(female=False):
    gender = "female" if female else "male"
    kit_name = "kolam_female" if female else "kolam_character"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials()
    parts = {}

    # Coordinates relative to the reference centreline. Depth increases toward camera.
    def point(x, y, d):
        return Vector((x, -d, 2435 - y))

    def surface(part, mat, rings):
        verts, faces, keys, uv = parts.setdefault(part, ([], [], [], []))
        n = len(rings[0])
        base = len(verts)
        length = 0
        for j, row in enumerate(rings):
            if j:
                last = length
                length += (row[0] - rings[j - 1][0]).length / 160
            for i, v in enumerate(row):
                verts.append(v * S)
                if j:
                    p = base + (j - 1) * n + i
                    q = base + (j - 1) * n + (i + 1) % n
                    faces.append((p, q, q + n, p + n))
                    keys.append(mat if isinstance(mat, str) else mat[i])
                    u = i / n
                    uv.extend([(u, last), (u + 1 / n, last), (u + 1 / n, length), (u, length)])
        for end, order in [(base, reversed(range(n))), (base + (len(rings) - 1) * n, range(n))]:
            faces.append(tuple(end + i for i in order))
            keys.append(mat if isinstance(mat, str) else mat[0])
            uv.extend(
                [
                    (0.5 + 0.5 * math.cos(i * math.tau / n), 0.5 + 0.5 * math.sin(i * math.tau / n))
                    for i in range(n)
                ]
            )

    def loft(part, mat, rows, n=16, fold=0, power=1):
        rings = []
        for j, (y, x, d, w, r) in enumerate(reversed(rows)):
            ring = []
            for i in range(n):
                a = i * math.tau / n

                def shape(v):
                    return math.copysign(abs(v) ** power, v)

                f = fold * math.sin(5 * a + j * 0.9)
                ring.append(
                    point(x + (w + f) * shape(math.cos(a)), y + f * 1.6, d - (r + f) * shape(math.sin(a)))
                )
            rings.append(ring)
        surface(part, mat, rings)

    def oval(part, mat, x, y, d, w, h, r, n=12):
        loft(
            part,
            mat,
            [
                (y + h * math.sin(a), x, d, w * math.cos(a), r * math.cos(a))
                for a in (-1.49, -0.85, 0, 0.85, 1.49)
            ],
            n,
        )

    def line(part, mat, pts, width, depth=None, n=8):
        pts = [point(*v) for v in pts]
        rings = []
        for j, c in enumerate(pts):
            t = (pts[min(j + 1, len(pts) - 1)] - pts[max(j - 1, 0)]).normalized()
            a = Vector((0, -1, 0)).cross(t).normalized()
            b = t.cross(a)
            w = width if isinstance(width, (float, int)) else width[j]
            rings.append(
                [
                    c + a * w * math.cos(i * math.tau / n) + b * (depth or w) * math.sin(i * math.tau / n)
                    for i in range(n)
                ]
            )
        surface(part, mat, rings)

    body = "Body_Undersuit"
    top = "Cloth_Hoodie"
    pants = "Cloth_Cargo_Pants"
    lace = "Cloth_Hoodie_Laces"
    belt = "Cloth_Pants_Straps"
    boot = "Shoes_Sneakers"
    face = "Mask_Face_Plate"
    eye = "Mask_Eyes"
    jaw = "Mask_Mouth"
    crown = "Mask_Crown_Ears"
    oval(body, "rib", 0, 467, -10, 99, 134, 105, 24)
    loft(body, "rib", [(495, 0, 0, 86, 80), (580, 0, 0, 103, 114), (684, 0, 0, 138, 130)])
    loft(
        top,
        "hood",
        [
            (589, 0, 0, 116, 100),
            (637, 0, 0, 244, 154),
            (704, 0, 0, 289, 170),
            (862, 0, 0, 266, 181),
            (1050, 0, 0, 275, 170),
            (1200, 0, 0, 282, 181),
            (1280, 0, 0, 296, 197),
            (1336, 0, 0, 288, 191),
            (1367, 0, 0, 254, 175),
        ],
        36,
        6,
        0.83,
    )
    loft(top, "rib", [(1341, 0, 0, 264, 181), (1409, 0, 0, 274, 180), (1422, 0, 0, 257, 174)], 32, 1, 0.84)
    loft(
        top,
        "hood",
        [(495, 0, -75, 124, 80), (515, 0, -78, 175, 106), (594, 0, -77, 212, 125), (676, 0, -66, 170, 108)],
        28,
        4,
    )
    loft(
        top,
        "hood",
        [(1088, 0, 165, 155, 15), (1112, 0, 167, 160, 20), (1252, 0, 168, 228, 40), (1340, 0, 164, 215, 34)],
        24,
        2,
        0.56,
    )
    loft(
        pants,
        "cargo",
        [(1385, 0, 0, 254, 145), (1490, 0, 0, 269, 150), (1590, 0, 0, 194, 111), (1606, 0, 0, 70, 62)],
        24,
    )
    for s in (-1, 1):

        def path(part, mat, pts, *args):
            line(part, mat, [(s * x, y, d) for x, y, d in pts], *args)

        def side(part, mat, rows, *args):
            loft(part, mat, [(y, s * x, d, w, r) for y, x, d, w, r in rows], *args)

        path(
            top,
            "hood",
            [(0, 659, 153), (102, 605, 132), (162, 552, 32), (153, 524, -58), (83, 515, -129)],
            [19, 42, 37, 29, 25],
            32,
            12,
        )
        path(top, "rib", [(156, 1095, 179), (180, 1160, 174), (226, 1258, 172), (214, 1332, 169)], 5)
        sleeve = "Sleeve" + str(s)
        side(
            sleeve,
            "hood",
            [
                (644, 206, 0, 43, 78),
                (686, 246, 0, 76, 108),
                (780, 294, 4, 91, 117),
                (936, 354, 12, 95, 113),
                (1030, 378, 21, 89, 109),
                (1071, 392, 25, 85, 119),
                (1133, 394, 28, 76, 103),
                (1189, 401, 35, 102, 124),
                (1230, 400, 34, 90, 111),
                (1250, 396, 37, 78, 94),
                (1275, 403, 37, 95, 108),
                (1309, 404, 37, 69, 82),
            ],
            24,
            5,
        )
        side(sleeve, "rib", [(1294, 406, 38, 61, 73), (1360, 407, 38, 55, 67), (1371, 407, 38, 51, 60)])
        path(
            sleeve,
            "lime",
            [
                (182, 622, 85),
                (251, 650, 95),
                (307, 697, 100),
                (350, 791, 115),
                (406, 971, 127),
                (448, 1060, 116),
                (445, 1130, 110),
                (479, 1190, 115),
                (468, 1240, 110),
                (456, 1290, 109),
            ],
            3,
        )
        path(sleeve, "violet", [(335, 825, 138), (378, 960, 145)], 7, 5)
        path(sleeve, "pocket", [(367, 808, 113), (410, 949, 119)], 36, 28)
        path(sleeve, "lime", [(387, 837, 128), (392, 855, 129)], 12, 4)
        path(sleeve, "rib", [(356, 802, 128), (370, 841, 137)], 34, 10)
        oval(lace, "metal", 81 * s, 638, 173, 12, 14, 9)
        path(lace, "lime", [(81, 637, 181), (76, 694, 187), (81, 913, 188), (81, 938, 186)], [7, 9, 8, 6])
        path(lace, "metal", [(81, 935, 185), (81, 964, 185)], 3)
        glove = "Gear_Gloves"
        side(glove, "boot", [(1350, 406, 39, 47, 51), (1417, 404, 45, 65, 56), (1467, 410, 44, 55, 48)])
        path(glove, "lime", [(411, 1355, 90), (418, 1404, 104), (457, 1414, 83)], 3)
        for j in range(5):
            x = 350 if not j else 368 + 21 * j
            y = 1431 if not j else 1495 - abs(2 - j) * 6
            path(glove, "boot", [(x, 1410, 53), (x, y, 58)], 18 if not j else 13)
            path(
                "Body_Hands",
                "skin",
                [(x, y - 8, 58), (x - 7, y + 24, 57), (x - 27, y + 42, 42), (x - 36, y + 46, 30)],
                [13, 13, 11, 5],
            )
            if j:
                oval(glove, "pad", s * x, 1442, 93, 9, 14, 6, 8)
        side(
            pants,
            "cargo",
            [
                (1400, 130, 0, 125, 147),
                (1550, 146, 0, 148, 156),
                (1700, 168, 0, 139, 145),
                (1819, 182, 0, 115, 119),
                (1880, 191, 0, 132, 147),
                (1932, 191, 0, 120, 117),
                (1950, 191, 0, 104, 111),
                (1986, 193, 0, 120, 124),
                (2031, 199, 0, 87, 92),
            ],
            24,
            5,
        )
        side(pants, "rib", [(2014, 199, 0, 83, 86), (2075, 202, 0, 78, 80), (2085, 202, 0, 70, 76)])
        side(pants, "rib", [(2070, 202, 0, 63, 69), (2210, 218, 0, 54, 60)])
        path(pants, "lime", [(169, 2080, 59), (189, 2200, 57)], 4)
        side(
            pants,
            "pocket",
            [(1540, 246, 96, 49, 32), (1739, 264, 97, 51, 42), (1773, 262, 94, 43, 32)],
            12,
            3,
            0.44,
        )
        path(pants, "rib", [(245, 1538, 132), (254, 1597, 146)], 51, 11)
        path(belt, "violet", [(256, 1490, 80), (323, 1631, 143), (365, 1818, 96), (383, 1904, 85)], 16, 4)
        path(belt, "metal", [(319, 1614, 148), (326, 1636, 147)], 21, 7)
        path(
            belt,
            "lime",
            [
                (152, 1401, 169),
                (208, 1484, 182),
                (270, 1540, 178),
                (310, 1556, 168),
                (332, 1550, 85),
                (294, 1520, -27),
            ],
            18,
            5,
        )
        x = 120 if s > 0 else 96
        y = 1710 if s > 0 else 1622
        path(
            belt, "lime" if s > 0 else "violet", [(x, 1411, 181), (x + 6, 1500, 170), (x + 15, y, 160)], 17, 5
        )
        path(
            belt,
            "metal",
            [(x - 3, y - 6, 157), (x, y + 18, 158), (x + 28, y + 18, 158), (x + 32, y - 6, 157)],
            4,
        )
        # Angled high tops, layered outsole, perforated toe and laces.
        for mat, y, h in [("sand", 2373, 36), ("plum", 2409, 17)]:
            side(boot, mat, [(y, 270, 77, 122, 184), (y + h, 270, 77, 124, 188)], 24, 0, 0.72)
        side(
            boot,
            "boot",
            [
                (2163, 222, 2, 63, 78),
                (2215, 225, 0, 78, 98),
                (2296, 246, 35, 97, 136),
                (2342, 273, 77, 117, 178),
                (2381, 270, 77, 122, 185),
            ],
            24,
            0,
            0.77,
        )
        side(boot, "plum", [(2200, 225, 3, 80, 96), (2247, 230, 6, 84, 108)])
        oval(boot, "sand", 307 * s, 2349, 229, 67, 27, 42)
        for j in range(6):
            path(
                boot,
                "boot",
                [
                    (196 + j * 12, 2227 + j * 19, 110 + j * 22),
                    (239 + j * 12, 2237 + j * 19, 129 + j * 22),
                    (278 + j * 12, 2225 + j * 19, 112 + j * 22),
                ],
                6,
            )
        path(boot, "plum", [(170, 2220, 87), (190, 2290, 158), (242, 2360, 252)], 14, 9)
    for y, m in [(789, "lime"), (824, "violet")]:
        line(top, m, [(115, y, 170), (164, y + 3, 156), (211, y + 5, 130)], 12, 9)
    loft(
        face,
        "red",
        [
            (356, 0, 85, 51, 42),
            (388, 0, 94, 97, 63),
            (466, 0, 97, 99, 68),
            (548, 0, 102, 81, 56),
            (582, 0, 100, 58, 50),
            (592, 0, 99, 21, 30),
        ],
        28,
    )
    oval(face, "green", 0, 396, 152, 29, 33, 12)
    oval(face, "orange", 0, 450, 163, 19, 32, 28)
    line(face, "gold", [(0, 426, 178), (0, 440, 191), (0, 473, 184)], 3)
    oval(jaw, "black", 0, 527, 157, 76, 41, 20)
    oval(jaw, "gold", 0, 553, 179, 28, 36, 12)
    oval(jaw, "pink", 0, 552, 185, 24, 31, 12)
    line(jaw, "red", [(0, 536, 197), (0, 569, 196)], 2)
    for s in (-1, 1):
        for j in range(3):
            x = 13 + 21 * j
            for y in [520, 547]:
                side(
                    jaw,
                    "cream",
                    [(y - 11, x, 180, 8, 7), (y - 7, x, 181, 10, 9), (y + 10, x, 181, 10, 9)],
                    8,
                    0,
                    0.53,
                )
        path(jaw, "cream", [(65, 505, 168), (69, 536, 174), (80, 571, 182)], [10, 8, 1])
        lip = [(0, 489, 184), (35, 490, 179), (65, 499, 158), (87, 470, 133), (91, 507, 123), (76, 541, 127)]
        path(face, "red", lip, [15, 14, 9, 7, 6, 5])
        path(face, "gold", [(x, y - 8, d + 10) for x, y, d in lip[:4]], 2.6)
        oval(face, "gold", s * 23, 465, 174, 15, 16, 12)
        oval(face, "dark", s * 23, 467, 182, 12, 13, 9)
        oval(face, "black", s * 23, 470, 187, 9, 9, 6)
        oval(eye, "dark", s * 52, 432, 148, 42, 38, 25, 20)
        oval(eye, "cream", s * 52, 432, 161, 29, 26, 23, 20)
        oval(eye, "black", s * 52, 432, 181, 16, 16, 9, 16)
        oval(eye, "shine", s * 48, 425, 190, 3, 3, 2, 8)
        for radius, mat, w in [(48, "dark", 9), (45, "gold", 6), (33, "red", 5)]:
            path(
                eye,
                mat,
                [
                    (51 + radius * 0.84 * math.cos(a), 431 - radius * math.sin(a), 164 - 11 * math.cos(a))
                    for a in np.linspace(0.2, 2.95, 15)
                ],
                w,
            )
        for a in np.linspace(0.24, 2.9, 11):
            path(
                eye,
                "cream",
                [
                    (51 + r * 0.84 * math.cos(a), 431 - r * math.sin(a), 169 - 11 * math.cos(a))
                    for r in (38, 51)
                ],
                [2, 4],
                3,
                6,
            )
        oval(crown, "dark", s * 111, 433, 88, 49, 49, 27, 24)
        oval(crown, "red", s * 111, 433, 109, 26, 26, 11)
        oval(crown, "gold", s * 111, 433, 120, 11, 11, 5)
        for a in np.arange(20) * math.tau / 20:
            path(
                crown,
                "gold",
                [
                    (111 + r * math.cos(a), 433 + r * math.sin(a), d)
                    for r, d in [(20, 116), (37, 110), (44, 104)]
                ],
                [3, 6, 3],
                5,
                6,
            )
        path(
            crown,
            "orange",
            [(93, 475, 65), (136, 477, 59), (174, 458, 50), (195, 464, 48), (207, 490, 46)],
            [16, 21, 21, 14, 1],
        )
        path(
            crown,
            "red",
            [(93, 475, 82), (136, 477, 80), (174, 458, 71), (195, 465, 62), (207, 490, 47)],
            [6, 7, 6, 4, 1],
        )
        # Each curved plume has longitudinal grooves and coloured carved ridges.
        for j, (xs, ys, ws) in enumerate(
            [
                (
                    [26, 46, 53, 46, 50, 59, 71],
                    [390, 346, 312, 253, 218, 195, 181],
                    [23, 33, 31, 23, 16, 9, 1],
                ),
                (
                    [66, 86, 87, 79, 84, 94, 110],
                    [398, 362, 322, 275, 239, 222, 209],
                    [25, 32, 30, 24, 16, 10, 1],
                ),
                (
                    [112, 137, 138, 135, 145, 160, 180],
                    [424, 389, 352, 306, 271, 250, 236],
                    [24, 32, 33, 27, 20, 11, 1],
                ),
                (
                    [141, 170, 182, 180, 187, 199, 217],
                    [445, 419, 389, 347, 317, 299, 287],
                    [16, 26, 23, 19, 14, 8, 1],
                ),
            ]
        ):
            rings = []
            for x, y, w in zip(xs, ys, ws):
                rings.append(
                    [
                        point(s * (x + w * u), y, 91 - j * 12 + w * v)
                        for u, v in [
                            (-1, 0),
                            (-0.83, 0.5),
                            (-0.65, 0.53),
                            (-0.55, 0.44),
                            (-0.16, 0.83),
                            (0.07, 0.65),
                            (0.22, 0.53),
                            (0.59, 0.62),
                            (0.96, 0.27),
                            (1, 0),
                            (0.68, -0.46),
                            (0, -0.58),
                            (-0.73, -0.45),
                        ]
                    ]
                )
            colors = [
                "dark",
                "gold",
                "dark",
                "red",
                "pink",
                "red",
                "orange",
                "gold",
                "orange",
                "red",
                "red",
                "orange",
                "dark",
            ]
            if s > 0:
                rings.reverse()
            surface(crown, colors, rings)
    line(crown, "gold", [(0, 372, 89), (0, 305, 94), (0, 245, 99), (0, 185, 100)], [21, 35, 23, 2], None, 16)

    # Five replacement regions share joint names, wrist, neck and ankle seams.
    # A dressed starter avatar can be loaded on its own without the paid assets.
    head, shirt, jeans, hand, trainer = "Base_Head", "Base_Top", "Base_Legs", "Base_Hands", "Base_Feet"
    chin = 39 if female else 53
    loft(
        head,
        "skin",
        [
            (334, 0, -12, 54, 64),
            (371, 0, -8, 92, 95),
            (424, 0, 0, 101, 108),
            (470, 0, 2, 97, 105),
            (514, 0, 9, 83, 94),
            (558, 0, 24, chin + 12, 73),
            (580, 0, 50, chin, 46),
            (587, 0, 59, 24, 30),
        ],
        32,
    )
    loft(
        head,
        "hair",
        [
            (297, 0, -15, 29, 39),
            (312, 0, -15, 82, 86),
            (359, 0, -16, 108, 111),
            (396, 0, -23, 106, 108),
            (433, 0, -45, 103, 87),
            (494, 0, -68, 82, 49),
        ],
        32,
        2,
    )
    if female:
        oval(head, "hair", 0, 342, -119, 79, 77, 75, 20)
        line(head, "hair", [(-8, 336, 84), (22, 367, 101), (78, 394, 78), (97, 451, 39)], [27, 21, 14, 6], 16)
    else:
        line(
            head,
            "hair",
            [(-85, 370, 44), (-36, 338, 81), (39, 339, 79), (88, 364, 42)],
            [19, 35, 32, 14],
            29,
            16,
        )
    loft(
        head,
        "skin",
        [(423, 0, 99, 8, 7), (478, 0, 111, 12, 17), (489, 0, 116, 17, 14), (496, 0, 111, 11, 8)],
        12,
    )
    for s in (-1, 1):
        oval(head, "skin", 98 * s, 458, 0, 15, 32, 20)
        oval(head, "lip", 102 * s, 458, 15, 7, 18, 5)
        oval(head, "sand", 39 * s, 443, 99, 20, 7, 5)
        oval(head, "hair", 38 * s, 443, 103, 7, 7, 4)
        oval(head, "shine", 36 * s, 441, 107, 1.6, 1.6, 1.5, 6)
        line(head, "hair", [(18 * s, 425, 107), (46 * s, 415, 100), (69 * s, 422, 81)], [4, 6, 2], 5)
        line(head, "hair", [(18 * s, 444, 104), (39 * s, 435, 104), (61 * s, 439, 97)], [1, 2, 1])
        line(head, "lip", [(0, 523, 106), (9 * s, 520, 106), (32 * s, 517, 99)], [4, 5, 1])
        line(head, "hair", [(86 * s, 370, 61), (98 * s, 402, 39), (96 * s, 443, 27)], [15, 11, 4])
    oval(head, "lip", 0, 528, 103, 22, 5, 5)
    loft(head, "skin", [(495, 0, 0, 68, 72), (595, 0, 0, 73, 81), (664, 0, 0, 119, 99)])
    waist = 181 if female else 218
    loft(
        shirt,
        "ocean",
        [
            (601, 0, 0, 92, 104),
            (638, 0, 0, 204, 123),
            (705, 0, 0, 269, 133),
            (828, 0, 0, 251, 166 if female else 149),
            (925, 0, 0, 234, 141),
            (1065, 0, 0, waist, 125),
            (1180, 0, 0, waist + 6, 133),
            (1340, 0, 0, 249, 159),
            (1396, 0, 0, 244, 154),
        ],
        32,
        2,
        0.92,
    )
    loft(shirt, "ink", [(594, 0, 0, 95, 105), (610, 0, 0, 108, 113), (621, 0, 0, 119, 116)], 24)
    loft(shirt, "ink", [(1366, 0, 0, 252, 166), (1403, 0, 0, 255, 171)], 28)
    line(
        shirt, "amber", [(89, 801, 155), (114, 777, 148), (139, 801, 140), (114, 825, 148), (89, 801, 155)], 5
    )
    loft(
        jeans,
        "denim",
        [(1365, 0, 0, 225, 112), (1450, 0, 0, 253, 144), (1550, 0, 0, 208, 93), (1580, 0, 0, 55, 55)],
        28,
    )
    for s in (-1, 1):
        arm = "Base_Arm" + str(s)
        side(
            arm,
            "skin",
            [
                (745, 260, 0, 80, 87),
                (871, 318, 0, 76, 80),
                (1020, 373, 13, 60, 67),
                (1098, 389, 21, 70, 72),
                (1242, 402, 28, 53, 60),
                (1390, 406, 38, 43, 48),
            ],
            20,
        )
        side(
            arm,
            "ocean",
            [(650, 212, 0, 42, 61), (694, 244, 0, 79, 98), (778, 285, 4, 91, 103), (883, 321, 7, 86, 94)],
            24,
            2,
        )
        side(arm, "amber", [(857, 314, 7, 89, 99), (870, 318, 7, 89, 99)])
        side(hand, "skin", [(1346, 406, 38, 43, 46), (1410, 406, 45, 57, 51), (1468, 408, 45, 49, 39)])
        for j in range(5):
            x = 350 if not j else 368 + 21 * j
            y = 1431 if not j else 1495 - abs(2 - j) * 6
            path(
                hand,
                "skin",
                [
                    (x + 14 if not j else x, 1405, 53),
                    (x, y, 58),
                    (x - 7, y + 24, 57),
                    (x - 27, y + 42, 42),
                    (x - 36, y + 46, 30),
                ],
                [15, 12, 11, 10, 5],
            )
        side(
            jeans,
            "denim",
            [
                (1378, 120, 0, 122, 127),
                (1510, 133, 0, 134, 144),
                (1690, 165, 0, 114, 118),
                (1850, 188, 0, 86, 88),
                (1935, 192, 0, 96, 96),
                (2070, 202, 0, 83, 83),
                (2213, 215, 0, 67, 66),
            ],
            24,
            3,
        )
        side(jeans, "ink", [(2148, 211, 0, 74, 75), (2217, 215, 0, 69, 72)])
        path(jeans, "ocean", [(231, 1490, 92), (259, 1690, 73), (257, 1860, 62), (267, 2077, 52)], 4)
        side(trainer, "sand", [(2378, 250, 69, 94, 159), (2428, 250, 69, 95, 160)], 22, 0, 0.79)
        side(
            trainer,
            "ink",
            [
                (2178, 217, 0, 69, 78),
                (2250, 220, 12, 75, 92),
                (2322, 249, 66, 92, 151),
                (2386, 250, 69, 95, 161),
            ],
            24,
            0,
            0.82,
        )
        path(trainer, "amber", [(176, 2280, 88), (204, 2316, 185), (239, 2355, 215)], 11, 7)
        for j in range(4):
            path(
                trainer,
                "sand",
                [
                    (187 + 8 * j, 2246 + j * 23, 101 + j * 37),
                    (223 + 8 * j, 2252 + j * 23, 111 + j * 37),
                    (263 + 8 * j, 2246 + j * 23, 97 + j * 37),
                ],
                5,
            )

    # Fit the same design to the second body with a narrower shoulder line,
    # shaped waist and a wider hip. Positions are shared across garment seams.
    for name, (verts, _, _, _) in parts.items():
        for v in verts:
            y = 2435 - v.z / S
            if name == boot:
                # Narrow the last, turn the toes outward and preserve ankle alignment.
                sign = 1 if v.x > 0 else -1
                v.x = sign * (212 * S + (abs(v.x) - 212 * S) * 0.74)
                v.y *= 0.82
                v.z = (v.z - 9 * S) * 0.89 + 9 * S
            if name in (boot, trainer):
                sign = 1 if v.x > 0 else -1
                dx = abs(v.x) - 215 * S
                angle = 0.24
                v.x = sign * (215 * S + math.cos(angle) * dx - math.sin(angle) * v.y)
                v.y = math.sin(angle) * dx + math.cos(angle) * v.y
            if female:
                width = np.interp(
                    y,
                    [300, 570, 720, 1050, 1240, 1480, 1710, 2100, 2435],
                    [0.94, 0.94, 0.87, 0.84, 0.9, 1.04, 1, 0.95, 0.94],
                )
                if name.startswith(("Sleeve", "Base_Arm")) or name in (hand, glove, "Body_Hands"):
                    width = 0.887
                v.x *= width
                v.y *= 0.94
                v.z *= 0.947

    modular_meshes = []
    for name, (verts, faces, keys, uvs) in parts.items():
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        slots = list(dict.fromkeys(keys))
        for key in slots:
            mesh.materials.append(mats[key])
        uv = mesh.uv_layers.new()
        uv.data.foreach_set("uv", np.asarray(uvs, dtype="f").ravel())
        for poly, key in zip(mesh.polygons, keys):
            poly.material_index = slots.index(key)
            poly.use_smooth = len(poly.vertices) == 4
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        modular_meshes.append(obj)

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
        if female:
            b.head = Vector(
                (
                    head[0] * (0.98 if name.startswith(("Thigh", "Shin", "Foot")) else 0.89),
                    head[1] * 0.94,
                    head[2] * 0.947,
                )
            )
        b.tail = Vector(tail)
        if female:
            b.tail = Vector(
                (
                    tail[0] * (0.98 if name.startswith(("Thigh", "Shin", "Foot")) else 0.89),
                    tail[1] * 0.94,
                    tail[2] * 0.947,
                )
            )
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

    b_arm_l = add_bone("ArmL_2", (-0.188, 0, 1.41), (-0.304, -0.01, 1.15), b_chest)
    b_fore_l = add_bone("ForeL_1", (-0.304, -0.01, 1.15), (-0.33, -0.031, 0.888), b_arm_l, True)
    b_hand_l = add_bone("HandL_0", (-0.33, -0.031, 0.888), (-0.365, -0.025, 0.80), b_fore_l, True)

    b_arm_r = add_bone("ArmR_5", (0.188, 0, 1.41), (0.304, -0.01, 1.15), b_chest)
    b_fore_r = add_bone("ForeR_4", (0.304, -0.01, 1.15), (0.33, -0.031, 0.888), b_arm_r, True)
    b_hand_r = add_bone("HandR_3", (0.33, -0.031, 0.888), (0.365, -0.025, 0.80), b_fore_r, True)

    b_thigh_l = add_bone("ThighL_12", (-0.11, 0, 0.78), (-0.15, 0, 0.47), b_hips)
    b_shin_l = add_bone("ShinL_11", (-0.15, 0, 0.47), (-0.178, 0.01, 0.12), b_thigh_l, True)
    b_foot_l = add_bone("FootL_10", (-0.178, 0.01, 0.12), (-0.21, -0.14, 0.02), b_shin_l, True)

    b_thigh_r = add_bone("ThighR_15", (0.11, 0, 0.78), (0.15, 0, 0.47), b_hips)
    b_shin_r = add_bone("ShinR_14", (0.15, 0, 0.47), (0.178, 0.01, 0.12), b_thigh_r, True)
    b_foot_r = add_bone("FootR_13", (0.178, 0.01, 0.12), (0.21, -0.14, 0.02), b_shin_r, True)

    bpy.ops.object.mode_set(mode="OBJECT")

    # Collect bone segment info for smooth, clean deterministic vertex skinning
    bone_segs = [
        (b.name, Vector(b.head_local), Vector(b.tail_local))
        for b in arm_data.bones
        if b.name != "GLTF_created_0_rootJoint"
    ]

    def pt_seg_dist(p: Vector, a: Vector, b: Vector) -> float:
        ab = b - a
        l2 = ab.length_squared
        if l2 < 1e-8:
            return (p - a).length
        t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
        return (p - (a + ab * t)).length

    for mobj in modular_meshes:
        if mobj is None:
            continue
        mobj.parent = arm_obj
        amod = mobj.modifiers.new("Armature", "ARMATURE")
        amod.object = arm_obj

        # Rigid head-lock for mask pieces so the wooden mask never bends!
        is_rigid_head = mobj.name.startswith("Mask_") or mobj.name == head
        is_shoe = mobj.name in (boot, trainer)
        is_hand = mobj.name in ("Body_Hands", glove, hand)
        is_chest_lace = mobj.name == "Cloth_Hoodie_Laces"
        is_strap = mobj.name == "Cloth_Pants_Straps"

        for bname, _, _ in bone_segs:
            mobj.vertex_groups.new(name=bname)

        for v in mobj.data.vertices:
            co = v.co
            if is_rigid_head or mobj.name == body and co.z > (1.42 if female else 1.5):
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
            # Blend through cuffs and shoulders by height. Nearest-bone weights
            # alone can put the inner sleeve on a different joint from its piping.
            row = 2435 - co.z / (S * (0.947 if female else 1))
            if mobj.name.startswith(("Base_Arm", "Sleeve")):
                arm, fore, wrist = (
                    ("ArmL_2", "ForeL_1", "HandL_0") if co.x < 0 else ("ArmR_5", "ForeR_4", "HandR_3")
                )
                if row < 855:
                    a, b, weight = "Chest_8", arm, (row - 641) / 148
                elif row < 1200:
                    a, b, weight = arm, fore, (row - 955) / 165
                else:
                    a, b, weight = fore, wrist, (row - 1285) / 79
                weight = max(0, min(1, weight))
                mobj.vertex_groups[a].add([v.index], 1 - weight, "REPLACE")
                mobj.vertex_groups[b].add([v.index], weight, "REPLACE")
                continue
            if is_strap:
                leg_weight = max(0, min(0.77, (row - 1430) / 540))
                mobj.vertex_groups["Hips_16"].add([v.index], 1 - leg_weight, "REPLACE")
                bthigh = "ThighL_12" if co.x < 0 else "ThighR_15"
                mobj.vertex_groups[bthigh].add([v.index], leg_weight, "REPLACE")
                continue

            # Keep torso/chest/hoodie front chest area locked away from arm bones
            torso_only = mobj.name in (top, shirt)
            dists = []
            for bname, ha, tb in bone_segs:
                if torso_only and not bname.startswith(("Chest", "Spine", "Hips", "Neck")):
                    continue
                if mobj.name in (pants, jeans) and not bname.startswith(("Hips", "Shin", "Thigh", "Foot")):
                    continue
                d = pt_seg_dist(co, ha, tb)
                dists.append((d, bname))
            dists.sort(key=lambda x: x[0])
            b1_d, b1_n = dists[0]
            b2_d, b2_n = dists[1]
            w1 = 1.0 / (b1_d**2.2 + 1e-4)
            w2 = 1.0 / (b2_d**2.2 + 1e-4)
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
        arm_obj.pose.bones["Hips_16"].location = (0, math.sin(ph) * 0.003, 0)
        arm_obj.pose.bones["Chest_8"].rotation_euler = (math.sin(ph) * 0.03, 0, math.cos(ph) * 0.015)
        arm_obj.pose.bones["Head_6"].rotation_euler = (-math.sin(ph) * 0.02, 0, math.sin(ph) * 0.035)
        arm_obj.pose.bones["ArmL_2"].rotation_euler = (0.05 * math.sin(ph), 0, 0.03 * math.cos(ph))
        arm_obj.pose.bones["ArmR_5"].rotation_euler = (-0.05 * math.sin(ph), 0, -0.03 * math.cos(ph))

    def pose_walk(t):
        ph = 2.0 * math.pi * t
        s = math.sin(ph)
        c = math.cos(ph)
        arm_obj.pose.bones["Hips_16"].location = (0, abs(s) * 0.022, 0)
        arm_obj.pose.bones["Hips_16"].rotation_euler = (0, 0, s * 0.06)
        arm_obj.pose.bones["Chest_8"].rotation_euler = (0.05, 0, -s * 0.08)
        arm_obj.pose.bones["Head_6"].rotation_euler = (-0.03, 0, s * 0.04)
        arm_obj.pose.bones["ThighL_12"].rotation_euler = (s * 0.42, 0, 0)
        arm_obj.pose.bones["ShinL_11"].rotation_euler = (max(0.0, -c) * 0.55, 0, 0)
        arm_obj.pose.bones["ThighR_15"].rotation_euler = (-s * 0.42, 0, 0)
        arm_obj.pose.bones["ShinR_14"].rotation_euler = (max(0.0, c) * 0.55, 0, 0)
        arm_obj.pose.bones["ArmL_2"].rotation_euler = (-s * 0.36, 0, 0)
        arm_obj.pose.bones["ForeL_1"].rotation_euler = (-0.25 - max(0.0, s) * 0.2, 0, 0)
        arm_obj.pose.bones["ArmR_5"].rotation_euler = (s * 0.36, 0, 0)
        arm_obj.pose.bones["ForeR_4"].rotation_euler = (-0.25 - max(0.0, -s) * 0.2, 0, 0)

    def pose_run(t):
        ph = 2.0 * math.pi * t
        s = math.sin(ph)
        c = math.cos(ph)
        arm_obj.pose.bones["Hips_16"].location = (0, abs(s) * 0.043, 0)
        arm_obj.pose.bones["Spine_9"].rotation_euler = (0.14, 0, 0)
        arm_obj.pose.bones["Chest_8"].rotation_euler = (0.12, 0, -s * 0.14)
        arm_obj.pose.bones["Head_6"].rotation_euler = (-0.18, 0, s * 0.08)
        arm_obj.pose.bones["ThighL_12"].rotation_euler = (s * 0.72, 0, 0)
        arm_obj.pose.bones["ShinL_11"].rotation_euler = (max(0.0, -c) * 0.95 + 0.15, 0, 0)
        arm_obj.pose.bones["ThighR_15"].rotation_euler = (-s * 0.72, 0, 0)
        arm_obj.pose.bones["ShinR_14"].rotation_euler = (max(0.0, c) * 0.95 + 0.15, 0, 0)
        arm_obj.pose.bones["ArmL_2"].rotation_euler = (-s * 0.68, 0, 0.08)
        arm_obj.pose.bones["ForeL_1"].rotation_euler = (-0.96, 0, 0)
        arm_obj.pose.bones["ArmR_5"].rotation_euler = (s * 0.68, 0, -0.08)
        arm_obj.pose.bones["ForeR_4"].rotation_euler = (-0.96, 0, 0)

    def pose_jump(t):
        # Smooth airborne arc with knee tuck
        arc = math.sin(math.pi * t)
        arm_obj.pose.bones["Hips_16"].location = (0, -0.035 * (1 - arc), 0)
        arm_obj.pose.bones["Spine_9"].rotation_euler = (0.12 * (1.0 - arc), 0, 0)
        arm_obj.pose.bones["ThighL_12"].rotation_euler = (-0.55 * arc - 0.25, 0, 0)
        arm_obj.pose.bones["ShinL_11"].rotation_euler = (0.85 * arc + 0.35, 0, 0)
        arm_obj.pose.bones["ThighR_15"].rotation_euler = (-0.35 * arc - 0.20, 0, 0)
        arm_obj.pose.bones["ShinR_14"].rotation_euler = (0.65 * arc + 0.30, 0, 0)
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
    for base in (True, False):
        stem = "avatar_" + gender if base else kit_name
        for obj in modular_meshes:
            hidden = obj.name.startswith("Base_") != base
            obj.hide_render = hidden
            obj.hide_set(hidden)
        bpy.ops.export_scene.gltf(
            filepath=os.path.join(os.path.dirname(OUT_GLB), stem + ".glb"),
            use_visible=True,
            export_format="GLB",
            export_animations=True,
            export_skins=True,
        )
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, kit_name + ".blend"))

    # Add studio lighting and backdrop only after the game export.
    os.makedirs(os.path.dirname(OUT_PREVIEW), exist_ok=True)
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.04
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 3
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (0.42, 0.39, 0.37)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    for pos, power, size in [((-2, -3, 3), 145, 2), ((2, -2, 2), 95, 2), ((1, 1, 3), 190, 1.8)]:
        bpy.ops.object.light_add(type="AREA", location=pos)
        light = bpy.context.object
        light.data.energy = power
        light.data.shape = "DISK"
        light.data.size = size
        light.rotation_euler = (Vector((0, 0, 1)) - light.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0.002))
    ground = bpy.context.object
    ground.data.materials.append(bpy.data.materials.new("Backdrop"))
    ground.data.materials[0].diffuse_color = (0.4, 0.33, 0.28, 1)
    cam_obj.location = (0, -6, 1.45)
    cam_obj.rotation_euler = Vector((0, 6, -0.52)).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x = 680
    scene.render.resolution_y = 1080

    for base in (False, True):
        for obj in modular_meshes:
            obj.hide_render = obj.name.startswith("Base_") != base
        stem = "avatar_" + gender if base else kit_name
        scene.render.filepath = (
            OUT_PREVIEW if stem == "kolam_character" else os.path.join(ROOT, stem + ".png")
        )
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    build_kolam_character()
    build_kolam_character(True)
