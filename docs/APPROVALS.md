# APPROVALS — the human-decision list

Standing list of everything waiting on a human word, newest first. Agents keep
this current: add a row when a lane reaches a gate, strike rows when decided.
Visual evidence for each row lives on the review hub (`coord` ports; usually
http://192.168.1.49:8094/).

| # | needs | decision options | state / evidence |
|---|---|---|---|
| 1 | **DEPLOY WORD** — sideload the current build to Melly's Roku | deploy / hold | Repo has three promoted art rounds since the last deployment: anthias zoned-tone (welded, `9390e08`) + moorish v3 face skin (`3e7f517`) + garden-eel creature sheet (71x206, dormant — `creaturesEnabled()` false). Sim-pinned zip rebuilt and sha-verified; `check_all` green except the two documented reds below. Nothing ships without your word. |
| 2 | **Loft/turn review loops — final verdict** | accept / name a row that still reads wrong | Both GIFs rebuilt 2026-11-21 from the exact shipped `images/fish/` bytes (generators were reading pilot candidates — production-bytes law now enforced in the scripts). Hub card "Loft/turn batch". |
| 3 | **Anthias tail hue: keep approved violet, or go bluer** | keep (gate red stays HELD) / bluer (re-opens tone verdict) | Your approved tail reads violet-magenta (film-verified tail p50 hue 273); the reference photo's tail is true blue (p50 214). The tank gate flags the family difference every run — currently HELD with evidence (DECISION-LOG 2026-11-21). A ~30° bluer tail zone clears the gate but re-opens a closed art verdict. |
| 4 | **Tang family route** (yellow/achilles/convict re-model) | (a) direct-2D to the measurement chart / (b) geometry from the UF:FISH:4456 scan / (c) better sculpt / (d) leave as-is | Surgery arc CLOSED 2026-11-21 ("melted, not better" — your verdict); the anatomy chart exists, so (a) is ready to execute. Shipped tang bytes untouched. |
| 5 | **Achilles LOD paler sail membrane** | keep paler / revert | Card "achilles-sail" on the hub — still open from the 2026-11-20 verdict round. |
| 6 | **`eval/reef06-b1fe9b3` branch** | merge / discard | Sand-scan fog-seam eval branch, tip `dd437cf` (law-2 check passes); superseded work if the REEF-07 re-capture goes another way. |
| 7 | **Branch prune** | keep / delete `wip/achilles-tang-face`, `wip/fish-quality-2026-11-15`, `wip/lobe-hero-v27`, `live/c-qwen2` | Historical work; force-push/removal is human-only per publishing rules. |
| 8 | **FISH-MOVE-02 posture pilot** | (blocked by #4) | Held until the tang direction is picked; the batch would re-present on the new family art. |
| 9 | **NOAA library browser pass (~2 min)** | do it / drop the lane | CloudFront 403s agent fetches; only your browser can sweep the NOAA PD image library for the substrate/teal reference set. |
| 10 | **REEF-07 browser re-capture (eel substrate clause)** | do it / defer | The eel sheet is promoted (hub card "eel-sheet"); only the burrow-contact/substrate integration clause still waits on the reef asset re-capture only you can shoot. `creaturesEnabled()` stays false until that + row 11. |
| 11 | **Garden eel sheet — display-size verdict** | accept / name a frame or tone to fix | Sheet rebuilt 2026-11-21 from the PD lateral through the full loft/film chain, gates green (DECISION-LOG). Hub card "eel-sheet" has the on-sand composite + runtime sway gif; `images/creatures/` now carries these bytes, dormant while the feature flag is off. |
| 12 | **Disc-species art route (spotfin + upcoming butterflyfish/chromis)** | direct-2D cutout / genuine sculpt intake / keep held out | Spotfin's profile row audited 2026-11-21: real geometry gap (loft lacks the dorsal ramp of the v0.25.24 reference), not an instrument fault — the FISH-ART-05 named routes are the only honest fixes. Roster stays held out of the active fleet meanwhile; hub card "spotfin-audit" has the measured curves. |
| — | *Decided, for the record* | | Clown-wrasse pigment waiver: keep, log-only (2026-11-20). Facing calibration trio: APPROVED + run (2026-11-21). Garden eel species: flipped to H. luteolus, PD source adopted (2026-11-20). Moorish v3 face: approved 2026-11-16, promoted repo-side 2026-11-21 — your eye on the new verdict frames is welcome but the gate chain is green. |
