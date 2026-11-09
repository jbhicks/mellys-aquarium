# Coordination incidents

Every entry: what happened, what rule it produced. Newest last. A session that
hits friction without adding an entry here has let the strategy rot.

## 2026-11-08 — the night of three agents and one checkout

1. **Identity collision.** Journals signed `kilo` and `opencode` were two
   sessions of one operator; a third session also ran under OpenCode. Nobody
   could tell whose `agent_on_duty` line was current. → §1 slots; sign
   `<slot>-<name>`; harness name is not an identity.
2. **Two agents, one working tree.** `feat/webgl-live` was checked out inside
   the tree another agent was sitting in; HEAD moved under it; two untracked
   module files (`water.js`, `coral.js`) were swept into the other session's
   commit (`e2d415e`) without its consent. Git could not see any of this.
   → §2 one session = one directory; worktrees from the canonical clone.
3. **Task race.** The module split was "announced" in prose (my 20:38 message,
   their COORDINATION `next:`) and executed by both sides simultaneously —
   same filenames, same seam. Harmless duplication, but at three agents it
   ships twice. → §5 claims are pushed BOARD commits, nothing else.
4. **Hot coordination file.** `COORDINATION.md`'s singular fields were rewritten
   by two agents within five minutes (20:46, 20:51); an appended session block
   survived only because it was committed immediately. → the file is frozen as
   a pointer; live state moved here, one file per agent, append-only.
5. **Stale `AGENTS.md`.** PID table, a "current uncommitted state" section
   describing a change committed six commits ago, and pointers to clones that
   no longer exist misdirected two agents into believing the WebGL work was
   absent or elsewhere (contributing to the `~/roku-aquarium` ghost clone).
   → AGENTS.md carries only facts that age slowly; volatile state lives on
   BOARD.md, kept honest by the duty rotation.
6. **Slot separation proven, then the blind spot.** First run of v2: A pushed
   `986d1a8`…`af44426` (refactor finished, spotfin as 7th species, 18-fish
   fleet) and *ratified B's task claims in prose* while B set up its worktree —
   no file collision at all. Then slot B's page 404'd every fish: worktrees
   contain only tracked files, and the GLBs (fish + `assets/reef/` scans) are
   git-ignored build artifacts living only in slot A's tree. → §2 asset
   bootstrap step; protocol v2.1.
7. **Near-miss: server etiquette.** v1 protocol said "restart serve.py after
   every push" — with two servers and two readers that is one agent killing
   another's measurement mid-diff. Fact: no restart is needed for page files
   at all (`no-store`). → §4: your port, your server, refresh-only.
