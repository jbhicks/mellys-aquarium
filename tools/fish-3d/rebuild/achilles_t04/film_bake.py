# PROVENANCE (archived 2026-11-27, ACHILLES-T04 recipe preservation task):
# Verbatim copy of the film_bake.py used for the Achilles Tang t04 rebuild arc, taken from
# /tmp/opencode/achilles-t04/ (the t04 working dir; GLB evidence: tools/webgl/shots/
# ACHILLES_T04/, shipped t01c1 comparison, gates green 2026-11-27).
# Stage: Phase A: canonical-studio film chain via Playwright route interception (sheet baking)
# WARNING for reuse on other species: this file HARD-CODES Achilles constants
# (NPZ mask shape 521x1026, L=11.84, ASPECT, fin s-ranges, fin geometry tables,
# eye/snout anchors, md5 27395c91...). Derive per-species tables from that species'
# own loft NPZ + live GLB; do NOT sed-replace numbers. See tools/fish-3d/rebuild/
# (moorish_t04 lane derives its own tables) and tools/webgl/pilot/GATES.md.
#!/usr/bin/env python3
"""film_bake.py — ACHILLES T04 candidate film+bake orchestrator (Phase A, system python3).

Films 24-frame swim negatives + 5-pose turn2 (bend 0.6, the V-19-approved law) + the
11-rung pitch/bank posture rig of /tmp/opencode/achilles-t04/achilles_tang_t04.glb
through the CANONICAL studio film chain, using Playwright route interception to swap
the bake GLB (no repo file is edited). Commitment drivers are read as text and only
the shot-server POST port (swim name prefix) is patched in memory.

Phase B (repo .venv, bake_evidence.py): sandbox pilot_bake/turn2_bake + gates + evidence.

Servers: private serve.py + shot_server.py on free ports, logs under this dir,
ALWAYS stopped in finally. Negatives land in tools/webgl/shots (shot_server OUT is
fixed); we then move them to raw_frames/ and delete the .id sidecars we created.
"""
import glob
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time

TMP = '/tmp/opencode/achilles-t04'
ROOT = '/home/josh/mellys-aquarium'
PILOT = os.path.join(ROOT, 'tools', 'webgl', 'pilot')
SHOTS = os.path.join(ROOT, 'tools', 'webgl', 'shots')
GLB = os.path.join(TMP, 'achilles_tang_t04.glb')
SANDBOX = os.path.join(TMP, 'sandbox')
RAW = os.path.join(TMP, 'raw_frames')
LOGS = os.path.join(TMP, 'logs')
VENV_PY = os.path.join(ROOT, '.venv', 'bin', 'python')

ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]

# 11-rung witness posture set, verbatim from pilot/pitchbank_film.py POSES (S2 law)
POSES = [
    dict(name='level', yaw=0, pitch=0, bank=0),
    dict(name='climb', yaw=0, pitch=-12, bank=0),
    dict(name='dive', yaw=0, pitch=12, bank=0),
    dict(name='steep_climb', yaw=0, pitch=-22, bank=0),
    dict(name='steep_dive', yaw=0, pitch=22, bank=0),
    dict(name='ref_yaw20', yaw=20, pitch=0, bank=0),
    dict(name='bank_a', yaw=20, pitch=0, bank=16),
    dict(name='bank_b', yaw=20, pitch=0, bank=-16),
    dict(name='ref_yaw30', yaw=30, pitch=0, bank=0),
    dict(name='hardbank_a', yaw=30, pitch=0, bank=31),
    dict(name='hardbank_b', yaw=30, pitch=0, bank=-31),
]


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


def build_sandbox(shot_port):
    """Copy the committed bake/check/sheet_repair chain to /tmp and point it at the
    candidate scope. Port/prefix patches are in-memory driver text only."""
    os.makedirs(SANDBOX, exist_ok=True)
    os.makedirs(os.path.join(SANDBOX, 'pilot'), exist_ok=True)
    os.makedirs(RAW, exist_ok=True)
    os.makedirs(LOGS, exist_ok=True)
    shutil.copy2(os.path.join(ROOT, 'tools', 'webgl', 'pilot_bake.py'),
                 os.path.join(SANDBOX, 'pilot_bake.py'))
    for f in ('turn2_bake.py', 'turn2_check.py', 'sheet_repair.py'):
        shutil.copy2(os.path.join(PILOT, f), os.path.join(SANDBOX, f))
    shutil.copy2(os.path.join(PILOT, 'sheet_repair.py'),
                 os.path.join(SANDBOX, 'pilot', 'sheet_repair.py'))

    p = os.path.join(SANDBOX, 'pilot_bake.py')
    s = open(p).read()
    s = s.replace("prod_dir = os.path.join(ROOT, 'images', 'fish')",
                  "prod_dir = os.path.join(HERE, '_prod_stub')\n    "
                  "os.makedirs(prod_dir, exist_ok=True)  # candidate scope: no repo stats")
    open(p, 'w').write(s)

    p = os.path.join(SANDBOX, 'turn2_bake.py')
    s = open(p).read()
    s = s.replace("sys.path.insert(0, os.path.dirname(HERE))",
                  "sys.path.insert(0, HERE)  # sandbox: pilot_bake sits beside us")
    s = re.sub(r"^SHOTS = .*$", "SHOTS = %r" % RAW, s, flags=re.M)
    s = re.sub(r"^FISH = .*$", "FISH = %r" % os.path.join(TMP, 'sheets'), s, flags=re.M)
    s = re.sub(r"JOBS = \{.*?\}", "JOBS = {'T04TURN2-achilles': 'achilles_tang'}", s, count=1, flags=re.S)
    s = s.replace("'B2-turn-%s-f%d.png' % (bid, k)", "'%s-f%d.png' % (bid, k)")
    open(p, 'w').write(s)

    p = os.path.join(SANDBOX, 'turn2_check.py')
    s = open(p).read()
    s = re.sub(r"^FISH = .*$", "FISH = %r" % os.path.join(TMP, 'sheets'), s, flags=re.M)
    s = re.sub(r"V2 = \([^)]*\)", "V2 = ('achilles_tang',)", s, count=1, flags=re.S)
    open(p, 'w').write(s)

    # in-memory driver text: only the shot POST port (+ swim name prefix) is patched
    swim = open(os.path.join(PILOT, 'swim_film_driver.js')).read()
    assert '127.0.0.1:8082' in swim
    swim = swim.replace('127.0.0.1:8082', '127.0.0.1:%d' % shot_port)
    swim = swim.replace('/shot?name=B-pilot-', '/shot?name=T04SWIM-')
    turn = open(os.path.join(PILOT, 'turn_film_driver.js')).read()
    assert '127.0.0.1:8082' in turn
    turn = turn.replace('127.0.0.1:8082', '127.0.0.1:%d' % shot_port)
    return swim, turn


def main():
    serve_port, shot_port = free_port(), free_port()
    print('serve :%d  shot :%d' % (serve_port, shot_port), flush=True)
    drv_swim, drv_turn = build_sandbox(shot_port)
    servers = []
    try:
        for name, script, port in (('serve', 'serve.py', serve_port),
                                   ('shot_server', 'shot_server.py', shot_port)):
            lf = open(os.path.join(LOGS, name + '.log'), 'w')
            pr = subprocess.Popen([sys.executable, os.path.join(ROOT, 'tools', 'webgl', script),
                                   str(port)], stdout=lf, stderr=subprocess.STDOUT, cwd=ROOT)
            servers.append((pr, lf))
            if not wait_port(port):
                raise RuntimeError('%s never came up on :%d' % (name, port))
        run_film(serve_port, drv_swim, drv_turn)
    finally:
        for pr, lf in servers:
            pr.terminate()
            try:
                pr.wait(timeout=8)
            except subprocess.TimeoutExpired:
                pr.kill()
            lf.close()
        print('servers stopped', flush=True)
    return subprocess.call([VENV_PY, os.path.join(TMP, 'bake_evidence.py')])


def run_film(serve_port, drv_swim, drv_turn):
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
        url = ('http://127.0.0.1:%d/tools/webgl/index.html?bake=achilles&frames=1&v=t04-1127'
               % serve_port)
        pg.goto(url, wait_until='load', timeout=120000)
        t0 = time.time()
        while time.time() - t0 < 240:
            if pg.evaluate('() => !!(window.__dbg && window.__dbg.fish && window.pauseAll)'):
                break
            time.sleep(2)
        else:
            raise RuntimeError('fish page never booted')
        print('page booted, intercepted GLBs:', seen, flush=True)
        amp_swim, amp_turn = 0.615, 0.1538  # fishcore 0.16/0.26 ; turn = 25% (film law)
        bob = pg.evaluate('() => window.__fleet[0].uniforms.uBob.value')

        # ---- swim: fire + poll (fleet_film_run pattern) ----
        pg.evaluate(drv_swim + "\n; window.__p = filmSwim('achilles', %s, %s, 24);" % (amp_swim, bob))
        n, t0, last = 0, time.time(), 0
        while time.time() - t0 < 600:
            n = len(glob.glob(os.path.join(SHOTS, 'T04SWIM-achilles-f*.png')))
            if n >= 24:
                break
            if n - last >= 6:
                print('  swim negatives %d/24' % n, flush=True)
                last = n
            time.sleep(3)
        print('swim negatives: %d, bob=%s' % (n, bob), flush=True)
        assert n >= 24, 'only %d/24 swim negatives' % n

        # ---- turn2: awaited rig call (pitchbank pattern), bend 0.6 = V-19 ----
        t2 = pg.evaluate("""(async () => {
            %s
            window.__t2 = await window.__filmTurn2('achilles', %s, [0,22.5,45,67.5,90],
                                                   'T04TURN2-achilles', {bend: 0.6});
            return JSON.stringify(window.__t2.statuses); })()""" % (drv_turn, amp_turn))
        print('turn2 statuses:', t2, flush=True)
        res = pg.evaluate('() => JSON.stringify(window.__t2)')
        json.dump(json.loads(res), open(os.path.join(RAW, 'T04TURN2-achilles-res.json'), 'w'))
        assert len(glob.glob(os.path.join(SHOTS, 'T04TURN2-achilles-f*.png'))) == 5

        # ---- posture (pitchbank FISH-MOVE-02 rungs, swim amp) ----
        po = pg.evaluate("""(async () => {
            %s
            window.__po = await window.__filmPosture('achilles', %s, %s, 'T04POST-achilles',
                                                     {d: 1, s: 1});
            return JSON.stringify(window.__po); })()""" % (drv_turn, amp_swim, json.dumps(POSES)))
        json.dump(json.loads(po), open(os.path.join(RAW, 'T04POST-achilles-res.json'), 'w'))
        print('posture statuses:', json.loads(po)['statuses'], flush=True)
        pg.close()
        b.close()
    assert not errs, 'shader/page errors: %r' % errs[:3]

    # move our negatives out of the shared shots dir; clean our .id sidecars
    for f in sorted(glob.glob(os.path.join(SHOTS, 'T04*-f*.png'))):
        shutil.move(f, os.path.join(RAW, os.path.basename(f)))
        idc = f[:-4] + '.id'
        if os.path.exists(idc):
            os.remove(idc)
    left = [f for f in glob.glob(os.path.join(SHOTS, 'T04*'))]
    print('moved negatives; leftovers in shots/:', left, flush=True)
    print('PHASE A OK', flush=True)


if __name__ == '__main__':
    sys.exit(main())
