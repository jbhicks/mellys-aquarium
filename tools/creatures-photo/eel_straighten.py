#!/usr/bin/env python3
"""Straighten a creature cutout into the horizontal leveled convention
the fish loft pipeline (prep_fish_skin.py -> loft_body.py) expects.
Optional argv[3] = source rotation in deg (default -90: vertical eel swims
head-up; LIFE-02 moray is already horizontal head-right, so 0).

The PD lateral swims up-frame with a curved spine; prep_fish_skin levels by ONE
line fit, which leaves a curved eel a hundreds-of-px residual sag - the loft's
per-column span/centre law needs a straight spine. So: rotate head-up to
head-right, then shift every column so its centre of mass sits on one row.
Output: RGBA PNG on flat magenta, tight crop - the chroma-baked src convention.

usage: eel_straighten.py cut.png out.png
"""
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

rot = float(sys.argv[3]) if len(sys.argv) > 3 else -90
cut = Image.open(sys.argv[1]).convert('RGBA').rotate(rot, expand=True, fillcolor=(0, 0, 0, 0))
a = np.asarray(cut).astype(np.float32)
alpha = a[..., 3] / 255.0
lab, n = ndimage.label(alpha > 0.5)
if n > 1:  # largest component is the eel
    sz = np.bincount(lab.ravel())
    keep = int(sz[1:].argmax()) + 1
    alpha = np.isin(lab, [keep]).astype(np.float32) * (alpha > 0.5)
a[..., 3] = alpha * 255
com = np.full(a.shape[1], np.nan)
for c in range(a.shape[1]):
    col = alpha[:, c]
    if col.sum() > 0:
        com[c] = float(np.sum(np.arange(a.shape[0]) * col) / col.sum())
    else:
        com[c] = 0.0
com = np.where(com == 0, np.nan, com)
ok = ~np.isnan(com)
cs = np.arange(a.shape[1])
com[~ok] = np.interp(cs[~ok], cs[ok], com[ok])       # empty cols follow the spine
shift = -(com - com[ok].mean())                      # content moves onto the mid row
room = int(np.ceil(np.abs(shift).max())) + 8
out = np.zeros((a.shape[0] + 2 * room, a.shape[1], 4), np.float32)
for c in range(a.shape[1]):
    sh = int(round(shift[c])) + room                # in [0, 2*room] by construction
    out[sh:sh + a.shape[0], c] = a[:, c]
ys, xs = np.nonzero(out[..., 3] > 8)
pad = 8
y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad + 1, out.shape[0])
x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad + 1, out.shape[1])
res = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
res[..., :3] = [255, 0, 255]                        # chroma background
seg = out[y0:y1, x0:x1]
m = seg[..., 3:4] / 255.0
res[..., :3] = (seg[..., :3] * m + res[..., :3] * (1 - m)).astype(np.uint8)
res[..., 3] = seg[..., 3].astype(np.uint8)
Image.fromarray(res, 'RGBA').save(sys.argv[2])
print('%s: straightened %dx%d (spine sag %.0fpx)' % (sys.argv[1], x1 - x0, y1 - y0,
                                                    np.ptp(com[ok])))
