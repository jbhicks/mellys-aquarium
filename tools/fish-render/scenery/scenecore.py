"""
scenecore.py - 2.5D procedural reef scenery renderer (numpy/scipy/Pillow).

Same idea as fishcore: every element is generated as a supersampled
height field (z, toward the viewer, in output pixels) + albedo + material
maps.  Elements are composited painter-style into a LAYER (normals are taken
per element so they never smear across element boundaries).  A layer is then
lit once:

  * sun from above (slightly from the left/front), wrapped Lambert
  * hemisphere water ambient: blue-ish from above, warm sand bounce from below
  * per-element cavity AO + layer "sky visibility" (stuff above you in the same
    layer blocks downwelling light -> dark undersides, overhangs, thickets)
  * soft wet specular
  * water: per-pixel distance fog toward the actual in-game water colour at
    that screen row, with red absorbed faster than green/blue
  * box-downsample premultiplied -> straight-alpha sRGB PNG

Coordinates: screen pixels, x right, y DOWN.  Height z points at the viewer.
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from fishcore import (smoothstep, srgb_to_lin, lin_to_srgb, hexcol, mix, catmull_rom,
                      hash2, value_noise, fbm)

# ----------------------------------------------------------------- noise
def ridged(X, Y, freq, octaves=4, seed=0):
    s, amp, tot = 0, 1.0, 0
    for o in range(octaves):
        n = value_noise(X, Y, freq * 2 ** o, seed + o)
        s = s + amp * (1 - np.abs(2 * n - 1)) ** 2
        tot += amp; amp *= 0.5
    return s / tot

def worley(X, Y, cell, seed=0, jit=0.9):
    """F1, F2 distances (in units of X/Y) and cell random value."""
    gx = X / cell; gy = Y / cell
    i0 = np.floor(gx).astype(np.int64); j0 = np.floor(gy).astype(np.int64)
    F1 = np.full(X.shape, 9.0, np.float64); F2 = np.full(X.shape, 9.0, np.float64)
    rid = np.zeros(X.shape, np.float64)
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
        CR = hash2(ii_g, jj_g, seed + 2)
        bi = i0 - imin; bj = j0 - jmin
        for di in (-1, 0, 1):
            ii_idx = bi + di
            for dj in (-1, 0, 1):
                jj_idx = bj + dj
                d = np.hypot(gx - CX[jj_idx, ii_idx], gy - CY[jj_idx, ii_idx])
                closer = d < F1
                np.minimum(F2, d, out=F2)
                np.copyto(F2, F1, where=closer)
                np.copyto(rid, CR[jj_idx, ii_idx], where=closer)
                np.copyto(F1, d, where=closer)
    else:
        for di in (-1, 0, 1):
            ii = i0 + di
            for dj in (-1, 0, 1):
                jj = j0 + dj
                cx = ii + 0.5 + jit * (hash2(ii, jj, seed) - 0.5)
                cy = jj + 0.5 + jit * (hash2(ii, jj, seed + 1) - 0.5)
                d = np.hypot(gx - cx, gy - cy)
                closer = d < F1
                np.minimum(F2, d, out=F2)
                np.copyto(F2, F1, where=closer)
                np.copyto(rid, hash2(ii, jj, seed + 2), where=closer)
                np.copyto(F1, d, where=closer)
    return F1 * cell, F2 * cell, rid

def warp(X, Y, amt, freq, seed=0):
    return (X + amt * (fbm(X, Y, freq, 2, seed) - 0.5),
            Y + amt * (fbm(X, Y, freq, 2, seed + 7) - 0.5))

def rng(seed):
    return np.random.default_rng(seed)

# ----------------------------------------------------------------- element
class Elem:
    """A generated element on its own local supersampled grid.
    a: alpha, z: height (px, toward viewer), alb: linear RGB, ks/sh: spec,
    tr: translucency (thin tissue), fog: extra fog multiplier (distance)."""

    def __init__(self, w, h, ss):
        self.w, self.h, self.ss = int(math.ceil(w)), int(math.ceil(h)), ss
        H, W = self.h * ss, self.w * ss
        xs = (np.arange(W) + 0.5) / ss; ys = (np.arange(H) + 0.5) / ss
        self.X, self.Y = np.meshgrid(xs.astype(np.float32), ys.astype(np.float32))
        self.a = np.zeros((H, W), np.float32)
        self.z = np.zeros((H, W), np.float32)
        self.alb = np.zeros((H, W, 3), np.float32)
        self.ks = np.full((H, W), 0.12, np.float32)
        self.sh = np.full((H, W), 24.0, np.float32)
        self.tr = np.zeros((H, W), np.float32)
        self.ao = np.ones((H, W), np.float32)
        self.nsmooth = 0.5           # normal smoothing (SS px)

    @property
    def shape(self):
        return self.a.shape

    def put(self, a, z, alb, ks=None, sh=None, tr=None, zmode='over'):
        """Composite a sub-shape into the element.  zmode='max' -> z-buffer
        union (the part nearer the viewer wins), 'over' -> painter's order."""
        if zmode == 'max':
            win = (z >= self.z) | (self.a < 0.02)
            w = a * win
        else:
            w = a
        inv = 1 - w
        self.alb = self.alb * inv[..., None] + np.asarray(alb, np.float32) * w[..., None]
        self.z = self.z * inv + z * w
        if ks is not None: self.ks = self.ks * inv + ks * w
        if sh is not None: self.sh = self.sh * inv + sh * w
        if tr is not None: self.tr = self.tr * inv + tr * w
        self.a = w + self.a * inv

    def normals(self):
        Zs = ndimage.gaussian_filter(self.z, self.nsmooth * self.ss) if self.nsmooth else self.z
        gy, gx = np.gradient(Zs)
        n = np.stack([-gx * self.ss, gy * self.ss, np.ones_like(gx)], -1)   # y component = UP
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        return n

    def cavity(self, radius=3.0, k=0.06):
        zb = ndimage.gaussian_filter(self.z, radius * self.ss)
        return np.clip(1 - k * np.maximum(zb - self.z, 0), 0.35, 1)

# ----------------------------------------------------------------- layer
WATER_DAY = [(0, (58, 191, 223)), (80, (50, 176, 216)), (160, (43, 160, 208)), (240, (35, 144, 201)),
             (320, (27, 127, 194)), (400, (20, 110, 178)), (480, (14, 92, 155)), (560, (7, 74, 131)),
             (640, (5, 58, 108)), (720, (4, 50, 96))]          # sampled from the v0.7.0 build

def water_rgb_lin(y):
    ys = np.array([p[0] for p in WATER_DAY], np.float32)
    cs = np.array([p[1] for p in WATER_DAY], np.float32) / 255
    out = np.stack([np.interp(y, ys, cs[:, k]) for k in range(3)], -1)
    return srgb_to_lin(out)

class Layer:
    def __init__(self, name, ox, oy, w, h, ss=3, fog=0.2, sky_occ=0.45):
        self.name, self.ox, self.oy, self.w, self.h, self.ss = name, ox, oy, w, h, ss
        H, W = h * ss, w * ss
        self.A = np.zeros((H, W), np.float32)
        self.ALB = np.zeros((H, W, 3), np.float32)
        self.N = np.zeros((H, W, 3), np.float32); self.N[..., 2] = 1
        self.KS = np.zeros((H, W), np.float32); self.SH = np.full((H, W), 20, np.float32)
        self.TR = np.zeros((H, W), np.float32); self.AO = np.ones((H, W), np.float32)
        self.FOG = np.full((H, W), fog, np.float32)
        self.ROCK = np.zeros((H, W), np.float32)   # 1 where the top material is bare reef rock
        self.fog = fog; self.sky_occ = sky_occ
        self.items = []

    def add(self, e, sx, sy, fog=None, ao_k=0.06, ao_r=3.0, shadow=True, base=0.0, settle=None):
        """Place element e with its top-left at screen pixel (sx, sy).
        base>0: dissolve the element's bottom 'base' output px irregularly and
        darken it, so a coral or rock appears to grow out of what is behind."""
        ss = self.ss
        if settle is not None and settle is not False:
            # move vertically so the element's base sinks 'settle' px into whatever
            # opaque material is already below its middle (a rock under a coral)
            k_ = e.ss / ss
            hout = e.shape[0] / ss; wout = e.shape[1] / ss
            c0 = int((sx - self.ox + wout * 0.3) * ss); c1 = int((sx - self.ox + wout * 0.7) * ss)
            c0, c1 = max(0, c0), min(self.A.shape[1], c1)
            if c1 > c0:
                col = self.A[:, c0:c1] > 0.6
                has = col.any(axis=0)
                if has.mean() > 0.5:
                    tops = np.argmax(col, axis=0)[has] / ss + self.oy
                    surf = float(np.percentile(tops, 85))
                    sy = surf + settle - hout
        if base > 0:
            k = ss / e.ss                                     # local px per output px
            bl = base * k
            n = value_noise(e.X, e.Y * 0, 1 / (bl * 1.5), 77) * 0.8 + 0.6 * value_noise(e.X, e.Y, 1 / (bl * 0.4), 78)
            m = smoothstep(e.h, e.h - bl * (0.4 + n), e.Y)
            e._basefade = m
            e.ao = e.ao * (0.55 + 0.45 * smoothstep(e.h, e.h - bl * 2.2, e.Y))
        # e.ss may differ from the layer's: an element generated as
        # Elem(w*ss/k, h*ss/k, k) covers the same pixels but its textures are
        # scaled by ss/k (closer objects -> bigger features, distant -> finer)
        x0 = int(round((sx - self.ox) * ss)); y0 = int(round((sy - self.oy) * ss))
        H, W = self.A.shape; h, w = e.shape
        ax0, ay0 = max(0, x0), max(0, y0); ax1, ay1 = min(W, x0 + w), min(H, y0 + h)
        if ax1 <= ax0 or ay1 <= ay0:
            return
        ex0, ey0 = ax0 - x0, ay0 - y0
        sl = (slice(ay0, ay1), slice(ax0, ax1))
        el = (slice(ey0, ey0 + ay1 - ay0), slice(ex0, ex0 + ax1 - ax0))
        n = e.normals()[el]
        ao = (e.cavity(ao_r, ao_k) * e.ao)[el]
        a = e.a[el]
        exA = self.A[sl]
        m = getattr(e, '_basefade', None)
        e_alb_override = None
        if m is not None:
            # dissolve the base only into material already behind it (it grows
            # out of the rock); over open water the base stays solid
            # grown-in base: over rock behind it, the coral keeps its alpha but its
            # colour/shading blend into the rock's overgrowth (turf, crust), with
            # only a thin dissolve at the very bottom; over water it stays solid
            g = (1 - m[el]) * np.clip(exA * 1.5, 0, 1)
            ealb = e.alb[el] * (1 - 0.75 * g)[..., None] + self.ALB[sl] * (0.75 * g)[..., None]
            n = n * (1 - 0.6 * g)[..., None] + self.N[sl] * (0.6 * g)[..., None]
            a = a * (1 - smoothstep(0.75, 1.0, g) * 0.7)
            e_alb_override = ealb
            # contact shadow / AO on the rock just around and below the base
            sh = ndimage.gaussian_filter(e.a[el] * (1 - m[el] * 0.0) * (e.Y[el] > e.h * 0.55), 2.5 * ss)
            sh = ndimage.shift(sh, (2.0 * ss, 0), order=1, mode='constant')
            self.AO[sl] = self.AO[sl] * (1 - 0.45 * np.clip(sh * 1.6, 0, 1) * exA)
            e._basefade = None
        inv = 1 - a
        ealb = e.alb[el] if e_alb_override is None else e_alb_override
        self.ALB[sl] = self.ALB[sl] * inv[..., None] + ealb * a[..., None]
        self.N[sl] = self.N[sl] * inv[..., None] + n * a[..., None]
        self.KS[sl] = self.KS[sl] * inv + e.ks[el] * a
        self.SH[sl] = self.SH[sl] * inv + e.sh[el] * a
        self.TR[sl] = self.TR[sl] * inv + e.tr[el] * a
        self.AO[sl] = self.AO[sl] * inv + ao * a
        f = self.fog if fog is None else fog
        self.FOG[sl] = self.FOG[sl] * inv + f * a
        self.ROCK[sl] = self.ROCK[sl] * inv + float(getattr(e, 'is_rock', 0.0)) * a
        self.A[sl] = a + self.A[sl] * inv
        self.items.append(dict(x=sx, y=sy, w=w / ss, h=h / ss,
                               mask=(a[::max(1, int(round(e.ss / ss))),
                                       ::max(1, int(round(e.ss / ss)))] > 0.5)))

    def rock_map(self):
        """Output-resolution map of 'top material is bare rock' (0..1)."""
        ss = self.ss; H, W = self.A.shape[0] // ss, self.A.shape[1] // ss
        return self.ROCK[:H * ss, :W * ss].reshape(H, ss, W, ss).mean(axis=(1, 3))

    # ---- lighting ------------------------------------------------------
    def render(self, extra_dark=None, tint=None):
        ss = self.ss
        N = self.N / (np.linalg.norm(self.N, axis=-1, keepdims=True) + 1e-9)
        # sky visibility: opaque material above you (same layer) blocks light
        r = int(28 * ss)
        cum = np.cumsum(self.A, axis=0)
        above = cum - np.vstack([np.zeros((r, cum.shape[1]), np.float32), cum[:-r]]) - self.A
        occ = np.clip(above / r, 0, 1)
        occ = ndimage.gaussian_filter(occ, 2 * ss)
        sky = 1 - self.sky_occ * occ ** 0.7
        L = np.array([-0.25, 0.9, 0.36]); L /= np.linalg.norm(L)
        V = np.array([0, 0, 1.0]); Hh = (L + V) / np.linalg.norm(L + V)
        sun = np.array([1.0, 0.96, 0.88]) * 1.25
        skyc = np.array([0.55, 0.74, 0.86]) * 0.5
        gnd = np.array([0.62, 0.58, 0.48]) * 0.22
        ndl = N @ L
        diff = np.clip((ndl + 0.3) / 1.3, 0, 1) * sky       # direct light also blocked
        hemi = 0.5 + 0.5 * N[..., 1]
        amb = (skyc * hemi[..., None] * sky[..., None] + gnd * (1 - hemi)[..., None]) * self.AO[..., None]
        ndh = np.clip(N @ Hh, 0, 1)
        spec = self.KS * ndh ** self.SH * sky
        alb = self.ALB
        col = alb * (amb + sun * (diff * (0.7 + 0.3 * self.AO))[..., None] * (1 - 0.3 * self.TR)[..., None])
        col += alb * sun * (0.35 * self.TR * sky)[..., None]                     # thin tissue glow-through
        col += (alb * alb) * sun * (0.15 * (1 - diff))[..., None] * self.AO[..., None]  # subsurface-ish
        col += sun * (spec * (0.5 + 0.5 * self.AO))[..., None]
        if extra_dark is not None:
            col *= (1 - extra_dark)[..., None]
        # water: distance fog toward in-game water colour at this screen row
        ys = self.oy + (np.arange(self.A.shape[0]) + 0.5) / ss
        wcol = water_rgb_lin(ys)[:, None, :]
        absorb = np.array([1.6, 1.0, 0.75])
        T = np.exp(-self.FOG[..., None] * absorb)
        col = col * T + wcol * (1 - T) * 1.0
        if tint is not None:
            col = col * np.asarray(tint)
        # downsample premultiplied
        H, W = self.h, self.w
        down = lambda a: a.reshape(H, ss, W, ss, *a.shape[2:]).mean(axis=(1, 3))
        Ad = down(self.A); Pd = down(col * self.A[..., None])
        rgb = Pd / np.maximum(Ad[..., None], 1e-6)
        rgb = lin_to_srgb(np.where(rgb < 0.85, rgb, 0.85 + 0.15 * (1 - np.exp(-(rgb - 0.85) / 0.15))))
        out = np.dstack([rgb, Ad])
        out = np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)
        out[Ad < 1 / 255] = 0
        return out

def save_png(arr, path):
    Image.fromarray(arr, 'RGBA').save(path, optimize=True)
