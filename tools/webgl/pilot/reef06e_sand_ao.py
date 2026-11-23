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

REEF-06e-P ADDENDUM (2026-11-23, authorized promotion slice): sandC2 was
ACCEPTED but the orchestrator required ONE b01-only residual seam pass to
bring b01's rim (sandC2 +4.55 vs the +3.0 sticker law, 63% of edge columns)
under threshold. Measured cause: at b01's rim pixels the pass-1 blend weight
is already 1.0 (rim bytes == rebuilt bytes, med luma 115.13 on both), so the
blend-to-rebuilt lever is spent. sandC3 = sandC2 + ONE additional pass of the
SAME documented builder shadow field, painted ONLY inside b01's measured
contact seam (open sand within SEAM_PX of the body's visible silhouette from
the promoted id pass, under the same `more` condition). Accumulation uses the
exact law form Layer.render applies (`col *= (1 - dark)`, linear space).
AO2_K (below) is the single accumulation-strength constant, calibrated on the
audit's own rim math with a K-sweep (K=0.40 -> b01 +0.85, wall p90 and r07
bit-unchanged); the shadow FIELD, feather and scope rules are untouched.
Stages /tmp/opencode/reef06e/sandC3 (identical layer set, only sand differs).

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
import composed_reef as CR                     # noqa: E402

W, H = 1280, 720
V2 = '/tmp/opencode/reef06c/v2'
PRE = '/tmp/opencode/reef06e/mid_reef_PRE.png'
OUT = '/tmp/opencode/reef06e/sandC2'
OUT3 = '/tmp/opencode/reef06e/sandC3'
SEAM_PX = 18                                  # shadow skirt width (gaussian 9*2s)
AO2_K = 0.40                                  # b01 seam 2nd-pass AO strength (see header)


def screen(arr, x, y, thr=0.5):
    a = arr[:, :, 3] > thr * 255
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
    mid_rgba = np.asarray(Image.open(os.path.join(SCEN, 'mid_reef.png')))
    new_mid = screen(mid_rgba, mx, my)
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

    # ---- REEF-06e-P: sandC3 = sandC2 + b01-only residual seam pass --------
    # Same shadow law, second accumulation pass, b01 seam band only (header).
    idp = CR.decode_id(np.asarray(Image.open(os.path.join(OUT, 'reef_id.png')))
                       .astype(np.uint8))
    oids = [int(o['id']) for o in json.load(
        open(os.path.join(OUT, 'hero_report.json')))['objects']
        if o['name'] == 'mid_rock_b01']
    assert len(oids) == 1, 'mid_rock_b01 id-pass lookup: %r' % oids
    b01_vis = (idp == oids[0]) & screen(mid_rgba, mx, my, 10 / 255) & ~fg
    dist_b01 = ndimage.distance_transform_edt(~b01_vis)
    band = open_new & more & (dist_b01 <= SEAM_PX)
    a2 = ndimage.gaussian_filter(band.astype(np.float32), 2.0)
    a2 = np.clip(a2 / max(a2.max(), 1e-6), 0, 1) if band.any() else a2
    extra = (AO2_K * a2 * dark_new)[sy:720, :][:cand.shape[0], :]

    def apply_ao2(base, e):
        lin = BS.srgb_to_lin(base.astype(np.float32) / 255.0)
        lin[..., :3] *= (1.0 - e)[..., None]
        c = np.round(BS.lin_to_srgb(np.clip(lin, 0, 1)) * 255.0
                      ).astype(np.uint8)
        c[..., 3] = base[..., 3]              # alpha untouched (masks unchanged)
        return c

    cand3 = apply_ao2(cand, extra)
    os.makedirs(OUT3, exist_ok=True)
    Image.fromarray(cand3, 'RGBA').save(os.path.join(OUT3, 'sand_floor.png'),
                                         optimize=True)
    for f in sorted(os.listdir(OUT)):         # byte-identical companion layers
        if f != 'sand_floor.png':
            shutil.copy2(os.path.join(OUT, f), os.path.join(OUT3, f))
    changed3 = np.abs(cand3.astype(np.int16) - cand.astype(np.int16)).max(2) > 0
    d3 = (cand3.astype(np.int16) - cand.astype(np.int16))[:, :, :3] \
        @ np.array([0.2126, 0.7152, 0.0722])
    res3 = dict(ao2_k=AO2_K, band_px=int(band.sum()),
                changed_px_vs_sandC2=int(changed3.sum()),
                delta_med_changed=round(float(np.median(d3[changed3])), 2)
                if changed3.any() else None,
                delta_min=float(d3.min()), delta_max=float(d3.max()))
    cand3b = apply_ao2(cand, extra)           # determinism x2 (in-run)
    res3['deterministic_x2'] = bool((cand3 == cand3b).all())
    print(json.dumps(res3, indent=1))
    json.dump(res3, open('/tmp/opencode/reef06e/sand_ao_c3.json', 'w'), indent=1)
    print('staged -> %s' % OUT3)
    return 0


if __name__ == '__main__':
    sys.exit(main())
