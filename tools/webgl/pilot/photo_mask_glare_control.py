"""Does GLARE rejection - like the green rejection before it - explain the fleet's last tone flags?

WHY (2026-11-10, after the cleaner round shipped the green-swallow law): three species sit outside
the g/rig band - moorish_idol 1.167 CRUSHED, ornate_butterfly 0.820 and convict_tang 0.875 WASHED -
and the gate already annotates every one of them '(photo mask is 21-29% glare - unreliable)'. The
mechanism is the green fault on the OTHER end of the range: sunlit water inside the colour-distance
blob cannot exist in albedo, and it fattens the photo's HIGH quantiles. A fatter photo top makes the
sheet's curve look steeper (fake CRUSHED) or shallower (fake WASHED) depending on where the blob's
mass sits - a ratio measured against the reef, again, not against the fish.

Same discipline as pilot/photo_mask_green_control.py, which settled the cleaner: the rejection is
PHOTO-ONLY (luma > 200 inside the mask - the gate's own glare metric, no art input), it is applied
FLEET-WIDE, and the species with no glare must not move (< 0.001) or the rule is a re-baseline, not
a correction. Two conventions are measured, because the laws compose: green-rejected (the shipped
level law) and green+glare-rejected (animal-side pixels only). The g/rig verdict band (0.90/1.10) is
the gate's; the grade removal (g / g_rig) is the gate's rig_gamma() verbatim. Nothing is copied:
the gate's definitions are exec'd up to its fleet loop - the cut string is load-bearing.

usage: python photo_mask_glare_control.py

VERDICT (same evening, this file's fleet run): the hypothesis FAILS. No flag dissolves - all three
move FURTHER out of band (ornate 0.820 -> 0.569, convict 0.875 -> 0.716, moorish 1.167 -> 1.275) -
and the rule MANUFACTURES fresh CRUSHED flags on three in-band, human-approved fish (anthias 1.140,
saddle 1.103, achilles 1.251) while clean-mask species move <= 0.007. A correction that invents
outliers is a re-baseline, not a clean-up. The dis-analogy with green is the mechanism: the green
law removed a colour family NO fish in the fleet wears (provably photo-only); glare pixels are not
that - moorish's streamers are white and convict's bars are pale, so a luma>200 rejection cuts real
body colour out of the reference. Conclusion: the glare metric stays a DIAGNOSTIC annotation, never
a law; the three flags are reference-robust - real sheet-vs-photo contrast differences, understated
by the all-mask ratio rather than created by it - and remain an eye queue (B-tone-ab-fleet.png),
not a work order. The gate convention is unchanged; fleet exit 0 stands.
"""
import io
import os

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
lum, GQS, fit_gamma_q = _G['lum'], _G['GQS'], _G['fit_gamma_q']
sheet_luminance, rig_gamma = _G['sheet_luminance'], _G['rig_gamma']
PHOTO, FISH, FRAMES, CATALOG = _G['PHOTO'], _G['FISH'], _G['FRAMES'], _G['CATALOG']
GLARE = 200.0                                     # the gate's own glare threshold (ph > 200)
GLARE_MIN_FRAC = 0.15                             # same floor the green law shipped with


def fit_g(sq, ref_rgb):
    """The gate's slope fit against THIS reference; None when the fit is not identifiable."""
    return fit_gamma_q(sq, np.percentile(lum(ref_rgb), GQS))


def flag(gc):
    if gc is None:
        return '-'
    return 'CRUSHED' if gc > 1.10 else ('WASHED' if gc < 0.90 else 'in band')


def main():
    rig = rig_gamma()
    g_rig = rig[2] if rig else None
    if not g_rig:
        raise SystemExit('rig curve not measurable - the gate reports no g_rig, verdicts would be raw')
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
        sq = np.percentile(sh, GQS)
        gl = float((lum(sub) > GLARE).mean())
        gf = mask_green_frac(sub)
        nong = sub[~green_pixels(sub)]
        animal = sub[~green_pixels(sub) & (lum(sub) <= GLARE)]
        fits = [fit_g(sq, ref) for ref in (sub, nong if len(nong) > 200 else sub,
                                           animal if len(animal) > 200 else nong)]
        gcs = [None if m is None else m[1] / g_rig for m in fits]
        rows.append((stem, gf, gl, gcs[0], gcs[2], len(animal), len(sub)))
    if not rows:
        raise SystemExit('nothing measured - run from the repo root')
    print('mask, green law, glare metric, GQS fit and rig_gamma exec\'d from the shipped gate;'
          ' g_rig %.3f; GLARE %d, floor %.0f%% of mask' % (g_rig, GLARE, GLARE_MIN_FRAC * 100))
    print('%-20s  green%%  glare%%      g/rig  full -> green+glare-rejected     flag full -> corrected'
          % 'species')
    flips, made = [], []
    for stem, gf, gl, gc_a, gc_c, na, nt in sorted(rows, key=lambda x: -x[2]):
        f_a, f_c = flag(gc_a), flag(gc_c)
        if f_a in ('WASHED', 'CRUSHED') and f_c == 'in band':
            flips.append('%s (%s %s -> %.3f)' % (stem, f_a.lower(), '%.3f' % gc_a, gc_c))
        if f_a == 'in band' and f_c in ('WASHED', 'CRUSHED'):
            made.append('%s (%.3f -> %s)' % (stem, gc_a, f_c.lower()))
        # the pixel budget travels with the number: a correction that starves the reference is
        # exactly what manufactures a flag (see the achilles/anthias/saddle rows)
        print('%-20s  %5.1f   %5.1f      %s  ->  %s      %s -> %-8s  ref %d/%d px'
              % (stem, gf * 100, gl * 100,
                 '%.3f' % gc_a if gc_a is not None else '  n/a ',
                 '%.3f' % gc_c if gc_c is not None else '  n/a ', f_a, f_c, na, nt))
    clean = [abs((b or 0) - (a or 0)) for _, gf, gl, a, b, _, _ in rows if gf < 0.01 and gl < 0.05]
    if clean:
        print('largest g/rig change among clean-mask species: %.4f (must be ~0: the rule is targeted)'
              % max(clean))
    print('flags DISSOLVED by the correction: %s' % (', '.join(flips) if flips else 'NONE - the flags stand'))
    print('flags MANUFACTURED by the correction (over-correction signature): %s'
          % (', '.join(made) if made else 'none'))


if __name__ == '__main__':
    main()
