# Aquarium: agent handoff

This is everything a new agent (or developer) needs to pick up the Roku
Aquarium screensaver. It was written at the end of the Nov 2, 2026 session,
v0.17.0 plus this docs PR. The story of how the project got here is in
[DEVLOG.md](DEVLOG.md). Architecture details and BrightScript gotchas are in
[DEVNOTES.md](DEVNOTES.md), and the plan is in [ROADMAP.md](ROADMAP.md).

> **The repo is the source of truth.** The dev box used in this session
> (`/workspace/...`) and its agent store may not be reachable by you.
> Everything needed to rebuild the app and regenerate its art is committed:
> scripts, generated source images, prompts and reference attribution.

---

## 1. What this is

An open aquarium **screensaver for Roku**, replacing Roku's retiring "Aquatic Life"
(SereneScreen Marine Aquarium) screensaver, which goes away on Dec 1, 2026.

It shows a **Hawaiian reef**:
- **Fish:** 11 photo-real reef species in near/mid/far depth layers.
- **Reef:** pre-rendered rock and coral, rooted photo limu, and animated caustics.
- **Light:** a day/night cycle that follows the real sunrise and sunset.
- **Behaviors:** schooling, predator/prey dashes, a camouflage octopus, a
  cleaning station, grazing and plankton picking, territory chase-offs and
  hiding.
- **Rare visitors:** a turtle, an eagle ray and a whitetip shark.

It is all one BrightScript file on the classic 2D API (`roScreen` +
`roCompositor`).

- **Owner and art director:** Joshua Hicks (GitHub `jbhicks`).
- **Repo:** https://github.com/jbhicks/roku-aquarium
- **Target device:** "Melly's Roku", a **Roku Streaming Stick Plus 3830R** on
  **Roku OS 15.3.4**, plugged into an **LG TV** and USB-powered by the TV. It is
  the slowest Roku in the house, so it sets the performance bar.

## 2. Joshua's preferences (read before changing anything visual)

**Art direction: "snorkeling in Hawaii."**
- Color comes from the **fish, coral and plants**, not glow. Neon halos and
  orbs were tried in v0.5.0 and **rejected**. Don't bring back glow effects.
- **Realism over stylization.** He called procedural fish "Atari-looking" and
  procedural rock "AI generated". Photo-real generated art (from Wikimedia
  references) is the accepted bar.
- **Fish come and go freely.** They enter off one edge and leave off the other.
  **No turning around at the screen edges** and no horizontal wall steering.
- **Fish are smallish:** about 6–12 % of screen width at 720p (75–150 px).
  Large animals are reserved for the rare visitors.
- **Palette:** deeper blues and purples in general; "too hot pink" was the
  complaint. **The sunset look is OK as is ("that's OK for sunset")**, so
  don't retune it without asking.
- Phases track the **real sun** for the site in the manifest (Phoenix by default).
- **Octopus polish is parked** (his call). Don't spend time on it unless asked.
- He wants Aquarium to be **selectable as the system screensaver**
  (`screensaver_private=0`, since v0.12.1).

**How he likes to work:**
- **Progress pictures in chat** for every feature: before/after comparisons,
  lineups, short GIFs, and a daytime snapshot named `vX.Y.Z-day.png`.
- **One feature per PR, stacked:** each new branch is based on the previous
  feature branch, and each PR targets that branch.
- **Never push to `main`. No merges, no force pushes, nothing destructive,
  without asking first.** Normal `git push` of feature branches is fine.
- **Install every build on Melly's Roku and launch it**, then report the
  device fps from the debug console (§7). In this session the parent agent
  did the installs; follow whatever split your session uses.
- Report short and factual, with numbers: fps, KiB, zip size.

## 3. PR stack state (as of this handoff)

All PRs are **OPEN** and **none are merged**. Each PR's base is the branch
before it.

| PR | Branch | Base | Version | Headline |
|---|---|---|---|---|
| #1 | `fix/bitmap-pooling` | `main` | v0.4.1 | Bitmap pool, less churn, stats line |
| #2 | `perf/speed-pass` | #1 | v0.4.2 | 720p, baked seaweed, opaque bg blit |
| #3 | `feat/glow` | #2 | v0.5.0 | Neon glow (later removed), thin-tank fix |
| #4 | `feat/day-night` | #3 | v0.6.0–v0.6.1 | Day/night; halos removed. **PR body is stale** (it describes halo intensity; v0.6.1 removed the halos) |
| #5 | `feat/realistic-fish` | #4 | v0.7.0 | Pre-rendered fish sprites |
| #6 | `feat/reef-scenery` | #5 | v0.8.0–v0.8.2 | Reef scenery (the body only covers v0.8.0) |
| #7 | `feat/fish-realism` | #6 | v0.9.0 | Procedural fish realism pass |
| #8 | `feat/photo-fish` | #7 | v0.10.0 | Photo-real fish |
| #9 | `feat/plant-polish` | #8 | v0.11.0 | Photo-real plants |
| #10 | `feat/caustics` | #9 | v0.12.0–v0.12.1 | Caustics; public screensaver |
| #11 | `feat/behaviors` | #10 | v0.13.0 | Trait system, predator/prey |
| #12 | `feat/octopus` | #11 | v0.14.0 | Camouflage octopus, half-res far reef |
| #13 | `feat/cleaning` | #12 | v0.15.0 | Cleaning station, feeding |
| #14 | `feat/territory` | #13 | v0.16.0 | Territory/hiding, real sun, deeper palette |
| #15 | `feat/visitors` | #14 | v0.17.0 | Rare visitors |
| (this) | `docs/devlog` | #15 | docs only | DEVLOG, HANDOFF, references and prompts |

**Watch out for `main`.** `origin/main` is at `d8c396c` "Bitmap pooling to
stop device reboots (v0.4.1)". That is a *different* v0.4.1 commit, made at
12:17 PM, from the one on the PR #1 branch (`4cac6c0`, 12:22 PM). Both branch
off `6e1db8f` (v0.4.0). **Merging #1 into main will conflict** in
`source/main.brs` (checked with `git merge-tree`). The PR stack is the line
that was developed and tested, so resolve the conflict in favor of
`fix/bitmap-pooling`.

**Recommended merge plan (needs Joshua's OK before you start):**
1. Merge **#1 → main** with a merge commit, resolving the `main.brs` conflict
   by taking the PR side.
2. Merge **#2, #3, … #15, then the docs PR, in order**, with merge commits.
   - **Do not squash or rebase-merge.** That rewrites the commits the next PR
     is stacked on and causes spurious conflicts.
   - After each merge, retarget the next PR to `main`. GitHub does this
     automatically if the merged branch is deleted.
3. Alternative: one merge of `docs/devlog` (which contains every commit) into
   `main`, closing #1–#15 as included. This is faster, but it loses the
   per-feature merge history.

Tag `v0.17.0` on main afterwards if wanted.

## 4. Repo layout

```
manifest                      channel manifest (see below)
source/main.brs               the entire app (~3,700 lines)
images/fish/                  <species>_r.png + pre-flipped _l.png, 6-frame swim sheets (12 species incl. cleaner)
images/scenery/               reef layers, sway sheets, caustics, manifest.json (positions, z, night tints)
images/octopus/               camo_A/B, rest/move L/R sheets, manifest.json
images/visitors/              turtle / eagle_ray / whitetip _r/_l (palette PNGs)
images/icon_*, splash_*       generated by tools/make_images.py
tools/package.py              builds dist/aquarium.zip (manifest at zip root)
tools/make_images.py          icons/splash (pure stdlib)
tools/fish-render/            offline PROCEDURAL fish renderer (v0.7–v0.9; superseded for shipped fish but kept)
tools/fish-render/scenery/    offline reef renderer (build_scene.py, rocks.py, plants_photo.py, caustics.py, half_layers.py ...)
tools/fish-photo/             PHOTO pipeline: cutout.py, swim.py, cut_all.sh, cut_plants.sh, src/, plants/, octopus/, visitors/
                              PROMPTS.md (generation prompts) and REFERENCES.md (Commons refs + licenses)
tools/sim/                    simulator demo/capture helpers (mk*.sh variants, multisnap*.py, mkdemo.py, finddash.py)
docs/                         DEVLOG.md, HANDOFF.md, DEVNOTES.md, ROADMAP.md, devlog/ images
bsconfig.json                 brighterscript lint config
```

### manifest keys that matter

| Key | Value | Notes |
|---|---|---|
| `major_version` / `minor_version` / `build_version` | 0 / 17 / 0 | Bump `minor_version` per feature; the in-app version string is in `main.brs` too (grep `v0.17.0`) |
| `ui_resolutions` | `hd,fhd` | The app renders 1280×720 regardless and the Roku scales |
| `screensaver_title` | Aquarium | |
| `screensaver_private` | `0` | **Must stay 0**, or Aquarium won't appear under Settings → Theme → Screensavers |
| `supports_input_launch` | 1 | |
| `aquarium_lat` / `aquarium_lon` | `33.45` / `-112.07` | Site for sun times (Phoenix). Read via `roAppInfo.GetValue` in `siteLocation()` |

### source/main.brs map (approximate line numbers at v0.17.0)

| Line | Section | Key functions |
|---|---|---|
| ~15 | color helpers | `rgb()` (bit shifts; never multiply, it overflows) |
| ~45 | drawing helpers | clamped rect/line helpers |
| ~66 | fish sprites | `depthBuckets()` ~101 (near/mid/far: scale, tint, z 30/22/9), `fishCatalog()` ~127 (all species traits), `maxLiveSpecies()` ~156 (5) |
| ~164 | tuning | spawn delays, caps |
| ~181 | art sets | `artJobStep()` ~240 (staged per-frame builds: scaled + tinted NEW bitmaps), `addSpecies()` ~375 |
| ~462 | marine snow / bioluminescence | |
| ~630 | spawning | `spawnFish()` ~664 |
| ~834 | behavior (v0.13) | `behaviorPass()` ~849, `steerFish()` ~937 |
| ~1049 | reef scenery | `coolDim()` ~1095, `sceneTint()` ~1109, `initScenery()` ~1158 |
| ~1370 | caustics | `initCaustics()` ~1381 |
| ~1466 | day/night | `dayCycleDebug()` ~1478 (`forceHour`, `hoursPerSecond`; defaults -1/0 = real clock), sun math (`siteLocation`, `dayOfYear`, `sunTimes`, `todaySun`), `sunKeyframes()` ~1549, `dayKeyframes()` ~1575 (palette values), `renderBgBand()` ~1701, `dayTick()` ~1725, `dayMaintenance()` ~1752 |
| ~1784 | cleaning + feeding (v0.15) | `feedingThink()` ~1937, `updateCleaner()` ~2153 |
| ~2356 | territory + hiding (v0.16) | `territoryZones`, `hideSpots`, `territoryThink()` ~2398, `hideNear`, `guardSteer` |
| ~2592 | rare visitors (v0.17) | `visitorCatalog`, `visitDelay`, `fishCap`, `liveCap`, `startVisit`, `updateVisitor()` ~2719, `endVisit`, `visitorPass` |
| ~2894 | octopus (v0.14) | `octoDraw` ~2990, `updateOctopus()` ~3015, `octoScare()` ~3205 |
| ~3252 | diagnostics | `logDiagnostics()` ~3254 (the stats line) |
| ~3364 | main | `runAquarium()` ~3366: init, message loop, frame pacing (`sleep(30 - frameMs)`, so the cap is about 33 fps) |

**Frame order** in the loop:
1. day tick and maintenance (one re-skin step per frame);
2. spawn, behavior, territory and visitor passes;
3. fish/cleaner/food/visitor/octopus updates;
4. opaque background blit;
5. `compositor.DrawAll()`;
6. octopus drawn directly;
7. `SwapBuffers`.

**z order (compositor):**

| z | Layer |
|---|---|
| caustics 6 | under the mid reef |
| 7 | back limu |
| 8–13 | far fish (hiding fish 13) |
| 14 | cleaner asleep |
| 15 | mid reef |
| 16 | caustics over the mid reef |
| 17 | sea grass |
| 19 | cleaner |
| 21–34 | mid/near fish (mid visitor 21) |
| 35 | near visitor |
| 36/37 | fg left/right |
| 38 | anemone / large limu |
| 40 | bubbles |

### The stats line (debug console, every 60 s)

`[aquarium] stats` followed by key=value pairs:

| Group | Fields |
|---|---|
| Frame and light | `t fps phase hour light glow bgRenders` |
| Population and behavior | `fish bubbles dashes dashing scared flips sprites draws` |
| Fish art | `live artSets fishArtKiB peakKiB artBuilds artDrops fishBitmapsCreated mirror` |
| Scenery | `sceneKiB sceneBuilds` |
| Territory, cleaning, feeding | `guards chaseOffs hidings cleans grazes picks foodClouds food cleanerKiB` |
| Octopus | `octo octoKiB octoPeakKiB reveals peeks crawls jets` |
| Visitors | `visit visits visitorKiB visitPeakKiB liveCap` |
| Totals | `artTotalKiB totalPeakKiB spawns` |
| Memory | `memLevel memLimitPct availKiB gcCount gcOrphaned` |
| Device | `ui display model` |

The start line prints the version, the screen size and the sun times
(sunrise and sunset for today at the manifest site).

## 5. Hard rules for Roku code (each one cost real debugging)

1. **Never modify a bitmap after it has been drawn** (Roku OS 16). Re-tints,
   scales and night copies go into **new** bitmaps (`modulatedCopy`,
   `scaledSheet`, `artJobStep`). Swap the new one in and release the old one.
   Spread the work over frames.
2. **roScreen cannot mirror.** Ship pre-flipped `_l` sheets. Load-time
   mirroring doubles peak memory.
3. **Alpha only.** No blend modes or shaders. Bake glow, haze and tints offline
   or once at startup.
4. **Texture memory is w × h × 4 bytes**, regardless of PNG size. Budget the
   decoded size, not the zip.
5. **No per-frame allocation** in the hot loop. Reuse AAs, and rebuild strings
   only when they change.
6. BrightScript identifiers are **case-insensitive**: a local `w` overwrites `W`.
7. `roDateTime.ToLocalTime()` takes **no arguments**. Build colors with **bit
   shifts**.
8. Keep the zip **≤ 3.5 MB**. Quantize big PNGs with libimagequant when needed.

## 6. Build, lint, simulate

On the dev box, Node 22 was at `/workspace/node22`. brs-node 2.6.2 needs
Node ≥ 22.

```bash
export PATH=/workspace/node22/bin:$PATH      # or any Node >= 22
npx -p brighterscript bsc --project bsconfig.json   # lint; must be clean
python3 tools/package.py                     # -> dist/aquarium.zip (check size <= 3.5 MB)
npx brs-node dist/aquarium.zip -a 100        # headless run, ASCII screen; prints the stats line
```

**Simulator caveats:**
- **brs-node over-brightens low-alpha layers.** It composites the sprite canvas
  once per z level, so translucent low-z sprites (caustics, haze) look several
  times too strong. Judge those from the offline Python previews, never from
  sim snapshots.
- Sim fps tracks **fish count and box load**. 29–33 by day is normal. The
  device was the arbiter: every device-checked build from v0.8.0 to v0.16.0
  held 33.

**Simulator variants and captures** (`tools/sim/`, see its README):
- `mkvariant.sh name forceHour hoursPerSecond [diagSec]` builds a patched copy
  (fixed hour, fast clock, frequent stats) as `var_<name>.zip`. It was kept in
  `/workspace/aq-tools` on the box and is now also committed as
  `tools/sim/mkvariant.sh`. Edit the paths at the top for your machine.
- Feature demo variants:
  - `mkclean.sh` (cleaning)
  - `mkocto.sh` (octopus)
  - `mkterr.sh` (territory)
  - `mkvisit.sh` (visitors)
  - `mkold.sh` (old-branch comparison)
- Snapshots:
  - `snap.py zip out.png seconds` takes a single snapshot.
  - `multisnap2.py zip outdir start n step` takes a series and keeps the
    `print` log next to the `[snap N]` markers.
- Practical gotchas:
  - don't `pkill -f` broad patterns;
  - don't delete an output directory while a capture is still running.

## 7. Deploying to Melly's Roku (no secrets here)

**Network facts** (Joshua's home LAN):
- Melly's Roku is at **192.168.1.158**, with **developer mode enabled**.
- The other Rokus in DEVNOTES' inventory are not in dev mode.
- Dev web user: `rokudev`.
- **The dev password is never written anywhere in the repo.** In this session
  it lived in the box environment variable **`ROKU_DEV_PASSWORD`**. Pass it via
  the environment, **never echo it, never commit it**. If you don't have it,
  ask Joshua.
- ECP (port 8060) is in **Limited** mode on this LAN:
  - `/launch/dev` and `/query/active-app` work;
  - `/query/apps` and **all `/keypress/*` are blocked**.

  So selecting Aquarium as the system screensaver must be done with the remote
  (Settings → Theme → Screensavers → Aquarium).
- **Debug console: `telnet 192.168.1.158 8085`.** It accepts **only one
  client**. If something else holds it, you can't read the stats.
  - At the v0.17.0 install (~7:47 PM) a `python.exe` on josh-desktop, started
    at 7:28 PM and not part of our tooling, was holding it, so v0.17.0 device
    fps is **unverified**.
  - Free the port first: close that client, or relaunch the channel.

**Where deploys run from.** The dev box cannot reach the LAN. Deploys run on
Joshua's Windows PC **josh-desktop**, which is reachable as a registered
machine. Steps:
1. Build `dist/aquarium.zip` on the box.
2. Copy it to josh-desktop.
   - Box-to-PC copies may land in `C:\Users\joshu\`.
   - Move the file into `%TEMP%\roku-deploy\` (the working folder).
3. Install with Windows' `curl.exe` (digest auth), the password coming from
   the environment:
   ```powershell
   cd $env:TEMP\roku-deploy
   curl.exe -s --digest -u "rokudev:$env:ROKU_DEV_PASSWORD" `
     -F "mysubmit=Install" -F "archive=@aquarium.zip" `
     http://192.168.1.158/plugin_install
   ```
   A success page contains "Install Success" (or "Identical to previous
   version" if nothing changed).
4. Launch and verify:
   ```powershell
   curl.exe -s -X POST http://192.168.1.158:8060/launch/dev
   curl.exe -s http://192.168.1.158:8060/query/active-app   # expect the dev app "Aquarium"
   ```
5. Read fps: connect to port 8085 (for example with a small PowerShell
   `TcpClient` reader that logs to a file) and wait for the 60 s
   `[aquarium] stats` line.
6. Report `fps`, `memLevel`, `availKiB`, `artTotalKiB` and `totalPeakKiB`.

**Watcher.** `%TEMP%\roku-deploy\roku-watch.ps1` on josh-desktop has been
running since about 2:30 PM on Nov 2.
- It polls ECP every 30 s and appends to `roku-watch.csv` (time, active app,
  and so on).
- It also captured the console to `console-log.txt` until the Roku restart at
  5:22 PM.
- That log is how the "TV turns off" problem was traced to the Roku's own
  **Black** system screensaver (DEVLOG §12).
- The script lives only on josh-desktop. It is not in the repo.

**Device history worth knowing:**
- v0.3.x hard-rebooted about 15 minutes in. The v0.4.1 pooling and churn
  reduction are the mitigation, and later builds ran well past 15 minutes.
- There was an unexplained restart at about 1:56 PM.
- If the TV turns off:
  - check the **LG TV power settings** (auto power off, eco timers);
  - check that the **TV's USB port** keeps powering the stick when idle;
  - check that the Roku's **system screensaver is Aquarium, not "Black"**.

## 8. Budgets and current numbers (v0.17.0)

| Metric | Budget | Current |
|---|---|---|
| fps on Melly's Roku | 33 (the cap) | 33 through v0.16.0; **v0.17.0 unverified** |
| fps in brs-node | — | 29–33 by day (with visitors), 33 at night |
| zip | ≤ 3.5 MB | **3,401,594 B** |
| live species | 5 (4 during a visit) | |
| fish cap | 16 (13 during a visit) | |
| scenery decoded | — | 5290 KiB day / 4830 KiB night |
| octopus | — | 47 KiB idle / 329 KiB peak |
| cleaner | — | 82 KiB |
| visitor decoded (one direction) | — | turtle 1188, ray 1208 near / 694 mid, shark 984 / 567 KiB; transient up to ~1.9 MiB |
| art total (sim) | keep near or under ~9.5 MiB | 8859 KiB before a visit; 9008 / 8455 / 8744 during turtle / ray / shark; peak 9709 KiB |
| draws per frame | — | ~60–90 |

The memory ceiling on the stick was never measured exactly. `memLevel` stayed
normal on every device-checked build. **Treat today's totals as the ceiling.**
Pay for any new art by trimming something else, as the octopus and the
visitors did.

## 9. Asset pipelines

**Photo fish** (`tools/fish-photo/`, README):
1. Generate a side profile on a key color using Commons references
   (`PROMPTS.md`, `REFERENCES.md`), into `src/<sp>.jpg`.
2. `cut_all.sh` (`cutout.py`) produces `cut/`.
3. `swim.py --out ../../images/fish <sp>` warps it into the 6-frame sheet. It
   writes `_r` and `_l`, at the frame size in `FRAME`, with the warp style in
   `SPECIES`.

Needs numpy, scipy and Pillow.

**Plants:** `cut_plants.sh` keys the plants into `plants/cut`. Then
`tools/fish-render/scenery/build_scene.py` (with `plants_photo.py`) bakes
them and writes `scenery/out/`. Copy that to `images/scenery/`.

**Scenery:** `tools/fish-render/scenery/build_scene.py` takes about 80 s, then
`half_layers.py` puts `bg_reef` at half resolution. **If `fg_right` or the
octopus homes change, re-run `tools/fish-photo/octopus/octopus.py`**, because
the camo images are baked from the rock pixels.

**Caustics:** `tools/fish-render/scenery/caustics.py`.

**Octopus:** `tools/fish-photo/octopus/` (README).

**Visitors:** `tools/fish-photo/visitors/` (README).
- `visitors.py` animates the turtle and ray; `swim.py whitetip` animates the
  shark.
- Quantize with libimagequant (`pip install imagequant`, quality 70–95) into
  `images/visitors/`.

**Procedural fish renderer** (`tools/fish-render/`) is kept for reference only.
It is not used for the shipped fish.

**Python:** the box venv was `/workspace/fish-render/.venv`, with numpy,
scipy, Pillow and imagequant. `tools/fish-render/requirements.txt` covers the
base set.

**Box-only material** (may be unavailable to you; nothing here is required to
build):
- `/workspace/fish-photo/**/refs/` holds the downloaded Commons references.
  They can be re-downloaded from `REFERENCES.md`.
- `/workspace/fish-photo/preview/` and `/workspace/fish-render/preview/` hold
  the comparison images and GIFs. The curated ones are in `docs/devlog/`.
- `/workspace/snaps/` holds the per-version simulator snapshots.
- `/workspace/aq-tools/` holds the sim variants and logs.
- The agent store has `*-backup/` folders per version (bundles, zips, GIFs,
  PR texts), including `visitors-backup/refs/`.

## 10. Known weaknesses / backlog (collected from all PRs)

**Device and verification:**
- v0.17.0 device fps is not yet read. Do this first: free port 8085, then
  read the stats line.
- v0.4.1–v0.7.0 device fps were never recorded.
- The reboot fix (v0.4.1) was never formally A/B tested. It was only
  observed indirectly through long runs.

**Visitors:**
- Only three species.
- The turtle's flipper stroke is cut from one photo, so the far flipper is
  simplified.
- The memory peak during the mid-depth scale or night tint is up to about
  1.9 MiB.
- During a visit, one species is retired, so variety drops for a few minutes.

**Octopus** (parked):
- The walk pose looks a bit "CG".
- The crawl wave is subtle.
- The two homes are only about 90 px apart.
- No ink or color flashes.
- It is drawn above the bubbles on its small patch.

**Cleaning and feeding:**
- Grazing has no head tilt.
- Some graze spots are partly hidden.
- The cleaner is tiny (47 px).
- There is only one station.
- The parrotfish puff is subtle on the light sand.
- There are no night food specks.

**Territory and hiding:**
- Only the humuhumu and Achilles tang guard.
- Only the anthias hide.
- The zones are fixed.

**Scenery:**
- The procedural rock improved only moderately at full screen.
- The caustics were retuned once after the "ombre" feedback.
- Judge caustics on the TV, not in the simulator.

**Fish:**
- Every species has one pose (one generated still per species, warped).
- No turning animation: facing flips with 0.45 s hysteresis.

**Docs:**
- PR #4's body is stale (halos).
- PR #6's body only describes v0.8.0.

**Housekeeping:**
- `main` has a divergent v0.4.1 commit (§3).
- `tools/fish-photo/visitors/out/` (about 1.3 MB of truecolor intermediates)
  is committed. It could be gitignored and regenerated.

## 11. Next steps, in order

1. **Verify v0.17.0 on the device:** fps 33, memLevel normal, and at least one
   visit seen (`visits=` > 0) over a run of 20 minutes or more. Visits start
   4–8 minutes in.
2. **Phase 7, last part: bottom dwellers and night behavior** (ROADMAP Phase 7):
   - a **moray eel** peeking from a crevice;
   - a **menpachi** (squirrelfish) night pool: red-eyed fish that come out at
     night;
   - a **sea cucumber** or **hermit crab** crawling on the sand.

   Same playbook:
   - generate from Commons refs and key;
   - animate offline;
   - lazy-load the art;
   - pay for memory;
   - progress pictures;
   - stacked PR v0.18.0 on `docs/devlog` (or on `feat/visitors` if this docs
     PR is merged first).
3. **Phase 8: creature variety** (ROADMAP): eels, cuttlefish, seahorses, a
   baitfish ball, shrimp, hermit crabs, sea cucumbers and starfish.
4. **Phase 9: easter eggs** (Joshua's list):
   - a hook with bait;
   - a rainbow-haired mermaid;
   - a scuba diver with a photo flash;
   - a treasure chest;
   - a message in a bottle;
   - a humpback in the distance;
   - spinner dolphins;
   - a rubber duck or flip-flop;
   - a puffer inflating;
   - seasonal touches;
   - a birthday visitor;
   - a golden fish.
5. **Octopus polish**, only if Joshua un-parks it.
6. With Joshua's approval: merge the stack (§3).

## 12. Checklist for every new feature

1. Branch from the top of the stack: `git checkout -b feat/<name>`.
2. Implement with the hard rules in §5. Add stats fields for the new
   subsystem.
3. Bump `minor_version` in the manifest and the version string in `main.brs`.
4. Lint clean. Package and check the zip is ≤ 3.5 MB. Run day and night sim
   runs and note fps and KiB.
5. Make progress pictures: an offline preview or GIF, a lineup if there's new
   art, and `vX.Y.Z-day.png`.
6. Update ROADMAP: check the item off and add a status line.
7. Commit and run `git push -u origin feat/<name>` (a normal push).
8. Open the PR **with base = the previous feature branch**. The body covers
   what changed, the numbers, the checks and the known weaknesses.
9. Install on Melly's Roku, launch it, and read the device fps.
10. **Scan for secrets before every push.** `git diff <base>... | grep` for
    the password value (compare it from the environment without printing it)
    and for token patterns (`ghp_`, `github_pat_`, `xox`, `sk-`).
