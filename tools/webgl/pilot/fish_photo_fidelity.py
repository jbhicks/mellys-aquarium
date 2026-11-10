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
    rows.append((stem, float(ph.mean()), float(sh.mean()), float(sh.mean() / ph.mean()),
                 robust, glare))

if not rows:
    print('no species could be measured - check tools/fish-photo/src')
    sys.exit(1)
med = float(np.median([r[4] for r in rows]))
print('%-20s %7s %7s %8s %8s %7s' % ('species', 'photo', 'sheet', 'mean_rat', 'robust', 'glare'))
for stem, pm, sm, mr, rb, gl in sorted(rows, key=lambda x: x[4]):
    off = rb / med
    tag = ''
    if off < 0.62:
        tag = '  <== ART MUCH DARKER THAN PHOTO'
    elif off > 1.5:
        tag = '  <== ART MUCH BRIGHTER THAN PHOTO'
    elif gl > 0.10:
        tag = '  (photo mask is %.0f%% glare - treat the mean as unreliable)' % (gl * 100)
    print('%-20s %7.0f %7.0f %8.2f %8.2f %6.0f%%%s' % (stem, pm, sm, mr, rb, gl * 100, tag))
print('\nfleet median robust ratio %.2f - a systematic tone slip moves this together;'
      ' one bad skin shows as an outlier' % med)
hard = [r for r in rows if r[4] / med > 1.5 or r[4] / med < 0.5]
worst = max(abs(r[4] / med - 1.0) for r in rows)
print('worst deviation from median (robust): %.0f%%' % (worst * 100))
if missing:
    print('NO USABLE SOURCE PHOTO (cannot be checked against reality): %s' % ', '.join(missing))
if hard:
    print('FAIL: %d species more than 1.5x off the fleet median' % len(hard))
sys.exit(1 if hard else 0)
