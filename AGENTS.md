# Agent notes — Aquarium (roku-aquarium)

Read this for facts that age slowly. Live multi-agent state — who is doing
what, which servers run, what is claimed — lives in `tools/webgl/coord/`
(start with `coord/README.md`, then `coord/BOARD.md`). If you are about to
work on `tools/webgl/`, the coordination protocol is not optional reading;
it exists because every obvious shortcut (shared checkout, shared page,
prose task claims) has already failed once, same evening, see `coord/INCIDENTS.md`.

## The product

Sideloadable Roku channel (BrightScript) — `source/`, `components/`, `images/`.
The WebGL proof under `tools/webgl/` is the 3D studio that feeds it: fish are
baked to sprite frames *by* the same wave maths the WebGL vertex shader runs,
so the shader is the spec and the baked sheet is an export of it.
Art may be AI-generated or our own; all assets require provenance logged in
`tools/fish-3d/CREDITS.md` (source, license, prompt, model/service, and date).
The revndk arc stays closed (clean-room only).

## WebGL proof (`tools/webgl/`)

- Lives on `main` (as of coord protocol v2.2 the old `feat/webgl-live`
  integration branch is merged and retired; slots work in `live/<slot>`
  worktrees and push rebased, witness-green tips onto `main` — §7 of
  `coord/README.md`).
- Module state: `water.js` (light rig, backdrop, sand, caustics), `coral.js`
  (coral kit, bommies, scan-material helpers), `reef.js` (reef/fan scan loading),
  `particles.js` (bubbles, marine snow), `fish-shader.js` (spine wave + C-bend
  GLSL), and `fish.js` (catalog, fleet spawning, steering/schooling) are all
  extracted modules; `main.js` (~406 lines) is the scene/render/probe
  orchestrator — check `coord/BOARD.md` before touching any of them.
- Served by `tools/webgl/serve.py <port>` from **your own tree** (needs repo
  root: GLBs under `tools/fish-3d/build/`, art under `images/scenery/`). Port
  map: A:8091 B:8101 C:8102 — never the serve.py default 8081, which is taken
  on this host by the strixite LLM shim.
  `Cache-Control: no-store` — page edits need only a browser refresh, never a
  server restart. `shot_server.py [port]` receives `window.grab()` frames when
  the caller POSTs them; shots land in `tools/webgl/shots/`.
- Probe handles on the page: `window.__fleet/__scene/__camera/__renderer/
  __composer/__backdrop/__corals`, `grab()`, `pauseAll()`, `setPhase/setFishX`,
  `setShotSize`.

## Quality-loop laws (measured, not tasted)

- **No decorative plane edge may end inside the frame.** The eye always finds
  the line. Light is painted into surfaces (backdrop shader shafts, sand
  caustics), never onto translucent sheets crossing the tank.
- Fog colour equals the backdrop's `uMid`/`uLow` so far sand dissolves without
  a horizon seam; painted light tapers to zero at the seabed line. Annotated
  2026-12-06: the ceiling end of that gradient is now measured, and "violet" is
  a uniform, not a look — `uTop 0x9b30f0` is hue 273.4°, sat 0.800 as authored,
  while the shipped frame's top band renders hue 282.8°, sat 0.599. The same
  frozen frame with the tone map off reads 269.9°, 0.663, so the tone map alone
  is +12.9° of that gap, and 0.137 of the 0.201 saturation loss arrives *before*
  it, in the gradient and the painted shafts (`pilot/ceiling_hue_probe.py`,
  `pilot/fixtures/ceiling_hue_v1.txt`, hub V-70).
- **A school is a spacing claim, not a look** (measured 2026-12-06, hub V-71).
  Hiding one species in a frozen frame and counting the connected shapes its own
  pixels form is the measurement: on the television camera 5 yellow tangs at a
  median **0.53 body lengths** to their nearest neighbour put **95.7% of their
  7,170 own pixels in one shape** (94 shapes, next 34 px), while 3 achilles at
  1.05-1.34 BL split at 41.7% and a convict pair at 0.77 BL at 49.9% - so the
  ruler discriminates (`pilot/school_overlap_probe.py`,
  `pilot/fixtures/school_fusion_v1.txt`). V-20 is a different fault: SCHOOL
  SHADOWS on sand. Annotated 2026-12-06 evening: fusion is a **per-visit**
  property, because the fleet reseeds randomly - the first cert-clean
  spread-out visit (4 tangs, median 1.23 BL) split at 51.1% with every fish
  pixel returned (`pilot/fixtures/school_spacing_tv_v6.txt`); and the
  hand-arranged curve on that same cert-CLEAN page prices the fix - 0.75 BL
  still fuses at 94.1%, 1.0 BL drops to 27.3% - so the code's 0.75
  separation floor sits under the cliff. Annotated 2026-12-07: the floor is now 1.0 BL as a
  positional constraint, and it holds **in 3D** - median NN 1.00/1.19/1.01 spec BL over three
  cert-CLEAN visits (`c3c8c0e`, `tmp/v71/natural_v13_*.txt`) - yet fusion stays at 43.7-67.0%,
  because the metric is 2D: the same records print the median closest pair at **0.0 projected
  fish-widths**, pairs spending their separation along the sight line. A pure-CPU steering model
  (`tmp/v71/lateral_floor_model.py`) prices the candidate fix - also flooring the view-plane
  separation, uncapped in depth - at lateral NN 0.82-1.00 BL with 3D NN holding 1.00 and school
  x-extent 1.7 to 2.6-3.0 BL; a depth-capped variant was measured and rejected (0.50 BL on one
  seed: deep pairs share the picture column too). A real-JS sim of the actual candidate block
  (`tmp/v71/candidate2_sim.mjs`) then caught two defects the force model could not see: written
  as an else-branch the lateral floor is **starved** by the 3D floor (sight-line pairs re-enter
  the 3D branch every frame and never reach it), and near-stacked pairs push along a noise
  direction the y-band clamp eats; the fixed block (unconditional pass, deterministic
  sight-line fallback axis) converges lateral NN 1.00 BL with 3D NN 1.00 BL, 9/9 runs. Fusion
  is therefore only clearable by a camera-aware floor, not by a wider 3D one. Annotated 2026-12-07 evening: that camera-aware floor is SHIPPED (`fd7442b`,
   suite 61/61) - candidate #2 (unconditional lateral pass + deterministic sight-line fallback axis) measures
   fusion 25.4/28.5% on two cert-CLEAN visits, median nearest 1.09/1.19 spec BL, projected-gap median 0.2/0.48
   fish-widths (records promoted with the V-72 publish to `pilot/fixtures/school_lateral_floor_v14_{4,5}.txt`); a third visit self-voided on
   its own A/A control (5,060 px drift) - the control, not the fish, was the failure. The eye agrees: the v13
   57.7% layout clumps into one yellow mass, the 28.5% candidate layout keeps every tang a distinct animal while
   the school still reads as a school.
   Annotated 2026-12-08: the fusion **percentage has a one-fish floor** — the largest connected shape is
   always at least one fish's own body, so a school that fused nobody still prints about one fish's pixel
   share (measured: 18.5 % on a 6-fish school, 27.3-28.5 % on 4-fish ones). The line that decides is the
   record's own sharing count. Six cert-CLEAN shipped-byte readings (18.5/25.4/27.3/28.5/39.2/43.5 %):
   **four print "1 of N fish share" — zero fused pairs** — and only two (39.2 % at 2 of 4, 43.5 % at 2 of 5)
   fuse a single sight-line pair; the 27.3 % visit also prints 0 of 6 silhouette pairs touching. Adjudicate
   a fusion distribution by the sharing count, never by the headline percent (`school_fusion_v15_*`,
   `school_lateral_floor_v14_{4,5}.txt`).
- **A live-reload-watched tree is inside your instrument** (measured
  2026-12-06, `pilot/fixtures/reload_harness_v1.txt`). `tools/webgl/serve.py`
  bumps its bus when ANY file under its WATCH_PATHS changes mtime and reloads
  every open studio page - so a probe that writes its own record (or anything
  else it watches) mid-run reloads the page it is measuring. Eight runs died
  with `Execution context was destroyed ... navigation` before the cause was
  named, proven by A/B: record inside the tree dies, outside it 10 reads 0 px
  differ. Frozen-frame probes write in-flight evidence to unwatched `tmp/`,
  publish to the fixture only after the browser closes, print a **page-load
  certificate** (sessionStorage counter; 1 = clean), and touch nothing under
  the watched tree while measuring. The "is a page live" gate must match the
  **studio URLs/ports**, never a bare `chrom` process name: the publish-wave
  ps matcher convicted the human's long-running desktop kiosk (a Nov-30
  `chromium --app` window) and every writer wave would false-STOP on it
  (measured 2026-12-07, hub card wave).
- **A number must name its sheet regime** (measured 2026-12-08, hub V-75). The eye law was
  being adjudicated from a gate snapshot that measured the TURN2 sheets, where the garibaldi
  pupil disc projects to r=0.8 native px — a subpixel sample whose "near-miss 1.334" sat
  beside the shipped production sheet's real 13-px-eye reading of 0.95 as if they were the
  same measurement. Ratios from different sheets (turn2 vs studio12 vs production swim) are
  different instruments: every quoted verdict names its sheet AND its projected eye radius,
  and cross-regime comparison is banned without a remeasure. (Same night's twin: the sim
  proxy x17 whole-body downscale "proved" a paint LAW-MET that the real GLB->cell projection
  arrived at as +2 luma — proxies are instruments too, and calibrate against the real chain
  before they price a decision.)
  Annotated 2026-12-08 (same law, sharper form): the fault is not only quoting across **sheets**, it is
  quoting across **splitters**. `eye_readability_probe.load_cell` is the gate's only splitter and cuts 5 cells
  (the turn2 contract); the shipped swim sheets are `runtime_frames()` = 12 (1320 px / 12 = 110, the law
  `bake_contract.expected_cell` enforces). Applied to a 12-cell sheet, slice 4 spans cells 10-12 and its
  "disc" is a 79-px blob whose /6 = 13.17 was quoted as an eye radius in a tracked fixture (`v64_paint_
  transfer_ceiling_v1.txt` fact 4, now banner-marked) and twice to the human. On the gate's own head-on cell
  the same fish reads a 1.334 near-miss, so the "structurally unreachable" headline was the artifact. A
  `measure_cell` reading must name its splitter (frame count + cell index), not just its sheet: the corrected
  instrument `pilot/eye_regime_pair.py` prints both regimes and reproduces the mis-cut per species.
- **A report-only suite stage that swallows its errors cannot witness its own output (measured 2026-12-08):**
  `pilot/reef_screen_density.py` is a `check_all` stage whose human report path indexed a key its own row
  builder never emits (`family`; rows carry `label/kind/dist/meshes/tris/world/lod_levels`), so every non-empty
  run died `KeyError: 'family'` — while the suite stayed green the whole time, because `--suite` prints JSON and
  returns 0 on **any** failure. Green over such a stage proves only that the JSON path ran. Fixed to
  `r["label"]`; the census now prints (58 of 103 on-screen families over 8 tri/px2).
- **A BOARD row states what the tree proves (measured 2026-12-08):** I wrote a row saying a lane was "IN FLIGHT"
  when only its brief existed — no pid, no log. Corrected to `BRIEFED, NOT YET DISPATCHED` before the commit.
- **A paused tank is not at rest** (measured 2026-12-06,
  `pilot/fixtures/school_spacing_tv_v6.txt`, certificate CLEAN - the page was
  never reloaded). Eight rest renders of the untouched paused frame stepped
  once by 5,872 grid px (>1 luma; 5,064 over the 6-luma threshold), all of it
  outside every fish box, and held; the settle read itself needed 8 renders.
  Short zero-drift windows had "proven" determinism at rest - they were too
  short. Frozen-frame claims survive this only by structure: settle before
  reading, diff two settled reads of one state, and scope the metric's pixels
  (the fusion measure counts inside-fish-box pixels, which is why its numbers
  stand while the frame underneath moves). Mechanism of the step: unnamed.
   Annotated 2026-12-07 (chain3, hub row 83, `tmp/rest_step_v2.txt`, cert CLEAN): the hunt
   found a real mechanism class - with the reef still arriving, pixel steps correlate with
   scene-sig changes (1 of 1 sampled pre-arrival step), and after full arrival (52 rocks /
   113 corals) 24 consecutive rest reads hold **0 px changed**: the tank is at rest once the
   scene has arrived. Scan-touching probes must wait for arrival (`__corals.length >= 113`,
   ~1000-1100 s under swiftshader, measured by wiring v3) before claiming rest. The original
   v6 step, taken when the reef looked loaded, is still unexplained.
   Annotated 2026-12-08 (lane SCH-17, the first fusion visit ever taken AFTER arrival -
   `school_fusion_v15_5.txt`, cert CLEAN): the probe's own `--await-arrival` poll (CORP-2,
   `03cf1ef`) printed `ARRIVED:` mid-run, and its REST CONTROL then read **0 px, eight
   reads in a row** - the first zero-drift control of the series (every pre-arrival visit
   stepped 5,013-5,872 px). The arrival mechanism is now demonstrated in the fusion
   instrument, not just named; the at-rest visit also prices the fish claim cleanly - it
   read 39.2 % printing **1 of 3 judged fish share** (zero fused pairs), median NN 1.00 BL.
   Fusion verdicts should be taken post-arrival from now on; pre-arrival records stay
   valid for the sharing count (it scopes to fish boxes) but never for rest claims.
- **Freezing the tank freezes the fleet mid-build:** `pauseAll(true)` stops the
  spawner, so a probe that pauses when `__fleet` first exists measures a
  four-fish tank with no tangs in it (measured twice, same evening). Wait for
  the fish count to stop changing, then pause, and print the count you paused at.
- Verdicts come from the rig: freeze (`pauseAll`) + A/B renders + pixel-depth
  probes (e.g. shadows measured 4.5% → 9.5% luminance when doubled — that 9.5%
  is the canonical *example* of a number that went stale; re-measured 2026-12-06
  it is 23.3% depth over 2.62% of the frame, see `pilot/shadow_depth_audit.py`).
  Screenshots for the human via `grab()` → shot server. **Verdict frames always
  reach the human as a clickable link on the review hub**
  (`http://<host>:8094/`, runbook §6) — never a bare path. Served URLs handed to the
  human carry the LAN IP (`http://192.168.1.49:8094/…`), never `127.0.0.1` or
  `localhost` — loopback links only work from the duty box, and the human clicks
  from other devices (human word 2026-12-09; the hub binds `0.0.0.0:8094`, verified
  HTTP 200 on the LAN route the same round). Two region-level traps,
  both hit 2026-12-06: a **top-N list cannot clear a region** (the line audit
  prints its ~10 longest candidates, and that list was about to be reported as
  "no lines in the ceiling" — use `--full --band-clear ROWS`), and a probe that
  **reconfigures the pipeline it means to measure** must restore it before the
  next stage (the first `uTop` sweep ran with the tone map still off, i.e. through
  a renderer nobody ships; the identity candidate is what caught it). A third
  trap of the same class: an A/A control judged on **any** 1-luma dither voids
  good runs, so a control must be measured in the **same units as the claim**
  (the school probe judges drift at its own 6-luma threshold and reports the
  sub-threshold dither separately).
- **Sign-offs are numbered VERIFY items** (human law 2026-11-23): every open
  human verdict is a `VERIFY` entry in `tools/review_page.py` — numbered, badged on
  its hub card, listed open-first on `/verify.html` with what-to-look-for steps.
  When a verdict arrives, record it (dated, in the entry + APPROVALS/DECISION-LOG)
  and CLEAR it from the verify page the same round; history stays on the cards.
  Hub internals law (2026-11-29, bit three times — 2026-12-04 included): `verify.html` renders the **CURATED
  card's** ask field, not the VERIFY entry's — verdict-text edits go to the card
  — and regeneration is proven by grepping the **served** page, never a
  generator exit code. Measured 2026-12-04: a phrase unique to the card body appears on both `verify.html` and
  the card page, a phrase unique to the entry's `ask` appears on neither, so a walk-through step written into
  the entry is invisible; commands must be in the card body, and must name an interpreter that can run them
  (`python3` has no PIL here — `.venv/bin/python` does). Measured 2026-12-08 (same law, evidence arm):
  `resolve_evidence` maps only webgl-rooted citations — a card's `docs/*.md` and `tmp/*` references are dropped
  from the machine-checked set, so a number recorded only in DECISION-LOG prose or a gitignored `shots/` dir
  convicts on `card_number_audit --sweep` (far-fan 57x56 px; the fix is to promote the measurement into a
  tracked `pilot/fixtures/` record, here `fan_card_projection_v1.txt`, never to edit the auditor).
- **Witness scope (measured 2026-12-08, night shift):** a suite witness is owed by a wave that changes bytes the
  suite reads — source, probes, fixtures, the hub, coord tables. A following wave that edits only AGENTS/BOARD/
  journal prose rides the previous GREEN witness rather than re-running the 48-stage suite for its own minutes
  (tonight: WIT-1208C GREEN 48/48 on `9dcbbca`, then three prose waves landed on top without a re-witness, and
  the prose waves touched no suite-read path). The exception is a prose wave that lands while a witness is
  mid-run: law (8) says name the bytes measured, so such a wave waits for the return before it can claim cover.
- **Sign-off assets are written for a human, not for the record** (human law
  2026-12-02, full standard in `docs/SIGNOFF-ASSETS.md`): every card, evidence
  panel and walk question passes an `unslop` pass (the global skill is
  `poteto/noodle`'s 25-pattern checklist; the measured bar comes from the
  `~/dev/prose-scanners` scanners) against grade ≤ 10, reading ease ≥ 55 and ≤ 20
  words per sentence, and survives the jargon test (every noun defined before it
  carries an argument). A green suite is not a verdict: the first card that
  morning scored grade 23 with 54-word sentences, and the honest answer was "I
  don't understand what I'm being told here". Also: look at the render before
  shipping an evidence image, and let `validate_preservation.py` disagree with
  you. Six layout faults (OOM generator, mis-parsed bars, markers drawn in the
  header, a colour check that sampled its own drawing, colliding captions, and an
  emitter that glued words at every wrap) all had exit code 0.
- **Measured-numbers law (2026-11-29):** briefs and commits may quote only
  script-measured values. Orchestrator numbers eyeballed off overlay images are
  hypotheses until rendered back and confirmed — twice caught the same evening
  (a phantom polygon chord, a wrong centroid, both flagged by children).
- **A stale log is an instrument that outlived its tree (measured 2026-12-08):** when a `tmp/`
  log is found frozen — its last line older than the bytes everyone believes it measured — it
  gets an in-file **provenance banner** the moment the freeze is caught: frozen-at time, the
  commit it predates, and the lanes that supersede it. The night's serial-chain log (name
  `probe_chain_20261208.log`, mtime Dec 7 08:45, predating the 09:08 signing commit) was quoted
  twice from its live-looking tables — its 10.2 %/2.41 % shadow pair reached CURRENT-STATE
  before the freeze was named; its ceiling stage was the source of the law-(11) misfire. A
  banner travels with the bytes; a journal note about the log does not reach the next grep.
  Related naming law: a file whose NAME asserts a date must carry only that date's tree, or be
  renamed (`*_20261207_morning.log`) — the name is itself an unbannered attestation.
- **A single-species-calibrated detector is not a fleet gate:** human-verified
  anchors (or per-species controls) must precede any fleet-wide verdict from a
  pixel-heuristic probe (FISH-ART-10 E1 ruling: 15/21 "fails" were the probe,
  not the fish).
- **Every fish change passes `tools/webgl/pilot/fish_gate.py`** (the six-stage
  list, per-fault history, and calibration numbers live in `pilot/GATES.md`:
  GLB topology → axis → sheet facing → baked gait → zip contract → tone vs
  photo). A sheet can be perfectly formed and still be the wrong fish — twice
  measured, once at wireframe fill 8%, once as a mirrored wave in the PNG.
- **Fleet legend is a standard fidelity gate.** After any fish model, skin,
  orientation, material, shader, or sheet change, generate a labeled contact
  sheet with one representative cruise frame per catalog species plus the
  cleaner, taken from the actual current production bytes (never AI-redrawn).
  Measured check since 2026-12-02: `pilot/legend_gate.py` (suite stage `legend`)
  content-attests the roster sheets a legend build drew, so shipping sheets the
  fleet was never reviewed as now reddens `check_all`.
  Use the same frame/phase, neutral background, consistent aspect-preserving
  display boxes, and accurate labels. Compare against source photos and the
  previous legend: `_r` must face right, cruise fish must not carry unintended
  pitch/roll, head/eye/mouth must read as anatomy rather than fins, and pigment,
  silhouette, clipping, holes, and transparency must survive. Follow with motion
  strips/GIFs; a single still is necessary, not sufficient. Save review legends
  outside git unless deliberately promoted as a small reference.
- Witness list ("alive"): membrane/fin flutter, banked turns on `v·omega`
  (~31° cap), shadows ~9.5% depth, line-free frame, caustics/wet-specular audit
  (re-runnable probe `pilot/caustics_audit.js`, BOARD row "living light") — all ✅.
  Annotated 2026-12-06: "shadows ~9.5% depth" is now measured too, and it is stale —
  re-running the same A/B gives 2.62% of the poster frame at 23.3% mean depth (fish
  contribute 7,320 px at 27.5%, the rest is reef and rock); 0.40 intensity reproduces
  the 2026 figure (10.8% over 2.42%), so the tank drifted and nothing was watching the
  dial. Geometry, never previously measured: 18 of 18 predicted ground shadows land
  inside a measured patch, median 0.4 px (`pilot/shadow_depth_audit.py`, hub V-69).
  Annotated 2026-12-05: "line-free frame" is now *measured*, not just looked at, and
  the measurement found one latent break — the far reef layer's side edge ends 50 px
  inside the off-corner view (`pilot/plane_edge_trace.py`, hub V-68). It reads 0.34
  luma, so the eye is not wrong; the law was being broken silently in geometry while
  every still looked clean. Annotated 2026-12-06: that figure is now measured a second,
  independent way — hide the sheet, subtract the frame from itself — and it *dips* the
  picture 0.283 luma (step across the edge 0.273) while an ordinary column of the same
  band steps 0.33 at the median and 4.1 at the 99th percentile
  (`pilot/fixtures/far_reef_sheet_cost_v1.txt`; its A/B frames and the panel
  `sheet_edge_cost_panel_v1.png` come from that same settled run). The horizon half of the law measures
  clear: smoothed full-width row profiles step at most 1.87 luma per row. Both audits
  are report-only. Annotated 2026-12-07: 1.87 is the *smoothed, full-width* number; unsmoothed 16-px flank windows
  step 3.6-6.2 luma at the bg_reef/backdrop seam rows, and the seam owner is now measured — the sheet itself, not
  the prepass (`pilot/gtao_horizon_seam_probe.py`, `fixtures/gtao_horizon_seam_v1.txt`, cert CLEAN: left-flank step
  3.647 shipped vs 3.648 with GTAO off vs 3.649 sheets-excluded; the right flank flips to −6.111 with the pass off,
  so AO was partly *canceling* a painted-in step). The v2 state (sheets excluded + distance-fogged AO, judged against
  the `2_nogtao` zero-seam reference) is queued as `tmp/gtao-seam-v2-brief.md`. Measured 2026-12-07 evening (record `pilot/fixtures/gtao_horizon_seam_v2.txt`, cert CLEAN, exit 0): state 4 PASSES - six seam bands within |Delta| 0.371 of the reference (five at <=0.021), the bare-exclusion far-clip shelves (12.3-13.6 luma) drop to their exact no-AO values, coral AO 3.422 vs the 1.5 floor. Candidate wiring (exclude the sheets + fog by distance in production, witnessed against this record) is the follow-on lane. Run law learned: a verdict-state browser run must pass `--shots` - v2 had the numbers and no frames. Instrument law learned doing it,
  **and corrected the same day**:
  the first note here said the composer's `GTAOPass` is one frame stale after any
  scene change. It is not — `pilot/frozen_frame_staleness.py` re-measured it
  (`pilot/fixtures/frozen_frame_staleness_v1.txt`): with any pipeline that draws a
  frame, consecutive reads of a paused scene agree exactly (0.0 luma over 0 px) at
  rest, right after a pass toggle, and right after hiding or restoring that sheet,
  and the undo returns the frame to 0.0. The old 0.836-luma / 151,695-px figure had
  been taken with `RenderPass` disabled, which draws no frame at all, so it was never
  a read of the picture (`pilot/fixtures/gtao_staleness_claim_origin_v1.txt` keeps
  those bytes, marked); re-measured in that same configuration it did not appear, so
  its mechanism is unnamed. Keep render-until-two-reads-agree in a frozen-frame A/B
  as a **control**, not a cure: it is what catches a black read, and the settled V-68
  run reports "2 renders, residual 0" everywhere — nothing to settle. The cause of
  that first failed run's restore residual (0.3036 / 0.3701 luma) is unnamed, and its
  numbers stay unquoted. A probe that reconfigures the composer is a different thing
  from a probe that changes the scene: say which one you measured.

## Orchestrator / sub-agent protocol

The orchestrator owns research, planning, priorities, roadmap/story docs, and
review. The implementation sub-agent executes one narrowly scoped task at a
time; it does not choose the product's next big arc or silently chain tasks.

**Mechanics live in [`docs/AGENT-RUNBOOK.md`](docs/AGENT-RUNBOOK.md)** — how
the implementation sub-agent is started (Qwen served by strixite, with vision),
how to keep or rebuild its context, how to recover from a model-server error,
which gates must pass before a promotion, and how the Roku is deployed and
witnessed. Read it before handing work to a sub-agent on a new machine.

- **Delegation-first law (human instruction 2026-12-07):** the root model's lane
  is *design, dispatch, verdicts, and human-facing prose* — everything mechanical
  defaults to a child. Root may run a step itself only when it is (a) a frozen-frame
  or quiescence-gated probe needing serialization, (b) a visual verdict or hub/verify
  text, (c) brief authoring (the design artifact a child executes), or (d) git
  push/deploy decisions. Every other backlog item — probe *runs*, Blender builds,
  parameter sweeps, bake/film drivers, git and file forensics, log digests — ships as
  a child lane with a brief that quotes the full context a weaker brain needs (the
  large-context fleet slots exist for this): exact commands, expected literal outputs,
  exact paths, stop conditions, and a return format of numbers and file paths. If a
  lane has run two root-side steps that fail that test, the third step is a brief, not
  another root-side command. **Every promotion round ends root-side with the evidence
  pass:** the orchestrator pulls the visual artifact (`grab()` frames, legends, panels),
  looks at it itself, and attaches it to the card before the human is asked — a green
  child report is never forwarded unread.
- **A BOARD row is its annotations, not its headline (measured 2026-12-08):** before
  briefing anything from a board row, read the row to its END — a long-running row's
  `NEXT:`/open-check can be stale while a same-round annotation below it already closed
  the work. The night's save: a row offered `NEXT: no word owed - build the side-of-line
  texture comparison`, and one line lower `ANNOTATED SAME ROUND: executed, and it FAILED
  to discriminate` — briefing the headline would have re-dispatched an answered question.
  The same face of law (6) (search for the existing owner before authoring): the row, not
  the checklist, carries the truth.
- **Small default batches:** prefer one species, one defect class, or one
  measurable milestone per assignment. A task should produce an inspectable
  candidate quickly, not disappear into a night-long re-export/re-film loop.
- **Plan gate for big changes:** before changing a renderer, asset pipeline,
  model topology, runtime behavior, or the whole fleet, the sub-agent returns a
  short plan (root cause, alternatives, exact files, expected evidence). The
  orchestrator approves the approach before edits begin.
- **Early evidence gate:** before a large export/bake, the sub-agent proves the
  source asset on one representative model/frame and returns the capture. The
  orchestrator approves anatomy, orientation, and source quality *before* a
  fleet or full-cycle render.
- **Correction-loop cap:** after at most two materially different failed repair
  attempts for the same defect, stop and return evidence/alternatives. Do not
  keep tuning the same heuristic. Consider a simpler path (direct/segmented 2D,
  a better source asset, or an explicit anatomical mask) instead.
- **Promotion gates are separate:** candidate → orchestrator visual/code review
  → production promotion → package/sim verification → explicitly authorized
  Roku deployment. A green test suite alone never authorizes deployment.
- **Progress check-ins:** long tasks report at diagnosis, first candidate, and
  final verification, not only at completion. The orchestrator may inspect any
  checkpoint and redirect scope. Silence is not proof that work is stuck, but
  no broad task may run for hours without an intermediate artifact.
- **Turn law (root and children alike, human instruction 2026-12-04):** a turn ends in exactly three
  states — work done and reported, the human word it is waiting for named in words, or a running
  background job named with the command that checks it. **Never on a promise.** "Doing that now" with
  no tool call hands control to the human and reads as a finish, which is how a lane goes quiet
  while its record still says in flight. Every in-flight `BOARD` row therefore carries `NEXT:` with
  either a command or the `human word` it awaits; `tools/webgl/coord/stalled_lane_check.py` (suite
  stage `coord-stalled-lanes`, coord README §6 v2.4) convicts a row that does neither, and convicts a
  command lane that stopped moving. Blocked-on-human lanes are exempt from age by construction:
  a waiting room is not a stall.
- **A named human word ends a LANE, never the round (human instruction 2026-12-05):** the three legal turn
  endings above are about not vanishing silently, not permission to park the goal. When every queued story is
  gated, the round does NOT stop: it opens the witness pass — capture live frames through `grab()`, look at
  them, and file or fix what the eye finds — and it keeps going until the human says stop. Idling while the
  suite is green is itself a fault, because a quiet lane is exactly how the fleet loses a day.
- **Decisions stay with the orchestrator:** new source art, a different render
  architecture, lowering a gate, changing runtime behavior, or deploying to
  hardware requires orchestrator approval. Unresolved/inconclusive evidence is
  a blocker, never a silent green.
- **Decomposition law for non-root children (2026-11-28):** a task may only be
  dispatched to a smaller/remote model when a weak brain cannot mess it up — a
  mechanically checkable acceptance command with expected literal output, all design
  decisions pre-solved, exact strings and paths quoted, a named return format, and no
  "or/pick/consider/decide" left in the brief. Two materially different failures means
  stop and report, not a third attempt. Full table: `~/opencode-plugins/AGENTS.md`.
- **Brief-lint law (measured 2026-12-07 evening; extended same night):** the decomposition contract lives in
  the brief's own bytes — every command quoted in a brief must have been run by its
  author first (or read back from the script it cites), every roster generated rather
  than remembered, and every expected literal taken from a measured run. Two of seven
  lanes that evening returned brief-caused defects, not child defects — an interpreter
  line naming `python3` (no PIL → a false SUITE_RED) and a fleet roster assumed from
  memory (→ an honest hard-stop) — and the children reported both faithfully. A failed
  lane whose fault is a brief line is a fault against the author, not evidence against
  the fleet model, and must be re-briefed, not re-dispatched unchanged. Three further
  measured obligations: (1) every interpreter named must be proven to import what that
  step imports (measured: system `python3` has no PIL but does have playwright — the
  film runners and the probes name different interpreters for this reason); (2) every
  port a lane binds must be measured free by the author at brief time, never assumed —
  a sandbox shot server briefly aimed at :8083 because nobody checked `ss -tln`, and
  :8083 belongs to llama-server; (3) endpoint liveness is read in the endpoint's own
  language: an auth'd inference endpoint answering 401/403 fast is HEALTHY (the server
  is up and demanding the key OpenCode holds), while timeout/000 is down — the census
  re-probe of 23:06 returned exactly this and a probe that files 401 as an outage
  would ground a working child slot; (4) a quoted SANDBOX RIG must be booted by its
  author through the SAME path the lane uses (measured 2026-12-07 night: a film rig
  was "verified" by curling HTTP 200s, yet the child's page never booted — the studio
  imported `particles.js` and `utils/` modules nobody had requested; a 200 on the index
  proves the server, not the app; the browser-boot literal the lane waits on is the
  only pre-run that counts, and the child's honest FILM_ERROR was the system working);
  (5) a quoted **cleanup** command must be safe against the shell running it — a bare
  `pkill -f "filmsb/…"` matches its own command line (measured 2026-12-07 night: it killed
  the checking shell, exit 143, root-side once and then in the child's lane; the bracketed
  pattern `pkill -f "[f]ilmsb/…"` cannot self-match, and the v2 brief's `ports free` literal
  then passed). Two more measured obligations (2026-12-08 night):
  (6) before authoring a lane that touches a runtime/tracked file, SEARCH for an
  existing brief or hub verdict that already owns that change — the GTAO wiring was
  re-authored as a fresh "production promotion" lane at 01:05 although
  `tmp/gtao-seam-v3-wire-brief.md` had owned the same edit since the 20:28 wired
  fixture run, with a revert-after contract and an open human verdict (V-73) on
  exactly that look. The duplicate nearly shipped a second variant of an
  open-verdict change; the correct lane was the search itself.
  (7) an expected literal must not race the author's own commit wave: a lane step
  asserting `git status --porcelain` (whole tree) returned a false DIRTY_TREE
  because root committed docs mid-lane — assert tree state SCOPED to the lane's
  files, or the author defers commits until the lane returns. Measured doing it
  (2026-12-08): even a lane with no tree assertion is mislabeled by a mid-run
  wave — two docs commits landed while suite witness WIT-1208C was running, so
  its "on tip 9dcbbca" title may name a tree it never read. So:
  (8) every witness or probe brief captures `git rev-parse HEAD` as its FIRST
  step and returns it, so a verdict names the bytes it actually measured, not
  the commit the author thought was checked out. Measured doing it (2026-12-08):
  (9) a brief quoting `tool timeout 900000 ms` does NOT bind the child's tool
  layer — the child harness SIGTERM'd a 6-frame foreground probe at its ~120 s
  default anyway (lane WIT-A-L1, exit 143, a playwright EPIPE stack in the
  record, no verdicts). So any probe whose measured runtime exceeds ~2 minutes
  must be QUOTED AS A DETACHED SEQUENCE: `setsid nohup <cmd> > tmp/log 2>&1 &`,
  then a survival check via bracketed `pgrep -f "[p]attern"` (the nohup-reaped
  pattern of 2026-12-07), then repeat a short `sleep N; tail` poll until the
  terminal literal appears, and the poll ceiling must be stated. Brief every
  child step under the layer's own limit; the probe outlives the command that
  started it. Annotated 2026-12-08 (lane CEIL-AT): the survival check is a LIVENESS
  test, not a death verdict — a fast finisher legitimately prints GONE at the check
  with a COMPLETE log, and a brief that treats GONE alone as fatal invites a weak
  child to mislabel a finished run. Quote the check as "GONE => read the log's tail
  FIRST; ATTENTION only if the terminal literal is absent." And a quoted `grep -c`
  must carry its zero-match semantics: no
  matches prints `0` and exits 1 (measured 2026-12-08, lane WIT-A-L2 — the
  child had to reason its way out of an rc-1 that was the success case). Measured
  doing it (2026-12-08): (10) a brief must not merge a probe's streams with `2>&1`
  when the step's NEXT command parses that file as JSON — probes that print both a
  human report and `--json` separate them deliberately onto stdout/stderr
  (`frame_line_audit.py:570` swaps them), and merging interleaves the roll-up line
  back into the array bytes: my own parse died mid-JSON at char 122,923, and the
  fix was to capture the streams apart, never to touch the instrument.
  Measured doing it (2026-12-08): (11) a browser-probe brief against freshly
  landed bytes must quote ONE literal only the new bytes can produce — a changed
  constant the page itself reports back — and name the stale-tree outcome as a
  detectable ATTENTION. The serial verification chain's ceiling stage read the
  PRE-signing uniform (its header printed `0x9b30f0` against an expected
  `0x8630f0`), then crashed on a navigation that buried the fact; its table sat
  in the log looking like a re-witness of the signed value all night. Lane CH
  now carries that attestation ("if the header still says 0x9b30f0, ATTENTION,
  do not proceed"). Same face of the same law as (8): name the bytes you
  measured, and make a wrong tree impossible to mistake for a verdict.
  Annotated the SAME NIGHT (measured by that very attestation misfiring): the
  rule caught the INSTRUMENT, not the tree. `ceiling_hue_probe.py` prints
  "uTop as shipped in water.js: 0x9b30f0" from a **hardcoded tuple** (line 160,
  reused by the sweep's "restore the shipped uniform" at line 287) while the
  served `water.js` curl-reads `0x8630f0`; the page's own band table — measured
  live, hue 274.8 — was correct. An attestation literal that the instrument
  carries in its own source can convict a healthy tree and, worse, can steer a
  sweep that believes it is restoring shipped bytes while it re-applies retired
  ones. Brief law: before quoting a probe's literal as the (11) attestation,
  read the literal's origin in the script (grep it) — page-read literals attest
  the tree, source-embedded literals attest the day the script was written.
  Fix LANDED 04:11 (lane CPX1, `993c985`) and ATTESTED 04:25 (lane CEIL-AT, record promoted to
  `pilot/fixtures/ceil_attest_v1.txt`): the fixed probe's own header printed the page-read
  `0x8630f0` and the shipped top band at hue 274.8, sat 0.607 — exactly the sweep's prediction —
  so the retired literal can no longer convict a healthy tree or steer a sweep.
  Measured doing it (2026-12-08, lane CH closed): every literal a brief's readback step greps for
  must be printable by the EXACT command the brief launches, flags included — CH's step 5 asked for
  `SWEEP CONTROL`/`SWEEP CREDIBILITY` lines, but those sections print only under `--sweep`, which the
  quoted launch omitted; the child honestly returned REPORT-ONLY and the lane needed a recall to
  close. The numbers that printed were sound (the whole point of the lane); the dead step is the
  defect. Same class as the `grep -c` zero-match note above: quote the output of the command AS
  BRIEFED, by running it as briefed. Annotated the same night (lane CORP-1): the rule
  covers a brief's EXPECTED literals, not just its launch commands — a quoted head hash
  and a quoted `oldString` line both came from memory and both convicted a healthy lane
  (the real line read `1 = this page is the one that booted`, the tip had moved twice);
  the honest ATTENTION stop cost a recall. Author briefs against a file the lane cannot
  move under you (the uncommitted probe-fix file sat right next to this one): re-run
  `git rev-parse HEAD` and repr-read the edit target at brief-writing time, not commit time.
  Same face, same night (measured by root's own slip): a card's **vid** is a generated literal
  too — the V-72 name was carried in commit messages and prose for hours while the VERIFY
  registry line read `V-71 school-fusion-71 signed; V-72 far-fan-card-72 open`. Name cards by
  grepping the registry (`grep -n '"vid"' tools/review_page.py`), never by remembered letter.
  And (measured 06:44, re-auditing root's own school card): a card's **evidence tuple** is
  generated bytes too — the audit reads the citations, not the prose that names records. The
  V-71 body cites v14_4/v14_5/v7 by sentence, but they were never added to the tuple, so the
  card it just fixed still convicts on `card_number_audit`. Whenever a card edit adds a record
  citation in prose, add the same path to the tuple in the same edit.
  Measured doing it (2026-12-08): (13) an
  artifact PATH promised in a brief is an attestation too — the CH/SCH round's
  brief told the child `--shots DIR` frames would land under `DIR`, but the shot
  server writes them into its own `tools/webgl/shots/` regardless (the arg names
  names, not destination); the child reported the mismatch honestly, and root's
  own `ls` caught it the same night. Before quoting where an artifact will appear,
  run the command once or read the writer — flag names lie, the filesystem doesn't.
  Measured doing it (2026-12-08): (14) a brief's BYTES must exist before the dispatch that
  names them — the PROV-A1 dispatch landed ~60 s before its file was written; the child's
  boot spent a turn grep-hunting for `tmp/prov-a1-brief.md` and only then read it. The lane
  survived (no visible harm), but the miss was mine, not the model's: dispatch-then-write is
  a race against the child's first read, and a slower lane would have returned a hard-stop
  that mislabels as a fleet-model fault. Write the brief, read it back, then dispatch.
  Measured doing it (2026-12-08): (15) when a brief is DERIVED from a sibling brief
  (sed/edit copy of a proven template — the suite-witness pattern), the derivation's own
  leftovers are expected literals under law (12): WIT-1208I was cloned from 1208H and needed
  THREE fixes a read-back caught (title still named lane H, the "browser probe may still hold
  the page" sentence described a run that had already finished, and the step-1 head expectation
  was re-measured twice as the tip moved after the clone). Diff the derived brief against its
  parent and re-measure every lane-specific literal (title, wave hash, log name, what-may-be-live)
  at dispatch time — a template that reads fluent but names yesterday's wave is law (12)'s
  failure in its most avoidable form, because the author already owns every wrong line.
- **Model hierarchy law (human instruction 2026-11-28):** the root of the fleet
  tree is ALWAYS the orchestrator, and the orchestrator is always the model the
  human selected for the chat — never a sub-agent. So a child is never dispatched
  at the root model: that slot is reserved for interactive reasoning, review and
  verdicts. Children come from the fleet endpoints that are not the root,
  preferring one with headroom and *verified* tool calling plus a context window
  that fits the agent harness (measured: an 8k-context model cannot host a sub-agent
  loop at all). If no non-root endpoint can carry the task, the orchestrator does it
  itself or names the blocker — it does not silently self-dispatch. When the human
  picks a cloud model, that model is the root and every local model becomes an
  available child, so heavy lifting is parceled to the local fleet instead of
  burning cloud quota.
  Annotated 2026-12-09 (human word): the regime is derived at RUN TIME from the
  model the human is chatting through, never from the census date. Local-root
  regime: strixite is reserved (2026-12-07 census). Cloud-root regime (measured
  2026-12-09: root `kimi-for-coding` K2.8 Preview): `strixite/qwen3.8-flash-next`
  (.49, 256k, vision) stands down from root to **child slot #3**. Seamless-switch
  protocol: on ANY model switch the orchestrator re-derives the child table and
  re-probes slot liveness before the next dispatch (scheduling rule 0's
  probe-first pattern); a slot that just moved reserved→child must pass a
  certification micro-probe (one command, zero decisions, expected literal — the
  ZR3 pattern) before carrying a real lane. The host law holds in both regimes:
  every child's tools still execute on .49, so strixite-as-child buys inference
  redundancy, never host parallelism.
- **Fleet census and child-scheduling law (2026-12-07):** the census is a measured
  table, and a child lane schedules by HOST, not just by model. Tool calls of every
  child execute on the orchestrator's host — only inference is remote — so a second
  model on the *same GPU* buys no parallelism, and a child driving a local browser
  contends with frozen-frame probes no matter which model slot it wears. Census as
  measured 2026-12-07: root `strixite/qwen3.8-flash-next` (.49, 256k, vision —
  review/verdicts stay here); child `z13/Qwen4-35B-A3B-Uncensored-Q4_K_M` on the ONE
  machine and GPU **z13-omarchy** (.196). The OpenCode provider row
  `lemonade/Qwen3.8-27B-GGUF` is REMOVED (human word 2026-12-07; a child dispatched
  there died with "Model unavailable"; block and key out of `~/.config/opencode/`).
  Annotated 2026-12-07: **the model is NOT gone from the z13 machine** — the earlier
  "server no longer answers it" was two empty probes at the wrong route. Measured at
  the right one (Lemonade serves everything under `/api/v1`): `GET :13305/api/v1/models`
  still lists `Qwen3.8-27B-GGUF` `downloaded: true`, HF-cache `present: true`, while
  `/api/v1/health` shows **Qwen4-35B is the loaded model**. The fleet sidebar enumerates
  the server's *catalog*, so Qwen 3.8 will keep appearing under omarchy until it is
  deleted ON z13 (`lemonade-server delete Qwen3.8-27B-GGUF` or the app's delete, which
  also clears the HF cache copy — deleting a file under `~/models` would not, the
  checkpoint lives in Lemonade's own cache). SSH :22 to .196 times out from .49, so
  that delete is a hands-on-machine (or human) action. Probe law: an empty
  Lemonade response at a guessed route is not absence — check `/api/v1/...` first.
  CLOSED 2026-12-07 (human ran the delete on z13): catalog now lists ONLY
  `Qwen4-35B-A3B-Uncensored-Q4_K_M` (health ready); a live chat completion answered
  in ~1 s, and the fleet sidebar shows the machine correctly. The plugin was
  verified read-only toward fleet endpoints (one GET-only getJson helper; the only
  POSTs in it are kimi.com auth), and nothing under `~/.config/opencode/` names
  the deleted model, so no config or probe path can trigger a re-download. FULL model ids are
  required — shortened forms are not dispatch-usable (measured by dispatch error);
  `josh-desktop/qwen4-35b-a3b-compact` (.221, the only second GPU host, tool-call
  and ~85 tok/s measured 2026-12-07, text-only — fine for forensics/bake-driver
  lanes whose return is numbers and file paths, since the visual verdict rides the
  orchestrator anyway — MEASURED 2026-12-07: two file-only lanes ran end-to-end (detached digest-6 watcher launch + router-log forensics), clean tool calls, honest hard-stops); **OUTAGE 2026-12-07 22:11 (http_code=000 at 5 s while the host pinged) ENDED 23:06** — human restarted the .221 server; `:8081/v1/models` now answers http_code=401 "missing or wrong API key" in 1 ms, i.e. the server is live and demanding auth (OpenCode supplies the key; a raw curl gets 401, which is the healthy signal for an auth'd endpoint). josh-desktop lanes are dispatch-usable again; `lappy`/`omarchlappy` 8k MiMo — unfit for any agent loop.
  SUPERSEDED 2026-12-09 (human word): josh-desktop switched serving stacks Strata -> **Gizlang NV4**
  (`giz` on the same :8081, auth now OPEN per the fleet-orchestrator nodes.json `auth: null`; tray rewritten;
  flags --context 8192 --slots 2 --kv 4 --rows 512 --reserve 0 for the 12 GB 4070 Ti). Model id
  `gizai/Qwen4-35B-A3B-Gizlang-NV4` — ATTESTED 2026-12-09: /v1/models serves exactly this id (ctx 8192),
  chat smoke answered "OK" in 0.30 s with the bearer key, `opencode models` lists it, and the fleet
  poller authenticates via GIZ_API_KEY (sidecar + env).
  CONSEQUENCE REVERSED 2026-12-10 (human word "raise + re-measure"): `--context` raised to
  **32768** and ATTESTED — /v1/models max_model_len 32768; an 8,053-token needle prompt retrieved a
  marker from the start of context in 6.75 s; KV pool 4096 pages (3324 free). josh-desktop is
  **agent-loop-fit again** for bounded lanes under the new `worker` archetype. RAISED AGAIN the same
  night to **65536** (human word: drop to 1 slot) — 1 slot x 64k costs the SAME KV VRAM as 2 x 32k
  (free VRAM was only 1.86 GB); ATTESTED: max_model_len 65536, a 16,053-token needle prompt answered
  in 10.2 s. Slot concurrency is now 1 (second request queues). CAVEAT measured the same night: one-shot
  calls are solid (two needle attestations), but SUSTAINED agent lanes died ECONNRESET twice on it
  and its Web-UI handler wedged (empty responses, API stayed 200) until a restart — josh-desktop is
  one-shot/micro-probe only until the giz connection stability is diagnosed. Ops note measured the
  same round: a giz process launched over SSH dies with the ssh job object seconds after ready — launch
  it from an interactive-session terminal (the box's own hc t10) or the tray, never over ssh.
  z13/Lemonade untouched per the same word.
  Annotated 2026-12-09: the census's root column is REGIME-dependent (hierarchy-law
  annotation same date). The 2026-12-07 census above recorded the local-root
  regime; measured 2026-12-09 under a cloud root (`kimi-for-coding` K2.8 Preview),
  `strixite/qwen3.8-flash-next` (.49, 256k, vision) stands down from root to
  **child slot #3** — file/CPU-light lanes only; never browser/witness/bake lanes,
  which serialize on .49 under the host law anyway. CERTIFIED 2026-12-09:
  micro-probe (one `date -u` command, zero decisions, expected literal `DONE`)
  dispatched to the full id `strixite/qwen3.8-flash-next` ran end-to-end and
  returned the exact expected output — clean tool calling, slot dispatch-usable.
- **Idle-slot backfill law (human word 2026-12-09):** a dispatch-usable child
  slot sitting idle while unblocked backlog exists is the same class of fault as
  a green suite going unwatched — the human must never have to ask "can't you
  have more subagents going?" (measured 2026-12-09: the human supplied the
  backfill nudge twice in one round). Rules: (1) every wave is sized to the idle
  slots, not to a conservative default — `small default batches` sizes the WORK
  per lane, never the NUMBER of lanes; (2) every `<subagent>` return triggers, in
  the same turn, a three-step loop — adjudicate the return, backfill the freed
  slot from the queue's unblocked lanes, and name the new slot-occupancy map in
  the status report (one line per slot: lane or IDLE), so idleness is visible
  instead of discovered by the human; (3) the cap that still binds is the HOST
  law, not slot count — at most one browser/witness lane on .49 at a time, and
  when the backlog momentarily runs dry the witness pass (`/goal` law: a named
  human word ends a LANE, never the round) is the standing filler, so IDLE
  appears only when every lane class is genuinely gated.
- **Dispatch-time liveness probe law (human word 2026-12-09):** a slot is never
  presumed alive from history. EVERY dispatch opens with an endpoint probe in
  the endpoint's own language — auth'd endpoint: a fast 401/403 or 200 is alive,
  timeout/000 is down (Lemonade: `/api/v1/health`; strata/llama-serving:
  `/v1/models` with the key). Measured failure: josh-desktop ran three suite
  witnesses, then went dark; a lane dispatched on that stale confidence was
  reported as filling the slot while the endpoint was dead — the human caught
  it, and an earlier "lost" scout was the same signature. Occupancy reports
  must distinguish DISPATCHED (unconfirmed) from LIVE (first liveness evidence:
  an endpoint probe, a tool call in the DB, or an inference observation), and a
  lane found dispatched to a dead slot gets re-probed + re-dispatched with the
  stale report corrected in the same round. Measured companion 2026-12-09:
  RENAMING an agent archetype mid-session kills queued-but-unmaterialized
  dispatches ("Agent not found") — before renaming, verify no lane is mid-dispatch,
  and re-dispatch any casualty under the new name the same round. Measured companion 2
  (2026-12-09): a lane that DIES mid-flight can leave its candidate edit LIVE in the tree (the V-71
  live A/B finished its probe, returned no text, and never reverted fish.js) — the adjudicator reads
  `git status` on the lane's in-scope files FIRST and reverts before reading any result, and a
  candidate-edit lane's brief must put the revert in a finally-style step the model cannot skip.
  Measured companion 3 (2026-12-10): RESTARTING a serving model under a live lane kills the lane's
  socket (a giz restart ECONNRESET'd the README-apply lane mid-run) — model restarts serialize with
  lanes exactly like browser probes: check `hc ls` / the occupancy map before taskkill, or accept
  the lane as a casualty and re-dispatch it the same round.
  Scheduling rules: (0) a dispatch refusal ("Model not available") is a PROVIDER-ROW
  fault until proven otherwise — probe the endpoint in its own language first (measured
  2026-12-08 01:06: z13 refused three subagent dispatches while `:13305/api/v1/health`
  answered 200 in 8 ms with the model `ready` and a live chat completion answered in
  0.58 s; the models tool still listed it `active`). Do not retry the refusal a third
  time: move the lane to another host, record the event, re-probe before reclaiming.
  RECLAIM MEASURED 2026-12-08 04:37: the row recovered on its own — micro-probe ZR3 (one
  command, zero decisions) dispatched to the full id `z13/Qwen4-35B-A3B-Uncensored-Q4_K_M`
  ran end-to-end and returned DONE. Two notes for the next bench: the refusal is transient
  (nine refusals all cleared without a restart), and a root-side ID TYPO (lowercase `b` in
  `Qwen4-35b`) is NOT a row fault — never count a mistyped dispatch against the endpoint;
  (1) while a frozen-frame or quiescence-gated probe is live,
  dispatch only children whose current step is file/CPU work; browser-heavy slices
  queue behind it — and the queue is best carried *inside* the waiting lane: a brief
  for a browser-heavy run that must not collide should open with a `pgrep <instrument>
  && echo BUSY || echo FREE` gate step that re-checks itself up to a stated ceiling,
  so the child waits on its own turns and the orchestrator never parks the round
  (pattern first used as lane WIT-1208E's step 0, 2026-12-08). Annotated 2026-12-08:
  a "file-only" lane that WRITES anywhere under `tools/webgl/` is browser-slot work
  by effect — serve.py's bus fires on any watched mtime, so a pilot-script edit
  mid-probe reloads the page measuring the fleet (why lane CPX1 queues behind
  SCH-15A). Reads are free; writes to the watched tree serialize with the browser.
  Refined same night from the writer's bytes (`serve.py:36`): `WATCH_IGNORE_DIRS =
  {".git", "__pycache__", "shots"}` — a directory NAMED shots is skipped by the
  mtime walk, which is exactly why `--shots` frames and screenshot dumps never
  reloaded a probe page. The hazard is everything else: code, records, fixtures,
  coord. Quote the ignore set from the server's source, not from folklore.
  (2) every dispatched lane records its model id in its `BOARD`
  row, so fleet under-use is visible instead of folklore; (3) a census claim
  (vision, tool-calling, tok/s) is quoted only from a measurement, re-measured
  when the endpoint moves; (4) **parallelism is bought by host resource, not by
  model name** — every child's tools run on the orchestrator's host CPU, so a
  browser witness, a suite run, and a bake chain serialize on this machine no
  matter which model wears them, and a second concurrent HEAVY lane only pays
  when its tools are light (measured 2026-12-07: the evening's one real overlap
  was CPU bakes on `josh-desktop` running under a z13 browser witness; lanes of
  the same class simply queue); (5) default lane map — browser-capable, long
  interactive, and vision-adjacent lanes ride `z13`, while file/CPU-only lanes
  (bakes and re-bakes, parameter sweeps, log/git forensics, suite witnesses,
  report-only probe runs) ride `josh-desktop/qwen4-35b-a3b-compact` by default,
  so the second GPU host is the relief valve instead of the spare (measured
  under-use 2026-12-07: it held 2 of 8 lanes for the first ~3 h, and the
  restart-storm log forensics that ran root-side was its work by this rule).
  Annotated 2026-12-08: when the `z13` provider row is benched (rule (0)),
  local-browser probe lanes are SAFE on `josh-desktop` too — the browser is
  not on the model host, it is on the orchestrator's host, so what the slot
  needs is clean tool-calling, not browser capability (measured across the
  night: 8/8-view plane-edge trace, boot attestation, and three suite witnesses
  all rc 0 with honest returns on that row, while `z13` refused dispatches);
  the browser-vs-suite host serialization of §1/§4 is unchanged by the swap.
- **Durable scratch lives in the repo, not /tmp/opencode (2026-11-29):**
  `/tmp/opencode/` was wiped mid-session (13:47, alongside a child-bootstrap
  marker) — the overnight soak raw log and every brief/snapshot/control in it
  vanished. Repo-side gitignored `tmp/` (briefs, logs, snapshots) is the
  standing location; long-lived evidence belongs in tracked fixtures (e.g.
  `pilot/fixtures/eye_queen_v3_control_{r,l}.png`, regenerated byte-exact from
  git history). Related instrumentation law: a liveness check via `pgrep -f`
  matches the checking shell itself — verify a watchdog process by its python
  invocation or by its output advancing, never by a bare pgrep echo.
  Annotated 2026-12-08: bracketing the pattern is NOT sufficient when the same
  command line also names the target's log — `pgrep -f "[p]robe_chain" && tail
  tmp/probe_chain_...log` convicts ALIVE on a dead chain because the bracketed
  shell still carries the string in its own cmdline (measured: chain log mtime
  Dec 7 08:45, `CHAIN_ALIVE` at 03:05, `NO_MATCH_NOW` once run alone). Only the
  output-advancing test is safe.
  Annotated 2026-12-07: a `nohup ... &` driver launched from a tool shell was reaped with its
  session ~6 minutes in (digest-5 soak driver); detached lanes need `setsid nohup ... &` plus a
  survival check - the only honest proof of a live driver is its log line advancing.
- **Candidate bakes never touch tracked provenance/manifest (2026-11-29):**
  a `swim.py`/film run that writes to gitignored `out/` MUST pass
  `--no-provenance` (or `git checkout` the tracked tables after). `manifest_build`
  derives the SHIPPED species row from tracked `bake_provenance.json`, so a
  candidate bake that appends a swim.py row falsely attests un-promoted art and
  reds the `asset-manifest` gate (bit once: a flame_angel `out/` re-cut flipped
  the shipped species to `2d-photo-route` → C1 STALE). Provenance/manifest move
  only at the gated promotion step, when shipped bytes actually change.
- **A gate never pauses the round (human clarification 2026-11-21):** gated
  lanes are written up in `docs/APPROVALS.md` + `docs/DECISION-LOG.md` and the
  round KEEPS WORKING on everything unblocked; stopping to ask is not a
  permitted autonomous action, and only the human stops or pauses the standing
  goal — then reviews the log.

## Canonical clones — 2026-11-27 census (two-agent mode re-armed)

Canonical clone: `<AQUARIUM_HOME>` (Linux host `<CANONICAL_HOST>`), on
`main` — slot A, the duty-holder's and the human's. The Windows box
(`<WIN_AQUARIUM_HOME>`) and its worktrees are retired; the
2026-11-10 single-worktree decision it embodied was **lifted by human request
2026-11-27**, and the slot protocol was re-based onto this machine as
`coord/README.md` v2.2 (INCIDENTS #8): second agent gets a worktree at
`<AQUARIUM_HOME>-<slot>` on `live/<slot>`, page port per the §4 map, and
the `cp -a` artifact bootstrap (a worktree contains only tracked files; the
git-ignored build artifacts — GLBs, reef scans, plant cutouts — live in this
tree alone and must be copied in).

## Git publishing (human instruction 2026-11-20)

- **Push `main` at completed features.** When a feature/arc closes — evidence
  committed, gates green — fast-forward-push `origin main`. This is publish
  only: it never substitutes for the separate deploy word. Force-pushes,
  non-ff pushes, and pushing `wip/`/`eval/` branches stay human decisions.
- **A commit wave on a landing day must carry its coord journal line before the
  push** (measured 2026-12-08: the suite witness honestly reddened `coord-handoff`
  because root pushed the V-75 wave with no journal entry for the new day — the day
  changes at midnight and the duty slot forgets). Write the journal entry as part of
  the first wave of the day, not as a follow-up fix.

## Relevant docs

- `docs/PUBLIC-DEV.md` — public-clone device env (`ROKU_IP`); no hardcoded home LAN
- `docs/AGENT-RUNBOOK.md` — sub-agent mechanics, gates, deploy/witness protocol, new-machine setup
- `docs/SIGNOFF-ASSETS.md` — the standard for anything the human must read to decide:
  readability bar, mandatory `unslop` pass, evidence-image and layout laws
- `docs/CURRENT-STATE.md` — where the project stands right now, what is deployed, what is in flight, and the first commands on a new machine
- `tools/webgl/README.md` — full WebGL reference (fleet, reef, shader, fish re-export, credits)
- `tools/artifacts.json` — artifact manifest: cache locations + cleanup rules (BAKE-03)
- `docs/HANDOFF.md` §11 — WebGL/handoff; `docs/ROADMAP.md` — baked-art library architecture
- `docs/DEVLOG.md` §18ad/§18ae — witness list history and the two-layer architecture
