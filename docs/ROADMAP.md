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
- [ ] Phase 2 — swim animation frames
- [ ] Phase 3 — coral/rocks/sand/light
- [ ] Phase 4 — schooling & interactions
