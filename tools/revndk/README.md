# revndk — a community NDK for Roku, rebuilt by reverse engineering

**Status: phase 0 (raw-material survey).** Spun up 2026-11-08 right after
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
- `manifest_v1520.txt` - saved copy of the v15.2.0 MANIFEST (survey proof).
- `include/` (planned) - recovered API headers.
- `apps/` (planned) - analyzed IDK sample packages (kept out of git, large).
