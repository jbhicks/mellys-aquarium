"""Which reef assets can actually take more triangles? A GLB-header inventory.

WHY. The human verdict was "incredibly low-poly", and the studio measures 19.6M rendered triangles at
p50 5.8 ms, so frame cost is NOT the constraint. The constraint is SOURCE DETAIL: refine_coral.py can
only spend faces its input file has, and its own comments admit two species (coral_piece, fan_low) had
no headroom and were run clean-only. This reads every reef GLB's header (no Blender, no deps) and
reports deployed-vs-source face counts and texture ceilings, so the budget decision is made on measured
numbers instead of file sizes.
"""
import json
import os
import struct
import sys

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")


def glb_read(path):
    """Return (faces, meshes, images[(w,h,name)]) parsed from the GLB's JSON chunk."""
    with open(path, "rb") as f:
        head = f.read(12)
        if len(head) < 12 or head[:4] != b"glTF":
            return None
        total = struct.unpack("<I", head[8:12])[0]
        blob = f.read(total)
    off = 0
    json_chunk = None
    while off + 8 <= len(blob):
        ln, typ = struct.unpack("<II", blob[off:off + 8])
        payload = blob[off + 8: off + 8 + ln]
        if typ == 0x4E4F534A:                      # "JSON"
            json_chunk = payload
            break
        off += 8 + ln
    if json_chunk is None:
        return None
    j = json.loads(json_chunk.decode("utf-8", "replace"))
    acc = j.get("accessors", [])
    faces = 0
    meshes = 0
    for m in j.get("meshes", []):
        for pr in m.get("primitives", []):
            meshes += 1
            idx = pr.get("indices")
            if idx is not None and idx < len(acc):
                faces += acc[idx].get("count", 0) // 3
            else:
                mode = pr.get("mode", 4)
                p = pr.get("attributes", {}).get("POSITION")
                if p is not None and p < len(acc) and mode == 4:
                    faces += acc[p].get("count", 0) // 3
    imgs = []
    for i, im in enumerate(j.get("images", [])):
        vi = im.get("bufferView", 0)
        cv = j.get("buffers", [])
        src = im.get("uri")
        imgs.append((im.get("name") or src or ("image%d" % i), vi))
    # texture sizes need the image headers; read the PNG/JPEG dims from the BIN chunk lazily
    dims = []
    binchunk = None
    off2 = 0
    while off2 + 8 <= len(blob):
        ln, typ = struct.unpack("<II", blob[off2:off2 + 8])
        if typ == 0x004E4942:                      # "BIN"
            binchunk = blob[off2 + 8: off2 + 8 + ln]
        off2 += 8 + ln
    if binchunk:
        for bv in j.get("bufferViews", []):
            o, ln2 = bv.get("byteOffset", 0), bv.get("byteLength", 0)
            chunk = binchunk[o:o + 24]
            w = h = None
            if chunk[:8] == b"\x89PNG\r\n\x1a\n":
                if len(chunk) >= 24:
                    h, w = struct.unpack(">II", chunk[16:24])
            elif chunk[:2] == b"\xff\xd8":
                k = 2
                while k + 9 < len(binchunk) - o and k < 400:
                    seg = binchunk[o + k:o + k + 9]
                    if len(seg) < 9:
                        break
                    mk, ln3 = seg[0], struct.unpack(">H", seg[1:3])[0]
                    if mk in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                        h, w = struct.unpack(">HH", seg[5:9])
                        break
                    k += 2 + ln3
            if w and h:
                dims.append((w, h))
    return dict(faces=faces, meshes=meshes, images=len(imgs), dims=dims)


def main():
    coral = os.path.join(ROOT, "reef", "coral")
    families = sorted(os.listdir(coral)) if os.path.isdir(coral) else []
    print("%-42s %10s %8s %8s  %s" % ("file", "faces", "MB", "tex", "dims"))
    print("-" * 104)
    rows = []
    for fam in families:
        d = os.path.join(coral, fam)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if not fn.lower().endswith(".glb"):
                continue
            p = os.path.join(d, fn)
            r = glb_read(p)
            if r is None:
                print("%-42s  <unparseable>" % (fam + "/" + fn))
                continue
            dims = sorted(set(r["dims"]), reverse=True)
            top = ("%dx%d" % dims[0]) if dims else "-"
            print("%-42s %10s %8.1f %8s  %s" % (fam + "/" + fn, "{:,}".format(r["faces"]),
                  os.path.getsize(p) / 1e6, r["images"], top))
            rows.append((fam, fn, r["faces"]))
    print()
    others = [os.path.join(ROOT, "reef", "rock_09"), os.path.join(ROOT, "reef"), os.path.join(ROOT, "reef_scan")]
    for d in others:
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if not fn.lower().endswith((".glb", ".gltf")):
                continue
            p = os.path.join(d, fn)
            if os.path.getsize(p) < 400_000:
                continue
            r = glb_read(p) if fn.lower().endswith(".glb") else None
            if r is None:
                print("%-42s %10s %8.1f MB  (gltf/external - skipped)" % (fn, "-", os.path.getsize(p) / 1e6))
                continue
            dims = sorted(set(r["dims"]), reverse=True)
            print("%-42s %10s %8.1f %8s  %s" % (fn, "{:,}".format(r["faces"]), os.path.getsize(p) / 1e6,
                  r["images"], ("%dx%d" % dims[0]) if dims else "-"))
    print("\nHEADROOM = source faces / deployed _small faces. A ratio near 1.0 means the file IS the")
    print("source: no amount of budget will add detail, only a new scan or procedural displacement will.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
