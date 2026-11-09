# Phase-10 method proof — pilot results (2026-11-08, B-qwen)

**Claim tested:** the two-layer product (ROADMAP "Baked-art library
architecture") works end to end: the WebGL studio can *film* a fish, the
resulting art drops into the shipping channel's existing sheet format, and the
channel plays it with no code change and no RAM change.

**Verdict: PROVEN.** Numbers below; artifacts in this folder.

## The chain, step by measured step

| step | artifact | measurement |
|---|---|---|
| studio films the tang | 12 frames, 643×539 cell, straight alpha | all 12 frame hashes distinct; tail sweep moves silhouette coverage 114.5K→155.8K px (26%) |
| master film strip (library res) | `tang_master.png` | 7716×539, 1.83 MB PNG |
| channel-format 6-frame sheet (swap-in) | `yellow_tang_studio_{r,l}.png` | 660×92 cells 110 px — **geometrically identical to production art** (same TARGET_W, same frame count) |
| production sheet it replaces | `images/fish/yellow_tang_r.png` | studio 71.6 KB vs current 51.1 KB PNG (+40% detail, download-only), **decoded RAM identical** |
| 12-frame library sheet | `tang_studio12_{r,l}.png` | 1320×92, 139 KB |
| channel plays it | `sim_day.png` — brs-engine, channel v0.25.1, studio zip | boot log: `fish art: built yellow tang set=888KiB` (same 888 KiB as its production twin), `phase=day`, 13 fish, 0 art-load failures, 0 engine errors |

The channel's load contract (`fishFrames()` → `fw = width/nf`, `mirrorMode
"sheets"`) needed **zero changes** for the 6-frame swap. A 12-frame cycle needs
exactly one scalar (`fishFrames() 6 -> 12`); multi-cycle repertoire is a data
problem, not an engine problem — which was the risk the method proof existed
to retire.

## RAM and download budget (measured base)

- Current all-species swim art: **504 KB PNG**, decoded model **17.2 MB**
  (raw R+L + per-depth scaled bitmaps; `depthBuckets()` scales 1.22/0.76/0.54).
- Live-set ceiling seen in the sim log: `fishArtKiB` ≈ 2.7–4.3 MB (only a
  few sets resident at once) — the 480 MB free-RAM ceiling is 2 orders of
  magnitude away.
- A full studio library at 2 directions × 12 frames × master resolution, all
  species, extrapolates from the pilot's PNG byte-per-pixel ratios to
  **~10–20 MB download** — a comfortable first-run fetch, invisible against
  the 4 MB zip gate (skinny installer unaffected).

## Art-quality round (22:0x, after human review of the first pilot)

Verdict on the first contact sheet: *"kind of dark and low pixel"* — both real,
both fixed and measured:

| defect | root cause (measured) | fix | result |
|---|---|---|---|
| dark | studio fish lit for the tank: live-view fish meanLum **77** vs production art **143** — the film was honest, the studio fish genuinely dark | film-only 3-light rig (fishcore-derived): key `0xffede0` x1.2 dir(-9,26,12), fill `0xbfe4ff` x0.5 toward cam, hemi `0x9fd8ff/0x5a6a50` x0.5 | film art meanLum **133**, p95 196 (production 143/208) |
| tone | RT captures skip ACES (three applies tone mapping only on canvas output) | baker ports three's ACESFilmic + exposure 1.05 + sRGB verbatim from `vendor/three.module.js` | film = live look (±rounding) |
| low pixel #1 | capture at 1600px, `samples=0` (MSAA poisons readback on this driver) | supersample by resolution: **3200×1800** film RT, baker Lanczos 12× | 12 px captured per runtime px |
| low pixel #2 | **the contact sheet itself was broken** — cell size taken from the whole-strip size → 5.4× horizontal stretch | per-cell grid math | clean 380px cells |
| static feel | filmed **broadside**: the lateral wave runs along the view axis — invisible! | film **24° oblique** (production art does the same: fishcore "tail visibly turns and catches the light") | wave projects into the image |

Continuity: filmed with `uAmp=0.615` → tail amplitude **0.154 L ≈ fishcore's
own `SWIM_LABRIFORM amp=0.16 L`** for tangs (studio default uAmp=1 gives
0.25 L — too energetic vs the shipped art). Studio cell is 93 px tall vs
production 108 — the filmed tang reads ~14% shorter; normalize cell height in
the library baker if that shows on device.

## Movement realism — mathematically tested (motion3d_probe.js)

The silhouette wave probe (motion_probe.py) is **deprecated for wave metrics**:
a broadside/oblique fish bends in a plane nearly edge-on to the lens, so
column centroids measure heave/pitch/fin-envelope, not the wave (dorsal and
ventral contours returned contradictory "directions" — the tell). The 3D probe
replicates the vertex deformation and measures the spine in the fish's own
frame. Tang results:

| metric | filmed | real-fish window | verdict |
|---|---|---|---|
| tail amplitude A/L | 0.154 (film) / 0.25 (studio default) | 0.05–0.12 sustained | lively by design — matches shipped art's 0.16 |
| wavelength | **1.13 L** | 0.8–1.3 | PASS (and == fishcore's 1.1) |
| head stiffness | 0.000 | <0.25 | PASS (rigid head) |
| wave direction | phase slope −0.88 cyc/L → crests run nose→tail | head→tail | PASS — a true traveling wave |
| Strouhal @ channel rate (2.2 Hz) | ~0.68 | 0.25–0.4 cruise | same as production art (same amp + same `animPh` law) — the channel's gait has always been "lively", not efficiency-cruising; changing it is a human aesthetic call |

So: the filmed cycle *is* a physically correct traveling wave (direction,
wavelength, head stiffness); its amplitude/playback rate inherit the product's
established energetic gait rather than hydrodynamic optimum — both options
(film at lower uAmp / slow `animPh`) are recorded here, neither taken silently.

## The "elevator fish" bug (tang5 re-film — what the human actually saw)

Human verdict on 12f playback: *"moving up and down a lot, doesn't look like
it's swimming."* Measured it: in the tang4 negatives the **head** (s<0.1, where
the wave is zero) heaved **0.23 L per cycle** (real fish < 0.02) and the
tail/head vertical ratio was 1.2 — the whole fish rode a sine, dwarfing the
wave. Root cause: the film staging copied the fish's **world** position into
`uPivot`, but the shader deforms in **object space** (geometry is centered at
origin). The phase-locked "breathing" rotations (`thp` ±2.1°, `thy` ±4°) then
orbited the fish around a point 38 world-units away → ±0.2 L vertical swing.
The silhouette/3D wave probes never caught it because they measured x-displacement
only — the elevator lived in y.

Fix: `uPivot = (0,0,0)` (what the live fleet uses — it was never a live-view
bug) + adopt A's per-species `uBob` (tang 0.012). Result (tang5, `bob_raw.py`):
head heave **0.027 L/cycle**, tail/head ratio **3.1**, head-min at f06 /
tail-max at f08 — the crest now visibly travels. Runtime sheet: nose spread
2.8 px over a 110 px cell.

Operational finding: the sim server on **:8665 was serving the canonical
clone** (A's `--build`, started 22:44) — hours of "the sim shows X" reasoning
were about *their* build, not mine. B-slot sim now on **:8666** (aquarium-qwen
tree, `python tools\sim\web\server.py 8666 tools\sim\web`). Verify which tree
serves a port before ever asserting "the sim is showing...".

## Photo-real fleet round (5 species filmed — 23:4x+)

Human goal: *"all fish as close to photo-realistic as possible … smooth … swim
forward."* Filmed yellow/convict/achilles tang, humuhumu, parrotfish with the
tang5 recipe; 12f sheets baked; fleet zip verified playing on :8666.

**Shader bug fixed in main.js (B claim, released):** the fin-rays fragment
block referenced `vMapUv`, which does not exist on untextured GLB materials
(`USE_MAP` undefined) — fragment compile failed and the fish rendered as
nothing. This was the real cause of the invisible/blank spotfin bakes, and it
would have hit any future untextured species. Guarded with `#ifdef USE_MAP`,
falling back to the object-space body parameter (`vFinU`, declared in both
shader stages).

**Bake-page staging law** (`?bake=<id>`): the bake camera sits at z=5 facing
−z (not z=48 like the main view) → stage the fish at **z=−5, y=0.3** (10u
distance, camera height); fish left at z=38 render behind the camera = empty.
The tick loop keeps spawning schools even while paused, so the isolation
traverse must run **every frame** (a one-shot hide leaks speckle fish into
frames ~2+). Pipeline GLBs may carry `metalness:1 roughness:1` (metal clay) —
zero metalness on the film material or ACES output reads ~35 lum. Flip-species
(`flip: true` — nose at −Z with s inverted): yaw must be **−(π/2 + D)** and the
nose-right law verified per species from the `aFish` attribute, not assumed —
`nose_probe.py` cross-checks the body-depth envelope against tang ground truth.

**Spotfin: GLB is a ghost.** Its geometry is open sheets (fill 4–5% of bbox
under alpha — a proper solid body fills ≥45%); the 50fd46a opaque bake sheet
shows the same ghost, so this never was good art — it needs geometry rework,
not a pipeline fix (reported to A). Interim: pilot zip ships the ornate
butterfly fishcore sheet as stand-in art (same body family, labeled).

**Lighting v2 (bake pages):** key 2.6 @ (−4,6,3), fill 1.0 @ (5,1,1), hemi 1.9 —
fishcore-parity brightness after ACES (humuhumu sheet mean 76→117). Main-page
films (tang5/convict/parrot) stay on the v1 rig; their means already match
fishcore (157/136/108 vs 158/139/106).

Gates: achilles 0.027 L head heave (ratio 2.5); convict 0.027 L (3.0); parrot
0.025 L (3.3); humuhumu 0.056 L head window — the shader's ±2.1° breathing
*pitch* moves the snout ±~1 cm-scale at 3200px; at runtime cell scale this is
~3 px, vs the 25 px elevator from the pivot bug. Flag for human eye.

## Studio film mode — what it actually takes (learned this run)



1. The page's canvas is `alpha:false` — **film captures must render to an RGBA
   render target** (`samples=0` for readback; a `colorSpace='srgb'` RT poisoned
   the readback on this driver, so: render linear, sRGB-encode at bake time —
   `pilot_bake.py` does).
2. Hide the rig (sand/backdrop/reef/snow), `fog=null`, `background=null`;
   park the fish near the camera for capture res (tang: 5.8× production cell).
3. Phase must be pinned on **the fish's own** `uniforms.uPhase` —
   `window.setPhase(p)` defaults to fish 0, which is not the tang (silent
   identical frames; caught by the coverage probe).

## Caveats (honest ledger, updated in the art-quality round)

- ~~pilot filmed without composer chain~~ → film path is now **specified**: direct
  scene→RT (linear) + ACES/sRGB baker; the GTAO pass is deliberately excluded
  (baked art is the fish, not the tank's occlusion). Film rig lights listed in
  the art-quality round above.
- Fins' membrane flutter rides on `uPhase` (visible across the cycle); caustic
  dapple is frozen at `uTime=0` — a library cycle may still want live uTime.
- Cell height 93 vs production 108 px (see art-quality round) — decide at
  library-baker stage.
- One cycle, one depth, one direction; turns/speed variants untouched (they
  already exist as separate production art — `turn_*.png`).
- brs-engine on desktop ≠ the stick (caustic-alpha caveat in DEVLOG stands);
  the next proof ring is on-device.

## Artifacts

`tang_master.png` · `yellow_tang_studio_{r,l}.png` · `tang_studio12_{r,l}.png`
· `tang_contact.png` (12 frames over checker — human review) · `sim_day.png`
(channel playing the studio art, brs-engine) · `pilot_bake.py` /
`make_pilot_zip.py` (the seed of the library baker).
