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
# usage: python3 pitchbank_film.py [bake_id]
import glob, os, shutil, sys, time, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import posture_bars as PB  # canonical law: area_grade / bank_grade / PAIRS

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


def main():
    from fleet_film_run import fishcore_amp, STEM  # canonical amp law + id->stem map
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
    roll_map = None
    probe_path = os.path.join('/tmp/opencode/row8-film', 'probe3d-%s-NEW.json' % BID)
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
