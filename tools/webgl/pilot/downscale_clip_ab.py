"""Which property of the baker's downscale prints the shipped sheets' black pixels?

WHERE THE INVESTIGATION STANDS. pilot/clip_rim_probe.py established the fault's owner without a browser: the master
strip (graded, capture resolution) reads 0.34% of convict_tang's body at absolute zero and the shipped sheet built
from it reads 2.96% - an 8.8x, produced by ONE pipeline step, pilot_bake.downscale. The same 0.34% was measured
independently by a re-render of the film rig on the page, so the rig and the tone chain are exonerated twice over,
by two different instruments that agree to two decimal places. achilles_tang shows x14.7 (0.12% -> 1.83%). Species
with bright bodies show nothing at all (parrotfish 0.00% both sides), which is the signature of a mechanism whose
damage depends on how little headroom the pixel has: a bright edge rings down to 30, a dark one rings to 0.

IT IS NOT THE SILHOUETTE RIM. The zeros sit through the body, not on its outline. The outline reading was itself
scale-confounded (a shipped cell is 11px deep against the master's 92px) and is re-tested here per-cell against
each file's own depth. What is left is RINGING: Lanczos is a sharpening filter with NEGATIVE LOBES, so wherever a
dark region meets a bright one - inside the fish, at the edge of a pigment band - the output may undershoot below
the darkest source pixel in that footprint. In 8-bit that undershoot has one destination: zero. ACES has already
spent its black point upstream, so zero is where the detail goes to die.

THE TEST, THEREFORE, IS A KERNEL TEST, and it can be run by construction rather than inferred. Three resamples of
the SAME master cells, differing only in how the filter behaves outside [min,max] of its own footprint:
  lanczos  the shipped path. Negative lobes available. Must REPRODUCE the sheet's clip, else this file is not the
           code that made the art and nothing below it means anything.
  box      pure area average, non-negative kernel. No overshoot or undershoot is possible, so if the zeros are
           ringing they must disappear. This is the discriminator, not a candidate fix: it costs sharpness.
  clamped  Lanczos kept for its edge response, output forced back inside the per-footprint min/max of the opaque
           source pixels that actually contributed to it. Sharp where the source was sharp, impossible to invent
           a tone the negative never contained.
If clamped lands near box, the artifact is ringing, and the fix is one function in pilot_bake.py and a re-bake of
the two affected species - not twelve skin edits and not a fleet re-film.

usage: downscale_clip_ab.py [stem ...]     default: the two flagged species
"""
import importlib.util
import io
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bake_light_probe import ROOT, load_gate  # noqa: E402

BAKE = os.path.join(ROOT, 'tools', 'webgl', 'pilot_bake.py')
PILOT = os.path.join(ROOT, 'tools', 'webgl', 'pilot')
FISH = os.path.join(ROOT, 'images', 'fish')
SHOTS = os.path.join(ROOT, 'tools', 'webgl', 'shots')


def load_baker(path):
    """Import pilot_bake.py for its exact downscale. Its module level is docstring + imports + constants +
    function definitions, the work behind `if __name__ == '__main__'`, so importing is safe and guarantees the
    control column below is byte-for-byte the resample that produced the shipped art - not my recollection of it."""
    spec = importlib.util.spec_from_file_location('pilot_bake', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, 'downscale'):
        raise SystemExit('pilot_bake.py has no downscale - instrument changed shape')
    return mod


B = load_baker(BAKE)
G = load_gate(os.path.join(HERE, 'fish_photo_fidelity.py'))
FILM_TAG = {'convict_tang': 'convict', 'achilles_tang': 'achilles', 'yellow_tang': 'yellow',
            'parrotfish': 'parrot', 'humuhumu': 'humuhumu', 'moorish_idol': 'moorish',
            'raccoon_butterfly': 'raccoon', 'saddle_wrasse': 'saddle'}
# lanczos = the pre-fix path, re-implemented here so it KEEPS meaning after the baker is fixed;
# current = pilot_bake.downscale as it stands on this checkout, i.e. the fix itself once landed.
COLUMNS = ('lanczos', 'current', 'box', 'clamped')


def cells(im):
    """Split a strip into its frames at the transparent gutters. The crop box in pilot_bake.py leaves a 10px
    margin around the UNION silhouette, so every frame is separated from its neighbour; splitting this way
    avoids trusting a frame count, which has already disagreed once tonight (the driver posts 12, the sheets
    are 24 cells, the commit says 24f)."""
    al = np.asarray(im)[:, :, 3]
    occupied = al.max(axis=0) > 0
    idx = np.flatnonzero(np.diff(np.concatenate(([0], occupied.astype(np.int8), [0]))))
    starts, ends = idx[0::2], idx[1::2]
    return [im.crop((int(s), 0, int(e), im.height)) for s, e in zip(starts, ends) if e - s > 2]


def resample(fr, tw, kind, factor):
    """Premultiplied-Lanczos resample with a selectable filter, for columns that must differ by ONE thing.

    'lanczos' is a LOCAL copy of the pre-fix path rather than a call into the baker, and it stays one even
    after the baker is fixed. That is the whole point: this table has to keep proving that the code which made
    the art on disk was the ringing one, long after that code is gone. 'current' is the column that calls the
    live pilot_bake.downscale, so the same run also says what the baker does NOW. box/clamped are the two
    candidates the fix was priced between.
    """
    if kind == 'current':
        return B.downscale(fr, tw)
    a = np.asarray(fr).astype(np.float32) / 255.0
    th = max(1, int(round(fr.height * tw / fr.width)))
    # the SOURCE colour as the eye knows it, i.e. un-premultiplied. The clamp has to be stated in the same
    # space as the value it clamps: out RGB is un-premultiplied below, so bounding it against premultiplied
    # samples would compare a lit pixel against a third of itself and "fix" the ring by darkening the fish.
    rgb_full = np.where(a[:, :, 3:4] > 1e-4, a[:, :, :3] / np.maximum(a[:, :, 3:4], 1e-4), 0.0)
    pm = np.dstack([a[:, :, :3] * a[:, :, 3:4], a[:, :, 3:4]])
    filt = {'lanczos': Image.LANCZOS, 'box': Image.BOX, 'clamped': Image.LANCZOS}[kind]
    chans = [Image.fromarray(pm[:, :, c]).resize((tw, th), filt) for c in range(4)]
    out = np.dstack([np.asarray(c).astype(np.float64) for c in chans]).clip(0, 1)
    if kind == 'clamped':
        # the range the footprint actually contained, over OPAQUE source texels only (a transparent texel is
        # black-premultiplied and would wrongly authorise zero). min/max over a box the width of one target
        # pixel's footprint, sampled at that target pixel's own centre - explicit centres rather than a stride,
        # because the factor is not an integer and a sliced grid silently misaligns the bounds by half a pixel.
        f = max(2, int(round(factor)))
        solid = a[:, :, 3] > 0.5
        ys = np.minimum((np.arange(th) + 0.5) * (a.shape[0] / float(th)), a.shape[0] - 1).astype(int)
        xs = np.minimum((np.arange(tw) + 0.5) * (a.shape[1] / float(tw)), a.shape[1] - 1).astype(int)
        lo, hi = [], []
        for c in range(3):
            ch = rgb_full[:, :, c]
            mn = ndimage.minimum_filter(np.where(solid, ch, np.inf), size=f, mode='nearest')
            mx = ndimage.maximum_filter(np.where(solid, ch, -np.inf), size=f, mode='nearest')
            lo.append(mn[np.ix_(ys, xs)])
            hi.append(mx[np.ix_(ys, xs)])
        lo = np.stack(lo, axis=2)
        hi = np.stack(hi, axis=2)
        empty = ~np.isfinite(lo)                      # fully transparent footprint: nothing to protect
        lo, hi = np.where(empty, 0.0, lo), np.where(empty, 1.0, hi)
        al = out[:, :, 3:4]
        rgb = np.where(al > 1e-4, out[:, :, :3] / np.maximum(al, 1e-4), 0.0)
        rgb = np.clip(rgb, lo, hi)
        out = np.dstack([rgb * al, al])
    out = out.clip(0, 1)
    al = out[:, :, 3:4]
    rgb = np.where(al > 1e-4, out[:, :, :3] / np.maximum(al, 1e-4), 0.0).clip(0, 1)
    return Image.fromarray((np.dstack([rgb, al[:, :, 0]]) * 255 + 0.5).astype('uint8'))


def clip_occ(im):
    """Graded-store luminance clip occupancy plus the ink depth profile, normalised to THIS file's own
    silhouette depth - the correction clip_rim_probe.py needed: '2px from the outline' is near-surface on an
    11px-deep shipped cell and deep interior on a 92px master, so an absolute threshold compared nothing."""
    a = np.asarray(im.convert('RGBA')).astype(np.float64)
    m = a[:, :, 3] >= 250
    if m.sum() < 256:
        return None
    L = 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]
    ink = m & (L < 1.0)
    d = ndimage.distance_transform_edt(m)
    dmax = float(d[m].max()) or 1.0
    # LOCAL STRUCTURE, measured alongside the ink because the two trade off against each other. Every one of
    # these resamples can hit 0% clipping by averaging harder - 'box' is already visibly the softest way to
    # pass the test - and a mushy sprite is its own CGI tell, so a fix that lowered clip by smearing the fish
    # would be a worse image wearing a better number. Mean absolute luminance step between adjacent BODY pixels
    # (both sides of each pair opaque, so the silhouette seam cannot inflate it) is the sharpness the eye reads
    # as scale detail. Lanczos is in this table precisely to be beaten on clipping WITHOUT being beaten here.
    dx = np.abs(np.diff(L, axis=1))
    okx = m[:, :-1] & m[:, 1:]
    dy = np.abs(np.diff(L, axis=0))
    oky = m[:-1, :] & m[1:, :]
    denom = int(okx.sum()) + int(oky.sum())
    grad = float(dx[okx].sum() + dy[oky].sum()) / max(denom, 1)
    return dict(n=m.sum(), clip1=100.0 * ink.sum() / m.sum(),
                clip4=100.0 * (m & (L < 4.0)).sum() / m.sum(),
                mean=float(L[m].mean()), grad=grad,
                # fraction of ink in the outer third of the body's own depth, scale-free
                outer=float((d[ink] <= dmax / 3.0).mean()) if ink.sum() else 0.0,
                n_ink=float(ink.sum()))


def run(stem):
    master = os.path.join(PILOT, '%s_master.png' % stem)
    sheet = os.path.join(FISH, '%s_r.png' % stem)
    if not os.path.exists(master):
        print('\n%s: no master strip at %s - cannot run the A/B' % (stem, master))
        return None
    sh = Image.open(sheet).convert('RGBA')
    tw = sh.width // 24
    im = Image.open(master).convert('RGBA')
    cs = cells(im)
    if len(cs) < 2:
        print('\n%s: master did not split into cells (%d found)' % (stem, len(cs)))
        return None
    fac = cs[0].width / float(tw)
    print('\n=== %s   master %d cells of %dx%d -> cell width %d (x%.1f) ==='
          % (stem, len(cs), cs[0].width, cs[0].height, tw, fac))
    # pooled over every cell so the number is comparable with the gate's, which pools the whole sheet. Weighted
    # by body pixels (for level/sharpness) and by ink pixels (for depth), not by a running total: the first
    # version of this weighted each cell by the ACCUMULATED count including itself, which printed 1505%.
    acc = {}
    for fr in cs:
        for kind in COLUMNS:
            r = clip_occ(resample(fr, tw, kind, fac))
            if r is None:
                continue
            d = acc.setdefault(kind, dict(n=0.0, z1=0.0, z4=0.0, sum=0.0, grad=0.0, outer=0.0, n_ink=0.0))
            d['n'] += r['n']
            d['z1'] += r['clip1'] / 100.0 * r['n']
            d['z4'] += r['clip4'] / 100.0 * r['n']
            d['sum'] += r['mean'] * r['n']
            d['grad'] += r['grad'] * r['n']
            d['outer'] += r['outer'] * r['n_ink']
            d['n_ink'] += r['n_ink']
    print('  %-9s %8s %8s %7s %7s   %s' % ('resample', 'ink <1', 'below 4', 'mean', 'sharpness',
                                           'ink in outer 1/3 of body depth'))
    out = {}
    for kind in COLUMNS:
        d = acc.get(kind)
        if not d or not d['n']:
            print('  %-9s  unmeasurable' % kind)
            continue
        c1, c4 = 100.0 * d['z1'] / d['n'], 100.0 * d['z4'] / d['n']
        ox = 100.0 * d['outer'] / d['n_ink'] if d['n_ink'] else 0.0
        out[kind] = (c1, c4, d['grad'] / d['n'])
        print('  %-9s %7.2f%% %7.2f%% %7.1f %7.3f   %3.0f%%'
              % (kind, c1, c4, d['sum'] / d['n'], d['grad'] / d['n'], ox))
    shipped = clip_occ(sh)
    if shipped:
        print('  %-9s %7.2f%% %7.2f%% %7.1f %7.3f   %3.0f%%   <- the art on disk'
              % ('SHIPPED', shipped['clip1'], shipped['clip4'], shipped['mean'], shipped['grad'],
                 100 * shipped['outer']))
        if 'lanczos' in out:
            hit = abs(out['lanczos'][0] - shipped['clip1']) < 0.5
            print('  control (pre-fix path, frozen in this file): %.2f%% vs the sheet\'s %.2f%% ink -> %s'
                  % (out['lanczos'][0], shipped['clip1'],
                     'MATCHES, the ringing resample is what made the art on disk'
                     if hit else 'DOES NOT MATCH - this file is not the code that made the art'))
        if 'current' in out:
            # After the clamp lands this is the line that matters: it must stop matching the sheet, by going
            # DOWN. A 'current' that still equals the sheet means the fix is not wired in; a 'current' that
            # reads MORE ink than the frozen path means the clamp was written wrong and is adding clipping.
            # Only meaningful where there WAS ink: on a bright species both sides are 0.00% and the ratio is
            # 0/0, which printed "clamp not in effect" on a fish that never had the fault.
            if out['lanczos'][0] <= 0.05:
                print('  LIVE BAKER: %.2f%% ink - this species had no ringing to begin with, so the clamp'
                      ' is inert here by construction (sharpness %.0f%% of the pre-fix path)'
                      % (out['current'][0], 100.0 * out['current'][2] / out['lanczos'][2]))
            else:
                moved = out['current'][0] < 0.5 * out['lanczos'][0]
                print('  LIVE BAKER (pilot_bake.downscale as it stands): %.2f%% ink, %.0f%% of the pre-fix path,'
                      ' sharpness %.0f%% -> %s'
                      % (out['current'][0], 100.0 * out['current'][0] / max(out['lanczos'][0], 1e-9),
                         100.0 * out['current'][2] / out['lanczos'][2],
                         'CLAMP ACTIVE, the ink is gone' if moved else
                         'unchanged - the clamp is not in effect on this path'))
    if 'lanczos' in out and 'box' in out and out['lanczos'][0] > 0.05:
        drop = out['box'][0] / max(out['lanczos'][0], 1e-9)
        print('  non-negative kernel keeps %.0f%% of the ink (removes %.0f%%) -> %s'
              % (100 * drop, 100 * (1 - drop),
                 'RINGING CONFIRMED as the mechanism' if drop < 0.5 else 'not a ringing artifact'))
        # the trade the reader actually has to judge: a clip fix bought with softness is a worse fish
        for kind in ('box', 'clamped', 'current'):
            if kind in out:
                sg = 100.0 * out[kind][2] / out['lanczos'][2]
                print('  %-9s sharpness %.0f%% of the pre-fix path (%+.1f%%)'
                      % (kind, sg, sg - 100.0))
        if 'clamped' in out:
            keep = out['clamped'][0] / max(out['lanczos'][0], 1e-9)
            print('  clamp-to-source-range removes %.0f%% of the ink at %.0f%% of the pre-fix sharpness'
                  % (100 * (1 - keep), 100.0 * out['clamped'][2] / out['lanczos'][2]))
    return out


def main(stems):
    stems = stems or ['convict_tang', 'achilles_tang']
    print('same graded master cells, resampled three ways. Only the filter differs.')
    hits = []
    for s in stems:
        r = run(s)
        if r and 'lanczos' in r and 'box' in r:
            hits.append((s, r))
    print('\nVERDICT')
    for s, r in hits:
        if r['box'][0] < 0.5 * r['lanczos'][0]:
            print('  %-18s the ink is created by Lanczos negative lobes: %.2f%% -> %.2f%% under an area filter,'
                  ' %.2f%% under a clamp-to-source filter'
                  % (s, r['lanczos'][0], r['box'][0], r.get('clamped', (0,))[0]))
        else:
            print('  %-18s an area filter does not remove it (%.2f%% -> %.2f%%): not ringing, look elsewhere'
                  % (s, r['lanczos'][0], r['box'][0]))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
