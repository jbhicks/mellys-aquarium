"""capture_fish_runner.py - headless capture of the tank-fidelity J-fish shots.

WHY. pilot/capture_fish.js says "run in the STUDIO page console", so the tank
gate's 14 species could only be recaptured by hand. The fleet spawns a random
species subset per load, so one pass is not enough either. This drives the page
with Playwright and repeats loads until every gate species has a shot.

Requires:
  * the studio server (tools/webgl/serve.py 8091);
  * the shot server (tools/webgl/shot_server.py 8082) - shots land in
    tools/webgl/shots/ as J-fish-<id>.png and J-fish-<id>-sil.png;
  * Python Playwright (system python on this box; the repo venv does not ship it).

Usage: python3 tools/webgl/pilot/capture_fish_runner.py [url] [--attempts N]
Then:  python tools/webgl/pilot/fish_tank_fidelity.py
"""
import glob
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402
import time

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "http://127.0.0.1:8091/tools/webgl/"
ATTEMPTS = 6
if "--attempts" in sys.argv:
    ATTEMPTS = int(sys.argv[sys.argv.index("--attempts") + 1])

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
JS = open(os.path.join(HERE, "capture_fish.js"), encoding="utf8").read()
SHOTS = os.path.join(REPO, "tools", "webgl", "shots")
# keep in sync with fish_tank_fidelity.py's species list
WANT = set("achilles anthias butterfly cleaner convict humuhumu moorish ornate "
           "parrot puffer raccoon saddle spotfin yellow".split())


def have():
    return {os.path.basename(p)[7:-4] for p in glob.glob(SHOTS + "/J-fish-*.png")
            if not p.endswith("-sil.png")}


args = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
with sync_playwright() as p:
    launch_kwargs = {'headless': True, 'args': args}
    if os.path.exists('/usr/bin/chromium'):
        launch_kwargs['executable_path'] = '/usr/bin/chromium'
    try:
        b = p.chromium.launch(**launch_kwargs)
    except Exception:
        launch_kwargs.pop('executable_path', None)
        try:
            b = p.chromium.launch(**launch_kwargs)
        except Exception:
            launch_kwargs['channel'] = 'chrome'
            b = p.chromium.launch(**launch_kwargs)
    def spawn(pg, sid):
        # the fleet is capped, so rare species never seed; trim and ask the page
        # to spawn the missing one (window.__spawnSchool is the boot debug handle)
        pg.evaluate("(() => { while (window.__fleet.length > 2) window.__fleet.pop(); })()")
        for _ in range(60):
            n = pg.evaluate("(id) => window.__spawnSchool(id, false)", sid)
            if n:
                # capture_fish.js needs a fleet of >=4 fish (single-fish species:
                # cleaner, puffer), so top up with a common school after the target
                pg.evaluate("(() => { if (window.__fleet.length < 4) window.__spawnSchool('yellow', false); })()")
                return n
            time.sleep(1)
        return 0

    for attempt in range(1, ATTEMPTS + 1):
        missing = sorted(WANT - have())
        if not missing:
            break
        sid = missing[0]
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        strip_live_reload(pg, URL)
        pg.goto(URL + "?v=%d" % attempt, wait_until="load", timeout=60000)
        pg.wait_for_function("window.__fleet && window.__fleet.length > 3", timeout=240000)
        n = spawn(pg, sid)
        ids = pg.evaluate("window.__fleet.map(f => f.spec && f.spec.id).filter(Boolean)")
        print("attempt %d: spawn %s -> %d; fleet %s" % (attempt, sid, n, sorted(set(ids))))
        if n:
            print("  captured:", pg.evaluate(JS))
        pg.close()
        time.sleep(2)
    b.close()

print("missing after %d attempt(s): %s" % (ATTEMPTS, sorted(WANT - have())))
sys.exit(1 if (WANT - have()) else 0)
