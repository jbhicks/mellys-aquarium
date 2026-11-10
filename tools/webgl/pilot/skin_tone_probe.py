"""Is each species' SKIN TEXTURE faithful to its own photograph, before any light or tone chain?

WHY THIS EXISTS. `skin_vs_lit_probe.py` can say whether the shipped LOOK reproduces the rig, and it does that well
(both its controls pass). But its albedo column is the texture pushed through three's linear decode AND our ACES
grade, so it is chain-distorted by an amount that depends on each distribution - yellow_tang reads albedo 0.608,
raccoon 1.851, and neither number is the skin's own tone. This file removes the chain entirely: it reads the
texture PNG the exporter wrote and fits it against the same photograph the fleet gate uses, with the gate's own
`fit_gamma`. Same math, same percentile ladder, no renderer, no grade, no browser.

WHAT IT CAN AND CANNOT SETTLE. A skin is UNLIT: it is a flat pattern, so it legitimately holds less dynamic range
than a flash-lit photograph. So the ABSOLUTE slope is not a target and is never called a defect here. What IS
meaningful is a species sitting far from the REST OF THE FLEET on the same pipeline: if eleven skins cluster and
one is 40% away, something species-specific happened in `prep_fish_skin.py` / the loft projection for that fish,
and that is a root cause rather than a look. This file therefore prints the fleet spread and marks outliers from
the median, and it refuses to call any single number broken.

It also prints the ink census on the same pixels: the fleet's Lanczos-ringing investigation proved stored blacks
are a resampler artifact, so near-black TEXELS are a different animal - a skin authored with a mass of zero pixels
cannot be rescued by lighting, and the raccoon's lit render showed exactly the shadow structure such a mass makes.

THE ACTUAL QUESTION, ANSWERED IN THE SECOND HALF. Every species is lit by the SAME rig and graded by the SAME
chain, so if the shipped sheets still disagree with their photographs, the disagreement was authored upstream -
in the skin. The test is therefore a CORRELATION, not a threshold: does a species' skin g predict its shipped
sheet's corrected g? Strong correlation => the repair belongs in prep_fish_skin.py, per species, and a fleet
re-film would change nothing (the rig is exonerated by its own controls). Weak correlation => the skin is
innocent and the sheets' spread comes from what happens after the texture. Guessing this wrong costs either
eleven skin re-bakes or a fleet re-film, so it is measured here rather than argued.

usage: skin_tone_probe.py
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bake_light_probe import ROOT, load_gate   # noqa: E402  one implementation of the math
from skin_vs_lit_probe import rig_g            # noqa: E402  the SAME rig gamma the fleet gate divides by
from resample_g_cost import FILM_TAG, negative_g   # noqa: E402  capture-resolution g, free of resample cost

G = load_gate(os.path.join(HERE, 'fish_photo_fidelity.py'))
SKINS = os.path.join(ROOT, 'tools', 'fish-3d', 'build', 'skins')
PHOTO = os.path.join(ROOT, 'tools', 'fish-photo', 'src')
CATALOG = ['yellow_tang', 'convict_tang', 'achilles_tang', 'anthias', 'moorish_idol', 'humuhumu',
           'raccoon_butterfly', 'ornate_butterfly', 'saddle_wrasse', 'parrotfish', 'stripebelly_puffer']


def skin_luminance(path):
    """Luminance of every texel the exporter actually wrote (alpha-bearing, or all if no alpha)."""
    a = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32)
    m = a[..., 3] > 0 if a[..., 3].min() < 250 else np.ones(a.shape[:2], bool)
    if m.sum() < 4096:
        return None
    return G['lum'](a[..., :3])[m]


def main():
    print('Skin TEXTURE vs its own photograph. No lights, no ACES, no resampler: this is what the exporter wrote.')
    print('An unlit texture SHOULD hold less range than a flash-lit photo, so the fleet SPREAD is the finding,')
    print('never one species absolute value. Outlier = |log slope| distance from the fleet median.\n')
    rows, photos = [], {}
    for stem in CATALOG:
        sp = os.path.join(SKINS, stem + '_skin.png')
        pp = os.path.join(PHOTO, stem + '.jpg')
        if not os.path.exists(sp):
            rows.append((stem, None, None, None, None, 'no skin PNG (fishcore-era art)'))
            continue
        if not os.path.exists(pp):
            rows.append((stem, None, None, None, None, 'no source photo'))
            continue
        sk, photo = skin_luminance(sp), G['fish_luminance'](pp)
        if sk is None or photo is None:
            rows.append((stem, None, None, None, None, 'unreadable'))
            continue
        photos[stem] = photo
        r = G['fit_gamma'](sk, photo)
        if not r:
            rows.append((stem, None, None, None, None, 'not fittable'))
            continue
        A, g, r2 = r
        ink = float((sk < 1.0).sum() / sk.size)
        rows.append((stem, g, A, ink, sk.size, 'r2 %.3f' % r2))
    ok = [r for r in rows if r[1]]
    med = float(np.median([r[1] for r in ok]))
    print('%-19s %8s %9s %9s %8s  %s' % ('species', 'g raw', 'A (level)', 'ink<1', 'texels', 'note'))
    for stem, g, A, ink, n, note in rows:
        if not g:
            print('%-19s %8s %9s %9s %8s  %s' % (stem, '   -   ', '    -    ', '    -    ', '    -   ', note))
            continue
        far = abs(np.log(g / med))
        flag = '  <== FARTHEST FROM THE FLEET' if far == max(abs(np.log(r[1] / med)) for r in ok) else ''
        print('%-19s %8.3f %9.2f %8.2f%% %8s  %+.2f from median %s'
              % (stem, g, A, 100 * ink, '{:,}'.format(n), np.log(g / med), note + flag))
    print('\nfleet median skin g %.3f  spread %.3f - %.3f' % (med, min(r[1] for r in ok), max(r[1] for r in ok)))
    print('Skin g is NOT the target - an unlit texture vs a lit photo has no expected value. Read the SPREAD:')
    print('a species alone at one end of a tight pack points at the skin bake, not at the fish.')

    # ---- THE ACTUAL QUESTION: does the skin PREDICT the shipped look? -------------------------------
    # Both columns are the FLEET GATE'S OWN g, fitted by the same fit_gamma on the same quantile ladder and
    # divided by the same rig-chain gamma, so they are comparable with each other and with fish_photo_fidelity.
    # The film column prefers the film NEGATIVES at capture resolution, because pilot_bake.downscale lowers g by
    # an amount that tracks cell width (priced by resample_g_cost.py): scoring a capture-resolution skin against
    # a resampled sheet would report a resolution step and call it an artwork. The shipped sheet is printed as
    # the end of the chain, never as the gate.
    st = G['tone_settings']()
    if st is None:
        print('\ncannot read the tone chain from main.js - nothing can be grade-corrected, so NO attribution.')
        return 1
    mode, exposure = st
    g_rig = rig_g(mode, exposure)
    print('\n--- does the SKIN predict the SHIPPED g? (both corrected by the rig chain, g %.3f) ---' % g_rig)
    print('%-19s %8s %8s %8s  %-10s %s' % ('species', 'skin g', 'film g', 'sheet g', 'source', 'log ratio'))
    pts = []
    for stem, g_skin, _a, _i, _n, _note in rows:
        photo = photos.get(stem)
        if not g_skin or photo is None:
            continue
        g_film, src = None, 'no film g'
        tag = FILM_TAG.get(stem)
        if tag:
            got = negative_g(stem, 'B-pilot-%s-f' % tag, photo, g_rig)
            if got:
                g_film, src = got[0], 'negatives'
        sheet = G['sheet_luminance'](os.path.join(ROOT, 'images', 'fish', stem + '_r.png'), 24)
        g_sheet = None
        if sheet is not None:
            fit = G['fit_gamma'](sheet, photo)
            if fit:
                g_sheet = fit[1] / g_rig
        if g_film is None and g_sheet:
            g_film, src = g_sheet, 'sheet*'          # resampled: context, and it biases g DOWNWARD
        if not g_film:
            print('%-19s %8.3f %8s %8s  %s' % (stem, g_skin, '   -   ',
                                               '%.3f' % g_sheet if g_sheet else '   -   ', src))
            continue
        pts.append((np.log(g_skin), np.log(g_film)))
        print('%-19s %8.3f %8.3f %8.3f  %-10s %+.2f'
              % (stem, g_skin, g_film, g_sheet if g_sheet else float('nan'), src, np.log(g_film / g_skin)))
    if len(pts) < 6:
        print('\nonly %d species carry both columns - too few to correlate, so this file names NO owner.'
              % len(pts))
        return 1
    xs, ys = np.array(pts).T
    corr = float(np.corrcoef(xs, ys)[0, 1])
    print('\ncorrelation over %d species: r %+.3f (r2 %.2f), log-log slope %.2f'
          % (len(pts), corr, corr * corr, np.polyfit(xs, ys, 1)[0]))
    if abs(corr) > 0.70:
        print('STRONG - the spread is already in the authored texture, and the rig is exonerated by its own')
        print('controls (both passes reproduced the negatives). A fleet re-film would reproduce the spread.')
        print('The repair belongs PER SPECIES in tools/fish-3d/prep_fish_skin.py, then re-film those species.')
    elif abs(corr) < 0.35:
        print('WEAK - the skin does not predict the shipped look, so the spread is created AFTER the texture:')
        print('in the rig, or in how it lights each shape. A skin re-bake would not move the fleet.')
    else:
        print('AMBIGUOUS at r %+.2f - the skin explains part of it, not all. Name NO owner; measure more species'
              % corr)
        print('or the film column at more phases before deciding between eleven re-bakes and a fleet re-film.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
