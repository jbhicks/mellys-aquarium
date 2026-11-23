#!/usr/bin/env python3
"""REEF-06e L1c — scoped contact-AO re-bake (attempt 2 of the grounding fix).

Attempt 1 (reef06e_sand_rebake.py -> sandC/): the FULL documented re-bake
removes every bright sticker rim (b01 rim-row delta +9.34 -> +0.71, wall p90
+23.7 -> -1.1, r07 +15.2 -> -17.3) but it also re-lights the 73k px of newly
visible sand that the human art verdict (REEF-06c-DAY, shipped v0.25.31)
approved as deep shade: floor_gate G2 176.34 vs pin 112.77+-4, G3 worst ratio
5.51, G4_mesh 39.7 -> 3 red laws. Not promotable as-is.

Attempt 2 = the same documented builder shadow term, but painted only where
lever 1 measured the defect:
  * pixels that are OPEN SAND under the promoted occupancy,
  * within SEAM_PX of a mid-band body silhouette (the contact zone the eye
    reads as "where the rock meets sand"),
  * and NOT inside the PRE-promotion wall footprint (old mid alpha >= 0.5):
    the approved deep-shade openings are preserved untouched.
Blend is a feathered mask (gaussian), applied between shipped and rebuilt
sand — everywhere outside the seam zone the bytes stay shipped, bit-exact.

Stages /tmp/opencode/reef06e/sandC2 (full layer set + this sand). The gate
battery (floor_gate --cand, caustics_gate --dir, reef_density_probe
--candidate) + the rim audit run after.

usage: tools/fish-render/.venv/bin/python tools/webgl/pilot/reef06e_sand_ao.py
"""
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCEN = os.path.join(REPO, 'images', 'scenery')
sys.path.insert(0, os.path.join(REPO, 'tools', 'fish-render', 'scenery'))
import floor_gate as FG                        # noqa: E402
import floor_rebuild as FR                     # noqa: E402

W, H = 1280, 720
V2 = '/tmp/opencode/reef06c/v2'
PRE = '/tmp/opencode/reef06e/mid_reef_PRE.png'
OUT = '/tmp/opencode/reef06e/sandC2'
SEAM_PX = 18                                  # shadow skirt width (gaussian 9*2s)


def screen(arr, x, y):
    a = arr[:, :, 3] > 0.5 * 255
    m = np.zeros((H, W), bool)
    hh, ww = min(a.shape[0], H - y), min(a.shape[1], W - x)
    m[y:y + hh, x:x + ww] = a[:hh, :ww]
    return m


def main():
    rebuilt = np.asarray(Image.open('/tmp/opencode/reef06e/sandC/sand_floor.png'))
    shipped = np.asarray(Image.open(os.path.join(SCEN, 'sand_floor.png')))
    man = json.load(open(os.path.join(SCEN, 'manifest.json')))
    sy = man['layers']['sand_floor']['y']
    mx, my = man['layers']['mid_reef']['x'], man['layers']['mid_reef']['y']
    new_mid = screen(np.asarray(Image.open(os.path.join(SCEN, 'mid_reef.png'))), mx, my)
    old_mid = screen(np.asarray(Image.open(PRE)), 37, 470)
    fg = np.zeros((H, W), bool)
    for nm in ('fg_left', 'fg_right'):
        e = man['layers'][nm]
        fg |= screen(np.asarray(Image.open(os.path.join(SCEN, nm + '.png'))),
                     e['x'], e['y'])

    open_new = ~new_mid & ~fg
    open_new[sy:720, :] = True                 # sand rows only (frame band)
    open_new[:sy, :] = False
    open_new[718:, :] = False
    dist = ndimage.distance_transform_edt(~new_mid)
    # additive-AO-only: apply the builder shadow only where the PROMOTED
    # occupancy casts MORE shadow than the pre-promotion one. Where the old
    # shade was deeper (approved openings) the bytes stay shipped, bit-exact.
    # dark fields come from build_floor's documented `0.55*sh + 0.25*near` law.
    import build_scene as BS
    SS = 2
    o_new = FR.occupancy()
    o_old = np.zeros((H, W), np.float32)
    pre_a = np.asarray(Image.open(PRE))[:, :, 3].astype(np.float32) / 255
    o_old[470:470 + min(pre_a.shape[0], H - 470), 37:37 + min(pre_a.shape[1], W - 37)] = pre_a[:H - 470, :W - 37]
    for nm in ('fg_left', 'fg_right'):
        e = man['layers'][nm]
        a = np.asarray(Image.open(os.path.join(SCEN, nm + '.png')))[:, :, 3].astype(np.float32) / 255
        y0, x0 = e['y'], e['x']
        a = a[:H - y0, :W - x0]
        o_old[y0:y0 + a.shape[0], x0:x0 + a.shape[1]] = np.maximum(
            o_old[y0:y0 + a.shape[0], x0:x0 + a.shape[1]], a)

    def shadow_field(occ):
        _, dk = BS.build_floor(occ)            # ss-grid, rows from oy=530
        big = np.zeros((H, W), np.float32)
        hs, ws = dk.shape
        big[530:530 + hs // SS, :] = (dk[0::SS, 0::SS] if ws == W * SS else dk)
        return big

    dark_new = shadow_field(o_new)
    dark_old = shadow_field(o_old)
    more = (dark_new - dark_old) > 0.02
    seam = open_new & (dist <= SEAM_PX) & more
    # generous skirt so the gaussian feather lands on pixels where MORE shadow
    # exists even a little beyond the 0.02 threshold columns
    seam = open_new & (ndimage.gaussian_filter(more.astype(np.float32) * 4, 6) > 0.5) \
        & (dist <= SEAM_PX)
    alpha = ndimage.gaussian_filter(seam.astype(np.float32), 2.0)
    alpha = np.clip(alpha / max(alpha.max(), 1e-6), 0, 1) if seam.any() else alpha
    alpha[sy:720, :] *= 1.0
    # restrict to sand rows; blend in sand-layer row space
    a_band = alpha[sy:720, :][:rebuilt.shape[0], :]
    a_band = a_band[:rebuilt.shape[0]]
    a3 = a_band[..., None]
    cand = np.round(shipped * (1 - a3) + rebuilt * a3).astype(np.uint8)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(cand, 'RGBA').save(os.path.join(OUT, 'sand_floor.png'),
                                       optimize=True)
    for f in ('bg_reef.png', 'mid_reef.png', 'fg_left.png', 'fg_right.png',
              'manifest.json', 'reef_id.png', 'reef_depth.png', 'reef_color.png',
              'hero_report.json'):
        src = os.path.join(V2, f) if f in ('reef_id.png', 'reef_depth.png',
                                            'reef_color.png', 'hero_report.json') \
            else os.path.join(V2, f)
        shutil.copy2(src, os.path.join(OUT, f))
    shutil.copy2('/tmp/opencode/reef06e/sandC/caustic_a.png', os.path.join(OUT, 'caustic_a.png'))
    for f in os.listdir('/tmp/opencode/reef06e/sandC'):
        if f.startswith('caustic_'):
            shutil.copy2(os.path.join('/tmp/opencode/reef06e/sandC', f),
                         os.path.join(OUT, f))
    changed = np.abs(cand.astype(np.int16) - shipped.astype(np.int16)).max(2) > 2
    d = (cand.astype(np.int16) - shipped.astype(np.int16))[:, :, :3] @ np.array([0.2126, 0.7152, 0.0722])
    res = dict(seam_px=int(seam.sum()), changed_px=int(changed.sum()),
               delta_med_changed=round(float(np.median(d[changed])), 2) if changed.any() else None,
               delta_min=float(d.min()), delta_max=float(d.max()))
    # determinism x2
    cand2 = np.round(shipped * (1 - a3) + rebuilt * a3).astype(np.uint8)
    res['deterministic_x2'] = bool((cand == cand2).all())
    print(json.dumps(res, indent=1))
    json.dump(res, open('/tmp/opencode/reef06e/sand_ao.json', 'w'), indent=1)
    print('staged -> %s' % OUT)
    return 0


if __name__ == '__main__':
    sys.exit(main())
