# Mesh-backed fish POC (yellow tang)

This is a rendering experiment, not a shipped app change. It tests whether real
geometry can improve on the single side-profile photograph without requiring
runtime 3D on the Roku.

`yellow_tang_poc.py` builds a real mesh with body depth, tail stock, dorsal and
anal fins, a separate pectoral fin, and eyes on both sides. A small NumPy
software renderer provides:

- z-buffered triangles and an orthographic camera;
- smooth interpolated vertex normals and diffuse/specular lighting;
- transparent fin materials;
- lateral swim deformation and pectoral movement;
- side, three-quarter, front, and eight-frame turning views.

No Blender, OpenCV, OpenGL, or extra Python dependency is required.

```bash
python tools/fish-mesh/yellow_tang_poc.py
```

Outputs are written to `dist/fish-mesh/`; the comparison is
`docs/devlog/21-yellow-tang-mesh-poc.png` and the turn preview is
`dist/fish-mesh/turn.gif`.

## Official Blender iteration

`blender_yellow_tang.py` builds the same species with smooth UV-sphere geometry,
procedural scale texture, shape-key swim deformation, transparent fins, and
Cycles lighting. `compose_blender_preview.py` assembles the comparison and GIF
with system Pillow. The official Windows x64 ZIP is downloaded from
[Blender's release directory](https://download.blender.org/release/Blender5.2/)
into ignored `dist/` storage and verified against the published SHA-256.

```bash
./dist/blender/blender-5.2.3-windows-x64/blender.exe -b --python tools/fish-mesh/blender_yellow_tang.py
python tools/fish-mesh/compose_blender_preview.py
```

The comparison is `docs/devlog/22-yellow-tang-blender.png` and the turn preview
is `docs/devlog/22-yellow-tang-blender-turn.gif`.

## Assessment

The POC demonstrates real volume and changing perspective. It is not yet an art
improvement over the current photo in a static side view. The body anatomy,
snout, fin shapes, material detail, and photographic scale texture still need
work. The next iteration should improve those rather than immediately adding
runtime view switching.

## Budget for a later runtime integration

- One 110×80 four-frame view: 137.5 KiB decoded.
- The same view across near/mid/far buckets: about 257 KiB.
- Current + neighboring view cache: about 514 KiB per species, before transition
  duplicates or another species turning.
- Palette PNGs should control the zip size, but no packaged sprite sheets are
  included in this POC.

A later integration should lazy-load only the current and neighboring views,
limit simultaneous turns, and use the silhouette-transition tooling from PR #24.
Do not load every yaw angle for every species.

Research background: Jim Sachs describes Lightwave objects, photographed fish
and coral, and C++/DirectX in the [AmigaLove interview](https://www.amigalove.com/viewtopic.php?t=1618).
The [official FAQ](https://www.serenescreen.com/faq.html) documents the polygon
wireframe mode. The exact Roku renderer and skeletal rig are not public.
