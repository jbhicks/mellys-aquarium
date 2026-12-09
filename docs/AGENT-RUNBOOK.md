# Agent runbook — how this repo is worked on

`AGENTS.md` holds the *protocol* (roles, plan gates, promotion rules). This file
holds the *mechanics*: how the implementation sub-agent is started, what it may
and may not do, how it is judged, how the Roku is deployed and witnessed, and
what a machine needs before any of it can run. It is written so that a different
machine, with a different operator, can pick the project up and continue.

## 1. The two agents

| role | who | owns |
|---|---|---|
| **Orchestrator** | the primary coding session (this repo's `AGENTS.md` protocol) | research, planning, priorities, roadmap/story docs, **review**, promotion and deployment decisions |
| **Implementation sub-agent** | **a non-root fleet model per the census in `AGENTS.md` (2026-12-07: `z13/Qwen4-35B-A3B-Uncensored-Q4_K_M` on .196 — one machine; or `josh-desktop/qwen4-35b-a3b-compact` on .221 — separate GPU; both text-only, so every child returns numbers and paths and the orchestrator renders the visual verdict)** | one narrowly scoped implementation task at a time: measuring, editing, running gates, producing candidate evidence |

The implementation sub-agent must be able to **read images** (contact sheets,
zooms, GIF frames, tank captures) — art review is a visual judgement — UNLESS
its brief's return format is numbers and file paths only and the orchestrator
performs the visual verdict itself (the 2026-12-07 pattern for report-only
source-forensics slices; `josh-desktop` is text-only, so it is legal there).
On the current setup there is NO vision-capable child (the lemonade Qwen3.8 row was
deleted 2026-12-07): every child brief must return numbers and file paths, and the
orchestrator performs every visual verdict itself — the evidence pass of the
delegation-first law.

### Starting it

```
subagent(agent="general", model="<a non-root fleet id from the AGENTS.md census>", sessionID=<existing?>, prompt=<brief>)
```

- `sessionID` — reuse it for follow-ups on the same task to keep context.
  A **new session starts with no context at all**, so the brief must be
  self-contained: current state, exact files, acceptance criteria, the evidence
  to produce, and what must not be touched.
- The model id is machine-specific. Discover the available ids with the
  harness's model listing tool and dispatch per the model-hierarchy law: never
  the root's own id, prefer a child on a GPU host that is idle for the lane's
  tools (remember: a child's tools run on THIS host — see the scheduling law).
- Do not set `model` unless the operator has asked for a specific one; the
  project default is the census-preferred child for the current window.

### Known failure and recovery

`qwen4exp.cpp:934 set_positions ... triple_eq(pos3.data(), want) failed` is a
**model-server-side** error, not a repo bug. It was hit twice in one night,
always in a long session that had read many large images.

Recovery, in order:

1. Start a **fresh session** and re-send a self-contained brief.
2. Split the work: one narrow task per session (one species, one defect class,
   one milestone — the same rule `AGENTS.md` already sets).
3. Keep image reads small and purposeful; prefer a contact sheet over dozens of
   full-size frames.
4. Never re-issue the identical enormous prompt hoping for a different result.

If it still fails, the work is not blocked: the orchestrator can implement the
task directly, or hand it to a different capable model, and must record which
path was used.

## 2. What the sub-agent may and may not do

Allowed: read anything, edit files, run scripts, run the gates, build a
candidate, write evidence, commit and push **scoped** changes to the feature
branch.

Not allowed without an explicit orchestrator decision in the current task:

- promoting candidate art into `images/` or `source/`
- bumping the build version, packaging for release, or deploying to the Roku
- lowering, retuning or exempting a gate, or adding a per-species allowance to
  one
- changing the renderer/asset architecture, or a fleet-wide sweep
- touching files another lane owns (see `tools/webgl/coord/BOARD.md`)

The sub-agent must **preserve unrelated working-tree changes** (this repo
carries some pre-existing modified reference PNGs and untracked probe scripts),
stage only its own files, and report exact paths, hashes, gate output and
caveats. Silence is not a green.

## 3. Gates that must pass before any promotion

Fish/art changes:

```
python tools/webgl/pilot/fish_gate.py --photo     # fleet gate, incl. idmarks stage
python tools/webgl/pilot/turn2_check.py            # 5-cell turn art
python tools/webgl/pilot/identity_mark_check.py    # per-species identity marks
python tools/webgl/pilot/v1_parity_check.py        # turn sheet vs swim sheet parity
```

Scenery changes:

```
python tools/fish-render/scenery/caustics_gate.py  # moving light layers
python tools/fish-render/scenery/floor_gate.py     # sand/reef edge + contact
python tools/webgl/pilot/studio_asset_audit.py     # every declared skin/GLB exists (404s render black)
```

Release:

```
python tools/preflight.py --require screensaver_private=0
python tools/package.py        # twice; the two zips must be byte-identical
npx brs-node dist/aquarium.zip -a 60   # production sim on the exact dist bytes
```

A **screensaver-only build has no `Main`**, so brs-node cannot run it: measured
2026-11-15 it prints `WARNING! No entry point found!` and exits
`EXIT_USER_NAV` on the shipped v0.25.26 zip. For those builds the runtime
witness is the device idle-start on the :8087 console, not the node sim —
`tools/sim/web/server.py` will likewise paint nothing for a channel with no
entry point.

```

Every gate has a **negative control** that must fail (a known-bad artifact
from git, a stale capture row, the washed spotfin sheet). A gate that cannot
fail is not a gate. New gates must ship with their control.

The blocking umbrella for the fast gates (and the full suite with `--full`):

```
python tools/check_all.py          # preflight, caustics, floor, studio assets, zip art
python tools/check_all.py --full   # + fish gate, turn/identity/parity, package x2, brs-node
```

`brs-node` is reported N/A for a screensaver-only build (no Main); the runtime
witness is the device idle-start on :8087.

## 4. Deploying to the Roku, and witnessing it

Device: Melly's Roku, Streaming Stick Plus **3830R**, `<ROKU_DEV_IP>`,
OS 16.0.4, time zone America/Phoenix. `tools/deploy_roku.py` refuses any
other target device.

```
.venv/bin/python tools/deploy_roku.py           # install
.venv/bin/python tools/verify_deploy.py --observe=8   # identity + runtime witness
```

**Invoke `deploy_roku.py` with `.venv/bin/python` — the deployer now guards
this itself** (DEPLOY-GUARD, incident 2026-11-22): at startup, before any
device contact or gate subprocess, it resolves the ROKU-01 gate interpreter
(repo `.venv` python, falling back to `sys.executable` with a warning), prints
that interpreter as a deploy identity line, and exits 3 with a loud
"cannot import PIL/numpy — run with `.venv/bin/python`" refusal if the chosen
interpreter lacks the gate's hard deps. This kills the failure mode where the
deployer was invoked with a system python3 and the gate produced 10 false-red
`ModuleNotFoundError` stages minutes after passing 14/14 under the venv.
`--preflight-only` runs just this check (exit 0 = good) and stops before any
network contact; use it to verify an environment cheaply.

Credentials on this machine: `deploy_roku.py` reads the environment variable
**`ROKU_DEV_PASSWORD`** (the Windows Credential-Manager path only exists on the
old Windows box). The value lives in `~/.config/roku_env.sh` (mode 600), which
`~/.bashrc`/`~/.profile` source automatically; `~/.config/check_roku_env.sh`
verifies it from a login shell. Never copy the value into the repo or logs.

**MorphoSource** (museum 3D source assets, tang-family anatomy arc): the
environment variable **`MORPHOSOURCE_API_TOKEN`** lives in
`~/.config/morphosource_env.sh` (mode 600, auto-sourced the same way).
`api.morphosource.org` is unreachable from this network, but the website
download route accepts the token directly:
`https://www.morphosource.org/downloads/<file-uuid>?file=glb&token=$MORPHOSOURCE_API_TOKEN`.
The `<file-uuid>` comes from the media page's IIIF manifest
(`/manifests/<uuid>` of the viewer iframe) — read it with the firecrawl cloud
browser, which clears the site's bot wall. Open-Download media need no account
checkout beyond the token. Downloads land in `tools/fish-3d/models/morphosource/`
(git-ignored); provenance in `tools/fish-3d/CREDITS.md`.

**The screensaver cannot be launched over the network.** This channel is a
pure screensaver with no `Main`, so `POST /launch/dev` and `/dev/launch/dev`
return 404. The system starts it only:

- on its **idle timeout** (a few minutes on the home screen, with no remote
  input — pressing a key resets the idle timer), or
- when it is selected in **Settings → Theme → Screensavers**.

**Never use `/keydown/PowerOff` to force a relaunch.** This stick has no
network wake: the paired `PowerOn` times out and the device leaves the network
entirely, which has stranded it for hours each time it was tried. The correct
sequence is install → wait for idle (or ask the operator to pick the
screensaver) → witness.

Runtime witness comes from the **telnet debug console on port 8087** (8085 is
the UI-build console; a screensaver-only build logs on 8087):

```
[aquarium] v0.25.26 start screen=1280x720 ui=FHD display=1920x1080 model=3830X
[aquarium] stats t=60s fps=59.8 phase=day hour=11.0 light=0 ...
```

A witness must show the **fresh version's** boot line, advancing uptime, fps,
memory, the behaviour counters, and zero error lines. If the screensaver does
not start, say so plainly — an installed package with no runtime is not
witnessed.

**Three console facts, each measured the slow way** (2026-12-04, BEH-01):

- The console is **single-client**. A second connection while a soak holds it
  receives ~39 bytes and then EOF, which looks exactly like a dead channel. One
  listener at a time; if a read comes back empty, check who holds the socket.
- A connection replays whatever the device still has **buffered**, so ten text
  lines may be two distinct readings. Count samples by `t`, never by line.
- A stats line spans several `recv()` calls. Parse only newline-terminated text:
  a half-received line has no trailing newline, and a counter the cut never
  reached is absent — which any reader will happily print as `0`. See DEVLOG 18ay.

**Two more facts, from SET-01** (2026-12-04, measured on `.158`):

- The **ECP port is 8060**, not 8085/8087. An HTTP GET to a console port returns
  silence, which is indistinguishable from a device that is asleep or gone.
  `/query/active-app` names the **running** screensaver
  (`<screensaver id="dev" type="ssvr" version="0.25.47">Aquarium`), and that is
  all it can say: no endpoint names the **selected** entry (`/query/apps` omits
  screensavers, `/query/device-info` has only the phone flag
  `has-mobile-screensaver`, `/query/systeminfo` is 404 on this firmware). A
  picker preview and an OS-started saver are the same element, so
  `verify_deploy.py`'s `MANUAL CHECK REQUIRED` line is true and stays. The
  machine-checkable witness is an **unassisted start**: `pilot/beh01_hardware_probe.py
  --starts=SECONDS` counts a boot line only when a stats line preceded it on the
  same connection, because a reconnect replays the buffer and can hand back
  yesterday's start line as a today-shaped one.
- The boot line carries `sswait=N`, the user's own screensaver wait in minutes
  (`?` when the API is missing, never a silent 0, because 0 legitimately means
  the screensaver is off). That is how long a witness must watch for the
  unassisted start. It reaches the device only at the next deploy.

## 5. Prerequisites on a new machine

| need | detail |
|---|---|
| Python | the repo `.venv` (measured 2026-11-27: Python 3.14.8, numpy 2.5.5, scipy 1.18.1, Pillow 13.0.0) — gates and the deployer **must** run with `.venv/bin/python` (DEPLOY-GUARD, §4) |
| Node | ≥ 22 for `npx brs-node` (measured 2026-11-27: v26.12.0) |
| Blender | 5.2 LTS at `/usr/bin/blender` (measured 2026-11-27: 5.2.2; the `BLENDER` env var overrides) |
| Git-ignored build artifacts | fish GLBs + models under `tools/fish-3d/` (2.1 GB), reef scans under `tools/webgl/assets/reef/` (506 MB), plant cutouts under `tools/fish-photo/plants/cut/` — **not in git**; on this machine they live in the canonical tree, and any new worktree must run the `cp -a` bootstrap of `coord/README.md` §2 (the INCIDENTS #6 law) |
| Credentials | `ROKU_DEV_PASSWORD` in `~/.config/roku_env.sh` (mode 600, auto-sourced) and `MORPHOSOURCE_API_TOKEN` in `~/.config/morphosource_env.sh` (§4). The old Windows-credential-manager Sketchfab token is **not configured on this host** — source art via MorphoSource/Commons routes, or have the operator set a token env var first |
| Device | only the 3830R named "Melly's Roku" is authorised for deployment |

## 6. Where the durable record lives

Sub-agent **sessions are ephemeral and are not in the repo**. The durable
record is:

- the code and its commit history on `main`
- **the review hub** — the human's window into verdict frames. Evidence images
  are committed (or generated) under a hub-mounted root and listed on a card in
  `tools/review_page.py`; regenerate with `python3 tools/review_page.py`. The
  static server is `python3 tools/review_page/server.py` (LAN, port 8094; check
  with `curl -s -o /dev/null -w "%{http_code}" http://<this-host>:8094/` and
  start it if down). **Always hand the human a clickable
  `http://<host>:8094/...` link, never a bare filesystem path**; files outside
  `tools/webgl/shots/` get an `EXTRA_PATHS` entry in `review_page.py` so the
  card renders them.
- `tools/webgl/coord/BOARD.md` + a journal (`coord/<slot>-<name>.md`) for live
  multi-agent state and claims
- `docs/ROADMAP.md` and `docs/stories/*.md` for priorities and acceptance
- per-milestone evidence JSON under `tools/sim/` or
  `tools/fish-render/scenery/`, with the large captures kept **outside** git

If a session dies, the repo still tells you what was done, what was verified,
and what was left. Rebuild that understanding from `docs/ROADMAP.md`,
`coord/BOARD.md` and the evidence JSONs — not from a transcript.


**The review hub is an instrument:** after touching `tools/review_page.py` or
any card's evidence, run `python3 tools/review_page.py --check` — it fails on
cards with zero image evidence or unresolvable tokens (2026-11-22: a resolver
bug silently stripped thumbnails from 5 verdict cards; verdicts asked blind).
It also audits card prose against the plain-language bar; the standard for every
sign-off asset (readability numbers, the mandatory `unslop` pass, and the
"look at the render" rules) is **`docs/SIGNOFF-ASSETS.md`**.
## 7. First ten minutes on a new machine

1. `git clone` + `git checkout main`; read `AGENTS.md`, then
   `docs/ROADMAP.md` and `coord/README.md` + `coord/BOARD.md` (multi-agent
   slots, ports and the artifact bootstrap for a second tree live there).
2. Install the toolchain above; confirm `python -c "import numpy, scipy, PIL"`,
   `node --version`, and `blender --version`.
3. Restore the git-ignored artifacts (or plan to regenerate them).
4. Run the gates on the shipped bytes: `fish_gate.py --photo`,
   `caustics_gate.py`, `floor_gate.py`, `preflight.py`. A green tree on
   arrival is the baseline; anything red predates you.
5. Start the implementation sub-agent (see §1) with a self-contained brief for
   one narrow task.
