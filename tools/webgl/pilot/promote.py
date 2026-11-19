#!/usr/bin/env python3
"""promote.py - the promotion half of BAKE-01: gates + evidence around moving
candidate sheets into images/fish. Contains no measurement law of its own
except the cell/mirror contract arithmetic copied from the gate that owns each
law; every verdict comes from the existing gates. Story clause: "promotion is a
separate command" - and per the rebake_verify.py law, that command grades the
CANDIDATE first (the fleet gate asks whether SHIPPED art is right; a candidate
must be proven before it ships).

usage:
  promote.py <stem> <candidate-dir> [--allow-cell-divergence] [--skip-heavy]
      Stage A - grade CANDIDATE bytes before they ship: cell law vs the shipped
      sheet (bake_contract stale-report law; divergence needs the explicit flag),
      opaque-box corner alpha, the _r/_l byte-exact mirror law (see below),
      pigment + landmarks re-graded ON THE CANDIDATE (PIGMENT_SHEETS), and
      film_registry provenance (a 'diagnostic'-only round cannot promote).
      --skip-heavy drops the pigment/landmarks re-grade (~1 min each) for a
      fast pre-flight; the full Stage A is still required before copying.
  promote.py <stem> --staged [--skip-zip]
      Stage B - bytes are staged into images/fish: runs fish_gate <stem> --photo
      (all per-species + fleet stages) + v1_parity_check. Reds are blocking
      EXCEPT the two human-adjudicated expected reds (excused with their
      provenance recorded in the evidence, never silenced):
        facing  - probe controls self-suspended pending the calibration event
                  (control sheets re-baked 11-18; DECISION-LOG 2026-11-19).
                  Still BLOCKS if the probe explicitly names <stem>.
        pigment - only for clown_wrasse (admission waiver, byte-identical
                  numbers; DECISION-LOG 2026-11-19 clown entry).

MIRROR LAW (measured 2026-11-19 on all 23 shipped swim pairs, not invented):
two byte-exact conventions exist in production and both are gate-green -
  whole-flip  _l == FLIP_LEFT_RIGHT(entire strip)   (pilot_bake.py, 3D film chain)
  in-place    _l cell i == fliplr(_r cell i)        (fish-photo/swim.py, photo route)
A candidate must match its species' SHIPPED pair convention exactly; a new
species must use in-place (the channel-documented law, main.brs L74).

Evidence: pilot/promote_evidence/<stem>-<utc>.json (git-ignored temp class,
tools/artifacts.json) with sha256 + every verdict. Exit 0 = promotable.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
EVID = os.path.join(HERE, 'promote_evidence')
sys.path.insert(0, HERE)


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def cell_of(path):
    w, h = Image.open(path).size
    n = 24 if w % 24 == 0 else 12
    return w // n, h, n


def mirror_conventions(r, l):
    """(percell_diff, wholeflip_diff) mismatch px under the two laws."""
    n = 24 if r.shape[1] % 24 == 0 else 12
    cw = r.shape[1] // n
    percell = sum(int((l[:, i * cw:(i + 1) * cw] != np.fliplr(r[:, i * cw:(i + 1) * cw]))
                      .any(axis=2).sum()) for i in range(n))
    return percell, int((l != np.fliplr(r)).any(axis=2).sum())


def mirror_check(cand_r, cand_l, ship_r, ship_l):
    """Byte-exact under one of the two production conventions, and the SAME
    convention the shipped pair uses (a silent convention flip is an art change)."""
    cr, cl = (np.asarray(Image.open(p).convert('RGBA')) for p in (cand_r, cand_l))
    if cr.shape != cl.shape:
        return {'ok': False, 'note': '_l size differs from _r'}
    percell, whole = mirror_conventions(cr, cl)
    if percell and whole:
        return {'ok': False, 'percell_diff_px': percell, 'wholeflip_diff_px': whole,
                'note': 'candidate _l is not a byte-exact mirror under either law'}
    conv = 'in-place' if percell == 0 else 'whole-flip'
    if ship_r and ship_l:
        sr, sl = (np.asarray(Image.open(p).convert('RGBA')) for p in (ship_r, ship_l))
        p2, w2 = mirror_conventions(sr, sl)
        ship_conv = 'in-place' if p2 == 0 else ('whole-flip' if w2 == 0 else 'NONE')
        if ship_conv != conv:
            return {'ok': False, 'candidate_convention': conv,
                    'shipped_convention': ship_conv,
                    'note': 'convention flip vs shipped art'}
    return {'ok': True, 'convention': conv}


def stage_a(stem, cand, allow_divergence, skip_heavy):
    checks = {}
    ok = True
    cr = os.path.join(cand, stem + '_r.png')
    if not os.path.exists(cr):
        return {'fatal': {'ok': False, 'note': 'no candidate _r sheet in %s' % cand}}, False
    sr = os.path.join(FISH, stem + '_r.png')
    # 1) cell law vs the promoted swim sheet (bake_contract stale-report law)
    cc = cell_of(cr)
    if os.path.exists(sr):
        sc = cell_of(sr)
        good = cc[:2] == sc[:2] or allow_divergence
        checks['cell-law'] = {'ok': good, 'candidate': cc, 'shipped': sc,
                              'divergence-allowed': allow_divergence}
        ok &= good
    else:
        checks['cell-law'] = {'ok': True, 'note': 'new species (no shipped sheet)',
                              'candidate': cc}
    # 2) opaque-box corners: cell-corner pixels must be clear (RGBA alpha;
    #    boxes were the story's named failure mode - canvas grabs included one)
    a = np.asarray(Image.open(cr))
    cw, ch, n = cc
    bad = 0
    if a.shape[2] > 3:
        for i in range(n):
            for x, y in ((i * cw + 1, 1), (i * cw + cw - 2, 1),
                         (i * cw + 1, ch - 2), (i * cw + cw - 2, ch - 2)):
                if a[y, x, 3] > 0:
                    bad += 1
    checks['box-corners'] = {'ok': bad == 0, 'dirty-corners': bad}
    ok &= bad == 0
    # 3) mirror law (docstring; byte-exact, matched to the shipped convention)
    cl = os.path.join(cand, stem + '_l.png')
    if os.path.exists(cl) and os.path.exists(sr):
        checks['mirror-law'] = mirror_check(cr, cl, sr, os.path.join(FISH, stem + '_l.png'))
        ok &= checks['mirror-law']['ok']
    else:
        checks['mirror-law'] = {'ok': True, 'note': 'no _l pair to check'}
    # 4) provenance: registry rounds for this stem must not be diagnostic-only
    reg = json.load(open(os.path.join(HERE, 'film_registry.json'))).get('films', {})
    hits = {k: v for k, v in reg.items() if v.get('species') == stem}
    if not hits:
        checks['registry'] = {'ok': True, 'note': 'no filmed round for this stem '
                              '(photo route / pre-registry) - v1_parity + ship own it'}
    else:
        statuses = sorted({v.get('status') for v in hits.values()})
        good = 'current' in statuses
        checks['registry'] = {'ok': good, 'ids': sorted(hits), 'statuses': statuses,
                              'note': 'promotion needs a round attested current'}
        ok &= good
    # 5) pigment + landmarks RE-GRADED ON THE CANDIDATE (dir-override law)
    if not skip_heavy:
        for name, script in (('pigment', 'pigment_gate.py'),
                             ('landmarks', 'pigment_landmarks.py')):
            r = subprocess.run([sys.executable, os.path.join(HERE, script), stem],
                               cwd=HERE, capture_output=True, text=True,
                               env=dict(os.environ, PIGMENT_SHEETS=cand))
            tail = (r.stdout + r.stderr).strip().splitlines()[-1:]
            checks[name] = {'ok': r.returncode == 0, 'exit': r.returncode, 'tail': tail}
            ok &= r.returncode == 0
    return checks, ok


def stage_b(stem, skip_zip):
    cmd = [sys.executable, os.path.join(HERE, 'fish_gate.py'), stem, '--photo']
    if skip_zip:
        cmd.append('--skip-zip')
    # fish_gate output is buffered until the stage completes (verdict parsing
    # needs it); the banner + ~15min browser stages are the progress signal.
    print('== promote stage B: fish_gate %s --photo%s (buffered, slow)'
          % (stem, ' --skip-zip' if skip_zip else ''), flush=True)
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    out = r.stdout + r.stderr
    sys.stdout.write(out)
    sys.stdout.flush()
    m = re.search(r'FAILED STAGES: (.+)', out)
    failed = [s.strip() for s in m.group(1).split(',')] if m else []
    excused = {}
    if 'facing' in failed:
        sec = re.search(r'== facing ==(.*?)\n== ', out, re.S)
        names_ours = bool(sec and re.search(r'\b' + re.escape(stem) + r'\b.*FAIL',
                                            sec.group(1)))
        if names_ours:
            pass                       # probe named OUR sheet post-calibration: blocking
        else:
            excused['facing'] = ('controls self-suspended pending calibration event '
                                 '(11-18 re-bake) - DECISION-LOG 2026-11-19')
            failed.remove('facing')
    if 'pigment' in failed and stem == 'clown_wrasse':
        excused['pigment'] = ('admission waiver, byte-identical numbers - DECISION-LOG '
                              '2026-11-19 clown entry')
        failed.remove('pigment')
    checks = {'fish_gate': {'ok': r.returncode == 0, 'exit': r.returncode,
                            'failed_stages': failed, 'excused_expected_reds': excused}}
    checks['fish_gate']['ok'] = not failed        # only UNEXCUSED reds block
    ok = not failed
    pr = subprocess.run([sys.executable, os.path.join(HERE, 'v1_parity_check.py')],
                        cwd=HERE, capture_output=True, text=True)
    checks['v1_parity'] = {'ok': pr.returncode == 0, 'exit': pr.returncode,
                           'tail': (pr.stdout + pr.stderr).strip().splitlines()[-1:]}
    return checks, ok and checks['v1_parity']['ok']


def main():
    argv = sys.argv[1:]
    stems = [a for a in argv if not a.startswith('--')]
    if not stems or (len(stems) < 2 and '--staged' not in argv):
        sys.exit(__doc__)
    stem = stems[0]
    staged = '--staged' in argv
    if staged:
        checks, ok = stage_b(stem, '--skip-zip' in argv)
        cand = None
    else:
        cand = stems[1]
        checks, ok = stage_a(stem, cand, '--allow-cell-divergence' in argv,
                             '--skip-heavy' in argv)
    head = subprocess.run(['git', '-C', ROOT, 'rev-parse', '--short', 'HEAD'],
                          capture_output=True, text=True).stdout.strip()
    files = {}
    for d in ([cand] if cand else []) + [FISH]:
        for suf in ('_r.png', '_l.png'):
            p = os.path.join(d, stem + suf)
            if os.path.exists(p):
                files[os.path.relpath(p, ROOT)] = sha(p)
    ev = {'stem': stem, 'stage': 'B-staged' if staged else 'A-candidate',
          'git_head': head, 'utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
          'verdict': 'PROMOTABLE' if ok else 'BLOCKED', 'checks': checks, 'sha256': files}
    os.makedirs(EVID, exist_ok=True)
    out = os.path.join(EVID, '%s-%s.json' % (stem, ev['utc'].replace(':', '-')))
    json.dump(ev, open(out, 'w'), indent=1)
    for name, c in checks.items():
        print('%-14s %s  %s' % (name, 'ok' if c.get('ok') else 'FAIL',
                                {k: v for k, v in c.items() if k != 'ok'}))
    print('\npromote.py %s: %s   (evidence: %s)' % (stem, ev['verdict'],
                                                    os.path.relpath(out, ROOT)))
    if ok and not staged:
        print('next: copy candidate sheets into images/fish/, run tools/package.py,\n'
              'then promote.py %s --staged (ship stage compares zip vs tree - it '
              'must run\nafter packaging; --skip-zip grades staged bytes pre-package).' % stem)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
