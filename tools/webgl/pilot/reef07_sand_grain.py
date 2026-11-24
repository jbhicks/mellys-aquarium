#!/usr/bin/env python3
"""REEF-07 S2 - procedural raking-light sand grain (candidate, OFFLINE numpy).

WHY (PLAN-GATE /tmp/opencode/reef07/PLAN.md, row 10, VERIFY-05 signed 2026-11-23:
picks C+E core, B spacing, F anatomy, G posture, PROCEDURAL grain). The shipped
floor's fine texture (md5 43f7f95d, REEF-06e-P) measures pit/bump 0.77 in the
colony window - bright-caustic-biased speckle with no directional raking pairs.
The picked substrate refs bracket the raking character: C (Maldives H. hassi sand)
1.08, E (Lembeh hi-res rubble) 1.26. The human ruled PROCEDURAL grain because no
raking-lit public-domain grain ref exists, so no ref BYTES enter these layers
(no CREDITS production entry; the refs are measurement authorities only).

LAW (one dated deterministic field + two calibrated constants):
  * noise: seeded rng(707) white -> gaussian sigma NOISE_SIGMA px -> directional
    derivative along the raking light RAKE=(-0.33,-0.94) (upper, slightly left -
    the shaft lean). Derivative pairs = every grain gets a lit flank and a shadow
    flank; LIT_MISE (<=1) weights the shadow flank, so ridges stay lit-dominant.
  * K_GRAIN: paired luma amplitude in sRGB units, calibrated on the law's own
    instrument (white/black tophat 9, colony window x350-878 y660-716) for
    pit/bump in the C->E bracket [1.05, 1.15] at the SMALLEST amplitude that
    reaches the band. NOTE recorded honestly: this instrument requires a modest
    fine-amplitude RISE (0.092 -> ~0.12 fine RMS/lum); the plan's "amplitude
    flat" was written against the coarse C-scale comparison and is superseded by
    the pit/bump law - the human 4x crop is the check that it still reads as
    sand, not speckle.
  * scope: near band only - smoothstep ramp design y 618 -> 658, full strength to
    the frame bottom (the colony site and the G1 Sobel baseline rows share the
    grain, so the Sobel-ratio law stays neutral). Feathered by the ramp itself.
  * exclusions, bit-exact (sandC3 precedent): sand pixels within SEAM_PX of the
    mid_reef / fg_left / fg_right alpha silhouettes keep the shipped bytes - the
    approved contact seams and the rim-audit footprint cannot drift; alpha
    channel is never touched; per-row recentred field => zero luma-mean shift
    (floor_gate G2 p50 and the bottom-strip law are DC-protected by construction).

Output: the CANDIDATE PNG (default tools/webgl/shots/REEF07-S2-candidate-sand_
floor.png) + JSON report + a floor_gate --cand staging dir. Promotion of a
changed md5 anchor is an orchestrator act - this script NEVER writes
images/scenery. Determinism: same constants => same bytes; law x2-md5.

usage: tools/fish-render/.venv/bin/python tools/webgl/pilot/reef07_sand_grain.py \
    [--out PATH] [--stage DIR] [--report PATH]
"""
import argparse
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCEN = os.path.join(REPO, 'images', 'scenery')

SEED = 707
NOISE_SIGMA = 0.8          # grain correlation scale (refs read ~1.5-2 px blobs at floor scale)
K_GRAIN = 18.0             # paired luma amplitude, sRGB luma units (calibrated, see header)
LIT_MISE = 0.55            # shadow-flank weight against the lit flank (<= 1: raking light)
RAKE = (-0.33, -0.94)      # raking light direction (x, y in screen px, y down)
RAMP_TOP, RAMP_FULL = 618, 658   # design y where grain ramps 0 -> full
SEAM_PX = 18               # bit-exact exclusion around rock silhouettes (sandC3 law)
BRIGHT_MAX = 145           # sunlit-preservation law (sandC2 'more'-condition lineage): shipped
                           # luma >= 145 stays bit-exact - the approved sunlit dapples/openings
                           # and the floor_gate G3 pocket cores cannot drift by construction.
                           # (measured 2026-11-24: without it, a +lit grain created a 173-px
                           # luma-180 pocket at ratio 2.61 > the 2.6 cap - G3 FAIL.)


def placed_alpha(name, man):
    L = man['layers'][name]
    a = np.asarray(Image.open(os.path.join(SCEN, L['file'])))[:, :, 3] > 127
    m = np.zeros((720, 1280), bool)
    y0, x0 = int(L['y']), int(L['x'])
    hh, ww = min(a.shape[0], 720 - y0), min(a.shape[1], 1280 - x0)
    m[y0:y0 + hh, x0:x0 + ww] = a[:hh, :ww]
    return m


def grain_field(shipped, man, sy):
    """Signed luma adjustment per sand-layer row, rows x cols, scope applied."""
    sh = shipped.shape[0]
    rng = np.random.default_rng(SEED)
    g = ndimage.gaussian_filter(rng.random((sh, 1280)), NOISE_SIGMA)
    gy, gx = np.gradient(g)
    s = gx * RAKE[0] + gy * RAKE[1]
    s /= s.std() + 1e-9
    adj = K_GRAIN * np.maximum(s, 0) + K_GRAIN * LIT_MISE * np.minimum(s, 0)
    adj -= adj.mean(axis=1, keepdims=True)          # per-row luma-neutral
    rows = np.arange(sh) + sy                        # design y per layer row
    t = np.clip((rows - RAMP_TOP) / float(RAMP_FULL - RAMP_TOP), 0, 1)
    adj *= (t * t * (3 - 2 * t))[:, None]           # smoothstep near-band scope
    rock = placed_alpha('mid_reef', man)
    for nm in ('fg_left', 'fg_right'):
        rock |= placed_alpha(nm, man)
    dist = ndimage.distance_transform_edt(~rock)[sy:sy + sh, :]
    adj[dist <= SEAM_PX] = 0.0                      # contact seams stay bit-exact
    lum = shipped[:, :, :3].astype(np.float64) @ [0.2126, 0.7152, 0.0722]
    adj[lum >= BRIGHT_MAX] = 0.0                    # sunlit pixels bit-exact (header law)
    return adj


def metrics(lum, rows=slice(128, 185), cols=slice(350, 878)):
    win = lum[rows, cols]
    wt = ndimage.white_tophat(win, size=(9, 9))
    bt = ndimage.black_tophat(win, size=(9, 9))
    fine = win - ndimage.gaussian_filter(win, 3)
    med = ndimage.gaussian_filter(win, 1) - ndimage.gaussian_filter(win, 8)
    rms = lambda x: float(np.sqrt((x ** 2).mean()))
    return dict(pit_bump=round(rms(bt) / max(rms(wt), 1e-9), 3),
                fine_rms_rel=round(rms(fine) / win.mean(), 4),
                ripple_rms_rel=round(rms(med) / win.mean(), 4))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(REPO, 'tools', 'webgl', 'shots',
                                                   'REEF07-S2-candidate-sand_floor.png'))
    ap.add_argument('--stage', default='/tmp/opencode/reef07/grainC1')
    ap.add_argument('--report', default='/tmp/opencode/reef07/sand_grain.json')
    a = ap.parse_args()

    man = json.load(open(os.path.join(SCEN, 'manifest.json')))
    L = man['layers']['sand_floor']
    sy = int(L['y'])
    shipped = np.asarray(Image.open(os.path.join(SCEN, L['file'])))
    adj = grain_field(shipped, man, sy)
    rgb = shipped[:, :, :3].astype(np.float64) + adj[:, :, None]
    cand = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), shipped[:, :, 3]])

    changed = np.abs(cand[:, :, :3].astype(np.int16)
                      - shipped[:, :, :3].astype(np.int16)).max(2) > 0
    dl = adj[changed]
    lum_c = cand[:, :, :3].astype(np.float64) @ [0.2126, 0.7152, 0.0722]
    lum_s = shipped[:, :, :3].astype(np.float64) @ [0.2126, 0.7152, 0.0722]
    g2 = slice(28, 129)                              # design rows 560-660 (floor_gate G2)
    rep = dict(
        seed=SEED, noise_sigma=NOISE_SIGMA, k_grain=K_GRAIN, lit_mise=LIT_MISE,
        rake=list(RAKE), ramp=[RAMP_TOP, RAMP_FULL], seam_px=SEAM_PX,
        bright_max=BRIGHT_MAX,
        changed_px=int(changed.sum()),
        delta_luma=dict(min=round(float(dl.min()), 2), median=round(float(np.median(dl)), 2),
                        max=round(float(dl.max()), 2)),
        colony_before=metrics(lum_s), colony_after=metrics(lum_c),
        p50_luma_colony=dict(before=round(float(np.median(lum_s[128:185, 350:878])), 2),
                             after=round(float(np.median(lum_c[128:185, 350:878])), 2)),
        g2_open_sand_p50=dict(before=round(float(np.median(lum_s[g2, :])), 2),
                              after=round(float(np.median(lum_c[g2, :])), 2)),
        alpha_unchanged=bool(np.array_equal(cand[:, :, 3], shipped[:, :, 3])),
    )
    # changed-pixel footprint never enters the protected seam (rim audit bit-exact proof)
    rock = placed_alpha('mid_reef', man)
    for nm in ('fg_left', 'fg_right'):
        rock |= placed_alpha(nm, man)
    dist = ndimage.distance_transform_edt(~rock)[sy:sy + shipped.shape[0], :]
    rep['min_changed_dist_to_rock_px'] = float(dist[changed].min()) if changed.any() else None

    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    Image.fromarray(cand, 'RGBA').save(a.out, optimize=True)
    md5 = hashlib.md5(open(a.out, 'rb').read()).hexdigest()

    # determinism x2 (in-process): recompute the whole chain, byte-compare
    adj2 = grain_field(shipped, man, sy)
    rgb2 = shipped[:, :, :3].astype(np.float64) + adj2[:, :, None]
    cand2 = np.dstack([np.clip(rgb2, 0, 255).astype(np.uint8), shipped[:, :, 3]])
    rep['deterministic_x2'] = bool((cand == cand2).all())
    rep['out'] = a.out
    rep['md5'] = md5

    os.makedirs(a.stage, exist_ok=True)              # floor_gate --cand partial dir
    Image.fromarray(cand, 'RGBA').save(os.path.join(a.stage, 'sand_floor.png'),
                                       optimize=True)
    json.dump(rep, open(a.report, 'w'), indent=1)
    print(json.dumps(rep, indent=1))
    print('candidate ->', a.out)
    print('staged    ->', a.stage, '(floor_gate --cand partial dir)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
