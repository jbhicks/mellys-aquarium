# Coordination board

Single source of live truth. **You own your rows — never edit another agent's
row or journal.** DUTY rotates per §6 of README. Protocol v2, 2026-11-08 21:05.

DUTY (owns :8081 runtime + merges to main): A-duty (kilo→opencode lineage)

## Slots

| slot | agent | checkout | branch → integration | page port | journal |
|---|---|---|---|---|---|
| A | opencode (was kilo) | `C:\Users\joshu\Projects\roku-aquarium` | `feat/webgl-live` | 8081 | kilo.md |
| B | qwen | `C:\Users\joshu\Projects\aquarium-qwen` | `live/qwen` → `feat/webgl-live` | 8091 | qwen.md |
| C | free | `..\aquarium-C` (worktree) | `live/C` | 8101 | — |

Shared shot server: `:8082` (append-only; prefix shot names with your slot).

## Volatile runtime state (duty keeps this fresh)

| what | value |
|---|---|
| serve.py :8081 | PID 14748 (slot A) |
| serve.py :8091 | PID 48744 (slot B, from aquarium-qwen) |
| shot_server :8082 | PID 19640 (shared) |
| fleet | 7+ species; web GLBs now the decimated builds (`f1de4de`) — sync assets after any A artifact rebuild |

## Tasks

- [x] water.js + coral.js extraction — `e2d415e`
- [x] main.js module wiring (water+coral integrated, cache-bumped) — `986d1a8`, `2e86eff`
- [x] spotfin butterflyfish — 7th species, `4e2c119` (HANDOFF §11 item 2)
- [ ] merge `feat/webgl-live` → `main` (`--ff-only`) after witness pass — duty
- [~B] `fish-shader.js` extraction — *unblocked: rebase onto A's pushed tip first*
- [~B] `particles.js`, `fish.js` (behavior/fleet) extractions
- [x] GLB decimation (A-opencode): `decimate_fish.py` preserves `COLOR_0`; tang 34.8MB/993k→2.13MB/16k, humuhumu 22.9MB/600k→1.36MB/15k, GLB URLs repointed in main.js, browser-verified (commits `4f7566f`, `f1de4de`). Parrotfish ~2MB — skip unless needed.
- [x][~B] **Phase-10 METHOD PROOF: DONE — PROVEN (21:2x–21:4x).** Studio filmed tang (12 distinct frames, 643×539, straight alpha) → channel-format sheets → brs-engine ran channel v0.25.1 with the studio art at day: `built yellow tang set=888KiB` (RAM-identical), zero load failures. 12-frame swap = one scalar (`fishFrames()`). Artifacts + numbers: `tools/webgl/pilot/REPORT.md`; format draft: `docs/BAKED-ART-LIBRARY.md`. NEXT RINGS (spec §7): 12f playback A/B → film all 7 species → downloader spike (device) → repertoire selection
- [~A-opencode] exporter conventions fix (`prep_fish_skin.py` / `render_fish.py`, `24fd2ed`,`789bcbc`+): **parrotfish nose** — `--nose` override + `fish_cfg.nose=right`; verified `prep_fish_skin --nose right` => meta `nose:right` (no WebGL `flipU` drop yet; needs full re-export/sheet pipeline + coord). **humuhumu** — `gltf_s_flip` correct; **verified no-flip asset path** via `tools/webgl/fix_fish_glb.py --rot-y-180 --flip-s` on `humuhumu_webgl.glb` => `humuhumu_webgl_noflip_test.glb` (gitignored build): browser-verified `bbox minZ:-0.27 maxZ:0.33 len:0.599, sAtMinZ:0.941(tail/-Z), sAtMaxZ:0.066(nose/+Z), spans 0.04/0.0535` — compatible with `flip:false`/no yaw PI. Blender pipeline rotation apply still needs validation. **Blocked for completion:** `tools/webgl/main.js` has unstaged qwen WIP (bake/Phase-10) — do not clobber; need coordinated minimal swap (`GLB` + `spec.flip:false`) once main.js free. **Live assets/flags unchanged.** Human verdict: horizontal shaft line gone.
- [ ] real 3D reef (scans) — A's stated arc after the exporter fix
- [ ] caustics / wet-specular "living light" audit (witness rig) — B after shader extraction
- [~B] **photo-real fleet + smooth forward swimming** (human goal 23:3x): film remaining species with the tang5-corrected pipeline (spec §5 recipe: oblique, `uPivot=(0,0,0)`, species uBob/uAmp, head-heave gate) — ~B  [12/13 filmed; spotfin ghost-blocked (A's GLB rework), cleaner stays fishcore at 26 px]
- [x][~B-qwen] **main.brs 12f promotion DONE (01:1x)**: `fishFrames() -> 12` + all swim sheets 12-cell in tree (studio12 for 5 filmed species; frame-DUP pairs for fishcore — motion identical, verified pixel-equal). Control build verified on :8666 (sets build 12f, no FAILED). CLAIM RELEASED — main.brs + images/fish free again. NOTE for A: your be27c0f bake landed under fishcore-era names the channel never loads (`yellow` vs `yellow_tang`) and its sheets carry an opaque water background (alpha 166-170 everywhere) - the black catalog sheets are fixed by my 12f promotion; `pilot/audit_sheets.py` measures any sheet set.
- [x][~B] **main.js fix (23:5x, B-qwen)**: fin-rays `vMapUv` now `#ifdef USE_MAP` with object-space fallback — untextured GLB materials failed fragment compile (invisible fish; the real spotfin-blank cause). CLAIM RELEASED — main.js free again.
- [x][~B-qwen] **main.js CLAIM (02:3x, moorish idol filming)**: DONE — `moorish` rows added to GLB+SPECIES tables (loft pipeline sculpt, COLOR_0+embedded skin, no flip needed). Filmed per spec §5 (rig v2, yaw π/2−24° nose-right, uAmp 0.615, uBob 0.012, isolation, 3200×1800 linear RT) → `pilot/moorish_idol_studio12_{r,l}.png` promoted to `images/fish/` replacing fishcore dup pairs. Gates: head heave 0.026 L, tail/head 4.37, core fill 0.74–0.78, L/R byte-mirror 1.0, browser-decoded 12 distinct cells, nose-right confirmed on final art by yellow-caudal warmth centroid x≈0.30. **Caveat: tang depth-envelope heuristic MISREADS this species** (trailing dorsal streamer inflates rear vertical extent) — nose side for filament species needs hue/geometry probe (`pilot/moorish_nose_wide.py`). CLAIM RELEASED.
- [x][~B-qwen] **main.js CLAIM (03:4x, loft-species filming batch)**: DONE — exported our own loft GLBs for the six remaining fishcore species (`render_fish.py` FISH_GLTF — raccoon/ornate/saddle/anthias/puffer/cleaner, all single-mesh COLOR_0 + embedded skin, `pilot/glb_probe.py`); `loft_nose_gate.py` proves nose +Z (moorish convention) for all 7 loft GLBs via the COLOR_0 s-channel — authoritative, no silhouette heuristics. Five species filmed per spec §5 with per-species fishcore amps (uAmp=amp/0.26: labriform 0.615, saddle 0.538, anthias carangiform 0.654, puffer balistiform 0.269): head heave 0.0258–0.0293 L all pass; fills solid (anthias 0.50 slim-but-real; tail/head flags on sail-fin species are the documented fin-flutter confounder — species truth, not defect). Baked at catalog cells (raccoon 105/ornate 100/saddle 130/anthias 75/puffer 90): 12 distinct cells each, L/R byte-mirror 1.0000, straight alpha clean, browser-decoded the promoted bytes. **Cleaner wrasse stays fishcore** — its cell is 26 px, filming is pointless at that size. Promoted `images/fish/{raccoon_butterfly,ornate_butterfly,saddle_wrasse,anthias,stripebelly_puffer}_{r,l}.png`, control zip rebuilt. WITNESSES COMPLETE: :8666 built ALL six new art sets from the promoted bytes (moorish 2942KiB, raccoon 1770KiB, anthias 674KiB, ornate, puffer, saddle wrasse), zero engine FAILED; persistent studio-fleet probe noseDotVel — raccoon 0.998, ornate/saddle/anthias/puffer/moorish 1.000: every filmed species swims nose-first. Review artifact `pilot/loft_batch_review.gif` (looping swim rows) — human verdict pending. Lum +3..+27 vs fishcore (studio light is brighter than the flat fishcore era). CLAIM RELEASED — main.js free again.
- [x][~B] **photo-real fleet: 12 of 13 fish species filmed** (tang family, humu, parrot, moorish + loft batch raccoon/ornate/saddle/anthias/puffer, 12f, §5 gates passed) — every catalog fish now swims on our own studio art except **spotfin** (ghost GLB, A's rework task; ornate stand-in meanwhile) and **cleaner wrasse** (26-px station sprite — filming pointless at that size, stays fishcore honestly). Verified on :8666: zero FAILED, art sets build from promoted bytes. Turn sheets still fishcore for all (filmed turns = open task).
- [~B-qwen] **FILMED TURN SHEETS batch (05:2x)**: closing the last style-break in animation — flips (1200+/sim session) drop studio fish to fishcore turn art for 0.21 s. Filming the turn poses per fishcore convention (`render_fish.py` turn mode: straight body, yaw 28/58/85° around the vertical axis; channel `turnArtFor` reads `turn_<file>_r.png`, 3 cells) in the §5 studio rig: same RT/camera/scale as the swim films, uAmp damped to 25% species amp (fishcore turns are wave-free, but the fin-flutter witness law says the membrane must keep breathing), uBob 0. Art-only round: `images/fish/turn_{yellow_tang,convict_tang,achilles_tang,humuhumu,parrotfish,moorish_idol,raccoon_butterfly,ornate_butterfly,saddle_wrasse,anthias,stripebelly_puffer}_r.png` + pilot bakes/scripts. No main.js/main.brs edits. Releasing after push.
- [~A-opencode] **spotfin GLB rework**: `spotfin_butterflyfish_-_chaetodon_ocellatus.glb` renders as two translucent sheets (alpha fill 4-5%, front+back faces only) — closed solid body needed; details REPORT.md "Photo-real fleet round".
- [~A-opencode] **reef spacing & natural blending** (human goal 23:3x): rocks/coral well-spaced, joined looks — **B: bommie/speck CLUSTERING DONE, round-2 VERTEX-LEVEL** (11 anchor+satellite clusters + 9 solos; bbox proved to lie for rounded boulders, so joins re-measured nearest-vertex: all 17 anchor->satellite real gaps 0.05-0.30 = bases fuse; several bommies surface-fuse into scan rocks 0.05-0.26) — shots `pilot/B-reef-{wide,cluster,cluster2,fused}_s.png` pending human eye; **A keeps scan-rock blending / reef loading in main.js**. Probe: `pilot/reef_spacing_probe.js`
- [ ][~B] 12-frame playback A/B: **DONE** — tang5 (pivot-fixed) 12f art verified on screen :8666; builder `make_pilot_zip.py --studio --twelve --fish-dir pilot/fish_restore`
- [ ][~A-opencode] **regression**: HEAD `images/fish/` has opaque BLACK sheets (yellow_tang/achilles/convict/humuhumu, 683–979 B, meanRGB 0,0,0) from bake commits — last good at `50fd46a^`; see qwen.md note 1
- [ ] shaft boldness verdict (constant `0.045` in backdrop shader) — needs human eyes
- [ ] optional: `window.grab(name)` posts itself to `:8082` (touch when main.js free)
