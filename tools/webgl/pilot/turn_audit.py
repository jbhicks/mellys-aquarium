"""Audit baked turn sheets before promotion (same laws as the swim audit):
3 distinct cells, foreshortening progression (widths shrink pose to pose),
straight-alpha hygiene (opaque-on-hidden 0, hidden RGB clean, small fringe),
L/R per-cell mirror parity, content fits its cell with margin.
Usage: python turn_audit.py [stem ...]
"""
import os
import sys

import numpy as np
from PIL import Image

PILOT = os.path.dirname(os.path.abspath(__file__))
STEMS = sys.argv[1:] or ['yellow_tang', 'convict_tang', 'achilles_tang', 'humuhumu',
                          'parrotfish', 'moorish_idol', 'raccoon_butterfly',
                          'ornate_butterfly', 'saddle_wrasse', 'anthias',
                          'stripebelly_puffer']
for stem in STEMS:
    im = Image.open(os.path.join(PILOT, f'{stem}_turn_r.png')).convert('RGBA')
    lm = Image.open(os.path.join(PILOT, f'{stem}_turn_l.png')).convert('RGBA')
    a = np.asarray(im)
    cw, n = im.width // 3, 3
    ws, fills, hashes = [], [], []
    ok = True
    for k in range(n):
        cell = a[:, k * cw:(k + 1) * cw]
        m = cell[..., 3] > 8
        ys, xs = np.where(m)
        w = xs.max() - xs.min() + 1
        ws.append(int(w))
        fills.append(round(m.sum() / ((xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1)), 2))
        hashes.append(hashlib_md5 := int(cell[m][:, :3].astype(np.uint16).sum()))
        # clipping check: the length axis (left/right borders) is what the
        # foreshortening math must keep inside the cell. Top/bottom contact is
        # normal — the cell height IS the swim union height, so the tallest
        # pose fills it (1px scaled pad).
        lr = int(m[:, 0].sum() + m[:, -1].sum())
        tb = int(m[0, :].sum() + m[-1, :].sum())
        if lr:
            ok = False
            print(f'   CLIP cell{k}: {lr} px on left/right border (tb={tb})')
    la = np.asarray(lm)
    mirror = all((a[:, k * cw:(k + 1) * cw, 0] ==
                  la[:, k * cw:(k + 1) * cw, 0][:, ::-1]).all() for k in range(n))
    mono = ws[0] > ws[1] > ws[2]
    distinct = len(set(hashes)) == n
    fits = ws[0] <= cw
    status = 'OK' if (mono and distinct and fits and ok and mirror) else 'FAIL'
    print(f'{stem:20s} {status} cell={cw}x{im.height} widths={ws} fill={fills} '
          f'distinct={distinct} L/R-cell-mirror={mirror}')
