# Baked-art library stories

Goal: richer pose/scene repertoires are bounded by decoded RAM and scene needs,
not by folklore about the installer zip. The channel remains useful offline and
never requires a large download to boot.

## LIB-01 — Versioned art manifest and RAM-tiered selection

**Priority/status:** M4 / Blocked until representative swim, turn, scenery, and
depth variants exist to measure. FOUNDATION PARTIALLY SHIPPED 2026-11-20:
`tools/fish-3d/fish_manifest.json` (FISH-ART-01 slices 1-3) already carries
schema, species IDs, paths, cell/pose counts, and SHA-256 for every fish file,
with drift gates C1-C6 in check_all; scenery/depth variants and measured device
data remain the missing inputs for the tier clauses. STATUS READ 2026-11-20:
manifest also carries direction (sheet keys) and provenance identity; final
gap inventory = scenery entries, depth/light/gait tags, anchors, decoded-bytes,
device-measured tiers + transient peaks (DECISION-LOG 2026-11-20). Blocker
unchanged.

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

**Priority/status:** M4 / Blocked by LIB-01.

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
