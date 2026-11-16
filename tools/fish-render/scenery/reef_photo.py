"""reef_photo.py - photographic reef-hero sprites from licensed 3D scans
(PROMOTED v0.25.17 brain coral / v0.25.18 pavona plate, 2026-11-14).

Crops of isolated offline renders of photogrammetry scans (canonical PNGs in
sources/, with GLB hash / license / render metadata in the sidecar .meta.json)
graded and composited into rendered reef LAYERS - the layer art is fully
reproducible from committed bytes, no live WebGL needed.

Compositing mirrors plants_photo.bake exactly: grade + premultiplied-linear
Lanczos downsample (linear light), layer-fog model at the contact row,
straight-alpha source-over in linear, optional contact shadow (default off:
the sand layer already carries the promoted F3 contact pool; adding a second
one would double-darken).

ON BY DEFAULT since v0.25.17.  REEF_HERO=0|false|off selects the legacy
v0.25.16 painted-dome path (proven byte-exact; orchestrator floor control).

PLATE HERO (v0.25.18, 2026-11-14): the pavona plate replaced the procedural
E.montipora@28 pancake in cluster B - also ON by default; REEF_PLATE=0|false|off
selects the v0.25.17 path (proven byte-exact; orchestrator floor control).

FLOOR LAW (promotion caveat, honest wording): the full-scene builder derives
the sand floor (build_floor/F3) from layer OCCUPANCY, so a full REEF_HERO build
re-derives sand_floor from the hero footprints - such a build must NOT be
claimed byte-identical to the pinned sand_floor.  The shipped v0.25.18 art is
the reviewed pavona hero mid_reef (sha in plate_reef_evidence_v0.25.18.json)
promoted together with the PINNED v0.25.16 sand_floor bytes; any full rebuild
requires fresh floor review (floor_gate) before promotion.

Tone law (measured, floor_gate-era): the bake-rig render sits ~2.5x under the
scene's light level; the grade is a LINEAR multiplicative gain around luminance
with a saturation scale - monotonic per channel, so the scan's self-shadow
gradient survives. Numbers were solved against the old painted dome's art-law
(luma p5/p50/p95 70/118/163, sat p50 14) in hero-integ evidence; see
sources/brain_coral_hero.meta.json for provenance.
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage

from scenecore import srgb_to_lin, lin_to_srgb, water_rgb_lin
import plants_photo as PP

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = os.path.join(HERE, 'sources')
# '0'/'false'/'off' -> legacy path; unset/anything else -> hero production path.
HERO_ON = os.environ.get('REEF_HERO', '1').strip().lower() not in ('0', 'false', 'off')
# v0.25.18 production: pavona plate hero ON by default; REEF_PLATE=0|false|off
# -> v0.25.17 path (proven byte-exact).  Parse is explicit - bool('0') would be True.
PLATE_ON = os.environ.get('REEF_PLATE', '1').strip().lower() not in ('0', 'false', 'off')
# v0.25.27 (Task C): photo lobed-coral hero replacing the procedural cluster-A
# E.lobe_coral@185 - same lever law; REEF_LOBE=0|false|off restores v26 bytes.
LOBE_MODE = os.environ.get('REEF_LOBE', '1').strip().lower()
LOBE_ON = LOBE_MODE not in ('0', 'false', 'off')
# REEF_LOBE=none is a DIAGNOSTIC state: no lobe at all, used to measure the old
# element's full contribution (sprite + base + fog) for the containment law.
LOBE_NONE = LOBE_MODE == 'none'
LOBE_HERO = LOBE_ON and not LOBE_NONE

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)

# layer='mid_reef': bake happens in main() after PHOTO_BAKES (photo plants
# keep their v0.25.16 relationship: baked over the render, hero over them).
# cx/bottom are screen coords of the REPLACED object's measured base footprint
# (cols 540-653 @ row 176 asset -> x 577-690 @ y 711 screen).
HEROES = {
    'brain_coral_hero': dict(
        png='brain_coral_hero.png', layer='mid_reef',
        width=118,          # display width px (old dome base w 114 + rounded shoulder)
        draw_rows=62,       # sprite rows visible above the flat cut (0.60 of sprite height)
        cx=633.5, bottom=711,
        fog=0.32,           # the layer's fog constant
        shadow=0.0,         # no second contact shadow on the layer (F3 pool lives in sand)
        # cutline smoothing: F1 (floor_fix.f1_tail) repeats/continues the bottom
        # per-column colour into the tail band; over photo texture that reads as
        # solid vertical stripes. Blend the last `smooth_cut` sprite rows toward
        # the linear mean of the cutline (weights top-down per row): the contact
        # line becomes a smooth dark rim (what the old AO-darkened dome gave
        # naturally) while the relief above keeps its full captured detail.
        smooth_cut=3, smooth_w=(0.92, 0.7, 0.45),
        # bottom AO: the procedural dome's `base=12` dissolved/AO-darkened its lowest
        # ~12 px (scenecore add()); a raw scan cut ends in a bright hard photo edge
        # on the sand line. Same-depth multiplicative ramp in linear restores the
        # contact falloff without painting light onto a sheet (edge_ratio law).
        ao=dict(depth=10.0, k=0.70),
        grade=dict(gain=3.0, sat=1.5, tint=(1.0, 1.0, 1.0), clarity=0.5),
    ),
    # v0.25.18 PRODUCTION: photo pavona plate replacing the procedural
    # E.montipora@28 pancake (screen x700-849 y593-680, contact row 680).
    # Base cut at the widest plate row (silhouette 2..96% width); the ruffled
    # margin cut measured WORSE on the matched synthetic seam probe (1.72 vs
    # 1.26). grade law identical to brain hero. A ground contact-pool variant was
    # implemented and measured, then reverted: the replaced pancake's renderer shadow
    # leaves no measurable composite dip here (see calibration note at file bottom).
    'pavona_plate_hero': dict(
        png='pavona_plate_hero.png', layer='mid_reef',
        width=154,
        draw_rows=65,
        cx=774.5, bottom=680,
        fog=0.32,
        shadow=0.0,
        smooth_cut=3, smooth_w=(0.92, 0.7, 0.45),
        ao=dict(depth=10.0, k=0.70),
        grade=dict(gain=3.0, sat=1.5, tint=(1.0, 1.0, 1.0), clarity=0.5),
    ),
    # v0.25.27 (Task C, orchestrator-approved 2026-11-15): CaptainObvious Coral scan
    # replacing the procedural E.lobe_coral(170,95,3,22) at screen x185-355 (cluster A).
    # Containment law from the ruling: the hero stays INSIDE the old lobe footprint -
    # columns 209-321 (old span 185-357), base row 648 sits on the cluster-A rock the
    # old lobes rested on (rock owns those columns to the art bottom, so the pinned
    # sand F3 contact pools are untouched by construction), top lands at screen 538,
    # 3 px below the content-bbox top -> PNG/manifest geometry unchanged.
    # yaw 030 chosen by the tone law vs the shipped-object pixels (target mean 104.0
    # -> candidate 105.1); grade/AO/fog law identical to brain/plate heroes.
    'coral_lobe_hero': dict(
        png='coral_lobe_hero.png', layer='mid_reef',
        width=112,
        draw_rows=110,        # full sprite height; the rubble base IS the widest row
        cx=265.0, bottom=648,
        fog=0.32,
        shadow=0.0,
        smooth_cut=3, smooth_w=(0.92, 0.7, 0.45),
        ao=dict(depth=10.0, k=0.70),
        grade=dict(gain=3.0, sat=1.5, tint=(1.0, 1.0, 1.0), clarity=0.5),
    ),
}
HERO_ORDER = ['brain_coral_hero']
PLATE_ORDER = ['pavona_plate_hero']       # production since v0.25.18 (REEF_PLATE=0 = v17)
LOBE_ORDER = ['coral_lobe_hero']          # production since v0.25.27 (REEF_LOBE=0 = v26)

# Strict-containment variant (2026-11-15). The taller hero extends 67 display
# rows above the old element's measured top (asset row 70): rows 4-109,
# 5,471 px outside the old lobe's own contribution. REEF_LOBE_STRICT=1 scales
# the sprite to the old bbox (43 of 110 display rows; 44 px wide) purely for
# the A/B. The production default stays the taller hero.
if os.environ.get('REEF_LOBE_STRICT', '0').strip().lower() not in ('0', 'false', 'off'):
    _h = HEROES['coral_lobe_hero']
    _s = 43.0 / 110.0
    _h['width'] = max(1, int(round(_h['width'] * _s)))
    _h['draw_rows'] = max(1, int(round(_h['draw_rows'] * _s)))
    _h['ao'] = dict(depth=10.0 * _s, k=0.70)


def load_hero(name, ss=3):
    """Canonical source PNG -> premultiplied-linear RGBA float at ss x, graded,
    cut flat at `draw_rows` (display px). Returns (pm, (base_x, base_y) in that grid)."""
    cfg = HEROES[name]
    g = cfg['grade']
    im = Image.open(os.path.join(SOURCES, cfg['png'])).convert('RGBA')
    a = np.asarray(im).astype(np.float32) / 255
    rgb = srgb_to_lin(a[..., :3])
    lum = (rgb @ LUMA)[..., None]
    rgb = np.clip((lum + g['sat'] * (rgb - lum)) * g['gain'] * np.asarray(g['tint'], np.float32), 0, 1)
    al = a[..., 3]
    W = int(round(cfg['width'] * ss))
    H = max(1, int(round(rgb.shape[0] * W / rgb.shape[1])))
    pm = np.dstack([rgb * al[..., None], al])
    pm = np.dstack([np.asarray(Image.fromarray(pm[..., c]).resize((W, H), Image.LANCZOS))
                    for c in range(4)]).astype(np.float32)
    if g.get('clarity'):
        # linear mid-frequency gain on the CAPTURED relief (unsharp in straight-alpha
        # linear, alpha untouched): compensates the flat frontal bake-rig light with
        # the top-lit micro-shading a reef object carries in the scene.
        a4 = pm[..., 3]
        st = np.clip(pm[..., :3] / np.maximum(a4, 1e-4)[..., None], 0, 1)
        s = g.get('clarity_sigma', 1.1) * ss
        hp = st - ndimage.gaussian_filter(st, (s, s, 0))
        st = np.clip(st + g['clarity'] * hp, 0, 1)
        pm = np.dstack([st * a4[..., None], a4])
    pm = pm[:int(round(cfg['draw_rows'] * ss))]           # flat-bottom cut (the old dome cut too)
    return pm, (pm.shape[1] / 2.0, float(pm.shape[0]))


def bake_hero(arr, ox, oy, name, cx=None, bottom=None, fog=None, shadow=None, ss=3):
    """Composite a hero sprite into a rendered layer (uint8 RGBA at origin ox,oy)
    so its flat bottom row lands exactly on screen row `bottom`, centered on `cx`.
    Linear straight-alpha source-over + layer fog at the contact row (the scan is a
    solid object, not a thin plant: it fogs at its base). Returns (new_arr, (cx, bottom))."""
    cfg = HEROES[name]
    bx = cfg['cx'] if cx is None else cx
    by = cfg['bottom'] if bottom is None else bottom
    fog = cfg['fog'] if fog is None else fog
    shadow = cfg['shadow'] if shadow is None else shadow
    pm, (pbx, pby) = load_hero(name, ss)
    ao = cfg.get('ao')
    if ao:                                    # linear multiplicative bottom AO (see HEROES note)
        n = pm.shape[0]
        t = np.clip((n - 1 - np.arange(n, dtype=np.float32)) / (ao['depth'] * ss), 0, 1)
        f = ao['k'] + (1 - ao['k']) * np.where(t < 0.5, 2 * t * t, 1 - (-2 * t + 2) ** 2 / 2)
        pm = np.dstack([pm[..., :3] * f[:, None, None], pm[..., 3:4]])
    h_disp, w_disp = pm.shape[0] / ss, pm.shape[1] / ss
    # fog at the contact row - stronger than mid-body fog; the object sits on the bed
    wcol = water_rgb_lin(np.array([by], np.float32))[0]
    T = np.exp(-fog * np.array([1.6, 1.0, 0.75], np.float32))
    fr = np.dstack([pm[..., :3] * T + wcol * (1 - T) * pm[..., 3:4], pm[..., 3:4]])
    img = PP.to_u8(fr, ss)
    px = int(round(bx - pbx / ss))          # screen coord of sprite top-left col
    py = int(round(by + 1 - pby / ss))   # last drawn row == by
    h, w = img.shape[:2]
    out = arr.astype(np.float32) / 255
    rgbL = srgb_to_lin(out[..., :3])
    x0, y0 = px - ox, py - oy
    ys = slice(max(0, y0), min(out.shape[0], y0 + h))
    xs = slice(max(0, x0), min(out.shape[1], x0 + w))
    sub = img[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0].astype(np.float32) / 255
    sa = sub[..., 3]
    srgb = srgb_to_lin(sub[..., :3])
    if shadow > 0:                       # opt-in only; default 0 (see module docstring)
        Xl = np.arange(xs.start, xs.stop)[None, :]
        Yl = np.arange(ys.start, ys.stop)[:, None]
        rx = max(5.0, w * 0.3)
        A = arr[..., 3].astype(np.float32) / 255
        shd = shadow * np.exp(-(((Xl - (bx - ox)) / rx) ** 2 + ((Yl - (ys.stop - 2)) / 4.0) ** 2)) * A[ys, xs]
        rgbL[ys, xs] = rgbL[ys, xs] * (1 - shd[..., None])
    rgbL[ys, xs] = rgbL[ys, xs] * (1 - sa[..., None]) + srgb * sa[..., None]
    out[ys, xs, 3] = sa + out[ys, xs, 3] * (1 - sa)
    sm = int(cfg.get('smooth_cut', 0))
    if sm:
        cov = sub[..., 3] > 0.5
        bot = cov[-1]
        if bot.any():
            mean_col = rgbL[ys.stop - 1, xs][bot].mean(0)
            wts = cfg.get('smooth_w', (0.9,) * sm)
            for j in range(min(sm, cov.shape[0])):
                m = cov[cov.shape[0] - 1 - j]
                w = float(wts[j]) if j < len(wts) else 0.0
                r = ys.stop - 1 - j
                seg = rgbL[r, xs]
                rgbL[r, xs] = np.where(m[:, None], seg * (1 - w) + mean_col[None, :] * w, seg)
    res = np.dstack([lin_to_srgb(np.clip(rgbL, 0, 1)), out[..., 3]])
    return np.clip(res * 255 + 0.5, 0, 255).astype(np.uint8), (bx, by)

# NOTE (candidate calibration log): a ground contact-pool post-pass was implemented
# and measured here, then REMOVED: the renderer shadow of the replaced pancake
# leaves no measurable composite dip at this rock spot (v17 vs bare-candidate
# contact rows: +0.2/0.0 luma), so a pool would invent light physics. The
# plate-margin ruffle cut was also measured (seam 1.72) and reverted (v1 cut 1.26).
