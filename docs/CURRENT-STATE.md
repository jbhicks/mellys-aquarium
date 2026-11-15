# Current state — handoff for a session move

Last updated 2026-11-15, during a machine transfer. Read
[`docs/AGENT-RUNBOOK.md`](AGENT-RUNBOOK.md) first: it explains how the
implementation sub-agent is run, which gates must pass, and how the Roku is
deployed and witnessed. This file only says **where things stand**.

## Repository

| | |
|---|---|
| remote | `github.com/jbhicks/mellys-aquarium` |
| branch | `feat/fish-integrity-milestone` (not merged to `main`) |
| HEAD at transfer | `8290ed6` docs: route deep-bodied species away from the photo-loft |
| pushed | yes — the branch is level with `origin`; no unpushed commits |
| baseline source build | **v0.25.26** (`manifest` `build_version=26`) |

Everything below is reachable from that commit except the **in-flight work**
listed further down.

## The device (Melly's Roku, 3830R, 192.168.1.158, OS 16.0.4)

| | |
|---|---|
| installed + running | **v0.25.26**, screensaver element `id=dev type=ssvr` |
| package on device | 10,744,199 B, md5 `d3700f5fd979c33422aac389d4c49f7c` |
| repo `dist/aquarium.zip` | 10,744,209 B, md5 `5d3a19ba9d64c64fdaaf20d00b64fd93` |

The two zips are the **same v0.25.26 source** with different zip metadata
(timestamps), which is why `verify_deploy.py` reports a mismatch against the
repo's `dist`. On the new machine: rebuild the package from the committed HEAD
and install that, then witness it — do not treat the 10-byte delta as a
content change.

Runtime witness already captured for v0.25.26 (day phase):
boot `v0.25.26 start ... model=3830X`, **59.8 fps**, `exc=1 roam=1` (the
cleaner's reef walk and the roaming second cleaner both fired), 14 fish,
totalPeakKiB 20,104, availKiB 501,760, zero errors.

**Never `/keydown/PowerOff`** the stick to force a screensaver relaunch: it has
no network wake and strands the device. Let it start on idle, or have the
operator pick it in Settings → Theme → Screensavers.

## State of the product

- Fleet gate **`fish_gate --photo` is ALL GREEN** for the first time in its
  history, including the new identity-mark stage.
- Shipped milestones tonight: v0.25.14 (tang turn loop), v0.25.15 (dapple
  caustics), v0.25.16 (sand/reef edge + contact), v0.25.17 (scanned brain
  coral), v0.25.18 (scanned Pavona plate), v0.25.19 (per-instance plant
  timing), v0.25.20 (cleaner reef walks + roaming second cleaner),
  v0.25.21–23 (tang-family geometry fitted to each species' own photo),
  v0.25.24 (spotfin reference re-cut), v0.25.25 (puffer larger cell),
  v0.25.26 (cleaner larger cell).
- Known open items, in the order they were queued:
  1. **v0.25.27** — scanned foreground lobe coral + limu de-duplication
     (in flight at transfer).
  2. **v0.25.28** — hold the spotfin out of the active roster. The human sees
     it as "messed up"; the cause is the **photo-loft** route (a side photo
     inflated by an image-column thickness law), which turns a deep-bodied
     butterflyfish into a rounded disc. Rebuild later by **direct-2D cut-out**
     so the outline is the animal's own.
  3. **Colourful species** — reference audit for green/blue-green chromis,
     Pacific sergeant, goldbelly damsel, pyramid butterflyfish and one magenta
     option; then the first implementation, direct-2D route, full gate set.
  4. **REEF-05 reef layering** — per-band density baseline, then the staged
     replacement ladder (finger-coral tubes → sponges → urchins → cauliflower
     → far-band silhouettes).

## Git-ignored artifacts (≈1.2 GB — they do NOT travel with git)

**These now also live on the shared drive** at
`\\192.168.1.49\media\roku-aquarium` (mapped `Z:\roku-aquarium`), with a
verifier and one-command restore:

```powershell
python tools/verify_artifact_bundle.py --bundle Z:\roku-aquarium --repo .
python tools/verify_artifact_bundle.py --bundle Z:\roku-aquarium --repo . --restore
```

Bundle layout and the incident that forced it: `docs/ARTIFACT-BUNDLE.md`.

| path | size here | why it matters |
|---|---|---|
| `tools/fish-3d/build/gltf` | 655 MB | full-quality fish GLBs (film + LOD sources) |
| `tools/fish-3d/models` | 128 MB | upstream CC-BY sculpts |
| `tools/webgl/assets/reef` | 393 MB | reef/coral scans used by the hero replacements |
| `tools/fish-photo/plants/cut` | 6 MB | plant cut-outs — **regenerated 2026-11-15 and now in the bundle** |
| `tools/webgl/shots` | 3.2 GB | render captures — evidence only, disposable; only the needed masters are bundled |
| *(bundle only)* `studio-lod-undecimated` | 74 MB | the undecimated tang LODs that fixed the studio pinholes |

On the new machine either **restore from the bundle** (preferred) or
regenerate with the documented scripts; the INCIDENTS #6 law requires the copy
when a tree is cloned. Without them the device-side work is unaffected (the
channel ships only `images/`), but **art re-bakes cannot run**.

Temp evidence directories (stills, GIFs, AB pairs) live under
`C:\Users\joshu\AppData\Local\Temp\opencode\…` and are **not** in git; the
durable record is the per-milestone evidence JSON under `tools/sim/` and
`tools/fish-render/scenery/`.

## Blockers and landmines found during the transfer

1. **The photo-plant cutouts are missing from the repo *and* from this
   machine.** `tools/fish-photo/plants/cut/*.png` is git-ignored and was never
   present here, so any full scene build crashes. Regenerate them first:

   ```bash
   sh tools/fish-photo/cut_plants.sh   # cutout.py --transl 1 --pad 4 --no-fill
   ```

   Then prove them: the `REEF_LOBE=0` build must reproduce
   `mid_reef` sha `16da1685b14175cd1d6195be2ac1e7298d291bfeac655cc15bb040b642daec60`.
   If the regenerated cutouts are not byte-stable against the shipped layers,
   **stop and report** — a non-reproducible build must not be trusted.
2. **Render masters live in the git-ignored shots tree.** The canonical lobe
   render was `tools/webgl/shots/coralco-can-y030.png` (1.7 MB, git-ignored).
   A tracked copy now exists on the WIP branch as
   `tools/fish-render/scenery/sources/coral_lobe_hero_master.png`; prefer
   tracked masters from now on.
3. **The shot server needs base64 text bodies.** A raw-blob POST lands as a
   0-byte file, and zombie duplicate listeners on port 8082 silently swallow
   POSTs.

## In-flight work (parked on a WIP branch, not promoted)

`wip/lobe-hero-v27` (pushed) holds the scanned foreground lobe coral: the
`REEF_LOBE` lever, the `build_scene.py` wiring, the candidate sprite + sidecar,
and the tracked master render. **No gate has been run and the art swap is NOT
promoted** — the determinism proof crashed on the missing cutouts above. Resume
by regenerating the cutouts, proving `REEF_LOBE=0` reproduces the shipped
`mid_reef`, then running the candidate through the floor/caustic gates and a
simulator A/B before any promotion.

`tools/deploy_roku.py` is now complete and on the feature branch: it verifies
package identity **without** needing the screensaver running, prints the exact
one-line action that starts it, and with `--witness[=MIN]` waits a bounded time
for the screensaver element and then runs the runtime witness. It never
power-cycles the stick, and "timed out waiting for the screensaver to start"
exits 2 — installed but not witnessed, not a failure.

## First commands on the new machine

```powershell
git clone <remote> && git checkout feat/fish-integrity-milestone
python -c "import numpy, scipy, PIL; print('py ok')"; node --version
sh tools/fish-photo/cut_plants.sh                 # regenerate the plant cutouts (blocker 1)
python tools/preflight.py --require screensaver_private=0
python tools/webgl/pilot/fish_gate.py --photo
python tools/fish-render/scenery/caustics_gate.py
python tools/fish-render/scenery/floor_gate.py
python tools/package.py
python tools/deploy_roku.py --witness=8
```

A green tree on arrival is the baseline; anything red predates the new
session.
