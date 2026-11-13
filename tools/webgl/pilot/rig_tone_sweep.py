"""Read a pilot/rig_tone_sweep.js result and say whether the rig's DIFFUSE BALANCE can move a species' contrast.

WHY THIS IS THE NEXT STEP. fish_photo_fidelity.py says the fleet's tone is right in the median (art g 1.003) but
that individual sheets disagree with their own photographs: raccoon_butterfly 1.493, stripebelly_puffer 1.139,
saddle_wrasse 1.282 crushed; humuhumu 0.865 washed. `skin_tone_probe.py` then measured the owner and answered in
numbers: skin g against shipped g gives r +0.506, r2 0.26. The authored texture explains A QUARTER of the spread,
so three quarters is created after the texture - which rules out eleven skin re-bakes as the lever, and rules out
a GLOBAL rig change too, because the median already matches. What is left is per-species balance: our rig is a
hard directional key, while an underwater photograph is lit by scattered light, and how much shading range a key
develops depends on that species' own curvature.

TWO THINGS MUST BE TRUE BEFORE THIS FILE IS ALLOWED TO RECOMMEND ANYTHING.
  1. THE CONTROL. The d = 1.0 variant is the shipped rig at capture resolution, and it must reproduce the film
     driver's OWN negatives for that species (the same measurement `skin_vs_lit_probe.py` validated at 0.011 and
     0.055). If it does not, the page state is not the bake state and every other row in the table is noise.
  2. MONOTONICITY. A balance axis that does not move g one way cannot be tuned - the recommendation would land
     on a point the rig cannot reach. `bake_light_probe.py` is the precedent: its hemi sweep went 1.150 -> 1.102
     -> 1.137 and the honest verdict was that no knob was there. So a non-monotone sweep prints its table and
     names NO balance.
The level is also checked - and the check is axis-specific, because the two axes hold level differently. The RIG
sweep scales all three lights back to the shipped mean by iteration, so if the measured means are not flat the table
is really an exposure sweep wearing a contrast costume - the exact confound that voided that earlier hemi sweep. The
SKIN GAMMA curve is median-PIVOTED: the median byte is preserved by construction and the mean is expected to move
(moorish_idol's ladder, 2026-11-10: mean drifts 26.5% across g 0.815->1.198 while the gate's own level statistic,
the median of art/photo quantile ratios, drifts 6.8% and only 3.5% at the named row). So gamma tables are judged
level-held on that gate statistic, not on the mean - and raccoon's shipped recommendation stands as precedent that a
drifting mean does not poison a median-pivoted ladder.

THE TARGET IS NOT 1.000. It is the fleet's OWN approved median, measured here from the surviving film negatives of
every species that has a photograph, because the fish the human watches every day (yellow_tang 1.139, achilles 1.018,
parrotfish 1.040) sit near 1.05, not 1.00. Demanding 1.000 would "correct" healthy art and chase the fleet.

usage: rig_tone_sweep.py <sweep.json> [...] [--target G]
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bake_light_probe import ROOT, GQS, load_gate          # noqa: E402  one implementation of the math
from skin_vs_lit_probe import rig_g                        # noqa: E402  the fleet gate's own rig gamma
from resample_g_cost import FILM_TAG, negative_g          # noqa: E402  capture-resolution control

G = load_gate(os.path.join(HERE, 'fish_photo_fidelity.py'))
PHOTO = os.path.join(ROOT, 'tools', 'fish-photo', 'src')
TOL = 0.08            # same control tolerance bake_light_probe.py uses to call a sweep valid


def fleet_target(g_rig):
    """Median corrected g across every species whose film negatives AND photo both exist."""
    vals = []
    for stem, tag in FILM_TAG.items():
        pp = os.path.join(PHOTO, stem + '.jpg')
        if not os.path.exists(pp):
            continue
        photo = G['fish_luminance'](pp)
        if photo is None:
            continue
        got = negative_g(stem, 'B-pilot-%s-f' % tag, photo, g_rig)
        if got:
            vals.append(got[0])
    if len(vals) < 6:
        return None, len(vals)
    return float(np.median(vals)), len(vals)


def g_of(variant, photo_dense, g_rig):
    if list(variant.get('ladder') or []) != GQS:
        return None
    fit = G['fit_gamma_q'](np.array(variant['gq'], dtype=float), photo_dense)
    return fit[1] / g_rig if fit else None


def main(paths):
    st = G['tone_settings']()
    if st is None:
        raise SystemExit('cannot read the tone chain from main.js - nothing can be grade-corrected')
    mode, exposure = st
    g_rig = rig_g(mode, exposure)
    argv, tgt, skip, negs = [], None, False, {}
    for p in paths:                      # the value of --target is consumed, NOT left to be opened as a sweep file
        if skip == 'neg':
            stem_k, pref_v = p.split('=', 1)
            negs[stem_k] = pref_v
            skip = False
        elif skip:
            tgt, skip = float(p), False
        elif p == '--target':
            skip = True
        elif p == '--neg':
            skip = 'neg'
        elif not p.startswith('--'):
            argv.append(p)
    med, n = fleet_target(g_rig)
    if tgt is None:
        if med is None:
            raise SystemExit('cannot measure the fleet median from negatives (%d species) - pass --target' % n)
        tgt = med
        print('target g %.3f = the fleet median measured from %d species\' own film negatives' % (tgt, n))
    else:
        print('target g %.3f given on the command line (fleet median is %s)' % (tgt, '%.3f' % med if med else '?'))
    print('grade: %s @ %.2f, rig g %.3f; corrected g is divided by that\n' % (mode, exposure, g_rig))
    for p in argv:
        doc = json.load(open(p, encoding='utf-8'))
        stem = doc['stem']
        pp = os.path.join(PHOTO, stem + '.jpg')
        photo = G['fish_luminance'](pp) if os.path.exists(pp) else None
        if photo is None:
            print('\n%s: no usable source photo - nothing to match, so no recommendation.' % stem)
            continue
        pd = np.percentile(photo, np.array(GQS))
        tag = FILM_TAG.get(stem)
        # --neg stem=B-pilot-<tag>-f overrides which negatives are the control's memory: when a species was
        # RE-filmed on a later material/asset state, the old prefix is the wrong era and the control must
        # compare the page against the film that actually produced the shipped art (anthias i5, 2026-11-14).
        npref = negs.get(stem) or ('B-pilot-%s-f' % tag if tag else None)
        neg = negative_g(stem, npref, photo, g_rig) if npref else None
        print('=== %s   (rig key %s, fill %s, hemi %s; negatives g %s) ==='
              % (stem, doc['key'], doc['fill'], doc['hemi'], '%.3f' % neg[0] if neg else '  -  '))
        # THE CONTROL RUNS FIRST, BEFORE ANY ROW IS QUOTED. d = 1.0 is the shipped rig re-rendered at capture
        # resolution, so it must reproduce that species' own film negatives. If it cannot, the page is not in the
        # baked state and the whole table describes a rig that never filmed anything.
        base = next((v for v in doc['variants'] if v['mix'] == 1.0), None)
        g_base = g_of(base, pd, g_rig) if base else None
        if g_base is None:
            print('  no usable d = 1.0 control row (missing or wrong ladder) - the sweep has no baseline.')
            continue
        if neg:
            d = abs(g_base - neg[0])
            print('  control: shipped rig g %.3f vs film negatives %.3f -> %+.3f (%s, tol %.2f)'
                  % (g_base, neg[0], g_base - neg[0], 'PASSES' if d < TOL else 'FAILED', TOL))
            if d >= TOL:
                print('  CONTROL FAILED: this page state is not the baked state, so the sweep describes a rig')
                print('  that never filmed the art. It names NO balance - reproduce the bake state first.')
                continue
        else:
            print('  control: no film negatives for this species - the sweep is uncontrolled, so its')
            print('  recommendation is a hypothesis for the eye, not a number to film against.')
        # TWO AXES speak this schema. pilot/rig_tone_sweep.js sweeps the RIG balance (rows carry mix/scale);
        # pilot/skin_retone_probe.js sweeps a SKIN gamma applied to the texture (rows carry gamma). The gates
        # are identical - control must reproduce the film negatives, the axis must be monotone, level must be
        # held - but a recommendation is a work order, so it must name the lever that applies to THIS axis.
        gamma_axis = bool(doc['variants']) and 'gamma' in doc['variants'][0]
        hdr = 'gamma' if gamma_axis else 'mix'
        print('  %-6s %7s %8s %9s %7s  %s' % (hdr, 'scale', 'mean', 'g corr', 'd g', 'note'))
        gs, means, base_mean = [], [], (base['mean'] if base else 0.0)
        lvls, lvl_base = [], None                 # per-row gate level statistic (median art/photo ratio); see docstring
        # SORT BY MIX BEFORE READING THE AXIS. The JS pushes the d = 1.0 control first and then the sweep list in
        # call order, so with mixes below 1.0 the DOCUMENT order is not the physical order - the saddle's flawless
        # 1.422 -> 1.303 descent across 0.55 -> 2.4 was reported NON-MONOTONE until this was fixed. A monotonicity
        # gate that judges unsorted data convicts a working rig.
        for v in sorted(doc['variants'], key=lambda w: w['mix']):
            g = g_of(v, pd, g_rig)
            if g is None:
                print('  %-6s %7s %8s %9s %7s  %s'
                      % ('%.2f' % v['mix'], '%.3f' % v['scale'], '%.1f' % v['mean'], '   -   ', '   -  ',
                         'ladder is not the gate\'s GQS'))
                continue
            gs.append(g)
            means.append(v['mean'])
            lvls.append(float(np.median(np.asarray(v['gq'], dtype=np.float64) / pd)))
            if v['mix'] == 1.0:
                lvl_base = lvls[-1]
                note = 'CONTROL (shipped skin)' if gamma_axis else 'CONTROL (shipped rig)'
            else:
                note = ''
            print('  %-6s %7.3f %8.1f %9.3f %+7.3f  %s'
                  % ('%.2f' % v['mix'], v['scale'], v['mean'], g, g - tgt, note))
        if len(gs) < 3:
            print('  only %d usable points - too few to read a slope; no recommendation.' % len(gs))
            continue
        diffs = np.diff(gs)
        mono = bool(np.all(diffs < 1e-4) or np.all(diffs > -1e-4))
        spread = max(gs) - min(gs)
        flat = (max(means) - min(means)) / max(base_mean, 1e-6)
        print('  -> g spans %.3f (%+.3f from the shipped %.3f), monotone %s, mean drift %.1f%%'
              % (spread, gs[-1] - gs[0], gs[0], mono, 100 * flat))
        if not mono:
            print('  NON-MONOTONE: the balance axis does not move contrast one way, so it cannot be tuned.')
            print('  Name no mix (precedent: bake_light_probe\'s hemi sweep, which returned and went back up).')
            continue
        if gamma_axis and lvl_base:
            lvl_drift = max(abs(x / lvl_base - 1.0) for x in lvls)
            print('  -> level judged on the gate statistic (median art/photo quantile ratio): %.1f%% across the'
                  % (100 * lvl_drift))
            print('     ladder; mean drifts %.1f%% BY DESIGN of the median-pivoted curve (see docstring law).'
                  % (100 * flat))
            if lvl_drift > 0.08:
                print('  LEVEL NOT HELD even on the gate statistic: a gamma ladder that moves the level the gate')
                print('  reads is an exposure edit, not the median-pivoted contrast edit. It names no gamma.')
                continue
        elif not gamma_axis and flat > 0.08:
            print('  LEVEL NOT HELD: mean drifts %.1f%% across the sweep. Under ACES, brightness alone moves g,' % (100 * flat))
            print('  so these rows mix contrast with exposure - the confound that voided the old hemi sweep.')
            print('  The JS restores level by iteration (rig_tone_sweep.js); a sweep this drifted is stale or')
            print('  broken. Re-run against the current probe before trusting ANY row of this table.')
            continue
        if spread < 0.05:
            print('  The %s barely moves g (< 0.05) - the species\' contrast is not ours to tune here.'
                  % ('skin gamma' if gamma_axis else 'balance'))
            continue
        best = min(doc['variants'], key=lambda v: abs(g_of(v, pd, g_rig) - tgt)
                   if g_of(v, pd, g_rig) is not None else 9e9)
        if abs(g_base - tgt) <= abs(g_of(best, pd, g_rig) - tgt):
            print('  shipped %s is already closest to target - LEAVE THIS FISH ALONE.'
                  % ('skin' if gamma_axis else 'balance'))
        elif gamma_axis:
            print('  RECOMMEND skin gamma %.2f (g %.3f vs target %.3f): retone %s\'s skin PNG with the'
                  % (best['mix'], g_of(best, pd, g_rig), tgt, stem))
            print('  same pivot-median curve this probe applied (pivot %s reported in the JSON), re-export'
                  % ','.join(str(x) for x in (doc.get('pivot') or [])), )
            print('  the GLB, re-film, and re-run fish_photo_fidelity.py - the sheet, not this render, ships.')
        else:
            print('  RECOMMEND mix %.2f at scale %.3f (g %.3f vs target %.3f): re-film %s through'
                  % (best['mix'], best['scale'], g_of(best, pd, g_rig), tgt, stem))
            print('  swim_film_driver.js with that balance, then re-run fish_photo_fidelity.py - the sheet, not')
            print('  this render, is what ships.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
