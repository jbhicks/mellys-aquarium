"""reef_density_probe.py - REEF-05 step 2: measured per-band density baseline.

The reef story asks for per-band numbers before any replacement: silhouette
coverage of the band, the widest uncovered stretch (a hole the eye reads as a
missing clump), and a repeated-silhouette count of zero. This probe measures
those from the layer builder itself (not from a rendered preview), so the numbers
describe the geometry the game actually gets.

Metrics per band (output px, 1280x720 staging):
  cover_frac   share of columns whose silhouette has any solid pixel
  max_gap_px   widest run of columns with no solid reef
  sand_cover   share of columns where the band has material in the 24 rows above
               the sand's own top edge in that column (the "silhouette coverage of
               the sand line" the story asks for). The sand edge comes from the
               shipped sand_floor.png, so this is measured against the real floor,
               not a guessed row: the floor's top varies by column.
  sand_gap_px  widest run of columns with no band material above the sand edge -
               bare sand meeting open water, the defect this metric exists for
  near_min     the weakest NEIGHBOUR pair's horizontal overlap, as a share of the
               narrower partner (neighbours = the next element to the right whose
               vertical range overlaps this one's by >= 30%). The story's
               "minimum overlap between neighbours": clumps that merely touch read
               as separate props, not one reef.
  near_gaps    neighbour pairs whose silhouettes do not touch at all
  near_seams   pairs that come within 8 px without touching - the accidental
               seam class (a deliberate channel between reef forms is wider)
  near_weakest where that weakest pair sits, in screen x
  elements     objects placed in the band
  repeats      pairs of elements whose normalised silhouettes match at IoU >= 0.90
               (the law is "no band may contain two objects with the same
               silhouette"; the threshold is calibrated, see CLONE_IOU)
  suspect      pairs at 0.80..0.90 - same outline family, different genus or
               individual; listed for the eye, not counted as clones

CANDIDATE MODE (REEF-06 gate, transplanted from the feat/fish-integrity-milestone
lineage 2026-11-21 - see CANDIDATE LAWS below):
       python reef_density_probe.py --candidate DIR [--report r.json]
                                    [--expect-fail C1,C2]
       python reef_density_probe.py --selftest
Default mode (used by check_all's `reef-density` stage) is unchanged.
--candidate judges the BYTES of any layer set - a composed-scene directory or
images/scenery itself - from PNGs + manifest only, and never touches the
baseline path. Exit 0 iff every measurable candidate law passes (NO-VERDICT
blocks too); --expect-fail inverts the verdict for negative-control testing.
The C3 shadow sub-verdict is a real PASS/FAIL since the 2026-11-24 bimodal-sand
redesign (orchestrator go; supersedes the 2026-11-23 OPEN parking, which existed
only because the row-p80 sunlit premise was non-adjudicable on post-06c art).
The pool/shadow verdict split still reports per-half verdicts; C3 FAILs if either
half convicts. See the C3 calibration addendum.

Usage: python reef_density_probe.py [--write-baseline]
Exit 0 iff the baseline laws hold: no repeated silhouettes, and cover/gap/sand-line
coverage within the recorded baseline (a gap may improve; it may not regress).
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
# Judge the SHIPPED scene by default: the photo lobe hero is an unpromoted candidate
# (REEF_LOBE=1), so the shipped bytes are the REEF_LOBE=0 build. An experiment can
# still override the lever explicitly.
os.environ.setdefault('REEF_LOBE', '0')
import build_scene as BS  # noqa: E402

BANDS = [('bg_reef', BS.build_bg), ('mid_reef', BS.build_mid),
         ('fg_left', BS.build_fg_l), ('fg_right', BS.build_fg_r)]
BASE_PATH = os.path.join(HERE, 'reef_density_baseline.json')
# Calibration (2026-11-16): the shipped mid band had two Pocillopora clumps at 0.91
# that read as the same object; a lobe coral and a finger coral sit at 0.84 and
# read as different animals, because this normalised-outline metric is dominated
# by the body ellipse. So 0.90 is the clone line and 0.80..0.90 is the eye queue.
CLONE_IOU = 0.90
SUSPECT_IOU = 0.80
GRID = 64


SCENE = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'images', 'scenery'))


def _max_false_run(arr):
    """Widest contiguous run of False values in a 1D boolean array."""
    if len(arr) == 0:
        return 0
    edges = np.flatnonzero(np.concatenate(([True], np.asarray(arr, dtype=bool), [True])))
    return int((np.diff(edges) - 1).max())


def sand_top():
    """First opaque row of the shipped sand per column (screen rows), or None.

    The floor asset starts at manifest y (532); its own top edge wanders by
    column, which is why "the sand line" has to be read from the floor rather
    than assumed to be one row.
    """
    from PIL import Image
    path = os.path.join(SCENE, 'sand_floor.png')
    man = os.path.join(SCENE, 'manifest.json')
    if not (os.path.exists(path) and os.path.exists(man)):
        return None
    y0 = json.load(open(man))['layers']['sand_floor']['y']
    a = np.asarray(Image.open(path).convert('RGBA'))[..., 3] > 128
    has = a.any(axis=0)
    return np.where(has, y0 + np.argmax(a, axis=0), -1).astype(np.int32)


def sand_line_cover(lay, top, window=24):
    """Band material in the `window` rows above the sand edge, per column."""
    if top is None:
        return None, None
    A = lay.A.reshape(lay.h, lay.ss, lay.w, lay.ss).mean(axis=(1, 3))   # output res
    h, w = A.shape
    solid = A > 0.5
    covered = np.zeros(w, bool)
    n_top = min(w, len(top))
    if n_top > 0:
        t = top[:n_top]
        r1 = np.minimum(h, t - lay.oy)          # band row of the sand edge
        r0 = np.maximum(0, r1 - window)
        valid = (t >= 0) & (r1 > r0)
        if valid.any():
            cs = np.vstack([np.zeros((1, w), np.int32), np.cumsum(solid, axis=0, dtype=np.int32)])
            idx = np.nonzero(valid)[0]
            covered[idx] = cs[r1[idx], idx] > cs[r0[idx], idx]
    span = np.nonzero(solid.any(axis=0))[0]
    if not len(span):
        return None, None
    seg = covered[span.min():span.max() + 1]
    frac = float(seg.mean())
    return round(frac, 4), float(_max_false_run(seg))


MIN_CLUMP_H = 40   # props below this (sponges, urchins) live in gaps by design
SEAM_PX = 8        # closer than this without touching = an accidental seam
NEAR_PX = 24       # 8..24 px = a broken chain; > 24 may be a deliberate channel


def placed_mask(it, lay):
    """The element's silhouette stamped on a band-sized canvas (output px)."""
    from PIL import Image
    m = it['mask']
    if m is None or m.size == 0:
        return None
    w = max(1, int(round(it['w']))); h = max(1, int(round(it['h'])))
    small = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w, h), Image.NEAREST)) > 127
    out = np.zeros((lay.h, lay.w), bool)
    x0 = int(round(it['x'] - lay.ox)); y0 = int(round(it['y'] - lay.oy))
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    ww = min(small.shape[1] - sx0, lay.w - dx0); hh = min(small.shape[0] - sy0, lay.h - dy0)
    if ww > 0 and hh > 0:
        out[dy0:dy0 + hh, dx0:dx0 + ww] = small[sy0:sy0 + hh, sx0:sx0 + ww]
    return out


def _cityblock_dt(inv):
    """Cityblock distance transform (scipy renamed the kwarg: distances='taxicab'
    -> distance='cityblock'); both names are accepted."""
    from scipy import ndimage
    try:
        return ndimage.distance_transform_cdt(inv, distance='cityblock')
    except TypeError:
        return ndimage.distance_transform_cdt(inv, distances='taxicab')


def neighbour_overlap(lay):
    """How closely every reef mass meets its neighbours (the story's overlap law).

    Per ELEMENT, the best contact with any vertically-overlapping neighbour:
      0            the silhouettes intersect -> healthy
      0..SEAM_PX   they come within 8 px without touching -> accidental seam
      ..NEAR_PX    within 24 px -> near-miss, reads as a broken chain
      > NEAR_PX    isolated -- may be deliberate (the far band is built with
                   gap segments), so it is reported, not failed
    Props shorter than MIN_CLUMP_H are skipped (a sponge in a gap is detail), and
    empty masks are the transparent placeholders the photo heroes are baked over.
    """
    from scipy import ndimage
    masses = [it for it in sorted(lay.items, key=lambda it: it['x'])
              if it['h'] >= MIN_CLUMP_H and it['mask'] is not None and it['mask'].any()]
    masks = [placed_mask(it, lay) for it in masses]
    reach = [None] * len(masses)          # px gap to the nearest neighbour (0 = touch)
    for i, a in enumerate(masses):
        ma = masks[i]
        if ma is None or not ma.any():
            continue
        # cityblock distance of every pixel to the nearest ma pixel. binary_dilation
        # (cross stencil) x d == "within cityblock distance d", so dt[mb].min() is the
        # first dilation hit - one transform per element instead of up to 40 full-canvas
        # dilations per PAIR (same numbers; 2026-11-20 speed pass, A/B verified).
        dt = _cityblock_dt(~ma)
        best = None
        for j in range(len(masses)):
            if j == i:
                continue
            b, mb = masses[j], masks[j]
            if mb is None or not mb.any():
                continue
            if min(a['y'] + a['h'], b['y'] + b['h']) - max(a['y'], b['y']) <= 0:
                continue                  # different row
            d = int(dt[mb].min())
            if d == 0:
                best = 0; break           # silhouettes intersect
            if d <= 40:
                best = d if best is None else min(best, d)
        reach[i] = best
    seams = [i for i, r in enumerate(reach) if r is not None and 0 < r <= SEAM_PX]
    nearmiss = [i for i, r in enumerate(reach) if r is not None and SEAM_PX < r <= NEAR_PX]
    isolated = [i for i, r in enumerate(reach) if r is None or r > NEAR_PX]
    if not masses:
        return dict(near_min=None, near_seams=0, near_nearmiss=0, near_isolated=0,
                    near_pairs=0, near_weakest=None, near_seam_at=[], near_islands=[])
    return dict(near_seams=len(seams), near_nearmiss=len(nearmiss), near_isolated=len(isolated),
                near_pairs=len(masses),
                near_min=round(float(min((r for r in reach if r is not None), default=-1)), 1),
                near_weakest=int(masses[seams[0]]['x']) if seams else None,
                near_seam_at=[int(masses[i]['x']) for i in seams][:8],
                near_islands=[int(masses[i]['x']) for i in isolated][:8])


def silhouette(mask):
    """Normalised 64x64 silhouette of one element (aspect kept, centred)."""
    from PIL import Image
    ys, xs = np.nonzero(mask)
    if len(ys) < 20:
        return None
    m = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = m.shape
    s = GRID / max(h, w)
    im = Image.fromarray((m * 255).astype(np.uint8)).resize(
        (max(1, int(round(w * s))), max(1, int(round(h * s)))), Image.NEAREST)
    a = np.zeros((GRID, GRID), bool)
    oy, ox = (GRID - im.height) // 2, (GRID - im.width) // 2
    a[oy:oy + im.height, ox:ox + im.width] = np.asarray(im) > 127
    return a


def measure(lay, top=None):
    A = lay.A
    solid = A > 0.5
    cols = solid.any(axis=0)
    # Measure inside the band's OWN span. A band narrower than the frame (mid is
    # 1003 px wide) otherwise counts all the columns it can never cover as a gap:
    # that read "max gap 240 px" for what is really its right edge at x=1040.
    span = np.nonzero(cols)[0]
    cover = float(cols[span.min():span.max() + 1].mean()) if len(span) else 0.0
    cols = cols[span.min():span.max() + 1] if len(span) else cols
    # column runs are in layer px; convert to output px
    max_gap = _max_false_run(cols) / lay.ss
    shapes = [silhouette(it['mask']) for it in lay.items]
    shapes = [s for s in shapes if s is not None]
    repeats, suspect, worst = 0, 0, 0.0
    if len(shapes) >= 2:
        S = np.stack(shapes).reshape(len(shapes), -1).astype(np.float64)
        inter = S @ S.T
        areas = S.sum(axis=1)
        union = areas[:, None] + areas[None, :] - inter
        iu = np.triu_indices(len(shapes), 1)
        u = union[iu]
        ious = np.where(u > 0, inter[iu] / np.where(u > 0, u, 1.0), 0.0)
        worst = float(ious.max())
        repeats = int((ious >= CLONE_IOU).sum())
        suspect = int(((ious >= SUSPECT_IOU) & (ious < CLONE_IOU)).sum())
    scover, sgap = sand_line_cover(lay, top)
    near = neighbour_overlap(lay)
    return dict(cover_frac=round(cover, 4), max_gap_px=round(max_gap, 1),
                sand_cover=scover, sand_gap_px=sgap,
                near_min=near['near_min'], near_nearmiss=near['near_nearmiss'],
                near_isolated=near['near_isolated'],
                near_seams=near['near_seams'], near_pairs=near['near_pairs'],
                near_weakest=near['near_weakest'], near_seam_at=near['near_seam_at'],
                near_islands=near.get('near_islands', []),
                elements=len(lay.items), repeats=repeats, suspect=suspect,
                worst_pair_iou=round(worst, 3))


# ======================================================================
# CANDIDATE MODE (REEF-06, 2026-11-17) - judge the BYTES of any layer set
# ======================================================================
# REEF-06 replaces the collage with ONE composed 3D scene exported as the
# same layer-PNG + manifest format. This mode judges a candidate directory
# (or images/scenery itself) from its PNGs + manifest only - no builder, no
# filenames - so the orchestrator can verify a composition without trusting
# the composer. Laws (every one measured, none vacuous by construction):
#
#   C1 REPEATED SILHOUETTES per band: bodies are segmented from the band's
#      visible alpha (skyline bumps split at valleys), their silhouettes are
#      normalised with ASPECT PRESERVED (scale+translation invariant, the
#      reef_density_probe.silhouette normalisation), and compared pairwise.
#      FAIL on any non-adjacent pair at IoU >= CLONE_IOU_PIX, or on any
#      >= FAMILY_IOU_PIX cluster with >= 3 members (the "same boulder four
#      times across the frame" class). Adjacent/near bump pairs are excluded:
#      over-segmenting one wide object would otherwise fake a repeat.
#      (The default-mode `repeats` metric compares TRUE per-object masks from
#      the builder; this one compares what the eye sees in the composed band
#      and is the law that must hold for candidates. On the shipped bytes
#      builder-mode reports 0 clones while the visible-silhouette law still
#      fires - the clone FIX was parameter-level, the family repeats are not.)
#
#   C2 DEPTH ORDER / REAL OCCLUSION: z classes come from the manifest draw
#      order (layers side by side share a class); the far->near sequence must
#      show front classes covering the BODY (above the per-column foot line,
#      i.e. not just the base skirt) of the class behind them. FAIL if any
#      far->near pair covers less than DEEP_MIN of that upper body, or if
#      more than ZERO_PARTNER_MAX of the bodies have no occlusion partner.
#      Measured on the shipped scene: far->mid = 0.032 (mid covers only the
#      far ridge's feet - every band stands on the same sand line), mid->fg
#      = 0.193. That is exactly the REEF-06 "no reef wall receding" defect.
#
#   C3 CONTACT FOOTPRINT (complements floor_gate, which owns the bottom-edge
#      / alpha-cliff laws): on the static runtime composite, TWO halves:
#      POOL (unchanged): every body base with visible sand below it must show a
#      contact pool (>= POOL_DIN luma dip below the row p80 within 24 rows of the
#      base) at >= POOL_MIN of measurable columns. Far-band bases are excluded
#      (the runtime bakes contact shadow from the mid/fg occupancy only - floor
#      law, documented). Coverage guard: if < BASE_COVER_MIN of the body-base
#      columns that HAVE visible sand below them are measurable, C3 is
#      NO-VERDICT (2026-11-23: the denominator used to be ALL base columns -
#      see the dated addendum below for why that structurally no-verified on
#      grounded art).
#      SHADOW (recalibrated 2026-11-24, bimodal-sand redesign - the row-p80
#      "sunlit level" premise was FALSE for post-06c shaft-cloud art, see the
#      dated addendum): the p80 flag stays, but a flag alone no longer convicts.
#      A defect is a GRAIN-FREE dark patch: >= SHADOW_CONVICT_PX px of shadow-flag
#      sand whose local 5x5 grain spread (max-min of visible sand luma) is below
#      SHADOW_FLAT_MAX, downstream of NO body - the zone spans ALL reef classes,
#      because the composed art bakes shadows from every depth (measured: the deep
#      residual cores sit 6-27 px from bg_reef feet, 50-95 px from mid/fg).
#      Rationale: shading painted INTO the floor keeps the floor's baked grain
#      (shafts, caustics, soft clouds all spread >= ~8 luma over 5x5); flat pasted
#      content is the one population that is both dark and textureless. The floor's
#      own texture pockets cluster <= 40 px grain-free. Broad soft shade and uniform
#      global darkening therefore never convict the shadow half (the POOL half owns
#      global tone); a real dark blob pasted on open sand always does. A conviction
#      on either half is C3 FAIL (the 2026-11-23 OPEN parking is retired; per-half
#      verdicts remain reported separately).
#
# All three laws are measured from the visible bytes alone (layer PNGs +
# manifest) - what the eye sees and what the REEF-06 exporter guarantees -
# with no object-placement sidecar assumed or trusted. --report writes per-law
# metrics and the failing bodies (clone pairs/clusters, zero-occlusion-partner
# bodies, orphan shadow components and missing pool columns) as JSON.
#
# Calibration (measured on the shipped images/scenery bytes, 2026-11-17,
# re-measured through the final selftest-fixed code path):
#   C1: bg_reef family clusters of 4 (feet at x 43/714/944/1252) and 3
#       (x 311/755/1207); mid_reef cluster of 3 (x 356-398/492-533/730-760);
#       worst non-adjacent pair IoU 0.889 -> FAIL (required negative control,
#       the repeated green boulders).   C2: far->mid deep 0.0324 -> FAIL.
#   C3: 1.000 of strong-shadow px within the caster tolerance, 0 orphan
#       components, and 0.943 of measurable base columns pooled (coverage
#       0.484) - PASS.
# `--selftest` builds synthetic 480x270 scenes (a passing composed one, a failing
# flat collage, a pasted-blob scene and a uniformly darkened one) and asserts both
# directions of every half of every law.
#
# CALIBRATION ADDENDUM - coverage guard re-pinned to POST-06c BYTES
# (REEF05R TOOLING measurement run, 2026-11-23, images/scenery @ 35566f1-era
# promoted bytes = REEF-06e-P sandC3 + 06c wall; eras extracted from git and
# re-measured through this same code path; numbers reproduce the 11-23
# baseline report before the guard change):
#   * The pre-06c denominator (ALL mid/fg base columns) structurally
#     NO-VERDICTS grounded art: on shipped 06e-P bytes 930 of 1167 base
#     columns cannot have a pool below them BY CONSTRUCTION - 266 have their
#     body base at the frame bottom, 398 have the neighbouring body covering
#     the remaining sand (the CC0 boulders are buried to hide the seam; base
#     row p50 = 713 of 720). Measured coverage was 0.203 < 0.25 -> NO-VERDICT.
#   * New denominator: base columns with VISIBLE sand below the base (the
#     population the law text has always adjudicated). Measured: shipped
#     06e-P 0.390 (196/503); v0.25.27-era bytes 0.610 (619/1014) - the era
#     whose recorded coverage was 0.484 under the old denominator; pre-06d
#     identical (layers unchanged in the span); composed selftest fixture
#     1.000 (111/111); collage negative control 1.000 (324/324, pool 0.0 ->
#     still FAILs). BASE_COVER_MIN 0.25 HOLDS: every honest set measured
#     >= 0.390, an unadjudicable set trends to 0.
#   * Sentinel bug fixed alongside: the -99.0 no-reference filler in `dip` is
#     finite, so pool windows counted sentinel rows as measurements - columns
#     with only no-reference rows entered `measurable` and were then reported
#     un-pooled. Corrected, shipped pooled_frac is 1.000 (196/196), not the
#     sentinel-polluted 0.827; v0.25.27-era 0.985 across its 619 measurable
#     columns - the 11-17 note recorded 0.943, which does not reproduce
#     exactly because the static composite also rides the builder's water
#     backdrop, itself evolved since).
#   * SHADOW HALF, PARKED OPEN BY RULING (2026-11-23): on 06e-P bytes
#     shadow_with_body_frac = 0.141 (era bytes: 1.000). 12 strong components;
#     5 within the caster tolerance, 7 with min caster distance 34.5-95.0 px -
#     the broad soft shaft-cloud shading baked INTO the promoted floor PNG
#     itself (the deep-shade population the REEF-06c-DAY art verdict
#     approved). The documented builder contact field explains none of it
#     (dip-vs-field corr 0.035); a local horizontal-max reference tested
#     worse (58k strong px, hb 0.099). ORCHESTRATOR RULING 2026-11-23
#     (REEF05R lane P review): VERDICT SPLIT implemented - top-level C3
#     verdict is driven by the POOL half (the half that honestly adjudicates
#     on post-06c bytes); the shadow half carries its own sub-verdict and
#     parks as OPEN when it convicts while the pool half is clean (promoted
#     art's broad soft-shade class - the law's uniform-sunlit-sand premise is
#     FALSE for 06c/06e-P bytes, so the conviction is not evidence of a
#     defect). OPEN is informational, NEVER green: shadow numbers and the
#     reason print on every run and land in the report JSON; a shadow
#     conviction on a scene whose pool half also fails stays FAIL (collage
#     class - selftest proves both directions). On shipped 06e-P bytes:
#     pool PASS (pooled 1.000), shadow OPEN (hb 0.141, 10 orphan components,
#     35,801 px). The shadow half's sunlit-level redesign for bimodal sand is
#     its own future law slice needing explicit orchestrator go; the quantified
#     options in tools/webgl/shots/REEF05R-tooling-report.md are the starting
#     evidence. Do not re-tune it silently.
#   * SHADOW HALF RECALIBRATED - SUPERSEDES THE PARKING ABOVE (orchestrator go,
#     lane "shadow-half redesign", 2026-11-24). Measured before the change, row-p80
#     law: shipped 06e-P shadow 36,664 px / hb 0.141 / 10 convicted; REEF-07 S2
#     candidate floor 44,340 px / hb 0.127 / 6 convicted (pool half PASS on both).
#     Root cause, quantified: the shaft-cloud columns centre at x ~290/508/577/691
#     in the sand band; removing the shaft-lit columns drops the row-p80 baseline
#     by a MEDIAN OF 37 LUMA (p90 48) - the row is not bimodal with a separable
#     bright mode, it carries a smooth horizontal luminance gradient, so NO single
#     row-wide percentile places the sunlit level (p50 flags 2.3k-6.2k px, p80
#     36.7k-44.3k, p95 51k-57k; at p80, 58-68% of visible sand convicts). The
#     2026-11-23 "local horizontal-max reference" test failed for exactly this
#     reason (a max window reaches INTO the shaft light). New law (in _cand_c3,
#     pool half untouched): the p80 flag remains the dark-candidate detector, but
#     conviction requires GRAIN-FREE dark content: shadow-flag px whose 5x5 local
#     visible-sand luma spread < SHADOW_FLAT_MAX, clustered outside the dilated
#     zone of ALL reef classes (composed art bakes every depth's shadows; the deep
#     residual cores measured 6-27 px from bg_reef feet, 50-95 px from mid/fg),
#     in components >= SHADOW_CONVICT_PX px. Physical basis: shading integrated
#     into the floor keeps the floor's baked grain; flat-and-dark is the signature
#     of content the floor did not paint. Measured grain-free out-of-zone clusters
#     on approved art: <= 40 px (shipped), 1 px (S2) - versus 4,927 px for a
#     120x52 luma-70 blob pasted at (562,662). Re-measured through the new path:
#     shipped 06e-P shadow PASS (36,664 flag px, 12 comps, hb 0.386, 0 convicted);
#     S2 candidate floor shadow PASS (44,340 px, 7 comps, hb 0.329, 0 convicted);
#     v0.25.27-era bytes PASS (6,217 px, 13 comps, hb 1.000, 0 convicted - real
#     cast-shadow population, pool unchanged at 0.985/0.610); composite selftest
#     fixture shadow PASS; collage still convicted by the POOL half. hb is now a
#     reported metric, no longer the verdict line. Negative controls: in
#     --selftest a pasted dark blob FAILs the shadow half alone (pool clean) and
#     a uniform whole-band darkening does NOT convict the shadow half; on full-
#     scale copies of the shipped bytes a pasted blob FAILs C3 with pool 1.000
#     while uniform x0.75 and x0.55 darkening leave shadow_verdict PASS. C3
#     top-level verdict = AND of the halves (the split's pool dominance was the
#     parking-lot for the broken premise; per-half verdicts stay reported).
#     KNOWN LIMITATION (documented, accepted): the shadow half adjudicates FLAT
#     pasted foreign content; a soft, grain-consistent floating shadow would read
#     as ambience - that class remains under the human art verdict and the pool
#     half, as it has been since 06c.

CLONE_IOU_PIX = 0.90      # hard repeat line (same as builder-mode CLONE_IOU)
FAMILY_IOU_PIX = 0.80     # cluster link line (the probe's documented "eye queue")
SEP_FACTOR = 0.75         # min centre distance, as a share of mean bump width
DEEP_MIN = 0.06           # far->near pair: min share of back upper body covered
ZERO_PARTNER_MAX = 0.50   # max share of bodies with no occlusion partner
SHADOW_DIN = 10.0         # luma below the row's sunlit sand = shadow flag
SHADOW_FLAT_MAX = 8.0     # 5x5 visible-sand spread below this = grain-free (pasted) content;
                          # the floor's own shading keeps grain (2026-11-24 law, see addendum)
SHADOW_CONVICT_PX = 400   # min px for a grain-free dark cluster outside all bodies to convict
                          # (floor texture pockets cluster <= 40 px; calibrated on 06e-P bytes)
POOL_DIN = 6.0            # luma dip required under a body base
POOL_MIN = 0.85           # share of measurable base columns that must pool
BASE_COVER_MIN = 0.25     # of visible-sand base columns measurable, else C3 NO-VERDICT
                          # (band re-derived on post-06c bytes 2026-11-23, see addendum)
SAND_NAMES = ('sand_floor', 'sand')


def _cand_file(d, nm, fn):
    p = os.path.join(d, fn)
    if not os.path.isfile(p) and os.path.abspath(d) != SCENE:
        p = os.path.join(SCENE, fn)      # partial candidate dirs fall back, as in floor_gate
    return p


def _layer_rgba(d, man, nm):
    from PIL import Image as _I
    L = man['layers'][nm]
    a = np.asarray(_I.open(_cand_file(d, nm, L['file'])).convert('RGBA'))
    sc = L.get('scale', 1)
    if sc != 1:                          # stored half-res: drawn 2x
        a = np.asarray(_I.fromarray(a).resize((a.shape[1] * sc, a.shape[0] * sc), _I.BILINEAR))
    return int(L['x']), int(L['y']), a


def _layer_alpha(d, man, nm, W, H):
    x, y, a = _layer_rgba(d, man, nm)
    acc = np.zeros((H, W), np.float32)
    hh, ww = min(a.shape[0], H - y), min(a.shape[1], W - x)
    if hh > 0 and ww > 0:
        acc[y:y + hh, x:x + ww] = a[:hh, :ww, 3].astype(np.float32) / 255
    return acc


def _z_classes(man, W):
    """Far -> near groups of reef layers from the manifest draw order.
    A layer joins the most recent class it does not overlap in x (side-by-side
    foreground frames share a depth class); a layer that overlaps opens a new,
    nearer class. Sand layers are not part of any class."""
    names = [nm for nm in man['layers'] if not any(s in nm.lower() for s in SAND_NAMES)]
    order = [nm for nm in man.get('draw_order', []) if nm in names]
    order += [nm for nm in names if nm not in order]
    if 'draw_order' not in man:
        order = sorted(names, key=lambda nm: man['layers'][nm]['y'])
    classes = []
    for nm in order:
        L = man['layers'][nm]
        x0, x1 = L['x'], L['x'] + L.get('w', 0)
        if classes:
            cx = [man['layers'][m] for m in classes[-1]]
            if all(x1 <= m['x'] or x0 >= m['x'] + m.get('w', 0) for m in cx):
                classes[-1].append(nm); continue
        classes.append([nm])
    return classes


def _skyline(M, H):
    s = np.full(M.shape[1], H, np.int32)
    for c in range(M.shape[1]):
        r = np.nonzero(M[:, c])[0]
        if len(r): s[c] = r[0]
    return s


def _bumps(M, H, min_w, prom):
    """Split a band's visible skyline into bodies at valleys/gaps."""
    from scipy import ndimage
    s = _skyline(M, H)
    cols = np.nonzero(s < H)[0]
    if not len(cols): return []
    segs, start, prev = [], cols[0], cols[0]
    for c in cols[1:]:
        if c - prev > 2: segs.append((start, prev)); start = c
        prev = c
    segs.append((start, prev))
    out = []
    for (a, b) in segs:
        hs = ndimage.uniform_filter1d((H - s[a:b + 1]).astype(float), 5, mode='nearest')
        mins = [i for i in range(1, len(hs) - 1)
                if hs[i] <= hs[i - 1] and hs[i] < hs[i + 1]
                and min(hs[:i].max(), hs[i:].max()) - hs[i] >= prom]
        cut = []
        for m in mins:
            if cut and m - cut[-1] < min_w:
                if hs[m] < hs[cut[-1]]: cut[-1] = m
            else: cut.append(m)
        bounds = [0] + [c + 1 for c in cut] + [len(hs)]
        for i in range(len(bounds) - 1):
            x0, x1 = int(a + bounds[i]), int(a + bounds[i + 1] - 1)
            if x1 - x0 + 1 >= min_w: out.append((x0, x1))
    return out


def _sil_norm(M, x0, x1, minpx):
    """Aspect-preserving 64x64 normalised silhouette of the bump's visible body."""
    from PIL import Image as _I
    sub = M[:, x0:x1 + 1]
    ys, xs = np.nonzero(sub)
    if len(ys) < minpx: return None
    m = sub[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = m.shape; s = GRID / max(h, w)
    im = _I.fromarray((m * 255).astype(np.uint8)).resize(
        (max(1, int(round(w * s))), max(1, int(round(h * s)))), _I.NEAREST)
    a = np.zeros((GRID, GRID), bool)
    oy, ox = (GRID - im.height) // 2, (GRID - im.width) // 2
    a[oy:oy + im.height, ox:ox + im.width] = np.asarray(im) > 127
    return a


def _iou(a, b):
    u = np.logical_or(a, b).sum()
    return float(np.logical_and(a, b).sum() / u) if u else 0.0


def _separable(x0a, x1a, x0b, x1b):
    """Two bumps are comparable only if neither is a neighbour/over-split half."""
    if x0a > x0b:                                   # compare left-to-right
        x0a, x1a, x0b, x1b = x0b, x1b, x0a, x1a
    if x0b - x1a <= 2: return False                 # adjacent / overlapping
    ca, cb = (x0a + x1a) / 2, (x0b + x1b) / 2
    return abs(cb - ca) >= SEP_FACTOR * ((x1a - x0a) + (x1b - x0b)) / 4


def _cand_c1(d, man, classes, W, H):
    from scipy import ndimage
    min_w = max(8, int(round(25 * W / 1280)))
    prom = max(4, int(round(12 * H / 720)))
    minpx = max(80, int(200 * W * H / (1280 * 720)))
    per, fails = {}, []
    for k, cls in enumerate(classes):
        M = np.logical_or.reduce([_layer_alpha(d, man, nm, W, H) > 0.5 for nm in cls])
        shapes = [((x0, x1), sh) for (x0, x1) in _bumps(M, H, min_w, prom)
                  if (sh := _sil_norm(M, x0, x1, minpx)) is not None]
        n = len(shapes)
        pairs = []
        ious = np.zeros((n, n))
        for i in range(n):
            for j in range(i + 1, n):
                (a0, a1), (b0, b1) = shapes[i][0], shapes[j][0]
                if not _separable(a0, a1, b0, b1): continue
                v = _iou(shapes[i][1], shapes[j][1])
                ious[i, j] = ious[j, i] = v
                if v >= CLONE_IOU_PIX:
                    pairs.append([list(shapes[i][0]), list(shapes[j][0]), round(v, 3)])
        par = list(range(n))
        def find(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        for i in range(n):
            for j in range(i + 1, n):
                if ious[i, j] >= FAMILY_IOU_PIX: par[find(i)] = find(j)
        groups = {}
        for i in range(n): groups.setdefault(find(i), []).append(i)
        clusters = [[list(shapes[i][0]) for i in g] for g in groups.values() if len(g) >= 3]
        worst = float(ious.max()) if n > 1 else 0.0
        m = dict(bodies=n, clone_pairs=pairs, clusters=clusters,
                 worst_pair_iou=round(worst, 3))
        per['+'.join(cls)] = m
        if pairs or clusters:
            fails.append('+'.join(cls))
    return dict(verdict='FAIL' if fails else 'PASS', bands=per,
                fail_bands=fails, thresholds=dict(clone=CLONE_IOU_PIX,
                                                 family=FAMILY_IOU_PIX, cluster_min=3)), None


def _body_masks(d, man, classes, W, H):
    return [np.logical_or.reduce([_layer_alpha(d, man, nm, W, H) > 0.5 for nm in cls])
            for cls in classes]


def _cand_c2(d, man, classes, masks, W, H):
    from scipy import ndimage
    min_w = max(8, int(round(25 * W / 1280)))
    prom = max(4, int(round(12 * H / 720)))
    pairs_rep = []
    ok = True
    if len(classes) < 2:
        return dict(verdict='NO-VERDICT', reason='only one reef depth class in the '
                    'manifest; depth ordering between bands cannot be measured'), None
    for i in range(len(classes) - 1):
        back = masks[i]
        front = masks[i + 1]          # the IMMEDIATELY nearer class only: a side
        # frame must not stand in for "the mid ground covers the far ridge" -
        # unioning all nearer classes is what let the flat collage pass (2026-11-17)
        t, b = _skyline(back, H), np.full(W, -1, np.int32)
        for c in range(W):
            r = np.nonzero(back[:, c])[0]
            if len(r): b[c] = r[-1]
        upper = np.zeros((H, W), bool)
        for c in range(W):
            if b[c] < 0: continue
            foot = int(t[c] + 0.6 * (b[c] - t[c]))
            upper[t[c]:foot + 1, c] = True
        ub = back & upper
        deep = float((front & ub).sum() / ub.sum()) if ub.sum() else 0.0
        rep = dict(pair='+'.join(classes[i]) + ' <- ' + '+'.join(classes[i + 1]),
                   deep_cover=round(deep, 4),
                   front_overlap=round(float((front & masks[i]).sum() / max(masks[i].sum(), 1)), 4))
        if ub.sum() == 0:
            rep['note'] = 'back band has no measurable upper body'
        pairs_rep.append(rep)
        if ub.sum() and deep < DEEP_MIN: ok = False
    # per-body occlusion partners
    bodies, zero = 0, []
    for i, cls in enumerate(classes):
        M = masks[i]
        others = np.zeros((H, W), bool)
        for j in range(len(masks)):
            if j != i: others |= masks[j]
        for (x0, x1) in _bumps(M, H, min_w, prom):
            body = np.zeros((H, W), bool); body[:, x0:x1 + 1] = M[:, x0:x1 + 1]
            bodies += 1
            if (body & others).sum() < 60: zero.append(['+'.join(cls), x0, x1])
    zf = round(len(zero) / bodies, 3) if bodies else None
    if zf is not None and zf > ZERO_PARTNER_MAX: ok = False
    return dict(verdict='PASS' if ok else 'FAIL', pairs=pairs_rep,
                bodies=bodies, zero_partner_n=len(zero), zero_partner_frac=zf,
                zero_partner_bodies=zero, deep_min=DEEP_MIN,
                zero_partner_max=ZERO_PARTNER_MAX), pairs_rep


def _cand_composite(d, man, W, H):
    """Static day runtime composite (water + every layer in draw order), day luma."""
    img = BS.water_backdrop(night=False)
    if img.shape[:2] != (H, W):
        u8 = (BS.lin_to_srgb(np.clip(img, 0, 1)) * 255 + 0.5).astype(np.uint8)
        from PIL import Image as _I
        img = BS.srgb_to_lin(np.asarray(_I.fromarray(u8).resize((W, H), _I.LANCZOS))
                             .astype(np.float32) / 255).astype(np.float32)
    order = [nm for nm in man.get('draw_order', []) if nm in man['layers']]
    order += [nm for nm in man['layers'] if nm not in order]
    for nm in order:
        x, y, a = _layer_rgba(d, man, nm)
        BS.over(img, a, x, y)
    LUMA = np.array([0.2126, 0.7152, 0.0722])
    return (BS.lin_to_srgb(np.clip(img, 0, 1)) * 255.0) @ LUMA


def _sand_grain_spread(lum, vis_sand):
    """5x5 max-minus-min luma of VISIBLE sand around every pixel: the floor's own
    baked grain. Shading painted into the grainy floor keeps grain (spread large);
    flat pasted/foreign dark content is grain-free (spread ~0). 2026-11-24 shadow
    half law — see the addendum."""
    import warnings
    H, W = lum.shape
    A = np.where(vis_sand, lum, np.nan).astype(np.float32)
    pad = np.full((H + 4, W + 4), np.nan, np.float32)
    pad[2:H + 2, 2:W + 2] = A
    win = np.lib.stride_tricks.sliding_window_view(pad, (5, 5))[:H, :W]
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)   # all-NaN windows (under bodies)
        return np.nanmax(win, (-1, -2)) - np.nanmin(win, (-1, -2))


def _cand_c3(d, man, classes, masks, W, H):
    from scipy import ndimage
    sand_nm = next((nm for nm in man['layers']
                    if any(s in nm.lower() for s in SAND_NAMES)), None)
    if sand_nm is None:
        return dict(verdict='NO-VERDICT', reason='no sand layer in the candidate set'), None
    sandA = _layer_alpha(d, man, sand_nm, W, H)
    sand = sandA > 0.95
    body_all = np.zeros((H, W), bool)
    for M in masks: body_all |= M
    vis_sand = sand & ~body_all
    lum = _cand_composite(d, man, W, H)
    ref = np.full(H, np.nan)
    for r in range(H):
        v = lum[r][vis_sand[r]]
        if len(v) >= max(40, int(60 * W / 1280)): ref[r] = np.percentile(v, 80)
    if not np.isfinite(ref).any():
        return dict(verdict='NO-VERDICT', reason='no visible-sand population to '
                    'reference (every sand pixel is covered by a body)'), None
    dip = np.where(np.isfinite(ref)[:, None], ref[:, None] - lum, -99.0)
    # casters (POOL half): every class nearer than the far band (the floor law bakes
    # mid/fg contact pools only - unchanged builder-era contract)
    casters = np.logical_or.reduce(masks[1:]) if len(masks) > 1 else masks[0]
    tol = max(12, int(round(24 * min(W, H) / 720)))
    # SHADOW half (recalibrated 2026-11-24, addendum above): the row-p80 flag stays,
    # but it no longer convicts band-wide - post-06c shaft-cloud shading is a smooth
    # gradient painted INTO grainy floor texture (measured: removing the shaft-lit
    # columns drops row p80 by a median 37 luma; NO row percentile places a sunlit
    # level). Conviction moves to the two-component model: dark (p80 flag) AND
    # GRAIN-FREE (5x5 sand spread < SHADOW_FLAT_MAX) = flat pasted content the floor
    # did not paint, at cast-shadow scale (>= SHADOW_CONVICT_PX px; the floor's own
    # texture pockets cluster <= 40 px flat) and unexplained by any body (the zone
    # spans ALL reef classes - composed art bakes shadows from every depth: deep
    # residual cores sit 6-27 px off bg_reef feet, 50-95 px off mid/fg).
    all_bodies = np.logical_or.reduce(masks)
    ashift = np.roll(np.roll(all_bodies, -4, axis=0), 3, axis=1)   # rig light: +x, slightly up
    zone = ndimage.binary_dilation(ashift, iterations=tol)
    shadow = vis_sand & np.isfinite(ref)[:, None] & (dip >= SHADOW_DIN)
    lab, n = ndimage.label(shadow)
    mincomp = max(20, int(60 * W * H / (1280 * 720)))
    comps = [i + 1 for i in range(n)
             if (lab == i + 1).sum() >= mincomp] if n else []
    strong = np.isin(lab, comps) if comps else np.zeros_like(shadow)
    hb = float((strong & zone).sum() / strong.sum()) if strong.sum() else None   # reported metric
    spread = _sand_grain_spread(lum, vis_sand)
    convpx = max(50, int(round(SHADOW_CONVICT_PX * W * H / (1280 * 720))))
    defect = shadow & ~zone & (spread < SHADOW_FLAT_MAX)
    dlab, dn = ndimage.label(defect, structure=np.ones((3, 3), bool))
    orphans = []
    for i in range(1, dn + 1):
        comp = dlab == i
        if comp.sum() >= convpx:
            ys, xs = np.nonzero(comp)
            orphans.append(dict(px=int(comp.sum()), x=[int(xs.min()), int(xs.max())],
                                y=[int(ys.min()), int(ys.max())]))
    base = np.full(W, -1, np.int32)
    for c in range(W):
        r = np.nonzero(casters[:, c] & sand[:, c])[0]
        if len(r) and r[0] >= 0: base[c] = r[-1]
    base_cols = int((base >= 0).sum())
    meas, pooled, sand_cols = 0, 0, 0
    miss = []
    for c in np.nonzero(base >= 0)[0]:
        # 2026-11-23 (REEF05R tooling, calibration addendum above): count only
        # columns that HAVE visible sand below the base (grounded CC0 boulders
        # bury their skirts - a base at the frame bottom has nowhere to pool),
        # and only rows whose row carries a sunlit reference (the -99.0 filler
        # in `dip` is finite; filtering on isfinite(dip) never excluded them).
        vis = [r for r in range(base[c] + 1, min(H, base[c] + 25)) if vis_sand[r, c]]
        if not vis:
            continue
        sand_cols += 1
        win = [dip[r, c] for r in vis if np.isfinite(ref[r])]
        if len(win) < 4: continue
        meas += 1
        if max(win) >= POOL_DIN: pooled += 1
        elif len(miss) < 12: miss.append(int(c))
    cov = meas / sand_cols if sand_cols else 0.0
    rep = dict(verdict='PASS', sand_layer=sand_nm,
               shadow_px=int(strong.sum()), shadow_components=len(comps),
               shadow_with_body_frac=None if hb is None else round(hb, 3),
               orphan_components=orphans,
               base_cols=base_cols, sand_visible_cols=sand_cols,
               measurable_cols=meas, coverage=round(cov, 3),
               pooled_frac=None if meas == 0 else round(pooled / meas, 3),
               pooled_missing_x=miss, pool_verdict=None, shadow_verdict=None,
               thresholds=dict(shadow_din=SHADOW_DIN, pool_din=POOL_DIN,
                               pool_min=POOL_MIN, tol_px=tol,
                               shadow_flat_max=SHADOW_FLAT_MAX, shadow_convict_px=convpx))
    if cov < BASE_COVER_MIN:
        rep['verdict'] = rep['pool_verdict'] = rep['shadow_verdict'] = 'NO-VERDICT'
        rep['reason'] = ('only %.0f%% of the body-base columns with visible sand below '
                         'them are measurable; contact pools cannot be adjudicated honestly'
                         % (100 * cov))
        return rep, None
    # PER-HALF VERDICTS (split reporting kept from the 2026-11-23 ruling; its OPEN
    # parking is RETIRED by the 2026-11-24 shadow recalibration - the parking existed
    # only because the row-p80 premise made the shadow half non-adjudicable on
    # post-06c art. With the local sunlit reference the half verdicts for real, so a
    # shadow conviction is a hard FAIL even on a pool-clean scene and the top-level
    # C3 verdict is the AND of the halves again (selftest: blob scene = shadow FAIL
    # with pool PASS -> C3 FAIL; collage = pool FAIL -> C3 FAIL).
    pf = pooled / meas if meas else 0.0
    rep['pool_verdict'] = 'PASS' if pf >= POOL_MIN else 'FAIL'
    convicted = bool(orphans)      # comps >= convpx with < 90% px downstream of a body
    if not convicted:
        rep['shadow_verdict'] = 'PASS'
    else:
        rep['shadow_verdict'] = 'FAIL'
        rep['shadow_fail_reason'] = (
            'shadow half FAIL: %d strong-shadow component(s) of >= %d px with < 90%% of '
            'their pixels downstream of ANY reef body (hb %.3f of all strong-shadow px '
            'in the zone) - dark sand no body explains (defect class: floating/baked-in '
            'shadow on open sand, cast-shadow scale).'
            % (len(orphans), convpx, hb if hb is not None else -1.0))
    rep['verdict'] = ('FAIL' if 'FAIL' in (rep['pool_verdict'], rep['shadow_verdict'])
                      else 'PASS')
    return rep, None


def run_candidate(d, report=None, expect_fail=None):
    man_path = os.path.join(d, 'manifest.json')
    if not os.path.isfile(man_path):
        print('NO-VERDICT: no manifest.json in %s (the candidate set must ship one; '
              'production manifest NOT substituted - placements must be the candidate\'s own)' % d)
        return 1
    man = json.load(open(man_path, encoding='utf-8'))
    W, H = man.get('screen', [1280, 720]); W, H = int(W), int(H)
    classes = _z_classes(man, W)
    masks = _body_masks(d, man, classes, W, H)
    print('candidate dir ', d)
    print('depth classes (far -> near):', ' | '.join('+'.join(c) for c in classes))
    l1, _ = _cand_c1(d, man, classes, W, H)
    l2, _ = _cand_c2(d, man, classes, masks, W, H)
    l3, _ = _cand_c3(d, man, classes, masks, W, H)
    laws = {'C1': l1, 'C2': l2, 'C3': l3}
    out = {'mode': 'candidate', 'dir': d, 'screen': [W, H],
           'depth_classes': classes, 'laws': laws,
           'failures': [k for k, v in laws.items() if v['verdict'] == 'FAIL'],
           'shadow_open': [k for k, v in laws.items() if v.get('shadow_verdict') == 'OPEN'],
           'no_verdict': [k for k, v in laws.items() if v['verdict'] == 'NO-VERDICT']}
    for k, short, what in (('C1', 'silhouettes', 'repeated silhouettes'),
                           ('C2', 'occlusion', 'depth-order/occlusion'),
                           ('C3', 'contact', 'contact footprint')):
        v = laws[k]['verdict']
        extra = ''
        if k == 'C1' and v == 'FAIL':
            extra = ' clusters/pairs in: ' + ', '.join(laws[k]['fail_bands'])
        if k == 'C2' and 'pairs' in laws[k]:
            extra = ' deep cover ' + ', '.join(
                '%s=%.3f' % (p['pair'], p['deep_cover']) for p in laws[k]['pairs'])
        if k == 'C3' and laws[k].get('pool_verdict'):
            extra += ' | pool %s (pooled %s), shadow %s (hb %s, %d orphan component%s)' % (
                laws[k]['pool_verdict'], laws[k]['pooled_frac'],
                laws[k]['shadow_verdict'], laws[k]['shadow_with_body_frac'],
                len(laws[k]['orphan_components']),
                's' if len(laws[k]['orphan_components']) != 1 else '')
        print('%-6s %-10s %s%s' % (k, v, what, extra))
        if k == 'C3' and laws[k].get('shadow_verdict') == 'OPEN':
            print('       SHADOW OPEN (informational, never green): '
                  + laws[k]['shadow_open_reason'].split(': ', 1)[1])
        if k == 'C3' and laws[k].get('shadow_verdict') == 'FAIL' and 'shadow_fail_reason' in laws[k]:
            print('       ' + laws[k]['shadow_fail_reason'])
    if expect_fail:
        want = [w.strip().upper() for w in expect_fail.split(',')]
        bad = [w for w in want if laws.get(w, {}).get('verdict') != 'FAIL']
        code = 1 if bad else 0
        out['expect_fail'], out['expect_unmet'] = want, bad
        print('EXPECT-FAIL %s -> %s' % (want, 'met' if not bad else 'UNMET: ' + ','.join(bad)))
    else:
        code = 0 if not out['failures'] and not out['no_verdict'] else 1
    if report:
        def npj(o):
            if isinstance(o, (np.bool_,)): return bool(o)
            if isinstance(o, np.generic): return float(o)
            raise TypeError(repr(o))
        json.dump(out, open(report, 'w', encoding='utf-8', newline='\n'),
                  indent=1, default=npj)
        print('report ->', report)
    return code


def selftest():
    """Synthetic composed scene (must pass C1/C2/C3) vs flat collage (must fail
    C1/C2 and C3), both judged through the exact candidate code path."""
    import shutil, tempfile
    from PIL import Image as _I, ImageDraw
    W2, H2 = 480, 270
    root = tempfile.mkdtemp(prefix='reef_cand_selftest_')
    codes = {}
    try:
        def _write(d, layers, sand_rgb, caster_polys):
            """layers: name -> (rgb, [polygon, ...]) in screen coords. Each layer
            PNG is cropped to its own alpha bbox and the manifest carries that
            box, like the real shipped layers - _z_classes reads x/w from the
            manifest, and that is how side-by-side fg frames share a depth class.
            Every polygon is drawn in its OWN polygon() call: passing a nested
            xy list is not merely a misdraw - Pillow's C rasteriser reads the
            point list out of bounds and corrupts the process heap, which then
            aborts (0xc0000374) at an unrelated allocation (found 2026-11-17,
            it made this selftest crash in PIL open and np.percentile)."""
            os.makedirs(d)
            man = {'screen': [W2, H2], 'layers': {}}
            from scipy import ndimage as nd2
            occ = np.zeros((H2, W2), bool)
            for pts in caster_polys:
                im = _I.new('L', (W2, H2), 0)
                ImageDraw.Draw(im).polygon(pts, fill=1)
                occ |= np.asarray(im, bool)
            ss = np.repeat(np.repeat(occ.astype(np.float32), 2, 0), 2, 1)
            dark = np.clip(0.65 * nd2.gaussian_filter(
                np.roll(np.roll(ss, -8, 0), 6, 1), 12) + 0.35 * nd2.gaussian_filter(ss, 6), 0, 0.7)
            dark = np.asarray(_I.fromarray((dark * 255).astype(np.uint8)).resize(
                (W2, H2), _I.BILINEAR)).astype(np.float32) / 255
            sand = sand_rgb * (1 - dark[H2 - sand_rgb.shape[0]:][..., None])
            _I.fromarray(sand.astype(np.uint8)).convert('RGB').save(os.path.join(d, 'sand_floor.png'))
            man['layers']['sand_floor'] = dict(file='sand_floor.png', x=0, y=150, w=W2, h=H2 - 150)
            for nm, (rgb, polys) in layers.items():
                im = _I.new('RGBA', (W2, H2), (0, 0, 0, 0))
                dr = ImageDraw.Draw(im)
                for p in polys:
                    dr.polygon(p, fill=rgb + (255,))
                a = np.asarray(im)[:, :, 3] > 0
                cs = np.nonzero(a.any(axis=0))[0]
                rs = np.nonzero(a.any(axis=1))[0]
                l, r = (int(cs[0]), int(cs[-1]) + 1) if len(cs) else (0, W2)
                t, b = (int(rs[0]), int(rs[-1]) + 1) if len(rs) else (0, H2)
                im.crop((l, t, r, b)).save(os.path.join(d, nm + '.png'))
                man['layers'][nm] = dict(file=nm + '.png', x=l, y=t, w=r - l, h=b - t)
            man['draw_order'] = ['bg_reef', 'sand_floor', 'mid_reef', 'fg_left', 'fg_right']
            json.dump(man, open(os.path.join(d, 'manifest.json'), 'w'), indent=1)
        sandbase = np.zeros((H2 - 150, W2, 3), np.float32)
        sandbase[:] = np.linspace(205, 180, H2 - 150)[:, None, None]
        # (a) composed: distinct shapes, mid covers the ridge body, fg crops the mid, baked pools
        ok_dir = os.path.join(root, 'composed_ok')
        dome = [(60, 155), (120, 108), (200, 108), (260, 155), (260, 195), (60, 195)]
        ridge = [(300, 150), (360, 66), (430, 150), (430, 195), (300, 195)]
        mono = [(150, 85), (235, 85), (235, 205), (150, 205)]
        spike = [(320, 190), (345, 92), (370, 190)]
        wedge = [(0, 270), (0, 118), (175, 118), (175, 270)]
        block = [(390, 100), (480, 100), (480, 270), (390, 270)]
        _write(ok_dir,
               {'bg_reef': ((95, 120, 108), [dome, ridge]),
                'mid_reef': ((70, 105, 95), [mono, spike]),
                'fg_left': ((45, 75, 70), [wedge]),
                'fg_right': ((45, 75, 70), [block])},
               sandbase, [mono, spike, wedge, block])
        codes['composed'] = run_candidate(ok_dir, report=os.path.join(root, 'ok.json'))
        # (b) flat collage: four identical boulders, nothing covering the ridge
        # body, and no baked contact pool under any base (the sticker footprint)
        bad_dir = os.path.join(root, 'collage_fail')
        strip = [(0, 100), (480, 100), (480, 170), (0, 170)]
        dom = lambda cx: [(cx - 40, 170), (cx - 26, 147), (cx + 26, 147), (cx + 40, 170)]
        _write(bad_dir,
               {'bg_reef': ((95, 120, 108), [strip]),
                'mid_reef': ((70, 105, 95), [dom(c) for c in (90, 200, 310, 420)])},
               sandbase, [])
        codes['collage'] = run_candidate(bad_dir, report=os.path.join(root, 'bad.json'))
        # (c) 2026-11-24 shadow-redesign negative controls, both on copies of the
        # PASSING composed fixture's bytes: a deep dark blob pasted on open sand far
        # from every caster must convict the SHADOW half alone (pool stays clean);
        # a uniform whole-band darkening must NOT convict the shadow half (the pool
        # half owns global tone - absolute-luma dips shrink under darkening).
        def _sand_patch(src, dst, fn):
            shutil.copytree(src, dst)
            p = os.path.join(dst, 'sand_floor.png')
            a = np.asarray(_I.open(p).convert('RGB')).astype(np.float32)
            fn(a)
            _I.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(p)

        def _blob(a):    # screen x 236-296, y 236-269: open sand between the mid
            a[86:120, 236:296] = np.minimum(a[86:120, 236:296], 60.0)   # base and bg feet

        def _dim(a):
            a *= 0.55
        blob_dir = os.path.join(root, 'blob_fail')
        _sand_patch(ok_dir, blob_dir, _blob)
        codes['blob'] = run_candidate(blob_dir, report=os.path.join(root, 'blob.json'))
        dark_dir = os.path.join(root, 'uniform_dark')
        _sand_patch(ok_dir, dark_dir, _dim)
        codes['dark'] = run_candidate(dark_dir, report=os.path.join(root, 'dark.json'))
        good = json.load(open(os.path.join(root, 'ok.json'), encoding='utf-8'))['laws']
        badv = json.load(open(os.path.join(root, 'bad.json'), encoding='utf-8'))['laws']
        blobv = json.load(open(os.path.join(root, 'blob.json'), encoding='utf-8'))['laws']
        darkv = json.load(open(os.path.join(root, 'dark.json'), encoding='utf-8'))['laws']
        checks = [
            ('composed C1 pass', good['C1']['verdict'] == 'PASS'),
            ('composed C2 pass', good['C2']['verdict'] == 'PASS'),
            ('composed C3 pass', good['C3']['verdict'] == 'PASS'),
            ('composed C3 pool pass', good['C3'].get('pool_verdict') == 'PASS'),
            ('composed C3 shadow honest (PASS/OPEN per its bytes)',
             good['C3'].get('shadow_verdict') in ('PASS', 'OPEN')),
            ('collage C1 fail', badv['C1']['verdict'] == 'FAIL'),
            ('collage C2 fail', badv['C2']['verdict'] == 'FAIL'),
            ('collage C3 fail', badv['C3']['verdict'] == 'FAIL'),
            ('collage C3 pool fail', badv['C3'].get('pool_verdict') == 'FAIL'),
            ('composed shadow population non-vacuous', good['C3']['shadow_px'] > 0),
            ('blob C3 fail', blobv['C3']['verdict'] == 'FAIL'),
            ('blob C3 shadow fail (pool clean)',
             blobv['C3'].get('shadow_verdict') == 'FAIL' and
             blobv['C3'].get('pool_verdict') == 'PASS'),
            ('blob shadow reason names conviction', 'shadow half FAIL' in
             blobv['C3'].get('shadow_fail_reason', '')),
            ('uniform-dark shadow not convicted',
             darkv['C3'].get('shadow_verdict') != 'FAIL'),
            ('composed exit 0', codes['composed'] == 0),
            ('collage exit 1', codes['collage'] == 1),
            ('blob exit 1', codes['blob'] == 1)]
        bad_ = [n for n, c in checks if not c]
        for n, c in checks: print('  selftest', 'ok  ' if c else 'BAD ', n)
        return 1 if bad_ else 0
    finally:
        shutil.rmtree(root, ignore_errors=True)



def _measure_band_worker(args):
    """Top-level worker for Windows-spawn ProcessPoolExecutor."""
    name, top, reef_lobe = args
    if reef_lobe is not None and os.environ.get('REEF_LOBE') != reef_lobe:
        os.environ['REEF_LOBE'] = reef_lobe
    fn = dict(BANDS)[name]
    return name, measure(fn(), top)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write-baseline', action='store_true')
    ap.add_argument('--candidate', metavar='DIR', default=None,
                    help='judge the bytes of a layer-PNG + manifest set (composed-scene '
                         'candidate, or images/scenery) instead of the builder baseline')
    ap.add_argument('--report', default=None)
    ap.add_argument('--expect-fail', metavar='LAWS', default=None,
                    help='negative control: exit 0 only if ALL of these laws FAIL (e.g. C1,C2)')
    ap.add_argument('--selftest', action='store_true',
                    help='run the synthetic composed/collage fixtures through the candidate path')
    ap.add_argument('-j', '--jobs', type=int, default=len(BANDS),
                    help='parallel worker processes across the 4 reef bands (1 = serial)')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.candidate:
        return run_candidate(a.candidate, a.report, a.expect_fail)
    got = {}
    top = sand_top()
    if top is None:
        print('WARN: no shipped sand_floor/manifest - sand-line coverage skipped')
    jobs = max(1, min(a.jobs, len(BANDS)))
    results = None
    if jobs > 1:
        reef_lobe = os.environ.get('REEF_LOBE', '0')
        tasks = [(name, top, reef_lobe) for name, _ in BANDS]
        try:
            with ProcessPoolExecutor(max_workers=jobs) as ex:
                results = list(ex.map(_measure_band_worker, tasks))
        except (OSError, PermissionError, RuntimeError):
            results = None
    if results is None:
        results = [(name, measure(fn(), top)) for name, fn in BANDS]
    for name, m in results:
        got[name] = m
        print('%-9s cover %.3f  max gap %5.1f px  sand-line %s  worst bare run %s  elements %2d'
              '  clones %d  suspect %d  worst IoU %.2f  seams %d  near-miss %d  isolated %d'
              % (name, m['cover_frac'], m['max_gap_px'],
                 '%.3f' % m['sand_cover'] if m['sand_cover'] is not None else 'n/a',
                 '%5.1f px' % m['sand_gap_px'] if m['sand_gap_px'] is not None else 'n/a',
                 m['elements'], m['repeats'], m['suspect'], m['worst_pair_iou'],
                 m['near_seams'], m['near_nearmiss'], m['near_isolated']))

    fails = [n for n, m in got.items() if m['repeats'] > 0]
    for n in fails:
        print('FAIL %s: %d repeated silhouette pair(s) - the law is zero' % (n, got[n]['repeats']))

    if a.write_baseline:
        json.dump(got, open(BASE_PATH, 'w', encoding='utf-8', newline='\n'), indent=1)
        print('baseline written ->', os.path.relpath(BASE_PATH, HERE))
        return 1 if fails else 0
    if not os.path.exists(BASE_PATH):
        print('no baseline recorded yet (run --write-baseline once)')
        return 1 if fails else 0
    base = json.load(open(BASE_PATH, encoding='utf-8'))
    for n, m in got.items():
        b = base.get(n)
        if not b:
            continue
        if m['cover_frac'] < b['cover_frac'] - 0.005:
            fails.append(n); print('FAIL %s: cover %.3f < baseline %.3f'
                                   % (n, m['cover_frac'], b['cover_frac']))
        if m['max_gap_px'] > b['max_gap_px'] + 4:
            fails.append(n); print('FAIL %s: max gap %.1f px > baseline %.1f px'
                                   % (n, m['max_gap_px'], b['max_gap_px']))
        if b.get('sand_cover') is not None and m.get('sand_cover') is not None:
            if m['sand_cover'] < b['sand_cover'] - 0.005:
                fails.append(n); print('FAIL %s: sand-line cover %.3f < baseline %.3f'
                                       % (n, m['sand_cover'], b['sand_cover']))
            if m['sand_gap_px'] > b['sand_gap_px'] + 4:
                fails.append(n); print('FAIL %s: bare sand run %.1f px > baseline %.1f px'
                                       % (n, m['sand_gap_px'], b['sand_gap_px']))
        if b.get('near_seams') is not None:
            if m['near_seams'] > b['near_seams']:
                fails.append(n); print('FAIL %s: %d accidental seams > baseline %d'
                                       % (n, m['near_seams'], b['near_seams']))
            if m['near_nearmiss'] > b['near_nearmiss']:
                fails.append(n); print('FAIL %s: %d broken-chain near-misses > baseline %d'
                                       % (n, m['near_nearmiss'], b['near_nearmiss']))
    print('reef density: %s' % ('ALL PASS' if not fails else 'FAIL: ' + ', '.join(sorted(set(fails)))))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
