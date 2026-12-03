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

# TRACKED published snapshot by default: this used to read tmp/eye4/fleet_ev.json, which is not in
# git (so no other tree can reproduce this evidence) and was three days behind the law when it was
# still being quoted on a signed card. Pass a path only to replay a deliberate candidate.
sp = erp.load_fleet(sys.argv[1] if len(sys.argv) > 1 else None)["species"]
SHOTS = os.path.join(ROOT, "tools", "webgl", "shots", "EYE4")
LINES = []


def emit(s=""):
    """Print AND keep the line: this report is CITED by name on the V-44 card, so it has to be a
    file this instrument writes. Until 2026-12-03 it was print-only, and the shots/EYE4/native_scale.txt
    a human was pointed at was a hand-redirected capture from Dec 1, still asserting a verdict the
    amended gate had already reversed. An artifact nobody writes is an artifact nobody regenerates.
    """
    LINES.append(s)
    sys.stdout.write(s + "\n")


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

emit("NATIVE-PIXEL SCALE OF THE EYE LAW (the probe measures the same geometry at UP=%d"
      " with NEAREST, so these are duplicated samples, not detail)" % UP)
emit("THE 'eye r px' COLUMN IS A RADIUS. A size across the eye is double it; the fleet range is")
emit("printed at the foot of this report. The V-44 card quoted the radius column as a diameter,")
emit("which is how it came to say 0.5 to 2.8 px where the measured diameters are 1.0 to 2.3 px.")
emit("%-22s %-9s %9s %10s %11s %13s %8s"
      % ("species", "verdict", "eye r px", "eye dia px", "fish w x h px", "eye area px", "cell"))
for stem, v, nr, cw, ch, r, area, cell in sorted(rows, key=lambda x: (x[1], x[2])):
    emit("%-22s %-9s %9.2f %10.2f %11s %13.1f %8s"
          % (stem, v, nr, 2 * nr, "%.0fx%.0f" % (cw, ch), area, cell))
for cls in ("FAIL", "PASS"):
    g = [x for x in rows if x[1] == cls]
    emit("\n%s group: median native eye radius %.2f px, median eye area %.1f px, "
          "median fish %.0fx%.0f px"
          % (cls, float(np.median([x[2] for x in g])), float(np.median([x[6] for x in g])),
             float(np.median([x[3] for x in g])), float(np.median([x[4] for x in g]))))

_fails_now = sorted(k[:-2] for k, rec in sp.items() if rec.get("verdict") == "FAIL")
emit("\n\nTHE ACTUAL PIXELS THE LAW IS JUDGING (native luma, 9x9 around each anchor;"
     "\n '.' = transparent background, digits = brightness band 0-9)")
emit("   The %d species the gate fails on today's snapshot: %s. This list is read from the"
     % (len(_fails_now), ", ".join(_fails_now)))
emit("   snapshot rather than hard-coded, which is how an earlier draft of this file kept")
emit("   dumping pixels for a fish the amended gate had already cleared.")
for stem in _fails_now:
    rec = sp[stem + "_r"]
    cell = erp.split_cells(os.path.join(FISH, rec["sheet"]))[rec["head_on_cell"]]
    big = np.asarray(Image.fromarray(cell).resize((cell.shape[1] * UP, cell.shape[0] * UP),
                                                  Image.NEAREST))
    L = erp.lum(big)
    M = big[..., 3] > erp.ALPHA
    cy, cx = rec["measure"]["disc"]["pos"][1] // UP, rec["measure"]["disc"]["pos"][0] // UP
    rad = int(np.ceil(rec["measure"]["disc"]["r"] / float(UP))) + 3
    emit("\n%s  (anchor at native %d,%d, eye radius %.2f px, disc r=%d in UP space)"
          % (stem, cx, cy, rec["measure"]["disc"]["r"] / float(UP), rec["measure"]["disc"]["r"]))
    emit("      " + "".join("%4d" % (x + cx) for x in range(-rad, rad + 1)))
    for y in range(max(0, cy - rad), min(L.shape[0] // UP, cy + rad + 1)):
        line = ""
        for x in range(max(0, cx - rad), min(L.shape[1] // UP, cx + rad + 1)):
            if not M[y * UP, x * UP]:
                line += "   ."
            else:
                line += "   %d" % int(min(9, L[y * UP, x * UP] // 25.6))
        emit("%4d%s" % (y, line))
    emit("      ^ = the anchor the verdict was measured on: %s" % rec["measure"].get("reason", ""))

_dia = sorted(2.0 * x[2] for x in rows)
emit("\nFLEET RANGE, measured: the %d head-on eyes on this snapshot measure %.2f to %.2f native px"
     % (len(_dia), _dia[0], _dia[-1]))
emit("ACROSS (median %.2f px). Radius is half these numbers, and the column above is a radius."
     % float(np.median(_dia)))
emit("Any claim about how small an eye is should quote THIS line, not the radius column: the V-44")
emit("card said '0.5 to 2.8 pixels across', which is the radius range read as a diameter.")
os.makedirs(SHOTS, exist_ok=True)
out = os.path.join(SHOTS, "native_scale.txt")
open(out, "w").write("\n".join(LINES) + "\n")
sys.stdout.write("wrote %s %d bytes\n" % (out, os.path.getsize(out)))
