#!/usr/bin/env python3
"""REEF-06a-P2 hero-frame measure runner — MEASURE ONLY, ships nothing.

Drives pilot/reef_hero_bake04.html (verbatim copy of the candidate-C bake scene
+ one URL-parameterised boulder_04 TEST placement) on my own studio server
(serve.py :8091), collects the color/depth/id passes, and splits them into a
candidate layer dir in the exact composed_reef.py format with PINNED depth-split
thresholds (measured from the committed composed_c passes: p30=38.56, p70=68.06)
so baseline-vs-boulder differs ONLY by the boulder's pixels — never by a global
percentile reclassification.

Two phases because no single interpreter here has both playwright (system) and
PIL/scipy (tools/fish-render/.venv): `capture` uses playwright + a minimal stdlib
shot sink; `split` imports the existing composed_reef/floor_fix code paths.
Gates (reef_density_probe --candidate, floor_gate) are run by the caller on the
produced dir.

usage (front-end, any python):
  python3 tools/webgl/pilot/reef_hero_measure.py OUTDIR [--show-boulder]
         [--bx 20.4 --by -15.16 --bz -11.5 --bh 5.0 --byaw 0.4] [--page URL]
"""
import argparse
import base64
import json
import os
import subprocess
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
W, H = 1280, 720


def free_port():
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


class Sink(BaseHTTPRequestHandler):
    out_dir = '.'

    def _cors(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Private-Network', 'true')

    def do_OPTIONS(self):
        self.send_response(200); self._cors(); self.end_headers()

    def do_POST(self):
        name = self.path.split('name=')[-1].split('&')[0]
        body = self.rfile.read(int(self.headers.get('Content-Length', 0))).decode()
        if body.startswith('data:'):
            body = body.split(',', 1)[1]
        with open(os.path.join(self.out_dir, name + '.png'), 'wb') as f:
            f.write(base64.b64decode(body))
        self.send_response(200); self._cors(); self.end_headers(); self.wfile.write(b'ok')

    def log_message(self, *a):
        pass


def _opt(place, key):
    """capture() is called with an argparse Namespace (orchestrated path) or a
    plain dict (phase-replay path)."""
    return place[key] if isinstance(place, dict) else getattr(place, key, None)


def capture(out_dir, show_boulder, place, page):
    from playwright.sync_api import sync_playwright
    os.makedirs(out_dir, exist_ok=True)
    Sink.out_dir = out_dir
    port = free_port()
    srv = ThreadingHTTPServer(('127.0.0.1', port), Sink)
    srv.timeout = 0.5
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    qs = 'shotPort=%d&candidate=C' % port
    if _opt(place, 'extra'):
        qs += '&extra=%s' % _opt(place, 'extra')
    if show_boulder:
        qs += '&bshow=1&bx=%g&by=%g&bz=%g&bh=%g&byaw=%g' % (
            place['bx'], place['by'], place['bz'], place['bh'], place['byaw'])
    url = '%s/tools/webgl/pilot/reef_hero_bake04.html?%s' % (page, qs)
    with sync_playwright() as p:
        launch = dict(args=["--no-sandbox", "--disable-dev-shm-usage",
                            "--enable-unsafe-swiftshader"])
        if not os.path.isdir(os.path.expanduser('~/.cache/ms-playwright')):
            launch['executable_path'] = '/usr/bin/chromium'   # same browser as composed_reef.py
        b = p.chromium.launch(**launch)
        pg = b.new_page(viewport={'width': W, 'height': H})
        strip_live_reload(pg, url)
        pg.goto(url, wait_until='load', timeout=60_000)
        pg.wait_for_function(
            "document.getElementById('status').textContent.startsWith('done')",
            timeout=240_000)
        report = pg.evaluate('window.__heroReport') or {}
        status = pg.evaluate("document.getElementById('status').textContent")
        b.close()
    srv.shutdown()
    json.dump({'status': status, 'objects': report.get('objects', report),
               'boulder': report.get('boulder', None)},
              open(os.path.join(out_dir, 'hero_report.json'), 'w'), indent=1)
    print('page status:', status)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--phase', choices=('capture', 'split'), default=None)
    ap.add_argument('--show-boulder', action='store_true')
    ap.add_argument('--bx', type=float, default=20.4)
    ap.add_argument('--by', type=float, default=-15.16)
    ap.add_argument('--bz', type=float, default=-11.5)
    ap.add_argument('--bh', type=float, default=5.0)
    ap.add_argument('--byaw', type=float, default=0.4)
    ap.add_argument('--extra', default=None,
                    help='measure-only extra placement class on the hero page '
                         "(e.g. '4rr' = red-route-1's four near-right rocks)")
    ap.add_argument('--page', default='http://127.0.0.1:8091')
    ap.add_argument('--split-py', default=os.path.join(
        REPO, 'tools', 'fish-render', '.venv', 'bin', 'python'))
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    if a.phase == 'split':
        from reef_hero_split import split_dir          # venv-only module
        return split_dir(out)
    if a.phase == 'capture':
        return capture(out, a.show_boulder, a, a.page)
    # orchestrate: capture here (has playwright), split in the scenery venv (has PIL)
    capture(out, a.show_boulder,
            dict(bx=a.bx, by=a.by, bz=a.bz, bh=a.bh, byaw=a.byaw, extra=a.extra), a.page)
    cmd = [a.split_py, os.path.abspath(__file__), out, '--phase', 'split']
    r = subprocess.run(cmd)
    sys.exit(r.returncode)


if __name__ == '__main__':
    main()
