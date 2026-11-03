"""Tileable caustic light textures for the sand band (v0.12.0).

Each texture is a horizontally tileable soft bright net (warped Worley F2-F1 ridges),
warm-white on transparent, low alpha, cells flattened toward the horizon (top), faded
in at the top of the band.  The game draws two of them over the sand / lower reef,
drifting in opposite directions so their overlap keeps changing.
Outputs out/caustic_{a,b}.png (day) and out/caustic_{a,b}_tw.png (twilight, ~half alpha).
"""
import os, sys, numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
TW, BAND_Y0, BAND_H = 320, 536, 184
COL = np.array([255, 247, 222], np.float32) / 255

def caustic(seed, cell, peak, warp=0.35, ss=2):
    R = np.random.default_rng(seed)
    W, H = TW * ss, BAND_H * ss
    # cells: x period fixed (TW / cell must be integer); y spacing grows with depth
    nx = max(2, int(round(TW / cell))); cw = TW / nx
    ys = (np.arange(H) + 0.5) / ss
    t = ys / BAND_H                                        # 0 top (far) .. 1 bottom (near)
    ych = cell * (0.45 + 0.55 * t)                         # flatter cells far away
    v = np.cumsum(1.0 / ych) / ss                          # row coordinate in cell units
    xs = (np.arange(W) + 0.5) / ss / cw                    # in cell units, period nx
    X, V = np.meshgrid(xs, v)
    # gentle domain warp from smooth noise that wraps in x (keeps the tile seamless)
    def snoise(sig):
        n = R.normal(0, 1, X.shape)
        n = ndimage.gaussian_filter(n, sig * ss, mode=('nearest', 'wrap'))
        return n / (n.std() + 1e-9)
    wx = snoise(cell * 0.55) + 0.5 * snoise(cell * 0.25)
    wv = snoise(cell * 0.55) + 0.5 * snoise(cell * 0.25)
    X = X + warp * 0.5 * wx
    V = V + warp * 0.5 * wv
    V = V + 3.0
    ny = int(np.ceil(V.max())) + 3
    pts = R.uniform(0.1, 0.9, (ny, nx, 2))
    F1 = np.full(X.shape, 9.0); F2 = np.full(X.shape, 9.0)
    ix = np.floor(X).astype(int); iv = np.floor(V).astype(int)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx = ix + dx; cy = np.clip(iv + dy, 0, ny - 1)
            p = pts[cy, np.mod(cx, nx)]
            d = np.hypot(cx + p[..., 0] - X, (iv + dy) + p[..., 1] - V)
            F2 = np.where(d < F1, F1, np.minimum(F2, d)); F1 = np.minimum(F1, d)
    # v0.13: crisper, higher-contrast net lines (was width 0.11 + 0.12 broad glow)
    ridge = np.exp(-((F2 - F1) / 0.075) ** 2)
    ridge = ridge + 0.05 * np.exp(-((F2 - F1) / 0.25) ** 2)
    # patchy brightness (periodic)
    pat = 0.65 + 0.35 * np.sin(2 * np.pi * (2 * xs[None, :] / nx) + 3 * t[:, None] + R.uniform(0, 6))
    a = ridge * pat
    a = ndimage.gaussian_filter(a, (0.5 * ss, 0.5 * ss), mode=('nearest', 'wrap'))
    # v0.13: short soft fade-in at the band top (was t/0.28 ** 1.5 with a ramp -> read as an ombre)
    u = np.clip(t / 0.12, 0, 1); fade = u * u * (3 - 2 * u)
    a = np.clip(a / np.percentile(a, 99.5), 0, 1) * fade[:, None] * peak
    a = a.reshape(BAND_H, ss, TW, ss).mean(axis=(1, 3))
    return a

def save(a, name, k=1.0):
    rgba = np.dstack([np.broadcast_to(COL * 255, a.shape + (3,)), np.clip(a * k * 255 + 0.5, 0, 255)]).astype(np.uint8)
    rgba[rgba[..., 3] < 2] = 0
    Image.fromarray(rgba, 'RGBA').save(os.path.join(OUT, name), optimize=True)

def main():
    os.makedirs(OUT, exist_ok=True)
    A = caustic(7, 40.0, 0.30); B = caustic(19, 27.0, 0.11, warp=0.45)
    for nm, a in (('caustic_a', A), ('caustic_b', B)):
        save(a, nm + '.png'); save(a, nm + '_tw.png', 0.5)
    return dict(tile_w=TW, y=BAND_Y0, h=BAND_H)

if __name__ == '__main__':
    print(main())
