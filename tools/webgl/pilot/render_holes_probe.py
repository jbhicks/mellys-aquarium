"""render_holes_probe.py - see-through/clipped geometry catcher, RENDER space.

The true-SIL J pair is geometry coverage itself (per-mesh white-material swap,
silcheck-verified law), so BACKGROUND PIXELS ENCLOSED by the silhouette are
exactly the pixels the viewer sees the tank through - the projected signature of
torn shells (decimation faults, the hollow-humu class) and of clipped/occluded
builds, which no file-space ray test reliably projects onto the filmed camera
angle. Calibration (2026-11-12, human saw "clipped or occluded/seethrough areas"
on the yellow tang): every fish reads 0.00% enclosed holes EXCEPT yellow_tang
1.27% over 1818 components - the sole remaining *_webgl decimated shell, whose
thick-rays already read 7-8% odd (hollow-humu context note). The eye named it;
this measures it.

usage: python render_holes_probe.py [J-id ...]   (default: fleet)
fail (dust law): >50 enclosed holes of <=64 px. Fleet calibration 2026-11-12:
nine fish 0 dust; the tang-family shell (yellow/convict/achilles share it) 1781;
anthias/spotfin-style large fin-enclosed gaps do NOT count (anatomy, not damage).
spotfin (221 dust + a 44k px enclosed gap) is an instrument WATCH item - its J
frame needs an eye before the law is tuned to (or away from) it.

FLEET STATE 2026-11-15 (first true-SIL full-fleet capture after the v0.25.24 PART A tang
wiring - capture method: per-mesh white MeshBasicMaterial swap + centre readback silcheck
227, per the BOARD 2026-11-12 06:0x law; the legacy overrideMaterial masks in
pilot/capture_fish.js are FAKE for custom-shader fish and convict nothing): 11 fish 0-2
dust, clean. THE THREE TANG *_webgl LODs (yellow 397, convict 393, achilles 353 dust,
0.05% area, max ~79 px) FAIL the dust law - live-path decimation pinholes in the studio
shell (baked art unaffected: BAKE_GLB provenance law films the closed full loft). LOD
policy change = orchestrator decision; the sheets they feed are sound.
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, '..', 'shots')
BG = np.array([10.0, 74.0, 110.0])
FLEET = ['yellow', 'convict', 'achilles', 'anthias', 'moorish', 'humuhumu', 'raccoon',
         'ornate', 'saddle', 'parrot', 'spotfin', 'puffer', 'cleaner', 'butterfly']
MAX_HOLE_FRAC = 0.0025
DUST_MAX_PX = 64
DUST_MAX_COUNT = 50


def run(jid, sil_sfx=''):
    """sil_sfx (2026-11-14 see-through A/B): measure a variant SIL (e.g. '_ds' captured
    with DoubleSide override) with the EXACT production hole law. Default '' = shipped."""
    jp = os.path.join(SHOTS, 'J-fish-%s.png' % jid)
    sp = os.path.join(SHOTS, 'J-fish-%s-sil%s.png' % (jid, sil_sfx))
    if not (os.path.exists(jp) and os.path.exists(sp)):
        print('%-10s SKIP (no J pair)' % jid)
        return None
    S = np.asarray(Image.open(sp).convert('RGB')).astype(float)
    fg = np.sqrt(((S - BG) ** 2).sum(-1)) > 160
    lab, k = ndimage.label(fg)
    if k == 0:
        print('%-10s SKIP (empty sil)' % jid)
        return None
    sz = np.bincount(lab.ravel()); sz[0] = 0
    m = lab == int(sz.argmax())
    filled = ndimage.binary_fill_holes(m)
    holes = filled & ~m
    hf = holes.sum() / float(filled.sum())
    labh, kh = ndimage.label(holes)
    szh = np.bincount(labh.ravel()); szh[0] = 0
    # DECIMATION DUST vs ANATOMY: a torn shell leaves THOUSANDS of tiny holes
    # (tang: 1818 comps, ~8 px^2 each). Tall fins enclosing a few big gaps
    # (anthias fork, spotfin sail) are legitimate - real fish show water there.
    dust = int(((szh[1:] > 0) & (szh[1:] <= DUST_MAX_PX)).sum()) if kh else 0
    biggest = int(szh.max()) if kh else 0
    ok = bool(dust <= DUST_MAX_COUNT)
    print('%-14s holes %.2f%% area, %d comps (dust %d), largest %d px -> %s' %
          (jid + sil_sfx, 100 * hf, kh, dust, biggest, 'OK' if ok else 'SEE-THROUGH'))
    return ok


def main():
    ids = sys.argv[1:] or FLEET
    fails = 0
    for jid in ids:
        r = run(jid)
        if r is False:
            fails += 1
    print('\nsee-through gate:', 'OK' if fails == 0 else 'FAILED (%d fish)' % fails)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
