# Local fleet orchestration (josh-desktop / Grok Build)

Grok Build **orchestrates and verifies**. Local OpenCode fleet nodes do scoped
grunt work via tight **context packets**. Do **not** write production grunt code
yourself when a fleet node can do it.

This complements (does not replace) the WebGL multi-agent protocol in
`tools/webgl/coord/` and the runbook in `docs/AGENT-RUNBOOK.md`. On josh-desktop,
prefer the shared harness below for packet dispatch; keep `coord/` for
slot/worktree claims when multiple agents touch `tools/webgl/`.

## Harness

```
C:\Users\joshu\Projects\Strata-data\fleet-orchestrator
```

```powershell
cd C:\Users\joshu\Projects\Strata-data\fleet-orchestrator
python dispatch.py probe
python dispatch.py path\to\packet.json
python dispatch.py path\to\packet.json --node z13|desktop|omarch|strix
```

- Stdlib Python only. No secrets in files.
- Desktop / Strata auth: environment variable `STRATA_API_KEY`.
- Runs land in `runs\<YYYYMMDD-HHMMSS>\` (`request.json`, `response.md`, `meta.json`).
- Snapshot (primary): `...\fleet-orchestrator\fleet-activity-snapshot.json`

This repo clone on Windows: `C:\Users\joshu\Projects\roku-aquarium`
(GitHub: `jbhicks/mellys-aquarium`). Packet `allowed_paths` should be
**repo-relative** (e.g. `tools/webgl/main.js`), and you apply accepted
outputs into this tree after verification.

## Nodes

| Harness id | Base URL | Model | Role |
| --- | --- | --- | --- |
| `strix` | `http://192.168.1.49:5300/v1` | qwen3.8-flash-next | PRIMARY · multi-file / vision |
| `z13` | `http://192.168.1.196:13305/api/v1` | Qwen4-35B-A3B-Uncensored-Q4_K_M | heavy / scaffolding |
| `desktop` | `http://127.0.0.1:8081/v1` | qwen4-35b-a3b-compact | mid · needs `STRATA_API_KEY` |
| `omarch` | `http://192.168.1.187:8080/v1` | MiMo-V2.6-9B-Q4_K_M.gguf | light · tests/docs/single-file |

## Routing (`work_type`)

| `work_type` | Prefer | Use for |
| --- | --- | --- |
| `heavy` | z13 | scaffolding / multi-file (no vision) |
| `mid` | desktop | mid refactors; skip if auth missing/401 |
| `light` | omarch | tests / docs / tiny mechanical |
| `primary` | strix → z13 if busy | risky multi-file / vision when idle |
| (omit) | z13 | default while strix often busy |

**Do not wait on busy strix.** omarch fails twice → bump tier. Strata 401 → skip desktop that turn.

## Context packet (required)

Required JSON fields: `goal`, `allowed_paths`, `do_not_touch`,
`frozen_interfaces`, `acceptance`, `output_contract`, `exemplars`.
Optional: `work_type`.

Keep packets ~8–12k curated tokens for omarch. Prefer one species / one defect
class / one measurable milestone (same law as `AGENTS.md`).

Schema + smoke packets live in the harness folder (`packet.schema.json`,
`smoke-packet.json`, `smoke-light-packet.json`).

Minimal shape:

```json
{
  "goal": "One-sentence grunt goal for this slice only.",
  "work_type": "light",
  "allowed_paths": ["tools/webgl/example.js"],
  "do_not_touch": ["tools/webgl/coord/", "manifest"],
  "frozen_interfaces": ["export function example"],
  "acceptance": ["command or assert that must pass"],
  "output_contract": "diff-only or full file as specified",
  "exemplars": ["short style sample 1", "short style sample 2"]
}
```

## Get started

1. `python dispatch.py probe` — read `fleet-activity-snapshot.json`.
2. Open monitor canvas (any Cursor project):
   https://cursor.com/canvas/store-9b4319f4-1468-4c20-8485-8d655e52196c/808937b2-1ae5-4700-9fd6-a72b9868d6f2  
   (`canvas_id`: `808937b2-1ae5-4700-9fd6-a72b9868d6f2`)
3. Write a tight packet for one slice.
4. `python dispatch.py <packet.json>` (optional `--node`).
5. Read `runs\<ts>\response.md` + `meta.json`.
6. Verify (below), then land accepted changes in this repo.
7. Refresh canvas with `WriteCanvas` + same `canvas_id` (canvases cannot fetch).
   Template: `C:\Users\joshu\Projects\Strata-data\fleet-orchestrator\fleet-monitor.canvas.tsx`

## Verify (always)

- Only `allowed_paths` changed; honor `do_not_touch` / frozen interfaces
- Run packet acceptance + aquarium gates when in scope (`fish_gate.py`, coord claims, etc.)
- Lint/typecheck when relevant; reject silent API breaks
- UI/WebGL: screenshots via `grab()` / review hub — never bare paths as the only proof
- Escalate: destructive data, auth/crypto, policy conflicts from uncensored output

## Do / don’t

**Do:** probe → packet → dispatch → verify → land → refresh canvas → next slice  
**Don’t:** secrets in packets/snapshots/canvas; wait on busy strix; dump the whole repo into a packet; treat omarch as architect; skip `coord/` when sharing `tools/webgl/`
