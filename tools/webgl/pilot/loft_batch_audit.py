"""Audit the five loft-batch studio12 sheets before promotion (same checks as
moorish_audit.py — archived to pilot/archive/ 2026-11-24, BAKE-05 — parameterized):
12 distinct cells, straight-alpha hygiene
(hidden px RGB-clean, no opaque-on-hidden, small fringe), per-cell fill,
centroid drift, L/R byte-mirror parity, and luminance parity vs the fishcore
sheets in pilot/fish_restore (the human-reviewed look).
Usage: python loft_batch_audit.py [name:cell ...]
"""
import os
import sys
import numpy as np
from PIL import Image

PILOT = os.path.dirname(__file__)
RESTORE = os.path.join(PILOT, 'fish_restore')
BATCH = [('raccoon_butterfly', 105), ('ornate_butterfly', 100), ('saddle_wrasse', 130),
         ('anthias', 75), ('stripebelly_puffer', 90)]
lum = lambda m: 0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]


def stats(path, cell_w):
    im = Image.open(path).convert('RGBA')
    a = np.asarray(im)
    n = im.width // cell_w
    fills, means, cents, distinct = [], [], [], []
    for k in range(n):
        cell = a[:, k * cell_w:(k + 1) * cell_w]
        m = cell[..., 3] > 8
        if not m.any():
            fills.append(0); means.append((0, 0, 0)); cents.append((0, 0)); continue
        ys, xs = np.where(m)
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        fills.append(m.sum() / max((x1 - x0 + 1) * (y1 - y0 + 1), 1))
        means.append(tuple(int(v) for v in cell[..., :3][m].mean(0)))
        cents.append(((x0 + x1) / 2, (y0 + y1) / 2))
        distinct.append(cell[m][:, :3].astype(np.uint16).sum())
    inv = a[..., 3] <= 8
    inv_rgb = a[..., :3][inv].max() if inv.any() else -1
    mid_band = ((a[..., 3] > 8) & (a[..., 3] < 40)).mean()
    opaque_bg = (a[..., 3] > 150)[inv].sum() if inv.any() else 0
    return {'im': im, 'a': a, 'n': n, 'fills': fills, 'means': means, 'cents': cents,
            'distinct': len(set(distinct)), 'inv_rgb_max': int(inv_rgb),
            'fringe': float(mid_band), 'opaque_bg': int(opaque_bg)}


args = sys.argv[1:]
jobs = []
if args:
    for s in args:
        nm, cw = s.rsplit(':', 1)
        jobs.append((nm, int(cw)))
else:
    jobs = BATCH

for name, cw in jobs:
    # yellow_tang keeps the legacy pilot names (pilot_bake: tang_studio12)
    tag = {'yellow_tang': 'tang_studio12'}.get(name, f'{name}_studio12')
    r = stats(os.path.join(PILOT, f'{tag}_r.png'), cw)
    l = stats(os.path.join(PILOT, f'{tag}_l.png'), cw)
    cx = [c[0] for c in r['cents']]; cy = [c[1] for c in r['cents']]
    lums = [lum(m) for m in r['means'] if sum(m)]
    lr = (r['a'][..., 0] == l['a'][..., 0][:, ::-1]).mean()
    line = (f'{name:20s} {r["im"].width}x{r["im"].height} {r["n"]}f distinct={r["distinct"]}/{r["n"]} '
            f'fill={min(r["fills"]):.2f}-{max(r["fills"]):.2f} drift=({max(cx)-min(cx):.0f},{max(cy)-min(cy):.0f}) '
            f'lum med={np.median(lums):.0f} range={min(lums):.0f}-{max(lums):.0f}')
    print(line)
    print(f'   alpha: hidden-RGBmax={r["inv_rgb_max"]} fringe={r["fringe"]:.3f} opaque-on-hidden={r["opaque_bg"]} '
          f'L/R mirror={lr:.4f}')
    fp = os.path.join(RESTORE, f'{name}_r.png')
    if os.path.exists(fp):
        fa = np.asarray(Image.open(fp).convert('RGBA'))
        fm = fa[..., 3] > 8
        fmean = fa[..., :3][fm].mean(0)
        print(f'   fishcore ref lum={lum(fmean):.0f}  delta(med)={np.median(lums)-lum(fmean):+.0f}')
