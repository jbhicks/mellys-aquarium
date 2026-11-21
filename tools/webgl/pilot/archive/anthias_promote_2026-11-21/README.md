# Anthias zoned-tone PROMOTION (2026-11-21)

Human tone verdict: "tone is good" after the vertical-lines investigation
cleared the retone (archive/anthias_lines_2026-11-21/).

Promoted film source: the ZONED + WELDED candidate —
`tools/fish-3d/models/anthias_zoned_welded_2026-11-21.glb`
(sha256 123716d6932b10480161166c68ed0f638d964c214cdbb4c7c2898dff63b720c5,
99,495 welded verts; also the bytes now served at build/gltf/anthias.glb).
Provenance chain: production loft GLB -> zoned skin (recipe + measurements in
DECISION-LOG 2026-11-20/21 entries; generator script itself was not kept, the
exact bytes were) -> duplicate-vertex weld + consistent normals + smooth shading
(anthias_weld.py; the 4x split-normal shell rendered vertical double-wall lines
under the post-eaf26a5 normal law).

Film chain (studio serve.py :8091 + shot_server :8082, system python3):
- swim: film.py swim anthias -> 24 negatives, glb_prov 123716d6, shader_errors 0
- turn2: film.py turn2 anthias -> 5 negatives, 200-responses
- bake: pilot_bake.py --target-w 75 --frames 24 --saturation-boost 1.65
  (REPORT.json latest anthias row: 24 frames, 24 distinct)
- turn2_bake.py anthias (wrote images/fish/turn2_anthias_* in place, per design)
- line detector on all 24 candidate cells: 0 hits
- mirror check: studio12 _r/_l cell centroids 0.57 / 0.42

The first (unwelded zoned) film round's negatives are kept at
/tmp/opencode/anthias_unwelded_neg/; pre-session production negatives at
/tmp/opencode/anthias_prod_neg_backup/; superseded production GLB bytes
(sha 46eee103…) at /tmp/opencode/anthias_prod_glb_backup.glb.

v1 turn sheets WERE re-filmed this round under registry id anthiasv29
(B-turn-anthiasv29-f0..2, committed in shots via registry merge): the promoted
swim sheets carry the 1.65 saturation boost and turn_bake previously did not,
which the zoned palette exposed at the v1-parity G2 floors. turn_bake now
applies the boost recorded in REPORT.json (continuity law) and the fleet
v1-parity gate passes with anthias prov=attested.
