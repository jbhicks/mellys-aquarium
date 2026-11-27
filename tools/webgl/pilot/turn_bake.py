"""Bake studio turn-sheet art (3 yaw poses 28/58/85deg, fishcore turn convention)
from the pilot negatives, for every filmed species.

Continuity law: the channel keeps the SAME draw size across a flip, so each
turn frame's capture-res content is scaled by the species' swim-bake factor
(cell_w / swim union_w from REPORT.json, the exact downscale pilot_bake used)
and centred in a cell of the catalog width x the studio12 swim-sheet height.
Colour: identical ACES + sRGB encode and premultiplied-Lanczos downscale as
pilot_bake, imported so the bytes go through the same math.

Outputs pilot/<stem>_turn_r.png (+ per-cell-mirrored _l, same layout the
channel's mirrorSheet would derive). Usage: python turn_bake.py [bakeid ...]
"""
import hashlib
import json
import os
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))            # tools/webgl for pilot_bake
from pilot_bake import aces_then_srgb, downscale     # noqa: E402

SHOTS = os.path.join(HERE, '..', 'shots')
FISH = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'images', 'fish'))
FILMED = {  # bake id -> catalog art stem
    'yellow': 'yellow_tang', 'convict': 'convict_tang', 'achilles': 'achilles_tang',
    'humuhumu': 'humuhumu', 'parrot': 'parrotfish', 'moorish': 'moorish_idol',
    'raccoon': 'raccoon_butterfly', 'ornate': 'ornate_butterfly',
    'saddle': 'saddle_wrasse', 'anthias': 'anthias', 'puffer': 'stripebelly_puffer',
    'spotfin': 'spotfin',  # 2026-11-12 loft rebuild round (v24 sheets filmed under
                           # unique ids spotfinv24/spotfinv24b - see film_registry)
    # v0.25.25 stage (a): larger-cell puffer round (120 px); the 2026-11-09
    # 'puffer' negatives stay attributed to the art they actually produced.
    'puffv25': 'stripebelly_puffer',
    # v0.25.26 stage (b): cleaner larger-cell round (100 px). The 2026-11-10
    # 'cleaner' negatives produced the shipped 60x19 art (pre-registry era);
    # cleanerv26 is the first cleaner film the registry has ever certified.
    'cleanerv26': 'cleaner_wrasse',
    'anthiasv29': 'anthias',  # zoned-tone v1 turn re-film 2026-11-21
    'moorishv3': 'moorish_idol',  # v3 face-skin v1 turn re-film 2026-11-21
    'humuhumub1': 'humuhumu',  # HUMUHUMU-REFILM bob 0.012 round 2026-11-22 (turn film
                               # is bob-independent by driver law uBob=0; repro probe)
    # TANG-01-S2b CANDIDATE rounds (t01c1 specimen GLBs, 2026-11-23): negatives
    # filmed by shots/tang/S2b/scripts/s2b_film.py route-intercept; CANDIDATES ONLY,
    # promotion is a separate orchestrator act.
    'S2bachilles': 'achilles_tang', 'S2bconvict': 'convict_tang', 'S2byellow': 'yellow_tang',
    # TANG-01-S2c candidate (t01c1_thk, rear-flank thick-scale): same chain, S2c
    # negative ids. CANDIDATES ONLY.
    'S2cconvict': 'convict_tang',
    # FISH-ART-07/V-25 queen v4 promotion 2026-11-27: v1 3-yaw turn re-film of
    # queen_angelfish_v4.glb (route-intercept, amp 0.15375, no bend, balance 1/1);
    # supersedes the Q2queen v3-era turn sheet.
    'QV4queen': 'queen_angelfish',
    'T04achilles': 'achilles_tang',
}
PAD = 10

rep = {}
for e in json.load(open(os.path.join(HERE, 'REPORT.json'))):
    if e.get('species'):
        rep[e['species']] = e

argv = sys.argv[1:]
CLOSE = '--close-sheet-holes' in argv      # same law as pilot_bake (sheet_repair)
DIV = next((a.split('=', 1)[1] for a in argv if a.startswith('--allow-cell-divergence=')),
           None)                           # declared pre-promotion cell change (3d law)
jobs = [a for a in argv if not a.startswith('--')] or list(FILMED)
for bid in jobs:
    stem = FILMED[bid]
    swim = Image.open(os.path.join(FISH, f'{stem}_r.png'))
    # cell dims must be THIS film round's baked cell, not width//12: the studio
    # fleet is a 24-frame contract now (film art native 24f), so a hard 12
    # divides the wrong way and the turn fish lands 2x the swim fish (and on a
    # stale height). pilot_bake records the real cell in REPORT.json's sheet6.
    import bake_contract
    expected = bake_contract.expected_cell(swim.width, swim.height)
    if stem in rep and rep[stem].get('sheet6', {}).get('cell'):
        cell_w, cell_h = rep[stem]['sheet6']['cell']
        # 3d STALE-REPORT law: the row must agree with the promoted sheet geometry
        # (the PART A round found diagnostic rows overwriting promotion rows - a
        # turn bake consuming them silently regenerated a stale cell).
        div_note = bake_contract.check_row(stem, (cell_w, cell_h), expected, DIV)
    else:
        cell_w, cell_h = expected
        div_note = None
    if div_note:
        print(div_note)
    box = rep[stem]['union_bbox']                   # capture-res padded union
    scale = cell_w / (box[2] - box[0])              # capture px -> cell px
    frs, union = [], [10 ** 9, 10 ** 9, -1, -1]
    for k in range(3):
        arr = np.asarray(Image.open(os.path.join(SHOTS, f'B-turn-{bid}-f{k}.png')).convert('RGBA')
                         ).astype(np.float32)
        srgb = (aces_then_srgb(arr[..., :3] / 255.0) * 255).round().clip(0, 255).astype('uint8')
        im = Image.fromarray(np.dstack([srgb, arr[..., 3].astype('uint8')]), 'RGBA')
        frs.append(im)
        a = np.asarray(im)[..., 3]
        ys, xs = np.where(a > 8)
        union = [min(union[0], int(xs.min())), min(union[1], int(ys.min())),
                 max(union[2], int(xs.max())), max(union[3], int(ys.max()))]
    W, H = frs[0].size
    crop = (max(0, union[0] - PAD), max(0, union[1] - PAD),
            min(W, union[2] + PAD + 1), min(H, union[3] + PAD + 1))
    # fit cap: a straight turning body projects LONGER than the wave-curled
    # swim union (parrot: 1364 capture px vs union 1190), and dorsal/anal fin
    # spans can TALLER (convict -2, parrot -15 px at swim scale). If the
    # swim-continuity scale would clip any pose on either axis, shrink all
    # three poses by one shared factor (small honest pop at flip start beats
    # clipped fins).
    widest, tallest = 0, 0
    for im in frs:
        a = np.asarray(im)[..., 3]
        xs = np.where(a.any(0))[0]
        ys = np.where(a.any(1))[0]
        widest = max(widest, int(xs.max() - xs.min() + 1))
        tallest = max(tallest, int(ys.max() - ys.min() + 1))
    # 2px vertical breathing room: an exact fill lands the tallest fin ON the
    # cell border line (and Lanczos can't be trusted to round down)
    cap = min(1.0, (cell_w * 0.98) / (widest * scale), (cell_h - 2) / (tallest * scale))
    if cap < 1.0:
        scale *= cap
        print(f'   (fit cap x{cap:.3f} applied to all poses)')
    tw = max(1, round((crop[2] - crop[0]) * scale))
    sheet = Image.new('RGBA', (cell_w * 3, cell_h), (0, 0, 0, 0))
    widths = []
    for k in range(3):
        cell = downscale(frs[k].crop(crop), tw)
        # per-frame content bbox -> centre it in the cell (the union crop means
        # each pose sits off-centre inside it; the fish must sit in the cell)
        a = np.asarray(cell)[..., 3]
        ys, xs = np.where(a > 8)
        cx0, cy0 = xs.min(), ys.min()
        cw, ch = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
        widths.append(cw)
        content = cell.crop((cx0, cy0, cx0 + cw, cy0 + ch))
        ox, oy = (cell_w - cw) // 2, (cell_h - ch) // 2
        sheet.alpha_composite(content, (k * cell_w + ox, oy))
    # continuity law: the turn cell must carry the SAME final grade as the swim
    # sheet it flips from (pilot_bake applies --saturation-boost post-downscale;
    # pre-boost turns only matched because un-zoned pigments sat inside G2).
    boost = rep.get(stem, {}).get('saturation_boost') or 1.0
    if boost != 1.0:
        W601 = np.array([0.299, 0.587, 0.114])
        arr = np.asarray(sheet, np.float32) / 255.0
        l = arr[..., :3] @ W601
        arr[..., :3] = np.clip(l[..., None] + (arr[..., :3] - l[..., None]) * boost, 0.0, 1.0)
        sheet = Image.fromarray((arr * 255 + 0.5).astype('uint8'), 'RGBA')
    turn_closure = None
    if CLOSE:
        # per-cell repair with the swim bake's law (pilot/sheet_repair.py): the
        # probe counts dust per cell, so repair must see per-cell background too.
        sys.path.insert(0, HERE)
        from sheet_repair import close_sheet_holes
        turn_closure = {'max_px': 64, 'filled': 0, 'kept_big': 0, 'kept_body': 0,
                        'kept_no_tissue': 0, 'per_cell': []}
        for k in range(3):
            fr = sheet.crop((k * cell_w, 0, (k + 1) * cell_w, cell_h))
            fr2, log = close_sheet_holes(fr)
            sheet.paste(fr2, (k * cell_w, 0))
            for e in log:
                turn_closure[e['cls'].lower().replace('-', '_')] = \
                    turn_closure.get(e['cls'].lower().replace('-', '_'), 0) + 1
            turn_closure['per_cell'].append(log)
        print(f'sheet closure: filled {turn_closure["filled"]} | '
              f'kept-big {turn_closure["kept_big"]} | kept-body {turn_closure["kept_body"]}')
    r_path = os.path.join(HERE, f'{stem}_turn_r.png')
    sheet.save(r_path, optimize=True)
    left = Image.new('RGBA', sheet.size, (0, 0, 0, 0))
    for k in range(3):
        left.alpha_composite(
            sheet.crop((k * cell_w, 0, (k + 1) * cell_w, cell_h)).transpose(Image.FLIP_LEFT_RIGHT),
            (k * cell_w, 0))
    l_path = os.path.join(HERE, f'{stem}_turn_l.png')
    left.save(l_path, optimize=True)
    fit = max(widths) <= cell_w
    print(f'{stem:20s} cell {cell_w}x{cell_h} scale={scale:.4f} content_w={widths} '
          f'fits={fit} r={os.path.getsize(r_path)//1024}KB')
    # --- v0.25.22 lesson: the v1 re-film wrapper inherited this script's FILMED
    # id and silently baked the STALE B-turn-yellow-* negatives. Every bake now
    # emits a provenance record (which negatives, by id+md5+mtime, produced which
    # sheet) so v1_parity_check.py can enforce id->negatives exclusivity: a sheet
    # attributed to a model may only consume negatives registered under its OWN id.
    def _md5(p):
        return hashlib.md5(open(p, 'rb').read()).hexdigest()
    negs = []
    for k in range(3):
        np_ = os.path.join(SHOTS, f'B-turn-{bid}-f{k}.png')
        st = os.stat(np_)
        negs.append({'file': os.path.basename(np_), 'md5': _md5(np_),
                     'mtime': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(st.st_mtime))})
    prov = {'filmed_id': bid, 'species': stem,
            'baked_at': time.strftime('%Y-%m-%d %H:%M:%S'),
            'negatives': negs,
            'sheet_closure': turn_closure,
            'cell': [cell_w, cell_h],
            'cell_divergence': div_note,
            'sheets': {'r': _md5(r_path), 'l': _md5(l_path),
                       'r_bytes': os.path.getsize(r_path), 'l_bytes': os.path.getsize(l_path)}}
    ppath = os.path.join(HERE, 'bake_provenance.json')
    allp = json.load(open(ppath)) if os.path.exists(ppath) else []
    allp = [e for e in allp if e.get('filmed_id') != bid] + [prov]   # last bake per id wins
    json.dump(allp, open(ppath, 'w', encoding='utf-8', newline='\n'), indent=1)
