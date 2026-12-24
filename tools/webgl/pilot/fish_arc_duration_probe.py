#!/usr/bin/env python3
"""FISH-MOVE-02 clause-5 arc-duration witness probe (live law, NO edits, NO plan gate
— measurement only, the fish_pose_probe precedent).

Clause 5 law under test: turn duration/limits derive from species, size, speed and
BEHAVIOR state — hover corrections, graze corrections, cruise course changes and
escapes must NOT share one duration. Same infrastructure as fish_pose_probe.py:
16 ms rAF pump (true ~62 Hz behaviour), composer.render stubbed (numbers, not
pixels). Samples every fleet fish per tick (fishUid=mesh.uuid, id, mode, dash, speed, len, raw law
step, time, mesh yaw, pos.x, pos.z), ~90 s. Rows MUST be grouped by fishUid —
several fish share one species id (schools), and grouping by species merges
different bodies into one impossible track (measured 2026-11-20: 3 "yellow"
rows at one timestamp, 8 world units apart). Instrument law: rate = wrapped yaw
change over a 5-sample window / real dt. f.turnRate is NOT the rate: it is the
law's own step, documented to saturate at +-7 rad/s near the heading antipode
(main.js L1507-1510). Pre-set verdict rules:
 A  behavior differentiation: at least one species shows median flee-turn duration
    differing >= 1.5x from median cruise-turn duration (or the inverse) — durations
    are behavior-dependent, not one countdown.
 B  bounded angular velocity (TRUE wrapped yaw rate, not the raw law step):
    max <= 7 rad/s and p99.9 <= 3 rad/s.
 C  integrated-heading law: within cruise turns, Pearson corr(delta-angle, duration)
    >= 0.5 — a fixed timer would show ~0.
 D  monotone heading: within a run, after the run's peak, more than one sign change
    of turnRate above 10% of peak => chatter (regression clause).
OUTCOME 2026-11-20: rules A-D graded on clean (uuid-keyed) data are INCONCLUSIVE
BY CONSTRUCTION — the controller is continuous and passive events are sway-
dominated; the clause was closed instead by pilot/fish_arc_dur_controlled.py.
This file stays as the fleet-statistics sampler + the identity lessons
(DECISION-LOG 2026-11-20).
-> /tmp/opencode/arcdur.json + verdict printed.
"""
import json
import math
import sys
import os
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402
import time
from playwright.sync_api import sync_playwright

URL = 'http://127.0.0.1:8091/tools/webgl/index.html'
ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--disable-gpu-sandbox"]

START = """
() => {
  let queue = [];
  window.requestAnimationFrame = cb => { if (!queue.includes(cb)) queue.push(cb); };
  setInterval(() => { const q = queue; queue = [];
    const now = performance.now(); for (const cb of q) cb(now); }, 16);
  window.__realRender = window.__composer.render;
  window.__composer.render = () => {};
  window.__ad = { rows: [], ticks: 0 };
  const MODE = { cruise: 0, graze: 1, hover: 2 };
  const t0 = performance.now();
  const sample = () => {
    if (!window.__ad) return;
    window.__ad.ticks++;
    const t = (performance.now() - t0) / 1000;
    if (window.__ad.rows.length < 400000) {
      for (const f of window.__fleet) {
        if (!f.mesh.parent) continue;
        window.__ad.rows.push([f.mesh.uuid, f.spec.id, MODE[f.mode] ?? 3, f.dashT > 0 ? 1 : 0,
          Math.round(f.vel.length() * 100) / 100,
          Math.round((f.spec.len ? (f.spec.len[0] + f.spec.len[1]) / 2 : 1) * 100) / 100,
          Math.round(f.turnRate * 1000) / 1000, Math.round(t * 1000) / 1000,
          Math.round(f.mesh.rotation.y * 10000) / 10000,
          Math.round(f.pos.x * 1000) / 1000, Math.round(f.pos.z * 1000) / 1000]);
      }
    }
    requestAnimationFrame(sample);
  };
  requestAnimationFrame(sample);
  return 'pumping';
}
"""
STOP = """
() => { const d = window.__ad; const r = { rows: d.rows, ticks: d.ticks };
  window.__ad = null; window.__composer.render = window.__realRender; return r; }
"""

DUR = 90


def main():
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path='/usr/bin/chromium', args=ARGS)
        pg = br.new_page(viewport={'width': 640, 'height': 360})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:120]))
        strip_live_reload(pg, URL)
        pg.goto(URL, wait_until='load', timeout=60000)
        pg.wait_for_function("window.__fleet && window.__fleet.length > 5", timeout=120000)
        pg.wait_for_timeout(5000)
        pg.evaluate(START)
        time.sleep(DUR)
        data = pg.evaluate(STOP)
        br.close()
    json.dump(data, open('/tmp/opencode/arcdur.json', 'w'))
    print('ticks', data['ticks'], 'rows', len(data['rows']), 'pageerrors', errs[:2])


if __name__ == '__main__':
    main()
