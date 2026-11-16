"""reef_density_probe.py - REEF-05 step 2: measured per-band density baseline.

The reef story asks for per-band numbers before any replacement: silhouette
coverage of the band, the widest uncovered stretch (a hole the eye reads as a
missing clump), and a repeated-silhouette count of zero. This probe measures
those from the layer builder itself (not from a rendered preview), so the numbers
describe the geometry the game actually gets.

Metrics per band (output px, 1280x720 staging):
  cover_frac   share of columns whose silhouette has any solid pixel
  max_gap_px   widest run of columns with no solid reef
  elements     objects placed in the band
  repeats      pairs of elements whose normalised silhouettes match at IoU >= 0.90
               (the law is "no band may contain two objects with the same
               silhouette"; the threshold is calibrated, see CLONE_IOU)
  suspect      pairs at 0.80..0.90 - same outline family, different genus or
               individual; listed for the eye, not counted as clones

Usage: python reef_density_probe.py [--write-baseline]
Exit 0 iff the baseline laws hold: no repeated silhouettes, and cover/gap within
the recorded baseline (gap may improve; it may not regress).
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
# Judge the SHIPPED scene by default: the photo lobe hero is an unpromoted candidate
# (REEF_LOBE=1), so the shipped bytes are the REEF_LOBE=0 build. An experiment can
# still override the lever explicitly.
os.environ.setdefault('REEF_LOBE', '0')
import build_scene as BS  # noqa: E402

BANDS = [('bg_reef', BS.build_bg), ('mid_reef', BS.build_mid),
         ('fg_left', BS.build_fg_l), ('fg_right', BS.build_fg_r)]
BASE_PATH = os.path.join(HERE, 'reef_density_baseline.json')
# Calibration (2026-11-16): the shipped mid band had two Pocillopora clumps at 0.91
# that read as the same object; a lobe coral and a finger coral sit at 0.84 and
# read as different animals, because this normalised-outline metric is dominated
# by the body ellipse. So 0.90 is the clone line and 0.80..0.90 is the eye queue.
CLONE_IOU = 0.90
SUSPECT_IOU = 0.80
GRID = 64


def silhouette(mask):
    """Normalised 64x64 silhouette of one element (aspect kept, centred)."""
    from PIL import Image
    ys, xs = np.nonzero(mask)
    if len(ys) < 20:
        return None
    m = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = m.shape
    s = GRID / max(h, w)
    im = Image.fromarray((m * 255).astype(np.uint8)).resize(
        (max(1, int(round(w * s))), max(1, int(round(h * s)))), Image.NEAREST)
    a = np.zeros((GRID, GRID), bool)
    oy, ox = (GRID - im.height) // 2, (GRID - im.width) // 2
    a[oy:oy + im.height, ox:ox + im.width] = np.asarray(im) > 127
    return a


def measure(lay):
    A = lay.A
    solid = A > 0.5
    cols = solid.any(axis=0)
    cover = float(cols.mean())
    runs, run = [], 0
    for c in cols:
        if c:
            if run:
                runs.append(run); run = 0
        else:
            run += 1
    if run:
        runs.append(run)
    # column runs are in layer px; convert to output px
    max_gap = (max(runs) / lay.ss) if runs else 0.0
    shapes = [silhouette(it['mask']) for it in lay.items]
    shapes = [s for s in shapes if s is not None]
    repeats, suspect, worst = 0, 0, 0.0
    for i in range(len(shapes)):
        for j in range(i + 1, len(shapes)):
            inter = np.logical_and(shapes[i], shapes[j]).sum()
            union = np.logical_or(shapes[i], shapes[j]).sum()
            iou = inter / union if union else 0.0
            worst = max(worst, iou)
            if iou >= CLONE_IOU:
                repeats += 1
            elif iou >= SUSPECT_IOU:
                suspect += 1
    return dict(cover_frac=round(cover, 4), max_gap_px=round(max_gap, 1),
                elements=len(lay.items), repeats=repeats, suspect=suspect,
                worst_pair_iou=round(worst, 3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write-baseline', action='store_true')
    a = ap.parse_args()
    got = {}
    for name, fn in BANDS:
        got[name] = measure(fn())
        m = got[name]
        print('%-9s cover %.3f  max gap %5.1f px  elements %2d  clones %d  suspect %d  worst IoU %.2f'
              % (name, m['cover_frac'], m['max_gap_px'], m['elements'], m['repeats'],
                 m['suspect'], m['worst_pair_iou']))

    fails = [n for n, m in got.items() if m['repeats'] > 0]
    for n in fails:
        print('FAIL %s: %d repeated silhouette pair(s) - the law is zero' % (n, got[n]['repeats']))

    if a.write_baseline:
        json.dump(got, open(BASE_PATH, 'w', encoding='utf-8', newline='\n'), indent=1)
        print('baseline written ->', os.path.relpath(BASE_PATH, HERE))
        return 1 if fails else 0
    if not os.path.exists(BASE_PATH):
        print('no baseline recorded yet (run --write-baseline once)')
        return 1 if fails else 0
    base = json.load(open(BASE_PATH, encoding='utf-8'))
    for n, m in got.items():
        b = base.get(n)
        if not b:
            continue
        if m['cover_frac'] < b['cover_frac'] - 0.005:
            fails.append(n); print('FAIL %s: cover %.3f < baseline %.3f'
                                   % (n, m['cover_frac'], b['cover_frac']))
        if m['max_gap_px'] > b['max_gap_px'] + 4:
            fails.append(n); print('FAIL %s: max gap %.1f px > baseline %.1f px'
                                   % (n, m['max_gap_px'], b['max_gap_px']))
    print('reef density: %s' % ('ALL PASS' if not fails else 'FAIL: ' + ', '.join(sorted(set(fails)))))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
