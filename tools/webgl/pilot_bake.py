#!/usr/bin/env python3
"""Phase-10 studio film -> the channel's sheet format (baked-art library plan).

Takes the transparent-background captures produced by the studio's film mode
(render-to-RT, alpha, no composer, linear color) and builds exactly the files
the shipping channel loads from pkg:/images/fish/, for any filmed species.

usage: python pilot_bake.py --shots <dir> --prefix B-pilot-<tag>-f --species <file>
                           [--frames 12] [--target-w 110] [--out pilot]

<file> is the channel art stem (yellow_tang, convict_tang, humuhumu, ...).
Outputs (in --out):
  <file>_studio12_r/_l.png    the 12-frame library sheet (fishFrames()==12 build)
  <file>_studio6_r/_l.png     even frames only - drop-in for the 6-frame contract
  <file>_master.png           the full-res film strip
  <file>_contact.png          contact sheet for human eyes
  REPORT.json                 measured bytes + RAM budget (appended per species)
yellow_tang keeps the legacy pilot names (tang_studio12/yellow_tang_studio/
tang_master/tang_contact) so the proven zip builder is undisturbed.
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
    ap.add_argument('--prefix', required=True, help='shot prefix, e.g. B-pilot-humu-f')
    ap.add_argument('--species', required=True, help='channel art stem: yellow_tang, humuhumu...')
    ap.add_argument('--frames', type=int, default=12)
    ap.add_argument('--target-w', type=int, required=True, help='make_sheets TARGET_W cell width')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    legacy = a.species == 'yellow_tang'
    tag12 = 'tang_studio12' if legacy else f'{a.species}_studio12'
    tag6 = 'yellow_tang_studio' if legacy else f'{a.species}_studio6'
    master_name = 'tang_master.png' if legacy else f'{a.species}_master.png'
    contact_name = 'tang_contact.png' if legacy else f'{a.species}_contact.png'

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
    if distinct < a.frames:
        print(f'WARNING: only {distinct}/{a.frames} distinct frames', file=sys.stderr)
    FW, FH = fr_list[0].size
    pad = 10
    box = (max(0, union[0] - pad), max(0, union[1] - pad),
           min(FW, union[2] + pad + 1), min(FH, union[3] + pad + 1))
    cropped = [im.crop(box) for im in fr_list]

    # 2. master film strip (capture res)
    master = strip(cropped)
    master.save(os.path.join(a.out, master_name), optimize=True)

    # 3. channel-format sheets (downscale to the product's cell width)
    small = [downscale(fr, a.target_w) for fr in cropped]
    def write_r_l(img12, tag):
        outs = {}
        flipped = img12.transpose(Image.FLIP_LEFT_RIGHT)
        for sfx, img in (('r', img12), ('l', flipped)):
            p = os.path.join(a.out, tag + '_' + sfx + '.png')
            img.save(p, optimize=True)
            outs[sfx] = (os.path.getsize(p), img.size)
        return outs
    s12 = write_r_l(strip(small), tag12)
    s6 = write_r_l(strip(small[::2]), tag6)

    # 4. contact sheet for human review (per-CELL size — master.size is the
    # whole strip; using it for cells stretches every frame)
    cellw, cellh = master.size[0] // len(cropped), master.size[1]
    tw = 380
    th = int(cellh * tw / cellw)
    per = 4
    rows = (len(cropped) + per - 1) // per
    grid = Image.new('RGBA', ((tw + 8) * per, (th + 8) * rows), (40, 46, 56, 255))
    ca = np.zeros((th, tw, 4), np.uint8)
    ca[((np.arange(th)[:, None] // 12) + (np.arange(tw)[None, :] // 12)) % 2] = (200, 200, 200, 255)
    chk = Image.fromarray(ca)
    for i, fr in enumerate(cropped):
        cell = fr.resize((tw, th), Image.LANCZOS)
        bg = chk.copy(); bg.alpha_composite(cell)
        grid.paste(bg, (8 + (i % per) * (tw + 8), 8 + (i // per) * (th + 8)))
    grid.save(os.path.join(a.out, contact_name))

    # 5. budget: production art vs the library shape
    prod_dir = os.path.join(ROOT, 'images', 'fish')
    def sheet_stats(path):
        im = Image.open(path)
        return os.path.getsize(path), im.width, im.height, im.width * im.height * 4
    prod = {}
    for name in sorted(os.listdir(prod_dir)):
        if name.endswith('_r.png') and not name.startswith('turn_'):
            prod[name] = sheet_stats(os.path.join(prod_dir, name))
    tot_png = sum(v[0] for v in prod.values())
    BUCKETS = [1.22, 0.76, 0.54]
    def decoded(png_w, png_h):
        raw = png_w * png_h * 4 * 2
        buckets = sum(s * s for s in BUCKETS) * 2 * raw / 2
        return raw + buckets
    prod_dec = sum(decoded(v[1], v[2]) for v in prod.values())
    rep = {
        'species': a.species, 'frames': a.frames, 'distinct_hashes': distinct,
        'union_bbox': list(box), 'cell_capture_px': [cropped[0].width, cropped[0].height],
        'coverages_px': [b[4] for b in boxes],
        'master_png': {'bytes': os.path.getsize(os.path.join(a.out, master_name)),
                       'px': master.size},
        'sheet6': {'r': s6['r'], 'l': s6['l'], 'cell': small[0].size},
        'sheet12': {'r': s12['r'], 'l': s12['l']},
        'production': {'files': len(prod), 'png_bytes': tot_png,
                       'decoded_bytes_model': int(prod_dec)},
        'studio_vs_prod': {
            'studio12_r_bytes': s12['r'][0],
            'current_r_bytes': prod.get(f'{a.species}_r.png', (0,))[0]},
    }
    # one REPORT per species run (append-safe across the fleet)
    rp = os.path.join(a.out, 'REPORT.json')
    docs = []
    if os.path.exists(rp):
        try:
            docs = json.load(open(rp))
        except Exception:
            docs = []
    if isinstance(docs, dict):
        docs = [docs]
    docs = [d for d in docs if d.get('species') != a.species] + [rep]
    with open(rp, 'w') as fh:
        json.dump(docs, fh, indent=1, default=str)
    print(json.dumps(rep, indent=1, default=str))


if __name__ == '__main__':
    main()
