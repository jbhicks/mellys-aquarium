"""reef_anchors.py - derive and check the reef anchors against the built layers.

WHY (REEF-05 item 6, 2026-11-16). Graze spots, hide spots, the cleaner station
and the territory zones were hand-listed 720p pixel coordinates. When a colony
moves - and the mid band has moved twice this week - nothing recomputes them, so
a fish can end up grazing empty water. This tool reads the SHIPPED layer bytes
and:

  --check          assert every anchor in source/reef_anchors.brs still sits on
                   reef material (law per role, below); exit 1 on any miss
  --check-legacy   same laws against the hand-listed tables in git HEAD
                   (source/fish_behavior.brs + source/main.brs) - the "before"
  --write          re-derive the anchors from the layers and write
                   source/reef_anchors.brs (the runtime tables read it)

Law per role (720p design coords, screen space):
  graze side   reef alpha at the point (the mouth touches the face) with open
               water 14 px in front of `face`
  graze top    the point is within 6 px of the reef's first opaque row in its
               column (grazed from above, nose-down)
  hide         reef alpha at the point AND >= 50 px of opaque reef below it
  cleaner      open water at the point, reef surface 8..80 px below
  station      point 0..12 px above the surface and `top` matches the surface
  zone         open water at the point, reef surface <= 80 px below

Usage: python reef_anchors.py [--check|--check-legacy|--write]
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
SCENE = os.path.join(ROOT, 'images', 'scenery')
OUT_BRS = os.path.join(ROOT, 'source', 'reef_anchors.brs')
W, H = 1280, 720


def alpha_canvas(names, scene_dir=None):
    """Union alpha of the named layers at 720p screen resolution."""
    sdir = scene_dir or SCENE
    man_path = os.path.join(sdir, 'manifest.json')
    if not os.path.exists(man_path):
        man_path = os.path.join(SCENE, 'manifest.json')
    man = json.load(open(man_path))
    acc = np.zeros((H, W), np.float32)
    for nm in names:
        L = man['layers'][nm]
        fpath = os.path.join(sdir, L['file'])
        if not os.path.exists(fpath):
            fpath = os.path.join(SCENE, L['file'])
        a = np.asarray(Image.open(fpath).convert('RGBA'))[:, :, 3]
        a = a.astype(np.float32) / 255
        x, y = L['x'], L['y']
        sc = L.get('scale', 1)
        if sc != 1:                                  # stored half-res: draw 2x
            a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize(
                (a.shape[1] * sc, a.shape[0] * sc), Image.BILINEAR)).astype(np.float32) / 255
        h, w = min(a.shape[0], H - y), min(a.shape[1], W - x)
        acc[y:y + h, x:x + w] = np.maximum(acc[y:y + h, x:x + w], a[:h, :w])
    return acc


def surfaces(A):
    """First opaque row per column (-1 where the column has no reef)."""
    top = np.full(W, -1, np.int32)
    for c in range(W):
        rows = np.nonzero(A[:, c] > 0.5)[0]
        if len(rows):
            top[c] = rows[0]
    return top


# ------------------------------------------------------------------ parsing
LEGACY_COMMIT = 'c660e44'   # the commit before the anchors were derived (the 'before' record)


def legacy_tables():
    """Read the hand-listed tables out of LEGACY_COMMIT (the 'before' state).

    Pinned rather than HEAD: once the runtime reads the generated file there are
    no hand-listed tables left in HEAD, so --check-legacy would silently report
    zero anchors.
    """
    def show(path):
        return subprocess.run(['git', '-C', ROOT, 'show', '%s:%s' % (LEGACY_COMMIT, path)],
                              capture_output=True, text=True).stdout
    beh = show('source/fish_behavior.brs')
    main = show('source/main.brs')

    def fn_body(src, name):
        m = re.search(r'function %s\(\) as object(.*?)end function' % name, src, re.S)
        return m.group(1) if m else ''

    pat = re.compile(r'\{ x: ([\d.]+), y: ([\d.]+)(?:, mode: (\d+), face: (-?\d+))?')
    def points(src, name, with_mode=False):
        out = []
        for m in pat.finditer(fn_body(src, name)):
            d = dict(x=float(m.group(1)), y=float(m.group(2)))
            if with_mode and m.group(3) is not None:
                d['mode'] = int(m.group(3)); d['face'] = int(m.group(4))
            out.append(d)
        return out

    st = re.search(r'function stationSpot\(\) as object(.*?)end function', main, re.S)
    station = None
    if st:
        m = re.search(r'\{ x: ([\d.]+), y: ([\d.]+), top: ([\d.]+)', st.group(1))
        if m:
            station = dict(x=float(m.group(1)), y=float(m.group(2)), top=float(m.group(3)))
    return dict(graze=points(beh, 'grazeSpots', True), cleaner=points(beh, 'cleanerWaypoints'),
                hide=points(beh, 'hideSpots'), zones=points(beh, 'territoryZones'),
                station=station)


def generated_tables():
    """Read the generated tables back out of source/reef_anchors.brs."""
    if not os.path.exists(OUT_BRS):
        return None
    src = open(OUT_BRS, encoding='utf-8').read()

    def body(name):
        m = re.search(r'function %s\(\) as object(.*?)end function' % name, src, re.S)
        return m.group(1) if m else ''

    pat = re.compile(r'\{ x: ([\d.]+), y: ([\d.]+)(?:, mode: (\d+), face: (-?\d+))?')
    def points(name, with_mode=False):
        out = []
        for m in pat.finditer(body(name)):
            d = dict(x=float(m.group(1)), y=float(m.group(2)))
            if with_mode and m.group(3) is not None:
                d['mode'] = int(m.group(3)); d['face'] = int(m.group(4))
            out.append(d)
        return out
    st = re.search(r'return \{ x: ([\d.]+), y: ([\d.]+), top: ([\d.]+) \}', body('reefAnchorStation'))
    return dict(graze=points('reefAnchorGraze', True), cleaner=points('reefAnchorCleaner'),
                hide=points('reefAnchorHide'), zones=points('reefAnchorZones'),
                station=dict(x=float(st.group(1)), y=float(st.group(2)), top=float(st.group(3))) if st else None)


# ------------------------------------------------------------------ laws
def hit(role, a, A, top):
    x, y = int(round(a['x'])), int(round(a['y']))
    if not (0 <= x < W and 0 <= y < H):
        return False, 'outside the frame'
    if role == 'graze' and a.get('mode', 0) == 1:
        on = A[max(0, y - 3):y + 4, max(0, x - 3):x + 4].max() > 0.5
        face = a.get('face', 1) or 1
        fx = min(W - 1, max(0, x + face * 14))
        open_side = A[y, fx] < 0.2
        return (on and open_side), 'on face %s, open approach %s' % (on, open_side)
    if role == 'graze':
        s = top[x]
        return (s >= 0 and abs(y - s) <= 6), 'surface %s' % (s if s >= 0 else 'none')
    if role == 'hide':
        s = top[x]
        below = int((A[y:, x] > 0.5).sum())
        return (s >= 0 and below >= 50), 'opaque below %d px' % below
    if role in ('cleaner', 'zone'):
        s = top[x]
        open_pt = A[max(0, y - 2):y + 3, x].max() < 0.2
        drop = (s - y) if s >= 0 else -9999        # + = the point hovers ABOVE the reef
        ok = open_pt and (8 <= drop <= 80 if role == 'cleaner' else 0 < drop <= 80)
        return ok, 'open %s, surface %d px below' % (open_pt, drop)
    if role == 'station':
        s = top[x]
        near = s >= 0 and 0 <= (s - y) <= 12
        topok = s >= 0 and abs(a.get('top', -999) - s) <= 2
        return (near and topok), 'surface %s, top field %s' % (s, a.get('top'))
    return False, 'unknown role'


def check(tables, label, A, top):
    rows, bad = [], 0
    for role in ('graze', 'hide', 'cleaner', 'zone', 'station'):
        items = tables.get(role)
        if not items:
            continue
        if role == 'station':
            items = [items]
        for a in items:
            ok, why = hit(role, a, A, top)
            rows.append((role, a.get('x'), a.get('y'), ok, why))
            bad += 0 if ok else 1
    print('%s: %d anchors, %d hit, %d MISS' % (label, len(rows), len(rows) - bad, bad))
    for role, x, y, ok, why in rows:
        if not ok:
            print('  MISS %-8s (%4.0f,%4.0f)  %s' % (role, x, y, why))
    return bad


# ------------------------------------------------------------------ derive
def derive(A, top, legacy):
    """Re-derive every anchor from the layer surface profile."""
    surf = top.copy()
    valid = surf >= 0

    def nearest_column(x, max_d=120):
        x = int(np.clip(round(x), 0, W - 1))
        if valid[x]:
            return x, int(surf[x])
        for d in range(1, max_d + 1):
            for xx in (x - d, x + d):
                if 0 <= xx < W and valid[xx]:
                    return xx, int(surf[xx])
        return None, None

    def open_below(x, y, need=60):
        x = int(np.clip(round(x), 0, W - 1))
        return A[int(y):int(y) + 4, x].max() < 0.25

    graze, cleaner, hide, zones = [], [], [], []
    for a in legacy['graze']:
        x = a['x']; sx, s = nearest_column(x)
        if s is None:
            continue
        if a.get('mode', 0) == 1:
            # side face: search a small window and flip `face` if needed
            best = None
            for dx in (0, -8, 8, -16, 16, -24, 24, -32, 32):
                xx = sx + dx
                if not (0 <= xx < W) or not valid[xx]:
                    continue
                ss = surf[xx]
                for yy in range(ss + 14, min(H - 2, ss + 90), 4):
                    if A[yy, xx] < 0.5:
                        continue
                    for face in (1, -1):
                        fx = xx + face * 14
                        if 0 <= fx < W and A[yy, fx] < 0.2:
                            best = (xx, yy, face)
                            break
                    if best:
                        break
                if best:
                    break
            if best:
                graze.append(dict(x=float(best[0]), y=float(best[1]), mode=1, face=best[2]))
            else:
                # side-face approach not available: fall back to a top-graze point
                # so the spot stays usable (fish grazes nose-down instead of side-on).
                graze.append(dict(x=float(sx), y=float(s + 4), mode=0, face=0))
        else:                                        # top: 4 px into the surface
            graze.append(dict(x=float(sx), y=float(s + 4), mode=0, face=0))

    for a in legacy['cleaner']:
        sx, s = nearest_column(a['x'])
        if s is None:
            continue
        # hover in open water above the reef; start above surface and drop to clear alpha
        x = float(sx)
        y = max(40.0, float(s - 30))
        while y > 40 and A[int(y), int(x)] > 0.25:
            y -= 4
        cleaner.append(dict(x=x, y=float(y)))

    for a in legacy['hide']:
        def _hide_at(col):
            if not (0 <= col < W) or not valid[col]:
                return None
            yy = int(surf[col]) + 6
            while yy < H - 1 and A[yy, col] < 0.5:
                yy += 2
            if int((A[yy:, col] > 0.5).sum()) >= 50:
                return (float(col), float(yy))
            return None

        sx, s = nearest_column(a['x'])
        chosen = _hide_at(sx) if s is not None else None
        if chosen is None:
            # Anchor column no longer has >= 50 px of real coral below it (e.g. open sand
            # removed from mid_reef): snap to the nearest qualifying coral column spaced
            # apart from existing hide spots so fish hide behind real coral heads.
            x0 = int(np.clip(round(a['x']), 0, W - 1))
            for d in range(1, W):
                for col in (x0 - d, x0 + d):
                    cand = _hide_at(col)
                    if cand and all(abs(cand[0] - h['x']) >= 120.0 for h in hide):
                        chosen = cand
                        break
                if chosen is not None:
                    break
        if chosen is not None:
            hide.append(dict(x=chosen[0], y=chosen[1]))

    for a in legacy['zones']:
        sx, s = nearest_column(a['x'])
        if s is None:
            continue
        x = float(sx)
        y = max(40.0, float(s - 26))
        while y > 40 and A[int(y), int(x)] > 0.25:
            y -= 4
        zones.append(dict(x=x, y=float(y)))

    st = legacy['station']
    sx0 = st['x'] if st else 785.0
    sx, s = nearest_column(sx0)
    station = dict(x=float(sx), y=float(max(24, s - 10)), top=float(s)) if s is not None else st
    return dict(graze=graze, cleaner=cleaner, hide=hide, zones=zones, station=station)


def write_brs(t):
    def pts(items, mode=False):
        if mode:
            return '\n'.join('        { x: %.1f, y: %.1f, mode: %d, face: %d, busy: false }%s'
                             % (a['x'], a['y'], a['mode'], a['face'],
                                ',' if i < len(items) - 1 else '') for i, a in enumerate(items))
        return '\n'.join('        { x: %.1f, y: %.1f }%s'
                         % (a['x'], a['y'], ',' if i < len(items) - 1 else '') for i, a in enumerate(items))

    src = """' GENERATED FILE - do not hand-edit. Produced by
' tools/fish-render/scenery/reef_anchors.py --write, which derives every anchor
' from the shipped layer bytes (REEF-05 item 6: anchors follow geometry).
' Re-run it after any mid/fg layer change; --check asserts the anchors still hit.

function reefAnchorGraze() as object
    return [
%s
    ]
end function

function reefAnchorCleaner() as object
    return [
%s
    ]
end function

function reefAnchorHide() as object
    return [
%s
    ]
end function

function reefAnchorZones() as object
    return [
%s
    ]
end function

function reefAnchorStation() as object
    return { x: %.1f, y: %.1f, top: %.1f }
end function
""" % (pts(t['graze'], True), pts(t['cleaner']), pts(t['hide']), pts(t['zones']),
       t['station']['x'], t['station']['y'], t['station']['top'])
    open(OUT_BRS, 'w', encoding='utf-8', newline='\n').write(src)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--check-legacy', action='store_true')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--scenery-dir', default=SCENE, help='scenery directory (default: images/scenery)')
    a = ap.parse_args()
    # ANCHORS LIVE ON THE MID BAND. The fg_left/fg_right frames are cropped
    # foreground drawn IN FRONT of the fish, so deriving an anchor from them would
    # pin a graze spot to a frame the fish cannot reach (and would make every
    # anchor move whenever the frame art changes - measured 2026-11-16 when a
    # fg_left shoulder landed and seven anchors shifted).
    A = alpha_canvas(['mid_reef'], scene_dir=a.scenery_dir)
    top = surfaces(A)
    print('reef columns with a surface: %d / %d' % (int((top >= 0).sum()), W))
    fails = 0
    if a.check_legacy:
        fails += check(legacy_tables(), 'legacy hand-listed anchors (%s)' % LEGACY_COMMIT, A, top)
    if a.write:
        # Re-derive from the CURRENT tables (the generated file) so the x positions -
        # the composition choices - are preserved and only y is re-derived. The
        # hand-listed git-HEAD tables are only the migration input.
        base = generated_tables() or legacy_tables()
        t = derive(A, top, base)
        write_brs(t)
        print('wrote', os.path.relpath(OUT_BRS, ROOT))
        fails += check(t, 'derived anchors', A, top)
    if a.check and not a.write:
        g = generated_tables()
        if g is None:
            print('no generated anchors - run --write first')
            return 1
        fails += check(g, 'shipped anchors (source/reef_anchors.brs)', A, top)
    if not (a.check or a.check_legacy or a.write):
        print('nothing requested (use --check, --check-legacy or --write)')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
