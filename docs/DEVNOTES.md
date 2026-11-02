# Development Notes

## Architecture

Single-file BrightScript channel (`source/main.brs`) using the classic 2D API:
`roScreen` (double-buffered) + `roCompositor` + `roSprite`. Chosen over
SceneGraph deliberately: it maps 1:1 to a game loop, is fast enough for ~25
sprites at 30 fps, and runs in the brs-engine simulator for local testing.

- Entry points: `RunScreenSaver()` (screensaver) and `RunUserInterface()`
  (channel launch) both call `runAquarium()`.
- Fish are pre-rendered `roBitmap`s (one per direction) moved as sprites.
  Since v0.4.1 the art is pooled in `ctx.pool`, keyed by species id x size
  bucket (`acquireFishArt` / `releaseFishArt`): fish of the same species and
  bucket share one bitmap pair, entries are ref-counted, unused ones are
  evicted LRU above `poolMax` (20 entries) and dropped when their species
  retires. A miss renders the bitmaps (~50–150 draw ops).
- Per frame (v0.4.2 speed pass) the code calls `sprite.MoveTo()` /
  `SetRegion()`, one opaque background blit, and `compositor.DrawAll()`.
  No per-frame line drawing and no per-frame allocation: school aggregates
  reuse `ctx.schools`, the clock is a sprite whose bitmap is re-rendered
  once a minute, and seaweed is baked (see below).
- **Render resolution:** `roScreen` is created at 1280x720 (`CreateObject(
  "roScreen", true, 1280, 720)`) and the Roku scales to the output. All
  layout uses `scale = H / 720`, so it's 1.0 now. The startup line
  `[aquarium] v0.4.2 start screen=WxH ui=... display=...` confirms the size.
- **Background:** blitted with `screen.SetAlphaEnable(false)` +
  `DrawObject`, then alpha back on for `DrawAll()`; the compositor's
  background is `0` (transparent) so it doesn't paint over it (per Roku's
  roScreen perf notes). `useDirectBackground()` = false restores the old
  sprite path if a device misrenders.
- **Seaweed:** 4 shape variants baked at startup into strips of 20 sway
  frames (`bakeSeaweedVariant`); 7 strands are z=50 sprites stepping
  through frames with `SetRegion` only when the frame changes. Roku OS 16
  rule respected: nothing draws into a bitmap after it has been drawn in the
  same frame (the clock bitmap is updated before `DrawAll()`).
- **Neon glow (v0.5.0):** pre-tinted shared glow bitmaps, no runtime
  tinting: a 64x64 radial orb per palette color (white + cyan, magenta,
  electric blue, lime, hot pink, violet, orange), 12 px plankton specks per
  color in dim/bright variants, and elliptical fish halos per color x 3
  sizes (lazy, ≤24, never modified after creation). Glows are drawn as
  non-overlapping scanline rings with `DrawRect(x, y, w, 1)` so each pixel is
  written once onto a transparent bitmap. Do NOT use `SetAlphaEnable(false)`
  on the target to "write exact alpha": brs-engine then writes opaque pixels
  (firmware behavior unverified). `DrawLine` scanlines band in the simulator
  (antialiased half-pixel strokes); `DrawRect` is pixel-exact.
- Each species gets a halo color (`spec.glow`): the nearest neon hue to its
  most saturated color, preferring colors no live species uses; washed-out
  species get a random unused color. Halos are z=5 sprites (below all fish)
  moved with their fish. 54 specks + 6 orbs drift on sine paths (z=3/4,
  a third of the specks at z=45 in front of the fish) and twinkle by
  swapping dim/bright regions.
- **Population (v0.6.0):** fish come and go freely: they enter from an edge,
  swim across and exit (non-schoolers also flip direction now and then).
  The v0.5.0 turn-around-at-edges behavior was reverted at Joshua's request.
  Spawn delay is 3-6 s at 12+ fish, 1.5-3 s below 12 and 0.6-1.6 s below 10
  (cap 14); a fish crosses the screen in ~15-25 s. Art comes from the shared pool, so the extra spawns
  mostly reuse bitmaps (watch `misses` / `fishBitmapsCreated` in stats).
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
- Light bucket (1.0 / 0.8 / 0.6) dims fish at bitmap creation (part of the
  pool key; old-light entries are dropped on release) and seaweed (rebaked
  into new strips, 5 frames of sway per tick). Glow level (day / twilight /
  night) sets halo, plankton-speck and orb intensity (subtle by day,
  strongest at night). On a bucket change, `dayMaintenance` re-skins one
  thing per frame (seaweed strip chunk, glow color, one fish or one halo),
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
- `species` array holds randomized trait bags (HSV color, proportions,
  stripes/spots, dorsal, tail shape); individuals render from a species with
  size jitter. Fish spawn at screen edges, sometimes flip direction, and are
  destroyed off-screen when their `maxAge` expires. Species pool capped at 8.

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
| 192.168.1.244 | Bedroom Roku | Streaming Stick 4K 3820R2 | 15.3.4 | pending |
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
