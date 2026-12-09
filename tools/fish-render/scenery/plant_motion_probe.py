#!/usr/bin/env python3
"""plant_motion_probe.py - REEF-08 measured diagnosis and quality gate for scenery plants.

Measures the ACTUAL shipped plant sprite sheets and placements under images/scenery/
against both motion-smoothness and Option-A compositing laws:

  M1 TEMPORAL STROBE    Effective playback fps, frame hold (ms / 60fps ticks), tip
                        centroid span, max single-frame tip jump (px and % of span),
                        and max consecutive-frame silhouette churn (% opaque flips).
  M2 BASE STABILITY     Rooted base centroid drift across the loop (REEF-03 law:
                        soft life bends without sliding its base).
  M3 FRINGE / CLIPPING  Semi-transparent edge-vs-core luma ratio (bright cutout halo)
                        and frame-boundary opaque pixel clipping (L/R/T/B).
  M4 LAYER OCCLUSION    Per-instance occlusion by foreground/mid layers drawn above
                        the plant's slot (catches Option-A mid_reef burying behind_mid
                        limu_b instances from above).
  M5 CLOCK DECORREL     Per-sheet instance rate/phase diversity (mirrors sway_rate_test
                        S5; catches locked identical-rate clones).
  M6 RAM BUDGET         Exact decoded RGBA bytes of all plant sheets vs the existing
                        2.44 MiB (2,560,192 B) plant budget.

Usage:
  python tools/fish-render/scenery/plant_motion_probe.py              # report on shipped bytes (exit 0)
  python tools/fish-render/scenery/plant_motion_probe.py --strict     # gate mode (exit 1 if any law fails)
  python tools/fish-render/scenery/plant_motion_probe.py --json       # machine-readable JSON report
  python tools/fish-render/scenery/plant_motion_probe.py --selftest   # positive + negative controls (exit 0 iff both behave as expected)
"""
import argparse
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SCENERY_DIR = os.path.join(ROOT, "images", "scenery")

# Calibrated REEF-08 motion & compositing thresholds:
LAW_MIN_FPS = 8.0                 # >= 8 fps (<= 125 ms hold; shipped is 4.8 fps / 208 ms)
LAW_MAX_TIP_JUMP_PX = 3.5         # max single-frame tip centroid jump (shipped up to 11.51 px)
LAW_MAX_SIL_CHURN_PCT = 32.0      # max opaque silhouette flip % in one step (shipped up to 44.1%)
LAW_MAX_BASE_DRIFT_PX = 1.5       # rooted base centroid span across full loop
LAW_MAX_HALO_RATIO = 1.15         # edge-alpha mean luma / core mean luma (shipped limu_a 1.23)
LAW_MAX_OCCLUSION_PCT = 50.0      # max fraction of an instance hidden by layers drawn above it
LAW_RAM_BUDGET_BYTES = 2560192    # 2.44 MiB current shipped decoded plant RAM ceiling


def measure_sheet_frames(frames, fps):
    """Compute motion, base-anchor, clipping, and halo metrics on a list of RGBA uint8 arrays."""
    nfr = len(frames)
    fh, fw = frames[0].shape[:2]
    xs_grid = np.arange(fw, dtype=np.float64)[None, :]

    top_cx, bot_cx = [], []
    for fr in frames:
        a = fr[..., 3].astype(np.float64) / 255.0
        ys, xs = np.nonzero(a > 0.1)
        if len(ys) == 0:
            top_cx.append(fw / 2.0)
            bot_cx.append(fw / 2.0)
            continue
        ymin, ymax = int(ys.min()), int(ys.max())
        h_span = max(1, ymax - ymin)
        top_m = a[ymin:ymin + max(1, int(h_span * 0.25)), :]
        bot_m = a[ymax - max(1, int(h_span * 0.15)):ymax + 1, :]
        top_cx.append(float((top_m * xs_grid).sum() / max(top_m.sum(), 1e-6)))
        bot_cx.append(float((bot_m * xs_grid).sum() / max(bot_m.sum(), 1e-6)))

    top_steps = [abs(top_cx[(i + 1) % nfr] - top_cx[i]) for i in range(nfr)]
    bot_steps = [abs(bot_cx[(i + 1) % nfr] - bot_cx[i]) for i in range(nfr)]
    top_span = float(max(top_cx) - min(top_cx))
    bot_span = float(max(bot_cx) - min(bot_cx))

    step_mads, sil_churns = [], []
    for i in range(nfr):
        f0 = frames[i].astype(np.float64)
        f1 = frames[(i + 1) % nfr].astype(np.float64)
        u = (f0[..., 3] > 20) | (f1[..., 3] > 20)
        if u.any():
            step_mads.append(float(np.abs(f1[u, :3] - f0[u, :3]).mean()))
            sil_churns.append(float(((f0[..., 3] > 128) != (f1[..., 3] > 128)).sum() / u.sum()))
        else:
            step_mads.append(0.0)
            sil_churns.append(0.0)

    clip_l = max(int((fr[:, 0, 3] > 20).sum()) for fr in frames)
    clip_r = max(int((fr[:, -1, 3] > 20).sum()) for fr in frames)
    clip_t = max(int((fr[0, :, 3] > 20).sum()) for fr in frames)
    clip_b = max(int((fr[-1, :, 3] > 20).sum()) for fr in frames)

    fr0 = frames[0].astype(np.float64)
    edge = (fr0[..., 3] > 10) & (fr0[..., 3] < 200)
    core = fr0[..., 3] >= 200
    w_lum = np.array([0.2126, 0.7152, 0.0722])
    edge_lum = float((fr0[edge, :3] @ w_lum).mean()) if edge.any() else 0.0
    core_lum = float((fr0[core, :3] @ w_lum).mean()) if core.any() else 0.0
    halo_ratio = edge_lum / max(core_lum, 1.0)

    max_tip_step = float(max(top_steps))
    worst_step_idx = int(np.argmax(top_steps))
    max_churn_pct = float(max(sil_churns) * 100.0)

    return {
        "frame_w": fw,
        "frame_h": fh,
        "frames": nfr,
        "fps": float(fps),
        "hold_ms": round(1000.0 / max(fps, 1e-6), 1),
        "hold_60hz_frames": round(60.0 / max(fps, 1e-6), 2),
        "cycle_s": round(nfr / max(fps, 1e-6), 3),
        "decoded_bytes": fw * fh * nfr * 4,
        "top_cx_span_px": round(top_span, 2),
        "top_max_step_px": round(max_tip_step, 2),
        "top_max_step_pct_span": round(100.0 * max_tip_step / max(top_span, 1e-6), 1),
        "top_worst_transition": "f%02d->f%02d" % (worst_step_idx, (worst_step_idx + 1) % nfr),
        "top_mean_step_px": round(float(np.mean(top_steps)), 2),
        "bot_cx_span_px": round(bot_span, 2),
        "bot_max_step_px": round(float(max(bot_steps)), 2),
        "step_rgb_mad_mean": round(float(np.mean(step_mads)), 1),
        "step_rgb_mad_max": round(float(max(step_mads)), 1),
        "sil_churn_mean_pct": round(float(np.mean(sil_churns) * 100.0), 1),
        "sil_churn_max_pct": round(max_churn_pct, 1),
        "edge_clip_lrtb": [clip_l, clip_r, clip_t, clip_b],
        "edge_luma": round(edge_lum, 1),
        "core_luma": round(core_lum, 1),
        "halo_ratio": round(halo_ratio, 2),
    }


def analyze_scenery(scenery_dir=SCENERY_DIR):
    """Run full REEF-08 analysis on a scenery directory containing manifest.json + PNGs."""
    man_path = os.path.join(scenery_dir, "manifest.json")
    with open(man_path, encoding="utf-8") as f:
        man = json.load(f)

    global_fps = float(man.get("sway", {}).get("fps", 3.5))
    sheets = {}
    sheet_frames_cache = {}
    total_plant_bytes = 0

    for name, sp in man.get("sprites", {}).items():
        p = os.path.join(scenery_dir, sp["file"])
        arr = np.asarray(Image.open(p).convert("RGBA"))
        fw, fh, nfr = int(sp["frame_w"]), int(sp["frame_h"]), int(sp["frames"])
        fps = float(sp.get("fps_hint", global_fps))
        frames = [arr[:, i * fw:(i + 1) * fw] for i in range(nfr)]
        sheet_frames_cache[name] = frames
        m = measure_sheet_frames(frames, fps)
        m["file"] = sp["file"]
        sheets[name] = m
        total_plant_bytes += m["decoded_bytes"]

    # Load static layers for occlusion audit
    layers = {}
    for lname in ("mid_reef", "fg_left", "fg_right", "sand_floor"):
        L = man.get("layers", {}).get(lname)
        if L is None:
            continue
        lp = os.path.join(scenery_dir, L["file"])
        if os.path.isfile(lp):
            layers[lname] = (L, np.asarray(Image.open(lp).convert("RGBA")))

    def layer_alpha_at(lname, sx, sy):
        if lname not in layers:
            return 0
        L, arr = layers[lname]
        lx, ly = int(round(sx - L["x"])), int(round(sy - L["y"]))
        if 0 <= lx < arr.shape[1] and 0 <= ly < arr.shape[0]:
            return int(arr[ly, lx, 3])
        return 0

    instances = []
    by_sheet_slot = {}
    for idx, ins in enumerate(man.get("instances", [])):
        sname = ins["sprite"]
        slot = ins["slot"]
        fr0 = sheet_frames_cache[sname][0]
        ys, xs = np.nonzero(fr0[..., 3] > 50)
        total_px = int(len(ys))
        occ_above = 0
        above_layers = []
        if slot == "behind_mid":
            above_layers = ["mid_reef", "fg_left", "fg_right"]
        elif slot == "front_mid":
            above_layers = ["fg_left", "fg_right"]

        if above_layers and total_px > 0:
            for yl, xl in zip(ys, xs):
                sx, sy = ins["x"] + int(xl), ins["y"] + int(yl)
                if any(layer_alpha_at(ln, sx, sy) > 128 for ln in above_layers):
                    occ_above += 1

        occ_pct = round(100.0 * occ_above / max(total_px, 1), 1)
        rec = {
            "index": idx,
            "sprite": sname,
            "slot": slot,
            "x": int(ins["x"]),
            "y": int(ins["y"]),
            "frame_offset": int(ins.get("frame_offset", 0)),
            "rate": float(ins.get("rate", 1.0)),
            "phase": float(ins.get("phase", 0.0)),
            "opaque_px": total_px,
            "occluded_above_px": occ_above,
            "occluded_above_pct": occ_pct,
        }
        instances.append(rec)
        by_sheet_slot.setdefault(sname, []).append(rec)

    # Decorrelation check: repeated sheets should not share identical (rate, phase)
    locked_pairs = []
    for sname, group in by_sheet_slot.items():
        if len(group) < 2:
            continue
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                if abs(group[i]["rate"] - group[j]["rate"]) < 1e-6:
                    locked_pairs.append("%s#[%d,%d](rate=%.3f)" % (
                        sname, group[i]["index"], group[j]["index"], group[i]["rate"]))

    # Evaluate laws
    laws = []
    # M1: strobe (only applies to sheets with substantial sway span >= 8 px; calm anemone exempt from min_fps)
    fps_fails = [n for n, m in sheets.items() if m["top_cx_span_px"] >= 8.0 and m["fps"] < LAW_MIN_FPS]
    jump_fails = [n for n, m in sheets.items() if m["top_max_step_px"] > LAW_MAX_TIP_JUMP_PX]
    churn_fails = [n for n, m in sheets.items() if m["sil_churn_max_pct"] > LAW_MAX_SIL_CHURN_PCT]
    laws.append(("M1_fps", not fps_fails,
                 "swaying sheets (span>=8px) below %.1f fps: %s" % (LAW_MIN_FPS, fps_fails or "none")))
    laws.append(("M1_tip_jump", not jump_fails,
                 "sheets exceeding %.1f px/step: %s" % (LAW_MAX_TIP_JUMP_PX, jump_fails or "none")))
    laws.append(("M1_sil_churn", not churn_fails,
                 "sheets exceeding %.1f%% churn/step: %s" % (LAW_MAX_SIL_CHURN_PCT, churn_fails or "none")))

    base_fails = [n for n, m in sheets.items() if m["bot_cx_span_px"] > LAW_MAX_BASE_DRIFT_PX]
    laws.append(("M2_base_anchor", not base_fails,
                 "sheets with base drift > %.1f px: %s" % (LAW_MAX_BASE_DRIFT_PX, base_fails or "none")))

    halo_fails = [n for n, m in sheets.items() if m["halo_ratio"] > LAW_MAX_HALO_RATIO]
    laws.append(("M3_cutout_halo", not halo_fails,
                 "sheets with edge/core luma > %.2f: %s" % (LAW_MAX_HALO_RATIO, halo_fails or "none")))

    occ_fails = ["[%d]%s(%.1f%%)" % (r["index"], r["sprite"], r["occluded_above_pct"])
                 for r in instances if r["occluded_above_pct"] > LAW_MAX_OCCLUSION_PCT]
    laws.append(("M4_occlusion", not occ_fails,
                 "instances >%.0f%% buried by upper layers: %s" % (LAW_MAX_OCCLUSION_PCT, occ_fails or "none")))

    laws.append(("M5_decorrelation", not locked_pairs,
                 "same-sheet instances with locked rates: %s" % (locked_pairs or "none")))

    laws.append(("M6_ram_budget", total_plant_bytes <= LAW_RAM_BUDGET_BYTES,
                 "decoded plant RAM %d B (%.2f MiB) vs budget %d B (%.2f MiB)" % (
                     total_plant_bytes, total_plant_bytes / (1024 * 1024),
                     LAW_RAM_BUDGET_BYTES, LAW_RAM_BUDGET_BYTES / (1024 * 1024))))

    return {
        "scenery_dir": os.path.relpath(scenery_dir, ROOT),
        "global_sway": man.get("sway", {}),
        "total_plant_bytes": total_plant_bytes,
        "total_plant_mib": round(total_plant_bytes / (1024 * 1024), 2),
        "sheets": sheets,
        "instances": instances,
        "locked_pairs": locked_pairs,
        "laws": [{"law": k, "pass": bool(ok), "detail": d} for k, ok, d in laws],
        "all_pass": all(ok for _, ok, _ in laws),
    }


def _synth_plant_frames(nfr, amp_px, smooth=True, fw=64, fh=80):
    """Generate a synthetic base-anchored swaying frond for selftest calibration."""
    frames = []
    yy, xx = np.mgrid[0:fh, 0:fw].astype(np.float64)
    hh = np.clip((fh - 2 - yy) / (fh - 4.0), 0.0, 1.0)
    for i in range(nfr):
        ph = 2.0 * math.pi * i / nfr
        if smooth:
            s = (math.sin(ph) + 0.14 * math.sin(2.0 * ph + 0.7)) / 1.08
        else:
            s = (math.sin(ph) + 0.35 * math.sin(2.0 * ph + 0.9) + 0.08 * math.sin(3.0 * ph + 2.1)) / 1.25
        cx = fw / 2.0 + amp_px * (hh ** 1.7) * s
        # 5 overlapping vertical fronds (matching real seagrass/limu blade width)
        a = np.zeros((fh, fw), dtype=np.float64)
        for off in (-12.0, -6.0, 0.0, 6.0, 12.0):
            dist = np.abs(xx - (cx + off * (0.4 + 0.6 * hh)))
            a = np.maximum(a, np.clip(1.0 - dist / 3.8, 0.0, 1.0))
        a[yy < 4] = 0.0
        a[yy > fh - 2] = 0.0
        fr = np.zeros((fh, fw, 4), dtype=np.uint8)
        fr[..., 0] = 75
        fr[..., 1] = 110
        fr[..., 2] = 55
        fr[..., 3] = np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8)
        frames.append(fr)
    return frames


def run_selftest():
    """Positive control (smooth 32f@9.6fps) MUST pass M1-M3; negative control (spiky 16f@4.8fps) MUST fail M1."""
    print("[selftest] 1. Positive control: synthetic smooth 32f @ 9.6 fps (amp=10 px)...")
    pos = measure_sheet_frames(_synth_plant_frames(32, amp_px=10.0, smooth=True), fps=9.6)
    pos_ok = (pos["fps"] >= LAW_MIN_FPS and pos["top_max_step_px"] <= LAW_MAX_TIP_JUMP_PX
              and pos["sil_churn_max_pct"] <= LAW_MAX_SIL_CHURN_PCT
              and pos["bot_cx_span_px"] <= LAW_MAX_BASE_DRIFT_PX
              and pos["halo_ratio"] <= LAW_MAX_HALO_RATIO)
    print("  %s pos: fps=%.1f max_step=%.2fpx churn=%.1f%% base_drift=%.2fpx halo=%.2f" % (
        "PASS" if pos_ok else "FAIL", pos["fps"], pos["top_max_step_px"],
        pos["sil_churn_max_pct"], pos["bot_cx_span_px"], pos["halo_ratio"]))

    print("[selftest] 2. Negative control: synthetic spiky 16f @ 4.8 fps (amp=18 px)...")
    neg = measure_sheet_frames(_synth_plant_frames(16, amp_px=18.0, smooth=False), fps=4.8)
    neg_caught = (neg["fps"] < LAW_MIN_FPS and neg["top_max_step_px"] > LAW_MAX_TIP_JUMP_PX
                  and neg["sil_churn_max_pct"] > LAW_MAX_SIL_CHURN_PCT)
    print("  %s neg: fps=%.1f max_step=%.2fpx churn=%.1f%% (all 3 M1 strobe laws tripped)" % (
        "PASS" if neg_caught else "FAIL", neg["fps"], neg["top_max_step_px"], neg["sil_churn_max_pct"]))

    print("[selftest] 3. Shipped bytes audit (REEF-08 promoted: all 8/8 laws must PASS)...")
    shipped = analyze_scenery(SCENERY_DIR)
    by_law = {row["law"]: row["pass"] for row in shipped["laws"]}
    # 2026-12-09: REEF-08 smooth 32f@9.6fps plant re-bake & Option-A placement promoted
    # (rebake_plants_reef08.py). Pin all 8/8 laws PASS on shipped bytes so motion strobe,
    # cutout halo, occlusion, locked rates, or RAM regressions fail immediately.
    shipped_ok = bool(shipped["all_pass"])
    passed_n = sum(1 for row in shipped["laws"] if row["pass"])
    print("  %s shipped REEF-08 signature: %d/%d laws pass (M1_fps=%s M1_jump=%s M1_churn=%s M2_base=%s M3_halo=%s M4_occ=%s M5_dec=%s M6_ram=%s)" % (
        "PASS" if shipped_ok else "FAIL", passed_n, len(shipped["laws"]),
        by_law["M1_fps"], by_law["M1_tip_jump"], by_law["M1_sil_churn"],
        by_law["M2_base_anchor"], by_law["M3_cutout_halo"], by_law["M4_occlusion"],
        by_law["M5_decorrelation"], by_law["M6_ram_budget"]))

    ok = pos_ok and neg_caught and shipped_ok
    print("plant_motion_probe --selftest:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def print_report(rep):
    print("REEF-08 Plant & Foliage Motion Probe (%s)" % rep["scenery_dir"])
    sw = rep["global_sway"]
    print("Global sway: mode=%s fps=%s frames=%s | Plant decoded RAM: %d B (%.2f MiB)" % (
        sw.get("mode"), sw.get("fps"), sw.get("frames"), rep["total_plant_bytes"], rep["total_plant_mib"]))
    print("\nSheets:")
    print("  %-10s %-11s %-8s %-8s %-9s %-10s %-9s %-7s %-6s" % (
        "sheet", "cell x nfr", "fps/hold", "span", "max_step", "worst_tr", "max_churn", "base_dx", "halo"))
    for name, m in rep["sheets"].items():
        print("  %-10s %3dx%-3dx%-2d  %4.1f/%3.0f  %5.2fpx  %5.2fpx   %-10s %5.1f%%    %4.2fpx  %.2fx" % (
            name, m["frame_w"], m["frame_h"], m["frames"], m["fps"], m["hold_ms"],
            m["top_cx_span_px"], m["top_max_step_px"], m["top_worst_transition"],
            m["sil_churn_max_pct"], m["bot_cx_span_px"], m["halo_ratio"]))
    print("\nInstances (Option-A layer occlusion & rate audit):")
    for r in rep["instances"]:
        print("  [%d] %-9s @%-10s pos=(%4d,%3d) rate=%5.3f off=%2d  occluded_above=%5.1f%% (%d/%d px)" % (
            r["index"], r["sprite"], r["slot"], r["x"], r["y"], r["rate"], r["frame_offset"],
            r["occluded_above_pct"], r["occluded_above_px"], r["opaque_px"]))
    print("\nLaws:")
    for row in rep["laws"]:
        print("  %-4s %-17s %s" % ("PASS" if row["pass"] else "FAIL", row["law"], row["detail"]))
    print("\nSummary: %s (%d/%d laws pass)" % (
        "PASS" if rep["all_pass"] else "DEFECTS PRESENT",
        sum(1 for r in rep["laws"] if r["pass"]), len(rep["laws"])))


def main():
    ap = argparse.ArgumentParser(description="REEF-08 plant motion & compositing probe")
    ap.add_argument("--scenery", default=SCENERY_DIR, help="Scenery directory (default: images/scenery)")
    ap.add_argument("--strict", action="store_true", help="Exit 1 if any law fails")
    ap.add_argument("--json", action="store_true", help="Print JSON report")
    ap.add_argument("--selftest", action="store_true", help="Run positive + negative controls")
    args = ap.parse_args()

    if args.selftest:
        return run_selftest()
    rep = analyze_scenery(args.scenery)
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        print_report(rep)
    if args.strict and not rep["all_pass"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
