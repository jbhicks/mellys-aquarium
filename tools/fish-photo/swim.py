#!/usr/bin/env python3
"""Warp right-facing fish cutouts into N-frame seamless swim loops and write game sheets.

usage: swim.py [species ...] [--frames 6] [--cut cut] [--out out] [--dest DIR]

For each species (see SPECIES below) the cutout cut/<name>.png is fitted into the game's
frame size for that species (same WxH as the existing images/fish sheets: FRAME[name]),
warped per frame with a smooth backward-mapped displacement field on PREMULTIPLIED RGBA
(cubic sampling), downscaled with premultiplied Lanczos, colour graded, and written as
<name>_r.png (frames left->right) and <name>_l.png (each frame mirrored in place)."""
import sys, os, argparse, json, hashlib, time, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))


def emit_provenance(name, a_):
    """Law-P record for the PHOTO ROUTE (v1-parity, BAKE-01 era). The 3D film
    route certifies via negatives (turn_bake.py); a flat card has none - the
    card + params reproduce the bytes deterministically, so that is the record.
    Content-addressed: candidate-round records stay inert until those exact bytes
    ship. Last bake per species wins (same law as turn_bake's per-id rule).
    """
    if getattr(a_, 'no_provenance', False):
        return
    card = os.path.join(a_.cut, name + '.png')
    if not os.path.exists(card):
        print('provenance: NO CARD for %s (custom --cut?) - record skipped' % name)
        return
    sheets = {}
    for tag in ('', 'turn_', 'turn2_'):
        for suf in ('r', 'l'):
            p = os.path.join(a_.out, '%s%s_%s.png' % (tag, name, suf))
            if os.path.exists(p):
                sheets[(tag or 'swim_') + suf] = hashlib.md5(open(p, 'rb').read()).hexdigest()
    if not sheets:
        return
    root = os.path.abspath(os.path.join(HERE, '..', '..'))
    rec = {'tool': 'tools/fish-photo/swim.py', 'species': name,
           'baked_at': time.strftime('%Y-%m-%d %H:%M:%S'),
           'card': {'file': os.path.relpath(card, root),
                    'md5': hashlib.md5(open(card, 'rb').read()).hexdigest()},
           'params': {'frames': a_.frames, 'grade': a_.grade,
                      'fill_holes': bool(getattr(a_, 'fill_holes', False)),
                      'fin_fill': bool(SPECIES.get(name, {}).get('fin_fill', False)),
                      'lighting_3d': bool(getattr(a_, 'lighting_3d', False))},
           'sheets': sheets}
    ppath = os.path.join(root, 'tools', 'webgl', 'pilot', 'bake_provenance.json')
    allp = json.load(open(ppath)) if os.path.exists(ppath) else []
    allp = [e for e in allp if not (e.get('tool') and e.get('species') == name)] + [rec]
    json.dump(allp, open(ppath, 'w', encoding='utf-8', newline='\n'), indent=1)
    print('provenance: photo-route record for %s -> %s (%d sheets)'
          % (name, os.path.relpath(ppath, root), len(sheets)))



# On-screen frame size (px, 720p) of the near/native depth bucket. This was the
# hand-kept v0.9.0 sheet table until 2026-11-24; the values below are now
# GENERATED from the shipped sheet bytes via fish_manifest.json (BAKE-05 half-1),
# which corrected 12 stale entries - most were v0.9.0-era heights left behind by
# later re-cuts (e.g. queen_angelfish 95 -> the shipped 76). A future re-film
# therefore cannot silently resize a shipped fish off an old note.
# (provenance for the FRAME values below; comments preserved verbatim from the
#  hand-maintained table, values now generated - BAKE-05 half-1, 2026-11-24)
# milletseed_butterfly: v0.25.28 direct-2D candidate (Hawaiian endemic, same disc body as the raccoon)
# pyramid_butterfly: v0.25.28 direct-2D candidate (white/orange teardrop body)
# spotfin: v0.25.28 direct-2D candidate: same cell as the shipped sheet
# flame_angel: FLEET-01 red census gap: small deep-bodied angelfish
# clown_wrasse: FLEET-01 magenta/pink census gap: slender terminal-phase wrasse
# pink_maomao: FLEET-01 magenta census closer (direct-2D candidate, fusiform anthiid)
# whitetip: v0.17.0 rare visitor (tools/fish-photo/visitors, --cut visitors/cut); no shipped sheet -
#   value owned by fish_manifest.json visitors.cell, NOT byte-derived
# cleaner_wrasse: v0.15.0 cleaning station (not a catalog species), runtime_special
# BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
FRAME = {
    'achilles_tang': (110, 62),
    'anthias': (75, 53),
    'cleaner_wrasse': (100, 31),
    'clown_wrasse': (135, 52),
    'convict_tang': (100, 49),
    'flame_angel': (105, 85),
    'garibaldi_damselfish': (110, 80),
    'green_chromis': (80, 47),
    'hawaiian_sergeant': (100, 45),
    'humuhumu': (115, 63),
    'mandarin_fish': (80, 57),
    'milletseed_butterfly': (105, 85),
    'moorish_idol': (140, 117),
    'ornate_butterfly': (100, 69),
    'pacific_blue_tang': (110, 62),
    'parrotfish': (150, 70),
    'pink_maomao': (110, 48),
    'pyramid_butterfly': (105, 85),
    'queen_angelfish': (120, 75),
    'raccoon_butterfly': (105, 90),
    'saddle_wrasse': (130, 46),
    'spotfin': (100, 73),
    'stripebelly_puffer': (120, 60),
    'whitetip': (350, 120),
    'yellow_tang': (110, 78),
}
# END GENERATED (fish_manifest.json via manifest_emit.py)

TAIL = dict(amp=0.044, head=0.005, pow=1.75, k=2.7, s_mid=0.925, s_amp=0.075,
            flutter=0.015, tail_shade=0.12, body_shade=0.08, body_flex=0.42, defringe=0.30, pect=None)
BODY = dict(amp=0.032, head=0.004, pow=1.70, k=3.0, s_mid=0.935, s_amp=0.065,
            flutter=0.013, tail_shade=0.10, body_shade=0.07, body_flex=0.38, defringe=0.30, pect=None)
def style(base, **kw):
    d = dict(base); d.update(kw); return d
# pect = (base_x, base_y, radius, degrees) in cutout pixels: small pectoral "rowing" rotation
SPECIES = {
    'yellow_tang': style(TAIL),
    'moorish_idol': style(TAIL, amp=0.036, ped=0.74),
    'humuhumu': style(TAIL, amp=0.036, flutter=0.014),
    'raccoon_butterfly': style(TAIL),
    'milletseed_butterfly': style(TAIL, defringe=0.50),
    'pyramid_butterfly': style(TAIL, defringe=0.95),
    'ornate_butterfly': style(TAIL),
    'convict_tang': style(TAIL),
    'achilles_tang': style(TAIL),
    'anthias': style(TAIL, amp=0.042, s_amp=0.06),
    'saddle_wrasse': style(BODY, pect=(836, 238, 130, 9)),
    'parrotfish': style(BODY, pect=(703, 245, 170, 7)),
    'cleaner_wrasse': style(BODY, amp=0.030, pect=(615, 165, 70, 14)),
    'stripebelly_puffer': style(BODY, amp=0.020, s_mid=0.94, s_amp=0.06, pect=(673, 210, 150, 12)),
    'spotfin': style(TAIL, defringe=0.90),        # v0.25.28 direct-2D candidate (butterflyfish tail wave)
    # FA09 ruling 2026-11-29: T3e/T3f repaint rungs REJECTED — the photo's
    # caudal IS a pale tan fan (colour is faithful); the real defect is lost ray
    # striation at bake scale. Repaint only blobs it further (rock 30.6->40.9%).
    # Mechanism kept dormant pending a texture-preserving lever. See DECISION-LOG.
    'flame_angel': style(TAIL, defringe=0.20, fin_fill=False),  # FLEET-01 red census gap (Centropyge tail wave, preserves blue fin rim)
    'clown_wrasse': style(BODY, amp=0.036, pow=1.65, k=3.1, flutter=0.014,
                          pect=(1800, 465, 110, 13), defringe=0.35, grade=0.0, contrast=1.05),   # FLEET-01 labriform/body wave (ungraded per d88a336; subtle contrast preserves head-dark keep 13%)
    'pink_maomao': style(TAIL, amp=0.046, pow=1.70, k=2.8, flutter=0.016, defringe=1.00),  # fusiform anthiid wave
    # new-v2 species (AI flat-render source): a little more tail amp + flutter than
    # the legacy photo species so the cleaner art doesn't look frozen, but kept
    # conservative because the AI flat-render fins tear if the warp is too strong.
    'hawaiian_sergeant': style(TAIL, amp=0.046, flutter=0.016, defringe=0.30),
    'green_chromis': style(TAIL, amp=0.038, flutter=0.012),
    'garibaldi_damselfish': style(TAIL, amp=0.038, flutter=0.012),
    'mandarin_fish': style(TAIL, amp=0.034, s_amp=0.06, flutter=0.012),
    'queen_angelfish': style(TAIL, amp=0.038, flutter=0.012),
    'pacific_blue_tang': style(TAIL, amp=0.038, flutter=0.012),
    # smooth, long-wavelength tail sweep for the reef shark
    'whitetip': style(TAIL, amp=0.040, head=0.004, pow=2.0, k=1.5, s_mid=0.93, s_amp=0.07, flutter=0.0, tail_shade=0.08),
}

def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def analyse(a, ped=None):
    cols = np.nonzero(a.max(0) > 0.1)[0]; xt, xn = cols.min(), cols.max(); L = xn - xt
    h = (a > 0.5).sum(0).astype(float)
    if ped is None:   # caudal peduncle = narrowest opaque column in the rear 12-40 % of the length
        lo, hi = int(xt + 0.16 * L), int(xt + 0.4 * L)
        xc = lo + int(np.argmin(ndimage.uniform_filter1d(h[lo:hi], 9)))
    else:
        xc = int(xn - ped * L)
    rows = np.nonzero(a[:, xc] > 0.5)[0]; yc = rows.mean() if len(rows) else a.shape[0] / 2
    H = ((a > 0.5).sum(1) > 0).sum()
    return xt, xn, xc, yc, L, H

def apply_lighting_3d(out, info, t, P, X, Y):
    """2D-to-3D Wave-Synced Specular + Near/Far Tail Shading + Overhead Cyan-White Dorsal Rim Light.

    Computes a smooth analytic elliptic normal map across the fish body, perturbed by the
    local swim-wave slope (dz/dx = -dZ/du / L) to ripple dynamic lighting along the fish flank.
    """
    xt, xn, xc, yc, L, H = info
    ph = 2 * np.pi * t
    al = out[..., 3]
    m_opaque = al > 0.05
    if not m_opaque.any():
        return out

    # 1. Body & spine coordinates
    u_col = np.clip((xn - X) / L, 0.0, 1.25)
    v_raw = (Y - yc) / (0.5 * H)
    v = np.clip(v_raw, -1.0, 1.0)

    # 2. Analytic elliptic normal map (unperturbed body)
    # v < 0 is dorsal (upward, Ny < 0), v > 0 is ventral (downward, Ny > 0)
    N_by = 0.82 * v
    # Body slopes forward at snout (u < 0.42), backward toward peduncle
    N_bx = 0.45 * np.clip(0.42 - u_col, -0.7, 0.7) * np.clip(1.0 - v * v, 0.0, 1.0)

    # 3. Wave slope perturbation (dz/dx)
    # Wave displacement in Z: Z_wave = L * env(u) * sin(ph - k*u)
    # Lateral slope: dZ/dX = - (dZ/du) / L = k * env(u) * cos(ph - k*u)
    env = P['head'] + P['amp'] * (u_col ** P['pow'])
    slope_x = P['k'] * env * np.cos(ph - P['k'] * u_col)

    # Wave normal tilt (angular modulation in X-Z plane)
    N_x = N_bx + 4.5 * slope_x
    N_y = N_by
    N_z = np.sqrt(np.maximum(0.04, 1.0 - np.clip(N_x * N_x + N_y * N_y, 0.0, 0.96)))
    norm = np.sqrt(N_x * N_x + N_y * N_y + N_z * N_z + 1e-6)
    Nx, Ny, Nz = N_x / norm, N_y / norm, N_z / norm

    # Unpack un-premultiplied RGB
    rgb = np.where(al[..., None] > 1e-4, out[..., :3] / np.maximum(al[..., None], 1e-4), 0.0)

    # 4. Wave-synced wet specular sheen rippling head-to-tail
    # Light from overhead shallow reef sun, slightly forward
    L_dir = np.array([0.10, -0.75, 0.65], dtype=np.float64)
    L_dir /= np.linalg.norm(L_dir)
    V_dir = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    H_vec = L_dir + V_dir
    H_vec /= np.linalg.norm(H_vec)

    ndoth = np.clip(Nx * H_vec[0] + Ny * H_vec[1] + Nz * H_vec[2], 0.0, 1.0)
    spec = ndoth ** 22
    # Confine specular sheen to fish body/scales (exclude thin fin margins)
    m_body = sstep(0.25, 0.85, al) * sstep(0.95, 0.65, np.abs(v_raw)) * sstep(1.15, 0.88, u_col)
    spec_col = np.array([0.95, 1.0, 1.05], dtype=np.float64)
    spec_sheen = 0.15 * spec * m_body

    # 5. Near-swing vs far-swing tail shading
    # When tail swings towards camera (+Z), brighten; away (-Z), darken
    band = 0.05 * L
    z_swing = np.sin(ph - P['k'] * u_col)
    w_tail = sstep(xc + 1.5 * band, xc - 0.5 * band, X)
    tail_swing_factor = 1.0 + 0.075 * z_swing * w_tail

    # 6. Overhead cyan-white dorsal rim light
    # Downwelling skylight catches upward-facing dorsal surfaces (Ny < 0)
    dorsal_up = np.clip(-Ny, 0.0, 1.0) ** 1.8
    m_dorsal = dorsal_up * sstep(0.05, 0.55, np.clip(-v_raw, 0.0, 1.0)) * sstep(0.2, 0.8, al)
    rim_col = np.array([0.14, 0.24, 0.28], dtype=np.float64)
    rim_light = 0.18 * m_dorsal

    # Combine
    rgb_lit = rgb * tail_swing_factor[..., None] + spec_sheen[..., None] * spec_col + rim_light[..., None] * rim_col
    rgb_lit = np.clip(rgb_lit, 0.0, 1.0)
    out[..., :3] = rgb_lit * al[..., None]
    return out

def bleed_edge_rgb(rgb, al, defringe_px=0.0, alpha_core=0.96):
    """Dilate clean interior opaque RGB outward into the contaminated matting rim,
    semi-transparent border, and zero-alpha exterior BEFORE warping & downscaling.

    Prevents dark/bright photo-keying fringe and black (0,0,0) exterior pixels from
    bleeding into anti-aliased silhouettes under cubic warping and Lanczos resampling.
    """
    opaque = al >= alpha_core
    if opaque.sum() < 100:
        opaque = al > 0.5
    if not opaque.any():
        return rgb.copy()
    dist_in = ndimage.distance_transform_edt(opaque)
    erode = max(0.0, float(defringe_px))
    core = dist_in > erode if erode > 0.0 else opaque
    if core.sum() < 100:
        core = opaque
    _, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    bled = rgb[iy, ix]
    if erode > 0.0:
        feather = max(1.0, 0.25 * erode)
        w = np.clip((dist_in - erode) / feather, 0.0, 1.0)
        return rgb * w[..., None] + bled * (1.0 - w[..., None])
    return np.where(core[..., None], rgb, bled)


def resize_rgba_clean(im, size):
    """Resize a straight-RGBA PIL Image without pulling black (0,0,0) into edges."""
    arr = np.asarray(im.convert('RGBA'), dtype=np.float32) / 255.0
    rgb = bleed_edge_rgb(arr[..., :3], arr[..., 3], defringe_px=0.0, alpha_core=0.75)
    rgb_d = np.dstack([
        np.asarray(Image.fromarray(rgb[..., c].astype(np.float32)).resize(size, Image.LANCZOS))
        for c in range(3)
    ])
    al_d = np.asarray(Image.fromarray(arr[..., 3].astype(np.float32)).resize(size, Image.LANCZOS))
    out = np.dstack([np.clip(rgb_d, 0.0, 1.0), np.clip(al_d, 0.0, 1.0)])
    return out


def warp_frame(img, info, t, P, pect, lighting_3d=False, straight_bled=False):
    xt, xn, xc, yc, L, H = info
    h, w = img.shape[:2]; ph = 2 * np.pi * t
    x = np.arange(w, dtype=np.float64)
    s = P['s_mid'] + P['s_amp'] * np.cos(ph)              # body+tail foreshortening as it turns
    band = 0.05 * L
    body_flex = P.get('body_flex', 0.0)
    if body_flex > 0.0:
        # Smooth rear-body + caudal foreshortening (starts behind head, peaks across peduncle/tail)
        x_start = xn - body_flex * L
        w_flex = sstep(x_start + 0.18 * L, xc - 0.08 * L, x)
        sc = 1.0 - (1.0 - s) * w_flex
        anchor = int(min(w - 1, x_start + 0.20 * L))
    else:
        sc = 1 - (1 - s) * sstep(xc + band, xc - band, x)
        anchor = int(min(w - 1, xc + 2 * band))
    src_x = x.copy(); inv = 1 / sc
    src_x[:anchor] = anchor - np.cumsum(inv[:anchor][::-1])[::-1]
    u = np.clip((xn - src_x) / L, 0, 1.3)
    env = P['head'] + P['amp'] * u ** P['pow']
    dy_col = L * env * np.sin(ph - P['k'] * u)
    Y, X = np.mgrid[0:h, 0:w].astype(np.float64)
    SX = np.broadcast_to(src_x, (h, w)).copy()
    dy = np.broadcast_to(dy_col, (h, w)).copy()
    dist = np.abs(Y - yc)
    wf = sstep(0.22 * H, 0.48 * H, dist) * sstep(xn - 0.08 * L, xn - 0.3 * L, SX) * sstep(xc - 0.02 * L, xc + 0.1 * L, SX)
    dy += wf * L * P['flutter'] * np.sin(2 * ph + 2 * np.pi * SX / (0.35 * L)) * np.sign(Y - yc)
    SY = Y - dy
    if pect is not None:   # rotate the pectoral region about its base by a small oscillating angle
        bx, by, R, deg = pect
        r = np.hypot(SX - bx, SY - by); wgt = sstep(R, 0.35 * R, r)
        ang = np.deg2rad(deg) * np.sin(2 * ph + 0.6) * wgt
        ca, sa = np.cos(-ang), np.sin(-ang)
        dx0, dy0 = SX - bx, SY - by
        SX, SY = bx + ca * dx0 - sa * dy0, by + sa * dx0 + ca * dy0
    if straight_bled:
        # Warp edge-bled straight RGB with mode='nearest' so silhouettes NEVER pull black (0,0,0),
        # and warp alpha cleanly with mode='constant', cval=0.0.
        rgb_w = np.stack([ndimage.map_coordinates(img[..., c], [SY, SX], order=3, mode='nearest') for c in range(3)], -1)
        al_w = ndimage.map_coordinates(img[..., 3], [SY, SX], order=3, mode='constant', cval=0.0)
        out = np.dstack([np.clip(rgb_w, 0.0, 1.0), np.clip(al_w, 0.0, 1.0)])
    else:
        out = np.stack([ndimage.map_coordinates(img[..., c], [SY, SX], order=3, mode='constant', cval=0.0) for c in range(4)], -1)
        out[..., 3] = np.clip(out[..., 3], 0, 1)
        out[..., :3] = np.clip(out[..., :3], 0, out[..., 3:4])
    lo = P['s_mid'] - P['s_amp']
    tail_sh = 1 - P['tail_shade'] * (1 - (s - lo) / (2 * P['s_amp'])) * sstep(xc + band, xc - band, X)
    body_shade = P.get('body_shade', 0.0)
    if body_shade > 0.0:
        # Subtle 2.5D travelling body-flank shading wave synced to the spine slope
        u_grid = np.clip((xn - SX) / L, 0.0, 1.25)
        v_grid = np.clip((Y - yc) / (0.5 * H), -1.0, 1.0)
        flank = np.cos(ph - P['k'] * u_grid) * sstep(0.32, 0.65, u_grid) * (1.0 - 0.30 * np.abs(v_grid))
        shade = tail_sh * (1.0 + body_shade * flank)
    else:
        shade = tail_sh
    out[..., :3] = np.clip(out[..., :3] * shade[..., None], 0.0, 1.0 if straight_bled else out[..., 3:4])
    if lighting_3d:
        if straight_bled:
            pm = out.copy()
            pm[..., :3] *= pm[..., 3:4]
            pm = apply_lighting_3d(pm, info, t, P, X, Y)
            al_m = pm[..., 3:4]
            out[..., :3] = np.where(al_m > 1e-4, pm[..., :3] / np.maximum(al_m, 1e-4), out[..., :3])
            out[..., 3] = pm[..., 3]
        else:
            out = apply_lighting_3d(out, info, t, P, X, Y)
    return out.astype(np.float32)

def to_lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def to_srgb(c): return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)

def grade(rgb, a, g=1.0):
    """Mild reef grade: -8 % saturation, shadows/lower body pick up a blue-green cast, tiny top light."""
    lin = to_lin(rgb)
    lum = (lin @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
    lin = lin + g * 0.08 * (lum - lin)
    shadow = np.clip(1 - lum / 0.25, 0, 1)                 # darker tones
    lin = lin * (1 + g * (np.array([0.95, 1.0, 1.03]) - 1)) + g * shadow * np.array([0.0, 0.006, 0.012])
    return np.clip(to_srgb(np.clip(lin, 0, 1)), 0, 1)

def straight_down(arr, size):
    """Downscale edge-bled straight RGBA cleanly: Lanczos RGB and alpha separately."""
    chans = [Image.fromarray(arr[..., c].astype(np.float32)).resize(size, Image.LANCZOS) for c in range(4)]
    out = np.dstack([np.asarray(c) for c in chans])
    out[..., :3] = np.clip(out[..., :3], 0, 1)
    out[..., 3] = np.clip(out[..., 3], 0, 1)
    return out


def premul_down(arr, size):
    chans = [Image.fromarray(arr[..., c].astype(np.float32)).resize(size, Image.LANCZOS) for c in range(4)]
    out = np.dstack([np.asarray(c) for c in chans])
    out[..., 3] = np.clip(out[..., 3], 0, 1); out[..., :3] = np.clip(out[..., :3], 0, out[..., 3:4])
    return out

def fill_specks(fr8):
    """Fill enclosed transparent specks in a baked cell (sheet-space dust).

    The warp/downscale can close fin gaps into enclosed holes that the
    sheet_holes_probe reports as membrane dust. Close 1 px gaps first, then fill
    with the local premultiplied colour.
    """
    m = fr8[..., 3] > 8
    m2 = ndimage.binary_closing(m, structure=np.ones((2, 2), bool))
    hh = ndimage.binary_fill_holes(m2) & ~m
    if hh.any():
        pre = fr8[..., :3].astype(np.float32) / 255 * (fr8[..., 3:4].astype(np.float32) / 255)
        bp = ndimage.gaussian_filter(pre, (1, 1, 0))
        ba = ndimage.gaussian_filter(fr8[..., 3].astype(np.float32) / 255, 1)
        fill = bp / (ba[..., None] + 1e-6)
        fr8[hh, :3] = np.clip(fill[hh] * 255 + 0.5, 0, 255).astype(np.uint8)
        fr8[hh, 3] = 255
    return fr8

def build_turn2(name, a_, pose):
    """turn2 fleet format (5 cells, yaw 0/22.5/45/67.5/90) from the flat card.

    Same cosine foreshortening + recede-shade law as build_turn, but emitting
    the 5-cell contract so a direct-2D species can replace its 3D film turn2
    art without an art-class seam against the photo swim sheet. pose 0 is the
    EXACT swim card (no margin squeeze): the runtime swaps swim->turn at yaw 0
    and the gait snap is already covered by the gait NOTE law. Records a
    turn2_report.json row (pivot = pose-0 content centroid; scale/fit_cap are
    honest no-ops: the card is native) so the fleet gate (turn2_check.py)
    runs UNMODIFIED over photo art too.
    """
    pose, (tw, fh) = pose
    ys, xs = np.where(np.asarray(pose)[..., 3] > 64)
    pivot = [float(xs.mean()), float(ys.mean())]
    cells, poses = [], []
    for k, ang in enumerate([0, 22.5, 45, 67.5, 90]):
        kk = max(0.22, float(np.cos(np.radians(ang)))) if ang else 1.0
        w = tw if ang == 0 else max(1, int(round(tw * kk * 0.94)))
        cell = np.zeros((fh, tw, 4))
        arr = resize_rgba_clean(pose, (w, fh)) if w != tw else (np.asarray(pose.convert('RGBA')).astype(np.float64) / 255)
        arr[..., :3] *= 1.0 - 0.07 * np.sin(np.radians(ang))   # recede shade
        arr[arr[..., 3] < (6.0 / 255.0)] = 0.0
        # Smoothly blend paste x from pose-0 position (ang=0) to exact cell centre
        # by ang=45 deg so the direct-2D midpoint mirror swap (c2/c3) never jumps sideways.
        arr_a = arr[..., 3] > (64.0 / 255.0)
        xs_k = np.where(arr_a)[1]
        if len(xs_k):
            cx_k = (float(xs_k.min()) + float(xs_k.max())) / 2.0
            x0_ctr = (tw - 1) / 2.0 - cx_k
            x0_piv = pivot[0] - (pivot[0] / tw) * w
            t_ctr = min(1.0, ang / 45.0) if ang > 0 else 0.0
            x0 = int(round(x0_piv * (1.0 - t_ctr) + x0_ctr * t_ctr))
            x0 = max(1 - int(xs_k.min()), min((tw - 2) - int(xs_k.max()), x0))
            x0 = max(0, min(tw - w, x0))
        else:
            x0 = int(round(pivot[0] - (pivot[0] / tw) * w))
        cell[:, x0:x0 + w] = arr
        fr8 = (cell * 255 + 0.5).clip(0, 255).astype(np.uint8)
        if getattr(a_, 'fill_holes', False):
            fr8 = fill_specks(fr8)
        im = Image.fromarray(fr8, 'RGBA')
        sys.path.insert(0, os.path.join(HERE, '..', 'webgl', 'pilot'))
        from sheet_repair import close_sheet_holes
        im, log = close_sheet_holes(im, thr=64)  # G3's LOW=64 law
        cells.append(im)
        bb = np.where(np.asarray(im)[..., 3] > 64)
        poses.append({'yaw': ang,
                      'content_wh': [int(bb[1].max() - bb[1].min() + 1),
                                     int(bb[0].max() - bb[0].min() + 1)],
                      'content_bbox_in_cell': [int(bb[1].min()), int(bb[0].min()),
                                               int(bb[1].max()), int(bb[0].max())],
                      'paste_px': [x0, 0]})
    sheet = Image.new('RGBA', (tw * 5, fh), (0, 0, 0, 0)); left = sheet.copy()
    for i, fr in enumerate(cells):
        sheet.paste(fr, (i * tw, 0)); left.paste(fr.transpose(Image.FLIP_LEFT_RIGHT), (i * tw, 0))
    os.makedirs(a_.out, exist_ok=True)
    for suf, imx in (('r', sheet), ('l', left)):
        imx.save(os.path.join(a_.out, f'turn2_{name}_{suf}.png'), optimize=True)
    # ledger hygiene: the row lands in the OUT dir while the art is a mere
    # candidate; promoting the art merges it into pilot/turn2_report.json (a
    # premature merge would make the fleet gate judge the SHIPPED 3D cells
    # against photo-art bboxes).
    rep_p = os.path.join(a_.out, 'turn2_report.json')
    rep = json.load(open(rep_p)) if os.path.exists(rep_p) else {'cells': 5, 'species': {}}
    rep.setdefault('species', {})
    rep['species'][name] = {'cell': [tw, fh], 'poses': poses, 'mirror_exact': True,
                            'pivot_in_cell': [float(pivot[0]), float(pivot[1])],
                            'scale': 1.0, 'fit_cap': 1.0,
                            'source': 'direct-2D flat card (photo route)'}
    json.dump(rep, open(rep_p, 'w'), indent=1)
    ws = [p['content_wh'][0] for p in poses]
    print(f'turn2_{name:15s} cell {tw}x{fh} x5  widths {ws}')


def fin_fill_card(rgb, al):
    """FA09-T3e — localized caudal-fin REPINT of the flat card (per-species; only
    species whose SPECIES entry carries fin_fill=True).

    Replaces rock-toned pixels inside the caudal 32% of the card with a
    luminance-modulated SAMPLED FIN ORANGE: keeps ray texture (per-pixel luma
    modulation), kills the brown clump. NOT a topological hole-fill (T3d proved
    the rock opens between ray tips -> not a hole). Alpha is untouched.
    Thresholds are stated in 8-bit units; card colour is 0..1 float.
    Safety: fewer than 30 ray pixels -> return unchanged (wrong card, no-op).
    Returns (rgb, al).
    """
    A = al > 0.1
    if not A.any():
        return rgb, al
    ys, xs = np.where(A)
    x0, x1 = int(xs.min()), int(xs.max())
    cols = np.arange(A.shape[1])
    CAUDAL = A & (cols >= x0)[None, :] & (cols <= x0 + 0.32 * (x1 - x0))[None, :]
    c = rgb * 255.0                                   # thresholds are 8-bit units
    R, B = c[..., 0], c[..., 2]
    ray = CAUDAL & (R >= 170) & ((R - B) >= 45)       # bright orange fin rays
    if int(ray.sum()) < 30:
        return rgb, al
    fin_orange = np.median(c[ray], axis=0)            # sampled fin colour
    luma = c @ np.array([0.2126, 0.7152, 0.0722])
    med_ray_luma = np.median(luma[ray])
    rock = CAUDAL & (np.linalg.norm(c - np.array([137.0, 72.6, 73.9]), axis=-1) < 60) & ~ray
    if not rock.any():
        return rgb, al
    # FA09-T3e tweak 1: floor raised 0.55 -> 1.0 after measuring that the dark
    # floor left 1123/1362 sheet rock px inside the r60 classifier (tail shade +
    # reef grade pull dark orange back to brown). Floor 1.0 keeps every repainted
    # px at >= the ray-median luma (still modulated 1.0..1.35), so the zone reads
    # orange, not brown: >150 R post-pipeline.
    mod = np.clip(luma[rock] / med_ray_luma, 1.0, 1.35)
    out = rgb.copy()
    out[rock] = np.clip(fin_orange[None, :] * mod[:, None], 0.0, 255.0) / 255.0
    return out, al


def apply_caudal_sharpen(im, name):
    """FA09b: pre-sharpen the caudal-fan region of a cutout before baking.

    Finds the polygon JSON in tools/fish-photo/src/, uses polygon index 1
    (caudal fan, src-JPG pixel space), maps to cutout coords via x-181, y-144,
    builds an alpha mask, sharpens the RGB channels where the mask is solid,
    and returns a float64 0..1 RGBA array identical to input elsewhere.
    """
    src_dir = os.path.join(HERE, 'src')
    files = glob.glob(os.path.join(src_dir, name + '_*.polys.json'))
    if not files:
        return im
    polys = json.load(open(files[0]))
    poly = polys[1]  # polygon index 1 = caudal fan
    OX, OY = 181, 144

    # Build L-mask at cutout size
    cw, ch = im.shape[1], im.shape[0]
    mask_img = Image.new('L', (cw, ch), 0)
    dd = ImageDraw.Draw(mask_img)
    mapped = [(p[0] - OX, p[1] - OY) for p in poly]
    dd.polygon(mapped, fill=255)
    mask_arr = np.asarray(mask_img, dtype=np.uint8)

    # Sharpen RGB channels
    sharpened_rgb = im[..., :3].copy()
    rgb_pil = Image.fromarray((im[..., :3] * 255).astype(np.uint8), 'RGB')
    sharpened = rgb_pil.filter(ImageFilter.UnsharpMask(radius=2, percent=120, threshold=2))
    sharpened_rgb = np.asarray(sharpened, dtype=np.float64) / 255

    # FA09b strike 2: density deficit is alpha-driven (translucent pale membrane),
    # so lift alpha inside the fan mask and push stripe contrast harder.
    m = mask_arr > 0
    out = im.copy()
    out[m, :3] = sharpened_rgb[m]
    out[..., 3] = np.where(mask_arr > 0, np.minimum(1.0, im[..., 3] * 1.18), im[..., 3])
    return out


def build(name, a_):
    P = SPECIES[name]; tw, fh = FRAME[name]
    im = np.asarray(Image.open(os.path.join(a_.cut, name + '.png')).convert('RGBA')).astype(np.float64) / 255
    if getattr(a_, 'caudal_sharpen', False):
        im = apply_caudal_sharpen(im, name)
    al = im[..., 3]; rgb = im[..., :3]
    if getattr(a_, 'fill_holes', False):
        # direct-2D candidate: keying leaves enclosed alpha holes (dust after
        # downscale). Fill them with the local premultiplied colour and make
        # them opaque; the fin gaps that reach the outside are untouched.
        m = al > 0.1
        holes = ndimage.binary_fill_holes(m) & ~m
        if holes.any():
            pre = rgb * al[..., None]
            bp = ndimage.gaussian_filter(pre, (2, 2, 0)); ba = ndimage.gaussian_filter(al, 2)
            fill = bp / (ba[..., None] + 1e-6)
            rgb[holes] = fill[holes]; al[holes] = 1.0
    if P.get('fin_fill'):
        # FA09-T3e localized caudal-fin repint (scoped per-species; see fin_fill_card)
        rgb, al = fin_fill_card(rgb, al)
    xt, xn, xc, yc, L, H = analyse(al, P.get('ped'))
    ys = np.nonzero(al.max(1) > 0.02)[0]; y0, y1 = ys.min(), ys.max()
    # Exact per-column vertical travel envelope so larger organic wave amplitude
    # never clips top/bottom cell borders AND never unnecessarily shrinks tall bodies.
    col_mask = al > 0.02
    x_idx = np.nonzero(col_mask.any(0))[0]
    u_cols = np.clip((xn - x_idx) / L, 0.0, 1.3)
    col_amp = L * (P['head'] + P['amp'] * (u_cols ** P['pow']) + P['flutter'])
    col_y0 = np.argmax(col_mask[:, x_idx], axis=0).astype(np.float64)
    col_y1 = (al.shape[0] - 1 - np.argmax(col_mask[::-1, x_idx], axis=0)).astype(np.float64)
    env_y0 = float(np.min(col_y0 - col_amp))
    env_y1 = float(np.max(col_y1 + col_amp))
    # fit: length into width (4 px margin), full animated vertical envelope into fh (3 px margin)
    scale = min((tw - 4) / (xn - xt), (fh - 3) / max(1.0, env_y1 - env_y0))
    spp = 1.0 / scale
    # Bleed clean interior RGB outward across contaminated matting rim + semi-transparent
    # border + zero-alpha exterior BEFORE warping and downscaling.
    rgb_bled = bleed_edge_rgb(rgb, al, defringe_px=P.get('defringe', 0.30) * spp, alpha_core=0.96)
    W, Hc = int(round(tw / scale)), int(round(fh / scale))
    can = np.zeros((Hc, W, 4), dtype=np.float32)
    ox = int(round((tw - 2) / scale - xn)); oy = int(round(Hc / 2 - (env_y0 + env_y1) / 2))
    sy0, sx0 = max(0, -oy), max(0, -ox); sy1, sx1 = min(im.shape[0], Hc - oy), min(im.shape[1], W - ox)
    can[oy + sy0:oy + sy1, ox + sx0:ox + sx1, :3] = rgb_bled[sy0:sy1, sx0:sx1]
    can[oy + sy0:oy + sy1, ox + sx0:ox + sx1, 3] = al[sy0:sy1, sx0:sx1]
    # Extend bled RGB into any canvas margin outside the pasted cutout box
    valid = np.zeros((Hc, W), dtype=bool)
    valid[oy + sy0:oy + sy1, ox + sx0:ox + sx1] = True
    if not valid.all():
        _, (iy, ix) = ndimage.distance_transform_edt(~valid, return_indices=True)
        can[..., :3] = can[iy, ix, :3]
    info = (xt + ox, xn + ox, xc + ox, yc + oy, L, H)
    pect = None if P['pect'] is None else (P['pect'][0] + ox, P['pect'][1] + oy, P['pect'][2], P['pect'][3])
    frames = []
    for i in range(a_.frames):
        wf = warp_frame(can, info, i / a_.frames, P, pect,
                        lighting_3d=getattr(a_, 'lighting_3d', False), straight_bled=True)
        d = straight_down(wf, (tw, fh))
        al_ = d[..., 3:4]; st = d[..., :3]
        g_val = P.get('grade', a_.grade) if a_.grade == 1.0 else a_.grade
        st = grade(np.clip(st, 0, 1), al_[..., 0], g_val)
        c_exp = P.get('contrast', 1.0)
        if c_exp != 1.0:
            st = np.clip((np.clip(st, 0.0, 1.0) ** c_exp) / (0.24 ** (c_exp - 1.0)), 0.0, 1.0)
        fr8 = (np.dstack([st, al_]) * 255 + 0.5).clip(0, 255).astype(np.uint8)
        fr8[fr8[..., 3] < 6] = 0                                  # drop near-invisible matte noise & exterior RGB
        fr8[0, :] = 0; fr8[-1, :] = 0; fr8[:, 0] = 0; fr8[:, -1] = 0  # clean 1 px frame border
        # drop tiny alpha islands (matte dust) so the sheet-space holes gate
        # reads the animal, not keying noise (zero both RGB and alpha)
        lab, nl = ndimage.label(fr8[..., 3] > 0)
        for k in range(1, nl + 1):
            mk = lab == k
            if mk.sum() < 4:
                fr8[mk] = 0
        if getattr(a_, 'fill_holes', False):
            fr8 = fill_specks(fr8)
        frames.append(Image.fromarray(fr8, 'RGBA'))
    n = a_.frames
    sheet = Image.new('RGBA', (tw * n, fh), (0, 0, 0, 0)); left = sheet.copy()
    for i, fr in enumerate(frames):
        sheet.paste(fr, (i * tw, 0)); left.paste(fr.transpose(Image.FLIP_LEFT_RIGHT), (i * tw, 0))
    os.makedirs(a_.out, exist_ok=True)
    for suf, imx in (('r', sheet), ('l', left)):
        imx.save(os.path.join(a_.out, f'{name}_{suf}.png'), optimize=True)
    kb = os.path.getsize(os.path.join(a_.out, f'{name}_r.png')) / 1024
    print(f'{name:20s} frame {tw}x{fh} x{n}  fish {int((xn - xt) * scale)}x{int((y1 - y0) * scale)} px  '
          f'ped {(xn - xc) / L:.2f}  png {kb:.0f} KB/dir  decoded both dirs {tw * n * fh * 8 / 1024:.0f} KiB')
    return frames[0], (tw, fh)

TURN_ANGLES = (28, 58, 85)

def build_turn(name, a_, pose):
    """v1 turn sheet (3 cells, 28/58/85 deg) from the built swim pose.

    A flat card cannot rotate in 3D, so the yaw is cosine foreshortening of the
    swim cell with a mild recede shade. Widths are clamped at 0.22 (the shipped
    v1 sheets' head-on width) so the 85 deg cell stays a readable sliver.
    """
    pose, (tw, fh) = pose
    cells = []
    for ang in TURN_ANGLES:
        k = max(0.22, float(np.cos(np.radians(ang))))
        w = max(1, int(round(tw * k * 0.94)))     # 0.94 = the shipped sheets' content margin
        cell = np.zeros((fh, tw, 4))
        arr = resize_rgba_clean(pose, (w, fh))
        arr[..., :3] *= 1.0 - 0.07 * np.sin(np.radians(ang))   # recede shade
        arr[arr[..., 3] < (6.0 / 255.0)] = 0.0
        x0 = (tw - w) // 2
        cell[:, x0:x0 + w] = arr
        fr8 = (cell * 255 + 0.5).clip(0, 255).astype(np.uint8)
        if getattr(a_, 'fill_holes', False):
            fr8 = fill_specks(fr8)
        cells.append(Image.fromarray(fr8, 'RGBA'))
    sheet = Image.new('RGBA', (tw * len(cells), fh), (0, 0, 0, 0)); left = sheet.copy()
    for i, fr in enumerate(cells):
        sheet.paste(fr, (i * tw, 0)); left.paste(fr.transpose(Image.FLIP_LEFT_RIGHT), (i * tw, 0))
    os.makedirs(a_.out, exist_ok=True)
    for suf, imx in (('r', sheet), ('l', left)):
        imx.save(os.path.join(a_.out, f'turn_{name}_{suf}.png'), optimize=True)
    print(f'turn_{name:15s} cell {tw}x{fh} x{len(cells)}  widths {[c.getchannel("A").getbbox() and c.getchannel("A").getbbox()[2]-c.getchannel("A").getbbox()[0] for c in cells]}')


def check_cruise_turn_parity(name, sheet_dir, expected_cell=None,
                             max_height_delta=1, min_turn_iou=0.95,
                             min_turn2_iou=0.98, require_turn=False,
                             require_turn2=False):
    """FISH-ART-09 drift guard: assert cruise<->turn/turn2 cell and geometry
    parity for a 2D-photo species (read-only on sheet_dir).

    Catches two real failure modes exposed by FA-V32 (2026-12-01):
      1. Cell-dimension mismatch between cruise and turn/turn2 sheets.
      2. Stale turn/turn2 geometry when cruise art is re-baked from a new
         cutout/source without re-running --turn / --turn2 (same cell box,
         different silhouette height or shape).

    Returns (ok: bool, metrics: dict, errors: list[str]).
    """
    errors = []
    metrics = {'species': name}
    if expected_cell is not None:
        cw, ch = int(expected_cell[0]), int(expected_cell[1])
    elif name in FRAME:
        cw, ch = FRAME[name]
    else:
        return False, metrics, [f'{name}: unknown cell size (not in FRAME)']

    cr_path = os.path.join(sheet_dir, f'{name}_r.png')
    cl_path = os.path.join(sheet_dir, f'{name}_l.png')
    if not os.path.isfile(cr_path) or not os.path.isfile(cl_path):
        return False, metrics, [f'{name}: missing cruise sheet(s) in {sheet_dir}']

    cr = np.asarray(Image.open(cr_path).convert('RGBA'))
    cl = np.asarray(Image.open(cl_path).convert('RGBA'))
    if cr.shape != cl.shape:
        errors.append(f'{name}: cruise _r shape {cr.shape} != _l shape {cl.shape}')
    if cr.shape[0] != ch or cr.shape[1] < cw or cr.shape[1] % cw != 0:
        errors.append(f'{name}: cruise shape {cr.shape[:2]} incompatible with cell {cw}x{ch}')
        return False, metrics, errors

    c0 = cr[:, :cw]
    cm = c0[..., 3] > 64
    if not cm.any():
        errors.append(f'{name}: cruise frame 0 has no opaque pixels (alpha>64)')
        return False, metrics, errors
    cy, cx = np.where(cm)
    cy0, cy1 = int(cy.min()), int(cy.max())
    ch_px = cy1 - cy0 + 1
    metrics['cell'] = (cw, ch)
    metrics['cruise_y'] = (cy0, cy1)
    metrics['cruise_h'] = ch_px

    def _check_lr(arr_r, arr_l, ncells, tag):
        if arr_r.shape != arr_l.shape:
            errors.append(f'{name} {tag}: _r shape {arr_r.shape} != _l shape {arr_l.shape}')
            return False
        for i in range(ncells):
            if not np.array_equal(arr_l[:, i * cw:(i + 1) * cw],
                                  arr_r[:, i * cw:(i + 1) * cw][:, ::-1]):
                errors.append(f'{name} {tag}: cell {i} L/R mirror mismatch')
                return False
        return True

    # v1 3-cell turn sheet parity
    tr_path = os.path.join(sheet_dir, f'turn_{name}_r.png')
    tl_path = os.path.join(sheet_dir, f'turn_{name}_l.png')
    if os.path.isfile(tr_path) or os.path.isfile(tl_path) or require_turn:
        if not (os.path.isfile(tr_path) and os.path.isfile(tl_path)):
            errors.append(f'{name} turn: missing pair ({tr_path} / {tl_path})')
        else:
            tr = np.asarray(Image.open(tr_path).convert('RGBA'))
            tl = np.asarray(Image.open(tl_path).convert('RGBA'))
            nc = len(TURN_ANGLES)
            exp_shape = (ch, cw * nc, 4)
            if tr.shape != exp_shape or tl.shape != exp_shape:
                errors.append(
                    f'{name} turn: cell dimension mismatch got _r={tr.shape[:2]} '
                    f'_l={tl.shape[:2]} expected {exp_shape[:2]} (cell {cw}x{ch} x{nc})'
                )
            else:
                _check_lr(tr, tl, nc, 'turn')
                tr0 = tr[:, :cw]
                tm = tr0[..., 3] > 64
                if not tm.any():
                    errors.append(f'{name} turn: cell 0 has no opaque pixels')
                else:
                    ty, _ = np.where(tm)
                    ty0, ty1 = int(ty.min()), int(ty.max())
                    th_px = ty1 - ty0 + 1
                    dh = abs(th_px - ch_px)
                    dy0, dy1 = abs(ty0 - cy0), abs(ty1 - cy1)
                    k = max(0.22, float(np.cos(np.radians(TURN_ANGLES[0]))))
                    w = max(1, int(round(cw * k * 0.94)))
                    pred = np.zeros((ch, cw, 4), dtype=np.uint8)
                    x0 = (cw - w) // 2
                    pred[:, x0:x0 + w] = np.asarray(
                        Image.fromarray(c0, 'RGBA').resize((w, ch), Image.LANCZOS))
                    pm = pred[..., 3] > 64
                    union = int((tm | pm).sum())
                    tiou = float((tm & pm).sum()) / float(union) if union else 0.0
                    metrics['turn_y'] = (ty0, ty1)
                    metrics['turn_h'] = th_px
                    metrics['turn_h_delta'] = dh
                    metrics['turn_iou'] = round(tiou, 4)
                    if dh > max_height_delta or dy0 > max_height_delta or dy1 > max_height_delta:
                        errors.append(
                            f'{name} turn: stale geometry vertical drift '
                            f'cruise_y=({cy0},{cy1}) h={ch_px} vs turn_y=({ty0},{ty1}) h={th_px}'
                        )
                    if tiou < min_turn_iou:
                        errors.append(
                            f'{name} turn: stale geometry cell0 IoU {tiou:.4f} < {min_turn_iou:.2f}'
                        )

    # v2 5-cell turn2 sheet parity
    t2r_path = os.path.join(sheet_dir, f'turn2_{name}_r.png')
    t2l_path = os.path.join(sheet_dir, f'turn2_{name}_l.png')
    if os.path.isfile(t2r_path) or os.path.isfile(t2l_path) or require_turn2:
        if not (os.path.isfile(t2r_path) and os.path.isfile(t2l_path)):
            errors.append(f'{name} turn2: missing pair ({t2r_path} / {t2l_path})')
        else:
            t2r = np.asarray(Image.open(t2r_path).convert('RGBA'))
            t2l = np.asarray(Image.open(t2l_path).convert('RGBA'))
            exp_shape = (ch, cw * 5, 4)
            if t2r.shape != exp_shape or t2l.shape != exp_shape:
                errors.append(
                    f'{name} turn2: cell dimension mismatch got _r={t2r.shape[:2]} '
                    f'_l={t2l.shape[:2]} expected {exp_shape[:2]} (cell {cw}x{ch} x5)'
                )
            else:
                _check_lr(t2r, t2l, 5, 'turn2')
                t2r0 = t2r[:, :cw]
                t2m = t2r0[..., 3] > 64
                if not t2m.any():
                    errors.append(f'{name} turn2: cell 0 has no opaque pixels')
                else:
                    t2y, _ = np.where(t2m)
                    t2y0, t2y1 = int(t2y.min()), int(t2y.max())
                    t2h_px = t2y1 - t2y0 + 1
                    dh2 = abs(t2h_px - ch_px)
                    dy0_2, dy1_2 = abs(t2y0 - cy0), abs(t2y1 - cy1)
                    union2 = int((t2m | cm).sum())
                    t2iou = float((t2m & cm).sum()) / float(union2) if union2 else 0.0
                    metrics['turn2_y'] = (t2y0, t2y1)
                    metrics['turn2_h'] = t2h_px
                    metrics['turn2_h_delta'] = dh2
                    metrics['turn2_iou'] = round(t2iou, 4)
                    if dh2 > max_height_delta or dy0_2 > max_height_delta or dy1_2 > max_height_delta:
                        errors.append(
                            f'{name} turn2: stale geometry vertical drift '
                            f'cruise_y=({cy0},{cy1}) h={ch_px} vs turn2_y=({t2y0},{t2y1}) h={t2h_px}'
                        )
                    if t2iou < min_turn2_iou:
                        errors.append(
                            f'{name} turn2: stale geometry cell0 IoU {t2iou:.4f} < {min_turn2_iou:.2f}'
                        )

    return len(errors) == 0, metrics, errors


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('species', nargs='*')
    ap.add_argument('--frames', type=int, default=6); ap.add_argument('--cut', default=os.path.join(HERE, 'cut'))
    ap.add_argument('--out', default=os.path.join(HERE, 'out')); ap.add_argument('--grade', type=float, default=1.0)
    ap.add_argument('--caudal-sharpen', action='store_true', help='pre-sharpen caudal-fan polygons (FA09b)')
    ap.add_argument('--fill-holes', action='store_true', help='fill enclosed keying holes in the cutout (direct-2D candidates)')
    ap.add_argument('--turn', action='store_true', help='also bake the 3-cell v1 turn sheet (28/58/85 deg)')
    ap.add_argument('--turn2', action='store_true', help='also bake the 5-cell turn2 fleet sheet (yaw 0..90)')
    ap.add_argument('--lighting-3d', action='store_true', default=False,
                    help='opt-in 2D-to-3D lighting shader (analytic normal, wave-synced sheen, tail swing shading, dorsal rim light)')
    ap.add_argument('--no-provenance', action='store_true', default=False,
                    help='skip writing to bake_provenance.json (e.g. for candidate runs)')
    ap.add_argument('--allow-turn-drift', action='store_true', default=False,
                    help='allow stale turn/turn2 sheets in --out when re-baking cruise art without --turn/--turn2')
    a_ = ap.parse_args()
    for nm in (a_.species or list(SPECIES)):
        pose = build(nm, a_)
        if a_.turn:
            build_turn(nm, a_, pose)
        if a_.turn2:
            build_turn2(nm, a_, pose)
        if not a_.allow_turn_drift:
            ok, _, errs = check_cruise_turn_parity(nm, a_.out)
            if not ok:
                print('DRIFT FAIL (re-run with --turn / --turn2 or --allow-turn-drift):', file=sys.stderr)
                for e in errs:
                    print('  ' + e, file=sys.stderr)
                sys.exit(1)
        emit_provenance(nm, a_)
