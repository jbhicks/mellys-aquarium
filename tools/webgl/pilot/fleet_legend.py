"""fleet_legend.py - labeled fleet legend (standard fidelity gate contact sheet).

Builds the legend from the FRESH J-set frames (shots/J-fish-<id>.png, produced
by capture_fish_runner.py against the CURRENT production bytes - never AI-
redrawn art), one representative cruise frame per catalog species plus the
cleaner: fish segmented from the flat water backdrop, aspect-preserving into
uniform display boxes, accurate labels. Output goes to shots/ (outside git) for
human review; promote deliberately if kept as reference.

Usage: python fleet_legend.py [out.png]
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


import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, '..', 'shots')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SHOTS, 'LEGEND.png')

CELL_W, CELL_H, PAD, LABEL_H = 340, 200, 14, 26
BG = (16, 18, 30)


def segment(path):
    """Fish pixels cut out of the flat water backdrop -> RGBA crop."""
    im = Image.open(path).convert('RGB')
    a = np.asarray(im, dtype=np.float32) / 255
    border = np.concatenate([a[0, :], a[-1, :], a[:, 0], a[:, -1]])
    bg = np.median(border, axis=0)
    mask = np.sqrt(((a - bg) ** 2).sum(-1)) > 0.12
    ys, xs = np.nonzero(mask)
    if len(xs) < 100:
        return None
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    rgb = np.asarray(im)
    alpha = (mask * 255).astype(np.uint8)
    cut = np.dstack([rgb, alpha])[box[1]:box[3], box[0]:box[2]]
    return Image.fromarray(cut, 'RGBA')


def main():
    ids = sorted(os.path.basename(p)[7:-4]
                 for p in glob.glob(os.path.join(SHOTS, 'J-fish-*.png'))
                 if not p.endswith('-sil.png'))
    if not ids:
        sys.exit('no J-fish-*.png shots found - run capture_fish_runner.py first')
    cols = 4
    rows = -(-len(ids) // cols)
    sheet = Image.new('RGB', (cols * (CELL_W + PAD) + PAD,
                             rows * (CELL_H + LABEL_H + PAD) + PAD), BG)
    draw = ImageDraw.Draw(sheet)
    font = panel_font.load(panel_font.SANS, 15, "label")
    for i, sid in enumerate(ids):
        fish = segment(os.path.join(SHOTS, f'J-fish-{sid}.png'))
        r, c = divmod(i, cols)
        x = PAD + c * (CELL_W + PAD)
        y = PAD + r * (CELL_H + LABEL_H + PAD)
        if fish is None:
            # The ghost warning is the one line on this sheet a human MUST be able to read, and it was
            # the only site left drawing in PIL's built-in bitmap face (measured widest ghost string
            # 243.2 px against CELL_W 340, so a real 15 px face fits the cell without touching the next).
            draw.text((x + 6, y + CELL_H // 2), f'{sid}: GHOST FRAME', 'red', font=font)
            continue
        scale = min(CELL_W / fish.width, CELL_H / fish.height)
        w, h = round(fish.width * scale), round(fish.height * scale)
        fish = fish.resize((w, h), Image.LANCZOS)
        sheet.paste(fish, (x + (CELL_W - w) // 2, y + (CELL_H - h) // 2), fish)
        draw.text((x + 6, y + CELL_H + 6), sid.replace('_', ' '), (210, 220, 235), font)
    sheet.save(OUT)
    print('wrote', OUT, len(ids), 'species')


if __name__ == '__main__':
    main()
