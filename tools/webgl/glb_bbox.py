"""Print the world-space bounding box of a .glb, following node transforms."""
import json
import struct
import sys
import math


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def trs_matrix(t, r, s):
    x, y, z, w = r
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    wx, wy, wz = w * x, w * y, w * z
    m = [
        [1 - 2 * (yy + zz), 2 * (xy - wz), 2 * (xz + wy), 0],
        [2 * (xy + wz), 1 - 2 * (xx + zz), 2 * (yz - wx), 0],
        [2 * (xz - wy), 2 * (yz + wx), 1 - 2 * (xx + yy), 0],
        [0, 0, 0, 1],
    ]
    for i in range(3):
        for j in range(3):
            m[i][j] *= s[j]
    m[0][3], m[1][3], m[2][3] = t
    return m


def node_matrix(n):
    if "matrix" in n:
        m = n["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    return trs_matrix(n.get("translation", [0, 0, 0]),
                      n.get("rotation", [0, 0, 0, 1]),
                      n.get("scale", [1, 1, 1]))


def transform(m, p):
    return [sum(m[i][j] * p[j] for j in range(3)) + m[i][3] for i in range(3)]


def main(path):
    f = open(path, "rb")
    f.read(12)
    clen, _ = struct.unpack("<II", f.read(8))
    j = json.loads(f.read(clen).decode())

    lo = [1e18] * 3
    hi = [-1e18] * 3
    ident = [[1 if i == j else 0 for j in range(4)] for i in range(4)]

    def walk(idx, parent):
        n = j["nodes"][idx]
        m = mat_mul(parent, node_matrix(n))
        if "mesh" in n:
            for prim in j["meshes"][n["mesh"]]["primitives"]:
                acc = j["accessors"][prim["attributes"]["POSITION"]]
                mn, mx = acc.get("min"), acc.get("max")
                if not mn:
                    continue
                for cx in (mn[0], mx[0]):
                    for cy in (mn[1], mx[1]):
                        for cz in (mn[2], mx[2]):
                            p = transform(m, [cx, cy, cz])
                            for k in range(3):
                                lo[k] = min(lo[k], p[k])
                                hi[k] = max(hi[k], p[k])
        for c in n.get("children", []):
            walk(c, m)

    for scene in j.get("scenes", []):
        for root in scene.get("nodes", []):
            walk(root, ident)

    print(path)
    print("  min %.2f %.2f %.2f" % tuple(lo))
    print("  max %.2f %.2f %.2f" % tuple(hi))
    print("  size %.2f %.2f %.2f" % tuple(hi[k] - lo[k] for k in range(3)))
    print("  nodes %d, meshes %d, images %d" % (len(j.get("nodes", [])), len(j.get("meshes", [])), len(j.get("images", []))))
    for i, n in enumerate(j.get("nodes", [])[:5]):
        print("  node %d rot=%s scale=%s matrix=%s" % (i, n.get("rotation"), n.get("scale"), "yes" if "matrix" in n else "no"))


for p in sys.argv[1:]:
    main(p)
