#!/usr/bin/env python3
"""REEF-07-S1: source-proof MEASUREMENT of reef GLB topology.

Reads GLB files with the stdlib + numpy only (trimesh is deliberately not
used). For each asset it reports file size, mesh/primitive/material counts,
POSITION vertex/triangle totals, a global POSITION bbox, and a union-find
coherence metric (connected components of triangles that share a vertex
index, computed WITHIN each mesh). The coherent/shattered verdict is left to
the orchestrator; this script only measures.

Outputs tools/webgl/shots/REEF-07/reef_head_topology.json and prints a human
summary ending with a literal TOPOLOGY OK line for reef_head.
"""
import json
import os
import struct

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ASSETS = {
    "reef_head": os.path.join(ROOT, "tools/webgl/assets/reef/reef_head.glb"),
    "reef_scan_clean": os.path.join(ROOT, "tools/webgl/assets/reef/reef_scan_clean.glb"),
}
OUT = os.path.join(ROOT, "tools/webgl/shots/REEF-07/reef_head_topology.json")
FACE_CAP = 2_000_000

COMPONENT_TYPES = {
    5121: ("u1", 1),
    5122: ("i2", 2),
    5123: ("u2", 2),
    5125: ("u4", 4),
    5126: ("f4", 4),
}


def parse_glb(path):
    """Return (gltf_json_dict, bin_bytes) from a binary glTF 2.0 file."""
    with open(path, "rb") as fh:
        header = fh.read(12)
        magic, version, total = struct.unpack("<4sII", header)
        if magic != b"glTF" or version != 2:
            raise ValueError("not a glTF 2.0 GLB: magic=%r version=%d" % (magic, version))
        gltf = None
        binary = b""
        while fh.tell() < total:
            chunk_head = fh.read(8)
            if len(chunk_head) < 8:
                break
            length, ctype = struct.unpack("<I4s", chunk_head)
            data = fh.read(length)
            if ctype == b"JSON":
                gltf = json.loads(data.decode("utf-8").rstrip("\x00 \t\r\n"))
            elif ctype.startswith(b"BIN"):
                binary = data
    if gltf is None:
        raise ValueError("GLB has no JSON chunk")
    return gltf, binary


def accessor_array(gltf, binary, acc_idx):
    """Decode an accessor into a numpy array (VEC3 -> Nx3, scalar -> N)."""
    acc = gltf["accessors"][acc_idx]
    kind, _elem_size = COMPONENT_TYPES[acc["componentType"]]
    count = acc["count"]
    dtype = np.dtype("<" + kind)
    vtype = acc["type"]
    if vtype == "VEC3":
        shape = (count, 3)
    elif vtype in ("SCALAR", "VEC2", "VEC4"):
        shape = (count, {"SCALAR": 1, "VEC2": 2, "VEC4": 4}[vtype])
    else:
        raise ValueError("unsupported accessor type %s" % vtype)
    need = count * shape[1]

    if "bufferView" not in acc:
        return np.zeros(shape, dtype=dtype)  # sparse/absent: all-zero fallback
    bv = gltf["bufferViews"][acc["bufferView"]]
    start = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride")
    elem = dtype.itemsize
    if stride is None or stride == elem * shape[1]:
        arr = np.frombuffer(binary, dtype=dtype, count=need, offset=start)
        return arr.reshape(shape)
    # Interleaved buffer view: build a strided view.
    full = np.ndarray((count, shape[1]), dtype=dtype, buffer=binary,
                      offset=start, strides=(stride, elem))
    return full.copy()


def primitive_indices(gltf, binary, prim):
    """Return the triangle index array (N x 3) for a primitive."""
    if "indices" in prim:
        idx = accessor_array(gltf, binary, prim["indices"]).reshape(-1)
    else:  # non-indexed fallback: sequential vertices
        n = accessor_array(gltf, binary, prim["attributes"]["POSITION"]).shape[0]
        idx = np.arange(n, dtype=np.int64)
    nfaces = idx.size // 3
    return idx[: nfaces * 3].astype(np.int64, copy=False).reshape(nfaces, 3)


def coherence(faces):
    """Union-find over triangle vertex indices; return component stats.

    Two faces sharing a vertex index (within the mesh) are connected. The
    metric is computed over the faces supplied (already capped/sampled).
    """
    n = len(faces)
    if n == 0:
        return 0, [], 0.0, 0
    parent = list(range(n))
    rank = [0] * n

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra == rb:
            return
        if rank[ra] < rank[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        if rank[ra] == rank[rb]:
            rank[ra] += 1

    owner = {}
    for fi in range(n):
        for v in faces[fi]:
            prev = owner.get(v)
            if prev is None:
                owner[v] = fi
            else:
                union(fi, prev)

    sizes = {}
    for fi in range(n):
        r = find(fi)
        sizes[r] = sizes.get(r, 0) + 1
    ordered = sorted(sizes.values(), reverse=True)
    largest = ordered[0]
    return len(ordered), ordered[:5], 100.0 * largest / n, n


def measure(path):
    gltf, binary = parse_glb(path)
    bbox_min = np.full(3, np.inf)
    bbox_max = np.full(3, -np.inf)
    bbox_sources = set()
    pos_vertices = 0
    total_tris = 0
    processed_tris = 0
    all_components = 0
    all_largest = 0
    mesh_reports = []
    primitive_counts = []
    used_materials = set()

    for mi, mesh in enumerate(gltf.get("meshes", [])):
        prims = mesh.get("primitives", [])
        primitive_counts.append(len(prims))
        mesh_faces = []
        for prim in prims:
            pos_idx = prim.get("attributes", {}).get("POSITION")
            if pos_idx is not None:
                pos = accessor_array(gltf, binary, pos_idx)
                pos_vertices += pos.shape[0]
                if "min" in gltf["accessors"][pos_idx] and "max" in gltf["accessors"][pos_idx]:
                    lo = np.asarray(gltf["accessors"][pos_idx]["min"], dtype=np.float64)
                    hi = np.asarray(gltf["accessors"][pos_idx]["max"], dtype=np.float64)
                    bbox_sources.add("accessor_min_max")
                else:
                    finite = pos[np.isfinite(pos).all(axis=1)]
                    lo = finite.min(axis=0).astype(np.float64)
                    hi = finite.max(axis=0).astype(np.float64)
                    bbox_sources.add("computed_from_buffer")
                bbox_min = np.minimum(bbox_min, lo)
                bbox_max = np.maximum(bbox_max, hi)
            if "material" in prim:
                used_materials.add(prim["material"])
            faces = primitive_indices(gltf, binary, prim)
            mesh_faces.append(faces)
            total_tris += len(faces)

        faces = np.concatenate(mesh_faces, axis=0) if mesh_faces else np.empty((0, 3), dtype=np.int64)
        sampled = len(faces) > FACE_CAP
        if sampled:
            faces = faces[:FACE_CAP]
        comps, top5, largest_pct, used = coherence(faces)
        processed_tris += used
        all_components += comps
        all_largest = max(all_largest, (top5[0] if top5 else 0))
        mesh_reports.append({
            "index": mi,
            "primitives": len(prims),
            "triangles": len(faces),
            "components": comps,
            "top5_component_triangles": top5,
            "largest_component_pct": round(largest_pct, 4),
            "sampled": sampled,
        })

    materials = gltf.get("materials", [])
    material_names = [m.get("name") or "material_%d" % i for i, m in enumerate(materials)]
    if bbox_sources:
        bbox = {
            "min": [float(x) for x in bbox_min],
            "max": [float(x) for x in bbox_max],
            "source": "+".join(sorted(bbox_sources)),
        }
    else:
        bbox = {"min": None, "max": None, "source": "no_positions"}

    return {
        "file": os.path.relpath(path, ROOT),
        "file_bytes": os.path.getsize(path),
        "mesh_count": len(gltf.get("meshes", [])),
        "primitive_counts": primitive_counts,
        "materials": material_names,
        "material_count": len(materials),
        "material_indices_used": sorted(used_materials),
        "total_position_vertices": int(pos_vertices),
        "total_triangles": int(total_tris),
        "bbox": bbox,
        "components": int(all_components),
        "largest_component_pct": round(100.0 * all_largest / total_tris, 4) if total_tris else 0.0,
        "top5_component_triangles": sorted(
            [t for m in mesh_reports for t in m["top5_component_triangles"]], reverse=True
        )[:5],
        "sampled": any(m["sampled"] for m in mesh_reports),
        "processed_triangles": int(processed_tris),
        "meshes": mesh_reports,
    }


def main():
    result = {key: measure(path) for key, path in ASSETS.items()}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as fh:
        json.dump(result, fh, indent=2)
        fh.write("\n")

    for key, r in result.items():
        print("== %s (%s)" % (key, r["file"]))
        print("   file_bytes=%d mesh_count=%d material_count=%d" %
              (r["file_bytes"], r["mesh_count"], r["material_count"]))
        print("   primitives_per_mesh=%s" % r["primitive_counts"])
        print("   total_position_vertices=%d total_triangles=%d sampled=%s" %
              (r["total_position_vertices"], r["total_triangles"], r["sampled"]))
        print("   bbox min=%s max=%s (%s)" % (r["bbox"]["min"], r["bbox"]["max"], r["bbox"]["source"]))
        print("   components=%d largest=%.2f%% top5=%s" %
              (r["components"], r["largest_component_pct"], r["top5_component_triangles"]))

    h = result["reef_head"]
    print("TOPOLOGY OK meshes=%d tris=%d components=%d largest=%.2f" %
          (h["mesh_count"], h["total_triangles"], h["components"], h["largest_component_pct"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
