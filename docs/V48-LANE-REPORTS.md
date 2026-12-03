# V-48 follow-up: the runtime batch, one short report per lane

Opened 2026-12-02 by the queue-walk word on VERIFY-48: *"one short report per lane, defects become
tickets."* Five lanes cover the eight BrightScript runtime files that moved on the way to build 47.
Every number here is script-measured on this tree, not read off an image.

Words used below: **lane** = one group of runtime files that changes one behaviour. **law suite** =
a Python test that re-implements the runtime maths and asserts the behaviour. **control** = a
deliberately broken copy that the suite must catch, which is the only proof a suite can fail.

Window measured: `9490ec4^..HEAD` (the swarm merge into `main` through build 47). Per file: commits
that touched it, `git diff --numstat`, hunk count, new `function`/`sub` definitions, and the enclosing
functions any changed line falls inside.

| file | commits | +/- | hunks | new defs |
|---|---|---|---|---|
| `fish_behavior.brs` | `01fc568` `ba40a0a` | +165/-23 | 20 | 2 |
| `lib_boot.brs` | `d7507eb` `0da7b95` | +231/-17 | 10 | 10 |
| `lib_sha256.brs` | `d7507eb` | +171/-0 | 1 | 11 |
| `lib_fetch.brs` | `d7507eb` `0da7b95` | +63/-28 | 12 | 1 |
| `settings.brs` | `d7507eb` | +106/-34 | 14 | 5 |
| `environment.brs` | `7285d7d` | +69/-12 | 12 | 3 |
| `main.brs` | `7285d7d` `0da7b95` `2e8d599` | +62/-21 | 17 | 0 |
| `lib_dev_transport.brs` | `d7507eb` `0da7b95` | +21/-7 | 6 | 0 |

---

## Lane 1 - fish motion (`fish_behavior.brs`)

**What changed.** `steerFish`, `startTurn2`, `stepTurn2`, `turn2ArcParams`, `updatePitchPose`,
`pyawPose`, `updateTailCadence`, `farReefCapY`, `targetBucketArt`; two new definitions. The follow-up
`ba40a0a` inverted the pitch sign: `pitchDeg = -p.dir * f.face * p.rung`, because Roku's
`DrawRotatedObject` rotates counter-clockwise for a positive angle while the bake assumes the other way.

**What proves it.** `tools/sim/fish_motion_laws.py`, 950 lines, wired as gate stage
`fish-motion-laws`. It carries a named law for the fix, `FM07-PITCH-SIGN`, which checks the sign
against real pixel `noseY` versus `tailY` rather than against the formula, so a re-inversion fails.

**Evidence gap.** Pixels: the law suite is the evidence; the on-screen banking verdict is VERIFY-46's
open item, waiting for a person at the TV.

**Tickets.** None new. The pitch fix is confirmed present in the bytes on the device by extracting the
deployed archive and grepping it (see `docs/APPROVALS.md` row 57).

---

## Lane 2 - the art library (`lib_boot.brs`, `lib_sha256.brs`, `lib_fetch.brs`)

**What changed.** This is the download-and-verify path. `lib_sha256.brs` is new: 171 lines, eleven
definitions (`sha256BytesHex`, `shaCompress`, `shaSchedule`, `shaKTable`, `shaIVTable`, `add32`,
`rotr32`, `shr32`, `xor32`, `shaHexWords`, `sha256Hex`), i.e. SHA-256 written in BrightScript.
`lib_boot.brs` gained ten definitions around the cache (`libCacheRoot`, `libCollectManifestEntries`,
`libManifestCompatible`, `libPruneEvictedIndex`, `libResetCache`, `libEnsureParentDirs`). `lib_fetch.brs`
owns `libPlanFetch`, `libFetchFile`, `libSyncLibrary` and an `adler32Hex` helper.

**What proves it.** Three wired stages: `lib-fetch-brs` (`lib_fetch_test.py`, 326 lines), `lib-e2e`
(`lib_e2e_test.py`, 428 lines, the most control-shaped vocabulary of the set at 11 matches) and
`lib02-s3b-sim` (`lib02_s3b_sim.py`, 367 lines). A green `--deploy` run also boots the runtime offline
through `brs-node`, so a file that will not parse cannot ship.

**Evidence gap.** None found for the digest itself, and my first draft of this report said otherwise.
See the correction below.

**CORRECTION, measured before publishing.** The draft ticketed "prove the BrightScript SHA-256 against
published vectors on the device runtime" after reading only the three files named above. Re-checked:
that proof already exists and is wired as gate stage `sha256-brs`. `tools/sim/sha256_brs_test.py` builds
a minimal standalone zip (manifest + `source/sha256.brs` + a generated `Main`), runs it under
`npx -y brs-node`, and judges every `SHAKAT <label> <hex>` line byte-exact against Python `hashlib`,
including the published vectors `""` -> `e3b0c44298fc1c14…` and `"abc"` -> `ba7816bf8f01cfea…` plus a
262,144-byte stress string, with the wall time recorded. So this lane is the best-covered one in the
window, not an open question, and the ticket is withdrawn. The lesson is the one the repo already has
in writing: grep for the instrument before claiming it is missing.

**Tickets.** None. The remaining honest gap is only that no *real* library download has been witnessed
on the device end to end, which is LIB-02's own lane record rather than a new defect.

---

## Lane 3 - settings and credits (`settings.brs`)

**What changed.** The SceneGraph settings screen: `RunScreenSaverSettings`, `aquariumAppVersion`,
`aquariumCreditsLine`, `aquariumCreditsLines`, `aquariumFormatItemLabel`, 14 hunks, +106/-34. This is
the file that decides what a person sees under Settings - Theme - Screensavers.

**What proves it.** Gate stage `settings` (`tools/sim/settings_test.py`, 310 lines, grown by +20 in
`0da7b95`).

**Evidence gap.** The deploy gate itself prints `MANUAL CHECK REQUIRED: Settings > Theme > Screensavers -
confirm 'Aquarium' is listed and selected`, because Roku exposes no picker-list API. That line has been
in the log for every install today, and nobody has answered it: the TV was never watched through the
picker. It is the same open item as VERIFY-46's on-screen witness, and it is why a channel that cannot
be launched remotely still needs the human.

**Tickets.**
- **SET-01: answer the picker-list manual check on `.158`** (one screen, one photo). Blocks calling
  build 46 or 47 "in use" rather than "installed".

---

## Lane 4 - scene light, plants and the reef (`environment.brs`, `main.brs` scenery hunks)

**What changed.** `environment.brs`: `buildSwayPP`, `swayItemFps`, `planktonRegionIdx`,
`syncPlanktonDepthTiers`, `updateCaustics`. `main.brs` scenery side: `initScenery`, `updateScenery`,
`modulatedCopy`, `mirrorSheet`, `scaledSheet`, `bitmapBytes`, and the newest commit on the tree,
`2e8d599`, which removes the double-premultiplied-alpha dark line on `mid_reef`.

**What proves it.** Gate stage `environment-laws` (`tools/sim/environment_laws.py`, 501 lines). The
alpha-line fix is a rendering fact, so its real proof is pixels: the law suite cannot see a seam.

**Evidence gap.** VERIFY-46 already covers the reef-base pockets. The `mid_reef` seam fix has no
captured frame yet, and it is exactly the class of defect the quality-loop law cares about (no
decorative plane edge may end inside the frame). Build 47 is also **not deployed**, so nobody has seen
the fix on a screen.

**Tickets.**
- **REEF-07: capture a before/after still pair for the `mid_reef` alpha seam** at the same camera and
  phase, panel-verified by eye before it is quoted anywhere.
- **DEPLOY WORD NEEDED for build 47** (already on the board): the stick runs build-46-at-HEAD, md5
  `b30e9f0176e981f0ea7e645adc9ac04c`.

---

## Lane 5 - runtime shell and dev console (`main.brs` shell hunks, `lib_dev_transport.brs`)

**What changed.** `main.brs`: `runAquarium`, `sceneMaintenance`, `cleanerSkin`. `lib_dev_transport.brs`:
`libDevGetBytes`, +21/-7 - the debug-console byte transport that produced the runtime witness lines
(`fps=58.9`, `fish=24`) quoted in the approval rows.

**What proves it.** Gate stage `cleaner-behavior` (`cleaner_behavior_test.py`, 750 lines, rebuilt in
`0da7b95`), plus the offline `brs-node` boot inside the deploy gate. The dev transport is
debug-build-only, which is why it never reaches a Store build.

**Evidence gap.** The runtime witness proves the channel boots and animates at 58.9 fps with 24 fish.
It does not prove anything about how it looks, which is the distinction VERIFY-46 recorded.

**Tickets.** None new. Note for the record: `0da7b95` repaired `cleaner_behavior_test.py` itself, so
the suite was broken before that - which is worth one line of suspicion about how many green runs
precedes it were vacuous. A suite that cannot run must fail the gate loudly rather than pass, and it is
worth checking that it now does.

---

## Cross-lane summary

- **Wiring:** all five lanes have a named stage in `tools/check_all.py`, measured above. Good.
- **Pixels:** two image artifacts exist for the whole window across eight runtime files. That is the
  complaint that opened VERIFY-48, and it is still true; on-device frames are the missing evidence for
  lanes 4 and 5.
- **Controls:** `sha256-brs` is the strongest instrument in the window: published vectors, a
  262,144-byte stress string, byte-exact against `hashlib`, executed under `brs-node` rather than
  re-implemented. `lib_e2e_test.py` and `cleaner_behavior_test.py` carry real control vocabulary
  (11 and 9 matches). `fish_motion_laws.py` and `settings_test.py` score 1 each, though `fish_motion_laws`
  does contain a named pixel law for its fix, so a low count is a prompt to look, not a verdict. No
  lane is claimed as untested on the strength of a word count, and one claim of mine was refuted that
  way (lane 2).
- **Open human items from this round:** V-50 (the halo rule), V-46 (the on-screen witness), and a
  deploy word for build 47.
