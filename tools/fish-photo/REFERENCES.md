# Reference photos (Wikimedia Commons)

Every photoreal sprite in this repo (fish, plants, octopus, cleaner wrasse,
visitors) was **generated** with an image model. The model was given real
reference photos from Wikimedia Commons, found by searching on the scientific
name. The reference photos themselves are **not** in the repo or the shipped zip.
The generated source images are in `src/` folders (`tools/fish-photo/src/`,
`plants/src/`, `octopus/src/`, `visitors/src/`). This file records which photos
were used, so the art can be regenerated and attributed.

How this list was made:
- The references were downloaded during the Nov 2, 2026 session, but their
  Commons titles were not recorded at the time, except for the visitors and
  the names in `README.md` "Sources".
- On the day, each local reference file (on the box under
  `/workspace/fish-photo/**/refs/`) was matched back to its Commons file. The
  match compared a 24×24 grayscale signature and the aspect ratio against
  Commons search results.
- The **match** column is that distance: below ~0.01 is a certain match, and
  ✱ marks a weak or failed match (title unverified).
- License and author come from the Commons `extmetadata` API, fetched the
  same day.

Licenses are as Commons reports them. If you ship generated art closely
derived from a single CC BY-SA photo, check the attribution and share-alike
terms first.


## Fish (v0.10.0, `tools/fish-photo/src/`)

| Local ref | Commons file | License | Author | Match |
|---|---|---|---|---|
| `achilles_tang_1.jpg` | [The-acanthurids-at-Johnston-Atoll-a-Acanthurus-achilles-b-A-nigricans-and-c-the (cropped).jpg](https://commons.wikimedia.org/wiki/File:The-acanthurids-at-Johnston-Atoll-a-Acanthurus-achilles-b-A-nigricans-and-c-the_%28cropped%29.jpg) | CC BY 4.0 | Phillip S. Lobel, Lisa Kerr Lobel, John E. Randall | 0.004 |
| `achilles_tang_2.jpg` | [Acanthurus achilles1.jpg](https://commons.wikimedia.org/wiki/File:Acanthurus_achilles1.jpg) | Public domain |  | 0.004 |
| `achilles_tang_3.jpg` | [Acanthuridae - Acanthurus achilles.JPG](https://commons.wikimedia.org/wiki/File:Acanthuridae_-_Acanthurus_achilles.JPG) | CC BY-SA 3.0 | Hectonichus | 0.005 |
| `anthias_1.jpg` | [HutairoHGmaido.jpg](https://commons.wikimedia.org/wiki/File:HutairoHGmaido.jpg) | CC BY-SA 3.0 | Izuzuki | 0.001 |
| `anthias_2.jpg` | [HutairoHG.jpg](https://commons.wikimedia.org/wiki/File:HutairoHG.jpg) | CC BY-SA 3.0 | Izuzuki | 0.001 |
| `convict_tang_1.jpg` | [Convict Surgeonfish, Acanthurus triostegus.jpg](https://commons.wikimedia.org/wiki/File:Convict_Surgeonfish%2C_Acanthurus_triostegus.jpg) | CC BY 2.0 | brian.gratwicke | 0.003 |
| `humuhumu_1.jpg` | [Reef Triggerfish 1.JPG](https://commons.wikimedia.org/wiki/File:Reef_Triggerfish_1.JPG) | CC BY 2.5 | Qyd (talk · contribs) | 0.001 |
| `moorish_idol_1.jpg` | [Ídolo moro (Zanclus cornutus), Anilao, Filipinas, 2023-08-25, DD 233.jpg](https://commons.wikimedia.org/wiki/File:%C3%8Ddolo_moro_%28Zanclus_cornutus%29%2C_Anilao%2C_Filipinas%2C_2023-08-25%2C_DD_233.jpg) | CC BY-SA 4.0 | Diego Delso | 0.004 |
| `ornate_butterfly_1.jpg` | [Bep chaetodon ornatissimus.jpg](https://commons.wikimedia.org/wiki/File:Bep_chaetodon_ornatissimus.jpg) | CC BY-SA 4.0 | Bernard E. Picton BernardP | 0.002 |
| `ornate_butterfly_2.jpg` | [Ornate Butterflyfish - Chaetodon ornatissimus.jpg](https://commons.wikimedia.org/wiki/File:Ornate_Butterflyfish_-_Chaetodon_ornatissimus.jpg) | CC BY-SA 2.0 | Francois Libert | 0.005 |
| `ornate_butterfly_3.jpg` | [Chaetodon ornatissimus by NPS.jpg](https://commons.wikimedia.org/wiki/File:Chaetodon_ornatissimus_by_NPS.jpg) | Public domain | NPS photo - Bryan Harry | 0.001 |
| `parrotfish_1.jpg` | [Pacific bullethead parrotfish (Chlorurus spilurus) (49252340073) 1.jpg](https://commons.wikimedia.org/wiki/File:Pacific_bullethead_parrotfish_%28Chlorurus_spilurus%29_%2849252340073%29_1.jpg) | CC BY 2.0 | Rickard Zerpe | 0.001 |
| `parrotfish_2.jpg` | [Chlorurus sordidus, mâle.JPG](https://commons.wikimedia.org/wiki/File:Chlorurus_sordidus%2C_m%C3%A2le.JPG) | CC BY-SA 4.0 | Elisabeth Morcel | 0.003 |
| `parrotfish_3.jpg` | [Bullethead parrotfish (Chlorurus spilurus) (37479197131).jpg](https://commons.wikimedia.org/wiki/File:Bullethead_parrotfish_%28Chlorurus_spilurus%29_%2837479197131%29.jpg) | CC BY 2.0 | Rickard Zerpe | 0.001 |
| `raccoon_butterfly_2.jpg` | [Raccoon butterflyfish, Chaetodon lunula.jpg](https://commons.wikimedia.org/wiki/File:Raccoon_butterflyfish%2C_Chaetodon_lunula.jpg) | CC BY 2.0 | Brian Gratwicke | 0.006 |
| `saddle_wrasse_1.jpg` | [Thalassoma duperrey (Lanai, Hawaii).jpg](https://commons.wikimedia.org/wiki/File:Thalassoma_duperrey_%28Lanai%2C_Hawaii%29.jpg) | CC BY-SA 3.0 | Florent Charpin | 0.004 |
| `stripebelly_puffer_1.jpg` | [Arothron hispidus.jpg](https://commons.wikimedia.org/wiki/File:Arothron_hispidus.jpg) | CC BY 2.0 | Marcela Suarez from Bellevue, WA, USA | 0.005 |
| `stripebelly_puffer_2.jpg` | [White-spotted Puffer (Arothron hispidus) (8510963788).jpg](https://commons.wikimedia.org/wiki/File:White-spotted_Puffer_%28Arothron_hispidus%29_%288510963788%29.jpg) | CC BY-SA 2.0 | Bernard DUPONT from FRANCE | 0.003 |
| `yellow_tang_1.jpg` | [Zebrasoma flavescens Luc Viatour.jpg](https://commons.wikimedia.org/wiki/File:Zebrasoma_flavescens_Luc_Viatour.jpg) | CC BY-SA 3.0 | Luc Viatour | 0.002 |
| `yellow_tang_2.jpg` | [Zebrasoma flavescens Luc Viatour.jpg](https://commons.wikimedia.org/wiki/File:Zebrasoma_flavescens_Luc_Viatour.jpg) | CC BY-SA 3.0 | Luc Viatour | 0.005 |

`moorish_idol_2/3` and `raccoon_butterfly_1` did not match in the first search, so they were re-searched (next table). `yellow_tang_2` is the same Luc Viatour photo as `_1`, probably a different crop or size (match 0.005).

## Fish, second search

| Local ref | Commons file | License | Author | Match |
|---|---|---|---|---|
| `moorish_idol_2.jpg` | [Moorish-pennant-bannerfish.jpg](https://commons.wikimedia.org/wiki/File:Moorish-pennant-bannerfish.jpg) | GFDL 1.2 | Heniochus_diphreutes_by_NPS.jpg: NPS photo - Bryan Harry Pennant_coral | 0.005 |
| `moorish_idol_3.jpg` | [MoorishIdol.JPG](https://commons.wikimedia.org/wiki/File:MoorishIdol.JPG) | Public domain | Dominik Keller | 0.004 |
| `raccoon_butterfly_1.jpg` | unidentified (closest search hit, probably wrong: [Chaetodon lunula 353921574.jpg](https://commons.wikimedia.org/wiki/File:Chaetodon_lunula_353921574.jpg)) | CC BY 4.0 | Susan Prior | 1.48 ✱ |

`raccoon_butterfly_1` (✱) is still unidentified. The other raccoon butterflyfish reference, *Raccoon butterflyfish, Chaetodon lunula.jpg* (Brian Gratwicke), is certain.

## Plants (v0.11.0, `tools/fish-photo/plants/src/`)

| Local ref | Commons file | License | Author | Match |
|---|---|---|---|---|
| `aiptasia_1.jpg` | [Exaiptasia pallida (26696025679).jpg](https://commons.wikimedia.org/wiki/File:Exaiptasia_pallida_%2826696025679%29.jpg) | CC BY-SA 2.0 | Oregon State University | 0.0 |
| `aiptasia_2.jpg` | [Aiptasia pallida.jpg](https://commons.wikimedia.org/wiki/File:Aiptasia_pallida.jpg) | CC BY 3.0 | Ricardo González-Muñoz, Nuno Simões, José Luis Tello-Musi, Estefanía R | 0.008 |
| `codium_1.jpg` | [Codium edule 448245056.jpg](https://commons.wikimedia.org/wiki/File:Codium_edule_448245056.jpg) | CC BY 4.0 | Thomas Irvine | 0.002 |
| `codium_2.jpg` | [Naturalis Biodiversity Center - L.4102951 - Codium edule P.C.Silva - Chlorophyceae - Plant type specimen.jpeg](https://commons.wikimedia.org/wiki/File:Naturalis_Biodiversity_Center_-_L.4102951_-_Codium_edule_P.C.Silva_-_Chlorophyceae_-_Plant_type_specimen.jpeg) | CC0 | P.C.Silva | 0.001 |
| `halimeda_1.jpg` | [Alga (Halimeda tuna), Zanzíbar, Tanzania, 2024-05-29, DD 43.jpg](https://commons.wikimedia.org/wiki/File:Alga_%28Halimeda_tuna%29%2C_Zanz%C3%ADbar%2C_Tanzania%2C_2024-05-29%2C_DD_43.jpg) | CC BY-SA 4.0 | Diego Delso | 0.003 |
| `halimeda_2.jpg` | unidentified (closest search hit, probably wrong: [Alga (Halimeda tuna), Zanzíbar, Tanzania, 2024-05-29, DD 43.jpg](https://commons.wikimedia.org/wiki/File:Alga_%28Halimeda_tuna%29%2C_Zanz%C3%ADbar%2C_Tanzania%2C_2024-05-29%2C_DD_43.jpg)) | CC BY-SA 4.0 | Diego Delso | 1.607 ✱ |
| `halophila_1.jpg` | [Johnsons seagrass.jpg](https://commons.wikimedia.org/wiki/File:Johnsons_seagrass.jpg) | Public domain | Lori Morris | 0.005 |
| `padina_1.jpg` | [Padina Pavonica.JPG](https://commons.wikimedia.org/wiki/File:Padina_Pavonica.JPG) | CC BY-SA 3.0 | This photo has been taken by Matthieu Sontag (User:Mirgolth) and relea | 0.004 |
| `sargassum2_1.jpg` | unidentified (closest search hit, probably wrong: [Sargassum muticum 108745235.jpg](https://commons.wikimedia.org/wiki/File:Sargassum_muticum_108745235.jpg)) | CC0 | Gabe Schp | 1.031 ✱ |
| `sargassum_1.jpg` | [Sargassum Davy Crocker Reef 20230715.jpg](https://commons.wikimedia.org/wiki/File:Sargassum_Davy_Crocker_Reef_20230715.jpg) | CC0 | Jstuby | 0.0 |
| `seagrass_1.jpg` | [Posidonia oceanica meadow and school of Salema porgy - Exploration and observation - Calanque de Sormiou - June 2022.jpg](https://commons.wikimedia.org/wiki/File:Posidonia_oceanica_meadow_and_school_of_Salema_porgy_-_Exploration_and_observation_-_Calanque_de_Sormiou_-_June_2022.jpg) | CC BY 4.0 | Karim saari | 0.004 |

✱ `halimeda_2` and `sargassum2_1` are unidentified (any Commons *Halimeda* / *Sargassum* photo will do as a reference). `seagrass_1` matched a Mediterranean *Posidonia* meadow photo, so it was only a texture reference.

## Hawaiian cleaner wrasse (v0.15.0, `tools/fish-photo/src/cleaner_wrasse.jpg`)

| Local ref | Commons file | License | Author | Match |
|---|---|---|---|---|

## Day octopus / he'e (v0.14.0, `tools/fish-photo/octopus/src/`)

| Local ref | Commons file | License | Author | Match |
|---|---|---|---|---|
| `ref_1.jpg` | [Day octopus (Octopus cyanea) (35595531524).jpg](https://commons.wikimedia.org/wiki/File:Day_octopus_%28Octopus_cyanea%29_%2835595531524%29.jpg) | CC BY 2.0 | Rickard Zerpe | 0.002 |
| `ref_2.jpg` | [Octopus cyanea 138900133.jpg](https://commons.wikimedia.org/wiki/File:Octopus_cyanea_138900133.jpg) | CC BY 4.0 | klukoff | 0.004 |
| `ref_3.jpg` | [Octopus cyanea 251606691.jpg](https://commons.wikimedia.org/wiki/File:Octopus_cyanea_251606691.jpg) | CC BY 4.0 | Pauline Walsh Jacobson | 0.001 |
| `ref_4.jpg` | [Octopus cyanea 26395036.jpg](https://commons.wikimedia.org/wiki/File:Octopus_cyanea_26395036.jpg) | CC BY-SA 4.0 | Georgina Jones | 0.002 |
| `ref_5.jpg` | [Octopus cyanea 409799155.jpg](https://commons.wikimedia.org/wiki/File:Octopus_cyanea_409799155.jpg) | CC BY 4.0 | 呂一起(Lu i-chi) | 0.003 |
| `ref_6.jpg` | [Octopus cyanea Maldives.JPG](https://commons.wikimedia.org/wiki/File:Octopus_cyanea_Maldives.JPG) | CC BY-SA 4.0 | Ahmed Abdul Rahman | 0.004 |
| `ref_7.jpg` | [Octopus cyanea Satoumi.jpg](https://commons.wikimedia.org/wiki/File:Octopus_cyanea_Satoumi.jpg) | CC BY-SA 4.0 | Totti | 0.002 |
| `ref_8.jpg` | [Pulpo azul (Octopus cyanea), Nosy Tanikely, Madagascar, 2025-09-19, DD 141.jpg](https://commons.wikimedia.org/wiki/File:Pulpo_azul_%28Octopus_cyanea%29%2C_Nosy_Tanikely%2C_Madagascar%2C_2025-09-19%2C_DD_141.jpg) | CC BY-SA 4.0 | Diego Delso | 0.0 |

## Spotfin butterflyfish (v0.25.24 re-cut, `tools/fish-photo/src/spotfin_butterflyfish_jacobson.jpg`)

| Local ref | Commons file | License | Author | Match |
|---|---|---|---|---|
| `spotfin_butterflyfish_jacobson.jpg` | [Chaetodon ocellatus 325258505.jpg](https://commons.wikimedia.org/wiki/File:Chaetodon_ocellatus_325258505.jpg) | CC BY 4.0 | Pauline Walsh Jacobson | adopted 2026-11-14: normally-pigmented reference; the previous gate photo (Cuba, GPL) measured as a washed-out individual (see `tools/fish-3d/CREDITS.md` lineage) |

## Pyramid butterflyfish (2026-11-16, `tools/fish-photo/src/pyramid_butterflyfish_zerpe.jpg`)

Taxon corrected first: the palette story listed "pyramid butterflyfish *Chaetodon
auriga*", which is the threadfin butterflyfish. The pyramid is
***Hemitaurichthys polylepis*** (Hawaiian and Indo-Pacific).

Commons survey (25 files): the Hawaiian PMNM frames (Public domain, French
Frigate Shoals) are schools where every individual overlaps another or runs off
the frame — two crops were tried and both failed the isolation check; the Huang
close-up is cropped mid-body; the Bunaken/600 px frames are too small or
reef-backed. Adopted the Zerpe frame: a single complete specimen on near-black
water, which keys cleanly. Provenance: Raja Ampat (same species; the Hawaiian
frames are the documented fallback if a Hawaiian-locality cut is ever required).

| Local ref | Commons file | License | Author | Match |
|---|---|---|---|---|
| `pyramid_butterflyfish_zerpe.jpg` | [Pyramid butterflyfish (Hemitaurichthys polylepis) (49605552652).jpg](https://commons.wikimedia.org/wiki/File:Pyramid_butterflyfish_(Hemitaurichthys_polylepis)_(49605552652).jpg) | CC BY 2.0 | Rickard Zerpe | adopted 2026-11-16: 2398×1799, stored 1600×1200; cutout 1158×775 fill 0.724, 0.18% holes, no edge contact |

## Milletseed butterflyfish (2026-11-15, `tools/fish-photo/src/milletseed_butterflyfish_irvine.jpg`)

First **Hawaiian-endemic** direct-2D candidate (*Chaetodon miliaris*; the audit in
`docs/stories/direct-2d-audit.md` rejected the palette table's non-Hawaiian
lookalikes before sourcing). Side-on, nose right, level, fins intact; keyed to
cutout 1459×887, fill 0.693, 0 holes, no edge contact; core saturation 0.693 and
73% yellow-share (a vivid individual, the opposite of the washed-out spotfin
case).

| Local ref | Commons file | License | Author | Match |
|---|---|---|---|---|
| `milletseed_butterflyfish_irvine.jpg` | [Chaetodon miliaris 502143413.jpg](https://commons.wikimedia.org/wiki/File:Chaetodon_miliaris_502143413.jpg) | CC BY 4.0 | Thomas Irvine | adopted 2026-11-15: flat blue background, complete silhouette, 1500×976 crop (from 2048×1463) |

## Flame angelfish (2026-11-19, `tools/fish-photo/src/flame_angel_maerz.jpg`)

FLEET-01 red-census gap closer (*Centropyge loricula* — Hawaii-plausible, the
palette story's named first target). Commons category survey (14 files): every
frame is in-situ rubble — Gratwicke (fish in gorgonian, contact), März 3699×2466
(3/4 view), Karner (tilted, second fish in frame), Hal ×2 (contact/left-facing),
Toronto zoo (cluttered tank). Adopted the März 2010 side profile anyway — the
cleanest full-profile frame found — and cut it with the new **anatomical-mask**
matte (`cutout_subject.py --poly`; polygons in `flame_angel_maerz.polys.json`,
traced on a 100 px overlay grid). Cut 2588×1337, single component, 60% opaque;
turn2 gate tone 0.969, widths [101,88,68,37,22].

| Local ref | Commons file | License | Author | Match |
|---|---|---|---|---|
| `flame_angel_maerz.jpg` | [Centropyge loricula, 2010.jpg](https://commons.wikimedia.org/wiki/File:Centropyge_loricula,_2010.jpg) | CC BY 2.0 | Andreas März | adopted 2026-11-19: 3071×1728 in-situ side profile on red rubble; chroma-continuous subject, hence the `--poly` mask route (see `tools/fish-3d/CREDITS.md` flame section) |
| `flame_angel_maerz2012.jpg` | [Flame angelfish (Centropyge loricula).jpg](https://commons.wikimedia.org/wiki/File:Flame_angelfish_(Centropyge_loricula).jpg) | CC BY 2.0 | Andreas März | re-adopted as SOURCE 2026-12-01 (V-42 word): 3699×2466, same photographer and licence as the 2010 frame; chosen for the caudal fan (hue 9°→20.5°, sat 55→61% at sheet scale). Rejected 2026-11-19 as a 3/4 view, and that cost is now measured (+21.2% body height, softer bars). Candidate only — no shipped byte derives from it; see `tools/fish-3d/CREDITS.md` re-adoption section. NOT PROMOTED: V-43 word 2026-12-01 was 'keep shipped, close FA-V32', decided on the in-tank A/B. |

## Hawaiian sergeant (2026-12-09, `tools/fish-photo/src/hawaiian_sergeant_photo.jpg`)

| Local ref | Commons file | License | Author | Match |
|---|---|---|---|---|
| `hawaiian_sergeant_photo.jpg` | [Abudefduf abdominalis 122817737.jpg](https://commons.wikimedia.org/wiki/File:Abudefduf_abdominalis_122817737.jpg) | CC BY 4.0 | jeyre | accessed 2026-12-09, slice 1 candidate — NOT PROMOTED: 2048×1535 in-situ reef side profile (the plan's plain-background claim is FALSE); desaturated WB body (sat~0.07) kills the chroma route, `--poly` mask route used (see `tools/fish-3d/CREDITS.md` hawaiian sergeant row) |

## Humuhumu / reef triggerfish (2026-12-10, `tools/fish-photo/src/humuhumu_photo.jpg`)

| Local ref | Commons file | License | Author | Match |
|---|---|---|---|---|
| `humuhumu_photo.jpg` | [Rhinecanthus rectangulus Gratwicke.jpg](https://commons.wikimedia.org/wiki/File:Rhinecanthus_rectangulus_Gratwicke.jpg) | CC BY 2.0 | Brian Gratwicke | human pick #2 from the served shortlist 2026-12-10 (http://192.168.1.49:8094/shots/V77/humuhumu_shortlist.html) — living adult lateral, right-facing, sharp eye, soft even light; 3228×2198 (sha256 7d494690…); candidate for a future re-cut, NOT PROMOTED; existing `humuhumu` render untouched |

## Clown wrasse (2026-11-19, `tools/fish-photo/src/clown_wrasse_zerpe.jpg`)

FLEET-01 magenta/pink-census gap closer (*Coris gaimard* terminal phase — the
palette story's named second target, Hawaii-plausible; Poipu/Kauai frames exist
on Commons). Category survey (44 files): Low 2005 (dark initial phase — no pink
in the census bucket), Delso DD 67 (terminal, gorgeous, but mouth contacts
hydroids + second fish in frame), Loarie Poipu (rejected in review). Adopted
the Zerpe 2018 Lembeh terminal-phase profile: complete, level, open sand, no
contact. Cut with the anatomical-mask matte (`cutout_subject.py --poly`;
polygons in `clown_wrasse_zerpe.polys.json`, traced on a 100 px overlay grid,
two iterations). Cut 2248×703, single component, 58% opaque; pigment keep 78%,
turn2 tone 0.973, widths [131,114,88,48,28].

| Local ref | Commons file | License | Author | Match |
|---|---|---|---|---|
| `clown_wrasse_zerpe.jpg` | [Yellowtail coris (Coris gaimard) (25632690057).jpg](https://commons.wikimedia.org/wiki/File:Yellowtail_coris_(Coris_gaimard)_(25632690057).jpg) | CC BY 2.0 | Rickard Zerpe | adopted 2026-11-19: 2573×1930 in-situ side profile, terminal phase, open sand; same `--poly` mask route as the flame (see `tools/fish-3d/CREDITS.md` clown wrasse section) |

## Rare visitors (v0.17.0, `tools/fish-photo/visitors/src/`)

These titles were recorded when the visitors were made (`visitors/README.md`), so they are certain.

| Visitor | Commons file | License | Author |
|---|---|---|---|
| honu (turtle) | [Chelonia mydas swimming, Hawaii.jpg](https://commons.wikimedia.org/wiki/File:Chelonia_mydas_swimming%2C_Hawaii.jpg) | CC BY-SA 3.0 | Dominik Keller |
| honu (turtle) | [Green turtle swimming over coral reefs in Kona.jpg](https://commons.wikimedia.org/wiki/File:Green_turtle_swimming_over_coral_reefs_in_Kona.jpg) | CC BY-SA 3.0 | Brocken Inaglory |
| hihimanu (eagle ray) | [Spotted eagle ray Aetobatis ocellatus (7632595866).jpg](https://commons.wikimedia.org/wiki/File:Spotted_eagle_ray_Aetobatis_ocellatus_%287632595866%29.jpg) | CC BY 2.0 | Paul Asman and Jill Lenoble |
| mano (whitetip) | [Triaenodon obesus moc.jpg](https://commons.wikimedia.org/wiki/File:Triaenodon_obesus_moc.jpg) | Public domain | NOAA |
| mano (whitetip) | [Triaenodon obesus 459433790.jpg](https://commons.wikimedia.org/wiki/File:Triaenodon_obesus_459433790.jpg) | CC BY 4.0 | Alicia Christman |

Also downloaded as an eagle ray reference: [Aetobatus ocellatus.jpg](https://commons.wikimedia.org/wiki/File:Aetobatus_ocellatus.jpg) (CC BY-SA 4.0, BEDO (Thailand)).

## Not from photos

- The reef rock, corals, sand, caustics and background are procedural (`tools/fish-render/scenery/`).
- The camo images for the octopus are baked from the repo's own rock layer.
