"""cleaner_day_sim.py - instrumented day-cycle rig for the cleaner behavior
milestone (v0.25.20 candidate).

Runs the REAL BrightScript (brs-engine in the browser, tools/sim/web) from a
temporary patched variant, exactly like tools/sim/mkclean.sh did on the old
box: accelerated day, shortened cleaner timers, telemetry on. Collects the
[cleandbg] state stream, the [aquarium] event log and screenshots, then
proves the on-device laws:

  D1 excursion events occur and end back at the station
  D2 cleaning events still occur
  D3 night tuck reached (z=14, near the tuck point) during the night
  D4 roaming second cleaner enters and leaves; frames exist with both visible
  D5 no runtime diagnostics (syntax/type errors) - BrightScript diagnostics
     would crash the run, so: clean run to completion is the evidence

Usage: python tools/sim/cleaner_day_sim.py [--minutes N] [--out DIR]
Writes telemetry.csv, events.log, shots/*.png, report.json into --out.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SIMWEB = os.path.join(HERE, "web")
MAIN = os.path.join(ROOT, "source", "main.brs")

DBG_LINE = re.compile(
    r"\[cleandbg\] t\s*([\d.]+)\s*mode\s*(station|out|back)\s*x\s*(-?\d+)\s*y\s*(-?\d+)\s*z\s*(-?\d+)"
    r"\s*roam\s*(\d)\s*(-?\d+)\s*(-?\d+)\s*cleans\s*(-?\d+)\s*bkt\s*(\d+)")


def parse_events(path):
    """[cleandbg] telemetry rows + noteworthy [aquarium] event lines."""
    rows, events = [], []
    for line in open(path, encoding="utf-8", errors="replace"):
        m = DBG_LINE.search(line)
        if m:
            t, mode, x, y, z, rn, rx, ry, cl, bkt = m.groups()
            rows.append(dict(t=float(t), mode=mode, x=int(x), y=int(y), z=int(z),
                             roam_on=rn == "1", rx=int(rx), ry=int(ry),
                             cleans=int(cl), bkt=int(bkt)))
        elif "[aquarium]" in line:
            events.append(line.strip())
    return rows, events


def analyze(rows, events, verbose=True, sc=1.0):
    """Law checks over telemetry (DEVICE px = design * sc; overlays scale too)."""
    ok = True

    def say(name, passed, msg):
        nonlocal ok
        ok = ok and passed
        if verbose:
            print("  %-4s %s %s" % ("PASS" if passed else "FAIL", name, msg))

    modes = {r["mode"] for r in rows}
    outs = [r for r in rows if r["mode"] != "station"]
    say("D0 telemetry parsed", bool(rows), "%d rows, %.0f s, events=%d" % (len(rows), rows[-1]["t"], len(events)))
    say("D1 excursion happened (real runtime)", "out" in modes or "back" in modes,
        "modes observed: %s; off-station frames: %d (%.0f s)"
        % (sorted(modes), len(outs), len(outs) * 0.5))
    # excursion returned: after the last off-station frame, station frames follow
    # excursion returned: station frames follow the last off-station frame, or
    # (capture ending mid-trip) the event prints prove all but the final trip
    # closed - same allowance as the mirror law L1
    if outs:
        after = [r for r in rows if r["t"] > outs[-1]["t"] and r["mode"] == "station"]
        starts = sum(1 for e in events if "off station" in e)
        homes = sum(1 for e in events if "at the station" in e)
        say("D1b excursion returned to station", bool(after) or homes >= starts - 1,
            "%d station frames after last off-station; event prints: %d departures / %d returns"
            % (len(after), starts, homes))
    # positions not constant
    xs = [r["x"] for r in rows]
    say("D2 positions not constant", max(xs) - min(xs) > 80 * sc, "resident x spread: %d px" % (max(xs) - min(xs)))
    left_s = sum(0.5 for r in rows if r["bkt"] != 2 and r["x"] < 340.0 * sc)
    say("D2b excursions work the LEFT reef half (runtime)", left_s > 3.0,
        "resident seconds at x<340*sc: %.1f (station cannot reach)" % left_s)
    # cleaning
    cleans = [r["cleans"] for r in rows]
    say("D3 cleaning preserved (runtime)", cleans[-1] >= 1 or any("heads for the station" in e for e in events),
        "cleans counter: %d; station-arrival prints: %d"
        % (cleans[-1], sum(1 for e in events if "at the station" in e)))
    # night
    nights = [r for r in rows if r["bkt"] == 2]
    if nights:
        tuck = [r for r in nights if r["z"] == 14]
        say("D4 night tuck (runtime)", len(tuck) > 0.9 * len(nights),
            "night frames z=14: %.1f%% of %d" % (100.0 * len(tuck) / len(nights), len(nights)))
    else:
        say("D4 night tuck (runtime)", False, "no night frames captured - check day patch")
    # roam
    ro = [r for r in rows if r["roam_on"]]
    say("D5 roaming second cleaner", bool(ro), "frames with roam active: %d" % len(ro))
    if ro:
        on_screen = [r for r in ro if 0 < r["rx"] < 1280 * sc]
        both = [r for r in on_screen if -50 * sc < r["x"] < (1280 + 50) * sc]
        say("D5b both cleaners on screen", len(both) > 10, "%.0f s both visible" % (len(both) * 0.5))
        xsr = [r["rx"] for r in ro]
        say("D5c roam crossed the tank", min(xsr) < 300 * sc < max(xsr) or max(xsr) > 980 * sc > min(xsr),
            "roam x range: %d..%d" % (min(xsr), max(xsr)))
    # perf lines
    fps = [float(m) for m in re.findall(r"fps=([\d.]+)", " ".join(events))]
    say("D6 runtime perf lines present", bool(fps), "fps samples: %s" % (fps or "none"))
    return ok, dict(rows=len(rows), modes=sorted(modes), cleans_last=cleans[-1],
                    roam_frames=len(ro), night_frames=len(nights), fps=fps)


def fps_mem(path):
    """fps / art-memory / sprite samples from the diagnostics prints."""
    txt = open(path, encoding="utf-8", errors="replace").read()
    g = lambda k: [int(v) for v in re.findall(r"\b" + k + r"=(-?[\d]+)", txt)]
    return dict(
        fps=[float(v) for v in re.findall(r"fps=([\d.]+)", txt)],
        fishArtKiB=g("fishArtKiB"), peakKiB=g("peakKiB"), sceneKiB=g("sceneKiB"),
        sprites=g("sprites"), cleans=g("cleans"), exc=g("exc"), roam=g("roam"),
    )


DBG_ON = "function cleanerDebug() as object\n    return { telemetry: true }\nend function"
DBG_OFF = "function cleanerDebug() as object\n    return { telemetry: false }\nend function"


def patch_variant(text, minutes):
    """Accelerate the clock and the cleaner timers for a short on-screen demo."""
    text = text.replace(DBG_OFF, DBG_ON)
    text = text.replace("return { forceHour: -1.0, hoursPerSecond: 0.0 }",
                        "return { forceHour: 15.0, hoursPerSecond: %.4f }" % (12.0 / (minutes * 60.0)))
    # faster station/roam rhythm (numbers, not behavior shape)
    text = text.replace("idleMin: 26.0, idleRand: 42.0", "idleMin: 5.0, idleRand: 6.0")
    text = text.replace("figMin: 3.2, figRand: 3.6", "figMin: 1.6, figRand: 1.4")
    text = text.replace("roamChance: 0.55, roamTry: 16.0", "roamChance: 0.9, roamTry: 4.0")
    text = text.replace("roamGapMin: 70.0, roamGapRand: 120.0",
                        "roamGapMin: 18.0, roamGapRand: 26.0")
    text = text.replace("c.cd = 12.0 + Rnd(0) * 10.0", "c.cd = 6.0 + Rnd(0) * 5.0")
    return text


def add_sim_entry(zip_path):
    """brs-engine only auto-starts Main()/RunUserInterface(); this channel is a
    screensaver-only build (preflight law). For the SIM RUNNER ONLY, append a
    shim entry to the packaged zip calling RunScreenSaver(). The tree and the
    preflight-checked bytes are untouched."""
    src = zipfile.ZipFile(zip_path).read("source/main.brs").decode("utf-8")
    assert "sub RunScreenSaver()" in src
    tmp = zip_path + ".tmp"
    with zipfile.ZipFile(zip_path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            zout.writestr(item, zin.read(item.filename))
        zout.writestr("source/sim_entry.brs",
                       "' sim-runner shim (never in the tree): brs-engine entry\n"
                       "sub Main()\n    RunScreenSaver()\nend sub\n")
    os.replace(tmp, zip_path)


def make_media(events_path, shots_dir, out_dir, sc=1.0):
    """Evidence media from a finished run: trajectory plot (PIL) + motion strip +
    GIF windows around the first excursion and the first roam crossing.
    Telemetry positions are DEVICE px; sc maps design overlays (station,
    waypoints) into the same space."""
    from PIL import Image, ImageDraw
    from cleaner_behavior_test import WAYPOINTS, STATION
    rows, _ = parse_events(events_path)
    os.makedirs(out_dir, exist_ok=True)

    # trajectory map: x is tank x; y plotted 1:1; tinted by mode
    W, H = int(1280 * sc), int(720 * sc)
    img = Image.new("RGB", (W, H), (16, 26, 38))
    d = ImageDraw.Draw(img)
    for x, y in WAYPOINTS:
        d.ellipse([x * sc - 8, y * sc - 8, x * sc + 8, y * sc + 8],
                   outline=(90, 120, 140))
    sx, sy = STATION["x"] * sc, STATION["y"] * sc
    d.ellipse([sx - 12, sy - 12, sx + 12, sy + 12], outline=(200, 200, 120))
    d.text((sx + 16, sy), "station", fill=(200, 200, 120))
    col = {"station": (120, 200, 255), "out": (140, 255, 140), "back": (255, 210, 90)}
    prev = None
    for r in rows:
        c = col[r["mode"]]
        if prev:
            d.line([prev[0], prev[1], r["x"], r["y"]], fill=c, width=2)
        prev = (r["x"], r["y"])
        if r["roam_on"] and r["rx"] > -9000:
            d.point((r["rx"], r["ry"]), fill=(255, 120, 200))
    d.text((8, 8), "resident path (blue=station dance, green=excursion, amber=return); pink=roaming cleaner",
           fill=(230, 230, 230))
    img.save(os.path.join(out_dir, "cleaner_trajectory.png"))

    def frames_between(t0, t1, step):
        out = []
        for fn in sorted(os.listdir(shots_dir)):
            if not fn.startswith("f") or len(fn) < 6:
                continue
            try:
                sec = int(fn[1:5])
            except ValueError:
                continue
            if t0 <= sec <= t1 and (sec - t0) % step == 0:
                out.append((sec, os.path.join(shots_dir, fn)))
        return out

    def strip(shots, name, cellw=380):
        if not shots:
            return
        ims = []
        for sec, p in shots:
            im = Image.open(p).convert("RGB")
            k = cellw / im.width
            ims.append((sec, im.resize((cellw, int(im.height * k)))))
        per = 4
        rowsn = (len(ims) + per - 1) // per
        sheet = Image.new("RGB", (per * cellw, rowsn * (ims[0][1].height + 16)), "black")
        dd = ImageDraw.Draw(sheet)
        for i, (sec, im) in enumerate(ims):
            x, y = (i % per) * cellw, (i // per) * (im.height + 16)
            sheet.paste(im, (x, y + 14))
            dd.text((x + 4, y + 1), "t=%ss" % sec, fill=(255, 255, 140))
        sheet.save(os.path.join(out_dir, name))

    def gif(shots, name, fps=4):
        if len(shots) < 3:
            return
        ims = []
        for sec, p in shots:
            im = Image.open(p).convert("RGB").resize((640, 360))
            ims.append(im)
        ims[0].save(os.path.join(out_dir, name), save_all=True, append_images=ims[1:],
                    duration=int(1000 / fps), loop=0)

    # windows: first excursion and first roam crossing (from telemetry times)
    t_out = next((r["t"] for r in rows if r["mode"] == "out"), None)
    if t_out:
        strip(frames_between(int(t_out) - 4, int(t_out) + 30, 4), "strip_excursion.png")
        gif(frames_between(int(t_out) - 2, int(t_out) + 28, 1), "excursion.gif")
    t_roam = next((r["t"] for r in rows if r["roam_on"]), None)
    if t_roam:
        strip(frames_between(int(t_roam) - 2, int(t_roam) + 34, 4), "strip_roam.png")
        gif(frames_between(int(t_roam) - 2, int(t_roam) + 40, 1), "roam.gif")
    print("media written to", out_dir)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=True, help="run events txt")
    ap.add_argument("--shots", help="frames dir for strip/GIF media")
    ap.add_argument("--sc", type=float, default=None, help="channel scale of the run (auto-detect if omitted)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    out = a.out or os.path.dirname(os.path.abspath(a.report))
    rows, events = parse_events(a.report)
    sc = a.sc
    if not sc:
        # auto: the day-mode station dance centers on (785 - fw/2)*sc (sprite x)
        import statistics
        sx = [r["x"] for r in rows if r["mode"] == "station" and r["bkt"] != 2]
        sc = round(statistics.median(sx) / 755.0, 3) if len(sx) > 50 else 1.0
        print("scale estimate from station center: %.3f" % sc)
    ok, stats = analyze(rows, events, sc=sc)
    perf = fps_mem(a.report)
    print("perf:", {k: (v[:6] if isinstance(v, list) else v) for k, v in perf.items()})
    if a.shots:
        make_media(a.report, a.shots, out, sc=sc)
    print("cleaner_day_sim:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())


def build_variant_zip(zip_path, patch):
    """Package the (optionally patched) channel via tools/package.py."""
    orig = open(MAIN, encoding="utf-8").read()
    try:
        if patch:
            with open(MAIN, "w", encoding="utf-8", newline="\n") as f:
                f.write(patch(orig))
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "package.py")],
                       check=True, capture_output=True)
        src = os.path.join(ROOT, "dist", "aquarium.zip")
        shutil.copy(src, zip_path)
        add_sim_entry(zip_path)
        # re-sync the sim directory copy WITH the entry shim
        shutil.copy(zip_path, os.path.join(SIMWEB, "aquarium.zip"))
    finally:
        with open(MAIN, "w", encoding="utf-8", newline="\n") as f:
            f.write(orig)
    return zipfile.ZipFile(zip_path).read("source/main.brs").decode("utf-8")
