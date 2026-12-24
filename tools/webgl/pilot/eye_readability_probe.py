"""eye_readability_probe.py - FISH-ART-10 Task 1 STANDALONE PILOT PROBE.

Head-on eye-readability checker over the SHIPPED turn2 sheets (images/fish/
turn2_<species>_{r,l}.png, head-on cell). Report-only: wired into NO production
gate (not in fish_gate.py, not in tools/check_all.py), changes NO art, runtime,
or manifest.

THE LAW (reference-law finding, docs/stories/fish-anatomy-and-art.md
FISH-ART-10 "Reference-law finding", measured 2026-11-28):
  An eye must read as an OUTLINE, not by brightness. A legitimately dark eye
  passes: achilles_tang pupil L~18 = 0.43x head pigment with a periocular
  slate annulus L~73 = 1.7x the L~42 head; moorish_idol pupil core L~30-40
  (same class as its black band L~26-56) encircled by a blue-white ring
  L~145-230 = ~3-6x the band. A "eye region brighter than head" test fails
  both - that is the bug this probe must not have. So the probe asserts:
    L1 bright annular edge: the dark disc (pupil candidate) is surrounded by
       a ring/arc of >= max(RING_HEAD x local head luminance,
       RING_DISC x disc luminance) over at least ARC_MIN of the annulus
       (partial or full annulus - the moorish ring merges rearward into the
       white facial stripe, a measured ~half annulus).
    L2 two separable segments + bright gap: in the eye-row band, dark
       columns form >= 2 clusters separated by >=1 bright gap column
       (GAP_HEAD x head luminance). The queen "cyclops/goggles" defect is
       ONE continuous dark band fused across the forehead: one wide cluster,
       no bright column - measured, not tasted.
  A head with no qualifying dark disc at all (eyeless-head read, the flat
  direct-2D cards) fails L1 with reason=no-dark-disc, never a silent green.

HEAD-ON CELL = index 4 of the 5-cell turn2 sheet, cited from the shipped
contract: turn2_bake.py L2/L199 ("5 cells ... yaw 0/22.5/45/67.5/90", poses
appended per cell k) and turn2_check.py G5 (ws[4] "head-on vs broadside");
fish_face_yaw_probe.py COMBINE likewise crops cell 4 labeled "(head-on)".

MEASUREMENT FIXES (FISH-ART-10 law-bug recalibration, measured 2026-11-28;
the OUTLINE LAW above is unchanged - these fix geometry + an 8-bit ceiling):
  BUG 1 (unreachable threshold): max(RING_HEAD*head, RING_DISC*disc) had no
    luminance ceiling - measured spotfin 278.4, yellow_tang 260.8, parrotfish
    254.8, i.e. unsatisfiable by any 8-bit pixel for bright-headed species.
    The requirement is now hard-capped at head + RING_CEIL_K*(255-head).
  BUG 2 (size-unbounded disc search): the old radius ladder went to 0.14 of
    content width and the argmax ring-core score locked onto the largest dark
    mass - queen r=57 anchored at (432,231), the dark blue head BAND above
    the eye, while the real eyes sit at ~(300,290)/(435,290) with yellow-
    orange periocular rings (measured r 35-57 for queen, pacific_blue_tang,
    garibaldi, hawaiian_sergeant, mandarin, parrotfish, saddle_wrasse).
    Candidate radii are now bounded to EYE_R_FRACS of head-on content width
    and among law-passing candidates the SMALLEST (most eye-like) wins.
  BUG 3 (edge-notch anchors, found while re-verifying BUG 2): an outline-law
    PASS can still be a notch on the silhouette boundary rather than anatomy
    (humuhumu measured at (412,175); its mirror-side "eye" was bright, core
    205). Candidate discs must now be >= DISC_FILL_MIN inside the alpha
    silhouette, so a gate can never be greened by the fish's own edge.

SCALE: cells are 21-71 native px wide; the queen ad-hoc probe (the only
existing head-on eye probe, fish_face_yaw_probe.py) measures its eye-line at
6x - same law here: NEAREST x6 upscale before pixel stats so a 2-4 px pupil
still has a measurable core + annulus.

CALIBRATION TARGETS (report honestly; thresholds come from the reference
measurements above, NOT from tuning the fleet green):
  queen_angelfish v4 (fixed fused band) must read PASS; achilles_tang and
  moorish_idol (legitimately dark eyes) must read PASS. Everything else is
  reported as found - FAILs stay FAIL with their numbers.

Species set: the catalog (tools/fish-3d/fish_manifest.json "fish"). Species
without a turn2 sheet are reported "skip" (never PASS): milletseed_butterfly
and pink_maomao are flat-card/direct-2D species whose turn art comes from the
swim card.

Usage:
  python eye_readability_probe.py                 # whole catalog
  python eye_readability_probe.py --species queen_angelfish,achilles_tang
  python eye_readability_probe.py --json PATH
  python eye_readability_probe.py --fleet         # every turn2_*_r.png sheet (FISH-ART-10-E1)
  python eye_readability_probe.py --gate          # fish_gate stage: fleet split must hold
                                                  # EYE_GATE_BASELINE exactly; exit=drift count
  python eye_readability_probe.py --file SHEET.png  # one arbitrary sheet (control path)
--file is a report-only driver: same per-sheet checks, one EYE-PROBE line
per sheet (+ EYE-FLEET summary for --fleet), always exit 0 (the summary line
carries the fail count; no production semantics attached).
Exit 0 iff every measured species passes (skips are not passes); 1 on any FAIL.
The catalog/--species path writes tmp/eye_catalog_probe.json by default (the snapshot LANDMINE
fix, 2026-12-03: a catalog run used to clobber the tracked fleet snapshot with the catalog
schema); only --fleet writes pilot/eye_readability_probe.json. --json overrides either default.
"""
import argparse
import concurrent.futures
import functools
import glob
import json
import os
import sys
import os as _pf_os, sys as _pf_sys
_pf_d = _pf_os.path.dirname(_pf_os.path.abspath(__file__))
while _pf_d != _pf_os.path.dirname(_pf_d) and not _pf_os.path.exists(
        _pf_os.path.join(_pf_d, "tools", "webgl", "pilot", "panel_font.py")):
    _pf_d = _pf_os.path.dirname(_pf_d)          # walk to the repo root, wherever this file sits
_pf_sys.path.insert(0, _pf_os.path.join(_pf_d, "tools", "webgl", "pilot"))
import panel_font  # one legible font resolver; raises instead of drawing unreadably


import numpy as np
from PIL import Image, ImageDraw
from scipy import fft as sp_fft, ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
MANIFEST = os.path.join(ROOT, 'tools', 'fish-3d', 'fish_manifest.json')
# The fleet snapshot every report-only instrument in this lane must read by default. TRACKED, so
# anyone can reproduce the number; see load_fleet().
PUBLISHED_JSON = os.path.join(HERE, 'eye_readability_probe.json')

CELLS = 5            # turn2 contract (turn2_check.py G1)
HEAD_ON_CELL = 4     # yaw-90 cell; citation in the module docstring
# FISH-ART-10-E2f per-species head-on cells (ORCHESTRATOR RULINGS 2026-11-29,
# from the facing scan eye_facing_scan.json + shots/EYE10/headon_adjudicate.png;
# fleet loop ONLY — --file and --species evidence paths keep HEAD_ON_CELL).
# Keys are base species names: the fleet loop strips the trailing '_r' from the
# sheet stem before lookup. Species not listed keep HEAD_ON_CELL = 4.
ADJ_HEAD_ON = {'flame_angel': 3}         # c4 overshoots; face reads at c3
NO_FACE = {'clown_wrasse', 'hawaiian_sergeant', 'milletseed_butterfly', 'pink_maomao', 'pyramid_butterfly', 'spotfin'}  # yaw-arc slivers
# VERIFY-54 C (signed 2026-12-04): these species are recorded NOT JUDGEABLE "with the reason
# printed every run". A shared line was not that instruction: the three are not judgeable for
# three different measured reasons, and a reader cannot act on a reason that is not theirs.
# Each string is a measurement, with the check that re-measures it named.
NO_FACE_REASON = {
    'clown_wrasse': 'no 3D model exists in this tree (0 *.glb match this species; 65 other '
                    'species have one, measured 2026-12-04), so no head-on frame can be filmed '
                    'at any cost - photo-route sheet only',
    'hawaiian_sergeant': 'promoted to direct-2D photo-route sheet (hawaiian_sergeant_photo_wb.png, '
                         '2026-12-24, yaw-capped at 45 deg in faceYawCapDeg) replacing the blurry '
                         'eyeless 3D sculpt - photo-route sheet only',
    'milletseed_butterfly': 'no 3D model exists in this tree (direct-2D photo-route card only, '
                            'yaw-capped at 45 deg in faceYawCapDeg), so no head-on frame can be '
                            'filmed - photo-route sheet only',
    'pink_maomao': 'no 3D model exists in this tree (direct-2D photo-route card only, '
                   'yaw-capped at 45 deg in faceYawCapDeg), so no head-on frame can be '
                   'filmed - photo-route sheet only',
    'pyramid_butterfly': 'no 3D model exists in this tree (0 *.glb match this species; 65 other '
                         'species have one, measured 2026-12-04), so no head-on frame can be '
                         'filmed at any cost - photo-route sheet only',
    'spotfin': 'a 3D model DOES exist and WAS filmed dead-front (VERIFY-54 A, 2026-12-04, run '
               'with the turn-bend pinned off): the front view carries no painted pupil, so the '
               'cell is unjudgeable until the art itself gets an eye - see VERIFY-60',
}
# VERIFY-58 (signed 2026-12-04, A): the puffer keeps its FAIL, and "the record now states the
# measured cause (an eye narrower than the width floor, not fused paint)". The fault CLASS string is
# deliberately untouched - EYE_GATE_BASELINE holds it, and moving a gate string is not this lane's
# word - so the cause travels beside it instead, on every run and in the snapshot.
INSTRUMENT_LIMIT_NOTE = {}
LAW_GAP = {'moorish_idol'}               # eye lives inside the dark band
# A NO_FACE row without a reason is the silent half of a signed instruction, so it is refused at
# import time rather than discovered by a species that prints nothing useful.
_missing = sorted(NO_FACE - set(NO_FACE_REASON))
_extra = sorted(set(NO_FACE_REASON) - NO_FACE)
if _missing or _extra:
    raise SystemExit('NO_FACE / NO_FACE_REASON out of step: missing=%s extra=%s '
                     '(VERIFY-54 C asks for a printed reason per species)' % (_missing, _extra))
# FISH-ART-10-E1 fleet-gate baseline (2026-11-29): the human-verified eye
# defects the fleet gate must NOT block on (E1 ruling: a single-species-
# calibrated pixel probe is not a fleet gate; these ten are verified anchors,
# correct cell + face, awaiting the art lane). Each row = species -> recorded
# fault class (prefix of measure_cell's reason). Same honesty law as
# identity_mark_check.KNOWN_DEFECTS: a row that HEALS (sheet passes) is a gate
# FAIL until the row is removed; a FAIL whose class drifted is a gate FAIL; a
# failing sheet NOT listed is a gate FAIL (new fault). Snapshot: tip after
# E2g, split 7 PASS / 10 FAIL / 3 no-face / 1 law-gap.
# AMENDED 2026-12-01 (VERIFY-37 reformulation): the six bright-head species that
# previously sat here measured OUT-OF-RANGE (above SUNLIT_HEAD_MAX) and are now
# reported-not-judged, so they moved to EYE_OUT_OF_RANGE.
# AMENDED 2026-12-02 (VERIFY-44 checker-aim fix): halo legality
# (bg_in_ring <= RING_BG_MAX = 0.50) + full-law candidate selection over legal
# anchors cleared anthias (was a tail-fin-ray artefact at bg_in_ring 0.528; now
# PASS at interior [237, 75] arc 0.70, 4 segs, bg_in_ring 0.000) and resolved
# stripebelly_puffer onto its interior eye ([417, 151] arc 0.365 L1 PASS, 1 seg
# L2 FAIL -> 'fused band', confirming the 9af887b full-law replay). True
# measured in-domain art lane = 3 species (down from 4); zero art bytes touched.
# AMENDED 2026-12-03 (VERIFY-50): strict halo bound 0.00 shipped; green_chromis moved from the
# cleared PASS column to the registered NO_LEGAL_SPOT column (EYE_NO_LEGAL_SPOT) - rule limit,
# no art bytes touched; the 3 rows above stay the FAIL column.
EYE_GATE_BASELINE = {
    'anthias': 'ring edge',             # 8 px straight-on symmetric c4 after 2026-12-24 turn2 midpoint fix
    'garibaldi_damselfish': 'ring edge',
    'mandarin_fish': 'ring edge',
}
ALPHA = 8            # content floor (fish_face_yaw_probe.js A_TH film law)
UP = 6               # 6x eye-line scale (fish_face_yaw_probe.py header law)

# ---- thresholds, each from the measured reference law (2026-11-28) ----------
CORE_HEAD_MAX = 0.75   # disc darker than .75x head mean; achilles 0.43x,
                       # moorish pupil-band L30-40 vs idol head mean ~90
RING_HEAD_MIN = 1.35   # ring >= 1.35x head luminance; measured legit floor
                       # is the achilles slate annulus at 1.7x head
RING_DISC_MIN = 2.5    # ring >= 2.5x disc core; achilles 73/18 = 4.1x,
                       # moorish 145-230 / 30-40 = ~3.6-7.7x
RING_CEIL_K = 0.75     # 8-bit expressibility ceiling: the ring requirement is
                       # capped at head + K*(255-head) (= ~75% of the way from
                       # head mean to white). Why 0.75: the cap must never
                       # weaken the law's primary RING_HEAD ratio term, i.e.
                       # K*(255-Hm) >= (RING_HEAD_MIN-1)*Hm, which holds for
                       # Hm <= 173.9 at K=0.75 - above the brightest measured
                       # head in the fleet (yellow_tang Hm=150.7, spotfin
                       # 150.2, parrotfish 136.2). The cap only removes the
                       # pre-fix excess that no 8-bit pixel can reach (measured
                       # unsatisfiable ring_thr: spotfin 278.2, yellow_tang
                       # 260.8, parrotfish 254.8); the reference anchors stay
                       # untouched (achilles eff thr 45.5, moorish 121.2, both
                       # below their caps 199.7/213.7, ring ratios preserved).
RING_THR_CEIL = 215.0  # FISH-ART-10-E2g (briefs/brief-eye-e2g.md, 2026-11-29;
                       # story docs/stories/fish-anatomy-and-art.md "Unreachable
                       # threshold" task, still OPEN): the head-relative ring_cap
                       # above still leaves an unreachable law remainder on bright
                       # heads (the yt2 yellow_tang candidate needs 211-214 on a
                       # ~133-luma measured ring even after art bolding). Story
                       # fix: absolute ceiling ring_thr = min(ring_thr,
                       # RING_THR_CEIL). No other law term changes; fleet flips
                       # are measured, never tuned to.
# ---- FISH-ART-10 / VERIFY-37 reformulation (2026-12-01) ----------------------
# The ring law's head term is a HEAD-MEAN SELF-REFERENCE: the annulus is part of
# the head, so brightening the ring raises Hm too and the ratio cannot climb.
# Measured on the funded yellow_tang strikes (2026-11-30): strike 2 lifted the
# ring to 202.6 but pushed Hm 150.7 -> 161.1, so the ratio went 0.88x -> 1.26x
# and still missed 1.35x. Raising the art further only chases the mean.
#
# The 21-species film is the calibration evidence (eye_readability_gate.json,
# 2026-11-30 snapshot, 17 gated species). Sorting the human-cleared PASS anchors
# by head luminance: 33.7, 52.6, 78.7, 83.5, 97.0, 98.5, 120.8. The EIGHTH and
# every brighter head FAILs (121.7, 125.5, 136.2, 136.5, 142.5, 150.7). So the
# ring law has never been DEMONSTRATED above Hm = 120.8 (green_chromis, the
# brightest cleared PASS) - above that its failure carries no information about
# the art.
#
# Therefore the law is domain-bounded instead of re-tuned: a head brighter than
# SUNLIT_HEAD_MAX leaves the *contrast-ratio* domain - the ring/head bar has
# never been demonstrated there (E1 posture). AMENDED 2026-12-08 (VERIFY-75
# option B): those heads are no longer left unjudged; V-75 B cleared them by
# pupil contrast. AMENDED 2026-12-09 (VERIFY-76 option A, APPROVALS row 93):
# ring shape (arc >= ARC_MIN) is now the deciding rule for every fish, sunlit
# heads included; brightness mean (ring_over_head) and pupil contrast
# (disc_over_head) stay on the report as advisory numbers and never fail (or
# rescue) a fish. The V-75 B ratio domain (SUNLIT_HEAD_MAX / EYE_OUT_OF_RANGE)
# and the 3-row human-verified in-domain baseline (EYE_GATE_BASELINE) remain
# untouched; sunlit species with no ring shape sit in EYE_OUT_OF_RANGE_BASELINE
# with the same HEALED / NEW FAULT / DRIFT honesty teeth.
SUNLIT_HEAD_MAX = 120.8   # brightest human-cleared PASS head (green_chromis)
EYE_OUT_OF_RANGE = {      # species -> recorded head_mean_luma at the snapshot
    'convict_tang': 142.5,
    'humuhumu': 121.7,
    'ornate_butterfly': 136.5,
    'parrotfish': 136.2,
    'yellow_tang': 150.7,
}
# V-76 A (signed 2026-12-09, APPROVALS row 93): ring shape (arc >= ARC_MIN)
# decides for every fish; brightness mean is reported only and never fails a
# fish. Held sunlit defects (arc < ARC_MIN) live in EYE_OUT_OF_RANGE_BASELINE
# so the 3-row human-verified in-domain EYE_GATE_BASELINE stays distinct while
# sunlit defects carry identical honesty teeth (HEALED / NEW FAULT / DRIFT).
RING_SHAPE_RULE = 'V-76-A'
BRIGHTNESS_REPORT_ONLY = True
EYE_OUT_OF_RANGE_BASELINE = {
    'parrotfish': 'ring edge',
    'yellow_tang': 'ring edge',
}
# V-75 B pupil-contrast reference (kept as advisory/diagnostic under V-76 A;
# cleared PASS anchors bound disc/head at 0.17..0.63). Reported, never gates.
PUPIL_PASS_RATIO_MAX = 0.63
# VERIFY-50 (2026-12-03): species whose published eye measure comes back NO_LEGAL_SPOT - under the
# shipped strict halo bound no measurement spot keeps its whole periocular halo on the fish, so the
# rule cannot measure the eye at all (the retired 0.50 bound can). This is a limit of the RULE, not
# a measured art defect: measured at the human-nominated real eye [210, 132] r4 (2026-12-03), the
# halo reads 0.000 - fully on the fish - yet the band is 97.1 against a head mean of 120.8, a dark
# pupil on a DARKER patch, which an outline law calibrated on bright haloes simply cannot see.
# Before touching this registry, read the fish at the human anchor with
# pilot/eye_anchor_neighbourhood.py. Same honesty law as EYE_OUT_OF_RANGE below: a new NO_LEGAL_SPOT
# species not listed here is a gate FAIL, and a listed species that comes back measurable is a gate
# FAIL until re-judged. An unjudged fish is never a silent green.
EYE_NO_LEGAL_SPOT = {'green_chromis'}    # VERIFY-50 2026-12-03 (see block above)

# Candidate disc radii, fraction of head-on content width (6x space). Bound:
# 0.05 -> disc DIAMETER <= 10% of head-on width, i.e. at most eye-sized. Cited
# content widths (native px): queen 68, achilles 44, moorish 71, yellow_tang 41
# (fleet 41-71) -> a plausible pupil is 2-4 native px = 3-20 px at 6x; the
# pre-fix detector sat at 35-57 px (8.5-14% of width), always a head band or
# body blotch, never an eye (see docstring BUG 2).
EYE_R_FRACS = (0.015, 0.025, 0.035, 0.05)
DISC_FILL_MIN = 0.85   # BUG 3: fraction of the candidate disc that must lie on the
                       # alpha silhouette (queen eye 1.00 vs humuhumu edge notch 0.73)
# VERIFY-44 (2026-12-02, APPROVALS row 51, 9af887b audit): a halo sitting mostly
# on open water is not a legal measurement spot. Measured on the circular
# periocular halo (r+1)^2 <= d^2 <= (r+inner)^2 (inner = max(2, round(0.55*r))):
# all 7 human-cleared PASS anchors sit at bg_in_ring 0.000..0.455 (median 0.000;
# two partial-halo PASSes achilles_tang 0.370 and green_chromis 0.455), while
# anthias's failing tail-fin-ray anchor sat at bg_in_ring 0.528 (>50% open water).
# Requiring bg_in_ring <= 0.50 (at least half of the periocular halo on the fish)
# is symmetric, species-agnostic, preserves all 7 cleared PASSes, and rejects
# fin-ray/edge hijacks.  [Superseded 2026-12-03 by the VERIFY-50 word: 0.00 -
# see the block below; the 0.50 measurement history above stands as recorded.]
# VERIFY-50 (2026-12-03, queue walk, APPROVALS row 59): the human's rule is the WHOLE halo on the
# fish, so the bound goes to 0.00. The retired 0.50 stays as RING_BG_LOOSE_REF for exactly one use:
# telling "this rule cannot measure the fish" from "this fish has no eye".
# Measured on tracked bytes:
# green_chromis has 0 strict-legal anchors but a loose-legal spot passing the full law (arc 0.385),
# which is a detector gap on a cleared fish; garibaldi_damselfish and mandarin_fish have no legal
# anchor under either bound, which is the art defect. One search, two bounds, no second code path.
# The loose bound never yields PASS - only NO_LEGAL_SPOT or FAIL.
RING_BG_MAX = 0.00
RING_BG_LOOSE_REF = 0.50
RING_FILL_MIN = 1.0 - RING_BG_MAX
RING_FILL_LOOSE = 1.0 - RING_BG_LOOSE_REF
ARC_MIN = 0.35         # fraction of the annulus meeting the ring law; moorish
                       # ring is a measured half-annulus (merges into stripe)
GAP_HEAD_MIN = 1.15    # bright gap column >= 1.15x head mean between eye
                       # segments (forehead/saddle brightness between pupils)
SEG_MIN_W = 0.08       # segment >= 8% of head-row width to count as an eye
                       # (noise/speck filter at the 6x scale)
FUSE_REL = 0.55        # a single dark cluster >= 55% of the head-row opaque
                       # run is reported as a fused band (cyclops signature)
EYE_BAND = (0.08, 0.62)   # search band, fraction of content height from top
                          # (eyes sit on the upper face; verified against the
                          # 22-species head-on contact montage 2026-11-28)


def load_fleet(path=None, quiet=True):
    """The fleet snapshot this lane's reports must read.

    The default is PUBLISHED_JSON: the TRACKED file the fleet gate itself runs on. This exists
    because eight instruments in this lane defaulted to tmp/eye4/fleet_ev.json - a scratch replay
    which is not in git at all (so no other tree, worktree or person can reproduce the evidence the
    hub is citing), and which on 2026-12-03 disagreed with the published record on 14 of 21
    species' measured dots, the anthias FAIL/PASS flip included. That is how an instrument put a
    superseded verdict in front of a human.

    An explicit path is still honoured, because replaying a candidate is legitimate work, but the
    source is named on stderr and its law block is verified, so superseded bytes cannot silently
    become evidence again. A snapshot measured under different law constants than the code reporting
    it is refused, exactly as the plain-language exhibit refuses one.
    """
    p = path or PUBLISHED_JSON
    if not os.path.exists(p):
        raise SystemExit("no fleet snapshot at %s - regenerate it: %s --fleet"
                         % (p, os.path.relpath(__file__, ROOT)))
    d = json.load(open(p))
    law = d.get("law") or {}
    drift = []
    for key, want in (('ring_bg_max', RING_BG_MAX), ('ring_bg_loose_ref', RING_BG_LOOSE_REF),
                      ('arc_min', ARC_MIN), ('upscale', UP), ('alpha_floor', ALPHA)):
        if key not in law:
            drift.append("%s absent (code says %s)" % (key, want))
        elif abs(float(law[key]) - float(want)) > 1e-9:
            drift.append("%s: snapshot %.3f vs code %.3f" % (key, law[key], want))
    if law.get('ring_shape_rule') != RING_SHAPE_RULE:
        drift.append("ring_shape_rule: snapshot %r vs code %r"
                     % (law.get('ring_shape_rule'), RING_SHAPE_RULE))
    if law.get('brightness_report_only') is not BRIGHTNESS_REPORT_ONLY:
        drift.append("brightness_report_only: snapshot %r vs code %r"
                     % (law.get('brightness_report_only'), BRIGHTNESS_REPORT_ONLY))
    if drift:
        raise SystemExit("%s was measured under a different law than the instrument reporting it "
                         "(%s) - re-run: %s --fleet"
                         % (p, "; ".join(drift), os.path.relpath(__file__, ROOT)))
    if not quiet:
        sys.stderr.write("SOURCE %s  generated %s  %d species  ring_bg_max %.2f\n"
                         % (os.path.relpath(p, ROOT), d.get("generated"),
                            len(d.get("species", {})), float(law["ring_bg_max"])))
    return d


def lum(rgb):
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def pupil_contrast_clearance(disc):
    """V-75 B advisory helper (kept as diagnostic under V-76 A).

    Returns (cleared, pupil_ratio, note). Under V-76 A this no longer gates
    verdicts; it stays reported beside ring shape so pupil contrast remains
    visible on every sunlit record.
    """
    if not disc:
        return False, None, 'no disc to score pupil contrast'
    dr = float(disc.get('disc_over_head', 1.0))
    arc = float(disc.get('arc', 0.0))
    if arc >= ARC_MIN:
        return True, dr, ('bright annulus present (arc %.2f) on a sunlit head'
                          % arc)
    if dr <= PUPIL_PASS_RATIO_MAX:
        return True, dr, ('dark pupil reads against the sunlit head (%.2fx)'
                          % dr)
    return False, dr, ('pupil %.2fx head is paler than every cleared PASS '
                       'eye (0.17-%.2fx) - art review'
                       % (dr, PUPIL_PASS_RATIO_MAX))


def ring_shape_clearance(disc):
    """V-76 A (APPROVALS row 93): ring shape (arc >= ARC_MIN) decides on a
    sunlit (out-of-ratio-domain) head; brightness mean (ring_over_head) and
    pupil contrast (disc_over_head) are reported only and never fail or rescue
    a fish.

    Returns (cleared, arc, note). A missing disc cannot clear.
    """
    if not disc:
        return False, None, 'no disc to score ring shape'
    arc = float(disc.get('arc', 0.0))
    roh = float(disc.get('ring_over_head', 0.0))
    dr = float(disc.get('disc_over_head', 1.0))
    if arc >= ARC_MIN:
        return True, arc, ('ring shape clears (arc %.2f >= %.2f; brightness %.2fx '
                           'and pupil %.2fx report-only)'
                           % (arc, ARC_MIN, roh, dr))
    return False, arc, ('ring shape absent (arc %.2f < %.2f; brightness %.2fx '
                        'and pupil %.2fx report-only)'
                        % (arc, ARC_MIN, roh, dr))


def _boxsum1(arr, rad):
    """Un-normalized box sum over the (2*rad+1)^2 window (constant 0 border)."""
    k = 2 * rad + 1
    return ndimage.uniform_filter(arr, k, mode='constant') * k * k


def boxsums(mask, vals, rad):
    """Un-normalized box sums over the (2*rad+1)^2 window (constant 0 border)."""
    cnt = _boxsum1(mask.astype(float), rad)
    tot = _boxsum1(vals * mask, rad)
    return cnt, tot


def disc_score(L, M, r):
    """Core mean, annulus mean, annulus content fraction per disc candidate."""
    M_f = M.astype(float)
    LM = L * M
    nc = _boxsum1(M_f, r)
    sc = _boxsum1(LM, r)
    with np.errstate(invalid='ignore', divide='ignore'):
        core = sc / nc
    core[nc < 0.5 * (2 * r + 1) ** 2] = np.nan          # disc off the silhouette
    ri = 2 * r
    n2 = _boxsum1(M_f, ri)
    s2 = _boxsum1(LM, ri)
    nann, sann = n2 - nc, s2 - sc
    area = (2 * ri + 1) ** 2 - (2 * r + 1) ** 2
    with np.errstate(invalid='ignore', divide='ignore'):
        ring = sann / nann
    ring[nann < 0.25 * area] = np.nan                   # <25% annulus on fish
    return core, ring, nann / area


@functools.lru_cache(maxsize=64)
def _cheb_annulus_mask(r):
    s = 4 * r + 1
    m = np.ones((s, s), dtype=bool)
    m[r:3 * r + 1, r:3 * r + 1] = False
    m.setflags(write=False)
    return m


def arc_fraction(L, M, cy, cx, r, thr):
    """Fraction of on-silhouette annulus px at/above the ring-law threshold."""
    r2 = 2 * r
    y0, y1 = max(0, cy - r2), min(L.shape[0], cy + r2 + 1)
    x0, x1 = max(0, cx - r2), min(L.shape[1], cx + r2 + 1)
    km = _cheb_annulus_mask(r)[y0 - (cy - r2):y1 - (cy - r2),
                               x0 - (cx - r2):x1 - (cx - r2)]
    ann = km & M[y0:y1, x0:x1]
    cnt = int(np.count_nonzero(ann))
    if cnt == 0:
        return 0.0
    return float(np.count_nonzero(ann & (L[y0:y1, x0:x1] >= thr))) / cnt


def clusters_in_band(dark, band, run_w):
    """Column clusters of `dark` (luma law already applied) inside rows `band`."""
    cols = dark[band[0]:band[1] + 1].any(axis=0)
    if not cols.any():
        return []
    padded = np.empty(len(cols) + 2, dtype=np.int8)
    padded[0] = 0
    padded[-1] = 0
    padded[1:-1] = cols
    diff = np.diff(padded)
    starts = np.flatnonzero(diff == 1)
    ends = np.flatnonzero(diff == -1) - 1
    return [(int(a), int(b), int(b - a + 1)) for a, b in zip(starts, ends)]


@functools.lru_cache(maxsize=64)
def _ring_fill_kernel(r):
    inner = max(2, int(round(r * 0.55)))
    rad = r + inner
    yy, xx = np.mgrid[-rad:rad + 1, -rad:rad + 1]
    d2 = yy * yy + xx * xx
    kern = ((d2 >= (r + 1) ** 2) & (d2 <= rad ** 2)).astype(float)
    kern.setflags(write=False)
    return kern, float(kern.sum()), rad


def ring_fill_map(M, r):
    """Fraction of the circular periocular halo on the silhouette M.

    Matches eye_anchor_integrity.py / eye_verdict_at_anchor.py: annulus
    (r + 1)^2 <= d^2 <= (r + inner)^2 with inner = max(2, round(0.55 * r)).
    bg_in_ring = 1.0 - ring_fill_map(M, r).
    """
    kern, area, rad = _ring_fill_kernel(r)
    if area <= 0.0:
        return np.zeros(M.shape, dtype=float)
    M_f = M.astype(float)
    if rad < 8:
        return ndimage.convolve(M_f, kern, mode='constant', cval=0.0) / area
    h, w = M_f.shape
    kh, kw = kern.shape
    f0 = sp_fft.next_fast_len(h + kh - 1, real=True)
    f1 = sp_fft.next_fast_len(w + kw - 1, real=True)
    conv_full = sp_fft.irfft2(
        sp_fft.rfft2(M_f, s=(f0, f1)) * sp_fft.rfft2(kern, s=(f0, f1)),
        s=(f0, f1),
    )
    conv = conv_full[rad:rad + h, rad:rad + w]
    if M.dtype == np.bool_ or np.issubdtype(M.dtype, np.integer):
        # Exact integer count for binary/integer masks; eliminates FFT float
        # epsilon drift on exact boundary comparisons (e.g. ring_fill >= 1.0).
        conv = np.rint(conv)
    return conv / area


def _eval_eye_row(L, M, dark, cy, r, Hm):
    """Evaluate the L2 eye-row two-segment law on rows [cy - r .. cy + r]."""
    b0, b1 = max(0, cy - r), min(L.shape[0] - 1, cy + r)
    Mb = M[b0:b1 + 1]
    Db = dark[b0:b1 + 1]
    row_opaque = int(Mb.any(axis=0).sum())               # head-row opaque width
    # bright-gap columns: any px in the band brighter than the gap law
    sel = Mb & ~Db                                       # bright-on-silhouette px
    bright = (sel & (L[b0:b1 + 1] >= GAP_HEAD_MIN * Hm)).any(axis=0)
    cl = clusters_in_band(dark, (b0, b1), row_opaque)
    segs, gap_cols = [], 0
    merged = []                                          # clusters split by bright cols
    for (a, b, n) in cl:
        cur = None
        for x in range(a, b + 1):
            if bright[x]:
                if cur:
                    merged.append(cur)
                cur = None
                gap_cols += 1
            else:
                if cur is None:
                    cur = [x, x]
                else:
                    cur[1] = x
        if cur:
            merged.append(cur)
    for (a, b) in merged:
        n = b - a + 1
        if n >= max(2, int(round(SEG_MIN_W * row_opaque))):
            segs.append({'x0': int(a), 'x1': int(b), 'w': int(n),
                         'w_over_head': round(n / max(1, row_opaque), 3)})
    widest = max((s['w'] for s in segs), default=0)
    eye_row = {'band_rows': [int(b0), int(b1)], 'head_row_w': row_opaque,
               'n_segments': len(segs), 'segments': segs,
               'gap_columns': gap_cols,
               'fused_band_w_over_head': round(widest / max(1, row_opaque), 3)}
    return eye_row, len(segs) >= 2


def measure_cell(arr):
    """One head-on cell (RGBA uint8, native scale). Returns measures + verdict."""
    h, w = arr.shape[:2]
    big = np.asarray(Image.fromarray(arr).resize((w * UP, h * UP), Image.NEAREST))
    M = big[..., 3] > ALPHA
    L = lum(big)
    ys, xs = np.where(M)
    if len(xs) == 0:
        return {'empty': True, 'verdict': 'FAIL', 'reason': 'empty cell'}
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    Hm = float(L[M].mean())
    content_w, content_h = x1 - x0 + 1, y1 - y0 + 1
    out = {'head_mean_luma': round(Hm, 1), 'content_wh': [int(content_w), int(content_h)]}

    # ---- L1 + L2 legal-anchor selection in the head band ----------------------
    # Only eye-sized radii (EYE_R_FRACS, BUG 2); among full-law-passing legal
    # candidates the SMALLEST radius wins (most eye-like).
    ring_cap = Hm + RING_CEIL_K * (255.0 - Hm)   # 8-bit ceiling, BUG 1 fix
    # Exact scalar lower bound on ring_thr across the cell, used to prune pixels
    # that mathematically cannot satisfy arc >= ARC_MIN before per-pixel eval.
    thr_floor = min(min(RING_HEAD_MIN * Hm, ring_cap), RING_THR_CEIL)
    hi = M & (L >= thr_floor)
    dark = M & (L <= CORE_HEAD_MAX * Hm)
    band = np.zeros(L.shape, bool)
    band[int(y0 + EYE_BAND[0] * content_h):int(y0 + EYE_BAND[1] * content_h), :] = True

    M_f = M.astype(float)
    LM = L * M
    hi_f = hi.astype(float)
    r_cache = {}

    def _r_data(r):
        data = r_cache.get(r)
        if data is not None:
            return data
        nc = _boxsum1(M_f, r)
        sc = _boxsum1(LM, r)
        with np.errstate(invalid='ignore', divide='ignore'):
            core = sc / nc
        core[nc < 0.5 * (2 * r + 1) ** 2] = np.nan      # disc off the silhouette
        ri = 2 * r
        n2 = _boxsum1(M_f, ri)
        s2 = _boxsum1(LM, ri)
        nann = n2 - nc
        sann = s2 - sc
        area = (2 * ri + 1) ** 2 - (2 * r + 1) ** 2
        with np.errstate(invalid='ignore', divide='ignore'):
            ring = sann / nann
        ring[nann < 0.25 * area] = np.nan               # <25% annulus on fish
        raw_score = ring - core
        fill = nc / float((2 * r + 1) ** 2)
        pre_cand = (band & np.isfinite(raw_score) & (core <= CORE_HEAD_MAX * Hm)
                    & (fill >= DISC_FILL_MIN))
        data = {
            'core': core, 'ring': ring, 'raw_score': raw_score, 'fill': fill,
            'pre_cand': pre_cand, 'nann': nann, 'ring_fill': None,
            'arc_ub': None, 'l2_cache': {},
        }
        r_cache[r] = data
        return data

    # BUG 3 (disc containment) + VERIFY-44 (halo legality & full-law aim) + VERIFY-50 (strict halo
    # bound): a legal measurement spot must keep >= DISC_FILL_MIN of its disc AND >= RING_FILL_MIN
    # (bg_in_ring <= RING_BG_MAX, the shipped strict bound) of its periocular halo on the fish
    # silhouette. Legal candidates are ranked by zero-extrapolation halo-weighted contrast
    # ((ring - core) * ring_fill) so background pixels never vote as bright ring highlights, and
    # evaluated against the FULL law (L1 AND L2) instead of stopping at one highest-contrast
    # edge/fin blob. VERIFY-50: the same search also runs once against the retired
    # RING_FILL_LOOSE bound, used ONLY to tell "this rule cannot measure the fish"
    # (NO_LEGAL_SPOT) from "this fish has no eye" (FAIL). Never a second verdict path.
    radii = [max(3, int(round(rf * content_w))) for rf in EYE_R_FRACS]

    def _search(ring_fill_min):
        best = None
        seen_r = set()
        for idx_r, r in enumerate(radii):
            if r in seen_r:
                continue
            seen_r.add(r)
            data = _r_data(r)
            pre_cand = data['pre_cand']
            if not pre_cand.any():
                continue
            ring_fill = data['ring_fill']
            if ring_fill is None:
                ring_fill = ring_fill_map(M, r)
                data['ring_fill'] = ring_fill
            cand = pre_cand & (ring_fill >= ring_fill_min)
            if not cand.any():
                continue
            core = data['core']
            ring = data['ring']
            fill = data['fill']
            rank_score = data['raw_score'] * ring_fill

            # Exact vectorized upper bound on arc_fraction(cy, cx, r, thr) since
            # thr >= thr_floor everywhere: any pixel with arc_ub < ARC_MIN cannot
            # satisfy L1.
            arc_ub = data['arc_ub']
            if arc_ub is None:
                nann = data['nann']
                nhi = _boxsum1(hi_f, 2 * r) - _boxsum1(hi_f, r)
                with np.errstate(invalid='ignore', divide='ignore'):
                    arc_ub = np.where(nann > 0, nhi / nann, 0.0)
                data['arc_ub'] = arc_ub

            def _make_rec(cy, cx, arc_val, thr_val, eye_row_val=None, l2_val=False):
                c = float(core[cy, cx])
                rg = float(ring[cy, cx])
                bg = max(0.0, 1.0 - float(ring_fill[cy, cx]))
                return {
                    'r': int(r), 'disc_luma': round(c, 1),
                    'disc_over_head': round(c / Hm, 3),
                    'ring_luma': round(rg, 1), 'ring_over_head': round(rg / Hm, 3),
                    'ring_over_disc': round(rg / max(1e-6, c), 3),
                    'disc_fill': round(float(fill[cy, cx]), 3),
                    'bg_in_ring': round(bg, 3),
                    'pos': [int(cx), int(cy)],
                    'pos_y_over_content': round(float((cy - y0) / content_h), 3),
                    'arc': round(float(arc_val), 3),
                    'ring_thr': round(float(thr_val), 1),
                    'l1': bool(arc_val >= ARC_MIN),
                    'l2': bool(l2_val),
                    'eye_row': eye_row_val,
                    'rank_score': float(rank_score[cy, cx]),
                    'cy': int(cy), 'cx': int(cx),
                }

            best_r = None
            l1_poss = cand & (arc_ub >= ARC_MIN - 1e-9)
            if l1_poss.any():
                pts = np.argwhere(l1_poss)
                vals = rank_score[pts[:, 0], pts[:, 1]]
                order = np.argsort(-vals)
                l2_cache = data['l2_cache']
                for idx in order:
                    cy, cx = int(pts[idx, 0]), int(pts[idx, 1])
                    c = float(core[cy, cx])
                    thr = min(max(RING_HEAD_MIN * Hm, RING_DISC_MIN * c), ring_cap)
                    # FISH-ART-10-E2g: absolute 215 luminance ceiling on ring_thr.
                    thr = min(thr, RING_THR_CEIL)
                    arc = arc_fraction(L, M, cy, cx, r, thr)
                    if arc < ARC_MIN:
                        continue
                    if cy not in l2_cache:
                        l2_cache[cy] = _eval_eye_row(L, M, dark, cy, r, Hm)
                    eye_row_val, l2_val = l2_cache[cy]
                    rec = _make_rec(cy, cx, arc, thr, eye_row_val, l2_val)
                    if l2_val:
                        best_r = rec
                        break                            # highest-ranked legal full PASS at r
                    if best_r is None:
                        best_r = rec                     # highest-ranked legal L1-only at r

            if best_r is None:
                (cy, cx) = np.unravel_index(np.nanargmax(
                    np.where(cand, rank_score, -np.inf)), L.shape)
                cy, cx = int(cy), int(cx)
                c = float(core[cy, cx])
                thr = min(max(RING_HEAD_MIN * Hm, RING_DISC_MIN * c), ring_cap)
                thr = min(thr, RING_THR_CEIL)
                arc = arc_fraction(L, M, cy, cx, r, thr)
                best_r = _make_rec(cy, cx, arc, thr)

            best_pass = bool(best and best['l1'] and best['l2'])
            rec_pass = bool(best_r['l1'] and best_r['l2'])
            if best is None:
                better = True
            elif rec_pass and not best_pass:
                better = True                            # any full-law pass beats any fail
            elif rec_pass and best_pass:
                better = r < best['r']                   # full pass vs full pass: smaller wins
            elif not best_pass:
                if best_r['l1'] and not best['l1']:
                    better = True                        # L1-only beats L1-fail
                elif best_r['l1'] == best['l1']:
                    better = best_r['rank_score'] > best['rank_score']
                else:
                    better = False
            else:
                better = False
            if better:
                best = best_r
            if (best is not None and best['l1'] and best['l2']
                    and all(r_next >= best['r'] for r_next in radii[idx_r + 1:])):
                break
        return best

    best = _search(RING_FILL_MIN)

    # ---- VERIFY-50 (2026-12-03): rule limit vs art defect ---------------------------------
    # "No spot under the strict bound" comes in two measured flavours, and printing the
    # wrong one is a fake defect (the human's word): (a) no legal candidate at all, or
    # only plain-body candidates that cannot pass, WHILE the retired 0.50 bound still
    # finds a spot that passes the FULL law -> the rule cannot measure this eye, so
    # NO_LEGAL_SPOT; (b) nothing passes under either bound -> the existing FAIL paths.
    # green_chromis is (a): its cleared [166, 28] anchor (bg_in_ring 0.364, arc 0.355,
    # 3 segments) is loose-legal and passes; the strict search only ever finds plain
    # body (arc 0.00). garibaldi_damselfish / mandarin_fish are (b) - the art defects.
    if best is None or not (best['l1'] and best['l2']):
        loose = _search(RING_FILL_LOOSE)
        if loose is not None and loose['l1'] and loose['l2']:
            n_seg = (loose.get('eye_row') or {}).get('n_segments', -1)
            out.update(disc=None, l1=False, l2=None, verdict='NO_LEGAL_SPOT',
                       reason='no spot keeps its whole periocular halo on the fish: the closest '
                              'near-legal candidate (bg_in_ring %.3f > the %.2f bound, arc %.2f, '
                              '%d eye-row segments) - this rule cannot measure this eye; not a '
                              'measured defect: read the fish at the human anchor with '
                              'pilot/eye_anchor_neighbourhood.py before touching EYE_NO_LEGAL_SPOT'
                              % (loose['bg_in_ring'], RING_BG_MAX, loose['arc'], n_seg),
                       near_legal={k: loose[k] for k in ('pos', 'r', 'arc', 'bg_in_ring',
                                                         'disc_luma', 'ring_luma')})
            if Hm > SUNLIT_HEAD_MAX:
                # V-76 A: leave the ratio domain; without a legal disc there is
                # no ring-shape clearance path (same registry law as the
                # out-of-range band; no fleet species is in both states today).
                out['law_domain'] = 'out-of-range'
                out['in_domain_verdict'] = 'NO_LEGAL_SPOT'
                out['in_domain_reason'] = out['reason']
                out['clearance'] = 'ring-shape'
                out['pupil_contrast'] = None
                out['verdict'] = 'FAIL'
                out['reason'] = ('ring edge: whole-halo rule cannot measure a '
                                 'ring arc for V-76 A clearance on sunlit head %.1f '
                                 '(ratio domain %.1f)'
                                 % (Hm, SUNLIT_HEAD_MAX))
            return out

    if best is None:
        out.update(disc=None, l1=False, l2=None, verdict='FAIL',
                   reason='no-dark-disc: no eye-sized dark disc inside the silhouette '
                          '(containment >= %.2f, ring_bg <= %.2f) in the eye band'
                          % (DISC_FILL_MIN, RING_BG_MAX))
        return out
    disc = {k: v for k, v in best.items()
            if k not in ('cy', 'cx', 'l2', 'eye_row', 'rank_score')}
    out['disc'] = disc
    cy, cx, r = best['cy'], best['cx'], best['r']

    # ---- L2: two separable dark segments with a bright gap in the eye row -----
    if best['eye_row'] is not None:
        eye_row, l2 = best['eye_row'], best['l2']
    else:
        eye_row, l2 = _eval_eye_row(L, M, dark, cy, r, Hm)
    out['eye_row'] = eye_row
    out['l1'], out['l2'] = bool(disc['l1']), bool(l2)
    if out['l1'] and l2:
        out['verdict'] = 'PASS'
    elif not out['l1']:
        out['verdict'] = 'FAIL'
        out['reason'] = ('ring edge: arc %.2f < %.2f (ring %.1f vs head %.1f = %.2fx, '
                          'vs disc %.2fx)' % (disc['arc'], ARC_MIN, disc['ring_luma'],
                          Hm, disc['ring_over_head'], disc['ring_over_disc']))
    else:
        # FISH-ART-10-E2d (orchestrator ruling 2026-11-29): the fleet law is
        # the queen's original eye-line law, PASS iff l1 AND l2 (the strict
        # ring-pair idea was rejected by evidence: the ACCEPTED queen art has
        # only ONE law-qualifying bright annular ring in the head-on cell).
        # An l1-passing sheet whose eye row has < 2 dark segments separated by
        # bright gap columns is the fused-band defect class - one stable
        # literal reason; the segment/gap numbers stay in out['eye_row'].
        out['verdict'] = 'FAIL'
        out['reason'] = 'fused band (eye row lacks bright gap)'

    # ---- calibration domain (2026-12-01 reformulation, VERIFY-37) -----------
    # Above SUNLIT_HEAD_MAX the ring/head ratio law has never been demonstrated
    # (see that constant's derivation) and its head-mean self-reference cannot
    # be satisfied by any amount of art. VERIFY-76 option A (2026-12-09,
    # APPROVALS row 93): ring shape (arc >= ARC_MIN) is the deciding rule on
    # sunlit heads too; brightness mean (ring_over_head) and pupil contrast
    # (disc_over_head) stay reported as advisory numbers and never fail or
    # rescue a fish. law_domain stays 'out-of-range' so EYE_OUT_OF_RANGE teeth
    # still catch an unrecorded move into or out of the V-75 B ratio domain.
    if Hm > SUNLIT_HEAD_MAX:
        out['law_domain'] = 'out-of-range'
        out['in_domain_verdict'] = out['verdict']
        out['in_domain_reason'] = out.get('reason', '')
        out['clearance'] = 'ring-shape'
        _, dr, pc_note = pupil_contrast_clearance(disc)
        out['pupil_contrast'] = dr
        out['pupil_contrast_advisory'] = pc_note
        cleared, arc, note = ring_shape_clearance(disc)
        out['advisory'] = note
        if cleared:
            out['verdict'] = 'PASS'
            out['reason'] = ('ring shape: cleared on sunlit head %.1f '
                             '(ratio domain %.1f; %s)'
                             % (Hm, SUNLIT_HEAD_MAX, note))
        else:
            out['verdict'] = 'FAIL'
            out['reason'] = ('ring edge: arc %.2f < %.2f on sunlit head %.1f '
                             '(ring %.1f vs head %.1f = %.2fx, vs disc %.2fx; '
                             'pupil %.2fx report-only)'
                             % (arc, ARC_MIN, Hm, disc['ring_luma'], Hm,
                                disc['ring_over_head'], disc['ring_over_disc'],
                                dr if dr is not None else -1.0))
    return out


def split_cells(path):
    """Cell geometry of the fleet path (FISH-ART-10-E2e): open the RGBA sheet,
    cw = width // CELLS, cells 0..CELLS-1 left to right. This is the ONLY
    splitter — load_cell (the gate's head-on cell) and --facing-scan share it,
    so scan cell indices always match the gate's cell indices."""
    im = Image.open(path).convert('RGBA')
    cw = im.width // CELLS
    a = np.asarray(im)
    return [a[:, k * cw:(k + 1) * cw] for k in range(CELLS)]


def load_cell(path):
    return split_cells(path)[HEAD_ON_CELL]


def run_species(stem):
    entry = {}
    for side in ('r', 'l'):
        p = os.path.join(FISH, 'turn2_%s_%s.png' % (stem, side))
        if not os.path.exists(p):
            entry[side] = {'verdict': 'skip', 'reason': 'no turn2 sheet'}
            continue
        m = measure_cell(load_cell(p))
        m['sheet'] = os.path.basename(p)
        entry[side] = m
    verdicts = [entry[s]['verdict'] for s in 'rl']
    if 'skip' in verdicts and all(v == 'skip' for v in verdicts):
        entry['verdict'] = 'skip'
    elif 'FAIL' in verdicts:
        entry['verdict'] = 'FAIL'
    elif 'skip' in verdicts:                       # one side only: still a defect
        entry['verdict'] = 'FAIL'
    elif 'NO_LEGAL_SPOT' in verdicts:
        # VERIFY-50: the strict rule could not measure either side. Unjudged, not a
        # pass (never a silent green).
        entry['verdict'] = 'NO_LEGAL_SPOT'
    else:
        # V-76 A: sunlit heads return PASS/FAIL via ring shape (arc >= ARC_MIN)
        # from measure_cell; collapsing them is no longer a domain hide.
        entry['verdict'] = 'PASS'
    return entry


def _check_name(m):
    """First failing check NAME from the existing reason strings (no new
    semantics): 'empty cell', 'no-dark-disc', 'ring edge',
    'fused band (eye row lacks bright gap)' (FISH-ART-10-E2d: stable literal,
    replacing the old fused/single-eye-read split) — the text before the colon
    in measure_cell's reason."""
    return m.get('reason', 'cell FAIL').split(':')[0].strip()


def _checks_passed(m):
    """How many of the two existing checks (L1 ring edge, L2 two segments) the
    sheet passed, for fleet FAIL ranking only: no-disc/ring-edge fail = 0,
    L1 pass + L2 fail = 1, PASS = 2."""
    if m.get('verdict') == 'PASS':
        return 2
    if m.get('empty') or m.get('disc') is None or not m.get('l1'):
        return 0
    return 1


def _fleet_measure(json_path):
    """FISH-ART-10-E1 driver: every regular images/fish/turn2_*_r.png file
    (right-facing cruise sheets; 'cleaner' skipped, audited separately). The
    species name is the filename minus the 'turn2_' prefix and '.png' suffix,
    exactly per brief. FISH-ART-10-E2f (orchestrator adjudication): the head-on
    cell is per species per ADJ_HEAD_ON/NO_FACE/LAW_GAP above — yaw-arc slivers
    print NO-FACE without a measurement (never an art verdict), the eye-in-band
    law gap prints GAP and is measured but not counted as a fail; every other
    species gates its adjudicated cell exactly as before. One EYE-PROBE line
    per sheet, then exactly one EYE-FLEET summary line ('fail' counts only
    FAIL verdicts), and a fleet snapshot JSON (per species: head_on_cell used
    + class 'gated'|'no-face'|'law-gap'; the GAP measurement is recorded under
    'law_gap_verdict'). Returns (results, fails); callers decide the exit."""
    import datetime
    paths = sorted(p for p in glob.glob(os.path.join(FISH, 'turn2_*_r.png'))
                   if os.path.isfile(p) and 'cleaner' not in os.path.basename(p))
    Image.preinit()
    work = []
    for p in paths:
        stem = os.path.basename(p)[len('turn2_'):-len('.png')]
        base = stem[:-len('_r')] if stem.endswith('_r') else stem
        if base not in NO_FACE:
            work.append((p, ADJ_HEAD_ON.get(base, HEAD_ON_CELL)))
    measured = {}
    if work:
        def _measure_one(path, c):
            return measure_cell(split_cells(path)[c])
        n_workers = min(len(work), os.cpu_count() or 1)
        if n_workers > 1:
            with concurrent.futures.ThreadPoolExecutor(max_workers=n_workers) as pool:
                futs = [(p, pool.submit(_measure_one, p, cell)) for p, cell in work]
                for p, fut in futs:
                    measured[p] = fut.result()
        else:
            for p, cell in work:
                measured[p] = _measure_one(p, cell)
    fails = []
    results = {}
    n_no_face = n_law_gap = n_out = n_no_legal = 0
    for p in paths:
        stem = os.path.basename(p)[len('turn2_'):-len('.png')]
        base = stem[:-len('_r')] if stem.endswith('_r') else stem
        rec = {'sheet': os.path.basename(p)}
        if base in NO_FACE:
            # VERIFY-54 C: the reason is printed, per species, on every run. A no-face row is a
            # record, never an art verdict, and the reader has to be able to tell those apart.
            why = NO_FACE_REASON.get(base)
            if not why:
                raise SystemExit('NO_FACE species %r has no recorded reason (VERIFY-54 C asks '
                                 'for the reason on every run) - add it to NO_FACE_REASON' % base)
            print('EYE-PROBE %s NO-FACE not judgeable: %s' % (stem, why))
            rec.update({'class': 'no-face', 'head_on_cell': None,
                        'verdict': 'NO-FACE', 'reason': why})
            n_no_face += 1
        else:
            cell = ADJ_HEAD_ON.get(base, HEAD_ON_CELL)
            m = measured[p]
            if base in LAW_GAP:
                print('EYE-PROBE %s GAP (eye-in-band — law limitation)' % stem)
                rec.update({'class': 'law-gap', 'head_on_cell': cell,
                            'law_gap_verdict': m})
                n_law_gap += 1
            elif m.get('law_domain') == 'out-of-range':
                # V-76 A: sunlit heads leave the ratio domain and decide by
                # ring shape (arc >= ARC_MIN). Class stays out-of-range so
                # EYE_OUT_OF_RANGE domain teeth still fire; verdict is PASS/FAIL.
                # Brightness mean and pupil contrast stay on the report, advisory only.
                arc = (m.get('disc') or {}).get('arc')
                arc_s = ('%.3f' % arc) if isinstance(arc, (int, float)) else 'N/A'
                pc = m.get('pupil_contrast')
                pc_s = ('%.3f' % pc) if isinstance(pc, (int, float)) else 'N/A'
                print('EYE-PROBE %s %s ring-shape arc=%s (pupil=%s report-only) '
                      'sunlit baseline %.1f (%s)'
                      % (stem, m.get('verdict'), arc_s, pc_s, SUNLIT_HEAD_MAX,
                         m.get('reason', '')))
                rec.update({'class': 'out-of-range', 'head_on_cell': cell,
                            'verdict': m.get('verdict'), 'measure': m})
                n_out += 1
                if m.get('verdict') == 'FAIL':
                    fails.append((_checks_passed(m), stem))
            elif m.get('verdict') == 'NO_LEGAL_SPOT':
                # VERIFY-50: the strict whole-halo rule has no legal spot on this fish, but the
                # retired bound found one that passes the full law. Unjudged, not a defect - it
                # must never reach the fails list.
                print('EYE-PROBE %s NO-LEGAL-SPOT (%s)' % (stem, m.get('reason', '')))
                rec.update({'class': 'no-legal-spot', 'head_on_cell': cell,
                            'verdict': 'NO_LEGAL_SPOT', 'measure': m})
                n_no_legal += 1
            elif m.get('verdict') == 'PASS':
                print('EYE-PROBE %s PASS' % stem)
                rec.update({'class': 'gated', 'head_on_cell': cell,
                            'verdict': 'PASS', 'measure': m})
            else:
                print('EYE-PROBE %s FAIL %s' % (stem, _check_name(m)))
                note = INSTRUMENT_LIMIT_NOTE.get(base)
                if note:
                    # VERIFY-58: print the measured cause, not just the fault label the gate holds.
                    print('EYE-PROBE %s INSTRUMENT-LIMIT %s' % (stem, note))
                rec.update({'class': 'gated', 'head_on_cell': cell,
                            'verdict': 'FAIL', 'measure': m})
                if note:
                    rec['instrument_limit'] = note
                fails.append((_checks_passed(m), stem))
        results[stem] = rec
    # A note is a claim about a live defect. If that defect healed, the note is now false and has to
    # be removed - the same healing law KNOWN_DEFECTS and EYE_GATE_BASELINE already enforce.
    failed = {s[:-len('_r')] if s.endswith('_r') else s
              for s, r in results.items() if r.get('verdict') == 'FAIL'}
    for who in sorted(set(INSTRUMENT_LIMIT_NOTE) - failed):
        print('EYE-PROBE %s NOTE-STALE: no FAIL this run, so the recorded instrument limit is out of '
              'date - remove it from INSTRUMENT_LIMIT_NOTE' % who)
    fails.sort(key=lambda t: (t[0], t[1]))    # fewest passing checks first, ties alpha
    print('EYE-FLEET %d species, %d fail, %d no-face, %d law-gap, %d out-of-range, '
          '%d no-legal-spot'
          % (len(paths), len(fails), n_no_face, n_law_gap, n_out, n_no_legal))
    out = {'generated': datetime.datetime.now().isoformat(timespec='seconds'),
           'law': {'head_on_cell': HEAD_ON_CELL, 'adj_head_on': dict(ADJ_HEAD_ON),
                   'no_face': sorted(NO_FACE), 'law_gap': sorted(LAW_GAP),
                   # VERIFY-54 C: the record travels with the class, so a reader of the snapshot
                   # (panels, the hub, another agent) sees WHY a fish is not judgeable.
                   'no_face_reasons': {k: NO_FACE_REASON[k] for k in sorted(NO_FACE)
                                       if k in NO_FACE_REASON},
                   'ring_shape_rule': RING_SHAPE_RULE,
                   'brightness_report_only': BRIGHTNESS_REPORT_ONLY,
                   'arc_min': ARC_MIN,
                   'sunlit_head_max': SUNLIT_HEAD_MAX,
                   'pupil_pass_ratio_max': PUPIL_PASS_RATIO_MAX,
                   'ring_bg_max': RING_BG_MAX,
                   'ring_bg_loose_ref': RING_BG_LOOSE_REF,
                   'eye_out_of_range': dict(sorted(EYE_OUT_OF_RANGE.items())),
                   'eye_out_of_range_baseline': dict(sorted(EYE_OUT_OF_RANGE_BASELINE.items())),
                   'eye_no_legal_spot': sorted(EYE_NO_LEGAL_SPOT),
                   'upscale': UP, 'alpha_floor': ALPHA},
           'summary': {'species': len(paths), 'fail': len(fails),
                       'no_face': n_no_face, 'law_gap': n_law_gap,
                       'out_of_range': n_out, 'no_legal_spot': n_no_legal},
           'species': results}
    # Keep the committed snapshot stable when nothing but the clock moved.
    # The gate rewrites its own JSON on every run, so a bare timestamp write
    # left the tree permanently dirty after any gate run - which reads as
    # uncommitted work and violates the clean-tree packaging law. If the body
    # is byte-identical apart from 'generated', keep the old stamp.
    try:
        with open(json_path) as fh:
            prev = json.load(fh)
    except (OSError, ValueError):
        prev = None
    if prev is not None:
        same = {k: v for k, v in prev.items() if k != 'generated'} == \
               {k: v for k, v in out.items() if k != 'generated'}
        if same and prev.get('generated'):
            out['generated'] = prev['generated']
    with open(json_path, 'w') as fh:
        json.dump(out, fh, indent=1)
    return results, fails


def run_fleet(json_path):
    """Report-only fleet driver (the E1 path): measures the fleet, writes the
    tracked snapshot, always exits 0."""
    _fleet_measure(json_path)
    sys.exit(0)


def evaluate_gate(results, baseline=None, oor=None, nls=None, sunlit_max=None,
                  oor_baseline=None):
    """Compare fleet results against EYE_GATE_BASELINE (in-domain human-verified
    defects), EYE_OUT_OF_RANGE / EYE_OUT_OF_RANGE_BASELINE (sunlit ratio domain
    and V-76 A ring-shape defects), and EYE_NO_LEGAL_SPOT.

    Returns (problems, actual, measured_oor, measured_nls, n_pass) without printing
    or exiting, so both run_gate() and the selftest exercise the exact same policy
    logic. `actual` holds the in-domain failing species (matching EYE_GATE_BASELINE);
    sunlit ring-shape failures are checked against EYE_OUT_OF_RANGE_BASELINE with
    identical HEALED / NEW FAULT / DRIFT honesty teeth.
    """
    if baseline is None:
        baseline = EYE_GATE_BASELINE
    if oor is None:
        oor = EYE_OUT_OF_RANGE
    if oor_baseline is None:
        oor_baseline = EYE_OUT_OF_RANGE_BASELINE
    if nls is None:
        nls = EYE_NO_LEGAL_SPOT
    if sunlit_max is None:
        sunlit_max = SUNLIT_HEAD_MAX
    actual = {}
    measured_oor = {}
    oor_actual = {}
    measured_nls = {}
    for stem, rec in results.items():
        base = stem[:-2] if stem.endswith('_r') else stem
        if rec['class'] == 'gated' and rec['verdict'] == 'FAIL':
            actual[base] = _check_name(rec['measure'])
        elif rec['class'] == 'out-of-range':
            measured_oor[base] = rec['measure'].get('head_mean_luma')
            # V-76 A: out-of-range heads decide by ring shape (arc >= ARC_MIN);
            # failures are held explicitly in EYE_OUT_OF_RANGE_BASELINE with
            # the same honesty teeth as EYE_GATE_BASELINE.
            if rec.get('verdict') == 'FAIL':
                oor_actual[base] = _check_name(rec['measure'])
        elif rec['class'] == 'no-legal-spot':
            measured_nls[base] = (rec['measure'].get('near_legal') or {}).get('bg_in_ring')
    problems = []
    # Domain-boundary teeth (2026-12-01, preserved by V-75 B & V-76 A):
    # out-of-range means "the contrast-ratio law has no demonstrated range
    # here". A species that DRIFTS into the band (brightened art, new sheet)
    # must not silence the gate, and a recorded row that comes back into range
    # must be re-judged, not ignored.
    for s in sorted(set(measured_oor) - set(oor)):
        problems.append('NEW OUT-OF-RANGE %s: head %.1f > %.1f (brightened or new '
                        'sheet - human re-verify before it leaves the gate)'
                        % (s, measured_oor[s] or -1, sunlit_max))
    for s in sorted(set(oor) - set(measured_oor)):
        problems.append('DOMAIN MOVE %s: recorded out-of-range but now measures in '
                        'range - re-judge and update EYE_OUT_OF_RANGE' % s)
    # V-76 A sunlit ring-shape honesty teeth (identical to EYE_GATE_BASELINE):
    for s in sorted(set(oor_actual) - set(oor_baseline)):
        problems.append('NEW FAULT %s: %s (sunlit; not in EYE_OUT_OF_RANGE_BASELINE)'
                        % (s, oor_actual[s]))
    for s in sorted(set(oor_baseline) - set(oor_actual)):
        problems.append('HEALED %s (sunlit baseline row "%s" must be removed)'
                        % (s, oor_baseline[s]))
    for s in sorted(set(oor_baseline) & set(oor_actual)):
        if not oor_actual[s].startswith(oor_baseline[s]):
            problems.append('DRIFT %s: sunlit baseline "%s", measured "%s"'
                            % (s, oor_baseline[s], oor_actual[s]))
    # VERIFY-50 teeth (2026-12-03; project law: inconclusive is a blocker, never a
    # silent green): NO_LEGAL_SPOT means the rule
    # cannot measure the eye - an unjudged fish, never a silent green, so both
    # directions bite: an unregistered NO_LEGAL_SPOT species, and a registered one
    # that art changes made measurable again.
    for s in sorted(set(measured_nls) - set(nls)):
        problems.append('NEW NO-LEGAL-SPOT %s: strict halo bound leaves no legal spot '
                        '(not in EYE_NO_LEGAL_SPOT - human re-verify)' % s)
    for s in sorted(set(nls) - set(measured_nls)):
        problems.append('MEASURABLE AGAIN %s: registered no-legal-spot but now '
                        'measurable again - re-judge and update EYE_NO_LEGAL_SPOT' % s)
    for s in sorted(set(actual) - set(baseline)):
        problems.append('NEW FAULT %s: %s (not in EYE_GATE_BASELINE)' % (s, actual[s]))
    for s in sorted(set(baseline) - set(actual)):
        problems.append('HEALED %s (baseline row "%s" must be removed)'
                        % (s, baseline[s]))
    for s in sorted(set(baseline) & set(actual)):
        if not actual[s].startswith(baseline[s]):
            problems.append('DRIFT %s: baseline "%s", measured "%s"'
                            % (s, baseline[s], actual[s]))
    # Green = in-domain PASS plus V-76 A sunlit ring-shape clears.
    n_pass = sum(1 for r in results.values() if r.get('verdict') == 'PASS')
    return problems, actual, measured_oor, measured_nls, n_pass


def run_gate(json_path):
    """FISH-ART-10 fleet-gate driver (fish_gate stage 'eyeread', 2026-11-29):
    same measurement as --fleet, then compares against EYE_GATE_BASELINE
    (in-domain) and EYE_OUT_OF_RANGE_BASELINE (sunlit V-76 A).
    GREEN = the failing set is EXACTLY the held known defects, each still
    failing its recorded fault class. RED (exit = problem count):
      * a FAIL on a species not in the baseline -> new fault, blocks;
      * a baseline row whose sheet now PASSES -> HEALED, remove the row (the
        E1 ruling holds defective art, it does not bless healed bytes);
      * a baseline row failing a DIFFERENT fault class -> the defect changed
        shape; re-verify before editing the baseline.
    NO-FACE / law-gap classes come from the probe tables and are reported, not
    judged here (they are probe-law adjudications, not per-sheet verdicts)."""
    results, fails = _fleet_measure(json_path)
    problems, actual, measured_oor, measured_nls, n_pass = evaluate_gate(results)
    n_oor_fail = sum(1 for r in results.values()
                     if r.get('class') == 'out-of-range' and r.get('verdict') == 'FAIL')
    if problems:
        for msg in problems:
            print('EYE-GATE FAIL %s' % msg)
    print('EYE-GATE %s (%d green, %d failing [%d in-domain + %d sunlit], '
          '%d held in-domain + %d held sunlit defects, '
          '%d held no-legal-spot, wall classes: %d no-face, %d law-gap, '
          '%d out-of-range)'
          % ('PASS' if not problems else 'FAIL', n_pass, len(actual) + n_oor_fail,
             len(actual), n_oor_fail,
             len(EYE_GATE_BASELINE), len(EYE_OUT_OF_RANGE_BASELINE),
             len(EYE_NO_LEGAL_SPOT),
             len(NO_FACE), len(LAW_GAP), len(measured_oor)))
    sys.exit(len(problems))


def run_file(path):
    """FISH-ART-10-E1 control path: the existing checks on one arbitrary sheet
    file (e.g. a historic version extracted with git show). One EYE-PROBE line,
    report-only, exits 0."""
    m = measure_cell(load_cell(path))
    label = os.path.basename(path)
    if label.endswith('.png'):
        label = label[:-len('.png')]
    if m.get('verdict') == 'PASS':
        print('EYE-PROBE %s PASS' % label)
    else:
        print('EYE-PROBE %s FAIL %s' % (label, _check_name(m)))
    sys.exit(0)


def run_facing_scan():
    """FISH-ART-10-E2e diagnostic driver (READ-ONLY, report-only, exits 0):
    measure EVERY turn2 cell for every fleet species (the same --fleet list)
    from the _r sheets, so the orchestrator can pick the head-on cell per
    species from evidence instead of re-running the gate blind. Reuses the
    gate's exact cell geometry (split_cells) and calls measure_cell UNCHANGED
    per cell; changes nothing else. Emits:
      tools/webgl/pilot/eye_facing_scan.json  (per-cell table)
      tools/webgl/shots/EYE10/facing_scan.png (labelled montage, one row/species)
    NOTE (E2e geometry amendment, orchestrator-approved 2026-11-29): the brief
    said "6 columns (cells 0..5)"; measured shipped bytes are the 5-cell turn2
    contract (turn2_report.json "cells": 5, per-sheet gap analysis), so the
    scan covers all CELLS=5 cells and prints the literal with the true count.
    """
    import datetime
    import traceback
    from PIL import ImageFont
    SCAN_ALPHA = 40      # brief: content px are alpha > 40
    SCAN_UP = 3          # brief: montage tile upscale x3 NEAREST
    BG = (12, 26, 32)   # brief: montage backdrop
    paths = sorted(p for p in glob.glob(os.path.join(FISH, 'turn2_*_r.png'))
                   if os.path.isfile(p) and 'cleaner' not in os.path.basename(p))
    data = {}
    tiles = []           # (stem, [cell arrs], recs) for the montage
    for p in paths:
        stem = os.path.basename(p)[len('turn2_'):-len('.png')]
        cells = split_cells(p)
        recs = []
        for i, cell in enumerate(cells):
            op = cell[..., 3] > SCAN_ALPHA
            frac = round(float(op.sum()) / float(cell.shape[0] * cell.shape[1]), 3)
            if op.any():
                ys, xs = np.where(op)
                aspect = round(float(xs.max() - xs.min() + 1) /
                               float(ys.max() - ys.min() + 1), 2)
            else:
                aspect = ''
            try:
                m = measure_cell(cell)
                verdict = m.get('verdict', 'FAIL')
                reason = m.get('reason', '')
            except Exception as exc:
                verdict = 'ERR'
                reason = 'measure_cell raised: %r\n%s' % (exc, traceback.format_exc())
            recs.append({'cell': i, 'content_frac': frac, 'aspect': aspect,
                         'verdict': verdict, 'reason': reason})
        data[stem] = recs
        tiles.append((stem, cells, recs))
        print('EYE-SCAN %s %s' % (stem, ' '.join(
            'c%d:%s' % (r['cell'], r['verdict'][0]) for r in recs)))
    jpath = os.path.join(HERE, 'eye_facing_scan.json')
    with open(jpath, 'w') as fh:
        json.dump({'generated': datetime.datetime.now().isoformat(timespec='seconds'),
                   'species': data}, fh, indent=1)
    # ---- montage: one row per species, CELLS tiles, label above each tile ---
    font = panel_font.load(panel_font.SANS, 15, "label")
    probe = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    left = max(int(probe.textlength(stem, font=font)) for stem, _, _ in tiles) + 12
    col_pitch = max(c.shape[1] for _, cs, _ in tiles for c in cs) * SCAN_UP + 4
    label_h, pad = 14, 6
    row_h = [label_h + cs[0].shape[0] * SCAN_UP + pad for _, cs, _ in tiles]
    W = left + col_pitch * CELLS + pad
    sheet = Image.new('RGB', (W, sum(row_h) + pad), BG)
    d = ImageDraw.Draw(sheet)
    y = pad
    for (stem, cs, recs), rh in zip(tiles, row_h):
        d.text((4, y + label_h + 2), stem, fill=(225, 232, 238), font=font)
        for i, cell in enumerate(cs):
            big = Image.fromarray(cell).resize(
                (cell.shape[1] * SCAN_UP, cell.shape[0] * SCAN_UP), Image.NEAREST)
            x = left + i * col_pitch
            sheet.paste(big.convert('RGB'), (x, y + label_h), big)
            d.text((x, y), 'c%d %s %s' % (i, recs[i]['aspect'],
                                          recs[i]['verdict'][0]),
                   fill=(225, 232, 238), font=font)
        y += rh
    mdir = os.path.join(ROOT, 'tools', 'webgl', 'shots', 'EYE10')
    os.makedirs(mdir, exist_ok=True)
    png = os.path.join(mdir, 'facing_scan.png')
    sheet.save(png)
    print('EYE-FACING-SCAN %d species %d cells' % (len(data), CELLS))
    print('EYE-FACING-SCAN wrote tools/webgl/pilot/eye_facing_scan.json'
          ' + tools/webgl/shots/EYE10/facing_scan.png')
    sys.exit(0)


def evidence_png(stem, side, m, outdir):
    """Crosshair overlay of the chosen disc + eye band on the head-on cell."""
    if m.get('verdict') == 'skip' or not m.get('disc'):
        # VERIFY-50: NO_LEGAL_SPOT records disc=None - there is nothing to crosshair.
        return None
    cell = load_cell(os.path.join(FISH, 'turn2_%s_%s.png' % (stem, side)))
    big = np.asarray(Image.fromarray(cell).resize(
        (cell.shape[1] * UP, cell.shape[0] * UP), Image.NEAREST))
    im = Image.fromarray(big).convert('RGB')
    d = ImageDraw.Draw(im)
    cx, cy = m['disc']['pos']
    r = m['disc']['r']
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 40, 40))
    d.ellipse((cx - 2 * r, cy - 2 * r, cx + 2 * r, cy + 2 * r), outline=(255, 200, 0))
    b0, b1 = m['eye_row']['band_rows']
    d.line((0, b0, im.width, b0), fill=(40, 255, 40))
    d.line((0, b1, im.width, b1), fill=(40, 255, 40))
    p = os.path.join(outdir, 'eye_evidence_%s_%s.png' % (stem, side))
    im.save(p)
    return p


def main():
    ap = argparse.ArgumentParser(
        description='FISH-ART-10 head-on eye-readability pilot probe (report-only).')
    ap.add_argument('--species', default=None,
                    help='comma-separated subset (default: whole fish_manifest catalog)')
    ap.add_argument('--json', default=None,
                    help='output JSON path; default: tracked pilot/eye_readability_probe.json for '
                         '--fleet, tmp/eye_catalog_probe.json for the catalog/--species path '
                         '(a catalog run never clobbers the tracked fleet snapshot)')
    ap.add_argument('--evidence', default=None, metavar='DIR',
                    help='write eye-anchor overlay PNGs for every measured species into DIR')
    ap.add_argument('--fleet', action='store_true',
                    help='audit every images/fish/turn2_*_r.png sheet (skip cleaner); '
                         'print EYE-PROBE lines + one EYE-FLEET summary; exit 0')
    ap.add_argument('--gate', action='store_true',
                    help='FISH-ART-10 fleet gate (fish_gate stage): same fleet '
                         'measurement, then hold EYE_GATE_BASELINE exactly; exit = '
                         'drift count (0 = green). Writes eye_readability_gate.json')
    ap.add_argument('--file', default=None, metavar='PNG',
                    help='run the existing checks on one sheet file (control path); exit 0')
    ap.add_argument('--facing-scan', action='store_true',
                    help='FISH-ART-10-E2e read-only diagnostic: measure EVERY turn2 cell '
                         'for every fleet species (_r sheets); write eye_facing_scan.json '
                         '+ shots/EYE10/facing_scan.png; exit 0')
    ap.add_argument('--selftest', action='store_true',
                    help='run positive + negative controls (eye_readability_selftest.py) '
                         'verifying halo legality, cleared PASS anchors, fault conviction, '
                         'and sunlit domain teeth; exit 0 iff all controls pass')
    A = ap.parse_args()
    if A.selftest:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            'eye_readability_selftest', os.path.join(HERE, 'eye_readability_selftest.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        sys.exit(mod.run_selftest())
    if A.facing_scan:
        run_facing_scan()
    if A.gate:
        gate_json = A.json or os.path.join(HERE, 'eye_readability_gate.json')
        run_gate(gate_json)
    if A.fleet:
        run_fleet(A.json or PUBLISHED_JSON)
    if A.file:
        run_file(A.file)
    if A.evidence:
        os.makedirs(A.evidence, exist_ok=True)
    catalog = sorted(json.load(open(MANIFEST))['fish'])
    if A.species:
        want = [s for s in A.species.split(',') if s]
        unknown = [s for s in want if s not in catalog]
        catalog = [s for s in want if s in catalog]
        for s in unknown:
            print('WARN not in manifest catalog: %s (measured anyway)' % s)
            catalog.append(s)
    results = {}
    for stem in catalog:
        results[stem] = run_species(stem)
    # orphan sheets: turn2 art outside the catalog (info only)
    stems_on_disk = sorted(os.path.basename(p)[6:-6] for p in
                           glob.glob(os.path.join(FISH, 'turn2_*_r.png')))
    orphans = [s for s in stems_on_disk if s not in catalog]
    counts = {v: 0 for v in ('PASS', 'FAIL', 'skip', 'OUT-OF-RANGE', 'NO_LEGAL_SPOT')}
    for stem, e in results.items():
        counts[e['verdict']] += 1
        e_line = ''
        if e['verdict'] == 'FAIL':
            reasons = [e[s].get('reason', 'cell FAIL') for s in 'rl'
                       if e[s]['verdict'] == 'FAIL']
            e_line = '  <- ' + ' | '.join(dict.fromkeys(reasons))
        elif e['verdict'] == 'NO_LEGAL_SPOT':
            # VERIFY-50: unjudged, not green - print why beside the line, like a FAIL.
            reasons = [e[s].get('reason', '') for s in 'rl'
                       if e[s]['verdict'] == 'NO_LEGAL_SPOT']
            e_line = '  <- ' + ' | '.join(dict.fromkeys(reasons))
        print('%-20s %s%s' % (stem, e['verdict'], e_line))
        if A.evidence:
            for side in 'rl':
                p = evidence_png(stem, side, e[side], A.evidence)
                if p:
                    print('    evidence -> %s' % p)
    print('SUMMARY eye_readability: %d PASS, %d FAIL, %d NO_LEGAL_SPOT, '
          '%d OUT-OF-RANGE, %d skip '
          'of %d catalog species (sunlit baseline %.1f, not 1.35x own-head; '
          'turn2 sheets on disk for %d%s)'
          % (counts['PASS'], counts['FAIL'], counts['NO_LEGAL_SPOT'],
             counts['OUT-OF-RANGE'], counts['skip'],
             len(results), SUNLIT_HEAD_MAX, len(stems_on_disk),
             ('; orphans: %s' % orphans) if orphans else ''))
    out = {'law': {'head_on_cell': HEAD_ON_CELL, 'upscale': UP, 'alpha_floor': ALPHA,
                   'ring_shape_rule': RING_SHAPE_RULE,
                   'brightness_report_only': BRIGHTNESS_REPORT_ONLY,
                   'core_head_max': CORE_HEAD_MAX, 'ring_head_min': RING_HEAD_MIN,
                   'ring_disc_min': RING_DISC_MIN, 'arc_min': ARC_MIN,
                   'ring_ceil_k': RING_CEIL_K, 'eye_r_fracs': list(EYE_R_FRACS),
                   'disc_fill_min': DISC_FILL_MIN,
                   'ring_bg_max': RING_BG_MAX,
                   'ring_bg_loose_ref': RING_BG_LOOSE_REF,
                   'eye_no_legal_spot': sorted(EYE_NO_LEGAL_SPOT),
                   'gap_head_min': GAP_HEAD_MIN, 'seg_min_w': SEG_MIN_W,
                   'fuse_rel': FUSE_REL, 'eye_band': EYE_BAND},
           'counts': counts, 'orphans': orphans, 'species': results}
    # Snapshot landmine (2026-12-03): the catalog/--species schema is NOT the fleet snapshot and
    # must never land on the tracked path - a --species run used to overwrite pilot/
    # eye_readability_probe.json with catalog-shaped bytes, which is the snapshot the whole fleet
    # evidence lane replays from. The fleet path (--fleet) keeps its tracked default; the catalog
    # path defaults to gitignored tmp/ and prints where it wrote.
    json_path = A.json or os.path.join(ROOT, 'tmp', 'eye_catalog_probe.json')
    os.makedirs(os.path.dirname(json_path), exist_ok=True)
    with open(json_path, 'w') as fh:
        json.dump(out, fh, indent=1)
    print('->', json_path)
    sys.exit(1 if counts['FAIL'] else 0)


if __name__ == '__main__':
    main()
