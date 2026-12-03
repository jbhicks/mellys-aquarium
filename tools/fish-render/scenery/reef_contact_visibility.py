#!/usr/bin/env python3
"""reef_contact_visibility.py - do the REEF-05 neighbour-contact descriptors
(mid band 1 seam @ x=30, bg band 1 near-miss @ x=1118) leave a VISIBLE gap on
the runtime composite, or are they bare per-layer numbers? (2026-11-29, A duty;
replaces the seam_visibility.py that lived in the wiped /tmp/opencode.)

MEASURED RESULT (this tool, canonical sequence, evidence shots/REEF05R-contacts.json):
  * mid_reef seam IS real in the authoritative geometry (law seams 1 at [30];
    pair x=30 vs x=185, gap 6 px, 79 rows of mutual overlap) but on the
    composite it is INVISIBLE: 0 bare px across the whole span, worst row run
    0, rows_with_bare 0/79 - the gap columns always show other reef layers
    (bg behind mid). Per-layer descriptor, no visible referent - exactly the
    fg_left class closed by REEF-05R.
  * bg_reef: current canonical geometry has seams 0 / near-miss 0 / isolated 0 -
    the "far-band near-miss @ x=1118" does NOT reproduce; stale baseline text.
  * RNG law (bit three times this evening): the builders consume a shared
    seeded rng stream, so ANY script must replicate reef_density_probe.main()'s
    exact sequence - build AND measure each band in BANDS order, through ONE
    build_scene module instance (importlib under a second name silently
    duplicates it and measures a different reef: sig ab82d9f4.. != f86fcae4..,
    law near-miss 1 @15px != seam 1 @6px).

Law this applies: the REEF-05R closure showed the fg_left "155 px bare run" was
a per-layer DESCRIPTOR with no visible referent (union reef cover across the
span = 1.000, 0 px worst bare run on the static composite). A "seam" between
two masses in one band is only a visible defect if the gap columns between
them, inside their mutual y-overlap, stay uncovered by EVERY reef layer (bg
behind mid counts) on the composite the channel actually draws.

Method: builder geometry (same masks neighbour_overlap() judges - procedural,
no hero bakes needed), the contact pair found with the probe's own cityblock
law, and the coverage union composed from the SHIPPED layer PNGs + manifest
draw order, day composite luma for the crop. Report-only: writes
shots/REEF05R-contacts.json + a labelled crop per contact; never fails.
"""
import json
import os
import sys
import os as _pf_os, sys as _pf_sys
_pf_d = _pf_os.path.dirname(_pf_os.path.abspath(__file__))
while _pf_d != _pf_os.path.dirname(_pf_d) and not _pf_os.path.exists(
        _pf_os.path.join(_pf_d, "tools", "webgl", "pilot", "panel_font.py")):
    _pf_d = _pf_os.path.dirname(_pf_d)   # walk up to the repo root, wherever this file sits
_pf_sys.path.insert(0, _pf_os.path.join(_pf_d, "tools", "webgl", "pilot"))
import panel_font  # one legible font resolver; raises instead of drawing unreadably


import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
# SINGLE plain import, exactly like `python tools/fish-render/scenery/
# reef_density_probe.py` does. Loading this file under a second module name
# via importlib gives a duplicate build_scene module with its own rng stream,
# and the builders then place a DIFFERENT reef than the CLI measures (caught
# 2026-11-29: phantom `near-miss 1 @15px` vs the authoritative seam @ x=30).
import reef_density_probe as R  # noqa: E402
SCENE = R.SCENE
man = json.load(open(os.path.join(SCENE, 'manifest.json')))
W, H = man['screen']  # [w, h], exactly what the probe's candidate mode composites into
REEF = ['bg_reef', 'mid_reef', 'fg_left', 'fg_right']
ALPHA = 8  # same content floor as the probe's candidate mode


def cover_union():
    """Screen-space bool canvas: any reef layer has material (alpha > floor)."""
    U = np.zeros((H, W), bool)
    for nm in REEF:
        x, y, a = R._layer_rgba(SCENE, man, nm)
        hh, ww = min(a.shape[0], H - y), min(a.shape[1], W - x)
        U[y:y + hh, x:x + ww] |= a[:hh, :ww, 3] > ALPHA
    return U


def contact_pairs(lay):
    """(mass_i, mass_j, gap_px) for every element whose best reach is a seam or
    near-miss, using the probe's cityblock law (same distance, same floors).
    Per-element best, like neighbour_overlap counts - NOT mutual-best-only, or
    one-sided seams are silently dropped (caught 2026-11-29 vs the authoritative
    `mid seams 1` builder-mode line)."""
    from scipy import ndimage  # noqa: F401  (mirrors neighbour_overlap imports)
    masses = [it for it in sorted(lay.items, key=lambda it: it['x'])
              if it['h'] >= R.MIN_CLUMP_H and it['mask'] is not None and it['mask'].any()]
    masks = [R.placed_mask(it, lay) for it in masses]
    out, seen = [], set()
    for i, a in enumerate(masses):
        ma = masks[i]
        if ma is None or not ma.any():
            continue
        dt = R._cityblock_dt(~ma)
        best, bj = None, None
        for j, (b, mb) in enumerate(zip(masses, masks)):
            if j == i or mb is None or not mb.any():
                continue
            if min(a['y'] + a['h'], b['y'] + b['h']) - max(a['y'], b['y']) <= 0:
                continue
            d = int(dt[mb].min())
            if d == 0:
                best = 0
                break                       # intersects: healthy, not a contact defect
            if best is None or d < best:
                best, bj = d, j
        if best is not None and 0 < best <= R.NEAR_PX:
            key = frozenset((i, bj))
            if key not in seen:
                seen.add(key)
                out.append((a, masses[bj], best, masks[i], masks[bj]))
    return out


def measure_contact(pa, pb, gap, ma, mb, lay, U):
    """Per row inside the mutual y-overlap, the columns strictly between the two
    silhouettes; count those the composite leaves uncovered by every reef layer."""
    y0, y1 = int(max(pa['y'], pb['y'])), int(min(pa['y'] + pa['h'], pb['y'] + pb['h']))
    a_left = (pa['x'] + pa['w'] / 2.0) <= (pb['x'] + pb['w'] / 2.0)
    ml, mr = (ma, mb) if a_left else (mb, ma)
    bare_total, worst_run, rows_nonzero, xs = 0, 0, 0, []
    for sy in range(y0, y1):
        r = sy - lay.oy
        if r < 0 or r >= lay.h:
            continue
        row_l = np.nonzero(ml[r])[0]
        row_r = np.nonzero(mr[r])[0]
        if len(row_l) == 0 or len(row_r) == 0:
            continue
        g0, g1 = row_l.max() + 1, row_r.min()
        if g1 <= g0:
            continue
        bare = ~U[sy, g0:g1] if sy < H else np.ones(g1 - g0, bool)
        n = int(bare.sum())
        if n:
            rows_nonzero += 1
            xs.append((sy, int(g0), int(g1)))
        bare_total += n
        run = 0
        for b in bare:
            run = run + 1 if b else 0
            worst_run = max(worst_run, run)
    bbox = (min(int(p['x']) for p in (pa, pb)), y0,
            max(int(p['x'] + p['w']) for p in (pa, pb)), y1)
    return dict(gap_px=gap, y_overlap=int(y1 - y0), bare_px=bare_total,
                worst_row_bare_run=worst_run, rows_with_bare=rows_nonzero,
                pair_x=[int(pa['x']), int(pb['x'])], screen_bbox=[int(v) for v in bbox],
                first_rows=xs[:4])


def crop(cv_path, bbox, title, extra_below=None):
    x0, y0, x1, y1 = bbox
    x0, y0 = max(0, x0 - 30), max(0, y0 - 20)
    x1, y1 = min(W, x1 + 30), min(H, y1 + 20)
    lum = R._cand_composite(SCENE, man, W, H)
    arr = np.clip(lum, 0, 255).astype(np.uint8)
    from PIL import ImageOps
    im = ImageOps.equalize(Image.fromarray(arr[y0:y1, x0:x1]))
    sc = max(1, 460 // max(1, im.width))
    im = im.resize((im.width * sc, im.height * sc), Image.NEAREST)
    out = Image.new('RGB', (im.width, im.height + 22), (12, 26, 32))
    out.paste(im.convert('RGB'), (0, 0))
    ImageDraw.Draw(out).text((4, im.height + 4), title, fill=(240, 200, 120),
                             font=panel_font.load(panel_font.SANS, 15, "label"))
    out.save(cv_path)
    return cv_path, sc


def main():
    rep = {'tool': 'reef_contact_visibility.py', 'mode': 'READ-ONLY report-only'}
    U = cover_union()
    out_dir = os.path.join(ROOT, 'tools', 'webgl', 'shots')
    # CANONICAL BUILD SEQUENCE (law learned 2026-11-29 the hard way): building
    # bands without running measure() between them — or out of BANDS order —
    # advances the shared rng stream differently and measures a DIFFERENT reef
    # (mid sig ab82d9f4.. vs the authoritative f10c897a..; the law itself
    # disagrees: near-miss vs seam). reef_density_probe.main() builds AND
    # measures each band in order; replicate that sequence exactly.
    top = R.sand_top()
    bands = {}
    for nm, fn in R.BANDS:
        bands[nm] = fn()
        R.measure(bands[nm], top)
    for nm in ('mid_reef', 'bg_reef'):
        lay = bands[nm]
        law = R.neighbour_overlap(lay)
        print('%-9s authoritative law this process: seams %d near-miss %d at %s'
              % (nm, law['near_seams'], law['near_nearmiss'], law['near_seam_at']))
        rep[nm + '_law'] = {k: law[k] for k in
                            ('near_seams', 'near_nearmiss', 'near_seam_at', 'near_min')}
        pairs = contact_pairs(lay)
        rows = []
        for k, (pa, pb, gap, ma, mb) in enumerate(pairs):
            m = measure_contact(pa, pb, gap, ma, mb, lay, U)
            cls = 'seam' if gap <= R.SEAM_PX else 'near-miss'
            png = os.path.join(out_dir, 'REEF05R-contact-%s-%d.png' % (nm.split('_')[0], k))
            crop(png, m['screen_bbox'], '%s %s @ x=%d/%d gap %dpx - bare px on composite: %d (law: seam must not increase)'
                % (nm, cls, m['pair_x'][0], m['pair_x'][1], gap, m['bare_px']))
            m['class'] = cls
            m['crop'] = os.path.basename(png)
            rows.append(m)
            print('%-9s %s pair x=%s gap %d px -> composite BARE %d px, worst row run %d, rows %d/%d  %s'
                  % (nm, cls, m['pair_x'], gap, m['bare_px'], m['worst_row_bare_run'],
                     m['rows_with_bare'], m['y_overlap'], m['crop']))
        rep[nm] = dict(contacts=rows, n_seams_or_nearmiss=len(rows))
        if not rows:
            print('%-9s no seam/near-miss pair reproduced (law counts changed?)' % nm)
    with open(os.path.join(out_dir, 'REEF05R-contacts.json'), 'w') as fh:
        json.dump(rep, fh, indent=1)
    print('wrote shots/REEF05R-contacts.json (report-only, exit 0)')
    sys.exit(0)


if __name__ == '__main__':
    main()
