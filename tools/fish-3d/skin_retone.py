"""Retone a fish skin's stored bytes with the pivot-median power curve the retone probe measured.

WHY THIS EXISTS. pilot/rig_tone_sweep.js proved the studio's light rig cannot move raccoon_butterfly (g spans 0.022
across 2.4x) or humuhumu (0.036): their shipped contrast against their own photographs is authored into the skin.
pilot/skin_retone_probe.js then swept the curve here on the live texture and its analyser named a gamma per fish.
So this is the offline half of that measurement - it must reproduce the probe EXACTLY, or the re-filmed sheet is a
new experiment instead of the one that was measured.

THE CURVE (identical to the probe's buildLut):
    s' = p_c * (s / p_c) ** gamma        per channel c, p_c = that channel's pivot
Pivoting at the median is the design, not a detail: an unlevelled power curve changes level AND slope, and the
fidelity gate reads both, so it is an exposure edit wearing a contrast costume - the identical confound the rig
sweep caught on its first raccoon run. The LUT is built with the same truncation the canvas does (`| 0`), because a
rounded offline LUT against a truncated measured one is a two-value discrepancy on every pixel, and a discrepancy
that small is exactly the kind that makes a re-measurement disagree for the wrong reason.

PIVOT LAW: pass the pivot the PROBE reported (it is in the sweep JSON). Do not recompute it from a different
image: humuhumu's probe measured the GLB-embedded 1024x508 texture, whose median is not the 1944x966 on-disk PNG's
median, and recomputing here would silently film a different curve than the one that was measured. Omitting
--pivot recomputes from the given file and PRINTS the difference, so an accidental mismatch is visible.

Alpha is carried through untouched: the skin has no alpha channel in these files, and the silhouette comes from
geometry, not the texture.

usage: python skin_retone.py <skin.png|embedded.png> --gamma 0.70 [--toe 0.15] [--pivot 155,114,15] [--out FILE] [--record]
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image


def lut_for(pivot, gamma, toe=0.0):
    """The probe's buildLut, byte for byte: truncate, then clamp (JS `| 0` on a non-negative float).

    `toe` is the shadow-gain second knob (see pilot/skin_retone_probe.js buildLut): a factor `(1 - t + t*s/p)` applied
    BELOW the pivot only, so it is exactly 1 at and above the median and therefore cannot re-crush the highlights the
    gamma just fixed. Multiplicative rather than additive on purpose: the gate states the fault in absolute units, but
    SUBTRACTING units would clamp the darkest texels to flat ink and delete shading detail - the same "flat ink" fault
    the quality loop already bans elsewhere - whereas a gain keeps the bottom end ordered and proportional to the light.
    """
    lut = np.zeros((3, 256), dtype=np.uint8)
    for c, p in enumerate(pivot):
        v = np.arange(256, dtype=np.float64)
        s = p * np.power(v / p, gamma)
        if toe:
            s = np.where(v < p, s * (1.0 - toe + toe * (v / p)), s)
        lut[c] = np.clip(np.floor(s), 0, 255).astype(np.uint8)
    for c in range(3):
        bad = np.nonzero(np.diff(lut[c].astype(np.int16)) < 0)[0]
        if bad.size:                                  # a non-monotone LUT folds the tonal range: two inputs, one ink
            raise SystemExit('ABORT: channel %d LUT is not monotone at %s - gamma/toe combination is illegal'
                             % (c, bad[:6].tolist()))
    return lut


def median_of(rgb, stride=7):
    """Per-channel median of the stored bytes, strided like the probe (its median over 2M px is a sample too)."""
    flat = rgb[::stride]
    return [int(np.median(flat[..., c])) for c in range(3)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('png')
    ap.add_argument('--gamma', type=float, required=True)
    ap.add_argument('--toe', type=float, default=0.0,
                    help='shadow gain below the pivot, 0..1 (0.15 = darkest texels kept at 85%%); 0 = the one-knob curve')
    ap.add_argument('--pivot', default=None, help='e.g. 155,114,15 - the pivot the sweep measured')
    ap.add_argument('--out', default=None, help='default: print a report only (safe by default)')
    ap.add_argument('--record', action='store_true', help='write gamma/pivot into the .png.json sidecar')
    a = ap.parse_args()

    im = Image.open(a.png)
    rgb = np.asarray(im.convert('RGB')).astype(np.uint8)
    own = median_of(rgb)
    if a.pivot:
        pivot = [int(x) for x in a.pivot.split(',')]
    else:
        pivot = own
        print('NOTE no --pivot: recomputed from this file %s' % (pivot,))
    if pivot != own:
        print('NOTE pivot %s vs this file\'s own medians %s - the sweep measured a different texture '
              '(size %dx%d); applying the MEASURED pivot' % (pivot, own, im.width, im.height))
    print('%s  %dx%d  mode %s' % (a.png, im.width, im.height, im.mode))
    print('gamma %.2f  toe %.2f  pivot %s' % (a.gamma, a.toe, pivot))

    lut = lut_for(pivot, a.gamma, a.toe)
    out = np.stack([lut[c][rgb[..., c]] for c in range(3)], axis=-1)
    d = out.astype(np.int16) - rgb.astype(np.int16)
    print('level: median %s -> %s   mean %.2f -> %.2f (%+.2f%%)'
          % (own, median_of(out), rgb.mean(), out.mean(), 100.0 * (out.mean() / rgb.mean() - 1.0)))
    print('slope: p8/p50/p92 (luma) %.1f/%.1f/%.1f -> %.1f/%.1f/%.1f'
          % tuple(list(np.percentile(rgb @ [0.2126, 0.7152, 0.0722], (8, 50, 92)))
                  + list(np.percentile(out @ [0.2126, 0.7152, 0.0722], (8, 50, 92)))))
    print('pixels touched: %.1f%%   max |delta| %d' % (100.0 * (d.any(axis=-1)).mean(), int(np.abs(d).max())))

    if a.out:
        res = Image.fromarray(out, 'RGB')
        if im.mode == 'RGBA':
            res = res.convert('RGBA')
            res.putalpha(im.split()[-1])
        res.save(a.out)
        print('wrote %s (%d bytes)' % (a.out, os.path.getsize(a.out)))
        if a.record:
            side = a.png + '.json'
            meta = {}
            if os.path.exists(side):
                try:
                    meta = json.load(open(side))
                except ValueError:
                    meta = {}
            meta['retone'] = {'gamma': a.gamma, 'toe': a.toe, 'pivot': pivot,
                              'source': os.path.basename(a.png)}
            json.dump(meta, open(side, 'w'), indent=1, sort_keys=True)
            print('recorded in %s' % side)
    else:
        print('no --out: nothing written')
    return 0


if __name__ == '__main__':
    sys.exit(main())
