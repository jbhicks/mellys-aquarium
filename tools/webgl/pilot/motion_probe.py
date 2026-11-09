#!/usr/bin/env python3
"""Phase-10 movement realism probe (SILHOUETTE pass - deprecated for wave
metrics; see motion3d_probe.js for the authoritative measurement).

A broadside/oblique silhouette cannot recover the lateral traveling wave: the
fish bends in a plane nearly edge-on to the lens, so vertical column centroids
measure heave/pitch/fin-envelope, not the wave (verified: dorsal and ventral
contours gave contradictory "directions", and the 3D mesh measurement below
agrees exactly with the shader math). What this probe still validly checks:
distinct frames per phase, coverage sweep, and runtime-cell shape fingerprint.

  A_tail / L      0.05 - 0.12     tail-tip amplitude, body lengths
  lambda / L      0.8  - 1.3      wavelength, body lengths
  head  ratio     < 0.25          A(s=0.1)/A(s=1.0): heads stay stiff
  wave direction  head -> tail    phase slope sign
  c_wave / U      1.05 - 1.6      wave must outrun the fish (thrust)
  St = f A / U    0.25 - 0.4      the efficient-foiling window

usage: python motion_probe.py --shots <dir> [--prefix B-pilot-tang3-f]
        --frames 12 --fps 8 --speed 48 --cell-w 110

--fps: channel playback frames/sec for this species (main.brs SPECIES fps)
--speed: px/s at 720p (midpoint of the species speed range)
--cell-w: runtime cell width px (make_sheets TARGET_W yellow_tang)
"""
import argparse, os
import numpy as np
from PIL import Image


def load_masks(shots, prefix, frames):
    m = []
    for k in range(frames):
        a = np.asarray(Image.open(os.path.join(shots, f'{prefix}{k}.png').replace('\\', '/')).convert('RGBA'))
        m.append(a[..., 3] > 8)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--shots', required=True)
    ap.add_argument('--prefix', default='B-pilot-tang3-f')
    ap.add_argument('--frames', type=int, default=12)
    ap.add_argument('--fps', type=float, default=8.0)          # frame swaps/s
    ap.add_argument('--speed', type=float, default=48.0)       # 720p px/s (near bucket)
    ap.add_argument('--cell-w', type=int, default=110)         # runtime cell width px
    ap.add_argument('--sin', type=float, default=1.0)          # sin(oblique yaw): true amp = projected/sin
    a = ap.parse_args()

    masks = load_masks(a.shots, a.prefix, a.frames)
    H, W = masks[0].shape
    union = np.logical_or.reduce(masks)
    ys, xs = np.where(union)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    Lpx = x1 - x0 + 1
    # columns: skip 2% at each end (snout/tip noise)
    cx = np.arange(int(x0 + 0.02 * Lpx), int(x1 - 0.02 * Lpx))
    # differential midline: per-column alpha centroid, minus its cycle mean
    cen = np.zeros((a.frames, len(cx)))
    for k in range(a.frames):
        mk = masks[k]
        for j, x in enumerate(cx):
            col = np.nonzero(mk[y0:y1 + 1, x])[0]
            cen[k, j] = col.mean() if len(col) else np.nan
    base = np.nanmean(cen, axis=0)
    d = cen - base[None, :]                     # lateral excursion, +down px
    valid = np.isfinite(d).all(axis=0)
    d, cx = d[:, valid], cx[valid]
    # s: 0 at nose (+x is right-facing), 1 at tail
    s = (x1 - cx) / Lpx
    # remove uniform heave/pitch translation: the shader wave is ~zero for
    # s<0.16, so the head band's in-phase motion is body heave, not swimming
    head_cols = s < 0.18
    d = d - d[:, head_cols].mean(axis=1, keepdims=True)

    # traveling-wave fit per column: d(t) = A sin(wt + phi), t = frame index
    t = np.arange(a.frames)
    w = 2 * np.pi / a.frames
    S, Cs = np.sin(w * t), np.cos(w * t)
    M = np.stack([S, Cs], axis=1)
    coef, *_ = np.linalg.lstsq(M, d, rcond=None)     # (2, ncols)
    amp = np.hypot(coef[0], coef[1])
    phi = np.unwrap(np.arctan2(coef[1], coef[0]))    # rad, order along x (head at high x? s axis)
    fit = M @ coef
    resid = d - fit
    r2 = 1 - resid.var(axis=0) / np.maximum(d.var(axis=0), 1e-9)

    # ---- kinematics -> body units ----
    # oblique view: image x = body axis foreshortened by cos(d); wave lateral
    # projects by sin(d). measured A/L_img = tan(d) * A_true/L_true.
    tan_obl = (a.sin / np.sqrt(1 - a.sin ** 2)) if 0 < a.sin < 1 else 1.0
    scale = a.cell_w / Lpx                          # capture px -> runtime px
    A_BL = amp * scale / a.cell_w / tan_obl        # TRUE amplitude in body lengths, per s
    s_or = np.argsort(s); ss, AOr, phOr = s[s_or], A_BL[s_or], phi[s_or]
    def at(sv):                                    # amp at s value
        return float(np.interp(sv, ss, AOr))
    A_tail = float(np.nanmax(AOr[ss > 0.85]))
    head_ratio = at(0.1) / max(A_tail, 1e-9)
    # wavelength & direction: the body spans 0.8 wave cycles, so total phase
    # difference exceeds pi and a linear unwrap chain can flip sign.
    # direction: circular MEAN phase of two narrow bands (unambiguous there);
    # wavelength: unwrap only within the tail band (adjacent columns: fine).
    def circmean_phase(mask):
        m = mask & np.isfinite(phi)
        return np.angle(np.exp(1j * phi[m]).mean())
    mid = (s > 0.35) & (s < 0.6)
    ped = (s > 0.72) & (s < 0.9) & (amp > 0.25 * A_tail)
    dphi = (circmean_phase(mid) - circmean_phase(ped) + np.pi) % (2 * np.pi) - np.pi
    wave_to_tail = dphi > 0.4          # midbody LEADS the peduncle -> wave runs to tail
    band = (ss > 0.6) & (ss < 0.95) & (AOr > 0.25 * A_tail)
    k_s = np.polyfit(ss[band], np.unwrap(phOr[band]), 1)[0] if band.sum() > 40 else 0.0
    lam_BL = 2 * np.pi / abs(k_s) if abs(k_s) > 1e-6 else np.inf

    # ---- fluid dynamics ----
    f = a.fps / a.frames                           # beat cycles/s (full cycle = 12 frames)
    U = a.speed                                    # 720p px/s
    L_run = float(a.cell_w)                        # runtime px body length
    A_tail_px = A_tail * L_run
    St = f * A_tail_px / U
    c_over_U = f * lam_BL * L_run / U

    # ---- loop continuity: is the final->first frame step a real frame? ----
    # tail band only: fin membrane ripple completes 3.4 beats/cycle and its
    # wrap would false-flag the whole-body step metric
    tail_cols = s > 0.8
    steps = np.linalg.norm(np.diff(np.r_[d[:, tail_cols], d[:1, tail_cols]], axis=0), axis=1)
    loop_ok = steps[-1] <= 1.35 * np.median(steps[:-1])

    print(f"cycle: {a.frames} frames @ {a.fps} swaps/s -> beat {f:.2f} Hz, U {U} px/s, L {L_run:.0f} px")
    print(f"union silhouette: {Lpx}x{y1-y0+1} capture px ({Lpx*scale/Lpx:.2f} -> {a.cell_w}px runtime)")
    print()
    print(f"{'metric':28s} {'measured':>12s}   real-fish window   verdict")
    rows = [
        ('tail amplitude A/L', f"{A_tail:.3f}", '0.05 - 0.12', 0.05 <= A_tail <= 0.12),
        ('wavelength lambda/L', f"{lam_BL:.2f}", '0.8  - 1.3',  0.8 <= lam_BL <= 1.3),
        ('head stiffness A(.1)/A(1)', f"{head_ratio:.2f}", '< 0.25', head_ratio < 0.25),
        ('wave travels head->tail', str(wave_to_tail), 'True', bool(wave_to_tail)),
        ('wave purity R2 (median)', f"{np.nanmedian(r2):.2f}", '> 0.8', np.nanmedian(r2) > 0.8),
        ('c_wave / U', f"{c_over_U:.2f}", '1.05 - 1.6', 1.05 <= c_over_U <= 1.6),
        ('Strouhal number St', f"{St:.2f}", '0.25 - 0.4', 0.25 <= St <= 0.4),
        (f'loop step {a.frames-1}->0', 'ok' if loop_ok else 'POP', 'smooth', bool(loop_ok)),
    ]
    for name, val, win, ok in rows:
        print(f"{name:28s} {val:>12s}   {win:10s}   {'PASS' if ok else 'CHECK'}")
    prof = [f"{sv:.1f}:{float(np.interp(sv, ss, AOr)):.3f}" for sv in np.arange(0.1, 1.01, 0.1)]
    print("\namplitude profile A(s)/L:", '  '.join(prof))
    exp = np.polyfit(np.log(np.clip(ss[ss > 0.15], 1e-3, 1)), np.log(np.clip(AOr[ss > 0.15], 1e-6, None)), 1)
    print(f"amp growth exponent ~ {exp[0]:.1f}  (shader uses 2.2)")


if __name__ == '__main__':
    main()
