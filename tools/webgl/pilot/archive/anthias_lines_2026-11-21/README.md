# Anthias "vertical line" investigation (2026-11-21) — pre-existing loft artifact, NOT the retone

Human saw strange vertical lines on the zoned-tone candidate at product scale.
Elimination pass, all on real bytes:
- Texture RGB: body-region crops of PROD and CAND (anth_lines_evidence.png top
  two panels) contain no vertical lines; column-median scans (bright + dark)
  find no seam columns above noise in either file.
- Alpha: both skins are RGB mode - no translucent seam possible.
- Geometry shading: mesh had 383,868 verts with only 99,495 unique positions
  (split custom normals, flat polys). Welded + smooth-normalled candidate
  (anthias_weld.py -> 99,495 verts) still renders the SAME lines (bottom panel),
  so they are not weld seams or split-normal creases.
- Lines sit at identical positions in the PRODUCTION render too
  (anthias_prod_big.png) -> inherited from the lofted double-wall shell
  (fin-membrane/wall overlap reading through), not introduced by the tone op.
- Shipped sheet cells: dark-vertical-curve detector finds NOTHING in cells
  0/2/4 of images/fish/anthias_l.png - at product sprite scale the overlap is
  sub-pixel and the bake does not carry it.

Conclusion: the retone candidate is byte-clean and line-free relative to
production; the vertical lines are a pre-existing studio-render-only artifact
of the anthias loft shell (studio big-render class). Filming caveat: when the
candidate is filmed, re-run the sheet line detector on the fresh cells and
compare against the shipped ones before any promotion.
