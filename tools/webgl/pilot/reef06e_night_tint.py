#!/usr/bin/env python3
"""REEF-06e L4 — night-tint parity of the boulder family vs its neighbours.

The device dims every scenery layer per light bucket by a MODULATE multiply
(source/environment.brs):
    n = sceneNightAmount(bucket) = [0.0, 0.5, 1.0]         (day/twilight/night)
    c_i = round(255 * (1 + (t_i*vio_i - 1) * n)), vio = nightCast = [1.15,.94,1.06]
    night pixel = (stored * c) >> 8-domain multiply (modulate on stored 8-bit)
with t = manifest night_tint[layer]. The whole promoted mid band (rocks + new
CC0 boulders + hero) shares ONE vector, so parity is a question of ALBEDO
RESPONSE: a warm body under a blue-dominant multiply desaturates differently
from a cool neighbour = the sticker at night.

Law (measure-first, deployed bytes): per ID-pass body, mean stored RGB in the
STATIC DAY composite (the judged pixels, floor_gate.compose bucket 2) -> push
each body's day-composited colour through the same modulate at bucket 1 and 2
-> compare per-body (a) channel response r=b_lum/tinted_lum, (b) hue shift deg,
(c) saturation ratio against the neighbour population (the rock-family median
+ p90 band; hero boulder vs b01/b06/r07 + rock_09 pillars).

Writes JSON + the NIGHT (bucket 2) device-scale composite for the hub.
usage: tools/fish-render/.venv/bin/python tools/webgl/pilot/reef06e_night_tint.py
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCEN = os.path.join(REPO, 'images', 'scenery')
sys.path.insert(0, os.path.join(REPO, 'tools', 'fish-render', 'scenery'))
import floor_gate as FG                       # noqa: E402
import composed_reef as CR                    # noqa: E402
import build_scene as BS                      # noqa: E402

W, H = 1280, 720
LUMA = np.array([0.2126, 0.7152, 0.0722])
VIO = np.array([1.15, 0.94, 1.06])           # nightCast()
AMOUNT = [0.0, 0.5, 1.0]                     # sceneNightAmount()
CAND = '/tmp/opencode/reef06c/v2'


def tint_color(t, bucket):
    n = AMOUNT[bucket]
    v = (1.0 + (np.array(t) * VIO - 1.0) * n) * 255.0
    return np.clip(np.round(v), 0, 255)


def modulate(arr8, c):
    """Device modulate: stored 8-bit per-channel multiply by c/255 (roRegion
    DrawObject colour; ScreenPlay multiplies stored values, not linear)."""
    return np.floor(arr8 * (c / 255.0) + 0.5).astype(np.uint8)


def night_composite(d, pman, bucket):
    """Device-order night composite: water(night) -> tinted layers, no caustics
    (bucket 2 removes them, per initCaustics law)."""
    man = json.load(open(os.path.join(d, 'manifest.json')))
    img = BS.water_backdrop(night=True).copy()
    order = [('bg_reef', 'bg_reef'), ('sand_floor', 'sand_floor'),
             ('mid_reef', 'mid_reef'), ('fg_left', 'fg_left'), ('fg_right', 'fg_right')]
    for nm, tintkey in order:
        arr = FG.arr(d, nm + '.png')
        c = tint_color(pman['night_tint'][tintkey], bucket)
        out = arr.copy()
        out[:, :, :3] = modulate(arr[:, :, :3], c)
        x, y = man['layers'][nm]['x'], man['layers'][nm]['y']
        BS.over(img, out, x, y)
    return BS.lin_to_srgb(np.clip(img, 0, 1)) * 255.0


def hsv(rgb):
    import colorsys
    r, g, b = [v / 255.0 for v in rgb]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return h * 360.0, s, v


def main():
    pman = json.load(open(os.path.join(SCEN, 'manifest.json')))
    comp_day = FG.compose(CAND, SCEN, 137.0, 2)          # judged static day
    day = np.clip(comp_day, 0, 255).astype(np.uint8)

    idp = CR.decode_id(np.asarray(Image.open(os.path.join(CAND, 'reef_id.png')))
                       .astype(np.uint8))
    rep = json.load(open(os.path.join(CAND, 'hero_report.json')))
    names = {int(o['id']): o['name'] for o in rep['objects']}
    man = json.load(open(os.path.join(CAND, 'manifest.json')))
    L = man['layers']['mid_reef']
    midA = np.zeros((H, W), bool)
    a = np.asarray(Image.open(os.path.join(CAND, 'mid_reef.png')))[:, :, 3] > 10
    y0, x0 = int(L['y']), int(L['x'])
    midA[y0:y0 + a.shape[0], x0:x0 + a.shape[1]] = a[:H - y0, :W - x0]
    fgA = np.zeros((H, W), bool)
    for nm in ('fg_left', 'fg_right'):
        e = pman['layers'][nm]
        arr = np.asarray(Image.open(os.path.join(SCEN, nm + '.png')))[:, :, 3] > 10
        fgA[e['y']:e['y'] + arr.shape[0], e['x']:e['x'] + arr.shape[1]] = arr

    c1 = tint_color(pman['night_tint']['mid_reef'], 1)
    c2 = tint_color(pman['night_tint']['mid_reef'], 2)
    out = {'tint_mid': pman['night_tint']['mid_reef'], 'vio': VIO.tolist(),
           'mod_tw': c1.tolist(), 'mod_night': c2.tolist(), 'bodies': {}}
    fams = {}
    agg = {}
    for oid, nm in sorted(names.items()):
        if not nm.startswith('mid_'):
            continue
        agg[nm] = agg.get(nm, np.zeros((H, W), bool)) | (idp == oid)
    for nm in sorted(agg):
        m = agg[nm] & midA & ~fgA
        if m.sum() < 200:
            continue
        px = day[m][:, :3].astype(float)
        med = np.median(px, 0)
        fam = 'rock' if nm.startswith(('mid_rock', 'mid_boulder')) else 'coral'
        rows = {}
        for bkt, c in ((1, c1), (2, c2)):
            t = np.floor(med * (c / 255.0) + 0.5)
            h0, s0, v0 = hsv(med)
            h1, s1, v1 = hsv(t)
            dh = (h1 - h0 + 540) % 360 - 180
            rows['b%d' % bkt] = dict(
                lum=round(float(t @ LUMA), 1),
                lum_ratio=round(float((t @ LUMA) / max(med @ LUMA, 1e-6)), 3),
                hue=round(h1, 1), d_hue=round(float(dh), 1),
                sat=round(float(s1), 3), sat_ratio=round(float(s1 / max(s0, 1e-6)), 3))
        out['bodies'][nm] = dict(day_lum=round(float(med @ LUMA), 1),
                                 day_hue=round(hsv(med)[0], 1),
                                 day_sat=round(float(hsv(med)[1]), 3),
                                 px=int(m.sum()), night=rows)
        fams.setdefault(fam, []).append((nm, rows))

    # family bands (neighbour population; hero excluded from its own baseline)
    def band(rs, key):
        v = np.array([r[key] for r in rs])
        return dict(med=round(float(np.median(v)), 2),
                    p10=round(float(np.percentile(v, 10)), 2),
                    p90=round(float(np.percentile(v, 90)), 2), n=len(v))
    rocks = [r['b2'] for nm, r in fams.get('rock', []) if nm != 'mid_boulder04']
    report = {'night_laws': {k: band(rocks, k)
                             for k in ('lum_ratio', 'd_hue', 'sat_ratio')},
              'hero_vs_rock_band': {}}
    hero = next((r['b2'] for nm, r in fams.get('rock', []) if nm == 'mid_boulder04'), None)
    if hero:
        for k in ('lum_ratio', 'd_hue', 'sat_ratio'):
            b = report['night_laws'][k]
            report['hero_vs_rock_band'][k] = dict(
                hero=round(float(hero[k]), 3), band_med=b['med'],
                in_band=b['p10'] <= float(hero[k]) <= b['p90'],
                p10=b['p10'], p90=b['p90'])
    out['parity'] = report
    print(json.dumps(out, indent=1))
    json.dump(out, open('/tmp/opencode/reef06e/night_tint_parity.json', 'w'), indent=1)

    night = night_composite(CAND, pman, 2)
    Image.fromarray(np.clip(night, 0, 255).astype(np.uint8)).save(
        '/tmp/opencode/reef06e/night_raw.png')
    Image.fromarray(np.clip(night_composite(CAND, pman, 1), 0, 255).astype(np.uint8)).save(
        '/tmp/opencode/reef06e/twilight_raw.png')
    print('wrote /tmp/opencode/reef06e/night_raw.png + twilight_raw.png')


if __name__ == '__main__':
    main()
