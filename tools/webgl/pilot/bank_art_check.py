#!/usr/bin/env python3
"""bank_art_check.py — regression gate for promoted bank_<stem>_{r,l}.png sidecars.

Laws guarded (all measured from real defects on 2026-12-23):
  1. Pair completeness + geometry: bank_<stem>_r.png and _l.png exist; width == 2*cell_w,
     height == cell_h where cell_w = swim_<stem> width // 12 (runtime_frames() law) and cell_h = swim height
     (source/main.brs bankArtFor: fw = GetWidth()/2, fh = GetHeight()).
  2. Non-empty alpha in every bank cell (neither bank cell blank).
  3. Exact per-cell mirror: _l cell k == fliplr(_r cell k) for k in 0,1 (bake exact mirror law).
  4. Size continuity (V-75 fit-cap lesson): min content width ratio bank/swim >= 0.85 and min content
     height ratio >= 0.70 (11-pose union fit_cap shrank fish to 0.50-0.66 — caught by this rule).
  5. Pivot-center continuity (SetRegion origin fixed): bank content-bbox center x-offset from swim
     cell-0 center offset |dx| <= 3.5 px (pre-alignment sheets had 6.5-10.5 px sideways slide).

--selftest runs synthetic clean + 5 planted-negative controls in a tempfile dir and never touches images/.
"""
import glob
import os
import shutil
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')

def fish_catalog_stems(catalog_path=None):
    p = catalog_path or os.path.join(ROOT, 'source', 'fish_catalog.brs')
    s = open(p, encoding='utf-8').read()
    i = s.index('function fishCatalog()')
    j = s.index('end function', i)
    import re as _re
    return set(_re.findall(r'file:\s*"([^"]+)"', s[i:j]))

RUNTIME_FRAMES = 12  # source/fish_catalog.brs fishFrames() law (checked by bake_contract)


def alpha_bbox(arr):
    ys, xs = np.nonzero(arr[..., 3])
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def check_dir(fish_dir, allowed_stems=None):
    fails = []
    r_files = sorted(f for f in os.listdir(fish_dir) if f.startswith('bank_') and f.endswith('_r.png'))
    stems = [f[5:-len('_r.png')] for f in r_files]
    if allowed_stems is None:
        allowed_stems = fish_catalog_stems()
    non_cat = set(stems) - set(allowed_stems)
    for s_non in sorted(non_cat):
        fails.append('bank_%s_r.png is not a fishCatalog() species (never loaded by bankPose)' % s_non)
    if not stems:
        return ['no bank_*_r.png files present to check (expected >= 1)'], {}
    notes = {}
    for s in stems:
        if s in non_cat:
            continue
        swim_p = os.path.join(fish_dir, s + '_r.png')
        l_p = os.path.join(fish_dir, 'bank_%s_l.png' % s)
        if not os.path.exists(swim_p):
            fails.append('%s: missing swim sheet %s_r.png' % (s, s))
            continue
        if not os.path.exists(l_p):
            fails.append('%s: missing _l bank sheet' % s)
            continue
        sw = np.asarray(Image.open(swim_p).convert('RGBA'))
        sh, sw_w = sw.shape[:2]
        if sw_w % RUNTIME_FRAMES:
            fails.append('%s: swim width %d not multiple of %d' % (s, sw_w, RUNTIME_FRAMES))
            continue
        cw, ch = sw_w // RUNTIME_FRAMES, sh
        r = np.asarray(Image.open(os.path.join(fish_dir, 'bank_%s_r.png' % s)).convert('RGBA'))
        l = np.asarray(Image.open(l_p).convert('RGBA'))
        if r.shape != (ch, 2 * cw, 4) or l.shape != r.shape:
            fails.append('%s: bank shape %s / _l shape %s != (%d,%d)' % (s, r.shape, l.shape, ch, 2 * cw))
            continue
        sw0 = sw[:, :cw]
        sb = alpha_bbox(sw0)
        sw_w_px = sb[2] - sb[0]
        sw_h_px = sb[3] - sb[1]
        scx = (sb[0] + sb[2]) / 2.0 - cw / 2.0
        scy = (sb[1] + sb[3]) / 2.0 - ch / 2.0
        wr_list, hr_list, dx_list = [], [], []
        for k in range(2):
            rc = r[:, k * cw:(k + 1) * cw]
            lc = l[:, k * cw:(k + 1) * cw]
            if not np.array_equal(lc, np.fliplr(rc)):
                fails.append('%s cell%d: _l is not exact mirror of _r' % (s, k))
            bb = alpha_bbox(rc)
            if bb is None:
                fails.append('%s cell%d: empty alpha' % (s, k))
                continue
            wr_list.append((bb[2] - bb[0]) / max(1, sw_w_px))
            hr_list.append((bb[3] - bb[1]) / max(1, sw_h_px))
            dx_list.append(abs((bb[0] + bb[2]) / 2.0 - cw / 2.0 - scx))
        if wr_list and min(wr_list) < 0.85:
            fails.append('%s: w_ratio %.3f < 0.85 (size shrink on bank)' % (s, min(wr_list)))
        if hr_list and min(hr_list) < 0.70:
            fails.append('%s: h_ratio %.3f < 0.70 (size shrink on bank)' % (s, min(hr_list)))
        if dx_list and max(dx_list) > 3.5:
            fails.append('%s: center dx %.2f px > 3.5 px (sideways slide on bank)' % (s, max(dx_list)))
        notes[s] = {
            'w_ratio': round(min(wr_list), 3) if wr_list else None,
            'h_ratio': round(min(hr_list), 3) if hr_list else None,
            'dx_px': round(max(dx_list), 2) if dx_list else None,
            'cell': [cw, ch],
        }
    return fails, notes


def _synthetic_swim(w_px):
    # 12-cell swim sheet: cell_w = w_px/12; opaque rectangle centered in cell 0
    cw = 10
    im = np.zeros((20, cw * 12, 4), dtype=np.uint8)
    im[:, :, 3] = 0
    im[3:17, 2:8, :3] = 180
    im[3:17, 2:8, 3] = 255
    return im


def run_selftest():
    tmp = tempfile.mkdtemp(prefix='bankart_selftest_')
    try:
        cw, ch = 10, 20  # swim width = cw*12 = 120

        def write_clean(tag):
            d = os.path.join(tmp, tag)
            os.makedirs(d)
            sw = np.zeros((ch, cw * 12, 4), dtype=np.uint8)
            sw[3:17, 2:8, :3] = 180
            sw[3:17, 2:8, 3] = 255
            Image.fromarray(sw).save(os.path.join(d, 'sA_r.png'))
            br = np.zeros((ch, cw, 4), dtype=np.uint8)
            br[3:17, 2:8, :3] = 150
            br[3:17, 2:8, 3] = 255
            bl = np.fliplr(br)
            Image.fromarray(np.concatenate([br, br.copy()], axis=1)).save(os.path.join(d, 'bank_sA_r.png'))
            Image.fromarray(np.concatenate([bl, bl.copy()], axis=1)).save(os.path.join(d, 'bank_sA_l.png'))
            return d

        clean_d = write_clean('clean')
        f0, _ = check_dir(clean_d, allowed_stems={'sA'})
        ok_clean = (len(f0) == 0)
        caught = 0
        total_neg = 6

        # N1: odd bank width (21 px != 2*cw)
        d1 = write_clean('n1')
        bad = np.zeros((ch, 21, 4), dtype=np.uint8)
        Image.fromarray(bad).save(os.path.join(d1, 'bank_sA_r.png'))
        f, _ = check_dir(d1, allowed_stems={'sA'})
        if f:
            caught += 1

        # N2: broken mirror
        d2 = write_clean('n2')
        lr = np.array(Image.open(os.path.join(d2, 'bank_sA_l.png')))
        lr[0, 0, 3] = 255
        Image.fromarray(lr).save(os.path.join(d2, 'bank_sA_l.png'))
        f, _ = check_dir(d2, allowed_stems={'sA'})
        if any('mirror' in x for x in f):
            caught += 1

        # N3: shrunk content (2 px wide in 10 px cell -> w_ratio 0.33 < 0.85)
        d3 = write_clean('n3')
        br = np.zeros((ch, cw, 4), dtype=np.uint8)
        br[4:16, 4:6, :3] = 150
        br[4:16, 4:6, 3] = 255
        bl = np.fliplr(br)
        Image.fromarray(np.concatenate([br, br.copy()], axis=1)).save(os.path.join(d3, 'bank_sA_r.png'))
        Image.fromarray(np.concatenate([bl, bl.copy()], axis=1)).save(os.path.join(d3, 'bank_sA_l.png'))
        f, _ = check_dir(d3, allowed_stems={'sA'})
        if any('w_ratio' in x for x in f):
            caught += 1

        # N4: sideways offset (bank at x=0..2 center 1.0 vs swim center 5.0 -> dx 4.0 > 3.5; mirror exact)
        d4 = write_clean('n4')
        br2 = np.zeros((ch, cw, 4), dtype=np.uint8)
        br2[3:17, 0:2, :3] = 150
        br2[3:17, 0:2, 3] = 255
        bl2 = np.fliplr(br2)
        Image.fromarray(np.concatenate([br2, br2.copy()], axis=1)).save(os.path.join(d4, 'bank_sA_r.png'))
        Image.fromarray(np.concatenate([bl2, bl2.copy()], axis=1)).save(os.path.join(d4, 'bank_sA_l.png'))
        f, _ = check_dir(d4, allowed_stems={'sA'})
        if any('center dx' in x for x in f):
            caught += 1

        # N5: missing _l file
        d5 = write_clean('n5')
        os.remove(os.path.join(d5, 'bank_sA_l.png'))
        f, _ = check_dir(d5, allowed_stems={'sA'})
        if any('missing _l' in x for x in f):
            caught += 1

        # N6: bank pair whose stem is not a fishCatalog species (dead sidecar never loaded by bankPose)
        d6 = write_clean('n6')
        import shutil as _sh
        _sh.copyfile(os.path.join(d6, 'sA_r.png'), os.path.join(d6, 'sBogus_r.png'))
        Image.fromarray(np.zeros((ch, cw * 2, 4), dtype=np.uint8)).save(os.path.join(d6, 'bank_sBogus_r.png'))
        Image.fromarray(np.zeros((ch, cw * 2, 4), dtype=np.uint8)).save(os.path.join(d6, 'bank_sBogus_l.png'))
        f, _ = check_dir(d6, allowed_stems={'sA'})
        if any('not a fishCatalog' in x for x in f):
            caught += 1

        if ok_clean and caught == total_neg:
            print('BANK-ART-SELFTEST PASS (%d/%d negative controls caught + clean passes)' % (caught, total_neg))
            return 0
        print('BANK-ART-SELFTEST FAIL clean_ok=%s caught=%d/%d (f0=%s)' % (ok_clean, caught, total_neg, f0))
        return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    if '--selftest' in sys.argv:
        return run_selftest()
    fd = FISH
    if '--fish-dir' in sys.argv:
        fd = sys.argv[sys.argv.index('--fish-dir') + 1]
    fails, notes = check_dir(fd)
    for s in sorted(notes):
        n = notes[s]
        print('BANK-ART %-22s cell=%dx%d w_ratio=%s h_ratio=%s dx=%spx' % (s, n['cell'][0], n['cell'][1], n['w_ratio'], n['h_ratio'], n['dx_px']))
    if fails:
        for f in fails:
            print('FAIL ' + f)
        print('BANK-ART-CHECK FAIL (%d fails)' % len(fails))
        return 1
    print('BANK-ART-CHECK PASS (%d species, all size/pivot/mirror/cell laws hold)' % len(notes))
    return 0


if __name__ == '__main__':
    sys.exit(main())
