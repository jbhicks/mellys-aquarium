# Generation prompts

The photoreal source images (`src/*.jpg`, `plants/src/*.jpg`, `octopus/src/*.jpg`,
`visitors/src/*.jpg`) were made with an image-generation tool (Grok Bot's
`GenerateImage`). Each prompt was paired with 1–3 **reference photos** from
Wikimedia Commons; [REFERENCES.md](REFERENCES.md) lists them. This file records
the prompts so the art can be regenerated.

**Provenance:**
- Recorded verbatim at the time: the fish template and the turtle prompt.
- Reconstructed from the session notes and the outputs (same structure; the
  exact wording may differ): the plant, octopus, cleaner, ray and shark prompts.
  They are marked *(reconstructed)*.

## What every prompt needs (lessons learned)

- **Exact side profile**, facing **right**. The `_l` sheets are mirrored
  offline, and the swim warp assumes the head is on the right and the tail on
  the left.
- **Everything visible with a margin.** Fins, tail and whip tail must not touch
  the edge.
- **Fins raised and separated from the body.** Fins that overlap the body
  can't be animated.
- **A uniform, solid, flat key background**, with no shadow, no props and no
  gradient. Ask for `#FF00FF` magenta. The generator actually returns a crimson
  magenta (sampled corners range from `#AF1D68` to `#D82567`, e.g. `#C8147A`), and
  `cutout.py` fits the real key, so that is fine.
- **Use green (`#00FF00`) when the subject has pink, violet or magenta in it:**
  - Achilles tang (orange-red tail spot)
  - anthias (pink/orange)
  - cleaner wrasse (magenta/violet tail)
  - octopus (red display)
  - padina

  It comes back as about `#0CAF1E`–`#24DD20`. The Aiptasia sheet came back on
  blue (`#0154BC`).
- **"Natural colors, not oversaturated" and "soft daylight from upper left,
  like shallow reef sunlight."** Without these the generator gives
  aquarium-poster neon.
- **Faces:** "natural realistic face with no smile line." The generator likes
  to draw cartoon smiles on fish.
- **Output size:** 1024–1280 px on the long side. Everything is downscaled to
  12–350 px sprites anyway.

## Fish (v0.10.0), verbatim template

> photorealistic photograph of a <species> (<latin>), exact side profile facing right, entire fish visible with dorsal and anal fins fully raised, full tail, accurate pattern: <markings>, natural realistic face with no smile line, natural colors not oversaturated, soft daylight from upper left like shallow reef sunlight, sharp focus, isolated on uniform solid flat <key> background, no shadow, no props, margin around the fish

| Species | Latin | Key | `<markings>` (reconstructed; exact per-species wording not recorded) |
|---|---|---|---|
| yellow tang | *Zebrasoma flavescens* | magenta | all bright yellow, white scalpel spine near tail, tall rounded dorsal/anal |
| moorish idol | *Zanclus cornutus* | magenta | white and yellow with two broad black bars, long white dorsal whip, orange saddle on snout |
| humuhumu (reef triggerfish) | *Rhinecanthus rectangulus* | magenta | tan back, black diagonal band with yellow edge, blue lines between the eyes, black wedge toward the tail |
| raccoon butterflyfish | *Chaetodon lunula* | magenta | yellow-orange body, black eye mask with white band behind it, oblique dark stripes |
| ornate butterflyfish | *Chaetodon ornatissimus* | magenta | white body with six orange diagonal stripes, black face bars, yellow-edged fins |
| saddle wrasse | *Thalassoma duperrey* | magenta (no `--transl`) | blue-green head, orange-red saddle band behind the head, green body with violet bars |
| bullethead parrotfish | *Chlorurus spilurus* | magenta (no `--transl`) | terminal male, blue-green with pink-edged scales, beak |
| bicolor anthias | *Pseudanthias bicolor* | green | orange-pink upper half, lavender lower half, long dorsal filaments |
| stripebelly puffer | *Arothron hispidus* | magenta | grey-brown with white spots, pale belly with dark stripes |
| convict tang (manini) | *Acanthurus triostegus* | magenta | pale yellow-white with five thin black vertical bars |
| achilles tang | *Acanthurus achilles* | green | black body, bright orange teardrop patch at the tail base, white cheek |
| Hawaiian cleaner wrasse (v0.15.0) | *Labroides phthirophagus* | green | yellow front, black lateral stripe widening to the tail, magenta-violet tail, slender |

Fixes after generation: `--fix-green 0.97` on the yellow tang and the cleaner
(the green cast on yellow bellies). Saddle wrasse and parrotfish are keyed without
`--transl` because their violet and pink tones lean toward the key
(`cut_all.sh`).

## Plants (v0.11.0) *(reconstructed)*

> photorealistic photograph of a clump of Hawaiian <limu name> (<latin>) seaweed growing upright from a small base, side view, entire plant visible with margin, natural colors not oversaturated, soft underwater daylight from above, sharp focus, isolated on uniform solid flat <key> background, no rock, no sand, no shadow

Subjects:
- *Sargassum* (golden-brown fronds with air bladders)
- *Halimeda* (chains of green coin-shaped segments)
- *Codium edule* (dark green spongy fingers)
- *Padina* (white-edged fan blades)
- *Halophila*-style sea grass (oval leaves on runners)
- glass anemones (*Aiptasia*, translucent brown tentacles)

They are keyed with `--transl 1 --pad 4 --no-fill` (`cut_plants.sh`), so the
gaps stay open.

## Day octopus / he'e (v0.14.0) *(reconstructed)*

Two images, both on green:
- **walk:** "photorealistic photograph of a day octopus (Octopus cyanea) crawling on its arms toward the right, side view, mantle raised, arms spread and curling at the tips, mottled reddish-brown display colours with pale spots and papillae, ... isolated on uniform solid flat green background, no shadow"
- **jet:** "... the same octopus jetting through open water toward the right, mantle first, arms trailing together behind, ..."

`octopus.py` then grades the walk pose to a reddish-brown mottle and
colour-matches the jet to it.

## Rare visitors (v0.17.0)

**Turtle, recorded verbatim** (abridged where marked):

> photorealistic photograph of a Hawaiian green sea turtle (Chelonia mydas, honu), exact side profile swimming toward the right, seen from the side and very slightly above, entire turtle visible with margin ... near front flipper extended forward and slightly down clearly separated from the shell ... isolated on a uniform solid flat magenta (#FF00FF) background

The front flippers have to be clearly separated from the shell, because
`visitors.py` cuts them out with polygons and rotates them.

**Eagle ray and whitetip shark** *(reconstructed)*. They follow the fish template:
- **Spotted eagle ray** (*Aetobatus ocellatus*): "swimming toward the right, seen from the side and slightly above so both wings show, near wing raised, dark back with white spots, long whip tail fully visible" on magenta.
- **Whitetip reef shark** (*Triaenodon obesus*): "exact side profile facing right, slender grey body, white tips on the first dorsal and upper tail fin, entire shark including the full tail" on magenta.

## Re-running

1. Generate the image with the prompt and the reference photos.
2. Save it as `<dir>/src/<name>.jpg`.
3. Then run:
   - **Fish:** `PY=... ./cut_all.sh && python swim.py --out ../../images/fish <name>`
   - **Plants:** `./cut_plants.sh`, then `tools/fish-render/scenery/build_scene.py`. Re-run `octopus/octopus.py` afterwards if the fg_right layer changed.
   - **Octopus:** see `octopus/README.md`.
   - **Visitors:** see `visitors/README.md`, then quantize with libimagequant.

## Photo-route species (no prompt)

Later direct-2D admissions skip generation entirely and cut straight from a
licensed Commons photo: spotfin (Jacobson), milletseed (Irvine), pyramid
(Zerpe), 2026-11-19 flame angelfish (März — in-situ, cut with
`cutout_subject.py --poly`), and 2026-11-19 clown wrasse (Zerpe — same
in-situ mask route). Provenance per file in [REFERENCES.md](REFERENCES.md)
and `tools/fish-3d/CREDITS.md`.
