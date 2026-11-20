"""Which end of a filmed negative is the nose? Body-depth envelope along x.
Calibrate on tang5 (known nose-right). Fish depth peaks forward of center
(head/pectoral mass), tail = thin peduncle + fan at the very edge."""
import os
import numpy as np
from PIL import Image

shots = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shots'))


def profile(pref, k=0):
    a = np.asarray(Image.open(os.path.join(shots, f'{pref}{k}.png')).convert('RGBA'))
    m = a[..., 3] > 8
    ys, xs = np.where(m)
    x0, x1 = xs.min(), xs.max()
    y0, y1 = ys.min(), ys.max()
    L = x1 - x0 + 1
    env = []
    for i in range(20):
        a_, b_ = int(i / 20 * L), int((i + 1) / 20 * L)
        sel = (xs >= x0 + a_) & (xs < x0 + b_)
        env.append(np.ptp(ys[sel]) / (y1 - y0 + 1) if sel.sum() > 10 else 0)
    return np.array(env)


for name in ('B-pilot-tang5-f', 'B-pilot-achilles-f', 'B-pilot-convict-f',
             'B-pilot-parrot-f', 'B-pilot-spotfin-f', 'B-pilot-humu-f'):
    e = profile(name)
    hi = int(np.argmax(e))
    side = 'LEFT' if hi < 9 else ('RIGHT' if hi > 11 else 'mid')
    print(f'{name:20s} peak depth at {hi}/20 from left -> peaks on {side}  '
          f'env={np.round(e, 2).tolist()}')
