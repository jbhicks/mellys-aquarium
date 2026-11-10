"""How much of each species' photo mask is saturated GREEN, and does that explain the flags?

WHY (cleaner_wrasse round): the gate flagged the re-filmed sheet ART MUCH DARKER (robust 0.63 vs
fleet median 1.08) - a LEVEL fault that drove a whole retone campaign. But the mask is a colour-
distance blob, not a fish: 33.6% of the cleaner's mask is saturated green (med R31 G199 B35, luma
~150) while its baked skin - projected FROM THE SAME PHOTO by the loft pipeline - scores 2.5%
palette agreement. A fish cannot be a colour its own bake lacks: that green is algae/soft coral,
and every level ratio computed against the blended median is an art-vs-reef number.

This is the fish-only control the palette-bucket selector could not be (it self-confirms, proven:
yellow_tang scored 0.3% near its own skin's palette because stored skins are unlit - and robust
30.2). Here the rejection is PHOTO-ONLY: hue angle 85-175 deg (green family, which no fish in the
fleet has as a body colour - the saddle/ornate photos' teal-water is cyan-side and stays), with
a chroma floor so pale/grey pixels are kept. Prints per species: green share of mask, robust vs
the full mask and vs the green-rejected mask, and whether each species' LEVEL flag flips side
under the correction. A fleet-wide correction is the only honest form: one species moving can be
art; every species moving together is the instrument.

The mask, the green test, the quantile law and the sheet reader are NOT copied here: the gate's
definitions are exec'd VERBATIM up to its fleet loop (the pattern pilot/retone_floor_tradeoff.py
established). The first draft of this control hand-copied the mask and had already drifted (a
border of -12 against the gate's -8) - the exact failure class this campaign keeps catching. The
robust/all column below must equal the gate's printed robust column; that agreement is the check
that this file still audits the shipped instrument.
"""
import io
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(HERE, 'fish_photo_fidelity.py')
_src = io.open(GATE, encoding='utf-8').read()
CUT = 'rows, missing = [], []'
if CUT not in _src:
    raise SystemExit('the gate no longer contains "%s" - re-point this cut, do not hand-copy its maths' % CUT)
_G = {'__file__': GATE}
exec(compile(_src.split(CUT)[0], GATE, 'exec'), _G)
photo_subject, green_pixels, mask_green_frac = _G['photo_subject'], _G['green_pixels'], _G['mask_green_frac']
GREEN_MIN_FRAC, lum, QS = _G['GREEN_MIN_FRAC'], _G['lum'], _G['QS']
sheet_luminance, PHOTO, FISH, FRAMES = _G['sheet_luminance'], _G['PHOTO'], _G['FISH'], _G['FRAMES']
CATALOG = _G['CATALOG']


def robust(sq, ref_rgb):
    """The gate's own robust: median of the 13-point per-quantile ratio, against this reference."""
    return float(np.median(sq / np.maximum(np.percentile(lum(ref_rgb), QS), 1e-6)))


def main():
    rows = []
    for f in sorted(os.listdir(FISH)):
        stem = f[:-len('_r.png')]
        if not f.endswith('_r.png') or stem not in CATALOG:
            continue
        pp = os.path.join(PHOTO, stem + '.jpg')
        sh = sheet_luminance(os.path.join(FISH, f), FRAMES)
        sub = photo_subject(pp) if os.path.exists(pp) else None
        if sh is None or sub is None:
            continue
        sq = np.percentile(sh, QS)
        gf = mask_green_frac(sub)
        keep = sub[~green_pixels(sub)]
        r_all = robust(sq, sub)
        r_f = robust(sq, keep) if len(keep) > 200 else None
        rows.append((stem, gf, r_all, r_f, float(lum(sub).mean()),
                     float(lum(keep).mean()) if len(keep) > 200 else float('nan')))
    if not rows:
        raise SystemExit('nothing measured - run from the repo root')
    med = float(np.median([r[2] for r in rows]))
    med_f = float(np.median([r[3] if r[3] is not None else r[2] for r in rows]))
    print('mask and green law: exec\'d from the shipped gate; FRAMES=%d' % FRAMES)
    print('%-22s  green%%  robust/all  robust/green-rej   off-med all / corrected  VOIDED?' % 'species')
    flips = []
    for stem, gf, ra, rf, la, lf in sorted(rows, key=lambda x: -x[1]):
        off_a, off_f = ra / med, (rf / med_f if rf is not None else float('nan'))
        void = gf >= GREEN_MIN_FRAC
        if void:
            bad = off_a < 0.62 or off_a > 1.5
            if bad:
                flips.append('%s (%.2f -> %.2f)' % (stem, off_a, off_f))
        print('%-22s  %5.1f     %6.3f       %s        %.3f / %.3f      %s'
              % (stem, gf * 100, ra, '%6.3f' % rf if rf is not None else '   n/a',
                 off_a, off_f, 'YES' if void else '-'))
    print('\nfleet median robust: all-mask %.3f   green-rejected %.3f' % (med, med_f))
    moved = max(abs((r[3] if r[3] is not None else r[2]) - r[2]) for r in rows if r[1] < 0.01)
    print('largest change among <1%%-green species: %.4f (must be ~0: the rule is targeted)' % moved)
    print('level flags voided by the correction: %s' % (', '.join(flips) if flips else 'none'))


if __name__ == '__main__':
    main()
