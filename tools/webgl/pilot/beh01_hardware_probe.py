#!/usr/bin/env python3
"""BEH-01: are the quiet behaviour counters dead wiring, or just quiet?

The board row was raised from a 45-minute window on real hardware in which `dashes`, `dashing`,
`scared`, `weaves`, `cleans`, `grazes`, `picks` and `visits` all read 0 while `flips` climbed, and it
asked the right question: conditions the screensaver never reaches, or wiring dead outside the sim.

Answering it needs two things a single reading cannot give. One: a window long enough for a rare
event, which real hardware now provides, because the channel has been running for tens of hours.
Two: knowing what each field IS. `dashes=341` and `dashing=0` are not in tension - one is
`ctx.dashes`, a total that only ever grows, and the other is a per-sample count of fish mid-dash,
which is 0 unless you happen to look during the dash. Guessing which is which from a field name is
how a lane goes green on a misunderstanding, so BOTH are read out of `source/diagnostics.brs` and
the dash duration out of `source/fish_behavior.brs`, and this tool aborts if a field it is asked
about is not classified from source.

    .venv/bin/python tools/webgl/pilot/beh01_hardware_probe.py --selftest
    .venv/bin/python tools/webgl/pilot/beh01_hardware_probe.py --device        # live console vs fixture
    .venv/bin/python tools/webgl/pilot/beh01_hardware_probe.py --fixture       # two stored readings

REPORT ONLY. It gates nothing and promotes nothing; the sim law that already covers wiring is
`tools/sim/beh01_activity_law.py`.
"""
import os
import re
import socket
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DIAG = os.path.join(REPO, "source", "diagnostics.brs")
BEHAVIOUR = os.path.join(REPO, "source", "fish_behavior.brs")   # retargeted by one control
FIXTURE = os.path.join(HERE, "fixtures", "beh01_hardware_window.txt")

HOST, PORT = "192.168.1.158", 8087
SAMPLE_EVERY_S = 60          # the channel prints one stats line a minute
SOAK_FIXTURE = os.path.join(HERE, "fixtures", "beh01_gauge_soak.txt")
FIELDS = ("flips", "dashes", "dashing", "scared", "weaves", "pitched", "insp", "glid", "calm",
          "nightfish", "cleans", "grazes", "picks", "chaseOffs", "hidings", "foodClouds", "roam",
          "visits")
# The fields the BEH-01 board row named as stuck at 0 (verbatim from tools/webgl/coord/BOARD.md):
# "dashes=0, dashing=0, scared=0, weaves=0, visit=none, visits=0, cleans=0, grazes=0, picks=0".
# Kept as data so the report never accuses a gauge the row never complained about.
ROW_ZEROS = ("dashes", "dashing", "scared", "weaves", "visits", "cleans", "grazes", "picks")


def stats_lines(text):
    return [l.strip() for l in text.splitlines() if "[aquarium] stats" in l]


def parse(line):
    out = {k: v for k, v in re.findall(r"(\w+)=(-?[\w.:-]+)", line)}
    out["t"] = int(out.get("t", "0s").rstrip("s"))
    return out


def distinct(lines):
    """Parsed readings, one per distinct `t`, oldest first.

    A fresh console connection replays whatever the device still has buffered, so a 7-minute listen
    returns 33 text lines that are 8 distinct readings. Counting lines as samples would have inflated
    every sighting rate by about 4x - including the `scared` sighting this row now closes on.
    """
    by_t = {}
    for line in lines:
        d = parse(line)
        by_t[d["t"]] = d
    return [by_t[k] for k in sorted(by_t)]


# ---------------------------------------------------------------- source-derived facts
def classify(path=DIAG):
    """field -> ("cumulative" | "instantaneous", what it is printed from), read from the printer.

    The variable NAME is not the evidence. `dashing` prints `nDash`, a per-sample count, and `weaves`
    also prints an `n*` local - but `nWeaves` is assigned straight from `ctx.weaves` behind an
    invalid-guard, so it is a total wearing a gauge's name. Classifying by prefix called a cumulative
    counter instantaneous, which is the wrong direction to be wrong in: it would have explained away a
    counter that had just moved 0 -> 245. So each local is traced to its assignment instead.
    """
    src = open(path, encoding="utf-8").read()
    from_ctx = {}                                     # local -> the ctx total it copies
    for guard, local in re.findall(r"if ctx\.(\w+) <> invalid then (n\w+) = ctx\.\1", src):
        from_ctx[local] = guard
    for local, field in re.findall(r"(n\w+) = ctx\.(\w+)", src):
        from_ctx.setdefault(local, field)
    kinds = {}
    for field, expr in re.findall(r'" (\w+)=" \+ stri\(([^)]*)\)', src):
        e = expr.strip()
        if e.startswith("ctx."):
            kinds[field] = ("cumulative", e)
        elif re.match(r"^n[A-Z]", e):
            if e in from_ctx:
                kinds[field] = ("cumulative", "%s = ctx.%s" % (e, from_ctx[e]))
            elif re.search(re.escape(e) + r" = " + re.escape(e) + r" \+ 1", src):
                kinds[field] = ("instantaneous", e + " (counted from live fish state per sample)")
            else:
                kinds[field] = ("unclassified", e + " - no assignment found, refusing to guess")
    return kinds


def dash_seconds():
    """How long one dash is visible, in seconds, as (shortest, longest), all of it read from source.

    Two sites set the window with the same shape, `1.0 + p.aggr * 1.0` (the dash itself, and the chase
    timer that mirrors it), and `aggr` is documented `0..1` in the catalog schema. None of those four
    numbers is typed here: a reset (`p.dashT = 0.0`) and a decay (`p.dashT - dt`) are deliberately not
    matches, and the first version of this function matched them too and reported a 0-second dash.
    """
    src = open(BEHAVIOUR, encoding="utf-8").read()
    lo = [float(a) for a, _b in re.findall(r"= ([0-9.]+) +\+ +\w+\.aggr \* ([0-9.]+)", src)]
    hi = [float(a) + float(b) for a, b in re.findall(r"= ([0-9.]+) +\+ +\w+\.aggr \* ([0-9.]+)", src)]
    if not lo:
        raise SystemExit("BEH01: no `A + x.aggr * B` dash window in fish_behavior.brs - the expected-"
                         "zero arithmetic has no basis, so this tool has nothing to say")
    cat = open(os.path.join(REPO, "source", "fish_catalog.brs"), encoding="utf-8").read()
    m = re.search(r"aggr\s+([0-9.]+)\.\.([0-9.]+)", cat)
    if not m:
        raise SystemExit("BEH01: aggr's range is not documented in fish_catalog.brs, so the upper "
                         "bound of the dash window is unknown")
    return min(lo), max(hi)


def gauge_windows():
    """local -> (fish field, shortest s, longest s) for each instantaneous gauge, every number from source.

    Each gauge counts fish whose condition holds, so the honest reason a once-a-minute sample reads 0 is
    how long the condition holds - and that differs per gauge. Two shapes exist and they are not the
    same arithmetic:

      TIMER    a field compared `> 0` that is set to seconds and decremented by dt: dashT 1.0-2.0 s
               (`1.0 + p.aggr * 1.0`), inspectT 1.5-2.5 s (`1.5 + Rnd(0) * 1.0`), glideT 1.1 s.
      INTENSITY a field compared against a NON-ZERO threshold, set to a magnitude and decayed: fear is
               set to 1.0, decays `dt * 0.6`, and counts while `> 0.1`, so it is visible for
               (1.0 - 0.1) / 0.6 = 1.5 s.

    Calling fear's 1.0 a duration - which the first version of this function did - is a category error
    that would have printed a confident wrong explanation for `scared`. Anything this cannot derive is
    returned as None and left unexplained out loud.
    """
    src = open(DIAG, encoding="utf-8").read()
    tested = {}
    for field, thr, local in re.findall(r"if f\.(\w+) > ([\d.]+) then (n\w+) = \3 \+ 1", src):
        tested[local] = (field, float(thr))
    beh = open(BEHAVIOUR, encoding="utf-8").read()
    out = {}
    for local, (field, thr) in tested.items():
        rate = None
        for m in re.finditer(r"\w*\.?" + re.escape(field) + r" = .*?- *dt(?: \* ([0-9.]+))?", beh):
            if re.search(re.escape(field) + r" - dt", beh[m.start():m.end()]):
                rate = float(m.group(1) or 1.0)
        spans = [(float(a), float(a) + float(b)) for a, b in re.findall(
            r"\." + re.escape(field) + r" = ([0-9.]+) +\+ +[A-Za-z_.]+\(?[0]?\)? ?\* ([0-9.]+)", beh)]
        consts = [float(c) for c in re.findall(r"\." + re.escape(field) + r" = ([0-9.]+)", beh)
                  if float(c) > 0]
        lo = hi = None
        if thr == 0.0 and spans:                       # timer, set by an expression
            lo, hi = min(a for a, _ in spans), max(b for _, b in spans)
        elif thr == 0.0 and consts and rate:           # timer, set to a constant
            lo, hi = min(consts), max(consts)
        elif thr > 0.0 and consts and rate:            # intensity: how long until it decays past thr
            lo, hi = [(max(0.0, c - thr)) / rate for c in (min(consts), max(consts))]
        out[local] = (field, lo, hi)
    return out


def visitor_catalog_empty():
    """Is `visits=0` a dead counter or an empty catalog? Read the catalog."""
    src = open(os.path.join(REPO, "source", "fish_catalog.brs"), encoding="utf-8").read()
    m = re.search(r"function visitorCatalog\(\).*?end function", src, re.S)
    if not m:
        return None
    return bool(re.search(r"return \[\]", m.group(0)))


# ---------------------------------------------------------------- capture
def read_device(want=1, cap=140):
    import time
    s = socket.create_connection((HOST, PORT), timeout=5)
    s.settimeout(10)
    buf, out = b"", []
    t0 = time.time()
    while time.time() - t0 < cap and len(out) < want:
        try:
            chunk = s.recv(4096)
        except socket.timeout:
            continue
        if not chunk:
            break
        buf += chunk
        out = stats_lines(buf.decode(errors="replace"))
    s.close()
    return out


def load_fixture():
    if not os.path.exists(FIXTURE):
        raise SystemExit("BEH01: no tracked fixture at %s - run --capture first" % FIXTURE)
    return stats_lines(open(FIXTURE, encoding="utf-8").read())


# ---------------------------------------------------------------- sightings
def sightings(lines, kinds, label=""):
    """Per instantaneous gauge: how many DISTINCT samples it was seen firing in.

    This is the only honest way to talk about `scared=0`. A gauge that is 0 in every sample is either
    dead or simply never caught, and a single reading cannot tell those apart; what a run CAN show is
    that the gauge went non-zero at least once, which kills "dead wiring" outright. Everything is
    counted from distinct `t` values, because a console connection replays buffered lines.
    """
    readings = distinct(lines)
    if not readings:
        raise SystemExit("BEH01: no readings to report - nothing to say")
    gauges = gauge_windows()
    span = readings[-1]["t"] - readings[0]["t"]
    print("\nSIGHTINGS%s: %d distinct sample(s) over %d s (t=%d..%d), phases %s"
          % ((" " + label) if label else "", len(readings), span, readings[0]["t"], readings[-1]["t"],
             ",".join(sorted({r.get("phase", "?") for r in readings}))))
    out = {}
    for f in FIELDS:
        if kinds.get(f, ("?",))[0] != "instantaneous" or f not in readings[0]:
            continue
        vals = [int(r[f]) for r in readings]
        hits = [r["t"] for r, v in zip(readings, vals) if v > 0]
        local = kinds[f][1].split(" ")[0]
        gf, glo, ghi = gauges.get(local, (local, None, None))
        if hits:
            verdict = ("FIRED in %d of %d samples (max %d fish, at t=%s) - live on hardware"
                       % (len(hits), len(readings), max(vals), ", ".join(str(h) for h in hits[:3])))
            if f in ROW_ZEROS:
                verdict += ", and the board row had reported it at 0"
        else:
            verdict = ("not seen in %d sample(s)%s" % (
                len(readings),
                ", and %s is set for only %.1f-%.1f s per event, so this is not proof either way"
                % (gf, glo, ghi) if glo else ", and this tool has no window for it"))
        out[f] = (len(hits), max(vals), verdict)
        print("  %-9s %s" % (f, verdict))
    return out


# ---------------------------------------------------------------- the verdict
def compare(early, late, kinds):
    a, b = parse(early), parse(late)
    dt = b["t"] - a["t"]
    if dt <= 0:
        raise SystemExit("BEH01: the late reading is not later (t=%d vs %d), so this comparison means "
                         "nothing" % (a["t"], b["t"]))
    gauges = gauge_windows()
    print("window: t=%d s -> t=%d s  =  %d s (%.1f h) of device runtime" % (a["t"], b["t"], dt, dt / 3600.0))
    print("phase %s at t=%d, %s at t=%d; %s fish, fps %s -> %s\n"
          % (a.get("phase"), a["t"], b.get("phase"), b["t"], b.get("fish"), a.get("fps"), b.get("fps")))
    print("  %-12s %-14s %9s %9s %8s  %s" % ("field", "kind", "early", "late", "delta", "reading"))
    rows = {}
    for f in FIELDS:
        if f not in a or f not in b:
            print("  %-12s %-14s %9s %9s %8s  %s" % (f, "?", a.get(f, "-"), b.get(f, "-"), "-",
                                                    "NOT PRINTED - unclassified"))
            rows[f] = "unclassified"
            continue
        kind = kinds.get(f, ("unclassified", ""))[0]
        va, vb = int(a[f]), int(b[f])
        d = vb - va
        if kind == "cumulative":
            if d:
                verdict = "MOVED - wiring alive on hardware"
            elif vb == 0:
                verdict = "TOTAL STILL ZERO"
            else:
                # Reads non-zero at both ends but did not move: it is a live total in a quiet window,
                # not a dead counter. The first version printed "TOTAL STILL ZERO" here, which is a
                # statement about a number this very row shows is not zero.
                verdict = ("UNCHANGED over this window at %d - a live total that did not fire in %.1f h "
                           "is not a dead counter; see the 24 h fixture" % (vb, dt / 3600.0))
        elif kind == "instantaneous":
            if vb or va:
                verdict = "NON-ZERO - it fires"
            else:
                local = kinds[f][1].split(" ")[0]
                gf, glo, ghi = gauges.get(local, (None, None, None))
                if glo is None:
                    verdict = "zero in both samples, and this tool cannot explain it: %s has no set-" \
                              "window it can read from source" % (gf or local)
                else:
                    chance = 100.0 * ((glo + ghi) / 2.0) / SAMPLE_EVERY_S
                    verdict = "zero in both samples, as expected: %s is set for %.1f-%.1f s per event, " \
                              "so a once-a-minute look has about %.1f%% of catching it" % (gf, glo, ghi,
                                                                                           chance)
        else:
            verdict = "UNCLASSIFIED - refusing to guess"
        rows[f] = verdict
        print("  %-12s %-14s %9d %9d %+8d  %s" % (f, kind, va, vb, d, verdict))
    ev = visitor_catalog_empty()
    print("\n  visits: visitorCatalog() returns an empty list on purpose: %s"
          % ("YES - so visits=0 is the design, not a dead counter" if ev else
             "NOT PROVEN - read fish_catalog.brs before calling visits=0 harmless"))
    print("  Report only. The wiring law lives in tools/sim/beh01_activity_law.py.")
    return rows


def selftest():
    kinds = classify()
    ok, notes = 0, []
    c1 = ("flips" in kinds and kinds["flips"][0] == "cumulative"
          and kinds.get("dashing", ("?",))[0] == "instantaneous")
    notes.append(("flips is cumulative and dashing instantaneous, read from diagnostics.brs", c1))
    src = open(DIAG, encoding="utf-8").read()
    planted = src.replace('" dashes=" + stri(ctx.dashes)', '" dashes=" + stri(nDash)')
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        planted_path = os.path.join(td, "diagnostics.brs")
        open(planted_path, "w", encoding="utf-8").write(planted)
        k2 = classify(planted_path)
    c2 = k2.get("dashes", ("?",))[0] == "instantaneous"
    notes.append(("planted fault: rewriting ctx.dashes to a local flips its class, so the classifier "
                  "reads the source and not a typed list", c2))
    cw = kinds.get("weaves", ("?",))[0]
    c_weaves = cw == "cumulative"
    notes.append(("weaves prints nWeaves but traces back to ctx.weaves, so it is a TOTAL - the "
                  "misclassification a prefix rule makes", c_weaves))
    planted2 = src.replace("if ctx.weaves <> invalid then nWeaves = ctx.weaves",
                           "if f.weaveT > 0 then nWeaves = nWeaves + 1")
    with tempfile.TemporaryDirectory() as td2:
        p2 = os.path.join(td2, "diagnostics.brs")
        open(p2, "w", encoding="utf-8").write(planted2)
        kw = classify(p2).get("weaves", ("?",))[0]
    c_weaves2 = kw == "instantaneous"
    notes.append(("planted fault: rewriting that line into a per-fish count flips weaves to %s, so the "
                  "classifier follows assignments and cannot be placated by a name" % kw, c_weaves2))
    with tempfile.TemporaryDirectory() as td3:
        keep_beh = BEHAVIOUR
        p3 = os.path.join(td3, "fish_behavior.brs")
        open(p3, "w", encoding="utf-8").write(open(BEHAVIOUR, encoding="utf-8").read()
                                              .replace("f.fear = f.fear - dt * 0.6",
                                                       "f.fear = f.fear - dt * 1.2"))
        globals()["BEHAVIOUR"] = p3
        gw = gauge_windows()
        globals()["BEHAVIOUR"] = keep_beh
    scared = gw.get("nScared", (None, None, None))
    c_fear = scared[1] is not None and abs(scared[1] - 0.75) < 0.01
    notes.append(("planted fault: doubling the fear decay to 1.2/s moves the scared window from 1.5 s to "
                  "%.2f s ((1.0 - 0.1) / 1.2), so intensity gauges are computed, not typed" % (scared[1]
                                                                                               or -1), c_fear))
    lo, hi = dash_seconds()
    c3 = 0.5 <= lo <= 3.0 and hi > lo
    notes.append(("dash window reads %.1f-%.1f s from fish_behavior.brs" % (lo, hi), c3))
    a = "[aquarium] stats t=100s phase=night fish=20 dashes=0 dashing=0 scared=0 calm=1 nightfish=0 " \
        "flips=5 weaves=0 pitched=0 insp=0 glid=0 cleans=0 grazes=0 picks=0 chaseOffs=0 hidings=0 " \
        "foodClouds=0 roam=0 visits=0"
    b = "[aquarium] stats t=200s phase=night fish=20 dashes=0 dashing=0 scared=0 calm=1 nightfish=0 " \
        "flips=5 weaves=0 pitched=0 insp=0 glid=0 cleans=0 grazes=0 picks=0 chaseOffs=0 hidings=0 " \
        "foodClouds=0 roam=0 visits=0"
    try:
        r = compare(a, b, kinds)
        c4 = not any(v.startswith("MOVED") for v in r.values())
    except SystemExit:
        c4 = False
    notes.append(("a doctored flat window yields no ALIVE verdict for any cumulative field", c4))
    try:
        compare(b, a, kinds)
        c5 = False
    except SystemExit:
        c5 = True
    notes.append(("reversed time order is refused rather than reported", c5))
    # A total that is non-zero and did not move in a SHORT window is a quiet lane, not a dead one.
    # An early version printed "TOTAL STILL ZERO" for `dashes` 341 -> 341, a statement about a number
    # the same row shows is not zero, and it was one edit away from closing BEH-01 on a lie.
    c = "t=100s dashes=341 flips=5 visits=0"
    dd = "t=700s dashes=341 flips=5 visits=0"
    rc = compare(c, dd, kinds)
    c6 = ("UNCHANGED" in rc["dashes"] and "STILL ZERO" not in rc["dashes"]
          and rc["visits"] == "TOTAL STILL ZERO")
    notes.append(("planted fault: an unchanged total at 341 reads UNCHANGED while an unchanged total at "
                  "0 still reads STILL ZERO, so quiet and dead stay different words", c6))
    # A console connection replays buffered lines, so the same reading arrives several times. Counting
    # lines as samples is what a sighting rate is made of, so the dedupe gets its own planted duplicate.
    one = "t=500s scared=0 flips=1 dashing=0 insp=0 glid=0 pitched=0 calm=0 nightfish=0"
    dupes = [one.replace("t=500s", "t=900s").replace("scared=0", "scared=2")] + [one] * 9
    dd = distinct(dupes)
    c7 = len(dd) == 2 and dd[-1]["t"] == 900
    sightings(dupes, kinds, "(planted duplicates)")
    c8 = len(distinct(dupes)) == 2
    notes.append(("planted fault: 10 lines carrying 2 distinct readings report as 2 samples, not 10, so "
                  "a replayed buffer cannot inflate a sighting rate", c7 and c8))
    for txt, cond in notes:
        ok += bool(cond)
        print("   %s  %s" % ("PASS" if cond else "FAIL", txt))
    print("BEH01 PROBE SELFTEST %s (%d/%d controls)" % ("PASS" if ok == len(notes) else "FAIL",
                                                        ok, len(notes)))
    return 0 if ok == len(notes) else 1


def main():
    args = sys.argv[1:]
    if "--selftest" in args:
        return selftest()
    kinds = classify()
    un = [f for f in FIELDS if f not in kinds]
    if un:
        raise SystemExit("BEH01: these fields are not classified from diagnostics.brs: %s" % un)
    if "--capture" in args:
        lines = read_device(want=2)
        os.makedirs(os.path.dirname(FIXTURE), exist_ok=True)
        open(FIXTURE, "w", encoding="utf-8").write(
            "# on-device runtime witness from %s:%s, captured %s\n" % (HOST, PORT,
            subprocess.run(["date", "+%Y-%m-%d %H:%M"], capture_output=True, text=True).stdout.strip())
            + "\n".join(lines) + "\n")
        print("captured %d line(s) -> %s" % (len(lines), os.path.relpath(FIXTURE, REPO)))
        return 0
    fx = load_fixture()
    if "--fixture" in args:
        sightings(fx, kinds, "(tracked 24 h pair)")
        return 0 if compare(fx[0], fx[-1], kinds) else 1
    if "--sightings" in args:
        if not os.path.exists(SOAK_FIXTURE):
            raise SystemExit("BEH01: no soak fixture at %s - run --soak=SECONDS first" % SOAK_FIXTURE)
        n = sightings(stats_lines(open(SOAK_FIXTURE, encoding="utf-8").read()), kinds, "(tracked soak)")
        fired = [f for f, (k, _m, _v) in n.items() if k]
        print("\n  Gauges caught firing on real hardware: %s"
              % (", ".join(fired) if fired else
                 "NONE in this soak, which is why the 24 h totals carry the verdict, not this file"))
        return 0
    if any(a.startswith("--soak") for a in args):
        secs = 300
        for a in args:
            if a.startswith("--soak="):
                secs = int(a.split("=", 1)[1])
        print("listening to %s:%s for %d s ..." % (HOST, PORT, secs))
        raw = read_device(want=10 ** 6, cap=secs)
        sightings(raw, kinds, "(live %ds)" % secs)
        return 0
    now = read_device(want=1)
    if not now:
        raise SystemExit("BEH01: the console gave no stats line - is the channel running on %s?" % HOST)
    compare(fx[-1], now[0], kinds)
    return 0


if __name__ == "__main__":
    sys.exit(main())
