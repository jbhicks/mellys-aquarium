"""Does a BAKED sheet actually undulate nose-toward-tail? Measured off the pixels, relative to an observed control.

WHY THIS EXISTS. `spec.flip` was wrong for humuhumu and spotfin, and I fixed it in the STUDIO. But the channel
does not run the shader - it plays SPRITE FRAMES filmed BY that shader, per the repo's own law that "the shader is
the spec and the baked sheet is an export of it" (AGENTS.md). A reversed wave is therefore not corrected at
runtime: it is baked INTO THE PRODUCT ART. A fixed flag plus stale sheets means the Roku still swims wrong while
the studio looks perfect. Nothing in the repo could see that half of the job.

WHY THE OBVIOUS MEASUREMENT IS WRONG (this file's first draft failed its own control - read before editing).
The shader displaces the body by `transformed.x += amp*sin(...)`, and for these GLBs local X is the fish's
THICKNESS axis, i.e. depth in a side view. So the swim wave barely moves the silhouette sideways: taking a
vertical centroid per station measures the PITCH rotation `thp` (a standing wave, amplitude peaking mid-body at the
distance from the pivot), not the travelling wave, and it gave yellow_tang - a fish the human watches swimming
forward - a nonsense "whip at the wrong end" verdict. What a depth-axis wave DOES do is change the projected
height of each body segment as it tilts, so the signal is the per-station silhouette HEIGHT.

THIS FILE IS RELATIVE, NOT THEORETICAL. The theoretical amplitude profile (pow(s-0.16)) says nothing about what
survives filming, so the reference is observation: yellow_tang, a species the human has confirmed swimming forward.
Every fleet number is printed beside the control's, and a fault is a SIGN OPPOSITE the control, not a mismatch
with a formula I could have mis-derived.

NOSE END IS DERIVED, NOT ASSUMED. The head is solid tissue and the caudal fin is a thin membrane, so the nose band
holds far more opaque area than the tail band. That is a measurement, and it is cross-checked against the file
convention (`<file>_r.png faces right`, main.brs L71); disagreement is printed instead of being silently trusted.
The _l sheets are per-cell mirrored (preserving frame order 0..N-1), so with nose_left derived they must show the
same |lag| and the SAME forward (+) sign - a whole-strip flip reverses frame order and flips the sign negative.

usage: sheet_gait_probe.py [--verbose]
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
FRAMES = 24
CONTROL = 'yellow_tang'
CATALOGUE = ['yellow_tang', 'anthias', 'convict_tang', 'achilles_tang', 'moorish_idol', 'humuhumu',
             'raccoon_butterfly', 'ornate_butterfly', 'saddle_wrasse', 'parrotfish', 'spotfin',
             'stripebelly_puffer', 'cleaner_wrasse']
BANDS = ((0.06, 0.30), (0.36, 0.62), (0.68, 0.94))


def band_series(path):
    """Per frame and per body band: opaque height, opaque area, and the band's lateral centroid."""
    im = Image.open(path).convert('RGBA')
    cw = im.width // FRAMES
    H, A, C = [], [], []
    for i in range(FRAMES):
        cell = np.asarray(im.crop((i * cw, 0, (i + 1) * cw, im.height)))
        a = (cell[..., 3] >= 250).astype(np.float64)
        if a.sum() == 0:
            return None
        xs = np.nonzero(a.max(axis=0))[0]
        x0, x1 = xs.min(), xs.max()
        L = x1 - x0 + 1
        h, ar, c = [], [], []
        for f0, f1 in BANDS:
            cols = a[:, int(x0 + f0 * L):int(x0 + f1 * L)]
            rows = cols.sum(axis=1)
            tot = cols.sum()
            if tot == 0:
                h.append(np.nan); ar.append(np.nan); c.append(np.nan); continue
            ys = np.arange(cell.shape[0], dtype=np.float64)
            h.append(float((rows > 0.2 * rows.max()).sum()))
            ar.append(float(tot))
            c.append(float((rows * ys).sum() / tot))
        H.append(h); A.append(ar); C.append(c)
    return np.array(H), np.array(A), np.array(C)


def phase_and_amp(x):
    """Fundamental (24-frame round) amplitude and phase of a periodic signal."""
    x = x - np.nanmean(x)
    if np.allclose(x, 0):
        return 0.0, None
    f = np.fft.rfft(x)[1]
    return float(2.0 * abs(f) / len(x)), float(np.angle(f))


def probe(stem, side='r'):
    path = os.path.join(FISH, '%s_%s.png' % (stem, side))
    if not os.path.exists(path):
        return None, 'missing'
    got = band_series(path)
    if got is None:
        return None, 'unreadable'
    H, A, C = got
    ampH = [phase_and_amp(H[:, k])[0] for k in range(3)]
    phH = [phase_and_amp(H[:, k])[1] for k in range(3)]
    area = np.nanmean(A, axis=0)
    if None in phH:
        return None, 'flat'
    # nose = the solid end. A caudal fin is a thin membrane, so the head band holds more opaque area.
    nose_left = area[0] > area[2]
    # travelling wave: with the nose at index n and the tail at t, tail LAGS nose when the wave runs nose->tail.
    n, t = (0, 2) if nose_left else (2, 0)
    d = (phH[t] - phH[n] + np.pi) % (2 * np.pi) - np.pi
    lag = -d / (2 * np.pi)                        # + = tail behind the nose = nose-toward-tail travel
    order = (ampH[2], ampH[0]) if nose_left else (ampH[0], ampH[2])
    return dict(stem=stem, side=side, nose_left=nose_left, lag=lag,
                amp_tail=order[0], amp_nose=order[1],
                amp_mid=ampH[1], area=area.tolist(), hamp=ampH), None


def main():
    verbose = '--verbose' in sys.argv
    print('baked gait read from the shipped sheets. Signal = per-band silhouette HEIGHT (a depth-axis wave tilts')
    print('the body and changes its projected height). Reference = %s, observed swimming forward.' % CONTROL)
    print('Correct gait: tail LAGS the nose (lag > 0) and the whip is bigger at the TAIL than at the nose.\n')
    rows, errs = [], []
    for stem in CATALOGUE:
        r, err = probe(stem)
        if err:
            errs.append('%s (%s)' % (stem, err))
            continue
        rows.append(r)
    ctrl = next((r for r in rows if r['stem'] == CONTROL), None)
    if ctrl is None:
        print('no control sheet - cannot judge anything. Errors: %s' % ', '.join(errs))
        return 1
    # `is False` would be WRONG here: area[] is numpy, so nose_left is np.bool_, and np.bool_(False) is not the
    # Python False singleton - the identity test always failed and raised a false "convention disagrees" alarm.
    convention_ok = not bool(ctrl['nose_left'])      # _r.png faces right => nose on the RIGHT
    print('control %s: lag %+0.3f cyc, height-amp tail %.2f / mid %.2f / nose %.2f px, nose-left=%s '
          '(convention "faces right" %s)\n'
          % (CONTROL, ctrl['lag'], ctrl['amp_tail'], ctrl['amp_mid'], ctrl['amp_nose'], ctrl['nose_left'],
             'OK' if convention_ok else 'DISAGREES - derived nose contradicts main.brs L71'))
    if abs(ctrl['lag']) < 0.03:
        print('CONTROL HAS NO MEASURABLE TRAVELLING WAVE: the signal this file uses is too weak in baked art to')
        print('answer the question at all. That is a finding about the ART (the depth-axis wave barely survives')
        print('filming) and it means no sheet here can be faulted on phase. Reporting that instead of guessing.')
        phase_usable = False
    else:
        phase_usable = True
    # IS THE SIGNAL EVEN THE WAVE? A travelling wave has NO node: amplitude must not collapse in the middle. If it
    # does, what dominates this measurement is the shader's PITCH rotation (thp rocks the silhouette about a central
    # pivot, which is exactly a mid-body node), and phase differences then compare two ends of a standing wave -
    # body shape decides the answer, not gait direction. Measured: yellow_tang mid 0.05 px against tail 20.4 px.
    # So this file's phase column is a DIAGNOSTIC, not a verdict, and it must not name faults while it is
    # pitch-dominated. The real test for a mis-flagged sheet is a re-filmed A/B from the rig, which is not circular.
    node = ctrl['amp_mid'] < 0.25 * max(ctrl['amp_tail'], ctrl['amp_nose'])
    if node:
        print('CONTROL IS PITCH-DOMINATED, NOT WAVE-DOMINATED: mid-band amplitude %0.2f px vs tail %0.2f / nose %0.2f.'
              % (ctrl['amp_mid'], ctrl['amp_tail'], ctrl['amp_nose']))
        print('A travelling wave has no node, so this silhouette-height signal is mostly the shader pitch term. It')
        print('cannot grade gait direction, and it says so instead of naming species. Use a rig A/B instead.\n')
        phase_usable = False
    bad = []
    for r in rows:
        if r['stem'] == CONTROL:
            continue
        flags = []
        if phase_usable and np.sign(r['lag']) != np.sign(ctrl['lag']) and abs(r['lag']) > 0.03:
            flags.append('PHASE OPPOSITE THE CONTROL (wave runs the other way)')
        if r['amp_tail'] < r['amp_nose'] and (r['amp_nose'] - r['amp_tail']) > 0.15 * r['amp_nose']:
            flags.append('whip peaks at the NOSE')
        if flags:
            bad.append(r['stem'])
        print('%-19s lag %+0.3f  amp tail %5.2f nose %5.2f mid %5.2f  %s'
              % (r['stem'], r['lag'], r['amp_tail'], r['amp_nose'], r['amp_mid'],
                 '; '.join(flags) or 'matches control'))
    # internal check that needs no nose convention: the mirrored sheet must show equal |lag|, opposite sign
    if verbose:
        print('\nmirror consistency (_l is the r sheet flipped):')
        for stem in CATALOGUE:
            a, ea = probe(stem, 'r')
            b, eb = probe(stem, 'l')
            if a and b:
                print('  %-19s |lag| r %0.3f  l %0.3f   sign r %+d l %+d'
                      % (stem, abs(a['lag']), abs(b['lag']), np.sign(a['lag']), np.sign(b['lag'])))
    print('\nphase usable: %s' % phase_usable)
    print('sheets disagreeing with the observed control: %s' % (', '.join(bad) or 'none'))
    if errs:
        print('not measurable: %s' % ', '.join(errs))
    return 0


if __name__ == '__main__':
    sys.exit(main())
