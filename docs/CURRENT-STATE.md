# Current state — handoff for a session move

Last updated 2026-11-17. Read
[`docs/AGENT-RUNBOOK.md`](AGENT-RUNBOOK.md) first: it explains how the
implementation sub-agent is run, which gates must pass, and how the Roku is
deployed and witnessed. This file only says **where things stand**.

## Repository

| | |
|---|---|
| remote | `github.com/jbhicks/mellys-aquarium` |
| branch | `main` |
| HEAD | current worktree |
| pushed | yes — `main` and `feat/fish-integrity-milestone` are at `904b048` |
| baseline source build | **v0.25.28** (`manifest` `build_version=28`) |

## The device (Melly's Roku, 3830R, 192.168.1.158, OS 16.0.4)

| | |
|---|---|
| installed + running | **v0.25.27**, screensaver element `id=dev type=ssvr` |
| pending | **v0.25.28** — source is promoted; deploy on next screensaver start |

**Never `/keydown/PowerOff`** the stick to force a screensaver relaunch: it has
no network wake and strands the device. Let it start on idle, or have the
operator pick it in Settings → Theme → Screensavers.

## State of the product

- **2D sim/screensaver:** central reef arch/gateway with pink/cyan coral
  pinnacles, bridge, and swim-through valleys is now in the scenery bake.
  Fish colours pop at the 1.20× saturation boost; all species look correct,
  swim left/right naturally, and show no cut-off/split/artifact issues.
- **`tools/check_all.py` (quick mode): ALL PASS.**
- **`tools/check_all.py --full`: ALL PASS** (15 pass, 0 fail, 1 n/a for
  brs-sim). The tank stage had failed on `anthias` (too dim under the live
  water rig) and on `raccoon` (the live species was pointed at the
  `raccoon_butterfly_v2` GLB while the shipped sheet came from the original
  `raccoon_butterfly` loft). Fixes applied: capture-time emissive boost in
  `tools/webgl/pilot/capture_fish.js`, live `raccoon` GLB reverted to
  `raccoon_butterfly`, and the temporary 0.54 tone threshold restored to 0.55.
- **v0.25.27 is deployed and witnessed on Melly's Roku.** `verify_deploy.py`
  reports package identity MATCH, runtime screensaver active, boot line
  `v0.25.27 start ... model=3830X`, and **59.8 fps in the daytime phase**.
  `tools/deploy_roku.py` and `tools/verify_deploy.py` now fall back to
  `ROKU_DEV_PASSWORD` and system `curl` when Windows Credential Manager /
  `curl.exe` are unavailable.
- **`feat/fish-integrity-milestone` is merged to `main` and pushed.**
- **Spotfin butterfly held out of the active roster** (`weight: 0` in
  `source/fish_catalog.brs`) until the direct-2D cutout is promoted
  (FISH-ART-05). Current source build is **v0.25.28**.
- Shipped milestones include v0.25.26 (cleaner larger cell) and v0.25.27
  (central reef arch, tank fidelity green). The next pending deployment is
  **v0.25.28** (spotfin held out of active roster).
- **REEF-06 composer is built and candidate C is measured.**
  `tools/webgl/reef_bake.html` + `reef_bake.js` render one composed 3D reef set
  to color/depth/object-ID passes using the fish light rig.
  `tools/fish-render/scenery/composed_reef.py` splits the passes into
  `bg_reef` / `mid_reef` / `fg_left` / `fg_right`, applies `floor_fix.f1_tail`,
  writes the manifest, and reports per-band density metrics.
  - Candidate C (continuous form): `tools/fish-render/scenery/composed_c/`.
    Back ridge at `z ~ -18`, mid-wall as four spaced clusters with open sand
    channels, and modest side foreground frames. Object-group encoding in the
    object-ID high bits; premultiplied tone curve in `composed_reef.py`.
  - `reef_density_probe.py`: candidate C **PASS**.
  - `reef_anchors.py --write`: derived anchors **8/8 hit** after improving the
    derive logic to snap to the nearest reef column.
  - `floor_gate.py`: candidate C passes G1, G1_seam, G3, G4, G5; **FAIL G2**
    (`open_sand_p50` 113 vs calibration 154±4). The mid-wall does not extend
    low enough in the frame, so open-sand pixels in rows 650–660 fall on the
    darker bottom of `sand_floor` instead of inside the mid-reef vertical band.
  - Next: extend `mid_reef` vertical span to cover rows 470–718 like production
    while preserving the open channels, or brighten low-alpha fringes enough
    that the open sand reads at calibration brightness. Then run the extended
    composition probe (depth-order/occlusion + contact-shadow laws) when it
    lands, fix any new defects, and move to production sim A/B.
- Known open items:
  1. **REEF-06** — compose one reef from a single 3D scene (top visual
     priority; two measured candidates need a continuous composition next).
  2. Deploy **v0.25.28** to Melly's Roku and witness.
  3. Scanned foreground lobe coral + limu de-duplication.
  4. Direct-2D cutout for spotfin (FISH-ART-05).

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
