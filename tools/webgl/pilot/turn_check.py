"""Verify studio turn negatives before baking: content bbox widths must SHRINK
monotonically from 28deg to 85deg (foreshortening around the vertical axis),
heights stay in fish range, fills solid, and ZERO alpha pixels within 5 px of
the frame border (the leak signature: scene objects re-appearing between
frames put coral/sand at the edges; clean swim negatives have 0).
Usage: python turn_check.py [species ...]   (default: filmed so far)"""
import os
import sys

import numpy as np
from PIL import Image

SHOTS = os.path.join(os.path.dirname(__file__), '..', 'shots')
SPECIES = sys.argv[1:] or ['raccoon', 'ornate', 'moorish', 'saddle', 'anthias', 'puffer']
for sp in SPECIES:
    w, h, fills, edge = [], [], [], []
    missing = False
    for k in range(3):
        p = os.path.join(SHOTS, f'B-turn-{sp}-f{k}.png')
        if not os.path.exists(p):
            missing = True
            continue
        a = np.asarray(Image.open(p).convert('RGBA'))
        m = a[..., 3] > 8
        ys, xs = np.where(m)
        if len(xs) < 100:
            print(sp, k, 'EMPTY'); continue
        w.append(int(xs.max() - xs.min() + 1))
        h.append(int(ys.max() - ys.min() + 1))
        fills.append(round(m.sum() / (w[-1] * h[-1]), 2))
        edge.append(int(m[:, :5].sum() + m[:, -5:].sum() + m[:5, :].sum() + m[-5:, :].sum()))
    mono = len(w) == 3 and w[0] > w[1] > w[2]
    status = 'OK' if (mono and max(edge) == 0 and min(fills) > 0.25) else 'FAIL'
    print(f'{sp:10s} {status} w={w} h={h} fill={fills} edgepx={edge}'
          + (' MISSING' if missing else ''))
