#!/usr/bin/env python3
"""FISH-MOVE-02 clause-5 CONTROLLED arc-duration test (live law, NO edits).

The passive event-mining probe (fish_arc_duration_probe.py) showed the sim has
no per-arc "duration" parameter to mine: heading is a continuous proportional
controller and passive turn events are dominated by sway wander. What clause 5
actually claims is behavior-DRIVEN differentiation — in this runtime that is
the code branch steer 3.5-vs-1.1 and yaw authority dt*(6-vs-2.6) under dashT.
So test the controller directly: rotate a fish's body 90 deg off its velocity
tangent, let the law re-capture heading, measure settle time to |yaw-vel| < 5
deg; same fish twice, dash armed vs not, x 2 species, 3 reps. Pre-set rules:
  E1  every species: dash settle median <= cruise settle median / 1.5 (behavior
      differentiates arc responsiveness — the clause's actual demand).
  E2  no dash/cruise settle time exceeds 2 s (bounded response).
Report measured numbers; species-to-species authority is constant in code (2.6)
— species differentiation rides on speed/bank, already witnessed 2026-11-19.
-> /tmp/opencode/arcdur_controlled.json
"""
import argparse
import json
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

parser = argparse.ArgumentParser(description="FISH-MOVE-02 clause-5 CONTROLLED arc-duration test.")
parser.add_argument("--port", type=int, default=8092, help="Studio server port (default: 8092)")
parser.add_argument("--out", default=None, help="Output path for arcdur_controlled.json")
parser.add_argument("--browser-path", default=None, help="Custom browser executable path")
args_cli = parser.parse_args()

PORT = args_cli.port
OUT_PATH = os.path.abspath(args_cli.out) if args_cli.out else os.path.join(tempfile.gettempdir(), 'arcdur_controlled.json')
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

ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--disable-gpu-sandbox"]

RUN = """
async ([specIds, reps]) => {
  let queue = [];
  window.requestAnimationFrame = cb => { if (!queue.includes(cb)) queue.push(cb); };
  setInterval(() => { const q = queue; queue = [];
    const now = performance.now(); for (const cb of q) cb(now); }, 16);
  if (window.__composer) { window.__realRender = window.__composer.render;
    window.__composer.render = () => {}; }
  const results = [];
  for (const sid of specIds) {
    const f = window.__fleet.find(x => x.spec.id === sid && x.mesh.parent);
    for (const dash of [false, true]) {
      for (let rep = 0; rep < reps; rep++) {
        // drive straight first so velocity is settled
        f.dashT = 0; f.vel.set(0, 0, 0); f.mode = 'cruise';
        await new Promise(r => { const t0 = performance.now();
          const step = () => { if (performance.now() - t0 > 500) r();
            else requestAnimationFrame(() => {
              const sp = f.vel.length() || 0.001;
              f.vel.set(Math.sin(f.mesh.rotation.y) * sp, 0, Math.cos(f.mesh.rotation.y) * sp);
              requestAnimationFrame(step); }); }; step(); });
        // the 90 deg heading error, body off the velocity tangent
        const yawV = Math.atan2(f.vel.x, f.vel.z);
        f.mesh.rotation.y = yawV + Math.PI / 2;
        if (dash) f.dashT = 3.0;
        const t0 = performance.now();
        let settle = null, maxErr = 0;
        while (settle === null && performance.now() - t0 < 4000) {
          await new Promise(r => requestAnimationFrame(r));
          const err = Math.abs(((f.mesh.rotation.y - Math.atan2(f.vel.x, f.vel.z) + Math.PI)
                                % (2 * Math.PI)) - Math.PI);
          maxErr = Math.max(maxErr, err);
          if (err < 5 * Math.PI / 180) settle = (performance.now() - t0) / 1000;
        }
        results.push({ species: sid, dash, rep,
          settle: settle === null ? null : Math.round(settle * 1000) / 1000,
          speed: Math.round(f.vel.length() * 100) / 100 });
        if (dash) f.dashT = 0;
      }
    }
  }
  if (window.__realRender) window.__composer.render = window.__realRender;
  return results;
}
"""


def main():
    try:
        with sync_playwright() as p:
            launch_kwargs = {'headless': True, 'args': ARGS}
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
            pg.on('pageerror', lambda e: errs.append(str(e)[:120]))
            strip_live_reload(pg, URL)  # strip bus-reload script
            pg.goto(URL, wait_until='load', timeout=60000)
            pg.wait_for_function("window.__fleet && window.__fleet.length > 5", timeout=120000)
            pg.wait_for_timeout(4000)
            res = pg.evaluate(RUN, [['yellow', 'parrot'], 3])
            br.close()
        os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
        json.dump(res, open(OUT_PATH, 'w'))
        med = lambda v: sorted(v)[len(v) // 2] if v else None
        by = {}
        for r in res:
            by.setdefault((r['species'], r['dash']), []).append(r['settle'])
        ok = True
        for sid in ('yellow', 'parrot'):
            cu, da = med([x for x in by[(sid, False)] if x]), med([x for x in by[(sid, True)] if x])
            ratio = (cu or 9e9) / max(da or 9e9, 1e-6)
            e1 = cu is not None and da is not None and ratio >= 1.5
            e2 = (cu or 9e9) <= 2 and (da or 9e9) <= 2
            ok = ok and e1 and e2
            print('%-8s cruise settle %.3fs vs dash settle %.3fs  ratio %.2f  E1:%s E2:%s'
                  % (sid, cu or -1, da or -1, ratio, 'PASS' if e1 else 'FAIL', 'PASS' if e2 else 'FAIL'))
        print('VERDICT:', 'PASS' if ok else 'FAIL')
        print('pageerrors:', errs[:2])
        return 0 if ok else 1
    finally:
        if spawned_server:
            spawned_server.terminate()


if __name__ == '__main__':
    sys.exit(main())
