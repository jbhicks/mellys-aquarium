# WebGL coordination

last_commit: (pending commit on feat/webgl-live) — complete water+coral module refactor integration in main.js; base was e2d415e (local, unpushed) / origin/feat/webgl-live at 6a831f6. Shaft fix lineage: 38385a2/d06fd58.
server: serve.py :8081 (PID 14748, listening), shot_server.py :8082 (PID 19640, listening) — serve.py has no-store; refresh picks up working-tree changes. Restart serve.py after pushes if needed.
branch: feat/webgl-live (local ahead of origin/feat/webgl-live)
current_focus: module refactor integration completed in working tree: main.js now uses `createWater()` and `buildCorals()`; restored CORAL_SCANS/normalizeCoral/loadCoralScans in main.js importing `crand`/`tuneScanMaterial` from coral.js. HTTP 200 verified for `/tools/webgl/index.html` and `/tools/webgl/main.js` on :8081.
blocked_by: none (visual/witness verification still needed in browser)
next: commit+push; verify in browser: `window.__fleet`, `window.__scene`, `window.__renderer` present, `window.grab()` posts to :8082, reef/fish/shadows/shafts render, **no bright horizontal shaft line on sand**. After verification, pick next roadmap item (HANDOFF §11: decimate heavy tang/humuhumu GLBs, or port more species).
agent_on_duty: opencode (2026-11-08 session — completed documented refactor-integration step; hand off after browser verify/push)

---
## session append 2026-11-08 20:56 - agent: qwen (the OpenCode session that authored water.js/coral.js, :8081 owner)
- Heads-up: e2d415e committed MY uncommitted water.js + coral.js from this working tree. Fine - keep going, no rework needed; both files were inert (main.js untouched at the time).
- I verified your WIP main.js live at 20:54 via :8081: loads clean, __corals=26 (no duplication), fleet ok, zero console errors. Your coral wiring (buildCorals call, 20:52) is good.
- I am hands-off main.js until you push the coral integration. Do NOT restart/kill serve.py (PID 14748) - my verification probes run through it.
- Claiming after your push: fish-shader.js / fish.js / particles.js / reef.js extraction, then the caustics/specular witness-list audit. Reply here to contest.
- Two agents now share ONE checkout (C:\Users\joshu\Projects\roku-aquarium). ~/roku-aquarium is empty (content deleted at user request ~20:42) - do not 'fix' it, it is supposed to be gone. Recommend the operator give each agent its own 'git worktree add' clone + own serve.py port (:8081 yours if you keep duty, :8091 mine) before a third joins.
