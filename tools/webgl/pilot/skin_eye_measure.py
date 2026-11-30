#!/usr/bin/env python3
"""skin_eye_measure.py - FISH-ART-10 substrate-caveat measurement (READ-ONLY,
report-only, always exits 0). No art, no gate, no law touched.

The open caveat (story fish-anatomy-and-art.md, "Substrate caveat to settle
before promotion", 2026-11-28): at 41-71 px head-on content the periocular
ring is 1-2 native px of a ~9x Lanczos downscale, so the sheet-level FAIL may
be measuring BAKE BLUR, not pigment. The caveat's own resolution path: "probe
the studio skin at native resolution (tools/fish-3d/build/skins/), where the
same ring is 8-14 px". Its trigger - "if after recalibration the fleet still
fails en masse" - is met: EYE-GATE holds 10 human-verified defects (E1 list).

Per species this measures the CURRENT production skin (the same skin_for /
embedded_skin resolution the eye-facing gate uses, via fish_topology_probe's
studio_glb_map - the filename law) with the eye found by the eye-facing
gate's OWN find_eye blob locator (ocellus law included):

  head mean Wm  = median luma of a square window (side R_SIDE px) centred on
                  the eye blob, opaque-only;
  disc          = the find_eye blob pixels (L <= its own dark threshold);
  ring          = annulus between blob radius r and 2r (the periocular ring
                  band the caveat counts as 8-14 px; r and 2r are printed so
                  the px scale is explicit);
  arc           = eye_readability_probe.arc_fraction at the gate's OWN ring
                  law (1.35x head, capped, ARC_MIN) evaluated in skin px.

SKIN-RING OK (arc >= ARC_MIN) while the sheet cell FAILs -> the defect is
DOWNSTREAM of the skin (film/bake/downscale route). Skin ring absent/weakened
-> the pigment itself lacks the ring (SOURCE-ART route). Controls: the three
human-cleared sheet PASS species (queen, achilles, flame_angel) show what OK
looks like at skin scale.

Prints one SKIN-EYE line per species + one SKIN-ATTRIB summary + writes
pilot/skin_eye_measure.json.
"""
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

spec_p = importlib.util.spec_from_file_location(
    "erp", os.path.join(HERE, "eye_readability_probe.py"))
P = importlib.util.module_from_spec(spec_p)
spec_p.loader.exec_module(P)

import fish_eye_facing_probe as F  # same dir; uses studio_glb_map + find_eye
import fish_topology_probe as T     # studio_glb_map owner

from PIL import Image

# window side, native skin px: the caveat's ring (8-14 px) plus margin
R_SIDE = 49

# sheet stem -> studio GLB-map id where they diverge (2026-11-29 census of the
# const GLB table keys). flame_angel is deliberately ABSENT: 'flame' appears
# nowhere in fish.js - it is the 2D-photo route, there is no 3D skin to read,
# and its SKIP line is the honest record of that.
ALIAS = {'ornate_butterfly': 'ornate', 'stripebelly_puffer': 'puffer'}


def skin_and_nose(stem, glb):
    """The eye-facing gate's skin resolution, minus its raw-sculpt skip: this
    probe measures pigment, not the s channel, so raw-generation skins are
    still the honest substrate to read (flagged, not hidden)."""
    skin, side = F.skin_for(glb)
    raw = T.is_raw_sculpt(glb)
    nose = None
    if skin is None:
        skin, nose = F.embedded_skin(glb)
        if skin is None:
            return None, None, raw, None
        return skin, nose, raw, 'emb'
    if side is not None and os.path.exists(side):
        nose = json.load(open(side, encoding='utf-8')).get('nose', 'right')
    else:
        nose = 'right'
    return skin, nose, raw, None


def measure(stem, studio):
    key = ALIAS.get(stem, stem)
    if key not in studio:
        return {'skip': 'no studio GLB (2D-photo route: no 3D skin exists)'}
    skin, nose, raw, emb = skin_and_nose(stem, studio[key])
    if skin is None:
        return {'skip': 'no skin resolvable'}
    eye = F.find_eye(skin, nose)
    if eye is None:
        return {'skip': 'eye not found in skin (ocellus law)'}
    img = skin if hasattr(skin, 'convert') else Image.open(skin)
    name = os.path.basename(skin) if isinstance(skin, str) else 'embedded'
    a = np.asarray(img.convert('RGBA')).astype(float)
    M = a[..., 3] > 128
    L = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    cx = int(round(eye['u'] * a.shape[1]))
    cy = int(round(eye['v'] * a.shape[0]))
    h, w = a.shape[:2]
    y0, y1 = max(0, cy - R_SIDE), min(h, cy + R_SIDE + 1)
    x0, x1 = max(0, cx - R_SIDE), min(w, cx + R_SIDE + 1)
    wL, wM = L[y0:y1, x0:x1], M[y0:y1, x0:x1]
    if wM.sum() < 0.5 * wL.size:      # window half off the body -> not a head patch
        return {'skip': 'skin window off body (%d%% opaque)' % round(100 * wM.mean())}
    Wm = float(np.median(wL[wM]))
    # disc = find_eye's dark blob pixels inside the window. SAME threshold law
    # as the finder (global body median, not the window median): the cell law's
    # head mean spans the whole cell (dark bands included) and a local window
    # median does not, which is what faked the queen control WEAK in run 1.
    thr = min(eye['medlum'] * 0.25, 40)
    disc = wM & (wL <= thr) & (np.hypot(np.arange(wL.shape[0])[:, None] - (cy - y0),
                                        np.arange(wL.shape[1])[None, :] - (cx - x0))
                               <= 2.5 * np.sqrt(eye['frac'] * M.sum() / np.pi))
    if disc.sum() < 4:
        return {'skip': 'disc blob not localised'}
    n_disc = int(disc.sum())
    r = max(2.0, float(np.sqrt(n_disc / np.pi)))
    rr = np.hypot(np.arange(wL.shape[0])[:, None] - (cy - y0),
                   np.arange(wL.shape[1])[None, :] - (cx - x0))
    ring = wM & (rr > r) & (rr <= 2.5 * r)
    disc_lum = float(wL[disc].mean())
    ring_lum = float(wL[ring].mean())
    # THE transferable metric: ring luma over PUPIL luma. Both sit on the same
    # eye at the same scale, so unlike any head-mean-ratio law it compares
    # like-for-like against the sheet probe's own ring_over_disc reading (the
    # cell law's head mean spans the whole cell; no window median reproduces
    # it - that artifact faked the queen control in run 1). The arc under the
    # cell law is still printed, but as a context number only.
    thr_ring = min(P.RING_HEAD_MIN * Wm, Wm + P.RING_CEIL_K * (255 - Wm),
                   P.RING_THR_CEIL)
    arc = float((ring & (wL >= thr_ring)).sum()) / max(1, int(ring.sum()))
    return {'skin': name,
            'raw_sculpt': bool(raw), 'emb': emb or '',
            'eye_uv': [round(eye['u'], 3), round(eye['v'], 3)],
            'head_wm': round(Wm, 1), 'disc_lum': round(disc_lum, 1),
            'ring_lum': round(ring_lum, 1), 'ring_px_r': round(r, 1),
            'ring_disc': round(ring_lum / max(1.0, disc_lum), 2),
            'ring_thr': round(thr_ring, 1), 'arc': round(arc, 3)}


def main():
    snap = json.load(open(os.path.join(HERE, 'eye_readability_gate.json')))
    studio = T.studio_glb_map()
    groups = {
        'defect': sorted(b[:-2] if b.endswith('_r') else b
                         for b in sorted(P.EYE_GATE_BASELINE)),
        # sheet-PASS species with real 3D skins (flame_angel is NOT one: it is
        # the 2D-photo route, there is no skin to read, per the fish.js census)
        'control': ['queen_angelfish', 'achilles_tang', 'pacific_blue_tang',
                    'raccoon_butterfly'],
    }
    out = {}
    n_down = n_up = n_skip = 0
    ctrl_bad = []
    for grp, stems in groups.items():
        for stem in stems:
            rec = snap['species'].get(stem + '_r', {})
            cell = rec.get('head_on_cell')
            sheet = (rec.get('measure') or {}).get('disc') or {}
            s_rd = sheet.get('ring_over_disc')
            m = measure(stem, studio)
            out[stem] = {'group': grp, 'head_on_cell': cell,
                         'sheet_ring_over_disc': s_rd, **m}
            if 'skip' in m:
                n_skip += 1
                print('SKIN-EYE %-22s %-8s SKIP %s' % (stem, grp, m['skip']))
                continue
            skin_ok = m['ring_disc'] >= P.RING_DISC_MIN
            if grp == 'defect':
                if skin_ok:
                    n_down += 1
                else:
                    n_up += 1
            elif not skin_ok:
                ctrl_bad.append(stem)
            tag = ('ring PRESENT in skin (defect %s)' % ('DOWNSTREAM' if skin_ok
                   else 'UPSTREAM')) if grp == 'defect' else (
                   'ring PRESENT in skin (control OK)' if skin_ok
                   else 'CONTROL FAILED: ring weak in skin')
            print('SKIN-EYE %-22s %-8s disc=%5.1f ring=%5.1f r=%.0fpx '
                  'SKIN ring/disc=%5.2f vs SHEET ring/disc=%s  arc=%.2f -> %s'
                  % (stem, grp, m['disc_lum'], m['ring_lum'], m['ring_px_r'],
                     m['ring_disc'],
                     ('%.2f' % s_rd) if s_rd else '-', m['arc'], tag))
    print('SKIN-ATTRIB defects: %d ring-present-DOWNSTREAM (film/bake route), '
          '%d ring-weak-UPSTREAM (source-art route), %d skip' % (n_down, n_up, n_skip))
    if ctrl_bad:
        print('SKIN-ATTRIB CONTROL FAILED: sheet-PASS species read ring-weak '
              'in skin: %s - the instrument is NOT validated; do not use the '
              'attribution above' % ctrl_bad)
    else:
        print('SKIN-ATTRIB CONTROL OK: every sheet-PASS 3D species reads its '
              'ring in the skin at native scale')
    with open(os.path.join(HERE, 'skin_eye_measure.json'), 'w') as fh:
        json.dump(out, fh, indent=1)
    print('SKIN-EYE wrote pilot/skin_eye_measure.json')
    sys.exit(0)


if __name__ == '__main__':
    main()
