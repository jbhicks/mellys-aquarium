# Roadmap

Goal: replace Roku's retiring "Aquatic Life" (SereneScreen Marine Aquarium,
removed Dec 1, 2026) with an open screensaver that looks and feels alive.

Constraint: Roku channels are BrightScript only ΓÇö no JavaScript, no webview,
no GPU shaders, no real 3D. (The platform *does* have OpenGL ES 2.0 ΓÇö every
current Roku spec-sheets it, and Roku's own Aquatic Life screensaver is a
partner-NDK native GL app using it; but no channel API reaches it, DEVLOG
┬º18q/┬º18y.) Everything in a channel is faked with pre-rendered 2D sprites
and the `roCompositor`, the same bag of tricks the original SereneScreen used.

## Phase 1 ΓÇö Fish that look 3D (rendering v2)

- Gradient-shaded bodies: vertical color ramp per scanline
  (lit top ΓåÆ saturated mid ΓåÆ pale belly), darker rim, specular highlight.
- Alpha-blended semi-transparent fins instead of solid triangles.
- Body archetypes: torpedo, disc (angelfish-ish), round (puffer-ish).
- Tail variants: fan, forked, lyretail.

## Phase 2 ΓÇö Swimming animation

- 4ΓÇô6 pre-rendered animation frames per direction per fish, body drawn in
  vertical slices offset along a sine wave (spine undulation, tail sweep).
- Cycle regions through the compositor per frame.
- Memory budget: share frames per species ├ù size bucket, not per individual.
  Watch texture memory on the Streaming Sticks (3820R2/3830R).

## Phase 3 ΓÇö Environment

- Sand bed with gradient + speckle noise; drifting surface light rays.
- 3-layer parallax depth: far fish smaller, slower, tinted toward water color.
- Rocks: shaded blobs from overlapping circles with highlights.
- Coral: recursive branching (staghorn), fan corals from arcs, tube clusters.
  Seeded random per tank. Pre-rendered into one static background bitmap.
- Keep-out zones around rocks/coral so fish swim through the scene.

## Phase 4 ΓÇö Behavior

- Schooling: boids (cohesion / alignment / separation) for small species.
- Fish blow bubbles occasionally.
- Scatter response when a large fish passes through a school (v0.13.0:
  generalized into trait-based predator/prey avoidance, see Phase 7).
- Periodic chase event (v0.13.0: predator dashes, see Phase 7).

## Phase 5 ΓÇö Realistic fish

- **Realistic pre-rendered fish sprites** *(landed in v0.7.0)*: 11 Hawaiian
  species rendered offline by `tools/fish-render` (3D-shaded bodies, scales,
  ray-finned translucent fins, full-body swim wave) into 4-frame swim-cycle
  sheets, replacing the on-device procedural fish. Sized for 720p at ~6-12%
  of screen width (75-150 px; idol/parrotfish largest, anthias/puffer
  smallest). Depth buckets (near/mid/far, far smaller and tinted toward the
  water), swim frame rate tied to swim speed, night dimming baked in.

## Phase 6 ΓÇö Reef scenery

*First pass landed in v0.8.0, polish pass in v0.8.1.* `tools/fish-render/scenery` renders a
background reef, sand floor, midground reef, two foreground outcrops and
sway sheets (sea grass, 2 limu, anemone). Fish swim between the layers, and
each layer has its own night tint. v0.8.1 fixed the first-pass weaknesses
(list below).

Same offline 2.5D rendering style as the fish (pre-rendered PNG layers, no
glow), Hawaiian snorkeling palette: sunlit natural color, no neon.

- **Colorful natural coral**, pre-rendered: branching (finger/cauliflower),
  brain, plate/table and sea fans.
- **Lava rock and reef rock layers with depth**: dark basalt boulders and
  encrusted reef rock, stacked so the reef reads as several planes deep.
- **Swaying plants, seaweed and anemones** in the same rendered style
  (pre-rendered sway frames, replacing the flat procedural seaweed).
- **Foreground / midground / background layers** with fish swimming between
  them: far fish behind the back reef, near fish passing in front of the
  midground and behind foreground rocks/coral (compositor z bands).
- Hawaiian snorkeling palette: turquoise water, sandy bottom, warm sun on
  the reef by day; no neon or glow effects.

Scenery polish pass (v0.8.1), done:
- [x] Rocks lighter and less dominant: lifted basalt values, more coralline
  pink/mauve crust, greener turf algae, sand-dusted tops; smaller
  foreground outcrops so the midground cluster (x 160-460) shows.
- [x] Lobe coral: one massive lumpy mound of irregular warped lobes, blended
  seams, knobs, corallite micro-texture, matte surface, colour mottling.
- [x] Montipora: overlapping whorled tiers, thick dark plate edges, ruffled
  pale upturned margins.
- [x] Coral bases rooted: bases dissolve only into rock behind them (solid
  over open water), contact shadow/AO cast on the rock, deeper settling.
- [x] Background reef: varied forms (mounds, pinnacles, plate tiers, finger
  thickets, sea fans, sand gaps) in two haze rows.
- [x] Sea fans: flat fan lattice from a short stalk (purple and red-orange);
  urchin spines with irregular length/angle/bend.
- [x] Anemone: smaller hidden column, fuller crown (120 tentacles).
- [x] Pops of natural colour: yellow/orange encrusting sponges,
  purple-tipped cauliflower coral.

Scenery realism pass (v0.8.2), done:
- [x] Rocks rebuilt (`scenery/rocks.py`) from reference observations of
  Hanauma Bay / Kona reef rock: stacked fractured lava shelves with
  overhangs and undercuts, faceted fracture planes instead of uniform noise
  and pocks, overgrowth driven by orientation (turf fuzz on lit tops,
  continuous coralline sheets on faces, dark red coralline in shade, sand
  pooled on shelves and hollows), fuzzy turf fringe on top edges.
- [x] Corals grow out of the rock: bases blend colour/shading into the
  rock overgrowth instead of sitting on top.
- [x] Anemone pedestal removed: small glass anemones (Aiptasia-like, the
  common Hawaiian kind) emerge from a dark rock crevice, no column.
- [x] Sway: 12-frame seamless loop with asymmetric surge motion and phase
  lag along blades, played forward at 3.6 fps (~3.3 s surge period),
  per-instance frame offsets; sprites trimmed to their swept bounds.

Fish realism pass (v0.9.0), done:
- [x] Shading: countershading (darker back, paler belly), stronger edge
  occlusion, less rim halo, blue-green water bounce on the shadow side,
  broad wet-skin sheen, softer/smaller hot specular, slight underwater
  colour grade (desaturation + cast) so fish sit in the water.
- [x] Iridescent angle-dependent sheen on saddle wrasse and parrotfish.
- [x] Fins: visible ray striations, membrane clearing toward the fin edge.
- [x] Eyes ~12% larger with baked catchlight and bounce light.
- [x] Species fixes: saddle wrasse pointed sloped head, softer bars, no
  grid marks; parrotfish fine scale margins instead of honeycomb; yellow
  tang fin seam removed; puffer two-scale broken spots on mottled ground;
  achilles orange fin base removed, larger tail teardrop.
- [x] Swim: tail-driven beat for tangs/butterflies, stronger pectoral
  rowing for wrasse/parrotfish; 6-frame swim cycle (was 4).

Photo-real fish (v0.10.0), done:
- [x] All 11 species replaced by photoreal generated side-profile images
  (generated with real reference photos for pattern accuracy), keyed off a
  solid background, warped offline into 6-frame swim loops
  (`tools/fish-photo/`): tail-driven beat with tail foreshortening for
  tangs/butterflyfish/idol/triggerfish/anthias, lighter body wave plus a
  small pectoral rowing rotation for wrasse/parrotfish/puffer, dorsal/anal
  margin flutter, mild reef colour grade. Same sheet sizes/format as v0.9.0.

Photo-real plants (v0.11.0), done:
- [x] Low-poly procedural foliage replaced by photoreal generated Hawaiian limu
  (Sargassum, Halimeda, Codium, Padina), Halophila-style sea grass and glass
  anemones (Aiptasia), keyed with `cutout.py --no-fill`, mild reef grade.
- [x] Animated plants sway with a base-anchored bend warp (base fixed,
  displacement grows with height, lag along fronds), 12-frame surge loop.
- [x] Every plant rooted: base found on the rock surface / sand pocket, contact
  shadow, base tucked behind a rock lip or into a sand/crevice strip; sprite
  instances are now positioned by base point. Mid-reef sea fans and the baked
  halimeda/codium replaced by photo cutouts baked into the rock layers.

Remaining scenery weaknesses:
- Lobe coral mounds still have fairly steep sides and a smooth overall form.
- Rock shelves can read slightly too regular/stacked; coralline colour is
  a little lilac.
- Background plate tiers read as flat discs through the haze.
- Sway is 16 discrete frames at 4.8 fps (v0.12.0; was 12 @ 3.6) - still
  slightly stepped up close; a crossfade would cost a second sprite per plant.

Plant fixes + caustics (v0.12.0), done:
- [x] Static photo plants that sat on coral heads moved onto bare rock: the
  renderer now tracks which element is the top material (rock vs coral) and
  `rock_spot` only accepts a level, bare-rock surface.
- [x] Sway 16 frames @ 4.8 fps (same ~3.3 s surge), stronger frond lag.
- [x] Caustics: two horizontally tileable caustic nets (warped Worley ridges,
  warm white, low alpha, fading in toward the horizon) drawn as compositor
  sprites, drifting in opposite directions: one on the sand under the mid
  reef, a fainter one over the mid-reef rock faces. Day bitmap, half-alpha
  twilight bitmap, removed at night (new bitmap per light bucket, never
  modified after drawing). +10 sprites, +460 KiB.

## Phase 7 ΓÇö Living reef behaviors

- [x] **Trait system per species**: aggression, diet, boldness, schooling, home
  zone, with emergent predator/prey avoidance - landed in v0.13.0 (part 1).

  Traits live in `fishCatalog()` (source/main.brs). Threats: parrotfish (by
  size), saddle wrasse and humuhumu (dashers). Prey veer away and speed up
  inside a radius that grows for shy fish; dashers make a 1-2 s chase at a
  prey fish ahead of them in the same depth bucket and always miss; schoolers
  cohere/align with their species; bold fish slow down low over the reef;
  curious fish hover briefly. No horizontal wall steering (fish come and go
  off both edges); facing flips only after a 0.45 s sustained reversal.

  | species | size | threat | dash | prey | aggr | bold | school | band (H) | curious | diet |
  |---|---|---|---|---|---|---|---|---|---|---|
  | yellow tang | 2 | 0 | - | yes | 0.2 | 0.6 | 0.35 | 0.15-0.66 | 0.3 | herbivore |
  | anthias | 1 | 0 | - | yes | 0.05 | 0.25 | 1.0 | 0.12-0.60 | 0.1 | planktivore |
  | convict tang | 2 | 0 | - | yes | 0.1 | 0.5 | 0.35 | 0.20-0.68 | 0.2 | herbivore |
  | achilles tang | 2 | 0 | - | yes | 0.5 | 0.7 | 0 | 0.20-0.68 | 0.3 | herbivore |
  | moorish idol | 2 | 0 | - | yes | 0.1 | 0.4 | 0.15 | 0.15-0.62 | 0.5 | omnivore |
  | humuhumu | 2 | 0.45 | yes | - | 0.6 | 0.9 | 0 | 0.35-0.76 | 0.8 | carnivore |
  | raccoon butterfly | 2 | 0 | - | yes | 0.1 | 0.5 | 0.2 | 0.30-0.72 | 0.6 | corallivore |
  | ornate butterfly | 2 | 0 | - | yes | 0.1 | 0.5 | 0.2 | 0.30-0.72 | 0.6 | corallivore |
  | saddle wrasse | 2 | 0.8 | yes | - | 0.8 | 0.8 | 0 | 0.28-0.82 | 0.4 | carnivore |
  | parrotfish | 3 | 1.0 | - | - | 0.3 | 0.8 | 0 | 0.30-0.78 | 0.2 | herbivore |
  | puffer | 2 | 0 | - | - (toxic) | 0.1 | 1.0 | 0 | 0.55-0.84 | 0.7 | carnivore |
- ~~**Camouflage octopus** (v0.14.0)~~ **removed in v0.18.0**: the he'e was
  taken out of the tank along with its art and code paths.
- [x] **Cleaning stations and feeding** (v0.15.0): a photo-real Hawaiian
  cleaner wrasse (*Labroides phthirophagus*) bobs on the plate coral; every
  25-50 s a client (size >= 2, mid/near depth) swims over and hovers while the
  cleaner darts over and behind its body, then swims on. Clients are calm
  (no flee) and predators don't dash while being cleaned; the cleaner tucks
  under the plate at night. Diet drives feeding: herbivores dip to rock/limu
  spots and peck (parrotfish leave a sand puff), planktivores pick at marine
  snow and chase the occasional drifting food cloud. Cleaner art 82 KiB.
- [x] **Territory and hiding** (v0.16.0): territorial fish (humuhumu, Achilles
  tang) claim one of four small zones over the reef heads for 25-45 s,
  patrol it slowly and make 1-1.7 s chase-offs at fish of other species at
  their depth; the intruder veers away (fear push). Small prey (anthias) duck
  behind the coral when a predator dashes or a guard chases near them: they
  dive to a reef top, slip behind the mid reef (z 13)
  once clear of its edge, wait 2.5-5 s, rise and pop back in front. Grazing
  now uses side spots on rock faces (nose-down dip, body beside the rock).
  No new art. Still to do: triggerfish fin flaring.
- [x] **Rare visitors** (v0.17.0; shark removed in v0.18.0): every 8-12 min
  (first after 4-8 min) one photo-real visitor makes a slow pass at near or
  mid depth, entering and leaving off-screen: honu (green sea turtle,
  6-frame flipper stroke, may stop to nibble at the reef by day) or hihimanu
  (spotted eagle ray, gentle 6-frame wing flap). Fish give big visitors a
  little room. Art is pre-flipped palette PNGs; only the needed direction is
  decoded, for the visit only. During a visit the live species cap drops
  5 -> 4 (the biggest set is retired first) and the fish cap 16 -> 13. Still
  to do: turtle resting on the sand at night, rays in pairs.
- **Bottom dwellers and night behavior**: moray, garden eels, crab; fish
  sleep in the reef at night while nocturnal hunters emerge.
- [x] **Caustics**: animated sunlight caustics over the sand and lower reef
  (pre-rendered tiles, daytime only) - landed in v0.12.0.

## Phase 8 ΓÇö Creature variety

- **Eels** peeking out of rock holes, sliding back in when fish pass close.
- **Cuttlefish** hovering with rippling fin skirts and pattern waves.
- **Seahorses** anchored by the tail to sea grass, swaying with it.
- **Baitfish ball**: a school of tiny silver baitfish moving as one, flashing
  as it turns.
- **Shrimp** (cleaner/banded) picking at rocks; **hermit crabs** trundling
  across the sand.
- **Slow bottom life**: sea cucumbers and starfish creeping over minutes.

## Phase 9 ΓÇö Easter eggs

- **Fishing hook** with bait occasionally lowering from the surface; a fish
  may grab it or ignore it.
- **Mermaid**: faint rainbow-haired mermaid peeking out from the background
  rocks, then gone.
- **Scuba diver** far in the back now and then, taking a photo with a small
  flash.
- **Sunken treasure chest** that occasionally opens with a burst of bubbles
  and a gold glint.
- **Message in a bottle** drifting down to the sand.
- **Humpback whale** passing faintly in the deep background (rare; whale song
  if sound is ever added).
- **Humuhumunukunukuapua'a** (Hawaii state fish) that pauses to look at the
  viewer.
- **Spinner dolphins** streaking overhead, rarely.
- **Rubber duck** bobbing at the surface, or a **sinking flip-flop**.
- **Pufferfish** inflating when a predator is near.
- **Seasonal touches**: Santa hat in December, jack-o'-lantern coral in
  October.
- **Date triggers**: e.g. a special visitor on a configurable birthday.
- **Golden fish**: ultra-rare, about once a day.

## SereneScreen techniques ΓÇö where we stand

The original (Jim Sachs' SereneScreen Marine Aquarium) was a real-time 3D
render. We cannot ship that on BrightScript, so the job is to reproduce its
*techniques* in baked art and compositor work. Current scorecard:

| Technique | Original | Ours |
|---|---|---|
| Real 3D geometry, bodies that deform and breathe | yes | **done** ΓÇö all 12 species are 3D (7 CC-BY sculpts, 5 procedural lofts), with a spine wave + pitch lean + yaw breathing |
| Photo textures projected onto the body | yes (LightWave) | **done** ΓÇö planar side projection; multi-view would be better |
| One consistent underwater light on the fish | yes | **done** (v0.24.2: the whole fleet is rendered with the reef's rig ΓÇö sun overhead, cool flank fill, warm sand bounce ΓÇö plus subsurface and a wet-sheen roughness breakup) |
| Silhouette narrowing through a turn | yes | **done** (v0.21.0 yaw poses) |
| Caustics playing over the sand | yes | **done** (v0.12.0, drifting tiles) |
| Light shafts that move with the water | yes | **done** (v0.24.0, drifting shaft sprites) |
| Depth haze with distance | yes | **done** (near/mid/far buckets) |
| Fish passing close to the camera | yes | **partial** ΓÇö visitors only, nothing crosses in front of the foreground |
| A camera that drifts | yes | **not done** ΓÇö our view is locked |
| Bubbles, swaying plants, day/night, schooling | yes | **done** (and our day/night cycle is richer than the original's) |

The next techniques to take: fish crossing the foreground (nothing swims
in front of the foreground rocks yet), and a drifting camera ΓÇö blocked for
now, because the background is one baked bitmap and the foreground rocks
are anchored to the screen edges, so a pan would show their seams.

**What the original actually did (added 2026-11-07).** We read its shaders
out of `MarineAquarium3.scr` (DEVLOG ┬º18s, `tools/re/shaders/`). It is D3D9
with `vs.1.1` programs: the mesh is CPU-deformed and uploaded, one matrix
poses sub-parts (eyes, fins), lighting is Lambert + half-vector specular
from an overhead light, and the "light play" is a texture projected from
world XZ (`oT0` generated from `position.xz`). The reef uses the same
projected caustic. So the original is not doing anything BrightScript can
reach ΓÇö but every technique in that list has a direct equivalent here, and
the two we still lack on Roku are the projected-on-fish caustic and a real
3D reef.

The WebGL branch (`tools/webgl/`, v0.26.1) reproduces all of it: six
species live, the swim wave in a vertex shader, the caustic projected by
world XZ. It is the honest benchmark for "SereneScreen-level", and the
place to prototype the 3D reef before baking anything for the Roku. As of
v0.26.1 the reef itself is real: photogrammetry mounds, an authored coral
kit (seven coral types, merged per colony), CC0 scallop shells scattered
across the sand, marine snow, and a speed-linked tailbeat so the fish stop
looking like suspended robots.

**Measured, not guessed (added 2026-11-08, DEVLOG ┬º18x).** REA (Ghidra
12.1.4 headless, `tools/re/rea/`) indexed all 2,253 procedures in the
original and disassembled its engine: the asset store is the `.scr` itself
(191 PE resources - bzip'd binary-`xof` meshes as RC_DATA, DXT textures
inline), the fish-rig frames are looked up by name (`fishbend`,
`Frame_leftfin`, `Frame_eyes`, ΓÇª) with bind poses copied to the CPU each
frame (the ┬º18q conclusion from inside the code), and a whole fish is
~230-290 vertices / ~500 triangles ΓÇö the full aquarium is 15,843 vertices
and 4,182 triangles against our 33.3M. The original also ships 23 named
species cycled through `FishSetList`/`CurrentFishSet` sets, which is the
variety roadmap validated by the source. Nothing in the original's renderer
is a mystery now. The remaining question ΓÇö can *this* Roku run a real-time
3D aquarium at all? ΓÇö has a two-part answer (┬º18q/┬º18r/┬º18y): **the
hardware and firmware can** ΓÇö Aquatic Life on Melly's stick is the
existence proof, a native GL app on the same Amlogic quad-A55 the
interpreter crawls on ΓÇö and **a channel cannot**: the channel API exposes
no GL surface, the NDK that made Aquatic Life is partner-only, and the
public IDK path was deprecated in 2023. The 3D aquarium lives on in the
WebGL branch; the Roku channel stays the baked-art product.

**revndk (added 2026-11-08, DEVLOG ┬º18z).** The gate itself is now an
engineering-archaeology project with a charter and boundaries in
`tools/revndk/README.md`: recover the native-app API surface from the
surviving IDK-era binaries with REA, documented clean-room. Phase 0 is
done: Roku's official OSS firmware drops were surveyed via their JSON API
(`tools/revndk/roku_oss.py`) and hold GPL packages only - no kernel, no
graphics stack - so the raw material is the IDK sample apps themselves.
Phase 1 has also landed (┬º18aa): the demo packages unpacked, their ELF
inventory recovered - a native app is stock EGL/GLES2 plus *seven*
Roku-written input functions (`api_inventory.md`). Phase 2 landed the
deliverables (┬º18ac): community NDK headers under `tools/revndk/include/`
(stock Khronos + clean-room `roku/RokuInput.h`), the build+packaging
recipe (`toolchain-recipe.md`), and a negative corpus result worth having
on file - the tarball and its audio/video samples survive nowhere public.
This track informs the WebGL branch and the record; it does not change
what can ship as a channel.

## Realism upgrade plan (v0.25 and up)

Ordered by how much they move us toward the original per unit of work.
The first three are renderer-only: no new textures, no extra memory, and
the fleet re-renders in about 18 minutes.

**v0.25.0 ΓÇö the tail lags.** *Done (v0.25.0).* Our swim cycle bent the body
and swept the tail in step, so the fish read as a sliding wave rather than
an animal with momentum. A real caudal fin trails the peduncle by a beat.
Fix: a phase delay in the tail wave that grows sharply in the last 14% of
the body. Renderer-only, and the whole fleet was re-rendered with it.

**v0.25.1 ΓÇö real fins.** *Partly done (v0.25.1).* The skin is now a
surface rather than a painted sheet: a fine bump breaks the highlight into
scale-sized glints and a slow noise mottles the colour. The fin material
itself is written but not in the fleet: the CC-BY sculpts arrive as nine
unnamed chunks, so fin geometry cannot be tagged by name, and the only
reliable test would be geometric (thin sheets versus a thick body). Real
fins need their own geometry - a mesh-builder job, not a material job.
Cost: a fin builder (the loft distance-field machinery already exists)
plus a material pass.

**v0.26.0 ΓÇö skin that wraps the body.** One side photo planar-projected
onto the sculpt means the head, back and tail carry smeared, stretched
pixels. Project from three views (side, top-front, top-back) and blend,
or generate the pattern procedurally from species parameters (the tang's
bars, the anthias' gradient, the butterflies' stripes are all simple
rules). This is the biggest remaining "not a 3D fish" tell after the
lighting. Cost: a projection pipeline change, then a fleet re-render.

**v0.26.1 ΓÇö the reef as a real space.** The original was a real 3D scene:
fish were occluded by real rocks and the layers had real parallax. Ours
is a 2.5D painting - a baked background, a mid-reef sprite and two
foreground sprites. Re-render the reef in Blender with the same camera
and light rig as the fish, output as depth layers, and let fish pass
behind real geometry. The biggest fidelity jump available, and the most
work: it is a scenery pipeline rewrite.

**v0.27.0 ΓÇö the things memory is holding back.** Foreground fish (a
fourth depth bucket that swims in front of the foreground rocks), more
swim frames for the near bucket only (12 instead of 6), and depth of
field (pre-blurred far sheets). Each is texture memory we do not have
yet; the numbers have to come off the device first.

**Also queued:** bottom dwellers (moray, garden-eel colony, crab). The
engine side (bunk, colony, retract-on-predator) can land first with
placeholder art; the source art is still the blocker.

## Baked-art library architecture (the Phase-10 shape, decided 2026-11-08)

The product is two layers (┬º18ae): **baked look, live behavior.** The
channel's runtime keeps steering fish and picking frames (it already
does); what grows is the filmed repertoire it picks from.

- **Installer + library split.** The store zip stays a skinny installer
  (well under the real 4 MB cert limit, our 3.5 "budget" deprecated as
  law). The full baked-art library downloads on first run into persistent
  storage, with progress UI, checksums, and a lean built-in set so the
  channel is never *broken* without the download.
- **Budget = RAM layout, not zip.** ~480 MB free on the 3830R; decoded
  art is w*h*4 per frame. The design question becomes which species get
  which resolutions/variants (depth, swim cycles, turns, mood speeds)
  and what loads per scene - not "how much fish fits in a zip".
- **Studio = the WebGL branch.** New render mode: silent camera path that
  records scene clips to frame sequences (the existing
  `tools/fish-render/make_sheets.py` pipeline grows from 6-frame sheets
  toward multi-cycle swim libraries). Quality targets are ┬º18ad's witness
  list: never-repeating paths, living light (caustics, soft shadow, wet
  speculars), fin flutter - all in motion, loopable, bake-cheap.
- **Sequencing:** quality loop first (it defines what is worth filming),
  downloader + library format second, per-scene art selection third.

## Art direction notes

- **"Snorkeling in Hawaii":** color comes from the fish, coral and plants,
  not glow effects. Per this direction, v0.6.1 **removed the fish halos**
  and the neon orbs/rainbow plankton. Daytime particles are now faint
  neutral marine snow, and night has a sparse, subtle blue-green
  bioluminescent sparkle.
- **Fish size:** on-screen fish are ~6-12% of screen width at 720p
  (v0.7.0 sheets are downscaled from the renderer output in
  `tools/fish-render/make_sheets.py`).
- **Fish come and go freely:** they enter from an edge, swim across and
  exit. The v0.5.0 turn-around-at-edges behavior was reverted in v0.6.0,
  and faster low-population respawn keeps the tank lively.

## Status

**Where we are (2026-11-09):** channel is at **v0.25.3** on Melly's stick
(active app confirmed on hardware, 33 fps, zero load failures). The revndk
archaeology arc is **closed** (┬º18aa-┬º18ae: API inventory, toolchain recipe,
gate observed, Aquatic Life seen alive - verdict: native 3D unreachable for a
channel; knowledge lives in `tools/webgl/`). The 24-frame transparent film
pipeline has proven itself in hardware: all 12 catalog species now swim at
24 distinct frames filmed from our own 3D and loft models with transparent
alpha, zero box artifacts, and verified loop seams (`zip_verify_art.py`
60/60 green). Measured memory footprint on the Streaming Stick+ 3830R is
10,589 KiB for 4 live sets (a set is compiled only for the active light bucket:
1.22 day / 0.76 twilight / 0.54 night), proving that 24f fits well within
our live-set cap of 5 without blowing the device budget.

However, recent development cycles exposed major workflow and architectural
friction: dual bake pipelines, git worktree drift, 130MB+ of master PNGs
committed to git history, a monolithic 4,000-line BrightScript file, and fragile
sideload failure modes. The sections below record both the feature status and
the detailed architectural overhaul plan to resolve this debt.

- [x] v0.1.1 ΓÇö basic tank: procedural fish, bubbles, seaweed, clock
- [x] v0.2.0 ΓÇö procedural species traits, population churn (enter/leave)
- [x] v0.3.0 ΓÇö Phase 1: 3D-look rendering (gradient bodies + rim, specular
  highlight, alpha fins, torpedo/disc/round archetypes, fan/fork/lyre tails,
  eye shine). Deployed to Melly's Roku.
- [x] v0.4.0 ΓÇö Hawaiian reef species (yellow tang, anthias, parrotfish,
  raccoon butterfly, humuhumu trigger, wrasse, moorish idol w/ dorsal whip,
  puffer), pattern bands/eye masks/two-tone gradients, boids-lite schooling,
  scatter response to big fish, bubble blowing, sand bed + light rays.
  Deployed to Melly's Roku.
- [ ] v0.4.1 ΓÇö bitmap pooling + reduced churn for the Streaming Stick
  reboot (see Known issues; awaiting on-device verification)
- [ ] v0.4.2 ΓÇö speed pass: 720p render, baked seaweed sprites, opaque
  background blit, clock sprite, fps in stats (awaiting on-device check)
- [ ] v0.5.0 ΓÇö neon glow: species-matched fish halos, drifting glowing
  plankton; non-schooling fish stay in the tank until maxAge (fixes the
  thin tank from slower spawning). Awaiting on-device check.
- [ ] v0.6.0 ΓÇö day/night cycle from local time (dawn/day/sunset/night,
  smooth blends, moonbeam, fish dimmed + bioluminescent glow at night,
  glow subtler by day); fish come and go freely again with faster
  low-population respawn. Awaiting on-device check.
- [ ] v0.6.1 ΓÇö halos and neon orbs removed (art direction); marine snow by
  day, sparse blue-green bioluminescence at night. Awaiting on-device check.
- [ ] v0.7.0 ΓÇö Phase 5: realistic pre-rendered fish sprites (11 species,
  4-frame swim cycles, pre-flipped left sheets, near/mid/far depth buckets,
  night dimming baked per light bucket); procedural fish code removed.
  Awaiting on-device check.
- [ ] v0.8.0 ΓÇö Phase 6 first pass: pre-rendered reef scenery (bg reef +
  sand baked into the background, mid reef, fg outcrops, swaying sea grass/
  limu/anemone), fish between layers (far fish behind the mid reef), per-
  layer night tints, bubbles from reef vents; flat sand strip and procedural
  seaweed removed. Awaiting on-device check.
- [ ] v0.8.1 ΓÇö scenery polish pass: lighter rocks with coralline/turf/sand
  dusting, matte lumpy lobe coral, whorled montipora, rooted coral bases,
  varied background reef, true sea fans, irregular urchin spines, fuller
  anemone, encrusting sponges. Awaiting on-device check.
- [ ] v0.8.2 ΓÇö scenery realism pass: rebuilt reef rock (layered fractured
  shelves, orientation-driven overgrowth), corals grown into the rock,
  glass anemones in a crevice, 12-frame surge sway loop. Awaiting
  on-device check.
- [ ] v0.9.0 ΓÇö fish realism pass: countershading, water bounce, iridescence,
  ray-striated translucent fins, larger eyes with catchlights, species
  weak-spot fixes, 6-frame swim cycle. Awaiting on-device check.
- [x] v0.10.0 ΓÇö photo-real fish: generated photoreal sprites, chroma-key
  cutout, offline 2D swim warp. On device.
- [x] v0.11.0 ΓÇö photo-real plants: generated limu/sea grass/anemones,
  base-anchored sway warp, rooted on rocks/sand. On device, 33 fps.
- [x] v0.12.0/v0.12.1 ΓÇö plant fixes (bare-rock rooting, 16-frame sway) + animated
  caustics; public screensaver. On device, 33 fps.
- [x] v0.13.0 ΓÇö Phase 7 part 1: fish trait system, predator/prey avoidance,
  dashes, schooling by trait, free edges, facing hysteresis; crisper caustics
  with a short fade. On device, 33 fps.
- [x] v0.14.0 ΓÇö Phase 7 part 2: camouflage octopus (peek / crawl / jet between
  two rock homes, lazy display art); far reef stored at half resolution
  (-713 KiB decoded) to pay for it. On device, 33 fps. *(Octopus removed in
  v0.18.0.)*
- [x] v0.15.0 ΓÇö Phase 7 part 3: cleaning station (cleaner wrasse + clients)
  and diet-driven feeding (grazing pecks, parrotfish sand puffs, plankton
  picks, drifting food clouds). On device.
- [x] v0.16.0 ΓÇö Phase 7 part 4: territory guards + chase-offs, prey hiding
  behind the reef; lighting follows the real sunrise/sunset (NOAA
  approximation, site lat/lon in the manifest, default Phoenix) and a deeper
  blue / indigo / violet palette (v0.15 values: day top 22B8DC mid 0E72BC bot
  032A56; dawn F4A28C 5DB7C6 0C3A63; night 0C1236 070B26 020410; sunset bot
  1C1250; fixed hours dawn 6.75, sunset 18.25-19.25, night 20.5). On device,
  33 fps.
- [x] v0.17.0 ΓÇö Phase 7 part 5: rare visitors (honu, hihimanu, mano), lazy
  art, live species cap 4 during a visit; plant sheet limu_a palette-quantized
  for zip room. Installed on Melly's Roku (~7:47 PM Nov 2); device fps not
  yet read (debug console port 8085 was held by another client). *(Shark
  removed in v0.18.0.)*
- [x] v0.18.0 ΓÇö maintenance pass: the camouflage octopus and the whitetip
  reef shark removed (their art dropped from the package and the update /
  draw paths bypassed); turtle and eagle ray remain the visitors. Zip dropped
  to 3,155,673 B (from 3,401,823); simulator-check clean, device fps pending.
- [x] v0.18.1 ΓÇö first 3D-rendered fish: the yellow tang rebuilt from a CC-BY
  Sketchfab sculpt + a CC-BY-SA Commons photo skin (`tools/fish-3d/`:
  skin prep, planar side projection, underwater light rig, spine-deform swim
  with pitch/yaw breathing, 6-frame 660x108 sheet). Zip ~3.17 MB. See
  `docs/DEVLOG.md` ┬º18 and `tools/fish-3d/CREDITS.md`. Remaining realism
  notes: pinched face anatomy vs the old sprite, strong green belly, no
  pectoral rowing yet.
- [x] v0.19.0 ΓÇö the fleet pass: the 3D pipeline generalized per species
  (`render_fish.py` auto-axes/nose/level, `prep_fish_skin.py` chroma-agnostic
  keying with unmix, `make_fish_sheet.py` engine-sheet-matched compositor,
  `fish_cfg.py` config). With CC-BY sculpts: humuhumu (triggerfish base),
  parrotfish (stylized parrot base), stripebelly puffer (inflated parrot
  base), convict and Achilles tangs (yellow-tang base). Zip ~3.13 MB.
  Reverted: moorish idol + raccoon/ornate butterflies (the spotfin base's
  anatomy can't carry their iconic shapes; need proper geometry).
  No CC geometry exists for anthias/saddle wrasse/cleaner wrasse: pending
  procedural lofting.
- [x] v0.20.0 ΓÇö the loft pass: all remaining fish now 3D. `loft_body.py`
  builds real geometry from each species' own silhouette (chamfer distance
  thickness transform: plump body, paper-thin fins), the skin projects 1:1.
  In: moorish idol (long nose + dorsal whip intact), raccoon and ornate
  butterflies, stripebelly puffer (loft replaces the inflated-parrot base),
  anthias, saddle wrasse, cleaner wrasse. Zip ~3.07 MB. All 11 species +
  cleaner now real 3D fish.
- [x] v0.21.0 ΓÇö turn-through animation: `turn_<species>_{r,l}.png` sheets
  (three yaw poses per species, rendered by `render_fish.py --turn` at
  28/58/85 deg, palette-quantized for zip room) and a lazy per-species
  engine cache: on a facing flip the fish now passes through the silh-
  ouette-narrowing yaw poses for ~0.21 s instead of card-flipping - the
  single biggest remaining 3D-cue from the original screensaver. Zip
  ~3.25 MB (within budget); lint clean, sim verified at 31 fps with flips,
  device fps pending. **Device: 33.1 fps** (Nov 3 evening, Melly's Roku
  3830X at FHD, night phase; v0.18.0-v0.20.0 verified by proxy through
  this build on the same tank config).
- [x] v0.21.1 ΓÇö fix backwards swimming. The 3D renderer orients the mesh
  nose-left, but the repo convention (swim.py, PROMPTS.md) is nose-right
  in `_r`; every rebuilt sheet was mirrored. `fix_facing.py` swaps each
  `_r`/`_l` pair (turn sheets too) and the sheet makers now save the
  mirrored render as `_r`. Turn playback now uses the sheet of the old
  heading from pose 0. The swap also exposed whole-sheet mirroring
  reversing cell order (tail wave played backwards; yaw poses ran
  85/58/28) - `fix_sheet_order.py` rebuilds `_r` as a per-frame mirror of
  `_l`, and the makers use `mirror_each()`. Verified against pre-3D art
  and in the sim (edge fish face inward). Zip 3,227,707 B; lint clean;
  **device 33.1 fps**. Known follow-up: the yellow tang turn sheet has an
  opaque magenta fringe from fin UVs sampling the keyed background.
- [x] v0.21.2 ΓÇö the local sim was still serving a stale v0.21.0 zip (the
  nose-left build); `tools/package.py` now copies each build into
  `tools/sim/web/aquarium.zip`. Also removed the last tail-first moment:
  the facing flip used to wait 0.45 s of sustained reversal while the fish
  already moved the new way; it now flips as soon as `|vx| > 14*sc`, with
  the 0.21 s turn lock preventing flicker. Sim-verified (nose follows
  displacement). Zip 3,227,810 B; Roku was offline at build time, so the
  device deploy is pending.
- [x] v0.23.0 ΓÇö **fish shadows on the sand** (grounding pass): one baked
  PNG with five alpha levels of a soft ellipse; the engine picks the level
  by the fish's height above the sand and drops to the faintest at night.
  The shadow sprite sits above the caustic layer and below the mid reef.
  This is the cue that stops the fish reading as stickers pasted on the
  background. 9.9 KB of art; zip 3,237,647 B.
- [x] v0.24.0 ΓÇö drifting light shafts (later integrated into backdrop shader to
  fix the bright horizontal horizon seam).
- [x] v0.24.1 ΓÇö fin flutter on the membrane shader, banked turns ($v \cdot \omega$,
  lean up to 31 deg into the arc), shadows doubled to 9.5% luminance depth.
- [x] v0.24.2 ΓÇö whole fleet rendered with the reef's rig (sun overhead, cool flank
  fill, warm sand bounce) plus subsurface and wet-sheen roughness breakup.
- [x] v0.25.0 ΓÇö tail lag phase delay in the last 14% of the body so caudal fin
  trails the peduncle; full fleet re-rendered.
- [x] v0.25.1 ΓÇö skin surface bump and color mottle; method proof for studio RT
  film capture (12 distinct frames, 643x539, straight alpha); brs-engine sim
  tested on device.
- [x] v0.25.2 ΓÇö 12-frame studio fleet promotion; vertex-level reef cluster joins
  (11 anchor+satellite clusters + 9 solos; surface gaps 0.05-0.30); loft pancake
  fix (two-sided L1 + elliptic lens law; puffer thick 2.2); filmed turn sheets
  for 11 studio species (yaw poses 28/58/85 deg); caustics/wet-specular living
  light audit closed green.
- [x] v0.25.3 ΓÇö 24-frame transparent RT fleet promotion (all 12 catalog species
  re-filmed at 24 distinct frames through the transparent RenderTarget; cleaner
  wrasse doubled 12->24); eliminated boxes-on-device bug; loop-seam wrap gate
  (0.61-1.15x) and 4-corner cell transparency gate added to `zip_verify_art.py`;
  `creaturesEnabled()` gated off pending photo-real garden eel bakes;
  `deploy_roku.py` error extraction hardened. Measured memory on Roku 3830R:
  4 live sets = 10,589 KiB, holding cap 5.

- [ ] v0.22.0 / v0.22.1 ΓÇö bottom dwellers + night behavior (Phase 7 final
  item). The **night behavior half is done**: at full night the tank goes
  quiet ΓÇö non-nocturnal fish cruise at 0.45x, aim for the bottom of their
  depth band and spread out instead of schooling, their tail beat slows to
  0.35x, the spawn cap drops 16 -> 12, predator dashes and territory
  guards stand down, and the anthias and the puffer (new catalog trait
  `night: true`) keep their full pace so the tank always has movers.
  v0.22.0 first tried parking fish on a "bunk" and holding station there;
  that read as broken rather than asleep (12 frozen sprites at 23:00), so
  v0.22.1 dropped the parking ΓÇö nobody ever stops swimming now. Sim:
  `calm=9`, `nightfish=3`, fps 32.9, and 1.1% of the canvas changes over
  2 s. Also fixed the yellow tang's turn sheet, whose fins sampled the
  magenta chroma background and flashed pink on every turn
  (`tools/fish-3d/fix_tang_turn.py`).

  The **bottom dwellers** (moray, garden eels, crab) are still blocked on
  art. The procedural sheets (moray, garden eel, crab) came out malformed ΓÇö
  lofts collapse to a wisp, the crab is a blob ΓÇö so they were removed from
  `images/fish` and are not shipped; `gen_bottom_dwellers.py` and the
  configs remain for a proper art pass (AI image gen is out of budget;
  Commons photos are too cluttered to key). BlenderKit surveyed: catalog is
  mostly royalty-free/proprietary, not usable for our open pipeline -
  Sketchfab CC-BY + lofts remain the toolchain. Still to do: source art that
  survives the pipeline, then engine behaviors (moray peeks from a mid-reef
  crevice, more at night; garden eels as a colony on the sand with a
  retract-on-predator state; crab patrolling the sand floor). Garden eels
  will use a colony design rather than swim sheets.
- [x] Docs ΓÇö `docs/DEVLOG.md` (development blog of the whole session),
  `docs/HANDOFF.md` (agent handoff), `tools/fish-photo/PROMPTS.md` and
  `REFERENCES.md` (generation prompts, Commons references and licenses).
- [ ] Next: rest of Phase 7 (bottom dwellers and night behavior), then
  Phase 8 creature variety and Phase 9 easter eggs
- [x] Phase 2 ΓÇö swim animation frames (landed with the v0.7.0 sprites)
- [x] Phase 3 ΓÇö coral/rocks/sand (first pass via Phase 6 scenery in v0.8.0)
- [ ] Phase 4 ΓÇö more interactions (schooling/scatter/bubbles landed in v0.4.0)

## Known issues

- **Device reboots on Melly's Roku** (Streaming Stick Plus, OS 15.3.4):
  box hard-rebooted ~15 min into both v0.3.0 and v0.3.1 runs. Drawing
  hardening (v0.3.1) did not prevent it. Prime suspect is memory pressure
  from continuous bitmap churn (new fish bitmaps per spawn). Debug console
  logger (logs/, telnet :8085) is attached to capture recurrence evidence.
  Candidate mitigations: longer fish lifetimes, bitmap pooling, fewer spawns.
  - **Status (Nov 2 evening):** no recurrence observed. From v0.7.0 on, builds
    ran past the 15 min mark on Melly's Roku (v0.7.0: 19 min until closed
    from the remote) and the 15 min reboot pattern did not return. Never
    formally A/B tested; one unexplained Roku restart at ~1:56 PM.
  - **v0.4.1 mitigation:** fish bitmaps are
    now pooled per species x size bucket (4 buckets) and shared by every fish
    that uses them, ref-counted, with LRU eviction of unused entries above a
    cap of 20 entries (40 bitmaps) and immediate release when a species
    retires. Churn is also down: spawn delay 4-10 s (was 1.5-5 s), fish
    lifetime 50-100 s (was 25-55 s), new species every 90-150 s (was
    30-60 s). Per-frame allocations removed (schooling aggregates, clock
    string). The debug console now prints a `[aquarium] stats` line every
    60 s (fish/bubble/sprite counts, pool size, bitmaps created, evictions,
    memory level / limit % / available KiB) and flushes unused art on a
    low-memory warning. Needs a 20+ min run on Melly's Roku to confirm.

- **Roku OS 15.3.4 sideload failure deletes channel package:** Sideloading a
  package with any BrightScript compilation or syntax error (e.g., bare `try`
  without `catch`, `end sub` on a function, duplicate definitions) causes
  Roku OS to uninstall the developer application entirely, leaving `"packages": []`
  on the device. `tools/deploy_roku.py` was hardened to parse and surface
  `Install Failure` / `Syntax Error` strings, but packages must be compiled
  locally in `brs-engine` before attempting any hardware sideload.
- **Canvas-grab vs. RenderTarget bake discrepancy ("Boxes around fish"):**
  Capturing the on-screen WebGL canvas via `bake_sheets.py` + `?bake=` captures
  the opaque water backdrop (corner alpha 255), drawing bright bounding boxes
  around fish sprites on the Roku compositor, and leaves the pipeline vulnerable
  to live scene state regressions. Headless transparent `WebGLRenderTarget`
  via `pilot_bake.py` / `swim_film_driver.js` is the only valid path.
- **Simulator port and worktree collision:** Running simulators from temporary
  directories (e.g. `:8666` serving a stale zip from `Temp/kilo/`) caused an
  agent to verify obsolete code for an hour. All local servers must verify
  `Content-Length` against the active build zip before asserting test verdicts.
- **Dangling worktree corruption:** Deleting worktree directories from disk
  without running `git worktree remove` leaves git in a corrupted state
  (`prunable gitdir points to non-existent location`).
- **Stale root documentation:** Root `AGENTS.md` drifted out of sync with
  `tools/webgl/coord/BOARD.md`, causing incoming agents to misread git status
  and restart live servers mid-measurement.

---

## Architectural Review & Operational Roadmap (Post-v0.25.3)

A deep review of recent commit history (`4d82739..e5dd1cc`), multi-agent coordination
logs (`tools/webgl/coord/`), and runtime failures reveals that while the technical
strategy (baking 3D WebGL simulations into 2D Roku sprite sheets) is completely sound,
operational friction and technical debt are impeding progress. The following roadmap
establishes the concrete engineering reforms required to scale the project.

### ┬º 1. Multi-Agent Coordination Protocol & Workspace Health

Recent multi-agent collaboration (Slot A opencode, Slot B qwen, Slot C) produced rapid
strides but suffered severe collision hazards:
- **Git Worktree Drift:** Slot B pushed `HEAD:main` remotely (`git push origin HEAD:main`),
  advancing `origin/main` by 73 commits while the primary checkout (`c:\Users\joshu\Projects\roku-aquarium`)
  remained pinned at `4d82739`. Furthermore, worktrees deleted from disk left git with
  prunable, corrupted worktree metadata.
- **Stale Root Docs as Poisoned Context:** `AGENTS.md` in the root checkout retained
  obsolete PIDs, a stale working-tree SHA (`77beb69`), and instructions to restart
  `serve.py` after every push (violating protocol v2 and killing active measurements).
- **Task Claim Races:** Agents announced tasks in prose rather than pushed commit claims,
  leading to duplicate implementations and accidental clobbering of uncommitted files.

**Reforms & Policies:**
1. **Single Source of Truth:** `tools/webgl/coord/BOARD.md` is the sole live board.
   `AGENTS.md` must contain only invariant repo rules and point directly to `BOARD.md`.
2. **Worktree Lifecycle Discipline:** Worktrees must be created and removed strictly via
   `git worktree add` and `git worktree remove`. Local `main` on the primary checkout must
   be kept fast-forwarded with `git merge --ff-only origin/main`.
3. **Commit Claim Enforcement:** A task is claimed only when an agent pushes a commit
   marking `[~slot]` on `BOARD.md`. If a push is rejected, the agent rebases; if the
   claim was taken, the agent picks another task without touching disputed code.

### ┬º 2. Pipeline Unification: Eliminating the Dual-Bake Hazard

The project suffered a major regression where fish on Roku displayed bright rectangular
bounding boxes. This was traced directly to having two divergent bake pipelines in the repo:
- **Pipeline 1 (Canvas Screen-Grab):** `tools/webgl/bake_sheets.py` navigated to
  `main.js?bake=<id>`, adjusted on-screen canvas parameters, and attempted to clear
  backgrounds, disable fog, and turn off shadows. In attempting to patch this path,
  an agent accidentally reverted five loft species to old placeholder GLBs (`models/*.glb`).
- **Pipeline 2 (Headless Transparent RT):** `tools/webgl/pilot_bake.py` driving
  `tools/webgl/pilot/swim_film_driver.js` rendered fish directly to an off-screen
  `WebGLRenderTarget` with linear ACES tone-mapping, isolated lighting, and true alpha.

**Reforms & Policies:**
1. **Ruthless Deprecation:** Pipeline 1 is deprecated immediately. All `?bake=` URL query
   handling, `bakeFish` hooks, and ad-hoc bake branches in `tools/webgl/main.js` must be deleted.
2. **Single Canonical Bake CLI:** All sprite sheet generation must run through one unified
   CLI command:
   ```bash
   python tools/bake.py --species <id> --frames 24 --out images/fish/
   ```
   This tool will exclusively invoke the headless `WebGLRenderTarget` path.
3. **Permanent Alpha & Seam Gates:** Every generated sheet must pass `zip_verify_art.py`:
   - Must divide evenly into the configured frame count (e.g. 24 cells).
   - All 4 corners of every single cell must have alpha = 0 (no sheet boxes).
   - Left/Right sheets must maintain exact 1.0000 mirror parity.
   - Loop seams must wrap within $0.61 - 1.15\times$ of the interior pose-speed spread.

### ┬º 3. Git Asset Hygiene & Storage Decoupling (The 130MB+ Blob Crisis)

While 3D `.glb` meshes were properly git-ignored and decimated via `decimate_fish.py`,
the repository committed over **130 MB of uncompressed master PNGs and review GIFs**
into `tools/webgl/pilot/`:
- `raccoon_butterfly_master.png`: 19.68 MB
- `ornate_butterfly_master.png`: 16.76 MB
- `tang_master.png`: 15.78 MB
- `convict_tang_master.png`: 13.92 MB
- `achilles_tang_master.png`: 13.35 MB
- `parrotfish_master.png`: 13.15 MB
- `humuhumu_master.png`: 12.70 MB
- `moorish_idol_master.png`: 11.66 MB
- `saddle_wrasse_master.png`: 11.57 MB
- `stripebelly_puffer_master.png`: 8.77 MB
- `anthias_master.png`: 6.00 MB
- Multiple 3-4 MB contact sheets and multi-megabyte review GIFs.

Git is designed for text delta compression; committing multi-megabyte binary PNGs on every
bake iteration permanently bloats `.git/objects` and degrades clone/fetch performance.

**Reforms & Policies:**
1. **Gitignore Intermediate Masters:** Immediately add `tools/webgl/pilot/*_master.png`,
   `*_contact.png`, and `*.gif` to `.gitignore`.
2. **Decouple Intermediate Renders:** Intermediate full-resolution master frames belong in
   a local build cache (`dist/pilot/` or `.cache/bakes/`), never in git.
3. **Commit Only Production Sprites:** Git should track only the final downscaled, cropped,
   and palletized runtime sprite sheets in `images/fish/`.

### ┬º 4. Channel Architecture: Modularizing the 4,000-Line BrightScript Monolith

`source/main.brs` has grown to **3,967 lines** in a single file. This monolith combines
the engine game loop, fish behavioral state machines, boids clustering, solar/celestial math,
water color gradients, caustic animation, scenery layer blitting, visitor lifecycle, and
memory bitmap pooling.

Because BrightScript is an interpreted, weakly-typed language, editing a 4,000-line monolith
consistently introduced trivial syntax regressions that made it to device testing:
- Replacing semicolons with colons (`4b631b9`)
- `end sub` instead of `end function` (`aba8405`)
- Duplicate function declarations (`124db74`)
- Bare `try` without `catch` crashing sideloads and wiping the channel package.

**Modularization Plan:**
Roku's build packaging automatically compiles and links all `.brs` files located in `source/`.
`source/main.brs` will be systematically refactored into focused, single-responsibility modules:

| Target Module | Estimated Lines | Responsibilities |
|---|---|---|
| `source/main.brs` | ~300 | `RunUserInterface`, event message pump, screen initialization, tick loop |
| `source/fish_catalog.brs` | ~450 | `fishCatalog()`, species traits, bounds, frame counts, speed bands |
| `source/fish_behavior.brs` | ~850 | Boids schooling, predator dash states, territory defense, grazing pecks |
| `source/environment.brs` | ~650 | NOAA sunrise/sunset math, light buckets, water color ramps, caustic tiles |
| `source/compositor.brs` | ~750 | `roCompositor` setup, bitmap pool LRU cache, 24f frame slicing, turn sheets |
| `source/creatures.brs` | ~500 | Rare visitors (honu, hihimanu), bottom dwellers, garden eel colony |
| `source/diagnostics.brs` | ~450 | Telnet console stats, memory watermark checks, FPS calculation |

### ┬º 5. Automated Pre-Flight Test Suite & Hardware Sideload Safety

Sideloading broken builds to Roku hardware currently carries an extreme penalty: on OS 15.3.4,
a compilation error deletes the installed channel package, forcing manual intervention.
Furthermore, testing against stale simulator builds wasted hours of development time.

**Safety Tooling Architecture:**
A single pre-flight gate script will be established:
```bash
python tools/test_channel.py
```
This script must pass before `tools/deploy_roku.py` is permitted to upload to hardware:
1. **BrightScript Static Analysis:** Parse and compile all `source/*.brs` files using headless
   `brs-engine` or an AST parser to catch syntax errors, mismatched block terminators, and
   duplicate declarations offline.
2. **Art Integrity Gate:** Run `tools/webgl/pilot/zip_verify_art.py` against all package sheets
   to ensure 24-frame division, corner transparency, and loop-seam integrity.
3. **Zip Budget & Content-Length Check:** Validate that the channel zip is within budget
   and that simulator instances match the freshly built artifact SHA.

---

### ┬º 6. Phase 10 ΓÇö 24-Frame Photo-Real Baked Fleet & Two-Layer Library

- **24-Frame Fleet Status:** Complete. All 12 catalog species re-filmed through the transparent
  RenderTarget driver. 24 distinct frames per cycle, zero box artifacts. Cleaner wrasse
  frame-doubled 12->24 to preserve the 24f contract.
- **Hardware Memory Verification:** Confirmed on Melly's Roku 3830R: 4 live 24f sets consume
  10,589 KiB at runtime (active bucket only). Live-set cap of 5 holds safely.
- **Next: Two-Layer Architecture Spike:**
  - Build skinny installer channel (< 3.5 MB cert budget).
  - Implement background HTTP downloader to stream extended art sets from local PC / CDN
    into Roku persistent storage (`pkg:/` vs `tmp:/` cache).
  - Add fallback logic ensuring the channel runs cleanly with embedded low-res art if
    offline.

### ┬º 7. Phase 11 ΓÇö Real 3D Reef Rebuild & Photogrammetry Colony Assets

The low-poly appearance of the reef backdrop has been formally audited via
`tools/webgl/pilot/reef_census.py`:
- `rock_09` (the ridge boulder, ~50 instances) is capped at 12.4k triangles.
- `fan_coral_cluster_low` source is only 2.2k triangles.
- Small coral colonies range from 7k to 31k triangles from 200k-650k scans, with 2K textures.

**Reef Overhaul Roadmap:**
1. **Asset Source Upgrade:** Re-decimate full-resolution photogrammetry coral colonies at
   5-10x poly budget for foreground instances.
2. **PBR Material Enhancement:** Upgrade foreground hero rock instances to 4K diffuse and
   normal maps from Poly Haven sources.
3. **Vertex-Level Contact Fusion:** Build on the v0.25.2 bommie clustering (11 anchor+satellite
   clusters + 9 solos), maintaining base overlap gaps between 0.05 and 0.30 units so rock
   and coral structures naturally fuse into contiguous geologic formations.

### ┬º 8. Phase 12 ΓÇö Living Bottom Dwellers & Creature Polish

- **Garden Eels:** Procedural placeholder sheets (`e136245`) produced flat, solid-colored
  rectangular plates that failed visual review. `creaturesEnabled()` is currently hard-gated
  to `false`. The task: model 3D garden eel lofts, film through the transparent RT pipeline
  with soft burrow contact shadows, eliminate base plates, and enable the colony
  retract-on-predator state machine.
- **Crevice Moray:** Position a 3D-filmed moray eel emerging from mid-reef cavern crevices,
  increasing activity during night lighting buckets.
- **Sand Crabs:** Implement sand-floor traversing hermit crabs with natural gait cycles.

### ┬º 9. Tooling Consolidation & Directory Reorganization

The `tools/` tree has accumulated over 100 loose scripts and one-off probes. A cleanup
initiative will reorganize tooling into dedicated functional packages:
- `tools/bake/`: Unified bake CLI and film drivers.
- `tools/verify/`: Art verification, seam checking, and static analysis gates.
- `tools/deploy/`: Sideload and packaging utilities.
- `tools/archive/`: One-off forensic scripts (`spotfin_recover.py`, `turn_vfit.py`,
  `turn_edge_where.py`, historical REA scripts) preserved for documentation but
  isolated from active production pipelines.
