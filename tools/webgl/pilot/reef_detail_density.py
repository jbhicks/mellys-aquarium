"""Where does the reef's detail actually need to go? Apparent density, computed from source tables.

WHY THIS EXISTS. The human verdict was "incredibly low-poly and looks terrible". The studio already
renders 19.6M triangles at p50 5.8 ms, so *total* geometry is not the constraint - and "raise all
budgets" would be an unfalsifiable guess. What the eye actually judges is faces per unit of screen area.
A 25k-face coral that covers 2% of the frame is fine; a 2.2k-face cluster that fills a third of it is
plastic. So this reads the placement tables straight out of main.js (CORAL_SCANS + rocks), the measured
GLB face counts, and the real lens (fov 32, camera (0,2.6,48), canvas 1927x1862), and reports each
family's faces/kpx^2 for its LARGEST on-screen instance.

It also cross-checks headroom: refine_coral.py can only spend faces the source file has, so a family
that is sparse AND has ratio 1.0 to source cannot be fixed by budget at all. That is a different
conversation (new scan or procedural displacement), and this is what tells them apart.
"""
import json
import math
import os
import re
import struct
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
REEF = os.path.join(ROOT, "reef.js")
MAIN = os.path.join(ROOT, "main.js")
ASSETS = os.path.join(ROOT, "assets", "reef", "coral")
CAM = (0.0, 2.6, 48.0)
FOV_DEG = 32.0
CANVAS = (1927, 1862)


def glb_faces(path):
    with open(path, "rb") as f:
        head = f.read(12)
        if len(head) < 12 or head[:4] != b"glTF":
            return None
        blob = f.read(struct.unpack("<I", head[8:12])[0])
    off = 0
    while off + 8 <= len(blob):
        ln, typ = struct.unpack("<II", blob[off:off + 8])
        if typ == 0x4E4F534A:
            j = json.loads(blob[off + 8: off + 8 + ln].decode("utf-8", "replace"))
            acc = j.get("accessors", [])
            faces = 0
            for m in j.get("meshes", []):
                for pr in m.get("primitives", []):
                    idx = pr.get("indices")
                    if idx is not None and idx < len(acc):
                        faces += acc[idx].get("count", 0) // 3
                    else:
                        p = pr.get("attributes", {}).get("POSITION")
                        if pr.get("mode", 4) == 4 and p is not None and p < len(acc):
                            faces += acc[p].get("count", 0) // 3
            return faces
        off += 8 + ln
    return None


def gltf_faces(path):
    txt = open(path, encoding="utf-8", errors="replace").read()
    j = json.loads(txt)
    acc = j.get("accessors", [])
    faces = 0
    for m in j.get("meshes", []):
        for pr in m.get("primitives", []):
            idx = pr.get("indices")
            if idx is not None and idx < len(acc):
                faces += acc[idx].get("count", 0) // 3
    return faces


def px_per_unit(dist):
    """Vertical px per world unit at distance d for this lens."""
    return (CANVAS[1] * 0.5) / (dist * math.tan(math.radians(FOV_DEG) / 2.0))


def block(src, name):
    """Pull a `const <name> = [ ... ];` array body out of main.js."""
    i = src.find(name)
    if i < 0:
        return None
    j = src.index("[", i)
    depth = 0
    for k in range(j, len(src)):
        if src[k] == "[":
            depth += 1
        elif src[k] == "]":
            depth -= 1
            if depth == 0:
                return src[j:k + 1]
    return None


def triples(body):
    """Parse [[a,b,c,d], ...] into tuples without eval-ing arbitrary text."""
    out = []
    for m in re.finditer(r"\[([-\d.,\s]+)\]", body):
        nums = [float(x) for x in re.findall(r"-?\d+\.?\d*", m.group(1))]
        if len(nums) >= 4:
            out.append(tuple(nums[:4]))
    return out


def main():
    global CANVAS
    for i, arg in enumerate(sys.argv):
        if arg == "--canvas" and i + 1 < len(sys.argv):
            # The table's absolute numbers are a property of the assumed canvas: apparent px scale is
            # proportional to canvas height, so faces-per-kilopixel goes up as the canvas goes down.
            # 1927x1862 was the studio window when this was written; the channel shows 1280x720.
            CANVAS = tuple(int(v) for v in sys.argv[i + 1].split(","))
    # CORAL_SCANS + rocks moved verbatim into reef.js; fall back to main.js on older trees.
    src = open(REEF if os.path.isfile(REEF) else MAIN, encoding="utf-8", errors="replace").read()
    if "const CORAL_SCANS" not in src and os.path.isfile(MAIN):
        src += "\n" + open(MAIN, encoding="utf-8", errors="replace").read()
    rows = []

    # ---- coral scans (CORAL_SCANS in main.js) ----
    i = src.find("const CORAL_SCANS")
    seg = src[i:src.find("];", i)]
    for m in re.finditer(r"file:\s*'([^']+)'", seg):
        f = m.group(1)
        head = seg[m.start():m.start() + 400]
        h = float(re.search(r"h:\s*([\d.]+)", head).group(1))
        b = block(seg[m.start():], "places") or "[]"
        places = triples(b)
        deployed = os.path.join(ASSETS, f)
        faces = glb_faces(deployed) if os.path.exists(deployed) else None
        stem = os.path.basename(f).replace("_small.glb", ".glb")
        source = os.path.join(os.path.dirname(deployed), stem)
        sfaces = glb_faces(source) if os.path.exists(source) else None
        for (x, z, rot, sc) in places:
            d = math.hypot(x - CAM[0], -8.0 - CAM[1], z - CAM[2])
            ppu = px_per_unit(d)
            hh = h * sc
            px = hh * ppu
            area = px * px * 0.55                      # corals are not square; rough fill factor
            rows.append(dict(kind=f.split("/")[0], n="coral", x=x, z=z, dist=d, h=hh, px=px,
                             faces=faces, area=area,
                             kpx=(area / 1000.0) if area else None, source=sfaces))

    # ---- rocks (the `rocks` array inside loadReef) ----
    i = src.find("const rocks = [")
    rb = block(src[i:], "rocks")
    rk = os.path.join(ROOT, "assets", "reef", "rock_09", "rock_09_2k.gltf")
    rfaces = gltf_faces(rk) if os.path.exists(rk) else None
    for (x, z, h, yaw) in triples(rb):
        d = math.hypot(x - CAM[0], -9.0 - CAM[1], z - CAM[2])
        ppu = px_per_unit(d)
        px = h * ppu
        area = px * px * 0.5
        rows.append(dict(kind="rock_09", n="rock", x=x, z=z, dist=d, h=h, px=px,
                         faces=rfaces, area=area, kpx=area / 1000.0, source=rfaces))

    have = [r for r in rows if r["faces"]]
    for r in have:
        r["fpk"] = r["faces"] / r["kpx"] if r["kpx"] else None

    print("lens fov %.0f  canvas %dx%d  camera %s" % (FOV_DEG, CANVAS[0], CANVAS[1], CAM))
    print("rock_09 faces: %s   (one mesh, %d instances)" % ("{:,}".format(rfaces) if rfaces else "?", len(triples(rb))))

    # per family: the LARGEST (sparsest) instance, and - new 2026-12-05 - the DENSEST one.
    # The old single number called the biggest instance "worst", which is right for the "low-poly and plastic"
    # complaint. It is exactly backwards for the other fault class: faces per pixel RISES with distance, so the
    # instance that rasterises into confetti is the far small one. The witness pass measured this on live bytes:
    # fan_med at d=65 covers 57x56 px with 71,998 triangles = ~22,600 faces/kpx, ten times the "fpk worst" this
    # table has always printed for the family. Both extremes are now reported, and nothing else changed - the
    # NEEDS advice below still keys off the sparsest instance, because that is what it was written for.
    fam = {}
    for r in have:
        e = fam.setdefault(r["kind"], dict(n=0, faces=r["faces"], source=r["source"], big_px=0,
                                          worst=None, max_faces_per_inst=r["faces"], kind=r["kind"]))
        e["n"] += 1
        if r["px"] > e["big_px"]:
            e["big_px"] = r["px"]
            e["worst"] = r
        if e.get("densest") is None or r["fpk"] > e["densest"]["fpk"]:
            e["densest"] = r
        e.setdefault("fpks", []).append(r["fpk"])
    print("\n%-14s %3s %8s %8s %7s  %9s  %9s  %8s   %s" % (
        "family", "n", "faces", "src faces", "big px", "fpk worst", "fpk densest", "headroom", "biggest instance"))
    print("-" * 116)
    for k, e in sorted(fam.items(), key=lambda kv: kv[1]["worst"]["fpk"]):
        w = e["worst"]
        hr = (e["source"] / e["faces"]) if (e["source"] and e["faces"]) else None
        print("%-14s %3d %8s %9s %7d  %9.0f  %9.0f  %8s   (%.0f, %.0f) h %.2f u  %.0f px  d %.0f" % (
            k, e["n"], "{:,}".format(int(e["faces"])),
            "{:,}".format(int(e["source"])) if e["source"] else "-",
            w["px"], w["fpk"], e["densest"]["fpk"], ("%.1fx" % hr) if hr else "-", w["x"], w["z"], w["h"], w["px"], w["dist"]))

    dense = [e["worst"]["fpk"] for e in fam.values()]
    med = sorted(dense)[len(dense) // 2]
    print("\nmedian apparent density across families: %.0f faces per 1000 px^2" % med)
    print("\nFAMILIES THAT NEED IT (sparse on the biggest instance, with measured headroom to fix it):")
    for k, e in sorted(fam.items(), key=lambda kv: kv[1]["worst"]["fpk"]):
        hr = (e["source"] / e["faces"]) if (e["source"] and e["faces"]) else 1.0
        want = med * 0.6
        if e["worst"]["fpk"] >= want:
            continue
        need = int(e["faces"] * (want / max(e["worst"]["fpk"], 1e-6)))
        cap = int(e["faces"] * hr * 0.95) if hr > 1.02 else None
        verdict = ("RAISE to ~%s (source allows %s)" % ("{:,}".format(min(need, cap or need)), "{:,}".format(cap))
                   if cap and cap >= need else
                   ("source-capped: max %s" % "{:,}".format(cap) if cap else "NO HEADROOM - source == deployed"))
        print("   %-12s %6.0f fpk  need %s  ->  %s" % (k, e["worst"]["fpk"], "{:,}".format(need), verdict))

    # The other fault class, new 2026-12-05. fpk rises with distance, so the instance that rasterises into
    # stipple is the FURTHEST one, not the nearest: the witness pass named such a patch (pilot/
    # pixel_attribution.py -> the scan fan, 380 px of the box) and measured 22,556 faces/kpx on live bytes at
    # d=65, ten times the "fpk worst" this table printed for the same family. Report only: no NEEDS advice
    # here, because the fix (decimate, LOD, or move it nearer) is an art decision, not a budget one.
    print("\nDENSEST INSTANCES (the aliasing side: faces per 1000 px^2 of screen area, rises with distance)")
    print("   %-14s %6s %7s %10s %11s" % ("family", "dist", "px", "faces", "fpk"))
    for r in sorted(have, key=lambda r: -r["fpk"])[:8]:
        print("   %-14s %6.0f %7.0f %10s %11.0f" % (r["kind"], r["dist"], r["px"],
              "{:,}".format(int(r["faces"])), r["fpk"]))
    print("\nCompare against the live page (measured at the capture canvas, not projected): "
          "python3 tools/webgl/pilot/reef_screen_density.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
