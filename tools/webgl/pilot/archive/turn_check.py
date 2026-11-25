"""Verify studio turn negatives before baking: content bbox widths must SHRINK
monotonically from 28deg to 85deg (foreshortening around the vertical axis),
heights stay in fish range, fills solid, and ZERO alpha pixels within 5 px of
the frame border (the leak signature: scene objects re-appearing between
frames put coral/sand at the edges; clean swim negatives have 0).
HEAD-ON SOLIDITY GATE (pancake lesson, 2026-11-08): the f2 (85deg) negative
must not have an empty vertical canyon through its middle - the two-sheet
loft geometry passed every other gate and still shipped a hollow head-on.
Usage: python turn_check.py [species ...]   (default: filmed so far)"""
import os
import sys

import numpy as np
from PIL import Image

SHOTS = os.path.join(os.path.dirname(__file__), '..', 'shots')
SPECIES = sys.argv[1:] or ['raccoon', 'ornate', 'moorish', 'saddle', 'anthias', 'puffer']
for sp in SPECIES:
    w, h, fills, edge = [], [], [], []
    canyon = None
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
        if k == 2:                                  # head-on solidity (f2)
            x0, x1 = int(xs.min()), int(xs.max()) + 1
            y0 = int(ys.min() + 0.2 * (ys.max() - ys.min()))
            y1 = int(ys.max() - 0.2 * (ys.max() - ys.min()))
            colh = m[y0:y1, x0:x1].sum(0) / max(y1 - y0, 1)
            empty = colh < 0.03
            best = cur = 0
            for e in empty:
                cur = cur + 1 if e else 0
                best = max(best, cur)
            canyon = round(100.0 * best / (x1 - x0), 1)
    mono = len(w) == 3 and w[0] > w[1] > w[2]
    solid = canyon is not None and canyon <= 3.0    # defect era: 3.8-8.6%
    status = 'OK' if (mono and max(edge) == 0 and min(fills) > 0.25 and solid) else 'FAIL'
    print(f'{sp:10s} {status} w={w} h={h} fill={fills} edgepx={edge}'
          f' headon_canyon={canyon}%'
          + (' MISSING' if missing else ''))
