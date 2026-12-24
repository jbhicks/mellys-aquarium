"""turn2_bake.py - bake the FULL-TURN V2 sheet: exactly 5 cells from the turn2
source poses (B2-turn-<id>-f0..4, yaw 0/22.5/45/67.5/90), for the pilot species
only (yellow_tang, stripebelly_puffer). No legacy art is touched: outputs are
images/fish/turn2_<stem>_r.png (+ per-cell exact-mirror _l) and
pilot/turn2_report.json.

Laws (approved step-3 plan):
  * 5-cell contract - the runtime's second half is cells 3..0 from the OTHER
    side sheet (mirror of R IS L), so no runtime mirroring is needed;
  * union-derived size - one shared crop (union of the 5 poses + PAD) and ONE
    scale for all poses: scale = swim cell_w / swim union_w, the exact
    pilot_bake continuity factor. No per-pose scaling ever; if the union would
    not fit the swim cell, a single honest fit cap (like v1) is applied to ALL
    poses and recorded;
  * fixed anatomical pivot - the capture-space pivot (mesh origin projects to
    (1600,900) by the film law) lands at the SAME cell coordinate in every
    cell. Cells are NOT per-pose bbox-centred (that was v1's violation of the
    pivot law). Anchor chosen so pose 0 (the broadside the turn starts from) is
    content-centred in its cell, which is how the swim art sits - the flip
    seam is then seamless by construction;
  * family tone grade - the identical ACES->sRGB + premultiplied-Lanczos
    chain pilot_bake/turn_bake used, so the turn2 cells match swim tone.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from frames_law import runtime_frames       # V-38: the swim cell count IS fishFrames()

SWIM_FRAMES = runtime_frames()
from pilot_bake import aces_then_srgb, downscale, shade_ink   # noqa: E402

SHOTS = os.path.join(HERE, '..', 'shots')
FISH = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'images', 'fish'))
OUT_REPORT = os.path.join(HERE, 'turn2_report.json')
CELLS = 5
PAD = 10
PIVOT = (1600.0, 900.0)                                 # film law: mesh origin -> px
# Full fleet (2026-11-19 turn2 fleet arc, DECISION-LOG): every shipped species.
JOBS = {'yellow': 'yellow_tang', 'puffer': 'stripebelly_puffer',
        'convict': 'convict_tang', 'achilles': 'achilles_tang', 'humuhumu': 'humuhumu',
        'parrot': 'parrotfish', 'spotfin': 'spotfin', 'moorish': 'moorish_idol',
        'raccoon': 'raccoon_butterfly', 'ornate': 'ornate_butterfly',
        'saddle': 'saddle_wrasse', 'anthias': 'anthias', 'cleaner': 'cleaner_wrasse',
        'garibaldi_damselfish': 'garibaldi_damselfish', 'green_chromis': 'green_chromis',
        'hawaiian_sergeant': 'hawaiian_sergeant', 'mandarin_fish': 'mandarin_fish',
        'pacific_blue_tang': 'pacific_blue_tang', 'queen_angelfish': 'queen_angelfish',
        # TANG-01-S2b candidate t01c1 rounds 2026-11-23 (candidates only, same stems)
        'S2bachilles': 'achilles_tang', 'S2bconvict': 'convict_tang', 'S2byellow': 'yellow_tang',
        # TANG-01-S2c candidate (t01c1_thk): CANDIDATE ONLY.
        'S2cconvict': 'convict_tang'}

# Sheet-grade parity law: the turn cell MUST carry the SAME pixel vibrance as
# the species' swim sheet (per-species boosts from the grade re-bake arc; the
# film path is RAW - the grade lives at assembly, see pilot_bake). Any species
# re-graded in pilot_bake must be re-graded here too, or the flip seam shows a
# saturation jump (this whole arc exists because of exactly that seam).
BOOST = {stem: 1.65 for stem in JOBS.values()}
BOOST.update({'green_chromis': 1.35, 'queen_angelfish': 1.30})

# SKIN-01 (2026-11-19): same authored-shading parity law - species graded with
# shade_ink in pilot_bake MUST carry the identical wedge/ink grade here, or the
# flip seam shows a shading jump. 0 = unshaded (fleet default).
SHADE = dict.fromkeys(JOBS.values(), 0.0)
SHADE.update({'green_chromis': 0.60, 'queen_angelfish': 0.60,
              'saddle_wrasse': 0.30, 'mandarin_fish': 0.60,
              'pacific_blue_tang': 0.60, 'hawaiian_sergeant': 0.75,
              'garibaldi_damselfish': 0.90})
INK = dict.fromkeys(JOBS.values(), 0.0)
INK.update({'queen_angelfish': 0.70,   # con cap 0.46 is the binding law here
            'mandarin_fish': 0.50, 'pacific_blue_tang': 0.50,
            'hawaiian_sergeant': 0.50, 'garibaldi_damselfish': 0.50})


def boost_ink(im, k):
    """House vibrance (luma + (rgb-luma)*k, alpha untouched) - byte-identical
    math to pilot_bake --saturation-boost."""
    if k == 1.0:
        return im
    W601 = np.array([0.299, 0.587, 0.114])
    arr = np.asarray(im, np.float32) / 255.0
    l = arr[..., :3] @ W601
    arr[..., :3] = np.clip(l[..., None] + (arr[..., :3] - l[..., None]) * k, 0.0, 1.0)
    return Image.fromarray((arr * 255 + 0.5).astype('uint8'), 'RGBA')

rep = {}
for e in json.load(open(os.path.join(HERE, 'REPORT.json'))):
    if e.get('species'):
        rep[e['species']] = e


def load_graded(path):
    arr = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32)
    srgb = (aces_then_srgb(arr[..., :3] / 255.0) * 255).round().clip(0, 255).astype('uint8')
    return Image.fromarray(np.dstack([srgb, arr[..., 3].astype('uint8')]), 'RGBA')


def bbox(im, thr=8):
    a = np.asarray(im)[..., 3]
    ys, xs = np.where(a > thr)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def main():
    argv = sys.argv[1:]
    out_fish = FISH
    out_rep_path = OUT_REPORT
    shots_dir = SHOTS
    only = []
    for a in argv:
        if a.startswith('--outdir='):
            out_fish = os.path.abspath(a.split('=', 1)[1])
        elif a.startswith('--report='):
            out_rep_path = os.path.abspath(a.split('=', 1)[1])
        elif a.startswith('--shots='):
            shots_dir = os.path.abspath(a.split('=', 1)[1])
        else:
            only.append(a)
    if not only:
        only = list(JOBS)
    os.makedirs(out_fish, exist_ok=True)
    report = {'pivot_capture_px': list(PIVOT), 'cells': CELLS, 'species': {}}
    # partial runs must not clobber the fleet report (2026-11-19: a single-species
    # re-bake wiped the other 19 rows and turned turn2_check red on "report missing")
    if os.path.exists(out_rep_path):
        try:
            report['species'].update(json.load(open(out_rep_path)).get('species', {}))
        except Exception:
            pass
    for bid in only:
        stem = JOBS[bid]
        swim = Image.open(os.path.join(FISH, stem + '_r.png'))
        # continuity law: the near bucket draws the swim sheet at its NATIVE
        # cell (artJobStep b=0 => bm=src, no scaling), so the turn cell MUST
        # equal the production swim cell exactly, or the region swap makes the
        # fish jump. Read it from the shipped bytes, not the studio report.
        cell_w = swim.width // SWIM_FRAMES   # V-38: the runtime cell, never a literal 24
        cell_h = swim.height
        sw_box = rep[stem]['union_bbox']
        scale0 = cell_w / (sw_box[2] - sw_box[0])
        frs = [load_graded(os.path.join(shots_dir, 'B2-turn-%s-f%d.png' % (bid, k)))
               for k in range(CELLS)]
        u = [10 ** 9, 10 ** 9, -1, -1]
        boxes = []
        for im in frs:
            bb = bbox(im)
            boxes.append(bb)
            u = [min(u[0], bb[0]), min(u[1], bb[1]), max(u[2], bb[2]), max(u[3], bb[3])]
        W, H = frs[0].size
        crop = (max(0, u[0] - PAD), max(0, u[1] - PAD),
                min(W, u[2] + PAD + 1), min(H, u[3] + PAD + 1))
        # ONE shared scale (pilot continuity factor), with an honest fit search:
        # pivot-anchored placement is pose-0-centred, so EVERY pose must fit the
        # cell around that anchor. Scale shrinks (all poses at once) until the
        # tightest pose fits; recorded as fit_cap. A pivot-anchored cell that
        # clipped is invisible to a sheet-edge gate, hence this law.
        b0 = boxes[0]
        scale = scale0
        cap = 1.0
        for _ in range(120):
            # pivot cell position from pose-0 centring
            w0 = (b0[2] - b0[0] + 1) * scale
            h0 = (b0[3] - b0[1] + 1) * scale
            px0 = (cell_w - w0) / 2.0 + (PIVOT[0] - b0[0]) * scale
            py0 = (cell_h - h0) / 2.0 + (PIVOT[1] - b0[1]) * scale
            ok = True
            for k_idx, (x0, y0, x1, y1) in enumerate(boxes):
                l_raw = px0 + (x0 - PIVOT[0]) * scale
                wk = (x1 - x0 + 1) * scale
                l_ctr = (cell_w - wk) / 2.0
                # Smoothly centre toward cell_w/2 as yaw -> 90 deg so the r4 -> l4
                # mirror swap has zero sideways head jump (<= 1 px).
                t_mid = k_idx / float(max(1, CELLS - 1))
                l = l_raw * (1.0 - t_mid) + l_ctr * t_mid
                t = py0 + (y0 - PIVOT[1]) * scale
                if l < 1.0 or t < 1.0 or l + wk > cell_w - 1.0 \
                        or t + (y1 - y0 + 1) * scale > cell_h - 1.0:
                    ok = False
            if ok:
                break
            scale *= 0.995
        cap = scale / scale0
        sheet = Image.new('RGBA', (cell_w * CELLS, cell_h), (0, 0, 0, 0))
        left = Image.new('RGBA', sheet.size, (0, 0, 0, 0))
        poses = []
        cells_out = []
        for k in range(CELLS):
            # premultiplied-Lanczos to the shared scale (family resize law),
            # then the species' sheet-grade parity boost (same pixels feed both
            # sheet halves, so the byte-exact mirror law is untouched)
            ck = shade_ink(boost_ink(downscale(frs[k].crop(crop),
                           max(1, int(np.floor((crop[2] - crop[0]) * scale)))),
                           BOOST[stem]), SHADE[stem], INK[stem])
            # Smoothly blend paste x from pose-0 pivot anchor (k=0) to exact cell
            # horizontal centre (k=4, 90 deg) using alpha-mass centroid so thin
            # protruding fins never drag the head off-centre on r4 -> l4 mirror swap.
            ox_raw = px0 - (PIVOT[0] - crop[0]) * scale
            ck_bb = bbox(ck, thr=64)
            ck_a = np.asarray(ck)[..., 3]
            ck_ys, ck_xs = np.where(ck_a > 64)
            cx_in_ck = float(ck_xs.mean()) if len(ck_xs) else (ck_bb[0] + ck_bb[2]) / 2.0
            ox_ctr = (cell_w - 1) / 2.0 - cx_in_ck
            t_mid = k / float(max(1, CELLS - 1))
            ox = int(round(ox_raw * (1.0 - t_mid) + ox_ctr * t_mid))
            # Clamp inside [1, cell_w - 2] for opaque pixels
            if ox + ck_bb[0] < 1:
                ox = 1 - ck_bb[0]
            if ox + ck_bb[2] > cell_w - 2:
                ox = (cell_w - 2) - ck_bb[2]
            oy = int(round(py0 - (PIVOT[1] - crop[1]) * scale))
            cell = Image.new('RGBA', (cell_w, cell_h), (0, 0, 0, 0))
            cell.paste(ck, (ox, oy), ck)
            cells_out.append(cell)
            bb = bbox(cell)
            poses.append({'yaw': [0, 22.5, 45, 67.5, 90][k],
                          'content_wh': [bb[2] - bb[0] + 1, bb[3] - bb[1] + 1],
                          'content_bbox_in_cell': list(bb),
                          'paste_px': [ox, oy]})
        # sheet-stage dust repair (sheet_repair law, as in the swim bake and v1
        # turn_bake): inter-ray channels closed by the downscale + Lanczos alpha
        # undershoot. Repair BEFORE mirroring so the byte-exact L=R law holds.
        sys.path.insert(0, HERE)
        from sheet_repair import close_sheet_holes
        closure = {'filled': 0, 'kept_big': 0, 'kept_body': 0, 'kept_no_tissue': 0}
        for k, cell in enumerate(cells_out):
            repaired, log = close_sheet_holes(cell, thr=64)  # match turn2_check G3
            for e in log:
                key = e['cls'].lower().replace('-', '_')
                closure[key] = closure.get(key, 0) + 1
            sheet.paste(repaired, (k * cell_w, 0))
            left.paste(repaired.transpose(Image.FLIP_LEFT_RIGHT), (k * cell_w, 0))
            # the report records what the GATE measures: the repaired cell,
            # content at alpha>64 (turn2_check LOW/OPAQUE law) - a pre-repair
            # thr=8 bbox drifts 1-2px from the shipped bytes.
            bb = bbox(repaired, thr=64)
            poses[k]['content_wh'] = [bb[2] - bb[0] + 1, bb[3] - bb[1] + 1]
            poses[k]['content_bbox_in_cell'] = list(bb)
        if closure['filled']:
            print('   %s: sheet closure filled %d dust px' % (stem, closure['filled']))
        r_path = os.path.join(out_fish, 'turn2_%s_r.png' % stem)
        l_path = os.path.join(out_fish, 'turn2_%s_l.png' % stem)
        sheet.save(r_path, optimize=True)
        left.save(l_path, optimize=True)
        a = np.asarray(sheet.convert('RGBA'))
        tone_r = float(a[..., :3].mean(2)[a[..., 3] > 8].mean())
        sc = np.asarray(swim.convert('RGBA'))
        cw24 = swim.width // SWIM_FRAMES
        sm = sc[:, 0:cw24]
        tone_s = float(sm[..., :3].mean(2)[sm[..., 3] > 8].mean())
        # second-half validity, byte-exact law: L cell k IS mirror(R cell k)
        la = np.asarray(left)
        mirror_exact = all(
            np.array_equal(la[:, k * cell_w:(k + 1) * cell_w],
                           np.fliplr(a[:, k * cell_w:(k + 1) * cell_w]))
            for k in range(CELLS))
        report['species'][stem] = {
            'cell': [cell_w, cell_h], 'sheet_px': [sheet.width, sheet.height],
            'scale': round(scale, 5), 'fit_cap': round(cap, 4),
            'union_crop': list(crop), 'pivot_in_cell': [round(px0, 2), round(py0, 2)],
            'mirror_exact': bool(mirror_exact), 'poses': poses,
            'bytes_r': os.path.getsize(r_path), 'bytes_l': os.path.getsize(l_path),
            'tone_sheet_mean_lum': round(tone_r, 1),
            'tone_swim_cell0_mean_lum': round(tone_s, 1),
            'tone_ratio': round(tone_r / max(1e-6, tone_s), 3),
        }
        print('%-20s cell %dx%d scale=%.4f cap=%.3f pivot_in_cell=(%.1f,%.1f) tone %.1f/%.1f=%.3f'
              % (stem, cell_w, cell_h, scale, cap, px0, py0, tone_r, tone_s, tone_r / tone_s))
        for p_ in poses:
            print('    yaw %5.1f content %s' % (p_['yaw'], p_['content_wh']))
    with open(out_rep_path, 'w') as f:
        json.dump(report, f, indent=1)
    print('report ->', out_rep_path)


if __name__ == '__main__':
    main()
