"""Generate the eye-law reformulation evidence sheet (VERIFY-37 / SUNLIT-DOMAIN).

Head-on cell cropped to the HEAD (the _r sheet faces right, so the head is the
right-hand part of the content box), upscaled NEAREST, one card per gated
species grouped by class. Written to tools/webgl/shots/EYE-SUNLIT/.
"""
import glob
import os
import sys
import os as _pf_os, sys as _pf_sys
_pf_d = _pf_os.path.dirname(_pf_os.path.abspath(__file__))
while _pf_d != _pf_os.path.dirname(_pf_d) and not _pf_os.path.exists(
        _pf_os.path.join(_pf_d, "tools", "webgl", "pilot", "panel_font.py")):
    _pf_d = _pf_os.path.dirname(_pf_d)          # walk to the repo root, wherever this file sits
_pf_sys.path.insert(0, _pf_os.path.join(_pf_d, "tools", "webgl", "pilot"))
import panel_font  # one legible font resolver; raises instead of drawing unreadably


sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import eye_readability_probe as e

OUT = os.path.join(e.ROOT, "tools", "webgl", "shots", "EYE-SUNLIT")
os.makedirs(OUT, exist_ok=True)

COLS = 3
CARD_W, CARD_H = 420, 250
IMG_BOX = (CARD_W - 16, 150)
PAD = 10
CELL_ZOOM = 2


def font(sz):
    """One resolver, and it honours the size asked for (see diet_f12_legend.py)."""
    return panel_font.load(panel_font.SANS, sz, "evidence label")


def whole_cell(arr, m):
    """Whole head-on cell at CELL_ZOOM with the detector's own anchor marked.

    The sheet must show the anatomy in context: a tight crop of a 1-2 px pupil
    is unreadable, and the point of the evidence is that the CLASS came from the
    measured head luminance, not from a lucky crop."""
    h, w = arr.shape[:2]
    big = np.asarray(Image.fromarray(arr).resize((w * CELL_ZOOM, h * CELL_ZOOM), Image.NEAREST))
    out = Image.fromarray(big)
    dr2 = ImageDraw.Draw(out)
    d = m.get("disc") or {}
    pos = d.get("pos")
    if pos:
        r6 = d.get("r", 6)
        cx, cy = pos[0] / 6.0 * CELL_ZOOM, pos[1] / 6.0 * CELL_ZOOM
        rr = max(6, r6 / 6.0 * CELL_ZOOM + 4)
        dr2.rectangle([cx - rr, cy - rr, cx + rr, cy + rr], outline=(255, 40, 40), width=2)
    return out


rows = []
for p in sorted(glob.glob(os.path.join(e.FISH, "turn2_*_r.png"))):
    if "cleaner" in os.path.basename(p):
        continue
    stem = os.path.basename(p)[len("turn2_"):-len(".png")]
    base = stem[:-2]
    if base in e.NO_FACE or base in e.LAW_GAP:
        continue
    cell = e.ADJ_HEAD_ON.get(base, e.HEAD_ON_CELL)
    arr = e.split_cells(p)[cell]
    m0 = e.measure_cell(arr)
    rows.append((base, whole_cell(arr, m0), m0))

ORDER = {"PASS": 0, "FAIL": 1, "OUT-OF-RANGE": 2}
rows.sort(key=lambda r: (ORDER.get(r[2].get("verdict"), 3), r[2].get("head_mean_luma", 0)))

n_rows = (len(rows) + COLS - 1) // COLS
W = COLS * CARD_W + (COLS + 1) * PAD
H = 92 + n_rows * (CARD_H + PAD) + PAD
im = Image.new("RGB", (W, H), (8, 16, 20))
dr = ImageDraw.Draw(im)
big = font(20)
small = font(13)
mid = font(15)
dr.text((PAD, PAD), "FISH-ART-10 / VERIFY-37 — eye law now a CALIBRATION DOMAIN (2026-12-01)",
        font=big, fill=(240, 240, 240))
dr.text((PAD, PAD + 28), "green = cleared PASS   red = in-domain defect (unchanged)   amber = OUT-OF-RANGE: "
        "head above the brightest cleared PASS (%.1f), measured and reported, no verdict" % e.SUNLIT_HEAD_MAX,
        font=small, fill=(170, 200, 210))
dr.text((PAD, PAD + 46), "the ring law is a head-mean self-reference: brightening the ring raises the head mean too, "
        "so above the demonstrated range no amount of art can satisfy it.", font=small, fill=(150, 180, 190))

COLOR = {"PASS": (90, 220, 120), "FAIL": (245, 105, 105), "OUT-OF-RANGE": (240, 200, 85)}

for i, (base, cell, m) in enumerate(rows):
    cx = PAD + (i % COLS) * (CARD_W + PAD)
    cy = 92 + (i // COLS) * (CARD_H + PAD)
    dr.rectangle([cx, cy, cx + CARD_W, cy + CARD_H], outline=(40, 60, 70))
    v = m.get("verdict", "?")
    tile = cell
    im.paste(tile, (cx + 6, cy + 6 + (IMG_BOX[1] - tile.height) // 2), tile)
    d = m.get("disc") or {}
    dr.text((cx + 8, cy + 4), f"{base}", font=mid, fill=COLOR.get(v, (230, 230, 230)))
    dr.text((cx + CARD_W - 92, cy + 4), v, font=mid, fill=COLOR.get(v, (230, 230, 230)))
    l1 = "head %.1f   disc %.1f (%.2fx)   ring %.1f (%.2fx)" % (
        m.get("head_mean_luma", 0), d.get("disc_luma", 0), d.get("disc_over_head", 0),
        d.get("ring_luma", 0), d.get("ring_over_head", 0))
    l2 = "arc %.2f   segments %s   %s" % (
        d.get("arc", 0), (m.get("eye_row") or {}).get("n_segments", "-"),
        "in domain" if v != "OUT-OF-RANGE" else "no verdict")
    dr.text((cx + 8, cy + IMG_BOX[1] + 10), l1, font=small, fill=(205, 215, 225))
    dr.text((cx + 8, cy + IMG_BOX[1] + 28), l2, font=small, fill=(205, 215, 225))
    tail = m.get("advisory") or (m.get("reason") if v == "FAIL" else "")
    dr.text((cx + 8, cy + IMG_BOX[1] + 46), tail[:62], font=small, fill=COLOR.get(v, (200, 200, 200)))
    if len(tail) > 62:
        dr.text((cx + 8, cy + IMG_BOX[1] + 62), tail[62:124], font=small, fill=COLOR.get(v, (200, 200, 200)))

png = os.path.join(OUT, "eye_sunlit_domain.png")
im.save(png)
print("wrote", png, im.size)
