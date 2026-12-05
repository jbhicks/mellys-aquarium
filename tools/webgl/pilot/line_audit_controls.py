#!/usr/bin/env python3
"""line_audit_controls.py - build the anchors frame_line_audit.py must be judged against first.

WHY. `frame_line_audit.py` is a pixel heuristic over a whole frame, and this repo has already been bitten once
by letting such a probe convict the fleet: FISH-ART-10 E1 measured 15 of 21 "fails" as faults of the probe, not
of the fish. So before a `FLAGGED` line means anything, the probe is pinned at both ends:

  SYNTHETIC (exact lengths known) - a flat grey sheet with drawn edges whose true lengths are known to the pixel:
      a 440 px horizontal, a 453 px diagonal that another line crosses at its middle (so the detector has to look
      through an occluder to report it as ONE edge), a 300 px line with a deliberate 26 px gap, and a 100x50 box.
      Without this, a detector that "finds a line" cannot be shown to have found the RIGHT line.

  PLANTED (real reef background) - four straight features drawn into an ordinary witness frame, none touching a
      border: a hard opaque line, a 1-in-8 hairline, a 4-row anti-aliased step edge, and a LEVEL STEP (everything
      below one row shifted 14 luma across 69% of the width). If the audit misses the hard one it is blind; if it
      cannot rank hard above faint above soft it has no scale.

  UNTOUCHED (the same frame, nothing drawn) - what the reef itself contributes, so "the reef has straight edges"
      cannot be mistaken for "the audit found a plane edge".

Three of these controls are corrections of my own drawing, not of the detector, and all three are worth keeping:

  * the soft edge was first drawn as a SYMMETRIC BUMP (0.28/0.55/0.28 of white). A bump is not a plane edge: its
    centre row has a vertical gradient of 2 luma, i.e. no edge at all. It is now a monotone STEP, which is what
    an alpha-blended plane edge actually produces.
  * the diagonal is crossed by the horizontal line, which is exactly why the ray probe needed gap tolerance, and
    the gapped line below pins that behaviour so it cannot regress into accidental luck.
  * the "faint seam" turned out to be a HAIRLINE, and a hairline is not a seam: a seam changes level once and
    stays, so the rows above and below are calm, while a hairline's own return path makes those rows loud. The
    audit's step test rejects the hairline for that reason (measured: sharpness ~1, bar 4), which is correct
    behaviour, so the hairline is evidence only, and the level step is the control. Its non-detection by the line
    test at the default gradient floor (12 luma against a 28 ridge threshold) is a measured sensitivity limit.

All files go to tools/webgl/shots/ so the audit reads them exactly as it reads any witness frame.

usage: python3 .venv/bin/python tools/webgl/pilot/line_audit_controls.py
"""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, "..", "shots")
SRC = os.path.join(SHOTS, "WIT-B-wide.png")

# (d) THE STEP the law is actually about: a horizon seam. Everything below one row is shifted by a constant luma,
#     so the change happens ONCE and stays - which is what distinguishes it from (b), a hairline. Measured: a
#     hairline is NOT a step (its own return path makes the neighbouring rows loud), so this is its own control.
LVL_Y, LVL_X0, LVL_X1, LVL_LUMA = 565, 200, 1080, 14

# the geometry this file commits to; frame_line_audit.CONTROLS must agree with it
HARD = ((360, 300), (700, 300))                       # 340 px, opaque
FAINT_Y, FAINT_X0, FAINT_X1 = 380, 420, 779           # 360 px, 1 white in 8
STEP_Y0, STEP_X0, STEP_X1 = 469, 520, 899             # 380 px, alpha .25/.5/.75/1 over four rows
SYN_H = ((100, 200), (540, 200))                      # 440 px
SYN_DI = ((80, 360), (420, 60))                       # hypot(340,300) = 453 px
SYN_GAP = ((20, 340), (319, 340), (147, 173))         # 300 px end to end, 26 px hole
SYN_BOX = (200, 40, 300, 90)                          # 100 px and 50 px edges


def blend(px, colour, frac):
    return tuple(int(a * (1 - frac) + b * frac) for a, b in zip(px, colour))


def main():
    if not os.path.exists(SRC):
        print("no source frame at %s - run pilot/witness_pass.py first" % SRC, file=sys.stderr)
        return 2
    base = Image.open(SRC).convert("RGB")
    planted = base.copy()
    d = ImageDraw.Draw(planted)
    # (a) hard: fully opaque, the case no detector may miss
    d.line([HARD[0], HARD[1]], fill=(255, 255, 255), width=1)
    # (b) subtle: a faint seam, one part line in eight parts underlying picture
    for x in range(FAINT_X0, FAINT_X1 + 1):
        for y in (FAINT_Y, FAINT_Y + 1):
            planted.putpixel((x, y), blend(planted.getpixel((x, y)), (255, 255, 255), 1 / 8))
    # (c) soft: a real anti-aliased STEP, alpha rising monotonically across four rows and staying up -
    #     that is the profile of a plane edge the rasteriser half-covered, not a bright bump on the water
    for row, frac in enumerate((0.25, 0.5, 0.75, 1.0)):
        for x in range(STEP_X0, STEP_X1 + 1):
            y = STEP_Y0 + row
            planted.putpixel((x, y), blend(base.getpixel((x, y)), (255, 255, 255), frac))
    # (d) a horizon seam: everything below LVL_Y shifts by a constant luma and STAYS shifted, across 69% of the
    #     width - the shape the second law is about, and measurably not the same object as (b), a hairline
    for y in range(LVL_Y + 1, min(base.height, LVL_Y + 26)):
        for x in range(LVL_X0, LVL_X1 + 1):
            planted.putpixel((x, y), tuple(min(255, v + LVL_LUMA) for v in base.getpixel((x, y))))
    out_p = os.path.join(SHOTS, "WITTEST-planted.png")
    out_c = os.path.join(SHOTS, "WITTEST-baseline.png")
    planted.save(out_p)
    base.save(out_c)

    # the exact-length sheet: every reported length here can be compared with the length that was drawn
    sheet = Image.new("RGB", (640, 400), (128, 128, 128))
    ds = ImageDraw.Draw(sheet)
    ds.line([SYN_H[0], SYN_H[1]], fill=(255, 255, 255), width=1)
    ds.line([SYN_DI[0], SYN_DI[1]], fill=(250, 250, 250), width=1)
    (gx0, gx1) = SYN_GAP[2]
    ds.line([(SYN_GAP[0][0], SYN_GAP[0][1]), (gx0 - 1, SYN_GAP[0][1])], fill=(245, 245, 245), width=1)
    ds.line([(gx1 + 1, SYN_GAP[0][1]), (SYN_GAP[1][0], SYN_GAP[1][1])], fill=(245, 245, 245), width=1)
    ds.rectangle(list(SYN_BOX), outline=(240, 240, 240))
    out_s = os.path.join(SHOTS, "WITTEST-synthetic.png")
    sheet.save(out_s)

    print("synthetic -> %-22s 640x400: horizontal %d px, diagonal %d px (crossed by the horizontal at x=255), "
          "gapped line %d px with a %d px hole, box %dx%d"
          % (os.path.basename(out_s), SYN_H[1][0] - SYN_H[0][0],
             round((SYN_DI[1][0] - SYN_DI[0][0]) ** 2 + (SYN_DI[1][1] - SYN_DI[0][1]) ** 2) ** 0.5,
             SYN_GAP[1][0] - SYN_GAP[0][0], SYN_GAP[2][1] - SYN_GAP[2][0],
             SYN_BOX[2] - SYN_BOX[0], SYN_BOX[3] - SYN_BOX[1]))
    print("planted   -> %-22s hard %d px at y=%d, hairline %d px at y=%d (1-in-8), step edge %d px at y=%d..%d, "
          "level step %d luma across x%d..%d at y=%d"
          % (os.path.basename(out_p), HARD[1][0] - HARD[0][0], HARD[0][1],
             FAINT_X1 - FAINT_X0 + 1, FAINT_Y, STEP_X1 - STEP_X0 + 1, STEP_Y0, STEP_Y0 + 3,
             LVL_LUMA, LVL_X0, LVL_X1, LVL_Y))
    print("baseline  -> %-22s nothing drawn" % os.path.basename(out_c))
    return 0


if __name__ == "__main__":
    sys.exit(main())
