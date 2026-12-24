#!/usr/bin/env python3
"""REEF-06e L2b — drive the CC0 boulder-family caustic-field probe
(pilot/reef06e_boulder_field.{html,js}) and save the JSON + a frame.

usage: python3 tools/webgl/pilot/reef06e_boulder_run.py OUT.json [--shot PNG_PATH]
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
    url = a.page + '/tools/webgl/pilot/reef06e_boulder_field.html'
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
        pg.wait_for_function("window.__boulderReady === true "
                             "|| document.getElementById('status').textContent"
                             ".startsWith('ERROR')", timeout=240_000)
        st = pg.evaluate("document.getElementById('status').textContent")
        if st.startswith('ERROR'):
            print('page error:', st, errs)
            return 1
        res = pg.evaluate("window.__boulderProbe()")
        res['_pageerrors'] = errs
        if a.shot:
            pg.wait_for_timeout(500)
            pg.screenshot(path=a.shot, timeout=120_000)
        b.close()
    with open(a.out, 'w') as f:
        json.dump(res, f, indent=1)
    print('wrote', a.out)
    print(json.dumps(res.get('families', {}), indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
