# PROVENANCE (archived 2026-11-27, ACHILLES-T04 recipe preservation task):
# Verbatim copy of the film_turn_v1.py used for the Achilles Tang t04 rebuild arc, taken from
# /tmp/opencode/achilles-t04/ (the t04 working dir; GLB evidence: tools/webgl/shots/
# ACHILLES_T04/, shipped t01c1 comparison, gates green 2026-11-27).
# Stage: v1 3-yaw turn film through the canonical studio (route interception)
# WARNING for reuse on other species: this file HARD-CODES Achilles constants
# (NPZ mask shape 521x1026, L=11.84, ASPECT, fin s-ranges, fin geometry tables,
# eye/snout anchors, md5 27395c91...). Derive per-species tables from that species'
# own loft NPZ + live GLB; do NOT sed-replace numbers. See tools/fish-3d/rebuild/
# (moorish_t04 lane derives its own tables) and tools/webgl/pilot/GATES.md.
#!/usr/bin/env python3
"""film_turn_v1.py — T04achilles v1 3-yaw turn film (promotion step 1, system python3).

Films negatives B-turn-T04achilles-f0..2 (yaw 28/58/85, filmTurn legacy path,
amp 0.15375 = 0.615*0.25, balance {1,1}) through the CANONICAL studio via the
committed pilot/turn_page_runner.js, using Playwright route interception to swap
achilles_tang_t04.glb for the studio's t01c1 bake GLB (zero repo edits).
turn_film_driver.js <script src> is route-intercepted with the shot-port patch
only (private shot sink; :8082 is taken on this host). Negatives land in
tools/webgl/shots/ (shot_server OUT fixed) and STAY there for turn_bake.py.
Servers: private serve.py + shot_server.py on free ports, ALWAYS stopped in finally.
"""
import glob
import os
import socket
import subprocess
import sys
import time

TMP = '/tmp/opencode/achilles-t04'
ROOT = '/home/josh/mellys-aquarium'
PILOT = os.path.join(ROOT, 'tools', 'webgl', 'pilot')
SHOTS = os.path.join(ROOT, 'tools', 'webgl', 'shots')
GLB = os.path.join(TMP, 'achilles_tang_t04.glb')
LOGS = os.path.join(TMP, 'logs')

ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


def wait_port(port, timeout=30):
    t0 = time.time()
    while time.time() - t0 < timeout:
        s = socket.socket()
        ok = s.connect_ex(('127.0.0.1', port)) == 0
        s.close()
        if ok:
            return True
        time.sleep(0.5)
    return False


def main():
    serve_port, shot_port = free_port(), free_port()
    print('serve :%d  shot :%d' % (serve_port, shot_port), flush=True)
    turn = open(os.path.join(PILOT, 'turn_film_driver.js')).read()
    assert '127.0.0.1:8082' in turn
    turn = turn.replace('127.0.0.1:8082', '127.0.0.1:%d' % shot_port)
    servers = []
    try:
        for name, script, port in (('serve', 'serve.py', serve_port),
                                   ('shot_server', 'shot_server.py', shot_port)):
            lf = open(os.path.join(LOGS, name + '_turnv1.log'), 'w')
            pr = subprocess.Popen([sys.executable, os.path.join(ROOT, 'tools', 'webgl', script),
                                   str(port)], stdout=lf, stderr=subprocess.STDOUT, cwd=ROOT)
            servers.append((pr, lf))
            if not wait_port(port):
                raise RuntimeError('%s never came up on :%d' % (name, port))
        run_film(serve_port, turn)
    finally:
        for pr, lf in servers:
            pr.terminate()
            try:
                pr.wait(timeout=8)
            except subprocess.TimeoutExpired:
                pr.kill()
            lf.close()
        print('servers stopped', flush=True)
    return 0


def run_film(serve_port, DRV_TURN):
    from playwright.sync_api import sync_playwright
    glb_bytes = open(GLB, 'rb').read()
    with sync_playwright() as p:
        try:
            b = p.chromium.launch(executable_path='/usr/bin/chromium', headless=True, args=ARGS)
        except Exception:
            b = p.chromium.launch(headless=True, args=ARGS)
        pg = b.new_page(viewport={'width': 1600, 'height': 900})
        pg.set_default_timeout(300000)
        errs = []
        pg.on('console', lambda m: errs.append(m.text[:90]) if 'Shader Error' in m.text else None)
        pg.on('pageerror', lambda e: errs.append(str(e)[:160]))
        seen = []

        def route_glb(route):
            seen.append(route.request.url.rsplit('/', 1)[1])
            route.fulfill(status=200, headers={'content-type': 'model/gltf-binary'},
                          body=glb_bytes)
        pg.route('**/achilles_tang*.glb', route_glb)

        def route_turn_driver(route):  # port-patched in-memory copy, nothing else
            route.fulfill(status=200, headers={'content-type': 'application/javascript'},
                          body=DRV_TURN)
        pg.route('**/pilot/turn_film_driver.js', route_turn_driver)

        url = ('http://127.0.0.1:%d/tools/webgl/index.html?bake=achilles&frames=1&v=qv4turn-1127'
               % serve_port)
        pg.goto(url, wait_until='load', timeout=120000)
        t0 = time.time()
        while time.time() - t0 < 240:
            if pg.evaluate('() => !!(window.__dbg && window.__dbg.fish && window.pauseAll '
                           '&& window.__fleet && window.__fleet.length === 1)'):
                break
            time.sleep(2)
        else:
            raise RuntimeError('fish page never booted')
        print('page booted, intercepted GLBs:', seen, flush=True)
        assert seen, 'no GLB request intercepted'

        # v1 turn law: amp = 25% of the species swim uAmp (0.615*0.25 = 0.15375),
        # balance defaults {1,1} = shipped rig, no bend (filmTurn legacy path).
        pg.evaluate("""() => new Promise(res => {
            const s = document.createElement('script');
            s.src = '/tools/webgl/pilot/turn_page_runner.js?id=T04achilles&amp=0.15375';
            s.onload = res; s.onerror = () => res();
            document.head.appendChild(s); })""")
        state = ''
        t0 = time.time()
        while time.time() - t0 < 600:
            state = pg.evaluate('() => document.documentElement.dataset.turnstate || ""')
            if state.startswith('done:') or state.startswith('error'):
                break
            time.sleep(3)
        print('turn state:', state[:200], flush=True)
        assert state.startswith('done:'), 'turn runner never finished: %r' % state
        assert 'NON-200' not in state, 'turn non-200 POSTs: %r' % state
        n = len(glob.glob(os.path.join(SHOTS, 'B-turn-T04achilles-f*.png')))
        assert n == 3, 'only %d/3 v1 turn negatives' % n
        pg.close()
        b.close()
    assert not errs, 'shader/page errors: %r' % errs[:3]
    print('V1 TURN FILM OK:', sorted(os.path.basename(f) for f in
          glob.glob(os.path.join(SHOTS, 'B-turn-T04achilles-f*.png'))), flush=True)


if __name__ == '__main__':
    sys.exit(main())
