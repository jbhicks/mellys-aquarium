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

## Next (not done)

1. Add `spotfin` to `tools/fish-photo/swim.py` `FRAME` (100×71, the current
   cell) and `SPECIES`, bake the cruise sheet, and run the sheet gates
   (`zip_verify_art` per-cell transparency/distinct frames/L-R mirror,
   `fish_gate`, tank render vs photo).
2. Source the corrected Hawaiian references above before any colour species is
   built; no art from a lookalike.
3. Promote the spotfin sheet only after the eye review and the sheet gates; the
   full art set is a byte swap of reviewed candidate art.

The cutout is a **candidate**, not promoted; no shipped art changed. The
blocking umbrella `python tools/check_all.py` remains green (quick 5/5) because
the candidate is not in the channel package.
