# Tang head surgery — candidates C1-C3 (2026-11-21), HELD at correction-loop cap

Specimen-targeted head correction of achilles_tang bake-source GLB.
Scripts above; GLB candidates are git-ignored in build/gltf/
(achilles_tang_headfix_c1/c2/c3.glb).

Numbers (target = real specimen: snout blunts to 0.58 depth by 0.08 L,
dorsal origin 0.14 L):
  shipped  [0.097,0.124,0.202,0.424,0.635]  dor 0.24
  C1 top-lift          -> lift undershot (max 0.02 depth); top-only cannot blunt
  C2 column-widen      -> [0.143,0.208,0.329,0.607,0.759] dor 0.17, anal drifted 0.27
  C3 widen+shear+jawgate -> [0.146,0.248,0.398,0.597,0.754] dor 0.17 anal 0.29

Verdict frame (shot_ab.png): all metrics moved the right way, but the head reads
as a swollen lump: the column-widen scales the whole head including the MOUTH
TIP, which is wrong in the opposite direction — the real tang has a SMALL mouth
(silhouette converges at x<0.03) behind a steep convex ramp. Planar-projected
skin smears the eye because the geometry moved out from under it (expected
pre-refilm, but the lump is a true geometry defect).

Next path (needs orchestrator go/no-go — this is attempt class #3):
profile-FOLLOWING displacement: freeze x<0.04 (small mouth), map head skin
per-column onto the specimen's absolute top(x)/bot(x) curves (not symmetric
scaling), then re-film the skin per pipeline law.
