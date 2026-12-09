# Fleet palette and species expansion

Goal: the reef should carry the colour a Hawaiian reef actually has — greens,
cyans, blues, violets and pinks — not a fleet that is 38% yellow and 3% green.
New species must be Hawaii-plausible, source-clean, and individually as
well-made as the current fleet. Source-clean includes CC BY/CC0 references or
AI-generated images with logged prompts, model/service, and date.

## FLEET-01 — Hawaii-plausible palette expansion and direct-2D cutouts

**Priority/status:** M1b / In progress — census instrument shipped + re-run 2026-12-02
over the full 24-species F12 fleet; tip-attested again 2026-12-08 on `e7fa161`
(same 1-decimal totals; suite stage `fleet-palette-census`). 2/5 palette targets
remain open: `y/o 34.8% > 30%`, `pink 2.4% < 5%`; see "Census v2" below. V-74
option B tone residue is closed via suite `tone-fidelity`. Garibaldi display
rename stays human-gated.

## Current evidence (measured, 2026-11-15)

Body-pixel hue census over the shipped 24-frame swim sheets, one cruise frame
per species (saturation < 0.15 counted as white/grey or dark):

| species | mean sat | yellow/orange | green | cyan/blue | blue/violet | magenta/pink |
|---|---|---|---|---|---|---|
| yellow_tang | 0.74 | 99.7% | 0.0% | 0.0% | 0.0% | 0.0% |
| raccoon_butterfly | 0.56 | 75.8% | 0.0% | 0.0% | 10.7% | 1.8% |
| anthias | 0.43 | 43.2% | 0.0% | 2.5% | 18.7% | 18.9% |
| humuhumu | 0.32 | 40.0% | 0.3% | 3.4% | 25.5% | 1.1% |
| ornate_butterfly | 0.32 | 39.2% | 2.3% | 6.5% | 16.1% | 0.0% |
| cleaner_wrasse | 0.52 | 37.2% | 0.3% | 0.3% | 28.7% | 28.2% |
| achilles_tang | 0.28 | 40.9% | 0.0% | 0.5% | 9.5% | 5.0% |
| convict_tang | 0.17 | 27.5% | 1.8% | 0.2% | 1.3% | 0.1% |
| moorish_idol | 0.16 | 21.0% | 0.3% | 0.2% | 12.6% | 6.2% |
| saddle_wrasse | 0.47 | 14.4% | 33.1% | 23.8% | 17.8% | 1.7% |
| stripebelly_puffer | 0.13 | 14.7% | 2.2% | 0.1% | 8.5% | 0.1% |
| spotfin | 0.21 | 24.7% | 0.0% | 0.0% | 15.1% | 0.3% |
| parrotfish | 0.23 | 10.1% | 1.9% | 34.6% | 9.3% | 0.0% |

**Fleet total: yellow/orange 37.9%, white/grey 28.4%, blue/violet 12.1%,
dark 8.3%, cyan/blue 5.3%, magenta/pink 3.1%, green 2.7%, red 2.2%.**

Three species (parrotfish, saddle wrasse, anthias) carry nearly all of the
non-yellow colour. The fleet also skews to large-bodied species: cell heights
run 31–117 px with a mean near 66 px, against a "small resident fish" rule of
6–12% of screen width.

## Census v2 (2026-11-20, `pilot/fleet_palette_census.py`)

The 11-15 table above is the historical v1 census (13 species, one-off method).
Fleet has grown to 23 sheeted species; the census is now a standing instrument.
Method v2 (stated so future runs are comparable): one cruise frame (6) per
species from the shipped `_r` sheet, body px = alpha > 90, saturation < 0.15 →
white/grey (v ≥ 0.35) or dark; hue bands red 345–15°, yellow/orange 15–70°,
green 70–170°, cyan/blue 170–250°, blue/violet 250–300°, magenta/pink 300–345°.

Fleet totals (pixel-weighted, 23 species): **y/o 34.8 · green 11.1 · cyan 22.9 ·
blue/violet 4.0 · pink 2.3 · red 8.0 · white/grey 14.7 · dark 2.2 (%)**.
Versus targets: green ✅ (≥8), cyan ✅ (≥12), red ✅ (≥4); **y/o ❌ 34.8 (>30)** —
drivers yellow_tang 99.8%, garibaldi_damselfish 90.6%, raccoon_butterfly 78.4%;
**pink ❌ 2.3 (<5)** — clown_wrasse (adopted 11-19 specifically to close this
gap) carries only 12.6% magenta in its own cell (the species is red-dominant
with a pink rear), so the gap needs a true magenta body. Mean cell height 68 px
(v1: 66) — the "small bright bodies" acceptance clause is met on counts:
hawaiian_sergeant 45, green_chromis 47, convict 49, clown 52, anthias 53,
mandarin 57 px cells all ship now.

v1→v2 direction is only indicative (band definitions differ — v2's cyan band
absorbs what v1 called blue/violet): y/o, green, cyan, red all moved toward
target; pink moved away (3.1→2.3, partly a method shift).

Candidate-table status (2026-11-20): green chromis SHIPPED (AI-v2 batch,
human-provided, CREDITS 11-16 — taxon is *C. viridis*-family, see ruling note in
DECISION-LOG; taxon-correct *C. vanderbilti/C. ovalis* replacement hunt CLOSED
11-20 with the whole Commons pool rejected at source — direct-2d audit row —
AI art stays until a human-browser iNaturalist sweep finds an open-water
lateral); Hawaiian sergeant SHIPPED via *A. abdominalis* direct-2D after
the Commons rejection; milletseed + pyramid butterflyfish SHIPPED (audit rows);
goldbelly damsel superseded by garibaldi_damselfish SHIPPED (also AI-v2 batch;
name/taxon ADJUDICATED 11-20: not the Californian garibaldi, matches no
Hawaiian damsel — art kept as stylized orange damsel; display rename
"orange damselfish" EXECUTED 2026-12-09 in `source/fish_catalog.brs` under
APPROVALS walk lock `3a`, file id kept; device package still needs a deploy word);
flame angelfish SHIPPED 11-19 (CC BY anatomical-mask route, red-gap closer);
the MAGENTA row: species PINNED (*C. longimanus*), film source adopted, and the
direct-2D candidate BUILT + GATED 2026-11-20 (keyability fringe 0.0000,
contract ALL PASS, pigment keep 112% ncc 0.91, eye-check PASS —
`shots/direct2d/pink_maomao_candidate.png`); **CLOSED: promotion word given
11-22 (row 15), PROMOTED `7440bc6` — 24th species, fleet roll ALL GREEN,
shipped in v0.25.31 + device-witnessed 11-22.** DECISION-LOG 2026-11-20.
`spotfin` direct-2D was PROMOTED (`9a8cd3c`) and active roster RE-ARMED
(`ebf8078`, APPROVALS row 12 closed 2026-11-22) — all 24 sheeted species are
live.

### Census v2 re-run (2026-12-02, 24-species F12 fleet — `pilot/fleet_palette_census.py`)

Re-run over the current 24 shipped F12 `_r` sheets (default frame 6, including
`pink_maomao`, `queen_angelfish` v4, `achilles_tang` t04, and `spotfin` direct-2D;
equal-species-weighted average across all 24 sheets, mean cell height **66 px**):

| species | cellH | yellow/orange | green | cyan/blue | blue/violet | magenta/pink | red | white/grey | dark |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| achilles_tang | 62 | 41.6% | 0.8% | 15.2% | 1.9% | 3.8% | 17.7% | 7.9% | 11.1% |
| anthias | 53 | 66.0% | 14.5% | 4.7% | 5.7% | 2.0% | 1.6% | 5.3% | 0.0% |
| cleaner_wrasse | 31 | 33.0% | 0.5% | 12.0% | 37.0% | 12.8% | 4.0% | 0.2% | 0.6% |
| clown_wrasse | 52 | 15.6% | 0.7% | 16.0% | 6.3% | 12.1% | 48.9% | 0.1% | 0.3% |
| convict_tang | 49 | 36.0% | 6.1% | 0.5% | 0.0% | 0.4% | 5.7% | 47.9% | 3.3% |
| flame_angel | 85 | 21.0% | 0.1% | 6.8% | 4.5% | 3.8% | 63.6% | 0.0% | 0.1% |
| garibaldi_damselfish | 80 | 87.3% | 0.0% | 0.0% | 0.0% | 0.0% | 12.6% | 0.0% | 0.0% |
| green_chromis | 47 | 11.8% | 61.7% | 16.6% | 0.0% | 0.1% | 0.4% | 9.4% | 0.1% |
| hawaiian_sergeant | 45 | 0.0% | 16.0% | 63.9% | 0.3% | 0.0% | 0.1% | 17.6% | 2.1% |
| humuhumu | 63 | 42.2% | 1.0% | 31.2% | 2.8% | 1.1% | 4.5% | 11.1% | 6.2% |
| mandarin_fish | 57 | 36.7% | 7.0% | 42.0% | 1.5% | 1.3% | 6.1% | 4.8% | 0.6% |
| milletseed_butterfly | 85 | 41.9% | 47.8% | 8.0% | 0.0% | 0.0% | 0.0% | 2.1% | 0.2% |
| moorish_idol | 117 | 25.8% | 5.9% | 14.3% | 11.1% | 5.6% | 3.9% | 25.1% | 8.4% |
| ornate_butterfly | 69 | 38.7% | 2.9% | 29.3% | 0.0% | 0.0% | 0.2% | 28.1% | 0.7% |
| pacific_blue_tang | 62 | 14.0% | 0.9% | 76.0% | 1.0% | 0.8% | 5.3% | 0.2% | 1.7% |
| parrotfish | 70 | 13.8% | 6.7% | 51.4% | 0.3% | 0.1% | 0.1% | 27.6% | 0.0% |
| pink_maomao | 48 | 5.5% | 0.9% | 12.7% | 1.5% | 11.9% | 17.7% | 48.0% | 1.8% |
| pyramid_butterfly | 85 | 38.1% | 0.0% | 2.4% | 0.0% | 0.0% | 2.5% | 56.7% | 0.3% |
| queen_angelfish | 75 | 22.0% | 46.2% | 30.4% | 0.2% | 0.0% | 0.0% | 0.9% | 0.2% |
| raccoon_butterfly | 90 | 79.1% | 0.1% | 7.8% | 4.1% | 0.9% | 3.3% | 3.7% | 1.0% |
| saddle_wrasse | 46 | 13.2% | 39.0% | 38.2% | 3.1% | 0.6% | 0.6% | 5.2% | 0.1% |
| spotfin | 73 | 32.9% | 2.5% | 20.4% | 1.2% | 0.1% | 0.0% | 42.9% | 0.0% |
| stripebelly_puffer | 60 | 19.6% | 8.0% | 17.6% | 0.6% | 0.1% | 0.3% | 41.9% | 12.0% |
| yellow_tang | 78 | 99.8% | 0.0% | 0.2% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |

**Fleet totals (24 species, equal-species-weighted, frame 6, mean cellH 66 px):**
**yellow/orange 34.8% · green 11.2% · cyan/blue 21.6% · blue/violet 3.5% ·
magenta/pink 2.4% · red 8.3% · white/grey 16.1% · dark 2.1%**.

Versus FLEET-01 targets (delta vs 2026-11-20 23-species run):
- **green 11.2% ✅** (≥ 8%, +0.1 pts) — led by `green_chromis` 61.7%, `milletseed_butterfly` 47.8%, `queen_angelfish` 46.2%, `saddle_wrasse` 39.0%.
- **cyan/blue 21.6% ✅** (≥ 12%, −1.3 pts) — led by `pacific_blue_tang` 76.0%, `hawaiian_sergeant` 63.9%, `parrotfish` 51.4%, `mandarin_fish` 42.0%.
- **red 8.3% ✅** (≥ 4%, +0.3 pts) — led by `flame_angel` 63.6%, `clown_wrasse` 48.9%, `achilles_tang` 17.7%, `pink_maomao` 17.7%.
- **yellow/orange 34.8% ❌** (> 30%, +0.0 pts) — led by `yellow_tang` 99.8%, `garibaldi_damselfish` 87.3%, `raccoon_butterfly` 79.1%, `anthias` 66.0%.
- **magenta/pink 2.4% ❌** (< 5%, +0.1 pts) — `pink_maomao` adds 11.9% magenta/pink (its belly/flank is 48.0% white/grey and 17.7% red in the v2 HSV bands), alongside `cleaner_wrasse` 12.8% and `clown_wrasse` 12.1%.
- **Display-rename check (`"garibaldi damselfish"` → `"orange damselfish"`):** **EXECUTED 2026-12-09** under APPROVALS words walk lock `3a` (`source/fish_catalog.brs` `name:` only; file id `garibaldi_damselfish` kept; art bytes untouched). Device package / deploy still separately gated.

### Census tip attestation (2026-12-08, tip `e7fa161`)

Re-ran `pilot/fleet_palette_census.py 6` on `origin/main` tip
`e7fa1616314ee65b927fc6eaf957518793ac4eb6`. Fleet totals and per-species
1-decimal shares are **identical** to the 2026-12-02 post-F12 table above
(mean cellH still 66). Promoted as tracked fixture
`pilot/fixtures/fleet_palette_census_v3.txt` with suite stage
`fleet-palette-census` (`--selftest` live re-measure). V-74 B residue
(`CATALOG_N=24`, chromis md5 waiver) already green under `tone-fidelity` —
not re-opened here. Garibaldi display rename **executed 2026-12-09** (catalog
string only; see APPROVALS row 92).

## Target distribution

Not a quota to hit by tinting art — a way to *notice* if the fleet drifts. The
fleet should reach, within a few species of each other:

- yellow/orange ≤ 30% (the current 37.9% is dominated by the tang family)
- green ≥ 8% (currently 2.7%)
- cyan/blue ≥ 12% (currently 5.3%)
- magenta/pink ≥ 5% (currently 3.1%)
- red ≥ 4% (currently 2.2%)

And the fleet should gain at least **three small, colourful, Hawaii-plausible
species** so the reef has small bright bodies among the large ones.

## Candidate species (to be verified before adoption)

All are common on Hawaiian reefs; each needs a **source-clean, side-on,
level, unblemished, typical-individual** reference (the spotfin audit showed
why: a washed-out or bleached reference silently becomes a washed-out fish, and
the pigment gates pass it happily because art and reference agree).
Source-clean means CC BY/CC0 with attribution, or AI-generated with logged
prompt, model/service, and date.

| role | candidate | colour it brings | route |
|---|---|---|---|
| small green/cyan body | **green chromis** (*Chromis viridis*) / blue-green chromis (*C. punctipinnis*) | cyan-green body, yellow-green tail | direct-2D cutout |
| small green with bars | **Pacific sergeant** (*Abudefduf vaigiensis*) | olive-green with dark bars | use the Hawaiian *A. abdominalis* — **blocked at the source** (2026-11-15): no Commons candidate keys cleanly, see [Direct-2D audit](direct-2d-audit.md) |
| small blue-green + yellow | **goldbelly damsel** (*Pomacentrus auriventris*) | blue-green back, yellow belly | direct-2D cutout |
| white with orange/blue | **pyramid butterflyfish** (*Hemitaurichthys polylepis*) — the earlier "*C. auriga*" was a mis-ID (that is the threadfin butterflyfish) | white with orange and blue marks | direct-2D cutout — **reference adopted 2026-11-16** (CC BY 2.0), candidate built and gated, see [Direct-2D audit](direct-2d-audit.md) |
| yellow/black Hawaii endemic | **milletseed butterflyfish** (*Chaetodon miliaris*) | yellow with black bars | direct-2D cutout — **reference adopted 2026-11-15** (CC BY 4.0), candidate built and gated, see [Direct-2D audit](direct-2d-audit.md) |
| magenta | ~~banded anthias / pink maomao~~ → **pink maomao *Caprodon longimanus*** (species pinned 2026-11-20: *C. schlegelii* convicted non-Hawaiian — sunrise perch, SE Indian/western Pacific; rosegold anthias *P. ventralis* has ZERO Commons files) | pink-magenta | direct-2D cutout — **film-source adopted 2026-11-20** (CC BY 2.0 Gratwicke, black-bg lateral, magenta 15.7% of body px); borderline-ecology flag: Hawaii-resident per IUCN/Mundy 2005 but anti-tropical and deep — orchestrator roster ruling before the art round |

Not to be adopted without an explicit ruling: Indo-Pacific lookalikes that are
absent from Hawaii (for example the palette blue tang), because a Hawaiian reef
should not contain them.

**Reference audit and first built candidate: [Direct-2D audit](direct-2d-audit.md).**
It records the license/reference checks for these candidates and the first
spotfin direct-2D cutout (with measured fill/holes/IoU). Several candidates in
the table above fail the Hawaii/taxonomy check and are corrected there before
sourcing.

## Route decision: deep-bodied species must not use the photo-loft

The spotfin is the cautionary case. Its art comes from the **photo-loft**
route: a side photo is inflated into a body by an image-column thickness law and
then filmed in 3D. For a tall, laterally compressed butterflyfish that law
produces a rounded disc — the fish reads as a pale balloon with a yellow fringe
no matter how good the reference is. Swapping in a correctly pigmented,
level reference (v0.25.24) fixed the eye band but left the silhouette
untouched, because the silhouette was never the photo's.

**Decision:**

- The spotfin is held out of the active roster for now (its art stays in the
  repo and every gate still validates it) and is rebuilt by **direct-2D
  cut-out** from the verified reference, so the outline is the animal's own.
- Every new small, deep-bodied damselfish or butterflyfish uses the **direct-2D
  route**, not the loft. The loft stays available for species whose reference
  silhouette is genuinely oval, or for a species that needs true 3D turning.
- A silhouette-appropriateness check joins the reference audit: if the chosen
  reference photo shows a body that the route cannot reproduce (deep and
  compressed, for example), pick a different method or a different individual
  before any rendering begins.

## Pipeline routes

**Route A — direct-2D cutout (recommended for small damselfish and
butterflyfish).** The spotfin proved the route end to end: cut a Commons side
photo with the keying tool, keep the nose side and anchor, bake the cruise
cycle, and ship a v1 turn sheet. Cheap, no 3D asset needed, and the species
that most need adding are small enough that turn art is rarely seen. The
silhouette is the photographed animal's, so deep-bodied species are safe.

**Route B — 3D loft.** Only when a species needs turn2 art (near-bucket turns)
or true 3D presence. Requires CC-BY geometry or our own sculpt, so it is the
expensive route and should be reserved for a species the reef would be poorer
without.

Every new species must satisfy, before promotion:

- **typical-individual reference audit** (Commons category search, license
  table, exclusion evidence, saturation/pose measurements) recorded in
  `tools/fish-photo/REFERENCES.md` and `tools/fish-3d/CREDITS.md`
- `fish_gate --photo` including the identity-mark stage, with a **declared
  identity mark** for the new species
- facing (nose-right), gait, holes/see-through, sheet integrity, v1-parity,
  ship stages
- a fleet legend row and a tank A/B at actual display size
- population weighting that does not let one new species dominate the lottery;
  fish must keep coming and going freely

## Cost and risk

Each species costs **290–1535 KiB decoded across both directions** (measured 2026-11-30
over the shipped 12-cell sheets: min `cleaner_wrasse` 1200×31 = 290 KiB, median 675 KiB,
max `moorish_idol` 1680×117 = 1535 KiB; 16.00 MiB for the whole 24-species swim fleet),
plus a turn sheet. The device currently peaks near 20 MB with
~500 MB available, so memory is not the constraint; **zip size and visual
density are** — a tank that suddenly has twenty small fish will look busy
rather than alive.

The bigger risk is the failure class we already paid for twice: a species that
is technically correct and visually wrong (washed reference, wrong anatomy,
mirrored wave). Each addition must clear the same gates as the existing fleet,
not a reduced version of them.

## Acceptance

- The fleet palette census above moves toward the target distribution without
  any species being retinted to fake it.
- At least three new small, colourful, Hawaii-plausible species are in the tank,
  each with a recorded license-clean typical-individual reference.
- Every new species passes the full fleet gate set and appears in the legend
  facing the correct way at actual size.
- The reef keeps its population feel: fish enter and leave freely, and the
  new species never dominate a frame.

## Deferred

Easter-egg catalogs, novelty visitors, and bottom-dweller species remain out
of scope until the core fleet and reef read correctly.

## SKIN-01 — Authored shading depth for the 7 waiver species (closed 2026-11-19; stub)

The stories index linked here without a section; this stub repairs the link.
Goal: re-author the seven held species' v2 skins with authored shading depth so
they clear the photo pigment gate without a waiver. Evidence: `DECISION-LOG.md`
2026-11-19 — batch 1 (green chromis, queen angelfish) and batch 2 (last five)
all gate-GREEN without waiver; runtime witness on pin `1fbba4aa…`. Outcome: all
seven promoted, arc closed. Remaining tone work is FISH-ART-06 (APPROVALS 3, 9).
No work queued.
