# Direct-2D species audit (P1)

**2026-11-15.** Route decision and candidate list live in
[fleet-palette-and-species](fleet-palette-and-species.md). This audit records the
reference checks and the first built candidate.

> **STATUS CORRECTION 2026-11-22 (row-12 closure — read before the "Not
> promoted" lines below, which are dated snapshots, not current state):**
> the direct-2D route SHIPPED. Forensics on the tree: spotfin was promoted
> 2026-11-19 (`9a8cd3c` art: swim + turn2 + v1 turn from the Jacobson
> CC BY 4.0 reference) and re-armed in the runtime roster the same night
> (`ebf8078`, weight 8, fleet gate 20/20) — it rides the DEPLOYED v0.25.30.
> The 2026-11-21 FISH-ART-05 profile audit that re-opened APPROVALS row 12
> measured the ORPHANED LOFT GLB and repeated the retired hold-out wording;
> its roster claim was two days stale when written. Re-measured on the
> SHIPPED sheet tonight: dorsal-ramp band (f15) column-span 0.844 vs the
> keying-free provenance alpha 0.814 — ratio 1.04, inside law; every gate
> fraction agrees within ±7%. The audited defect exists only in the
> pre-promotion geometry. Row 12 CLOSED; A/B frame
> `shots/SPOTFIN-direct2d-AB.png` (legacy loft vs shipped), hub card
> "spotfin-audit". Per-candidate truth: spotfin SHIPPED (above); milletseed
> + pyramid butterflyfish SHIPPED; Hawaiian sergeant shipped via its own
> direct-2D cutout after the Commons rejection (see
> fleet-palette-and-species census 11-20); pink maomao promotion word given
> 11-22 — chain CLOSED: promoted `7440bc6` (24th species, fleet roll ALL
> GREEN), shipped in v0.25.31 and witnessed on-device 11-22.

## Why this route

The photo-loft inflates a side silhouette by an image-column thickness law. For
a tall, laterally compressed fish that produces a rounded disc; the spotfin is
the known case (pale balloon with a yellow fringe). The direct-2D cutout keeps
the photographed outline: `cutout.py` keys a clean side-on photo, `swim.py`
warps it into the game sheet, and the sheet gates validate the result.

## Reference audit — correctness before sourcing

Every candidate must be a **Hawaiian** species before it earns a reference; an
Indo-Pacific or Caribbean lookalike is not admissible without an explicit
ruling. The palette table's candidates include several wrong taxa/Hawaii
statuses, found while building this audit:

| role | candidate in palette story | Hawaii / taxonomy check | action |
|---|---|---|---|
| deep-body case (built) | spotfin butterflyfish *Chaetodon ocellatus* | **Caribbean, not Hawaiian.** Already in the fleet as legacy art | roster decision; the direct-2D rebuild below is the reference case |
| small green/cyan | green chromis *Chromis viridis* | Indo-Pacific; not the Hawaiian green chromis | source a Hawaiian *Chromis* (*C. vanderbilti* / *C. ovalis*) |
| small green/cyan | blue-green chromis *C. punctipinnis* | **eastern Pacific (Baja), not Hawaiian** | reject for this reef |
| small green with bars | Pacific sergeant *Abudefduf vaigiensis* | Indo-Pacific lookalike; the **Hawaiian sergeant is *A. abdominalis*** | use *A. abdominalis* |
| small blue-green + yellow | goldbelly damsel *Pomacentrus auriventris* | **Indo-Pacific (Australia/Indonesia), not Hawaiian** | choose a Hawaiian damsel (*Plectroglyphidodon* etc.) |
| white with orange/blue | pyramid butterflyfish *Chaetodon auriga* | **wrong ID** — *C. auriga* is the threadfin butterflyfish; the pyramid is ***Hemitaurichthys polylepis*** (Hawaiian) | correct the taxon before sourcing |
| yellow/black endemic | milletseed butterflyfish *Chaetodon miliaris* | Hawaiian endemic ✓ | source reference |
| magenta | banded anthias / pink maomao | pink maomao *Caprodon schlegelii* is Hawaiian; "banded anthias" needs a species | **SPECIES PINNED 2026-11-20 — audit claim corrected: *C. schlegelii* is the sunrise perch (SE Indian/western Pacific), NOT Hawaiian. The Hawaii-resident pink maomao is *C. longimanus* (IUCN resident list incl. Hawaiian Is., Mundy 2005; anti-tropical, 1–400 m). Film source adopted (CC BY 2.0 Gratwicke, CREDITS); temperate/deep ecology = orchestrator roster ruling before art round.** |

Reference acceptance (from the palette story): **source-clean (CC BY / CC0
with attribution, or AI-generated with logged prompt/model/service/date),
side-on, level, unblemished, typical individual**, resolution at least the
target frame cell, nose side recorded.

## First candidate — spotfin direct-2D cutout (built)

- **Reference:** `tools/fish-photo/src/spotfin_butterflyfish_jacobson.jpg`
  (774×534). Commons "Chaetodon ocellatus 325258505", photograph by Pauline
  Walsh Jacobson, **CC BY 4.0** (lineage in `tools/fish-3d/CREDITS.md`).
- **Cutout:** `tools/fish-photo/cut/spotfin_jacobson.png` (build artifact),
  produced by
  `python tools/fish-photo/cutout.py tools/fish-photo/src/spotfin_butterflyfish_jacobson.jpg tools/fish-photo/cut/spotfin_jacobson.png --transl 1`.
- **Measured:** 731×493; alpha coverage 237,558 px; **fill-of-bbox 0.687**;
  holes 409 px (0.17%); **no edge contact**; cutout-vs-photo bright-mask IoU
  0.841.
- **Shipped comparison (as measured 2026-11-21):** `images/fish/spotfin_r.png` was then
  2400×71 (24 cells of 100×71), fill min 0.576 / median 0.647 / max 0.722. Its fill is healthy — the
  loft defect is the **silhouette shape**, so a fill gate alone cannot catch
  it. The cutout carries the photographed outline.
- **Shipped bytes now (measured 2026-11-30):** `spotfin_r.png`/`_l.png` are **1200×73 = 12
  cells of 100×73** — the cell height moved when the direct-2D sheet was promoted, and the
  V-38 F12 diet halved the count; fill was not re-measured here, so the 2026-11-21 numbers
  above belong to the sheet they were taken from, not to the current bytes.
- **Montage:** `tools/webgl/shots/direct2d/spotfin_direct2d_candidate.png`
  (reference | cutout on checker | alpha mask), also on the shared drive under
  `evidence/direct2d/`.

## First sheet candidate — spotfin direct-2D swim sheet (built)

- Built with `swim.py`: `FRAME['spotfin'] = (100, 71)` (the shipped cell) and
  `SPECIES['spotfin'] = style(TAIL)`, `--frames 24 --fill-holes`.
- Sheet: **2400×71, 24 cells**, fish 93×62 px, ped 0.84, 215 KB/dir.
- Contract: **24 distinct cells, L/R mirror 24/24, no border contact, no corner
  leaks, fill 0.683–0.704**.
- **Recipe is 24f-era — do not copy the frame count.** `--frames` now follows the runtime
  law (`fishFrames()`, 12 since the V-38 diet): a 24-cell sheet is not what the shipped
  slicer divides, and because the cell size did not change the mismatch cannot raise — it
  silently ships double-width sheets. See `tools/webgl/pilot/frames_law.py`.
- Hole repair: the raw sheet first read `membrane dust x73` (enclosed specks
  created by the warp/downscale). `--fill-holes` now fills the cutout's enclosed
  keying holes, drops <4 px alpha islands, and closes/fills the post-warp
  specks. Final sheet-space probe: **dust 0, big 0, body 0, edge_contact
  [0,0,0,0], clean sheets 26/26, 13 species 0 fail**.
- `zip_verify_art`: **56 checked, 0 mismatch, 0 gate-fail**.
- `fish_gate --photo`: the first candidate failed **only `sholes`** (dust 73);
  after the repair that probe passes. The other 13 stages passed on the same
  candidate (topology, finattr, axis, eyefacing, **facing**, **gait**,
  **pigment**, landmarks, idmarks, ship, photo, tank, holes). The photo stage
  notes the spotfin tone reads crushed after our own grade is removed — its
  photo mask is 38% glare, marked unreliable. The full gate was not re-run on
  the final two-pixel variant; the failing stage is the repaired probe, and the
  other stages are unchanged by two filled specks.
- Candidate sheets: `tools/webgl/shots/direct2d/spotfin_r.png` / `_l.png` and
  the shared drive under `evidence/direct2d/`. **Not promoted.**

## Turn sheet — direct-2D v1 turn (built)

`swim.py --turn` bakes the 3-cell v1 turn sheet (`turn_<name>_r/_l.png`) from
the same fitted swim pose: cosine foreshortening at 28/58/85° with a mild
recede shade, head-on width clamped at 0.22 (the shipped v1 sheets' head-on
width) so the 85° cell stays readable.

Measured (`turn_spotfin_r.png`, cell 100×71):

| cell | yaw | content | margins L/R/T/B | edge | holes (α≤8) | mirror | tone vs swim cell0 |
|---|---|---|---|---|---|---|---|
| 0 | 28° | 79×63 | 11/10/3/5 | 0 | 0 | byte-exact | 0.965 |
| 1 | 58° | 47×63 | 27/26/3/5 | 0 | 0 | byte-exact | 0.938 |
| 2 | 85° | 20×62 | 40/40/3/6 | 0 | 0 | byte-exact | 0.923 |

Widths shrink monotonically 79 → 47 → 20 (the v1 foreshortening law; shipped
88 → 58 → 22, so the shapes agree within a few px). Tone stays inside the
0.85–1.07 sheet law with no review flag.

**Full gate on the final swim + turn bytes** (`fish_gate --photo`, candidate
installed and packaged): exit 0, `clean sheets 26/26`, `holes (sheet space)
13 species 0 fail`, `tank fidelity gate: OK`; `zip_verify_art` 56 checked
0 mismatch; `turn2_check` PASS (no v2 leak). Shipped art restored afterwards
(`spotfin_r.png` back to `1753f8c9…`).

Candidate pair: `tools/webgl/shots/direct2d/` and `evidence/direct2d/`
(`spotfin_r/_l`, `turn_spotfin_r/_l`). **Not promoted.**

## Second candidate — milletseed butterflyfish (Hawaiian endemic)

- **Reference:** `tools/fish-photo/src/milletseed_butterflyfish_irvine.jpg`
  (1500×976 crop of a 2048×1463 frame), Commons
  "Chaetodon miliaris 502143413.jpg" by **Thomas Irvine, CC BY 4.0**.
  Rejected alternatives from the same category survey: `…343604213.jpg` (cello,
  CC BY 4.0) keyed the reef into the matte (background reef projected onto the
  fish↔background line; opaque grey blobs around the body), and the CC BY-SA
  Seattle Aquarium frames would carry ShareAlike into the derivative art.
- **Cutout:** 1459×887, fill-of-bbox **0.693**, **0 holes**, **no edge contact**.
  Pigment audit of the cutout core: mean saturation **0.693**, yellow-share
  **0.732**, dark-share 0.013 — a vividly pigmented individual, unlike the
  washed-out spotfin reference.
- **Sheets** (`FRAME['milletseed_butterfly'] = (105, 85)`, the raccoon
  butterfly's disc-body cell, `style(TAIL)`, `--frames 24 --fill-holes --turn`):
  - swim 2520×85, **24 distinct cells**, L/R mirror **24/24**, no border
    contact, fill **0.679–0.714**, gate-law holes (α≤8) **0**;
  - turn 3 cells 28/58/85°, content **84×60 / 50×60 / 22×60**, byte-exact
    mirror 3/3, no edge, gate-law holes 0, tone **0.967 / 0.942 / 0.934** of
    swim cell 0 (inside the 0.85–1.07 law).
- **Gates** (`fish_gate.py milletseed_butterfly --photo --skip-zip`, candidate
  installed and packaged):
  - `finattr`, `axis`, `eyefacing`, `facing`, `gait`, `idmarks`, `holes`,
    `sholes` **PASS** (clean sheets 2/2, sheet-space holes 0 fail);
  - `pigment` **PASS** — photo head-dark 0.181 vs sheet 0.181, keep **100%**
    (registration ncc 0.96);
  - `landmarks` **PASS** — ncc 0.96; band keep 86%, rear-dorsal keep 267%,
    rear-ventral keep 110%;
  - `photo` tone — sheet 155 vs photo 150, **ratio 0.93**, flagged "genuinely
    crushed after our own grade is removed" (the same review flag the shipped
    humuhumu / raccoon / puffer rows carry);
  - `topology` **SKIP (no GLB)** — a direct-2D species has no 3D model;
  - `tank` **FAILED (no shot)** — the stage needs a studio J capture of the
    species, which cannot exist without a GLB. Reported as N/A-by-construction,
    **not** a pass; it is the one stage that cannot run for this route.
- **Registration:** the species was added to `fish_photo_fidelity.CATALOG` and
  `PHOTO_ALIAS` (`milletseed_butterfly → milletseed_butterflyfish_irvine`) so
  the pigment/landmark/photo laws actually measure it instead of skipping "no
  photo". Absent art produces no row, so the shipped fleet is unaffected.
- **Montage:** `/tmp/opencode/milletseed_candidate.png` and the shared drive
  (reference | swim frames 0–5 | turn cells).
- **Not promoted:** not in `images/fish/`, not in the runtime catalog, so
  `zip_verify_art` stays at 56 checked / 0 dead art.

## Reference rejected — Hawaiian sergeant (*Abudefduf abdominalis*)

The audit's replacement for the non-Hawaiian *A. vaigiensis* was surveyed on
Commons (category + full-text, 6 candidate files). **No candidate passes the
acceptance law**, measured:

| Commons file | License | Size | Measured outcome |
|---|---|---|---|
| `Abudefduf abdominalis 122817737.jpg` (jeyre) | CC BY 4.0 | 2048×1535 | best specimen (side-on, level, bars clean, nose right) but the matte keeps the **coral/rock fringe opaque**: cut 1881×783, fill 0.596, 925 holes, and a mottled olive halo around head, belly and tail base that is plainly visible at the 90×70 cell |
| `Abudefduf abdominalis 5990377.jpg` (psweet) | CC BY-SA 4.0 | 600×434 | two washed-out individuals on reef rock; 600 px is the floor for a 90 px cell and the key cannot separate the rock |
| `Abudefduf abdominalis by NPS.jpg` / `… 1.jpg` (Bryan Harry) | Public domain | 504×379 / 504×348 | clean dark background but dark, cyan-cast, low-resolution frame; cut 355×151 — the art would inherit the cast (the audit's washed-out-reference failure mode) |
| `Corl0096 (28009595452).jpg` | CC BY 2.0 (NOAA) | 4000×3000 | habitat frame; `cutout.py` returned the whole 4000×2658 image with 219,637 holes and edge contact — no separable subject |

Three materially different repairs were tried on the best candidate before
stopping (the repo's correction-loop cap): `--transl` 0 vs 1 (no change),
"trust-core" alpha clean-up (the fringe is **opaque**, so nothing to clean —
measured: 0% of the fringe is soft alpha), and morphological opening at radius
2–9 px (fringe survives, 98.8–99.9% of the mask retained). The fringe is real
coral geometry behind the fish, not keying noise, so no alpha heuristic removes
it: it needs a manual/segmented mask.

Evidence montage: `evidence/direct2d/REJECTED_reference.png` (reference |
cutout with the opaque fringe | the resulting 90×70 cell).

**Outcome (update 2026-11-20):** alternative 3 (Hawaiian chromis) surveyed to
completion and the WHOLE legal pool rejected at the source — the Williams
"Copyrighted free use" photos are alcohol specimens (washed class), NOAA's
*C. ovalis* PD photo is a juvenile, NPS's is small in-habitat; license reading
+ full outcome in DECISION-LOG 2026-11-20. Sergeant and taxon-correct chromis
now wait on the same human-browser iNaturalist sweep for CC laterals over open
water (added to the standing browser list).

**Outcome:** the sergeant stays unsourced. Alternatives, in order of preference:
1. a different Commons/iNaturalist individual with water rather than reef behind
   the body (the almost-empty perfect candidate: flat open-water background);
2. an explicit manual mask for `122817737` (a segmented outline, reviewed, like
   the `--dark-ink` retone precedent);
3. a different audited species (Hawaiian green chromis *Chromis vanderbilti* is
   the next candidate and is usually shot against open water).

## Third candidate — pyramid butterflyfish (*Hemitaurichthys polylepis*)

- **Taxonomy first:** the palette story called this "*Chaetodon auriga*", which
  is the threadfin butterflyfish; the pyramid is *Hemitaurichthys polylepis*.
  The corrected taxon is what was sourced.
- **Reference:** `tools/fish-photo/src/pyramid_butterflyfish_zerpe.jpg`
  (2398×1799 stored at 1600×1200), Commons "Pyramid butterflyfish
  (Hemitaurichthys polylepis) (49605552652).jpg", **Rickard Zerpe, CC BY 2.0**.
  The Hawaiian PMNM frames (Public domain, French Frigate Shoals) are schools:
  two crops were measured and both overlap a neighbour or run off-frame, so the
  single-specimen Zerpe frame was adopted and the Hawaiian frames recorded as the
  fallback if a Hawaiian-locality cut is ever needed.
- **Cutout:** 1158×775, fill-of-bbox **0.724**, 1592 enclosed holes (0.18%,
  filled by `--fill-holes`), no edge contact. Core: saturation 0.302, white
  65.0%, orange 27.9%, dark 4.0% — the species' white body with orange
  dorsal/anal and darker face.
- **Sheets** (`FRAME['pyramid_butterfly'] = (105, 85)`, `style(TAIL)`,
  `--frames 24 --fill-holes --turn`): swim 2520×85, **24 distinct cells**,
  L/R mirror **24/24**, no border contact, gate-law holes **0**, fill
  **0.721–0.749** (the upper end of the 0.4–0.75 band); turn 28/58/85° content
  **83×66 / 50×66 / 22×66**, mirror 3/3, tone **0.965 / 0.936 / 0.914**.
- **Gates** (`fish_gate.py pyramid_butterfly --photo --skip-zip`, candidate
  installed and packaged): finattr/axis/eyefacing/facing/gait/idmarks/holes/
  sholes **PASS** (clean sheets 2/2); `pigment` **PASS** (photo head-dark 0.252
  vs sheet 0.280, keep 111%, ncc 0.89); `landmarks` **PASS** (ncc 0.89).
- **Gate limit — named 2026-11-16, FIXED the same day:** the `photo` tone row
  read "genuinely WASHED" (sheet 119 vs photo 159) with a fitted g of **16.68**
  and excluded ends. That verdict was void: the reference is near-black studio
  water, so the photo mask must carry some background and its luminance
  distribution is not the animal. The fix adds an **art-side validity test**
  (`fish_photo_fidelity.cutout_fidelity`): when a keyed cutout exists and the
  sheet reproduces it — gamma **0.85–1.10**, median **0.95–1.05** — the level
  and ends verdicts print `LEVEL VERDICT VOID (sheet reproduces its keyed
  cutout: g …)`. Measured on the three candidates: spotfin **g 0.942 / med
  1.006**, milletseed **0.909 / 0.992**, pyramid **0.932 / 1.019**. The rule is
  measured, not chosen: a LANCZOS downscale + `swim.py`'s grade costs 0.89–0.99
  gamma, while a real wash lands ~0.57.
  It cannot silence a real fault: `pilot/photo_cutout_control.py` drives the same
  sprite in-band (g 1.002) and doctored (0.601 washed, 1.602 crushed) and fails
  if the doctored cases ever land inside the band. The 13 shipped species rows
  are byte-identical before and after the change (no cutout on disk for 3D art,
  so the rule cannot apply to them).
- **`topology` SKIP (no GLB)**, **`tank` N/A** (no studio capture) — the two
  stages this route cannot run.
- **Not promoted:** not in `images/fish/` or the runtime catalog; `zip_verify_art`
  stays 56 checked / 0 dead art.

## Reference acceptance — key feasibility added

The milletseed round and this rejection add one criterion to the law above:
**key the candidate before adopting it.** A photo can be license-clean, side-on,
level and vivid, and still be unusable because a coral or rock wall behind the
fish keys as opaque subject. Measure `cutout.py` fill-of-bbox, holes, edge
contact, *and* the opaque fringe (subject-adjacent background at α > 0.85)
before writing a CREDITS row. Cost: one key + one montage per candidate.

## Next (not done)

1. Eye review of the candidate pair, then promote (byte swap) or reject.
2. Source the corrected Hawaiian references above before any colour species is
   built; no art from a lookalike.
3. The turn is 2D foreshortening, not a true 3D yaw: it matches the shipped v1
   widths but cannot show occlusion of the far flank. If the channel wants a
   true turn for direct-2D species, the 3D studio render stays the only path.
   **VERIFIED & CLOSED 2026-11-20** — all three claims hold against current
   code/bytes: `swim.py build_turn`/`build_turn2` is cosine foreshortening of
   one flat card with a uniform recede shade (its own docstring: "A flat card
   cannot rotate in 3D"); the candidate re-measures 79/47/21 wide against
   shipped v1 88/58/22 (same law within px); the studio kit rotates the real
   GLB (`A-t23-capture.js` `mesh.rotation.y` per pose), and the device plays
   only pre-baked yaw buckets (`main.brs` turn2 arc) — no runtime ever
   rotates geometry, so true occlusion exists only if baked from the studio
   render. Ruling: no true-turn demand today (zero direct-2D candidates
   promoted); if item-1 eye review wants occlusion realism for a species,
   that species takes the 3D studio route, as every shipped species did.
   DECISION-LOG 2026-11-20.

The cutout is a **candidate**, not promoted; no shipped art changed. The
blocking umbrella `python tools/check_all.py` remains green (quick 5/5) because
the candidate is not in the channel package.
