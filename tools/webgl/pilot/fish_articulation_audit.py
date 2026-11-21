"""FISH-MOVE-03 step 1: the MODEL-SPACE articulation audit (file-level, read-only).

WHY THIS EXISTS. The screen-space half of the gait audit already ships:
sheet_gait_probe.py (wave direction off the baked pixels) and
baked_tail_flutter_probe.py (where the non-rigid whip concentrates). But the
live law runs per ASSET: main.js mixes `s = mix(aFish.y, 1-aFish.y, uFlip)`
and grows `amp = 0.26*uAmp*pow((s-0.16)/0.84, 2.2)` along that authored s.
Nothing in the repo measured, per production file, (a) whether the authored
s attribute registers along the body axis at all, (b) whether spec.flip is
consistent with the attribute's direction (flip is a per-asset CORRECTION -
a flip on a correctly-ordered attribute mirrors the wave at runtime, the
puffer-class defect the story names), or (c) WHERE the fin-flagged membrane
sits along the body: a fish with no fin vertices past the tail cannot show
the caudal flutter law no matter how well the sheet films.
This is diagnosis, not a gate: no threshold here convicts art. Whatever it
finds feeds the FISH-MOVE-03 plan gate.

LAWS
  axis      corr(s, z) must be strongly NEGATIVE on every studio-mapped file:
            s grows toward the tail, the tail is local -Z (raw synthesis law:
            s = (bb.max.z - z)/len). Weak |corr| = s is not a clean body-axis
            registration - report as instrument-blind, never as art fault.
  flip      if corr>0 (attribute authored tail-first), the file is only lawful
            with spec.flip=1 in main.js; corr<0 with flip=1 is a runtime
            MIRROR of a correct attribute - that is the reversed-wave class.
  caudal    report fin-flagged share past the tail (s>0.85) - the membrane the
            flutter law needs. Raw sculpts (synthesized fin=0 by design) are
            reported, never failed - fish_topology_probe's exception law.

usage: fish_articulation_audit.py        # fleet, from the studio GLB map
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
from fish_topology_probe import (accessor, is_raw_sculpt, parse_glb,  # noqa: E402
                                 studio_glb_map)

MAIN_JS = os.path.join(ROOT, 'tools', 'webgl', 'main.js')


def spec_flips():
    """id -> flip bool, read from the live FLEET registry rows in main.js."""
    txt = open(MAIN_JS, encoding='utf-8').read()
    out = {}
    for m in re.finditer(r"\{ id: '(\w+)'[^}]*\}", txt):
        out[m.group(1)] = 1 if 'flip: true' in m.group(0) else 0
    return out


def attrs(path):
    """Concatenated (COLOR_0 r=fin, g=s normalized as the shader reads them, z)
    across primitives, or None when the file carries no COLOR_0 (raw sculpt)."""
    j, binbuf = parse_glb(path)
    fin, s, z = [], [], []
    has_c0 = False
    for g in j.get('meshes', []):
        for p in g.get('primitives', []):
            ai = p.get('attributes', {}).get('COLOR_0')
            if ai is None:
                continue
            has_c0 = True
            c = accessor(j, binbuf, ai)
            # three.js normalizes integer COLOR_0 on upload; accessor() already
            # divides by the type span when `normalized` is set.
            pi = p['attributes']['POSITION']
            pos = accessor(j, binbuf, pi)
            n = min(len(c), len(pos))
            fin.append(c[:n, 0])
            s.append(c[:n, 1])
            z.append(pos[:n, 2])
    if not has_c0:
        return None
    return np.concatenate(fin), np.concatenate(s), np.concatenate(z)


def main():
    flips = spec_flips()
    rows = []
    for sp, path in sorted(studio_glb_map().items()):
        name = os.path.basename(path)
        a = attrs(path)
        if a is None:
            rows.append((sp, name, 'RAW (synthesized fin=0 by design) - reported only', ''))
            continue
        fin, s, z = a
        corr = float(np.corrcoef(s, z)[0, 1])
        flip = flips.get(sp)
        notes = []
        if abs(corr) < 0.5:
            verdict = 'AXIS-BLIND'
            notes.append('|corr| %.2f - s not a clean body-axis registration' % corr)
        elif corr > 0:
            verdict = 'OK' if flip == 1 else 'UNFLIPPED-TAIL-FIRST'
            if flip == 1:
                notes.append('authored tail-first, spec.flip compensates (lawful)')
            else:
                notes.append('s grows toward the nose and NO flip - runtime wave would run head-first')
        else:  # corr < 0: attribute nose->tail already correct
            verdict = 'FLIP-MIRROR' if flip == 1 else 'OK'
            if flip == 1:
                notes.append('correct attribute but spec.flip ON - runtime mirror (puffer class)')
        # where the membrane is: fin share past the tail vs total fin share
        fs = fin > 0.5
        tot = float(fs.mean())
        past = float(fs[s > 0.85].sum() / max(fs.sum(), 1))
        notes.append('fin %.1f%% of verts, %.0f%% of it past the tail' % (tot * 100, past * 100))
        if tot > 0 and past < 0.05:
            notes.append('no caudal membrane flagged - tail flutter law cannot read')
        rows.append((sp, name, verdict, 'corr %.2f flip %s; %s' % (corr, flip, '; '.join(notes))))
    w = max(len(r[0]) for r in rows)
    bad = 0
    for sp, name, verdict, detail in rows:
        mark = '  ' if verdict in ('OK',) or verdict.startswith('RAW') else '!!'
        bad += mark == '!!'
        print('%s %-14s %-10s %s' % (mark, sp.ljust(w), verdict, detail))
    print('\narticulation audit: %d species, %d flagged (diagnosis only - feeds the plan gate)'
          % (len(rows), bad))


if __name__ == '__main__':
    main()
