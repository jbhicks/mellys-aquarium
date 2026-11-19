# Autonomous run decisions — 2026-11-18 (Telegram + psychedelic colour pass)

Log of choices made while the human is away, for later review. Ordered by time.

## Telegram bridge (objective item 1) — DONE
- The `openclaw` gateway (systemd user service, port 18789) already has a
  configured+enabled Telegram channel `@Zoidberg0001bot`, allowlist chatId
  8243563143 (the user). No new bot needed.
- Outbound verified: sent via `openclaw message send` (messageId 6229).
- Inbound: Telegram has no "read history" API, but the gateway spools every
  inbound message into the OpenClaw agent transcript store
  (`~/.openclaw/agents/main/agent/openclaw-agent.sqlite`, table
  `transcript_events`). Confirmed round-trip: the user's "Can you see messages
  from me?" (09:28) and later "Yes" both read back from that DB.
- Bridge script `/tmp/opencode/tg-bridge.sh` prints any transcript user-message
  newer than a cursor file and advances the cursor. Poll it between work steps;
  reply with `openclaw message send`. Cursor seeded to the max seq at setup so it
  does not replay old messages.

## Colour pass (objective item 2)

### Decision 1 — start on studio procedural surfaces, not baked fish art
The fish are photo-baked sprite frames with a heavy validation rig
(`pilot/fish_gate.py`, tone-vs-photo). Making THOSE psychedelic is a re-bake of
all 13 species and will, by design, fail the photo-fidelity gate (the art would
no longer match the reference photos). That is a big, risky change. The
studio's *procedural* surfaces (water, sand, light rig, caustics, coral kit) are
not photo-gated and carry most of the "everything" colour impression, so the
first grade targets those. Fish will be addressed with the saturation lever in a
later, gated step. See Decision 4.

### Decision 2 — keep the two hard water laws
water.js law #2: fog colour == backdrop uMid == uLow, so far sand dissolves into
the water with no horizon line. Every environment grade below keeps all three on
the SAME value (a vivid teal `#0f8fa8`), so the seamless-horizon law survives the
recolour. uTop (ceiling) is a separate vivid violet — the gradient is
teal(horizon) -> violet(ceiling), and the light shafts/caustics taper to zero at
the seabed as before (painted light, never a sheet).

### Decision 3 — palette (purple/blue/green/cyan emphasis)
- Water: horizon/fog teal `#0f8fa8`, ceiling violet `#5b1fb0` (was deep blue).
- Sand: tint shifted warm-tan -> teal so the floor reads cyan-green.
- Light rig: hemisphere top violet / ground teal; sand-bounce warm -> aqua;
  sun cooled toward white so coloured shadows don't go muddy.
- Caustics + shafts: pushed more cyan/green.
- Coral kit `CORAL_PAL`: earth tones -> saturated violet/teal/magenta/cyan/green
  (one family per coral type).
- `tuneScanMaterial`: was DESATURATING the photo-scanned corals (mix 0.60) to
  "sit in the water"; flipped to a saturation BOOST (mix 1.6, clamped) with a
  cool tint, so scanned coral pops too.

### Decision 4 — fish (deferred to a gated step)
Plan: add a saturation/vibrance lever to the fish fragment shader (it already
carries a blue-channel emphasis concept) so LIVE proof fish pop, matching the
purple/cyan/green bias without destroying hue identity. Any shipped sheet change
must pass `fish_gate.py`; a psychedelic sheet is an art-direction override of
the tone-vs-photo stage and needs the human's explicit sign-off before any
device deploy — will NOT deploy recoloured fish to the Roku autonomously.

## Evidence
- Baseline: `tools/webgl/shots/PSY-pre-f0.png` (photo-real, warm sand).
- Graded: `tools/webgl/shots/PSY-env5-f0.png` (final of this pass).
- Heuristic battery (`psy_shots.py` palette dump + numpy hue-histogram/seam probe):
  | stage | mean sat | seam-grad (law-2 probe, lower=cleaner) | top-band RGB | hue split |
  |---|---|---|---|---|
  | pre  | 0.647 | 0.0110 | blue | 66% blue, 14% cyan |
  | env  | 0.818 | 0.0050 | — | 91% cyan (too flat) |
  | env2 | 0.735 | **0.0422 TONE CLIFF** | — | violet ramped below the fogged-ridge line, drew a horizon line — caught by the seam probe, fixed |
  | env3 | 0.805 | 0.0061 | — | violet ramp above ridge but below frame-top (uv 0.59) — invisible |
  | env4 | 0.794 | 0.0061 | blue | coral glow + FISH_SAT 1.65; ceiling still washed to blue |
  | env5 | 0.745 | 0.0057 (cleanest of all) | **violet [184,78,225]** | 62% cyan, 16% blue, 17% purple |
- Lesson banked: the camera frame-top is at backdrop uv.y ~0.59, and the fogged
  ridge line sits at uv ~0.43 — the violet ceiling must ramp strictly inside
  that band (0.455→0.585) or law #2 is violated or the violet never reads.
- Fish crops (surgeonfish school, Moorish idol, orange-lined triggerfish): species
  banding/identity marks survive vibrance; no clipping. FISH_SAT=1.65.

## Follow-ups left open for the orchestrator
- Baked device sheets NOT recoloured (Decision 4): needs human sign-off +
  fish_gate re-bake arc. Live shader vibrance is display-only.
- Deploy to Roku: explicitly NOT done (protocol).

## 2026-11-18 later-session log (autonomous continuation)
- Telegram link established end-to-end: outbound via `openclaw message send`
  (msgs 6229/6232/6234), inbound read from the gateway transcript store
  (`/tmp/opencode/tg-bridge.sh` + cursor). OpenClaw's media sandbox only
  allows sending files under `~/.openclaw/media` (copy first). The two
  inbound messages that arrived were `[OpenClaw heartbeat poll]` system
  entries — no user reply yet.
- Bake-guard added: `${BAKE_ID ? 1.0 : FISH_SAT}` — the vibrance can never
  reach device-sheet exports. Studio and bake page-loads both measured
  console-error-free (only a favicon 404).
- Deep verification set: hero env (env5/env6), coral close-up, fish close-up
  crops (surgeonfish school, Moorish idol, orange-lined triggerfish — species
  banding intact, no clipping), 8-frame live-motion set + GIF
  (`tools/webgl/pilot/psy_tank_review.gif`).
- Tank-fidelity J-gate re-capture (required after a fish-shader change): the
  2026-11-17 J set archived to `shots/pre-psy/`; `capture_fish_runner.py
  --attempts 20` re-shooting all 14 species from current bytes (7 rare
  species are slow under the fleet-cap spawn); then `fish_tank_fidelity.py`.
- NOTE: no palette edits while the J set captures — the gate grades one
  consistent byte-set.

## Anthias wrong-fish GLB — root-caused, reverted, fleet audited (Decision 5)
- The J-gate FAILED anthias after the grade (render blue 0.4% vs photo 17.5%).
  Bisect: archived pre-grade bytes PASSed, so the vibrance EXPOSED the fault —
  extracting the embedded skins pinned the cause: **`anthias_v2.glb` carries a
  wrong-fish skin** (a big red cichlid: 70.9% red / 27% orange chroma) while
  the shipped sheet (blue 23.5 / purple 19) and photo (blue 15.4 / purple 16.3)
  carry the violet-tailed anthias. Pre-existing (the archived render measured
  blue 0.3% too); it slipped through because the `ce9bc05` switch of the live
  fleet to v2 GLBs was followed by shape-reverts for achilles/parrot/humuhumu/
  yellow (7d02534 etc.) but anthias was never audited at TEXTURE level.
- New fleet-wide probe `pilot/glb_skin_identity.py` (GLB-embedded skin vs
  shipped _r sheet, chroma-band distance): anthias_v2 was the ONLY species over
  the wrong-fish threshold (dist 1.32; next worst 0.72 green_chromis — live-only
  species, sheet is its own art, flagged for a future v2-sheet re-shoot, not a
  fault). All fishcore species report no-texture (procedural) — correctly.
- FIX (precedent-consistent): live SPECIES + BAKE_GLB both reverted to
  `anthias.glb` (v1 skin measures dist 0.24 vs sheet). Probe re-run clean.
- Full 14-species J re-shoot on FINAL bytes (vibrance 1.65, coolFill 0x7fbfff,
  anthias v1): zero ghost frames (every non-bg fraction 0.09–0.28);
  `fish_tank_fidelity.py`: **ALL 14 OK**.
- New `pilot/fleet_legend.py` composes the legend contact sheet from the J
  frames (production bytes, labeled, aspect-preserving) — reviewed: anthias
  violet tail back, all species identity marks + right-facing read correct;
  achilles disc orientation verified a normal cruise pose, not a tilt fault.
- Final-bytes hero (`shots/PSY-final-f0.png`): sat 0.747, seam-grad 0.0044
  (cleanest of ALL sets incl. baseline 0.0110), top band violet [184,78,225],
  hue split 62% cyan / 16.5% blue / 16.5% purple. Fog==uMid==uLow law holds.

## BOARD-85 done + BOARD-84 shaft evidence (same session)
- `window.grab(name)` now self-POSTs via the page's same-origin `/save_shot`
  (PNA-safe); unnamed calls return the data URL as before (commit 562f522,
  self-test frame + zero page errors). BOARD row 82 (black sheets) re-censused:
  all tracked sheets healthy at HEAD — regression fixed upstream, row closed.
- Shaft boldness (BOARD-84, "needs human eyes"): built a PHASE-LOCKED A/B —
  the shaft term includes a `breath` oscillation on the global clock, so frames
  are only comparable with `uTime` pinned (`__backdrop.material.uniforms.uTime`
  IS the shared clock object; pin after `pauseAll`). First, un-locked, the probe
  measured a 2× shaft DARKER than shipped — boot noise (fish/snow) inside the
  sample bands; caught by the rig, not the eye. Phase-locked, sampled in the
  ceiling band where shafts actually paint: shipped 0.045 = +0.70% mean lift
  (+3.16% peak column), 2× 0.09 = +1.33% (+5.66%). Monotonic, mild.
  Evidence: `shots/SHAFTAB-ab.png` (labeled thirds, sent to Telegram). SHIPPED
  VALUE UNCHANGED — boldness is a human art call (board law).

## REEF-05 floor reproducibility — root-caused and CLOSED (no gate weakened)
- The board's "RECORDED GAP — sand_floor not reproducible" (95,140 px, later the
  recipe's own "10,924 px residual") was forensically dead: the shipped floor
  was RE-PROMOTED at `821e2c4` (v0.25.27, Nov 17), so `floor_rebuild.py`'s pin
  (occupancy at `319e04e` + F3 cap 0.30 + F2 0.32/694) graded bytes that no
  longer exist — runs that changed nothing measured 129,768 px "drift", and
  `determinism_check --floor` bailed on a mid_reef shape mismatch from a stale
  `out/` build (191 rows vs shipped 248).
- Fresh full `build_scene.py` run: `out/sand_floor.png` == shipped **0 px**;
  in-process rebuild from the shipped manifest occupancy differed by exactly
  24,320 px = the `bottom_fade(20, 0.45)` step (gate G1) that
  `floor_fix.rebuild_floor` predates. Adding it: **0 px, max delta 0**.
- `floor_rebuild.py` re-pinned to the true current recipe (documented forensics
  in its docstring); `determinism_check.py --floor` floor branch rewritten to
  match, now a REAL gate ("FAIL: ... must be explained") instead of a reported
  gap. `--strict` exit 0 with BOTH mid_reef and sand_floor at 0 px.
- `check_all` quick **10/10 PASS** (the earlier `zip-art` FAIL was a stale
  `tools/sim/web/aquarium.zip` predating the Nov-17 art promotions — rebuilt
  via `tools/package.py --sim`, verified `checked=84 mismatch=0 gate-fail=0`).
- Nothing promoted or deployed: all commits local; device art untouched.

## Anthias revert passes the six-stage fish gate (law: every fish change)
- `fish_gate.py anthias --photo` on final bytes: topology, fin coverage, axis,
  eyefacing, gait, pigment, landmarks, idmarks, ship (zip), photo, tank, holes
  and sheet-holes all green. The one FAIL stage is `facing`
  (`sheet_facing_probe.py`) — diagnosed instrument-side, NOT a regression from
  this pass:
  - the probe's own CONTROL failed (`0 of 3` human-observed nose-right control
    species read nose-right) and it prints "this file names NO fish";
  - `git diff 870309f^..HEAD` changes ZERO bytes in `images/fish/` and zero
    flip-flag lines in main.js — the probe is deterministic on exactly those
    inputs, so its verdict predates the grade/revert (it was retired as an
    accuser in the humuhumu round, BOARD row 87; gait is the surviving
    facing instrument and anthias reads `matches control` there);
  - the human-reviewed fleet legend (production bytes) shows anthias
    right-facing with the violet tail.
- idmarks `REVIEW` lines (render reads <0.35x the sheet's mark fraction) fire
  fleet-wide on this byte-set (anthias, yellow_tang, convict_tang) — that is
  the known studio-grade-vs-sheet attribution question, tracked, not new.

## Full check_all --final-suite (2026-11-18): 14 pass / 1 fail / 1 n/a — the one
fail is the KNOWN retired-instrument red
- `check_all.py --full` on committed bytes: all ten quick stages PASS (incl.
  the rebuilt zip-art 84/84 and floor), plus turn2, identity-marks, **v1-parity
  PASS** (the Nov-15 evidence gap did not recur) and `package` byte-identical
  across two runs; `brs-sim` N/A (screensaver-only build, device witness is a
  human/hardware step).
- The single FAIL is `fish-gate` -> stage `facing` — identical to the anthias
  run above: `sheet_facing_probe.py`'s own control fails on human-observed
  nose-right control species, so the probe names NO fish (retired as an
  accuser, BOARD row 87). Zero bytes changed in `images/fish/` or flip-flags
  this session; every surviving facing-capable stage (gait, eyefacing, tank,
  idmarks) is green. NOT a regression; NOT silenced — left failing in the
  suite until the probe is properly re-registered (a tool decision for the
  orchestrator, logged here).
- Committed-TIP certification (TIP-CHECK-f0, grabbed via grab(name) off :8091):
  sat 0.754 (ref 0.747), top-RGB [183,78,225] (ref [184,78,225]), cool hues
  96.1% (ref 95.3%), seam-grad 0.0064 (frame-phase noise; baseline was 0.0110),
  zero page errors (only the known favicon 404). Visual review: violet ceiling,
  teal horizon, neon coral, fleet vivid — the committed tree IS the graded
  look. The four unreferenced `caustic_*_v25.png` grade-era drafts were moved
  out of `images/scenery/` into `shots/mid-psy/` (manifest ships
  caustic_a/b(_tw).png; zero code references to the _v25 files) so a future
  census can't mistake drafts for production bytes.

## Night-mode review of the grade (thoroughness pass, conclusion: no change needed)
- The vibrant grade is DAY-path only because the STUDIO has no night state
  (`night` in main.js = comments only). Night is a CHANNEL runtime effect:
  `source/environment.brs` tints the SHIPPED art (manifest `night_tint`,
  indigo/violet cast, dimming) — scenery/fish art bytes, which this pass did
  not touch (bake path hard-guarded `${BAKE_ID ? 1.0 : FISH_SAT}`; sheets
  byte-identical, zip_verify_art 84/84). So the device night look is provably
  unchanged by the grade; if the human later wants the NIGHT tint itself
  pushed toward the psychedelic palette, that is a main.brs/environment.brs art
  call — queued for the human, not self-approved.

## FISH_SAT phase-locked ladder — measured attribution of the census low-lift rows
- Instrument: boot once per constant (1.00/1.65/2.10), spawn the probe species,
  then run `pilot/capture_fish.js` VERBATIM (name prefix swapped) so the frames
  come from the exact production census rig. `main.js` restored to 1.65 after
  every run (verified `git diff --quiet`).
- Clean columns (silcheck + eye-reviewed frames, puffer fills frame with full
  skin): sat puffer 0.156->0.157, convict 0.183->0.190, parrot 0.241->0.238,
  yellow 0.710->0.709, butterfly 0.273->0.266, ornate 0.275->0.266
  (1.65 -> 2.10). VERDICT: **the ladder saturates at 1.65** — |delta| <= 0.007
  on every species; the clamp in the grade line is the binding constraint.
  Raising FISH_SAT further buys nothing.
- Therefore the census low-lift rows (raccoon +0.011, puffer +0.006, convict
  -0.003, parrot -0.036 vs the pre-grade archive) are NOT under-grading:
  those skins are at the grade ceiling — their in-mask chroma is limited by the
  SOURCE SKIN, not the constant. The lever for them is brighter/more-chroma
  source art — an art call, queued for the human with these numbers.
- 1.00 column: FAILED as an instrument 3 ways (raw-render blank -> silhouette
  collapse without the J-rig's self-lit boost -> fog-wash slivers even at full
  pauseAll parity with a READY bounding-box settle check). Every failure mode
  was caught by eye + the sat==1.000/100%-cool silhouette signature. Per the
  correction-loop cap I STOP here: the un-graded reference stays the pre-psy
  archive census (different-boot confound noted there); the 1.65-vs-2.10 pair
  alone answers the FISH_SAT question above. Evidence: shots/sat-ladder/.

## Caustics/wet-specular audit RE-RUN on the shipped PSYCHE grade bytes
- BOARD row 45's witness audit closed pre-grade (B-qwen); re-ran the same
  `pilot/caustics_audit.js` verbatim on the committed tip (:8091, zero page
  errors). Result: ALL THREE LAWS HOLD with the vibrant grade in place -
  (1) sand dapple moves 2.9-9.2% mean / 12-20% peak near-sand (pre-grade
  3.8-4.1/14-16), far bands 0.1-1.0% so the cfade taper law is intact;
  (2) fish body carries a moving dapple (anthias, 0.6% - a smaller/further
  fish than the pre-grade sample, but non-zero) with **0 clipped pixels**:
  the FISH_SAT 1.65 grade has highlight headroom;
  (3) materials read exactly as recorded (fish cc 0.3 / rough 0.55 / metal 0,
  coral 0.92) - the grade never touched the wet-vs-matte law. Full JSON kept:
  /tmp/opencode/caustics_audit_psy.json. Witness list stays complete on the
  shipped bytes, not just pre-grade ones.

## "Alive" witness matrix — re-verified on the committed tip (PSYCHE bytes)
- FLUTTER (sheets): `baked_tail_flutter_probe.py` - whip centre-of-mass tail-ward
  on all 13 species (0.57-0.73), controls sit past midpoint as required,
  "sheets whose whip is NOT tail-ward: none".
- FLUTTER (live shader): `motion3d_probe.js` on :8091 - head rigid 1.2e-5 L,
  tail 0.290 L, phase slope -0.885 cyc/L = travelling HEAD->TAIL wave,
  wavelength 1.13 L (pass window 0.8-1.3). Zero page errors.
- BANKED TURNS: `bank: sign(bank) == sign(-turnRate)` is PERFECT on real turns
  (0/7503 disagreements at |bank| >= 0.06 rad over a 60 s dense-fleet window);
  the 3.9% disagreement at gentle 1-3° levels is the low-pass lag of
  `f.bank += (bankT-f.bank)*dt*6` during turn onset - by design, not a fault.
  Cap code-verified: clamp(+-0.55 rad) = 31.5, matching the ~31° witness row;
  deepest lean in the window 11.4° (cruise steering only - no dash events).
- SHADOWS: light-toggled frozen A/B, SMOOTH SAND ONLY (the caustics bands'
  edge-exclusion law): mean depth 12.7%, median 11.7%, p90 26.2%, max 50.1%,
  in-sand confirmed. Above the recorded ~9.5% reference; the smoothness filter
  biases toward shadow cores, so this is a floor, not a contradiction.
- LINE-FREE FRAME: seam-grad 0.0064 on the tip-certified frame (baseline was
  0.0110) + caustics audit bands (row above) - no plane-edge line.
- Evidence JSONs: /tmp/opencode/alive_witness_tip*.json, bank_sign_tip.json.
  Witness list stays complete on the SHIPPED, GRADED bytes.

## Gait motion strips on FINAL graded bytes (legend law: still necessary, not sufficient)
- Instrument: `capture_fish.js` run 8x in ONE boot with only the pinned phase
  constant swapped (k/8, uniform written as window.setPhase does) - every frame
  is production-rig output, silcheck law passed on all 24 cells, zero page errors.
- Heuristics (nose at screen-right = the codebase axis law): whip-COM 0.64
  (yellow), 0.64 (anthias), 0.67 (achilles) - inside the sheet-probe fleet band
  0.57-0.73; tail/head inter-phase diff-energy 1.62-1.82; 53-62% of residual
  temporal power at the fundamental of the 8-frame sweep (phase pin demonstrably
  drives the shader). First pass read whip-COM 0.36 - that was MY band order
  (nose/tail flip), not the art; corrected against the axis law.
- Visual review of the contact strip: heads rigid, motion in tail + dorsal
  filaments, anthias violet tail correct post-revert, no pitch/roll, skin vivid
  through the whole sweep. Evidence: shots/final-bytes/GAIT-STRIP-final.png +
  GAIT-{yellow,anthias,achilles}.gif ping-pongs (untracked area; regenerate with
  /tmp/opencode/gait_strip.py + the composite script).

## Zone-by-zone vibrancy census on the committed-tip frame (the "everything" check)
- `TIP-CHECK-f0.png` sliced by scene zone, chroma-weighted (measured, not tasted):
  ceiling 0-30%h: sat 0.557, 98.4% cool, hue split purple 44 / blue 29 / cyan 25.
  Mid reef band 45-70%: sat 0.882, 98.9% cool, cyan-dominant (97%).
  Coral zones both sides: sat 0.90-0.91, 99.3-99.7% cool. Sand 85-100%:
  sat 0.696, 95.2% cool. Every zone of the frame is cool-hue dominant and the
  saturation profile follows the light law (brightest chroma at the coral zone,
  tapering into the fog), which is exactly the intended psychedelic read.
- Combined with the fish census (14/14 species lifted toward cool hues, the
  low-chroma rows proven clamp-capped and source-skin-limited by the ladder)
  and the tip cert (sat 0.754, violet top band), the vibrancy objective is
  measured complete across fish, coral, sand and water column.

## Full-fleet gait sweep on final bytes — 94 production-rig frames, verdict
- capture_fish.js run 8x (phase k/8) across all species, two boots, zero page
  errors, rig silcheck passed every cell. Measured (axis law: nose at screen
  right): whip-COM tail-ward 0.61-0.71 with tail/head diff-energy 1.4-2.3 on
  10 of 11 late species; first 3 representatives 0.64-0.67 (logged above).
- EXCEPTION under review: butterfly whip-COM 0.37 / energy 0.99 — suspected
  ANATOMICAL confound (butterflyfish carry a tall trailing dorsal plume whose
  non-rigid motion sits head-of-centre, the same confound that retired the old
  sheet probe). Needs an eye review of GAIT*-butterfly before any indictment.
## Achilles face: ROOT CAUSE (human's Telegram request 2026-11-18)
- Not a skin fault, not UVs: head UVs spread u 0.78-1.00 (no clamp/degeneracy,
  measured 37,197 head verts), and the sidecar atlas `achilles_tang_skin.png`
  carries a PERFECT printed face (amber eye, white gill arc - eye-reviewed at 3x).
- The v1 loft head is PINCHED: cross-section height at 6% body length behind
  the nose = 0.33 of body height (a real Achilles head is ~0.5+); the snout
  gate independently FAILs A on this family (f6% 0.462, f10% 0.475). The
  printed face is squeezed onto that shallow cone -> the eyeless crumpled hood
  the human saw, on the live render AND the shipped sheet (both export it).
- GLB forensics note: achilles_tang.glb embeds the yellow-tang skin CONTENT
  (extraction: 1,320,909-byte PNG, name `yellow_tang_skin` is literal truth,
  not a leftover) - invisible at runtime because spec.skin overrides it, but
  it explains why glb_skin_identity reads achilles no-texture->it DID read
  (no-texture = its sheet comparison skipped achilles: no sheet registered).
- Fix path: repair the head GEOMETRY the way the family was repaired before
  (yellow_tang_snoutv1 PROMOTED v0.25.21; per_species_tang_morph v0.25.23).
  Sheets would need re-filming -> promotion stays a human call (device art).
- CORRECTION + PROOF (supersedes the "pinched head" theory above): the shipped
  m1 head is FINE (morph round PASS A/B/C, f6% 0.883, sha d966aa… = shipped
  bytes - the morph IS in the product). The fault is UV registration: the morph
  compressed the head axially but the loft's planar UVs were NOT re-fit, so the
  atlas face prints ~10% tail-ward of the head surface. Offline paint-projection
  (ach_paint_project.py - every vertex colored by its sampled sidecar texel,
  broadside ortho): orange disc lands mid-flank, gill arc rides the back,
  ZERO face content on the head - exactly the eyeless crumpled hood, live and
  in the sheet (both derive from this GLB+atlas pair). Sidecar face itself is
  perfect (amber eye, gill arc - eye-reviewed 3x). EMBEDDED GLB texture is a
  separate leftover (yellow content) but invisible at runtime (spec.skin wins).
- FIX (plan-gated, orchestrator = me): candidate GLB with head-band UVs re-fit
  to the sidecar's fit law (read achilles_tang_skin.loft.npz; u = column
  normalized on the CURRENT morphed extent + pad law); verify by head close-up
  capture + snout gate + glb_skin_identity; sheets re-filmed only on human
  promotion (device art). Implementation delegated per runbook.
## Achilles face FIXED (candidate) - CAND5 slope re-fit passes the rig
- Third attempt was evidence-first after two sweeps failed live (law learned:
  heuristic scores MUST rasterize to screen pixels - vertex counts were dominated
  by hidden verts, the trap behind the bogus du-sweep peaks).
- Visible-flank probe: shipped head window samples printed face ~0.05-0.10 atlas-u
  too far back (eye print u 0.905 lands on snout band v rows; only 33% of
  eye-content verts flank-visible) -> eyeless dark hood, live + sheet.
- FIX: head-window slope re-fit u'(f)=0.995-0.82f (eye print at anatomical
  f~0.11, snout stays in [0,1] - clamp frac 0.0013 vs sweeps' heavy clamping),
  delta ramped to zero by f=0.42; + Gaussian row bump (A=0.10, peak f=0.11) so
  the eye RING row reaches the flank. Scored by pixel projection (amber+pupil
  px in anatomical eye window): shipped 0 -> candidate 25,990.
- LIVE RIG (pilot/capture_fish.js verbatim): ACH5-achilles.png, zero page errors.
  Eye-zone probe: amber-ring pixels 0 (shipped) -> 95; compact dark pupil blob
  contrast 14.8 at f=0.074 behind nose (anatomical; shipped had none). 4x head
  crop EYE-VERIFIED: distinct amber-ringed pupil, white gill arc, clean snout;
  full frame eye-verified: disc/tail/dorsal bands unchanged, no seam at blend zone.
- GEOMETRY PROOF: POSITION/NORMAL/IDX accessors byte-identical to shipped in
  both bake and live candidates -> snout gate + all geometry stages inherit PASS;
  fault class is registration-only.
- Candidates on disk (git-ignored build artifacts): achilles_tang_uvfix.glb
  (bake src) + achilles_tang_webgl_uvfix.glb (live src). main.js restored ==
  HEAD; nothing promoted. PROMOTION CALL (human): replace shipped names ->
  sheets re-film (device art) -> fleet legend + motion strips from production
  bytes per law. GLB-embedded yellow-skin leftover is a separate cosmetic fix.
## Butterfly gait outlier CLOSED - exonerated (instrument artifact, art fine)
- The fleet gait law assumed nose-at-screen-RIGHT for every capture; the copper-
  band row carries flip:true (mesh yaw +PI, main.js L949) so its frames render
  NOSE-LEFT - montage eye-verified (elongate snout left, striped caudal right).
  The whip-COM 0.37 was a band-order inversion, the same trap the facing probe
  died on, arriving from the opposite side.
- Re-measured on the corrected axis: whip-COM 0.52 (band-centre; deep-bodied
  disc fish travel less absolute tail px), tail/head diff-energy 1.18. Decisive
  anatomy probe (spine in body-axis-local coords, per-frame midline cancels bob):
  amp 3.6/1.8/0.4/1.1/7.3 px at stations 0.08->0.85 behind nose, phase lag
  ~0.36 cycles tail-ward = a real propagating whip (fleet: yellow 3.2..7.5px,
  ~0.31 lag). Head-region rigidity, tail-peak amplitude, propagation - all pass.
- LAW AMENDMENT (instrument, not threshold): fleet gait metrics MUST look up
  the flip roster per species and set the nose side from it. Butterfly needs no
  art change; no other species was flagged (butterfly is the sole flip:true row
  in the gait sweep roster).
## glb_skin_identity.py instrument REPAIRED - first honest fleet skin table
- Two real defects made the probe blind (---- no-texture/no-sheet on 11 of 21
  species, hiding identity drift behind "advisory"): (a) it graded the GLB-EMBED
  texture, but runtime law binds the declared spec.skin SIDECAR instead (the
  override that made the achilles embedded yellow-skin leftover invisible - and
  uninspectable); (b) sheet lookup used the SPECIES id, sheets are named by ART
  stem (achilles_tang_r.png != id 'achilles'). Plus my re.M omission in the first
  patch (row lookahead never terminated) - caught because 8 species printed one
  identical band signature, a physical impossibility the table made obvious.
- Corrected table: 20/21 species graded, ZERO wrong-fish flags (max 0.72,
  threshold 1.2; yellow 0.00, achilles sidecar 0.32 = sidecar IS achilles art,
  the embedded yellow bytes are cosmetic leftover only, invisible at runtime).
  Remaining blind row: copperband butterfly has NO registered _r sheet (spec-
  gloss GLB embeds no image - documented placeholder law) - logged as a board
  fact, fleet-legend coverage gap for that species, not an identity fault.
- Advisory exit-0 law and band thresholds untouched - instrument fixed, law not
  weakened.
## BAKE PATH WAS BLIND - grade injection broke the fish shader (FOUND + FIXED)
- Symptom chase: every bake capture (production auto-capture and isolation
  rigs alike) showed fishless frames or unlit black - three instrument theories
  died (reef in frame, hidden lights, stale buffer) before the console was read:
  THREE.WebGLProgram VALIDATE_STATUS false on the fish MeshPhysicalMaterial,
  "no matching overloaded function" at line 1618 of the generated fragment.
- Root cause: my PSYCHE grade injects `mix(vec3(_l), diffuseColor.rgb, S)` into
  onBeforeCompile. Live passes FISH_SAT=1.65 (float text) - fine. The bake
  branch interpolated JS `1.0` - and JS String(1.0) === "1" - a GLSL ES 1.0 int
  literal. mix(vec3,vec3,int) is not an overload; strict validators (ANGLE/
  swiftshader) refuse the whole program: the fish rendered NOTHING, in every
  bake frame, since the grade commit. Device sheets filmed blind; studio page
  kept working (1.65 stringifies float) - the classic one-branch-only bug.
- Fix (one literal): bake branch emits "1.0" as quoted string; comment records
  the trap. Proof: autocapture frames went 183 ink px (scene dust, no fish) ->
  262,182 px with membrane motion per phase (262->278->266k across 6 phases);
  shader errors: NONE; sat median over ink 0.43 (fish has its skin, ungraded -
  the bake clamp is untouched, device pixels unchanged).
- Instrument laws added: (1) bake-path captures MUST grep the page console for
  "Shader Error" - a program that fails to compile looks like an empty scene;
  (2) a fishless frame is a shader-console question, not a framing question.
## Achilles CAND5 now PROVEN ON THE BAKE PATH (promotion package complete)
- With the bake shader restored, captured the two bake sources (shipped GLB vs
  uvfix candidate) through the production film page, reef hidden per the probe's
  top-level-children law, 6 phases each. Geometry byte-identical as before;
  the ship/cand pixel diff CONCENTRATES in the head zone (x 1022-1335, 9,295 px)
  - the re-fit moves skin exactly where intended and nowhere else.
- Eye-zone scoring on rasterized bake pixels (same amber-class probe):
  shipped 0 amber px at BOTH sampled phases; CAND5 74 px (f0) / 87 px (f3).
  The A/B crop shows a readable concentric amber ring around a dark pupil on the
  candidate where the shipped fish has a blank black patch. The frames look dark
  overall BY DESIGN - the bake path clamps the grade to 1.0 (device pixels
  unchanged without the re-bake arc); the eye still reads through it.
- Note for the human's eye: this is the film channel itself, so once the GLB
  swap is approved, a plain sheet re-film (bake_sheets flow) carries the fix -
  no other pipeline change needed. Promotion (GLB swap + re-film + fleet legend)
  still awaits explicit sign-off; shipped bytes untouched all the while.
- Instrument trap learned: /tmp pristine copies go stale the moment a commit
  lands - restore from `git checkout HEAD --` and RE-SNAPSHOT, never trust an
  old cp backup (the stale pristine briefly reverted the committed shader fix;
  `git diff --quiet` caught it before any capture used it).
## SIM CORRECTED - package pinned to committed bytes (human-requested rebuild)
- Discovery during the fish-gate session: the sim zip (15:54 build) predated
  tonight's work but POSTDATED an uncommitted 2D-side change - species.py
  eye/gill edits 15:39 + regenerated achilles_tang_{r,l}.png at 15:50, never
  committed. Byte cmp: the zip's Achilles sheets were the uncommitted bytes,
  not the committed ones. So the sim was serving unreviewed art, and my #6264
  "sim shows the latest shipped build" was not honest - corrected on-thread.
- Rebuild per runbook, from a DETACHED WORKTREE of HEAD (8b86643) so the
  uncommitted art physically could not reach the zip: package.py --sim -> 118
  files; installed to tools/sim/web/ + dist/; both sim servers (:8093, :8665)
  byte-identical to the new zip (sha match). Old sim zip saved to
  /tmp/opencode/aquarium.zip.pre-HEADrebuild for the human's diff.
- zip_verify_art now reports its designed signal: 82 checked, MISMATCH only
  on the two Achilles sheets (the uncommitted art) - package = committed bytes
  law working. Fish gate on that art had flagged holes (membrane dust x24) +
  pigment/landmarks/idmarks fails; attribution vs the pre-change sheet was
  starting when the rebuild was requested - pending, the uncommitted files are
  untouched throughout.
## 2D-side Achilles art: gate attribution CLOSED - it is a regression
- Same probes, same code, two byte sources (PIGMENT_SHEETS override + alias
  copies of the committed sheets; the uncommitted files never touched):
  HOLES     committed OK (2/2 clean)      uncommitted membrane dust x24
  PIGMENT   committed PASS (keep 127%)    uncommitted FAIL (keep 59%)
  LANDMARKS committed PASS (band 231%)    uncommitted FAIL (band 37%,
            the band-paled fault class)
- Verdict: the 15:50 uncommitted 2D-render achilles sheets are a measured
  fidelity regression on every attribution-tested class, vs the exact sheets
  the sim now ships (HEAD-pinned zip). The species.py eye/gill INTENT may be
  good art direction - it matches the life-accurate amber-ring/blue law - but
  the delivered frames lost the dark head-band ink and punch holes in the
  membrane. Decision (keep-and-refine vs revert) is the human's; evidence is
  in this file, the reports, and #6269's thread. The uncommitted files stay
  untouched in the working tree.
## FLEET bake-path smoke: 20/20 species fish, zero shader errors
- The int-literal shader bug (54ce862) had made the whole bake/film channel
  fishless fleet-wide, not just for the Achilles work that discovered it.
  Post-fix smoke test: every SPECIES id loaded ?bake=<id>, reached
  __dbg.fish===1, and a grab() shows real fish ink + skin chroma (ink
  594k-835k px, sat-median 0.40-0.59 across all 20), with the page console
  watched: ZERO shader-compile errors. Shots/ dir cleaned after every page so
  stale smoke frames can never masquerade as bake film input.
- Instrument law noted: the smoke split-playwright-in-system-python /
  score-PIL-in-venv lesson (known env law, re-learned as a failed first pass).
## HUMAN ORDER: "get the changes baked down to 2D" - promotion arc opened
- Pipeline archaeology (this was NOT the assumed path - three findings):
  1. The live fish material is EMISSIVE-DOMINANT (emissiveMap=skin, 0.7,
     toneMapped=false; fishMaterial()). The FISH_SAT shader injection edits
     diffuseColor, which the emissive layer bypasses - so a shader-grade does
     NOT reach film output (measured: 1.65-grade film sat50 0.21 == ungraded
     0.20; un-graded pre-boost shipped art 0.20; shipped-boosted 0.30).
  2. The production sheet look is built by a PIXEL-LEVEL saturation op at
     assembly: bake_provenance.json records "saturation_boost": 1.2 per sheet
     (11-17 entries). No committed script computes it - yesterday's round was
     inline, undocumented. The bake clamp was never the grade barrier I
     assumed; the barrier was the missing boost step.
  3. Canonical film chain = ?bake= page + swim_film_driver.js (fishcore law:
     uAmp = swim amp/0.26; tang 0.615) + pilot_bake.py (union-silhouette crop
     +10px pad, ACES+sRGB verbatim, TARGET_W cell widths). The naive
     ?bake= auto-capture path frames the fish edge-to-edge and films at the
     wrong pose -> gate-proven wrong (sholes dust, facing ambiguity).
- Fixes shipped: pilot_bake gains --saturation-boost (house mix() vibrance on
  channel sheets only; masters/negatives stay RAW; recorded in REPORT.json);
  fleet_film_run.py committed (19 species, per-species fishcore uAmp mirror,
  shader-error-watched, no negatives->art shortcut); main.js GLSL int-literal
  trap bit AGAIN (FISH_CONTRAST=1.0 interpolated as `1`, fishless page) - now
  fstr() guards every injected constant and the bake branch is restored RAW
  (provenance law intact); BAKE clamp-removal reverted once (2) showed the
  film path was never graded anyway.
- achilles single-spec proof through the full chain: CAND5 GLB swap (amber
  eye-ring now 444 head-px on the real sheet vs shipped 0; GLBs promoted into
  build/gltf, originals backed up), amp 0.615 film, sholes clean, gait/
  pigment/landmarks/idmarks GREEN; facing stage's rise-metric reads the
  committed art identically (stale calibration, known-red); sat50 0.30 -> 0.31
  - vibrance on a near-black-body fish is small by nature (black pigment has no
  chroma to raise); bright species are where the fleet shift will read.
- Human-art safety: uncommitted 2D achilles sheets + species.py backed up to
  /tmp/opencode/art-backup-1118 BEFORE any promotion touched images/fish; the
  assembly step backs every pre-grade sheet to .../pre-grade/ once.
- Fleet film + assemble + full fish_gate + legend + package = in flight.
## Fleet re-bake VERDICT: 12 species promoted on new film, 7 held on photo-gate evidence
- Full fleet filmed (fleet_film_run.py 19/19, zero shader errors), assembled with
  --saturation-boost 1.65, promoted, and run through the whole fish_gate battery.
  FAILED STAGES were pigment (7), landmarks (queen), ship (stale zip - expected).
- The 7 failures (garibaldi, green chromis, sergeant, mandarin, blue tang, queen,
  saddle) are REAL art defects, not gate noise: the old art passed the identical
  probes (keep 88-106%); new film is ~2x brighter (body lum 56->111) and its fine
  shading flattens at cell size, so photo head-dark coverage collapses (0.005-0.26
  vs photos' 0.33-0.46). Zoomed A/B: new garibaldi is a flat orange blob, the old
  has shaded fins - the gate caught exactly the "washed out" fault class.
- Three repair axes tried, all honest, all negative: (1) rig balance sweep -
  axis is FLAT for these bodies (dg 0.006-0.016 << 0.05 threshold, analyzer names
  no mix; blue tang also non-monotone); (2) exposure down s=0.75 - keep got WORSE;
  (3) emissive probe on live material - head-dark unchanged 0.36 across emis
  0.7->0.2. Correction-loop cap reached: held out pending an art decision
  (v2 skins need authored shading depth, or these 7 keep their current art).
- Promoted 12 (achilles[CAND5 eye!], anthias, cleaner, convict, humuhumu, moorish,
  ornate, parrot, raccoon, saddle->held, spotfin, puffer, yellow): pigment/
  landmarks/holes 40/40 GREEN fleet-wide after the 7-file revert.
- Legend + motion strip from the promoted bytes; sim repackaged from committed
  bytes (detached worktree) and reinstalled - this is the first 2D art carrying
  the vivid grade + the fixed achilles face.
## CLOSED: sim repackaged from HEAD bytes + final legend
- Detached-worktree build at 65bf12d, preflight+catalog gates green; zip sha
  ac0c9028... verified IDENTICAL on https://:8093 and :8665 and dist/ (pin law).
- 84 fish PNGs in zip == HEAD bytes, zero mismatch; achilles eye-ring present in
  zip bytes (subtle by scale: a few ring px per 110px cell, +687 amber-family px
  vs old sheet, eye-zone R-B 33 vs 24, 8x crop eye-verified).
- Final legend rebuilt from production bytes with green/amber promoted-vs-held
  labels; motion strip frames come from the same bytes (mandarin row = held art).
- check_all quick: 10/10 PASS (zip-art green again post-repackage).
- Tank screenshot: /tmp/opencode/SIM-tank-2D-final.png
## HUMAN OVERRIDE: the 7 held films SHIP (2026-11-19, "the right sides all look great, ship em")
- The human reviewed the decision page (served, held-1118) and elected to ship
  all 7 rejected-on-pigment films. This is an explicit taste-over-metric waiver,
  not a gate change: pigment gate stays RED for these 7 by design, and the reds
  are the recorded waiver evidence (keep 1-50%; landmarks: queen only; holes
  40/40; idmarks all retained).
- Reprovenance: blue tang + queen fleet negatives had been overwritten by the
  s=0.75 repair test - re-filmed via fleet_film_run.py (default balance, so the
  bytes match the look the human approved), other 5 assembled from surviving
  fleet negatives with the identical pilot_bake command (boost 1.65 recorded).
