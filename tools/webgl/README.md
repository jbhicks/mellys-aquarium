# WebGL aquarium (the 3D proof)

The Roku channel cannot run OpenGL (see DEVLOG §18q/§18r: no GL component
exists on the 3830R and the NDK is partner-only), so the main product stays
baked sprite sheets. This directory is the other half of the bet: the **same
fish, live**, on hardware that does have a GPU - a Shield, a phone, a laptop.

It is not a mock-up. It loads the actual GLB that `tools/fish-3d/render_fish.py`
exports (one mesh, one projected skin, one `fin_s` vertex attribute) and runs
the *analytic* swim wave from the bake in a vertex shader. The Roku gets six
frames per species; this gets continuous motion from the same maths.

```
python tools/webgl/serve.py            # serves the repo on :8081
```

Open `http://<this-machine-ip>:8081/tools/webgl/` on the Shield.

## What is here

| file | what it does |
|---|---|
| `index.html` | the page (import map for the local three.js build) |
| `main.js` | scene, light rig, the six-fish fleet, layered reef, shader, caustics, motion |
| `vendor/` | three.js r1xx module build + GLTFLoader (no CDN, works offline) |
| `assets/sand_tile.png` | seamless sand tile made by `tools/fish-render/scenery/sand_tile.py` |
| `serve.py` | LAN server with the right MIME types, no caching |
| `shot_server.py` | tiny POST receiver used to pull frames out of a headless browser |

## The fleet

Five species, matching the Roku build's live set:

| species | sculpt | units |
|---|---|---|
| yellow tang | `yellow_tang.glb` | shared |
| convict tang | `yellow_tang.glb` + `convict_tang_skin.png` | shared |
| achilles tang | `yellow_tang.glb` + `achilles_tang_skin.png` | shared |
| humuhumu | `humuhumu.glb` | own |
| parrotfish | `parrotfish.glb` | own |
| moorish idol | `moorish_idol.glb` | own (procedural loft) |

The three tangs share geometry and UVs, so only `map` differs. Each sculpt
has its own unit scale; `makeFish()` divides by the measured body length so a
humuhumu is not a speck next to a tang. The humuhumu export carries `s`
tail-first (nose at `-Z`) and the parrotfish skin is labelled `nose: left`
while the photo is nose-right, so those two entries carry `flip: true` /
`flipU: true` respectively; without them both swim tail-first with the eye
on the tail.

Fish now steer instead of ping-ponging down a lane: each fish picks a
waypoint every 6-13 seconds around its home range, steers with limited
turn rate, and banks into the turn (roll) while pitching with climb or
dive. Thrust alternates in burst-and-glide (~1.6-3.6 s power, ~1-2.4 s
coast), and the tailbeat rate follows ground speed. Rocks and tankmates
push the desired velocity aside, so fish work around the reef and each
other instead of crossing on fixed lines.

Fish swim *through* the reef: 20 authored placements (Polyfork free
kit, hotlinked) on an even grid, including a swim-through arch.
Deep and shallow fish take opposite sides of each cluster, and fish
ease to 55% speed within 7 units of a cluster. The two baked
background strips (far haze, mid) remain behind everything.

The GLBs and prepared skins live under `tools/fish-3d/build/` and are
git-ignored (~57 MB total). A fresh clone has to build them first:

```powershell
python tools/fish-3d/prep_fish_skin.py tools/fish-photo/src/yellow_tang tools/fish-3d/build/skins/yellow_tang_skin.png
$env:FISH_RIG="scene"; $env:FISH_MAT="1"; $env:FISH_GLTF="1"; $env:FISH_GLTF_ONLY="1"
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background `
  --python tools/fish-3d/render_fish.py -- yellow_tang tools/fish-3d/build/frames_gl
# repeat for humuhumu and parrotfish
```


## The fish shader

`render_fish.py` exports the rest pose plus a `COLOR_0` vertex attribute:
`r` = "this vertex is fin membrane", `g` = `s`, how far along the body it is
(0 nose, 1 tail). `main.js` turns that into `aFish` and, in `onBeforeCompile`,
replaces three.js's `begin_vertex`:

```glsl
float amp = 0.26 * pow(clamp((s - 0.16) / 0.84, 0.0, 1.0), 2.2) * uLen;
float lag = 0.13 * pow(clamp((s - 0.86) / 0.14, 0.0, 1.0), 1.4);
transformed.x += amp * sin(6.2831853 * (ph - 0.80 * s - lag));
```

That is the same `swim()` from the renderer, so the live fish and the baked
Roku frames are the same animal. The body is also pitched and yawed about its
pivot, exactly like the bake.

The fragment side tints fin polygons with ray striations, and projects the
caustic sheet by world XZ - the same trick the original Marine Aquarium uses
(its `vs.1.1` shaders generate `oT0` from `position.xz` to sample
`Lightplay.dds`; see `tools/re/shaders/`).

## Re-exporting a fish

```powershell
$env:FISH_RIG="scene"; $env:FISH_MAT="1"; $env:FISH_GLTF="1"; $env:FISH_GLTF_ONLY="1"
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background `
  --python tools/fish-3d/render_fish.py -- yellow_tang tools/fish-3d/build/frames_gl
```

The GLB lands in `tools/fish-3d/build/gltf/<species>.glb` (git-ignored - it
is ~33 MB because the skin is 1666x1114 and the sculpt is dense). `FISH_GLTF_ONLY`
skips the frame renders and only writes the GLB.

To add a species, add an entry to `FLEET` and its GLB path to `GLB` in
`main.js`. Species that share the `yellow_tang.glb` sculpt (convict tang,
achilles tang) only need a different `map` texture; the geometry is
identical.

Procedural species (`loft` in `fish_cfg.SPECIES`) export the same way: the
GLB writer runs after `loft_body.build`, so `moorish_idol` needed no new
code, only the export command. It arrives at ~1.8 MB because the loft mesh
is far coarser than the sculpts.

## Credits

The models and skins are the repo's existing CC-BY/own-work assets, listed in
`tools/fish-3d/CREDITS.md`. The WebGL reef kit (15 models, hotlinked) is
Polyfork's free coral-reef kit — commercial use, attribution not required,
hotlink-only license (no vendored copies). The textured boulders are
Poly Haven CC0 scans (`rock_09` 2K, Git-ignored like the fish GLBs). The hero is a Sketchfab CC-BY photogrammetry scan (VIVID REALITY), decimated to 120k faces, also Git-ignored.

Nothing from SereneScreen's build is used here.
