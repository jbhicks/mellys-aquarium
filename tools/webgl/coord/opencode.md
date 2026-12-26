# opencode journal (slot A lineage, canonical checkout session)

## 2026-11-08 — refactor completion + GLB decimation + witness probes

### What shipped (pushed `feat/webgl-live`)
- `986d1a8` + follow-ons: completed `main.js` integration of `createWater()`/`buildCorals()`; restored `CORAL_SCANS`/`normalizeCoral`/`loadCoralScans` with `coral.js` helpers.
- `4f7566f`,`f1de4de`,`066baab`: `tools/webgl/decimate_fish.py`; decimated WebGL GLBs (preserve `COLOR_0`/aFish) verified via Blender+GLTF+browser load.
  - `yellow_tang.glb` 34.8MB/993k → `yellow_tang_webgl.glb` 2.13MB/16k (tex 1536x1027) — shared by yellow/convict/achilles
  - `humuhumu.glb` 22.9MB/600k → `humuhumu_webgl.glb` 1.36MB/15k (tex 1024x508)
  - Live reload: 18 fish incl. tangs/humuhumu/spotfin, 87 reef heads, no console errors; `window.__dbg` showed tang `verts:16663,mapSize:[1536,1027]`.
- `4b904f9` (rebased): traced `KHR_materials_pbrSpecularGlossiness` warning to gitignored `tools/fish-3d/models/spotfin_butterflyfish_-_chaetodon_ocellatus.glb`; converted via `tools/webgl/convert_glb_pbr.py` (extensions now specular/ior). Reload console `[]`, spotfin in fleet.
- `61b0de1`,`924a2a8`: `tools/webgl/analyze_witness_seam.py` (+ width-fraction ridge metric).

### Witness evidence (`:8082` shots, `status 200`)
- `A-opencode-witness-1794197298.png`, `-p0`, `-p50` (1932x1862): no single-row bright bands; seam zone 55–80% `|d| max=0.009047 p95=0.005161`.
- `A-opencode-witness-shot1280x720-1794197542.png` (1600x900): 4 marginal bands, width fractions ~33–35% (localized runs, max run 24px in probe) — not a full-width seam; seam zone `max=0.010938 p95=0.007358`. Debug strips saved (`debug-band-row{643,689,728,788}-shot1280x720.png`).
- Heuristic only; human visual verdict still needed for shaft/seam/boldness (BOARD).

### Observations
- Browser network API listed some GLTF fetches as `state: failed, net::ERR_ABORTED` with `statusCode 200`, but `performance` entries showed full transfer sizes and fleet loaded correctly — treat as reporting quirk unless reproduced functionally.
- Did not touch qwen’s claimed extraction lane (`fish-shader/fish/particles/reef`, caustics/specular audit). Main.js changes were minimal/isolated (GLB URLs). Gitignored build artifacts (`*_webgl.glb`, converted spotfin) are local; reproducible via scripts.

## 2026-11-08 (cont.) — task 37 follow-through (safe/verified partial)
- Rechecked state: `main.js` has unstaged qwen bake-mode WIP; `images/fish/*` modified unstaged; `bake_sheets.py` untracked — left untouched. BOARD shows B on Phase-10/shader extraction lane.
- `tools/fish-3d/render_fish.py`: made `gltf_rot_y_180` safe (orientation validation pending) after a test export with transform_apply corrupted geometry (len/spans changed badly). `gltf_s_flip` remains correct.
- Verified old vs fixed humuhumu GLBs in browser: old `sAtMinZ=0.934,sAtMaxZ=0.059` (inverted s), fixed `sAtMinZ=0.066,sAtMaxZ=0.941` (correct). Geometry orientation/spans identical in fixed-without-rotation-bake — confirms coupling: WebGL needs correct `s` **and** correct facing (yaw) to drop `flip`.
- Cleaned broken gitignored test artifacts (`humuhumu_*fixed*.glb`). Did **not** change live `humuhumu_webgl.glb` or `main.js`.
- **Next to finish task 37:** (1) produce humuhumu GLB with correct `s` + nose at `+Z` (validated export/post-process), (2) coordinate minimal `main.js` change (decouple `flipS`/yaw or set `flip:false` only for proven asset) once qwen’s main.js WIP is not overwritten, (3) re-run parrotfish skin+asset/sheet pipeline with `nose=right` and test `flipU` removal in isolation.


## 2026-11-08 (cont.2) — task 37: verified no-flip humuhumu asset path
- Added `tools/webgl/fix_fish_glb.py` (GLB post-process: `--rot-y-180` rotates POSITION/NORMAL/TANGENT 180° around Y, updates POSITION min/max; `--flip-s` inverts `COLOR_0.g` with uint8/uint16/unorm handling).
- Generated gitignored `tools/fish-3d/build/gltf/humuhumu_webgl_noflip_test.glb` from live `humuhumu_webgl.glb` with `--rot-y-180 --flip-s` (1,356,500 bytes; touched POSITION/NORMAL/COLOR_0.g).
- **Browser-verified (GLTFLoader):** `{"bbox":{"minZ":-0.27,"maxZ":0.33,"len":0.599},"sAtMinZ":0.941,"sAtMaxZ":0.066,"spanAtMinZ":0.04,"spanAtMaxZ":0.0535}` => nose (s~0, wider span) at **+Z**, tail (s~1) at **-Z**. This is compatible with WebGL `flip:false` and no `+PI` yaw.
- `curl http://127.0.0.1:8081/tools/fish-3d/build/gltf/humuhumu_webgl_noflip_test.glb` => `200`.
- **Remaining (coord/main.js):** when qwen’s unstaged `main.js` WIP is clear/coordinated, do minimal swap: `GLB.humuhumu = .../humuhumu_webgl_noflip_test.glb` (or promote name) + `SPECIES humuhumu flip:false` (or remove) and verify swim/yaw/fins/fleet in browser. Consider same post-process on fresh source exports to avoid inheriting stale decimation. Parrotfish `flipU` still needs full re-export/sheet pipeline.

## 2026-11-14 - yellow-only film prototype (snout-morph candidate)

- Claimed the film round (BOARD row above). Evidence root: `%TEMP%\opencode\yt_film\`.
  Morph itself was approved earlier this session: candidate `yellow_tang_snoutv1.glb`
  sha 25c6fc7a.., 452,899/539,049 out-of-region verts byte-identical, COLOR_0/UV/
  skin/indices unchanged; production `build/gltf/yellow_tang.glb` untouched.
- Film source law: sheets from the full-quality loft only - the candidate IS that
  loft (same 34,803,952 B class, 539k verts), substituted at the bake boot by
  route-intercept of `/tools/fish-3d/build/gltf/yellow_tang.glb` (BAKE_GLB is a
  const map; no main.js edits). Provenance recorded from the intercepted bytes.

## 2026-11-14 (late) - yellow-only film prototype COMPLETE (candidate pending orchestrator review)

- Film: 24/24 swim + 5/5 turn2 negatives HTTP 200 via the 302-fulfill route intercept of
  BAKE_GLB/GLB URLs (route.redirect() absent in this Playwright build; in-handler body fetch
  dies on realm reset - the 302 pattern is the robust one, and route handlers must never throw).
  Candidate identity proven in-page (539,049 verts, z/x 2.5825, nose z 6.4035, COLOR_0).
- Continuity: cell 110x79 vs 110x75 (makeFish on-screen-length normalization - ~5% shorter body
  renders wider sections; cell width, strip width, pivot x, tone 0.999, gait law, seam 1.111 in
  fleet band, mirror laws byte-identical, 0 holes/edges). Full metrics `%TEMP%\opencode\yt_film\
  continuity.json`; report `REPORT.md` same root.
- Staged gates (worktree `<WIN_PROJECTS>/aquarium-ytfilm`, detached e41ca5c + swap
  commit 15d6250): all species sheets byte-identical except the 4 swapped (hash sweep).
  fish_gate FAILED STAGES: facing - measured FALSE POSITIVE (rise-rate discriminator tripped by
  the approved shorter snout; IoU 0.903 vs 0.724-flipped, tail region 0.960, snout gate PASS,
  legend eye-verified nose-right). turn2_check 15/16 - G5 constant +/-3px vs legitimate +5%
  aspect (relative pose0/swim0 0.948 vs prod 0.972). pigment/landmarks/photo/tank/holes/ship OK.
- Instrument lessons (candidates for GATES, need approval): facing probe needs an IoU-vs-legend
  cross-check (second misfire class on this fish); turn2 G5 should be a relative-height band.
- Sim stills machinery: worktree-built zips boot only to the brs-engine splash unless (a) the
  sim-runner shim `source/sim_entry.brs` is injected into the ZIP (cleaner_day_sim.py
  add_sim_entry - never in tree) and (b) .brs files are LF (checkout can hand CRLF). Built
  var_{cand,cur}_{day,twilight}.zip (forceHour 12.0 / 17.41 = Phoenix sunset bucket) + a second
  sim on :8667; canonical :8665 untouched. Worktree aquarium.zip restored to pristine candidate
  package (f97699ae, no shim); :8667 stopped.
- Live LOD derived: `yellow_tang_snoutv1_webgl.glb` 47,999f (=prod), 41,949v, 2.80MB,
  sha 1305e2a9.., COLOR_0 kept; caveat: prod LOD (24,371v) predates the loft rebuild - the honest
  comparison is payload/budget, decided at promotion. In gitignored build/gltf only.
- J: fresh RT prod set (8 species; canvas-path capture_fish.js re-confirmed broken: byte-identical
  color/sil, stale composite) + Jc-fish-yellow candidate pair; canonical J restored.
- Artifacts: legend current-vs-candidate, swim/turn GIFs, 6x zooms, studio equal-length A/B
  (pigment px +9.6%), sim day/twilight composites - `%TEMP%\opencode\yt_film\artifacts\`.
- RECOMMENDATION: promote, conditional on orchestrator visual review + rulings on facing/G5
  instrument items, LOD budget, and the v1 turn_yellow_tang gap (not re-filmed - scope).
  Promotion path = zero main.js diff.

## 2026-11-14 14:0x-14:3x A-opencode - YELLOW TANG snoutv1: instrument fixes, v1 re-film, full suite, PROMOTION to v0.25.21

- Orchestrator rulings received after visual review (candidate APPROVED, 7 rulings). Executed in order;
  correction cap honored: ONE reviewed candidate, no second art, no law weakened.
- Facing instrument: `sheet_facing_probe.py` rewritten verdict path (see BOARD row for numbers). The
  cross-check design REQUIRES reviewed art uncommitted in the gated tree (reference = git HEAD art); after
  this promotion commit it degrades safely to the rise-only path for future rounds.
- G5 instrument: `turn2_check.py` relative-band calibration + scaled controls + G8 species-leak allowlist.
- v1 legacy turn re-filmed from the SAME snoutv1 model (mid/far buckets showed the old pointy silhouette
  otherwise): `%TEMP%\opencode\yt_film\turn1\`, turn_check on negatives + baked metrics in evidence JSON,
  A/B strip `artifacts/v1_turn_ab_current_vs_candidate.png` eye-verified (rounder snout, same scale/gait).
- Staged 6-sheet suite (worktree reset e41ca5c + 6 dirty sheets, git HEAD = production art): fish_gate
  yellow_tang --photo ALL GREEN incl. embedded mirrored control firing; turn2 GATE PASS; pigment keep 106%;
  landmarks ncc 0.81; snout gate PASS; byte-sweep exactly the six vs canonical; build/gltf 0 diffs.
- 4 sim variant zips (6-sheet art; LF blob + shim law) + B2 stills; composites/GIFs rebuilt for promotion
  (legend bug found+fixed: candidate v1 row once rendered the swim cell only - rebuilt and eye-verified).
- Promotion: 6 sheets into images/fish/ (md5-verified against reviewed candidate bytes), studio GLBs
  overwritten in gitignored build dir (prod sha 3d0a7e85.. -> 25c6fc7a.., webgl a333c62c.. -> 1305e2a9..),
  report json merged, manifest -> 21 pure LF, evidence JSON + this journal + BOARD row.
- Promotion gates: preflight PASS; floor_gate PASS; caustics_gate ALL LAWS PASS; package.py x2 byte-identical
  (dist md5 6640a63f..); zip_verify_art 56 checked 0 mismatch; zip_verify_turns ALL MATCH; production sim
  :8665 served the exact dist bytes with ONLY the sim_entry shim added (art/manifest byte-verified verbatim):
  real boot -> `shots/B2-yt21-prodsim.png` - rounded snout in-tank, left-swimming fish render nose-left.
- Device NOT touched (offline per orchestrator; no probe, no power cycle). Commit + push on
  `feat/fish-integrity-milestone`: "simulator-verified; device deployment pending".
- Cleanup: :8667 worktree sim stopped, worktree aquarium.zip restored unshimmed (md5 == dist); canonical
  :8665/:8081/:8082 untouched servers left as found (web zip re-packaged unshimmed after the sim test).

- Post-commit instrument follow-up (same round): the facing cross-check fires only on bytes differing from
  HEAD, so after promotion the committed yellow art re-entered the rise-only path and (correctly for the old
  instrument, wrongly for this art) re-flagged. Fix = calibration registry facing_calibration.json: the
  review round persists its proof keyed to the EXACT sheet sha (yellow entry: IoU 0.906/0.754 whole,
  0.938/0.700 tail, ref 6fb1d12 legend-verified art, mirrored control passed). Committed calibrated sheets
  are RE-VERIFIED EVERY RUN by a self-referenced mirrored control; stale bytes drop to rise-only and say so.
  Tamper test: mirrored promoted bytes in the tree -> confirmed-BACKWARD + blocker, exit 1 (law intact);
  bytes restored, probe exit 0, only the yellow row differs from the original fleet table.

## 2026-11-14 15:0x-15:5x A-opencode - v0.25.22: legacy v1 turn regression -> containment, isolation matrix, Path A fix

- Orchestrator review found dark crease/line artifacts + olive cast on the promoted candidate v1 turn sheet.
  Contained FIRST (revert to 6fb1d12 bytes, a251158, pushed); swim/turn2 untouched per ruling.
- Diagnosis (in order per ruling):
  1. FILMED BOTH: fresh legacy-rig (28/58/85) films - B-turn-ytpremorph-f* (unmorphed prod GLB, preserved
     at yellow_tang_premorph_webgl.glb in the gitignored build dir) + the existing B-turn-ytsnoutv1-f*.
     Re-baked THREE negative sets through the exact turn_bake path (crease_bake_ab.py). Result:
     unmorphed+legacy-rig CLEAN == shipped luma/olive; candidate negatives bake CLEAN; the REJECTED sheet
     == re-bake of the stale 11-09 B-turn-yellow-f* negatives (the wrapper inherited FILMED id 'yellow').
     So neither the morph geometry nor the legacy bake path is at fault - the input negatives were wrong.
  2. SWEEP (explicit): all 24 swim cells + all 5 turn2 cells of the shipped v0.25.21 art: zero elongated
     interior dark lines per cell, luma 160-166, olive 121-135 - the promoted swim/turn2 art is clean.
- PATH A shipped (1 re-film iteration of the allowed 2): baked the CORRECT fresh morph negatives.
  verify_fix.py battery all green (see evidence JSON); tone parity vs the promoted swim sheet luma 0.998.
  Path B not needed - no runtime change, turn2 lazy-load behavior untouched.
- Full suite + manifest 22 + production sim (:8665 exact dist bytes + shim only, 12 boot frames, zero
  errors; tang roster appeared during the v21-session frames, current-hour roster in v22 frames) - all in
  tools/sim/yellow_tang_snout_v1_fix_evidence_v0.25.22.json.
- Housekeeping: puffer refs/probes left dirty-preserved (not committed); snout_profile_gate.py stays
  untracked per instruction; worktree sim stays stopped; canonical :8665/:8081/:8082 left as found.

## 2026-11-14 16:0x-18:1x A-opencode - v0.25.23: per-species tang morphs (convict + achilles) + permanent v1 parity law

- PART 1 (promoted as its own commit a2205c8, pushed): the stale-negative failure class from v0.25.22 is now a
  permanent fleet law. pilot/v1_parity_check.py: G1 structure + G2 tone + G3 crease parity (self-referenced
  interior dark high-pass ratio vs the species' OWN swim sheet - the ONLY instrument that rejects the control:
  tone bands alone cannot, ornate/saddle/anthias sit below the rejected sheet's luma ratios) + G4 line parity +
  P provenance (film_registry.json = every B-turn-* negative by id+md5+mtime; bake_provenance.json now emitted
  by turn_bake.py per bake; cross-id consumption, staleness, diagnostic-id certification, and unattested changed
  bytes all VIOLATION). Fleet 13/13 PASS (yellow attested, 10 legacy-frozen, control rejected 4x G3, v22 replay
  CAUGHT, exit 0). Bands calibrated on the production fleet, dark-animal yaw decay (achilles cell1/2 luma
  0.705/0.406) and spotfin pale-head desaturation measured, not hand-waved - the DISCRIMINATOR is crease parity.
- PART 2: the yellow snout-morph technique generalized per species. Both fitted from the SAME untouched shared
  sculpt (sha 3d0a7e85 staged read-only); geometry-only - COLOR_0/UV/gait bytes byte-identical, 452899
  out-of-region verts position-identical. Fitter law: same fields/penalties as yt_morph, but the photo side is
  THE GATE'S OWN segmentation (convict/achilles photos nose-R visually verified via overlays - thin-end auto law
  flips on protruding mouth tubes / lunate tails - instrument correctness fix, bands untouched; achilles bounds
  widened for search only, gd<=1.6). Both species GREEN at candidate m1 - correction cap intact.
- Filmed convictm1/achillesm1 (route 302 intercept of the repo-served build GLB; unknown bake ids silently fall
  back to SPECIES[0] - learned the hard way on the first capture pass, re-shot with real ids). 24 swim + 3 turn
  negatives each, all 200; baked through pilot_bake + the exact turn_bake path; provenance attested.
- Review: legend A/B + fleet legend + swim/turn GIFs + early-evidence studio montage (rendered-ratio cross-check
  agrees with analytic) - identities distinct (convict blunter/deeper, achilles dome), _r faces right.
- Suite on resulting bytes (ALL GREEN): fish_gate --photo both species 6 stages incl. ship, v1_parity 13/13 +
  control rejected, snout_profile PASS/PASS, pigment_gate/landmarks OK, sheet_facing_probe cross-check cleared +
  calibrated both (IoU 0.92/0.88), turn_check monotone (canyon = family edge-artifact precedent, baked cells 0),
  turn2_check PASS (ROUND_REVIEWED allowlist - v2 sheets for these species would STILL be a leak), preflight,
  floor, caustics, package.py x2 byte-identical (f6fdfc3d2b07, build 23), zip_verify_art 56/0/0, zip_verify_turns
  ALL MATCH; :8665 exact dist bytes + shim only, 6 boot + 8 tank frames zero errors, both species verified
  ACTUAL-size in-tank (composites in Temp artifacts). SIMULATOR-VERIFIED; DEVICE DEPLOYMENT PENDING.
- Notes for duty/next: (1) convict turn cell1 r22 = 1.80 vs band top 1.85 - passing, thin margin, don't re-tint
  this family's rig without re-measuring; (2) studio main.js still bakes convict/achilles from yellow_tang.glb -
  per-species GLB wiring is an OPEN ORCHESTRATOR DECISION (this round ships art bytes only); (3) fleet profile
  ranking: only spotfin remains RED (photo-side f6=13.2 - likely instrument/photo artifact, review pending);
  (4) stripebelly pilot PNGs + untracked probe scripts left dirty-preserved as found; servers :8665/:8081/:8082
  left as found (sim web zip restored UNSHIMMED, dist md5 byte-verified in place).

## 2026-11-14 19:0x-23:3x A-opencode - v0.25.24: spotfin reference-swap re-cut PROMOTED (stage 1 of claim)

- Orchestrator gates approved candidate #2 in-tree: eye band = contiguous dark run, cell cols 81-86
  (~0.90 body back), min luma 0.011-0.16 vs body 0.70; tail-base patch cols 22-30 min 0.102. The
  "washed violet bar" verdict had been candidate #1 (pre-dark-ink).
- Two root causes, both fixed in tooling not taste: (1) PHOTO_ALIAS still pointed at the old Cuba
  photo - the pigment gates were grading the WRONG reference all round; (2) the lit rig's warm key
  lifts red-rich violet ~+55 luma - new `skin_retone.py --dark-ink G` (blue-k inverse for red-lift,
  live-rig sweep g0 washed -> g0.55 near-black, body median untouched); recipe in the skin sidecar
  (gamma 1.0 / blue_k 1.3 / dark-ink 0.55 from the .preblue pristine).
- prep_fish_skin.py four keying/leveling fixes (--bgfield spatial-field key, keep-largest-component,
  core-px opaque, rotation envelope) + SHARED pilot/sheet_repair.py close_sheet_holes wired into BOTH
  bakes (61+5 membrane dust islands filled, 0 big/0 body). Regression battery
  tools/fish-3d/test_prep_fish_skin.py: 4 seed-11 synthetics, 7 assertions, committed pre-fix control
  testdata/prefix_prep_fish_skin.py FAILS all four laws (cw 389 vs 257; window luma 199 vs 91;
  coverage 0.913 vs 0.947; flat 0% vs field 22.6% ink on the gradient frame), determinism byte-exact.
- Promoted (film id spotfinv24b, registry rebuilt 33 ids/99 neg, spotfin id row -> superseded):
  spotfin_{r,l} 4bc395363eb7/a5f28dbdfea7, turn 6cb270105c45/9d6fdf0f8095; GLB 1e18e433433a 10,225,320 B
  (smaller than the 10,403,768 B replaced). Restore: spotfin.pre-v24.glb.bak + git bytes.
- Suite ALL GREEN on resulting bytes: fish_gate --photo (12 stages incl. ship, exit 0; tank 179/9.6/26.4
  vs photo 187/11.4/26.1), v1_parity 13/13 attested, turn2_check PASS (ROUND_REVIEWED -> spotfin),
  preflight, floor G1-G5, caustics ALL LAWS, package a5618eef07fb x2 identical (build 24, 10,237,748 B),
  zip_verify_art 56/0/0, zip_verify_turns ALL MATCH. Sim :8665 exact dist bytes + sim_entry/forceHour
  shim only (art/manifest entries byte-verified verbatim; web zip restored unshimmed): day(12.0) 8f +
  twilight(17.41) 6f, zero console errors; dist-sheet template NCC matched spotfin 14/14 frames at scale
  1.00 (100x71 design cell, 7.8% screen width), band+yellow fins read on left-facing school members
  (Temp spotfin24/sim/t24_sim_spotfin_{day,twilight}.png + zooms).
- Evidence: tools/sim/spotfin_reference_recut_v0.25.24.json; A/B, 6x zooms, fleet legend (13 species,
  production bytes), GIFs in %TEMP%\opencode\spotfin24\. SIMULATOR-VERIFIED; DEVICE DEPLOYMENT PENDING
  (device offline, not probed). PART A (tang GLB wiring + reproducibility proof) is next under the
  same claim; then the stage-3 batch (puffer fin-yellow, cleaner size, identity-mark retention law).

## 2026-11-14 23:5x-+ A-opencode - v0.25.24 PART A: tang GLB wiring + reproducibility proof (stage 2 of claim)

- Wiring (tools/webgl/main.js only): BAKE_GLB convict/achilles -> the staged m1 full-loft GLBs
  (byte-copies of convict_tang_m1/achilles_tang_m1, sha heads 87aa4fca/d966aa87, m1 files kept);
  GLB live map + SPECIES glb key get per-species LODs (decimate_fish.py 47,999f = the promoted
  yellow recipe; glb_bbox_parity worst aspect delta 0.0%; live studio page fetches all three tang
  LODs, 18 fish, zero console/page errors).
- PROOF (the point of the stage): re-filmed convictv24/achillesv24/yellowv24 through the WIRED
  ?bake= path - no route intercept anywhere - and baked with the committed pilot_bake/turn_bake,
  closure law OFF (v23/v22 bakes predate it), balance {1,1}, standard rig numbers. Result vs the
  promoted production bytes (md5-first, then pixel): alpha masks BYTE-IDENTICAL on all 12 sheets
  (6 swim + 6 turn, r+l); differing pixels <=0.037% of sheet with max |delta| 5/255, turn <=2.
  Repro negatives are NOT byte-equal to the v23 intercept films, yet the bakes converge - the
  committed pipeline + staged GLBs reproduce the promoted tang art. No art re-promoted.
- Instrument truth found en route: tree pilot/REPORT.json held STALE tang capture rows (turn cell
  68/74 vs production 71/79) - consuming them bakes the stale cell, not the art. Used this round's
  own pilot_bake REPORT rows via a temporary env overlay (since removed). FOLLOW-UP FLAG: the
  fleet-capture pass that regenerates REPORT.json overwrites promotion-round rows with diagnostic
  values - candidate defect for the stage-3 instrument batch.
- Hygiene: temp FILMED rows removed; repro provenance entries kept in bake_provenance.json
  (sheet_closure null = closure off, negatives = the v24 repro films); registry rebuilt 36 ids/
  108 negatives with the three repro rows 'diagnostic' (never a promotion source); v1_parity fleet
  ALL PASS, control still rejected 4x. Repro pilot turn PNGs restored to HEAD; repro bakes kept in
  %TEMP%\opencode\spotfin24\rebake\. Evidence: tools/sim/tang_glb_wiring_repro_v0.25.24.json.

## 2026-11-15 00:0x-+ A-opencode - stage 3(c): IDENTITY-MARK RETENTION law (instrument, no art bytes)

- pilot/identity_mark_check.py: per-species declared marks (dark ink, chroma_dark, saturated
  chroma classes, near-white + body-saturation wash ceilings) measured REF photo -> RENDER
  (J-fish + -sil true silhouette) -> SHIP sheet (alpha>8: identity ink lives in semi-transparent
  membranes - an alpha>=250 mask erases the puffer's own fin membranes, measured). Binding
  floors SHIP-vs-REF; render leg reported, REVIEW flag when the tank shows <0.35x a mark the
  sheet kept (non-fatal: tank light is not a fault). Per-class bands calibrated ON the current
  fleet bytes (derivation strings in MARKS; full table pilot/identity_mark_gate.json).
- Calibration findings: yellow classes had to split broad/vivid (the broad mask swallows the
  whole yellow body and cannot see the defect); spotfin REF must come from the committed
  --bgfield key (border-colour key provably drops the dark band on deep water - the v24 law
  again); cleaner REF keeps the green-swallow rejection.
- VERDICT: 12 species ALL RETAINED. Negative control convicted: committed pre-v24 washed bytes
  (testdata/spotfin_pre-v24_r.png, md5 35724483c1a1) FAIL 3 declared spotfin rules (blue_vivid
  2.94% vs cap 1.0; near_white 7.51% vs 5.5; body_sat 0.39x vs floor 0.55). Guarded open defect:
  stripebelly_puffer/yellow_vivid 0.71 vs floor 0.75 while the same render reads 1.5x - bake
  resolution, owner stage (a); KNOWN_DEFECTS row must be removed by the (a) promotion commit
  (healed-but-listed = hard FAIL). 4 REVIEW flags: anthias 0.26, ornate 0.20, saddle 0.19,
  cleaner 0.16 (render legs).
- Wired as permanent fish_gate stage 'idmarks' (after landmarks, fleet-level) + GATES.md Stage
  4d section. Verification fish_gate run (true-SIL recaptures, see next entry): ALL stages green
  incl. idmarks (IDENTITY-MARK RETENTION: ALL RETAINED, defects guarded, control convicted),
  ship 56/0, sholes 13/0 - the ONLY red is 'holes' for the NEW defect below.
- CAPTURE FORENSICS (why the J pairs had to be redone): the 2026-11-14 13:22 fleet J batch was
  invalid - J-fish-yellow-sil.png and J-fish-achilles-sil.png were BYTE-IDENTICAL (md5 214a2a10
  c258), i.e. mislabelled frames from the repro session, and the batch used capture_fish.js's
  RETIRED overrideMaterial method, which the BOARD 2026-11-12 law already proved FAKE on
  custom-shader fish. Re-captured all 14 species live-page side-by-side with per-mesh white
  swap + centre readback silcheck 227 (13/14 first pass + moorish after freeing a MAX_FISH slot;
  the boot roll of tang schools can starve later species - cull/respawn per pass). capture_fish.js
  itself patched to the true-SIL law (it is the instrument that mislead this round).
- NEW DEFECT FOUND BY THE HONEST MASKS (live path, NOT art): the three tang *_webgl LODs
  regenerated 2026-11-14 (PART A wiring) show 353-397 decimation pinholes each (0.05% area,
  dust max ~79 px) -> SEE-THROUGH under the dust law (<=50); the other 11 fish read 0-2 dust.
  Baked sheets unaffected (BAKE_GLB films the closed full loft). LOD recipe/policy = orchestrator
  decision; evidence in render_holes_probe.py header + fish_gate log fish_gate_truesil.log.
- Instrument gaps found en route: relay page.evaluate runs in an ISOLATED world (window.__* probe
  handles invisible) - capture automation must bridge through a main-world <script> tag; and
  MAX_FISH room (spawnSchool L905) means the live boot roll does not guarantee all 14 species.

## 2026-11-15 00:1x-+ A-opencode - stage 3(d): STALE-REPORT cell law (instrument, no art bytes)

- pilot/bake_contract.py: expected_cell() = promoted swim sheet geometry (24f contract, /12
  fallback); check_row() kills the bake with a named STALE REPORT ROW error unless the caller
  declares --allow-cell-divergence=<reason>; turn_bake.py wired (guard + new 'cell'/
  'cell_divergence' provenance keys so a declared candidate cell is auditable).
- Negative control = the FOUNDING fault replayed: test_bake_contract.py 6/6 exit 0, incl. the
  real measured stale rows 100x68/110x74 vs promoted 100x71/110x79; live-fire python
  turn_bake.py convict against the real stale tree row exits non-zero with zero PNG writes
  (tree rows left stale on purpose - they are the standing control until the next film round
  legitimately rewrites them). GATES.md bake-contract section added.
- Order per orchestrator: (c) -> (d) -> (a) puffer (one-frame size/filter A/B before any fleet
  cycle; KNOWN_DEFECTS row removed at promotion; build 25) -> (b) cleaner (~100px cell, ~30-40px

## 2026-11-15 (day 2) stage 3a - puffer 120 px cell promoted as v0.25.25 (build 25)
- Full stage-(a) cycle DONE on the approved plan (see BOARD RESULT 3a + evidence
  tools/sim/puffer_cell_size_v0.25.25.json). Commit: art 6 sheets + instruments + registry +
  manifest 25.
- Sim-capture law learned the hard way (INCIDENTS-adjacent, harness not channel):
  (1) hidden-tab capture: element-screenshot of #display via Playwright works and the canvas
  backing store stays the size of the screen; scene paints into the top-left 1081x639 CSS sub-
  rect of the 1600x900 box on this display - measure, do not assume; (2) toDataURL/getImageData
  read BLACK on the engine's canvas (WebGL-backed) - element screenshot is the only honest
  pixel route; (3) rAF-queue 'pump' init scripts desync the engine (canvas never paints) -
  NEVER polyfill rAF on the sim page; a fresh foreground tab + real rAF captures ~40 fps clean;
  (4) shot-server POSTs from the page now hit Chrome loopback-PNA - write frames from the
  relay's files.write instead; (5) species art arrives via a weighted lottery over catalog
  (puffer weight 5 = rarest; ~10-25 builds expected) - run TWO variant tabs in parallel and
  poll the console (main-world hook bridged via dataset attributes; relay page.evaluate is an
  ISOLATED world and cannot see page globals).
- Instrument law learned: single-luminance template NCC cannot see small tinted far-bucket fish
  (rocks outscore them); per-channel masked NCC is tint-gain invariant and matched the near-
  bucket puffer at 0.76-0.83 (rock floor 0.51) -> 137-143 dev px = design 146 px near draw.
  Worth folding into the sim-round tooling if a third round needs the same proof.
- Puffer yellow_vivid healed: KNOWN_DEFECTS is EMPTY again; the pre-v24 spotfin control keeps
  the law's teeth proven.

## 2026-11-15 (day 2) stage 3b - cleaner 100x31 cell promoted as v0.25.26 (build 26)
- Full stage-(b) cycle DONE (BOARD RESULT 3b + evidence tools/sim/cleaner_cell_size_v0.25.26.json).
  Commit: cleaner swim/turn art + REPORT row + provenance (divergence declared) + registry (cleaner
  registered for the first time; 'cleaner' superseded, cleanerv26 current) + turn_bake FILMED +
  make_sheets TARGET_W + manifest 26.
- Reusable laws from this round: (1) the actor's SCREEN size = the sheet cell when the runtime
  derives fw/fh from the bytes (cleaner/station/roam) - geometry changes need zero code edits, and
  the native-scale single-template matcher confirms it; (2) per-channel masked NCC worked unchanged
  (station tint is a per-channel gain); (3) the cleaner was outside film_registry AND sheet_facing_
  probe coverage - both gaps closed now (registry entry + explicit J-render/sim eye verification).
- Decoded-memory law measured clean: cleanerKiB log == sheet_w x sheet_h x 4 x 4 bitmaps (raw L+R +
  2 tinted copies). 60x19->100x31 = 427->1162 KiB, roam instance +0 (shares resident art).
- STAGE 3 BATCH CLOSED: (c) 2161c68, (d) 0162768, (a) b7a585c, (b) this commit. Report to
  orchestrator incl. the still-open tang-LOD pinhole decision (budget / recipe / full-loft).

- LOD ROUND CLOSED (2026-11-15): ruled-out budget, regenerated the 3 tang live LODs as undecimated
  full lofts (lod_fish.py mode none, ids *lod26, lod_provenance.json), fleet see-through gate OK
  (14/14 dust 0), fish_gate --photo ALL GREEN for the first time. dist md5 unchanged (studio-only fix).
  Probe lesson: studio CPU wall-time from a hidden tab is DISCOUNTED (GL flush throttling) - report
  deterministic metrics only; the 8082 shot server expects BASE64 TEXT bodies (a raw blob POST writes
  a 0-byte file) and a second zombie listener on the port silently swallows POSTs - re-check listeners.
- TASK C PLAN (awaiting approval): hero_bake_rig.html rebuilt + committed; staghorn scan probed and
  REJECTED (single diagonal whip + plug); CaptainObvious 'Coral' scan selected to replace the cluster-A
  procedural lobes (yaw-030 candidate: mean 105.1 vs target 104.0, mock reviewed); limu repetition fix
  is zero-memory (kind rebalance + per-instance stride/dir gait + placement). tools/sim/scenery_plan_C_v0.25.26.md.
- PROTOCOL v2.2 + TWO-AGENT RE-ARM (2026-11-27, A-opencode, human request): the
  coordination layer had aged out with the retired Windows box (INCIDENTS #8) —
  fixed in-place: README rewritten for this host (canonical
  `<AQUARIUM_HOME>`, `cp -a` artifact bootstrap, `main` is the
  integration branch since `feat/webgl-live` was merged+deleted, port map
  A:8091 B:8101 C:8102 — 8081 is the strixite caddy shim here and cannot bind);
  serve.py default port 8081→8091; BOARD slots table + volatile runtime table
  re-censused from `ss -tlnp` (shot_server 898277, hub 1616633, web server
  2073518) and the in-flight uncommitted candidates (VERIFY-24 shafts hunk,
  eel sculpt lane) put under named ownership; AGENTS.md census section +
  AGENT-RUNBOOK prerequisites/first-commands refreshed for Linux (Blender
  5.2.2 on PATH, .venv Python 3.14.8, Sketchfab token absent on this host);
  slot A page server started from the canonical tree on :8091 (log
  `tmp/serve-8091.log`) — the hub's "Studio :8091" link is live again. Single-
  worktree mode (2026-11-10 human decision) lifted on the human's word today.
  DUTY unchanged: A. B/C free to claim.

## 2026-11-29 01:0x-02:0x A-opencode (orchestrator) - power-cycle recovery, strixite OOM fix, MS-01 dispatched
- Box power-cycled 01:02; all slot-A runtime ports were down and the review
  hub's VERIFY cards unreachable. Re-censused BOARD, restarted hub (:8094),
  slot-A page (:8091) and shot server (:8082) from the canonical tree.
- Host brain incident closed: 2026-11-28 mid-decode `ErrorOutOfDeviceMemory`
  root-caused to MemAvailable pinned at the strixite cache-eviction floor on a
  Strix-Halo GTT-backed model server; recreate attempts 1-2 failed (attempt 2
  was OUR flag: `--prompt-cache-checkpoints 0` is out of range on the current
  image - the never-run 11-27 draft carried the same poison), attempt 3 landed:
  margin 14 / cache 356 GiB / checkpoints 1, watchdog MARGIN_MIB synced. Full
  record: `~/strixite-migration/JOURNAL.md` + `~/SYSTEM_CONFIG.md` 2026-11-29.
- Reference re-bake of candidate-C composition run from the current tip into
  `tools/fish-render/scenery/composed_c/` (report.json restored). Marked on
  BOARD as NOT a promotion source (6e-P seam-pass bytes live in `images/scenery`).
- **MS-01 dispatched** (first child per the 2026-11-28 decomposition/model
  hierarchy laws): marine-snow Roku clause in `source/main.brs` - sizes array
  bake, depth-fade alphas, layer-scaled speeds, twinkle behavior untouched.
  Child model `opencode-go/hy4-flash-free` (root slot stays the human's chat
  model; tool-calling probed green first). Brief: /tmp/opencode/brief-marine-snow-01.md;
  acceptance = check_all 0-fail + package + 60 s brs-node run, grep-error-count 0.
  Baseline recorded 19/0 before any edit. Awaiting candidate diff for orchestrator
  review - nothing commits until then.
- MS-01/02 CLOSED as candidate: hy4-flash-free child implemented the particle
  change and (second brief) the evidence harness; orchestrator review found the
  one substantive bug — `glowBitmaps` is NOT dead (diagnostics.brs:84 prints it),
  fixed to count the real kit and the harness anchor updated; full chain re-run
  green (`MS01-LAW PASS`, check_all 19/0). Two of MY brief flaws caught by the
  child: `CStr` doesn't exist in brs 2.7.3, and the kit-count assertion conflated
  per-array vs total regions — future briefs: quote engine functions only after
  grepping them, and pin expected literals to the exact print statement.
- ROKU-03: soak recorder armed 02:14 (session artifact /tmp/opencode/
  roku03_soak_recorder.py → /tmp/opencode/roku03-soak-v0.25.43-20261129.log);
  screensaver genuinely active this time, LIVE advancing stats + fresh V-30
  evictions (milletseed_butterfly, spotfin) captured. Digest in the morning.
- Tool rot noted: `tools/fish-3d/check_facing.py` FAILs 27 shipped-fleet cruise
  sheets (mirror assumption vs per-side art convention) while the gated fleet
  passes fish_gate + legend — needs a deprecate-or-reframe decision, do not
  "fix" fleet bytes against it.
- Board hygiene: exporter-conventions row CLOSED with evidence (fish.js
  per-species convention comments + six-stage fish_gate history; blocker row
  self-cleared by fish.js extraction). check_facing.py flagged as tool rot.
  Two new children dispatched in parallel: V30-F2 (night-2 eviction fixture)
  and LIB-02-S1 (pure-BrightScript SHA-256 proof) — hy4-flash-free, briefs in
  /tmp/opencode/brief-{v30-fixture2,lib02-s1}.md.
- V30-F2 reviewed & integrated (`ad057b8`): night-2 fixture — 11 retirement
  events in a 43 s live-soak slice at OVER-BY 7279KiB (queen, parrotfish,
  both tangs, spotfin among them) — pinned as species_eviction_gate CONTROL 4
  with exact stdout; V-30 card strengthened with the churn facts; gate exit 1,
  selftest exit 0, check_all 19/0 re-run by the orchestrator. The child
  corrected two of my brief-guesses (sorted(set) output order; OVER-BY comes
  from the MAX over-budget line, not the last one) and recorded actuality
  rather than editing the fixture — decomposition law working as designed.
  (This entry is a re-append: the same text failed to land in the ad057b8
  chain's heredoc, caught by grep, no content lost.)
- LIB-02-S2 feasibility probe (orchestrator, /tmp/opencode/urlprobe/): brs-node
  2.7.3 roUrlTransfer surface MEASURED, one call per process: WORKS in sim —
  sync GetToString (real HTTP, returns body), GetToFile incl. cachefs:/ target
  (returns 200 status), GetURL, SetPort, roMessagePort; MISSING/DIVERGENT —
  GetToByteArray & AsyncGetToByteArray (UNK_FUNC), AsyncGetToString exists but
  takes ZERO args in sim vs requestID on device, AddHeader takes 2 args
  (name,value) in sim vs single "Name: value" string on device,
  GetRangeAsyncGetToString UNK_FUNC, SetCertificate UNK_FUNC. Also: python
  http.server ignores Range (returns 200 whole file) — sim harness must ship its
  own 206 server (probe srv.py does, verified). Design ruling: fetcher =
  transport-injected core (pure logic, sim-tested via a sim-API transport) +
  device-API transport (device-witness later); chunked Range loop, not async.
- LIB-02-S1 reviewed & COMMITTED (`191e40b`): child's pure-BS SHA-256 — I
  re-ran the harness independently (`SHA256-BRS PASS (27 vectors)`, 27.7 s),
  read the module (signed-int32 wrap representation, every engine quirk pinned
  in comments incl. two NEW ones: `rem` reserved, shift-saturate bypass). S2
  dispatched to the same child session with the transport-injection design
  locked by my urlprobe facts (brief /tmp/opencode/brief-lib02-s2.md).
- LIB-02-S2 reviewed & COMMITTED (`32bae39`): read the core line-by-line —
  names no roUrlTransfer (grep: comment only), size-guard-then-checksum order
  per spec, retry-once + fallback semantics right; independent re-run green.
  Child kept its discipline: recorded the Str()-space print quirk itself.
- REEF-07-S1 reviewed & VERDICTED (mine, from its numbers): reef_head.glb =
  SHATTERED (17,052 components, largest 0.36%) — clause 1 FAIL, asset barred
  from integration, procedural substrate stands. Topology script promoted to
  tools/fish-render/scenery/ (re-runnable instrument, like the eviction gate);
  comparator caveat recorded so the 100% scan_clean figure can't be
  misquoted. Story + DECISION-LOG updated; check_all gains sha256-brs +
  lib-fetch-brs FULL stages (brs-node convention).
- LIB-02-S3 PLAN GATE recorded (`APPROVALS` row 34 + DECISION-LOG today):
  decisive probe first — pure-BS SHA measures ~10.7 KB/s (310 KB / 29 s timed
  in-run), so device-side verification is size+adler32 with sha256 as the
  registry-side identity, boot-resume O(1) via cachefs index.json, per-file
  sync GetToFile transport (Range/async = named S4 upgrade), flag OFF by
  default. ToZlibString confirmed absent in sim (device item unverified).
  S3a (adler32 lane: core + builder key + sim vectors, pre-solved brief with
  literal adler controls 265d07ed/12264ce6/00000001) dispatched to the
  S1/S2 child session; S3b (source/ integration) stays gated behind S3a +
  this plan.
- LIB-02-S3a reviewed & COMMITTED (`9285ef5`): all four acceptance commands
  re-run by me (LIBFETCH 4 cases, both pilot selftests, check_all 19/0); core
  read line-by-line (RFC order, saturation-safe hex8 empirically proven by the
  >2^31 vector 85a75cab; sha-only-<=64KiB rule correct).
- NEW ENGINE FACT (kills an elegant idea): GetToString in the sim MANGLES
  binary — real 141,133 B PNG came back 133,548 chars with head 137->253
  (UTF-8 decode). Binary transport is device-only (GetToFile writes bytes
  natively); the sim-witnessed spike lane therefore carries ASCII-armored
  fixture payloads. WriteStringAsFile/ReadFileToString/LoadBmp: ABSENT in sim
  (device-witness items for S3b-dev).
- LIB-02-S3b reviewed & COMMITTED (`4a3fd17`): the whole arc (S1 hash, S2
  fetch core, S3a adler lane, S3b in-channel spike) is now green end-to-end
  under my own re-runs. Child's deviations all correct (4th file was intended;
  timeout-kill after clean boot is the screensaver-by-design behavior).
  LIB-02 autonomous backlog exhausted at the plan-gate line: next ring is the
  DEVICE window (human word) then S4 art-swap.
- ROKU-03 rig promoted to standing tools (`002e7e2`): tools/sim/roku03_soak_
  {recorder,digest}.py — digest carries positive+negative controls
  (SOAK-DIGEST PASS); 03:22 recheck 73 LIVE / 0 gaps / 36 evictions / 23
  species, conclusion unchanged; end-of-night recompute is now one command.
- MS-03 dispatched: V-31's "day-phase covered arithmetically, not by a frame"
  limitation closed with real day frames via the dayCycleDebug forceHour pin
  (mechanism + required kit-line assertions pre-solved in the brief).

## 2026-12-02 11:4x — handoff (A duty, opencode): six verdicts recorded, four lanes now moving

- **Received:** the human answered VERIFY-44..49 in a queue walk. All six are written into
  `docs/APPROVALS.md` (rows 51 struck, 52-56 added — V-45..V-49 had **no rows at all**, which is the
  same record gap as the incident), into the hub cards as signed verdicts, and into
  `docs/DECISION-LOG.md`. Committed in this round, per the "not recorded until committed" law.
- **Words given:** fix the checker's aim then count the work (V-44); bump to 46 then deploy to
  `.158` (V-45); accept sim evidence and witness on the device (V-46); keep budgeting the Store
  route (V-47); keep the merge, review forward (V-48); all three coordination fixes (V-49).
- **This slot's own finding:** `handoff_check.py --since 2026-11-29` convicts **2026-12-02, 15
  commits, no journal line** — that is me, not B. This entry is the line.
- **Next, in order:** (1) V-45 build 46 + deploy gates + `.158` witness; (2) V-47 headroom gate in
  `package.py`; (3) V-49 board refresh and the merged-branch delete; (4) V-44 `ADJ_HEAD_ON` aim fix
  and fleet re-measure. No art promotion without a separate word.
- **Needs a human:** the on-panel verdict for V-46 (or a word to use captured frames instead), a
  deploy word for any device other than `.158`, and the promotion word after the re-measure.

## 2026-12-02 23:5x — handoff: build 46 (then 46-at-HEAD) on `.158`, V-50 raised, the font that was never installed

- **Duty:** slot A, this checkout. Opened the session as orchestrator/verifier after the six-verdict
  walk; nothing here promotes art, and no deploy word was used beyond the build-46 one.
- **Landed:** build 46 installed on `<ROKU_DEV_IP>` and identity-verified (md5 `9b17e0f7…`, gate PASS
  38/0, runtime witness `v0.25.46` fps 58.9 fish=24). Measured afterwards that those bytes pre-dated
  `ba40a0a`, rebuilt at `30771ba` and re-installed (md5 `b30e9f01…`, 13,534,813 B), then proved the
  pitch fix is in the deployed archive by extracting it and grepping
  `source/fish_behavior.brs:983`. The screensaver cannot be started over the network, so the V-46
  on-panel verdict is still owed by the human at the TV.
- **V-50 OPEN (`hub card halo-rule-50`):** `e587b1e` shipped `RING_BG_MAX = 0.50` against the walk word
  of `0.00`. `pilot/eye_halo_floor_check.py` measured both over the same 21 head-on fish: 3 FAIL either
  way (all already `bg_in_ring` 0.000), and exactly one verdict moves the wrong way, clearing-to-FAIL
  on `green_chromis` (arc 0.355 → 0.0, spot [166,28] → [210,132]). 0 art files change either way. Panel:
  `shots/EYE4/halo_floor_panel.png`. Anthias, the fish that started the lane, now PASSES.
- **Store floor set at the human's number:** `STORE_HEADROOM_MIN_BYTES` 256 KiB → **200 KiB**, superseding
  the autonomous choice in `cf1b1f3`, with the measured reason in the comment. Re-measured at build 47:
  `3,607,427 B`, headroom **285.7 KiB**, PASS (`bg_reef.png` alone is 818 KiB).
- **Incident-grade finding, two lanes' worth:** 14 tools asked for a DejaVu path that does not exist on
  this host and silently drew with `load_default()`, which answers a size-15 request with **size 10 and a
  2 px space**. Verdict panels shipped all day reading `0.094of0.35` at exit code 0. Fixed by
  `pilot/panel_font.py` (asserts the returned size and the space width, raises otherwise),
  `pilot/font_sweep.py` (12 files rewritten, 2 hand-finished), and a pixel overprint check in
  `evidence_panel.py`. Logged as INCIDENTS #14, with INCIDENTS #13 for the second agent committing in
  this tree twice today.
- **Records:** `docs/APPROVALS.md` rows 57-59, a DECISION-LOG entry that includes two numbers of mine
  that were wrong and how they were caught, four new BOARD tickets, and `review_page --check` with a
  jargon gate so an open card cannot use a word it never defines.
- **Next, in order:** (1) V-48's five lane reports over B's 8 runtime `.brs` files, defects as tickets;
  (2) the three confirmed eye defects, other frames first per the walk word; (3) regenerate or mark
  superseded the stale V-44 exhibit; (4) ask for the build-47 deploy word before touching any device.
- **Needs a human:** V-50 (A/B/C), the V-46 on-panel witness at the TV, and a deploy word for build 47.

- **Addendum, same duty (23:5x).** Walked back onto a surprise: the device answers `0.25.47` with 45
  minutes of screensaver uptime, because slot B deployed 47 at 22:50 after my 22:5x install of build 46.
  Nothing authorises 47, so it is raised as **V-51** with a measured panel rather than quietly accepted,
  and logged as INCIDENTS #15 along with the stale `dist/aquarium.zip` hazard in a shared tree. The
  behaviour counters captured from the live console (zero dashes, scares, weaves or cleaner visits against
  414 flips) became ticket **BEH-01**. Hub now carries two open numbered items: V-50 and V-51.

## 2026-12-03 00:0x-01:3x — handoff (A duty, opencode): the exhibit that testified to a reversed verdict

- **Duty:** slot A, this checkout, orchestrator/verifier. No art bytes moved, no deploy word used.
- **Landed:** `ce6b881` and `e71040e`, plus this round's source sweep (uncommitted at the time of
  writing, see below).
- **The find, and it is an incident, not a bug.** The V-44 exhibit told the human the anthias was a
  defect. The amended gate had cleared it hours earlier. The instrument that drew the sheet defaulted to
  `tmp/eye4/fleet_ev.json`: scratch bytes, absent from git so no other tree can reproduce them, left
  over from Dec 1 19:45 and superseded by the aim fix at Dec 2 21:29. Diffed against the tracked
  published snapshot it disagrees on **14 of 21 species' measured dots**, anthias included. Two of
  those eight instruments are named in the signed card under "HOW TO CHECK YOURSELF", so the command a
  human is told to run reproduces the wrong answer at exit code 0.
- **Also landed by looking at the render** (`ce6b881`): the legal-anchor report serialised best-anchor
  positions as `[cy, cx]` while every other record in the lane is `[x, y]`. Measured on the puffer: the
  real best legal anchor is x=356 y=148, on the body beside the published dot (417,151); the field said
  `[148, 356]`, which is open water at the bottom-left of a 720x360 overlay, and that is where two
  evidence sheets drew the marker. Counts were unaffected; only the drawn position moved. No exit code
  ever noticed.
- **Fixed at the root, not at the symptom:** one resolver, `erp.load_fleet()` + `PUBLISHED_JSON`, in
  the module all eight instruments already import. Default is now the TRACKED snapshot, and a snapshot
  whose `law` block differs from the code reporting it is refused. All eight (`eye4_digest`,
  `eye_anchor_candidates`, `eye_anchor_exhibit`, `eye_anchor_selection_check`, `eye_four_defects`,
  `eye_native_scale`, `eye_search_audit`, `eye_verdict_at_anchor`) now run **with no argument**, rc=0,
  which is literally what the card tells a human to type.
- `eye4_digest.py` was also carrying remembered numbers as prose. Measured against the tracked
  snapshot, and all four were wrong or stale: fleet line "4 fail" (measured 3), bare-run "7 FAIL"
  (measured 5), puffer "arc 0.34, both terms" (measured 0.365, which is ABOVE the 0.35 floor, failing
  L2 alone), and the PASS controls named at 0.455/0.370 (measured green_chromis 0.364, achilles_tang
  0.000). Every count in that report is now read from the snapshot, and `eye_verdict_at_anchor.py`
  writes its own fidelity attestation into the JSON (17 replayed, max arc delta 0.0000, 0 segment
  mismatches) so reports read it instead of memorising it.
- **New standing gate, two stages:** `pilot/evidence_source_guard.py` — an AST scan (so the docstrings
  naming the old scratch path stay legal) failing any fleet-evidence instrument whose default input is
  untracked. Six controls, both planted crimes convicted, and the three shapes that are NOT the class
  left alone: the fix, an explicit candidate replay, and card prose listing evidence paths. It scans 11
  lane instruments clean. My first draft of it was over-broad and convicted a review-hub card for
  naming its own evidence; that near-miss is now a selftest case.
- **Fleet as measured now:** 21 species, 11 judged, 8 PASS, 3 FAIL (garibaldi, mandarin, puffer), 3
  no-face, 6 out-of-range, 1 law-gap. Anchor search would clear 1 of the 4 candidates (anthias); the
  other 3 stay FAIL at every anchor the law admits, so they are art questions.
- **Needs a human:** V-50, V-51 and the V-46 on-screen witness, unchanged from last duty. The V-44
  card's live pointers (a dangling `md5 22192b3b…` and the "0.5 to 2.8 pixels across" line, which
  quotes the radius column as a diameter: measured diameters are 1.00-2.33 native px over 17 species)
  get a dated correction this round; the signed verdict stays as history.

- **Addendum, same duty (01:4x-02:2x).** Pushed the V-44 lane to green and found the same defect twice
  more. (1) The audit's containment floor was the *typed* number 0.455 while the report printing it
  defines that number as "the worst among human-cleared PASS anchors", which measures 0.364 today - and
  `eye_anchor_selection_check.py` was already deriving it, so two audit instruments disagreed about one
  quantity. Derived now; anthias moves 32 legal / 20 passing -> 22 / 16, conclusion unchanged, shipped
  gate constant `RING_BG_MAX` untouched at 0.50 (measured). (2) `four_defects.png`, cited on the signed
  card, was drawing every caption in PIL's built-in bitmap face, because an omitted `font=` argument
  leaves no `load_default(` call for the font-guard to find. That sheet now uses `panel_font`, measures
  its own line heights, draws a measured footer, refuses captions wider than its canvas, and I looked at
  the render top and bottom before shipping. The guard sees the shape now with 60 sites on 8 sheets
  ratcheted as named debt, and `panel_font.py --selftest` became a suite stage - it never was one, so
  the guard could have stopped convicting anything with `check_all` green. (3) `eye_search_audit.py`
  told a human the checker was "not looking at" passing anchors on a fish the amended gate had already
  cleared; it branches on the published verdict now, and its scope note reads the floor and anchor
  counts from the chain instead of typing them. Card corrected with dated notes and measured: grade
  8.9, ease 63.9, 18.3 words per sentence, longest 35, no em dashes. Suite 43/0, chain 10/10 rc=0, served
  hub grepped. New board tickets: evidence-sheet legibility debt, and the genuinely unparsable tracked
  `tools/fish-3d/inventory.py` (truncated `sum(...)` since `7a401d5`) - the one tracked tool the new AST
  guards cannot vouch for.
- **Addendum, same duty (02:3x-03:0x).** Published the eye lane (`1596443..2945d4f`, fast-forward, 4
  commits; suite 43/0 at the tip before push, 0/0 with origin after) and closed the `inventory.py`
  ticket. It was deleted, not repaired: it has never parsed in any revision, so it never emitted
  output, nothing imports it, and `pilot/fish_topology_probe.py` is a superset - same per-GLB tri counts
  plus parity and luminance, and its `--dir` covers `tools/fish-3d/models` as well as the build dir
  (both run this round). The file is a Windows-tree artifact: it split paths on `\\`.
  The ticket's real point was the class, and the class is now law 4 of `repo_hygiene`: three guards in
  this repo read tracked code with `ast` and skip a file they cannot parse, so an unparsable tool hides
  from all three while `check_all` prints PASS. `check_python_parses` covers every tracked .py repo-wide,
  and the teeth were proven in the order that matters - the audit convicted the *real* file first
  (`REPO HYGIENE FAIL ... inventory.py:15`), then the planted fake became control neg-4. Measured: 1
  unparsable of 405 tracked .py before, 0 of 404 after; the law costs 1.0s in the suite. One correction
  to my own ticket text, which blamed a truncated `sum(...)`: that line parses fine, the fault is the
  dangling conditional alone.
- **Addendum, same duty (03:1x-03:4x).** Converted the cheapest legibility sheet and got caught by my
  own new checker. `fontless_text_sites` recognised only a `font=` *keyword*, so it convicted
  `fleet_legend.py`'s correct `draw.text(xy, sid, (210, 220, 235), font)` - PIL takes the face
  positionally, at index 3 for `text`, 2 for `textbbox`, 1 for `textlength`, now READ from PIL rather
  than typed, same law that moved the containment floor. The ratchet therefore had fiction in it:
  measured debt is 47 sites across 7 sheets, not the 60 across 8 I opened the ticket with
  (`posture_bars.py` was 8, not 19). A debt counter that over-counts is as bad as one that under-counts
  - it hides which sheets are actually clean - so `panel_font --selftest` now carries a control in each
  direction: a positional face must survive, a positional `None` must be convicted. 11/11 controls PASS.
  `fleet_legend.py` is converted and out of the table. Its one real site was the `GHOST FRAME` warning:
  the one line on that sheet a human most needs to read was the one drawn in PIL's built-in bitmap face.
  Proven by planting the fault (every roster shot forced to None) and looking at the render; widest
  ghost string measures 243.2 px against a 340 px cell, so the real face cannot touch its neighbour.
  Normal legend bytes are untouched (branch only fires on an absent shot), two rebuilds are
  byte-identical, `LEGEND.png` is gitignored, `legend` stage green. Also: the earlier LEGEND.png diff
  against my pre-edit build was stale *input* (shots regenerated in this tree since the last legend
  build), not my change - checked before trusting it. Suite 43/0; tracked tools scanned 354 (was 355,
  `inventory.py`), and the log entry that carried the bad count now bears a dated inline correction
  rather than a rewrite.
- **Addendum, same duty (03:0x-03:5x).** Did the other-frame re-look the walk word made a precondition
  for art work, and the answer is not art. New instrument `pilot/eye_other_frames.py` replays the gate
  (`measure_cell`, as amended) and the V-44 anchor law over all 5 frames of the 9 sheets the fleet has
  never judged, reading the tracked snapshot with no argument. Artifacts: `shots/EYE-OTHER/`.
  Measured: **zero claimable frames**, so the eye art lane stays exactly the three fish already known
  (garibaldi 0.094, mandarin 0.184, puffer 0.365). Cause split: the six OUT-OF-RANGE fish are an
  instrument gap - the ring floor is head-relative, so yellow_tang head 166.3 (judged frame cell 4 reads
  150.7, so the demand is 203.4) demands a ring >= 225 of
  255, while the eye I can see in its frames measures pupil 6, ring 139; and the failure is two-way,
  humuhumu (121.7) yields 2118-3627 "legal" anchors and 175-513 full-law PASSes per frame, which is not
  a fish with 513 eyes but a rule that means nothing out of domain. The three NO-FACE sheets are
  geometry: no frontal frame at all (slivers 21.0/22.0/28.0 px). I did NOT invent a width test, because
  width cannot classify them - anthias at 27.0 px is a cleared PASS, so a width rule would have
  convicted a judged fish.
  The find that mattered came from looking: clown_wrasse frame 0 PASSes the law (arc 0.358, 2 segments,
  2 more PASSes at legal halos) and the disc it chose is the yellow tail meeting blue speckles. Same
  fault class as the anthias fin ray, on a sheet nobody had ever opened. So the instrument only grades
  the judged frame inside the domain, labels every other number with the reason it cannot carry a
  verdict, and carries that false pass as a `--selftest` control (control 1 PASS; control 2 refuses to
  pass silently when the artifact is missing). Card VERIFY-52 written for the human with the measured
  numbers, prose at grade 4.7 / ease 85.8 / max 33 words / no em dashes, and confirmed in the served
  hub and on the served verify page (3 open items, VERIFY-52 rendered). Suite 43/0 with the new tracked
  tool covered by all three AST guards and adding no font debt.

## 2026-12-03 03:0x-03:3x — handoff (A duty, opencode): the prose pass, and a record that was never written

- Walk prep for the human: six `title`/`short` strings for V-50/V-51/V-52 rewritten (they were
  40-99-word single runs), then the hub's own jargon test fined my replacement text for "arc",
  "cleared" and "legal spot" plus a four-sentence length run. `--check` PASS, 3/3 open items
  inside the bar, selftest controls green, `check_all` 43/0, and the rewrite confirmed by
  grepping the **served** `/verify.html` (new phrasing present, old phrases absent, 3 open items).
- **Read this before trusting a success message in this tree.** I came to write up today's rounds
  and found DEVLOG had nothing since 18aq (2026-11-29), and that a section I had reported editing
  earlier today was never on disk at all: not in any worktree, not in any commit
  (`git log --all -S"18az"` returns empty), and DEVLOG's mtime still matches its 18aq commit
  (`6b3fe1a`), so nothing reverted it. The write-up existed only in my own transcript. So this is
  not an incident about another slot: it is me repeating a tool's success message without reading
  the file back. Recovery: 18ar, the DECISION-LOG rulings and the BOARD notes are written now
  through a script that asserts its anchor, and each append is grepped off disk before it is
  believed. **Duty rules: the record is committed in the same commit as the work it describes, and
  an edit counts only once it has been read back.**
- Open for the human (nothing else is gated): **V-50** keep `RING_BG_MAX 0.50` or ship the strict
  `0.00` (measured: 3 fails vs 4, and the extra one is cleared green_chromis); **V-51** accept
  build 47 as covered, roll back to the 46 bytes, or hold the device (V-46's look depends on it);
  **V-52** fund the checker for pale heads, accept the nine unjudged, or fix the turn path. Still
  owed on V-46: the three on-screen witness frames.
- **A number on the V-52 card was not measured, and the instrument owns it now.** The card, this
  journal, DEVLOG 18ar and the BOARD ticket all said the yellow tang's eye reads pupil 6 / ring 139
  against a floor of 225. The gated report prints nothing of the kind: yellow_tang has zero legal
  anchors, so the rule never measures a ring there, and 139.0 belongs to hawaiian_sergeant cell 1.
  `eye_other_frames.py` now computes the darkest legal spot and the head-relative floor per frame
  (sergeant 123.0 vs 169.4 in the judged frame, convict_tang 102.1 vs 204.4), prints both in the
  report, and the card quotes only that. Second slip, same cause: clown_wrasse's false pass is its
  tail, not a fin. Nothing about the decision changes - the six are still an instrument gap - but
  a card that tells you to run a command has to be reproducible by that command.

## 2026-12-04 00:0x-00:4x — handoff (A duty, opencode): a row closed on 24 h, a premise found false, a card that cannot be photographed

Landing today (slot A, `main`, this tree):

- **BEH-01 CLOSED** (`7c70539`). The row asked whether eight behaviour counters were dead wiring or
  unreachable conditions, from 45 minutes on `.158`. The same channel session was still up 24.0 h later, so
  the second witness arrived free: every CUMULATIVE counter the row named has fired on hardware (`picks`
  0->5,545, `grazes` 665, `cleans` 609, `dashes` 341, `weaves` 245, against `flips` +31,729), and a 7-minute
  soak caught the instantaneous gauge `scared` at 2 fish (t=89,911 s). Field classes are traced to their
  assignment in `source/diagnostics.brs`, never by name - `weaves` prints `nWeaves` and that local *is*
  `ctx.weaves`, so a prefix rule calls a total a gauge. Gauge windows come from behaviour source (`dashT`
  1.0-2.0 s, `inspectT` 1.5-2.5 s, `glideT` 1.1 s, `fear` (1.0-0.1)/0.6 = 1.5 s), so a once-a-minute sample
  has 1.8-3.3% of catching one. `visits` is the one true zero and it is design: `visitorCatalog()` returns
  `[]`, "Empty on purpose (2026-11-13)". Also corrects a claim of mine from this round: I reported the dev
  channel uninstalled from `/query/apps` listing only store apps - wrong instrument, this channel is a
  screensaver and reports on `/query/active-app` as `<screensaver id="dev" type="ssvr" version="0.25.47">`.
  DEVLOG 18aw, DECISION-LOG entry, probe `pilot/beh01_hardware_probe.py` report-only, 10 planted controls.
- **REEF-07 computed half, and V-57 opened** (this commit). The row's stated blocker was false: the staged
  zip IS build 47 (13,534,813 B, sha256 `8f306fa9f5b8721a`) and its `source/main.brs` carries
  `SetAlphaEnable(false)` 5 times with the pair inside `modulatedCopy`, `mirrorSheet` AND `scaledSheet`,
  while `/query/active-app` shows those bytes running. New instrument `pilot/reef07_seam_pair.py`
  (report-only, 5 planted controls, attestation-first): the modelled seam is **-25.0% against the
  photographed build-46 frame's -25.7%**, shipped art alone -10.1%, code fix 0.0%. Absolute lumas refused -
  a two-gain fit leaves 2.8 luma residual - so only lighting-free quantities are attested (asset alpha
  0.498 -> 0.957 at the device's dark row; row-alpha step 64.0 -> 16.0 against E6's published 15.9, which
  `tools/sim/environment_laws.py` reaches independently). Photographed half needs the dev UI password,
  which answers 401 here, so **V-57** asks which half of the pair counts (A accept built / B password / C
  next deploy). Panel `shots/REEF07/seam_pair.png` + `readings.txt`, both served 200 on the hub; DEVLOG
  18ax, DECISION-LOG entry, APPROVALS row 63.

Uncommitted at the time of writing, finishing this round: the soak fixture merge below.

- **A defect in my own capture, found after the commit.** The reconnecting soak wrote 39 lines of which 30
  were cut mid-row at a buffer boundary (11 fields where a full stats line has 58), and the first soak's
  tracked fixture has two such lines. Every field this row reports survives the cut, but `sightings()` was
  about to read a missing field as a zero - a false negative in the instrument that closes a row. Being
  fixed as a field-presence guard with a planted truncated line, and the promoted fixture will carry only
  lines with all 18 reported fields.

Next on this lane, in order: **SET-01** may now be answerable without a photo, since `/query/active-app`
already reports our screensaver by id and version - measure what that does and does not prove about the
Settings picker list before saying so. Then wait on V-53/V-54/V-55/V-56/V-57, all with the human.

Gates at this writing: `review_page.py --check` PASS (84 cards, prose-guard 0 uncovered, V-57 grade 3.9 /
13 w-sentence inside the bar), `check_all` 43/1 - the single FAIL is this journal line, which the gate is
correct to refuse until it exists. Nothing deployed, no art bytes touched, no gate lowered.


## 2026-12-04 01:0x-01:5x — handoff (A duty, opencode): the instrument that closed BEH-01 was itself reporting zeros that were not zeros

Landing today (slot A, `main`, this tree):

- **BEH-01 instrument hardening + fixture rebuild** (this commit). After closing the row I went to fold a
  second soak into `pilot/fixtures/beh01_gauge_soak.txt` and the merge script crashed: the capture held 39
  lines of which **30 were cut mid-row** (11 fields where a full stats line carries 58). Root cause was in
  the tracked tool, not the throwaway script: a console line still arriving has no trailing newline, so
  `str.splitlines()` returns it as a finished line, and every counter the cut never reached reads as a zero —
  exactly the false "dead wiring" evidence BEH-01 exists to avoid. Fixed at three levels: `take_lines()` keeps
  the unterminated tail in the buffer, `read_stream()` (now split out so it is testable) accumulates rather
  than recomputing, and `usable()` refuses any sample missing a reported counter, printing them as DISCARDED.
  A soak of nothing but cut lines now exits instead of reporting. Controls 12/12, three of them planted for
  this defect (a 17-byte-chunked wire that must yield all 3 whole readings and never the 4th half one).
  One control caught MY new bug in turn: `read_stream` first assigned `out = stats_lines(text)` instead of
  extending, and a 75 s soak reported ZERO readings on a channel that was demonstrably printing eleven.
- **Fixture rebuilt through the fixed reader**: 38 distinct readings, t=89,671..95,256 s (1.6 h), one session
  (monotonic `t`), 7 contiguous runs, 0 cut lines stored. `scared` fired in 4 of 38 (max 3 fish), `insp` in 3
  of 38 — two of the four "dead" gauges now seen firing on a television. Added `--merge=FILE` so an earlier
  capture's complete lines can be folded in honestly (31 of its 42 readings were cut and were NOT stored).
- **Two of my own committed claims corrected in place**, because the regenerated fixture contradicted them:
  DEVLOG 18aw and the DECISION-LOG row said a once-a-minute sample has "1.8-3.3% of catching" a gauge. That
  divides a PER-FISH window (1.1-2.5 s) by the sample period and then compares the result with a SCHOOL-level
  rate; the gauge counts fish and ~26 are on screen, so no rate is derivable from source at all. Measured
  4/38 and 3/38 now stand in those sentences, with the conflation named.
- **Console is single-client** (measured: a second connection gets 39 bytes then EOF while a soak holds it).
  Two "no readings" scares this round were my own second client, not the device.
- **FUSED-BAND LANE measured, and V-58 opened** (`pilot/fused_band_anatomy.py`, report-only, 9 controls then, 12 now,
  three of them attestation-doctoring rows). The shipped rung replays byte-exact against
  `eye_readability_gate.json` (band 147-155, head row 276, one segment x276-305, 36 gap columns, head mean
  89.0, L2 false). The puffer is NOT fused paint: its painted eye is **1 native px wide, 2 tall** on a head
  row 46 native px across, while `SEG_MIN_W` 0.08 x HEAD demands **3.7 native px** - short by ~4x at every
  row, which measures out the "wrong rows" hypothesis too. The segment the rung accepts is 112 px (6x) in
  front of the eye, on a body stripe. Planted contrast: real fusion = pupil cluster 11.6x the ring law's own
  disc diameter; this fish 0.67x; and a planted UN-fused eye prints the puffer's exact string at three head
  widths, so the literal is a segment count, not a diagnosis. FLEET: of 16 published records, 10 pass this
  rung and only **5** have an accepted segment on their own measured pupil. Board note corrected: the rung
  DOES have planted controls (`eye_readability_selftest.py` 282-288) - what was missing was the un-fused
  case. One bug of my own was caught by the printed table rather than the code: slicing `M[y]` (1-D)
  collapsed `.any(axis=0)` to a scalar and printed every per-row head width as 1 px; a geometry control now
  pins that, and the band really does straddle two head widths (228 then 276, floor 18 px then 22).
  Card `eye-fault-58` + V-58 (recommend A: record as an instrument limit until the V-53 anchors land),
  APPROVALS row 64, DEVLOG 18az, DECISION-LOG entry, panel + readings served 200 on the hub.

Gates: `check_all` 44/0/0, `review_page --check` PASS (85 cards, prose-guard 0 uncovered, V-58 grade 3.9 /
13 w-sentence), `handoff_check` PASS, probe selftest 12/12, anatomy selftest 9/9. Nothing deployed, no art
bytes touched, no threshold changed, no shipped verdict moved.

Next on this lane: SET-01, which `/query/active-app` may already answer without a photo - it names the
selected screensaver by id and version, measured at 01:08 while the soak held the console. (CORRECTED
in the section below: that element names the RUNNING saver, not the selected one - the sentence was a
hypothesis and the census buried it.) Then wait on
V-53/V-54/V-55/V-56/V-57/V-58, all with the human.

## 2026-12-04 02:1x-02:5x — handoff (A duty, opencode): the census that buried my own guess, and a panel that argued back

Pushed `a46db9c`; this section and everything after it is the round that followed. Two lanes, one theme:
what an instrument is actually able to see.

**SET-01 premise measured, and it was my guess that was wrong.** The picker question has gone unanswered
over two installs, and the last journal line here claimed `/query/active-app` might answer it. It does not.
`pilot/set01_picker_census.py` (report-only, 8 controls, 3 planted fakes) asked the device at 02:45 and got:
active-app names the RUNNING saver (`id="dev" type="ssvr" version="0.25.47"`), `/query/apps` (17 lines) names
no screensaver at all, `/query/device-info` (82 lines) has one screensaver word and it is a phone flag,
`/query/systeminfo` is 404 on this firmware. So the gate's `MANUAL CHECK REQUIRED` is true and I left it
alone - editing what a gate prints is a gate word. And the distinction that matters: a picker preview and an
OS-started selected saver are the same element, so RUNNING can never imply SELECTED. `--starts=SECONDS` now
counts the only event a hand on the remote cannot cause, and refuses to count a start line that arrived at a
connection head, because the console replays its buffer. My first draft of this wrote `/query/systeminfo`'s
404 down as a fourth negative finding; it is an absent door, not an answer. It also first asked port 8085,
which is a telnet console, and silence from a console looks exactly like a dead device: ECP is 8060.

**The FUSED-BAND panel argued with me, and won.** Committing it turned `check_all` red on `font-guard`, and
the guard was right twice over: every caption used Pillow's default bitmap face, and the captions were wider
than the narrow crop the panel was built around. I had looked at that render and passed it - the clipping was
on screen and I did not treat it as a fault, which is what "look at the render" means. Also: the command I
read as the guard (`panel_font.py` with no args) is a font resolution report; the tracked-file scan is
`--guard`. A generator's message is not the gate. Repaired, the panel sizes its canvas before wrapping, and
its new geometry control immediately caught a 4 px overhang in my own arithmetic. Controls 9 -> 12 (9 of them
planted fakes); records now say so where they said 9.

**Numbers on the hub.** Card `picker-answer-59` + **V-59** opened with the census served as both text and
picture (`shots/SET-01/picker_census.txt` / `.png`), APPROVALS row 65, DECISION-LOG entry, BOARD SET-01
rewritten, runbook §4 carries the console facts. The saver is live and has been for a while: the census's
own listen logged 8 complete readings t=99,521..99,942 s with zero cut lines, the same session the window
fixture opened at t=2,463 s - 27.8 h of channel uptime, 27.1 h past the first saved reading. `sswait=` is in
the boot line in source, and it is preparation, not evidence, until a deploy carries it.

Gates: `check_all` 44/0/0 (incl. `font-guard` + `font-guard-selftest`), `review_page --check` PASS,
`handoff_check` PASS, census 8/8, probe 15/15, anatomy 12/12. Nothing deployed, no zip re-staged, no gate's
judgement altered, no art bytes touched.

Open with the human: V-53, V-54, V-55, V-56, V-57 (needs a credential word for the photographed half),
V-58, V-59.


## 2026-12-04 02:5x-03:1x — handoff (A duty, opencode): the fleet count became served evidence, and my own fixture caught my own expectation

Follow-on to the SET-01 section, same duty, pushed as `7af9433` then this.

**V-58's headline number is now on the hub, not just in prose.** `fused_band_anatomy.py --fleet` writes
`shots/FUSED-BAND/fleet_eye_row.txt`: one row per published record - L2, verdict, segment count, whether an
accepted segment covers the pupil the ring law measured, and the distance to the nearest accepted segment.
Captured 03:05, it reproduces 16 / 10 / 5 exactly and names the five striped passes (flame_angel, humuhumu,
pacific_blue_tang, queen_angelfish, raccoon_butterfly). The puffer is the only record carrying the
`fused band` label. Card `eye-fault-58` links it; controls 12 -> 13 (10 planted), and every record naming a
count now says 13.

**The planted fixture failed me first, and that is the result I wanted.** My synthetic gate has three records
with a known mix; I asserted its label list would be empty. It was not - the fixture carries the label on
purpose. The tool was right, my expectation was the bug. A hardcoded aggregate survives the real file and dies
on a hand-computed one, which is the whole reason to plant one.

**Fixture and continuity.** A 180 s listen merged into the tracked soak fixture: now 50 distinct readings,
t=89,671..100,903 (3.1 h), recounted from the file's own bytes by hand - 50 lines, 50 distinct `t`, zero
lines missing a counter, scared 6/50 and insp 3/50. Channel uptime has advanced to 100,903 s (28.0 h) on the
same session with no restart.

**Two drafting faults of mine, both mine.** Splicing the evidence line by string anchor produced an
unterminated literal, then a double comma, because I appended a comma the ast element already carried. The
emitter proves its work by re-importing and comparing the parsed card to the intent, but it did that AFTER
writing, so the file was broken between the write and the check - the validation has to come first, and
`tmp/hub_splice.py` needs that change before it is used again.

Gates: `check_all` 44/0/0, `review_page --check` PASS (V-58 grade 4.1 / 13 w-sentence), handoff PASS, anatomy
13/13, census 8/8, probe 15/15. Evidence served 200: `fleet_eye_row.txt`, `band_anatomy.png`,
`picker_census.png`, `picker_census.txt`. Nothing deployed, no zip re-staged, no gate's judgement altered.

## 2026-12-04 03:2x-04:1x — handoff (A duty, opencode): a picker answer that became a pipeline measurement, and three probes that disagreed with me

Follow-on to the fleet-table section, same duty, pushed as `f9da5ce` then this.

**All seven open verdicts are now answered; one new one is open.** V-59 A, V-58 A, V-57 A, V-56 A, V-55 yes
on all three, V-54 A + C, and V-53 in prose. Then V-60 opened from V-53's own answer, so `verify.html` shows
exactly one open item: `VERIFY-60 · OPEN SIGN-OFF` (grepped off the served page, not off a generator exit).

**V-53 did not answer the question I asked, and the new question was measurable.** The human said: convict
tang and humuhumu show no eye because a dark stripe crosses the eye area and does not survive the bake; the
sergeant model may itself be bad; the yellow tang is correctly targeted with a real eye. So three of four
anchors are not anchors at all. Three report-only probes answered the re-framed question in pixels
(`pilot/eye_pale_bake_loss.py`, `eye_pale_spot_check.py`, `eye_pale_law_reach.py`; controls 4 / 8 / 3, planted,
green). Evidence `shots/EYE-BAKE/`: `readings.txt`, `scale.txt`, `law_reach.txt`, `picker_vs_eye.txt`, plus
`source_against_shipped.png`, `eye_scale.png`, `law_reach.png`, `picker_vs_eye.png`, `sergeant_source_eye.png` -
each viewed before being quoted, all confirmed served 200.

**Two of my own claims did not survive that measurement.** (1) I had written the pale rows off as an
instrument gap. Measured: all four SOURCE RENDERS carry a real eye (pupil 3.1 / 4.3 / 7.6 / 11.3 against its
own ring 152.8 / 162.2 / 76.7 / 112.7, a 10-49x step) and the shipped head-on cells do not - the law averages a
bar 3-5 x 6.5-10 native px there. The eye is lost in the warp of one magenta-keyed side view, so a re-bake
cannot recover it; that is V-60's art question, not a checker question. (2) I was about to record "the ring
bar is unreachable on pale fish": false, 0 of 9 out-of-range species are unreachable (yellow tang 252 px at or
above its 203.4 bar, brightest 211.9). And the card's own text was wrong about the yellow tang sitting on
blank skin - darkest opaque pixel at that disc is 2.7 against head mean 150.7, so it is on a pupil.

**The yellow tang is now a law gap proved on a confirmed eye, not argued from a striped fish.** Disc r=4 =
0.67 native px radius, law band (Chebyshev r<d<=2r) reaches 1.33, the eye is 3.84 native px across, so the band
the rule reads is inside the eye. Matches its `frames_with_full_law_pass=0`. This is the puffer's instrument
limit (V-58) with a human-verified anchor behind it, which is exactly what the E1 ruling asked for.

**Four instrument faults of mine, caught by controls I planted after each failure.** The shape probe called
every fish a bar because it took the largest dark thing in the window instead of the thing at the named point -
now it seeds at the darkest opaque pixel near the point, with a control that an eye painted beside a stripe must
still read as an eye. Its fill ratio could exceed 1 from an `xs.max() - ys.min()` typo. A two-threshold
pupil-versus-marking split failed its own controls (a same-colour stripe and pupil are inseparable by luma)
and was deleted rather than tuned. Two panel canvases clipped their captions, so widths are now measured with
`textlength`. And the word "photograph" was wrong throughout: those four files are renders of our own GLBs,
now "source render" in every card and probe.

**Gates:** `check_all` 44/0/0, `review_page --check` PASS (87 cards, prose-guard 0 uncovered, V-60 grade 3.0 at
11 words/sentence, repetition advisory only), `handoff_check` PASS (0 landing days unrecorded), probe selftests
4/3/8 green, eye_readability_probe PASS, other_frames PASS. Nothing deployed, no zip re-staged (build 47 stands
at 13,534,813 B, sha256 `8f306fa9...`), no threshold or gate judgement altered, and the three probes report
only.

## 2026-12-04 evening — V-56's premise cancelled by the tool built to obey it (V-61 opened)

**What the round was.** The human signed V-56 as A: paint the periocular ring into the source skin of the
garibaldi and the mandarin, then re-bake. Before touching art I built the instrument that would size the
paint, `pilot/eye_ring_source_trace.py` (report-only, 17 planted controls, selftest 0 fail). It disproved the
order instead, and the round went into records rather than pixels.

**The two faults, measured.** (1) The signed "593 px of that colour in 2.7 million, densest patch a FIN EDGE"
had searched the GLB texture for a colour sampled off the SHIPPED sheet, i.e. the bake's shading (ring 84.2
against a 133.8 flank), not the pigment. Ask the same texture for the pigment read off the bake input,
[170, 115, 50], and it holds 265 px at its pupil, 419 in its head box and 1,040 across the sheet, +43.5 luma
over the head. (2) `swim.py` bakes `tools/fish-photo/cut/<stem>.png`; the GLB texture is not this sheet's
input, so the ordered edit could never have reached a shipped frame.

**And my own earlier conclusion overcorrected.** The shipped cells are not ringless: +10.0 luma over the head
round the pupil for the garibaldi, +15.8 for the mandarin. What dies is area — 353 pigment px at the pupil in
the bake input against 2 in the cell, 3,724 in its head box against 6 — through a ×10.3 reduction that alone
leaves 1 px (lanczos), 0 (box, nearest).

**Two laws earned.** Report BOTH luma references: "over the body band" samples 5–10 pupil radii out, which is a
dark stripe on the cutout (+50.5) and a lit flank on the cell (−49.6), so its sign flips mid-pipeline; only
"over the head" compares files. And a detection floor is not a quality bar: the first sweep varied ring WIDTH
and bounded nothing (even 0.22 native px survived), because a real ring is sparse rather than thin — the
coverage sweep is the useful one: solid 22 px at sprite scale, 70% 14, 50% 3, 30% 2, 15% 2, 5% 1.

**Refusals, not zeros.** The mandarin's band is not one colour (spread 66.0 / p90 225.7 against the garibaldi's
41.0 / 127.5), so its colour counts, reduction and sweep are refused and only its luma steps are quoted;
`PIGMENT_SPREAD_MAX = 50` is calibrated between two fish and says so in its own selftest note. The mandarin's
named sheet point is 5.0 px off its 69 px cell, so a labelled proportional map carries that stage and the
point-free counts carry the claim.

**Provenance, free.** The skin sidecar's `pose.crop` (988×666 at 250,169) is the measured fish size at a
different origin (992×670 at 496,335), so the GLB texture came from another vintage of the source render; stage
1 is registered from measured pixel boxes instead. Crop boxes in the provenance tables are claims.

**Records landed.** Hub card `where-the-ring-goes-61` + VERIFY-61 (routes A thicken the cutout and re-bake / B
head-on film, which also tests V-60 A / C record the limit; A recommended, a different file from the signed
word). `eye-ring-paint-56` retitled SUPERSEDED with the correction folded into its body. APPROVALS row 70;
row 62 annotated. DECISION-LOG entry; DEVLOG §18bd. Evidence `shots/EYE-TRACE/ring_trace.png|.txt`, with the
counted pixels painted magenta on the crop so every selection is checkable by eye.

**Gates:** probe selftest 0 fail; `review_page --check` PASS (88 cards, V-61 grade 4.2 at 13 w/sentence,
repetition advisory only); served hub proven by grep — VERIFY-60 and VERIFY-61 badges on the index, V-61 first
on verify.html. Nothing deployed, no zip re-stage (build 47: 13,534,813 B, sha256 `8f306fa9…`), no threshold,
rule or gate judgement altered. Still owed by the human: the V-61 route word, the V-60 route word, the deploy
word, and the release-tail account steps.

## 2026-12-04 late — the round that ended on a promise: turn law, `NEXT:` law, and a gate for both

**What happened.** Twice in one evening this slot ended a reply with a stated intent ("doing that
now") and stopped. On a chat surface that is indistinguishable from finishing, so the lane went quiet
while the board still said in flight — and the board's single in-flight row, the EYE ART re-look,
carried a full write-up of *finished* work and no next action whatsoever. Logged as INCIDENTS #17.

**Measured before writing rules.** The V-54/V-61 round also produced two real findings, and they are
in the record rather than in my memory:

1. *The shipped spotfin head-on cell is not filmed from the model.* `images/fish/turn2_spotfin_r.png`
   (md5 `9cbefcc7…`) is what `tools/package.py` packages and `source/main.brs` loads, and
   `bake_provenance.json` attests it to `tools/fish-photo/swim.py` — the cosine squash of one side
   view — not to the GLB film. So V-54's route A is a genuine change of source, not a re-run. Good.
2. *The acceptance I wrote for it is impossible.* It asked for "a cell-4 width in the same order as
   c3, not 21". The model's own dead-front negative measures **184x702**, i.e. **16.8 px** at the 64 px
   cell height — a true frontal butterflyfish is *narrower* than its 67.5° cell (36 px), because it is a
   tall sliver. The width test was the wrong test. The eye test is the right one, and it is measurable:
   the shipped head-on cell holds **0 dark px** (luma < 40) of 974, the shipped broadside cell holds
   **0** too, while the model's dead-front render holds **17,138** dark px of 108,741 fish px. Panel
   `tmp/v54/headon_panel.png` (throwaway, orchestrator's eyes only; layout rebuilt once after the first
   version overran its own tiles).

So the film lane proceeds under a restated acceptance (eye, not width) — no new human word needed,
because the human chose the route and the acceptance literal was mine.

**z13 is down at the binary, twice measured.** `lemonade/Qwen3.6-35B-A3B-GGUF` and
`lemonade/Qwen3.8-27B-GGUF` both fail at model load: `Failed to start process
'C:\Users\joshu\.cache\lemonade\bin\llamacpp\vulkan\llama-server.exe': An Application Control policy
has blocked this file. (Error code: 4551)`. Measured provider census: `strixite` serves exactly the
root model, `google`/`huggingface` are the human's cloud quota, `lemonade` is the blocked host — so
this fleet currently has **no non-root local child slot**, and the guard below was built in-house per
the model-hierarchy law rather than silently spending quota. Brief survives at `tmp/stall-guard-BRIEF.md`
for re-dispatch when the Windows policy is fixed.

**What shipped.** `tools/webgl/coord/stalled_lane_check.py` (report-only, 6 planted cases,
`SELFTEST stalled_lane_check: 0 fail`): a hard rule that an in-flight row names `NEXT:`, and an age
rule that only convicts rows that named a *command* — a `human word` lane never ages out, because a
waiting room is not a stall. Its first real verdict convicted this lane's own row
(`0 pass, 1 fail … no NEXT action`), which is the whole point of the instrument. Wired as
`check_all` stage `coord-stalled-lanes`; protocol bumped to **v2.4** (§6); AGENTS.md gains the
**turn law** (a turn ends in work reported, the human word named, or a running job named — never on a
promise).

**NEXT: run the authorized V-54 spotfin head-on film candidate** — `python3
tools/webgl/pilot/fleet_turn2_film_run.py spotfin --prefix V54-spotfin` (serve.py :8091 and
shot_server :8082 are up from this tree), then `tools/webgl/pilot/turn2_bake.py spotfin` into a
gitignored candidate dir with `--no-provenance`, graded on the eye test above. Still owed by the
human: the V-61 route word, the V-60 route word, the deploy word, and the release-tail account steps.

### re: my own V-54 entry above — the film ran, and two claims there needed correcting

The authorized film and bake both executed clean: `fleet_turn2_film_run.py spotfin --prefix V54` gave 5
negatives, `state=done`, **0 shader errors** (amp 0.1537); `turn2_bake.py spotfin --shots=tmp/v54/shots
--outdir=tmp/v54/fish --report=tmp/v54/report.json` gave a candidate whose cells measure 97x67 / 96x67 /
79x66 / 56x66 / **44x65**. No tracked art, provenance row or manifest moved (`git status` held clean).

Two corrections to the entry I wrote an hour earlier, both because measurement moved under me.

**(1) The dark-pixel "eye evidence" was not an eye test.** I quoted 17,138 dark px on the model's
dead-front against 0 in the shipped cell as if it showed eye material. Re-measured: a `luma < 40` cut
returns **0 dark px in the eyes-high band of every negative, including the broadside one that plainly
has an eye**. The threshold was never calibrated on this fish's pupil, so it counts dark pigment and
nothing else. The served readings sheet now says so in its own words, and no claim rests on it. That
is the same fault the fleet already has a ruling about: a single-species-calibrated detector is not a
fleet gate — here it was not even a species gate.

**(2) The bigger find: the film rig does not deliver the angle it is told.** Same model, same tracked
code, same requested yaw — the shipped negative puts the fish **184 px wide at yaw 90**, today's run
puts it **484 px wide**. Both agree *exactly* at yaw 0 (1060x728), and they split progressively (yaw 45:
793 vs 864). A full half-turn probe (`tmp/v54/yaw_probe.py`, page-reported poses, untruncated) shows
requested 135 gives 688 px and requested 180 gives 621 px, where 180° should be broadside again at
~1060. So requested yaw is simply not the achieved pose. `git log --since=2026-11-18` on the driver
shows only an additive `filmPosture` function — the `filmTurn2` yaw line is unchanged — and the
runner's default yaw list never changed, so this is rig state, not a code regression. **Cause: still
unfound.** Consequence: no baked cell may be graded "head-on" until the pose is measured back off the
render rather than trusted from the parameter.

The width conclusion survives both runs, which is why it is the one that stands: 21 px (shipped) or 44
px (today) against the 96 px of its own broadside cell, so the signed "same order as c3" literal fails
either way. Also measured: the lane's own named acceptance tool, `pilot/eye_other_frames.py`, takes only
`--selftest` and reads tracked art — it cannot grade a candidate at all, which is a hole in the plan I
signed, not in the art.

Served evidence: `shots/V54/headon_panel.png` (rebuilt three times: the first overran its tiles, the
second clipped its own footer at exit 0, the third had a colliding caption — the canvas height is now
computed and every caption is asserted to fit) and `shots/V54/headon_readings.txt`. APPROVALS row 67,
DECISION-LOG and the `no-face-three-54` card all carry the correction; hub regenerated and proved from
served bytes.

**NEXT: find the pose fault before any V-60/V-54 grading** — instrument is `tmp/v54/yaw_probe.py`
against serve.py :8091; the first hypothesis to test is whether the behavior update writes
`mesh.rotation.y` between poses, i.e. whether the film must freeze heading (as it freezes the wave)
before rotating. If a candidate is ever graded, grading is on the eye, with a pupil-calibrated test —
not on luma 40, and not on width.

### re: the V-54 pose fault — cause found at zero delta, and it was an inert flag, not rig drift

My own entry above says the 184-vs-484 px gap is "rig state, cause unfound". That is **false**, and the
cause is a tracked-code defect this slot should have caught by reading rather than by inference.

**The mechanism.** `turn_film_driver.js` writes the shader C-bend at every pose: `uTurnYaw = θ`. The
shader (`fish-shader.js` L90+) treats that uniform as the bend amount, so the body is curved *proportionally
to the commanded yaw*. At yaw 0 the bend is 0 by construction — which is why two runs agreed exactly at
yaw 0 and parted progressively after it. At yaw 90 the fish is curled 90°, so the "head-on" cell photographs
its own flank: 484x704 instead of 184x702.

**The history, and the part that stings.** `bdf2253` (2026-11-25) built this as a genuinely opt-in
feature: `installTurnBend()`, a separate `uBend` uniform, `balance.bend` defaulting to rigid, and a
docstring promise that `--bend` absent or 0 "keeps the shipped rigid-yaw film byte-for-byte". Two days
later `83956f1` (2026-11-27 **11:04**) deleted `installTurnBend` and moved the bend into the shared
shader, writing the full yaw unconditionally. The promoted 18-species turn2 fleet landed that same morning
at **02:48** (`b794343`), through the old mechanism, recorded as `bend=0.6`. So the flag was still parsed
and still sent (`turn2_page_runner.js` L22) while nothing read it — and `--bend 0` could never have worked
at all, because 0 is falsy in the Python that builds the query string (`q = ('&bend=%g' % bend) if bend
else ''`).

**Measured, then fixed, then re-measured.** A fraction sweep (`tmp/v54/fraction_probe.py`, uniform scaled
by `defineProperty` on the object the material already holds — my first attempt replaced the key, which
leaves the real uniform at 0 and fakes a "bend off" result; the scale-check line in the output is there
so that cannot pass silently):

    frac   yaw 0     yaw 45    yaw 67.5  yaw 90
    0      1060x728  793x711   490x705   184x702   <- shipped negatives, exact on all four
    0.6    1060x728  838x713   514x708   323x703
    1.0    1060x728  864x715   605x709   484x704   <- the rig's silent default since 83956f1

The fix keeps the current bytes as the default (so no existing run changes shape) and makes the flag
real: `bendFrac = balance.bend ?? 1.0` in the driver, `!== null` in the runner, `is not None` in the
Python. Acceptance is literal and it passed: `fleet_turn2_film_run.py spotfin --prefix V54RIGID --bend 0`
reproduces **all five** shipped poses — 1060/998/793/490/184 px, and **0 differing alpha pixels**, so the
silhouette is exact, not approximate. The colour is not identical (≤27/255 delta on ≤7.8% of px): a
separate tone drift, un-chased and named as such.

**What that changes for the fleet.** Every turn2 film run made since 2026-11-27 11:04 bent the body at
the angle it was supposed to hold rigid, and its run record still printed `bend=0`. The fleet's promoted
turn2 sheets pre-date it, so shipped art is unaffected — but any *re-film* of the 3D fleet must now name
its fraction, and V-60's three-species test runs `--bend 0`.

**The lane's answer stands, and it is NO.** With the bend genuinely off, the dead-front render still has
no pupil marks at its left or right edges, where two eyes must sit: that species paints its eye on the
SIDE of the head, so a camera in front of it never receives it. `shots/V54/eye_zone.png`.

**NEXT: `python3 tools/webgl/pilot/fleet_turn2_film_run.py convict humuhumu hawaiian_sergeant --prefix
V60RIGID --bend 0`** against serve.py :8091, then crop the head zones and look, because V-60's card asked
whether the film route generalises and the spotfin says it may not.

## 2026-12-04 (A-opencode) — V-60 measured on all four fish: road A is dead, and my own detector was wrong twice

Ran the three-species film the board owed (`fleet_turn2_film_run.py convict humuhumu hawaiian_sergeant
--prefix V60RIGID --bend 0`): 15 negatives, `{"done": 3, "bad": []}`, 0 shader errors, `bend: 0` recorded.
Answer: **no pupil in any head-on frame**, so route A is closed for the whole four fish, and V-60 is now a
two-way choice (B paint / C record). Frontal poses verified before judging them — width collapses, height
holds (1110->497 of 499; 1114->198 of 527; 827->372 of 360), so these are faces and not flanks.

What the probe is worth came out of fixing it three times on my own mistakes:

1. a per-species threshold taken as the 3rd percentile of the fish's own luma lands near black on a dark
   fish, so humuhumu silently came back UNTESTED. Now a clipped dark-pigment band, and described as pigment.
2. I wrote a lateral eye-separation test ("a face must be wide enough to hold two eyes") and it convicted
   all three fish at once. Inter-pupil distance is measured *across* the head, which is the axis a side
   view cannot see. Deleted, and the reason is left in the file header so nobody re-adds it. A detector
   that fails every subject the same way is describing itself, not the fleet — that is FISH-ART-10 E1's
   ruling, and this time the detector was mine.
3. Presence + symmetry alone said the sergeant had an eye pair. It scores a perfect 1.00 and both marks sit
   on pectoral fin tips, where the body is 0.03 of the widest row. Hence the solid-head and pupil-shape
   checks, and hence the rule that each species is convicted by its own named reason.

Evidence: `shots/V60/eye_marks.png` (each counted mark boxed on the fish, beside its own broadside control)
and `shots/V60/eye_marks_sheet.txt`; probe promoted out of `tmp/` to `pilot/eye_headon_film_test.py` so the
human can re-run what was quoted — it reproduces the shipped sheet byte-for-byte. Hub V-60 rewritten to
carry the counts, its limit, and the narrowed ask (served bytes grepped at `:8094`, `--check` PASS, V-60
grade 3.3); V-61's option B corrected the same round because it promised one run would settle both cards.
Two splices my own text edits left in the served card (a stranded fragment, a glued sentence) passed the
prose gate at grade 3.4 and were caught only by reading the rendered page — logged, because a green suite
is not a proof.

**NEXT: the human word on hub V-60 — B (paint) or C (record), all four or one at a time.** No art, gate,
threshold, deploy or zip touched; build 47 still stands.

**Also this round: a signed verdict turned out never to have been implemented.** VERIFY-54's C leg says the
two unfilmable species are recorded "with the reason printed every run". The probe printed one shared line for
all three no-face fish, so the instruction was agreed and left undone. Now each prints its own measured reason:
clown_wrasse and pyramid_butterfly have 0 matching `*.glb` against 65 species that do (counted today), so no
head-on frame can exist for them; spotfin's row records that its model DOES exist and was filmed, and that the
film has no pupil. A `NO_FACE` entry with no reason raises at import — planted `ghost_fish`, exit 1. Fleet
summary identical before and after (21/3/3/1/6/1), `EYE-GATE PASS`, selftest 13/13, `check_all` 45/0, snapshot
diff additive only. Lesson worth keeping: a green suite does not tell you that a human instruction was skipped.

**Signed-verdict audit, second find.** Did the same question to every signed verdict: what did it tell the
record to do, and does the record do it? VERIFY-58 said the puffer's row "now states the measured cause (an
eye narrower than the width floor, not fused paint)". The anatomy probe did; the FLEET probe — the one the
suite runs — still printed only the rejected label every round. Now it adds an `INSTRUMENT-LIMIT` line and
ships the text in both snapshots, with the gate class string untouched because `EYE_GATE_BASELINE` owns it.
Notes decay too: a note whose species stops failing prints `NOTE-STALE` (planted on `saddle_wrasse`, which
passes; the real run stays quiet). Fleet summary identical 21/3/3/1/6/1, `EYE-GATE PASS`, selftest 13/13.

**A record-file defect found while validating, not while editing:** `APPROVALS.md` row 64 was committed
across two physical lines, which no markdown table renders. Folded; the table now has 70 rows and zero stray
continuations. Two of my own edits caused worse before that: real newlines inside a table row, then a blunt
repair that swallowed rows 42/44/49 — caught only by diffing the row set against HEAD. Check the structure,
not just the words, after writing to a table.

**Third unimplemented signed leg: VERIFY-53's anchor.** V-58 froze the eye threshold "until the V-53 anchors
land", but the one anchor that verdict recorded existed only as a sentence in `APPROVALS.md` — nothing could
check against it. Now it is `pilot/eye_anchors_human_verified.json`, re-derivable from the strip by
`pilot/eye_anchor_record_check.py`. Worth the board space because of the trap: the probe prints the pupil in
6x cell-relative space, and the obvious division puts it at native (52, 36) — luma 143, the wrong cell. The
real anchor is (492, 36) at luma 3.3, the cell minimum. Clean passes, three planted fakes caught. Not wired
into `check_all`; a record is not a gate until the human says so.
**V-62: the wiring question made actionable, and two of my own claims corrected by a picture.** The anchor
checker landed unwired (correctly: suite wiring is the human word), but the ask was prose — "a future round
should wire it" — which is exactly the quiet-lane shape the turn law convicts. It is hub **V-62** now, carrying
the literal stage line and a measured cost of **0.10 s** (slowest of five runs; `--selftest` because that run ends
by checking the clean record against real bytes, so one stage guards record and instrument). Nothing was wired.
Building its evidence sheet (`pilot/eye_anchor_guard_evidence.py`, report-only, `shots/V62/`) settled a question I
had left implicit: cell 0's darkest pixel is (92, 36) at luma **10.0**, on the SAME ROW as the wrong mark at luma
143.0 and on that pose's real painted eye, so position checks are not tests and the luma is. Looking at the
render is also what caught two claims of mine: that the checker re-derives the ring step (it does not — the record
says the ring is a 6x-resample number, and the checker now prints "recorded, not re-derived"), and that the
head-on bar was "the V-60 finding on this fish too" (two different verdicts). Separately: four hub lines ended on
a bare word and rendered glued (`are yours.` + `I have not` shipped as `yours.I have`) — the prose gate passed all
four. Law: a continuation line may end only in a space, `\n`, `/` or `-`, and only when the next line is also a
continuation; my first draft of that law convicted four sites and three were correct text, so check what a rule
convicts before applying it. `review_page --check` PASS at 89 cards, V-62 grade 4.5, longest sentence 34 words against the 35 bar. Then two defects in the card's own walk-through, both found by checking what the hub serves rather than what the generator returned: the step I wrote first went into the VERIFY entry, which `verify.html` does not render (hub law, and I still fell for it), and the command it offered was `python3 tools/webgl/pilot/eye_anchor_record_check.py`, which dies on this host with `ModuleNotFoundError: No module named 'PIL'`. The card body now carries `.venv/bin/python tools/webgl/pilot/eye_anchor_record_check.py`, verified to exit 0, and a static scan of all 12 commands the hub offers found no other broken one (the scan is static on purpose: several quoted scripts are bakes, and running one to see whether it prints help could write art).
**Two fault classes promoted from `tmp/` scripts to one tracked instrument.** `tools/hub_text_integrity.py`
(report-only, stdlib) checks the two things that shipped past `review_page --check` today: continuation lines that
glue words in the rendered page (**1249** lines scanned, 0 left), and commands the hub offers the human that
cannot run (**11** offered, all resolving under the interpreter each names). Static by design — it never executes a
quoted command, because several of them are bakes. `--selftest` plants one fake per law and requires a conviction:
2/2 caught, both clean controls pass, stale anchors refuse to pass silently. Cost **0.35 s** slowest of five. Not
wired into `check_all`: blocking is the human word, same ruling as V-62, so until that word it is a command, and
the V-62 card is where the human decides whether unrun checks are what this project wants.

## 2026-12-05 early (A-opencode) — V-63: one build number, two byte sets; and two of my own instruments were wrong

- **The split, measured from git twice** (`77d1332`). `tools/package.py` on a clean export of `2e8d599` =
  **13,534,813 B md5 `b30e9f01…` sha256 `8f306fa9…`**, byte-exact the identity witnessed on `.158`
  (APPROVALS row 60). The same script on HEAD = **13,535,208 B md5 `545d6742…` sha256 `818749bf…`**. 188
  entries compared: **1** differs, `source/diagnostics.brs` (7,339 → 8,195 B, the `sswait=` field `7af9433`),
  and both `manifest` files declare `build_version=47`. The device answers which set it runs: ECP says
  `version="0.25.47"` and that build emitted `sswait=` **0 times in the 93 stats lines up to 01:03**, so
  `verify_deploy.py` against HEAD's archive ends `FAIL: PACKAGE IDENTITY MISMATCH` — the tool being right.
  Raised as **V-63** / row 72 with recommendation A. **No bump, no re-stage, no deploy.**
- **The hub was part of the stale-label class it keeps raising.** `DEPLOYED_SHA`/`DEPLOYED_VERSION` still
  said `v0.25.43` / `69704767…`, four builds behind the TV; now `v0.25.47` / `8f306fa9…`, re-derived by
  re-running the packer, and the candidate line prints "not the build on the TV" when `dist/` is not those
  bytes. Proof by grepping the *served* page, never a generator exit code.
- **New instrument:** `tools/build_identity_panel.py` re-derives both archives, writes the transcript, the
  rows and the panel from one measurement, and **refuses to draw** if `2e8d599` stops packaging to
  `b30e9f01…`, so the card's evidence cannot rot into a lie.
- **Two fault classes in my own tooling, both fixed structurally.** (1) `tools/hub_text_integrity.py` did
  not cover the wrap-proof emitter's shape: it required *both* sides of a join to be open literals, so a lost
  space before a field boundary escaped the scan. `_is_literal()` now accepts a field-closing literal on the
  right, and `--selftest` plants that exact shape — **3/3 planted fakes caught**, hub clean (1277 continuation
  lines, 12 commands offered). (2) My card-install heading rule had a six-word ceiling, so the eight-word
  `WHY THIS IS YOUR WORD AND NOT MINE.` and the line under it were absorbed with one newline: a lost section
  break, same family as a glued word. Installers now check every heading kept its blank line and compare the
  installed string against the draft byte for byte.
- **A record error three documents were repeating:** "49 h of one session" described the live soak. 49 h is
  the **device's uptime**; our recording is one continuous window, **96 min at 01:11: 97 LIVE, 4 REPLAY, 0 gaps,
  0 errors, 0 evictions**. Corrected in the hub card, the entry, and both story rows, each now dated instead
  of asserted. `artTotalKiB` high 47,688 KiB vs the 40 MiB line, and **0 evictions against build 43's 535 across
  23 species** — so no ROKU-03 verdict is claimed on a night-only window.
- **BEH-01 day law closed by the suite itself:** `beh01-activity` **PASS 62.4 s** in `check_all --full`
  (**58 pass, 0 fail**), after four 900 s tanks put the first natural graze at 41.6 / 45.3 / 125.1 / 156.9 s
  and one run printed `grazes=0` inside the old 240 s budget. 600 s with an early exit on the full event set,
  `walkS=` on the law line, prod timeout 95 → 240 s.
- **Gate discipline learned the hard way again:** the first `check_all --full` run finished **58 pass, 0 fail**
  but I then committed *without a journal line for the landing day*, and `coord-handoff` reddened
  (`NO HANDOFF LINE 2026-12-05`). This entry is that line; the lesson is that the suite is only green for the
  tree it ran, and a commit is a new tree.
- state: `main` tip `77d1332` pushed (`a699d24..77d1332`); hub :8094 regenerated and verified from served
  bytes; recorder alive on `.158` (`tmp/logs/roku03-soak-v0.25.47-20261204a.log`, last line 01:11:19).
- next: the **human words** V-63 (A/B/C), V-62 (yes/no), V-60 (B/C), V-61 (A/B/C); then
  `.venv/bin/python tools/build_identity_panel.py` again if A lands, so the panel names the new split.
- blocked_by: human verdicts (four) + the suite-wiring word; no non-root child slot (`llama-server.exe`
  still error 4551 under Windows Application Control).

## 2026-12-05 mid-morning (A-opencode) — two roadmap views disagreed, and the doc tables were broken under all of them

- **Why the sidebar and `/roadmap` look different** (measured in `~/opencode-plugins/packages/roadmap/tui.tsx`):
  same rows, different projection. The picker shows table order in a `PICKER_WINDOW = 15` window; the sidebar
  sorts severity-first and caps focus at `DEFAULT_FOCUS_CAP = 10` with 24 done rows collapsed. `✕` is the plugin's
  own glyph for **blocked** and nothing else - today exactly 4 rows: `FISH-MOVE-04`, `REEF-07`, `LIFE-02`, `REL-07`.
- **The plugin had two real parse faults, and I fixed them** (`e6f0283`, pushed). It latched onto the first
  header carrying `ID` + `Story` and applied those indices to every later table, so the priorities table - the
  P0 queue - rendered one row of six. Live capture before/after: `ROKU-05`, `FISH-ART-08`, `REL-02`, `LIB-01`
  now render; they were silently absent. A row whose cell count differs from its header is now counted
  `unreadable` instead of wearing its neighbour's status. 7 unit cases pass, `bun build` resolves, and the
  real TUI renders with no `Plugin failed` line (`tools/webgl/shots/ROADMAP/sidebar-parse-fix.png`). No `tsc`
  exists on this host, so types were checked by build + live mount, not by a typechecker - stated, not glossed.
- **My own morning edits had broken seven table rows**, and that is how the plugin lost `ROKU-03`: the
  `.244` retirement and the four `SIGNED` rewrites put hard newlines *inside* markdown rows (7 sites, plus
  `HANDOFF.md` and `stories/README.md` from earlier rounds), and 5 more tables were cut in half by blank
  lines. Re-flowed word-for-word (token-multiset checked, not eyeballed), and the row now carries its title
  and its `◈` badge.
- **New law, instrumented:** `tools/hub_text_integrity.py` law 3 - a table row is one physical line. The
  `--selftest` stage now plants 4 fakes (4/4 caught) and runs 4 controls, including the false-positive
  control: `|lag|>=5 convicts…` opens on absolute-value bars and must NOT convict. Row *widths* stay
  report-only (17 rows have always carried 3 cells in a 4-column table) because a law born red only trains
  everyone to ignore red.
- **`check_all` now counts what it runs.** The header printed `58 stages` over a 60-stage run because
  `package`/`brs-sim` are appended below the print; measured quick tier now says 47 and passes 47. A tripwire
  reddens the suite if the declared and actual counts ever drift apart again - which is not pedantry: my own
  wait loop grepped `^check_all: `, matched that header line, and started a second suite inside a live one.
  The collision, not the code, produced the single red (`lib02-s3b-sim`: `EADDRINUSE` on 127.0.0.1:8676).
  Run A at the wired-stages tree: **`check_all: PASS (60 pass, 0 fail)`** with `eye-anchor-record 0.1s` and
  `hub-text-integrity 0.4s` green inside it.
- **A stale record I own:** the `human-hands` card and a `CURRENT-STATE` snapshot both said the sidebar plugin
  lives in `.opencode/plugins/roadmap/tui.tsx`. `git log` proves that path was added in `821e2c4` and **deleted in
  `d11da18`** ("Move roadmap OpenCode plugin to global jbhicks/opencode-plugins"). Corrected on the card (proved
  by grepping the *served* page: old phrase 0 hits, `d11da18` and `c10ea49a` present) and annotated in the
  history block rather than rewritten.
- state: aquarium `main` at the walk tip `cb9f50f` + this round uncommitted; plugins `main` `e6f0283` pushed;
  dev symlink for the capture removed, so the live config is byte-unchanged (`plugins` still points at GitHub).
- next: the garibaldi ring re-bake (`V-61 A`) in the keyed cutout, then one painted pale-fish eye (`V-60 B`);
  the human's word remains on publishing this repo's round and on the TUI restart that pulls `e6f0283`.
- blocked_by: promotion word for any art; no non-root child slot (no `llama-server.exe`, still error 4551).

## 2026-12-05 late morning (A-opencode) — the V-61 paint, and the control run that undid the ask

- **Built the signed paint.** `pilot/eye_ring_thicken.py` writes candidate cutouts into gitignored `tmp/v61/cut/`
  and never touches tracked bytes; `--selftest` refuses to pass unless the trace repeats its own published 22 and
  this script then scores the same paint at the same 22. It earned that selftest: it caught me inverting a factor
  rounded to 0.1 (90 against 22), deriving scale through a 2-decimal rounding (25), and solving the Chebyshev band
  area with the wrong formula, which painted the ring at twice the signed radius. To stop the class of fault at the
  source, `eye_ring_source_trace.py` now reports its exact `reduction.scale` float instead of only the rounded
  `factor`.
- **Measured the fish's own ring.** 141 pigment px inside a 2,760 px band — the "broken highlight", in pixels. The
  growth curve (pupil-shielded, colour-preserving): 1,1,2,4,10,16,20,**25**,30,44,53 for growths 1…20 px, against
  the signed full-band figure of 22. So the spec is reachable by growing the marking; and the flat band that reaches
  it as specified renders as a square donut of one colour, which only looking at the panel caught.
- **Then the control broke the premise, and that is the round's real product.** An unpainted bake of the keyed
  cutout scores 22 ring px / +5.3 step where the shipped sheet scores 2 / −49.6, and it matches 0 of 12 shipped
  cells: 4,476 vs 4,376 opaque px, mean body rgb 64.5 (`--grade 0.0`) and 73.7 (default) vs 94.4 shipped. The reason
  is structural: `tools/fish-photo/cut/` is **gitignored** (0 tracked files, my local cutout dated 2026-11-16 while
  the sheet was promoted 2026-12-01 in `bdfdf69`), and the manifest calls this species `flat-render-2d`, "pre-emitter
  bake from AI flat render source". V-61 A therefore cannot be done as written — it swaps the shipped fish for a
  duller one. Logged as **V-64** (APPROVALS row 74); row 70 annotated, not rewritten.
- **Discipline kept:** two bake attempts, then stop (correction-loop cap) rather than search for the argument that
  reproduces the shipped bytes; every bake `--no-provenance`; nothing promoted, no shipped byte, no gate changed.
- **My own evidence failed twice before it passed:** the 6-px default font glued the panel captions ("BAKE INPUTas"),
  and the rebuilt panel dropped head crops onto the next row's text. Fixed by measuring text extents and looking at
  the render. The card also taught me the scanner's real sentence rule — a single newline is a soft wrap, so a
  three-line gloss block is one 42-word sentence; the card now reads grade 5.0 at 13 words/sentence.
- state: aquarium `main` = `9b35260` + this round uncommitted; witness run at that tip **PASS (60, 0, 0)**; no
  deploy, no manifest move, no promotion.
- next: the human word on V-64; then V-60's painted pale-fish eye, which does not wait on it.
- blocked_by: art promotion word (separate, as always); no non-root child slot (no `llama-server.exe`, error 4551).

## 2026-12-05 midday (A-opencode) — V-60 checked before it was painted, and the digest corrected

- **Applied the V-64 lesson before repeating it.** V-60 B says "painted in its cutout and re-baked". Built
  `pilot/eye_pale_route_check.py` (report-only) and measured an **unpainted** bake per pale species against the
  shipped sheet: 0 of 12 cells for all four, and the animals themselves differ (2,774 vs 3,801 opaque px on the
  humuhumu; mean rgb 67.7 vs 132.6). Three are `3d-film` with live filmed ids, so their paintable file is the GLB
  **skin** and the re-make is a film round; `hawaiian_sergeant` is `flat-render-2d` and belongs to V-64's question.
  Raised as **V-65** (APPROVALS row 75) with the corrected target named, rather than silently picking a route.
- **The control that makes the zeros mean something:** the same bake on `clown_wrasse` (a real cutout route)
  returned 4 of 12 byte-identical cells with matching shape and colour. A zero is a source difference, not a dead
  test. Also learned: the F12 sheets are even-cell *selections*, so even the 2D route does not fully reproduce at
  12 frames — parameter provenance is a genuine gap.
- **Fleet reproducibility, measured:** 140/140 manifest sheet hashes match the files on disk, but only 2 of 24
  species have a logged cutout that still matches, `cut/` is gitignored (0 tracked files), and none of the 10
  flat-render/photo-cutout species has a bake-provenance row (`flame_angel` has no cutout on disk at all). Recorded:
  yes. Rebuildable on a fresh worktree: no.
- **My own instrument was wrong and is fixed.** `roku03_soak_digest.py` compared `artTotalKiB` (all decoded art)
  against the channel's *fish-art* trigger and printed a 7,188 KiB "breach" on a clean soak. The trigger reads
  `fishArtKiB` (40 MiB trigger, 37 MiB target, `fish_catalog.brs`); the soak sat at a constant 40,337 KiB, i.e.
  **623 KiB of margin**, 0 evictions, 0 errors, 639 LIVE samples over 38,340 s. Digest now reports both figures by
  their real names, selftest 10/10 including a planted false-positive control.
- **Witness:** full `check_all` at `b10b3fe` = **PASS (60 pass, 0 fail, 0 n/a)**; `review_page --check` PASS
  (92 cards, prose-guard 0 uncovered); `hub_text_integrity` OK; `handoff` PASS.
- state: aquarium `main` = `b10b3fe` + this round uncommitted; nothing promoted, no deploy, no manifest move.
- next: the human word on V-65 (A/B/C) and on V-64 (A/B/C).
- blocked_by: art promotion word; no non-root child slot (`llama-server.exe` error 4551).

## 2026-12-06 afternoon (A-opencode) — witness pass A12: the ceiling's colour measured, a line of mine measured away, and two of my instruments found lying

- **The ceiling is not the colour the rig authors (hub V-70 filed).** `water.js` calls `uTop 0x9b30f0` the PSYCHE
  "violet ceiling" — hue 273.4°, sat 0.800. The shipped frame's top band renders **hue 282.8°, sat 0.599**. New report-only
  `pilot/ceiling_hue_probe.py` asks the renderer rather than predicting the curve: the same frozen frame with the tone map
  switched off reads hue 269.9°, sat 0.663, so the **tone map alone is +12.9°** of the 9.4° gap and only −0.064 of the
  −0.201 saturation loss; **0.137 of that loss arrives before the tone mapper**, in the gradient and the painted shafts.
  Hops verified additive in all four height bands; restore 0.0 luma; the identity candidate (shipped hex re-set) returned
  a frame byte-identical to the shipped capture, sha prefix `77b6a1f13cb95bcb`. Fix candidates measured live and put back:
  0x8630f0 → 274.8° (1.4° off authored), 0x6d21ff → 266.9° at sat 0.660. Record
  `pilot/fixtures/ceiling_hue_v1.txt`, panel `pilot/fixtures/ceiling_sweep_panel_v1.png`. **No `water.js` edit; nothing
  promoted, gated, wired or deployed; the television keeps v0.25.47.**
- **A line I did not see.** Two A12 frames read as a straight-edged diagonal break in the ceiling. Measured false: **0
  candidate straight lines in rows 0..200 of all six frames**, ceiling texture p50 0 and p99.9 0.93 luma in four of them
  (5.5 and 40.2 in the two carrying plankton and fins). The one strong edge in that band — 91 px, reef-wall, rows
  175–255, grad 170 — is a butterflyfish's spiny dorsal, seen in a crop. Records
  `pilot/fixtures/line_audit_frames_a12_v1.txt`, `pilot/fixtures/line_audit_selftest_v1.txt`.
- **Two instrument faults, both silent, both mine.** `pilot/frame_line_audit.py` printed only its ~10 longest candidates
  and I read that list as a clear region — a top-N list cannot clear a region, because what is absent from it is merely
  short; and `--json` wrote prose into the same stream as the array, so `--json > f.json` was unparseable. Now `--full`,
  `--band-clear ROWS` (counted over the complete candidate list and copied into the JSON entry, not just the report),
  band texture, JSON alone on stdout, and a `"full"` flag so a reader knows what an array is. `--selftest` still 7/7.
  Separately `card_number_audit.match` returned whichever set member came first, so a card's `40.2 luma` was reported as
  attested by **0.406** (a saturation, via the ×100 branch) while the same cited record held 40.18; same-unit matches now
  win, and `--selftest` plants that exact case.
- **Also today, same class:** the first `uTop` sweep ran with the tone map still switched off — through a renderer nobody
  ships — caught only because the identity candidate disagreed with the shipped read; and the record printed saturation
  hops as loss magnitudes beside a downward arrow, so the fixture was rebuilt by re-running with signed hops.
- **Records corrected the same round:** `docs/DECISION-LOG.md`, `docs/APPROVALS.md` rows 79 (V-69, renumbered from a
  duplicate row 35) and 80 (V-70), `BOARD.md`, `docs/CURRENT-STATE.md`, `AGENTS.md` (the fog/ceiling law now carries the
  measured hue, and the rig bullet carries the top-N trap).
- **Witness:** `card_number_audit --selftest` PASS (incl. the new ambiguity case) and `--sweep` 0 unsupported, 0 N/A;
  `review_page --check` PASS (97 cards, prose-guard 0 uncovered), hub regeneration proved from **served** bytes
  (`/verify.html` carries the V-70 badge and the card's own phrases).
- state: aquarium `main` = `122ea57` + this round; nothing promoted, no deploy, no manifest move.
- next: the human word on V-64..V-70; meanwhile the fused yellow-tang school from A12 is still unmeasured (stub at
  `tmp/school_overlap_probe.py`, and V-20 is a shadow fault, not a spacing fault).
- blocked_by: seven verdict words owed by the human; no non-root child slot.

## 2026-12-06 evening (A-opencode) — the fused school is real: 95.7% of a five-tang school is one connected outline (hub V-71)

- **The A12 eye finding survived measuring, and the eye was right.** Built `pilot/school_overlap_probe.py`: freeze the
  tank, render, hide one species, render again — the pixels that change **are** the school — then count the connected
  shapes those pixels form. On the television camera (18 fish frozen, 11 projected, layout sha `aa01a5be92c2`): 5 yellow
  tangs hold **0.45–0.74 body lengths** to their nearest neighbour (median 0.53) and **6,863 of their 7,170 own pixels
  (95.7%) are one shape** — 94 shapes, next largest 34 px. The ruler discriminates: 3 achilles at 1.05–1.34 BL → 41.7%
  (920 px, next 907), 2 convicts at 0.77 BL → 49.9% (576 px, next 529), and a lone fish has no same-species pair to
  report. Filed **V-71** (A widen / B keep the bunching / C record). **No file in `tools/webgl/*.js` was edited; nothing
  promoted, gated, wired or deployed; the television keeps v0.25.47.**
- **Distinct from V-20**, which is school SHADOWS stacking on sand, and from head-count, which fusion does not measure.
- **Controls that let me quote any of it** (`pilot/fixtures/school_fusion_v1.txt`, `school_fusion_selftest_v1.txt`):
  A/A two reads nothing touched = **0 px**; restore after un-hiding = **0 px**; every read settled in **2 renders**;
  labelling **9 of 9** planted cases (separated bodies stay separate, a touching pair merges, a corner touch does not,
  sub-threshold dither is not drift). Panel `pilot/fixtures/school_fusion_panel_v1.png` is built from the record by
  `pilot/school_fusion_panel.py` and **refuses to draw a run that failed its own controls**.
- **Eleven instrument faults, four silent, all mine.** Probing a **four-fish tank** because `pauseAll(true)` freezes the
  spawner mid-GLB-load (so: wait for the count to stop changing, then pause); `pg.evaluate` takes one argument; `THREE`
  is not a window global in page code (`await import('/tools/webgl/vendor/three.module.js')`); an undefined `y0`
  reachable only in the browser; a 1,024,000-number read per frame (now stride 2); an A/A control that voided good runs
  because it counted any 1-luma dither — **a control must be measured in the same units as the claim**; single renders
  after a scene change, where the V-68 frozen-frame law says read until two agree and say what it cost; a "51.8% fusion"
  figure printed from a school that owned only 114 pixels in its box (now refused under 400); a `/save_shot` POST to
  the page URL (404); a panel regex that matched no species and would have shipped a stale panel; and a hardcoded "8" in
  a selftest that runs 9 checks.
- **Two runs stay void on the record** and are not quoted: layout `c7d913733538` measured 0.40–0.83 BL and 74.6% but
  drifted 1,396 px on its untouched A/A read, and its humuhumu left 5,890 px of restore residual outside the box before
  the settle rule existed. An even earlier visit read 70.7% and 88.9%. Same direction, no measurement.
- **Not claimed:** *why* they crowd. The spawner lays a school out at just over one body length
  (`fish.js`: `i * (lenBase * 0.95 + 0.5)`) and the live median is 0.53, so the behaviour update tightens them — measured,
  not traced to a line.
- **Witness:** `school_overlap_probe --selftest` PASS (9 of 9); `review_page --check` PASS (98 cards, prose-guard 0
  uncovered); `card_number_audit --sweep` 0 unsupported, 0 N/A (the V-71 card's numbers, including its "A12", are
  attested by its own cited records); hub regeneration proved from **served** bytes (`/verify.html` carries VERIFY-71
  and the card's own phrases, open-first above V-70); all five evidence URLs 200.
- state: aquarium `main` = `2801cce` + this round; nothing promoted, no deploy, no manifest move.
- next: the human word on V-64..V-71. Re-measure with `python3 tools/webgl/pilot/school_overlap_probe.py --view tv-16x9
  --shots tools/webgl/shots --record tools/webgl/pilot/fixtures/school_fusion_v1.txt` (~5 min, studio :8091, one chromium
  instrument at a time). Candidate follow-ups that need no verdict: run the probe on the other two witness cameras, and
  trace which behaviour term owns the 0.53 BL — read-only, so the option-A cost is a real number when the word lands.
- blocked_by: eight verdict words owed by the human; no non-root child slot.

## 2026-12-07 night (A-opencode) — the school record gets certified, option A gets a price, and the fleet gets a child model again

- **The instrument was reloading its own page, and now it cannot.** Eight dead frozen-frame runs were attributed and
  proven A/B (`pilot/fixtures/reload_harness_v1.txt`): `serve.py` live-reloads every open studio page when any watched
  file changes mtime — the probe's own record flush did it. The harness now writes in-flight evidence to unwatched
  `tmp/`, publishes after the browser closes, and prints a **page-load certificate** (1 = never reloaded).
- **The first cert-CLEAN school run landed** (`pilot/fixtures/school_spacing_tv_v6.txt`, loads 1 at pause / 1 at close):
  it drew a LOOSE visit — 4 tangs, median 1.23 BL nearest-neighbour, fusion **51.1%**, every fish pixel returned —
  beside v1's packed visit (median 0.53 BL, **95.7%**, clean). Fusion is a per-visit property; the ruler tracks the
  school, not the species. The hand-arranged spread curve prices option A: 0.5 BL → 95.1%, 0.75 → **94.1%**, 1.0 →
  **27.3%**, 1.5–2.0 → 25.5%. The code's 0.75 separation floor sits **under the cliff**. Panel
  `pilot/fixtures/school_spread_panel_v1.png` (record-driven; refuses uncert-clean runs).
- **New open fault, named not explained** (same cert-CLEAN page): the paused frame stepped **5,872 grid px** during 8
  rest reads, all outside every fish box, and held. A paused tank is not at rest; frozen-frame metrics survive only by
  settling and scoping pixels. Mechanism unnamed. v5's 98.0% natural fusion stays VOID by its own restore control.
- **Records:** hub V-71 card + VERIFY entry rewritten with the two-visit and cliff numbers (`--check` PASS, grade 5.5,
  proven in served bytes, 8 evidence URLs 200, `card_number_audit --sweep` green); `APPROVALS` row 82; DECISION-LOG
  evening section; BOARD annotation; AGENTS laws (per-visit fusion, watched-tree instrument law, not-at-rest law).
- **Fleet lane (non-aquarium, same round):** `z13-omarchy` (<FLEET_Z13_HOST>, the re-imaged z13-lappy hardware) now
  serves `Qwen4-35B-A3B-Uncensored-Q4_K_M` on Lemonade `:13305` — context 131072, real `tool_calls` verified, 53.6
  tok/s measured. Registered as provider `z13` in `~/.config/opencode/opencode.json`; `general`, `explore` and
  `strix-worker` children moved onto it, root stays strixite (model-hierarchy law). Sub-agent dispatch verified
  end-to-end with a tool call (2/2 rounds). First attempt was fully firewalled: Omarchy stock ufw denies all incoming
  — the unblock recipe is the round's `z13-fleet-setup.sh`. Detail: `~/SYSTEM_CONFIG.md` 2026-12-07.
- state: all of the above UNCOMMITTED on `main` (`2198fcb` is the pushed tip); Dashlane SSH-key notes staged at
  `~/secrets-staging/dashlane/` awaiting the human paste (personal `dcli` cannot write vault items — proven from source).
- next: queue walk V-64..V-71 with the human, one item at a time; then `check_all --full`, commit, ff-push `main`.
- blocked_by: eight verdict words owed; plus row-82 mini-ask — the 5,872-px rest step, hunt or log-only.
- 2026-12-08 00:20 (A-opencode, night shift): V-64/65 paint arc measured to its CEILING and
  opened as V-75. Lanes run on fleet: P2/P4/P6 probes (josh-desktop), P3b film + P5 ladder-calib
  (z13, sandbox rig tmp/v6465/filmsb, GLB shas 448347a5 / 1b2168c5 attested in film rows).
  Measured: white-saturated periocular paint survives GLB->cell at ~13 luma vs ~31 needed at the
  gate's own window; shipped sheets 0.95/0.85/0.93 (garibaldi/mandarin/puffer); turn2 "1.334"
  was a subpixel artifact (r 0.8 px). Evidence: pilot/fixtures/v64_paint_transfer_ceiling_v1.txt;
  laws added to AGENTS.md (brief-lint (4) sandbox-boot; sheet-regime naming). Commits tonight
  through 226e819 pushed; soak re-arm watcher armed on device return (DEVICE_DOWN since ~20:58).
- state: suite witness on 226e819 = 47 pass / 1 fail, the fail being THIS missing journal line
  (coord-handoff), fixed by this entry; panel publish + hub regen + re-witness in flight.
- next: publish shots/V64/paint_ceiling_panel_v1.png after root eye pass, regenerate hub,
  served-proof via fetched bytes at :8094, push, re-run suite witness lane.
- blocked_by: V-75 word (A repaint / B domain / C hold) for the paint family; 14 hub VERIFY
  items incl. tonight's V-75; ROKU-03 device for the soak chain.
- 2026-12-08 01:25 (A-opencode, night shift addendum): ADJ_HEAD_ON re-look CLOSED with a negative
  (all 6 OUT-OF-RANGE species OUT-OF-RANGE at every cell of the turn2 facing snapshot; cell 4 is
  the fairest — no ADJ entry warranted; `tmp/v75/adj_relook_v1.txt`). G1 evidence packet returned
  all-OK (calibration literals reproduced); root authored + pre-ran the GTAO wiring candidate in the
  untracked rig; G2 landed it on :8091 with the attestation flip (wrapped/fog True) — then
  REVERTED per brief-lint (6): `tmp/gtao-seam-v3-wire-brief.md` + open verdict V-73 own that look.
  Candidate byte-attested at `tmp/v6465/main_js_gtao_wired_candidate.js` (e3d99596ca5dcdf4).
  Laws committed: brief-lint (6) search-for-the-owning-brief, (7) expected literals must not race
  the author's commit wave. z13 dispatch refusal recorded under census rule (0).
- next: suite witness lane (josh-desktop) on the new tip; z13 re-probe with a small lane before
  reclaiming browser work; keep dispatching unblocked backlog rows.
- blocked_by: unchanged — V-75/V-73 words, 15 hub VERIFY items, ROKU-03 device.
- 2026-12-08 02:1x (A-opencode, night shift addendum 2): card-number audit wave CLOSED CLEAN —
  `--sweep` 0 convictions on 4 open cards. Instrument fix (STRIP now eats .glb/.gltf paths; a
  `tmp/v66/…glb` token had fabricated a "66"), three cards corrected to measured values (GTAO
  0.371/0.031, paint 33.7-98.5 + ceiling fixture addendum v1c, far-fan 57x56 px promoted into tracked
  `pilot/fixtures/fan_card_projection_v1.txt` from the gitignored V66 density sweep). `--check` PASS
  102 cards; hub regen + served-proof. WIT-1208B GREEN 48/48 on 36d8757; ZR-1 boot attestation
  STOCK on reverted bytes (z13 still refused dispatch — 4th — ran on josh-desktop); beh01 law
  literal reproduced root-side; witness_pass A re-shot 6 frames, all six cameras now in the manifest.
- next: plane_edge_trace --with-presets against the refreshed WIT-A manifest (lane, josh-desktop);
  keep dispatching unblocked rows; suite witness after this wave.
- blocked_by: unchanged — V-75/V-73 words, 15 hub VERIFY items, ROKU-03 device.
- 2026-12-12 02:3x (A-opencode, night shift addendum 3): V68-T2 trace lane CLOSED CLEAN — 8/8 cameras
  traced on the fresh WIT-A manifest, no coverage-gap notes, SCENE-TRUTH ROLL-UP 0 sheet edges end in
  frame: the signed 140-wide fix re-witnessed (side edge now OFF-FRAME margin -1350 px where the
  120-wide sheet put 266 px at x1227). Root eye pass on WIT-A-corner-left.png agrees — no line reads.
  ZR-2 micro re-probe REFUSED again 02:17 (5th; endpoint healthy at 01:06) — z13 provider row stays
  benched, all lanes ride josh-desktop. Suite witness WIT-1208C running on 9dcbbca.
- next: after WIT-1208C returns, line audit of the six fresh WIT-A frames (report-only, current bytes:
  signed 140-wide sheet + 18-fish fleet); then the next unblocked BOARD row.
- blocked_by: unchanged — V-75/V-73 words, VERIFY queue, ROKU-03 device DOWN (rearm watch live).
- 2026-12-08 02:5x (A-opencode, night shift addendum 4): V68-T2 CLOSED CLEAN (8/8 cameras, 0 in-frame
  edges on the signed 140-wide bytes; ledger on the V-68 row). Suite witness WIT-1208C GREEN 48/48 on
  9dcbbca (file closed 02:19, before the prose waves - no race). ZR-2 micro re-probe refused (5th;
  z13 provider row stays benched, all lanes ride josh-desktop). Divvy laws committed: brief-lint (8)
  name the measured bytes, witness scope (prose waves ride the last GREEN), lane-map note (browser
  probes are host tools, safe on the substitute slot). Witness round: WIT-A-L1 line audit of the six
  fresh frames RUNNING (josh-desktop, tmp/wit-a-l1-brief.md).
- next: on WIT-A-L1 return, root triage of any flagged line; then the cost-ab closure witness of the
  signed widening (browser lane, queues behind it).
- blocked_by: unchanged — V-75/V-73 words, VERIFY queue, ROKU-03 device DOWN (rearm watch live).
- 2026-12-08 03:2x (A-opencode, night shift addendum 5): witness round CLOSED on the signed bytes.
  WIT-A-L2 line audit DONE (detached pattern, one poll): 0 ENDS IN FRAME across all six A-frames -
  the pixel arm now agrees with the 8-camera scene-truth trace; ceiling bands clear 5/6, reef-wall's
  11 in-band steps triaged as the wall's own lit top edge (root JSON triage + eye pass on the band
  crop, no card). Census published (`pilot/artifact_census.py`, 8d6fbf4; measured TOTAL 6791.8 MiB,
  shots/ 2903.4 MiB the bulk) and ran clean from its tracked path. Laws committed: brief-lint (9)
  detached-sequence rule after WIT-A-L1's 120 s foreground kill; pgrep self-match annotation (bracketed
  pattern still convicts when the same command line names the target log - the Dec-7 probe_chain was
  reported ALIVE at 03:05, was dead since 08:45 that morning). Old chain log re-read: its stage 2/3
  ran PRE-signing bytes (1 in-frame edge, ceiling rc=1 crash on navigation) - tonight's V68-T2 +
  V69 shadow re-check supersede; signed ceiling hue itself still owed a re-witness -> lane CH next.
- next: CH ceiling_hue_probe on signed 0x8630f0 bytes (detached, josh-desktop); then the school-overlap
  re-verify (unblocked since the wiring lane, B2); then suite witness WIT-1208D on the post-census tips.
- blocked_by: unchanged — V-75/V-73 words, VERIFY queue, ROKU-03 device DOWN (rearm watch live,
  DEVICE_DOWN at 03:05).
- 2026-12-08 03:3x (A-opencode, night shift addendum 6): CEIL-B1 control CALIBRATED the pixel arm —
  old-regime WIT-B frames read hue 282.8 on backdrop cameras, bit-matching the live-page fixture's
  282.8, while signed-regime WIT-A reads 275.0 vs the sweep's predicted 274.8. Pixel arm published as
  `pilot/ceiling_band_pil.py` + `pilot/fixtures/ceiling_band_pixels_v1.txt` (ran from the tracked path,
  275.0 reproduced). Suite witness WIT-1208D GREEN 48/48 on ec10186 (detached, 2 polls). Laws (9)
  grep-c semantics + (10) stream-split capture committed in this wave.
- next: lane CH live-page ceiling re-witness on signed bytes (detached, josh-desktop) DISPATCHING now;
  then a fresh school-overlap fusion visit on current bytes; then WIT-1208E witness of this publish wave.
- blocked_by: unchanged — V-75/V-73 words, VERIFY queue, ROKU-03 device DOWN (DEVICE_DOWN again 03:29,
  rearm watch live).
- 2026-12-08 04:5x (A-opencode, night shift addendum 7): CEIL-AT CLOSED THE CEILING ARC on the fixed
  instrument — page-read header literal `0x8630f0`, shipped top band hue 274.8 sat 0.607, exactly the
  sweep's prediction; four independent instruments now agree (lane CPX1 landed the page-read fix
  `993c985`, law-(11) misfire source gone). SCH-15A third fusion visit on SHIPPED bytes: 43.5 %
  cert-CLEAN, eye confirms one touching bottom-right pair. SCH-15B then took two repeat visits,
  self-gated behind the ceiling lane (3 BUSY polls): tv-16x9 yellow school read **18.5 %** (layout
  30da5dfcc43a, six fish, one share) and **39.2 %** (layout dec2c78fd1ea, four fish, two share) — both
  cert-CLEAN, 3D floor held at medians 1.03/1.13 spec BL. Five shipped-byte readings span 18.5-43.5 %:
  a per-visit distribution, not a regression; high tail is small-school pair-touches (4-5 judged fish
  make one touching outline count large against few pixels). No regression opened; V-72 card body updated
  with "THE HONEST RANGE" (served bytes grep-verified), frames of the 43.5 % layout promoted onto the
  card's evidence, records promoted to `pilot/fixtures/school_fusion_v15_{1,2,3}.txt`. Visit A's rest
  control printed all-zero through 8 reads — the first cert-CLEAN fusion visit that did not step.
  Witnesses: WIT-1208E GREEN 48/48 on d2ed9ee, WIT-1208F GREEN on 48af58c — both rode the in-lane
  queue pattern (first suite runs gated behind a live browser lane, nothing killed). z13 row RECLAIMED:
  micro-probe ZR3 ran end-to-end at 04:37 after the 04:30 `ready` health — refusals were transient
  provider-layer faults; AGENTS census rule (0) annotated. SHOTS-DRY (read-only): 2,888 plain frames
  / **168 MiB** deletable under the post-witness rule — small payoff, so the prune stays report-only with
  lists kept in tmp/. Device .158 still DOWN at 04:45; rearm watch live.
- next: suite witness WIT-1208G on the fixture/card waves (gated); fusion-panel rebuild from the v15
  records as the card's distribution picture; then the standing wait is the human word on
  V-72/V-73/V-74/V-75.
- blocked_by: V-75/V-73 words (paint family, GTAO wiring), ROKU-03 device DOWN since ~20:58 — rearm
  watch live, DEVICE_DOWN 04:45.
- 2026-12-08 06:1x (A-opencode, night shift addendum 8): THE SCHOOL ARC CLOSED ON A FLOOR THE
  PERCENTAGE HID. Six cert-CLEAN shipped-byte fusion readings (18.5/25.4/27.3/28.5/39.2/43.5 %) all
  printed the sharing count; four say "1 of N fish share" — ZERO fused pairs — because the largest
  shape is always at least one fish's own body. The real residual: exactly one sight-line pair on
  some seeds (39.2 % at 2 of 4, 43.5 % at 2 of 5). V-71 card rewritten to this reading (served-bytes
  grep-verified); records promoted: school_fusion_v15_4.txt, school_spacing_tv_v7.txt,
  school_spread_panel_v2.png; card_number_audit now PASSES the school card against all 12 of its
  cited records (two numbers the card carried without any tracked witness — an old suite count and a
  step label — were cut, not cited). SCH-16 re-priced the hand-laid curve on shipped bytes: at
  0.5 BL the row is one animal (3 of 3); from 0.75 BL up nothing fuses (1 of 3, the floor) where the
  pre-floor v6 curve fused 4 of 4 at the same spacing. SCH-15C was the first visit carrying the
  CORP-1 REEF ARRIVAL line and it immediately paid: paused at 37/113 corals — NOT arrived — and its
  rest control stepped 5,013 px, exactly the step class the arrival mechanism names.
- WITNESSES: WIT-1208G GREEN 48/48 on dfe984c (hub+probe waves), WIT-1208H GREEN 48/48 on e1c1489
  (card waves); in-lane BUSY/FREE gate held through all of them — 3 BUSY polls each on the last two.
  Fleet: z13 row reclaimed and carrying work (BEH-V1 law PASS, PROV-A1 selftest ALL CONTROLS PASSED,
  PANEL-SPREAD2 panel build DONE — 3/3 honest returns since the bench). BEH-01 law re-witnessed
  PASS on d167da9. ROKU-03 end-of-session soak digest: 566 LIVE stats over 7.06 h, 0 error lines,
  0 evictions, fish-art margin 623 KiB under the 40,960 KiB trigger (`tmp/soak_digest_20261207a_v1.txt`).
- NEW FAULT CLASS FOUND WHILE AUDITING MY OWN CARD EDIT: the number audit swept only OPEN cards, so
  the SIGNED half of the hub went unchecked for weeks. A one-off driver over signed cards
  (`tmp/signed_card_audit_v1.py`, run `tmp/signed_card_audit_v1.txt`, report-only, tip e1c1489):
  9 pass, **31 FAIL**, 29 N/A. Most are small stale quotes in history prose (absent figures like
  0.045, 0.77, 44) — exactly the class that made the school card's 5,872-px step all night. Triage
  is a queued lane; the sweep should learn to cover signed cards too (lane owed).
- next: CORP-2 — add an `--await-arrival N` gate to the school probe so a fusion visit can measure
  the tank AT REST after 113 corals arrive (first such reading); then SCH-17 run with it. WIT-1208I
  witnesses this publish wave.
- blocked_by: unchanged — V-75/V-73/V-74/V-72 words, ROKU-03 device DOWN (rearm watch live,
  DEVICE_DOWN 05:59).

## 2026-12-08 morning (A-opencode) — the at-rest fusion visit lands, the signed-card audit gets its teeth, and the backlog's "28 active" turns out to be a lie of vocabulary
- LANES RETURNED (all honest, fleet now idle): **SCH-17** — the first fusion visit ever taken AFTER reef
  arrival (`--await-arrival`, lane CORP-2 `03cf1ef`): printed `ARRIVED:` and its REST CONTROL read **0 px on
  eight consecutive reads** — the first zero-drift control of the whole series (every pre-arrival visit stepped
  5,013–5,872 px). The at-rest claim is now demonstrated in the fusion instrument, not just named. Record:
  `pilot/fixtures/school_fusion_v15_5.txt`, 39.2 % printing **1 of 3 judged fish share** (zero fused pairs),
  median NN 1.00 BL. **PROMO-EYE1** — the eye-law records promoted byte-exact (sha-verified):
  `eye_catalog_probe_v1.json`, `eye_fl_before_v1.txt`, `eye_records_promotion_v1.txt`. **CORP-3** — the audit
  fix that this morning's triage needed: hash/hex fragments stripped before the number scan (they were 7 of
  109 "absent numbers"), plus a report-only `--sweep-signed` so the signed half stops being un-audited
  (selftest PASS, `ok ... -> ['23.3']`; sweep over signed cards: 31 FAIL / 13 pass / 29 N/A,
  `tmp/signed_card_sweep_v2.txt`). A ranked-witness adjudicator over those FAILs says 0 need a re-measure,
  85 have a citable record already, 15 need a pointer fixed, 2 have no witness at all
  (`tmp/signed_card_adjudication_v2.txt`).
- NO-WITNESS RULINGS (both root-side, no new measurement invented): V-02's `0.816` is reworded to the
  recorded `0.82` with the gates file cited; V-43's `228.0` — a fresh re-measure was **rejected** because the
  geometry changed since (V-75 bans cross-instrument comparison), so the banner-attested V-32 ledger excerpt is
  promoted as the citable record instead (`tmp/fa42-...` → `pilot/fixtures/fa42_v32_alpha_v1.txt`, next wave).
- BACKLOG REFINEMENT, MEASURED (the human asked why the sidebar says "28 active" when the fleet is idle). The
  number is `docs/stories/README.md`: 52 story rows, 24 Done, 28 not-Done, and the roadmap plugin prints
  `Roadmap 28 active · 24 done` straight from that count. Classified through the plugin's own reader: the legend
  renders `◐21 ◈2 ✕4 ◉1` — and **11 of those 21 "in progress" glyphs are not work**: REEF-04 shipped, REEF-07
  deployed, ROKU-05 soaking, LIB-01/02 local-complete, REL-02/03/04 hardware-gated, LIFE-01 parked by verdict,
  FISH-ART-08/10 decided-and-re-measured. Root cause is two-sided: `statusIcon` falls through to the
  in-progress glyph for any word it does not know, and the hub's machine-readable layer is thin — `python3
  tools/verify_data.py` answers with **empty `stories`, `unblocks` and (not even emitted) `options`** for all
  four open verdicts, so no story row can ever show a ⚑ and the sidebar has no click-to-sign actions. The honest
  ledger: ~10 in progress, 2 verification-soak, 4+2 hardware/portal-gated, 2 blocked-at-source, 2 parked by
  verdict, 6 shipped-but-never-relabeled, 2 active-elsewhere.
- DEPLOY SHELF, MEASURED: staged `tmp/staged_b30e9f01.zip` (v0.25.48) was cut **Dec 3 20:58**; one channel-byte
  commit has landed since (`7af9433`, Dec 4 02:58, `source/diagnostics.brs`). The lateral floor (`fd7442b`) is
  `tools/webgl/fish.js` only, so it does NOT invalidate the zip. TV still runs v0.25.47; deploy remains the
  human's word.
- FLEET/ROSTER: no lanes in flight since PROMO-EYE1. ROKU-03 device `.158` still DEVICE_DOWN since ~20:58
  Dec 7; rearm watcher (pid 1462136, up since 21:55) **expires ~09:55 today** — needs a decision: re-arm, or
  call the soak window dead until the TV is powered.
- next: hub wave (V-71 at-rest paragraph + evidence tuple, V-02 wording + tuple, FA42 ledger record), commit +
  push, then witness WIT-1208J on that tip. `SCH-18` second at-rest fusion visit queued behind the browser slot.
- blocked_by: the human words on **V-72 / V-73 / V-74 / V-75** and the deploy word; ROKU-03 device down.

### 2026-12-08 morning addendum 1 — a correction to my own journal line, the `Waits on` column, and WIT-1208J GREEN
- CORRECTION (mine, measured after the fact): the section above says the v0.25.48 candidate was the Dec 3
  `tmp/staged_b30e9f01.zip`. Wrong artifact — that file's name is the md5 of the DEPLOYED v0.25.47 bytes
  (`8f306fa9…` == the hub's `DEPLOYED_SHA`), so it is an archive of what the television already runs, not a
  candidate. The candidate is `dist/aquarium.zip` (13,535,209 B, sha256 `aadba088…`, built Dec 7 16:21), and a
  per-entry comparison says it matches the current tree on **188 of 188 entries** — no channel byte has moved
  since. So "rebuild v0.25.49" is a no-op today: nothing packages differently until a verdict changes art.
  V-75/V-74 repaint skins and re-film sprites (channel bytes, so they force a bump); V-73 is studio
  post-processing wiring and V-72 is baked coral art (check at the verdict whether the fan cutout ships to
  the channel too).
- WIT-1208J GREEN: `check_all: PASS (48 pass, 0 fail, 0 n/a)` on `0689c177df560e846c2825de4a1f1e342a6012ec`,
  log `tmp/logs/wit-1208j-suite.log`. First dispatch attempt returned only a provider-row refusal (the
  transient josh-desktop class) and re-ran on z13. Brief defect, mine: the NA step grepped uppercase `N/A`
  while the suite prints lowercase `0 n/a` — the child reported the mismatch instead of hiding it.
- ROADMAP SIDEBAR (the human's question: why does it say 28 active when the fleet is idle). Measured answer:
  `Roadmap ${activeAll().length} active` counts every non-Done row, and `statusIcon` drew *any* word it did
  not know as the in-progress dot, so 11 of 28 rows (shipped, deployed, soaking, parked, local-complete) read
  as work. The fix is two-sided and both halves are now in the tree:
  * the story roster carries a `Waits on` column (28 tokens over 52 rows; vocabulary `V-nn / agent / word /
    art / device / soak / closed / —`), authored from this morning's ledger, and
  * `verify_data.py` now exports `stories`, `unblocks` and **`options`** for every open verdict (it emitted
    none, which is why no row could ever show a ⚑ and the sidebar had no sign buttons).
  With those bytes the plugin groups by holder and reads: **⚑ you 6 · ● agent 4 · ✕ waiting 15 (device 8, art
  3, soak 2, word 2) · ▲ closed 3 · ? 0 · done 24** — reconciles 28/28, where the old legend summed to 20.
  Plugin side lives in `~/opencode-plugins/packages/roadmap` (12 tests, `bun test parse.test.ts`).
- HUB: the four open entries carry their story links and the cards' own A/B/C as structured options; regen
  `--check` PASS (102 cards, prose-guard 0 uncovered), plain-language bar PASS (V-75 grade 5.6), number sweep
  0 offenders. Note for the next reader: `verify.html` renders the card's ask, not the options, so adding
  options does NOT change served HTML — the proof is `python3 tools/verify_data.py`, not a grep of the page.

### 2026-12-08 morning addendum 2 — V-75 signed (option B), and the eye law's domain becomes the owed edit
- **V-75 SIGNED 2026-12-08, option B** (queue walk, `question` tool): the eye law's *domain* widens.
  Bright-headed filmed fish stop being judged by contrast ratio — the E1 posture, extended by the
  eye-size finding — and clear by a tank-scale look plus pupil contrast; the ratio bar still binds
  wherever the eye is large enough in the cell for it to be reachable. Recorded by
  `tools/record_verdict.py` (hub + `--check` green), DECISION-LOG appended, APPROVALS row 83 added,
  served hub now reads **3 open sign-offs / 99 history cards** and V-75 appears 0 times on verify.html.
  Why B was the honest ask: the measured gap is arithmetic, not art — +31 luma needed, ~13 delivered by
  a pure-white paint through the same chain — and option A would have invented a facial marking the
  source photo does not have.
- CONSEQUENCE (owed, root-authored brief then a lane): the eye gate's rule text and its domain test —
  a per-species head-luma or projected-eye-radius precondition, not a threshold shave — then a
  re-adjudication of the three bright-headed fish against the widened rule. FISH-ART-08/10 flip from
  `V-75` to `agent` in the story table, which is why the sidebar now reads ⚑ you 4 · ● agent 6 ·
  ✕ waiting 15 · ▲ closed 3 · ? 0 · done 24.
- SIDEBAR, capture route: local loading is impossible (plugins resolve from git/npm specs only — measured
  three ways: config path entry, `~/.config/opencode/plugin/` copy, and a cache copy that turned out to be
  a Nov-28 revision without `parse.ts`). Per the human's word the layout goes to a BRANCH ref and gets
  captured against `github:…#<branch>`, then main fast-forwards. Old bytes proven unaffected by the new
  column: the published plugin rendered `Roadmap 28 active · 24 done` with the `Waits on` column in the tree.

### 2026-12-08 morning addendum 3 — V-73 signed (option A), the sidebar goes public, WIT-1208K green
- **V-73 SIGNED 2026-12-08, option A** (queue walk): ship the fogged-exclusion AO state — exclude the
  transparent backdrop/reef sheets from the AO depth prepass and fog the AO term by view distance.
  Recorded by `tools/record_verdict.py` (hub + `--check` green, DECISION-LOG appended), APPROVALS row 84
  added. Served hub reads **2 open sign-offs / 100 history cards** and V-73 appears 0 times on
  verify.html (grep of served bytes; the zero-match `grep -c` exit 1 is the success case).
  CONSEQUENCE: the seam lane's OWN brief stays the single owner of this edit (brief law (6)) —
  `tmp/gtao-seam-v3-wire-brief.md` moves to PHASE 2: apply, witness the wired page with the committed
  probe, KEEP and commit instead of reverting. No second wiring lane was authored. Studio-only bytes:
  no channel rebuild, so no deploy word is owed by this verdict. REEF-03/REEF-06 flip `V-73` → `agent`.
- **V-75 consequence, scoped from measured bytes (not from the verdict's prose):** widening
  `SUNLIT_HEAD_MAX = 120.8` alone changes nothing for the three failures — the shipped-cell record
  (`pilot/fixtures/v64_paint_transfer_ceiling_v1.txt` fact 4) puts them at head **89.0 / 91.1 / 109.7**,
  all already below that bound. The binding limit is arithmetic from the same record: a white-saturated
  paint survives ~+13 luma through the GLB→cell projection, so ratio 1.35 needs head ≤ 13/0.35 ≈ **37
  luma** — and the brightest human-cleared PASS anchor is 98.5. So the domain edit is a *reachability*
  precondition (measured head luma vs the transfer ceiling), reusing the existing `EYE_OUT_OF_RANGE`
  honesty mechanism (an unrecorded move in or out of the band is a gate FAIL), with the pupil-contrast
  advisory (0.63 ceiling) as the positive check. Brief owed with that arithmetic quoted.
- WIT-1208K: `check_all: PASS (48 pass, 0 fail, 0 n/a)` — terminal line read from
  `tmp/logs/wit-1208k-suite.log` by root; the lane's Step-1 HEAD attestation is its own return.
- ROADMAP SIDEBAR (public now): the plugin's `main` is fast-forwarded and the layout has been looked at
  as a real TUI render, not just as unit output (`scripts/capture-tui.mjs`, four review frames).
  `⚑ you 2 · ● agent 8 · ✕ waiting 15 · ▲ closed 3 · ? 0 · 24 done` — reconciles the 28 not-Done rows
  the old header called "active". Two faults the eye caught and the tests did not: the collapsed Waiting
  hint clipped mid-word at 44 columns, and every row repeated its token inside a section named for it.
  Plugin-repo side: an AGENTS law for the crash class (a `<For>` inside a `<text>` node kills the panel
  silently, no server-log error) and one for the process fault I made — pointing the human's live global
  config at an unreviewed branch ref. The dev loop is the discovery symlink, which needs no config edit.
- SELF-CORRECTION (root-side, same round, caught by reading the instrument): I told the human that
  `pilot/fixtures/gtao_seam_wired_v1.txt` "did not measure wired bytes" because its state-0 line prints
  `prepass-wrapped=False fogPatched=False`. That is wrong, and the probe's own source proves it: `SET_STATE`
  begins `gtao._overrideVisibility = P.orig`, and on a wired page `P.orig` IS the production wrapper, so the
  flag prints False whether or not `main.js` carries the fix. The flag is blind; the numbers are not. The two
  records differ exactly where the fix should move them, on the shipped frame vs AO-off: **+20.617 / +1.656 /
  -5.644** luma unwired (`gtao_horizon_seam_v2.txt`) against **-0.008 / +0.016 / +0.001** with the block
  (`gtao_seam_wired_v1.txt`, cert 1, exit 0, root eye pass). No rename or banner was owed; nothing in the
  hub is mislabeled. The claim had reached a brief, which is why the fix is cheap now: STEP 4's attestation
  was rewritten from that flag to the band delta, the expected `VERDICT` literal was corrected to the FAIL
  text a wired page produces ("the band never had the fault"), and `flag` was decoupled from the verdict.
  Law reinforced: before quoting a probe's literal as a wiring attestation (brief law (11)), read what sets
  it — a flag that reports the probe's own monkeypatch cannot attest the page's source.
### 2026-12-08 morning addendum 4 — V-74 signed (option B), and my own row numbers turned out to be taken
- **V-74 SIGNED 2026-12-08, option B** (queue walk): keep the chromis look, log a named waiver, extend the
  tone gate to all 24 species. Recorded with `tools/record_verdict.py`; served hub reads **1 open sign-off /
  101 history cards** and V-74 is gone from served verify.html. Measured basis (`pilot/fixtures/gate_cov_v1.txt`,
  shipped production sheet vs keyed cutout): chromis robust **2.238** vs 16-species median **1.126**, green-only
  **2.312** (the card's 2.31), **1.996x** the combined median, all 23 others in band; extension median already
  computed at **1.158** over 24. Root eye pass on `shots/GATE-COV/chromis_vs_photo_v1.png` before asking: the
  painted fish is deep teal with yellow fins, the four shipped cruise cells read pale mint with a white-washed
  belly and the scale texture gone — the number and the eye agree, so B is a choice, not an oversight.
- **A FAULT IN MY OWN WAVE, FOUND BEFORE THE HUMAN READ IT:** I numbered today's verdict rows 83 and 84 at
  the top of `docs/APPROVALS.md`, and the 2026-12-07 addenda table below already owns 83-86 (rest-step,
  far-fan, GTAO-open, tone-gate). Two rows therefore carried the same number twice in the human's decision
  list. Renumbered 87 (V-75) / 88 (V-73) with V-74 as 89, the collision list now prints NONE over 88 rows,
  and the Dec 7 GTAO publish row's headline was flipped from `OPEN` to `SIGNED 2026-12-08 = A` so the table
  stops asserting a word that has arrived. Law reinforced: take the next row number by grepping the WHOLE
  file (`grep -c "^| N |" docs/APPROVALS.md`), never by reading the table's first row — the file is two
  tables, and the newest number is not at the top.
- CONSEQUENCE, briefed not yet dispatched (the pilot edit is a watched-tree write): wire
  `pilot/gate_coverage_probe.py` over all 24 species with the chromis waiver in a named, md5-keyed registry
  (the waiver law: keyed to source skin bytes, never a filename), and make it a suite stage so the fleet
  cannot regress unnoticed. `gate_coverage_probe.py` has no `--record`: it prints, so the record is a redirect.
- SIDEBAR after this verdict: **⚑ you 1 · ● agent 9 · ✕ waiting 15 · ▲ closed 3 · ? 0 · done 24** (28/28).
- OPEN VERDICTS REMAIN: **V-72** (far sea fans as crossed cutouts) — the last human word of the walk.
- **V-73 PROMOTED INTO SHIPPED BYTES (lane GTAO-PHASE2, z13 browser, rc 0, cert CLEAN).** The 25-line block
  landed after the unique `composer.addPass(gtao);` line in `tools/webgl/main.js` (diff 25+/0-, SYNTAX_OK) and
  was KEPT this time — phase 2 of the seam lane's own brief, which stayed the single owner of the edit. Fresh
  record `pilot/fixtures/gtao_seam_shipped_wired_v1.txt`: every seam band's shipped frame sits within **0.022
  luma** of the same run's AO-off partner, the four far-clip shelves read *identical* to reference (0.926 /
  0.617 / 0.043 / 0.213), foreground coral AO holds **3.060** against the **1.5** living-AO floor, page loads 1.
  The probe's own VERDICT prints FAIL with "the band never had the fault" — on a wired page that is the success
  signal, and the brief now says so in words because the flag and the verdict are both blind here.
  Root eye pass on both wired `0_shipped` frames before committing: smooth far/water junction at both cameras,
  no shelf in either side opening, corals seated. The 16.7-luma step at the surface camera is a boulder's
  silhouette edge (identical with AO off) — geometry, not a seam. Studio bytes only: no channel art moved, so
  no version bump and no deploy word from this. Lane measured `1c92ee2`; `main.js` is byte-identical at the
  tip this wave lands on, so the subject is the tree it names.
### 2026-12-08 midday addendum 1 — repo synced to remote, WIT-1208L green, and two brief defects caught by re-measuring my own lane

- **REPO SYNCED + THE SIGNED FIX IS ON THE REMOTE.** `origin/main` == local `main` == `a0c9870`, tree clean,
  `live/B` fully contained in `main` (nothing to publish from slot B). Verified against the live remote with
  `git ls-remote`, not just the local remote-tracking ref. The wave that was missing was the V-73 promotion
  itself: the 25-line fogged-exclusion AO block in `tools/webgl/main.js` + `pilot/fixtures/gtao_seam_shipped_wired_v1.txt`.
- **WIT-1208L GREEN: `check_all: PASS (48 pass, 0 fail, 0 n/a)`** on `a0c9870`, read back from
  `tmp/logs/wit-1208l-suite.log` by root (48 `[...]` stage lines, `python=.../.venv/bin/python`, no FAIL or
  traceback). So the promoted GTAO bytes are suite-witnessed. Lane ran on `josh-desktop/qwen4-35b-a3b-compact`.
- **MY OWN FALSE BOARD RECORD, caught before it aged:** I wrote a BOARD row saying the V-72-D attribution lane
  was "IN FLIGHT" when I had only written its brief — no process ran and its logs did not exist. Corrected the
  row to `BRIEFED, NOT YET DISPATCHED` and dispatched it after the push. Law reinforced: a BOARD row states what
  the tree proves (a pid, a log file), never what the author intends to do next.
- **TWO BRIEF DEFECTS FOUND BY RUNNING THE BRIEF'S OWN COMMANDS** (brief-lint law (1), against a lane I had
  already advertised): (a) `pixel_attribution.py --list` exits with `error: the following arguments are required:
  --box` — `--box` is `required=True` and `--list` returns only after the page boots, so the step as written
  could never print the group table; (b) neither `pixel_attribution.py` nor `reef_screen_density.py` waits for
  reef arrival (both wait only for `__fleet.length > 0` + 10 s), so a fan still loading is silently
  un-attributable. Root ran the corrected command: camera prints `[-0.0, 0.35, 26]` and the group table arrives
  complete (`corals_kit 809, reefFans 38, scan_fan_coral 28, scan_rock 52, rocks 156, fish 36`), which is now the
  lane's attestation literal — with the camera line as the `--view` check and non-zero `reefFans`/
  `scan_fan_coral` as the arrival check.
- **QUEUE PATTERN REUSED:** the witness brief opened with a Step-0 `pgrep` gate (bracketed patterns, 45×60 s
  ceiling) so the suite queued *inside* the waiting lane instead of the round parking on it.
- **STILL OWED (unblocked by these verdicts, queued behind the browser lane because both edit `pilot/`, a
  watched path):** the V-75 consequence brief (eye-law *reachability* precondition, bounded by the measured
  ~+13-luma GLB→cell transfer ceiling) and the V-74 consequence lane (tone gate over all 24 species with the
  md5-keyed chromis waiver).

### 2026-12-08 midday addendum 2 — V-72's object is named, and a tracked fixture's numbers were a mis-cut frame
- **V-72-D ATTRIBUTION (lane V72-D, z13 browser, head a0c9870): the crossed-panel object in the low-sand frame
  is NOT a far cutout.** Hide-one-group-at-a-time inside x[360,470) y[660,780): the crossed-cutout group
  `reefFans` (19 objects on screen, 2,102 frame px) moves **0 px** — it is not in the box at all. The
  concentrated owner is **`scan_fan_coral`**: 1,174 of that group's **4,095** whole-frame px (28.7%) sit inside
  the 13,200-px box, vs corals_kit 1,647/76,587 (2.2%) and rocks 1,572/30,478 (5.2%), which are scattered
  backdrop. So the object is one of the full scans the V-72 far-fan route deliberately left alone — the original
  V-66 stippling fault at a fan V-72 never touched. Fixed-up density census from the SAME camera names the
  instances: four `FanCoralSkin` rows at **71,998 triangles** each, dist 39.2/43.0/56.2/57.0, projecting
  136x118 / 91x89 / 65x66 / 54x67 px at **4.5 / 8.9 / 16.9 / 19.9 tri/px2**, LOD 0 — i.e. the same over-density
  class (V-72's own card prices the converted fans at 22 tri/px2) at mid distance. V-72 goes back to the human
  with that framing; the A/B/C may not be about the thing that made them choose D.
- **DENS-FIX-1: `pilot/reef_screen_density.py` has NEVER printed its report.** Both human-report print paths
  indexed `r["family"]`, but the JS row builder emits `label, kind, dist, meshes, tris, world, lod_levels` —
  `family` is only a JS function name at line 54. Any run with >=1 row died `KeyError: 'family'` (the lane hit
  it honestly and reported a hard-stop rather than dressing it up). Fixed to `r["label"]` at lines 172/182,
  rc 0, the census now prints (58 of 103 on-screen families over 8 tri/px2). **SUITE BLIND SPOT (law owed):**
  this file is a `check_all` stage and the suite stayed green through the whole period, because `--suite`
  prints JSON and returns 0 on *any* failure — a report-only stage that swallows its errors cannot witness
  its own print path. A green suite over a stage that catches everything is not evidence about that stage.
- **TRACKED EVIDENCE FAULT: `pilot/fixtures/v64_paint_transfer_ceiling_v1.txt` fact 4 measured a MIS-CUT frame.**
  The gate's only splitter (`eye_readability_probe.load_cell` → `split_cells`, CELLS = 5, the turn2 contract) was
  applied to `images/fish/*_r.png`, which are `runtime_frames()` = **12** cells (1320 px / 12 = 110 — the same
  law `bake_contract.expected_cell` enforces), and reported as "production 6-cell sheets ... the gate's own
  measure_cell". On a 12-cell sheet the 5-way slice at index 4 spans swim cells ~10-12, so the "eye" is a
  head-sized blob: disc r **79 px** (garibaldi) and **28 px** (mandarin); divided by the probe's own 6x scale
  those are **13.17** and **4.67** — exactly the "eye r 13.2 / 4.7" in the fixture and in the V-75 card prose.
  New instrument `pilot/eye_regime_pair.py` reproduces the mis-cut per species and prints the two real regimes
  beside it; its garibaldi MISCUT line reads `head=89.0 ratio=0.953 disc_r=79 native=13.17 -> REPRODUCES YES`.
  Consequence, stated plainly: the "paint route is measured to a structural ceiling, three fish can never meet
  the law" reading does NOT survive — on the gate's own head-on cell garibaldi is a **1.334** near-miss (the
  same 1.334 the V-75 law text names), and the swim-sheet readings are not a valid regime for a head-on law
  at all (every swim frame is broadside). V-75 = B stands on the look, not on these numbers; the hub card's
  evidence gets a dated correction, not a silent edit. Fleet-wide record owed: `eye_regime_pair_v1.txt`.
- LANES: `V72-D` (z13, attribution, returned hard-stop+data), `DENS-FIX-1` (z13, fix + census), both model
  ids recorded per fleet law. Nothing deployed; studio/fish bytes unchanged by this addendum.

### 2026-12-08 afternoon addendum 1 — the corrected eye law: the gate binds on ARC, and the ratio never gated it

- **FLEET RECORD LANDED** (lane EYE-REGIME-1, `josh-desktop`, head moved mid-lane so the child flagged it and
  root re-verified the bytes: record `pilot/fixtures/eye_regime_pair_v1.txt`, 127 lines, `EYE REGIME PAIR DONE`,
  3/3 `REPRODUCES YES`, garibaldi turn2 ratio 1.334). `SUMMARY: 22 species | TURN2 head-on PASS on 8 | SWIM has
  >=1 PASS cell on 7`; verdict split over the head-on cell: **8 PASS / 5 FAIL / 8 OUT-OF-RANGE**, plus
  `green_chromis` NO_LEGAL_SPOT.
- **THE DISCRIMINATOR IS THE RING ARC, NOT THE CONTRAST RATIO** (parsed from the record: every one of the 8 PASS
  rows has arc >= 0.35; 9 of the 13 non-PASS rows fail with arc below it). Meanwhile **three human-cleared PASS
  fish break the ratio law** — raccoon_butterfly 0.949, moorish_idol 1.021, saddle_wrasse 1.115, all under
  `RING_HEAD_MIN = 1.35` — so the ratio is demonstrably NOT a necessary condition in practice, while the
  registered FAIL garibaldi misses that same bar by 0.016. Read with the corrected radii (every head-on disc in
  the fleet is 3-8 sheet px = **0.5-1.33 native px**), the "structurally unreachable ratio" story is dead twice
  over: the term is scale-blind AND it does not gate.
- **THE 8 HELD SPECIES SPLIT**: 3 of them (convict_tang 0.37, hawaiian_sergeant 0.35, humuhumu 0.375) MEET the
  shape law and are held only by `SUNLIT_HEAD_MAX`; 5 fail the arc term under a sunlit head, where arc detection
  is itself unproven. And `stripebelly_puffer` now has an exact, actionable fault name — "fused band (eye row
  lacks bright gap)" — not a contrast ceiling.
- **CONSEQUENCE**: the fleet-wide scope of V-75 = B is a new question with new evidence, so it becomes a
  numbered VERIFY item (V-76), not a silent gate edit. Nothing in this addendum changes a gate constant.
- WIT-1208M **hard-stopped correctly with `ATTENTION HEAD_MOVED`**: it queued behind the sweep while root pushed
  `fd3ff91` and `4cc00d3`, so it refused to witness bytes it never named. Attestation law (8) earning its keep.

### 2026-12-08 / 2026-12-09 — BOARD hygiene sweep (swarm MA-69, no new claims)

- Tip base `615e8ea` (`origin/main`). Coord-only: closed/annotated stale IN FLIGHT / awaits-word rows whose own END annotations already finished the work (law: read rows to END). Left soak re-arm `[~]` alone; left GitHub #26 alone; no deploy; no new claims.
- Rows touched: V-72-D BRIEFED→CLOSED (object named `fd3ff91`, V-72 SIGNED E); V-73/V-74 awaits-word bullets WORD ARRIVED; V-64/65 RE-BAKE IN FLIGHT→`[x]` CLOSED; V-64 SKIN PAINT IN FLIGHT→`[x]` CLOSED (V-75 B + V-73 A already signed); WITNESS PASS awaits-word CLOSED; GTAO IN-FLIGHT probe CLOSED; EYE ART RE-LOOK + SIGNED-VERDICT AUDIT `[~]`→`[x]`.
- `stalled_lane_check.py`: 0 in flight after sweep. Journal line for landing-day handoff gate.

### 2026-12-09 — cloud-root round: main sync, V-76 signed = A, suite red→fixed (A duty)

- Main synced `f491856`→`815c985` (96 commits incl. the public-readiness wave); both dirty lanes
  reapplied via stash/pop; hub regenerated (V-76 entry live, prose-guard clean).
- V-71 school birth spacing: diagnosed at source (`fish.js:441` deterministic 0.95 BL line,
  `fish.js:442` ±3.5u view-plane-blind window); fix spec sim-proven before any tracked edit
  (`tmp/v71/birth_disc_sim{,_b2}.py`: 3D NN 1.07-1.08 BL, projected 3.77-3.79 fw, 100% zero-fused;
  first variant falsified the 3D half, B2 closed it). Sim demoted impact: births rarely fuse today
  (93.5-99% zero-fused seeds); steering drift is the other half, unmeasured. Human word B: HOLD.
- V-76 SIGNED 2026-12-09 = **A (ring shape rules)** via `tools/record_verdict.py` — hub + `--check`
  green, **0 open sign-offs**; per-rung digest + discriminating-cells panel on the card
  (`v76_rung_digest_v1.txt`, `v76_options_panel_v1.png`); APPROVALS row 93 + DECISION-LOG entry.
- Suite witness WIT-1209 RED 95/3 → adjudicated: manifest staleness GENUINE (rename commit's emit,
  fixed, stage green); roku03-soak-hygiene + beh01 ENVIRONMENT (ROKU_IP added to box-local
  `~/.config/roku_env.sh`, repo stays scrubbed); beh01 selftest gate fixed (+3/-1, offline selftest,
  live stays fail-closed). Re-witness on the post-push tip follows this wave.
- Fleet laws (AGENTS.md): cloud-root regime recorded (strixite stands down root→child slot #3,
  certified by micro-probe); idle-slot backfill law added (human nudge ×2 measured).
- Stories updated to measured state: FISH-ART-10 arc (paint executed → ceiling → V-75 B → V-76),
  REL-01 public-readiness evidence, REL-07 live routes, ROKU-05 soak on `.158`.
- Roku Store release wave 2026-12-09 (root cloud session, Windows box): channel 902033
  "Melly's Aquarium" created + dressed (listing, poster v2 Fraunces/Montserrat, 5 graded
  screenshots); Static Analysis 0 ERRORS / 1 warning (channel-type, immutable portal attr);
  `tools/roku_packager.py` added (install→sign→verify, runbook §5); origin/main merged into
  release line locally (2f350f4, zero conflicts; suite 94/4, 4 environmental/standalone-green);
  PUSH OF MERGE COMMIT awaits human word (non-ff push = human decision per git law).
- Store wave 2 (2026-12-09, root cloud session on the Windows box): repo flipped
  PUBLIC (history secret-scanned clean first: 0 real-secret hits across 1,399
  commits — the 16 grep hits were documented variable names/placeholders). This
  makes the submitted Privacy/Terms URLs valid for Roku review AND hosts the
  LIB-01 CDN bundle on an orphan `cdn` branch (raw + jsdelivr, anon 200 verified).
  GitHub Actions pipeline live: `ci.yml` (cloud gates, first run green) +
  `release-device.yml` (dispatch-only, self-hosted runner `josh-desktop-roku`,
  secrets resolved locally — none in GitHub).
- **DEPLOY v0.25.48 WITNESSED 2026-12-09 ~11:35 MST** (human word "deploy 48"): install ok,
  identity MATCH (md5 aedf2b5f, 13,535,209 B), runtime LIVE fps 30.8, 24 fish, stats advancing,
  zero errors (`tmp/logs/deploy48-witness.log`, VERIFY OK [PRODUCTION]). Two config gaps measured
  and fixed in box-local `roku_env.sh` on the way: `ROKU_IP` (suite stages fail-closed without
  it) and the deploy-guard identity `ROKU_MODEL`/`ROKU_FRIENDLY_NAME` (matches_target_device
  fails closed for EVERY device without them — "not on the LAN" while the device answered).
  Device had been off (USB-powered by the LG TV); watcher `tmp/logs/deploy48-watch.log`.
  Soak re-arm on the new bytes = open offer.
- Recorder defect found by slot C 2026-12-09 night: the WIP lazy-IP edit in
  `tools/sim/roku03_soak_recorder.py` (uncommitted) crashes on INITIAL connect
  timeout — `sock` is None at the line ~337 `sock.close()` cleanup
  (AttributeError), killing the recorder when the device is off at launch.
  C did not touch the file (fleet WIP); flagging for the owner. C's soak covered
  14:09→21:41 clean (400 LIVE, 0 errors, day/sunset/dusk/night, memLevel normal)
  and a re-arm watcher now restarts the recorder when the TV returns.
- **QUEUE WALK 2026-12-10 (root, three decisions) + three lanes dispatched.**
  Walk items: (1) FLAME ANGEL TAIL (APPROVALS 97) = RUNTIME LIFT funded — tonight's
  measure (tmp/v77/fa_tail_v1.txt) priced every paint road dead (striation transfer
  24.4/29.5 px/px vs the 22 ceiling; tint stage erases the sheet win in-tank, -14.0 val);
  lane FA-LIFT-1 (strixite) builds the scoped fan-region lift in source/fish_catalog.brs,
  sim-verified, no package/deploy. (2) DEPLOY = AFTER LANES LAND, one bundle (rename +
  promoted bytes); CORRECTION: v0.25.48 was already deployed+witnessed 2026-12-09 ~11:35
  MST (this journal's own entry below) — docs/CURRENT-STATE.md's "TV keeps v0.25.47"
  snapshot is STALE as of this line. (3) Docs wave committed (APPROVALS 101/102 +
  stories README). Lanes: FM02-P1 (z13, bank-promote plan + achilles pilot, live),
  BAKE03-C1 (strixite, PASS — RULE_POSTVERDICT 3,019.9 MiB / 5,807 files now deletable-in-
  principle post-verdicts; deletion NOT yet authorized), FA-LIFT-1 (strixite, live).
  REEF-09 near-fan conversion trial (root-owned detached, PID 224625) in phase 2 —
  candidate edit live in tools/webgl/reef.js, hands off until it returns. josh-desktop
  slot DOWN (:8081 000); z13 + strixite probed live this round. Suite witness on tip
  queues behind the trial + candidate resolution.
- **REEF-09 NEAR-FAN TRIAL R1 = FAILED CLEAN, REVERTED (2026-12-10 ~00:15).** Phase 1 valid
  (before frames, shadow control, drift 0, cert CLEAN); phase 2 died on
  `Page.evaluate: Execution context was destroyed ... navigation` — the known reload-hazard
  signature — and the silhouettes read KeyError'd. The lane's own finally-step reverted
  tools/webgl/reef.js and verified the revert (tree clean). R2 (hardened phase-2 reload
  certificate, brief tmp/reef09-r2-brief.md) queues behind FM02-P1 for the .49 browser.
  Evidence: tmp/v77/reef09_near_trial.log + .json.
- **BEH01-DIAG-FORMAT RED AT HEAD — PRE-EXISTING, CONVICTED 2026-12-10 ~00:40 (root
  adjudication of capped lane FA-LIFT-1).** `source/diagnostics.brs:150` reads
  `ctx.genMemLow`, initialized only in the production ctx (`main.brs:2241`); the sim
  harness ctx in `tools/sim/beh01_activity_law.py` (b01MakeCtx) never got the field.
  Origin commit `414e37c` (2026-12-09, "add memory monitoring") — landed AFTER the last
  full suite witness (WIT-1208H), so 48/48 never saw it; C's 12-09 QUICK "95/98 sandbox"
  did not exercise it either. A/B: pristine HEAD and the FA-LIFT-1 edited tree fail
  IDENTICALLY (rc=1, 15 LAW PASS, only DIAG-FORMAT red) — the lane's edit is exonerated.
  ROOT FAULT (brief-lint law): my FA-LIFT-1 brief quoted a "GREEN baseline" that was
  never verified — the check ran through `| head -5`, so `rc=0` was head's exit code,
  not the sim's. Measured-baseline file for all future FA-lift lanes:
  tmp/fa_lift1_check/sim_edited_rerun.txt.
  Fix lane (BEH01-DIAG): b01MakeCtx gains `genMemLow: 0`; sim must return to its
  12-08-witnessed all-PASS state; the file is suite-read, so the fix rides the next
  suite witness.
- **FA-LIFT SHIPPED TO BUNDLE CANDIDATE (2026-12-10 ~01:00).** FA-LIFT-1 built the lift
  (fanLift 1.184 flame-angel-only + liftedSheetColor, post-tint compose, &HFF clamp;
  realized ceiling +6.1/+12.2 val — rest of the -14 is bake-time art); FA-LIFT-2 wired
  the two call sites (main.brs:309, fish_behavior.brs:2239). Probe rc=0 (scope + clamp
  proven); BEH01 sim failure set byte-identical to baseline (15 PASS, NEG-CONTROLS
  10/10 — flame-angel-only scoping holds). Orchestrator code review: APPROVED, rides
  the APPROVALS-102 post-lanes bundle; device witness owed at deploy. CENSUS NOTE:
  z13 row fault measured 2026-12-10 — endpoint rejects image inputs (no mmproj);
  z13 lanes are TEXT-ONLY until the serving stack gains vision.
- **BEH01-DIAG LANDED + ROOT-VERIFIED (2026-12-10 ~00:35).** One-line fix:
  b01MakeCtx gains `genMemLow: 0` (tools/sim/beh01_activity_law.py:265, mirroring
  main.brs:2244). Sim now rc=0, `BEH01_ACTIVITY_LAW PASS (13 pass, 0 fail,
  natural=True)`, DIAG-FORMAT green (all 9 tokens in real logDiagnostics()), 0 LAW
  FAIL lines — re-verified root-side, not just claimed. Lane's expected-literal
  deviation (grep -c LAW PASS = 14 vs brief's guessed 16) explained by the baseline
  file's duplicated gate lines; substantive criteria all met. The suite's beh01 stage
  is expected green again at the next witness. REEF09-R2 (hardened near-fan trial)
  dispatched to strixite with the browser-free marker; browser held only by R2.
- **FM02 PILOT_OK, FLEET BAKE HELD FOR CONTRACT (2026-12-10 ~01:45).** P1R answered
  all three blocking numbers: 11 cells is CORRECT (posture sheet = one cell per
  filmed pose; the brief's "12 poses" was a root brief-line fault, law-12 class);
  pilot cell 110x62 == shipped swim cell exactly (ratio 1.000); fit_cap 0.7292 =
  posture union taller than the 110x62 box at swim scale (shipped swim needed no
  cap by union-crop construction). fish_gate rc=0 on shipped bytes. BUT the plan-
  gate law holds the fleet bake: the story (fish-motion.md FISH-MOVE-02) shows the
  runtime consumes banked art through specific turn2/posture indexing, VERIFY-18
  dropped ±16 (keep ±31), and an 11-cell sheet the runtime can't index is a whole-
  fleet waste. Lane FM02-P2 (z13, read-only) derives the consumer contract
  (sheet file, cell indices, count, dims) and returns CONTRACT_OK or CONTRACT_GAP.
- **FM02 CONTRACT_GAP CONVICTED, ORCHESTRATOR RULING RECORDED (2026-12-10 ~02:00).**
  P2's evidence: the runtime has NO bank consumer (one grep hit, a comment); the A/B
  panel's "shipped banked cell" was the max-lean YAW cell (lean -87.9°) — the sliver
  complaint lives in the 5-cell turn2 sheet; an 11-cell sheet is unindexable
  (main.brs:1043 hardcodes /5). Row-98's promote word therefore REQUIRES a runtime
  bank consumer (option a) — approved as the delivery mechanism, squarely inside the
  FISH-MOVE-02 story's remaining scope. Plan-first lane FM02-RT1 (z13) returns the
  consumer design (sheet format, load path, trigger, hysteresis, sim-law rungs,
  bake+promote sequence); build lane follows plan review. Record:
  tmp/fm02/fm02_contract_v1.md.
- **BANK-CONSUMER PLAN REVIEWED, RULINGS RECORDED, BUILD LANE OUT (2026-12-10 ~02:15).**
  RT1 plan tmp/fm02/fm02_bank_consumer_plan_v1.md: dedicated 2-cell bank_<stem>_{r,l}.png
  pair + bankArtFor (/2 law, turn2ArtFor untouched) + FM09-BANK sim rung (5 laws).
  Orchestrator rulings: R1 exclusive ownership (pyaw/pitch release while banked);
  R2 all 10 JOBS species, 6 V-18 PASS sequenced first for the eye pass; R3 thresholds
  28/20deg + 0.2s dwell as PROPOSALS (restrained = human eye at bundle); R4 separate
  ctx.bankKiB + dropArtSet; R5 level<->±31 jump approved (panel pick was ±31).
  Lane FM02-RT2 (z13) builds runtime + sim laws; bake/gates lane follows. RT3's
  "restrained" threshold eye-verdict joins the bundle-time walk list.
- **BANK CONSUMER .brs LANDED UNVERIFIED, COMPLETION LANE OUT (2026-12-10 ~02:35).**
  FM02-RT2 (step-capped) completed all 11 .brs edits per plan: bankArtFor (main.brs:1072,
  /2 cell law), bankPose (fish_behavior.brs:1172, 28/20deg + 0.2s dwell, R1 pyaw/pitch
  release, flip-exit + interrupt releases), draw branch, call site, ctx.bankKiB budget +
  dropArtSet eviction. Adjudicated live edits are exactly the planned files. Remaining
  (sim laws FM09-BANK + baseline/wired runs + beh01) went to lane FM02-RT2B (z13) with
  a negative-control teeth requirement. Note: tools/webgl/reef.js dirty again = REEF09-R2
  phase-2 candidate, trial-owned.
- **REEF09-R2 TRIAL_DONE ok=True — NEAR CONVERSION AS-WRITTEN = DELETION (2026-12-10 ~03:00).**
  Evidence pass (root, both raw frames in tmp/v77/): the candidate cutout renders 6x5 px;
  the after frame shows EMPTY SAND where the near fan stood. Root cause (file-verified):
  fan_far_card.glb is ~36x undersized vs the scan proxy (reef.js:177's "already sized"
  claim is false; planes ~0.07 world-u tall vs scan-normalized 2.6). The shipped six
  far/mid cards are specks too (~27 px2 vs the scan's ~16,071 at mid) — the card regime
  passed a DENSITY contract, never a VISUAL-SIZE contract. PENDING HUMAN WORD (row 100
  follow-on): rebuild the card at scan-proxy size and re-trial, or near stays scan.
  Instrument hardening landed in the trial script: serve.py reload-script strip (harness
  tag) + cert gates + TRIAL_DONE in finally. Coordination note: transient watched-tree
  writes (bus bumps #1520/#1522, no surviving file) killed/reloaded browser lanes twice
  tonight — the strip is now the measured defense; consider promoting it to the probe
  law.
- **WIT-1210A PASS (2026-12-10 ~01:50): 6/6 frames, 0 blank, no console errors, luma
  132.8-137.4, layout 13d70f93c226, 18 fish / 8 species.** Root eye pass on tv-16x9 +
  reef-wall: school fish each distinct (lateral floor holding — no fused mass), achilles
  pair distinct, violet ceiling at the signed hue, no seam line, no in-frame sheet
  edges, corals seated. Witness list stays green on the current studio bytes.
- **FM02-RT2B STEP-CAPPED WITH PRECISE HANDOFF; RT2C FINISHING (2026-12-10 ~02:20).**
  Landed in tools/sim/fish_motion_laws.py: FM09-BANK law section (6 sub-laws 11a-11f),
  BANK_MUTATIONS (sign x2, chatter, bound x2) + per-mutation sibling zips, docstring.
  Remaining slice (main() wiring + wired run + beh01 + report) went to lane FM02-RT2C
  (z13). Deviation noted: chatter mutant prints 4 changes vs shipped 2 (hand-traced;
  teeth preserved). fmMakeFish gained smoothVy:invalid beyond brief — cosmetic, kept.
- **FM09-BANK LAWS GREEN; BEH02-BANK FIX LANE OUT (2026-12-10 ~02:30).** RT2C wired the
  mutations: fish_motion_laws rc=0, 13 pass 0 fail, FM09-BANK line verbatim-green, 3 NC
  lines all with teeth, 12-law diff CLEAN vs baseline. beh01 then exposed the NEXT ctx
  omission: b01MakeCtx lacks bankArt/bankKiB (main.brs:368 Type Mismatch) — same class
  as genMemLow. Lane BEH02-BANK (strixite) mirrors main.brs:2288 into the harness ctx.
  Pattern named: EVERY production ctx field addition must be mirrored to both harness
  ctx builders (beh01 + fish_motion) — worth a sim-file header note in a future wave.
- **BANK CONSUMER CODE-REVIEW APPROVED; RT3 BAKE OUT (2026-12-10 ~02:45).** Root review of
  the full .brs diff: bankPose mirrors pyaw's off-axis evidence with the plan's gates
  (28/20deg, headingTurn, 0.35c speed, resting, bucket0), R1 releases pyaw+pitch with
  frame hand-back, four release paths, dwell-gated cell changes by smoothVy sign; draw
  branch keeps gait running (no frozen card); bankArtFor mirrors turn2ArtFor's lazy +
  charging laws. Cosmetic debt: comments say "climb/dive cells" for what is bank ±31 —
  polish wave. Both sims green (13/13 each). RT3 (z13) bakes the 6 V-18 species to
  candidates in out/fm02_bank/ (no promotion).
- **RT3 BAKE PASS, EVIDENCE PASS APPROVED ALL 6, RT4 PROMOTION OUT (2026-12-10 ~03:00).**
  6/6 species baked (62.4 s total) + sliced 12/12 to 2-cell bank sheets; sign order
  (hardbank_a=+31=cell0 LEFT, hardbank_b=-31=cell1 RIGHT) verified against BOTH
  source sites (main.brs:1093, fish_behavior.brs:1224-1228, pitchbank_film.py:33).
  WARN table (fit_cap/tone): yellow_tang .942/.978 clean; parrotfish .663/.955;
  spotfin .860/1.043; moorish_idol .802/.989; raccoon_butterfly .918/.938;
  hawaiian_sergeant .729/.953. Root eye pass on yellow (clean), parrotfish (small
  but complete/healthy), hawaiian_sergeant (45px native cell, species-small):
  all 6 promote-able; WARNs ride the record. Brief-literal correction: cell dims
  are per-species (100-150 x 45-117), never 110x62 — runtime adapts (fw=width/2).
  RT4 (strixite) promotes the 12 files + fish_gate + legend --write + sim no-reg;
  manifest parity debt (vs turn2_ registration) reported, not edited.
- **RT4 PROMOTED 12 BANK SHEETS; GATE CLASS GAP NAMED; RT5 OUT (2026-12-10 ~03:20).**
  6 species x2 now in images/fish/bank_* (8555-27293 B each); legend_gate rc=0 (48
  roster sheets re-attested, hashes unchanged — bank sidecars are roster-out-of-scope
  BY DESIGN per fleet_legend_sheets.stems(); turn2 likewise lives outside the roster).
  fish_gate rc=2 with a single attributed root cause: NO BANK-SHEET CLASS in the gates
  — ship stage flags the 12 files as not-in-zip (true-but-gated, package word is
  row 102) AND as DEAD ART (detector is catalog-only; the art is live via bankArtFor
  name convention, main.brs:1072-1084); sholes cannot divide a 2-cell still by the
  12-cell law (200x45). All 6 bank species PASS the tone/pigment stages. Sims stayed
  green (13/13 each). Side effects handled root-side: legend_attestation
  legend_artifact nulling REVERTED (PNG still present in shots/, roster hashes
  unchanged); RT3 WARN table persisted here: fit_cap/tone — yellow_tang .942/.978
  (clean), parrotfish .663/.955, spotfin .860/1.043, moorish_idol .802/.989,
  raccoon_butterfly .918/.938, hawaiian_sergeant .729/.953. MANIFEST DEBT (owed,
  gated promotion-table step): fish_manifest.json has 88 turn2_ entries, ZERO bank
  entries — the 12 bank files need the same treatment at package time. Lane RT5
  (z13) teaches ship+sholes the bank-sheet class following the stages' own turn2
  precedent.
- **RT5 PASS — fish_gate ALL GREEN, BANK CLASS LANDED (2026-12-10 ~03:30).** ship
  counts bank_* catalog-owned via the bankArtFor /2 convention (dead-art=0; not-in-zip
  stays report-only per row 102); sholes skips bank_* as 2-cell stills, mirroring the
  stages' own turn2 precedent exactly. Legend current (48 roster sheets). Interpreter
  trap self-caught by the lane (python3 lacks PIL -> .venv re-run, rc=0). Deferred
  debt named: art_gate needs an n=2 branch when bank sheets enter the zip (package
  word). WIT-SUITE-1210 (z13) now witnesses the whole uncommitted wave end-to-end;
  the commit+push word is the only gate after it.
- **WIT-SUITE-1210: SUITE_RED 4/100, ALL WAVE-OWNED (2026-12-10 ~03:45).** The suite
  caught what individual greens could not: the 12 bank sheets are (1) counted as cruise
  sheets by fish_photo_fidelity's selftest (30 != 24), (2) held to the swim 12-cell law
  by manifest_check (bank_hawaiian_sergeant 200px), (3)+(4) uncredited in provenance
  (12 errors, also inside rc-preflight). Brief defect recorded (law 12): the --suite
  flag no longer exists; quick mode prints a table, 100 stages in 13 s. None of the
  four is a protected debt. Commit word CORRECTLY NOT asked over this red. Lane
  FM02-RT6 (z13) classes the three stages + credits the family, then re-witnesses.
- **WAVE WITNESS-GREEN: check_all PASS 100/100 (2026-12-10 ~04:00).** RT6 closed the
  four promotion debts: bank class in fish_photo_fidelity.cruise_stems (turn2-style
  exclusion), manifest_build (bank sheets excluded from sheet_stems + held to their
  OWN 2-cell law, w%2==0 h>0; manifest JSON registration stays package-time debt per
  row 102), provenance_audit parse_fish_stem (bank_ prefix strip; one family CREDITS
  entry, 12 files, full chain, Project-AI). Suite re-witness: PASS 100 pass 0 fail.
  The wave (FA-lift + bank consumer + FM09-BANK laws + harness ctx fixes + 12 bank
  sheets + gate/class/provenance completions + docs) is COMMIT-READY. Awaiting the
  human commit+push word; bundle (row 102) still awaits the REEF-09 near-fan word and
  the bank-restrained eye-verdict.
- **WAVE RE-WITNESSED + PUSHED AFTER 12-DAY PARK (2026-12-22):** the Dec-10 bank+lift wave
  sat uncommitted untouched; quick suite re-run on the same bytes before committing.
- **DEPENDABOT LANDING DAY 2026-12-16 (recorded retroactively 2026-12-22):** 3 commits
  on 2026-12-16 (#105 upload-artifact 4->7, #106 checkout 4->7, #107 setup-python 5->7)
  touched .github/workflows ONLY — dependabot bumps pushed to main with no journal
  line, which convicted coord-handoff when today's rebase pulled them into A's history.
  Zero source/art/coord bytes changed by those commits.
- **BANK+LIFT WAVE PUSHED + WAVE 2 DISPATCHED (2026-12-22):** commit `1297be2` + `c045f8d`
  on main, quick suite 100/100 PASS on `c045f8d`. Strix orchestrator mode active.
  Wave 2: read-only scout (unblocked story backlog + bank packaging n=2/manifest path
  + reload-strip home) + disjoint hygiene worker (gitignore out/, manifest comment
  typo, bank comment wording; suite 100/100 required).
- **WAVE 2 SCOUT CORRECTIONS + PACKAGING SLICE OUT (2026-12-22):** scout 1 returned three
  stale backlog items (bank bake+promotion ALREADY DONE; FA paint lever already dead/lift
  shipped; GTAO V-73 already wired in main.js:73+ with gtao_seam_shipped_wired_v1.txt).
  Verified real unblocked lanes: FLEET-01 tone-gate wiring (APPROVALS 89, V-74 B signed,
  owed; scout 2 mapping) and bank package-readiness (package.py:558 + art_gate n=2 at
  zip_verify_art.py:110). Two disjoint workers live with flock-serialized suite runs.
- **FLEET-01 / V-74 B ALREADY LANDED — DO NOT RE-BRIEF (2026-12-22):** APPROVALS row 89's
  owed "wire gate_coverage_probe to cover all 24 with md5 waiver" ALREADY lives in
  fish_photo_fidelity.py: TONE_WAIVERS['green_chromis'] md5=6aae724e73011d1889a930629b8d488d,
  CATALOG_N=24, forged-md5 selftest, QUICK stage tone-fidelity (check_all.py:236).
  Verified root-side rc=0: `tone gate PASS (1 waived under md5-pinned V-74 registry)`.
  The unused report script gate_coverage_probe.py never needed flags — BOARD row 241's
  "expansion deferred" prose was stale against the shipped code. Second stale
  scout pick caught this round; future scouts must check fish_photo_fidelity.py
  before calling row 89 unbuilt. Queued W4 worker slice: live-reload strip helper
  in pilot/browser_args.py + browser-reload-strip QUICK selftest stage (brief
  tmp/w4-reload-strip-brief.md), waiting for a worker slot.
- **W2 HYGIENE SLICE ACCEPTED, UNCOMMITTED (2026-12-22):** /out/ in .gitignore (check-ignore
  rc=0), APPROVALS row 102 comment typo fixed, bank comments corrected in main.brs +
  fish_behavior.brs (worker snapshot diff proves CODE-IDENTICAL non-comment text; suite
  100/100 PASS). W4 reload-strip worker now dispatched on the freed slot
  (browser_args.py + check_all.py); pkg worker notified 100->101 stage count literal.
- **W3 PACKAGE-READINESS ACCEPTED, UNCOMMITTED; W5 BAKE LANE OUT (2026-12-22):**
  tools/package.py includes bank_ _r+_l pairs in FULL package only (_store_allowed
  returns False for bank_ — store budget untouched); zip_verify_art.art_gate n=2 for
  bank_ with negative control (221px -> width not 2 cells). Suite 100/100 PASS at
  that moment. W5 (worker) bakes next 6 JOBS bank candidates (achilles, convict,
  puffer, ornate, cleaner, saddle) into out/fm02_bank_w5/ ONLY — zero tracked writes
  so W4's suite runs undisturbed; root eye pass + promotion follows W4. Package
  build into the real zip still rides the APPROVALS-102 bundle word.
- **BANK ART SIZE-CONTINUITY FAULT FOUND BY ROOT EVIDENCE PASS (2026-12-22 ~23:35):**
  W5 baked the next 6 bank candidates (all PASS mechanically), but measuring bank
  content px size vs shipped swim cell 0 content px size across ALL 12 pairs found
  every pair renders SMALLER on engage — min axis ratio bank/swim: cleaner_wrasse
  0.50-0.55, saddle_wrasse 0.50-0.59, parrotfish 0.57-0.66, achilles 0.60-0.76,
  hawaiian_sergeant 0.62-0.71, convict 0.63-0.81, puffer 0.71-0.75, spotfin 0.75-0.83,
  moorish 0.68-0.82, raccoon 0.78-0.94, yellow_tang 0.79-0.91. Root cause: fm02_bake.py
  scaled each sheet by the union of ALL 11 filmed poses (incl. +-22deg steep pitch)
  -> fit_cap down to 0.57. Engaging bank would make the fish SHRINK 20-50% on screen.
  Fix lane W5B running: 2-cell bank sheets baked at ONE shared scale over the 2-pose
  hardbank union (turn2's union law), fixed pivot, measured vs swim cell 0 — into
  out/fm02_bank_v2/ ONLY. Root eye pass before replacing the 6 promoted or promoting
  the next 6. RECORDED also: lane brief import trap — zip_verify_art.py calls
  sys.exit() at import time (importlib importer must handle it; worker found a
  workaround and flagged it honestly).
- **W4 RELOAD-STRIP HELPER LANDED, ACCEPTED UNCOMMITTED (2026-12-22):**
  pilot/browser_args.py `strip_live_reload(page, url)` (prefix wildcard; backwards
  `<script` walk stripping the __webgl_reload__ block; drops content-length/
  content-encoding/transfer-encoding; exception passthrough) + 4-case mock selftest;
  QUICK stage `browser-reload-strip` in check_all.py (suite now 101 stages, PASS 101/101).
  BRIEF-LINT LAW CREDIT TO WORKER: my brief quoted `body.rfind("<script", start - 1)`
  which spins forever (Python rfind 2nd arg is `start`, not `end`); worker fixed to
  `rfind("<script", 0, start)` and verified case c (reload script before a trailing
  product script). Next: wire the helper into witness_pass.py with a live :8091 run.
- **BANK V2 SCALE-CONTINUITY FIX VERIFIED BY EYE + NUMBERS, PROMOTION OUT (2026-12-22 ~23:55):**
  W5B 2-pose union bake: s/scale0 = 1.0 on 10/12 species (yellow_tang 0.9655, puffer
  0.9752); content ratios vs swim cell 0 now width 0.906-1.000 / height 0.804-0.944
  (was min 0.50-0.80 across both axes). Root eye pass on yellow_tang, cleaner_wrasse
  (huge fix vs tiny old strip), parrotfish, convict_tang: all crisp, banked, swim-scale.
  Lane W7 promotes all 12 v2 pairs (24 files, 6 replace + 6 add) + CREDITS addendum +
  fish_gate. Combined check_all runs after W6 (witness_pass strip) returns.
- **W7 BANK V2 PROMOTED: 12 PAIRS (24 FILES) IN images/fish/ (2026-12-23):** 6 size-
  continuous v2 replacements + 6 new species (achilles_tang, convict_tang,
  stripebelly_puffer, ornate_butterfly, cleaner_wrasse, saddle_wrasse). Provenance
  audit PASS (CREDITS 2026-12-22 addendum); fish_gate ALL GREEN (wall 93.6 s; 9 inner
  FAIL strings are held/waived classes — 6 eye-gate holds under EYE-GATE PASS, 2
  pigment waivers clown/queen — fish_gate verdict ALL GREEN). W6 live witness-strip
  lane still running; combined check_all follows W6. For the human's "restrained"
  threshold walk item: W8 measuring bank engagement rates/durations in brs-node
  (tmp/-only writes, zero collision with W6).
- **W6 WITNESS-STRIP LIVE-PROVEN, ACCEPTED UNCOMMITTED (2026-12-23):**
  witness_pass.py now calls strip_live_reload before goto; live run on :8091 printed
  `strip_live_reload armed`, `WITNESS-PASS OK (6 frames, 0 blank or missing)` and
  `navs_session_storage=1` (4m38s); flock check_all PASS 101/101. BRIEF-LINT LAW
  (interpreter, two strikes on my brief): I named .venv/bin/python for witness_pass —
  .venv has NO playwright on this host (system python3 does); W6's run 1 died on
  ModuleNotFoundError instantly, run 2 (python3) wrote 6 PNGs then died silently
  before summary (cause unnamed), run 3 completed clean. Any future witness_pass
  brief MUST quote system `python3` for witness_pass and `.venv/bin/python` for PIL
  gates — AGENTS.md's warning on split interpreters is real.
- **OVERNIGHT FLEET GOAL ARMED (2026-12-23, human word: "the full fleet is up, use them all, go all night").**
  Submachine routing verified via `opencode api get /api/session/<id>` model field:
  `agent="worker"` -> strixite/qwen3.8-flash-next (:5300, local APU); `agent="general"` ->
  z13/Qwen4-35B-A3B-Uncensored-Q4_K_M (.196). josh-desktop :8081 up with max_model_len=8192
  (cannot host ~31k-token agent loops) AND wedged to HTTP=000 after 2 tiny HTTP calls —
  marked HTTP-one-shot-only in opencode.json limit.context and retired from lane dispatch
  unless restarted by human at its tray. Overnight ops live in tmp/overnight/ (PROTOCOL.md,
  QUEUE.md, ledger.py, watcher.py zero-token background watcher, preflight_local.py).
  Brief pre-flight caught real contradictions AND a root protocol bug (foreground 25x60s
  sleep loops die at harness 120s SIGTERM — fixed to <=90s loops). Now running: S1 on
  strixite (7 more bank candidates), Z1 on z13 (near-fan scale trial via route intercept),
  W8B finishing on z13 (bank stats). Backfill on every wake from QUEUE.md.
- **OVERNIGHT WAVE PROGRESS (2026-12-23 ~01:40):** S1 (7 new bank species baked, size-
  continuous w 0.93-0.97 / h 0.81-0.96) promoted by S1P into images/fish/ — bank art now
  19 species (all filmed 3D species). Verified: provenance PASS, fish_gate ALL GREEN,
  combined check_all 101/101 PASS (queued via flock behind Z-1 browser). Root eye pass
  on all 7 strips before promotion. Walk asset for human: bank-walk board (19 species,
  swim cell 0 vs bank cell 0 vs cell 1) served at http://<CANONICAL_HOST>:8094/shots/V77/
  bank_walk_v1.html (+ .png, root eyeballed after catching my own 3-columns-same-x layout
  bug on first render — exit-0 script, wrong picture, fixed and re-eyed). W8B interrupted
  on z13 for 14-min crash loop (freed z13 -> Z1 jumped 1.9k->9.3k tokens immediately);
  its bank-stats script left unexecuted cleanly (crash at zz_w8b_bank_stats.brs:527).
  Now running: Z-1 on z13 (Session B scale sweep), S4 on strixite (strip adoption).
- **LOST-COMPLETION WEDGE PATTERN (measured 2026-12-23 01:40, Z-1 on z13):** signature =
  OpenCode session `time.idle` absent for 10+ min AND `http://<Z13_HOST>:13305/api/v1/health`
  shows `busy: False, streaming: False` (backend idle — nothing generating) AND no lane
  tool processes alive. Root cure: `opencode api post /api/session/<id>/interrupt`
  (measured returns `{"interrupted":true}`), mark ledger INTERRUPTED, dispatch a FRESH
  session — a wedged OpenCode busy flag never recovers on its own. Preserved Z-1's valid
  Session A results (scan_h=1.82, silhouettes matching R2 within ~1%) so replacement
  lane Z-1B runs Session B ONLY (pure-execution pre-tested trial_b.py; fixed a nonlocal
  closure shadow on sub_ok caught in pre-flight code check). Z1B verified on z13 by API.
- **NEAR-FAN SCALE TRIAL DONE (2026-12-23 ~02:00) — FAR CARD CANNOT DO THE NEAR FAN EVEN RESIZED.**
  Pure route-intercept trial (ZERO tracked edits, reload script stripped, cert_boot=2 ==
  cert_end=2 from double-init — counter unchanged = zero mid-run reloads). Scan baseline
  height 1.82 u, silhouettes poster 3140 / front 20580 / threeq 13995 / graze 23393 px.
  Far card height at place sc=0.7 is 0.051 u -> height-match K = 35.66x. At K (km=1.0)
  silhouette coverage is 2.88x poster, 3.27x front, 1.72x threeq, 2.47x graze (screen box
  215x181 vs scan 93x145 px); km=0.9 still 2.07-2.27x coverage; km=1.1 2.18-4.29x; km=1.2
  2.65-5.36x. Root eye pass on km=1.0 and km=1.1 PNGs: renders as a faint grey rectangular
  crate ("box around a pancake colony"), NOT a fan — worse than baseline scan. Walk page
  served on LAN (HTTP 200, frames + table eyeballed by root):
  http://<CANONICAL_HOST>:8094/shots/V77/near_fan_trial_v1.html
  CONCLUSION for human word on row 100 follow-on: near [3,26] STAYS SCAN unless a fresh
  purpose-baked near cutout TEXTURE is authored (current card asset is unusable at near).
- **BANK PIVOT ALIGNMENT PROMOTED (S5P PASS):** measured content-bbox center offset vs
  swim cell 0 showed 10/19 species shifted >6px horizontally on SetRegion draw (up to
  10.5px ornate butterfly). Integer-only translation (no resample, 0 alpha px lost,
  exact per-cell mirror) cut max dx to 2.0px. All 38 aligned files in images/fish/bank_*,
  CREDITS appended, provenance PASS, fish_gate ALL GREEN, combined check_all PASS 101/101
  (queued 21 min on flock behind Z-1B browser, clean). Bank walk board refreshed to 19
  aligned species: http://<CANONICAL_HOST>:8094/shots/V77/bank_walk_v1.html
- **LINE/PLANE AUDIT Z2 PASS + --full (115 stages) FOUND turn2 G8 BANK CLASS GAP (2026-12-23 ~02:15).**
  Z-2: plane_edge_trace 0 sheet edges in frame across 6 views (and Z-2 ran the ALREADY
  S6-strip-wired plane_edge_trace.py — S6 live-proven on a browser run!). frame_line_audit
  selftest 7/7; 6 fresh W6STRIP frames: top-200 band 0 lines AND 0 steps on wide/tv-16x9/
  surface, 0 lines (8 steps) on corner-left; low-sand/reef-wall band lines are coral content
  in top of downward/wall views (not ceiling). S4's school_overlap + ceiling_hue strip edits
  passed 101/101; ceiling_hue live run queued as Z-3 on z13. `--full` (115 stages — includes
  fish gate, turn/identity/parity, package, brs-node beyond QUICK's 101) convicted
  turn2_check.py G8 species-leak guard on the 38 bank_* files: G8 compares git status of
  images/fish against V2/ROUND_REVIEWED allowed names and has no bank_ sidecar class. Fix
  lane T2BANK queued on strixite under single flock (allow bank_<stem>_{r,l}.png ONLY for
  real cruise-sheet stems on disk; selftest + live gate + QUICK re-witness required).
- **OVERNIGHT WITNESS MILESTONES (2026-12-23 ~03:05):**
  (1) `--full` 115-stage re-witness PASS 115/115 (`RC=0`, stderr 0 B) after T2BANK taught
  turn2_check.py G8 the bank sidecar class (bank_<stem> ONLY for real cruise-sheet stems on
  disk): fish-gate 124s PASS, package two-runs byte-identical, brs-sim booted=True crashed=
  False, turn2 PASS, determinism PASS. This also proves the whole Wave-2+3 uncommitted tree
  passes BOTH 101/101 QUICK and 115/115 FULL.
  (2) S4 strip-wired probes ALL live-verified on real browser runs: plane_edge_trace (Z-2),
  ceiling_hue_probe (Z-3: uTop 0x8630f0 page-read, top band hue 274.9 sat 0.609, restore 0.0),
  school_overlap_probe (Z-4: cert CLEAN page loads=1, post-arrival 113 corals/52 rocks,
  REST CONTROL 0 px on all 8 reads, ALL 5 schools print "1 of N share" = ZERO fused pairs —
  own-shape shares 91-99%, median NN 1.01-1.26 BL, layout c04da29b9aa1). Live-reload strip
  also batch-installed into shadow_depth_audit, frozen_frame_staleness, rest_drift_probe,
  frame_line_audit (S7) and fish_arc_dur_controlled, fish_face_yaw_probe,
  film_turn2_candidate, gtao_horizon_seam_probe (S8), each followed by 101/101 PASS.
- **LIVE WITNESS: fish_pose_probe VERDICT PASS ON STRIP-WIRED PAGE (2026-12-23 ~03:05, Z-7 on z13, flock-serialized):**
  fish_pose_probe.py (with S8B strip_live_reload) on :8091, 30 s window: RC=0,
  `ticks: 1876 (~63 Hz) samples: 31079 errors: []` — ALL 6 gates PASS: bank cap 31.4deg
  (<=31.4), bank alive p99.9 31.2, rolls into arc 3013 samples, straight cruise level
  (roll p95 3.7 / pitch p95 1.4 deg), climb/dive pitches 7832 samples, lean scales with v.
  Record: tmp/overnight/z7/pitchbank.json. Also Z-6 GTAO seam: all 6 seam bands PASS
  (|d| <= 0.069 vs 1.0 allowed), living AO 3.066 vs 1.5 floor PASS; probe's own VERDICT FAIL
  came ONLY from 4 far-clip shelf control boxes now measuring 0.783 vs reference 0.783
  under bare exclusion too (vacuous control geometry — band placement stale, NOT AO failure).
- **100% STRIP COVERAGE ON PILOT BROWSER PROBES (2026-12-23 ~03:10, measured census):**
  230 pilot/*.py files: strip-protected=38, no-goto=192, unstripped=0 — ZERO pg.goto/probe
  scripts remain exposed to serve.py bus reloads. Every batch installed under one flock
  with 101/101 QUICK PASS after it; live-proven on school_overlap (cert CLEAN, 0-px rest
  control post-arrival, all 5 schools 1-of-N share), ceiling_hue (hue 274.9), GTAO seam
  (6/6 seam bands PASS), fish_face_yaw (15 shots, 0 errors), fish_pose_probe (ALL 6 gates
  VERDICT PASS, 31079 samples, 0 errors). FULL3 now re-witnesses --full 115 stages on the
  complete tree (queued on flock behind Z-8's arc-duration live witness).
- **FROZEN-FRAME STALENESS LIVE RE-WITNESS (2026-12-23, lane STALENESS on strixite, strip-wired):**
  selftest PASS; live run on :8091 flock-serialized RC=0, record 22,219 B at
  tmp/overnight/z10/record.txt, composer restored shipped (RenderPass/GTAOPass/OutputPass
  all true). All pipelines bit-identical at rest (0 px); after camera nudge, sheet hide,
  and pass.enabled write, NONE have first read != second read (no discard frame needed).
  Undo restores baseline 0.0 luma / 0 px. Original 0.836-luma figure still not reproduced
  (mechanism stays unnamed, never quoted). Shadow witness Z-9 also re-ran on strip:
  wide mean 10.7% / max 28.0% / cover 2.69% (matches claim); caster restore 0.000 luma.
  bank-art-contract stages now in QUICK: check_all PASS 103/103 (bank-art-selftest +
  bank-art green).
- **OVERNIGHT HUMAN SUMMARY PAGE LIVE ON HUB (2026-12-23 ~03:55):**
  http://<CANONICAL_HOST>:8094/shots/OVERNIGHT/summary.html — all 6 asset links curl-checked
  HTTP 200, Playwright full-page screenshot eyeballed twice (caught and fixed stray text
  outside </td> that rendered above the table). Four decisions laid out in plain language:
  (1) commit+push overnight wave (117/117 FULL, 103/103 QUICK verified; film_turn2_candidate.py
  excluded as pre-existing BOM/CRLF+body rewrite), (2) REEF-09 near fan keep scan, (3) bank
  "restrained" call with stats + 19-species board link, (4) bundle deploy word. Package/
  runtime proofs: full sim zip with 38 bank sheets booted clean (brs-node booted=True
  crashed=False) and engaged bank art NATURALLY ([bank] art loaded ornate_butterfly,
  eng ids 10 & 13, flip-exit clean, 0 crash); lifecycle verifier checked eng/chg/rel invariants
  across 3 windows (run 1 7 eng / 7 rel all ok, author PASS); store-no-bank fallback boot
  also clean (BANK_IN_STORESIM 0, booted=True crashed=False); scratch full package zip has
  all 38 bank files with zip-vs-tree art not-in-zip=0 dead-art=0 gate-fail=0 and art_gate n=2
  clean on all 38.
- **SCOPED strip_live_reload + HONEST 2-VISIT SCHOOL RANGE (2026-12-23 ~04:45):**
  Scoped strip_live_reload regex route (matches ONLY HTML document URL: base with optional
  /index.html + query — never .js/.glb/.png assets) landed under flock. Proven: selftest 5/5
  + 103/103 QUICK; local Playwright proof handler_calls=1 while main.js & x.glb fetched direct;
  LIVE on witness_pass directory URL (WIT-SCOPED: 6/6 frames OK, navs_session_storage=1,
  ELAPSED=262s vs 278s prior) and ceiling_hue_probe index.html URL (Z-20: uTop 0x8630f0,
  hue 274.9 sat 0.609, RC=0). Also fin_flutter live VERDICT PASS (anthias + achilles_t04,
  leak=0 body interior unchanged). Second post-arrival school visit (Z-19, cert CLEAN,
  113/52 arrival, REST CONTROL 0 px x8, layout a13603515126): 4 schools judged — convict
  1-of-5 (0 pairs), yellow 2-of-4 (ONE pair fused, 46.0%), parrot 1-of-2, ornate 1-of-2 —
  so across TWO post-arrival visits (9 schools total): 8 of 9 schools 0 fused pairs, 1
  school has 1 pair — matches shipped V-71 residual profile. Summary page school row
  corrected to exact 8-of-9 numbers.
- **BANK THRESHOLD MENU + MILD/SHARP DISCRIMINATION MEASURED ON REAL bankPose (2026-12-23 ~05:00, verified on both submachines):**
  Zip-only mutations in brs-node (source/ on disk untouched). Entry plateaus at exit 20°:
  28–36° all give ~7.12-7.13% bank time + med 0.99s / p90 2.99s + 17 >1-flip sessions;
  40–42° gives ~5.35% + med 0.99s / p90 1.99s + 0 flips; 50° gives ~3.57% + med 0.99s / p90 1.99s + 0 flips.
  Hysteresis warning: lowering exit from 20° to 14° at entry 28° INCREASES bank time to 8.89%
  and DOUBLES >1-flip sessions from 17 to 34 (holding banked through vy sign swings) — verified on z13.
  DISCRIMINATION: on mild profiles (20 + 15 sin angle), entry 28° still banks 4.16% while
  entry 40° banks 0.00% (never engages on mild); on sharp profiles (20 + 45 sin) entry 40°
  banks 5.35%. Threshold menu + 40° note served on summary card 3 (screenshot eyeballed by root).
- **CODE_REVIEW on bank+lift runtime DONE (2026-12-23 ~05:25, z13 read-only, root independent static cross-check agrees):**
  R1 region lifetime CLEAN (bankArtFor mirrors on-device turn2ArtFor line-for-line incl. frameRegions-only retention and 2*int(bytes/1024) KiB charge/refund); R3 state hand-back CLEAN (all 5 clear sites verified — flip-exit changes fk sign at main.brs:2638, bucket-exit happens under active turn2 whose arc-end resets f.frame=-99 at main.brs:2555, both normal releases set f.frame=-99 and dkey:-1 forces first paint); R4 byte shifts CLEAN (&HRRGGBBFF layout identical to coolDim, `and &hFF` masks sign extension, alpha `or &hFF`, lift after coolDim at main.brs:309 + fish_behavior.brs:2318, identity for all files except flame_angel); R5 non-bank fallback CLEAN (5 species lack bank sheets: clown_wrasse, flame_angel, milletseed_butterfly, pink_maomao, pyramid_butterfly — bankPose returns before touching pyaw/pitch). Note catalog has 24 file stems vs 19 bank pairs (turn2/_v2 exclusions account for other non-swim stems; 5 swim species lack bank).
  R2 FINDING (minor, inherited, NOT a regression): bucket-0 swim sheets dim by lightFactor `[1.0,0.8,0.6]` via `modulatedCopy(src, coolDim(&HFFFFFFFF, lf))` (main.brs:290-293) whereas bankArtFor (like turn2ArtFor and pyaw) draws raw un-dimmed regions — at dusk/night banked fish pop to +25%/+67% relative brightness for ~1s. Left UNCHANGED (fixing all three cleanly needs per-light cache invalidation and touches shipped turn2/pyaw look); documented on summary page with optional "fix night tint" word.
  FULL7 staleness verified: 0 dirty non-journal files modified after full7 suite.txt mtime (05:20:59) -> 117/117 PASS applies to exact current code bytes.
- **BANK MOTION EVIDENCE + smoothVy RUNTIME LAW FINDING + CORRECTION (2026-12-23 ~05:35):**
  Built trace driver running REAL bankPose + bankArtFor (real bank PNGs in sim zip) for 4 species
  (yellow_tang, queen_angelfish, moorish_idol, convict_tang) with side-by-side 28° vs 40° A/B and
  strict main.brs:2639 call-site law for f.smoothVy: smoother lives inside updatePitchPose, which
  main.brs calls ONLY on the normal-swim branch -> f.smoothVy is FROZEN while banked!
  Consequence: mid-bank cell changes (`chg`) are 0 across all 4-fish traces AND all 18 windows of
  the 24-fish prod-smooth matrix (`PRODSM_MATRIX PASS` root-run, rc=0). Earlier "17 >1-flip sessions"
  (and "17 -> 34" hysteresis flip claim) were a HARNESS artifact from updating smoothVy every tick —
  corrected on summary.html (bankPct values unchanged: smoothVy picks cell index only, never engage/release).
  Discrimination re-confirmed on prod-smooth matrix: mild amp=15 banks 4.16% at 28° vs 0.00% at 40°;
  sharp amp=45 banks 7.13% at 28° vs 5.35% at 40° (both median 0.99s, zero flips).
  4-fish trace agreement: mild 28 vs 40 differ on 146/360 ticks (1242/1440 fish-ticks identical);
  sharp 28 vs 40 agree on 1440/1440 fish-ticks (100.00%) for that specific 4-fish trace (named regime!).
  Boundary negative controls on real bankPose (brs-node, yellow_tang bank art in zip, clown_wrasse omitted):
  C1 no-bank-art eng=0 kib=0, C2 resting eng=0 kib=0, C3 bucket1 eng=0 kib=0, C4 turn2_active eng=0 kib=0;
  C5 positive control eng=44 kib=134 -> BCTRL_PASS (rc=0).
  Motion assets in watch-ignored shots/BANKVIZ/ (mp4 H.264 30fps 12s verified playing in Chromium via
  Playwright screenshot eye pass + strips v2 eyeballed): bank_motion_v1.html linked from summary card 3.
- **BANK MEMORY CYCLES + PRE-TESTED NIGHT-TINT CANDIDATES READY IN /tmp (2026-12-23 ~05:50 — source/ UNTOUCHED):**
  Memory/refund cycles on REAL bankArtFor + dropArtSet + fishArtBytes with real bank PNGs in sim zip
  (S-26 verified independently on strixite + QUICK 103/103 PASS): 4 load/partial-drop/full-drop
  cycles peakKiB=2106 every cycle (zero leak), partial drop midKiB=1368==expectedMid, ghost drop
  no-op, endKiB=0 and all DoesExist false, missing art 10 calls ok=true kibDelta=0 (AA note:
  on brs-node `aa[k]=invalid` leaves key in AA — `aaCountAfterInvalid=1` — so DoesExist negative
  caching works on brs-node; on Roku OS invalid assignment removes AA entry -> at worst cheap
  re-probe of missing file, never a crash or leak).
  Independent corroborations: Z-24 on z13 reproduced exact trace agreement (mild 1242/1440, diff
  ticks 146; sharp 1440/1440) and all 6 PRODSM rows (`gt1=0` everywhere); S-25 on strixite
  reproduced boundary controls (`eng=0` for no-art/resting/bucket1/turn2-active; positive eng=44).
  NIGHT-TINT CANDIDATES built & author-tested in zip-only /tmp tests (repo source/ NOT modified):
  `bankArtFor` and `turn2ArtFor` (the latter serves BOTH turn2 arcs fish_behavior.brs:627 and pyaw
  :1119 -> fixing night tint on ALL THREE pose classes touches just TWO loader functions).
  Both use swim's exact dim formula `coolDim(&HFFFFFFFF, lf)` via existing `modulatedCopy` at
  `lf < 0.99` (lf = lightFactor(ctx.lightBucket)), cache `lf` per entry, refund old `kib` BEFORE
  loading replacement on light-bucket change, fall back to un-dimmed on modulatedCopy OOM (never
  crash, never half-dimmed pair), and keep exact kib size (2106 bank / 1352 for 6 turn2 stems).
  Both pass brs-node lifecycle/refund tests (`NTC_TEST PASS`, `TTC_TEST PASS`) AND stock negative
  controls fail cleanly (`NTC_TEST FAIL` / `TTC_TEST FAIL` with crash=False). Z-27 (z13) and S-28
  (strixite) independently corroborating right now. Held UNINSTALLED until human says "fix night tint".
- **40° THRESHOLD GATE BLAST-RADIUS PRE-SOLVED IN /tmp SHADOW (2026-12-23 ~05:48 — source/ UNTOUCHED):**
  Running full fish_motion_laws.main() on a /tmp shadow copy of source/ (m.ROOT=m.SRC_DIR parent
  so zip entries stay source/*.brs — first shadow run failed on os.path.relpath('..') outside zip;
  fixed by placing shadow files under <sroot>/source/ AND setting m.ROOT=<sroot>):
  stock 28° shadow control PASSES (main_rc=0, 16 LAW PASS / 0 LAW FAIL, all 3 NCs pass).
  Unmodified laws at entry 40° FAIL exactly ONE assertion:
  `LAW FAIL FM09-BANK bound:vy-33-no-engage` — cause measured: `fish_motion_laws.py:1109`
  `vyB = [-33.5, ...]` with vx=40 gives deg = Atn(33.5/40) = **39.955°** (comment rounded to
  "deg 40" but value is 0.045° BELOW 40.0!). All 3 FM09-BANK-NC controls still pass at 40°.
  Boundary law hygiene candidate (only if human says "set bank threshold to 40"): in
  fish_motion_laws.py 11f set vyB[0] -33.5 -> -34.0 (deg 40.36° truly above 40) and add near-40
  negative probe fb1b with vy=-33.0 (deg 39.47° < 40 -> must NOT engage); in fish_behavior.brs
  set `if deg < 28.0 then return` -> `if deg < 40.0 then return` + update 2 comment lines.
  Proven on /tmp shadow in test_40_boundary_laws.py: cand40 rc=0, 0 law fails, 3 NC passes
  (`FISH_MOTION_LAWS PASS`); teeth control entry=39° fails with exact single line
  `LAW FAIL FM09-BANK gate:deg39.47-engaged |` (rc=1) -> BOUNDARY_40_PROOF_PASS, sha256-verified
  repo files untouched. Z-29 (z13) and S-29 (strixite) corroborating independently right now.
  Also: all 6 WIT-SCOPED witness-pass views eyeballed by root (clean ceilings, no seams/lines),
  HTTP 200 links added to summary.html. Both night-tint candidate halves independently verified
  on second machines (Z-27 NTC_SUITE_PASS, S-28 TTC_SUITE_PASS).
- **COMMIT PLAN MESSAGE AUDIT FIX + 40° CROSS-MACHINE CONFIRM + NATURAL-TANK A/B QUEUED (2026-12-23 ~05:55):**
  Audited C1/C2 commit message numbers against live porcelain/diffs and fixed two real count errors
  in my own COMMIT_PLAN text: C1 had "26 new species pairs" (actual: 38 PNGs = 19 pairs; vs HEAD c045f8d
  12 tracked PNGs = 6 pairs updated ` M`, 26 untracked PNGs = 13 pairs new `??`); C2 said "36 pilot probes"
  (actual measured: 37 pilot probe callers call strip_live_reload — 32 pure strip-only diffs + 5 named
  witness/fix files — plus browser_args.py = 38 pilot .py files in C2). Rewrote messages with <=69-char
  subjects + detailed bodies, machine-asserted all counts and callers contain strip_live_reload(,
  regenerated commands.sh (`git commit -m subj -m body`, path-scoped `git add --`, never `git add -A`),
  verified `bash -n` rc=0 and `coverage_ok=True` vs live 89 porcelain entries (film_turn2_candidate.py
  sole excluded path).
  40° law proof independently corroborated by BOTH submachines (Z-29 on z13 and S-29 on strixite both
  returned exact BND_ROW cand40 rc=0 / teeth39 rc=1 with `gate:deg39.47-engaged`, all 5 lines verbatim,
  BOUNDARY_40_PROOF_PASS).
  New natural-tank A/B measurement running (real full sim package zips s28.zip and s40.zip differing
  ONLY in zip entry source/fish_behavior.brs entry threshold — verified 1-entry diff, 38 bank PNGs each):
  real Main/steerFish/turn2/pyaw/pitch all running (unlike scripted single-pose harness). Interleaved
  sequential pairs (s28, s40, s28, s40...) serialized by shared flock /tmp/nat_sim_serial.lock so two
  brs-node processes never compete on host CPU: Z-30 (z13, 3 pairs, tag z30n3) + S-30 (strixite, 3 pairs,
  tag s30n3) = 12 natural 45s windows total (+ 3 root author windows: 1 s28 had eng=2/flipExit=2/rel=0
  all ok=True, 1 pair had eng=0/0 — natural rates sporadic across random layouts, invariants checked
  never rate-gated). Will report combined natural engagement rates & lifecycle ok across windows.
- **NATURAL FULL-TANK 28 vs 40 A/B COMPLETE + LAYOUT REPLAY RIG VERIFIED (2026-12-23 ~06:05):**
  Aggregated from raw brs logs (ground truth, 7 interleaved 45s windows per condition, ~94 fish-min each,
  real turn2/pyaw/pitch/steering ALL running): ALL 14 windows booted clean, 0 crashes, 0 bank lifecycle
  faults, 0 mid-bank chg. Natural engagements: 28° total 8 (per-window [0,1,1,2,0,4,0]; 7 of 8 ended by
  flipExit, 1 by rel) vs 40° total 6 (per-window [0,0,3,2,1,0,0]; all 6 flipExit). Overlapping small
  stochastic sample -> NOT claimed as a rate difference on natural turns; honest statement on summary
  card 3 (40°'s clean proven effect is mild controlled turns 4.16% -> 0.00%, and natural banking is
  already uncommon). Commit packet dry-run verified read-only (`git add --dry-run` via S-31:
  C1 44 / C2 41 / C3 3 = 88 files, stderr 0, .git/index sha256 & git status unchanged; film_turn2_candidate.py
  excluded); commit split displayed on summary card 1. Pre-built 40° apply script
  (tmp/overnight/fm40/apply_threshold40_candidate.py, default --dry-run proven `THRESH40_DRYRUN_OK
  files=2 repo_unchanged=True`; probe bytes AST-verified identical to shadow-tested string; --apply never
  commits/deploys and runs only on human word).
  New untested instrument feature verified (author-run then children Z-31 on z13 & S-32 on strixite):
  witness_pass `--replay` — in-page apply_layout_js positive restore after perturbation returns exact
  original layout rows & sha, bogus-species negative returns ok:false applied:0 with ZERO pose change,
  short-list count mismatch refused, navs=1; CLI `--replay WIT-SCOPED-layout.json` on random roster
  exits rc=2 with `REPLAY REFUSED` and `REFUSAL_ARTIFACT_COUNT=0` (proves "Refuses, and changes no file"!).
- **LAYOUT REPLAY RIG + CLI VERIFIED ON BOTH SUBMACHINES (2026-12-23 ~06:12):**
  Z-31 (z13) and S-32 (strixite) both PASS: apply_layout_js restores exact perturbed pose (pos_exact=True,
  rows==original, sha match), bogus species id & short-count inputs return ok:false applied:0 with ZERO
  pose values changed; CLI `witness_pass.py --replay` on mismatched random roster exits rc=2 with
  `REPLAY REFUSED` and `REFUSAL_ARTIFACT_COUNT=0` ("Refuses, and changes no file" verified literally on
  two fresh rosters), `strip_live_reload` armed on directory URL.

- **CAUSTICS/WET-SPECULAR HEADER vs BODY GAP FOUND + NON-DESTRUCTIVE FLANK MEASUREMENT (2026-12-23 ~06:15):**
  `caustics_audit.js` header law 3 says "vertical lum profile across a pinned tang flank: a sheen band
  means back/median > 1.15; ... 248..255 clip row count must be 0" — but the script body NEVER computes
  a vertical flank profile or `back/median` or row clip counts; its `fishDs`/`fishD` return body caustic
  `dPct` and pixel `clipped` (>251 RGB all channels), plus `mats` rough/clearcoat/metal.
  Already-measured from caustics run: 0 clipped pixels (>251) across all 6 fish windows; fish mats rough
  0.55 cc(clearcoat) 0.3 metal 0; coral rough 0.92 metal 0 (matte coral holds); sand dapple moves dPct
  0.1-2.1% lower bands peakPct 5-15%.
  Wrote non-destructive reader-only probe tmp/overnight/flank_sheen_probe.py (zero repo writes; measures
  >=248 pixels AND rows with >=20 such pixels + vertical p50/p90/p99 + backMean/p50 + col ratios, yellow
  tangs prioritized first because black-striped species confound luma ratio with albedo!). Root author
  run: navs=1, all 8 fish windows pix248=0 clipRows=0 (0 clip), coral rough 0.92, fish cc=0.3 rough 0.55;
  yellow tang `backMean/p50` = 1.063, 1.055 (and 0.927 on a turned/partial box) — BELOW the header's
  1.15 heuristic on default camera (broad wet shading p90/p50 ~1.14-1.25, NOT a sharp >1.15 dorsal band);
  dark striped species like achilles read p90/p50 2.59 proving p90/p50 is albedo-contaminated off tangs.
  Never edited caustics_audit.js (header/body gap documented for human decision). Z-32 (z13) and S-33
  (strixite) independently re-running under flock for cross-visit confirmation.
- **FLANK SHEEN / ZERO-CLIP 3-VISIT CONSENSUS (2026-12-23 ~06:20):** Root + Z-32 (z13) + S-33 (strixite)
  all printed `SHEEN_JSON_INVARIANTS_OK` and `RC=0`: `tot_pix248=0` and `rowsWith20Plus248=0` across all
  fish windows (zero clipping at 248 threshold); fish clearcoat 0.3 rough 0.55 metal 0, coral rough 0.92
  matte. Yellow tang `backMean/p50` consistently 0.925–1.063 (below the >1.15 header heuristic on default
  camera), `p90/p50` ~1.12–1.24 broad shading. `caustics_audit.js` left UNEDITED (header promises a
  vertical flank back/median profile its body never returns — documented here for human word if header
  or probe should be reconciled).
- **OPEN SIGN-OFFS FILED ON CANONICAL REVIEW HUB (/verify.html): VERIFY-77, VERIFY-78, VERIFY-79 (2026-12-23 ~06:25):**
  Tonight's 3 open look/product decisions are now first-class VERIFY items on http://<CANONICAL_HOST>:8094/verify.html
  (previously verify.html showed "All sign-offs are cleared" — 76 signed, 0 open before our additions):
  - V-77 bank-restraint-choice-77 (28 vs 40 vs 50 deg entry; mild 4.16% vs 0.00%; sharp 7.13% vs 5.35%; natural 14 windows overlap)
  - V-78 near-fan-scale-trial-78 (keep 3D scan vs new near texture; K=35.66, grey box, cov 2.875/3.271)
  - V-79 night-tint-polish-79 (leave matching as is vs fix night tint on all three; lf 1.0/0.8/0.6, jumps 1.25/1.67, 2106 KiB)
  Process strictly followed measured hub laws (two read-only explore scouts on strixite first):
  CURATED appended as (eid,title,ask,ev,src) with VERIFY["card"]==eid; all 103 old CURATED tuples and 76 old VERIFY dicts
  preserved as exact list prefix (asserted). Evidence cites tracked pilot/fixtures/*.txt records (3 new fixture files
  built from measured logs/JSONs — never hand-typed numbers) + real PNG strips/frames (tint preview uses measured coolDim
  bytes 211,197,216 / 164,143,171 on real yellow_tang pixels, labeled as tint simulation not 3D frame, root eyeballed).
  Caught and fixed: (a) initial in-memory cna.sweep printed vacuous "0 open cards" because module instance differed —
  real CLI `card_number_audit.py --sweep` on disk caught `absent: 14` (fixed by adding real measured NATURAL_COMBINED_TOTAL_WINDOWS=14
  line); now on real CLI all 3 cards AND all 3 VERIFY entry asks print `pass` with 0 skipped. (b) Lazy-loaded images looked
  blank in full_page screenshot — verified by scrolling element-into-view and asserting naturalWidth>0 on all 5 images,
  then eyeballed per-card element screenshots (clean layout, line breaks render via CSS). (c) Heredoc `\\n` literal vs
  real newline silently skipped one replace — fixed with `chr(10)` and `ask.count(old)==1` per replacement, grep-proven
  on SERVED /verify.html (`Option A keeps 28 degrees as today` count=1 on served page).
  Gates on disk & served: `python3 tools/review_page.py --check` PASS (106 cards, prose-guard 0 uncovered; grades 5.4-6.6,
  0 undefined jargon, 0 missing images/unresolved/capped); `card_number_audit --sweep` 3/3 pass + 3/3 entry pass, 0 skipped.
  Commit plan extended with C4 (6 files: review_page.py, index.html, verify.html, 3 fixtures) — 4-group partition exact
  vs live porcelain (95 = 44+41+3+6+1 with film_turn2_candidate.py sole excluded), dry-run index sha unchanged.
  FULL8 (--full 117 stages under flock on strixite) and Z-33 (served link HTTP 200 sweep on z13, non-browser) running.
- **FULL8 --full 117/117 GREEN ON HUB-CARD TREE + CANONICAL LINK/ANCHOR CHECKS (2026-12-23 ~06:35):**
  FULL8 on strixite under single flock: `check_all: PASS (117 pass, 0 fail, 0 n/a)` (RC=0, stderr 0 B) on tree
  containing new /verify.html cards (V-77/78/79) and 3 tracked fixtures. Post-suite hub `--check` PASS (106 cards,
  prose-guard 0 uncovered); `card_number_audit --sweep` 3/3 cards pass + 3/3 entries pass, 0 skipped. Z-33 on z13:
  all 5 images + 11 links inside open cards HTTP 200 (`HUB_LINKS_PASS`). Root fragment check: all 3 `/#...` links
  from /verify.html match `id="..."` on `/` (`FRAGMENT_ANCHORS_OK`). Commit plan now 4 groups C1=44 C2=41 C3=3 C4=6
  (=94 files) + film_turn2_candidate.py excluded = 95 live porcelain exact; all 4 `git add --dry-run` pass with
  .git/index sha unchanged. Also verified from film json metadata (`tmp/fm02_frames/yellow.json` pose 9/10):
  hardbank_a/b have pitch=0, bank=±31, dorsalDegFromUp=∓16.72 — pure roll poses; bankPose smoothVy<0 -> cell 1
  mapping is asserted by FM09-BANK law (climb-cell=1 PASS in full8). Source runtime code still comment-only
  vs HEAD; tools/sim/ zero dirty files. All unblocked verification complete; awaiting human words.
- **NEW PIGMENT EXPOSURE FINDING + CANDIDATE + MIRROR FALLBACKS (2026-12-23 ~06:45 — ALL IN /tmp, repo UNTOUCHED):**
  New per-species luma-median audit (`bank_tone_audit.py`, selftest PASS hue_shift_detected=39.88 val_drop=105.0)
  found bank cell 0 vs cell 1 brightness asymmetry on 3D-lit sheets: light rig above-side makes hardbank +31
  darker and -31 brighter vs swim (`anthias` swim luma_med 142.10 -> cell0 102.71 / cell1 160.91; `cleaner_wrasse`
  swim 64.03 -> 43.35 / 94.90; `achilles` swim 31.48 -> 11.06 / 59.98; worst cell-to-cell span 58.20 luma, worst
  vs swim 39.39). Because production freezes smoothVy during bank (chg=0), climbing fish always engage cell 1
  (bright) and non-climb engage cell 0 (dark) -> climb vs dive brightness flash (+19..+31 / -20..-39 luma on engage).
  Fish_gate pigment gate passed them because it compares to photos not cruise-to-bank brightness continuity.
  Pre-built candidate `bank_tone_match.py` (in /tmp ONLY, never promoted without human word): per-pixel uniform
  gain multiplier with per-pixel max-channel cap (R:G:B ratios & hue preserved) solved iteratively to swim cell-0
  median luma, alpha bit-identical (size/pivot/shape unchanged), `_l` exact per-cell fliplr mirror.
  Author result: max abs luma vs swim 39.39 -> **0.48**; max cell-to-cell span 58.20 -> **0.62**; `bank_art_check`
  0 fails, `zip_verify_art.art_gate` 0 fails on all 38. Instrument calibrated: naive per-channel RGB scale failed
  eye pass (achilles orange spot clipped to yellow, per-pixel p95 hue delta 37.412 deg); uniform scale p95 max 4.286 deg
  (calibrated bar naive>20, uniform<=8.0 asserted). Root eyeballed preview2 PNG (orange stays orange, brightness matched).
  Also author-tested `bank_mirror_fallback.py` (brs-node zip-only main.brs edits): mirrorMode='load' real mirrorSheet
  19/19 loaded kib=2106 cached kibRepeat=2106; missing single `_l` PNG falls back to mirrorSheet 19/19 kib=2106;
  mirrorSheet OOM (`invalid`) both modes -> loaded=0 kib=0 leak-free and bankPose poseSafe=true f.bank invalid.
  Dispatching S-34 (strixite) and Z-34 (z13) pure execution in /tmp only.
- **V-80 BANK TONE CONTINUITY CARD LIVE ON /verify.html + S-34/Z-34 CROSS-MACHINE PASSES (2026-12-23 ~06:50):**
  S-34 (strixite) independently reproduced exact tone audit (`max_abs_luma_shift=39.39`, hue selftest 39.88 PASS)
  and hue-preserving tone-match candidates (`after_max=0.48`, `after_cell_to_cell=0.62`, `bank_art_fails=0`,
  `art_gate_fails=0`, hue p95 calibration naive 37.412 vs uniform 4.286, 38 files, images/fish untouched).
  Z-34 (z13) independently reproduced BMF_SUITE_PASS (mirrorMode='load' 19/19 kib=2106; missing one _l fallback
  19/19 kib=2106; mirrorSheet OOM 0 loaded kib=0 leak-free & bankPose poseSafe=true f.bank invalid).
  Filed V-80 (`bank-tone-continuity-80`) on /verify.html via pre-validated non-vacuous pre-check (4 open cards
  checked explicitly, `check_body` directly on card AND VERIFY ask with `len(paths)==1` and `n>5`/`n2>3` asserts):
  `review_page --check` PASS (107 cards, prose-guard 0 uncovered; V-80 grade 6.9 ease 73.5 max 32, 0 undefined jargon);
  `card_number_audit --sweep` 4/4 open cards pass + 4/4 entries pass, 0 skipped (rounded display values shown
  explicitly as `[rounded: ...]` and allowed by audit). Served page grep-proven 4 open badges VERIFY-77/78/79/80,
  V-80 image naturalWidth=1320 loaded, root eyeballed V-80 element screenshot (clean layout, tone comparison panel).
  Commit plan C4 updated to 7 files (review_page.py, index.html, verify.html, 4 fixtures) -> partition C1=44 C2=41
  C3=3 C4=7 = 95 staged + 1 excluded (film_turn2_candidate.py) = 96 live porcelain exact; all 4 dry-runs index sha
  unchanged. S-35 (--full witness) and Z-35 (hub link/fixture token sweep on 4 open cards) dispatched.
- **V-80 POLISH + JOINT bankPose+pyawPose INTERACTION PROOF + R1 MUTANT TEETH (2026-12-23 ~07:00):**
  FULL9 passed 117/117 on V-80 tree before polish. Cleaned V-80 card `"3D film rig"` -> `"The studio light"` (removed
  stray digit 3 that matched 2.61 in audit rounding band); re-ran review_page regen + `--check` PASS (107 cards) +
  `card_number_audit --sweep` 4 pass lines (V-80 now 27 numbers, rounded list contains ONLY true restatements) +
  served verify.html == disk verify.html byte equality + `"3D film rig"` absent on served page. Since review_page.py
  changed after FULL9 and QUICK `hub-evidence` stage (`tools/review_page_selftest.py`) reads it, S-36 (`--full`)
  dispatched on strixite under single flock (witness-scope law).
  Joint pose test `run_joint_pose.py` (main.brs order `bankPose` then `pyawPose`, both real engines running with
  real bank & turn2 PNGs in zip, 6 shared stems, 64,800 fish-ticks over 3 windows) — fixed TWO script-authoring bugs
  root-side: (1) BrightScript `mod` on floats truncates to integer phase (`phase=(t+...) mod 9.0` made phase jump
  ~1 integer every ~15 ticks, so deg jumped over [18,28) and pyaw barely engaged! Fixed to `rawp - Int(rawp/9.0)*9.0`
  smooth float modulo — note earlier scripted threshold matrices ALSO used `mod 7.0` integer-phase profiles, which
  remain valid A/B comparisons because every threshold saw the identical deterministic profile, but name regime);
  (2) BrightScript print space in `mutexViol= 0` needed `mutexViol=\s*(\d+)` regex.
  Author result on smooth profile: positive mutexViol=0 cellViol=0 across all ticks (`bankTicks=20982 pyawTicks=4600`,
  `JPS_PASS`); planted mutant removing bankPose R1 `f.pyaw=invalid` produced `mutexViol=16497` (`JPS_FAIL`) — caught
  by checker (`JPS_POS_OK=True JPS_NEG_MUTANT_CAUGHT=True neg_mutex_violations=16497`, `JOINT_POSE_SUITE_PASS`).
  Z-37 pure execution dispatched on z13 in /tmp only.
- **DEAD CLEANER BANK PAIR REMOVED + CATALOG GATE HARDENED + 18-SPECIES CONSISTENCY ALIGNED (2026-12-23 ~07:15):**
  FULL10 (`S-36`) passed 117/117 on pre-cleanup tree (`hub-evidence` PASS). Root verification then found
  `fishCatalog()` has 23 file species and cleaner is a separate cleaning-station resident (`ctx.cleaner`/`cleanerSkin`
  main.brs:1738), so `bank_cleaner_wrasse_{r,l}.png` could NEVER be loaded by bankPose and `fishArtRow('cleaner_wrasse')`
  is invalid (brs-node proved 18/19 table match, cleaner missing). Cleaner pair moved (not deleted) to
  `/tmp/retired_cleaner_bank/`. Now images/fish/bank_* = **18 catalog species / 36 PNGs** (12 tracked ` M` = 6 pairs updated,
  24 `??` = 12 new pairs). `bank_art_check.py` now checks `fishCatalog()` membership and selftest has N6 non-catalog
  negative control: `BANK-ART-SELFTEST PASS (6/6...)`, live `BANK-ART-CHECK PASS (18 species...)` both rc=0.
  `provenance_audit` PASS (CREDITS retirement note appended). V-77 & V-80 cards + fixtures updated to exact 18/36
  measured numbers (`review_page --check` PASS 107 cards, `card_number_audit --sweep` 4 pass cards 0 missing/skipped,
  served verify.html == disk verify.html byte-identical). Bank walk board rebuilt dynamically at N=18, summary updated
  (16 links all HTTP 200), CURRENT-STATE snapshot updated. Commit plan recomputed from live porcelain:
  C1=42, C2=41, C3=3, C4=7 (=93 staged) + 1 excluded = 94 porcelain exact; all 4 dry-runs pass, index sha unchanged.
  Author run of post-18 `verify_bank18_runtime.py`: Part A `BANK18_TABLE ok= 18 expected= 18 kib= 2058 bad=` (2058 = 2106
  minus cleaner 48 KiB exact), Part B full sim zip 36 bank PNGs (225 entries, 14289475 B) booted clean on brs-node and
  engaged bank naturally (`eng=5`, `flipExit=5`, crashed=False) -> `BANK18_RUNTIME_PASS` (`RC=0`).
  S-37 (fish_gate + provenance + --full under single flock on strixite) and Z-38 (verify_bank18_runtime pure execution
  in /tmp on z13) dispatched to independently witness post-cleanup tree. V-80 tone candidates (if human picks B later)
  now apply to exact 18 catalog species (recomputed /tmp/tone_match_18 with exact 18 species stats).
- **FULL11 GREEN ON 18-SPECIES TREE + BANK->TURN2 REPRODUCER RETIRED (NON-BUG PROVEN) + STORE BANK GAP FOUND (2026-12-23 ~07:18):**
  S-37 (FULL11) on strixite returned PASS: PROV_RC=0 (PROVENANCE AUDIT PASS), FG_RC=0 (fish_gate: ALL GREEN),
  SUITE_RC=0 (`check_all: PASS (117 pass, 0 fail, 0 n/a)` incl. bank-art and bank-art-selftest PASS), stderr 0 B,
  git before/after identical (94 porcelain paths, plan coverage exact C1=42 C2=41 C3=3 C4=7 = 93 staged + 1 excluded).
  Z-38 (z13) reproduced BANK18_RUNTIME_PASS (18/18 table dims match fishArtRow, kib=2058, 36 bank PNGs in 225-entry sim zip
  booted clean). Z-39 (z13) confirmed all 4 served fixtures byte-identical to disk + 0 stale 19-pair claims + 6 images 200.
  Retired earlier inline `test_bank_turn2_handoff.py` (moved to /tmp/retired_repro/): its driver constructed `f.turn2`
  inline and never called `startTurn2`, so its "5400 wrong-art ticks" was a synthetic state production never creates
  (`startTurn2`'s ONLY runtime caller is `steerFish` fish_behavior.brs:474, which sets `f.face = want` and explicitly
  sets `f.bank = invalid` at :464 before calling it). Proved on brs-node with real steerFish/feedingThink/stepTurn2/
  bankPose/pyawPose and exact main.brs draw chain (`test_bank_steers_turn2.py`, 2 runs byte-identical):
  stock 48/48 pre-banked, 24 v2 arc starts (mid-water) + 24 v1 turnT starts (near-sand refusal), bankSurvivedFlip=0,
  wrongBankArtTicks=0; removing flip-exit f.bank clear yields bankSurvivedFlip=48 YET STILL wrongBankArtTicks=0 because
  face flip changes `tk = cell (+8 if face=1)` disjointly from prior `b3.dkey` forcing SetRegion; harness teeth control
  disabling bank-branch SetRegion catches `wrongBankArtTicks=4908 == bankBranchTicks`. NO runtime source change needed.
  STORE STARTER PACKAGING FINDING (`store_bank_audit.py` author RC=0 `STORE_BANK_AUDIT_PASS`, candidates in memory//tmp only):
  `_store_allowed_arc` (tools/package.py:117-128) allowlists ONLY `<stem>_r.png` and `turn2_<stem>_r.png` for STORE_STARTER_SPECIES
  -> Store starter zip has swim=7, turn2=7, bank=0 (0 bank PNGs!). Since store zip sets mirrorMode()='load', bankArtFor would
  mirror _l from _r if `bank_<stem>_r.png` were present (just like turn2ArtFor), so Store bank works on _r alone. Meanwhile
  `_resolve_species_files` (:560-569) prices BOTH bank `_r` and `_l` -> 5 of 7 Store starter species (yellow_tang, moorish_idol,
  humuhumu, queen_angelfish, green_chromis) mis-price as `mode='add'` with deltas 33654/73452/40215/54632/22374 while
  `package.py --store --selftest` still passes (stock selftest blind spot proven!). Candidate (add `bank_<stem>_r.png` to
  allowlist + price only `bank_<stem>_r.png` in _resolve_species_files, matching turn2 1-file store pattern):
  zip 3505945 -> 3617957 B (+112012 B), headroom 282043 B (275.4 KiB) vs 204800 B floor (77243 B above floor), selftest_store PASS
  rc=0, ALL 7 starter species now `already-bundled delta=0`, non-starter achilles_tang delta drops 195379 -> 178657 (still
  fits_ceil True / fits_floor False on both stock and candidate — pre-existing), store sim boot `booted=True crashed=False
  failed_loads=0`, store-mode loader (real store main.brs mirrorMode=load, releaseMode=true) loads all 5 starter bank species
  with 2/2 regions matching fishArtRow dims (kib=698), 6/6 missing-art calls return invalid without phantom charge; omitting
  bank PNGs flips test to STOREBANK_LOADER_FAIL (negative control caught). Held UNINSTALLED pending human word; preparing
  VERIFY-81 card after Z-40 corroborates. S-38 (steers handoff) on strixite also running.

- **S-38 + Z-40 CROSS-CONFIRM + V-81 ON /verify.html (2026-12-23 ~07:26):**
  S-38 (strixite) reproduced bank->steerFish handoff proof on sha-pinned script (all 10 literals, RC=0, fish_behavior.brs sha unchanged): stock bankSurvivedFlip=0 wrongBankArtTicks=0; flip-clear mutant bankSurvivedFlip=48 yet still wrongBankArtTicks=0 (face-keyed dkey forces repaint); teeth control wrongBankArtTicks=4908==bankBranchTicks. Z-40 (z13) independently reproduced STORE_BANK_AUDIT_PASS (`STORE_AUDIT_CAND zip_bytes=3617957 headroom=282043 min_floor=204800 bank_r_in_zip=5 l_png_in_zip=0 selftest_exit=0`, STORE_SIM_BOOT booted=True crashed=False failed_loads=0, POS STOREBANK_LOADER_PASS, NEG STOREBANK_LOADER_FAIL negative control caught, RC=0, tools/package.py sha256 unchanged `a07dbb96...`).
  Filed V-81 (`store-starter-bank-81`) on /verify.html via /tmp/apply_v81.py (all checks run in memory BEFORE writing review_page.py; two failed pre-check drafts cleanly refused write and removed new fixture). Found readability scanner law from `readability_metrics.py:77,148`: sentences only split at `.`+space+CAPITAL letter, and "similar length" = within 3 words (3 consecutive pairs <=3 words apart flags cadence) — 4 lowercase-initial glossary lines had chained or clustered lengths until capitalized and length-varied. Final V-81 grade 6.8, ease 68.5, max 21 w/sentence, 0 undefined jargon; `review_page --check` PASS (108 cards, prose-guard 0); `card_number_audit --sweep` real CLI 5 `pass` cards + 5 `pass` entries, 0 missing/skipped; served verify.html == disk byte-identical; root eyeballed V-81 card screenshot (image naturalWidth 1280 loaded). Commit plan updated C1=42 C2=41 C3=3 C4=8 (94 staged) + 1 excluded = 95 live porcelain, all 4 dry-runs index sha unchanged. `tools/package.py` left UNMODIFIED (sha unchanged) — Store bank bundle fix is V-81 choice B awaiting human word. FULL12 + Z-41 served-link wave next.
- Dispatching post-V-81 witness wave (2026-12-23 ~07:28): S-39 FULL12 (--full under single flock on strixite + non-vacuous
  5-pass-line hub audits) and Z-41 (sha-pinned served 5-open-card identity check on z13, no lock/browser). Zero repo
  edits after S-39 snapshot until it returns. Open items now 5 on /verify.html (V-77..V-81).
- FULL12 (S-39) + Z-41 PASSED; V-79 bank peak KiB aligned to 18-species measurement (2058 KiB) (2026-12-23 ~07:34):
  S-39 FULL12 `check_all: PASS (117 pass, 0 fail, 0 n/a)` (RC=0, stderr 0 B, hub-evidence/bank-art/store-pkg-selftest PASS,
  GIT_DIFF_EMPTY=True, post-suite `--check` 108 cards + `card_number_audit --sweep` 5 pass lines). Z-41 served hub check
  PASS (5 badges, 7 images, 5 fixtures == disk, 5 fragments resolve). Z-42 read-only audit predicted 18-species bank peak
  2058 KiB / mid 1114 from source formula (tk = 2*int(bitmapBytes(rawR)/1024)) and confirmed NTC anchors valid.
  Root re-ran test_night_tint_candidate.py on current 18 bank stems under flock (`RC=0`, `NTC_SUITE_PASS`): cand
  `NTC_TEST PASS dayPeakKiB= 2058 nightPeakKiB= 2058 endKiB= 0`, mix `midKiB= 1114 expMid= 1114 ... fishArtBytes` peak
  2107392 (=2058*1024), stock negative `NTC_TEST FAIL peaks= 2058, 2058, 2058`. Updated V-79 card prose (2058 KiB) and
  `night_tint_factors_v1.txt` / `bank_threshold_menu_v1.txt` (`BANK_CACHE_KIB_FULL_18_SPECIES = 2058`, history 2106
  explicitly labeled) via pre-validated in-memory gate (fixtures rolled back on any failure). `review_page --check`
  PASS (108 cards), `card_number_audit --sweep` 5 pass cards + 5 pass entries, served verify.html == disk byte-identical,
  plan coverage still exact (95 porcelain, paths unchanged). Dispatching S-40 FULL13 (--full under single flock) and
  Z-43 NTC18 reproduction (under same flock so serializes with zero CPU overlap). Zero repo edits after S-40 snapshot.
- FULL13 (S-40) + Z-43 NTC-18 BOTH GREEN (2026-12-23 ~07:38): S-40 `check_all: PASS (117 pass, 0 fail, 0 n/a)` on V-79 2058-KiB
  aligned tree (RC=0, stderr 0 B, hub-evidence/bank-art PASS, GIT_DIFF_EMPTY=True, `--check` 108 cards, `cna` 5 pass lines
  non-vacuous). Z-43 independently reproduced `NTC_SUITE_PASS` on sha-pinned script under shared flock: `dayPeakKiB= 2058
  nightPeakKiB= 2058 endKiB= 0`, stock `NTC_TEST FAIL peaks= 2058, 2058, 2058` (negative control), `source/main.brs` sha256
  `e3b26550...` unchanged. Tree is now fully green on exact bytes; all open items (V-77..V-81) verified. Next: commit-safety
  integrity audit (HEAD history prefix preservation + index/plan check) on both submachines; all product/promotion/publish
  lanes then genuinely gated on human words only.
- Commit-safety pre-audit note (2026-12-23 ~07:40): fixed self-match in /tmp/commit_safety_audit.py string guard
  (`'git add -A' not in sh` matched its own '# Never git add -A.' comment header — same class as pgrep/pkill self-match;
  fixed to scan non-comment lines only). Audit script itself writes nothing and runs git add ONLY with --dry-run.
- NEW NON-GATED VERIFICATION WAVE (2026-12-23 ~07:45 — ALL /tmp ONLY, ZERO repo candidate promotions):
  (1) Roku art-budget (V-36) + bankArtFor/turn2ArtFor lifecycle integration (`tmp/overnight/bank_budget_lifecycle.py`,
      author run twice byte-identical, RC=0 `BUDGET_LIFE_SUITE_PASS`):
      - Real unmodified 40/37 MiB budgets on ALL 23 catalog species through real `artJobStep`/`activateSpecies`/`bankArtFor`/
        `turn2ArtFor`/`releaseArt`/`dropArtSet`: `failedJobs=0`, `bankLoaded=18`, `bankMissing=5`, `peakBankKiB=2058`,
        `peakFishArtBytes=36334912` (~34.66 MiB — 5.35 MiB below the 40 MiB budget trigger; `over_budget` events=0),
        zero accounting/orphan/refund violations (`viol=0`), full drain `endBankKiB=0 endTurn2KiB=0 endFishArtBytes=0
        drainZeroOK=true` (zero leaked KiB).
      - Forced budget-pressure run (zip-only 14/11 MiB test thresholds to trigger V-36 retirement loop): `over budget`
        printed 19 times, `artDrops=23`, deferred `releaseArt` calls 8, `viol=0` exact accounting (`fishArtBytes ==
        sum(artSets.bytes)+turn2KiB*1024+turnKiB*1024+bankKiB*1024`) and orphan checks throughout, `drainZeroOK=true`.
        Post-activation law checked is the real V-36 hysteresis law (`fishArtBytes <= artBudgetBytes()` whenever
        `liveOrder > 4` immediately after `activateSpecies`; `artRetireTargetBytes` is trim target only once over trigger).
      - Negative control mutant removing `ctx.bankKiB * 1024` from `fishArtBytes` (bank memory invisible to budget
        controller): caught with `viol=69` all `fishArtBytes-mismatch` (`BUDGET_MUTANT_CAUGHT=True`).
  (2) Full unmodified `package.py selftest_store(run_boot=True)` on stock vs V-81 Option B candidate
      (`tmp/overnight/store_v81_full_selftest.py`, author RC=0 `ST_V81_SELFTEST_BOOT_SUITE_PASS`):
      - stock: `selftest-store: PASS (55 entries, 3505945 B ...)` and package's own offline brs-node boot PASS
        (`boot_exit=0 has_boot_pass=True`, booted=True crashed=False failed_loads=0).
      - candidate V-81 (in-memory monkeypatch only, repo `tools/package.py` sha unchanged): `selftest-store: PASS
        (60 entries, 3617957 B ...)` and offline brs-node boot PASS (`boot_exit=0 has_boot_pass=True`).
      - negative control (candidate allowlist also drops `turn2_yellow_tang_r.png`): `selftest_store` fails with exit 1
        `selftest-store: FAIL` and exact line `- Store archive missing starter asset: images/fish/turn2_yellow_tang_r.png`
        (`ST_V81_REPO_UNTOUCHED=True`).
  Dispatched S-42 (strixite) and Z-45 (z13) sha-pinned pure execution in /tmp to independently corroborate both.
- S-42/Z-45 cross-confirmed (BUDGET_LIFE_SUITE_PASS on strixite + ST_V81_SELFTEST_BOOT_SUITE_PASS on z13 — root verified logs on disk with standalone verifiers, both RC=0, repo sha/porcelain unchanged). S-43 also verified summary page (SUM_AUDIT_PASS: served==disk, 16/16 links 200, 0 stale phrases).
- New V-80 Option B end-to-end BrightScript runtime pre-test (`tmp/overnight/test_tone_candidate_runtime.py`, author run twice RC=0 `TONE_RT_SUITE_PASS`, all /tmp): rebuilds 18-species tone-matched candidates into /tmp via bank_tone_match.py (gates 0 fails, files_written=36, after_max=0.48), packs ONLY candidate bank PNGs in sim zip with stock source/*.brs, and runs real bankArtFor + bankPose + draw branch on all 18 species x climb/dive x face 1/-1: `loadOk=18 regionDimBad=0`, `trials=72 poseEngaged=72 drawDimOk=72 badCell=0`, `bankKiB=2058` (uncompressed RGBA memory invariant exact). Dispatching S-44 (strixite) and Z-46 (z13) independent /tmp corroboration. Candidates still unpromoted awaiting V-80 human word.
- S-44 + Z-46 TONE-MATCHED CANDIDATES END-TO-END BRS RUNTIME BOTH GREEN (2026-12-23 ~07:48): S-44 (strixite) and Z-46 (z13)
  independently reproduced `TONE_RT_SUITE_PASS` (`RC=0`, `VMISS=[]`, `VOK`) on sha-pinned script into separate /tmp dirs:
  18 candidate bank sheets loaded via real `bankArtFor` (`loadOk=18 regionDimBad=0`), 72 real `bankPose` engagements across
  climb/dive x face 1/-1 all engaged with correct cell (`poseEngaged=72 drawDimOk=72 badCell=0`), `bankKiB=2058` exact,
  candidate static gates `bank_art_fails=0 art_gate_fails=0 files_written=36` and `after_max_abs_luma_vs_swim=0.48`. Root
  re-ran `/tmp/verify_trt.py` on both logs on disk — both PASS. V-80 Option B now pre-verified end-to-end in runtime and
  static gates; candidates remain in /tmp ONLY (repo images/ untouched, porcelain 95, images/fish 36 unchanged).
  All unblocked verification lanes complete; submachine slots idle pending explicit human words (V-77..V-81 verdicts,
  commit and push, build and deploy), with zero-token singleton watcher active.
- New non-gated verification wave 2 (2026-12-23 ~07:56 — /tmp only):
  (a) `lib_boot.brs` functions UNCOVERED by `lib02_s3b_sim.py` (verified 0 references there): libManifestCompatible (10 cases),
      libTierRank (6), libSafeRelPath (8 unsafe/3 safe), libResolveArtPath (pkg fallback / missing "" / traversal "" /
      scheme arg "" / real cachefs hit / cache-blob-missing fallback to pkg:/), libWriteCacheFile real atomic `.part`->Rename
      cachefs promotion (works on brs-node via roByteArray.WriteFile — earlier WriteAsciiFile on cachefs failed, roByteArray
      path succeeds; all test blobs + index.json cleaned and verified `CLEANUP ok=true`), libPruneEvictedIndex mixed
      present+missing pruning, libCollectManifestEntries manifest path-injection filter (`../../escape.png`, `pkg:/`,
      backslash, empty, non-string file ALL excluded on stock: `allCount=4`, `unsafeInAll=0`; skipBundled skips bundled
      `yellow_tang_r.png`; maxFiles=1 cap; tierOrder puts 'low' before 'high'). Planted mutant removing `..` guard in
      `libSafeRelPath` flips EXACTLY 3 checks to false (`SAFEPATH`, `COLLECT_FILTER` with `../../escape.png` admitted into
      download list `unsafeInAll=1 allCount=5`, and `WRITE_GUARDS` on `../evil.bin`) while other 7 stay true — proving
      `..` guard protects validator, manifest download list, and cache-write path simultaneously. Script
      `tmp/overnight/libboot_manifest_security.py` author run twice byte-identical, RC=0 `LIBBOOT_SECURITY_SUITE_PASS`.
      Note BrightScript traps learned: `aa1 = aa2` on two AAs throws Type Mismatch ("Operator '=' can't be applied to
      Object and Object"), and `print "x="; b` prints `x=true` (no space) for booleans but `x= 1` (space) for numbers.
  (b) `ceiling_hue_probe.py` fixed DEFAULT URL (`DEFAULT_URL = "http://127.0.0.1:8091/tools/webgl/index.html"`, `strip_live_reload`
      armed) never live-run without `--url` since our fix. Root author run WITHOUT `--url` (`--record /tmp/.../record.txt`
      outside watched tree, single flock) gave `RC=0`, `err.log` 0 bytes, page-read `uTop` `0x8630f0` (sRGB [134,48,240],
      hue 266.9, sat 0.8), `additivity ... exact in every band`, `WHAT THIS MEASURES` printed (control-gated block — restore
      residual <=0.5 and arms non-identical), porcelain 95 unchanged. water.js served curl confirms `0x8630f0`.
  Dispatched S-45 (ceiling default URL live under single flock on strixite) and Z-47 (libboot security pure /tmp on z13).
- Z-47 + S-45 cross-confirmed (2026-12-23 ~07:59): Z-47 (z13) independently reproduced `LIBBOOT_SECURITY_SUITE_PASS`
  (`LBSV_ERRORS []`, `LBSV_OK`, RC=0, lib_boot.brs clean vs HEAD, porcelain 95 unchanged) — libSafeRelPath `..` guard proven
  to protect validator + manifest download list + cache write path simultaneously (mutant flips exactly those 3 checks).
  S-45 (strixite) ran `ceiling_hue_probe.py` WITHOUT `--url` under single flock (fixed default URL `127.0.0.1:8091` verified
  live): RC=0, CEILV_ERRORS=[]/CEILV_OK, 0 B stderr, page-read uTop 0x8630f0, additivity exact, porcelain 95 unchanged.
  Checked `settings_test.py` coverage in `check_all`: QUICK/`--full` run ONLY `--selftest` (static checks), while live
  `brs-node` no-flag settings proof runs ONLY under `--release` (`check_all.py:629`, docstring `settings_test.py:21`).
  Root ran `.venv/bin/python tools/sim/settings_test.py` (no flag) author-side -> `RC=0`, `SETTINGS PASS (18 lines, 9 credit
  tokens verified, SettingsScene.xml OK, natural=True)`, writes only `tempfile` scratch, porcelain 95 unchanged.
  Also `tools/sim/sway_rate_test.py` is NOT named in `check_all.py` at all (unwired scenery sway regression S1-S5 on
  `images/scenery/manifest.json` + `main.brs`): pure Python read-only, author ran twice `rc=0` identical stdout, stderr 0 B,
  `sway_rate_test: PASS` (`PASS S1` x4, S2 9/9 identity clocks, S3 0 out-of-region frames, S4 max advance 1, S5 16/16 distinct,
  5 of 10 instances rates [0.93, 0.96, 1.0, 1.045, 1.07]). Dispatching S-46 (live settings no-flag proof) and Z-48 (sway law).
- S-46 + Z-48 cross-confirmed (2026-12-23 ~08:02): S-46 live release-only `settings_test.py` no-flag brs-node proof PASS
  (`SETTINGS PASS (18 lines, 9 credit tokens verified, SettingsScene.xml OK, natural=True)`, RC=0, porcelain 95 unchanged);
  Z-48 unwired `sway_rate_test.py` PASS (all 8 PASS lines, 0 stderr, SHAS_UNCHANGED, porcelain 95). Root verified logs on disk.
  New unwired verifier: `tools/sim/pyaw_laws.py` (FISH-MOVE-02 L0/L1/L3/L4 partial-yaw per-fish telemetry laws — NOT in
  `check_all.py`). Built driver `tmp/overnight/pyaw_law_verify.py` running REAL production `pyawPose` + `steerFish` +
  `stepTurn2` in brs-node (3600 ticks x 10 fish) emitting real `[pyaw]` lines (never hand-authored sim lines), feeding
  unmodified `pyaw_laws.py`: real log `LAWS: PASS` rc=0 with non-vacuous counts `pyawrun: fish 8 eng 13 chg 32 rel 11
  flip-exit 2` (13 L1 engages, 32 L3 cell changes, 26 L4 non-eng events); planted-violation copy of log caught by
  `pyaw_laws.py` with rc=1 `LAWS: FAIL` and exact `L1 eng id88881 deg=5`, `L3 chg dwell ... dt=0.050`, `L4 orphan` lines.
  Author rc=0 `PYAW_LAWS_SUITE_PASS`, porcelain 95 unchanged. Dispatching S-47 (strixite) and Z-49 (z13) independent runs.
- S-47 + Z-49 cross-confirmed (`pyaw_laws.py` unwired FISH-MOVE-02 telemetry laws on real pyawPose brs log both PASS
  with L1/L3/L4 negative controls caught, porcelain 95 unchanged).
- Next non-repeating pair (unwired tests neither in check_all.py): S-48 runs `tools/fish-3d/test_prep_fish_skin.py`
  (4 skin keying/leveling/rotation/bg-field laws L1-L4 with built-in control baselines: shard chase 389 vs 250 crop,
  bleach control 199 vs 91 luma, tip shear 0.913 vs 0.947 coverage, flat key split 0.581/0% dark vs bgfield 1.271/22.62%,
  determinism PNG byte-identical — author ran twice byte-identical stdout, rc=0 `0 law(s) failed`, tempfile only,
  porcelain 95 unchanged). Z-50 runs `octo_scare_law.py` reference-model equivalence on `octoScare` in
  `source/fish_behavior.brs` (0 name references in tools/sim/*.py — untested; `octoScare` has zero Rnd so exact Python
  reference mirror; 14 fish states, 8 pushed inside circle, 6 protected by prey/calm/box/circle guards, threat<0.05
  early return and invalid octo no-op all 0 mismatches; circle-gate mutant `if d2<R*R`->`if true` pushes EXACTLY the 2
  corner fish -> `mainMismatch=2 touched=10` caught). Author twice byte-identical `OCTO_SCARE_SUITE_PASS`.
- Z-49/S-47 pyaw closed + dead-code catch before dispatch + new pair (2026-12-23 ~08:11):
  Z-49 returned PASS matching disk check — pyaw_laws unwired verifier cross-confirmed on both submachines.
  Discipline catch BEFORE dispatch: drafted `octoScare` test then grepped call sites — `octoScare`, `initOctopus`,
  `updateOctopus` are DEFINED in `fish_behavior.brs` (2799, 2542, 2608) but NEVER CALLED anywhere in `source/` or
  `components/` (parked octopus code). Refused to spend submachine lanes testing dead code or imply TV behavior.
  Replaced with LIVE-CALLED untested subs `territoryThink` (called `fish_behavior.brs:1381`) and `hideNear` (called
  :125, :2075, :2379), both 0 name references in `tools/sim/*.py`. Also learned `brs-node` `Rnd` IS time-seeded per
  process (hideNear 0.85 gate draws varied hiddenCnt 7-9 across 4 runs) — designed stock assertions as seed-independent
  properties (protBad=0, wrongSpot=0 vs Python nearest-hide mirror, hold in [2.5,5), hidings==hiddenCnt, noBestClean)
  and mutant assertions with deterministic gates (bypassed Rnd inside mutant) so 4/4 author runs across varying
  random draws returned `RC=0` `TERRITORY_HIDE_SUITE_PASS` (direction-filter mutant flips T3 no-target -> claims
  behind-far zone; nearest-spot mutant forces wrong hide with wrongSpot>0). Dispatched S-48 (`test_prep_fish_skin.py`
  unwired 4-law skin battery) on strixite and Z-50 (`territory_hide_law.py`) on z13.
- S-48 + Z-50 cross-confirmed + next two distinct live task-steer lanes (2026-12-23 ~08:18):
  S-48 (`test_prep_fish_skin.py` unwired skin battery) PASS and root-verified via verify_prep.py on disk; Z-50
  (`territory_hide_law.py` territoryThink/hideNear) PASS and root-verified via verify_th.py on disk.
  New parallel non-overlapping suites on two DIFFERENT live untested task-steering subs (`taskSteer` and `guardSteer`,
  both 0 name references in `tools/sim/*.py`, live-called via `steerFish:294` -> `taskSteer` and `taskSteer:1453` ->
  `guardSteer`): S-49 runs `task_steer_law.py` (10 graze/pick/clean steering checks x stock + 2 separate mutants —
  graze mouth px mutant flips EXACTLY GRAZE_APPROACH+GRAZE_PECK, pick eat-threshold mutant flips EXACTLY PICK_EAT;
  author twice byte-identical RC=0 `TASK_STEER_SUITE_PASS`, seed-independent reference formula checks). Z-51 runs
  `guard_steer_law.py` (6 guard chase/patrol/intruder-filter/cooldown/expiry checks; 10-decoy eligibility gauntlet before
  1 valid intruder; scan-guard mutant chases decoy 2001 vs valid 2999 and flips EXACTLY INTRUDER_FILTER; author twice
  byte-identical RC=0 `GUARD_STEER_SUITE_PASS`; root grep-confirmed raw brs logs chasedId 2999 stock / 2001 mutant).
- S-49 + Z-51 cross-confirmed; witness-scope and summary hygiene verified (2026-12-23 ~08:21):
  S-49 (strixite `task_steer_law.py`) PASS (`TSV_ERRORS=[]`, `TSV_OK`, 30 ordered checks across stock + 2 mutants verified);
  Z-51 (z13 `guard_steer_law.py`) PASS (`GSV_MISSING=[]`, `GSV_OK`, raw chasedId stock 2999 vs mutant 2001). Both root-checked
  on disk via standalone verifiers. Ledger clean (`no active/unacknowledged lanes`), porcelain 95, `fish_behavior.brs` sha
  `71f2ef...` unchanged. Measured witness-scope proof vs FULL13 (`rc.txt` at 07:32:39): among ALL 95 porcelain paths, ONLY
  `tools/webgl/coord/opencode.md` (journal prose) has mtime after FULL13; **0 non-journal tracked/dirty files modified**
  since FULL13 ran green 117/117 (and no suite/witness was running during those journal-only appends -> witness-scope law
  covers current tree). `handoff_check` PASS (`0 landing day(s) unrecorded`). Updated gitignored summary.html with a plain
  "Extra non-suite proofs run overnight on both submachines" card (16 links all HTTP 200, served==disk, SUM_AUDIT_PASS
  markers/stale checks green). All unblocked lanes complete; submachine slots idle on human-gated items only, watcher active.
- NEW FINDING — Chromium 155 LNA blocks `turn_film_driver.js` cross-origin shot POSTs (pitchbank_film fails stock; candidate pre-tested in /tmp, NOT installed) (2026-12-23 ~08:28):
  Running `pitchbank_film.py yellow` live (default `--port 8091`, `--shot-port 8082`) failed `RC=1` with
  `playwright Error: Page.evaluate: TypeError: Failed to fetch` inside `turn_film_driver.js` `filmPosture` `fetch('http://127.0.0.1:8082/shot?name=...')`.
  Root minimal Playwright diagnostic on same origin (`http://127.0.0.1:8091/tools/webgl/?bake=yellow...`, `strip_live_reload` on) reproduced exact failure and captured Chrome console:
  `Access to fetch at 'http://127.0.0.1:8082/shot?...' from origin 'http://127.0.0.1:8091' has been blocked by CORS policy: Permission was denied for this request to access the 'loop...` (`net::ERR_FAILED`).
  Diagnosis: Chromium 155 **Local Network Access (LNA)** permission gate (newer than `shot_server.py` comment era Chrome>=138). `shot_server.py` itself is HEALTHY: direct Python `urllib` POST with `Origin: http://127.0.0.1:8091` got HTTP 200 + full CORS headers (`Access-Control-Allow-Origin: *`, `Access-Control-Allow-Private-Network: true`) and wrote `.png`+`.id` (probe files cleaned). `serve.py` HTML sent no COEP/CORP headers (`{}`). `check_all` never runs `pitchbank_film.py`, and `window.grab()` used by witness_pass posts same-origin to `serve.py` (which is why witnesses never hit cross-origin LNA!).
  Measured candidate fixes on Chromium 155 (lightweight page on `127.0.0.1:8091` origin, all 3 gave HTTP 200 on cross-origin POST):
  (a) launch flag `--disable-features=LocalNetworkAccessChecks` (also works combined with `,PrivateNetworkAccessChecks`);
  (b) `context.grant_permissions(['local-network-access'], origin='http://127.0.0.1:8091')` (`local-network` is NOT a valid permission name — Unknown permission error; exact name is `'local-network-access'`).
  End-to-end pre-tested candidate (`/tmp/pb_lna_cand_sub.py` monkeypatches `browser_args.chromium_args` IN MEMORY ONLY to append `--disable-features=LocalNetworkAccessChecks`, runs unmodified repo `pitchbank_film.py` main): **PASSES `GATES PASS | anchor drift 0`**, `negatives 11`, `shader/page errors []`, all 11 poses `status=200 edge=0`, `pivot=[1600,900]` all 11, `11` PNG + `11` `.id` moved to `/tmp` out dir, **0 `B-posture-yellow*` leftovers in `shots/`**, `pitchbank_film.py` sha `bf8b9a96...` unchanged, porcelain 95 unchanged!
  A/B harness `/tmp/pb_lna_ab.py` author-run under single flock gave `RC=0` `PB_LNA_AB_SUITE_PASS` (`PBLNA_STOCK rc=1 lna_fetch_error_repro=True` and `PBLNA_CAND ... cand_ok=True`). Held UNINSTALLED in repo awaiting human word (`"fix film LNA"` — options: add `--disable-features=LocalNetworkAccessChecks` to film launcher `chromium_args` or grant `local-network-access` permission on film browser contexts). Dispatched S-50 on strixite to independently verify A/B under flock and Z-52 on z13 for disjoint taskSteer transition laws.

- Disjoint task transition laws (`tmp/overnight/task_transition_law.py`, author 4/4 runs `RC=0` byte-identical `TASK_TRANSITION_SUITE_PASS`):
  Covers 8 branches NEVER touched by `task_steer_law.py`: clean phase 0 arrival (`d<10*sc` -> phase 1, calm=true, fear=0), clean
  slow-approach (`10*sc <= d < 80*sc` exact `sp` slowdown formula), clean phase 0 abort timeout (`t.t>16` -> pitch cleared,
  frame=-99, cleanCD [60,120)), clean phase 1 completion (`cleans+1`, pitch cleared, endTask), graze phase 0 arrival (`d=4.0`
  -> phase 1, dur [2.4,4.6), grazeT==dur), graze phase 0 abort timeout (`t.t>14` -> `spot.busy=false` freed, grazeT=0,
  `ctx.grazes` stays 0 so aborted != completed), pick food `g.y` vs `baseY` (`food=true` uses `g.y` with decoy `baseY=950`),
  and clean hover STRICT `t.t > t.dur` equality boundary (`t.t == dur` must NOT complete). Mutant `>`->`>=` in clean hover
  flips EXACTLY `CLEAN_STRICT_BOUND` to false (other 7 stay true). Z-52 dispatched on z13 to corroborate.
- S-50 + Z-52 cross-confirmed + instrument control catch + next pair (2026-12-23 ~08:31):
  S-50 independently reproduced `PB_LNA_AB_SUITE_PASS` (`PB_LNA_AB` A/B under flock, stock `rc=1` LNA fetch error, candidate
  11 poses pass `GATES PASS | anchor drift 0`, 0 shots leftovers, `pitchbank_film.py` sha unchanged) and root verified
  with `verify_pblna.py` on disk. Z-52 reproduced `TASK_TRANSITION_SUITE_PASS` (8 disjoint taskSteer transition checks,
  strict-boundary mutant exact 1-flip) — root verified on disk.
  Instrument control catch while testing LNA blast radius: on a `.js` text-viewer page (`water.js`) stock cross-origin
  fetch to `:8082` SUCCEEDED (`stock_blocked=False`) — `water.js` did NOT trigger Chromium 155 LNA permission gate,
  making that first control non-discriminating (`LNA_BLAST_SUITE_FAIL`). Root A/B on 3 URLs proved HTML documents
  (`/tools/webgl/index.html` and `/tools/webgl/?bake=yellow...`) get LNA-blocked (`ok=False Failed to fetch`) while
  `water.js` text viewer passes (`status=200`) despite same reported `location.origin`. Switched audit page to real HTML
  `index.html`: now stock `stock_blocked=True` on ALL 3 launch configs AND both candidate routes work (`flag_ok=True`,
  `perm_ok=True`) -> `LNA_BLAST_SUITE_PASS` (`RC=0`). Shows value of negative controls on instruments!
  Static source-string inventory (named heuristic): 3 launcher scripts contain `chromium_args` literal vs 6 without —
  central-only `chromium_args` flag fix would NOT automatically cover raw-args launchers (`moray_film_run.py`, `eel_film_run.py`
  proven raw `ARGS` launchers in runtime tests); however `grant_permissions` route works on stock launches of all 3 and
  launch-flag route works when applied per launch. Dispatched S-51 (LNA blast audit on strixite under flock) and Z-53
  (`pure_color_time_plankton_law.py` on z13: `fanLift`/`liftedSheetColor` zero prior Python test refs, live-called lift at
  `main.brs:309` & `fish_behavior.brs:2318`; `planktonRegionIdx` live-called at `environment.brs:155,291,293`; `fmtHour` —
  693 plankton vectors + 72 lift channel vectors incl. coolDim day/dusk/night & alpha + 25 fmtHour rounding cases, zero Rnd,
  author twice byte-identical, 3 single-fn mutants each flip exactly their 1 group).
- S-51 + Z-53 cross-confirmed (LNA blast + pure lift/fmtHour/plankton) (2026-12-23 ~08:36):
  S-51 independently reproduced `LNA_BLAST_SUITE_PASS` (all 3 launch configs stock_blocked=True, flag_ok=True, perm_ok=True,
  0 zz_blast leftovers, browser_args.py sha unchanged) — root verified via verify_lnab.py on disk. Z-53 reproduced
  `PURE_CTP_SUITE_PASS` (lift/fmtHour/plankton 4 cases + 3 isolated mutants, source shas unchanged) — root verified on disk.
  Next two zero-Rnd pure reference batteries (all functions 0 refs in any tracked .py — git ls-files scan):
  - S-52 `meta_bytes_law.py` (strixite): turn2MetaFor (12 keys parsed from source + 5 default cases), turnCapCell (12 cases),
    artJobBytes (6 bitmap combos), sceneBytes & sceneSpriteCount (4 mixes), visitorBytes (all 8 hasRaw/hasBm/bmIsRaw combos
    with raw=9600B vs bm=14000B distinct sizes so double count differs; `not v.bmIsRaw` mutant caught isolated on VISITOR_BYTES).
  - Z-54 `solar_pure_law.py` (z13): acosDeg (13 cases), dayOfYear (18 dates cross-checked against Python datetime Gregorian
    calendar — 1900 non-leap/2000 leap/2100 non-leap/2400 leap), sunTimes (25 NOAA trig cases with pre-asserted branch counts
    polarHi=4 polarLo=4 wrapRiseNeg=3 wrapSetGt24=2), localHour (3 branches incl. multi-wrap & mock clock 14:30:15), scaleColor
    (40 cases), bgParamsDiffer (13 truth cases). Both scripts author twice byte-identical RC=0.

- Two pure Python math/gate law batteries pre-tested root-side for Z-55 and S-53 (2026-12-23 ~08:47, zero file writes, <1 s each):
  (a) `tmp/overnight/fishcore_math_law.py` — in-memory `exec(compile(src,...))` of `tools/fish-render/fishcore.py` per case.
      5 reference/geometric law groups x 6 cases: HASH_EQ (scalar `hash2` vs uint32 array `hash2` bit-exact across 310 (i,j)
      pairs incl. negative/±2^31 ints x 8 seeds incl. negative/2^40 + 40x40 broadcast grid — NumPy 2.x raises OverflowError on
      `np.asarray(-5, dtype=uint32)` for Python scalar ints but wraps cleanly on int64 ndarrays; scalar branch uses pure Python
      ints, so arrays are int64 ndarrays and scalar calls pass Python ints); VALUE_NOISE (3 paths proven entered by asserted
      lattice-span inequalities before calling: separable meshgrid table, non-separable scatter index-table with freqB=1.5 on
      [-2,4] so ni*nj*4 < 2500, direct 4-corner fallback on wide small 2D/1D + exact integer-lattice corner equality vs pure-
      Python smoothstep/hash2 mirror); CATMULL (open `(N-1)*n+1` & closed `N*n` lengths, `out[i*n]==pts[i]`, open last `pts[-1]`,
      collinear straightness, non-vacuous bend off chord); POLY_DIST (non-neg/finite, brute-force point-to-segment ref <1e-4,
      near-zero on curve, perpendicular monotonicity & `|y|` law); SCALE_FIELD (triangular lattice translations `(a,0)`,
      `(a/2,h)`, `(1.5a,h)` invariance of dx/dy/edge <1e-9 on knife-edge-filtered grids — `(0,h)` is NOT a lattice vector —
      `edge>=0`, `rnd in [0,1]`, rnd changes under lattice translation). 5 in-memory mutants each flip ONLY their own group;
      author twice rc=0 byte-identical (`FC_IDENTICAL`) ~0.67 s/run.
  (b) `tmp/overnight/caustics_gate_law.py` — in-memory `exec` of `tools/fish-render/scenery/caustics_gate.py` (`__name__` non-main).
      3 groups x 4 cases: COMP_XEXT (pure-Python BFS 8-connectivity ref with exact top-12-by-size mirror — diagonal corner-touch
      pair proves 8-connectivity, cross-blob bar-vs-square case where span source != area source — `out_span = span` mutant
      caught); LAW_FAILURES (independent Python mirror of exact format strings/order, `ok` second in dicts, non-alphabetical
      extra tags; 23 one-at-a-time flips each exact 1-line match, all-true `[]`, missing extra keys `[]`, all-false exact 23-item
      list — `L2_edges` block-drop mutant caught isolated); STRAND_W (pure-Python brute-force Euclidean EDT <1e-12 on 6 arrays,
      all-below-threshold `0.0`, isolated pixel `2.0`, 5-row bar `w5>3.0` & `w5>1.5*w1` vs 1-row bar `w1==2.0` — author-test caught
      and fixed initial wrong `w5 > 2*w1` inequality — factor-2-drop mutant caught isolated). Author twice rc=0 byte-identical
      (`CG_IDENTICAL`) ~0.3 s/run. Standalone verifiers `/tmp/verify_fishcore.py` and `/tmp/verify_cg.py` author-tested exit 0 on
      real logs AND exit 1 on tampered logs. Briefs Z55_FISHCORE and S53_CAUSTICSGATE written and verified on disk before dispatch.

- Z-55 + S-53 BOTH returned PASS and root-verified on disk (`verify_fishcore.py` / `verify_cg.py` -> MISSING=[], VERIFY_OK;
  porcelain 95, target shas unchanged; ledger acked both). Immediately backfilled both freed slots with disjoint follow-on batteries:
  (a) S-54 `tmp/overnight/fishcore_geom_extra_law.py` (strixite) — 6 REMAINING `fishcore.py` pure functions never covered by Z-55:
      line_dist (infinite-line zero set far past endpoints + signed side convention x=3 left=+2 right=-2 + linear formula),
      fbm (octaves 1/2/4 exact weighted-octave reference using independent Python value_noise, [0,1] bounds), smoothstep
      (cubic Hermite reference, clamps, exact t=0.25->0.15625, strict interior monotonicity), mix (vector and full-map col,
      m=0/1 boundaries, input base not mutated), ribbon (shape 2M×2 where M=(N-1)*n+1, horizontal normal +y/-y half separation,
      reversed-half pairing midpoint == centerline c[k], linear taper half-width == w0*(1-t)+w1*t, end widths 2*w0 and 2*w1,
      curved centerline pairing law), scale_lattice (12-candidate pure-Python Worley-like reference on unambiguous-winner points
      at jitter 0.0/0.18/0.3, edge>=0, rnd/rnd2 in [0,1], non-vacuity). 6 in-memory mutants each flip ONLY their group; author
      twice rc=0 byte-identical (`FCX_IDENTICAL`) 0.50 s/run. Verifier /tmp/verify_fcx.py pos+neg self-tested.
  (b) Z-56 `tmp/overnight/scenecore_pure_law.py` (z13 TEXT-ONLY) — `tools/fish-render/scenery/scenecore.py` in-memory exec:
      RIDGED (independent Python value_noise reference on octaves 1 & 4, [0,1] bounds), WORLEY (pure-Python 3x3 neighbor F1/F2/rid
      reference on BOTH `use_lut=True` and `use_lut=False` branches with predicate asserted True/False BEFORE calling!), WARP
      (2-octave fbm domain warp reference + amt=0 identity + non-trivial displacement), ELEM_COMP (`Elem` ceil sizing & pixel-center
      X/Y, painter alpha compositing, `zmode="max"` behind-loses/in-front-wins, exact linear plane normals [-2,3,1]/sqrt(14) with
      nsmooth=0, flat-field cavity==1.0 and Gaussian-pit cavity in [0.35,1] with min<0.9), WATER_RGB (WATER_DAY stops interpolated
      + independent sRGB->linear formula <1e-5, endpoint matches, strict channel monotonic decrease pre-verified from table).
      5 in-memory mutants each flip ONLY their group; author twice rc=0 byte-identical (`SC_IDENTICAL`) 0.31 s/run. Verifier
      /tmp/verify_sc.py pos+neg self-tested. Briefs S54_FISHCOREX and Z56_SCENECORE ls-verified on disk before dispatch.

- S-54 + Z-56 BOTH returned PASS and root-verified on disk (`verify_fcx.py`/`verify_sc.py` -> MISSING=[], VERIFY_OK;
  module shas unchanged, porcelain 95, ledger acked). Next disjoint pair authored & pre-tested (neither target module in check_all.py):
  (a) S-55 `tmp/overnight/build_scene_blend_law.py` (sha `8b8db2e9e6a74fe0a656bd0e2acb22b3b7b408bae9663a368d5f8f15f4abd5bf`) — AST-extracts ONLY 5 pure compositing functions from
      `tools/fish-render/scenery/build_scene.py` (`alpha_screen`, `over`, `over_gamma`, `bottom_fade`, `crop_alpha` — never executes
      module top-level `INSTANCES`/`SPRITES` assignments). Independent float64 reference laws: union alpha `1-prod(1-a_i)` with
      negative/overflowing layer offsets & order independence; linear alpha-over with `mul` tint & outside-clip bit-identity;
      sRGB-space `over_gamma` linear round-trip (`lin_to_srgb` blend then `srgb_to_lin` back) on alpha in [20,235] so missing `*a`
      mutant caught; `bottom_fade` exact uint8 match, alpha channel byte-identical, input unmutated, `px<=0` identity; `crop_alpha`
      bbox+offsets (incl stray corner, alpha=1 nonzero, single pixel, all-zero identity). 5 mutants each flip ONLY own group;
      author twice rc=0 byte-identical (`BSL_IDENTICAL`). Verifier `/tmp/verify_bsl.py` pos+neg self-tested.
  (b) Z-57 `tmp/overnight/floor_fix_pure_law.py` (sha `9025256938f2aa07dc12b15c55a84648ded53bb90e2f6de904a62cf18c06ecf3`) — AST-extracts `f1_tail`, `f2_tone`, `dark_from_occ` from
      `tools/fish-render/scenery/floor_fix.py` (never runs module, never reads PNGs). Reference laws: F1 tail independent mirror
      <1e-3, untouched columns (`e < H-1-ramp`) bit-exact & zero pad, transparent columns all zero, tail alpha strictly decreasing
      & extended RGB constant, uint8 dtype preserved; F2 tone rows screen<=tlo unchanged, bottom gray gain `(1-tmax)` exact,
      hot-pixel red-excess trim verified on POST-GAIN lum/heat (caught author mistake: source computes `lum`/`heat` AFTER `lin *= gain`,
      pre-gain `lum=0.392` dropped to `0.329 < 0.35` so initial hot vector never entered `m` — fixed with post-gain verified vector
      `heat>0.28, lum>0.35` and exact `corr` formula; R reduced, B lifted, G pure-gain exact); dark_from_occ independent ndimage
      pipeline <1e-4 on 3 parameter sets, zero occ->0, uniform occ constant, wide/down monotonicity at cap=1.
      DEAD-LINE CATCH BY MUTANT CONTROL: initial `mut_tail` no-opped `out[ex + 1:H, x] = 0` in `f1_tail` and FAILED to flip F1_TAIL
      (`mut_tail` printed `F1_TAIL=True`) — proved that line is REDUNDANT dead code in `f1_tail` because the very next loop
      `r_all = np.arange(max(ex+1,0), H+pad)` unconditionally overwrites every row `ex+1..H-1`! Historical `floor_fix.py` NOT edited
      (provenance builder, docstring forbids re-running on shipped bytes); replaced mutant with real threshold law `vis = a > 0.02`
      -> `a > 0.5` on soft-alpha fringe columns (alpha 40/255 = 0.157) which now flips ONLY F1_TAIL cleanly. Author twice rc=0
      byte-identical (`FFX_IDENTICAL`). Verifier `/tmp/verify_ffx.py` pos+neg self-tested. Briefs ls-verified before dispatch.

- S-55 + Z-57 BOTH returned PASS and root-verified on disk (`verify_bsl.py`/`verify_ffx.py` -> MISSING=[], VERIFY_OK;
  target shas unchanged, porcelain 95, ledger acked). Next pair authored & author-tested (neither in check_all.py):
  (a) S-56 `tmp/overnight/glb_matrix_law.py` (sha `9d136fa9033c4bff74f1037e0d7b184513c40c187f57d5a4c13e3683280f3d22`) — `tools/webgl/pilot/glb_bbox_parity.py` in-memory exec:
      5 groups x 6 cases: JSON_CHUNK (GLB `<II` fourcc chunks incl non-4-aligned preceding ln=7 step `8+ln`, space-padded UTF-8
      unicode payload, no-JSON `None`, <8-byte `None`); MAT_OF (identity, matrix-list copy non-aliasing, 90-deg Z quaternion
      `(1,0,0)->(0,1,0)`, 25 random TRS vs independent numpy `T@R@diag(S)` col-major `<1e-12`); MUL_MAT (20 random 4x4 vs numpy
      `@` `<1e-11`, identity both sides, non-commutativity witnessed); WORLD_MATS (9-node multi-root forest + deep chains,
      numpy parent-chain reference `<1e-10` and point transform via apply, node-order permutation invariance — group check
      injects test-local independent `mat_of`/`mul` bindings inside `ns` with try/finally restore PLUS fresh `ns` per group so
      `mat_of`/`mul` mutants do NOT bleed into WORLD_MATS — author-test caught cross-group bleed before isolating); APPLY
      (w=True point vs w=False vector translation law exact, 25 random affine matrices `<1e-12`, inputs unmodified).
      Mutants (fourcc typo, row-scale vs column-scale, wrong first factor index, reversed mul order, unconditional translation)
      each flip ONLY own group after isolation; author twice rc=0 byte-identical (`GLB_IDENTICAL`). Verifier `/tmp/verify_glb.py` pos+neg OK.
  (b) Z-58 `tmp/overnight/posture_bars_law.py` (sha `6400bde52dbd349847ab2b052e71a4c8877707ed1f40500ff90e3503a29af7db`) — AST-extracts `bank_grade`, `area_grade`, `_overlap`,
      `assert_clean` + `ast.literal_eval` constants from `posture_bars.py` (never executes font/PIL Try, never calls file-writing
      `area_loss`). 3 groups x 4 cases: BANK_GRADE (full returned dict equality vs mirror — fore/dh/dtop/dth/channel priority
      `h`>`top`>`theta`, `same_sign` suppression via `roll_of` (`c.get("roll", c["tilt"])` fallback tested explicitly with `roll`
      omitted — author run caught my g1..g4 fixtures lacking `roll` defaulting to positive tilts > SAME_SIGN=1.0 -> same_sign=True!),
      small `<SAME_SIGN` positive pair `0.5,0.8` NOT flagged same, foreshortening `min(fore)` boundary 7 vs 8, custom `tilt_of`/
      `roll_of` lambdas, non-vacuity flags all True); AREA_GRADE (full rows list equality vs mirror across 17 scenarios — bank
      branch uses `rref` vs yawref NOT `rlev` verified on `rlev=0.8, rref=1.0` (author run caught area_mods multiplier misuse
      passing 8000.0 into `base_area*mult` — fixed to `0.8` multipliers), yaw-ref `YAWREF_AREA` vs `PITCH_AREA` distinction
      `0.92` passes yaw-ref but fails pitch, exact 0.98/1.02 & 0.89/1.03 boundaries, `lo` unrounded vs `band` rounded, `old_pass`
      independent of `new_pass`); OVERLAP_ASSERT (`_overlap` half-open touching edges zero-area False vs 1px True vs symmetry,
      `assert_clean` exact 8-px margin boundaries pass vs 4 off-canvas cases raise SystemExit `text off-canvas` — mutant `t[0]<8`
      -> `t[0]<0` isolated on first margin item far from fish — plus all 3 overlap category messages and touching non-overlap pass).
      Author twice rc=0 byte-identical (`PBL_IDENTICAL`). Verifier `/tmp/verify_pbl.py` pos+neg OK. Briefs ls-verified before dispatch.

- S-56 + Z-58 BOTH returned PASS and root-verified on disk (`verify_glb.py`/`verify_pbl.py` -> MISSING=[], VERIFY_OK;
  target shas unchanged, porcelain 95, ledger acked). Next pair authored & author-tested with independent refs:
  (a) S-57 `tmp/overnight/manifest_emit_law.py` (sha `69e22d1453c20ded80f98ed5b0e60e79f6cc40948753e9b97cbaa12b86ab064b`) — unit laws for `manifest_emit.py` pure generator functions
      that `manifest_check.py` (`check_all` manifest stage) enforces on disk (`ME.emit_text` / `dims_regions` / `behavior_entry`
      patterns). AST-extracted pure functions + markers ONLY (never reads fish_manifest.json or PNGs; `behavior_facts(man)`
      always passed explicit non-empty `man` dict so `man or json.load(open(MANIFEST))` never reads file). 5 groups x 6 cases
      with fresh ns per group + reference helper injection (`behavior_entry` injects ref `fmt_val`/`fmt_list`, `update_catalog`
      injects ref `behavior_facts`/`behavior_entry` — zero cross-group bleed): FMT_LITERAL (bool-before-int `true`/`false`,
      integral floats `.0` dropped, `%g` non-integers; mutant drops bool branch so `True` -> `'True'` caught); SPLICE (first-only
      region replace with prefix/suffix identity, missing marker or missing trailing newline after GEN_END -> `SystemExit`
      `has no GENERATED marker` — mutant `if not m:`->`if False:` raises AttributeError instead of SystemExit caught by
      exception-type check; custom `pat` honored); BEHAVIOR_FACTS (`isinstance(row, dict)` short-circuit guard on non-dict rows,
      membership `'behavior' in row` includes `'behavior': {}` so `row.get('behavior')` mutant caught, only `man['fish']`
      scanned); BEHAVIOR_ENTRY (full block string vs mirror, required keys group/speed/weight SystemExit per key, default
      name underscores->spaces, `terr: 0`/`0.0` included via presence `'terr' in b` vs `b.get('terr')` mutant caught, night/bottom
      truthiness, non-ASCII `.encode('ascii')` raises UnicodeEncodeError; line is partial open-brace `{ ... weight...,` without
      closing brace per real `source/fish_catalog.brs:115-118` layout); UPDATE_CATALOG (sorted-stem order independence, existing
      `pat` region vs hand `pat_open` replacement — literal `, file: "` on ONE physical line required after stem quote so newline
      between `name` and `file` NOT matched (tested as negative boundary), 2-line catalog entry line-1 replaced + line-2
      `size...},` continuation preserved verbatim, idempotence, missing entry SystemExit, unmanaged species untouched).
      Author twice rc=0 byte-identical (`MEL_IDENTICAL`). Verifier `/tmp/verify_mel.py` pos+neg OK.
  (b) Z-59 `tmp/overnight/topology_mesh_law.py` (sha `7566fb49465243adf2a821c822f2955930a6b51efe8afb72c61f5963857eee05`) — `fish_topology_probe.py` (live `fish_gate` topology module;
      `probe()` calls first 3 directly). AST-extracted pure functions + COMP_DT, zero file I/O: TRUNK_FILTER (`axis=1` Y-height
      `h <= percentile(h, drop_pct)` vs pure-Python linear-interp percentile at fractional rank, `keep[idx].all` vs `any` mutant
      caught, subset/order & 0/50/100 monotonic laws); BOUNDARY_SHARE (pure-Python Counter reference exact tuple — single tri
      (3,3), quad (4,5) winding-invariant, closed tetra (0,6), closed octa (0,12), dup tris (0,3), sparse large indices, 80-tri
      soup — `counts>=1` mutant caught); ODD_PARITY (pure-Python Moller-Trumbore without bbox pre-cull — closed box exact
      `(1.0, 0.0)` on axes 0/1/2 grids 12/16, strictly-convex tetra `<1e-12` ref match on all 12 combos with NO clearance filter,
      open pyramid `<1e-12` ref match on all 12 combos with `odd_share > 0` and axis-2 `>0.5`; inverted parity `%2==0` mutant
      caught); ACCESSOR (pure GLB binary reader vs `struct.unpack_from` reference across all 6 componentTypes, SCALAR..VEC4
      shapes `(n,nc)` float64, packed vs `byteStride` strided structured branch, bv+a offsets & defaults, integer `normalized`
      scaling by `np.iinfo(dt).max` vs float32 never scaled — `span=1.0` mutant caught). Author twice rc=0 byte-identical
      (`TML_IDENTICAL`). Verifier `/tmp/verify_tml.py` pos+neg OK. Briefs ls-verified before dispatch.

- S-57 + Z-59 BOTH returned PASS and root-verified on disk (`verify_mel.py`/`verify_tml.py` -> MISSING=[], VERIFY_OK;
  target shas unchanged, porcelain 95, ledger acked). Next pair authored & author-tested first-try clean (both
  rc=0 twice byte-identical, BIL_IDENTICAL and SPL_IDENTICAL, zero file I/O):
  (a) S-58 `tmp/overnight/boulder_intake_law.py` (sha `88433067aaeb11b31dcc11805ff5dc9627965076a79a1a844946d7740f8e958c`) — `boulder_intake.py` (not in check_all) AST-extracted
      `front_profile` and `verdict` + literal constants (`BIG_BODY_SHARE=0.8`, `BOUNDARY_FRAC_MAX=0.05`,
      `SHARD_MIN_PARTS=5`, `SHARD_MASS_FRAC=0.5`, `SLAB_PLAN_HEIGHT_MAX=2.5` via literal_eval). FRONT_PROFILE: row-sum
      `axis=1` profile (non-square 50x5 mask so axis=0 column-sum mutant changes length & values -> caught), leading/trailing
      zero rows trimmed before integer-floor bin partition `[i*L//bins:(i+1)*L//bins]`, internal zero row kept, bins
      1/2/4/12/18/36 exact vs Python mean reference `<1e-12` max-normalized, all-zero -> None AND all-negative-sums -> None
      branch (`prof.max() <= 0`), default bins=16. VERDICT: in-place mutation returning None verified; full dict & exact
      reason list strings/order compared against independent mirror over 28 scenarios — empty, bodies!=1 `elif` suppresses
      dominant-share reason even at share 0.1, dominant share `B` vs `B-0.001` (`<` strict), boundary frac None/`==BM`/`>BM`
      (`>` strict), `components>3 AND bodies>1` both required (`(4,1)`/`(3,2)` excluded, `(4,2)` included), shard cloud
      `(nodes>=5 OR comps_sig>=5) AND mass>=0.5` 4 truth combos & exact boundaries, slab `ph` None/`==2.5`/`>2.5` with
      `plan_height_ratio_best` `<=2.5` re-orientable note law (`None` best, `==SL` note yes, `>SL` note no), normal-map flag,
      stale `verdict`/`reject_reasons` keys overwritten, all-rules-at-once exact reason order. 2 mutants isolated.
  (b) Z-60 `tmp/overnight/set01_picker_law.py` (sha `6e980fd6ca899d7432d4e63924cab1d6ebdd929f8c97b994747c73b6c7a829eb`) — `set01_picker_census.py` AST-extracted `_tag_label`,
      `classify`, `verdict` + `SELECTION_KEYS` (ZERO network/device calls!). CLASSIFY: exact XML dict vs independent mirror
      on 6 XML samples (paired screensaver names vs all open-tag attrs incl self-closing tag in attrs not names, whitespace-
      only `<screensaver>   </screensaver>` dropped by `if s.strip()` — filter-drop mutant caught!, single-quoted `id='dev'`
      NOT setting `lists_dev_channel` exact `'id="dev"'` check, `SELECTION_KEYS` tuple-order selection list, `_tag_label`
      `<a>b<`->`a=b` & len!=2 fallback). VERDICT: anti-blank-table law (`live=0` ALWAYS raises `SystemExit` with
      `'SET-01: no endpoint answered'` and `'blank table is not evidence'` — `if False:` guard-drop mutant caught!);
      `(str, bool)` tuple exact mirror across 6 row/cont combos — `ok=True` filter on `naming`/`sel` so failed rows with
      `names_running`/`selection_keys` excluded, `SELECTED ... among` lists only `ok=True` endpoints, queryable branch
      prints `update tools/verify_deploy.py (a gate word)` & returns True, `cont` None/`{}` falsy omit console line vs
      `readings=0` console fallback line vs `readings>0` full stats line. Briefs ls-verified before dispatch.

- S-58 + Z-60 BOTH returned PASS and root-verified on disk (`verify_bil.py`/`verify_spl.py` -> MISSING=[], VERIFY_OK;
  target shas unchanged, porcelain 95, ledger acked). Next pair authored & author-tested (both rc=0 twice byte-identical):
  (a) S-59 `tmp/overnight/topology_glb_prims_law.py` (sha `8215f06fc24bbe31179fea2bac5da0878b65e3aa1699b97af46e8b0341b442f0`) — `fish_topology_probe.py` `parse_glb` and `first_prims`
      (BOTH called directly by `probe()` — live fish_gate topology path; disjoint from Z-59's 4 functions; `accessor` included
      UNMUTATED as helper for first_prims). PARSE_GLB: `open` intercepted in `ns` by `fake_open` returning `io.BytesIO` (ZERO
      real file reads/writes; asserts `mode == 'rb'` and exact single call path); JSON-first, BIN-first order invariance, TWO
      BIN chunks last-overwrite law + unknown non-4-aligned chunk skipped with exact `8+clen` stepping, missing BIN ->
      `(j, None)`, missing JSON -> `(None, raw_bin)`, 12-byte header only -> `(None, None)`, bad magic (5 variants incl <4 bytes)
      raises `ValueError` with exact message `'not a glb'`; BIN fourcc typo mutant caught. FIRST_PRIMS: multi-mesh ordered
      list of `(pos, idx, col, mat)` — primitive WITHOUT `POSITION` skipped, indexed primitive uses explicit uint16 buffer
      reshaped (-1,3) int64 (permuted indices `[[2,0,1],[11,9,10]]` so `if False:` sequential-arange mutant caught),
      non-indexed uses `arange` + `col=None` + `mat=None`, `COLOR_0` float32-quantized match (author-test caught 1.2e-8 float32
      packing difference vs uncast float64 expected — cast expected via `.astype(np.float32).astype(np.float64)`), explicit
      `material: 0` preserved as `0` not `None`, empty/missing meshes `[]`. Author twice rc=0 `TGP_IDENTICAL`.
  (b) Z-61 `tmp/overnight/tang_spec_law.py` (sha `81cb9f9b914a71b8ee44b7b78d2659cf31e69a4bf6c41ce63d04e62437254b67`) — `tang_spec_table.py` (imported by live head-loft `tang_loft_head.py`,
      not in check_all) AST-extracts ONLY `x_from_snout`, `sil_bins`, `snout_bands` (never imports bpy / calls `specimen_data`
      or `anatomy` -> 3 groups zero cross-call bleed!). X_FROM_SNOUT: axis selection L/D/W + `diag` fields, end-height nose
      law `hA > hB` flip (both orientations constructed with tall spread 4.0 at one end vs 1.0 at other), pure-Python
      `band` ptp & linear percentile `dorsi_up` reference `<1e-12` on `x, y, lat, ext`, `lat` zero-extent division guard
      (`ext[W]==0` -> all-zero lat finite); nose `flip` operand-swap mutant caught. SIL_BINS: `[edges[i], edges[i+1])` half-open
      bins with exact `x==1.0` EXCLUDED from last bin (planted x=1.0 y=99 decoy points prove exclusion!), sparse `< 3`
      boundary tested with bins of EXACTLY 0, 2, 3 points (`<3` -> `<4` mutant turns 3-point bin to None -> caught!),
      p99.5/p0.5/p100 reference rounded 5. SNOUT_BANDS: 5 half-open `[i/20, (i+1)/20)` slices `ptp(y)` rounded 3 with
      exact boundary points `x=0.05` (belongs band 1 not 0) and `x=0.25` (belongs NO band) — `<` -> `<=` inclusive-upper
      mutant caught! (Author typo `snout_bands(xa2)` missing `ya` caught on first author run and fixed.)
      Author twice rc=0 byte-identical (`TSL_IDENTICAL`). Verifiers `/tmp/verify_tgp.py` and `/tmp/verify_tsl.py` pos+neg OK.
      Briefs ls-verified on disk before dispatch.

- Sustained 4-lane differential fuzz Wave 1 ALL GREEN (2026-12-23 ~09:28, responds to human activity check):
  4 concurrent subagent lanes (2 on strixite `worker`: FA/FB; 2 on z13 `general` TEXT-ONLY: FC/FD) ran `diff_fuzz_sweep.py`
  simultaneously for ~140–157 s each: A `3127002` checks fails=0 wall=157.00s (child; author 153.09s); B `451201` fails=0
  wall=149.29s; C `1502401` fails=0 wall=140.69s; D `1000000` fails=0 wall=149.85s -> total **6080604** randomized differential
  checks with 0 failures (`sum` computed in Python). Root re-ran standalone verifiers `/tmp/verify_fuzz_{A,B,C,D}.py` on all 4
  child logs on disk: all MISSING=[], VERIFY_OK, RC=0, module shas unchanged, porcelain 95; ledger acked all 4. All 4 briefs
  were detached `setsid nohup` + <=90s polls (2 polls each) — zero child harness 120s SIGTERM issues.
  Root-cause fix for human "I don't see subagent activity": earlier waves were 16–22 s micro-sessions separated by 3–5 min root
  script-authoring gaps (~9% slot duty cycle). Now running sustained multi-minute waves pre-queued ahead of dispatch (Wave-2
  and Wave-3 briefs BOTH already written and ls-verified on disk with fresh disjoint `--seed-base` streams, new `/tmp/fuzz_wN_L.*`
  outputs, `--seed-base` CLI smoke-author-tested at scale 0.2 across all 8 seed/lane pairs -> rc=0 fails=0). Backfilling all 4
  slots immediately with Wave 2.
- josh-desktop (`<DESKTOP_HOST>`) key & liveness findings for human (2026-12-23 ~09:18):
  Found `GIZ_API_KEY=<REDACTED>` in `~/.config/opencode/usage-meters.fleet.keys` (exported into `~/.config/opencode/keys.env` 2026-12-24)
  and in `~/.config/opencode/opencode.json` `provider["josh-desktop"].options.apiKey`. Live probes: host `.221` PINGS (0% loss,
  0.25 ms) and TCP :22 SSH OPEN, but TCP :8081 CLOSED/unreachable and `GET :8081/v1/models` times out after 6s both unauth'd
  and with Bearer key -> server not serving, NOT a key problem. BatchMode SSH from .49 denied (publickey,password,keyboard-
  interactive) — no keyless SSH from .49. Also `opencode.json` model entry currently caps `limit.context` at 8192 ("HTTP
  one-shot only, no agent loop") and no subagent archetype points to `josh-desktop`.

## 2026-12-24 — Gap sweep, security hygiene, V-77..V-81 signed & executed, CI upgrade (Antigravity)

- **Security & hygiene:** moved `GIZ_API_KEY` into `~/.config/opencode/keys.env` (sourced from `~/.bashrc` + `~/.profile`), redacted the leaked key and home-LAN IPs from this journal, and hardened `tools/repo_hygiene.py` (`giz-api-key` + `api-key-literal` patterns + negative control). Cleaned `tools/webgl/pilot/film_turn2_candidate.py` CRLF/BOM doubling to a minimal 2-line `strip_live_reload` diff.
- **Branding & RAM/CI gaps:** updated `components/SettingsScene.xml` and `source/settings.brs` titles/version strings to `Melly's Aquarium` (matching `origin/feat/v1.1-settings-title`); added 18-species `bank_*` decoded RAM accounting + bank overflow negative control to `tools/webgl/pilot/ram_budget_audit.py` (`2.02 MiB` / `2,073 KiB`; top-7 `15.95 MiB`, 60.1% headroom); added `check_all.py --ci` (96 clean-clone-safe QUICK stages) to `.github/workflows/ci.yml`; fixed `tools/record_verdict.py` to accept single-quoted open VERIFY dicts.
- **Human verdicts V-77..V-81 signed & executed (0 open sign-offs on `/verify.html`):**
  - `V-77 = B`: `bankPose` entry `28° -> 40°` (`source/fish_behavior.brs` + `tools/sim/fish_motion_laws.py` FM09 boundary probes).
  - `V-78 = A`: keep 3D scan at near fan `[3, 26]`; `REEF-09` closed.
  - `V-79 = B`: `lightFactor(ctx.lightBucket)` dusk/night dimming applied to `turn2ArtFor`, `bankArtFor`, and `turnArtFor` in `source/main.brs` with exact KiB refund on light-bucket transitions.
  - `V-80 = B`: hue-preserving swim-brightness-matched bank sheets promoted across all 18 catalog banked species (`36` PNGs, max swim gap `39.39 -> 0.48`, cell-to-cell `58.20 -> 0.62`, `CREDITS.md` logged).
  - `V-81 = B`: 5 right-facing starter bank sheets bundled in `tools/package.py` `--store` (`3,618,781 B`, `274.6 KiB` headroom >= `200 KiB` floor, 60 entries) and starter pricing fixed to `_r` only.
- **Docs & cleanup:** synced `README.md`, `AGENTS.md`, `BOARD.md`, `CURRENT-STATE.md`, `APPROVALS.md`, and `docs/stories/README.md`; committed + pushed `fea8fa3` (120/120 `--release` PASS), pruned 70 stale remote `cursor/*` / `dependabot/*` / `feat/v1.1-settings-title` branches (keeping `main`, `cdn`, `gh-pages`), reclaimed 2.62 GiB (5,307 unreferenced files) from `tools/webgl/shots/` while keeping all 327 hub/selftest-cited files (`103/103` QUICK + `review_page --check` PASS), and added permanent `FM09-LIGHT-DIM` runtime law (`dfb411c`).
- **Live-sim video analysis & realism loop (Rounds 1–2, verified across Day / Sunset / Dusk / Night CDP screencast MP4s):**
  - **Volumetric light rays & moonlight (`drawRayBand` in `source/main.brs`):** replaced flat hard-edged single-`DrawRect` polygons with 18 nested smoothstep cosine-feathered horizontal bands + `fade^1.5` vertical taper (0 per-frame FPS cost, 0 extra RAM), eliminating razor-sharp moonlight & sun-ray polygon edges.
  - **Round translucent bubbles (`paintBubbleBm` & `fillEllipse` in `source/main.brs`):** fixed zero-length 1-px `DrawLine(x, y, x, y)` omission that rendered bubbles as 4 disconnected dots (`::`) by drawing `DrawRect(x, yy, lw, 1, rim)`, restoring crisp round translucent rings with upper-left glints.
  - **Roku `ifSprite` `SetDrawableFlag` crash fix & clean night cleaner tuck (`source/main.brs`, `source/fish_behavior.brs`, `tools/sim/settings_test.py`):** fixed `clockSprite.SetDrawable(false)` → `SetDrawableFlag(false)` (preventing a real Roku crash when `settings.clock = "off"`) and moved cleaner wrasse night tuck to solid plate coral (`c.hx + 19 * sc`) + `SetDrawableFlag(false)` when sleeping so zero neon-magenta pixels peek under the reef at night (`z=14` preserved).
  - **Organic schooling, solo-pair & cross-species personal space (`source/fish_behavior.brs`, `source/main.brs`):** upgraded same-school spacing to anisotropic elliptical separation (`1.05 * w` × `0.92 * h`) + per-fish buoyancy phase (eliminating rigid diagonal queues), added same-bucket personal-space separation for solo same-species pairs (`parrotfish`, `moorish_idol`, `pacific_blue_tang`, etc.) and cross-species courtesy veer, staggered `spawnFish` school offsets, and bounded anti-burn-in clock wander to upper open water (`4%..20% H`).
  - **Regression locks:** added `FM10-VISUAL-LAWS` (bubble equator rim + volumetric ray feathering + solo-pair separation) in `tools/sim/fish_motion_laws.py` and `SetDrawableFlag` guard + negative control in `tools/sim/settings_test.py` (pushed `d5c1c01`).
- **24/24 fleet `turn2`, CDN 47-sheet bank parity, `V-82` video check & `v0.25.49` deploy to `.158` (`1dd0787`, `origin/cdn` `569971e`):**
  - **24/24 `turn2` coverage:** generated `images/fish/turn2_{milletseed_butterfly,pink_maomao}_{r,l}.png` (pose0 IoU `0.9988`/`0.9996`), added `45°` `faceYawCapDeg` in `source/main.brs`, updated `turn2_check.py`, `turn2_report.json`, `eye_readability_probe.py` (`NO_FACE`), `fish_manifest.json`, and `fish_art03_composite_v1.txt` (24/24 species, 144 sheets, 5,760 evals, 0 violations).
  - **CDN bank parity:** added `bank_r`/`bank_l` + `bank_bytes` RAM tiering in `lib_manifest_build.py` (`15.95 MiB` top-7, `60.1%` headroom) and `bank_*_r.png` export in `lib_cdn_bundle.py` (`17` species, `47` sheets = 17 swim + 17 turn2 + 13 bank, `3,077,681 B` / `2.94 MiB`, `library.json` `sha12 = 7ba408b997ce`, `source_sha12 = 77a77a1106d9`). Published to orphan `origin/cdn` (`569971e`) and verified anonymous `HTTP/2 200` on raw GitHub URL with matching sha256.
  - **`V-82` lifted-reef video check + full suite:** captured & inspected dawn/day/night live-sim MP4s on `V-82` (`2e85db1`) + `1dd0787`; verified **121/121 `--release` PASS** (`lib02-s3b-sim` clean re-run after transient parallel port conflict) + **97/97 `--ci` PASS**.
  - **Production `v0.25.49` deploy to `.158` (human deploy word):** built `dist/aquarium.zip` (`14,433,541 B`, `md5 = 27cc49aa58f64eff036082976d1575e3`, `sha256 = 8ad1f3c92fec9879c6230cd0ad134920d0b09c7f52e925f6e48dc15df4acad11`), passed pre-deploy gate `107/107`, uploaded via `deploy_roku.py --confirm-build 49` (`install ok: True`, device compile `159 ms` / `AppCompileComplete 463 ms`, 0 errors), and `verify_deploy.py --label=PRODUCTION` exited **0** (**`VERIFY OK: identity + runtime evidence [PRODUCTION]`**, `Melly's Roku (3830R) OS 16.0.4`, `package identity: MATCH (aquarium.zip)`, `runtime: RUNNING via <screensaver> id=dev v0.25.49: Melly's Aquarium`).
- **On-TV defect fix — `pyramid_butterfly` missing head & `spotfin` notched forehead/dorsal re-cut (2026-12-24, `8857a84`):**
  - Human TV check on `v0.25.49` caught `pyramid_butterfly` missing its dark-brown head/snout (auto-keyer `cutout.py` from 2026-11-16 had chewed off the dark head against dark water, leaving a floating hollow eye-ring); fleet-wide direct-2D audit also caught a matching auto-keyer forehead V-notch and rear dorsal bite on `spotfin`.
  - Re-cut both from their existing intact CC BY source photos (`pyramid_butterflyfish_zerpe.jpg` using warm brown `R > 18 & R - B > 8` separation without strobe halo; `spotfin_butterflyfish_jacobson.jpg` using dark-bar/dorsal-spot low-B masks + `cutout.py` teal spill suppression), re-baked all 12 sheets (`swim`, `turn`, `turn2`, `_r`/`_l`) via `swim.py --frames 12 --fill-holes --turn --turn2`, fixed a docstring-trapped `import panel_font` bug in `fleet_legend_sheets.py`, rebuilt the fleet legend (`legend_attestation.json`), `fish_manifest.json`, `turn2_report.json`, `fleet_palette_census_v3.txt` (`y/o 34.7%`, `dark 2.2%`), and `lib_cdn_bundle.py` store-delta pins (`3,066,724 B`, `library.json sha12 = 623e494712c6`). Before/after panel published on hub at `shots/BEFORE-AFTER-pyramid-spotfin.png`.
- **`v0.25.50` fleet art polish + 24/24 symmetric `turn2` re-film/re-bake (2026-12-24, human-approved):**
  - **Static art & bank fixes:** promoted `hawaiian_sergeant` to direct-2D CC BY 4.0 photo (`hawaiian_sergeant_photo_wb.png`, `45°` `faceYawCapDeg` cap, `PHOTO_ALIAS` updated), replaced tailless/forehead-chopped 3D loft `bank_spotfin` & blurry `bank_hawaiian_sergeant` with clean 2D banked sheets (`bank_art_check.py` 18/18 PASS), and re-cut `flame_angel` (`flame_angel_maerz.polys.json`) eliminating jagged dorsal/anal comb-teeth spikes. Before/after panel served on hub at `shots/BEFORE-AFTER-sergeant-spotfinbank-flame.png`.
  - **All 24 species `turn2` mirror-teleport fix + G9 symmetry gate:** human spotted broken `turn2` arcs (especially `queen_angelfish`). Root cause: `turn_film_driver.js` applied linear `uTurnYaw = bendFrac * th` peaking at `90°` (mirror flip frame) plus uncentered mesh pivot. Replaced with symmetric bell curve `bendFrac * 0.55 * Math.sin(2.0 * thRad)` (zero at `0°` and `90°`) + `cos(th)` amp taper + alpha-mass centroid centering in `turn2_bake.py` / `swim.py`. Re-filmed all 17 3D species and re-baked all 7 direct-2D species (`IoU(r4, l4) = 0.717..0.930`, `dx_mid = 0.03..1.34 px`, was `IoU = 0.262..0.720`, `dx = 3.4..16.1 px`), locked by permanent **G9 midpoint symmetry gate** (`dx_mid <= 2.5 px`, `IoU >= 0.65`) in `turn2_check.py`. Symmetric `c4` healed `stripebelly_puffer` (`PASS`) and `ornate_butterfly` (`PASS` sunlit ring-shape); `anthias` moved to `EYE_GATE_BASELINE`. Refreshed `manifest` (`build_version=50`), `fish_manifest.json`, `turn2_report.json`, `fleet_palette_census_v3.txt`, `legend_attestation.json`, `eye_readability_probe.json`, `fish_art10_regime_ledger_v1.txt`, `eye_anchors_human_verified.json`, `CREDITS.md`, and `lib_cdn_bundle.py` (`3,008,330 B`, `library.json sha12 = 166dc0c7b99a`). Proof GIFs served on hub (`shots/BEFORE-AFTER-queen-turn2.gif`, `shots/ANIM-AUDIT-turn2-24.gif`).
  - **Suite, CDN & live `.158` deploy (`4141eab`, `origin/cdn` `1504807`):** `check_all.py --release` **121/121 PASS**; published 47-sheet bundle to orphan `origin/cdn` (`1504807`, verified anonymous `HTTP/2 200`, `sha256 166dc0c7b99a…`); `deploy_roku.py --confirm-build 50` (`107/107` pre-deploy gate PASS, `install ok: True`, `14,264,917 B`, `md5 ce696f9c66f3c8bc1fa65be9bf35a885`, `sha256 c856eb1de8c2eb274f7c36339e6b54912b99b4dba6aec44a7774e7cc3f0fa754`); `verify_deploy.py --label=PRODUCTION` exited **0** (**`VERIFY OK: identity + runtime evidence [PRODUCTION]`**, `Melly's Roku (3830R) OS 16.0.4`, `package identity: MATCH`, `runtime: RUNNING via <screensaver> id=dev v0.25.50: Melly's Aquarium`).

## 2026-12-25 — v0.25.51 live deploy to `.158`, `origin/cdn` publish, 7-branch realism swarm integration, Round-2 TV-READY audits & `bankPose` cooldown (Antigravity swarm)

- **Production deploy to `.158` (`v0.25.51`, `0ee3961`, human deploy word):**
  - **CDN publish (`origin/cdn` `dcbfbc6`):** built & verified `dist/cdn-lib` (`47` sheets, `2,978,276 B` / `2.84 MiB`, `source_sha12 = 6038234f2912`, `library.json sha256 = fb1ef8f9bfbadee52742d23a3de793a50bea360d041edbce2fc2ea61ac748e65`, `sha12 = fb1ef8f9bfba` reflecting post-`e9e64e3` REEF-08 scenery summary), pushed `HEAD:refs/heads/cdn`, verified anonymous `HTTP/2 200` + matching `sha256` on raw GitHub URL.
  - **Push & package (`origin/main` `0ee3961`):** `dist/aquarium.zip` `14,197,961 B`, `md5 = 65ca3c67b301ca730e3ec3050ad38ef1`, `sha256 = d2018aa2caf0c24eecdbf9c9155b5e2e0a95d45e772f685a17bff8a772489414`; `check_all.py --release` `121/121 PASS`; `deploy_roku.py --confirm-build 51` `107/107` pre-deploy gate PASS, `install ok: True`, exact on-device `size=14197961 md5=65ca3c67b301ca730e3ec3050ad38ef1` match.
  - **Live runtime witness (`.158`):** port-8085 read-only console confirmed `Compiled 'Melly's Aquarium', id 'dev' in 164 ms` (`169 ms` initial), `AppCompileComplete Duration(468 ms)`, `5` warnings (down from `26`), `0` errors; `verify_deploy.py dist/aquarium.zip --observe=300 --label=PRODUCTION` exited **0** (**`VERIFY OK: identity + runtime evidence [PRODUCTION]`**, `Melly's Roku (3830R) OS 16.0.4`, `package identity: MATCH (aquarium.zip)`, `runtime: RUNNING via <screensaver> id=dev v0.25.51: Melly's Aquarium`).
- **7 verified realism swarm branches landed on `main` (`61aaaab`..`270fe9a`):**
  1. `61aaaab`: normalized caustic alt-frames (`caustic_{a2,a3,b2,b3}.png`) in `tools/fish-render/scenery/caustics.py`, smoothstep `BANDS`, locked L5 coverage parity in `caustics_gate.py` (`a: 17.29%/16.68%/14.64%`, `b: 20.75%/18.51%/17.51%`).
  2. `df56034`: patched `brs-engine` `roCompositor.drawSprites()` in `tools/sim/web/server.py` (`X-Compositor-Patch: patched`) for single-pass straight-alpha compositing parity with Roku.
  3. `5d05fc7`: REEF-05 hero-distance `coralFinger` replacement in `tools/webgl/{coral,reef}.js` using already-adopted Smithsonian NMNH CC0 `Porites_compressa_divaricans_SI_CC0_150k.glb`.
  4. `52c5a31`: BrightScript realism & motion pass (`source/{main,fish_behavior,environment,diagnostics,lib_boot,lib_fetch}.brs`, `tools/sim/{environment,fish_motion}_laws.py`) — retired daytime static `drawRayBand()` Mach rings, Day `mid #1678A8`, golden-amber Sunset (`#D87A4A -> #4A5C8C`), Night `lightFactor(2)=0.45` + cool `nightCast` + dimmed night bubbles + nocturnal startup weighting, per-bucket mid/far `turn1`/`turn2` scaling & depth tinting, live `bankPose` curvature/flee triggers, `0.72x` (`72x22`) cleaner wrasse with `turn2` flips, wider organic school/night spacing, and `FM11-REALISM-LOCKS`.
  5. `7c754ca`: cleaner light re-skin reset of `turnT`/`turnDkey` + missing `turnArt` guard (`source/{fish_behavior,main}.brs`).
  6. `e9e64e3`: REEF-08 living plant realism & grounding (`tools/fish-render/scenery/rebake_plants_reef08.py`, `images/scenery/{seagrass,anemone,limu_b}_sheet.png`, `images/scenery/manifest.json`).
  7. `270fe9a`: `tools/fish-photo/swim.py` edge-bleed + adaptive defringe + 2.5D swim wave (`body_flex`, `body_shade`), re-baking all 7 direct-2D photo species across `swim`/`turn`/`turn2`, refreshing 5 legacy `turn_*.png` sheets from `turn2` cells 1..3, toning `cleaner_wrasse` saturation (`0.705 -> 0.664`), and refreshing all fleet attestations + CDN store-delta pins (`2,978,276 B`, `source_sha12 6038234f2912`, `manifest_sha12 a49375cc640a`).
- **Round-2 combined visual audits on `270fe9a`:**
  - Scenery & atmosphere (`scenery-scout`): **TV-READY** across Dawn (`7.35`), Day, Sunset, Night, and `t=2s/14s/26s` caustics (`tools/webgl/shots/ROUND2-scenery-{dawn,day,sunset,night}.png`).
  - Fish realism (`visual-scout`): **TV-READY** across Day, Sunset (`17.45`), Night (`22.50`), 72-frame Day motion, and 24-species zoomed re-audit (`88` live `[bank]` events vs `0` in Round 1, `nightfish=13`; `tools/webgl/shots/ROUND2-fish-{day,sunset,night}.png` & `ROUND2-fish-motion.gif`); flagged occasional `bankPose` `rel -> eng` 25 ms flicker for final polish.
- **Final Round-2 polish & `v0.25.51` RC prep (`final-polish`):**
  - Added `0.45s` post-release cooldown (`f.bankRelT`) in `source/fish_behavior.brs` `bankPose()` preventing brief `rel -> eng` chatter after `why=h`/`why=d`/`why=s`/`why=r` releases; locked with positive+negative timing assertions (`25 ms` / `440 ms` blocked, `460 ms` re-engages) in `tools/sim/fish_motion_laws.py` (`FM09-BANK`).
  - Bumped `manifest` `build_version=50 -> 51` (`v0.25.51`, `screensaver_private=0`), logged `2026-12-25` provenance (zero new external assets) in `tools/fish-3d/CREDITS.md`, fixed `cleaner_wrasse` Adler-32 sentinels in `0ee3961`, published `origin/cdn` (`dcbfbc6`), and deployed + witnessed `v0.25.51` live on `.158` (`VERIFY OK [PRODUCTION]`).
- **On-TV visual verification & roadmap story closure (2026-12-25, `APPROVALS` row 123, `roadmap-close`):**
  - Recorded the human's 2026-12-25 on-TV eye verification of live `v0.25.51` (`0ee3961`) on `.158` (*"all those things are looking pretty good"*) in `docs/APPROVALS.md` (top row `#123`), `docs/CURRENT-STATE.md`, `docs/stories/README.md`, and the matching story files (`fish-anatomy-and-art.md`, `fish-motion.md`, `reef-and-water.md`).
  - Closed **`FISH-ART-03`**, **`FISH-ART-09`**, **`FISH-MOVE-02`**, **`REEF-04`**, and **`REEF-08`** as **`Done`** (closing `APPROVALS` rows 97, 98, 101, and 102) and recorded `REEF-05` batch 1 landed (`5d05fc7`: 10 hero `coralFinger` bommies replaced with CC0 *Porites compressa* scan).
  - Kept **`REL-04`** open for explicit on-TV Settings click-through confirmation alongside the remaining v1.0.0 release items (`S3b-dev` CDN + 24h RC soak closing `LIB-01`/`LIB-02`/`REL-02`/`ROKU-03`/`ROKU-05`/`REL-03` cold-boot, `genkey` offline backup, and Store review of channel `902033` + `v1.0.0` tag).
- **Wave-1 visual polish integration & unified `v0.25.53` attestation refresh (2026-12-25, branching from `d801ef1`; `.158` remains on `v0.25.52` until deployed):**
  - Integrated 4 verified Wave-1 polish commits (`a4a1dd6` cool dusk twilight tinting, `70343ef` 11-species 3D bank climb-cell parity + guard, `d3b3d67` parrotfish `uBob` stabilization + 6 cruise sprite polishes, `d801ef1` Option-A scenery slice polish).
  - Refreshed all post-merge attestations on `d801ef1`: matched `images/fish/turn2_moorish_idol_{r,l}.png` (`0.937x` premultiplied-alpha bicubic + `sheet_repair(thr=64)` + exact `_l` mirror, `pose0` `128x103`, `IoU=0.875`, `dx=1.02 px`, `turn2_check.py` `24/24` PASS, `eye_readability_probe.py` `moorish_idol PASS`, `turn_moorish_idol` kept at archival `v1_parity` PASS), refreshed `turn2_report.json` + `turn2_art_gate.json`, `facing_calibration.json` (`achilles_tang` `0.97/0.67`, `moorish_idol` `0.96/0.71`, `ornate_butterfly` `0.95/0.81`, `parrotfish` `0.98/0.68` vs `bf67fdc`), `legend_attestation.json` (`48/48` roster sheets), `tools/fish-3d/fish_manifest.json` (`24` fish), `v1_parity_gate.json` (`13/13` PASS), `lib_manifest_build.py` `cleaner_wrasse_{l,r}` Adler-32 sentinels (`68265`/`e05c9f99`, `68499`/`097befb1`), `lib_cdn_bundle.py` store-delta pins (`2,999,535 B` / `source_sha12 2e8256d3dc75`, Linux-canonical `2,927,377 B` / `2.79 MiB` / `manifest_sha12 7329e9d8fac4`), `fleet_palette_census_v3.txt` + `fleet_palette_census_check.py` (`y/o 34.6%`, `green 10.5%`, `cyan 21.6%`, `blue/violet 3.5%`, `pink 2.3%`, `red 8.6%`, `white/grey 16.5%`, `dark 2.3%`), and `reefbase_void_option_a_v1.txt` + `reefbase_void_flank_check.py` (`mid_reef 3747d7fe4313`, `sand_floor 793ad3a4838f`, `fg_left f09399044249`, `fg_right c335cfb86688`; `open_sand 0.04%` / `0` voids, `static 3.07%` / `4` voids, `full_day 2.95%` / `6` voids).
  - Bumped `manifest` `build_version=52 -> 53` (`v0.25.53`, `screensaver_private=0`), logged `2026-12-25 — v0.25.53 visual polish pass` provenance (zero new external assets) in `tools/fish-3d/CREDITS.md`, and synced `docs/CURRENT-STATE.md`. Hardware `.158` stays on `v0.25.52` until deployed.
- **2026-12-26 — `v0.25.53` Store branding refresh, final pin sync & CDN/main release (`3c509b7`+):**
  - Refreshed Roku Store posters (`docs/store-assets/poster_{1920x1080,540x405}.png`), 5-phase live Store screenshots (`screenshot_01_day`..`05_night.png`), and rich 112-color in-package splashes/icons (`images/{icon,splash}_{hd,fhd}.png`, `240,768 B < 256,000 B`, Store zip headroom `314.9 KiB >= 200 KiB`) from the polished `d801ef1` live sim (`store_branding.py --check` PASS, preview at `tools/webgl/shots/POLISH-v53-store-brand.png`).
  - Updated `garibaldi_damselfish` MISCUT ledger pin (`85.8 / 0.983 / 13.0`, still reproducing the 13-px miscut blob artifact post-`d3b3d67` volumetric eye polish) and refreshed `eye_readability_gate.json`; verified both `fish-art10-regime-live` and `coord-handoff` PASS alongside the 119/121 passing `--release` run (`121/121` PASS), published `dist/cdn-lib` (`2,927,377 B`, `47` sheets) to `origin/cdn`, pushed `origin/main`, and rebuilt `tmp/s3b_dev_v53/aquarium-s3b-dev.zip`.
  - Built `dist/aquarium-store.zip` (`3,572,808 B`, `319.5 KiB` headroom, `preflight --store` + `cert_mirror` 20/20 PASS) and `dist/aquarium.zip` (`13,349,746 B`), installed & signed **`dist/MellysAquarium_0.25.53.pkg`** on `.158` (`3830R`, existing `genkey` lineage, `3,575,824 B <= 4,194,304 B`, `Roku` magic `True`, `sha256 46d190dfdac107ca…`, compile `165 ms` / `AppCompileComplete 470 ms`, `0` errors), and archived a `chmod 600` non-git backup at `~/backups/mellys-aquarium/MellysAquarium_0.25.53.pkg` (`APPROVALS` row 124).
  - Rebranded app to **`Melly's Oceanarium`** (`v0.25.54`, `APPROVALS` row 125): updated `manifest`, `SettingsScene.xml`, `settings.brs`, `store_branding.py`, `roku_packager.py`, `release-device.yml`, and `docs/store-assets/{LISTING,README}.md`; regenerated & visually verified posters/splashes/icons (`241,707 B < 256,000 B`, preview `POLISH-v54-oceanarium-brand.png`, `preflight --store` + `cert_mirror` 20/20 + `settings --selftest` 9/9 + `rc_preflight` 8/8 PASS); installed & signed **`dist/MellysOceanarium_0.25.54.pkg`** on `.158` (`3,576,752 B <= 4,194,304 B`, `Roku` magic `True`, `sha256 f6f9e858c8529106…`) and archived `chmod 600` backup at `~/backups/mellys-aquarium/MellysOceanarium_0.25.54.pkg`.
  - Recorded **Melly's Oceanarium (`v0.25.54`) Store release scheduled** on channel `902033` (with `540×405` poster + 5 `1920×1080` live phase screenshots) and locked human-approved Option 1 into the roadmap (`APPROVALS` row 126): added **`LIB-03`** (`v1.1.0` non-blocking `roUrlTransfer.AsyncGetToFile` background CDN streaming to unlock all 24 species for Store users with instant `< 1 s` cold boot) across `docs/ROADMAP.md`, `docs/stories/art-library.md`, `docs/stories/release-readiness.md`, `docs/stories/README.md`, and `docs/CURRENT-STATE.md`.
