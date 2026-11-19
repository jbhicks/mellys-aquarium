"""Sheet-stage enclosed-hole repair - the ONE implementation of the dust law.

Moved out of pilot_bake.py on 2026-11-14 so the turn bake (pilot/turn_bake.py)
applies the exact same law as the swim bake: sheets re-baked by either tool
must stay byte-reproducible with the gate (pilot/sheet_holes_probe.py), and a
second copy of the law is how two tools drift apart.

Law (mirrors pilot/sheet_holes_probe.py exactly): see close_sheet_holes below.
"""
import numpy as np
from PIL import Image


def close_sheet_holes(im, max_px=64, thr=8):
    """Sheet-stage repair of the dust class, after downscale (logged, bounded).

    WHY (measured 2026-11-14, membrane_trace.py): the sheet islands are NOT the
    enclosed negative holes - filling every one of those left 154/156 of the dust.
    Two artefacts make them instead: (a) inter-ray background channels that the
    ~9x downscale CLOSES as rays merge - closed at sheet scale, open in the negative;
    (b) Lanczos ALPHA undershoot: a few islands sit where the negative is fully
    opaque - the same rang-out-zero the _source_range docstring describes, on alpha.
    Both are pipeline artefacts, not fish: the source photos of every dust-carrying
    species (raccoon, anthias, moorish, parrot, ornate, tangs, saddle) show ZERO
    enclosed water islands, and no shipped sheet carries an anatomy-class enclosed
    gap (big-gaps census = 0 across the fleet). So the class the probe measures as
    membrane dust (<= 64 px enclosed) has no known anatomical member.
    Law (mirrors pilot/sheet_holes_probe.py exactly):
      area <= max_px AND NOT body-interior -> fill with the ring's premultiplied mean;
      body-interior (hole sits in tissue > 2*12 px thick, distance transform on the
        hole-filled mask) -> LEFT OPEN so the HARD-FAIL flesh-tear law fires on the
        final sheet (same law as the probe, 2026-11-14);
      > max_px -> left open (anatomy scale, untouched by this tool).
    Every fill is logged (cell, area, xy) into the REPORT.
    """
    from scipy import ndimage  # lazy: opt-in path only
    # thr: the alpha floor the CONSUMING gate treats as transparent. The swim
    # probe uses 8; turn2_check's G3 law uses 64 (soft membrane px enclosed in
    # the turn poses are dust at that threshold), so the turn2 bake passes
    # thr=64 and repair sees exactly what the gate sees.
    a = np.asarray(im).copy()
    al = a[..., 3]
    A = al > thr
    if A.sum() < 50:
        return Image.fromarray(a, 'RGBA'), []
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
        if n > max_px:
            log.append({'area': n, 'xy': xy, 'cls': 'KEPT-BIG'})
            continue
        # body-interior law, same as pilot/sheet_holes_probe.py (dt>12 in the
        # hole-filled mask): flesh tears are LEFT for the gate's HARD FAIL.
        if ndimage.distance_transform_edt(A | comp)[ys, xs].max() > 12:
            log.append({'area': n, 'xy': xy, 'cls': 'KEPT-BODY'})
            continue
        src = ndimage.binary_dilation(comp, iterations=3) & ~comp & (al > 250)
        if not src.any():
            src = ndimage.binary_dilation(comp, iterations=4) & ~comp & (al > 8)
        if not src.any():
            log.append({'area': n, 'xy': xy, 'cls': 'KEPT-NO-TISSUE'})
            continue
        w = a[src, 3:4].astype(np.float64)
        straight = (a[src, :3] * w).sum(0) / max(w.sum(), 1.0)
        a[comp, :3] = np.clip(straight + 0.5, 0, 255).astype('uint8')
        a[comp, 3] = 255
        log.append({'area': n, 'xy': xy, 'cls': 'FILLED'})
    return Image.fromarray(a, 'RGBA'), log
