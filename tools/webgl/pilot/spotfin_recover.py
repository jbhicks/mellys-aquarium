"""Recover spotfin art from the pre-regression 50fd46a bake sheet (opaque
water-gradient background). The bg is constant along each row (verified:
corner samples match), so flood-fill from the cell boundary on a per-row
bg reference and keep the remainder as the fish. Outputs a 6f alpha sheet
(100x54 cells) -> spotfin_r/l; the zip builder doubles it to 12f like the
other fishcore-era sheets. Feather 1px to kill halo."""
import io
import os
import subprocess
import numpy as np
from PIL import Image
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
K = 6

blob = subprocess.run(['git', '--no-pager', 'show', '50fd46a:images/fish/spotfin_r.png'],
                      capture_output=True, check=True).stdout
im = Image.open(io.BytesIO(blob)).convert('RGB')
a = np.asarray(im).astype(np.int16)
H, W = a.shape[:2]
cw = W // K
print(f'sheet {W}x{H}, cell {cw}px')

fish_all = []
for c in range(K):
    cell = a[:, c * cw:(c + 1) * cw]
    bg = np.median(np.dstack([cell[:, 0], cell[:, -1], cell[:, 1], cell[:, -2]]), axis=2)
    # per-pixel distance to its row's bg reference
    dist = np.sqrt(((cell - bg[:, None, :]) ** 2).sum(-1))
    near = dist < 42                     # generous: fish is far from water colors
    # flood from boundary over `near` pixels only
    h, w = near.shape
    lbl = np.zeros((h, w), bool)
    dq = deque()
    for x in range(w):
        for y in (0, h - 1):
            if near[y, x] and not lbl[y, x]:
                lbl[y, x] = True; dq.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if near[y, x] and not lbl[y, x]:
                lbl[y, x] = True; dq.append((y, x))
    while dq:
        y, x = dq.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and near[ny, nx] and not lbl[ny, nx]:
                lbl[ny, nx] = True; dq.append((ny, nx))
    alpha = (~lbl).astype(np.uint8) * 255
    # feather: shrink by pixels that are bg-adjacent
    fe = alpha.copy()
    bgd = lbl
    for _ in range(1):
        edge = fe > 0
        er = np.zeros_like(fe)
        er[1:, :] |= edge[:-1, :]; er[:-1, :] |= edge[1:, :]
        er[:, 1:] |= edge[:, :-1]; er[:, :-1] |= edge[:, 1:]
        fe[er & bgd] = 140
    fish = np.dstack([cell.astype(np.uint8), fe])
    fish_all.append(Image.fromarray(fish, 'RGBA'))
    print(f' f{c}: fish px={int((alpha>0).sum())} / {h*w}')

# union bbox across frames, per-cell aligned (frames were bbox-aligned in that bake)
strip = Image.new('RGBA', (cw * K, H), (0, 0, 0, 0))
for c, fr in enumerate(fish_all):
    strip.paste(fr, (c * cw, 0))
strip.save(os.path.join(HERE, 'spotfin_recovered_r.png'))
fl = strip.transpose(Image.FLIP_LEFT_RIGHT)
fl.save(os.path.join(HERE, 'spotfin_recovered_l.png'))
print('saved spotfin_recovered_{r,l}.png', strip.size)
