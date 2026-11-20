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
  python3 fleet_film_run.py [bakeid ...] [--keep-negatives]
Requires: studio serve.py :8091 + shot_server.py :8082 running.
"""
import glob
import json
import os
import subprocess
import sys
import time
import hashlib
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'fish-render'))

# args parsed before importing playwright-only deps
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
ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]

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


def main():
    ids = IDS or list(STEM)
    results = []
    with sync_playwright() as p:
        try:
            b = p.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=ARGS)
        except Exception:
            b = p.chromium.launch(headless=True, args=ARGS)
        for bid in ids:
            stem = STEM[bid]
            for f in glob.glob(os.path.join(ROOT, 'tools/webgl/shots/B-pilot-' + bid + '-f*.png')):
                os.remove(f)
            pg = b.new_page(viewport={"width": 1600, "height": 900})
            errs = []
            pg.on("console", lambda m: errs.append(m.text[:90]) if "Shader Error" in m.text else None)
            row = {'id': bid, 'stem': stem, 'amp': fishcore_amp(stem)}
            try:
                pg.goto(f"{URL}?bake={bid}&frames=1&v=fleet-1118", wait_until="load", timeout=120000)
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
