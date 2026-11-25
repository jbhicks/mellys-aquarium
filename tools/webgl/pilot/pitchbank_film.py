# pitchbank_film.py — FISH-MOVE-02 pitch/bank PARTIAL-POSE candidate film (S1: studio lane only).
# Films the witness-rung posture set for ONE pilot species (yellow_tang) with the filmPosture
# rig (additive in turn_film_driver.js). Negatives -> /tmp/opencode/pbmove/. Measured gates:
# all POSTs 200, zero edge px, fill within +-20% of level cell, PCA tilt >= 70% of rung magnitude
# (corrected rung-relative bar, see DECISION-LOG addendum), climb nose-above-tail checked on sheet.
# usage: python3 pitchbank_film.py [bake_id]
import glob, os, shutil, sys, time, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
from fleet_film_run import fishcore_amp, STEM  # canonical amp law + id->stem map

OUT = '/tmp/opencode/pbmove'
BID = sys.argv[1] if len(sys.argv) > 1 else 'yellow'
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
# bank PASS = dorsal/ventral edge shifts SYMMETRICALLY about the yaw-only ref:
# mean(|top(ref) - top(bank±)|) >= 15 px per pair (roll toward/away from camera reads)
# FISH-MOVE-02a: these floors were fit to the rejected loft. On scan geometry the
# 15 px gap false-fails a symmetric disc (yellow 9/8 px) and the bbox-fill bar
# false-fails a pure rotation. Replacement law is posture_bars.py. Do not
# silence a miss here until that law is the adopted floor.

with __import__('playwright.sync_api', fromlist=['sync_playwright']).sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', headless=True,
                           args=['--no-sandbox', '--disable-dev-shm-usage', '--use-gl=angle',
                                 '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    pg = b.new_page(viewport={'width': 1600, 'height': 900})
    pg.set_default_timeout(240000)
    errs = []
    pg.on('console', lambda m: errs.append(m.text[:90]) if 'Shader Error' in m.text else None)
    pg.on('pageerror', lambda e: errs.append(str(e)[:160]))
    pg.goto('http://127.0.0.1:8091/tools/webgl/?bake=%s&frames=1&v=pb-1120' % BID,
            wait_until='load', timeout=120000)
    t0 = time.time()
    while time.time() - t0 < 240:
        if pg.evaluate('() => !!(window.__dbg && window.__dbg.fish && window.pauseAll)'):
            break
        time.sleep(2)
    else:
        raise SystemExit('fish page never booted')
    src = open(os.path.join(HERE, 'turn_film_driver.js'), encoding='utf8').read()
    amp = fishcore_amp(STEM[BID])
    res = pg.evaluate('(async () => { %s ; return await window.__filmPosture(%s, %s, %s, "B-posture-%s"); })()'
                      % (src, json.dumps(BID), amp, json.dumps(POSES), BID))
    pg.close()
    b.close()
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT, exist_ok=True)
with open(OUT + '.json', 'w') as f:
    json.dump(res, f)
for f in glob.glob(os.path.join(ROOT, 'tools/webgl/shots/B-posture-%s-f*.png' % BID)):
    shutil.move(f, os.path.join(OUT, os.path.basename(f)))
negs = sorted(glob.glob(os.path.join(OUT, 'B-posture-%s-f*.png' % BID)))
print('amp', amp, 'negatives', len(negs), 'shader/page errors', errs[:2])
print(json.dumps(res['poses'], indent=None))
ok = True
lev = res['poses'][0]
by = {p['name']: p for p in res['poses']}
for p in res['poses']:
    st_ok = p['status'] == 200
    edge_ok = p['edge'] == 0
    fill_ok = abs(p['fill'] - lev['fill']) / lev['fill'] <= 0.20
    p['g'] = [st_ok, edge_ok, fill_ok]
    ok = ok and st_ok and edge_ok and fill_ok
for nm, refn, rung in [('climb', 'level', 12), ('dive', 'level', 12),
                        ('steep_climb', 'level', 22), ('steep_dive', 'level', 22)]:
    dev = abs(by[nm]['tiltDeg'] - by[refn]['tiltDeg'])
    tilt_ok = dev >= 0.7 * rung
    by[nm]['g'].append(tilt_ok)
    ok = ok and tilt_ok
    print('%-12s tilt dev %.1f vs rung %d (bar %.0f%%) -> %s' % (nm, dev, rung, 70, tilt_ok))
for pair, refn, rung in [ (('bank_a', 'bank_b'), 'ref_yaw20', 16),
                          (('hardbank_a', 'hardbank_b'), 'ref_yaw30', 31)]:
    ref = by[refn]
    foreshort = [ref['h'] - by[q]['h'] for q in pair]
    top_pair_gap = abs(by[pair[0]]['bbox'][1] - by[pair[1]]['bbox'][1])
    bank_ok = min(foreshort) >= 8 and top_pair_gap >= 15   # roll foreshortens BOTH ways; the sides read differently
    for q in pair:
        by[q]['g'].append(bank_ok)
    ok = ok and bank_ok
    print('%s: depth foreshortening %s px (bar >=8 each), dorsal pair gap %d px (bar >=15) -> %s'
          % (refn, foreshort, top_pair_gap, bank_ok))
print('GATES', 'PASS' if ok and len(negs) == len(POSES) else 'SEE ABOVE',
      '| anchor drift', max(abs(q['pivot'][0] - lev['pivot'][0]) + abs(q['pivot'][1] - lev['pivot'][1]) for q in res['poses']))
