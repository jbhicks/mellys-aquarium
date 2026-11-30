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
      EXCEPT the human-adjudicated expected reds (excused with their
      provenance recorded in the evidence, never silenced):
        facing  - probe controls self-suspended pending the calibration event
                  (control sheets re-baked 11-18; DECISION-LOG 2026-11-19).
                  Still BLOCKS if the probe explicitly names <stem>.
        pigment - only for clown_wrasse (admission waiver, byte-identical
                  numbers; DECISION-LOG 2026-11-19 clown entry).
        tank    - only for direct-2D-route species with NO studio body: the
                  stage grades a studio J capture, which can never exist for
                  them (documented law, docs/stories/direct-2d-audit.md; the
                  promotion half was queued by DECISION-LOG 2026-11-22 - the
                  fleet-wide tank roll certifies the route instead). Excused
                  ONLY on the exact single-NO-SHOT signature; any other tank
                  red stays blocking, and an UNKNOWN route class blocks stage
                  B before the gate even runs (a blind row is not a pass).

MIRROR LAW (FISH-MOVE-05, 2026-11-28 — unified across all 24 species):
  in-place    _l cell i == fliplr(_r cell i)   (preserves forward frame order 0..N-1)
Whole-strip FLIP_LEFT_RIGHT reverses frame order to N-1..0 (playing the swim
wave backwards tail->head when swimming left) and is a hard FAIL.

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
from frames_law import runtime_frames       # V-38: the swim cell count IS fishFrames()

SWIM_FRAMES = runtime_frames()


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def cell_of(path):
    w, h = Image.open(path).size
    n = SWIM_FRAMES      # V-38: 1320 % 24 == 0 - the old ternary read half-cells
    return w // n, h, n


def mirror_conventions(r, l):
    """(percell_diff, wholeflip_diff) mismatch px under the two laws."""
    n = SWIM_FRAMES      # V-38: same law as cell_of
    cw = r.shape[1] // n
    percell = sum(int((l[:, i * cw:(i + 1) * cw] != np.fliplr(r[:, i * cw:(i + 1) * cw]))
                      .any(axis=2).sum()) for i in range(n))
    return percell, int((l != np.fliplr(r)).any(axis=2).sum())


def mirror_check(cand_r, cand_l, ship_r=None, ship_l=None):
    """FISH-MOVE-05 law: _l MUST be the byte-exact in-place per-cell mirror of _r.
    Whole-strip FLIP_LEFT_RIGHT reverses frame order (N-1..0) and is rejected."""
    cr, cl = (np.asarray(Image.open(p).convert('RGBA')) for p in (cand_r, cand_l))
    if cr.shape != cl.shape:
        return {'ok': False, 'note': '_l size differs from _r'}
    percell, whole = mirror_conventions(cr, cl)
    if percell != 0:
        if whole == 0:
            return {'ok': False, 'percell_diff_px': percell, 'wholeflip_diff_px': whole,
                    'note': 'candidate _l is whole-strip flipped (reverses frame order, FISH-MOVE-05); per-cell mirror required'}
        return {'ok': False, 'percell_diff_px': percell, 'wholeflip_diff_px': whole,
                'note': 'candidate _l is not a byte-exact per-cell mirror of _r'}
    return {'ok': True, 'convention': 'in-place'}


# Tank-stage route law (docs/stories/direct-2d-audit.md, measured: "tank FAILED
# (no shot) - the stage needs a studio J capture of the species, which cannot
# exist without a GLB"). fish_tank_fidelity grades J-fish-<id>.png renders, so
# for a sheet-only species the red is structural: promote stage B must excuse it
# by law, not let NO SHOT masquerade as a fish fault (pink_maomao promotion,
# fleet lane; DECISION-LOG 2026-11-22 queued this promotion-half fix; the
# fleet-wide tank roll owns route certification). Classification is DERIVED
# from data that already exists - the row's studio block (the manifest names
# its GLB there) cross-checked against `class`, no new field. The cross-check
# matters: spotfin + saddle_wrasse are class 2d-photo-route but DO have studio
# bodies and real J shots, so N/A must track the body, never the label alone.
# An unknown class, a missing row, or a class-vs-body contradiction returns
# mode 'unknown' and BLOCKS - a blind row is not a pass (raccoon law,
# fish_tank_fidelity.py).
STUDIO_CLASSES = ('3d-film', 'flat-render-2d')       # studio body mandatory
SHEET_ONLY_CLASSES = ('2d-photo-route', 'photo-cutout-2d')


def tank_route(stem, manifest_path=None):
    """Structural tank classification from the manifest (runs no probe).
    mode 'required' - a studio body exists, so a missing J capture is a due
                      re-shoot and NO SHOT stays blocking;
    mode 'na'       - direct-2D route with no studio body (stage is N/A);
    mode 'unknown'  - cannot be derived: never defaults to either side."""
    path = manifest_path or os.path.join(ROOT, 'tools', 'fish-3d',
                                         'fish_manifest.json')
    try:
        row = json.load(open(path))['fish'].get(stem)
    except (OSError, ValueError, KeyError) as e:
        return {'mode': 'unknown', 'stem': stem,
                'note': 'manifest unreadable (%s) - tank route cannot be '
                        'derived from it' % e.__class__.__name__}
    if not isinstance(row, dict):
        return {'mode': 'unknown', 'stem': stem,
                'note': 'no manifest row for %r (unknown species)' % stem}
    cls = row.get('class')
    studio = row.get('studio') or {}
    body = bool(studio.get('glb_live') or studio.get('glb_v2_rule'))
    if cls in STUDIO_CLASSES:
        if not body:
            return {'mode': 'unknown', 'stem': stem, 'class': cls,
                    'note': 'class %r claims a studio species but the row '
                            'names no studio GLB - fix the manifest, do not '
                            'guess' % cls}
        return {'mode': 'required', 'stem': stem, 'class': cls,
                'note': 'studio body on disk path - tank grades it'}
    if cls in SHEET_ONLY_CLASSES:
        if body:
            return {'mode': 'required', 'stem': stem, 'class': cls,
                    'note': 'sheet-class species WITH a studio body '
                            '(spotfin/saddle_wrasse precedent) - tank grades '
                            'it'}
        return {'mode': 'na', 'stem': stem, 'class': cls,
                'note': 'direct-2D route, no studio body: a studio J capture '
                        'can never exist'}
    return {'mode': 'unknown', 'stem': stem, 'class': cls,
            'note': 'class %r is not a known route class %s - refusing to '
                    'default the tank stage either way'
                    % (cls, (STUDIO_CLASSES + SHEET_ONLY_CLASSES))}


def tank_no_shot_only(section, stem):
    """True iff the tank probe's ONLY complaint is NO SHOT for our own stem -
    the sheet-only-route expectation. Any other line (a real FAIL, a too-small
    shot, a second species) means bytes existed to grade: stays blocking."""
    nos = [ln for ln in section.splitlines() if ' NO SHOT' in ln]
    return (len(nos) == 1 and nos[0].split()[0] == stem
            and not re.search(r'\bFAIL\b|too small', section))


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


def _run_fish_gate(stem, skip_zip):
    cmd = [sys.executable, os.path.join(HERE, 'fish_gate.py'), stem, '--photo']
    if skip_zip:
        cmd.append('--skip-zip')
    # fish_gate output is buffered until the stage completes (verdict parsing
    # needs it); the banner + ~15min browser stages are the progress signal.
    print('== promote stage B: fish_gate %s --photo%s (buffered, slow)'
          % (stem, ' --skip-zip' if skip_zip else ''), flush=True)
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    return r.stdout + r.stderr, r.returncode


def _run_v1_parity():
    return subprocess.run([sys.executable, os.path.join(HERE, 'v1_parity_check.py')],
                          cwd=HERE, capture_output=True, text=True)


def stage_b(stem, skip_zip, gate_runner=None, parity_runner=None):
    """gate_runner/parity_runner: injection seams so the tank-route law can be
    probed structurally (tests in /tmp feed canned gate output); the promoted
    CLI path never passes them and behaves exactly as before."""
    route = tank_route(stem)
    if route['mode'] == 'unknown':
        print('== tank route for %s: UNKNOWN' % stem)
        print('--> BLOCK: %s - stage B refuses to guess (fail loudly, never '
              'default)' % route['note'], flush=True)
        return ({'tank-route': dict(route, ok=False),
                 'fish_gate': {'ok': False,
                               'note': 'not run: tank route unknown'}},
                False)
    out, gate_exit = (gate_runner or _run_fish_gate)(stem, skip_zip)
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
    if 'pigment' in failed and stem == 'queen_angelfish':
        # V-33 waiver (human word 2026-11-29, APPROVALS row 39): excused ONLY on
        # the exact recorded signature - contrast term, coverage passes. Drift
        # re-blocks. Mirrors fish_gate.py pigment stage B.
        sig_ln = [ln for ln in out.splitlines()
                  if ln.startswith('queen_angelfish') and ' FAIL' in ln]
        if len(sig_ln) == 1 and '(con 0.54) keep 127%' in sig_ln[0] \
                and 'NO-VERDICT' not in out:
            excused['pigment'] = ('V-33 waiver, con-0.54/keep-127% signature '
                                  'matched (boldness, not erasure) - human word '
                                  '2026-11-29, APPROVALS row 39')
            failed.remove('pigment')
    if 'tank' in failed:
        if route['mode'] != 'na':
            pass                       # studio species: NO SHOT is a due re-shoot
        else:
            sec = re.search(r'^== tank ==\n(.*?)\n--> ', out, re.M | re.S)
            if sec and tank_no_shot_only(sec.group(1), stem):
                excused['tank'] = ('N/A (direct-2D route, class %s): no studio '
                                   'body, NO SHOT is structural - fleet-wide '
                                   'tank roll certifies the route '
                                   '(direct-2d-audit.md, DECISION-LOG 2026-11-22)'
                                   % route['class'])
                failed.remove('tank')
                print('--> tank: N/A (direct-2D route, class %s) - no studio '
                      'body exists, a studio J capture can never exist; the '
                      'fleet-wide tank roll owns this route\'s certification'
                      % route['class'])
            else:
                print('--> tank FAILED beyond the NO-SHOT signature - route N/A '
                      'excuses nothing here, red stands')
    checks = {'fish_gate': {'ok': not failed, 'exit': gate_exit,        # only UNEXCUSED reds block
                            'failed_stages': failed, 'excused_expected_reds': excused}}
    ok = not failed
    checks['tank-route'] = dict(route, ok=True)
    pr = (parity_runner or _run_v1_parity)()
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
