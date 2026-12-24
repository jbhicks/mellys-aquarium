"""fleet_turn2_film_run.py - film the 5-pose FULL-TURN V2 negatives
(B2-turn-<id>-f0..4, yaw 0..90) for every shipped species, via the committed
turn2_page_runner.js (which arms turn_film_driver.filmTurn2). Sibling of
fleet_film_run.py; same laws: RAW negatives, per-species fishcore uAmp at the
TURN convention (25% of swim amp, witness law), shader-error-watched, and the
balance defaults {1,1} = the rig the swim sheets were filmed at.

Usage (system python3 has playwright):
  python3 fleet_turn2_film_run.py [bakeid ...] [--bend <frac>] [--prefix <pfx>] [--port PORT] [--browser-path PATH] [--gpu]
Requires: serve.py :8091 + shot_server :8082.

--bend <frac>: FISH-MOVE-06 C-bend fraction, passed through to
  turn2_page_runner.js (&bend=) ONLY when given and non-zero; absent/0 keeps
  the shipped rigid-yaw film byte-for-byte.
--prefix <pfx>: film candidate negatives as <pfx>-<id>-f0..4 instead of
  B2-turn-<id>-f0..4 (clean AND count follow the prefix, so shipped B2-turn
  negatives are never touched). The runner's prefix is the FULL stem, so we
  send &prefix=<pfx>- and let it append <id>.
--gpu (or AQUARIUM_WEBGL_GPU=1): opt-in hardware-accelerated WebGL via ANGLE
  (default stays deterministic SwiftShader software rendering).
"""
import glob
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import chromium_args  # noqa: E402
from fleet_film_run import STEM, fishcore_amp, launch_browser, TMP_DIR  # noqa: E402  (single source of truth)

if __name__ == '__main__' and ('-h' in sys.argv or '--help' in sys.argv):
    print(__doc__)
    sys.exit(0)

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "http://127.0.0.1:8091/tools/webgl/index.html"
ARGS = chromium_args()


def parse_args(argv):
    """Split [bakeid ...] [--bend <frac>] [--prefix <pfx>] [--port <port>] [--browser-path <path>] [--gpu]. Returns
    (ids, bend, prefix, port, browser_path, gpu); bend None = flag absent (rigid film, unchanged path)."""
    ids, bend, prefix = [], None, None
    port = 8091
    browser_path = None
    gpu = False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ('-h', '--help'):
            print(__doc__)
            sys.exit(0)
        elif a == '--bend':
            bend = float(argv[i + 1]); i += 2
        elif a == '--prefix':
            prefix = argv[i + 1]; i += 2
        elif a == '--port':
            port = int(argv[i + 1]); i += 2
        elif a == '--browser-path':
            browser_path = argv[i + 1]; i += 2
        elif a == '--gpu':
            gpu = True; i += 1
        elif a.startswith('--'):
            i += 1
        else:
            ids.append(a); i += 1
    return (ids or list(STEM)), bend, prefix, port, browser_path, gpu


def main():
    if '-h' in sys.argv or '--help' in sys.argv:
        print(__doc__)
        return 0
    ids, bend, prefix, port, browser_path, gpu = parse_args(sys.argv[1:])
    url = f"http://127.0.0.1:{port}/tools/webgl/index.html"
    # runner contract (turn2_page_runner.js): prefix is the FULL stem,
    # negatives are <prefix>-f<k>; we build <pfx>-<id> per species here.
    # `bend is not None`, NOT truthiness: `--bend 0` is the rigid film and 0 is falsy, so the old
    # truthy test silently dropped the one value that matters most here (see the driver's bend note).
    q = ('&bend=%g' % bend) if bend is not None else ''

    def full_prefix(bid):
        # runner contract: prefix is the FULL stem -> <pfx>-<id>, or shipped B2-turn-<id>
        return ('%s-%s' % (prefix, bid)) if prefix else ('B2-turn-' + bid)
    results = []
    with sync_playwright() as p:
        b = launch_browser(p, browser_path, gpu=gpu)
        for bid in ids:
            negs = os.path.join(ROOT, 'tools/webgl/shots', full_prefix(bid) + '-f*.png')
            for f in glob.glob(negs):
                os.remove(f)
            pg = b.new_page(viewport={"width": 1600, "height": 900})
            errs = []
            pg.on("console", lambda m: errs.append(m.text[:90]) if "Shader Error" in m.text else None)
            amp = round(fishcore_amp(STEM[bid]) * 0.25, 4)
            row = {'id': bid, 'amp': amp}
            try:
                strip_live_reload(pg, url)
                pg.goto(f"{url}?bake={bid}&frames=1&v=turn2-1119", wait_until="load", timeout=120000)
                t0 = time.time()
                while time.time() - t0 < 240:
                    if pg.evaluate("() => !!(window.__dbg && window.__dbg.fish && window.pauseAll)"):
                        break
                    time.sleep(2)
                else:
                    raise RuntimeError('fish page never booted')
                # main-world arm (orphaned-promise law: script tag, not evaluate)
                qs = q + (('&prefix=' + full_prefix(bid)) if prefix else '')
                pg.evaluate("""(a) => {
                    const s = document.createElement('script');
                    s.src = '/tools/webgl/pilot/turn2_page_runner.js?id=' + ARGS_ID +
                            '&amp=' + a.amp + a.qs;
                    document.head.appendChild(s);
                }""".replace('ARGS_ID', json.dumps(bid)), {'amp': amp, 'qs': qs})
                state = ''
                t0 = time.time()
                while time.time() - t0 < 300:
                    state = pg.evaluate("() => document.documentElement.dataset.turn2state || ''")
                    if state.startswith('done') or state.startswith('error'):
                        break
                    time.sleep(3)
                n = len(glob.glob(negs))
                row.update(state=state[:120], negatives=n, shader_errors=len(errs),
                           bend=bend or 0, prefix=full_prefix(bid))
                if n < 5 or not state.startswith('done') or errs:
                    row['error'] = 'n=%d state=%s errs=%d' % (n, state[:60], len(errs))
            except Exception as e:
                row['error'] = '%s: %s' % (type(e).__name__, str(e)[:90])
            pg.close()
            print(json.dumps(row), flush=True)
            results.append(row)
        b.close()
    bad = [r for r in results if r.get('error')]
    print(json.dumps({'done': len(results), 'bad': bad}))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
