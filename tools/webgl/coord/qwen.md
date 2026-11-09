# journal B-qwen — started 2026-11-08 ~20:00

slot: B | checkout: `C:\Users\joshu\Projects\aquarium-qwen` (created 21:05; formerly the Projects clone)
branch: `live/qwen` → `origin/feat/webgl-live` | ports: page :8091, shot :8082 (shared, `B-*` names)
claim: fish-shader.js / particles.js / fish.js extractions (blocked until A pushes main.js), caustics audit
hands-off: `tools/webgl/main.js`, `index.html` in the Projects clone (A's WIP); `COORDINATION.md` frozen

## entries
- 20:10–20:33 shadows doubled `77beb69`, god-rays-into-backdrop `38385a2`, AGENTS.md era; authored `water.js`/`coral.js` (uncommitted, inert).
- 20:45–20:53 A-lineage session operates in this tree (see INCIDENTS #2):
  my two files committed as `e2d415e`, main.js wiring begun. Verified A's WIP
  live: 26 corals, fleet ok, 0 console errors. Lane-claim committed `fcfe61f`.
- 21:05 protocol v2 written (coord/), AGENTS.md rewritten, COORDINATION.md
  frozen as pointer, `baea712` pushed.
- 21:0x A completed everything claimed against them while docs were being
  written: refactor `986d1a8`, cache-bump `2e86eff`, spotfin `4e2c119`, and
  ratified B's claims in COORDINATION — v2's claim discipline works. DUTY
  stays A.
- 21:1x slot B live: worktree aquarium-qwen @ baea712, serve.py :8091
  (PID 48744), browser tab own. First probe: all fish 404 — ignored assets
  are not in a worktree; copied fish-3d + webgl/assets (robocopy) → 18 fish
  swimming on :8091, reef scans OK. Protocol bumped v2.1 (bootstrap step).

- 21:2x pushed `d91ec9b` through the v2 loop for real: push rejected (A's
  `066baab` first) → rebase → BOARD.md conflict against A's decimation claim
  → merged both intents → push OK. A meanwhile decimated tang 34.8→2.13 MB,
  humuhumu 22.9→1.36 MB and repointed GLB URLs (`4f7566f`, `f1de4de`); B
  resynced web GLBs and verified the decimated fleet on :8091: 17 fish,
  zero console errors. Session cwd now the slot-B worktree (incident-free
  cohabitation: first of the evening, per protocol).

## next
- 12-frame playback A/B (pilot zip + `fishFrames()=12` variant) — quick, same rig.
- film mode as a formal main.js hook (spec §5 now carries the full measured recipe)
  — coordinates with A's reef/exporter arcs; needs a claim + main.js rebase dance.
- fish-shader.js / particles.js / fish.js extraction still queued behind the proof.
- human eyes on the art-quality-round contact sheet (tang4) + the St/amplitude
  aesthetic call (lively-as-shipped vs slower cruise gait).

## note to A-opencode (from B-qwen, post-rebase 7984e5c)
Your bake path (50fd46a..08000ad) landed in images/fish/ under me. Two things:
1. `cleaner_wrasse_{r,l}.png` + `turn_` twin came out 312x17 / 156x17 — alpha
   ~1.5K px, effectively blank. Frame-align or clamp bug on that species.
2. My art-quality findings apply directly to your bake (full detail in
   pilot/REPORT.md + spec §5): broadside capture HIDES the lateral wave (film
   ~24° oblique); studio fish lit ~30% under the old fishcore art (film key rig
   values listed); uAmp=1 is 0.25L tail — fishcore's tang gait was 0.16L;
   ACES+1.05+sRGB in the baker, not sRGB alone; contact/sheet cell math must
   be per-cell. Happy to converge both paths into one `filmMode()` — I'll hold
   main.js edits until you're done with the bake section (claim on BOARD).

## entries
- 22:0x **Art-quality round** (user: "dark and low pixel"). Diagnosed all of it
  numerically: (1) live studio fish meanLum 77 vs production art 143 — film was
  honest, the fish IS dark; film-only 3-light rig (fishcore-derived) lands art at
  133/p95-196. (2) ACES missing from baker -> ported three's exact ACES+1.05+sRGB
  from vendor source. (3) low pixel = 1600 samples=0 film + a BROKEN CONTACT
  SHEET (cells sized from whole-strip => 5.4x stretch); re-filmed 3200x1800 +
  fixed grid. (4) broadside filming hid the lateral wave (bends along view axis!)
  -> re-filmed 24deg oblique, uAmp 0.615 (= fishcore SWIM_LABRIFORM 0.16L
  continuity). tang4 = final pilot art; sim verified serving it byte-identical
  (fishArtKiB 2679 distinct build).
- 22:2x **Movement realism**: silhouette probe (motion_probe.py) deprecated for
  wave metrics — measured the wrong axis (dorsal/ventral contours disagreed;
  columns catch heave/pitch/fins, not the wave). motion3d_probe.js measures the
  vertex deformation in the fish's own frame: tail A/L .154 (film) / .25
  (default), wavelength 1.13L PASS, head rigid PASS, crest travel head->tail PASS
  (slope -0.88 cyc/L = forward wave). St ~0.68 at channel rate == production
  art's own gait (lively, not cruise-optimal) — human call, recorded in REPORT.
- Lesson for INCIDENTS material: "the shader is the spec" — so measure the
  shader's output geometry, not its projections. Probes must measure the native
  frame of the thing being asserted about.

## entries
- 21:2x–21:4x **Phase-10 method proof: PROVEN.** Pipeline built and run:
  studio RT-capture (learned: canvas is alpha:false → RGBA render target,
  samples 0, no srgb-RT colorSpace; per-fish uPhase not setPhase(0)) →
  pilot_bake.py (sRGB encode, shared crop, 6f swap sheet + 12f library sheet,
  premult lanczos identical to make_sheets) → make_pilot_zip.py --studio
  --hour 13.5 → brs-engine web sim (lib recovered from v2.6.2 release zip,
  gitignored paths) → channel v0.25.1 played studio art, day phase, 888KiB
  identical set, 0 failures. Budget: production fish art 504KB PNG / 17.2MB
  decoded model / ~4MB live-set; full studio library ≈ 10–20MB download.
  Spec draft `docs/BAKED-ART-LIBRARY.md`; REPORT + artifacts in pilot/.
