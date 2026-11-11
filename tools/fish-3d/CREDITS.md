# fish-3d pipeline credits and licenses

The v0.18.1 yellow tang is rendered offline from two openly-licensed inputs:

| Asset | Source | License |
|---|---|---|
| Yellow tang sculpt (`models/yellow_tang.glb`) | [Sketchfab: "Yellow Tang" by arwenrivendell](https://sketchfab.com/3d-models/yellow-tang-9c25121d214a4746b9b51df85e329a51) — also the geometry base for the convict and Achilles tang skins | [CC Attribution 4.0](http://creativecommons.org/licenses/by/4.0/) |
| Orange-lined triggerfish sculpt (humuhumu body) | [Sketchfab: "Orange Lined Triggerfish" by MTSUichthyology](https://sketchfab.com/) | [CC Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Stylized parrotfish sculpt (parrotfish body, also the inflated base for the stripedbelly puffer) | [Sketchfab: "Stylized Parrot Fish" by SammyCAnimation](https://sketchfab.com/) | [CC Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Copperband butterflyfish sculpt (loaded directly, own textures, WebGL fleet) | [Sketchfab: "Copperband Butterflyfish" by Dsanchez13](https://sketchfab.com/3d-models/copperband-butterflyfish-f96d04dc6ccb4fe4861622ea24fae361) | [CC Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) |
| All skin source images | repo `tools/fish-photo/src/*.jpg` (AI-baked side profiles from Commons references; full license lineage in `references` doc of fish-photo) | CC BY-SA lineage (per file) |
| Spotfin reference photo (`tools/fish-photo/src/spotfin_butterflyfish.jpg`, adopted 2026-11-11 as the stage-7 gate's photo; the earlier NOAA PD candidate was rejected by mask measurement — reef sprawl) | [Commons: "Chaetodon ocellatus, Cuba"](https://commons.wikimedia.org/wiki/File:Chaetodon_ocellatus,_Cuba.jpg) — photograph by Fernando Herranz Martín, Animalandia (Educa Madrid) image 5096 | [GPL](http://www.gnu.org/licenses/gpl.html) |
| WebGL reef kit (15 low-poly corals, rocks, arch, fans) - **no longer used**: the cartoon foreground was dropped, and the reef is now the procedural coral kit in `main.js` plus the photogrammetry scan | [Polyfork — Coral Reef kit](https://polyfork.dev/kit/coral-reef-a7128a) (e.g. reef-swim-through-arch-648930, encrusted-reef-boulder-972d95, staghorn-coral-422d23) | Polyfork Free — commercial use, attribution not required, no redistribution of raw files (hotlink only) |
| Scanned boulders (Poly Haven `rock_09` 2K glTF + textures, Git-ignored like the fish GLBs) | [Poly Haven — Rock 09](https://polyhaven.com/a/rock_09) by Jenelle van Heerden | [CC0](https://polyhaven.com/license) |
| Photogrammetry reef (decimated 120k-face GLB, Git-ignored) | [Underwater Coral Reef Photogrametry 3D Scan](https://sketchfab.com/3d-models/underwater-coral-reef-photogrametry-3d-scan-ef94bf857d2a4af5b3691d19d57baaaa) by VIVID REALITY | [CC Attribution 4.0](http://creativecommons.org/licenses/by/4.0/) |
| Scallop shells for the WebGL reef (Argopecten gibbus, PRI 50125; decimated to 18k faces, 18 clones laid out on the sand; Git-ignored) | [Sketchfab: "Argopecten gibbus (PRI 50125)" by Digital Atlas of Ancient Life](https://sketchfab.com/3d-models/argopecten-gibbus-pri-50125-ae909c439e2c42d9a8cce8196513ec9d) | [CC0 Public Domain](http://creativecommons.org/publicdomain/zero/1.0/) |

## Coral scans for the WebGL reef

Photogrammetry colonies, all CC BY 4.0, downloaded from Sketchfab with
`sketchfab_download.py` and decimated with `tools/webgl/decimate_coral.py`
(the files are Git-ignored; the uids are below so they can be re-fetched).

| model | author | link |
|---|---|---|
| Staghorn coral | RISD Nature Lab | https://sketchfab.com/3d-models/staghorn-coral-8c14ba2dddcb48cb9650e84fb60260e5 |
| Brain Coral | RISD Nature Lab | https://sketchfab.com/3d-models/brain-coral-37189f75c7b64c11ad39f5eca70ad6a9 |
| Rose Brain Coral | RISD Nature Lab | https://sketchfab.com/3d-models/rose-brain-coral-26f4071ad44a41eeb7b179045135522d |
| Pavona Coral | CaptainObvious | https://sketchfab.com/3d-models/pavona-coral-56651863b1a34eaa9f9255716ca7a2df |
| Fan Coral Med | Valery.Li | https://sketchfab.com/3d-models/fan-coral-med-f438cf7717284f9ea70b8fbff89dc836 |
| Fan Coral Cluster Low | Valery.Li | https://sketchfab.com/3d-models/fan-coral-cluster-low-ee315b6063f8472ea4788a75098a2cb5 |
| Soft Coral Set | Kanna-Nakajima | https://sketchfab.com/3d-models/soft-coral-set-256355f15fcb4095af17b75ae572bff0 |
| Coral Piece | Sharon Kunne | https://sketchfab.com/3d-models/coral-piece-bd879158d2c9496fa40eb9a8fd8e75f8 |
| Coral | CaptainObvious | https://sketchfab.com/3d-models/coral-716e5d77c18148b5b92afec420f62bd8 |
| Coral Reef Outcrop | Ben M. Ritt | https://sketchfab.com/3d-models/coral-reef-outcrop-8bc72c9e4575470ea30d1313e48b730c |

Licence for all ten: [CC Attribution 4.0](http://creativecommons.org/licenses/by/4.0/).

Notes:
- The sculpt is untextured geometry; the skin comes from photo projection
  (planar side projection, leveled) plus a painted pupil/catchlight and the
  body gradient fill. No pixels of the sculpt's silhouette art are used.
- CC-BY and CC-BY-SA require attribution: this file is the attribution for
  anything produced by `tools/fish-3d/`. Keep new species entries here.
- The `models/` directory is git-ignored (29 MB binary); the download is
  reproducible with `sketchfab_download.py <uid>` using the token from
  Windows Credential Manager (service `sketchfab`, account `api`).
- Dump model UUIDs into this README when you add species.
