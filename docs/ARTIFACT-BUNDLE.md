# Artifact bundle — the shared drive

The repository tracks code, gates, docs and the shipped art. It does **not**
track its heavy art *inputs*: the fish GLBs, the upstream CC-BY sculpts, the reef
scans, the photo-plant cut-outs, and some render masters. Those are git-ignored
by design, and some of them (the undecimated studio LOD sources, the canonical
hero render masters) only ever existed in a working tree.

They now live on the shared drive so a second machine can be brought up
without re-downloading, re-modelling or re-baking everything.

**Location:** `\\<CANONICAL_HOST>\media\roku-aquarium` (mapped as `Z:\roku-aquarium`)

## Layout

```
Z:\roku-aquarium\
  README.md                     this file
  artifacts\                    the git-ignored art inputs (≈1.2 GB)
    fish-3d-build-gltf\           full-quality fish GLBs (film + LOD sources)
    fish-3d-models\               upstream CC-BY sculpts
    webgl-reef-assets\            reef/coral scans used by the hero replacements
    fish-photo-plants-cut\        photo-plant cut-outs (regenerated 2026-11-15)
    webgl-shot-masters\           tracked render masters (e.g. the lobe hero)
    studio-lod-undecimated\       undecimated tang LODs (the studio pinhole fix)
  evidence\                      review captures, AB pairs, GIFs, sim frames
```

`evidence/` deliberately omits four bulky legacy folders (`aquarium-baseline`,
`aquarium-motion`, `deploy-24`, `deploy-26`) and stray `*.zip` copies: they are
disposable frame dumps and build copies. The durable evidence for every
milestone is committed in the repo as JSON under `tools/sim/` and
`tools/fish-render/scenery/`.

## Restoring on a new machine

> **2026-11-27 note:** the steps below describe the 2026-11 Windows→Z:-bundle
> migration and are historical. On the current Linux canonical tree the
> artifacts already exist; for a new agent **worktree**, use the `cp -a`
> bootstrap of `tools/webgl/coord/README.md` §2, and all work tracks `main`.

```powershell
git clone <remote> && cd roku-aquarium
git checkout feat/fish-integrity-milestone
python tools/verify_artifact_bundle.py --bundle Z:\roku-aquarium --repo .
python tools/verify_artifact_bundle.py --bundle Z:\roku-aquarium --repo . --restore
```

The verifier reports each group (file count and size) and, with `--restore`,
copies it back to its canonical repo path. Restore the plant cut-outs **before**
any scene build: `tools/fish-render/scenery/build_scene.py` crashes without
them.

**Expect a rebuilt scene to differ from the shipped one.** The plant cut-outs
are not byte-stable across environments (a 2026-11-15 regeneration left 1,742
differing pixels — 0.95% of `mid_reef`), the below-frame tail is applied
out-of-band by `floor_fix.py`, and the preview step used a dead path until it
was fixed on 2026-11-15. The procedure, and the containment-diff discipline
that replaces byte-equality, are in
`tools/fish-render/scenery/RESCENE-PROCEDURE.md`: **a rebuild is a candidate;
promotion is always a byte swap of reviewed art.**

## Why this exists (the incident)

On 2026-11-15 a machine transfer nearly lost work: the parked scenery
candidate could not be proven because `tools/fish-photo/plants/cut/*.png` were
git-ignored **and absent from the machine itself**, so the determinism build
crashed before writing a single output byte. The cut-outs were regenerated
from `tools/fish-photo/plants/src/*.jpg` with
`sh tools/fish-photo/cut_plants.sh`, and are now in the bundle.

## House rules for anything heavy

- Prefer **tracked** sources in the repo for anything a future build must
  reproduce (that is why the lobe hero master was copied into
  `tools/fish-render/scenery/sources/`).
- If an artifact must stay git-ignored, add it to this bundle in the same
  commit that starts depending on it.
- Record the bundle path in `docs/CURRENT-STATE.md` whenever the tree's
  reproducibility changes.
