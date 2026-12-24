"""fleet_film_run.py - film the 24-frame swim negatives for every shipped species
through the canonical studio film chain (swim_film_driver.js on ?bake= pages).

WHY (2026-11-18): the grade re-bake arc needed a fleet-wide repeatable runner;
the earlier film rounds were improvised inline (the very pancake-round failure
that swim_film_driver.js itself was written against). This script only FILMS
(negatives -> shots/B-pilot-<id>-f*.png); assembly/boost is pilot_bake.py's job,
so provenance stays: negatives RAW, boost recorded per bake in REPORT.json.

uAmp follows the fishcore table (docs/BAKED-ART-LIBRARY.md §5): uAmp =
fishcore amp / 0.26 (the shader's tail coefficient). Species missing from the
2D-render fishcore table use the labriform default 0.16 -> 0.615.

Usage (system python3 has playwright):
  python3 fleet_film_run.py [bakeid ...] [--port PORT] [--browser-path PATH] [--gpu] [--keep-negatives]
Requires: studio serve.py :8091 + shot_server.py :8082 running.
--gpu (or AQUARIUM_WEBGL_GPU=1): opt-in hardware-accelerated WebGL via ANGLE
  (default stays deterministic SwiftShader software rendering).
"""
import glob
import json
import os
import subprocess
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402
import tempfile
import time
import hashlib
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'fish-render'))
from browser_args import chromium_args  # noqa: E402

TMP_DIR = '/tmp/opencode' if os.path.isdir('/tmp') else os.path.join(tempfile.gettempdir(), 'opencode')

# args parsed before importing playwright-only deps
if __name__ == '__main__' and ('-h' in sys.argv or '--help' in sys.argv):
    print(__doc__)
    sys.exit(0)

IDS = [a for a in sys.argv[1:] if not a.startswith('--')]
URL = "http://127.0.0.1:8091/tools/webgl/index.html"

# bake id -> catalog art stem (bake_sheets.BAKE_TO_TARGET + the v2 identity rows;
# 'butterfly'/copperband is a studio-only placeholder and never ships -> excluded)
STEM = {
    'yellow': 'yellow_tang', 'convict': 'convict_tang', 'achilles': 'achilles_tang',
    'humuhumu': 'humuhumu', 'parrot': 'parrotfish', 'spotfin': 'spotfin',
    'moorish': 'moorish_idol', 'raccoon': 'raccoon_butterfly',
    'ornate': 'ornate_butterfly', 'saddle': 'saddle_wrasse', 'anthias': 'anthias',
    'puffer': 'stripebelly_puffer', 'cleaner': 'cleaner_wrasse',
    'garibaldi_damselfish': 'garibaldi_damselfish', 'green_chromis': 'green_chromis',
    'hawaiian_sergeant': 'hawaiian_sergeant', 'mandarin_fish': 'mandarin_fish',
    'pacific_blue_tang': 'pacific_blue_tang', 'queen_angelfish': 'queen_angelfish',
}
DEFAULT_AMP = 0.615  # labriform 0.16 L / 0.26

from playwright.sync_api import sync_playwright  # noqa: E402

DRIVER = open(os.path.join(HERE, 'swim_film_driver.js'), encoding='utf8').read()
ARGS = chromium_args()

try:
    from species import SPECIES as FISHCORE
except Exception:
    FISHCORE = {  # static mirror of tools/fish-render/species.py swim amp (L),
                  # for the no-numpy system python that runs Playwright here.
        'yellow_tang': 0.16, 'convict_tang': 0.16, 'achilles_tang': 0.16,
        'raccoon_butterfly': 0.16, 'ornate_butterfly': 0.16, 'parrotfish': 0.16,
        'saddle_wrasse': 0.14, 'anthias': 0.17, 'moorish_idol': 0.11,
        'humuhumu': 0.07, 'stripebelly_puffer': 0.06,
        # v2 species + spotfin/cleaner: no fishcore override in species.py -> 0.16
    }


def fishcore_amp(stem):
    sw = FISHCORE.get(stem)
    if isinstance(sw, dict):
        sw = sw.get('swim', {}).get('amp', 0.16)
    return round((sw or 0.16) / 0.26, 3)


def launch_browser(p, browser_path=None, gpu=False):
    """Cross-platform browser launch: /usr/bin/chromium on Linux,
    fallback to Playwright Chromium or system Chrome on Windows."""
    launch_kwargs = {'headless': True, 'args': chromium_args(gpu=gpu)}
    if browser_path:
        launch_kwargs['executable_path'] = browser_path
    elif os.path.exists('/usr/bin/chromium'):
        launch_kwargs['executable_path'] = '/usr/bin/chromium'

    try:
        return p.chromium.launch(**launch_kwargs)
    except Exception:
        launch_kwargs.pop('executable_path', None)
        try:
            return p.chromium.launch(**launch_kwargs)
        except Exception:
            launch_kwargs['channel'] = 'chrome'
            return p.chromium.launch(**launch_kwargs)


def parse_args(argv):
    ids = []
    port = 8091
    browser_path = None
    gpu = False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ('-h', '--help'):
            print(__doc__)
            sys.exit(0)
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
    return (ids or IDS or list(STEM)), port, browser_path, gpu


def main():
    if '-h' in sys.argv or '--help' in sys.argv:
        print(__doc__)
        return 0
    ids, port, browser_path, gpu = parse_args(sys.argv[1:])
    url = f"http://127.0.0.1:{port}/tools/webgl/index.html"
    results = []
    with sync_playwright() as p:
        b = launch_browser(p, browser_path, gpu=gpu)
        for bid in ids:
            stem = STEM[bid]
            for f in glob.glob(os.path.join(ROOT, 'tools/webgl/shots/B-pilot-' + bid + '-f*.png')):
                os.remove(f)
            pg = b.new_page(viewport={"width": 1600, "height": 900})
            errs = []
            pg.on("console", lambda m: errs.append(m.text[:90]) if "Shader Error" in m.text else None)
            row = {'id': bid, 'stem': stem, 'amp': fishcore_amp(stem)}
            try:
                strip_live_reload(pg, url)
                pg.goto(f"{url}?bake={bid}&frames=1&v=fleet-1118", wait_until="load", timeout=120000)
                t0 = time.time()
                while time.time() - t0 < 240:
                    if pg.evaluate("() => !!(window.__dbg && window.__dbg.fish && window.pauseAll)"):
                        break
                    time.sleep(2)
                else:
                    raise RuntimeError('fish page never booted')
                # BAKE-02 bytes gate: record the exact GLB bytes this round consumed
                row['glb_prov'] = {
                    u.rsplit('/', 1)[1]: hashlib.sha256(urllib.request.urlopen(u).read()).hexdigest()
                    for u in pg.evaluate("() => performance.getEntriesByType('resource')"
                        ".map(e => e.name)"
                        ".filter(u => u.endsWith('.glb') && u.includes('/tools/fish-3d/'))")}
                bob = pg.evaluate("() => window.__fleet[0].uniforms.uBob.value")
                pg.evaluate(DRIVER + f"\n; window.__p = filmSwim('{bid}', {row['amp']}, {bob}, 24);")
                n = 0
                t0 = time.time()
                while time.time() - t0 < 300:
                    n = len(glob.glob(os.path.join(ROOT, 'tools/webgl/shots/B-pilot-' + bid + '-f*.png')))
                    if n >= 24:
                        break
                    time.sleep(3)
                row.update(bob=bob, negatives=n, shader_errors=len(errs))
                if n < 24 or errs:
                    row['error'] = f'neg={n} errs={errs[:1]}'
            except Exception as e:
                row['error'] = f'{type(e).__name__}: {str(e)[:90]}'
            pg.close()
            print(json.dumps(row), flush=True)
            results.append(row)
        b.close()
    bad = [r for r in results if r.get('error')]
    print(json.dumps({'done': len(results), 'bad': bad}))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
