#!/usr/bin/env python3
"""check_all.py - one blocking pre-flight runner for the aquarium repo.

WHY. The gates live in prose (AGENTS.md / AGENT-RUNBOOK.md) across several
tools; a step can be missed because nobody remembered it. This runner owns the
list and blocks on any failure.

Quick (default): preflight, scenery gates, studio asset audit, zip art verify.
Full (--full): adds the fish gate (topology/photo/tank), turn/identity/parity
checks, the package build twice (byte-identical) and the brs-node sim.

The brs-node stage witnesses the --sim package (the production zip is
screensaver-only, so brs-node has no entry point on it); after the witness the
production zip is rebuilt so dist/ again holds exact production bytes. The
deployed-channel witness remains the device (:8087).

Usage: python tools/check_all.py [--ci] [--full] [--release] [--deploy] [-j N] [--timeout SECONDS]

--ci runs the clean-clone-safe subset of QUICK (skips stages that require
gitignored local studio GLBs, local shots/ caches, local .venv, or multi-agent
journal dates) for GitHub Actions CI.

--release implies --full, then adds the Store preflight and the settings
brs-node sim (npx). Those two stay off --full so the everyday full suite
does not grow an extra registry boot. QUICK already runs settings-selftest
(static V-48 focus law + credit tokens, no brs-node).
Run with the project venv python (numpy/scipy/Pillow).
Exit 0 iff every applicable stage passes.
"""
import argparse
import concurrent.futures
import hashlib
import os
import shutil
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
DEFAULT_JOBS = min(12, max(1, os.cpu_count() or 1))

# Stages that mutate shared repo artifacts (e.g. dist/aquarium.zip + tools/sim/web/aquarium.zip
# via tools/package.py) and therefore must not run concurrently with read-only zip consumers.
SERIAL_STAGES = frozenset({
    "lib02-s3b-sim",
})

# QUICK stages that require gitignored local studio assets (build/ GLBs, coral scans,
# shots/ cache, local .venv symlink) or multi-agent journal dates (breaks Dependabot PRs).
# Excluded only under --ci; always enforced in local quick/full/release/deploy runs.
CI_SKIP_STAGES = frozenset({
    "studio-assets",
    "asset-manifest",
    "snout-profile",
    "hub-evidence",
    "exhibit-selftest",
    "hub-text-integrity",
    "coord-handoff",
})

# Longest-processing-time (LPT) scheduling order: launch the heaviest stages first so none
# starts at the tail end of the thread pool.
HEAVY_STAGES = (
    "fish-gate",
    "fish-art10-regime-live",
    "reef-density",
    "eye-aim-selftest",
    "fish-art03-holes-census",
    "photo-cutout",
    "tone-fidelity",
    "rc-preflight",
    "reefbase-void-flank",
    "deploy-safety",
    "turn2",
    "identity-marks",
    "v1-parity",
    "lib-e2e",
    "lib-fetch-brs",
    "beh01-activity",
    "fish-motion-laws",
    "environment-laws",
    "sha256-brs",
)
HEAVY_RANK = {name: idx for idx, name in enumerate(HEAVY_STAGES)}

_PRINT_LOCK = threading.Lock()

QUICK = [
    ("preflight", [PY, "tools/preflight.py", "--require", "screensaver_private=0",
                   "--assert-release-defaults"], 300),
    ("photo-tools", [PY, "tools/fish-photo/test_cutout.py"], 300),
    ("turn-tools", [PY, "tools/fish-photo/test_turn.py"], 300),
    # control for the cutout-fidelity VOID law: runs when a direct-2D candidate is installed, SKIPs otherwise
    ("photo-cutout", [PY, "tools/webgl/pilot/photo_cutout_control.py"], 300),
    # REEF-05: offline composed/collage/blob controls first; live shipped-scene judge follows.
    ("reef-density-selftest",
     [PY, "tools/fish-render/scenery/reef_density_probe.py", "--selftest"], 120),
    # REEF-05 per-band density law: silhouette coverage/gap vs the recorded baseline,
    # and zero repeated silhouettes per band. Judges the shipped scene (probe sets REEF_LOBE=0).
    ("reef-density", [PY, "tools/fish-render/scenery/reef_density_probe.py"], 300),
    # REEF-05 item 6: every graze/hide/cleaner/zone/station anchor must sit on the
    # shipped reef layers (source/reef_anchors.brs is generated, so this also
    # catches a layer change that left the anchors behind).
    ("reef-anchors", [PY, "tools/fish-render/scenery/reef_anchors.py", "--check"], 300),
    ("caustics", [PY, "tools/fish-render/scenery/caustics_gate.py"], 300),
    ("floor", [PY, "tools/fish-render/scenery/floor_gate.py"], 300),
    # Option A scenery sand-occlusion & boulder pinhole regression probe (selftest).
    ("scenery-sand-occlusion", [PY, "tools/webgl/pilot/scenery_sand_occlusion_probe.py", "--selftest"], 60),
    ("studio-assets", [PY, "tools/webgl/pilot/studio_asset_audit.py"], 120),
    # FISH-ART-01: the asset manifest must be current and every recorded file must resolve.
    # --selftest covers live tip + planted missing-sheet C2 refusal.
    ("asset-manifest", [PY, "tools/webgl/pilot/manifest_check.py", "--selftest"], 120),
    # snout/head fidelity laws (glb vs segmented photo). Quick mode = report-only:
    # the designed negative controls (un-morphed yellow_tang fails D/E/F, spotfin
    # law A, moorish law H/I) must not redden the suite; run the gate without
    # --report for the blocking verdict (pilot/GATES.md context).
    ("snout-profile", [PY, "tools/webgl/pilot/snout_profile_gate.py", "--report"], 300),
    # Report-only live census (--suite soft-exits without playwright/:8091). --selftest
    # first closes the SUITE BLIND SPOT (label printer + family-only refusal).
    ("reef-screen-density-selftest",
     [PY, "tools/webgl/pilot/reef_screen_density.py", "--selftest"], 60),
    ("reef-screen-density", [PY, "tools/webgl/pilot/reef_screen_density.py", "--suite"], 300),
    # REEF-09 / V-72: crossed fan cutout must be tracked (not /tmp/), sha256-pinned to the
    # measured V-66 rebuild, and the six mid+far places must stay cutout:true (near [3,26] scan).
    ("fan-card-asset", [PY, "tools/webgl/pilot/fan_card_asset_check.py", "--selftest"], 60),
    ("reef09-mid-fan", [PY, "tools/webgl/pilot/reef09_mid_fan_check.py", "--selftest"], 60),
    # REEF-09 / V-72=E close-out: post mid+far wiring density census (josh-desktop
    # measured tip cd128d7). Pins mid 3×8 + far 3×8 cutout tris and near [3,26]
    # FanCoralSkin holdout at 44998; live browser census stays hand-run.
    ("reef09-post-wire-density",
     [PY, "tools/webgl/pilot/reef09_post_wire_density_check.py", "--selftest"], 60),
    # FISH-ART-10 / V-75: regime-honest art-lane ledger for the 3 in-domain species.
    # Pins TURN2 head-on ratios (not the withdrawn MISCUT v64 fact-4 numbers) and
    # keeps MISCUT bannered as instrument artifact. Live eye_regime_pair QUICK wire
    # authorized Joshua lock 1a 2026-12-09: selftest = fixture plants; live = TURN2
    # x3 + MISCUT garibaldi/mandarin against shipped sheets (fail closed without
    # Pillow/scipy). stripebelly MISCUT stays fixture-pinned (host MemoryError);
    # desktop attestation: eye_regime_pair.py stripebelly_puffer. Paint/promotion
    # stay human-gated.
    ("fish-art10-regime-ledger",
     [PY, "tools/webgl/pilot/fish_art10_regime_ledger_check.py", "--selftest"], 60),
    ("fish-art10-regime-live",
     [PY, "tools/webgl/pilot/fish_art10_regime_ledger_check.py"], 180),
    # FISH-ART-03: hole/dust/clipping census close-out. Fixture forged-refusal first;
    # live sheet_holes/clip_rim re-run still reddens QUICK without --full fish_gate.
    # No fleet art rewrite; render_holes SILs + simulator-composite stay hand-run.
    ("fish-art03-holes-selftest",
     [PY, "tools/webgl/pilot/fish_art03_holes_census_check.py", "--selftest"], 60),
    ("fish-art03-holes-census",
     [PY, "tools/webgl/pilot/fish_art03_holes_census_check.py"], 120),
    # FISH-ART-03: simulator-composite hole/border-clip/depth-scale/night probe (selftest).
    ("fish-art03-composite", [PY, "tools/webgl/pilot/fish_art03_composite_probe.py", "--selftest"], 60),
    # FLEET-01 Hawaii palette census tip attestation (method v2, 24 species, frame 6).
    # Pins fleet_palette_census_v3.txt totals + open y/o+pink targets; live sheet
    # re-measure refuses silent pigment drift. V-74 B tone residue stays on
    # tone-fidelity; garibaldi display rename stays human-gated (not executed).
    ("fleet-palette-census",
     [PY, "tools/webgl/pilot/fleet_palette_census_check.py", "--selftest"], 120),

    # V-71 (SIGNED): 1.0 BL 3D floor + unconditional camera-aware lateral floor in fish.js.
    # Browser fusion visits re-measured the behaviour; these stages keep the SHIPPED SOURCE
    # and the fusion analysis from rotting silently (live browser probe stays hand-run).
    ("school-lateral-floor", [PY, "tools/webgl/pilot/school_lateral_floor_check.py"], 60),
    ("school-fusion-selftest", [PY, "tools/webgl/pilot/school_overlap_probe.py", "--selftest"], 60),
    # V-73 (SIGNED option A): fogged-exclusion AO wiring in main.js after addPass(gtao).
    # Pins depthWrite===false sheet exclusion + distance-fog AO patch, and attests the
    # measured v2 / shipped-wired fixtures (live browser probe stays hand-run).
    ("gtao-wire", [PY, "tools/webgl/pilot/gtao_wire_check.py"], 60),
    # GTAO horizon seam analysis plants (offline). Live --record stays system-python + :8091.
    ("gtao-horizon-seam-selftest",
     [PY, "tools/webgl/pilot/gtao_horizon_seam_probe.py", "--selftest"], 60),
    # Rest-step H1 mechanism plants (offline). Live arrival sampling stays system-python + :8091.
    ("rest-step-mechanism-selftest",
     [PY, "tools/webgl/pilot/rest_step_mechanism_probe.py", "--selftest"], 60),
    # V-68 (SIGNED option A): far reef sheet widened 120 -> 140 so its side edge leaves
    # the frame. Pins water.js bg_reef width=140 (120 is the silent edge-in-frame
    # regression) and attests the measured width-tolerance + camera-sweep fixtures
    # (live plane_edge_trace stays hand-run).
    ("far-reef-width", [PY, "tools/webgl/pilot/far_reef_width_check.py"], 60),
    # V-70 (SIGNED option A): pre-compensate backdrop uTop to 0x8630f0 so the
    # tone-mapped top band lands near authored violet (274.8 deg). Pins water.js
    # uTop=0x8630f0 (0x9b30f0 is the silent mauve regression) and attests
    # ceil_attest_v1.txt (live ceiling_hue_probe stays hand-run).
    ("ceiling-utop", [PY, "tools/webgl/pilot/ceiling_utop_check.py"], 60),
    # V-69 (SIGNED option B): soften topSun.shadow.intensity to 0.40 so mean
    # depth returns near the 2026 witness figure. Pins water.js intensity=0.40
    # (0.85 is the silent 23.3%-depth regression) and attests the measured
    # ladder in shadow_depth_audit_v1.txt (live shadow_depth_audit stays hand-run).
    ("shadow-intensity", [PY, "tools/webgl/pilot/shadow_intensity_check.py"], 60),
    # VERIFY-09 (SIGNED 2026-11-24): fog quad 0x6e98ad with
    # uMid == uLow == fog == background (seamless-horizon law). Pins water.js
    # uMid/uLow and main.js background/FogExp2 together so a silent split
    # cannot reintroduce a horizon seam without reddening the suite.
    ("fog-horizon", [PY, "tools/webgl/pilot/fog_horizon_check.py"], 60),
    # VERIFY-09 (SIGNED 2026-11-24): warm sand albedo 0xf7ddbe (delta 2).
    # Pins water.js sandMat MeshStandardMaterial color so a silent return to
    # pre-fix 0x74b3b0 cannot undo the signed tint without reddening the suite.
    ("sand-color", [PY, "tools/webgl/pilot/sand_color_check.py"], 60),
    # VERIFY-09 (SIGNED 2026-11-24): shaft amp 0.108 + lattice-v2 (deltas 3-4).
    # Pins water.js backdrop shaft paint and 5-column spacing/falloff so a
    # silent return to 0.045 / 3 columns cannot undo the signed god-ray
    # deltas without reddening the suite.
    ("shaft-lattice", [PY, "tools/webgl/pilot/shaft_lattice_check.py"], 60),
    # VERIFY-18 (SIGNED 2026-11-26): keep ±31° bank (drop ±16°). Pins fish.js
    # bankT = clamp(..., -0.55, 0.55) on the v·omega gain so a silent return
    # to ±0.28 (~±16°) cannot undo the signed cap without reddening the suite.
    # Fleet ±31° bank ART filming stays human-gated; this is the runtime clamp.
    ("bank-cap", [PY, "tools/webgl/pilot/bank_cap_check.py"], 60),
    # Witness-list living light / caustics (BOARD stamp + 2026-11-18/19 re-verify).
    # Pins water.js field amp/cfade/uCFExp + patchCausticField, fish-shader
    # uCaustic 0.93+0.14c + wet PhysicalMaterial, coralMat roughness 0.92, and
    # attests living_light_caustics_v1.txt. Live caustics_audit.js stays hand-run.
    ("living-light", [PY, "tools/webgl/pilot/living_light_check.py"], 60),
    # REEF-03 (measured 2026-11-19): scan de-light + albedo-as-height ban.
    # Pins coral.js scanDelit=1.0, bumpScale=0, textureLod mip-4 + gain
    # 0.45..2.2, and main.js tuneScanMaterial(m) so a silent return to
    # bumpScale>0 / scanDelit=0 cannot re-double scan shadows without
    # reddening the suite. Live delit A/B stays hand-run.
    ("scan-delight", [PY, "tools/webgl/pilot/scan_delight_check.py"], 60),
    # REEF-03 (measured 2026-11-19): sea-fan soft-body sway.
    # Pins coral.js famp=0.022 (2.2% of fan height), quadratic fsw height
    # profile, two-frequency X bend (0.55/0.6 + 1.31/0.4), and cross-axis
    # Z (0.41*0.5) so a silent return to rigid whole-mesh spin or a linear
    # height profile cannot re-slide the stalk without reddening the suite.
    # Live sway A/B stays hand-run; hero / far-fan cutouts stay human-gated.
    ("soft-life-sway", [PY, "tools/webgl/pilot/soft_life_sway_check.py"], 60),

    # FISH-MOVE-03: pin updateTailCadence effort-ratio literals in QUICK so a
    # silent rewrite of dash/fear/glide/calm/slow/floor constants reddens without
    # waiting on FULL fish-motion-laws (brs-node). Live ratio proof + CLEAN-ABORT
    # stay in fish_motion_laws.py; step-6 stroke art stays deferred (APPROVALS 17).
    ("fm03-cadence", [PY, "tools/sim/fm03_cadence_check.py"], 60),
    ("zip-art", [PY, "tools/webgl/pilot/zip_verify_art.py"], 300),

    # LEGEND-GATE-1: the fleet legend law had no check, and on 2026-12-02 that was measured -
    # 49 shipped sheets were promoted 19 h after the last legend while check_all --full was
    # 34/0. Content-hash attestation (not mtime), so it bites in every clone and worktree.
    # --suite = negative controls first (a stale/added/removed sheet, wrong cell law, old
    # schema), then the live verdict on this tree's bytes.
    ("legend", [PY, "tools/webgl/pilot/legend_gate.py", "--suite"], 120),
    # GAIT-1: the motion half of the legend gate is report-only, but its DETECTOR must keep its
    # teeth: positive control = the shipped fleet stays silent, negative controls = a blank cell,
    # a 40%-body-loss cell and an 85%-width frame are each named. Floors are calibrated to the
    # fleet's measured worst-clean values (0.918 opacity ratio, 8.1% width deviation), so loosening
    # them silently is a red here, not a shrug.
    ("gait-selftest", [PY, "tools/webgl/pilot/fleet_gait_strips.py", "--selftest"], 120),
    # V-74 option B (APPROVALS row 89, SIGNED 2026-12-08): fleet tone gate covers all 24 cruise
    # sheets; green_chromis out-of-band is PASS-with-waiver only while its sheet md5 matches the
    # pinned bytes. --selftest asserts CATALOG_N=24 + pin match + forged-md5 refusal, then runs
    # the fleet pass so coverage cannot silently drop back to 16.
    ("tone-fidelity", [PY, "tools/webgl/pilot/fish_photo_fidelity.py", "--selftest"], 180),
    # W4-RL: browser probes strip serve.py live-reload script so bus bumps never reload a measuring page.
    ("browser-reload-strip", [PY, "tools/webgl/pilot/browser_args.py", "--selftest"], 30),
    # Bank sidecar regression laws (2026-12-23): 2-cell dims, exact mirror, size continuity (w>=0.85 h>=0.70)
    # and pivot-center alignment (|dx| <= 3.5 px); selftest proves 5 planted negative classes convict.
    ("bank-art-selftest", [PY, "tools/webgl/pilot/bank_art_check.py", "--selftest"], 60),
    ("bank-art", [PY, "tools/webgl/pilot/bank_art_check.py"], 60),
    # LIB-01 / ROKU-03: Whole-channel RAM budget audit and selftest (positive + negative control)
    ("ram-budget", [PY, "tools/webgl/pilot/ram_budget_audit.py", "--selftest"], 120),
    # LIB-01: Master species library manifest builder and selftest (positive + negative controls)
    ("lib-manifest", [PY, "tools/webgl/pilot/lib_manifest_build.py", "--selftest"], 120),
    # LIB-02: Resumable downloader and checksum fallback harness (positive + negative controls)
    ("lib-downloader", [PY, "tools/webgl/pilot/lib_downloader_sim.py", "--selftest"], 120),
    # PKG-determinism (incident 2026-11-24: same content, different zip md5 across trees made the
    # v34 witness ambiguous). In-memory only — writes nothing, cannot re-bake dist (packaging law).
    ("pkg-determinism", [PY, "tools/package.py", "--selftest-deterministic"], 120),
    # LIFE-RUNTIME-PARK: generated burrow anchors must survive every scenery
    # change, and the parked creature fleet must stay parked in shipped bytes
    ("creature-anchors", [PY, "tools/fish-render/scenery/creature_anchors.py", "--check"], 300),
    ("creature-gate", [PY, "tools/creature_gate.py"], 120),
    # V-30: locks the species_eviction_gate contract (four evicted species, 8,419KiB over)
    # against the committed night fixture. The GATE itself is deliberately not wired: its
    # fixture records an OPEN defect, so a hard gate would redden the suite before the
    # human verdict on V-30 (a)-(d). The selftest asserts the gate still fails as recorded.
    ("species-eviction-selftest", [PY, "tools/webgl/pilot/species_eviction_gate_selftest.py"], 120),
    # LAW FIX 2026-11-30: this regression has existed since the v0.25.25 round but was
    # never wired into the suite, so the stale-report cell law rotted silently through the
    # F12 frame diet (it asserted a 12x110-cell sheet could not exist; it now ships).
    ("bake-contract", [PY, "tools/webgl/pilot/test_bake_contract.py"], 60),
    # The F12 diet exposed the same literal-24 in 11 tools; this locks the single derived law.
    # Negative control demonstrated 2026-11-30: a re-introduced `// 24` names file and line.
    ("frames-law-selftest", [PY, "tools/webgl/pilot/frames_law_selftest.py"], 60),
    # The hub is the human's only window on verdict evidence. Found 2026-11-30: text digests
    # were dropped from cards entirely, and 4 qualified citations resolved to the WRONG FILE
    # (a basename collision served another round's digest; 3 gate scripts came from a frozen
    # sandbox copy under shots/). This locks cited-path-wins and reports vanished evidence.
    ("hub-evidence", [PY, "tools/review_page_selftest.py"], 120),
    # REL-06: 100% of shipped PNGs + LIB-01 manifest assets must map to documented,
    # Store-compatible licenses in CREDITS.md/REFERENCES.md/NOTICE.md with clean-room guard.
    ("provenance-audit", [PY, "tools/provenance_audit.py", "--selftest"], 120),
    # REL-01: shipped dirs free of stray files, active gates free of deprecated/archived
    # imports, tracked files free of leaked credentials/tokens.
    ("repo-hygiene", [PY, "tools/repo_hygiene.py", "--selftest"], 60),
    # REL-02: Roku Store <= 3.9 MB starter archive determinism, starter-roster contract,
    # and overflow negative control (in-memory, writes nothing to dist/).
    ("store-pkg-selftest", [PY, "tools/package.py", "--store", "--selftest"], 120),
    # REL-05: official icon/splash pixel sizes and the 250 KiB budget. --check
    # never rewrites the PNGs.
    ("store-branding", [PY, "tools/store_branding.py", "--check"], 60),
    # ROKU-03: soak digest selftest + v0.25.47 fixture pin + recorder CLI hygiene
    # (--out alias / unknown-flag refusal) + promoted rearm-watcher selftest.
    # Device-down safe — never opens the console socket. Measured gap 2026-12-08:
    # digest --selftest existed since 002e7e2 but was unwired; runbook quoted --out
    # while the recorder only accepted --log and hung on unknown flags.
    ("roku03-soak-hygiene", [PY, "tools/sim/roku03_soak_hygiene_check.py"], 60),
    # ROKU-05 (V-36): multi-retire sweep arithmetic law (<= 37 MiB target, floor 4 live).
    ("v36-multiretire", [PY, "tools/sim/v36_multiretire_law.py"], 60),
    # ROKU-05 (D-kimi): light-bucket rebuild (replaces) jobs also run V-36 sweep (brs-node + NCs).
    ("rok05-rebuild-budget", [PY, "tools/sim/rok05_rebuild_budget_law.py"], 240),
    # FISH-MOVE / cleaner wrasse: source contracts across modularized fish_behavior.brs,
    # reef_anchors.brs (Option A 5 waypoints), main.brs, fish_catalog.brs + 8 negative controls.
    ("cleaner-behavior", [PY, "tools/sim/cleaner_behavior_test.py"], 60),
    # REL-03: preflight positive + 7 Static Analysis / Req 4.5 negative controls.
    ("preflight-selftest", [PY, "tools/preflight.py", "--selftest"], 60),
    # REL-04: static SceneGraph / V-48 credits-overlay focus law + on-TV credit
    # tokens (no brs-node). Live registry/decision proof stays on --release
    # `settings` so QUICK does not grow an extra registry boot.
    ("settings-selftest", [PY, "tools/sim/settings_test.py", "--selftest"], 60),
    # LIB-01 / REL-02: deterministic HTTPS CDN bundle exporter. Hard-pins
    # host-independent SOURCE sheet bytes (2,878,088 B / source_sha12
    # 6106a56080ad); Linux optimize pin (2,780,948 B / sha12 6e2fc04e5722) is
    # soft ATTENTION on Pillow host drift so Windows QUICK stays honest.
    ("lib-cdn-bundle", [PY, "tools/lib_cdn_bundle.py", "--selftest"], 120),
    # LIB-02: dormant-path source contracts (libBaseUrl()="", gated RunScreenSaver
    # spike, libSpikeRun empty-base return). QUICK pin so a silent enablement
    # reddens without waiting on FULL lib02-s3b-sim / brs-node. No S3b-dev, no CDN host.
    ("lib-dormant-contract", [PY, "tools/sim/lib_dormant_contract.py"], 60),
    # REL-07: read-only Release Candidate readiness gate (8/8 checks + negative controls).
    ("rc-preflight", [PY, "tools/rc_preflight.py", "--selftest"], 120),
    # FISH-ART-02: synthetic GLB COLOR_0 & injectFishShader uniform-wiring selftest.
    ("fin-coverage-selftest", [PY, "tools/webgl/pilot/fish_fin_coverage.py", "--selftest"], 60),
    # REEF-08: plant sway strobe/occlusion/RAM probe positive + negative controls.
    ("plant-motion-selftest", [PY, "tools/fish-render/scenery/plant_motion_probe.py", "--selftest"], 60),
    # REEF-08: 32f@9.6fps art re-bake readiness checklist (tooling only). Pins the
    # story recipe + smooth-surge baker + probe floors + mixed-fps unlock + named
    # promotion-gate tools. Does NOT re-bake scenery; art/placement stay human-gated.
    ("reef08-bake-readiness",
     [PY, "tools/webgl/pilot/reef08_bake_readiness_check.py"], 60),
    # REEF-06e / VERIFY-16: reef-base dark-pocket probe positive + negative controls.
    ("reefbase-void-selftest", [PY, "tools/webgl/pilot/reefbase_void_recheck.py", "--selftest"], 60),
    # V-16 / REEF-06e Option A flank-overhang baseline (no art lift): middle sand
    # clean 0.13%; crushed <luma 25 pockets in flank overhangs 7.14%/10.72%.
    # Fixture forged-refusal first; live scenery re-measure still follows.
    # Shadow-floor / art lift stays human-gated.
    ("reefbase-void-flank-selftest",
     [PY, "tools/webgl/pilot/reefbase_void_flank_check.py", "--selftest"], 60),
    ("reefbase-void-flank",
     [PY, "tools/webgl/pilot/reefbase_void_flank_check.py"], 120),
    # REEF-07 alpha² seam model plants (cliff vs smoothstep). Live pair capture stays hand-run.
    ("reef07-seam-pair-selftest",
     [PY, "tools/webgl/pilot/reef07_seam_pair.py", "--selftest"], 60),
    # V-44/V-50 / FISH-ART-10: strict geometric halo legality (RING_BG_MAX=0.00 per VERIFY-50; the
    # retired 0.50 only separates NO_LEGAL_SPOT - the rule's limit - from FAIL) + 13 eye-law
    # positive/negative controls.
    ("eye-aim-selftest", [PY, "tools/webgl/pilot/eye_readability_selftest.py"], 120),
    # Eye-anchor neighbourhood attestation / box / sweep-line plants (offline). Live neighbourhood stays hand-run.
    ("eye-anchor-neighbourhood-selftest",
     [PY, "tools/webgl/pilot/eye_anchor_neighbourhood.py", "--selftest"], 120),
    # VERIFY-50: offline pin that strict vs retired halo floors still diverge on a planted flip.
    # Live fleet sheet compare stays hand-run (`eye_halo_floor_check.py` with no flag).
    ("eye-halo-floor-selftest",
     [PY, "tools/webgl/pilot/eye_halo_floor_check.py", "--selftest"], 60),
    # turn2 G7 leak law offline (exact V2 set / planted leak / missing sheet). Live G1-G8 stays FULL.
    ("turn2-selftest", [PY, "tools/webgl/pilot/turn2_check.py", "--selftest"], 60),
    # IDENTITY-MARK: offline pre-v24 washed spotfin control + live-cleaner discrimination.
    # Full fleet retention stay FULL identity-marks.
    ("identity-mark-selftest",
     [PY, "tools/webgl/pilot/identity_mark_check.py", "--selftest"], 120),
    # v1 parity: offline rejected-yellow control + v22 incident detector (FULL fleet stays v1-parity).
    ("v1-parity-selftest",
     [PY, "tools/webgl/pilot/v1_parity_check.py", "--selftest"], 120),
    # turn2 pacing EXIT law offline plant (no brs-node). Live capture stays hand-run / --log.
    ("turn2-pacing-selftest",
     [PY, "tools/webgl/pilot/turn2_pacing_check.py", "--selftest"], 60),
    # Frozen-frame GTAO-stale refute: offline fixture pin (no playwright / :8091). Live re-record stays hand-run.
    ("frozen-frame-selftest",
     [PY, "tools/webgl/pilot/frozen_frame_staleness.py", "--selftest"], 60),
    # COORD-GATE-1 (protocol v2.3, INCIDENTS #11): every landing day must carry a dated journal line.
    ("coord-handoff", [PY, "tools/webgl/coord/handoff_check.py", "--since", "2026-12-01", "--selftest"], 60),
    # COORD-GATE-2 (protocol v2.4, INCIDENTS #17): an in-flight BOARD row must name its NEXT action, and a
    # row that names a COMMAND must keep moving (a `human word` lane is exempt from age by construction).
    # Convicts the defect handoff_check cannot see: a round that promised work and landed nothing.
    ("coord-stalled-lanes", [PY, "tools/webgl/coord/stalled_lane_check.py", "--selftest"], 60),
    # INCIDENTS #14: no tool may draw verdict evidence with a silent font fallback again. Static scan of
    # tracked tools; the defect it guards cost a day of legible sign-off assets at exit code 0.
    ("font-guard", [PY, "tools/webgl/pilot/panel_font.py", "--guard"], 60),
    # The guard's own teeth, as a stage: without this, a check_all-green suite could keep passing while
    # the guard stopped convicting anything (the selftest plants the unreadable-caption fake, the correct
    # draw site it must not touch, and re-checks four_defects.py against regrowth).
    ("font-guard-selftest", [PY, "tools/webgl/pilot/panel_font.py", "--selftest"], 60),
    # V-44 (2026-12-03): no fleet-evidence instrument may DEFAULT to a snapshot that is untracked. Static
    # AST scan, so the docstrings naming the old scratch path stay legal. That default put a superseded
    # verdict in front of the human: the replay was 14 of 21 species out of date and cited on a signed
    # card as "run it yourself", and every check in the chain returned 0.
    ("evidence-source-guard", [PY, "tools/webgl/pilot/evidence_source_guard.py", "--selftest"], 60),
    ("evidence-source-scan", [PY, "tools/webgl/pilot/evidence_source_guard.py"], 120),
    # V-44: the sheet the human actually reads. Ten planted-fake controls: a caption dragged into the
    # media block, a value column past the canvas edge, a painted-out cross arm, a cross with an arm off
    # the canvas, a transposed anchor coordinate, prose that ignores the verdict, and a stale snapshot.
    ("exhibit-selftest", [PY, "tools/webgl/pilot/eye_anchor_plain_exhibit.py", "--selftest"], 120),
    # INCIDENTS #15 / V-51 + V-48 lane-5 loud-failure law: offline loopback-only deploy_roku safety
    # (fresh zip, explicit build-word, ECP readback) + cleaner_behavior_test loud-fail controls (16/16).
    # V-62 SIGNED 2026-12-05 (queue walk): the human-verified eye anchor (the yellow-tang pupil from V-53)
    # had a checker that nothing ran. --selftest closes by checking the clean record against the real bytes,
    # so one stage guards both the record and the instrument (measured 0.10 s, slowest of five runs).
    ("eye-anchor-record", [PY, "tools/webgl/pilot/eye_anchor_record_check.py", "--selftest"], 60),
    # Row 73 SIGNED 2026-12-05 (queue walk, same precedent as V-62): guards the two classes that reached the
    # human while review_page --check stayed green - continuation lines that glue words in the rendered page,
    # and hub-offered commands that cannot run on the interpreter they name. --selftest plants one fake per
    # law (3/3 caught, incl. the field-boundary shape found in the scanner's own code). 0.39 s slowest of five.
    ("hub-text-integrity", [PY, "tools/hub_text_integrity.py", "--selftest"], 60),
    # Hub card number law (report-only). --selftest only — not ART-10 live suite wire.
    ("card-number-audit", [PY, "tools/webgl/pilot/card_number_audit.py", "--selftest"], 60),
    # VERIFY-53 pale-spot shape controls (report-only). Offline plants only — no art / no live pale-route wire.
    ("eye-pale-spot-selftest",
     [PY, "tools/webgl/pilot/eye_pale_spot_check.py", "--selftest"], 60),
    # Pale-eye instrument limit plants (report-only). Not pale-route / not ART-10 live.
    ("eye-pale-bake-loss-selftest",
     [PY, "tools/webgl/pilot/eye_pale_bake_loss.py", "--selftest"], 60),
    ("eye-pale-law-reach-selftest",
     [PY, "tools/webgl/pilot/eye_pale_law_reach.py", "--selftest"], 60),
    ("eye-pale-anchor-picker-selftest",
     [PY, "tools/webgl/pilot/eye_pale_anchor_picker.py", "--selftest"], 60),
    # Periocular ring source-trace + anatomy classifier plants (report-only). Not V-61 paint.
    ("eye-ring-source-trace-selftest",
     [PY, "tools/webgl/pilot/eye_ring_source_trace.py", "--selftest"], 120),
    ("eye-ring-anatomy-selftest",
     [PY, "tools/webgl/pilot/eye_ring_anatomy.py", "--selftest"], 60),
    # SIGNOFF panel layout teeth (overprint / collision / silent font fallback). Offline plants only.
    ("evidence-panel-selftest",
     [PY, "tools/webgl/pilot/evidence_panel.py", "--selftest"], 60),
    # BEH-01 hardware soak classifier / compare() plants (offline). Live brs-node stays FULL beh01-activity.
    ("beh01-hardware-probe-selftest",
     [PY, "tools/webgl/pilot/beh01_hardware_probe.py", "--selftest"], 60),
    ("deploy-safety", [PY, "tools/sim/deploy_safety_test.py"], 60),
]
FULL = [
    # FISH-ART-02: live studio-map fin-coverage (GLB host). Soft path: host without GLBs should not hard-red QUICK.
    ("fin-coverage-live", [PY, "tools/webgl/pilot/fish_fin_coverage.py"], 300),
    ("fish-gate", [PY, "tools/webgl/pilot/fish_gate.py", "--photo"], 2400),
    ("turn2", [PY, "tools/webgl/pilot/turn2_check.py"], 600),
    ("identity-marks", [PY, "tools/webgl/pilot/identity_mark_check.py"], 600),
    ("v1-parity", [PY, "tools/webgl/pilot/v1_parity_check.py"], 600),
    # LIB-02-S1/S2: BrightScript SHA-256 + fetcher core proven byte-exact under
    # brs-node (npx stages -> full tier per the runbook's brs-node convention).
    ("sha256-brs", [PY, "tools/sim/sha256_brs_test.py"], 300),
    ("lib-fetch-brs", [PY, "tools/sim/lib_fetch_test.py"], 300),
    # FISH-MOVE-02/03/07/08: deterministic brs-node law suite over source/fish_behavior.brs.
    ("fish-motion-laws", [PY, "tools/sim/fish_motion_laws.py"], 300),
    # BEH-01: brs-node day/night activity law proving all 9 diagnostics counters + 10 negative controls.
    ("beh01-activity", [PY, "tools/sim/beh01_activity_law.py"], 300),
    # REEF-04 / REEF-08: deterministic brs-node law suite over source/environment.brs + sway.
    ("environment-laws", [PY, "tools/sim/environment_laws.py"], 300),
    # LIB-01 / LIB-02: end-to-end cachefs/manifest/SHA-256 brs-node suite over source/lib_*.brs.
    ("lib-e2e", [PY, "tools/sim/lib_e2e_test.py"], 300),
    # LIB-02-S3b: dormant downloader spike & flag-off boot witness under brs-node.
    ("lib02-s3b-sim", [PY, "tools/sim/lib02_s3b_sim.py"], 300),
]


def tail(text, n=600):
    text = (text or "").strip()
    return text[-n:] if text else ""


def run_stage(name, cmd, timeout):
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
        out, err = r.stdout, r.stderr
        code = r.returncode
    except subprocess.TimeoutExpired:
        out, err, code = "", "timeout after %ss" % timeout, 124
    dt = time.time() - t0
    status = "PASS" if code == 0 else "FAIL"
    line = "[%s] %-24s %5.1fs  %s" % (status, name, dt, " ".join(cmd[:2]))
    with _PRINT_LOCK:
        print(line, flush=True)
        if code != 0:
            print(tail(out + "\n" + err), flush=True)
    return name, status, dt, code


def run_stages(stages, jobs):
    """Run declared stages sequentially (jobs=1) or via LPT ThreadPoolExecutor.

    Stages listed in SERIAL_STAGES run strictly sequentially after the parallel
    pool drains. Returned list preserves the exact declared order of `stages`.
    """
    if jobs <= 1 or len(stages) <= 1:
        return [run_stage(*s) for s in stages]

    results = [None] * len(stages)
    parallel_items = []
    serial_items = []
    for idx, stage in enumerate(stages):
        if stage[0] in SERIAL_STAGES:
            serial_items.append((idx, stage))
        else:
            parallel_items.append((idx, stage))

    # Longest-processing-time first so slow stages never start at the tail end.
    fallback_rank = len(HEAVY_STAGES)
    parallel_ordered = sorted(
        parallel_items,
        key=lambda item: (HEAVY_RANK.get(item[1][0], fallback_rank), item[0]),
    )

    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        fut_to_idx = {
            pool.submit(run_stage, *stage): idx
            for idx, stage in parallel_ordered
        }
        for fut in concurrent.futures.as_completed(fut_to_idx):
            results[fut_to_idx[fut]] = fut.result()

    for idx, stage in serial_items:
        results[idx] = run_stage(*stage)

    return results


def package_twice():
    """The release law: package twice and the two zips must be byte-identical."""
    hashes = []
    for i in (1, 2):
        t0 = time.time()
        r = subprocess.run([PY, "tools/package.py"], cwd=ROOT, capture_output=True, text=True, timeout=900)
        if r.returncode != 0:
            print("[FAIL] %-14s %5.1fs  package run %d\n%s" % ("package", time.time() - t0, i, tail(r.stdout + r.stderr)))
            return "package", "FAIL", time.time() - t0, r.returncode
        z = os.path.join(ROOT, "dist", "aquarium.zip")
        hashes.append(hashlib.sha256(open(z, "rb").read()).hexdigest())
    same = hashes[0] == hashes[1]
    print("[%s] %-14s        two runs: %s" % ("PASS" if same else "FAIL", "package", "byte-identical" if same else "DIFFER"))
    return "package", "PASS" if same else "FAIL", 0.0, 0 if same else 1


def brs_sim():
    """Runtime boot witness on the SIM build (the production zip is
    screensaver-only, so brs-node can only ever run the --sim package).
    Fails on a BrightScript crash and on a missing boot line - a silent
    N/A here once hid a main.brs startup crash (DECISION-LOG 2026-11-20)."""
    t0 = time.time()
    entry = os.path.join(ROOT, "tools", "sim", "web", "sim_entry.brs")
    if not os.path.isfile(entry):
        print("[N/A ] %-14s %5.1fs  no sim_entry.brs; witness on device :8087" % ("brs-sim", time.time() - t0))
        return "brs-sim", "N/A", time.time() - t0, 0
    p = subprocess.run([PY, "tools/package.py", "--sim"], cwd=ROOT,
                       capture_output=True, text=True, timeout=240)
    if p.returncode != 0:
        print("[FAIL] %-14s %5.1fs  package --sim failed" % ("brs-sim", time.time() - t0))
        return "brs-sim", "FAIL", time.time() - t0, p.returncode
    # a healthy channel loop never exits: boot witness = run to the timeout,
    # PASS iff the aquarium boot line printed and no BrightScript crash did.
    # Prefer local node + brs.cli.js when installed (avoids cmd.exe wrapper and
    # works offline); fall back to npx.cmd/npx. Tree-kill on timeout so
    # orphaned grandchildren on Windows cannot hold stdout pipes open forever.
    local_cli = os.path.join(ROOT, "node_modules", "brs-node", "bin", "brs.cli.js")
    node_bin = shutil.which("node.exe") or shutil.which("node")
    if os.path.isfile(local_cli) and node_bin:
        cmd = [node_bin, local_cli, "dist/aquarium.zip", "-a", "60"]
    else:
        npx = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
        cmd = [npx, "-y", "brs-node", "dist/aquarium.zip", "-a", "60"]
    try:
        popen_kw = dict(cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if os.name != "nt":
            popen_kw["start_new_session"] = True
        proc = subprocess.Popen(cmd, **popen_kw)
        try:
            stdout, stderr = proc.communicate(timeout=45)
        except subprocess.TimeoutExpired:
            if os.name == "nt":
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                import signal
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            try:
                stdout, stderr = proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                stdout, stderr = "", ""
        out = (stdout or "") + (stderr or "")
    except FileNotFoundError:
        print("[N/A ] %-14s %5.1fs  npx/brs-node unavailable" % ("brs-sim", time.time() - t0))
        return "brs-sim", "N/A", time.time() - t0, 0
    booted = "[aquarium] v" in out
    crashed = "EXIT_BRIGHTSCRIPT_CRASH" in out or "No entry point" in out
    status = "PASS" if booted and not crashed else "FAIL"
    print("[%s] %-14s %5.1fs  booted=%s crashed=%s" % (status, "brs-sim", time.time() - t0, booted, crashed))
    if status != "PASS":
        print(tail(out))
        if not out.strip():
            # Measured 2026-11-30 (post power cycle, router still down): the stage burned its
            # whole timeout and captured NOTHING - `npx -y` resolves brs-node through the npm
            # registry, so an offline host stalls it before the engine prints a single line.
            # The channel booted fine when the same zip was run by hand. Diagnostic only: the
            # gate still FAILS, because a silent stage is never a pass.
            print("       (no output at all: brs-node is fetched through the npm registry, so "
                  "an offline host stalls this stage with an empty capture. Check the network, "
                  "or re-run with a larger --timeout; a manual `npx -y brs-node dist/aquarium.zip` "
                  "that prints the boot line proves the channel is not at fault.)")
    subprocess.run([PY, "tools/package.py"], cwd=ROOT, capture_output=True, timeout=240)
    return "brs-sim", status, time.time() - t0, 0 if status == "PASS" else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true",
                    help="clean-clone CI mode: run all QUICK stages that do not require gitignored local studio assets")
    ap.add_argument("--full", action="store_true", help="include the fish gate, turn/identity/parity, package and brs-node")
    ap.add_argument("--release", action="store_true",
                    help="--full plus Store preflight and the settings sim")
    ap.add_argument("--deploy", action="store_true",
                    help="ROKU-01 blocking pre-upload gate: quick stages + deterministic "
                         "package + brs-node boot witness (mandatory) + zip-vs-tree recheck")
    ap.add_argument("--timeout", type=int, default=0, help="override every stage timeout")
    ap.add_argument("-j", "--jobs", type=int, default=DEFAULT_JOBS,
                    help="max parallel stage workers (default: %d; use 1 for strict sequential)" % DEFAULT_JOBS)
    args = ap.parse_args()
    if args.release:
        args.full = True
    jobs = max(1, args.jobs)

    if args.ci and not args.full and not args.deploy:
        stages = [s for s in QUICK if s[0] not in CI_SKIP_STAGES]
        mode = "ci"
    else:
        stages = QUICK + (FULL if args.full else [])
        mode = "release" if args.release else ("full" if args.full else "quick")
    if args.timeout:
        stages = [(n, c, args.timeout) for n, c, _ in stages]
    # The header must count what actually RUNS. The package/brs-sim pair, and the
    # release and deploy tails, are appended to `results` below the run loop, so a bare
    # len(stages) lied: measured 2026-12-05, a --full run printed "58 stages" and then
    # reported 60. That same line is what fooled a wait loop grepping `^check_all: `,
    # which started a second suite inside a live one and reddened lib02-s3b-sim on a
    # port the first run still held. If a branch below gains a stage, update `extra`.
    extra = (2 if args.full else 0) + (3 if args.release else 0) + (3 if args.deploy else 0)
    declared = len(stages) + extra
    print("check_all: %s mode, %d stages, jobs=%d, python=%s" % (mode, declared, jobs, PY), flush=True)
    results = run_stages(stages, jobs)
    if args.full:
        results.append(package_twice())
        results.append(brs_sim())
    if args.release:
        results.append(run_stage("store-preflight", [PY, "tools/preflight.py", "--store"], 180))
        results.append(run_stage("settings", [PY, "tools/sim/settings_test.py"], 120))
        # Offline store boot is release-only. QUICK already runs the in-memory
        # size/roster selftest; this adds the brs-node boot B recorded by hand.
        results.append(run_stage("store-boot",
                                 [PY, "tools/package.py", "--store", "--selftest", "--boot"], 240))
    if args.deploy:
        # ROKU-01 order: gates on the tree -> deterministic production build ->
        # local-engine boot witness -> verify the REBUILT zip still equals the
        # tree (the stale-bytes class this story was born from).
        results.append(package_twice())
        name, status, dt, code = brs_sim()
        if status == "N/A":
            print("[FAIL] %-14s the deploy gate REQUIRES a local BrightScript "
                  "engine (brs-node via npx) - never deploy blind from a machine "
                  "that cannot compile" % name)
            status, code = "FAIL", 1
        results.append((name, status, dt, code))
        results.append(run_stage("zip-current",
                                 [PY, "tools/webgl/pilot/zip_verify_art.py"], 300))
        data = open(os.path.join(ROOT, "dist", "aquarium.zip"), "rb").read()
        print("deploy identity: dist/aquarium.zip %d B sha256 %s"
              % (len(data), hashlib.sha256(data).hexdigest()))

    fails = [r for r in results if r[1] == "FAIL"]
    if len(results) != declared:
        # Tripwire: the count above is hand-maintained against the branches below, so
        # drift is possible. A suite that miscounts its own stages cannot be quoted as
        # evidence, so make it red rather than merely wrong.
        print("\n[FAIL] count                the header declared %d stages, %d ran - fix the "
              "count, not the tree" % (declared, len(results)))
        fails.append(("count", "FAIL", 0.0, 1))
    print("\n%-24s %-5s %s" % ("stage", "state", "time"))
    for name, status, dt, _ in results:
        print("%-24s %-5s %5.1fs" % (name, status, dt))
    print("\ncheck_all: %s (%d pass, %d fail, %d n/a)" % (
        "PASS" if not fails else "FAIL",
        sum(1 for r in results if r[1] == "PASS"),
        len(fails),
        sum(1 for r in results if r[1] == "N/A")))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
