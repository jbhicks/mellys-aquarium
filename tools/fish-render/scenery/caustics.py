"""Tileable caustic DAPPLE textures for the sand band (v0.25.15 production).

WHY THIS EXISTS. The v0.12/v0.13 textures were sharp Worley F2-F1 ridges: on
screen they form ONE connected polygonal web (measured: at visible alpha the
brightest component spans 100% of the 4-tile-wide band, coverage 26.7%) that
reads as a wire net, and their bottoms held full alpha into the last row, so
the band end-cut mid-cell as a hard clipped line at the screen bottom. The
orchestrator-approved correction (2026-11-14, promoted v0.25.15): soft dapple
ISLANDS (broken by a low-frequency patchiness mask), perspective widening of
cells toward the near sand, a broad ridge-free second layer (no crossing
knots), a complete bottom taper, and exact horizontal seamlessness. NOT just
lower opacity on the same net: geometry, scale and coverage all change.

Design (all periodic in x by construction):
  * ground-space Worley lattice whose cell pitch grows with depth (per depth
    band an integer number of cells per tile, TW/n px each, so every row
    wraps seamlessly): 27 px far -> 80 px near, squarish cells;
  * wide soft ridge core (0.17) + broad halo, depth-blurred (sharper far);
  * patchiness mask: octaves of FFT-smoothed periodic noise, blob scale
    growing with depth, powering dapple ON/OFF (islands, not a net);
  * layer A = masked ridges; layer B = ridge-free diffuse glow field;
  * smoothstep fade-in at the band top AND taper to zero over the last rows
    (the seabed law: painted light must die before the band bottom, never
    be cut there).
Outputs out/caustic_{a,b}.png (day) and out/caustic_{a,b}_tw.png (twilight,
half alpha) -- or --out DIR for staged builds; the promoted bytes live in
images/scenery and are judged by caustics_gate.py. --all additionally writes
the VERIFY-21 alternate pattern sheets caustic_{a2,a3,b2,b3}.png (day bucket
only, fixed seeds 31/32 net + 52/53 glow) so those bytes are reproducible
from this script. The game draws two of them
over the sand / lower reef, drifting in opposite directions. NOTE (2026-11-14
review): sand_floor.png itself carries a faint STATIC baked worley mesh
(build_scene.py build_floor TR term); that contribution is separate art and
stays untouched here.
"""
import argparse
import os
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
TW, BAND_Y0, BAND_H = 320, 536, 184
COL = np.array([255, 247, 222], np.float32) / 255
SS = 2  # supersample

# depth bands: (t_end, integer cells across the tile). Pitch = TW/cells px:
# 26.7 -> 80 px from far to near (perspective widening toward the viewer).
BANDS = [(0.16, 12), (0.34, 10), (0.52, 8), (0.70, 6), (0.86, 5), (1.01, 4)]


def _smoothstep(x):
    u = np.clip(x, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def pnoise(R, shape, sig):
    """Periodic (FFT-smoothed) Gaussian noise: zero-mean, unit-std, seamless."""
    n = R.standard_normal(shape)
    fy = np.fft.fftfreq(shape[0])[:, None]
    fx = np.fft.rfftfreq(shape[1])[None, :]  # rfft2 spectrum width
    k = np.exp(-2 * (np.pi * fy * sig[0]) ** 2 - 2 * (np.pi * fx * sig[1]) ** 2)
    out = np.fft.irfft2(np.fft.rfft2(n) * k, shape)
    out = out - out.mean()
    return out / (out.std() + 1e-9)


def _f2f1(X, V, nx, ny, pts):
    F1 = np.full(X.shape, 9.0)
    F2 = np.full(X.shape, 9.0)
    ix = np.floor(X).astype(int)
    iv = np.floor(V).astype(int)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx = ix + dx
            cy = np.clip(iv + dy, 0, ny - 1)
            p = pts[cy, np.mod(cx, nx)]
            d = np.hypot(cx + p[..., 0] - X, (iv + dy) + p[..., 1] - V)
            F2 = np.where(d < F1, F1, np.minimum(F2, d))
            F1 = np.minimum(F1, d)
    return F1, F2


def dapple_field(seed, peak, mode, warp=0.35):
    """mode 'net' = patch-masked ridges (layer A); 'glow' = diffuse field (B)."""
    R = np.random.default_rng(seed)
    W, H = TW * SS, BAND_H * SS
    ys = (np.arange(H) + 0.5) / SS
    t = ys / BAND_H  # 0 far (top) .. 1 near (bottom)
    # top fade-in (kept law) + bottom taper to ZERO over last ~30 %
    fade_top = _smoothstep(t / 0.12)
    fade_bot = _smoothstep((1.0 - t) / 0.30)
    fade = fade_top * fade_bot

    # shared seamless warp field
    wx = pnoise(R, (H, W), (12 * SS, 12 * SS)) + 0.5 * pnoise(R, (H, W), (26 * SS, 26 * SS))
    wv = pnoise(R, (H, W), (10 * SS, 10 * SS)) + 0.5 * pnoise(R, (H, W), (26 * SS, 26 * SS))

    # patchiness mask: blob scale grows with depth; islands switch light truly
    # ON/OFF (no floor - a 15 % "always on" ghost strand IS the spanning net).
    # Per-seed quantile normalization over the visible band prevents low-freq
    # noise variance from collapsing alternate seeds to sparse dots.
    far_m = pnoise(R, (H, W), (16 * SS, 22 * SS))
    near_m = pnoise(R, (H, W), (34 * SS, 44 * SS))
    mid_m = pnoise(R, (H, W), (22 * SS, 30 * SS))
    tt = np.clip(t, 0, 1)[:, None]
    mm = (1 - tt) * far_m + tt * near_m + 0.5 * mid_m
    mm = (mm - mm.mean()) / (mm.std() + 1e-9)
    active = fade > 0.25
    q_lo = np.percentile(mm[active], 65.0)
    q_hi = np.percentile(mm[active], 91.0)
    mask = np.clip((mm - q_lo) / max(q_hi - q_lo, 1e-6), 0.0, 1.0)

    if mode == 'net':
        ridge = np.zeros((H, W), np.float64)
        # C1 smoothstep partition of unity across BANDS depth boundaries so
        # perspective cell-pitch steps never leave horizontal seam lines.
        half_blend = 0.055
        steps = [_smoothstep((t - (b[0] - half_blend)) / (2.0 * half_blend))
                 for b in BANDS[:-1]]
        for i, (_, n) in enumerate(BANDS):
            if i == 0:
                w_band = 1.0 - steps[0]
            elif i == len(BANDS) - 1:
                w_band = steps[i - 1]
            else:
                w_band = steps[i - 1] - steps[i]
            rows = np.where(w_band > 1e-6)[0]
            if not len(rows):
                continue
            g = TW / n  # ground cell px at this depth
            v = ys[rows] / g  # cell units
            xs = (np.arange(W) + 0.5) / (g * SS)
            Xb = xs[None, :] + warp * 0.5 * wx[rows]
            Vb = v[:, None] + warp * 0.5 * wv[rows] + 3.0
            ny = int(np.ceil(Vb.max())) + 3
            pts = R.uniform(0.1, 0.9, (ny, n, 2))
            F1, F2 = _f2f1(Xb, Vb, n, ny, pts)
            # wide soft core + broad halo: bright thread in a pool, not a wire
            r_band = np.exp(-((F2 - F1) / 0.17) ** 2) + 0.30 * np.exp(-((F2 - F1) / 0.34) ** 2)
            ridge[rows] += w_band[rows, None] * r_band
        a = ridge * mask  # no floor: outside the islands there is NO light
    else:
        a = (mask ** 1.5).astype(np.float64)  # ridge-free diffuse glow only

    # depth blur: far rows crisper, near rows softer (light pools spread near)
    far_blur = ndimage.gaussian_filter(a, (0.6 * SS, 0.6 * SS), mode=('nearest', 'wrap'))
    near_blur = ndimage.gaussian_filter(a, (1.8 * SS, 1.2 * SS), mode=('nearest', 'wrap'))
    s = np.clip(t, 0, 1)[:, None] ** 1.2
    a = far_blur * (1 - s) + near_blur * s

    a = np.clip(a / max(np.percentile(a, 99.3), 1e-9), 0, 1) * fade[:, None] * peak
    return a.reshape(BAND_H, SS, TW, SS).mean(axis=(1, 3))


def save(a, out_dir, name, k=1.0):
    rgba = np.dstack([np.broadcast_to(COL * 255, a.shape + (3,)),
                      np.clip(a * k * 255 + 0.5, 0, 255)]).astype(np.uint8)
    rgba[rgba[..., 3] < 2] = 0
    Image.fromarray(rgba, 'RGBA').save(os.path.join(out_dir, name), optimize=True)


# VERIFY-21 alternate pattern sheets (signed 2026-11-26): same law, other
# seeds; day bucket only (twilight keeps its single _tw sheet).
EXTRA_SHEETS = (('caustic_a2', 31, 0.230, 'net'), ('caustic_a3', 32, 0.230, 'net'),
                ('caustic_b2', 52, 0.060, 'glow'), ('caustic_b3', 53, 0.060, 'glow'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(HERE, 'out'))
    ap.add_argument('--all', action='store_true',
                    help='also write the VERIFY-21 alternate sheets caustic_{a2,a3,b2,b3}.png')
    ap.add_argument('--extra-only', action='store_true',
                    help='write only the VERIFY-21 alternate sheets caustic_{a2,a3,b2,b3}.png '
                         '(leaves G5 pixel-pinned caustic_{a,b} + _tw untouched)')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    if not args.extra_only:
        A = dapple_field(23, 0.230, 'net')
        B = dapple_field(51, 0.060, 'glow')
        for nm, a in (('caustic_a', A), ('caustic_b', B)):
            save(a, args.out, nm + '.png')
            save(a, args.out, nm + '_tw.png', 0.5)
        print('wrote caustic_a/b + _tw to', args.out)
    if args.all or args.extra_only:
        for nm, seed, peak, mode in EXTRA_SHEETS:
            save(dapple_field(seed, peak, mode), args.out, nm + '.png')
        print('wrote caustic_a2/a3/b2/b3 to', args.out)
    return dict(tile_w=TW, y=BAND_Y0, h=BAND_H)


if __name__ == '__main__':
    main()
