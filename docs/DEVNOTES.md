# Development Notes

## Architecture

Single-file BrightScript channel (`source/main.brs`) using the classic 2D API:
`roScreen` (double-buffered) + `roCompositor` + `roSprite`. Chosen over
SceneGraph deliberately: it maps 1:1 to a game loop, is fast enough for ~25
sprites at 30 fps, and runs in the brs-engine simulator for local testing.

- Entry points: `RunScreenSaver()` (screensaver) and `RunUserInterface()`
  (channel launch) both call `runAquarium()`.
- **Fish (v0.7.0): realistic pre-rendered sprites.** `tools/fish-render`
  renders each species offline. `make_sheets.py` renders 4 swim frames,
  downscales them (premultiplied Lanczos) to `TARGET_W`, which is 75-150 px
  wide at 720p (~6-12% of the screen), and writes `images/fish/<sp>_r.png`
  plus `<sp>_l.png` (each frame mirrored in place, same phase order). All 22
  sheets are 1.1 MB PNG and 3.2 MiB decoded.
  - **Mirroring decision:** Roku's `DrawScaledObject` requires scale > 0, and
    `DrawTransformedObject` only rotates, so draw-time mirroring isn't
    supported. Negative scale happens to work in brs-engine, but it's
    undocumented on device, so it's not used. The default `mirrorMode()` =
    `"sheets"` loads the pre-flipped `_l` sheets. The fallback `"load"`
    mirrors `_r` at load time by copying 1-px column regions into a new
    bitmap (~16 ms per sheet in the simulator). It's also used automatically
    if an `_l` file fails to load.
  - **Art sets** (`ctx.artSets`, keyed by sheet name): one per species, shared
    by every fish of that species. Each holds `depthBuckets()` near (native,
    z 29-34), mid (0.76x, light water tint, z 21-26) and far (0.54x, stronger
    blue-green multiplicative tint, slower, z 13-18), times 2 directions, as
    sheet bitmaps plus one `roRegion` per frame. Mid/far are made once with
    `DrawScaledObject(..., modulate)` from the full-size sheet.
  - **Build/rebuild:** startup builds 4 species synchronously. Afterwards
    every build is a job of single steps (load R, load/mirror L, then one
    bitmap per bucket x direction, then install), run one step per frame by
    `artMaintenance` (via `dayMaintenance`). Only one job is in flight.
  - **Night dimming:** on a light-bucket change each set is rebuilt into NEW
    bitmaps with the dim factor baked into the modulate color (near = gray
    modulate, mid/far = tint x light). The fish are re-pointed at install,
    so there is zero per-frame cost and drawn bitmaps are never modified
    (OS 16 rule). At full light the near bucket is the loaded PNG itself.
  - **Bounded memory:** at most `maxLiveSpecies()` = 5 live sets. A new
    species (every 90-150 s) retires the oldest, whose set is dropped as soon
    as its last fish leaves (ref-counted). A set is 0.2-1.5 MiB (anthias
    smallest, moorish idol largest). In the simulator, 4 species are ~3.1
    MiB, 5-6 sets ~3.7-4.1 MiB, peak 4.6 MiB including the job in flight. The stats line logs
    `live= artSets= fishArtKiB= peakKiB= artBuilds= artDrops=
    fishBitmapsCreated= mirror=`, and every build logs its size and the
    running total. A low-memory warning retires species down to 3.
  - **Animation:** `f.animPh` advances at `frames x (0.6 + speed x animK)`
    per second, so the tail beats faster when a fish swims faster. The code
    only calls `SetRegion` when the frame or heading changes, and the
    regions are prebuilt, so nothing is allocated per frame.
  - **Caveat (unverified on device):** generated copies (dim / mid / far /
    load-mirror) are alpha-blended onto a `Clear(0)` transparent bitmap. If
    the firmware blends premultiplied, soft fin edges could show a faint
    dark fringe at night or on far fish. The daytime near bucket is the raw
    PNG and unaffected. If it shows up, pre-render the dim/far variants
    offline (zip has room: 1.1 MB of 4 MB).
- Per frame (v0.4.2 speed pass) the code calls `sprite.MoveTo()` /
  `SetRegion()`, one opaque background blit, and `compositor.DrawAll()`.
  No per-frame line drawing and no per-frame allocation: school aggregates
  reuse `ctx.schools`, the clock is a sprite whose bitmap is re-rendered
  once a minute, and scenery sways via prebuilt regions (see below).
  Roku OS 16 rule: nothing draws into a bitmap after it has been drawn in
  the same frame (the clock bitmap is updated before `DrawAll()`).
- **Render resolution:** `roScreen` is created at 1280x720 (`CreateObject(
  "roScreen", true, 1280, 720)`) and the Roku scales to the output. All
  layout uses `scale = H / 720`, so it's 1.0 now. The startup line
  `[aquarium] v0.7.0 start screen=WxH ui=... display=...` confirms the size.
- **Background:** blitted with `screen.SetAlphaEnable(false)` +
  `DrawObject`, then alpha back on for `DrawAll()`; the compositor's
  background is `0` (transparent) so it doesn't paint over it (per Roku's
  roScreen perf notes). `useDirectBackground()` = false restores the old
  sprite path if a device misrenders.
- **Reef scenery (v0.8.0):** `images/scenery/manifest.json` (from
  `tools/fish-render/scenery/build_scene.py`) is read at startup with
  `ParseJson(ReadAsciiFile(...))`. It gives layer positions, sheets, the 6
  sway sprite placements with frame offsets, and per-layer night tints.
  - **Baked layers:** `bg_reef` and `sand_floor` are composited into each
    48-row background band while it renders (`drawBakedScenery`, a
    band-sized `roRegion` plus `DrawObject` with a modulate tint, alpha on
    for the band, then off). They cost no per-frame draws and need no
    dimmed copies. Their raw bitmaps (1.9 MiB) stay loaded for
    re-renders. The background re-renders when the light bucket changes
    (`bgParamsDiffer` checks it).
  - **Compositor layers:** `mid_reef` z 15, `fg_left` 36, `fg_right` 37,
    plus sway sprites at their slots: `behind_mid` z 7, `front_mid` 16,
    `fg` 38. Fish fit in the gaps: far fish z 8-13 swim behind the mid
    reef, mid and near fish z 21-34 in front of it and behind the
    foreground. Bubbles are z 40.
  - **Sway:** 6-frame sheets played ping-pong (0..5..1) at 3.5 steps/s with
    each instance's manifest `frame_offset`. `SetRegion` runs only on
    change.
  - **Night:** each compositor item (one per layer or per sheet x slot) is
    re-tinted on a light-bucket change by `sceneMaintenance`, two steps per
    item and one step per frame: load the PNG, then `modulatedCopy` with
    the tint, install and release the old bitmap. The tint is
    `lerp(1, night_tint, 0 / 0.5 / 1)` for day / twilight / night. At day
    the PNG itself is used. At most one extra raw plus copy is alive
    during a transition.
  - **Memory:** scenery is 4.49 MiB (4,597 KiB), constant across day and
    night. Fish art is 1.8-3.2 MiB. The stats line logs `sceneKiB=
    sceneBuilds= artTotalKiB=` (fish + scenery + the job in flight) and
    `draws=` (compositor sprites + background blit), about 71-80 per frame.
  - **Fish vertical range:** fish stay in the open water above and among
    the reef top. Their bottom edge is at most 0.70 H (504 px). Bottom
    dwellers (`bottom: true`: puffer, saddle wrasse) go to 0.84 H. The far
    bucket gets +0.06 H, so far fish drift behind the mid reef.
  - **Bubbles:** about 2/3 of recycled bubbles rise from 5 reef vents.
  - The v0.4.2 procedural seaweed and the flat sand strip/speckles are
    removed.
- **Particles (v0.6.1):** fish halos and the neon orbs/rainbow plankton
  from v0.5.0 were **removed** (art direction "snorkeling in Hawaii": color
  from fish, coral and plants, not glow effects). What's left is 26 tiny
  particle sprites (`initPlankton` / `particleLook`). By day and twilight
  they're faint neutral white-ish marine snow (5 px, alpha ~50-80) that
  sinks slowly with no twinkle. At night they're a sparse blue-green
  bioluminescent sparkle: mostly near-invisible (alpha ~34), each flashing
  brighter now and then for ~0.4 s. A third sit in front of the fish (z=45).
  The bitmaps are 2 tints x dim/bright, rebuilt as new bitmaps when the
  glow level changes.
- Glow drawing technique (`drawGlow`): non-overlapping scanline rings with
  `DrawRect(x, y, w, 1)`, so each pixel is written once onto a transparent
  bitmap. Do NOT use `SetAlphaEnable(false)` on the target to "write exact
  alpha": brs-engine then writes opaque pixels (firmware behavior
  unverified). `DrawLine` scanlines band in the simulator (antialiased
  half-pixel strokes); `DrawRect` is pixel-exact.
- **Population (v0.7.0):** fish come and go freely: they enter from an edge,
  swim across and exit (non-schoolers also flip direction now and then).
  A spawn is one fish, or a group for schoolers (anthias 4-6, tangs 2-3)
  and butterfly/idol pairs. The group shares heading, depth bucket and
  roughly speed. Cap 16. Spawn delay is 4-8 s, 2-4 s below 12 fish and
  0.8-1.8 s below 9. Spawning never creates bitmaps. It only points a new
  sprite at the species' art set.
- **Behavior mapping:** the old archetypes map to catalog flags
  (`fishCatalog()`):
  - `school: "tight"` is anthias (cohesion 1.0).
  - `"loose"` is yellow and convict tangs (cohesion 0.35).
  - `big: true` is parrotfish, which scatters schoolers within one depth
    bucket.
  - Slow pickers are butterflies, humuhumu, idol and puffer. The fast
    cruiser is saddle wrasse.
  - Schools are keyed per species x depth bucket.
- **Day/night (v0.6.0):** `dayKeyframes()` defines night / dawn (~6-8am,
  peach→aqua) / day (turquoise, strong rays) / sunset (~5-7:30pm, orange→
  magenta→indigo, warm rays) / night (~8:30pm-5am, indigo + moonbeam),
  blended with smoothstep by local hour (`roDateTime.ToLocalTime()`).
  Every 45 s `dayTick` recomputes the look; if it changed, the BACK
  background bitmap is re-rendered one 48-row band per frame
  (`renderBgBand`, ~15 frames) and then swapped with the front — exactly
  two full-size 720p bitmaps, and the bitmap drawn this frame is never
  modified. Ray positions and sand speckles are fixed at startup so
  re-renders don't jump.
- Light bucket (1.0 / 0.8 / 0.6) dims fish (art sets rebuilt, see Fish)
  and scenery (re-tinted copies / background re-render, see Reef scenery). Glow level (day / twilight /
  night) picks the particle look (marine snow by day, bioluminescent
  sparkle at night). On a bucket change, `dayMaintenance` re-skins one
  thing per frame (background band, scenery step, the particle kit, or one
  art-set step),
  always into NEW bitmaps.
- **Debug override:** `dayCycleDebug()` returns `{ forceHour, hoursPerSecond }`
  (default `-1, 0` = real clock). Pin a phase with e.g. `forceHour: 23.0`,
  or run an accelerated day with `hoursPerSecond: 0.1` (24 h in 4 min; the
  look is then rechecked every 1 s). The stats line shows
  `phase= hour= light= glow= bgRenders=`.
- The stats line includes `fps=` (frames / elapsed since the last line). The
  loop sleeps to ~30 ms/frame, so ~33 fps is the ceiling.
- Diagnostics: a `[aquarium] stats` line prints every 60 s on the debug
  console (telnet :8085). Memory APIs (`GetGeneralMemoryLevel`,
  `roAppMemoryMonitor`) are wrapped in try/catch since a missing member
  function is a runtime error on older firmware.

## BrightScript gotchas learned (cost us real debugging time)

1. **Identifiers are case-insensitive.** A local `w` silently overwrites an
   existing `W` in the same scope. `bsc` lint does NOT flag this. Prefix
   locals (`fw`, `fh`) anywhere near single-letter uppercase vars.
2. **`roBitmap.DrawEllipse` is not portable** — missing in brs-engine and not
   worth relying on for firmware differences. We use a scanline-fill
   `fillEllipse()` implemented with `DrawLine`.
3. **`roDateTime.ToLocalTime()` takes no arguments** (runtime Type Mismatch
   if you pass one, e.g. `ToLocalTime(true)`).
4. **Integer overflow in color math**: `(r*256+g)*65536+...` overflows signed
   32-bit when r > 127. Build colors with bit shifts (`<<`, `or`) instead —
   see `rgb()`.
5. `Rnd(0)` returns float [0,1); `Rnd(n)` returns int 1..n.
6. Message loop: `port.GetMessage()` is non-blocking and returns `invalid`
   when empty; screensavers must exit on any `roUniversalControlEvent`.

## Local toolchain

- Lint: `npx -p brighterscript bsc --project bsconfig.json`
- Headless run: `npx brs-node dist/aquarium.zip -a 100` (ASCII screen; `-d`
  drops into the micro debugger on crash — this caught gotchas #2 and #3).
- Visual run: https://lvcabral.com/brs → Start TV → Open ZIP. Debug prints go
  to the browser DevTools console.
- Package: `python tools/package.py` → `dist/aquarium.zip` (manifest at zip
  root is mandatory).
- Icons/splash: `python tools/make_images.py` (pure-stdlib PNG writer).

## Device inventory (home LAN, as of 2026-11-02)

| IP | Name | Hardware | Roku OS | Dev mode |
|----|------|----------|---------|----------|
| 192.168.1.142 | Living Room TV | TCL 65S535 Roku TV (65") | 16.0.4 | pending |
| 192.168.1.190 | Kitchen TV | TCL 55S403 Roku TV (55") | 16.0.4 | pending |
| 192.168.1.158 | Melly's Roku | Streaming Stick Plus 3830R | 15.3.4 | **enabled** |
| 192.168.1.244 | Bedroom Roku | Streaming Stick 4K 3820R2 | 15.3.4 | retired 2026-12-05 (human word) |
| 192.168.1.211 | SHIELD | NVIDIA SHIELD Android TV | — | n/a (not Roku) |

Dev credentials: username `rokudev`, password set per device at enable time
(kept out of git; store in your password manager).

## Deploy / debug on hardware

```bash
# sideload (digest auth)
curl --digest -u rokudev:<password> \
  -F "mysubmit=Install" -F "archive=@dist/aquarium.zip" \
  http://<ip>/plugin_install

# launch the sideloaded channel
curl -X POST http://<ip>:8060/launch/dev

# verify what is running
curl http://<ip>:8060/query/active-app

# BrightScript debug console (prints, crashes, `stop` breakpoints)
telnet <ip> 8085
```

Enabling dev mode (physical remote): Home ×3, Up ×2, Right, Left, Right,
Left, Right → Enable installer and restart → accept agreement → set password.

**ECP keypress is 403-blocked on this LAN** ("Control by mobile apps" =
Disabled). `/query/*` and `/launch/*` work; `/keypress/*` does not. To
unblock: Settings → System → Advanced system settings → Control by mobile
apps → Default. Until then, selecting the sideloaded Aquarium as the active
screensaver (Settings → Theme → Screensavers) must be done with the remote.

## Network discovery scripts

The SSDP/mDNS/ECP scanners used to build the device inventory live in
`../net-inventory/` (not part of this repo).
