# Rebuilding the scenery layers — what is and is not reproducible

**Status: the scene build is NOT bit-reproducible from source.** Read this
before promoting any scenery change, and before believing a rebuild.

## The three reasons

1. **The photo-plant cut-outs are not byte-stable.**
   `tools/fish-photo/plants/cut/*.png` is git-ignored and is regenerated from
   `tools/fish-photo/plants/src/*.jpg` with `cutout.py`. A regeneration on
   2026-11-15 produced a `mid_reef` whose overlapping 183 rows differ from the
   shipped file in **1,742 pixels (0.95%)**, max channel delta 251 — small,
   but real, and caused by the tool/environment (resampling) rather than by the
   art. A cut-out set that does not reproduce the shipped layers is a
   **stop-and-report** condition, not a licence to proceed.

2. **The F1 tail is applied out-of-band.**
   `floor_fix.py` patches the *production* file to add the below-frame tail
   (`mid_reef` 183 → 191 rows). `build_scene.py` therefore never produces the
   shipped `mid_reef` directly; the builder output is structurally 8 rows
   short. The tail is a one-shot patch, not a build step.

3. **The preview step used a dead path** (fixed 2026-11-15: `FISH` was
   hardcoded to `/workspace/roku-aquarium/images/fish`, a Linux container path
   that does not exist on any real machine, so the composed previews crashed
   after the layers had already been written).

## The correct procedure for a scenery candidate

1. Build the layers into the scratch `out/` directory:
   `python tools/fish-render/scenery/build_scene.py` (never writes
   `images/scenery`).
2. **Diff against the shipped bytes** rather than expecting equality:
   compare `out/<layer>.png` with `images/scenery/<layer>.png` and report the
   changed-pixel count, the maximum channel delta, and the changed region. Any
   change outside the intended element's footprint is a stop condition.
3. Apply the F1 tail the same way the shipped file got it
   (`floor_fix.py --terms F1`), then re-diff.
4. Run the gates on the *promoted* bytes: `caustics_gate.py`,
   `floor_gate.py`, `preflight.py`.
5. Promote by copying the reviewed candidate PNGs into `images/scenery`, and
   record the changed-pixel diff in the evidence JSON. A promotion is a
   **byte swap of reviewed candidate art**, never a "rebuild and hope".
6. Prove the shipped scene still matches the reviewed candidate with a
   simulator A/B at actual display size.

## What this means for the parked v0.25.27 lobe hero

The `REEF_LOBE=0` build on the transfer machine produced
`out/mid_reef.png` sha `66100ae9f4e605e59d8440d1c55429002742304797a9b02cf636d2088c201921`
(183 rows) against the shipped 191-row
`16da1685b14175cd1d6195be2ac1e7298d291bfeac655cc15bb040b642daec60`.
The two are **not** expected to be equal: the builder omits the tail, and the
regenerated cut-outs differ by 0.95% of pixels. The candidate is therefore
judged by the containment diff and the simulator A/B, exactly as the brain and
Pavona heroes were — not by byte equality.
