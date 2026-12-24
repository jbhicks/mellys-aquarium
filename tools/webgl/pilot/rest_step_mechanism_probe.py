#!/usr/bin/env python3
"""rest_step_mechanism_probe.py - is the 5,872-px paused-tank rest step a reef arrival, or something else?

Why this file exists. `pilot/fixtures/school_spacing_tv_v6.txt` recorded a paused tank that, eight reads into a
long post-pause control, stepped once by 5,872 grid px and then held - mechanism unnamed. This probe tests
Hypothesis H1: EVERY mid-pause pixel jump correlates 1-to-1 with a `loadReef()` async GLB arrival (a change in
the scene signature: children count, `__rocks`/`__corals` lengths, mesh count, or texture `.complete` flips).
And once all 76 CORAL_SCANS + 47 rocks have arrived, does the paused tank hold at 0 changed pixels?

Protocol. Boot, wait for the full fleet (18 fish) holding 5s - the same pause timing school_overlap_probe.py uses,
right as reef streaming begins - move the camera to tv-16x9, pauseAll(true), then:
  Phase 1: read 0 at the pause, then a read every --sample-interval seconds while the reef streams in, each
           reporting the pixel step vs the previous read AND the scene signature's change or not.
  Phase 2: once corals >= 76 and rocks >= 47 (or --max-wait-sec), take a fresh baseline and --post-reads
           untouched reads spaced the same apart. PASS is 0 changed pixels across every one.
Report-only: hides nothing, moves nothing, wires no gate.

Harness rule (same as every frozen-frame probe here): tools/webgl is live-reload-watched, so the in-flight
record is written under unwatched tmp/ and published to --record only AFTER the browser closes.

usage (repo root, SYSTEM python3 - that is where playwright lives; PIL does not) :
    python3 tools/webgl/pilot/rest_step_mechanism_probe.py \
        --record tools/webgl/pilot/fixtures/rest_step_mechanism_v1.txt
"""
import argparse
import os
import shutil
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402
import time

URL = os.environ.get("AQUARIUM_STUDIO", "http://<CANONICAL_HOST>:8091/tools/webgl/index.html")
STRIDE = 2                       # an analysis cell is a 2x2 block of frame pixels, as in the school probe
ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle", "--use-angle=swiftshader",
        "--enable-unsafe-swiftshader"]
MAX_FISH = 18                    # fish.js MAX_FISH; a plateau short of this is a partly-filled tank, not a fleet
WANT_CORALS = 113                # full-scene count measured in v1: CORAL_SCANS placements plus authored coral.js objects
WANT_ROCKS = 52                  # full-scene count measured in v1: streamed rocks plus authored coral.js rocks
TV_POS = [0, 2.6, 46]            # tv-16x9 camera
TV_LOOK = [0, 0, -4]
SIG_KEYS = ["children", "rocks", "corals", "meshes", "tex_loaded", "reef_flag"]

# One render, then the stride-2 luma grid AND the exact scene signature, in the same evaluate: a signature
# read in a separate round trip could land between two renders and misattribute the step.
SNAP = """
() => {
  window.__composer.render();
  const cv = window.__renderer.domElement;
  const oc = new OffscreenCanvas(cv.width, cv.height);
  const cx = oc.getContext('2d', { willReadFrequently: true });
  cx.drawImage(cv, 0, 0);
  const d = cx.getImageData(0, 0, oc.width, oc.height).data;
  const st = %d, W = Math.floor(oc.width / st), H = Math.floor(oc.height / st);
  const out = new Uint8Array(W * H);
  for (let y = 0, j = 0; y < H; y++) {
    for (let x = 0; x < W; x++, j++) {
      const i = ((y * st) * oc.width + x * st) * 4;
      out[j] = (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]);
    }
  }
  let meshes = 0;
  const texs = new Set();
  window.__scene.traverse((o) => {
    if (!o.isMesh) return;
    meshes++;
    const m = o.material;
    (Array.isArray(m) ? m : [m]).forEach((mm) => {
      if (!mm) return;
      for (const k of ['map', 'normalMap', 'roughnessMap', 'aoMap', 'emissiveMap', 'alphaMap']) {
        if (mm[k]) texs.add(mm[k]);
      }
    });
  });
  // THREE.Texture has no .complete: the underlying HTMLImageElement does
  let loaded = 0;
  texs.forEach((t) => { if (t.image && (t.image.width > 0 || t.image.complete === true)) loaded++; });
  return { w: W, h: H, luma: Array.from(out),
           sig: { children: window.__scene.children.length,
                  rocks: (window.__rocks || []).length,
                  corals: (window.__corals || []).length,
                  meshes: meshes, tex_loaded: loaded, reef_flag: window.__reefLoaded } };
}
""" % STRIDE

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


def diff_grid(a, b, w, h, thresh=6.0):
    """Compare two stride-2 flat luma sequences cell by cell (len == w*h).

    Returns {"px_gt1", "px_gt_thresh", "max_abs", "y_min", "y_max", "bottom_half_share"} where the y figures
    bound the rows holding cells that differ by more than 1 luma, and bottom_half_share is the fraction of
    those cells with y >= h // 2 (0.0 when nothing changed).
    """
    if len(a) != w * h or len(b) != w * h:
        raise ValueError("grid length %d/%d != w*h %d" % (len(a), len(b), w * h))
    px_gt1 = px_gt = 0
    worst = 0
    y_lo = y_hi = -1
    bottom = 0
    half = h // 2
    for i in range(len(a)):
        d = a[i] - b[i]
        d = d if d >= 0 else -d
        if d > 1:
            px_gt1 += 1
            y = i // w
            if y < y_lo or y_lo < 0:
                y_lo = y
            if y > y_hi:
                y_hi = y
            if y >= half:
                bottom += 1
        if d > thresh:
            px_gt += 1
        if d > worst:
            worst = d
    return {"px_gt1": px_gt1,
            "px_gt_thresh": px_gt,
            "max_abs": float(worst),
            "y_min": None if y_lo < 0 else y_lo,
            "y_max": None if y_hi < 0 else y_hi,
            "bottom_half_share": (bottom / px_gt1) if px_gt1 else 0.0}


def correlate_steps(events):
    """Count pixel steps in `events` (per-read dicts with px_gt1_prev, px_gt6_prev, scene_sig) and how many of
    them coincide with a scene-signature change - the 1-to-1 claim of Hypothesis H1."""
    pixel_steps = explained = unexplained = 0
    for i, ev in enumerate(events):
        if ev["px_gt1_prev"] > 0:
            pixel_steps += 1
            prev_sig = events[i - 1]["scene_sig"] if i > 0 else None
            if ev["scene_sig"] != prev_sig:
                explained += 1
            else:
                unexplained += 1
    if pixel_steps == 0:
        verdict = "NO_STEPS_OBSERVED"
    elif unexplained == 0:
        verdict = "H1_CONFIRMED"
    else:
        verdict = "UNEXPLAINED_DRIFT_REMAINS"
    return {"pixel_steps": pixel_steps, "explained_by_scene": explained,
            "unexplained_steps": unexplained, "verdict": verdict}


def scratch_path(record_path):
    """The unwatched in-flight record path: <repo_root>/tmp/inflight-<basename>, never under tools/webgl/."""
    # this file is 3 directories below the repo root (tools/webgl/pilot/), so FOUR dirnames reach it
    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    tmp_dir = os.path.join(repo_root, "tmp")
    return os.path.join(tmp_dir, "inflight-" + os.path.basename(record_path))


def selftest():
    """Planted grids and event lists: the analysis must count, locate and correlate, and stay silent when there is
    nothing to count."""
    w, h = 20, 20
    a = [50] * (w * h)
    ok = fails = 0

    def check(label, got, want):
        nonlocal ok, fails
        if got == want:
            ok += 1
            print("ok     %-52s got %s" % (label, got))
        else:
            fails += 1
            print("FAIL   %-52s got %s want %s" % (label, got, want))

    # 1. identical grids are silence
    d = diff_grid(a, list(a), w, h)
    check("an identical read is silence", (d["px_gt1"], d["px_gt_thresh"], d["y_min"]), (0, 0, None))
    check("...and has no bottom-half share", d["bottom_half_share"], 0.0)

    # 2. a bottom-half sand patch change: fully located below the mid line, and fully counted there
    b = list(a)
    for y in range(12, 16):
        for x in range(4, 8):
            b[y * w + x] = 120
    d = diff_grid(a, b, w, h)
    check("a bottom-half patch is counted", (d["px_gt1"], d["px_gt_thresh"]), (16, 16))
    check("and its rows are named", (d["y_min"], d["y_max"]), (12, 15))
    check("and it sits wholly in the bottom half", d["bottom_half_share"], 1.0)
    check("and its worst step", d["max_abs"], 70.0)
    c = list(a)
    for y in range(2, 6):
        for x in range(4, 8):
            c[y * w + x] = 120
    d = diff_grid(a, c, w, h)
    check("a top-half patch shares 0.0 bottom", d["bottom_half_share"], 0.0)
    check("and its rows are the top rows", (d["y_min"], d["y_max"]), (2, 5))

    # 3. sub-threshold dither vs a real step, in the same units
    d = diff_grid(a, [x + 2 if i == 3 else x for i, x in enumerate(a)], w, h)
    check("a 2-luma dither is px_gt1 but under the 6-luma threshold",
          (d["px_gt1"] > 0, d["px_gt_thresh"]), (True, 0))
    d = diff_grid(a, [x + 20 if i == 3 else x for i, x in enumerate(a)], w, h)
    check("a 20-luma step crosses both counts", (d["px_gt1"] > 0, d["px_gt_thresh"] > 0), (True, True))

    # 4. H1 confirmed: every pixel step rides a scene-signature change
    sig1 = (10, 47, 76, 90, 12, 1)
    sig2 = (11, 47, 77, 95, 12, 1)
    ev = [{"read": 1, "px_gt1_prev": 100, "px_gt6_prev": 40, "scene_sig": sig1},
          {"read": 2, "px_gt1_prev": 0, "px_gt6_prev": 0, "scene_sig": sig1},
          {"read": 3, "px_gt1_prev": 5872, "px_gt6_prev": 900, "scene_sig": sig2}]
    check("all steps explained by arrivals -> H1_CONFIRMED", correlate_steps(ev)["verdict"], "H1_CONFIRMED")
    r = correlate_steps(ev)
    check("...and counted", (r["pixel_steps"], r["explained_by_scene"], r["unexplained_steps"]), (2, 2, 0))

    # 5. a pixel step with an unchanged scene_sig: the mechanism is NOT arrivals
    ev = [{"read": 1, "px_gt1_prev": 100, "px_gt6_prev": 40, "scene_sig": sig1},
          {"read": 2, "px_gt1_prev": 5872, "px_gt6_prev": 900, "scene_sig": sig1}]
    r = correlate_steps(ev)
    check("an unexplained step is named", r["verdict"], "UNEXPLAINED_DRIFT_REMAINS")
    check("...and counted as unexplained", r["unexplained_steps"], 1)

    # 6. no pixel steps at all
    ev = [{"read": 1, "px_gt1_prev": 0, "px_gt6_prev": 0, "scene_sig": sig1},
          {"read": 2, "px_gt1_prev": 0, "px_gt6_prev": 0, "scene_sig": sig2}]
    check("a still tank says so", correlate_steps(ev)["verdict"], "NO_STEPS_OBSERVED")

    # 3b. the read-0 baseline IS an event: a step on read 1 whose signature matches the baseline's must be
    #     unexplained, not falsely "explained by a scene change" against a None
    ev = [{"read": 0, "px_gt1_prev": 0, "px_gt6_prev": 0, "scene_sig": sig1},
          {"read": 1, "px_gt1_prev": 500, "px_gt6_prev": 40, "scene_sig": sig1}]
    r = correlate_steps(ev)
    check("a read-1 step with the baseline's own sig is unexplained", r["verdict"],
          "UNEXPLAINED_DRIFT_REMAINS")
    check("...and counted as unexplained_steps == 1", r["unexplained_steps"], 1)

    # 7. the scratch path lives under <repo_root>/tmp/, never inside tools/webgl/
    sp = scratch_path("tools/webgl/pilot/fixtures/rest_step_mechanism_v1.txt")
    repo_root = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    check("scratch is under <repo_root>/tmp/", sp.startswith(os.path.join(repo_root, "tmp") + os.sep), True)
    check("scratch is not inside tools/webgl/", os.sep + "tools" + os.sep + "webgl" + os.sep in sp, False)
    check("scratch keeps the record's basename", os.path.basename(sp), "inflight-rest_step_mechanism_v1.txt")
    check("scratch is not under tools/tmp/",
          os.path.basename(os.path.dirname(os.path.dirname(sp))) != "tools", True)

    print("rest_step_mechanism_probe selftest: %s (%d of %d checks)"
          % ("PASS" if not fails else "FAIL", ok, ok + fails))
    return 0 if not fails else 1


def main():
    ap = argparse.ArgumentParser(description="is the paused-tank rest step a reef GLB arrival, or something else")
    ap.add_argument("--url", default=URL)
    ap.add_argument("--record", default=None, metavar="PATH")
    ap.add_argument("--max-wait-sec", type=int, default=180,
                    help="max seconds to sample during the reef arrival phase")
    ap.add_argument("--sample-interval", type=float, default=2.5, help="seconds between arrival-phase reads")
    ap.add_argument("--post-reads", type=int, default=12,
                    help="untouched consecutive reads after the reef counts hit target")
    ap.add_argument("--threshold", type=float, default=6.0, help="the instrument's luma threshold")
    ap.add_argument("--wait-until", choices=("domcontentloaded", "load"), default="domcontentloaded",
                    help="pg.goto wait condition; domcontentloaded lets phase 1 catch mid-load reef arrivals")
    ap.add_argument("--fleet-hold-sec", type=int, default=0,
                    help="seconds the full fleet must hold before pausing; 0 breaks the moment it fills")
    ap.add_argument("--selftest", action="store_true", help="check the analysis on planted inputs, no browser")
    a = ap.parse_args()
    if a.selftest:
        return selftest()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("this probe needs playwright: run it with system python3, not .venv/bin/python")

    lines = []
    reads = []          # (t_sec, grid dict) for phase 1
    events = []         # correlate_steps input
    navs_close = -1

    def p(s=""):
        print(s)
        lines.append(s)
        if scratch:
            with open(scratch, "w", encoding="utf8") as fh:
                fh.write("\n".join(lines) + "\n")

    # Harness rule: tools/webgl is live-reload-watched; an in-flight record written there reloads the page being
    # measured. Scratch under unwatched tmp/, published after the browser closes.
    scratch = scratch_path(a.record) if a.record else None
    if scratch:
        os.makedirs(os.path.dirname(scratch), exist_ok=True)

    p("rest step mechanism probe - %s" % a.url)
    p("hypothesis H1: every mid-pause pixel jump is a loadReef() GLB arrival; once all %d corals + %d rocks have"
      % (WANT_CORALS, WANT_ROCKS))
    p("arrived, the paused tank holds at 0 changed pixels. Grid %dx%d at stride %d; threshold %.1f luma."
      % (1280 // STRIDE, 800 // STRIDE, STRIDE, a.threshold))
    p("record: %s (in-flight under %s until the browser closes)" % (a.record or "none", scratch or "n/a"))
    p("boot config: wait_until=%s fleet_hold_sec=%d" % (a.wait_until, a.fleet_hold_sec))

    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=ARGS)
        except Exception:
            b = pw.chromium.launch(headless=True, args=ARGS)
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        pg.add_init_script("try{sessionStorage.__navs=(+sessionStorage.__navs||0)+1}catch(e){}")
        try:
            strip_live_reload(pg, a.url)
            pg.goto(a.url, wait_until=a.wait_until, timeout=120000)
            pg.wait_for_function("() => window.__composer && window.pauseAll && window.__fleet", timeout=120000)
            pg.wait_for_function("() => window.__fleet && window.__fleet.length > 0", timeout=180000)
            # THE FLEET FILLS AS GLBS STREAM IN and pauseAll(true) freezes the spawner: wait for the full fleet
            # holding fleet_hold_sec (default 0 = break the instant it fills, catching the exact moment
            # loadReef() starts streaming). Poll every 1s so the hold is measured in seconds, not 5s slices.
            last, hold, waited = -1, 0, 0
            while waited < 300:
                n = pg.evaluate("() => window.__fleet.length")
                hold = hold + 1 if n == last else 0
                if hold in (0, a.fleet_hold_sec) or waited == 0:
                    p("  boot: %d fish after %ds" % (n, waited))
                if n >= MAX_FISH and hold >= a.fleet_hold_sec:
                    break
                last = n
                pg.wait_for_timeout(1000)
                waited += 1
            else:
                p("  SETTLE TIMEOUT after %ds: pausing anyway at %d fish - NOT a full-tank measurement"
                  % (waited, last))
            st = pg.evaluate(SETUP, {"pos": TV_POS, "look": TV_LOOK})
            navs_at_pause = pg.evaluate("() => +sessionStorage.__navs || 0")
            p("PAGE LOADS at pause: %d" % navs_at_pause)
            p("  PAUSED at %d fish, camera %s" % (st["fleet"], st["pos"]))

            # ---- Phase 1: mid-load paused sampling -------------------------------
            t0 = time.monotonic()
            r0 = pg.evaluate(SNAP)
            reads.append((0.0, r0))
            p("  read 0 (t=0.0s): baseline; grid %dx%d; sig %s"
              % (r0["w"], r0["h"], tuple(r0["sig"][k] for k in SIG_KEYS)))
            prev = r0
            prev_sig = tuple(prev["sig"][k] for k in SIG_KEYS)
            # read 0 IS an event: without it, read 1 would compare its sig against None and call ANY step on
            # read 1 "explained by a scene change", even an unchanged signature
            events.append({"read": 0, "px_gt1_prev": 0, "px_gt6_prev": 0, "scene_sig": prev_sig})
            deadline = t0 + a.max_wait_sec
            target_hit = False
            extra_left = 0
            i = 0
            while True:
                if time.monotonic() >= deadline and not target_hit:
                    p("  MAX-WAIT reached after %ds: reef may be short of %d/%d - sampling stops"
                      % (a.max_wait_sec, WANT_ROCKS, WANT_CORALS))
                    break
                if target_hit and extra_left <= 0:
                    break
                pg.wait_for_timeout(int(a.sample_interval * 1000))
                i += 1
                cur = pg.evaluate(SNAP)
                t = time.monotonic() - t0
                d_prev = diff_grid(prev["luma"], cur["luma"], cur["w"], cur["h"], a.threshold)
                d_r0 = diff_grid(r0["luma"], cur["luma"], cur["w"], cur["h"], a.threshold)
                sig = tuple(cur["sig"][k] for k in SIG_KEYS)
                sig_changed = sig != prev_sig
                reads.append((t, cur))
                events.append({"read": i, "px_gt1_prev": d_prev["px_gt1"], "px_gt6_prev": d_prev["px_gt_thresh"],
                               "scene_sig": sig})
                p("  read %d t=%.1fs: px_gt1_prev=%s px_gt6_prev=%s | vs read0: px_gt1=%s y_range=%s bottom=%.2f"
                  % (i, t, format(d_prev["px_gt1"], ","), format(d_prev["px_gt_thresh"], ","),
                     format(d_r0["px_gt1"], ","),
                     "none" if d_r0["y_min"] is None else "%s-%s" % (d_r0["y_min"], d_r0["y_max"]),
                     d_r0["bottom_half_share"],))
                p("        rocks=%d corals=%d meshes=%d tex_loaded=%d reef_flag=%s; scene_sig %s"
                  % (cur["sig"]["rocks"], cur["sig"]["corals"], cur["sig"]["meshes"],
                     cur["sig"]["tex_loaded"], cur["sig"]["reef_flag"],
                     "CHANGED %s -> %s" % (prev_sig, sig) if sig_changed else "unchanged %s" % (sig,)))
                if cur["sig"]["rocks"] >= WANT_ROCKS and cur["sig"]["corals"] >= WANT_CORALS:
                    if not target_hit:
                        target_hit = True
                        extra_left = 2
                        p("  reef target reached (rocks>=%d, corals>=%d): taking %d more reads"
                          % (WANT_ROCKS, WANT_CORALS, extra_left))
                    else:
                        extra_left -= 1
                prev = cur
                prev_sig = sig
            if not target_hit:
                p("  NOTE: the reef never reached %d/%d within --max-wait-sec; the post-load control below is"
                  % (WANT_CORALS, WANT_ROCKS))
                p("        then a PARTLY-arrived reef's control, and its verdict says so.")

            # ---- Phase 2: post-load rest control ---------------------------------
            pg.wait_for_timeout(int(a.sample_interval * 1000))
            post0 = pg.evaluate(SNAP)
            post0_sig = tuple(post0["sig"][k] for k in SIG_KEYS)
            p("  POST-LOAD BASELINE: rocks=%d corals=%d meshes=%d tex_loaded=%d sig %s"
              % (post0["sig"]["rocks"], post0["sig"]["corals"], post0["sig"]["meshes"],
                 post0["sig"]["tex_loaded"], post0_sig))
            max_px_gt1_post = 0
            stable = True
            for j in range(1, a.post_reads + 1):
                pg.wait_for_timeout(int(a.sample_interval * 1000))
                cur = pg.evaluate(SNAP)
                d = diff_grid(post0["luma"], cur["luma"], cur["w"], cur["h"], a.threshold)
                max_px_gt1_post = max(max_px_gt1_post, d["px_gt1"])
                sig = tuple(cur["sig"][k] for k in SIG_KEYS)
                if sig != post0_sig:
                    stable = False
                p("  post read %d: px_gt1=%s px_gt6=%s vs post0; sig %s"
                  % (j, format(d["px_gt1"], ","), format(d["px_gt_thresh"], ","),
                     "STABLE" if sig == post0_sig else "CHANGED -> %s" % (sig,)))
            if max_px_gt1_post == 0:
                p("  POST-LOAD REST CONTROL: PASS (0 px across %d reads)" % a.post_reads)
            else:
                p("  POST-LOAD REST CONTROL: FAIL (max %s px_gt1 across %d reads; sig stable: %s)"
                  % (format(max_px_gt1_post, ","), a.post_reads, stable))

            p("")
            p("CORRELATION SUMMARY (phase 1, %d steps sampled):" % len(events))
            r = correlate_steps(events)
            p("  pixel_steps=%d explained_by_scene=%d unexplained_steps=%d -> %s"
              % (r["pixel_steps"], r["explained_by_scene"], r["unexplained_steps"], r["verdict"]))
        except Exception as exc:                      # noqa: BLE001 - the record below is the finding either way
            p("RUN ABORTED: %s: %s" % (type(exc).__name__, str(exc)[:200]))
        finally:
            try:
                navs_close = pg.evaluate("() => +sessionStorage.__navs || 0")
            except Exception:
                navs_close = -1
            b.close()
        p("PAGE LOADS at close: %d (browser opens with the first load). %s"
          % (navs_close, "CLEAN" if navs_close == 1 else "INTERRUPTED"))
        if scratch:
            shutil.move(scratch, a.record)
            print("record published: %s" % a.record)
    return 0 if navs_close == 1 else 1


if __name__ == "__main__":
    sys.exit(main())