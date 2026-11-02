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

## Phase 5 — Realistic fish & living reef

- **Realistic pre-rendered fish sprites** *(in progress)*: offline-rendered
  PNG swim frames per Hawaiian species, replacing the on-device procedural
  fish.
- **Trait system per species**: aggression, diet, boldness, schooling, home
  zone, with emergent predator/prey avoidance.
- **Camouflage octopus**: shifts color/pattern to match the reef, flashes and
  inks away from big fish.
- **Cleaning stations and feeding**: cleaner wrasse stations, tangs and
  parrotfish grazing, plankton feeding swarms.
- **Territory and hiding**: damselfish chasing intruders, triggerfish
  flaring, small fish ducking into coral from predators.
- **Rare visitors**: green sea turtle, spotted eagle ray, reef shark.
- **Bottom dwellers and night behavior**: moray, garden eels, crab; fish
  sleep in the reef at night while nocturnal hunters emerge.

## Art direction notes

- **"Snorkeling in Hawaii":** color comes from the fish, coral and plants,
  not glow effects. Per this direction, v0.6.1 **removed the fish halos**
  and the neon orbs/rainbow plankton. Daytime particles are now faint
  neutral marine snow, and night has a sparse, subtle blue-green
  bioluminescent sparkle.
- **Fish come and go freely:** they enter from an edge, swim across and
  exit. The v0.5.0 turn-around-at-edges behavior was reverted in v0.6.0,
  and faster low-population respawn keeps the tank lively.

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
- [ ] v0.4.1 — bitmap pooling + reduced churn for the Streaming Stick
  reboot (see Known issues; awaiting on-device verification)
- [ ] v0.4.2 — speed pass: 720p render, baked seaweed sprites, opaque
  background blit, clock sprite, fps in stats (awaiting on-device check)
- [ ] v0.5.0 — neon glow: species-matched fish halos, drifting glowing
  plankton; non-schooling fish stay in the tank until maxAge (fixes the
  thin tank from slower spawning). Awaiting on-device check.
- [ ] v0.6.0 — day/night cycle from local time (dawn/day/sunset/night,
  smooth blends, moonbeam, fish dimmed + bioluminescent glow at night,
  glow subtler by day); fish come and go freely again with faster
  low-population respawn. Awaiting on-device check.
- [ ] v0.6.1 — halos and neon orbs removed (art direction); marine snow by
  day, sparse blue-green bioluminescence at night. Awaiting on-device check.
- [ ] Next visual features: caustics, neon coral
- [ ] Phase 2 — swim animation frames
- [ ] Phase 3 — coral/rocks (sand + rays landed in v0.4.0)
- [ ] Phase 4 — more interactions (schooling/scatter/bubbles landed in v0.4.0)

## Known issues

- **Device reboots on Melly's Roku** (Streaming Stick Plus, OS 15.3.4):
  box hard-rebooted ~15 min into both v0.3.0 and v0.3.1 runs. Drawing
  hardening (v0.3.1) did not prevent it. Prime suspect is memory pressure
  from continuous bitmap churn (new fish bitmaps per spawn). Debug console
  logger (logs/, telnet :8085) is attached to capture recurrence evidence.
  Candidate mitigations: longer fish lifetimes, bitmap pooling, fewer spawns.
  - **v0.4.1 mitigation (pending verification on device):** fish bitmaps are
    now pooled per species x size bucket (4 buckets) and shared by every fish
    that uses them, ref-counted, with LRU eviction of unused entries above a
    cap of 20 entries (40 bitmaps) and immediate release when a species
    retires. Churn is also down: spawn delay 4-10 s (was 1.5-5 s), fish
    lifetime 50-100 s (was 25-55 s), new species every 90-150 s (was
    30-60 s). Per-frame allocations removed (schooling aggregates, clock
    string). The debug console now prints a `[aquarium] stats` line every
    60 s (fish/bubble/sprite counts, pool size, bitmaps created, evictions,
    memory level / limit % / available KiB) and flushes unused art on a
    low-memory warning. Needs a 20+ min run on Melly's Roku to confirm.
