"""What would fixing the rock scale actually do to spacing? Three candidates, measured.

THE FAULT (measured, not assumed). rock_09's file extents are 0.0740 x 0.0329 x 0.1446 with the THIN axis on
glTF Y, and main.js places every instance as `scale = h / bh`, bh = Box3 height = that thin 0.0329. So `h`
means "thickness of a slab", and the two long axes are inflated by 0.1446/0.0329 = 4.4x. Live measurement at
the shipped camera: the h=4.8 rock stands 4.8 tall on a 23.3 x 21.6 footprint (502 u^2 of ground), the median
rock covers 31.8 u^2, and 118 pairs of footprints overlap, worst shared area 182 u^2. That is the objective's
"well spaced out ... part of each other naturally" failing at the largest possible scale: the mid-ground ridge
is one merged blob, not boulders.

There is no free fix - every option changes the look the table was hand-tuned against - so this prices all
three: (A) uniform scale by the PLAN extent (honest to the art, heights shrink 4.4x); (B) keep the authored
heights and clamp the plan to a boulder-like ratio (non-uniform, squashes the slab); (C) uniform scale plus a
re-authored h table that reproduces today's heights. Overlap counts and ground cover are reported for each, and
the choice belongs to the human eye, not to arithmetic.
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REEF = os.path.join(HERE, '..', 'reef.js')
MAIN = os.path.join(HERE, '..', 'main.js')
# from rock_09_2k.gltf, measured from the raw BIN vertices (pilot/glb_bbox_parity.py + rock_shape.py)
BX, BY, BZ = 0.0740, 0.0329, 0.1446
BH = BY                      # what main.js divides by today
PLAN = max(BX, BZ)          # the rock's real footprint axis
SAND_Y = -9.0


def rocks_table():
    src = ""
    for path in (REEF, MAIN):
        if os.path.isfile(path):
            txt = open(path, encoding="utf-8", errors="replace").read()
            if "const rocks = [" in txt:
                src = txt
                break
    i = src.find("const rocks = [")
    seg = src[i:]
    end = seg.find("\n    ];")
    body = seg[:end if end > 0 else len(seg)]
    out = []
    for m in re.finditer(r"\[(-?\d+),\s*(-?\d+),\s*([\d.]+),\s*([\d.]+)\]", body):
        out.append((float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4))))
    return out


def stats(rows, label):
    n = len(rows)
    areas = sorted(w * l for (x, z, h, yaw, w, l, hh) in rows)
    hs = sorted(hh for r in rows for hh in [r[6]])
    overlaps, worst, pairs = 0, 0.0, 0
    for i in range(n):
        for j in range(i + 1, n):
            a, b = rows[i], rows[j]
            ox = min(a[0] + a[4] / 2, b[0] + b[4] / 2) - max(a[0] - a[4] / 2, b[0] - b[4] / 2)
            oz = min(a[1] + a[5] / 2, b[1] + b[5] / 2) - max(a[1] - a[5] / 2, b[1] - b[5] / 2)
            pairs += 1
            if ox > 0 and oz > 0:
                overlaps += 1
                worst = max(worst, ox * oz)
    tot = sum(areas)
    print("%-34s rocks %d  height %.2f..%.2f (med %.2f)  footprint %.1f..%.0f u^2 (med %.1f)"
          % (label, n, hs[0], hs[-1], hs[n // 2], areas[0], areas[-1], areas[n // 2]))
    print("%-34s ground covered %6.0f u^2   overlapping pairs %3d/%d (%.0f%%)   worst shared %5.0f u^2"
          % ("", tot, overlaps, pairs, 100.0 * overlaps / pairs, worst))
    return tot, overlaps, worst


def main():
    tab = rocks_table()
    print("rocks[] entries parsed from main.js: %d" % len(tab))
    print("asset extents x %.4f  y %.4f (= bh)  z %.4f   plan/bh = %.2fx\n" % (BX, BY, BZ, PLAN / BH))

    cur, planA, squashB = [], [], []
    for (x, z, h, yaw) in tab:
        s0 = h / BH                                   # today
        cur.append((x, z, h, yaw, BX * s0, BZ * s0, BY * s0))
        s1 = h / PLAN                                 # (A) h means plan size
        planA.append((x, z, h, yaw, BX * s1, BZ * s1, BY * s1))
        # (B) keep the authored height, clamp the plan to a boulder-like 1.6x height
        hh = h
        want_plan = min(PLAN * (h / BH), 1.6 * hh)
        k = want_plan / (PLAN * (h / BH))
        squashB.append((x, z, h, yaw, BX * (h / BH) * k, BZ * (h / BH) * k, hh))

    stats(cur, "TODAY  scale = h/bh (thin axis)")
    stats(planA, "(A) scale = h/plan extent")
    stats(squashB, "(B) keep height, clamp plan 1.6x")

    print("\n(A) keeps the scan undistorted but every rock becomes %.2fx SHORTER - the ridge loses its whole"
          % (BH / PLAN))
    print("    silhouette, so the h column would need re-authoring (that is option C, same arithmetic).")
    print("(B) keeps today's heights and only removes the 4.4x plan inflation; the slab is squashed toward a")
    print("    boulder, which is a change to how the scan reads, so it needs the eye.")
    print("\nEither way the junction probes must be re-run afterwards: these are world-space footprints, and")
    print("clause 2's whole measurement set was taken against the CURRENT (inflated) geometry.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
