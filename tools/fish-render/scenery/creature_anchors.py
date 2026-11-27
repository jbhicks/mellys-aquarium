"""creature_anchors.py - derive and check the creature burrow anchors against the built layers.

WHY (LIFE-RUNTIME-PARK, DECISION-LOG 2026-11-22 rulings 3/6, re-run 2026-11-23). The
Phase-8 creature engine picked its sand holes from a hand-listed table in main.brs
(`ctx.creatureHoles = [180, 420, 660, 900, 1140]`) that predated every reef since.
Measured against the DEPLOYED scenery bytes, three of the five sit inside the
foreground rock - the eel draws at z 20, the fg frames at z 36/37, so those colonies
are buried behind the rock: the animal is invisible while the code believes it is
on screen. Same silent-drift class REEF-05 item 6 fixed for fish anchors, fixed here
for creatures: the runtime reads generated data (`images/creatures/manifest.json`),
this tool derives it from the shipped layer bytes, and --check re-derives it after
any scenery change. The generator IMPORTS reef_anchors and never edits it, so both
tools judge one alpha/surface law over one set of bytes (octopus-manifest precedent
for the generated placement file, DECISION-LOG option C).

Law per burrow (720p design coords, screen space). The silhouette is the promoted
creature sheet's own alpha at the runtime scale - parsed from artSetForCreature in
main.brs, currently 1:1 with the shipped sheet (LIFE-01) - dilated by the sway
envelope the engine animates (+-4 px x, +-2 px y), not a guess:
  mouth       the burrow mouth (the sprite's bottom edge) sits on SANDB material:
              sand alpha >= 0.5 over the whole mouth window, no reef material there
  collar      the reef foot is COLLAR_PX or more ABOVE the mouth, so the hole is
              dug in open sand, not at the rock's edge (the "growing out of the
              rock" read the old placement produced)
  visible     NO foreground material (the layers/sprite slots whose scene z is
              greater than the creature z) may cover the extended silhouette -
              that is what convicts the hand-listed holes at x 180 and 1140
  behind      at most ROCK_CAP of the silhouette may have reef material behind it:
              a colony on the sand shelf may rise against the rock face, a colony
              that disappears into it is a placement error
  frame       the extended silhouette stays inside the frame with FRAME_MARGIN px
              (no decorative plane edge ends inside the frame)
  colony      members are >= SPACING_PX apart on ONE sand level (a flat bed), each
              member carrying its own `facing` (ruling 3: per-anchor from day one)

Usage: python creature_anchors.py [--write|--check|--check-legacy|--report]
  --write          derive the colony and write images/creatures/manifest.json
  --check          assert every anchor in the generated manifest still passes the
                   laws against the CURRENT shipped bytes; exit 1 on any miss
  --check-legacy   run the same laws over the hand-listed table in the pinned
                   pre-deletion commit - the "before" record, as reef_anchors does
  --report         print the measured colony table without writing
Exit 0 iff every checked anchor hits.
"""
import argparse
import json
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import reef_anchors as reef  # noqa: E402  (imported, never edited)

SCENE = os.path.join(ROOT, 'images', 'scenery')
CREATURES = os.path.join(ROOT, 'images', 'creatures')
OUT_JSON = os.path.join(CREATURES, 'manifest.json')
CAT_BRS = os.path.join(ROOT, 'source', 'fish_catalog.brs')
MAIN_BRS = os.path.join(ROOT, 'source', 'main.brs')
W, H = reef.W, reef.H

# ----------------------------------------------------------------- law constants
COLLAR_PX = 24          # open sand between the reef foot and the burrow mouth
FRAME_MARGIN = 8        # the extended silhouette stays this far inside the frame
BOTTOM_MARGIN = 10      # ... and this far above the bottom edge (the tank's lip)
ROCK_CAP = 60.0         # max % of the silhouette allowed to have reef behind it
SPACING_PX = 160        # REEF-07 law (2026-11-24, PLAN.md S1): measured colony spacing from
                        # the picked refs (Bali/C-Maldives nearest pairs >= ~0.83x extended
                        # emergence; 0.87 x the 183 px extended cell at runtime scale). The
                        # old 76 was only the sway-envelope floor (widest body 74 px) - a
                        # picket fence, denser than every pair the refs show. STRICTER.
COLONY_SIZE = 4         # members the 160 px law fits on the sand shelf (the runtime cap in
                        # spawnCreature stays 6; a smaller derived colony is simply fewer
                        # burrows - the engine spawns at free burrows only)
Y_STEP = 2              # search resolution for the colony level (px)
X_STEP = 2              # search resolution across the shelf (px)
LAW_X_STRIDE = 3        # law-pass resolution: every 3rd shelf column (derive only)
SWAY_X = 4              # updateCreature sway envelope: +-3 px + int() truncation
SWAY_Y = 2
MOUTH_ROWS = 6          # bottom rows of the body that form the burrow mouth

# The last commit that still held the hand-listed holes (they are deleted by this
# slice, ruling 6). Pinned like reef_anchors.LEGACY_COMMIT so --check-legacy keeps
# reporting the "before" numbers after the table is gone.
LEGACY_COMMIT = '35566f1'
# Legacy spawn math (fish_behavior.brs @ LEGACY_COMMIT): hy = ctx.H*0.80 - fh*0.5,
# fh = 206 * 1.22 -> the sprite TOP; the burrow mouth (cell bottom) is at 702.
LEGACY_BASE_Y = 702.0


# ------------------------------------------------------------------ shipped bytes
def layer_alpha(names, scene_dir=None):
    """Union alpha of the named SHIPPED scenery layers (reef_anchors' canvas)."""
    return reef.alpha_canvas(names, scene_dir=scene_dir)


def bottom_rows(A):
    """Last opaque row per column (-1 where the column has nothing opaque)."""
    bot = np.full(W, -1, np.int32)
    for c in range(W):
        rows = np.nonzero(A[:, c] > 0.5)[0]
        if len(rows):
            bot[c] = rows[-1]
    return bot


def scene_src(path):
    return open(path, encoding='utf-8').read()


def creature_rows():
    """creatureCatalog() rows: the runtime's own size/z facts for each species."""
    src = scene_src(CAT_BRS)
    m = re.search(r'function creatureCatalog\(\) as object(.*?)end function', src, re.S)
    if not m:
        return {}
    out = {}
    pat = re.compile(r'name: "([^"]+)", file: "([^"]+)", frames: (\d+), fw: (\d+), fh: (\d+),'
                     r'.*?z: (\d+)', re.S)
    for mm in pat.finditer(m.group(1)):
        out[mm.group(2)] = dict(name=mm.group(1), file=mm.group(2), frames=int(mm.group(3)),
                                fw=int(mm.group(4)), fh=int(mm.group(5)), z=int(mm.group(6)))
    return out


def creature_scale():
    """The creature art scale, PARSED from artSetForCreature in main.brs.

    The creature art scale is parsed from the runtime, not assumed from
    depthBuckets() (LIFE-01: creature art is 1:1 with the shipped sheet; the
    near bucket's scale is a fish depth cue only). If the runtime ever scales
    creature art by a bucket again this aborts rather than record anchors
    measured against a dead contract (manifest_build.py yaw_laws precedent).
    """
    src = scene_src(MAIN_BRS)
    m = re.search(r'function artSetForCreature\(.*?\nend function', src, re.S)
    if not m:
        sys.exit('artSetForCreature: creature scale law moved - re-derive before recording it')
    # judge CODE, not prose: an apostrophe-led BrightScript comment that merely
    # names bk.scale must not convict the runtime (the LIFE-01 note in that
    # function does exactly that).
    code = '\n'.join(l.split("'")[0] for l in m.group(0).splitlines())
    if 'bk.scale' in code or 'scaledSheet' in code:
        sys.exit('artSetForCreature: REGRESSION - creature art is scaled by a depth '
                 'bucket again (bk.scale/scaledSheet); the LIFE-01 law is 1:1 with the '
                 'shipped sheet, and these anchors are measured against that law')
    if 'bm = raw' not in code:
        sys.exit('artSetForCreature: creature scale law moved - re-derive before recording it')
    return 1.0


def scene_z():
    """main.brs sceneZ(): the compositor z of every scene layer/sprite slot."""
    src = scene_src(MAIN_BRS)
    m = re.search(r'function sceneZ\(\) as object\s*return \{([^}]*)\}', src, re.S)
    if not m:
        return {}
    return {k.strip(): float(v) for k, v in
            (p.split(':') for p in m.group(1).split(',') if ':' in p)}


def scene_manifest(scene_dir=None):
    sdir = scene_dir or SCENE
    man_path = os.path.join(sdir, 'manifest.json')
    if not os.path.exists(man_path):
        man_path = os.path.join(SCENE, 'manifest.json')
    return json.load(open(man_path))


def occluder_canvas(man, z_map, creature_z, scene_dir=None):
    """Alpha of everything the scene draws IN FRONT of a creature at `creature_z`.

    Layers and sprite slots both carry a z in main.brs sceneZ(); a creature sprite is
    just another sprite, so "foreground" is a measured relation, not a layer name.
    """
    sdir = scene_dir or SCENE
    acc = np.zeros((H, W), np.float32)
    for nm, L in man['layers'].items():
        z = z_map.get(nm)
        if z is None or z <= creature_z:
            continue
        acc = np.maximum(acc, layer_alpha([nm], scene_dir=sdir))
    for ins in man['instances']:
        z = z_map.get(ins['slot'])
        if z is None or z <= creature_z:
            continue
        sp = man['sprites'][ins['sprite']]
        fpath = os.path.join(sdir, sp['file'])
        if not os.path.exists(fpath):
            fpath = os.path.join(SCENE, sp['file'])
        a = np.asarray(Image.open(fpath).convert('RGBA'))[:, :, 3]
        a = a[:sp['frame_h'], :sp['frame_w']].astype(np.float32) / 255
        x, y = int(ins['x']), int(ins['y'])
        h, w = min(a.shape[0], H - y), min(a.shape[1], W - x)
        if h <= 0 or w <= 0:
            continue
        acc[y:y + h, x:x + w] = np.maximum(acc[y:y + h, x:x + w], a[:h, :w])
    return acc


# --------------------------------------------------------------------- silhouette
def silhouette(file, frames, fw, fh, scale):
    """The creature's own opaque mask at runtime size, as its sway envelope.

    The tall frames are the worst case for occlusion/frame laws; the peek frame is a
    subset of them, the empty frame carries no pixels at all. updateCreature then
    rocks the sprite +-3 px x / +-1.5 px y, so the mask is dilated by SWAY_X/SWAY_Y.
    """
    path = os.path.join(CREATURES, file + '_r.png')
    if not os.path.exists(path):
        return None
    a = np.asarray(Image.open(path).convert('RGBA'))[:, :, 3]
    if a.shape[1] != fw * frames or a.shape[0] != fh:
        return None                      # sheet does not match the catalog row
    per = [a[:, i * fw:(i + 1) * fw] for i in range(frames)]
    tall = per[0]
    for cell in per[1:]:
        tall = np.maximum(tall, cell)
    w, h = int(round(fw * scale)), int(round(fh * scale))
    m = np.asarray(Image.fromarray(tall).resize((w, h), Image.LANCZOS)) > 40
    pad = np.zeros((h + 2 * SWAY_Y, w + 2 * SWAY_X), bool)
    pad[SWAY_Y:SWAY_Y + h, SWAY_X:SWAY_X + w] = m
    env = m.copy()
    for oy in (-SWAY_Y, 0, SWAY_Y):
        for ox in (-SWAY_X, 0, SWAY_X):
            env |= pad[SWAY_Y + oy:SWAY_Y + oy + h, SWAY_X + ox:SWAY_X + ox + w]
    rows = []
    for yy in range(h):
        idx = np.nonzero(env[yy])[0]
        if len(idx):
            rows.append((yy, int(idx.min()), int(idx.max()) + 1))
    if not rows:
        return None
    return dict(mask=env, rows=rows, w=w, h=h, top=rows[0][0], base=rows[-1][0])


def _foot_at(a0, a1, foot):
    a0, a1 = max(0, a0), min(W, a1)
    f = foot[a0:a1]
    f = f[f >= 0]
    return int(f.max()) if len(f) else -1


# --------------------------------------------------------------------- the laws
def laws(x, base_y, sil, sand, rock, occl, foot):
    """Measure one candidate burrow. Returns (ok, reason, numbers).

    Every measurable number (occl %, behind %) is computed even when an earlier law
    already failed, so --check-legacy reports the conviction evidence for holes that
    fail on a different law (x=180: the mouth is under the rock AND the body is).
    """
    left = int(x - sil['w'] / 2.0)        # runtime does int(c.x) of the same value
    top = int(base_y - sil['h'])
    n = dict(left=left, top=top)
    if not sil['rows']:
        return False, 'empty silhouette', n
    # frame law
    if left < FRAME_MARGIN or left + sil['w'] > W - FRAME_MARGIN:
        return False, 'silhouette leaves the frame edge', n
    if top < FRAME_MARGIN:
        return False, 'head leaves the frame top', n
    if base_y > H - BOTTOM_MARGIN:
        return False, 'burrow leaves the frame bottom', n
    # mouth law: the burrow mouth is the bottom edge of the extended silhouette
    my0 = max(0, top + sil['base'] - MOUTH_ROWS)
    my1 = min(H - 1, top + sil['base'])
    mx0 = left + min(a0 for yy, a0, _ in sil['rows'] if yy >= sil['base'] - MOUTH_ROWS)
    mx1 = left + max(a1 for yy, _, a1 in sil['rows'] if yy >= sil['base'] - MOUTH_ROWS)
    fails = []
    if my1 <= my0 or mx1 <= mx0:
        return False, 'degenerate mouth window', n
    if sand[my0:my1 + 1, mx0:mx1].min() < 0.5:
        fails.append('mouth is not on sand material')
    if rock[my0:my1 + 1, mx0:mx1].max() >= 0.5:
        fails.append('reef material at the burrow mouth')
    # collar law: open sand between the reef foot and the mouth
    f = _foot_at(mx0, mx1, foot)
    n['collar'] = int(base_y - f) if f >= 0 else 9999
    if f >= 0 and (base_y - f) < COLLAR_PX:
        fails.append('mouth within %d px of the reef foot (needs %d)'
                     % (int(base_y - f), COLLAR_PX))
    # visibility + reef-behind, measured on the extended silhouette itself
    tot = occl_px = rock_px = 0
    for yy, a0, a1 in sil['rows']:
        sy = top + yy
        if sy < 0 or sy >= H:
            continue
        idx = np.nonzero(sil['mask'][yy, a0:a1])[0] + a0 + left
        if not len(idx):
            continue
        idx = idx[(idx >= 0) & (idx < W)]
        if not len(idx):
            continue
        tot += len(idx)
        occl_px += int((occl[sy, idx] > 0.5).sum())
        rock_px += int((rock[sy, idx] > 0.5).sum())
    if not tot:
        return False, 'silhouette has no in-frame pixels', n
    n['px'] = tot
    n['occl'] = 100.0 * occl_px / tot
    n['behind'] = 100.0 * rock_px / tot
    if occl_px:
        fails.append('hidden by foreground material (%.1f%% of the body)' % n['occl'])
    if n['behind'] > ROCK_CAP:
        fails.append('reef behind %.1f%% of the body (cap %.0f%%)' % (n['behind'], ROCK_CAP))
    if fails:
        return False, '; '.join(fails), n
    return True, 'on sand, visible, reef behind %.1f%%' % n['behind'], n


# --------------------------------------------------------------------- derivation
def _open_sand_span(x0, x1, base, sand, rock):
    """Columns of open sand to the left / right of a burrow at the mouth row."""
    row = int(min(H - 1, max(0, base - 2)))
    left = right = 0
    x = int(x0)
    while x >= 0:
        if sand[row, x] < 0.5 or rock[row, x] >= 0.5:
            break
        left += 1
        x -= 1
    x = int(x1)
    while x < W:
        if sand[row, x] < 0.5 or rock[row, x] >= 0.5:
            break
        right += 1
        x += 1
    return left, right


def facing_for(x, base, sil, sand, rock):
    """Ruling 3: facing is measured, not uniform. An eel faces the side that has the
    more open sand next to its burrow; a tie faces right (the canonical `_r` sheet).
    """
    half = int(sil['w'] / 2.0) + 2
    left_gap, right_gap = _open_sand_span(x - SPACING_PX, x - half, base, sand, rock)
    r0, r1 = _open_sand_span(x + half, x + SPACING_PX, base, sand, rock)
    left_gap += r0
    right_gap += r1
    if left_gap > right_gap * 1.15:
        return -1
    return 1


def cheap_ok_map(base, sil, sand, rock, foot):
    """Vectorised mouth/collar/frame screen for every shelf column at this level.

    The expensive laws (per-pixel occlusion / reef-behind) then run only on the
    survivors - the same shape reef_anchors gets away with for its point laws.
    """
    mm0, mm1 = sil['base'] - MOUTH_ROWS, sil['base']
    bot = [(a0, a1) for (yy, a0, a1) in sil['rows'] if yy >= mm0]
    if not bot:
        return None, None
    ma0 = min(a0 for a0, _ in bot)
    ma1 = max(a1 for _, a1 in bot)
    ww = max(1, ma1 - ma0)
    d = (sil['w'] + 1) // 2                    # cell left = x - d (runtime int())
    xs = np.arange(d + FRAME_MARGIN, W - d - FRAME_MARGIN - ww, X_STEP)
    lefts = xs - d
    top = base - sil['h']
    if top < FRAME_MARGIN or base > H - BOTTOM_MARGIN:
        return xs, np.zeros(len(xs), bool)
    y0, y1 = max(0, top + mm0), min(H - 1, top + mm1)
    rows = np.arange(y0, y1 + 1)
    sw_s = np.lib.stride_tricks.sliding_window_view(sand, ww, axis=1)
    sw_r = np.lib.stride_tricks.sliding_window_view(rock, ww, axis=1)
    s_ok = sw_s[rows[:, None], lefts[None, :]].min(axis=(0, 2)) >= 0.5
    r_ok = sw_r[rows[:, None], lefts[None, :]].max(axis=(0, 2)) < 0.5
    sw_f = np.lib.stride_tricks.sliding_window_view(foot.astype(np.float64), ww)
    f = sw_f[lefts].max(axis=1)
    c_ok = (f < 0) | ((base - f) >= COLLAR_PX)
    return xs, s_ok & r_ok & c_ok


def derive_colony(sil, sand, rock, occl, foot, wanted=COLONY_SIZE):
    """Find the widest sand shelf that passes the laws and lay one colony on it.

    The level (base y) is shared by every member - a garden-eel bed is flat sand -
    and every level with room is measured, so the colony lands on the widest open
    shelf, not at the rock's edge. Members sit at least SPACING_PX apart.
    """
    levels = []
    for base in range(H - BOTTOM_MARGIN, sil['h'] + FRAME_MARGIN - 1, -Y_STEP):
        xs, ok = cheap_ok_map(base, sil, sand, rock, foot)
        if xs is None or xs[ok].shape[0] < wanted * LAW_X_STRIDE:
            continue
        survivors = []
        for x in xs[ok][::LAW_X_STRIDE]:
            good, _, n = laws(int(x), base, sil, sand, rock, occl, foot)
            if good:
                survivors.append((int(x), n['behind']))
        if len(survivors) >= wanted:
            levels.append((base, survivors))
    if not levels:
        return None
    base, survivors = max(levels, key=lambda bs: (len(bs[1]),
                                                  -sum(v for _, v in bs[1]) / len(bs[1])))
    # longest contiguous run of verified columns, then wanted members spaced
    # >= SPACING_PX apart, centred in the run
    pts = [x for x, _ in survivors]
    runs, s, p = [], pts[0], pts[0]
    for v in pts[1:]:
        if v - p > X_STEP * LAW_X_STRIDE:
            runs.append((s, p))
            s = v
        p = v
    runs.append((s, p))
    x0, x1 = max(runs, key=lambda r: r[1] - r[0])
    span = (wanted - 1) * SPACING_PX
    if x1 - x0 < span:
        return None
    c0 = int(round((x0 + x1) / 2.0 - span / 2.0))
    verified = set(pts)
    anchors = []
    for i in range(wanted):
        want = c0 + i * SPACING_PX
        x = min((abs(v - want), v) for v in verified if abs(v - want) <= SPACING_PX)[1] \
            if any(abs(v - want) <= SPACING_PX for v in verified) else want
        good, why, n = laws(x, base, sil, sand, rock, occl, foot)
        if not good:
            continue
        anchors.append(dict(x=float(x), y=float(base), facing=facing_for(x, base, sil, sand, rock),
                            behind=round(n['behind'], 1), collar=n['collar']))
    if len(anchors) < 2:
        return None
    return dict(base_y=base, anchors=anchors, run=(int(x0), int(x1)))


# ------------------------------------------------------------------------ output
def legacy_holes():
    """The hand-listed table from the pinned pre-deletion commit (the 'before')."""
    try:
        src = subprocess.run(['git', '-C', ROOT, 'show', '%s:source/main.brs' % LEGACY_COMMIT],
                             capture_output=True, text=True).stdout
    except OSError:
        return []
    m = re.search(r'ctx\.creatureHoles = \[([0-9, ]+)\]', src)
    if not m:
        return []
    return [float(v) for v in m.group(1).split(',')]


def build_manifest(sil_row, colony):
    return {
        "generated_by": "tools/fish-render/scenery/creature_anchors.py --write",
        "law": ("burrow mouth on shipped sand material with >= %d px of open sand below the "
                "reef foot; zero foreground (higher-z) coverage of the extended silhouette; "
                "reef material behind <= %.0f%% of the body; silhouette inside the frame; "
                "colony members %d px apart on one level. Measured at 720p design coords "
                "against images/scenery/manifest.json layers, sway envelope included."
                % (COLLAR_PX, ROCK_CAP, SPACING_PX)),
        "screen": [W, H],
        "runtime": "multiply x/y by ctx.scale; y is the burrow mouth (the sprite's bottom "
                   "edge); facing -1 loads the _l sheet, +1 the _r sheet",
        "colonies": [
            {
                "file": sil_row['file'],
                "name": sil_row['name'],
                "z": sil_row['z'],
                "site": "sand shelf x %d..%d, level y %d" % (colony['run'][0], colony['run'][1],
                                                             colony['base_y']),
                "anchors": [
                    {"x": a['x'], "y": a['y'], "facing": a['facing'],
                     "reef_behind_pct": a['behind'], "collar_px": a['collar']}
                    for a in colony['anchors']
                ],
            }
        ],
    }


def read_manifest():
    if not os.path.exists(OUT_JSON):
        return None
    try:
        return json.load(open(OUT_JSON))
    except ValueError:
        return 'invalid'


# --------------------------------------------------------------------- the checker
def check(man, label, sil, sand, rock, occl, foot, row):
    rows, bad = [], 0
    for col in man.get('colonies', []):
        if col.get('file') != row['file']:
            print('  %s: colony for a file this catalog row does not judge (skipped)'
                  % col.get('file'))
            continue
        for a in col.get('anchors', []):
            if a.get('facing') not in (-1, 1):
                rows.append((col.get('file'), a.get('x'), a.get('y'), a.get('facing'),
                             False, 'facing is not -1/+1 (ruling 3)'))
                bad += 1
                continue
            ok, why, n = laws(a['x'], a['y'], sil, sand, rock, occl, foot)
            rows.append((col.get('file'), a['x'], a['y'], a['facing'], ok, why))
            bad += 0 if ok else 1
    print('%s: %d anchors, %d hit, %d MISS' % (label, len(rows), len(rows) - bad, bad))
    for f, x, y, fc, ok, why in rows:
        if not ok:
            print('  MISS %-12s (%4.0f,%4.0f) facing %s  %s' % (f, x, y, fc, why))
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--check-legacy', action='store_true')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--report', action='store_true', help='print the measured colony table')
    ap.add_argument('--scenery-dir', default=SCENE, help='scenery directory (default: images/scenery)')
    a = ap.parse_args()

    cats = creature_rows()
    if not cats:
        print('no creatureCatalog() rows in source/fish_catalog.brs')
        return 1
    scale = creature_scale()
    z_map = scene_z()
    man_scene = scene_manifest(scene_dir=a.scenery_dir)

    row = cats['garden_eel']
    sil = silhouette(row['file'], row['frames'], row['fw'], row['fh'], scale)
    if sil is None:
        print('creature sheet missing or mismatched: images/creatures/%s_r.png '
              '(%d frames x %dx%d)' % (row['file'], row['frames'], row['fw'], row['fh']))
        return 1

    sand = layer_alpha(['sand_floor'], scene_dir=a.scenery_dir)
    mid = layer_alpha(['mid_reef'], scene_dir=a.scenery_dir)
    occl = occluder_canvas(man_scene, z_map, row['z'], scene_dir=a.scenery_dir)
    rock = np.maximum(mid, layer_alpha([nm for nm in ('fg_left', 'fg_right')
                                        if nm in man_scene['layers']], scene_dir=a.scenery_dir))
    foot = bottom_rows(rock)
    print('judged bytes: reef foot %d..%d, foreground occluders cover %d px'
          % (int(foot[foot >= 0].min()), int(foot.max()), int((occl > 0.5).sum())))
    print('creature %s: runtime cell %dx%d at creature scale %.2f (1:1 sheet, parsed '
          'from artSetForCreature), envelope %d rows (body %d px wide), z=%d'
          % (row['file'], sil['w'], sil['h'], scale, len(sil['rows']),
             max(a1 - a0 for _, a0, a1 in sil['rows']), row['z']))

    fails = 0
    if a.check_legacy:
        holes = legacy_holes()
        if not holes:
            print('legacy hand-listed holes not found at %s (nothing to convict)' % LEGACY_COMMIT)
        else:
            print('legacy table (%s, mouth y=%d): %s'
                  % (LEGACY_COMMIT, LEGACY_BASE_Y, [int(h) for h in holes]))
            bad = 0
            for x in holes:
                ok, why, n = laws(x, LEGACY_BASE_Y, sil, sand, rock, occl, foot)
                tag = 'OK  ' if ok else 'MISS'
                extra = ''
                if 'occl' in n:
                    extra = '  [%.1f%% of the body behind fg rock]' % n['occl']
                print('  %s x=%4.0f  %s%s' % (tag, x, why, extra))
                bad += 0 if ok else 1
            print('legacy holes: %d of %d fail the sand law' % (bad, len(holes)))
            # (informational: the record exists to show they fail - the gate is --check)
    colony = None
    if a.write or a.report:
        colony = derive_colony(sil, sand, rock, occl, foot)
        if colony is None:
            print('no sand shelf passes the creature laws - NOT writing a manifest')
            return 1
        print('colony level y=%d in x %d..%d' % (colony['base_y'], colony['run'][0],
                                                 colony['run'][1]))
        for an in colony['anchors']:
            print('  x=%4.0f y=%3.0f facing %+d  reef behind %4.1f%%  collar %d px'
                  % (an['x'], an['y'], an['facing'], an['behind'], an['collar']))
    if a.write:
        out = build_manifest(row, colony)
        if not os.path.exists(CREATURES):
            os.makedirs(CREATURES)
        with open(OUT_JSON, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(out, f, indent=1)
            f.write('\n')
        print('wrote', os.path.relpath(OUT_JSON, ROOT), '- level y %d, %d anchors in x %d..%d'
              % (colony['base_y'], len(colony['anchors']), colony['run'][0], colony['run'][1]))
        fails += check(read_manifest(), 'generated anchors', sil, sand, rock, occl, foot, row)
    if a.check and not a.write:
        g = read_manifest()
        if g is None:
            print('no generated anchors - run --write first')
            return 1
        if g == 'invalid':
            print('images/creatures/manifest.json does not parse')
            return 1
        fails += check(g, 'shipped anchors (images/creatures/manifest.json)',
                       sil, sand, rock, occl, foot, row)
    if not (a.check or a.check_legacy or a.write or a.report):
        print('nothing requested (use --check, --check-legacy or --write)')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
