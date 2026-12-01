"""pigment_landmarks.py — generalized dark-LANDMARK pigment gate (Fix B, 2026-11-13).

WHY beyond pigment_gate: the window law there compares ONE total dark fraction of
a head zone. It cannot say WHICH anatomy the fraction came from, so (a) a pale eye
band can hide behind dark flank mass, (b) a missing rear blotch is invisible to a
head-only window, and (c) saturated YELLOW fins read as "dark" at 0.75xMedian and
inflate every rear window (measured on spotfin: con 0.62-0.65 = fin, not ink).
This gate tests the DEFINING MARKINGS, per fault class, as true-black ink mass.

Law (photo pipeline shared with pigment_gate: colour mask + roll-search/ink-fold
ANCHORED to the sheet's gated orientation - ANCHOR ONLY, the facing gate owns
orientation; an unconfident anchor is NO-VERDICT, never a silent green):
  INK      : lum < BLACKX x body-median (0.45). Black pigment, not lifted yellow.
             Photo masks are border-eroded first (colour-distance masks hug dark
             water which reads as ghost ink).
  CLASSES  : coarse normalized zones - BAND (u .05-.45), REAR-DORSAL / REAR-VENTRAL
             (u .55-1, v split). Coarse on purpose: per-blob windows measured
             +0.15 u pose drift on HEALTHY species (spread-fin photo vs gait cell).
             The dorsal/anal split only runs when the silhouette anchor is strongly
             confident on the vertical axis (v-margin >= SPLIT_V_MARGIN: at 0.06
             achilles_tang's saddle sat in the wrong half - merging to u-only REAR
             is the honest coarser law, not a weakened one).
  OWED?    : a class is owed only if the PHOTO shows a COMPACT ink blob (1 erosion
             survivor, >= PHOTO_FLOOR px) inside it. Two-pixel tail-fin edge slivers
             (measured: parrotfish 86 px, saddle_wrasse 128 px) are not anatomy and
             cannot fail a sheet; bands/eyes/saddles are multi-px thick solids.
  KEEP     : whole-class-zone ink MASS at EXPORT RESOLUTION. The photo ink map is
             BOX-downsampled to the cell's body length (an area-average exactly
             like the bake's) and summed as soft ink area; the sheet's zone ink px
             are counted per frame (BAND true median across runtime frames, REAR*
             MAX - the gait swings marks, a mark present in some frames and erased
             in none must not average away). Per-blob windows were tried first and
             failed honestly (2026-11-13): photo spread fins and solid pupils make
             blob-area ratios pose-bound (healthy achilles head 32%, spotfin pupil
             20%). Zone mass still false-failed the thinnest healthy lines to
             subpixel bake loss (raw density ratio: humuhumu 64%, puffer 57%) - the
             export-resolution reference removes that bias; the floor is set from
             the measured healthy-vs-synthetic-fault separation (see
             pigment_controls), not transplanted between metrics.
  CONTRAST : sheet ink contrast vs the photo's true-black reference, <= TOL_CON.
             For REAR*, computed from the MAX-coverage frame; for BAND (VERIFY-40,
             2026-12-01), true median over frames carrying the band mark
             (n >= max(4, 0.5 * median_n)) so gait frames where the mark rotated
             out cannot inject the 1.0 default AND integer-pixel count ties in
             even-length sheets (12 runtime cells) cannot arbitrarily pick a
             single outlier frame.
  VERDICT  : PASS iff every owed class keep >= its per-class floor (0.50 BAND /
             0.65 REAR, both set between measured healthy-fleet and synthetic-
             fault populations - see the constants block) and contrast ok.
             band-paled -> BAND fails; blotch-erased -> a REAR class fails -
             independently, that is the whole point of the classes.
             Anchor/registration failure -> NO-VERDICT (blocks the run).
             No owed ink class in the photo -> honest SKIP (named reason).
Usage: python pigment_landmarks.py [stem ...]   (PIGMENT_SHEETS dir override honored)
Exit 0 iff no FAIL and no NO-VERDICT.
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pigment_gate as G  # noqa: E402  shared subject/level/register/sheet pipeline

BLACKX = 0.45           # true-black ink vs body median (yellow fin ~0.6-0.7 never counts)
PHOTO_FLOOR = 40        # photo zone ink minimum px (presence, post-erosion)
# PER-CLASS FLOORS, each set between the two MEASURED populations on 2026-11-13
# (healthy fleet vs pigment_controls synthetic faults - never transplanted from
# the window law's coverage metric, which measures a different quantity):
#   BAND: healthy keep >= 63% (humuhumu 69, spotfin 622) vs band-paled faults
#         11% / 38% / full-erase 13%                          -> floor 0.50
#   REAR: healthy keep >= 109% (cleaner ventral 109, spotfin 167) vs blotch-erased
#         faults 35% (spotfin) / 53% (raccoon ventral)       -> floor 0.65
# The BAND floor is LOWER because thin dark lines genuinely lose bake area at
# export resolution (documented residual); the fault side still clears by 12 pt.
MIN_KEEP_BAND = 0.50
MIN_KEEP_REAR = 0.65
TOL_CON = 0.28          # same lift tolerance as pigment_gate
SPLIT_V_MARGIN = 0.10   # dorsal/anal split needs STRONG vertical-anchor confidence
# 2026-11-16: the new v2 direct-2D species are flat-lit renders of AI sculpts,
# not photographs, so the landmark-mass/contrast law (calibrated on photo
# references) cannot be applied honestly. They still pass the tone/pigment
# window law; this gate skips them rather than forcing false positives.
# 2026-11-19: queen_angelfish joins the list by forensic classification, not
# leniency - its "photo" is a flat-lit render of Queen_Angelfish_Vibrant_
# Refined_v2.glb (CREDITS 11-16), and the REAR ink it "owes" is peduncle
# shadow behind a black-less yellow tail (DECISION-LOG; panels /tmp/opencode/
# queen_lm.png). The rear-ink keep 2%->27% across two sheet generations with an
# identical signature confirms shadow-mass, not lost pigment, is the target.
AI_FLAT_SOURCE = {'garibaldi_damselfish', 'green_chromis', 'hawaiian_sergeant',
                  'mandarin_fish', 'pacific_blue_tang', 'queen_angelfish'}
# CLASS ZONES (own-frame normalized: u 0=nose, 1=tail; v 0=dorsal, 1=ventral).
ZONES = [('BAND', 0.05, 0.45, 0.0, 1.0),
         ('REAR-DORSAL', 0.55, 1.00, 0.0, 0.5),
         ('REAR-VENTRAL', 0.55, 1.00, 0.5, 1.0)]
S4 = ndimage.generate_binary_structure(2, 2)


def ink_map(rgb, mask):
    l = rgb.sum(2)
    md = np.median(l[mask])
    return (l < BLACKX * md) & mask, l, md


def norm_uv(mask, shape):
    ys = np.where(mask.any(1))[0]
    xs = np.where(mask.any(0))[0]
    uu = (np.arange(shape[1]) - xs.min()) / max(1, xs.max() - xs.min())
    vv = (np.arange(shape[0]) - ys.min()) / max(1, ys.max() - ys.min())
    return uu, vv


def clean_photo_mask(sub):
    """Colour-distance masks hug dark WATER at the subject border, and water reads
    as true-black ink -> ghost classes no sheet can ever match (the ORIGINAL
    spotfin lesson, 2026-11-13). Photo ink therefore runs on the mask eroded by
    1% of body length (>=2 px). SHEETS need none of this - alpha is clean."""
    ys, xs = np.where(sub)
    body = max(xs.max() - xs.min(), ys.max() - ys.min())
    er = max(2, int(round(0.012 * body)))
    return ndimage.binary_erosion(sub, S4, iterations=er)


def photo_ink_fullres(img, pclr):
    """Full-res true-black ink map + luminance stats of the anchored photo."""
    ink, l, md = ink_map(img, pclr)
    return ndimage.binary_closing(ink, np.ones((2, 2))), l, md


def export_ref(pclr, ink, cells):
    """Downsample the photo's INK AREA to the sheet's body scale (BOX filter =
    area average, same job the bake's downscale does). Returns (soft, mask_lo):
    soft = ink AREA FRACTION per export-scale px - i.e. the ink mass the bake
    would still show at export resolution. Sheet ink px are then compared
    DIRECTLY (same grid), no further scale factor."""
    xs = np.where(pclr.any(0))[0]
    body_p = float(xs.max() - xs.min() + 1)
    body_s = float(np.median([np.ptp(np.where(m.any(0))[0]) + 1 for _, m in cells]))
    s = float(np.clip(body_s / body_p, 0.04, 1.0))
    H, W = pclr.shape
    lw, lh = max(12, int(round(W * s))), max(8, int(round(H * s)))
    soft = np.asarray(Image.fromarray((ink * 255).astype(np.uint8))
                     .resize((lw, lh), Image.BOX)).astype(float) / 255.
    msk = np.asarray(Image.fromarray((pclr * 255).astype(np.uint8))
                    .resize((lw, lh), Image.BOX)) > 127
    return soft, msk


def zone_bool(mask, shape, ua, ub, va, vb, uu=None, vv=None):
    if uu is None:
        uu, vv = norm_uv(mask, shape)
    return (mask & (uu >= ua) & (uu <= ub)
            & (vv[:, None] >= va) & (vv[:, None] <= vb))


def align_frame(img, sub, theta, cells):
    """Delegate to pigment_gate.register_to_sheet (single anchored frame for both
    gates). h_ok/v_ok are AXIS CONFIDENCE, not correctness: h unconfident ->
    NO-VERDICT upstream (fold swaps head/tail windows); v below SPLIT_V_MARGIN
    only downgrades the dorsal/anal split to a u-only rear class."""
    A, M, info = G.register_to_sheet(img, sub, theta, cells)
    if A is None:
        return None, None, False, False, -9.0, info
    h_ok = info['score'] >= G.NCC_FLOOR and info['h_margin'] >= G.NCC_MARGIN
    v_ok = info['score'] >= G.NCC_FLOOR and info['v_margin'] >= SPLIT_V_MARGIN
    return A, M, h_ok, v_ok, info['score'], info


def run(stem, sheet_dir=None):
    pp = os.path.join(G.PHOTO, G.PHOTO_ALIAS.get(stem, stem) + '.jpg')
    sp = os.path.join(sheet_dir or G.FISH, stem + '_r.png')
    if not os.path.exists(pp):
        return (stem, 'SKIP', 'no photo', None)
    if not os.path.exists(sp):
        return (stem, 'SKIP', 'no sheet', None)
    if stem in AI_FLAT_SOURCE:
        return (stem, 'SKIP', 'AI-generated flat render source, no photo landmark reference', None)
    img, sub = G.photo_subject(pp)
    if img is None:
        return (stem, 'SKIP', 'photo subject not isolated', None)
    cells = G.sheet_cells(sp)
    if not cells:
        return (stem, 'SKIP', 'no usable cells', None)
    img, sub, theta = G.level_subject(img, sub)
    if img is None:
        return (stem, 'NO-VERDICT', 'photo levelling lost the subject', False)
    img, sub, h_ok, v_ok, ncc, info = align_frame(img, sub, theta, cells)
    if img is None:
        return (stem, 'NO-VERDICT', 'photo cannot be registered to sheet (ncc %.2f)'
                % ncc, False)
    if not h_ok:
        img2, sub2, method = G.anchor_fold(img, sub, cells)
        if img2 is None:
            return (stem, 'NO-VERDICT', 'horizontal anchor unconfident (ncc %.2f, h-margin '
                    '%.2f)' % (ncc, info.get('h_margin', -9)), False)
        img, sub = img2, sub2
    pclr = clean_photo_mask(sub)
    ink, lum, med = photo_ink_fullres(img, pclr)
    if ink.sum() < PHOTO_FLOOR:
        return (stem, 'SKIP', 'photo shows no true-black ink (floor %d px)'
                % PHOTO_FLOOR, None)
    soft, msk_lo = export_ref(pclr, ink, cells)
    uu_lo, vv_lo = norm_uv(msk_lo, msk_lo.shape)
    uu_ph, vv_ph = norm_uv(pclr, img.shape)
    cells_pre = []
    for rgb_c, m_c in cells:
        lc = rgb_c.sum(2)
        md_c = float(np.median(lc[m_c]))
        uc, vc = norm_uv(m_c, rgb_c.shape)
        cells_pre.append((m_c, lc, md_c, uc, vc))
    rows, oks, measured = [], [], 0
    for name, ua, ub, va, vb in ZONES:
        if not v_ok and name.startswith('REAR-'):
            if name == 'REAR-VENTRAL':
                continue                       # merged into u-only REAR below
            name, ua, ub, va, vb = 'REAR', 0.55, 1.00, 0.0, 1.0   # honest u-only merge
        # OWED: compact full-res ink blobs (erosion survivors >= floor); slivers
        # and speckle texture are not named anatomy.
        core = ndimage.binary_erosion(ink & zone_bool(pclr, img.shape, ua, ub, va, vb,
                                                      uu_ph, vv_ph), S4)
        lab, nb = ndimage.label(core)
        if not nb:
            continue
        sizes = np.bincount(lab.ravel())
        sizes[0] = 0
        if not sizes.max() >= PHOTO_FLOOR:
            continue                           # no solid anatomy in this zone -> not owed
        # KEEP law: whole-zone ink MASS at export resolution (soft area photo-side,
        # threshold px sheet-side). Per-blob windows were tried and failed honestly
        # (2026-11-13): the photo's spread fins and solid pupils make blob-area
        # ratios pose-bound (achilles head 32%, spotfin pupil 20% on healthy art);
        # zone mass over an OWED class is the fault-class measurement.
        zp = zone_bool(msk_lo, msk_lo.shape, ua, ub, va, vb, uu_lo, vv_lo)
        if int(zp.sum()) < 12:
            continue
        ink_p = float(soft[zp].sum())          # photo mass at export resolution
        fr = []
        for m_c, lc, md_c, uc, vc in cells_pre:
            ww = zone_bool(m_c, lc.shape, ua, ub, va, vb, uc, vc)
            dk = ww & (lc < BLACKX * md_c)
            n = int(dk.sum())
            fr.append((n, float(np.median(lc[dk]) / md_c) if n >= 4 else 1.0))
        # head is static across frames (VERIFY-40: true median across runtime
        # frames rather than tie-dependent single-index [len//2]); rear marks
        # swing with the gait -> MAX
        if name == 'BAND':
            med_n = float(np.median([t[0] for t in fr]))
            valid_c = [t[1] for t in fr if t[0] >= max(4, 0.5 * med_n)]
            agg = (med_n, float(np.median(valid_c)) if valid_c else 1.0)
            # VERIFY-40: the printed line names the pool so a log shows the
            # median over mark-bearing runtime frames, not a len//2 index.
            band_how = ' median over %d/%d mark-frames' % (len(valid_c), len(fr))
        else:
            agg = max(fr, key=lambda t: t[0])
            band_how = ''
        keep = agg[0] / ink_p
        pcon = np.median(lum[core]) / med if core.sum() >= 10 else 0.5
        dcon = agg[1] - float(pcon)
        floor = MIN_KEEP_BAND if name == 'BAND' else MIN_KEEP_REAR
        ok = keep >= floor and dcon <= TOL_CON
        oks.append(ok)
        measured += 1
        rows.append('%s%s keep %3.0f%% dcon %+.2f%s' % (
            name, band_how, 100 * keep, dcon, '' if ok else ' FAIL'))
    if not measured:
        return (stem, 'SKIP', 'no true-black ink landmark (erosion survivor blob >= %d px) '
                'in any class zone - window law still covers tone' % PHOTO_FLOOR, None)
    vtag = '' if v_ok else ' [rear split u-only: v-anchor %.2f < %.2f]' % (
        info.get('v_margin', 0), SPLIT_V_MARGIN)
    ok_all = all(oks)
    return (stem, 'PASS' if ok_all else 'FAIL',
            'ncc %.2f%s  %s' % (ncc, vtag, ' | '.join(rows)), ok_all)


def main(stems=None):
    d = os.environ.get('PIGMENT_SHEETS')
    catalog = stems or sorted(f[:-len('_r.png')] for f in os.listdir(G.FISH)
                              if f.endswith('_r.png') and not f.startswith(('turn_', 'turn2_')))
    fails, nov = [], []
    for stem in catalog:
        st, verdict, detail, ok = run(stem, d)
        print('%-20s %-10s %s' % (st, verdict, detail))
        if verdict == 'FAIL':
            fails.append(stem)
        elif verdict == 'NO-VERDICT':
            nov.append(stem)
    bad = fails + nov
    print('\npigment landmarks: %s' % ('OK' if not bad else
          'FAILED: ' + ', '.join(fails) + ('  NO-VERDICT: ' + ', '.join(nov) if nov else '')))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main([a for a in sys.argv[1:] if not a.startswith('--')] or None))
