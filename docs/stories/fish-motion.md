# Fish motion stories

Goal: fish should propel themselves through water, not translate fixed pictures
or flash through a card flip. All motion must remain cheap BrightScript state
and prebuilt compositor regions; the expensive deformation is filmed offline.

## FISH-MOVE-01 — Full-turn continuity and pivot-stable art

**Priority/status:** M1 / Ready after affected assets pass M0.

### Viewer story

When a fish reverses, I see its head lead, its body narrow through a head-on
view, and its far side come around. Its size, center, illumination, and tailbeat
remain continuous. There is no visible sprite swap.

### Current evidence

- `source/main.brs` starts a fixed 0.21 s turn on a facing reversal.
- `tools/webgl/pilot/turn_film_driver.js` supplies only 28°, 58°, and 85° poses.
  The second half of the reversal is absent; near-head-on art cuts directly to
  the opposite broadside swim cycle.
- Turn exit resets `animPh` to zero and forces swim frame zero.
- `turn_bake.py` recenters each pose from its content bbox. A shared fit cap can
  shrink the whole set when straight-body poses exceed the swim cell.
- Swim and turn drivers have not historically shared every orientation rule;
  flipped species need explicit continuity proof.

### Implementation shape

1. Add one shared film-staging function for swim and turn art, including model
   identity, orientation correction, anatomical pivot, camera, light, tone,
   scale, and phase.
2. Film a complete reversal with entry and exit broadside poses and both halves
   of the arc. Start with a measured prototype range of 7–12 poses, not a fixed
   fleet-wide mandate. Include intermediate poses near head-on where the
   silhouette changes fastest.
3. Store one anatomical anchor per cell. Do not independently recenter poses by
   their content bounds. Preserve the same world-to-cell scale across the arc.
4. Keep the body appropriately restrained while fins continue a compatible
   phase. Entry and exit art must match a real swim pose rather than an
   unrelated rest pose.
5. Extend the art manifest with pose angle, anchor, source hash, cell size, and
   frame count. Do not leave `3` and `0.21` as implicit contracts scattered
   through the channel.
6. Prototype yellow tang and one difficult loft species. Choose puffer only
   after its canonical orientation is green; spotfin is suitable only after its
   hole/geometry gate is green.

### Regression coverage

- Every catalog species has the declared number of turn cells and no silent
  fallback to the legacy three-pose path.
- Verify pose order and direction from model/capture metadata plus rendered
  landmarks, not filenames or a silhouette heuristic alone.
- Consecutive anatomical-anchor and scale deltas stay within calibrated limits.
- Entry/exit images match the corresponding swim view and preserve gait phase.
- Apply alpha, hole, clipping, fill, L/R mirror, and tone checks to every cell.
- Capture old/new turn sequences at identical camera, light, phase, and size.

### Acceptance

No missing second half, no near-head-on-to-broadside cut, no frame-zero restart,
no bbox-driven sliding, no scale pumping, and no visible change of light or
species. The orchestrator reviews motion at normal Roku display size before
fleet promotion.

## FISH-MOVE-02 — Motion-driven turns and ordinary course changes

**Priority/status:** M1 / Ready; depends on FISH-MOVE-01 prototype art.

### Viewer story

A fish turns along a curved path at a plausible speed. Small course corrections
show partial yaw; climbing and diving show pitch; harder turns show a restrained
bank. Relaxed puffers and triggerfish do not snap around like frightened tangs.

### Implementation shape

1. Replace the fixed turn countdown as the source of pose progress. Integrate a
   desired heading, limit angular velocity/acceleration, and select the art cell
   from achieved angular progress. A timer may remain only as a watchdog.
2. Make position follow the displayed heading. Ease translational speed through
   the arc; do not reverse velocity in one update while the art catches up.
3. Preserve `animPh` across the transition. Select the outgoing swim frame from
   phase and pose continuity rather than resetting it.
4. Add a small partial-yaw/pitch/bank repertoire for near fish. Quantize with
   hysteresis so hovering fish do not chatter between cells.
5. Drive turn duration and bank limits from species, size, speed, and behavior
   state. A curious hover, grazing correction, flee response, and full reversal
   should not share one duration.
6. Keep edge behavior unchanged: fish still enter and leave freely and do not
   pace against an invisible wall.

### Regression coverage

- Simulated turns have monotone heading progress and bounded angular velocity.
- Nose direction and trajectory agree throughout cruise and escape turns.
- Pose hysteresis prevents high-frequency direction/cell oscillation.
- Turn interruption, predator cancellation, cleaning, grazing, and leaving do
  not strand a fish in a partial-turn state.
- Runtime work remains an index selection plus existing sprite updates.

### Acceptance

No fixed-duration card flip, no instantaneous velocity reversal, no backward
swimming while art catches up, and no pose chatter. Ordinary direction changes
are visible without becoming exaggerated. A reversal-prone simulator scenario
shows stable behavior for repeated turns and interrupted turns.

## FISH-MOVE-03 — Swim-gait correctness and species-specific propulsion

**Priority/status:** M1 / Ready; begin with diagnosis before changing the wave.

### Viewer story

The body wave travels from head to tail, the caudal fin trails the peduncle, and
the tail does not appear to reverse or flap arbitrarily. Fish speed and stroke
effort agree. Different families move differently.

### Current evidence and hypotheses

- The base `ph - 0.80*s` law is intended to propagate head→tail. Do not reverse
  its sign globally to fix one asset.
- Authored `s`, geometry nose, texture eye location, and runtime flip flags can
  disagree. Puffer history proves this is a per-asset correctness issue.
- Roku changes frame frequency with speed but currently reuses one baked stroke
  amplitude; WebGL changes amplitude dynamically.
- Body wave, caudal lag, bob, yaw breathing, pitch, and membrane ripple can
  compound into an unclear flap.
- The mesh is displaced without anatomical caudal articulation, and WebGL does
  not currently correct normals from the deformed positions.
- Turn exit currently creates an artificial phase discontinuity.

### Implementation shape

1. Instrument head, peduncle, caudal base, and tail-tip motion in model and
   screen space. Audit every species, both directions, all frames, and turn
   entry/exit. Establish whether the defect is orientation, phase, projection,
   geometry, or a genuine waveform error.
2. Correct canonical `s`/orientation rather than adding global sign patches.
3. Reduce non-anatomical bob/yaw where it masks propulsion. Separate caudal-fin
   rotation from trunk undulation and preserve approximate body length/volume.
4. Correct normals from the deformation or move to a small spine/skinning rig.
5. Define gait families: tang/butterfly, wrasse/parrotfish, anthias,
   triggerfish/puffer, and cleaner. Add independent pectoral/dorsal/anal motion
   where the anatomy requires it.
6. Film slow/cruise/burst variants where visible at Roku size. Select and blend
   state by effort with hysteresis; do not simply play one cycle faster for
   every speed.
7. Retune only after A/B review. More frames are not the default fix; current
   24-frame art plus 60 fps presentation is already a reasonable cruise base.

### Regression coverage

- Posterior wave propagation and caudal lag hold in model space for all fish.
- `_r` and `_l` preserve frame order and direction; eye/nose faces travel.
- Loop wrap and state transitions stay within the cycle's own pose-speed range.
- Head heave remains bounded; tail motion exceeds head motion by a calibrated
  species-family range rather than one universal threshold.
- Effort changes do not cause an abrupt amplitude or phase jump.
- Deformed-normal A/B shows lighting following the surface.

### Acceptance

No tail-first travel, reversed wave, caudal/peduncle inversion, loop jump, or
frame-zero transition pop. Stroke amplitude/frequency agree with effort, and
species movement remains distinguishable at normal display size.

## FISH-MOVE-04 — Continuous pseudo-depth and foreground passes

**Priority/status:** M3 / Blocked until the pose and runtime prototypes establish
art switching, memory cost, and hysteresis.

### Implementation shape

- Give each fish continuous virtual `(x,y,z)` state and project to screen.
- Quantize projection into enough depth tiers to avoid visible steps; migrate
  art sets with hysteresis and preserve the current animation phase.
- Derive scale, speed, fog, schooling distances, collision, shadow, and
  compositor z-order from the same virtual depth.
- Add an occasional large-enough foreground tier in front of foreground reef
  layers. Do not upscale low-resolution near art into a blurry hero fish.
- Add gentle camera drift only with overscanned scenery and synchronized fish
  projection; no exposed layer edges.

### Acceptance

Fish approach/recede smoothly, pass through intended reef depth bands, and make
occasional foreground passes without z-popping, resolution pumping, memory
warnings, or a drop below the measured frame-rate target.
