# WebGL coordination

last_commit: 4e2c119 (webgl: port spotfin butterflyfish as seventh WebGL species) on feat/webgl-live, pushed to origin
module refactor: COMPLETE — committed as 986d1a8. main.js now uses `createWater()` (water.js) and `buildCorals()` (coral.js). ~1000 lines of inline water/coral code removed from main.js.
server: serve.py :8081 (PID 14748, listening), shot_server.py :8082 (PID 19640, listening) — serve.py has no-store; refresh picks up working-tree changes.
branch: feat/webgl-live (pushed to origin, at 4e2c119)
current_focus: spotfin ported — HANDOFF §11 item 2 done. Page renders: 14 fish swimming, canvas with Three.js r187, zero console errors.
blocked_by: none
next: fix exporter conventions (humuhumu -Z nose, parrotfish nose: left in prep_fish_skin.py/render_fish.py), then real 3D reef. qwen still claimed: fish-shader.js/fish.js/particles.js/reef.js extraction + caustics/specular witness audit.
agent_on_duty: kilo (2026-11-09 session — spotfin ported and pushed)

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
