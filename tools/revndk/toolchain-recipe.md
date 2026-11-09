# The IDK build + packaging recipe (clean-room writeup)

What it took to turn C++ into an installable `*.squashfs.bin`, documented
from public artifacts: the demo packages we unpacked (§18aa), the public
MIT-licensed port `cdoty/SuperPlayExtended` (whose `Roku/Roku4.mk`,
`Roku/rules.mk` and `Makefile.roku` are Roku's own build files preserved
in a third-party repo), and our own re-unpacking. Facts only; no Roku
build code is duplicated here (the analysis copies live in the gitignored
`idk-build/`).

## Toolchain

The IDK tarball (10.5.517) carried a multilib GCC 10.3 cross toolchain,
prefix `arm-roku-linux-gnueabi-` (`gcc/g++/ar/as/ld/objcopy/strip/ranlib`).
Target flags visible in preserved makefiles:

    -mcpu=cortex-a9 -mthumb -fvisibility=hidden -fdata-sections -ffunction-sections
    -std=c99 / -std=c++11 -DROKU

matching the device ABI we measured (ELF32 ARM, `ET_EXEC` - fixed load
address, interpreter `/lib/ld-linux.so.3`). Link line: `-Wl,--gc-sections
--copy-dt-needed-entries --allow-shlib-undefined --no-as-needed` plus
`-lc -lpthread -lrt -ldl -lstdc++ -lz`, against the sysroot `lib/` that
holds `libEGL.so libGLESv2.so libz.so libRokuNDK.so` (the last one only
in the SDK sysroot - retail firmware never shipped it; that is precisely
the library the 12.5 gate orphaned).

## Runtime contract (observed from public sample code)

`idk.start("pkg:/<BINARY>", [args])` execs the ELF with the arg array as
argv strings - SuperPlay passes `[width.ToString(), height.ToString()]`
and its `main()` treats argc==3 as (w, h). The firmware terminates
backgrounded native apps with **SIGTERM** (samples install a handler that
sets an exit flag rather than killing outright). Link flags: stock
`-lEGL -lGLESv2 -lz` plus the IDK library; note the public-era link line
uses `-lRokuIDK` while our analysed 2023 demo binary records
`libRokuNDK.so` as its DT_NEEDED - the library was renamed between SDK
releases, another sign the NDK surface was small enough to shuffle freely.
Manifests: SuperPlay's carries `idk_app_path=/SuperPlay` (the binary
name), while the shader demos kept `/sample-remote` - a default copied
from the `remote` sample, not a meaningful value.

## Package layout (observed in our unpacked demos)

    <name>.squashfs.bin
      manifest            title=..., plus IDK-only: idk_app_path=<arg>,
                          splash_screen_hd/sd, splash_min_time,
                          screensaver_disabled, suppress_poor_connection_hud
      main.brs            sub Main(): CreateObject("roIDK")
                          idk.start("pkg:/<binary>", [args...])
      source/             icons, splashes (246x140/290x218/720p/480p)
      <binary>            the ARM ELF (name passed to idk.start)

`idk_app_path=/sample-remote` in the demo manifests is a second,
path-flavoured field the firmware used to classify the package; the actual
executable always came from the `idk.start("pkg:/...")` argument.

## Packaging command

    mksquashfs_roku <staged-dir> <out>.squashfs.bin \
        -force-uid 499 -force-gid 499 -noappend -comp gzip

`mksquashfs_roku` is a Roku build of squashfs-tools (uid/gid 499 = the
channel user). It explains everything our `unsquash_lite.py` found the
hard way: gzip (chained bare zlib streams), 128 KiB blocks, and Roku's
nonstandard superblock field placement. A companion `paxctl` tool adjusted
PaX/GRSecurity flags on the binary - ELF-RWE-era hardening housekeeping.

## Building without the tarball (2026, the honest way)

The tarball bucket still exists (`roku-idk` on S3) but returns AccessDenied,
and `developer.roku.com` config now hard-codes `roku.idk.enabled=false` -
so the recipe above cannot be run from official sources any more. Two
realistic build routes for the knowledge to be used:

1. Any ARM32 hard-float/picosecond Linux cross-GCC with glibc ≥ 2.28-era
   `ld-linux.so.3` ABI (Debian `gcc-arm-linux-gnueabi` targets the same
   arch profile); build against the vendored `include/` here; link
   `-lEGL -lGLESv2 -lRokuNDK` only for a *dlopen shim* (see below).
2. Don't ship native at all: the EGL/GLES2 call sequence an IDK app used
   maps 1:1 onto WebGL2-on-EGL paths elsewhere, which is what the WebGL
   branch of this repo does instead.

For input on a modern stick, the channel API equivalent of the seven
functions above is `roInput`/SceneGraph key events - the firmware never
removed *that*; it removed the native hand-off.

## Sanity target

A correct rebuild reproduces the shape we measured: ELF32 ARM `ET_EXEC`,
base `0x10000`, DT_NEEDED `libc libpthread librt libdl libstdc++ libEGL
libGLESv2 libz libRokuNDK libgcc_s`, ~160 KB after `strip`. The gate (§18ab)
then ensures it shows a splash screen and nothing else on 15.x - which is,
finally, a *complete* characterization of the wall.
