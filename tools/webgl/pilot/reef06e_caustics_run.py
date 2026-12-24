#!/usr/bin/env python3
"""REEF-06e L2 — run pilot/caustics_audit.js (unmodified) in the live studio
against the PROMOTED repo bytes (v0.25.31 tree: shipped caustics + the new
promoted mid band are what serve.py :8091 delivers).

Three laws, per the witness-rig contract (BOARD row "living light"):
  1. sand dapple moves per row band (cfade taper intact)
  2. fish carry the dapple (uCaustic 0.93+0.14c), zero clipped pixels
  3. wet-not-clipped: fish sheen / corals MATTE rough ~0.9
Plus REEF-04 field-on-solids (law 4: fieldPct / retention on rock+coral crowns).

Writes JSON to OUT and, with --shot, grabs a device-scale studio frame via
window.grab() (POSTed by serve.py to tools/webgl/shots/).

usage: python3 tools/webgl/pilot/reef06e_caustics_run.py OUT.json [--page URL] [--shot NAME]
"""
import argparse
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

W, H = 1280, 720


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--page', default='http://127.0.0.1:8091')
    ap.add_argument('--shot', default=None)
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    url = a.page + '/tools/webgl/index.html'
    with sync_playwright() as p:
        launch = dict(args=["--no-sandbox", "--disable-dev-shm-usage",
                            "--enable-unsafe-swiftshader"])
        if not os.path.isdir(os.path.expanduser('~/.cache/ms-playwright')):
            launch['executable_path'] = '/usr/bin/chromium'
        b = p.chromium.launch(**launch)
        pg = b.new_page(viewport={'width': W, 'height': H})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        strip_live_reload(pg, url)
        pg.goto(url, wait_until='load', timeout=120_000)
        pg.wait_for_function(
            "window.__fleet && window.__fleet.length > 2 && window.__rocks "
            "&& window.__rocks.length && window.__corals && window.__corals.length "
            "&& window.__shared && window.__composer", timeout=180_000)
        pg.wait_for_timeout(8000)          # textures + first frames settle
        pg.evaluate("window.setShotSize(%d, %d)" % (W, H))
        pg.wait_for_timeout(2000)
        src = pg.evaluate(
            "fetch('/tools/webgl/pilot/caustics_audit.js').then(r => r.text())")
        pg.evaluate(src)                   # installs + runs the audit IIFE
        res = None
        for _ in range(16):                # SwiftShader renders can outlast the
            res = pg.evaluate("window.__causticsAudit()")   # probe's own 30 s poll
            if not (isinstance(res, dict) and res.get('err')):
                break
        res['_pageerrors'] = errs
        if a.shot:
            pg.evaluate("window.pauseAll(true)")
            pg.wait_for_timeout(500)
            pg.evaluate("window.grab('%s')" % a.shot)
            pg.wait_for_timeout(2000)
            pg.evaluate("window.pauseAll(false)")
        b.close()
    with open(a.out, 'w') as f:
        json.dump(res, f, indent=1)
    print('wrote', a.out)
    print(json.dumps({k: res[k] for k in ('bands', 'fishD', 'mats') if k in res},
                     indent=1)[:1200])
    if res.get('solids'):
        print(json.dumps({k: {kk: v.get(kk) for kk in
                              ('windows', 'px', 'meanL', 'dPct', 'clip', 'fieldPct',
                               'retention')}
                          for k, v in res['solids'].items() if v}, indent=1))


if __name__ == '__main__':
    main()
