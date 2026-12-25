# Baked-art library stories

Goal: richer pose/scene repertoires are bounded by decoded RAM and scene needs,
not by folklore about the installer zip. The channel remains useful offline and
never requires a large download to boot.

## LIB-01 — Versioned art manifest and RAM-tiered selection

**Priority/status:** M4 / HTTPS CDN hosting DONE 2026-12-09 (E3) & refreshed
2026-12-24 for `v0.25.50` on orphan `origin/cdn` (`1504807`, `47` files /
`3,008,330 B`, `library.json` `sha12 = 166dc0c7b99a`, raw + jsdelivr, anon
`HTTP/2 200`, `RELEASE-RUNBOOK` §3C); hardware `S3b-dev` witness remains.
FOUNDATION SHIPPED: `tools/webgl/pilot/lib_manifest_build.py`, RAM-budget gate,
and cross-platform probes landed (`f313eb4`, `3c460dd`, `08554ee`).
**Re-measured on `v0.25.50` (2026-12-24/25, `lib_manifest_build.py --selftest` + `ram_budget_audit.py --selftest`):**
`24` species / `195` tracked assets / `13.01 MiB` disk with zero missing, zero-byte,
SHA-256, or Adler-32 mismatches (`cleaner_wrasse` F12 controls `6ee7f23e` / `fdaa2e65`).
Tiers: **`20` low / `3` medium / `1` high** (after adding `18` species / `2.02 MiB` =
`2,073 KiB` bank sidecars; was 22/2/0 pre-bank, 7/14/3 pre-F12 at 24 frames). Worst-case
top-7 active roster = **`15.95 MiB`** against the `40.0 MiB` budget (**`60.1%`
headroom**); steady-state scenery + creatures + top-7 = **`22.97 MiB`**. Both
`tools/webgl/pilot/lib_manifest_build.py --selftest` and
`tools/webgl/pilot/ram_budget_audit.py --selftest` are wired into `tools/check_all.py`
as `lib-manifest` and `ram-budget`.
**Local & CDN bundle contract (`tools/lib_cdn_bundle.py`, refreshed `v0.25.50`):**
- `tools/lib_cdn_bundle.py`: deterministic HTTPS CDN bundle exporter & verifier
  (`--profile store-delta` emits the `17` non-starter species / **`47`** lossless
  clean-alpha sheets [`17` swim + `17` turn2 + `13` bank] / **`3,008,330 B` =
  `2.87 MiB`** + `library.json` **`sha12 = 166dc0c7b99a`**, `source_sha12 = 3be7c703791a`
  [`3,109,838 B` pre-opt]; live on `origin/cdn` `1504807`, anonymous `HTTP/2 200`
  verified; supersedes pre-bank `32` files / `2,780,948 B` / `6e2fc04e5722`).
  `--selftest` pins both source and optimize totals + 6 negative controls (`neg-A..neg-F`:
  tampered PNG, missing asset, stray file, incompatible `swim_frames`, forged size/sha,
  and Windows-class optimize drift).
- `source/lib_boot.brs`: `libManifestCompatible()` enforces schema `"lib-01"`,
  major version `"1."`, and matching `engine_laws.swim_frames`; `libCollectManifestEntries()`
  + `libTierRank()` implement `low → medium → high` RAM-tier download ordering and
  `skipBundled` skipping of embedded `pkg:/` starter species.
Remaining: hardware `S3b-dev` witness on `.158` (`APPROVALS` #34/#118); HTTPS CDN hosting is DONE and live on `origin/cdn` (`1504807`).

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

**Priority/status:** M4 / CDN clause closed 2026-12-09 via `cdn`-branch hosting
(E3; refreshed 2026-12-24 on `origin/cdn` `1504807`, `47` files / `3,008,330 B`,
`library.json` `sha12 = 166dc0c7b99a`); sole remaining clause = hardware `S3b-dev`
witness (`APPROVALS` #34/#118; test-only variant zip flips `libBaseUrl()` while
`main` keeps `libBaseUrl() = ""` per `APPROVALS` #110). Verification harness and negative-control test suite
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
APPROVALS row 34. **S3a+S3b LANDED 2026-11-29; HARDENED & E2E-PROVEN 2026-12-02 (`release-lib`):**
in-channel downloader remains dormant behind `libBaseUrl() = ""` (`source/lib_flag.brs`,
`APPROVALS` #34). **2026-12-08:** QUICK stage `lib-dormant-contract` pins the empty
flag + gated `RunScreenSaver` spike + `libSpikeRun` empty-base return (no live HTTPS /
no `S3b-dev`). Fixes landed 2026-12-02:
- Added `source/lib_sha256.brs` + native `roEVPDigest("sha256")` fast path in
  `source/lib_fetch.brs` (fixes latent undefined-function crash on `<= 65,536 B`
  sheets — 90/140 fish PNGs — when `lib_fetch.brs` runs in the channel zip without
  `tools/sim/bs/sha256.brs`; native vs pure-BS parity proven byte-exact under `brs-node`).
- Added atomic `.part` → `fs.Rename` cache promotion (`libWriteCacheFile`),
  eviction-safe index pruning (`libPruneEvictedIndex`), schema/`swim_frames`
  compatibility guard (`libManifestCompatible`), and full `libSyncFromManifest()`
  in `source/lib_boot.brs`.
- Hardened `source/lib_dev_transport.brs` for Roku OS 16 HTTPS (`SetCertificatesFile("common:/certs/ca-bundle.crt")`,
  `InitClientCertificates()`, `cachefs:/aquarium` directory creation, and `dl_*.bin` temp cleanup).
- Proven under `brs-node`: `tools/sim/lib_fetch_test.py` (`LIBFETCH PASS (4 cases)`),
  `tools/sim/lib02_s3b_sim.py` (`S3B-SPIKE PASS (2 modes + flag-off boot)`), and
  new `tools/sim/lib_e2e_test.py` (`LIB-E2E PASS (15 assertions, natural=True)` —
  exercises shipped `source/lib_*.brs` end-to-end: tier ordering, `skipBundled`,
  atomic `cachefs:/` promotion, `libResolveArtPath`, relaunch `index.json` resume,
  cache eviction recovery, corrupt payload rejection, bad schema/version/`swim_frames`
  rejection, offline fallback, and `roEVPDigest` vs pure-BS SHA-256 parity).
REMAINING (human-gated hardware witness): `S3b-dev` device witness (`GetToFile` binary
fidelity + `ReadFile` on Roku `3830R` hardware; HTTPS CDN hosting is DONE and live on
`origin/cdn` `1504807`).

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
