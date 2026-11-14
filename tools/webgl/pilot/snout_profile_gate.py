"""snout_profile_gate.py - generalized head/snout fidelity gate for GLB species.

THE LAW (approved 2026-11-14, yellow_tang snout review):
  A. profile: the model's broadside silhouette column height at f in
     {6,10,15,22}% of body length behind the nose tip must sit within
     [0.7, 1.3] x the segmented source photo's column height at the SAME f.
     An f-point whose photo column is below 3% of length (open mouth notch,
     translucent fin sliver) is dropped as unreliable; at least 3 must score.
  B. convexity: the head's smoothed dorsal curve must not dip more (below its
     own running maximum, head-only f in [0.02,0.20]) than the photo's dorsal
     curve does, +0.015*L margin - the "horn with a dip behind it" signature.
  C. closed face: head-on projection of the front 30% must have <= 3% void
     inside its hull (the pancake-canyon law, same as turn_check).

METHOD. At rest pose (uAmp=0) the rendered broadside silhouette equals the
orthographic (axis -> height) vertex-column envelope, so the model side is
measured analytically from the GLB - no browser, reproducible anywhere.
The photo side is segmented from the studio background (border-color
distance), largest component; nose end = the end whose 3%-of-length column
is thinner (snout tapers, caudal membrane is broad). Body axis = longest
extent; height axis = second extent.

KNOWN LIMITS (report honestly, do not hide):
  * a photo that is not a true broadside (yaw/pitch) foreshortens L mildly
    and skews the dorsal/ventral split against the fitted axis line; law A
    (total column H) is robust, law B compares model slope-growth against
    the SAME photo so the comparison stays fair, but the absolute f-scale
    of a pitched photo is what it is.
  * translucent/dark fins near the background may segment short.
  * species without a COLOR_0 integer s-channel fall back to the thickness
    law for nose orientation and the method is reported per species.

Negative control: the current (un-morphed) yellow_tang must FAIL law A.
Usage:
  python snout_profile_gate.py                  # all default species
  python snout_profile_gate.py yellow_tang moorish
  python snout_profile_gate.py --glb name=path  (extra/override GLB files)
Exit 0 iff every run species passes all laws.
"""
import argparse
import json
import os
import struct
import sys

import numpy as np
from PIL import Image

try:
    from scipy import ndimage
except ImportError:
    raise SystemExit("scipy required")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
GLB_DIR = os.path.join(ROOT, 'tools', 'fish-3d', 'build', 'gltf')
PHOTO_DIR = os.path.join(ROOT, 'tools', 'fish-photo', 'src')

SPECIES = {
    # name: (glb path rel repo, photo file, photo nose side after inspection)
    # Orientation facts are data, verified per species 2026-11-14 by comparing
    # column-profile shape (head ramp-in vs caudal collapse) from BOTH ends
    # against the independently s-law-oriented model. 'auto' = the generic law.
    'yellow_tang': ('tools/fish-3d/build/gltf/yellow_tang.glb', 'yellow_tang.jpg', 'R'),
    # 2026-11-14 tang round: the thin-end auto law flips on these two - convict
    # has a tall protruding mouth tube, achilles a lunate tail whose fork reads
    # thin at 3%. Nose side visually verified (segmentation overlays, nose right).
    'convict_tang': ('tools/fish-3d/build/gltf/yellow_tang.glb', 'convict_tang.jpg', 'R'),
    'achilles_tang': ('tools/fish-3d/build/gltf/yellow_tang.glb', 'achilles_tang.jpg', 'R'),
    'yellow_tang_snoutv1': ('tools/fish-3d/build/gltf/yellow_tang_snoutv1.glb', 'yellow_tang.jpg', 'R'),
    'humuhumu': ('tools/fish-3d/build/gltf/humuhumu.glb', 'humuhumu.jpg', 'R'),
    'parrotfish': ('tools/fish-3d/build/gltf/parrotfish.glb', 'parrotfish.jpg', 'R'),
    'spotfin': ('tools/fish-3d/build/gltf/spotfin.glb', 'spotfin_butterflyfish.jpg', 'L'),
    'moorish': ('tools/fish-3d/build/gltf/moorish_idol.glb', 'moorish_idol.jpg', 'R'),
    'anthias': ('tools/fish-3d/build/gltf/anthias.glb', 'anthias.jpg', 'R'),
    'cleaner_wrasse': ('tools/fish-3d/build/gltf/cleaner_wrasse.glb', 'cleaner_wrasse.jpg', 'R'),
    'saddle_wrasse': ('tools/fish-3d/build/gltf/saddle_wrasse.glb', 'saddle_wrasse.jpg', 'R'),
    'ornate_butterfly': ('tools/fish-3d/build/gltf/ornate_butterfly.glb', 'ornate_butterfly.jpg', 'R'),
    'raccoon_butterfly': ('tools/fish-3d/build/gltf/raccoon_butterfly.glb', 'raccoon_butterfly.jpg', 'R'),
    'stripebelly_puffer': ('tools/fish-3d/build/gltf/stripebelly_puffer.glb', 'stripebelly_puffer.jpg', 'R'),
}
DEFAULT_SET = ['yellow_tang', 'yellow_tang_snoutv1', 'humuhumu', 'parrotfish',
               'spotfin', 'moorish', 'anthias', 'cleaner_wrasse', 'saddle_wrasse',
               'ornate_butterfly', 'raccoon_butterfly', 'stripebelly_puffer']
GATE_F = (0.06, 0.10, 0.15, 0.22)


# ------------------------------------------------------------------ glb
def glb_positions(path):
    raw = open(path, 'rb').read()
    clen = struct.unpack('<I', raw[12:16])[0]
    j = json.loads(raw[20:20 + clen])
    bin0 = 28 + clen
    pts, svals, smode = [], [], None
    for m in j.get('models', j.get('meshes', [])):
        for pr in m['primitives']:
            a = j['accessors'][pr['attributes']['POSITION']]
            bv = j['bufferViews'][a['bufferView']]
            off = bin0 + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
            assert a['componentType'] == 5126 and a['type'] == 'VEC3'
            pts.append(np.frombuffer(raw[off:off + a['count'] * 12], dtype=np.float32).reshape(a['count'], 3))
            if 'COLOR_0' in pr['attributes'] and smode is None:
                ac = j['accessors'][pr['attributes']['COLOR_0']]
                bc = j['bufferViews'][ac['bufferView']]
                oc = bin0 + bc.get('byteOffset', 0) + ac.get('byteOffset', 0)
                if ac['componentType'] in (5123, 5121):     # integer -> aFish s channel
                    dt = np.uint16 if ac['componentType'] == 5123 else np.uint8
                    nch = {'VEC4': 4, 'VEC3': 3}[ac['type']]
                    arr = np.frombuffer(raw[oc:oc + ac['count'] * nch * np.dtype(dt).itemsize],
                                        dtype=dt).reshape(ac['count'], nch)
                    svals.append(arr[:, 0].astype(np.float64) / np.iinfo(dt).max)
                    smode = 's-channel'
    p = np.vstack(pts) if len(pts) > 1 else pts[0]
    s = np.concatenate(svals) if svals else None
    return p, s, smode or 'none'


# ------------------------------------------------------------------ model side
NB = 120


def model_curves(p, s, smode):
    ext = np.ptp(p, axis=0)
    ax = int(np.argmax(ext))                       # body axis
    rest = [i for i in range(3) if i != ax]
    up = rest[0] if ext[rest[0]] >= ext[rest[1]] else rest[1]
    thk = [i for i in rest if i != up][0]
    z = p[:, ax].astype(np.float64)
    # nose end: s-channel low end; fallback: thicker 8-15% block (head is a body)
    f1 = np.percentile(z, [18, 27])
    f2 = np.percentile(z, [73, 82])
    lo_thk = np.ptp(p[(z >= f1[0]) & (z <= f1[1])][:, thk])
    hi_thk = np.ptp(p[(z >= f2[0]) & (z <= f2[1])][:, thk])
    if smode == 's-channel':
        nose_hi = np.mean(s[z >= np.percentile(z, 75)]) > np.mean(s[z <= np.percentile(z, 25)])
        nose_hi = not nose_hi                      # s low at nose
        method = 's-channel'
    else:
        nose_hi = hi_thk > lo_thk
        method = 'thickness'
    y = p[:, up].astype(np.float64)
    x = p[:, thk].astype(np.float64)
    zz = z if nose_hi else -z
    yy = y if nose_hi else y                        # up axis is sign-symmetric enough
    # head-on projection uses (thk, up) of front 30%
    L = zz.max() - zz.min()
    edges = np.linspace(zz.min(), zz.max(), NB + 1)
    idx = np.clip(np.digitize(zz, edges) - 1, 0, NB - 1)
    order = np.argsort(idx, kind='stable')
    si = idx[order]
    bnds = np.searchsorted(si, np.arange(NB + 1))
    ya = yy[order]
    D = np.full(NB, np.nan)
    V = np.full(NB, np.nan)
    for b in range(NB):
        a, c = bnds[b], bnds[b + 1]
        if c - a >= 3:
            D[b] = ya[a:c].max()
            V[b] = ya[a:c].min()
    ok = ~np.isnan(D)
    fb = (NB - 0.5 - np.arange(NB)) / NB
    H = D - V
    # axis line fit through deep midline
    axsel = ok & (fb >= 0.26) & (fb <= 0.60)
    pa = np.polyfit(fb[axsel], (0.5 * (D + V))[axsel], 1)
    Dout = (D - np.polyval(pa, fb)) / L
    Vout = (np.polyval(pa, fb) - V) / L
    # head-on canyon (front 30%)
    m30 = zz > zz.max() - 0.30 * L
    gsz = 60
    gx = np.clip(((x[m30] - x[m30].min()) / max(1e-6, np.ptp(x[m30])) * (gsz - 1)).astype(int), 0, gsz - 1)
    gy = np.clip(((yy[m30] - yy[m30].min()) / max(1e-6, np.ptp(yy[m30])) * (gsz - 1)).astype(int), 0, gsz - 1)
    gr = np.zeros((gsz, gsz), bool)
    gr[gy, gx] = True
    closed = ndimage.binary_closing(gr, structure=np.ones((3, 3), bool))
    hull = ndimage.binary_fill_holes(closed)
    void = (hull & ~closed).sum() / max(1, hull.sum())
    return dict(fb=fb, H=H / L, D=Dout, V=Vout, ok=ok, L=L, method=method,
                canyon=float(void), axis=ax, up=up)


def at_f(cur, f, key='H'):
    a = cur[key][cur['ok']]
    fb = cur['fb'][cur['ok']]
    i = np.argmin(np.abs(fb - f))
    return float(a[i])


def dorsal_dip(D, fb, ok):
    """Concavity check, 'dip behind a bump': head-only range f in [0.02,0.20];
    the drop (normalized by L) of the smoothed dorsal curve below its own
    running maximum. A snout that humps then necks down before the forehead
    (the horn-plus-scoop signature) scores positive; a monotone rising head
    scores ~0. Reported against the SAME photo's dip so the law is a
    comparison, not an absolute."""
    m = ok & (fb >= 0.02) & (fb <= 0.20)
    fs, ds = fb[m], D[m]
    order = np.argsort(fs)
    fs, ds = fs[order], ds[order]          # ascending f (tip -> back)
    if len(fs) < 10:
        return 0.0
    k = np.ones(5) / 5
    dsm = np.convolve(np.pad(ds, 2, mode='edge'), k, 'same')
    L = 1.0  # D already normalized by L
    return float(np.max(np.maximum.accumulate(dsm) - dsm))


# ------------------------------------------------------------------ photo side
def photo_curves(path, prefer='auto'):
    im = np.asarray(Image.open(path).convert('RGB')).astype(int)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    border = np.median(np.concatenate([im[0, ::7], im[-1, ::7], im[::7, 0], im[::7, -1]]), axis=0)
    d = np.sqrt(((im - border) ** 2).sum(-1))
    body = d > 60
    lab, n = ndimage.label(body)
    if n == 0 or body.sum() < 500:
        return None
    body = lab == (np.argmax(ndimage.sum(body, lab, range(1, n + 1))) + 1)
    ys, xs = np.where(body)
    x0, x1 = xs.min(), xs.max()
    Lp = x1 - x0
    def colh(side, f):
        xc = int(x1 - f * Lp) if side == 'R' else int(x0 + f * Lp)
        return body[:, max(0, min(body.shape[1] - 1, xc))].sum()
    auto_right = colh('R', 0.03) < colh('L', 0.03)
    nose_right = auto_right if prefer == 'auto' else (prefer == 'R')
    fsg = np.arange(0.005, 0.601, 0.005)
    tops, bots = [], []
    for fv in fsg:
        xc = int(round(x1 - fv * Lp)) if nose_right else int(round(x0 + fv * Lp))
        xc = max(0, min(body.shape[1] - 1, xc))
        col = np.where(body[:, xc])[0]
        if len(col) < 2:
            col = np.where(body[:, max(0, xc - 2):xc + 3].any(axis=1))[0]
        tops.append(col.min() if len(col) else np.nan)
        bots.append(col.max() if len(col) else np.nan)
    tops, bots = np.array(tops, float), np.array(bots, float)
    mids = 0.5 * (tops + bots)
    a2 = (fsg >= 0.26) & (fsg <= 0.60) & ~np.isnan(mids)
    pa = np.polyfit(fsg[a2], mids[a2], 1)
    axg = np.polyval(pa, fsg)
    H = (bots - tops) / Lp
    D = (axg - tops) / Lp
    V = (bots - axg) / Lp
    return dict(f=fsg, H=H, D=D, V=V, nose_right=bool(nose_right), Lp=int(Lp),
                auto_nose_right=bool(auto_right))


def photo_at(ph, f, key='H'):
    i = np.argmin(np.abs(ph['f'] - f))
    return float(ph[key][i])


# ------------------------------------------------------------------ run
def run(name, verbose=True):
    glb_rel, photo, prefer = SPECIES[name]
    glb = os.path.join(ROOT, glb_rel.replace('/', os.sep))
    if not os.path.exists(glb):
        return {'species': name, 'error': 'glb missing ' + glb_rel}
    p, s, smode = glb_positions(glb)
    cur = model_curves(p, s, smode)
    ph = photo_curves(os.path.join(PHOTO_DIR, photo), prefer=prefer)
    if ph is None:
        return {'species': name, 'error': 'photo segmentation failed'}
    ratios, valid = {}, {}
    for f in GATE_F:
        ph_h = photo_at(ph, f)
        valid[f] = ph_h >= 0.03          # guard: unsegmented mouth notch / fin sliver
        ratios[f] = at_f(cur, f) / max(1e-6, ph_h)
    lawA = all(0.7 <= ratios[f] <= 1.3 for f in GATE_F if valid[f]) and sum(valid.values()) >= 3
    md = dorsal_dip(cur['D'], cur['fb'], cur['ok'])
    pd = dorsal_dip(ph['D'], ph['f'], np.isfinite(ph['D']))
    lawB = md <= pd + 0.015             # model must not scoop deeper than the animal does
    lawC = cur['canyon'] <= 0.03
    res = dict(species=name, nose_method=cur['method'], canyon=round(cur['canyon'], 3),
               photo_nose=('R' if ph['nose_right'] else 'L'),
               photo_nose_auto=('R' if ph['auto_nose_right'] else 'L'),
               orient_mismatch=(prefer != 'auto' and prefer != ('R' if ph['auto_nose_right'] else 'L')),
               dip_model=round(md, 4), dip_photo=round(pd, 4),
               lawA_valid_f=[f for f in GATE_F if valid[f]],
               ratios={('f%d%%' % round(f * 100)): round(ratios[f], 3) for f in GATE_F},
               lawA_profile=bool(lawA), lawB_convex=bool(lawB), lawC_closed=bool(lawC),
               pass_all=bool(lawA and lawB and lawC))
    if verbose:
        print('%-20s %s  A=%s B=%s C=%s  ratios=%s dip m/ph=%.3f/%.3f canyon=%.3f nose=%s%s' %
              (name, 'PASS' if res['pass_all'] else 'FAIL', lawA, lawB, lawC,
               res['ratios'], md, pd, cur['canyon'], cur['method'],
               '  ORIENT-MISMATCH(auto)' if res['orient_mismatch'] else ''))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('species', nargs='*', default=None)
    ap.add_argument('--glb', action='append', default=[], help='name=path override')
    ap.add_argument('--json', default=None)
    args = ap.parse_args()
    for kv in args.glb:
        parts = kv.split('=')
        nm, path = parts[0], parts[1]
        photo = parts[2] if len(parts) > 2 else None
        if nm in SPECIES:                       # staged candidate for a known species:
            rel = os.path.relpath(os.path.abspath(path), ROOT).replace('\\', '/')
            SPECIES[nm] = (rel, photo or SPECIES[nm][1], SPECIES[nm][2])
        else:                                   # brand-new name: photo must be given
            if photo is None:
                raise SystemExit('--glb new name %r needs name=path=photo.jpg' % nm)
            SPECIES[nm] = (os.path.relpath(os.path.abspath(path), ROOT).replace('\\', '/'),
                           photo, 'auto')
    names = args.species or DEFAULT_SET
    out = []
    for nm in names:
        try:
            out.append(run(nm))
        except Exception as e:
            out.append({'species': nm, 'error': repr(e)})
            print('%-20s ERROR %r' % (nm, e))
    if args.json:
        json.dump(out, open(args.json, 'w'), indent=1)
    bad = [r['species'] for r in out if not r.get('pass_all')]
    print('failing species:', bad or 'none')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
