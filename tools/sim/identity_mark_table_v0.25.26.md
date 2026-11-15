# IDENTITY-MARK RETENTION - full fleet table (v0.25.26 bytes, 2026-11-15)

Law: `identity_mark_check.py` (stage 3c). Every floor SHIP-vs-REF against the species
OWN photo; negative control (pre-v24 washed spotfin) convicted on every run; exit 0
= ALL RETAINED. frac-ret = shipped % / reference % of the class; sat-ret = shipped /
reference mean saturation (both legs must clear the class floor; absence always fails).

| species | declared mark | is-it-the-identity (eyeballed) | ref % (n px) | ship % | frac-ret | sat-ret | verdict |
|---|---|---|---|---|---|---|---|
| **yellow_tang** | yellow | all-yellow body (the species) | 85.72% (291974) | 95.23% | 1.11 | 0.77 | ok |
| **convict_tang** | ink | black vertical bars | 13.79% (41175) | 13.92% | 1.01 | 0.53 | ok |
|  | yellow | yellow tail/muzzle | 15.78% (47122) | 14.66% | 0.93 | 0.95 | ok |
| **achilles_tang** | ink | black body panels | 5.66% (21485) | 15.26% | 2.69 | 0.75 | ok |
|  | orange | orange head blotch | 27.68% (105017) | 17.82% | 0.64 | 0.98 | ok |
|  | blue | blue eye-ring | 12.14% (46050) | 7.92% | 0.65 | 0.90 | ok |
| **moorish_idol** | ink | the bold black bars | 3.52% (12369) | 21.82% | 6.20 | 0.55 | ok |
|  | yellow | posterior yellow | 15.48% (54388) | 10.19% | 0.66 | 0.81 | ok |
| **humuhumu** | ink | black body bands | 14.90% (51055) | 21.75% | 1.46 | 0.52 | ok |
|  | orange | orange bands | 26.19% (89758) | 17.79% | 0.68 | 0.90 | ok |
|  | yellow | yellow tail base | 2.90% (9947) | 11.53% | 3.97 | 0.94 | ok |
| **raccoon_butterfly** | ink | the raccoon mask band | 10.25% (37878) | 14.71% | 1.44 | 1.44 | ok |
|  | orange | orange fins | 36.10% (133466) | 30.46% | 0.84 | 0.78 | ok |
|  | yellow | yellow body wash | 38.59% (142665) | 43.73% | 1.13 | 0.79 | ok |
| **ornate_butterfly** | ink | dark diagonal stripes | 9.02% (40979) | 7.41% | 0.82 | 0.86 | ok |
|  | orange | the ornate stripe pattern | 17.16% (77987) | 16.95% | 0.99 | 0.80 | ok |
|  | yellow | pale yellow ground | 11.82% (53704) | 16.64% | 1.41 | 0.88 | ok |
| **saddle_wrasse** | blue | blue-green body | 36.80% (83400) | 37.96% | 1.03 | 0.87 | ok |
|  | orange | the orange saddle patch | 11.10% (25160) | 10.53% | 0.95 | 0.94 | ok |
| **parrotfish** | blue | green-blue body (approved blue-art vs red-face photo) | 39.84% (106758) | 37.96% | 0.95 | 0.76 | ok |
| **anthias** | orange | orange body (anchor mark) | 31.64% (53410) | 33.16% | 1.05 | 0.78 | ok |
|  | purple | purple accents (small-n note) | 0.50% (847) | 0.89% | 1.77 | 1.08 | ok |
| **spotfin** | ink | body bands + ocellus | 1.27% (2810) | 1.73% | 1.36 | 0.66 | ok |
|  | chroma_dark | saturated dark ink | 1.26% (2791) | 1.19% | 0.94 | 0.81 | ok |
|  | blue_vivid (cap) | CEILING: overpainted-navy detector | 0.20% (448) | 0.09% | 0.42 | 0.92 | ok |
|  | near_white (cap) | CEILING: wash/ghost detector | 2.75% (6078) | 0.02% | 0.01 | 0.31 | ok |
|  | body_sat | level metric (wash) | 0.00% (0) | 0.00% | level 0.67 | - | ok |
|  | yellow | yellow body field | 29.07% (64299) | 24.00% | 0.83 | 0.81 | ok |
| **stripebelly_puffer** | ink | spots/belly markings | 4.78% (14963) | 6.28% | 1.32 | 0.52 | ok |
|  | yellow_vivid | THE fin yellow (healed stage (a)) | 2.39% (7496) | 1.95% | 0.82 | 0.89 | ok |
| **cleaner_wrasse** | blue_vivid | the dark lateral stripe (art-side identity) | 20.09% (24863) | 18.27% | 0.91 | 0.81 | ok |
|  | yellow | yellow belly/face | 26.56% (32872) | 27.36% | 1.03 | 0.74 | ok |

## Audit notes (ruling 2026-11-15: are the declared marks really the identity marks?)

- No declared mark is wrong for its species; none is satisfiable by absence.
- Weak-but-honest rows, disclosed rather than silently relied on:
  - anthias/purple: reference population 847 px (0.50%) - the ratio is near-noise;
    orange (31.6%) is the anchor mark for this species.
  - achilles white panel / moorish dorsal filament: NOT ref-anchorable - the photos
    read near_white 0.01%/0.00% (L>245 never fires on the warm-water captures), so a
    declared white class would be a 13-25 px ghost. Guarded instead by the silhouette/
    tone/legend gates and the fish_gate photo NCC (achilles 0.81, moorish 0.79).
  - saddle facial stripes, spotfin ocellus: subsumed into ink/orange (photo masks cannot
    isolate them at their population size).
- Overshoot direction (an ink FLOOR cannot fail a black-smudged sheet): measured moorish
  ink 6.20x, humuhumu yellow 3.97x, achilles ink 2.69x. Each cross-guarded by its
  sibling floors (a smudge fails the orange/yellow legs) and the tone gates; ceilings
  unset per the calibration note (the photo border-mask under-counts these classes).
- Full REF/RENDER/SHIP triples per class: identity_mark_gate.json (fish_gate sholes).
