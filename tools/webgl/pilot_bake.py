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
def _source_range(a, tw, th):
    """Darkest and brightest OPAQUE source colour under each output pixel's footprint.

    WHY THIS EXISTS. Lanczos has NEGATIVE LOBES: it may return a value outside the range of the samples it was
    given, that is how it sharpens. At the bottom of an 8-bit range that freedom has only one direction to go -
    where dark pigment meets a bright band the output undershoots below the darkest source texel and lands on
    exactly zero, and ACES upstream has already spent the black point, so nothing can recover it. Premultiplying
    (below) removes the TRANSMISSION fringe where colour meets transparency, which is what this path was written
    for; it says nothing about ringing INSIDE the body. That rang-out black is measured, not theorised: the
    shipped sheets of convict_tang and achilles_tang print 2.96% and 1.83% of their body pixels at absolute zero
    where their own photographs still hold detail (pilot/clip_rim_probe.py), and re-sampling the same master
    frames with a non-negative kernel removes 92-98% of it (pilot/downscale_clip_ab.py).

    Clamping back inside the range the footprint really contained keeps every tone the negative held and rejects
    only tones the filter invented: 88-95% of the ink goes, at 4% sharpness, where an area filter would cost 10%.
    Transparent texels are excluded because they are black-premultiplied - counting them would authorise exactly
    the zero this is here to forbid. Pure numpy on purpose: a box min/max done as (2r+1)^2 gathers the SIZE OF
    THE OUTPUT costs nothing, and this file must not grow a scipy dependency for it.

    Kept byte-identical to tools/fish-render/make_sheets.py's copy of this function, same as downscale below.
    """
    h, w = a.shape[:2]
    straight = np.where(a[..., 3:4] > 1e-4, a[..., :3] / np.maximum(a[..., 3:4], 1e-4), 0.0)
    opaque = a[..., 3] > 0.5
    lo_src = np.where(opaque[..., None], straight, np.inf)
    hi_src = np.where(opaque[..., None], straight, -np.inf)
    # PIL maps the centre of output pixel j to source (j + 0.5) * S / T - 0.5. The footprint is one output pixel
    # of source, i.e. radius factor/2 - the same +/-5 the clamp was priced at, so the shipped code is the
    # geometry that was measured and not a new one.
    r = max(1, int(round(w / float(tw) / 2.0)))
    ys = np.clip(np.rint((np.arange(th) + 0.5) * (h / float(th)) - 0.5).astype(int), 0, h - 1)
    xs = np.clip(np.rint((np.arange(tw) + 0.5) * (w / float(tw)) - 0.5).astype(int), 0, w - 1)
    lo = np.full((th, tw, 3), np.inf)
    hi = np.full((th, tw, 3), -np.inf)
    for dy in range(-r, r + 1):
        yy = np.clip(ys + dy, 0, h - 1)
        for dx in range(-r, r + 1):
            xx = np.clip(xs + dx, 0, w - 1)
            np.minimum(lo, lo_src[np.ix_(yy, xx)], out=lo)
            np.maximum(hi, hi_src[np.ix_(yy, xx)], out=hi)
    bare = ~np.isfinite(lo)                 # wholly transparent footprint: no colour ever existed to protect
    return np.where(bare, 0.0, lo), np.where(bare, 1.0, hi)


def downscale(fr, tw):
    """Resize one RGBA frame to width tw in premultiplied space (no dark fringes, no invented tones)."""
    if tw >= fr.width:
        return fr
    th = max(1, round(fr.height * tw / fr.width))
    a = np.asarray(fr).astype(np.float32) / 255.0
    pm = np.dstack([a[..., :3] * a[..., 3:4], a[..., 3:4]])
    chans = [Image.fromarray(pm[..., c]).resize((tw, th), Image.LANCZOS) for c in range(4)]
    out = np.dstack([np.asarray(c) for c in chans]).clip(0, 1)
    al = out[..., 3:4]
    rgb = np.where(al > 1e-4, out[..., :3] / np.maximum(al, 1e-4), 0).clip(0, 1)
    lo, hi = _source_range(a, tw, th)
    rgb = np.clip(rgb, lo, hi)
    return Image.fromarray((np.dstack([rgb, al]) * 255 + 0.5).astype('uint8'), 'RGBA')


def close_pinholes(im, cap_px, body_r=100):
    """Fill ENCLOSED BACKGROUND components of one film negative that are sub-threshold
    pinholes (area <= cap_px), never anatomy, never flesh tears.

    WHY THIS EXISTS (measured 2026-11-13/14). After the film-only DoubleSide fix the
    raccoon re-film still bakes 156 sheet-scale dust holes (302 in the shipped sheet).
    In the NEGATIVES the class is static, 1-5 px (p90 5, tail 361) enclosed background
    inside opaque fin tissue - membrane-wall micro-pinholes of the loft geometry that no
    culling fix removes and that the downscale scatters into sheet dust. The raccoon /
    anthias / moorish / parrot / ornate / tang SOURCE PHOTOS show ZERO enclosed water
    islands, so at these sizes the holes are damage, not fenestrae. The sheet probe
    (pilot/sheet_holes_probe.py) keeps its full strictness on the FINAL sheet - this
    repairs the negative, it does not reclassify the measurement.
    Guards (calibrated on spotfin sail / anthias fork refs, which measure 592/783 px):
      DEEP-BODY: local tissue thickness at the hole (distance transform in the
        hole-filled mask) > body_r px is a tear in flesh - left open so the gate's
        body-interior HARD FAIL still fires (2026-11-14 law, replaces a dead one;
        see sheet_holes_probe.py docstring and tear_control.py).
      BIG: area > cap_px (anatomical fenestra scale) - left open, logged.
    Returns (new Image, list of {area, xy, cls}) where cls in FILLED / SKIPPED-BIG /
    SKIPPED-BODY. scale note: erode/ring are in NEGATIVE px, the probe's 3x/2px sheet law
    x ~11 linear.
    """
    from scipy import ndimage  # lazy: only the opt-in closure path needs it
    a = np.asarray(im).copy()
    al = a[..., 3]
    A = al > 8
    if A.sum() < 1000:
        return im, []
    lab, k = ndimage.label(~A)
    border = set(np.unique(np.concatenate([lab[0, :], lab[-1, :], lab[:, 0], lab[:, -1]])))
    log = []
    for i in range(1, k + 1):
        if i in border:
            continue
        comp = lab == i
        n = int(comp.sum())
        ys, xs = np.where(comp)
        xy = [int(xs.mean()), int(ys.mean())]
        # body-interior law (see close_sheet_holes), in NEGATIVE px (~8.7x sheet)
        if ndimage.distance_transform_edt(A | comp)[ys, xs].max() > body_r:
            log.append({'area': n, 'xy': xy, 'cls': 'SKIPPED-BODY'})
            continue
        if n > cap_px:
            log.append({'area': n, 'xy': xy, 'cls': 'SKIPPED-BIG'})
            continue
        # repair colour: mean premultiplied tissue just outside the hole, alpha 255.
        src = ndimage.binary_dilation(comp, iterations=6) & ~comp & (al > 250)
        if not src.any():
            src = ndimage.binary_dilation(comp, iterations=12) & ~comp & (al > 8)
        if not src.any():
            log.append({'area': n, 'xy': xy, 'cls': 'SKIPPED-NO-TISSUE'})
            continue
        w = a[src, 3:4].astype(np.float64)
        # straight colour = premultiplied mean / mean alpha
        straight = (a[src, :3] * w).sum(0) / max(w.sum(), 1.0)
        a[comp, :3] = np.clip(straight + 0.5, 0, 255).astype('uint8')
        a[comp, 3] = 255
        log.append({'area': n, 'xy': xy, 'cls': 'FILLED'})
    return Image.fromarray(a, 'RGBA'), log


# close_sheet_holes lives in pilot/sheet_repair.py (one law, shared with
# pilot/turn_bake.py); imported at its use site in main().

def shade_ink(im, k, ink=0.0):
    """SKIN-01 authored shading depth (2026-11-19): the photo law is overhead
    light + forward-facing key, so the DARK mass of the head window sits in the
    front-lower quadrant (throat/jaw shadow, pectoral axil - measured on the
    gate-registered photos of the waiver species). A whole-row gradient failed:
    it drops the body median as fast as the window pixels (relative threshold ->
    coverage fell on chromis). So shade the wedge: luma x (1 - k * b * g),
    b = depth below content top (1 at belly), g = front ramp (0 aft of 45% of
    body length, 1 forward of 70%; nose-right coords - the channel art faces
    right, the gate folds to nose-left). Final sRGB channel pixels like
    --saturation-boost; alpha untouched (byte-exact mirror law holds);
    negatives and master stay RAW. Recorded in REPORT.json (dorsal_shade)."""
    if k <= 0.0:
        return im
    arr = np.asarray(im, np.float32)
    a = arr[..., 3] > 8
    ys, xs = np.where(a)
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())
    b = np.clip((np.arange(arr.shape[0]) - y0) / max(1, y1 - y0), 0.0, 1.0)
    xn = np.clip((np.arange(arr.shape[1]) - x0) / max(1, x1 - x0), 0.0, 1.0)
    g = np.clip((xn - 0.45) / 0.25, 0.0, 1.0)
    mult = 1.0 - k * b[:, None] * g[None, :]
    arr[..., :3] = np.clip(arr[..., :3] * mult[..., None], 0.0, 255.0)
    if ink > 0.0:
        # ink pass: deepen what is ALREADY dark (vs the frame's own body
        # median) rather than lowering everything - pulls the gate's dark-median
        # (con) down without the flat belly mud of a deeper whole-zone lift.
        lsum = arr[..., :3].sum(2)
        med = np.median(lsum[arr[..., 3] > 8])
        deep = np.clip(1.0 - lsum / max(1e-6, med), 0.0, 1.0)
        arr[..., :3] = np.clip(arr[..., :3] * (1.0 - ink * deep[..., None]), 0.0, 255.0)
    return Image.fromarray(arr.astype('uint8'), 'RGBA')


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
    ap.add_argument('--close-pinholes', type=int, default=0, metavar='CAP_PX',
                    help='fill enclosed background components <= CAP_PX in the negatives '
                         '(film-stage pinhole repair, see close_pinholes; 0=off, default)')
    ap.add_argument('--close-sheet-holes', action='store_true',
                    help='sheet-stage repair of the dust class after downscale '
                         '(see close_sheet_holes); off by default')
    ap.add_argument('--saturation-boost', type=float, default=1.0,
                    help='vibrance on the CHANNEL sheets (1.0=off): rgb -> '
                         'luma + (rgb-luma)*k, clamped - the same mix() the live '
                         'FISH_SAT grade uses, applied to final pixels because '
                         'the film material carries its level on the emissive '
                         'layer, which the shader grade does not touch. '
                         'Recorded in REPORT.json (saturation_boost); master '
                         'strip and negatives stay RAW.')
    ap.add_argument('--dorsal-shade', type=float, default=0.0,
                    help='authored shading depth on the CHANNEL sheets '
                         '(0=off): overhead-light dorsal gradient, see '
                         'shade_ink. Recorded in REPORT.json (dorsal_shade).')
    ap.add_argument('--dark-ink', type=float, default=0.0,
                    help='ink depth for shade_ink (0=off): deepen already-dark pixels; recorded in REPORT.json (dark_ink).')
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
    closure = None
    if a.close_pinholes > 0:
        # Film-stage pinhole repair (see close_pinholes). Only fills background
        # components NOT reachable from the border, so the union silhouette and
        # the crop box are unaffected; every action is logged into the REPORT.
        closure = {'cap_px': a.close_pinholes, 'filled': 0, 'skipped_big': 0,
                   'skipped_body': 0, 'skipped_no_tissue': 0, 'per_frame': []}
        for i, im in enumerate(fr_list):
            im2, log = close_pinholes(im, a.close_pinholes)
            fr_list[i] = im2
            for e in log:
                key = e['cls'].lower().replace('-', '_')
                closure[key] = closure.get(key, 0) + 1
            closure['per_frame'].append(log)
        print('closure cap=%dpx: filled %d | kept-big %d | kept-body-tear %d' % (
            a.close_pinholes, closure['filled'], closure['skipped_big'], closure['skipped_body']),
            file=sys.stderr)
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
    if a.saturation_boost != 1.0:
        W601 = np.array([0.299, 0.587, 0.114])
        for i, fr in enumerate(small):
            arr = np.asarray(fr, np.float32) / 255.0
            l = arr[..., :3] @ W601
            arr[..., :3] = np.clip(l[..., None] + (arr[..., :3] - l[..., None])
                                   * a.saturation_boost, 0.0, 1.0)
            small[i] = Image.fromarray((arr * 255 + 0.5).astype('uint8'), 'RGBA')
    if a.dorsal_shade > 0.0:
        for i, fr in enumerate(small):
            small[i] = shade_ink(fr, a.dorsal_shade, a.dark_ink)
    sheet_closure = None
    if a.close_sheet_holes:
        sys.path.insert(0, os.path.abspath(os.path.join(
            os.path.dirname(os.path.abspath(__file__)), 'pilot')))
        from sheet_repair import close_sheet_holes
        sheet_closure = {'max_px': 64, 'filled': 0, 'kept_big': 0, 'kept_body': 0,
                         'kept_no_tissue': 0, 'per_cell': []}
        for i, fr in enumerate(small):
            fr2, log = close_sheet_holes(fr)
            small[i] = fr2
            for e in log:
                key = e['cls'].lower().replace('-', '_')
                sheet_closure[key] = sheet_closure.get(key, 0) + 1
            sheet_closure['per_cell'].append(log)
        print('sheet closure: filled %d | kept-big %d | kept-body %d' % (
            sheet_closure['filled'], sheet_closure['kept_big'], sheet_closure['kept_body']),
            file=sys.stderr)
    def write_r_l(frames_list, tag):
        outs = {}
        img_r = strip(frames_list)
        # FISH-MOVE-05 law: mirror EACH cell in place so frame order 0..N-1 is
        # preserved on _l.png (whole-strip FLIP_LEFT_RIGHT reverses frame order
        # to N-1..0 and plays the swim wave tail->head when swimming left).
        img_l = strip([fr.transpose(Image.FLIP_LEFT_RIGHT) for fr in frames_list])
        for sfx, img in (('r', img_r), ('l', img_l)):
            p = os.path.join(a.out, tag + '_' + sfx + '.png')
            img.save(p, optimize=True)
            outs[sfx] = (os.path.getsize(p), img.size)
        return outs
    s12 = write_r_l(small, tag12)
    s6 = write_r_l(small[::2], tag6)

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
        'saturation_boost': a.saturation_boost,
        'dorsal_shade': a.dorsal_shade,
        'dark_ink': a.dark_ink,
        'hole_closure': closure, 'sheet_closure': sheet_closure,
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
