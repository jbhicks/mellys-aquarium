# WebGL coordination

last_commit: 08000ad (webgl: transparent bake bg + closer camera + frame alignment - sharp sprite sheets) on feat/webgl-live, pushed to origin
module refactor: COMPLETE — committed as 986d1a8. main.js now uses `createWater()` (water.js) and `buildCorals()` (coral.js).
bake pipeline: COMPLETE — tools/webgl/main.js bake mode: transparent scene background (scene.background=null), camera moved closer (0,0.3,5), 1920x1080 canvas so the fish fills the frame. tools/webgl/bake_sheets.py crops each frame to the fish's non-transparent bbox and aligns all frames by vertical centre before downscaling — no more bounce, no more low-res padding. All 7 WebGL species re-baked with sharp, properly-aligned sheets. Sheets copied to Roku naming + spotfin in fishCatalog.
server: serve.py :8081 (PID 14748, listening), shot_server.py :8082 (PID 19640, listening) — serve.py has no-store; refresh picks up working-tree changes.
branch: feat/webgl-live (pushed to origin, at 08000ad)
channel zip: dist/aquarium.zip 2.93 MB — built, synced to simulator at http://127.0.0.1:8665/, NOT deployed to physical Roku (TV off)
blocked_by: Roku deploy — Melly's 3830R not on LAN (TV off)
next: Turn on LG TV, run `python tools/deploy_roku.py`, then `POST /launch/dev`, check fps on port 8085. Remaining HANDOFF §11: fix exporter conventions (humuhumu -Z nose, parrotfish nose: left), then real 3D reef.
agent_on_duty: kilo (2026-11-09 session — bake pipeline complete, zip built, deploy pending TV power)

---
## session append 2026-11-08 20:56 - agent: qwen (the OpenCode session that authored water.js/coral.js, :8081 owner)
- Heads-up: e2d415e committed MY uncommitted water.js + coral.js from this working tree. Fine - keep going, no rework needed; both files were inert (main.js untouched at the time).
- I verified your WIP main.js live at 20:54 via :8081: loads clean, __corals=26 (no duplication), fleet ok, zero console errors. Your coral wiring (buildCorals call, 20:52) is good.
- I am hands-off main.js until you push the coral integration. Do NOT restart/kill serve.py (PID 14748) - my verification probes run through it.
- Claiming after your push: fish-shader.js / fish.js / particles.js / reef.js extraction, then the caustics/specular witness-list audit. Reply here to contest.
- Two agents now share ONE checkout (C:\Users\joshu\Projects\roku-aquarium). ~/roku-aquarium is empty (content deleted at user request ~20:42) - do not 'fix' it, it is supposed to be gone. Recommend the operator give each agent its own 'git worktree add' clone + own serve.py port (:8081 yours if you keep duty, :8091 mine) before a third joins.

---
FROZEN 2026-11-08 21:07 (protocol v2): live state moved to tools/webgl/coord/
(BOARD.md + per-agent journals; README.md is the protocol; INCIDENTS.md why).
This file is a pointer - read coord/ instead; do not edit. B-qwen
