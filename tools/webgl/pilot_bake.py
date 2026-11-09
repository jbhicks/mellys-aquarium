#!/usr/bin/env python3
"""Phase-10 method proof: the WebGL studio's film frames -> the channel's sheet format.

This is the dry-run baker for the baked-art library plan (ROADMAP "Baked-art
library architecture"): it takes the transparent-background captures produced
by the studio's film mode (render-to-RT, alpha, no composer, linear color) and
builds exactly the files the shipping channel loads from pkg:/images/fish/.

usage: python pilot_bake.py --shots <dir with B-pilot-tang2-fK.png> [--out pilot]

Outputs (in --out):
  tang_master.png             the 12-frame film strip at capture resolution
  yellow_tang_studio_r/_l.png 6-frame channel sheet (even frames) - swap-in for
                              the current art, same fishFrames() == 6 contract
  tang_studio12_r/_l.png      the same cycle as a 12-frame strip (library format)
  tang_contact.png            checkerboard contact sheet, for human eyes
  REPORT.md                   measured bytes + the decoded-RAM budget table
"""
import argparse, hashlib, json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))  # repo root
# three's ACESFilmicToneMapping (main.js: ACES @ exposure 1.05, OutputPass) +
# sRGB encode, formula taken verbatim from vendor/three.module.js
# tonemapping_pars_fragment so the bake matches the live view byte-for-byte.
# (GLSL mat3 is column-major -> rows below are the transposed columns.)
EXPOSURE = 1.05
ACES_IN = np.array([[0.59719, 0.35458, 0.04823],
                    [0.07600, 0.90834, 0.01566],
                    [0.02840, 0.13383, 0.83777]])
ACES_OUT = np.array([[1.60475, -0.53108, -0.07367],
                     [-0.10208, 1.10813, -0.00605],
                     [-0.00327, -0.07276, 1.07602]])

def aces_then_srgb(rgb01):
    c = rgb01 * (EXPOSURE / 0.6) @ ACES_IN.T
    a = c * (c + 0.0245786) - 0.000090537
    b = c * (0.983729 * c + 0.4329510) + 0.238081
    c = np.clip(a / b, 0.0, None) @ ACES_OUT.T
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)

# copied from tools/fish-render/make_sheets.py (premultiplied Lanczos) so the
# pilot and the production baker downscale byte-identically
def downscale(fr, tw):
    if tw >= fr.width:
        return fr
    th = max(1, round(fr.height * tw / fr.width))
    a = np.asarray(fr).astype(np.float32) / 255.0
    pm = np.dstack([a[..., :3] * a[..., 3:4], a[..., 3:4]])
    chans = [Image.fromarray(pm[..., c]).resize((tw, th), Image.LANCZOS) for c in range(4)]
    out = np.dstack([np.asarray(c) for c in chans]).clip(0, 1)
    al = out[..., 3:4]
    rgb = np.where(al > 1e-4, out[..., :3] / np.maximum(al, 1e-4), 0).clip(0, 1)
    return Image.fromarray((np.dstack([rgb, al]) * 255 + 0.5).astype('uint8'), 'RGBA')


def strip(frames):
    fw, fh = frames[0].size
    s = Image.new('RGBA', (fw * len(frames), fh), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        s.paste(fr, (i * fw, 0))
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--shots', required=True)
    ap.add_argument('--out', default=os.path.join(HERE, 'pilot'))
    ap.add_argument('--prefix', default='B-pilot-tang2-f')
    ap.add_argument('--frames', type=int, default=12)
    ap.add_argument('--target-w', type=int, default=110)  # make_sheets TARGET_W[yellow_tang]
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    # 1. load film frames; verify they differ; find the union silhouette
    fr_list, hashes, boxes = [], [], []
    union = [10 ** 9, 10 ** 9, -1, -1]
    for k in range(a.frames):
        p = os.path.join(a.shots, f'{a.prefix}{k}.png')
        im = Image.open(p).convert('RGBA')
        arr = np.asarray(im).astype(np.float32)
        # the RT read is linear light (no tone map applied on write); ACES +
        # sRGB exactly as the live OutputPass does
        srgb = (aces_then_srgb(arr[..., :3] / 255.0) * 255).round().clip(0, 255).astype('uint8')
        im = Image.fromarray(np.dstack([srgb, arr[..., 3].astype('uint8')]), 'RGBA')
        fr_list.append(im)
        hashes.append(hashlib.md5(im.tobytes()).hexdigest()[:8])
        al = np.asarray(im)[..., 3]
        ys, xs = np.where(al > 8)
        bb = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
        boxes.append(bb + [len(xs)])
        union = [min(union[0], bb[0]), min(union[1], bb[1]), max(union[2], bb[2]), max(union[3], bb[3])]
    distinct = len(set(hashes))
    FW, FH = fr_list[0].size
    pad = 10
    box = (max(0, union[0] - pad), max(0, union[1] - pad),
           min(FW, union[2] + pad + 1), min(FH, union[3] + pad + 1))
    cropped = [im.crop(box) for im in fr_list]

    # 2. master film strip (capture res)
    master = strip(cropped)
    master.save(os.path.join(a.out, 'tang_master.png'), optimize=True)

    # 3. channel-format sheets (downscale to the product's cell width)
    small = [downscale(fr, a.target_w) for fr in cropped]
    def write_r_l(img12, tag):
        outs = {}
        for sfx, img in (('r', img12), ('l', ImageOps_mirror(img12))):
            p = os.path.join(a.out, tag + '_' + sfx + '.png')
            img.save(p, optimize=True)
            outs[sfx] = (os.path.getsize(p), img.size)
        return outs
    def ImageOps_mirror(img):
        return img.transpose(Image.FLIP_LEFT_RIGHT)
    sheet12 = strip(small)
    s12 = write_r_l(sheet12, 'tang_studio12')
    s6 = write_r_l(strip(small[::2]), 'yellow_tang_studio')

    # 4. contact sheet for human review (per-CELL size — master.size is the
    # whole 12-frame strip; using it for cells stretched every frame 5x)
    cellw, cellh = master.size[0] // len(cropped), master.size[1]
    tw = 380
    th = int(cellh * tw / cellw)
    grid = Image.new('RGBA', ((tw + 8) * 4, (th + 8) * 3), (40, 46, 56, 255))
    chk = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
    ca = np.zeros((th, tw, 4), np.uint8); ca[((np.arange(th)[:, None] // 12) + (np.arange(tw)[None, :] // 12)) % 2] = (200, 200, 200, 255)
    chk = Image.fromarray(ca)
    for i, fr in enumerate(cropped):
        cell = fr.resize((tw, th), Image.LANCZOS)
        bg = chk.copy(); bg.alpha_composite(cell)
        grid.paste(bg, (8 + (i % 4) * (tw + 8), 8 + (i // 4) * (th + 8)))
    grid.save(os.path.join(a.out, 'tang_contact.png'))

    # 5. budget: current production art vs the library shape
    prod_dir = os.path.join(ROOT, 'images', 'fish')
    def sheet_stats(path):
        im = Image.open(path)
        return os.path.getsize(path), im.width, im.height, im.width * im.height * 4
    prod = {}
    for name in sorted(os.listdir(prod_dir)):
        if name.endswith('_r.png') and not name.startswith('turn_'):
            prod[name] = sheet_stats(os.path.join(prod_dir, name))
    tot_png = sum(v[0] for v in prod.values())
    # decoded RAM model of artJobStep: raw _r + raw _l + one bitmap per
    # (bucket, dir); bucket scales from main.brs depthBuckets()
    BUCKETS = [1.22, 0.76, 0.54]
    def decoded(png_w, png_h):
        raw = png_w * png_h * 4 * 2
        buckets = sum(s * s for s in BUCKETS) * 2 * raw / 2
        return raw + buckets
    prod_dec = sum(decoded(v[1], v[2]) for v in prod.values())
    rep = {
        'frames': a.frames, 'distinct_hashes': distinct,
        'union_bbox': list(box), 'cell_capture_px': [cropped[0].width, cropped[0].height],
        'coverages_px': [b[4] for b in boxes],
        'master_png': {'bytes': os.path.getsize(os.path.join(a.out, 'tang_master.png')),
                        'px': master.size},
        'sheet6': {'r': s6['r'], 'l': s6['l'], 'cell': small[0].size},
        'sheet12': {'r': s12['r'], 'l': s12['l']},
        'production': {'files': len(prod), 'png_bytes': tot_png,
                        'decoded_bytes_model': int(prod_dec)},
        'tang6_vs_prod': {
            'studio_r_bytes': s6['r'][0],
            'current_r_bytes': prod.get('yellow_tang_r.png', (0,))[0]},
    }
    with open(os.path.join(a.out, 'REPORT.json'), 'w') as fh:
        json.dump(rep, fh, indent=1, default=str)
    print(json.dumps(rep, indent=1, default=str))


if __name__ == '__main__':
    main()
