#!/usr/bin/env python3
"""film_turn2_candidate.py - Film yellow_tang with uTurnYaw C-bend and bake candidate sheet.

Does not touch production images/fish/.
Outputs to tools/fish-3d/build/candidate_turn2/yellow_tang/
"""
import argparse
import glob
import json
import os
import shutil
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
from fleet_film_run import fishcore_amp, STEM

parser = argparse.ArgumentParser(description="Film turn2 candidate with C-bend.")
parser.add_argument("species", nargs="?", default="yellow", help="Bake ID / species stem (default: yellow)")
parser.add_argument("--port", type=int, default=8092, help="Studio server port (default: 8092)")
parser.add_argument("--outdir", default=None, help="Candidate output directory")
args = parser.parse_args()

BID = args.species
if BID not in STEM:
    inv = {v: k for k, v in STEM.items()}
    if BID in inv:
        BID = inv[BID]
STEM_NAME = STEM[BID]
PORT = args.port
if args.outdir:
    OUTDIR = os.path.abspath(args.outdir)
else:
    OUTDIR = os.path.abspath(os.path.join(ROOT, "tools", "fish-3d", "build", "candidate_turn2", STEM_NAME))
os.makedirs(OUTDIR, exist_ok=True)
SHOTS_DIR = os.path.join(ROOT, "tools", "webgl", "shots")
os.makedirs(SHOTS_DIR, exist_ok=True)

def is_port_listening(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.0)
        return s.connect_ex(('127.0.0.1', port)) == 0

spawned_servers = []

def ensure_server(port, script_path):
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

try:
    ensure_server(PORT, os.path.join(ROOT, "tools", "webgl", "serve.py"))
    ensure_server(8082, os.path.join(ROOT, "tools", "webgl", "shot_server.py"))

    # Remove stale shots for this bid
    for f in glob.glob(os.path.join(SHOTS_DIR, f"B2-turn-{BID}-f*.png")):
        try:
            os.remove(f)
        except Exception:
            pass

    from playwright.sync_api import sync_playwright

    launch_kwargs = {
        'headless': True,
        'args': [
            '--no-sandbox', '--disable-dev-shm-usage', '--use-gl=angle',
            '--use-angle=swiftshader', '--enable-unsafe-swiftshader'
        ]
    }

    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(**launch_kwargs)
        except Exception:
            launch_kwargs['channel'] = 'chrome'
            b = pw.chromium.launch(**launch_kwargs)

        pg = b.new_page(viewport={'width': 1600, 'height': 900})
        pg.set_default_timeout(240000)
        errs = []
        pg.on('console', lambda m: errs.append(m.text[:90]) if 'Shader Error' in m.text else None)
        pg.on('pageerror', lambda e: errs.append(str(e)[:160]))

        url = f'http://127.0.0.1:{PORT}/tools/webgl/?bake={BID}&frames=1&v=cbend-{int(time.time())}'
        print(f"Navigating to {url}...")
        pg.goto(url, wait_until='load', timeout=120000)

        t0 = time.time()
        while time.time() - t0 < 240:
            if pg.evaluate('() => !!(window.__dbg && window.__dbg.fish && window.pauseAll)'):
                break
            time.sleep(2)
        else:
            raise SystemExit('fish page never booted')

        print("Fish booted. Loading driver and executing filmTurn2...")
        src = open(os.path.join(HERE, 'turn_film_driver.js'), encoding='utf8').read()
        amp = round(fishcore_amp(STEM_NAME) * 0.25, 4)
        yaws = [0, 22.5, 45, 67.5, 90]

        eval_code = f"""(async () => {{
            {src}
            return await window.__filmTurn2({json.dumps(BID)}, {amp}, {json.dumps(yaws)}, {json.dumps('B2-turn-' + BID)}, {{d: 1.0, s: 1.0}});
        }})()"""

        res = pg.evaluate(eval_code)
        print("filmTurn2 result:", res.get('statuses'))
        for p_ in res.get('poses', []):
            print(f"  yaw {p_['yaw']:4.1f}: bbox={p_['bbox']} w={p_['w']} h={p_['h']} fill={p_['fill']}")

        pg.close()
        b.close()

finally:
    for proc in spawned_servers:
        try:
            proc.terminate()
        except Exception:
            pass

# Check negatives
shots = [os.path.join(SHOTS_DIR, f"B2-turn-{BID}-f{k}.png") for k in range(5)]
missing = [s for s in shots if not os.path.exists(s)]
if missing:
    raise SystemExit(f"Missing negative shots: {missing}")

# Copy shots to candidate outdir/shots
cand_shots = os.path.join(OUTDIR, "shots")
os.makedirs(cand_shots, exist_ok=True)
for s in shots:
    shutil.copy2(s, cand_shots)
print(f"Copied 5 negatives to {cand_shots}")

# Bake candidate sheet
cand_report = os.path.join(OUTDIR, "turn2_report.json")
bake_cmd = [
    sys.executable,
    os.path.join(HERE, "turn2_bake.py"),
    f"--outdir={OUTDIR}",
    f"--report={cand_report}",
    f"--shots={cand_shots}",
    BID
]
print("Running bake:", " ".join(bake_cmd))
subprocess.run(bake_cmd, check=True)

# Run turn2_check on candidate sheet
check_cmd = [
    sys.executable,
    os.path.join(HERE, "turn2_check.py"),
    "--species", STEM_NAME,
    "--fish-dir", OUTDIR,
    "--report", cand_report
]
print("Running check:", " ".join(check_cmd))
subprocess.run(check_cmd, check=True)
print("Candidate filming, bake, and gate checks COMPLETE!")
