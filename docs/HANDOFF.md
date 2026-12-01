# Aquarium: agent handoff

> **Historical document (v0.17.0 era, 2026-11-02).** For current architecture,
> build commands, deployed build state, and active stories, start with
> [`README.md`](../README.md), [`docs/CURRENT-STATE.md`](CURRENT-STATE.md), and
> [`docs/stories/README.md`](stories/README.md). Section 11 below records the
> transition into the WebGL 3D studio; earlier sections are preserved for history.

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
- **Behaviors:** schooling, predator/prey dashes, a cleaning station, grazing
  and plankton picking, territory chase-offs and hiding. (The camouflage
  octopus and the shark were removed in v0.18.0.)
- **Rare visitors:** a turtle or an eagle ray.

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

## 3. PR stack state (merged 2026-11-02)

The whole stack is **MERGED into `main`** (regular merge commits, no squash,
no rebase), in order #1 → #16, on 2026-11-02 with Joshua's go-ahead.
`main` now carries v0.17.0 plus these docs.

| PR | Branch | Version | Headline |
|---|---|---|---|
| #1 | `fix/bitmap-pooling` | v0.4.1 | Bitmap pool, less churn, stats line |
| #2 | `perf/speed-pass` | v0.4.2 | 720p, baked seaweed, opaque bg blit |
| #3 | `feat/glow` | v0.5.0 | Neon glow (later removed), thin-tank fix |
| #4 | `feat/day-night` | v0.6.0–v0.6.1 | Day/night; halos removed (PR body is stale on halos) |
| #5 | `feat/realistic-fish` | v0.7.0 | Pre-rendered fish sprites |
| #6 | `feat/reef-scenery` | v0.8.0–v0.8.2 | Reef scenery |
| #7 | `feat/fish-realism` | v0.9.0 | Procedural fish realism pass |
| #8 | `feat/photo-fish` | v0.10.0 | Photo-real fish |
| #9 | `feat/plant-polish` | v0.11.0 | Photo-real plants |
| #10 | `feat/caustics` | v0.12.0–v0.12.1 | Caustics; public screensaver |
| #11 | `feat/behaviors` | v0.13.0 | Trait system, predator/prey |
| #12 | `feat/octopus` | v0.14.0 | Camouflage octopus, half-res far reef |
| #13 | `feat/cleaning` | v0.15.0 | Cleaning station, feeding |
| #14 | `feat/territory` | v0.16.0 | Territory/hiding, real sun, deeper palette |
| #15 | `feat/visitors` | v0.17.0 | Rare visitors |
| #16 | `docs/devlog` | docs only | DEVLOG, HANDOFF, references and prompts |

**The v0.4.1 conflict.** `main` had its own v0.4.1 commit `d8c396c`
("Bitmap pooling to stop device reboots"), independent of PR #1's `4cac6c0`.
It was resolved by merging `main` into `fix/bitmap-pooling` (merge commit
`3dbaadc`) and keeping the PR side in full: the stack is the line that was
developed and device-tested, `d8c396c`'s 60 s heartbeat is superseded by the
`[aquarium]` stats line, and its ROADMAP notes by later docs. `d8c396c` stays
in `main`'s history; nothing was force-pushed or rewritten. The merged tree
of `main` is identical to the old `docs/devlog` tip (`a1e23d1`).

The old feature branches are still on origin; they can be deleted at will.
New work now branches from `main` (one feature per PR, still stacked if
several are in flight).

## 4. Repo layout

```
manifest                      channel manifest (see below)
source/main.brs               the entire app (~3,700 lines)
images/fish/                  <species>_r.png + pre-flipped _l.png, 6-frame swim sheets (12 species incl. cleaner)
images/scenery/               reef layers, sway sheets, caustics, manifest.json (positions, z, night tints)
images/octopus/               (removed in v0.18.0; the he'e left the tank)
images/visitors/              turtle / eagle_ray _r/_l (palette PNGs; whitetip removed in v0.18.0)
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
| `major_version` / `minor_version` / `build_version` | 0 / 18 / 0 | Bump `minor_version` per feature; the in-app version string is in `main.brs` too (grep `v0.18.0`) |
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
| ~2894 | octopus (v0.14, REMOVED in v0.18) | the octo* functions remain but nothing calls them: `initOctopus` / `updateOctopus` / `drawOctopus` / `octoScare` call sites were removed; `ctx.octo` stays `invalid` and the stats octo fields go quiet |
| ~3252 | diagnostics | `logDiagnostics()` ~3254 (the stats line) |
| ~3364 | main | `runAquarium()` ~3366: init, message loop, frame pacing (`sleep(30 - frameMs)`, so the cap is about 33 fps) |

**Frame order** in the loop:
1. day tick and maintenance (one re-skin step per frame);
2. spawn, behavior, territory and visitor passes;
3. fish/cleaner/food/visitor updates;
4. opaque background blit;
5. `compositor.DrawAll()`;
6. `SwapBuffers`.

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
| Octopus (v0.14, removed in v0.18) | `octo octoKiB octoPeakKiB reveals peeks crawls jets` (the fields only print while an octopus exists; none do now) |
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
   mirroring doubles peak memory. Convention: **`_r` faces right (nose
   right)**, `_l` is its mirror. The 3D renderer draws nose-left, so the
   sheet makers must save the **mirrored** render as `_r`. Getting this
   backwards shipped a whole fleet of backward-swimming fish (v0.21.1).
3. **Alpha only.** No blend modes or shaders. Bake glow, haze and tints offline
   or once at startup.
4. **Texture memory is w × h × 4 bytes**, regardless of PNG size. Budget the
   decoded size, not the zip.
5. **No per-frame allocation** in the hot loop. Reuse AAs, and rebuild strings
   only when they change.
6. BrightScript identifiers are **case-insensitive**: a local `w` overwrites `W`.
7. `roDateTime.ToLocalTime()` takes **no arguments**. Build colors with **bit
   shifts**.
8. Zip budget **≤ 3.5 MB** - house heuristic for headroom under Roku's
   real rule (cert criterion 3.7: published app ≤ 4 MB; see HANDOFF §8).
   Quantize big PNGs with libimagequant when needed. Long-term this stops
   mattering: the plan is a skinny installer + runtime art download
   (ROADMAP "Baked-art library architecture", DEVLOG §18ae).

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
- ECP (port 8060) mode is a Settings toggle on the stick (System →
  Network → ECP access). As of 2026-11-08 Joshua set it to **Enabled**
  (was Limited; briefly Permissive during the Aquatic Life investigation,
  DEVLOG §18ad) - this unlocks `/query/apps`, `/keypress/*` etc. In
  **Limited** mode only `/launch/dev` and `/query/active-app` work.
  - **Firmware quirk found 2026-11-08:** on 15.3.4, `GET /launch/<id>`
    answers **404** even when authed and in Enabled mode, while
    **`POST /launch/<id>` returns 200 and launches fine** (verified for
    `dev`; GET worked normally earlier the same day - treat POST as the
    reliable form from now on; `probe_launch_diag.py` checks it).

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

   **DHCP moves the Roku.** Melly's Roku is a **Streaming Stick Plus
   3830R**; its last known address was `192.168.1.158`. Use
   `python tools/deploy_roku.py` with no argument: it tries `.158`, then
   scans the /24 for **model-number 3830R** (or a friendly name
   containing "Melly") and deploys to it. Do **not** target the Bedroom
   Roku (`192.168.1.244`, model 3820R2) — it is a different device and
   has developer mode off. `tools/read_device_stats.py [ip]` takes an
   explicit address.

   **If Melly's Roku is missing entirely**, the Roku is USB-powered by
   the LG TV: when the TV is off, the Roku has no power and no network.
   Turn the LG TV/Roku on; the script will find the new DHCP address.

   **Developer mode can be off.** If ECP answers but port 80 is closed,
   check `http://<ip>:8060/query/device-info`: `<developer-enabled>false`
   means the dev installer is disabled, and no remote tool can turn it
   back on. On the Roku press Home x3, Up x2, Right, Left, Right, Left,
   Right, choose "Enable developer mode", accept, and let it reboot. If
   it asks for a new password, update the `roku_dev` / `api` entry in
   Windows Credential Manager. `python tools/deploy_roku.py --wait`
   polls for up to 30 minutes (`--wait=MINUTES` to change that) and
   deploys automatically once the right device accepts installs (it
   rediscovers the IP after the reboot).
   `python tools/deploy_roku.py` exits with code 2 and prints these
   steps when developer mode is off. If neither port 80 (installer) nor
   8085 (debug console) answers anywhere, the Roku is off or off the
   network.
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

## 8. Budgets and current numbers (v0.25.1)

| Metric | Budget | Current |
|---|---|---|
| fps on Melly's Roku | 33 (the cap) | **33.2 at v0.25.1** (FHD, day, device-verified) |
| fps in brs-node | — | 29–33 by day (with visitors), 33 at night |
| zip | ≤ 3.5 MB - **house heuristic, not a platform limit.** Roku's actual
    rule is cert criterion 3.7: published app ≤ 4 MB. The 3.5 number was
    set in the v0.17.0 session (commit `c44ad60`, quantization day) as
    headroom-vs-4MB and repeated ever since; no measurement justifies the
    margin. Store `.pkg` is built from the zip on-device, so verify the
    final pkg size at publish time. Under a runtime art-download strategy
    the zip becomes a skinny installer and this budget stops mattering |
    **3,081,994 B** at v0.25.1 |
| live species | 5 (4 during a visit) | 5 |
| fish cap | 16 (13 during a visit) | 13 on the device |
| sprites | — | 97 at v0.25.1 |
| art total | keep near or under ~9.5 MiB | ~10 MB at v0.25.1 |
| free memory | — | ~480 MB, `memLevel=normal`, `gcOrphaned=0` |
| model | — | 3830X (Streaming Stick Plus 3830R) |
| octopus | — | removed in v0.18.0 (was 47 KiB idle / 329 KiB peak) |
| cleaner | — | 82 KiB |
| visitor decoded (one direction) | — | turtle 1188, ray 1208 near / 694 mid KiB; transient up to ~1.3 MiB |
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
`half_layers.py` puts `bg_reef` at half resolution.

**Caustics:** `tools/fish-render/scenery/caustics.py`.

*(The octopus pipeline `tools/fish-photo/octopus/` remains for reference; the
he'e was removed from the tank in v0.18.0.)*

**Visitors:** `tools/fish-photo/visitors/` (README).
- `visitors.py` animates the turtle and ray. (The shark pipeline entry
  `swim.py whitetip` is kept for reference; the shark was removed from the
  tank in v0.18.0.)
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
- Branches: cleaned 2026-11-08. 17 fully-merged v0.x-era branches were
  deleted from the remote. What remains besides `main` is 7 **fossil**
  branches whose work was deliberately never merged (v0.18.0-era creature
  prototypes - hermit crab, menpachi, moray, baited hook, octopus
  smoothing - and `poc/fish-mesh`, the tang-mesh POC that spawned
  `tools/fish-3d/`). They are kept as drafts; the ideas live on as
  ROADMAP candidates. `main` is the single source of truth - point new
  agents there, starting with this file.
- The divergent v0.4.1 commit on `main` (§3) is history, not a hazard.
- `tools/fish-photo/visitors/out/` (about 1.3 MB of truecolor intermediates)
  is committed. It could be gitignored and regenerated.

## 11. Next steps, in order

Current state (2026-11-08): the Roku product is at **v0.25.1**, device-verified
at 33.2 fps with 13 fish, 5 live species, 97 sprites, ~10 MB art, ~480 MB
free. The platform question is fully settled — and the answer changed
substance at the end of the archaeology arc. The *stick itself* renders
real-time 3D beautifully: Aquatic Life was seen alive on Melly's device,
native, media decoder idle (§18ad). But no door from a **channel** to that
renderer exists or ever will: the channel API exposes no GL (§18q), the
partner NDK is NDA-only, the public IDK died in 2023, and its last
firmware door (≥12.5) was watched shutting on this very stick (§18ab,
§18ac). So the *platform* does 3D; the *channel* cannot — which is exactly
why the product takes the baked-art route (§18ae) and the knowledge lives
in the WebGL branch. For contrast, what the *original* ran on: the REA
toolchain (DEVLOG §18x) produced a Ghidra-12.1.4 headless
index of the original's 7 MB `.scr` (2,253 procedures) confirming the only 3D
API in the original is `Direct3DCreate9` + vtable calls - no second
rasterizer, nothing to port - and the same pass measured the original's real
budget (~15.8K verts / 4.2K tris for the whole aquarium, ~230 verts per
fish). The WebGL branch
(`tools/webgl/`, v0.26.2) runs a living population of six species (the five
Roku-live species + a copperband butterflyfish in place of the moorish idol,
whose procedural loft is a flat photo card) with the same GLB skins and the
same analytic swim wave, a reef built from real coral (ten CC-BY
photogrammetry colony scans, a Poly Haven boulder ridge, an authored coral
kit, 30 CC0 scallop shells, marine snow), GTAO, and a speed-linked
tailbeat. The old VIVID REALITY reef capture was retired: it is 46 chunks
that break into 6,000 disconnected islands, and that shattered cloud is
what made the reef read as eldritch.

The archaeology arc (`tools/revndk/`) **closed 2026-11-08**: the IDK's
whole native surface is documented (Khronos stock + a 7-function input
lib, headers + build recipe in-repo), the 12.5 gate was watched firing on
the stick (shell runs, native never starts, input deaf), and the real
Aquatic Life was seen alive - live 3D on this very hardware, video
decoder idle, deaf to the remote (§18aa-§18ad). Its engine binary is
unextractable and extracting it would be out of charter; the WebGL
branch is where the 3D knowledge lives. The product endgame is the
two-layer architecture (§18ae): skinny-installer channel + runtime
downloaded baked-art library, steered by the live behavior code that
already ships (ROADMAP: "Baked-art library architecture"). On the WebGL
side since then: fin flutter on the membrane shader, and boot no longer
fetches a 24 MB dead reef capture. Witness-list items landed: banked
turns (lean tracks v·omega), fish shadows doubled to visible depth
(measured), and light shafts rebuilt into the backdrop shader after the
old additive plane drew a horizontal line across the frame (rule: no
decorative plane ends inside the frame). Remaining: decimating the heavy
tang/humuhumu GLBs, more species.

The reef assets are Git-ignored, like the fish GLBs. A fresh clone has to
re-download the scan, the boulders and the scallop; the commands are in
`tools/webgl/README.md`.

1. **Try the WebGL build on the Shield.** `python tools/webgl/serve.py`, then
   open `http://<pc-ip>:8081/tools/webgl/` on the Shield. Watch the fps line
   in the corner; if the 33 MB tang GLB loads slowly, that is the skin, not
   the browser.

> **Editorial 2026-11-23 (orchestrator):** items 1-5 below are the 2026-11-0x
> plan-of-the-day and many have since EXECUTED or been superseded — do not
> treat this list as current: species work moved to the six-stage gate chain +
> film pipeline (tools/webgl/README, pilot/GATES.md), the tang family is the
> TANG-01 arc (cards tang-ink-ruling / tang-s2a-cleared), reef realism became
> the REEF-05/06 series, and GLB decimation shipped long ago (the `lod_fish`
> `_webgl` convention). LIVE state lives in docs/CURRENT-STATE.md,
> tools/webgl/coord/BOARD.md and docs/stories/README.md — not here.
2. **Port more species to the WebGL scene.** Butterflies, wrasses, puffer and
   moray export the same way (the moorish idol does not - it was dropped
   because the loft reads as a cardboard cutout).
3. **Fix the exporter conventions upstream.** Humuhumu's `-Z` nose/`s`
   and the parrotfish's `nose: left` skin label should be corrected in
   `prep_fish_skin.py`/`render_fish.py` so the fleet table carries no
   per-fish flips. (The Roku triggerfish sheet faces the right way; the
   WebGL flags paper over an export-time difference. The copperband is a
   third case: a raw Sketchfab sculpt whose nose is at `-Z`.)
4. **Real 3D reef.** The Roku's layered cutout reef is still a placeholder
   for Blender geometry sharing the fish camera and light rig (the Roku
   keeps its 2D strips; this is for the WebGL branch). Biggest remaining gap
   to the original.
5. **Roku realism backlog (primary product, not started):**
   - more swim frames for the near depth bucket, now that the device has
     ~480 MB free (re-render via `render_fleet.py`, ~18 min);
   - a proper 3D reef backdrop for the Roku build, sharing the fish light rig;
   - real fin geometry from the mesh builder (needs geometric thin-sheet
     classification).
6. **Phase 7/8 Roku creatures** — SUPERSEDED by the LIFE arc (2026-11-22/23):
   garden-eel art PROMOTED (`655faf4`), giant moray art ACCEPTED (APPROVALS
   row 14); runtime is LIFE-RUNTIME-PARK (BOARD row K, seven-ruling plan gate:
   generated burrow anchors — 3 of 5 legacy holes re-convicted on deployed
   bytes 11-23 — + shared art set + retract-at-night, flag stays false behind
   the release grep guard); moray bytes ride LIFE-RUNTIME-PROMO, a separate
   gated slice. See docs/stories/creatures.md.
7. **Phase 9 easter eggs** (Joshua's list, unchanged).
8. ~~Merge the stack~~ done 2026-11-02 (§3).

## 12. Checklist for every new feature

1. Branch from `main` (or the top of any open stack): `git checkout -b feat/<name>`.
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
