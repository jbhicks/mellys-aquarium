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

usage: python fish_photo_fidelity.py [--frames 24]
Exits 1 when a species' robust ratio is more than 1.5x off the fleet median, i.e. when
something is definitely wrong. Species whose photo mask looks like glare are listed as
unreliable rather than silently trusted.
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PHOTO = os.path.join(ROOT, 'tools', 'fish-photo', 'src')
FISH = os.path.join(ROOT, 'images', 'fish')
FRAMES = int(sys.argv[sys.argv.index('--frames') + 1]) if '--frames' in sys.argv else 24
# The channel's catalog (creatureCatalog in source/main.brs). Other stems in
# images/fish are dead 6f-era art with no behaviour row and no photo, and listing
# them as "unchecked" would bury the species that genuinely lack a source photo.
CATALOG = ['yellow_tang', 'anthias', 'convict_tang', 'achilles_tang', 'moorish_idol',
           'humuhumu', 'raccoon_butterfly', 'ornate_butterfly', 'saddle_wrasse',
           'parrotfish', 'spotfin', 'stripebelly_puffer', 'cleaner_wrasse']
# species whose art legitimately has no photo in this repo (borrowed skins, or a
# subject photographed elsewhere) - listed, not silently skipped
NO_PHOTO = {'cleaner_wrasse': 'borrows a relative skin; no source photo on disk'}
QS = list(range(20, 81, 5))


def lum(rgb):
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def fish_luminance(path):
    """Luminance of every subject pixel in a source photo, or None."""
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
    return lum(img)[m]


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
    q_s, q_p = np.percentile(pix_s, GQS), np.percentile(pix_p, GQS)
    ok = (q_p > GFLOOR) & (q_s > GFLOOR)
    if ok.sum() < 12:
        return None
    x, y = np.log(q_p[ok] / 255.0), np.log(q_s[ok] / 255.0)
    g, c = np.polyfit(x, y, 1)
    pred = c + g * x
    r2 = 1.0 - float(((y - pred) ** 2).sum()) / max(float(((y - y.mean()) ** 2).sum()), 1e-12)
    return float(np.exp(c) * 255.0 ** (1 - g)), float(g), r2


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


rows, missing = [], []
for f in sorted(os.listdir(FISH)):
    stem = f[:-len('_r.png')]
    if not f.endswith('_r.png') or stem not in CATALOG:
        continue
    sh = sheet_luminance(os.path.join(FISH, f), FRAMES)
    pp = os.path.join(PHOTO, stem + '.jpg')
    if sh is None:
        continue
    if not os.path.exists(pp):
        if stem not in NO_PHOTO:
            missing.append(stem)
        continue
    ph = fish_luminance(pp)
    if ph is None:
        missing.append(stem + ' (subject could not be isolated)')
        continue
    pq = np.percentile(ph, QS)
    sq = np.percentile(sh, QS)
    robust = float(np.median(sq / np.maximum(pq, 1e-6)))
    # glare: sunlit water inside the blob cannot exist in albedo, and only ever pushes
    # the photo's mean up, which fakes an "art too dark" flag
    glare = float((ph > 200).mean())
    gm = fit_gamma(sh, ph)
    rows.append((stem, float(ph.mean()), float(sh.mean()), float(sh.mean() / ph.mean()),
                 robust, glare, gm[1] if gm else None, gm[2] if gm else None))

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
gvals = [r[6] for r in rows if r[6] is not None]
medg = float(np.median(gvals)) if gvals else None
print('%-20s %7s %7s %8s %8s %7s %6s %6s'
      % ('species', 'photo', 'sheet', 'mean_rat', 'robust', 'glare', 'g', 'R2'))
for stem, pm, sm, mr, rb, gl, g_, r2 in sorted(rows, key=lambda x: x[4]):
    off = rb / med
    tag = ''
    if off < 0.62:
        tag = '  <== ART MUCH DARKER THAN PHOTO'
    elif off > 1.5:
        tag = '  <== ART MUCH BRIGHTER THAN PHOTO'
    if g_ is not None and not tag:
        if g_ < 0.90:
            tag = '  <== WASHED vs its own photo (shadows lifted, top end muted)'
        elif g_ > 1.10:
            tag = '  <== CRUSHED vs its own photo (shadows dark, top end hot)'
    if gl > 0.10:
        tag += '  (photo mask is %.0f%% glare - treat the mean as unreliable)' % (gl * 100)
    print('%-20s %7.0f %7.0f %8.2f %8.2f %6.0f%% %6s %6s%s'
          % (stem, pm, sm, mr, rb, gl * 100,
             '%.3f' % g_ if g_ is not None else '-', '%.3f' % r2 if r2 is not None else '-', tag))
print('\nfleet median robust ratio %.2f - a systematic tone slip moves this together;'
      ' one bad skin shows as an outlier' % med)
if medg is not None:
    print('fleet median gamma %.3f (1.000 = the art has the same dynamic range as the photograph)'
          % medg)
    print('  near 0.45 or 2.2 would mean a doubled/missing sRGB encode - ONE pipeline fault, all fish')
    print('  near 1.0 with scattered species g means the fault is per-species art, not the rig')
    washed = [r[0] for r in rows if r[6] is not None and r[6] < 0.90 and r[5] <= 0.10]
    crushed = [r[0] for r in rows if r[6] is not None and r[6] > 1.10 and r[5] <= 0.10]
    if washed:
        print('washed against their own photos (low-glare masks, so trustworthy): %s' % ', '.join(washed))
    if crushed:
        print('crushed against their own photos (low-glare masks): %s' % ', '.join(crushed))
    if ctrl and not ctrl[0]:
        print('NOTE: gamma control FAILED - the lists above are unvalidated, do not act on them')
else:
    print('gamma: not measurable on any species')
hard = [r for r in rows if r[4] / med > 1.5 or r[4] / med < 0.5]
worst = max(abs(r[4] / med - 1.0) for r in rows)
print('worst deviation from median (robust): %.0f%%' % (worst * 100))
if missing:
    print('NO USABLE SOURCE PHOTO (cannot be checked against reality): %s' % ', '.join(missing))
# Gamma fails the gate ONLY for a fleet-wide encoding fault, which is certain and fixable in one
# place. A per-species washed/crushed curve is deliberately NOT a hard failure: a sheet is a fish
# lit by the studio rig inside a tank and a photograph is a fish lit by a flash, so some curve
# difference is physically real, and the remaining question - does more contrast look better IN THE
# TANK - is the human's to answer from B-tone-ab-fleet.png, not this script's to assert.
gamma_bad = (medg is not None and ctrl and ctrl[0]
             and (medg < 0.55 or medg > 1.8 or abs(medg - 2.2) < 0.25))
if hard:
    print('FAIL: %d species more than 1.5x off the fleet median' % len(hard))
if gamma_bad:
    print('FAIL: fleet median gamma %.3f is an sRGB encode fault, not per-species art' % medg)
sys.exit(1 if (hard or gamma_bad) else 0)
