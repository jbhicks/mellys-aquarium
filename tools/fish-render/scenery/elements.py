"""Procedural reef elements.  Each generator returns a scenecore.Elem.
Sizes are in output (720p) pixels; ss = supersampling."""
import math
import numpy as np
from scipy import ndimage
from scenecore import (Elem, smoothstep, srgb_to_lin, hexcol, mix, catmull_rom, hash2, value_noise,
                       fbm, ridged, worley, warp, rng)

L = lambda h: srgb_to_lin(hexcol(h))

def lerp3(c1, c2, t):
    return c1[None, None, :] * (1 - t[..., None]) + c2[None, None, :] * t[..., None]

# ----------------------------------------------------------------- primitives
def tube(e, pts, r0, r1, z0=0.0, flat=1.0, pad=2.0):
    """Rasterise a tapered tube along polyline pts (px).  Returns full-size
    (a, z, s, side) arrays: alpha, surface height, param along tube 0..1,
    signed cross-section coordinate -1..1."""
    pts = np.asarray(pts, np.float32)
    seg_len = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    cum = np.concatenate([[0], np.cumsum(seg_len)]); tot = max(cum[-1], 1e-6)
    rmax = max(r0, r1)
    x0 = max(0, int((pts[:, 0].min() - rmax - pad) * e.ss)); x1 = min(e.shape[1], int((pts[:, 0].max() + rmax + pad) * e.ss) + 1)
    y0 = max(0, int((pts[:, 1].min() - rmax - pad) * e.ss)); y1 = min(e.shape[0], int((pts[:, 1].max() + rmax + pad) * e.ss) + 1)
    A = np.zeros(e.shape, np.float32); Z = np.zeros(e.shape, np.float32)
    S = np.zeros(e.shape, np.float32); SD = np.zeros(e.shape, np.float32)
    if x1 <= x0 or y1 <= y0:
        return A, Z, S, SD
    X = e.X[y0:y1, x0:x1]; Y = e.Y[y0:y1, x0:x1]
    best = np.full(X.shape, -1e9, np.float32)
    bs = np.zeros(X.shape, np.float32); bsd = np.zeros(X.shape, np.float32); ba = np.zeros(X.shape, np.float32)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        ab = b - a; l2 = float(ab @ ab) + 1e-9
        t = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1]) / l2, 0, 1)
        px = X - (a[0] + t * ab[0]); py = Y - (a[1] + t * ab[1])
        d = np.sqrt(px * px + py * py)
        s = (cum[i] + t * seg_len[i]) / tot
        r = r0 + (r1 - r0) * s
        inside = r - d
        zz = z0 + flat * np.sqrt(np.clip(r * r - d * d, 0, None))
        cand = np.where(inside > -1.0 / e.ss, zz, -1e9)
        upd = cand > best
        best = np.where(upd, cand, best)
        bs = np.where(upd, s, bs)
        cross = (px * (-ab[1]) + py * ab[0]) / math.sqrt(l2)
        bsd = np.where(upd, cross / np.maximum(r, 1e-3), bsd)
        ba = np.maximum(ba, np.clip(inside * e.ss + 0.5, 0, 1))
    A[y0:y1, x0:x1] = ba
    Z[y0:y1, x0:x1] = np.where(best > -1e8, best, 0)
    S[y0:y1, x0:x1] = bs; SD[y0:y1, x0:x1] = bsd
    return A, Z, S, SD

def ellipsoid(e, cx, cy, rx, ry, rz, z0=0.0, ang=0.0, pad=1.0):
    ca, sa = math.cos(ang), math.sin(ang)
    rr = max(rx, ry) + pad
    x0 = max(0, int((cx - rr) * e.ss)); x1 = min(e.shape[1], int((cx + rr) * e.ss) + 1)
    y0 = max(0, int((cy - rr) * e.ss)); y1 = min(e.shape[0], int((cy + rr) * e.ss) + 1)
    A = np.zeros(e.shape, np.float32); Z = np.zeros(e.shape, np.float32)
    if x1 <= x0 or y1 <= y0:
        return A, Z
    X = e.X[y0:y1, x0:x1] - cx; Y = e.Y[y0:y1, x0:x1] - cy
    u = (X * ca + Y * sa) / rx; v = (-X * sa + Y * ca) / ry
    q = 1 - u * u - v * v
    A[y0:y1, x0:x1] = np.clip(q * min(rx, ry) * 0.5 * e.ss + 0.5, 0, 1)
    Z[y0:y1, x0:x1] = z0 + rz * np.sqrt(np.clip(q, 0, 1))
    return A, Z

def aa(f, scale, ss):
    return np.clip(f * scale * ss + 0.5, 0, 1)

def up_facing(z, ss, smooth=1.5):
    zs = ndimage.gaussian_filter(z, smooth * ss)
    gy, gx = np.gradient(zs)
    n = np.stack([-gx * ss, gy * ss, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n[..., 1]

# ----------------------------------------------------------------- rock texture
BASALT = ['#46423e', '#524b44', '#45464a', '#5a524a', '#3a3838']
CORALLINE = ['#9a7082', '#8e6a80', '#a8808a', '#8a6876', '#a6787a']

def rock_surface(e, f, scale, seed, crust=0.35, turf=0.3, facet_cell=None, base_col=None):
    """Give a rock body (inside field f>0, dome scale 'scale' px) basalt
    texture: angular facets, holes and vesicles, coralline-algae crusts and
    turf algae on up-facing surfaces, sand/limestone specks."""
    X, Y = e.X, e.Y
    R = rng(seed)
    a = aa(f, scale * 0.5, e.ss)
    z = scale * 0.6 * np.sqrt(np.clip(f, 0, 1))
    fc = facet_cell or scale * 0.45
    F1, F2, cid = worley(X, Y, fc, seed)
    z = z + 0.16 * scale * np.clip((F2 - F1) / fc, 0, 0.5)          # angular facets with creases
    G1, G2, _ = worley(X, Y, fc * 0.35, seed + 1)
    z = z + 0.05 * scale * np.clip((G2 - G1) / (fc * 0.35), 0, 0.5)
    z = z + 2.4 * ridged(X, Y, 1 / 10.0, 3, seed + 3) + 0.7 * fbm(X, Y, 1 / 2.2, 2, seed + 4)
    # larger erosion holes
    H1, _, hr = worley(X, Y, scale * 0.35, seed + 8)
    hole = smoothstep(scale * 0.09, scale * 0.03, H1) * (hr < 0.35)
    z = z - scale * 0.12 * hole
    # vesicles (gas bubbles in the lava)
    v1, _, vr = worley(X, Y, 2.6, seed + 10)
    ves = smoothstep(0.8, 0.25, v1) * (vr < 0.5) * smoothstep(0.35, 0.65, fbm(X, Y, 1 / 25, 2, seed + 11))
    z = z - 1.0 * ves
    cols = [L(c) for c in (base_col or BASALT)]
    t = fbm(X, Y, 1 / 40, 3, seed + 12)
    alb = lerp3(cols[0], cols[1], smoothstep(0.3, 0.7, t))
    alb = mix(alb, cols[2], smoothstep(0.55, 0.75, fbm(X, Y, 1 / 25, 2, seed + 13)) * 0.6)
    alb = alb * (0.85 + 0.15 * cid[..., None]) * (0.85 + 0.3 * fbm(X, Y, 1 / 2.5, 2, seed + 14))[..., None]
    alb = alb * (1 - 0.5 * ves)[..., None] * (1 - 0.5 * hole)[..., None]
    up = up_facing(z, e.ss)
    # turf algae film (olive-brown fuzz) covers much of the lit rock
    tn = fbm(X, Y, 1 / 18, 3, seed + 30)
    tm = smoothstep(0.0, 0.6, up + 0.3) * smoothstep(0.3, 0.6, tn) * min(1.0, turf * 1.6)
    tcol = lerp3(L('#6a6440'), L('#7c764a'), fbm(X, Y, 1 / 6, 2, seed + 31))
    alb = mix(alb, tcol * (0.8 + 0.4 * fbm(X, Y, 1 / 1.2, 1, seed + 32))[..., None], tm * 0.85)
    # coralline algae crusts: lumpy, chalky pink/mauve patches, mostly on upper faces
    cn = fbm(X, Y, 1 / 14, 4, seed + 20) + 0.12 * up
    thr = 0.76 - 0.16 * crust
    cm = smoothstep(thr, thr + 0.04, cn) * a * (1 - 0.5 * hole)
    cc = L(CORALLINE[R.integers(len(CORALLINE))]); cc2 = L(CORALLINE[R.integers(len(CORALLINE))])
    ccol = lerp3(cc, cc2, fbm(X, Y, 1 / 10, 2, seed + 21)) * 0.85
    ccol = ccol * 0.75 + alb * 0.25
    ccol = ccol * (0.85 + 0.3 * fbm(X, Y, 1 / 1.8, 2, seed + 22))[..., None]
    rim = smoothstep(thr + 0.0, thr + 0.03, cn) * smoothstep(thr + 0.09, thr + 0.04, cn)
    ccol = ccol * (1 + 0.2 * rim)[..., None]
    alb = mix(alb, ccol, cm)
    z = z + 0.9 * cm + 0.5 * cm * fbm(X, Y, 1 / 3, 2, seed + 23)
    # pale specks (sand grains, limestone bits) caught on ledges
    sp = (value_noise(X, Y, 1 / 1.1, seed + 40) > 0.94) * smoothstep(0.3, 0.8, up)
    alb = mix(alb, L('#cfc6a8'), sp * 0.6)
    e.put(a, z, alb, ks=np.full(e.shape, 0.10, np.float32), sh=np.full(e.shape, 16, np.float32))
    return e

def rock(w, h, ss, seed, crust=0.35, turf=0.3, flat_top=0.0, lump=0.28):
    e = Elem(w, h, ss); X, Y = e.X, e.Y
    cx, cy = w / 2, h * 1.25
    rx, ry = w * 0.45, h * 1.12
    Xw, Yw = warp(X, Y, lump * 0.7 * min(w, h), 1.4 / min(w, h), seed)
    f = 1 - ((Xw - cx) / rx) ** 2 - ((Yw - cy) / ry) ** 2
    m = min(w, h) * 0.12
    f = f - 3 * (smoothstep(m, 0, Y) + smoothstep(m, 0, X) + smoothstep(w - m, w, X)) ** 2
    if flat_top:
        f = np.minimum(f, (Y - h * (1 - 0.98 * (1 - flat_top * 0.3))) / (h * 0.2) + 1)
    f = f + 0.12 * (ridged(X, Y, 2.5 / min(w, h), 2, seed + 1) - 0.5)
    rock_surface(e, f, min(rx, ry), seed, crust, turf)
    e.nsmooth = 0.5
    return e

def ledge(w, h, ss, seed, top_pts, bot_pts, crust=0.4):
    """Rocky ledge.  top_pts/bot_pts: (x, y) silhouette profiles in local px;
    bot above top-of-sand gives an overhang."""
    e = Elem(w, h, ss); X, Y = e.X, e.Y
    tp = np.array(top_pts, float); bp = np.array(bot_pts, float)
    Xw, Yw = warp(X, Y, 10, 1 / 30, seed)
    T = np.interp(Xw, tp[:, 0], tp[:, 1]) + 3 + 6 * (fbm(X, Y * 0, 1 / 20, 3, seed + 1) - 0.5)
    B = np.interp(Xw, bp[:, 0], bp[:, 1]) + 5 * (fbm(X, Y * 0 + 3, 1 / 18, 3, seed + 2) - 0.5)
    c = (T + B) / 2; hh = np.maximum((B - T) / 2, 1)
    v = (Yw - c) / hh
    inside_x = (Xw >= tp[0, 0]) & (Xw <= tp[-1, 0])
    f = (1 - v * v) * inside_x - (~inside_x) * 1.0
    rock_surface(e, f, float(np.median(hh)) * 1.2, seed, crust, 0.35)
    return e

# ----------------------------------------------------------------- corals
def cauliflower(w, h, ss, seed, palette=None):
    """Pocillopora meandrina: rounded bush of thick, lumpy, flattened branches
    studded with verrucae."""
    R = rng(seed)
    e = Elem(w, h, ss); X, Y = e.X, e.Y
    cx, cy = w / 2, h * 1.0
    rx, ry = w * 0.47, h * 0.95
    pal = palette or R.choice([('#cdb894', '#e2cfb0'), ('#b89878', '#d4b498'), ('#c4a09a', '#dcbab4'),
                               ('#aaa078', '#cfc49c')])
    c0, c1 = L(pal[0]), L(pal[1])
    # dark interior first (gaps between branches read as deep shadow)
    q = 1 - ((X - cx) / rx) ** 2 - ((Y - cy) / ry) ** 2
    e.put(aa(q, min(rx, ry) * 0.4, ss) * 0.98, np.sqrt(np.clip(q, 0, 1)) * rx * 0.25,
          L('#3a2f26') + 0 * X[..., None])
    rb = w / 12.0
    n = int(2.6 * (rx * ry) / (rb * rb))
    pts = []
    while len(pts) < n:
        x = R.uniform(cx - rx, cx + rx); y = R.uniform(cy - ry, cy)
        qq = 1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2
        if qq > 0.02:
            pts.append((x, y, qq))
    pts.sort(key=lambda p: p[2])
    for x, y, qq in pts:
        r = rb * R.uniform(0.7, 1.2) * (0.8 + 0.4 * qq)
        ang = math.atan2(y - cy, x - cx) + R.normal(0, 0.2)
        A, Z = ellipsoid(e, x, y, r * 1.25, r * 0.95, r * 0.9, z0=math.sqrt(qq) * rx * 0.45, ang=ang)
        t = R.uniform(0, 1)
        col = c0 * (1 - t) + c1 * t
        col = col * R.uniform(0.85, 1.1)
        e.put(A, Z, col + 0 * X[..., None], zmode='max')
    # verrucae bumps + polyp pores
    F1, _, _ = worley(X, Y, rb * 0.32, seed + 5)
    bump = smoothstep(0.5 * rb * 0.32, 0.0, F1)
    coral = e.a * (e.z > rx * 0.25 * 0.9)
    e.z = e.z + coral * bump * rb * 0.18
    pores = value_noise(X, Y, 1 / 0.7, seed + 6)
    e.alb = e.alb * (1 - 0.12 * coral * (pores > 0.6))[..., None] * (1 + 0.1 * coral * bump)[..., None]
    # tips paler/pinker
    up = up_facing(e.z, ss)
    e.alb = mix(e.alb, c1 * 1.05, smoothstep(0.4, 0.9, up) * coral * 0.4)
    e.ks[:] = 0.08; e.sh[:] = 14
    return e

def lobe_coral(w, h, ss, seed, palette=None):
    """Porites lobata: massive smooth lumpy mound, fine pores, parrotfish bite
    scars, a few Christmas-tree worms."""
    R = rng(seed)
    e = Elem(w, h, ss); X, Y = e.X, e.Y
    pal = palette or R.choice([('#b4ac6a', '#9c9458'), ('#a89c66', '#8e8656'), ('#a6a07a', '#8f8a74'),
                               ('#b0a070', '#988a60')])
    c0, c1 = L(pal[0]), L(pal[1])
    # main dome, then lobes sitting on its surface (big hummocks + smaller bumps)
    A, Z = ellipsoid(e, w / 2, h, w * 0.47, h * 0.82, w * 0.3, z0=0)
    e.put(A * (Y < h), Z, lerp3(c0, c1, fbm(X, Y, 1 / 30, 2, seed + 1)), zmode='max')
    nl = int(R.integers(6, 11))
    for i in range(nl):
        u = R.uniform(-0.8, 0.8); lx = w / 2 + u * w * 0.47
        lr = R.uniform(0.13, 0.26) * w
        surf = h - h * 0.82 * math.sqrt(max(0.0, 1 - u * u))
        ly = surf + lr * R.uniform(0.35, 0.7)
        ry = lr * R.uniform(0.6, 0.8)
        A, Z = ellipsoid(e, lx, ly, lr, ry, lr * 0.6, z0=w * 0.3 * math.sqrt(max(0.0, 1 - u * u)) * 0.8)
        A = A * (Y < h)
        col = lerp3(c0, c1, fbm(X, Y, 1 / 30, 2, seed + 10 + i)) * R.uniform(0.92, 1.06)
        e.put(A, Z, col, zmode='max')
    e.z = e.z + 2.0 * (fbm(X, Y, 1 / 14, 3, seed + 2) - 0.5) * e.a
    # knobby lumps / short columns typical of P. lobata
    K1, K2, kr = worley(X, Y, w * 0.07, seed + 7)
    knob = np.clip(1 - K1 / (w * 0.07 * 0.6), 0, 1) ** 1.5 * (0.6 + 0.4 * kr)
    e.z = e.z + w * 0.03 * knob * e.a
    e.alb = e.alb * (1 + 0.06 * (knob - 0.4))[..., None]
    F1, F2, _ = worley(X, Y, 1.0, seed + 3)
    e.z = e.z - 0.25 * smoothstep(0.35, 0.0, F1) * e.a
    e.alb = e.alb * (1 - 0.1 * smoothstep(0.3, 0.0, F1))[..., None]
    e.z = e.z + 0.6 * fbm(X, Y, 1 / 2.5, 2, seed + 12) * e.a
    patch = fbm(X, Y, 1 / 22, 3, seed + 13)
    e.alb = mix(e.alb, L('#8e9a5c'), smoothstep(0.55, 0.75, patch) * 0.5 * e.a)     # greener patches
    e.alb = mix(e.alb, L('#a08a62'), smoothstep(0.45, 0.25, patch) * 0.4 * e.a)     # browner patches
    # colour tint toward edges (purple/blue tinge common on P. lobata)
    edge = 1 - smoothstep(0, w * 0.06, ndimage.distance_transform_edt(e.a > 0.5) / ss)
    e.alb = mix(e.alb, L('#8c8aa0'), edge * 0.25)
    # parrotfish bite scars: small pale paired scrapes
    for i in range(R.integers(2, 6)):
        bx, by = R.uniform(0.2, 0.8) * w, R.uniform(0.2, 0.8) * h
        for k in (-1, 1):
            A, _ = ellipsoid(e, bx + k * 1.4, by, 1.2, 2.0, 0.3)
            e.alb = mix(e.alb, L('#ddd6c4'), A * e.a * 0.85)
    # Christmas tree worms (Spirobranchus) - tiny coloured spirals
    for i in range(R.integers(1, 4)):
        bx, by = R.uniform(0.15, 0.85) * w, R.uniform(0.2, 0.85) * h
        col = L(R.choice(['#d8503a', '#3a6ad0', '#e8c040', '#f0ece0', '#c050a0']))
        for k in (-1, 1):
            A, Z = ellipsoid(e, bx + k * 0.6, by, 0.5, 0.9, 0.8, z0=0)
            sel = A * (e.a > 0.9)
            e.alb = mix(e.alb, col, sel); e.z = e.z + Z * sel * 0.8
    e.ks[:] = 0.03; e.sh[:] = 10
    return e

def finger_coral(w, h, ss, seed, palette=None):
    """Porites compressa thicket: blunt finger-like branches."""
    R = rng(seed)
    e = Elem(w, h, ss); X, Y = e.X, e.Y
    pal = palette or R.choice([('#c9b583', '#b39c6c'), ('#bfae86', '#a8946c'), ('#b8a888', '#9c8c74')])
    c0, c1 = L(pal[0]), L(pal[1])
    q = 1 - ((X - w / 2) / (w * 0.5)) ** 2 - ((Y - h) / (h * 0.85)) ** 2
    e.put(aa(q, w * 0.1, ss) * 0.97, np.zeros_like(X), L('#3c3428') + 0 * X[..., None])
    fingers = []
    nf = int(w / 3.3)
    for i in range(nf):
        bx = R.uniform(0.03, 0.97) * w
        env = 1 - ((bx - w / 2) / (w * 0.55)) ** 2
        top = h - h * max(0.25, env) * R.uniform(0.75, 1.0)
        zz = R.uniform(0, 12)
        fingers.append((bx, top, zz))
    fingers.sort(key=lambda f: f[2])
    for bx, top, zz in fingers:
        r = R.uniform(2.2, 3.4)
        tilt = (bx - w / 2) / w * 0.6 + R.normal(0, 0.12)
        n = 6
        ys = np.linspace(h + 2, top, n)
        xs = bx + np.cumsum(np.r_[0, np.full(n - 1, (ys[0] - ys[1]) * tilt)]) + R.normal(0, 0.8, n)
        pts = np.stack([xs, ys], 1)
        A, Z, S, SD = tube(e, pts, r * 1.15, r, z0=zz)
        col = lerp3(c1, c0, np.clip(S * 1.3, 0, 1))
        e.put(A, Z, col, zmode='max')
        if R.uniform() < 0.45:   # fork near the top
            k = int(n * 0.55)
            fx = pts[k:].copy(); fx[:, 0] += np.linspace(0, R.choice([-1, 1]) * R.uniform(4, 8), len(fx))
            fx[:, 1] += np.linspace(0, R.uniform(2, 8), len(fx))
            A, Z, S, SD = tube(e, fx, r, r * 0.9, z0=zz - 1)
            e.put(A, Z, lerp3(c1, c0, np.clip(0.6 + S * 0.5, 0, 1)), zmode='max')
    coral = e.a * (e.z > 0.5)
    e.alb = e.alb * (1 - 0.12 * coral * (value_noise(X, Y, 1 / 0.8, seed + 4) > 0.6))[..., None]
    e.z = e.z + 0.3 * coral * fbm(X, Y, 1 / 1.5, 2, seed + 5)
    e.ks[:] = 0.07; e.sh[:] = 12
    return e

def montipora(w, h, ss, seed, palette=None, n=6):
    """Montipora capitata (rice coral) plating tiers seen from slightly above:
    each plate shows its upper surface, a pale growing rim and a thin dark
    underside edge."""
    R = rng(seed)
    e = Elem(w, h, ss); X, Y = e.X, e.Y
    pal = palette or R.choice([('#7e5a40', '#cfae8a'), ('#76586a', '#bca2b8'), ('#86684a', '#d0b890')])
    c0, rimc = L(pal[0]), L(pal[1])
    plates = []
    for i in range(n):
        rx = R.uniform(0.22, 0.4) * w
        px = R.uniform(rx * 0.9, w - rx * 0.9)
        py = h * (0.18 + 0.7 * i / max(n - 1, 1)) + R.normal(0, 2)
        plates.append((px, py, rx))
    plates.sort(key=lambda p: p[1])        # upper (further) plates first
    for k, (px, py, rx) in enumerate(plates):
        ry = rx * R.uniform(0.28, 0.4)
        Xw, Yw = warp(X, Y, rx * 0.18, 1 / (rx * 0.5), seed + k * 7)
        u = (Xw - px) / rx; v = (Yw - py) / ry
        q = 1 - u * u - v * v
        q = q - 0.3 * smoothstep(0.55, 0.85, fbm(X, Y, 1 / (rx * 0.25), 2, seed + k))     # ragged lobed margin
        A = aa(q, ry * 0.3, ss)
        zz = k * 4.0
        Z = zz + (v + 1) * ry * 0.45 + 0.6 * np.sqrt(np.clip(q, 0, 1)) * ry * 0.3   # tilted toward viewer = up-facing
        rim = smoothstep(0.22, 0.0, q)
        col = c0 * (0.8 + 0.35 * fbm(X, Y, 1 / 5, 2, seed + k + 50))[..., None]
        col = mix(col, rimc, rim * 0.8)
        # concentric growth bands
        rr = np.sqrt(np.clip(u * u + v * v, 0, 4))
        col = col * (0.93 + 0.07 * np.sin(rr * 22))[..., None]
        e.put(A, Z, col)
        # underside edge (plate thickness) just below the front rim
        q2 = 1 - u * u - ((Yw - py - 2.0) / ry) ** 2
        Au = aa(q2, ry * 0.3, ss) * (1 - A) * (Yw > py)
        e.put(Au, Z * 0 + zz, L('#2e2620') + 0 * X[..., None])
    # papillae / verrucae texture
    F1, _, _ = worley(X, Y, 1.3, seed + 9)
    e.z = e.z + 0.45 * smoothstep(0.6, 0.0, F1) * e.a
    e.alb = e.alb * (1 + 0.12 * smoothstep(0.6, 0.0, F1) * e.a)[..., None]
    e.ks[:] = 0.06; e.sh[:] = 10
    e.nsmooth = 0.6
    return e

def brain_mound(w, h, ss, seed, palette=None):
    """Brain-like meandroid mound (e.g. Leptoria/Platygyra look)."""
    R = rng(seed)
    e = Elem(w, h, ss); X, Y = e.X, e.Y
    pal = palette or R.choice([('#8a8352', '#cfc39c'), ('#7c7a56', '#c8c0a0'), ('#90785a', '#d4c4a4')])
    ridge_c, val_c = L(pal[0]), L(pal[1])
    cx, cy = w / 2, h
    rx, ry = w * 0.48, h * 0.98
    Xw, Yw = warp(X, Y, w * 0.08, 1.5 / w, seed)
    q = 1 - ((Xw - cx) / rx) ** 2 - ((Yw - cy) / ry) ** 2
    A = aa(q, min(rx, ry) * 0.5, ss)
    Z = min(rx, ry) * 0.6 * np.sqrt(np.clip(q, 0, 1))
    # meanders from a Gray-Scott labyrinth, foreshortened toward the silhouette
    from rd import labyrinth
    lab = labyrinth()
    n = lab.shape[0]
    sq = np.sqrt(np.clip(q, 0.04, 1)) ** 0.6
    u = (X - cx) / sq * 2.2 + seed * 37.0; v = (Y - cy) / sq * 2.2 + seed * 11.0
    rid = ndimage.map_coordinates(lab, [v % n, u % n], order=1, mode='wrap')
    rid = smoothstep(0.35, 0.75, rid)
    Z = Z + 2.0 * rid
    col = lerp3(val_c, ridge_c, rid)
    col = col * (0.9 + 0.2 * fbm(X, Y, 1 / 18, 2, seed + 5))[..., None]
    e.put(A, Z, col)
    e.ks[:] = 0.08; e.sh[:] = 14
    e.nsmooth = 0.4
    return e

def sea_fan(w, h, ss, seed, color='#7a4470'):
    """Gorgonian fan: branching tree + anastomosing mesh, face-on."""
    R = rng(seed)
    e = Elem(w, h, ss); X, Y = e.X, e.Y
    col = L(color)
    # fan outline
    cx, cy = w / 2, h
    Xw, Yw = warp(X, Y, w * 0.1, 2 / w, seed)
    q = 1 - ((Xw - cx) / (w * 0.48)) ** 2 - ((Yw - (h * 0.92)) / (h * 0.9)) ** 2
    fan = smoothstep(0.0, 0.08, q)
    # mesh: Voronoi edges
    Xs, Ys = warp(X, Y * 0.6, 2, 1 / 8, seed + 2)
    F1, F2, _ = worley(Xs, Ys, 2.6, seed + 1)
    mesh = smoothstep(0.5, 0.2, F2 - F1) * fan
    mesh = mesh * (Y < h * 0.92)
    e.put(mesh * 0.92, 0.6 * mesh, col * 0.95 + 0 * X[..., None], tr=0.4 * mesh)
    # branches
    def branch(x, y, ang, length, r, depth):
        if depth > 6 or length < 4:
            return
        n = 5
        pts = [(x, y)]
        for i in range(n):
            ang += R.normal(0, 0.08)
            x += math.sin(ang) * length / n; y -= math.cos(ang) * length / n
            pts.append((x, y))
        A, Z, S, SD = tube(e, pts, r, r * 0.8, z0=1.0)
        A = A * (np.clip(q + 0.15, 0, 1) > 0)
        e.put(A, Z, col + 0 * X[..., None], tr=0.25 * A)
        for k in range(2):
            branch(x, y, ang * 0.7 + R.uniform(0.2, 0.45) * (1 if k else -1), length * R.uniform(0.65, 0.85), r * 0.78, depth + 1)
    for k in (-1, 0, 1):
        branch(cx + k * 3, h, 0.35 * k, h * 0.26, max(1.4, w * 0.016), 0)
    e.alb = e.alb * (0.85 + 0.3 * fbm(X, Y, 1 / 10, 2, seed + 3))[..., None]
    e.ks[:] = 0.05; e.sh[:] = 10; e.nsmooth = 0.3
    return e

# ----------------------------------------------------------------- algae / invertebrates
def halimeda(w, h, ss, seed):
    """Halimeda: chains of calcified green kidney-shaped segments."""
    R = rng(seed)
    e = Elem(w, h, ss); X, Y = e.X, e.Y
    segs = []
    def chain(x, y, ang, r, depth, zz):
        for i in range(R.integers(3, 6)):
            segs.append((x, y, r, ang, zz + R.uniform(0, 2)))
            ang += R.normal(0, 0.25)
            x += math.sin(ang) * r * 1.5; y -= math.cos(ang) * r * 1.5
            r *= 0.95
            if r < 1.6 or y < 2:
                return
            if R.uniform() < 0.3 and depth < 3:
                chain(x, y, ang + R.choice([-1, 1]) * R.uniform(0.4, 0.8), r * 0.9, depth + 1, zz + 1)
    for k in range(R.integers(3, 5)):
        chain(w / 2 + R.normal(0, w * 0.06), h - 1, R.normal(0, 0.5), R.uniform(3.0, 4.2), 0, R.uniform(0, 4))
    segs.sort(key=lambda s: s[4])
    gc = [L('#5c9636'), L('#6ea444'), L('#4f8a34')]
    for x, y, r, ang, zz in segs:
        A, Z = ellipsoid(e, x, y, r * 1.2, r * 0.85, r * 0.35, z0=zz, ang=ang)
        d = ndimage.distance_transform_edt(A > 0.5) / ss if A.any() else A
        edge = smoothstep(1.0, 0.2, d) * (A > 0.1)
        col = gc[R.integers(3)] * R.uniform(0.9, 1.1)
        c = mix(col + 0 * X[..., None], L('#c8d4a0'), edge * 0.6)
        e.put(A, Z, c, tr=0.15 * A)
    e.ks[:] = 0.06; e.sh[:] = 12
    return e

def codium(w, h, ss, seed):
    """Codium: dark-green, velvety, dichotomously branching fingers."""
    R = rng(seed)
    e = Elem(w, h, ss); X, Y = e.X, e.Y
    col = L(R.choice(['#3c5f2a', '#456a2e', '#35582a']))
    def br(x, y, ang, length, r, depth, zz):
        n = 4
        pts = [(x, y)]
        for i in range(n):
            ang += R.normal(0, 0.1)
            x += math.sin(ang) * length / n; y -= math.cos(ang) * length / n
            pts.append((x, y))
        A, Z, S, SD = tube(e, pts, r, r * 0.95, z0=zz)
        e.put(A, Z, col * R.uniform(0.9, 1.1) + 0 * X[..., None], zmode='max')
        if depth < 3:
            for s in (-1, 1):
                br(x, y, ang + s * R.uniform(0.3, 0.6), length * R.uniform(0.7, 0.9), r * 0.92, depth + 1, zz + R.uniform(-2, 2))
    br(w / 2, h, 0, h * 0.3, min(w, h) * 0.045 + 1.5, 0, 4)
    fuzz = fbm(X, Y, 1 / 0.8, 2, seed + 2)
    e.alb = e.alb * (0.85 + 0.3 * fuzz)[..., None]
    e.z = e.z + 0.3 * fuzz * e.a
    e.ks[:] = 0.03; e.sh[:] = 6
    return e

def collector_urchin(w, ss, seed):
    """Tripneustes gratilla: dark maroon test, short pale-tipped spines,
    often 'collecting' bits of debris on top."""
    R = rng(seed)
    h = w * 0.8
    e = Elem(w, h, ss); X, Y = e.X, e.Y
    r = w * 0.36; cx, cy = w / 2, h - r * 0.75
    A, Z = ellipsoid(e, cx, cy, r, r * 0.85, r * 0.8)
    e.put(A, Z, L('#3e1a2a') + 0 * X[..., None])
    for i in range(int(r * 9)):
        th = R.uniform(-math.pi, math.pi); ph = R.uniform(0, 1)
        sx, sy = math.sin(th) * math.sqrt(1 - ph * ph), -math.cos(th) * math.sqrt(1 - ph * ph)
        if sy > 0.6:
            continue
        x0, y0 = cx + sx * r * 0.95, cy + sy * r * 0.82
        ln = r * R.uniform(0.35, 0.55)
        pts = [(x0, y0), (x0 + sx * ln, y0 + sy * ln)]
        A, Z, S, SD = tube(e, pts, 0.75, 0.45, z0=ph * r * 0.8)
        col = lerp3(L('#4a2232'), L(R.choice(['#e2b090', '#f0e0d0', '#d89a70'])), smoothstep(0.55, 1.0, S))
        e.put(A, Z, col, zmode='max')
    for i in range(R.integers(2, 5)):          # debris: shell / coral bits / algae
        A, Z = ellipsoid(e, cx + R.normal(0, r * 0.35), cy - r * R.uniform(0.6, 0.9), R.uniform(1.5, 3), R.uniform(1, 2),
                         1.5, z0=r * 0.8, ang=R.uniform(0, 3))
        e.put(A, Z, L(R.choice(['#d8d0bc', '#c8b49a', '#6a7a3a'])) + 0 * X[..., None])
    e.ks[:] = 0.15; e.sh[:] = 30
    return e

def pencil_urchin(w, ss, seed):
    """Heterocentrotus mamillatus (red slate-pencil urchin)."""
    R = rng(seed)
    h = w * 0.75
    e = Elem(w, h, ss); X, Y = e.X, e.Y
    r = w * 0.2; cx, cy = w / 2, h - r * 1.1
    spines = []
    for i in range(16):
        th = -math.pi / 2 + (i / 15 - 0.5) * math.pi * 1.25 + R.normal(0, 0.08)
        spines.append((th, R.uniform(0, 1)))
    spines.sort(key=lambda s: s[1])
    for th, zz in spines[:8]:
        _spine(e, cx, cy, r, th, zz * r * 0.5, R, X)
    A, Z = ellipsoid(e, cx, cy, r, r * 0.85, r * 0.8, z0=r * 0.3)
    tub = smoothstep(0.5, 0.1, worley(X, Y, 2.2, seed)[0])
    e.put(A, Z + 0.6 * tub, (L('#6a2a2a') * (1 + 0.3 * tub)[..., None]))
    for th, zz in spines[8:]:
        _spine(e, cx, cy, r, th, r * 0.6 + zz * r * 0.5, R, X)
    e.ks[:] = 0.1; e.sh[:] = 20
    return e

def _spine(e, cx, cy, r, th, z0, R, X):
    ln = r * R.uniform(1.4, 1.9)
    x0, y0 = cx + math.cos(th) * r * 0.8, cy + math.sin(th) * r * 0.7
    pts = [(x0, y0), (x0 + math.cos(th) * ln, y0 + math.sin(th) * ln)]
    A, Z, S, SD = tube(e, pts, r * 0.2, r * 0.17, z0=z0)
    band = 0.5 + 0.5 * np.cos(S * 18)
    col = lerp3(L('#9a2e22'), L('#c8604a'), band * 0.4)
    col = mix(col, L('#d8b8a0'), smoothstep(0.85, 1.0, S))
    e.put(A, Z, col, zmode='max')
