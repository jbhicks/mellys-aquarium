"""Contract test for swim.py build_turn / build_turn2 and FISH-ART-09 cruise<->turn
drift guard (minted 2026-11-15 with the direct-2D turn sheet; drift guard added
2026-12-02 after FA-V32 exposed silent turn-sheet staleness when cruise art is
re-baked without --turn / --turn2).

Laws (v1 turn sheet gate + FISH-ART-09 parity guard, measured on baked bytes):
  1. 3 cells at exactly the swim cell size, widths shrink monotonically
     28 -> 58 -> 85 deg (foreshortening) and the head-on cell stays readable.
  2. No opaque pixel touches the cell border; every cell keeps >= 1 px margin.
  3. No enclosed transparent hole (alpha <= 8) in any cell.
  4. cell k of _l is the BYTE-EXACT mirror of cell k of _r (cell order kept).
  5. Tone of every cell stays in the sheet law [0.85, 1.07] vs cell 0.
  6. Shipped 2D-photo species maintain cruise<->turn/turn2 dimension & geometry
     parity (cell match, vertical delta <= 1 px, cell0 IoU within bounds, L/R
     exact mirror). Read-only on images/fish/.
  7. Negative controls: mismatched cruise/turn cell height, FA-V32 stale-height
     geometry drift, same-height silhouette drift, and swim.py CLI re-bake
     without --turn/--turn2 all fail loudly.

Run:  python tools/fish-photo/test_turn.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from swim import (  # noqa: E402
    FRAME,
    TURN_ANGLES,
    build_turn,
    build_turn2,
    check_cruise_turn_parity,
)
from scipy import ndimage  # noqa: E402


def make_synthetic_pose(tw, fh, rx=34.0, ry=24.0, cx=45.0, cy=35.0, tail_x0=76, tail_x1=92):
    """A synthetic side-on fish: opaque ellipse body + thin tapered tail, so the
    test needs no git-ignored cutout artifact."""
    a = np.zeros((fh, tw, 4), np.uint8)
    yy, xx = np.mgrid[0:fh, 0:tw]
    body = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0
    tail = (xx >= tail_x0) & (xx <= tail_x1) & (np.abs(yy - cy) <= (tail_x1 - xx) * 0.9)
    a[body | tail] = (200, 120, 40, 255)
    return Image.fromarray(a, 'RGBA')


def write_cruise_sheet(out_dir, name, pose, nframes=2):
    tw, fh = pose.size
    sheet = Image.new('RGBA', (tw * nframes, fh), (0, 0, 0, 0))
    left = sheet.copy()
    for i in range(nframes):
        sheet.paste(pose, (i * tw, 0))
        left.paste(pose.transpose(Image.FLIP_LEFT_RIGHT), (i * tw, 0))
    sheet.save(os.path.join(out_dir, f'{name}_r.png'))
    left.save(os.path.join(out_dir, f'{name}_l.png'))


def discover_2d_photo_turn_species():
    """Return [(species, manifest_entry)] for every shipped species whose turn
    sheets are built by the direct-2D photo route (no 3D studio GLB, or
    turn2_report.json records direct-2D flat card source)."""
    man = json.load(open(os.path.join(ROOT, 'tools', 'fish-3d', 'fish_manifest.json'), encoding='utf-8'))
    rep_path = os.path.join(ROOT, 'tools', 'webgl', 'pilot', 'turn2_report.json')
    rep = json.load(open(rep_path, encoding='utf-8')).get('species', {}) if os.path.isfile(rep_path) else {}
    out = []
    for sp, ent in sorted(man['fish'].items()):
        src = rep.get(sp, {}).get('source', '')
        if ('studio' not in ent) or src.startswith('direct-2D'):
            out.append((sp, ent))
    return out


fails = 0


def law(name, ok, detail=''):
    global fails
    if not ok:
        fails += 1
    print('%-44s %s%s' % (name, 'PASS' if ok else 'FAIL', ('  ' + detail) if detail else ''))


tw, fh = FRAME['spotfin']
pose = make_synthetic_pose(tw, fh)

tmp = tempfile.mkdtemp(prefix='turn_test_')
try:
    args = types.SimpleNamespace(out=tmp, fill_holes=True)
    write_cruise_sheet(tmp, 'spotfin', pose, nframes=2)
    build_turn('spotfin', args, (pose, (tw, fh)))
    build_turn2('spotfin', args, (pose, (tw, fh)))

    r = np.asarray(Image.open(os.path.join(tmp, 'turn_spotfin_r.png')).convert('RGBA'))
    l = np.asarray(Image.open(os.path.join(tmp, 'turn_spotfin_l.png')).convert('RGBA'))
    cells = len(TURN_ANGLES)
    cw = r.shape[1] // cells

    law('1 cell size / cell count', (r.shape, l.shape) == ((fh, tw * cells, 4), (fh, tw * cells, 4)),
        '%dx%d x%d' % (tw, fh, cells))

    widths, tones = [], []
    for i in range(cells):
        cr = r[:, i * cw:(i + 1) * cw]
        m = cr[..., 3] > 64
        ys, xs = np.nonzero(m)
        widths.append(int(xs.max() - xs.min() + 1))
        tones.append(((cr[..., :3][m].astype(float) / 255) @ np.array([0.2126, 0.7152, 0.0722])).mean())

    law('2 no border contact', not any(m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any()
                                       for m in [r[:, i * cw:(i + 1) * cw, 3] > 64 for i in range(cells)]))
    law('2 margins >= 1 px', all(0 < np.nonzero(r[:, i * cw:(i + 1) * cw, 3] > 64)[1].min() and
                                 np.nonzero(r[:, i * cw:(i + 1) * cw, 3] > 64)[1].max() < cw - 1
                                 for i in range(cells)))
    law('1 widths monotonic 28>58>85', all(widths[i] > widths[i + 1] for i in range(cells - 1)),
        str(widths))
    law('1 head-on width ratio', 0.15 <= widths[-1] / widths[0] <= 0.32,
        '%.2f of broadside (floor 0.22)' % (widths[-1] / widths[0]))
    law('3 no enclosed holes (alpha<=8)', all(
        not (ndimage.binary_fill_holes(r[:, i * cw:(i + 1) * cw, 3] > 8) &
             ~(r[:, i * cw:(i + 1) * cw, 3] > 8)).any() for i in range(cells)))
    law('4 L/R byte-exact mirror, order kept', all(
        np.array_equal(l[:, i * cw:(i + 1) * cw], r[:, i * cw:(i + 1) * cw][:, ::-1]) for i in range(cells)))
    law('5 tone inside 0.85-1.07', all(0.85 <= t / tones[0] <= 1.07 for t in tones),
        ' / '.join('%.3f' % (t / tones[0]) for t in tones))

    # Synthetic positive control for cruise<->turn/turn2 parity
    ok_syn, m_syn, errs_syn = check_cruise_turn_parity(
        'spotfin', tmp, expected_cell=(tw, fh), require_turn=True, require_turn2=True)
    law('6a synthetic cruise<->turn/turn2 parity', ok_syn,
        'turn_iou=%.4f turn2_iou=%.4f dh=%d/%d' % (
            m_syn.get('turn_iou', 0.0), m_syn.get('turn2_iou', 0.0),
            m_syn.get('turn_h_delta', -1), m_syn.get('turn2_h_delta', -1))
        if ok_syn else '; '.join(errs_syn))

    # Law 6b: Shipped 2D-photo fleet cruise<->turn/turn2 parity (read-only on images/fish/)
    shipped_dir = os.path.join(ROOT, 'images', 'fish')
    photo_species = discover_2d_photo_turn_species()
    law('6b shipped 2D-photo species discovered', len(photo_species) >= 6,
        '%d species: %s' % (len(photo_species), ', '.join(sp for sp, _ in photo_species)))
    for sp, ent in photo_species:
        exp_cell = tuple(ent['cell'])
        has_t2 = 'turn2_r' in ent['sheets']
        ok_sp, m_sp, errs_sp = check_cruise_turn_parity(
            sp, shipped_dir, expected_cell=exp_cell, require_turn=True, require_turn2=has_t2)
        det = 'cell=%dx%d dh=%d t_iou=%.4f' % (
            exp_cell[0], exp_cell[1], m_sp.get('turn_h_delta', -1), m_sp.get('turn_iou', 0.0))
        if has_t2:
            det += ' t2_iou=%.4f' % m_sp.get('turn2_iou', 0.0)
        if not ok_sp:
            det = '; '.join(errs_sp)
        law('6b parity %s' % sp, ok_sp, det)

    # Law 7a NEGATIVE CONTROL: mismatched turn cell height fails loudly
    neg1 = os.path.join(tmp, 'neg_height')
    os.makedirs(neg1, exist_ok=True)
    write_cruise_sheet(neg1, 'spotfin', pose, nframes=2)
    bad_turn = Image.open(os.path.join(tmp, 'turn_spotfin_r.png')).resize((tw * cells, fh + 6), Image.NEAREST)
    bad_turn_l = Image.open(os.path.join(tmp, 'turn_spotfin_l.png')).resize((tw * cells, fh + 6), Image.NEAREST)
    bad_turn.save(os.path.join(neg1, 'turn_spotfin_r.png'))
    bad_turn_l.save(os.path.join(neg1, 'turn_spotfin_l.png'))
    ok_n1, _, errs_n1 = check_cruise_turn_parity('spotfin', neg1, expected_cell=(tw, fh), require_turn=True)
    law('7a neg-ctrl mismatched turn cell height',
        (not ok_n1) and any('cell dimension mismatch' in e for e in errs_n1),
        errs_n1[0] if errs_n1 else 'UNEXPECTED PASS')

    # Law 7b NEGATIVE CONTROL: FA-V32 stale turn/turn2 geometry (+14% taller cruise in same cell)
    neg2 = os.path.join(tmp, 'neg_stale_height')
    os.makedirs(neg2, exist_ok=True)
    taller_pose = make_synthetic_pose(tw, fh, rx=34.0, ry=28.0)  # +8 px body height inside same 100x73 cell
    write_cruise_sheet(neg2, 'spotfin', taller_pose, nframes=2)
    for fn in ('turn_spotfin_r.png', 'turn_spotfin_l.png', 'turn2_spotfin_r.png', 'turn2_spotfin_l.png'):
        shutil.copy2(os.path.join(tmp, fn), os.path.join(neg2, fn))
    ok_n2, m_n2, errs_n2 = check_cruise_turn_parity(
        'spotfin', neg2, expected_cell=(tw, fh), require_turn=True, require_turn2=True)
    caught_both = (any('turn:' in e and 'vertical drift' in e for e in errs_n2) and
                   any('turn2:' in e and 'vertical drift' in e for e in errs_n2))
    law('7b neg-ctrl stale turn/turn2 height drift',
        (not ok_n2) and caught_both,
        'dh=%d/%d t_iou=%.3f t2_iou=%.3f (%d errs)' % (
            m_n2.get('turn_h_delta', -1), m_n2.get('turn2_h_delta', -1),
            m_n2.get('turn_iou', 0.0), m_n2.get('turn2_iou', 0.0), len(errs_n2)))

    # Law 7c NEGATIVE CONTROL: same vertical height, altered silhouette source
    neg3 = os.path.join(tmp, 'neg_stale_shape')
    os.makedirs(neg3, exist_ok=True)
    shifted_pose = make_synthetic_pose(tw, fh, rx=22.0, ry=24.0, cx=36.0, cy=35.0, tail_x0=58, tail_x1=82)
    write_cruise_sheet(neg3, 'spotfin', shifted_pose, nframes=2)
    for fn in ('turn_spotfin_r.png', 'turn_spotfin_l.png', 'turn2_spotfin_r.png', 'turn2_spotfin_l.png'):
        shutil.copy2(os.path.join(tmp, fn), os.path.join(neg3, fn))
    ok_n3, m_n3, errs_n3 = check_cruise_turn_parity(
        'spotfin', neg3, expected_cell=(tw, fh), require_turn=True, require_turn2=True)
    law('7c neg-ctrl stale silhouette IoU drift',
        (not ok_n3) and any('IoU' in e for e in errs_n3),
        't_iou=%.3f t2_iou=%.3f' % (m_n3.get('turn_iou', 0.0), m_n3.get('turn2_iou', 0.0)))

    # Law 7d NEGATIVE CONTROL: swim.py CLI fails loudly if --out has stale turn sheet
    # and caller omits --turn / --turn2 (never touches repo or bake_provenance.json).
    neg_cut = os.path.join(tmp, 'neg_cli_cut')
    neg_out = os.path.join(tmp, 'neg_cli_out')
    os.makedirs(neg_cut, exist_ok=True)
    os.makedirs(neg_out, exist_ok=True)
    # Build a synthetic high-res cutout (400x292) for spotfin and bake cruise+turn first
    cut_v1 = make_synthetic_pose(400, 292, rx=130.0, ry=75.0, cx=180.0, cy=146.0, tail_x0=300, tail_x1=375)
    cut_v1.save(os.path.join(neg_cut, 'spotfin.png'))
    r_ok = subprocess.run(
        [sys.executable, os.path.join(HERE, 'swim.py'), 'spotfin',
         '--frames', '2', '--cut', neg_cut, '--out', neg_out, '--turn', '--turn2', '--no-provenance'],
        capture_output=True, text=True, timeout=60)
    # Now replace the cutout with a taller body (FA-V32 style) and re-bake WITHOUT --turn/--turn2
    cut_v2 = make_synthetic_pose(400, 292, rx=130.0, ry=115.0, cx=180.0, cy=146.0, tail_x0=300, tail_x1=375)
    cut_v2.save(os.path.join(neg_cut, 'spotfin.png'))
    r_drift = subprocess.run(
        [sys.executable, os.path.join(HERE, 'swim.py'), 'spotfin',
         '--frames', '2', '--cut', neg_cut, '--out', neg_out, '--no-provenance'],
        capture_output=True, text=True, timeout=60)
    law('7d neg-ctrl swim.py CLI blocks turn drift',
        (r_ok.returncode == 0) and (r_drift.returncode == 1) and ('DRIFT FAIL' in r_drift.stderr),
        'initial_rc=%d drift_rc=%d' % (r_ok.returncode, r_drift.returncode))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print('test_turn: %s' % ('ALL PASS' if fails == 0 else '%d FAIL' % fails))
sys.exit(1 if fails else 0)
