"""Ship-verify the control zip against the tree: every catalog fish art PNG
(swim sheets and turn sheets, both _r and _l) inside tools/sim/web/aquarium.zip
must be byte-identical to images/fish/, AND must pass two art contracts:

  frames  swim sheets must divide into FRAMES cells (fishFrames() in
          source/main.brs - a mismatched sheet draws half-cell slivers)
  opacity every cell's four corners must be transparent; a canvas-capture bake
          (water backdrop included) paints an opaque box around the fish
  fill    every cell's silhouette must fill MIN_FILL of its own bounding box;
          an open mesh rasterises as a hollow outline - a fish with no body

All three regressions happened on 2026-11-09. "Boxes around every fish on the
Roku": 24f art captured from the on-screen canvas instead of the film RT, and
12-cell sheets sliced by a 24-frame contract. "The tang is mostly transparent":
the spotfin ghost, which passed frames AND opacity and was only 8% fill - it is
a photogrammetry shell with no closed surface (DoubleSide renders the same 5k px
as FrontSide). Measuring alpha inside an alpha-derived mask cannot find it;
fill-of-bbox can. Healthy min across all 26 sheets is 0.374 (anthias, thinnest
fish); the ghost is 0.083. Run after every promotion round.

usage: python zip_verify_art.py [--frames 24]
"""
import hashlib
import io
import os
import re
import sys
import zipfile

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
ZIP = os.path.join(ROOT, 'tools', 'sim', 'web', 'aquarium.zip')
FISH = os.path.join(ROOT, 'images', 'fish')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # sibling pilot modules (frames_law)
# fishFrames() in source/fish_catalog.brs is the frame law (V-38 promotion);
# --frames overrides for forensic runs on older byte sets.
from frames_law import runtime_frames

FRAMES = int(sys.argv[sys.argv.index('--frames') + 1]) if '--frames' in sys.argv else runtime_frames()
# catalog file stems (creatureCatalog in source/main.brs); everything else in
# images/fish is dead 6f-era flat art (opaque by design) or a visitor with its
# own framing, so it is hash-checked but not art-gated.
CATALOG = {'yellow_tang', 'anthias', 'convict_tang', 'achilles_tang', 'moorish_idol',
           'humuhumu', 'raccoon_butterfly', 'ornate_butterfly', 'milletseed_butterfly',
           'pyramid_butterfly', 'saddle_wrasse', 'parrotfish', 'spotfin',
           'stripebelly_puffer', 'cleaner_wrasse', 'hawaiian_sergeant',
           'green_chromis', 'garibaldi_damselfish', 'mandarin_fish',
           'pacific_blue_tang', 'queen_angelfish', 'flame_angel', 'clown_wrasse',
           'pink_maomao'}
TURN_FRAMES = 3
CORNER_ALPHA = 200
# A sheet whose cells are hollow outlines (open mesh, alpha only on grazing faces)
# still has transparent corners and the right cell count, so it passes both gates
# above. Fill of the silhouette's own bbox catches it: min 0.374 across all healthy
# sheets (anthias), 0.083 for the spotfin ghost.
MIN_FILL = 0.30
SRC = os.path.join(ROOT, 'source', 'main.brs')


def held_out_species():
    """Species the channel keeps off screen, read from source/main.brs.

    One source of truth: zip_verify_art must agree with speciesHeldOut(), and if
    that gate is ever lifted the art gate below starts failing on the same sheet
    until the mesh is fixed - which is the point.
    """
    with open(SRC, encoding='utf-8', errors='replace') as fh:
        src = fh.read()
    i = src.find('function speciesHeldOut')
    if i < 0:
        return set()
    m = re.search(r'held\s*=\s*\[(.*?)\]', src[i:i + 600], re.S)
    return set(re.findall(r'"([^"]+)"', m.group(1))) if m else set()


HELD_OUT = held_out_species()


def stem_of(name):
    for suf in ('_r.png', '_l.png'):
        if name.endswith(suf):
            return name[:-len(suf)]
    return None


def base_of(stem):
    """Stem minus the side suffix and the loader prefix: turn_ (3-cell v1 yaw
    flash), turn2_ (5-cell FULL-TURN V2, loaded by turn2ArtFor) and bank_
    (2-cell climb/dive still pair, loaded by bankArtFor at the /2 cell law,
    FM02-RT2) are all catalog-owned art, not dead art, when the base is in
    the catalog."""
    if not stem:
        return None
    for pre in ('turn2_', 'turn_', 'bank_'):
        if stem.startswith(pre):
            return stem[len(pre):]
    return stem


def art_gate(name, data):
    """Return a list of contract violations for one sheet."""
    stem = stem_of(name)
    base = base_of(stem)
    if stem is None or base not in CATALOG:
        return []
    im = Image.open(io.BytesIO(data)).convert('RGBA')
    w, h = im.size
    if stem.startswith('turn2_'):
        n = 5                     # FULL-TURN V2 contract (see turn2_check.py)
    elif stem.startswith('turn_'):
        n = TURN_FRAMES
    elif stem.startswith('bank_'):
        n = 2                     # bankArtFor /2 cell law (FM02-RT2): a 2-cell
                                  # bank sheet divides by 2, never by 12
    else:
        n = FRAMES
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
    # fill of the silhouette's own bbox, per cell - the hollow-sheet catcher
    alpha = im.split()[3]
    worst, worst_k = None, None
    for k in range(n):
        cell = alpha.crop((k * cw, 0, (k + 1) * cw, h)).point(
            lambda v: 255 if v > 10 else 0)
        box = cell.getbbox()
        if box is None:
            fails.append('fill: cell %d is empty' % k)
            return fails
        ink = cell.histogram()[255]
        area = (box[2] - box[0]) * (box[3] - box[1])
        f = ink / float(area)
        if worst is None or f < worst:
            worst, worst_k = f, k
    if worst < MIN_FILL:
        fails.append('fill: cell %d is %.1f%% of its own silhouette bbox (< %.0f%%) - '
                     'hollow sheet, would draw as a transparent fish'
                     % (worst_k, worst * 100, MIN_FILL * 100))
    # FISH-MOVE-05 law (2026-11-28): swim and turn2 _l.png sheets MUST be
    # byte-exact PER-CELL mirrors of _r.png (preserving frame order 0..n-1).
    # Whole-strip FLIP_LEFT_RIGHT reverses frame order to n-1..0 and makes
    # left-swimming fish flap backwards (tail->head).
    if name.endswith('_l.png') and not stem.startswith('turn_'):
        r_path = os.path.join(FISH, stem + '_r.png')
        if os.path.exists(r_path):
            im_r = Image.open(r_path).convert('RGBA')
            if im_r.size != im.size:
                fails.append('mirror: _l size %s != _r size %s' % (im.size, im_r.size))
            else:
                bad_cells = [k for k in range(n)
                             if im.crop((k * cw, 0, (k + 1) * cw, h)).tobytes()
                             != im_r.crop((k * cw, 0, (k + 1) * cw, h)).transpose(Image.FLIP_LEFT_RIGHT).tobytes()]
                if bad_cells:
                    fails.append('mirror: %d/%d cells in _l are NOT per-cell mirrors of _r '
                                 '(whole-strip flip reverses swim wave, FISH-MOVE-05)' % (len(bad_cells), n))
    return fails


z = zipfile.ZipFile(ZIP)
names = z.namelist()
art_in_zip = [n for n in names if n.replace('\\', '/').endswith('.png') and '/fish/' in n]
want = [f for f in os.listdir(FISH) if f.endswith('.png')]
bad = miss = gate = checked = gate_debt = 0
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
    # Art for a species the channel holds off screen cannot reach the TV, so its
    # violations are a debt to clear, not a ship block. The moment speciesHeldOut
    # drops the name, these same lines become hard failures.
    stem = stem_of(f)
    base = base_of(stem)
    held = base in HELD_OUT
    for why in art_gate(f, data):
        print('%s %s - %s' % ('DEBT(kept off screen by speciesHeldOut)' if held else 'GATE', f, why))
        if held:
            gate_debt += 1
        else:
            gate += 1
if HELD_OUT:
    print('held out of the tank by speciesHeldOut(): %s' % ', '.join(sorted(HELD_OUT)))
# CLOSURE LAW (2026-11-12): every PNG in images/fish must be catalog-owned -
# its stem (minus the loader prefixes turn_/turn2_/bank_ and _r/_l) in
# CATALOG. The zip-vs-tree loop above is
# deliberately tolerant of unknown files (visitor art), and that tolerance is
# how 10 dead 6f-era sheets (yellow/parrot/achilles/convict/butterfly short
# stems, one of them 630px = 24f-contract-breaking) rode in the shipped zip
# while the channel never loaded them. They were retired 2026-11-12; this
# check makes re-entry a ship block.
orphans = []
for f in sorted(os.listdir(FISH)):
    if not f.endswith('.png'):
        continue
    stem = stem_of(f)
    base = base_of(stem)
    if base not in CATALOG:
        orphans.append(f)
# and the same law on the shipped side: a ghost riding in the zip after the
# tree retired it is exactly the 2026-11-12 fault, caught at ship time.
tree_files = set(os.listdir(FISH))
for n in sorted(art_in_zip):
    f = n.rsplit('/', 1)[-1]
    stem = stem_of(f)
    base = base_of(stem)
    if stem and base not in CATALOG and f not in tree_files:
        print('DEAD ART in the ZIP, not even in the tree:', f)
        orphans.append(n)
for f in orphans:
    print('DEAD ART in images/fish - no catalog stem loads it:', f)
print(f'zip-vs-tree art: checked={checked} mismatch={bad} gate-fail={gate} not-in-zip={miss} '
      f'debit-while-held-out={gate_debt} dead-art={len(orphans)}')
sys.exit(1 if (bad or gate or orphans) else 0)
