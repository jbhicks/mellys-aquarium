"""Re-bake a loft fish's skin by pose-corrected re-projection (moorish face round,
2026-11-15).

WHY. On a photo-loft species the shipped texture is the planar side projection
of prep_fish_skin's leveled photo; where the sculpt's snout deviates from the
mask's snout (the moorish mouth prongs/wall), the face bands land off the model's
own mouth - the shipped moorish's white-lip/mouth-line texels sit ~0.09 Lb aft
of the snout. Chasing the baked PNG cannot fix that (measured: patch-match NCC
0.365, the texture is not a plain rescaled copy of the photo). This script
re-projects at the pipeline's own two affine stages:

  1. prep_fish_skin.py leveling pose (sidecar <skin>.png.json["pose"]): the exact
     crop->rotate->recrop->resize chain skin frac <-> original-photo px.
  2. the exporter's planar UV affine, FIT FROM THE CARRIER GLB (u=a*z+b,
     v=c*y+d - not hardcoded; residual reported).

The sculpt's snout axis is the explicit input: paired dorsal/ventral mid-sagittal
rim points of the carrier (f 0.005..--fmax-fit, the snout window) are matched
against the photo mask's own column tops/bottoms, and a complex similarity
photo-px = q*(z + i y) + t is least-squared over them (weights biased forward so
the mouth region fits tightest). Re-baked texels are sampled from the fresh
leveled skin PNG through the composition of the two affinities (exactly affine,
pinned on three basis points). The head island is feather-blended over f in
[--feather0, --feather1]. Output PNG is embedded with glb_replace_image.py (the
proven swap that refuses to touch anything else).

usage: python rebake_fish_skin.py <carrier.glb> <skin.png> <out.png>
                                 [--glb-out CAND.glb] [--fmax-fit 0.12]
                                 [--feather0 0.215] [--feather1 0.26]
"""
import argparse
import io
import json
import os
import struct
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
PHOTO_DIR = os.path.join(HERE, '..', 'fish-photo', 'src')
SWAP = os.path.join(HERE, 'glb_replace_image.py')
LB = 0.810  # body length as a fraction of bounding L (same law as the gate)


def glb_arrays(path):
    raw = open(path, 'rb').read()
    clen = struct.unpack('<I', raw[12:16])[0]
    j = json.loads(raw[20:20 + clen])
    bin0 = 28 + clen
    pr = j['meshes'][0]['primitives'][0]

    def acc(nm, dt, nch):
        a = j['accessors'][pr['attributes'][nm]]
        bv = j['bufferViews'][a['bufferView']]
        off = bin0 + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(raw[off:off + a['count'] * nch * np.dtype(dt).itemsize],
                             dtype=dt).reshape(a['count'], nch).astype(float)
    img_bv = j['bufferViews'][j['images'][0]['bufferView']]
    png = raw[bin0 + img_bv.get('byteOffset', 0):
              bin0 + img_bv.get('byteOffset', 0) + img_bv['byteLength']]
    return acc('POSITION', np.float32, 3), acc('TEXCOORD_0', np.float32, 2), png


def photo_segment(path):
    """Largest chroma-keyed body component of the src photo (same law as prep)."""
    im = np.asarray(Image.open(path).convert('RGB')).astype(int)
    border = np.median(np.concatenate([im[0, ::7], im[-1, ::7],
                                       im[::7, 0], im[::7, -1]]), axis=0)
    body = np.sqrt(((im - border) ** 2).sum(-1)) > 60
    lab, n = ndimage.label(body)
    body = lab == (int(np.argmax(ndimage.sum(body, lab, range(1, n + 1)))) + 1)
    ys, xs = np.where(body)
    return body, int(xs.min()), int(xs.max())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('glb')
    ap.add_argument('skin')
    ap.add_argument('out')
    ap.add_argument('--glb-out', default=None)
    ap.add_argument('--fmax-fit', type=float, default=0.12)
    ap.add_argument('--feather0', type=float, default=0.215)
    ap.add_argument('--feather1', type=float, default=0.26)
    args = ap.parse_args()

    meta = json.load(open(args.skin + '.json'))
    pose = meta['pose']
    if 'env_off' not in pose:
        raise SystemExit('sidecar lacks pose.env_off - re-run the updated prep_fish_skin.py')

    pos, uv, png_old = glb_arrays(args.glb)
    tex = np.asarray(Image.open(io.BytesIO(png_old)).convert('RGB'))
    SH, SW = tex.shape[:2]
    z, y = pos[:, 2], pos[:, 1]
    L = np.ptp(z)
    tip = z.max()
    f = (tip - z) / L

    # 1. exporter's planar UV affine, fitted from the carrier
    Az, A0 = np.polyfit(z, uv[:, 0], 1)
    By, B0 = np.polyfit(y, uv[:, 1], 1)
    ru = np.abs(Az * z + A0 - uv[:, 0]).max()
    rv = np.abs(By * y + B0 - uv[:, 1]).max()
    print('carrier UV affine: u=%.5f*z+%.5f  v=%.5f*y+%.5f  max resid u %.5f v %.5f'
          % (Az, A0, By, B0, ru, rv))

    # 2. leveling pose chain (verified end-to-end on this fish: leveled nose tip
    # lands 2.5 px from the photo nose, shipped face blob 3.4 px)
    ang = np.radians(pose['angle_deg'])
    x0, y0 = pose['crop'][0], pose['crop'][1]
    xx0, yy0 = pose['rot_box'][0], pose['rot_box'][1]
    cx, cy = pose['center']
    ox, oy = pose['env_off']
    ch, cw = np.load(args.skin.replace('.png', '.loft.npz'))['mask'].shape
    c, s = np.cos(ang), np.sin(ang)

    def frac2photo(fx, fr):
        px, py = fx * cw + xx0 - cx, fr * ch + yy0 - cy
        return (x0 + c * px - s * py + cx - ox, y0 + s * px + c * py + cy - oy)

    def photo2frac(X, Y):
        qx, qy = X - (x0 + cx - ox), Y - (y0 + cy - oy)
        px, py = c * qx + s * qy, -s * qx + c * qy
        return ((px - xx0 + cx) / cw, (py - yy0 + cy) / ch)

    # 3. sculpt snout axis vs photo mask rims -> weighted similarity (fit #2)
    body, X0, X1 = photo_segment(os.path.join(PHOTO_DIR, meta['src']))
    Lp = X1 - X0
    xmed = np.median(pos[:, 0])
    slab = np.abs(pos[:, 0] - xmed) < 0.02 * L
    A, B, W = [], [], []
    for fq in np.arange(0.005, args.fmax_fit + 1e-9, 0.005):
        m = slab & (f > fq - 0.004) & (f < fq + 0.004)
        if m.sum() < 6:
            continue
        yq = y[m]
        zq = tip - fq * L
        xc = int(round(X1 - fq * Lp))
        colr = np.where(body[:, xc])[0]
        if len(colr) < 4:
            continue
        A += [zq + 1j * yq.min(), zq + 1j * yq.max()]
        B += [xc + 1j * colr.min(), xc + 1j * colr.max()]
        W += [1.0 + 3.0 * max(0.0, (0.06 - fq)) / 0.06] * 2
    A, B, W = (np.array(v) for v in (A, B, W))
    sol, *_ = np.linalg.lstsq(np.column_stack([W * A, W]), W * B, rcond=None)
    q, t = sol
    resid = np.abs(q * A + t - B)
    fwd = A.real >= tip - 0.06 * L
    print('snout similarity: |q|=%.1f px/L (whole-fish %.1f, ratio %.3f)  rot %+.2f deg'
          % (abs(q), Lp / L, abs(q) / (Lp / L), np.degrees(np.angle(q))))
    print('fit residuals px: mean %.1f  max %.1f  | mouth window (f<=0.06) mean %.1f'
          % (resid.mean(), resid.max(), resid[fwd].mean()))

    # 4. texture row <-> v convention: the fitted snout similarity S(mesh->photo)
    # and the verified pose chain (texel->photo) are independent; they must agree
    # where the current bake reads the same frame. Calibrate on the mid-sagittal
    # snout slab - the only head verts without UV-clamped fin membranes. Refuse
    # if the two conventions are not clearly separable.
    hv = slab & (f <= 0.15)
    uH, vH = Az * z[hv] + A0, By * y[hv] + B0
    Sx = (q * (z[hv] + 1j * y[hv]) + t)
    errs = {}
    for nm, fr in (('row = SH*v', vH), ('row = SH*(1-v)', 1.0 - vH)):
        P = frac2photo(uH, fr)
        errs[nm] = float(np.median(np.hypot(Sx.real - P[0], Sx.imag - P[1])))
        print('convention %-13s median |snout-fit - chain(texel)| = %.1f px' % (nm, errs[nm]))
    flip = errs['row = SH*(1-v)'] < errs['row = SH*v']
    if max(errs.values()) < 3 * min(errs.values()):
        raise SystemExit('row conventions not separable - aborting rather than guessing')
    print('=> texture %s' % ('row = SH*(1-v)' if flip else 'row = SH*v'))

    # 5. texture px -> skin px: composition of the two affinities is exactly
    # affine, so three basis texels pin it (no fitting, no residuals).
    def tex2skinfrac(col, row):
        vv = (1.0 - row / SH) if flip else row / SH
        zz = (col / SW - A0) / Az
        yy = (vv - B0) / By
        P = q * (zz + 1j * yy) + t
        return photo2frac(P.real, P.imag)

    basis = np.array([[0.0, 0.0], [SW, 0.0], [0.0, SH]])
    fr_out = np.array([tex2skinfrac(a, b) for a, b in basis])
    Xb = np.column_stack([basis, np.ones(3)])
    cf = np.linalg.solve(Xb, fr_out[:, 0])
    cr = np.linalg.solve(Xb, fr_out[:, 1])
    skin_im = Image.open(args.skin).convert('RGB')
    KSW, KSH = skin_im.size
    Mf = np.array([[cf[0] * KSW, cf[1] * KSW, cf[2] * KSW],
                   [cr[0] * KSH, cr[1] * KSH, cr[2] * KSH],
                   [0.0, 0.0, 1.0]])
    sc = np.sqrt(abs(np.linalg.det(Mf[:2, :2])))
    print('composition texel->skin scale %.3f (pose nudge; must be near 1)' % sc)
    if not 0.5 < sc < 2.0:
        raise SystemExit('composition unstable - not a pose-scale map')
    # Image.transform samples input at coeffs*(out_x, out_y, 1): coeffs is the
    # FORWARD texel->skin map (PIL inverts internally), NOT its inverse. It
    # RETURNS the new image - rep.transform() would leave the black canvas.
    rep = skin_im.transform((SW, SH), Image.AFFINE, tuple(Mf[:2].ravel()),
                            resample=Image.BICUBIC)

    # 6. feather-composite the re-projected head island onto the carrier texture
    us = (np.arange(SW) + 0.5) / SW
    fs = (tip - (us - A0) / Az) / L  # f per texture column
    alpha = np.clip((args.feather1 - fs) / (args.feather1 - args.feather0), 0.0, 1.0)
    new = tex * (1.0 - alpha)[None, :, None] + np.asarray(rep) * alpha[None, :, None]
    new = np.uint8(np.clip(new, 0, 255))
    Image.fromarray(new).save(args.out)
    print('wrote', args.out)

    # 7. in-texture landmark check: model mouth contact vs where the dark mouth
    # line actually lands (f centroid of dark texels; 0.01 Lb = 0.0081 in f)
    best = (0, None)
    for fq in np.arange(0.016, 0.034, 0.0015):
        mm = slab & (f > fq - 0.0015) & (f < fq + 0.0015)
        ys2 = np.sort(y[mm])
        if len(ys2) < 6:
            continue
        d = np.diff(ys2)
        k = int(np.argmax(d))
        if d[k] > best[0]:
            best = (d[k], fq)
    f_mouth = best[1]
    win = (fs > f_mouth - 0.05) & (fs < f_mouth + 0.05)
    for nm, arr in (('shipped', tex), ('rebaked', new)):
        lum = arr.mean(-1)
        dark = lum < 130
        wcols = np.arange(SW)[win]
        cnt = dark[:, win].sum()
        wsum = (fs[win][None, :] * dark[:, win]).sum()
        fc = wsum / cnt if cnt else np.nan
        print('mouth contact f=%.4f L; %s dark texels in +-0.05: %d, f-centroid %.4f '
              '(offset %+.4f Lb)'
              % (f_mouth, nm, cnt, fc, (fc - f_mouth) / LB if cnt else np.nan))

    if args.glb_out:
        r = subprocess.run([sys.executable, SWAP, args.glb, '--png', args.out,
                            '--out', args.glb_out], capture_output=True, text=True)
        print(r.stdout.strip())
        if r.returncode:
            raise SystemExit('swap failed: ' + r.stderr)
        print('wrote', args.glb_out)


if __name__ == '__main__':
    main()
