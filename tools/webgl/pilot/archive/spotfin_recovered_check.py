"""Who are the untracked pilot/spotfin_recovered_{r,l}.png? Compare against the
fishcore backup, the current production sheet (which ships an ornate stand-in
per the 12f promotion) and A's be27c0f bake. Cell fills tell solid fish from
ghost; hashes tell byte identity. Read-only forensics before touching them."""
import hashlib
import os
import numpy as np
from PIL import Image

PILOT = os.path.dirname(__file__)
ROOT = os.path.abspath(os.path.join(PILOT, '..', '..', '..'))
CANDS = {
    'recovered_r': os.path.join(PILOT, 'spotfin_recovered_r.png'),
    'fishcore_restore': os.path.join(PILOT, 'fish_restore', 'spotfin_r.png'),
    'production': os.path.join(ROOT, 'images', 'fish', 'spotfin_r.png'),
}


def md5(p):
    with open(p, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()[:10]


for tag, p in CANDS.items():
    if not os.path.exists(p):
        print(f'{tag:18s} ABSENT'); continue
    im = Image.open(p).convert('RGBA')
    a = np.asarray(im)
    cw = im.width // 12
    fills = []
    for k in range(12):
        cell = a[:, k * cw:(k + 1) * cw]
        m = cell[..., 3] > 8
        if not m.any():
            fills.append(0); continue
        ys, xs = np.where(m)
        bb = (xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1)
        fills.append(round(m.sum() / max(bb, 1), 2))
    print(f'{tag:18s} {im.width}x{im.height} md5={md5(p)} fills={fills}')
