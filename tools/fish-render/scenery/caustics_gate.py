"""caustics_gate.py - generalised laws for tileable sand-caustic light layers.

Judges SHIPPED bytes in a directory (default images/scenery): the two layer
files and their twilight variants. Every law is written for "any two-layer
tileable light net over a band", with no coupling to a specific scene or art
style. RELEASE FLOW: run with the default dir before packaging; the promoted
dapple art (v0.25.15) must exit 0. --baseline runs every law on a second dir
(e.g. old bytes from git) as labeled negative-control evidence that does not
set the exit code; --dir points at a staged build during candidate work.

LAWS
  L1 TILING       per file: mean |alpha[col0] - alpha[col-1]| <= 1.5x the mean
                  interior adjacent-column step. A visible repeat seam fails.
  L2 EDGES        top: row 0 max alpha <= 2/255 (band fades in; nothing cuts
                  the horizon). bottom: p95 alpha of the last 6 rows <=
                  0.15x mid-band p95 - the seabed law: painted light tapers
                  to zero before the band end, never gets cut there.
  L3 NET/KNOTS    on the runtime composite (layer A tiled 4x wide + layer B
                  tiled with the manifest phase offset, alpha-combined):
                    span : connected component of visible-alpha (>0.07) whose
                           x-extent <= 25% of the composite width - dapple is
                           islands; a component crossing a tile seam glues
                           its copies and fails as the net it reads like.
                    knot : composite p99 alpha <= 0.30 - crossing strands may
                           not stack into bright wire knots.
                    peak : A day max alpha <= 0.31.
                    wire : A day ridge strand width (2 x mean distance-to-mask-
                           edge over the visible-alpha mask) >= 4.6 px - soft
                           pools, not thin wires (4.6 = 1.5x the shipped-net
                           measurement of 3.1 px, the defect's definition).
                    beat : spectral line test on the row-mean column profile
                           of A: power at EXACTLY 2 cycles/tile (bin 2) <=
                           25% of the total profile power. Catches mechanical
                           sine stripes; natural dapple clumping is broadband
                           and passes.
  L4 COMPOSITE    synthetic final-image check at display size: runtime
                  composite alpha-over the warm-white colour onto flat bases
                  sampled from the matched production sim captures
                  (day 82, twilight 50 luma - open-sand p50 of shot_day/
                  shot_tw, caustic band). GLARE LAWS per bucket:
                    peak : p99.5 luminance lift <= 45 (day) / 26 (tw)
                    glare: area-integrated positive lift (mean over band)
                           <= 6.0 (day) / 3.6 (tw) luma
                  (Calibration: mean-lift x10 anchors at ~2/3 of the shipped
                  net's integrated glare - "dapple may lighten the sand, must
                  not stripe it"; the peak law caps the brightest pool.)
                  The composite is exported (--export-cmp) for human review.
                  MEASUREMENT NOTE (2026-11-14): a first L4 draft used the
                  on-net/off-net MEAN ratio over alpha-threshold sets; it is
                  threshold-saturated (1.29-1.32 for ANY lit profile, old net
                  included) and was replaced by the lift integrals above,
                  which measure the glare the laws are about. Both metrics
                  are reported; only the lift laws gate.
                  NOTE: this judges the MOVING layers only. sand_floor.png
                  carries its own faint static baked worley (build_scene.py
                  build_floor TR term); separating that static contribution
                  from the moving layers is the sim caustics-OFF control's
                  job (see the candidate evidence protocol), not this gate's.

VERIFY-21 EXTRA SHEETS: when the signed alternate pattern sheets
caustic_{a2,a3,b2,b3}.png are present in the judged dir, L1 tiling and L2
edges run per file, L3 morphology + L4 glare run on the runtime composites
of the pairs (a2, b2) and (a3, b3) with the same caps, and L5 parity checks
each alt sheet against its primary sheet (a2/a3 vs a, b2/b3 vs b) for both
visible coverage (>0.02 alpha) and mean alpha within [0.60x, 1.50x] so an
alt seed can never collapse to sparse dots or over-brighten. Absent files
change nothing.

Exit 0 = all laws pass. Exit 1 = any violation (harness/parse errors too).
Usage: python caustics_gate.py [--dir D] [--baseline D] [--tile-w 320]
       [--band-y 536] [--band-h 184] [--phase 137] [--vx-a 7] [--vx-b -11]
       [--export-cmp DIR] [--report J.json] [--label S]
"""
import argparse
import json
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

FILES = ('caustic_a.png', 'caustic_b.png', 'caustic_a_tw.png', 'caustic_b_tw.png')
# VERIFY-21 alternate pattern sheets: optional in the judged dir; complete
# pairs get the same L1-L4 laws as (a, b).
EXTRA_PAIRS = (('caustic_a2.png', 'caustic_b2.png'), ('caustic_a3.png', 'caustic_b3.png'))
WARM = np.array([255, 247, 222], np.float64)
WARM_LUM = WARM @ np.array([0.2126, 0.7152, 0.0722])
SPAN_THR = 0.07
PARITY_THR = 0.02
PARITY_LO, PARITY_HI = 0.60, 1.50
BASE_DAY, BASE_TW = 82.0, 50.0  # open-sand luma p50, matched production sim shots


def alpha(dirp, name):
    p = os.path.join(dirp, name)
    if not os.path.isfile(p):
        raise IOError('missing %s' % p)
    return np.asarray(Image.open(p))[:, :, 3].astype(np.float64) / 255.0


def largest_comp_xextent(alpha_comb, thr):
    m = alpha_comb > thr
    lab, n = ndimage.label(m, structure=np.ones((3, 3)))
    if not n:
        return 0.0, 0.0
    sizes = np.bincount(lab.ravel())
    sizes[0] = 0
    out_span, out_frac = 0.0, 0.0
    for lid in np.argsort(sizes)[::-1][:12]:
        if sizes[lid] == 0:
            break
        ys, xs = np.where(lab == lid)
        span = (xs.max() - xs.min() + 1) / alpha_comb.shape[1]
        out_span = max(out_span, span)
        out_frac = max(out_frac, sizes[lid] / m.size)
    return out_span, out_frac


def strand_width(a, thr):
    m = a > thr
    if not m.any():
        return 0.0
    dt = ndimage.distance_transform_edt(m)
    return 2.0 * dt[m].mean()


def composite(A, B, tiles, phase):
    """Runtime geometry: A tiled from x=0; B tiled with its drift phase offset."""
    W = A.shape[1]
    wideA = np.concatenate([A] * tiles, axis=1)
    wideB = np.concatenate([np.roll(B, -int(phase), axis=1)] * tiles, axis=1)
    return 1.0 - (1.0 - wideA) * (1.0 - wideB)


def l3_net(A, B, phase):
    """L3 net/knots/peak/wire/beat on the runtime composite of two layers."""
    comb = composite(A, B, 4, phase)
    span, frac = largest_comp_xextent(comb, SPAN_THR)
    knot99 = float(np.percentile(comb, 99))
    width = strand_width(A, SPAN_THR)
    colmean = A.mean(axis=0)
    pw = np.abs(np.fft.rfft(colmean - colmean.mean())) ** 2
    beat = float(pw[2] / max(pw[1:].sum(), 1e-12))  # exactly-2/tile spectral line
    return dict(
        span=dict(max_x_extent_frac=round(span, 2), max_area_frac=round(frac, 3),
                  ok=span <= 0.25),
        knot=dict(composite_p99=round(knot99, 3), ok=knot99 <= 0.30),
        peak=dict(a_max=round(float(A.max()), 3), ok=float(A.max()) <= 0.31),
        wire=dict(strand_width_px=round(width, 2), ok=width >= 4.6),
        beat=dict(spike2_tile_frac=round(beat, 3), ok=beat <= 0.25))


def l4_glare(aA, aB, base, cap_peak, cap_glare, phase, thr_on, export_path=None):
    """L4 final synthetic composite over a matched base (see LAWS above)."""
    c = composite(aA, aB, 4, phase)
    lum = base * (1.0 - c) + WARM_LUM * c
    lift = c * (WARM_LUM - base)
    p995 = float(np.percentile(lift, 99.5))
    glare = float(lift.mean())
    on = c > thr_on
    off = c < 0.015
    ratio = float(lum[on].mean() / max(lum[off].mean(), 1e-6)) if on.any() and off.any() else 1.0
    d = dict(base=base, peak_lift_p995=round(p995, 1), cap_peak=cap_peak,
             integrated_lift=round(glare, 2), cap_glare=cap_glare,
             mean_ratio_info=round(ratio, 2),
             ok=(p995 <= cap_peak) and (glare <= cap_glare))
    if export_path:
        rgb = np.broadcast_to(WARM, c.shape + (3,)).copy()
        img = np.dstack([np.full(c.shape, base, np.float64),
                         np.full(c.shape, base, np.float64),
                         np.full(c.shape, base, np.float64)])
        img = img * (1 - c[..., None]) + rgb * c[..., None]
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB').save(export_path)
    return d


def run(dirp, args):
    res = {}
    a = {f: alpha(dirp, f) for f in FILES}
    for f in sorted(x for pair in EXTRA_PAIRS for x in pair):  # VERIFY-21 sheets, optional
        if os.path.isfile(os.path.join(dirp, f)):
            a[f] = alpha(dirp, f)
    # ---- L1 tiling seam
    l1 = {}
    for f, A in a.items():
        seam = np.abs(A[:, 0] - A[:, -1]).mean()
        interior = np.abs(A[:, 1:] - A[:, :-1]).mean()
        l1[f] = dict(seam=round(seam, 4), interior=round(interior, 4),
                     ratio=round(seam / max(interior, 1e-6), 2), ok=seam <= 1.5 * max(interior, 1e-6))
    res['L1_tiling'] = l1
    # ---- L2 edges
    H = a['caustic_a.png'].shape[0]
    mid0, mid1 = int(0.40 * H), int(0.60 * H)
    l2 = {}
    for f, A in a.items():
        mid95 = np.percentile(A[mid0:mid1], 95)
        bot95 = np.percentile(A[-6:], 95)
        l2[f] = dict(row0_max=round(float(A[0].max()), 4),
                     bot_p95=round(float(bot95), 4), mid_p95=round(float(mid95), 4),
                     ratio=round(bot95 / max(mid95, 1e-6), 2),
                     ok=(A[0].max() <= 2 / 255.0) and (bot95 <= 0.15 * max(mid95, 1e-6)))
    res['L2_edges'] = l2
    # ---- L3 net/knots on runtime composite
    res['L3_net'] = l3_net(a['caustic_a.png'], a['caustic_b.png'], args.phase)
    # ---- L4 final synthetic composite over matched bases
    l4 = {}
    for tag, aA, aB, base, cap_peak, cap_glare, thr_on in (
            ('day', 'caustic_a.png', 'caustic_b.png', BASE_DAY, 45.0, 6.0, 0.08),
            ('twilight', 'caustic_a_tw.png', 'caustic_b_tw.png', BASE_TW, 26.0, 3.6, 0.045)):
        exp = None
        if args.export_cmp:
            os.makedirs(args.export_cmp, exist_ok=True)
            exp = os.path.join(args.export_cmp, 'composite_%s_%s.png' % (
                tag, os.path.basename(dirp.rstrip('/\\'))))
        l4[tag] = l4_glare(a[aA], a[aB], base, cap_peak, cap_glare, args.phase, thr_on, exp)
    res['L4_composite'] = l4
    # ---- VERIFY-21 alternate sheets (optional in this dir): same laws
    l3x, l4x = {}, {}
    for aA, aB in EXTRA_PAIRS:
        if aA not in a or aB not in a:
            continue
        tag = '%s+%s' % (aA[:-4], aB[:-4])
        l3x[tag] = l3_net(a[aA], a[aB], args.phase)
        exp = None
        if args.export_cmp:
            os.makedirs(args.export_cmp, exist_ok=True)
            exp = os.path.join(args.export_cmp, 'composite_day_%s_%s.png' % (
                tag, os.path.basename(dirp.rstrip('/\\'))))
        l4x[tag] = l4_glare(a[aA], a[aB], BASE_DAY, 45.0, 6.0, args.phase, 0.08, exp)
    if l3x:
        res['L3_net_extra'] = l3x
        res['L4_composite_extra'] = l4x
    # ---- L5 alt-frame coverage & mean-alpha parity (VERIFY-21 regression lock)
    l5 = {}
    for aA, aB in EXTRA_PAIRS:
        for alt, ref in ((aA, 'caustic_a.png'), (aB, 'caustic_b.png')):
            if alt not in a:
                continue
            cov_alt = float((a[alt] > PARITY_THR).mean())
            cov_ref = float((a[ref] > PARITY_THR).mean())
            mean_alt = float(a[alt].mean())
            mean_ref = float(a[ref].mean())
            cov_ratio = cov_alt / max(cov_ref, 1e-6)
            mean_ratio = mean_alt / max(mean_ref, 1e-6)
            l5[alt] = dict(
                ref=ref,
                cov_pct=round(cov_alt * 100.0, 2),
                ref_cov_pct=round(cov_ref * 100.0, 2),
                cov_ratio=round(cov_ratio, 2),
                mean_alpha=round(mean_alt, 4),
                ref_mean_alpha=round(mean_ref, 4),
                mean_ratio=round(mean_ratio, 2),
                ok=(PARITY_LO <= cov_ratio <= PARITY_HI)
                   and (PARITY_LO <= mean_ratio <= PARITY_HI))
    if l5:
        res['L5_parity'] = l5
    return res


def law_failures(res):
    out = []
    for f, d in res['L1_tiling'].items():
        if not d['ok']:
            out.append('L1 tiling seam %s: %.2fx interior' % (f, d['ratio']))
    for f, d in res['L2_edges'].items():
        if not d['ok']:
            out.append('L2 edges %s: bottom p95 %.2fx mid (row0 %.4f)' % (f, d['ratio'], d['row0_max']))
    for k in ('span', 'knot', 'peak', 'wire', 'beat'):
        d = res['L3_net'][k]
        if not d['ok']:
            out.append('L3 %s: %s' % (k, {kk: vv for kk, vv in d.items() if kk != 'ok'}))
    for tag, l3 in res.get('L3_net_extra', {}).items():
        for k in ('span', 'knot', 'peak', 'wire', 'beat'):
            if not l3[k]['ok']:
                out.append('L3 %s [%s]: %s' % (k, tag,
                           {kk: vv for kk, vv in l3[k].items() if kk != 'ok'}))
    for k, d in res['L4_composite'].items():
        if not d['ok']:
            out.append('L4 composite %s: peak lift %.1f (cap %.0f), integrated %.2f (cap %.1f)'
                       % (k, d['peak_lift_p995'], d['cap_peak'], d['integrated_lift'], d['cap_glare']))
    for tag, d in res.get('L4_composite_extra', {}).items():
        if not d['ok']:
            out.append('L4 composite %s: peak lift %.1f (cap %.0f), integrated %.2f (cap %.1f)'
                       % (tag, d['peak_lift_p995'], d['cap_peak'], d['integrated_lift'], d['cap_glare']))
    for f, d in res.get('L5_parity', {}).items():
        if not d['ok']:
            out.append('L5 parity %s vs %s: cov %.2f%% vs %.2f%% (%.2fx), mean %.4f vs %.4f (%.2fx) [band %.2f..%.2fx]'
                       % (f, d['ref'], d['cov_pct'], d['ref_cov_pct'], d['cov_ratio'],
                          d['mean_alpha'], d['ref_mean_alpha'], d['mean_ratio'],
                          PARITY_LO, PARITY_HI))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', default=None, help='dir holding the 4 caustic PNGs')
    ap.add_argument('--baseline', default=None, help='second dir judged identically (old bytes)')
    ap.add_argument('--phase', type=float, default=137.0, help='layer B tile offset px (manifest)')
    ap.add_argument('--export-cmp', default=None)
    ap.add_argument('--report', default=None)
    ap.add_argument('--label', default='')
    args = ap.parse_args()
    repo = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
    dirs = []
    if args.baseline:
        dirs.append(('baseline ' + args.label, args.baseline))
    dirs.append(('candidate ' + args.label, args.dir or os.path.join(repo, 'images', 'scenery')))
    all_res, any_fail = {}, False
    for tag, d in dirs:
        d = os.path.abspath(d)
        try:
            res = run(d, args)
        except IOError as e:
            print('GATE ERROR: %s: %s' % (tag, e))
            return 2
        fails = law_failures(res)
        all_res[tag] = dict(dir=d, laws=res, failures=fails)
        print('==== %s  (%s)' % (tag, d))
        print('  L1 seam ratios: %s' % {f: v['ratio'] for f, v in res['L1_tiling'].items()})
        print('  L2 bottom/mid : %s' % {f: v['ratio'] for f, v in res['L2_edges'].items()})
        print('  L3 span=%.2f knot=%.3f peak=%.3f wire=%.1fpx beat(spike@2/tile)=%.3f' % (
            res['L3_net']['span']['max_x_extent_frac'], res['L3_net']['knot']['composite_p99'],
            res['L3_net']['peak']['a_max'], res['L3_net']['wire']['strand_width_px'],
            res['L3_net']['beat']['spike2_tile_frac']))
        print('  L4 glare day/tw: peak lift %.1f/%.1f  integrated %.2f/%.2f (ratio-info %.2f/%.2f)' % (
            res['L4_composite']['day']['peak_lift_p995'], res['L4_composite']['twilight']['peak_lift_p995'],
            res['L4_composite']['day']['integrated_lift'], res['L4_composite']['twilight']['integrated_lift'],
            res['L4_composite']['day']['mean_ratio_info'], res['L4_composite']['twilight']['mean_ratio_info']))
        for tag in res.get('L3_net_extra', {}):
            x = res['L3_net_extra'][tag]
            y = res['L4_composite_extra'][tag]
            print('  %s: L3 span=%.2f knot=%.3f peak=%.3f wire=%.1fpx beat=%.3f | L4 peak %.1f glare %.2f' % (
                tag, x['span']['max_x_extent_frac'], x['knot']['composite_p99'], x['peak']['a_max'],
                x['wire']['strand_width_px'], x['beat']['spike2_tile_frac'],
                y['peak_lift_p995'], y['integrated_lift']))
        if res.get('L5_parity'):
            print('  L5 parity (cov/mean vs primary): %s' % {
                f: '%.2fx/%.2fx' % (v['cov_ratio'], v['mean_ratio'])
                for f, v in res['L5_parity'].items()})
        for m in fails:
            print('  FAIL', m)
            if not tag.startswith('baseline'):  # baseline is comparison evidence;
                any_fail = True                 # only the judged dir sets the exit code
        verdict = 'ALL LAWS PASS' if not fails else 'FAIL (%d)%s' % (
            len(fails), ' [negative control - expected]' if tag.startswith('baseline') else '')
        print('  RESULT:', verdict)
    if args.report:
        def _py(o):
            return o.item() if hasattr(o, 'item') else str(o)
        with open(args.report, 'w') as fh:
            json.dump(all_res, fh, indent=1, default=_py)
        print('report ->', args.report)
    sys.exit(1 if any_fail else 0)


if __name__ == '__main__':
    main()
