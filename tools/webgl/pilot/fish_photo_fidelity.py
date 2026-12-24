"""Exposure fidelity: does each species' art match the PHOTO it was made from?

"Photo-realistic" is checkable, and the reference is in the repo - tools/fish-photo/src
holds the very photographs the skins are projected from. So score every shipped sheet
against its own source photo instead of against another fish. Absolute luminance is
useless here (an achilles tang really is near-black, an ornate really is bright), and
comparing species to each other is what produced a wrong verdict once: the raccoon
butterflyfish film was flagged "darker than the art it replaced" (106 vs 168), and against
its photo the new sheet is the accurate one - the old art sat 1.68x its own reference.

WHY A RATIO OF MEANS IS NOT ENOUGH, and this is the second inversion this gate caused:
achilles_tang measures 0.83 and looks under-exposed, but its per-quantile ratios are
p25 0.87, p50 1.25, p75 0.49 - the sheet is BRIGHTER at the median and the gap lives only
in the top quantiles. That is not exposure, it is how much bright area each photo happens
to contain. moorish_idol makes it obvious: 20.9% of its "fish" mask is above 200
luminance, which is sunlit water inside the blob, not fish. A mean cannot tell those
apart; the median of per-quantile ratios can, so THAT is the number this gate fails on,
and the mean is reported alongside for continuity.

Method: mask the subject by colour distance from the border (water) colour, keep the
largest blob, and compare its luminance distribution with the distribution of fully
opaque body pixels across every frame of the sheet. Species are then judged against the
fleet median, so a systematic tone slip (colour space on export, exposure on the film rig)
shows as a group shift and one bad skin shows as an outlier.

usage: python fish_photo_fidelity.py [--frames 24] [--selftest]
Exits 1 when a species' robust ratio is more than 1.5x off the fleet median, i.e. when
something is definitely wrong — unless that species carries an md5-pinned TONE_WAIVERS
entry whose sheet bytes still match (V-74 green_chromis). --selftest asserts CATALOG
covers all 24 cruise sheets and the waiver pin matches disk, then runs the fleet pass.
Species whose photo mask looks like glare are listed as unreliable rather than silently
trusted; species whose mask holds a major saturated-green population (the reef inside
the blob - the cleaner_wrasse round) have their LEVEL verdict voided and are judged, if
at all, on the green-rejected pixels.
"""
import hashlib
import os
import re
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PHOTO = os.path.join(ROOT, 'tools', 'fish-photo', 'src')
FISH = os.path.join(ROOT, 'images', 'fish')
FRAMES = int(sys.argv[sys.argv.index('--frames') + 1]) if '--frames' in sys.argv else 24
SELFTEST = '--selftest' in sys.argv
# Every shipped cruise sheet (images/fish/*_r.png excluding turn*/turn2_*/bank_*).
# Expanded 2026-12-08 from 16 → 24 under hub V-74 option B (APPROVALS row 89):
# the eight formerly-unlisted stems already had photos; leaving them out of
# CATALOG was silent coverage loss, not a missing-reference case.
CATALOG = ['achilles_tang', 'anthias', 'cleaner_wrasse', 'clown_wrasse',
           'convict_tang', 'flame_angel', 'garibaldi_damselfish', 'green_chromis',
           'hawaiian_sergeant', 'humuhumu', 'mandarin_fish', 'milletseed_butterfly',
           'moorish_idol', 'ornate_butterfly', 'pacific_blue_tang', 'parrotfish',
           'pink_maomao', 'pyramid_butterfly', 'queen_angelfish', 'raccoon_butterfly',
           'saddle_wrasse', 'spotfin', 'stripebelly_puffer', 'yellow_tang']
# species whose art legitimately has no photo in this repo (borrowed skins, or a
# subject photographed elsewhere) - listed, not silently skipped
# 2026-11-10 correction: cleaner_wrasse's entry here was STALE - tools/fish-photo/src/cleaner_wrasse.jpg
# has been on disk since v0.15.0 (and the skin sidecar names it as src), so the gate DOES measure that
# species against reality; it never entered this dict's path (os.path.exists wins first). Kept as an
# example of what belongs here; a species may only be listed if the file is genuinely absent.
NO_PHOTO = {}
# photo files whose name differs from the catalog art stem (same mapping law as
# fish_tank_fidelity.PHOTO_FOR; added 2026-11-12 - the spotfin loft round found
# this table blind to its photo because the adopted ref is spotfin_butterflyfish.jpg)
PHOTO_ALIAS = {'spotfin': 'spotfin_butterflyfish_jacobson',
               'milletseed_butterfly': 'milletseed_butterflyfish_irvine',
               'pyramid_butterfly': 'pyramid_butterflyfish_zerpe',
               'flame_angel': 'flame_angel_maerz',
               'clown_wrasse': 'clown_wrasse_zerpe',
               'hawaiian_sergeant': 'hawaiian_sergeant_photo',
               'pink_maomao': 'maomao_longimanus_Gratwicke_CC-BY2'}
# ^ retargeted 2026-11-14 (v0.25.24): the spotfin reference is now the adopted
# CC BY 4.0 Jacobson-325 photo (lineage: tools/fish-3d/CREDITS.md). The old
# value 'spotfin_butterflyfish' was the Cuba GPL frame the round measured as a
# washed-out individual (torso sat 0.165, 0% orange) - grading against it had
# whitewashed the black eye band into the body.
#
# V-74 option B (APPROVALS row 89, SIGNED 2026-12-08): green_chromis is the one
# species out of band under the 1.5× median rule (robust ~2.24 / combined median
# ~1.16 ≈ 2.0×). Keep the look; the waiver is keyed to the shipped sheet BYTES
# (md5), never a bare filename — if the sheet changes, the waiver refuses and
# the gate fails. Same law face as the achilles ink md5 pin (GATES.md stage 1).
TONE_WAIVERS = {
    'green_chromis': {
        'file': 'green_chromis_r.png',
        'md5': '6aae724e73011d1889a930629b8d488d',
        'reason': 'V-74 option B keep-look; APPROVALS row 89 / 2026-12-08',
    },
}
QS = list(range(20, 81, 5))


def cruise_stems():
    """Shipped cruise-sheet stems: *_r.png excluding turn*/turn2_*/bank_* prefixes."""
    out = []
    for f in sorted(os.listdir(FISH)):
        if not f.endswith('_r.png'):
            continue
        # FM02-RT6 bank-class law: bank_<stem>_{r,l}.png are 2-cell posture
        # stills (dive, climb) loaded by NAME CONVENTION in source/main.brs
        # bankArtFor (fw = int(GetWidth()/2)) - not cruise sheets, the same
        # exclusion class turn/turn2_ sheets already enjoy here.
        if f.startswith('turn') or f.startswith('turn2_') or f.startswith('bank_'):
            continue
        out.append(f[:-len('_r.png')])
    return out


def sheet_md5(stem):
    path = os.path.join(FISH, stem + '_r.png')
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


def waiver_status(stem):
    """Return ('match', pin) / ('mismatch', pin, got) / ('none', None)."""
    pin = TONE_WAIVERS.get(stem)
    if pin is None:
        return 'none', None
    got = sheet_md5(stem)
    if got == pin['md5']:
        return 'match', pin
    return 'mismatch', pin, got


def run_selftest_contracts():
    """Suite contract: CATALOG covers every cruise sheet; waiver pins match disk;
    a wrong md5 refuses. Exits 1 on any contract break. Prints acceptance literals.
    """
    stems = cruise_stems()
    print('SELFTEST: interpreter=%s' % sys.executable)
    print('CATALOG_N=%d' % len(CATALOG))
    if len(CATALOG) != 24:
        print('SELFTEST FAIL: CATALOG length %d != 24' % len(CATALOG))
        sys.exit(1)
    if len(stems) != 24:
        print('SELFTEST FAIL: cruise sheets on disk %d != 24 (%s)' % (len(stems), stems))
        sys.exit(1)
    missing = [s for s in stems if s not in CATALOG]
    extra = [s for s in CATALOG if s not in stems]
    if missing or extra:
        print('SELFTEST FAIL: CATALOG/disk mismatch missing=%s extra=%s' % (missing, extra))
        sys.exit(1)
    pin = TONE_WAIVERS['green_chromis']
    got = sheet_md5('green_chromis')
    print('CHROMIS_MD5=%s' % got)
    if got != pin['md5']:
        print('SELFTEST FAIL: green_chromis md5 %s != pinned %s — STOP, re-hash required'
              % (got, pin['md5']))
        sys.exit(1)
    # Negative control: a forged pin must refuse (md5-keyed, not filename-keyed).
    forged = dict(pin)
    forged['md5'] = '0' * 32
    saved = TONE_WAIVERS['green_chromis']
    TONE_WAIVERS['green_chromis'] = forged
    st = waiver_status('green_chromis')
    TONE_WAIVERS['green_chromis'] = saved
    if st[0] != 'mismatch':
        print('SELFTEST FAIL: forged md5 did not refuse (got %s)' % (st[0],))
        sys.exit(1)
    print('SELFTEST: waiver refuses on md5 mismatch (forged pin)')
    print('SELFTEST: contracts ok — continuing into fleet tone pass')


def lum(rgb):
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def photo_subject(path):
    """Every subject pixel of a source photo, full RGB, or None.

    Lifted out of fish_luminance by the cleaner_wrasse round (2026-11-10): the green-swallow
    diagnostic (see mask_green_frac) needs the mask's colours, and two masks could drift apart
    - one law, one implementation.
    """
    img = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    h, w = img.shape[:2]
    border = np.concatenate([img[:8].reshape(-1, 3), img[-8:].reshape(-1, 3),
                             img[:, :8].reshape(-1, 3), img[:, -8:].reshape(-1, 3)])
    d = np.sqrt(((img - np.median(border, axis=0)) ** 2).sum(axis=2))
    m = d > np.percentile(d, 55)
    lab, n = ndimage.label(m)
    if not n:
        return None
    m = lab == (int(np.argmax(ndimage.sum(m, lab, range(1, n + 1)))) + 1)
    if m.sum() < 0.004 * h * w:
        return None
    m = ndimage.binary_closing(m, np.ones((9, 9)))
    return img[m]


def fish_luminance(path):
    """Luminance of every subject pixel in a source photo, or None. (The gate's shipped
    reference - unchanged; photo_subject is the same mask before the luma projection.)"""
    sub = photo_subject(path)
    return None if sub is None else lum(sub)


# GREEN SWALLOW - the cleaner_wrasse round (2026-11-10) caught the mask failing the way glare
# fails it, but bigger: a colour-distance blob keeps whatever is colourful, and for cleaner_wrasse
# 33.6% of the "fish" was a saturated-green reef population (photo med R31 G199 B35, luma ~150)
# while the animal is the deep blue-purple one beside it. A baked skin is a projection of the
# photo through the fish's geometry, so a colour that appears in NO art texture cannot be ON the
# fish - the reef inside the mask then inflates the photo's midtone and fakes ART MUCH DARKER
# (cleaner off-median 0.588; against green-rejected pixels, 1.004 - dead centre). The test is
# photo-only, so it cannot self-confirm: hue angle 85-175 deg (the green family; the fleet's teal
# water sits cyan-side and stays), chroma floor so greys are kept. Fleet control with the exact
# numbers, and proof the rule is targeted (all six 0%-green species move < 0.001):
# pilot/photo_mask_green_control.py. A level flag on a swallowed mask is voided, like a ratio
# test on a photo whose bottom is too dark to ratio - the reference, not the art, failed.
GREEN_MIN_FRAC = 0.15


def green_pixels(rgb):
    """The saturated-green pixel test itself (photo colourspace, no art input - see above)."""
    mx = rgb.max(axis=-1)
    mn = rgb.min(axis=-1)
    hue = np.degrees(np.arctan2(1.732 * (rgb[..., 1] - rgb[..., 2]),
                                2 * rgb[..., 0] - rgb[..., 1] - rgb[..., 2] + 1e-9)) % 360.0
    return ((mx - mn) > 45.0) & (hue > 85.0) & (hue < 175.0)


def mask_green_frac(rgb):
    """Fraction of already-masked subject pixels that are saturated green (photo colourspace)."""
    return float(green_pixels(rgb).mean())


def sheet_luminance(path, frames):
    """Luminance of every fully opaque body pixel in the sheet, all cells."""
    a = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32)
    h, w = a.shape[:2]
    n = frames if w % frames == 0 else (12 if w % 12 == 0 else 1)
    cw = w // n
    vals = []
    for k in range(n):
        c = a[:, k * cw:(k + 1) * cw]
        m = c[..., 3] >= 250
        if m.sum() < 40:
            continue
        vals.append(lum(c[..., :3])[m])
    return np.concatenate(vals) if vals else None


GQS = np.arange(8, 93, 1)          # dense quantiles: a 13-point curve cannot resolve a slope
GFLOOR = 6.0                      # ignore near-black quantiles (matte/edge noise, not signal)


def fit_gamma_q(q_s, q_p):
    """The log-log fit on MATCHED PERCENTILE ARRAYS (already at GQS). This is the whole math.

    Split out of `fit_gamma` because a second caller (pilot/skin_vs_lit_probe.py) can only ship
    percentiles: its measurements are taken in the page over >1M pixels, and a tool result is
    truncated in transit, so pixels cannot cross the wire. Feeding percentiles to `fit_gamma` by
    mistake takes PERCENTILES OF PERCENTILES - a 6-value list re-ranked at p8..p92 is a monotone
    resample of the same curve, which returns a confident, meaningless slope. That is exactly how
    the probe came back reporting 'THE SKIN' for every species including the healthy control.
    Percentile-native entry points cannot be confused, so the confusion is now impossible.
    """
    q_s, q_p = np.asarray(q_s, dtype=float), np.asarray(q_p, dtype=float)
    if q_s.shape != q_p.shape:
        raise ValueError('quantile arrays must be the same length (%d vs %d) - both must be at GQS'
                         % (q_s.size, q_p.size))
    ok = (q_p > GFLOOR) & (q_s > GFLOOR)
    if ok.sum() < 12:
        return None
    x, y = np.log(q_p[ok] / 255.0), np.log(q_s[ok] / 255.0)
    g, c = np.polyfit(x, y, 1)
    pred = c + g * x
    r2 = 1.0 - float(((y - pred) ** 2).sum()) / max(float(((y - y.mean()) ** 2).sum()), 1e-12)
    return float(np.exp(c) * 255.0 ** (1 - g)), float(g), r2


def fit_gamma(pix_s, pix_p):
    """Log-log fit  sheet = A * photo ** g  on matched quantiles.

    WHY A SECOND NUMBER IS NEEDED. `robust` is a level: it says the art is brighter or darker. But
    "photo-real" is mostly about DYNAMIC RANGE, and a level cannot see a curve. A fish whose tones
    are fitted to the photo raised to a power < 1 is washed out (blacks lifted, highlights muted) at
    exactly robust = 1.00 - invisible to this gate as it stood. g makes the two separable:
      g ~ 1.0, A off   -> exposure slip: one scalar, barely visible
      g ~ 0.7          -> washed: the classic "CGI fish" look
      g ~ 0.45 or 2.2  -> a doubled or missing sRGB encode, i.e. one PIPELINE fault on every fish
    A fleet median near 1.0 with scattered species g is therefore an art problem; a fleet median far
    from 1.0 is a rig problem and one change fixes the whole fleet.
    """
    return fit_gamma_q(np.percentile(pix_s, GQS), np.percentile(pix_p, GQS))


def gamma_control():
    """Prove the fit can read an exponent back before any g is reported. Every wave/gait probe I
    built tonight failed because nothing checked its sign convention against a known answer; this
    gate's g must not repeat that. Applied g must come back, and photo-vs-itself must be 1.000."""
    stem = next((s for s in CATALOG
                 if os.path.exists(os.path.join(PHOTO, s + '.jpg'))), None)
    if stem is None:
        return None
    base = fish_luminance(os.path.join(PHOTO, stem + '.jpg'))
    if base is None:
        return None
    out = []
    for gt in (0.45, 1.0, 2.2):
        mod = np.clip(255.0 * (base / 255.0) ** gt, 0, 255)
        r = fit_gamma(mod, base)
        out.append((gt, r[1] if r else None))
    self_r = fit_gamma(base, base)
    ok = all(r is not None and abs(r - gt) < 0.12 for gt, r in out) \
        and self_r is not None and abs(self_r[1] - 1.0) < 0.02
    return ok, out, self_r[1] if self_r else None


# ---------------------------------------------------------------- the renderer's own tone chain --
# THE MISTAKE THIS SECTION EXISTS TO PREVENT. Every sheet is graded before it is stored: the
# composer ends in OutputPass (main.js) and the bake reads renderer.domElement, i.e. the canvas
# AFTER tone mapping. So a fleet-wide g below 1 is EXPECTED and says nothing about the art. The
# first version of this gate called seven of twelve species WASHED on exactly that number, and the
# correction it implied would have added contrast on top of a curve the live tank then applies
# again. Measured: ACES at exposure 1.05 contributes g 0.854 on its own, and the fleet's raw median
# was 0.856 - i.e. the whole "fleet-wide wash" was our filmic look, residual 1.00.
ACES_IN = np.array([[0.59719, 0.35458, 0.04823],
                    [0.07600, 0.90834, 0.01566],
                    [0.02840, 0.13383, 0.83777]])
ACES_OUT = np.array([[1.60475, -0.53108, -0.07367],
                     [-0.10208, 1.10813, -0.00605],
                     [-0.00327, -0.07276, 1.07602]])
MAIN_JS = os.path.join(ROOT, 'tools', 'webgl', 'main.js')


def tone_settings():
    """Read the tone mapping out of main.js instead of hard-coding it. A gate that assumes the rig's
    curve goes quietly wrong the moment someone changes it, and then mis-grades every fish."""
    try:
        with open(MAIN_JS, encoding='utf-8', errors='replace') as fh:
            src = fh.read()
    except OSError:
        return None
    if 'THREE.ACESFilmicToneMapping' in src:
        mode = 'ACES'
    elif 'THREE.ReinhardToneMapping' in src:
        mode = 'REINHARD'
    elif 'THREE.NoToneMapping' in src:
        mode = 'NONE'
    else:
        mode = None
    m = re.search(r'toneMappingExposure\s*=\s*([0-9.]+)', src)
    exposure = float(m.group(1)) if m else None
    if mode is None or exposure is None:
        return None
    return mode, exposure


def srgb_encode(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def srgb_decode(v):
    v = np.clip(v, 0.0, 1.0)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def grade(stored, mode=None, exposure=None):
    """What the shipped renderer does to an already-encoded luminance, in stored 0-255 units."""
    if mode is None or exposure is None:
        mode, exposure = (tone_settings() or ('NONE', 1.0))[:2]
    lin = srgb_decode(np.asarray(stored, dtype=np.float64) / 255.0)
    if mode == 'ACES':
        c = lin * (exposure / 0.6)
        c = np.stack([c, c, c], axis=-1) @ ACES_IN.T
        c = (c * (c + 0.0245786) - 0.000090537) / (c * (0.983729 * c + 0.4329510) + 0.238081)
        c = np.clip(c @ ACES_OUT.T, 0.0, 1.0)
        lin = c[..., 0]
    elif mode == 'REINHARD':
        c = lin * exposure
        lin = c / (1.0 + c)
    else:
        lin = np.clip(lin * exposure, 0.0, 1.0)
    return srgb_encode(lin) * 255.0


def rig_gamma():
    """The tone chain's OWN fitted g, measured with the same fitter the art is measured with.

    A linear ramp is encoded plainly (what a camera JPEG roughly is) and through the shipped chain, and
    the two are fit against each other exactly as a sheet is fit against its photo. The result is the
    amount of "wash" the renderer manufactures out of nothing, and it is the number the art g must be
    divided by before it means anything.
    """
    st = tone_settings()
    if st is None:
        return None
    mode, exposure = st
    lin = np.linspace(0.004, 1.0, 4000)
    plain = srgb_encode(lin) * 255.0
    # grade() takes an ENCODED luminance (it decodes to linear first, like the renderer does), so the
    # chain must be fed the plain-sRGB ramp, not the linear one. Handing it `lin * 255` decoded the
    # ramp twice and returned g 3.04, which made every species look badly washed.
    toned = grade(plain, mode, exposure)
    r = fit_gamma(toned, plain)
    if r is None:
        return None
    return mode, exposure, r[1], r[2]


def cutout_fidelity(stem, sheet):
    """How faithfully the sheet reproduces its own keyed cutout, or None.

    WHY (2026-11-16, pyramid butterflyfish round). A near-black studio reference
    defeats the photo-mask level test: `photo_subject` must include some of the
    water, which drags the mask's low percentiles down and fits g 0.296, so the
    gate called a sheet "genuinely WASHED" that is in fact a byte-faithful
    downscale of its cutout. The instrument that decides whether the ART moved is
    the one source both have: the keyed cutout in tools/fish-photo/cut/.

    Returns (gamma, median_ratio) over the same quantile grid (`sheet ~ cut^g`).
    This can fail: if the grade or the warp changed tone, g/ratio leave the
    [0.85,1.10] / [0.95,1.05] band and the photo verdict stands on its own.
    The floor is measured, not chosen: a straight LANCZOS downscale of the cutout
    with swim.py's grade costs 0.89-0.99 gamma, while a washed grade lands ~0.6.
    Absent cutout (the 3D fleet) -> None, so no shipped row changes.
    """
    HERE = os.path.dirname(os.path.abspath(__file__))
    root = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
    path = os.path.join(root, 'tools', 'fish-photo', 'cut', stem + '.png')
    if not os.path.exists(path):
        return None
    a = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32)
    m = a[..., 3] >= 250        # same opacity rule as sheet_luminance: like for like
    if m.sum() < 500:
        return None
    qc = np.percentile(lum(a[..., :3][m]), QS)
    qs = np.percentile(sheet, QS)
    r = fit_gamma_q(qs, qc)
    if r is None:
        return None
    return float(r[1]), float(np.median(qs) / max(np.median(qc), 1e-6))


def ends_split(sheet, photo, mode, exposure, dark_floor=25.0):
    """Grade-removed ratio at the BOTTOM and the TOP of the range, with no fitting.

    Why the ends and not a curve: a lifted black floor is a physical thing that shows at the bottom
    only, and a 3-parameter fit for it is degenerate (an additive lift, a gain and an exponent trade
    off along one direction; a first attempt returned NEGATIVE lifts of hundreds of units, which no
    light rig can do). Ratios at the ends cannot hide behind a nuisance parameter.
      R_low >> 1 with R_high ~ 1 -> fill light is raising the floor: ONE rig change, every species.
      R_high < 1 with R_low ~ 1 -> contrast, per species.
    Species whose photo bottom is under `dark_floor` are excluded, not averaged: dividing by a near-
    black makes any absolute difference look enormous (an achilles tang's 8th percentile is ~11 units).
    """
    ql, qh = (8, 15, 22), (78, 85, 92)
    lo_p = float(np.median(np.percentile(photo, ql)))
    hi_p = float(np.median(np.percentile(photo, qh)))
    if hi_p < 8.0:
        return None
    lo_s = float(np.median(np.percentile(sheet, ql)))
    hi_s = float(np.median(np.percentile(sheet, qh)))
    g_lo = float(grade(lo_p, mode, exposure))
    r_lo = lo_s / max(g_lo, 1e-6)
    r_hi = hi_s / max(float(grade(hi_p, mode, exposure)), 1e-6)
    # lo_s and g_lo travel with the ratios because a RATIO has no units and the gate's own sensitivity is
    # stated in stored units (measured at 25 on this rig). parrotfish's R_low 1.19 is a ~15-unit lift: the
    # flag is inside the noise floor this function's own control just measured.
    return r_lo, r_hi, lo_p < dark_floor, lo_s, g_lo


def clip_split(sheet, photo, deep=1.0, low=4.0):
    """Fraction of body pixels printed at (near-)absolute black, sheet against its own photograph.

    WHY THIS IS A DIFFERENT FAULT FROM g OR FROM BANDING. ACES has a black point: its numerator
    c(c+0.0245786)-0.000090537 goes negative below c ~ 0.00186, so every input darker than that leaves the
    grade as exactly zero and stays one flat ink value however much detail was underneath. g cannot see that
    (it is a slope over the whole range) and neither can a plateau test (fish_banding.py measures STEPS along
    a gradient; a clipped region is not a step, it is missing information). The photograph is the only valid
    reference and the comparison is like-for-like, because both sides here are LIT and ENCODED - unlike the
    unlit-albedo comparison, which has no expected value and was retired in pilot/skin_vs_lit_probe.py.
    """
    out = []
    for arr in (sheet, photo):
        n = float(arr.size)
        out.append((float((arr < deep).sum()) / n, float((arr < low).sum()) / n))
    return out[0][0], out[0][1], out[1][0], out[1][1]


# Needed BEFORE the loop: the ends test has to know the renderer's chain to remove it. (The rig's
# fitted g is reported after the loop, but the settings are resolved here.)
if SELFTEST:
    run_selftest_contracts()

ST = tone_settings()
mode, exposure = (ST[0], ST[1]) if ST else (None, None)

rows, missing = [], []
for f in sorted(os.listdir(FISH)):
    stem = f[:-len('_r.png')]
    if not f.endswith('_r.png') or stem not in CATALOG:
        continue
    sh = sheet_luminance(os.path.join(FISH, f), FRAMES)
    pp = os.path.join(PHOTO, PHOTO_ALIAS.get(stem, stem) + '.jpg')
    if sh is None:
        if SELFTEST:
            missing.append(stem + ' (sheet has no measurable opaque body pixels)')
        continue
    if not os.path.exists(pp):
        if stem not in NO_PHOTO:
            missing.append(stem + ' (photo file missing)')
        continue
    sub = photo_subject(pp)
    if sub is None:
        missing.append(stem + ' (subject could not be isolated)')
        continue
    ph = lum(sub)
    pq = np.percentile(ph, QS)
    sq = np.percentile(sh, QS)
    robust = float(np.median(sq / np.maximum(pq, 1e-6)))
    # GREEN SWALLOW (see mask_green_frac, the cleaner_wrasse round): a level ratio can be an
    # art-vs-REEF number when the mask keeps saturated background. Re-measure the same reference
    # against the pixels that could be the animal; harmless when the test passes (keep = mask).
    gf = mask_green_frac(sub)
    keep = sub[~green_pixels(sub)]
    robust_g = (float(np.median(sq / np.maximum(np.percentile(lum(keep), QS), 1e-6)))
                if len(keep) > 200 else None)
    # glare: sunlit water inside the blob cannot exist in albedo, and only ever pushes
    # the photo's mean up, which fakes an "art too dark" flag.
    # THE GLARE-REJECTION LAW WAS TESTED AND REJECTED (pilot/photo_mask_glare_control.py, same day
    # as the green law): rejecting luma>200 moved all THREE glare-annotated flags further out of
    # band and manufactured new CRUSHED flags on healthy fish - bright pixels ARE body colour here
    # (moorish's streamers, convict's bars). Green was voidable because no fish in the fleet wears
    # saturated green; nothing similar holds at the bright end. This metric stays a diagnostic
    # annotation; the flagged numbers it accompanies are reference-robust eye-queue items, not laws.
    glare = float((ph > 200).mean())
    gm = fit_gamma(sh, ph)
    en = ends_split(sh, ph, mode, exposure) if mode else None
    cl = clip_split(sh, ph)
    cf = cutout_fidelity(stem, sh)
    rows.append((stem, float(ph.mean()), float(sh.mean()), float(sh.mean() / ph.mean()),
                 robust, glare, gm[1] if gm else None, gm[2] if gm else None,
                 en[0] if en else None, en[1] if en else None, en[2] if en else None,
                 en[3] if en else None, en[4] if en else None,
                 cl[0], cl[1], cl[2], cl[3], gf, robust_g,
                 cf[0] if cf else None, cf[1] if cf else None))
if SELFTEST and missing:
    print('SELFTEST FAIL: tone measurements missing for %d catalog species: %s'
          % (len(missing), ', '.join(missing)))
    sys.exit(1)

# The rig's own curve, measured before any fish is judged. Reported with two controls, because every
# instrument I built this night produced a confident number that a control then refused.
rig = rig_gamma()
if rig is None:
    print('RIG CURVE UNAVAILABLE (cannot read tone mapping from main.js) - g below is RAW and'
          ' includes our own filmic grade; do not read it as art quality')
else:
    mode, exposure, g_rig, r2_rig = rig
    print('renderer tone chain: %s at exposure %.2f -> contributes g %.3f on its own (R2 %.3f)'
          % (mode, exposure, g_rig, r2_rig))
    stem0 = next((s for s in CATALOG if os.path.exists(os.path.join(PHOTO, s + '.jpg'))), None)
    base0 = fish_luminance(os.path.join(PHOTO, stem0 + '.jpg')) if stem0 else None
    if base0 is not None:
        ctl = ends_split(grade(base0, mode, exposure), base0, mode, exposure)
        print('  chain control: a graded photo scored against itself reads R_low %.3f / R_high %.3f'
              % (ctl[0], ctl[1]))
        if abs(ctl[0] - 1.0) > 0.02 or abs(ctl[1] - 1.0) > 0.02:
            print('  *** CHAIN CONTROL BROKEN - the correction is not identity, ignore corrected g ***')
        seen = None
        for add in (4, 8, 15, 25, 40):
            fake = np.clip(base0 * 0.9 + add, 0, 255)
            e = ends_split(fake, base0, mode, exposure)
            if e and (e[0] / max(e[1], 1e-6)) > 1.05:
                seen = add
                break
        print('  sensitivity: the smallest additive black lift this test can see is %s stored units'
              % ('%d' % seen if seen else 'GREATER THAN 40 - too blunt to be trusted'))

# The fit is only meaningful if it can read a known exponent back. Checked here, on every run,
# because three probes I built tonight reported confident numbers that were worthless until a
# calibration refused them - and a number nobody checks is a number nobody should quote.
ctrl = gamma_control()
if ctrl is None:
    print('GAMMA CONTROL UNAVAILABLE (no usable photo) - the g column below is unvalidated')
else:
    ok, pairs, gself = ctrl
    print('gamma control: applied %s -> fitted %s ; photo-vs-itself g=%.3f  =>  %s'
          % (tuple(p[0] for p in pairs), tuple(None if p[1] is None else round(p[1], 3) for p in pairs),
             gself, 'CALIBRATED' if ok else '*** NOT CALIBRATED - ignore the g column ***'))
    if not ok:
        print('    (a wrong g is worse than no g: treat every g below as unmeasured)')

if not rows:
    print('no species could be measured - check tools/fish-photo/src')
    sys.exit(1)
med = float(np.median([r[4] for r in rows]))
# the level axis on its TRUSTED numbers: a green-swallowed mask reports its green-rejected ratio,
# and the fleet median is taken on the same convention (pilot/photo_mask_green_control.py proves the
# rule is targeted - all six 0%-green species move by < 0.001 when it is applied)
med_g = float(np.median([r[18] if r[18] is not None else r[4] for r in rows]))
gvals = [r[6] for r in rows if r[6] is not None]
medg = float(np.median(gvals)) if gvals else None
# Corrected g is the number that means something: raw g contains our own filmic grade, which the
# live tank applies a SECOND time, so "fixing" raw g would over-contrast every fish.
g_rig = rig[2] if rig else None
print('%-20s %7s %7s %8s %7s %7s %7s %7s'
      % ('species', 'photo', 'sheet', 'robust', 'g', 'g/rig', 'R_low', 'R_high'))
voided = set()   # stems whose level/ends verdict cannot be read against a mask that is not the animal
for stem, pm, sm, mr, rb, gl, g_, r2, rlo, rhi, dark, lo_s, lo_g, c_s1, c_s4, c_p1, c_p4, gf, rb_g, \
        cg, cr in sorted(rows, key=lambda x: x[4]):
    off = rb / med
    swallowed = gf >= GREEN_MIN_FRAC  # the mask, not the fish, is green - see mask_green_frac
    gc = g_ / g_rig if (g_ is not None and g_rig) else None
    # the ART-side validity test (cutout_fidelity): when the sheet reproduces its own keyed cutout,
    # a photo-mask level verdict is measuring the mask's background, not the art
    faithful = (cg is not None and cr is not None and 0.85 <= cg <= 1.10 and 0.95 <= cr <= 1.05)
    if faithful:
        voided.add(stem)
    tag = ''
    if faithful:
        tag = ('  <== LEVEL VERDICT VOID (sheet reproduces its keyed cutout: g %.3f, median %.3f;'
               ' the photo mask carries background)' % (cg, cr))
    elif off < 0.62 and not swallowed:
        tag = '  <== ART MUCH DARKER THAN PHOTO'
    elif off > 1.5 and not swallowed:
        tag = '  <== ART MUCH BRIGHTER THAN PHOTO'
    elif gc is not None and gc < 0.90:
        tag = '  <== genuinely WASHED, after our own grade is removed'
    elif gc is not None and gc > 1.10:
        tag = '  <== genuinely CRUSHED, after our own grade is removed'
    # the ends are a separate axis: they say WHY, and therefore who fixes it
    if faithful:
        tag += '  [ends ratio not read against a mask that is not the animal]'
    elif rlo is not None and not dark:
        if rlo > 1.15 and rhi > 0.92:
            # This tag used to read "[BLACKS LIFTED -> fill light, not this species' art]" and named two
            # constants. That claim was MEASURED FALSE the same night (pilot/bake_light_probe.py): neither
            # light touches the shipped art, and a level-held sweep of the rig that does is non-monotone in
            # R_low. The ratio also sat inside this gate's own 25-unit detection floor. Keep the observation,
            # drop the false owner, and point at the absolute-units section below, which is the honest form.
            tag += '  [bottom end lifted vs the photo - see the units/floor check below, NOT a fill-light fix]'
        elif rhi < 0.88:
            tag += '  [HIGHLIGHTS MUTED -> contrast]'
    elif dark:
        tag += '  [photo bottom too dark for an end ratio - excluded]'
    if gl > 0.10:
        tag += '  (photo mask is %.0f%% glare - unreliable)' % (gl * 100)
    if swallowed:
        # the reference failed, not the art (see GREEN_MIN_FRAC): report what the animal-side
        # pixels say instead of a level verdict measured against the reef inside the mask
        tag += ('  (photo mask is %.0f%% saturated green reef - LEVEL VERDICT VOID, '
                'green-rejected robust %s)' % (gf * 100, '%.3f' % rb_g if rb_g is not None else 'n/a'))
    print('%-20s %7.0f %7.0f %8.2f %7s %7s %7s %7s%s'
          % (stem, pm, sm, rb,
             '%.3f' % g_ if g_ is not None else '-',
             '%.3f' % gc if gc is not None else '-',
             '%.2f' % rlo if rlo is not None else '-',
             '%.2f' % rhi if rhi is not None else '-', tag))
print('\nfleet median robust ratio %.2f - a systematic tone slip moves this together;'
      ' one bad skin shows as an outlier' % med)
medc = medg / g_rig if (medg is not None and g_rig) else medg
if medg is not None:
    print('fleet median gamma %.3f raw' % medg, end='')
    if g_rig:
        print(', our tone chain contributes %.3f of it, so the art itself is %.3f'
              % (g_rig, medc))
        print('  (this is the correction I did not have earlier tonight: the raw median was read as'
              ' "seven of\n   twelve species washed", and it was really the filmic grade the live tank'
              ' applies AGAIN at\n   render time. Judging art on the raw number invites a double'
              ' correction.)')
    else:
        print(' (rig curve unavailable: this is RAW and includes our grade)')
    print('  1.000 corrected = the art has the same dynamic range as the photograph it came from')
    print('  corrected near 0.45 or 2.2 would mean a doubled/missing sRGB encode - ONE pipeline fault')
    washed = [r[0] for r in rows if r[6] is not None and g_rig
              and r[6] / g_rig < 0.90 and r[5] <= 0.10 and r[17] < GREEN_MIN_FRAC and r[0] not in voided]
    crushed = [r[0] for r in rows if r[6] is not None and g_rig
               and r[6] / g_rig > 1.10 and r[5] <= 0.10 and r[17] < GREEN_MIN_FRAC and r[0] not in voided]
    if washed:
        print('genuinely washed (low-glare masks, grade removed): %s' % ', '.join(washed))
    if crushed:
        print('genuinely crushed (low-glare masks, grade removed): %s' % ', '.join(crushed))
    # the ends are a DIFFERENT axis from g and point at a different owner, which is the whole value
    # of measuring them: a lifted floor is a light-rig change, not twelve art edits
    lift = [r for r in rows if r[8] is not None and not r[10]
            and r[8] > 1.15 and r[9] > 0.92 and r[5] <= 0.10 and r[17] < GREEN_MIN_FRAC and r[0] not in voided]
    mute = [r[0] for r in rows if r[8] is not None and not r[10] and r[9] < 0.88 and r[5] <= 0.10 and r[17] < GREEN_MIN_FRAC and r[0] not in voided]
    if lift:
        # A RATIO HAS NO UNITS, and this line used to order a rig change off one. Measured now: the
        # sheet-vs-photo bottom gap is ~15 stored units on parrotfish while this gate's own sensitivity
        # control says it cannot see an additive lift below ~25. So report the magnitude next to the ratio
        # and say plainly when a flag sits inside the instrument's noise floor.
        floor = globals().get('seen') or 25
        print('blacks lifted, highlights intact (low-glare):')
        for r in lift:
            units = r[11] - r[12]
            print('   %-20s R_low %.2f = %+.0f stored units at the bottom (%s the %d-unit detection floor)'
                  % (r[0], r[8], units, 'ABOVE' if units > floor else 'inside', floor))
        real = [r[0] for r in lift if (r[11] - r[12]) > floor]
        if real:
            print('  -> above the floor, so worth acting on: %s' % ', '.join(real))
        # MEASURED 2026-11-10, which RETRACTS the old claim that main.js's bake ambient and water.js's
        # hemisphere raise every fish floor. Neither light touches the shipped art: pilot/swim_film_driver.js
        # REMOVES every scene light and films under its own key 2.6 / cool fill 1.0 / hemi 1.9 into a linear
        # 8-bit RT, which pilot_bake.py then grades. Sweeping THAT hemi from 1.9 to 0 with the mean held moved
        # R_low only 1.150 -> 1.102 -> 1.137 (non-monotone), because on a diffuse fish every light lifts the
        # dark albedo together with the bright albedo. See pilot/bake_light_probe.py. Do not tune light
        # constants for this flag; it is not a light-constant fault.
        print('  -> owner is NOT the light rig (measured): the film driver lights the art, and a level-held')
        print('     sweep of its hemi/key is non-monotone in R_low. See pilot/bake_light_probe.py.')
    if mute:
        print('highlights muted (low-glare): %s' % ', '.join(mute))
    # CLIPPED BLACKS: the third tone axis, invisible to both g and the plateau test. g is a slope across the
    # whole range, and a plateau test looks for STEPS; a clipped region is neither, it is information the
    # grade destroyed, because ACES outputs exactly zero for everything below its black point (~0.0019 linear).
    # The photograph is a valid reference here and not elsewhere: both sides are lit and encoded.
    ink = [r for r in rows if r[13] is not None and r[13] > 0.005 and r[13] > 4.0 * max(r[15], 1e-4)]
    if ink:
        print('BLACKS CLIPPED TO INK - detail the photograph still has, printed as one flat value:')
        for r in sorted(ink, key=lambda x: -x[13]):
            print('   %-20s sheet %.2f%% of body px at absolute zero, its photograph %.2f%%   '
                  '(below 4: sheet %.2f%% vs photo %.2f%%)'
                  % (r[0], 100 * r[13], 100 * r[15], 100 * r[14], 100 * r[16]))
        print('  -> these are DARK-BODED species whose shaded side falls under the tone curve\'s black point;')
        print('     the fish does not need lightening overall (that axis is measured above) - it needs the')
        print('     SHADE side lifted, which is what the hemi ground colour in pilot/swim_film_driver.js does.')
        print('     Price it with pilot/bake_light_probe.py before editing, and re-check this column after.')
    excluded = [r[0] for r in rows if r[8] is not None and r[10]]
    if excluded:
        print('excluded from the ends test, photo bottom too dark to ratio: %s' % ', '.join(excluded))
    if ctrl and not ctrl[0]:
        print('NOTE: gamma control FAILED - the lists above are unvalidated, do not act on them')
elif g_rig:
    print('gamma: not measurable on any species (rig curve still reported: %.3f)' % g_rig)
else:
    print('gamma: not measurable on any species')
# A level verdict on a green-swallowed mask is void (see GREEN_MIN_FRAC), so the hard list judges
# those species on their green-rejected ratio against the green-rejected fleet median - the same
# convention as the annotation, never a mixture of contaminated and corrected numbers.
def _off(r):
    if r[17] >= GREEN_MIN_FRAC:
        return None if r[18] is None else r[18] / med_g
    return r[4] / med
hard = [r for r in rows if _off(r) is not None and (_off(r) > 1.5 or _off(r) < 0.5)]
# V-74 option B: out-of-band species with an md5-matching tone waiver are
# PASS-with-waiver, not FAIL. A pin that no longer matches the sheet bytes
# refuses — the gate goes red until the human re-signs against the new art.
still_hard, waived = [], []
for r in hard:
    st = waiver_status(r[0])
    if st[0] == 'match':
        pin = st[1]
        off = _off(r)
        print('PASS-with-waiver: %s off-median %.3fx md5=%s (%s)'
              % (r[0], off, pin['md5'], pin['reason']))
        waived.append(r[0])
    elif st[0] == 'mismatch':
        pin, got = st[1], st[2]
        print('WAIVER REFUSED: %s sheet md5 %s != pinned %s — tone out-of-band stands as FAIL'
              % (r[0], got, pin['md5']))
        still_hard.append(r)
    else:
        still_hard.append(r)
hard = still_hard
worst = max(abs(o - 1.0) for o in (_off(r) for r in rows) if o is not None)
print('worst deviation from median (robust, trusted references): %.0f%%' % (worst * 100))
if missing:
    print('NO USABLE SOURCE PHOTO (cannot be checked against reality): %s' % ', '.join(missing))
# A fleet-wide encoding fault is the only tone condition that fails the gate, and it is tested on the
# CORRECTED median: the raw median sits at ~0.856 by construction because our own grade is inside it,
# so a raw threshold would either never fire or fire on the whole fleet for the wrong reason.
# Per-species washed/crushed, and a lifted black floor, are deliberately NOT hard failures: a sheet
# is a fish lit by the studio rig inside a tank and a photograph is a fish lit by a flash, so how much
# of the remaining difference is a fault is the human's call from pilot/B-tone-ab-fleet.png.
gamma_bad = (medc is not None and (ctrl and ctrl[0])
             and (medc < 0.55 or medc > 1.8))
if hard:
    print('FAIL: %d species more than 1.5x off the fleet median' % len(hard))
if gamma_bad:
    print('FAIL: fleet median corrected gamma %.3f is an sRGB encode fault, not per-species art' % medc)
if waived and not hard and not gamma_bad:
    print('tone gate PASS (%d waived under md5-pinned V-74 registry)' % len(waived))
sys.exit(1 if (hard or gamma_bad) else 0)
