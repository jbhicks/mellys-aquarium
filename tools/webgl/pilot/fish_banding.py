"""Banding / posterisation probe: are the shipped sheets smooth enough to read as photographs?

WHY THIS EXISTS. The film path (pilot/swim_film_driver.js) renders into
`new WebGLRenderTarget(3200,1800,{type: UnsignedByteType})` with NO tone mapping, because three skips tone
mapping for render targets - so the values stored in those 8 bits are LINEAR light, not encoded light. An 8-bit
LINEAR buffer allocates its code values uniformly in light, and both sRGB encoding and ACES then stretch the
bottom of that range: one code step at linear 1/255 is a visible step in the shadows and a rounding error in
the highlights. A fish flank is exactly the worst case for it - a smooth convex gradient across the whole body.
This is the same fault class that made the reef read "low-poly": enough data, stored in too few bits.

The symptom to measure is NOT the level count alone (a fish has a limited palette on purpose) but PLATEAUS:
runs of identical stored values inside what should be a continuous gradient. A smooth 8-bit gradient steps by 1;
a linear-then-graded capture steps by 3-8 in the shadows. Photographs are the control - they have their own
quantisation, so anything the sheets do that the photos also do is not our fault.

usage: fish_banding.py [--limit N]
"""
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
PHOTO = os.path.join(ROOT, 'tools', 'fish-photo', 'src')
CATALOG = ['yellow_tang', 'anthias', 'convict_tang', 'achilles_tang', 'moorish_idol',
           'humuhumu', 'raccoon_butterfly', 'ornate_butterfly', 'saddle_wrasse', 'parrotfish',
           'stripebelly_puffer', 'cleaner_wrasse']
MIN_RUN = 4          # >= this many identical values inside a gradient = a plateau, not a flat colour


def lum(rgb):
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def plateaus(L, mask):
    """Longest constant run and plateau coverage along the horizontal axis, inside the subject only."""
    h, w = L.shape
    runs, in_plateau, total, longest = 0, 0, 0, 0
    steps = []
    for y in range(h):
        row = L[y]
        keep = mask[y]
        if keep.sum() < 8:
            continue
        idx = np.flatnonzero(keep)
        # only contiguous spans of the row
        splits = np.flatnonzero(np.diff(idx) > 1)
        spans = np.split(idx, splits + 1)
        for sp in spans:
            if sp.size < MIN_RUN:
                continue
            v = row[sp]
            d = np.diff(v)
            total += sp.size
            steps.extend(np.abs(d).tolist())
            # run-length encode the equal-value runs
            change = np.flatnonzero(d != 0)
            bounds = np.concatenate(([-1], change, [len(d)]))
            rl = np.diff(bounds)
            big = rl[rl >= MIN_RUN]
            runs += big.size
            in_plateau += int(big.sum())
            if rl.size:
                longest = max(longest, int(rl.max()))
    steps = np.array([s for s in steps if s > 0])
    return dict(total=total, plateauFrac=(in_plateau / total if total else 0.0),
                runs=runs, longest=longest,
                medStep=float(np.median(steps)) if steps.size else 0.0,
                p95Step=float(np.percentile(steps, 95)) if steps.size else 0.0)


def main():
    print('%-20s %9s %8s %7s %8s %7s   %9s %8s %7s %8s' % (
        'species', 'SHEET plat%', 'runs', 'long', 'medStep', 'p95', 'PHOTO plat%', 'runs', 'long', 'medStep'))
    print('-' * 108)
    worse = []
    for stem in CATALOG:
        sp = os.path.join(FISH, stem + '_r.png')
        pp = os.path.join(PHOTO, stem + '.jpg')
        if not os.path.exists(sp):
            continue
        a = np.asarray(Image.open(sp).convert('RGBA')).astype(np.float64)
        Ls = lum(a[..., :3])
        ms = a[..., 3] >= 250
        s = plateaus(Ls, ms)
        if not os.path.exists(pp):
            print('%-20s %9.1f%% %8d %7d %8.1f %7.1f   no source photo' % (
                stem, 100 * s['plateauFrac'], s['runs'], s['longest'], s['medStep'], s['p95Step']))
            continue
        img = np.asarray(Image.open(pp).convert('RGB')).astype(np.float64)
        h, w = img.shape[:2]
        border = np.concatenate([img[:8].reshape(-1, 3), img[-8:].reshape(-1, 3),
                                 img[:, :8].reshape(-1, 3), img[:, -8:].reshape(-1, 3)])
        d = np.sqrt(((img - np.median(border, axis=0)) ** 2).sum(axis=2))
        from scipy import ndimage
        lab, n = ndimage.label(d > np.percentile(d, 55))
        if not n:
            continue
        mp = lab == (int(np.argmax(ndimage.sum(d > np.percentile(d, 55), lab, range(1, n + 1)))) + 1)
        p = plateaus(lum(img), mp)
        print('%-20s %9.1f%% %8d %7d %8.1f %7.1f   %9.1f%% %8d %7d %8.1f' % (
            stem, 100 * s['plateauFrac'], s['runs'], s['longest'], s['medStep'], s['p95Step'],
            100 * p['plateauFrac'], p['runs'], p['longest'], p['medStep']))
        if s['plateauFrac'] > max(2 * p['plateauFrac'], p['plateauFrac'] + 0.08):
            worse.append((stem, s['plateauFrac'], p['plateauFrac'], s['longest'], s['medStep']))
    print('\nSHEETS BANDING WORSE THAN THEIR OWN PHOTOGRAPH: %d' % len(worse))
    for stem, sf, pf, longest, step in worse:
        print('   %-20s plateau coverage %.1f%% vs photo %.1f%%   longest run %d px   median step %.1f'
              % (stem, 100 * sf, 100 * pf, longest, step))
    if not worse:
        print('   (no sheet plateaus more than its own reference photo -> the 8-bit linear RT is not '
              "leaving visible steps; do NOT change the RT type on this evidence)")
    return 0


if __name__ == '__main__':
    sys.exit(main())
