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


def lut_for(pivot, gamma, toe=0.0, gain=1.0, bump=0.0):
    """The probe's buildLut, byte for byte: truncate, then clamp (JS `| 0` on a non-negative float).

    `toe` is the shadow-gain second knob (see pilot/skin_retone_probe.js buildLut): a factor `(1 - t + t*s/p)` applied
    BELOW the pivot only, so it is exactly 1 at and above the median and therefore cannot re-crush the highlights the
    gamma just fixed. Multiplicative rather than additive on purpose: the gate states the fault in absolute units, but
    SUBTRACTING units would clamp the darkest texels to flat ink and delete shading detail - the same "flat ink" fault
    the quality loop already bans elsewhere - whereas a gain keeps the bottom end ordered and proportional to the light.

    `gain` is the LEVEL knob (cleaner_wrasse round): a white-pinned gain w = v*k/(1 + v*(k-1)/255) applied BEFORE the
    median-pivoted gamma. 0 stays 0 (cannot make ink), 255 stays exactly 255 (cannot clip a highlight), strictly
    monotone for k > 0, and unlike the median-pivoted family it DOES move the median - which is the point when the
    gate's fault is level, not slope (robust off the fleet median, g in band). At gain = 1 every shipped (gamma, toe)
    row is byte-identical to the two-knob curve.

    `bump` is the second LEVEL knob, chosen by the cleaner's own measurements: a quartic bump at the median
        t = (w - p) / (0.9 * p);   w' = w + bump * (1 - t*t)^2   for |t| < 1
    applied after the gain, before the gamma. It matches the measured fault shape exactly - that skin equals its
    photo at BOTH ends (p8 11.7 vs 12.6; p92 185.9 vs 183.9) and sits at x0.71 of it only in the MIDTONES - because
    it is 0 at black (no ink, the matched floor is untouched), 0 at and above ~1.9x the median (the matched ceiling
    is untouched), and +bump at the median, where the gate's `robust` lives. Monotone only while bump <= 0.585 * p
    PER CHANNEL - the bump's steepest downslope is 1.711*A/p (max of t(1-t^2) is 2/(3*sqrt3)), so the ceiling follows
    the SMALLEST channel median: ~60 at p=104, but 32 at the cleaner's green p=55, where bump 35/45 rows were silently
    FOLDED LUTs until this guard aborted the row (2026-11-10). A gain k != 1 shifts where the fold lands, which is why
    the guard checks the built curve, not the formula.
    """
    lut = np.zeros((3, 256), dtype=np.uint8)
    for c, p in enumerate(pivot):
        v = np.arange(256, dtype=np.float64)
        w = v * gain / (1.0 + v * (gain - 1.0) / 255.0) if gain != 1.0 else v
        if bump:
            # the probe's exact form: same float ops ((1-t^2)*(1-t^2), strict |t|<1 window), not an equivalent one
            hw = 0.9 * p
            t = (w - p) / hw
            q = 1.0 - t * t
            w = np.where((t > -1.0) & (t < 1.0), w + bump * q * q, w)
        s = p * np.power(w / p, gamma)
        if toe:
            s = np.where(v < p, s * (1.0 - toe + toe * (v / p)), s)
        lut[c] = np.clip(np.floor(s), 0, 255).astype(np.uint8)
    for c in range(3):
        bad = np.nonzero(np.diff(lut[c].astype(np.int16)) < 0)[0]
        if bad.size:                                  # a non-monotone LUT folds the tonal range: two inputs, one ink
            raise SystemExit('ABORT: channel %d LUT is not monotone at %s - gamma/toe/gain/bump combination is illegal'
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
    ap.add_argument('--gain', type=float, default=1.0,
                    help='white-pinned LEVEL gain k, applied before the gamma (1.3 = midtones +30%%, black and white pinned)')
    ap.add_argument('--bump', type=float, default=0.0,
                    help='quartic midtone lift in stored units at the median, zero at black and above ~1.9x median '
                         '(legal only below ~0.585x the SMALLEST pivot channel - at cleaner pivot 55 that is ~32; '
                         'the guard refuses the rest)')
    ap.add_argument('--pivot', default=None, help='e.g. 155,114,15 - the pivot the sweep measured')
    ap.add_argument('--despill', choices=('r', 'g', 'b'), default=None,
                    help='after the curve, cap channel X wherever it DOMINATES the other two by >15 (gamma>1 '
                         're-amplifies the chroma-key fringe prep already despilled: humuhumu 1165 green px '
                         'became 6507 through the shipped 1.6 gamma; the cap returns it to 0)')
    ap.add_argument('--blue-k', type=float, default=1.0,
                    help='after the curve, multiply the BLUE EXCESS (B-R where B>R) by K - the rig price for a '
                         'measured hue wash: spotfin 2026-11-12 skin carries blue excess p95 45 (photo 24), the '
                         'lit fishMaterial sum halves it (render p95 23, flank band 18.5%%->0.2%% gate-visible '
                         'collapse); K=2.0 authors the inverse so the RENDER lands on the photo')
    ap.add_argument('--dark-ink', type=float, default=0.0, metavar='G',
                    help='after the curve and blue-k, multiply the DARK-INK class (luma < 0.55x the whole-texture '
                         'median) toward black by (1-G). The spotfin v0.25.24 round: the photo eye band is a near-'
                         'black violet stripe (photo band luma ~40 on a ~187 body), but the warm key (0xffede0) '
                         'lifts the photo-faithful violet [54,21,73] by ~+55 luma in the render, so the baked cell '
                         'band washes to grey-violet. Same law as --blue-k (a measured rig wash authored back into '
                         'the per-species skin, never chased in the shared rig), inverted for the red lift. G=0 off.')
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
    print('gamma %.2f  toe %.2f  gain %.2f  bump %.1f  pivot %s' % (a.gamma, a.toe, a.gain, a.bump, pivot))

    lut = lut_for(pivot, a.gamma, a.toe, a.gain, a.bump)
    out = np.stack([lut[c][rgb[..., c]] for c in range(3)], axis=-1)
    if a.despill:
        # same law as prep_fish_skin --despill, applied to the FINAL stored bytes:
        # the key-complement channel may never dominate the pixel by more than 15.
        ch = 'rgb'.index(a.despill)
        others = [c for c in range(3) if c != ch]
        cap = np.maximum(out[..., others[0]], out[..., others[1]]) + 15.0
        over = out[..., ch] > cap
        out[..., ch] = np.where(over, cap, out[..., ch])
        print('despill: capped channel %s on %d dominating px' % (a.despill.upper(), int(over.sum())))
    if a.blue_k != 1.0:
        # cross-channel, so post-LUT like the despill: the per-channel curve cannot touch a hue relation.
        # B' = R + K*(B-R) where B>R, floor-truncated like the LUT. Only the EXCESS scales: grey and
        # warm px (B<=R) are untouched, and R itself never moves, so the pass cannot change level the
        # way a gain would - it trades measured rig-wash for authored blue the lit path will halve back.
        br = out[..., 2].astype(np.float64) - out[..., 0]
        over = br > 0
        nb = np.floor(out[..., 0] + br * a.blue_k)
        out[..., 2] = np.where(over, np.clip(nb, 0, 255), out[..., 2]).astype(np.uint8)
        b4, a4 = rgb.astype(np.float64), out.astype(np.float64)
        print('blue-k %.2f: scaled blue excess on %d px (%.1f%%)   B-R p95 %.0f -> %.0f   (B-R>15 frac %.1f%% -> %.1f%%)'
              % (a.blue_k, int(over.sum()), 100.0 * over.mean(),
                 np.percentile(b4[..., 2] - b4[..., 0], 95), np.percentile(a4[..., 2] - a4[..., 0], 95),
                 100.0 * (b4[..., 2] - b4[..., 0] > 15).mean(), 100.0 * (a4[..., 2] - a4[..., 0] > 15).mean()))
    if a.dark_ink:
        # The dark-ink class is defined on the FINAL stored luma (whole-texture median, matching the
        # live-rig sweep): multiply near-black pigment toward black so the LIT band lands near-black.
        lm = out @ [0.2126, 0.7152, 0.0722]
        m = np.median(lm)
        ink = lm < 0.55 * m
        out = np.floor(out * np.where(ink[..., None], 1.0 - a.dark_ink, 1.0)).clip(0, 255).astype(np.uint8)
        print('dark-ink %.2f: multiplied %d px (%.1f%%, luma<%.0f=0.55x med %.0f); class luma %.0f -> %.0f'
              % (a.dark_ink, int(ink.sum()), 100.0 * ink.mean(), 0.55 * m, m,
                 lm[ink].mean(), (out[ink] @ [0.2126, 0.7152, 0.0722]).mean()))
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
            meta['retone'] = {'gamma': a.gamma, 'toe': a.toe, 'gain': a.gain, 'bump': a.bump, 'pivot': pivot,
                              'blue_k': a.blue_k, 'dark_ink': a.dark_ink, 'source': os.path.basename(a.png)}
            json.dump(meta, open(side, 'w'), indent=1, sort_keys=True)
            print('recorded in %s' % side)
    else:
        print('no --out: nothing written')
    return 0


if __name__ == '__main__':
    sys.exit(main())
