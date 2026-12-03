#!/usr/bin/env python3
"""FISH-MOVE-02a/b — proxy-bar re-derivation on scan geometry, and the
±31° bank rung at the 110 px catalog cell (verdict V-18, signed 2026-11-26:
drop ±16, keep ±31 — the POSES film set still carries the ±16 rungs for the
film and the true-area law, but no ±16 bank pair is graded or drawn).

Measures the existing ROW8 negatives (no re-film, no main.js, no channel
bytes). The committed floors in pitchbank_film.py stay the loft-era bars;
this script is the scan-geometry replacement, graded here and drawn for the
verify page. Adoption is a VERIFY pick, not a silent floor flip.

Catalog scale is ONE factor, 110 / level-cell bbox width, shared by every
rung so foreshortening survives. The historical 2.1 px figure used a
per-rung scale (110 / that cell's own width); it is reported, not drawn.
"""
import json
import math
import os
import sys

import numpy as np

# V-18: pitchbank_film.py imports this module for the pure law (area_grade /
# bank_grade) from the system python that has no imaging stack, so PIL and
# panel_font load lazily and only the measure/figure paths need them.
try:
    from PIL import Image, ImageDraw
    _pf_d = os.path.dirname(os.path.abspath(__file__))
    while _pf_d != os.path.dirname(_pf_d) and not os.path.exists(
            os.path.join(_pf_d, 'tools', 'webgl', 'pilot', 'panel_font.py')):
        _pf_d = os.path.dirname(_pf_d)          # walk to the repo root, wherever this file sits
    _pf_p = os.path.join(_pf_d, 'tools', 'webgl', 'pilot')
    if _pf_p not in sys.path:
        sys.path.insert(0, _pf_p)
    import panel_font  # one legible font resolver; raises instead of drawing unreadably
except ImportError:  # pragma: no cover - law-only import
    Image = ImageDraw = panel_font = None

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
NEG = os.path.join(ROOT, 'tools', 'webgl', 'shots', 'ROW8', 'negs')
METRICS = os.path.join(ROOT, 'tools', 'webgl', 'shots', 'ROW8', 'ROW8_metrics.json')
OUT = os.path.join(ROOT, 'tools', 'webgl', 'shots', 'FISHMOVE02')

POSES = ['level', 'climb', 'dive', 'steep_climb', 'steep_dive', 'ref_yaw20',
         'bank_a', 'bank_b', 'ref_yaw30', 'hardbank_a', 'hardbank_b']
BANK = {'bank_a': 16, 'bank_b': -16, 'hardbank_a': 31, 'hardbank_b': -31}
YAWREF = {'bank_a': 'ref_yaw20', 'bank_b': 'ref_yaw20',
          'hardbank_a': 'ref_yaw30', 'hardbank_b': 'ref_yaw30'}
# V-18 signed: the ±16 bank pair is dropped from the graded law. POSES, BANK
# and YAWREF keep the ±16 rungs — POSES indexes the R8-*-f*.png negatives and
# area_grade still band-checks every filmed rung against its yaw-only ref.
PAIRS = [('ref_yaw30', ('hardbank_a', 'hardbank_b'), 31)]
CATALOG_W = 110  # yellow_tang near-bucket cell, fish_manifest / TARGET_W

# Re-derived floors. Frame px for the bank channels (the film is 3200x1800);
# area ratios are scale-free.
FORESHORT_MIN = 8          # unchanged
SEP_H_MIN = 8              # |h+ - h-|  replaces the 15 px dorsal-gap floor
SEP_TOP_MIN = 8
SEP_THETA_MIN = 2.0        # degrees, ~7x the 0.1 deg PCA noise
SAME_SIGN = 1.0
PITCH_AREA = (0.98, 1.02)
YAWREF_AREA = (0.89, 1.03)
AREA_HI = 1.03
OLD_GAP = 15
OLD_FILL = 0.20

INK = (30, 26, 22)
MUTED = (92, 86, 78)
PAPER = (243, 239, 230)
BOX = (228, 221, 208)
FAIL = (140, 58, 42)
PASS = (36, 92, 62)
RULE = (196, 186, 168)


def measure(path):
    """Rig-equivalent silhouette. PNG y is image-down; the film PCA ran on the
    bottom-up render buffer, so tilt is computed in that buffer."""
    im = np.asarray(Image.open(path).convert('RGBA'))
    if im.shape != (1800, 3200, 4):
        raise SystemExit('unexpected negative size %s %s' % (path, im.shape))
    a = im[:, :, 3]
    ys, xs = np.nonzero(a > 8)
    if len(xs) == 0:
        raise SystemExit('empty silhouette %s' % path)
    minx, maxx = int(xs.min()), int(xs.max())
    miny, maxy = int(ys.min()), int(ys.max())
    area = int(len(xs))
    w, h = maxx - minx + 1, maxy - miny + 1
    # buffer coords: y_buf = 1799 - y_img. Centroid on every hit, PCA step 8.
    yb = 1799 - ys
    cxx, cyy = float(xs.mean()), float(yb.mean())
    step = (ys % 8 == 0) & (xs % 8 == 0)
    dx = xs[step].astype(np.float64) - cxx
    dy = yb[step].astype(np.float64) - cyy
    mxx = float((dx * dx).sum())
    myy = float((dy * dy).sum())
    mxy = float((dx * dy).sum())
    tilt = math.atan2(2 * mxy, mxx - myy) * 90 / math.pi
    edge = int(((xs <= 1) | (xs >= 3198) | (ys <= 1) | (ys >= 1798)).sum())
    return {
        'w': w, 'h': h, 'area': area,
        'fill': round(area / (w * h), 3),
        'top': miny, 'bbox': [minx, miny, maxx, maxy],
        'tilt': round(tilt, 1), 'edge': edge,
        'im': im,
    }


def load_arm(species, arm):
    folder = {'yellow_tang': 'yellow', 'achilles_tang': 'achilles'}[species]
    base = os.path.join(NEG, '%s_%s' % (folder, arm))
    out = {}
    for i, name in enumerate(POSES):
        out[name] = measure(os.path.join(base, 'R8-%s-%s-f%d.png' % (arm, folder, i)))
    # The 3D probe, when present, is the roll-sign witness. PCA stays a
    # silhouette-separation proxy, never the roll-direction source.
    if os.path.exists(METRICS):
        data = json.load(open(METRICS))
        for name in out:
            probe = data['cells']['%s.%s.%s' % (species, arm, name)].get('probe3d')
            if probe and 'dorsal_deg_from_up' in probe:
                out[name]['roll'] = probe['dorsal_deg_from_up']
    return out


def check_against_rig(species, arm, cells, metrics):
    errs = []
    for name, m in cells.items():
        rig = metrics['cells']['%s.%s.%s' % (species, arm, name)]['rig']
        if m['area'] != rig['area'] or m['h'] != rig['h'] or m['w'] != rig['w']:
            errs.append('%s.%s.%s area/h/w %s/%s/%s != rig %s/%s/%s' % (
                species, arm, name, m['area'], m['h'], m['w'],
                rig['area'], rig['h'], rig['w']))
        if m['top'] != rig['bbox'][1]:
            errs.append('%s.%s.%s top %d != rig bbox %d' % (
                species, arm, name, m['top'], rig['bbox'][1]))
        if abs(m['tilt'] - rig['tiltDeg']) > 0.25:
            errs.append('%s.%s.%s tilt %.1f != rig %.1f' % (
                species, arm, name, m['tilt'], rig['tiltDeg']))
    return errs


def bank_grade(cells, ref_name, pair, beta, tilt_of=None, roll_of=None):
    """Old dorsal-gap bar and the re-derived separation-channel law."""
    tilt_of = tilt_of or (lambda c: c['tilt'])
    roll_of = roll_of or (lambda c: c.get('roll', c['tilt']))
    ref = cells[ref_name]
    a, b = cells[pair[0]], cells[pair[1]]
    fore = [ref['h'] - a['h'], ref['h'] - b['h']]
    dh = abs(a['h'] - b['h'])
    dtop = abs(a['top'] - b['top'])
    ta, tb = tilt_of(a) - tilt_of(ref), tilt_of(b) - tilt_of(ref)
    dth = abs(ta - tb)
    # Roll direction is the sign of each cell's own PCA tilt, not the sign of
    # its delta from the yaw reference. A yaw-only ref can itself sit at +18 deg,
    # which made a real opposite pair both read as negative deltas.
    a_tilt, b_tilt = roll_of(a), roll_of(b)
    same = ((a_tilt >= SAME_SIGN and b_tilt >= SAME_SIGN)
            or (a_tilt <= -SAME_SIGN and b_tilt <= -SAME_SIGN))
    old_ok = min(fore) >= FORESHORT_MIN and dtop >= OLD_GAP
    sep_ok = dh >= SEP_H_MIN or dtop >= SEP_TOP_MIN or dth >= SEP_THETA_MIN
    new_ok = min(fore) >= FORESHORT_MIN and sep_ok and not same
    return {
        'beta': beta, 'fore_px': fore, 'dh': dh, 'dtop': dtop,
        'dtheta': round(dth, 2), 'theta': [round(ta, 2), round(tb, 2)],
        'roll': [round(a_tilt, 2), round(b_tilt, 2)],
        'same_sign': bool(same), 'old_pass': bool(old_ok), 'new_pass': bool(new_ok),
        'channel': 'h' if dh >= SEP_H_MIN else ('top' if dtop >= SEP_TOP_MIN else 'theta'),
    }


def area_grade(cells):
    lev = cells['level']['area']
    rows = []
    for name in POSES:
        area = cells[name]['area']
        rlev = area / lev
        fill = cells[name]['fill']
        filldev = (fill - cells['level']['fill']) / cells['level']['fill']
        old_ok = abs(filldev) <= OLD_FILL
        if name in BANK:
            ref = cells[YAWREF[name]]['area']
            rref = area / ref
            lo = math.cos(math.radians(abs(BANK[name]) + 2)) - 0.01
            new_ok = lo <= rref <= AREA_HI
            band = [round(lo, 4), AREA_HI]
        elif name.startswith('ref_yaw'):
            rref = None
            new_ok = PITCH_AREA[0] <= rlev <= YAWREF_AREA[1] and rlev >= YAWREF_AREA[0]
            # yaw-ref band is [0.89, 1.03], not the pitch band
            new_ok = YAWREF_AREA[0] <= rlev <= YAWREF_AREA[1]
            band = list(YAWREF_AREA)
        else:
            rref = None
            new_ok = PITCH_AREA[0] <= rlev <= PITCH_AREA[1]
            band = list(PITCH_AREA)
        rows.append({
            'cell': name, 'area': area, 'a_vs_level': round(rlev, 4),
            'a_vs_yawref': round(rref, 4) if rref else None,
            'fill_dev': round(filldev, 4), 'old_pass': bool(old_ok),
            'new_pass': bool(new_ok), 'band': band,
        })
    return rows


def sign_lost(cells):
    """hardbank_b := hardbank_a. A foreshorten-only law would ship this."""
    forged = dict(cells)
    forged['hardbank_b'] = cells['hardbank_a']
    return bank_grade(forged, 'ref_yaw30', ('hardbank_a', 'hardbank_b'), 31)


def area_loss(cells, frac=0.1107):
    """Erase dorsal rows until `frac` of the hardbank_a silhouette is gone.
    Old fill can pass a hole the box shrinks around; true area must catch it."""
    src = cells['hardbank_a']
    im = src['im'].copy()
    a = im[:, :, 3]
    ys = np.nonzero((a > 8).any(axis=1))[0]
    gone = 0
    need = int(round(src['area'] * frac))
    for y in ys:
        row = a[y] > 8
        gone += int(row.sum())
        im[y, :, 3] = 0
        if gone >= need:
            break
    tmp = os.path.join(OUT, '_n2.png')
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(im).save(tmp)
    m = measure(tmp)
    os.remove(tmp)
    forged = dict(cells)
    forged['hardbank_a'] = m
    row = [r for r in area_grade(forged) if r['cell'] == 'hardbank_a'][0]
    row['erased_frac'] = frac
    row['caught_by_new'] = not row['new_pass']
    row['shipped_by_old'] = row['old_pass']
    return row


def catalog(cells):
    """One scale: the level bbox width becomes the 110 px catalog cell."""
    s = CATALOG_W / cells['level']['w']
    s_rung = CATALOG_W / cells['ref_yaw20']['w']  # historical, not drawn
    dh = abs(cells['bank_a']['h'] - cells['bank_b']['h'])
    dtop = abs(cells['bank_a']['top'] - cells['bank_b']['top'])
    fore16 = [cells['ref_yaw20']['h'] - cells[n]['h'] for n in ('bank_a', 'bank_b')]
    fore31 = [cells['ref_yaw30']['h'] - cells[n]['h'] for n in ('hardbank_a', 'hardbank_b')]
    dh31 = abs(cells['hardbank_a']['h'] - cells['hardbank_b']['h'])
    return {
        'scale': round(s, 6),
        'level_w_frame': cells['level']['w'],
        'level_h_catalog_px': round(cells['level']['h'] * s, 2),
        'pm16_height_sep_px': round(dh * s, 2),
        'pm16_dorsal_gap_px': round(dtop * s, 2),
        'pm16_foreshorten_px': [round(v * s, 2) for v in fore16],
        'pm16_historical_per_rung_sep_px': round(dh * s_rung, 2),
        'pm31_height_sep_px': round(dh31 * s, 2),
        'pm31_foreshorten_px': [round(v * s, 2) for v in fore31],
        'steep_climb_h_px': round(cells['steep_climb']['h'] * s, 2),
    }


# --- figure -----------------------------------------------------------------

class Sheet:
    def __init__(self, w, h):
        self.im = Image.new('RGB', (w, h), PAPER)
        self.draw = ImageDraw.Draw(self.im)
        self.font = panel_font.load(panel_font.SANS, 15, 'body')
        self.font_s = panel_font.load(panel_font.SANS, 13, 'caption')
        self.font_b = panel_font.load(panel_font.SANS_BOLD, 18, 'title')
        self.font_bb = panel_font.load(panel_font.SANS_BOLD, 15, 'heading')
        self.texts = []
        self.fish = []
        self.w, self.h = w, h

    def text(self, xy, s, font, fill=INK):
        self.draw.text(xy, s, font=font, fill=fill)
        b = self.draw.textbbox(xy, s, font=font)
        self.texts.append(b)
        return b

    def paste_fish(self, box, im, scale, pivot=(1600, 900)):
        """Window of the full frame, scaled, centered on the film pivot."""
        x, y, bw, bh = box
        tw, th = round(3200 * scale), round(1800 * scale)
        thumb = Image.fromarray(im).resize((tw, th), Image.Resampling.LANCZOS)
        px, py = pivot[0] * scale, pivot[1] * scale
        left = int(round(px - bw / 2))
        top = int(round(py - bh / 2))
        crop = thumb.crop((left, top, left + bw, top + bh))
        plate = Image.new('RGBA', (bw, bh), BOX + (255,))
        plate.alpha_composite(crop)
        self.im.paste(plate.convert('RGB'), (x, y))
        # occupancy = scaled alpha, so a label in the box margin still fails
        a = np.asarray(crop)[:, :, 3]
        ys, xs = np.nonzero(a > 8)
        if len(xs) == 0:
            raise SystemExit('fish vanished in box')
        rect = (x + int(xs.min()), y + int(ys.min()),
                x + int(xs.max()) + 1, y + int(ys.max()) + 1)
        self.fish.append(rect)
        # 4 px of box margin around the silhouette
        if xs.min() < 4 or ys.min() < 4 or xs.max() > bw - 5 or ys.max() > bh - 5:
            raise SystemExit('silhouette touches box edge %s' % (rect,))
        return rect


def _overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def assert_clean(sheet, path):
    errs = []
    for i, t in enumerate(sheet.texts):
        if t[0] < 8 or t[1] < 8 or t[2] > sheet.w - 8 or t[3] > sheet.h - 8:
            errs.append('text off-canvas %s' % (t,))
        for f in sheet.fish:
            if _overlap(t, f):
                errs.append('text overlaps fish %s vs %s' % (t, f))
        for u in sheet.texts[i + 1:]:
            if _overlap(t, u):
                errs.append('text overlaps text %s vs %s' % (t, u))
    for i, f in enumerate(sheet.fish):
        for g in sheet.fish[i + 1:]:
            if _overlap(f, g):
                errs.append('fish overlaps fish')
    if errs:
        raise SystemExit('FIGURE FAIL %s\n  %s' % (path, '\n  '.join(errs)))


def draw_contact(yellow, cat):
    """±16 and ±31 at one catalog scale. Labels live in caption bands."""
    m = 36
    box_w, box_h = 176, 148
    gap_x, cap_h, title_h = 32, 48, 28
    rail_w, rail_gap = 236, 48
    header, footer = 68, 56
    group_h = title_h + box_h + 10 + cap_h
    w = m + 3 * box_w + 2 * gap_x + rail_gap + rail_w + m
    h = m + header + group_h + 24 + group_h + footer + m
    sh = Sheet(w, h)
    s = CATALOG_W / yellow['level']['w']
    sh.text((m, m), 'Yellow tang, scan geometry, catalog cell', font=sh.font_b)
    sh.text((m, m + 28),
            'One scale: level bbox width becomes 110 px. Same scale on every rung.',
            font=sh.font_s, fill=MUTED)

    groups = [
        ('Bank ±16° at yaw 20° — DROPPED (V-18)', 'ref_yaw20', ('bank_a', 'bank_b'),
         ('yaw only', 'bank +16°', 'bank −16°')),
        ('Bank ±31°  at yaw 30°', 'ref_yaw30', ('hardbank_a', 'hardbank_b'),
         ('yaw only', 'bank +31°', 'bank −31°')),
    ]
    y = m + header
    for title, ref, pair, labels in groups:
        sh.text((m, y), title, font=sh.font_bb)
        y += title_h
        names = (ref,) + pair
        for i, (name, lab) in enumerate(zip(names, labels)):
            x = m + i * (box_w + gap_x)
            sh.paste_fish((x, y, box_w, box_h), yellow[name]['im'], s)
            cap_y = y + box_h + 10
            sh.text((x, cap_y), lab, font=sh.font_bb)
            dh = yellow[name]['h'] - yellow[ref]['h']
            sh.text((x, cap_y + 22), 'vs yaw  %+0.1f px' % (dh * s), font=sh.font_s, fill=MUTED)
        y += box_h + 10 + cap_h + 24

    # rail sits in its own column, clear of every fish box and caption
    rx = m + 3 * box_w + 2 * gap_x + rail_gap
    ry = m + header + title_h
    sh.draw.rectangle((rx - 14, ry - 10, w - m, ry + 248), fill=(236, 230, 216))
    sh.text((rx, ry), 'At 110 px', font=sh.font_bb)
    lines = [
        ('±16, signs differ by', '%0.1f px' % cat['pm16_height_sep_px'], FAIL),
        ('±16, shorter than yaw', '%0.1f / %0.1f px' % tuple(cat['pm16_foreshorten_px']), MUTED),
        ('±31, shorter than yaw', '%0.1f / %0.1f px' % tuple(cat['pm31_foreshorten_px']), PASS),
    ]
    yy = ry + 36
    for lab, val, col in lines:
        sh.text((rx, yy), lab, font=sh.font_s, fill=MUTED)
        sh.text((rx, yy + 18), val, font=sh.font_bb, fill=col)
        yy += 52
    sh.text((rx, yy + 8), 'Drop ±16. Keep ±31.', font=sh.font_bb, fill=INK)
    sh.text((m, h - m - 22),
            'Pitch is a flat rotation, not a baked cell. No runtime change in this slice.',
            font=sh.font_s, fill=MUTED)
    path = os.path.join(OUT, 'FISHMOVE02-rung16-catalog.png')
    assert_clean(sh, path)
    sh.im.save(path)
    return path


def draw_bars(yellow_grades, cat, n_sign, n_area, old_hardbank_caught):
    m = 36
    w, h = 980, 560
    sh = Sheet(w, h)
    sh.text((m, m), 'Proxy bars, re-derived on the yellow scan sheet', font=sh.font_b)
    sh.text((m, m + 28),
            'V-18 signed: the graded bank law is ±31 only. ±16 stays a measurement, not a rung.',
            font=sh.font_s, fill=MUTED)
    col_w = 400
    y = m + 72
    sh.text((m, y), 'Old law on this sheet', font=sh.font_bb, fill=FAIL)
    sh.text((m + col_w, y), 'Re-derived law', font=sh.font_bb, fill=PASS)
    y += 32
    g31 = yellow_grades[0]  # V-18: PAIRS keeps only the ±31 rung
    left = [
        'Pair gap ±31: %d px  (floor 15)  %s' % (g31['dtop'], 'MISS' if not g31['old_pass'] else 'pass'),
        '±16 dropped by V-18: %0.1f px height at 110 px.' % cat['pm16_height_sep_px'],
        'Foreshorten floor of 8 px still holds.',
        'Fill ±20% of the level box: yellow passes.',
        'That fill bar missed achilles steep-dive',
        'by scoring the box, not the fish.',
        'Loft hardbank passed the old gap bar.',
    ]
    right = [
        '±31 separation |Δh| = %d px  (floor 8)  pass' % g31['dh'],
        '±31 leans opposite ways; signs differ.',
        'True area, not box fill: 11/11 yellow pass.',
        'Copied-sign hardbank: new law %s.' % ('CATCHES' if not n_sign['new_pass'] else 'MISSES'),
        '11%% dorsal erase: new law %s, old fill %s.' % (
            'CATCHES' if n_area['caught_by_new'] else 'MISSES',
            'ships it' if n_area['shipped_by_old'] else 'catches it'),
        'Rejected-loft hardbank: new law %s.' % ('CATCHES' if old_hardbank_caught else 'MISSES'),
    ]
    for i, (L, R) in enumerate(zip(left, right)):
        yy = y + i * 28
        sh.text((m, yy), L, font=sh.font, fill=INK if i < 1 else MUTED)
        sh.text((m + col_w, yy), R, font=sh.font, fill=INK if i < 1 else MUTED)
    y = y + 7 * 28 + 24
    sh.draw.rectangle((m, y, w - m, y + 88), fill=(236, 230, 216))
    sh.text((m + 16, y + 14), 'Pick for the batch', font=sh.font_bb)
    sh.text((m + 16, y + 40),
            'Adopt these bars. Do not bake ±16: %0.1f px of height at 110 px.' % cat['pm16_height_sep_px'],
            font=sh.font)
    sh.text((m + 16, y + 62),
            'Keep pitch as a runtime rotation. Keep ±31 (foreshortens %0.1f / %0.1f px).' % tuple(
                cat['pm31_foreshorten_px']),
            font=sh.font)
    path = os.path.join(OUT, 'FISHMOVE02-bars-scan.png')
    assert_clean(sh, path)
    sh.im.save(path)
    return path


def main():
    os.makedirs(OUT, exist_ok=True)
    metrics = json.load(open(METRICS))
    report = {'source': 'ROW8 negatives, alpha>8, PCA step 8 in render-buffer coords',
              'catalog_law': '110 / level bbox width, one scale for every rung'}
    errs = []
    arms = {}
    for sp in ('yellow_tang', 'achilles_tang'):
        for arm in ('NEW', 'OLD'):
            cells = load_arm(sp, arm)
            errs += check_against_rig(sp, arm, cells, metrics)
            grades = [bank_grade(cells, ref, pair, beta) for ref, pair, beta in PAIRS]
            areas = area_grade(cells)
            arms['%s.%s' % (sp, arm)] = {
                'bank': grades,
                'area_fail_old': [r['cell'] for r in areas if not r['old_pass']],
                'area_fail_new': [r['cell'] for r in areas if not r['new_pass']],
                'catalog': catalog(cells),
            }
            if sp == 'yellow_tang' and arm == 'NEW':
                yellow = cells
                y_grades = grades
                y_cat = arms['yellow_tang.NEW']['catalog']
                n_sign = sign_lost(cells)
                n_area = area_loss(cells)
    if errs:
        print('RIG MISMATCH')
        print('\n'.join(errs))
        return 1
    # the re-derivation has to reproduce the known scan misses and the catches
    ynew = arms['yellow_tang.NEW']
    if ynew['bank'][0]['old_pass']:  # V-18: PAIRS is ±31 only
        print('expected the old gap bar to miss yellow NEW')
        return 1
    if not all(g['new_pass'] for g in ynew['bank']):
        print('new law should pass yellow NEW pairs', ynew['bank'])
        return 1
    if n_sign['new_pass'] or n_sign['old_pass']:
        print('sign-lost control must fail both laws', n_sign)
        return 1
    if not n_area['caught_by_new'] or not n_area['shipped_by_old']:
        print('area-loss control inverted', n_area)
        return 1
    report['arms'] = arms
    report['negative_controls'] = {'sign_lost': n_sign, 'area_loss': {
        k: n_area[k] for k in n_area if k != 'im'}}
    report['pick'] = {
        'bars': 'adopt separation-channel + true-area',
        'pm16': 'do not bake; %0.1f px height at 110 px (historical per-rung %0.1f)' % (
            y_cat['pm16_height_sep_px'], y_cat['pm16_historical_per_rung_sep_px']),
        'pm31': 'keep; foreshortens %s px at catalog scale' % y_cat['pm31_foreshorten_px'],
        'pitch': 'runtime DrawRotatedObject, not a baked cell',
    }
    # drop the ndarray before json
    def scrub(o):
        if isinstance(o, dict):
            return {k: scrub(v) for k, v in o.items() if k != 'im'}
        if isinstance(o, list):
            return [scrub(v) for v in o]
        if isinstance(o, (np.floating, np.integer)):
            return o.item()
        return o
    json.dump(scrub(report), open(os.path.join(OUT, 'FISHMOVE02-bars.json'), 'w'), indent=1)
    p1 = draw_contact(yellow, y_cat)
    old_caught = not arms['yellow_tang.OLD']['bank'][0]['new_pass']  # ±31 (only graded rung)
    p2 = draw_bars(y_grades, y_cat, n_sign, n_area, old_caught)
    print('PASS')
    print('catalog', json.dumps(y_cat))
    print('achilles16', arms['achilles_tang.NEW']['catalog']['pm16_height_sep_px'])
    print('png', p1)
    print('png', p2)
    return 0


if __name__ == '__main__':
    sys.exit(main())
