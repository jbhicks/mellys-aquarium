# fish-3d pipeline credits and licenses

The v0.18.1 yellow tang is rendered offline from two openly-licensed inputs:

| Asset | Source | License |
|---|---|---|
| Yellow tang sculpt (`models/yellow_tang.glb`) | [Sketchfab: "Yellow Tang" by arwenrivendell](https://sketchfab.com/3d-models/yellow-tang-9c25121d214a4746b9b51df85e329a51) — also the geometry base for the convict and Achilles tang skins | [CC Attribution 4.0](http://creativecommons.org/licenses/by/4.0/) |
| Orange-lined triggerfish sculpt (humuhumu body) | [Sketchfab: "Orange Lined Triggerfish" by MTSUichthyology](https://sketchfab.com/) | [CC Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Stylized parrotfish sculpt (parrotfish body, also the inflated base for the stripedbelly puffer) | [Sketchfab: "Stylized Parrot Fish" by SammyCAnimation](https://sketchfab.com/) | [CC Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Copperband butterflyfish sculpt (loaded directly, own textures, WebGL fleet) | [Sketchfab: "Copperband Butterflyfish" by Dsanchez13](https://sketchfab.com/3d-models/copperband-butterflyfish-f96d04dc6ccb4fe4861622ea24fae361) | [CC Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) |
| All skin source images | repo `tools/fish-photo/src/*.jpg` (AI-baked side profiles from Commons references; full license lineage in `references` doc of fish-photo) | CC BY-SA lineage (per file) |
| Spotfin reference photo, current (`tools/fish-photo/src/spotfin_butterflyfish_jacobson.jpg`, adopted 2026-11-14 v0.25.24) | [Commons: "Chaetodon ocellatus 325258505.jpg"](https://commons.wikimedia.org/wiki/File:Chaetodon_ocellatus_325258505.jpg) — photograph by Pauline Walsh Jacobson (iNaturalist / GBIF reviewed) | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| Milletseed butterflyfish reference (`tools/fish-photo/src/milletseed_butterflyfish_irvine.jpg`, adopted 2026-11-15; first **Hawaiian-endemic** direct-2D candidate) | [Commons: "Chaetodon miliaris 502143413.jpg"](https://commons.wikimedia.org/wiki/File:Chaetodon_miliaris_502143413.jpg) — photograph by Thomas Irvine | [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/) |
| Pyramid butterflyfish reference (`tools/fish-photo/src/pyramid_butterflyfish_zerpe.jpg`, adopted 2026-11-16; taxon corrected from the palette story's mis-ID "*Chaetodon auriga*") | [Commons: "Pyramid butterflyfish (Hemitaurichthys polylepis) (49605552652).jpg"](https://commons.wikimedia.org/wiki/File:Pyramid_butterflyfish_(Hemitaurichthys_polylepis)_(49605552652).jpg) — photograph by Rickard Zerpe, Raja Ampat (the species is Hawaiian as well; the Hawaiian PMNM frames could not be isolated cleanly) | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| Flame angelfish reference (`tools/fish-photo/src/flame_angel_maerz.jpg` + `flame_angel_maerz.polys.json`, adopted 2026-11-19; closes the fleet red-census gap) | [Commons: "Centropyge loricula, 2010.jpg"](https://commons.wikimedia.org/wiki/File:Centropyge_loricula,_2010.jpg) — photograph by Andreas März | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| Flame angelfish reference, SUPERSEDED 2026-12-01 by the 2012 frame below (`tools/fish-photo/src/flame_angel_maerz.jpg` + `flame_angel_maerz.polys.json`, adopted 2026-11-19; still the photo the SHIPPED sheet was cut from) | [Commons: "Centropyge loricula, 2010.jpg"](https://commons.wikimedia.org/wiki/File:Centropyge_loricula,_2010.jpg) — photograph by Andreas März | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| Flame angelfish reference, re-adopted source (V-42 word 2026-12-01) (`tools/fish-photo/src/flame_angel_maerz2012.jpg` + `flame_angel_maerz2012.polys.json`; **source photo only — no shipped byte derives from it yet; NOT PROMOTED — V-43 word 2026-12-01, so no shipped byte derives from it**) | [Commons: "Flame angelfish (Centropyge loricula).jpg"](https://commons.wikimedia.org/wiki/File:Flame_angelfish_(Centropyge_loricula).jpg) — photograph by Andreas März, 2012 | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| Clown wrasse reference (`tools/fish-photo/src/clown_wrasse_zerpe.jpg` + `clown_wrasse_zerpe.polys.json`, adopted 2026-11-19; closes the fleet magenta/pink-census gap) | [Commons: "Yellowtail coris (Coris gaimard) (25632690057).jpg"](https://commons.wikimedia.org/wiki/File:Yellowtail_coris_(Coris_gaimard)_(25632690057).jpg) — photograph by Rickard Zerpe | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| Humuhumu reference (`tools/fish-photo/src/humuhumu_photo.jpg`, accessed 2026-12-10; human pick from the served shortlist — candidate for a future re-cut, NOT PROMOTED; the shipped `humuhumu` render is untouched) | [Commons: "Rhinecanthus rectangulus Gratwicke.jpg"](https://commons.wikimedia.org/wiki/File:Rhinecanthus_rectangulus_Gratwicke.jpg) — photograph by Brian Gratwicke | [CC BY 2.0](http://creativecommons.org/licenses/by/2.0/) |
| Hawaiian sergeant reference (`tools/fish-photo/src/hawaiian_sergeant_photo.jpg` + `hawaiian_sergeant_photo.polys.json`, accessed 2026-12-09; direct-2D source-photo route — **PROMOTED 2026-12-24 (v0.25.50)** replacing the blurry eyeless 3D sculpt) | [Commons: "Abudefduf abdominalis 122817737.jpg"](https://commons.wikimedia.org/wiki/File:Abudefduf_abdominalis_122817737.jpg) — photograph by jeyre | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Spotfin reference photo, superseded (`tools/fish-photo/src/spotfin_butterflyfish.jpg`, gate photo 2026-11-11 - 2026-11-14; the earlier NOAA PD candidate was rejected by mask measurement - reef sprawl) | [Commons: "Chaetodon ocellatus, Cuba"](https://commons.wikimedia.org/wiki/File:Chaetodon_ocellatus,_Cuba.jpg) — photograph by Fernando Herranz Martín, Animalandia (Educa Madrid) image 5096 | [GPL](http://www.gnu.org/licenses/gpl.html) |
| WebGL reef kit (15 low-poly corals, rocks, arch, fans) - **no longer used**: the cartoon foreground was dropped, and the reef is now the procedural coral kit in `main.js` plus the photogrammetry scan | [Polyfork — Coral Reef kit](https://polyfork.dev/kit/coral-reef-a7128a) (e.g. reef-swim-through-arch-648930, encrusted-reef-boulder-972d95, staghorn-coral-422d23) | Polyfork Free — commercial use, attribution not required, no redistribution of raw files (hotlink only) |
| Scanned boulders (Poly Haven `rock_09` 2K glTF + textures, Git-ignored like the fish GLBs) | [Poly Haven — Rock 09](https://polyhaven.com/a/rock_09) by Jenelle van Heerden | [CC0](https://polyhaven.com/license) |
| Photogrammetry reef (decimated 120k-face GLB, Git-ignored) | [Underwater Coral Reef Photogrametry 3D Scan](https://sketchfab.com/3d-models/underwater-coral-reef-photogrametry-3d-scan-ef94bf857d2a4af5b3691d19d57baaaa) by VIVID REALITY | [CC Attribution 4.0](http://creativecommons.org/licenses/by/4.0/) |
| Scallop shells for the WebGL reef (Argopecten gibbus, PRI 50125; decimated to 18k faces, 18 clones laid out on the sand; Git-ignored) | [Sketchfab: "Argopecten gibbus (PRI 50125)" by Digital Atlas of Ancient Life](https://sketchfab.com/3d-models/argopecten-gibbus-pri-50125-ae909c439e2c42d9a8cce8196513ec9d) | [CC0 Public Domain](http://creativecommons.org/publicdomain/zero/1.0/) |

## Clown wrasse (adopted 2026-11-19, FLEET-01 magenta/pink-census gap)

**Adopted:** [Commons: "Yellowtail coris (Coris gaimard)
(25632690057).jpg"](https://commons.wikimedia.org/wiki/File:Yellowtail_coris_(Coris_gaimard)_(25632690057).jpg)
— Rickard Zerpe, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/),
2573×1930, Lembeh Strait 2018. Terminal-phase *Coris gaimard*: the palette
story's named second gap species (magenta/pink 2.0%, want 5). Same in-situ
chroma-continuum situation as the flame (sand/gravel), so the same
**anatomical-mask** route: one polygon traced on a 100 px overlay grid (two
iterations: head/jaw drop corrected, tail fan restored to the true fin margin),
stored as `clown_wrasse_zerpe.polys.json` next to the photo (provenance law),
intersected with the dilated chroma matte by `cutout_subject.py --poly`.
Interior colour is untouched photo pixels — the pigment and tone gates judge
the real photograph (pigment keep 78%, tone 0.973). Scouted-rejected refs
(2026-11-19): Low 2005 CC BY 2.0 (dark initial phase — no pink in census
bucket), Delso DD 67 CC BY-SA 4.0 (terminal, but mouth contacts hydroids +
second fish in frame), Loarie Poipu CC BY 4.0 (Hawaiian, rejected during
review). The single-component cut bakes 131×39 px content at cell (135, 52).

## Flame angelfish (adopted 2026-11-19, FLEET-01 red-census gap)

**Adopted:** [Commons: "Centropyge loricula, 2010.jpg"](https://commons.wikimedia.org/wiki/File:Centropyge_loricula,_2010.jpg)
— Andreas März, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/), 3071×1728.
This is an **in-situ** photo (red rubble continuum), so neither the plane keyer
(`cutout.py`) nor pure chroma keying survived it: the fish is chromatically
continuous with its background. The shipped cut is the **anatomical-mask** path:
three polygons (disc, tail, ventral fin) traced on a 100 px overlay grid, stored
as `flame_angel_maerz.polys.json` next to the photo (provenance law), intersected
with a dilated chroma matte by `cutout_subject.py --poly`, then core-filtered
(erosion-80 touch + <5% speck drop). Interior colour is untouched photo pixels —
the pigment and tone gates judge the real photograph (tone 0.969).
Scouted-rejected refs (2026-11-19): Gratwicke CC BY 2.0 (fish in gorgonian,
contact), März 3699×2466 (3/4 view breaks the flat-profile law), Karner CC BY 2.0
(tilted + other fish in frame), Hal ×2 (contact / left-facing), Toronto zoo
(cluttered tank). The single-component cut bakes 101×51 px content — the
flattest fleet member, honest to the 2010 photograph; the translucent tail over
dark background reads brownish, which is how the fin actually looks in the ref.

## Flame angelfish source re-adoption (V-42 word 2026-12-01, candidate only)

**Adopted as source:** [Commons: "Flame angelfish (Centropyge loricula).jpg"]
(https://commons.wikimedia.org/wiki/File:Flame_angelfish_(Centropyge_loricula).jpg) — Andreas März,
[CC BY 2.0](https://creativecommons.org/licenses/by/2.0/), 3699×2466, 2012. Same photographer and same
licence as the 2010 frame above, so this is a credits-row swap and not a new licence review.
Provenance verified against the Commons API (title/artist/license/size) AND the staged bytes are
**byte-identical to the upstream original** (`md5 987f28111b402770789c68ad9632179a`, re-downloaded and
compared 2026-12-01).

**Why.** FA-V32 asked for a photo with a readable caudal fan. The 2010 cut's fan bakes to an amorphous
brown mass at sprite scale — the fault that opened FA09. Measured on the sheet the tank actually plays
(`tools/webgl/pilot/fa42_ab.py`, 12 frames, 105×85 cell): the 2012 cut's fan reads as a ray-striated fan
on a slender peduncle; fan hue 9°→20.5°, saturation 55%→61%, fan area +2.1%.

**Costs, measured, not hidden.** The 2012 frame is the 3/4 view the 2026-11-19 scouting note rejected
("breaks the flat-profile law"): fish height grows 52→63 px (**+21.2%**) at the same 99.5 px length, and
the bars are softer because the subject downscales 31× vs 25×. Two fleet identity laws
(`pigment_landmarks.py`, `identity_mark_check.py`) now report **SKIP — photo shows no true-black ink**
for this species, because this individual's bars are maroon rather than true black. Shipped bytes are
UNCHANGED: no sprite in `images/fish` and no entry in `bake_provenance.json`/the manifest derives from
this photo. Sheet promotion was refused 2026-12-01 (V-43): in-tank measurement showed the fan's colour advantage does not reach the screen (+0.4 sat pts) while the height cost does (+13.7%%).

**Matte.** Anatomical-mask path again (`cutout_subject.py --poly`), two polygons (body+fins, caudal fan)
traced on a 100 px overlay grid over the full-resolution frame and iterated against an alpha-over-grey
render and an alpha-boundary overlay; stored as `flame_angel_maerz2012.polys.json` beside the photo
(provenance law). Cut 3139×1964, 58% opaque.

## Spotfin reference lineage (adopted 2026-11-14, v0.25.24)

Pigment audit (`%TEMP%/opencode/spotfin24/spotfin_ref_measure.py` + `spotfin_wb_audit.py`)
had shown the Cuba GPL photo above to be a washed-out individual: torso core
mean saturation 0.165, near-white 48.9% of body, 0% orange, lemon-yellow (sat ~0.28) fins.
A normally pigmented *C. ocellatus* has pearly white-to-silvery flanks with **vivid yellow
dorsal/anal/caudal fins and yellow rear wash** (fin sat 0.50-0.75 measured) plus a crisp
black eye band and black dorsal ocellus (refs: [en-wiki](https://en.wikipedia.org/wiki/Spotfin_butterflyfish)
CC BY-SA, [de-wiki](https://de.wikipedia.org/wiki/N%C3%B6rdlicher_Falterfisch) CC BY-SA,
PD NOAA plate `File:Chaetodon ocellatus NOAA.jpg`). The Cuba photo was therefore
rejected by measurement — not for its license but because art graded against it
faithfully shipped a pale fish.

**Adopted:** [Commons: "Chaetodon ocellatus 325258505.jpg"](https://commons.wikimedia.org/wiki/File:Chaetodon_ocellatus_325258505.jpg)
(960x720, deep-water bg) — Pauline Walsh Jacobson, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
(credit + link, no SA on derivatives). Side-on, nose right, unblemished, fins intact;
cutout-verified with `cutout.py` + closing repair (band ~12x47 px, ocellus ~10x10 px at
88 px cell). In-tree it is stored white-balanced with foreign blobs neutralised and
tightly cropped (774x534) as `tools/fish-photo/src/spotfin_butterflyfish_jacobson.jpg`.
The re-cut GLB/skin/sheets (v0.25.24) carry its pigment: the graded tank render reads
179 mean luma / 9.6% blue / 26.4% yellow against the photo's 187 / 11.4% / 26.1%,
and the black eye band / caudal ocellus survive the lit rig as near-black ink
(new `--dark-ink` retone pass; see `tools/sim/spotfin_reference_recut_v0.25.24.json`).

**Fallback (not needed):** [Commons: "Pez mariposa de aletas moteadas ..., San Pedro, Belice, DD 72.jpg"](https://commons.wikimedia.org/wiki/File:Pez_mariposa_de_aletas_moteadas_(Chaetodon_ocellatus),_San_Pedro,_Belice,_2025-12-18,_DD_72.jpg)
— Diego Delso, CC BY-SA 4.0 (ShareAlike would burden the derivative art; kept only as
a documented fallback).

Excluded at survey time: `File:Chaetodon ocellatus in Madagascar Reef.jpg` (identity -
Indian Ocean locality contradicts the western-Atlantic species), `ccby2_serc` plate
(nearly transparent caudal fin: silhouette loss), NOAA/Gratwicke/aquarium shots
(diagonal posture or translucent tail).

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

### REEF-09 / V-72 far-fan crossed cutout (tracked 2026-12-08)

| asset | source | license | date | attribution / notes |
|---|---|---|---|---|
| `tools/webgl/assets/cutouts/fan_far_card.glb` (3,841,752 B, sha256 `f376a8a569f40e01f32708799026aef007487f37b01afe44fad75fcd92048063`; 8 tris / 4 crossed planes, `alphaMode BLEND`, doubleSided) — apparent-size LOD for mid+far `fan_med` places (V-66 option A / V-72 option E). Flat-emission ortho bakes of our own shipped `fan_coral_med_small.glb` (Fan Coral Med above) at az 0/60/120; bake script was `tmp/v66/far_card_bake.py` (gitignored). Not a new scan. | Derivative of Fan Coral Med (Valery.Li) via project bake | CC BY 4.0 (inherits scan); bake is project-authored | 2026-12-07 bake / 2026-12-08 tracked promotion | "Fan Coral Med — Valery.Li, CC BY 4.0; cutout bake Melly's Aquarium 2026-12-07" |

Notes:
- The sculpt is untextured geometry; the skin comes from photo projection
  (planar side projection, leveled) plus a painted pupil/catchlight and the
  body gradient fill. No pixels of the sculpt's silhouette art are used.
- CC-BY and CC-BY-SA require attribution: this file is the attribution for
  anything produced by `tools/fish-3d/`. Keep new species entries here.
- AI-generated assets are allowed. Each entry must record the prompt, the
  generative model/service, and the generation date so provenance is
  reconstructible. Generated outputs still pass the same fleet/scene gates.

## AI-generated _v2 models (user-provided, 2026-11-16)

The `_v2` GLBs under `/mnt/media/roku-aquarium/artifacts/fish-3d-models` are
user-generated AI assets. The exact prompts, generative service/model, and
per-asset generation date are held by the user; this table records the
integration path and current status so provenance is reconstructible.

### Fish

| asset | source / prompt | model / service | date | license | use / status |
|---|---|---|---|---|---|
| Achilles_Tang_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | v2 geometry + skin in 3D pipeline |
| Common_Parrotfish_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | v2 geometry + skin in 3D pipeline |
| Convict_Tang_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | v2 geometry + skin in 3D pipeline |
| Garibaldi_Damselfish_Vibrant_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | v2 geometry + flat-lit skin in 3D pipeline |
| Green_Chromis_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | v2 geometry + flat-lit skin in 3D pipeline |
| Hawaiian_Sergeant.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | direct-2D sheets + v2 geometry in 3D pipeline |
| Humuhumu_Reef_Triggerfish_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | v2 geometry + skin in 3D pipeline |
| Lyretail_Anthias_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | v2 geometry + skin in 3D pipeline |
| Mandarin_Fish_Vibrant_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | v2 geometry + flat-lit skin in 3D pipeline |
| Moorish_Idol_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | v2 geometry + skin in 3D pipeline |
| Ornate_Butterflyfish_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | v2 geometry + skin in 3D pipeline |
| Pacific_Blue_Tang_Vibrant_Refined_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | v2 geometry + flat-lit skin in 3D pipeline |
| Queen_Angelfish_Vibrant_Refined_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | v2 geometry + flat-lit skin in 3D pipeline |
| Raccoon_Butterflyfish_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | v2 geometry + skin in 3D pipeline |
| Yellow_Tang_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | v2 geometry + skin in 3D pipeline |

### Corals

| asset | source / prompt | model / service | date | license | use / status |
|---|---|---|---|---|---|
| Montipora_capricornis_coral_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | WebGL reef scan |
| Pocillopora_meandrina_coral_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | WebGL reef scan |
| Porites_lobata_coral_v2.glb | user-provided AI prompt | user-provided generative service | 2026-11-16 | all rights reserved, project use | WebGL reef scan |

The Hawaiian sergeant's shipped direct-2D art is a side-profile render of the
user's AI-generated GLB, keyed on magenta and warped with `swim.py --frames 24
--turn --fill-holes`. The five new fish without photo skins use a flat
(emission) render of their v2 GLB as the planar skin source.

- The `models/` directory is git-ignored (29 MB binary); the download is
  reproducible with `sketchfab_download.py <uid>` using the token from
  Windows Credential Manager (service `sketchfab`, account `api`).
- Dump model UUIDs into this README when you add species.

## 2026-11-20 — de-lit source adoptions (ART-SOURCING first pass; photos, no AI)

Adopted under the rules in `docs/ART-SOURCING.md` (PD/CC0/CC-BY bake-safe;
CC BY-SA reference-only). Files: `tools/fish-photo/delit/`. All downloaded
2026-11-20 from the Commons `Special:FilePath` originals; byte sizes verified
against the data sizes published on each file page; license text read from the
file page itself the same day.

| Asset | Source | License | Date | Credit line to reproduce if the work or a derivative ships |
|---|---|---|---|---|
| `humuhumu_rectangulus_SI_PD.jpg` (2660×1476, sha256 `41366d35…`) — de-lit white-background specimen lateral; BAKE-SAFE albedo source (FISH-ART-06) | [Commons: File:Rhinecanthus rectangulus SI.jpg](https://commons.wikimedia.org/wiki/File:Rhinecanthus_rectangulus_SI.jpg) | Public domain (PD-USGov-SI; Smithsonian employee, US Gov work) | 2026-11-20 | "Sandra Raredon/Smithsonian Institution, public domain, via Wikimedia Commons" |
| `humuhumu_rectangulus_Gratwicke_CC-BY2.jpg` (3228×2198, sha256 `7d494690…`) — in-situ live-colour lateral; BAKE-SAFE reference | [Commons: File:Rhinecanthus rectangulus Gratwicke.jpg](https://commons.wikimedia.org/wiki/File:Rhinecanthus_rectangulus_Gratwicke.jpg) | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) | 2026-11-20 | "Brian Gratwicke, CC BY 2.0, via Wikimedia Commons" |
| `anthias_squamipinnis_Delso_REF-ONLY-CC-BY-SA4.jpg` (8688×5792, sha256 `dafc5ffa…`) — lyretail anthias group lateral; **REFERENCE-ONLY — NOT a bake source** (ShareAlike on derivatives). Feeds the named anthias de-lit-albedo need as anatomy/pigment reference | [Commons: File:Grupo de anthias cola de lira … DD 88.jpg](https://commons.wikimedia.org/wiki/File:Grupo_de_anthias_cola_de_lira_(Pseudanthias_squamipinnis),_parque_nacional_Ras_Muhammad,_Egipto,_2022-03-27,_DD_88.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 2026-11-20 | "Diego Delso, delso.photo, License CC BY-SA" (author's page additionally requests notification if used outside Commons — no derivative is shipped; reference use only) |

## 2026-11-20 — reef/coral/sand adoptions (ART-SOURCING pass 2; photos, no AI)

Files in `tools/reef-photo/ref/`; downloaded 2026-11-20, byte sizes equal the
source pages' published sizes (Commons API `iiprop=extmetadata|size`, NOAA media
page), license read from the source page same-day.

| Asset | Source | License | Date | Credit line if shipped |
|---|---|---|---|---|
| `coral_fan_Nicella_NOAA_EX2204_PD.jpg` (3840×2160, sha256 `d1926bb8…`) — REEF-03 hero-fan silhouette study; BAKE-SAFE | [NOAA OE media page](https://oceanexplorer.noaa.gov/multimedia/explorations-22puerto-rico-deepwaters-gallery-media-coral-fan/) hires | Public domain (NOAA; images "cannot be copyrighted") | 2026-11-20 | "Coral Fan and Brittle Star — NOAA Ocean Exploration, Illuminating Biodiversity in Deep Waters of Puerto Rico 2022, public domain" |
| `pavona_plate_Reef3734_NOAA_PD.jpg` (1920×2560, sha256 `589f0a23…`) — plate-coral reference; BAKE-SAFE | [Commons: File:Reef3734 - Flickr - NOAA Photo Library.jpg](https://commons.wikimedia.org/wiki/File:Reef3734_-_Flickr_-_NOAA_Photo_Library.jpg) | Public domain (PD-USGov-NOAA; FlickreviewR-verified) | 2026-11-20 | "Jean Kenyon/NOAA Photo Library, public domain, via Wikimedia Commons" |
| `sea_fan_ventalina_Tisquesusa_CC-BY4.jpg` (4288×3216, sha256 `8e1aa898…`) — shallow-water fan pigment/material ref; BAKE-SAFE | [Commons: File:Gorgonia ventalina - purple sea fan - Bay of Pigs - Cuba.jpg](https://commons.wikimedia.org/wiki/File:Gorgonia_ventalina_-_purple_sea_fan_-_Bay_of_Pigs_-_Cuba.jpg) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 2026-11-20 | "Tisquesusa, CC BY 4.0, via Wikimedia Commons" |
| `sand_aragonite_StJohn_CC-BY2.jpg` (3008×2000, sha256 `2a8b6458…`) — biogenic aragonite sand, first BAKE-SAFE substrate source for REEF-07 | [Commons: File:Scratch circle … (15801643058).jpg](https://commons.wikimedia.org/wiki/File:Scratch_circle_(pseudotrace)_on_aragonite_sand_beach_(San_Salvador_Island,_Bahamas)_1_(15801643058).jpg) | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) | 2026-11-20 | "James St. John, CC BY 2.0, via Wikimedia Commons" |

## 2026-11-20 — anthias bake-safe source adoptions (FISH-ART-06 art-round intake)

| Asset | Source | License | Date | Credit line if shipped |
|---|---|---|---|---|
| `anthias_squamipinnis_ThurnerHof_PD.jpg` (1821×1037, sha256 `0d13cbcc…`) — female lateral¾, the species PIGMENT LAW reference (measured body meanRGB (187,137,53), purple accents <=0.2%); BAKE-SAFE | [Commons: File:Juwelen-Fahnenbarsch Pseudanthias squamipinnis 0511173 Weibc.jpg](https://commons.wikimedia.org/wiki/File:Juwelen-Fahnenbarsch_Pseudanthias_squamipinnis_0511173_Weibc.jpg) | Public domain (API LicenseShortName, size == downloaded bytes) | 2026-11-20 | "BS Thurner Hof, public domain, via Wikimedia Commons" |
| `anthias_squamipinnis_Paillet_IFREMER_CC-BY4.jpg` + `..._2_CC-BY4.jpg` (both 4000×3000, sha256 `cfe63cd8…`, `5987b78d…`) — colony scenes, school-behavior/anatomy reference; BAKE-SAFE | [Commons: File:Barbier orange (Pseudanthias squammipinnis) (Ifremer 00619-73109 - 29083).jpg](https://commons.wikimedia.org/wiki/File:Barbier_orange_(Pseudanthias_squamipinnis)_(Ifremer_00619-73109_-_29083).jpg) / [...29084](https://commons.wikimedia.org/wiki/File:Barbier_orange_(Pseudanthias_squamipinnis)_(Ifremer_00619-73109_-_29084).jpg) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (API LicenseShortName, sizes == downloaded bytes) | 2026-11-20 | "Jerome Paillet / IFREMER, CC BY 4.0, via Wikimedia Commons" |

## 2026-11-20 — LIFE-01 garden-eel source references (adoption #4)

| Asset | Source | License | Date | Credit line if shipped |
|---|---|---|---|---|
| `garden_eel_hassi_Zerpe_CC-BY2.jpg` (1832×1374, sha256 `734c2e3b…`) — head-on portrait: eye-ring + spot-pattern PIGMENT LAW reference (measured: neutral patterned skin (154,163,150), eye-ring (203,177,67)); BAKE-SAFE | [Commons: File:Spotted garden eel (Heteroconger hassi) (28487993518).jpg](https://commons.wikimedia.org/wiki/File:Spotted_garden_eel_(Heteroconger_hassi)_(28487993518).jpg) | CC BY 2.0 (API LicenseShortName, size == downloaded bytes) | 2026-11-20 | "Rickard Zerpe, CC BY 2.0, via Wikimedia Commons" |
| `garden_eel_hassi_Sonse_CC-BY2.jpg` (4032×3024, sha256 `d3ee2bf0…`) — colony in situ, peek heights/spacing BEHAVIOR law; NOT a tone reference (actinic tank light; measured sand mean (151,168,223)); BAKE-SAFE | [Commons: File:Spotted Garden Eel, heteroconger hassi, Lisbon Oceanarium - 49707919707.jpg](https://commons.wikimedia.org/wiki/File:Spotted_Garden_Eel,_heteroconger_hassi,_Lisbon_Oceanarium_-_49707919707.jpg) | CC BY 2.0 (API LicenseShortName, size == downloaded bytes) | 2026-11-20 | "Sonse, CC BY 2.0, via Wikimedia Commons" |

## 2026-11-20 — FLEET-01 magenta species: pink maomao film source (PROMOTED 2026-11-22)

Candidate round (adoption) 2026-11-20, gates green; PROMOTED 2026-11-22 on the
human word (APPROVALS row 15): cruise + v1-turn sheets installed at
`images/fish/` (24f cruise r/l + 3-pose turn r/l, cell 110x48, v1-fallback law —
no turn2 art) and registered in catalog/art table/manifest. Production bytes
(sha256): `pink_maomao_r.png 963e26138df366be…557a1694`,
`pink_maomao_l.png e4ab52c44bcfdcd0…251afb3d`,
`turn_pink_maomao_r.png caf5215affc9e5f4…6fcda386`,
`turn_pink_maomao_l.png d651de832da92a5e…b9afcba5441` (full shas in
`tools/fish-3d/fish_manifest.json`; fleet legend + tank-stage evidence on the
hub). Fleet legend re-verified against the adopted photo below: `_r` faces
right (silhouette IoU 0.948 vs the mirrored lateral, eye-ring centroid at body
frac 0.80), magenta census survives (sheet 22.1% vs photo 23.2% body px).

| Asset | Source | License | Date | Credit line if shipped |
|---|---|---|---|---|
| `tools/fish-photo/src/maomao_longimanus_Gratwicke_CC-BY2.jpg` (3000×2000, 1104274 B == API size, sha256 `33db4988…`) — lateral, head left, black background; measured pigment law: mauve-pink body, magenta-family 15.7% of body px at mean RGB (178,109,124) | [Commons: File:Pink maomao Caprodon longimanus.jpg](https://commons.wikimedia.org/wiki/File:Pink_maomao_Caprodon_longimanus.jpg) — photograph by Brian Gratwicke | CC BY 2.0 (API LicenseShortName, size == downloaded bytes, verified 2026-11-20) | 2026-11-20 (candidate) / 2026-11-22 (promoted) | "Brian Gratwicke, CC BY 2.0, via Wikimedia Commons" |

## 2026-11-20 — LIFE-02 source intake: giant moray reference (adoption)

| Asset | Source | License | Date | Credit line if shipped |
|---|---|---|---|---|
| `tools/creatures-photo/ref/moray_eurostus_Meadows_NOAA_PD.jpg` (1648×1088, 1165072 B == API size, sha256 `2207e3a9…`) — lateral head/anterior, mouth open; measured law: body (107,99,62), dark spots (60,48,29), gold pore-speckle (178,185,122); ANATOMY+PIGMENT law, not a tone reference (flash-lit in-situ) | [Commons: File:Gymnothorax eurostus.jpg](https://commons.wikimedia.org/wiki/File:Gymnothorax_eurostus.jpg) — photograph by Dr. Dwayne Meadows, NOAA/NMFS/OPR | Public domain (API LicenseShortName+UsageTerms, size == downloaded bytes, verified 2026-11-20) | 2026-11-20 | "Dwayne Meadows, NOAA, public domain, via Wikimedia Commons" |

## 2026-11-20 — REEF-03 hero-replacement batch: Smithsonian CC0 coral scan (adoption)

| Asset | Source | License | Date | Credit line if shipped |
|---|---|---|---|---|
| `tools/webgl/assets/reef/coral/porites/Porites_compressa_divaricans_SI_CC0_150k.glb` (9,177,632 B == announced Content-Length, sha256 `860cac60…`; 150,000 tris, ONE welded connected component, bbox 0.072×0.087×0.096 m) — NMNH type specimen, holotype USNM 21269, Oʻahu (Kahana), Hawaiʻi; ADOPTED as the geometry source for the porites-family hero replacement (plan gate + decision rules R1-R5, DECISION-LOG 2026-11-20). Bone-white skeleton: pigment comes from our coral material law, not the scan. | [Smithsonian Open Access record](https://3d.si.edu/object/3d/montipora-danae:34b57d25-06d4-42b3-ac95-4c35cb361f6f) family; this object: `edanmdm:nmnhinvertebratezoology_13091`, GLB via `3d-api.si.edu` | CC0 (API `usage.access: CC0` on the source record, verified same-day 2026-11-20; byte size == announced) | 2026-11-20 | "Smithsonian National Museum of Natural History, CC0 via Smithsonian Open Access" |

## 2026-11-20 — REEF-03 hero-replacement batch 2: Smithsonian CC0 Montipora scan (adoption)

| Asset | Source | License | Date | Credit line if shipped |
|---|---|---|---|---|
| `tools/webgl/assets/reef/coral/montipora/Montipora_verrilli_auaensis_SI_CC0_150k.glb` (10,141,644 B == announced FILE_SIZE, sha256 `1331dedf…`; 150,000 tris, ONE welded component, bbox 0.098×0.052×0.099 m) — NMNH holotype USNM 68213 of *Montipora verrilli auaensis* Hoffmeister, 1925 (Tutuila, American Samoa); ADOPTED as the montipora-family geometry source. Species law: *M. verrilli* Vaughan 1907 (parent species) is IUCN-resident in Hawaiʻi (Bishop specimens Maui/Oʻahu/NWHI) — geometry is species-level; subspecies locality recorded honestly. Deployed family file is titled capricornis; the swap batch must reconcile the family name (capricornis is also Hawaiian, so the honest options are keep-as-stylized or re-derive from a capricornis source when one exists). Bone-white skeleton: pigment per coral material law. | [Smithsonian record edanmdm:nmnhinvertebratezoology_40357](https://3d.si.edu/object/3d/montipora-verrilli-auaensis:55a132d0-545e-4494-83bc-c641ebee8121) | CC0 (API `usage.access: CC0`, verified same-day 2026-11-20; bytes == announced) | 2026-11-20 | "Smithsonian National Museum of Natural History, CC0 via Smithsonian Open Access" |

## 2026-11-20 — REEF-03 hero-replacement batch 3: Smithsonian CC0 demosponge scan (adoption)

| Asset | Source | License | Date | Credit line if shipped |
|---|---|---|---|---|
| `tools/webgl/assets/reef/coral/coral_piece/Spongia_graminea_tampa_SI_CC0_150k.glb` (13,171,992 B == announced FILE_SIZE, sha256 `60c1ccc3…`; 150,000 tris, ONE welded component, bbox 0.247×0.199×0.195 m) — NMNH holotype USNM 23542 of *Spongia graminea tampa* de Laubenfels & Storr, 1958 (Florida Keys, Pepperfish Key); Demospongiae, Spongiidae. ADOPTED as the high-density geometry source for the coral_piece family's LOW-PIECE role. Form condition logged: the deployed Sketchfab piece is a tube-sponge bouquet; this specimen is a massive reticulate sponge — the swap batch places it where a low mass piece belongs, not the front tube-bouquet showpiece. Provenance correction: the family was never source-unknown — Sketchfab "Coral Piece" (Sharon Kunne) CC-BY 4.0 per sidecar + CREDITS line 109 (bake-safe); source==deployed (7,399 tris) is a published-mesh ceiling, not a provenance gap. Dry-specimen tone; pigment per coral material law. | [Smithsonian record edanmdm:nmnhinvertebratezoology_582717](https://3d.si.edu/object/3d/spongia-graminea-tampa:89605c8a-2341-4e46-9868-95ad6f1c9bf4) | CC0 (API `usage.access: CC0` on the 3d_package resource, verified same-day 2026-11-20; bytes == announced) | 2026-11-20 | "Smithsonian National Museum of Natural History, CC0 via Smithsonian Open Access" |

> Name reconciliation (2026-11-20 fleet-swap batch, DECISION-LOG): the deployed
> `montipora_coral_v2.glb`/`Porites_lobata_coral_v2.glb` AI files keep their names
> and identity (bytes unchanged); the CC0 scans take the geometry-source role at
> promotion. Family label stays "stylized reef coral"; *capricornis* in the file
> title is historical — honest geometry source is *M. verrilli* (Hawaiian-resident
> parent species), or a future capricornis-faithful scan.
> Promotion note (2026-11-20): the three CC0 scans above are now served by
> production main.js CORAL_SCANS (studio lane) with measured per-family tints;
> the superseded v2 AI meshes and the CC-BY showpiece keep their rows/bytes.
| `garden_eel_luteolus_Almbauer_PD.jpg` (5472×3648, sha256 `6c30c6cd…`) — lateral profile of the flipped species (human verdict 2026-11-20 "flip the species to H. luteolus"): clean side-on single eel, natural-color yellow->white gradient, eye/snout readable; dark tank background (crop/segment on cutout); SOURCE for the re-cut | [Commons: File:Heteroconger luteolus.jpg](https://commons.wikimedia.org/wiki/File:Heteroconger_luteolus.jpg) | Public domain (author's worldwide PD dedication on file page; Valued image) | 2026-11-20 | "Marco Almbauer, Public domain, via Wikimedia Commons" |

## MorphoSource acquisitions (tang-family anatomy arc)

- **CANDIDATE, not yet adopted (2026-11-21):**
  `tools/fish-3d/models/morphosource/UF_Fish_4456_mesh_lowpoly_edited.glb`
  (git-ignored; Draco-converted by MorphoSource's viewer route from
  `UF_Fish_4456_mesh_lowpoly_edited.zip` inside).
  Source: MorphoSource media 000775911 (ARK ark:/87602/m4/775911),
  photogrammetry of *Acanthurus triostegus triostegus*, specimen
  UF:FISH:4456, Florida Museum of Natural History Division of Ichthyology.
  License/terms: FLMNH MorphoSource digital data policy — non-commercial use,
  attribution + citation of UF:FISH:4456 and the media ARK in anything that
  references derivatives; no re-archiving of the original. 3,122,978 verts,
  unit meters, single mesh, normals + UVs, no textures.
  Sibling media: 000775900 (source photo series), 000775904 (highpoly mesh) —
  not downloaded (photo/textures come from live references per pipeline law).

## REEF-06c right-wall boulders (Poly Haven CC0, promoted 2026-11-22)

Provenance merged from the lane's staged record
(`/tmp/opencode/reef06c/PROVENANCE-append.json`; source metadata verbatim from
`/tmp/opencode/reef06a/PROVENANCE.json`, Poly Haven assets API fetch,
REEF-06a-P1). All CC0 per https://polyhaven.com/license (library-level policy +
per-asset page/author/date below). AI/scan policy note: photogrammetry scans,
**no prompt, no model** — `prompt: none`, `model: none`. GLB conversions made
locally with trimesh (.gltf+sidecar .bin -> single .glb, textures embedded); no
geometry, UV, or texture resampling beyond glTF packaging. Git-ignored like the
fish GLBs; intake SHAs below pin the exact bytes baked into `mid_reef.png`.

| asset | role in REEF-06c candidate (promoted) | author / page / published | intake GLB sha256 (source gltf / bin) |
|---|---|---|---|
| `namaqualand_boulder_04` | hero boulder (`mid_boulder04`, x27 z−15.5 h6.5 yaw1.2, base y −14.16) | Jenelle van Heerden — [polyhaven.com/a/namaqualand_boulder_04](https://polyhaven.com/a/namaqualand_boulder_04) — 2024-10-08 | `7a22513b…f8123a` (gltf `04c858a3…192078`, bin `99ba28dd…85318a`) |
| `boulder_01` | right-wall de-clone rock (replaces rock_09 clone 1013) | Rico Cilliers — [polyhaven.com/a/boulder_01](https://polyhaven.com/a/boulder_01) — 2024-02-06 | `cb1c3c45…0cc640` (gltf `51487934…4019e92`, bin `7f5b0650…db4232d7`) |
| `namaqualand_boulder_06` | right-wall de-clone boulder (replaces rock_09 clone 1016) | Greg Zaal & Jenelle van Heerden — [polyhaven.com/a/namaqualand_boulder_06](https://polyhaven.com/a/namaqualand_boulder_06) — 2024-10-08 | `8abf569a…d3734e` (gltf `4331febb…6d49db`, bin `c74e1f84…ac5e08f3`) |
| `rock_07` | right-wall de-clone rock (replaces rock_09 clone 1020) | Jenelle van Heerden — [polyhaven.com/a/rock_07](https://polyhaven.com/a/rock_07) — 2024-02-06 | `38014ade…5e3952` (gltf `efcc2dca…36b6e6`, bin `e4a532a6…cd39369e7e`) |

## 2026-11-23 — Queen frontal-face fix (FISH-ART-07 route 2, promoted)

| Asset | Source | Tool / method | License | Notes |
|---|---|---|---|---|
| `queen_angelfish_v3_candidate.glb` (sha `7de4fdac…7357`) → production sheets `images/fish/queen_angelfish*` (film id `Q2queen`) | derivative of `Queen_Angelfish_Vibrant_Refined_v2.glb` (row above) | reproducible scripts `tools/fish-3d/queen_frontal_reanchor.py` (per-wall eye re-anchor, UV island fix, photo-true disc repaint) + `queen_frontal_strip.py` (flat-emission measurement rig; documents the glTF-importer UV V-flip law); baked via farm route, close law active; 32 negatives + bake provenance registered | all rights reserved, project use | fixes nose-on fused-eye (47-50 px fill → 3 px line-art); yaw cap (v0.25.31) stays shipped; ref photos consulted for this slice: none new (existing photo authority per stage 6) |


## 2026-11-27 — Option A Hawaiian reef backdrop master plate & layer promotion (PROMOTED)

Generated master backdrop plate sliced into the five production scenery layers
(`bg_reef.png`, `sand_floor.png`, `mid_reef.png`, `fg_left.png`, `fg_right.png`)
via reproducible pipeline `tools/fish-render/scenery/slice_option_a.py`. Evaluated and
passing all four scenery release gates (`floor_gate.py`, `reef_density_probe.py`,
`reef_anchors.py`, `creature_anchors.py`) and verified on real 1280x720 fish-composited
day/night previews.

| Asset | Source / Prompt | Model / Service | Date | License | Use / Status |
|---|---|---|---|---|---|
| `hawaiian_reef_backdrop_final_1795810260555.jpg` (sha256 `462a555f0378fb5d765b718e83b59eb68e5f528c2a72132699411cae8690d451`, 868,784 B) | Hawaiian coral reef scene in crystal clear tropical Pacific water with natural rippled white sand seabed, tall yellow Porites lobe coral bommie, rose plate corals, and foreground volcanic cauliflower coral flanks under dappled sunbeams | Antigravity image-generator | 2026-11-27 | all rights reserved, project use | Master plate input to `slice_option_a.py` |
| `images/scenery/bg_reef.png` (sha256 `f5d13009f95b2db80c93efcb20f5e66bc2ed3243ad6ad67cff902d0c61015e76`, 870,485 B) | Sliced from master plate via `slice_option_a.py`; bounds (0, 290, 1280, 330), top open-water horizon dissolved smoothly into alpha=0 (2026-12-02 lighting-seam fix; replaces `8ff7159e…`) | `slice_option_a.py` | 2026-12-02 | all rights reserved, project use | Production background reef layer |
| `images/scenery/sand_floor.png` (sha256 `72bccc4344c4c48a5d6f5a9fe2612bcf2613fb078c17f35d57a2aab1471f91c1`, 417,860 B) | Sliced from master plate via `slice_option_a.py`; bounds (0, 532, 1280, 188), natural rippled sand, smoothstep top feathering, G2 open-sand p50 = 113.12 luma | `slice_option_a.py` | 2026-11-27 | all rights reserved, project use | Production seabed sand floor |
| `images/scenery/mid_reef.png` (sha256 `3643b1ecc959605b246ca0ac50f9dc9de8e9ff374ca577416ebf34606126f302`, 656,328 B) | Sliced from master plate via `slice_option_a.py`; bounds (101, 424, 1176, 239), 24-px smoothstep bottom sand dissolve at r=111..135 (2026-12-02 live-Roku seam fix; replaces `1ff71e7e…`), passes C1/C2/C3 and 14/14 reef anchors | `slice_option_a.py` | 2026-12-02 | all rights reserved, project use | Production midground reef layer |
| `images/scenery/fg_left.png` (sha256 `94ff96acf71d50f2317beb4575025f3c534524020b8f63065477f56766fb1787`, 163,929 B) | Sliced from master plate via `slice_option_a.py`; bounds (0, 504, 306, 216), foreground cauliflower coral cutout, 0% overlap with eel corridor | `slice_option_a.py` | 2026-11-27 | all rights reserved, project use | Production foreground left coral frame |
| `images/scenery/fg_right.png` (sha256 `30e295959e27db05785c8c430f6cdea7ca2f720130db89bb5ff222f9a88e9fd8`, 204,717 B) | Sliced from master plate via `slice_option_a.py`; bounds (908, 496, 372, 222), foreground Porites coral cutout, 0% overlap with eel corridor | `slice_option_a.py` | 2026-11-27 | all rights reserved, project use | Production foreground right coral frame |

## 2026-12-10 — FM02 bank family: 2-cell climb/dive posture sheets (PROMOTED)

One family entry for all 12 promoted bank files (brief FM02-RT6). These are
2-cell posture stills, NOT swim or cruise sheets: `source/main.brs`
`bankArtFor` loads `images/fish/bank_<stem>_{r,l}.png` by NAME CONVENTION
with a /2 cell law (`fw = int(rawR.GetWidth() / 2)`), left slot = dive cell,
right slot = climb cell. The `_l` sheet is the per-cell exact mirror of the
`_r` sheet (bake law, `mirror_exact True` per species in `tmp/fm02/rt3_bake.log`).

Bake chain (all reproducible, all in-repo): `pitchbank_film.py --gpu`
(2026-12-09, RTX 4070 Ti) filmed 19/19 3D species from the PRODUCTION fleet
GLBs into `tmp/fm02_frames/` negatives; `tmp/fm02/fm02_bake.py` baked 11-cell
posture candidate sheets for the six promoted species (`tmp/fm02/rt3_bake.log`,
report `out/fm02_pilot/fm02_pilot_report.json`); `tmp/fm02/slice_bank.py` cut
cells 9/10 (hardbank_a +31° dive, hardbank_b −31° climb) at native cell size
into the shipped 2-cell pairs. Promoted 2026-12-10.

| Asset | Source | License | Date | Credit line if shipped |
|---|---|---|---|---|
| `images/fish/bank_yellow_tang_{r,l}.png`, `bank_parrotfish_{r,l}.png`, `bank_spotfin_{r,l}.png`, `bank_moorish_idol_{r,l}.png`, `bank_raccoon_butterfly_{r,l}.png`, `bank_hawaiian_sergeant_{r,l}.png` (12 files; 2-cell sheets, per-species cells measured from shipped bytes: e.g. hawaiian_sergeant 100x45, raccoon_butterfly 105x90) | Own art, no external license: GPU film of the production fleet GLBs (`pitchbank_film.py --gpu`, 2026-12-09) -> `fm02_bake.py` 11-cell candidates -> `slice_bank.py` 2-cell cut; species lineage per each species' row above | Project-AI (own art; no external license) | 2026-12-10 (baked + promoted) | "Melly's Aquarium — baked in-project from the production fleet GLBs" |

## 2026-12-22 — FM02 bank family v2 expansion + size-continuity fix (12 species, 24 files)

One family entry for all 24 bank files (brief W7-PROMOTE12, worker slice).
This wave replaces the six 2026-12-10 pairs (yellow_tang, parrotfish, spotfin,
moorish_idol, raccoon_butterfly, hawaiian_sergeant) with size-continuous v2
re-bakes — the 11-pose union `fit_cap` had shrunk sheet content to 0.50-0.80 of
swim size — and adds six new pairs: achilles_tang, convict_tang,
stripebelly_puffer, ornate_butterfly, cleaner_wrasse, saddle_wrasse. v2 bakes a
2-pose hardbank union with one shared scale per pair, a fixed pivot anchor,
premultiplied-Lanczos resampling, and an exact per-cell mirror `_l`
(`tmp/w5b_scale/bake_v2.py`; s/scale0 1.0 for 10 species, yellow_tang 0.9655,
stripebelly_puffer 0.9752; new/old size ratios: new_w 0.906-1.000, new_h
0.804-0.944). All 12 species credit under their existing FISH_PROVENANCE
entries (provenance_audit strips the `bank_` prefix by design).

| Asset | Source | License | Date | Credit line if shipped |
|---|---|---|---|---|
| `images/fish/bank_<stem>_{r,l}.png` for 12 stems — yellow_tang, parrotfish, spotfin, moorish_idol, raccoon_butterfly, hawaiian_sergeant (replaced v2) + achilles_tang, convict_tang, stripebelly_puffer, ornate_butterfly, cleaner_wrasse, saddle_wrasse (new) (24 files; 2-cell size-continuous sheets, 2-pose hardbank union, one shared scale per pair, fixed pivot anchor, premultiplied-Lanczos, exact per-cell mirror `_l`) | Own art, no external license: production fleet GLBs -> `pitchbank_film.py --gpu` negatives (2026-12-09, `tmp/fm02_frames/`) -> `tmp/w5b_scale/bake_v2.py` 2-pose union bake; species lineage per each species' FISH_PROVENANCE row above | Project-AI (own art; no external license) | 2026-12-22 (baked + promoted) | "Melly's Aquarium — baked in-project from the production fleet GLBs" |

## 2026-12-23 — FM02 bank family expansion #2 (7 new species, 14 files)

One family entry for all 14 bank files (brief S1P, promotion lane). Adds seven
new species pairs to the bank family: `images/fish/bank_anthias_r.png`,
`images/fish/bank_anthias_l.png`, `images/fish/bank_garibaldi_damselfish_r.png`,
`images/fish/bank_garibaldi_damselfish_l.png`, `images/fish/bank_green_chromis_r.png`,
`images/fish/bank_green_chromis_l.png`, `images/fish/bank_humuhumu_r.png`,
`images/fish/bank_humuhumu_l.png`, `images/fish/bank_mandarin_fish_r.png`,
`images/fish/bank_mandarin_fish_l.png`, `images/fish/bank_pacific_blue_tang_r.png`,
`images/fish/bank_pacific_blue_tang_l.png`, `images/fish/bank_queen_angelfish_r.png`
and `images/fish/bank_queen_angelfish_l.png`. Same 2-pose hardbank union recipe as
the v2 wave: cell 0 = `hardbank_a` +31 dive-sign, cell 1 = `hardbank_b` -31
climb-sign, one shared scale per pair, fixed pivot, exact `_l` mirror
(`tmp/overnight/s_a1/bake_more.py`, adapted from `tmp/w5b_scale/bake_v2.py`).
Measured alpha-bbox ratios vs swim cell 0 (w_ratio/h_ratio,
`tmp/overnight/s_a1/measure.json`): anthias 0.970/0.808, garibaldi_damselfish
0.950/0.863, green_chromis 0.958/0.851, humuhumu 0.964/0.823, mandarin_fish
0.932/0.895, pacific_blue_tang 0.940/0.871, queen_angelfish 0.972/0.959. All 7
species credit under their existing FISH_PROVENANCE entries (provenance_audit
strips the `bank_` prefix by design).

| Asset | Source | License | Date | Credit line if shipped |
|---|---|---|---|---|
| `images/fish/bank_<stem>_{r,l}.png` for 7 stems — anthias, garibaldi_damselfish, green_chromis, humuhumu, mandarin_fish, pacific_blue_tang, queen_angelfish (14 files; 2-cell sheets, 2-pose hardbank union, one shared scale per pair, fixed pivot anchor, exact `_l` mirror) | Own art, no external license: production fleet GLBs -> `pitchbank_film.py --gpu` negatives (2026-12-09, `tmp/fm02_frames/`) -> 2-pose hardbank union bake `tmp/overnight/s_a1/bake_more.py`; species lineage per each species' FISH_PROVENANCE row above | Project-AI (own art; no external license) | 2026-12-23 (baked + promoted) | "Melly's Aquarium — baked in-project from the production fleet GLBs" |

Files in this wave (one basename per line, for manifest grep):
- `bank_anthias_r.png`
- `bank_anthias_l.png`
- `bank_garibaldi_damselfish_r.png`
- `bank_garibaldi_damselfish_l.png`
- `bank_green_chromis_r.png`
- `bank_green_chromis_l.png`
- `bank_humuhumu_r.png`
- `bank_humuhumu_l.png`
- `bank_mandarin_fish_r.png`
- `bank_mandarin_fish_l.png`
- `bank_pacific_blue_tang_r.png`
- `bank_pacific_blue_tang_l.png`
- `bank_queen_angelfish_r.png`
- `bank_queen_angelfish_l.png`

## 2026-12-23 — FM02 bank family pivot-center alignment pass (19 pairs, 38 files — derived from promoted bank v2 + expansion #2)
Integer translation of already-credited bank sheets so each bank cell's alpha-bbox center matches its own swim cell 0 center offset (SetRegion draws at fixed sprite origin, so unaligned bank cells caused up to 10.5 px sideways slide on engage). Zero resampling, zero alpha pixels lost (asserted), exact per-cell mirror regenerated for every `_l` (max dx after = 2.0 px across all 19 species). Script: `tmp/overnight/align_bank_pivots.py` (report `out/bank_aligned/alignment_report.json`). Underlying sources, chain and licenses unchanged from the `2026-12-10`, `2026-12-22` and `2026-12-23` bank entries above (Project-AI, own art; no external license); files re-emitted 2026-12-23: all `images/fish/bank_*_{r,l}.png` for stems yellow_tang, parrotfish, spotfin, moorish_idol, raccoon_butterfly, hawaiian_sergeant, achilles_tang, convict_tang, stripebelly_puffer, ornate_butterfly, cleaner_wrasse, saddle_wrasse, anthias, garibaldi_damselfish, green_chromis, humuhumu, mandarin_fish, pacific_blue_tang, queen_angelfish.

## 2026-12-23 — Bank cleaner pair retired out of images/fish (not a fishCatalog species)
`bank_cleaner_wrasse_r.png` and `bank_cleaner_wrasse_l.png` (previously credited above) were moved out of `images/fish/` to `/tmp/retired_cleaner_bank/` on 2026-12-23. Cleaner wrasse is a dedicated cleaning-station resident (`ctx.cleaner` / `cleanerSkin`), not an entry in `fishCatalog()` (`23` file species), so `bankPose` never runs on it and `fishArtRow` has no row for it; those 2 bank sheets were unreachable dead sidecars. Live bank art now covers exactly 18 `fishCatalog()` species (`36` bank PNGs); 5 `fishCatalog()` species have no bank sheets and fall back cleanly. Remaining 18 bank pairs keep their provenance, chain and licenses from the bank entries above. `bank_art_check.py` now also fails any `bank_<stem>` pair whose `<stem>` is not in `fishCatalog()`.

## 2026-12-24 — V-80 bank swim-brightness matching pass (18 pairs, 36 files — derived from promoted aligned bank sheets)
Hue-preserving uniform scalar exposure matching per bank cell against each species' own swim cell 0 median body luma (alpha channel bit-identical, exact per-cell `_l` mirror regenerated; max swim luma mismatch `39.39 -> 0.48`, cell-to-cell `58.20 -> 0.62`, max p95 hue shift `4.286 deg <= 8.0 deg`, `bank_art_check` 0 fails, `art_gate` 0 fails). Script: `tmp/overnight/bank_tone_match.py`; evidence: `tools/webgl/pilot/fixtures/bank_tone_continuity_v1.txt`. Signed by human verdict **V-80 = B** (2026-12-24). Underlying sources, chain, and licenses unchanged from the `2026-12-10`, `2026-12-22`, and `2026-12-23` bank entries above (Project-AI, own art; no external license); re-emitted 2026-12-24 across all 18 `fishCatalog()` banked species (`36` `images/fish/bank_*_{r,l}.png`).

## 2026-12-24 — v0.25.50 art polish + 24/24 symmetric `turn2` pass (human TV check + animation audit)
- **`hawaiian_sergeant` direct-2D photo promotion:** cleanly re-cut from [Commons: "Abudefduf abdominalis 122817737.jpg"](https://commons.wikimedia.org/wiki/File:Abudefduf_abdominalis_122817737.jpg) by jeyre ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), white-balanced `tools/fish-photo/src/hawaiian_sergeant_photo_wb.png`, polygon mask `hawaiian_sergeant_photo.polys.json`), replacing the blurry eyeless 3D sculpt across all 6 sheets (`swim`, `turn`, `turn2`, `_r`/`_l`, `faceYawCapDeg` 45° cap) plus a clean 2D banked sheet (`bank_hawaiian_sergeant_{r,l}.png`).
- **`spotfin` 2D banked sheet:** replaced the tailless/forehead-chopped 3D loft `bank_spotfin_{r,l}.png` with a clean 2D banked sheet derived from the adopted Pauline Walsh Jacobson CC BY 4.0 photo (`spotfin_butterflyfish_jacobson.jpg`).
- **`flame_angel` clean smooth-fin re-cut:** refined `flame_angel_maerz.polys.json` on the adopted Andreas März CC BY 2.0 2010 photograph (`flame_angel_maerz.jpg`) to eliminate jagged comb-teeth spikes along the dorsal/anal fins; all 6 sheets (`swim`, `turn`, `turn2`, `_r`/`_l`) re-baked.
- **24/24 symmetric `turn2` re-film & re-bake (`images/fish/turn2_*_{r,l}.png`):** replaced the 90°-peaking linear C-bend in `tools/webgl/pilot/turn_film_driver.js` with a symmetric bell curve (`sin(2*th)`, exact 0 at 0° and 90°), tapered `uAmp` by `cos(th)`, and centered cell 4 on alpha-mass centroid in `turn2_bake.py` / `swim.py`; re-filmed all 17 3D species from existing tracked/credited GLBs and re-baked all 7 direct-2D species (no new external assets; permanent G9 midpoint symmetry gate added in `turn2_check.py`).

## 2026-12-25 — v0.25.51 realism polish RC (zero new external assets)
All visual and art updates in `v0.25.51` derive strictly from previously credited project assets, existing Wikimedia Commons CC BY photographs, the existing Smithsonian NMNH CC0 scan, or procedural project-authored generators — **zero new external assets introduced**:
- **Direct-2D halo elimination & 2.5D fluid swim wave (`images/fish/{pyramid_butterfly,spotfin,flame_angel,milletseed_butterfly,pink_maomao,clown_wrasse,hawaiian_sergeant}` + `turn_*` + `turn2_*`, `_r`/`_l`):** re-baked all 7 direct-2D photo species from their existing credited CC BY source photos and `.polys.json` masks via upgraded `tools/fish-photo/swim.py` (`bleed_edge_rgb()`, `resize_rgba_clean()`, adaptive matting defringe, lower spine wave exponent, `body_flex` foreshortening, and trunk-only 2.5D travelling flank shading `body_shade`).
- **5 refreshed legacy `turn_` sheets (`images/fish/turn_{green_chromis,mandarin_fish,garibaldi_damselfish,pacific_blue_tang,queen_angelfish}_{r,l}.png`):** derived directly from each species' existing credited `turn2_` cells 1..3 with `close_sheet_holes(thr=8)` cleanup and exact L/R mirrors to match swim exposure and cell dimensions.
- **`cleaner_wrasse` tone polish (`images/fish/{cleaner_wrasse,turn2_cleaner_wrasse}_{r,l}.png`):** sRGB-luma-preserving saturation trim (`mean_sat 0.705 -> 0.664`) on existing credited renders.
- **REEF-08 living plant grounding & anemone re-composition (`images/scenery/{seagrass,anemone,limu_b}_sheet.png`, `images/scenery/manifest.json`):** project-authored procedural re-bake via `tools/fish-render/scenery/rebake_plants_reef08.py` (separated seagrass tufts without dark oval drop shadows, coralline-amber anemone tucked into `fg_left` basalt crevice, grounded `limu_b[0]`).
- **Caustic alt-frames (`images/scenery/caustic_{a2,a3,b2,b3}.png`):** project-authored procedural generation via `tools/fish-render/scenery/caustics.py` (normalized non-collapsing pixel coverage across cycles + smoothstep `BANDS` + L5 parity lock in `caustics_gate.py`).
- **REEF-05 hero *Porites compressa* studio scan wiring (`tools/webgl/coral.js`, `tools/webgl/reef.js`):** replaces hero-distance procedural `coralFinger` slots in the WebGL studio with the already-adopted Smithsonian NMNH CC0 scan `Porites_compressa_divaricans_SI_CC0_150k.glb` (credited 2026-11-20 above).

## 2026-12-25 — v0.25.53 visual polish pass (zero new external assets)
All art and visual refinements in `v0.25.53` derive strictly from existing credited project renders, existing WebGL studio GLBs, and project-authored procedural Option-A scenery layers — **zero new external assets introduced**:
- **3D bank climb-cell contrast & saturation parity (`70343ef`, `images/fish/bank_*_{r,l}.png` across 11 species):** luminance/saturation parity restoration on existing credited 3D bank climb cells (`achilles_tang`, `anthias`, `garibaldi_damselfish`, `green_chromis`, `humuhumu`, `mandarin_fish`, `moorish_idol`, `ornate_butterfly`, `pacific_blue_tang`, `parrotfish`, `queen_angelfish`; locked by `bank_art_check.py` law #6).
- **Parrotfish `uBob` stabilization & 6 cruise sprite polishes (`d3b3d67`, `tools/webgl/fish.js`, `images/fish/{achilles_tang,cleaner_wrasse,garibaldi_damselfish,moorish_idol,ornate_butterfly,parrotfish,queen_angelfish}_{r,l}.png`, plus `turn2_moorish_idol_{r,l}.png` headroom height alignment):** stabilized parrotfish vertical cruise bob (`bob: 0.012`, y-centroid span `2.04 px <= 2.5 px`), polished 6 existing credited 3D cruise sheets (border/rim cleanup, tapered dorsal streamer + headroom, volumetric shading, translucent caudal fan, clean fin tips, smooth dorsal ridge; exact cell strides and L/R mirrors preserved), and uniformly scaled `turn2_moorish_idol_{r,l}.png` (`0.937x` premultiplied-alpha bicubic + `sheet_repair(thr=64)` + byte-exact `_l` mirror) to match `moorish_idol`'s new 103–104 px headroom height (`turn2_check.py` 24/24 PASS, `eye_readability_probe.py` `moorish_idol PASS`).
- **Option-A scenery slice polish (`d801ef1`, `images/scenery/{sand_floor,fg_left,fg_right,mid_reef}.png`, `images/scenery/manifest.json`):** smooth sunlit open-sand transition (`open_sand_p50 112.77 -> 189.75`, open-sand `<25` luma `0.13% -> 0.04%`), flush `fg_right` bottom edge (`0` sand sliver), lifted bottom-left crevice pocket (`0/1625` px `<12`), and organic un-cropped `mid_reef` coral crowns (`floor_gate.py` 10/10 PASS, `reefbase_void_flank_check.py` re-pinned).
