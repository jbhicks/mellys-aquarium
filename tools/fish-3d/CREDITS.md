# fish-3d pipeline credits and licenses

The v0.18.1 yellow tang is rendered offline from two openly-licensed inputs:

| Asset | Source | License |
|---|---|---|
| Yellow tang sculpt (`models/yellow_tang.glb`) | [Sketchfab: "Yellow Tang" by arwenrivendell](https://sketchfab.com/3d-models/yellow-tang-9c25121d214a4746b9b51df85e329a51) — also the geometry base for the convict and Achilles tang skins | [CC Attribution 4.0](http://creativecommons.org/licenses/by/4.0/) |
| Orange-lined triggerfish sculpt (humuhumu body) | [Sketchfab: "Orange Lined Triggerfish" by MTSUichthyology](https://sketchfab.com/) | [CC Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Stylized parrotfish sculpt (parrotfish body, also the inflated base for the stripedbelly puffer) | [Sketchfab: "Stylized Parrot Fish" by SammyCAnimation](https://sketchfab.com/) | [CC Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Copperband butterflyfish sculpt (loaded directly, own textures, WebGL fleet) | [Sketchfab: "Copperband Butterflyfish" by Dsanchez13](https://sketchfab.com/3d-models/copperband-butterflyfish-f96d04dc6ccb4fe4861622ea24fae361) | [CC Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) |
| All skin source images | repo `tools/fish-photo/src/*.jpg` (AI-baked side profiles from Commons references; full license lineage in `references` doc of fish-photo) | CC BY-SA lineage (per file) |
| WebGL reef kit (15 low-poly corals, rocks, arch, fans) - **no longer used**: the cartoon foreground was dropped, and the reef is now the procedural coral kit in `main.js` plus the photogrammetry scan | [Polyfork — Coral Reef kit](https://polyfork.dev/kit/coral-reef-a7128a) (e.g. reef-swim-through-arch-648930, encrusted-reef-boulder-972d95, staghorn-coral-422d23) | Polyfork Free — commercial use, attribution not required, no redistribution of raw files (hotlink only) |
| Scanned boulders (Poly Haven `rock_09` 2K glTF + textures, Git-ignored like the fish GLBs) | [Poly Haven — Rock 09](https://polyhaven.com/a/rock_09) by Jenelle van Heerden | [CC0](https://polyhaven.com/license) |
| Photogrammetry reef (decimated 120k-face GLB, Git-ignored) | [Underwater Coral Reef Photogrametry 3D Scan](https://sketchfab.com/3d-models/underwater-coral-reef-photogrametry-3d-scan-ef94bf857d2a4af5b3691d19d57baaaa) by VIVID REALITY | [CC Attribution 4.0](http://creativecommons.org/licenses/by/4.0/) |
| Scallop shells for the WebGL reef (Argopecten gibbus, PRI 50125; decimated to 18k faces, 18 clones laid out on the sand; Git-ignored) | [Sketchfab: "Argopecten gibbus (PRI 50125)" by Digital Atlas of Ancient Life](https://sketchfab.com/3d-models/argopecten-gibbus-pri-50125-ae909c439e2c42d9a8cce8196513ec9d) | [CC0 Public Domain](http://creativecommons.org/publicdomain/zero/1.0/) |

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
