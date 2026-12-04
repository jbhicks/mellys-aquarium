# Multi-agent protocol v2.4 — 2026-12-04
(v2.2: Linux machine move + integration branch folded into `main` + live port map — INCIDENTS #8;
v2.3: §6 handoff line is a merge gate — INCIDENTS #11. Claims on BOARD cover the whole
repo, not just `tools/webgl/` — runtime/art/docs lanes claim there too;
v2.4: §6 `NEXT:` law — an in-flight row must name its next action, gated by
`stalled_lane_check.py` — INCIDENTS #17, 2026-12-04.)

Every rule below is traceable to a dated entry in [INCIDENTS.md](INCIDENTS.md).
When something here doesn't match reality, reality wins: log the incident, fix
the rule, bump the version. That loop *is* the protocol.

This directory is the live state. `AGENTS.md` stays boring on purpose —
volatile facts (PIDs, SHAs, "current focus") do not belong there, they belong
in the files below which are built for churn.

## 1. Identity — one stable name per session

The harness name is not an identity. `opencode`/`kilo`/`claude` identify
tools, not lanes — tonight both a `kilo` and an `opencode` block were written
by two sessions of one operator, colliding with a third OpenCode session
(`qwen`). When you start a WebGL session, take a **slot** in
[BOARD.md](BOARD.md): `A`, `B`, `C`… and sign journal entries
`<slot>-<name>`, e.g. `B-qwen`. Never reuse a slot another journal is alive in.

## 2. One session = one directory

**Never two agents in one checkout.** It is not a git problem, git cannot see
it: a `git checkout` by agent 2 silently moves agent 1's HEAD, and `git add`
sweeps agent 1's untracked work into agent 2's commit. Both happened tonight
(INCIDENTS #2). The canonical clone
(`/home/josh/mellys-aquarium`, Linux host `192.168.1.49`) is **slot A** — the
duty-holder's and the human's. Everyone else gets a worktree from it:

```
cd /home/josh/mellys-aquarium
git fetch origin
git worktree add ../aquarium-<slot> -b live/<slot> origin/main
cd ../aquarium-<slot>
```

A worktree sees only *tracked* files, but the page needs the git-ignored
build artifacts (fish GLBs, `assets/reef/` scans, plant cutouts — ~2.7 GB of
data, but copy-on-write `--reflink` on this btrfs tree makes it near-free —
they live only in this tree). Copy them once, from the canonical tree —
without them the page loads "fine" but the tank is empty
(404s only in the console):

```
cp -a --reflink=auto tools/fish-3d ../aquarium-<slot>/tools/fish-3d
cp -a --reflink=auto tools/webgl/assets ../aquarium-<slot>/tools/webgl/assets
cp -a --reflink=auto tools/fish-photo/plants/cut ../aquarium-<slot>/tools/fish-photo/plants/cut
```

Your branch is disposable (`live/<slot>`); the shared truth is
`origin/main` (since v2.2: `feat/webgl-live` was merged and retired —
INCIDENTS #8). Push yours onto it (rebase first, §3):

```
git fetch origin
git rebase origin/main
git push origin HEAD:main
```

When a worktree is no longer needed: `git worktree remove ../aquarium-<slot>`
(from the canonical clone) and free the slot row on the board.

**This covers swarm lanes too** (INCIDENTS 2026-12-03). A lane that gets its own throwaway checkout
removes it at close, whether it lives under `../aquarium-*` or under the harness's own worktree
directory; an empty lane leaves no directory behind. The duty slot runs `git worktree list` at round
start and reports anything it did not open, so an orphan is caught in hours, not weeks.

## 3. The session loop (start / work / end)

- **start** — `git fetch origin`, rebase onto `origin/main`, read
  BOARD + the journals of agents whose files you'll touch. Claim your task in
  BOARD *before* editing (claim = a commit, §5).
- **work** — small coherent commits; never leave work uncommitted at idle.
  Files showing `M` in `git status` that you did not touch are another agent's
  in-flight work: **hands off**, even if the tree is shared (transition case).
- **end** — push, update BOARD (duty, tasks, PIDs) and your own journal, and
  if the run cost you anything, write the INCIDENTS entry.

## 4. Runtime — your port, your page, your freeze

Shared runtime is how agent A's pixel diff ends up measuring agent B's fish.
Each slot owns a page server started **from its own tree** (always pass the
port explicitly — the serve.py default of 8081 is occupied on this host by
the strixite LLM shim, INCIDENTS #8):

```
python tools/webgl/serve.py <slot page port>     # A:8091 B:8101 C:8102
```

Verify only against your port; `pauseAll`/freeze/grab only on your page. The
shot server (:8082) is a single shared append-only sink — `window.grab()`
returns a data URL and the *caller* posts it, so just use a unique shot name
(`<slot>-<what>-<sha4>`) and names cannot collide. Restart a server only if
the server file itself changed — pages are served live off disk with
`Cache-Control: no-store`, so editing JS/HTML needs only a refresh.

## 5. Claims beat announcements

Task races are the remaining N>2 hazard (the water/coral split was claimed
verbally and done by two agents at once — INCIDENTS #3). A task is yours only
when the `[~slot]` in BOARD is a **pushed commit**. If someone rebased over
your claim, they won; pick another line, don't re-do work.

**Reclaiming a stalled lane (INCIDENTS #9).** A lane whose child went silent (crash, reboot, offline
endpoint) is NOT yours again until a pushed commit here cancels/supersedes the claim and names the
file you intend to write as canonical. Re-taking it in-house without that line risks two correct
implementations of one path — which no merge conflict will catch.

## 6. Journals and handoff

Write only in `coord/<slot>.md` (append-only; TEMPLATE.md to start). To hand
work over: finish or stash-forward your lane, append a handoff line in your
journal naming who/what/next, swap the DUTY row in BOARD. Nobody edits your
journal; you edit theirs never — add your note in yours ("re: kilo, …").

**The handoff line is a merge gate, not a courtesy (v2.3, INCIDENTS #11).** A
day that lands commits on `main` with no dated journal line anywhere in `coord/`
is not mergeable: the duty holder sends the batch back for the line instead of
merging it. Run the check before you integrate, and it must be green:

```
python tools/webgl/coord/handoff_check.py --range <base>..HEAD --selftest
```

Why a script and not prose: the 2026-12-02 batch landed +5,750 lines while B's
journal's last entry read 06:08, and the repo could not answer "is further work
gated by human review?" without reading a chat transcript. Git cannot attribute
a commit to a slot (subjects carry story ids, every commit has the same author),
which is exactly why the journal is the gate. If you integrate a foreign batch
that has no entry, write the `re: <slot>` line in your own journal — do not
edit theirs.

**An in-flight row must name its next action (v2.4, INCIDENTS #17).** A `- [~]` row that says
`NEXT:` with a command is a lane that is running: it must keep moving, or it fails
`stalled_lane_check.py`. A `NEXT:` naming the `human word` it waits for never ages out, because a lane
blocked on a verdict is not a stalled lane. A row with no `NEXT:` at all fails on sight, with no time
limit — that is how the round that "ended" twice on the phrase *doing that now* is told apart from a
round that finished:

```
python tools/webgl/coord/stalled_lane_check.py --selftest   # 6 planted cases
python tools/webgl/coord/stalled_lane_check.py              # the real board
```

Write the same rule into your own turn discipline, not just the board: a turn ends in one of three
states — work done and reported, the human word it is waiting for named in words, or a running job
named with the command that checks it. Never on a promise. The gate is per-lineage on purpose:
another slot's row prints `ADVISORY` and can never redden your suite, because a `[~slot]` claim is a
courtesy, not a lock.

## 7. Branch policy

`main` is the single integration branch (v2.2: the old `feat/webgl-live` was
merged and deleted; `feat/*` lanes such as `feat/deploy-portability` are
historic and awaiting a human prune word, docs/APPROVALS.md row 18). Slots
push to `main` only with rebased, witness-green tips — a pushed tip is a
publish (human law 2026-11-20), never a staging area; promotion, packaging
and deploy stay separately gated. Never rewrite pushed history on `main` once
a second agent exists (rebase your *local* onto it, always).

## 8. Continual revision (the point of this file)

Any session may amend the protocol: change the rule here, add the incident
that forced it, bump the header version, push. If another session disagrees,
the argument happens in journals with commits, not in concurrent file edits.
Re-read this file after every fetch — it may have changed while you worked.
