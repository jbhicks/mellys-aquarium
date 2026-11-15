# test_prep_fish_skin.py - regression battery for the four keying/leveling laws
# the v0.25.24 spotfin reference round minted. Each law was a measured pixel
# defect on the adopted reference frame
# (tools/fish-photo/src/spotfin_butterflyfish_jacobson.jpg) and is encoded here
# as a deterministic synthetic. Laws 1-3 are asserted both ways: the CURRENT
# script must pass, the pre-fix control (testdata/prefix_prep_fish_skin.py, the
# script exactly as of HEAD before the fix round) must FAIL - a law the old
# code already passed would guard nothing. Law 4 asserts the flat key
# demonstrably fails the same frame the --bgfield key passes (the control
# cannot parse the new flag; the flat path is its equivalent).
#
#   1. FOREIGN SHARD - border-median keying also lights up bright water wedges
#      and watermark strokes; the crop bbox chases them (measured: a 4.7k-px
#      seabed shard dragged the crop 94 px past the nose). Only the largest
#      keyed component is kept.
#   2. CORE PIGMENT - a dark mark whose colour sits between the water colour and
#      the key threshold un-mixes to a BLEACHED pixel ((a - (1-a)bg) / a blows up
#      the delta); deep-interior skin is forced opaque so pigment survives raw.
#      (measured: band class luma ~35 stored at ~128 in the auto key)
#   3. ROTATION ENVELOPE - the crop is tight around the PRE-rotation subject, so
#      levelling a tilted fish shears its fin tips at the canvas border
#      (measured: 113-px anal-fin slice). Both canvases grow by the rotated-bbox
#      envelope before the turn.
#   4. --bgfield - on spatially varying water one border colour serves neither
#      bright water (keys as fish) nor dark pigment (keys as background): the
#      full-height eye band keys as water and SPLITS the fish silhouette. The
#      field is fit to non-subject pixels only, so inside the fish it
#      extrapolates bright flank, the band reads as deviation, and both the
#      silhouette and its ink survive. (measured on the real frame: flat key
#      kept 0% dark px and a 581-px cropped width; the field key 1.27% and 727)
#
# Run:  python tools/fish-3d/test_prep_fish_skin.py
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PREP = os.path.join(HERE, 'prep_fish_skin.py')
CONTROL = os.path.join(HERE, 'testdata', 'prefix_prep_fish_skin.py')

fails = 0


def check(ok, name, detail):
    global fails
    print('%-4s %s | %s' % ('PASS' if ok else 'FAIL', name, detail))
    if not ok:
        fails += 1


def draw_fish(polygons, W, H):
    m = np.zeros((H, W), bool)
    for kind, *args in polygons:
        yy, xx = np.mgrid[0:H, 0:W]
        if kind == 'ellipse':
            cx, cy, rx, ry = args
            m |= ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0
        elif kind == 'quad':
            pts = np.array(args, float).reshape(-1, 2)
            x, y = xx + 0.5, yy + 0.5
            inside = np.ones((H, W), bool)
            for i in range(len(pts)):
                (x0, y0), (x1, y1) = pts[i - 1], pts[i]
                inside &= (y - y0) * (x1 - x0) - (x - x0) * (y1 - y0) >= 0
            m |= inside
    return m


rng = np.random.default_rng(11)
tmp = tempfile.mkdtemp(prefix='preptest')


rng = np.random.default_rng(11)
tmp = tempfile.mkdtemp(prefix='preptest')


def save(img, name):
    p = os.path.join(tmp, name + '.png')
    Image.fromarray(img).save(p)
    return p


def run(script, photo, tag, flags):
    out = os.path.join(tmp, tag + '.png')
    r = subprocess.run([sys.executable, script, photo, out] + flags,
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('%s crashed:\n%s\n%s' % (tag, r.stdout, r.stderr))
    d = np.load(out.replace('.png', '.loft.npz'), allow_pickle=True)
    meta = json.load(open(out + '.json'))
    skin = np.asarray(Image.open(out)).astype(np.float64)
    return d, meta, skin, r.stdout


def stats(d):
    m = d['mask']
    crop = d['crop'].astype(np.float64)
    lum = 0.2126 * crop[..., 0] + 0.7152 * crop[..., 1] + 0.0722 * crop[..., 2]
    med = float(np.median(lum[m]))
    return m, lum, med, float((lum[m] < 0.35 * med).mean() * 100)


# ---------------------------------------------------------------- synthetic 1:
# FOREIGN SHARD (law 1) + enclosed mark for the core-pigment window (law 2)
W, H = 420, 280
fish = draw_fish([('ellipse', 250, 145, 100, 46),
                  ('quad', 330, 145, 400, 100, 400, 190),
                  ('quad', 190, 105, 300, 96, 260, 118)], W, H)
ocell = draw_fish([('ellipse', 200, 145, 11, 11)], W, H)
shard = draw_fish([('ellipse', 62, 60, 30, 26),
                   ('quad', 0, 236, 110, 250, 6, 279)], W, H)
# NOTE: rng order below is load-bearing for reproducibility (one draw per image)
img = np.dstack([np.full((H, W), v, np.float32) for v in (34, 32, 30)])
img = np.clip(img + rng.normal(0, 1.5, img.shape), 0, 255).astype(np.uint8)
img[fish] = (180, 200, 230)
img[ocell] = (92, 88, 124)
img[shard] = (240, 238, 232)
p1 = save(img, 'syn_shard')
fish_area, cols = int(fish.sum()), fish.any(0).nonzero()[0]
fish_w = int(cols.max() - cols.min() + 1)
assert draw_fish([('quad', 330, 145, 400, 100, 400, 190)], W, H).sum() > 500, \
    'tail winding empty - flip vertex order'
assert draw_fish([('quad', 190, 105, 300, 96, 260, 118)], W, H).sum() > 200, \
    'dorsal winding empty - flip vertex order'

d, meta, skin, _ = run(PREP, p1, 'shard_cur', ['--nose', 'right'])
check(abs(meta['cw'] - fish_w) <= 8,
      'L1 foreign shard excluded (current)',
      'crop width %d vs fish-only bbox %d (mask %d px, subject %d px)'
      % (meta['cw'], fish_w, int(d['mask'].sum()), fish_area))
# core-pigment window: the ocellus centre, mapped into the 2x skin
ox = int(round((200 - (cols.min() - 4)) * 2))
oy = int(round((145 - (fish.any(1).nonzero()[0].min() - 4)) * 2))
win = skin[max(0, oy - 4):oy + 5, max(0, ox - 4):ox + 5, :3]
lum_win = float(np.median(0.2126 * win[..., 0] + 0.7152 * win[..., 1]
                          + 0.0722 * win[..., 2]))
RAW = 0.2126 * 92 + 0.7152 * 88 + 0.0722 * 124
d0, meta0, skin0, _ = run(CONTROL, p1, 'shard_old', ['--nose', 'right'])
win0 = skin0[max(0, oy - 4):oy + 5, max(0, ox - 4):ox + 5, :3]
lum_win0 = float(np.median(0.2126 * win0[..., 0] + 0.7152 * win0[..., 1]
                           + 0.0722 * win0[..., 2]))
check(abs(lum_win - RAW) <= 12 and lum_win0 - RAW >= 25,
      'L2 core pigment kept raw; control bleaches it',
      'window luma current %.0f vs raw %.0f; control %.0f (un-mix blow-up)'
      % (lum_win, RAW, lum_win0))
check(meta0['cw'] >= fish_w + 50,
      'L1 control chases the shard (as measured)',
      'control crop width %d vs fish-only %d' % (meta0['cw'], fish_w))

d2, _, skin2, _ = run(PREP, p1, 'shard_cur2', ['--nose', 'right'])
check(np.array_equal(d['mask'], d2['mask']) and (skin == skin2).all(),
      'determinism', 'two runs byte-identical (PNG + loft mask)')

# ---------------------------------------------------------------- synthetic 2:
# TILTED FISH, extremes at the bbox border (law 3). Rasterised by INVERSE
# rotation (a rotated rasterised blob is lattice speckle, which the 5-px
# morphology correctly erases to nothing - caught while minting this battery).
W2, H2 = 460, 420
FISH_POLY = [('ellipse', 170, 150, 110, 44),
             ('quad', 268, 150, 332, 104, 332, 196),
             ('quad', 120, 112, 236, 100, 200, 126)]
CX_F, CY_F = 226.0, 148.0                       # fish bbox centre
TH = np.deg2rad(30.0)
yy2, xx2 = np.mgrid[0:H2, 0:W2]
dx, dy = xx2 + 0.5 - 230.0, -(yy2 + 0.5 - 210.0)   # math coords, y up
u = dx * np.cos(TH) + dy * np.sin(TH) + CX_F
v = -(dx * np.sin(TH) - dy * np.cos(TH)) + CY_F
tilt = np.zeros((H2, W2), bool)
for kind, *args in FISH_POLY:
    if kind == 'ellipse':
        cx, cy, rx, ry = args
        tilt |= ((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2 <= 1.0
    elif kind == 'quad':
        pts = np.array(args, float).reshape(-1, 2)
        inside = np.ones((H2, W2), bool)
        for i in range(len(pts)):
            (x0, y0), (x1, y1) = pts[i - 1], pts[i]
            inside &= (v - y0) * (x1 - x0) - (u - x0) * (y1 - y0) >= 0
        tilt |= inside
img2 = np.dstack([np.full((H2, W2), v_, np.float32) for v_ in (105, 103, 108)])
img2 = np.clip(img2 + rng.normal(0, 1.5, img2.shape), 0, 255).astype(np.uint8)
img2[tilt] = (222, 206, 88)
p2 = save(img2, 'syn_tilt')
tilt_area = int(tilt.sum())
assert tilt_area > 15000, 'tilted fish too sparse'

d, _, _, _ = run(PREP, p2, 'tilt_cur', ['--nose', 'right'])
cov = int(d['mask'].sum()) / tilt_area
d0, _, _, _ = run(CONTROL, p2, 'tilt_old', ['--nose', 'right'])
cov0 = int(d0['mask'].sum()) / tilt_area
check(cov >= 0.94 and cov0 <= cov - 0.025,
      'L3 rotation envelope keeps the tips; control shears them',
      'coverage current %.3f vs control %.3f of the tilted subject (%d px)'
      % (cov, cov0, tilt_area))

# ---------------------------------------------------------------- synthetic 3:
# GRADIENT WATER + full-height dark band (law 4: flat splits, field keeps)
W3, H3 = 480, 360
body = draw_fish([('ellipse', 250, 190, 130, 58),
                  ('quad', 360, 190, 442, 128, 442, 252),
                  ('quad', 150, 142, 320, 118, 260, 158)], W3, H3)
band = draw_fish([('quad', 296, 60, 314, 60, 314, 320, 296, 320)], W3, H3)
xg, yg = np.mgrid[0:H3, 0:W3]
img3 = np.dstack([(30 + 105 * xg / W3), (36 + 106 * xg / W3), (50 + 108 * xg / W3)]).astype(np.float32)
img3 = np.clip(img3 + rng.normal(0, 1.5, img3.shape), 0, 255).astype(np.uint8)
img3[body] = (228, 226, 214)
img3[band] = (50, 55, 75)
p3 = save(img3, 'syn_grad')
body_area = int(body.sum())

d, meta, _, _ = run(PREP, p3, 'grad_field', ['--bgfield', '--nose', 'right'])
m, lum, med, darkp = stats(d)
cov = int(m.sum()) / body_area
p01 = float(np.percentile(lum[m], 0.1))
check(cov >= 0.90 and darkp >= 0.6 and p01 <= 60,
      'L4 bgfield keeps silhouette + band ink',
      'coverage %.3f, dark px %.2f%%, p0.1 luma %.0f, crop %dx%d'
      % (cov, darkp, p01, meta['cw'], meta['ch']))
d, meta, _, _ = run(PREP, p3, 'grad_flat', ['--nose', 'right'])
m, lum, med, darkp = stats(d)
cov_f = int(m.sum()) / body_area
check(darkp <= 0.25 and cov_f <= 0.90,
      'L4 flat key demonstrably splits the same frame',
      'flat coverage %.3f, dark px %.2f%% (the notch the field key closes)'
      % (cov_f, darkp))

print()
print('prep_fish_skin regression: %d law(s) failed' % fails)
sys.exit(1 if fails else 0)
