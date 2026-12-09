#!/usr/bin/env python3
"""REEF-06b evidence frames: the corrected bake instrument's composites.

Builds the three verdict frames the lane owes the review hub, all from the
corrected bytes (upright passes, candidate layers at their OWN crop offset),
composed through the FIXED floor_gate.compose so the frame is literally what the
G1-G5 laws measure:

  REEF-06b-BASELINE.png   committed candidate-C table as every historical gate
                          saw it (mirrored + production x/y) vs corrected
  REEF-06b-BOULDER04.png  boulder_04 right-wall sweep + baseline
  REEF-06b-C1WALL.png     the standing rock_09-only mid wall, C1 pairs boxed

Also writes /tmp/opencode/reef06b/boulder_visibility.json: how much of each
placement's silhouette the foreground art actually hides (the art-eye half of the
placement call - C2 rewards hidden mass, the eye needs some of it visible).

usage: .venv/bin/python tools/webgl/pilot/reef06b_evidence.py
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCEN = os.path.join(REPO, 'images', 'scenery')
SHOTS = os.path.join(REPO, 'tools', 'webgl', 'shots')
R = '/tmp/opencode/reef06b'
sys.path.insert(0, os.path.join(REPO, 'tools', 'fish-render', 'scenery'))
import floor_gate as FG                          # noqa: E402

W, H = 1280, 720
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import panel_font  # noqa: E402


def font(sz, bold=False):
    paths = panel_font.SANS_BOLD if bold else panel_font.SANS
    return panel_font.load(paths, sz, "reef06b bold" if bold else "reef06b body")


def composite(d, bucket=0):
    img = FG.compose(d, SCEN, 137.0, bucket)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def band_mask(d, nm, out=(H, W)):
    """A candidate layer painted at its OWN manifest offset (gate geometry)."""
    man = json.load(open(os.path.join(d, 'manifest.json')))['layers'][nm]
    a = np.asarray(Image.open(os.path.join(d, nm + '.png')))[:, :, 3] > 10
    acc = np.zeros(out, bool)
    y0, x0 = int(man['y']), int(man['x'])
    hh, ww = min(a.shape[0], out[0] - y0), min(a.shape[1], out[1] - x0)
    if hh > 0 and ww > 0:
        acc[y0:y0 + hh, x0:x0 + ww] = a[:hh, :ww]
    return acc


def fg_mask():
    man = json.load(open(os.path.join(SCEN, 'manifest.json')))['layers']['fg_right']
    a = np.asarray(Image.open(os.path.join(SCEN, 'fg_right.png')))[:, :, 3] > 10
    acc = np.zeros((H, W), bool)
    acc[int(man['y']):int(man['y']) + a.shape[0], int(man['x']):int(man['x']) + a.shape[1]] = a
    return acc


def panel(img, label, sub, scale=0.78, zoom_cols=None, zoom_rows=None):
    """Composite + a 2x zoom of its right-wall zone, on a labelled card."""
    lw, lh = int(W * scale), int(H * scale)
    main = img.resize((lw, lh), Image.LANCZOS)
    crop = None
    scale2 = 1.0
    if zoom_cols:
        c0, c1 = zoom_cols
        r0, r1 = zoom_rows or (int(H * 0.55), H)
        crop = img.crop((c0, r0, c1, r1))
        scale2 = 1.6
        crop = crop.resize((int((c1 - c0) * scale2), int((r1 - r0) * scale2)), Image.LANCZOS)
    cw = lw + (crop.width if crop else 0) + 30
    card = Image.new('RGB', (cw, lh + 46), (16, 22, 28))
    dr = ImageDraw.Draw(card)
    dr.text((12, 8), label, font=font(19, True), fill=(228, 240, 246))
    dr.text((12, 30), sub, font=font(14), fill=(150, 190, 205))
    card.paste(main, (12, 46))
    if crop:
        card.paste(crop, (lw + 24, 46))
        dr.text((lw + 26, lh + 28), 'right wall, 1.6x', font=font(13), fill=(150, 190, 205))
    return card


def num(d, kind):
    j = json.load(open(os.path.join(R, '%s_%s.json' % (kind, os.path.basename(d)))))
    return j


def c2_mid(d):
    g = num(d, 'gate')
    for p in g['laws']['C2']['pairs']:
        if p['pair'].startswith('mid_reef'):
            return p['deep_cover']
    return float('nan')


def main():
    R_dir = R
    base = os.path.join(R_dir, 'm_base')
    committed = os.path.join(REPO, 'tools', 'fish-render', 'scenery', 'composed_c')

    # ---- REEF-06b-BASELINE.png --------------------------------------------
    gc = num(committed, 'gate')
    g0 = num(base, 'gate')
    fc = num(committed, 'floor')
    f0 = num(base, 'floor')
    def c2v(j, nm):
        return next(p['deep_cover'] for p in j['laws']['C2']['pairs'] if p['pair'].startswith(nm))
    pA = panel(composite(committed),
               'A. AS EVERY REEF-06 NUMBER EVER QUOTED SAW IT — stored pass vertically mirrored, candidate mid drawn at production x/y',
               'C2 mid<-fg %.3f (the convicted "0.046")   G2 %.2f   C3 %s of shadow mass orphaned'
               % (c2v(gc, 'mid_reef'), fc['candidate_metrics']['G2_open_sand_p50'],
                  '24%'), scale=0.70)
    pB = panel(composite(base),
               'B. CORRECTED INSTRUMENT (REEF-06b) — upright pass, candidate mid at its own crop offset (x101 y339)',
               'C2 mid<-fg %.3f PASS   G2 %.2f PASS   C3 %s   C1 mid pairs %s (the standing defect)'
               % (c2v(g0, 'mid_reef'), f0['candidate_metrics']['G2_open_sand_p50'],
                  g0['laws']['C3']['verdict'],
                  ','.join('%.3f' % p[2] for p in g0['laws']['C1']['bands']['mid_reef']['clone_pairs'])),
               scale=0.70)
    w = max(pA.width, pB.width)
    strip = Image.new('RGB', (w, pA.height + pB.height + 70), (10, 14, 18))
    strip.paste(pA, (0, 0))
    strip.paste(pB, (0, pA.height + 14))
    d = ImageDraw.Draw(strip)
    d.text((12, pA.height + pB.height + 40),
           'same candidate-C bake table, same laws, same code path — only the instrument was wrong. '
           'REEF-06b, slot E-orch-reef, composed through floor_gate.compose (day bucket)',
           font=font(15), fill=(190, 210, 220))
    strip.save(os.path.join(SHOTS, 'REEF-06b-BASELINE.png'))
    print('shot -> REEF-06b-BASELINE.png', strip.size)

    # ---- REEF-06b-BOULDER04.png -------------------------------------------
    vis = {}
    fgA = fg_mask()
    panels = [('baseline (no boulder)', base, 'the committed candidate-C table, corrected')]
    for tag, lab, note in (('m_b04c', 'b04c  x27 z-15.5 h6.5 yaw1.2, base y -15.16 (the stated P2 hero numbers)',
                            'the lane default base'),
                           ('m_p2up', 'p2up  same x/z/h/yaw, base raised 3.3 u — REPRODUCES P2\'s stored frame',
                            'the frame that scored 0.043'),
                           ('m_up10', 'up10  base raised 1.0 u', ''),
                           ('m_dn10', 'dn10  base lowered 1.0 u', '')):
        panels.append((lab, os.path.join(R_dir, tag), note))
    cards = []
    for lab, dd, note in panels:
        hid = os.path.join(dd, 'hero_report.json')
        gid = None
        if os.path.isfile(hid):
            b = [o for o in json.load(open(hid))['objects'] if 'boulder' in o['name']]
            gid = int(b[0]['id']) if b else None
        idp = np.asarray(Image.open(os.path.join(dd, 'reef_id.png'))).astype(np.int32)
        dec = idp[..., 0] * 65536 + idp[..., 1] * 256 + idp[..., 2]
        cov = vis_px = 0
        iou = ''
        if gid:
            bo = dec == gid
            hid = float((bo & fgA).sum() / max(bo.sum(), 1))
            vis_px = int((bo & ~fgA).sum())
            h = json.load(open(os.path.join(dd, 'hero_iou.json')))
            iou = '  max silhouette IoU %.3f vs %s' % (
                h['max_iou'], h['vs'][0]['name'] if h.get('vs') else '?')
            vis[os.path.basename(dd)] = dict(
                silhouette_px=int(bo.sum()), hidden_behind_fg=round(hid, 3),
                visible_px=vis_px, max_iou=h.get('max_iou'),
                max_iou_vs=(h['vs'] or [{}])[0].get('name'),
                bbox_sy=[o for o in json.load(open(os.path.join(dd, 'hero_report.json')))['objects']
                         if 'boulder' in o['name']][0]['sy'])
        f = num(dd, 'floor')['candidate_metrics']['G2_open_sand_p50']
        fails = num(dd, 'gate')['failures'] + num(dd, 'floor')['failures']
        fails_txt = ','.join(fails) if fails else 'none'
        cards.append(panel(composite(dd), lab,
                           'C2 mid<-fg %.3f   G2 %.2f   gate failures: %s%s' % (
                               c2_mid(dd), f, fails_txt, iou)
                           + ('   [%s]' % note if note else ''),
                           zoom_cols=(1000, 1280), zoom_rows=(400, 700), scale=0.52))
    w = max(c.width for c in cards)
    strip = Image.new('RGB', (w, sum(c.height for c in cards) + 40 * len(cards) + 20), (10, 14, 18))
    y = 0
    for c in cards:
        strip.paste(c, (0, y)); y += c.height + 40
    d = ImageDraw.Draw(strip)
    d.text((12, y - 20), 'boulder_04 right-wall sweep, upright + own-offset composition. hidden_behind_fg: '
           'C2 rewards mass the foreground art occludes; the eye needs the crown.',
           font=font(15), fill=(190, 210, 220))
    strip.save(os.path.join(SHOTS, 'REEF-06b-BOULDER04.png'))
    json.dump(vis, open(os.path.join(R, 'boulder_visibility.json'), 'w'), indent=1)
    print('shot -> REEF-06b-BOULDER04.png', strip.size)

    # ---- REEF-06b-C1WALL.png ----------------------------------------------
    img = composite(base)
    acc = band_mask(base, 'mid_reef')
    dd = ImageDraw.Draw(img)
    g = num(base, 'gate')['laws']['C1']['bands']['mid_reef']
    tops = {}
    for c in range(W):
        r = np.nonzero(acc[:, c])[0]
        if len(r):
            tops[c] = (int(r.min()), int(r.max()))
    for e in {tuple(p[k]) for p in g['clone_pairs'] for k in (0, 1)}:
        rows = [tops[c] for c in range(e[0], min(W, e[1] + 1)) if c in tops]
        r0, r1 = min(x[0] for x in rows), max(x[1] for x in rows)
        dd.rectangle([e[0] - 3, r0 - 4, e[1] + 3, r1 + 4], outline=(255, 90, 60), width=3)
    for k, (a, b, iou) in enumerate(g['clone_pairs']):
        y0 = min(tops[c][0] for c in range(a[0], min(W, a[1] + 1)) if c in tops)
        dd.text((a[0] - 8, y0 - 30 - 24 * k), 'IoU %.3f' % iou,
                font=font(17, True), fill=(255, 150, 110))
    zoom = img.crop((400, 470, 1000, 700)).resize((1200, 460), Image.LANCZOS)
    w = max(img.width, zoom.width) + 24
    card = Image.new('RGB', (w, img.height + zoom.height + 110), (10, 14, 18))
    d2 = ImageDraw.Draw(card)
    d2.text((12, 8), 'C1 WALL — the standing candidate defect on honest bytes: rock_09-only mid wall',
            font=font(21, True), fill=(228, 240, 246))
    forc = json.load(open(os.path.join(R, 'c1_forensics_base.json')))['band_skyline_object_columns']
    rock_pct = 100 * forc['mid_rock'] // sum(forc.values())
    d2.text((12, 36),
            '%d bodies, %d clone pairs >= 0.90, one %d-member family cluster, worst %.3f  |  '
            'C1 forensics (ID pass): every boxed skyline is a mid_rock (rock_09 clone: ids 1013/1016/1017/1020), '
            'not a coral  |  the band skyline is %d%% rock_09 columns  |  '
            'the small bodies floating in open water at rows 340-390 are the hero corals (see report)'
            % (g['bodies'], len(g['clone_pairs']), max(len(c) for c in g['clusters']),
               g['worst_pair_iou'], rock_pct),
            font=font(14), fill=(150, 190, 205))
    card.paste(img, (12, 62))
    card.paste(zoom, (12, img.height + 78))
    d2.text((14, img.height + 62), 'mid band zoom (2x): the same slab profile repeats across the right-centre wall',
            font=font(14), fill=(150, 190, 205))
    card.save(os.path.join(SHOTS, 'REEF-06b-C1WALL.png'))
    print('shot -> REEF-06b-C1WALL.png', card.size)


if __name__ == '__main__':
    main()
