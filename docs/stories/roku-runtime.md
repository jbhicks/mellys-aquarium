# Roku runtime and operational stories

Goal: visual richness never outruns the channel's memory, frame pacing, build
integrity, or deployment safety. Operational fixes should make correct review
and deployment the easiest path.

## ROKU-01 — Mandatory compile/package/art preflight and safe deployment

**Priority/status:** M0/M5 / Ready.

### Current evidence

On the target OS, a BrightScript compilation error during sideload can remove
the developer application. Deploy tooling now extracts some failure details, but
that is after the risky operation. Stale simulator packages have also produced
false verification.

### Implementation shape

- Add one preflight entry point that compiles all BrightScript with the local
  engine, checks manifest/debug settings, runs art/zip gates, and records package
  identity and size.
- Verify `dist/aquarium.zip`, simulator-served bytes, and tree assets agree before
  a visual verdict. Use SHA-256, not only Content-Length.
- Require preflight success before `deploy_roku.py` uploads. Keep target-model
  discovery restricted to Melly's 3830R and never install on the other Roku.
- Preserve useful installer error extraction and report the failed stage plainly.
- Do not deploy accelerated clocks, forced-hour hooks, demo behavior, or review
  variants. Assert release defaults in preflight.

### Acceptance

An intentionally invalid package fails locally and never reaches the device.
Every real deployment reports package hash, version, target identity, install
result, and subsequent launch/runtime status. No stale sim bytes can be mistaken
for the current build.

## ROKU-02 — Incremental BrightScript modularization

**Priority/status:** M5 / Ready when it reduces risk for an active feature.

### Current evidence

`source/main.brs` combines the loop, art cache, behaviors, environment, visitors,
creatures, and diagnostics. Small syntax mistakes have reached hardware.

### Implementation shape

- Extract one responsibility at a time: catalog/art metadata, behavior,
  environment, compositor/art cache, creatures/visitors, diagnostics, then loop.
- Preserve public function names/call order until each extraction is proven.
- Compile and run the simulator after every extraction; compare deterministic
  behavior and a fixed-time frame against the pre-extraction build.
- Do not mix modularization with art, timing, or behavior changes.

### Acceptance

Each step is behavior-preserving, offline compile and simulator checks pass,
and no duplicate definitions or changed update order appear. The final loop is
readable without requiring a big-bang rewrite or new runtime dependency.

## ROKU-03 — Device memory, reboot, and long-soak confidence

**Priority/status:** M0/M5 / Verification. Historical reboots are not proof of a
current defect; do not rewrite allocation code without new evidence.

### Implementation shape

- Run extended day, night, twilight-transition, visitor, species-churn, and
  repeated-turn scenarios on the 3830R.
- Log fps, fish/sprites/draws, live sets, art/scene/visitor bytes, transient build
  peaks, memory level, available memory, and GC counters.
- Exercise low-memory warnings and art retirement without terminating the scene.
- Include camera/pose/depth additions in the same soak once they exist.
- Compare against the historical ~15-minute reboot window, then continue long
  enough to cover multiple species rotations and visitor cycles.

### Acceptance

No reboot, runaway allocation, or memory-warning loop; frame pacing remains near
the measured target under representative day load. Available memory and peak art
bytes remain within a documented safety margin. Any recurrence yields a minimal
scenario and generalized regression test.

## ROKU-04 — Simulator/build identity and workspace/runtime safety

**Priority/status:** M0/M5 / Ready.

### Current evidence

A stale temporary-directory simulator previously consumed an hour of incorrect
verification. Port collisions, dangling worktrees, stale runtime documentation,
and shared-page measurements have also produced false results. The project is
currently in single-worktree mode; dormant multi-agent rules are not a license
to share a mutable checkout when another agent returns.

### Implementation shape

- Keep one canonical simulator and studio server per active workflow. Display or
  log checkout, package hash, PID, and port at startup and in review output.
- Verify served bytes against the current build before capture; never use an
  arbitrary temporary sim as a control.
- Use git worktree lifecycle commands rather than deleting directories manually.
  Re-read the coordination board if multi-agent mode resumes.
- Keep live runtime state fresh, but store durable policy in documentation rather
  than stale PIDs in invariant instructions.
- Freeze/seed the review scene before A/B; isolate agent browser sessions and
  avoid file-watch reloads during a measurement.

### Acceptance

Every capture names its checkout, build, and source hash. A stale server fails
loudly. No agent restarts another measurement's server, edits another lane's
work, or captures a different tree than the report claims.
