# WebGL aquarium (the 3D proof)

The Roku channel cannot run OpenGL (see DEVLOG §18q/§18r: no GL component
exists on the 3830R and the NDK is partner-only), so the main product stays
baked sprite sheets. This directory is the other half of the bet: the **same
fish, live**, on hardware that does have a GPU - a Shield, a phone, a laptop.

It is not a mock-up. It loads the actual GLB that `tools/fish-3d/render_fish.py`
exports (one mesh, one projected skin, one `fin_s` vertex attribute) and runs
the *analytic* swim wave from the bake in a vertex shader. The Roku gets six
frames per species; this gets continuous motion from the same maths.

```
python tools/webgl/serve.py 8091         # slot A page port (B:8101 C:8102;
                                          # never the 8081 default — strixite shim)
```

Open `http://<this-machine-ip>:8091/tools/webgl/` on the Shield.

## What is here

| file | what it does |
|---|---|
| `index.html` | the page (import map for the local three.js build) |
| `main.js` | scene, light rig, the living fleet, the coral kit, the reef, shaders, caustics, motion |
| `vendor/` | three.js r1xx module build + GLTFLoader + the GTAO post chain (no CDN, works offline) |
| `assets/sand_tile.png` | seamless sand tile made by `tools/fish-render/scenery/sand_tile.py` |
| `decimate_reef.py` | Blender script that crops and decimates a downloaded scan |
| `serve.py` | LAN server with the right MIME types, no caching |
| `shot_server.py` | tiny POST receiver used to pull frames out of a headless browser |

The reef assets under `assets/reef/` are Git-ignored (like the fish GLBs).
A fresh clone has to fetch them again - the coral scans are the important
ones now:

```powershell
python tools/fish-3d/sketchfab_download.py 56651863b1a34eaa9f9255716ca7a2df tools/webgl/assets/reef/coral/pavona glb
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background `
  --python tools/webgl/decimate_coral.py -- tools/webgl/assets/reef/coral/pavona/pavona_coral.glb tools/webgl/assets/reef/coral/pavona/pavona_coral_small.glb 14000
```

`tools/webgl/find_coral_scans.py` searches Sketchfab for openly-licensed
coral models and prints their uids; `decimate_coral.py` trims and decimates
one; `sketchfab_size.py` reports a model's download size without fetching
it.

## Working on the WebGL branch

**Purpose.** This directory is the live half of a two-layer bet. The Roku
product stays baked sprite sheets (DEVLOG §18q/§18r: no GL component exists
on the 3830R, NDK is partner-only); here the same fish runs live on GPU
hardware (Shield, phone, laptop) from the *analytic* swim maths of the bake
(`render_fish.py`'s `swim()` lives in the vertex shader), so a live change
should always be checkable against a baked frame of the same species/pose.
That is the studio/quality loop. DEVLOG §18ad's witness list defines what
"alive" looks like; §18ae adds membrane motion to it.

**Run.** `python tools/webgl/serve.py 8091` serves the repo on :8091 (slot A;
always pass the port — see `coord/README.md` §4) — open
`http://<this-machine-ip>:8091/tools/webgl/` on the Shield. `shot_server.py`
is the tiny POST receiver on :8082 used to pull frames out of a headless
browser; call `window.grab()` from the console to snap the current frame to it.

**Verify from the console.** `window.__fleet` — living fish plus school
logic. `window.__scene` — the three.js scene (reef, boulders, shells,
marine snow). `window.__renderer` — the WebGLRenderer. `window.grab()`
posts the frame to shot_server for pixel comparison against the bake.

**The witness list** (what counts as done, DEVLOG §18ad/§18ae): continuous
swim from the analytic wave (tailbeat rate *and* amplitude track speed);
banked turns that lean *into* the arc on `v*omega`, up to ~31°, with the
correct sign on every turn; fins that flutter independently of the tail
(membrane motion is part of "alive"); fish that graze coral and get pushed
aside by the reef; schools of 1-6 that refill the tank below 10 fish;
shadows landing in sand bands at ~9.5% average luminance depth
(`shadow.intensity 0.85`). Annotated 2026-12-06: that depth has been re-measured and
has moved — today the same A/B gives 2.62% of the poster frame at 23.3% mean depth,
because the tank drifted under the number (`pilot/shadow_depth_audit.py`, hub V-69).

**Pitfalls.** Do not add plane edges to the frame — extra edges/geometry
create bright seam lines (the additive-blend shaft-line bug this warned about
was fixed: light is painted into surfaces now, human verdict "line gone").
If you touch reef geometry or shaders, re-run the shadow A/B
(`shots/shadows_check.png` vs `shadows_off.png`) and scan the sand for
bright lines before committing.

Measured 2026-12-06, so the law has a number attached: the one decorative sheet
that ends inside a frame (`bg_reef.png`, 120 wide at `water.js:204`, 50 px inside
the off-corner view) is worth **0.273 luma** of step across its edge — it *dips*
the picture rather than lifting it — while an ordinary column of the same band
steps 0.33 at the median and 4.1 at the 99th percentile. That is why every still
looked clean. `pilot/plane_edge_trace.py --cost-ab` re-measures it (add
`--cost-ab-frames TAG` to save the A/B frames the panel is built from, so the
picture and the numbers come from one session), and `pilot/bg_sheet_facts.py`
re-reads the layer and its art from the shipping bytes
(`pilot/fixtures/far_reef_sheet_cost_v1.txt`, `far_sheet_facts_v1.txt`,
`sheet_edge_cost_panel_v1.png`; hub V-68).

**A frozen frame is read only after two reads agree — as a control, not because the
composer is slow to catch up.** An earlier version of this note claimed the composer's
`GTAOPass` is one frame stale after any scene change. Measured 2026-12-06 with a probe
built to test exactly that (`pilot/frozen_frame_staleness.py`, record
`pilot/fixtures/frozen_frame_staleness_v1.txt`) it is **not**: in the shipped composer,
with `GTAOPass` off, and with `OutputPass` off, consecutive reads of a paused scene
agree exactly (0.0 luma over 0 px) at rest, right after toggling a pass, and right
after hiding or restoring the far reef sheet — the first frame back *is* the frame, and
the undo returns the original to 0.0. The figure that seemed to prove staleness (0.836
luma over 151,695 px, second read identical) had been measured with `RenderPass`
disabled, so no scene was drawn and the read was leftover buffer state. Its own bytes are kept, marked refuted, at
`pilot/fixtures/gtao_staleness_claim_origin_v1.txt`; re-measured in that same
configuration this session it did not move at all, so how that number arose is
**unnamed** — what is settled is only that it was never a read of a drawn frame.

So probes still render and read until two reads agree exactly, and report the residual:
that is what catches a read taken before the canvas was drawn (black, and black agrees
with black). `--cost-ab` does it, and a run whose reads never settle exits 1 with its
numbers unquoted. In the settled V-68 record every read reports "2 renders, residual 0",
i.e. the first pair already agreed — nothing discarded.

## The fleet

Six species. Five match the Roku build's live set; the sixth is a real
butterflyfish sculpt (the moorish idol was dropped - its procedural loft is a
flat photo card and reads as a cardboard cutout from every angle):

| species | sculpt | units |
|---|---|---|
| yellow tang | `yellow_tang.glb` | shared |
| convict tang | `yellow_tang.glb` + `convict_tang_skin.png` | shared |
| achilles tang | `yellow_tang.glb` + `achilles_tang_skin.png` | shared |
| humuhumu | `humuhumu.glb` | own |
| parrotfish | `parrotfish.glb` | own |
| copperband butterflyfish | `models/copperband_butterflyfish.glb` | own (raw sculpt, own textures) |

The three tangs share geometry and UVs, so only `map` differs. Each sculpt
has its own unit scale; `makeFish()` divides by the measured body length so a
humuhumu is not a speck next to a tang. The humuhumu export carries `s`
tail-first (nose at `-Z`), the parrotfish skin is labelled `nose: left`
while the photo is nose-right, and the copperband sculpt's nose is also at
`-Z`, so those entries carry `flip: true` / `flipU: true`; without them the
fish swim tail-first with the eye on the tail.

A sculpt that comes straight from Sketchfab has no `fin_s` and no known
orientation, so `prepare()` re-axes it (longest extent to Z, tallest to Y,
thinnest to X) and synthesises `aFish` from the body axis. That is the
"raw sculpt" path, and it is what the copperband uses.

The population is not a fixed list of six. Schools of 1-6 spawn just
off-screen, cross the tank and despawn, and the tank refills when it drops
below 10 fish. Cohesion is weak (a school travels as a loose group, not a
clump), separation is hard, and the tailbeat rate *and* amplitude follow the
fish's actual speed, so a hovering fish barely moves its tail and a fleeing
one beats hard. Paths weave, the nose leads into a turn, the body banks and
pitches smoothly, and a grazing fish pecks at the coral it picked.

## The reef

Three layers, all lit by the same rig:

1. **A boulder ridge** - Poly Haven CC0 scans (`rock_09`) at varied heights
   across the mid-ground. Solid rock, so it carries the structure.
2. **Real coral colonies** - ten CC-BY photogrammetry scans (RISD Nature
   Lab's staghorn, brain and rose brain corals; CaptainObvious's Pavona
   and coral; Valery.Li's fan corals; a soft-coral set; a coral piece;
   Ben M. Ritt's reef outcrop). Each is normalised to a height, stood on
   the sand and cloned a few times with varied yaw, so the reef is
   genuine coral rather than an impression of it.
3. **An authored coral kit** - staghorn, table, brain, sea fan, finger,
   mushroom and pillar corals, built procedurally in `main.js`, merged into
   one vertex-coloured mesh per bommie (so a colony is one draw call), with
   a continuous colour gradient from the shaded base to the pale growing
   tips and a per-pixel polyp mottle and bump in the shader. Each bommie is
   a rubble pile, a rounded colony body and two to five colonies. 26
   bommies sit on the sand and 110 small colonies are scattered between
   them in a single merged mesh.

Plus 30 CC0 scallop shells (Argopecten gibbus) laid flat across the sand at
varied scale, yaw and burial, and marine snow in the water.

**The photogrammetry reef capture was retired.** The VIVID REALITY scan is
46 separate chunks that, once joined and welded, break into ~6000
disconnected islands - a cloud of flying flakes, which is exactly what made
the reef read as an eldritch mess. `tools/webgl/clean_scan.py` can still
join, weld, island-filter and hole-fill it, but the reef is now built from
the coral scans and the boulders instead.

Fish graze the coral (they pick a head, drop onto it, hover and peck), and
the reef pushes them aside when they swim too close.

The GLBs and prepared skins live under `tools/fish-3d/build/` and are
git-ignored (~57 MB total). A fresh clone has to build them first:

```powershell
python tools/fish-3d/prep_fish_skin.py tools/fish-photo/src/yellow_tang tools/fish-3d/build/skins/yellow_tang_skin.png
$env:FISH_RIG="scene"; $env:FISH_MAT="1"; $env:FISH_GLTF="1"; $env:FISH_GLTF_ONLY="1"
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background `
  --python tools/fish-3d/render_fish.py -- yellow_tang tools/fish-3d/build/frames_gl
# repeat for humuhumu and parrotfish
```


## The fish shader

`render_fish.py` exports the rest pose plus a `COLOR_0` vertex attribute:
`r` = "this vertex is fin membrane", `g` = `s`, how far along the body it is
(0 nose, 1 tail). `main.js` turns that into `aFish` and, in `onBeforeCompile`,
replaces three.js's `begin_vertex`:

```glsl
float amp = 0.26 * pow(clamp((s - 0.16) / 0.84, 0.0, 1.0), 2.2) * uLen;
float lag = 0.13 * pow(clamp((s - 0.86) / 0.14, 0.0, 1.0), 1.4);
transformed.x += amp * sin(6.2831853 * (ph - 0.80 * s - lag));
```

That is the same `swim()` from the renderer, so the live fish and the baked
Roku frames are the same animal. The body is also pitched and yawed about its
pivot, exactly like the bake.

The fragment side tints fin polygons with ray striations, and projects the
caustic sheet by world XZ - the same trick the original Marine Aquarium uses
(its `vs.1.1` shaders generate `oT0` from `position.xz` to sample
`Lightplay.dds`; see `tools/re/shaders/`).

**Fin flutter (2026-11-08).** Fins are not stiff paddles: vertices flagged
`fin` now carry their own fast ripple across the membrane span - about 3x
the tailbeat frequency, ~1% of body length, quickening with live speed via
`uSpd` - layered on top of the swim wave. Live-branch only for now: the
bake pipeline films whatever of this reads well as frames (§18ae's witness
list says membrane motion is part of "alive"). Joshua's verdict: right.

**Banked turns (2026-11-08).** The bank already existed but was tuned for
a bicycle, not a fish: `-0.055 * omega`, capped at 18°, and it ignored
speed, so a drifting fish and a fleeing one leaned the same. Real carving
leans with `v * omega` - so the fish now rolls the whole body into the
arc, up to ~31°. Live check over 60 frames / 29 turn samples: every turn
leaned *into* the arc (correct sign, 11° typical cruise turn), and a
three-fish scatter had -0.25/+0.36/-0.40 rad simultaneously - leaning away
from each other as they split.

**Fish shadows (2026-11-08).** Measured before fixing, with the rig frozen
and the shadow map toggled between two identical frames: the shadows were
geometrically right (all of it landing in the sand bands, 2.3% of the
screen) but averaged only 4.5% luminance depth - invisible. The culprit was
`shadow.intensity = 0.5`, a leftover timidness. At 0.85 the average depth
doubles to 9.5% (max 26%) while the VSM radius 4 keeps the edges wet and
soft. `tools/webgl/shots/shadows_check.png` vs `shadows_off.png` are that
exact A/B, pixel-diffable.

**Re-measured 2026-12-06 (hub V-69).** The method above was run once, by hand, and
nothing could re-run it, so the 9.5% was quoted for a month as if it were current.
`pilot/shadow_depth_audit.py` now does the same A/B on demand and reports its own
controls (two identical reads 0.000 luma apart; casters restored to 0.000 luma).
Measured today, poster camera: shadows darken 2.62% of the frame — the 2.3% claim
holds — at **23.3% mean depth** (p50 24.1, p90 41.9, max 97.3), and 100% of the
darkening sits in the lower half, so "landing in the sand bands" also holds. The fish
themselves cast 7,320 of those pixels at 27.5% mean depth; the other 19,530 px are
reef and rock. The geometry claim is measured for the first time: with the sun 69.0°
up, all 18 predicted ground shadows land inside a measured patch, median 0.4 px from
the nearest shadow pixel, worst 0.6 px. Sweeping the knob against the same reference
frame reproduces history: 0.85 → 23.3%, 0.70 → 18.9%, 0.55 → 14.7%, **0.40 → 10.8%
over 2.42% of the frame** — i.e. the 2026 note was honest, and the depth we have been
quoting belongs to an older, softer light. Whether 23.3% is the look we want is the
open question (V-69); the probe is report-only and convicts nothing about art.

**Light shafts move into the water (2026-11-08).** Joshua spotted what the
probes kept missing: "a perfectly horizontal line from the background."
It was the shafts sheet - a translucent additive plane crossing the tank.
A plane can never not have an edge: its glow always ended on a geometric
boundary, and hiding it proved the line was the plane's intersection with
the world, at screen 67%. Three attempts to fade it away survived only
because the line was not the glow - it was the geometry. Final fix, the
same principle the caustics already follow (§"light is part of the
surface"): the sheet is gone and the backdrop shader now paints three
drifting gaussian shafts that taper to nothing at the seabed junction.
Bonus find on the same scan: the water/sand horizon carried a 7.5-stop
brightness seam (backdrop glow with no sand counterpart) - now tapered
too. Rule added to the quality loop: **the eye always finds the straight
line; no decorative plane may end inside the frame.**

## Dead weight retired

The big reef capture (`reef_scan_clean.glb`, 24 MB) stayed wired into boot
after 15b783c removed it from the scene: the loader downloaded the whole
file, found an emptied `spots` list, and placed nothing. Now deleted -
first paint no longer pays for a 24 MB fetch that renders zero pixels.
(The file itself stays in the gitignored `assets/reef/` folder in case
the capture someday earns a comeback.)

## Re-exporting a fish

```powershell
$env:FISH_RIG="scene"; $env:FISH_MAT="1"; $env:FISH_GLTF="1"; $env:FISH_GLTF_ONLY="1"
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background `
  --python tools/fish-3d/render_fish.py -- yellow_tang tools/fish-3d/build/frames_gl
```

The GLB lands in `tools/fish-3d/build/gltf/<species>.glb` (git-ignored - it
is ~33 MB because the skin is 1666x1114 and the sculpt is dense). `FISH_GLTF_ONLY`
skips the frame renders and only writes the GLB.

To add a species, add an entry to `FLEET` and its GLB path to `GLB` in
`main.js`. Species that share the `yellow_tang.glb` sculpt (convict tang,
achilles tang) only need a different `map` texture; the geometry is
identical.

Procedural species (`loft` in `fish_cfg.SPECIES`) export the same way: the
GLB writer runs after `loft_body.build`, so `moorish_idol` needed no new
code, only the export command. It arrives at ~1.8 MB because the loft mesh
is far coarser than the sculpts.

## Filming & baking sheets (BAKE-01 canonical chain)

Sheet art bytes are produced by ONE chain per art class; nothing else may
write `images/fish/`. Everything below is reachable from `pilot/film.py`
(a pointer-only wrapper - the drivers/bakes stay the law). Prerequisites for
every film step: `python tools/webgl/serve.py [port]` from your own tree, and
`shot_server.py` on :8082 to receive the negatives.

1. **3D swim route** (GLB species). `film.py swim [bakeid ...]` arms
   `pilot/swim_film_driver.js` on the `?bake=<id>&frames=1` page through the
   lifecycle-safe `pilot/film_page_runner.js` (transparent-RT capture via the
   law in `pilot/j_capture_rt.js`; the old canvas path is proven broken there).
   Negatives land RAW in `tools/webgl/shots/B-pilot-<id>-f*.png`. Then
   `film.py bake --shots <dir> --prefix B-pilot-<tag>-f --species <stem>`
   assembles the candidate sheet; the 1.65 saturation boost and crop are
   recorded per bake in `REPORT.json`, never edited by hand. Grade/verify with
   `fish-3d/prep_fish_skin.py` sidecars + `film.py verify <stem>=<sheet>`
   BEFORE anything touches shipped art.
2. **Turn2 route** (5-cell full turns). `film.py turn2 [bakeid ...]` films
   `B2-turn-<id>-f0..4` (yaw 0..90, amp at the 25% turn convention);
   `film.py turn2-bake [stems...]` builds the cells and merges
   `pilot/turn2_report.json` (partial runs must not clobber the fleet report).
   Gate: `pilot/turn2_check.py`.
3. **Legacy v1 turn route**: `film.py turn1` over `B2-turn`-era 3-frame
   negatives - note the v0.25.22 law: `turn_bake` keys on the FILMED id;
   re-filming under a new id and baking under the old one silently ships the
   OLD negatives.
4. **Photo route** (direct-2D species): `tools/fish-photo/swim.py` warps
   reviewed cutouts into swim loops and emits the 5-cell turn contract
   (`build_turn2` lives there).
5. **Provenance after EVERY film round**: `film.py registry` rebuilds
   `pilot/film_registry.json` - the v1-parity law forbids one id's bake from
   consuming another id's negatives. After any asset/art change also rebuild
   `manifest_build.py` -> `tools/fish-3d/fish_manifest.json` (the canonical
   species<->asset join, FISH-ART-01); `manifest_check.py` (a check_all stage)
   reds on rename/swap/stale-join. Promotion is its own command:
   `pilot/promote.py <stem> <candidate-dir>` grades the CANDIDATE bytes (cell
   law, box corners, mirror, pigment/landmarks re-grade, registry provenance);
   then copy to `images/fish/`, run `tools/package.py`, and run
   `pilot/promote.py <stem> --staged` (the ship stage compares zip vs tree, so
   it runs post-package), writing evidence to `pilot/promote_evidence/`
   (expected fleet reds: facing awaiting its calibration event, clown pigment
   waivered in the DECISION-LOG - see the 2026-11-19 entries).

Retired paths, kept as reference only: `bake_sheets.py` (canvas grab, marked
DEPRECATED), and the balloon-era generators now in `tools/fish-3d/reference/`.
`pilot/capture_fish.js` stays live ONLY for stage-7 legend/J-shot captures
(canvas path - never for art bytes).

## Credits

The models and skins are the repo's existing CC-BY/own-work assets, listed in
`tools/fish-3d/CREDITS.md`. The reef's corals are a mix of our own
procedural kit (`main.js`) and ten CC-BY photogrammetry scans (attribution
in `CREDITS.md`); the boulders are Poly Haven CC0 scans (`rock_09` 2K,
Git-ignored like the fish GLBs); the shells are a CC0 scallop scan from the
Digital Atlas of Ancient Life.

Nothing from SereneScreen's build is used here.

## Asset storage hygiene (BAKE-03, 2026-11-19)

Generated bytes never enter git by routine bakes: review legends, contact
sheets, candidate sheets, sim/WebGL shots, grade-experiment composites and
downloaded scan assets are local caches, declared with cleanup rules in
[`../../tools/artifacts.json`](../artifacts.json) and enforced by the
BAKE-03 block in `.gitignore`. Production art (`images/**`, adopted src
photos + polygon files) and deliberately promoted small references
(fleet-legend law — always from production bytes) are the only tracked
exceptions; promoting one takes `git add -f`. Git history is never
rewritten for hygiene.
