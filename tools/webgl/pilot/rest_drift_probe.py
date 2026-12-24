#!/usr/bin/env python3
"""rest_drift_probe.py - does a PAUSED tank draw the same frame twice, and if not, WHERE does it differ?

Why this file exists. `pilot/school_overlap_probe.py` measures a school of fish by hiding it, rendering again, and
diffing the two frames, so one thing has to be true for its numbers to mean anything: a frozen tank is a frozen
picture. On 2026-12-06 that probe's rest control - render a paused tank several times and touch nothing - answered
0, 0, 0, 0, then 1,285 changed pixels, and it stayed there. A step, not noise. That one line puts a floor under every
residual figure the other probe has printed, including some whose cause this repo's notes still call unnamed. So the
question got its own instrument: how long does the picture keep changing after the fleet is frozen, and what part of it?

What it does. Boots the studio, waits for a full tank, pauses it, then takes reads a beat apart. Every read is compared
with the one before it AND with the first, in the same units the other probe uses (more than 1 luma, and more than the
instrument's 6-luma threshold). When cells differ, it locates them: a bounding box, a worst-case and median step, an
ASCII density map over a 10x10 divide of the frame, and the mean red/green/blue of the changed area, so "sand", "fish"
and "light shaft" are separated by measured colour and position rather than by what I expected to see.

It also listens. `framenavigated`, `pageerror` and `console` events are recorded and printed, because the same page has
several times died mid-measurement with "Execution context was destroyed, most likely because of a navigation" and no
run so far has said which of those two it was.

Report-only: it hides nothing, moves nothing, edits no shipped file, wires no gate.

usage (repo root, SYSTEM python3 - that is where playwright lives; PIL does not) :
    python3 tools/webgl/pilot/rest_drift_probe.py --reads 16 \
        --record tools/webgl/pilot/fixtures/rest_drift_tv_v1.txt
"""
import argparse
import json
import os
import shutil
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit("this probe needs playwright: run it with system python3, not .venv/bin/python")

URL = os.environ.get("AQUARIUM_STUDIO", "http://<CANONICAL_HOST>:8091/tools/webgl/index.html")
STRIDE = 2                      # an analysis cell is a 2x2 block of frame pixels, as in the school probe
ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle", "--use-angle=swiftshader"]
MAX_FISH = 18                   # fish.js MAX_FISH; a plateau short of this is a partly-filled tank, not a fleet

GRAB = """
(o) => {
  // one render, then the canvas: the same read the school probe makes, plus a coarse colour sample so a changed
  // region can be described by measured colour instead of assumed colour
  window.__composer.render();
  const cv = window.__renderer.domElement;
  const oc = new OffscreenCanvas(cv.width, cv.height);
  const cx = oc.getContext('2d', { willReadFrequently: true });
  cx.drawImage(cv, 0, 0);
  const d = cx.getImageData(0, 0, oc.width, oc.height).data;
  const st = o.stride, W = Math.floor(oc.width / st), H = Math.floor(oc.height / st);
  const out = new Uint8Array(W * H);
  for (let y = 0, j = 0; y < H; y++) {
    for (let x = 0; x < W; x++, j++) {
      const i = ((y * st) * oc.width + x * st) * 4;
      out[j] = (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]);
    }
  }
  const C = o.coarse, cw = Math.floor(oc.width / C), ch = Math.floor(oc.height / C);
  const rgb = [new Float64Array(C * C), new Float64Array(C * C), new Float64Array(C * C)];
  for (let cy = 0; cy < C; cy++) {
    for (let cxi = 0; cxi < C; cxi++) {
      let r = 0, g = 0, b = 0, n = 0;
      for (let y = cy * ch; y < (cy + 1) * ch; y += 3) {
        for (let x = cxi * cw; x < (cxi + 1) * cw; x += 3) {
          const i = (y * oc.width + x) * 4;
          r += d[i]; g += d[i + 1]; b += d[i + 2]; n++;
        }
      }
      rgb[0][cy * C + cxi] = r / n; rgb[1][cy * C + cxi] = g / n; rgb[2][cy * C + cxi] = b / n;
    }
  }
  return {w: W, h: H, stride: st, luma: Array.from(out), full: [oc.width, oc.height],
          rgb: rgb.map(x => Array.from(x)), coarse: C, fish: window.__fleet.length};
}
"""

SETUP = """
(v) => {
  window.pauseAll(true);
  const cam = window.__camera;
  cam.position.set(v.pos[0], v.pos[1], v.pos[2]);
  cam.lookAt(v.look[0], v.look[1], v.look[2]);
  cam.updateMatrixWorld(true);
  window.__composer.render();
  return {pos: [cam.position.x, cam.position.y, cam.position.z], fleet: (window.__fleet || []).length};
}
"""


def diff_vs(a, b, w, threshold):
    """Compare two reads cell by cell. Returns (cells >1 luma, cells >threshold, bbox, worst, median)."""
    over = over_thr = worst = 0
    x0 = y0 = 10 ** 9
    x1 = y1 = -1
    steps = []
    for i in range(len(a)):
        d = a[i] - b[i]
        d = d if d >= 0 else -d
        if d > 1:
            over += 1
            steps.append(d)
            x, y = i % w, i // w
            if x < x0:
                x0 = x
            if x > x1:
                x1 = x
            if y < y0:
                y0 = y
            if y > y1:
                y1 = y
            if d > worst:
                worst = d
            if d > threshold:
                over_thr += 1
    if not steps:
        return 0, 0, None, 0, 0
    steps.sort()
    return over, over_thr, (x0, y0, x1, y1), worst, steps[len(steps) // 2]


def changed_cells(a, b, w):
    """The set of cell indices that differ by more than 1 luma."""
    return set(i for i in range(len(a)) if abs(a[i] - b[i]) > 1)


def density_map(mask, w, h, cells=10):
    """An ASCII map of where the change sits: ' ' for none, '@' for dense. Text, because this probe has no images."""
    glyph = " .:-=+*#%@"
    rows = []
    step_x = max(1, w // 120)
    step_y = max(1, h // 120)
    for cy in range(cells):
        line = ""
        for cx in range(cells):
            n = 0
            for y in range(h * cy // cells, h * (cy + 1) // cells, step_y):
                base = y * w
                for x in range(w * cx // cells, w * (cx + 1) // cells, step_x):
                    if base + x in mask:
                        n += 1
            line += glyph[0] if not n else glyph[min(9, int(n ** 0.5))]
        rows.append(line)
    return rows


def colour_of(mask, first, second, w, h, coarse):
    """Mean colour of the changed area, read off the coarse samples those cells fall in. None if nothing changed."""
    idx = set()
    for i in mask:
        gx, gy = i % w, i // w
        cxi = min(coarse - 1, int(gx / w * coarse))
        cyi = min(coarse - 1, int(gy / h * coarse))
        idx.add(cyi * coarse + cxi)
    if not idx:
        return None
    out = []
    for src in (first, second):
        r = sum(src[0][k] for k in idx) / len(idx)
        g = sum(src[1][k] for k in idx) / len(idx)
        b = sum(src[2][k] for k in idx) / len(idx)
        out.append((round(r, 1), round(g, 1), round(b, 1)))
    return (out[0], out[1], len(idx))


def selftest():
    """Planted frames: the diff must count, locate and colour a change, and be silent when there is none."""
    w, h = 20, 20
    a = [50] * (w * h)
    b = list(a)
    ok = fails = 0

    def check(label, got, want):
        nonlocal ok, fails
        if got == want:
            ok += 1
            print("ok     %-44s got %s" % (label, got))
        else:
            fails += 1
            print("FAIL   %-44s got %s want %s" % (label, got, want))

    check("an identical read is silence", diff_vs(a, b, w, 6.0)[:2], (0, 0))
    for y in range(2, 6):
        for x in range(1, 5):
            b[y * w + x] = 200            # a bright 4x4 square near the top left
    over, thr, bbox, worst, med = diff_vs(a, b, w, 6.0)
    check("a planted square is counted", (over, thr), (16, 16))
    check("and bounded", bbox, (1, 2, 4, 5))
    check("worst and median step", (worst, med), (150, 150))
    check("a 1-luma dither is not drift",
          diff_vs(a, [x + 1 if i == 3 else x for i, x in enumerate(a)], w, 6.0)[0], 0)
    check("2 luma is", diff_vs(a, [x + 2 if i == 3 else x for i, x in enumerate(a)], w, 6.0)[0], 1)
    m = changed_cells(a, b, w)
    check("the cell set is the same count", len(m), 16)
    rows = density_map(m, w, h)
    check("the map marks 10 rows of 10", (len(rows), len(rows[0])), (10, 10))
    # the square spans grid rows 2-5, which in a 10x10 divide of a 20-row frame is map rows 1 and 2, and nothing below
    check("and marks only the map rows it spans",
          (any(c != " " for c in rows[1]), any(c != " " for c in rows[2]),
           all(c == " " for row in rows[3:] for c in row)), (True, True, True))
    rgb = [[[10.0] * (4 * 4) for _ in range(3)], [[80.0] * (4 * 4) for _ in range(3)]]
    got = colour_of(m, rgb[0], rgb[1], w, h, 4)
    # the square covers 4x4 grid cells, which is 2 of the 4x4 coarse samples: y=2,3 land in band 0 and y=4,5 in band 1
    check("the colour of that area is reported", (got[0], got[1], got[2]), ((10.0, 10.0, 10.0), (80.0, 80.0, 80.0), 2))
    print("rest_drift_probe selftest: %s (%d of %d checks)" % ("PASS" if not fails else "FAIL", ok, ok + fails))
    return 0 if not fails else 1


def main():
    ap = argparse.ArgumentParser(description="does a paused tank draw the same frame twice, and where not")
    ap.add_argument("--url", default=URL)
    ap.add_argument("--view", default="tv-16x9", choices=["tv-16x9", "wide", "corner-left"])
    ap.add_argument("--reads", type=int, default=12, help="reads after the pause; the first is the baseline")
    ap.add_argument("--post-setup-ms", type=int, default=2500,
                    help="page airtime allowed between moving the camera and the first read (0 = read the uncorrected "
                         "frame, which is what a probe that races the page does)")
    ap.add_argument("--gap-ms", type=int, default=1200, help="sleep between reads, so the page's own loop renders too")
    ap.add_argument("--warmup-reads", type=int, default=0, help="renders to take BEFORE the baseline")
    ap.add_argument("--threshold", type=float, default=6.0)
    ap.add_argument("--coarse", type=int, default=16, help="colour samples per axis")
    ap.add_argument("--max-settle-s", type=int, default=300, metavar="N")
    ap.add_argument("--keep-going", action="store_true", help="do not stop at the first differing read")
    ap.add_argument("--record", default=None, metavar="PATH")
    ap.add_argument("--json", default=None, metavar="PATH", help="also dump the raw reads (they are large)")
    ap.add_argument("--selftest", action="store_true", help="check the analysis on planted frames, no browser")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    pos, look = {"tv-16x9": ([0, 2.6, 44], [0, 0, -4]),
                 "wide": ([0, 2.6, 48], [0, 0, -4]),
                 "corner-left": ([-17, 1.3, 30], [-6, -1, -10])}[a.view]
    lines = []
    events = []
    reads = []
    verdict = "no differing read was seen"

    # Same harness rule as pilot/school_overlap_probe.py: tools/webgl is live-reload-watched, so a record written
    # there while the studio page is open reloads the page this probe is reading. Write to unwatched scratch during the
    # run, publish to the fixture path at the end (and after the browser is gone).
    scratch = None
    if a.record:
        tmp_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tmp")
        os.makedirs(tmp_dir, exist_ok=True)
        scratch = os.path.join(tmp_dir, "inflight-" + os.path.basename(a.record))

    def flush():
        if not scratch:
            return
        with open(scratch, "w", encoding="utf8") as fh:
            fh.write("\n".join(lines) + "\n")

    def publish():
        if not (scratch and a.record):
            return
        flush()
        shutil.copyfile(scratch, a.record)

    def p(s=""):
        print(s)
        lines.append(s)
        flush()

    p("rest drift probe - %s" % a.url)
    p("harness rule: the in-flight record lives under tmp/ and is published only after the browser closes, because"
      " tools/webgl/serve.py reloads every open studio page when tools/webgl changes (measured: it was eating runs)")
    p("view %s, camera %s look %s; an analysis cell is a %dx%d block of frame pixels; threshold %.1f luma"
      % (a.view, pos, look, STRIDE, STRIDE, a.threshold))
    p("question: after pauseAll(true), does the picture keep changing, and which part of it?")
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=ARGS)
        except Exception:
            b = pw.chromium.launch(headless=True, args=ARGS)
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        pg.on("crash", lambda _p: events.append("PAGE CRASHED (the renderer died; no navigation happened)"))
        pg.on("framenavigated", lambda f: events.append("framenavigated: %s" % f.url))
        pg.on("requestfailed", lambda r: events.append("requestfailed: %s (%s)" % (r.url[:120], r.failure)))
        pg.on("pageerror", lambda e: events.append("pageerror: %s" % str(e)[:200]))
        pg.on("console", lambda m: events.append("console (%s): %s" % (m.type, m.text[:180]))
              if m.type in ("error", "warning") else None)
        try:
            strip_live_reload(pg, a.url)  # strip bus-reload script
            pg.goto(a.url, wait_until="load", timeout=120000)
            pg.wait_for_function("() => window.__fleet && window.__fleet.length > 0", timeout=180000)
            last, hold, waited = -1, 0, 0
            while waited < a.max_settle_s:
                n = pg.evaluate("() => window.__fleet.length")
                hold = hold + 5 if n == last else 0
                if hold in (0, 5) or waited == 0:
                    p("  boot: %d fish after %ds" % (n, waited))
                if n >= MAX_FISH and hold >= 10:
                    break
                last = n
                pg.wait_for_timeout(5000)
                waited += 5
            else:
                p("  SETTLE TIMEOUT after %ds: pausing anyway at %d fish - NOT a full-tank measurement"
                  % (a.max_settle_s, last))
            st = pg.evaluate(SETUP, {"pos": pos, "look": look})
            # The wait is the experiment, not housekeeping. A school probe that starts reading the instant it moves the
            # camera converges on a frame the page has not corrected yet (its own synchronous reads starve the page's
            # animation loop), and then the correction lands as a step. With the wait at 0 that step is what the reads
            # should catch, and this probe can say WHERE it is.
            pg.wait_for_timeout(a.post_setup_ms)
            p("  PAUSED at %d fish, camera %s" % (st["fleet"], st["pos"]))
            for _k in range(a.warmup_reads):
                pg.evaluate(GRAB, {"stride": STRIDE, "coarse": a.coarse})
            stop = False
            for i in range(a.reads):
                r = pg.evaluate(GRAB, {"stride": STRIDE, "coarse": a.coarse})
                reads.append(r)
                if i == 0:
                    p("  read 0: baseline; frame %dx%d, grid %dx%d" % (r["full"][0], r["full"][1], r["w"], r["h"]))
                else:
                    o1, t1, bb, worst, med = diff_vs(reads[0]["luma"], r["luma"], r["w"], a.threshold)
                    op, tp, _b2, wp, _mp = diff_vs(reads[i - 1]["luma"], r["luma"], r["w"], a.threshold)
                    p("  read %d (~%ds after the pause): vs baseline %s px over 1 luma (%s over %.1f), vs the previous"
                      " read %s px (%s over %.1f); worst %d luma, median %d%s"
                      % (i, a.gap_ms * i // 1000, format(o1, ","), format(t1, ","), a.threshold, format(op, ","),
                         format(tp, ","), a.threshold, worst, med,
                         "" if not bb else "; box (%d,%d)-(%d,%d) of a %dx%d grid" % (bb[0], bb[1], bb[2], bb[3],
                                                                                       r["w"], r["h"])))
                    if o1:
                        verdict = ("the picture changed with nothing touched: read %d differs from the baseline on "
                                   "%s cells" % (i, format(o1, ",")))
                        mask = changed_cells(reads[0]["luma"], r["luma"], r["w"])
                        col = colour_of(mask, reads[0]["rgb"], r["rgb"], r["w"], r["h"], a.coarse)
                        if col:
                            p("        mean colour over the %d coarse samples covering it: baseline rgb(%s) -> read "
                              "%d rgb(%s)" % (col[2], ", ".join("%.1f" % v for v in col[0]), i,
                                              ", ".join("%.1f" % v for v in col[1])))
                        p("        where it sits (10x10 divide of the frame, ' ' none, '@' dense; top row first):")
                        for row in density_map(mask, r["w"], r["h"]):
                            p("          |%s|" % row)
                        if not a.keep_going:
                            stop = True
                if stop:
                    break
                pg.wait_for_timeout(a.gap_ms)
            else:
                verdict = ("%d reads over ~%ds of rendering, nothing touched, NO cell ever differed: this pipeline "
                           "draws the same frame twice at rest" % (a.reads, a.reads * a.gap_ms // 1000))
        except Exception as exc:                      # noqa: BLE001 - the events are the point, not the exception
            p("RUN ABORTED: %s: %s" % (type(exc).__name__, str(exc)[:200]))
            p("  this instrument exists to say WHICH of those it was, so the event log below is the finding")
        finally:
            b.close()
            publish()
        p("")
        p("VERDICT: %s" % verdict)
        p("page events: %s" % ("none (no navigation, no page error, no console warning)" if not events
                               else "%d" % len(events)))
        for e in events[:12]:
            p("  %s" % e)
        publish()
    p("WHAT THIS MEANS FOR THE OTHER PROBES")
    p("  every frozen-frame figure in this repo is a difference between two renders, so a change at rest is a floor")
    p("  under all of them: a residual smaller than what this probe measures here says nothing about the scene")
    p("  the fleet is seeded per visit, so this is one visit and one tank; a second run is a second arrangement")
    p("  by default the probe stops at the first differing read, because after that the baseline is no longer the")
    p("  picture - which is itself the finding: a paused tank cannot be used as a fixed reference indefinitely")
    if a.json:
        with open(a.json, "w", encoding="utf8") as fh:
            json.dump([{k: v for k, v in r.items() if k != "rgb"} for r in reads], fh)
    p("record: %s" % (a.record or "none (no --record given, nothing on disk)"))
    publish()      # the closing notes belong in the published file too
    if a.record:
        print("record published: %s" % a.record)
    return 0


if __name__ == "__main__":
    sys.exit(main())
