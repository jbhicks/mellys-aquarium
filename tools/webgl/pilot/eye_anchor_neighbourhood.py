#!/usr/bin/env python3
"""eye_anchor_neighbourhood.py - REPORT ONLY: what does the strict eye law actually see around the
spot the human nominated?

Promoted 2026-12-03 from the orchestrator's throwaway `tmp/gc_eye_neighbourhood.py`, which asked:
the human (slot B walk, on the zoomed head-on sprite) said green_chromis's REAL eye is at [210, 132]
and that the loose rule's old PASS anchor [166, 28] is the dorsal fin tip. The strict law records
NO_LEGAL_SPOT with near_legal = [166, 28] (the fin). So: is the nominated spot a real eye the law
refuses (art gap or search gap), or is it off the pupil by a few pixels?

WHY THE OUTPUT IS ADMISSIBLE EVIDENCE: it is attestation-first. Before it measures a single
nominated point it REPLAYS the published fleet record (the near-legal / disc anchor of the judged
species, at the record's own radius, through the probe's own helpers) and hard-errors on any
divergence - a report that cannot reproduce the record it cites is not evidence. Faithfulness: the
numbers come from the probe's own split_cells/lum/arc_fraction/ring_fill_map and
eye_verdict_at_anchor.full_law, never a paraphrase.

Nothing here gates anything; no art is touched. Writes only tools/webgl/shots/EYE-ANCHOR/.

Coordinates: measured px in the probe's OWN space - the 6x (UP) NEAREST upscale of the judged
head-on cell, frame origin top-left - the same space every record in the snapshot uses
(measure.near_legal.pos, measure.disc.pos).

Usage:
  .venv/bin/python tools/webgl/pilot/eye_anchor_neighbourhood.py --species green_chromis --point 210,132
  .venv/bin/python tools/webgl/pilot/eye_anchor_neighbourhood.py --species green_chromis --point 210,132 --radius 4
  .venv/bin/python tools/webgl/pilot/eye_anchor_neighbourhood.py --anchors batch.json   # list of
      # {"species": "...", "point": [x, y], "label": "..."} - a batch of human answers, one sitting
  .venv/bin/python tools/webgl/pilot/eye_anchor_neighbourhood.py --selftest
Writes tools/webgl/shots/EYE-ANCHOR/anchor_neighbourhood.txt and .png (one panel per anchor:
the judged cell NEAREST-upscaled and integer-zoomed, RED circle = the nominated point, BLUE circle
= the published near_legal spot, WHITE cross = darkest in-window pixel, caption carries the numbers).
"""
import argparse
import copy
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
OUT_DIR = os.path.join(ROOT, 'tools', 'webgl', 'shots', 'EYE-ANCHOR')
RADII = (3, 4, 5, 6, 7)          # the radius ladder the law would try at a nominated point
DARKEST_HALF = 24                # +/- 24 measured px around the anchor (the throwaway's window)
SCAN_HALF = 40                   # legality-scan window, measured px
ATTEST_TOL = 0.02                # same tolerance the throwaway and eye_verdict_at_anchor use


def _load(name, fname):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


sys.path.insert(0, HERE)
import panel_font  # noqa: E402  one legible font resolver; raises instead of drawing unreadably

erp = _load('erp', 'eye_readability_probe.py')
evaa = _load('evaa', 'eye_verdict_at_anchor.py')


# ----------------------------------------------------------------------------- measurement core
def at(L, M, cy, cx, r, Hm):
    """Full law + bg_in_ring at one anchor, all from the probe's own helpers."""
    d = evaa.full_law(L, M, cy, cx, r, Hm)
    d['bg'] = round(max(0.0, 1.0 - float(erp.ring_fill_map(M, r)[cy, cx])), 3)
    d['pos'] = [int(cx), int(cy)]
    d['r'] = int(r)
    return d


def resolve_key(snap_species, species):
    if species in snap_species:
        return species
    if species + '_r' in snap_species:
        return species + '_r'
    raise SystemExit('species %r has no fleet record in the published snapshot - fix: pass a '
                     'catalog stem (e.g. green_chromis), or run %s --fleet first'
                     % (species, os.path.relpath(erp.__file__, ROOT)))


def load_anchor_frames(snap, key):
    """rec + the probe's own arrays for the judged head-on cell."""
    rec = snap['species'][key]
    if rec.get('head_on_cell') is None:
        raise SystemExit('the snapshot records no head-on cell for %s (class %s) - fix: this '
                         'instrument only reads fish the fleet lane judges a cell for'
                         % (key, rec.get('class')))
    cell = erp.split_cells(os.path.join(FISH, rec['sheet']))[rec['head_on_cell']]
    L, M = evaa.arrays(cell)
    return rec, cell, L, M


def content_box(M):
    ys, xs = np.where(M)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def validate_point(box, x, y, key):
    x0, y0, x1, y1 = box
    if not (x0 <= x <= x1 and y0 <= y <= y1):
        raise SystemExit('point [%d, %d] for %s is OUTSIDE the content box x %d-%d y %d-%d '
                         '(measured px, frame origin) - fix: pass --point X,Y inside that box, in '
                         'the probe\'s 6x measured space (see measure.near_legal.pos for the scale)'
                         % (x, y, key, x0, x1, y0, y1))


def attest(snap, key):
    """Replay the published record through the law; hard-error on divergence. Returns lines."""
    rec, _cell, L, M = load_anchor_frames(snap, key)
    m = rec.get('measure') or {}
    Hm = m['head_mean_luma']
    nl = m.get('near_legal')
    if nl:
        a = at(L, M, nl['pos'][1], nl['pos'][0], nl['r'], Hm)
        ok = (abs(a['arc'] - nl['arc']) < ATTEST_TOL
              and abs(a['bg'] - nl['bg_in_ring']) < ATTEST_TOL)
        line = ('ATTEST %s near_legal [%d,%d] r%d: arc %.3f (record %.3f)  bg %.3f (record %.3f)  '
                'segs %d  -> %s' % (key, nl['pos'][0], nl['pos'][1], nl['r'], a['arc'], nl['arc'],
                                    a['bg'], nl['bg_in_ring'], a['n_segments'],
                                    'faithful' if ok else 'DIVERGED'))
        if not ok:
            raise SystemExit(line + ' - replay does not reproduce the published record; nothing '
                             'below is evidence')
        return [line]
    dc = m.get('disc')
    if dc:
        a = at(L, M, dc['pos'][1], dc['pos'][0], dc['r'], Hm)
        want_segs = (m.get('eye_row') or {}).get('n_segments')
        ok = abs(a['arc'] - dc['arc']) < ATTEST_TOL and a['n_segments'] == want_segs
        line = ('ATTEST %s disc [%d,%d] r%d: arc %.3f (record %.3f)  segs %d (record %s)  -> %s'
                % (key, dc['pos'][0], dc['pos'][1], dc['r'], a['arc'], dc['arc'],
                   a['n_segments'], want_segs, 'faithful' if ok else 'DIVERGED'))
        if not ok:
            raise SystemExit(line + ' - replay does not reproduce the published record; nothing '
                             'below is evidence')
        return [line]
    raise SystemExit('the published record for %s carries no near_legal and no disc to attest '
                     'against - fix: re-run %s --fleet and retry'
                     % (key, os.path.relpath(erp.__file__, ROOT)))


def darkest_in_window(L, M, x, y, half=DARKEST_HALF):
    """The darkest opaque pixel within +/- half measured px (the throwaway's structure probe)."""
    out = []
    for h in (half, 2 * half):
        y0, y1 = max(0, y - h), min(L.shape[0], y + h)
        x0, x1 = max(0, x - h), min(L.shape[1], x + h)
        win = L[y0:y1, x0:x1].copy()
        win[~M[y0:y1, x0:x1]] = 9e9
        iy, ix = np.unravel_index(np.argmin(win), win.shape)
        out.append({'pos': [int(x0 + ix), int(y0 + iy)], 'luma': round(float(win[iy, ix]), 1),
                    'half': int(h)})
    return out


def window_scan(L, M, Hm, x, y, r=4, stride=2):
    """How many spots in the neighbourhood the shipped law itself would call legal/PASS."""
    y0, y1 = max(r, y - SCAN_HALF), min(L.shape[0] - r, y + SCAN_HALF)
    x0, x1 = max(r, x - SCAN_HALF), min(L.shape[1] - r, x + SCAN_HALF)
    strict = passes = 0
    best = None
    for cy in range(y0, y1, stride):
        for cx in range(x0, x1, stride):
            d = at(L, M, cy, cx, r, Hm)
            if d['bg'] <= erp.RING_BG_MAX:
                strict += 1
            if d['verdict'] == 'PASS':
                passes += 1
            if best is None or d['arc'] > best['arc']:
                best = d
    return {'window': [x0, x1, y0, y1], 'r': int(r), 'strict': strict, 'passes': passes,
            'best': best}


def measure_anchor(snap, key, x, y, radii, label=None):
    rec, _cell, L, M = load_anchor_frames(snap, key)
    m = rec['measure']
    Hm = m['head_mean_luma']
    box = content_box(M)
    validate_point(box, x, y, key)
    rows = [at(L, M, y, x, r, Hm) for r in radii]
    nl = m.get('near_legal')
    return {'key': key, 'rec': rec, 'x': x, 'y': y, 'label': label, 'Hm': Hm,
            'content_wh': m['content_wh'], 'rows': rows,
            'near_legal': nl, 'class': rec.get('class'),
            'darkest': darkest_in_window(L, M, x, y),
            'scan': window_scan(L, M, Hm, x, y, r=rows[len(rows) // 2]['r'])}


# ----------------------------------------------------------------------------- report text
def law_header(snap):
    law = snap.get('law') or {}
    return [
        'law: RING_BG_MAX %.2f (whole-halo rule, VERIFY-50)   RING_BG_LOOSE_REF %.2f (retired '
        'reference)   UP %d   ALPHA %d   ARC_MIN %.2f   RING_HEAD_MIN %.2f'
        % (erp.RING_BG_MAX, erp.RING_BG_LOOSE_REF, erp.UP, erp.ALPHA, erp.ARC_MIN,
           erp.RING_HEAD_MIN),
        'source snapshot: %s  generated %s' % (os.path.relpath(erp.PUBLISHED_JSON, ROOT),
                                               snap.get('generated')),
        'source sheet law block: ring_bg_max %.2f  upscale %d (agreement enforced by load_fleet)'
        % (float(law.get('ring_bg_max', -1)), int(law.get('upscale', -1))),
    ]


def anchor_text(a):
    m = a['rec']['measure']
    out = ['', 'ANCHOR %s%s  %s  sheet %s cell %s  verdict %s'
           % (a['key'], ('  "%s"' % a['label']) if a['label'] else '',
              '[%d,%d]' % (a['x'], a['y']), a['rec']['sheet'], a['rec']['head_on_cell'],
              a['rec']['verdict']),
           '  head mean luma %.1f  content %dx%d  law band needed at r4: >= %.1f (RING_HEAD_MIN '
           '%.2f x head)' % (a['Hm'], m['content_wh'][0], m['content_wh'][1],
                             erp.RING_HEAD_MIN * a['Hm'], erp.RING_HEAD_MIN)]
    for d in a['rows']:
        out.append('  r=%d  core %6.1f  ring %6.1f  bg_in_ring %.3f  arc %.3f  segs %d  '
                   'thr %5.1f  verdict %s' % (d['r'], d['core'], d['ring'], d['bg'], d['arc'],
                                              d['n_segments'], d['thr'], d['verdict']))
    nl = a['near_legal']
    if nl:
        out.append('  published near_legal (the spot the loose bound found): pos [%d,%d] r%d  '
                   'arc %.3f  bg_in_ring %.3f' % (nl['pos'][0], nl['pos'][1], nl['r'], nl['arc'],
                                                  nl['bg_in_ring']))
    for dk in a['darkest']:
        out.append('  darkest opaque pixel within +/-%d px: [%d,%d] luma %.1f (dark law <= %.1f)'
                   % (dk['half'], dk['pos'][0], dk['pos'][1], dk['luma'],
                      erp.CORE_HEAD_MAX * a['Hm']))
    s = a['scan']
    out.append('  window x%d-%d y%d-%d at r=%d (every %dnd px): %d strict-legal (bg<=%.2f), '
               '%d full-law PASS' % (s['window'][0], s['window'][1], s['window'][2],
                                     s['window'][3], s['r'], 2, s['strict'], erp.RING_BG_MAX,
                                     s['passes']))
    b = s['best']
    if b:
        out.append('  best arc in window: %.3f at [%d,%d] (bg %.3f, segs %d, verdict %s)'
                   % (b['arc'], b['pos'][0], b['pos'][1], b['bg'], b['n_segments'],
                      b['verdict']))
    return out


# ----------------------------------------------------------------------------- PNG panel
def _zoom_and_crop(cell, pts):
    """Crop the cell (native px) around the union of marker points; return (crop RGB, box, Z).

    NEAREST upscale exactly as every verdict frame in this lane draws (the law scores NEAREST
    samples; an integer zoom keeps them square)."""
    h, w = cell.shape[:2]
    pad = 10
    xs = [p[0] / float(erp.UP) for p in pts]
    ys = [p[1] / float(erp.UP) for p in pts]
    cx0 = max(0, int(min(xs)) - pad)
    cx1 = min(w, int(max(xs)) + pad + 1)
    cy0 = max(0, int(min(ys)) - pad)
    cy1 = min(h, int(max(ys)) + pad + 1)
    cw, ch = cx1 - cx0, cy1 - cy0
    z = max(6, min(16, 480 // max(cw, ch)))
    im = Image.fromarray(cell[cy0:cy1, cx0:cx1]).convert('RGB').resize((cw * z, ch * z),
                                                                      Image.NEAREST)
    bg = Image.new('RGB', im.size, (16, 22, 28))
    alpha = Image.fromarray(cell[cy0:cy1, cx0:cx1, 3]).resize((cw * z, ch * z), Image.NEAREST)
    bg.paste(im, (0, 0), alpha)
    return bg, (cx0, cy0), z


def panel(a):
    """One evidence panel: zoomed neighbourhood of the judged cell + caption lines with numbers."""
    pts = [(a['x'], a['y'])]
    if a['near_legal']:
        pts.append(tuple(a['near_legal']['pos']))
    pts += [d['pos'] for d in a['darkest']]
    im, (ox, oy), z = _zoom_and_crop(
        erp.split_cells(os.path.join(FISH, a['rec']['sheet']))[a['rec']['head_on_cell']], pts)
    d = ImageDraw.Draw(im)

    def t(px, py):
        return ((px / float(erp.UP) - ox) * z, (py / float(erp.UP) - oy) * z)

    def circ(pos, r6, col):
        x, y = t(pos[0], pos[1])
        rr = max(5.0, r6 / float(erp.UP) * z)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=col, width=3)
        d.line([(x - 14, y), (x + 14, y)], fill=col, width=2)
        d.line([(x, y - 14), (x, y + 14)], fill=col, width=2)

    if a['near_legal']:
        circ(a['near_legal']['pos'], a['near_legal']['r'], (80, 160, 255))     # BLUE
    r_main = a['rows'][min(1, len(a['rows']) - 1)]['r']                        # r=4 when present
    circ([a['x'], a['y']], r_main, (255, 60, 60))                              # RED
    for dk in a['darkest']:                                                    # WHITE cross
        x, y = t(dk['pos'][0], dk['pos'][1])
        d.line([(x - 8, y - 8), (x + 8, y + 8)], fill=(240, 240, 240), width=2)
        d.line([(x - 8, y + 8), (x + 8, y - 8)], fill=(240, 240, 240), width=2)
        d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=(240, 240, 240))
    head = panel_font.load(panel_font.SANS_BOLD, 17, 'panel heading')
    body = panel_font.load(panel_font.SANS, 15, 'panel body')
    mono = panel_font.load(panel_font.MONO, 14, 'panel numbers')
    d4 = [row for row in a['rows'] if row['r'] == 4] or a['rows']
    r4 = d4[0]
    nl = a['near_legal']
    cap = [(head, '%s  %s  [%d,%d]%s' % (a['key'], a['rec']['sheet'], a['x'], a['y'],
                                         '  "%s"' % a['label'] if a['label'] else ''),
            (235, 240, 245)),
           (mono, 'RED r%d: core %.1f  ring %.1f  bg_in_ring %.3f  arc %.3f  band needed %.1f'
            % (r4['r'], r4['core'], r4['ring'], r4['bg'], r4['arc'],
               erp.RING_HEAD_MIN * a['Hm']), (255, 150, 140)),
           (mono, 'BLUE near_legal %s: arc %.3f  bg_in_ring %.3f'
            % (tuple(nl['pos']) if nl else '-', nl['arc'] if nl else -1,
               nl['bg_in_ring'] if nl else -1), (150, 200, 255)),
           (mono, 'WHITE x darkest +/-%dpx: [%d,%d] luma %.1f  |  window: %d strict, %d PASS'
            % (a['darkest'][0]['half'], a['darkest'][0]['pos'][0], a['darkest'][0]['pos'][1],
               a['darkest'][0]['luma'], a['scan']['strict'], a['scan']['passes']),
            (210, 218, 226))]
    return im, cap


def render_png(snap, anchors, path):
    title_f = panel_font.load(panel_font.SANS_BOLD, 19, 'title')
    body_f = panel_font.load(panel_font.SANS, 15, 'header body')
    probe = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    hdr = [(title_f, 'WHAT THE STRICT EYE LAW SEES AROUND THE HUMAN-ANCHORED SPOT',
            (255, 226, 120)),
           (body_f, law_header(snap)[0], (205, 216, 228)),
           (body_f, 'Snapshot %s (law agreement enforced at load).' % law_header(snap)[1]
            .split('source snapshot: ')[1], (140, 152, 166)),
           (body_f, 'NEAREST samples at the zoom shown - what the law scores. RED = the nominated '
                    'eye. BLUE = the published near_legal spot.', (90, 255, 140)),
           (body_f, 'WHITE x = darkest opaque pixel near the anchor. Crosses mark exact measured '
                    'points; circles the measured disc radius.', (210, 218, 226))]
    panels = [panel(a) for a in anchors]
    all_text = hdr + [ln for _, cap in panels for ln in cap]
    widest_txt = max(probe.textlength(t, font=f) for f, t, _ in all_text)
    widest_img = max(im.width for im, _ in panels)
    MARG, LEAD, IMG_PAD, PANEL_GAP = 16, 6, 10, 26
    w = int(max(widest_img, widest_txt) + 2 * MARG)
    h = MARG + sum(f.size + LEAD for f, _, _ in hdr) + 18
    for im, cap in panels:
        h += sum(f.size + LEAD for f, _, _ in cap) + IMG_PAD + im.height + PANEL_GAP
    sheet = Image.new('RGB', (w, int(h)), (16, 22, 28))
    d = ImageDraw.Draw(sheet)
    y = MARG
    for f, t_, col in hdr:
        d.text((MARG, y), t_, font=f, fill=col)
        y += f.size + LEAD
    y += 18
    for im, cap in panels:
        for f, t_, col in cap:
            d.text((MARG, y), t_, font=f, fill=col)
            y += f.size + LEAD
        y += IMG_PAD
        sheet.paste(im, (MARG, int(y)))
        y += im.height + PANEL_GAP
    over = [t[:42] for f, t, _ in all_text if probe.textlength(t, font=f) + MARG > sheet.width]
    if over:
        raise SystemExit('anchor_neighbourhood: %d caption line(s) wider than the %d px canvas, '
                         'e.g. %r' % (len(over), sheet.width, over[0]))
    sheet.save(path)
    return path


# ----------------------------------------------------------------------------- drivers
def run(anchors_spec, radii):
    snap = erp.load_fleet()
    lines = ['EYE ANCHOR NEIGHBOURHOOD - report only (gates nothing; measures %s)'
             % time.strftime('%Y-%m-%d %H:%M')]
    lines += law_header(snap)
    lines.append('')
    lines.append('ATTESTATION FIRST - the replay must match the published record or this file '
                 'refuses to report:')
    seen = set()
    for spec in anchors_spec:
        key = resolve_key(snap['species'], spec['species'])
        if key not in seen:
            seen.add(key)
            lines += attest(snap, key)
    measured = []
    for spec in anchors_spec:
        key = resolve_key(snap['species'], spec['species'])
        a = measure_anchor(snap, key, spec['point'][0], spec['point'][1], radii,
                           spec.get('label'))
        measured.append(a)
        lines += anchor_text(a)
    os.makedirs(OUT_DIR, exist_ok=True)
    txt = os.path.join(OUT_DIR, 'anchor_neighbourhood.txt')
    with open(txt, 'w') as fh:
        fh.write('\n'.join(lines) + '\n')
    png = render_png(snap, measured, os.path.join(OUT_DIR, 'anchor_neighbourhood.png'))
    print('\n'.join(lines))
    print('\nwrote %s\nwrote %s' % (txt, png))


# ----------------------------------------------------------------------------- selftest
def _synth(bright_band):
    """64x64 fully-opaque measured-space arrays: dark pupil at [32,32]; with `bright_band` also a
    bright annulus (a good eye), without it a flat darker patch (the green_chromis class)."""
    yy, xx = np.mgrid[:64, :64]
    cheb = np.maximum(np.abs(yy - 32), np.abs(xx - 32))
    L = np.full((64, 64), 70.0 if not bright_band else 120.0)
    L[(cheb >= 5) & (cheb <= 8)] = 235.0 if bright_band else L[(cheb >= 5) & (cheb <= 8)]
    L[cheb <= 4] = 15.0
    M = np.ones((64, 64), bool)
    return L, M


def run_selftest():
    results = []

    def control(name, cond, detail):
        results.append(bool(cond))
        print('CONTROL %s: %s  %s' % (name, 'PASS' if cond else 'FAIL', detail))

    # (a) the instrument CAN see a good eye: planted dark pupil with a bright band
    L, M = _synth(True)
    Hm = float(L.mean())
    a = at(L, M, 32, 32, 4, Hm)
    control('a planted pupil + bright band', a['arc'] >= erp.ARC_MIN,
            'planted arc %.3f >= ARC_MIN %.2f (core %.1f ring %.1f band 235)'
            % (a['arc'], erp.ARC_MIN, a['core'], a['ring']))

    # (b) planted pupil on a DARKER patch: no bright band, full silhouette -> the same signature
    # the green_chromis anchor shows; this distinguishes "halo-illegal" from "no bright band" and
    # is the control that would have caught the old contradictory NO_LEGAL_SPOT reason string.
    L, M = _synth(False)
    b = at(L, M, 32, 32, 4, float(L.mean()))
    control('b planted pupil on darker patch', b['bg'] == 0.000 and b['arc'] == 0.000,
            'planted bg_in_ring %.3f and arc %.3f (both must read 0.000)' % (b['bg'], b['arc']))

    # (c) a perturbed published record must HARD ERROR the attestation, not print a table
    snap = erp.load_fleet()
    key = resolve_key(snap['species'], 'green_chromis')
    tampered = copy.deepcopy(snap)
    orig = tampered['species'][key]['measure']['near_legal']['bg_in_ring']
    tampered['species'][key]['measure']['near_legal']['bg_in_ring'] = orig + 0.10
    try:
        attest(tampered, key)
        control('c perturbed record hard-errors', False,
                'planted bg_in_ring %.3f: attest() RETURNED instead of raising'
                % (orig + 0.10))
    except SystemExit as exc:
        hard = 'DIVERGED' in str(exc)
        control('c perturbed record hard-errors', hard,
                'planted bg_in_ring %.3f (record %.3f): hard error raised%s'
                % (orig + 0.10, orig, '' if hard else ' without the divergence word'))

    # (d) a point outside the content box is refused with a named fix
    rec, _cell, L, M = load_anchor_frames(snap, key)
    box = content_box(M)
    bad = [box[2] + 50, box[3] + 50]
    try:
        validate_point(box, bad[0], bad[1], key)
        control('d out-of-box point refused', False, 'point %s was ACCEPTED' % bad)
    except SystemExit as exc:
        named = 'content box' in str(exc) and 'fix' in str(exc)
        control('d out-of-box point refused', named,
                'point [%d,%d] outside box x %d-%d y %d-%d: %s'
                % (bad[0], bad[1], box[0], box[2], box[1], box[3],
                   'refused with a named fix' if named else 'refused without naming the fix'))

    n = sum(results)
    ok = n == len(results) == 4
    print('%s SELFTEST %s (%d/%d controls)'
          % ('ANCHOR-NEIGHBOURHOOD', 'PASS' if ok else 'FAIL', n, len(results)))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(
        description='Report-only neighbourhood read of the strict eye law at a human-nominated '
                    'anchor (attestation-first). Points are measured px in the probe\'s 6x space.')
    ap.add_argument('--species', help='catalog stem of the judged sheet, e.g. green_chromis')
    ap.add_argument('--point', help='X,Y measured px (frame origin), e.g. 210,132')
    ap.add_argument('--radius', type=int, default=None,
                    help='single radius (measured px); default runs the whole 3..7 ladder')
    ap.add_argument('--anchors', metavar='PATH',
                    help='JSON list of {"species": "...", "point": [x, y], "label": "..."} to '
                         'measure a batch of human answers in one sitting')
    ap.add_argument('--selftest', action='store_true',
                    help='run the four planted controls; exit 0 iff all pass')
    A = ap.parse_args()
    if A.selftest:
        sys.exit(run_selftest())
    specs = []
    if A.anchors:
        specs += json.load(open(A.anchors))
    if A.species and A.point:
        x, y = (int(v) for v in A.point.split(','))
        specs.append({'species': A.species, 'point': [x, y]})
    if not specs:
        ap.error('nothing to do: pass --species STEM --point X,Y and/or --anchors PATH '
                 '(see --selftest for the controls)')
    radii = (A.radius,) if A.radius else RADII
    run(specs, radii)


if __name__ == '__main__':
    main()
