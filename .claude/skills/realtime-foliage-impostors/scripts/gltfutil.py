#!/usr/bin/env python3
"""Minimal pure-Python glTF 2.0 loader shared by the model checkers.

Supports .gltf (external or data-URI buffers) and .glb, node TRS/matrix
hierarchies, indexed and non-indexed triangle/strip/fan primitives,
normalized integer attributes, and base-colour texture sampling at each
triangle's UV centroid. Skins and animations are ignored (bind pose);
sparse accessors are rejected with a clear error. Units are metres,
+Y up, matching glTF and Raylib.

load_model(path) -> dict with:
    generator   asset.generator string ("" if absent)
    positions   (N,3) float64 world-space vertices (per-primitive copies)
    triangles   (M,3,3) float64 world-space triangle corners
    colors      (M,3) float64 0..1 per-triangle base colour
    bounds_min / bounds_max / tri_count / vert_count / warnings
"""
import base64
import io
import json
import os
import struct

import numpy as np
from PIL import Image

_COMP = {5120: ("b", True), 5121: ("B", True), 5122: ("h", True),
         5123: ("H", True), 5125: ("I", False), 5126: ("f", False)}
_NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4,
          "MAT2": 4, "MAT3": 9, "MAT4": 16}


class GltfError(ValueError):
    pass


def _read_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    if len(data) < 20 or data[:4] != b"glTF":
        raise GltfError(f"{path}: not a GLB file")
    _version, _length = struct.unpack_from("<II", data, 4)
    off = 12
    gltf, binary = None, b""
    while off + 8 <= len(data):
        clen, ctype = struct.unpack_from("<I4s", data, off)
        chunk = data[off + 8:off + 8 + clen]
        if ctype == b"JSON":
            gltf = json.loads(chunk.decode("utf-8"))
        elif ctype == b"BIN\x00":
            binary = chunk
        off += 8 + clen
    if gltf is None:
        raise GltfError(f"{path}: GLB has no JSON chunk")
    return gltf, binary


def _buffer_bytes(gltf, index, base_dir, glb_binary):
    buf = gltf.get("buffers", [])[index]
    uri = buf.get("uri")
    if uri is None:
        return glb_binary
    if uri.startswith("data:"):
        return base64.b64decode(uri.split(",", 1)[1])
    with open(os.path.join(base_dir, uri), "rb") as f:
        return f.read()


def _accessor(gltf, buffers, index):
    acc = gltf["accessors"][index]
    if "sparse" in acc:
        raise GltfError("sparse accessors are not supported")
    fmt, can_norm = _COMP[acc["componentType"]]
    n = _NCOMP[acc["type"]]
    bv = gltf["bufferViews"][acc["bufferView"]]
    data = buffers[bv.get("buffer", 0)]
    size = struct.calcsize(fmt)
    stride = bv.get("byteStride", size * n)
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    raw = np.frombuffer(data, dtype=np.uint8)
    # Strided view without copying element by element.
    span = stride * (acc["count"] - 1) + size * n if acc["count"] else 0
    block = raw[off:off + span]
    if stride == size * n:
        arr = np.frombuffer(block.tobytes(),
                            dtype=np.dtype(fmt)).reshape(acc["count"], n)
    else:
        rows = np.lib.stride_tricks.as_strided(
            block, shape=(acc["count"], size * n),
            strides=(stride, 1))
        arr = np.frombuffer(np.ascontiguousarray(rows).tobytes(),
                            dtype=np.dtype(fmt)).reshape(acc["count"], n)
    arr = arr.astype(np.float64)
    if acc.get("normalized") and can_norm:
        maxv = {"b": 127, "B": 255, "h": 32767, "H": 65535}[fmt]
        arr = np.clip(arr / maxv, -1.0, 1.0)
    return arr


def _node_matrix(node):
    if "matrix" in node:
        return np.array(node["matrix"], dtype=np.float64).reshape(4, 4).T
    m = np.eye(4)
    t = node.get("translation", [0, 0, 0])
    r = node.get("rotation", [0, 0, 0, 1])
    s = node.get("scale", [1, 1, 1])
    x, y, z, w = r
    rot = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])
    m[:3, :3] = rot @ np.diag(s)
    m[:3, 3] = t
    return m


def _load_image(gltf, buffers, index, base_dir, cache):
    if index in cache:
        return cache[index]
    img = gltf["images"][index]
    try:
        if "bufferView" in img:
            bv = gltf["bufferViews"][img["bufferView"]]
            data = buffers[bv.get("buffer", 0)]
            start = bv.get("byteOffset", 0)
            raw = data[start:start + bv["byteLength"]]
            pil = Image.open(io.BytesIO(raw)).convert("RGB")
        elif img.get("uri", "").startswith("data:"):
            raw = base64.b64decode(img["uri"].split(",", 1)[1])
            pil = Image.open(io.BytesIO(raw)).convert("RGB")
        else:
            pil = Image.open(os.path.join(base_dir, img["uri"])) \
                .convert("RGB")
        arr = np.asarray(pil, dtype=np.float64) / 255.0
    except Exception:
        arr = None
    cache[index] = arr
    return arr


def _tri_indices(prim, count, gltf, buffers):
    if "indices" in prim:
        idx = _accessor(gltf, buffers, prim["indices"]).reshape(-1) \
            .astype(np.int64)
    else:
        idx = np.arange(count, dtype=np.int64)
    mode = prim.get("mode", 4)
    if mode == 4:
        return idx[:len(idx) // 3 * 3].reshape(-1, 3)
    if mode == 5:  # triangle strip
        tris = []
        for i in range(len(idx) - 2):
            a, b, c = idx[i], idx[i + 1], idx[i + 2]
            tris.append((a, b, c) if i % 2 == 0 else (b, a, c))
        return np.array(tris, dtype=np.int64).reshape(-1, 3)
    if mode == 6:  # triangle fan
        return np.array([(idx[0], idx[i], idx[i + 1])
                         for i in range(1, len(idx) - 1)],
                        dtype=np.int64).reshape(-1, 3)
    raise GltfError(f"primitive mode {mode} is not triangles")


def load_model(path):
    ext = os.path.splitext(path)[1].lower()
    base_dir = os.path.dirname(os.path.abspath(path))
    glb_binary = b""
    if ext == ".glb":
        gltf, glb_binary = _read_glb(path)
    elif ext == ".gltf":
        with open(path, encoding="utf-8") as f:
            gltf = json.load(f)
    else:
        raise GltfError(f"{path}: expected .gltf or .glb")
    buffers = [_buffer_bytes(gltf, i, base_dir, glb_binary)
               for i in range(len(gltf.get("buffers", [])))]
    warnings = []
    if gltf.get("skins") or gltf.get("animations"):
        warnings.append("skins/animations ignored; bind pose measured")
    img_cache = {}
    all_pos, all_tris, all_colors = [], [], []
    stems = []

    def add_stems(world_pos, tris_idx, prim):
        """Connected components (or stem_id groups) as stem point sets."""
        stem_attr = None
        for key in ("_STEM_ID", "STEM_ID"):
            if key in prim.get("attributes", {}):
                stem_attr = _accessor(
                    gltf, buffers, prim["attributes"][key]).reshape(-1)
                break
        if stem_attr is not None:
            for sid in np.unique(stem_attr):
                pts = world_pos[stem_attr == sid]
                if len(pts) >= 4:
                    stems.append(pts)
            return
        parent = list(range(len(world_pos)))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        for tri in tris_idx:
            ra, rb, rc = find(tri[0]), find(tri[1]), find(tri[2])
            parent[rb] = ra
            parent[rc] = ra
        groups = {}
        for tri in tris_idx:
            groups.setdefault(find(tri[0]), set()).update(
                int(v) for v in tri)
        for idxs in groups.values():
            if len(idxs) >= 4:
                stems.append(world_pos[sorted(idxs)])

    def add_mesh(mesh_index, world):
        mesh = gltf["meshes"][mesh_index]
        for prim in mesh.get("primitives", []):
            pos = _accessor(gltf, buffers, prim["attributes"]["POSITION"])
            pos = pos[:, :3] if pos.shape[1] > 3 else pos
            world_pos = pos @ world[:3, :3].T + world[:3, 3]
            tris_idx = _tri_indices(prim, len(pos), gltf, buffers)
            if len(tris_idx) == 0:
                continue
            tris = world_pos[tris_idx]
            mat = {}
            if "material" in prim:
                mat = gltf.get("materials", [])[prim["material"]]
            pbr = mat.get("pbrMetallicRoughness", {})
            factor = np.array(pbr.get("baseColorFactor", [1, 1, 1, 1])[:3],
                              dtype=np.float64)
            colors = np.tile(factor, (len(tris), 1))
            tex_info = pbr.get("baseColorTexture")
            uv_attr = prim["attributes"].get("TEXCOORD_0")
            if tex_info is not None and uv_attr is not None:
                tex_index = gltf["textures"][tex_info["index"]] \
                    .get("source")
                tex = _load_image(gltf, buffers, tex_index, base_dir,
                                  img_cache) if tex_index is not None \
                    else None
                if tex is not None:
                    uv = _accessor(gltf, buffers, uv_attr)[:, :2]
                    cent = uv[tris_idx].mean(axis=1)
                    th, tw = tex.shape[:2]
                    px = np.clip((cent[:, 0] % 1.0) * tw, 0, tw - 1) \
                        .astype(int)
                    py = np.clip((cent[:, 1] % 1.0) * th, 0, th - 1) \
                        .astype(int)
                    colors = tex[py, px] * factor
                else:
                    warnings.append("base-colour texture could not load; "
                                    "using factor colour")
            all_pos.append(world_pos)
            all_tris.append(tris)
            all_colors.append(colors)
            add_stems(world_pos, tris_idx, prim)

    def walk(node_index, parent):
        node = gltf["nodes"][node_index]
        world = parent @ _node_matrix(node)
        if "mesh" in node:
            add_mesh(node["mesh"], world)
        for child in node.get("children", []):
            walk(child, world)

    scenes = gltf.get("scenes", [])
    roots = scenes[gltf.get("scene", 0)]["nodes"] if scenes \
        else list(range(len(gltf.get("nodes", []))))
    for root in roots:
        walk(root, np.eye(4))

    if not all_tris:
        raise GltfError(f"{path}: no triangle geometry found")
    positions = np.vstack(all_pos)
    triangles = np.vstack(all_tris)
    colors = np.vstack(all_colors)
    if not np.isfinite(positions).all():
        warnings.append("non-finite vertex coordinates present")
    return {
        "path": path,
        "generator": gltf.get("asset", {}).get("generator", ""),
        "positions": positions,
        "triangles": triangles,
        "colors": colors,
        "bounds_min": positions.min(axis=0),
        "bounds_max": positions.max(axis=0),
        "tri_count": int(len(triangles)),
        "vert_count": int(len(positions)),
        "mesh_count": len(gltf.get("meshes", [])),
        "material_count": len(gltf.get("materials", [])),
        "warnings": warnings,
        "stems": stems,
    }


def load_obj_bounds(path):
    """Vertex bounds and triangle count for a Wavefront .obj (bounds only)."""
    mins = np.full(3, np.inf)
    maxs = np.full(3, -np.inf)
    tris = 0
    verts = 0
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("v "):
                parts = line.split()
                if len(parts) >= 4:
                    p = np.array([float(parts[1]), float(parts[2]),
                                  float(parts[3])])
                    mins = np.minimum(mins, p)
                    maxs = np.maximum(maxs, p)
                    verts += 1
            elif line.startswith("f "):
                tris += max(0, len(line.split()) - 3)
    if verts == 0:
        raise GltfError(f"{path}: no vertices in .obj")
    return {"bounds_min": mins, "bounds_max": maxs, "tri_count": tris,
            "vert_count": verts, "generator": "", "warnings": []}
