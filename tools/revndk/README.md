# revndk — a community NDK for Roku, rebuilt by reverse engineering

**Status: phase 2 (deliverables) - headers + recipe exist, corpus hunt
continues.** Spun up 2026-11-08 right after
DEVLOG 18y closed the question "why can't a channel do 3D": the platform
renders real-time GL fine (Aquatic Life proves it); only the *channel API*
is denied the GPU, and the two official doors (partner NDK, the IDK) are
NDA-only and firmware-blocked since OS 12.5. The IDK proves the wall is one
software gate: an ELF binary + `libEGL/libGLESv2` + a launch check. This
project's goal is to document and rebuild **our own SDK around that same
wall from the outside** - headers, ABI, launch protocol - with REA
(`tools/re/`) as the instrument.

## What "our own NDK" means (deliverables)

1. **API inventory** (the honest one): every EGL/GLES2/`roku_*` symbol and
   data structure a Roku-native app actually links against, recovered from
   real binaries, written up as C headers under `include/` - mirroring what
   IDK shipped in `platforms/Roku4/include`.
2. **App-package format**: what a `squashfs.bin` IDK app really is
   (manifest, `main.brs` stub, ELF layout, quota fields), documented from
   the sample apps that still exist on GitHub.
3. **Toolchain recipe**: an ordinary `arm-*-linux-gnueabi` cross-GCC pinned
   to the right glibc, plus headers from (1), building ELFs the same way -
   no Roku-proprietary toolchain redistribution (see boundaries).
4. **Launch-path analysis**: exactly how current firmware refuses IDK apps
   (the 12.5 gate), documented from the IDK-era samples vs the device.

## Boundaries (non-negotiable)

- **No DRM or content-protection circumvention.** We study the *graphics*
  stack. Widevine/HDCP/OTA signature schemes are out of scope and we do
  not treat secure boot as a puzzle to pick: running unsigned code on the
  stick likely remains impossible, and that is the honest wall.
- No Roku-copyrighted code or headers copied anywhere - clean-room writeups
  and redeclared symbols only, the way the community wrote `rokutools` and
  the SuperPlay port.
- Even a perfect NDK port still could not become the product (a sideloaded
  native binary cannot ship in the Channel Store) - same conclusion as
  18q-18y. This is an engineering-archaeology track that feeds the WebGL
  branch and our understanding, not the store channel.

## Raw materials found (2026-11-08)

- **IDK sample apps that still exist in public** - real ELFs to analyze:
  `Matt-Moores/Roku_IDK_shaders` (28 GLES2 shader demos, `*.squashfs.bin`),
  and IDK-built engine apps like `cdoty/SuperPlayExtended` (source, EGL
  init on Roku, textbook). Primary phase-1 targets.
- **Roku's official OSS firmware drops** - `tools/revndk/roku_oss.py`
  walks them; see `docs` below. Survey result: **every drop is third-party
  GPL packages only** (ffmpeg, busybox, libyuv, freetype...). No kernel, no
  u-boot, no Roku-proprietary graphics code (checked v15.2.0 SS4K_2019 /
  Ultra_2020 / TV_Damon). So the OSS channel cannot supply the GL stack -
  it is the least interesting shortcut that doesn't work.
- **Legacy OTA hosts are dead**: `theroku.com` is parked, `updates.rok.com`
  does not resolve. Finding a live firmware source for the *proprietary*
  userspace (the `spark`/windowing compositor and EGL wrapper the channel
  API sits on) is phase 3 and the hard part.
- **IDK tarball itself** (`10.5.517-IDK.tar`, ~165 MB, GCC 10.3
  `arm-roku-linux-gnueabi` + headers): nobody has publicly reported a
  preserved copy since the 2023 takedown. Hunting one (Wayback of the
  download URL, firmware-archive mirrors) is phase 1b; one tarball found
  collapses most of deliverables 1-3 instantly.

## Findings log

- 2026-11-08 **saw the production app itself.** With ECP permissive,
  Aquatic Life (123095 v3.1.25) was found installed on the 3830R and
  launched by ECP: the screen renders real-time **three-dimensional**
  fish (user-observed), `/query/media-player` stays `state="none"`
  (video decoder untouched), and the app ignores all remote keys
  including ECP-injected Home - the same input-deaf signature as the
  sideloaded IDK demo in §18ab. `type="appl"` in the listing, native in
  behavior: §18y's NDK conclusion, now directly observed. Package
  extraction is impossible over every firmware HTTP surface (all 404)
  and out of charter by any other means - the pro engine stays behind
  its signature, correctly. DEVLOG §18ad.

- 2026-11-08 **phase 2: the deliverables exist, and the corpus hunt hit
  paydirt of the archival kind.** (a) `include/` now carries the community
  NDK headers - stock Khronos `KHR/EGL/GLES2` (MIT, vendored by
  `fetch_khronos.py`) plus `roku/RokuInput.h`, a clean-room reconstruction
  whose *filename and include path are the real ones*, recovered from the
  public SuperPlayExtended port (`#include <roku/RokuInput.h>`). (b) That
  same repo preserved Roku's own build system (`Roku4.mk`, `rules.mk`,
  `Makefile.roku`, kept in gitignored `idk-build/`), which yielded the
  complete toolchain + packaging recipe (`toolchain-recipe.md`): GCC 10.3
  `arm-roku-linux-gnueabi`, `-mcpu=cortex-a9 -mthumb`, fixed-load
  `ET_EXEC`, `mksquashfs_roku -force-uid 499 -comp gzip` + `paxctl`,
  argv-from-`idk.start()` runtime contract, SIGTERM on background. Note
  the link line says `-lRokuIDK` while the 2023 demo ELF records
  `libRokuNDK.so` - the library got renamed between SDK releases.
  (c) Roku's current developer site config (probed live) still contains
  the IDK's corpse: `roku.idk.enabled=false` and `toolkit.idk.bucket=
  roku-idk` - the tarball's S3 bucket, which exists and returns
  AccessDenied for everything (no public objects, no wayback captures of
  it). (d) A contemporaneous third-party guide documents the tarball
  anatomy: `samples/{gles2,remote,sfx,video,video-drm}` +
  `platforms/Roku4/{include,lib,toolchain}` + `bin/{mksquashfs_roku,
  paxctl}`, ~165 MB, `persist_quota` capped at 50 MB. So the full IDK
  native API was input **+ PCM audio + video (+ Widevine hooks)** - the
  seven-function inventory is corrected as the graphics-only subset; the
  audio/video headers die with the un-preserved tarball (and video-drm
  stays out of scope per the charter anyway). (e) Archived-forum threads
  corroborate the toolchain (`.../toolchain/bin/../lib/gcc/arm-roku-linux-
  gnueabi/10.3.0/...` error text) and confirm distribution semantics: IDK
  `squashfs.bin` files were **not device-locked** - sharing the binary was
  the intended distribution model, which squares with our §18ab finding
  that today's firmware still installs third-party-signed IDK packages
  sight unseen.
- 2026-11-08 **gate experiment - watched 15.3.4 refuse the native start.**
  The real `idk_ShaderDemo_1.squashfs.bin` was sideloaded to the 15.3.4
  stick via the stock installer (`probe_idk_gate.py`, observation only).
  Result: the installer **accepts** the package ("Install Success",
  `fileType:"squashfs"`, stored nvram); the channel shell auto-launches
  and holds the foreground indefinitely (50+ s, survives `/launch/dev`
  relaunch); the screen shows the app's own splash PNG (extracted from
  the package, matched against the TV), i.e. **the native app never
  starts**; all input into it is dead (FF/RW inert, ECP-injected
  Back/Home/OK inert, only physical-remote Home exits). So the "12.5
  launch check" is not an install- or launch-refusal: the shell runs and
  the `roIDK` handoff silently never hands off. (Firmware-console capture
  would name the mechanism; `/dev/input` + `/inspector-control` are 404
  in ECP limited mode - future probe behind a Settings flip. Slot was
  returned to the aquarium build afterwards. DEVLOG §18ab.)
- 2026-11-08 **phase 1: the first API inventory exists.** The IDK shader
  demos (kept out of git under `apps/`) were unpacked with
  `unsquash_lite.py` (the images are squashfs-4-ish, zlib, 128 KiB blocks;
  the table pointers sit off the documented v4 offsets, so the tool
  discovers tables and zlib-stream chains empirically) and their ELF was
  parsed with `elf_api.py` - no Ghidra needed for this layer. The whole
  native-app surface: ELF32 ARM, `ET_EXEC`, interpreter
  `/lib/ld-linux.so.3`, DT_NEEDED `libc / libpthread / librt / libdl /
  libstdc++ / libEGL / libGLESv2 / libz / libRokuNDK / libgcc_s`. Roku's
  own contribution to that list is exactly seven C functions, all input:
  `RokuInputContext_{create,getEvent,hasEvents,release}` and
  `RokuInputEvent_{getType,getButton,release}`. Everything else is stock
  EGL (10 calls) and GLES2 (36 calls) - see `api_inventory.md`. The same
  binary is inside all three demos; the "SDK" for a community NDK is
  therefore two stock Khronos headers plus a 7-function input header.
- 2026-11-08 the IDK launch protocol, read out of a real app package:
  the squashfs contains an ordinary SceneGraph channel skeleton whose
  `main.brs` is one statement - `CreateObject("roIDK")` then
  `idk.start("pkg:/snakeMod", [])` - and the manifest carries the IDK-only
  fields `idk_app_path=/sample-remote`, `splash_min_time`,
  `screensaver_disabled`, `suppress_poor_connection_hud`. So: channel
  shell + BrightScript bridge object + native ELF, firmware-gated since
  12.5. No video/DRM libraries in these samples (the IDK `video` samples
  would add more; they are the missing half of the phase-1 corpus).
- 2026-11-08: OSS page is a JS app; JSON API is
  `https://www.roku.com/ossfiles/api/1.0/getFilesInfo?folderPath=...`
  (no auth; deep paths return the full tree - walk it). Downloads are
  objects under `https://roku-oss-prod.s3.amazonaws.com/oss-files/...`;
  bucket listing 403s, object GETs are open. Each platform drop:
  `MANIFEST.txt`, `licenses/`, `sources/<pkg>.tar.zst`. Manifest headers
  show drops are produced by an internal TeamCity job
  (`FirmwareTools_OssExportR1300`); the v15.2.0 folder carries a
  "v15.0.0" manifest header generated 2026-06-12.
- Versions available: v9.4.0, v10.x, v11.x, v12.x, v13.x, v14.x, v15.0-15.2
  - i.e. Roku still ships source drops for the 3830R's whole generation,
  but only of GPL components (that itself tells us the firmware *is*
  ordinary ARM Linux userland + proprietary graphics/app layers).

## Layout

- `roku_oss.py` - browse/download the official OSS drops (see `--help`).
- `fetch_idk.py` - download the surviving IDK sample apps into `apps/`.
- `fetch_phase2.py` - phase-2 corpus pull: Roku's preserved build files
  (from the public SuperPlayExtended repo) into `idk-build/`, Wayback CDX
  sweep, archived-forum recon.
- `fetch_khronos.py` - vendor the stock Khronos headers into `include/`.
- `unsquash_lite.py` - unpack an IDK `squashfs.bin` (stream-chain reader).
- `elf_api.py` - dump DT_NEEDED + per-library import inventory of an ELF.
- `extract_assets.py` - slice manifest/shaders/icons out of a data region.
- `api_inventory.md` - THE phase-1 deliverable: the recovered API surface.
- `probe_idk_gate.py`, `probe_gate_launch.py`, `probe_gate_syslog.py` -
  observation probes for the IDK launch gate on the stick (DEVLOG §18ab).
- `probe_dev_idk.py` - grep Roku's live developer site config for IDK
  artifacts (found the kill-switch flag + bucket name).
- `manifest_v1520.txt` - saved copy of the v15.2.0 MANIFEST (survey proof).
- `include/` - the community NDK headers: `KHR/ EGL/ GLES2/` (Khronos MIT,
  via `fetch_khronos.py`) + `roku/RokuInput.h` (clean-room reconstruction
  at the SDK's real include path).
- `toolchain-recipe.md` - how an IDK app was built and packaged, written
  up from public artifacts (phase-2 deliverable).
- `apps/`, `idk-build/` (gitignored) - analyzed sample packages, unpacked
  ELFs, and Roku-copyrighted build files kept for study only.
