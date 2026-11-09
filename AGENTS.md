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
Art must stay our own; attribution in `tools/fish-3d/CREDITS.md`; the revndk
arc stays closed (clean-room only).

## WebGL proof (`tools/webgl/`)

- Lives on `main` and on the integration branch `feat/webgl-live` (all WebGL
  work goes there; `--ff-only` merges back after witness checks pass).
- Module state: `water.js` (light rig, backdrop, sand, caustics) and
  `coral.js` (coral kit, bommies, scan-material helpers) are extracted modules;
  `main.js` remains the monolith being carved (reef loading, particles, fish
  shader + behavior) — check `coord/BOARD.md` before touching any of them.
- Served by `tools/webgl/serve.py [port]` from **your own tree** (needs repo
  root: GLBs under `tools/fish-3d/build/`, art under `images/scenery/`).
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
  a horizon seam; painted light tapers to zero at the seabed line.
- Verdicts come from the rig: freeze (`pauseAll`) + A/B renders + pixel-depth
  probes (e.g. shadows measured 4.5% → 9.5% luminance when doubled).
  Screenshots for the human via `grab()` → shot server.
- Witness list ("alive"): membrane/fin flutter, banked turns on `v·omega`
  (~31° cap), shadows ~9.5% depth, line-free frame — all ✅; caustics/specular
  audit pending on BOARD.

## Canonical clones — 2026-11-08 census

`C:\Users\joshu\Projects\roku-aquarium` is the **canonical clone** (slot A,
the human's) and the only checkout in `Projects` — the old stray clones
(`~\roku-aquarium` on stale `feat/remove-octopus`, `mellys-aquarium`) are
deleted; the empty `~\roku-aquarium` folder is a process-lock ghost, leave it.
Agents get worktrees beside it per `coord/README.md` §2 — never a fresh clone,
never the canonical tree itself. A worktree contains only tracked files: copy
the git-ignored build artifacts (fish GLBs, reef scans) into a new slot or its
tank swims empty (see `coord/INCIDENTS.md` #6).

## Relevant docs

- `tools/webgl/README.md` — full WebGL reference (fleet, reef, shader, fish re-export, credits)
- `docs/HANDOFF.md` §11 — WebGL/handoff; `docs/ROADMAP.md` — baked-art library architecture
- `docs/DEVLOG.md` §18ad/§18ae — witness list history and the two-layer architecture
