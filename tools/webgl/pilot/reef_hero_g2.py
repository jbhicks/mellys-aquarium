"""REEF-06a-P2 corrected-placement composite + G2 measurement. MEASURE ONLY.

floor_gate.compose always draws the candidate mid_reef at the PRODUCTION layer
position (lay_xy(sc,...)), which is wrong for any candidate PNG cropped to its
own bbox (all of them). This runs the identical G2 law (open-sand = production
mid/fg occupancy < 0.15, rows 560-660, p50 of the STATIC day composite luma)
against composites that draw the candidate mid at its TRUE crop offset (from the
candidate manifest written by pilot/reef_hero_split.py). Also saves the day
composite used for the hero frames. Copies floor_gate's constants, not its code.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'tools', 'fish-render', 'scenery'))
import build_scene as BS                       # noqa: E402

W, H = 1280, 720
LUMA = np.array([0.2126, 0.7152, 0.0722])
SCEN = os.path.join(REPO, 'images', 'scenery')
CALIB = 154.53
BAND = 4.0


def compose(d, night=False):
    """Static day composite, candidate mid at its candidate-manifest offset."""
    cman = json.load(open(os.path.join(d, 'manifest.json')))
    pman = json.load(open(os.path.join(SCEN, 'manifest.json')))
    img = BS.water_backdrop(night=night).copy()
    for nm in ('bg_reef', 'sand_floor'):
        L = pman['layers'][nm]
        a = np.asarray(Image.open(os.path.join(d, nm + '.png')))
        BS.over(img, a, L['x'], L['y'])
    L = cman['layers']['mid_reef']
    a = np.asarray(Image.open(os.path.join(d, 'mid_reef.png')))
    BS.over(img, a, int(L['x']), int(L['y']))
    for nm in ('fg_left', 'fg_right'):
        L = pman['layers'][nm]
        BS.over(img, np.asarray(Image.open(os.path.join(SCEN, nm + '.png'))), L['x'], L['y'])
    return BS.lin_to_srgb(np.clip(img, 0, 1)) * 255.0


def occ_screen():
    acc = np.zeros((H, W), np.float32)
    pman = json.load(open(os.path.join(SCEN, 'manifest.json')))
    for nm in ('mid_reef', 'fg_left', 'fg_right'):
        a = np.asarray(Image.open(os.path.join(SCEN, nm + '.png')))[:, :, 3].astype(np.float32) / 255
        m = pman['layers'][nm]
        y0, x0 = m['y'], m['x']
        a = a[:H - y0, :W - x0]
        acc[y0:y0 + a.shape[0], x0:x0 + a.shape[1]] = \
            1 - (1 - acc[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]) * (1 - a)
    return acc


def g2(day_static_lum, open_sand):
    return round(float(np.percentile(day_static_lum[560:660][open_sand], 50)), 2)


if __name__ == '__main__':
    occ = occ_screen()
    open_sand = occ[560:660] < 0.15
    out = {}
    for d in sys.argv[1:]:
        img = compose(os.path.abspath(d))
        lum = img @ LUMA
        v = g2(lum, open_sand)
        out[os.path.basename(d.rstrip('/'))] = dict(
            G2_open_sand_p50=v, passes_law=abs(v - CALIB) <= BAND,
            delta_vs_calibration=round(v - CALIB, 2))
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(
            os.path.join(d, 'composite_day_true.png'))
    print(json.dumps(out, indent=1))
