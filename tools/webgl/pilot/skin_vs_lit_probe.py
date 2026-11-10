"""Where does a species' contrast fault come from: the SKIN, or the FILMING?

WHY THIS EXISTS. With the fleet's tone slip cleared of the light rig (BOARD 05:3x-06:1x, pilot/bake_light_probe.py),
what is left for "as close to photo-realistic as possible" is per-species CONTRAST against each species' own
photograph: washed cleaner_wrasse 0.626 and humuhumu 0.746, crushed raccoon_butterfly 1.276, saddle_wrasse 1.095,
stripebelly_puffer 0.973, highlights muted on humuhumu 0.87 and puffer 0.85. Two different fixes follow from two
different causes, and guessing wrong costs either twelve skin re-bakes or a re-film of the whole fleet:
  - the ALBEDO already deviates by about as much as the render -> the skin (tools/fish-3d/prep_fish_skin.py)
  - the albedo is faithful and only the LIT render deviates    -> the film rig on that species' shape

HOW IT SEPARATES THEM. pilot/skin_lit_probe.js renders the SAME fish twice under the SAME framing and mask: once
through a MeshBasicMaterial carrying the fish's own texture (lights cannot touch a basic material - that is the
authored skin speaking), once through the real film rig v2 (key 0xffede0/2.6, cool fill 0xbfe4ff/1.0, hemi
0x9fd8ff->0x5a6a50/1.9) exactly as pilot/swim_film_driver.js installs it. Both land in an unsigned-byte RT with
no tone mapping, which is what the shipped film path does, and both are graded here per pixel with the baker's
own ACES@1.05+sRGB. The bytes are LINEAR light in both passes - three decodes an sRGB skin before shading - so
grading only the lit pass compares photo^2.2 against photo and calls a faithful skin crushed.

TWO CONTROLS, BOTH MANDATORY, AND BOTH CAUGHT A FAULT ONCE ALREADY.
  1. THE FITTER. g is a log-log slope over the gate's dense percentile ladder (GQS = p8..p92, 85 points). It is
     computed by fit_gamma_q, which the fleet gate itself uses, and the page is handed that exact ladder. An
     earlier version of this probe fitted on the 6 end quantiles and returned g 1.21 for yellow_tang, whose
     shipped sheet the fleet gate measures at 0.93. A g fitted on a different percentile set is not the gate's g.
  2. THE FILM NEGATIVES, AT CAPTURE RESOLUTION. The lit column is checked against the film driver's own
     B-pilot-<tag>-f<N> negatives, graded with pilot_bake's own curve and left at capture resolution, so the two
     sides of the comparison differ by the RIG and nothing else. It is deliberately NOT the shipped sheet: that
     has been through pilot_bake.downscale, which measurably lowers g (-0.05..-0.27 across four species, always
     downward, by an amount tracking each species' cell width - priced by pilot/resample_g_cost.py). Gating on
     the sheet conflated resolution error with rig error and voided two valid species by an identical 0.077 -
     identical on different fish is a pipeline step, never an artwork. The sheet is still printed, as the end of
     the chain, not as a gate. A sweep on the wrong RIG still fails this test loudly: the ?bake= canvas lights
     read mean 85.8 against the shipped 155.4.

READ IT LIKE THIS: g_lit reproduces the negatives' g (control passes), then compare g_albedo and g_lit to 1.000.
A species is only comparable to ITSELF across the two columns; never rank species against each other, which is
the mistake that produced "seven of twelve species washed" earlier tonight (an achilles tang really is near-black).

LIMITATION, STATED: a photograph is a LIT fish, so a perfect skin's unlit albedo is not expected to sit at
g = 1.000 either - the albedo column is an indicator of where the deviation originates, not a gate. The lit
column is the one with a hard control.

usage: skin_vs_lit_probe.py <probe.json> [...]
  the JSON is pilot/skin_lit_probe.js's output:
  {stem, variants:[{mode: albedo|lit, graded, mean, nPix, q:{...}, gq:[...], ladder:[...]}]}
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bake_light_probe import ROOT, GQS, QS, ends, load_gate  # noqa: E402  one implementation of the math
from resample_g_cost import FILM_TAG, negative_g  # noqa: E402  the same-negative reference, priced in g

G = load_gate(os.path.join(HERE, 'fish_photo_fidelity.py'))
TOL = 0.06          # how far the lit re-render may sit from the shipped sheet's g before the sweep is void


def rig_g(mode, exposure):
    """The tone chain's OWN g: grade a plain sRGB ramp and fit it against itself un-graded. The fleet gate
    divides species g by this, so the corrected number is the art, not the renderer."""
    lin = np.linspace(0.004, 1.0, 4000)
    plain = G['srgb_encode'](lin) * 255.0
    r = G['fit_gamma'](G['grade'](plain, mode, exposure), plain)
    return r[1] if r else None


def main(paths):
    st = G['tone_settings']()
    if st is None:
        raise SystemExit('cannot read the tone chain from main.js - nothing can be grade-corrected')
    mode, exposure = st
    g_rig = rig_g(mode, exposure)
    if not g_rig:
        raise SystemExit('the rig tone chain could not be fitted - g cannot be corrected')
    print("grade: %s @ %.2f, contributing g %.3f; corrected g = this pass's g / that" % (mode, exposure, g_rig))
    print("g is fitted on the gate's %d-point ladder (p%d..p%d) by the gate's own fit_gamma_q"
          % (len(GQS), min(GQS), max(GQS)))
    for p in paths:
        doc = json.load(open(p, encoding='utf-8'))
        stem = doc['stem']
        pp = os.path.join(ROOT, 'tools', 'fish-photo', 'src', stem + '.jpg')
        if not os.path.exists(pp):
            print('\n%s: no source photo at %s - CANNOT be checked against reality' % (stem, pp))
            continue
        photo = G['fish_luminance'](pp)
        if photo is None:
            print('\n%s: photo subject could not be isolated' % stem)
            continue
        photo_pct = {q: float(np.percentile(photo, q)) for q in QS}
        photo_dense = np.percentile(photo, np.array(GQS))
        print('\n=== %s  (bake id %s, %d frames/pass, photo subject %d px) ==='
              % (stem, doc.get('species'), doc['variants'][0].get('frames') or 3, photo.size))

        # ---- control: the film driver's OWN negatives, at the SAME resolution as this render ----------
        # Why not the shipped sheet: pilot_bake.downscale measurably lowers g (-0.05..-0.27 over four species,
        # always downward, by an amount that tracks each species' cell width - see resample_g_cost.py). Scoring
        # a capture-resolution render against a resampled sheet therefore reports a resolution difference and
        # calls it a rig difference, which is exactly how two valid species came back "sweep void" an identical
        # 0.077 apart. The negatives are the same film path, rig and resolution, so what is left between them
        # and this render IS the rig. The shipped sheet is still printed, as the end of the chain, not as a gate.
        g_sheet, g_neg = None, None
        sheet = G['sheet_luminance'](os.path.join(ROOT, 'images', 'fish', stem + '_r.png'), 24)
        if sheet is not None:
            r = G['fit_gamma'](sheet, photo)
            if r:
                g_sheet = r[1] / g_rig
        tag = FILM_TAG.get(stem)
        if tag:
            g_neg = negative_g(stem, 'B-pilot-%s-f' % tag, photo, g_rig)
        print('  shipped sheet g %s (post-resample, context only)   |   film negatives g %s at capture res'
              % ('%.3f' % g_sheet if g_sheet else '   -   ',
                 '%.3f' % g_neg[0] if g_neg else '  -  (no negatives on disk)'))

        # ---- the two passes ----------------------------------------------------------------------
        g_pass = {}
        print('  %-8s %7s %9s %8s %8s   %s' % ('pass', 'mean', 'g corr', 'R_low', 'R_high', 'reading'))
        for v in doc['variants']:
            gq = v.get('gq')
            if not gq:
                print('  %-8s  NO DENSE LADDER in this JSON - refusing to fit on end quantiles (that is'
                      ' the fault this file exists to fix)' % v['mode'])
                continue
            if list(v.get('ladder') or []) != GQS:
                print("  %-8s  ladder is not the gate's GQS - the fit would not be the gate's fit"
                      % v['mode'])
                continue
            q = {int(k): float(x) for k, x in v['q'].items()}
            e = ends(q, photo_pct, mode, exposure)
            r = G['fit_gamma_q'](np.array(gq, dtype=float), photo_dense)
            if not r:
                print('  %-8s  not fittable' % v['mode'])
                continue
            gc = r[1] / g_rig
            g_pass[v['mode']] = gc
            note = ('WASHED' if gc < 0.90 else 'CRUSHED' if gc > 1.10 else 'faithful')
            if v['mode'] == 'lit' and g_neg:
                note += '  (rig control vs negatives: %.3f, %s)' % (
                    abs(gc - g_neg[0]), 'PASSES' if abs(gc - g_neg[0]) <= TOL else 'FAILED - sweep void')
            print('  %-8s %7.1f %9.3f %8s %8s   %s' % (
                v['mode'], v['mean'], gc, '%.3f' % e[0] if e else '-', '%.3f' % e[1] if e else '-', note))

        # ---- verdict, only if the control held ---------------------------------------------------
        if g_neg is None:
            print('  -> NO VERDICT: no film negatives at capture resolution for this stem, so the rig'
                  ' replication cannot be checked (the shipped sheet is post-resample and cannot serve)')
            continue
        if 'lit' not in g_pass:
            print('  -> NO VERDICT: the lit pass is missing or unquotable')
            continue
        d = abs(g_pass['lit'] - g_neg[0])
        if d > TOL:
            print('  -> NO VERDICT: the re-render reads g %.3f where the same rig\'s negatives read %.3f'
                  ' (off by %.3f > %.2f)' % (g_pass['lit'], g_neg[0], d, TOL))
            print('     the page state is not the bake state; fix the rig replication before believing any'
                  ' number above')
            continue
        ga = g_pass.get('albedo')
        if ga is None:
            print('  -> control PASSES (lit reproduces the rig), but there is no albedo pass to report')
            continue
        # THE ALBEDO COLUMN CANNOT CARRY A VERDICT, and this line used to give it one. A photograph is a LIT
        # fish; this pass is the same fish UNLIT. Unlit-vs-lit is a systematic physical difference, not a fault,
        # so there is no reference for "albedo g should be 1.000" - which is why the check called the fleet's
        # known-healthy reference fish (yellow_tang) and every other species alike "THE SKIN". Four species'
        # worth of skin edits would have been ordered off an artifact of my own comparison.
        # What the pass IS good for: absolute dark-patch content, and cross-species comparison of the same
        # quantity, both in pilot/skin_dark_audit.py, where no photograph is involved.
        print('  -> LIT g %.3f reproduces the rig; that is the shipped look and the number to act on.'
              % g_pass['lit'])
        print('     albedo g %.3f is reported for context ONLY: unlit texture vs a LIT photograph has no'
              ' expected value, so it localises nothing by itself' % ga)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
