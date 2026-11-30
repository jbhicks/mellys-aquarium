"""FISH-MOVE-03 step 3 pre-plan evidence: does bob/yaw MASK propulsion at display size?

The story's hypothesis ("reduce non-anatomical bob/yaw where it masks propulsion")
has never been priced against the shipped art. Everything non-propulsive is
RIGID: the shader's bob (uBob*uLen*sin(2pi ph)), pitch lean (2.1 deg) and yaw
breathing rotate/translate the whole body, so they read as vertical travel of the
HEAD centroid - the head has ~0 wave (pow-2.2 foot of the amp law, measured in
fish_articulation_audit). Propulsion is the TAIL's lateral swing. If head-vertical
is small vs tail-swing in the PRODUCTION SHEETS (what the device actually draws,
after the baker's alignment - the truth that bob_raw.py called for), the
bob-reduction work is unfunded and step 3 is held by measurement.

usage: fish_bob_vs_propulsion.py   # every catalog swim sheet, both laws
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


def p2p(series):
    return float(np.max(series) - np.min(series))


def dft_amp(series):
    """First-harmonic amplitude (2x|bin1|/N) - ignores drift the baker leaves."""
    n = len(series)
    k = np.arange(n)
    c = np.abs(np.sum((series - series.mean()) * np.exp(-2j * np.pi * k / n))) / n
    return 2.0 * c


def cells(path):
    im = np.asarray(Image.open(path).convert('RGBA'))
    W = im.shape[1]
    n = SWIM_FRAMES      # V-38: the runtime cell count, never a 24/12 guess
    cw = W // n
    out = []
    for i in range(n):
        c = im[:, i * cw:(i + 1) * cw]
        out.append(c[..., 3] > 40)
    return out, cw, n


def motion(mask, nose_right):
    ys, xs = np.nonzero(mask)
    if len(xs) < 40:
        return None
    x0, x1 = xs.min(), xs.max()
    L = x1 - x0 + 1
    hlo, hhi = (x1 - 0.06 * L, x1) if nose_right else (x0, x0 + 0.06 * L)
    tlo, thi = (x0, x0 + 0.12 * L) if nose_right else (x1 - 0.12 * L, x1)
    hm = (xs >= hlo) & (xs <= hhi)
    tm = (xs >= tlo) & (xs <= thi)
    return (ys[hm].mean(), ys[tm].mean(), xs[tm].mean())


def main():
    rows = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'images', 'fish', '*_r.png'))):
        stem = os.path.basename(path).replace('_r.png', '')
        if 'turn' in stem:
            continue
        cs, cw, n = cells(path)
        # _r sheets are nose-right BY THE FACING GATE LAW; _r is what we read.
        per = [motion(m, True) for m in cs]
        if any(p is None for p in per):
            print('!! %-16s skipped (empty/short cell)' % stem)
            continue
        hc = np.array([p[0] for p in per])   # head vertical  = bob+pitch (rigid)
        ty = np.array([p[1] for p in per])   # tail vertical  = flutter + rigid
        tx = np.array([p[2] for p in per])   # tail lateral   = PROPULSION (visible)
        rows.append((stem, cw, p2p(hc), dft_amp(hc), p2p(tx), dft_amp(tx),
                     p2p(ty), dft_amp(ty)))
    print('%-16s %4s | head-vert p2p/1stH | tail-lat p2p/1stH | tail-vert p2p/1stH'
          % ('species', 'cell'))
    worst = []
    for stem, cw, hp, hf, xp, xf, yp, yf in rows:
        ratio = hp / xp if xp else float('inf')
        flag = ' !!' if ratio > 0.5 else ''
        print('%-16s %4d |  %5.1f / %5.1f px  |  %5.1f / %5.1f px  |  %5.1f / %5.1f px%s'
              % (stem, cw, hp, hf, xp, xf, yp, yf, flag))
        worst.append((ratio, stem))
    worst.sort(reverse=True)
    print('\nhead-vert/tail-lat p2p ratio, worst three: '
          + ', '.join('%s %.2f' % (s, r) for r, s in worst[:3]))
    print('law: ratio > 0.5 = rigid vertical dominates the visible whip at cell size')
    print('%d species measured off the shipped _r sheets (production bytes)' % len(rows))


if __name__ == '__main__':
    sys.exit(main())
