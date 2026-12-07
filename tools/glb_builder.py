#!/usr/bin/env python3
"""
Clean glTF 2.0 (.glb) binary exporter with embedded PBR textures (Albedo, Normal, MetallicRoughness),
smooth normals, cylindrical/box/planar UV mapping, and multi-node hierarchy support.
"""

import json
import math
import os
import struct
import io
import numpy as np
from PIL import Image


class MeshBuilder:
    def __init__(self):
        self.positions = []
        self.normals = []
        self.uvs = []
        self.indices = []

    def add_triangle(self, p0, p1, p2, n0=None, n1=None, n2=None, uv0=(0, 0), uv1=(1, 0), uv2=(1, 1)):
        base = len(self.positions)
        if n0 is None:
            e1 = np.subtract(p1, p0)
            e2 = np.subtract(p2, p0)
            fn = np.cross(e1, e2)
            l = np.linalg.norm(fn)
            fn = (fn / l) if l > 1e-8 else np.array([0.0, 1.0, 0.0])
            n0 = n1 = n2 = fn
        for p, n, uv in ((p0, n0, uv0), (p1, n1, uv1), (p2, n2, uv2)):
            self.positions.append([float(p[0]), float(p[1]), float(p[2])])
            self.normals.append([float(n[0]), float(n[1]), float(n[2])])
            self.uvs.append([float(uv[0]), float(uv[1])])
        self.indices.extend([base, base + 1, base + 2])

    def add_quad(self, p0, p1, p2, p3, uv_scale=(1.0, 1.0), flip=False):
        # p0 -> p1 -> p2 -> p3 CCW
        if flip:
            p1, p3 = p3, p1
        e1 = np.subtract(p1, p0)
        e2 = np.subtract(p2, p0)
        fn = np.cross(e1, e2)
        l = np.linalg.norm(fn)
        fn = (fn / l) if l > 1e-8 else np.array([0.0, 1.0, 0.0])
        u, v = uv_scale
        self.add_triangle(p0, p1, p2, fn, fn, fn, (0, 0), (u, 0), (u, v))
        self.add_triangle(p0, p2, p3, fn, fn, fn, (0, 0), (u, v), (0, v))

    def add_box(self, cx, cy, cz, sx, sy, sz, rot_y=0.0, uv_tile=0.25):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        c, s = math.cos(rot_y), math.sin(rot_y)

        def xf(lx, ly, lz):
            return (cx + lx * c + lz * s, cy + ly, cz - lx * s + lz * c)

        # 6 faces outward CCW
        v000 = xf(-hx, -hy, -hz)
        v100 = xf(hx, -hy, -hz)
        v110 = xf(hx, hy, -hz)
        v010 = xf(-hx, hy, -hz)
        v001 = xf(-hx, -hy, hz)
        v101 = xf(hx, -hy, hz)
        v111 = xf(hx, hy, hz)
        v011 = xf(-hx, hy, hz)

        self.add_quad(v001, v101, v111, v011, (sx * uv_tile, sy * uv_tile))  # +Z
        self.add_quad(v100, v000, v010, v110, (sx * uv_tile, sy * uv_tile))  # -Z
        self.add_quad(v101, v100, v110, v111, (sz * uv_tile, sy * uv_tile))  # +X
        self.add_quad(v000, v001, v011, v010, (sz * uv_tile, sy * uv_tile))  # -X
        self.add_quad(v011, v111, v110, v010, (sx * uv_tile, sz * uv_tile))  # +Y
        self.add_quad(v000, v100, v101, v001, (sx * uv_tile, sz * uv_tile))  # -Y

    def add_tapered_prism(self, cx, cy, cz, w0, d0, w1, d1, h, rot_y=0.0, uv_tile=0.2):
        """Frustum / tapered block (great for Kandyan roofs, fort bastions, ramps, towers)."""
        c, s = math.cos(rot_y), math.sin(rot_y)

        def xf(lx, ly, lz):
            return (cx + lx * c + lz * s, cy + ly, cz - lx * s + lz * c)

        hw0, hd0 = w0 * 0.5, d0 * 0.5
        hw1, hd1 = w1 * 0.5, d1 * 0.5
        b0 = xf(-hw0, 0, -hd0)
        b1 = xf(hw0, 0, -hd0)
        b2 = xf(hw0, 0, hd0)
        b3 = xf(-hw0, 0, hd0)
        t0 = xf(-hw1, h, -hd1)
        t1 = xf(hw1, h, -hd1)
        t2 = xf(hw1, h, hd1)
        t3 = xf(-hw1, h, hd1)

        self.add_quad(b3, b2, t2, t3, (w0 * uv_tile, h * uv_tile))
        self.add_quad(b1, b0, t0, t1, (w0 * uv_tile, h * uv_tile))
        self.add_quad(b2, b1, t1, t2, (d0 * uv_tile, h * uv_tile))
        self.add_quad(b0, b3, t3, t0, (d0 * uv_tile, h * uv_tile))
        self.add_quad(t3, t2, t1, t0, (w1 * uv_tile, d1 * uv_tile))
        self.add_quad(b0, b1, b2, b3, (w0 * uv_tile, d0 * uv_tile))

    def add_lathe(self, cx, cy, cz, profile, segments=20, uv_scale=(1.0, 1.0), rot_y=0.0, axis="y"):
        """
        Smooth revolved surface around Y (or Z/X) axis.
        profile: list of (radius, y_offset) from bottom to top.
        """
        rings = []
        n_prof = len(profile)
        # Compute 2D tangent normals along profile
        prof_normals = []
        for i in range(n_prof):
            r0, y0 = profile[max(0, i - 1)]
            r1, y1 = profile[min(n_prof - 1, i + 1)]
            dr, dy = r1 - r0, y1 - y0
            nr, ny = dy, -dr
            l = math.hypot(nr, ny)
            if l < 1e-6:
                nr, ny = 1.0, 0.0
            else:
                nr, ny = nr / l, ny / l
            prof_normals.append((nr, ny))

        cy_cos, cy_sin = math.cos(rot_y), math.sin(rot_y)
        for j in range(segments + 1):
            ang = (j / segments) * 2.0 * math.pi
            ca, sa = math.cos(ang), math.sin(ang)
            u = (j / segments) * uv_scale[0]
            ring = []
            for i, (rad, py) in enumerate(profile):
                v = (i / max(1, n_prof - 1)) * uv_scale[1]
                nr, ny = prof_normals[i]
                if axis == "y":
                    lx, ly, lz = rad * ca, py, rad * sa
                    nx, nny, nz = nr * ca, ny, nr * sa
                elif axis == "z":
                    lx, ly, lz = rad * ca, rad * sa, py
                    nx, nny, nz = nr * ca, nr * sa, ny
                else:  # x
                    lx, ly, lz = py, rad * sa, rad * ca
                    nx, nny, nz = ny, nr * sa, nr * ca

                wx = cx + lx * cy_cos + lz * cy_sin
                wy = cy + ly
                wz = cz - lx * cy_sin + lz * cy_cos
                wnx = nx * cy_cos + nz * cy_sin
                wny = nny
                wnz = -nx * cy_sin + nz * cy_cos
                idx = len(self.positions)
                self.positions.append([wx, wy, wz])
                self.normals.append([wnx, wny, wnz])
                self.uvs.append([u, v])
                ring.append(idx)
            rings.append(ring)

        for j in range(segments):
            for i in range(n_prof - 1):
                i00 = rings[j][i]
                i10 = rings[j + 1][i]
                i11 = rings[j + 1][i + 1]
                i01 = rings[j][i + 1]
                self.indices.extend([i00, i11, i10, i00, i01, i11])

    def add_clock_disc(self, cx, cy, cz, radius, rot_y=0.0):
        """Flat circular clock dial facing +Z (rotated by rot_y) with exact planar 0..1 UVs."""
        c, s = math.cos(rot_y), math.sin(rot_y)

        def xf(lx, ly, lz):
            return (cx + lx * c + lz * s, cy + ly, cz - lx * s + lz * c)

        fn = (s, 0.0, c)
        center_idx = len(self.positions)
        self.positions.append(list(xf(0, 0, 0)))
        self.normals.append(list(fn))
        self.uvs.append([0.5, 0.5])

        segs = 20
        ring = []
        for i in range(segs + 1):
            a = (i / segs) * 2.0 * math.pi
            ca, sa = math.cos(a), math.sin(a)
            idx = len(self.positions)
            self.positions.append(list(xf(ca * radius, sa * radius, 0)))
            self.normals.append(list(fn))
            self.uvs.append([0.5 + 0.48 * ca, 0.5 - 0.48 * sa])
            ring.append(idx)
        for i in range(segs):
            self.indices.extend([center_idx, ring[i], ring[i + 1]])

    def add_cylinder(self, cx, cy, cz, r_bot, r_top, height, segments=16, axis="y", rot_y=0.0, uv_scale=(1.0, 1.0), cap=True):
        prof = [(0.0001, 0.0), (r_bot, 0.0), (r_top, height), (0.0001, height)] if cap else [(r_bot, 0.0), (r_top, height)]
        self.add_lathe(cx, cy, cz, prof, segments=segments, uv_scale=uv_scale, rot_y=rot_y, axis=axis)

    def add_sphere(self, cx, cy, cz, rx, ry, rz, seg_u=16, seg_v=10):
        prof = []
        for i in range(seg_v + 1):
            t = -math.pi * 0.5 + (i / seg_v) * math.pi
            prof.append((max(0.0001, math.cos(t) * rx), math.sin(t) * ry))
        # Scale Z by rz/rx after or handle equal rx=rz
        start_v = len(self.positions)
        self.add_lathe(cx, cy, cz, prof, segments=seg_u)
        if abs(rz - rx) > 1e-4 and rx > 1e-5:
            scale_z = rz / rx
            for idx in range(start_v, len(self.positions)):
                dz = self.positions[idx][2] - cz
                self.positions[idx][2] = cz + dz * scale_z

    def add_arch_span(self, cx, cy, cz, span_w, height, depth, arch_r, rot_y=0.0, segs=10, uv_tile=0.2):
        """Creates an arched masonry bridge/gateway span with curved underside."""
        c, s = math.cos(rot_y), math.sin(rot_y)

        def xf(lx, ly, lz):
            return (cx + lx * c + lz * s, cy + ly, cz - lx * s + lz * c)

        hw = span_w * 0.5
        hd = depth * 0.5
        # Left & right piers + segmented arch lintel
        pier_w = max(0.4, hw - arch_r)
        self.add_box(*xf(-hw + pier_w * 0.5, height * 0.5, 0), pier_w, height, depth, rot_y=rot_y, uv_tile=uv_tile)
        self.add_box(*xf(hw - pier_w * 0.5, height * 0.5, 0), pier_w, height, depth, rot_y=rot_y, uv_tile=uv_tile)
        arch_base_y = max(0.5, height - arch_r - 1.2)
        if arch_base_y > 0.2:
            self.add_box(*xf(-hw + pier_w * 0.5, arch_base_y * 0.5, 0), pier_w, arch_base_y, depth, rot_y=rot_y, uv_tile=uv_tile)
        for i in range(segs):
            a0 = math.pi * (i / segs)
            a1 = math.pi * ((i + 1) / segs)
            x0 = -math.cos(a0) * arch_r
            y0 = arch_base_y + math.sin(a0) * arch_r
            x1 = -math.cos(a1) * arch_r
            y1 = arch_base_y + math.sin(a1) * arch_r
            top_y = height
            # Front & back spandrel quads + arch intrados underside
            f0 = xf(x0, y0, hd)
            f1 = xf(x1, y1, hd)
            f2 = xf(x1, top_y, hd)
            f3 = xf(x0, top_y, hd)
            b0 = xf(x0, y0, -hd)
            b1 = xf(x1, y1, -hd)
            b2 = xf(x1, top_y, -hd)
            b3 = xf(x0, top_y, -hd)
            self.add_quad(f0, f1, f2, f3, (0.6, 0.6))
            self.add_quad(b1, b0, b3, b2, (0.6, 0.6))
            self.add_quad(f3, f2, b2, b3, (0.6, depth * uv_tile))
            self.add_quad(b0, b1, f1, f0, (0.6, depth * uv_tile))

    def add_displaced_rock(self, cx, cy, cz, rx, ry, rz, seed=1, flat_top=True, seg_u=22, seg_v=12):
        """Organic layered monolith rock (for Sigiriya Lion Rock & Athugala Elephant Rock)."""
        rng = np.random.default_rng(seed)
        ph1, ph2, ph3 = rng.uniform(0, 6.28, 3)
        rings = []
        for iv in range(seg_v + 1):
            t = iv / seg_v
            y = t * ry
            # Steep monolith profile with slight overhang/stepped strata
            profile_r = 1.0 - 0.22 * (t ** 1.4) + 0.06 * math.sin(t * 14.0)
            if flat_top and t > 0.92:
                profile_r *= max(0.01, (1.0 - t) / 0.08)
            ring = []
            for iu in range(seg_u + 1):
                ang = (iu / seg_u) * 2.0 * math.pi
                bump = (
                    1.0
                    + 0.16 * math.sin(ang * 3.0 + ph1 + t * 2.0)
                    + 0.10 * math.cos(ang * 5.0 + ph2 - t * 3.5)
                    + 0.05 * math.sin(ang * 9.0 + ph3 + t * 7.0)
                )
                r_eff = profile_r * bump
                px = cx + math.cos(ang) * rx * r_eff
                pz = cz + math.sin(ang) * rz * r_eff
                py = cy + y
                idx = len(self.positions)
                self.positions.append([px, py, pz])
                self.normals.append([0.0, 1.0, 0.0])  # recomputed below
                self.uvs.append([(iu / seg_u) * 4.0, t * 2.0])
                ring.append(idx)
            rings.append(ring)

        tris_start = len(self.indices)
        for iv in range(seg_v):
            for iu in range(seg_u):
                a = rings[iv][iu]
                b = rings[iv][iu + 1]
                c = rings[iv + 1][iu + 1]
                d = rings[iv + 1][iu]
                self.indices.extend([a, c, b, a, d, c])
        self._recompute_smooth_normals(rings[0][0], len(self.positions), tris_start)

    def _recompute_smooth_normals(self, v_start, v_end, idx_start):
        acc = np.zeros((v_end - v_start, 3), dtype=np.float32)
        pos = np.array(self.positions, dtype=np.float32)
        for k in range(idx_start, len(self.indices), 3):
            i0, i1, i2 = self.indices[k], self.indices[k + 1], self.indices[k + 2]
            e1 = pos[i1] - pos[i0]
            e2 = pos[i2] - pos[i0]
            n = np.cross(e1, e2)
            for idx in (i0, i1, i2):
                if v_start <= idx < v_end:
                    acc[idx - v_start] += n
        for idx in range(v_start, v_end):
            n = acc[idx - v_start]
            l = np.linalg.norm(n)
            self.normals[idx] = (n / l).tolist() if l > 1e-6 else [0.0, 1.0, 0.0]


class GLBScene:
    def __init__(self, tex_dir: str):
        self.tex_dir = tex_dir
        self.materials = []
        self.mat_map = {}
        self.images = []
        self.image_map = {}
        self.textures = []
        self.nodes = []
        self.meshes = []
        self.root_children = []

    def _add_image_bytes(self, key: str, png_bytes: bytes) -> int:
        if key in self.image_map:
            return self.image_map[key]
        idx = len(self.images)
        self.images.append({"bytes": png_bytes, "mimeType": "image/png"})
        self.image_map[key] = idx
        return idx

    def _load_texture(self, filename: str, is_rough: bool = False) -> int:
        if is_rough and filename.endswith("_rough.png"):
            mr_name = filename.replace("_rough.png", "_mr.png")
            if os.path.exists(os.path.join(self.tex_dir, mr_name)):
                filename = mr_name
        key = filename
        if key in self.image_map:
            img_idx = self.image_map[key]
        else:
            img_idx = len(self.images)
            self.images.append({"filename": filename})
            self.image_map[key] = img_idx

        tex_idx = len(self.textures)
        self.textures.append({"source": img_idx, "sampler": 0})
        return tex_idx

    def add_pbr_material(self, name: str, albedo_file: str = None, normal_file: str = None, rough_file: str = None,
                         base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.05, roughness=0.75,
                         emissive=None, double_sided=False) -> int:
        if name in self.mat_map:
            return self.mat_map[name]
        pbr = {
            "baseColorFactor": [float(c) for c in base_color],
            "metallicFactor": float(metallic),
            "roughnessFactor": float(roughness),
        }
        if albedo_file:
            pbr["baseColorTexture"] = {"index": self._load_texture(albedo_file, is_rough=False)}
        if rough_file:
            pbr["metallicRoughnessTexture"] = {"index": self._load_texture(rough_file, is_rough=True)}
        mat = {"name": name, "pbrMetallicRoughness": pbr, "doubleSided": bool(double_sided)}
        if normal_file:
            mat["normalTexture"] = {"index": self._load_texture(normal_file, is_rough=False), "scale": 1.0}
        if emissive:
            mat["emissiveFactor"] = [float(emissive[0]), float(emissive[1]), float(emissive[2])]
        idx = len(self.materials)
        self.materials.append(mat)
        self.mat_map[name] = idx
        return idx

    def add_mesh_node(self, name: str, parts: list, translation=(0.0, 0.0, 0.0), parent_idx: int = None) -> int:
        """parts: list of (MeshBuilder, mat_idx)"""
        mesh_idx = len(self.meshes)
        self.meshes.append({"name": name, "parts": [(mb, mi) for mb, mi in parts if len(mb.indices) > 0]})
        node_idx = len(self.nodes)
        node = {"name": name, "mesh": mesh_idx}
        if any(abs(v) > 1e-5 for v in translation):
            node["translation"] = [float(translation[0]), float(translation[1]), float(translation[2])]
        self.nodes.append(node)
        if parent_idx is None:
            self.root_children.append(node_idx)
        else:
            self.nodes[parent_idx].setdefault("children", []).append(node_idx)
        return node_idx

    def save_gltf(self, out_gltf_path: str, tex_rel_prefix: str = "../textures"):
        os.makedirs(os.path.dirname(out_gltf_path), exist_ok=True)
        bin_name = os.path.basename(out_gltf_path).rsplit(".", 1)[0] + ".bin"
        bin_path = os.path.join(os.path.dirname(out_gltf_path), bin_name)
        bin_buf = bytearray()
        buffer_views = []
        accessors = []

        def push_bytes(raw: bytes, target: int = None) -> int:
            while len(bin_buf) % 4 != 0:
                bin_buf.append(0)
            offset = len(bin_buf)
            bin_buf.extend(raw)
            bv = {"buffer": 0, "byteOffset": offset, "byteLength": len(raw)}
            if target is not None:
                bv["target"] = target
            idx = len(buffer_views)
            buffer_views.append(bv)
            return idx

        gltf_images = [{"uri": f"{tex_rel_prefix}/{img['filename']}"} for img in self.images]

        gltf_meshes = []
        for m in self.meshes:
            prims = []
            for mb, mat_idx in m["parts"]:
                pos = np.array(mb.positions, dtype=np.float32)
                nrm = np.array(mb.normals, dtype=np.float32)
                uv = np.array(mb.uvs, dtype=np.float32)
                ind = np.array(mb.indices, dtype=np.uint32)

                pos_bv = push_bytes(pos.tobytes(), 34962)
                nrm_bv = push_bytes(nrm.tobytes(), 34962)
                uv_bv = push_bytes(uv.tobytes(), 34962)
                ind_bv = push_bytes(ind.tobytes(), 34963)

                pmin = pos.min(axis=0).tolist()
                pmax = pos.max(axis=0).tolist()

                pos_acc = len(accessors)
                accessors.append({"bufferView": pos_bv, "componentType": 5126, "count": len(pos), "type": "VEC3", "min": pmin, "max": pmax})
                nrm_acc = len(accessors)
                accessors.append({"bufferView": nrm_bv, "componentType": 5126, "count": len(nrm), "type": "VEC3"})
                uv_acc = len(accessors)
                accessors.append({"bufferView": uv_bv, "componentType": 5126, "count": len(uv), "type": "VEC2"})
                ind_acc = len(accessors)
                accessors.append({"bufferView": ind_bv, "componentType": 5125, "count": len(ind), "type": "SCALAR"})

                prims.append({
                    "attributes": {"POSITION": pos_acc, "NORMAL": nrm_acc, "TEXCOORD_0": uv_acc},
                    "indices": ind_acc,
                    "material": mat_idx,
                })
            gltf_meshes.append({"name": m["name"], "primitives": prims})

        while len(bin_buf) % 4 != 0:
            bin_buf.append(0)

        with open(bin_path, "wb") as bf:
            bf.write(bin_buf)

        gltf = {
            "asset": {"version": "2.0", "generator": "Mulleriya-GLTF-Builder"},
            "scene": 0,
            "scenes": [{"nodes": self.root_children}],
            "nodes": self.nodes,
            "meshes": gltf_meshes,
            "materials": self.materials,
            "textures": self.textures,
            "images": gltf_images,
            "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}],
            "accessors": accessors,
            "bufferViews": buffer_views,
            "buffers": [{"uri": bin_name, "byteLength": len(bin_buf)}],
        }
        if not gltf["textures"]:
            del gltf["textures"]
            del gltf["images"]
            del gltf["samplers"]

        with open(out_gltf_path, "w", encoding="utf-8") as gf:
            json.dump(gltf, gf, separators=(",", ":"))
