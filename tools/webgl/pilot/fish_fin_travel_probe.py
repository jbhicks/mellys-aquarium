"""FISH-MOVE-03 step 5 pre-plan evidence: does ANY non-rigid fin motion survive to the shipped art?

The story's step 5 wants independent pectoral/dorsal/anal motion (the puffer-class
verdict from the step-3 pricing: anatomy the rig does not animate). Before ANY
plan for it, price VISIBILITY: the live shader already ripples fin membranes
(`fin*(0.010+0.008*uAmp)*uLen*rip*fsz*effort`, ~1-2 px at cell scale by hand
arithmetic), so the question is not "does the rig ripple" but "does anything reach
the PIXELS". Measure, off the shipped _r sheets: per species, the vertical travel
of the dorsal/anal fin EDGE minus the trunk band in the same columns - rigid bob
and pitch cancel in the difference, what remains is non-rigid membrane motion the
device actually draws. Diagnosis instrument like the articulation audit: it prices
a plan, it does not gate art.

usage: fish_fin_travel_probe.py
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     '..', '..', '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frames_law import runtime_frames    # V-38: ONE copy of the cell-count law

SWIM_FRAMES = runtime_frames()


def measure(path):
    im = np.asarray(Image.open(path).convert('RGBA'))
    W = im.shape[1]
    n = SWIM_FRAMES      # V-38: the runtime cell count, never a 24/12 guess
    cw = W // n
    d_pp, t_pp = [], []
    for i in range(n):
        c = im[:, i * cw:(i + 1) * cw, 3] > 40
        ys, xs = np.nonzero(c)
        if len(xs) < 40:
            return None
        x0, x1 = xs.min(), xs.max()
        band = (xs > x0 + 0.25 * (x1 - x0)) & (xs < x0 + 0.70 * (x1 - x0))
        by = ys[band]
        # fin edge = top 12% of the column-band height; trunk = middle 60%
        lo, hi = np.percentile(by, [2, 98])
        edge = by[by <= lo + 0.12 * (hi - lo)]
        trunk = by[(by >= lo + 0.20 * (hi - lo)) & (by <= hi - 0.20 * (hi - lo))]
        d_pp.append(edge.mean())
        t_pp.append(trunk.mean())
    d = np.array(d_pp) - np.array(t_pp)   # rigid terms cancel
    return np.ptp(d), np.ptp(np.array(t_pp))


def main():
    rows = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'images', 'fish', '*_r.png'))):
        stem = os.path.basename(path).replace('_r.png', '')
        if 'turn' in stem:
            continue
        m = measure(path)
        if m is None:
            print('!! %-16s skipped' % stem)
            continue
        rows.append((stem, *m))
    rows.sort(key=lambda r: -r[1])
    print('%-20s fin-vs-trunk p2p   trunk p2p (context)' % 'species')
    for stem, d, t in rows:
        flag = '  visible' if d >= 1.5 else ''
        print('%-20s     %4.1f px        %4.1f px%s' % (stem, d, t, flag))
    vis = [r for r in rows if r[1] >= 1.5]
    print('\n%d/%d species carry >=1.5 px NON-RIGID fin-edge travel in the shipped '
          'art (law: below that, step-5 independent-fin motion is subpixel at '
          'display size and shader work there is unfunded)' % (len(vis), len(rows)))


if __name__ == '__main__':
    main()
