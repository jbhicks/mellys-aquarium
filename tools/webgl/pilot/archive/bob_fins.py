"""Vertical-motion audit for tall-finned species (butterflyfish): the head
window's MEAN y is dominated by dorsal/anal fin flutter, not body heave.
Use per-column MEDIAN (spine) y for the head and tail windows, and report
both raw-mean and median reads so the gate stays comparable across species."""
import os
import sys
import numpy as np
from PIL import Image

SHOTS = r'C:\Users\joshu\Projects\roku-aquarium\tools\webgl\shots'
PREFIX = sys.argv[1] if len(sys.argv) > 1 else 'B-pilot-spotfin-f'
K = 12
heads, tails, hmeds, tmeds, Ls = [], [], [], [], []
for k in range(K):
    p = os.path.join(SHOTS, f'{PREFIX}{k}.png')
    a = np.asarray(Image.open(p).convert('RGBA'))
    m = a[..., 3] > 8
    ys, xs = np.where(m)
    x0, x1 = xs.min(), xs.max()
    L = x1 - x0 + 1
    Ls.append(L)
    headc = xs > x1 - 0.06 * L
    tailc = xs < x0 + 0.06 * L
    heads.append(ys[headc].mean()); tails.append(ys[tailc].mean())
    # spine: per-column median y, take the robust level of the window
    def spine(cols):
        med = [np.median(ys[cols == c]) if (cols == c).any() else np.nan
               for c in np.unique(cols)]
        return np.nanmedian(med)
    hmeds.append(spine(headc)); tmeds.append(spine(tailc))
h = np.array(heads); t = np.array(tails)
hm = np.array(hmeds); tm = np.array(tmeds)
L = np.mean(Ls)
print(f'{PREFIX}: body ~{L:.0f}px')
print(f'  head spine y: spread={np.ptp(hm):6.1f}px = {np.ptp(hm)/L:.3f} L   (gate < 0.03 L)')
print(f'  tail spine y: spread={np.ptp(tm):6.1f}px = {np.ptp(tm)/L:.3f} L')
print(f'  ratio tail/head (spine) = {np.ptp(tm)/max(np.ptp(hm),1e-9):.1f}')
print(f'  (fin-measure for reference: head mean ptp {np.ptp(h):.1f}px ratio {np.ptp(t)/max(np.ptp(h),1e-9):.1f})')
