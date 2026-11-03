# Menpachi night pool (v0.18.0)

The menpachi / bigscale soldierfish (*Myripristis berndti*) comes from a public
domain NOAA photograph by Greg McFall at Pearl and Hermes Atoll. See
`../REFERENCES.md` for the Commons source.

`menpachi.py` crops one clear side-profile fish from the school, applies a
hand-drawn matte, and uses the existing `swim.py` warp to produce six frames in
both directions. The 110×80 px frames are palette-quantized. A complete
near/mid/far art set is about 771 KiB; the two packaged sheets total about
27 KB.

Regenerate the cutout, sheets, swim lineup, and night placement render:

```bash
python tools/fish-photo/menpachi/menpachi.py
```

The cutout is ignored like the other photo-pipeline intermediates. The two
previews are written under `dist/` and are not packaged.
