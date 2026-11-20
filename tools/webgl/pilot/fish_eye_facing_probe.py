"""fish_eye_facing_probe.py - anatomical facing proof in FILE space (stage-1 class).

The facing law of this fleet: COLOR_0 s must run s=0 at the NOSE (main.js authors
and the wave amplitude pow(s-0.16) travels toward s=0). When s is authored
backwards the fish swims tail-first and every sheet filmed from it inherits the
mirror. The image-space discriminator (sheet_facing_probe rise+contact) fails on
sail/fork body plans and the ladder A/B can only void flags, not prove facing -
measured 2026-11-12, and the human eye then saw 'tail in front' on the puffer.
This file measures the anatomy itself:

  1. locate the EYE in the species skin PNG (dark compact blob, opaque region,
     inside the alpha mask, eye-sized: <8% of body area, near-circular);
  2. its UV (u) vs the sidecar's declared nose side of the source photo;
  3. the COLOR_0 s of vertices whose TEXCOORD_0 lands near that u - decoded with
     the axis probe's proven normalised-accessor reader (COLOR_0 is normalised
     u8; naive float reads return zeros, the bug that made topology's red-range
     note vacuous for every species).

Verdict rules (calibrated on the controls):
  s@eye <= 0.25  -> s is authored nose-side: OK
  s@eye >= 0.75  -> s is INVERTED: fish travels tail-first (RE-BAKE the s)
  in between / no eye found -> NO VERDICT (never guess anatomy)

Usage: python fish_eye_facing_probe.py [id ...]   (default: whole studio fleet)
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
SKINS = os.path.join(ROOT, 'tools', 'fish-3d', 'build', 'skins')
sys.path.insert(0, HERE)
from fish_topology_probe import studio_glb_map, is_raw_sculpt  # single source of truth

CT = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2),
      5125: ('I', 4), 5126: ('f', 4)}
NORM_DIV = {5120: 127.0, 5121: 255.0, 5122: 32767.0, 5123: 65535.0}


def glb_attrs(path, names):
    """Decode named attributes of every primitive, handling strides and
    normalised component types (fish_axis_probe.glb_arrays law)."""
    with open(path, 'rb') as f:
        f.read(12)
        clen, _ = __import__('struct').unpack('<I4s', f.read(8))
        j = json.loads(f.read(clen))
        dlen, _ = __import__('struct').unpack('<I4s', f.read(8))
        binchunk = f.read(dlen)
    acc, views = j.get('accessors', []), j.get('bufferViews', [])
    out = {n: [] for n in names}
    for mesh in j.get('meshes', []):
        for pr in mesh.get('primitives', []):
            for n in names:
                ai = pr['attributes'].get(n)
                if ai is None:
                    continue
                a = acc[ai]
                v = views[a['bufferView']]
                comps = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
                code, cw = CT[a['componentType']]
                base = v.get('byteOffset', 0) + a.get('byteOffset', 0)
                stride = v.get('byteStride') or comps * cw
                count = (a['count'] - 1) * stride + comps * cw
                raw = np.frombuffer(binchunk, dtype=np.dtype(code), count=count // cw, offset=base)
                flat = raw.reshape(-1, stride // cw)[:, :comps].astype(np.float64)
                if a.get('normalized'):
                    flat /= NORM_DIV[a['componentType']]
                out[n].append(flat)
    return {n: (np.vstack(v) if v else None) for n, v in out.items()}


def find_eye(skin_png, nose="right"):
    """Return (u, v, area_frac, confidence) or None. The eye is a compact, very
    dark, near-circular blob inside the opaque body, sized 0.005-8% of it.
    skin_png may be a path or an open PIL Image (embedded-skin fallback).

    OCELLUS TRAP LAW (calibration 2026-11-13, minted by the spotfin re-bake):
    many species carry a dark, round, eye-SIZED false eye at the REAR (Chaetodon
    ocellatus is NAMED for it - measured on the corrected skin: ocellus blob at
    u=0.07 beat the real pupil at u=0.83 on the darkest-wins score 26.5 vs 16.9).
    The eye is on the head, so only blobs within the rear 0.35 of the body next
    to the DECLARED nose side are eligible. This is NOT circular with the s check
    it protects: if the declared nose were wrong, the independent mapping check
    (s at the declared nose edge) convicts regardless - measured on the puffer
    class of fault, where it fires at 0.82. Rejects outside the window are
    printed so a mislabelled sidecar cannot silently hide an eye."""
    im = skin_png if hasattr(skin_png, 'load') else Image.open(skin_png)
    im = im.convert('RGBA')
    a = np.asarray(im).astype(float)
    alpha = a[..., 3] > 128
    if alpha.sum() < 10000:
        return None
    L = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    med = np.median(L[alpha])
    thr = min(med * 0.25, 40)
    dark = alpha & (L <= thr)
    if dark.sum() < 50:
        return None
    er = ndimage.binary_erosion(dark, iterations=3)
    if er.sum() < 30:
        er = dark
    lab, k = ndimage.label(er)
    best, best_score = None, None
    rejected = []
    body_frac = 0.005 * 0  # placeholder to keep linter honest
    for i in range(1, k + 1):
        b = lab == i
        n = int(b.sum())
        frac = n / float(alpha.sum())
        if not (0.00005 <= frac <= 0.08):
            continue
        ys, xs = np.nonzero(b)
        bw, bh = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
        circ = n / float(bw * bh)
        fill_ratio = n / float(alpha.sum())
        if circ < 0.45 or max(bw, bh) > 0.12 * im.size[0]:
            continue  # banded stripes / long dark margins are not eyes
        u_ = xs.mean() / im.size[0]
        head = (u_ <= 0.35) if nose == "left" else (u_ >= 0.65)
        if not head:
            rejected.append((round(float(u_), 2), n, round(float(thr - L[b].mean() + 10 * circ), 1)))
            continue
        score = thr - L[b].mean() + 10 * circ  # darkest, roundest wins
        if best is None or score > best_score:
            best = (u_, ys.mean() / im.size[1], frac, circ, L[b].mean())
            best_score = score
    if rejected:
        print("    (ocellus-law rejects outside head window: %s)" % rejected)
    if best is None:
        return None
    u, v, frac, circ, lum = best
    return dict(u=u, v=v, frac=frac, circ=circ, lum=lum, medlum=med)


def run(stem, glb_path, sidecar):
    line = '%-18s' % stem
    if is_raw_sculpt(glb_path):
        print('%s SKIP (raw path: s is synthesised, argued by raw_nose_anatomy)' % line)
        return None
    skin, _ = skin_for(glb_path)
    nose = None
    if skin is None:
        skin, nose = embedded_skin(glb_path)   # nose measured, not declared
        if skin is None:
            print('%s SKIP (no skin file, no embedded texture)' % line)
            return None
        line += ' [emb]'
    if nose is None and sidecar is not None:
        meta = json.load(open(sidecar, encoding='utf-8'))
        nose = meta.get('nose', 'right')
    elif nose is None:
        nose = 'right'
    eye = find_eye(skin, nose)
    if eye is None:
        print('%s NO VERDICT (eye not found in skin)' % line)
        return None
    at = glb_attrs(glb_path, ('TEXCOORD_0', 'COLOR_0'))
    uv, col = at['TEXCOORD_0'], at['COLOR_0']
    if uv is None or col is None:
        print('%s SKIP (UV or COLOR_0 absent in GLB)' % line)
        return None
    s = col[:, 1]  # COLOR_0.G is the wave channel (fish_axis_probe law); red is 0 in every file
    # distance of every vertex's uv from the eye row; take the closest band
    du = np.abs(uv[:, 0] - eye['u'])
    band = du < 0.03
    if band.sum() < 50:
        band = du < 0.08
    s_eye = s[band].mean() if band.sum() else np.nan
    # which end of the skin is s small at, and does it match the declared nose?
    s_left, s_right = s[uv[:, 0] < 0.12].mean(), s[uv[:, 0] > 0.88].mean()
    s_nose_side = s_left if nose == 'left' else s_right
    v = ('OK' if s_eye <= 0.25 and s_nose_side <= 0.35 else
         'INVERTED' if s_eye >= 0.75 or s_nose_side >= 0.65 else 'AMBIGUOUS')
    print('%s eye u=%.2f (nose side %s) s@eye %.2f  s@skin-nose-edge %.2f s@tail-edge %.2f  -> %s' %
          (line, eye['u'], nose, s_eye, s_nose_side,
           s_right if nose == 'left' else s_left, v))
    return v


def skin_for(glb_path):
    base = os.path.basename(glb_path).replace('.glb', '')
    for cand in (base, base.replace('_webgl', '')):
        png = os.path.join(SKINS, cand + '_skin.png')
        if os.path.exists(png):
            return png, png + '.json'
    return None, None


def embedded_skin(glb_path):
    """Skin for GLBs with no sidecar PNG (the FISH-ART-04 generalisation,
    2026-11-20): read the EMBEDDED baseColor texture, background keyed off the
    corner colours so the eye law sees the body only. Nose side is not declared
    anywhere, so it is measured independently: corr(u, nose axis) - the same
    axis law (canonical skins run nose at high u along the fish's +Z)."""
    import io
    import struct as st
    raw = open(glb_path, 'rb').read()
    clen, _ = st.unpack('<I4s', raw[12:20])
    j = json.loads(raw[20:20 + clen])
    bin0 = 20 + clen + 8
    if not j.get('images'):
        return None, None
    im = next((x for x in j['images'] if x.get('bufferView') is not None), None)
    if im is None:
        return None, None
    bv = j['bufferViews'][im['bufferView']]
    data = raw[bin0 + bv.get('byteOffset', 0):
               bin0 + bv.get('byteOffset', 0) + bv['byteLength']]
    png = Image.open(io.BytesIO(data)).convert('RGB')
    a = np.asarray(png).astype(float)
    page = np.median(np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]), axis=0)
    mask = np.sqrt(((a - page) ** 2).sum(-1)) > 0.10 * 255
    if mask.sum() < 10000:
        return None, None
    out = np.dstack([a, mask * 255]).astype(np.uint8)
    at = glb_attrs(glb_path, ('TEXCOORD_0', 'POSITION'))
    if at['TEXCOORD_0'] is None:
        return None, None
    corr = np.corrcoef(at['TEXCOORD_0'][:, 0], at['POSITION'][:, 2])[0, 1]
    return Image.fromarray(out, 'RGBA'), ('right' if corr > 0 else 'left')


def main():
    ids = [a for a in sys.argv[1:] if not a.startswith('--')]
    studio = studio_glb_map()
    if not ids:
        ids = sorted(studio)
    verdicts = {}
    for stem in ids:
        if stem not in studio:
            print('%-18s SKIP (not in studio GLB map)' % stem)
            continue
        skin, sidecar = skin_for(studio[stem])
        if sidecar is None or not os.path.exists(sidecar):
            sidecar = None                      # run() tries the embedded skin
        verdicts[stem] = run(stem, studio[stem], sidecar)
    hard = sum(1 for x in verdicts.values() if x == 'INVERTED')
    print('\neye-facing gate:', 'OK' if hard == 0 else 'FAILED (%d inverted)' % hard)
    sys.exit(1 if hard else 0)


if __name__ == '__main__':
    main()
