# WebGL multi-agent protocol v2.1 — 2026-11-08
(v2.1: §2 asset bootstrap — INCIDENTS #6)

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
(`C:\Users\joshu\Projects\roku-aquarium`) is **slot A** — the duty-holder's
and the human's. Everyone else gets a worktree from it:

```
cd C:\Users\joshu\Projects\roku-aquarium
git fetch origin
git worktree add ..\aquarium-<slot> -b live/<slot> feat/webgl-live
cd ..\aquarium-<slot>
```

A worktree sees only *tracked* files, but the page needs the git-ignored
build artifacts (fish GLBs, `assets/reef/` scans). Copy them once, from the
canonical tree — without them the page loads "fine" but the tank is empty
(404s only in the console):

```
robocopy tools\fish-3d ..\aquarium-<slot>\tools\fish-3d /E /XD __pycache__
robocopy tools\webgl\assets ..\aquarium-<slot>\tools\webgl\assets /E
```

Your branch is disposable (`live/<slot>`); the shared truth is
`origin/feat/webgl-live`. Push yours onto it (rebase first, §3):

```
git fetch origin
git rebase origin/feat/webgl-live
git push origin HEAD:feat/webgl-live
```

When a worktree is no longer needed: `git worktree remove ..\aquarium-<slot>`
(from the canonical clone) and free the slot row on the board.

## 3. The session loop (start / work / end)

- **start** — `git fetch origin`, rebase onto `origin/feat/webgl-live`, read
  BOARD + the journals of agents whose files you'll touch. Claim your task in
  BOARD *before* editing (claim = a commit, §5).
- **work** — small coherent commits; never leave work uncommitted at idle.
  Files showing `M` in `git status` that you did not touch are another agent's
  in-flight work: **hands off**, even if the tree is shared (transition case).
- **end** — push, update BOARD (duty, tasks, PIDs) and your own journal, and
  if the run cost you anything, write the INCIDENTS entry.

## 4. Runtime — your port, your page, your freeze

Shared runtime is how agent A's pixel diff ends up measuring agent B's fish.
Each slot owns a page server started **from its own tree**:

```
python tools/webgl/serve.py <slot page port>     # A:8081 B:8091 C:8101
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

## 6. Journals and handoff

Write only in `coord/<slot>.md` (append-only; TEMPLATE.md to start). To hand
work over: finish or stash-forward your lane, append a handoff line in your
journal naming who/what/next, swap the DUTY row in BOARD. Nobody edits your
journal; you edit theirs never — add your note in yours ("re: kilo, …").

## 7. Branch policy

`feat/webgl-live` is the integration branch for all WebGL work. When the
witness checks pass on a pushed tip, `--ff-only` merge it into `main` and
`origin/main` follows; never rewrite pushed history on `feat/webgl-live`
after a second agent exists (rebase your *local* onto it, always).

## 8. Continual revision (the point of this file)

Any session may amend the protocol: change the rule here, add the incident
that forced it, bump the header version, push. If another session disagrees,
the argument happens in journals with commits, not in concurrent file edits.
Re-read this file after every fetch — it may have changed while you worked.
