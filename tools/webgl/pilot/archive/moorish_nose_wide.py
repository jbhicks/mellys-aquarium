"""Moorish nose-side gate, wide-window version. Edge forensics on the raw
negatives was confounded: the object -Z extreme is the long TRAILING DORSAL
STREAMER (y~3.8, white), not the caudal fin, so thin edge columns sample
mostly the neutral filament. The real species flag is the YELLOW CAUDAL FIN -
a broad warm fan at the rear of the BODY. Measure R-B warmth in 20%-wide
windows at strong alpha and locate the centroid of warmth along x.
Warmth is scale-free, so linear-dark negatives are fine."""
import os
import sys
import numpy as np
from PIL import Image

SHOTS = os.path.join(os.path.dirname(__file__), '..', 'shots')
P = sys.argv[1] if len(sys.argv) > 1 else 'B-pilot-moorish-f'

for k in (0, 6):
    a = np.asarray(Image.open(os.path.join(SHOTS, f'{P}{k}.png')).convert('RGBA'))
    strong = a[..., 3] > 128
    ys, xs = np.where(strong)
    x0, x1 = xs.min(), xs.max()
    L = x1 - x0 + 1
    r = a[ys, xs, 0].astype(float)
    g = a[ys, xs, 1].astype(float)
    b = a[ys, xs, 2].astype(float)
    lum = (r + g + b) / 3
    warm = (r - b) / (r + b + 1e-6)          # scale-free yellowness
    bright = lum > np.percentile(lum, 50)     # lit pixels only
    win = np.where(bright & (warm > 0.10))[0]
    if len(win) < 50:
        print(f'f{k}: not enough warm-lit pixels ({len(win)})')
        continue
    wx = xs[win]
    cx = (wx - x0) / L
    print(f'f{k}: warm-lit n={len(win)}  warmth mean={warm[win].mean():.3f}  '
          f'centroid x={cx.mean():.2f} (0=tail-end-left)  p10={np.quantile(cx,0.1):.2f} p90={np.quantile(cx,0.9):.2f}')
    # window means along body
    bins = np.zeros(10); cnt = np.zeros(10)
    wi = np.clip((cx * 10).astype(int), 0, 9)
    for i, sel in enumerate(wi):
        pass
    np.add.at(bins, wi, warm[win]); np.add.at(cnt, wi, 1)
    prof = np.round(bins / np.maximum(cnt, 1), 3)
    print('   warmth profile (10 bins, left->right):', prof.tolist())
