#!/usr/bin/env python3
"""Build the channel's fish sprite sheets from the renderer output.

usage: python make_sheets.py [--frames 6] [--render-out build] [--dest ../../images/fish] [--skip-render]

1. Runs render.py --frames N into --render-out (unless --skip-render).
2. Downscales every frame to TARGET_W (premultiplied Lanczos), then writes,
   for every species, into --dest:
     <species>_r.png  right-facing sheet (renderer output, unchanged)
     <species>_l.png  left-facing sheet: each frame mirrored IN PLACE, so frame i
                      of _l is the mirror of frame i of _r (same order/phase).
Roku can't mirror at draw time (DrawScaledObject needs scale > 0), so the
left sheets are pre-flipped here. main.brs mirrorMode() = "load" uses only the
_r sheets and mirrors at load time instead (the _l files are then unused).
"""
import argparse, os, subprocess, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from species import SPECIES  # noqa: E402

# On-screen frame width (px at 720p, fins included) for the near/native depth
# bucket. Typical body length ~6-12% of screen width: idol/parrotfish at the
# top, anthias smallest (puffer raised to 120 in v0.25.25, see below).
# (provenance for the TARGET_W values below; comments preserved verbatim from
#  the hand-maintained table, values now generated - BAKE-05 half-1, 2026-11-24)
# v0.25.25 stage (a): puffer 90 -> 120. Its fin-yellow identity mark was
# measurably eaten at the old cell (identity_mark_check: sheet retention
# 0.71 vs the 0.75 floor while the tank render kept 1.5x of it), and the
# true-route one-frame A/B showed retention climbing with cell width
# (recon 0.80/0.82/0.84 at 90/120/132, lanczos). 120 px = 9.4% of 1280,
# inside the 6-12% screen-size rule; the species was also visibly small.
# v0.25.26 stage (b): cleaner 60 -> 100 (was not in this map until now - the
# 60x19 cell predates it). A ~19 px-high station dancer read as a blue smear
# at tank distance; 100 px = 7.8% of 1280, body height ~31 px, inside the
# fleet band with cruise content 26-27 px (spec: body height ~30-40 px).
# v0.25.27 v2 fleet: these sheets filmed via the v2 bake route; widths are
# the SHIPPED cells, recorded here so the WebGL film path reproduces the
# exact zip contract for the 2026-11-18 full-fleet grade re-bake.
# BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
TARGET_W = {
    'achilles_tang': 110,
    'anthias': 75,
    'cleaner_wrasse': 100,
    'clown_wrasse': 135,
    'convict_tang': 100,
    'flame_angel': 105,
    'garibaldi_damselfish': 110,
    'green_chromis': 80,
    'hawaiian_sergeant': 100,
    'humuhumu': 115,
    'mandarin_fish': 80,
    'milletseed_butterfly': 105,
    'moorish_idol': 140,
    'ornate_butterfly': 100,
    'pacific_blue_tang': 110,
    'parrotfish': 150,
    'pink_maomao': 110,
    'pyramid_butterfly': 105,
    'queen_angelfish': 120,
    'raccoon_butterfly': 105,
    'saddle_wrasse': 130,
    'spotfin': 100,
    'stripebelly_puffer': 120,
    'yellow_tang': 110,
}
# END GENERATED (fish_manifest.json via manifest_emit.py)


def _source_range(a, tw, th):
    """Darkest and brightest OPAQUE source colour under each output pixel's footprint.

    WHY THIS EXISTS. Lanczos has NEGATIVE LOBES: it may return a value outside the range of the samples it was
    given, that is how it sharpens. At the bottom of an 8-bit range that freedom has only one direction to go -
    where dark pigment meets a bright band the output undershoots below the darkest source texel and lands on
    exactly zero, and ACES upstream has already spent the black point, so nothing can recover it. Premultiplying
    (below) removes the TRANSMISSION fringe where colour meets transparency, which is what this path was written
    for; it says nothing about ringing INSIDE the body. That rang-out black is measured, not theorised: the
    shipped sheets of convict_tang and achilles_tang print 2.96% and 1.83% of their body pixels at absolute zero
    where their own photographs still hold detail (pilot/clip_rim_probe.py), and re-sampling the same master
    frames with a non-negative kernel removes 92-98% of it (pilot/downscale_clip_ab.py).

    Clamping back inside the range the footprint really contained keeps every tone the negative held and rejects
    only tones the filter invented: 88-95% of the ink goes, at 4% sharpness, where an area filter would cost 10%.
    Transparent texels are excluded because they are black-premultiplied - counting them would authorise exactly
    the zero this is here to forbid. Pure numpy on purpose: a box min/max done as (2r+1)^2 gathers the SIZE OF
    THE OUTPUT costs nothing, and this file must not grow a scipy dependency for it.
    """
    import numpy as np
    h, w = a.shape[:2]
    straight = np.where(a[..., 3:4] > 1e-4, a[..., :3] / np.maximum(a[..., 3:4], 1e-4), 0.0)
    opaque = a[..., 3] > 0.5
    lo_src = np.where(opaque[..., None], straight, np.inf)
    hi_src = np.where(opaque[..., None], straight, -np.inf)
    # PIL maps the centre of output pixel j to source (j + 0.5) * S / T - 0.5. The footprint is one output pixel
    # of source, i.e. radius factor/2 - the same +/-5 the clamp was priced at, so the shipped code is the
    # geometry that was measured and not a new one.
    r = max(1, int(round(w / float(tw) / 2.0)))
    ys = np.clip(np.rint((np.arange(th) + 0.5) * (h / float(th)) - 0.5).astype(int), 0, h - 1)
    xs = np.clip(np.rint((np.arange(tw) + 0.5) * (w / float(tw)) - 0.5).astype(int), 0, w - 1)
    lo = np.full((th, tw, 3), np.inf)
    hi = np.full((th, tw, 3), -np.inf)
    for dy in range(-r, r + 1):
        yy = np.clip(ys + dy, 0, h - 1)
        for dx in range(-r, r + 1):
            xx = np.clip(xs + dx, 0, w - 1)
            np.minimum(lo, lo_src[np.ix_(yy, xx)], out=lo)
            np.maximum(hi, hi_src[np.ix_(yy, xx)], out=hi)
    bare = ~np.isfinite(lo)                 # wholly transparent footprint: no colour ever existed to protect
    return np.where(bare, 0.0, lo), np.where(bare, 1.0, hi)


def downscale(fr, tw):
    """Resize one RGBA frame to width tw in premultiplied space (no dark fringes, no invented tones)."""
    if tw >= fr.width:
        return fr
    th = max(1, round(fr.height * tw / fr.width))
    import numpy as np
    a = np.asarray(fr).astype(np.float32) / 255.0
    pm = np.dstack([a[..., :3] * a[..., 3:4], a[..., 3:4]])
    chans = [Image.fromarray(pm[..., c]).resize((tw, th), Image.LANCZOS) for c in range(4)]
    out = np.dstack([np.asarray(c) for c in chans]).clip(0, 1)
    al = out[..., 3:4]
    rgb = np.where(al > 1e-4, out[..., :3] / np.maximum(al, 1e-4), 0).clip(0, 1)
    lo, hi = _source_range(a, tw, th)
    rgb = np.clip(rgb, lo, hi)
    return Image.fromarray((np.dstack([rgb, al]) * 255 + 0.5).astype('uint8'), 'RGBA')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frames', type=int, default=6)
    ap.add_argument('--render-out', default=os.path.join(HERE, 'build'))
    ap.add_argument('--dest', default=os.path.normpath(os.path.join(HERE, '..', '..', 'images', 'fish')))
    ap.add_argument('--skip-render', action='store_true')
    ap.add_argument('--jobs', type=int, default=os.cpu_count() or 4)
    a = ap.parse_args()
    if not a.skip_render:
        subprocess.check_call([sys.executable, os.path.join(HERE, 'render.py'), '--frames', str(a.frames),
                               '--out', a.render_out, '--jobs', str(a.jobs)])
    os.makedirs(a.dest, exist_ok=True)
    total_png = 0
    total_dec = 0
    for name in SPECIES:
        src = os.path.join(a.render_out, f'{name}_sheet.png')
        sheet = Image.open(src).convert('RGBA')
        n = a.frames
        fw0 = sheet.width // n
        frames = [downscale(sheet.crop((i * fw0, 0, (i + 1) * fw0, sheet.height)), TARGET_W.get(name, fw0))
                  for i in range(n)]
        fw, fh = frames[0].size
        sheet = Image.new('RGBA', (fw * n, fh), (0, 0, 0, 0))
        left = Image.new('RGBA', (fw * n, fh), (0, 0, 0, 0))
        for i, fr in enumerate(frames):
            sheet.paste(fr, (i * fw, 0))
            left.paste(fr.transpose(Image.FLIP_LEFT_RIGHT), (i * fw, 0))
        for suffix, im in (('r', sheet), ('l', left)):
            p = os.path.join(a.dest, f'{name}_{suffix}.png')
            im.save(p, optimize=True)
            total_png += os.path.getsize(p)
        total_dec += sheet.width * sheet.height * 4 * 2
        print(f'{name:20s} {fw}x{sheet.height} x{n}')
    print(f'PNG total {total_png/1e6:.2f} MB, decoded (both directions) {total_dec/2**20:.2f} MiB')


if __name__ == '__main__':
    main()
