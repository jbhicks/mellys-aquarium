#!/usr/bin/env python3
"""Build the camouflage octopus (he'e, Octopus cyanea) art for v0.14.0.

Inputs : octopus/cut/walk.png, octopus/cut/jet.png  (cutout.py --no-fill of the
         GenerateImage photos in octopus/src/, green key) and the fg_right layer.
Outputs: images/octopus/
  rest_R.png / rest_L.png     display (revealed) resting pose, one cell
  move_R.png / move_L.png     sheet: 6 crawl frames (arm-curl wave) + 4 jet frames
  camo_A.png / camo_B.png     camouflaged pose at each home: the rock pixels under
                              it, modulated by the octopus's own relief (same alpha)
  manifest.json               cell size, frame counts, homes (720p coords)

All cells share one size; the feet line is CELL_H - FOOT_PAD.  L = mirror of R.
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
CUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'cut')
OUT = os.path.join(REPO, 'images', 'octopus')
SS = 4                      # supersample factor for warps
OCT_W = 92                  # display width of the walking pose at 720p
CELL_W, CELL_H, FOOT_PAD = 104, 58, 2
N_CRAWL, N_JET = 6, 4
# homes: feet-centre in screen px; facing = the way it looks while hidden there
HOMES = {'A': {'fx': 1228, 'fy': 699, 'face': 1}, 'B': {'fx': 1140, 'fy': 708, 'face': -1}}
FG = {'file': 'fg_right.png', 'x': 908, 'y': 496}

def lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)

def load(p):
    a = np.asarray(Image.open(p).convert('RGBA')).astype(np.float32) / 255.0
    return a[..., :3], a[..., 3]

def mottle(shape, seed, scale, amt):
    r = np.random.default_rng(seed)
    n = ndimage.gaussian_filter(r.standard_normal(shape), scale)
    n /= n.std() + 1e-6
    return 1.0 + amt * np.tanh(n)

def grade_walk(rgb, a):
    # GenerateImage made it a touch too orange/clean: pull saturation down,
    # warm-brown it, add the blotchy mottle + pale spots of a real he'e
    L = rgb.mean(-1, keepdims=True)
    rgb = L + (rgb - L) * 0.70
    rgb = rgb * np.array([0.80, 0.70, 0.66])
    h, w = a.shape
    m = mottle((h, w), 3, w / 60, 0.16)[..., None]
    rgb = rgb * m
    sp = ndimage.gaussian_filter(np.random.default_rng(5).random((h, w)), 1.6)
    sp = np.clip((sp - 0.62) * 9, 0, 1)[..., None] * 0.18
    rgb = rgb * (1 - sp) + 0.85 * sp
    return np.clip(rgb, 0, 1)

def match_colour(rgb, a, ref_rgb, ref_a):
    """per-channel mean/std transfer (linear light) of opaque pixels."""
    m, rm = a > 0.9, ref_a > 0.9
    x, r = lin(rgb), lin(ref_rgb)
    out = np.empty_like(x)
    for c in range(3):
        mu, sd = x[..., c][m].mean(), x[..., c][m].std()
        rmu, rsd = r[..., c][rm].mean(), r[..., c][rm].std()
        out[..., c] = (x[..., c] - mu) / (sd + 1e-6) * rsd * 0.9 + rmu
    return np.clip(srgb(out), 0, 1)

def warp(rgb, a, fx, fy):
    """backward warp: out(x,y) = in(x - fx, y - fy) (premultiplied)."""
    h, w = a.shape
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    co = [Y - fy, X - fx]
    pm = np.dstack([rgb * a[..., None], a[..., None]])
    out = np.dstack([ndimage.map_coordinates(pm[..., c], co, order=1, mode='constant') for c in range(4)])
    al = out[..., 3]
    return out[..., :3] / np.maximum(al, 1e-6)[..., None], al

def to_cell(rgb, a, cw, ch, dx, dy):
    """place (rgb, a) at (dx, dy) inside an SS-sized cell, downsample to the cell (premult box)."""
    big = np.zeros((ch * SS, cw * SS, 4), np.float32)
    h, w = a.shape
    big[dy:dy + h, dx:dx + w, :3] = rgb * a[..., None]
    big[dy:dy + h, dx:dx + w, 3] = a
    sm = big.reshape(ch, SS, cw, SS, 4).mean((1, 3))
    al = sm[..., 3]
    col = sm[..., :3] / np.maximum(al, 1e-6)[..., None]
    return np.dstack([np.clip(col, 0, 1), np.clip(al, 0, 1)])

def save(arr, name):
    im = Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')
    im.save(os.path.join(OUT, name), optimize=True)
    return im

def save_palette(arr, name):
    im = Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')
    im.quantize(colors=255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG).save(os.path.join(OUT, name), optimize=True)

def ss_resize(rgb, a, w, h):
    pm = np.dstack([rgb * a[..., None], a])
    im = Image.fromarray((pm * 255).astype(np.uint8), 'RGBA')  # premult carried in channels
    r = np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255
    al = r[..., 3]
    return np.clip(r[..., :3] / np.maximum(al, 1e-4)[..., None], 0, 1), al

def transition_cells(a, b, n=5):
    def field(cell):
        mask = cell[..., 3] > 0.05
        distance = ndimage.distance_transform_edt(mask) - ndimage.distance_transform_edt(~mask)
        _, nearest = ndimage.distance_transform_edt(~mask, return_indices=True)
        return distance, nearest

    sa, na = field(a)
    sb, nb = field(b)
    ca = a[..., :3][na[0], na[1]]
    cb = b[..., :3][nb[0], nb[1]]
    out = []
    for i in range(n):
        t = i / (n - 1)
        t = t * t * (3 - 2 * t)
        if i == 0 or i == n - 1:
            out.append((a if i == 0 else b).copy())
            continue
        sd = (1 - t) * sa + t * sb
        al = np.clip(sd + 0.5, 0, 1)
        col = (1 - t) * ca + t * cb
        out.append(np.dstack([col, al]))
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    wr, wa = load(os.path.join(CUT, 'walk.png'))
    jr, ja = load(os.path.join(CUT, 'jet.png'))
    wr = grade_walk(wr, wa)
    jr = match_colour(jr, ja, wr, wa)
    jr = jr * mottle(ja.shape, 9, ja.shape[1] / 60, 0.12)[..., None]
    k = OCT_W * SS / wa.shape[1]
    W1, H1 = int(round(wa.shape[1] * k)), int(round(wa.shape[0] * k))
    wr, wa = ss_resize(wr, wa, W1, H1)
    J1, JH = int(round(ja.shape[1] * k * 1.02)), int(round(ja.shape[0] * k * 1.02))
    jr, ja = ss_resize(jr, ja, J1, JH)
    cw, ch = CELL_W * SS, CELL_H * SS
    wdx, wdy = (cw - W1) // 2, ch - FOOT_PAD * SS - H1
    jdx, jdy = (cw - J1) // 2, int(ch * 0.50 - JH / 2)
    print('walk', W1 // SS, H1 // SS, 'jet', J1 // SS, JH // SS)

    h, w = wa.shape
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = X / w, Y / h
    def sstep(e0, e1, x):
        t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
    arm = sstep(0.42, 0.97, v)
    body = 1 - sstep(0.30, 0.60, v)
    rest = to_cell(wr, wa, CELL_W, CELL_H, wdx, wdy)
    crawl = []
    for i in range(N_CRAWL):
        ph = 2 * np.pi * i / N_CRAWL
        wave = ph - 2 * np.pi * 1.6 * (1 - u)        # wave travels toward the front (+x)
        fx = 2.2 * SS * arm * np.sin(wave)
        fy = -2.6 * SS * arm * np.maximum(0, np.sin(wave + np.pi / 2)) ** 1.5
        fy = fy + 0.7 * SS * body * np.sin(2 * ph)    # body bobs with the stride
        # mantle breathes: small radial scale about its centre (left/top region)
        mcx, mcy = 0.30 * w, 0.30 * h
        mant = (1 - sstep(0.10, 0.30, np.hypot((u - 0.30) * 1.0, (v - 0.30) * 1.3))) * 0.04 * np.sin(ph)
        fx = fx + (X - mcx) * mant
        fy = fy + (Y - mcy) * mant
        r2, a2 = warp(wr, wa, fx, fy)
        crawl.append(to_cell(r2, a2, CELL_W, CELL_H, wdx, wdy))
    h, w = ja.shape
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = X / w, Y / h
    tail = sstep(0.66, 0.0, u) ** 1.3                  # arms trail to the left
    jet = []
    for i in range(N_JET):
        ph = 2 * np.pi * i / N_JET
        fy = 2.4 * SS * tail * np.sin(ph + 2 * np.pi * 1.3 * u)
        fx = 1.6 * SS * tail * np.cos(ph) * 0.6      # arms bunch / spread
        sq = 0.035 * np.sin(ph) * sstep(0.62, 0.9, u)  # mantle squeeze
        fy = fy + (Y - 0.5 * h) * sq
        r2, a2 = warp(jr, ja, fx, fy)
        jet.append(to_cell(r2, a2, CELL_W, CELL_H, jdx, jdy))

    rest_R = rest
    move_R = np.concatenate(crawl + jet, 1)
    flip = lambda c: c[:, ::-1]
    save(rest_R, 'rest_R.png'); save(flip(rest_R), 'rest_L.png')
    save(move_R, 'move_R.png')
    save(np.concatenate([flip(c) for c in crawl + jet], 1), 'move_L.png')
    crawl_in = transition_cells(rest, crawl[0])
    jet_in = transition_cells(rest, jet[0])
    for name, frames in (('crawlIn', crawl_in), ('jetIn', jet_in)):
        save_palette(np.concatenate(frames, 1), name + '_R.png')
        save_palette(np.concatenate([flip(c) for c in frames], 1), name + '_L.png')

    # camouflage: rock beneath each home, relit by the octopus's own relief
    fg = np.asarray(Image.open(os.path.join(REPO, 'images', 'scenery', FG['file'])).convert('RGBA')).astype(np.float32) / 255
    homes = {}
    for key, hm in HOMES.items():
        x0 = hm['fx'] - CELL_W // 2
        y0 = hm['fy'] + FOOT_PAD - CELL_H
        cell = rest_R if hm['face'] == 1 else flip(rest_R)
        rock = fg[y0 - FG['y']:y0 - FG['y'] + CELL_H, x0 - FG['x']:x0 - FG['x'] + CELL_W]
        assert rock.shape[:2] == (CELL_H, CELL_W) and (rock[..., 3][cell[..., 3] > 0.05] > 0.95).mean() > 0.98, key
        rl = lin(rock[..., :3])
        al = cell[..., 3]
        ol = lin(cell[..., :3]).mean(-1)
        olb = ndimage.gaussian_filter(ol * al, 2.5) / (ndimage.gaussian_filter(al, 2.5) + 1e-4)
        rel = (ol - olb) / (olb + 0.02)                     # local relief (papillae, arm edges)
        shade = 1.0 + 0.85 * np.clip(rel, -0.7, 0.7)
        # very soft tonal hint of the body (rim of the mantle and arms slightly darker)
        edge = ndimage.gaussian_filter(al, 1.2)
        shade = shade * (0.86 + 0.14 * edge)
        base = 0.7 * rl + 0.3 * np.dstack([ndimage.gaussian_filter(rl[..., c], 1.5) for c in range(3)])
        hue = lin(cell[..., :3]) / (lin(cell[..., :3]).mean(-1, keepdims=True) + 1e-4)
        tint = 1 + 0.16 * (hue - 1)
        mot = mottle(al.shape, 21 if key == 'A' else 22, 1.6, 0.14)
        camo = base * shade[..., None] * tint * mot[..., None]
        out = np.dstack([srgb(camo), al])
        save(out, 'camo_%s.png' % key)
        homes[key] = {'x': int(x0), 'y': int(y0), 'face': hm['face']}
    man = {'cell_w': CELL_W, 'cell_h': CELL_H, 'crawl': N_CRAWL, 'jet': N_JET, 'enter': 5,
           'files': {'rest_R': 'rest_R.png', 'rest_L': 'rest_L.png', 'move_R': 'move_R.png', 'move_L': 'move_L.png',
                     'crawlIn_R': 'crawlIn_R.png', 'crawlIn_L': 'crawlIn_L.png',
                     'jetIn_R': 'jetIn_R.png', 'jetIn_L': 'jetIn_L.png',
                     'camo_A': 'camo_A.png', 'camo_B': 'camo_B.png'},
           'homes': homes, 'tint_key': 'fg_right',
           'note': 'cells are top-left positioned at 720p; feet line = cell_h - %d; enter sheets have five aligned transition poses' % FOOT_PAD}
    json.dump(man, open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1)
    tot = 0
    for f in sorted(os.listdir(OUT)):
        if f.endswith('.png'):
            im = Image.open(os.path.join(OUT, f)); b = im.size[0] * im.size[1] * 4; tot += b
            print('%-12s %4dx%-3d decoded %6d  file %6d' % (f, im.size[0], im.size[1], b, os.path.getsize(os.path.join(OUT, f))))
    print('total decoded', tot, 'KiB', tot // 1024)

if __name__ == '__main__':
    main()
