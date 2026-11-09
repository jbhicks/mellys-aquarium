# Agent notes — Aquarium (roku-aquarium)

## WebGL proof (`tools/webgl/`)

`tools/webgl/` is committed on `main` (commit `77beb69`, "webgl: fish shadows doubled"). It is **not** on `feat/remove-octopus` — if an agent checks out that branch it will see "no WebGL code."

**Canonical clone:** `C:\Users\joshu\Projects\roku-aquarium` (this checkout, `main`, origin = `github.com/jbhicks/mellys-aquarium.git`). The other clones (`roku-aquarium` on `feat/remove-octopus`, `mellys-aquarium`) should `git fetch origin` and rebase onto `main`; do not do WebGL work in them.

## Live servers

Two python processes serve the WebGL proof from this clone:

| server | port | PID | purpose |
|---|---|---|---|
| `tools/webgl/serve.py` | :8081 | 14748 | serves repo root, open `http://127.0.0.1:8081/tools/webgl/index.html` on Shield/browser |
| `tools/webgl/shot_server.py` | :8082 | 19640 | tiny POST receiver for headless frame extraction; call `window.grab()` from console |

`serve.py` has **no auto-reload**. Whoever edits `main.js` restarts `serve.py` (Ctrl+C, then `python tools/webgl/serve.py`) and refreshes the page. `serve.py` sets `Cache-Control: no-store` so refreshes pick up changes.

## Current uncommitted state (as of this session)

`git status` shows ` M tools/webgl/main.js` — uncommitted in the working tree on `main` at `77beb69`.

The change replaces the additive-blend light-shaft plane with shader-based drifting god rays drawn into the water backdrop (`uTime`-animated Gaussian columns that fade before the sand). It removes the old `shafts` mesh and its opacity animation from `frame()`.

**Pitfall:** do NOT add plane edges to the frame — that causes the bright horizontal shaft line where the additive plane meets the sand. Draw light in the fragment shader instead (the current fix).

## Coordination protocol (two agents sharing `main.js`)

1. Work on one shared branch: `feat/webgl-live` (create from `main`).
2. Never leave edits uncommitted. Before editing: `git pull --rebase`. After a coherent change: `git commit && git push`.
3. Update `tools/webgl/COORDINATION.md` at the start/end of each session with: last commit SHA, server PIDs, current focus, blocked_by, next step.
4. Restart `serve.py` after every push; the other agent refreshes the page and re-pulls.
5. Verification handshake after pushing:
   - `http://127.0.0.1:8081/tools/webgl/index.html` returns HTTP 200
   - Console exposes `window.__fleet`, `window.__scene`, `window.__renderer`
   - `window.grab()` posts a frame to `shot_server` (:8082)
   - No bright horizontal shaft line on the sand

## Relevant docs

- `docs/HANDOFF.md` §11 — WebGL/handoff section
- `docs/ROADMAP.md` — "Baked-art library architecture"
- `docs/DEVLOG.md` §18ad / §18ae — witness list for "alive" (membrane motion, banked turns on `v*omega`, shadows at ~9.5% luminance depth)
- `tools/webgl/README.md` — full WebGL reference (fleet, reef, shader, re-exporting fish, credits)
