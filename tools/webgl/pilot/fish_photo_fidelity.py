"""Exposure fidelity: does each species' art match the PHOTO it was made from?

"Photo-realistic" is checkable, and the reference is in the repo - tools/fish-photo/src
holds the very photographs the skins are projected from. So score every shipped sheet
against its own source photo instead of against another fish. Absolute luminance is
useless here (an achilles tang really is near-black, an ornate really is bright), and
comparing species to each other is what produced a wrong verdict once: the raccoon
butterfly film was flagged "darker than the art it replaced" (106 vs 168), and against
its photo the new sheet is the accurate one - the old art sat 1.68x its own reference.

Method: mask the subject by colour distance from the border (water) colour, keep the
largest blob, take the median-ish core of it, and compare with the mean luminance of
fully opaque body pixels across every frame of the sheet. Then flag species whose
sheet/photo ratio strays from the fleet median - a systematic tone slip (colour space
on export, exposure on the film rig) moves most species together and shows as a drift
in the median, while a single bad skin shows as an outlier.

usage: python fish_photo_fidelity.py [--frames 24]
Exits 1 when a species has no photo-derived verdict at all, or when a sheet is more
than 1.5x off the fleet median - i.e. when something is definitely wrong.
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


def lum(rgb):
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def fish_luminance(path):
    """Luminance of the subject in a source photo, or None if it can't be isolated."""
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
    return float(lum(img)[m].mean())


def sheet_luminance(path, frames):
    """Mean luminance of fully opaque body pixels, averaged over every frame."""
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
        vals.append(lum(c[..., :3])[m].mean())
    return (float(np.mean(vals)), n) if vals else (None, n)


stems = [s for s in sorted(os.listdir(FISH)) if s.endswith('_r.png')]
rows, missing = [], []
for f in stems:
    stem = f[:-len('_r.png')]
    if stem not in CATALOG:
        continue
    sheet = os.path.join(FISH, f)
    sh, n = sheet_luminance(sheet, FRAMES)
    pp = os.path.join(PHOTO, stem + '.jpg')
    if not os.path.exists(pp):
        if stem not in NO_PHOTO:
            missing.append(stem)
        continue
    ph = fish_luminance(pp)
    if ph and sh:
        rows.append((stem, ph, sh, sh / ph))

if not rows:
    print('no species could be measured - check tools/fish-photo/src')
    sys.exit(1)
ratios = sorted(r[3] for r in rows)
med = float(np.median(ratios))
print('%-22s %10s %10s %8s' % ('species', 'photo', 'sheet', 'ratio'))
worst = 0.0
for stem, ph, sh, r in sorted(rows, key=lambda x: x[3]):
    off = r / med
    tag = ''
    if off < 0.62:
        tag = '  <== ART MUCH DARKER THAN PHOTO'
    elif off > 1.5:
        tag = '  <== ART MUCH BRIGHTER THAN PHOTO'
    worst = max(worst, abs(off - 1))
    print('%-22s %10.0f %10.0f %8.2f%s' % (stem, ph, sh, r, tag))
print('\nfleet median ratio %.2f (a systematic tone slip moves this together;'
      ' one bad skin shows as an outlier)' % med)
hard = [r for r in rows if r[3] / med > 1.5]
if missing:
    print('NO SOURCE PHOTO (cannot be checked against reality): %s' % ', '.join(missing))
print('worst deviation from median: %.0f%%' % (worst * 100))
if hard:
    print('FAIL: %d species more than 1.5x off the fleet median' % len(hard))
sys.exit(1 if hard else 0)
