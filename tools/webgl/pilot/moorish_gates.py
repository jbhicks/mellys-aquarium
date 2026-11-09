"""Pre-bake gates for the moorish idol film negatives (slot B shots dir).
Gate 1 = head heave <= 0.03 L and tail/head > 2.5 (pilot/bob_raw.py method).
Gate 2 = nose side via body-depth envelope (pilot/nose_probe.py method).
Gate 3 = solidity: core-body row fill (spotfin ghost lesson: a sheet that is
mostly rays/outline is not a fish)."""
import os
import sys
import numpy as np
from PIL import Image

SHOTS = os.path.join(os.path.dirname(__file__), '..', 'shots')
P = sys.argv[1] if len(sys.argv) > 1 else 'B-pilot-moorish-f'
K = 12

heads, tails, areas, Ls = [], [], [], []
envs = []
for k in range(K):
    a = np.asarray(Image.open(os.path.join(SHOTS, f'{P}{k}.png')).convert('RGBA'))
    m = a[..., 3] > 8
    ys, xs = np.where(m)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    L = x1 - x0 + 1
    Ls.append(L)
    areas.append(m.sum())
    headc = xs > x1 - 0.05 * L
    tailc = xs < x0 + 0.05 * L
    heads.append(ys[headc].mean())
    tails.append(ys[tailc].mean())
    env = []
    for i in range(20):
        a_, b_ = int(i / 20 * L), int((i + 1) / 20 * L)
        sel = (xs >= x0 + a_) & (xs < x0 + b_)
        env.append(np.ptp(ys[sel]) / (y1 - y0 + 1) if sel.sum() > 10 else 0)
    envs.append(np.array(env))

heads = np.array(heads)
tails = np.array(tails)
L = float(np.median(Ls))
head_heave = (heads.max() - heads.min()) / L
tail_heave = (tails.max() - tails.min()) / L
ratio = tail_heave / head_heave if head_heave > 1e-9 else 99.0
print(f'L median = {L:.0f}px  alpha area median = {np.median(areas):.0f}')
print(f'GATE1 head heave = {head_heave:.4f} L  (need <= 0.03)')
print(f'      tail heave = {tail_heave:.4f} L   tail/head = {ratio:.2f}  (need > 2.5)')

e = np.mean(envs, axis=0)
hi = int(np.argmax(e))
print(f'GATE2 depth envelope peak at bin {hi}/19 -> nose ' + ('RIGHT' if hi >= 10 else 'LEFT  (FAIL, need RIGHT)'))
print('      envelope:', [round(float(v), 2) for v in e])

for k in (0, 3, 6, 9):
    a = np.asarray(Image.open(os.path.join(SHOTS, f'{P}{k}.png')).convert('RGBA'))
    m = a[..., 3] > 8
    ys, xs = np.where(m)
    x0, x1 = xs.min(), xs.max()
    Lk = x1 - x0 + 1
    selc = (xs >= x0 + 0.2 * Lk) & (xs <= x0 + 0.8 * Lk)
    cx0, cx1 = xs[selc].min(), xs[selc].max()
    core = m[:, cx0:cx1 + 1]
    rows = core.sum(axis=1)
    hrows = rows[rows > 2]
    fill = hrows.mean() / (cx1 - cx0 + 1)
    print(f'GATE3 f{k}: core row-fill = {fill:.2f}  (solid body ~0.6-0.95; ghost < 0.3)')
