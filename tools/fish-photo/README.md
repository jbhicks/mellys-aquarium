# Photo-real fish pipeline (v0.10.0)

Replaces the procedural renderer (`tools/fish-render/`, still kept) for the shipped
fish sheets. Each species is one photoreal, AI-generated, right-facing side-profile image on a
solid key colour (`src/<species>.jpg`). It is keyed out, warped offline into a 6-frame swim
loop, and written as `images/fish/<species>_r.png` and `_l.png`. The format is the same as
before: 6 frames left to right, each `_l` frame mirrored in place, and frame sizes equal to
the v0.9.0 sheets (`FRAME` in `swim.py`).

```
PY=path/to/python ./cut_all.sh                 # src/*.jpg -> cut/*.png (gitignored)
python swim.py --out ../../images/fish         # cut/*.png -> sheets (all species, or name some)
```
Needs numpy, scipy and Pillow.

## cutout.py
- Background: a quadratic fit of the key colour, refined iteratively.
- Matte: each pixel is projected onto the line between the background colour and the
  nearby solid fish colour, so soft edges get fractional alpha.
- `--transl 1`: alpha is also lowered where the key colour shows through translucent fins.
- Colour cleanup:
  - colour decontamination: F = (I - (1-a)B)/a
  - edge colour pulled toward the fish's own colour
  - key-dominance and key-chroma despill
  - noise islands dropped, holes filled, ~1 px feather, tight crop
- Don't use `--transl` on fish whose real colours lean toward the key: the saddle wrasse's
  violet stripes and the parrotfish's pink scale edges sit close to magenta.
- `--fix-green k` clamps G <= k*R. It removes the green cast the generator puts on yellow
  tang bellies.

## swim.py
- The warp is a backward-mapped displacement field on premultiplied RGBA with cubic
  sampling:
  - a traveling vertical wave whose amplitude grows toward the tail
  - foreshortening of the caudal fin about the peduncle (x-scale 0.82-1.0), with slight
    darkening as the fin turns
  - flutter on the dorsal and anal margins
  - an optional small pectoral rotation for wrasse, parrotfish and puffer
- The loop is seamless: phase = i/6.
- Each species is fitted to fill its frame, leaving room for the wave.
- Output is downscaled with premultiplied Lanczos.
- A mild reef grade is applied: about -8 % saturation, a slight blue-green cast in the
  shadows.

## Sources
Images were generated with a reference photo for each species, all from Wikimedia Commons
(searched by scientific name). The reference photos are not committed. Full titles, links,
licenses and authors for every reference (fish, plants, octopus, cleaner, visitors) are in
[REFERENCES.md](REFERENCES.md), and all prompts are in [PROMPTS.md](PROMPTS.md). Short list:

- Zebrasoma flavescens (Luc Viatour)
- Zanclus cornutus (Anilao 2023; Moorish-pennant-bannerfish.jpg)
- Rhinecanthus rectangulus (Reef_Triggerfish_1.JPG)
- Chaetodon lunula (two photos)
- Chaetodon ornatissimus (NPS; Ornate_Butterflyfish_-_Chaetodon_ornatissimus.jpg)
- Thalassoma duperrey (Lanai)
- Chlorurus spilurus (49252340073) and C. sordidus male
- Pseudanthias bicolor (HutairoHGmaido, HutairoHG)
- Arothron hispidus (Arothron_hispidus.jpg, 8510963788)
- Acanthurus triostegus
- Acanthurus achilles (Acanthurus_achilles1.jpg, Johnston Atoll)

Prompt template: "photorealistic photograph of a <species> (<latin>), exact side profile
facing right, entire fish visible with dorsal and anal fins fully raised, full tail, accurate
pattern: <markings>, natural realistic face with no smile line, natural colors not
oversaturated, soft daylight from upper left like shallow reef sunlight, sharp focus,
isolated on uniform solid flat <key> background, no shadow, no props, margin around the fish".

Key colours used:

| Key | Species |
|---|---|
| magenta | yellow tang, moorish idol, humuhumu, both butterflyfish, saddle wrasse, parrotfish, puffer, convict tang |
| green | achilles tang, anthias |

The generator returns a crimson-magenta (~#C8147A) rather than pure #FF00FF. The keyer copes.

## Photo plants (v0.11.0)

`plants/src/*.jpg` are generated photoreal Hawaiian limu on solid key colours
(Sargassum, Halimeda, Codium, Padina, Halophila-style sea grass, glass anemone
*Aiptasia*), made from Wikimedia Commons reference photos. `./cut_plants.sh` keys
them to `plants/cut/` (`--no-fill` so gaps between fronds stay open). The scenery
builder (`tools/fish-render/scenery/plants_photo.py`) grades them, sways the
animated ones with a base-anchored bend warp (12-frame surge loop; base pixels
fixed, displacement ~ height^1.7 with lag along the fronds), roots them with a
contact shadow + ground strip, and bakes the static ones into the rock layers
(clipped by the rock lip, base found on the rock surface).
