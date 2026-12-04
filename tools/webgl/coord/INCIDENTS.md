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

## 2026-11-27 — the protocol aged out with the machine

8. **Machine move silently broke the whole runtime layer.** After the Windows
   box was retired, v2.1 still pointed at `C:\Users\joshu\Projects\roku-aquarium`
   as canonical, bootstrapped artifacts with `robocopy`, integrated into
   `feat/webgl-live` (merged and deleted from origin in the meantime), and
   mapped slot A to `:8081` — now occupied on this Linux host by the
   strixite LLM shim (caddy), so `serve.py`'s default port cannot even bind.
   The review hub's "Studio :8091" link pointed at a page server nobody was
   running. None of this is visible to git; only a live port/branch/path
   census catches it. → protocol v2.2: canonical clone, worktree/bootstrap
   commands, port map, and integration branch all rewritten for this host
   (`/home/josh/mellys-aquarium`, A:8091 B:8101 C:8102, `main` is the
   integration branch). **New law: after any machine change, re-census
   absolute paths, integration branch existence, and `ss -tlnp` port owners
   before assigning slots — and keep machine-specific volatile facts on
   BOARD, not in README.**

## 2026-11-30 — a dispatch outlived the reboot and delivered a second copy of a closed lane

9. **A lane re-taken in-house was still live in the child.** Before the 2026-11-30 power cycle the
   `frames_law_selftest.py` lane was briefed to slot B (Lemonade/Qwen on z13). The box went dark with
   the rest of the LAN, the child had written nothing at the stop, and the orchestrator re-took the
   lane in-house the same morning — committing `frames_law_selftest.py` plus a `frames-law-selftest`
   row in `check_all.py` (`2daa8fd`). Two hours later the child came back and delivered **a different
   implementation of the same file at the same path, adding the same row name** (`dccb19b` on
   `live/B`, based on `4457c90`). Merging it in merge order would have silently replaced a 15-importer
   gate with a 10-importer one and left `check_all` carrying a duplicate row id.
- **What the measured check said** (before any of it was called lost work): the child's 10 consumers
  are a strict subset of the shipped 15; its "one copy" scan walks the same closed list, so no extra
  coverage; and run against the CURRENT tree it **passes** — its `agree at 24` had come from the
  catalog in *its* tree, not from a hard-coded 24, which is exactly why the report had to be re-run
  rather than read. `4457c90` is not in `main` because it is the **pre-amend** base: `git diff
  4457c90 9970e9f` is one line of `manifest_check.py`, the one-arg `_uncurated(key)` the round-2 amend
  fixed. Nothing diverged, nothing was lost, nothing was merged.
- **New law: a stalled lane must be cancelled before it is re-taken.** When a child goes silent
  (crash, reboot, offline endpoint), the lane is not yours again until a pushed BOARD commit says the
  claim is cancelled/superseded — and that commit must name the file you are about to write as the
  canonical one. Silent in-house re-taking is the verbal claim that INCIDENTS #3 already cost us once,
  wearing a different hat: there is no merge conflict to catch it, because both authors did the work
  correctly.
- **New law: judge a late delivery by re-running it, not by reading its report.** A child's numbers
  are measurements of the tree it stood in. Check `git log main..<slot>`, `git merge-base
  --is-ancestor`, and a content diff against the amended-away base before deciding whether a late
  commit is a conflict, a gap, or just history.

## 2026-12-01 — a tracked self-loop symlink silently broke `.venv` for every agent

10. **`.venv` got committed as a symlink pointing at itself.** The REL-01 commit
    (`b36a549`, 05:54:13, slot B) contains `.venv` as git mode `120000` whose
    blob content is `/home/josh/mellys-aquarium/.venv` — i.e. the canonical
    tree's own path, a self-referential loop. That is what a bootstrap wrote into
    the canonical checkout when it meant to point at the *venv*: while creating
    the commit, the working `.venv` here changed from the real venv directory to
    `lrwxrwxrwx .venv -> /home/josh/mellys-aquarium/.venv` (mtime 05:54, same
    minute as the commit). Every command that follows
    `docs/AGENT-RUNBOOK.md` (`gates and the deployer **must** run with
    .venv/bin/python`) then failed with `Too many levels of symbolic links`.
- **How it surfaced (measured, not guessed):** my in-flight round began returning
  `/usr/bin/bash: line 1: .venv/bin/python: Too many levels of symbolic links`
  mid-rebase; `ls -la .venv` showed the loop, and
  `git cat-file -p b157081` showed the *committed* blob was the same loop, so the
  breakage was not local damage — it was in `main` and would hit every clone and
  every slot that resolves `.venv` through the canonical tree.
- **Repair:** the real venv was never gone (`/home/josh/.venvs/aquarium`, Python
  3.14.8, numpy 2.5.4, Pillow 13.0.0, dated 2026-11-15); the symlink was
  repointed there, and `.venv` was taken OUT of git (`git rm --cached`) and added
  to `.gitignore` — a machine-local absolute path has no business in a shared
  repo, and tracking it is how this class of breakage ships.
- **New law: never commit a bootstrap symlink.** Anything a worktree bootstrap
  creates (`.venv`, artifact symlinks) must be gitignored, and a symlink commit
  should be read as a bug report about the script that made it. Second law, from
  the same hour: a gate command that cannot even start its interpreter is not a
  "red gate", so an agent must distinguish interpreter failure from test failure
  before it reports a verdict.

## 2026-12-01 — a human verdict left uncommitted was reverted by another slot

- **What happened.** The human answered VERIFY-41 ("accept the domain") and VERIFY-42 ("adopt A") in a
  queue walk at ~06:45. I wrote both signatures into `docs/APPROVALS.md` rows 47–48, `tools/review_page.py`
  and the generated hub HTML, regenerated, and proved it on the **served** page (0 open items). The round
  ended before those four paths were committed.
- **How it surfaced (measured).** A later `A-grok` commit (`2267000`) diffed the same four paths, found
  only "the unauthored V-41 / V-42 signature", concluded *"this session did not author those verdicts"* and
  **restored all four files to HEAD**. `curl :8094/verify.html` then reported `2 open item(s)` — the hub was
  asking the human to re-decide two verdicts they had already given. Nothing told that session the verdicts
  were real, because the only record of them was an uncommitted diff.
- **Why this is a protocol failure, not a bad call.** That session behaved correctly by the letter of the
  law: an unexplained working-tree diff in a shared tree IS suspect, and history was not rewritten. The
  fault is mine — verdict state is the one artefact that must never live only in the working tree, because
  in a two-slot tree it is indistinguishable from another agent's experiment.
- **Repair.** Both signatures restored verbatim from this session's record, hub regenerated, re-proven on
  the served page (`ACCEPT THE DOMAIN`, `ADOPT A — Andreas Maerz 2012`, `VERIFY-41/42 CLOSED`, 0 open), and
  committed **in the same round** they are written.
- **New law: a verdict is not recorded until it is committed.** Every human word goes into APPROVALS + the
  hub card + a DECISION-LOG entry, the hub is regenerated and grepped **as served**, and the four paths are
  committed before the round that received the word ends. A session that finds a dirty verdict signature it
  did not author must check `docs/APPROVALS.md` history and the journal for the queue-walk record **before**
  restoring — and if the word is recent and unverified, leave it dirty and ask, rather than revert.

## 2026-12-02 — a batch landed while the record said the lane was idle

11. **Five thousand lines with no handoff line.** Between 07:23 and 07:52 the swarm batch hit
    `main`: 6 commits, **+5,750/-446**, merged as `9490ec4` and pushed as `97ef397`. The only
    journal covering that lane, `B-antigravity.md`, ends at **06:08** with handoff state
    "in progress" and `blocked_by: none`. Measured with `handoff_check.py --range 46df0f2..97ef397`.
    The human then asked a question the repo could not answer — "is all further work gated by
    human review?" — and the honest answer was that only a chat transcript knew. Two more findings
    from the same inspection: `live/B` had been stale since 2026-12-01, superseded by the branch it
    was merged from; and VERIFY-45..49 existed **only** as hub items, with no `docs/APPROVALS.md`
    rows at all, so the human-decision list had silently stopped being the record.
    → §6 v2.3: the handoff line is a merge gate, checked by `handoff_check.py` before integrating.
    The check is per day, and that limit is logged in the tool: one slot's line clears another
    slot's silent batch, because git cannot attribute a commit to a slot at all (subjects carry
    story ids, and every commit shares one author). A duty holder who sees a foreign batch with no
    entry writes the `re: <slot>` note in their own journal; nobody edits another's.
12. **A stale claim repeated into a sign-off asset.** My own VERIFY-49 card asserted C-gemini
    commits "keep landing on `main`". Re-measured before acting: the last one is `5859eca`,
    2026-11-28 01:17, four days dead. The word on the street was true when the board wrote it and
    false when I copied it forward. → the correction goes on the card, in the log, and here, not
    silently in a rewrite.

## 2026-12-02 — a second agent worked in slot A's own checkout, twice

13. **Commits landed in `/home/josh/mellys-aquarium` while its own worktree was the only one
    moving.** Measured from `git reflog` in this tree: `99a6d62` was *committed* here at 20:56, and
    `b98843d` (21:08) and `30771ba` (21:41) were *fast-forward merged* here, six commits total, while
    `/home/josh/aquarium-B` sat at `a24891c` with **0 changed files** and still does. It recurred an
    hour later: `2e8d599` at 22:54, again in this checkout, again with B's worktree untouched.
    Every commit carries the human's author *and* committer address, so git cannot tell the two
    agents apart (the constraint logged in #11).
    The concrete harm was not theoretical. I packaged build 46 at 20:5x, and `ba40a0a` (the pitch-sign
    inversion) landed at 21:14, so the bytes I had just put on the TV for a human verdict were no
    longer HEAD; the fix was to rebuild, re-install and grep the deployed archive. A shared tree also
    shares one index, one HEAD, one `dist/` and one uncommitted mass, so either agent's `git stash`,
    `checkout` or failed build silently edits the other's evidence. This is INCIDENTS #2's failure
    class, re-opened.
    → A second agent gets a `live/<slot>` worktree per §4, including the `cp -a` artifact bootstrap;
    it does not commit in the duty holder's tree. If the human wants two agents sharing slot A's
    checkout, that is their call to make and it needs a rule for `dist/` and the index; until then
    the safe reading of §7 is one writer per tree.
14. **Fourteen tools drew verdict evidence with a font that is not installed on this host.**
    `evidence_panel.py`, `fleet_legend.py` and 12 siblings asked for
    `/usr/share/fonts/truetype/dejavu/*.ttf`; DejaVu is absent here, the load raised `OSError`, and
    each caller fell through to `ImageFont.load_default()`. Measured: that fallback answers a size-15
    request with **size 10**, and its space glyph is **2 px (0.13 of the point size)**. Every panel and
    contact-sheet label produced today therefore shipped with words glued together — `0.094of0.35`,
    `bothrules` — at exit code 0, and one of those images was put in front of the human as V-44
    evidence. No gate looked at the pixels; `review_page --check` only demanded that an image *exist*.
    → One resolver, `pilot/panel_font.py`, which refuses a face that did not come back at the size it
    was asked for or whose space is under 0.20 of the point size, and raises instead of drawing.
    `pilot/font_sweep.py` reports any new `load_default` site. `evidence_panel.py --selftest` proves
    the layout cannot overprint itself in pixels. Legibility is now a property of the tool chain, not
    of anyone remembering to look.

## 2026-12-02 — one device, two installs, and a build nobody had been given a word for

15. **`.158` was written twice inside ten minutes by two agents, and the surviving build is one the
    record does not authorise.** A's install of build 46 at HEAD is logged in `tmp/logs/deploy-46b.log`
    (md5 `b30e9f01…`, 13,534,813 B, gate PASS 38/0, witness timed out waiting for the screensaver).
    Slot B journalled at 22:50 in `B-antigravity.md`: "state: complete (v0.25.47 … gated, pushed, and
    **deployed to .158**)". Measured on the device at 23:5x: `<screensaver id="dev" type="ssvr"
    version="0.25.47">`, 2703 s of uptime. VERIFY-45's word is for build 46 on that device and says so;
    nothing authorises 47 anywhere. Unlike INCIDENTS #11 this was journalled, so nobody is hiding
    anything, but a deploy is a human word and the word was not there.
    A second consequence of the shared tree: `dist/aquarium.zip` currently holds **build 46** bytes
    (md5 `b30e9f01…`, mtime 23:38) while HEAD is 47, so any agent that "deploys HEAD" without
    re-packaging ships stale bytes. `dist/` in a shared checkout is a shared trap.
    → Raised as **V-51** with a measured panel, because the fix is a word, not a patch: accept 47, roll
    back to 46, or hold. Until then, a deploy needs a re-package from the tree that is being deployed,
    an md5 read back from the device, and a line in the deployer's own journal naming the build.

## 2026-12-03 — a swarm left four worktrees, 1.4 GB, and nothing inside them

Found while the duty slot was doing something else. `git worktree list` is in the session loop, and on
a hunch it was run: alongside the legitimate slot B worktree sat four checkouts under
`~/.gemini/antigravity-cli/worktrees/`, one per swarm lane (`art3-blueprint`, `gates-wiring`,
`v52a-local-law`, `v52c-turns`), 353 MB each.

Measured before touching anything: each had **0 commits that `main` does not have** and **0 modified
or untracked files**, and no process had them open. So the swarm's fourth wave produced no work at
all - which is itself worth recording, because two of those lane names (`v52a-local-law`,
`v52c-turns`) are lanes the duty slot is now running, and nobody had said out loud that they came
back empty. Removal was the protocol's own command, `git worktree remove`, which refuses a dirty tree;
then the four merged branches were deleted with `-d`, the one that would not have been deleted safely
was not.

**The gap is the rule, not the agent.** §62 tells a *slot* to remove `../aquarium-<slot>` when it is
done. It says nothing about the throwaway checkouts a swarm creates per lane, so nothing told them to
go, and nothing would have noticed for weeks. Two edits follow: §62 now names sub-agent worktrees, and
the round-start list gains `git worktree list` as a real step rather than a hunch.

Nothing was lost. 1.4 GB came back. The lane names live on in the record as "attempted, empty", which
is more than the directories were saying.
## 2026-12-04 — a round ended twice on a stated intent, and the board could not tell a stall from a pause

Slot A, head-on, the V-54/V-61 round. Twice in one evening the round **ended on a promise instead of
an action**: the reply said "doing that now" and then handed control back. On a chat channel that is
indistinguishable from finishing, which is exactly why it is not a personality defect but a missing
record — nothing in the repo could answer "is this lane still moving?" without reading the transcript.

Measured, not tasted. The board had exactly one in-flight row (`- [~][~A-opencode]`, the EYE ART
re-look). It carried a full write-up of work already done and **no next action at all** — the round
had nowhere to resume. `tools/webgl/coord/stalled_lane_check.py` (report-only, 6 planted cases,
`SELFTEST stalled_lane_check: 0 fail`) convicts it on the first real run:
`FAIL A-opencode | EYE ART RE-LOOK DONE … | no NEXT action`, `stalled-lane check: 0 pass, 1 fail
(1 in flight, 0 advisory)`, exit 1.

Silence has several causes and the record must say which, so the same round measured two of them.
The child endpoint on z13 is dead: `lemonade/Qwen3.6-35B-A3B-GGUF` and `lemonade/Qwen3.8-27B-GGUF`
both fail at model load with `Failed to start process
'C:\Users\joshu\.cache\lemonade\bin\llamacpp\vulkan\llama-server.exe': An Application Control policy
has blocked this file. (Error code: 4551)` — twice, identically, so the binary is the wall, not the
task. That leaves no non-root **local** endpoint on this fleet (measured: `strixite` serves exactly
the root model; `google` and `huggingface` are the human's cloud quota), which is why the guard was
built in-house under the model-hierarchy law instead of silently spending that quota.

**The gap is the rule, not the agent.** §5 tells a slot how to *reclaim* a lane whose child went
silent; §6 tells it to write a handoff line when it finishes. Nothing required an in-flight lane to
say what happens next, so a lane could be "in flight" forever while producing nothing. Three edits
follow: §6 gains the `NEXT:` law, the protocol bumps to v2.4, and
`coord-stalled-lanes` joins `check_all` so a promise cannot be committed as progress.

Deliberately weaker: the *age* rule only convicts a row that named a **command**. A `NEXT:` naming a
`human word` never ages out, because a lane waiting on a verdict is what a waiting room looks like,
and an overnight gap is not evidence of anything. §6's existing rule is the one that catches a day
that landed commits in silence; this one catches the day that promised work and landed nothing.
