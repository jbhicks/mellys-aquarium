# Rebuilding the scenery layers — what is and is not reproducible

**Status: the scene build is deterministic at the PIXEL level (measured
2026-11-15).** Two consecutive builds produce the same `out/mid_reef.png`
(sha `7de5573f…`), and the shipped layer is reproduced exactly once the F1 tail
is applied: **build + `floor_fix.f1_tail` = 0 changed pixels, max delta 0** vs
`images/scenery/mid_reef.png`. The PNG *bytes* still differ (`c3f9ba89…` vs
`16da1685…`) because the encoder (zlib/PIL) is version-dependent; byte equality
is not the law, pixel equality is.

## What the earlier "not bit-reproducible" claim got wrong

The 1,742-pixel (0.949%) diff that minted the "cut-outs are not byte-stable"
law was measured on the **raw** builder output (183 rows) against the shipped,
**tailed** layer (191 rows). The changed bbox is exactly the tail band
(rows 169–182, cols 539–1002): the F1 tail re-renders that band from the
build's own content. Apply F1 and the layers are identical.

The photo-plant cut-outs are still not byte-stable across environments, but
their differences are confined to the band F1 re-renders, so the final layer is
reproducible. A raw-layer diff in that band is expected; a diff outside it is a
stop condition.

## The three real constraints

1. **F1 tail is out-of-band.** `build_scene.py` writes 183 rows; the shipped
   `mid_reef` is 191. Apply `floor_fix.f1_tail` (or
   `floor_fix.py --terms F1`) before comparing. The tail is deterministic.
2. **Preview directory.** `build_scene.py` now creates
   `tools/fish-render/preview` itself (fixed 2026-11-15; it previously crashed
   after the layers were already written).
3. **Byte identity (law current 2026-11-23).** PNG bytes differ by encoder
   across zlib/PIL versions, so identity is proven at the BAKE slice: run the
   bake twice — x2-md5 of the output layers is the law (e.g.
   `pilot/reef06e_sand_ao.py`, sandC3 md5 `43f7f95d`). The shipped tree is
   anchored by the promotion md5s recorded in the commit (mid_reef
   `717be515`, sand_floor `43f7f95d`), and `zip_verify_art` re-checks the
   package against the tree. `determinism_check.py` (builder-vs-shipped pixel
   compare) was RETIRED 2026-11-23: the shipped reef layers are 3D-composed
   bytes the legacy builder no longer produces.

## Correct procedure for a scenery candidate

1. Build the layers into the scratch `out/` directory:
   `python tools/fish-render/scenery/build_scene.py` (never writes
   `images/scenery`).
2. Apply F1 to the layer under test (the probe does this).
3. ~~Pixel-compare against the shipped layer with `determinism_check.py`~~
   (RETIRED 2026-11-23 — the shipped reef/floor layers are 3D-composed bytes
   the builder cannot regenerate, so a builder-vs-shipped pixel compare is not
   a determinism test). Today's identity proof for a composed candidate is the
   x2-md5 bake-slice law plus the promotion md5 anchor recorded at copy time
   (see "Byte identity" above); a change outside the intended element's
   footprint remains a stop condition.
4. Run the gates on the *promoted* bytes: `caustics_gate.py`,
   `floor_gate.py`, `preflight.py`.
5. Promote by copying the reviewed candidate PNGs into `images/scenery`, and
   record the changed-pixel diff in the evidence JSON. A promotion is a
   **byte swap of reviewed candidate art**, never a "rebuild and hope".
6. Prove the shipped scene still matches the reviewed candidate with a
   simulator A/B at actual display size.

## What this means for the parked v0.25.27 lobe hero

The determinism blocker is resolved: with the procedural lobe path
(`REEF_LOBE=0`) the build + F1 reproduces the shipped `mid_reef`
pixel-for-pixel. The lobe candidate is judged by the containment diff and the
simulator A/B, not by PNG byte equality. The earlier `66100ae9…` vs
`16da1685…` comparison was the raw-vs-tailed artifact above.
