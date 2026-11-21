#!/usr/bin/env python3
"""Assemble the LIFE-01 eel 4-cell creature sheet from the film negatives.

Fixed window law (calib json from eel_film_run): the burrow line is a fixed
canvas row, all four cells crop the SAME box around it - the fixed-base law
(no sliding sprite); emergence/sway move the eel inside the window.
Cells: f0 peek, f1/f2 extended sway pair, f3 retract/hidden = EMPTY transparent
(ground-plate law). Art resolution: film window / 6.6 -> cell 71x206, sheet 284x206 straight-alpha RGBA
(runtime creature contract, images/creatures/).
"""
import json
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, '..', 'shots')
DIV = 6.6

calib = json.load(open(os.path.join(SHOTS, 'LIFE01-eel-calib.json')))
cx, burrow = calib['nose0']['x'], calib['burrow_py']
ww, wh = calib['window_px']
box = (int(round(cx - ww / 2)), int(round(burrow - wh)), int(round(cx + ww / 2)), int(round(burrow)))
cell_w, cell_h = int(round(ww / DIV)), int(round(wh / DIV))

cells = []
for i in range(4):
    src = os.path.join(SHOTS, 'LIFE01-eel-f%d.png' % i)
    im = Image.open(src).convert('RGBA') if i < 3 else Image.new('RGBA', (700, 4000), (0, 0, 0, 0))
    crop = im.crop(box)
    # facing law: the film camera saw the snout left -> _r (right-facing) mirrors.
    crop = crop.transpose(Image.FLIP_LEFT_RIGHT)
    a = np.asarray(crop.resize((cell_w, cell_h), Image.LANCZOS)).copy()
    # corner transparency law: alpha is the only matte - flatten premul artefacts
    a[..., 3] = np.where(a[..., 3] < 40, 0, a[..., 3])
    cells.append(a)
    print('f%d: %d opaque px in cell' % (i, int((a[..., 3] > 128).sum())))
sheet = np.concatenate(cells, axis=1)
out = os.path.join(HERE, 'garden_eel_creature_r.png')
Image.fromarray(sheet, 'RGBA').save(out)
print('wrote', out, sheet.shape[1], 'x', sheet.shape[0])
