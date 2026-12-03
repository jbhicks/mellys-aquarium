#!/usr/bin/env python3
"""eye_anchor_exhibit.py - the evidence sheet for the four in-domain eye defects.

WHY THIS EXISTS. eye_native_scale.py measured that the head-on eye law judges eyes
of 0.5-2.8 NATIVE pixels (fleet-wide - even the cleared PASS anchors), because the
head-on turn2 cells are 27-74 px tall and the probe measures them at UP=6 NEAREST,
which duplicates samples instead of adding detail. So a human cannot simply "look at
the eye" at native scale, and the gate's numbers (arc 0.335 vs a 0.35 floor) are
sub-pixel margins. This sheet shows BOTH views per species so the two can be
compared honestly:
  LEFT  NEAREST - exactly the samples the law scores (blocky = duplicated pixels)
  RIGHT LANCZOS - an interpolation, for the human eye only; the law never sees this
plus the anchor the verdict was measured on, and the eye band the L2 law searches.
"""
import importlib.util
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")
SPECIES = ["anthias", "garibaldi_damselfish", "mandarin_fish", "stripebelly_puffer"]
SCALE = 14

_spec = importlib.util.spec_from_file_location("erp", os.path.join(HERE, "eye_readability_probe.py"))
erp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(erp)


def main():
    js = sys.argv[1] if len(sys.argv) > 1 else None      # None = the tracked published snapshot
    out_dir = os.path.join(ROOT, "tools", "webgl", "shots", "EYE4")
    os.makedirs(out_dir, exist_ok=True)
    sp = erp.load_fleet(js)["species"]
    integ = {}
    ip = os.path.join(out_dir, "anchor_integrity.json")
    if os.path.exists(ip):
        integ = {x["stem"]: x for x in json.load(open(ip))}

    panels = []
    for stem in SPECIES:
        rec = sp[stem + "_r"]
        m = rec["measure"]
        dc = m["disc"]
        cell = erp.split_cells(os.path.join(FISH, rec["sheet"]))[rec["head_on_cell"]]
        a = cell[..., 3] > erp.ALPHA
        ys, xs = np.where(a)
        # crop to the eye band the law actually searches (EYE_BAND fraction of content
        # height) plus context, so 14x zoom fits on a page
        top, bot = ys.min(), ys.max()
        ch = bot - top + 1
        b0 = erp.EYE_BAND[0] if isinstance(erp.EYE_BAND, tuple) else erp.EYE_BAND[0]
        y_lo = max(0, top + int(b0 * ch) - 6)
        y_hi = min(cell.shape[0], top + int(0.72 * ch) + 6)
        x_lo, x_hi = max(0, xs.min() - 4), min(cell.shape[1], xs.max() + 5)
        sub = cell[y_lo:y_hi, x_lo:x_hi]
        sub = Image.fromarray(sub).convert("RGB")
        near = sub.resize((sub.width * SCALE, sub.height * SCALE), Image.NEAREST)
        smooth = sub.resize((sub.width * SCALE, sub.height * SCALE), Image.LANCZOS)
        for im, col in ((near, (0, 235, 255)), (smooth, (255, 200, 60))):
            cx = (dc["pos"][0] / float(erp.UP) - x_lo) * SCALE
            cy = (dc["pos"][1] / float(erp.UP) - y_lo) * SCALE
            rr = max(6.0, dc["r"] / float(erp.UP) * SCALE)
            d = ImageDraw.Draw(im)
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=col, width=3)
            d.line([(cx - 10, cy), (cx + 10, cy)], fill=col, width=2)
            d.line([(cx, cy - 10), (cx, cy + 10)], fill=col, width=2)
        gap = 18
        combo = Image.new("RGB", (near.width + smooth.width + gap, near.height), (16, 22, 28))
        combo.paste(near, (0, 0))
        combo.paste(smooth, (near.width + gap, 0))
        panels.append((stem, rec, combo))

    w = max(p[2].width for p in panels) + 24
    head = 132
    sheet = Image.new("RGB", (w, sum(p[2].height for p in panels) + head
                              + 92 * len(panels) + 12), (16, 22, 28))
    d = ImageDraw.Draw(sheet)
    d.text((12, 8), "THE FOUR IN-DOMAIN EYE DEFECTS - at the resolution the law actually has",
           fill=(255, 226, 120))
    d.text((12, 26), "LEFT = NEAREST, the exact samples the gate scores. RIGHT = LANCZOS, an"
           " interpolation for the human eye only.", fill=(205, 216, 228))
    d.text((12, 42), "Head-on turn2 cells are %s px of fish; the eye is a NATIVE %s px structure,"
           " measured at UP=%d by duplication." % ("27-74", "0.5-2.8", erp.UP), fill=(150, 200, 255))
    d.text((12, 58), "CYAN ring = the anchor the verdict was measured on (radius = the law's own"
           " disc radius).", fill=(140, 152, 166))
    d.text((12, 74), "Ring size is drawn to scale, so a ring bigger than the visible eye IS the"
           " finding.", fill=(255, 150, 140))
    y = head
    for stem, rec, combo in panels:
        m = rec["measure"]
        dc = m["disc"]
        x = integ.get(stem, {})
        er = m.get("eye_row", {})
        d.text((12, y), "%s   %s   cell %d   verdict %s" % (stem, rec["sheet"], rec["head_on_cell"],
                                                            rec["verdict"]), fill=(235, 240, 245))
        d.text((12, y + 15), "   native eye radius %.2f px   fish %.0fx%.0f px   arc %.2f   ring/head"
               " %.2fx   ring/disc %.2fx" % (dc["r"] / float(erp.UP), m["content_wh"][0] / float(erp.UP),
                                            m["content_wh"][1] / float(erp.UP), dc["arc"],
                                            dc["ring_over_head"], dc["ring_over_disc"]),
               fill=(255, 226, 120))
        d.text((12, y + 30), "   L1: %s   |   L2 segments %d   bg_in_ring %s (0.000 for 5 of 7 cleared"
               " PASS anchors)" % (rec["verdict"], er.get("n_segments", -1), x.get("bg_in_ring")),
               fill=(255, 150, 140))
        sheet.paste(combo, (12, y + 48))
        y += combo.height + 92
    out = os.path.join(out_dir, "anchor_exhibit.png")
    sheet.save(out)
    print("wrote", out, sheet.size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
