# puffer_cand_film.py — film the 24 swim negatives for the SKIN-CANDIDATE puffer.
# Routes the production GLB request to the candidate file (route intercept = the
# FISH-ART-06 batch-3 pattern, single GLB in ?bake mode so no _webgl miss risk)
# and renames the negatives to shots/B-pskin-puffer-f*. Reuse pattern of
# fleet_film_run.py; candidate-only, nothing under images/ is touched.
import glob, os, shutil, sys, time
from playwright.sync_api import sync_playwright
import sys
import os
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
CAND = '/tmp/opencode/stripebelly_puffer_cand.glb'
SHOTS = os.path.join(ROOT, 'tools/webgl/shots')
DRIVER = os.path.join(ROOT, 'tools/webgl/pilot/swim_film_driver.js')

# park the just-filmed CTL negatives so the stale files cannot pass the count gate
os.makedirs('/tmp/opencode/pctl', exist_ok=True)
for f in glob.glob(os.path.join(SHOTS, 'B-pilot-puffer-f*.png')):
    shutil.move(f, '/tmp/opencode/pctl/' + os.path.basename(f))

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium')
    pg = b.new_page(viewport={'width': 1600, 'height': 900})
    pg.set_default_timeout(240000)
    errs = []
    pg.on("console", lambda m: errs.append(m.text[:90]) if "Shader Error" in m.text else None)
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.route('**/stripebelly_puffer*.glb', lambda r: r.fulfill(path=CAND))
    strip_live_reload(pg, 'http://127.0.0.1:8091/tools/webgl/')
    pg.goto('http://127.0.0.1:8091/tools/webgl/?bake=puffer&frames=1&v=pskin-1120',
            wait_until='load', timeout=120000)
    t0 = time.time()
    while time.time() - t0 < 240:
        if pg.evaluate('() => !!(window.__dbg && window.__dbg.fish && window.pauseAll)'):
            break
        time.sleep(2)
    else:
        raise SystemExit('fish page never booted')
    bob = pg.evaluate('() => window.__fleet[0].uniforms.uBob.value')
    src = open(DRIVER).read()
    pg.evaluate(src + f"\n; window.__p = filmSwim('puffer', 0.231, {bob}, 24);")
    n = 0
    t0 = time.time()
    while time.time() - t0 < 240:
        n = len(glob.glob(os.path.join(SHOTS, 'B-pilot-puffer-f*.png')))
        if n >= 24:
            break
        time.sleep(3)
    n = len(glob.glob(os.path.join(SHOTS, 'B-pilot-puffer-f*.png')))
    pg.close()
    b.close()
print('negatives:', n, 'shader_errors:', errs[:2])
if n < 24 or errs:
    sys.exit(1)
os.makedirs('/tmp/opencode/pskin', exist_ok=True)
for f in glob.glob(os.path.join(SHOTS, 'B-pilot-puffer-f*.png')):
    shutil.move(f, '/tmp/opencode/pskin/' + os.path.basename(f))
print('candidate negatives moved to /tmp/opencode/pskin (shots dir clean of them)')
