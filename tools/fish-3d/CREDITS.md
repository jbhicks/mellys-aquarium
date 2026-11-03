# fish-3d pipeline credits and licenses

The v0.18.1 yellow tang is rendered offline from two openly-licensed inputs:

| Asset | Source | License |
|---|---|---|
| Yellow tang sculpt (`models/yellow_tang.glb`, 565k tris, high-res geometry) | [Sketchfab: "Yellow Tang" by arwenrivendell](https://sketchfab.com/3d-models/yellow-tang-9c25121d214a4746b9b51df85e329a51) | [CC Attribution 4.0](http://creativecommons.org/licenses/by/4.0/) |
| Side-profile photo reference (`tang_photo_2.jpg`) | [Wikimedia Commons: "Zebrasoma flavescens" by Luc Viatour](https://commons.wikimedia.org/wiki/File:Zebrasoma_flavescens_Luc_Viatour.jpg) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |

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
