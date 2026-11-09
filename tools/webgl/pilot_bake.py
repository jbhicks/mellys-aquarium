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
LINEAR2SRGB = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)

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
        a.arr = arr = np.asarray(im).astype(np.float32)
        # the RT read is linear light (no OutputPass applied); sRGB-encode rgb
        lin = arr[..., :3] / 255.0
        srgb = (LINEAR2SRGB(lin) * 255).round().clip(0, 255).astype('uint8')
        im = Image.fromarray(np.dstack([srgb, arr[..., 3].astype('uint8')]), 'RGBA')
        fr_list.append(im)
        hashes.append(hashlib.md5(im.tobytes()).hexdigest()[:8])
        al = np.asarray(im)[..., 3]
        ys, xs = np.where(al > 8)
        bb = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
        boxes.append(bb + [len(xs)])
        union = [min(union[0], bb[0]), min(union[1], bb[1]), max(union[2], bb[2]), max(union[3], bb[3])]
    distinct = len(set(hashes))
    pad = 10
    box = (max(0, union[0] - pad), max(0, union[1] - pad),
           min(1600, union[2] + pad + 1), min(900, union[3] + pad + 1))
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

    # 4. contact sheet for human review
    cw, ch = master.size
    scale = 0.45
    tw, th = int(cw * scale), int(ch * scale)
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
