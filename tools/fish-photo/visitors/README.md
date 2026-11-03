# Rare visitors (v0.17.0)

Photoreal sheets for the three rare visitors, same pipeline as the fish
(`../README.md`): one generated side-profile image per animal on solid magenta,
made from Wikimedia Commons reference photos (not committed), keyed with
`../cutout.py`, animated offline into a 6-frame loop.

| Visitor | Source refs (Commons) | Animation | Frame | Decoded (one dir) |
|---|---|---|---|---|
| honu, green sea turtle (*Chelonia mydas*) | "Chelonia mydas swimming, Hawaii.jpg", "Green turtle swimming over coral reefs in Kona.jpg" | `visitors.py turtle`: front flippers cut with hand polygons, synchronous stroke about the shoulders (near +-22 deg over the body, far +-16 deg behind it), plastron hole filled from nearest body pixels, slight bob | 260x195 | 1188 KiB |
| hihimanu, spotted eagle ray (*Aetobatus ocellatus*) | "Spotted eagle ray Aetobatis ocellatus (7632595866).jpg" | `visitors.py eagle_ray`: far wing compressed toward its base (68-100 %) with tip lag, under-body wing tip in opposition, whip-tail sway | 320x161 | 1208 KiB |
| mano, whitetip reef shark (*Triaenodon obesus*) | "Triaenodon obesus moc.jpg", "Triaenodon obesus 459433790.jpg" | `../swim.py whitetip --cut visitors/cut --out visitors/out`: long-wavelength tail sweep | 350x120 | 984 KiB |

```
PY=path/to/python
$PY ../cutout.py src/turtle.jpg cut/turtle.png      # and eagle_ray, whitetip
$PY visitors.py                                     # turtle + eagle_ray -> out/
(cd .. && $PY swim.py --cut visitors/cut --out visitors/out whitetip)
```

The shipped files `images/visitors/<name>_r.png` / `_l.png` are the out/ sheets
palette-quantized with libimagequant (`pip install imagequant`; quality 70-95,
full dithering), ~40-90 KB each. The same quantization was applied to
`images/scenery/limu_a_sheet.png` (432 -> 104 KB) to keep the zip under 3.5 MB.

Prompt (turtle; the others follow the fish template): "photorealistic photograph of a
Hawaiian green sea turtle (Chelonia mydas, honu), exact side profile swimming toward the
right, seen from the side and very slightly above, entire turtle visible with margin ...
near front flipper extended forward and slightly down clearly separated from the shell ...
isolated on a uniform solid flat magenta (#FF00FF) background".
