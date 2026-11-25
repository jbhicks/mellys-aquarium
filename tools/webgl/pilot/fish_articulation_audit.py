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

STEP 1b (MOTION): the story asks to instrument head/peduncle/caudal/tip MOTION
in model space, not just attribute registration. The live x-wave is a pure
function of runtime s (amp(s)*sin(2pi(ph - 0.80s - lag(s)))), so per-region
motion is computable from each asset's own (fin, s) vertex distribution with
no render: a region's coherent motion is the complex mean of its vertices'
amp*exp(-i*2pi*theta(s)); its |mean| is the rigid-equivalent amplitude (a wide
s-spread cancels = membrane FLEXES, the trail the viewer story wants) and its
angle gives the peak phase. Law constants are PARSED from main.js (never
hand-copied - the exec-the-gate lesson): if the shader moves, this aborts.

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
FISH_JS = os.path.join(ROOT, 'tools', 'webgl', 'fish.js')
FISH_SHADER_JS = os.path.join(ROOT, 'tools', 'webgl', 'fish-shader.js')


def spec_flips():
    """id -> flip bool, read from the live FLEET registry rows in fish.js.

    SPECIES moved verbatim into fish.js (2026-11-25); concatenate main.js first so a row that stays there
    still parses (fish_axis_probe.fleet / manifest_build.studio_tables precedent)."""
    txt = open(MAIN_JS, encoding='utf-8').read() + '\n' + open(FISH_JS, encoding='utf-8').read()
    out = {}
    for m in re.finditer(r"\{ id: '(\w+)'[^}]*\}", txt):
        out[m.group(1)] = 1 if 'flip: true' in m.group(0) else 0
    return out


def wave_law():
    """The x-wave/flutter constants PARSED from the live shader in fish-shader.js
    (the amp/lag law text moved out of main.js with the 2026-11-25 shader carve).

    Never hand-copied (the exec-the-gate lesson from the tone campaign): if
    the law text moves, this aborts instead of measuring a dead expression."""
    txt = open(FISH_SHADER_JS, encoding='utf-8').read()
    pats = {
        'amp': r'float amp = ([\d.]+) \* uAmp \* pow\(clamp\(\(s - ([\d.]+)\) / ([\d.]+), 0\.0, 1\.0\), ([\d.]+)\) \* uLen',
        'lag': r'float lag = ([\d.]+) \* pow\(clamp\(\(s - ([\d.]+)\) / ([\d.]+), 0\.0, 1\.0\), ([\d.]+)\)',
        'xslope': r'amp \* sin\(6\.2831853 \* \(ph - ([\d.]+) \* s - lag\)\)',
        'tail': r'float tail = clamp\(\(s - ([\d.]+)\) / ([\d.]+), 0\.0, 1\.0\) \* ([\d.]+) \* uLen',
        'yslope': r'tail \* sin\(6\.2831853 \* \(ph - ([\d.]+) \* s - lag \* ([\d.]+)\)\)',
    }
    out = {}
    for key, pat in pats.items():
        m = re.search(pat, txt)
        if not m:
            sys.exit('WAVE LAW MOVED in fish-shader.js (%s pattern not found) - '
                     're-derive this instrument before trusting any number' % key)
        out[key] = [float(v) for v in m.groups()]
    return out


def motion(fin, s, flip, law):
    """Per-region coherent motion from the asset's own (fin, s) distribution.

    Returns name -> (coherent amp in uLen units, peak phase in cycles,
    y-flutter amp) for head / peduncle (non-fin) and caudal / tip (fin).
    Complex-mean magnitude is the point: a region spread wide in s partially
    cancels - that is the membrane flexing instead of translating."""
    sr = 1.0 - s if flip == 1 else s
    ac, ap, aq, ae = law['amp']
    lc, lp, lq, le = law['lag']
    amp = ac * np.clip((sr - ap) / aq, 0.0, 1.0) ** ae
    lag = lc * np.clip((sr - lp) / lq, 0.0, 1.0) ** le
    xs = law['xslope'][0]
    Ax = amp * np.exp(-2j * np.pi * (xs * sr + lag))
    tp, tq, tc = law['tail']
    ys, yl = law['yslope']
    Ay = (tc * np.clip((sr - tp) / tq, 0.0, 1.0)
          * np.exp(-2j * np.pi * (ys * sr + yl * lag)))
    f = fin > 0.5
    regs = {'head': (~f) & (sr <= 0.25),
            'ped': (~f) & (sr >= 0.72) & (sr <= 0.90),
            'caud': f & (sr > 0.85),
            'tip': f & (sr >= 0.95)}
    out = {}
    for name, m in regs.items():
        if m.sum() < 30:
            out[name] = None
            continue
        cx = Ax[m].mean()
        out[name] = (abs(cx) / ac, (-np.angle(cx) / (2 * np.pi)) % 1.0,
                     abs(Ay[m].mean()) / ac)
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
    law = wave_law()
    rows, mrows = [], []
    for sp, path in sorted(studio_glb_map().items()):
        name = os.path.basename(path)
        a = attrs(path)
        if a is None:
            rows.append((sp, name, 'RAW (synthesized fin=0 by design) - reported only', ''))
            mrows.append((sp, None))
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
        mrows.append((sp, motion(fin, s, flip, law)))
    w = max(len(r[0]) for r in rows)
    bad = 0
    for sp, name, verdict, detail in rows:
        mark = '  ' if verdict in ('OK',) or verdict.startswith('RAW') else '!!'
        bad += mark == '!!'
        print('%s %-14s %-10s %s' % (mark, sp.ljust(w), verdict, detail))
    # ---- step 1b: MOTION (live law at uAmp=uLen=1; lag = peak-phase
    # difference in cycles, + = the downstream region peaks LATER = trailing) ----
    print('\n== MOTION: head->ped propagation, ped->caudal TRAIL (the viewer-story law) ==')
    mbad = 0
    for sp, mt in mrows:
        if mt is None:
            print('   %-14s RAW (fin=0 synthesized - membrane law has no subject)' % sp)
            continue
        ped, caud, head, tip = mt['ped'], mt['caud'], mt['head'], mt['tip']
        if ped is None:
            mbad += 1
            print('!! %-14s NO-PEDUNCLE (non-fin verts absent from s 0.72-0.90 - the lag '
                  'law has no trunk anchor)' % sp)
            continue
        if caud is None:
            mbad += 1
            print('!! %-14s NO-CAUDAL-MEMBRANE (fin verts absent past s=0.85 - trail and '
                  'flutter laws cannot read on this asset)' % sp)
            continue
        d_hp = (ped[1] - head[1]) % 1.0 if head else float('nan')
        d_pc = (caud[1] - ped[1]) % 1.0
        tip_y = tip[2] if tip else 0.0
        if d_pc < 0.02:
            mbad += 1
            mark, note = '!!', 'IN-PHASE (caudal rigid with peduncle)'
        elif d_pc >= 0.5:
            mbad += 1
            mark, note = '!!', 'LEADING (tail peaks before peduncle - reversed class)'
        else:
            mark, note = '  ', 'trailing'
        print('%s %-14s head->ped %.2f cyc  ped->caud %.2f cyc  coherent amp ped %.3f'
              ' caud %.3f (x%.2f)  tip flutter-y %.4f  [%s]'
              % (mark, sp, d_hp, d_pc, ped[0], caud[0], caud[0] / ped[0], tip_y, note))
    print('\narticulation audit: %d species, %d flagged registration, %d flagged motion'
          ' (diagnosis only - feeds the plan gate)' % (len(rows), bad, mbad))


if __name__ == '__main__':
    main()
