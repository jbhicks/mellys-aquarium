"""pose_anatomy_gate.py — stage 8: unintended roll/pitch and leading-end anatomy,
measured on every studio fish in BOTH spaces, no flags consulted.

WHY (human-eye lesson, 2026-11-13 legend review): spotfin shipped as a fish pitched
~45 deg with its sail read as a head, while every flag/s-axis gate passed - because
the diagonal pose was baked into the rest geometry by the prep leveler (a fish
photographed swimming diagonally), and the s parameterization runs along the photo
columns, so s-space probes measure a "straight" fish inside a diagonal body.
The silhouette does not lie: measure it.

Laws (calibrated 2026-11-13 on the fleet):
  GLB rest pose (body verts, fin tag excluded):
   PITCH    body centerline (s-binned centroids) slope vs horizon. Band |p| <= 10 deg
            (measured fleet: puffer 0.0, ornate -1.8, yellow +4.7, raccoon -5.2).
   SILTILT  principal axis of the body-vertex silhouette (y-z) vs the body z axis.
            Healthy fish read 170-178 deg; the diagonal spotfin read 39. Band: within
            20 deg of the axis (tilt >= 160 or <= 20).
  SHEET (production 24-frame _r):
   NOSE     swing law: the gait travels along s, so the TAIL end moves more
            frame-to-frame. The high-swing end must be LEFT (nose right, contract).
            Controls (human-approved art): yellow/convict/achilles/raccoon/ornate.
   PITCH    per-frame silhouette PCA median |<=25 deg| (sails legitimately tilt the
            PCA; the spotfin diagonal read +49; spread is reported, not judged).
Usage: python pose_anatomy_gate.py [species-id ...]   (default: studio fleet)
Exit 0 iff every checked row passes.
"""
import json
import math
import os
import re
import struct
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

SHEET_FOR = {'yellow': 'yellow_tang', 'convict': 'convict_tang', 'achilles': 'achilles_tang',
             'puffer': 'stripebelly_puffer', 'spotfin': 'spotfin', 'moorish': 'moorish_idol',
             'humuhumu': 'humuhumu', 'raccoon': 'raccoon_butterfly', 'ornate': 'ornate_butterfly',
             'saddle': 'saddle_wrasse', 'anthias': 'anthias', 'parrot': 'parrotfish',
             'cleaner': 'cleaner_wrasse'}


def glb_body(path):
    raw = open(path, 'rb').read()
    ln = struct.unpack('<I', raw[12:16])[0]
    js = json.loads(raw[20:20 + ln]); bin_start = 20 + ln + 8

    def acc(a):
        b = js['bufferViews'][a['bufferView']]
        dt = CT[a['componentType']]; n = NC[a['type']]
        item = n * dt().itemsize
        stride = b.get('byteStride', 0) or item
        base = bin_start + b.get('byteOffset', 0) + a.get('byteOffset', 0)
        if stride == item:
            arr = np.frombuffer(raw[base:base + a['count'] * item], dtype=dt).reshape(a['count'], n)
        else:
            buf = np.frombuffer(raw[base:base + a['count'] * stride], dtype=dt)
            arr = buf.reshape(a['count'], stride // dt().itemsize)[:, :n]
        return arr if dt is np.float32 else arr.astype(np.float32) / 255.0

    P, C = [], []
    for m in js['meshes']:
        for pr in m['primitives']:
            at = pr['attributes']
            P.append(acc(js['accessors'][at['POSITION']]))
            if 'COLOR_0' in at:
                C.append(acc(js['accessors'][at['COLOR_0']]))
    return np.vstack(P), (np.vstack(C) if C else None)


def pca_axis(a, b):
    v = np.linalg.eigh(np.cov(np.vstack([a - a.mean(), b - b.mean()])))[1][:, -1]
    return v


def glb_pose(path):
    pos, col = glb_body(path)
    if col is None or col.shape[1] < 2:
        return None
    if col.max() > 1.5:
        col = col / 255.0
    s = np.clip(col[:, 1].astype(np.float64), 0, 1)
    bb = pos[col[:, 0] < 0.5]
    bs = s[col[:, 0] < 0.5]
    if len(bb) < 5000:
        bb, bs = pos, s
    cy, cz = [], []
    edges = np.linspace(0.03, 0.97, 18)
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (bs >= lo) & (bs < hi)
        if m.sum() < 50:
            continue
        cy.append(bb[m][:, 1].mean()); cz.append(bb[m][:, 2].mean())
    if len(cy) < 6:
        return None
    pitch = math.degrees(math.atan(np.polyfit(np.array(cz), np.array(cy), 1)[0]))
    v = pca_axis(bb[:, 2].astype(float), bb[:, 1].astype(float))
    tilt = math.degrees(math.atan2(v[1], v[0])) % 180.0
    return pitch, tilt


def sheet_pose(stem):
    p = os.path.join(ROOT, 'images', 'fish', stem + '_r.png')
    if not os.path.exists(p):
        return None
    im = Image.open(p).convert('RGBA')
    W, H = im.size; n = 24; cw = W // n
    ms = [np.asarray(im.crop((i * cw, 0, (i + 1) * cw, H)))[..., 3] > 8 for i in range(n)]
    ms = [m for m in ms if m.sum() > 200]
    if len(ms) < 20:
        return None
    w = ms[0].shape[1]; k = max(2, int(w * 0.06))

    def end(side):
        # CALIBRATION 2026-11-13 (spotfin direct-2D promotion): the end bands are
        # taken from the CONTENT bbox, not the cell border — art with generous
        # side margins (direct-2D cells) read empty and returned NaN, and NaN
        # comparisons silently printed 'left'. Same law (tail swings more), now
        # margin-proof; identical result on the old zero-margin filmed fleet.
        ys_c, areas = [], []
        for m in ms:
            xs = np.where(m.any(0))[0]
            x0, x1 = int(xs.min()), int(xs.max()) + 1
            colseg = m[:, x0:x0 + k] if side == 'l' else m[:, x1 - k:x1]
            areas.append(float(colseg.sum()))
            yy, _ = np.where(colseg)
            ys_c.append(yy.mean() if len(yy) else np.nan)
        a = np.array(areas)
        return float(np.nanstd(ys_c)) + 20 * a.std() / max(1.0, a.mean())

    sl, sr = end('l'), end('r')
    if not (np.isfinite(sl) and np.isfinite(sr)):
        return None
    nose = 'right' if sl > sr else 'left'
    pitches = []
    for m in ms:
        ys, xs = np.where(m)
        v = pca_axis(xs.astype(float), -(ys.astype(float)))
        a = math.degrees(math.atan2(v[1], v[0])) % 180.0
        pitches.append(min(a, 180 - a) * (1 if a <= 90 else -1))
    return nose, float(np.median(pitches)), float(np.ptp(pitches)), sl / max(0.1, sr)


def main(ids=None):
    mainjs = open(os.path.join(ROOT, 'tools', 'webgl', 'main.js'), encoding='utf-8').read()
    glb_map = {m.group(1): m.group(2) for m in
               re.finditer(r"(\w+):\s*'(/tools/fish-3d/[^']+\.glb)'", mainjs)}
    for fid in ids or sorted(glb_map):
        gpath = os.path.join(ROOT, glb_map[fid].lstrip('/').replace('/', os.sep))
        if not os.path.exists(gpath):
            print('%-10s GLB missing %s' % (fid, glb_map[fid]))
            return 1
        r = glb_pose(gpath)
        if r is None:
            print('%-10s SKIP (no COLOR_0 s-channel)' % fid)
            continue
        pitch, tilt = r
        glb_ok = abs(pitch) <= 10 and (tilt >= 160 or tilt <= 20)
        sheet = sheet_pose(SHEET_FOR.get(fid, fid))
        if sheet:
            nose, medp, spread, ratio = sheet
            sheet_ok = nose == 'right' and abs(medp) <= 25
            print('%-10s GLB pitch %+5.1f tilt %5.1f %-4s | sheet nose %-5s (swing x%4.1f) pitch %+5.1f spread %4.1f %-4s' %
                  (fid, pitch, tilt, 'OK' if glb_ok else 'FAIL', nose, ratio, medp, spread, 'OK' if sheet_ok else 'FAIL'))
            if not (glb_ok and sheet_ok):
                main.fails.append(fid)
        else:
            print('%-10s GLB pitch %+5.1f tilt %5.1f %-4s | sheet: none' % (fid, pitch, tilt, 'OK' if glb_ok else 'FAIL'))
            if not glb_ok:
                main.fails.append(fid)
    return 0


if __name__ == '__main__':
    main.fails = []
    sys.exit(main(sys.argv[1:] or None) or (1 if main.fails else 0))
