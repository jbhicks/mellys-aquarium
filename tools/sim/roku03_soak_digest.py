#!/usr/bin/env python3
"""roku03_soak_digest — turn a ROKU-03 soak console log into a labeled digest.

Read-only analysis of the v0.25.43+ debug-console soak log written by
tools' soak recorder (the `/tmp/.../roku03-soak-*.log` file). Produces the
exact evidence lines the ROKU-03 story and the V-30 VERIFY card quote, so the
digest is re-runnable instead of a hand-pasted heredoc (same law that made
species_eviction_gate.py a standing instrument).

  python tools/sim/roku03_soak_digest.py [LOGPATH] [--selftest]

Without --selftest it prints the digest and always exits 0 (the numbers are a
verdict INPUT, not a gate; V-30 stays a human call). With --selftest it runs a
positive control on the committed night-2 eviction fixture-shaped sample and a
negative control (garbage -> graceful empty, exit still 0), then prints
`SOAK-DIGEST PASS`.

The console line format is defined by `source/diagnostics.brs` (`stats ...`
key=value) plus the recorder's own `STATS[LIVE|REPLAY] t=<n>s` wrapper and its
`BOOT ... retiring <species>` / `GAP` / `DISCONNECT` markers.
"""
import os
import re
import statistics
import sys

DEFAULT_LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "tmp", "logs",
    "roku03-soak-v0.25.43-20261129b.log")  # repo tmp: /tmp/opencode is VOLATILE (wiped 2026-11-29 13:47)
STATS_RE = re.compile(r"STATS\[(\w+)\s*\] t=(\d+)s")
FPS_RE = re.compile(r"fps=([\d.]+)")
PHASE_RE = re.compile(r"phase=(\w+)")
AVAIL_RE = re.compile(r"availKiB=(\d+)")
ART_RE = re.compile(r"artTotalKiB=(\d+)")
# `artTotalKiB` is skins + textures + jellybook + objects + fish + visitor bytes (diagnostics.brs), i.e. ALL
# decoded art. The retire trigger is a different, smaller quantity - `fishArtBytes`, reported as
# `fishArtKiB=NNNN peakKiB=NNNN`. Comparing the superset against the trigger calls a healthy soak a budget
# breach, which this digest did to itself on 2026-12-05: 48,148 KiB "over budget" where the fleet actually sat
# 623 KiB UNDER the trigger. So the trigger math reads fishArtKiB, and artTotalKiB is reported for what it is.
FISH_ART_RE = re.compile(r"fishArtKiB=(\d+) peakKiB=(\d+)")
GC_RE = re.compile(r"gcCount=(\d+)")
RETIRE_RE = re.compile(r"retiring (\w+)")
ERR_RE = re.compile(r"error|exception|panic", re.I)
MEM_RE = re.compile(r"memLevel=(\w+)")
BUDGET_KIB = 40 * 1024


def digest(text):
    lines = text.splitlines()
    stats = [l for l in lines if "STATS[" in l]
    fps, ts, phases, avail, art, gc, meml = [], [], {}, [], [], [], {}
    fish_art, art_peak = [], []
    live = replay = 0
    for s in stats:
        m = STATS_RE.search(s)
        if m:
            ts.append(int(m.group(2)))
            if m.group(1) == "LIVE":
                live += 1
            else:
                replay += 1
        for rx, acc in ((FPS_RE, fps), (AVAIL_RE, avail), (ART_RE, art), (GC_RE, gc)):
            mm = rx.search(s)
            if mm:
                acc.append(int(mm.group(1)) if rx is not FPS_RE else float(mm.group(1)))
        for rx, acc in ((PHASE_RE, phases), (MEM_RE, meml)):
            mm = rx.search(s)
            if mm:
                acc[mm.group(1)] = acc.get(mm.group(1), 0) + 1
        fm = FISH_ART_RE.search(s)
        if fm:
            fish_art.append(int(fm.group(1)))
            art_peak.append(int(fm.group(2)))
    evicts = [RETIRE_RE.search(l).group(1) for l in lines if RETIRE_RE.search(l)]
    gaps = [l for l in lines if "GAP" in l or "DISCONNECT" in l]
    # Dec-7 instrument markers: count apart from GAP/DISCONNECT so a corpse log
    # that died mid-FORCE RECONNECT (or recovered via RESTART re-seed) is named
    # in the digest instead of vanishing into the gap total.
    restarts = [l for l in lines if " RESTART " in l or l.rstrip().endswith("RESTART")
                or "RESTART device t reset" in l]
    force_reconn = [l for l in lines if "FORCE RECONNECT" in l]
    errs = [l for l in lines if ERR_RE.search(l) and "over budget" not in l]
    out = {
        "live": live, "replay": replay, "t_min": min(ts) if ts else None,
        "t_max": max(ts) if ts else None, "span_s": (max(ts) - min(ts)) if ts else 0,
        "fps_min": min(fps) if fps else None,
        "fps_med": statistics.median(fps) if fps else None,
        "fps_max": max(fps) if fps else None,
        "phases": phases, "memlevels": meml,
        "avail_floor_kib": min(avail) if avail else None,
        "art_max_kib": max(art) if art else None,
        # the budget figure is the FISH art number, because that is what the channel's retire trigger compares.
        "fish_max_kib": max(fish_art) if fish_art else None,
        "fish_headroom_kib": (BUDGET_KIB - max(fish_art)) if fish_art else None,
        "art_peak_max_kib": max(art_peak) if art_peak else None,
        "over_max_kib": (max(fish_art) - BUDGET_KIB) if fish_art else None,
        "gc_delta": (max(gc) - min(gc)) if gc else 0,
        "evictions": len(evicts), "evict_species": len(set(evicts)),
        "gaps": len(gaps), "errors": len(errs),
        "restarts": len(restarts), "force_reconnects": len(force_reconn),
        "first": lines[0][:16] if lines else "", "last": lines[-1][:16] if lines else "",
    }
    return out


def render(d):
    def n(x):
        return "n/a" if x is None else x
    lines = [
        "=== ROKU-03 soak digest (%s .. %s) ===" % (d["first"], d["last"]),
        "connectivity: %d LIVE stats, %d REPLAY, %d gaps/disconnects"
        % (d["live"], d["replay"], d["gaps"]),
        "instrument: %d RESTART re-seeds, %d FORCE RECONNECT drops"
        % (d["restarts"], d["force_reconnects"]),
        "device uptime span: t=%s..%s s (%s s)" % (n(d["t_min"]), n(d["t_max"]), d["span_s"]),
        "fps min/med/max: %s / %s / %s" % (n(d["fps_min"]), n(d["fps_med"]), n(d["fps_max"])),
        "phases: %s   memLevel: %s" % (d["phases"], d["memlevels"]),
        "availKiB floor: %s   all decoded art (artTotalKiB) max: %s   GC delta: %d"
        % (n(d["avail_floor_kib"]), n(d["art_max_kib"]), d["gc_delta"]),
        "fish art (the retire trigger): fishArtKiB max %s of %s KiB, margin %s KiB (negative = over); build peak max %s"
        % (n(d["fish_max_kib"]), BUDGET_KIB, n(d["fish_headroom_kib"]), n(d["art_peak_max_kib"])),
        "evictions: %d events across %d distinct species" % (d["evictions"], d["evict_species"]),
        "error lines: %d" % d["errors"],
    ]
    return "\n".join(lines)


SAMPLE = (
    "2026-01-01 00:00:00 SOAK START pid=1 target=x\n"
    "2026-01-01 00:00:01 CONNECTED (backlog will replay)\n"
    "2026-01-01 00:00:02 STATS[LIVE ] t=100s [aquarium] stats t=100s fps=35.0 "
    "phase=night artTotalKiB=50000 fishArtKiB=39000 peakKiB=40000 availKiB=443000 memLevel=normal gcCount=10\n"
    "2026-01-01 00:00:03 STATS[LIVE ] t=160s [aquarium] stats t=160s fps=40.0 "
    "phase=night artTotalKiB=52000 fishArtKiB=42000 peakKiB=43000 availKiB=442000 memLevel=normal gcCount=15\n"
    "2026-01-01 00:00:04 BOOT  [aquarium] fish art: over budget  50163KiB, retiring spotfin\n"
    "2026-01-01 00:00:05 BOOT  [aquarium] fish art: over budget  48000KiB, retiring parrotfish\n"
    "2026-01-01 01:00:00 FORCE RECONNECT after 900s of total byte silence\n"
    "2026-01-01 01:05:00 RESTART device t reset 160s -> 12s; re-seeding\n"
    "2026-01-01 01:05:01 STATS[LIVE ] t=12s [aquarium] stats t=12s fps=30.0 "
    "phase=night artTotalKiB=10000 fishArtKiB=8000 peakKiB=9000 availKiB=450000 memLevel=normal gcCount=1\n"
)


def selftest():
    ok = True
    d = digest(SAMPLE)
    checks = [
        ("live=3", d["live"] == 3),
        ("gaps=0", d["gaps"] == 0),
        ("errors=0", d["errors"] == 0),
        ("evictions=2 species=2", d["evictions"] == 2 and d["evict_species"] == 2),
        ("over_max=42000-40960=1040 (fish art, not artTotal)", d["over_max_kib"] == 42000 - BUDGET_KIB),
        ("art_max reports the superset", d["art_max_kib"] == 52000),
        ("fish max/peak", d["fish_max_kib"] == 42000 and d["art_peak_max_kib"] == 43000),
        ("t span 148", d["span_s"] == 148),  # max(160,12)-min = 148 across sessions
        ("restarts=1", d["restarts"] == 1),
        ("force_reconnects=1", d["force_reconnects"] == 1),
    ]
    # PLANTED control: all-decoded-art well OVER the trigger, fish art UNDER it. The old digest called this a
    # 9,040 KiB breach; the retire trigger never sees those bytes, so a headroom of 1,960 KiB is the truth.
    only_big_total = digest("2026-01-01 00:00:02 STATS[LIVE ] t=100s [aquarium] stats t=100s fps=35.0 "
                            "phase=night artTotalKiB=50000 fishArtKiB=39000 peakKiB=40000 "
                            "availKiB=443000 memLevel=normal gcCount=10\n")
    checks.append(("false-positive control", only_big_total["art_max_kib"] == 50000
                   and only_big_total["fish_headroom_kib"] == BUDGET_KIB - 39000))
    for label, cond in checks:
        print("  control %-26s %s" % (label, "PASS" if cond else "FAIL"))
        ok = ok and cond
    # negative control: garbage in -> empty-but-safe digest, no exception
    e = digest("not a console line\nrandom\n")
    neg = (e["live"] == 0 and e["t_max"] is None and e["gaps"] == 0 and e["errors"] == 0
           and e["restarts"] == 0 and e["force_reconnects"] == 0)
    print("  control %-26s %s" % ("empty-on-garbage", "PASS" if neg else "FAIL"))
    ok = ok and neg
    rendered = render(d)
    has_instr = ("instrument: 1 RESTART re-seeds, 1 FORCE RECONNECT drops" in rendered)
    print("  control %-26s %s" % ("render-instrument-line", "PASS" if has_instr else "FAIL"))
    ok = ok and has_instr
    print("SOAK-DIGEST %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main():
    argv = sys.argv[1:]
    if "--selftest" in argv:
        sys.exit(selftest())
    path = argv[0] if argv else DEFAULT_LOG
    if not os.path.exists(path):
        print("no log at %s (recorder not started?)" % path)
        sys.exit(0)
    print(render(digest(open(path).read())))


if __name__ == "__main__":
    main()
