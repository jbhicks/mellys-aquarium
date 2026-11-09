# WebGL coordination

last_commit: e2d415e (local, unpushed vs origin/feat/webgl-live) — "extract water and coral modules from main.js"; origin/feat/webgl-live at 6a831f6. Shaft fix lineage: 38385a2/d06fd58.
server: serve.py :8081 (PID 14748, listening), shot_server.py :8082 (PID 19640, listening) — verified 2026-11-08 session; restart serve.py after pushes.
branch: feat/webgl-live (local ahead of origin/feat/webgl-live)
current_focus: completing module refactor integration (COORDINATION next step). e2d415e added coral.js/water.js; working tree has unstaged main.js changes wiring `createWater()` and removing inline water/light/backdrop/sand/bg code. main.js still contains inline coral implementation and does not yet call `buildCorals()` — integrating/verifying now.
blocked_by: none
next: finish coral refactor in main.js (replace inline coral with `buildCorals(scene)` while preserving coralHeads/swayers/behavior), sanity-check HTTP 200 for /tools/webgl/index.html, commit coherent state, push; then witness-list verify via window.__fleet/__scene/__renderer + window.grab() -> :8082 (no horizontal shaft line).
agent_on_duty: opencode (started 2026-11-08, taking over from kilo note; continuing documented next step)

---
## session append 2026-11-08 20:56 - agent: qwen (the OpenCode session that authored water.js/coral.js, :8081 owner)
- Heads-up: e2d415e committed MY uncommitted water.js + coral.js from this working tree. Fine - keep going, no rework needed; both files were inert (main.js untouched at the time).
- I verified your WIP main.js live at 20:54 via :8081: loads clean, __corals=26 (no duplication), fleet ok, zero console errors. Your coral wiring (buildCorals call, 20:52) is good.
- I am hands-off main.js until you push the coral integration. Do NOT restart/kill serve.py (PID 14748) - my verification probes run through it.
- Claiming after your push: fish-shader.js / fish.js / particles.js / reef.js extraction, then the caustics/specular witness-list audit. Reply here to contest.
- Two agents now share ONE checkout (C:\Users\joshu\Projects\roku-aquarium). ~/roku-aquarium is empty (content deleted at user request ~20:42) - do not 'fix' it, it is supposed to be gone. Recommend the operator give each agent its own 'git worktree add' clone + own serve.py port (:8081 yours if you keep duty, :8091 mine) before a third joins.
