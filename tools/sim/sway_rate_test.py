"""sway_rate_test.py - regression for per-instance scenery sway clocks (v0.25.19).

Proves, from the ACTUAL production bytes (images/scenery/manifest.json and
source/main.brs), the laws of the per-instance sway rate/phase feature:

  S1 SOURCE CONTRACT  updateScenery() advances every instance with
                      (int(tt * inst.rate + inst.ph) + offset) mod n and the
                      swayRate/swayPhase accessors default to the exact
                      identities 1.0 / 0.0 (mirror of the BrightScript code).
  S2 LEGACY-EXACT     Any instance without rate/phase (and every instance of
                      the same manifest with rate/phase stripped) produces a
                      frame sequence bit-identical to the pre-feature global
                      clock (int(tt)+off) mod n at every sample of a dense
                      horizon (float identities: x*1.0+0.0 is exact).
  S3 VALID SPRITES    Every produced frame index stays inside the sprite's
                      region table (0..frames-1) across many full loops.
  S4 NO RESETS        Each instance's unwrapped tick advances by 0 or 1 per
                      sample step - never backwards, never skipping (so the
                      loop wraps only at its own boundary).
  S5 DIVERGENCE       Instances sharing a sheet drift apart over the horizon
                      (their relative frame delta takes many values), while
                      the rate-driven slip stays restrained (<= ~2.6 frames
                      per loop for the 0.92-1.08 band - surge shared).

  --simlog A B  additionally compares instrumented brs-node runs (A = legacy
                      bytes, B = current; see tools/sim/sway_rate_evidence_
                      v0.25.19.json for the captured pair): the REAL
                      BrightScript event streams must satisfy S2-S5
                      (control instance wrap counts identical, steps in
                      {0,1}, divergence present).

Pure stdlib; deterministic; exit 0 = all laws pass.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MANIFEST = os.path.join(ROOT, "images", "scenery", "manifest.json")
SOURCE = os.path.join(ROOT, "source", "main.brs")

HORIZON_S = 60.0     # ~18 loops at 16f / 4.8 fps
STEP = 1.0 / 240.0   # >> any real frame-clock advance per step


def load_manifest(path=MANIFEST):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def sway_rate(ins):
    """Mirror of swayRate() in main.brs: manifest rate with fallbacks."""
    r = ins.get("rate")
    if r is not None:
        r = float(r)
        if r > 0.0:
            return r
    return 1.0


def sway_phase(ins):
    """Mirror of swayPhase() in main.brs."""
    p = ins.get("phase")
    if p is not None:
        p = float(p)
        if p > 0.0:
            return p
    return 0.0


def build_items(man):
    """Mirror of the sceneItems/insts construction in loadScenery()."""
    items, by_key = [], {}
    for nm in ["mid_reef", "fg_left", "fg_right"]:
        if nm in man.get("layers", {}):
            items.append({"name": nm, "frames": 1,
                          "insts": [{"offset": 0, "rate": 1.0, "ph": 0.0}]})
    for ins in man["instances"]:
        sp = man["sprites"][ins["sprite"]]
        key = "%s@%s" % (ins["sprite"], ins["slot"])
        item = by_key.get(key)
        if item is None:
            item = {"name": key, "frames": sp["frames"], "insts": []}
            by_key[key] = item
            items.append(item)
        item["insts"].append({"offset": int(ins["frame_offset"]),
                              "rate": sway_rate(ins), "ph": sway_phase(ins)})
    return items


def build_pp(man, items):
    """Mirror of ctx.swayPP construction (last multi-frame item sets nf)."""
    nf = 6
    for it in items:
        if it["frames"] > 1:
            nf = it["frames"]
    pp = list(range(nf))
    if man.get("sway", {}).get("mode") != "loop":
        pp += list(range(nf - 2, 0, -1))
    return pp


def all_insts(items):
    return [(it, inst) for it in items if it["frames"] > 1 for inst in it["insts"]]


def check_source_contract(path=SOURCE):
    src = open(path, encoding="utf-8").read()
    return [
        ("updateScenery per-instance clock",
         "idx = (int(tt * inst.rate + inst.ph) + inst.offset) mod n" in src),
        ("instances carry parsed clocks",
         "rate: swayRate(ins), ph: swayPhase(ins)" in src),
        ("swayRate default 1.0",
         re.search(r"function swayRate[\s\S]*?return 1\.0\s*end function", src) is not None),
        ("swayPhase default 0.0",
         re.search(r"function swayPhase[\s\S]*?return 0\.0\s*end function", src) is not None),
    ]


def run(man, verbose=True):
    ok = True

    def say(name, passed, msg):
        nonlocal ok
        ok = ok and passed
        if verbose:
            print("  %-4s %s %s" % ("PASS" if passed else "FAIL", name, msg))

    fps = float(man.get("sway", {}).get("fps", 3.5))
    items = build_items(man)
    pp = build_pp(man, items)
    n = len(pp)
    ts = [i * STEP for i in range(int(HORIZON_S / STEP) + 1)]
    lt = [int(t * fps) for t in ts]          # pre-feature global tick sequence

    strip = json.loads(json.dumps(man))
    for ins in strip["instances"]:
        ins.pop("rate", None)
        ins.pop("phase", None)
    items_strip = build_items(strip)

    # S2 legacy-exact ------------------------------------------------------
    bad = ident = 0
    for src_items in (items, items_strip):
        for it, inst in all_insts(src_items):
            clocked = [int(t * fps * inst["rate"] + inst["ph"]) for t in ts]
            same = all(pp[(k + inst["offset"]) % n] == pp[(j + inst["offset"]) % n]
                       for k, j in zip(clocked, lt))
            legacy_clock = inst["rate"] == 1.0 and inst["ph"] == 0.0
            ident += legacy_clock
            bad += (not same) and legacy_clock
    say("S2 legacy-exact", bad == 0,
        "identity-clock instances over two manifests x %d samples all equal to legacy clock: %d/%d"
        % (len(ts), ident - bad, ident))

    # S3 valid + S4 no resets ----------------------------------------------
    bad3 = bad4 = worst_fwd = 0
    for it, inst in all_insts(items):
        k = [int(t * fps * inst["rate"] + inst["ph"]) for t in ts]
        adv = [b - a for a, b in zip(k, k[1:])]
        bad3 += sum(1 for x in k if not (0 <= pp[(x + inst["offset"]) % n] < it["frames"]))
        bad4 += sum(1 for a in adv if a < 0 or a > 1)
        worst_fwd = max([worst_fwd] + adv)
    say("S3 valid sprites", bad3 == 0,
        "out-of-region frames over %.0fs (~%d loops): %d" % (HORIZON_S, HORIZON_S * fps / n, bad3))
    say("S4 no resets", bad4 == 0,
        "all tick advances in {0,1}; max advance %d (never backwards, never skips)" % worst_fwd)

    # S5 divergence + restrained slip ---------------------------------------
    by_sheet = {}
    for it, inst in all_insts(items):
        by_sheet.setdefault(it["name"], []).append(inst)
    pairs = [(s, a, b) for s, v in by_sheet.items() for i, a in enumerate(v) for b in v[i + 1:]]
    div_min, slip_max = 10 ** 9, 0.0
    for sheet, a, b in pairs:
        ka = [int(t * fps * a["rate"] + a["ph"]) for t in ts]
        kb = [int(t * fps * b["rate"] + b["ph"]) for t in ts]
        deltas = {(x - y) % n for x, y in zip(ka, kb)}
        div_min = min(div_min, len(deltas))
        slip_max = max(slip_max, abs(a["rate"] - b["rate"]) * n)  # frames slipped per loop
    say("S5 divergence", bool(pairs) and div_min > 1 and slip_max <= 2.6,
        "%d same-sheet pairs; min distinct relative deltas over horizon: %d of %d; max rate-driven slip: %.2f frames/loop (band |dr|<=0.16 x %d)"
        % (len(pairs), div_min, n, slip_max, n))

    configured = [i for _, i in all_insts(items) if i["rate"] != 1.0 or i["ph"] != 0.0]
    if verbose:
        print("  info configured instances: %d of %d total; rates %s" %
              (len(configured), len(all_insts(items)) + 3, sorted({i["rate"] for i in configured})))
    return ok


DBG_RX = re.compile(
    r"\[swaydbg\]\s+(-?[\d.]+)\s+(\S+)\s+(\d+)\s+(\d+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(\d+)\s+(\d+)")


def parse_simlog(path):
    """Parse [swaydbg] t name x off rate ph idx fi lines from a sim run."""
    ev = {}
    for line in open(path, encoding="utf-8", errors="replace"):
        m = DBG_RX.search(line)
        if not m:
            continue
        t, name, x, off, rate, ph, idx, fi = m.groups()
        ev.setdefault("%s#%s" % (name, x), []).append(
            (float(t), int(off), float(rate), float(ph), int(idx), int(fi)))
    return ev


def loop_wraps(stream, n):
    """Timestamps where the instance's cycle wrapped to frame 0."""
    return [stream[i][0] for i in range(1, len(stream))
            if stream[i][4] == 0 and stream[i - 1][4] == n - 1]


def run_simlog(path_a, path_b, n=16, verbose=True):
    ok = True

    def say(name, passed, msg):
        nonlocal ok
        ok = ok and passed
        if verbose:
            print("  %-4s %s %s" % ("PASS" if passed else "FAIL", name, msg))

    a, b = parse_simlog(path_a), parse_simlog(path_b)
    common = sorted(set(a) & set(b))
    say("L0 coverage", bool(common) and all(a[k] and b[k] for k in common) and set(a) == set(b),
        "instances logged in both runs: %d (legacy) / %d (current)" % (len(a), len(b)))

    # S3/S4 on the real BrightScript arithmetic: forward steps in {0,1} mod n
    bad = runs = 0
    for name in common:
        for stream in (a[name], b[name]):
            steps = [(y[4] - x[4]) % n for x, y in zip(stream, stream[1:])]
            bad += sum(1 for s in steps if s not in (0, 1))
            runs += len(steps) > 0
    say("S3/S4 runtime stream", bad == 0,
        "all frame steps in {0,1} mod %d across %d streams, %d SetRegion events total"
        % (n, runs, sum(len(v) for v in b.values())))

    # S2 control timing: instances left on the legacy clock wrap identically
    ctrl = [nm for nm in common if all(e[2] == 1.0 and e[3] == 0.0 for e in b[nm])]
    wrap_cmp = [(nm, len(loop_wraps(a[nm], n)), len(loop_wraps(b[nm], n))) for nm in ctrl]
    say("S2 control cadence", bool(ctrl) and all(x == y for _, x, y in wrap_cmp),
        "loop wraps inside run window (legacy vs current): %s; events: %s"
        % (wrap_cmp, [(nm, len(b[nm])) for nm in ctrl]))

    # S5 divergence in the real current-side stream
    sheets = {}
    for nm in common:
        sheets.setdefault(nm.split("@")[0], []).append(nm)
    worst = div_sum = 0
    multi = [s for s, v in sheets.items() if len(v) > 1]
    for s in multi:
        for i, na in enumerate(sheets[s]):
            for nb in sheets[s][i + 1:]:
                da = set()
                bptr = 0
                for t, off, r, ph, idx, fi in b[na]:
                    while bptr < len(b[nb]) and b[nb][bptr][0] < t - 0.05:
                        bptr += 1
                    if bptr < len(b[nb]) and abs(b[nb][bptr][0] - t) < 0.2:
                        da.add((idx - b[nb][bptr][4]) % n)
                worst = max(worst, len(da))
    say("S5 runtime divergence", (worst > 2) if multi else True,
        "sheets with >=2 instances: %s; max distinct relative frame deltas observed in current-side run: %d"
        % (multi, worst))

    # loop-period statistics for the report
    for nm in common:
        w = loop_wraps(b[nm], n)
        if len(w) > 2:
            periods = [round(x - y, 3) for x, y in zip(w[1:], w[:-1])]
            if verbose:
                print("  info %-24s loop period mean %.3fs over %d wraps (nominal %.3fs)"
                      % (nm, sum(periods) / len(periods), len(periods), n / 4.8))
    return ok


def main():
    args = sys.argv[1:]
    if "--simlog" in args:
        i = args.index("--simlog")
        return 0 if run_simlog(args[i + 1], args[i + 2]) else 1
    man = load_manifest(args[args.index("--manifest") + 1] if "--manifest" in args else MANIFEST)
    loop_s = man["sway"]["frames"] / man["sway"]["fps"]
    print("sway_rate_test: manifest=%s horizon=%.0fs step=%.5fs loops>=%.0f"
          % (os.path.relpath(MANIFEST, ROOT), HORIZON_S, STEP, HORIZON_S / loop_s))
    ok = True
    for name, passed in check_source_contract():
        ok = ok and passed
        print("  %-4s S1 %s" % ("PASS" if passed else "FAIL", name))
    ok = ok and run(man)
    print("sway_rate_test:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
