# Fish quality gates — the list that must pass, every time

**Law:** any change to a fish GLB, skin texture, exporter/decimator script,
baked sheet, or the swim shader runs `pilot/fish_gate.py` **before** the
change ships. The gates are ordered as the pipeline: a failure tells you
which stage to fix. Fleet-level stages always run whole — a change to one
fish can move a control (yellow_tang) that another fish's verdict relies on.

```
python tools/webgl/pilot/fish_gate.py [species stems...] [--photo] [--skip-zip]
```

Every gate below exists because a *specific* shipped fault slipped past its
predecessor. Each row: what it measures, what it catches, and the incident
that minted it. **Never copy a gate's grade logic** — call the tool (an
instrument forked from its original drifted from reality twice on 2026-11-10,
both times producing false verdicts).

## Stage 1 — MODEL (GLB, pre-film).  `fish_topology_probe.py`  [NEW 2026-11-10]

| gate | measures | catches → incident |
|---|---|---|
| `solid` | thick-axis rays (entering through intact skin, trunk band only) must hit an even number of triangles | hollow/open-shell bodies. Spotfin ghost swam as a wireframe (4.7% coverage, DoubleSide changed nothing). **Calibration: yellow_tang source 6.3% odd (healthy floor), humuhumu source 0.0%, humuhumu_webgl 16.4%, top-view 33% — decimation visibly tears shells; a ghost reads ~100%.** Fail >25% odd or <25% rays-in. |
| `textured` | material carries `pbrMetallicRoughness` base colour | spec-gloss-only GLBs load **untextured** in the vendored GLTFLoader (spotfin fault 2, the "Unknown extension" warning). |
| `ink` | base-colour image median luminance of opaque pixels | black diffuse textures paint fish black regardless of loader (spotfin fault 3: median 0). |
| `skin` | `COLOR_0` present | the wave's `s` is an authored property; where it is absent/synthesized, the nose choice must be *argued per species* by raw_nose_anatomy (the butterfly-vs-humuhumu lesson) — never by accident. |

Context numbers reported but NOT failed: trunk boundary-edge %, top/axial
parity. Two known instrument traps there: our own trunk slice opens the
top/bottom cross-section (healthy files read 20-30% odd on top-view purely
from the cut), and decimation inflates boundary-edge counts without changing
the visual verdict. The old probe that graded on those axes faked RED verdicts;
thick-rays are the honest axis.

## Stage 2 — AXIS (GLB vs studio config).  `fish_axis_probe.py`

Audits every GLB's POSITION+COLOR_0 against the SPECIES table, **flag-blind**:
`s` must run nose(s=0)→tail, and the yaw flag must match, as two independent
checks. `spec.flip` drives yaw AND the wave with one boolean — a false flag
turns the fish half-around and parks the wave's stiff end on its tail
(humuhumu, `166fa6`). Catches: wrong/needed flip, mis-oriented re-exports.

## Stage 3 — FACING (sheet art).  `sheet_facing_probe.py`

The *PNG itself* must face right (main.brs contract: `_r` faces right, `_l` is
its mirror). Control-calibrated on human-confirmed-forward species; refuses to
name fish if its control fails. Catches: sheets filmed while the flag was
wrong — a runtime flag fix cannot edit a PNG (humuhumu/spotfin 24f sheets were
backward ART, `b459b94`/`73308e9` era).

## Stage 4 — GAIT (sheet art).  `sheet_gait_probe.py`

Per-station silhouette-HEIGHT travelling-wave phase, relative to the yellow_tang
control (the wave is on the depth axis, so silhouette *area*/centroid metrics
are pitch-contaminated — the file header explains the dead drafts). Catches:
the mirrored wave baked INTO the sheets; frame-order errors.

## Stage 5 — PACKAGE (zip contract).  `zip_verify_art.py`

Runs against `tools/sim/web/aquarium.zip`:
- `frames` — sheets divide into exactly `fishFrames()` cells (12-cell sheets under a 24-frame contract drew half-cell slivers);
- `opacity` — **every cell's** 4 corners transparent (sheet-corner checks prove nothing — boxes round, v0.25.3);
- `fill` — every cell ≥0.35 of its own bbox (the spotfin ghost passed cells+corners and was 8% fill; healthy min 0.374).
- plus byte-identity of zip sheets vs `images/fish/` (the "stale copy looks exactly like a regression" law).

## Stage 6 — TONE vs REALITY (opt-in `--photo`).  `fish_photo_fidelity.py`

Every sheet scored against **its own source photograph** (median of
per-quantile ratios; means and species-to-species comparisons produced two
inverted verdicts — see file header). Catches: exposure/gamma/clip slips
(the ink-clip Lanczos ring fix, `959ae13`; the raccoon "darker than before"
false alarm). Gate prints the 25-unit detection floor — do not chase flags
under it (`bake_light_probe` lesson).

## When to run what

| you changed | minimum run |
|---|---|
| a GLB (export, decimate, retopology) | stage 1+2 for that species (`fish_gate.py <stem> --skip-zip`) |
| the swim shader / flip flags / species table | full gate incl. `--photo` |
| a bake / re-film | stages 3-5 at minimum, 6 for tone |
| anything before a sideload | full `fish_gate.py`, then the `:8665` sim boot (it is a real compiler), then `check_build.py` if present |

## Known open findings (as of 2026-11-10, this gate's first fleet pass)
- `humuhumu_webgl.glb` / `yellow_tang_webgl.glb`: decimated shells read
  48-52% trunk boundary edges and 16-33% odd-parity vs 0-6% on sources —
  **the decimation step is the hollow-making suspect**, and the studio fleet
  runs on those files. The sources themselves are clean; a gentler decimator
  (or keeping ≥40k tris) is the candidate fix.
- The user-reported "face like a fin" is NOT a topology fault (the loft
  closes fine) — it is a shape/anatomy question for the loft cross-section,
  to be judged from the hero close-ups, not this gate.
