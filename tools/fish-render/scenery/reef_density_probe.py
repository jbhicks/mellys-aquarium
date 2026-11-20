"""reef_density_probe.py - REEF-05 step 2: measured per-band density baseline.

The reef story asks for per-band numbers before any replacement: silhouette
coverage of the band, the widest uncovered stretch (a hole the eye reads as a
missing clump), and a repeated-silhouette count of zero. This probe measures
those from the layer builder itself (not from a rendered preview), so the numbers
describe the geometry the game actually gets.

Metrics per band (output px, 1280x720 staging):
  cover_frac   share of columns whose silhouette has any solid pixel
  max_gap_px   widest run of columns with no solid reef
  sand_cover   share of columns where the band has material in the 24 rows above
               the sand's own top edge in that column (the "silhouette coverage of
               the sand line" the story asks for). The sand edge comes from the
               shipped sand_floor.png, so this is measured against the real floor,
               not a guessed row: the floor's top varies by column.
  sand_gap_px  widest run of columns with no band material above the sand edge -
               bare sand meeting open water, the defect this metric exists for
  near_min     the weakest NEIGHBOUR pair's horizontal overlap, as a share of the
               narrower partner (neighbours = the next element to the right whose
               vertical range overlaps this one's by >= 30%). The story's
               "minimum overlap between neighbours": clumps that merely touch read
               as separate props, not one reef.
  near_gaps    neighbour pairs whose silhouettes do not touch at all
  near_seams   pairs that come within 8 px without touching - the accidental
               seam class (a deliberate channel between reef forms is wider)
  near_weakest where that weakest pair sits, in screen x
  elements     objects placed in the band
  repeats      pairs of elements whose normalised silhouettes match at IoU >= 0.90
               (the law is "no band may contain two objects with the same
               silhouette"; the threshold is calibrated, see CLONE_IOU)
  suspect      pairs at 0.80..0.90 - same outline family, different genus or
               individual; listed for the eye, not counted as clones

Usage: python reef_density_probe.py [--write-baseline]
Exit 0 iff the baseline laws hold: no repeated silhouettes, and cover/gap/sand-line
coverage within the recorded baseline (a gap may improve; it may not regress).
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


SCENE = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'images', 'scenery'))


def sand_top():
    """First opaque row of the shipped sand per column (screen rows), or None.

    The floor asset starts at manifest y (532); its own top edge wanders by
    column, which is why "the sand line" has to be read from the floor rather
    than assumed to be one row.
    """
    from PIL import Image
    path = os.path.join(SCENE, 'sand_floor.png')
    man = os.path.join(SCENE, 'manifest.json')
    if not (os.path.exists(path) and os.path.exists(man)):
        return None
    y0 = json.load(open(man))['layers']['sand_floor']['y']
    a = np.asarray(Image.open(path).convert('RGBA'))[..., 3] > 128
    top = np.full(a.shape[1], -1, np.int32)
    for c in range(a.shape[1]):
        rows = np.nonzero(a[:, c])[0]
        if len(rows):
            top[c] = y0 + rows[0]
    return top


def sand_line_cover(lay, top, window=24):
    """Band material in the `window` rows above the sand edge, per column."""
    if top is None:
        return None, None
    A = lay.A.reshape(lay.h, lay.ss, lay.w, lay.ss).mean(axis=(1, 3))   # output res
    h, w = A.shape
    covered = np.zeros(w, bool)
    for c in range(w):
        t = top[c] if c < len(top) else -1
        if t < 0:
            continue
        r1 = min(h, t - lay.oy)                 # band row of the sand edge
        r0 = max(0, r1 - window)
        if r1 > r0:
            covered[c] = bool((A[r0:r1, c] > 0.5).any())
    span = np.nonzero(A.max(axis=0) > 0.5)[0]
    if not len(span):
        return None, None
    seg = covered[span.min():span.max() + 1]
    frac = float(seg.mean())
    runs, run = [], 0
    for v in seg:
        if v:
            if run:
                runs.append(run); run = 0
        else:
            run += 1
    if run:
        runs.append(run)
    return round(frac, 4), float(max(runs) if runs else 0)


MIN_CLUMP_H = 40   # props below this (sponges, urchins) live in gaps by design
SEAM_PX = 8        # closer than this without touching = an accidental seam
NEAR_PX = 24       # 8..24 px = a broken chain; > 24 may be a deliberate channel


def placed_mask(it, lay):
    """The element's silhouette stamped on a band-sized canvas (output px)."""
    from PIL import Image
    m = it['mask']
    if m is None or m.size == 0:
        return None
    w = max(1, int(round(it['w']))); h = max(1, int(round(it['h'])))
    small = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w, h), Image.NEAREST)) > 127
    out = np.zeros((lay.h, lay.w), bool)
    x0 = int(round(it['x'] - lay.ox)); y0 = int(round(it['y'] - lay.oy))
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    ww = min(small.shape[1] - sx0, lay.w - dx0); hh = min(small.shape[0] - sy0, lay.h - dy0)
    if ww > 0 and hh > 0:
        out[dy0:dy0 + hh, dx0:dx0 + ww] = small[sy0:sy0 + hh, sx0:sx0 + ww]
    return out


def _cityblock_dt(inv):
    """Cityblock distance transform (scipy renamed the kwarg: distances='taxicab'
    -> distance='cityblock'); both names are accepted."""
    from scipy import ndimage
    try:
        return ndimage.distance_transform_cdt(inv, distance='cityblock')
    except TypeError:
        return ndimage.distance_transform_cdt(inv, distances='taxicab')


def neighbour_overlap(lay):
    """How closely every reef mass meets its neighbours (the story's overlap law).

    Per ELEMENT, the best contact with any vertically-overlapping neighbour:
      0            the silhouettes intersect -> healthy
      0..SEAM_PX   they come within 8 px without touching -> accidental seam
      ..NEAR_PX    within 24 px -> near-miss, reads as a broken chain
      > NEAR_PX    isolated -- may be deliberate (the far band is built with
                   gap segments), so it is reported, not failed
    Props shorter than MIN_CLUMP_H are skipped (a sponge in a gap is detail), and
    empty masks are the transparent placeholders the photo heroes are baked over.
    """
    from scipy import ndimage
    masses = [it for it in sorted(lay.items, key=lambda it: it['x'])
              if it['h'] >= MIN_CLUMP_H and it['mask'] is not None and it['mask'].any()]
    masks = [placed_mask(it, lay) for it in masses]
    reach = [None] * len(masses)          # px gap to the nearest neighbour (0 = touch)
    for i, a in enumerate(masses):
        ma = masks[i]
        if ma is None or not ma.any():
            continue
        # cityblock distance of every pixel to the nearest ma pixel. binary_dilation
        # (cross stencil) x d == "within cityblock distance d", so dt[mb].min() is the
        # first dilation hit - one transform per element instead of up to 40 full-canvas
        # dilations per PAIR (same numbers; 2026-11-20 speed pass, A/B verified).
        dt = _cityblock_dt(~ma)
        best = None
        for j in range(len(masses)):
            if j == i:
                continue
            b, mb = masses[j], masks[j]
            if mb is None or not mb.any():
                continue
            if min(a['y'] + a['h'], b['y'] + b['h']) - max(a['y'], b['y']) <= 0:
                continue                  # different row
            d = int(dt[mb].min())
            if d == 0:
                best = 0; break           # silhouettes intersect
            if d <= 40:
                best = d if best is None else min(best, d)
        reach[i] = best
    seams = [i for i, r in enumerate(reach) if r is not None and 0 < r <= SEAM_PX]
    nearmiss = [i for i, r in enumerate(reach) if r is not None and SEAM_PX < r <= NEAR_PX]
    isolated = [i for i, r in enumerate(reach) if r is None or r > NEAR_PX]
    if not masses:
        return dict(near_min=None, near_seams=0, near_nearmiss=0, near_isolated=0,
                    near_pairs=0, near_weakest=None, near_seam_at=[], near_islands=[])
    return dict(near_seams=len(seams), near_nearmiss=len(nearmiss), near_isolated=len(isolated),
                near_pairs=len(masses),
                near_min=round(float(min((r for r in reach if r is not None), default=-1)), 1),
                near_weakest=int(masses[seams[0]]['x']) if seams else None,
                near_seam_at=[int(masses[i]['x']) for i in seams][:8],
                near_islands=[int(masses[i]['x']) for i in isolated][:8])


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


def measure(lay, top=None):
    A = lay.A
    solid = A > 0.5
    cols = solid.any(axis=0)
    # Measure inside the band's OWN span. A band narrower than the frame (mid is
    # 1003 px wide) otherwise counts all the columns it can never cover as a gap:
    # that read "max gap 240 px" for what is really its right edge at x=1040.
    span = np.nonzero(cols)[0]
    cover = float(cols[span.min():span.max() + 1].mean()) if len(span) else 0.0
    cols = cols[span.min():span.max() + 1] if len(span) else cols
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
    scover, sgap = sand_line_cover(lay, top)
    near = neighbour_overlap(lay)
    return dict(cover_frac=round(cover, 4), max_gap_px=round(max_gap, 1),
                sand_cover=scover, sand_gap_px=sgap,
                near_min=near['near_min'], near_nearmiss=near['near_nearmiss'],
                near_isolated=near['near_isolated'],
                near_seams=near['near_seams'], near_pairs=near['near_pairs'],
                near_weakest=near['near_weakest'], near_seam_at=near['near_seam_at'],
                near_islands=near.get('near_islands', []),
                elements=len(lay.items), repeats=repeats, suspect=suspect,
                worst_pair_iou=round(worst, 3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write-baseline', action='store_true')
    a = ap.parse_args()
    got = {}
    top = sand_top()
    if top is None:
        print('WARN: no shipped sand_floor/manifest - sand-line coverage skipped')
    for name, fn in BANDS:
        got[name] = measure(fn(), top)
        m = got[name]
        print('%-9s cover %.3f  max gap %5.1f px  sand-line %s  worst bare run %s  elements %2d'
              '  clones %d  suspect %d  worst IoU %.2f  seams %d  near-miss %d  isolated %d'
              % (name, m['cover_frac'], m['max_gap_px'],
                 '%.3f' % m['sand_cover'] if m['sand_cover'] is not None else 'n/a',
                 '%5.1f px' % m['sand_gap_px'] if m['sand_gap_px'] is not None else 'n/a',
                 m['elements'], m['repeats'], m['suspect'], m['worst_pair_iou'],
                 m['near_seams'], m['near_nearmiss'], m['near_isolated']))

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
        if b.get('sand_cover') is not None and m.get('sand_cover') is not None:
            if m['sand_cover'] < b['sand_cover'] - 0.005:
                fails.append(n); print('FAIL %s: sand-line cover %.3f < baseline %.3f'
                                       % (n, m['sand_cover'], b['sand_cover']))
            if m['sand_gap_px'] > b['sand_gap_px'] + 4:
                fails.append(n); print('FAIL %s: bare sand run %.1f px > baseline %.1f px'
                                       % (n, m['sand_gap_px'], b['sand_gap_px']))
        if b.get('near_seams') is not None:
            if m['near_seams'] > b['near_seams']:
                fails.append(n); print('FAIL %s: %d accidental seams > baseline %d'
                                       % (n, m['near_seams'], b['near_seams']))
            if m['near_nearmiss'] > b['near_nearmiss']:
                fails.append(n); print('FAIL %s: %d broken-chain near-misses > baseline %d'
                                       % (n, m['near_nearmiss'], b['near_nearmiss']))
    print('reef density: %s' % ('ALL PASS' if not fails else 'FAIL: ' + ', '.join(sorted(set(fails)))))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
