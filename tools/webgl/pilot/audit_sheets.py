"""Audit A's be27c0f production sheets: coverage, luminance parity vs fishcore
means, solid-vs-ghost fill, frame alignment. Names vs catalog: channel loads
yellow_tang/convict_tang/achilles_tang/parrotfish/humuhumu/spotfin; A baked
yellow/convict/achilles/parrot/butterfly (+humuhumu/spotfin match)."""
import os
import numpy as np
from PIL import Image

D = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'images', 'fish'))
CELL = {'yellow': 110, 'achilles': 110, 'convict': 100, 'parrot': 150,
        'butterfly': 100, 'humuhumu': 115, 'spotfin': 100,
        'yellow_tang': 110, 'convict_tang': 100, 'achilles_tang': 110,
        'parrotfish': 150}
# fishcore reference means (human-reviewed era) + my studio12 means
REF = {'yellow': (158, 139, 42), 'achilles': (60, 45, 30), 'convict': (139, 135, 100),
       'parrot': (106, 130, 112), 'butterfly': (150, 140, 120),
       'humuhumu': (120, 100, 75), 'spotfin': (140, 150, 140)}

for tag in sorted(CELL):
    p = os.path.join(D, tag + '_r.png')
    if not os.path.exists(p):
        print(f'{tag:14s} ABSENT')
        continue
    im = Image.open(p).convert('RGBA')
    a = np.asarray(im)
    n = max(1, round(im.width / CELL[tag]))
    cw = im.width // n
    fills, means, cents = [], [], []
    for k in range(n):
        cell = a[:, k * cw:(k + 1) * cw]
        m = cell[..., 3] > 8
        if not m.any():
            fills.append(0); means.append((0, 0, 0)); continue
        ys, xs = np.where(m)
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        fills.append(m.sum() / max((x1 - x0 + 1) * (y1 - y0 + 1), 1))
        means.append(tuple(int(v) for v in cell[..., :3][m].mean(0)))
        cents.append(((x0 + x1) / 2, (y0 + y1) / 2))
    mm = np.array(means, float)
    lum = float((mm @ [0.2126, 0.7152, 0.0722]).mean())
    cx = [c[0] for c in cents]; cy = [c[1] for c in cents]
    ref = REF.get(tag.replace('_tang', '').replace('fish', '')) or REF.get(tag.split('_')[0], None)
    print(f'{tag:14s} {im.width}x{im.height} {n}f cell={cw}x{im.height} '
          f'fill={min(fills):.2f}/{np.median(fills):.2f} mean={means[n//2]} lum={lum:.0f} '
          f'drift x={max(cx)-min(cx):.0f} y={max(cy)-min(cy):.0f}')
