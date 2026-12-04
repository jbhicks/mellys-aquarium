# EYE-ARTLANE — are the three eye-rule FAILs art defects, or is the rule wrong?

Report-only. Nothing here promotes art, changes a threshold, or issues a fleet verdict.

Asked by the signed V-50 word ("check the other frames before touching art") and the standing
art-lane line in `docs/APPROVALS.md` row 61: three species FAIL the shipped eye law —
garibaldi_damselfish (arc 0.094), mandarin_fish (0.184), stripebelly_puffer (0.365).

Instrument: `tools/webgl/pilot/eye_ring_anatomy.py` — 6 planted controls, attestation-first,
`--selftest` / `--species` / `--fleet` / `--panel`.

## The rule, restated exactly

The annulus is `r < Chebyshev <= 2r` on the silhouette. Pixels count as lit at or above `ring_thr`,
and `arc` is the fraction that does. From `eye_readability_probe.py` L446 / L523 / L525:

    ring_cap = head + 0.75 * (255 - head)
    ring_thr = min(215.0, ring_cap, max(1.35 * head, 2.5 * disc))

(The orchestrator's first hypothesis, `min(215, max(1.35*head, 2.5*disc))`, was missing the
`ring_cap` term. It happens to give the same number for all four species examined here, but it is
the wrong law: on a very dark head the cap binds first.)

`arc >= 0.35` clears the rung. Nothing in the rule requires the ring to *wrap* the pupil.

## Finding 1 — the rung is a coverage-of-lit-pixels test, and real eyes only partly satisfy it

Planted frames (`--selftest`), one per classifier branch, all six PASS:

    wrap            arc 0.927, 359 deg   -> RING WRAPS THE EYE
    crescent        arc 0.294, 122 deg   -> RING IS PARTIAL
    wide            arc 0.367, 150 deg   -> RING PASSES THIN      <- a crescent clears the rung
    dim             arc 0.000, 359 deg   -> THRESHOLD UNREACHABLE, paint is under the bar
    skin            arc 0.000            -> THRESHOLD UNREACHABLE, no paint either
    bright_surround arc 0.182            -> SURROUND-BRIGHTER-CAUTION

Measured on the shipped fleet, the lit paint's angular span at each species' own recorded anchor
(every arc replays to the published record before it is printed):

| species | verdict | arc | lit span | lit px (6x) | lit source px |
|---|---|---|---|---|---|
| flame_angel | PASS | 0.375 | 127° | 45 | 3 |
| hawaiian_sergeant | OUT-OF-RANGE | 0.350 | 124° | 109 | 4 |
| humuhumu | OUT-OF-RANGE | 0.375 | 150° | 78 | 4 |
| achilles_tang | PASS | 0.442 | 159° | 92 | 5 |
| saddle_wrasse | PASS | 0.365 | 202° | 76 | 4 |
| raccoon_butterfly | PASS | 0.389 | 265° | 81 | 7 |
| convict_tang | OUT-OF-RANGE | 0.370 | 273° | 228 | 12 |
| queen_angelfish | PASS | 0.658 | 287° | 300 | 11 |
| pacific_blue_tang | PASS | 0.609 | 294° | 195 | 8 |
| anthias | PASS | 0.700 | 300° | 84 | 6 |
| **garibaldi_damselfish** | **FAIL** | 0.094 | **39°** | 30 | **1** |
| **mandarin_fish** | **FAIL** | 0.184 | **71°** | 84 | 3 |
| **stripebelly_puffer** | FAIL (rung PASSES) | 0.365 | 127° | 76 | 4 |

**Every cleared eye in the fleet is a partial ring** — 124° to 300° of a 360° circle. No fish has a
wrapping annulus. So "the ring is one-sided" is not evidence of bad art; the rule never asked for
more than roughly a third of the circle, and most of the fleet clears it on 3–12 source pixels.

## Finding 2 — the three FAILs are three different problems

**garibaldi_damselfish — genuinely thin, and the source photograph proves the feature exists.** Its
whole lit fraction is **one source pixel**: 30 px in the law's 6x space, all of luma 164.6, at
x282-286, y216-221 (RGB 246/157/0, a gold fleck on the east side of the pupil). The remaining 290
annulus px read 110.0 with RGB 242/78/0 — the fish's ordinary periocular skin, measured at 110.0 /
RGB 255/78/0. The circle is 100% on the silhouette (0 off-fish px), so this is not an
anchor-on-background case.

The reference art was then measured, not just looked at, with the tracked tool — and note the route
this took, because it is the reason the command names an eye point instead of finding one: the
automatic blob detector lands on a **fin shadow** on this plate (crop inspected, and the `plate
shadow` control reproduces the failure), so under the FISH-ART-10 E1 posture applied to the reference
art, a person says where the eye is and the tool measures there:

```
.venv/bin/python tools/webgl/pilot/eye_ring_anatomy.py --photo garibaldi_damselfish --eye 1388,624
  pupil 25x23 at [1388,624] r12, luma 1.0
  paint off that body colour: ring 79% vs body 27% -> enrichment 3.0x
  the marking spans 357 of 360 degrees, carried by 826 of 1043 band px
```

The photograph's periocular marking covers **357 of 360 degrees** — it goes right round the pupil —
and the pigment is **3.0x enriched** against that fish's own flank. `shots/EYE-ARTLANE/
garibaldi_damselfish_photo_eye.png` is the crop the tool wrote of the exact disc it measured, and it
shows a complete gold iris ring. Our sheet's equivalent coverage is **99 degrees from one pixel**.

That is the strongest evidence in this file for V-52A's premise, and it reframes what the rule is
complaining about. The real animal's marking **wraps the eye** (357°) while our baked sheet lights
39° of the circle, or 99° counting the sub-threshold paint — so the gap is 9x on the lit measure and
3.6x on the generous one. The comparison that survives between a photograph and a sprite is **angle**,
not brightness: the two media have different exposures, so no luma threshold transfers, and my first
attempt here used a signed hue cut that happened to work on this fish and would have inverted on the
mandarin.

Evidence: `shots/EYE-ARTLANE/garibaldi_damselfish_r_photo_vs_sheet.png` (photo, both enlarged head
ends, the shipped frame, the law's circle) and `shots/EYE-ARTLANE/garibaldi_photo_eye.png` (the
photograph's eye at 4x).

**mandarin_fish — the lit paint is a pale blue stripe, not a ring.** 84 lit px (3 source px) over 71°,
RGB 157/184/192 at luma 159–193, with brighter-than-skin paint over 179°. The unlit remainder reads
88.4 against skin 101.2, i.e. *darker* than its surround, which is consistent with body stripes
rather than a dimmed ring. Cross-cell pigment count (exact colour, within 30 total RGB distance): the
accent exists in all five cells and is thinnest in cell 3 (17 source px) before the head-on cell
(15). So the pigment is not lost by turning head-on; it is simply never wide enough.

Its reference photograph was measured the same way, with the eye point named by a person and the crop
checked afterwards (`shots/EYE-ARTLANE/mandarin_fish_photo_eye.png` — the tool writes the crop of
exactly what it measured, and that is what caught the shadow error above):

```
.venv/bin/python tools/webgl/pilot/eye_ring_anatomy.py --photo mandarin_fish --eye 1454,635
  pupil 22x31 at [1454,635] r15, luma 3.4
  paint off that body colour: ring 96% vs body 78% -> enrichment 1.2x
  the marking spans 354 of 360 degrees ...
  CAUTION: 78% of the BODY is off-colour too
```

The crop shows a **concentric orange-then-blue ring hugging the pupil**, so the marking exists and
wraps. But 78% of this fish's flank is equally "off the body colour" — it is a maze species — so the
wrap number here is not separable from its own pattern (enrichment only 1.2x) and is reported as
visual, not numerical, evidence. That is the finding rather than a footnote: **a colour-contrast law
cannot judge this eye at all, whatever threshold it uses**; only wrapping geometry can.

**stripebelly_puffer — not a ring problem at all.** arc 0.365 **clears** the rung (it needs 0.35);
the recorded FAIL comes from the other rung, `fused band (eye row lacks bright gap)`. Any statement
that the puffer's periocular ring is defective is unsupported: its ring is the strongest of the three
against the rule's own numbers. **Treat the puffer under the fused-band rule, not here.** (No
photo-side number is claimed for the puffer: the detector found only a 3x3 sliver, so nothing was
measured there.)

## Finding 3 — the threshold is genuinely unreachable on bright heads (and only there)

| species | brightest px in the annulus | ring_thr | short by |
|---|---|---|---|
| yellow_tang | 173.0 | 203.4 | 30.4 |
| parrotfish | 172.3 | 202.0 | 29.7 |
| ornate_butterfly | 176.3 | 184.3 | 8.0 |
| green_chromis (at the human anchor, 14 px) | 146.8 | 163.0 | 16.2 |

None of the three in-domain FAILs has this signature — their thresholds are reachable (164.6 vs 154.7,
192.8 vs 152.6, 145.6 vs 120.2). So the "the numbers are too bright for the rule" story belongs to
the *out-of-range* class, and the three art-lane fails are about coverage.

## Finding 4 — the contrast ratio is not the discriminator (a correction)

Earlier this round the orchestrator claimed `ring/disc` (pupil-vs-ring contrast) was the feature the
rule was missing, on four species that agreed. **Refuted by the fleet** (`probe.json`, measured):
`saddle_wrasse` PASSES at ring/disc 1.691, *below* garibaldi's failing 1.780 and mandarin's 1.792.
Ratios do not separate pass from fail; coverage does. The four-species sample was too small, which is
the same lesson as the E1 ruling, arriving from the other direction.

## Limits of this instrument

The "brighter than its own periocular skin" test uses a band at `2r < Chebyshev <= 3.5r`. On fish whose
surround is brighter than the eye region (pacific_blue_tang: surround 157.0 vs circle 105.2;
convict_tang: 189.8 vs 123.9) that reference inverts, and a naive reading calls a passing fish
"NO RING AT ALL". The classifier therefore tests the skin-free arithmetic first and prints
`SURROUND-BRIGHTER-CAUTION` instead of a shape claim; the `bright_surround` control holds it to that.
The three art-lane readings above do not depend on the skin test — garibaldi and mandarin are both
reachable, so their classifications come from counts, spans and RGB comparisons.

## Finding 5 — the defect is upstream in the skin, so re-filming cannot fix it

The cheapest candidate answer was "the bake lost it, so re-film from the model we already own". That
was tested against the source textures before any film run, and it is wrong:

    garibaldi_damselfish_v2_skin.png  1994x1348   pixels within 60 total RGB of the eye colour: 593 (0.02%)
        spread over x12-1983 y8-1333, densest 120x120 window 43 px  -> scattered noise, not a marking
    mandarin_fish_v2_skin.png         2048x1334   same test on its pale blue: 4243 px (0.16%)
        densest window 2730 px at [1980,740], which is the head-stripe band

`shots/EYE-ARTLANE/garibaldi_damselfish_skin_eye_region.png` is the crop of that densest window: a
**fin edge highlight**, not an eye. So the garibaldi's 3D skin carries no periocular ring at all, and
the one lit pixel on the sheet is shading that happens to fall near the pupil.

Consequence for the decision: a new film run would faithfully reproduce the missing feature. The ring
has to be painted into the source skin, and then baked, so that it exists on every cell rather than
being patched into one frame.

## What this does NOT do

No fleet verdict (E1: a pixel heuristic needs human-verified anchors first). No art touched, no sheet
baked, no threshold changed, no gate edited. Relayed anchors — garibaldi `[276,215]`, puffer
`[417,151]` — remain UNVERIFIED CALIBRATION DATA: another slot reported them as human observations and
this slot never heard them. They sit on plausible eyes in the overlays, which corroborates but does not
sign them off.

## Reproduce

    .venv/bin/python tools/webgl/pilot/eye_ring_anatomy.py --selftest      # 9 planted controls
    .venv/bin/python tools/webgl/pilot/eye_ring_anatomy.py --fleet         # sheet side, attested
    .venv/bin/python tools/webgl/pilot/eye_ring_anatomy.py --photo garibaldi_damselfish --eye 1388,624
    .venv/bin/python tools/webgl/pilot/eye_ring_anatomy.py --photo mandarin_fish --eye 1454,635
    .venv/bin/python tools/webgl/pilot/eye_ring_anatomy.py --candidates --photo garibaldi_damselfish
    for x in garibaldi_damselfish mandarin_fish stripebelly_puffer; do
      .venv/bin/python tools/webgl/pilot/eye_ring_anatomy.py --species $x --panel; done

Evidence (gitignored, regenerated by the commands above): `shots/EYE-ARTLANE/artlane_fails.png`,
`shots/EYE-ARTLANE/*_photo_vs_sheet.png`, `shots/EYE-ARTLANE/*_eye_overlay.png`.

## The decision this feeds

Two of the three fails are art-side thinness (garibaldi, mandarin) and both species have 3D models on
file (`tools/fish-3d/build/gltf/garibaldi_damselfish_v2.glb`, `mandarin_fish_v2.glb`), so they can be
re-filmed without new source art. The third is a different rule. That is hub item **V-56**.

The garibaldi's reference photograph settles the direction: the feature the rule is complaining about
**exists on the real animal and wraps the eye** (357 degrees, measured by `--photo ... --eye 1388,624`),
so this is a fidelity gap in
our bake rather than a rule asking for something the fish does not have. Whether the answer is to
repaint the ring, re-film from the v2 model, or wait for the re-derived rule under V-52A/V-53 is an
art-promotion decision and therefore a human word.
