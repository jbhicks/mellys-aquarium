# Baked-art library stories

Goal: richer pose/scene repertoires are bounded by decoded RAM and scene needs,
not by folklore about the installer zip. The channel remains useful offline and
never requires a large download to boot.

## LIB-01 — Versioned art manifest and RAM-tiered selection

**Priority/status:** M4 / Active — MEASUREMENT GATE PASSED 2026-11-27.
FOUNDATION SHIPPED: `tools/webgl/pilot/lib_manifest_build.py`, RAM-budget gate,
and cross-platform probes landed (`f313eb4`, `3c460dd`, `08554ee`). The current
manifest build validates 24 species / 155 assets with zero missing, zero-byte,
or SHA-256 mismatches. Tiers: 7 low / 14 medium / 3 high. Worst-case top-7
active roster = 28,711,842 B (27.38 MiB) against the 40 MiB budget, 31.5%
headroom; steady-state scenery + creatures + top-7 = 34.44 MiB. Evidence:
`/tmp/opencode/lib_manifest.json`, `/tmp/opencode/lib01-selftest.log` (ALL
CONTROLS PASSED, including tampered-SHA and overflow negatives). Both
`tools/webgl/pilot/lib_manifest_build.py --selftest` and
`tools/webgl/pilot/ram_budget_audit.py --selftest` are wired directly into
`tools/check_all.py` as the `lib-manifest` and `ram-budget` stages. Runtime tier
selection remains implementation work; LIB-02 and FISH-MOVE-04 are no longer
blocked on missing measurements.

### Implementation shape

- Version a manifest containing schema, species/scene IDs, paths, frame/pose
  counts, directions, cell sizes, anchors, depth/light/gait tags, decoded bytes,
  and SHA-256 for every file.
- Support per-species/per-depth frame counts instead of one global frame
  assumption. Runtime selection follows existing behavior state and virtual
  depth without allocating per individual.
- Define built-in, standard, and high-quality tiers from measured device data.
  Lazy-load turns/visitors and evict retired species as the current art cache
  already does.
- Include source/provenance identity so downloaded art cannot be confused with a
  different model or bake.
- Model transient download/decode and light-bucket rebuild peaks, not only the
  steady-state set size. Account for the actual Roku `roBitmap` decoded-RGBA
  multiplier (`2_dirs × (1 + 0.76² + 0.54²) = 3.74×` single-direction sheet
  RGBA across `near`/`mid`/`far` buckets in `source/main.brs:221-253`). The
  `ctx.turn2Art`/`ctx.turnArt` budget/eviction omission (`main.brs:852, 1567`)
  is CLOSED 2026-11-24 (ROKU-05 follow-up): turn records now carry their byte
  size, both tables are charged to the fish-art budget via `turnArtBytes()`
  and evicted from `dropArtSet()` with the species' swim set (invalid
  no-turn-art markers stay), so tier selection cannot blow the ~63–66 MiB
  device heap wall.

### Acceptance

The channel selects a coherent scene within the measured device budget, never
mixes incompatible frame contracts, and logs resident/peak bytes. A manifest or
checksum mismatch selects a known-good fallback rather than failing the tank.

## LIB-02 — Resumable downloader with verified built-in fallback

**Priority/status:** M4 / Active — verification harness and negative-control test suite
landed in `tools/webgl/pilot/lib_downloader_sim.py` and wired into `tools/check_all.py`
(2026-11-28). Demonstrates HTTP Range resumption, SHA-256 manifest verification,
corrupt payload unlinking, and seamless built-in fallback. **CHANNEL-SIDE
PROGRESS 2026-11-29 (S1/S2 committed, S3 planned):** pure-BrightScript SHA-256
proven byte-exact (`tools/sim/bs/sha256.brs`, `SHA256-BRS PASS`), transport-
injected fetcher core proven under brs-node incl. resume-by-skip + failure
reasons (`tools/sim/bs/lib_fetch.brs`, `LIBFETCH PASS`) — both now
`check_all --full` stages. Measured: pure-BS SHA is ~10.7 KB/s → device
verification uses size+adler32, sha256 stays registry-side; boot resume O(1)
via a cache index. Plan + human-gate rows: DECISION-LOG 2026-11-29,
APPROVALS row 34. **S3a+S3b LANDED 2026-11-29:** adler32 lane in core +
manifest (`LIBFETCH PASS (4 cases)`), in-channel SPIKE behind an OFF-by-default
flag (`source/lib_{flag,boot,fetch,dev_transport}.brs`, 2-line
`RunScreenSaver` guard; `S3B-SPIKE PASS` — registry fetch, manifest parse,
verify, retry, fallback, resume-skip all sim-literal-proven; flag-off boot
clean; candidate zip now md5 `e817e15e`, 19,593,660 B, NOT deployed). REMAINING:
S3b-dev device witness (GetToFile binary fidelity + ReadFromFile on hardware),
then S4 = art swap from cachefs + index persistence + UI.**

**2026-11-28 selftest witness:** `lib_downloader_sim.py --selftest` exited 0 with
ALL CONTROLS PASSED: 6/6 yellow-tang sheets downloaded/verified/atomically
promoted; truncation preserved 136,576/273,153 bytes and resumed via HTTP Range;
corruption was rejected by SHA-256 and fell back to the built-in sheet; offline
fallback stayed clean. Temp-only sandbox; no repo/dist mutation. Runtime
downloader implementation and hardware tests remain open.

### Implementation shape

- Keep a lean, fully functional embedded art set in the installer. Respect the
  actual package/certification limit at build time; do not use a guessed margin.
- Download manifest and files asynchronously with progress, checksums, temporary
  files, atomic promotion, and resume by verified existing file.
- Handle offline, interruption, corrupt content, insufficient storage, and a
  partially upgraded library without leaving the channel broken.
- Load from the library only after verification; fall back per species/scene to
  embedded art where practical.
- Test first run, upgrade, downgrade/schema rejection, resumed download, and
  offline startup on hardware.

### Acceptance

Offline startup always shows the built-in tank. A completed download is
checksummed and atomic; interrupted/corrupt downloads recover without manual
cleanup. No duplicate or partially decoded library causes memory pressure or a
boot failure.
