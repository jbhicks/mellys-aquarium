# Fish anatomy and art stories

Goal: every fish is recognizably the intended species, has a solid and correctly
oriented body, survives every filmed angle without holes or clipping, and uses
the smallest runtime art allocation that preserves its appearance.

## FISH-ART-01 — Canonical asset manifest and orientation

**Priority/status:** M0 / Slices 1-3 SHIPPED 2026-11-20 (`pilot/manifest_build.py`
-> `tools/fish-3d/fish_manifest.json` + resolution checker C1-C6 wired into
check_all; DECISION-LOG). Slice 3 = human GO 2026-11-20: `pilot/manifest_emit.py`
generates `source/fish_art_table.brs` (22 rows) and `main.brs` loads cell facts
from it with a loud bitmap-equality check - runtime path/cell inference removed.
Offline equivalence proven 22/22 against shipped zip bytes. Status = Verification
until the sim/deploy witness round closes it (first device delta since v0.25.29).
CLOSED 2026-11-20 by the device witness: deployed same evening under the human
deploy word; boot line + advancing stats on :8087, all art jobs built from the
generated table on real hardware, zero engine errors.
CRASH FOUND & FIXED 2026-11-20 by the human's sim run: `main.brs` called
`fishArtTable().LookupOne(...)` — a method the generated table never had; splash
hung the channel. Fixed with a portable `fishArtRow()` helper (DoesExist +
index; brs-node's 1-arg `lookup` is not the Roku 2-arg one — measured). Sim now
boots all 22 species art jobs clean; check_all's brs-sim stage upgraded to
witness the --sim package boot (was silently N/A forever). DECISION-LOG 2026-11-20.

### Current evidence

Axis order, nose direction, texture mirroring, swim `s`, and turn orientation
have historically been inferred independently in Blender, WebGL, bake drivers,
and sheet tooling. Bounding-box heuristics fail on blunt/deep-bodied fish and
sail/streamer fins. Runtime flags have repeatedly corrected a view without
correcting the underlying asset.

### Implementation shape

- Establish a shared manifest for model path, bake/live variants, source skin,
  canonical transforms, nose/up/body axes, anatomical length, pivot, spine/gait
  metadata, and source/configuration hashes.
- Export canonical GLBs with nose +Z, known up axis, s=0 at the anatomical head,
  and explicit fin/part attributes. Remove runtime inference once validated.
- Generate Python, JavaScript, and BrightScript lookup data from the manifest;
  do not maintain three unrelated species tables.
- Grade the exact file selected by the studio and the exact file used for the
  bake. Retired `models/` stand-ins must not satisfy a gate.

### Acceptance

All catalog fish resolve to intended existing assets; eye/nose, `s`, heading,
sheet facing, and travel agree in model, studio, and simulator. Renaming or
retiring an asset cannot make a gate grade the wrong file.

## FISH-ART-02 — Fin attributes, anatomical classification, and shader wiring

**Priority/status:** M0 / Done — all clauses closed; **studio fin-flutter A/B
witness COMPLETE 2026-11-27** (`pilot/fin_flutter_witness.py` on live `anthias`
+ candidate `achilles_tang_t04` — `fin=1` vs `fin=0` at identical frozen phases
proves fin ripple/shimmer with **0 px** body-core leak; `VERIFY-23` signed +
promoted) and **2026-12-02 `fish_fin_coverage.py --selftest`** (26/26 GLB
`COLOR_0` + 11 shader-uniform wiring controls) wired into `check_all.py`.

Fleet measurement 2026-11-20: fin-attribute gate OK on all 23 pipeline GLBs (coverage in law, 10/10 uniforms
wired). Residual suspects named for the next probe: `raccoon_butterfly_v2`
carries 0.05% fin-flagged vertices (366) — RESOLVED SAME DAY: the manifest's
`studio.glb_live` pins raccoon's runtime file to the non-v2 GLB (2.27%), so the
orphan v2 is not a runtime path (manifest join answered it; a census of unused
v2 siblings is the cheap follow-up — EXECUTED 2026-11-21: `pilot/GLB_CENSUS_2026-11-21.md`,
all 50 build GLBs classified against the real consumer laws; 30 live/film/pin
(incl. every surviving `_v2` via the fold law), 18 cited keeps, 2 zero-cited
prune candidates queued as APPROVALS row 13; nothing deleted). The 0.9-1.7% class (`ornate_butterfly`
non-live, `stripebelly_puffer`, `humuhumu_webgl`) sits at the low end.
Sail-on-body clause CLOSED at classification level 2026-11-20: envelope-ridge
law shipped in `render_fish.py` (disk-opening r=0.08H + 0.025H depth law,
calibrated over all 21 masks by `pilot/sail_env_probe.py`; shipped code proven
byte-equal to the calibrated census; end-to-end export A/B isolates its
+207-vertex delta from a pre-existing 15.4% full-density-export coverage that
predates this change). Named rate-limiter: sail flags land on only ~0.1% of
loft vertices (mesh, not flags — FISH-ART-05). PILOT RUN 2026-11-20: achilles
live LOD re-exported WITH the envelope law (flags 2.67%->15.49%, attribute-only
proven, topology+gate green after a texture-generation catch, DECISION-LOG);
fleet-wide re-export STOPPED pending eye review of the paler 15%-flag sail
render (`AB-envcand.png` — obsolete 2026-11-20 debug shot; superseded on
achilles by `VERIFY-23` outer-rim fin flags, see
`shots/ACHILLES_T04/ACHILLES_T04-sheet-ab.png` and
`shots/ACHILLES_T04/ACHILLES_T04-motion.gif`). Region-classification clause
RESOLVED-BY-TRANSFER 2026-11-20 (plan-gate audit, DECISION-LOG): the runtime
contract is binary (`aFish = vec2(fin, s)`) and NO consumer exists today; fused
loft meshes can only carry region names via a new guess-law — the class this
clause replaces. Named regions arrive as FISH-ART-05's separate fin PARTS
(raw sculpts already have them; separated parts yield names for free). This
story's topology work is otherwise complete.

### Current evidence

Prepared skins are RGB, so the old alpha-based fin test marked zero vertices.
The new `fish_fin_coverage.py` gate reproduces that failure and `uSpd` is now
wired. **Studio fin-flutter A/B witness (2026-11-27):** `pilot/fin_flutter_witness.py`
compares `aFish.x` ON vs zeroed in-memory (`fin=0` control) across four frozen
swim phases (`uAmp=0.615`, `uSpd=2.6`, fish isolated on transparent background):
`anthias` (`fin_diff_px=29,240`, `edge_travel_px=7,843`, `body_core=83,565 px`,
**`leak=0 px`**, `luma ON/OFF=76.4/67.3`) and candidate `achilles_tang_t04`
(`fin_diff_px=80,640`, `edge_travel_px=18,420`, `body_core=593,856 px`,
**`leak=0 px`**, `luma ON/OFF=66.9/54.3`, dark web stays black). Evidence:
`shots/FISHART02/FISHART02-fin-flutter-ab.png` and `FISHART02-fin-flutter.gif`
(linked to `VERIFY-23`). Shipped-sheet travel baseline: `fish_fin_travel_probe.py`
(`anthias 2.2 px`, `mandarin_fish 1.5 px`) and `baked_tail_flutter_probe.py`
(0 non-tail-ward sheets).

### Remaining implementation shape

- Keep classification on a registered mask/part attribute, never on the filled
  RGB production skin's implicit alpha.
- Replace purely geometric thin-region guesses with explicit body/dorsal/anal/
  caudal/pectoral regions where the current law produces ambiguity.
- ~~Close the known sail-on-body gap; do not mistake thick flank for membrane.~~
  DONE 2026-11-20 (envelope-ridge law, DECISION-LOG; flutter itself waits on
  the separate-fins anatomy below — the flags have nowhere dense to land).
- Separate fin translucency, rays, and flutter from the body material and wave.
- Validate raw sculpts, lofts, and decimated live LODs independently.
- Add tests for normalized VEC3/VEC4 attributes and all injected uniforms.

### Acceptance

Every intended fin has plausible coverage and movement, no bulk head/body false
positives, and no tint/ripple bleed into the body. The sail/streamer cases are
reviewed explicitly. Any remaining heuristic is documented with its failure
modes rather than represented as anatomical truth.

## FISH-ART-03 — Eliminate holes, dust, clipping, and unintended transparency

**Priority/status:** M0 / **Done (verified on-TV by human eye on `v0.25.51`,
`0ee3961`, 2026-12-25; `APPROVALS` row 123).** FLEET-WIDE RE-STAMP 2026-11-20 (all
three probe laws) held; **remeasured 2026-12-08 on tip `e7fa161`** (census tip; `main` now past `0d4242a`) and pinned
by suite stage `fish-art03-holes-census` /
`pilot/fixtures/fish_art03_holes_census_v1.txt`: sheet space **24 species 0
fail, 48/48 clean** (`sheet_holes_probe`; dust/body/big/hard-edge all 0);
absolute-zero distribution **no resample fringe, no interior shading clip**
(`clip_rim_probe` READING — convict/achilles outline zeros stay gone). The
11-20 render-space SIL stamp (`render_holes_probe` see-through OK) remains
the browser-side record. **2026-12-09:** offline Roku composite/depth-scale/night-mod
probe built (`tools/webgl/pilot/fish_art03_composite_probe.py`, 6/6 `--selftest`
controls PASS; tracked fixture `pilot/fixtures/fish_art03_composite_v1.txt`,
refreshed 2026-12-24 in `1dd0787` after `24/24` `turn2` completion):
24 species, 144 sheets, 960 cells/pass × 3 Roku depth buckets (`1.00x`/`0.76x`/`0.54x`)
× day/night = 5,760 evaluations, **0 violations** (0 hard interior holes, 0 body-core
leaks, 0 night alpha drops, 0 box halos; native soft-AA border grazes 50/940 cells <=7 px
and `queen_angelfish` far-tier corner bilinear bleed `alpha=2` logged honestly).
Direct-2D edge-bleed halo removal & adaptive defringe landed in `v0.25.51` (`270fe9a`)
and the live build on `.158` passed human on-TV visual verification 2026-12-25 (`APPROVALS` 123).
Render-space SILs stay hand-run; suite wiring stays human-gated. Puffer polygonal-fin
artifact remains FISH-ART-04 / FISH-ART-05 scope (defer reaffirmed 2026-12-09).
No fleet art rewrite in the 2026-12-08/09 census pins.
DECISION-LOG 2026-11-20 / 2026-12-09; suite durability 2026-12-08.

### Current evidence

Tang-family sheets and spotfin have known see-through findings. Decimation can
tear thin shells. Bounding-box fill alone cannot distinguish a solid fish from a
well-filled sheet with many small holes.

### Implementation shape

- Film from full-quality closed assets; live LODs are a separate product.
- Run closed-surface/topology checks before filming and enclosed-background
  checks after baking. Use morphology/component statistics calibrated against
  known healthy fish and actual anatomical gaps.
- Check every swim and turn cell for border contact and alpha clipping, including
  after depth scaling and night modulation.
- Inspect puffer/loft polygonal fins as geometry and texture problems; do not
  accept opaque planar patches as photographic fin detail.
- Preserve transparent corners and straight-alpha edges; do not repair holes by
  painting an opaque rectangle or by weakening the test.

### Acceptance

No unintended enclosed background regions, decimation dust, cut fins/tails,
cell-border clipping, ghost regions, or boxes in any catalog swim/turn cell.
Anatomical holes are documented and visually confirmed. The simulator composite
shows no background leaking through the animal.

## FISH-ART-04 — Canonical puffer orientation and artifact cleanup

**Priority/status:** M0 / In progress. Orientation clauses CLOSED 2026-11-20
(measured, DECISION-LOG): the live `stripebelly_puffer.glb` is canonical —
corr(u,z)=+1.00, runtime flip removed (`main.js` L504-508, manifest
`studio.flip=false`), and the eye/forward-motion gate was **generalized** per
this story's own clause: `fish_eye_facing_probe.py` now falls back to the GLB's
EMBEDDED skin with the nose side measured independently (corr), so puffer scores
`[emb] s@eye 0.18 OK` from the gate itself, and cleaner/raccoon/anthias joined
the graded set (previously blind SKIPs). Artifact clause OPEN: the flank
"pectoral" region bakes as a flat yellow-green blob with a hard dark rim, static
in pose across the gait (panel `shots/FISHART04_puffer_fins.png`, runtime-cell
and 4x rows); an edge-orientation facet metric was inconclusive at 54-px patch
size — reported, not guessed. The fix is skin/fin re-derivation (FISH-ART-05's
separate-fins scope), not a probe gap. SKIN-ROUTE MEASURED & CLOSED 2026-11-20
(DECISION-LOG): the blob is the fin's REAL photographed recess inside the flank
skin island — two pre-capped texture attempts (inpaint; recess tone-map+feather)
moved the rim-sharpness metric only 0% and 16-18% against a 40% bar, with
spot-pattern collateral. The defect is mesh-level (painted fin at 54 px), so
the named remaining path is FISH-ART-05 separate-fin geometry, pending Blender.
ISLAND MEASURED 2026-11-21 (`fish_articulation_audit` union-find, position-
welded): the live GLB is exactly 2 islands (the loft double-wall, ~84k unique
positions each; 665k indexed verts) — all 7,136 fin-flagged verts are welded
INTO the flank skin, so there is no part to detach: "separate fins" is the full
FISH-ART-05 centerline re-sculpt route, not a trim. Priced into APPROVALS row 17.
**DEFER REAFFIRMED 2026-12-09 America/Phoenix** (APPROVALS words walk lock `2b` /
row 92): keep the welded-fin artifact clause open but unfunded — no FISH-ART-05
re-sculpt until a device witness makes the fin blob a visible product fault.

### Current evidence (pre-2026-11-20, orientation part now historical)

The puffer's texture eye is at the wrong authored-`s` end. A working runtime
`flip:true` correction changes both yaw and wave orientation, but leaves the
asset noncanonical and creates additional turn/bake risk. Current captures also
show conspicuous polygonal fin regions.

### Implementation shape

- Bake the intended orientation into the GLB: actual nose +Z, eye at s≈0,
  correct UV registration, stiff head and active tail, and no runtime flip.
- Preserve geometry, normals, skin, fin attributes, and intended left/right art.
- Re-film swim and turn candidates from the canonical asset using shared
  staging; inspect the opaque fin patches at full capture and runtime sizes.
- Generalize the eye/anatomy and forward-motion checks so a future inverted loft
  fails before filming.

### Acceptance

File-space anatomy, live heading, final sheet facing, gait, and turn continuity
all pass with no special runtime flip. The puffer is recognizably its reference
species, with no face/tail substitution or opaque polygonal fin artifacts.

## FISH-ART-05 — Anatomical lofts, separate fins, and multi-view PBR skins

**Priority/status:** M1 / Deferred (parked by human word 2026-12-24, APPROVALS row 113): remaining separate-fin articulation and multi-view PBR loft scope parked under the 11-23 visible-failure rule (APPROVALS 92 precedent); shipped snout-closure, achilles_t04, moorish_idol_v3, loft-rebuilt spotfin, and disc direct-2D routes stand; re-open only on a device-visible loft defect

### Current evidence

The yellow-tang diagnostic turntable isolated a real upstream sculpt defect:
the low snout is too long and too shallow relative to the matched source-photo
profile, while the head-on body is closed and symmetric. A yellow-only localized
morph now passes that profile gate (unmorphed 0.46–0.69 ratio, corrected
0.76–1.09) with 452,899 of 539,049 vertices byte-identical and gait/skin/UV
attributes untouched, and the filmed swim and turn art was reviewed against the
production sheets before promotion. Convict/Achilles keep their own art and
their own known profile defects. The mask-like frontal markings are partly a
planar projection limitation and are not being used to justify a texture
repaint.

The same method has now been applied to the two other species that share that
sculpt: convict tang (worst profile ratio 2.85 to 1.26) and Achilles tang (2.14
to 1.08), each fitted to its own reference photo with the skin, markings, gait
attributes and UVs untouched. Twelve of thirteen catalog species now pass the
profile gate; the remaining spotfin row AUDITED 2026-11-21 — the "measurement
artifact" theory is HALF right: the headline f6% ratio (12.95) IS a keying
artifact (the photo mask keeps a 2-10px run where ~100px keys raw at the snout;
the gate's own valid-guard voids that fraction), but f15% = 0.57 is REAL -
against the independent, keying-free provenance alpha the ratio is still 0.63
(< 0.70 band): the shipped GLB lacks the tall dorsal-fin ramp 12-18% from the
snout the current reference shows (model 0.18 vs provenance 0.31) while all
other gate fractions agree within ±0.13. Consistent with a loft predating the
v0.25.24 reference swap and with the named disc-species "balloon" defect; the
route stays FISH-ART-05's (direct-2D cutout or genuine sculpt), spotfin held
out of the active roster meanwhile. Evidence `shots/FISHART_spotfin_profile_audit.png`,
DECISION-LOG 2026-11-21.
> **Correction 2026-11-22:** the audit's GLB indictment stands only for the
> orphaned loft bytes. The roster clause was stale when written — the direct-2D
> cutout had already been promoted 2026-11-19 (`9a8cd3c` art + `ebf8078` roster
> re-arm) and rides the deployed v0.25.29/30 art. Re-measured on the SHIPPED
> sheet: f15 ramp band 0.844 vs provenance alpha 0.814 (ratio 1.04, in law).
> APPROVALS row 12 CLOSED; see direct-2d-audit.md status correction. A permanent law also compares each
species' baked three-cell turn sheet with its own swim sheet for tone and crease
parity, so the stale-negative re-film failure class cannot recur.

### Measured open defects (actual-size inspection, 2026-11-14)

- **Stripebelly puffer read as a rock.** Its reference individual is correct
  (dark, white-spotted, yellow fins), but the shipped sheet kept only **2.1%**
  strongly saturated yellow pixels against **5.8%** in the reference body
  (softened: 10.1% against 16.0%). The yellow was lost in the BAKE, not the
  model: the studio render carried 21.4% soft yellow. v0.25.25 re-cut it at a
  120 px cell and the identity-mark law now measures 0.82 retention against a
  0.75 floor.
- **Cleaner wrasse read as a needle.** Its pigment was fine (34.5% strong
  yellow, 33.6% blue) but the shipped cell was only **60x19 px** with a 53x15
  body, against a fleet where every other species is at least 45 px tall.
  v0.25.26 re-filmed it at 100x31, and its turn sheet now matches its swim
  cell after a mismatch that existed since v0.21.0.
- **Spotfin reference fault.** The adopted reference was a desaturated
  individual photographed diagonally; the art faithfully reproduced a washed-out
  fish. v0.25.24 replaces it with a level, correctly pigmented CC BY individual
  (the eye band is measurable again: a contiguous dark run about 0.90 body
  lengths back from the nose, minimum luminance 0.011 against a body mean of
  0.70), and fixes the silent cause - the pigment probes were still grading
  the superseded photo through a stale alias.

An **identity-mark retention law** is now in build to close the whole class of
defects where art and a wrong reference agree on the same wrong thing: each
species declares the marks that identify it, each threshold is derived from its
own reference, and the washed spotfin and current puffer sheets serve as
required failing controls.

Lofts inflate a single side silhouette using an image-column thickness law.
They provide volume but do not model an anatomical spine, separate fin joints,
or independent eyes/mouth. One planar photograph also supplies back, belly,
head, and both flanks, causing stretch and mirrored patterns. Furthermore, for
deep-bodied/disc species (spotfin butterflyfish, high-aspect ratio fish), column
thickness transforms create swollen, hollow "balloons" that distort anatomy
(the spotfin balloon case, held out of active roster for v0.25.28).

**Code audit (2026-11-24):**
- [`tools/fish-3d/loft_body.py`](../../tools/fish-3d/loft_body.py) builds
  `front` (+X) and `backmap` (-X) quad grids by duplicating/negating vertices
  with `t -> 0` at the silhouette rim and **no boundary welding or perimeter
  bridge quads**—leaving two disconnected non-manifold open sheets and a
  razor-thin snout/mouth rim.
- [`tools/fish-3d/render_fish.py`](../../tools/fish-3d/render_fish.py) still
  assigns UVs purely by orthographic `(y, z)` bounding-box projection, mirroring
  asymmetric flank highlights and smearing dorsal/ventral ridges.

### Implementation shape

- **Route deep-bodied disc species away from procedural photo-lofts:**
  Implement spotfin butterflyfish and upcoming colourful disc additions
  (chromis, pyramid butterflyfish) via segmented direct-2D photographic cutouts
  or genuine 3D sculpts rather than inflating side silhouettes.
- Build the body from an explicit centerline and body-only cross-sections;
  exclude fins from the body inflation mask.
- Weld front/back/rim topology and add separate dorsal, anal, caudal, and
  pectoral parts with skinning weights.
- Add simple eye geometry and, where visible, mouth/gill definition.
- Produce seamless UVs from side/top/bottom references or an authored atlas.
  De-light photographs before using them as albedo.
- Export real normal/roughness/translucency textures; do not assume Blender
  procedural nodes survive glTF or WebGL material reconstruction.
- Retain simpler lofts as far/background LODs where visually adequate.

### Acceptance

Multi-angle turntables show a closed, plausible animal with no pancake/head-on
canyon, mirrored hollow, stretched head, or doubled pattern. Pectoral and caudal
parts articulate independently, and the final Roku art retains the reference's
species-specific silhouette and pigment.

## FISH-ART-06 — Photo accuracy, coherent materials, and efficient resolution

**Priority/status:** M1 / Done (closed 2026-12-10, `APPROVALS` rows 95 & 99) —
humuhumu flat-lit EXONERATED sheet-side (+64.5 step, not flat; re-cut rejected on
color identity, `APPROVALS` 99); parrotfish `0.75x` advisory WAIVED stale
(measured `0.59x` under the current instrument, `APPROVALS` 95).
*(Historical record below:)* Batch 1 (tier detail): no defect
(`a6df13f` log). Batch 2 (emissive-share A/B, 2026-11-19): **HOLD — no
shared-rung passes**; live law measured 96-98% self-lit, e0.5 improves
hue-family fidelity but fails level (cleaner stage-7 x0.50) and lower rungs
diverge; remainder = per-species de-lit albedo (DECISION-LOG 2026-11-19).
Batch 3 (2026-11-20): de-lit SOURCE INTAKE opened — PD specimen + CC BY
humuhumu laterals adopted bake-safe, CC BY-SA lyretail-anthias lateral adopted
reference-only for the named anthias need (`tools/fish-photo/delit/`,
CREDITS lines with verified license pages). Materials/sheets untouched; the
art round per species is the next slice. ART ROUND anthias (2026-11-20):
violet-tail law settled from the adopted photos (males carry orange body +
violet rear blush — DECISION-LOG); uniform retone rejected (killed lawful
anatomy), UV-ZONED de-wash: front-zone B/R .96->.31, tail violet .21->.38,
all five pre-set rules pass, panel `shots/TONE_AB_anthias_zoned.png`.
PROMOTED 2026-11-21 (`9390e08`): welded GLB (loft double-wall lines removed
under the FISH-MOVE-03 normal law), re-filmed swim/turn sheets from prov
123716d6, fish_gate anthias all green, fleet v1-parity all pass; the
tank-fidelity blue-collapse stays HELD as the approved violet-vs-photo-blue
delta (DECISION-LOG). ART ROUND humuhumu (2026-11-21): de-lit slice EXECUTED as
diagnosis, NOT a candidate — the embedded GLB skin (37bb47b6) measures tan-family
B/R 0.313, already law-side of the PD specimen's de-lit 0.367 (anthias-class fault
was 0.96, the opposite direction), and the black identity band is alive in the
sheet (dark share 0.230 vs the gate reference's 0.226). PD specimen confirmed
structure/tonal-value-only (band-less preserved pigment, dark 0.004 — consistent
with the two REJECTED 2026-11-20 attempts); Gratwicke box reads are
background-confounded. The wash law convicts nothing: no UV-zoned op owed.
Remaining named path stays a flat-lit straight-pose lateral — human browser pass
(APPROVALS row 9). Evidence `shots/FISHART_humuhumu_delit_diag.png`, hub card
"humuhumu-delit".

### Current evidence

Source photographs vary in exposure and contain their own illumination. The
current WebGL fish material uses the same skin for diffuse and emissive, with a
large emissive share and tone-mapping exceptions. Film and tank rigs differ.
Photo histogram gates are useful but can reward per-species compensation for a
scene-level problem.

### Implementation shape

- Compare each fish against its own reference for silhouette, eye placement,
  hue families, dark detail, highlight retention, and fin structure.
- De-light/normalize source albedo and use one scene rig and one tone chain.
  Reduce emissive compensation only through controlled A/B, preserving already
  fixed blue/dark-channel clipping.
- Review fish in the final reef composite and at near/mid/far display sizes.
- Choose cell dimensions per depth tier from measured visible detail. Trim
  transparent waste while retaining the full animation envelope and a safe
  filter margin.
- Allocate more poses/resolution to near hero fish, fewer to far fish. Preserve
  the `fishFrames()` cruise art unless a measured motion test justifies a change (the V-38
  F12 diet of 2026-11-30 was exactly such a test: 24 cells to 12 at an unchanged cell size).

### Acceptance

Each species looks like its reference without an exposure-driven retone arms
race. No clipped pigment, erased ink, artificial polygonal patches, or visible
pixelation at normal distance. Sprite dimensions and resident bytes are logged
per tier and no smaller candidate loses meaningful detail in A/B review.

## Tang family: 3D source sweep — candidate shortlist (2026-11-20, agent lane)

Ruling driving this: yellow tang "still unrealistically pointy", achilles "fin
where the eye should be" -> NEW 3D source asset for the family (not direct-2D,
not a 3rd surgery round). Search done over Sketchfab (incl. its open API),
MorphoSource, ffish.asia, Zenodo, publisher supplements.

Headline honest finding: **no open 3D scan of the two indicted species
exists anywhere** (Zebrasoma flavescens, Acanthurus achilles — Sketchfab API
queries for every tang trade name return only game assets). The sweep's real
prize is family-level anatomy, which is what the defects actually are:

| # | candidate | what it gives | access / license |
|---|---|---|---|
| 1 | **FLMNH photogrammetry scan of *Acanthurus triostegus* (UF:FISH:4456)** — a REAL Acanthurus head: eye position, snout taper, mouth, caudal peduncle; full-colour surface mesh ~1M tris. It is also our own convict tang. | primary anatomical ground truth for the family fix | Sketchfab = view-only; download via MorphoSource (free account + download request, may need curator approval). License: FLMNH non-commercial + cite specimen triplet + ARK; derivatives stay non-commercial, no re-archiving of originals. Fits us (personal non-commercial channel), provenance goes in CREDITS.md |
| 2 | **Fishboneviz *Naso unicornis* (MorphoSource media 000067764, project 000568470)** — CT + segmented cranium elements, "Open Download", open access | bony basis of the Naso snout/keel (umbrella/velvet-tang family) + surgeonfish mouth region corroboration | free MorphoSource account, ~50-char purpose statement, no approval gate |
| 3 | FLMNH ichthyology team page (MorphoSource teams/000381013) — their Discover-Fish pages advertise scans of *A. randalli* holotype, *A. chirurgus*, parrotfish, Moorish idol (Zanclidae) | more real heads; Moorish idol matters for the instrument-debt moorish too | same MorphoSource account route |

Rejected for cause: mRiot *A. xanthopterus* (CC-BY but 575-face game mesh);
Nesterov 2026 powder-blue/convict rigged assets (game topology, NoAI flag,
FAB store); ffish.asia (0 hits for Acanthurus/Zebrasoma — but note their CC0
photogrammetry parrotfish for the parrotfish lane); Polyy.AI CC0 pack
(AI-assisted game-style); *Ctenochaetus striatus* micro-CT skull (figshare
supplement — skull-only, wrong question); Acanthuridae inner-ear CT meshes
(irrelevant organ).

**Update 2026-11-21:** human created the account and issued the API token
(`MORPHOSOURCE_API_TOKEN`, runbook §4). #1 is **ACQUIRED**: media 000775911
turned out to be Open Download (no approval wait); the edited low-poly mesh
is on disk at `tools/fish-3d/models/morphosource/` (3.1M verts, unit meters,
no texture - textures stay from live references). Siblings: 000775900 photo
series, 000775904 highpoly - both available the same way if ever needed.
#2 (Naso CT) and #3 (more heads) are next whenever a lane needs them.
Next agent step: mount the specimen in Blender, measure the real Acanthurus
head (eye position vs dorsal-fin origin, snout taper, mouth), compare against
our loft's head parameterization, and return comparison frames for the eye
pick.

## Specimen measurement pass — results (2026-11-21, agent lane)

UF:FISH:4456 mounted headless (`/usr/bin/blender -b`, Draco import) and measured
against our three shipped tang GLBs. Scripts + raw JSON + verdict frame archived
in `tools/webgl/pilot/archive/tang_anatomy_2026-11-21/` (chart:
`tang_snout_profile_2026-11-21.png`).

| measure (fractions of length from snout; depths fin-inclusive) | specimen | yellow | convict | achilles |
|---|---|---|---|---|
| snout height @ 2.5/7.5/12.5/17.5/22.5% L | 0.21/0.43/**0.58**/0.71/0.80 | 0.12/0.17/0.40/0.59/0.74 | 0.14/0.23/0.38/0.52/0.70 | 0.10/0.12/0.20/0.42/0.64 |
| dorsal-fin origin | **0.14** | 0.19 | 0.22 | 0.24 |
| anal-fin origin | 0.32 | 0.29 | 0.29 | 0.32 |
| max body depth at | **0.36** | 0.41 | 0.41 | 0.44 |
| peduncle (min slice 70–90%) | 0.35 | 0.31 | 0.32 | 0.35 |
| eye lateral bulge at | ~0.10 | — | — | — |

> **Correction 2026-11-22 (TANG-01-PLAN, verified by the orchestrator against the
> tree):** the CONVICT row above measured `build/gltf/convict_tang.glb` (m1 morph
> bytes), but the live/bake geometry has since been the v2 AI sculpt — `main.js`
> L411/L519/L550 map convict to `convict_tang_v2`, disk sha `d22b69e0…` confirmed.
> Re-measured on the v2 bytes (`/tmp/opencode/tang-01/live_measure.json`): snout
> 0.19/0.36/0.49/0.59/0.76 (accidentally near-law), dorsal origin still **0.24**.
> Also: our convict IS *Acanthurus triostegus* (REFERENCES.md — gratwicke CC BY 2.0),
> i.e. the scan's own species, so the UF:FISH:4456 transfer is species-level for it,
> genus-level for achilles, and LAW-LEVEL ONLY for yellow (*Zebrasoma flavescens* —
> a literal geometry transplant there would be the wrong fish: scan aspect 0.526 vs
> photo 0.676). New headline from the same round: all three species' own photo
> masks already satisfy the specimen snout law (convict's matches to <=0.01 all
> five bands) — the pointiness lives in the sculpt, not our references. Chart at
> studio camera angle: `shots/tang01_head_profile_LIVE.png` (hub card tang-01-plan).

**Both indictments confirmed on numbers:**
1. *Pointy snout*: the real fish blunts to ~58% of body depth by 8% L; yellow
   gets there at ~13%, achilles not until ~16%. Achilles is the worst wedge
   (10%/12% in the first two bands) — matching the "still unrealistically
   pointy" complaint.
2. *Fin where the eye should be*: real dorsal-fin origin is **0.14 L**, forward
   of all three of ours (0.19/0.22/0.24), because the real head rises in a
   convex ramp that puts the eye (~0.10 L) low on the slope with the fin
   above-and-behind it. Our heads stay flat wedges, so the later fin start
   visually lands beside the eye — the achilles complaint, mechanically explained.

Caveats logged: fluid-preserved specimen (deeper body, shrunken eye, spread fins
vs live) and *Acanthurus* not *Zebrasoma* — this calibrates **family anatomy**,
which is exactly what the defects are; species-level sail heights stay driven
by the live-photo texture lane.

**Correction recipe for the loft surgery (next agent task, pending human eye
pick on the chart):** (a) head ramp convex, reaching ~0.55–0.6 depth by 0.08 L;
(b) dorsal-fin origin forward to ~0.14–0.16 L (achilles needs the biggest
change); (c) max-depth position forward to ~0.36 L; (d) eye sits at ~0.10 L on
the ramp. Anal origin and peduncle already match — do not touch.

> **STATUS 2026-11-22 (supersedes the "pending human eye pick" framing):** the
> human answered row 4 with route (b) — geometry from the UF:FISH:4456 specimen.
> TANG-01-PLAN passed its PLAN GATE (photo-mask lofts under the specimen laws;
> convict SPECIES-level = the scan's own species, achilles GENUS-level, yellow
> LAW-LEVEL ONLY). **TANG-01-S1 executing headless now:** spec table frozen
> green (specimen rows reproduce the archive exactly), achilles candidate
> built, first collision ruled mid-run — the f6 snout law red root-caused to a
> ~10-degree pitch in the reference photo (head-wall span overstates the
> specimen ramp ~0.24H at 5-10 % L): under route (b) the specimen governs where
> photo and scan provably disagree, so the gate re-judges against the
> pitch-leveled mask with a documented waiver reserved for human review at
> legend stage (DECISION-LOG 2026-11-22, hub card tang-01-plan). The recipe
> (a)-(d) above lives on as the frozen §2b target table.

> **STATUS 2026-11-23 (supersedes the S1-executing block above):** **S1
> CLOSED** — achilles `t01c1` candidates cleared on the corrected INK-WAIVER
> law (waiver now follows the pinned source-skin md5, floor unchanged; the
> "topology red" was a stale filename-keyed waiver convicting the right art —
> hub card `tang-ink-ruling`, DECISION-LOG 2026-11-23). **S2a CLOSED —
> CLEARED** — convict + yellow `t01c1` candidates produced headless; the
> reboot-lost export step was reconstructed from shipped-byte fingerprints and
> PROVED by byte-identical achilles reproduction (`5fcda1db…`/`35018d6a…`);
> stage 1 PASS ×4 + stage 2 axis CLEAN ×3 independently re-run by the
> orchestrator; wrong-fish law verified by embedded-texture md5 (each candidate
> carries only its own species photo). Hub card `tang-s2a-cleared`. **S2b
> PROMOTED + DEPLOYED 2026-11-23 (`VERIFY-02`, `5e21846`, rode v0.25.33 `2bfec1f`):**
> scan-geometry tang fleet promoted and live on device.

## FISH-ART-07 — Angelfish frontal face read: "cyclops" eye merge

**Status:** DONE (closed 2026-11-27 — see the final status note at the end of
this section). Historical: route (1) runtime
yaw cap (`source/main.brs:822`) shipped in v0.25.31; route (2) model/UV sculpt
was funded 2026-11-23 (`docs/APPROVALS.md` row 20), **PROMOTED (`3f8718d`)**,
and **DEPLOYED + WITNESSED in v0.25.34 (`1602f9b`, `VERIFY-08`)**. The
`VERIFY-13` TV cyclops read and the 1-line yaw-cap retirement were overtaken by
the anatomical v4 fix (`VERIFY-25`, promoted + cap retired 2026-11-27).

**STATUS UPDATE (2026-11-27) — the true anatomical fix is a REGISTERED CANDIDATE:**
the full rebuild `queen_angelfish_v4.glb` (/tmp/opencode/queen-v4/) — built from
the raw 3D sculpt keeping its OWN 3D UVMap + OWN 3D texture, since the v2/v3
export's flat side-projection UV is what fused the eye-ring yellow across the
forehead — is awaiting the human word as **VERIFY-25** (hub card `queen-v4-25`).
Measured: head-on 6x eye-line probe shows v3's ONE continuous 316 px forehead band
vs v4's TWO separate eyes with a 545 px bright gap — on promotion the `:822`
yaw-cap retirement becomes possible. All gates green on candidate bytes (topology
61%/0%-odd, fin coverage 16.79% via flags transferred from production v3, snout
B/C PASS + canyon 0.000 with Law A failing only identically to shipped v3, swim
mirror-exact 0 holes, turn2 G1–G6 PASS). **Honest gap, disclosed on the card:**
the "pixellated in 2D" complaint is NOT proven fixed — filmed cell-scale speckle
moved only −5.1%/−3.8% vs the 15% target (structure dominates at cell scale).
The three-way word (promote v4 / keep v3 + yaw-cap / iterate the texture filter)
is open on the hub; nothing promoted, build-39 zip unchanged.

**STATUS (2026-11-27) — DONE / CLOSED:** `VERIFY-25` word = **approve**. The v4
rebuild is PROMOTED (`fish.js` GLB live+bake retarget, swim/turn2/v1-turn sheets
promoted, yaw-cap RETIRED — `faceYawCapDeg` returns −1), shipped in v0.25.40
(device-witnessed) and running on the externally-deployed, locally-witnessed
v0.25.41 package (`817156aa…`, DECISION-LOG 2026-11-27). The cyclops class is
closed at the anatomical root: head-on probe reads two separate eyes with a
545 px bright gap. The disclosed honest gap (filmed cell-scale speckle −5.1%/−3.8%
vs the 15% target) stands as recorded history, not an open item.

**DECISION (awaiting human):** nose-on fusion is geometric, not skin-repositionable
(measured — see below). Three routes: **(1) runtime cell cap** — limit the on-device
turn sequence to yaw <= 67.5°/45° so it never parks on the nose-on f3/f4 capsule cells
(cheapest, no re-bake, but re-runs the pacing gate and pyawPose can still hold a cruise
fish on those cells, so the cap must cover the hold case too); **(2) model/UV arc** —
re-anchor the eye island laterally + de-asymmetrize the two walls' eyes (the true
anatomy fix; full six-stage fish_gate + legend, largest effort); **(3) accept-by-species**
— REJECTED by evidence: the source photo shows two clearly separated eyes, so "leave it"
fails the fleet-legend anatomy law. Orchestrator lean: **(1)** for immediate relief +
**(2)** funded as the real fix, but the runtime-behavior change (1) and the model
re-sculpt budget (2) are the human's calls.

**FA07-R2 STEP-0 (class-first, last attempt under the 2-strike cap):** the R1
repaint was a measured FAILURE confirmed by both the human eye and the numbers
(yaw90 device onlyOneEye stayed TRUE, contrast 0.81, unchanged; evidence chain
verified sound — served.glb == candidate). Throwaway in-page experiment (9 variants):
disc-thinning alone = zero metric movement; a blue-exclusion "moat" DID flip
onlyOneEye->FALSE (contrast 1.92, span 0.29x head) but **spurious** — the qualifying
blob is the isolated fused bar, not two eyes, TV look unchanged; rejected as gate-gaming.
Root cause measured: **both walls share one pupil island (uv ~0.90/0.61)** sitting at 36%
vs 69% of head half-width — no texture direction separates the two projections, and
proportional mesh widening (tested x1.35) keeps them fused. At rest pupils are 0.522x
head-row apart (well separated) but the rendered tail-beat frame converges them from
+-96px to ~+-65px bridging dark across the midline = the cyclops; at device scale the
whole 73x75 head is one dark component (2181/2435 px, mean luma 44) with a lone 2px
gold sliver. Runtime exposure: turn2 cells = yaw {0,22.5,45,67.5,90}, f3+f4 carry the
capsule (~87ms+82ms per turnaround) AND `pyawPose` can park a cruising fish on those
indefinitely. Two-eye reads hold at yaw <= 45. Full report: /tmp/opencode/fish-art-07/
REPORT-STEP0.md. Failed candidate bytes REMOVED from the build tree (PRE restored,
GLB 2ae27b32 / skin 7854416511ae) so no future bake inherits a measured-failure.

**Diagnosis (sub-agent, slot D-orch, measure-only):** **Class 1 — the skin
face art.** The eye artwork in `build/skins/queen_angelfish_v2_skin.png` is a
huge solid-gold iris disc (source-photo law: small pupil + thin ring on light
blue tissue). Nose-on, the two walls' discs project side-by-side and FUSE into
one gold band with two dark pupil holes across the nose midline — the wave-off
A/B (`uAmp=0`) proves it is static baked geometry+skin, not a tail-beat
artifact; the shipped `turn2` f3/f4 cells carry it. Numbers
(`pilot/measure-RUN_A.json`, RUN_B byte-identical; probe
`pilot/fish_face_yaw_probe.{js,py}`): queen nose-on device-scale
`onlyOneEye=true`, gold span 340/370 px head row (0.92), contrast 0.81.
**Class 2 refuted:** projected pupil-centre separation nose-on is 0.52× head
width, raycasts hit real pupil skin on correct walls — geometry does not push
eyes together. **Class 3:** moorish/raccoon also merge nose-on at device
scale, but their source photos camouflage the eyes in dark bands — faithful;
only the queen's reference demands separation. Cheapest repair: repaint the
queen skin eye zone (true ring + light tissue across the nose midline),
re-film only queen, gate + legend at quarter-yaw.
Evidence: `FISH-ART-07-fan-display-combined.png` (3-species yaw fan at device
scale), `FISH-ART-07-capsule-waveoff-3x.png` (the fused gold band, wave off),
`FISH-ART-07-zoom-sheet-vs-photo.png`, `FISH-ART-07-turn2-queen-shipped-4x.png`
— **candidate eye review pending** (report: /tmp/opencode/fish-art-07/DIAGNOSIS.md).

**Report (human, on-device):** from the front — i.e. when the fish angles
toward camera on a turn arc — the queen angelfish's eyes blend together and it
reads as a cyclops. Head/eye/mouth must read as anatomy (fleet-legend law);
this is that law failing in motion at display scale.

**Suspect classes (diagnose before touching — pick the one that measures):**
1. Sheet face art: eye too small / low-contrast against the blue head spots
   and vertical bands at display size (queen's own pigment is the classic
   confusion pattern — source photos show a crisp dark pupil ring).
2. Bake geometry: head foreshortening in the GLB skin pushing the painted eye
   toward the midline at nose-on yaw angles.
3. Family artifact, not species: check moorish idol + any angelfish-family
   sheet at the same yaw before treating the queen alone.

**Implementation shape:** freeze the studio on queen_angelfish, render a
head-on-to-quarter yaw fan (same rig as the wave-direction filmstrips),
measure eye-centre separation and pupil contrast vs the source photo at device
display scale; repaint the eye region on the skin (or the sheet) to restore
separation; re-film only the affected species; pass `pilot/fish_gate.py` end
to end + fleet legend (eyes read as anatomy at nose-on yaw, not just broadside).

**Acceptance:** human sees two distinct eyes on the TV during turns; legend
frame includes a quarter-yaw crop; gate green. Art-side only — no rig law
changes; deploy word for any resulting build stays human.

## FISH-ART-08 — Eye-stripe blackening and eye anatomy preservation

**Priority/status:** P1 / Done (closed 2026-12-10 A-pick, `APPROVALS` row 94;
`hawaiian_sergeant` later upgraded to direct-2D CC BY 4.0 photo in `v0.25.50`,
`4141eab`). All three 2026-12-09/10 real-eye roads measured dead (slice 1
cruise-scale washout, slice 2 `P1==control`, `V-64`/`V-65` GLB-paint transfer
ceiling) — arc closed with A accept shipped (`APPROVALS` 94), and `v0.25.50`
subsequently replaced the blurry AI sergeant with the white-balanced CC BY 4.0
photo cutout (`hawaiian_sergeant_photo_wb.png`, `45°` `faceYawCapDeg`).
*(Historical 2026-12-02 diagnosis:)* Fleet-wide eye diagnosis ran under `FISH-ART-10`
(`V-39` spotfin closed accept-as-is, `V-41` sunlit calibration domain `SUNLIT_HEAD_MAX = 120.8`
signed); the 4 remaining in-domain defects split four ways (`9af887b`: 1 gate artefact
`anthias`, 1 double fault `stripebelly_puffer`, 2 zero-anchor species `garibaldi_damselfish`
and `mandarin_fish`).

**Report (human):** some fish still show a dark stripe crossing the eye area,
making the eye read as black rather than as a distinct pupil/ring on tissue.

**Distinct from closed FISH-ART-07:** that story was the queen angelfish
nose-on "cyclops" two-eye merge, closed at the anatomical root by the v4
rebuild (`VERIFY-25`). This is a separate fleet-wide pigment/eye-region
defect: a single correctly placed eye darkened by a band crossing it.

### Implementation shape

- Audit the affected species from the current shipped sheets; compare each
  against its own source photo.
- Measure eye-region luma and pupil-vs-surround contrast at Roku display size
  (same probe law as FISH-ART-07's eye-line probe).
- Repair only the eye-region texture or UV mapping per species; do not repaint
  whole fish (the FISH-ART-07 R1 whole-face repaint is the measured failure
  mode to avoid).

### Acceptance

Eye pupil and ring remain readable at Roku display size; no dark band crosses
the eye; species pigment elsewhere is unchanged. `pilot/fish_gate.py` green and
the fleet legend shows the repaired species against source photos.

## FISH-ART-09 — flame_angel caudal fin reads as a brown blob

**Priority/status:** P1 / **Done (verified on-TV by human eye on `v0.25.51`,
`0ee3961`, 2026-12-25; `APPROVALS` row 123, closing rows 97 & 101):** runtime
`fanLift = 1.184` (`liftedSheetColor` after `coolDim`, `1297be2`) + `v0.25.50`
fin re-cut (`flame_angel_maerz.polys.json`, `4141eab`, eliminating dorsal/anal
comb-teeth spikes) + `v0.25.51` direct-2D halo removal (`270fe9a`) verified clean
on TV on `.158` (note: `&HFF` clamp caps lift to mid/far tint cancellation; near
bucket unchanged). *(Historical: originally closed 2026-12-01 under `VERIFY-43`:
"keep shipped", `2400b7a`, `APPROVALS` row 50; reopened 2026-12-10 in `APPROVALS`
rows 97 & 101.)*

> Evidence correction (2026-11-29): the grid overlay (tools/webgl/shots/FA09/fa09_tail_grid.png,
> 25/100px, polygon #2 stroked red) confirms the diagnosis: polygon #2 spans src
> x184–733 with area-weighted CENTROID (454.8, 884.3) — dead in the tail-fin
> membrane interior — so the rubble rock is confined to the top-left wedge ABOVE
> the fin's natural edge, not the whole polygon. (An earlier commit message cited
> a hand-eyeballed centroid (373,963); the script-measured (454.8,884.3) governs.)
> The chosen re-trace is a 7-point chain following the fin's top arc — (200,870)
> (235,720) (300,640) (390,600) (470,585) (545,585) (558,600) — which evicts the
> rock wedge while keeping the whole translucent fan. FA09-T3a renders an
> old-vs-new overlay (magenta = evicted rock strip) for orchestrator approval
> BEFORE any re-cut/re-bake (evidence gate; story gate note below).

### Viewer story

The flame angelfish's tail should read as the photo's orange translucent
fan; on screen the caudal end is a detached tan/brown amorphous blob.

### Root cause (measured, read-only audit 2026-11-28)

NOT clipping, NOT animation. `flame_angel` is a direct-2D photo species
(no GLB exists): `tools/fish-photo/src/flame_angel_maerz.jpg` (CC BY 2.0,
Andreas März) + matte polygons `tools/fish-photo/src/flame_angel_maerz.polys.json`
→ cutout `tools/fish-photo/cut/flame_angel.png` (2588x1337, 60.8% opaque).
Matte polygon #2 (src x 184–733) keeps rubble rock inside the fin
silhouette because the live fin is translucent over rock: the tail-zone
cutout is 82% opaque with mean RGB (128,90,62), matching the source region
(125,92,60) byte-faithfully — so the bake is innocent; downsampling to the
105x85 swim cell turns the fin+rock mix into the blob (swim mean tail RGB
(138,83,74)). An identical blob at zero motion in the turn/turn2 poses
rules out a gait artifact.

Why the gates missed it: `tools/webgl/pilot/turn2_check.py` tone 0.969 and
the tone-vs-photo gate compare against the SAME rubble-tinted photo pixels
— a gate that grades against a defect cannot catch it. DECISION-LOG
2026-11-19 even recorded the brownish tail as "honest to the ref".

### Tasks

> RULING 2026-11-29 (DECISION-LOG, V-32 on the hub): the repaint ladder ran and
> was closed by the correction-loop cap. Geometry re-trace committed — evicted
> the rim rock (866 px @ mean (146,81,71)), added no fin. T3e rock-only repaint:
> tail R 137→154, rock fraction 34.8→30.6% — still tan (the membrane itself is
> rock-tinted). T3f whole-fin flat-fill (polygon #2 as anatomical mask): measured
> WORSE (tight-zone rminusb 74 vs ≥120 gate; rock 40.9%) and visually flattened
> the last ray texture. REFRAME from the photo crop: the caudal fan IS pale tan
> in the source (region mean (109,73,51)) — colour was never the defect; what
> downscale destroys is the RAY STRIATION. `fin_fill` mechanism left dormant
> (`fin_fill=False`, out/ verified == geometry-only). Next lever is
> texture-preserving, and it is a funding call: **V-32**.

- [x] Re-trace polygon #2 tight to the fin silhouette (rim rock evicted;
      flat-fill rung later REJECTED by measurement — see ruling above).
- [x] V-32 verdict (2026-11-29, signed): neither texture lever nor
      accept-as-is — FIX TAIL POLYGONS. The re-trace/re-cut/re-bake lane below is
      the released route; the ray-striation lever question is retired by the word.
- [x] Re-cut via `tools/fish-photo/cutout_subject.py --poly`; re-bake via
      `tools/fish-photo/swim.py --turn2 flame_angel` — STRIKE 1 RUN 2026-11-30,
      candidates UNPROMOTED in `tmp/fa_v32/` (26-pt re-traced poly, cut +20 px rear
      reach, swim/turn/turn2 re-baked, pigment gate PASS). Measured finding: bake fit
      re-normalizes cell geometry, fan luma unchanged 89 (cut averages 90 — FA09b
      confirmed); ray edge energy +7.2%; `--caudal-sharpen` inert at cell scale.
      Evidence `tools/webgl/shots/FA-V32/digest.txt`; promotion is a human call
      (V-32 card word-executed paragraph). Legend regeneration rides promotion.
- [x] V-42 source adoption & V-43 runtime A/B complete (`75660d9`, `4843988`, `2400b7a`):
      `flame_angel_maerz2012.{jpg,polys.json}` archived in `tools/fish-photo/src/` as a
      licensed non-promoted reference; shipped
      `images/fish/{flame_angel,turn_flame_angel,turn2_flame_angel}_{r,l}.png` kept
      unchanged on Maerz 2010; candidate `cut/` and `out/` artifacts moved to gitignored
      `tmp/fa_v32/candidate_art/`.

### FA-V32 CLOSED 2026-12-01 (V-43 word: keep shipped)

The adopted Maerz 2012 source was baked, gated and then RENDERED on the channel runtime
(`tools/webgl/pilot/fa42_tank_ab.py`, roster-pinned sim build, 28 frames). Result: the fish height cost
ships (+13.7% on the runtime's own ruler, 54.8 to 62.3 cell px) but the fan colour win does not (lobe
saturation 63.3% to 63.7% in tank = +0.4 pts, against +11.2 pts on the sheet; lobe darker against its own
body by 22.2 vs 17.0 val pts). Shape and hue do improve. Nothing was promoted. The lane is closed with the
in-tank numbers as its recorded reason, so a future round must not re-open it on sheet-scale measurements;
re-opening requires a new source whose fan advantage survives COMPOSITING, measured in the tank. The
turn-sheet drift this round exposed (turn art stayed shipped while cruise art changed) is a pipeline finding
and stands on its own merits.

### Gate note

After the re-bake: `tools/webgl/pilot/fish_gate.py` six stages + legend
comparison against the source photo.

### FA-V32 source shortlist — the premise corrected by measurement (2026-12-01, VERIFY-42)

The human's FA-V32 word was "source a new photo". The ask named a *clean bright
orange caudal fan*; that does not exist for this species. Measured over the whole
legal pool (Commons `Category:Centropyge loricula` + an iNaturalist query for
`Centropyge loriculus` with `photo_license=cc0,cc-by`, 31 photos), every caudal
fin is pale amber-to-yellow with a blue-white margin. The orange is the BODY and
the dorsal/anal fins.

Four Store-safe candidates were measured with one law
(`tools/webgl/pilot/fa32_candidates.py`: fish located by chroma, largest blob
only; fan = leftmost 16% of the body box with rows taken from the mask; hue/sat
on saturated pixels; `ray` = mean `|dL/dx|` across fan columns):

| candidate | license | fan RGB | hue | sat | ray |
|---|---|---|---|---|---|
| shipped Maerz 2010 | CC BY 2.0 | (122, 72, 45) | 21 | 46% | **2.39** |
| **A Maerz 2012** | **CC BY 2.0**, 3699x2466 | (151, 103, 49) | **32** | **51%** | **5.89** |
| B Gratwicke | CC BY 2.0, 2178x1413 | (117, 117, 71) | 60 | 24% | 4.78 |
| C Baker / Tuvalu | CC BY 4.0, 2048x1669 | (109, 73, 49) | 24 | 38% | 6.07 |

A has **2.5x the shipped fan's ray energy**, the highest fan saturation of the
four, the highest resolution, and an unobstructed fan silhouette; it is the same
photographer and the same license as the shipped photo, so adoption is a CREDITS
row swap rather than a new license review. C shows the highest ray energy but the
fish is small in a two-fish frame with a strong blue cast — worst cutout material.

Status: **V-42 signed 2026-12-01 (adopt A — Maerz 2012, `75660d9`, `APPROVALS` row 48)** —
copied into `tools/fish-photo/src/flame_angel_maerz2012.{jpg,polys.json}`, provenance
logged in `tools/fish-3d/CREDITS.md` and `tools/fish-photo/REFERENCES.md`, re-cut,
re-baked, sheet-A/B measured (`fa42_ab.py`), and rendered on the channel runtime
(`fa42_tank_ab.py`, `4843988`). **V-43 signed 2026-12-01 ("keep shipped", `2400b7a`,
`APPROVALS` row 50)** — nothing promoted, shipped bytes unchanged, lane **CLOSED**
(see `FA-V32 CLOSED` above).

## FISH-ART-10 — Fleet eye-readability gate and per-species face classes

**Priority/status:** P1 / **Done (closed by human word 2026-12-24, `APPROVALS`
row 112):** signed `V-75` B and `V-76` A eye domains accepted with the 6 recorded
held baselines (in-domain `garibaldi` 1.334, `mandarin` 1.317, `puffer` 1.159;
sunlit ring-edge `ornate`, `parrotfish`, `yellow`) as settled art state; eye gate
registries and `HEALED` / `DRIFT` / `NEW FAULT` teeth unchanged and green
(`v0.25.50` symmetric head-on `c4` `turn2` re-bake also healed `stripebelly_puffer`
and `ornate_butterfly` to `PASS` in `eye_readability_probe.py`).
*(Historical 2026-12-05..09 ledger below:)* The three blocking words all arrived 2026-12-05 (queue walk): `V-60` = B paint one species
first, `V-61` = A thicken the ring in the keyed cutout and re-bake the garibaldi, `V-62` = yes, wired as a suite
stage.** **2026-12-09 status: the three 2026-12-05 words are executed and their premises tested.** The
V-64/65 paint lanes ran 2026-12-08: graded re-bakes tone-clean, and the GLB-skin paint hit a
measured structural ceiling — texture paint cannot survive the projection to sprite scale
(fixture `pilot/fixtures/v64_paint_transfer_ceiling_v1.txt`; white-saturated paint survives
~+13 luma where the law needs ~+31; shipped eyes read 0.95/0.85/0.93; the 1.334 was a turn2
subpixel artifact). V-75 SIGNED B: the domain is widened with the eye-size term, and the
corrected eye-law record is committed (22 species on both regimes; the ratio term never gated
the fleet). **V-76 SIGNED A (2026-12-09) EXECUTED:** ring shape (`arc >= 0.35`) now
decides for every measurable fish including sunlit heads (`convict_tang`/`hawaiian_sergeant`/
`humuhumu` PASS; `ornate_butterfly`/`parrotfish`/`yellow_tang` FAIL `ring edge` in
`EYE_OUT_OF_RANGE_BASELINE`), brightness stays report-only, V-75 B ratio domain teeth
stay intact (`EYE-GATE PASS 10 green, 6 failing [3+3]`, `EYE-SELFTEST PASS 15/15`).
What blocks the lane now is post-verdict art changes and human promotion, not a missing
rule or measurement. The old blocker named here,
`VERIFY-44`, was **signed 2026-12-02** ("fix the checker's aim, then count the work"), so it is no longer what
holds this lane; `V-53` (2026-12-04), `V-54`, `V-56`, `V-58` and `V-59` are signed too. Answered 2026-12-05
against those three cards: **`V-60` B** (paint, one species first), **`V-61` A** (thicken the ring in the keyed
cutout and re-bake the garibaldi; the mandarin is hand work and is excluded from the colour-probe route), and
**`V-62` yes** (`eye-anchor-record` is a QUICK stage now, 0.10 s). Fleet eye gate (`eyeread`) is wired
into `fish_gate.py`; `V-39` spotfin closed accept-as-is (`d117ba3`), `V-40` yellow_tang landmark median signed
(`d117ba3`), and `V-41` sunlit calibration domain (`SUNLIT_HEAD_MAX = 120.8`) signed (`75660d9`). Full-law replay
diagnosis of the 4 remaining in-domain defects (`9af887b`) split them four ways (1 gate artefact, 1 double fault,
2 zero-anchor species).

**What each unchecked box below actually waits on (measured 2026-12-05).** None of them is free art work, and
leaving that implicit is how a lane looks bigger than it is:

| box | waits on |
|---|---|
| `yellow_tang`, `convict_tang`, `humuhumu`, `hawaiian_sergeant` (the four `V-60` measured dead-front: the tang keeps a one-pixel-wide round mark, the convict one mark of 47 px against 346, the humuhumu two tall marks 14×69 and 56×133, the sergeant two matching marks on fin tips where the body is 0.03 of its width) | **`V-60` B signed; paint executed 2026-12-08 and hit the measured transfer ceiling** (`v64_paint_transfer_ceiling_v1.txt`) — the paint road is closed by measurement, not by taste; the live options sit on hub V-75/V-76 |
| the ring on `garibaldi_damselfish` + `mandarin_fish` (the `V-56` art word is already given) | **`V-61` A executed as far as the bytes allow** — the unpainted-re-bake control disproved the premise (ring already present on a different vintage; route audit: the shipped sheet is the V2 3D-film child), the re-scope landed as `V-64` A → executed → same structural ceiling; both fish's live options sit on hub V-75/V-76 |
| `achilles_tang` (local eye-ring repaint) | art byte change + promotion word; the TANG-01 case law bans a global brighten, and `V-60`'s answer does not cover this species |
| `moorish_idol` frontal UV re-anchor, `raccoon_butterfly` re-film | free in principle (no verdict blocks the route), but both end in an art promotion, which is the human's word. `raccoon_butterfly` is measured unattested today: `fish_manifest.json` carries `filmed_ids = {"raccoon": "superseded"}` with **no** `current` id, against `S2byellow: current` on yellow_tang and `T04achilles: current` on achilles_tang |
| `milletseed_butterfly` + `pyramid_butterfly`, `hawaiian_sergeant` | new source art: a higher-fidelity head crop, or the direct-2D photo route replacing an AI-painted emission texture. `pyramid_butterfly` is also one of the three NO-FACE species under `V-54`, which recorded them as not judgeable |

No art, gate, threshold or manifest byte has moved on the strength of this table; it is a ledger, not a plan of
record.

### Viewer story

Head-on, every species must read as having two eyes with a visible eye
line, not a fused dark band or an eyeless head (the queen "cyclops/
goggles" defect class, now fixed for queen by `queen_angelfish_v4`, is
latent fleet-wide).

### Root cause (measured, read-only audit 2026-11-28)

All listed species currently PASS every shipped gate
(`tools/webgl/pilot/v1_parity_gate.json`, `turn2_art_gate.json` fails=[],
`identity_mark_gate.json`) — there is NO head-on eye-readability gate.
The only probe that exists is the queen-only ad-hoc head-on 6x eye-line
pixel probe (`tools/webgl/pilot/fish_face_yaw_probe.py`).

### Tasks

> Gate-law ruling 2026-11-29 (DECISION-LOG, E2c evidence): strict two-bright-
> ring pairing FAILS the accepted queen art — her head-on cell presents one
> law-qualifying annulus (swim warp tilts the face; the content-top centroid is
> fin-biased). Fleet verdict law = l1 AND l2: ring law anchors the eye row,
> the queen's original eye-line law (≥2 dark segments split by bright gap)
> governs the read; cyclops fails l2 by construction. Slice E2d implements.
> `eye_anchors_draft.json` is diagnostic-only — hand-picked anchors are retired.
>
> Fleet audit TRUSTWORTHY 2026-11-29 (E2d `eb8b8af`, controls green): PASS 6
> (achilles_tang, green_chromis, pacific_blue_tang, queen, raccoon_butterfly,
> saddle_wrasse); FAIL 15 — ring edge: clown_wrasse, flame_angel, garibaldi,
> mandarin_fish, ornate_butterfly, parrotfish, pyramid_butterfly, spotfin,
> stripebelly_puffer, yellow_tang; fused band: anthias, convict_tang,
> hawaiian_sergeant, humuhumu, moorish_idol. Confirms 7 audit suspects;
> DISAGREES 1 (achilles_tang passes the eye line — its concern is the dark-ink
> pigment class, which this two-segment+gap law doesn't convict — use the
> pigment gate for it); NEW suspect flame_angel (the FISH-ART-09 tail species
> also fails the eye line). raccoon reads fine, so its concern is legacy/
> attestation, not eyes.
>
> VISUAL TRIAGE 2026-11-29 (orchestrator, 6x head-on crops, shots/EYE10/
> knifedge_triage.png): the FAIL set is NOT 15 clean art defects. At least two
> are probe/frame artifacts — moorish_idol (the story's known probe argmax-on-
> dark-band bug) and clown_wrasse (its cell-4 is edge-on/tail-on, not head-on:
> a per-species turn2 yaw mismatch, so the probe reads the wrong frame).
> stripebelly_puffer is a genuine low-contrast small-eye case, knife-edge arc
> 0.34, low priority. CONSEQUENCE: the audit is trustworthy only for species
> whose cell-4 is genuinely head-on; a per-species head-on-cell selection (or
> a facing pre-check) is a PREREQUISITE before any FAIL becomes an art ticket.
> Do not fund repairs from the raw list.
>
> HEAD-ON ADJUDICATION 2026-11-29 (orchestrator, facing scan `0c69377` +
> 7x c3|c4 montage shots/EYE10/headon_adjudicate.png): per-species head-on
> cell ruled from evidence — (1) FLAME_ANGEL head-on is c3 and PASSES there
> (c4 overshoots to a faceless sliver): NOT an eye defect, cleared. (2) CLOWN_
> WRASSE, PYRAMID_BUTTERFLY, SPOTFIN: no cell shows a face (c4 aspect 0.33–
> 0.70, content a vertical sliver) — an eye-unjudgeable YAW-ARC sheet class:
> the turn2 yaw warp for side-only photo cutouts squashes instead of turning; new
> defect class, not FISH-ART-08 eye tickets. (3) MOORISH_IDOL: c4 IS a face,
> but its eye sits inside the natural dark band — the l2 bright-gap law can
> never pass an eye-in-band: ruled LAW GAP, excluded from the fail tally until
> a band case exists (not an art ticket). (4) HAWAIIAN_SERGEANT passes only at
> broadside c0 — not creditable to a head-on law; its c4 face genuinely lacks
> a readable eye (soft side-render art) — real defect, route = better source
> art. Remaining REAL eye defects (correct cell, face verified): anthias,
> convict_tang, garibaldi_damselfish, humuhumu, mandarin_fish, ornate_butterfly
> (verify eye-in-band caveat before bake), parrotfish (tiny-eye biology, low),
> stripebelly_puffer (borderline, low), yellow_tang (already ticketed above),
> hawaiian_sergeant (source-art route). 10 defects, not 15.
>
> YT1 FINDING 2026-11-29 (evidence: shots/EYE10/yt1_diagnosis.png — shipped
> c4 @7x | t01c1 GLB 4-view render | gridded skin): the yellow_tang skin is
> NOT missing the eye — a crisp dark disc + bright periocular ring sits at
> ≈skin px (1560,350). The head-on smear is the yaw-90 projection compressing
> that single side-projection island (both eyes sample the same pixels).
> RULING: not a repaint-the-whole-face job; YT2 = periocular RING BOLDING in
> build/skins (gitignored candidate chain: backup+md5 originals, edit skin,
> re-export via t01c1_export.py, film turn2 only on the S2byellow route).
> Acceptance: eye probe PASS on the filmed f4 cell + no other-cell surprises;
> registry/manifest/tracked tables stay untouched (candidate law).

- [x] **NEW defect class (ruled 2026-11-29, E2f `cc543ae`): yaw-arc sheets with
      no face cell.** clown_wrasse, pyramid_butterfly, spotfin: the direct-2D
      turn2 "yaw" is a horizontal squash of a side-only photo, so at yaw-90 the
      runtime shows a faceless sliver (c4 aspect 0.33–0.70 vs queen 1.02). The
      species never show a face on banked turns on TV. Not an eye ticket — the
      turn2 law for 2D cutouts must produce a real face cell (source face photo,
      or an honest reduced-arc that never pretends to be head-on). Scout maps the
      mechanism; plan gate before any warp-law change (shader-is-spec law).
      ROUTE RULED 2026-11-29 (orchestrator): fix at RUNTIME, not art — the
      dormant FA07-R3 yaw-cap mechanism exists exactly for "a fish that must
      not present a fused/faceless cell" (call site live at main.brs L2382).
      Re-arm `faceYawCapDeg`: clown_wrasse / pyramid_butterfly / spotfin ->
      45.0 (no face at any cell; cap at the last honest 3/4), flame_angel ->
      67.5 (its measured face reads at c3); all else uncapped. The art-side
      fix (a real face cell for the photo route) stays a separate later lane.
      Candidate, UNDEPLOYED — slice ROKU-YC1, evidence law `YC1-LAW`.
      YC1-LAW **PASS 2026-11-29** (evidence `tools/webgl/shots/YC1/`, harness
      `tools/sim/yc1_yawcap_law.py`, run-4): U1 BEFORE presented cell=4 for
      pyramid_butterfly + spotfin uncapped; U2 AFTER zero over-cap lines
      (flame_angel max cell 3 = 67.5° cap, clown/pyramid/spotfin max cell 2 =
      45°); U3 every target incl. clown_wrasse logged real `[yawcap] arc`
      lines; U4 uncapped queen_angelfish still presents cell=4 (control
      bites). Witness fairness bought with two sanctioned zip-only
      amendments (forced-spawn; stats-tick flip nudge + forced bucket-weave
      that only feeds the production flip/weave gates — arc machinery
      untouched). Still UNDEPLOYED: promotion is a human deploy word.

- [x] The lever: generalize the queen head-on eye-line probe into a fleet gate (per-species
      eye-band segmentation, two-segment read, bright gap; asserts a dark disc surrounded by
      a bright annular edge — ring/arc of ≥~3x local head luminance, partial or full annulus
      — NOT eye-region brightness), ~~wired next to `snout_profile_gate.py` in the
      `tools/webgl/pilot/fish_gate.py` six-stage list~~ — GATE EXISTS + TRUSTWORTHY
      (E2d/E2f: per-species head-on cell, NO-FACE + law-gap classes, `21/10 fail/3/1`);
      ~~the fish_gate six-stage WIRING is still open (probe is report-only so
      far)~~ — WIRED 2026-11-29: `fish_gate.py` stage `eyeread` runs
      `eye_readability_probe.py --gate`, green = failing set EXACTLY the ten
      human-verified defects held in `EYE_GATE_BASELINE` (E1 ruling; same
      honesty law as idmarks KNOWN_DEFECTS — healed row, new fault, or
      fault-class drift all redden; all three red paths mutation-tested
      against the real fleet snapshot, control green exit 0; stage docs
      pilot/GATES.md "Stage 2c").
Unchecked boxes below are a ledger of routes, not live orders: every paint route was executed
2026-12-08 and hit the measured transfer ceiling (`pilot/fixtures/v64_paint_transfer_ceiling_v1.txt`);
what each box would still cost is governed by the V-75/V-76 cards until the human rules.

- [ ] yellow_tang — 3D loft, eye-region texture: the photo-skin UV smears the eye into a
      mouth band (film id S2byellow, `build/gltf/yellow_tang_t01c1{,_webgl}.glb` +
      `build/skins/yellow_tang_t01c1_skin.png`) → eye-region repaint on the skin + re-film.
- [ ] convict_tang — 3D loft, pigment/contrast: the sheet stage desaturates thin faces (ink
      0.79→0.82 saga, review card tang-s2c; `convict_tang_t01c1_thk{,_webgl}.glb` +
      `_skin.png`) → bounded dark-ink/eye-band restore warp pass.
- [ ] achilles_tang — 3D loft (`achilles_tang_t04.glb`, VERIFY-23 closed), pigment: the
      pinned dark photo (md5 27395c91…, ink median 20) crushes the eye read on an
      already-dark face → LOCAL eye-ring repaint only — the ring is measured in the photo, so
      the repaint restores a feature rather than inventing brightness (TANG-01 case law bans
      global brighten).
- [x] moorish_idol — 3D (`moorish_idol_v3.glb`), UV mapping: the v2/v3 flat side-projection UV
      fuses the eye ring (queen-minted law, DECISION-LOG ~L5902) → frontal UV re-anchor per
      the `tools/fish-3d/queen_frontal_reanchor.py` / `queen_frontal_strip.py` playbook.
      **BOTH ROUTES EXECUTED + MEASURED DEAD 2026-12-10 (re-anchor k~0 - no asymmetry, centroids
      0.0002; split CORRIDOR_NONE - atlas 91.6% occupied, `tmp/v77/corridor_e2.log`); attestations
      clean, GLB untouched. Gate-PASSES as law-gap; remaining routes: FAIL-STOPped t04 rebuild or
      accept the law-gap - a taste word.**
- [ ] raccoon_butterfly — 3D loft but LEGACY/unattested (`tools/fish-3d/fish_manifest.json`
      current_ids=[], last touched 65bf12d, pre-tang-face arc) → re-film from the current
      loft through the six-stage gate, then eye-check.
- [x] spotfin — **CLOSED 2026-12-01, VERIFY-39 accept as-is.** Premise measured
      FALSE 2026-11-30 (card `spotfin-band-39`, crops `tools/webgl/shots/SPOTFIN/`).
      Shipped cruise cell: eye band column median 42 vs head background 179 = **0.23x
      contrast** (band reads near-black on white); whole-sheet luma distribution
      indistinguishable from the raw cutout (p5/p10/p50 84/103/169 vs 85/102/169) —
      the dark-ink 0.55 pass PRESERVED the identity band, it did not crush it. Inside
      the band a bright structure survives (band-region luma p90 148, max 192) = the
      outline read. The faceless head-on cell stays runtime-covered by the YC1 45° yaw
      cap. Signed word: accept as-is. No re-key, no art-byte change.
- [ ] milletseed_butterfly, pyramid_butterfly — direct-2D photo cutouts
      (`src/milletseed_butterflyfish_irvine.jpg`, `src/pyramid_butterflyfish_zerpe.jpg`):
      the face is one photo's lateral pixels and `_l` is a mirror, so eyes smear under the
      swim warp → higher-fidelity head crop (repaint or re-cut) on the card; no re-bake route.
- [ ] hawaiian_sergeant — flat-render-2d: shipped art is a magenta-keyed side-profile render
      of the AI GLB `tools/fish-3d/models/Hawaiian_Sergeant.glb`; eyes were AI-painted onto a
      flat emission texture and never photo-verified → replace the source via the proven
      direct-2D photo route, or repaint the eye region (both roads measured 2026-12-09:
      repaint died with V-64/65's transfer ceiling — `v64_paint_transfer_ceiling_v1.txt`;
      the photo route ran slice 1 on the human-picked Commons CC BY 4.0 source — fetch,
      white-balance, polygon cut all clean — but the native crisp pupil WASHES OUT at
      cruise scale, pale-pupil FAIL on the gate's own measure_cell; panel
      http://192.168.1.49:8094/shots/V77/sergeant_slice1_evidence.png, record
      tmp/v77/sergeant_slice1_v1.txt, CREDITS row logged candidate-not-promoted. The one
      remaining road is a 2D paint step on the source-scale cutout — milletseed's
      head-crop precedent — not yet funded; the sergeant is also one of the four V-60
      fish).

### Reference-law finding (measured 2026-11-28)

Both species legitimately have a DARK eye — an "eye region brighter than head" gate
is WRONG for them; the probe must assert an OUTLINE read.

- achilles_tang (`tools/fish-photo/src/achilles_tang.jpg`, 1152x864, eye ≈(959,361)): pupil
  #111213 L≈18 = 0.43x head; periocular annulus #444A51 L≈73 = 1.7x the #292A2D L≈42 head
  pigment; ring band r12–26 (~8–14 px wide) around a ~24 px pupil; separate white cheek
  teardrop. The pinned studio skin renders pupil+ring the same way.
- moorish_idol (`tools/fish-photo/src/moorish_idol.jpg`, 1024x1024, pupil ≈(764,346)): pupil
  core L≈30–40 (same class as the black band, L≈26–56), encircled by a ~3–6 px blue-white
  ring L≈145–230 (~3–6x the band) merging rearward into the white facial stripe behind the eye.

### Task 1 first run — probe exists, calibration is NOT done (measured 2026-11-28)

`tools/webgl/pilot/eye_readability_probe.py` (pilot-only, report-only; wired into
no gate) over the shipped turn2 head-on cell: **3 PASS (achilles_tang, humuhumu,
raccoon_butterfly), 19 FAIL, 2 skip** (milletseed_butterfly, pink_maomao — no
turn2 sheet; reported as skip, never PASS). `evidence_png()` writes a crosshair
overlay per cell for exactly this kind of diagnosis; overlays land under
`tools/webgl/shots/` (git-ignored by design — review images stay off the repo).

**The reference species failed, so the FAIL list is not an art verdict yet.**
Queen_angelfish v4 — the fish whose fused-band defect was fixed and signed off —
reads FAIL, and the crosshair shows why: the disc anchored at (432,231) on the
dark BLUE HEAD BAND, radius 57 px, while the actual eyes (dark pupils in yellow-
orange periocular rings) sit at ≈(300,290) and ≈(435,290), inside the green band
but outside the disc — [queen overlay](http://<CANONICAL_HOST>:8094/shots/EYE-READ/eye_evidence_queen_angelfish_r.png),
alongside the achilles (PASS) and moorish overlays. Two measured law bugs account for 9 of the 19 FAILs:

- **Unreachable threshold (2 species: spotfin 278.4, yellow_tang 260.8).** The
  law takes `ring_thr = max(1.35×head, 2.5×disc)` with no luminance ceiling — on
  a bright head (luma 150+) that exceeds 255, so no pixel can ever satisfy it.
  Any bright-headed species is a guaranteed FAIL regardless of art.
- **Disc search is unbounded in size (7 species: garibaldi 47, hawaiian_sergeant
  43, mandarin 36, pacific_blue_tang 50, parrotfish 36, queen 57, saddle_wrasse
  35).** Head-on content is only 41–71 px wide, so an eye disc is single-digit
  native px; the detector instead locks onto the largest dark region (the queen's
  blue band), which guarantees a low ring-contrast read.

The remaining 10 FAILs are the honest candidate list — `clown_wrasse` (widest
dark run 0.58 of the head, 0 bright gap columns) and `moorish_idol` (0.12 wide,
72 gap columns) read as the fused-band class, which is what this gate is for.

- [x] Fix the two law bugs (ceiling on `ring_thr`; bound the disc radius to a
      plausible eye fraction of head-on content width), re-run, and require
      queen/achilles/moorish to read PASS before any FAIL on the list above is
      treated as an art defect. CLOSED 2026-11-29: both bugs shipped
      (ceiling `04f3e1b`; `EYE_R_FRACS` bound live in measure_cell), anchors
      read queen PASS / achilles PASS / moorish law-gap held. The follow-on
      "2.5*disc unreachable" question was measured fleet-wide the same day —
      see the ANSWERED paragraph below the candidates (NO law change ruling).
      STATUS 2026-11-29: CEILING DONE (E2g `04f3e1b`, 215.0, controls exact,
      fleet unchanged — engages only parrotfish thr 225->215). Disc-radius
      bound still open. NEW measured law question from YT2/E2g: the `2.5*disc`
      term itself is unreachable at cell scale when the disc is 2-3 native px
      (yellow_tang needs 211 on a 151-luma head; art bolded 133->161 in vain —
      art lane CLOSED two-strike). Candidates: scale the disc term with a
      resolution floor, or use ring-vs-head only when disc < 4 px native.'
      Measure fleet-wide before any change.' ANSWERED 2026-11-29 (measurement =
      `pilot/eye_law_variant_measure.py`, report-only, evidence
      `pilot/eye_law_variants.json`; CONTROL: the variant copy reproduces the
      shipped gate's L1 exactly on all 17 gated sheets). Three findings:
      (1) EVERY graded disc in the fleet is <= 2.8 native px, so head_only =
      floor4px = floor3px — both candidate shapes collapse to the SAME law at
      cell scale; (2) the disc term binds L1 on exactly two sheets
      (garibaldi_damselfish, mandarin_fish, whose 2.8/2.2 px dark blobs score
      better than their small true-eye candidates), and dropping it flips BOTH
      L1 to PASS but NEITHER overall verdict (the eye-row law keeps both FAIL;
      reason relabels ring edge -> fused band); AND — the decisive one — on a
      FULL-verdict pass through the unmodified measure_cell with
      `RING_DISC_MIN = 0`, flame_angel (a human-cleared PASS, E2f) FLIPS TO
      FAIL: without the disc term its anchor slides to a different small dark
      disc whose eye row then fails the two-segment law. The disc term is not
      a dead letter at cell scale — it is what pins flame_angel's correct
      anchor. (3) on yellow_tang the BINDING term is 1.35x head
      (203.4), not 2.5x disc (141.5) — the "2.5*disc unreachable" premise was
      measured under the pre-bound detector and does not survive the bounded
      disc bytes. ORCHESTRATOR RULING 2026-11-29: NO law change. The candidate
      floor/head-only shapes do not fix any verdict (10/3/1 under all of them)
      and actively regress a verified green (flame_angel), so they fail the
      E1 evidence bar; yellow_tang's reach problem lives in the head-ratio
      term, which is the separate bright-head question. The flame_angel
      regression + the two L1 flips are recorded so that if the disc or
      eye-row law ever changes, these sheets re-enter adjudication from this
      exact evidence.
- [x] Report the corrected PASS/FAIL/skip split with overlays for every FAIL
      (an eye-anchored overlay is the only acceptable evidence here — the queen
      false FAIL proves a bare number is not).
- [x] Substrate caveat SETTLED 2026-11-29 by the named measurement (`pilot/
      skin_eye_measure.py`, report-only, evidence `pilot/skin_eye_measure.json`).
      Trigger met (fleet still 10 FAIL post-recalibration), so the skin probe
      ran: eye placed by the eye-facing gate's OWN finder + ocellus law, and the
      scale-INVARIANT metric compared (ring/pupil at native skin px vs the
      committed sheet ring/disc for the same disc — a head-mean denominator does
      NOT transfer across scales; the naive version faked a queen-control FAIL
      in run 1 and was rebuilt; the control now passes on all three sheet-PASS
      3D species — queen 2.71, achilles 5.62, pacific_blue_tang 4.57 on-sheet).
      FINDING: the eye structure is PRESENT in every measurable defect's skin —
      skin ring/pupil 3.1–83.8× at native scale, disc radius 23–47 px (the cell
      keeps 1–2 px) — so 8/10 defects are DOWNSTREAM of the pigment (the
      film/bake chain crushes a real structure to a smear); 0 are UPSTREAM; 2 skip because no finder-eligible
      eye exists in the skin at all (ornate_butterfly eye-in-band caveat,
      parrotfish tiny-eye biology — both stay the source-art/biology tickets
      already ruled). hawaiian_sergeant's "better source art" route is
      CORRECTED by the measurement: its eye reads ring/pupil 3.11 in the skin
      (vs 2.92 on the sheet), so it
      is a downstream case like the rest. flame_angel and raccoon_butterfly are
      2D-photo route: no skin exists (fish.js GLB census — recorded honestly,
      not counted).
      RULING (orchestrator 2026-11-29): the law does NOT move wholesale
      upstream. The gate measures what the TV shows, and the fused eye is what
      the viewer gets — sheet-level stays the law's seat, baseline unchanged.
      What moves is the REPAIR ROUTE: one bake-chain lever (ring survival at
      cell scale) now covers the whole ring-edge/fused family from a single
      root cause, which YT2's two strikes could not hit (skin-level bolding
      fails precisely because the crush is downstream of the skin).
- [x] RING-SURVIVAL bake-chain lever (opened 2026-11-29 by the caveat
      measurement): where in the film chain does the 23–47 px-radius skin eye
      lose its contrast at cell scale? Scout the film/bake resolution path
      (supersampling, resize law, shader ring term) with one species end-to-end
      BEFORE any bake-law change (shader-is-spec + plan gate laws apply;
      acceptance = EYE-GATE flips a named defect row to HEALED at unchanged
      sheet dims, then fleet legend + motion strips per the legend law).
      SCOUT ANSWERED 2026-11-29 (`pilot/ring_survival_scout.py`, report-only,
      evidence `pilot/ring_survival_scout.json` + `shots/RINGSURV/
      ring_survival_stations.png`). Chain: CBEND19 report row == shipped
      yellow_tang turn2 (bytes_r 43814 == shipped size); my rebuild of cell 4
      through the production assembly law byte-compares to the shipped cell to
      1 paste-rounding px — the reconstruction IS the chain. MEASURED, gate's
      OWN law: yellow_tang FAILS ring edge at FULL FILM RESOLUTION at every
      yaw (arc 0.00 < 0.35; ring 1.04–1.08x head vs the 1.35x law; head-on
      negative content 468x812 px growing to 1215x837 px across the arc), and the same verdict at DS (1.42) / rebuilt-CELL
      (2.344) / SHIPPED (2.344) — the assembly TRANSMITS, it does not crush.
      humuhumu agrees across the whole ring/pupil chain (skin 4.31 -> master
      film 6.3 (n=24) -> production-downscale reconstruction 4.08 (n=20) ->
      shipped cell 4.21: survives every station) while its gate-law verdict is
      fused band at full res AND at cell. RULING: the resize/supersample lever
      is EXONERATED by measurement — no resolution change can heal these two.
      CORRECTION to the caveat entry above (measured-numbers law): its
      "8/10 DOWNSTREAM (the film chain crushes)" attribution compared the
      skin's ring/PUPIL ratio against the sheet's HEAD-relative gate ratio —
      two different denominators. The scout ran the gate law itself at film
      scale: the failure is HEAD-RELATIVE CONTRAST AT/SOURCE OF THE RENDER
      (the ring is bright against the pupil — that part of the earlier
      finding stands — but never beats the head mean by 1.35x, at ANY
      resolution). The repair route therefore points UPSTREAM of the resize:
      skin pigment contrast (a bright periocular gap that beats the head),
      species by species — which reopens the funding question the caveat
      thought it had moved past; that is a human art-lane call, not a gate
      nuisance — REGISTERED 2026-11-29 as VERIFY-34 (card ring-eyegap-34,
      evidence shots/RINGSURV/ring_survival_stations.png): fund the eye-gap
      art lane, accept the held defects as permanent, or reformulate the law.
      FLEET SWEEP 2026-11-29 (`pilot/film_scale_sweep.py`, report-only, evidence
      `pilot/film_scale_sweep.json`): the exoneration generalizes — the gate law
      run at native film resolution on the sampled master frames of EVERY
      held-defect species with a master on disk (anthias, convict_tang,
      ornate_butterfly, parrotfish, stripebelly_puffer, yellow_tang) FAILS 6/6
      frames each, same verdict class as the shipped cells across a ~10x
      resolution gap (hawaiian_sergeant/garibaldi/mandarin: no master, honest
      skips; humuhumu's swim master is pose-dependent 3/6, its head-on film
      negative fails fused band per the scout). Source-level failure is
      fleet-wide; sweep evidence wired into the V-34 card.

### Task 1 recalibration — three law bugs fixed, queen verified on the eye (measured 2026-11-28)

The two bugs above were fixed and a third surfaced while verifying them. Fleet
now **7 PASS / 15 FAIL / 2 skip** (was 3/19/2). Law changes, all in the probe:

1. **8-bit ceiling** — `thr = min(max(1.35×head, 2.5×disc), head + 0.75×(255−head))`.
   K=0.75 is derived, not tuned: the cap never weakens the ratio term for
   `head ≤ 173.9`, above the brightest measured head in the fleet (yellow_tang
   150.7), and it only removes the pre-fix values no pixel can reach (spotfin
   278.2 → was unsatisfiable).
2. **Eye-sized discs only** — candidate radii bounded to `EYE_R_FRACS`
   (0.015–0.05 of head-on content width ⇒ disc diameter ≤10% of width), and the
   *smallest* law-passing radius wins instead of the strongest score. The old
   detector sat at r 35–57 px (8.5–14% of width): always a band or blotch.
3. **Containment** (`DISC_FILL_MIN = 0.85`) — found while verifying fix 2: a disc
   can satisfy the outline law while hanging off the fish's own edge (humuhumu
   "eye" at (412,175); its mirror side measured a *bright* core 205, i.e. not
   anatomy). Measured separation: queen eye fill 1.00, humuhumu notch 0.73.

**Calibration is now proven by overlay, not by a number.** queen_angelfish v4 —
the human-signed-off fixed art — anchors at (317,269) r 6 fill 1.00, disc
luma 54.5 vs ring 147.8 (1.50× head, 2.71× disc, arc 0.66) → PASS, and
`shots/EYE-READ/eye_evidence_queen_angelfish_r.png` shows the disc sitting on the
dark pupil inside its yellow-orange periocular ring, both eyes reading as separate
segments. achilles_tang PASS (r 4, y/content 0.228).

- [x] Triage the 15 remaining FAILs **by overlay**, one accepted defect class per
      round, before any of them becomes an art story: `clown_wrasse` (arc 0.34)
      and `stripebelly_puffer` (arc 0.34) are knife-edge against ARC_MIN 0.35, so
      they may be law, not art.
      DONE 2026-11-29 via facing scan + 7x adjudication montage + E2f: raw 15
      -> 10 fundable defects, 3 NO-FACE (yaw-arc class), 1 law-gap (moorish,
      see next bullet), flame_angel cleared. clown_wrasse WAS law not art.
- [ ] **Known remaining limitation — single-disc argmax.** moorish_idol still
      anchors at y/content 0.553 while its eyes sit near 0.29 (the pale rings are
      visible near the top of `eye_evidence_moorish_idol_r.png`), so its L2 read
      ("1 segment, widest 0.09") measures the wrong row and must NOT be read as
      confirming the fused-ring defect. The principled law for a head-on view is a
      **symmetric eye pair** (two dark discs at equal height, mirrored about the
      cell axis, plausible separation) rather than one argmax disc — that is the
      next slice, and until it lands no L2 reason is trustworthy.
      STATUS 2026-11-29: E2f excluded moorish_idol from the tally as a named
      LAW-GAP class (measured to JSON under `law_gap_verdict`, never counted),
      so the fleet verdict no longer asks art to satisfy a law the detector
      can't apply to an eye-in-band. Symmetric-eye-pair law remains the open
      slice; ornate_butterfly (still in the 10) must be checked against this
      class before its skin bake.

### Eye law reformulated as a calibration domain (measured 2026-12-01, VERIFY-41)

The 1.35× ring law is a **head-mean self-reference**: the annulus it measures is
part of the head it divides by, so painting the ring brighter raises `Hm` too.
The funded yellow_tang lane proved this empirically — strike 2 lifted the ring to
`202.6` but pushed the head mean `150.7 → 161.1`, so the ratio moved only
`0.88× → 1.26×` and still missed `1.35×`. On a solid-colour head no amount of
art satisfies the law.

The film is the calibration evidence (`eye_readability_gate.json`, 21 species,
17 gated). Sorted by head luminance, the human-cleared PASS anchors are:

| head | species | verdict |
|---|---|---|
| 33.7 | achilles_tang | PASS |
| 52.6 | pacific_blue_tang | PASS |
| 78.7 | saddle_wrasse | PASS |
| 83.5 | flame_angel | PASS |
| 97.0 | raccoon_butterfly | PASS |
| 98.5 | queen_angelfish | PASS |
| **120.8** | **green_chromis** | **PASS (brightest cleared)** |
| 121.7 | humuhumu | FAIL |
| 125.5 | hawaiian_sergeant | FAIL |
| 136.2 | parrotfish | FAIL |
| 136.5 | ornate_butterfly | FAIL |
| 142.5 | convict_tang | FAIL |
| 150.7 | yellow_tang | FAIL |

Every head above `120.8` failed and **no** head above it has ever been cleared by
a human. So the law has never been *demonstrated* in that range, and a failure
there carries no information about the art — the E1 posture (a pixel heuristic
calibrated elsewhere is not a fleet verdict).

**Execution** (`tools/webgl/pilot/eye_readability_probe.py`):

- `SUNLIT_HEAD_MAX = 120.8` — the brightest human-cleared PASS head.
- `Hm > SUNLIT_HEAD_MAX` ⇒ `verdict = 'OUT-OF-RANGE'`: numbers still measured and
  recorded (`law_domain`, `in_domain_verdict`), **no verdict emitted**. This is
  not a waiver: nothing is declared healthy, the probe stops judging outside its
  proven range.
- `EYE_OUT_OF_RANGE` records the six species measuring there, and `run_gate`
  polices the boundary in **both** directions — a species drifting into the band
  is `NEW OUT-OF-RANGE`, a recorded row returning in-range is `DOMAIN MOVE`.
  Measured teeth: domain→50 → 14 new problems; domain→200 → 12 domain-move
  problems. Brightening art cannot silently silence the gate.
- `EYE_GATE_BASELINE` keeps only the four **in-domain** defects: anthias (fused
  band), garibaldi, mandarin, stripebelly (ring edge). Fleet result:
  `EYE-GATE PASS (7 green, 4 failing, 4 held known defects, 3 no-face, 1 law-gap,
  6 out-of-range)`.
- Report-only advisory (`PUPIL_PASS_RATIO_MAX = 0.63`, the palest cleared PASS
  pupil ratio): five of the six out-of-range species still read a bright annulus
  or a dark pupil; **parrotfish** is the exception at `0.75×` head — flagged for
  art review, never failed.

**Alternatives measured and rejected first:** capping the head term alone leaves
yellow_tang at `arc 0.00` (ring `0.88×` head); lowering the eye-row segment floor
heals *everything*, including anthias, a genuine fused-band defect — size alone
cannot separate an eye from a pigment speck in a `110×62` cell. Domain-bounded is
the only shape that neither invents passes nor blesses defects.

Evidence: `tools/webgl/shots/EYE-SUNLIT/eye_sunlit_domain.png` (18 cards, whole
cell + boxed detector anchor, class-coded) and `digest.txt`, served on hub card
`eye-sunlit-41` as **VERIFY-41** (**SIGNED 2026-12-01: "accept the domain"**, `75660d9`,
`APPROVALS` row 47).

### Four in-domain defects diagnosed — split four ways (measured 2026-12-02, VERIFY-44)

Before touching art on the four remaining in-domain defects (`9af887b`, `APPROVALS` row 51,
`DECISION-LOG` 2026-12-02), a report-only full-law replay (`eye_verdict_at_anchor.py`,
reproducing published arcs to `0.000` max delta and exact segment counts across all 17
species) evaluated every legal anchor the gate would accept (`arc >= 0.35`,
`bg_in_ring <= 0.455`):

- **Sub-pixel scale:** every head-on eye in the fleet (cleared PASS anchors included) is a
  `0.5–2.8` native-px structure measured at `UP=6` NEAREST duplication. `measure_cell()`
  picks the argmax-contrast dark blob per radius and only then applies the law.
- **`anthias` (gate artefact):** 32 legal anchors, **20 real PASSes** (best arc 0.71, 2
  segments); its published anchor sits on a purple fin ray at the ladder floor (0.50 native
  px) with 53% of the annulus on background.
- **`stripebelly_puffer` (double fault):** fails both L1 and L2 (arc 0.34, 0 segments); 5
  legal anchors reach L1, **none passes L2**, so a gate-aim fix alone cannot clear it.
- **`garibaldi_damselfish` (0.09) & `mandarin_fish` (0.04):** **zero** legal anchors
  anywhere in the cell.
- `--facing-scan` geometry confirms cell 4 is genuinely the most head-on frame for all four
  (wrong-cell ruled out); hand-picked anchors stay retired (E2c/E2d).

Status: **VERIFY-44 SIGNED & EXECUTED (2026-12-02)** (`hub#eye-anchor-44`, `APPROVALS` row 51: "FIX THE CHECKER'S AIM, THEN COUNT THE WORK"). Zero art bytes touched.

### V-44 checker-aim fix and fleet re-measure (measured 2026-12-02)

Implemented in `tools/webgl/pilot/eye_readability_probe.py` with zero species names, zero
hand-picked anchors, and zero changes to L1/L2 thresholds or `SUNLIT_HEAD_MAX = 120.8`:

- **Halo legality (`RING_BG_MAX = 0.50` / `RING_FILL_MIN = 0.50`):** candidate discs must now
  keep at least half of their circular periocular halo (`(r+1)^2 <= d^2 <= (r+inner)^2`,
  `inner = max(2, round(0.55*r))`, via `ring_fill_map()`) on the fish silhouette (`bg_in_ring
  <= 0.50`), alongside existing `disc_fill >= 0.85` and `core <= 0.75 * Hm`. All 7 pre-V-44
  human-cleared PASS anchors already lay inside this bound (`0.000..0.455`, including the two
  partial-halo PASSes `achilles_tang` `0.370` and `green_chromis` `0.455`), while `anthias`'s
  tail-fin-ray anchor sat at `0.528`.
- **Zero-extrapolation ranking + full-law legal search:** legal candidates are ranked by
  `(ring - core) * ring_fill` (so background water in a partial halo contributes zero contrast
  instead of extrapolating a few bright edge pixels) and evaluated against the **full law
  (L1 AND L2)** at each ladder radius instead of stopping at one contrast-argmax blob.
  Smallest full-law-passing radius still wins (BUG 2 law).
- **Anchor integrity before → after (`eye_anchor_integrity.py`):**
  - `bg_in_ring` median: FAILs `0.311 → 0.000` (PASSes `0.000 → 0.000`); FAILs with `>25%`
    background in ring **`3/4 → 0/3`**.
  - `edge/r` median: FAILs **`0.70 → 6.50`** (`3.18–10.28`), PASSes **`4.28 → 7.76`**.
- **True measured post-fix art lane: 3 in-domain species (down from 4).**
  `EYE-GATE PASS (8 green, 3 failing, 3 held known defects, wall classes: 3 no-face, 1 law-gap,
  6 out-of-range)`:
  - **Cleared (gate artefact):** `anthias` (`FAIL fused band` at tail-fin `[140, 98]` `bg 0.528`
    → **`PASS`** at interior `[237, 75]` `r=3 arc 0.70 segs 4 bg 0.000`; removed from
    `EYE_GATE_BASELINE`).
  - **True 3-species in-domain art lane (`EYE_GATE_BASELINE`):**
    - `garibaldi_damselfish`: `FAIL ring edge` (`[175, 149] r=17 bg 0.288` → interior eye
      `[276, 215] r=5 arc 0.09 segs 1 bg 0.000 e/r 10.28`).
    - `mandarin_fish`: `FAIL ring edge` (`[313, 189] r=13 bg 0.142` → interior `[219, 90] r=6
      arc 0.18 segs 1 bg 0.000 e/r 3.18`).
    - `stripebelly_puffer`: `FAIL ring edge` → **`FAIL fused band`** (`[431, 140] r=15 arc 0.34
      segs 0 bg 0.334` → interior eye `[417, 151] r=4 arc 0.36 L1 PASS, segs 1 L2 FAIL, bg
      0.000 e/r 6.50`, confirming the `9af887b` full-law replay).
  - **All 7 pre-V-44 human-cleared PASS anchors preserved (0 regressions):** `achilles_tang`
    (`bg 0.370 → 0.000`), `flame_angel` (`bg 0.000`), `green_chromis` (`bg 0.455 → 0.364`),
    `pacific_blue_tang` (`bg 0.000`), `queen_angelfish` (`bg 0.000`), `raccoon_butterfly`
    (`bg 0.000`), `saddle_wrasse` (`bg 0.000`).

| species | class | cell | before | before anchor (`pos r arc segs bg e/r`) | after | after anchor (`pos r arc segs bg e/r`) |
|---|---|---|---|---|---|---|
| achilles_tang | gated | 4 | PASS | `[223, 90]` r=7 arc=0.54 s=3 bg=0.370 e/r=0.59 | PASS | `[220, 115]` r=4 arc=0.44 s=3 bg=0.000 e/r=4.78 |
| anthias | gated | 4 | FAIL (fused band) | `[140, 98]` r=3 arc=0.84 s=0 bg=0.528 e/r=0.67 | **PASS** | `[237, 75]` r=3 arc=0.70 s=4 bg=0.000 e/r=2.98 |
| clown_wrasse | no-face | — | NO-FACE | — | NO-FACE | — |
| convict_tang | out-of-range | 4 | OUT-OF-RANGE | `[262, 130]` r=4 arc=0.41 s=0 bg=0.000 e/r=14.53 | OUT-OF-RANGE | `[316, 49]` r=7 arc=0.37 s=0 bg=0.000 e/r=5.29 |
| flame_angel | gated | 3 | PASS | `[352, 258]` r=11 arc=0.40 s=2 bg=0.000 e/r=5.98 | PASS | `[308, 212]` r=3 arc=0.38 s=2 bg=0.000 e/r=17.40 |
| garibaldi_damselfish | gated | 4 | FAIL (ring edge) | `[175, 149]` r=17 arc=0.09 s=2 bg=0.288 e/r=0.76 | FAIL (ring edge) | `[276, 215]` r=5 arc=0.09 s=1 bg=0.000 e/r=10.28 |
| green_chromis | gated | 4 | PASS | `[166, 27]` r=4 arc=0.39 s=3 bg=0.455 e/r=0.75 | PASS | `[166, 28]` r=4 arc=0.35 s=3 bg=0.364 e/r=1.00 |
| hawaiian_sergeant | out-of-range | 4 | OUT-OF-RANGE | `[210, 108]` r=5 arc=0.50 s=0 bg=0.000 e/r=3.39 | OUT-OF-RANGE | `[253, 57]` r=5 arc=0.35 s=2 bg=0.000 e/r=1.84 |
| humuhumu | out-of-range | 4 | OUT-OF-RANGE | `[334, 127]` r=4 arc=0.41 s=1 bg=0.000 e/r=15.21 | OUT-OF-RANGE | `[310, 197]` r=4 arc=0.38 s=2 bg=0.000 e/r=18.58 |
| mandarin_fish | gated | 4 | FAIL (ring edge) | `[313, 189]` r=13 arc=0.04 s=1 bg=0.142 e/r=0.69 | FAIL (ring edge) | `[219, 90]` r=6 arc=0.18 s=1 bg=0.000 e/r=3.18 |
| moorish_idol | law-gap | 4 | GAP | — | GAP | — |
| ornate_butterfly | out-of-range | 4 | OUT-OF-RANGE | `[162, 146]` r=17 arc=0.04 s=0 bg=0.390 e/r=0.63 | OUT-OF-RANGE | `[378, 239]` r=5 arc=0.00 s=3 bg=0.000 e/r=2.51 |
| pacific_blue_tang | gated | 4 | PASS | `[191, 155]` r=5 arc=0.61 s=4 bg=0.000 e/r=4.28 | PASS | `[191, 155]` r=5 arc=0.61 s=4 bg=0.000 e/r=4.28 |
| parrotfish | out-of-range | 4 | OUT-OF-RANGE | `[297, 178]` r=13 arc=0.00 s=0 bg=0.315 e/r=0.69 | OUT-OF-RANGE | `[431, 138]` r=5 arc=0.00 s=1 bg=0.000 e/r=11.96 |
| pyramid_butterfly | no-face | — | NO-FACE | — | NO-FACE | — |
| queen_angelfish | gated | 4 | PASS | `[317, 269]` r=6 arc=0.66 s=2 bg=0.000 e/r=12.47 | PASS | `[317, 269]` r=6 arc=0.66 s=2 bg=0.000 e/r=12.47 |
| raccoon_butterfly | gated | 4 | PASS | `[289, 271]` r=4 arc=0.39 s=3 bg=0.000 e/r=23.50 | PASS | `[289, 271]` r=4 arc=0.39 s=3 bg=0.000 e/r=23.50 |
| saddle_wrasse | gated | 4 | PASS | `[405, 117]` r=9 arc=0.35 s=3 bg=0.000 e/r=4.22 | PASS | `[400, 127]` r=4 arc=0.36 s=2 bg=0.000 e/r=10.75 |
| spotfin | no-face | — | NO-FACE | — | NO-FACE | — |
| stripebelly_puffer | gated | 4 | FAIL (ring edge) | `[431, 140]` r=15 arc=0.34 s=0 bg=0.334 e/r=0.71 | FAIL (**fused band**) | `[417, 151]` r=4 arc=0.36 s=1 bg=0.000 e/r=6.50 |
| yellow_tang | out-of-range | 4 | OUT-OF-RANGE | `[393, 218]` r=9 arc=0.00 s=0 bg=0.244 e/r=0.89 | OUT-OF-RANGE | `[313, 214]` r=4 arc=0.00 s=0 bg=0.000 e/r=22.00 |

- **Selftest proof (`tools/webgl/pilot/eye_readability_selftest.py` / `eye_readability_probe.py --selftest`):**
  **10/10 controls PASS** — live fleet + all 7 pre-V-44 cleared PASSes + `anthias` (`max_bg=0.364`),
  L/R mirror symmetry across all 11 gated species, synthetic `>50%`-background fin-ray hijack
  rejection (`max_bg=0.580`) + edge-only `no-dark-disc` conviction, partial-halo rim-eye PASS
  (`synth bg=0.333`, `green_chromis bg=0.364`), historic `queen_v3` `_r`/`_l` + synthetic fused-eye
  conviction, erased-eye conviction, darkened-ring conviction, sunlit domain teeth both ways
  (`domain=50 -> 10 NEW OUT-OF-RANGE`, `domain=200 -> 6 DOMAIN MOVE`), and `EYE_GATE_BASELINE`
  honesty teeth (`HEALED` / `NEW FAULT` / `DRIFT`).
