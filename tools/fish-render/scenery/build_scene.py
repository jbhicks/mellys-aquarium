"""Build the reef scenery: static layers + animated sprites + manifest + previews.
Run:  /workspace/fish-render/.venv/bin/python scenery/build_scene.py [--fast]"""
import sys, os, json, math, time, io, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage
from PIL import Image
from scenecore import Layer, Elem, water_rgb_lin, smoothstep, fbm, value_noise, worley, warp, rng, mix, lin_to_srgb, srgb_to_lin
import elements as E
import plants as P
import rocks as K
import plants_photo as PP
import reef_photo as RP
import caustics as CA

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out'); PREV = os.path.join(HERE, '..', 'preview')
# Repo-relative (was hardcoded to a dead Linux container path, which made the
# preview step crash on every real machine - the layers still built, but the
# composed previews never rendered).
FISH = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'images', 'fish'))
W, H = 1280, 720
DENS_N = 0      # REEF-05 per-instance outline variant counter
NFR = 16
SWAY_FPS = 4.8      # 16 frames looped -> ~3.3 s surge period (v0.12: was 12 @ 3.6)

def G(fn, w, h, zf, lss, *a, **k):
    """Generate element at screen size w x h with texture zoom zf (>1 closer)."""
    ess = max(1, int(round(lss * zf)))
    f = lss / ess
    return fn(w * f, h * f, ess, *a, **k)

def Gu(fn, w, zf, lss, *a, **k):
    ess = max(1, int(round(lss * zf))); f = lss / ess
    return fn(w * f, ess, *a, **k)

# ------------------------------------------------------------------ layers
DENSITY_ON = os.environ.get('REEF_DENSITY', '1').strip().lower() not in ('0', 'false', 'off')

def build_bg():
    global DENS_N
    lay = Layer('bg_reef', 0, 420, W, 200, ss=3, fog=1.25, sky_occ=0.3)
    R = rng(500)
    zf = 2 / 3
    sd = lambda: int(R.integers(1e6))
    # far row (very hazy), then nearer row; each segment is a different reef form
    for row, (fog, ytop) in enumerate([(1.9, 470), (1.25, 512)]):
        x = -40
        prev_right = None          # right edge of the last segment in this row
        while x < W + 40:
            kind = R.choice(['mound', 'pinnacle', 'plates', 'thicket', 'fan', 'gap'], p=[.28, .2, .16, .2, .1, .06])
            yb = 620
            if kind == 'gap':
                x += R.uniform(30, 70); prev_right = None; continue
            # REEF-05 (2026-11-16): a 239x112 far-band rock sat alone at x=1118 with
            # an 18 px channel to its neighbour - a floating prop. Close accidental
            # channels (< 24 px) into an 8 px overlap; deliberate gaps are wider.
            if DENSITY_ON and prev_right is not None and 0 <= x - prev_right < 24:
                x = prev_right - 8
            n0 = len(lay.items)
            if kind == 'mound':
                w = R.uniform(150, 280); h = R.uniform(45, 80)
                # REEF-05 (2026-11-16): the mound's top coral floated 12 px above this
                # rock's dome (measured by the contact metric: near-miss at x=1118).
                # The rock sits 18 px higher so the dome reaches the coral's base -
                # its own base is still under the sand line (602 > 551), so nothing
                # floats. Scaling the CORAL's settle instead was measured and
                # rejected: it buys contact by eating sand-line cover (0.959 -> 0.945).
                # REEF_DENSITY=0 keeps the shipped placement.
                lay.add(G(K.reef_rock, w, yb - ytop + R.uniform(-10, 20), zf, 3, sd(), crust=0.3, turf=0.4),
                        x, ytop + R.uniform(-5, 25) + 40 - h * 0.3 - (18 if DENSITY_ON else 0), fog=fog)
                for _ in range(R.integers(1, 3)):
                    cw = R.uniform(60, 120)
                    if DENSITY_ON:
                        # REEF-05: three far-band colonies shared outlines at IoU >= 0.90;
                        # a per-instance wobble makes each head a different lumpy mound.
                        # aspect is the dominant term in an outline comparison, so it
                        # cycles too (0.45..0.66 vs the shipped 0.55); lobes and wobble
                        # handle the rim detail
                        ch = cw * (0.45, 0.52, 0.60, 0.66)[DENS_N % 4]
                        lay.add(G(E.lobe_coral, cw, ch, zf, 3, sd(),
                                  wobble=0.05 + 0.04 * (DENS_N % 3), lobes=3 + DENS_N % 5),
                                x + R.uniform(0, 0.7) * w, ytop, fog=fog, base=8, settle=12)
                        DENS_N += 1
                    else:
                        lay.add(G(E.lobe_coral, cw, cw * 0.55, zf, 3, sd()), x + R.uniform(0, 0.7) * w, ytop, fog=fog, base=8, settle=12)
            elif kind == 'pinnacle':
                w = R.uniform(70, 130); hh = yb - ytop + R.uniform(20, 50)
                lay.add(G(K.reef_rock, w, hh, zf, 3, sd(), crust=0.3, turf=0.4), x, yb - hh, fog=fog)
                cw = R.uniform(40, 70)
                fn = E.cauliflower if R.uniform() < 0.5 else E.finger_coral
                if DENSITY_ON:
                    # REEF-05: cauliflowers get a lobed rim; thickets get a per-instance
                    # finger count via width (two finger_coral pinnacles sat at IoU 0.904).
                    cw2 = cw * (0.85 if DENS_N % 2 else 1.0)
                    if fn is E.cauliflower:
                        lay.add(G(fn, cw2, cw2 * 0.75, zf, 3, sd(), lobes=3 + DENS_N % 3),
                                x + w * 0.5 - cw2 / 2, yb - hh, fog=fog, base=8, settle=12)
                    else:
                        lay.add(G(fn, cw2, cw2 * 0.75, zf, 3, sd()),
                                x + w * 0.5 - cw2 / 2, yb - hh, fog=fog, base=8, settle=12)
                    DENS_N += 1
                else:
                    lay.add(G(fn, cw, cw * 0.75, zf, 3, sd()), x + w * 0.5 - cw / 2, yb - hh, fog=fog, base=8, settle=12)
                w *= 0.8
            elif kind == 'plates':
                w = R.uniform(110, 170)
                lay.add(G(K.reef_rock, w * 0.7, 60, zf, 3, sd(), crust=0.3, turf=0.4), x + w * 0.15, yb - 60, fog=fog)
                lay.add(G(E.montipora, w, w * 0.55, zf, 3, sd(), n=6), x, ytop + R.uniform(-15, 15), fog=fog, base=8, settle=14)
            elif kind == 'thicket':
                w = R.uniform(110, 200)
                lay.add(G(E.finger_coral, w, R.uniform(55, 90), zf, 3, sd()), x, ytop + R.uniform(0, 30), fog=fog)
            elif kind == 'fan':
                w = R.uniform(50, 80)
                lay.add(G(E.sea_fan, w, w * 1.15, zf, 3, sd(), R.choice(['#8a3e7a', '#b0563a'])), x, ytop - w * 0.5 + R.uniform(0, 20), fog=fog)
                w *= 0.6
            if len(lay.items) > n0:
                # the nominal bbox overstates a ragged rock's extent, so the next
                # segment could still start past the real silhouette; use the mask
                edges = []
                for it in lay.items[n0:]:
                    mk = it['mask']
                    if mk is None or not mk.any():
                        continue
                    xs = np.nonzero(mk.any(axis=0))[0]
                    edges.append(it['x'] + it['w'] * (xs.max() + 1) / mk.shape[1])
                prev_right = max(edges) if edges else x + w
            x += w * R.uniform(0.6, 0.9)
    return lay

def build_mid():
    lay = Layer('mid_reef', 0, 470, W, 250, ss=3, fog=0.32, sky_occ=0.45)
    a = lambda e, x, y, **k: lay.add(e, x, y, **k)
    # back row, a touch further away
    a(K.reef_rock(260, 100, 3, 31, crust=0.4, turf=0.5), 330, 600, fog=0.5)
    a(K.reef_rock(230, 90, 3, 32, crust=0.5, turf=0.4), 740, 610, fog=0.5)
    a(E.lobe_coral(150, 90, 3, 33), 30, 590, fog=0.4, base=12, settle=16)
    # v0.11.0: procedural sea fans removed (replaced by photo limu, see PHOTO_BAKES / sprites)
    # cluster A
    a(K.reef_rock(300, 130, 3, 21, crust=0.6, turf=0.4), 160, 588)
    if RP.LOBE_NONE:  # diagnostic: no lobe at all (measure the old element's own footprint)
        pass
    elif RP.LOBE_ON:    # v0.25.27 production: photo lobed-coral hero (reef_photo; REEF_LOBE=0 = v26 legacy)
        a(E.Elem(170, 95, 3), 185, 520)   # transparent footprint placeholder; hero baked post-render
    else:
        a(E.lobe_coral(170, 95, 3, 22), 185, 520, base=12, settle=20)
    a(E.cauliflower(95, 80, 3, 23, palette=('#b8a080', '#d8c4a4', '#8e5a8e')), 335, 540, base=12, settle=20)
    a(E.sponge(30, 14, 3, 201, '#d8a428'), 230, 660)
    a(E.sponge(22, 11, 3, 202, '#d0682c'), 380, 642)
    a(E.collector_urchin(34, 3, 24), 300, 650, base=3)
    # central arch / gateway: two slim rock pillars with tall, colourful coral
    # pinnacles and a high bridge, forming two swim-through valleys.  Bases are
    # kept narrow so the open sand band stays bright (floor gate G2); visual
    # mass lives high in the pinnacles and bridge.
    # left pillar + pink finger-coral pinnacle
    a(K.reef_rock(60, 85, 3, 71, crust=0.55, turf=0.4), 420, 600)
    a(E.finger_coral(110, 140, 3, 73, palette=('#ff30a0', '#ffd0e8', '#ff2020', '#ff9020', '#ffe020')), 420, 470, base=12, settle=18)
    a(E.sponge(18, 8, 3, 711, '#ff9020'), 440, 600)
    # right pillar + cyan lobe-coral pinnacle
    a(K.reef_rock(60, 85, 3, 74, crust=0.55, turf=0.4), 580, 600)
    a(E.lobe_coral(110, 130, 3, 75, palette=('#ff8040', '#ffd0c0', '#ff2080', '#8040ff', '#40e0ff')), 585, 480, base=10, settle=14)
    a(E.sponge(18, 8, 3, 712, '#40e0ff'), 610, 600)
    # high bridge connecting the two pillars
    a(K.reef_rock(90, 28, 3, 76, crust=0.5, turf=0.4), 498, 490)
    a(E.sponge(26, 11, 3, 713, '#ff9020'), 515, 485)
    a(E.sponge(22, 9, 3, 714, '#40ff80'), 555, 485)
    # central back peak behind the arch - completes the triple-peak skyline
    a(K.reef_rock(80, 55, 3, 715, crust=0.5, turf=0.45), 500, 580)
    a(E.cauliflower(90, 70, 3, 716, palette=('#ff30a0', '#ffd0e0', '#20e0ff', '#ff9020', '#40ff80', '#ffe020')), 505, 515, base=12, settle=18)
    # low bright accents at the arch base (on the sand, not darkening the band)
    a(E.sponge(20, 9, 3, 717, '#ffe020'), 480, 680)
    a(E.sponge(18, 8, 3, 718, '#ff40a0'), 540, 678)
    # cluster B
    if RP.HERO_ON:      # v0.25.17 production: photo brain coral (reef_photo; REEF_HERO=0 = v16 legacy)
        a(E.Elem(120, 80, 3), 575, 632)   # transparent footprint placeholder; hero baked post-render
    else:
        a(E.brain_mound(120, 80, 3, 26), 575, 632, base=12, settle=14)
    a(K.reef_rock(160, 80, 3, 27, crust=0.6, turf=0.35), 690, 635)
    if RP.PLATE_ON:      # v0.25.18 production: photo pavona plate (reef_photo; REEF_PLATE=0 = v17)
        a(E.Elem(150, 85, 3), 700, 590)   # transparent footprint placeholder; hero baked post-render
    else:
        a(E.montipora(150, 85, 3, 28, palette=('#7e5a40', '#cfae8a')), 700, 590, base=12, settle=24)
    a(E.pencil_urchin(50, 3, 30), 780, 668, base=3)
    if DENSITY_ON:
        # REEF-05 (2026-11-16): the structural band had NO material at all for
        # x 590-697 (a 108 px vertical slot from row 470 to 720 - the far band
        # showed through the midground). One low gallery rock + a small lobe
        # closes it without changing the skyline; REEF_DENSITY=0 = old bytes.
        a(K.reef_rock(126, 86, 3, 61, crust=0.5, turf=0.45), 590, 606, fog=0.35)
        a(E.lobe_coral(94, 52, 3, 62), 606, 588, fog=0.28, base=10, settle=14)
    # cluster C
    a(K.reef_rock(230, 110, 3, 41, crust=0.55, turf=0.4), 800, 605)
    a(E.finger_coral(160, 100, 3, 42), 815, 528, base=12, settle=18)
    if DENSITY_ON:
        # REEF-05 baseline: this clump was a 0.91-IoU clone of the 335,553 cauliflower.
        # Same footprint, 5-lobed outline (no layer-size change); REEF_DENSITY=0 = shipped bytes.
        a(E.cauliflower(80, 65, 3, 43, palette=('#c4a09a', '#dcbab4'), lobes=5), 960, 565, base=12, settle=18)
    else:
        a(E.cauliflower(80, 65, 3, 43, palette=('#c4a09a', '#dcbab4')), 960, 565, base=12, settle=18)
    a(E.sponge(28, 13, 3, 203, '#e0b030'), 905, 672)
    return lay

def build_fg_l():
    lay = Layer('fg_left', 0, 400, 420, 320, ss=3, fog=0.06, sky_occ=0.5)
    zf = 4 / 3
    lay.add(G(K.reef_rock, 345, 200, zf, 3, 61, crust=0.55, turf=0.55, crevices=[((118 + 45) * 0.75, (587 - 522) * 0.75, 32, 8)]), -45, 522)
    lay.add(G(E.lobe_coral, 115, 66, zf, 3, 67), 15, 575, base=12, settle=20)
    lay.add(G(E.cauliflower, 128, 104, zf, 3, 63, palette=('#c8b08c', '#e0ccb0', '#8c5a90')), 150, 470, base=14, settle=26)
    lay.add(G(E.brain_mound, 70, 48, zf, 3, 68), 120, 600, base=10)
    lay.add(G(E.sponge, 44, 20, zf, 3, 69, '#d8a428'), 40, 650)
    lay.add(G(E.sponge, 34, 16, zf, 3, 70, '#d26a2a'), 230, 640)
    lay.add(Gu(E.collector_urchin, 48, zf, 3, 64), 80, 668, base=3)
    lay.add(Gu(E.pencil_urchin, 64, zf, 3, 65), 200, 655, base=3)
    # REEF-05 (2026-11-16): tried a shoulder here to back the sand seam across
    # x 129-283 (sand_cover 0.454 -> 1.000, bare run 155 -> 0 px). REJECTED on the
    # A/B: a rock dome reaches the seam only across ~30 px, and the flat plate tier
    # that does reach it is exactly the "flat disc plate tier" the acceptance law
    # forbids, dominating the foreground. The seam metric improves; the art does
    # not. evidence/reef/reef05_fgleft_seam_ab.png
    return lay

def build_fg_r():
    lay = Layer('fg_right', 850, 380, 430, 340, ss=3, fog=0.06, sky_occ=0.5)
    zf = 4 / 3
    e = G(K.reef_rock, 440, 185, zf, 3, 71, crust=0.5, turf=0.55, n=3, overhang=0.9)
    lay.add(e, 880, 532)
    lay.add(G(E.cauliflower, 92, 78, zf, 3, 77, palette=('#b89878', '#d4b498')), 1195, 480, base=12, settle=20)
    lay.add(G(E.finger_coral, 115, 88, zf, 3, 72), 935, 480, base=12, settle=20)
    lay.add(G(E.lobe_coral, 180, 100, zf, 3, 73), 1050, 470, base=12, settle=20)
    lay.add(G(E.montipora, 110, 64, zf, 3, 78, palette=('#86684a', '#d0b890')), 1110, 590, base=10)
    lay.add(G(E.sponge, 40, 18, zf, 3, 79, '#d26a2a'), 985, 640)
    lay.add(G(E.sponge, 36, 17, zf, 3, 80, '#dcae30'), 1220, 625)
    lay.add(Gu(E.collector_urchin, 44, zf, 3, 75), 1040, 645, base=3)
    return lay

def alpha_screen(lays):
    """Union alpha of layers in screen space (output px)."""
    acc = np.zeros((H, W), np.float32)
    for lay, arr in lays:
        A = arr[..., 3] / 255.0
        y0, x0 = lay.oy, lay.ox
        ys, xs = slice(max(0, y0), min(H, y0 + A.shape[0])), slice(max(0, x0), min(W, x0 + A.shape[1]))
        sub = A[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
        acc[ys, xs] = 1 - (1 - acc[ys, xs]) * (1 - sub)
    return acc

def build_floor(occ):
    ss = 2; oy = 530; h = H - oy
    lay = Layer('sand_floor', 0, oy, W, h, ss=ss, fog=0.0, sky_occ=0.0)
    Hs, Ws = h * ss, W * ss
    xs = (np.arange(Ws) + 0.5) / ss; ys = oy + (np.arange(Hs) + 0.5) / ss
    Xs, Ys = np.meshgrid(xs.astype(np.float32), ys.astype(np.float32))
    yv = 455.0; K = H - yv
    d = K / np.maximum(Ys - yv, 1.0)                 # 1 at bottom edge, grows with distance
    WX = (Xs - 640) * d; WZ = d * 260
    # ripples (near-px units)
    lam = 24.0
    wx, wz = warp(WX, WZ, 18, 1 / 90, 7)
    ph = 2 * np.pi * (wz + 0.25 * wx) / lam
    rip = np.sin(ph) + 0.35 * np.sin(2 * ph + 0.8)
    amp = 0.9 * smoothstep(0.25, 0.7, fbm(WX, WZ, 1 / 220, 3, 8))
    hgt = amp * rip + 0.35 * (fbm(WX, WZ, 1 / 9, 3, 9) - 0.5) + 2.0 * (fbm(WX, WZ, 1 / 140, 3, 10) - 0.5)
    # analytic-ish gradients in world units via finite differences on the screen grid
    gy, gx = np.gradient(hgt)
    dWX = np.gradient(WX, axis=1); dWZ = np.gradient(WZ, axis=0)
    hX = gx / np.maximum(np.abs(dWX), 1e-3); hZ = gy / np.where(np.abs(dWZ) < 1e-3, -1e-3, dWZ)
    hX = np.clip(hX, -1.5, 1.5); hZ = np.clip(hZ, -1.5, 1.5)
    th = math.radians(32)
    nx, nu, nt = -hX, np.ones_like(hX), hZ
    N = np.stack([nx, nu * math.cos(th) - nt * math.sin(th), nu * math.sin(th) + nt * math.cos(th)], -1)
    lay.N[:] = N
    # albedo: calcareous Hawaiian sand with basalt grains, algal film, shell bits
    base = E.L('#c9b892'); dark = E.L('#9c8a68')
    film = fbm(WX, WZ, 1 / 160, 4, 11)
    alb = base[None, None] * (0.82 + 0.3 * fbm(WX, WZ, 1 / 30, 3, 12))[..., None]
    alb = mix(alb, dark, smoothstep(0.5, 0.8, film) * 0.55)
    g = value_noise(WX, WZ, 1 / 1.6, 13)
    alb = mix(alb, E.L('#3a3632'), smoothstep(0.83, 0.93, g) * np.clip(1.6 - d * 0.4, 0, 1))     # black basalt grains
    g2 = value_noise(WX + 50, WZ, 1 / 1.9, 14)
    alb = mix(alb, E.L('#efe6d4'), smoothstep(0.86, 0.95, g2) * 0.7)                          # white shell grit
    # ripple troughs collect darker/heavier grains
    alb = alb * (1 - 0.12 * amp * smoothstep(0.2, -0.8, rip))[..., None]
    lay.ALB[:] = alb
    lay.KS[:] = 0.04; lay.SH[:] = 10
    # baked static caustic net (faint) - taper to zero at the band bottom so
    # the seabed edge never brightens into a clipped strip.
    F1, F2, _ = worley(WX * 1.0, WZ * 1.6, 34, 15)
    band_t = np.clip((Ys - oy) / h, 0, 1)
    bottom_taper = 1.0 - smoothstep(0.78, 1.0, band_t)
    caus = smoothstep(5.0, 0.0, F2 - F1) * 0.18 / np.sqrt(d) * bottom_taper
    lay.TR[:] = caus                               # TR term adds sun-tinted light: use as caustic boost
    lay.FOG[:] = 0.04 + 0.55 * (d - 1) ** 1.15
    # very bottom edge: feather sand albedo darker over last ~6 px to kill the
    # bright positive strip at the frame edge (floor gate G1).
    edge_taper = 1.0 - 0.35 * smoothstep(oy + h - 6, oy + h - 2, Ys)
    alb = alb * edge_taper[..., None]
    lay.ALB[:] = alb
    lay.A[:] = smoothstep(oy, oy + 42, Ys)
    lay.AO[:] = 1
    # rubble: coral fragments, basalt pebbles, shells - on the floor layer itself
    R = rng(900)
    for i in range(260):
        sy = R.uniform(575, 718); dd = K / (sy - yv); s = 1 / dd
        sx = R.uniform(-10, W)
        kind = R.choice(3, p=[0.45, 0.4, 0.15])
        if kind == 0:
            L_ = R.uniform(8, 18) * s; r = R.uniform(1.4, 2.4) * s
            e = Elem(L_ + 6, L_ * 0.6 + 6, 2)
            a0 = R.uniform(-0.5, 0.5)
            p0 = np.array([3, e.h / 2]); p1 = p0 + L_ * np.array([math.cos(a0), math.sin(a0) * 0.4])
            pts = [p0, (p0 + p1) / 2 + R.normal(0, 1, 2) * s, p1]
            A, Z, S, SD = E.tube(e, pts, r, r * 0.8, z0=r)
            col = E.L(R.choice(['#d8cfb8', '#c9c0a8', '#bdb4a4', '#d2c2b0'])) * R.uniform(0.85, 1.05)
            e.put(A, Z, col + 0 * e.X[..., None])
            e.alb = e.alb * (1 - 0.15 * (value_noise(e.X, e.Y, 1 / 0.8, i) > 0.6))[..., None]
        elif kind == 1:
            rx = R.uniform(2.5, 7) * s; ry = rx * R.uniform(0.45, 0.7)
            e = Elem(rx * 2 + 3, ry * 2 + 3, 2)
            A, Z = E.ellipsoid(e, e.w / 2, e.h / 2, rx, ry, rx * 0.7, ang=R.uniform(-0.3, 0.3))
            col = E.L(R.choice(['#34312e', '#423c36', '#2c2a2a'])) * (0.8 + 0.4 * value_noise(e.X, e.Y, 1 / 1.5, i))[..., None]
            e.put(A, Z, col)
            e.ks[:] = 0.15; e.sh[:] = 18
        else:
            rx = R.uniform(2, 4) * s; ry = rx * 0.6
            e = Elem(rx * 2 + 3, ry * 2 + 3, 2)
            A, Z = E.ellipsoid(e, e.w / 2, e.h / 2, rx, ry, rx * 0.5, ang=R.uniform(-0.6, 0.6))
            strip = 0.5 + 0.5 * np.sin((e.X - e.w / 2) / max(rx, 1) * 9)
            col = E.L(R.choice(['#e8dcc8', '#e0c4b4', '#d8d0c0'])) * (0.85 + 0.2 * strip)[..., None]
            e.put(A, Z, col); e.ks[:] = 0.3; e.sh[:] = 40
        lay.add(e, sx, sy - e.h * 0.6, fog=0.04 + 0.55 * (dd - 1) ** 1.15, ao_k=0.0)
    lay.A[:] = np.maximum(lay.A, 0)  # keep
    # contact shadows / ambient occlusion from reef pieces resting on the sand
    o = occ[oy:, :]
    o_ss = np.repeat(np.repeat(o, ss, 0), ss, 1)
    sh = ndimage.gaussian_filter(o_ss, 9 * ss)
    sh = ndimage.shift(sh, (-4 * ss, 3 * ss), order=1, mode='nearest')
    near = ndimage.gaussian_filter(o_ss, 3 * ss)
    dark = np.clip(0.55 * sh + 0.25 * near, 0, 0.7)
    return lay, dark

# ------------------------------------------------------------------ sprites
# v0.11.0: photo-real plants (plants_photo.py).  name -> plant cutout + sway parameters.
#   h: plant height (px), amp: tip sway as fraction of height, fog/row: layer fog at screen row,
#   ground: 'sand' | 'crevice' | None -> texture strip over the base, shadow: contact shadow.
SPRITES = {
    # stronger surge amplitudes so plants read as actively swaying, not just trembling
    'seagrass': dict(plant='seagrass', h=90, amp=0.22, lag=1.75, colvar=0.45, fog=0.22, row=660, ground='sand', shadow=0.45, seed=101),
    'limu_a': dict(plant='sargassum', h=150, amp=0.16, lag=1.4, colvar=0.35, fog=0.08, row=480, ground=None, shadow=0.0, seed=102),
    'limu_b': dict(plant='sargassum', h=100, amp=0.17, lag=1.4, colvar=0.35, fog=0.38, row=560, ground=None, shadow=0.0, seed=103, flip=True),
    'anemone': dict(plant='aiptasia', h=40, amp=0.10, lag=0.85, colvar=0.6, fog=0.06, row=585, ground='crevice', shadow=0.35, seed=104, pulse=0.035),
}
# Instances are given by their BASE point; y may be ('surf', layer, sink, search_y) so the base
# is attached to the actual rock surface of that layer (it grows from behind the rock lip).
INSTANCES = [
    # sprite, base x, base y, frame offset, slot
    ('limu_b', 385, ('surf', 'mid_reef', 7, 550), 4, 'behind_mid'),
    ('limu_b', 905, ('surf', 'mid_reef', 7, 540), 9, 'behind_mid'),
    ('limu_b', 615, ('surf', 'mid_reef', 7, 640), 1, 'behind_mid'),
    ('seagrass', 478, 703, 0, 'front_mid'),
    ('seagrass', 540, 709, 5, 'front_mid'),
    ('limu_a', 1000, ('surf', 'fg_right', 9, 565), 2, 'front_mid'),
    ('anemone', 120, 592, 0, 'fg'),
]
# static photo plants baked into the layers: layer, plant, base x, height, fog, search_y, flip
PHOTO_BAKES = [
    # v0.12: every static plant sits on a bare-rock spot (rock_spot checks the top material)
    ('mid_reef', 'halimeda', 470, 34, 0.32, 616, False),
    ('mid_reef', 'padina', 512, 26, 0.32, 606, False),
    ('mid_reef', 'codium', 550, 40, 0.30, 643, False),
    ('mid_reef', 'halimeda', 952, 30, 0.36, 640, True),
    ('fg_left', 'padina', 10, 34, 0.06, 535, False),
    ('fg_left', 'halimeda', 277, 40, 0.06, 695, True),
    ('fg_right', 'padina', 1042, 34, 0.06, 544, False),
    ('fg_right', 'codium', 1134, 46, 0.06, 675, True),
    ('fg_right', 'halimeda', 1274, 42, 0.06, 607, False),
]

TRIM = {}
BASEOFF = {}
# v0.12 caustics: two tileable nets drifting in opposite directions (px/s), drawn above
# mid_reef (z 16) and under the front sea grass / fish; day = file, twilight = file_tw, night off.
CAUSTIC_LAYERS = [dict(name='caustic_a', vx=7.0, phase=0.0, z=6, slot='under_mid'),     # on the sand only
                  dict(name='caustic_b', vx=-11.0, phase=137.0, z=16, slot='over_mid')]   # faint, also on the mid-reef rock faces
CAUS = []     # filled in main / by preview scripts: (rgba uint8, vx, phase, y, tile_w, slot)

def ground_sampler(kind, static, bx, by):
    """fn(h, w) -> linear RGB patch (sprite-sized) of the ground the base sits in."""
    if kind == 'sand':
        x, y, arr = static['sand_floor']
        def fn(h, w, ss=3):
            sub = arr[max(0, by - y - h // ss):by - y + 2, max(0, bx - x - w // (2 * ss)):bx - x + w // (2 * ss) + 1, :3]
            m = srgb_to_lin(sub.reshape(-1, 3).astype(np.float32) / 255).mean(0)
            n = fbm(*np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)), 1 / 5, 3, 33)
            return (m[None, None] * (0.8 + 0.4 * n)[..., None]).astype(np.float32)
        return fn
    if kind == 'crevice':
        return lambda h, w, ss=3: np.zeros((h, w, 3), np.float32) + srgb_to_lin(np.array([0.10, 0.09, 0.09], np.float32))
    return None

def render_sprite_frames(name, static, inst_base):
    d = SPRITES[name]; ss = 3
    pm, base = PP.load(d['plant'], d['h'], flip=d.get('flip', False), ss=ss)
    frames, b2 = PP.sway_frames(pm, base, NFR, amp=d['amp'], lag=d['lag'], colvar=d['colvar'], seed=d['seed'], pulse=d.get('pulse', 0.0))
    if d['ground'] or d['shadow']:
        frames = PP.root(frames, b2, ground_sampler(d['ground'], static, *inst_base) if d['ground'] else None,
                         shadow=d['shadow'], cover=2.5 if d['ground'] == 'sand' else 5, ss=ss, seed=d['seed'])
    frames = PP.fog_frames(frames, d['row'], d['fog'])
    u8 = [PP.to_u8(f, ss) for f in frames]
    return u8, (b2[0] / ss, b2[1] / ss)

# ------------------------------------------------------------------ helpers
def crop_alpha(lay, arr):
    a = arr[..., 3]
    ys, xs = np.nonzero(a)
    if len(ys) == 0:
        return lay.ox, lay.oy, arr
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return lay.ox + x0, lay.oy + y0, arr[y0:y1, x0:x1]

def water_backdrop(night=False):
    y = np.arange(H) + 0.5
    if night:
        stops = [(0, (12, 18, 54)), (360, (6, 11, 38)), (640, (2, 5, 20)), (720, (2, 4, 16))]
        ys = np.array([s[0] for s in stops]); cs = np.array([s[1] for s in stops]) / 255
        col = srgb_to_lin(np.stack([np.interp(y, ys, cs[:, k]) for k in range(3)], -1))
    else:
        col = water_rgb_lin(y)
    img = np.repeat(col[:, None, :], W, 1)
    if not night:   # soft god-rays (the game draws its own; here for preview only)
        X, Y = np.meshgrid(np.arange(W), np.arange(H))
        u = X + Y * 0.35
        rays = sum(np.exp(-((u - c) / wdt) ** 2) * a for c, wdt, a in [(200, 40, .06), (430, 22, .05), (760, 55, .05), (1010, 30, .05), (1250, 45, .04)])
        img = img + (rays * np.exp(-Y / 520))[..., None] * np.array([0.9, 0.95, 1.0])
    return img

def over_gamma(dst, src, x, y):
    """Alpha-over in sRGB space (how roScreen blends), for the low-alpha caustics."""
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32) / 255
    d = lin_to_srgb(np.clip(dst[y0:y1, x0:x1], 0, 1))
    a = s[..., 3:4]
    dst[y0:y1, x0:x1] = srgb_to_lin(d * (1 - a) + s[..., :3] * a)

def over(dst, src, x, y, mul=None):
    """dst linear float HxWx3; src uint8 RGBA (sRGB straight)."""
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32) / 255
    rgb = srgb_to_lin(s[..., :3]); a = s[..., 3:4]
    if mul is not None: rgb = rgb * np.asarray(mul)
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - a) + rgb * a

def fish_frame(name, side, frame=0):
    im = np.array(Image.open(f'{FISH}/{name}_{side}.png').convert('RGBA'))
    fw = im.shape[1] // 6
    return im[:, frame * fw:(frame + 1) * fw]

FISH_PLACES = [
    # name, side, x, y, slot  (slot: where in the draw order the fish goes)
    ('anthias', 'r', 520, 170, 'fish'), ('anthias', 'r', 585, 205, 'fish'), ('anthias', 'l', 640, 160, 'fish'),
    ('moorish_idol', 'l', 700, 250, 'fish'),
    ('yellow_tang', 'r', 300, 380, 'fish'), ('yellow_tang', 'r', 380, 430, 'fish'),
    ('raccoon_butterfly', 'l', 880, 430, 'fish'),
    ('humuhumu', 'r', 560, 560, 'fish'),
    ('parrotfish', 'l', 1040, 560, 'fish'),       # half behind the right ledge
    ('convict_tang', 'r', 250, 600, 'fish'),      # behind the left boulder
    ('saddle_wrasse', 'l', 760, 520, 'fish'),
    ('achilles_tang', 'r', 120, 300, 'fish'),
    ('ornate_butterfly', 'l', 1000, 330, 'fish'),
    ('stripebelly_puffer', 'r', 420, 520, 'fish'),
]

def compose(static, sprites, frame=0, night=False, fish=True, tints=None, t=None):
    img = water_backdrop(night)
    fmul = (0.6, 0.6, 0.6) if night else None
    def L(name):
        x, y, arr = static[name]
        over(img, arr, x, y, tints[name] if night else None)
    def S(slot):
        for nm, x, y, off, sl in INSTANCES:
            if sl == slot:
                over(img, sprites[nm][(frame + off) % NFR], x + TRIM[nm][0], y + TRIM[nm][1], tints['sprite_' + sl] if night else None)
    def C(slot):
        if night or not CAUS: return
        tt = frame / SWAY_FPS if t is None else t
        for arr, vx, ph, cy, tw, sl in CAUS:
            if sl != slot: continue
            o = (tt * vx + ph) % tw
            for k in range(-1, W // tw + 1):
                over_gamma(img, arr, int(o) + k * tw, cy)
    L('bg_reef'); L('sand_floor'); C('under_mid'); S('behind_mid'); L('mid_reef'); C('over_mid')
    S('front_mid')
    if fish:
        for nm, side, x, y, sl in FISH_PLACES:
            over(img, fish_frame(nm, side, frame % 6), x, y, fmul)
    L('fg_left'); L('fg_right'); S('fg')
    out = lin_to_srgb(np.clip(img, 0, 1))
    return (out * 255 + 0.5).astype(np.uint8)

def bottom_fade(arr, px, strength=0.85):
    """Darken the bottom `px` rows of a rendered layer to kill bright contact
    strips where reef meets sand (floor gate G1).  Uses smoothstep for a soft
    transition and preserves transparency."""
    if px <= 0:
        return arr
    h = arr.shape[0]
    y = np.arange(h).reshape(-1, 1, 1)
    t = np.clip((y - (h - px)) / px, 0, 1)
    fade = 1.0 - strength * (t * t * (3 - 2 * t))
    out = arr.copy().astype(np.float32)
    out[:, :, :3] *= fade
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(PREV, exist_ok=True)
    lays = {}; rocks_ = {}
    for fn in (build_bg, build_mid, build_fg_l, build_fg_r):
        lay = fn(); arr = lay.render(); lays[lay.name] = (lay, arr); rocks_[lay.name] = lay.rock_map()
        print(lay.name, 'done', round(time.time() - t0, 1)); sys.stdout.flush()
    if os.environ.get('DUMP_PRE'):
        for nm,(lay,arr) in lays.items(): np.save(f'/tmp/pre_{nm}.npy', arr); np.save(f'/tmp/rock_{nm}.npy', rocks_[nm]); print('pre', nm, lay.ox, lay.oy)
        sys.exit(0)
    for lname, plant, bx, ph, fog, sy, flip in PHOTO_BAKES:
        lay, arr = lays[lname]
        arr, bxy = PP.bake(arr, lay.ox, lay.oy, plant, bx, ph, fog=fog, search_y=sy, flip=flip, rock=rocks_[lname])
        lays[lname] = (lay, arr); print('baked', plant, 'into', lname, 'base', bxy)
    for nm in ((RP.HERO_ORDER if RP.HERO_ON else []) + (RP.PLATE_ORDER if RP.PLATE_ON else [])
               + (RP.LOBE_ORDER if RP.LOBE_HERO else [])):
        lname = RP.HEROES[nm]['layer']
        lay, arr = lays[lname]
        arr, bxy = RP.bake_hero(arr, lay.ox, lay.oy, nm)
        lays[lname] = (lay, arr); print('hero baked', nm, 'into', lname, 'base', bxy)
    occ = alpha_screen([lays['mid_reef'], lays['fg_left'], lays['fg_right']])
    fl, dark = build_floor(occ)
    arr = fl.render(extra_dark=dark)
    # Darken the sand band's bottom edge so the frame-edge strip never reads
    # brighter than the open sand above it (floor gate G1).
    arr = bottom_fade(arr, 20, strength=0.45)
    lays[fl.name] = (fl, arr); print('floor done', round(time.time() - t0, 1))

    static = {}
    for nm, (lay, arr) in lays.items():
        x, y, c = crop_alpha(lay, arr); static[nm] = (x, y, c)
        Image.fromarray(c, 'RGBA').save(f'{OUT}/{nm}.png', optimize=True)
    # resolve instance base points against the rendered layers
    global INSTANCES
    res = []
    for nm, bx, by, off, sl in INSTANCES:
        if isinstance(by, tuple):
            _, lname, sink, sy = by
            lay, arr = lays[lname]
            if sl == 'behind_mid':      # base hidden behind the mid reef: any surface will do
                nx, yy = None, PP.surface_y(arr, lay.ox, lay.oy, bx, sy)
            else:
                nx, yy = PP.rock_spot(arr, rocks_[lname], lay.ox, lay.oy, bx, sy, xr=40, thr=0.6)
                if nx is None: yy = PP.surface_y(arr, lay.ox, lay.oy, bx, sy); print('  WARNING: no bare-rock spot for', nm, bx)
                else: bx = nx
            by = (yy if yy is not None else 700) + sink
        res.append((nm, int(bx), int(by), off, sl)); print('instance', nm, bx, by, sl)
    INSTANCES = res
    sprites = {}
    for nm in SPRITES:
        first = next(i for i in INSTANCES if i[0] == nm)
        fr, boff = render_sprite_frames(nm, static, (first[1], first[2]))
        BASEOFF[nm] = boff
        ua = np.max([f[..., 3] for f in fr], axis=0)
        ys_, xs_ = np.nonzero(ua > 0)
        y0, y1, x0, x1 = ys_.min(), ys_.max() + 1, xs_.min(), xs_.max() + 1
        TRIM[nm] = (int(round(-BASEOFF[nm][0])) + int(x0), int(round(-BASEOFF[nm][1])) + int(y0))   # base-relative
        sprites[nm] = [f[y0:y1, x0:x1] for f in fr]
        sheet = np.concatenate(sprites[nm], axis=1)
        Image.fromarray(sheet, 'RGBA').save(f'{OUT}/{nm}_sheet.png', optimize=True)
        print('sprite', nm, round(time.time() - t0, 1))
    # night tints: per layer, blend of moonlight and the night/day water ratio by how fogged it is
    moon = np.array([0.24, 0.28, 0.42])
    tints = {}
    fogw = {'bg_reef': 0.85, 'sand_floor': 0.35, 'mid_reef': 0.3, 'fg_left': 0.05, 'fg_right': 0.05,
            'sprite_behind_mid': 0.3, 'sprite_front_mid': 0.25, 'sprite_fg': 0.05}
    rows = {'bg_reef': 520, 'sand_floor': 640, 'mid_reef': 600, 'fg_left': 600, 'fg_right': 600,
            'sprite_behind_mid': 600, 'sprite_front_mid': 640, 'sprite_fg': 500}
    nw = lambda y: np.interp(y, [0, 360, 640, 720], [12, 6, 2, 2]), lambda y: np.interp(y, [0, 360, 640, 720], [18, 11, 5, 4]), lambda y: np.interp(y, [0, 360, 640, 720], [54, 38, 20, 16])
    for k in fogw:
        y = rows[k]
        night_w = srgb_to_lin(np.array([f(y) for f in nw]) / 255); day_w = water_rgb_lin(np.array([y]))[0]
        ratio = float(np.mean(night_w / day_w)); mm = float(moon.mean())
        kk = fogw[k] * ratio + (1 - fogw[k]) * mm          # brightness: fogged layers follow the night water
        tints[k] = tuple(float(v) for v in moon / mm * kk)  # hue: always the cool moonlight cast
    # manifest
    man = {'screen': [W, H], 'note': 'static layers: draw at x,y (straight-alpha PNG). sprites: horizontal sheets of NFR frames.',
           'draw_order': ['water/rays (game)', 'bg_reef', 'sand_floor', 'caustics:under_mid', 'sprites:behind_mid', 'mid_reef', 'caustics:over_mid',
                          'sprites:front_mid', 'fish', 'fg_left', 'fg_right', 'sprites:fg'],
           'layers': {}, 'sprites': {}, 'instances': [], 'night_tint': {k: [round(c, 3) for c in v] for k, v in tints.items()}}
    tot = 0
    for nm, (x, y, c) in static.items():
        b = c.shape[0] * c.shape[1] * 4; tot += b
        opaque_rows = int(np.argmax((c[..., 3] == 255).all(axis=1))) if (c[..., 3] == 255).all(axis=1).any() else None
        man['layers'][nm] = dict(file=f'{nm}.png', x=int(x), y=int(y), w=int(c.shape[1]), h=int(c.shape[0]), bytes=b,
                                 first_fully_opaque_row=opaque_rows)
    for nm in SPRITES:
        h_, w_ = sprites[nm][0].shape[:2]; b = h_ * w_ * NFR * 4; tot += b
        man['sprites'][nm] = dict(file=f'{nm}_sheet.png', frame_w=w_, frame_h=h_, frames=NFR, bytes=b, fps_hint=SWAY_FPS)
    for nm, x, y, off, sl in INSTANCES:
        man['instances'].append(dict(sprite=nm, x=x + TRIM[nm][0], y=y + TRIM[nm][1], frame_offset=off, slot=sl))
    cinfo = CA.main()
    man['caustics'] = dict(y=cinfo['y'], tile_w=cinfo['tile_w'], h=cinfo['h'], note='tileable in x; draw ceil(W/tile_w)+1 copies per layer, scrolled by vx px/s; day file, twilight file_tw, hidden at night',
                           layers=[dict(file=c['name'] + '.png', file_tw=c['name'] + '_tw.png', vx=c['vx'], phase=c['phase'], z=c['z'], slot=c['slot']) for c in CAUSTIC_LAYERS])
    tot += len(CAUSTIC_LAYERS) * cinfo['tile_w'] * cinfo['h'] * 4
    CAUS[:] = [(np.array(Image.open(f"{OUT}/{c['name']}.png")), c['vx'], c['phase'], cinfo['y'], cinfo['tile_w'], c['slot']) for c in CAUSTIC_LAYERS]
    man['sway'] = dict(mode='loop', fps=SWAY_FPS, frames=NFR, note='frames form a seamless loop (asymmetric surge); play forward, no ping-pong')
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(OUT)):
            if f.endswith('.png'): z.write(f'{OUT}/{f}', f)
    man['total_decoded_bytes'] = tot; man['total_decoded_MiB'] = round(tot / 2 ** 20, 2)
    man['zip_bytes'] = len(zbuf.getvalue()); man['zip_MB'] = round(len(zbuf.getvalue()) / 1e6, 2)
    json.dump(man, open(f'{OUT}/manifest.json', 'w'), indent=1)
    print('decoded MiB', man['total_decoded_MiB'], 'zip MB', man['zip_MB'])
    # previews
    day = compose(static, sprites, 0)
    Image.fromarray(day).save(f'{PREV}/scenery_day.png')
    Image.fromarray(compose(static, sprites, 0, fish=False)).save(f'{PREV}/scenery_day_nofish.png')
    Image.fromarray(compose(static, sprites, 0, night=True, tints=tints)).save(f'{PREV}/scenery_night.png')
    Image.fromarray(day[440:720, 150:790]).resize((1280, 560), Image.LANCZOS).save(f'{PREV}/scenery_zoom2x_coral.png')
    Image.fromarray(day[400:720, 800:1280]).resize((960, 640), Image.LANCZOS).save(f'{PREV}/scenery_zoom2x_right.png')
    Image.fromarray(day[450:720, 0:560]).resize((1120, 540), Image.LANCZOS).save(f'{PREV}/scenery_zoom2x_rocks_anemone.png')
    frames = [Image.fromarray(compose(static, sprites, f, fish=False)).resize((960, 540), Image.LANCZOS) for f in range(NFR)]
    pal = frames[0].quantize(colors=255, method=Image.MEDIANCUT)
    fq = [f.quantize(palette=pal, dither=Image.FLOYDSTEINBERG) for f in frames]
    fq[0].save(f'{PREV}/scenery_sway.gif', save_all=True, append_images=fq[1:], duration=int(1000 / SWAY_FPS), loop=0, optimize=True)
    print('previews done', round(time.time() - t0, 1))

if __name__ == '__main__':
    main()
