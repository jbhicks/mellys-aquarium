"""Animated sprites: sea grass, Sargassum-like limu, anemone.  t in [0,1)."""
import math
import numpy as np
from scenecore import Elem, Layer, hexcol, mix, smoothstep, fbm, rng
from elements import tube, ellipsoid, L, lerp3

def surge(x):
    """Ocean surge: quick push one way, slower drift back (asymmetric), unit amplitude."""
    return (math.sin(x) + 0.32 * math.sin(2 * x + 0.9)) / 1.18

def _sway_path(x0, y0, length, ang0, t, amp, phase, n=12, stiff=1.5, curl=0.0):
    pts = [(x0, y0)]; x, y = x0, y0
    for i in range(1, n + 1):
        s = i / n
        ang = ang0 + curl * s + amp * s ** stiff * surge(2 * math.pi * (t - 0.22 * s) + phase) \
            + amp * 0.12 * s * s * math.sin(4 * math.pi * t + 5 * s + phase * 3)
        x += math.sin(ang) * length / n; y -= math.cos(ang) * length / n
        pts.append((x, y))
    return np.array(pts)

def seagrass(w, h, ss, t, seed=0, n=22):
    R = rng(seed)
    e = Elem(w, h, ss); X = e.X
    blades = []
    for i in range(n):
        blades.append(dict(x=w / 2 + R.normal(0, w * 0.17), len=R.uniform(0.4, 0.97) * h * 0.95,
                           ang=R.normal(0, 0.3), ph=R.normal(0, 0.45), z=R.uniform(0, 6),
                           wd=R.uniform(1.4, 2.0), col=R.integers(3)))
    blades.sort(key=lambda b: b['z'])
    cols = [(L('#4f6e2e'), L('#8a9046')), (L('#5a7834'), L('#9a9a52')), (L('#465f2a'), L('#7f7e40'))]
    for b in blades:
        pts = _sway_path(b['x'], h, b['len'], b['ang'], t, 0.32, b['ph'], curl=b['ang'] * 0.6)
        A, Z, S, SD = tube(e, pts, b['wd'], b['wd'] * 0.4, z0=b['z'], flat=0.35)
        c0, c1 = cols[b['col']]
        col = lerp3(c0, c1, np.clip(S ** 1.3, 0, 1))
        col = mix(col, L('#b0a868'), smoothstep(0.6, 0.95, np.abs(SD)) * 0.35)      # pale blade margins
        col = col * (0.85 + 0.3 * fbm(e.X, e.Y, 1 / 3, 2, seed + int(b['z'] * 10)))[..., None]
        e.put(A, Z, col, tr=0.45 * A)
    e.ks[:] = 0.1; e.sh[:] = 20; e.nsmooth = 0.3
    return e

def limu(w, h, ss, t, seed=0, stems=3):
    """Sargassum-like brown limu: thin stems, serrate leaflets, air bladders."""
    R = rng(seed)
    e = Elem(w, h, ss); X = e.X
    stem_c = L('#6a5226'); leaf_c = [L('#8f6e2c'), L('#a07c36'), L('#7d6228')]
    for k in range(stems):
        x0 = w / 2 + R.normal(0, w * 0.08); length = R.uniform(0.7, 0.95) * h
        ang = R.normal(0, 0.12); ph = R.normal(0, 0.4); z0 = k * 3
        pts = _sway_path(x0, h, length, ang, t, 0.22, ph, n=16, stiff=1.3, curl=R.normal(0, 0.3))
        paths = [pts]
        for j in range(2):
            bi = R.integers(4, 11); bp = pts[bi]
            sa = ang + (1 if j else -1) * R.uniform(0.4, 0.8)
            paths.append(_sway_path(bp[0], bp[1], length * R.uniform(0.3, 0.5), sa, t - 0.3 * bi / 16, 0.25, ph, n=8, stiff=1.2))
        for pts in paths:
            self_leaf(e, R, pts, z0, stem_c, leaf_c, t)
    e.ks[:] = 0.12; e.sh[:] = 24; e.nsmooth = 0.3
    return e

def self_leaf(e, R, pts, z0, stem_c, leaf_c, t):
        X = e.X
        A, Z, S, SD = tube(e, pts, 1.1, 0.7, z0=z0)
        e.put(A, Z, stem_c + 0 * X[..., None], tr=0.3 * A)
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]
        side = 1
        for d in np.arange(6, cum[-1] - 2, 5.0):
            i = np.searchsorted(cum, d) - 1; i = max(0, min(i, len(pts) - 2))
            f = (d - cum[i]) / max(seg[i], 1e-6)
            p = pts[i] + f * (pts[i + 1] - pts[i]); dirv = pts[i + 1] - pts[i]
            sa = math.atan2(dirv[0], -dirv[1])
            la = sa + side * R.uniform(0.45, 1.1)
            ll = R.uniform(9, 15) * (1 - 0.35 * d / cum[-1])
            lp = np.array([p, p + ll * 0.5 * np.array([math.sin(la), -math.cos(la)]),
                           p + ll * np.array([math.sin(la + side * 0.15), -math.cos(la + side * 0.15)])])
            A, Z, S2, SD2 = tube(e, lp, 1.1, 2.0, z0=z0 + R.uniform(-1, 2), flat=0.3)
            A = A * (1 - 0.6 * (np.sin(S2 * 30) > 0.7) * smoothstep(0.7, 1.0, np.abs(SD2)))   # serrate margin
            col = leaf_c[R.integers(3)] * R.uniform(0.85, 1.1)
            e.put(A, Z, col + 0 * X[..., None], tr=0.5 * A)
            if R.uniform() < 0.35:
                bp = p + 3 * np.array([math.sin(la - side), -math.cos(la - side)])
                A, Z = ellipsoid(e, bp[0], bp[1], 1.4, 1.4, 1.3, z0=z0 + 2)
                e.put(A, Z, L('#9c7a34') + 0 * X[..., None], tr=0.4 * A)
            side = -side

def anemone(w, h, ss, t, seed=0, n=120, tent=('#a89a6c', '#d8cbb0'), tip='#a88aa8', column='#6e5e48'):
    R = rng(seed)
    e = Elem(w, h, ss); X, Y = e.X, e.Y
    cx = w / 2; base = h; colh = h * 0.15; cw = w * 0.17
    tc0, tc1, tipc = L(tent[0]), L(tent[1]), L(tip)
    tents = []
    for i in range(n):
        a = R.uniform(-1, 1)
        front = R.uniform(0, 1)
        tents.append(dict(a=a, z=front * 10, len=R.uniform(0.28, 0.55) * h, ph=R.uniform(0, 6.28),
                          r=R.uniform(1.6, 2.4), back=front < 0.45, c=R.normal(0, 0.25)))
    tents.sort(key=lambda d: d['z'])
    top = base - colh
    def draw(d):
        x0 = cx + d['a'] * cw * 1.25
        y0 = top + (1 - abs(d['a'])) * (-3 if d['back'] else 3) + d['c'] * 4
        ang = d['a'] * 1.2
        pts = _sway_path(x0, y0, d['len'], ang, t, 0.25, d['ph'], n=12, stiff=1.2, curl=d['a'] * 1.3 + d['c'])
        A, Z, S, SD = tube(e, pts, d['r'], d['r'] * 0.8, z0=d['z'] + 8)
        col = lerp3(tc0, tc1, S)
        col = mix(col, tipc, smoothstep(0.85, 0.97, S) * 0.8)
        col = col * (1 - 0.25 * (0.5 + 0.5 * np.cos(S * 22)))[..., None] if False else col
        e.put(A, Z, col * (0.7 if d['back'] else 1.0), tr=0.5 * A)
    for d in tents:
        if d['back']:
            draw(d)
    # column with vertical striations and verrucae
    A, Z = ellipsoid(e, cx, base - colh * 0.4, cw * 0.95, colh * 0.75, cw * 0.7, z0=6)
    A = A * (Y < base)
    strie = 0.5 + 0.5 * np.cos((X - cx) / cw * 9)
    col = L(column) * (0.8 + 0.25 * strie)[..., None]
    e.put(A, Z, col)
    A, Z = ellipsoid(e, cx, top, cw * 1.15, colh * 0.18, cw * 0.4, z0=10)
    e.put(A, Z, L('#9c8a64') + 0 * X[..., None])
    for d in tents:
        if not d['back']:
            draw(d)
    e.ks[:] = 0.1; e.sh[:] = 30; e.nsmooth = 0.3
    return e


def glass_anemones(w, h, ss, t, seed=0, crowns=((0.25, 0.9, 1.0), (0.55, 1.0, 0.8), (0.8, 0.85, 0.6))):
    """Small Hawaiian glass anemones (Aiptasia-like) emerging from a rock
    crevice: no visible column, translucent amber-brown tentacles with pale
    tips, a few crowns of different sizes.  crowns: (x frac, y frac, scale)."""
    R = rng(seed)
    e = Elem(w, h, ss); X = e.X
    pals = [(L('#7a5a34'), L('#d0b888')), (L('#8a6a40'), L('#e0cca0')), (L('#806048'), L('#d8b4a8'))]
    tents = []
    for ci, (fx, fy, sc) in enumerate(crowns):
        cx, cy = fx * w, fy * h
        c0, c1 = pals[ci % len(pals)]
        n = int(34 * sc + 10)
        for i in range(n):
            a = R.uniform(-1, 1)
            tents.append(dict(x=cx + a * 3.5 * sc, y=cy + R.uniform(-1.2, 1.2), a=a, z=R.uniform(0, 8),
                              len=R.uniform(0.45, 1.0) * h * 0.62 * sc, r=R.uniform(0.8, 1.2) * (0.7 + 0.3 * sc),
                              ph=R.normal(0, 0.5) + ci * 0.4, c=R.normal(0, 0.3), c0=c0, c1=c1))
    tents.sort(key=lambda d: d['z'])
    for d in tents:
        pts = _sway_path(d['x'], d['y'], d['len'], d['a'] * 1.25 + d['c'] * 0.3, t, 0.3, d['ph'], n=10,
                         stiff=1.2, curl=d['a'] * 0.9 + d['c'])
        A, Z, S, SD = tube(e, pts, d['r'], d['r'] * 0.55, z0=d['z'])
        col = lerp3(d['c0'], d['c1'], np.clip(S ** 1.4, 0, 1))
        col = col * (0.85 + 0.25 * (0.5 + 0.5 * np.cos(S * 26)))[..., None]   # faint banding
        e.put(A * 0.92, Z, col, tr=0.65 * A)
    e.ks[:] = 0.12; e.sh[:] = 30; e.nsmooth = 0.3
    return e
