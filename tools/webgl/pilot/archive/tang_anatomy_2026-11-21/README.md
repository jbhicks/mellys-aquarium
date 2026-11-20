# Tang-family anatomy measurement pass (2026-11-21)

Ground truth: MorphoSource UF:FISH:4456 *Acanthurus triostegus* (see CREDITS.md)
vs shipped `yellow_tang_webgl` / `convict_tang` / `achilles_tang` GLBs.
Run with `/usr/bin/blender -b -P <script>` (headless; numpy 2.x: use np.ptp).

- `tang_measure.py` -> `tang_measure.json`: end-height-law snout orientation,
  5%-step snout taper profile, dorsal/anal fin origins, peduncle, max-depth x.
- `tang_eyes.py` -> `tang_eyes.json`: lateral (width) profile -> eye-bulge x ~0.10 L.
- `tang_sil.py` -> `tang_sil.json`: 160-bin dorsal/ventral silhouette, dorsal-up
  law (steep forehead side), true aspect per fish.
- `tang_chart.py`: draws `tang_snout_profile_2026-11-21.png` (the verdict frame).

Result summary in docs/stories/fish-anatomy-and-art.md ("measurement pass"
update) and docs/DECISION-LOG.md. Short version: real snout blunts to ~58% of
body depth by 8% L; ours reach it at 12-16% L; real dorsal-fin origin 0.14 L
vs our 0.19/0.22/0.24. Pointy-snout and fin-where-eye complaints both confirmed.
