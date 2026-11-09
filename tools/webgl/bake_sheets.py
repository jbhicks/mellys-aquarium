#!/usr/bin/env python3
"""Bake Roku fish sprite sheets from WebGL frame grabs.

Pipeline:
  1. Serve the WebGL page:  python tools/webgl/serve.py   (already running on :8081)
  2. Capture frames per species (one browse_execute call per species):
        Navigate to http://127.0.0.1:8081/tools/webgl/index.html?v=66&bake=<species>
        For each phase p in [0, 1/6, 2/6, ... 5/6]:
            window.setPhase(p, 0)   // sets the swim phase, re-renders
            window.grab()            // returns a PNG data URL
        Save each data URL as tools/webgl/shots/bake_<species>_<phase>.png
  3. Run this script:  python tools/webgl/bake_sheets.py [--species <id>]
     Reads raw frames from tools/webgl/shots/, downscales to TARGET_W,
     mirrors for the left-facing sheet, writes images/fish/<species>_r.png
     and images/fish/<species>_l.png.

The bake frames and the Roku baked sheets are the same animal: the WebGL
vertex shader runs the identical analytic swim wave from
tools/fish-3d/render_fish.py, so a frame captured at phase p matches the
baked frame at phase p.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
# make_sheets lives in tools/fish-render/
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', 'fish-render')))

from PIL import Image
import numpy as np

# import TARGET_W and downscale from the existing make_sheets
from make_sheets import TARGET_W, downscale

SHOTS = os.path.join(HERE, 'shots')
DEST = os.path.normpath(os.path.join(HERE, '..', '..', 'images', 'fish'))

FRAMES = 6

# Map bake species IDs (from SPECIES in main.js) to TARGET_W keys
BAKE_TO_TARGET = {
    'yellow': 'yellow_tang',
    'convict': 'convict_tang',
    'achilles': 'achilles_tang',
    'humuhumu': 'humuhumu',
    'parrot': 'parrotfish',
    'butterfly': 'raccoon_butterfly',   # copperband is same size class
    'spotfin': 'convict_tang',           # closest size match
}


def capture_url(species):
    return f'http://127.0.0.1:8081/tools/webgl/index.html?v=66&bake={species}'


# Water background colour (0x0a4a6e) that the WebGL scene renders behind the fish
BAKE_BG = (10, 74, 110)


def bbox_chroma(im, bg=BAKE_BG, thr=40):
    """Bounding box of non-background pixels. Returns (l, t, r, b) or None."""
    a = np.asarray(im.convert('RGB')).astype(np.int16)
    d = np.abs(a - np.array(bg, dtype=np.int16)).sum(axis=2)
    mask = d > thr
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def crop_and_align(frames, pad=4):
    """Crop each frame to the fish bbox (chroma-keyed against the water bg),
    then align all frames by vertical centre and pad to a common size.
    Returns (aligned, fw, fh)."""
    bboxes = [bbox_chroma(fr) for fr in frames]
    if any(b is None for b in bboxes):
        raise ValueError('a frame has no non-background pixels - check the capture')
    crops = [fr.crop(b) for fr, b in zip(frames, bboxes)]
    maxw = max(c.width for c in crops)
    maxh = max(c.height for c in crops)
    fw = maxw + 2 * pad
    fh = maxh + 2 * pad
    aligned = []
    for c in crops:
        canvas = Image.new('RGBA', (fw, fh), (0, 0, 0, 0))
        # centre the cropped fish horizontally and vertically in the slot
        ox = (fw - c.width) // 2
        oy = (fh - c.height) // 2
        canvas.paste(c, (ox, oy))
        aligned.append(canvas)
    return aligned, fw, fh


def bake_species(species, frames=FRAMES):
    """Read raw captured frames, downscale, write _r.png and _l.png sheets."""
    # gather raw frames: bake_<species>_<phase>.png where phase is 0..(frames-1)
    raw = []
    for i in range(frames):
        p = os.path.join(SHOTS, f'bake_{species}_{i}.png')
        if not os.path.exists(p):
            print(f'  missing raw frame {p} - did the browse capture run?')
            return False
        raw.append(Image.open(p).convert('RGBA'))

    # crop each frame to the fish bbox and align vertically so the swim wave
    # doesn't make the fish bounce between sheet frames
    aligned, fw, fh = crop_and_align(raw)

    tw_key = BAKE_TO_TARGET.get(species, species)
    tw = TARGET_W.get(tw_key, aligned[0].width)
    frames_ds = [downscale(fr, tw) for fr in aligned]
    fw_ds, fh_ds = frames_ds[0].size

    sheet = Image.new('RGBA', (fw_ds * frames, fh_ds), (0, 0, 0, 0))
    left = Image.new('RGBA', (fw_ds * frames, fh_ds), (0, 0, 0, 0))
    for i, fr in enumerate(frames_ds):
        sheet.paste(fr, (i * fw_ds, 0))
        left.paste(fr.transpose(Image.FLIP_LEFT_RIGHT), (i * fw_ds, 0))

    os.makedirs(DEST, exist_ok=True)
    for suffix, im in (('r', sheet), ('l', left)):
        p = os.path.join(DEST, f'{species}_{suffix}.png')
        im.save(p, optimize=True)
        print(f'  wrote {p} ({os.path.getsize(p)/1024:.0f} KB)')

    decoded = fw_ds * fh_ds * frames * 4 / 2**20
    print(f'  {species}: {fw_ds}x{fh_ds} x{frames}, decoded ~{decoded:.2f} MiB')
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--species', help='species id to bake (default: all 7)')
    ap.add_argument('--frames', type=int, default=FRAMES, help='frames per species')
    a = ap.parse_args()

    species = [a.species] if a.species else [
        'yellow', 'convict', 'achilles', 'humuhumu', 'parrot', 'butterfly', 'spotfin',
    ]

    print(f'Baking {len(species)} species, {a.frames} frames each')
    print(f'Raw frames expected in: {SHOTS}')
    print(f'Sheets written to: {DEST}')
    print()

    ok = True
    for sp in species:
        print(f'== {sp} ==')
        if not bake_species(sp, a.frames):
            ok = False

    if not ok:
        print('\nSome species failed - capture raw frames first:')
        for sp in species:
            print(f'  browse: {capture_url(sp)}')
        sys.exit(1)

    print('\nDone. Next: python tools/package.py && python tools/deploy_roku.py')


if __name__ == '__main__':
    main()
