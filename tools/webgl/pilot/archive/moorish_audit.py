"""Audit the baked moorish idol library sheets before promotion:
- 12 x 140px cells, distinct frames (vs the dup-pair fishcore art they replace)
- straight (non-premultiplied) alpha: hidden px must be RGB-clean, edge px must
  not carry the A be27c0f opaque-water failure (alpha ~166 bg)
- per-cell fill (solidity), centroid drift (baker alignment)
- luminance parity vs the current fishcore moorish art (the human-reviewed look)
- L/R parity: left sheet is the mirror of the right sheet"""
import os
import numpy as np
from PIL import Image

PILOT = os.path.dirname(__file__)
ROOT = os.path.abspath(os.path.join(PILOT, '..', '..', '..'))
CELL = 140

def stats(path):
    im = Image.open(path).convert('RGBA')
    a = np.asarray(im)
    n = im.width // CELL
    fills, means, cents, distinct = [], [], [], []
    for k in range(n):
        cell = a[:, k * CELL:(k + 1) * CELL]
        m = cell[..., 3] > 8
        if not m.any():
            fills.append(0); means.append((0, 0, 0)); cents.append((0, 0)); continue
        ys, xs = np.where(m)
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        fills.append(m.sum() / max((x1 - x0 + 1) * (y1 - y0 + 1), 1))
        means.append(tuple(int(v) for v in cell[..., :3][m].mean(0)))
        cents.append(((x0 + x1) / 2, (y0 + y1) / 2))
        distinct.append(cell[m][:, :3].astype(np.uint16).sum())
    # alpha hygiene: fully-transparent pixels' RGB, and background-like alpha band
    inv = a[..., 3] <= 8
    inv_rgb = a[..., :3][inv].max() if inv.any() else -1
    mid_band = ((a[..., 3] > 8) & (a[..., 3] < 40)).mean()  # fringe, should be small
    opaque_bg = (a[..., 3] > 150)[inv].sum() if inv.any() else 0  # must be 0
    return {
        'im': im, 'a': a, 'n': n, 'fills': fills, 'means': means, 'cents': cents,
        'distinct': len(set(distinct)), 'inv_rgb_max': int(inv_rgb),
        'fringe': float(mid_band), 'opaque_bg': int(opaque_bg),
    }

r = stats(os.path.join(PILOT, 'moorish_idol_studio12_r.png'))
l = stats(os.path.join(PILOT, 'moorish_idol_studio12_l.png'))
lum = lambda m: 0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]
for tag, s in (('studio12_r', r), ('studio12_l', l)):
    cx = [c[0] for c in s['cents']]; cy = [c[1] for c in s['cents']]
    med = np.median(s['fills'])
    print(f"{tag}: {s['im'].width}x{s['im'].height} {s['n']}f  distinct={s['distinct']}/{s['n']}  "
          f"fill min/med={min(s['fills']):.2f}/{med:.2f}  "
          f"drift x={max(cx)-min(cx):.0f} y={max(cy)-min(cy):.0f}")
    print(f"   hidden-px RGB max={s['inv_rgb_max']}  fringe(9..39)={s['fringe']:.3f}  "
          f"opaque-on-hidden={s['opaque_bg']}  midcell mean={s['means'][s['n']//2]} "
          f"lum={lum(s['means'][s['n']//2]):.0f}")

# L/R mirror parity
lr = (r['a'][..., 0] == l['a'][..., 0][:, ::-1]).mean()
print(f"L/R mirror byte-parity: {lr:.4f}")

# vs current production art (fishcore dup pairs)
prod = os.path.join(ROOT, 'images', 'fish', 'moorish_idol_r.png')
im = Image.open(prod).convert('RGBA')
pa = np.asarray(im)
m = pa[..., 3] > 8
pm = pa[..., :3][m].mean(0)
print(f"production moorish_idol_r: {im.width}x{im.height} mean=({pm[0]:.0f},{pm[1]:.0f},{pm[2]:.0f}) "
      f"lum={lum(pm):.0f}")
