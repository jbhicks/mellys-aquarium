> Ingested 2026-11-20 from the open-license asset research (no AI generation; sub-agent web sweep with license lines read from source pages). Adoption rule: nothing enters production without a provenance line in `tools/fish-3d/CREDITS.md` (source, author, exact license, license URL, date adopted). BY-SA assets: reference/legend material only, never baked into sprite sheets (derivative-share risk); PD/CC0/CC-BY are bake-safe.

# Open-license image assets — research report (2026-11-20)

Noncommercial aquarium art pipeline (roku-aquarium). Photos/scans only, no AI.
All license lines below were read from the source page itself (Wikimedia
Commons page metadata via the Commons API `extmetadata`, or the publisher's
own page text) — not from search snippets. Download policy: Commons
"Download link" = `Special:FilePath` URL → redirects to the original-resolution
file on upload.wikimedia.org. **No files were downloaded; this is research only.**

## Recommended picks

1. **Seabed/sand** — *Aragonite sand ripples, San Salvador (James St. John, CC BY 2.0)*
   and *Pt18-330 ripple-marked seabed (CC BY-SA 4.0)*. Clean, object-free sand
   textures ≥ 2000 px. Best PD-only option is the NOAA cold-seep sediment shot
   (1920 px, right at the resolution floor).
2. **Fish** — Smithsonian/NMNH staff photographer **Sandra Raredon's
   *Rhinecanthus rectangulus* specimen photo (Public domain, 2660×1476)** — a
   de-lit lateral museum photo of the Hawaii state fish with zero attribution
   burden; complement with CC BY (not BY-SA) picks (Gratwicke humuhumu,
   Kirchner queen angelfish, Zerpe map puffer) to avoid share-alike on baked
   sprite sheets.
3. **Coral** — **NOAA Ocean Exploration *Coral Fan and Brittle Star* (Nicella sp.,
   4.3 MB direct JPG, public domain)** — a true "hero fan" with a verified
   download link; plus Diego Delso's *Gorgonia ventalina* (4579², CC BY-SA 4.0)
   for the shallow-water purple-fan look.

### License traps found (read before promoting anything)

- **FishBase is NOT usable.** Verified on the live photo page for
  *Coris aygula* (fishbase.se/photos/ThumbnailsSummary.php?ID=5624): *"The
  copyright remains with the photographers/institutes. If you want to use any
  of the photos/drawings, please contact the contributor for permission."*
  Worse, user uploads carry mixed labels including **CC BY-NC 4.0** — and the
  page's "CC-BY" label actually hyperlinks to the **by-nc** deed. Exclude
  FishBase images entirely (they are also watermarked/low-res).
- **CC BY-SA is the dominant Commons license.** For an app that *bakes* sprites
  (derivatives), ShareAlike arguably requires the derived sheets to carry
  CC BY-SA too. The project is open-source/noncommercial, so this is tolerable,
  but **prefer PD/CC0/CC-BY for anything baked**; keep BY-SA photos as
  reference/legend material.
- **NOAA:** photos are PD, but the Digital Collections terms say use is allowed
  *"but not [to imply endorsement]"* and request credit: cite "NOAA + photographer
  + expedition". NOAA **videos** are the noted exception (third-party footage).
- **Poly Haven** assets are CC0 site-wide, but their sand "textures" are PBR
  scans shot obliquely at ground with lighting variation; usable as diffuse
  source only after grading — and I could **not** machine-verify which specific
  sand assets exist (their API blocked script listing). Manual check needed.
- **Smithsonian**: the Open Access API answers `403 API_KEY_MISSING` ("No
  api_key was supplied") and collections.si.edu blocks bot fetches — human
  browse required for new finds. However, NMNH staff photos already on Commons
  are tagged **Public domain** (verified) — use those.
- **AMNH digitized specimen photos**: rights page says only "Information on
  rights available at the repository" → assume all-rights-reserved. Avoid.
- **rawpixel/memozee-type aggregators**: claim "public domain from Flickr" but
  disclaim copyright themselves — always go to the Commons file page, not the
  aggregator.

---

## 1) Seabed / sand

| Candidate | Source page | Download | Res | Exact license (page) | Attribution string | Suitability |
|---|---|---|---|---|---|---|
| Scratch circle on aragonite sand, San Salvador — James St. John | https://commons.wikimedia.org/wiki/File:Scratch_circle_(pseudotrace)_on_aragonite_sand_beach_(San_Salvador_Island,_Bahamas)_1_(15801643058).jpg | https://commons.wikimedia.org/wiki/Special:FilePath/Scratch_circle%20(pseudotrace)%20on%20aragonite%20sand%20beach%20(San%20Salvador%20Island,%20Bahamas)%201%20(15801643058).jpg | 3008×2000 | "CC BY 2.0" — https://creativecommons.org/licenses/by/2.0 | "Scratch circle on aragonite sand" — James St. John, CC BY 2.0, via Wikimedia Commons | Top-down white aragonite sand, even light; faint pseudotrace marks (crop-able) |
| Backbeach wind ripples on aragonite sand (same series, #2) — James St. John | https://commons.wikimedia.org/wiki/File:Backbeach_asymmetrical_wind_ripples_on_aragonite_sand_(San_Salvador_Island,_Bahamas)_2_(15806958280).jpg | https://commons.wikimedia.org/wiki/Special:FilePath/Backbeach%20asymmetrical%20wind%20ripples%20on%20aragonite%20sand%20(San%20Salvador%20Island,%20Bahamas)%202%20(15806958280).jpg | 3008×2000 | "CC BY 2.0" | same author/license string | Fine-grained biogenic sand + ripple texture |
| Pt18-330 — wave ripple pattern on seabed at low tide — Lusi Lindwurm | https://commons.wikimedia.org/wiki/File:Pt18-330.jpg | https://commons.wikimedia.org/wiki/Special:FilePath/Pt18-330.jpg | 4608×3456 | "CC BY-SA 4.0" — https://creativecommons.org/licenses/by-sa/4.0 | "Pt18-330" — Lusi Lindwurm, CC BY-SA 4.0, via Wikimedia Commons | Clean oblique rippled sand bed, no objects; SA — reference use |
| Golden Sand (underwater snorkel, Għajn Tuffieħa) — SnorkellingMalta | https://commons.wikimedia.org/wiki/File:Golden_Sand.jpg | https://commons.wikimedia.org/wiki/Special:FilePath/Golden_Sand.jpg | 4032×3024 | "CC BY-SA 4.0" | "Golden Sand" — SnorkellingMalta, CC BY-SA 4.0, via Wikimedia Commons | Warm sand under clear shallow water; some sun-glitter |
| Cold seep, methane bubbles over sediment — NOAA Photo Library | https://commons.wikimedia.org/wiki/File:Expn0686_(14526221693).jpg | https://commons.wikimedia.org/wiki/Special:FilePath/Expn0686%20(14526221693).jpg | 1920×1080 | "Public domain" (PD US Government, page categories: PD-US-Gov) | "Expn0686" — NOAA Photo Library, public domain, via Wikimedia Commons | Oblique dark abyssal sediment; right at 1080p, low-key not bright |
| Sand dollars on seabed (USGS Station 3868) — USGS | https://commons.wikimedia.org/wiki/File:SandDollarsOnSeabed.JPG | https://commons.wikimedia.org/wiki/Special:FilePath/SandDollarsOnSeabed.JPG | 621×414 | "Public domain" (USGS: "Information presented on this website is considered public information… and may be distributed or copied. Use of appropriate byline/photo/image credit is requested.") | "SandDollarsOnSeabed" — Page Valentine & Dann Blackwood / USGS, public domain | Too small + has objects; USGS citation template only |
| Poly Haven sand PBR scans | https://polyhaven.com/textures | per-asset "Download" | diffuse maps typically 4K–8K | Site-wide "CC0" per Poly Haven's stated license policy (NOT re-verified this session — assets API refused scripted listing) | "«asset name» — Poly Haven, CC0, https://polyhaven.com" | ⚠ Obliquely-sampled ground scans with baked lighting/shadow — usable as diffuse base only after re-grading; no flat top-down. Verify concrete asset names manually. |

## 2) Fish (de-lit / lateral / pigment-reference grade)

All via Wikimedia Commons; "page" metadata read through the Commons API.
Original file = `Special:FilePath/<exact file name>`.

| Species | File page (source of truth) | Res | Exact license | Attribution string | Suitability |
|---|---|---|---|---|---|
| **Humuhumunukunukuāpuaʻa** *Rhinecanthus rectangulus* ⭐ | [File:Rhinecanthus rectangulus SI.jpg](https://commons.wikimedia.org/wiki/File:Rhinecanthus_rectangulus_SI.jpg) | 2660×1476 | "Public domain" | "Rhinecanthus rectangulus SI" — Sandra Raredon/Smithsonian Institution, public domain | Museum lateral specimen photo, neutral background — ideal silhouette/pigment ref |
| Humuhumu (lateral, in situ) | [File:Rhinecanthus rectangulus Gratwicke.jpg](https://commons.wikimedia.org/wiki/File:Rhinecanthus_rectangulus_Gratwicke.jpg) | 3228×2198 | "CC BY 2.0" | "Rhinecanthus rectangulus" — Brian Gratwicke, CC BY 2.0, via Wikimedia Commons | Clean lateral color ref, Hawaii |
| Humuhumu *Rhinecanthus aculeatus* (lagoon sp., Maui) | [File:Reef trigger fish. (11111536093).jpg](https://commons.wikimedia.org/wiki/File:Reef_trigger_fish._(11111536093).jpg) | 2400×1574 | "CC0" (page: "licensed under the terms of the cc-zero") | "Reef trigger fish" — Bernard Spragg, CC0, via Wikimedia Commons | CC0, photographed in Hawaii waters |
| **Queen angelfish** *Holacanthus ciliaris* ⭐ | [File:Holacanthus ciliaris 438105892.jpg](https://commons.wikimedia.org/wiki/File:Holacanthus_ciliaris_438105892.jpg) | 2048×1538 | "CC BY 4.0" | "Queen Angelfish (Holacanthus ciliaris)" — Charlotte Kirchner, CC BY 4.0, via Wikimedia Commons | Lateral reef shot, pigment reads well; iNaturalist-sourced |
| Queen angelfish (aquarium, de-lit) | [File:Holacanthus ciliaris 2.jpg](https://commons.wikimedia.org/wiki/File:Holacanthus_ciliaris_2.jpg) | 1800×1839 | "CC BY-SA 3.0" | "Holacanthus ciliaris 2" — Stan Shebs, CC BY-SA 3.0, via Wikimedia Commons | Birch Aquarium side view, near-neutral bg; below 2K |
| **Clown wrasse** *Coris aygula* | [File:Coris_Napoléon_de_manchas_rojas_(Coris_aygula),_mar_Rojo,_Egipto,_2023-04-17,_DD_101.jpg](https://commons.wikimedia.org/wiki/File:Coris_Napol%C3%A9on_de_manchas_rojas_(Coris_aygula),_mar_Rojo,_Egipto,_2023-04-17,_DD_101.jpg) | 6348×4232 | "CC BY-SA 4.0" | "Coris aygula" — Diego Delso, CC BY-SA 4.0, via Wikimedia Commons | Large lateral terminal-phase; SA-licensed → reference only. ⚠ FishBase's own aygula photos are rights-reserved |
| Clown wrasse (aquarium) | [File:Monaco.Musée océanographique009.jpg](https://commons.wikimedia.org/wiki/File:Monaco.Mus%C3%A9e_oc%C3%A9anographique009.jpg) | 2592×1952 | "CC BY 3.0" | "Monaco.Musée océanographique009" — Georges Jansoone (JoJan), CC BY 3.0, via Wikimedia Commons | Museum-aquarium lateral, flat light |
| Saddle wrasse *Thalassoma duperrey* (Hawaii endemic) | [File:Saddle Wrasse - Thalassoma duperrey feeding on sea urchin.jpg](https://commons.wikimedia.org/wiki/File:Saddle_Wrasse_-_Thalassoma_duperrey_feeding_on_sea_urchin.jpg) | 2100×1575 | "CC BY-SA 3.0" | "Saddle Wrasse" — Brocken Inaglory, CC BY-SA 3.0, via Wikimedia Commons | Only good free photos are ~2K and in-situ; also CC BY-SA 4.0 Seattle-Aquarium iNat import (2048×1536). Flag: no PD lateral |
| "Flame wrasse" — ⚠ ambiguous name | see note | — | — | — | No species is formally "flame wrasse". Closest: flame fairy wrasses *Cirrhilabrus* — [File:Cirrhilabrus naokoae.jpg](https://commons.wikimedia.org/wiki/File:Cirrhilabrus_naokoae.jpg) 4658×3105 CC BY-SA 4.0 (Jokuyken15, aquarium) — or flame **angelfish** *Centropyge loricula*: [File:Flame angelfish (Centropyge loricula).jpg](https://commons.wikimedia.org/wiki/File:Flame_angelfish_(Centropyge_loricula).jpg) 3699×2466 CC BY 2.0 (Andreas März). Orchestrator to confirm intended species |
| **Moorish idol** *Zanclus cornutus* ⭐ | [File:Ídolo moro (Zanclus cornutus), Anilao, Filipinas, 2023-08-25, DD 233.jpg](https://commons.wikimedia.org/wiki/File:%C3%8Ddolo_moro_(Zanclus_cornutus),_Anilao,_Filipinas,_2023-08-25,_DD_233.jpg) | 5962×3975 | "CC BY-SA 4.0" | "Ídolo moro (Zanclus cornutus)" — Diego Delso, CC BY-SA 4.0, via Wikimedia Commons | Crisp full-body lateral, open water |
| Raccoon butterflyfish *Chaetodon lunula* | [File:Raccoon butterflyfish, Chaetodon lunula.jpg](https://commons.wikimedia.org/wiki/File:Raccoon_butterflyfish,_Chaetodon_lunula.jpg) | 2259×1602 | "CC BY 2.0" | "Raccoon butterflyfish, Chaetodon lunula" — Brian Gratwicke, CC BY 2.0, via Wikimedia Commons | Lateral, clean; also 4416×2649 CC BY-SA 2.0 (Bernard Dupont) |
| Copperband butterflyfish *Chelmon rostratus* | [File:Chelmon rostratus Luc Viatour.jpg](https://commons.wikimedia.org/wiki/File:Chelmon_rostratus_Luc_Viatour.jpg) | 4304×2860 | "CC BY-SA 3.0" | "Chelmon rostratus" — Luc Viatour, CC BY-SA 3.0, via Wikimedia Commons | Muséum Liège aquarium: near-de-lit lateral |
| Ornate butterflyfish *Chaetodon ornatissimus* | [File:Ornate butterflyfish (Chaetodon ornatissimus) (32396202467).jpg](https://commons.wikimedia.org/wiki/File:Ornate_butterflyfish_(Chaetodon_ornatissimus)_(32396202467).jpg) | 2949×2212 | "CC BY 2.0" | "Ornate butterflyfish" — Rickard Zerpe, CC BY 2.0, via Wikimedia Commons | Raja Ampat lateral; photographer's uploads are Commons-side CC (independent of FishBase) |
| Parrotfish *Chlorurus sordidus* | [File:Pez loro (Chlorurus sordidus), islas Ad Dimaniyat, Omán, 2024-08-13, DD 12.jpg](https://commons.wikimedia.org/wiki/File:Pez_loro_(Chlorurus_sordidus),_islas_Ad_Dimaniyat,_Om%C3%A1n,_2024-08-13,_DD_12.jpg) | 6081×4054 | "CC BY-SA 4.0" | "Pez loro (Chlorurus sordidus)" — Diego Delso, CC BY-SA 4.0, via Wikimedia Commons | Big lateral, beak + morph coloration visible |
| Puffer *Arothron mappa* | [File:Map puffer (Arothron mappa).jpg](https://commons.wikimedia.org/wiki/File:Map_puffer_(Arothron_mappa).jpg) | 5184×3888 | "CC BY 2.0" | "Map puffer (Arothron mappa)" — Rickard Zerpe, CC BY 2.0, via Wikimedia Commons | Lateral; for a guineafowl puffer in flat aquarium light use H. Zell, CC BY-SA 3.0 (File:Arothron_meleagris_-_Wilhelma_03.jpg, 5022×2790) |
| Mandarin fish *Synchiropus splendidus* | [File:Pez mandarín (Synchiropus splendidus), Anilao, Filipinas, 2023-08-24, DD 208.jpg](https://commons.wikimedia.org/wiki/File:Pez_mandar%C3%ADn_(Synchiropus_splendidus),_Anilao,_Filipinas,_2023-08-24,_DD_208.jpg) | 3848×3848 | "CC BY-SA 4.0" | "Pez mandarín (Synchiropus splendidus)" — Diego Delso, CC BY-SA 4.0, via Wikimedia Commons | Pigment reference quality; no PD alternative found |
| Sergeant major *Abudefduf saxatilis* | [File:Abudefduf saxatilis - Bay of Pigs - Cuba.jpg](https://commons.wikimedia.org/wiki/File:Abudefduf_saxatilis_-_Bay_of_Pigs_-_Cuba.jpg) | 4288×3216 | "CC BY-SA 3.0" | "Abudefduf saxatilis" — XibalbaWikiCommons, CC BY-SA 3.0, via Wikimedia Commons | Lateral reef shot with matching Hawaii congener *A. sordidus* to be searched case-by-case |
| Green chromis *Chromis viridis* | [File:Damiselas verdes (Chromis viridis) en un coral (Pocillopora verrucosa), mar Rojo, Egipto, 2023-04-14, DD 05.jpg](https://commons.wikimedia.org/wiki/File:Damiselas_verdes_(Chromis_viridis)_en_un_coral_(Pocillopora_verrucosa),_mar_Rojo,_Egipto,_2023-04-14,_DD_05.jpg) | 4564×3043 | "CC BY-SA 4.0" | "Damiselas verdes (Chromis viridis)" — Diego Delso, CC BY-SA 4.0, via Wikimedia Commons | Schooling; single-fish lateral weaker — species-specific hunt pending |
| Damselfish *Pomacentrus pavo* | [File:Antler coral (Pocillopora grandis) with blue damselfish (Pomacentrus pavo) Moorea.jpg](https://commons.wikimedia.org/wiki/File:Antler_coral_(Pocillopora_grandis)_with_blue_damselfish_(Pomacentrus_pavo)_Moorea.jpg) | 6982×4658 | "CC BY-SA 4.0" | "Antler coral with blue damselfish" — Charles J. Sharp, CC BY-SA 4.0, via Wikimedia Commons | Big file; fish is smaller in frame |
| Anthias *Pseudanthias squamipinnis* | [File:Grupo de anthias cola de lira (Pseudanthias squamipinnis), parque nacional Ras Muhammad, Egipto, 2022-03-27, DD 88.jpg](https://commons.wikimedia.org/wiki/File:Grupo_de_anthias_cola_de_lira_(Pseudanthias_squamipinnis),_parque_nacional_Ras_Muhammad,_Egipto,_2022-03-27,_DD_88.jpg) | 8688×5792 | "CC BY-SA 4.0" | "Anthias cola de lira" — Diego Delso, CC BY-SA 4.0, via Wikimedia Commons | Group shot; crop single fish for lateral |
| Yellow tang *Zebrasoma flavescens* ⭐ (Hawaii icon) | [File:Zebrasoma flavescens 01.JPG](https://commons.wikimedia.org/wiki/File:Zebrasoma_flavescens_01.JPG) | 3968×2622 | "CC BY-SA 3.0" | "Zebrasoma flavescens 01" — H. Zell, CC BY-SA 3.0, via Wikimedia Commons | Aquarium lateral (Berlin museum aquarium), true yellow pigment; alt CC BY-SA 4.0 Ripley's 4928×3264 |
| Manini *Acanthurus triostegus* | [File:Pez cirujano convicto (Acanthurus triostegus), Nosy Iranja, Madagascar, 2025-09-17, DD 106.jpg](https://commons.wikimedia.org/wiki/File:Pez_cirujano_convicto_(Acanthurus_triostegus),_Nosy_Iranja,_Madagascar,_2025-09-17,_DD_106.jpg) | 8688×5792 | "CC BY-SA 4.0" | "Pez cirujano convicto (Acanthurus triostegus)" — Diego Delso, CC BY-SA 4.0, via Wikimedia Commons | Large lateral, crisp stripes |
| Humuhumu ʻeleʻele *Melichthys niger* | [File:Black Triggerfish humuhumu 'ele'ele Melichthys niger 2.jpg](https://commons.wikimedia.org/wiki/File:Black_Triggerfish_humuhumu_%27ele%27ele_Melichthys_niger_2.jpg) | 4000×3000 | "CC BY 2.0" | "Black Triggerfish humuhumu 'ele'ele" — Hockeyholic, CC BY 2.0, via Wikimedia Commons | Blue-black lateral, Maui |
| Garibaldi *Hypsypops rubicundus* | [File:Hypsypops rubicundus 239968291.jpg](https://commons.wikimedia.org/wiki/File:Hypsypops_rubicundus_239968291.jpg) | 2048×1536 | "CC BY 4.0" | "Garibaldi (Hypsypops rubicundus)" — Donald Davesne, CC BY 4.0, via Wikimedia Commons | Only ~2K clean laterals free; Shedd Aquarium 3149×2519 is CC BY-SA 2.0 |

**Flagged as not-clearly-available:** a PD/CC0 *lateral* of yellow tang, clown
wrasse, or queen angelfish — current best are CC BY / BY-SA. All "flame
wrasse" interpretations are aquarium-shot and BY-SA. Nothing so far is NC/ND,
which is good news.

## 3) Coral / soft life

| Candidate | Source | Download | Res | Exact license | Attribution string | Suitability |
|---|---|---|---|---|---|---|
| **Gorgonian "hero fan"** *Nicella* sp. w/ brittle star ⭐ | https://oceanexplorer.noaa.gov/multimedia/explorations-22puerto-rico-deepwaters-gallery-media-coral-fan/ | **https://oceanexplorer.noaa.gov/wp-content/uploads/2022/04/coral-fan-hires.jpg** (page: "Download largest version (jpg, 4.3 MB)") | ~1920×1080 (hires jpg) | PD per NOAA terms (below); page credit line: "Credit — Illuminating Biodiversity in Deep Waters of Puerto Rico 2022" | "Coral Fan and Brittle Star — NOAA Ocean Exploration, Illuminating Biodiversity in Deep Waters of Puerto Rico 2022, public domain" | Dark-water hero fan; perfect fan silhouette study |
| Bamboo coral (large colony) *EX2306 dive15* | https://oceanexplorer.noaa.gov/multimedia/okeanos-explorations-seascape-alaska-ex2306-gallery-media-dive15-coral-2/ | page: "Download largest version (jpg, 15.6 MB)" → wp-content hires | large (15.6 MB) | NOAA PD (page: "Credit — NOAA Ocean Exploration, Seascape Alaska") | "Bamboo Coral — NOAA Ocean Exploration, Seascape Alaska 5 (EX2306), public domain" | Big branching gorgonian texture source |
| Bamboo coral stalk EX2107 | https://oceanexplorer.noaa.gov/multimedia/okeanos-explorations-ex2107-gallery-media-dive06-bamboo-coral/ | page: "Download largest version (jpg, 821.9 KB)" | ~1920×1080 | NOAA PD; page "Credit — NOAA Ocean Exploration, 2015 Hohonu Moana"-style expedition credit line | "Bamboo Coral Stalk — NOAA Ocean Exploration, Windows to the Deep 2021 (EX2107), public domain" | Interior skeleton visible — good structure ref |
| Bubblegum coral bush (NOAA/OER Bioluminescence 2009) | https://commons.wikimedia.org/wiki/File:Expl2350_-_Flickr_-_NOAA_Photo_Library.jpg | Special:FilePath/Expl2350 - Flickr - NOAA Photo Library.jpg | 3888×2592 | Page shows dual notice: "This file is licensed under the Creative Commons Attribution 2.0 Generic license." **and** PD-US-NOAA tag | "expl2350 — Bioluminescence 2009 Expedition, NOAA/OER, CC BY 2.0 / public domain (NOAA)" | Deep-water branching coral, safe either way |
| Sea fan *Gorgonia ventalina* (Belize) | https://commons.wikimedia.org/wiki/File:Gorgonia_(Gorgonia_ventalina),_San_Pedro,_Belice,_2025-12-18,_DD_11.jpg | Special:FilePath | 4579×4579 | "CC BY-SA 4.0" | "Gorgonia ventalina, San Pedro, Belice" — Diego Delso, CC BY-SA 4.0, via Wikimedia Commons | Square hero framing, shallow-water purple fan |
| Purple sea fan, Bay of Pigs | https://commons.wikimedia.org/wiki/File:Gorgonia_ventalina_-_purple_sea_fan_-_Bay_of_Pigs_-_Cuba.jpg | Special:FilePath | 4288×3216 | "CC BY 4.0" | "Gorgonia ventalina – purple sea fan" — Tisquesusa, CC BY 4.0, via Wikimedia Commons | CC0-cleaner BY; classic Caribbean fan |
| Brain-type coral *Platygyra daedalea* (Oman) | https://commons.wikimedia.org/wiki/File:Coral_(Platygyra_daedalea),_islas_Ad_Dimaniyat,_Om%C3%A1n,_2024-08-13,_DD_100.jpg | Special:FilePath | 5343×5343 | "CC BY-SA 4.0" | "Coral (Platygyra daedalea)" — Diego Delso, CC BY-SA 4.0, via Wikimedia Commons | Meandroid "brain" texture, huge |
| Open-water brain coral *Trachyphyllia geoffroyi* | https://commons.wikimedia.org/wiki/File:Coral_(Trachyphyllia_geoffroyi),_Anilao,_Filipinas,_2023-08-21,_DD_147.jpg | Special:FilePath | 4953×4953 | "CC BY-SA 4.0" | "Coral (Trachyphyllia geoffroyi)" — Diego Delso, CC BY-SA 4.0, via Wikimedia Commons | Fleshy brain coral closeup |
| Pavona plate coral (American Samoa reef) ⭐ PD | https://commons.wikimedia.org/wiki/File:Reef3734_-_Flickr_-_NOAA_Photo_Library.jpg | Special:FilePath/Reef3734 - Flickr - NOAA Photo Library.jpg | 1920×2560 | "Public domain" (NOAA) | "Reef3734" — Jean Kenyon / NOAA Photo Library, public domain | Stacked plate coral ("orderly as dishes"); the verified free Pavona shot |
| Bubble-tip anemone (Red Sea) | https://commons.wikimedia.org/wiki/File:Anémona_burbuja_(Entacmaea_quadricolor),_mar_Rojo,_Egipto,_2023-04-17,_DD_38.jpg | Special:FilePath | 8031×5354 | "CC BY-SA 4.0" | "Anémona burbuja (Entacmaea quadricolor)" — Diego Delso, CC BY-SA 4.0, via Wikimedia Commons | Long-tentacle anemone closeup |
| Toadstool leather coral *Sarcophyton glaucum* | https://commons.wikimedia.org/wiki/File:Coral_(Sarcophyton_glaucum),_mar_Rojo,_Egipto,_2023-04-14,_DD_63.jpg | Special:FilePath | 4583×4583 | "CC BY-SA 4.0" | "Coral (Sarcophyton glaucum)" — Diego Delso, CC BY-SA 4.0, via Wikimedia Commons | Soft-coral hero |

**NOAA license quote** (https://www.noaa.gov/digital-collections/photo-library — the successor of photolib.noaa.gov, which now redirects there): *"Images in the NOAA Digital Library are in the 'public domain' and cannot be copyrighted. Unless otherwise noted in the credit or caption of the item of interest, you may use it without express permission… If using an image, please credit NOAA and photographer, if noted, as well as their affiliated organization."* The photolib "Fisheries" (5771 imgs), "Coral Kingdom" (4775) and "Sanctuaries" collections are searchable there (human browser; scripted search returns 403 from CloudFront). USGS media pages state usage as *"Public Domain."* (e.g., https://www.usgs.gov/media/images/bamboo-coral).

## Follow-ups / gaps

- **Sand**: no ≥2K, *object-free, flat-lit, PD* aquarium-sand photo surfaced this pass — the CC-BY St. John shots are the closest; NOAA "Coral Kingdom" collection (human browser) likely holds more (e.g., its "Reef scene with great diversity of coral species" gallery).
- **Poly Haven**: confirm exact CC0 sand assets + diffuse resolution by browsing polyhaven.com/textures in a browser.
- **Smithsonian**: register a free Open Access API key to bulk-search NMNH fish specimen photos (Sandra Raredon-style PD images already on Commons are the proven path).
- Species still needing a dedicated pass: Hawaii-endemic chromis/anthias laterals, *Ptereleotris* dartfish (not requested but common in tank), *Acanthurus xanthopterus/thurus* tangs.

## Method note (for provenance log)

Commons candidates discovered via `commons.wikimedia.org/w/api.php`
`generator=search` + `prop=imageinfo` + `iiextmetadata` (license, artist,
dimensions read from the file page's structured metadata). NOAA terms from the
live Digital Photo Collection page; FishBase restriction verified on the
*Coris aygula* pictures page; NOAA OE download links verified by loading the
coral-fan item page directly. Provenance rows for these files should record:
source page URL, author string above, license + URL, retrieval date 2026-11-20,
"prompt/model: N/A (photograph)".
