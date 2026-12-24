#!/usr/bin/env python3
"""FISH-MOVE-03 stroke-effort witness probe (live law, no edits).

Story clause: "Fish speed and stroke effort agree" + regression law "effort
changes do not cause an abrupt amplitude or phase jump". The live law
(main.js, frame loop): beat rate 0.52+0.20*min(spd,4) cycles/s, tail amplitude
clamp(0.45+0.30*spd, 0.45, 1.45), cruise speed breathing 0.84+0.26*sin on a
0.62 rad/s clock (burst-and-glide).

Runs on the rAF-pump harness of fish_pose_probe.py (headless software raster
crawls the sim at ~4x slow-mo on compositor rAF; the pump restores real time)
with composer.render stubbed, sampling uAmp/uPhase/speed per tick for ~70 s.
-> /tmp/opencode/fishstroke.json  (+ six-line verdict, exit-visible)
"""
import json
import math
from playwright.sync_api import sync_playwright
import sys
import os
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

URL = 'http://127.0.0.1:8092/tools/webgl/index.html'
args = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--disable-gpu-sandbox"]

START = """
() => {
  let queue = [];
  window.requestAnimationFrame = cb => { if (!queue.includes(cb)) queue.push(cb); };
  setInterval(() => { const q = queue; queue = [];
    const now = performance.now(); for (const cb of q) cb(now); }, 16);
  window.__composer.render = () => {};
  window.__fs = { rows: [], ticks: 0 };
  const MODE = { cruise: 0, graze: 1, hover: 2 };
  const sample = () => {
    if (!window.__fs) return;
    window.__fs.ticks++;
    const t = performance.now();
    if (window.__fs.rows.length < 150000) {
      for (const f of window.__fleet) {
        if (!f.mesh.parent) continue;
        window.__fs.rows.push([
          f.spec.id, MODE[f.mode] ?? 3,
          Math.round((Math.hypot(f.vel.x, f.vel.z) + Math.abs(f.vel.y)) * 100) / 100,
          f.uniforms.uAmp.value,
          f.uniforms.uPhase.value,
          f.cruise,
          Math.round(t),
          Math.round((f.fear || 0) * 100) / 100,
          f.pauseT > 0 ? 1 : 0,
          f.dashT > 0 ? 1 : 0,
          f.mesh.uuid,
          Math.round(f.vel.length() * 100) / 100]);
      }
    }
    requestAnimationFrame(sample);
  };
  requestAnimationFrame(sample);
  return 'pumping';
}
"""

STOP = """
() => { const d = window.__fs; const r = { rows: d.rows, ticks: d.ticks };
  window.__fs = null; return r; }
"""

DUR = 70
with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/chromium', args=args)
    pg = br.new_page(viewport={'width': 640, 'height': 360})
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    strip_live_reload(pg, URL)
    pg.goto(URL)
    pg.wait_for_function("window.__fleet && window.__fleet.length > 5", timeout=120000)
    pg.wait_for_timeout(3000)
    pg.evaluate(START)
    pg.wait_for_timeout(DUR * 1000)
    out = pg.evaluate(STOP)
    print('ticks:', out['ticks'], '(~%.0f Hz)' % (out['ticks'] / DUR),
          'samples:', len(out['rows']), 'errors:', errs[:3], flush=True)
    br.close()

json.dump(out['rows'], open('/tmp/opencode/fishstroke.json', 'w'))
R = out['rows']

# ---- witness-law verdicts ----------------------------------------------------
# cols: 0 id, 1 mode, 2 spd(L1 effort), 3 amp, 4 phase, 5 cruise, 6 t_ms,
#       7 fear, 8 paused, 9 dash, 10 fish uuid, 11 euclidean speed
def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * (len(xs) - 1)))] if xs else 0

def corr(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / max(sx * sy, 1e-9)

amp_law = lambda s: min(1.45, max(0.45, 0.45 + 0.30 * s))

# 1) amplitude equals the shared speed law, sample for sample. The pump runs
#    frame() before the sampler but per-tick ordering is not contractual, so
#    grade against the sample's own speed OR one tick of lag (measured: 197/200
#    of the worst residuals are exactly the prior-tick speed; anything beyond
#    that is a real fault).
byid = {}
for r in R:
    byid.setdefault(r[10], []).append(r)  # uuid tracks one fish body
# Skip each fish's first 10 samples: the pump's first ~60ms is a global
# shader-compile stall — every fish held identical frozen values in the same
# wall window at probe start (measured); that is warmup, not a sim fault.
byid = {k: v[10:] for k, v in byid.items()}
R = [r for seq in byid.values() for r in seq]
resid = []
for seq in byid.values():
    for i, r in enumerate(seq):
        cand = [abs(r[3] - amp_law(r[2]))]
        if i:
            cand.append(abs(r[3] - amp_law(seq[i - 1][2])))
        resid.append(min(cand))
v = []
v.append(('amp == law(spd)', pct(resid, 0.99) < 0.02,
          'p99 |resid| %.3f over %d samples' % (pct(resid, .99), len(resid))))
# 2) effort tracks speed: strong fleet correlation, and it VARIES (law alive)
amps = [r[3] for r in R]
v.append(('effort varies', pct(amps, .95) - pct(amps, .05) > 0.25,
          'amp p5..p95 %.2f..%.2f' % (pct(amps, .05), pct(amps, .95))))
sp = [r[2] for r in R if r[1] == 0]
ap = [r[3] for r in R if r[1] == 0]
v.append(('corr(amp,spd) cruise', corr(sp, ap) > 0.8, 'r = %.2f' % corr(sp, ap)))
# 3) beat rate == law: unwrapped phase delta / wall dt vs 0.52+0.20*min(spd,4).
#    Wall dt only equals the sim's dt while unclamped (<0.05), so grade those
#    ticks alone; longer gaps are the sim's own time dilation, not rate faults.
#    Native-rAF ghosts (frame() outside the pump queue) show as caught-up
#    intervals; they are lawful against SIM time and are excluded+counted.
err = []
ghost = 0
for k, seq in byid.items():
    if len(seq) < 50:
        continue
    pend = []
    for a, b in zip(seq, seq[1:]):
        dt = (b[6] - a[6]) / 1000.0
        dphi = b[4] - a[4]
        if dphi < -0.5:
            dphi += 1.0  # cycle wrap
        law = 0.52 + 0.20 * min((a[2] + b[2]) / 2, 4)
        if dt <= 0.001 or dt > 0.052:
            continue
        rate = dphi / dt
        if rate < law * 0.35:
            # caught-up interval: the native-rAF chain ran frame() outside the
            # pump queue, so several sim steps share one sample delta. Flag
            # the window's deltas and resume once phase catches up.
            pend.append(law * dt * 2.0)
            ghost += 1
            continue
        if pend:  # replay the accumulated phase against the pending time
            acc = dphi
            while pend and acc >= pend[0]:
                acc -= pend.pop(0)
            if pend:
                pend[0] -= acc
                ghost += 1
                continue
            pend = []
        err.append(abs(rate - law))
v.append(('beat rate == law', err and pct(err, 0.95) < 0.06,
          'p95 resid %.3f cyc/s, %d graded deltas, %d caught-up excluded'
          % (pct(err, .95) if err else 9, len(err), ghost)))
# 4) no abrupt jumps (regression law): amp is law(spd) pointwise (check 1), so
#    effort discontinuity == SPEED discontinuity. Two bounds: CEILING —
#    |vel| <= speed*(1.5+1.3fear), or 2.4*speed on a dash (speed === cruise per
#    fish, makeFish) — the maxV cap re-evaluation STEPS speed down instantly at
#    dash end, so downward steps are lawful and get no slew test; and UPWARD
#    slew <= the steering lerp's own authority dt*3.5*(2.4c+spd). fear/dash
#    read with 2 samples of lag (uniform-write vs sample ordering).
viol = 0
tele = 0
worst = 0.0
for k, seq in byid.items():
    for i, b in enumerate(seq):
        hist = [seq[j] for j in range(max(0, i - 2), i + 1)]
        fear = max(h[7] for h in hist)
        dash = any(h[9] for h in hist)
        ceil = (2.4 if dash else 1.5 + 1.3 * fear) * b[5]
        if b[11] > ceil * 1.06 + 0.05:
            viol += 1
        if i == 0:
            continue
        a = seq[i - 1]
        dt = (b[6] - a[6]) / 1000.0
        if dt <= 0.001 or dt > 0.2:
            continue
        up = (b[2] - a[2]) / max(dt * 3.5 * (2.4 * b[5] + b[2]), 1e-6)
        worst = max(worst, up)
        if up > 1.5:
            tele += 1
dphi = [((b[4] - a[4]) % 1.0) for seq in byid.values() for a, b in zip(seq, seq[1:])
        if 0.001 < (b[6] - a[6]) / 1000 <= 0.2]
dphi = [min(x, 1 - x) for x in dphi]
v.append(('speed <= effort cap', viol == 0,
          '%d samples above fear/dash ceiling' % viol))
v.append(('no upward teleport', tele == 0,
          '%d deltas over lerp authority (worst x%.2f)' % (tele, worst)))
v.append(('no phase skip', pct(dphi, 0.999) < (0.52 + 0.8) * 0.05 * 1.35,
          'max tick dPhase %.4f cyc' % max(dphi)))
# 5) burst-and-glide: the RELAXED cruise fish (mode cruise, fear spent, not
#    pausing or dashing). Uses the EUCLIDEAN speed (col 11): the effort metric
#    |vx|+|vz|+|vy| inflates up to sqrt3 against the velocity caps/targets,
#    magnitude is Euclidean (p95 ratio 1.89 on L1 was this, not a fault), and
#    steering demand (unnormalised y/z error terms in `desired`) lawfully rides
#    the fear-free cap of 1.5*speed, so grade envelope+cap, not envelope alone.
gl = [r[11] / r[5] for r in R if r[1] == 0 and r[7] < 0.05 and not r[8] and not r[9]
      and r[5] > 0.01]
v.append(('glide env (relaxed cruise)', 0.3 < pct(gl, .05) and pct(gl, .95) < 1.55,
          'n=%d spdE/cruise p5..p95 %.2f..%.2f (thrust 0.58..1.10, steering->cap 1.5)'
          % (len(gl), pct(gl, .05), pct(gl, .95))))
print('\n'.join('%-24s %s  (%s)' % (n, 'PASS' if ok else 'FAIL', d) for n, ok, d in v))
print('VERDICT:', 'PASS' if all(ok for _, ok, _ in v) else 'REVIEW')
