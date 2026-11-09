"""Post-process a fish GLB for WebGL convention fixes (non-destructive test tool).

Can rotate mesh geometry 180° around Y (nose -Z <-> +Z) and/or invert the
swim-axis `s` stored in vertex COLOR_0.g (`fin_s`, 0 nose..1 tail), preserving
all other data. Used to produce a drop-in asset compatible with WebGL
`spec.flip=false` (no shader s-inversion, no +PI yaw) when validated.

Usage:
  python tools/webgl/fix_fish_glb.py <src.glb> <dst.glb> [--rot-y-180] [--flip-s]

Notes:
- Rotates POSITION and NORMAL accessors (VEC3 float). Leaves UV, indices,
  COLOR_0, materials, textures unchanged except `--flip-s` modifies COLOR_0.g.
- Operates on GLB 2.0 (JSON + BIN chunks). Backs up? writes dst only.
"""
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np


def read_glb(path):
    b = Path(path).read_bytes()
    if b[:4] != b"glTF":
        raise ValueError("not GLB")
    ver, length = struct.unpack_from("<II", b, 4)
    off = 12
    j = binchunk = None
    while off < len(b):
        clen, ctype = struct.unpack_from("<II", b, off)
        off += 8
        cdata = b[off : off + clen]
        off += clen
        if ctype == 0x4E4F534A:
            j = json.loads(cdata)
        elif ctype == 0x004E4942:
            binchunk = bytearray(cdata)
    return j, binchunk, b


def accessor_view(j, binchunk, acc_idx):
    acc = j["accessors"][acc_idx]
    bv = j["bufferViews"][acc["bufferView"]]
    base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    ctype = acc["componentType"]
    typ = acc["type"]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[typ]
    dtype = {
        5120: np.int8,
        5121: np.uint8,
        5122: np.int16,
        5123: np.uint16,
        5125: np.uint32,
        5126: np.float32,
    }[ctype]
    stride = bv.get("byteStride", 0) or (ncomp * np.dtype(dtype).itemsize)
    count = acc["count"]
    item = np.dtype(dtype).itemsize * ncomp
    if stride == item:
        arr = np.frombuffer(binchunk, dtype=dtype, count=count * ncomp, offset=base).copy()
        return arr.reshape(count, ncomp), acc, base, stride, dtype, ncomp
    rows = []
    for i in range(count):
        s = base + i * stride
        rows.append(np.frombuffer(binchunk, dtype=dtype, count=ncomp, offset=s))
    return np.array(rows), acc, base, stride, dtype, ncomp


def write_view(binchunk, base, stride, dtype, arr):
    arr = np.asarray(arr, dtype=dtype)
    count, ncomp = arr.shape
    item = np.dtype(dtype).itemsize * ncomp
    flat = arr.reshape(-1)
    if stride == item:
        binchunk[base : base + flat.nbytes] = flat.tobytes()
    else:
        for i in range(count):
            s = base + i * stride
            binchunk[s : s + item] = flat[i * ncomp : (i + 1) * ncomp].tobytes()


def rot_y_180_vec3(v):
    v = v.copy()
    v[:, 0] = -v[:, 0]
    v[:, 2] = -v[:, 2]
    return v


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        print(__doc__)
        return 2
    src, dst = args[0], args[1]
    do_rot = "--rot-y-180" in args
    do_flip_s = "--flip-s" in args
    j, binchunk, raw = read_glb(src)

    touched = []
    for mi, mesh in enumerate(j.get("meshes", [])):
        for pi, prim in enumerate(mesh.get("primitives", [])):
            attrs = prim.get("attributes", {})
            if do_rot and "POSITION" in attrs:
                arr, acc, base, stride, dtype, ncomp = accessor_view(j, binchunk, attrs["POSITION"])
                arr2 = rot_y_180_vec3(arr.astype(np.float64)).astype(dtype)
                write_view(binchunk, base, stride, dtype, arr2)
                # update min/max if present
                if "min" in acc and "max" in acc and ncomp == 3:
                    mn = arr2.min(axis=0)
                    mx = arr2.max(axis=0)
                    acc["min"] = [float(x) for x in mn]
                    acc["max"] = [float(x) for x in mx]
                touched.append(f"mesh{mi}.prim{pi}.POSITION rot180")
            if do_rot and "NORMAL" in attrs:
                arr, acc, base, stride, dtype, ncomp = accessor_view(j, binchunk, attrs["NORMAL"])
                arr2 = rot_y_180_vec3(arr.astype(np.float64)).astype(dtype)
                write_view(binchunk, base, stride, dtype, arr2)
                touched.append(f"mesh{mi}.prim{pi}.NORMAL rot180")
            if do_rot and "TANGENT" in attrs:
                arr, acc, base, stride, dtype, ncomp = accessor_view(j, binchunk, attrs["TANGENT"])
                arr2 = arr.astype(np.float64).copy()
                arr2[:, 0] = -arr2[:, 0]
                arr2[:, 2] = -arr2[:, 2]
                write_view(binchunk, base, stride, dtype, arr2.astype(dtype))
                touched.append(f"mesh{mi}.prim{pi}.TANGENT rot180")
            if do_flip_s and "COLOR_0" in attrs:
                arr, acc, base, stride, dtype, ncomp = accessor_view(j, binchunk, attrs["COLOR_0"])
                arr2 = arr.astype(np.float64).copy()
                # g channel = swim s (fin_s). normalize-aware for uint8/unorm
                if dtype == np.uint8:
                    arr2[:, 1] = 255.0 - arr2[:, 1]
                elif dtype == np.uint16:
                    arr2[:, 1] = 65535.0 - arr2[:, 1]
                else:
                    arr2[:, 1] = 1.0 - arr2[:, 1]
                write_view(binchunk, base, stride, dtype, np.clip(arr2, 0, np.iinfo(dtype).max if np.issubdtype(dtype, np.integer) else 1e9).astype(dtype))
                touched.append(f"mesh{mi}.prim{pi}.COLOR_0.g flip-s")

    # rebuild GLB
    jbytes = json.dumps(j, separators=(",", ":")).encode("utf-8")
    pad = (4 - (len(jbytes) % 4)) % 4
    jbytes += b" " * pad
    bpad = (4 - (len(binchunk) % 4)) % 4
    binchunk += b"\x00" * bpad
    out = bytearray()
    out += struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(jbytes) + 8 + len(binchunk))
    out += struct.pack("<II", len(jbytes), 0x4E4F534A)
    out += jbytes
    out += struct.pack("<II", len(binchunk), 0x004E4942)
    out += binchunk
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    Path(dst).write_bytes(out)
    print("wrote", dst, len(out), "bytes")
    for t in touched:
        print(" ", t)
    if not touched:
        print(" (no matching attributes touched)")


if __name__ == "__main__":
    raise SystemExit(main())
