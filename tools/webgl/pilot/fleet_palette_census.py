#!/usr/bin/env python3
"""fleet_palette_census.py - body-pixel hue census over shipped swim sheets.

FLEET-01's "a way to notice drift" instrument (the row's 2026-11-15 table was
a one-off over 13 species; the fleet has grown). Law per the story: one cruise
frame per species from the shipped _r sheet; body px = alpha > 90; saturation
< 0.15 counts as white/grey (value >= 0.35) or dark. Hue bands (v2 method,
stated so future censuses are comparable): red 345-15, yellow/orange 15-70,
green 70-170, cyan/blue 170-250, blue/violet 250-300, magenta/pink 300-345
degrees. Species with manifest 'roster' inactive are listed but excluded from
the fleet total.

Usage: fleet_palette_census.py [frame]     (default frame 6)
"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
# pilot -> webgl -> tools -> repo root
MAN = json.load(open(os.path.join(ROOT, 'tools', 'fish-3d', 'fish_manifest.json')))


def bands(hsv_deg, s, v):
    out = np.where(s < 0.15, np.where(v >= 0.35, 'white/grey', 'dark'), '')
    hue_lab = np.select(
        [(hsv_deg < 15) | (hsv_deg >= 345), hsv_deg < 70, hsv_deg < 170,
         hsv_deg < 250, hsv_deg < 300],
        ['red', 'yellow/orange', 'green', 'cyan/blue', 'blue/violet'],
        default='magenta/pink')
    return np.where(out == '', hue_lab, out)


def census(frame=6):
    rows = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'images', 'fish', '*_r.png'))):
        stem = os.path.basename(p)[:-6]
        if stem.startswith(('turn', 'swim')):
            continue
        ent = MAN['fish'].get(stem)
        if not ent:
            continue
        cw, ch = ent['cell']
        im = np.asarray(Image.open(p).convert('RGBA')).astype(float)
        n = im.shape[1] // cw
        cell = im[:, min(frame, n - 1) * cw:(min(frame, n - 1) + 1) * cw]
        a = cell[..., 3] > 90
        px = cell[..., :3][a] / 255.0
        if len(px) < 50:
            rows.append((stem, None, ch))
            continue
        mx, mn = px.max(1), px.min(1)
        s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
        df = mx - mn
        h = np.zeros_like(mx)
        r, g, b = px[:, 0], px[:, 1], px[:, 2]
        m = df > 1e-9
        d = np.where(m, df, 1.0)
        h[m & (mx == r)] = (((g - b) / d) % 6)[m & (mx == r)]
        h[m & (mx == g) & (mx != r)] = (((b - r) / d) + 2)[m & (mx == g) & (mx != r)]
        h[m & (mx == b) & (mx != r) & (mx != g)] = (((r - g) / d) + 4)[m & (mx == b) & (mx != r) & (mx != g)]
        labels = bands(h * 60.0, s, mx)
        share = {k: (labels == k).mean() for k in
                 ['yellow/orange', 'green', 'cyan/blue', 'blue/violet', 'magenta/pink',
                  'red', 'white/grey', 'dark']}
        rows.append((stem, share, ch))
    return rows


def main():
    frame = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    rows = census(frame)
    cats = ['yellow/orange', 'green', 'cyan/blue', 'blue/violet', 'magenta/pink',
            'red', 'white/grey', 'dark']
    print('frame %d | %-22s %-6s %s' % (frame, 'species', 'cellH', ' '.join('%8s' % c[:8] for c in cats)))
    tot = np.zeros(len(cats))
    hs = []
    for stem, share, ch in rows:
        if share is None:
            print('%-24s %-6d SKIP' % (stem, ch))
            continue
        hs.append(ch)
        vec = np.array([share[c] for c in cats])
        tot += vec
        print('%-24s %-6d %s' % (stem, ch, ' '.join('%7.1f%%' % (100 * v) for v in vec)))
    tot /= tot.sum()
    print('\nFLEET TOTAL (%d species, mean cellH %.0f):' % (len(hs), np.mean(hs)))
    for c, v in zip(cats, tot):
        print('  %-13s %5.1f%%' % (c, 100 * v))
    print('targets (FLEET-01): y/o<=30  green>=8  cyan>=12  pink>=5  red>=4')


if __name__ == '__main__':
    main()
