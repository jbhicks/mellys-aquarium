#!/usr/bin/env python3
"""reefbase_void_recheck.py - REEF-06e (VERIFY-16) read-only dark-pocket re-check.

WHY THIS EXISTS (2026-12-02):
VERIFY-16 (signed 2026-11-25, "Lift shadow floor") was measured on 2026-11-24
against v0.25.35 scenery (commit 114750b) where 3 local-contrast blobs held
59.5% / 34.3% / 19.1% of pixels below luma 25. On 2026-11-27, commit bdb7035
promoted the Option A unified Hawaiian reef backdrop, replacing all five static
scenery layers (bg_reef, mid_reef, sand_floor, fg_left, fg_right).

This probe is strictly READ-ONLY on images/scenery/: it measures
  1. Per-layer opaque pixels (alpha > 128) below luma 25 / 20 / 15 across
     bg_reef, mid_reef, sand_floor (plus fg_left, fg_right for attribution),
     with the top 3 connected luma<25 pockets per layer in screen coordinates.
  2. Exact 1280x720 device composites (via floor_gate.py / build_scene.py draw
     order) both WITHOUT foreground framing corners (bg_reef + sand_floor +
     mid_reef) and FULL (static + day with caustics).
  3. Local-contrast dark-pocket class split matching VERIFY-16's method
     (local_bg(sigma=40) - luma > 35, area >= 250 px; void class >= 15% < luma 25),
     reporting the top 3 dark pockets and dominant visible layer.

Usage:
  python tools/webgl/pilot/reefbase_void_recheck.py [--scenery DIR] [--json OUT]
  python tools/webgl/pilot/reefbase_void_recheck.py --selftest
"""
import argparse
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCEN_TOOLS = os.path.join(ROOT, 'tools', 'fish-render', 'scenery')
DEFAULT_SCENERY = os.path.join(ROOT, 'images', 'scenery')

sys.path.insert(0, SCEN_TOOLS)
import build_scene as BS  # noqa: E402
import floor_gate as FG  # noqa: E402

LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float64)
DARK_THR = 25.0
VOID_PCT_THR = 15.0
BLOB_CONTRAST_DELTA = 35.0
BLOB_SIGMA = 40.0
BLOB_MIN_AREA = 250


def sha256_file(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()[:12]


def probe_layer(scenery_dir, layer_name, meta):
    """Read-only per-layer luma < 25 measurement on opaque pixels (alpha > 128)."""
    path = os.path.join(scenery_dir, meta['file'])
    im = np.asarray(Image.open(path).convert('RGBA'), dtype=np.float64)
    ox, oy = int(meta['x']), int(meta['y'])
    opaque = im[..., 3] > 128.0
    luma = im[..., :3] @ LUMA
    vals = luma[opaque]
    dark25 = opaque & (luma < DARK_THR)
    dark20 = opaque & (luma < 20.0)
    dark15 = opaque & (luma < 15.0)

    lab, n = ndimage.label(dark25)
    pockets = []
    for k in range(1, n + 1):
        m = lab == k
        area = int(m.sum())
        if area < 50:
            continue
        ys, xs = np.where(m)
        pockets.append({
            'area': area,
            'screen_bbox': [int(xs.min()) + ox, int(ys.min()) + oy,
                            int(xs.max()) + ox, int(ys.max()) + oy],
            'mean_luma': round(float(luma[m].mean()), 2),
            'min_luma': round(float(luma[m].min()), 2),
        })
    pockets.sort(key=lambda p: p['area'], reverse=True)
    n_op = int(opaque.sum())
    return {
        'layer': layer_name,
        'file': meta['file'],
        'sha12': sha256_file(path),
        'screen_rect': [ox, oy, int(meta['w']), int(meta['h'])],
        'opaque_px': n_op,
        'luma_min': round(float(vals.min()), 2) if n_op else None,
        'luma_p01': round(float(np.percentile(vals, 1)), 2) if n_op else None,
        'luma_p05': round(float(np.percentile(vals, 5)), 2) if n_op else None,
        'luma_med': round(float(np.median(vals)), 2) if n_op else None,
        'lt25_px': int(dark25.sum()),
        'lt25_pct': round(100.0 * float(dark25.sum()) / max(n_op, 1), 2),
        'lt20_px': int(dark20.sum()),
        'lt15_px': int(dark15.sum()),
        'pockets_ge50_count': len(pockets),
        'top3_pockets': pockets[:3],
    }


def compose_with_owner(scenery_dir, include_fg=True, include_caustics=False):
    """Build exact 1280x720 RGB composite (0..255) and per-pixel top opaque layer ID."""
    man = json.load(open(os.path.join(scenery_dir, 'manifest.json'), encoding='utf-8'))
    if include_fg and include_caustics:
        comp = FG.compose(scenery_dir, scenery_dir, 137.0, 0)
    elif include_fg and not include_caustics:
        comp = FG.compose(scenery_dir, scenery_dir, 137.0, 2)
    else:
        img = BS.water_backdrop(night=False).copy()
        for nm in ('bg_reef', 'sand_floor', 'mid_reef'):
            L = man['layers'][nm]
            BS.over(img, FG.arr(scenery_dir, L['file']), int(L['x']), int(L['y']))
        comp = BS.lin_to_srgb(np.clip(img, 0, 1)) * 255.0

    # Track top visible layer (alpha > 128) at each pixel in exact draw order
    owner_names = ['water', 'bg_reef', 'sand_floor', 'mid_reef']
    if include_fg:
        owner_names += ['fg_left', 'fg_right']
    owner = np.zeros((720, 1280), dtype=np.int8)
    for idx, nm in enumerate(owner_names[1:], start=1):
        L = man['layers'][nm]
        a = FG.arr(scenery_dir, L['file'])[..., 3] > 128
        x0, y0 = int(L['x']), int(L['y'])
        h, w = a.shape
        x1, y1 = min(1280, x0 + w), min(720, y0 + h)
        if x1 > x0 and y1 > y0:
            sub = owner[y0:y1, x0:x1]
            sub[a[:y1 - y0, :x1 - x0]] = idx
    return comp @ LUMA, owner, owner_names


def detect_dark_pockets(luma, y0, y1, x0, x1, owner=None, owner_names=None):
    """Local-contrast dark-pocket classifier on luma[y0:y1, x0:x1]."""
    roi = luma[y0:y1, x0:x1]
    own_roi = owner[y0:y1, x0:x1] if owner is not None else None
    bg = ndimage.gaussian_filter(roi, sigma=BLOB_SIGMA)
    dark_blob = (bg - roi) > BLOB_CONTRAST_DELTA
    dark_blob = ndimage.binary_opening(dark_blob, structure=np.ones((3, 3)))
    dark_blob = ndimage.binary_closing(dark_blob, structure=np.ones((5, 5)))
    lab, n = ndimage.label(dark_blob)

    blobs = []
    for k in range(1, n + 1):
        m = lab == k
        area = int(m.sum())
        if area < BLOB_MIN_AREA:
            continue
        ys, xs = np.where(m)
        pct25 = 100.0 * float((roi[m] < DARK_THR).mean())
        ring = ndimage.binary_dilation(m, iterations=12) & ~m
        surr = float(np.median(roi[ring])) if ring.any() else 0.0
        mean_l = float(roi[m].mean())
        drop = 100.0 * (1.0 - mean_l / max(surr, 1.0))
        dom_layer = None
        if own_roi is not None and owner_names is not None:
            vals, cnts = np.unique(own_roi[m], return_counts=True)
            dom_layer = owner_names[int(vals[int(np.argmax(cnts))])]
        blobs.append({
            'pct_lt25': round(pct25, 1),
            'area': area,
            'screen_bbox': [int(xs.min()) + x0, int(ys.min()) + y0,
                            int(xs.max()) + x0, int(ys.max()) + y0],
            'mean_luma': round(mean_l, 1),
            'min_luma': round(float(roi[m].min()), 1),
            'surround_med': round(surr, 1),
            'drop_pct': round(drop, 1),
            'void_class': pct25 >= VOID_PCT_THR,
            'dominant_layer': dom_layer,
        })
    blobs.sort(key=lambda b: (b['pct_lt25'], b['area']), reverse=True)
    voids = [b for b in blobs if b['void_class']]
    soft = [b for b in blobs if not b['void_class']]
    return {
        'roi': [x0, y0, x1, y1],
        'total_px': int(roi.size),
        'lt25_px': int((roi < DARK_THR).sum()),
        'lt25_pct': round(100.0 * float((roi < DARK_THR).mean()), 2),
        'blobs_total': len(blobs),
        'void_class_count': len(voids),
        'soft_shading_count': len(soft),
        'top3_voids': voids[:3],
    }


def run_probe(scenery_dir):
    man = json.load(open(os.path.join(scenery_dir, 'manifest.json'), encoding='utf-8'))
    layers = {}
    for nm in ('bg_reef', 'mid_reef', 'sand_floor', 'fg_left', 'fg_right'):
        layers[nm] = probe_layer(scenery_dir, nm, man['layers'][nm])

    composites = {}
    for cname, inc_fg, inc_c in (
        ('bg_sand_mid_static', False, False),
        ('full_static', True, False),
        ('full_day', True, True),
    ):
        luma, owner, names = compose_with_owner(scenery_dir, include_fg=inc_fg, include_caustics=inc_c)
        composites[cname] = {
            'reef_base_424_680': detect_dark_pockets(luma, 424, 680, 0, 1280, owner, names),
            'center_base_424_680': detect_dark_pockets(luma, 424, 680, 306, 908, owner, names),
            'open_sand_center_532_720': detect_dark_pockets(luma, 532, 720, 360, 908, owner, names),
            'reef_wall_290_720': detect_dark_pockets(luma, 290, 720, 0, 1280, owner, names),
        }
    return {'scenery_dir': os.path.relpath(scenery_dir, ROOT), 'layers': layers, 'composites': composites}


def print_report(rep):
    print('REEF-06e / VERIFY-16 read-only dark-pocket re-check (%s)' % rep['scenery_dir'])
    print('Note: Option A unified backdrop (bdb7035, 2026-11-27) replaced v0.25.35 scenery after VERIFY-16.')
    print('\n=== 1. PER-LAYER OPAQUE PIXELS (alpha > 128, luma < 25) ===')
    for nm in ('bg_reef', 'mid_reef', 'sand_floor', 'fg_left', 'fg_right'):
        d = rep['layers'][nm]
        print('  %-11s sha=%s opaque=%7d min=%4.1f p01=%4.1f p05=%4.1f med=%5.1f | '
              '<25: %6d (%5.2f%%) <20: %6d <15: %6d | comps>=50: %2d'
              % (nm, d['sha12'], d['opaque_px'], d['luma_min'], d['luma_p01'], d['luma_p05'],
                 d['luma_med'], d['lt25_px'], d['lt25_pct'], d['lt20_px'], d['lt15_px'],
                 d['pockets_ge50_count']))
        for i, p in enumerate(d['top3_pockets'], 1):
            bx = p['screen_bbox']
            print('      #%d area=%5d bbox=(%4d,%3d)..(%4d,%3d) mean=%4.1f min=%4.1f'
                  % (i, p['area'], bx[0], bx[1], bx[2], bx[3], p['mean_luma'], p['min_luma']))

    print('\n=== 2. COMPOSITED LOCAL-CONTRAST DARK POCKETS (delta>35, area>=250, void>=15%<25) ===')
    for cname in ('bg_sand_mid_static', 'full_static', 'full_day'):
        print('  [%s]' % cname)
        for rname in ('reef_base_424_680', 'center_base_424_680', 'open_sand_center_532_720', 'reef_wall_290_720'):
            rd = rep['composites'][cname][rname]
            print('    %-25s <25=%6d (%5.2f%%) | blobs=%2d (void=%2d soft=%2d)'
                  % (rname, rd['lt25_px'], rd['lt25_pct'], rd['blobs_total'],
                     rd['void_class_count'], rd['soft_shading_count']))
            for i, b in enumerate(rd['top3_voids'], 1):
                bx = b['screen_bbox']
                print('        void#%d pct<25=%5.1f%% area=%5d bbox=(%4d,%3d)..(%4d,%3d) '
                      'mean=%4.1f surr=%5.1f drop=%4.1f%% layer=%s'
                      % (i, b['pct_lt25'], b['area'], bx[0], bx[1], bx[2], bx[3],
                         b['mean_luma'], b['surround_med'], b['drop_pct'], b['dominant_layer']))


def selftest():
    """Verify dark-pocket classifier on synthetic sand with 1 void pocket + 1 soft shadow."""
    luma = np.full((300, 500), 140.0, dtype=np.float64)
    # Void pocket: 30x30 (area 900) at luma 5.0 -> 100% < 25, drop ~96%
    luma[100:130, 80:110] = 5.0
    # Soft shadow pocket: 30x30 (area 900) at luma 60.0 -> 0% < 25, still >35 below local bg
    luma[100:130, 320:350] = 60.0
    res = detect_dark_pockets(luma, 0, 300, 0, 500)
    fails = 0

    def chk(name, ok, det=''):
        nonlocal fails
        if not ok:
            fails += 1
        print('  %-44s %s%s' % (name, 'PASS' if ok else 'FAIL', ('  ' + det) if det else ''))

    print('reefbase_void_recheck --selftest')
    chk('detects 2 dark blobs total', res['blobs_total'] == 2, 'got %d' % res['blobs_total'])
    chk('splits 1 void + 1 soft shading',
        res['void_class_count'] == 1 and res['soft_shading_count'] == 1,
        'void=%d soft=%d' % (res['void_class_count'], res['soft_shading_count']))
    v0 = res['top3_voids'][0] if res['top3_voids'] else {}
    chk('void pocket pct<25 == 100.0% and mean 5.0',
        v0.get('pct_lt25') == 100.0 and v0.get('mean_luma') == 5.0 and v0.get('area', 0) >= 800,
        str(v0))
    # Negative control: uniform lit sand has 0 dark blobs and 0 <25 px
    flat = np.full((300, 500), 120.0, dtype=np.float64)
    rflat = detect_dark_pockets(flat, 0, 300, 0, 500)
    chk('uniform lit sand has 0 voids and 0 <25 px',
        rflat['blobs_total'] == 0 and rflat['lt25_px'] == 0,
        'blobs=%d lt25=%d' % (rflat['blobs_total'], rflat['lt25_px']))
    print('reefbase_void_recheck selftest:', 'ALL PASS' if fails == 0 else 'FAILED (%d)' % fails)
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description='Read-only REEF-06e / VERIFY-16 dark-pocket re-check')
    ap.add_argument('--scenery', default=DEFAULT_SCENERY, help='scenery directory (default: images/scenery)')
    ap.add_argument('--json', default='', help='optional path to write JSON report')
    ap.add_argument('--selftest', action='store_true', help='run synthetic detector selftest')
    args = ap.parse_args()
    if args.selftest:
        sys.exit(selftest())
    rep = run_probe(args.scenery)
    print_report(rep)
    if args.json:
        with open(args.json, 'w', encoding='utf-8') as f:
            json.dump(rep, f, indent=2)
    sys.exit(0)


if __name__ == '__main__':
    main()
