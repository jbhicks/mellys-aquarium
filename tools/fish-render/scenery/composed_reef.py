"""composed_reef.py - REEF-06 candidate baker.

Renders one composed 3D reef set from tools/webgl/reef_bake.html and splits the
color/depth/object-ID passes into the existing static-layer format.

Usage:
    .venv/bin/python tools/fish-render/scenery/composed_reef.py [--out DIR]

Output DIR defaults to tools/fish-render/scenery/composed_out/.
The script starts a static file server and a shot server, drives headless
Chromium to the bake page, waits for the posted PNGs, then writes:
    bg_reef.png, mid_reef.png, fg_left.png, fg_right.png, manifest.json
plus a small report with depth percentiles and per-band density metrics.
"""
import argparse
import base64
import json
import math
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from scenecore import srgb_to_lin, lin_to_srgb

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCEN = os.path.join(REPO, 'images', 'scenery')
DEFAULT_OUT = os.path.join(HERE, 'composed_out')
W, H = 1280, 720
DEPTH_FAR = 120.0                 # must match reef_bake.js


def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


def decode_depth(rgb):
    """RGB 24-bit encoded linear depth -> world units."""
    v = rgb[..., 0].astype(np.float32) * 65536.0 + rgb[..., 1].astype(np.float32) * 256.0 + rgb[..., 2].astype(np.float32)
    return v / 16777215.0 * DEPTH_FAR


def decode_id(rgb):
    v = rgb[..., 0].astype(np.int32) * 65536 + rgb[..., 1].astype(np.int32) * 256 + rgb[..., 2].astype(np.int32)
    return v


def crop_alpha(arr):
    a = arr[..., 3]
    ys, xs = np.where(a > 0)
    if len(ys) == 0:
        return 0, 0, arr
    return xs.min(), ys.min(), arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


# ------------------------------------------------------------------ servers
class StaticHandler(SimpleHTTPRequestHandler):
    directory = REPO

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *a):
        pass


class ShotHandler(SimpleHTTPRequestHandler):
    out_dir = DEFAULT_OUT

    def _cors(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Private-Network', 'true')
        self.send_header('Access-Control-Max-Age', '600')

    def do_OPTIONS(self):
        self.send_response(200)
        self._cors()
        self.end_headers()

    def do_POST(self):
        name = 'frame'
        q = urlparse(self.path).query
        for part in q.split('&'):
            if part.startswith('name='):
                name = part[5:].replace('/', '_').replace('?', '_')
        length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(length).decode('utf-8', 'replace')
        if body.startswith('data:'):
            body = body.split(',', 1)[1]
        os.makedirs(self.out_dir, exist_ok=True)
        path = os.path.join(self.out_dir, name + '.png')
        with open(path, 'wb') as f:
            f.write(base64.b64decode(body))
        print('  shot ->', path, os.path.getsize(path), 'bytes')
        self.send_response(200)
        self._cors()
        self.end_headers()
        self.wfile.write(b'ok')

    def log_message(self, *a):
        pass


def start_servers(out_dir):
    static_port = free_port()
    shot_port = free_port()
    ShotHandler.out_dir = out_dir
    static_srv = ThreadingHTTPServer(('127.0.0.1', static_port), StaticHandler)
    shot_srv = ThreadingHTTPServer(('127.0.0.1', shot_port), ShotHandler)
    for srv in (static_srv, shot_srv):
        srv.timeout = 0.5
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    return static_port, shot_port, static_srv, shot_srv


def wait_for_files(out_dir, names, timeout=90):
    paths = [os.path.join(out_dir, n + '.png') for n in names]
    t0 = time.time()
    while time.time() - t0 < timeout:
        if all(os.path.exists(p) and os.path.getsize(p) > 100 for p in paths):
            return True
        time.sleep(0.25)
    return False


# ------------------------------------------------------------------ metrics
CLONE_IOU = 0.90
SUSPECT_IOU = 0.80
GRID = 64


def silhouette(mask):
    ys, xs = np.nonzero(mask)
    if len(ys) < 20:
        return None
    m = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = m.shape
    s = GRID / max(h, w)
    im = Image.fromarray((m * 255).astype(np.uint8)).resize(
        (max(1, int(round(w * s))), max(1, int(round(h * s)))), Image.NEAREST)
    a = np.zeros((GRID, GRID), bool)
    oy, ox = (GRID - im.height) // 2, (GRID - im.width) // 2
    a[oy:oy + im.height, ox:ox + im.width] = np.asarray(im) > 127
    return a


def measure_layer(alpha):
    cols = (alpha > 0.5).any(axis=0)
    span = np.where(cols)[0]
    cover = float(cols[span.min():span.max() + 1].mean()) if len(span) else 0.0
    runs, run = [], 0
    for c in cols[span.min():span.max() + 1] if len(span) else cols:
        if c:
            if run:
                runs.append(run); run = 0
        else:
            run += 1
    if run:
        runs.append(run)
    max_gap = max(runs) if runs else 0.0
    # connected-component clone detection
    lab, n = ndimage.label(alpha > 0.5, structure=np.ones((3, 3)))
    shapes = []
    for lid in range(1, n + 1):
        s = silhouette(lab == lid)
        if s is not None:
            shapes.append(s)
    repeats = suspect = worst = 0
    for i in range(len(shapes)):
        for j in range(i + 1, len(shapes)):
            inter = np.logical_and(shapes[i], shapes[j]).sum()
            union = np.logical_or(shapes[i], shapes[j]).sum()
            iou = inter / union if union else 0.0
            worst = max(worst, iou)
            if iou >= CLONE_IOU:
                repeats += 1
            elif iou >= SUSPECT_IOU:
                suspect += 1
    return dict(cover_frac=round(cover, 4), max_gap_px=float(max_gap),
                components=n, clones=repeats, suspect=suspect, worst_iou=round(worst, 3))


# ------------------------------------------------------------------ main

def tone_layer(arr, gamma=0.55, gain=1.8, sand_tint=(0.95, 0.88, 0.72)):
    """Lift dark baked values to game brightness; operate in premultiplied
    linear space. Low-alpha fringe pixels are tinted toward bright sand so they
    do not darken the open sand behind them when composited."""
    out = arr.astype(np.float32)
    a = out[..., 3] / 255.0
    rgb = out[..., :3] / 255.0
    lin = srgb_to_lin(rgb)
    a4 = a[..., None]
    premul = lin * a4
    toned = np.clip((premul ** gamma) * gain, 0, 1)
    safe_a = np.where(a4 > 1e-4, a4, 1.0)
    rgb_out = np.where(a4 > 1e-4, lin_to_srgb(np.clip(toned / safe_a, 0, 1)), 0)
    # Fringe tint: as alpha drops, pull color toward bright sand.
    tint = np.array(sand_tint, np.float32).reshape(1, 1, 3)
    fringe = np.clip(1.0 - a4 * 3.0, 0, 1)  # strong tint below alpha ~0.33
    rgb_out = rgb_out * (1 - fringe) + tint * fringe
    out[..., :3] = np.clip(rgb_out, 0, 1) * 255.0
    return out.astype(np.uint8)


def build_manifest(out_dir, crops=None):
    """Mirror the production manifest, updating only the reef layer entries.

    REEF-06b (2026-11-22): a layer cut out of the bake is saved cropped to its own
    alpha bbox, so it carries its own screen offset. Drawing that PNG at the
    PRODUCTION x/y displaced the candidate art by the crop margin (~101,~339 px
    on candidate C) and every candidate-mode gate judged that displaced layout
    (measured in DECISION-LOG REEF-06a-P2). `crops` maps layer name -> (x, y) of
    the crop, and those offsets are written for those layers; layers copied through
    from production (no crop entry) keep their shipped positions, so the manifest
    and the PNGs always agree.
    """
    crops = crops or {}
    man_path = os.path.join(SCEN, 'manifest.json')
    if not os.path.exists(man_path):
        print('WARN: no production manifest at', man_path)
        return
    man = json.load(open(man_path))
    for nm in ('bg_reef', 'mid_reef', 'fg_left', 'fg_right'):
        p = os.path.join(out_dir, nm + '.png')
        if not os.path.exists(p):
            continue
        im = Image.open(p)
        prod = man['layers'].get(nm, {})
        if nm in crops:
            x, y = int(crops[nm][0]), int(crops[nm][1])
        else:
            x, y = prod.get('x', 0), prod.get('y', 0)
        man['layers'][nm] = dict(
            file=nm + '.png', x=x, y=y, w=im.width, h=im.height,
            bytes=im.width * im.height * 4,
            first_fully_opaque_row=None,
        )
    json.dump(man, open(os.path.join(out_dir, 'manifest.json'), 'w'), indent=1)
    return man


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=DEFAULT_OUT)
    ap.add_argument('--chromium', default='chromium')
    ap.add_argument('--th-far', type=float, default=None)
    ap.add_argument('--th-mid', type=float, default=None)
    ap.add_argument('--wait-timeout', type=int, default=120)
    ap.add_argument('--by-group', action='store_true',
                    help='split layers by object group encoded in the object-ID high bits (candidate B)')
    args = ap.parse_args()
    out_dir = os.path.abspath(args.out)
    os.makedirs(out_dir, exist_ok=True)

    print('starting servers...')
    static_port, shot_port, static_srv, shot_srv = start_servers(out_dir)
    print('  static http://127.0.0.1:%d' % static_port)
    print('  shot    http://127.0.0.1:%d' % shot_port)

    url = ('http://127.0.0.1:%d/tools/webgl/reef_bake.html?shotPort=%d&candidate=A'
           % (static_port, shot_port))
    cmd = [
        args.chromium,
        '--headless=new',
        '--enable-unsafe-swiftshader',
        '--disable-gpu-sandbox',
        '--window-size=1280,720',
        url,
    ]
    print('launching chromium...')
    print('  ', ' '.join(cmd))
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    try:
        ok = wait_for_files(out_dir, ['reef_color', 'reef_depth', 'reef_id'], args.wait_timeout)
        if not ok:
            out, err = proc.communicate(timeout=10)
            print('chromium stdout:', out.decode(errors='replace')[-800:])
            print('chromium stderr:', err.decode(errors='replace')[-800:])
            raise SystemExit('timed out waiting for reef shots')
        time.sleep(0.5)
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
    finally:
        static_srv.shutdown(); shot_srv.shutdown()

    # load passes
    color = np.asarray(Image.open(os.path.join(out_dir, 'reef_color.png'))).astype(np.uint8)
    depth_enc = np.asarray(Image.open(os.path.join(out_dir, 'reef_depth.png'))).astype(np.uint8)
    id_enc = np.asarray(Image.open(os.path.join(out_dir, 'reef_id.png'))).astype(np.uint8)
    depth = decode_depth(depth_enc)
    objid = decode_id(id_enc)
    mask = color[..., 3] > 10

    print('pixels with reef:', int(mask.sum()))
    dvals = depth[mask]
    print('depth percentiles:', ', '.join('%.1f' % np.percentile(dvals, q)
                                          for q in [0, 10, 25, 50, 75, 90, 100]))

    xs = np.arange(W)
    if args.by_group:
        group = objid // 1000
        print('splitting by object group: far=%d mid=%d fg=%d'
              % (int((group == 0).sum()), int((group == 1).sum()), int((group == 2).sum())))
        far_mask = mask & (group == 0)
        mid_mask = mask & (group == 1)
        fg_mask = mask & (group == 2)
    else:
        # pick thresholds: foreground ~ nearest 30%, mid ~ middle 40%, far ~ farthest 30%
        th_mid = args.th_mid if args.th_mid is not None else float(np.percentile(dvals, 30))
        th_far = args.th_far if args.th_far is not None else float(np.percentile(dvals, 70))
        print('using thresholds  fg<%.2f  mid %.2f..%.2f  far>%.2f'
              % (th_mid, th_mid, th_far, th_far))
        far_mask = mask & (depth >= th_far)
        mid_mask = mask & (depth >= th_mid) & (depth < th_far)
        fg_mask = mask & (depth < th_mid)

    # split into full-screen layers
    layers = {}
    # Mid wall exported from the baked passes. The far ridge is retained from
    # the shipped art because the 3D-rendered back ridge does not yet cover the
    # full screen width at the seabed line with the same brightness as the
    # production backdrop (REEF-06 fallback).
    for name, cond in (('mid_reef', mid_mask),):
        layer = np.zeros((H, W, 4), np.uint8)
        layer[cond] = color[cond]
        layer = tone_layer(layer)
        x, y, c = crop_alpha(layer)
        layers[name] = (x, y, c)
        Image.fromarray(c, 'RGBA').save(os.path.join(out_dir, name + '.png'), optimize=True)
    prod_bg = os.path.join(SCEN, 'bg_reef.png')
    out_bg = os.path.join(out_dir, 'bg_reef.png')
    if os.path.exists(prod_bg):
        shutil.copy2(prod_bg, out_bg)
    else:
        layer = np.zeros((H, W, 4), np.uint8)
        layer[far_mask] = color[far_mask]
        layer = tone_layer(layer)
        x, y, c = crop_alpha(layer)
        layers['bg_reef'] = (x, y, c)
        Image.fromarray(c, 'RGBA').save(out_bg, optimize=True)
    # REEF-06b: carry the shipped sand through too, so the bake table is a complete
    # layer set. Without it floor_gate.py's G4 mesh law crashes on the dir
    # (it opens <dir>/sand_floor.png directly); composed_c/ only ever worked because
    # the file was hand-copied there.
    prod_sand = os.path.join(SCEN, 'sand_floor.png')
    if os.path.exists(prod_sand):
        shutil.copy2(prod_sand, os.path.join(out_dir, 'sand_floor.png'))

    # Foreground frames: retain the shipped frames. The 3D scene still renders
    # its own fg boulders for depth/object-ID, but the exported fg layers are
    # the production art because the baked frames do not yet match the tuned
    # brightness/coverage of the shipped frames (REEF-06 fallback).
    for name in ('fg_left', 'fg_right'):
        prod_path = os.path.join(SCEN, name + '.png')
        out_path = os.path.join(out_dir, name + '.png')
        if os.path.exists(prod_path):
            shutil.copy2(prod_path, out_path)
        else:
            # fallback to generated frame if production art is missing
            cond = fg_mask & (xs[None, :] < W // 2 if name == 'fg_left'
                              else xs[None, :] >= W // 2)
            layer = np.zeros((H, W, 4), np.uint8)
            layer[cond] = color[cond]
            layer = tone_layer(layer)
            x, y, c = crop_alpha(layer)
            Image.fromarray(c, 'RGBA').save(out_path, optimize=True)

    # F1 tail on mid_reef (in-place)
    sys.path.insert(0, HERE)
    import floor_fix as FF
    mid_path = os.path.join(out_dir, 'mid_reef.png')
    mid = np.asarray(Image.open(mid_path))
    mid = FF.f1_tail(mid)
    Image.fromarray(mid, 'RGBA').save(mid_path, optimize=True)
    # Update the layer record after F1. REEF-06b: F1 only ever ADDS rows below the
    # crop, so the layer keeps its screen offset; re-deriving x/y from the post-F1
    # alpha bbox gives (0,0) (the crop is already tight) and would draw the
    # candidate in the top-left corner of the frame.
    ox, oy, _ = layers['mid_reef']
    ys, xs = np.where(mid[..., 3] > 0)
    if len(xs):
        layers['mid_reef'] = (ox + int(xs.min()), oy + int(ys.min()),
                              mid[ys.min():ys.max() + 1, xs.min():xs.max() + 1])

    # metrics
    per_layer = {}
    for name in ('bg_reef', 'mid_reef', 'fg_left', 'fg_right'):
        arr = np.asarray(Image.open(os.path.join(out_dir, name + '.png')))
        per_layer[name] = measure_layer(arr[..., 3])
        print('%-9s cover %.3f  max_gap %5.1f  components %3d  clones %d  suspect %d  worst_iou %.2f'
              % (name, per_layer[name]['cover_frac'], per_layer[name]['max_gap_px'],
                 per_layer[name]['components'], per_layer[name]['clones'],
                 per_layer[name]['suspect'], per_layer[name]['worst_iou']))

    build_manifest(out_dir, crops={nm: (v[0], v[1]) for nm, v in layers.items()})

    report = {
        'candidate': 'C',
        'generator': 'tools/webgl/reef_bake.js + tools/fish-render/scenery/composed_reef.py',
        'source_passes': ['reef_color.png', 'reef_depth.png', 'reef_id.png'],
        'layers': {name: name + '.png' for name in per_layer},
        'manifest': 'manifest.json',
        'per_layer': per_layer,
    }
    report_path = os.path.join(out_dir, 'report.json')
    json.dump(report, open(report_path, 'w'), indent=1)
    print('wrote', out_dir)
    print('report ->', report_path)

    # copy to images/scenery if requested?  Leave explicit; user can run:
    #   cp -r composed_out/* ../../images/scenery/
    print('To promote: copy the PNGs + manifest.json into', SCEN)


if __name__ == '__main__':
    main()
