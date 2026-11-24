"""Render a magnified before/after of a shipped art change, for the human eye.

WHY THIS EXISTS. Every number in this lane is measured, but the verdict on whether a fish LOOKS real belongs to
the person who has eyes: the rig can say convict_tang went from 2.96% of its body pixels at absolute zero to 0.32%,
it cannot say the recovered shading reads as a fish rather than as dirt. And at the product's own size a cell is 100
pixels wide, so the change being reviewed is a few dozen pixels - unreviewable. This file magnifies the region that
actually changed, shows the shipped-against-previous versions side by side, and paints a third row marking which
pixels the change TOUCHED, so a reviewer can see at a glance whether the edit is confined to the fault it claims to
fix or is quietly repainting the fish.

It reads the "before" from git HEAD, not from a saved copy, so there is no stale baseline to keep in sync: the
comparison is always against what the repository last shipped, which is what a reviewer is deciding between.

usage: art_change_ab.py <stem> [<stem> ...]        writes shots/B-clipfix-ab-<stem>.png
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
SHOTS = os.path.join(ROOT, 'tools', 'webgl', 'shots')
ZOOM = 6


def head_bytes(rel):
    """The last-shipped bytes for a path, straight from the index. Empty on failure - a missing baseline has to
    be reported, not silently rendered as black."""
    r = subprocess.run(['git', 'show', 'HEAD:' + rel], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 and r.stdout else None


def lum(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def render(stem):
    rel = 'images/fish/%s_r.png' % stem
    new_p = os.path.join(ROOT, 'images', 'fish', stem + '_r.png')
    old = head_bytes(rel)
    if old is None:
        print('%-16s no HEAD baseline for %s (new file?) - nothing to compare' % (stem, rel))
        return None
    a = np.asarray(Image.open(__import__('io').BytesIO(old)).convert('RGBA')).astype(np.float64)
    b = np.asarray(Image.open(new_p).convert('RGBA')).astype(np.float64)
    if a.shape != b.shape:
        print('%-16s shape changed %s -> %s: not a resample-level edit' % (stem, a.shape, b.shape))
        return None
    la, lb = lum(a), lum(b)
    body = (a[..., 3] >= 250) & (b[..., 3] >= 250)
    # the pixels this change rescued: printed ink before, still ink now, and detail the grade can put back.
    # Counting the union of "was at absolute zero" and "moved" keeps the highlight honest - a pixel that merely
    # shifted a unit is not something a reviewer can see at 6x.
    moved = body & (np.abs(a[..., :3] - b[..., :3]).max(axis=2) > 2)
    ink_before = body & (la < 1.0)
    changed = moved | ink_before
    cols = np.flatnonzero(changed.any(axis=0))
    rows = np.flatnonzero(changed.any(axis=1))
    if not cols.size or not rows.size:
        print('%-16s nothing visible changed' % stem)
        return None
    x0, x1 = int(cols.min()), int(cols.max() + 1)
    y0, y1 = int(rows.min()), int(rows.max() + 1)
    ca = a[y0:y1, x0:x1, :3]
    cb = b[y0:y1, x0:x1, :3]
    # heat row: red where the before-sheet was absolute ink and the after-sheet is NOT (detail restored); blue
    # where a pixel is still at absolute zero in both, so a reviewer sees at once what the fix did not reach.
    was_ink = ink_before[y0:y1, x0:x1]
    still = was_ink & (lb[y0:y1, x0:x1] < 1.0)
    heat = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
    heat[..., 0] = np.where(was_ink & ~still, 255, 0)
    heat[..., 2] = np.where(still, 255, 0)
    tiles, labels = [], []
    for arr, tag in ((ca, 'before (HEAD)'), (cb, 'after (this change)'), (heat, 'red=ink restored')):
        im = Image.fromarray(np.dstack([arr, np.full(arr.shape[:2], 255, np.uint8)]).astype('uint8'))
        im = im.resize((im.width * ZOOM, im.height * ZOOM), Image.NEAREST)
        tiles.append(im)
        labels.append(tag)
    gap = 8
    W = tiles[0].width
    H = tiles[0].height
    out = Image.new('RGB', (W, H * 3 + gap * 2), (24, 30, 38))
    for i, t in enumerate(tiles):
        out.paste(t, (0, i * (H + gap)))
    dest = os.path.join(SHOTS, 'B-clipfix-ab-%s.png' % stem)
    out.save(dest)
    n = int(body.sum())
    print('%-16s crop %dx%d at (%d,%d) x%d zoom -> %s'
          % (stem, x1 - x0, y1 - y0, x0, y0, ZOOM, os.path.relpath(dest, ROOT).replace(os.sep, '/')))
    print('                 ink before %.2f%% of body, of which RED=%d px restored, still-black=%d px; '
          'any-pixel-moved %.1f%%'
          % (100.0 * ink_before.sum() / n, int((heat[..., 0] > 0).sum()), int((heat[..., 2] > 0).sum()),
             100.0 * moved.sum() / n))
    return dest


def main(stems):
    print('magnified before/after of the shipped art change, %dx zoom on the region that changed' % ZOOM)
    made = []
    for s in (stems or ['convict_tang', 'achilles_tang']):
        d = render(s)
        if d:
            made.append(d)
    if made:
        print('\nwritten: %s' % ', '.join(os.path.basename(m) for m in made))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
