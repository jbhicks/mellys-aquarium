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

FRAME MODES (V-50 follow-up, 2026-12-03: "ship 0.00, check green_chromis other frames before
touching art"). The judged head-on cell is one frame of the 5-cell turn2 arc; whether the strict
law can measure the eye may be a per-frame fact, so the same nominated point can be scored on one
explicit frame or on every frame of the sheet:
  ... --species green_chromis --point 210,132 --cell 0     # one frame (0..4), no SWEEP line
  ... --species green_chromis --point 210,132 --sweep      # all 5 frames + machine-readable answer
Each frame block reports: head mean luma DERIVED FROM THAT FRAME (the law's own formula,
measure_cell's L[M].mean()), the law's band demand (RING_HEAD_MIN x that head), the full-law score
at the nominated point (radius ladder), the halo-legal count (coverage, see the SWEEP note) and full-law PASS count in the
window, and the window's best arc. --sweep ENDS with exactly one machine-readable line:
  SWEEP <stem> point X,Y frames_with_full_law_pass=N frames_with_halo_legal_pixels=M
counted straight from the per-frame window fields printed above it: a frame counts toward
full_law_pass iff its window held >= 1 full-law PASS spot, and toward halo_legal_pixels iff its
window held >= 1 spot with bg_in_ring <= RING_BG_MAX. READ THAT SECOND COUNT CAREFULLY: it is a
coverage measure, not a tally of candidate eyes - plain interior body is halo-legal by definition,
which is exactly what control (f) plants and names. The literal is the answer - no interpretation
between the numbers and the verdict. Attestation-first still governs: the published record is
replayed BEFORE any frame is measured, and the judged cell's derived head luma must match the
record or the run hard-errors. Writes <stem>_cell<N> or <stem>_sweep .txt/.png in the same
EYE-ANCHOR dir (one panel per frame; RED = nominated point, WHITE cross = darkest in-window pixel).
"""
import argparse
import copy
import json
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
def at(L, M, cy, cx, r, Hm, rf=None):
    """Full law + bg_in_ring at one anchor, all from the probe's own helpers.

    `rf` may be a ring_fill_map(M, r) already computed (window_scan reuses one map for the whole
    window - identical bytes, just not recomputed ~1600 times)."""
    d = evaa.full_law(L, M, cy, cx, r, Hm)
    if rf is None:
        rf = erp.ring_fill_map(M, r)
    d['bg'] = round(max(0.0, 1.0 - float(rf[cy, cx])), 3)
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
    rf = erp.ring_fill_map(M, r)           # one map for the whole window (same values as per-point)
    strict = passes = 0
    best = None
    for cy in range(y0, y1, stride):
        for cx in range(x0, x1, stride):
            d = at(L, M, cy, cx, r, Hm, rf)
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


# ------------------------------------------------------------------------ frame (cell) measurement
# V-50 follow-up: the same nominated point scored on one explicit frame (--cell N) or on every
# frame of the sheet (--sweep). Every quantity still comes from the probe's own helpers and its own
# formulas; only the SOURCE cell changes, and Hm is re-derived per frame exactly as measure_cell
# derives head_mean_luma (float(L[M].mean())).
def sweep_stem(sheet):
    """The fleet stem of a sheet filename, built the way _fleet_measure does it: 'turn2_' prefix and
    '.png' suffix off, then the side letter. 'turn2_green_chromis_r.png' -> 'green_chromis'."""
    s = os.path.basename(sheet)
    if s.startswith('turn2_'):
        s = s[len('turn2_'):]
    if s.endswith('.png'):
        s = s[:-len('.png')]
    if s.endswith('_r') or s.endswith('_l'):
        s = s[:-len('_r')]
    return s


def frame_stats(L, M, x, y, radii):
    """Everything a frame block reports, from the frame's own arrays (measurement space)."""
    if not M.any():
        return {'empty': True, 'rows': [],
                'scan': {'window': [0, 0, 0, 0], 'r': 0, 'strict': 0, 'passes': 0, 'best': None},
                'darkest': []}
    Hm = float(L[M].mean())                    # measure_cell's own head_mean_luma formula
    box = content_box(M)
    r_scan = radii[len(radii) // 2]            # same ladder-midpoint convention as measure_anchor
    return {'empty': False, 'Hm': Hm, 'box': box,
            'inside': bool(box[0] <= x <= box[2] and box[1] <= y <= box[3]),
            'rows': [at(L, M, y, x, r, Hm) for r in radii],
            'darkest': darkest_in_window(L, M, x, y),
            'scan': window_scan(L, M, Hm, x, y, r=r_scan)}


def frame_text(fr, stem, rec, n, x, y):
    """The per-frame report block, line formats shared with anchor_text so modes can be read
    side by side."""
    judged = (n == rec.get('head_on_cell'))
    if fr['empty']:
        return ['', 'FRAME %s cell %d%s  %s  EMPTY CELL - no opaque pixel, nothing to measure; '
                'counts 0' % (stem, n, ' (the judged head-on cell)' if judged else '',
                              rec['sheet'])]
    out = ['', 'FRAME %s cell %d%s  %s  point [%d,%d]  nominated point %s content box'
           % (stem, n, ' (the judged head-on cell)' if judged else '', rec['sheet'], x, y,
              'inside' if fr.get('inside') else 'OUTSIDE')]
    head = '  head mean luma %.1f (derived from this frame)' % fr['Hm']
    if judged and fr.get('hm_faithful'):
        head += ', matches the published record'
    r_rep = [d for d in fr['rows'] if d['r'] == 4] or fr['rows']
    out.append(head + '   law band needed at r%d: >= %.1f (RING_HEAD_MIN %.2f x head)'
               % (r_rep[0]['r'], erp.RING_HEAD_MIN * fr['Hm'], erp.RING_HEAD_MIN))
    if not fr['inside']:
        out.append('  WARNING: the nominated point falls OUTSIDE this frame\'s content box '
                   'x %d-%d y %d-%d - the numbers below measure background, not flesh'
                   % (fr['box'][0], fr['box'][2], fr['box'][1], fr['box'][3]))
    for d in fr['rows']:
        out.append('  r=%d  core %6.1f  ring %6.1f  bg_in_ring %.3f  arc %.3f  segs %d  '
                   'thr %5.1f  verdict %s' % (d['r'], d['core'], d['ring'], d['bg'], d['arc'],
                                              d['n_segments'], d['thr'], d['verdict']))
    for dk in fr['darkest'][:1]:
        out.append('  darkest opaque pixel within +/-%d px: [%d,%d] luma %.1f'
                   % (dk['half'], dk['pos'][0], dk['pos'][1], dk['luma']))
    s = fr['scan']
    out.append('  window x%d-%d y%d-%d at r=%d (every %dnd px): %d halo-legal (bg<=%.2f), '
               '%d full-law PASS' % (s['window'][0], s['window'][1], s['window'][2],
                                     s['window'][3], s['r'], 2, s['strict'], erp.RING_BG_MAX,
                                     s['passes']))
    b = s['best']
    if b:
        out.append('  best arc in window: %.3f at [%d,%d] (bg %.3f, segs %d, verdict %s)'
                   % (b['arc'], b['pos'][0], b['pos'][1], b['bg'], b['n_segments'], b['verdict']))
    return out


def sweep_line(stem, x, y, frames):
    """THE machine-readable answer of --sweep, one literal line, counted directly from the
    per-frame window fields printed above it (never from prose)."""
    return ('SWEEP %s point %d,%d frames_with_full_law_pass=%d frames_with_halo_legal_pixels=%d'
            % (stem, x, y,
               sum(1 for f in frames if f['scan']['passes'] > 0),
               sum(1 for f in frames if f['scan']['strict'] > 0)))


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
    out.append('  window x%d-%d y%d-%d at r=%d (every %dnd px): %d halo-legal (bg<=%.2f), '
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


def _target(d, x, y, rr, col):
    """The marker the law quotes: circle at the measured disc radius + crosshair on the point."""
    d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=col, width=3)
    d.line([(x - 14, y), (x + 14, y)], fill=col, width=2)
    d.line([(x, y - 14), (x, y + 14)], fill=col, width=2)


def _cross(d, x, y, col=(240, 240, 240)):
    """The white x: exact point + ring."""
    d.line([(x - 8, y - 8), (x + 8, y + 8)], fill=col, width=2)
    d.line([(x - 8, y + 8), (x + 8, y - 8)], fill=col, width=2)
    d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=col)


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
        _target(d, x, y, max(5.0, r6 / float(erp.UP) * z), col)

    if a['near_legal']:
        circ(a['near_legal']['pos'], a['near_legal']['r'], (80, 160, 255))     # BLUE
    r_main = a['rows'][min(1, len(a['rows']) - 1)]['r']                        # r=4 when present
    circ([a['x'], a['y']], r_main, (255, 60, 60))                              # RED
    for dk in a['darkest']:                                                    # WHITE cross
        x, y = t(dk['pos'][0], dk['pos'][1])
        _cross(d, x, y)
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


def frame_panel(fr, stem, rec, n, cell, x, y):
    """One frame-mode evidence panel (the existing marker convention, minus the BLUE ring, which
    is a judged-cell record and would lie on the other frames): RED circle+crosshair = the nominated
    point, WHITE x = darkest in-window pixel; the caption carries the numbers of THIS frame."""
    pts = [[x, y]] + [d['pos'] for d in fr['darkest']]
    im, (ox, oy), z = _zoom_and_crop(cell, pts)
    d = ImageDraw.Draw(im)

    def t(px, py):
        return ((px / float(erp.UP) - ox) * z, (py / float(erp.UP) - oy) * z)

    r_rep = [row for row in fr['rows'] if row['r'] == 4] or fr['rows']
    tx, ty = t(x, y)
    _target(d, tx, ty, max(5.0, r_rep[0]['r'] / float(erp.UP) * z), (255, 60, 60))   # RED
    for dk in fr['darkest']:                                                         # WHITE cross
        cx, cy = t(dk['pos'][0], dk['pos'][1])
        _cross(d, cx, cy)
    head = panel_font.load(panel_font.SANS_BOLD, 17, 'panel heading')
    mono = panel_font.load(panel_font.MONO, 14, 'panel numbers')
    d4 = r_rep[0]
    s = fr['scan']
    cap = [(head, '%s  cell %d  [%d,%d]%s' % (stem, n, x, y,
                                              '  JUDGED HEAD-ON' if n == rec.get('head_on_cell')
                                              else ''), (235, 240, 245)),
           (mono, 'head %.1f  band needed %.1f  RED r%d: core %.1f  ring %.1f  bg_in_ring %.3f  '
            'arc %.3f  %s' % (fr['Hm'], erp.RING_HEAD_MIN * fr['Hm'], d4['r'], d4['core'],
                              d4['ring'], d4['bg'], d4['arc'], d4['verdict']), (255, 150, 140)),
           (mono, 'window r%d: %d halo-legal (bg<=%.2f)  %d full-law PASS  best arc %.3f'
            % (s['r'], s['strict'], erp.RING_BG_MAX, s['passes'],
               s['best']['arc'] if s['best'] else -1.0), (210, 218, 226))]
    if not fr['inside']:
        cap.append((mono, 'WARNING: point [%d,%d] is OUTSIDE this frame\'s content box' % (x, y),
                    (255, 90, 90)))
    return im, cap


def render_sheet(hdr, panels, path, who):
    """Shared layout: header block, then per panel a caption + image. Captions are drawn with the
    panel_font resolver only - never the fontless default."""
    title_probe = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    all_text = list(hdr) + [ln for _, cap in panels for ln in cap]
    widest_txt = max(title_probe.textlength(t, font=f) for f, t, _ in all_text)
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
    over = [t[:42] for f, t, _ in all_text
            if title_probe.textlength(t, font=f) + MARG > sheet.width]
    if over:
        raise SystemExit('%s: %d caption line(s) wider than the %d px canvas, e.g. %r'
                         % (who, len(over), sheet.width, over[0]))
    sheet.save(path)
    return path


def render_png(snap, anchors, path):
    hdr = render_png_hdr(snap)
    return render_sheet(hdr, [panel(a) for a in anchors], path, 'anchor_neighbourhood')


def render_png_hdr(snap):
    title_f = panel_font.load(panel_font.SANS_BOLD, 19, 'title')
    body_f = panel_font.load(panel_font.SANS, 15, 'header body')
    return [(title_f, 'WHAT THE STRICT EYE LAW SEES AROUND THE HUMAN-ANCHORED SPOT',
             (255, 226, 120)),
            (body_f, law_header(snap)[0], (205, 216, 228)),
            (body_f, 'Snapshot %s (law agreement enforced at load).' % law_header(snap)[1]
             .split('source snapshot: ')[1], (140, 152, 166)),
            (body_f, 'NEAREST samples at the zoom shown - what the law scores. RED = the nominated '
                     'eye. BLUE = the published near_legal spot.', (90, 255, 140)),
            (body_f, 'WHITE x = darkest opaque pixel near the anchor. Crosses mark exact measured '
                     'points; circles the measured disc radius.', (210, 218, 226))]


def render_frame_png(snap, panels, path, x, y, sweep):
    title_f = panel_font.load(panel_font.SANS_BOLD, 19, 'title')
    body_f = panel_font.load(panel_font.SANS, 15, 'header body')
    hdr = [(title_f, 'WHAT THE STRICT EYE LAW SEES AT THE HUMAN-ANCHORED SPOT, FRAME BY FRAME',
            (255, 226, 120)),
           (body_f, law_header(snap)[0], (205, 216, 228)),
           (body_f, 'Snapshot %s (law agreement enforced at load; judged-cell head luma re-derive '
                    'checked against the record).'
            % law_header(snap)[1].split('source snapshot: ')[1], (140, 152, 166)),
           (body_f, '%s  |  nominated point [%d,%d] in EVERY frame. RED circle+cross = that point, '
                    'WHITE x = darkest opaque pixel nearby.'
            % ('SWEEP - all %d frames of the sheet' % erp.CELLS if sweep else 'SINGLE FRAME', x, y),
            (90, 255, 140)),
           (body_f, 'NEAREST samples at the zoom shown - exactly what the law scores. Head luma is '
                    're-derived per frame by the law\'s own formula.', (210, 218, 226))]
    return render_sheet(hdr, panels, path, 'frame panel')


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


def run_frames(snap, anchors_spec, radii, cell, sweep):
    """--cell N / --sweep: score the nominated point per frame, attestation-first. Attest() first
    (hard-errors on any divergence from the published record), then for the judged cell the frame
    mode re-derives the head luma with the law's own formula and refuses to report if it diverges
    from the record. One txt+png per species; --sweep ends with the SWEEP literal."""
    mode = 'SWEEP, every frame of the sheet' if sweep else 'CELL %d, single frame' % cell
    lines = ['EYE ANCHOR NEIGHBOURHOOD - report only (gates nothing; frame mode: %s; measures %s)'
             % (mode, time.strftime('%Y-%m-%d %H:%M'))]
    lines += law_header(snap)
    lines.append('')
    lines.append('ATTESTATION FIRST - the replay must match the published record or this file '
                 'refuses to report:')
    print('\n'.join(lines))
    sys.stdout.flush()
    for spec in anchors_spec:
        key = resolve_key(snap['species'], spec['species'])
        att = attest(snap, key)
        lines += att
        print('\n'.join(att))
        sys.stdout.flush()
        rec = snap['species'][key]
        stem = sweep_stem(rec['sheet'])
        x, y = int(spec['point'][0]), int(spec['point'][1])
        cells = erp.split_cells(os.path.join(FISH, rec['sheet']))
        ns = list(range(erp.CELLS)) if sweep else [cell]
        frames, panels = [], []
        for n in ns:
            sys.stderr.write('measuring %s cell %d ...\n' % (stem, n))
            sys.stderr.flush()
            L, M = evaa.arrays(cells[n])
            fr = frame_stats(L, M, x, y, radii)
            if n == rec.get('head_on_cell') and not fr['empty']:
                want = rec['measure']['head_mean_luma']
                if round(fr['Hm'], 1) != want:
                    raise SystemExit('ATTEST %s cell %d: head luma derives to %.1f but the '
                                     'published record says %.1f - the replay does not reproduce '
                                     'the record it cites; nothing here is evidence'
                                     % (key, n, fr['Hm'], want))
                fr['hm_faithful'] = True
            frames.append(fr)
            block = frame_text(fr, stem, rec, n, x, y)
            lines += block
            print('\n'.join(block))
            sys.stdout.flush()
            if not fr['empty']:
                panels.append(frame_panel(fr, stem, rec, n, cells[n], x, y))
        if sweep:
            tail = ['', 'ANSWER - machine-readable, counted straight from the window lines above:',
                    sweep_line(stem, x, y, frames)]
            lines += tail
            print('\n'.join(tail))
        os.makedirs(OUT_DIR, exist_ok=True)
        tag = '%s_sweep' % stem if sweep else '%s_cell%d' % (stem, cell)
        txt = os.path.join(OUT_DIR, tag + '.txt')
        with open(txt, 'w') as fh:
            fh.write('\n'.join(lines) + '\n')
        png = render_frame_png(snap, panels, os.path.join(OUT_DIR, tag + '.png'), x, y, sweep)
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


def _synth_two():
    """64x64 fully-opaque measured space with TWO planted dark pupils (cx 20 and 44, cy 32,
    half-size 6) each inside a bright annulus (Chebyshev 7..10): the silhouette the L2 eye-row law
    needs (two dark clusters split by bright gap columns) at the radii frame_stats actually scans.
    evaa.full_law must read a real PASS at a pupil centre across the ladder."""
    yy, xx = np.mgrid[:64, :64]
    L = np.full((64, 64), 120.0)
    for cx in (20, 44):
        cheb = np.maximum(np.abs(yy - 32), np.abs(xx - cx))
        L[(cheb >= 7) & (cheb <= 10)] = 235.0
        L[cheb <= 6] = 15.0
    return L, np.ones((64, 64), bool)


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

    # (e) the FRAME machinery (frame_stats -> the same at()/window_scan the sweep runs) can see a
    # good planted eye: full law PASS at the point AND at least one PASS in the window. Without
    # this the sweep's zero columns would be unfalsifiable.
    L, M = _synth_two()
    fe = frame_stats(L, M, 20, 32, RADII)
    r4e = [d for d in fe['rows'] if d['r'] == 4][0]
    cond = (fe['inside'] and r4e['verdict'] == 'PASS' and fe['scan']['passes'] >= 1
            and fe['scan']['strict'] >= 1)
    control('e planted two-pupil frame reads a real PASS', cond,
            'planted r4 verdict %s (core %.1f ring %.1f arc %.3f segs %d); window %d full-law '
            'PASS, %d halo-legal' % (r4e['verdict'], r4e['core'], r4e['ring'], r4e['arc'],
                                       r4e['n_segments'], fe['scan']['passes'],
                                       fe['scan']['strict']))

    # (f) the flat dark patch (the green_chromis signature) through the SAME frame machinery:
    # halo-legal anchors are plentiful (interior body keeps its whole halo on the fish) yet
    # NOTHING passes the full law - a non-empty strict count is never a measurability answer alone.
    L, M = _synth(False)
    ff = frame_stats(L, M, 32, 32, RADII)
    r4f = [d for d in ff['rows'] if d['r'] == 4][0]
    cond = (ff['scan']['passes'] == 0 and ff['scan']['strict'] >= 1
            and r4f['bg'] == 0.000 and r4f['arc'] == 0.000)
    control('f flat patch: halo-legal yet 0 full-law PASS', cond,
            'planted r4 bg %.3f arc %.3f; window %d halo-legal, %d full-law PASS'
            % (r4f['bg'], r4f['arc'], ff['scan']['strict'], ff['scan']['passes']))

    # (g) the --sweep answer is an EXACT literal off the two planted frames - aggregation AND
    # format; a drifted field name or count would break every downstream grep.
    got = sweep_line('planted', 20, 32, [fe, ff])
    want_g = ('SWEEP planted point 20,32 frames_with_full_law_pass=1 '
              'frames_with_halo_legal_pixels=2')
    control('g SWEEP line is the exact literal', got == want_g,
            'planted frames -> %r' % got if got == want_g else 'got %r, expected %r'
            % (got, want_g))

    # (h) frame mode's per-frame head-luma formula (L[M].mean(), measure_cell's own) reproduces
    # the published record on the judged cell - the line that ties every sweep block to the law.
    rec, _cell, L, M = load_anchor_frames(snap, key)
    derived = round(float(L[M].mean()), 1)
    want_hm = rec['measure']['head_mean_luma']
    control('h judged-cell head luma re-derives to the record', derived == want_hm,
            '%s derived %.1f vs record %.1f' % (key, derived, want_hm))

    n = sum(results)
    ok = n == len(results) == 8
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
    ap.add_argument('--cell', type=int, metavar='N',
                    help='frame mode: measure one explicit frame of the sheet (cell 0..%d; %d is '
                         'the judged head-on cell). Needs --species STEM --point X,Y'
                         % (erp.CELLS - 1, erp.CELLS - 1))
    ap.add_argument('--sweep', action='store_true',
                    help='frame mode: measure every frame of the sheet; output ends with the '
                         'literal SWEEP line. Needs --species STEM --point X,Y')
    ap.add_argument('--selftest', action='store_true',
                    help='run the eight planted controls; exit 0 iff all pass')
    A = ap.parse_args()
    if A.selftest:
        sys.exit(run_selftest())
    if A.cell is not None and A.sweep:
        ap.error('choose --cell N or --sweep, not both')
    if A.cell is not None and not 0 <= A.cell < erp.CELLS:
        ap.error('--cell must be a frame index 0..%d (the %d-cell turn2 sheet)'
                 % (erp.CELLS - 1, erp.CELLS))
    specs = []
    if A.anchors:
        specs += json.load(open(A.anchors))
    if A.species and A.point:
        x, y = (int(v) for v in A.point.split(','))
        specs.append({'species': A.species, 'point': [x, y]})
    if A.cell is not None or A.sweep:
        if not specs:
            ap.error('frame modes need --species STEM --point X,Y')
        radii = (A.radius,) if A.radius else RADII
        run_frames(erp.load_fleet(), specs, radii, A.cell, A.sweep)
        return
    if not specs:
        ap.error('nothing to do: pass --species STEM --point X,Y and/or --anchors PATH '
                 '(see --selftest for the controls)')
    radii = (A.radius,) if A.radius else RADII
    run(specs, radii)


if __name__ == '__main__':
    main()
