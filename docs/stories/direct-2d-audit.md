# Direct-2D species audit (P1)

**2026-11-15.** Route decision and candidate list live in
[fleet-palette-and-species](fleet-palette-and-species.md). This audit records the
reference checks and the first built candidate.

## Why this route

The photo-loft inflates a side silhouette by an image-column thickness law. For
a tall, laterally compressed fish that produces a rounded disc; the spotfin is
the known case (pale balloon with a yellow fringe). The direct-2D cutout keeps
the photographed outline: `cutout.py` keys a clean side-on photo, `swim.py`
warps it into the game sheet, and the sheet gates validate the result.

## Reference audit — correctness before sourcing

Every candidate must be a **Hawaiian** species before it earns a reference; an
Indo-Pacific or Caribbean lookalike is not admissible without an explicit
ruling. The palette table's candidates include several wrong taxa/Hawaii
statuses, found while building this audit:

| role | candidate in palette story | Hawaii / taxonomy check | action |
|---|---|---|---|
| deep-body case (built) | spotfin butterflyfish *Chaetodon ocellatus* | **Caribbean, not Hawaiian.** Already in the fleet as legacy art | roster decision; the direct-2D rebuild below is the reference case |
| small green/cyan | green chromis *Chromis viridis* | Indo-Pacific; not the Hawaiian green chromis | source a Hawaiian *Chromis* (*C. vanderbilti* / *C. ovalis*) |
| small green/cyan | blue-green chromis *C. punctipinnis* | **eastern Pacific (Baja), not Hawaiian** | reject for this reef |
| small green with bars | Pacific sergeant *Abudefduf vaigiensis* | Indo-Pacific lookalike; the **Hawaiian sergeant is *A. abdominalis*** | use *A. abdominalis* |
| small blue-green + yellow | goldbelly damsel *Pomacentrus auriventris* | **Indo-Pacific (Australia/Indonesia), not Hawaiian** | choose a Hawaiian damsel (*Plectroglyphidodon* etc.) |
| white with orange/blue | pyramid butterflyfish *Chaetodon auriga* | **wrong ID** — *C. auriga* is the threadfin butterflyfish; the pyramid is ***Hemitaurichthys polylepis*** (Hawaiian) | correct the taxon before sourcing |
| yellow/black endemic | milletseed butterflyfish *Chaetodon miliaris* | Hawaiian endemic ✓ | source reference |
| magenta | banded anthias / pink maomao | pink maomao *Caprodon schlegelii* is Hawaiian; "banded anthias" needs a species | pin the species, then source |

Reference acceptance (from the palette story): **license-clean (CC BY / CC0
with attribution), side-on, level, unblemished, typical individual**, resolution
at least the target frame cell, nose side recorded.

## First candidate — spotfin direct-2D cutout (built)

- **Reference:** `tools/fish-photo/src/spotfin_butterflyfish_jacobson.jpg`
  (774×534). Commons "Chaetodon ocellatus 325258505", photograph by Pauline
  Walsh Jacobson, **CC BY 4.0** (lineage in `tools/fish-3d/CREDITS.md`).
- **Cutout:** `tools/fish-photo/cut/spotfin_jacobson.png` (build artifact),
  produced by
  `python tools/fish-photo/cutout.py tools/fish-photo/src/spotfin_butterflyfish_jacobson.jpg tools/fish-photo/cut/spotfin_jacobson.png --transl 1`.
- **Measured:** 731×493; alpha coverage 237,558 px; **fill-of-bbox 0.687**;
  holes 409 px (0.17%); **no edge contact**; cutout-vs-photo bright-mask IoU
  0.841.
- **Shipped comparison:** `images/fish/spotfin_r.png` is 2400×71 (24 cells of
  100×71), fill min 0.576 / median 0.647 / max 0.722. Its fill is healthy — the
  loft defect is the **silhouette shape**, so a fill gate alone cannot catch
  it. The cutout carries the photographed outline.
- **Montage:** `tools/webgl/shots/direct2d/spotfin_direct2d_candidate.png`
  (reference | cutout on checker | alpha mask), also on the shared drive under
  `evidence/direct2d/`.

## First sheet candidate — spotfin direct-2D swim sheet (built)

- Built with `swim.py`: `FRAME['spotfin'] = (100, 71)` (the shipped cell) and
  `SPECIES['spotfin'] = style(TAIL)`, `--frames 24 --fill-holes`.
- Sheet: **2400×71, 24 cells**, fish 93×62 px, ped 0.84, 215 KB/dir.
- Contract: **24 distinct cells, L/R mirror 24/24, no border contact, no corner
  leaks, fill 0.683–0.704**.
- Hole repair: the raw sheet first read `membrane dust x73` (enclosed specks
  created by the warp/downscale). `--fill-holes` now fills the cutout's enclosed
  keying holes, drops <4 px alpha islands, and closes/fills the post-warp
  specks. Final sheet-space probe: **dust 0, big 0, body 0, edge_contact
  [0,0,0,0], clean sheets 26/26, 13 species 0 fail**.
- `zip_verify_art`: **56 checked, 0 mismatch, 0 gate-fail**.
- `fish_gate --photo`: the first candidate failed **only `sholes`** (dust 73);
  after the repair that probe passes. The other 13 stages passed on the same
  candidate (topology, finattr, axis, eyefacing, **facing**, **gait**,
  **pigment**, landmarks, idmarks, ship, photo, tank, holes). The photo stage
  notes the spotfin tone reads crushed after our own grade is removed — its
  photo mask is 38% glare, marked unreliable. The full gate was not re-run on
  the final two-pixel variant; the failing stage is the repaired probe, and the
  other stages are unchanged by two filled specks.
- Candidate sheets: `tools/webgl/shots/direct2d/spotfin_r.png` / `_l.png` and
  the shared drive under `evidence/direct2d/`. **Not promoted.**

## Turn sheet — direct-2D v1 turn (built)

`swim.py --turn` bakes the 3-cell v1 turn sheet (`turn_<name>_r/_l.png`) from
the same fitted swim pose: cosine foreshortening at 28/58/85° with a mild
recede shade, head-on width clamped at 0.22 (the shipped v1 sheets' head-on
width) so the 85° cell stays readable.

Measured (`turn_spotfin_r.png`, cell 100×71):

| cell | yaw | content | margins L/R/T/B | edge | holes (α≤8) | mirror | tone vs swim cell0 |
|---|---|---|---|---|---|---|---|
| 0 | 28° | 79×63 | 11/10/3/5 | 0 | 0 | byte-exact | 0.965 |
| 1 | 58° | 47×63 | 27/26/3/5 | 0 | 0 | byte-exact | 0.938 |
| 2 | 85° | 20×62 | 40/40/3/6 | 0 | 0 | byte-exact | 0.923 |

Widths shrink monotonically 79 → 47 → 20 (the v1 foreshortening law; shipped
88 → 58 → 22, so the shapes agree within a few px). Tone stays inside the
0.85–1.07 sheet law with no review flag.

**Full gate on the final swim + turn bytes** (`fish_gate --photo`, candidate
installed and packaged): exit 0, `clean sheets 26/26`, `holes (sheet space)
13 species 0 fail`, `tank fidelity gate: OK`; `zip_verify_art` 56 checked
0 mismatch; `turn2_check` PASS (no v2 leak). Shipped art restored afterwards
(`spotfin_r.png` back to `1753f8c9…`).

Candidate pair: `tools/webgl/shots/direct2d/` and `evidence/direct2d/`
(`spotfin_r/_l`, `turn_spotfin_r/_l`). **Not promoted.**

## Next (not done)

1. Eye review of the candidate pair, then promote (byte swap) or reject.
2. Source the corrected Hawaiian references above before any colour species is
   built; no art from a lookalike.
3. The turn is 2D foreshortening, not a true 3D yaw: it matches the shipped v1
   widths but cannot show occlusion of the far flank. If the channel wants a
   true turn for direct-2D species, the 3D studio render stays the only path.

The cutout is a **candidate**, not promoted; no shipped art changed. The
blocking umbrella `python tools/check_all.py` remains green (quick 5/5) because
the candidate is not in the channel package.
