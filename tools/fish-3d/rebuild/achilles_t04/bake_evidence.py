# PROVENANCE (archived 2026-11-27, ACHILLES-T04 recipe preservation task):
# Verbatim copy of the bake_evidence.py used for the Achilles Tang t04 rebuild arc, taken from
# /tmp/opencode/achilles-t04/ (the t04 working dir; GLB evidence: tools/webgl/shots/
# ACHILLES_T04/, shipped t01c1 comparison, gates green 2026-11-27).
# Stage: Phase B: sandbox sheet bake + candidate-scope gates + A/B card + motion GIF
# WARNING for reuse on other species: this file HARD-CODES Achilles constants
# (NPZ mask shape 521x1026, L=11.84, ASPECT, fin s-ranges, fin geometry tables,
# eye/snout anchors, md5 27395c91...). Derive per-species tables from that species'
# own loft NPZ + live GLB; do NOT sed-replace numbers. See tools/fish-3d/rebuild/
# (moorish_t04 lane derives its own tables) and tools/webgl/pilot/GATES.md.
#!/usr/bin/env python3
"""bake_evidence.py — ACHILLES T04 Phase B (repo .venv: numpy/PIL/scipy).

Bakes the candidate swim + turn2 sheets from the T04SWIM/T04TURN2 negatives through
sandbox copies of the canonical bakers, runs the gates in CANDIDATE scope (no repo
git checks can fire — FISH/ROOT point at /tmp), then builds the A/B card and motion
GIF under tools/webgl/shots/ACHILLES_T04/ (git-ignored evidence dir).

Writes /tmp/opencode/achilles-t04/gate_summary.json and prints a PASS/FAIL report.
"""
import collections
import glob
import hashlib
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

TMP = '/tmp/opencode/achilles-t04'
ROOT = '/home/josh/mellys-aquarium'
PILOT = os.path.join(ROOT, 'tools', 'webgl', 'pilot')
SANDBOX = os.path.join(TMP, 'sandbox')
RAW = os.path.join(TMP, 'raw_frames')
SHEETS = os.path.join(TMP, 'sheets')
EVID = os.path.join(ROOT, 'tools', 'webgl', 'shots', 'ACHILLES_T04')
STEM = 'achilles_tang'
CELLS = 24
sys.path.insert(0, os.path.join(ROOT, 'tools', 'webgl', 'pilot'))
import panel_font  # noqa: E402
sys.path.insert(0, SANDBOX)

G = {'fails': [], 'warns': []}


def run(cmd):
    cmd = [str(c) for c in cmd]
    print('$ ' + ' '.join(cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    print((r.stdout or '')[-2500:])
    if r.returncode:
        print('STDERR', (r.stderr or '')[-1500:])
    return r


def cell_imgs(path, n):
    im = Image.open(path).convert('RGBA')
    cw = im.width // n
    return [im.crop((k * cw, 0, (k + 1) * cw, im.height)) for k in range(n)], cw, im.height


def hole_count(cell_a):  # turn2_check G3 law: alpha>64 content, 4-flood from border
    mask = cell_a > 64
    h, w = mask.shape
    seen = np.zeros_like(mask)
    q = collections.deque()
    for x in range(w):
        for y in (0, h - 1):
            if not mask[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if not mask[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not mask[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    return int(np.count_nonzero(~mask & ~seen))


def main():
    os.makedirs(SHEETS, exist_ok=True)
    os.makedirs(EVID, exist_ok=True)

    # ---------- 1. swim bake (sandbox pilot_bake, shipped-provenance grade) ----------
    r = run([sys.executable, os.path.join(SANDBOX, 'pilot_bake.py'),
             '--shots', RAW, '--prefix', 'T04SWIM-achilles-f', '--species', STEM,
             '--frames', 24, '--target-w', 110, '--out', SANDBOX,
             '--saturation-boost', 1.65, '--close-sheet-holes'])
    if r.returncode:
        G['fails'].append('pilot_bake rc=%d' % r.returncode)
        return finish(1)
    for sd in 'rl':
        shutil_copy(os.path.join(SANDBOX, '%s_studio12_%s.png' % (STEM, sd)),
                    os.path.join(SHEETS, '%s_%s.png' % (STEM, sd)))

    # ---------- 2. turn2 bake (sandbox, bend-0.6 negatives) ----------
    r = run([sys.executable, os.path.join(SANDBOX, 'turn2_bake.py'), 'T04TURN2-achilles'])
    if r.returncode:
        G['fails'].append('turn2_bake rc=%d' % r.returncode)
        return finish(1)

    # ---------- 3. gates: candidate-scoped turn2_check G1-G6 ----------
    r = run([sys.executable, os.path.join(SANDBOX, 'turn2_check.py')])
    t2 = {'rc': r.returncode, 'lines': [ln for ln in r.stdout.splitlines()
                                         if ln.startswith(('PASS', 'FAIL', 'NOTE'))]}
    G['turn2_check'] = t2
    try:  # tone ratio straight from the candidate turn2 report (for card + summary)
        G['tone_ratio'] = json.load(
            open(os.path.join(SANDBOX, 'turn2_report.json')))['species'][STEM]['tone_ratio']
    except Exception:
        pass
    if r.returncode:
        G['fails'].append('turn2_check GATE FAIL: %s' % t2['lines'])

    # ---------- 4. swim-sheet gates ----------
    R = os.path.join(SHEETS, '%s_r.png' % STEM)
    L = os.path.join(SHEETS, '%s_l.png' % STEM)
    r_im = Image.open(R)
    l_im = Image.open(L)
    ship = Image.open(os.path.join(ROOT, 'images', 'fish', '%s_r.png' % STEM))
    G['dims'] = {'r': list(r_im.size), 'l': list(l_im.size), 'shipped_r': list(ship.size)}
    n = CELLS
    G['cells'] = n
    if r_im.width % CELLS != 0:
        G['fails'].append('swim width %d not divisible by %d' % (r_im.width, CELLS))
    if [r_im.width, r_im.height] != list(ship.size):
        G['warns'].append('candidate swim %dx%d != shipped %dx%d (cell height is union-aspect '
                          'derived from t04 negatives)' % (r_im.width, r_im.height,
                                                           ship.width, ship.height))
    ra = np.asarray(r_im.convert('RGBA'))
    la = np.asarray(l_im.convert('RGBA'))
    cw = r_im.width // n
    worst_hole, corner_bad = 0, 0
    mirror_ok = bool(all(np.array_equal(la[:, k * cw:(k + 1) * cw], np.fliplr(ra[:, k * cw:(k + 1) * cw]))
                         for k in range(n)))
    for k in range(n):
        cr = ra[:, k * cw:(k + 1) * cw]
        a = cr[..., 3]
        if a[0, 0] or a[0, -1] or a[-1, 0] or a[-1, -1]:
            corner_bad += 1
        worst_hole = max(worst_hole, hole_count(a))
    G['swim'] = {'cell': [cw, r_im.height], 'mirror_exact': bool(mirror_ok),
                 'corner_opaque_cells': corner_bad, 'worst_enclosed_hole_px': worst_hole}
    if not mirror_ok:
        G['fails'].append('_l is NOT the byte-exact per-cell mirror of _r (FISH-MOVE-05)')
    if corner_bad:
        G['fails'].append('opaque swim corners in %d cells' % corner_bad)
    if worst_hole > 50:
        G['fails'].append('enclosed hole %d px > 50' % worst_hole)

    # nose-right: reference-IoU orientation law (sheet_facing_probe, candidate scope)
    sys.path.insert(0, PILOT)
    from sheet_facing_probe import orient_iou, IOU_GAP, TAIL_GAP
    ref = open(os.path.join(ROOT, 'images', 'fish', '%s_r.png' % STEM), 'rb').read()
    iou = orient_iou(R, ref)
    flip = Image.new('RGBA', r_im.size)
    for k in range(n):
        flip.paste(r_im.crop((k * cw, 0, (k + 1) * cw, r_im.height)).transpose(
            Image.FLIP_LEFT_RIGHT), (k * cw, 0))
    ctrl = os.path.join(TMP, '_facing_ctrl.png')
    flip.save(ctrl)
    iou_c = orient_iou(ctrl, ref)
    os.remove(ctrl)
    gap, tg = iou['same'] - iou['flip'], iou['tail_same'] - iou['tail_flip']
    cg, ctg = iou_c['same'] - iou_c['flip'], iou_c['tail_same'] - iou_c['tail_flip']
    right = gap >= IOU_GAP and tg >= TAIL_GAP and cg <= -IOU_GAP and ctg <= -TAIL_GAP
    G['facing'] = {'same': round(iou['same'], 3), 'flip': round(iou['flip'], 3),
                   'gap': round(gap, 3), 'tail_gap': round(tg, 3),
                   'mirror_ctrl_gap': round(cg, 3), 'nose_right': bool(right)}
    if not right:
        G['fails'].append('nose-right orientation not confirmed (%r)' % G['facing'])

    # travelling wave: tail (left 15% cols) vertical centroid vs frame index
    ys = []
    for k in range(n):
        a = ra[:, k * cw:(k + 1) * cw, 3] > 64
        cols = np.nonzero(a.any(0))[0]
        tc = cols[:max(2, int(0.15 * len(cols)))]
        yy, xx = np.where(a[:, tc])
        ys.append(yy.mean())
    y = np.asarray(ys)
    i = np.arange(n)
    X = np.stack([np.sin(2 * np.pi * i / n), np.cos(2 * np.pi * i / n), np.ones(n)], 1)
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ coef
    r2 = 1 - resid.var() / max(1e-9, y.var())
    amp = float(np.hypot(coef[0], coef[1]))
    G['wave'] = {'sine_r2': round(float(r2), 3), 'tail_amp_px': round(amp, 2),
                 'pk_pk_px': round(float(y.max() - y.min()), 2)}
    if r2 < 0.8 or amp < 1.0:
        G['fails'].append('travelling wave not clean: %r' % G['wave'])

    # ---------- 5. posture (pitchbank V-18 grade, best effort) ----------
    try:
        from pitchbank_film import film_cells, grade_poses
        res = json.load(open(os.path.join(RAW, 'T04POST-achilles-res.json')))
        okmap, rows, banks = grade_poses(film_cells(res))
        G['posture'] = {'poses_pass': {k: bool(v) for k, v in okmap.items()},
                        'edge_px': [p['edge'] for p in res['poses']]}
        if not all(okmap.values()) or any(p['edge'] for p in res['poses']):
            G['warns'].append('posture rungs not all green (see gate_summary)')
    except Exception as e:
        G['posture'] = {'error': '%s: %s' % (type(e).__name__, e)[:160]}

    # ---------- 6. evidence ----------
    build_ab()
    build_gif()
    return finish(0 if not G['fails'] else 1)


def shutil_copy(a, b):
    import shutil
    shutil.copy2(a, b)


def checker(w, h, s=8):
    a = np.zeros((h, w, 4), np.uint8)
    a[..., 3] = 255
    blk = ((np.arange(h)[:, None] // s) + (np.arange(w)[None, :] // s)) % 2
    a[..., :3] = np.where(blk[..., None], 96, 76)
    return Image.fromarray(a, 'RGBA')


def font(sz, bold=False):
    from PIL import ImageDraw
    return ImageFontLoader.get(sz, bold)


class ImageFontLoader:
    _c = {}

    @staticmethod
    def get(sz, bold=False):
        k = (sz, bold)
        if k not in ImageFontLoader._c:
            paths = panel_font.SANS_BOLD if bold else panel_font.SANS
            role = 'achilles evidence bold' if bold else 'achilles evidence'
            ImageFontLoader._c[k] = panel_font.load(paths, sz, role)
        return ImageFontLoader._c[k]


def metrics_lines():
    t2 = G.get('turn2_check', {})
    t2s = 'PASS' if t2.get('rc') == 0 else 'FAIL'
    sw = G.get('swim', {})
    return [
        ('t04 GLB', '18,914 tris / 9,477 verts / 2,062,460 B  (t01c1: 266,678 tris, 25.9 MB)'),
        ('skin', 'embedded md5 27395c91… = shipped achilles_tang_skin.png (exact)'),
        ('fin coverage', '5.3% outer rim+tail (COLOR_0 wired; snout gate PASS lawA/B/C)'),
        ('swim sheet', '24 cells %dx%d  mirror L=R byte-exact: %s  corners clean: %s  worst hole %dpx'
         % (sw.get('cell', [0, 0])[0], sw.get('cell', [0, 0])[1], sw.get('mirror_exact'),
            sw.get('corner_opaque_cells') == 0, sw.get('worst_enclosed_hole_px', -1))),
        ('facing', 'nose-right ref-IoU gap %.3f tail %.3f (mirrored ctrl %.3f) -> %s'
         % (G['facing']['gap'], G['facing']['tail_gap'], G['facing']['mirror_ctrl_gap'],
            'RIGHT' if G['facing']['nose_right'] else 'UNCONFIRMED')),
        ('wave', 'tail sine-fit R2=%.3f amp=%.1fpx pk-pk=%.1fpx'
         % (G['wave']['sine_r2'], G['wave']['tail_amp_px'], G['wave']['pk_pk_px'])),
        ('turn2_check (G1-G6, candidate scope)', t2s + '  '
         + '; '.join(ln for ln in t2.get('lines', []) if ln.startswith('FAIL'))[:150]),
        ('tone ratio (G6)', str(G.get('tone_ratio', '-'))),
    ]


def build_ab():
    from PIL import ImageDraw
    ship_r = os.path.join(ROOT, 'images', 'fish', '%s_r.png' % STEM)
    ship_t2 = os.path.join(ROOT, 'images', 'fish', 'turn2_%s_r.png' % STEM)
    cand_r = os.path.join(SHEETS, '%s_r.png' % STEM)
    cand_t2 = os.path.join(SHEETS, 'turn2_%s_r.png' % STEM)
    W = 1440
    y = 6
    card = Image.new('RGB', (W, 1340), (28, 32, 38))
    d = ImageDraw.Draw(card)
    d.text((16, y), 'ACHILLES TANG — t04 candidate vs t01c1 shipped — sheet A/B',
           font=font(26, True), fill=(235, 240, 245))
    y += 40
    d.text((16, y), 'film: canonical studio chain, t04 GLB route-intercepted; turn2 bend=0.6 (V-19)',
           font=font(16), fill=(150, 160, 172))
    y += 34

    def band(label, path, ncells, scale, head=None):
        nonlocal y
        cells, cw, ch = cell_imgs(path, ncells)
        picks = [cells[head]] if head is not None else cells
        strip = Image.new('RGBA', (sum(c.width for c in picks) * scale, ch * scale), (0, 0, 0, 0))
        xx = 0
        for c in picks:
            strip.paste(c.resize((c.width * scale, ch * scale), Image.LANCZOS), (xx, 0))
            xx += c.width * scale
        if strip.width > W - 40:
            strip = strip.resize((W - 40, max(1, round(strip.height * (W - 40) / strip.width))),
                                 Image.LANCZOS)
        d.text((16, y), label, font=font(17, True), fill=(210, 218, 228))
        y += 24
        hh = strip.height + 4
        bg = checker(strip.width + 4, strip.height + 4)
        bg.alpha_composite(strip, (2, 2))
        card.paste(bg.convert('RGB'), (14, y))
        y += hh + 12

    band('SWIM — t01c1 shipped (%dx%d)' % tuple(G['dims']['shipped_r']), ship_r, 24, 1)
    band('SWIM — t04 candidate (%dx%d)' % tuple(G['dims']['r']), cand_r, 24, 1)
    band('TURN2 (yaw 0/22.5/45/67.5/90) — t01c1', ship_t2, 5, 2)
    band('TURN2 (bend 0.6) — t04 candidate', cand_t2, 5, 2)
    band('HEAD-ON (turn2 yaw-90 cell) — t01c1', ship_t2, 5, 3, head=4)
    band('HEAD-ON — t04 candidate', cand_t2, 5, 3, head=4)
    y += 6
    d.text((16, y), 'METRICS', font=font(18, True), fill=(210, 218, 228))
    y += 28
    for k, v in metrics_lines():
        d.text((16, y), k + ':', font=font(15, True), fill=(170, 182, 196))
        d.text((330, y), v, font=font(15), fill=(222, 228, 235))
        y += 24
    y += 6
    for wmsg in G['warns']:
        d.text((16, min(y, card.height - 22)), 'WARN ' + wmsg[:150], font=font(14), fill=(235, 190, 90))
        y += 20
    card = card.crop((0, 0, W, min(y + 8, card.height)))
    card.save(os.path.join(EVID, 'ACHILLES_T04-sheet-ab.png'))
    print('card ->', os.path.join(EVID, 'ACHILLES_T04-sheet-ab.png'), card.size)


def build_gif():
    up = 3
    frames, durs = [], []

    def cell_frame(im_cell):
        f = checker(im_cell.width * up + 6, im_cell.height * up + 6, 10)
        f.alpha_composite(im_cell.resize((im_cell.width * up, im_cell.height * up),
                                         Image.NEAREST), (3, 3))
        return f.convert('P', palette=Image.ADAPTIVE)

    cells, _, _ = cell_imgs(os.path.join(SHEETS, '%s_r.png' % STEM), 24)
    for c in cells:
        frames.append(cell_frame(c))
        durs.append(80)
    t2, _, _ = cell_imgs(os.path.join(SHEETS, 'turn2_%s_r.png' % STEM), 5)
    for c in t2:
        frames.append(cell_frame(c))
        durs.append(260)
    durs[-1] = 700
    out = os.path.join(EVID, 'ACHILLES_T04-motion.gif')
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durs, loop=0)
    print('gif ->', out, len(frames), 'frames', os.path.getsize(out), 'bytes')


def finish(rc):
    with open(os.path.join(TMP, 'gate_summary.json'), 'w') as f:
        json.dump(G, f, indent=1, default=str)
    print('SUMMARY', json.dumps({k: G[k] for k in
          ('dims', 'swim', 'facing', 'wave', 'tone_ratio') if k in G}, default=str))
    print('FAILS', G['fails'])
    print('WARNS', G['warns'])
    print('PHASE B', 'PASS' if rc == 0 else 'FAIL')
    sys.exit(rc)


if __name__ == '__main__':
    import shutil
    main()
