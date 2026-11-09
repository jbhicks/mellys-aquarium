# Coordination board

Single source of live truth. **You own your rows — never edit another agent's
row or journal.** DUTY rotates per §6 of README. Protocol v2, 2026-11-08 21:05.

DUTY (owns :8081 runtime + merges to main): A-duty (kilo→opencode lineage)

## Slots

| slot | agent | checkout | branch → integration | page port | journal |
|---|---|---|---|---|---|
| A | opencode (was kilo) | `C:\Users\joshu\Projects\roku-aquarium` | `feat/webgl-live` | 8081 | kilo.md |
| B | qwen | `C:\Users\joshu\Projects\aquarium-qwen` | `live/qwen` → `feat/webgl-live` | 8091 | qwen.md |
| C | free | `..\aquarium-C` (worktree) | `live/C` | 8101 | — |

Shared shot server: `:8082` (append-only; prefix shot names with your slot).

## Volatile runtime state (duty keeps this fresh)

| what | value |
|---|---|
| serve.py :8081 | PID 14748 (slot A) |
| shot_server :8082 | PID 19640 (shared) |
| serve.py :8091 | started by B from aquarium-qwen |

## Tasks

- [x] water.js + coral.js extraction — `e2d415e`
- [~A] finish `main.js` module wiring (water done, coral in flight), commit, push
- [ ] merge `feat/webgl-live` → `main` (`--ff-only`) after witness pass
- [~B] `fish-shader.js` extraction — *blocked by A's main.js push*
- [~B] `particles.js`, `fish.js` (behavior/fleet) extractions
- [ ] caustics / wet-specular "living light" audit (witness rig)
- [x] GLB decimation (tang/humuhumu, A-opencode 2026-11-08): `decimate_fish.py` preserves `COLOR_0`. `yellow_tang.glb` 34.8MB/993k→`yellow_tang_webgl.glb` 2.13MB/16k (tex 1536x1027), `humuhumu.glb` 22.9MB/600k→`humuhumu_webgl.glb` 1.36MB/15k (tex 1024x508). Browser-verified load (`color` itemSize 3) + live fleet reload OK (16 fish incl. yellow/convict/achilles/humuhumu, no console errors). `main.js` GLB URLs repointed (minimal). Commits 4f7566f,f1de4de pushed. Remaining: consider parrotfish if needed (2MB already small).
- [ ] shaft boldness verdict (constant `0.045` in backdrop shader) — needs human eyes
- [ ] optional: `window.grab(name)` posts itself to `:8082` (touch when main.js free)
