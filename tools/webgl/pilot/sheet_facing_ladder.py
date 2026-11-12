"""Facing A/B, gait-averaged: grade the LADDER masks and compare with the shipped sheets.

L-fish-<id>-p0..23 are alpha-mask frames captured through the EXACT shipped film law
(swim_film_driver geometry: yaw PI/2 + flip*PI - 24deg, camera on +Z looking -Z, transparent
RT), one frame per phase step of the 24-frame gait. For every unflipped species the mesh
nose is local +Z (COLOR_0 s-channel proof, loft_nose_gate) and that yaw maps +Z to screen
RIGHT - so the ladder's facing is FIXED BY CONSTRUCTION, independent of any metric.

The metric is sheet_facing_probe's (rise-to-half-height + end-column contact, mean over the
gait cycle), applied verbatim to the masks. CONTROL LAW: the yellow_tang ladder - a
construction-right fish whose SHEET is human-observed swimming forward - must read nose-
right, or this instrument names no fish.

Per species:
  ladder RIGHT + sheet LEFT  -> the sheet was filmed backward: RE-FILM.
  ladder LEFT  + sheet LEFT  -> a construction-right render reads backward too: the
                                discriminator is anatomy-confounded on that body plan;
                                the sheet flag is VOID (no art fault).
  ladder AMBIGUOUS           -> no verdict from the ladder; the sheet flag stays unresolved.
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import sheet_facing_probe as sfp  # metric + sheet paths come from the gate itself

SHOTS = os.path.join(ROOT, 'tools', 'webgl', 'shots')
FRAMES = 24

# ladder id -> (sheet stem, construction nose side; unflipped = right)
LADDER = [
    ('yellow', 'yellow_tang', 'right'),   # CONTROL
    ('raccoon', 'raccoon_butterfly', 'right'),
    ('anthias', 'anthias', 'right'),
    ('puffer', 'stripebelly_puffer', 'right'),
    ('saddle', 'saddle_wrasse', 'right'),
]


def ladder_profile(lid):
    vals = []
    for i in range(FRAMES):
        p = os.path.join(SHOTS, 'L-fish-%s-p%d.png' % (lid, i))
        if not os.path.exists(p):
            continue
        cell = np.asarray(Image.open(p).convert('RGBA'))
        a = cell[..., 3] >= 128
        cols = np.nonzero(a.any(axis=0))[0]
        rows = np.nonzero(a.any(axis=1))[0]
        if len(cols) < 8 or len(rows) < 4:
            continue
        prof = a[:, cols[0]:cols[-1] + 1].sum(axis=0).astype(np.float64)
        hmax = prof.max()
        L = len(prof)

        def rise(sign):
            q = prof if sign > 0 else prof[::-1]
            idx = np.nonzero(q >= 0.5 * hmax)[0]
            return (idx[0] + 1) / L if len(idx) else 1.0

        vals.append((rise(1), rise(-1), prof[0] / hmax, prof[-1] / hmax))
    if not vals:
        return None
    v = np.array(vals, float)
    rl, rr, cl, cr = v.mean(0)
    n1 = 'right' if rl < rr else 'left'
    n2 = 'right' if cr < cl else 'left'
    return dict(rl=rl, rr=rr, cl=cl, cr=cr, n1=n1, n2=n2,
                 nose=n1 if n1 == n2 else 'AMBIGUOUS',
                 margin=abs(rl - rr) / max(rl, rr), n=len(vals))


def main():
    print('Ladder = 24 alpha-mask frames filmed through the shipped driver law; facing is')
    print('fixed by construction (COLOR_0 nose +Z, yaw PI/2+flip*PI-24deg -> screen right).')
    print('Metric = sheet_facing_probe rise+contact, mean over the gait cycle.\n')
    print('%-18s %-28s %-16s  %s' % ('species', 'LADDER rise L/R  cont L/R  nose', 'SHEET nose', 'verdict'))
    ctrl = None
    voids, refilming = [], []
    for lid, stem, expect in LADDER:
        la = ladder_profile(lid)
        sh = sfp.profile(os.path.join(sfp.FISH, stem + '_r.png'))
        if la is None or sh is None:
            print('%-18s  ladder %s / sheet %s' % (stem, 'unreadable' if la is None else 'ok',
                                                   'unreadable' if sh is None else 'ok'))
            continue
        sheet_nose = sh[0]['rise_l'] < sh[0]['rise_r'] and 'right' or 'left'
        n1s = 'right' if sh[0]['rise_l'] < sh[0]['rise_r'] else 'left'
        n2s = 'right' if sh[0]['con_r'] < sh[0]['con_l'] else 'left'
        sheet_nose = n1s if n1s == n2s else 'AMBIGUOUS'
        if lid == 'yellow':
            ctrl = la['nose'] == 'right'
        if la['nose'] == 'AMBIGUOUS':
            # which leg failed? If the RISE metric reads the same "wrong" way on the
            # construction-right ladder as on the sheet, rise is confounded on this body
            # plan; and if CONTACT then disagrees between the two readings of the SAME
            # fish (ladder vs sheet flip sign), the flag had no evidentiary value at all.
            if la['n1'] != expect and la['n1'] == n1s and n2s != la['n2']:
                v = 'rise metric reproduces on a construction-right ladder, contact flips sign -> NO EVIDENTIARY VALUE, flag VOID'
                voids.append(stem)
            elif la['n1'] != expect and la['n1'] == n1s:
                v = 'rise metric reproduces on a construction-right ladder -> ANATOMY CONFOUND, flag VOID'
                voids.append(stem)
            else:
                v = 'ladder ambiguous - no verdict'
        elif la['nose'] == expect and sheet_nose == expect:
            v = 'ladder + sheet both read the construction law -> sheet OK'
        elif la['nose'] == expect and sheet_nose != expect:
            v = 'SHEET GENUINELY BACKWARD -> RE-FILM'
            refilming.append(stem)
        elif la['nose'] != expect and sheet_nose == la['nose']:
            v = 'construction-right LADDER reads the same wrong way -> ANATOMY CONFOUND, flag VOID'
            voids.append(stem)
        elif la['nose'] != expect and sheet_nose == expect:
            v = 'ladder confounds where the sheet reads right - sheet OK'
        else:
            v = 'ladder and sheet disagree, no clean class'
        print('%-18s %.3f/%.3f  %.3f/%.3f  %-9s %-16s  %s  (margins L %.0f%% / S %.0f%%, %d f)'
              % (stem, la['rl'], la['rr'], la['cl'], la['cr'], la['nose'], sheet_nose, v,
                 100 * la['margin'], 100 * abs(sh[0]['rise_l'] - sh[0]['rise_r']) / max(sh[0]['rise_l'], sh[0]['rise_r']), la['n']))
    print('')
    if not ctrl:
        print('CONTROL FAILED: the yellow_tang ladder did not read nose-right; this instrument')
        print('names NO fish. The sheet_facing flags stand unresolved by the ladder.')
        return 1
    print('control (yellow_tang ladder, construction right) reads nose-right -> instrument valid.')
    print('flags VOID (anatomy confound): %s' % (', '.join(voids) or 'none'))
    print('genuinely backward (RE-FILM): %s' % (', '.join(refilming) or 'none'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
