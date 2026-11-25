"""Luminance parity: studio-filmed vs fishcore era, per species.
Fishcore reference means from pilot/audit_sheets.py REF (human-reviewed era).
Production sheets in images/fish were promoted from studio art — measure them
the same way. If the accepted surgeonfish family dropped X lum when promoted,
that is the tolerance; moorish drop is judged against it."""
import os
import numpy as np
from PIL import Image

PILOT = os.path.dirname(__file__)
ROOT = os.path.abspath(os.path.join(PILOT, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
CELL = {'yellow_tang': 110, 'convict_tang': 100, 'achilles_tang': 110,
        'parrotfish': 150, 'moorish_idol': 140}
FISHCORE_REF = {'yellow_tang': (158, 139, 42), 'achilles_tang': (60, 45, 30),
                'convict_tang': (139, 135, 100), 'parrotfish': (106, 130, 112)}
lum = lambda m: 0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]

# 1) fishcore originals still on disk in the fish_restore backup?
restore = os.path.join(PILOT, 'fish_restore')
for f in sorted(os.listdir(restore)) if os.path.isdir(restore) else []:
    if f.endswith('_r.png'):
        tag = f[:-6]
        p = os.path.join(restore, f)
        a = np.asarray(Image.open(p).convert('RGBA'))
        m = a[..., 3] > 8
        if m.any():
            mean = a[..., :3][m].mean(0)
            print(f'restore fishcore {tag:20s} lum={lum(mean):.0f}')

# 2) promoted production sheets (studio art) per cell mean lum
for tag, cw in CELL.items():
    p = os.path.join(FISH, tag + '_r.png')
    if not os.path.exists(p):
        print(f'prod {tag}: ABSENT'); continue
    im = Image.open(p).convert('RGBA')
    a = np.asarray(im)
    n = im.width // cw
    lums = []
    for k in range(n):
        cell = a[:, k * cw:(k + 1) * cw]
        m = cell[..., 3] > 8
        if m.any():
            lums.append(lum(cell[..., :3][m].mean(0)))
    fc = FISHCORE_REF.get(tag)
    d = f'  (fishcore {lum(fc):.0f}, delta {np.mean(lums) - lum(fc):+.0f})' if fc else ''
    print(f'prod {tag:20s} {n}f med lum={np.median(lums):.0f} range {min(lums):.0f}-{max(lums):.0f}{d}')
