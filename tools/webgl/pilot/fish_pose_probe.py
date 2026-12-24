#!/usr/bin/env python3
"""FISH-MOVE-02 pitch/bank witness probe (live law, no edits).

Headless here produces ~0.25 compositor fps (software raster), and behaviour
timers ride rAF, so the sim crawls at dt-clamped slow-mo. Fix: shim rAF with a
16ms timer pump (deduped by callback identity so the page's own chain
collapses into one), and stub composer.render (this probe reads numbers, not
pixels; a witness frame is rendered separately with the real render).

Samples every fleet fish every pump tick for ~70s and grades the witness law:
bank caps at +-0.55 rad (~31deg) and rolls INTO the arc; straight cruise is
level (no unintended pitch/roll leak); climb/dive pitches with -vy.
-> /tmp/opencode/pitchbank.json
"""
import argparse
import json
import math
import os
import socket
import subprocess
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402
import tempfile
import time
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))

parser = argparse.ArgumentParser(description="Live WebGL pitch/bank witness probe.")
parser.add_argument("--port", type=int, default=8092, help="Studio server port (default: 8092)")
parser.add_argument("--dur", type=int, default=70, help="Sampling duration in seconds (default: 70)")
parser.add_argument("--out", default=None, help="Output path for pitchbank.json")
parser.add_argument("--browser-path", default=None, help="Custom browser executable path")
args_cli = parser.parse_args()

PORT = args_cli.port
DUR = args_cli.dur
OUT_PATH = os.path.abspath(args_cli.out) if args_cli.out else os.path.join(tempfile.gettempdir(), 'pitchbank.json')
URL = f'http://127.0.0.1:{PORT}/tools/webgl/index.html'

def is_port_listening(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.0)
        return s.connect_ex(('127.0.0.1', port)) == 0

spawned_server = None
if not is_port_listening(PORT):
    spawned_server = subprocess.Popen([sys.executable, os.path.join(ROOT, "tools", "webgl", "serve.py"), str(PORT)], cwd=ROOT)
    t0 = time.time()
    while time.time() - t0 < 10:
        if is_port_listening(PORT):
            break
        time.sleep(0.5)
    else:
        raise RuntimeError(f"Server at port {PORT} failed to start")

args = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--disable-gpu-sandbox"]

START = """
() => {
  // real-time pump: one slot per callback identity, 60Hz, from a timer
  let queue = [];
  window.requestAnimationFrame = cb => { if (!queue.includes(cb)) queue.push(cb); };
  setInterval(() => { const q = queue; queue = [];
    const now = performance.now(); for (const cb of q) cb(now); }, 16);
  // this probe measures behaviour numerics — skip the software raster
  window.__realRender = window.__composer.render;
  window.__composer.render = () => {};
  window.__pb = { rows: [], ticks: 0 };
  const MODE = { cruise: 0, graze: 1, hover: 2 };
  const sample = () => {
    if (!window.__pb) return;
    window.__pb.ticks++;
    if (window.__pb.rows.length < 120000) {
      for (const f of window.__fleet) {
        if (!f.mesh.parent) continue;
        const sp = f.vel.length() || 0.001;
        window.__pb.rows.push([
          f.spec.id, MODE[f.mode] ?? 3,
          Math.round(sp * 100) / 100,
          Math.round(f.turnRate * 1000) / 1000,
          Math.round(f.vel.y / sp * 1000) / 1000,
          Math.round(f.pitch * 1000) / 1000,
          Math.round(f.bank * 1000) / 1000]);
      }
    }
    requestAnimationFrame(sample);
  };
  requestAnimationFrame(sample);
  return 'pumping';
}
"""

STOP = """
() => { const d = window.__pb; const r = { rows: d.rows, ticks: d.ticks };
  window.__pb = null; window.__composer.render = window.__realRender; return r; }
"""

try:
    with sync_playwright() as p:
        launch_kwargs = {'headless': True, 'args': args}
        if args_cli.browser_path:
            launch_kwargs['executable_path'] = args_cli.browser_path
        try:
            br = p.chromium.launch(**launch_kwargs)
        except Exception:
            launch_kwargs.pop('executable_path', None)
            launch_kwargs['channel'] = 'chrome'
            br = p.chromium.launch(**launch_kwargs)

        pg = br.new_page(viewport={'width': 640, 'height': 360})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        strip_live_reload(pg, URL)
        pg.goto(URL)
        pg.wait_for_function("window.__fleet && window.__fleet.length > 5", timeout=120000)
        pg.wait_for_timeout(3000)
        pg.evaluate(START)
        # sanity: real-time motion? (cruise ~0.5-1 u/s)
        x0 = pg.evaluate("() => window.__fleet[0].pos.x")
        pg.wait_for_timeout(3000)
        dx = pg.evaluate("() => window.__fleet[0].pos.x") - x0
        print('pump check: fish0 dx/3s =', round(dx, 2), 'u', flush=True)
        pg.wait_for_timeout(DUR * 1000 - 3000)
        out = pg.evaluate(STOP)
        os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
        json.dump({'rows': out['rows'], 'ticks': out['ticks'], 'errors': errs[:5]},
                  open(OUT_PATH, 'w'))
        print('ticks:', out['ticks'], '(~%.0f Hz)' % (out['ticks'] / DUR),
              'samples:', len(out['rows']), 'errors:', errs[:3])
        br.close()
finally:
    if spawned_server:
        spawned_server.terminate()

# ---- witness-law verdicts ----------------------------------------------------
R = [r for r in out['rows']]


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * (len(xs) - 1)))] if xs else 0


banks = [abs(r[6]) for r in R]
turn = [r for r in R if abs(r[3]) > 0.5]
sc = [r for r in R if r[1] == 0 and abs(r[4]) < 0.05 and abs(r[3]) < 0.2]
cd = [r for r in R if r[1] == 0 and abs(r[4]) > 0.15]
hard = [r for r in R if abs(r[3]) > 0.8]
v = []
v.append(('bank cap 0.55rad (~31deg)', max(banks) <= 0.551,
          'max %.1f deg' % math.degrees(max(banks))))
v.append(('bank alive', pct(banks, .999) > 0.3,
          'p99.9 %.1f deg' % math.degrees(pct(banks, .999))))
v.append(('rolls into arc', turn and sum(1 for r in turn if r[6] * r[3] < 0) / len(turn) > 0.97,
          '%d turn samples' % len(turn)))
v.append(('straight cruise level',
          math.degrees(pct([abs(r[6]) for r in sc], .95)) <= 6
          and math.degrees(pct([abs(r[5]) for r in sc], .95)) <= 6,
          'roll p95 %.1f pitch p95 %.1f deg'
          % (math.degrees(pct([abs(r[6]) for r in sc], .95)),
             math.degrees(pct([abs(r[5]) for r in sc], .95)))))
v.append(('climb/dive pitches', cd and sum(1 for r in cd if r[5] * r[4] < 0) / len(cd) > 0.95,
          '%d climb/dive samples' % len(cd)))
v.append(('lean scales with v',
          [abs(r[6]) / abs(r[3]) for r in hard if r[2] > 1.4]
          and pct([abs(r[6]) / abs(r[3]) for r in hard if r[2] > 1.4], .5)
          > pct([abs(r[6]) / abs(r[3]) for r in R if 0.5 < abs(r[3]) <= 1.0 and r[2] < 0.8], .5),
          'v-weighted omega'))
print('\n'.join('%-24s %s  (%s)' % (n, 'PASS' if ok else 'FAIL', d) for n, ok, d in v))
print('VERDICT:', 'PASS' if all(ok for _, ok, _ in v) else 'REVIEW')
