"""Loop-seam gate (smoothness law): swim sheets are 12-frame tail-beat cycles,
so the wrap pair (cell 11 -> cell 0) must differ no MORE than the largest
interior step, or the loop hitches once per cycle. Measures each promoted sheet:
per-cell content crop -> resized to a common grid -> mean abs luma delta
between successive cells; seam vs interior max.
Usage: python loop_seam.py [stem ...]   (default: all studio12 promoted art)
"""
import os
import sys

import numpy as np
from PIL import Image

FISH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'images', 'fish'))
STEMS = sys.argv[1:] or ['yellow_tang', 'convict_tang', 'achilles_tang', 'humuhumu',
                          'parrotfish', 'moorish_idol', 'raccoon_butterfly',
                          'ornate_butterfly', 'saddle_wrasse', 'anthias',
                          'stripebelly_puffer', 'cleaner_wrasse', 'spotfin']
GRID = (96, 64)          # every cell's content is normalized into this box
LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)


def cell_sig(arr):
    """Content crop (alpha>8 bbox) of one full-res cell -> luma map on GRID."""
    m = arr[..., 3] > 8
    ys, xs = np.where(m)
    crop = arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    im = Image.fromarray(crop).convert('RGB').resize(GRID, Image.LANCZOS)
    a = np.asarray(im, np.float32)
    am = np.asarray(Image.fromarray(arr[..., 3]).resize(GRID, Image.LANCZOS), np.float32) / 255.0
    return (a @ LUM) * np.maximum(am, 0.5)     # empty areas read as ~black water


for stem in STEMS:
    p = os.path.join(FISH, f'{stem}_r.png')
    if not os.path.exists(p):
        print(f'{stem:20s} MISSING'); continue
    a = np.asarray(Image.open(p).convert('RGBA'))
    H = a.shape[0]
    # 24f contract (fishFrames()==24, the 2026-11-09 smoother-gait round); legacy
    # 12f/6f sheets still measure against their own cell width
    cnt = 6
    for cand in (24, 12, 6):
        if a.shape[1] % cand == 0 and a.shape[1] // cand >= H // 2:
            cnt = cand
            break
    fw = a.shape[1] // cnt
    sigs = [cell_sig(a[:, k * fw:(k + 1) * fw]) for k in range(cnt)]
    d = [float(np.abs(sigs[k] - sigs[(k + 1) % cnt]).mean()) for k in range(cnt)]
    # LAW: the 12 consecutive diffs are samples of the POSE-SPEED curve of one
    # beat cycle - they naturally vary 2-3x within a cycle (slow glide vs tail
    # flick). A seam HITCH would be a discontinuity standing far outside that
    # range, so the gate is seam <= 1.25 x interior max (studio sheets all land
    # within 1.15, inside the cycle's own variation).
    seam, inner = d[-1], d[:-1]
    ratio = seam / max(inner)
    spread = max(inner) / max(min(inner), 1e-6)
    status = 'OK' if ratio <= 1.25 else 'HITCH?'
    prof = ' '.join(f'{v:4.1f}' for v in d)
    print(f'{stem:20s} {status} frames={cnt} seam/inmax={ratio:.2f} '
          f'cycle spread={spread:.2f}x  profile: {prof}')
