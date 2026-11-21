#!/usr/bin/env python3
"""Assemble the LIFE-02 moray 4-cell creature sheet from the film negatives.

Fixed window law (calib json from moray_film_run): the crevice chord is a fixed
canvas COLUMN (all four cells crop the SAME box) - the fixed-base law, no
sliding sprite; emergence/sway move the moray inside the window. Cells:
f0 peek, f1/f2 extended sway pair, f3 retract/hidden = EMPTY transparent
(ground-plate law; crevice rock is a separate substrate element, REEF-07-class
pending clause like the eel burrow).
Facing law is measured, not assumed: calib nose_dir=+1 filmed the snout
screen-right, so _r needs no mirror (the eel lane mirrored - different rotation).
Art resolution: film window / 6.6 -> cell 185x136, sheet 740x136 straight-alpha
RGBA (runtime creature contract, images/creatures/).
"""
import json
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, '..', 'shots')
DIV = 6.6

calib = json.load(open(os.path.join(SHOTS, 'LIFE02-moray-calib.json')))
cy = calib['nose0']['y']
cx, ww, wh = calib['crease_px'], *calib['window_px']
assert calib['nose_dir'] > 0, 'film law assumed nose screen-right; re-derive crop'
box = (int(round(cx)), int(round(cy - wh / 2)), int(round(cx + ww)), int(round(cy + wh / 2)))
cell_w, cell_h = int(round(ww / DIV)), int(round(wh / DIV))

cells = []
for i in range(4):
    src = os.path.join(SHOTS, 'LIFE02-moray-f%d.png' % i)
    im = Image.open(src).convert('RGBA') if i < 3 else Image.new('RGBA', (4000, 2600), (0, 0, 0, 0))
    crop = im.crop(box)
    a = np.asarray(crop.resize((cell_w, cell_h), Image.LANCZOS)).copy()
    # corner transparency law: alpha is the only matte - flatten premul artefacts
    a[..., 3] = np.where(a[..., 3] < 40, 0, a[..., 3])
    cells.append(a)
    print('f%d: %d opaque px in cell' % (i, int((a[..., 3] > 128).sum())))
sheet = np.concatenate(cells, axis=1)
out = os.path.join(HERE, 'moray_creature_r.png')
Image.fromarray(sheet, 'RGBA').save(out)
# _l law: per-cell mirror (the cell index IS the frame number at runtime);
# mirroring the whole sheet would also reorder frames - the first draft did both,
# which re-created _r, caught by the contact-sheet eye check.
lr = np.concatenate([c[:, ::-1, :] for c in cells], axis=1)
Image.fromarray(lr, 'RGBA').save(os.path.join(HERE, 'moray_creature_l.png'))
print('wrote', out, sheet.shape[1], 'x', sheet.shape[0])
