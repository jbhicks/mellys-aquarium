# Roku runtime and operational stories

Goal: visual richness never outruns the channel's memory, frame pacing, build
integrity, or deployment safety. Operational fixes should make correct review
and deployment the easiest path.

## ROKU-01 — Mandatory compile/package/art preflight and safe deployment

**Priority/status:** M0/M5 / Done — preflight/deploy gate chain wired and witnessed through `v0.25.50` (deployed on `.158` and `VERIFY OK [PRODUCTION]` 2026-12-24, `4141eab`, `md5 ce696f9c`)

### Current evidence

On the target OS, a BrightScript compilation error during sideload can remove
the developer application. Deploy tooling now extracts some failure details, but
that is after the risky operation. Stale simulator packages have also produced
false verification.

### Implementation shape

- Add one preflight entry point that compiles all BrightScript with the local
  engine, checks manifest/debug settings, runs art/zip gates, and records package
  identity and size.
- Verify `dist/aquarium.zip`, simulator-served bytes, and tree assets agree before
  a visual verdict. Use SHA-256, not only Content-Length.
- Require preflight success before `deploy_roku.py` uploads. Keep target-model
  discovery restricted to Melly's 3830R and never install on the other Roku.
- Preserve useful installer error extraction and report the failed stage plainly.
- Do not deploy accelerated clocks, forced-hour hooks, demo behavior, or review
  variants. Assert release defaults in preflight.
- **Fast-forward merge to `main` (retired):** `feat/fish-integrity-milestone` was
  superseded and deleted upstream (`APPROVALS` row 18 closed MOOT 2026-12-01);
  `origin` carries only `main`.

### Acceptance

An intentionally invalid package fails locally and never reaches the device.
Every real deployment reports package hash, version, target identity, install
result, and subsequent launch/runtime status. No stale sim bytes can be mistaken
for the current build.

### Status — gate wired end to end (2026-11-21)

- `tools/check_all.py --deploy` is the one blocking pre-upload gate: quick tree
  stages → `preflight --assert-release-defaults` → package twice byte-identical
  → **mandatory** brs-node boot witness (an engine-less machine is a FAIL, not
  the old silent N/A) → zip-vs-tree art recheck → `sha256` + size identity line.
- `tools/preflight.py --assert-release-defaults` asserts the debug/demo hooks
  ship at release values (`dayCycleDebug` forceHour −1.0 / hoursPerSecond 0.0,
  `visitDelay` 240/480 s law, `octoWaitScale` 1.0) by whitespace-folded
  substring match on the function bodies; a deliberately removed hook passes,
  any drifted body fails. An intentional gait change must update `RELEASE_HOOKS`
  in the same commit.
- `tools/deploy_roku.py` runs `check_all --deploy` and aborts on red *before*
  any upload, then prints the zip's sha256 with size at upload; the post-install
  md5 identity check is unchanged. Device deploy still requires the human word
  (APPROVALS row 1) — the gate only blocks the other direction.
- Evidence: green end-to-end run (14 pass / 0 fail; identity
  `19900b1b…`, 18,052,348 B) and red fixture runs catching a planted
  `forceHour: 12.0` and a demo-patched `visitDelay`. ROKU-01's remaining
  acceptance clauses (install result, launch/runtime status) already live in the
  install-error extraction + `verify_deploy.py` :8087 witness path.
- **Closure & current deploy state (2026-12-02):** gate-guarded deploys have been
  executed and device-witnessed through **v0.25.44** (2026-11-29, md5 `2b998ad6`
  MATCH). `tools/roku_config.py` centralized LAN/device identity configuration
  (`REL-01`). **v0.25.45** (`dist/aquarium.zip` md5 `5ed73bc5…`, 13,521,834 B)
  passes `check_all --deploy` (25/0 on `bdfdf69`) and `check_all --full` (34/0 on
  `9af887b`); hardware installation is blocked until developer mode is enabled on
  the newly authorized Bedroom Roku `3820R2` (`.244`, `APPROVALS` row 49; `3830R`
  `.158` is off-LAN; `deploy_roku.py:170` comment & runbook device table update
  when the install actually lands).

## ROKU-02 — Incremental BrightScript modularization

**Priority/status:** M5 / Done — device witnessed across v0.25.30–34 (`main.brs`
reduced 4,624 → 2,327 lines across `fish_catalog.brs`, `diagnostics.brs`,
`environment.brs`, `fish_behavior.brs`, `reef_anchors.brs`, and generated
`fish_art_table.brs`).

### Current evidence

`source/main.brs` has grown to 4,408 lines, combining the loop, art cache,
curved turn state machines, behaviors, environment, visitors, creatures, and
diagnostics. Small syntax mistakes have reached hardware repeatedly. Prototyped
modularization on `wip/2d-catalog-refactor` (`source/fish_catalog.brs`) proved
offline packaging and multi-file compilation work cleanly in the channel.

**2026-11-15 first extraction landed:** the prototype branch was lost in the
cleanup, so the catalog extraction was redone from `main.brs`: 12 catalog/tuning
functions moved verbatim with their comments into `source/fish_catalog.brs`
(`main.brs` 4624→4474, no duplicate definitions). Verified: `package.py` twice
byte-identical and the zip contains the new file; `brs-node` compiles the zip
(EXIT_USER_NAV is the screensaver-only no-`Main` limit, not a compile error);
`check_all` quick 5/5. Runtime behavior comparison is not possible locally for
a screensaver-only build; the device witness is still required before the next
extraction.

**2026-11-15 second extraction:** `source/diagnostics.brs` created; `notePeak`,
`logDiagnostics`, `memoryInfo`, `fmt1`, `logStartup` moved verbatim with their
comments (`main.brs` 4474→4342; no duplicate definitions). Same verification:
package twice byte-identical, zip carries the file, `brs-node` compiles,
`check_all` quick 5/5.

**2026-11-15 third extraction:** `source/environment.brs` created; 24
environment functions moved verbatim with their comments (NOAA solar/day
cycle, light buckets, water tint, caustics, day tick/maintenance;
`main.brs` 4342→3972; no duplicate definitions, no consts). Same verification:
package twice byte-identical, zip carries the file, `brs-node` compiles,
`check_all` quick 5/5. Day-cycle/caustic runtime behavior still needs the
device witness; the behavior (`fish_behavior.brs`) extraction remains.

**2026-11-15 fourth extraction — planned split complete:** `source/fish_behavior.brs`
created; 43 behavior functions moved verbatim with their comments (boids
schooling, turn state machine, cleaner/feeding, territory/hiding, visitors,
octopus, puff; `main.brs` 3972→2085; no duplicate definitions, no consts).
Same verification: package twice byte-identical, zip carries the file,
`brs-node` compiles, `check_all` quick 5/5. `main.brs` is 4624→2085 across the
four extractions. **Runtime behaviour comparison is still required on the
device** (screensaver-only builds cannot run in the local simulator); the
extraction is verbatim and no behaviour was intentionally changed.

### Implementation shape

- Extract one responsibility at a time from `source/main.brs`:
  1. `source/fish_catalog.brs` (species traits, bounds, frame counts, speed bands, creature/visitor catalogs)
  2. `source/diagnostics.brs` (stats line, memory watermarks, telemetry)
  3. `source/environment.brs` (NOAA solar math, light buckets, water tinting, caustics)
  4. `source/fish_behavior.brs` (boids schooling, predator dashes, territory defense, cleaner excursions)
- Preserve public function names/call order until each extraction is proven.
- Compile and run the simulator after every extraction; compare deterministic
  behavior and a fixed-time frame against the pre-extraction build.
- Do not mix modularization with art, timing, or behavior changes.

### Acceptance

Each step is behavior-preserving, offline compile and simulator checks pass,
and no duplicate definitions or changed update order appear. The final loop is
readable without requiring a big-bang rewrite or new runtime dependency.

## ROKU-03 — Device memory, reboot, and long-soak confidence

**Priority/status:** M0/M5 / Verification — local log forensics: 2,856 LIVE stats samples across 4 logs read 0 below 25 fps, 0 error lines, memLevel normal; Dec 7 device-t resets adjudicated device-in-use (Hulu foreground), not crashes. `.158` is ONLINE running `v0.25.50` (deployed + `VERIFY OK [PRODUCTION]` 2026-12-24, `4141eab`, `developer-enabled=true`); passive `v0.25.50` day-load species-churn soak + `APPROVALS` 118 24h RC variant soak open

**2026-11-27 attempt:** a reconnect loop was armed against the witnessed
v0.25.41 Option A package (`817156aa…`) for a >15-minute day/night soak. After
3h the loop remained healthy but captured ZERO `[aquarium] stats` lines because
the screensaver never stayed active on the TV (console accepted then immediately
closed). This is an environmental block, not a soak result. Leave the Roku idle
for Aquarium to start; the logger is `/tmp/opencode/roku03-soak-v0.25.41.log`.
No ROKU-03 verdict is claimed.

**2026-11-29 – 2026-11-30 FIRST COMPLETE SOAK (CLOSED CLEAN):** v0.25.43 →
v0.25.44 console recorded across an **18.3 h** span (618 LIVE + 465 REPLAY,
2 gaps, 0 errors, `memLevel=normal` ×1,083, availKiB floor 440,572, uptime
t=0→39,939 s, 535 rotating evictions across 23 species, worst `artTotalKiB`
62,003 KiB). Standing rig promoted: `tools/sim/roku03_soak_recorder.py` +
`tools/sim/roku03_soak_digest.py` + `tools/sim/soak_watchdog.py`. Next soak
target is **v0.25.45** (`V-38` F12 + `V-36` multi-retire), hardware-blocked on
Bedroom Roku `3820R2` (`.244`) developer mode (`APPROVALS` row 49). **Retired 2026-12-05:** the human
closed the second-device idea rather than unblocking it, so no clause waits on that TV.

**2026-12-08 — offline hygiene pin (device `.158` still DOWN):** suite stage
`roku03-soak-hygiene` wires the digest selftest + the tracked
`pilot/fixtures/roku03_soak_digest_v02547_v1.txt` numbers, accepts recorder
`--out` as a `--log` alias (RELEASE-RUNBOOK flag), refuses unknown flags so a
mistype cannot hang on a dead TV, counts RESTART / FORCE RECONNECT in the
digest, and promotes `tools/sim/soak_rearm_watcher.py` out of gitignored
`tmp/`. No deploy; soak verdict remains open pending device return.

**2026-12-04 CORRECTION TO THE COUNTS ABOVE (measured):** that log now digests
**618 LIVE + 455 REPLAY**, and `memLevel=normal` **×1,073** — ten lines fewer than
the 465 / 1,083 first quoted. The gap is exactly one dedupe pass, not ten lost
samples: the recorder removes replayed `t=` duplicates at every start and keeps the
first copy (contract unit-tested in `523ab94`), so the dropped lines were later
copies of `t=` values still in the file. The pass ran during a mis-launched
session of mine on 2026-12-04 — the recorder's log path was then hardcoded to
this build-43 file, so a run meant for the new build appended 13 lines here before
I killed it at 23:45. The build-43 file is restored to its pre-run bytes (md5
`62e10d31e4fb…`, 4,980 lines, 0 lines dated 2026-12-04) and those 13 lines now
open the build-47 log with a provenance header. Every other number above matches
the file exactly. The rig now names its own log after the device's build and
writes a `DEDUPE removed N …` line, so the same edit can never be silent again.

**2026-12-04 – .244 IS STILL THE BLOCK, .158 IS NOT (measured):** ECP says `3820R2`
`.244` `developer-enabled=false` (row 49 stands for that device), while `3830R`
`.158` answers `developer-enabled=true` with **`<screensaver … version="0.25.47">
Aquarium`** installed and running. Builds 46 and 47 reached `.158` under their own
words (`APPROVALS` rows 57 and 60, V-51 accepting the 47 bytes on 2026-12-03), so
the soak lane moved there; the older claim that `.158` is off-LAN is false, and the
"next soak target is v0.25.45" line above is superseded by the build now installed.

**2026-12-04 → IN FLIGHT — SOAK OF THE SHIPPED BUILD (`v0.25.47`):** recording to
`tmp/logs/roku03-soak-v0.25.47-20261204a.log`, opened by a
`SOAK IDENTITY Aquarium build 0.25.47` line read from the device. At 00:21 the
digest read: **45 LIVE stats, 4 REPLAY, 0 gaps, 0 errors**, `memLevel=normal` ×49,
uptime span t=174,957→177,720 s and still advancing — one aquarium session of
**49.4 h**, no restart line between, so nothing has crashed or been evicted while
the TV sat idle for two days. `availKiB` floor 456,204, median fps 47.1, and worst
`artTotalKiB` 47,688 KiB — 6,728 KiB above the 40 MiB line the digest measures
against — with **0 eviction events**, where the build-43 soak recorded 535. That
difference is the open ROKU-05 question on these bytes, not a pass. No ROKU-03
verdict is claimed yet: the window so far is night-only and no species-churn has
happened at all.

### Implementation shape

- Run extended day, night, twilight-transition, visitor, species-churn, and
  repeated-turn scenarios on the 3830R.
- Log fps, fish/sprites/draws, live sets, art/scene/visitor bytes, transient build
  peaks, memory level, available memory, and GC counters.
- Exercise low-memory warnings and art retirement without terminating the scene.
- Include camera/pose/depth additions in the same soak once they exist.
- Compare against the historical ~15-minute reboot window, then continue long
  enough to cover multiple species rotations and visitor cycles.

### Acceptance

No reboot, runaway allocation, or memory-warning loop; frame pacing remains near
the measured target under representative day load. Available memory and peak art
bytes remain within a documented safety margin. Any recurrence yields a minimal
scenario and generalized regression test.

## ROKU-04 — Simulator/build identity, workspace/runtime safety, and screensaver witness workflow

**Priority/status:** M0/M5 / Done — closed 2026-11-19 (`797da99`: `tools/webgl/identity.py`
provenance + `deploy_roku.py --witness`); confirmed closed 2026-12-01 (`75660d9`: temporary
untracked `tools/sim/web/witness.py` deleted).

### Current evidence

A stale temporary-directory simulator previously consumed an hour of incorrect
verification. Port collisions, dangling worktrees, stale runtime documentation,
and shared-page measurements have also produced false results. The project is
currently in single-worktree mode; dormant multi-agent rules are not a license
to share a mutable checkout when another agent returns. Furthermore, standalone
screensaver channels declare no `Main()` or `RunUserInterface()` entry point,
meaning ECP `POST /launch/dev` is unavailable on Roku OS 16.

### Implementation shape

- Keep one canonical simulator and studio server per active workflow. Display or
  log checkout, package hash, PID, and port at startup and in review output.
- Verify served bytes against the current build before capture; never use an
  arbitrary temporary sim as a control.
- Use git worktree lifecycle commands rather than deleting directories manually.
  Re-read the coordination board if multi-agent mode resumes.
- Keep live runtime state fresh, but store durable policy in documentation rather
  than stale PIDs in invariant instructions.
- Freeze/seed the review scene before A/B; isolate agent browser sessions and
  avoid file-watch reloads during a measurement.
- **Hardware observation workflow on Roku OS 16 screensaver builds:**
  Standardize the observation protocol: deploy via `deploy_roku.py`, verify install
  success via the ECP installer response, and monitor telnet logs (port 8085) with
  bounded `--witness` polling while using documented manual screensaver preview or
  countdown activation—never power-cycling the stick.

### Acceptance

Every capture names its checkout, build, and source hash. A stale server fails
loudly. No agent restarts another measurement's server, edits another lane's
work, or captures a different tree than the report claims.

### Status — closed (2026-11-19; confirmed 2026-12-01)

- `tools/webgl/identity.py` (`797da99`) reports `branch@sha`, dirty state, and zip
  `sha256` across `tools/webgl/serve.py`, `tools/webgl/shot_server.py`, and
  `tools/sim/web/server.py`.
- `tools/deploy_roku.py` + `tools/verify_deploy.py --observe` implement the Roku OS 16
  screensaver install-identity and telnet witness workflow without power-cycling.
- Multi-agent worktree isolation was re-armed 2026-11-27 under `tools/webgl/coord/README.md`
  v2.2 (lifting the earlier single-worktree posture).
- The experimental untracked `tools/sim/web/witness.py` script was deleted on
  2026-12-01 (`75660d9`), leaving `ROKU-04` closed on `identity.py` + `deploy_roku.py --witness`.

## ROKU-05 — Fish-art byte budget and graceful eviction (v0.25.30)

**Priority/status:** M5 / Verification — implemented in build 45 (`V-30`/`V-36`/`V-38`), `rok05-rebuild-budget` QUICK law + `APPROVALS` 111 sim eviction proof accepted (`v36_multiretire_law.py` + `rok05_rebuild_budget_law.py`), and deployed LIVE in `v0.25.50` on `.158` (`4141eab`). Forensics: `v0.25.48` had 0 evictions (6 starters, `fishArtKiB` max 11,545 KiB); `v0.25.47` 23-species sum was 40,337 KiB (623 KiB under 40,960 KiB trigger). Passive `v0.25.50` day-load soak / `APPROVALS` 118 24h RC soak remains

### Current evidence

The daytime OOM wall was measured on-device in v0.25.29: from ~51–52 MiB of fish
art plus a wake transient, `no bitmap memory` / `FAILED to load` fired every
~2 min all day (~60 failed wakes/day); parrotfish and queen_angelfish never
woke. The OS still reported ~467 MiB free, so the low-memory handler never ran;
the species-count cap could not trip (`artDrops=0`). v0.25.30 replaces it with
a 40 MiB fish-art budget and one graceful oldest-species retirement per
activation (floor 4, re-wake guard, `artDrops` telemetry). Witness at t≈10k s:
59.9 fps sunset, `artDrops=70` named retirements, art ~54 MiB, zero
`FAILED`/`no bitmap memory` lines, both formerly blocked species built their
art and parrotfish was live on prowl. APPROVALS row 1 closed; DECISION-LOG
2026-11-21 ("v0.25.30 DEPLOY WITNESS COMPLETE"). The fleet legend check on the
rebuilt sheets is folded into BAKE-04's standing-legend clause.

### Implementation shape (what shipped)

`artBudgetBytes()` = 40 MiB on fish art; over budget, retire the oldest species
gracefully — one retirement per activation, floor 4 live — with a re-wake guard
so a draining species is never rebuilt while its old set still counts. Log each
retirement by name through `artDrops`.

### Dependencies

None open. Any future art addition that raises decoded set sizes must re-check
the budget against the 40 MiB law; device deployment still needs the human word.

### Regression coverage

`check_all --deploy` (14/14 on the v0.25.30 candidate), brs-node boot witness,
forced-low-budget functional test on the engine, and the tracked
`pilot/watch_console.py` witness for `artDrops` / `no bitmap memory` lines.
A future regression is any return of the failed-wake signature or a retirement
that drops the live set below the floor of 4.

- 2026-11-24: Omission closed — `turn2Art`/`turnArt` bytes are now charged into
  `fishArtBytes()`/`artTotalBytes()` (with a `turnKiB=` token in the diagnostics
  line) and evicted alongside cruise art in `dropArtSet()`, so the ~8 MiB of
  turn art no longer sits outside the 40 MiB budget law. Witnessed with a
  forced-low-budget (6 MiB) simulator run: `turn2KiB` 738→171→0 across 22
  graceful named retirements, floor respected, no `no bitmap memory` lines.

### Acceptance

No `no bitmap memory` wake-failure loop at day peak; retirement is graceful,
named, and bounded; fps stays in the measured target; the full-fleet climb
holds art within the documented budget margin. Verified on hardware 2026-11-21.

### Follow-up — REOPENED 2026-11-28 (v0.25.43 console witness, V-30)

The last acceptance clause is no longer met. Measured on the live Express
(<ROKU_DEV_IP>) at t=721 s during the v0.25.43 witness:

```
[aquarium] fish art: over budget  50163KiB, retiring hawaiian_sergeant
[aquarium] stats t=721s fps=30.5 phase=day fish=9 bubbles=26 nightfish=2 flips=259 pitched=6
```

50,163 KiB absolute against the 40 MiB law = **~10.1 MiB over on an ordinary
daytime run**, so the graceful-eviction branch is no longer a stress path — it is
the normal state, and it removes a catalog species from the screen. The mechanism
is sound (named, one per activation, floor 4 respected, no `no bitmap memory`
lines, fps 30.5); what changed underneath it is the fleet: the catalog is 24
species + cleaner with turn art fully charged since the 2026-11-24 omission fix,
so the working set grew past the budget the law was sized for.

Options on the table (human's call — V-30): cap the on-device fleet honestly,
re-encode the largest sheets to cut bytes (trades against the v0.25.43 edge
fidelity), raise the budget (needs the ROKU-03 soak to say the Express can take
it), or accept the eviction and state N-1 on the legend. Regression coverage
already exists (`artDrops` in `pilot/watch_console.py`); what is missing is a
gate that FAILS when a catalog species is absent from the live set.

### Resolution executed on `main` (2026-11-29 – 2026-12-01, staged in v0.25.45)

- **V-30 signed 2026-11-29 (`f07a9c8`, `APPROVALS` row 36):** "cut art bytes to fit" —
  the 40 MiB Express budget law stands (no per-device tiers). `species_eviction_gate_selftest.py`
  is wired into `check_all.py`.
- **V-36 signed & implemented 2026-11-29 (`4be5589`, compile fix `682bd39`, `APPROVALS`
  row 42):** `activateSpecies` now multi-retires oldest-first until fish art is ≤
  `artRetireTargetBytes()` (37 MiB; floor 4 and 40 MiB trigger unchanged). Proven by
  `tools/sim/v36_multiretire_law.py` (soak peak 54,792 → 36,528 KiB in 4 retirements).
- **V-38 signed & promoted 2026-11-30 / 2026-12-01 (`1e5f19a`, `bdfdf69`, `APPROVALS`
  row 44):** lossless F12 12-cell swim-sheet diet promoted across all 24 catalog
  species (`fishFrames()` 24 → 12; 48/48 promoted sheets re-verified byte-exact
  `cell k == pre-promotion cell 2k` in `5559260`; `frames_law_selftest.py` and
  `test_bake_contract.py` wired into `check_all.py`). Loaded fleet art drops
  71.30 → 41.38 MiB (swim art 59.82 → 29.93 MiB; ~26.4 MiB at modal 16-set roster).
  Optional `W0.87` combo re-shrink stays a separate future verdict if build-45 hardware
  soak still requires margin.
- **Current state:** packaged in `v0.25.45` (`dist/aquarium.zip` md5 `5ed73bc5…`,
  13,521,834 B, `check_all --full` 34/0 on `9af887b`). **2026-12-09 state: the soak lane
  moved to the living-room Roku (`.158`)** — v0.25.47 on device, digests #1-#6 clean
  (fishArtKiB plateau 40,173 of 40,960, 0 evictions, fps med ~30.5; the README P0 row
  carries the full digest chain); the tree is v0.25.48 behind the deploy word. The
  `.244` developer-mode clause stays retired (`APPROVALS` row 49, retired 2026-12-05).


## ROKU-06 — Structured review hub & depth-bucket water tinting

**Priority/status:** M5 / **Done (2026-11-25)** — half-1 (structured review hub +
`PROSE_LEFTOVER` guard) shipped 2026-11-24 (`029c630`) and was hardened with
`hub-evidence` (`ad8110b`, 2026-11-30); half-2 (`depthBuckets` water-extinction
tinting) was signed off (`VERIFY-15` "TINT OK", `APPROVALS` row 23) and deployed +
witnessed in **v0.25.39** (`VERIFY-14`, 2026-11-25, `APPROVALS` row 22).

### Goal

Eliminate fragile prose-scraping in the human review hub and apply realistic
water-extinction tinting across BrightScript depth buckets.

### Current evidence

- [`tools/review_page.py`](../../tools/review_page.py) (633 lines, 91 KB)
  extracts pending verdicts by regex-scanning freeform Markdown in `BOARD.md`,
  `CURRENT-STATE.md`, and `docs/stories/*.md` for 22 English phrases (`"human
  verdict pending"`, `"awaits the human word"`, etc.) and `rglob`-searching 6
  directories for image tokens. Any wording change silently drops items from the
  review page.
- In [`source/fish_catalog.brs`](../../source/fish_catalog.brs), `depthBuckets()`
  hardcodes `tint: &HFFFFFFFF` identically for `near`, `mid`, and `far` depth
  tiers, providing no distance-based water-color attenuation.

### Implementation shape

- Drive `review_page.py` from structured data (`APPROVALS.md` table / a
  JSON/YAML card registry) with explicit evidence paths instead of phrase-matching
  prose.
- Calibrate and apply subtle water-color tint modulation to `mid` and `far`
  entries in `depthBuckets()` (preserving day/twilight/night coherence in
  `environment.brs`) and verify via simulator/device capture that far fish sit
  in water depth without losing silhouette readability.

### Dependencies

- [ROKU-01](#roku-01--mandatory-compilepackageart-preflight-and-safe-deployment),
  [REEF-04](reef-and-water.md#reef-04--sand-caustics-shafts-shadows-bubbles-and-marine-snow).

### Regression coverage

- `review_page.py` produces deterministic output with zero missing evidence
  links on all open `APPROVALS.md` rows.
- `check_all.py --deploy` passes and hardware/simulator A/B confirms no
  day/night tint regression.

### Acceptance

Review hub cards cannot silently vanish due to prose edits, and far-bucket fish
exhibit subtle, measured water-depth attenuation matching the reef's haze curve.

### Half-2 shipped to review (2026-11-24)

- `depthBuckets()` now carries `mid: &HECF6FFFF` / `far: &HD9ECFFFF`; `near`
  stays identity (its build path skips `bk.tint` outright, `source/main.brs:227`).
  Values are a **brightness-preserving** blend toward the measured noon mid-water
  colour `&H0B5FB0FF` (`source/environment.brs:251`) at 8% / 16%, i.e. hue only:
  `coolDim`'s `lf` and the night cast are applied to all three buckets alike, so
  the depth offset is phase-invariant by construction and cannot double-crush red
  at night (measured: far-red output at night = 54.5% of near-red at day, above
  the 45% readability floor).
- Zero per-frame cost confirmed by reading the draw loop: `coolDim(bk.tint, lf)`
  is evaluated in `artJobStep`/`scaledSheet` (`main.brs:244`, `:129-140`) when a
  set is baked, and `artMaintenance` (`main.brs:419-442`) rebuilds sets on light
  bucket change - `runAquarium` only does `SetRegion`/`MoveTo` + `DrawAll`.
- Instruments (`tools/webgl/shots/ROKU06/`): `ROKU06-TINT-PREDICTED.png` (exact
  shader arithmetic on the real shipped sheet pixels, day + night, near as control)
  and `ROKU06-TINT-CONTEXT.png` (full-tank sim render + population-level measured
  chroma shift, with an open-water control showing the backdrop did not move).
  A matched simulator A/B is **not** possible and is deliberately not claimed:
  spawns are unseeded, so two runs are never the same two fish.
- Status: **DONE / CLOSED (2026-11-25).** `VERIFY-15` signed 2026-11-25 ("Pass on
  VERIFY-15 on my end" — TINT OK as tuned, `APPROVALS` row 23); bundled into
  **v0.25.39** (`ad2395ef…`, `VERIFY-14` signed + deployed + witnessed 2026-11-25,
  `APPROVALS` row 22). Half-1 hub evidence resolution was subsequently hardened
  with `tools/review_page_selftest.py` (`ad8110b`, wired into `check_all.py` as
  `hub-evidence`).
