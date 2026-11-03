"""Species definitions (v2).  Coordinates are BODY UNITS in the rest pose: fish
faces LEFT, nose at x=0, caudal-fin base (end of peduncle) at x=1, y up, lateral
axis y=0.  Output sprites are flipped to face right.

Keys: length_px, bounds (xmin,xmax,ymin,ymax), body{top,bottom,width,
section_pow,gill,lateral_line}, scales{size,height,seam,var,glint,jitter},
eye{center,r}, fins[...] {name,poly,pivot(inside body!),ray_spacing,alpha,
ray_alpha,transl,front,fray,branch}, pectoral{poly,pivot,base,flap,rot,alpha,
tint,tint_amt} (clear by default) , color(r) -> sRGB (H,W,3), swim{amp,body,
wavelength,pivot,persp,fin_ripple,cup}, frames (optional per-species count).

Pattern helpers below: along_rays() makes body markings continue out along the
fin rays (how real pigment bands enter fins); fin_edge()/fin_band() select
margins and sub-marginal lines by position along the ray.
"""
import numpy as np
from scipy import ndimage as _nd
from fishcore import hexcol, mix, smoothstep, line_dist, polyline_dist, fbm, ribbon, hash2

# ------------------------------------------------------------------ helpers
def ellipse_mask(X, Y, c, rx, ry, ang=0.0, soft=0.006):
    ca, sa = np.cos(ang), np.sin(ang)
    dx, dy = X - c[0], Y - c[1]
    u = (dx * ca + dy * sa) / rx; w = (-dx * sa + dy * ca) / ry
    d = (np.sqrt(u * u + w * w) - 1) * min(rx, ry)
    return smoothstep(soft, -soft, d)

def fish_eye(r, alb, iris='#3a2c10', ring='#c8a020', pupil='#060608', rim='#2a2418', rim_amt=0.5):
    de = r.eye_de
    alb = mix(alb, hexcol(rim), smoothstep(1.25, 1.05, de) * rim_amt)
    alb = mix(alb, hexcol(ring), smoothstep(1.02, 0.95, de))
    alb = mix(alb, hexcol(iris), smoothstep(0.92, 0.84, de))
    # iris flecks
    alb = alb * (1 - 0.15 * (fbm(r.X, r.Y, 300, 1, 77) - 0.5) * smoothstep(0.95, 0.6, de))[..., None]
    alb = mix(alb, hexcol(pupil), smoothstep(0.6, 0.52, de))
    # baked catchlight (soft sun reflection, upper part of the pupil) + dimmer bounce below
    e = r.sp['eye']; ex, ey, er = e['center'][0], e['center'][1], e['r']
    cl = np.hypot(r.X - (ex - 0.22 * er), r.Y - (ey + 0.3 * er)) / er
    alb = mix(alb, hexcol('#f4f8ff'), smoothstep(0.26, 0.12, cl) * 0.95)
    cl2 = np.hypot(r.X - (ex + 0.2 * er), r.Y - (ey - 0.35 * er)) / er
    alb = mix(alb, hexcol('#7a9ab0'), smoothstep(0.18, 0.05, cl2) * 0.5)
    return alb

def along_rays(r, fn, names=None):
    """Evaluate a body pattern fn(X,Y)->mask at each fin ray's base so markings
    flow out along the rays."""
    out = fn(r.X, r.Y)
    for nm, (bx, by) in r.fin_base.items():
        if names is not None and nm not in names:
            continue
        m = r.fin_masks[nm] * (1 - r.body_a)
        out = out * (1 - m) + fn(bx, by) * m
    return out

def fin_only(r, nm):
    return r.fin_masks[nm] * (1 - r.body_a)

def fin_edge(r, nm, w=0.08, soft=0.03):
    return fin_only(r, nm) * smoothstep(1 - w - soft, 1 - w, r.fin_t[nm])

def fin_band(r, nm, t0, t1, soft=0.02):
    t = r.fin_t[nm]
    return fin_only(r, nm) * smoothstep(t0 - soft, t0, t) * smoothstep(t1 + soft, t1, t)

def canvas(r, col):
    return np.zeros(r.X.shape + (3,), np.float32) + hexcol(col)

def spots(X, Y, cell, rad, seed=0, jit=0.8, rad_var=0.4):
    """Jittered spot field (0..1)."""
    i = np.floor(X / cell).astype(np.int64); j = np.floor(Y / cell).astype(np.int64)
    out = np.zeros(X.shape, np.float32)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            ii, jj = i + di, j + dj
            cx = (ii + 0.5 + jit * (hash2(ii, jj, seed) - 0.5)) * cell
            cy = (jj + 0.5 + jit * (hash2(ii, jj, seed + 1) - 0.5)) * cell
            rr = rad * (1 - rad_var / 2 + rad_var * hash2(ii, jj, seed + 2))
            d = np.hypot(X - cx, Y - cy)
            out = np.maximum(out, smoothstep(rr, rr * 0.6, d))
    return out

def fins_mask(r, names):
    m = np.zeros(r.X.shape, np.float32)
    for n in names:
        m = np.maximum(m, fin_only(r, n))
    return m

# Shared swim styles (body units).  Labriform swimmers (tangs, butterflies,
# wrasses, parrots) cruise on pectoral strokes with a gentle full-body wave;
# triggers/puffers scull with dorsal+anal fins and keep the body stiff.
SWIM_LABRIFORM = dict(amp=0.16, body=0.03, head=0.012, wavelength=1.0, pivot=0.3, persp=1.0,
                      fin_ripple=0.4, cup=0.08, pow=2.6)   # v3: tail-driven beat
SWIM_BALISTIFORM = dict(amp=0.07, body=0.015, head=0.008, wavelength=1.0, pivot=0.4, persp=0.9,
                        fin_ripple=0.8, ripple_len=0.3, cup=0.05)
SWIM_CARANGIFORM = dict(amp=0.17, body=0.07, head=0.02, wavelength=1.0, pivot=0.25, persp=1.0,
                        fin_ripple=0.35, cup=0.08)

# =========================================================== YELLOW TANG
def tang_color(r):
    X, Y, v = r.X, r.Y, r.v
    base = canvas(r, '#FFD60A')
    base = mix(base, hexcol('#F0B500'), smoothstep(0.2, 1.0, v) * 0.5)
    base = mix(base, hexcol('#FFE24A'), smoothstep(-0.2, -1.0, v) * 0.45)
    base = mix(base, hexcol('#EDB000'), (fbm(X, Y, 9, 3, 11) - 0.45).clip(0) * 0.6)
    # very faint longitudinal lines (real Z. flavescens has them up close)
    base = base * (1 - 0.035 * (0.5 + 0.5 * np.cos(v * 34)) * r.body_a)[..., None]
    fins = fins_mask(r, ('dorsal', 'anal', 'caudal'))
    base = mix(base, hexcol('#F5C400'), fins * 0.3 * smoothstep(0.02, 0.12, r.dout))
    base = mix(base, hexcol('#FAF6EC'), ellipse_mask(X, Y, (0.905, 0.005), 0.032, 0.0085, 0.12, 0.003))
    base = mix(base, hexcol('#5a4300'), smoothstep(0.004, 0.0, polyline_dist(X, Y, [(0.0, 0.0), (0.012, -0.002), (0.022, -0.006)])) * 0.8)
    return fish_eye(r, base, iris='#2b2208', ring='#d9a900')

YELLOW_TANG = dict(
    name='yellow_tang', length_px=200, bounds=(0.0, 1.22, -0.56, 0.64), fin_edge_clear=0.1, grade=0.35,
    body=dict(
        top=[(0, 0.0), (0.01, 0.025), (0.04, 0.045), (0.08, 0.07), (0.12, 0.11), (0.16, 0.17), (0.22, 0.24),
             (0.3, 0.3), (0.42, 0.335), (0.56, 0.32), (0.7, 0.25), (0.83, 0.15), (0.93, 0.09), (1.0, 0.078)],
        bottom=[(0, 0.0), (0.01, -0.02), (0.04, -0.035), (0.08, -0.06), (0.14, -0.11), (0.22, -0.19),
                (0.32, -0.265), (0.45, -0.3), (0.6, -0.27), (0.74, -0.19), (0.86, -0.105), (0.94, -0.075),
                (1.0, -0.068)],
        width=[(0, 0.0), (0.03, 0.016), (0.12, 0.042), (0.3, 0.062), (0.5, 0.058), (0.75, 0.038),
               (0.9, 0.022), (1.0, 0.016)],
        section_pow=0.6,
        gill=dict(curve=[(0.27, 0.27), (0.31, 0.14), (0.32, 0.0), (0.28, -0.2)], depth=0.003),
        lateral_line=[(0.3, 0.26), (0.5, 0.27), (0.7, 0.2), (0.9, 0.07)],
    ),
    scales=dict(size=0.016, height=0.0009, seam=0.05, var=0.05, glint=0.5),
    eye=dict(center=(0.215, 0.11), r=0.037),
    fins=[
        dict(name='dorsal', pivot=(0.62, -0.1), ray_spacing=0.042, alpha=0.84,
             poly=[(0.2, 0.25), (0.25, 0.36), (0.35, 0.46), (0.48, 0.54), (0.62, 0.595), (0.74, 0.585),
                   (0.84, 0.49), (0.92, 0.31), (0.96, 0.13), (0.97, 0.07), (0.85, 0.08), (0.6, 0.22), (0.3, 0.22)]),
        dict(name='anal', pivot=(0.62, 0.08), ray_spacing=0.045, alpha=0.84,
             poly=[(0.36, -0.25), (0.42, -0.36), (0.52, -0.45), (0.64, -0.51), (0.76, -0.5), (0.86, -0.4),
                   (0.93, -0.24), (0.965, -0.08), (0.97, -0.05), (0.85, -0.05), (0.6, -0.18)]),
        dict(name='caudal', pivot=(0.93, 0.0), ray_spacing=0.075, alpha=0.8, edge_soft=0.015,
             poly=[(0.93, 0.055), (1.0, 0.085), (1.1, 0.15), (1.2, 0.2), (1.215, 0.1), (1.2, 0.0),
                   (1.215, -0.1), (1.2, -0.195), (1.1, -0.145), (1.0, -0.08), (0.93, -0.045)]),
        dict(name='pelvic', pivot=(0.24, -0.15), ray_spacing=0.12, alpha=0.8, front=True,
             poly=[(0.22, -0.19), (0.26, -0.29), (0.31, -0.345), (0.33, -0.31), (0.29, -0.22), (0.26, -0.18)]),
    ],
    pectoral=dict(pivot=(0.3, -0.05), base=(0.31, -0.05), ray_spacing=0.1, alpha=0.3, ray_alpha=0.25,
                  tint='#f5cf2a', tint_amt=0.35, flap=0.65, rot=14,
                  poly=[(0.3, -0.02), (0.36, 0.005), (0.45, -0.025), (0.5, -0.07), (0.45, -0.11),
                        (0.36, -0.1), (0.3, -0.075)]),
    color=tang_color,
    swim=dict(SWIM_LABRIFORM, pivot=0.3),
)

# =========================================================== MOORISH IDOL
def idol_color(r):
    X, Y, v = r.X, r.Y, r.v
    white = hexcol('#F3F0E4'); yellow = hexcol('#F6CF2A'); black = hexcol('#121214')
    base = canvas(r, '#F3F0E4')
    yw = along_rays(r, lambda x, y: smoothstep(0.35, 0.75, x + 0.35 * np.clip(y, -1, 0.45)) * 0.9)
    base = mix(base, yellow, yw)
    # band 1 (eye bar): continues up the front of the dorsal along the rays, fading out
    b1f = lambda x, y: smoothstep(0.085, 0.077, np.abs(line_dist(x, y, (0.37, 0.9), (0.31, -0.6)))) * \
        smoothstep(0.16, 0.2, x + 0.15 * np.abs(y))
    b1 = along_rays(r, b1f)
    b1 = b1 * (1 - fin_only(r, 'dorsal') * smoothstep(0.25, 0.6, r.fin_t['dorsal']))
    # band 2: broad, slanted, all the way out along dorsal/anal rays to the margin
    b2f = lambda x, y: smoothstep(0.1, 0.093, np.abs(line_dist(x, y, (0.69, 0.95), (0.77, -0.7))))
    b2 = along_rays(r, b2f)
    e1 = along_rays(r, lambda x, y: smoothstep(0.008, 0.003, np.abs(np.abs(line_dist(x, y, (0.37, 0.9), (0.31, -0.6))) - 0.088)) * (x > 0.2))
    e2 = along_rays(r, lambda x, y: smoothstep(0.008, 0.003, np.abs(np.abs(line_dist(x, y, (0.69, 0.95), (0.77, -0.7))) - 0.103)))
    e1 = e1 * (1 - fin_only(r, 'dorsal') * smoothstep(0.2, 0.5, r.fin_t['dorsal']))
    base = mix(base, hexcol('#DDE8EC'), np.maximum(e1, e2) * 0.75)
    base = mix(base, black, np.maximum(b1, b2))
    # dorsal: upper part and whip white; thin pale trailing margins
    upper = fin_only(r, 'dorsal') * smoothstep(0.45, 0.75, r.fin_t['dorsal']) * (1 - b2)
    base = mix(base, hexcol('#F2EEDF'), upper * 0.75)
    for nm in ('dorsal', 'anal'):
        base = mix(base, hexcol('#EDEBE2'), fin_edge(r, nm, 0.04, 0.02) * b2 * 0.8)
    # snout: orange saddle (dark-rimmed) on top, pale underside, dark lips
    sad = ellipse_mask(X, Y, (0.15, 0.06), 0.07, 0.024, -0.38, 0.006)
    sad_b = ellipse_mask(X, Y, (0.15, 0.06), 0.082, 0.032, -0.38, 0.006)
    base = mix(base, black, sad_b * r.body_a * 0.85)
    base = mix(base, hexcol('#EE8A22'), sad * r.body_a)
    base = mix(base, hexcol('#E9E2C8'), smoothstep(0.0, -0.03, Y) * smoothstep(0.2, 0.1, X) * r.body_a * 0.6)
    base = mix(base, hexcol('#1a1a1a'), smoothstep(0.022, 0.012, X) * r.body_a)
    base = mix(base, black, r.fin_masks['pelvic'])
    cm = fin_only(r, 'caudal')
    base = mix(base, black, cm * smoothstep(1.0, 1.03, X))
    base = mix(base, white, cm * smoothstep(1.155, 1.17, X - 0.12 * np.abs(Y)))
    base = mix(base, hexcol('#F5F2E8'), r.fin_masks['whip'])
    return fish_eye(r, base, iris='#141210', ring='#c9b040', rim='#121214', rim_amt=0.2)

MOORISH_IDOL = dict(
    name='moorish_idol', length_px=205, bounds=(0.0, 1.33, -0.71, 1.17), margin=0.06,
    body=dict(
        top=[(0, 0.004), (0.008, 0.024), (0.03, 0.034), (0.08, 0.04), (0.13, 0.052), (0.18, 0.085),
             (0.23, 0.155), (0.3, 0.28), (0.38, 0.38), (0.48, 0.43), (0.6, 0.39), (0.72, 0.29), (0.84, 0.165),
             (0.93, 0.09), (1.0, 0.07)],
        bottom=[(0, 0.004), (0.008, -0.012), (0.03, -0.02), (0.08, -0.027), (0.13, -0.042), (0.19, -0.095),
                (0.26, -0.19), (0.35, -0.32), (0.46, -0.39), (0.58, -0.37), (0.7, -0.285), (0.82, -0.17),
                (0.92, -0.09), (1.0, -0.065)],
        width=[(0, 0.0), (0.02, 0.012), (0.12, 0.022), (0.35, 0.068), (0.55, 0.068), (0.8, 0.04), (1, 0.02)],
        section_pow=0.6,
        gill=dict(curve=[(0.31, 0.3), (0.36, 0.12), (0.36, -0.06), (0.3, -0.25)], depth=0.0025),
    ),
    scales=dict(size=0.014, height=0.0008, seam=0.04, var=0.04, glint=0.4),
    eye=dict(center=(0.275, 0.085), r=0.042),
    fins=[
        dict(name='dorsal', pivot=(0.4, -0.2), ray_spacing=0.03, alpha=0.86,
             poly=[(0.33, 0.33), (0.36, 0.48), (0.41, 0.7), (0.47, 0.88), (0.54, 1.0), (0.585, 1.02),
                   (0.62, 0.92), (0.7, 0.68), (0.8, 0.45), (0.9, 0.24), (0.95, 0.09), (0.88, 0.07),
                   (0.6, 0.3), (0.4, 0.3)]),
        dict(name='whip', pivot=(0.5, 0.0), rays=False, alpha=0.95, edge_soft=0.004, thick=0.003, fray=0.0,
             raw=True, poly=ribbon([(0.555, 0.99), (0.66, 1.09), (0.85, 1.135), (1.05, 1.1), (1.31, 0.97)],
                                   0.018, 0.0035)),
        dict(name='anal', pivot=(0.45, 0.15), ray_spacing=0.034, alpha=0.86,
             poly=[(0.42, -0.34), (0.46, -0.48), (0.52, -0.6), (0.58, -0.665), (0.64, -0.62), (0.74, -0.46),
                   (0.86, -0.26), (0.95, -0.08), (0.88, -0.05), (0.6, -0.3)]),
        dict(name='caudal', pivot=(0.93, 0.0), ray_spacing=0.075, alpha=0.82, edge_soft=0.012,
             poly=[(0.93, 0.05), (1.03, 0.08), (1.12, 0.13), (1.19, 0.155), (1.2, 0.08), (1.17, 0.0),
                   (1.2, -0.08), (1.19, -0.155), (1.12, -0.13), (1.03, -0.08), (0.93, -0.045)]),
        dict(name='pelvic', pivot=(0.33, -0.22), ray_spacing=0.15, alpha=0.9, front=True,
             poly=[(0.3, -0.26), (0.33, -0.37), (0.37, -0.47), (0.405, -0.45), (0.38, -0.33), (0.35, -0.25)]),
    ],
    pectoral=dict(pivot=(0.37, -0.06), base=(0.38, -0.06), ray_spacing=0.1, alpha=0.25, flap=0.6, rot=12,
                  tint='#f0e6b0', tint_amt=0.25,
                  poly=[(0.37, -0.03), (0.43, -0.005), (0.51, -0.035), (0.545, -0.08), (0.49, -0.115),
                        (0.41, -0.105), (0.37, -0.08)]),
    color=idol_color,
    swim=dict(SWIM_LABRIFORM, amp=0.11, body=0.04, pivot=0.35, ycenter=0.15, kmax=0.07),
)

# =========================================================== HUMUHUMUNUKUNUKUAPUAA
def humu_color(r):
    X, Y, v = r.X, r.Y, r.v
    soft = lambda m, s=0.006: np.clip(_nd.gaussian_filter(m, s * r.ppu), 0, 1)
    black = hexcol('#141416')
    base = canvas(r, '#F0EDE3')
    bnd = 0.01 + 0.02 * np.sin(X * 9) + 0.03 * (fbm(X, Y, 8, 2, 4) - 0.5)
    up = smoothstep(bnd - 0.03, bnd + 0.03, Y)
    base = mix(base, hexcol('#A99573'), up)
    base = mix(base, hexcol('#8E7B5A'), smoothstep(0.1, 0.9, v) * 0.5 * up)
    band = soft(r.mask([(0.27, 0.15), (0.33, 0.175), (0.46, 0.08), (0.62, -0.04), (0.76, -0.12),
                        (0.79, -0.24), (0.6, -0.27), (0.49, -0.24), (0.38, -0.06), (0.3, 0.06)]), 0.012)
    base = mix(base, black, band * r.body_a)
    for off in (-0.035, 0.0, 0.035):
        d = polyline_dist(X, Y, [(0.29 + off, 0.2), (0.32 + off, 0.12), (0.37 + off, 0.04)])
        base = mix(base, hexcol('#3f7fb8'), smoothstep(0.009, 0.005, d) * r.body_a * (X < 0.46))
        d = polyline_dist(X, Y, [(0.307 + off, 0.2), (0.337 + off, 0.12), (0.387 + off, 0.04)])
        base = mix(base, hexcol('#1b2430'), smoothstep(0.008, 0.004, d) * r.body_a * (X < 0.46) * 0.8)
    d = polyline_dist(X, Y, [(0.03, 0.0), (0.15, -0.015), (0.3, -0.01), (0.39, 0.0)])
    base = mix(base, hexcol('#E2A33C'), smoothstep(0.011, 0.006, d) * r.body_a)
    base = mix(base, hexcol('#3a3226'), smoothstep(0.016, 0.011, d) * (1 - smoothstep(0.011, 0.006, d)) * r.body_a * 0.5)
    base = mix(base, hexcol('#D9A042'), smoothstep(0.045, 0.03, X) * r.body_a)
    base = mix(base, hexcol('#2a2a2a'), smoothstep(0.012, 0.004, X) * r.body_a)
    wedge = soft(r.mask([(0.7, 0.0), (0.82, 0.045), (0.97, 0.07), (0.97, -0.07), (0.82, -0.045)]), 0.004)
    rim = soft(r.mask([(0.66, 0.0), (0.82, 0.062), (0.985, 0.09), (0.985, -0.09), (0.82, -0.062)]), 0.004)
    base = mix(base, hexcol('#D7A23A'), rim * r.body_a)
    base = mix(base, black, wedge * r.body_a)
    base = mix(base, hexcol('#C9C2A8'), fins_mask(r, ('dorsal', 'anal')))
    cm = fin_only(r, 'caudal')
    base = mix(base, hexcol('#B9AE90'), cm)
    base = mix(base, hexcol('#6a604c'), fin_edge(r, 'caudal', 0.1) * 0.7)
    base = mix(base, hexcol('#4a4236'), r.fin_masks['spine'])
    return fish_eye(r, base, iris='#2c2a1e', ring='#a89040')

HUMUHUMU = dict(
    name='humuhumu', length_px=215, bounds=(0.0, 1.21, -0.34, 0.38),
    body=dict(
        top=[(0, 0.01), (0.01, 0.03), (0.04, 0.06), (0.1, 0.115), (0.2, 0.19), (0.3, 0.24), (0.42, 0.265),
             (0.55, 0.255), (0.68, 0.215), (0.8, 0.145), (0.9, 0.095), (1.0, 0.078)],
        bottom=[(0, 0.01), (0.01, -0.01), (0.04, -0.03), (0.1, -0.07), (0.2, -0.135), (0.32, -0.195),
                (0.45, -0.225), (0.58, -0.215), (0.7, -0.17), (0.8, -0.12), (0.9, -0.085), (1.0, -0.072)],
        width=[(0, 0.0), (0.03, 0.02), (0.15, 0.05), (0.35, 0.08), (0.6, 0.07), (0.85, 0.04), (1, 0.025)],
        section_pow=0.6,
        gill=dict(curve=[(0.37, 0.07), (0.385, 0.02), (0.38, -0.05)], depth=0.002),
    ),
    scales=dict(size=0.03, height=0.0012, seam=0.06, var=0.07, glint=0.3, jitter=0.12),
    eye=dict(center=(0.29, 0.12), r=0.036),
    fins=[
        dict(name='dorsal', pivot=(0.74, 0.0), ray_spacing=0.07, alpha=0.3, ray_alpha=0.22, transl=0.7,
             poly=[(0.56, 0.235), (0.6, 0.32), (0.68, 0.365), (0.78, 0.33), (0.88, 0.21), (0.935, 0.1),
                   (0.85, 0.11), (0.65, 0.2)]),
        dict(name='anal', pivot=(0.74, 0.0), ray_spacing=0.07, alpha=0.3, ray_alpha=0.22, transl=0.7,
             poly=[(0.56, -0.2), (0.6, -0.285), (0.68, -0.33), (0.78, -0.3), (0.88, -0.19), (0.935, -0.085),
                   (0.85, -0.09), (0.65, -0.17)]),
        dict(name='caudal', pivot=(0.93, 0.0), ray_spacing=0.09, alpha=0.5, edge_soft=0.015,
             poly=[(0.93, 0.06), (1.02, 0.09), (1.12, 0.13), (1.185, 0.12), (1.2, 0.0), (1.185, -0.12),
                   (1.12, -0.13), (1.02, -0.09), (0.93, -0.06)]),
        dict(name='spine', pivot=(0.43, 0.2), rays=False, alpha=0.95, thick=0.003, edge_soft=0.005, fray=0.0,
             poly=[(0.38, 0.255), (0.41, 0.29), (0.46, 0.285), (0.48, 0.262)]),
    ],
    pectoral=dict(pivot=(0.395, 0.0), base=(0.4, 0.0), ray_spacing=0.12, alpha=0.18, ray_alpha=0.2,
                  tint='#d8d0b8', tint_amt=0.08, transl=0.2, flap=0.6, rot=15,
                  poly=[(0.39, 0.03), (0.44, 0.045), (0.5, 0.015), (0.505, -0.035), (0.445, -0.05), (0.39, -0.025)]),
    color=humu_color,
    swim=SWIM_BALISTIFORM,
)

# =========================================================== BUTTERFLYFISH SHAPE (shared)
def butterfly_body(snout=1.0):
    return dict(
        top=[(0, 0.0), (0.01, 0.02), (0.04, 0.04 * snout), (0.08, 0.07), (0.14, 0.14), (0.22, 0.25),
             (0.32, 0.335), (0.45, 0.375), (0.6, 0.35), (0.74, 0.27), (0.86, 0.16), (0.94, 0.1), (1.0, 0.085)],
        bottom=[(0, 0.0), (0.01, -0.015), (0.04, -0.03), (0.1, -0.08), (0.2, -0.2), (0.32, -0.3),
                (0.46, -0.34), (0.6, -0.31), (0.74, -0.22), (0.86, -0.13), (0.94, -0.09), (1.0, -0.08)],
        width=[(0, 0.0), (0.03, 0.016), (0.12, 0.04), (0.3, 0.065), (0.5, 0.06), (0.75, 0.04), (0.9, 0.024),
               (1.0, 0.018)],
        section_pow=0.6,
        gill=dict(curve=[(0.25, 0.27), (0.3, 0.12), (0.3, -0.05), (0.24, -0.22)], depth=0.0025),
        lateral_line=[(0.27, 0.27), (0.45, 0.33), (0.65, 0.3), (0.85, 0.15)],
    )

def butterfly_fins():
    return [
        dict(name='dorsal', pivot=(0.62, 0.0), ray_spacing=0.04, alpha=0.86,
             poly=[(0.26, 0.31), (0.33, 0.42), (0.48, 0.48), (0.64, 0.48), (0.8, 0.42), (0.92, 0.32),
                   (0.99, 0.2), (1.0, 0.1), (0.9, 0.08), (0.6, 0.25), (0.34, 0.27)]),
        dict(name='anal', pivot=(0.62, 0.0), ray_spacing=0.045, alpha=0.86,
             poly=[(0.44, -0.32), (0.54, -0.43), (0.7, -0.44), (0.84, -0.36), (0.95, -0.23), (0.99, -0.1),
                   (0.9, -0.07), (0.6, -0.22)]),
        dict(name='caudal', pivot=(0.93, 0.0), ray_spacing=0.07, alpha=0.8, edge_soft=0.012,
             poly=[(0.93, 0.07), (1.03, 0.1), (1.12, 0.14), (1.18, 0.14), (1.205, 0.06), (1.21, 0.0),
                   (1.205, -0.06), (1.18, -0.14), (1.12, -0.14), (1.03, -0.1), (0.93, -0.065)]),
        dict(name='pelvic', pivot=(0.3, -0.2), ray_spacing=0.12, alpha=0.85, front=True,
             poly=[(0.28, -0.24), (0.31, -0.34), (0.36, -0.44), (0.39, -0.42), (0.37, -0.3), (0.34, -0.23)]),
    ]

BUTTERFLY_PECT = dict(pivot=(0.29, -0.07), base=(0.3, -0.07), ray_spacing=0.1, alpha=0.22, ray_alpha=0.2,
                      tint='#f0d890', tint_amt=0.15, flap=0.7, rot=14,
                      poly=[(0.29, -0.04), (0.35, -0.02), (0.43, -0.05), (0.46, -0.09), (0.41, -0.125),
                            (0.33, -0.12), (0.29, -0.095)])

# =========================================================== RACCOON BUTTERFLYFISH
def raccoon_color(r):
    X, Y, v = r.X, r.Y, r.v
    black = hexcol('#141210')
    base = canvas(r, '#F4B634')
    base = mix(base, hexcol('#E99A22'), smoothstep(-0.2, 0.8, v) * 0.5 * r.body_a)
    base = mix(base, hexcol('#F8CC52'), smoothstep(0.0, -0.9, v) * 0.4 * r.body_a)
    # oblique reddish-brown stripes rising toward the rear
    w = (X - Y) / np.sqrt(2)
    st = 0.5 + 0.5 * np.cos(2 * np.pi * w / 0.048 + 1.2 * (fbm(X, Y, 5, 2, 9) - 0.5))
    st = smoothstep(0.62, 0.8, st) * smoothstep(0.36, 0.46, X) * r.body_a * smoothstep(0.97, 0.85, np.abs(v))
    base = mix(base, hexcol('#B0581C'), st * 0.85)
    # black eye mask, white band behind it, black shoulder streak
    dm = line_dist(X, Y, (0.25, 0.36), (0.12, -0.12))
    mask_ = smoothstep(0.035, 0.028, np.abs(dm)) * r.body_a
    white_b = smoothstep(0.026, 0.02, np.abs(dm + 0.062)) * r.body_a * (Y > -0.2)
    base = mix(base, hexcol('#F6F3EA'), white_b)
    base = mix(base, black, mask_)
    shoulder = smoothstep(0.03, 0.022, np.abs(line_dist(X, Y, (0.34, 0.37), (0.44, 0.0)))) * r.body_a * (Y > 0.0)
    shoulder = shoulder * smoothstep(-0.0, 0.08, Y)
    base = mix(base, black, shoulder)
    # pale forehead in front of the mask; brownish snout
    base = mix(base, hexcol('#F2EDDD'), smoothstep(0.004, -0.004, dm - 0.04) * smoothstep(0.08, 0.13, Y + 0.3 * X) * r.body_a * 0.8)
    base = mix(base, hexcol('#6b4a2a'), smoothstep(0.05, 0.02, X) * r.body_a * 0.7)
    # black spot on the upper caudal peduncle / soft-dorsal base
    base = mix(base, black, ellipse_mask(X, Y, (0.9, 0.06), 0.06, 0.05, 0.3, 0.008) * np.maximum(r.body_a, fin_only(r, 'dorsal')))
    # fins: yellow, dark submarginal line, pale margin
    for nm in ('dorsal', 'anal'):
        base = mix(base, hexcol('#F2B22C'), fin_only(r, nm) * 0.6)
        base = mix(base, hexcol('#2a1c10'), fin_band(r, nm, 0.8, 0.88, 0.015))
        base = mix(base, hexcol('#F3E9BD'), fin_edge(r, nm, 0.09, 0.02))
    cm = fin_only(r, 'caudal')
    base = mix(base, hexcol('#F2C040'), cm)
    base = mix(base, black, fin_band(r, 'caudal', 0.7, 0.82, 0.02))
    base = mix(base, hexcol('#E8E2CC'), fin_edge(r, 'caudal', 0.15, 0.03))
    base = mix(base, hexcol('#F6D050'), r.fin_masks['pelvic'])
    return fish_eye(r, base, iris='#151210', ring='#6a5030', rim='#141210', rim_amt=0.0)

RACCOON = dict(
    name='raccoon_butterfly', length_px=185, bounds=(0.0, 1.21, -0.46, 0.5),
    body=butterfly_body(), scales=dict(size=0.022, height=0.0011, seam=0.06, var=0.06),
    eye=dict(center=(0.175, 0.1), r=0.036), fins=butterfly_fins(), pectoral=BUTTERFLY_PECT,
    color=raccoon_color, swim=dict(SWIM_LABRIFORM, pivot=0.3), seed=3,
)

# =========================================================== ORNATE BUTTERFLYFISH
def ornate_color(r):
    X, Y, v = r.X, r.Y, r.v
    black = hexcol('#151412')
    base = canvas(r, '#F5F3EC')
    # six oblique orange bands rising toward the rear
    w = (X * 0.8 - Y * 0.6)
    ph = (w - 0.22) / 0.105
    st = 0.5 + 0.5 * np.cos(2 * np.pi * ph + 0.6 * (fbm(X, Y, 4, 2, 21) - 0.5))
    st = smoothstep(0.35, 0.6, st) * smoothstep(0.2, 0.3, w) * smoothstep(0.86, 0.78, w)
    base = mix(base, hexcol('#F08A2A'), st * r.body_a * smoothstep(1.0, 0.85, np.abs(v)))
    base = mix(base, hexcol('#F7E7C8'), smoothstep(-0.3, -1.0, v) * 0.3 * r.body_a)
    # head: yellow snout, black bar through the eye, black bar on the nape/cheek
    base = mix(base, hexcol('#F4C53A'), smoothstep(0.12, 0.08, X) * r.body_a)
    eb = smoothstep(0.03, 0.024, np.abs(line_dist(X, Y, (0.2, 0.32), (0.15, -0.15)))) * r.body_a
    nb = smoothstep(0.018, 0.013, np.abs(line_dist(X, Y, (0.31, 0.34), (0.26, -0.24)))) * r.body_a
    base = mix(base, black, np.maximum(eb, nb))
    base = mix(base, hexcol('#F4C53A'), smoothstep(0.018, 0.012, np.abs(line_dist(X, Y, (0.25, 0.34), (0.205, -0.2)))) * r.body_a * 0.9)
    # dark body margin where it meets dorsal/anal, fins yellow with black submarginal
    for nm in ('dorsal', 'anal'):
        fo = fin_only(r, nm)
        base = mix(base, hexcol('#F4C23A'), fo)
        base = mix(base, black, fin_band(r, nm, 0.0, 0.12, 0.03) * 0.8)
        base = mix(base, black, fin_band(r, nm, 0.78, 0.88, 0.015))
        base = mix(base, hexcol('#F3E6B0'), fin_edge(r, nm, 0.08, 0.02))
    cm = fin_only(r, 'caudal')
    base = mix(base, hexcol('#F4C23A'), cm)
    base = mix(base, black, fin_band(r, 'caudal', 0.35, 0.47, 0.02))
    base = mix(base, black, fin_band(r, 'caudal', 0.72, 0.82, 0.02))
    base = mix(base, hexcol('#E8E4D4'), fin_edge(r, 'caudal', 0.14, 0.03))
    base = mix(base, hexcol('#F2C43C'), r.fin_masks['pelvic'])
    return fish_eye(r, base, iris='#151210', ring='#5a4630', rim='#151210', rim_amt=0.0)

ORNATE = dict(
    name='ornate_butterfly', length_px=180, bounds=(0.0, 1.21, -0.46, 0.5),
    body=butterfly_body(0.9), scales=dict(size=0.022, height=0.0011, seam=0.05, var=0.05),
    eye=dict(center=(0.175, 0.1), r=0.035), fins=butterfly_fins(), pectoral=BUTTERFLY_PECT,
    color=ornate_color, swim=dict(SWIM_LABRIFORM, pivot=0.3), seed=4,
)

# =========================================================== SADDLE WRASSE (Thalassoma duperrey)
def wrasse_color(r):
    X, Y, v = r.X, r.Y, r.v
    base = canvas(r, '#2FA56C')
    base = mix(base, hexcol('#1F7F60'), smoothstep(0.2, 1.0, v) * 0.5)
    base = mix(base, hexcol('#4FC2A0'), smoothstep(-0.2, -1.0, v) * 0.45)
    # vertical red-purple bar on every scale -> broken vertical lines
    bar = smoothstep(0.16, 0.07, np.abs(r.scale_dx)) * r.scale_mask * smoothstep(0.32, 0.4, X)
    bar = bar * smoothstep(0.98, 0.8, np.abs(v)) * (0.6 + 0.4 * r.scale_rnd) * (0.6 + 0.4 * fbm(X, Y, 10, 2, 71))
    base = mix(base, hexcol('#9C4A70'), bar * 0.45)
    # blue-violet head, orange saddle behind it
    gx = 0.235 + 0.02 * Y
    head = smoothstep(gx + 0.01, gx - 0.01, X) * r.body_a
    base = mix(base, hexcol('#3D4FA8'), head)
    base = mix(base, hexcol('#5466C0'), head * smoothstep(0.3, -0.8, v) * 0.5)
    sad = smoothstep(gx - 0.005, gx + 0.012, X) * smoothstep(gx + 0.095, gx + 0.075, X) * r.body_a
    base = mix(base, hexcol('#F2702A'), sad)
    base = mix(base, hexcol('#2a2f5a'), smoothstep(0.02, 0.006, X) * r.body_a * 0.6)
    # fins: green with red-purple mid stripe and blue margin
    for nm in ('dorsal', 'anal'):
        base = mix(base, hexcol('#3BAF8A'), fin_only(r, nm))
        base = mix(base, hexcol('#C2406E'), fin_band(r, nm, 0.25, 0.6, 0.06))
        base = mix(base, hexcol('#5A8FE0'), fin_edge(r, nm, 0.15, 0.04))
    cm = fin_only(r, 'caudal')
    base = mix(base, hexcol('#3AA88C'), cm)
    lobes = cm * smoothstep(0.06, 0.1, np.abs(Y))
    base = mix(base, hexcol('#C45A8A'), lobes * smoothstep(0.4, 0.6, r.fin_t['caudal']) * 0.8)
    base = mix(base, hexcol('#6FA0F0'), fin_edge(r, 'caudal', 0.1, 0.03))
    return fish_eye(r, base, iris='#7a3020', ring='#d06a2a', rim='#2a2f5a', rim_amt=0.4)

SADDLE_WRASSE = dict(
    name='saddle_wrasse', length_px=230, bounds=(0.0, 1.23, -0.2, 0.22),
    body=dict(
        top=[(0, 0.004), (0.01, 0.016), (0.04, 0.034), (0.1, 0.068), (0.2, 0.11), (0.35, 0.14),
             (0.55, 0.138), (0.75, 0.113), (0.9, 0.08), (1.0, 0.067)],
        bottom=[(0, 0.005), (0.01, -0.012), (0.04, -0.03), (0.1, -0.068), (0.22, -0.105), (0.4, -0.115),
                (0.6, -0.105), (0.78, -0.085), (0.9, -0.068), (1.0, -0.058)],
        width=[(0, 0.0), (0.03, 0.02), (0.12, 0.045), (0.3, 0.06), (0.6, 0.05), (0.85, 0.032), (1, 0.022)],
        section_pow=0.6,
        gill=dict(curve=[(0.2, 0.11), (0.225, 0.04), (0.225, -0.04), (0.2, -0.09)], depth=0.002),
        lateral_line=[(0.24, 0.1), (0.5, 0.11), (0.72, 0.06), (0.75, 0.0), (0.98, 0.0)],
    ),
    scales=dict(size=0.04, height=0.0009, seam=0.05, var=0.06, glint=0.8),
    eye=dict(center=(0.1, 0.045), r=0.027), irid=0.5, eye_scale=1.0,
    fins=[
        dict(name='dorsal', pivot=(0.6, 0.0), ray_spacing=0.035, alpha=0.8,
             poly=[(0.24, 0.12), (0.27, 0.175), (0.45, 0.2), (0.7, 0.185), (0.88, 0.15), (0.95, 0.09),
                   (0.88, 0.07), (0.5, 0.12)]),
        dict(name='anal', pivot=(0.7, 0.0), ray_spacing=0.035, alpha=0.8,
             poly=[(0.5, -0.1), (0.53, -0.16), (0.72, -0.17), (0.88, -0.135), (0.94, -0.08), (0.88, -0.06),
                   (0.6, -0.09)]),
        dict(name='caudal', pivot=(0.93, 0.0), ray_spacing=0.07, alpha=0.82, edge_soft=0.012,
             poly=[(0.93, 0.05), (1.03, 0.08), (1.13, 0.13), (1.22, 0.19), (1.2, 0.1), (1.155, 0.0),
                   (1.2, -0.1), (1.22, -0.19), (1.13, -0.13), (1.03, -0.08), (0.93, -0.045)]),
    ],
    pectoral=dict(pivot=(0.25, -0.01), base=(0.255, -0.01), ray_spacing=0.1, alpha=0.25, ray_alpha=0.2,
                  tint='#7aa6e0', tint_amt=0.25, flap=0.9, rot=24,
                  poly=[(0.25, 0.02), (0.31, 0.03), (0.37, 0.0), (0.38, -0.03), (0.32, -0.05), (0.25, -0.035)]),
    color=wrasse_color, swim=dict(SWIM_LABRIFORM, amp=0.14, body=0.06, wavelength=0.95, pivot=0.25), seed=5,
)

# =========================================================== BULLETHEAD PARROTFISH (terminal phase)
def parrot_color(r):
    X, Y, v = r.X, r.Y, r.v
    base = canvas(r, '#2E9C8C')
    base = mix(base, hexcol('#1E7A78'), smoothstep(0.2, 1.0, v) * 0.5)
    base = mix(base, hexcol('#45B8A2'), smoothstep(-0.1, -1.0, v) * 0.4)
    # salmon-pink scale margins (the classic parrotfish "net")
    # pigment sits on the exposed (posterior) rim of each overlapping scale,
    # broken up and fading toward the belly
    edge = (1 - smoothstep(0.01, 0.05, r.scale_edge)) * smoothstep(0.0, 0.35, r.scale_dx)
    edge = edge * r.scale_mask * (0.55 + 0.45 * r.scale_rnd) * (0.7 + 0.3 * fbm(X, Y, 12, 2, 61))
    edge = edge * smoothstep(-1.0, -0.4, v)
    base = mix(base, hexcol('#D89A82'), np.clip(edge * 0.6, 0, 1))
    base = mix(base, hexcol('#5FB89A'), smoothstep(0.3, 0.6, r.scale_dx) * r.scale_mask * 0.0)
    # pale yellow-green wash on the posterior flank
    base = mix(base, hexcol('#B8D27A'), ellipse_mask(X, Y, (0.68, -0.01), 0.18, 0.12, 0.0, 0.08) * r.body_a * 0.55)
    # head: blue-green above, orange-pink cheek with green line from the mouth
    hm = r.head * r.body_a
    base = mix(base, hexcol('#2FA39A'), hm)
    cheek = ellipse_mask(X, Y, (0.17, -0.06), 0.13, 0.08, 0.15, 0.03) * hm
    base = mix(base, hexcol('#EAA070'), cheek)
    d = polyline_dist(X, Y, [(0.03, -0.035), (0.1, -0.02), (0.16, 0.03), (0.19, 0.1)])
    base = mix(base, hexcol('#3FB59A'), smoothstep(0.012, 0.007, d) * hm)
    d = polyline_dist(X, Y, [(0.03, -0.06), (0.12, -0.12), (0.22, -0.13)])
    base = mix(base, hexcol('#3FB59A'), smoothstep(0.01, 0.006, d) * hm)
    # beak (fused teeth)
    beak = ellipse_mask(X, Y, (0.0, -0.025), 0.035, 0.03, 0.0, 0.004) * r.body_a
    base = mix(base, hexcol('#5FD0C0'), beak)
    # fins: salmon with blue-green margins
    for nm in ('dorsal', 'anal'):
        base = mix(base, hexcol('#E08870'), fin_only(r, nm))
        base = mix(base, hexcol('#3FB0B8'), fin_edge(r, nm, 0.25, 0.05))
        base = mix(base, hexcol('#3FB0B8'), fin_band(r, nm, 0.0, 0.1, 0.03) * 0.6)
    cm = fin_only(r, 'caudal')
    base = mix(base, hexcol('#3AA6A0'), cm)
    base = mix(base, hexcol('#E39078'), fin_band(r, 'caudal', 0.2, 0.75, 0.08) * smoothstep(0.1, 0.04, np.abs(Y)) * 0.8)
    base = mix(base, hexcol('#4FC0D8'), fin_edge(r, 'caudal', 0.1, 0.03))
    base = mix(base, hexcol('#E08870'), r.fin_masks['pelvic'])
    return fish_eye(r, base, iris='#a0502a', ring='#e8a050', rim='#1E7A78', rim_amt=0.3)

PARROTFISH = dict(
    name='parrotfish', length_px=245, bounds=(0.0, 1.2, -0.29, 0.3),
    body=dict(
        top=[(0, -0.02), (0.008, 0.01), (0.03, 0.07), (0.08, 0.14), (0.16, 0.195), (0.28, 0.225),
             (0.45, 0.232), (0.62, 0.2), (0.78, 0.14), (0.9, 0.1), (1.0, 0.085)],
        bottom=[(0, -0.02), (0.008, -0.045), (0.04, -0.09), (0.1, -0.13), (0.2, -0.165), (0.35, -0.188),
                (0.55, -0.178), (0.72, -0.14), (0.86, -0.1), (1.0, -0.075)],
        width=[(0, 0.0), (0.03, 0.035), (0.15, 0.07), (0.35, 0.085), (0.6, 0.072), (0.85, 0.042), (1, 0.03)],
        section_pow=0.55,
        gill=dict(curve=[(0.24, 0.2), (0.28, 0.08), (0.28, -0.05), (0.23, -0.16)], depth=0.003),
    ),
    scales=dict(size=0.045, height=0.0012, seam=0.03, var=0.07, glint=0.6, jitter=0.25),
    eye=dict(center=(0.14, 0.1), r=0.029), irid=0.4, eye_scale=1.0,
    fins=[
        dict(name='dorsal', pivot=(0.6, 0.0), ray_spacing=0.04, alpha=0.8,
             poly=[(0.27, 0.21), (0.3, 0.27), (0.5, 0.3), (0.75, 0.25), (0.9, 0.17), (0.95, 0.1),
                   (0.88, 0.09), (0.5, 0.18)]),
        dict(name='anal', pivot=(0.72, 0.0), ray_spacing=0.04, alpha=0.8,
             poly=[(0.58, -0.17), (0.62, -0.24), (0.76, -0.24), (0.9, -0.17), (0.95, -0.085), (0.88, -0.08),
                   (0.65, -0.15)]),
        dict(name='caudal', pivot=(0.93, 0.0), ray_spacing=0.08, alpha=0.82, edge_soft=0.012,
             poly=[(0.93, 0.07), (1.03, 0.1), (1.12, 0.15), (1.19, 0.19), (1.18, 0.08), (1.16, 0.0),
                   (1.18, -0.08), (1.19, -0.19), (1.12, -0.15), (1.03, -0.1), (0.93, -0.065)]),
        dict(name='pelvic', pivot=(0.3, -0.14), ray_spacing=0.1, alpha=0.8, front=True,
             poly=[(0.29, -0.17), (0.33, -0.23), (0.38, -0.25), (0.39, -0.22), (0.34, -0.165)]),
    ],
    pectoral=dict(pivot=(0.29, -0.02), base=(0.3, -0.02), ray_spacing=0.1, alpha=0.25, ray_alpha=0.2,
                  tint='#40c0c0', tint_amt=0.3, flap=0.88, rot=22,
                  poly=[(0.29, 0.01), (0.35, 0.025), (0.43, 0.0), (0.45, -0.04), (0.38, -0.06), (0.29, -0.045)]),
    color=parrot_color, swim=dict(SWIM_LABRIFORM, pivot=0.3), seed=6,
)

# =========================================================== ANTHIAS (bicolor)
def anthias_color(r):
    X, Y, v = r.X, r.Y, r.v
    base = canvas(r, '#E46CA8')
    up = smoothstep(-0.05, 0.12, v + 0.03 * np.sin(X * 14))
    base = mix(base, hexcol('#F69A2C'), up)
    base = mix(base, hexcol('#F7B23C'), smoothstep(0.5, 1.0, v) * 0.5)
    base = mix(base, hexcol('#EE8AC0'), smoothstep(-0.3, -1.0, v) * 0.5)
    # lavender stripe from snout under the eye to the pectoral
    d = polyline_dist(X, Y, [(0.0, 0.0), (0.08, 0.0), (0.16, -0.01), (0.24, -0.02)])
    base = mix(base, hexcol('#C9A6EE'), smoothstep(0.01, 0.005, d) * r.body_a)
    dors = fin_only(r, 'dorsal')
    base = mix(base, hexcol('#F7B03A'), dors)
    base = mix(base, hexcol('#F2D040'), r.fin_masks['filament'])
    base = mix(base, hexcol('#E86AB0'), fins_mask(r, ('anal', 'pelvic')))
    cm = fin_only(r, 'caudal')
    base = mix(base, hexcol('#F2A040'), cm)
    base = mix(base, hexcol('#E070B8'), cm * smoothstep(0.07, 0.12, np.abs(Y)))
    base = mix(base, hexcol('#C090E8'), fin_edge(r, 'caudal', 0.08, 0.03) * smoothstep(0.08, 0.12, np.abs(Y)))
    return fish_eye(r, base, iris='#6a2a50', ring='#e090c0', rim='#b04080', rim_amt=0.3)

ANTHIAS = dict(
    name='anthias', length_px=155, bounds=(0.0, 1.27, -0.36, 0.46),
    body=dict(
        top=[(0, -0.005), (0.01, 0.02), (0.04, 0.05), (0.1, 0.1), (0.2, 0.158), (0.35, 0.185),
             (0.55, 0.175), (0.75, 0.128), (0.9, 0.08), (1.0, 0.065)],
        bottom=[(0, -0.005), (0.012, -0.025), (0.05, -0.055), (0.12, -0.1), (0.25, -0.145), (0.42, -0.16),
                (0.6, -0.145), (0.78, -0.105), (0.9, -0.07), (1.0, -0.06)],
        width=[(0, 0.0), (0.03, 0.022), (0.12, 0.05), (0.3, 0.065), (0.6, 0.055), (0.85, 0.032), (1, 0.022)],
        section_pow=0.6,
        gill=dict(curve=[(0.22, 0.15), (0.255, 0.05), (0.25, -0.05), (0.22, -0.13)], depth=0.0025),
    ),
    scales=dict(size=0.028, height=0.0011, seam=0.07, var=0.07, glint=0.9),
    eye=dict(center=(0.12, 0.055), r=0.036),
    fins=[
        dict(name='dorsal', pivot=(0.6, 0.0), ray_spacing=0.04, alpha=0.75,
             poly=[(0.24, 0.16), (0.28, 0.25), (0.4, 0.27), (0.6, 0.265), (0.78, 0.235), (0.9, 0.16),
                   (0.94, 0.09), (0.86, 0.07), (0.5, 0.14)]),
        dict(name='filament', pivot=(0.3, 0.0), rays=False, alpha=0.95, edge_soft=0.004, thick=0.002, fray=0.0,
             raw=True, poly=ribbon([(0.31, 0.17), (0.33, 0.3), (0.355, 0.4), (0.39, 0.44)], 0.009, 0.003)),
        dict(name='anal', pivot=(0.7, 0.0), ray_spacing=0.04, alpha=0.8,
             poly=[(0.56, -0.13), (0.62, -0.24), (0.7, -0.3), (0.8, -0.24), (0.9, -0.12), (0.92, -0.07),
                   (0.84, -0.07), (0.65, -0.12)]),
        dict(name='caudal', pivot=(0.93, 0.0), ray_spacing=0.07, alpha=0.82, edge_soft=0.012,
             poly=[(0.93, 0.05), (1.03, 0.08), (1.14, 0.14), (1.26, 0.23), (1.2, 0.11), (1.15, 0.0),
                   (1.2, -0.11), (1.26, -0.23), (1.14, -0.14), (1.03, -0.08), (0.93, -0.045)]),
        dict(name='pelvic', pivot=(0.26, -0.12), ray_spacing=0.1, alpha=0.85, front=True,
             poly=[(0.24, -0.14), (0.28, -0.24), (0.36, -0.33), (0.38, -0.3), (0.32, -0.18), (0.29, -0.135)]),
    ],
    pectoral=dict(pivot=(0.25, -0.02), base=(0.26, -0.02), ray_spacing=0.1, alpha=0.25, ray_alpha=0.2,
                  tint='#f4a0c8', tint_amt=0.3, flap=0.7, rot=15,
                  poly=[(0.25, 0.01), (0.31, 0.02), (0.4, -0.01), (0.42, -0.05), (0.35, -0.07), (0.25, -0.05)]),
    color=anthias_color, swim=dict(SWIM_CARANGIFORM, pivot=0.25), seed=7,
)

# =========================================================== STRIPEBELLY PUFFER (Arothron hispidus)
def puffer_color(r):
    X, Y, v = r.X, r.Y, r.v
    base = canvas(r, '#76704F')
    base = mix(base, hexcol('#5E5A40'), smoothstep(0.3, 1.0, v) * 0.5)
    belly = smoothstep(-0.05, -0.35, v + 0.05 * np.sin(X * 10))
    base = mix(base, hexcol('#F1EEE2'), belly * r.body_a)
    # dark longitudinal stripes along the belly sides
    st = 0.5 + 0.5 * np.cos(2 * np.pi * (v * 7.5 + 0.25 * np.sin(X * 6)))
    st = smoothstep(0.55, 0.8, st) * smoothstep(-0.15, -0.35, v) * smoothstep(-0.98, -0.8, v) * r.body_a
    base = mix(base, hexcol('#5d5640'), st * 0.85)
    # white spots on back, sides and tail
    sp_a = spots(X, Y, 0.032, 0.0085, seed=11, jit=0.95, rad_var=0.8) * smoothstep(0.15, 0.45, X)
    sp_b = spots(X, Y, 0.021, 0.0055, seed=19, jit=0.95, rad_var=0.8) * smoothstep(0.5, 0.2, X)
    sp_ = np.maximum(sp_a, sp_b) * (fbm(X, Y, 14, 2, 5) > 0.3) * (1 - belly)
    base = base * (0.85 + 0.3 * fbm(X, Y, 9, 3, 6))[..., None]
    sp_ = sp_ * np.maximum(r.body_a, fin_only(r, 'caudal'))
    base = mix(base, hexcol('#F4F1E6'), sp_)
    # dark blotch with pale ring around the pectoral base
    pb = (0.33, -0.01)
    dpb = np.hypot((X - pb[0]) / 1.0, (Y - pb[1]) / 1.3)
    blot = smoothstep(0.045, 0.025, dpb + 0.012 * (fbm(X, Y, 20, 2, 3) - 0.5)) * r.body_a
    base = mix(base, hexcol('#3a3528'), blot * 0.85)
    # pale rings around the eye, dark mouth
    de = r.eye_de
    base = mix(base, hexcol('#E8E2C8'), smoothstep(1.9, 1.7, de) * smoothstep(1.2, 1.4, de) * r.body_a)
    base = mix(base, hexcol('#2a2820'), smoothstep(0.025, 0.012, X) * r.body_a)
    base = mix(base, hexcol('#8a8264'), fins_mask(r, ('dorsal', 'anal')))
    base = mix(base, hexcol('#6e684c'), fin_only(r, 'caudal') * (1 - sp_))
    return fish_eye(r, base, iris='#3a4a30', ring='#d8c070', rim='#2a2820', rim_amt=0.3)

PUFFER = dict(
    name='stripebelly_puffer', length_px=175, bounds=(0.0, 1.24, -0.31, 0.31),
    body=dict(
        top=[(0, 0.0), (0.008, 0.03), (0.04, 0.075), (0.11, 0.135), (0.22, 0.19), (0.35, 0.215),
             (0.5, 0.205), (0.65, 0.165), (0.8, 0.11), (0.92, 0.075), (1.0, 0.065)],
        bottom=[(0, 0.0), (0.008, -0.028), (0.05, -0.08), (0.12, -0.14), (0.24, -0.2), (0.38, -0.225),
                (0.52, -0.215), (0.66, -0.165), (0.8, -0.105), (0.92, -0.07), (1.0, -0.06)],
        width=[(0, 0.0), (0.03, 0.06), (0.12, 0.12), (0.35, 0.16), (0.6, 0.13), (0.85, 0.06), (1, 0.035)],
        section_pow=0.5,
    ),
    scales=dict(size=0.03, height=0.0, seam=0.0, var=0.0, glint=0.0, mask=0.0),
    micro=0.0008, mottle=0.12, gloss=0.35, shininess=35,
    eye=dict(center=(0.2, 0.085), r=0.035),
    fins=[
        dict(name='dorsal', pivot=(0.74, 0.08), ray_spacing=0.09, alpha=0.55, fin_flesh=0.3,
             poly=[(0.65, 0.15), (0.69, 0.235), (0.76, 0.275), (0.82, 0.24), (0.85, 0.14), (0.8, 0.1)]),
        dict(name='anal', pivot=(0.76, -0.08), ray_spacing=0.09, alpha=0.55,
             poly=[(0.67, -0.15), (0.71, -0.23), (0.78, -0.26), (0.84, -0.22), (0.86, -0.13), (0.8, -0.09)]),
        dict(name='caudal', pivot=(0.94, 0.0), ray_spacing=0.08, alpha=0.8, edge_soft=0.015,
             poly=[(0.94, 0.055), (1.04, 0.1), (1.13, 0.13), (1.2, 0.11), (1.235, 0.0), (1.2, -0.11),
                   (1.13, -0.13), (1.04, -0.1), (0.94, -0.05)]),
    ],
    pectoral=dict(pivot=(0.33, -0.01), base=(0.34, -0.01), ray_spacing=0.1, alpha=0.3, ray_alpha=0.2,
                  tint='#c8c0a0', tint_amt=0.2, flap=0.8, rot=20, rate=2,
                  poly=[(0.33, 0.035), (0.38, 0.05), (0.43, 0.03), (0.445, -0.02), (0.41, -0.06), (0.34, -0.055)]),
    color=puffer_color,
    swim=dict(SWIM_BALISTIFORM, amp=0.06, body=0.0, persp=0.8), seed=8,
)

# =========================================================== TANG SHAPE (Acanthurus, shared)
def acanthurus_body():
    return dict(
        top=[(0, 0.0), (0.01, 0.02), (0.04, 0.04), (0.09, 0.08), (0.16, 0.15), (0.26, 0.225), (0.4, 0.265),
             (0.56, 0.255), (0.7, 0.205), (0.83, 0.13), (0.93, 0.085), (1.0, 0.075)],
        bottom=[(0, 0.0), (0.01, -0.02), (0.05, -0.05), (0.12, -0.1), (0.22, -0.175), (0.36, -0.235),
                (0.52, -0.245), (0.68, -0.195), (0.82, -0.12), (0.93, -0.075), (1.0, -0.068)],
        width=[(0, 0.0), (0.03, 0.018), (0.12, 0.045), (0.3, 0.065), (0.5, 0.06), (0.75, 0.04), (0.9, 0.024),
               (1.0, 0.017)],
        section_pow=0.6,
        gill=dict(curve=[(0.26, 0.22), (0.3, 0.1), (0.3, -0.04), (0.25, -0.18)], depth=0.003),
    )

def acanthurus_fins(lunate=0.0):
    t = lunate
    return [
        dict(name='dorsal', pivot=(0.6, 0.0), ray_spacing=0.04, alpha=0.8,
             poly=[(0.24, 0.22), (0.28, 0.3), (0.4, 0.36), (0.58, 0.37), (0.76, 0.33), (0.88, 0.24),
                   (0.95, 0.13), (0.97, 0.07), (0.88, 0.07), (0.55, 0.2), (0.3, 0.2)]),
        dict(name='anal', pivot=(0.62, 0.0), ray_spacing=0.045, alpha=0.8,
             poly=[(0.4, -0.22), (0.46, -0.31), (0.6, -0.35), (0.76, -0.31), (0.88, -0.22), (0.95, -0.1),
                   (0.97, -0.05), (0.88, -0.05), (0.6, -0.17)]),
        dict(name='caudal', pivot=(0.93, 0.0), ray_spacing=0.07, alpha=0.82, edge_soft=0.012,
             poly=[(0.93, 0.055), (1.03, 0.09), (1.12, 0.14 + 0.03 * t), (1.2 + 0.05 * t, 0.18 + 0.04 * t),
                   (1.19, 0.08), (1.17 - 0.03 * t, 0.0), (1.19, -0.08), (1.2 + 0.05 * t, -0.18 - 0.04 * t),
                   (1.12, -0.14 - 0.03 * t), (1.03, -0.085), (0.93, -0.05)]),
        dict(name='pelvic', pivot=(0.26, -0.13), ray_spacing=0.12, alpha=0.8, front=True,
             poly=[(0.24, -0.17), (0.28, -0.26), (0.32, -0.3), (0.34, -0.27), (0.3, -0.19), (0.27, -0.16)]),
    ]

ACANTH_PECT = dict(pivot=(0.3, -0.04), base=(0.31, -0.04), ray_spacing=0.1, alpha=0.25, ray_alpha=0.2,
                   tint='#e0d8a8', tint_amt=0.2, flap=0.7, rot=14,
                   poly=[(0.3, -0.01), (0.36, 0.01), (0.45, -0.02), (0.49, -0.06), (0.44, -0.1), (0.36, -0.09),
                         (0.3, -0.065)])

# =========================================================== CONVICT TANG (manini)
def convict_color(r):
    X, Y, v = r.X, r.Y, r.v
    black = hexcol('#18181a')
    base = canvas(r, '#EEF0E4')
    base = mix(base, hexcol('#D6D9A4'), smoothstep(-0.1, 0.9, v) * 0.75)
    base = mix(base, hexcol('#F4F4EE'), smoothstep(-0.2, -0.9, v) * 0.5)
    # six narrow black bars (eye bar, then five on the body; last is a short peduncle bar)
    bars = [((0.21, 0.27), (0.17, -0.17), 0.011), ((0.36, 0.3), (0.34, -0.26), 0.012),
            ((0.52, 0.3), (0.52, -0.28), 0.012), ((0.67, 0.26), (0.69, -0.24), 0.012),
            ((0.81, 0.17), (0.83, -0.16), 0.011)]
    m = np.zeros(X.shape, np.float32)
    for p0, p1, w in bars:
        d = np.abs(line_dist(X, Y, p0, p1) + 0.004 * np.sin(Y * 30))
        m = np.maximum(m, smoothstep(w + 0.003, w - 0.002, d))
    ped = smoothstep(0.012, 0.007, np.abs(line_dist(X, Y, (0.94, 0.1), (0.95, -0.1)))) * smoothstep(0.04, 0.02, np.abs(Y))
    m = np.maximum(m, ped)
    # bars run a little way into the fin bases
    m = m * np.maximum(r.body_a, (1 - r.body_a) * smoothstep(0.04, 0.0, r.dout))
    base = mix(base, black, m)
    fins = fins_mask(r, ('dorsal', 'anal', 'caudal', 'pelvic'))
    base = mix(base, hexcol('#E6DE9C'), fins * (1 - m))
    base = mix(base, hexcol('#3a3a30'), smoothstep(0.02, 0.008, X) * r.body_a * 0.6)
    return fish_eye(r, base, iris='#1a1a14', ring='#8a8a50', rim='#18181a', rim_amt=0.0)

CONVICT_TANG = dict(
    name='convict_tang', length_px=185, bounds=(0.0, 1.22, -0.39, 0.41),
    body=acanthurus_body(), scales=dict(size=0.016, height=0.0009, seam=0.04, var=0.05, glint=0.6),
    eye=dict(center=(0.2, 0.1), r=0.035), fins=acanthurus_fins(0.2), pectoral=ACANTH_PECT,
    color=convict_color, swim=dict(SWIM_LABRIFORM, pivot=0.3), seed=9,
)

# =========================================================== ACHILLES TANG
def achilles_color(r):
    X, Y, v = r.X, r.Y, r.v
    base = canvas(r, '#1E1917')
    base = mix(base, hexcol('#2a221e'), smoothstep(0.5, -0.8, v) * 0.5 * r.body_a)
    # orange teardrop around the peduncle spine, pointing forward
    drop = r.mask([(0.66, 0.0), (0.76, 0.05), (0.88, 0.075), (0.97, 0.062), (0.995, 0.0), (0.97, -0.062),
                   (0.88, -0.075), (0.76, -0.05)], smooth=True)
    drop = np.clip(_nd.gaussian_filter(drop, 0.006 * r.ppu), 0, 1) * r.body_a
    base = mix(base, hexcol('#F2561C'), drop)
    base = mix(base, hexcol('#F57A32'), drop * smoothstep(0.75, 0.95, X) * 0.4)
    # white margin of the gill cover + pale chin spot
    if hasattr(r, 'gill_d'):
        gm = smoothstep(0.02, 0.01, r.gill_d) * r.body_a * (r.head > 0.3) * smoothstep(0.5, -0.2, r.v)
        base = mix(base, hexcol('#EDEDEA'), gm)
    base = mix(base, hexcol('#9EC4E0'), ellipse_mask(X, Y, (0.07, -0.05), 0.03, 0.02, 0.4, 0.008) * r.body_a * 0.7)
    # fins: black with thin light-blue margins, orange line along dorsal/anal base
    for nm in ('dorsal', 'anal'):
        base = mix(base, hexcol('#1a1614'), fin_only(r, nm))
        base = mix(base, hexcol('#A8D4F0'), fin_edge(r, nm, 0.05, 0.02))
    cm = fin_only(r, 'caudal')
    base = mix(base, hexcol('#1a1614'), cm)
    base = mix(base, hexcol('#F05A20'), fin_band(r, 'caudal', 0.35, 0.62, 0.05) * smoothstep(0.16, 0.1, np.abs(Y)))
    base = mix(base, hexcol('#ECECE6'), fin_edge(r, 'caudal', 0.07, 0.02))
    base = mix(base, hexcol('#1a1614'), r.fin_masks['pelvic'])
    return fish_eye(r, base, iris='#2a1a12', ring='#6a4a30', rim='#1E1917', rim_amt=0.0)

ACHILLES_TANG = dict(
    name='achilles_tang', length_px=195, bounds=(0.0, 1.26, -0.39, 0.41),
    body=acanthurus_body(), scales=dict(size=0.016, height=0.0009, seam=0.03, var=0.04, glint=0.6),
    eye=dict(center=(0.2, 0.1), r=0.035), fins=acanthurus_fins(1.0),
    pectoral=dict(ACANTH_PECT, tint='#302a26', tint_amt=0.1),
    color=achilles_color, swim=dict(SWIM_LABRIFORM, pivot=0.3), gloss=0.4, seed=10,
)

SPECIES = {s['name']: s for s in (YELLOW_TANG, MOORISH_IDOL, HUMUHUMU, RACCOON, ORNATE, SADDLE_WRASSE,
                                  PARROTFISH, ANTHIAS, PUFFER, CONVICT_TANG, ACHILLES_TANG)}
