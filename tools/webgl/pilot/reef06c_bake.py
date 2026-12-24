#!/usr/bin/env python3
"""REEF-06c corrected-candidate bake driver — measure-only, writes /tmp only.

Captures the three passes of the CURRENT tools/webgl/reef_bake.js candidate table
from my own studio server (serve.py :8091) and splits them with the REEF-06b
corrected instruments (pilot/reef_hero_split.split_dir: upright passes, PINNED
depth-split thresholds 38.56/68.06 measured from the committed composed_c passes,
manifest at the crop's own offset). Pinned thresholds keep the A/B against the
06b baseline honest: layer membership shifts only by real pixels, never by a
global percentile reclassification.

usage (system python has playwright; the split re-runs itself under the scenery
venv, same two-phase pattern as pilot/reef_hero_measure.py):
  python3 tools/webgl/pilot/reef06c_bake.py OUTDIR [--page http://127.0.0.1:8091]
"""
import argparse
import json
import os
import subprocess
import sys
import threading
from http.server import ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
from reef_hero_measure import Sink, free_port          # 06a instrument: shot sink
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402
W, H = 1280, 720


def capture(out_dir, page):
    from playwright.sync_api import sync_playwright
    os.makedirs(out_dir, exist_ok=True)
    Sink.out_dir = out_dir
    port = free_port()
    srv = ThreadingHTTPServer(('127.0.0.1', port), Sink)
    srv.timeout = 0.5
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = '%s/tools/webgl/reef_bake.html?shotPort=%d&candidate=C' % (page, port)
    with sync_playwright() as p:
        launch = dict(args=["--no-sandbox", "--disable-dev-shm-usage",
                            "--enable-unsafe-swiftshader"])
        if not os.path.isdir(os.path.expanduser('~/.cache/ms-playwright')):
            launch['executable_path'] = '/usr/bin/chromium'
        b = p.chromium.launch(**launch)
        pg = b.new_page(viewport={'width': W, 'height': H})
        strip_live_reload(pg, url)
        pg.goto(url, wait_until='load', timeout=60_000)
        msgs = []
        pg.on('console', lambda m: msgs.append(m.type + ':' + m.text[:200]))
        pg.on('pageerror', lambda e: msgs.append('pageerror:' + str(e)[:300]))
        pg.wait_for_function(
            "document.getElementById('status').textContent.startsWith('done') "
            "|| document.getElementById('status').textContent.startsWith('ERROR')",
            timeout=240_000)
        status = pg.evaluate("document.getElementById('status').textContent")
        report = pg.evaluate('window.__heroReport') or {}
        b.close()
    srv.shutdown()
    json.dump({'status': status, 'objects': report.get('objects', report),
               'boulder': None},
              open(os.path.join(out_dir, 'hero_report.json'), 'w'), indent=1)
    if status.startswith('ERROR'):
        print('CONSOLE/ERRORS:', *msgs[-20:], sep='\n  ')
        raise SystemExit('bake page failed: ' + status)
    print('page status:', status)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--phase', choices=('capture', 'split'), default=None)
    ap.add_argument('--page', default='http://127.0.0.1:8091')
    ap.add_argument('--split-py', default=os.path.join(
        REPO, 'tools', 'fish-render', '.venv', 'bin', 'python'))
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    if a.phase == 'split':
        from reef_hero_split import split_dir
        return split_dir(out)
    if a.phase == 'capture':
        return capture(out, a.page)
    capture(out, a.page)
    r = subprocess.run([a.split_py, os.path.abspath(__file__), out,
                        '--phase', 'split'])
    sys.exit(r.returncode)


if __name__ == '__main__':
    main()
