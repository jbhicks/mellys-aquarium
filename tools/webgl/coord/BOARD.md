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
| serve.py :8091 | PID 48744 (slot B, from aquarium-qwen) |
| shot_server :8082 | PID 19640 (shared) |
| fleet | 7+ species; web GLBs now the decimated builds (`f1de4de`) — sync assets after any A artifact rebuild |

## Tasks

- [x] water.js + coral.js extraction — `e2d415e`
- [x] main.js module wiring (water+coral integrated, cache-bumped) — `986d1a8`, `2e86eff`
- [x] spotfin butterflyfish — 7th species, `4e2c119` (HANDOFF §11 item 2)
- [ ] merge `feat/webgl-live` → `main` (`--ff-only`) after witness pass — duty
- [~B] `fish-shader.js` extraction — *unblocked: rebase onto A's pushed tip first*
- [~B] `particles.js`, `fish.js` (behavior/fleet) extractions
- [x] GLB decimation (A-opencode): `decimate_fish.py` preserves `COLOR_0`; tang 34.8MB/993k→2.13MB/16k, humuhumu 22.9MB/600k→1.36MB/15k, GLB URLs repointed in main.js, browser-verified (commits `4f7566f`, `f1de4de`). Parrotfish ~2MB — skip unless needed.
- [~B] **Phase-10 METHOD PROOF (claimed 21:2x):** studio→sheet→simulator dry-run with the yellow tang — transparent-bg multi-cycle capture from the live shader, sheet built in the channel's exact format, swapped into `images/fish/`, played in brs-node; + decoded-RAM/download budget for a full library; + `docs/BAKED-ART-LIBRARY.md` draft spec
- [~A-opencode] exporter conventions fix: humuhumu −Z nose, parrotfish nose (`prep_fish_skin.py` / `render_fish.py`) — claiming (2026-11-08 session); human confirmed horizontal shaft line gone (witness verdict). Keep WebGL `flip/flipU` compatible until assets re-exported if needed.
- [ ] real 3D reef (scans) — A's stated arc after the exporter fix
- [ ] caustics / wet-specular "living light" audit (witness rig) — B after shader extraction
- [ ] shaft boldness verdict (constant `0.045` in backdrop shader) — needs human eyes
- [ ] optional: `window.grab(name)` posts itself to `:8082` (touch when main.js free)
