"""Before/after for a RE-FILMED sheet - the case where the shape itself changed.

WHY THIS EXISTS (cleaner_wrasse round, 2026-11-10): pilot/art_change_ab.py refuses when the sheet
shape changes ("not a resample-level edit") - and a re-film by design changes it (stale 26px
frames became 60px ones). The human still owes the eye verdict on exactly that change: on-screen
size is an art decision the rig cannot measure, and the frame count is the product's gait. So
compose it from the raw sheets: the two strips (before = what the repository last shipped, read
from git HEAD), the distinct-frame count of each (a duplicated frame is a frozen fish), and an
ON-SCREEN row where the new cell, the old cell and two shipped neighbours are drawn at their real
1:1 pixel size - the only view where the size verdict can actually be made.

Every caption number is MEASURED in this run - the sheet stats from the PNGs, and the level
verdict by exec'ing the shipped gate's definitions (the pattern retone_floor_tradeoff.py
established), so the evidence cannot drift from either the art or the instrument.

usage: sheet_refilm_ab.py <stem>            writes shots/B-sheet-refilm-ab-<stem>.png
"""
import hashlib
import io
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
SHOTS = os.path.join(ROOT, 'tools', 'webgl', 'shots')
FISH = os.path.join(ROOT, 'images', 'fish')
GATE = os.path.join(HERE, 'fish_photo_fidelity.py')
FRAMES = 24                                   # the channel contract: fishFrames() in source/main.brs
ZOOM = 4
BG = (24, 30, 38)
INK = (235, 238, 242)

_src = io.open(GATE, encoding='utf-8').read()
CUT = 'rows, missing = [], []'
if CUT not in _src:
    raise SystemExit('the gate no longer contains "%s" - re-point this cut, do not hand-copy its maths' % CUT)
_G = {'__file__': GATE}
exec(compile(_src.split(CUT)[0], GATE, 'exec'), _G)
photo_subject, mask_green_frac, green_pixels = _G['photo_subject'], _G['mask_green_frac'], _G['green_pixels']
sheet_luminance, lum, QS, PHOTO_DIR = _G['sheet_luminance'], _G['lum'], _G['QS'], _G['PHOTO']


def head_img(rel):
    r = subprocess.run(['git', 'show', 'HEAD:' + rel], cwd=ROOT, capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return None
    return Image.open(io.BytesIO(r.stdout)).convert('RGBA')


def cells(arr):
    """Split a sheet RGBA array into FRAMES cells; returns (cells, cell-width px)."""
    cw = arr.shape[1] // FRAMES
    return [arr[:, i * cw:(i + 1) * cw] for i in range(FRAMES)], cw


def n_distinct(cs):
    return len({hashlib.sha1(c.tobytes()).hexdigest() for c in cs})


def zoom(arr, z=ZOOM):
    im = Image.fromarray(arr)
    return im.resize((im.width * z, im.height * z), Image.NEAREST)


def main(stem):
    rel = 'images/fish/%s_r.png' % stem
    new = np.asarray(Image.open(os.path.join(FISH, stem + '_r.png')).convert('RGBA'))
    old_im = head_img(rel)
    if old_im is None:
        raise SystemExit('no HEAD baseline for %s' % rel)
    old = np.asarray(old_im)
    nc, ncw = cells(new)
    oc, usw = cells(old)
    nd, od = n_distinct(nc), n_distinct(oc)
    sheet_lum = float(np.median(lum(new[..., :3])[new[..., 3] >= 250]))
    old_lum = float(np.median(lum(old[..., :3])[old[..., 3] >= 250]))
    # the level verdict, computed live with the gate's own law - for this species AND for the
    # fleet, because the only number that says whether 1.10 is "centred" is the median the shipped
    # gate judges against, and this file must not quote a constant it did not measure
    sub = photo_subject(os.path.join(PHOTO_DIR, stem + '.jpg'))
    sq = np.percentile(lum(new[..., :3])[new[..., 3] >= 250], QS)
    gf = mask_green_frac(sub)
    keep = sub[~green_pixels(sub)]
    r_all = float(np.median(sq / np.maximum(np.percentile(lum(sub), QS), 1e-6)))
    r_fish = float(np.median(sq / np.maximum(np.percentile(lum(keep), QS), 1e-6)))
    fleet_a, fleet_g = [], []
    for f in sorted(os.listdir(FISH)):
        s2 = f[:-len('_r.png')]
        if not f.endswith('_r.png') or s2 not in _G['CATALOG']:
            continue
        p2 = os.path.join(PHOTO_DIR, s2 + '.jpg')
        sub2 = photo_subject(p2) if os.path.exists(p2) else None
        sh2 = sheet_luminance(os.path.join(FISH, f), FRAMES)
        if sub2 is None or sh2 is None:
            continue
        sq2 = np.percentile(sh2, QS)
        k2 = sub2[~green_pixels(sub2)]
        fleet_a.append(float(np.median(sq2 / np.maximum(np.percentile(lum(sub2), QS), 1e-6))))
        fleet_g.append(float(np.median(sq2 / np.maximum(np.percentile(lum(k2), QS), 1e-6))))
    med_a, med_g = float(np.median(fleet_a)), float(np.median(fleet_g))
    print('%s: HEAD %dpx cells, %d/%d distinct, median body luma %.1f' % (stem, usw, od, FRAMES, old_lum))
    print('%s: tree %dpx cells, %d/%d distinct, median body luma %.1f' % (stem, ncw, nd, FRAMES, sheet_lum))
    print('%s: photo mask %.1f%% saturated green; robust all-mask %.3f -> green-rejected %.3f'
          % (stem, gf * 100, r_all, r_fish))

    def strip(arr_cells):
        w, h = arr_cells[0].shape[1], arr_cells[0].shape[0]
        per = 12
        rows = (FRAMES + per - 1) // per
        s = Image.new('RGBA', (per * w, rows * h), (0, 0, 0, 0))
        for i, c in enumerate(arr_cells):
            s.paste(Image.fromarray(c), ((i % per) * w, (i // per) * h))
        return s
    zs, zn = zoom(np.asarray(strip(oc))), zoom(np.asarray(strip(nc)))
    # on-screen row: real 1:1 pixels (doubled ONCE for the eye, and labelled as such), the only
    # scale at which the size verdict is honest
    tiles = [('%s OLD' % stem, oc[6]), ('%s NEW' % stem, nc[6])]
    for nb in ('yellow_tang', 'raccoon_butterfly'):
        p = os.path.join(FISH, nb + '_r.png')
        if os.path.exists(p):
            cs, cw = cells(np.asarray(Image.open(p).convert('RGBA')))
            tiles.append(('%s (%dpx)' % (nb, cw), cs[6]))
    hs = max(t[1].shape[0] for t in tiles) + 30
    ws = sum(t[1].shape[1] + 24 for t in tiles) + 40
    screen = Image.new('RGBA', (ws, hs), (60, 90, 120, 255))
    dr = ImageDraw.Draw(screen)
    x = 12
    for label, arr in tiles:
        screen.paste(Image.fromarray(arr), (x, 26), Image.fromarray(arr))
        dr.text((x, 8), label, fill=INK)
        x += arr.shape[1] + 24
    screen = screen.resize((screen.width * 2, screen.height * 2), Image.NEAREST)
    W = max(zs.width, zn.width, screen.width)
    out = Image.new('RGB', (W, zs.height + zn.height + screen.height + 96), BG)
    dr = ImageDraw.Draw(out)
    y = 4
    dr.text((8, y), '%s RE-FILM - before (git HEAD) above, after (this tree) below  |  before: %d/%d '
            'distinct frames at %dpx  after: %d/%d distinct at %dpx'
            % (stem, od, FRAMES, usw, nd, FRAMES, ncw), fill=INK)
    y += 20
    out.paste(zs, (0, y)); y += zs.height + 6
    dr.text((8, y), 'after (x%d): body luma %.0f was %.0f  |  level vs photo: all-mask %.2f, but the mask is '
            '%.0f%% saturated green reef - vs animal pixels %.2f (fleet medians: all %.2f / corrected %.2f)'
            % (ZOOM, sheet_lum, old_lum, r_all, gf * 100, r_fish, med_a, med_g), fill=INK)
    y += 20
    out.paste(zn, (0, y)); y += zn.height + 6
    dr.text((8, y), 'ON-SCREEN at x2: the size verdict is the human call - the rig measured frames and tone.',
            fill=INK)
    y += 20
    out.paste(screen, (0, y))
    dest = os.path.join(SHOTS, 'B-sheet-refilm-ab-%s.png' % stem)
    out.save(dest)
    print('wrote', os.path.relpath(dest, ROOT).replace(os.sep, '/'))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit('usage: sheet_refilm_ab.py <stem>')
    main(sys.argv[1])
