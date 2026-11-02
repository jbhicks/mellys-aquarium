# Roadmap

Goal: replace Roku's retiring "Aquatic Life" (SereneScreen Marine Aquarium,
removed Dec 1, 2026) with an open screensaver that looks and feels alive.

Constraint: Roku channels are BrightScript only — no JavaScript, no webview,
no GPU shaders, no real 3D. Everything is faked with pre-rendered 2D sprites
and the `roCompositor`, the same bag of tricks the original SereneScreen used.

## Phase 1 — Fish that look 3D (rendering v2)

- Gradient-shaded bodies: vertical color ramp per scanline
  (lit top → saturated mid → pale belly), darker rim, specular highlight.
- Alpha-blended semi-transparent fins instead of solid triangles.
- Body archetypes: torpedo, disc (angelfish-ish), round (puffer-ish).
- Tail variants: fan, forked, lyretail.

## Phase 2 — Swimming animation

- 4–6 pre-rendered animation frames per direction per fish, body drawn in
  vertical slices offset along a sine wave (spine undulation, tail sweep).
- Cycle regions through the compositor per frame.
- Memory budget: share frames per species × size bucket, not per individual.
  Watch texture memory on the Streaming Sticks (3820R2/3830R).

## Phase 3 — Environment

- Sand bed with gradient + speckle noise; drifting surface light rays.
- 3-layer parallax depth: far fish smaller, slower, tinted toward water color.
- Rocks: shaded blobs from overlapping circles with highlights.
- Coral: recursive branching (staghorn), fan corals from arcs, tube clusters.
  Seeded random per tank. Pre-rendered into one static background bitmap.
- Keep-out zones around rocks/coral so fish swim through the scene.

## Phase 4 — Behavior

- Schooling: boids (cohesion / alignment / separation) for small species.
- Fish blow bubbles occasionally.
- Scatter response when a large fish passes through a school.
- Periodic chase event (big fish runs at a school).

## Status

- [x] v0.1.1 — basic tank: procedural fish, bubbles, seaweed, clock
- [x] v0.2.0 — procedural species traits, population churn (enter/leave)
- [x] v0.3.0 — Phase 1: 3D-look rendering (gradient bodies + rim, specular
  highlight, alpha fins, torpedo/disc/round archetypes, fan/fork/lyre tails,
  eye shine). Deployed to Melly's Roku.
- [x] v0.4.0 — Hawaiian reef species (yellow tang, anthias, parrotfish,
  raccoon butterfly, humuhumu trigger, wrasse, moorish idol w/ dorsal whip,
  puffer), pattern bands/eye masks/two-tone gradients, boids-lite schooling,
  scatter response to big fish, bubble blowing, sand bed + light rays.
  Deployed to Melly's Roku.
- [ ] Phase 2 — swim animation frames
- [ ] Phase 3 — coral/rocks (sand + rays landed in v0.4.0)
- [ ] Phase 4 — more interactions (schooling/scatter/bubbles landed in v0.4.0)

## Known issues

- **Device reboots on Melly's Roku** (Streaming Stick Plus, OS 15.3.4):
  box hard-rebooted ~10–15 min into v0.3.0, v0.3.1, AND v0.4.0 runs.
  Debug console shows NO BrightScript error, backtrace, or memory warning
  before death — kernel/driver-level failure. Drawing hardening (v0.3.1)
  did not prevent it. v0.4.1 countermeasure: bitmap pooling — fish bitmaps
  rendered once per species x size-bucket x direction and shared
  (ctx.bmpCache), retired species evicted; fish lifetimes raised to
  45–90 s; spawn interval 4–9 s; heartbeat print every 60 s so the log
  captures state up to any future death. Console logger (logs/, telnet
  :8085) attached; uptime health-check cron watches for recurrence.
