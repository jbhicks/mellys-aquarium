"""What does the baker's downscale cost in g? Measured on the surviving pre-resample negatives.

WHY THIS EXISTS. pilot/skin_vs_lit_probe.py re-renders a fish at CAPTURE resolution and compares it with the
shipped sheet, which has been through pilot_bake.py's premultiplied-Lanczos downscale to ~110-150 px cells. Two
species failed that control by an IDENTICAL 0.077 in g, and an identical offset on different fish is the
signature of a pipeline step, not of art. Phase-count was ruled out first (lit mean 152.76 -> 152.77 from 3 to
24 phases), so the resample is the remaining candidate: averaging neighbouring pixels flattens local contrast,
and g is a log-log slope over the whole tone range, so a contrast-flattening step must pull g down.

If that is what this is, the fix is NOT to widen the tolerance until the control passes - that would be
tuning an instrument to agree with a desired answer, the exact mistake made earlier tonight with a unitless
ratio that cleared a threshold its absolute magnitude could not support. The fix is to measure the offset and
compare like with like: grade the NEGATIVE at capture resolution and again at the sheet's cell width, with the
baker's OWN aces_then_srgb and downscale imported below (never re-implemented, so there is one grade in the
repo), and quote the g difference between those two as the cost of the resample.

Then the probe's control is judged against the sheet-equivalent measurement, not against a full-res one.

usage: resample_g_cost.py <species>=<shot prefix> [...]     e.g. parrotfish=B-pilot-parrot-f
"""
import importlib.util
import io
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bake_light_probe import ROOT, load_gate  # noqa: E402

BAKE = os.path.join(ROOT, 'tools', 'webgl', 'pilot_bake.py')
SHOTS = os.path.join(ROOT, 'tools', 'webgl', 'shots')
FISH = os.path.join(ROOT, 'images', 'fish')
PHOTO = os.path.join(ROOT, 'tools', 'fish-photo', 'src')
# art stem -> the tag the film driver POSTed under (B-pilot-<tag>-f<N>). Read off the negatives that are on
# disk, not guessed: an unmapped species must announce itself rather than be silently compared to nothing.
FILM_TAG = {'yellow_tang': 'yellow', 'anthias': 'anthias', 'convict_tang': 'convict',
           'achilles_tang': 'achilles', 'moorish_idol': 'moorish', 'humuhumu': 'humuhumu',
           'raccoon_butterfly': 'raccoon', 'ornate_butterfly': 'ornate', 'saddle_wrasse': 'saddle',
           'parrotfish': 'parrot', 'spotfin': 'spotfin', 'stripebelly_puffer': 'puffer'}


def load_baker(path):
    """Import pilot_bake.py for its grade + downscale. Its module level is docstring + imports + constants +
    function defs, with the work behind `if __name__ == '__main__'`, so importing it is safe and guarantees
    the resample being priced is byte-for-byte the one that made the shipped art."""
    spec = importlib.util.spec_from_file_location('pilot_bake', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for fn in ('aces_then_srgb', 'downscale'):
        if not hasattr(mod, fn):
            raise SystemExit('pilot_bake.py has no %s - instrument changed shape' % fn)
    return mod


B = load_baker(BAKE)
G = load_gate(os.path.join(HERE, 'fish_photo_fidelity.py'))


def graded_lum(png_path, cell_w=None):
    """Rec.709 luminance of the body pixels of one linear negative, after the baker's grade, optionally
    resampled to cell_w exactly as the production bake does. Alpha>=250 keeps the same body mask as the gate."""
    im = Image.open(png_path).convert('RGBA')
    a = np.asarray(im).astype(np.float64) / 255.0
    rgb = B.aces_then_srgb(a[..., :3])                      # linear -> display-referred, the baker's own curve
    out = Image.fromarray((np.dstack([rgb, a[..., 3]]) * 255 + 0.5).astype('uint8'), 'RGBA')
    if cell_w:
        out = B.downscale(out, cell_w)
    b = np.asarray(out).astype(np.float64)
    m = b[..., 3] >= 250
    if m.sum() < 200:
        return None
    return G['lum'](b[..., :3])[m]


def sheet_cell_w(stem):
    """The shipped sheet's own cell width, read from the file rather than assumed: 24 frames is what the
    re-film commit says and what the gate slices at, but the number that matters is pixels per cell."""
    p = os.path.join(FISH, stem + '_r.png')
    if not os.path.exists(p):
        return None
    w = Image.open(p).size[0]
    return (w // 24, p)


def negative_lum(stem, prefix, want=3):
    """Luminance pool from the film driver's OWN negatives, graded and left at CAPTURE resolution.

    This is the reference the probe's rig control must use. The shipped sheet cannot be that reference: it has
    been through pilot_bake.downscale, which measurably lowers g (-0.05 to -0.27 across four species, always in
    the same direction) because averaging neighbours flattens local contrast, and the size of that shift varies
    with each species' cell width. Judging a capture-resolution render against a resampled sheet therefore mixes
    rig error with resolution error and cannot say which one it found. The negatives are the same film path, the
    same rig and the same resolution as the probe, so any difference left between them IS the rig.
    """
    frames = [os.path.join(SHOTS, prefix + '%d.png' % k) for k in range(24)]
    frames = [f for f in frames if os.path.exists(f)][:want]
    pool = [x for x in (graded_lum(f, None) for f in frames) if x is not None]
    if not pool:
        return None
    return np.concatenate(pool)


def negative_g(stem, prefix, photo, g_rig, want=3):
    """Corrected g of the capture-resolution negatives, or None if there is nothing to compare against."""
    lum = negative_lum(stem, prefix, want)
    if lum is None:
        return None
    r = G['fit_gamma'](lum, photo)
    return None if not r else (r[1] / g_rig, lum.size)



def main(specs):
    st = G['tone_settings']()
    if st is None:
        raise SystemExit('cannot read the tone chain from main.js')
    mode, exposure = st
    lin = np.linspace(0.004, 1.0, 4000)
    plain = G['srgb_encode'](lin) * 255.0
    g_rig = G['fit_gamma'](G['grade'](plain, mode, exposure), plain)[1]
    print('grade: %s @ %.2f, contributing g %.3f; frames pooled per measurement 3' % (mode, exposure, g_rig))
    print('the two columns differ by ONE step: pilot_bake.downscale to the shipped cell width\n')
    tot = []
    for s in specs:
        stem, prefix = s.split('=', 1)
        frames = [os.path.join(SHOTS, prefix + '%d.png' % k) for k in range(12)]
        frames = [f for f in frames if os.path.exists(f)]
        if len(frames) < 3:
            print('%-20s only %d negatives on disk - skipped' % (stem, len(frames)))
            continue
        cw, sheet = sheet_cell_w(stem)
        if not cw:
            print('%-20s no shipped sheet - skipped' % stem)
            continue
        pp = os.path.join(PHOTO, stem + '.jpg')
        if not os.path.exists(pp):
            print('%-20s no source photo - skipped' % stem)
            continue
        photo = G['fish_luminance'](pp)
        if photo is None:
            print('%-20s photo subject could not be isolated - skipped' % stem)
            continue
        take = frames[:3]
        full, res = [], []
        for f in take:
            a = graded_lum(f, None)
            b = graded_lum(f, cw)
            if a is not None and b is not None:
                full.append(a)
                res.append(b)
        if not full:
            print('%-20s nothing measurable in the negatives' % stem)
            continue
        pf = np.concatenate(full)
        pr = np.concatenate(res)
        r_full = G['fit_gamma'](pf, photo)
        r_res = G['fit_gamma'](pr, photo)
        if not (r_full and r_res):
            print('%-20s not fittable' % stem)
            continue
        gf, gr = r_full[1] / g_rig, r_res[1] / g_rig
        # the shipped sheet itself, through the gate's own reader, as the far end of the chain
        r_sheet = G['fit_gamma'](G['sheet_luminance'](sheet, 24), photo)
        gs = r_sheet[1] / g_rig if r_sheet else None
        print('%-20s cell %3d px   g full-res %.3f  ->  g after baker downscale %.3f   delta %+.3f   '
              '(shipped sheet reads %.3f)' % (stem, cw, gf, gr, gr - gf, gs if gs else float('nan')))
        tot.append(gr - gf)
    if tot:
        t = np.array(tot)
        print('\nresample cost in g: mean %+.3f, spread %+.3f..%+.3f over %d species'
              % (t.mean(), t.min(), t.max(), len(t)))
        print('-> if this is the size of the control mismatch, the mismatch is the DOWNSCALE, not the'
              ' rig: compare the probe against a resampled reference, never against raw capture-res pixels.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
