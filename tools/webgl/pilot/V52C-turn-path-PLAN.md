# V-52C — why three fish have no head-on frame, and what it would cost to give them one

Plan only. Nothing was baked, filmed, re-exported or edited to produce this file; every number below
was printed by a command that is quoted with it. Decision belongs to the human (hub **VERIFY-54**);
options B and C each need a separate word (new source art / changing what the eye law judges).

Raised by: `docs/APPROVALS.md` row 61 (V-52 signed A-then-C). Measured basis re-verified by the
orchestrator on 2026-12-03 after the implementing slice ran out of steps with the evidence captured
and this file unwritten.

## MEASURED BASIS

Per-cell content width in the tracked shipped bytes (own measurement, alpha > 64, right-hand sheets):

```
clown_wrasse       [131, 113, 88, 49, 28]   turn2_clown_wrasse_r.png
pyramid_butterfly  [101,  87, 68, 36, 22]   turn2_pyramid_butterfly_r.png
spotfin            [ 96,  84, 64, 35, 21]   turn2_spotfin_r.png
```

The law judges cell 4 (`HEAD_ON_CELL = 4` in `tools/webgl/pilot/eye_readability_probe.py`), which is
the 28 / 22 / 21 px column. Re-derivable with `pilot/eye_other_frames.py` (writes
`tools/webgl/shots/EYE-OTHER/other_frames.txt`), which records all three as `NO FACE`.

These are not filmed frames. `tools/fish-photo/swim.py:build_turn2` (L313) states its own law: *"Same
cosine foreshortening + recede-shade law as build_turn, but emitting..."* — five yaw "cells" are the
**same flat side-profile card squashed by cos(yaw)**, so at 90 degrees the cell is a narrow band of a
profile. The measured widths agree: 0.207 x 135 = 27.9 against a measured 28 for clown_wrasse.

Upstream, there is nothing frontal to film:

```
clown_wrasse       (no .glb anywhere in the tree)
pyramid_butterfly  (no .glb anywhere in the tree)
spotfin            tools/fish-3d/build/gltf/spotfin.glb, spotfin_v24.glb,
                   tools/fish-3d/models/spotfin_butterflyfish_-_chaetodon_ocellatus.glb
```

`find . -name "*<stem>*.glb"` for each stem. Spotfin's two build GLBs pass
`pilot/fish_topology_probe.py` (0% odd-parity rays), so frontal geometry exists for one of the three
and for the other two it does not exist at any stage of the pipeline. All three are direct-2D
photo-route species, and the 2026-11-27 re-film decision recorded them as staying on the 2D route
while 18 species went to the 3D bend chain.

**The runtime already refuses to show the sliver.** `source/main.brs:985` `faceYawCapDeg` returns
45.0 for clown_wrasse, pyramid_butterfly and spotfin, and the cell index is `Int(45 / 22.5) = 2`.
Cell 4 is never presented on a screen. Verified by reading the shipped function, and witnessed as
YC1-LAW PASS in the turn-cap round.

## ROOT CAUSE PER SPECIES

| species | sheet cell widths (c0..c4) | where the frontal view is lost | 3D source? | runtime cap |
|---|---|---|---|---|
| clown_wrasse | 131, 113, 88, 49, **28** | never existed: sheet is one profile card cos-squashed into 5 cells | none | 45 deg |
| pyramid_butterfly | 101, 87, 68, 36, **22** | same | none | 45 deg |
| spotfin | 96, 84, 64, 35, **21** | same, but a healthy GLB sits unused beside it | yes (2 build GLBs, probe PASS) | 45 deg |

So the honest answer to "fix the turn path" is: there is no turn path here to fix. For two of the
three there is no third-dimensional source at all, and for the third one exists and is unused. The
`NO FACE` label is a curated adjudication table in the probe, not a face detector that failed, which
is why it is stable and why it is not an art defect.

## OPTIONS

**A — spotfin: film a real frontal frame from the GLB that already passes.**
Files: film via `tools/webgl/fish-3d` turn2 film run (`fleet_turn2_film_run.py spotfin`, then the
turn2 bake), output candidate into `tools/fish-3d/out/` with `--no-provenance`.
Cost: one film run, one bake, then `pilot/fish_gate.py` (six stages) and the legend gate, because any
sheet change re-renders the fleet contact sheet.
Acceptance (mechanical, expected literal output):
- `turn2_check.py` prints `PASS spotfin` for all 22 rungs it scores for one species;
- re-running the width measurement above prints a cell-4 width in the same order as c3 (a frontal
  silhouette), not 21;
- `pilot/eye_other_frames.py` moves spotfin from `NO FACE` to a measured verdict.

> **ACCEPTANCE CORRECTED BY MEASUREMENT, 2026-12-04 (A duty), before any candidate was graded.** Two of
> the three lines above cannot be run as written, and the second one cannot be *true*.
> - The width line is impossible on geometry. A laterally flat fish seen dead-front is a tall sliver, not
>   a c3-like silhouette: the shipped negative measures 184x702, i.e. **16.8 px** at the 64 px cell height,
>   and a bend-pinned re-film reproduces exactly that 184 px, while its own broadside cell is 96 px. Grading
>   on width would have convicted a correct film run. **Width is now reported, not required**; the eye is the
>   test. The human chose route A, and the acceptance literal was the orchestrator's, so this needs no word.
> - `pilot/eye_other_frames.py` takes only `--selftest` and reads tracked art, so it cannot grade an unbaked
>   candidate. Acceptance-design fault in this plan, not an art defect. The candidate is graded by the
>   eye-zone probe in `shots/V54/` instead.
> - A named rig limit now applies to every film run made after 2026-11-27: the shader C-bend (`uTurnYaw`) is
>   applied at *every* requested yaw, so the pose photographed is not the pose asked for unless the uniform is
>   pinned to 0 (control: `tmp/v54/nobend_probe.py`, 0 px delta on all three shipped poses when pinned).
> **And route A's answer is NO for the spotfin:** with the bend pinned off, the dead-front render carries no
> pupil marks at its left or right edges, where two eyes must sit — that species' eye is paint on the SIDE of
> the head, so a camera in front of it never receives it. Details: `docs/APPROVALS.md` rows 67 (V-54) and
> 69 (V-60), `shots/V54/headon_readings.txt`.

**B — clown_wrasse + pyramid_butterfly: new frontal source art.**
Front-view reference photo (licensed, provenance into `tools/fish-3d/CREDITS.md`) → cutout → a
`build_turn2` that accepts a frontal card instead of squashing a profile card. This is not a
re-sculpt; it is new source art, and new source art is an explicit human decision, plus a bake, the
six-stage gate and a legend regeneration.

**C — codify the exclusion instead of chasing it.**
Keep the bytes. Record `NO FACE` as a documented exclusion class with the named reason: *no 3D source
exists; cell 4 is 2D foreshortening by construction; the runtime caps these three at 45 degrees so the
sliver never presents.* Precedent for adjudicating rather than measuring: `flame_angel` (also
direct-2D) is judged at cell 3 through `ADJ_HEAD_ON` rather than cell 4.
Cost: one registry change plus a printed reason, and the eye law stops implying these three are
suspected defects. Acceptance: `eye_readability_probe.py --fleet` prints the reason next to each of
the three, and the fleet line separates "excluded, named reason" from "unjudged".
**C changes what the gate judges, so it needs the human's word even though it touches no art.**

## RECOMMENDED

**A + C, and hold B.**

- **A for spotfin**, because it is the only one of the three where a frontal frame can be produced
  from bytes we already own and that already pass topology. It is a candidate, not a promotion, so
  it costs no art decision to *see* it.
- **C for clown_wrasse and pyramid_butterfly**, because the alternative is inventing a frontal view of
  a fish we only have in profile. Manufacturing a face from a squashed profile is exactly the "wrong
  fish" failure the gate exists to catch, and the device never shows these frames anyway.
- **B stays on the shelf** unless a licensed frontal photo of either species turns up. When it does,
  it is a normal art lane, not a re-sculpt.

Note the asymmetry that makes this cheap: the eye law is the only thing that wants these frames. The
runtime, the legend and the viewer do not.

## RISKS

- A re-bake touches a shipped sheet, so it drags the full gate chain: `fish_gate.py`, legend
  regeneration, and a fresh tone check against the source photo. A perfectly-formed new cell can still
  be the wrong fish — measured twice in this project's history.
- C risks reading like a lowered gate. It is not a threshold change: the fish move from "unjudged" to
  "not judgeable, here is why", and the reason is printed every run so it cannot rot into a silent
  green.
- Anything that changes yaw presentation interacts with the promoted 45-degree cap and YC1-LAW; a
  spotfin frontal cell would make the cap moot for that species, which is a behaviour change and its
  own witness item.

## WHAT I DID NOT TOUCH

No sheet, GLB, bake log, manifest, provenance table, gate script or runtime file was modified. The
only file written is this plan. The commands quoted were run read-only against tracked bytes, plus
`eye_other_frames.py`, whose output is a gitignored review artifact under `tools/webgl/shots/`.
