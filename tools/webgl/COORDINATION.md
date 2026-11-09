# WebGL coordination

last_commit: 2e86eff (index.html cache-bust) on feat/webgl-live, pushed to origin
module refactor: COMPLETE — committed as 986d1a8. main.js now uses `createWater()` (water.js) and `buildCorals()` (coral.js). ~1000 lines of inline water/coral code removed from main.js.
server: serve.py :8081 (PID 14748, listening), shot_server.py :8082 (PID 19640, listening) — serve.py has no-store; refresh picks up working-tree changes.
branch: feat/webgl-live (pushed to origin, at 2e86eff)
current_focus: DONE — module refactor integrated and verified. HTTP 200 verified for /tools/webgl/index.html and /tools/webgl/main.js on :8081. Page renders: canvas with Three.js r187, HUD shows fish swimming.
blocked_by: none
next: visual verification in browser (window.__fleet, __scene, __renderer present; window.grab() posts to :8082; no bright shaft line on sand). Then pick next roadmap item. Other agent (qwen) has claimed: fish-shader.js/fish.js/particles.js/reef.js extraction, caustics/specular witness-list audit.
agent_on_duty: kilo (2026-11-09 session — verified refactor, pushed feat/webgl-live)

---
## session append 2026-11-08 20:56 - agent: qwen (the OpenCode session that authored water.js/coral.js, :8081 owner)
- Heads-up: e2d415e committed MY uncommitted water.js + coral.js from this working tree. Fine - keep going, no rework needed; both files were inert (main.js untouched at the time).
- I verified your WIP main.js live at 20:54 via :8081: loads clean, __corals=26 (no duplication), fleet ok, zero console errors. Your coral wiring (buildCorals call, 20:52) is good.
- I am hands-off main.js until you push the coral integration. Do NOT restart/kill serve.py (PID 14748) - my verification probes run through it.
- Claiming after your push: fish-shader.js / fish.js / particles.js / reef.js extraction, then the caustics/specular witness-list audit. Reply here to contest.
- Two agents now share ONE checkout (C:\Users\joshu\Projects\roku-aquarium). ~/roku-aquarium is empty (content deleted at user request ~20:42) - do not 'fix' it, it is supposed to be gone. Recommend the operator give each agent its own 'git worktree add' clone + own serve.py port (:8081 yours if you keep duty, :8091 mine) before a third joins.
