#!/usr/bin/env python3
"""eye_readability_selftest.py - positive and negative controls for eye_readability_probe.py.

Verifies the VERIFY-44 checker-aim fix (halo legality bg_in_ring <= RING_BG_MAX = 0.50
+ halo-weighted full-law legal-anchor selection) without mutating any tracked file:
  1. Positive: live fleet gate passes (8 green, 3 failing, 3 no-face, 1 law-gap,
     6 out-of-range); all 7 pre-V-44 human-cleared PASS anchors + cleared anthias
     pass with zero regressions; every chosen anchor obeys bg_in_ring <= 0.50.
  2. Positive: L/R mirror symmetry across all 11 in-domain gated species.
  3. Negative: synthetic fin-ray / silhouette-edge dark blob (>50% background in
     halo, higher raw contrast than real eyes) is rejected rather than hijacking
     the measurement; an edge-only cell with no interior eyes fails no-dark-disc.
  4. Positive: synthetic partial-halo eye near the head rim (0.20 <= bg_in_ring
     <= 0.50, matching the 2 cleared partial-halo PASSes) still passes.
  5. Negative: genuine fused-eye faults (historic queen v3 control fixtures _r/_l
     AND synthetic fused-forehead cell) are still convicted as fused band.
  6. Negative: genuine erased-eye faults (mutated queen v4 AND synthetic eyeless
     head) are still convicted as no-dark-disc.
  7. Negative: genuine darkened-ring faults (mutated queen v4 AND synthetic
     dark-ring head) are still convicted as ring edge.
  8. Negative: sunlit domain teeth fire in BOTH directions (NEW OUT-OF-RANGE when
     SUNLIT_HEAD_MAX drops to 50.0; DOMAIN MOVE for all 6 rows when raised to 200.0).
  9. Negative: EYE_GATE_BASELINE honesty teeth fire for HEALED, NEW FAULT, DRIFT.

Usage:
  /home/josh/.venvs/aquarium/bin/python tools/webgl/pilot/eye_readability_selftest.py
  /home/josh/.venvs/aquarium/bin/python tools/webgl/pilot/eye_readability_probe.py --selftest
"""
import contextlib
import importlib.util
import io
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(HERE, 'fixtures')

_spec = importlib.util.spec_from_file_location(
    'eye_readability_probe', os.path.join(HERE, 'eye_readability_probe.py'))
erp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(erp)

CLEARED_SEVEN = (
    'achilles_tang',
    'flame_angel',
    'green_chromis',
    'pacific_blue_tang',
    'queen_angelfish',
    'raccoon_butterfly',
    'saddle_wrasse',
)


def _make_synth_head(with_eyes=True, fused=False, bright_ring=True,
                     edge_fin_ray=False):
    """Build a controlled 80x80 native-px RGBA head-on fish cell."""
    arr = np.zeros((80, 80, 4), dtype=np.uint8)
    yy, xx = np.mgrid[:80, :80]
    head = ((xx - 40) / 22.0) ** 2 + ((yy - 40) / 28.0) ** 2 <= 1.0
    arr[head] = [90, 90, 90, 255]
    gap = head & (np.abs(xx - 40) <= 4) & (yy >= 24) & (yy <= 38)
    arr[gap] = [130, 130, 130, 255]
    if with_eyes:
        for ex in (30, 50):
            d2 = (xx - ex) ** 2 + (yy - 31) ** 2
            if bright_ring:
                ring = head & (d2 > 2.5 ** 2) & (d2 <= 5.5 ** 2)
                arr[ring] = [175, 175, 175, 255]
            pupil = head & (d2 <= 2.5 ** 2)
            arr[pupil] = [25, 25, 25, 255]
    if fused:
        band_f = head & (yy >= 28) & (yy <= 34) & (xx >= 26) & (xx <= 54)
        arr[band_f] = [25, 25, 25, 255]
    if edge_fin_ray:
        # Thin 2-native-px-tall projecting fin ray sticking out to the left at
        # y=21..22, x=10..21 with a 1-native-px dark tip (x==10, luma 5) next
        # to a bright ray (luma 250): satisfies disc_fill >= 0.85 at r=5 while
        # >50% of its circular periocular halo lies on background.
        ray = (yy >= 21) & (yy <= 22) & (xx >= 10) & (xx <= 21)
        arr[ray] = [250, 250, 250, 255]
        tip = (yy >= 21) & (yy <= 22) & (xx == 10)
        arr[tip] = [5, 5, 5, 255]
    return arr


def _make_synth_partial_halo_head():
    """Head-on cell whose eyes sit 1 native px from the upper silhouette rim
    so ~1/3 (bg_in_ring ~ 0.33) of the periocular halo lies off-fish, matching
    the 2 human-cleared partial-halo PASS anchors."""
    arr = np.zeros((80, 80, 4), dtype=np.uint8)
    yy, xx = np.mgrid[:80, :80]
    head = (xx >= 24) & (xx <= 56) & (yy >= 14) & (yy <= 66)
    arr[head] = [90, 90, 90, 255]
    gap = head & (np.abs(xx - 40) <= 5) & (yy >= 18) & (yy <= 24)
    arr[gap] = [130, 130, 130, 255]
    notch = (yy >= 14) & (yy <= 18) & (((xx >= 28) & (xx <= 34)) | ((xx >= 46) & (xx <= 52)))
    arr[notch] = 0
    ring_box = head & (((xx >= 27) & (xx <= 35)) | ((xx >= 45) & (xx <= 53))) & (yy >= 19) & (yy <= 22)
    arr[ring_box] = [180, 180, 180, 255]
    pupils = head & (((xx >= 29) & (xx <= 33)) | ((xx >= 47) & (xx <= 51))) & (yy == 19)
    arr[pupils] = [25, 25, 25, 255]
    return arr


def _silent_fleet_measure(tmp_json):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        return erp._fleet_measure(tmp_json)


def run_selftest():
    checks = []

    def record(name, ok, detail):
        checks.append((name, bool(ok), detail))
        status = 'PASS' if ok else 'FAIL'
        print('EYE-SELFTEST %-4s %-34s %s' % (status, name, detail))

    with tempfile.TemporaryDirectory() as td:
        tmp_json = os.path.join(td, 'fleet.json')

        # ---- 1. Positive: live fleet gate + all 7 human-cleared PASS anchors -
        results, _fails = _silent_fleet_measure(tmp_json)
        problems, actual, measured_oor, n_pass = erp.evaluate_gate(results)
        missing_pass = [s for s in CLEARED_SEVEN
                        if results.get(s + '_r', {}).get('verdict') != 'PASS']
        anthias_v = results.get('anthias_r', {}).get('verdict')
        anthias_bg = results.get('anthias_r', {}).get('measure', {}).get('disc', {}).get('bg_in_ring')
        max_bg = max(
            (r['measure']['disc']['bg_in_ring']
             for r in results.values()
             if isinstance(r.get('measure'), dict) and r['measure'].get('disc')),
            default=1.0,
        )
        ok_fleet = (
            len(problems) == 0
            and n_pass == 8
            and len(actual) == 3
            and len(measured_oor) == 6
            and not missing_pass
            and anthias_v == 'PASS'
            and max_bg <= erp.RING_BG_MAX
        )
        record(
            'live_fleet_and_cleared_7',
            ok_fleet,
            'problems=%d pass=%d fail=%d oor=%d anthias=%s(bg=%.3f) max_bg=%.3f missing_cleared=%s'
            % (len(problems), n_pass, len(actual), len(measured_oor),
               anthias_v, anthias_bg if anthias_bg is not None else -1.0,
               max_bg, missing_pass),
        )

        # ---- 2. Positive: L/R mirror symmetry across all gated species -------
        asym = []
        for stem_r, rec in sorted(results.items()):
            if rec['class'] != 'gated':
                continue
            stem = stem_r[:-2]
            cell_idx = rec['head_on_cell']
            mr = rec['measure']
            pl = os.path.join(erp.FISH, 'turn2_%s_l.png' % stem)
            ml = erp.measure_cell(erp.split_cells(pl)[cell_idx])
            if (mr['verdict'] != ml['verdict']
                    or erp._check_name(mr) != erp._check_name(ml)
                    or mr['disc']['r'] != ml['disc']['r']
                    or abs(mr['disc']['arc'] - ml['disc']['arc']) > 0.002):
                asym.append(stem)
        record('lr_mirror_symmetry', len(asym) == 0,
               'checked=11 asymmetric=%s' % asym)

        # ---- 3a. Negative: synthetic fin-ray hijack rejected -----------------
        cell_hijack = _make_synth_head(edge_fin_ray=True)
        # Prove the planted fin-ray tip genuinely passes old disc_fill >= 0.85
        # while violating halo legality (bg_in_ring > 0.50) at r=5:
        big_m = np.repeat(np.repeat(cell_hijack[..., 3] > erp.ALPHA, erp.UP, axis=0),
                          erp.UP, axis=1)
        n_d, _ = erp.boxsums(big_m, big_m.astype(float), 5)
        tip_mask = np.zeros(big_m.shape, bool)
        tip_mask[21 * erp.UP:23 * erp.UP, 10 * erp.UP:11 * erp.UP] = True
        rf_map = erp.ring_fill_map(big_m, 5)
        illegal_tip = tip_mask & (n_d / float((2 * 5 + 1) ** 2) >= erp.DISC_FILL_MIN) & ((1.0 - rf_map) > erp.RING_BG_MAX)
        ray_bg = float((1.0 - rf_map)[illegal_tip].max()) if illegal_tip.any() else 0.0
        m_hijack = erp.measure_cell(cell_hijack)
        ok_hijack = (
            illegal_tip.any()
            and ray_bg > erp.RING_BG_MAX
            and m_hijack['verdict'] == 'PASS'
            and m_hijack['disc']['pos'][0] > 25 * erp.UP
            and m_hijack['disc']['bg_in_ring'] <= erp.RING_BG_MAX
        )
        record(
            'neg_fin_ray_hijack_rejected',
            ok_hijack,
            'planted_ray_px=%d(max_bg=%.3f>%.2f) verdict=%s chosen_pos=%s chosen_bg=%.3f'
            % (int(illegal_tip.sum()), ray_bg, erp.RING_BG_MAX, m_hijack['verdict'],
               m_hijack['disc']['pos'], m_hijack['disc']['bg_in_ring']),
        )

        # ---- 3b. Negative: edge-only dark blob with no interior eyes ---------
        m_edge_only = erp.measure_cell(_make_synth_head(with_eyes=False, edge_fin_ray=True))
        ok_edge_only = (
            m_edge_only['verdict'] == 'FAIL'
            and erp._check_name(m_edge_only) == 'no-dark-disc'
        )
        record(
            'neg_edge_only_blob_fails',
            ok_edge_only,
            'verdict=%s check=%s' % (m_edge_only['verdict'], erp._check_name(m_edge_only)),
        )

        # ---- 4. Positive: partial-halo eye within legality bound -------------
        m_rim = erp.measure_cell(_make_synth_partial_halo_head())
        rim_bg = m_rim['disc']['bg_in_ring'] if m_rim.get('disc') else -1.0
        gc_rec = results.get('green_chromis_r', {})
        gc_bg = gc_rec.get('measure', {}).get('disc', {}).get('bg_in_ring', -1.0)
        ok_rim = (
            m_rim['verdict'] == 'PASS'
            and 0.20 <= rim_bg <= erp.RING_BG_MAX
            and gc_rec.get('verdict') == 'PASS'
            and 0.20 <= gc_bg <= erp.RING_BG_MAX
        )
        record(
            'pos_partial_halo_rim_eye',
            ok_rim,
            'synth=%s(bg=%.3f,arc=%.3f,segs=%d) green_chromis=%s(bg=%.3f)'
            % (m_rim['verdict'], rim_bg,
               m_rim['disc']['arc'] if m_rim.get('disc') else -1.0,
               m_rim.get('eye_row', {}).get('n_segments', -1),
               gc_rec.get('verdict'), gc_bg),
        )

        # ---- 5. Negative: genuine fused-eye faults (queen v3 + synthetic) ----
        q3_ok = True
        q3_details = []
        for side in ('r', 'l'):
            p = os.path.join(FIXTURES, 'eye_queen_v3_control_%s.png' % side)
            mq3 = erp.measure_cell(erp.load_cell(p))
            chk = erp._check_name(mq3)
            q3_details.append('%s=%s(%s)' % (side, mq3['verdict'], chk))
            if mq3['verdict'] != 'FAIL' or not chk.startswith('fused band'):
                q3_ok = False
        m_sfused = erp.measure_cell(_make_synth_head(fused=True))
        sf_chk = erp._check_name(m_sfused)
        ok_fused = q3_ok and m_sfused['verdict'] == 'FAIL' and sf_chk.startswith('fused band')
        record(
            'neg_fused_eye_convicted',
            ok_fused,
            'queen_v3=[%s] synth=%s(%s)' % (', '.join(q3_details), m_sfused['verdict'], sf_chk),
        )

        # ---- 6. Negative: genuine erased-eye faults (queen v4 + synthetic) ---
        qcell = erp.split_cells(os.path.join(erp.FISH, 'turn2_queen_angelfish_r.png'))[4].copy()
        q_erased = qcell.copy()
        mq = q_erased[..., 3] > erp.ALPHA
        for ch in range(3):
            q_erased[..., ch] = np.where(mq, np.maximum(q_erased[..., ch], 95), 0)
        m_qe = erp.measure_cell(q_erased)
        m_se = erp.measure_cell(_make_synth_head(with_eyes=False))
        ok_erased = (
            m_qe['verdict'] == 'FAIL' and erp._check_name(m_qe) == 'no-dark-disc'
            and m_se['verdict'] == 'FAIL' and erp._check_name(m_se) == 'no-dark-disc'
        )
        record(
            'neg_erased_eye_convicted',
            ok_erased,
            'queen_v4_erased=%s(%s) synth_erased=%s(%s)'
            % (m_qe['verdict'], erp._check_name(m_qe),
               m_se['verdict'], erp._check_name(m_se)),
        )

        # ---- 7. Negative: genuine darkened-ring faults (queen v4 + synth) ----
        q_dark = qcell.copy()
        for ch in range(3):
            q_dark[..., ch] = np.minimum(q_dark[..., ch], 110)
        m_qd = erp.measure_cell(q_dark)
        m_sd = erp.measure_cell(_make_synth_head(bright_ring=False))
        ok_dark = (
            m_qd['verdict'] == 'FAIL' and erp._check_name(m_qd) == 'ring edge'
            and m_sd['verdict'] == 'FAIL' and erp._check_name(m_sd) == 'ring edge'
        )
        record(
            'neg_darkened_ring_convicted',
            ok_dark,
            'queen_v4_darkring=%s(%s) synth_darkring=%s(%s)'
            % (m_qd['verdict'], erp._check_name(m_qd),
               m_sd['verdict'], erp._check_name(m_sd)),
        )

        # ---- 8. Negative: sunlit domain teeth both ways ----------------------
        orig_sunlit = erp.SUNLIT_HEAD_MAX
        try:
            erp.SUNLIT_HEAD_MAX = 50.0
            res_low, _ = _silent_fleet_measure(os.path.join(td, 'low.json'))
            probs_low, _, _, _ = erp.evaluate_gate(res_low, sunlit_max=50.0)
            n_new_oor = sum(1 for p in probs_low if p.startswith('NEW OUT-OF-RANGE'))

            erp.SUNLIT_HEAD_MAX = 200.0
            res_hi, _ = _silent_fleet_measure(os.path.join(td, 'hi.json'))
            probs_hi, _, _, _ = erp.evaluate_gate(res_hi, sunlit_max=200.0)
            n_dom_move = sum(1 for p in probs_hi if p.startswith('DOMAIN MOVE'))
        finally:
            erp.SUNLIT_HEAD_MAX = orig_sunlit
        ok_teeth = n_new_oor >= 10 and n_dom_move == len(erp.EYE_OUT_OF_RANGE)
        record(
            'neg_sunlit_domain_teeth',
            ok_teeth,
            'domain=50 -> %d NEW OUT-OF-RANGE; domain=200 -> %d DOMAIN MOVE (expect %d)'
            % (n_new_oor, n_dom_move, len(erp.EYE_OUT_OF_RANGE)),
        )

        # ---- 9. Negative: EYE_GATE_BASELINE honesty teeth --------------------
        b_heal = dict(erp.EYE_GATE_BASELINE, anthias='fused band')
        p_heal, _, _, _ = erp.evaluate_gate(results, baseline=b_heal)
        b_new = {k: v for k, v in erp.EYE_GATE_BASELINE.items() if k != 'garibaldi_damselfish'}
        p_new, _, _, _ = erp.evaluate_gate(results, baseline=b_new)
        b_drift = dict(erp.EYE_GATE_BASELINE, stripebelly_puffer='ring edge')
        p_drift, _, _, _ = erp.evaluate_gate(results, baseline=b_drift)
        ok_base = (
            any(p.startswith('HEALED anthias') for p in p_heal)
            and any(p.startswith('NEW FAULT garibaldi_damselfish') for p in p_new)
            and any(p.startswith('DRIFT stripebelly_puffer') for p in p_drift)
        )
        record(
            'neg_baseline_honesty_teeth',
            ok_base,
            'healed=%d new_fault=%d drift=%d' % (len(p_heal), len(p_new), len(p_drift)),
        )

    n_ok = sum(1 for _, ok, _ in checks if ok)
    n_fail = len(checks) - n_ok
    print('EYE-SELFTEST %s (%d/%d controls passed)'
          % ('PASS' if n_fail == 0 else 'FAIL', n_ok, len(checks)))
    return 0 if n_fail == 0 else 1


if __name__ == '__main__':
    sys.exit(run_selftest())
