"""
fishcore.py - procedural 2.5D fish sprite renderer (numpy/scipy/Pillow).  v2

Pipeline per species:
  1. REST POSE (fish facing LEFT, nose at x=0, caudal base at x=1, y up, units =
     body length).  Build analytic layers on a supersampled grid:
       body: top/bottom profile -> normalized (u,v) -> elliptic height field z
             + gill-cover step + overlapping-scale bumps + eye bulge
       fins: smoothed polygons, fan-ray ridge field, translucent membrane
       albedo from a per-species pattern function (sRGB -> linear)
  2. SWIM DEFORM per frame: travelling lateral wave z_lat(s,t).  Side view ->
     columns are foreshortened by cos(theta), slight perspective scale from
     z_lat, and normals rotate about the vertical axis by theta (so the tail
     visibly turns and changes brightness).  Pectoral fin is a separate layer
     with its own flap (foreshortening + normal rotation + in-plane rotation).
  3. LIGHT in linear space: wrapped Lambert sun, hemisphere water ambient,
     Blinn-Phong spec + broad wet sheen, fresnel tint (inside silhouette only),
     fin light transmission, height-based AO.  Soft tone curve -> sRGB.
  4. Box-downsample premultiplied (anti-aliasing), un-premultiply, flip to
     face RIGHT, write straight-alpha RGBA PNG.
"""
import math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.interpolate import PchipInterpolator


# ----------------------------------------------------------------- helpers
def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-12), 0.0, 1.0)
    return t * t * (3 - 2 * t)

def srgb_to_lin(c):
    c = np.asarray(c, dtype=np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

def lin_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)

def hexcol(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)

def mix(base, col, m):
    """base (H,W,3), col (3,) or (H,W,3), mask m (H,W)."""
    m = m[..., None]
    return base * (1 - m) + np.asarray(col) * m

def catmull_rom(pts, closed=True, n=24):
    pts = np.asarray(pts, float)
    N = len(pts)
    out = []
    rng = range(N) if closed else range(N - 1)
    for i in rng:
        p0 = pts[(i - 1) % N] if closed or i > 0 else pts[0]
        p1 = pts[i]
        p2 = pts[(i + 1) % N]
        p3 = pts[(i + 2) % N] if closed or i + 2 < N else pts[-1]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(pts[-1])
    return np.array(out)

def ribbon(center_pts, w0, w1, n=20):
    """Closed polygon for a tapered filament (e.g. moorish idol dorsal whip)."""
    c = catmull_rom(center_pts, closed=False, n=n)
    d = np.gradient(c, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    t = np.linspace(0, 1, len(c))[:, None]
    w = w0 * (1 - t) + w1 * t
    return np.vstack([c + nrm * w, (c - nrm * w)[::-1]])

def line_dist(X, Y, p0, p1):
    """Signed distance to the infinite line p0->p1 (positive on the left)."""
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
    d = p1 - p0; d /= np.linalg.norm(d)
    return (X - p0[0]) * (-d[1]) + (Y - p0[1]) * d[0]

def polyline_dist(X, Y, pts):
    pts = catmull_rom(pts, closed=False, n=16)
    best = np.full(X.shape, 1e9, np.float32)
    for a, b in zip(pts[:-1], pts[1:]):
        ab = b - a
        t = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1]) / (ab @ ab + 1e-12), 0, 1)
        dx = X - (a[0] + t * ab[0]); dy = Y - (a[1] + t * ab[1])
        best = np.minimum(best, np.sqrt(dx * dx + dy * dy))
    return best

def hash2(i, j, seed=0):
    if not (isinstance(i, np.ndarray) or isinstance(j, np.ndarray)):
        h = (i * 374761393 + j * 668265263 + seed * 982451653) & 0xFFFFFFFF
        h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0
    # Bit-exact uint32 modular arithmetic (Z/2^32Z) avoids 64-bit temp arrays.
    with np.errstate(over='ignore'):
        h = np.asarray(i, dtype=np.uint32) * np.uint32(374761393) + np.asarray(j, dtype=np.uint32) * np.uint32(668265263)
        h += np.uint32((seed * 982451653) & 0xFFFFFFFF)
        h ^= (h >> np.uint32(13))
        h *= np.uint32(1274126177)
        h ^= (h >> np.uint32(16))
        h &= np.uint32(0xFFFF)
    return h / 65535.0

def value_noise(X, Y, freq, seed=0):
    # Bit-exact fast path for separable 2D grids (e.g. Elem.X/Elem.Y meshgrids):
    # evaluate hash2 only on the unique lattice cells and interpolate along X then Y.
    if (isinstance(X, np.ndarray) and isinstance(Y, np.ndarray)
            and X.ndim == 2 and Y.ndim == 2 and X.shape == Y.shape and X.size > 0
            and np.array_equal(X[0], X[-1]) and np.array_equal(Y[:, 0], Y[:, -1])
            and np.all(X == X[:1]) and np.all(Y == Y[:, :1])):
        x1 = X[0] * freq; y1 = Y[:, 0] * freq
        i1 = np.floor(x1).astype(np.int64); j1 = np.floor(y1).astype(np.int64)
        fx = x1 - i1; fy = y1 - j1
        fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
        i0, i1m = int(i1.min()), int(i1.max())
        j0, j1m = int(j1.min()), int(j1.max())
        ni = i1m - i0 + 2; nj = j1m - j0 + 2
        if ni * nj * 2 < X.size:
            ii = np.arange(i0, i1m + 2, dtype=np.int64)[None, :]
            jj = np.arange(j0, j1m + 2, dtype=np.int64)[:, None]
            G = hash2(ii, jj, seed)
            di = i1 - i0; dj = j1 - j0
            R = G[:, di] * (1 - fx) + G[:, di + 1] * fx
            fy_col = fy[:, None]
            return R[dj] * (1 - fy_col) + R[dj + 1] * fy_col
    x = X * freq; y = Y * freq
    i = np.floor(x).astype(np.int64); j = np.floor(y).astype(np.int64)
    fx = x - i; fy = y - j
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    if isinstance(i, np.ndarray) and i.size > 0:
        i0, i1m = int(i.min()), int(i.max())
        j0, j1m = int(j.min()), int(j.max())
        ni = i1m - i0 + 2; nj = j1m - j0 + 2
        if ni * nj * 4 < i.size:
            ii = np.arange(i0, i1m + 2, dtype=np.int64)[None, :]
            jj = np.arange(j0, j1m + 2, dtype=np.int64)[:, None]
            G = hash2(ii, jj, seed)
            di = i - i0; dj = j - j0
            a = G[dj, di]; b = G[dj, di + 1]
            c = G[dj + 1, di]; d = G[dj + 1, di + 1]
            return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
    a = hash2(i, j, seed); b = hash2(i + 1, j, seed)
    c = hash2(i, j + 1, seed); d = hash2(i + 1, j + 1, seed)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

def fbm(X, Y, freq, octaves=3, seed=0):
    s, amp, tot = 0, 1.0, 0
    for o in range(octaves):
        s = s + amp * value_noise(X, Y, freq * 2 ** o, seed + o)
        tot += amp; amp *= 0.5
    return s / tot

def scale_field(X, Y, size):
    """Triangular-lattice (hex) scale cells.  Returns (dx, dy, edge, rnd):
    offset from cell centre in units of size, distance-to-border proxy (0 at
    seam), and a per-scale random value."""
    a = size
    h = a * math.sqrt(3) / 2
    # lattice coords: p = i*(a,0) + j*(a/2,h)
    jf = Y / h
    i_f = (X - jf * a / 2) / a
    i0 = np.floor(i_f).astype(np.int64); j0 = np.floor(jf).astype(np.int64)
    ds = []
    for di in (0, 1):
        for dj in (0, 1):
            ii = i0 + di; jj = j0 + dj
            cx = ii * a + jj * a / 2; cy = jj * h
            ds.append((np.hypot(X - cx, Y - cy), X - cx, Y - cy, ii, jj))
    D = np.stack([d[0] for d in ds])
    order = np.argsort(D, axis=0)
    k1 = order[0]
    d1 = np.take_along_axis(D, order[0:1], 0)[0]
    d2 = np.take_along_axis(D, order[1:2], 0)[0]
    pick = lambda idx: np.choose(k1, [d[idx] for d in ds])
    dx = pick(1) / a; dy = pick(2) / a
    rnd = hash2(pick(3), pick(4), 7)
    edge = (d2 - d1) / a
    return dx, dy, edge, rnd

def raster_poly(poly, xs0, ys1, ppu, shape):
    """Rasterize polygon (body units) to a float mask on the supersampled grid."""
    H, W = shape
    img = Image.new('L', (W, H), 0)
    pts = [((x - xs0) * ppu, (ys1 - y) * ppu) for x, y in poly]
    ImageDraw.Draw(img).polygon(pts, fill=255)
    return np.asarray(img, np.float32) / 255.0

class FishRenderer:
    def __init__(self, spec, ss=4):
        spec = dict(spec)
        if 'eye' in spec:   # v3: slightly larger eyes read as more lifelike at 75-150 px
            e = dict(spec['eye']); e['r'] = e['r'] * spec.get('eye_scale', 1.12); spec['eye'] = e
        self.sp = spec
        self.ss = ss
        self._setup_grid()
        self._build_rest()

    # ---- grid -----------------------------------------------------------
    def _setup_grid(self):
        sp = self.sp
        x0, x1, y0, y1 = sp['bounds']          # body units incl. all fins
        m = sp.get('margin', 0.05)
        self.xs0, self.xs1 = x0 - m, x1 + m
        self.ys0, self.ys1 = y0 - m, y1 + m
        ppu_out = sp['length_px'] / (x1 - x0)  # output pixels per body unit
        self.W = int(math.ceil((self.xs1 - self.xs0) * ppu_out))
        self.H = int(math.ceil((self.ys1 - self.ys0) * ppu_out))
        self.ppu = ppu_out * self.ss
        Ws, Hs = self.W * self.ss, self.H * self.ss
        xs = self.xs0 + (np.arange(Ws) + 0.5) / self.ppu
        ys = self.ys1 - (np.arange(Hs) + 0.5) / self.ppu
        self.X, self.Y = np.meshgrid(xs.astype(np.float32), ys.astype(np.float32))
        self.shape = (Hs, Ws)

    def mask(self, poly):
        return raster_poly(poly, self.xs0, self.ys1, self.ppu, self.shape)


def scale_lattice(Xw, Yw, jitter=0.18, seed=7):
    """Jittered triangular lattice in WARPED coords (cell size 1).
    Returns dx, dy (offset from scale centre), edge (distance-to-seam proxy), rnd, rnd2."""
    h = math.sqrt(3) / 2
    jf = Yw / h
    i_f = Xw - jf / 2
    i0 = np.floor(i_f).astype(np.int64); j0 = np.floor(jf).astype(np.int64)
    cand = []
    for di in (-1, 0, 1, 2):
        for dj in (-1, 0, 1, 2):
            if (di, dj) in ((-1, -1), (2, 2), (-1, 2), (2, -1)):
                continue
            ii = i0 + di; jj = j0 + dj
            cx = ii + jj / 2 + jitter * (hash2(ii, jj, seed) - 0.5)
            cy = jj * h + jitter * (hash2(ii, jj, seed + 1) - 0.5)
            cand.append((np.hypot(Xw - cx, Yw - cy), Xw - cx, Yw - cy, ii, jj))
    D = np.stack([c[0] for c in cand])
    part = np.partition(D, 1, axis=0)
    d1, d2 = part[0], part[1]
    k1 = np.argmin(D, axis=0)
    pick = lambda idx: np.choose(k1, [c[idx] for c in cand])
    ii, jj = pick(3), pick(4)
    return pick(1), pick(2), (d2 - d1), hash2(ii, jj, seed + 5), hash2(ii, jj, seed + 9)


class FishRenderer:
    """See module docstring.  Public attributes used by species colour functions:
    X, Y (rest grid, body units, y up), v (normalised body height, -1..1), c, hh
    (body centre line / half height), body_a, head (in front of gill cover, 0..1),
    fin_masks[name], fin_base[name] -> (bx, by) where each fin ray meets the body,
    fin_t[name] (0 at fin base -> 1 at fin edge, along the ray), scale_edge,
    scale_rnd, eye_de, mask(poly), ppu."""

    def __init__(self, spec, ss=4):
        spec = dict(spec)
        if 'eye' in spec:   # v3: slightly larger eyes read as more lifelike at 75-150 px
            e = dict(spec['eye']); e['r'] = e['r'] * spec.get('eye_scale', 1.12); spec['eye'] = e
        self.sp = spec
        self.ss = ss
        self._setup_grid()
        self._build_rest()

    # ---- grid -----------------------------------------------------------
    def _setup_grid(self):
        sp = self.sp
        x0, x1, y0, y1 = sp['bounds']
        m = sp.get('margin', 0.05)
        self.xs0, self.xs1 = x0 - m, x1 + m
        self.ys0, self.ys1 = y0 - m, y1 + m
        ppu_out = sp['length_px'] / (x1 - x0)
        self.W = int(math.ceil((self.xs1 - self.xs0) * ppu_out))
        self.H = int(math.ceil((self.ys1 - self.ys0) * ppu_out))
        self.ppu = ppu_out * self.ss
        Ws, Hs = self.W * self.ss, self.H * self.ss
        xs = self.xs0 + (np.arange(Ws) + 0.5) / self.ppu
        ys = self.ys1 - (np.arange(Hs) + 0.5) / self.ppu
        self.X, self.Y = np.meshgrid(xs.astype(np.float32), ys.astype(np.float32))
        self.shape = (Hs, Ws)

    def mask(self, poly, smooth=False):
        if smooth:
            poly = catmull_rom(poly, closed=True, n=16)
        return raster_poly(poly, self.xs0, self.ys1, self.ppu, self.shape)

    def inside_body(self, x, y):
        xa, xb = self.xa, self.xb
        xc = np.clip(x, xa, xb)
        T, B = self.top(xc), self.bot(xc)
        return (y < T) & (y > B) & (x >= xa) & (x <= xb)

    # ---- rest pose ------------------------------------------------------
    def _build_rest(self):
        sp, X, Y = self.sp, self.X, self.Y
        rng_seed = sp.get('seed', 1)
        b = sp['body']
        top = PchipInterpolator(*np.array(b['top']).T, extrapolate=True)
        bot = PchipInterpolator(*np.array(b['bottom']).T, extrapolate=True)
        wid = PchipInterpolator(*np.array(b['width']).T, extrapolate=True)
        self.top, self.bot = top, bot
        xa, xb = b['top'][0][0], b['top'][-1][0]
        self.xa, self.xb = xa, xb
        Xc = np.clip(X, xa, xb)
        T, B = top(Xc), bot(Xc)
        c = (T + B) / 2; hh = np.maximum((T - B) / 2, 1e-4)
        v = (Y - c) / hh
        self.c, self.hh = c, hh
        inside_x = (X >= xa) & (X <= xb)
        q = np.clip(1 - np.abs(v) ** 2.0, 0, 1)
        wfull = np.maximum(wid(Xc), 0)
        zb = wfull * np.power(q, b.get('section_pow', 0.7)) * inside_x
        edge_px = (1 - np.abs(v)) * hh * self.ppu
        body_a = (np.clip(edge_px + 0.5, 0, 1) * inside_x).astype(np.float32)
        self.u, self.v = X, v
        self.body_a = body_a

        # gill cover (operculum): soft step, head side slightly raised
        head = np.zeros(self.shape, np.float32)
        if 'gill' in b:
            g = b['gill']
            d = polyline_dist(X, Y, g['curve'])
            ld = line_dist(X, Y, g['curve'][0], g['curve'][-1])
            sgn = np.sign(line_dist(np.array(0.0), np.array(g['curve'][0][1]), g['curve'][0], g['curve'][-1]))
            cpts = catmull_rom(g['curve'], closed=False, n=16)
            order = np.argsort(cpts[:, 1])
            xcurve = np.interp(Y, cpts[order, 1], cpts[order, 0])
            sd = xcurve - X                                # >0 on head side
            head = smoothstep(-0.008, 0.008, sd).astype(np.float32)
            fade = smoothstep(0.95, 0.5, np.abs(v))
            dep = g.get('depth', 0.003)
            zb = zb + body_a * fade * dep * smoothstep(-0.004, 0.03, sd) * head
            self.gill_d = d
        else:
            head = smoothstep(0.3, 0.2, X).astype(np.float32)
        self.head = head

        # ---- scales: rows follow the body contour and shrink where the body is shallow
        sc = sp.get('scales', {})
        base = sc.get('size', 0.025)
        hh_max = float(hh[body_a > 0.5].max()) if (body_a > 0.5).any() else 0.3
        xs_line = np.linspace(xa, xb, 512)
        hh_line = np.maximum((top(xs_line) - bot(xs_line)) / 2, 1e-3)
        size_line = base * np.clip(hh_line / hh_max, 0.35, 1.0) ** 0.6
        size_line *= 0.8 + 0.2 * smoothstep(0.0, 0.4, xs_line)
        xw_line = np.concatenate([[0], np.cumsum(np.diff(xs_line) / size_line[1:])])
        Xw = np.interp(Xc, xs_line, xw_line)
        rows = hh_max / base
        Yw = v * rows * np.clip(hh / hh_max, 0.35, 1.0) ** 0.4
        sdx, sdy, sedge, srnd, srnd2 = scale_lattice(Xw, Yw, sc.get('jitter', 0.2), 7 + rng_seed)
        smask = body_a * (1 - head) * smoothstep(0.98, 0.85, np.abs(v)) * sc.get('mask', 1.0)
        # overlapping scales: free (posterior) edge raised, each scale slightly tilted
        scale_h = (0.45 + 0.55 * np.clip(sdx, -0.6, 0.6) / 0.6) * smoothstep(0.0, 0.16, sedge)
        scale_h = scale_h + 0.35 * (srnd2 - 0.5) * sdy
        sh_amp = sc.get('height', 0.0015)
        zb = zb + smask * sh_amp * scale_h
        # micro skin texture everywhere on the body (pores / mucus / tiny bumps)
        micro = fbm(X, Y, 140, 2, 31 + rng_seed) - 0.5
        zb = zb + body_a * sp.get('micro', 0.00035) * micro
        self.scale_edge = np.where(smask > 0, sedge, 1.0)
        self.scale_rnd, self.scale_mask = srnd, smask
        self.scale_dx = sdx

        # lateral line (row of pores) — optional
        if 'lateral_line' in b:
            dl = polyline_dist(X, Y, b['lateral_line'])
            ll = smoothstep(0.006, 0.0, dl) * body_a * (1 - head)
            zb = zb - 0.0006 * ll
            self.lateral = ll
        else:
            self.lateral = np.zeros(self.shape, np.float32)

        # eye bulge
        e = sp['eye']
        ex, ey, er = e['center'][0], e['center'][1], e['r']
        de = np.hypot(X - ex, Y - ey) / er
        eye_m = np.clip((1 - de) * er * self.ppu + 0.5, 0, 1)
        bulge = er * 0.55 * np.sqrt(np.clip(1 - de ** 2, 0, 1))
        socket = er * 0.15 * np.sqrt(np.clip(1 - (de / 1.4) ** 2, 0, 1))
        zb = zb + body_a * socket + bulge * eye_m
        self.eye_de, self.eye_m = de, eye_m

        # ---- fins
        dout = ndimage.distance_transform_edt(body_a < 0.5) / self.ppu
        self.dout = dout
        fin_layers = []
        self.fin_masks, self.fin_base, self.fin_t = {}, {}, {}
        for f in sp['fins']:
            poly = f['poly'] if f.get('raw') else catmull_rom(f['poly'], closed=True, n=f.get('n', 20))
            m = ndimage.gaussian_filter(self.mask(poly), 0.5 * self.ss)
            self.fin_masks[f['name']] = m
            px, py = f['pivot']
            ang = np.arctan2(Y - py, X - px)
            rad = np.hypot(X - px, Y - py)
            dist_in = ndimage.distance_transform_edt(m > 0.5) / self.ppu
            # where does each ray leave the body?  (bisection along pivot->pixel)
            bx = np.full(self.shape, px, np.float32); by = np.full(self.shape, py, np.float32)
            sel = m > 0.01
            if self.inside_body(np.array(px), np.array(py)) and sel.any():
                xs_, ys_ = X[sel], Y[sel]
                lo = np.zeros(xs_.shape, np.float32); hi = np.ones(xs_.shape, np.float32)
                for _ in range(18):
                    mid = (lo + hi) / 2
                    ins = self.inside_body(px + (xs_ - px) * mid, py + (ys_ - py) * mid)
                    lo = np.where(ins, mid, lo); hi = np.where(ins, hi, mid)
                bx[sel] = px + (xs_ - px) * lo; by[sel] = py + (ys_ - py) * lo
            rbase = np.hypot(bx - px, by - py)
            tr_ = np.clip((rad - rbase) / np.maximum(rad - rbase + dist_in, 1e-4), 0, 1)
            self.fin_base[f['name']] = (bx, by); self.fin_t[f['name']] = tr_

            # irregular rays: uneven spacing (warp of angle only, so rays stay
            # straight-ish), slight curvature, per-ray strength, branching near the
            # edge, segment joints, frayed membrane between ray tips
            rsp = f.get('ray_spacing', 0.08)
            sd = hash2(np.int64(len(f['name']) * 31 + rng_seed), 5, 2) * 6.28
            ph = ang / rsp
            ph = ph + 0.22 * np.sin(ang * 1.7 / rsp * 0.21 + sd) + 0.12 * np.sin(ang / rsp * 0.53 + 2 * sd)
            ph = ph + 0.10 * np.sin(rad * 22 + ang * 2) + 0.15 * (fbm(X, Y, 6, 2, 41) - 0.5)
            ridx = np.floor(ph + 0.5).astype(np.int64)
            r1 = 0.5 + 0.5 * np.cos(2 * np.pi * ph)
            r2 = 0.5 + 0.5 * np.cos(4 * np.pi * ph)
            branch = smoothstep(0.45, 0.8, tr_) * f.get('branch', 1.0)
            ray = (r1 ** 4) * (1 - branch) + np.maximum(r1 ** 6, 0.8 * r2 ** 6) * branch
            ray = ray * (0.6 + 0.4 * hash2(ridx, 3, 1 + rng_seed))
            seg = 0.85 + 0.15 * np.cos(2 * np.pi * (rad / f.get('seg', 0.018) + hash2(ridx, 4, 2)))
            ray = ray * seg * smoothstep(0.0, 0.15, tr_ + 0.05)
            if f.get('rays', True) is False:
                ray = ray * 0
            edge_fade = smoothstep(0.0, f.get('edge_soft', 0.02), dist_in)
            a_mem = f.get('alpha', 0.75)
            a_ray = min(1.0, a_mem + f.get('ray_alpha', 0.18))
            a = a_mem + (a_ray - a_mem) * ray
            a = a * (0.6 + 0.4 * edge_fade)
            a = a * (1 - f.get('edge_clear', sp.get('fin_edge_clear', 0.25)) * tr_ ** 1.5 * (1 - ray * 0.5))
            fray = f.get('fray', 0.55) * (1 - smoothstep(0.0, 0.018, dist_in)) * (1 - r1 ** 2)
            a = a * (1 - fray)
            # fin root is fleshy and opaque
            root = smoothstep(0.03, 0.0, dout) * (1 - body_a)
            a = np.maximum(a, root * 0.95)
            a = np.clip(a, 0, 1) * m
            zf = f.get('thick', 0.004) * edge_fade + 0.0016 * ray
            # gentle membrane folds between rays
            zf = zf + 0.0012 * (r1 - 0.5) * (1 - edge_fade * 0.5)
            fin_layers.append(dict(a=a, z=zf, rays=ray, front=f.get('front', False), name=f['name'], m=m,
                                   transl=f.get('transl', 0.55), t=tr_))

        # ---------- albedo from species pattern
        alb_srgb = np.clip(sp['color'](self), 0, 1)
        alb = srgb_to_lin(alb_srgb)
        # per-scale tone + seams; low-frequency hue drift; fine mottle
        seam = 1 - sc.get('seam', 0.08) * (1 - smoothstep(0.0, 0.14, self.scale_edge)) * smask
        var = 1 + sc.get('var', 0.06) * (srnd - 0.5) * smask
        drift = np.stack([fbm(X, Y, 4, 2, 50 + k) for k in range(3)], -1) - 0.5
        mot = 1 + sp.get('mottle', 0.11) * (fbm(X, Y, 22, 3, 3) - 0.5)
        alb_body = alb * (seam * var * mot)[..., None] * (1 + sp.get('drift', 0.14) * drift)
        alb_body = alb_body * (1 - 0.12 * self.lateral)[..., None]
        # v3: countershading - darker dorsum, paler belly (multiplicative, keeps pattern hues)
        cs = sp.get('countershade', 0.26)
        csf = 1 - cs * smoothstep(-0.2, 0.9, v) + 0.6 * cs * smoothstep(-0.1, -0.9, v)
        alb_body = alb_body * np.where(body_a > 0, csf, 1.0)[..., None]

        # ---------- composite rest layers (premultiplied over)
        A = np.zeros(self.shape, np.float32)
        ALB = np.zeros(self.shape + (3,), np.float32)
        Z = np.zeros(self.shape, np.float32)
        TR = np.zeros(self.shape, np.float32); KS = np.zeros(self.shape, np.float32)
        SH = np.zeros(self.shape, np.float32); FT = np.zeros(self.shape, np.float32)

        def over(a, alb_l, z, tr, ks, sh, ft):
            nonlocal A, ALB, Z, TR, KS, SH, FT
            wa = a; wb = A * (1 - a)
            An = wa + wb
            k = 1 / np.maximum(An, 1e-6)
            ALB = (alb_l * wa[..., None] + ALB * wb[..., None]) * k[..., None]
            Z = (z * wa + Z * wb) * k; TR = (tr * wa + TR * wb) * k
            KS = (ks * wa + KS * wb) * k; SH = (sh * wa + SH * wb) * k
            FT = (ft * wa + FT * wb) * k
            A = An

        back_fins = np.zeros(self.shape, np.float32)
        for fl in fin_layers:
            if not fl['front']:
                back_fins = np.maximum(back_fins, fl['m'])
        attach = ndimage.maximum_filter(back_fins, size=max(3, int(0.08 * self.ppu)))
        attach = ndimage.gaussian_filter(attach, 0.03 * self.ppu)
        jf = sp.get('fin_flesh', 0.2)
        plateau = attach * (jf * wfull + 0.004)
        # smooth max: body edge eases into the fin root instead of dropping to 0
        zb = np.where(body_a > 0, np.sqrt(zb ** 2 + (body_a * plateau) ** 2), zb)
        near_body = plateau * np.exp(-dout / sp.get('fin_root_len', 0.07)) * (body_a < 0.5)
        # dark pigment (melanin) makes fin membrane nearly opaque
        lum = alb_srgb @ np.array([0.3, 0.59, 0.11], np.float32)
        memb = 1 + 0.08 * (fbm(X, Y, 25, 2, 8) - 0.5)
        for fl in fin_layers:
            fl['a'] = fl['a'] + (fl['m'] - fl['a']) * 0.85 * smoothstep(0.5, 0.1, lum)
        for fl in [f for f in fin_layers if not f['front']]:
            ray_dark = 1 - 0.16 * fl['rays']
            over(fl['a'], alb * (ray_dark * memb)[..., None], fl['z'] + near_body, fl['transl'], 0.22, 30.0,
                 np.maximum(fl['t'], 0.05))
        gloss = sp.get('gloss', 0.2)
        # some scales glint (guanine platelets), most don't
        glint = 1 + sc.get('glint', 0.8) * smask * (srnd ** 6)
        ks_body = gloss * glint * (1 - eye_m) + 1.4 * eye_m
        sh_body = sp.get('shininess', 45.0) * (1 - eye_m) + 600 * eye_m
        over(body_a, alb_body, zb, 0.0, ks_body, sh_body, 0.0)
        for fl in [f for f in fin_layers if f['front']]:
            ray_dark = 1 - 0.1 * fl['rays']
            over(fl['a'], alb * (ray_dark * memb)[..., None], fl['z'] + 0.02 * fl['m'], fl['transl'], 0.22, 30.0,
                 np.maximum(fl['t'], 0.05))

        # soften the fin/body fold: blend in a blurred height near the junction
        join = attach * smoothstep(0.035, 0.0, np.abs(dout - 0) + (body_a > 0.5) * (1 - np.abs(v)) * hh)
        Zbl = ndimage.gaussian_filter(Z, 0.018 * self.ppu)
        Z = Z * (1 - join) + Zbl * join

        # AO: fins slightly darker near the body, body darker toward silhouette
        bodyblur = ndimage.gaussian_filter(body_a, 0.06 * self.ppu)
        ao = 1 - 0.2 * bodyblur * (1 - body_a)
        ao = ao * (1 - sp.get('edge_ao', 0.24) * body_a * (1 - smoothstep(0, 0.6, zb / (wfull.max() + 1e-6))))
        irid = sp.get('irid', 0.0) * body_a * (0.6 + 0.4 * fbm(X, Y, 18, 2, 23)) * (0.7 + 0.6 * smask * srnd)
        self.rest = dict(WET=fbm(X, Y, 30, 3, 17), A=A, ALB=ALB, Z=Z, TR=TR, KS=KS, SH=SH, AO=ao, FT=FT, IR=irid)

        Zs = ndimage.gaussian_filter(Z, 0.45 * self.ss)
        gy, gx = np.gradient(Zs)
        gx = gx * self.ppu; gy = -gy * self.ppu
        n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        self.rest['N'] = n

        inside = A > 0.02
        if inside.any():
            _, (iy, ix) = ndimage.distance_transform_edt(~inside, return_indices=True)
            for k in ('WET', 'ALB', 'N', 'TR', 'KS', 'SH', 'AO', 'Z', 'FT', 'IR'):
                self.rest[k] = self.rest[k][iy, ix]

        # ---- pectoral fin: separate animated, mostly clear layer
        self.pect = None
        if 'pectoral' in sp:
            p = sp['pectoral']
            poly = catmull_rom(p['poly'], closed=True, n=20)
            m = ndimage.gaussian_filter(self.mask(poly), 0.5 * self.ss)
            px, py = p['pivot']
            ang = np.arctan2(Y - py, X - px); rad = np.hypot(X - px, Y - py)
            rsp = p.get('ray_spacing', 0.12)
            ph = ang / rsp + 0.15 * np.sin(ang / rsp * 0.7 + 1.3) + 0.08 * np.sin(rad * 30)
            r1 = 0.5 + 0.5 * np.cos(2 * np.pi * ph)
            rays = r1 ** 5 * (0.6 + 0.4 * hash2(np.floor(ph + 0.5).astype(np.int64), 9, 3))
            dist_in = ndimage.distance_transform_edt(m > 0.5) / self.ppu
            ef = smoothstep(0, 0.012, dist_in)
            a = m * np.clip((p.get('alpha', 0.3) + p.get('ray_alpha', 0.25) * rays) * (0.55 + 0.45 * ef), 0, 1)
            a = a * (1 - 0.5 * (1 - ef) * (1 - r1 ** 2))
            if 'color_pectoral' in sp:
                alb_p = srgb_to_lin(np.clip(sp['color_pectoral'](self), 0, 1))
            else:
                # clear fin: takes the colour of what is behind it, lightly tinted
                # multiplicative tint keeps a clear fin over a dark body dark
                tint = srgb_to_lin(hexcol(p.get('tint', '#d8d0b8')))
                amt = p.get('tint_amt', 0.15)
                alb_p = self.rest['ALB'] * (1 - amt + 1.6 * amt * tint) + 0.03 * amt * tint
            alb_p = alb_p * (1 - 0.12 * rays)[..., None]
            zp = 0.0025 * rays + 0.002 * ef
            Zs = ndimage.gaussian_filter(zp, 0.35 * self.ss)
            gy, gx = np.gradient(Zs)
            np_ = np.stack([-gx * self.ppu, gy * self.ppu, np.ones_like(gx)], -1)
            np_ /= np.linalg.norm(np_, axis=-1, keepdims=True)
            ins = a > 0.02
            _, (iy, ix) = ndimage.distance_transform_edt(~ins, return_indices=True)
            self.pect = dict(A=a, ALB=alb_p[iy, ix], N=np_[iy, ix], base=p['base'],
                             transl=p.get('transl', 0.35))

    # ---- deformation ----------------------------------------------------
    def _wave(self, t):
        sw = self.sp.get('swim', {})
        amp = sw.get('amp', 0.08); lam = sw.get('wavelength', 1.1)
        pivot = sw.get('pivot', 0.25); head = sw.get('head', 0.012)
        body = sw.get('body', 0.02)
        s = np.linspace(self.xs0, self.xs1, 4000)
        q = np.clip((s - pivot) / (1.2 - pivot), 0, None)
        env = head + body * q + amp * q ** sw.get('pow', 2.0)
        zl = env * np.sin(2 * np.pi * (s / lam - t))
        ip = np.argmin(np.abs(s - pivot))
        zl = zl - zl[ip]
        dz = np.gradient(zl, s)
        th = np.arctan(dz)
        Xp = np.concatenate([[0], np.cumsum(np.cos(th[1:]) * np.diff(s))]) + s[0]
        Xp = Xp - Xp[ip] + s[ip]
        return s, Xp, zl, th

    def frame(self, t):
        """Render one frame at phase t in [0,1). Returns RGBA uint8 (facing right)."""
        sp = self.sp
        sw = sp.get('swim', {})
        X, Y = self.X, self.Y
        s_tab, Xp, zl, th = self._wave(t)
        persp = sw.get('persp', 0.9)
        s_of_X = np.interp(X[0], Xp, s_tab)
        th_c = np.interp(s_of_X, s_tab, th)
        zl_c = np.interp(s_of_X, s_tab, zl)
        k = np.clip(1.0 / (1.0 - persp * zl_c), 1 - sw.get('kmax', 0.12), 1 + sw.get('kmax', 0.12))
        yc = sw.get('ycenter', 0.0)
        # caudal lobes cup/spread slightly with the beat
        cup = 1 + sw.get('cup', 0.06) * np.sin(2 * np.pi * (t - 0.15)) * np.clip((s_of_X - 1.0) / 0.2, 0, 1)
        xr = np.broadcast_to(s_of_X[None, :], X.shape)
        yr = (Y - yc) / (k * cup)[None, :] + yc
        coords = np.stack([(self.ys1 - yr) * self.ppu - 0.5, (xr - self.xs0) * self.ppu - 0.5])
        R = self.rest
        samp = lambda a: ndimage.map_coordinates(a, coords, order=1, mode='constant', cval=0.0)
        A = samp(R['A'])
        ALB = np.stack([samp(R['ALB'][..., i]) for i in range(3)], -1)
        N = np.stack([samp(R['N'][..., i]) for i in range(3)], -1)
        TR, KS, SH, AO, FT = (samp(R[k_]) for k_ in ('TR', 'KS', 'SH', 'AO', 'FT'))
        self._ir = samp(R['IR'])
        self._wet = samp(R['WET'])
        # bend: rotate normals about the vertical axis by local angle; fins add a
        # travelling ripple (membrane flexing) that grows toward their edges
        rip = sw.get('fin_ripple', 0.35) * FT * np.sin(2 * np.pi * (xr / sw.get('ripple_len', 0.45) - 2 * t)
                                                       + 3 * yr)
        ang = th_c[None, :] + rip
        c = np.cos(ang); s_ = np.sin(ang)
        nx = N[..., 0] * c - N[..., 2] * s_
        nz = N[..., 0] * s_ + N[..., 2] * c
        N = np.stack([nx, N[..., 1], nz], -1)
        N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
        rgb = self._shade(ALB, N, TR, KS, SH, AO)
        prgb = rgb * A[..., None]

        if self.pect is not None:
            pc = self.pect; pp = sp['pectoral']
            ph = 2 * np.pi * (t * pp.get('rate', 1) + pp.get('phase', 0))
            flap = pp.get('flap', 0.65)
            fold = 1 - flap * (0.5 - 0.5 * np.cos(ph))
            rot = np.deg2rad(pp.get('rot', 12)) * np.sin(ph)
            bx, by = pc['base']
            dx = X - bx; dy = Y - by
            cr, sr = np.cos(-rot), np.sin(-rot)
            lx = dx * cr - dy * sr; ly = dx * sr + dy * cr
            lx = lx / max(fold, 0.15)
            coords2 = np.stack([(self.ys1 - (by + ly)) * self.ppu - 0.5, (bx + lx - self.xs0) * self.ppu - 0.5])
            s2 = lambda a: ndimage.map_coordinates(a, coords2, order=1, mode='constant', cval=0.0)
            Ap = s2(pc['A'])
            ALBp = np.stack([s2(pc['ALB'][..., i]) for i in range(3)], -1)
            Np = np.stack([s2(pc['N'][..., i]) for i in range(3)], -1)
            fang = np.arccos(np.clip(fold, -1, 1)) * np.sign(np.sin(ph) + 1e-6) * 0.8
            cf, sf = np.cos(fang), np.sin(fang)
            nx = Np[..., 0] * cf - Np[..., 2] * sf
            nz = Np[..., 0] * sf + Np[..., 2] * cf
            Np = np.stack([nx, Np[..., 1], np.abs(nz)], -1)
            Np /= np.linalg.norm(Np, axis=-1, keepdims=True) + 1e-9
            ones = np.ones_like(Ap)
            self._wet = ones * 0.5
            ir_save = self._ir; self._ir = ones * 0
            rgbp = self._shade(ALBp, Np, ones * pc['transl'], ones * 0.25, ones * 40, ones)
            self._ir = ir_save
            sh = ndimage.gaussian_filter(Ap, 0.012 * self.ppu)
            sh = np.roll(sh, int(0.01 * self.ppu), axis=0)
            prgb = prgb * (1 - 0.18 * sh * A)[..., None]
            prgb = rgbp * Ap[..., None] + prgb * (1 - Ap[..., None])
            A = Ap + A * (1 - Ap)

        ss = self.ss; H, W = self.H, self.W
        down = lambda a: a.reshape(H, ss, W, ss, *a.shape[2:]).mean(axis=(1, 3))
        A_d = down(A); P_d = down(prgb)
        rgb_d = P_d / np.maximum(A_d[..., None], 1e-6)
        rgb_d = self._tone(rgb_d)
        # underwater grade: slight desaturation and blue-green cast so fish sit in the water
        lum = (rgb_d @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
        g = self.sp.get('grade', 0.6)
        rgb_d = rgb_d + g * 0.10 * (lum - rgb_d)
        rgb_d = rgb_d * (1 + g * (np.array([0.93, 1.0, 1.04]) - 1))
        rgb_d = lin_to_srgb(np.clip(rgb_d, 0, 1))
        out = np.dstack([rgb_d, A_d])
        out = np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)
        out[A_d < 1 / 255.0] = 0
        return np.ascontiguousarray(out[:, ::-1])

    # ---- lighting -------------------------------------------------------
    def _shade(self, alb, N, TR, KS, SH, AO):
        L = np.array([-0.30, 0.88, 0.42]); L /= np.linalg.norm(L)
        V = np.array([0, 0, 1.0])
        Hh = L + V; Hh /= np.linalg.norm(Hh)
        sun = np.array([1.0, 0.96, 0.88]) * 1.25
        sky = np.array([0.55, 0.74, 0.86]) * 0.55
        gnd = np.array([0.50, 0.50, 0.44]) * 0.28
        ndl = N @ L
        wrap = 0.2
        diff = np.clip((ndl + wrap) / (1 + wrap), 0, 1)
        hemi = 0.5 + 0.5 * N[..., 1]
        amb = sky * hemi[..., None] + gnd * (1 - hemi)[..., None]
        ndh = np.clip(N @ Hh, 0, 1)
        wet = 0.6 + 0.8 * self._wet
        spec = KS * (ndh ** SH) * wet + 0.05 * (ndh ** 8)
        fres = (1 - np.clip(N[..., 2], 0, 1)) ** 4
        trans = TR * 0.45
        col = alb * (amb * AO[..., None] + sun * (diff * (0.75 + 0.25 * AO))[..., None]
                     * (1 - 0.35 * TR)[..., None])
        col += alb * (sun * trans[..., None]) * (1 - 0.5 * diff[..., None])
        col += (alb * alb) * sun * (0.22 * (1 - diff) * (1 - TR))[..., None] * AO[..., None]
        col += sun * spec[..., None] * (0.5 + 0.5 * AO[..., None])
        col += sky * 0.08 * fres[..., None] * (1 - 0.7 * TR)[..., None]
        # water ambient: shadowed side picks up the blue-green of the surrounding water
        col += alb * np.array([0.05, 0.12, 0.16]) * ((1 - diff) * AO)[..., None]
        # broad satin sheen of wet skin
        col += sun * (0.05 * np.clip(N @ Hh, 0, 1) ** 6 * (1 - TR))[..., None]
        # iridescence (wrasse, parrotfish...): angle-dependent blue-violet/green sheen
        ir = getattr(self, '_ir', None)
        if ir is not None:
            tt = np.clip(0.5 + 0.9 * N[..., 1] + 0.6 * N[..., 0], 0, 1)
            ic = np.array([0.10, 0.45, 0.55])[None, None, :] * (1 - tt[..., None]) + np.array([0.45, 0.25, 0.75])[None, None, :] * tt[..., None]
            col += ic * (ir * (0.35 + 0.65 * ndh ** 3) * 0.35)[..., None]
        return col

    @staticmethod
    def _tone(c):
        k = 0.85
        return np.where(c < k, c, k + (1 - k) * (1 - np.exp(-(c - k) / (1 - k))))
