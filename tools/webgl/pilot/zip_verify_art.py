"""Ship-verify the control zip against the tree: every catalog fish art PNG
(swim sheets and turn sheets, both _r and _l) inside tools/sim/web/aquarium.zip
must be byte-identical to images/fish/, AND must pass two art contracts:

  frames  swim sheets must divide into FRAMES cells (fishFrames() in
          source/main.brs - a mismatched sheet draws half-cell slivers)
  opacity every cell's four corners must be transparent; a canvas-capture bake
          (water backdrop included) paints an opaque box around the fish

Both regressions happened on 2026-11-09 ("boxes around every fish on the
Roku"): 24f art captured from the on-screen canvas instead of the film RT, and
12-cell sheets sliced by a 24-frame contract. Run after every promotion round.

usage: python zip_verify_art.py [--frames 24]
"""
import hashlib
import io
import os
import sys
import zipfile

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
ZIP = os.path.join(ROOT, 'tools', 'sim', 'web', 'aquarium.zip')
FISH = os.path.join(ROOT, 'images', 'fish')

FRAMES = int(sys.argv[sys.argv.index('--frames') + 1]) if '--frames' in sys.argv else 24
# catalog file stems (creatureCatalog in source/main.brs); everything else in
# images/fish is dead 6f-era flat art (opaque by design) or a visitor with its
# own framing, so it is hash-checked but not art-gated.
CATALOG = {'yellow_tang', 'anthias', 'convict_tang', 'achilles_tang', 'moorish_idol',
           'humuhumu', 'raccoon_butterfly', 'ornate_butterfly', 'saddle_wrasse',
           'parrotfish', 'spotfin', 'stripebelly_puffer', 'cleaner_wrasse'}
TURN_FRAMES = 3
CORNER_ALPHA = 200


def stem_of(name):
    for suf in ('_r.png', '_l.png'):
        if name.endswith(suf):
            return name[:-len(suf)]
    return None


def art_gate(name, data):
    """Return a list of contract violations for one sheet."""
    stem = stem_of(name)
    base = stem[5:] if stem.startswith('turn_') else stem
    if stem is None or base not in CATALOG:
        return []
    im = Image.open(io.BytesIO(data)).convert('RGBA')
    w, h = im.size
    n = TURN_FRAMES if stem.startswith('turn_') else FRAMES
    fails = []
    if w % n:
        fails.append(f'frames: width {w} is not {n} cells (channel slices w/{n})')
        return fails
    cw = w // n
    px = im.load()
    boxed = [k for k in range(n)
             if all(px[cx, cy][3] > CORNER_ALPHA
                    for cx in (k * cw + 1, (k + 1) * cw - 2)
                    for cy in (1, h - 2))]
    if boxed:
        fails.append('opacity: %d/%d cells have all four corners opaque %s'
                     % (len(boxed), n, boxed[:6]))
    return fails


z = zipfile.ZipFile(ZIP)
names = z.namelist()
art_in_zip = [n for n in names if n.replace('\\', '/').endswith('.png') and '/fish/' in n]
want = [f for f in os.listdir(FISH) if f.endswith('.png')]
bad = miss = gate = checked = 0
for f in sorted(want):
    tree = hashlib.sha256(open(os.path.join(FISH, f), 'rb').read()).hexdigest()
    cands = [n for n in art_in_zip if n.replace('\\', '/').endswith('/' + f)]
    if not cands:
        print('not in zip (may be a 6f-era drop-in):', f)
        miss += 1
        continue
    data = z.read(cands[0])
    if hashlib.sha256(data).hexdigest() != tree:
        print('MISMATCH', f)
        bad += 1
        continue
    checked += 1
    for why in art_gate(f, data):
        print('GATE', f, '-', why)
        gate += 1
print(f'zip-vs-tree art: checked={checked} mismatch={bad} gate-fail={gate} not-in-zip={miss}')
sys.exit(1 if (bad or gate) else 0)
