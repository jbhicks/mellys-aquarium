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
import os as _pf_os, sys as _pf_sys
_pf_d = _pf_os.path.dirname(_pf_os.path.abspath(__file__))
while _pf_d != _pf_os.path.dirname(_pf_d) and not _pf_os.path.exists(
        _pf_os.path.join(_pf_d, "tools", "webgl", "pilot", "panel_font.py")):
    _pf_d = _pf_os.path.dirname(_pf_d)          # walk to the repo root, wherever this file sits
_pf_sys.path.insert(0, _pf_os.path.join(_pf_d, "tools", "webgl", "pilot"))
import panel_font  # one legible font resolver; raises instead of drawing unreadably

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

    title_f = panel_font.load(panel_font.SANS_BOLD, 19, "title")
    head_f = panel_font.load(panel_font.SANS_BOLD, 17, "heading")
    body_f = panel_font.load(panel_font.SANS, 15, "body")
    mono_f = panel_font.load(panel_font.MONO, 14, "mono")
    probe = ImageDraw.Draw(Image.new("RGB", (4, 4)))

    hdr_lines = [
        (title_f, "THE FOUR IN-DOMAIN EYE DEFECTS - at the resolution the law actually has",
         (255, 226, 120)),
        (body_f, "LEFT = NEAREST, the exact samples the gate scores. RIGHT = LANCZOS, an"
                 " interpolation for the human eye only.", (205, 216, 228)),
        (body_f, "Head-on turn2 cells are %s px of fish; the eye is a NATIVE %s px structure,"
                 " measured at UP=%d by duplication." % ("27-74", "0.5-2.8", erp.UP),
         (150, 200, 255)),
        (body_f, "CYAN ring = the anchor the verdict was measured on (radius = the law's own"
                 " disc radius).", (140, 152, 166)),
        (body_f, "Ring size is drawn to scale, so a ring bigger than the visible eye IS the"
                 " finding.", (255, 150, 140)),
    ]
    laid = []
    for stem, rec, combo in panels:
        m = rec["measure"]
        dc = m["disc"]
        x = integ.get(stem, {})
        er = m.get("eye_row", {})
        pl = [
            (head_f, "%s   %s   cell %d   verdict %s"
             % (stem, rec["sheet"], rec["head_on_cell"], rec["verdict"]), (235, 240, 245)),
            (mono_f, "   native eye radius %.2f px   fish %.0fx%.0f px   arc %.2f   ring/head"
                     " %.2fx   ring/disc %.2fx"
             % (dc["r"] / float(erp.UP), m["content_wh"][0] / float(erp.UP),
                m["content_wh"][1] / float(erp.UP), dc["arc"],
                dc["ring_over_head"], dc["ring_over_disc"]), (255, 226, 120)),
            (mono_f, "   L1: %s   |   L2 segments %d   bg_in_ring %s (0.000 for 5 of 7 cleared"
                     " PASS anchors)"
             % (rec["verdict"], er.get("n_segments", -1), x.get("bg_in_ring")), (255, 150, 140)),
        ]
        laid.append((combo, pl))

    LEAD, IMG_PAD, PANEL_GAP, HDR_GAP, MARG = 6, 10, 26, 18, 16
    all_text = list(hdr_lines) + [ln for _, pl in laid for ln in pl]
    widest_txt = max(probe.textlength(t, font=f) for f, t, _ in all_text)
    widest_img = max(combo.width for combo, _ in laid)
    w = int(max(widest_img, widest_txt) + 2 * MARG)
    total_h = MARG + sum(f.size + LEAD for f, _, _ in hdr_lines) + HDR_GAP
    for combo, pl in laid:
        total_h += sum(f.size + LEAD for f, _, _ in pl) + IMG_PAD + combo.height + PANEL_GAP
    total_h += MARG - PANEL_GAP
    sheet = Image.new("RGB", (w, int(total_h)), (16, 22, 28))
    d = ImageDraw.Draw(sheet)
    y = MARG
    for f, t, col in hdr_lines:
        d.text((MARG, y), t, font=f, fill=col)
        y += f.size + LEAD
    y += HDR_GAP
    for combo, pl in laid:
        for f, t, col in pl:
            d.text((MARG, y), t, font=f, fill=col)
            y += f.size + LEAD
        y += IMG_PAD
        sheet.paste(combo, (MARG, y))
        y += combo.height + PANEL_GAP
    over = [t[:42] for f, t, _ in all_text if probe.textlength(t, font=f) + MARG > sheet.width]
    if over:
        sys.exit("anchor_exhibit: %d caption line(s) wider than the %d px canvas, e.g. %r"
                 % (len(over), sheet.width, over[0]))
    if y - PANEL_GAP + MARG > sheet.height:
        sys.exit("anchor_exhibit: content height %d exceeds canvas height %d"
                 % (y - PANEL_GAP + MARG, sheet.height))
    out = os.path.join(out_dir, "anchor_exhibit.png")
    sheet.save(out)
    print("wrote", out, sheet.size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
