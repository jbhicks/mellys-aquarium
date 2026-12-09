"""Reef rock v3 (v0.8.2): geological structure + overgrowth instead of
'blob with noise'.

Reference observations (Hanauma Bay / Kona snorkel photos & guides):
- Shallow Hawaiian reef rock is mostly old limestone / lava framework almost
  completely covered by life: turf-algae fuzz (olive-brown) on lit tops,
  continuous sheets of crustose coralline algae (pink-mauve, chalky, lumpy)
  on faces, darker red/purple coralline and bare dark rock in shade.
- Structure is layered: lava shelves and eroded ledges, fractured planes with
  straight-ish breaks, overhangs and undercuts with deep shadow beneath.
- Strong value structure from top light: bright tops, mid faces, dark
  undersides; overall low contrast and blue-shifted by water.
- Sand pools in crevices and on flat shelves; a few deep holes/crevices
  (home to small glass anemones), not uniform pock marks.
"""
import math
import numpy as np
from scipy import ndimage
from scenecore import Elem, smoothstep, mix, fbm, value_noise, hash2, warp, rng, worley
from elements import L, lerp3, up_facing

def worley_c(X, Y, cell, seed=0, jit=0.9):
    """Nearest feature point: (F1, F2, dx, dy, id) - dx, dy offset to the
    point (units of X), so each cell can carry its own tilted plane."""
    gx = X / cell; gy = Y / cell
    i0 = np.floor(gx).astype(np.int64); j0 = np.floor(gy).astype(np.int64)
    F1 = np.full(X.shape, 9.0, np.float64); F2 = np.full(X.shape, 9.0, np.float64)
    DX = np.zeros(X.shape, np.float64); DY = np.zeros(X.shape, np.float64)
    ID = np.zeros(X.shape, np.int64)
    use_lut = False
    if X.size > 0:
        imin, imax = int(i0.min()) - 1, int(i0.max()) + 1
        jmin, jmax = int(j0.min()) - 1, int(j0.max()) + 1
        ni, nj = imax - imin + 1, jmax - jmin + 1
        use_lut = ni * nj * 4 < X.size * 9
    if use_lut:
        ii_g = np.arange(imin, imax + 1, dtype=np.int64)[None, :]
        jj_g = np.arange(jmin, jmax + 1, dtype=np.int64)[:, None]
        CX = ii_g + 0.5 + jit * (hash2(ii_g, jj_g, seed) - 0.5)
        CY = jj_g + 0.5 + jit * (hash2(ii_g, jj_g, seed + 1) - 0.5)
        CID = ii_g * 73856093 + jj_g * 19349663
        bi = i0 - imin; bj = j0 - jmin
        for di in (-1, 0, 1):
            ii_idx = bi + di
            for dj in (-1, 0, 1):
                jj_idx = bj + dj
                ddx = gx - CX[jj_idx, ii_idx]
                ddy = gy - CY[jj_idx, ii_idx]
                d = np.hypot(ddx, ddy)
                closer = d < F1
                np.minimum(F2, d, out=F2)
                np.copyto(F2, F1, where=closer)
                np.copyto(DX, ddx, where=closer)
                np.copyto(DY, ddy, where=closer)
                np.copyto(ID, CID[jj_idx, ii_idx], where=closer)
                np.copyto(F1, d, where=closer)
    else:
        for di in (-1, 0, 1):
            ii = i0 + di
            for dj in (-1, 0, 1):
                jj = j0 + dj
                ddx = gx - (ii + 0.5 + jit * (hash2(ii, jj, seed) - 0.5))
                ddy = gy - (jj + 0.5 + jit * (hash2(ii, jj, seed + 1) - 0.5))
                d = np.hypot(ddx, ddy)
                closer = d < F1
                np.minimum(F2, d, out=F2)
                np.copyto(F2, F1, where=closer)
                np.copyto(DX, ddx, where=closer)
                np.copyto(DY, ddy, where=closer)
                np.copyto(ID, ii * 73856093 + jj * 19349663, where=closer)
                np.copyto(F1, d, where=closer)
    return F1 * cell, F2 * cell, DX * cell, DY * cell, ID

def _hid(ID, seed):
    return hash2(ID & 0xFFFF, (ID >> 16) & 0xFFFF, seed)

def _angular_profile(R, x0, x1, ymean, jit, n, step_p=0.3):
    """Piecewise-linear edge with occasional fracture steps."""
    xs = np.linspace(x0, x1, n)
    ys = ymean + R.uniform(-jit, jit, n)
    for i in range(1, n):
        if R.uniform() < step_p:
            ys[i:] += R.uniform(-jit, jit) * 0.8
    return xs, ys

def shelves_shape(e, R, shelves):
    """shelves: list of dict(x0, x1, top, bot, z0, depth, jit, slant).  Returns
    (A, Z, D, K): alpha, height, inside-distance (px), shelf index."""
    X, Y = e.X, e.Y
    A = np.zeros(e.shape, np.float32); Z = np.full(e.shape, -1e3, np.float32)
    D = np.zeros(e.shape, np.float32); K = np.full(e.shape, -1, np.int32)
    for k, s in enumerate(shelves):
        w = s['x1'] - s['x0']; hh = s['bot'] - s['top']
        n = max(5, int(w / max(14.0, hh * 0.4)))
        tx, ty = _angular_profile(R, s['x0'], s['x1'], s['top'], s['jit'], n)
        bx, by = _angular_profile(R, s['x0'], s['x1'], s['bot'], s['jit'] * 0.6, n, 0.15)
        Xw, Yw = warp(X, Y, min(6.0, hh * 0.08), 1 / 40.0, int(R.integers(1e6)))
        top = np.interp(Xw, tx, ty) - hh * 0.18 * fbm(Xw, Xw * 0 + k * 50, 1 / max(10.0, hh * 0.45), 2, k + 11)
        bot = np.interp(Xw, bx, by)
        # chipped edge: small angular steps along the outline
        F1, F2, dx, dy, ID = worley_c(Xw, Yw, max(5.0, hh * 0.12), int(R.integers(1e6)))
        chip = (_hid(ID, 3) - 0.5) * max(2.0, hh * 0.07)
        sl = s.get('slant', 0.35)
        rel = np.clip((Yw - s['top']) / max(hh, 1), 0, 1)
        xl = s['x0'] + sl * hh * (1 - rel) * 0.5 + chip
        xr = s['x1'] - sl * hh * (1 - rel) * 0.5 + chip
        d = np.minimum.reduce([Yw - top + chip, bot - Yw, Xw - xl, xr - Xw])
        a = np.clip(d * e.ss + 0.5, 0, 1)
        bev = max(3.0, hh * 0.45)
        z = s['z0'] + s['depth'] * np.clip(d / bev, 0, 1) ** 0.5
        win = (a > 0.01) & (z > Z)
        A = np.maximum(A, a)
        Z = np.where(win, z, Z); D = np.where(win, d, D); K = np.where(win, k, K)
    Z = np.where(A > 0.01, Z, 0)
    return A, Z, D, K

def overgrow(e, A, Z, D, seed, crust=0.55, turf=0.5, scale=60.0, crevices=()):
    """Facets, fractures, overgrowth colour driven by orientation/exposure."""
    X, Y = e.X, e.Y
    R = rng(seed)
    z = Z.copy()
    # fracture facets: each large cell a slightly tilted plane (creases between)
    F1, F2, dx, dy, ID = worley_c(X, Y, scale * 0.5, seed + 1)
    gxs = (_hid(ID, 5) - 0.5) * 0.28; gys = (_hid(ID, 6) - 0.5) * 0.28
    z = z + (gxs * dx + gys * dy) * smoothstep(0, 4, D)
    crack = smoothstep(1.2, 0.0, F2 - F1) * smoothstep(0.4, 0.7, fbm(X, Y, 1 / 30, 2, seed + 2))
    z = z - 0.6 * crack
    z = ndimage.gaussian_filter(z, 0.8 * e.ss) * (A > 0) + z * 0
    # broad lumpy relief (overgrowth), low amplitude, no uniform pocks
    z = z + 1.6 * (fbm(X, Y, 1 / 14, 3, seed + 3) - 0.5) + 0.5 * (fbm(X, Y, 1 / 4, 2, seed + 4) - 0.5)
    # crevices / holes (few, deep)
    hole = np.zeros(e.shape, np.float32)
    for cx, cy, rx, ry in crevices:
        q = 1 - ((X - cx) / rx) ** 2 - ((Y - cy) / ry) ** 2
        q = q + 0.9 * (fbm(X * 0.6, Y * 1.4, 1 / max(rx * 0.45, 2), 3, seed + 9) - 0.5)
        hole = np.maximum(hole, smoothstep(0.0, 0.5, q))
    z = z - hole * 6
    up = up_facing(z, e.ss, smooth=2.0)
    face = 1 - np.abs(up)
    under = smoothstep(-0.15, -0.6, up)
    zb = ndimage.gaussian_filter(z, 4 * e.ss)
    cav = np.clip(zb - z, 0, 6)
    # base rock: brownish limestone over dark lava, low-contrast variation
    t = fbm(X, Y, 1 / 70, 3, seed + 10)
    alb = lerp3(L('#6c6256'), L('#5a554e'), smoothstep(0.35, 0.7, t))
    alb = alb * (0.93 + 0.14 * fbm(X, Y, 1 / 9, 2, seed + 11))[..., None]
    # crustose coralline: continuous sheets on faces, chalky pink-mauve, lumpy
    cn = fbm(X, Y, 1 / 32, 4, seed + 20) + 0.1 * face - 0.18 * smoothstep(0.3, 0.8, up)
    thr = 0.71 - 0.2 * crust
    cm = smoothstep(thr - 0.03, thr + 0.03, cn)
    hue = fbm(X, Y, 1 / 60, 2, seed + 21)
    ccol = lerp3(L('#b8909a'), L('#a88494'), hue)
    ccol = mix(ccol, L('#c8a0a8'), smoothstep(0.55, 0.8, fbm(X, Y, 1 / 20, 2, seed + 22)) * 0.6)
    ccol = ccol * (0.9 + 0.15 * fbm(X, Y, 1 / 3, 2, seed + 23))[..., None]
    rim = smoothstep(thr - 0.03, thr + 0.0, cn) * smoothstep(thr + 0.05, thr + 0.0, cn)
    ccol = mix(ccol, L('#e0c8cc'), rim * 0.5)                       # pale growing margins
    G1, _, _ = worley(X, Y, 3.2, seed + 24)
    lump = smoothstep(1.6, 0.0, G1)
    z = z + cm * (0.8 + 1.4 * lump)
    ccol = ccol * (0.88 + 0.22 * lump)[..., None]
    alb = mix(alb, ccol, cm * 0.92)
    # shade-loving dark red/purple coralline + bare dark rock under ledges
    alb = mix(alb, L('#5e4a4e') * (0.8 + 0.3 * hue)[..., None], under * 0.45)
    # turf algae fuzz on lit, upward surfaces (olive-brown, fine streaky texture)
    tn = fbm(X, Y, 1 / 28, 3, seed + 30)
    tm = smoothstep(0.05, 0.55, up) * smoothstep(0.35 - 0.25 * turf, 0.6 - 0.25 * turf, tn) * (1 - 0.6 * cm)
    fuzz = value_noise(X * 1.0, Y * 0.35, 1 / 0.7, seed + 31)
    tcol = lerp3(L('#6a6a3c'), L('#7e8448'), fbm(X, Y, 1 / 12, 2, seed + 32)) * (0.85 + 0.3 * fuzz)[..., None]
    alb = mix(alb, tcol, tm * 0.9)
    # green turf patches here and there
    gm = smoothstep(0.62, 0.72, fbm(X, Y, 1 / 22, 2, seed + 33)) * smoothstep(-0.1, 0.4, up)
    alb = mix(alb, L('#5e7a3c') * (0.85 + 0.3 * fuzz)[..., None], gm * 0.7)
    # sand pooled on flat tops and in hollows
    sm = smoothstep(0.6, 0.9, up) * smoothstep(0.3, 0.55, fbm(X, Y, 1 / 16, 2, seed + 40) + cav * 0.08)
    sm = np.maximum(sm, smoothstep(1.0, 3.0, cav) * smoothstep(0.2, 0.6, up))
    scol = L('#cbbd98') * (0.85 + 0.25 * value_noise(X, Y, 1 / 0.8, seed + 41))[..., None]
    alb = mix(alb, scol, sm * 0.85)
    z = z + sm * 0.5
    # fine grain: turf/crust granularity and micro relief
    gr = value_noise(X, Y, 1 / 1.1, seed + 60)
    alb = alb * (0.88 + 0.24 * gr)[..., None]
    z = z + 0.45 * fbm(X, Y, 1 / 1.6, 2, seed + 61)
    # crevice interiors: dark
    alb = mix(alb, L('#241c18'), smoothstep(0.1, 0.95, hole) * 0.92)
    # fuzzy organic silhouette on lit top edges (turf fringe)
    edge = smoothstep(0.0, 2.0, D)
    fr = value_noise(X, Y * 0.5, 1 / 0.8, seed + 50)
    A = A * (1 - (1 - edge) * (up > 0.2) * (1 - fr) * 0.8)
    e.put(A, z, alb, ks=np.full(e.shape, 0.04, np.float32), sh=np.full(e.shape, 10, np.float32))
    e.nsmooth = 0.6
    return e

def reef_rock(w, h, ss, seed, crust=0.55, turf=0.5, n=3, overhang=0.5, crevices=(), wide=False):
    """Layered reef/lava outcrop: stacked fractured shelves, upper ones set
    forward over undercuts, sitting on the sand at the element's bottom."""
    R = rng(seed)
    e = Elem(w, h, ss)
    shelves = []
    top_base = h * R.uniform(0.08, 0.16)
    ys = np.linspace(h, top_base, n + 1)
    for k in range(n):
        gap = ys[k] - ys[k + 1]
        bot = ys[k] + (4 if k == 0 else gap * R.uniform(0.25, 0.45)); top = ys[k + 1] + R.uniform(-0.05, 0.05) * h
        hh = bot - top
        if k == 0:
            x0, x1 = w * R.uniform(0.02, 0.08), w * R.uniform(0.92, 0.98)
        else:
            prev = shelves[-1]; pw = prev['x1'] - prev['x0']
            cw = pw * R.uniform(0.6, 0.85)
            shift = R.uniform(-0.25, 0.25) * pw
            c = (prev['x0'] + prev['x1']) / 2 + shift
            x0, x1 = max(1, c - cw / 2), min(w - 1, c + cw / 2)
            if R.uniform() < overhang:
                # wider than the gap below on one side: an overhang
                if R.uniform() < 0.5: x0 = max(1, x0 - pw * 0.12)
                else: x1 = min(w - 1, x1 + pw * 0.12)
        shelves.append(dict(x0=x0, x1=x1, top=top, bot=bot, z0=k * hh * 0.35 + (k > 0) * 3,
                            depth=hh * 0.45, jit=hh * 0.2, slant=R.uniform(0.5, 1.1)))
    A, Z, D, K = shelves_shape(e, R, shelves)
    X = e.X
    Z = Z + h * 0.25 * np.sqrt(np.clip(1 - ((X - w / 2) / (w * 0.55)) ** 2, 0, 1)) * (A > 0)
    e = overgrow(e, A, Z, D, seed + 100, crust, turf, scale=min(w, h) * 0.7, crevices=crevices)
    e.is_rock = 1.0
    return e

def reef_ledge(w, h, ss, seed, crust=0.6, turf=0.5, crevices=()):
    """Wide eroded ledge with a deep undercut at its left end."""
    R = rng(seed)
    e = Elem(w, h, ss)
    shelves = [
        dict(x0=w * 0.18, x1=w * 1.02, top=h * 0.55, bot=h + 4, z0=0, depth=h * 0.18, jit=h * 0.1, slant=0.4),
        dict(x0=w * 0.02, x1=w * 1.02, top=h * 0.14, bot=h * 0.64, z0=h * 0.2, depth=h * 0.22, jit=h * 0.12, slant=0.5),
        dict(x0=w * 0.3, x1=w * 0.95, top=h * 0.03, bot=h * 0.32, z0=h * 0.34, depth=h * 0.14, jit=h * 0.08, slant=0.6),
    ]
    A, Z, D, K = shelves_shape(e, R, shelves)
    return overgrow(e, A, Z, D, seed + 100, crust, turf, scale=h * 0.8, crevices=crevices)
