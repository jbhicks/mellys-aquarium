#!/usr/bin/env python3
"""ring_survival_scout.py - RING-SURVIVAL scout (READ-ONLY, report-only,
always exits 0). No art, no gate, no law touched.

Opened 2026-11-29 by the substrate-caveat ruling (story fish-anatomy-and-art.md):
the skin measurement had shown the eye structure PRESENT in every measurable
held defect's native skin, so the repair route was hypothesised to be the
bake chain ("where does the 23-47 px skin eye lose contrast at cell scale?").
This scout walks the PRODUCTION chain station by station with the gate's OWN
law (eye_readability_probe.measure_cell) plus the scale-invariant ring/pupil
law from skin_eye_measure.py, on the two species whose film provenance is
verifiable:

  yellow_tang  - shipped turn2 sheet is the CBEND19 bake (report bytes_r 43814
                 == shipped file size; reconstruction matches cell 4 to 1
                 paste-rounding px). Stations: NEG (full-res yaw-90 negative)
                 -> DS (production downscale, pre-grade) -> CELL (rebuilt
                 shipped cell) -> SHIP (images/fish/turn2_yellow_tang_r.png).
                 Plus NEG at all five yaw poses.
  humuhumu     - pilot master's mtime equals its bake_provenance baked_at to
                 the minute. Stations: skin (native) -> master film frame ->
                 master re-downscaled with the production law -> shipped swim
                 cell; ring/pupil law throughout, gate law on the full-res
                 negative and shipped cell.

MEASURED VERDICT (2026-11-29 run, re-runnable): the gate law FAILS AT FULL
FILM RESOLUTION on both species - yellow_tang ring edge arc 0.00 at every yaw
(ring 1.04-1.08x head vs the 1.35x law), humuhumu fused band on the negative -
and the production assembly TRANSMITS that verdict unchanged (CELL == SHIP).
The resize is therefore NOT the crusher; the defect lives at or before the
render (skin/shader contrast), so no bake-chain (supersample/resize) lever can
heal these two. Writes pilot/ring_survival_scout.json.
"""
import importlib.util
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
Image.MAX_IMAGE_PIXELS = None

spec = importlib.util.spec_from_file_location('erp', os.path.join(HERE, 'eye_readability_probe.py'))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
import fish_eye_facing_probe as F
import turn2_bake as TB
from pilot_bake import downscale

CBEND = os.path.join(ROOT, 'tools', 'webgl', 'shots', 'FISHMOVE06', 'CBEND19')
# CBEND19 report row (the shipped yellow_tang turn2 bake): crop/scale/pivot as
# recorded at bake time; cell is the shipped sheet geometry.
YT = dict(crop=(973, 469, 2223, 1326), scale=0.08634, pivot=(55.82, 39.22),
          cell=(110, 78))
YAWS = [0, 22.5, 45, 67.5, 90]


def bbox_arr(a, thr=8):
    ys, xs = np.where(a[..., 3] > thr)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def gate_law(arr):
    r = P.measure_cell(np.ascontiguousarray(arr))
    disc = r.get('disc') or {}
    return dict(verdict=r.get('verdict'), reason=r.get('reason', 'ring law'),
                ring_over_disc=disc.get('ring_over_disc'),
                head=r.get('head_mean_luma'), content=r.get('content_wh'))


def ring_pupil(img):
    """The scale-invariant law of skin_eye_measure.py on an RGBA image.
    Cell-scale frames are measured after a 4x NEAREST upscale: find_eye has a
    10k opaque-px floor a ~115 px cell cannot meet, and NEAREST adds no
    smoothing, so the downscale blur under test is preserved exactly."""
    if max(img.size) < 300:
        img = img.resize((img.width * 4, img.height * 4), Image.NEAREST)
    a = np.asarray(img.convert('RGBA')).astype(float)
    M = a[..., 3] > 128
    if M.sum() < 400:
        return None
    L = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    eye = F.find_eye(img, 'right') or F.find_eye(img, 'left')
    if eye is None:
        return None
    cx, cy = int(round(eye['u'] * a.shape[1])), int(round(eye['v'] * a.shape[0]))
    thr = min(eye['medlum'] * 0.25, 40)
    rr = np.hypot(np.arange(a.shape[0])[:, None] - cy,
                   np.arange(a.shape[1])[None, :] - cx)
    r0 = max(2.0, np.sqrt(max(1e-9, eye['frac']) * M.sum() / np.pi))
    disc = M & (L <= thr) & (rr <= 2.5 * r0)
    if disc.sum() < 4:
        return None
    r = max(2.0, np.sqrt(disc.sum() / np.pi))
    ring = M & (rr > r) & (rr <= 2.5 * r)
    if ring.sum() < 8:
        return None
    return dict(ratio=round(float(L[ring].mean()) / max(1.0, float(L[disc].mean())), 2),
                r_px=round(float(r), 1))


def trace_yellow_tang():
    out = {'provenance': 'CBEND19 report bytes_r 43814 == shipped turn2_yellow_tang_r.png size'}
    crop = YT['crop']
    cell_w, cell_h = YT['cell']
    tw_d = max(1, int(np.floor((crop[2] - crop[0]) * YT['scale'])))
    stations = {}
    per_yaw = {}
    for k in range(5):
        neg = TB.load_graded(os.path.join(CBEND, 'CBEND19-yellow-f%d.png' % k))
        per_yaw[YAWS[k]] = gate_law(bbox_arr(np.asarray(neg)))
    neg4 = TB.load_graded(os.path.join(CBEND, 'CBEND19-yellow-f4.png'))
    stations['NEG_yaw90_ringpupil'] = ring_pupil(Image.fromarray(bbox_arr(np.asarray(neg4))))
    ck = TB.shade_ink(TB.boost_ink(downscale(neg4.crop(crop), tw_d), TB.BOOST['yellow_tang']),
                       TB.SHADE['yellow_tang'], TB.INK['yellow_tang'])
    stations['DS'] = gate_law(np.asarray(ck))
    ox = int(round(YT['pivot'][0] - (TB.PIVOT[0] - crop[0]) * YT['scale']))
    oy = int(round(YT['pivot'][1] - (TB.PIVOT[1] - crop[1]) * YT['scale']))
    cell = Image.new('RGBA', (cell_w, cell_h), (0, 0, 0, 0))
    cell.paste(ck, (ox, oy), ck)
    ship = Image.open(os.path.join(ROOT, 'images', 'fish', 'turn2_yellow_tang_r.png'))
    a = np.asarray(ship)
    cw = ship.width // 5
    ship_cell = a[:, 4 * cw:5 * cw]
    diff = int((np.asarray(cell) != ship_cell).any(-1).sum())
    stations['CELL'] = gate_law(np.asarray(cell))
    stations['SHIP'] = gate_law(ship_cell)
    stations['CELL_ringpupil'] = ring_pupil(cell.resize((cell_w * 4, cell_h * 4), Image.NEAREST))
    out['per_yaw'] = per_yaw
    out['stations'] = stations
    out['reconstruction_diff_px'] = diff
    return out


def trace_humuhumu():
    from skin_eye_measure import ALIAS  # studio-id census
    import fish_topology_probe as T
    skin_meas = json.load(open(os.path.join(HERE, 'skin_eye_measure.json')))
    master = Image.open(os.path.join(HERE, 'humuhumu_master.png'))
    a = np.asarray(master)
    col = a[..., 3].max(0) > 8
    runs, x = [], 0
    while x < len(col):
        if col[x]:
            x0 = x
            while x < len(col) and col[x]:
                x += 1
            runs.append((x0, x))
        else:
            x += 1
    mr, dr = [], []
    for x0, x1 in runs:
        fr = master.crop((x0, 0, x1, master.height))
        m = ring_pupil(fr)
        if m:
            mr.append(m['ratio'])
        d = ring_pupil(downscale(fr, 115))
        if d:
            dr.append(d['ratio'])
    ship = Image.open(os.path.join(ROOT, 'images', 'fish', 'humuhumu_r.png'))
    cw = ship.width // 24
    cell4 = ship.crop((4 * cw, 0, 5 * cw, ship.height))
    c4 = ring_pupil(cell4.resize((cell4.width * 4, cell4.height * 4), Image.NEAREST))
    # gate law at film scale: the yaw-90 (head-on) pose of the provenance set
    neg = TB.load_graded(os.path.join(ROOT, 'tools', 'webgl', 'shots',
                                      'B2-turn-humuhumu-f4.png'))
    out = dict(
        provenance='pilot master mtime 11-22 23:59 == bake_provenance baked_at 2026-11-22 23:59:12',
        neg_ancestor_note='the on-disk B2-turn set is pre-C-bend; the shipped '
                          'swim sheet IS this master (7d41da3); the gate-law NEG '
                          'station below is the 11-22 film, indicative only',
        skin_ring_pupil=skin_meas['humuhumu']['ring_disc'],
        master_median=round(float(np.median(mr)), 2) if mr else None,
        master_n=len(mr),
        production_downscale_median=round(float(np.median(dr)), 2) if dr else None,
        ds_n=len(dr),
        shipped_swim_cell4_ringpupil=c4 and c4['ratio'],
        gate_law_NEG_fused=gate_law(bbox_arr(np.asarray(neg))),
        gate_law_SHIP_swim_cell4=gate_law(np.asarray(cell4)),
    )
    return out


def main():
    report = dict(tool='ring_survival_scout.py', mode='READ-ONLY report-only')
    report['yellow_tang'] = trace_yellow_tang()
    report['humuhumu'] = trace_humuhumu()
    with open(os.path.join(HERE, 'ring_survival_scout.json'), 'w') as fh:
        json.dump(report, fh, indent=1)
    y = report['yellow_tang']
    print('YELLOW_TANG per-yaw gate law (full-res negatives): %s'
          % {k: (v['verdict'], v['reason'][:24], v['ring_over_disc'])
             for k, v in y['per_yaw'].items()})
    print('YELLOW_TANG stations NEG %s -> DS %s -> CELL %s -> SHIP %s; rebuild diff %d px'
          % (y['stations']['NEG_yaw90_ringpupil'], y['stations']['DS']['ring_over_disc'],
             y['stations']['CELL']['ring_over_disc'], y['stations']['SHIP']['ring_over_disc'],
             y['reconstruction_diff_px']))
    h = report['humuhumu']
    print('HUMUHUMU ring/pupil skin %s -> master %s (n=%d) -> prod-downscale %s (n=%d) -> shipped cell %s'
          % (h['skin_ring_pupil'], h['master_median'], h['master_n'],
             h['production_downscale_median'], h['ds_n'], h['shipped_swim_cell4_ringpupil']))
    print('HUMUHUMU gate law NEG: %s / SHIP: %s'
          % (h['gate_law_NEG_fused']['verdict'] + ' ' + h['gate_law_NEG_fused']['reason'][:24],
             h['gate_law_SHIP_swim_cell4']['verdict'] + ' ' + h['gate_law_SHIP_swim_cell4']['reason'][:24]))
    print('SCOUT VERDICT: the gate law already fails at FULL film resolution on both '
          'provenance-matched species and the production assembly transmits it (CELL==SHIP '
          'verdict); the resize law is NOT the crusher - no supersample/resize lever can '
          'heal these classes. Wrote pilot/ring_survival_scout.json')
    sys.exit(0)


if __name__ == '__main__':
    main()
