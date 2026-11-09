"""Raw-negative bob audit: measure head vs tail vertical motion in the
unaligned 3200x1800 film negatives (fish pinned in world space, no baker
touches applied). If raw nose_y is flat but the baked sheet bobs -> the
baker's frame alignment creates the bob. If raw nose_y oscillates -> the
vertical motion is IN the render (shader term or camera elevation)."""
import os
import sys
import numpy as np
from PIL import Image

SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shots')
PREFIX = sys.argv[1] if len(sys.argv) > 1 else 'B-pilot-tang5-f'
K = 12
heads, tails, tops = [], [], []
for k in range(K):
    p = os.path.join(SHOTS, f'{PREFIX}{k}.png')
    a = np.asarray(Image.open(p).convert('RGBA'))
    m = a[..., 3] > 8
    ys, xs = np.where(m)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    L = x1 - x0 + 1
    # head = rightmost 5% columns (nose right); tail = leftmost 5%
    headc = xs > x1 - 0.05 * L
    tailc = xs < x0 + 0.05 * L
    heads.append(ys[headc].mean())
    tails.append(ys[tailc].mean())
    tops.append((x0, x1, y0, y1, m.sum()))

heads = np.array(heads); tails = np.array(tails)
hs = heads - heads.mean(); ts = tails - tails.mean()
print(f'RAW negatives (capture px, fish pinned at fixed world pos):')
print(f'  head y: mean={heads.mean():7.1f}  spread={heads.max()-heads.min():6.1f}  amp~{hs.std()*1.41:5.1f}')
print(f'  tail y: mean={tails.mean():7.1f}  spread={tails.max()-tails.min():6.1f}  amp~{ts.std()*1.41:5.1f}')
print(f'  ratio tail/head vertical = {np.ptp(ts)/max(np.ptp(hs),1e-9):.1f}  (real fish: large)')
print()
print('  frame  headY    tailY   bbox')
for k in range(K):
    b = tops[k]
    print(f'  f{k:02d}  {heads[k]:7.1f}  {tails[k]:7.1f}   x[{b[0]}..{b[1]}] y[{b[2]}..{b[3]}] px={b[4]}')
# body-scale context
Lpx = np.mean([b[1] - b[0] for b in tops])
print(f'\nbody length ~{Lpx:.0f}px -> head bob = {np.ptp(hs)/Lpx:.3f} L/cycle '
      f'(real fish head heave < 0.02 L)')
