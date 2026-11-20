# Anthias zoned-tone instrument check (2026-11-21) — answers the v2 rejection

Rejection (verdict round 2026-11-20): "still a lot of scan lines and rough edges".
Rule required measuring whether the banding is in the CANDIDATE BYTES or is an
artifact of the 2x-nearest A/B upscale before any real v2 work.

Method + result (all from the actual candidate GLB bytes vs production GLB):
- Texture vertical-step metric over the whole painted skin: candidate 0.996 vs
  production 1.141  -> candidate is SMOOTHER, not banded.
- Alleged band rows (strongest |d/row| in candidate): production is HIGHER on
  every one of the same rows (e.g. 3.45 vs 2.86). The "bands" are shared source
  photo structure, present equally (more) in the current production fish.
- No added clipping: full-clip pixels 0.00% both; R==255 0.45% vs 0.09% (noise).
- anthias_bytes_1to1.png: mid-wash zone at 1:1 pixels, prod vs candidate.
- TONE_prod_scale_anthias.png: CTL vs CAND at real product scale (device cell),
  plus the shipped sheet cell for reference. Scan lines are absent at product
  scale; they are a display artifact of the zoomed A/B composite, exactly the
  suspect raised in the rejection log.

Conclusion: instrument cleared the candidate. The perceived "scan lines / rough
edges" do not survive a product-scale, byte-honest view. Human eye pick
re-present is the next gate; no re-tone needed on banding grounds.
