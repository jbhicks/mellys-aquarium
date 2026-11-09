# journal <slot>-<name> — started YYYY-MM-DD HH:MM

slot: | checkout: | branch: | ports: page /80N1 shot 8082 (shared)
claim: <task lines from BOARD you took>
hands-off: <files another agent's WIP marks as theirs>

## entries (append only; newest last)
- HH:MM <what you did / verified, with SHAs and probe numbers>

## handoff (fill when leaving)
- state: <branch tip, running servers, last verified commit>
- next: <the exact next action, so any agent can resume without archaeology>
- blocked_by: <none | task | agent>
