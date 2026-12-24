"""fish_tank_fidelity.py - stage 7: the fish AS THE TANK RENDERS IT, vs its photo.

WHY THIS EXISTS. Stages 1-6 grade the GLB file, the sheet PNG, the zip, and
the sheet's tone vs photo. All of them passed while the LIVE humuhumu swam as
a black shell: the studio material path (rig + ACES + emissive) is downstream
of every artifact those probes can read. Measured 2026-11-10: photo 12.9%
near-black / 5% blue vs tank render 33% / 0.0% - the film curve pushed the
mid-tone blue lattice under the black floor and only bright yellow texels
survived. A fish can be file-perfect and still render dead.

CAPTURE (from the fleet page, any species in view): run pilot/capture_fish.js
in the studio tab - it isolates each fleet species, frames it close, and POSTs
'J-fish-<id>.png' to the shot server (tools/webgl/shot_server.py :8082).

GATE per species (needs tools/webgl/shots/J-fish-<id>.png and the source photo):
  tone   median luminance of the fish interior within a factor of the photo's
  ink    near-black share not grossly above the photo's (the hollow-humu fault:
         ratio > 2.2 AND absolute > 25%)
  colour saturated hue families present in the PHOTO must not vanish from the
         render (blue-in vs blue-out; the collapse of a whole colour family is
         the "hollow/black shell" signature, a slight shift is just grading)
Species without a usable photo (spotfin) or with a broken mask (flagged by
fish_photo_fidelity) SKIP with a note - the photo is the reference, and a
failed reference must not fault the art.

Usage: python fish_tank_fidelity.py [id ...]      (default: all fleet ids)
Exit 0 = every checkable fish consistent with its photo. 1 = at least one fault.
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
SHOTS = os.path.join(ROOT, 'tools', 'webgl', 'shots')
PHOTO_DIR = os.path.join(ROOT, 'tools', 'fish-photo', 'src')
TANK_BG = np.array([10, 74, 110])

# fleet spec.id -> photo file stem (parrotfish sheet uses its own name, etc.)
PHOTO_FOR = {
    'yellow': 'yellow_tang', 'convict': 'convict_tang', 'achilles': 'achilles_tang',
    'humuhumu': 'humuhumu', 'parrot': 'parrotfish',
    # the fleet's 'butterfly' is the copperband sculpt WEARING THE ORNATE skin
    # (stage-7 EXCESS caught the old raccoon mapping: render 39% blue vs
    # raccoon photo 0.2%) - so grade it against the ornate photo. Identity
    # of the sculpt itself remains an open art question (GATES.md).
    'butterfly': 'ornate_butterfly',
    'moorish': 'moorish_idol', 'cleaner': 'cleaner_wrasse', 'saddle': 'saddle_wrasse',
    # 2026-11-12: raccoon was NEVER in this table - stage 7 printed "no photo OK"
    # for a render with 0.0% dark ink. A missing row is a blind gate, not a pass.
    'raccoon': 'raccoon_butterfly',
    'puffer': 'stripebelly_puffer', 'anthias': 'anthias', 'ornate': 'ornate_butterfly',
    # spotfin ref lineage: NOAA PD rejected by measurement (mask = reef sprawl,
    # fill 0.38); Cuba/Animalandia GPL adopted 2026-11-11, then rejected by its
    # own pigment 2026-11-14 (v0.25.24 round: torso sat 0.165, 0% orange - a
    # washed-out individual is what the old art faithfully shipped); adopted the
    # normally-pigmented CC BY 4.0 Jacobson-325 photo (CREDITS.md lineage).
    'spotfin': 'spotfin_butterflyfish_jacobson',
}


def bands(px):
    r, g, b = px[:, 0], px[:, 1], px[:, 2]
    mx, mn = px.max(-1), px.min(-1)
    chroma = mx - mn
    hue = np.degrees(np.arctan2(1.732 * (g - b), 2 * r - g - b + 1e-9)) % 360
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return dict(
        medlum=float(np.median(lum)),
        dark=float((lum < 28).mean()),
        blue=float(((hue > 180) & (hue <= 260) & (chroma > 40)).mean()),
        # ORANGE (15-45) is its own family because the fleet has black-and-orange
        # species (achilles): graded with the yellow band they read 0% vs 0% and
        # the gate stays blind (measured 2026-11-11: achilles is ~12% orange in
        # every honest source - skin 9.5%, sheet 14%, photo ~12% of lit px).
        orange=float(((hue > 15) & (hue <= 45) & (chroma > 40) & (lum >= 28)).mean()),
        yellow=float(((hue > 40) & (hue <= 70) & (chroma > 40) & (lum >= 28)).mean()),
        greenish=float(((hue > 70) & (hue <= 180) & (chroma > 40)).mean()),
        red=float(((hue < 40) | (hue > 310)).astype(float).__mul__(chroma > 40).mean()),
    )


def photo_pixels(stem, fidelity_ns):
    path = os.path.join(PHOTO_DIR, stem + '.jpg')
    if not os.path.exists(path) or fidelity_ns is None:
        return None
    try:
        px = fidelity_ns['photo_subject'](path)
        if px is None or len(px) < 500:
            return None
        px = px[~fidelity_ns['green_pixels'](px)]
        return px if len(px) > 500 else None
    except Exception:
        return None


def load_fidelity():
    """Import fish_photo_fidelity for its photo mask (one mask law, one file),
    swallowing its module-level report + sys.exit."""
    import contextlib
    import io
    ns = {'__name__': 'fpf', '__file__': os.path.join(HERE, 'fish_photo_fidelity.py')}
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            exec(compile(open(ns['__file__']).read(), 'fish_photo_fidelity.py', 'exec'), ns)
        except SystemExit:
            pass
    return ns


def fish_pixels(name):
    path = os.path.join(SHOTS, name + '.png')
    if not os.path.exists(path):
        return None
    a = np.asarray(Image.open(path).convert('RGB')).astype(float)
    sil_path = os.path.join(SHOTS, name + '-sil.png')
    if os.path.exists(sil_path):
        # pose-exact silhouette companion (capture_fish.js, renderer.overrideMaterial
        # white, same freeze+camera). The color-difference mask below is LUMINANCE-
        # COUPLED: on a dark render the fish's own near-black texels sit ~94 from the
        # water colour at threshold 90 - borderline, so the mask eats or spares the
        # ink (moorish read 44% ink and x2.27/0% on the SAME frozen fish, 2026-11-11).
        # The white painted frame masks the fish by SHAPE only.
        s = np.asarray(Image.open(sil_path).convert('RGB')).astype(float)
        # Measure the frame's own flat border background rather than assuming the
        # legacy pre-V-09 dark TANK_BG constant (which diverges by >190 RGB from
        # the current bright studio water colour on freshly-captured J-fish shots).
        border = np.concatenate([s[0, :], s[-1, :], s[:, 0], s[:, -1]], axis=0)
        bg = np.median(border, axis=0)
        fg = np.sqrt(((s - bg) ** 2).sum(-1)) > 60
    else:
        fg = np.sqrt(((a - TANK_BG) ** 2).sum(-1)) > 90
    lab, k = ndimage.label(fg)
    if not k:
        return None
    sizes = ndimage.sum(fg, lab, range(1, k + 1))
    big = int(np.argmax(sizes)) + 1
    blob = lab == big
    if blob.sum() < 3000:
        return 'too-small:%d' % int(blob.sum())
    inner = ndimage.binary_erosion(blob, iterations=6)
    return a[inner]


def main():
    ids = [a for a in sys.argv[1:] if not a.startswith('--')] or sorted(PHOTO_FOR)
    # accept species stems (parrotfish) as well as fleet spec.ids (parrot)
    alias = {v: k for k, v in PHOTO_FOR.items() if v}
    ids = [alias.get(i, i) for i in ids]
    # FISH-ART-06 A/B: --sfx=tag grades J-fish-<id>-tag.png captures (live-law
    # rung frames made by capture_fish.js __stage7Live) instead of the
    # promoted default shots.
    sfx = next((a.split('=', 2)[1] for a in sys.argv[1:] if a.startswith('--sfx=')), '')
    fid = load_fidelity()
    hard = 0
    print('%-10s %-42s %-42s %s' % ('species', 'TANK RENDER lum/dk/bl/or/yl', 'PHOTO lum/dk/bl/or/yl', 'verdict'))
    for fid_name in ids:
        stem = PHOTO_FOR.get(fid_name, fid_name)
        px = fish_pixels('J-fish-' + fid_name + (('-' + sfx) if sfx else ''))
        if px is None:
            print('%-10s NO SHOT (run capture_fish.js on the studio page)' % fid_name)
            hard += 1
            continue
        if isinstance(px, str):
            print('%-10s shot fish too small (%s) - check capture framing' % (fid_name, px))
            hard += 1
            continue
        rb = bands(px)
        ppx = photo_pixels(stem, fid) if stem else None
        pb = bands(ppx) if ppx is not None else None
        fmt = lambda b: '%4.0f %5.1f%% %5.1f%% %5.1f%% %5.1f%%' % (
            b['medlum'], 100 * b['dark'], 100 * b['blue'], 100 * b['orange'], 100 * b['yellow'])
        fmt_ph = 'no photo' if pb is None else fmt(pb)
        # reference validity (same law as fish_photo_fidelity's "photo bottom too
        # dark to ratio" + glare excludes): a mask dominated by black water or a
        # median that is black water, proves nothing about the art. A VOID photo
        # removes the HUE-FAMILY tests only; tone still grades vs the sheet.
        photo_void = pb is not None and (pb['dark'] > 0.40 or pb['medlum'] < 45)
        fails = []
        # TONE is graded against the SHIPPED SHEET (stage 6 already certifies
        # sheet-vs-photo by robust percentile ratio - a raw photo median from a
        # backlit photo, moorish 61 vs its sheet 100, would fault correct art).
        sheet_path = None
        for cand in (stem, fid_name):
            if cand:
                q = os.path.join(ROOT, 'images', 'fish', cand + '_r.png')
                if os.path.exists(q):
                    sheet_path = q
                    break
        if sheet_path:
            sa = np.asarray(Image.open(sheet_path).convert('RGBA')).astype(float)
            sb = bands(sa[:, :, :3][sa[:, :, 3] > 200])
            sratio = rb['medlum'] / max(1.0, sb['medlum'])
            if not 0.55 < sratio < 1.8:
                fails.append('tone vs sheet off: render %d vs sheet %d (x%.2f)' % (
                    rb['medlum'], sb['medlum'], sratio))
            if rb['dark'] > max(0.25, 2.2 * sb['dark']):
                fails.append('hollow-ink: render %.0f%% near-black vs sheet %.0f%%' % (100 * rb['dark'], 100 * sb['dark']))
        elif pb is not None and not photo_void:
            ratio = rb['medlum'] / max(1.0, pb['medlum'])
            if not 0.5 < ratio < 1.9:
                fails.append('tone off (render %d vs photo %d, x%.2f) [no sheet]' % (rb['medlum'], pb['medlum'], ratio))
        # HUE FAMILIES, both directions, against the valid photo — or against
        # the SHEET when there is none or it is void (spotfin swam achromatic
        # grey through a photo-only gate: nothing to collapse against -> wrong
        # OK). COLLAPSE = a family the reference has vanishes (hollow-humu);
        # EXCESS = the render is dominated by a family the reference barely
        # has: the IMPOSTOR signature (convict and achilles both swam as plain
        # yellow tangs — 98% yellow vs 21%/0% refs — through every file gate).
        ref = pb if (pb is not None and not photo_void) else (sb if sheet_path else None)
        if ref is not None:
            # the medlum floor guards COLLAPSE only (black references cannot
            # prove a family "should" be there); EXCESS is a render-side
            # domination over ANY low family share and must fire against dark
            # references too - the impostor painted over a black fish.
            for fam in ('blue', 'orange', 'yellow', 'greenish'):
                if ref['medlum'] >= 55 and ref[fam] > 0.04 and rb[fam] < 0.20 * ref[fam]:
                    fails.append('colour collapse %s: ref %.1f%% -> render %.1f%%' % (fam, 100 * ref[fam], 100 * rb[fam]))
                if ref[fam] < 0.05 and rb[fam] > 0.35:
                    fails.append('colour EXCESS %s (impostor?): ref %.1f%% -> render %.1f%%' % (fam, 100 * ref[fam], 100 * rb[fam]))
        verdict = 'OK' if not fails else 'FAIL: ' + '; '.join(fails)
        if photo_void:
            verdict = 'REFERENCE VOID (photo mask black-dominant; tone-only) -> ' + verdict
        print('%-10s %-42s %-42s %s' % (fid_name, fmt(rb), fmt_ph, verdict))
        hard += len(fails)
    print('\ntank fidelity gate:', 'OK' if hard == 0 else 'FAILED (%d)' % hard)
    sys.exit(1 if hard else 0)


if __name__ == '__main__':
    main()
