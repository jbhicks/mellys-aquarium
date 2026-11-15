#!/usr/bin/env python3
"""verify_artifact_bundle.py - check or restore the shared-drive artifact bundle.

The aquarium repo tracks code, gates and the shipped art, but its heavy art
inputs are git-ignored (fish GLBs, upstream sculpts, reef scans, plant cutouts)
and some derived masters live only in a working tree. This bundle on the
shared drive carries them between machines.

  python tools/verify_artifact_bundle.py --bundle Z:\\roku-aquarium --repo .
      -> report what is present/missing per group (no writes)

  python tools/verify_artifact_bundle.py --bundle Z:\\roku-aquarium --repo . --restore
      -> copy each group back into the repo at its canonical path

Groups map a bundle folder to a repo-relative destination:

  artifacts/fish-3d-build-gltf        -> tools/fish-3d/build/gltf
  artifacts/fish-3d-models            -> tools/fish-3d/models
  artifacts/webgl-reef-assets         -> tools/webgl/assets/reef
  artifacts/fish-photo-plants-cut     -> tools/fish-photo/plants/cut
  artifacts/webgl-shot-masters        -> tools/webgl/shots
  artifacts/studio-lod-undecimated    -> tools/fish-3d/build/gltf (studio LOD sources)

Exit codes: 0 = all groups present, 1 = something missing or short.
"""
import argparse
import os
import shutil
import sys

GROUPS = [
    ("fish-3d-build-gltf", "artifacts/fish-3d-build-gltf", "tools/fish-3d/build/gltf"),
    ("fish-3d-models", "artifacts/fish-3d-models", "tools/fish-3d/models"),
    ("webgl-reef-assets", "artifacts/webgl-reef-assets", "tools/webgl/assets/reef"),
    ("fish-photo-plants-cut", "artifacts/fish-photo-plants-cut", "tools/fish-photo/plants/cut"),
    ("webgl-shot-masters", "artifacts/webgl-shot-masters", "tools/webgl/shots"),
    ("studio-lod-undecimated", "artifacts/studio-lod-undecimated", "tools/fish-3d/build/gltf"),
]


def walk(root):
    n = 0
    total = 0
    for dirpath, _, files in os.walk(root):
        for f in files:
            n += 1
            try:
                total += os.path.getsize(os.path.join(dirpath, f))
            except OSError:
                pass
    return n, total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True, help="bundle root, e.g. Z:\\roku-aquarium")
    ap.add_argument("--repo", default=".", help="repository root to check against / restore into")
    ap.add_argument("--restore", action="store_true", help="copy the bundle back into the repo")
    ap.add_argument("--min-files", type=int, default=1, help="minimum files a group must carry")
    args = ap.parse_args()

    repo = os.path.abspath(args.repo)
    ok = True
    for name, src_rel, dst_rel in GROUPS:
        src = os.path.join(args.bundle, src_rel.replace("/", os.sep))
        dst = os.path.join(repo, dst_rel.replace("/", os.sep))
        if not os.path.isdir(src):
            print("MISSING GROUP %-24s %s" % (name, src))
            ok = False
            continue
        n, total = walk(src)
        dn, dtotal = walk(dst) if os.path.isdir(dst) else (0, 0)
        verdict = "ok" if n >= args.min_files else "SHORT"
        if n < args.min_files:
            ok = False
        print("%-6s %-24s %4d files %8.1f MB  -> %s" % (
            verdict, name, n, total / 1e6, dst_rel))
        if args.restore:
            os.makedirs(dst, exist_ok=True)
            for dirpath, _, files in os.walk(src):
                rel = os.path.relpath(dirpath, src)
                target = dst if rel == "." else os.path.join(dst, rel)
                os.makedirs(target, exist_ok=True)
                for f in files:
                    shutil.copy2(os.path.join(dirpath, f), os.path.join(target, f))
            print("       restored %s" % dst_rel)
    print("\n%s" % ("BUNDLE COMPLETE" if ok else "BUNDLE INCOMPLETE - see MISSING/SHORT above"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
