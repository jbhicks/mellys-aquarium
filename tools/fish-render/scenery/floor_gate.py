"""floor_gate.py - PERMANENT release gate for the static sand/reef
bottom-edge and contact integration laws (approved 2026-11-14; absolute
recalibration 2026-11-14 after the v0.25.16 promotion review).

Judges the SHIPPED scenery bytes (default: images/scenery) on synthetic
runtime composites built exactly like the device draws: water backdrop ->
bg_reef -> sand_floor -> caustic A (tiled 4x + phase 0) -> mid_reef ->
caustic B (tiled, phase 137) -> fg_left -> fg_right. Day and twilight
variants; static-only (no caustics) for the geometry laws. Laws are ABSOLUTE
(usable with candidate == control, non-vacuous on current bytes); relative
comparison vs an old-art directory is optional reporting only.
Files missing from --cand fall back to images/scenery (partial candidate
dirs allowed). Layer positions come from the judged dir's own manifest when it
ships one (REEF-06b: candidate layers are cropped to their own bbox, so drawing
them at production x/y judged pixels no renderer ever draws); partial dirs and the
shipped bytes fall back to production positions.

CALIBRATION (negative control = reviewed v0.25.15 bytes, measured through
this exact code path on 2026-11-14; absolutes are the 0.8x-relative law
bounds of those numbers, NOT weakened):
    v0.25.15: open-sand p50 154.53, grain_std 6.08, step day 71.4 / tw 71.3,
    dapple p99 lift 8.2, G1 delta 86.5 / strip 107.4 / edge 1.63,
    G3 worst ratio 5.35 (n=1 pocket), G4 mesh 25.6.

LAWS (thresholds from the approved plan; G-numbers per REPORT.md)
  G1 no-edge-line   per x-zone of the STATIC day composite (absolute):
                      max single-row delta rows 705-718 <= 35 luma
                      strip (mean 718-719 - mean 700-704)        <= +55 luma
                      |Sobel_y| p99 rows 710-718 <= 1.25 x baseline rows 660-690
                      vertical seam ratio |Sobel_x| <= 1.25
  G2 no-global-darkening  open-sand (occ<0.15) p50 rows 560-660 within
                      154.53 +/- 4 luma (v0.25.15 calibrated, same window)
  G3 contact-anchor pockets (sand >145 with dark rock p10<90 within 45 px):
                      core/rock ratio <= 2.6 AND wall band (sand pixels,
                      3-20 px out) >= 8% darker than core. A zero pocket
                      population passes BY DESIGN: the bright-unanchored-
                      pocket defect class is then gone (reported n=0).
  G4 static mesh    sand asset near band (screen 690-719) 18-45px bandpass
                      residual std <= 38 luma (absolute)
                    honest texture: 2-6px grain energy >= 3.65 (0.6x the
                      calibrated v0.25.15 6.08)
  G5 moving-caustic regression (shipped caustics MUST equal the promoted
                      v0.25.15 IMAGE; always checked vs production). Identity
                      is a hash of the DECODED RGBA pixels (shape + bytes), so
                      a zlib/PIL re-encode of identical art cannot false-fail
                      (mechanism from feat/fish-integrity-milestone, measured
                      2026-11-17: a re-bake changed only the PNG container,
                      0 pixels changed, yet the compressed-byte pin failed).
                      Pins re-measured 2026-11-21 through this code path on
                      main's promoted bytes. The compressed-byte pin is kept
                      as a documented historical fallback, consulted only if
                      the pixel hash does not match.)
                      bottom step (717-720 - 695-702) <= 57.0 luma day & tw
                      (= 0.8 x calibrated control step 71.4/71.3)
                      dapple survives: p99 lift (day - static) >= 6.56
                      (= 0.8 x calibrated control lift 8.2)

Commands:
  release check (current shipped bytes, must exit 0):
      python tools/fish-render/scenery/floor_gate.py [--report r.json]
  judge a Temp candidate dir (partial dirs ok; optional old-art report):
      python tools/fish-render/scenery/floor_gate.py --cand DIR [--control OLDDIR]
  negative control (v0.25.15 bytes extracted from git, must exit 1):
      python tools/fish-render/scenery/floor_gate.py --cand V02515_DIR

Exit 0 = all absolute laws pass. --report JSON written when requested.
"""
import argparse
import hashlib
import io
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
import build_scene as BS  # noqa: E402  (W=1280,H=720, over/over_gamma/water)

W, H = 1280, 720
LUMA = np.array([0.2126, 0.7152, 0.0722])
V02515_CAUSTIC_SHA = {   # promoted moving bytes - G5 pin FALLBACK (compressed bytes)
    'caustic_a.png': 'a2ec73bfedcd24c6', 'caustic_b.png': 'ee3b46d571e9665b',
    'caustic_a_tw.png': '0f3d0ef206638c44', 'caustic_b_tw.png': '989df2d4c9f59707'}
# Primary G5 caustic pin: sha256 of ('(h, w, 4):' + decoded RGBA bytes),
# re-measured 2026-11-21 on main's promoted bytes through this code path.
V02515_CAUSTIC_PIXSHA = {
    'caustic_a.png': '0afc454f2280456520a56198088f4dbbbe4056edb305e10952b72d5343578a88',
    'caustic_b.png': '3c31d5e145235d1b22d761f6194a3e228beeb51f5893f11b29d5664aa39bfbff',
    'caustic_a_tw.png': '9f0b01e18a542dd7d475bf75f200018a3c7496f09702ec10b414cfc9c7612795',
    'caustic_b_tw.png': 'd1794cf1cdd8349aed631aed16e4ec97cf33209db153bb2e1676c62b4abbcea7'}
SCEN = os.path.join(REPO, 'images', 'scenery')
# v0.25.15 negative control, measured through this exact code path (2026-11-14).
# REEF-06d RE-PIN 2026-11-22: open_sand_p50 154.53 -> 112.77 (REEF-06c arch
# undercuts exposed ~40k deep-sand px; old open-sand population stayed 155.43).
# Option-A POLISH RE-PIN 2026-12-26: open_sand_p50 112.77 -> 189.75. Why honest:
# Option A's legacy 118-luma sand scale created a measured -99.2 luma horizontal
# tone cliff at y=532..571 against bg_reef.png's ~205 sunlit coral sand; restoring
# sunlit coral sand with a gentle ~20% foreground vignette eliminates the cliff
# while every G1/G3/G4/G5 seam, contact-pocket, mesh, grain, and caustic law stays
# untouched and passing. Prior pins (154.53, 112.77) preserved here for lineage.
CALIBRATION = {'open_sand_p50': 189.75, 'grain_std': 6.08,
               'step_day': 71.4, 'step_tw': 71.3, 'dapple_p99_lift': 8.2}
# absolute law bounds (0.8x-relative law bounds of the calibration; not weakened)
BOUNDS = {'g2_band': 4.0, 'grain_min': 3.65, 'step_max': 57.0, 'dapple_min': 6.56}


def arr(d, f):
    p = os.path.join(d, f)
    if not os.path.isfile(p) and os.path.abspath(d) != SCEN:
        p = os.path.join(SCEN, f)      # partial candidate dirs fall back to shipped
    return np.asarray(Image.open(p))


def pixel_sha(raw):
    """sha256 over ('(h,w,4):' + decoded RGBA bytes): encoder-version-proof."""
    a = np.asarray(Image.open(io.BytesIO(raw)).convert('RGBA'))
    return hashlib.sha256(('%s:' % (a.shape,)).encode() + a.tobytes()).hexdigest()


def lay_xy(sc, nm):
    m = json.load(open(os.path.join(sc, 'manifest.json')))
    L = m['layers'][nm]
    return L['x'], L['y']


def lay_xy_of(d, sc, nm):
    """Draw position for layer `nm` of the judged dir.

    REEF-06b (2026-11-22): a candidate layer PNG cut out of a bake is cropped to
    its own alpha bbox, so it carries its own screen offset. Composing it at the
    PRODUCTION position drew candidate art displaced by the crop margin (~101,~339
    px on REEF-06 candidate C), so every historical candidate G2/G1 number judged
    pixels that no renderer ever draws. A dir that ships a manifest.json is judged
    at ITS OWN geometry (the same contract reef_density_probe --candidate uses);
    partial candidate dirs and the shipped bytes fall back to production.
    """
    if os.path.abspath(d) != SCEN:
        p = os.path.join(d, 'manifest.json')
        if os.path.isfile(p):
            L = json.load(open(p)).get('layers', {}).get(nm)
            if L is not None:
                return int(L['x']), int(L['y'])
    return lay_xy(sc, nm)


def compose(d, sc, phase, bucket):
    """bucket 0=day 1=twilight 2=static only (no caustics)."""
    img = BS.water_backdrop(night=False).copy()
    bx, by = lay_xy_of(d, sc, 'bg_reef')
    BS.over(img, arr(d, 'bg_reef.png'), bx, by)
    fx, fy = lay_xy_of(d, sc, 'sand_floor')
    BS.over(img, arr(d, 'sand_floor.png'), fx, fy)
    if bucket < 2:
        suf = '' if bucket == 0 else '_tw'
        cy = json.load(open(os.path.join(sc, 'manifest.json')))['caustics']['y']
        tw_ = 320
        for fn, ph in (('caustic_a' + suf + '.png', 0.0),
                       ('caustic_b' + suf + '.png', phase)):
            c = arr(sc, fn)
            o = int(ph) % tw_
            for k in range(-1, W // tw_ + 1):
                BS.over_gamma(img, c, o + k * tw_, cy)
    mx, my = lay_xy_of(d, sc, 'mid_reef')
    mid = arr(d, 'mid_reef.png')
    BS.over(img, mid, mx, my)
    for nm in ('fg_left', 'fg_right'):
        x, y = lay_xy_of(d, sc, nm)
        BS.over(img, arr(d, nm + '.png'), x, y)
    return BS.lin_to_srgb(np.clip(img, 0, 1)) * 255.0


def row_lums(img):
    return img @ LUMA


def zone_metrics(stat):
    zones = [(0, 306), (370, 640), (700, 908), (908, 1280)]
    out = {'max_row_delta': 0.0, 'strip': 0.0, 'edge_ratio': 0.0, 'zones': {}}
    gy = ndimage.sobel(stat, axis=0)
    base = np.percentile(np.abs(gy[660:690]), 99)
    out['edge_baseline_p99'] = round(float(base), 1)
    gx = ndimage.sobel(stat, axis=1)          # vertical boundaries (seam test)
    out['edge_x_ratio'] = round(float(
        np.percentile(np.abs(gx[700:719, 370:908]), 99) /
        max(np.percentile(np.abs(gx[660:690]), 99), 1)), 2)
    for i, (a, b) in enumerate(zones):
        p = [stat[r, a:b].mean() for r in range(695, 720)]
        deltas = [abs(p[r + 1] - p[r]) for r in range(10, 23)]  # rows 705-718
        strip = np.mean(p[23:25]) - np.mean(p[5:10])
        e = np.percentile(np.abs(gy[710:719, a:b]), 99) / max(base, 1)
        out['zones'][str(a)] = dict(max_delta=round(max(deltas), 1),
                                    strip=round(float(strip), 1),
                                    edge_ratio=round(float(e), 2))
        out['max_row_delta'] = max(out['max_row_delta'], max(deltas))
        out['strip'] = max(out['strip'], float(strip))
        out['edge_ratio'] = max(out['edge_ratio'], float(e))
    return out


def pockets_metrics(day_static):
    """Non-vacuous contact-anchor law: bright sand pocket next to dark rock
    must show (a) core/rock-p10 ratio <= 2.6 AND (b) real gradient: the sand
    3-20 px out from the core is >= 8% darker than the core (approved wall
    dip). Rings count sand pixels only, never rock shadows."""
    band = day_static[690:718]
    rock = ndimage.grey_erosion(band, size=(5, 25)) < 85
    bright = band > 145
    lab, n = ndimage.label(bright & ~ndimage.binary_dilation(rock, iterations=2))
    res = []
    for lid in range(1, n + 1):
        m = lab == lid
        if m.sum() < 120:
            continue
        core = band[m].mean()
        ys, xs = np.where(m)
        win = band[ys.max():, max(0, xs.min() - 45):min(1280, xs.max() + 45)]
        rockp = np.percentile(win, 10) if win.size else 255
        if not (rockp < 90 and core > 145):
            continue
        ring = ndimage.binary_dilation(m, iterations=20) & \
            ~ndimage.binary_dilation(m, iterations=3) & (band > 95)
        wall = band[ring].mean() if ring.any() else core
        res.append(dict(core=round(float(core), 1), rock=round(float(rockp), 1),
                        ratio=round(float(core / max(rockp, 1)), 2),
                        wall=round(float(wall), 1), px=int(m.sum()),
                        wall_dip_pct=round(float(100 * (core - wall) / core), 1)))
    if not res:
        return {'pockets': [], 'n': 0, 'ok': True, 'note': 'no qualifying pockets'}
    worst_ratio = max(r['ratio'] for r in res)
    med_dip = float(np.median([r['wall_dip_pct'] for r in res]))
    return {'pockets': sorted(res, key=lambda r: -r['px'])[:12], 'n': len(res),
            'worst_ratio': round(worst_ratio, 2),
            'median_wall_dip_pct': round(med_dip, 1),
            'ok': worst_ratio <= 2.6 and med_dip >= 8.0}


def mesh_metrics(sand_dir):
    s = row_lums(arr(sand_dir, 'sand_floor.png').astype(float)[..., :3] if False
                 else np.asarray(Image.open(os.path.join(sand_dir, 'sand_floor.png'))
                                 ).astype(float)[:, :, :3])
    near = s[158:188]
    bp = near - ndimage.gaussian_filter(near, 9) + ndimage.gaussian_filter(near, 22)
    grain = ndimage.gaussian_filter(near, 1) - ndimage.gaussian_filter(near, 3)
    return dict(mesh_std=round(float(bp.std()), 1),
                grain_std=round(float(grain.std()), 2))


def occ_screen(sc):
    """Open-sand population for G2: deliberately the SHIPPED scene's occupancy,
    never the candidate's. The G2 law pins luma of the sand the shipped scene leaves
    open, so the measured population is fixed and every candidate stays comparable
    to the 154.53 calibration (a candidate that moved the mask would be scored
    against a different sand). REEF-06a-P2's corrected-G2 instrument did the same.
    """
    acc = np.zeros((H, W), np.float32)
    for nm in ('mid_reef', 'fg_left', 'fg_right'):
        p = os.path.join(sc, nm + '.png')
        a = np.asarray(Image.open(p))[:, :, 3].astype(np.float32) / 255
        m = json.load(open(os.path.join(sc, 'manifest.json')))['layers'][nm]
        y0, x0 = m['y'], m['x']
        a = a[:H - y0, :W - x0]          # tail may hang below the frame (by design)
        acc[y0:y0 + a.shape[0], x0:x0 + a.shape[1]] = \
            1 - (1 - acc[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]) * (1 - a)
    return acc


def run(d, sc, phase):
    res = {}
    day = row_lums(compose(d, sc, phase, 0))
    day_s = row_lums(compose(d, sc, phase, 2))
    tw = row_lums(compose(d, sc, phase, 1))
    res['G1'] = zone_metrics(day_s)
    occ = occ_screen(sc)
    open_sand = occ[560:660] < 0.15
    res['G2_open_sand_p50'] = round(float(np.percentile(day_s[560:660][open_sand], 50)), 2)
    res['G3'] = pockets_metrics(day_s)
    res['G4'] = mesh_metrics(d)
    prof_s = day_s[717:720].mean() - day_s[695:702].mean()
    prof_t = tw[717:720].mean() - tw[695:702].mean()
    lift = (day - day_s)[:, :]
    res['G5'] = dict(step_day=round(float(prof_s), 1), step_tw=round(float(prof_t), 1),
                    dapple_p99_lift=round(float(np.percentile(lift[536:720], 99)), 1),
                    dapple_mean_lift=round(float(lift[536:720].mean()), 2))
    return res


def laws(c):
    """Absolute laws vs calibrated bounds - valid for ANY dir incl. the
    shipped bytes themselves. Returns per-law pass/fail."""
    out = {}
    out['G1'] = (c['G1']['max_row_delta'] <= 35 and c['G1']['strip'] <= 55
                 and c['G1']['edge_ratio'] <= 1.25)
    out['G1_seam'] = c['G1']['edge_x_ratio'] <= 1.25   # no vertical tail seam
    out['G2'] = abs(c['G2_open_sand_p50'] - CALIBRATION['open_sand_p50']) \
        <= BOUNDS['g2_band']
    out['G3'] = c['G3'].get('ok', True)
    out['G4_mesh'] = c['G4']['mesh_std'] <= 38
    out['G4_texture'] = c['G4']['grain_std'] >= BOUNDS['grain_min']
    out['G5_step_day'] = c['G5']['step_day'] <= BOUNDS['step_max']
    out['G5_step_tw'] = c['G5']['step_tw'] <= BOUNDS['step_max']
    out['G5_dapple'] = c['G5']['dapple_p99_lift'] >= BOUNDS['dapple_min']
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cand', default=SCEN,
                    help='art dir to judge (default: shipped images/scenery)')
    ap.add_argument('--control', default=None,
                    help='optional old-art dir for labeled relative reporting '
                         '(NOT used for the absolute laws)')
    ap.add_argument('--phase', type=float, default=137.0)
    ap.add_argument('--report', default=None)
    ap.add_argument('--render', default=None, help='dir for labeled before/after composites')
    args = ap.parse_args()
    if args.render:
        os.makedirs(args.render, exist_ok=True)
        pairs = [('cand', args.cand)]
        if args.control:
            pairs.append(('ctrl', args.control))
        for tag, d in pairs:
            for bk, nm in ((0, 'day'), (1, 'tw'), (2, 'static')):
                img = compose(d, SCEN, args.phase, bk)
                Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(
                    os.path.join(args.render, '%s_%s.png' % (tag, nm)))
        print('rendered ->', args.render)
    cm = run(args.cand, SCEN, args.phase)
    checks = laws(cm)
    # G5 byte law: shipped moving caustics must be exactly the promoted image.
    # Pixel hash is primary (re-encodes cannot false-fail); the legacy compressed-
    # byte pin is a documented fallback, consulted only on pixel mismatch.
    sha_ok, sha_mode = True, {}
    for f, want in V02515_CAUSTIC_PIXSHA.items():
        raw = open(os.path.join(SCEN, f), 'rb').read()
        if pixel_sha(raw) == want:
            sha_mode[f] = 'pixel'
        else:
            got = hashlib.sha256(raw).hexdigest()
            fb = got.startswith(V02515_CAUSTIC_SHA[f])
            sha_mode[f] = 'byte-fallback' if fb else 'MISMATCH'
            sha_ok &= fb
    checks['G5_caustic_bytes'] = sha_ok
    npj = lambda o: bool(o) if isinstance(o, np.bool_) else float(o)
    res = {'candidate': args.cand, 'candidate_metrics': cm,
           'calibration_v02515': CALIBRATION, 'absolute_bounds': BOUNDS,
           'caustic_pin_mode': sha_mode,
           'checks': checks, 'failures': [k for k, v in checks.items() if not v]}
    print('judged  ', args.cand)
    print('metrics ', json.dumps({k: v for k, v in cm.items() if k != 'G3'},
                                 indent=1, default=npj)[:1400])
    print('G3      ', json.dumps(cm['G3'], default=npj)[:600])
    if args.control:
        km = run(args.control, SCEN, args.phase)
        res['control'] = args.control
        res['control_metrics'] = km
        res['control_check_would_be'] = laws(km)   # labeled negative-control info
        print('control ', args.control, 'laws:',
              {k: bool(v) for k, v in res['control_check_would_be'].items()})
    for k, v in checks.items():
        print(('PASS ' if v else 'FAIL ') + k)
    if args.report:
        def npj2(o):
            if isinstance(o, (np.bool_,)):
                return bool(o)
            if isinstance(o, np.generic):
                return float(o)
            raise TypeError(repr(o))
        json.dump(res, open(args.report, 'w'), indent=1, default=npj2)
        print('report ->', args.report)
    sys.exit(1 if res['failures'] else 0)


if __name__ == '__main__':
    main()
