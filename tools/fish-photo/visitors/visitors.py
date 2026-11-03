#!/usr/bin/env python3
"""Rare visitor sheets (v0.17.0): green sea turtle and spotted eagle ray.

cut/<name>.png (from ../cutout.py) -> out/<name>_r.png and _l.png, 6 frames left to right,
same sheet format as the fish (the reef shark goes through ../swim.py: `whitetip`).

turtle    - the two front flippers are cut out with hand polygons (source pixel coords of
            cut/turtle.png) and rotated about their shoulders in a synchronous stroke; the far
            flipper is drawn behind the body, the near one over it; the small hole the near
            flipper leaves on the plastron is filled from the nearest body pixels. Slight bob.
eagle_ray - the visible (far) wing above the body line is compressed toward its base and bent
            with a tip lag, a gentle flap; the wing tip under the body moves in opposition; the
            whip tail sways a little.
"""
import os, sys, argparse
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from swim import grade, premul_down, sstep

PAD = 40
FRAME = {'turtle': (260, 195), 'eagle_ray': (320, 161)}

def poly_mask(shape, pts):
    m = Image.new('L', (shape[1], shape[0]), 0); ImageDraw.Draw(m).polygon(pts, fill=255)
    return np.asarray(m).astype(np.float64) / 255

def rotate_layer(pm, pivot, deg):
    # backward map: rotate premultiplied RGBA by deg (screen, clockwise positive) about pivot
    h, w = pm.shape[:2]; Y, X = np.mgrid[0:h, 0:w].astype(np.float64)
    a = np.deg2rad(-deg); ca, sa = np.cos(a), np.sin(a)
    dx, dy = X - pivot[0], Y - pivot[1]
    SX = pivot[0] + ca * dx - sa * dy; SY = pivot[1] + sa * dx + ca * dy
    return np.stack([ndimage.map_coordinates(pm[..., c], [SY, SX], order=3, mode='constant') for c in range(4)], -1)

def over(top, bot):
    a = top[..., 3:4]; return top + bot * (1 - a)

NEAR = [(548, 352), (596, 318), (650, 322), (668, 392), (640, 470), (565, 560), (492, 602), (466, 574), (528, 462), (548, 402)]
FAR = [(528, 14), (566, 4), (612, 40), (640, 108), (646, 186), (626, 208), (596, 198), (566, 190), (540, 172), (528, 96)]

def turtle_frames(pm, n):
    near = poly_mask(pm.shape, NEAR); far = poly_mask(pm.shape, FAR)
    # grow the hand polygons over the flipper fringe, away from the shell only
    yy = np.mgrid[0:pm.shape[0], 0:pm.shape[1]][0] - PAD
    solid_a = pm[..., 3] > 0.02
    near = np.maximum(near, ndimage.binary_dilation(near > 0.5, iterations=10) & solid_a & (yy > 400))
    far = np.maximum(far, ndimage.binary_dilation(far > 0.5, iterations=10) & solid_a & (yy < 180))
    near = ndimage.gaussian_filter(near.astype(float), 1.0); far = ndimage.gaussian_filter(far.astype(float), 1.0)
    nl = pm * near[..., None]; fl = pm * far[..., None]
    body = pm * (1 - np.maximum(near, far))[..., None]
    # fill the plastron under the near flipper root from the nearest solid body pixel
    solid = body[..., 3] > 0.9
    root = (near > 0.05) & ndimage.binary_dilation(solid, iterations=14) & (yy < 420)
    _, (iy, ix) = ndimage.distance_transform_edt(~solid, return_indices=True)
    fill = body[iy, ix]; body[root] = fill[root]
    out = []
    for i in range(n):
        ph = 2 * np.pi * i / n
        s = np.sin(ph)
        fn = rotate_layer(nl, (PAD + 592, PAD + 340), -22 * s)          # near: tip sweeps back (left) on s>0
        ff = rotate_layer(fl, (PAD + 596, PAD + 232), 16 * s)           # far: same stroke, mirrored about the body
        bob = 3.0 * np.sin(ph + 0.8)
        b = ndimage.shift(body, (bob, 0, 0), order=1)
        fn = ndimage.shift(fn, (bob, 0, 0), order=1); ff = ndimage.shift(ff, (bob, 0, 0), order=1)
        out.append(over(fn, over(b, ff)))
    return out

def ray_frames(pm, n):
    h, w = pm.shape[:2]; Y, X = np.mgrid[0:h, 0:w].astype(np.float64)
    y0 = 372.0; Hw = y0 - 8                                   # wing base line, wing height
    out = []
    for i in range(n):
        ph = 2 * np.pi * i / n
        hh = np.clip((y0 - Y) / Hw, 0, 1)                    # 0 at the base, 1 at the tip
        s = 1 - 0.16 * (1 - np.cos(ph))                      # gentle: wing span 68-100 %
        lag = 16 * np.sin(ph - 1.2 * hh) * hh ** 2           # tip trails the stroke
        SY = np.where(Y < y0, y0 - (y0 - Y) / s - lag, Y)
        SX = X + np.where(Y < y0, 10 * np.sin(ph) * hh ** 2, 0)  # tip swings slightly forward/back
        # hidden wing tip under the body (x < 520, y > 450) moves opposite
        low = sstep(440, 470, Y) * sstep(540, 470, X)
        SY = SY + low * 8 * np.cos(ph)
        # whip tail sway (x < 330)
        tail = sstep(340, 60, X)
        SY = SY - tail * 7 * np.sin(ph - 2.5 * (340 - X) / 300)
        o = np.stack([ndimage.map_coordinates(pm[..., c], [SY, SX], order=3, mode='constant') for c in range(4)], -1)
        out.append(o)
    return out

def build(name, a_):
    tw, fh = FRAME[name]
    im = np.asarray(Image.open(os.path.join(a_.cut, name + '.png')).convert('RGBA')).astype(np.float64) / 255
    pad = PAD
    pm = np.zeros((im.shape[0] + 2 * pad, im.shape[1] + 2 * pad, 4))
    pm[pad:-pad, pad:-pad, :3] = im[..., :3] * im[..., 3:4]; pm[pad:-pad, pad:-pad, 3] = im[..., 3]
    shift = lambda pts: [(x + pad, y + pad) for x, y in pts]
    global NEAR, FAR
    if name == 'turtle':
        NEAR, FAR = shift(NEAR), shift(FAR)
        frames = turtle_frames_p(pm, a_.frames, pad)
    else:
        frames = ray_frames_p(pm, a_.frames, pad)
    # common bounding box over all frames, fit into the frame keeping aspect
    al = np.max([f[..., 3] for f in frames], 0)
    ys, xs = np.nonzero(al > 0.02); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    scale = min((tw - 4) / (x1 - x0), (fh - 4) / (y1 - y0))
    sw, sh = int(round((x1 - x0) * scale)), int(round((y1 - y0) * scale))
    sheet = Image.new('RGBA', (tw * a_.frames, fh)); left = sheet.copy()
    for i, f in enumerate(frames):
        d = premul_down(f[y0:y1, x0:x1].astype(np.float32), (sw, sh))
        a = d[..., 3:4]; st = np.where(a > 1e-4, d[..., :3] / np.maximum(a, 1e-4), 0)
        st = grade(np.clip(st, 0, 1), a[..., 0], a_.grade)
        fr8 = (np.dstack([st, a]) * 255 + 0.5).clip(0, 255).astype(np.uint8); fr8[fr8[..., 3] < 6] = 0
        fr = Image.new('RGBA', (tw, fh)); fr.paste(Image.fromarray(fr8, 'RGBA'), (tw - 2 - sw, (fh - sh) // 2))
        sheet.paste(fr, (i * tw, 0)); left.paste(fr.transpose(Image.FLIP_LEFT_RIGHT), (i * tw, 0))
    os.makedirs(a_.out, exist_ok=True)
    for suf, imx in (('r', sheet), ('l', left)):
        imx.save(os.path.join(a_.out, f'{name}_{suf}.png'), optimize=True)
    kb = os.path.getsize(os.path.join(a_.out, f'{name}_r.png')) / 1024
    print(f'{name:10s} frame {tw}x{fh} x{a_.frames}  body {sw}x{sh}  png {kb:.0f} KB/dir  decoded one dir {tw * fh * a_.frames * 4 / 1024:.0f} KiB')

def turtle_frames_p(pm, n, pad): return turtle_frames(pm, n)
def ray_frames_p(pm, n, pad):
    # ray constants are in cut/ coords: shift them by the pad
    global ray_frames
    h, w = pm.shape[:2]
    fr = []
    sub = pm
    # simple: run on the unpadded region then re-pad
    core = pm[pad:-pad, pad:-pad]
    for f in ray_frames(core, n):
        o = np.zeros_like(pm); o[pad:-pad, pad:-pad] = f; fr.append(o)
    return fr

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('species', nargs='*')
    ap.add_argument('--frames', type=int, default=6); ap.add_argument('--cut', default=os.path.join(HERE, 'cut'))
    ap.add_argument('--out', default=os.path.join(HERE, 'out')); ap.add_argument('--grade', type=float, default=1.0)
    a_ = ap.parse_args()
    for nm in (a_.species or list(FRAME)):
        build(nm, a_)
