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

## Phase 5 — Realistic fish

- **Realistic pre-rendered fish sprites** *(landed in v0.7.0)*: 11 Hawaiian
  species rendered offline by `tools/fish-render` (3D-shaded bodies, scales,
  ray-finned translucent fins, full-body swim wave) into 4-frame swim-cycle
  sheets, replacing the on-device procedural fish. Sized for 720p at ~6-12%
  of screen width (75-150 px; idol/parrotfish largest, anthias/puffer
  smallest). Depth buckets (near/mid/far, far smaller and tinted toward the
  water), swim frame rate tied to swim speed, night dimming baked in.

## Phase 6 — Reef scenery

*First pass landed in v0.8.0.* `tools/fish-render/scenery` renders a
background reef, sand floor, midground reef, two foreground outcrops and
sway sheets (sea grass, 2 limu, anemone). Fish swim between the layers, and
each layer has its own night tint. The polish pass still has to fix the
known weaknesses listed below.

Same offline 2.5D rendering style as the fish (pre-rendered PNG layers, no
glow), Hawaiian snorkeling palette: sunlit natural color, no neon.

- **Colorful natural coral**, pre-rendered: branching (finger/cauliflower),
  brain, plate/table and sea fans.
- **Lava rock and reef rock layers with depth**: dark basalt boulders and
  encrusted reef rock, stacked so the reef reads as several planes deep.
- **Swaying plants, seaweed and anemones** in the same rendered style
  (pre-rendered sway frames, replacing the flat procedural seaweed).
- **Foreground / midground / background layers** with fish swimming between
  them: far fish behind the back reef, near fish passing in front of the
  midground and behind foreground rocks/coral (compositor z bands).
- Hawaiian snorkeling palette: turquoise water, sandy bottom, warm sun on
  the reef by day; no neon or glow effects.

Known scenery weaknesses for the polish pass (v0.8.0 first pass):
- Lobe coral looks plasticky: too smooth and too much uniform specular.
- Montipora plates look like pancakes. They need thinner, whorled plates
  with an encrusting edge.
- Rocks are too dark and heavy. The basalt reads as a black mass, so it
  needs more coralline and turf color and lighter tops.
- Coral bases are transparent over the rock edges where corals overhang
  them. Coral should sit on the rock, with contact shadow and no see-through.
- The background reef is simple: flat, repetitive silhouettes with little
  depth layering.
- The sea fan looks like a tree. It needs a flatter fan with a fine
  mesh/reticulated network.

## Phase 7 — Living reef behaviors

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
- **Caustics**: animated sunlight caustics rippling over the sand and reef
  (pre-rendered tiles, daytime only).

## Art direction notes

- **"Snorkeling in Hawaii":** color comes from the fish, coral and plants,
  not glow effects. Per this direction, v0.6.1 **removed the fish halos**
  and the neon orbs/rainbow plankton. Daytime particles are now faint
  neutral marine snow, and night has a sparse, subtle blue-green
  bioluminescent sparkle.
- **Fish size:** on-screen fish are ~6-12% of screen width at 720p
  (v0.7.0 sheets are downscaled from the renderer output in
  `tools/fish-render/make_sheets.py`).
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
- [ ] v0.7.0 — Phase 5: realistic pre-rendered fish sprites (11 species,
  4-frame swim cycles, pre-flipped left sheets, near/mid/far depth buckets,
  night dimming baked per light bucket); procedural fish code removed.
  Awaiting on-device check.
- [ ] v0.8.0 — Phase 6 first pass: pre-rendered reef scenery (bg reef +
  sand baked into the background, mid reef, fg outcrops, swaying sea grass/
  limu/anemone), fish between layers (far fish behind the mid reef), per-
  layer night tints, bubbles from reef vents; flat sand strip and procedural
  seaweed removed. Awaiting on-device check.
- [ ] Next: scenery polish pass (see Phase 6 known weaknesses), then Phase 7
  behaviors + caustics
- [x] Phase 2 — swim animation frames (landed with the v0.7.0 sprites)
- [x] Phase 3 — coral/rocks/sand (first pass via Phase 6 scenery in v0.8.0)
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
