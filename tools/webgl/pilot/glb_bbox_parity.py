"""Aspect/orientation parity gate for a re-exported reef mesh. Read-only, no deps.

WHY THIS EXISTS. main.js places every reef asset as `obj.scale.setScalar(h / bh)`, where `bh` is the height
of the imported Box3 at the SHIPPED camera. If a re-exported asset differs from the shipped one in which
axis is "tall", or in its width/height ratio, then the same `h` in the placement table means a wildly
different horizontal footprint - rocks swallow their neighbours, corals sink under the seabed, and every
junction the silhouette probes measured is invalidated with nothing in main.js changed to explain it. This
session nearly shipped exactly that: Blender measured the shipped rock as 0.074 x 0.145 x 0.033, and a
double-rotation in a bake/export pass is a known way to get a 4.5x aspect error.

glTF keeps POSITION accessor min/max in FILE space, and the world box needs the node transforms composed down
the parent chain, so this parses both (no renderer, no Blender) and compares the world-space aspect.

Exit 0 = safe to wire in. Exit 2 = do NOT: the aspect differs by more than 5%.
"""
import json
import os
import struct
import sys


def json_chunk(blob):
    off = 0
    while off + 8 <= len(blob):
        ln, typ = struct.unpack("<II", blob[off:off + 8])
        if typ == 0x4E4F534A:                      # "JSON"
            return json.loads(blob[off + 8: off + 8 + ln].decode("utf-8", "replace"))
        off += 8 + ln
    return None


def load_json(path):
    if path.lower().endswith(".glb"):
        with open(path, "rb") as f:
            head = f.read(12)
            if len(head) < 12 or head[:4] != b"glTF":
                return None
            return json_chunk(f.read(struct.unpack("<I", head[8:12])[0]))
    return json.loads(open(path, encoding="utf-8", errors="replace").read())


def mat_of(node):
    """Local matrix, COLUMN-MAJOR (glTF convention: element[c*4+r] is row r of column c)."""
    if node.get("matrix"):
        return list(node["matrix"])
    t = node.get("translation", [0.0, 0.0, 0.0])
    x, y, z, w = node.get("rotation", [0.0, 0.0, 0.0, 1.0])
    sx, sy, sz = node.get("scale", [1.0, 1.0, 1.0])
    m = [
        1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w), 0.0,
        2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w), 0.0,
        2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y), 0.0,
        t[0], t[1], t[2], 1.0,
    ]
    for c, s in enumerate((sx, sy, sz)):           # columns are scaled by the axis they point along
        for r in range(3):
            m[c * 4 + r] *= s
    return m


def mul(a, b):
    """Column-major a*b."""
    o = [0.0] * 16
    for c in range(4):
        for r in range(4):
            o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]
    return o


def world_mats(j):
    """World matrix per node, root-first: world = M_root @ ... @ M_parent @ M_local."""
    nodes = j.get("nodes", [])
    out = {}

    def rec(i, parent_mat):
        out[i] = mul(parent_mat, mat_of(nodes[i])) if parent_mat is not None else mat_of(nodes[i])
        for c in nodes[i].get("children", []):
            rec(c, out[i])

    used = {c for n in nodes for c in n.get("children", [])}
    for i in range(len(nodes)):
        if i not in used:
            rec(i, None)
    for i in range(len(nodes)):                     # orphans (no scene reference) still get their local matrix
        if i not in out:
            rec(i, None)
    return out


def apply(m, p, w):
    return [m[r] * p[0] + m[4 + r] * p[1] + m[8 + r] * p[2] + (m[12 + r] if w else 0.0) for r in range(3)]


def measure(path):
    j = load_json(path)
    if j is None:
        return None
    acc = j.get("accessors", [])
    faces, seen, lo, hi = 0, set(), None, None
    for m in j.get("meshes", []):
        for pr in m.get("primitives", []):
            idx = pr.get("indices")
            if idx is not None and idx < len(acc):
                faces += acc[idx].get("count", 0) // 3
            pi = pr.get("attributes", {}).get("POSITION")
            if pi is None or pi >= len(acc) or pi in seen:
                continue
            a = acc[pi]
            if "min" not in a or "max" not in a:
                continue
            seen.add(pi)
            lo = a["min"] if lo is None else [min(lo[k], a["min"][k]) for k in range(3)]
            hi = a["max"] if hi is None else [max(hi[k], a["max"][k]) for k in range(3)]
    if lo is None:
        return None
    mats = world_mats(j)
    wlo, whi = [1e30] * 3, [-1e30] * 3
    transforms = []
    for i, n in enumerate(j.get("nodes", [])):
        if "mesh" not in n:
            continue
        m = mats.get(i)
        if m is None:
            continue
        transforms.append(m[12:15] if abs(m[15] - 1) < 1e-9 else m[12:15])
        corners = [[lo[k] if not c & (1 << k) else hi[k] for k in range(3)] for c in range(8)]
        for p in corners:
            q = apply(m, p, True)
            for k in range(3):
                wlo[k] = min(wlo[k], q[k])
                whi[k] = max(whi[k], q[k])
    return dict(faces=faces, local=[hi[k] - lo[k] for k in range(3)],
                world=[whi[k] - wlo[k] for k in range(3)], mesh_nodes=len(transforms))


def main():
    if len(sys.argv) < 3:
        print(__doc__.strip().splitlines()[0])
        print("\nusage: glb_bbox_parity.py <shipped.gltf|glb> <candidate.gltf|glb> [...]")
        print("compares every argument against the first")
        return 1
    base = measure(sys.argv[1])
    if base is None:
        print("%s: unreadable / no POSITION bounds" % sys.argv[1])
        return 1
    print("%-11s faces %-10s local x %.4f y %.4f z %.4f   world x %.4f y %.4f z %.4f" % (
        "shipped", "{:,}".format(base["faces"]), base["local"][0], base["local"][1], base["local"][2],
        base["world"][0], base["world"][1], base["world"][2]))
    worst = 0.0
    for other in sys.argv[2:]:
        c = measure(other)
        if c is None:
            print("%-11s UNREADABLE" % os.path.basename(other))
            return 1
        print("%-11s faces %-10s local x %.4f y %.4f z %.4f   world x %.4f y %.4f z %.4f" % (
            "candidate", "{:,}".format(c["faces"]), c["local"][0], c["local"][1], c["local"][2],
            c["world"][0], c["world"][1], c["world"][2]))
        # the axis main.js calls "height" is the world Y extent (Box3 at the camera)
        print("            node mesh count: %d" % c["mesh_nodes"])
        for lbl, a, b in (("world Y (bh)", base["world"][1], c["world"][1]),
                          ("max horizontal", max(base["world"][0], base["world"][2]),
                           max(c["world"][0], c["world"][2]))):
            r = b / a if a else float("nan")
            print("   %-15s shipped %.4f  candidate %.4f  ratio %.4f" % (lbl, a, b, r))
        ra = max(base["world"][0], base["world"][2]) / base["world"][1]
        rb = max(c["world"][0], c["world"][2]) / c["world"][1]
        d = abs(ra - rb) / ra
        worst = max(worst, d)
        print("   width/height    shipped %.3f  candidate %.3f  -> delta %.1f%%" % (ra, rb, 100 * d))
        # which axis is tallest, and is it the SAME axis (a rotation bug changes it)
        ta = "xyz"[base["world"].index(max(base["world"]))]
        tb = "xyz"[c["world"].index(max(c["world"]))]
        print("   tallest axis    shipped %s  candidate %s  -> %s" % (ta, tb, "same" if ta == tb else "DIFFERENT (rotation)"))
    ok = worst < 0.05
    print("\nASPECT PARITY -> %s (worst delta %.1f%%, gate 5%%)" % (ok, 100 * worst))
    if not ok:
        print("The candidate is NOT shaped like the shipped asset. main.js scales by h/bh, so placing it")
        print("would change every instance's horizontal footprint and invalidate the junction")
        print("measurements. Fix the bake/export transform before wiring it in.")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
