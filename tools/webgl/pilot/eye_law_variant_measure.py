#!/usr/bin/env python3
"""eye_law_variant_measure.py - FISH-ART-10 E2g measurement (READ-ONLY, no
law change, report-only, always exit 0).

The open law question (story fish-anatomy-and-art.md, "law question from
YT2/E2g"): `ring_thr = min(max(1.35x head, 2.5x disc), cap, 215)` - the
2.5*disc term is UNREACHABLE at cell scale when the disc is 2-3 native px
(yellow_tang needs 211 on a 151-luma head; art bolded 133->161 in vain; art
lane CLOSED two-strike). Story candidates: "scale the disc term with a
resolution floor, or use ring-vs-head only when disc < 4 px native. Measure
fleet-wide before any change." - this script is that measurement.

For every gated species' adjudicated head-on cell it recomputes the FULL L1
law (identical disc search, radii, containment, selection, and arc geometry -
a faithful copy of measure_cell's L1 block with ONLY the thr formula swapped)
under four ring_thr variants:
  current   min(max(1.35H, 2.5D), cap, 215)     = shipped E2g law (control)
  head_only min(1.35H, cap, 215)                = disc term dropped entirely
  floor4px  head_only when the graded disc < 4 native px, else current
  floor3px  same with a 3 native px floor (sensitivity)
Disc radius r is in 6x space (UP); native px = r/UP. Emits one EYE-VAR line
per species (thr/arc/verdict under each variant), one EYE-VAR-DIFF per variant
(verdict flips vs current), and writes pilot/eye_law_variants.json. L2 (the
two-segment eye-row law) never reads thr and is intentionally not re-run.
"""
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("erp", os.path.join(HERE, "eye_readability_probe.py"))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)


def thr_current(Hm, D, cap, r):
    return min(max(P.RING_HEAD_MIN * Hm, P.RING_DISC_MIN * D), cap, P.RING_THR_CEIL)


def thr_head_only(Hm, D, cap, r):
    return min(P.RING_HEAD_MIN * Hm, cap, P.RING_THR_CEIL)


def make_floor(lim_native):
    def f(Hm, D, cap, r):
        if r / float(P.UP) < lim_native:
            return thr_head_only(Hm, D, cap, r)
        return thr_current(Hm, D, cap, r)
    return f


VARIANTS = (('current', thr_current), ('head_only', thr_head_only),
            ('floor4px', make_floor(4)), ('floor3px', make_floor(3)))


def measure_l1(arr, thr_fn):
    """Faithful copy of eye_readability_probe.measure_cell's L1 block with the
    thr formula injected; returns the winning disc rec + selection stats."""
    h, w = arr.shape[:2]
    big = np.asarray(P.Image.fromarray(arr).resize((w * P.UP, h * P.UP), P.Image.NEAREST))
    M = big[..., 3] > P.ALPHA
    L = P.lum(big)
    ys, xs = np.where(M)
    if len(xs) == 0:
        return None
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    Hm = float(L[M].mean())
    cw, ch = x1 - x0 + 1, y1 - y0 + 1
    ring_cap = Hm + P.RING_CEIL_K * (255.0 - Hm)
    best = None
    for rf in P.EYE_R_FRACS:
        r = max(3, int(round(rf * cw)))
        core, ring, _ = P.disc_score(L, M, r)
        score = ring - core
        n_disc, _ = P.boxsums(M, L, r)
        fill = n_disc / float((2 * r + 1) ** 2)
        band = np.zeros(L.shape, bool)
        band[int(y0 + P.EYE_BAND[0] * ch):int(y0 + P.EYE_BAND[1] * ch), :] = True
        cand = (band & np.isfinite(score) & (core <= P.CORE_HEAD_MAX * Hm)
                & (fill >= P.DISC_FILL_MIN))
        if not cand.any():
            continue
        cy, cx = np.unravel_index(np.nanargmax(np.where(cand, score, -np.inf)), L.shape)
        c, rg = float(core[cy, cx]), float(ring[cy, cx])
        thr = thr_fn(Hm, c, min(ring_cap, P.RING_THR_CEIL), r)
        rec = {'r': int(r), 'disc_luma': round(c, 1), 'ring_luma': round(rg, 1),
               'ring_thr': round(thr, 1),
               'disc_native_px': round(r / float(P.UP), 1),
               'arc': round(P.arc_fraction(L, M, cy, cx, r, thr), 3)}
        rec['l1'] = bool(rec['arc'] >= P.ARC_MIN)
        if best is None:
            better = True
        elif rec['l1'] and not best['l1']:
            better = True                            # any pass beats any fail
        elif rec['l1'] == best['l1'] and rec['l1']:
            better = r < best['r']                   # pass vs pass: smaller wins
        elif rec['l1'] == best['l1'] and not rec['l1']:
            better = score[cy, cx] > score[best['cy'], best['cx']]
        else:
            better = False                           # best passes, rec fails
        if better:
            rec['cy'], rec['cx'] = int(cy), int(cx)
            best = rec
    if best is None:
        return {'head_mean_luma': round(Hm, 1), 'no_disc': True, 'l1': False}
    return {'head_mean_luma': round(Hm, 1), 'no_disc': False, **best}


def main():
    snap_path = os.path.join(HERE, 'eye_readability_gate.json')
    if not os.path.exists(snap_path):
        print('EYE-VAR ERROR: run eye_readability_probe.py --gate first '
              '(need the fleet snapshot + classes)')
        sys.exit(0)
    snap = json.load(open(snap_path))
    gated = sorted(b[:-2] if b.endswith('_r') else b
                   for b, r in snap['species'].items() if r['class'] == 'gated')
    out = {}
    control_ok = True
    print('EYE-VAR gated species: %d (NO-FACE/law-gap classes excluded; the '
          'disc term only ever binds a MEASURED disc)' % len(gated))
    for stem in gated:
        cell = snap['species'][stem + '_r']['head_on_cell']
        arr = P.split_cells(os.path.join(P.FISH, 'turn2_%s_r.png' % stem))[cell]
        rows = {name: measure_l1(arr, fn) for name, fn in VARIANTS}
        out[stem] = rows
        cur = rows['current']
        sm = (snap['species'][stem + '_r'].get('measure') or {}).get('disc')
        if sm and (bool(cur.get('l1')) != bool(sm.get('l1'))
                   or cur.get('r') != sm.get('r')
                   or abs(cur.get('arc', -9) - sm.get('arc', 9)) > 1e-6):
            print('EYE-VAR CONTROL MISMATCH %s: variant-copy %s vs gate %s'
                  % (stem, {k: cur.get(k) for k in ('r', 'arc', 'l1')},
                     {k: sm.get(k) for k in ('r', 'arc', 'l1')}))
            control_ok = False
        line = 'EYE-VAR %-22s Hm=%5.1f' % (stem, cur['head_mean_luma'])
        for name, _ in VARIANTS:
            m = rows[name]
            if m['no_disc']:
                line += ' | %s no-disc' % name[:5]
                continue
            line += ' | %s r=%d(%spx) thr=%.0f arc=%.2f %s' % (
                name[:5], m['r'], m['disc_native_px'], m['ring_thr'], m['arc'],
                'P' if m['l1'] else 'F')
        print(line)
    print('EYE-VAR CONTROL: %s' % ('variant-copy `current` reproduces the shipped gate exactly'
                                   if control_ok else 'MISMATCH — do not trust the variants'))
    diffs = {}
    for name, _ in VARIANTS:
        if name == 'current':
            continue
        flips = [s for s, rows in out.items()
                 if not rows['current']['no_disc'] and not rows[name]['no_disc']
                 and rows['current']['l1'] != rows[name]['l1']]
        no_disc_changes = [s for s, rows in out.items()
                           if rows['current']['no_disc'] != rows[name]['no_disc']]
        diffs[name] = flips
        print('EYE-VAR-DIFF %-9s %d flip(s): %s (disc-presence changes: %s)'
              % (name, len(flips), flips or 'none', no_disc_changes or 'none'))
    jp = os.path.join(HERE, 'eye_law_variants.json')
    slim = {s: {v: {k: val for k, val in m.items() if k not in ('cy', 'cx')}
                for v, m in rows.items()} for s, rows in out.items()}
    with open(jp, 'w') as fh:
        json.dump({'source_snapshot': snap['generated'], 'variants': slim}, fh, indent=1)
    print('EYE-VAR wrote %s' % os.path.relpath(jp, HERE))
    sys.exit(0)


if __name__ == '__main__':
    main()
