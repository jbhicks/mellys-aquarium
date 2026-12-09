# -*- coding: utf-8 -*-
"""turn2_pacing_check.py — FULL-TURN V2 regression gate: a completed turn must
lead to continued travel, and no fish may pace in place.

Born from the tang oscillation defect (v0.25.13): startTurn2 captured the arc
pivot from the velocity AFTER the facing flip had already reversed it, so the
180-degree arc exited moving opposite to where the fish now faced; the next
flip's velocity threshold was then supplied by the previous arc's own exit, so
one U-turn guaranteed the next, forever (measured on the pre-fix build: 453/453
arcs exited opposing their facing; one yellow tang ran a 161-arc chain at the
left wall; the same chain reproduced at night, hour 23.5).

This gate generalizes the check to EVERY species and to the law itself, not
one tang:

  EXIT    every completed v2 arc exits moving toward the facing it turned to
          (exit vx agrees with face; a null-speed exit is tolerated);
  PACING  a chain of >= 3 arcs started within --chain-radius px of each other
          (and < 6 s apart when samples allow) must NET MOVE: >= --travel px
          of displacement across the chain or after it — or the fish leaves
          the screen. A U-turn that leads off-view is the healthy case, not
          a defect; a loop that never nets out IS.

The capture itself is behavior-neutral: prints-only patches (anchors abort on
drift) add a 5 Hz [t2dbg] sampler for every on-screen fish and extend the
existing [turn2] arc start/end prints with id/velocity/facing fields.

Usage:
  python tools/webgl/pilot/turn2_pacing_check.py                 # build instrumented variant from source, run brs-node, judge
  python tools/webgl/pilot/turn2_pacing_check.py --log FILE      # judge an existing capture
  python tools/webgl/pilot/turn2_pacing_check.py --selftest      # offline EXIT plant (no brs-node)
  python tools/webgl/pilot/turn2_pacing_check.py --seconds 600   # longer window (try also a night-hour build)
Requires: Node >= 22 (npx brs-node) for live capture. NEVER deploys anything. Exit 0 = green.
"""
import argparse
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SAMPLE_DT = 0.2   # seconds per [t2dbg] print per fish (dbgT)

# ---------------------------------------------------------------- instrument
MAIN_SHIM = "sub Main()\n    RunScreenSaver()\nend sub\n"  # sim-only entry

HELPERS = '''
' [t2dbg] read-only diagnostic helpers (sim builds made by turn2_pacing_check)
function t2i(n as object) as string
    return stri(Int(n)).trim()
end function
function t2task(f as object) as string
    if f.task = invalid then return "-"
    k = f.task.kind
    if k = "graze" then return "graze@" + t2i(f.task.spot.x) + "/" + t2i(f.task.phase)
    if k = "clean" then return "clean/" + t2i(f.task.phase)
    return k
end function
function t2dbg(f as object, ctx as object) as string
    s = f.artKey + " id" + t2i(f.id) + " x" + t2i(f.x) + " y" + t2i(f.y)
    s = s + " vx" + t2i(f.vx) + " vy" + t2i(f.vy)
    s = s + " face" + t2i(f.face) + " dir" + t2i(f.dir)
    s = s + " cr" + t2i(f.cruise) + " fear" + t2i(f.fear * 100)
    lv = 0
    if f.leaving then lv = 1
    s = s + " lv" + t2i(lv) + " bk" + t2i(f.bucket)
    s = s + " pause" + t2i(f.pauseT * 10) + " dash" + t2i(f.dashT * 10)
    s = s + " turnT" + t2i(f.turnT * 100) + " task=" + t2task(f)
    if f.turn2 = invalid then
        s = s + " arc=-"
    else
        a2 = f.turn2
        s = s + " arc t" + t2i(a2.t * 100) + " d" + t2i(a2.deg) + " ux" + t2i(a2.ux * 100) + " uy" + t2i(a2.uy * 100) + " s" + t2i(a2.sgn)
    end if
    return s
end function
function t2dbgStart(f as object, oldFace as integer) as string
    r = " | id" + t2i(f.id) + " face" + t2i(f.face) + " oldF" + t2i(oldFace) + " task" + t2task(f)
    r = r + " fear" + t2i(f.fear * 100) + " vx" + t2i(f.vx) + " vy" + t2i(f.vy)
    r = r + " dir" + t2i(f.dir)
    return r
end function
'''

PATCHES = [
    ('B-fish-timer', 'turn2: invalid,', 'turn2: invalid, dbgT: 0.0,'),
    ('C-helpers',
     'function dayCycleDebug() as object\n    return { forceHour: -1.0, hoursPerSecond: 0.0 }\nend function',
     'function dayCycleDebug() as object\n    return { forceHour: -1.0, hoursPerSecond: 0.0 }\nend function\n' + HELPERS),
    ('D-sampler',
     '            f.x = f.x + f.vx * dt\n            f.y = f.y + f.vy * dt',
     '            f.x = f.x + f.vx * dt\n            f.y = f.y + f.vy * dt\n'
     '            if f.seen then\n'
     '                f.dbgT = f.dbgT - dt\n'
     '                if f.dbgT <= 0.0 then\n'
     '                    f.dbgT = 0.2\n'
     '                    print "[t2dbg] " + t2dbg(f, ctx)\n'
     '                end if\n'
     '            end if'),
    ('E1-arc-start',
     '" spd0="; Int(spd0); " at "; Int(f.x); ","; Int(f.y)\n',
     '" spd0="; Int(spd0); " at "; Int(f.x); ","; Int(f.y); t2dbgStart(f, oldFace)\n'),
    ('E2-arc-end',
     '"[turn2] "; f.artKey; " arc end cells="; a2.cells; " dur="; a2.t',
     '"[turn2] "; f.artKey; " arc end cells="; a2.cells; " dur="; a2.t '
     '; " | id"; Int(f.id); " x"; Int(f.x); " vx"; Int(f.vx); " vy"; Int(f.vy) '
     '; " face"; Int(f.face); " dir"; Int(f.dir)'),
]


def patch_once(text, old, new, tag):
    n = text.count(old)
    if n != 1:
        old2, new2 = old.replace('\n', '\r\n'), new.replace('\n', '\r\n')
        if text.count(old2) == 1:
            return text.replace(old2, new2)
        raise SystemExit('anchor %s hit %d times (need 1) — source drifted, update this harness' % (tag, n))
    return text.replace(old, new)


BIAS = ('name: "yellow tang", file: "yellow_tang", group: [2, 3], speed: [38, 58], weight: 11,',
        'name: "yellow tang", file: "yellow_tang", group: [2, 3], speed: [38, 58], weight: 400,')


def build_variant(src_root, out_zip, tag, bias=True):
    work = os.path.join(tempfile.gettempdir(), 't2pc_var_%s' % tag)
    if os.path.exists(work):
        shutil.rmtree(work)
    os.makedirs(work)
    for d in ('source', 'components', 'images'):
        s = os.path.join(src_root, d)
        if os.path.isdir(s):
            shutil.copytree(s, os.path.join(work, d))
    mf = os.path.join(src_root, 'manifest')
    if os.path.exists(mf):
        shutil.copy(mf, os.path.join(work, 'manifest'))
    # sim-only: brs-engine/brs-node do not dispatch RunScreenSaver; production
    # ships NO Main by the picker rule (main.brs) and stays untouched.
    open(os.path.join(work, 'source', 'zz_sim_main.brs'), 'w').write(MAIN_SHIM)
    p = os.path.join(work, 'source', 'main.brs')
    s = open(p, encoding='utf-8').read()
    env_path = os.path.join(work, 'source', 'environment.brs')
    env = open(env_path, encoding='utf-8').read() if os.path.exists(env_path) else ''
    behavior_path = os.path.join(work, 'source', 'fish_behavior.brs')
    behavior = open(behavior_path, encoding='utf-8').read() if os.path.exists(behavior_path) else ''
    for tag_, old, new in PATCHES:
        if tag_ == 'C-helpers':
            env = patch_once(env, old, new, tag_)
        elif tag_ == 'E1-arc-start':
            behavior = patch_once(behavior, old, new, tag_)
        else:
            s = patch_once(s, old, new, tag_)
    if bias:
        # deterministic capture population: without a nudge the species lottery
        # can skip the turn2 species for minutes. Laws still judge EVERY fish.
        catalog_path = os.path.join(work, 'source', 'fish_catalog.brs')
        catalog = open(catalog_path, encoding='utf-8').read()
        catalog = patch_once(catalog, BIAS[0], BIAS[1], 'F-bias')
        open(catalog_path, 'w', encoding='utf-8', newline='').write(catalog)
    open(p, 'w', encoding='utf-8', newline='').write(s)
    if env_path:
        open(env_path, 'w', encoding='utf-8', newline='').write(env)
    if behavior_path:
        open(behavior_path, 'w', encoding='utf-8', newline='').write(behavior)
    with zipfile.ZipFile(out_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
        for base, _, files in os.walk(work):
            for fn in files:
                fp = os.path.join(base, fn)
                zf.write(fp, os.path.relpath(fp, work).replace('\\', '/'))
    shutil.rmtree(work)
    return out_zip


def instrument_zip(src_zip, out_zip, bias=True):
    """Same prints-only instrumentation + sim-only Main shim as build_variant,
    but applied to a PREBUILT zip's bytes — used to judge the exact production
    package (dist/aquarium.zip), not a source-tree reconstruction of it."""
    work = tempfile.mkdtemp(prefix='t2pc_zip_')
    with zipfile.ZipFile(src_zip) as z:
        z.extractall(work)
    open(os.path.join(work, 'source', 'zz_sim_main.brs'), 'w').write(MAIN_SHIM)
    p = os.path.join(work, 'source', 'main.brs')
    s = open(p, encoding='utf-8').read()
    env_path = os.path.join(work, 'source', 'environment.brs')
    env = open(env_path, encoding='utf-8').read() if os.path.exists(env_path) else ''
    behavior_path = os.path.join(work, 'source', 'fish_behavior.brs')
    behavior = open(behavior_path, encoding='utf-8').read() if os.path.exists(behavior_path) else ''
    for tag_, old, new in PATCHES:
        if tag_ == 'C-helpers':
            env = patch_once(env, old, new, tag_)
        elif tag_ == 'E1-arc-start':
            behavior = patch_once(behavior, old, new, tag_)
        else:
            s = patch_once(s, old, new, tag_)
    if bias:
        catalog_path = os.path.join(work, 'source', 'fish_catalog.brs')
        catalog = open(catalog_path, encoding='utf-8').read()
        catalog = patch_once(catalog, BIAS[0], BIAS[1], 'F-bias')
        open(catalog_path, 'w', encoding='utf-8', newline='').write(catalog)
    open(p, 'w', encoding='utf-8', newline='').write(s)
    if env_path:
        open(env_path, 'w', encoding='utf-8', newline='').write(env)
    if behavior_path:
        open(behavior_path, 'w', encoding='utf-8', newline='').write(behavior)
    with zipfile.ZipFile(out_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
        for base, _, files in os.walk(work):
            for fn in files:
                fp = os.path.join(base, fn)
                zf.write(fp, os.path.relpath(fp, work).replace('\\', '/'))
    shutil.rmtree(work)
    return out_zip


# ------------------------------------------------------------------- capture
def run_sim(zip_path, log_path, seconds):
    print('[gate] running brs-node %s for %ds -> %s'
          % (os.path.basename(zip_path), seconds, log_path))
    cmd = 'npx brs-node "%s" -a 60 -l "%s"' % (zip_path, log_path)
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, shell=True)
    try:
        proc.wait(timeout=seconds)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=10)


# -------------------------------------------------------------------- parse
LINE_S = re.compile(r'\[turn2\] (\S+) arc start t0 dur=\s*(\S+) sgn=\s*(-?\d+) '
                    r'spd0=\s*(-?\d+) at\s*(-?\d+),\s*(-?\d+)'
                    r'(?: \| id\s*(-?\d+) face\s*(-?\d+) oldF\s*(-?\d+) task(\S+) fear\s*(-?\d+) vx\s*(-?\d+) vy\s*(-?\d+) dir\s*(-?\d+))?')
LINE_E = re.compile(r'\[turn2\] (\S+) arc end cells=(\S+) dur=\s*(\S+)'
                    r'(?: \| id\s*(-?\d+) x\s*(-?\d+) vx\s*(-?\d+) vy\s*(-?\d+) face\s*(-?\d+) dir\s*(-?\d+))?')
LINE_D = re.compile(r'\[t2dbg\] (\S+) id(-?\d+) x(-?\d+) y(-?\d+) vx(-?\d+) vy(-?\d+) '
                    r'face(-?\d+) dir(-?\d+) cr(-?\d+) fear(-?\d+) lv(\d+) bk(\d+) '
                    r'pause(-?\d+) dash(-?\d+) turnT(-?\d+) task=(\S+)'
                    r'(?: arc t(-?\d+) d(-?\d+) ux(-?\d+) uy(-?\d+) s(-?\d+))?')


def parse(path):
    arcs, dbg, open_arc = [], [], {}
    with open(path, encoding='utf-8', errors='replace') as fh:
        for ln, line in enumerate(fh):
            m = LINE_S.search(line)
            if m:
                g = m.groups()
                d = dict(sp=g[0], line=ln, sgn=int(g[2]), x=int(g[4]), y=int(g[5]))
                if g[6]:
                    d.update(id=int(g[6]), face=int(g[7]), oldF=int(g[8]), task=g[9],
                             fear=int(g[10]), vx=int(g[11]))
                open_arc[(d['sp'], d.get('id'))] = d
                continue
            m = LINE_E.search(line)
            if m:
                g = m.groups()
                d = open_arc.pop((g[0], int(g[3]) if g[3] else None), None)
                if d is None:
                    continue
                if g[4] is None:      # unextended end line: cannot judge
                    continue
                d.update(end_line=ln, id=int(g[3]), ex=int(g[4]), evx=int(g[5]),
                         evy=int(g[6]), eface=int(g[7]))
                arcs.append(d)
                continue
            m = LINE_D.search(line)
            if m:
                g = m.groups()
                dbg.append(dict(line=ln, sp=g[0], id=int(g[1]), x=int(g[2]), y=int(g[3]),
                                vx=int(g[4]), face=int(g[6]), task=g[15]))
    return arcs, dbg


# ------------------------------------------------------------------ verdict
def judge(arcs, dbg, travel_px, chain_r, chain_gap_s):
    """returns (fail_lines, summary_lines, hard_harness_error)"""
    fails, summary = [], []
    if not any(a.get('id') is not None for a in arcs):
        return ['harness: no extended [turn2] arc lines found — wrong capture?'], [], True
    # per-fish 5 Hz timeline (dbgT is a fixed 0.2 s sim timer per fish)
    by_fish = {}
    for d in dbg:
        seq = by_fish.setdefault(d['id'], [])
        d['ts'] = len(seq) * SAMPLE_DT
        seq.append(d)
    summary.append('completed extended arcs judged: %d, fish sampled: %d' % (len(arcs), len(by_fish)))
    from collections import Counter
    sp_n = Counter(a['sp'] for a in arcs)
    summary.append('arcs by species: %s' % (dict(sp_n) or 'none'))

    # ---- LAW EXIT: the turn's physics must agree with its art
    faults = 0
    for a in arcs:
        if a['evx'] * a['eface'] < -3:
            faults += 1
            if faults <= 8:
                fails.append('EXIT id%s %s: arc@(%d,%d) exits vx=%s while facing=%s'
                             % (a['id'], a['sp'], a['x'], a['y'], a['evx'], a['eface']))
    if faults:
        fails.append('EXIT: %d/%d arcs exited opposing their facing' % (faults, len(arcs)))

    # ---- LAW PACING: a chain of >=3 near-started arcs must NET MOVE. Chained
    # turns themselves are legal (a fish may wind through coral); the defect
    # signature is chained turns with ~zero net displacement, i.e. a trapped
    # loop rather than a U-turn that leads somewhere (or off-screen).
    arc_by_fish = {}
    for a in sorted(arcs, key=lambda a: a['line']):
        arc_by_fish.setdefault(a['id'], []).append(a)
    def sample_at_or_after(tl, line_no):
        for d in tl:
            if d['line'] >= line_no:
                return d
        return None
    for fid, lst in arc_by_fish.items():
        tl = by_fish.get(fid, [])
        i = 0
        while i < len(lst):
            j = i
            while j + 1 < len(lst):
                a, b = lst[j], lst[j + 1]
                sa = sample_at_or_after(tl, a['line']) if tl else None
                sb = sample_at_or_after(tl, b['line']) if tl else None
                near = math.hypot(b['x'] - a['x'], b['y'] - a['y']) < chain_r
                quick = (sa is not None and sb is not None and 0.0 < sb['ts'] - sa['ts'] < chain_gap_s)
                if near and (quick or not tl):
                    j += 1
                else:
                    break
            if j - i + 1 >= 3:
                first, last = lst[i], lst[j]
                chain_disp = math.hypot(last['ex'] - first['x'], 0) if last.get('ex') is not None else 0
                # rate clause: a healthy fish winding through coral still covers
                # ground at a real fraction of cruise (~30+ px/s); a pacing fish
                # inches along (measured defect: ~1.6 px/s over a 161-turn chain)
                chain_slow = False
                if tl and last.get('end_line') is not None:
                    s0 = sample_at_or_after(tl, first['line'])
                    s1 = sample_at_or_after(tl, last['end_line'])
                    if s0 and s1 and s1['ts'] - s0['ts'] > 10.0:
                        chain_slow = chain_disp / (s1['ts'] - s0['ts']) < 8.0
                # progress AFTER the chain: displacement from last exit within 8 s
                prog = 0
                offscreen = False
                if tl and last.get('end_line') is not None:
                    e = sample_at_or_after(tl, last['end_line'])
                    if e is None:
                        offscreen = True
                    else:
                        for d in tl:
                            if d['line'] <= last['end_line']:
                                continue
                            if d['ts'] > e['ts'] + 8.0:
                                break
                            prog = max(prog, abs(d['x'] - last['ex']))
                        else:
                            if tl[-1]['ts'] - e['ts'] < 6.0:
                                offscreen = True   # trace ends while fish on screen soon after: gone
                if not offscreen and (chain_slow or (chain_disp < chain_r and prog < travel_px)):
                    fails.append('PACING id%s %s: %d chained arcs at (%d..%d) net displacement %d px, '
                                 'then %d px in 8s (trapped loop)'
                                 % (fid, first['sp'], j - i + 1, first['x'], last['x'], chain_disp, prog))
            i = j + 1
    return fails, summary, False


def selftest() -> int:
    """Offline: clean EXIT log PASSes; opposing-exit plant must FAIL EXIT law."""
    print('turn2_pacing_check --selftest')
    good = (
        '[turn2] yellow_tang arc start t0 dur= 1.0 sgn= 1 spd0= 40 at 100, 200'
        ' | id 7 face 1 oldF -1 task- fear 0 vx 40 vy 0 dir 1\n'
        '[turn2] yellow_tang arc end cells=5 dur= 1.0'
        ' | id 7 x 180 vx 40 vy 0 face 1 dir 1\n'
    )
    bad = (
        '[turn2] yellow_tang arc start t0 dur= 1.0 sgn= 1 spd0= 40 at 100, 200'
        ' | id 7 face 1 oldF -1 task- fear 0 vx 40 vy 0 dir 1\n'
        '[turn2] yellow_tang arc end cells=5 dur= 1.0'
        ' | id 7 x 180 vx -40 vy 0 face 1 dir 1\n'
    )
    with tempfile.TemporaryDirectory(prefix='t2pc_st_') as td:
        gp = os.path.join(td, 'good.log')
        bp = os.path.join(td, 'bad.log')
        open(gp, 'w', encoding='utf-8').write(good)
        open(bp, 'w', encoding='utf-8').write(bad)
        arcs, dbg = parse(gp)
        fails, _, hard = judge(arcs, dbg, 80, 160, 6.0)
        if hard or fails:
            print('SELFTEST FAIL: clean EXIT log refused')
            for f in fails:
                print(' -', f)
            return 1
        print('ok     clean EXIT log accepted')

        arcs, dbg = parse(bp)
        fails, _, hard = judge(arcs, dbg, 80, 160, 6.0)
        if hard or not any(f.startswith('EXIT') for f in fails):
            print('SELFTEST FAIL: opposing-exit plant not caught')
            for f in fails:
                print(' -', f)
            return 1
        print('ok     opposing EXIT plant refused')
    print('turn2_pacing_check --selftest PASS')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--zip', help='prebuilt zip to instrument-run instead of building from source')
    ap.add_argument('--no-bias', action='store_true',
                    help='do not weight the species lottery toward the turn2 species '
                         '(capture may then contain no arcs at all — the gate reports a harness error)')
    ap.add_argument('--log', help='judge an existing capture log without running the sim')
    ap.add_argument('--selftest', action='store_true',
                    help='offline EXIT plant (no brs-node)')
    ap.add_argument('--seconds', type=int, default=300)
    ap.add_argument('--travel', type=int, default=80, help='px of travel required after a completed turn')
    ap.add_argument('--chain-radius', type=int, default=160)
    args = ap.parse_args()
    if args.selftest:
        sys.exit(selftest())
    tmp = tempfile.mkdtemp(prefix='t2pc_')
    log = args.log
    hard = False
    if log is None:
        if args.zip:
            z = instrument_zip(args.zip, os.path.join(tmp, 'inst_producer.zip'),
                               bias=not args.no_bias)
        else:
            z = build_variant(ROOT, os.path.join(tmp, 'aq_inst.zip'),
                              str(int(time.time())), bias=not args.no_bias)
        log = os.path.join(tmp, 'capture.log')
        run_sim(z, log, args.seconds)
    arcs, dbg = parse(log)
    print('[gate] parsed: %d completed arcs, %d sampler lines (%s)' % (len(arcs), len(dbg), log))
    fails, summary, hard = judge(arcs, dbg, args.travel, args.chain_radius, 6.0)
    for s in summary:
        print('  ', s)
    for f in fails[:40]:
        print('  FAIL', f)
    if len(fails) > 40:
        print('  ... %d more' % (len(fails) - 40))
    if fails:
        print('[gate] RESULT: FAIL — %d violations (capture: %s)' % (len(fails), log))
        return 1
    print('[gate] RESULT: PASS — every completed turn led to continued travel; no pacing chains')
    return 0


if __name__ == '__main__':
    sys.exit(main())
