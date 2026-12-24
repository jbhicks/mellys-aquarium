# pitchbank_film.py — FISH-MOVE-02 pitch/bank PARTIAL-POSE candidate film (S1: studio lane only).
# Films the witness-rung posture set for ONE pilot species (yellow_tang) with the filmPosture
# rig (additive in turn_film_driver.js). Negatives -> /tmp/opencode/pbmove/.
# V-18 ADOPTED LAW (2026-11-26): the floors are posture_bars.py's scan-geometry law,
# called through its own functions — no divergent copy lives here:
#   * per-pose true projected area (area_grade): pitch 0.98-1.02 of level, yaw refs
#     0.89-1.03, banks cos(beta+2deg)-0.01 .. 1.03 of their yaw-only ref;
#   * per-pair bank separation (bank_grade): foreshorten >= 8 px AND
#     (|dh| >= 8 OR |dtop| >= 8 OR |dtheta| >= 2 deg) AND opposite signs;
#   * plus status 200, zero edge px, and the rung-relative PCA tilt >= 70% bar.
# Retired here: the loft-era bbox-fill +-20% (scored the box, not the fish — missed
# the achilles steep_dive false-fill) and the dorsal pair-gap >= 15 px (false-failed
# the symmetric yellow disc at 9/8 px). Negative controls: /tmp/opencode/v18_controls.py
# runs the copied-sign and 11% dorsal-erase forgeries through THIS gate path.
# usage: python pitchbank_film.py [species] [--port 8091] [--shot-port 8082] [--out path/to/dir] [--gpu]
import argparse
import glob
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import browser_args  # shared SwiftShader default / opt-in --gpu Chromium flags
import posture_bars as PB  # canonical law: area_grade / bank_grade / PAIRS
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

# rungs per S2: pitch sign = runtime law (climb = negative rotation.x); bank carries partial yaw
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
# names match PB.POSES, so PB.PAIRS/BANK/YAWREF key the law by rung name as-is.
assert [p['name'] for p in POSES] == PB.POSES


def film_cells(res, roll_map=None):
    """Adapter: rig pose rows -> posture_bars cells dicts. Same silhouette measure
    as the PNG negatives: area/w/h/fill from the same alpha>8 scan, top = bbox[1]
    (PNG top edge), tilt = PCA in render-buffer coords (posture_bars convention)."""
    cells = {p['name']: dict(area=p['area'], w=p['w'], h=p['h'], fill=p['fill'],
                             top=p['bbox'][1], bbox=list(p['bbox']), tilt=p['tiltDeg'])
             for p in res['poses']}
    if roll_map:
        for name, roll in roll_map.items():
            if name in cells:
                cells[name]['roll'] = roll
    return cells


def grade_poses(cells):
    """The V-18 gate law in one place: per-pose true-area band (PB.area_grade) and
    per-pair separation-channel bank (PB.bank_grade). Takes any posture_bars-shaped
    cells dict — the negative controls are proven through exactly this path.
    Returns ({pose: bool}, area rows, bank grades [(ref, pair, beta, grade)])."""
    rows = PB.area_grade(cells)
    ok = {r['cell']: bool(r['new_pass']) for r in rows}
    grades = []
    for ref, pair, beta in PB.PAIRS:
        g = PB.bank_grade(cells, ref, pair, beta)
        grades.append((ref, pair, beta, g))
        for q in pair:
            ok[q] = ok[q] and g['new_pass']
    return ok, rows, grades


def is_port_listening(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.0)
        return s.connect_ex(('127.0.0.1', port)) == 0


def ensure_server(port, script_path, spawned_servers):
    if not is_port_listening(port):
        proc = subprocess.Popen([sys.executable, script_path, str(port)], cwd=ROOT)
        spawned_servers.append(proc)
        t0 = time.time()
        while time.time() - t0 < 10:
            if is_port_listening(port):
                break
            time.sleep(0.5)
        else:
            raise RuntimeError(f"Server at port {port} failed to start")


def launch_browser(pw, browser_path=None, gpu=False):
    """Launch Chromium with browser_args (SwiftShader default; --gpu / AQUARIUM_WEBGL_GPU=1 hardware)."""
    launch_kwargs = {
        'headless': True,
        'args': browser_args.chromium_args(gpu=gpu),
    }
    if browser_path:
        launch_kwargs['executable_path'] = browser_path
    elif os.path.exists('/usr/bin/chromium'):
        launch_kwargs['executable_path'] = '/usr/bin/chromium'

    try:
        return pw.chromium.launch(**launch_kwargs)
    except Exception:
        launch_kwargs.pop('executable_path', None)
        try:
            return pw.chromium.launch(**launch_kwargs)
        except Exception:
            launch_kwargs['channel'] = 'chrome'
            return pw.chromium.launch(**launch_kwargs)


def load_driver_src(shot_port=8082):
    src = open(os.path.join(HERE, 'turn_film_driver.js'), encoding='utf8').read()
    if shot_port != 8082:
        src = src.replace('http://127.0.0.1:8082/shot?name=', f'http://127.0.0.1:{shot_port}/shot?name=')
    return src


def film_species_on_browser(browser, bid, amp, port=8091, shot_port=8082, driver_src=None):
    """Film POSES for one bake ID on an already-launched Playwright browser."""
    if driver_src is None:
        driver_src = load_driver_src(shot_port=shot_port)
    for stale in glob.glob(os.path.join(ROOT, 'tools/webgl/shots/B-posture-%s-f*' % bid)):
        try:
            os.remove(stale)
        except OSError:
            pass
    pg = browser.new_page(viewport={'width': 1600, 'height': 900})
    pg.set_default_timeout(240000)
    errs = []
    pg.on('console', lambda m: errs.append(m.text[:90]) if 'Shader Error' in m.text else None)
    pg.on('pageerror', lambda e: errs.append(str(e)[:160]))
    try:
        strip_live_reload(pg, f'http://127.0.0.1:{port}/tools/webgl/')
        pg.goto(f'http://127.0.0.1:{port}/tools/webgl/?bake={bid}&frames=1&v=pb-1120',
                wait_until='load', timeout=120000)
        t0 = time.time()
        while time.time() - t0 < 240:
            if pg.evaluate('() => !!(window.__dbg && window.__dbg.fish && window.pauseAll)'):
                break
            time.sleep(0.5)
        else:
            raise SystemExit('fish page never booted')
        gl_renderer = pg.evaluate("""() => {
            try {
                const gl = window.__renderer && window.__renderer.getContext && window.__renderer.getContext();
                if (!gl) return 'unknown';
                const ext = gl.getExtension('WEBGL_debug_renderer_info');
                return ext ? String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL)) : String(gl.getParameter(gl.RENDERER));
            } catch (e) { return 'err:' + e; }
        }""")
        res = pg.evaluate('(async () => { %s ; return await window.__filmPosture(%s, %s, %s, "B-posture-%s"); })()'
                          % (driver_src, json.dumps(bid), amp, json.dumps(POSES), bid))
        res['gl_renderer'] = gl_renderer
        return res, errs
    finally:
        pg.close()


def main():
    from fleet_film_run import fishcore_amp, STEM  # canonical amp law + id->stem map

    parser = argparse.ArgumentParser(description="Film witness-rung posture set for a species.")
    parser.add_argument("species", nargs="?", default="yellow", help="Bake ID / species stem (default: yellow)")
    parser.add_argument("--port", type=int, default=8091, help="Studio server port (default: 8091)")
    parser.add_argument("--shot-port", type=int, default=8082, help="Shot server port (default: 8082)")
    parser.add_argument("--out", default=None, help="Output directory for negatives (default: /tmp/opencode/pbmove or tempdir)")
    parser.add_argument("--browser-path", default=None, help="Custom browser executable path")
    browser_args.add_gpu_arg(parser)
    args = parser.parse_args()

    bid = args.species
    if bid not in STEM:
        inv = {v: k for k, v in STEM.items()}
        if bid in inv:
            bid = inv[bid]

    port = args.port
    shot_port = args.shot_port
    if args.out:
        out = os.path.abspath(args.out)
    else:
        out = '/tmp/opencode/pbmove' if os.path.isdir('/tmp') else os.path.join(tempfile.gettempdir(), 'pbmove')

    amp = fishcore_amp(STEM[bid])
    driver_src = load_driver_src(shot_port=shot_port)
    spawned_servers = []
    try:
        ensure_server(port, os.path.join(ROOT, "tools", "webgl", "serve.py"), spawned_servers)
        ensure_server(shot_port, os.path.join(ROOT, "tools", "webgl", "shot_server.py"), spawned_servers)

        with __import__('playwright.sync_api', fromlist=['sync_playwright']).sync_playwright() as pw:
            b = launch_browser(pw, browser_path=args.browser_path, gpu=args.gpu)
            try:
                res, errs = film_species_on_browser(
                    b, bid, amp, port=port, shot_port=shot_port, driver_src=driver_src
                )
            finally:
                b.close()
    finally:
        for proc in spawned_servers:
            try:
                proc.terminate()
                proc.wait(timeout=2)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out, exist_ok=True)
    with open(out + '.json', 'w') as f:
        json.dump(res, f)
    for f in glob.glob(os.path.join(ROOT, 'tools/webgl/shots/B-posture-%s-f*' % bid)):
        shutil.move(f, os.path.join(out, os.path.basename(f)))
    negs = sorted(glob.glob(os.path.join(out, 'B-posture-%s-f*.png' % bid)))
    print('amp', amp, 'negatives', len(negs), 'renderer', res.get('gl_renderer', 'unknown'), 'shader/page errors', errs[:2])
    print(json.dumps(res['poses'], indent=None))
    ok = True
    lev = res['poses'][0]
    by = {p['name']: p for p in res['poses']}
    roll_map = None
    probe_path = os.path.join('/tmp/opencode/row8-film', 'probe3d-%s-NEW.json' % bid)
    if os.path.exists(probe_path):
        probe = json.load(open(probe_path))
        roll_map = {p['name']: p['dorsal_deg_from_up'] for p in probe['poses']}
    _ok_by, rows, bank_gs = grade_poses(film_cells(res, roll_map))
    for p, row in zip(res['poses'], rows):
        st_ok = p['status'] == 200
        edge_ok = p['edge'] == 0
        area_ok = bool(row['new_pass'])  # true projected area vs its band, not bbox fill
        p['g'] = [st_ok, edge_ok, area_ok]
        ok = ok and st_ok and edge_ok and area_ok
        print('%-12s area/level %s yawref %s band %s -> %s'
              % (p['name'], row['a_vs_level'], row['a_vs_yawref'], row['band'], area_ok))
    for nm, refn, rung in [('climb', 'level', 12), ('dive', 'level', 12),
                            ('steep_climb', 'level', 22), ('steep_dive', 'level', 22)]:
        dev = abs(by[nm]['tiltDeg'] - by[refn]['tiltDeg'])
        tilt_ok = dev >= 0.7 * rung
        by[nm]['g'].append(tilt_ok)
        ok = ok and tilt_ok
        print('%-12s tilt dev %.1f vs rung %d (bar %.0f%%) -> %s' % (nm, dev, rung, 70, tilt_ok))
    for refn, pair, beta, g in bank_gs:
        bank_ok = bool(g['new_pass'])
        for q in pair:
            by[q]['g'].append(bank_ok)
        ok = ok and bank_ok
        print('%s ±%d: foreshorten %s px (bar >=8), |dh| %d |dtop| %d |dtheta| %.1f (any >= bar), '
              'theta %s opposite-sign %s -> %s'
              % (refn, beta, g['fore_px'], g['dh'], g['dtop'], g['dtheta'], g['theta'],
                 not g['same_sign'], bank_ok))
    print('GATES', 'PASS' if ok and len(negs) == len(POSES) else 'SEE ABOVE',
          '| anchor drift', max(abs(q['pivot'][0] - lev['pivot'][0]) + abs(q['pivot'][1] - lev['pivot'][1]) for q in res['poses']))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
