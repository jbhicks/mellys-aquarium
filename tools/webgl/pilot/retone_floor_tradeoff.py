"""Can ONE power curve fix saddle's slope AND its floor? Decided from sweep bytes already measured, no GPU.

WHY THIS EXISTS. The retone campaign fixed saddle_wrasse's contrast (g/rig 1.282 -> 1.017) but the same curve is
designed to cause what the fleet gate then flagged: `R_low 1.52 = +29 stored units`, the only species ABOVE the gate's
own 25-unit detection floor. A median-pivoted power curve with gamma < 1 pulls everything toward the median, so while it
compresses the highlights (that is the crush fix) it LIFTS the shadows (that is the floor fault). One parameter, two
axes. The campaign's rule is that a fault above the detection floor gets acted on - so the question is not whether to
care, it is whether a different gamma satisfies BOTH constraints, or whether the one-curve family is structurally
incapable and a second curve segment is required.

WHAT COUNTS AS A CONSTRAINT (the gate's own numbers, not mine):
  slope : g/rig in [0.90, 1.10]  - exactly the fleet gate's WASHED/CRUSHED flags (fish_photo_fidelity.py L398/L400);
  floor : sheet bottom minus grade(photo bottom) <= 25 stored units - the gate's own measured sensitivity (L276, L461).

THE ANSWER IS ALREADY ON DISK. pilot/skin_retone_probe.js sweeps the live texture and returns quantiles on the fleet
gate's OWN ladder (GQS = p8..p92 step 1), graded with the gate's own ACES@1.05+sRGB. The floor needs exactly
p8/p15/p22 and the ceiling p78/p85/p92, so every gamma row of that sweep already contains a CAPTURE-space floor and
ceiling. What is missing is the capture -> sheet transfer, and that is not guessed: the gate printed saddle's sheet
numbers twice, once on the unretone'd skin (gamma 1.00: g 1.282, floor +22) and once on the retoned one (gamma 0.70:
g 1.017, floor +29), and the sweep measured the capture state underneath both. Two real shipped states calibrate both
transfers; everything else is interpolation between them or is labelled an extrapolation.

FORMS, stated so they can be attacked. Everything below mirrors ends_split() in the gate LITERALLY (it is exec'd, see
GATE_SRC): bottom = median(percentile(x, 8,15,22)), graded photo bottom = grade(median(percentile(photo, 8,15,22))),
units = bottom - graded_photo_bottom. Note the grade is applied to the MEDIAN, not the median of three grades - the
first draft of this file did the latter and so measured a slightly different quantity than the gate it claims to
predict. Units are ABSOLUTE stored units on a fixed reference (the graded photo), which is what makes a capture-space
floor comparable to a sheet-space floor at all: a ratio would not be, it has no scale to transfer.

HONESTY LIMITS, printed by the tool: both transfers are lines through two points, so anything outside them is a
labelled hypothesis; capture rows are 2-phase renders of one fish, not the 24-cell average the sheet is; and the whole
exercise assumes the resample's effect on floor and on g is each roughly a line in the capture value. Nothing here
ships art - it decides whether a second film is a measured move or churn, which is the call the campaign declined
last round for the right reason.

usage: python retone_floor_tradeoff.py <stem> <sweep.json> [--floor 25]
       band = the gate's flags by default; override with --g-lo/--g-hi
"""
import argparse
import io
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
GATE = os.path.join(HERE, 'fish_photo_fidelity.py')
sys.path.insert(0, ROOT)
if not os.path.exists(GATE):
    raise SystemExit('the fleet gate is missing: %s' % GATE)

# The gate's definitions are exec'd VERBATIM, up to (but not including) its fleet loop. Importing the module would run
# the whole fleet audit as a side effect, and copying grade()/ends_split()/lum() in here would create a second tone
# chain - the specific failure this campaign keeps hitting (a rival measurement that agrees by luck). The cut line is
# the first statement of the loop, so the arithmetic below is literally the shipped gate's.
_src = io.open(GATE, encoding='utf-8').read()
CUT = 'rows, missing = [], []'
if CUT not in _src:
    raise SystemExit('the gate no longer contains "%s" - re-point this cut, do not hand-copy its maths' % CUT)
_G = {'__file__': GATE}
exec(compile(_src.split(CUT)[0], GATE, 'exec'), _G)
lum, grade, fish_luminance = _G['lum'], _G['grade'], _G['fish_luminance']
fit_gamma_q, tone_settings, rig_gamma = _G['fit_gamma_q'], _G['tone_settings'], _G['rig_gamma']
GQS, PHOTO_DIR = _G['GQS'], _G['PHOTO']

QLO, QHI = (8, 15, 22), (78, 85, 92)      # ends_split's own windows


def ends_of(ladder, q_values, photo_lo_graded, photo_hi_graded):
    """(floor units, R_low, ceiling units, R_high) for one quantile row, in the gate's forms."""
    at = lambda qs: float(np.median([q_values[ladder.index(q)] for q in qs]))
    lo, hi = at(QLO), at(QHI)
    return (lo - photo_lo_graded, lo / max(photo_lo_graded, 1e-6),
            hi - photo_hi_graded, hi / max(photo_hi_graded, 1e-6))


def median_of(ladder, q_values):
    """The row's own median (p50 of the gate ladder) - the LEVEL the campaign's 8% law protects.

    It belongs in a TOE sweep specifically: a median-pivoted power curve is level-preserving by construction, but a
    multiplicative shadow gain is not - it removes ink from every sub-pivot texel, so the histogram's centre can slide
    even though the pivot itself is untouched. A candidate that fixes the floor by dimming the fish is the same
    "exposure edit wearing a contrast costume" confound the rig sweep caught, one knob further along.
    """
    return float(q_values[ladder.index(50)])


def known_sheet_points(stem):
    """The fleet gate's printed SHEET numbers for this species' shipped states (calibration constants).

    Hard-coded deliberately: these are published verdicts from recorded runs (the BOARD rows quote the gate output),
    and the intermediate sheets they were read from no longer exist on disk. Re-deriving them from a checked-out old
    sheet would silently mix today's photos and skins into a historical number. A constant that is wrong is
    reviewable; a re-derivation that is subtly different is not.
    """
    T = {'saddle_wrasse': [{'gamma': 1.00, 'g_sheet': 1.282, 'units_sheet': 22.0},
                           {'gamma': 0.70, 'g_sheet': 1.017, 'units_sheet': 29.0}]}
    return T.get(stem, [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stem')
    ap.add_argument('sweep')
    ap.add_argument('--g-lo', type=float, default=0.90, help="the gate's WASHED flag boundary")
    ap.add_argument('--g-hi', type=float, default=1.10, help="the gate's CRUSHED flag boundary")
    ap.add_argument('--floor', type=float, default=25.0, help="the gate's own detection floor, stored units")
    ap.add_argument('--level', type=float, default=8.0,
                    help='max median drift from the baseline row, %% (the campaign\'s level law)')
    ap.add_argument('--target', type=float, default=None, help='mark the row nearest this predicted sheet g')
    a = ap.parse_args()

    doc = json.load(io.open(a.sweep, encoding='utf-8'))
    rows = sorted(doc['variants'], key=lambda v: -v['gamma'])
    ladder = list(doc['variants'][0]['ladder'])
    if [min(ladder), max(ladder)] != [8, 92]:
        raise SystemExit('this sweep is not on the gate\'s p8..p92 ladder (%s..%s) - the ends are not in it'
                         % (min(ladder), max(ladder)))

    pp = os.path.join(PHOTO_DIR, a.stem + '.jpg')
    if not os.path.exists(pp):
        pp = os.path.join(PHOTO_DIR, a.stem + '.jpeg')
    if not os.path.exists(pp):
        raise SystemExit('no source photo for %s under %s - a floor needs reality to be lifted above'
                         % (a.stem, PHOTO_DIR))
    photo = fish_luminance(pp)
    if photo is None:
        raise SystemExit('the gate could not mask a subject in %s' % pp)
    st = tone_settings()
    if st is None:
        raise SystemExit('the gate cannot read the tone chain out of main.js')
    tmode, texp = st
    rg = rig_gamma()
    g_rig = rg[2] if rg else None
    if not g_rig:
        raise SystemExit('the gate cannot measure its own rig g - capture g could not be corrected')

    # photo reference, exactly as ends_split computes it: median of the three percentiles, then ONE grade()
    lo_ref = float(np.median(np.percentile(photo, QLO)))
    hi_ref = float(np.median(np.percentile(photo, QHI)))
    lo_graded = float(grade(lo_ref, tmode, texp))
    hi_graded = float(grade(hi_ref, tmode, texp))
    print('%s  photo %s' % (a.stem, os.path.basename(pp)))
    print('  tone chain %s @ %.2f, rig g %.3f (the gate\'s own fitter)' % (tmode, texp, g_rig))
    print('  photo reference: bottom %.1f -> graded %.1f   top %.1f -> graded %.1f%s'
          % (lo_ref, lo_graded, hi_ref, hi_graded,
             '' if lo_ref > 25.0 else '   [photo bottom under the gate\'s dark_floor - ratio form excluded]'))
    print('  (a floor of 0 means the render sits exactly on the graded photo: no lift)')

    gq_ph = np.percentile(photo, GQS)
    cap = []
    print('\ncapture rows (pilot/skin_retone_probe.js, graded with the gate\'s chain):')
    print('  %-12s %9s %9s %9s %9s %9s %8s' % ('gamma/toe', 'g/rig', 'floor', 'R_low', 'ceil', 'R_high', 'median'))
    for v in rows:
        gq = np.asarray(v['gq'], dtype=float)
        r = fit_gamma_q(gq, gq_ph)
        if r is None:
            raise SystemExit('sweep row gamma %s could not be fitted - nothing to transfer' % v['gamma'])
        fu, rlo, hu, rhi = ends_of(ladder, gq, lo_graded, hi_graded)
        c = {'gamma': v.get('calib', v['gamma']), 'toe': v.get('toe', 0.0),
             'label': v.get('label') or ('%.2f' % v['gamma'] + ('' if not v.get('toe') else ' /%.2f' % v['toe'])),
             'g': r[1] / g_rig, 'floor': fu, 'r_lo': rlo, 'ceil': hu, 'r_hi': rhi,
             'med': median_of(ladder, gq)}
        cap.append(c)
        print('  %-12s %9.3f %+9.1f %9.3f %+9.1f %9.3f %8.1f'
              % (c['label'], c['g'], fu, rlo, hu, rhi, c['med']))

    known = known_sheet_points(a.stem)
    if len(known) < 2:
        print('\nThis species has %d recorded SHEET measurements; two are needed to fit the capture -> sheet'
              % len(known))
        print('transfer. Reporting capture space only: the floor ladder above says which way gamma moves the')
        print('floor and how far, which is enough to know whether the coupling is real, not enough to pick a')
        print('gamma. Film once, measure the sheet, and this becomes decidable.')
        return 0
    # Keyed by (gamma, toe): a toe row shares its gamma with a one-knob row, and a dict keyed on gamma alone would
    # let the grid silently overwrite the calibration state it is being compared against.
    by_g = {(round(c['gamma'], 2), round(c['toe'], 2)): c for c in cap}
    k1, k2 = known[0], known[1]
    c1, c2 = by_g.get((round(k1['gamma'], 2), 0.0)), by_g.get((round(k2['gamma'], 2), 0.0))
    if c1 is None or c2 is None:
        raise SystemExit('a calibration state has no toe=0 sweep row (swept %s)' % sorted(by_g))
    print('\ncalibration - the two shipped states the gate AND the sweep both measured:')
    for k, c in ((k1, c1), (k2, c2)):
        print('  gamma %.2f : capture g %.3f floor %+.1f  ->  SHEET g %.3f floor %+.0f'
              % (k['gamma'], c['g'], c['floor'], k['g_sheet'], k['units_sheet']))
    dg, df = c2['g'] - c1['g'], c2['floor'] - c1['floor']
    if abs(dg) < 1e-6 or abs(df) < 1e-6:
        raise SystemExit('degenerate calibration (capture g span %.4f, floor span %.2f)' % (dg, df))
    tg = (k2['g_sheet'] - k1['g_sheet']) / dg
    bg = k1['g_sheet'] - tg * c1['g']
    tu = (k2['units_sheet'] - k1['units_sheet']) / df
    bu = k1['units_sheet'] - tu * c1['floor']
    print('  transfer g   : sheet = %.3f * capture %+0.3f   (resample cost at gamma 0.70: %+.3f)'
          % (tg, bg, tg * c2['g'] + bg - c2['g']))
    print('  transfer floor: sheet = %.3f * capture %+0.1f   (resample cost at gamma 0.70: %+0.1f)'
          % (tu, bu, tu * c2['floor'] + bu - c2['floor']))
    lo_cal, hi_cal = min(k1['gamma'], k2['gamma']), max(k1['gamma'], k2['gamma'])

    # Level baseline: the state the fleet gate ALREADY blessed (the shipped one-knob retone), so "level held" means
    # "as level as the art currently in the product", not "as level as a render nobody approved".
    lev_row = by_g.get((round(k2['gamma'], 2), 0.0)) or by_g.get((round(k1['gamma'], 2), 0.0))
    lev0 = lev_row['med'] if lev_row else cap[0]['med']
    print('  level baseline: %s (median %.1f) - the campaign law is that a contrast edit holds level within %.0f%%'
          % (lev_row['label'] if lev_row else cap[0]['label'], lev0, a.level))

    print('\npredicted SHIPPED result per swept state:')
    print('  %-12s %9s %8s %8s %7s %8s  %s'
          % ('gamma/toe', 'g sheet', 'floor', 'in band', 'level', 'floor ok', 'verdict'))
    good = []
    for c in cap:
        gs, us = tg * c['g'] + bg, tu * c['floor'] + bu
        dl = 100.0 * (c['med'] / lev0 - 1.0)
        in_band, floor_ok, level_ok = a.g_lo <= gs <= a.g_hi, us <= a.floor, abs(dl) <= a.level
        if c['toe']:
            # The two calibration states are both one-knob, so every coefficient here was fitted WITHOUT this row's
            # family in evidence. Legal to rank by, not legal to ship on - the sheet is what proves the transfer.
            tag = 'SECOND KNOB - transfer fitted on one-knob states, so a hypothesis until filmed'
        else:
            tag = 'interpolated' if lo_cal <= c['gamma'] <= hi_cal else 'EXTRAPOLATED - hypothesis'
        if in_band and floor_ok and level_ok:
            good.append(c)
        near = ''
        if a.target is not None and abs(gs - a.target) < 0.02:
            near = '  <= nearest to the fleet target'
        print('  %-12s %9.3f %+8.1f %8s %+7.1f%% %8s  %s%s'
              % (c['label'], gs, us, 'yes' if in_band else 'no', dl,
                 'yes' if floor_ok else 'NO', tag, near))
    print('\nconstraints: g/rig in [%.2f, %.2f] (the gate\'s flags), floor <= %+.0f units (its sensitivity),'
          ' level within %.0f%% of the approved state' % (a.g_lo, a.g_hi, a.floor, a.level))
    in_band_rows = [c for c in cap if a.g_lo <= tg * c['g'] + bg <= a.g_hi]
    if good:
        one_knob = [c for c in good if not c['toe']]
        if one_knob:
            print('SATISFIABLE BY ONE KNOB at gamma %s' % ', '.join('%.2f' % c['gamma'] for c in one_knob))
        else:
            print('SATISFIABLE ONLY WITH THE SECOND KNOB: %s'
                  % ', '.join('gamma %.2f toe %.2f' % (c['gamma'], c['toe']) for c in good))
            print('  which answers the question this file was written to ask: the coupling is a property of ONE')
            print('  knob serving two axes, not of the fish. Two knobs, moving opposite ways on g, can separate them.')
        for c in good:
            gs, us = tg * c['g'] + bg, tu * c['floor'] + bu
            margin = (a.g_hi - gs) if gs >= (a.g_lo + a.g_hi) / 2.0 else (gs - a.g_lo)
            print('  %-12s -> sheet g %.3f (%.3f short of the nearer flag), floor %+.1f (%.1f under detection),'
                  ' level %+0.1f%%'
                  % (c['label'], gs, margin, us, a.floor - us, 100.0 * (c['med'] / lev0 - 1.0)))
        print('  -> re-patch from the PRISTINE backup (never compound a curve on a curve), re-film, re-gate.')
        print('  -> the transfer behind these numbers was fitted on ONE-knob states, so the FILMED sheet is the')
        print('     verdict; if it disagrees with the prediction, the transfer is what was wrong, not the fish.')
    elif in_band_rows:
        best = min(in_band_rows, key=lambda c: tu * c['floor'] + bu)
        print('NOT SATISFIABLE on the swept states. The best in-band case is %s at %+.1f units (detection floor'
              ' %.0f), i.e. %.1f units over.'
              % (best['label'], tu * best['floor'] + bu, a.floor, tu * best['floor'] + bu - a.floor))
        print('  Along ONE knob the coupling is structural: below the median a power curve moves dark pixels TOWARD')
        print('  the pivot, so compressing the crush lifts the floor, and pulling the floor down re-crushes.')
        print('  The second knob breaks that only if the grid visits a PAIR the axes alone do not: a deeper gamma')
        print('  (which LOWERS g) plus a stronger toe (which raises it and lowers the floor). Sweep the grid.')
    else:
        print('NOT SATISFIABLE: no swept state lands inside the g band at all - the same verdict the rig sweep')
        print('  returned for species whose axis saturates short of band. Re-read the sweep before believing it.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
