"""Heuristic check for a bright horizontal shaft/seam line in a witness PNG.

Computes per-row mean relative luminance, adjacent-row deltas, and single-row
bright bands. A crisp geometric horizon line typically produces a strong,
coherent full-width step; this is a measured probe, not a visual verdict.

Usage: python tools/webgl/analyze_witness_seam.py [path-to-png]
"""
import sys

import numpy as np
from PIL import Image

path = sys.argv[1] if len(sys.argv) > 1 else r"tools\webgl\shots\A-opencode-witness-1794197298.png"
im = Image.open(path).convert("RGB")
a = np.asarray(im, dtype=np.float32) / 255.0
lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
h, w = lum.shape
row = lum.mean(axis=1)
d = np.diff(row)
idx = np.argsort(np.abs(d))[::-1][:12]
print("image", w, "x", h)
print("global row-lum min/max", float(row.min()), float(row.max()))
print("top abs adjacent row-lum deltas (row->row+1, delta, rowLum,rowLum+1):")
for i in idx:
    print(f"  y={i}->{i+1} delta={d[i]:+.6f} lum={row[i]:.6f}->{row[i+1]:.6f}")
y0 = int(h * 0.55)
y1 = int(h * 0.80)
seg = d[y0 : y1 - 1]
j = np.argsort(np.abs(seg))[::-1][:8]
print(f"focus y {y0}-{y1} (55%-80% down) top deltas:")
for k in j:
    i = y0 + k
    print(f"  y={i}->{i+1} delta={d[i]:+.6f} lum={row[i]:.6f}->{row[i+1]:.6f}")
band = []
for i in range(1, h - 1):
    if row[i] > row[i - 1] + 0.006 and row[i] > row[i + 1] + 0.006:
        # how much of the row width is a bright ridge (geometric line => high frac)
        above = lum[i] > np.maximum(lum[i - 1], lum[i + 1]) + 0.006
        frac = float(above.mean())
        band.append((i, row[i] - max(row[i - 1], row[i + 1]), row[i], frac))
band.sort(key=lambda x: -x[1])
print("single-row bright bands (mean-delta, rowLum, width-frac>thr) top 8:", [(b[0], round(b[1], 6), round(b[2], 6), round(b[3], 3)) for b in band[:8]])
grad = np.abs(d[y0:y1])
print(f"seam-zone |d| mean={float(grad.mean()):.6f} p95={float(np.percentile(grad,95)):.6f} max={float(grad.max()):.6f}")
