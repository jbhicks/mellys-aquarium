"""floor_fix.py - builder for the static floor/reef bottom-edge correction
(Alt A "Tail + Tone + Anchor"; PROMOTED as v0.25.16 on 2026-11-14).

Historical provenance tool: run against the v0.25.15 production bytes it
produced the reviewed C5 art now shipped in images/scenery (sand_floor +
mid_reef; manifest mid_reef h 183->191 is part of the promotion). Re-running
it on the promoted bytes would stack terms - do NOT. F4 (static TR removal)
was measured a no-op and excluded. Writes PNGs to --out; never touches
images/scenery. Terms:

  F1 Tail     mid_reef: per-column bottom content extruded; alpha smoothstep
              to 0 completing below the visible frame (183->191 rows) ->
              no alpha cliff inside the frame.
  F2 Tone     sand_floor: localized linear gain rows 694-719 (smoothstep,
              tmax), plus warm-clip trim. Rows <=693 byte-identical.
  F3 Anchor   sand_floor: extra contact shadow from PRE-FADE occupancy:
              0.55 g9(-4,+3) + 0.35 g3 + 0.30 g14 + 0.35 g9 shifted +6
              down, cap 0.55, delta vs production shadow clipped to
              [0, addcap], window rows>640 (linear space).

Usage: python floor_fix.py --out DIR --terms F1,F2,F3 [--tmax 0.32 --tlo 694]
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
sys.path.insert(0, HERE)
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCEN = os.path.join(REPO, 'images', 'scenery')
import build_scene as BS  # noqa: E402

FLOOR_Y = 532          # sand_floor manifest y
MID_X, MID_Y = 37, 535


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load(path):
    return np.asarray(Image.open(path))


def occ_union():
    """Screen-space union alpha of the mid/fg layers as build_floor's `occ`
    input (pre-fade occupancy). Layers shipped after F1 are taller than the
    frame (taper below it) - that overhang is clipped."""
    acc = np.zeros((720, 1280), np.float32)
    for nm, (x, y) in (('mid_reef', (MID_X, MID_Y)),
                        ('fg_left', (0, 504)), ('fg_right', (908, 496))):
        a = load(os.path.join(SCEN, nm + '.png'))[:, :, 3].astype(np.float32) / 255
        a = a[:720 - y, :1280 - x]
        acc[y:y + a.shape[0], x:x + a.shape[1]] = \
            1 - (1 - acc[y:y + a.shape[0], x:x + a.shape[1]]) * (1 - a)
    return acc


def dark_from_occ(occ, w=(0.55, 0.25), wide=None, cap=0.7, down=None):
    """Reproduction of build_scene.build_floor contact shadow (L215-221),
    downsampled to the sand ASSET grid (screen rows 532-719, x full width)
    and matched to the production 2x2 box filter. Optional extra wide halo,
    lower cap and downward-projected lobe (grounding pool below rock edges)
    for the F3 variant."""
    ss = 2
    o = occ[530:, :]
    o_ss = np.repeat(np.repeat(o, ss, 0), ss, 1)
    sh = ndimage.gaussian_filter(o_ss, 9 * ss)
    sh = ndimage.shift(sh, (-4 * ss, 3 * ss), order=1, mode='nearest')
    near = ndimage.gaussian_filter(o_ss, 3 * ss)
    dark = w[0] * sh + w[1] * near
    if wide:
        dark = dark + wide * ndimage.gaussian_filter(o_ss, 14 * ss)
    if down:
        dn = ndimage.shift(ndimage.gaussian_filter(o_ss, 9 * ss), (6 * ss, 0),
                           order=1, mode='nearest')
        dark = dark + down * dn
    dark = np.clip(dark, 0, cap)
    one = dark.reshape(dark.shape[0] // ss, ss, dark.shape[1] // ss, ss).mean(axis=(1, 3))
    return one[2:190]          # asset bbox rows (manifest y=532, h=188)


def floor_srgb_arrays():
    sand = load(os.path.join(SCEN, 'sand_floor.png')).astype(np.float32)
    return sand


def rebuild_floor(occ, no_tr=False):
    """Re-run ONLY build_floor + render + crop on the production occupancy.
    build_floor's screen inputs are (a) its own local rng(900) and (b) occ,
    which is exactly the union alpha of the production mid/fg PNGs placed at
    their manifest x/y (the shipped art already contains the photo bakes, so
    rebuilding those layers would need the git-ignored plant cutouts and add
    nothing). Determinism against the shipped sand bytes is asserted by the
    caller before any variant is trusted."""
    if no_tr:
        real = BS.worley
        BS.worley = lambda X, Y, cell, seed=0, jit=0.9: (
            np.full(X.shape, 9.0, np.float32), np.full(X.shape, 18.0, np.float32),
            np.zeros(X.shape, np.float32))
        try:
            fl, dark = BS.build_floor(occ)
        finally:
            BS.worley = real
    else:
        fl, dark = BS.build_floor(occ)
    arr = fl.render(extra_dark=dark)
    x, y, c = BS.crop_alpha(fl, arr)
    return x, y, c


def f2_tone(sand, tmax=0.16, tlo=700.0):
    """Localized near-band tone in linear space. sand: float RGBA (sRGB 0-255)."""
    rgb = sand[:, :, :3] / 255.0
    lin = BS.srgb_to_lin(rgb)
    rows = np.arange(sand.shape[0])[:, None] + FLOOR_Y   # screen rows
    t = np.clip((rows - tlo) / (719.0 - tlo), 0, 1)
    g = t * t * (3 - 2 * t)
    gain = (1 - tmax * g)[..., None]
    lin = lin * gain
    # warm-clip trim: pull the red-excess of the hottest near pixels toward the
    # row-mean luminance (removes the yellow-glare ceiling, keeps hue elsewhere)
    lum = lin @ np.array([0.2126, 0.7152, 0.0722])
    heat = lin[:, :, 0] - lin[:, :, 2]
    m = (heat > 0.28) & (lum > 0.35)
    corr = np.clip((heat - 0.28) * 0.5, 0, 0.12) * g * m
    lin[:, :, 0] -= corr
    lin[:, :, 2] += corr * 0.5
    out = sand.copy()
    out[:, :, :3] = BS.lin_to_srgb(np.clip(lin, 0, 1)) * 255
    return out


def f3_anchor(sand, occ, add_cap=0.30, down=0.35):
    rgb = sand[:, :, :3] / 255.0
    lin = BS.srgb_to_lin(rgb)
    dark_prod = dark_from_occ(occ)
    d3 = dark_from_occ(occ, w=(0.55, 0.35), wide=0.30, cap=0.55, down=down)
    add = np.clip(d3 - dark_prod * 0.75, 0, add_cap)
    r = FLOOR_Y + np.arange(add.shape[0])          # screen rows of asset rows
    win = np.clip((r - 640) / 40.0, 0, 1)          # contacts below row 640
    add = add * win[:, None]
    lin = lin * (1 - add)[..., None]
    out = sand.copy()
    out[:, :, :3] = BS.lin_to_srgb(np.clip(lin, 0, 1)) * 255
    return out


def f1_tail(mid, pad=8, ramp=14.0):
    """F1 v3: for every column whose content reaches the near-bottom band,
    continue its (edge-averaged) colour downward from its OWN last visible
    row and decay alpha to exactly 0 `ramp` rows later — pad chosen so the
    deepest ramps complete below the visible frame (layer y=535, frame row
    719 -> asset row 184; content edges sit ~174-182, pad 8 -> array ends
    row 190; leftover alpha, if any, cuts at 725+ = never drawn).
    No in-frame alpha cliff, no hard colour cut."""
    a = mid[:, :, 3].astype(np.float32) / 255.0
    H = a.shape[0]
    out = np.zeros((H + pad,) + mid.shape[1:], mid.dtype)
    out[:H] = mid
    vis = a > 0.02
    e = np.where(vis.any(axis=0), H - 1 - np.argmax(vis[::-1], axis=0), -1)
    for x in np.where(e >= H - 1 - ramp)[0]:      # content reaching the bottom
        ex = int(e[x])
        out[ex + 1:H, x] = 0                       # drop old hard fringe
        colr = mid[max(0, ex - 2):ex + 1, x, :3].astype(np.float32)
        wts = np.arange(1, colr.shape[0] + 1)[:, None]      # edge row heaviest
        edge_col = (colr * wts).sum(0) / wts.sum()
        r_all = np.arange(max(ex + 1, 0), H + pad)
        t = np.clip((r_all - ex) / float(ramp), 0, 1)
        out[r_all, x, :3] = edge_col
        out[r_all, x, 3] = a[ex, x] * (1.0 - t * t * (3 - 2 * t)) * 255.0
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--terms', required=True, help='comma list: F1,F2,F3,F4')
    ap.add_argument('--tmax', type=float, default=0.16)
    ap.add_argument('--tlo', type=float, default=700.0)
    ap.add_argument('--addcap', type=float, default=0.30)
    args = ap.parse_args()
    terms = set(t.strip().upper() for t in args.terms.split(','))
    os.makedirs(args.out, exist_ok=True)
    hashes = {'inputs': {f: sha(open(os.path.join(SCEN, f), 'rb').read())
                         for f in ('sand_floor.png', 'mid_reef.png',
                                   'fg_left.png', 'fg_right.png')}}
    occ = occ_union()
    if 'F4' in terms:
        # determinism self-check: rebuild with all production parameters
        x0, y0, base = rebuild_floor(occ, no_tr=False)
        prod = load(os.path.join(SCEN, 'sand_floor.png'))
        diff = int(np.abs(base.astype(int) - prod.astype(int)).max()) \
            if base.shape == prod.shape else -1
        same = diff == 0
        hashes['rebuild_matches_production'] = bool(same)
        hashes['rebuild_max_abs_diff'] = diff
        print('rebuild == production bytes:', same, 'maxdiff', diff, x0, y0)
        if not same:
            raise SystemExit('ABORT: builder not reproducible - fix harness')
        sand = rebuild_floor(occ, no_tr=True)[2].astype(np.float32)
    else:
        sand = load(os.path.join(SCEN, 'sand_floor.png')).astype(np.float32)
    if 'F3' in terms:
        sand = f3_anchor(sand, occ, add_cap=args.addcap)
    if 'F2' in terms:
        sand = f2_tone(sand, tmax=args.tmax, tlo=args.tlo)
    sand = np.clip(sand + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(sand, 'RGBA').save(os.path.join(args.out, 'sand_floor.png'),
                                       optimize=True)
    mid = load(os.path.join(SCEN, 'mid_reef.png'))
    if 'F1' in terms:
        mid = f1_tail(mid)
    Image.fromarray(mid, 'RGBA').save(os.path.join(args.out, 'mid_reef.png'),
                                      optimize=True)
    hashes['terms'] = sorted(terms)
    hashes['tmax'] = args.tmax if 'F2' in terms else None
    hashes['tlo'] = args.tlo if 'F2' in terms else None
    hashes['addcap'] = args.addcap if 'F3' in terms else None
    hashes['outputs'] = {f: sha(open(os.path.join(args.out, f), 'rb').read())
                         for f in os.listdir(args.out) if f.endswith('.png')}
    json.dump(hashes, open(os.path.join(args.out, 'hashes_%s.json' %
              ''.join(sorted(terms)).replace('F', '') or 'none'), 'w'), indent=1)
    print('wrote', args.out, sorted(terms))


if __name__ == '__main__':
    main()
