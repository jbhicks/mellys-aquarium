#!/usr/bin/env python3
"""eye_readability_selftest.py - positive and negative controls for eye_readability_probe.py.

Verifies the VERIFY-50 strict halo rule (bg_in_ring <= RING_BG_MAX = 0.00, APPROVALS row 59:
the WHOLE periocular halo on the fish; the retired VERIFY-44 bound 0.50 survives only as
RING_BG_LOOSE_REF to tell "this rule cannot measure the fish" from "this fish has no eye";
the loose bound never yields PASS - only NO_LEGAL_SPOT or FAIL) and the VERIFY-75 option B
pupil-contrast clearance on sunlit heads, without mutating any tracked file:
  1. Positive: live fleet gate passes (7 in-domain green + 6 sunlit pupil-cleared = 13
     PASS verdicts, 3 failing, 3 no-face, 1 law-gap, 6 out-of-range class, 1 registered
     no-legal-spot); the 6 still-strict-measurable human-cleared anchors + cleared anthias
     pass; green_chromis reports the registered NO_LEGAL_SPOT state; every chosen anchor
     obeys bg_in_ring <= RING_BG_MAX (0.00).
  2. Positive: L/R mirror symmetry across all in-domain gated species.
  3. Negative: synthetic fin-ray / silhouette-edge dark blob (>50% background in
     halo, higher raw contrast than real eyes) is rejected rather than hijacking
     the measurement; an edge-only cell with no interior eyes fails no-dark-disc.
  4. Negative (VERIFY-50): a partial-halo rim eye (0.20 <= bg_in_ring <= 0.50, the
     class the retired bound still measured) now prints NO_LEGAL_SPOT, not PASS -
     its near_legal values match the planted spot, and green_chromis matches its
     measured cleared anchor.
  5. Negative: genuine fused-eye faults are still convicted - the historic queen v3
     control fixtures _r/_l FAIL as ring edge with a one-segment fused eye row under
     the strict bound (their eye-row anchor is loose-only-legal), and the synthetic
     fused-forehead cell (interior anchor) stays class fused band.
  6. Negative: genuine erased-eye faults (mutated queen v4 AND synthetic eyeless
     head) are still convicted as no-dark-disc.
  7. Negative: genuine darkened-ring faults (mutated queen v4 AND synthetic
     dark-ring head) are still convicted as ring edge.
  8. Negative: sunlit domain teeth fire in BOTH directions (NEW OUT-OF-RANGE when
     SUNLIT_HEAD_MAX drops to 50.0; DOMAIN MOVE for all 6 rows when raised to 200.0).
  9. Negative: EYE_GATE_BASELINE honesty teeth fire for HEALED, NEW FAULT, DRIFT.
 10. VERIFY-50 (a): a planted loose-legal-only spot prints NO_LEGAL_SPOT, and the
     registered fleet species (green_chromis) reports NO_LEGAL_SPOT without ever
     entering the fleet fails list or a gate problem (unjudged, never a silent green
     - the registry teeth are control 12).
 11. VERIFY-50 (b): a planted spot illegal under BOTH bounds (its own measured
     bg_in_ring asserted above RING_BG_LOOSE_REF before scoring) prints FAIL with
     its real reason, never the rule-limit NO_LEGAL_SPOT.
 12. VERIFY-50 (c): EYE_NO_LEGAL_SPOT registry teeth fire BOTH ways: an
     unregistered species landing in NO_LEGAL_SPOT is a NEW NO-LEGAL-SPOT gate
     problem, and a registered species measured back to PASS is MEASURABLE AGAIN.
 13. Positive (VERIFY-75 B): every recorded out-of-range species clears by pupil
     contrast (class out-of-range, verdict PASS, clearance pupil-contrast); a
     synthetic pale-pupil sunlit head fails pale pupil and evaluate_gate names
     PUPIL FAIL.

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

        # ---- 1. Positive: live fleet gate + cleared anchors under strict floor --
        results, fleet_fails = _silent_fleet_measure(tmp_json)
        problems, actual, measured_oor, measured_nls, n_pass = erp.evaluate_gate(results)
        missing_pass = [s for s in CLEARED_SEVEN if s != 'green_chromis'
                        and results.get(s + '_r', {}).get('verdict') != 'PASS']
        anthias_v = results.get('anthias_r', {}).get('verdict')
        anthias_bg = results.get('anthias_r', {}).get('measure', {}).get('disc', {}).get('bg_in_ring')
        gc_rec = results.get('green_chromis_r', {})
        gc_nls = (gc_rec.get('verdict') == 'NO_LEGAL_SPOT'
                  and gc_rec.get('class') == 'no-legal-spot')
        max_bg = max(
            (r['measure']['disc']['bg_in_ring']
             for r in results.values()
             if isinstance(r.get('measure'), dict) and r['measure'].get('disc')),
            default=1.0,
        )
        ok_fleet = (
            len(problems) == 0
            and n_pass == 13                                 # 7 in-domain + 6 V-75 pupil-cleared
            and len(actual) == 3
            and len(measured_oor) == 6
            and list(measured_nls) == ['green_chromis']      # the one registered no-legal-spot
            and not missing_pass
            and gc_nls
            and anthias_v == 'PASS'
            and max_bg <= erp.RING_BG_MAX
        )
        record(
            'live_fleet_and_cleared_anchors',
            ok_fleet,
            'problems=%d pass=%d fail=%d oor=%d no_legal_spot=%d anthias=%s(bg=%.3f) '
            'max_bg=%.3f gc=%s missing_cleared=%s'
            % (len(problems), n_pass, len(actual), len(measured_oor), len(measured_nls),
               anthias_v, anthias_bg if anthias_bg is not None else -1.0,
               max_bg, gc_rec.get('verdict'), missing_pass),
        )

        # ---- 2. Positive: L/R mirror symmetry across all gated species -------
        asym = []
        n_gated = 0
        for stem_r, rec in sorted(results.items()):
            if rec['class'] != 'gated':
                continue
            n_gated += 1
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
               'checked=%d asymmetric=%s' % (n_gated, asym))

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

        # ---- 4. Negative (VERIFY-50): partial-halo rim eye now NO_LEGAL_SPOT ---
        # The 0.20..0.50-bg rim eye class the retired bound still measured must print
        # NO_LEGAL_SPOT with its near_legal numbers, never a PASS and never a FAIL.
        m_rim = erp.measure_cell(_make_synth_partial_halo_head())
        rim_nl = m_rim.get('near_legal') or {}
        gc_measure = results.get('green_chromis_r', {}).get('measure', {})
        gc_nl = gc_measure.get('near_legal') or {}
        ok_rim = (
            m_rim['verdict'] == 'NO_LEGAL_SPOT'
            and m_rim.get('disc') is None
            and 0.20 <= rim_nl.get('bg_in_ring', -1.0) <= erp.RING_BG_LOOSE_REF
            and rim_nl.get('arc', 0.0) >= erp.ARC_MIN
            and gc_measure.get('verdict') == 'NO_LEGAL_SPOT'
            and gc_nl.get('pos') == [166, 28]
            and abs(gc_nl.get('bg_in_ring', -1.0) - 0.364) < 0.01
        )
        record(
            'neg_partial_halo_rim_eye_no_legal_spot',
            ok_rim,
            'synth=%s(near_bg=%.3f,arc=%.3f) green_chromis=%s(near_pos=%s,near_bg=%.3f)'
            % (m_rim['verdict'], rim_nl.get('bg_in_ring', -1.0), rim_nl.get('arc', -1.0),
               gc_measure.get('verdict'), gc_nl.get('pos'),
               gc_nl.get('bg_in_ring', -1.0)),
        )

        # ---- 5. Negative: genuine fused-eye faults (queen v3 + synthetic) ----
        # VERIFY-50 re-anchor: under the strict bound the queen v3 fixture's eye-row
        # anchor (bg_in_ring > 0.00) is no longer legal, so the remaining strict-legal
        # disc convicts it as 'ring edge' instead of 'fused band'. Still a genuine FAIL,
        # and the eye row must still measure as the ONE fused cluster that is the defect
        # - that is the load this control carries. The synthetic fused cell keeps the
        # 'fused band' class (its band anchor is interior, legal under both bounds).
        q3_ok = True
        q3_details = []
        for side in ('r', 'l'):
            p = os.path.join(FIXTURES, 'eye_queen_v3_control_%s.png' % side)
            mq3 = erp.measure_cell(erp.load_cell(p))
            chk = erp._check_name(mq3)
            segs = (mq3.get('eye_row') or {}).get('n_segments')
            q3_details.append('%s=%s(%s,segs=%s)' % (side, mq3['verdict'], chk, segs))
            if mq3['verdict'] != 'FAIL' or not chk.startswith('ring edge') or segs != 1:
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
            probs_low, _, _, _, _ = erp.evaluate_gate(res_low, sunlit_max=50.0)
            n_new_oor = sum(1 for p in probs_low if p.startswith('NEW OUT-OF-RANGE'))

            erp.SUNLIT_HEAD_MAX = 200.0
            res_hi, _ = _silent_fleet_measure(os.path.join(td, 'hi.json'))
            probs_hi, _, _, _, _ = erp.evaluate_gate(res_hi, sunlit_max=200.0)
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
        p_heal, _, _, _, _ = erp.evaluate_gate(results, baseline=b_heal)
        b_new = {k: v for k, v in erp.EYE_GATE_BASELINE.items() if k != 'garibaldi_damselfish'}
        p_new, _, _, _, _ = erp.evaluate_gate(results, baseline=b_new)
        b_drift = dict(erp.EYE_GATE_BASELINE, stripebelly_puffer='ring edge')
        p_drift, _, _, _, _ = erp.evaluate_gate(results, baseline=b_drift)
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

        # ---- 10. VERIFY-50 (a): loose-legal-only spot -> NO_LEGAL_SPOT, not fail --
        # The planted partial-halo blob (bg_in_ring 0.20..0.50: full-law pass under the
        # retired bound, illegal under the shipped strict one) must print NO_LEGAL_SPOT,
        # never FAIL; and the registered fleet species living in that state
        # (green_chromis) must stay OUT of the fleet fails list and out of the gate
        # problems - an unjudged fish is a registry row, not a red.
        m_plant_a = erp.measure_cell(_make_synth_partial_halo_head())
        gc_fails = [s for _, s in fleet_fails if s.startswith('green_chromis')]
        ok_nolegal_notfail = (
            m_plant_a['verdict'] == 'NO_LEGAL_SPOT'
            and not gc_fails
            and results.get('green_chromis_r', {}).get('class') == 'no-legal-spot'
            and results.get('green_chromis_r', {}).get('verdict') == 'NO_LEGAL_SPOT'
            and len(problems) == 0
        )
        record(
            'pos_nolegalspot_not_a_fleet_fail',
            ok_nolegal_notfail,
            'planted=%s green_chromis: fails_list=%s class=%s gate_problems=%d'
            % (m_plant_a['verdict'], gc_fails or 'none',
               results.get('green_chromis_r', {}).get('class'), len(problems)),
        )

        # ---- 11. VERIFY-50 (b): illegal under BOTH bounds -> real FAIL ----------
        # Planted blob whose halo is more than half open water even against the RETIRED
        # bound: the pre-score attestation below (measured bg_in_ring of the planted
        # disc-fill-passing tip > RING_BG_LOOSE_REF) proves "no candidate under either
        # bound" BEFORE the probe runs, so a FAIL here is the art defect, not the
        # rule's limit. (The brief's "ring_fill > RING_BG_LOOSE_REF" is this same claim
        # in fill form: ring_fill < 1 - 0.50.)
        cell_b = _make_synth_head(with_eyes=False, edge_fin_ray=True)
        big_b = np.repeat(np.repeat(cell_b[..., 3] > erp.ALPHA, erp.UP, axis=0),
                          erp.UP, axis=1)
        n_d_b, _ = erp.boxsums(big_b, big_b.astype(float), 5)
        tip_b = np.zeros(big_b.shape, bool)
        tip_b[21 * erp.UP:23 * erp.UP, 10 * erp.UP:11 * erp.UP] = True
        rf_b = erp.ring_fill_map(big_b, 5)
        tip_ok_b = tip_b & (n_d_b / float((2 * 5 + 1) ** 2) >= erp.DISC_FILL_MIN)
        planted_bg_b = float((1.0 - rf_b)[tip_ok_b].max()) if tip_ok_b.any() else 0.0
        m_b = erp.measure_cell(cell_b)
        ok_both_illegal = (
            planted_bg_b > erp.RING_BG_LOOSE_REF
            and m_b['verdict'] == 'FAIL'
            and m_b.get('disc') is None
            and erp._check_name(m_b) == 'no-dark-disc'
        )
        record(
            'neg_illegal_under_both_bounds_fails',
            ok_both_illegal,
            'planted_spot: disc_fill_ok=%d bg=%.3f>%.2f -> verdict=%s(%s)'
            % (int(tip_ok_b.any()), planted_bg_b, erp.RING_BG_LOOSE_REF,
               m_b['verdict'], erp._check_name(m_b)),
        )

        # ---- 12. VERIFY-50 (c): EYE_NO_LEGAL_SPOT registry teeth, both ways -----
        # Unregistered NO_LEGAL_SPOT = instrument error (NEW NO-LEGAL-SPOT), never a
        # silent green; a registered species measured back to PASS = MEASURABLE AGAIN.
        p_unreg, _, _, _, _ = erp.evaluate_gate(results, nls=set())
        fake_results = {k: v for k, v in results.items() if k != 'green_chromis_r'}
        fake_results['green_chromis_r'] = {'class': 'gated', 'head_on_cell': 4,
                                           'verdict': 'PASS',
                                           'measure': {'verdict': 'PASS', 'disc': {}}}
        p_again, _, _, _, _ = erp.evaluate_gate(fake_results)
        ok_nls_teeth = (
            any(p.startswith('NEW NO-LEGAL-SPOT green_chromis') for p in p_unreg)
            and any(p.startswith('MEASURABLE AGAIN green_chromis') for p in p_again)
        )
        record(
            'neg_nolegalspot_registry_teeth',
            ok_nls_teeth,
            'unregistered run: %d problem(s); measurable-again run: %d problem(s)'
            % (len(p_unreg), len(p_again)),
        )

        # ---- 13. VERIFY-75 B: sunlit heads clear by pupil contrast; pale pupil fails --
        oor_rows = []
        oor_ok = True
        for stem in sorted(erp.EYE_OUT_OF_RANGE):
            rec = results.get(stem + '_r', {})
            m = rec.get('measure') or {}
            row_ok = (
                rec.get('class') == 'out-of-range'
                and rec.get('verdict') == 'PASS'
                and m.get('law_domain') == 'out-of-range'
                and m.get('clearance') == 'pupil-contrast'
                and m.get('pupil_contrast') is not None
                and float(m.get('pupil_contrast')) <= erp.PUPIL_PASS_RATIO_MAX
            )
            oor_rows.append('%s=%s(pc=%s)' % (
                stem, rec.get('verdict'), m.get('pupil_contrast')))
            if not row_ok:
                oor_ok = False
        # Synthetic pale-pupil sunlit head: disc dark enough to be found
        # (disc/head <= CORE_HEAD_MAX 0.75) but paler than PUPIL_PASS_RATIO_MAX
        # 0.63, and no bright annulus — must FAIL pale pupil, and evaluate_gate
        # must name PUPIL FAIL.
        pale = np.zeros((80, 80, 4), dtype=np.uint8)
        yy, xx = np.mgrid[:80, :80]
        head = ((xx - 40) / 22.0) ** 2 + ((yy - 40) / 28.0) ** 2 <= 1.0
        pale[head] = [210, 210, 210, 255]          # sunlit head (~210 luma)
        for ex in (30, 50):
            d2 = (xx - ex) ** 2 + (yy - 31) ** 2
            pupil = head & (d2 <= 2.5 ** 2)
            pale[pupil] = [140, 140, 140, 255]     # ~0.67x head: found, not cleared
        m_pale = erp.measure_cell(pale)
        merged = {k: v for k, v in results.items()}
        merged['ghost_sunlit_r'] = {
            'class': 'out-of-range',
            'head_on_cell': 4,
            'verdict': m_pale.get('verdict'),
            'measure': m_pale,
        }
        p_pale, _, _, _, _ = erp.evaluate_gate(
            merged,
            oor=dict(erp.EYE_OUT_OF_RANGE,
                     ghost_sunlit=m_pale.get('head_mean_luma', 210.0)))
        ok_pale = (
            m_pale.get('law_domain') == 'out-of-range'
            and m_pale.get('clearance') == 'pupil-contrast'
            and m_pale.get('verdict') == 'FAIL'
            and erp._check_name(m_pale).startswith('pale pupil')
            and any(p.startswith('PUPIL FAIL ghost_sunlit') for p in p_pale)
        )
        ok_v75 = oor_ok and ok_pale
        record(
            'pos_v75_pupil_contrast_clearance',
            ok_v75,
            'oor=[%s] pale_synth=%s(%s) pupil_fail_problems=%d'
            % (', '.join(oor_rows), m_pale.get('verdict'), erp._check_name(m_pale),
               sum(1 for p in p_pale if p.startswith('PUPIL FAIL'))),
        )

    n_ok = sum(1 for _, ok, _ in checks if ok)
    n_fail = len(checks) - n_ok
    print('EYE-SELFTEST %s (%d/%d controls passed)'
          % ('PASS' if n_fail == 0 else 'FAIL', n_ok, len(checks)))
    return 0 if n_fail == 0 else 1


if __name__ == '__main__':
    sys.exit(run_selftest())
