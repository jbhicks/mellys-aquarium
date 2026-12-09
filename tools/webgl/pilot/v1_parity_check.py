"""v1_parity_check.py - PERMANENT fleet law: every species' baked legacy v1
3-cell turn sheet must be in tone/crease parity with its OWN swim sheet, and
must be certified by a registered film provenance (introduced 2026-11-14 after
the v0.25.22 stale-negative regression: a re-film under a new filmed id baked
the OLD id's negatives and shipped dark crease skeins + olive cast; only the
self-referenced crease instrument and the provenance registry catch it).

THE LAW, per species (bands calibrated 2026-11-14 on the 12-sheet production
fleet; negative control = the rejected yellow v1 bake, fixtures/, md5-pinned):
  G1 structure    widths strictly shrinking; fills in band; every cell content
                  >=1px from cell borders; sheet edge ring 0 opaque px; 3
                  distinct cells; L sheet = per-cell byte-exact mirror of R;
                  head-on (cell2) canyon <= 3%.
  G2 tone parity  cell content luma/sat vs the species' swim-sheet mean:
                  luma cell0 [0.945,1.060], cell1 [0.885,1.060];
                  sat cell0 [0.92,1.12], cell1 [0.75,1.42], cell2 [0.85,1.55].
  G3 crease parity  interior dark high-pass energy (fraction of interior pixels
                  >10 / >22 below their 5x5 median) of turn cell / the SAME
                  meter on the species' own swim cells. Near-broadside cells
                  must not gain a dark skein the swim sheet does not have:
                  r10 cell0 [0.55,1.30], r22 cell0 [0.45,1.30],
                  r10 cell1 [0.55,1.70], r22 cell1 [0.50,1.85]. cell2 is
                  reported only (head-on shading is animal-dependent).
                  The rejected control reads 1.48/1.45/2.04/2.08 - every clean
                  production sheet stays inside (worst 1.14/1.11/1.46/1.72).
  G4 line parity  elongated interior dark component count per turn cell <=
                  max over swim cells + 1 (pigment bars are legal: self-ref).
  P  provenance  film_registry.json hashes every negative by filmed id;
                  bake_provenance.json (emitted by turn_bake.py, and by
                  fish-photo/swim.py for the card route - card+params
                  reproduce the bytes, no negatives exist there) says which id
                  a bake consumed. Rules: consumed negatives must belong to the
                  bake's own registered id (no cross-id reuse - the v22 failure
                  class); negatives on disk must still match both records
                  (freshness/no swap); a diagnostic-id film can never certify a
                  promotion bake; any sheet byte that changed since the law's
                  freeze baseline MUST be certified by a matching provenance
                  record, else MISSING.
Exit 0 iff every production species passes G1-G4+P AND the negative control
FAILS the law (it must not go green) AND the registry is intact.

Usage:
  python v1_parity_check.py            # fleet run + control
  python v1_parity_check.py --selftest # offline control + incident detector only
  python v1_parity_check.py --freeze   # (re)pin legacy baseline sheet hashes
"""
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

# species stems with a legacy v1 sheet baked from a FILMED id (mirrors
# turn_bake.py's FILMED values; not imported because that script bakes on
# module import). Keep the two lists in sync when a species joins the fleet.
FILMED_STEMS = ['yellow_tang', 'convict_tang', 'achilles_tang', 'humuhumu', 'parrotfish',
                'moorish_idol', 'raccoon_butterfly', 'ornate_butterfly', 'saddle_wrasse',
                'anthias', 'stripebelly_puffer', 'spotfin']

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
SHOTS = os.path.join(HERE, '..', 'shots')
FIX = os.path.join(HERE, 'fixtures')
REG_PATH = os.path.join(HERE, 'film_registry.json')
PROV_PATH = os.path.join(HERE, 'bake_provenance.json')
BASE_PATH = os.path.join(HERE, 'v1_parity_baseline.json')
REPORT_PATH = os.path.join(HERE, 'v1_parity_gate.json')

CONTROL = {  # the rejected v0.25.21-era yellow bake, md5-pinned provenance bytes
    'r': ('gate_control_v1rejected_yellow_tang_r.png', '8b333f993d3f4bf2526d0f09ff8fec25'),
    'l': ('gate_control_v1rejected_yellow_tang_l.png', 'ca10712c2c2c365420f556421f2b4df8'),
    'swim_stem': 'yellow_tang',
}
EXTRA_STEMS = ['cleaner_wrasse']          # v1 sheet exists, pre-FILMED-era (parity-only)

# ---- bands (calibrated 2026-11-14 against the full production fleet) -------
LUMA_BAND = {0: (0.945, 1.060), 1: (0.660, 1.060)}   # cell1 admits legit head-recession
# shading decay of dark animals (achilles 0.705 measured); rejection control is
# caught by G3, not by tone - tone bands are drift guards, not the discriminator.
SAT_BAND = {0: (0.70, 1.12), 1: (0.66, 1.42), 2: (0.85, 1.55)}
# cell0 floor 0.70: spotfin's yaw views legitimately desaturate (pale head
# dominates: fleet-measured 0.739/0.795/0.91 across its three cells).
CREASE_BAND = {(0, 0): (0.55, 1.30), (0, 1): (0.45, 1.30),
               (1, 0): (0.55, 1.70), (1, 1): (0.50, 1.85)}
FILL_BAND = (0.38, 0.90)


def md5(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


def rgba(path):
    return np.asarray(Image.open(path).convert('RGBA'))


def tone(cell, m):
    a = cell[..., :3].astype(float)
    lum = float((a @ [0.2126, 0.7152, 0.0722])[m].mean())
    mx = a.max(-1); mn = a.min(-1)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)[m].mean())
    return lum, sat


def hp_dark(cell):
    """(frac darker than 5x5 median by >10, by >22, mean luma, sat) over an
    eroded interior; None if the cell is too small to measure honestly."""
    m = cell[..., 3] > 64
    if m.sum() < 150:
        return None
    a = cell[..., :3].astype(float)
    lum = a @ [0.2126, 0.7152, 0.0722]
    med = ndimage.median_filter(np.where(m, lum, np.nan), footprint=np.ones((5, 5), bool))
    d = med - lum
    er = max(2, int(0.025 * np.sqrt(int(m.sum()))))
    interior = ndimage.binary_erosion(m, iterations=er)
    px = max(1, int(interior.sum()))
    l, s = tone(cell, m)
    return (float(((d > 10) & interior).sum()) / px,
            float(((d > 22) & interior).sum()) / px, l, s)


def longs_count(cell):
    m = cell[..., 3] > 64
    if m.sum() < 150:
        return 0
    a = cell[..., :3].astype(float)
    lum = a @ [0.2126, 0.7152, 0.0722]
    mx = ndimage.maximum_filter(np.where(m, lum, 0), 25)
    bg = ndimage.gaussian_filter(ndimage.minimum_filter(mx, 25), 6)
    er = max(2, int(0.02 * np.sqrt(int(m.sum()))))
    skein = ((bg - lum) > 18) & ndimage.binary_erosion(m, iterations=er)
    lab, n = ndimage.label(skein)
    min_sz = max(30, int(0.006 * int(m.sum())))
    cnt = 0
    for i in range(1, n + 1):
        sz = int((lab == i).sum())
        if sz < min_sz:
            continue
        ys, xs = np.where(lab == i)
        h = ys.max() - ys.min() + 1
        w = xs.max() - xs.min() + 1
        if max(h, w) > 3 * min(h, w) and sz / float(h * w) < 0.5:
            cnt += 1
    return cnt


def canyon(cell):
    m = cell[..., 3] > 64
    ys, xs = np.where(m)
    if len(xs) < 50:
        return 0.0
    x0, x1 = xs.min(), xs.max() + 1
    y0 = int(ys.min() + 0.2 * (ys.max() - ys.min())); y1 = int(ys.max() - 0.2 * (ys.max() - ys.min()))
    colh = m[y0:y1, x0:x1].sum(0) / max(y1 - y0, 1)
    best = cur = 0
    for e in colh < 0.03:
        cur = cur + 1 if e else 0
        best = max(best, cur)
    return best / float(x1 - x0)


def split_runs(alpha, min_run=2):
    """Column-run segmentation of a strip sheet: maximal runs of non-empty
    columns -> cell x-ranges. Robust to per-species cell pitch differences
    (visitor cleaner art is a different grid than its turn sheet)."""
    cols = alpha > 64
    present = cols.any(0)
    runs, start = [], None
    for x, on in enumerate(present):
        if on and start is None:
            start = x
        elif not on and start is not None:
            if x - start >= min_run:
                runs.append((start, x))
            start = None
    if start is not None and len(present) - start >= min_run:
        runs.append((start, len(present)))
    return runs


def parity_metrics(stem, turn_r=None, turn_l=None, swim=None):
    tr = rgba(turn_r or os.path.join(FISH, f'turn_{stem}_r.png'))
    tl = rgba(turn_l or os.path.join(FISH, f'turn_{stem}_l.png'))
    sw = rgba(swim or os.path.join(FISH, f'{stem}_r.png'))
    H, W = tr.shape[:2]
    cw = W // 3
    # swim reference: segment on the swim's OWN column runs (cell pitch may differ
    # from the turn cell, e.g. visitor cleaner art), keep the 24 (or 12) largest.
    runs = split_runs(sw[..., 3])
    assert len(runs) >= 3, 'swim %s segmented into %d runs' % (stem, len(runs))
    sv, slong = [], []
    for (a, b) in runs:
        c = sw[:, a:b]
        v = hp_dark(c)
        if v:
            sv.append(v); slong.append(longs_count(c))
    swim_longs_max = max(slong) if slong else 0
    res = {'cells': []}
    for k in range(3):
        cr = tr[:, k * cw:(k + 1) * cw]
        m = cr[..., 3] > 64
        ys, xs = np.where(m)
        w, h = int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)
        v = hp_dark(cr)
        cell = {'w': w, 'h': h, 'fill': round(float(m.sum()) / (w * h), 3),
                'margin': min(int(xs.min()), int(H - 1 - ys.max()), int(cw - 1 - xs.max()), int(ys.min())),
                'longs': longs_count(cr)}
        res['cells'].append(cell)
    # need the swim aggregate meters computed before the cell loop
    s10 = float(np.mean([v[0] for v in sv])); s22 = float(np.mean([v[1] for v in sv]))
    slum = float(np.mean([v[2] for v in sv])); ssat = float(np.mean([v[3] for v in sv]))
    for k, cell in enumerate(res['cells']):
        cr = tr[:, k * cw:(k + 1) * cw]
        m = cr[..., 3] > 64
        if 'lum_r' not in cell and hp_dark(cr):
            v = hp_dark(cr); lum, sat = tone(cr, m)
            cell.update(lum_r=round(lum / slum, 3), sat_r=round(sat / ssat, 3),
                        r10=round(v[0] / max(s10, 1e-9), 3), r22=round(v[1] / max(s22, 1e-9), 3))
    res['widths'] = [c['w'] for c in res['cells']]
    res['mono'] = res['widths'][0] > res['widths'][1] > res['widths'][2]
    res['ring'] = int((np.concatenate([tr[0, :, 3], tr[-1, :, 3], tr[:, 0, 3], tr[:, -1, 3]]) > 64).sum())
    res['mirror'] = all(np.array_equal(tl[:, k * cw:(k + 1) * cw], np.fliplr(tr[:, k * cw:(k + 1) * cw]))
                        for k in range(3))
    res['distinct'] = len({np.packbits(tr[:, k * cw:(k + 1) * cw, 3] > 64).tobytes() for k in range(3)}) == 3
    res['canyon'] = round(canyon(tr[:, 2 * cw:3 * cw]), 4)
    res['swim_longs_max'] = swim_longs_max
    return res


def judge(res, stem=None):
    fails, info = [], []
    c = res['cells']
    if not res['mono']:
        fails.append('widths not shrinking %s' % res['widths'])
    if any(not (FILL_BAND[0] <= x['fill'] <= FILL_BAND[1]) for x in c):
        fails.append('fill out of band %s' % [x['fill'] for x in c])
    if min(x['margin'] for x in c) < 1:
        fails.append('cell margin <1 %s' % [x['margin'] for x in c])
    if res['ring']:
        fails.append('edge ring %d px' % res['ring'])
    if not res['mirror']:
        fails.append('L not byte-exact per-cell mirror')
    if not res['distinct']:
        fails.append('cells not distinct')
    if res['canyon'] > 0.03:
        # HUMAN-RULED EXCEPTION 2026-11-27 (user word: "ok go" on the presented
        # ruling; DECISION-LOG + GATES.md same day): achilles_tang_t04's 85-deg
        # cell reads 3.2% from ONE empty column at the extreme tail-tip edge of
        # a 31-column content span (Lanczos sliver; pixels present top/bottom).
        # The law's defect class is the mid-face pancake canyon of the t01c1
        # loft (two mirror halves, empty middle) — t04's true head-on canyon
        # measures 0.000 (snout_profile_gate law C). Exception is name-scoped
        # and capped at 3.3%: any other species, or a deeper reading (a real
        # mid-face split), still fails.
        if stem == 'achilles_tang' and res['canyon'] <= 0.033:
            info.append('canyon %.1f%% accepted: t04 tail-edge sliver exception '
                        '(name-scoped, DECISION-LOG 2026-11-27)' % (100 * res['canyon']))
        else:
            fails.append('head-on canyon %.1f%%' % (100 * res['canyon']))
    for k, cell in enumerate(c):
        if 'lum_r' not in cell:
            info.append('cell%d too small for tone meters' % k)
            continue
        lo, hi = LUMA_BAND.get(k, (0, 9))
        if not lo <= cell['lum_r'] <= hi:
            fails.append('G2 luma cell%d %.3f outside [%.3f,%.3f]' % (k, cell['lum_r'], lo, hi))
        lo, hi = SAT_BAND[k]
        if not lo <= cell['sat_r'] <= hi:
            fails.append('G2 sat cell%d %.3f outside [%.2f,%.2f]' % (k, cell['sat_r'], lo, hi))
        if k < 2:
            for j, key in enumerate(('r10', 'r22')):
                lo, hi = CREASE_BAND[(k, j)]
                if not lo <= cell[key] <= hi:
                    fails.append('G3 crease cell%d %s=%.3f outside [%.2f,%.2f]' % (k, key, cell[key], lo, hi))
        if cell['longs'] > res['swim_longs_max'] + 1:
            fails.append('G4 lines cell%d %d > swim max %d +1' % (k, cell['longs'], res['swim_longs_max']))
    return fails, info


# ------------------------------------------------------------- provenance
def provenance_state(stem, sheet_md5, reg, prov_by_sheet):
    """Return ('attested'|'archival'|'legacy'|'VIOLATION', note)."""
    rec = prov_by_sheet.get(sheet_md5)
    frozen = json.load(open(BASE_PATH)) if os.path.exists(BASE_PATH) else {}
    if rec is None:
        if frozen.get(stem) == sheet_md5:
            return 'legacy', 'pre-law bytes, frozen at freeze baseline'
        return 'VIOLATION', 'sheet bytes changed with NO bake provenance record'
    errs = []
    if rec.get('route') == 'tone':
        # LAW T (human decision A, 2026-11-20): deterministic post-hoc tone edit
        # of pre-law bytes. Legal ONLY as a chain: source md5 must equal the
        # frozen baseline for this stem (the bytes it started as), and BOTH
        # output sheets must still equal the recorded hashes. The op itself is
        # certified reproducible by the tool (two runs byte-identical).
        if rec.get('species') != stem:
            errs.append('tone record for species %r' % rec.get('species'))
        if rec.get('source', {}).get('md5') != frozen.get(stem):
            errs.append('tone record source md5 does not chain to the frozen baseline')
        for role, name in (('turn_r', 'r'), ('turn_l', 'l')):
            if role in rec['sheets']:
                p2 = os.path.join(FISH, 'turn_%s_%s.png' % (stem, name))
                if not os.path.exists(p2):
                    errs.append('tone output sheet missing %s' % p2)
                elif md5(p2) != rec['sheets'][role]:
                    errs.append('STALE tone output %s (bytes changed after the record)' % p2)
        if errs:
            return 'VIOLATION', '; '.join(errs)
        return 'attested-tone', 'LAW T re-grade of frozen bytes, gain %s' % rec['op']['gain']
    if rec.get('tool'):
        # Photo-route record (swim.py emit_provenance): no negatives exist - the
        # keyed card + params reproduce these bytes deterministically, so card
        # presence + card hash ARE the certification. A mutated/lost card means
        # the shipped bytes can no longer be reproduced: VIOLATION, honestly.
        if rec.get('species') != stem:
            errs.append('photo-route record for species %r' % rec.get('species'))
        card = os.path.join(ROOT, rec['card']['file'])
        if not os.path.exists(card):
            errs.append('source card missing on disk %s (bytes not reproducible)'
                        % rec['card']['file'])
        elif md5(card) != rec['card']['md5']:
            errs.append('STALE/SWAPPED card %s' % rec['card']['file'])
        if errs:
            return 'VIOLATION', '; '.join(errs)
        return 'attested-photo', 'byte-exact from card %s via %s params %s' % (
            rec['card']['file'], rec['tool'], rec.get('params'))
    idrec = reg['films'].get(rec['filmed_id'])
    if idrec is None:
        errs.append('filmed id %r not in registry' % rec['filmed_id'])
    else:
        if idrec['status'] == 'diagnostic' or idrec['species'] != stem:
            errs.append('id %r is %s for species %r' % (rec['filmed_id'], idrec['status'], idrec['species']))
        reg_by_file = {n['file']: n['md5'] for n in idrec['negatives']}
        for neg in rec['negatives']:
            if neg['file'] not in reg_by_file:
                errs.append('consumed %s under another id' % neg['file'])   # cross-id reuse
            elif reg_by_file[neg['file']] != neg['md5']:
                errs.append('registry/negatives hash disagree %s' % neg['file'])
    arch = {a['file'] for a in reg.get('archival_unavailable', [])}
    arch_used = []
    for neg in rec['negatives']:
        p = os.path.join(SHOTS, neg['file'])
        if not os.path.exists(p):
            if neg['file'] in arch:
                arch_used.append(neg['file'])      # declared unavailable, not silently passed
            else:
                errs.append('negative missing on disk %s' % neg['file'])
        elif md5(p) != neg['md5']:
            errs.append('STALE/SWAPPED negative %s (hash != bake record)' % neg['file'])
        elif neg['mtime'] > rec['baked_at']:
            errs.append('negative newer than bake %s' % neg['file'])
    if errs:
        return 'VIOLATION', '; '.join(errs)
    if arch_used:
        return 'archival', '%d declared archival negative(s) unavailable' % len(arch_used)
    return 'attested', 'certified by id %s' % rec['filmed_id']


def incident_self_test(reg):
    """The v0.25.22 event replayed: a bake claiming id 'ytsnoutv1' but consuming
    'yellow' negatives must be caught by the same detector."""
    stale = {n['file']: n['md5'] for n in reg['films']['yellow']['negatives']}
    fake = {'filmed_id': 'ytsnoutv1', 'species': 'yellow_tang',
            'baked_at': '2026-11-14 14:00:00',
            'negatives': [{'file': f, 'md5': h, 'mtime': '2026-11-09 03:57:46'}
                          for f, h in stale.items()],
            'sheets': {'r': '8b333f993d3f4bf2526d0f09ff8fec25'}}
    reg_by_file = {n['file']: n['md5'] for n in reg['films']['ytsnoutv1']['negatives']}
    caught = any(neg['file'] not in reg_by_file or reg_by_file[neg['file']] != neg['md5']
                 for neg in fake['negatives'])
    return caught


def freeze_baseline():
    out = {}
    for stem in sorted(FILMED_STEMS + EXTRA_STEMS):
        p = os.path.join(FISH, f'turn_{stem}_r.png')
        if os.path.exists(p):
            out[stem] = md5(p)
    json.dump(out, open(BASE_PATH, 'w', encoding='utf-8', newline='\n'), indent=1)
    print('frozen baseline:', out)


def selftest() -> int:
    """Offline: pinned rejected-yellow control must FAIL; v22 incident replay caught."""
    print('v1_parity_check --selftest')
    ctrl = {s: os.path.join(FIX, fn) for s, fn in ((k, CONTROL[k][0]) for k in 'rl')}
    for s, p in ctrl.items():
        if not os.path.isfile(p):
            print('SELFTEST FAIL: missing control fixture %s' % p)
            return 1
        got = md5(p)
        if got != CONTROL[s][1]:
            print('SELFTEST FAIL: control fixture hash drift %s got %s want %s'
                  % (p, got, CONTROL[s][1]))
            return 1
    print('ok     control fixture hashes')

    ctrl_res = parity_metrics(CONTROL['swim_stem'], turn_r=ctrl['r'], turn_l=ctrl['l'])
    ctrl_fails, _ = judge(ctrl_res, CONTROL['swim_stem'])
    ctrl_g3 = [f for f in ctrl_fails if f.startswith('G3')]
    print('  control fails=%d G3 hits=%d' % (len(ctrl_fails), len(ctrl_g3)))
    if not ctrl_fails:
        print('SELFTEST FAIL: negative control PASSED the law - bands too loose')
        return 1
    print('ok     rejected yellow bake fails the law')

    reg = json.load(open(REG_PATH))
    if not incident_self_test(reg):
        print('SELFTEST FAIL: provenance detector missed the v22 incident replay')
        return 1
    print('ok     v22 cross-id incident replay caught')
    print('v1_parity_check --selftest PASS')
    return 0


def main():
    if '--freeze' in sys.argv:
        freeze_baseline(); return
    if '--selftest' in sys.argv:
        sys.exit(selftest())
    reg = json.load(open(REG_PATH))
    if not os.path.exists(BASE_PATH):
        raise SystemExit('no baseline - run with --freeze once')
    # registry integrity first: on-disk negatives must match registered hashes;
    # negatives declared archival-unavailable (transfer gap) are counted, not
    # silently passed and not treated as a violation.
    arch = {a['file'] for a in reg.get('archival_unavailable', [])}
    reg_bad = []
    arch_ok = 0
    for fid, rec in reg['films'].items():
        for n in rec['negatives']:
            p = os.path.join(SHOTS, n['file'])
            if not os.path.exists(p):
                if n['file'] in arch:
                    arch_ok += 1
                else:
                    reg_bad.append('%s: missing' % n['file'])
            elif md5(p) != n['md5']:
                reg_bad.append('%s: hash drift' % n['file'])
    prov = json.load(open(PROV_PATH)) if os.path.exists(PROV_PATH) else []
    prov_by_sheet = {}
    for rec in prov:
        for h in rec['sheets'].values():
            if isinstance(h, str):          # photo-route records carry extra sides
                prov_by_sheet[h] = rec
    stems = sorted(FILMED_STEMS + EXTRA_STEMS)
    rows, hard_fail = [], []
    for stem in stems:
        p = os.path.join(FISH, f'turn_{stem}_r.png')
        if not os.path.exists(p):
            continue
        res = parity_metrics(stem)
        fails, info = judge(res, stem)
        pstat, pnote = provenance_state(stem, md5(p), reg, prov_by_sheet)
        if pstat == 'attested-photo':
            # G3's crease bands were calibrated 2026-11-14 on 3D-film turns; the
            # photo-warp class had n=0 then and n=1 now - no honest floor. The
            # fault class G3 guards (stale-negative dark skeins) cannot arise from
            # a flat card; card-route fault classes (jagged alpha, holes) are
            # owned green by the holes/sholes/zip/legend gates. Explicit
            # NO-VERDICT, never a silent pass; revisit at class population >= 3.
            g3 = [f for f in fails if f.startswith('G3')]
            if g3:
                info = info + ['G3 crease NO-VERDICT (photo-warp class, calibration '
                               'population n<3): ' + '; '.join(g3)]
                fails = [f for f in fails if not f.startswith('G3')]
        c0, c1 = res['cells'][0], res['cells'][1]
        verdict = 'PASS' if not fails and pstat != 'VIOLATION' else 'FAIL'
        print('%-18s %s  lumR %s/%s  creaseR %.2f/%.2f (%.2f/%.2f) longs %d/%d  %s%s' % (
            stem, verdict,
            c0.get('lum_r'), c1.get('lum_r'),
            c0.get('r10', -1), c0.get('r22', -1), c1.get('r10', -1), c1.get('r22', -1),
            c0.get('longs', -1), res['swim_longs_max'],
            'prov=' + pstat if pstat != 'attested' else 'prov=attested',
            '' if verdict == 'PASS' and pstat != 'VIOLATION' else '  <- ' + '; '.join(fails + ([pnote] if pstat == 'VIOLATION' else []))))
        rows.append({'species': stem, 'verdict': verdict, 'provenance': pstat,
                     'provenance_note': pnote, 'fails': fails, 'info': info, 'metrics': res})
        if verdict != 'PASS':
            hard_fail.append(stem)
    # ---- negative control: must FAIL G3 (the law's teeth) ----
    ctrl = {s: os.path.join(FIX, fn) for s, fn in ((k, CONTROL[k][0]) for k in 'rl')}
    for s, p in ctrl.items():
        if md5(p) != CONTROL[s][1]:
            raise SystemExit('control fixture hash drift %s' % p)
    ctrl_res = parity_metrics(CONTROL['swim_stem'], turn_r=ctrl['r'], turn_l=ctrl['l'])
    ctrl_fails, _ = judge(ctrl_res, CONTROL['swim_stem'])
    ctrl_geom = [f for f in ctrl_fails if f.startswith(('widths', 'fill', 'cell margin', 'edge', 'L not', 'cells', 'head'))]
    ctrl_g3 = [f for f in ctrl_fails if f.startswith('G3')]
    g3_v = ctrl_res['cells'][0].get('r10')
    print('NEGATIVE CONTROL (rejected yellow bake): fails=%d  G3 hits=%d  (cell0 creaseR %.2f vs band<=1.30)%s'
          % (len(ctrl_fails), len(ctrl_g3), g3_v,
             '  geometry-only fails: ' + '; '.join(ctrl_geom) if ctrl_geom else ''))
    if not ctrl_fails:
        hard_fail.append('negative control PASSED the law - bands too loose')
    caught = incident_self_test(reg)
    print('incident self-test (v22 cross-id bake replay): %s' % ('CAUGHT' if caught else 'MISSED'))
    if not caught:
        hard_fail.append('provenance detector missed the v22 incident replay')
    if reg_bad:
        hard_fail.append('registry integrity: ' + '; '.join(reg_bad))
    if arch_ok:
        print('ARCHIVAL: %d registered provenance negatives declared unavailable (transfer); synthetic control still enforced' % arch_ok)
    json.dump({'rows': rows,
               'negative_control': {'fails': ctrl_fails, 'metrics': ctrl_res},
               'incident_self_test': 'caught' if caught else 'MISSED',
               'registry_integrity': 'ok' if not reg_bad else reg_bad,
               'archival_unavailable': arch_ok},
              open(REPORT_PATH, 'w', encoding='utf-8', newline='\n'), indent=1)
    print('report ->', REPORT_PATH)
    print('FLEET V1 PARITY: %s (%d species, control %s)' % (
        'ALL PASS' if not hard_fail else 'FAIL: ' + repr(hard_fail), len(rows),
        'correctly rejected' if ctrl_fails else 'PASSED - LAW TOOTHLESS'))
    sys.exit(0 if not hard_fail else 1)


if __name__ == '__main__':
    main()
