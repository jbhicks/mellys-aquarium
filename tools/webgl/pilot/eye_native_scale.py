#!/usr/bin/env python3
"""What is the law actually resolving? The probe measures at UP=6 with NEAREST, so
every number it produces descends from a handful of NATIVE pixels. This prints the
native scale of the anchor for each fleet species, split by verdict, and dumps the
real pixel patch under each of the four failing anchors.
"""
import importlib.util
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")
_spec = importlib.util.spec_from_file_location("erp", os.path.join(HERE, "eye_readability_probe.py"))
erp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(erp)
UP = erp.UP

sp = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "tmp/eye4/fleet_ev.json"))["species"]
rows = []
for key, rec in sorted(sp.items()):
    if rec.get("head_on_cell") is None or "disc" not in rec.get("measure", {}):
        continue
    m = rec["measure"]
    dc = m["disc"]
    nat_r = dc["r"] / float(UP)
    nat_cw = m["content_wh"][0] / float(UP)
    nat_ch = m["content_wh"][1] / float(UP)
    rows.append((key[:-2], rec["verdict"], nat_r, nat_cw, nat_ch, dc["r"],
                 np.pi * nat_r ** 2, rec["head_on_cell"]))

print("NATIVE-PIXEL SCALE OF THE EYE LAW (the probe measures the same geometry at UP=%d"
      " with NEAREST, so these are duplicated samples, not detail)" % UP)
print("%-22s %-9s %9s %11s %13s %8s" % ("species", "verdict", "eye r px", "fish w x h px",
                                        "eye area px", "cell"))
for stem, v, nr, cw, ch, r, area, cell in sorted(rows, key=lambda x: (x[1], x[2])):
    print("%-22s %-9s %9.2f %11s %13.1f %8s" % (stem, v, nr, "%.0fx%.0f" % (cw, ch), area, cell))
for cls in ("FAIL", "PASS"):
    g = [x for x in rows if x[1] == cls]
    print("\n%s group: median native eye radius %.2f px, median eye area %.1f px, "
          "median fish %.0fx%.0f px"
          % (cls, float(np.median([x[2] for x in g])), float(np.median([x[6] for x in g])),
             float(np.median([x[3] for x in g])), float(np.median([x[4] for x in g]))))

print("\n\nTHE ACTUAL PIXELS THE LAW IS JUDGING (native luma, 9x9 around each anchor;"
      "\n '.' = transparent background, digits = brightness band 0-9)")
for stem in ("anthias", "garibaldi_damselfish", "mandarin_fish", "stripebelly_puffer"):
    rec = sp[stem + "_r"]
    cell = erp.split_cells(os.path.join(FISH, rec["sheet"]))[rec["head_on_cell"]]
    big = np.asarray(Image.fromarray(cell).resize((cell.shape[1] * UP, cell.shape[0] * UP),
                                                  Image.NEAREST))
    L = erp.lum(big)
    M = big[..., 3] > erp.ALPHA
    cy, cx = rec["measure"]["disc"]["pos"][1] // UP, rec["measure"]["disc"]["pos"][0] // UP
    rad = int(np.ceil(rec["measure"]["disc"]["r"] / float(UP))) + 3
    print("\n%s  (anchor at native %d,%d, eye radius %.2f px, disc r=%d in UP space)"
          % (stem, cx, cy, rec["measure"]["disc"]["r"] / float(UP), rec["measure"]["disc"]["r"]))
    print("      " + "".join("%4d" % (x + cx) for x in range(-rad, rad + 1)))
    for y in range(max(0, cy - rad), min(L.shape[0] // UP, cy + rad + 1)):
        line = ""
        for x in range(max(0, cx - rad), min(L.shape[1] // UP, cx + rad + 1)):
            if not M[y * UP, x * UP]:
                line += "   ."
            else:
                line += "   %d" % int(min(9, L[y * UP, x * UP] // 25.6))
        print("%4d%s" % (y, line))
    print("      ^ = the anchor the verdict was measured on: %s" % rec["measure"].get("reason", ""))
