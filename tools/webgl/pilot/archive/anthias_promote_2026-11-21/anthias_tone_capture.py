# FISH-ART-06 anthias certified-tone A/B: same rig, same live law, texture swapped
# via route interception (production bytes never touched).
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

REPO = '/home/josh/mellys-aquarium'
URL = 'http://127.0.0.1:8091/tools/webgl/'
JS = open(os.path.join(REPO, 'tools/webgl/pilot/capture_fish.js')).read()
cand_bytes = open('/tmp/opencode/anthias_zoned_cand.glb', 'rb').read()

tag, swap = ('curctl', False) if sys.argv[1] == 'ctl' else ('retone', True)
shot = os.path.join(REPO, 'tools/webgl/shots', 'J-fish-anthias-%s.png' % tag)

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium')
    pg = b.new_page(viewport={'width': 1280, 'height': 800})
    pg.set_default_timeout(240000)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    if swap:
        pg.route('**/anthias.glb*',
                 lambda r: r.fulfill(status=200, body=cand_bytes,
                                     content_type='model/gltf-binary'))
    for attempt in range(8):
        pg.goto(URL + '?tag=%s-%d' % (tag, attempt), wait_until='load', timeout=60000)
        for _ in range(60):
            n = pg.evaluate('() => (window.__fleet||[]).length')
            if n and n > 3:
                break
            time.sleep(0.5)
        if not pg.evaluate('() => (window.__fleet||[]).some(f => f.spec && f.spec.id === "anthias")'):
            continue
        pg.evaluate('() => window.__stage7Live = "%s"' % tag)
        print(tag, 'attempt', attempt, 'capture ->',
              pg.evaluate('() => eval(%s)' % json.dumps(JS)))
        for _ in range(30):
            if os.path.exists(shot):
                break
            time.sleep(1)
        if os.path.exists(shot):
            break
    print('shot present:', os.path.exists(shot), '| pageerrors:', errs[:2])
    b.close()
