#!/usr/bin/env python3
"""frozen_frame_staleness.py - does a "frozen" frame need a discarded read, and in which pipeline?

WHY. `plane_edge_trace.py --cost-ab` subtracts one frozen frame from another to price a decorative sheet. Its first run
failed its own restore control: after putting the sheet back, the frame had not come back (0.3036 luma mean, 0.3701
after a rescale). In a paused scene with a fixed camera, two reads of the same frame must be identical, so a difference
is the instrument's fault, not the tank's. Rather than guess, this asks the page.

WHAT IT REFUTES. This repo's witness list, `tools/webgl/README.md`, a DECISION-LOG entry, a BOARD row and an
APPROVALS row all carried the claim that "the composer's GTAO pass is one frame stale after any scene change", backed
by a figure of 0.836 luma over 151,695 px. That figure was measured with `RenderPass` **disabled**, which draws no
scene at all - so whatever it read, it was not a frame of the tank. Measured here in pipelines that do render: at
rest, right after writing `pass.enabled`, and right after hiding or restoring the far reef sheet, consecutive reads
agree exactly (0.0 luma over 0 px), and undoing a change returns the frame to 0.0. The claim is therefore false. What
the no-`RenderPass` configurations do between reads is reported from the data below, not asserted: the first version
of this file explained the old figure as such a configuration alternating, and this session it did not move, so the
mechanism of the original number is left **unnamed**.

METHOD. One session, camera at the off-corner witness view, `pauseAll(true)`. Per configuration: read four times
straight after writing the pass flags; settle (read until two consecutive reads agree exactly, counting what was
discarded); read five times at rest; then apply a scene change with **no render in between** - a camera nudge, and
hiding the far sheet, which is what `--cost-ab` does - and read four more times; then undo, settle, and check the
frame back.

CONTROLS. A configuration without `RenderPass` is labelled NOT A DRAWN FRAME and never used to describe the tank. A
read whose mean luma is under 0.5 is BLACK, and black frames agree with each other trivially, so they are reported and
never counted as a clean pass. An undone change that does not return the frame convicts the run. And no sentence
about the no-`RenderPass` cases is written before its own read data: one was, and it read as a finding.

REPORT-ONLY - it edits no file except the record you name, and it re-enables every pass before it closes.

usage (repo root, studio served on :8091):
    python3 tools/webgl/pilot/frozen_frame_staleness.py --record tools/webgl/pilot/fixtures/frozen_frame_staleness_v1.txt
    python3 tools/webgl/pilot/frozen_frame_staleness.py --only "all passes"     # quick single-pipeline answer
    python3 tools/webgl/pilot/frozen_frame_staleness.py --selftest              # offline fixture pin (no :8091)
"""
import argparse
import datetime
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
DEFAULT_FIXTURE = os.path.join(HERE, "fixtures", "frozen_frame_staleness_v1.txt")
EXPECTED_VERDICTS = {
    "verdict, camera nudge": ("first read is not the frame in NO pipeline "
                              "(the first read is the frame)"),
    "verdict, sheet hidden": ("first read is not the frame in NO pipeline "
                              "(the first read is the frame)"),
    "verdict, at rest": ("reads that differ at all in NO pipeline "
                         "(a frozen frame holds bit-identical)"),
    "verdict, right after writing pass.enabled": (
        "first read not the frame in NO pipeline "
        "(a pass toggle needs no throwaway frame either)"),
}
DEFAULT_URL = "http://127.0.0.1:8091/tools/webgl/"
ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle", "--use-angle=swiftshader",
        "--enable-unsafe-swiftshader"]
CAMERA = [-17, 1.3, 30]          # the off-corner witness view (the one V-68 measured)
LOOK = [0, 0, -4]
NUDGE = [0.05, 0.0, 0.0]         # the "scene change": small enough to be one pixel of difference, real all the same
SIZE = [1280, 800]
MAX_SETTLE_RENDERS = 6            # enough to see the difference between "needs one extra frame" and "never settles"

FREEZE = """
([pos, look, w, h]) => {
  window.pauseAll(true);
  window.setShotSize(w, h);
  const c = window.__camera;
  c.position.set(pos[0], pos[1], pos[2]);
  c.lookAt(look[0], look[1], look[2]);
  c.updateProjectionMatrix();
  return true;
}
"""

MOVE_CAMERA = """
([x, y, z]) => {
  const c = window.__camera;
  c.position.set(c.position.x + x, c.position.y + y, c.position.z + z);
  c.updateProjectionMatrix();
  return [c.position.x, c.position.y, c.position.z];
}
"""

SET_DISABLED = """
(names) => {
  window.__composer.passes.forEach(p => { p.enabled = names.indexOf(p.constructor.name) < 0; });
  return window.__composer.passes.map(p => p.constructor.name + ':' + p.enabled);
}
"""

FAR_SHEET = """
() => {
  // the same object --cost-ab prices: a translucent PlaneGeometry, the one furthest back
  let best = null;
  window.__scene.traverse(o => {
    if (!o.isMesh || !o.geometry || o.geometry.type !== 'PlaneGeometry') return;
    const m = Array.isArray(o.material) ? o.material[0] : o.material;
    if (!m || m.transparent !== true || !(m.opacity < 1)) return;
    const p = o.getWorldPosition(new o.position.constructor());
    if (!best || p.z < best.z) best = { uuid: o.uuid, name: o.name || '(unnamed)', z: p.z, opacity: m.opacity };
  });
  return best;
}
"""

SET_VISIBLE = """
([uuid, vis]) => {
  // NO render here on purpose: the point is to read the frame that follows a scene change, so the change must be the
  // only thing that happened. A toggle that renders first hides exactly the effect this test is looking for.
  let n = 0;
  window.__scene.traverse(o => { if (o.uuid === uuid) { o.visible = vis; n++; } });
  return n;
}
"""

READ = """
() => {
  window.__composer.render();
  const cv = window.__renderer.domElement;
  const oc = new OffscreenCanvas(cv.width, cv.height);
  const cx = oc.getContext('2d', { willReadFrequently: true });
  cx.drawImage(cv, 0, 0);
  const d = cx.getImageData(0, 0, oc.width, oc.height).data;
  const L = new Float32Array(oc.width * oc.height);
  for (let i = 0, j = 0; i < d.length; i += 4, j++)
    L[j] = 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
  return { w: oc.width, h: oc.height, L: Array.from(L) };
}
"""


def diff(a, b):
    """Mean and worst luma difference between two reads, and how many pixels moved at all."""
    d = [abs(x - y) for x, y in zip(a["L"], b["L"])]
    moved = sum(1 for x in d if x > 0.5)
    return {"mean_abs": round(sum(d) / float(len(d)), 4), "max_abs": round(max(d), 1), "px_changed": moved}


def mean_luma(read):
    return sum(read["L"]) / float(len(read["L"]))


def settle(pg, why, cap=MAX_SETTLE_RENDERS):
    """Render and read until two consecutive reads agree EXACTLY; report the reads it took and any residual.

    This is the law this repo follows now, so it is measured here rather than assumed: an instrument that cannot tell a
    settled frame from a drifting one is not allowed to quote either.

    NOTE ON THE COUNT, because it once made this file look like it had found staleness when it had not: the first
    comparison needs two reads, so `reads == 2` means "the very first pair already agreed" - no discarded frame. Only
    3 or more means a render was thrown away. Hence `threw_a_way` rather than a bare number.
    """
    prev = pg.evaluate(READ)
    for n in range(2, cap + 1):
        cur = pg.evaluate(READ)
        d = diff(prev, cur)
        if d["px_changed"] == 0:
            return {"read": cur, "reads": n, "threw_a_way": n > 2, "residual": d, "settled": True, "why": why}
        prev = cur
    return {"read": prev, "reads": cap, "threw_a_way": True, "residual": d, "settled": False, "why": why}


def reads_after_change(pg, n):
    """Take n render+read cycles in a row and report how each compares with the one before it."""
    out = []
    prev = pg.evaluate(READ)
    snaps = [prev]
    for _ in range(n - 1):
        cur = pg.evaluate(READ)
        out.append(diff(prev, cur))
        prev = cur
        snaps.append(cur)
    return out, snaps


def change_experiment(pg, what, apply_change, undo_change, baseline):
    """Apply a scene change with NO render in between, then read several frames and see if the first is the frame.

    A screen-space pass keeps its own history buffer, so if the first frame after a change is computed against the
    previous frame's depth, read 1 will differ from read 2 - and only from read 2, because after that the history is new.
    """
    touched = apply_change()
    steps, snaps = reads_after_change(pg, 4)
    undo_change()
    back = settle(pg, "after undoing the %s change" % what)
    res = {"change": what, "touched": touched, "steps_vs_previous": steps,
           "first_vs_settled_baseline": diff(baseline["read"], snaps[0]),
           "last_vs_settled_baseline": diff(baseline["read"], snaps[-1]),
           "undo": back, "undo_vs_baseline": diff(baseline["read"], back["read"])}
    del res["undo"]["read"]
    return res


def pipelines(names):
    """Configurations to measure, as (passes to disable, label, is_a_drawn_frame).

    Two kinds, and the difference is the whole finding. CREDITED ones draw the scene, so their reads describe the
    tank: the shipped composer, then it minus one post pass. DISCREDITED ones switch `RenderPass` off, so nothing is
    ever drawn and a read is whatever the frame buffers happened to hold - yet that is exactly the configuration that
    produced this repo's false "GTAO is one frame stale" figure. They are measured anyway, and labelled, and what they
    do between reads is REPORTED from the measurement: this session they did not move at all, which leaves the original
    figure's mechanism unnamed - and in no case do they describe the tank.
    """
    out = [([], "all passes enabled (the shipped composer, what every probe renders)", True)]
    for n in names:
        if n == "RenderPass":
            continue
        out.append(([n], "%s disabled (still a drawn frame)" % n, True))
    # The no-RenderPass cases are measured in the ORDER the original claim measured them: every pass off first, then
    # one pass alone. Order is the point - with the history buffers already warm they read constant, so a later case
    # would show nothing and the reader would think the claim's configuration had been tested when it had not.
    out.append((names, "every pass off - NOT A DRAWN FRAME: nothing renders at all (first, as the original run did)",
                False))
    for n in names:
        if n == "RenderPass":
            continue
        out.append(([x for x in names if x != n],
                    "only %s enabled, straight after every pass was off - NOT A DRAWN FRAME: this is the exact "
                    "configuration the false figure came from" % n, False))
    return out


def run_pipeline(pg, disabled, label, sheet, drawn=True):
    pg.evaluate(SET_DISABLED, disabled)
    # Read straight after writing pass.enabled, with NOTHING else touched. This is what a "settle" loop silently
    # absorbs, so it is measured on its own: if a frame moves here but not after a scene change, the composer's
    # history is a *configuration* effect, not a scene effect - a very different instruction to a probe author.
    after_config, _ = reads_after_change(pg, 4)
    base = settle(pg, "baseline")
    # And at rest: does a frozen frame hold still at all? Five reads, nothing touched between them.
    at_rest, _ = reads_after_change(pg, 5)
    out = {"label": label, "state": pg.evaluate(SET_DISABLED, disabled), "drawn_frame": drawn,
           "baseline_settle": base["reads"], "baseline_note": settle_note(base),
           "steps_after_config_write": after_config, "steps_at_rest": at_rest,
           "black": mean_luma(base["read"]) < 0.5, "changes": []}
    if not out["black"] and drawn:
        out["changes"].append(change_experiment(
            pg, "camera nudge",
            lambda: pg.evaluate(MOVE_CAMERA, NUDGE),
            lambda: pg.evaluate(MOVE_CAMERA, [-NUDGE[0], -NUDGE[1], -NUDGE[2]]),
            base))
        if sheet:
            out["changes"].append(change_experiment(
                pg, "sheet hidden",
                lambda: pg.evaluate(SET_VISIBLE, [sheet["uuid"], False]),
                lambda: pg.evaluate(SET_VISIBLE, [sheet["uuid"], True]),
                base))
        back = settle(pg, "everything undone")
        out["undo_all_vs_baseline"] = diff(base["read"], back["read"])
        out["undo_all_note"] = settle_note(back)
    del base["read"]
    return out


def settle_note(s):
    """Say what a settle loop actually did: how many reads, and how many were thrown away.

    Two reads is the minimum to compare anything, so that is a clean pass, not a stale frame. Saying "settled in 2
    renders" once made this file read as if it had found staleness where it found none.
    """
    if not s["settled"]:
        return "NEVER SETTLED in %d reads" % s["reads"]
    if s["reads"] == 2:
        return "agreed on the first pair of reads (nothing discarded)"
    return "needed %d reads (%d discarded)" % (s["reads"], s["reads"] - 2)


def step_lines(steps, indent):
    return ["%s%s" % (indent, s) for s in summarise(steps)]


def summarise(steps):
    """One line per consecutive read pair, as an instrument report should print it."""
    return ["read%d vs read%d: %s luma mean, %s px, worst %s"
            % (i, i - 1, d["mean_abs"], format(d["px_changed"], ","), d["max_abs"])
            for i, d in enumerate(steps, start=2)]


def artifact_verdict(r):
    """What the reads of a no-RenderPass configuration actually did - said only as strongly as they did.

    The first draft of this line asserted that such a pipeline "moves between reads", which is how the original false
    figure got explained. Measured in this session's own sequence it did not move at all, so the sentence is derived
    from the read data it is printed above instead of from a story.
    """
    steps = r["steps_at_rest"] or r["steps_after_config_write"]
    mv = [d for d in steps if d["px_changed"]]
    if not mv:
        return ("Its reads do NOT move here: this session did not reproduce the original figure, even in the "
                "configuration that produced it, so that figure's mechanism is still unnamed")
    return ("Its reads DO move here (%d of %d pairs, e.g. %s luma over %s px): a two-frame signature from a "
            "pipeline that is not the composer" % (len(mv), len(steps), mv[0]["mean_abs"],
                                                   format(mv[0]["px_changed"], ",")))


def parse_record(path):
    """Read a tracked record: verdict lines plus the raw json blob the --record writer appends."""
    with open(path, encoding="utf8") as fh:
        text = fh.read()
    verdicts = {}
    for line in text.splitlines():
        if not line.startswith("verdict, "):
            continue
        key, _, val = line.partition(": ")
        verdicts[key] = val
    marker = "raw json:"
    jstart = text.find(marker)
    blob = None
    if jstart >= 0:
        try:
            blob = json.loads(text[jstart + len(marker):].strip())
        except json.JSONDecodeError:
            blob = None
    return {"path": path, "text": text, "verdicts": verdicts, "json": blob}


def record_errors(rec):
    """Refuse PASS unless the record says drawn pipelines need no throwaway frame after a change."""
    errs = []
    if not isinstance(rec, dict):
        rec = parse_record(rec)
    text = rec.get("text") or ""
    if "0.836" not in text:
        errs.append("history must name the false 0.836 luma claim under test")
    if "NOT A DRAWN FRAME" not in text:
        errs.append("no-RenderPass configs must be labelled NOT A DRAWN FRAME")
    for key, want in EXPECTED_VERDICTS.items():
        got = rec["verdicts"].get(key)
        if got != want:
            errs.append("%s: want %r, got %r" % (key, want, got))
    blob = rec.get("json")
    if not blob or "pipelines" not in blob:
        errs.append("raw json: missing pipelines[]")
        return errs
    for r in blob["pipelines"]:
        if not r.get("drawn_frame") or r.get("black"):
            continue
        label = r.get("label", "?")
        for field in ("steps_at_rest", "steps_after_config_write"):
            for i, d in enumerate(r.get(field) or []):
                if d.get("px_changed"):
                    errs.append("%s: %s read pair %d claims %s px moved (consecutive reads must agree)"
                                 % (label, field, i + 2, d["px_changed"]))
        for c in r.get("changes") or []:
            for i, d in enumerate(c.get("steps_vs_previous") or []):
                if d.get("px_changed"):
                    errs.append(("%s: after %s, read%d vs read%d claims %s px moved "
                                   "(old false law: first read after scene change is stale)")
                                 % (label, c.get("change"), i + 2, i + 1, d["px_changed"]))
            u = c.get("undo_vs_baseline") or {}
            if u.get("px_changed"):
                errs.append("%s: undo after %s did not return the frame (%s px)"
                            % (label, c.get("change"), u["px_changed"]))
        uall = r.get("undo_all_vs_baseline") or {}
        if uall.get("px_changed"):
            errs.append("%s: everything undone did not return the frame (%s px)"
                        % (label, uall["px_changed"]))
    return errs


def selftest():
    """Offline: the tracked record attests; a planted old-law verdict is refused."""
    fails = 0

    def chk(name, ok, det=""):
        nonlocal fails
        if not ok:
            fails += 1
        print("  %-52s %s%s" % (name, "PASS" if ok else "FAIL", ("  " + det) if det else ""))

    print("frozen_frame_staleness --selftest")
    fixture = DEFAULT_FIXTURE if os.path.isfile(DEFAULT_FIXTURE) else None
    if not fixture:
        print("SELFTEST FAIL: missing fixture %s" % DEFAULT_FIXTURE)
        return 1
    good = parse_record(fixture)
    good_errs = record_errors(good)
    chk("tracked fixture attests refuted GTAO-stale law", not good_errs,
        good_errs[0] if good_errs else "")

    with tempfile.TemporaryDirectory() as td:
        forged = os.path.join(td, "forged.txt")
        text = good["text"]
        old = ("verdict, camera nudge: " + EXPECTED_VERDICTS["verdict, camera nudge"])
        new = ("verdict, camera nudge: first read is not the frame in "
               "all passes enabled (the shipped composer, what every probe renders)")
        if old not in text:
            chk("forge plant (verdict swap)", False, "tracked fixture layout changed")
        else:
            with open(forged, "w", encoding="utf8") as fh:
                fh.write(text.replace(old, new, 1))
            forged_errs = record_errors(parse_record(forged))
            chk("forged verdict (old GTAO-stale law) refused PASS",
                bool(forged_errs) and any("verdict, camera nudge" in e for e in forged_errs),
                forged_errs[0] if forged_errs else "plant not caught")

        stale_json = os.path.join(td, "stale_steps.txt")
        blob = json.loads(json.dumps(good["json"]))
        ship = next(p for p in blob["pipelines"] if p["drawn_frame"] and not p["black"]
                    and "all passes enabled" in p["label"])
        ship["changes"][0]["steps_vs_previous"][0] = {
            "mean_abs": 0.8362, "max_abs": 82.4, "px_changed": 151695}
        lines = good["text"].split("raw json:")[0].rstrip() + "\n\nraw json:" + json.dumps(blob, indent=1) + "\n"
        with open(stale_json, "w", encoding="utf8") as fh:
            fh.write(lines)
        stale_errs = record_errors(parse_record(stale_json))
        chk("forged 0.8362 luma / 151,695 px stale signature refused",
            any("151695" in e or "151,695" in e for e in stale_errs)
            or any("steps_vs_previous" in e or "scene change" in e for e in stale_errs),
            stale_errs[0] if stale_errs else "plant not caught")

    if fails:
        print("frozen_frame_staleness selftest: FAILED (%d)" % fails)
        return 1
    print("frozen_frame_staleness --selftest PASS")
    return 0


def report(r):
    print(r["label"])
    print("  state %s" % json.dumps(r["state"]))
    if not r["drawn_frame"]:
        print("  => NOT A DRAWN FRAME: RenderPass is off, so nothing was drawn. These reads are buffer state,")
        print("     not the tank, and are never used to describe it. Kept because one of them is where the false")
        print("     \"one frame stale\" figure came from. " + artifact_verdict(r))
        for line in step_lines(r["steps_at_rest"] or r["steps_after_config_write"], "      "):
            print(line)
        return
    if r["black"]:
        print("  => NOT CREDITED: the frame is black (mean luma under 0.5), and black agrees with black")
        return
    print("  right after writing pass.enabled, nothing else touched:")
    for line in step_lines(r["steps_after_config_write"], "      "):
        print(line)
    print("  at rest, nothing touched:")
    for line in step_lines(r["steps_at_rest"], "      "):
        print(line)
    print("  baseline: %s" % r["baseline_note"])
    for c in r["changes"]:
        print("  change: %s (touched %s object(s))" % (c["change"], c["touched"]))
        for i, d in enumerate(c["steps_vs_previous"], start=2):
            print("      read%d vs read%d: %s luma mean, %s px, worst %s%s"
                  % (i, i - 1, d["mean_abs"], format(d["px_changed"], ","), d["max_abs"],
                     "   <-- the first frame after the change is NOT the frame" if i == 2 and d["px_changed"] else ""))
        print("      read1 after the change vs the settled frame: %s luma mean, %s px"
              % (c["first_vs_settled_baseline"]["mean_abs"], format(c["first_vs_settled_baseline"]["px_changed"], ",")))
        print("      last read after the change vs the settled frame: %s luma mean, %s px"
              % (c["last_vs_settled_baseline"]["mean_abs"], format(c["last_vs_settled_baseline"]["px_changed"], ",")))
        print("      undo: %s, %s luma of the baseline"
              % (settle_note(c["undo"]), c["undo_vs_baseline"]["mean_abs"]))
    print("  everything undone: %s, %s luma from the baseline read, %s px"
          % (r["undo_all_note"], r["undo_all_vs_baseline"]["mean_abs"],
             format(r["undo_all_vs_baseline"]["px_changed"], ",")))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument("--record", default=None, metavar="PATH", help="write the tracked record here")
    ap.add_argument("--only", default=None, metavar="SUBSTRING",
                    help="run only pipelines whose label contains this (for a quick single-pipeline answer)")
    ap.add_argument("--selftest", action="store_true",
                    help="offline fixture pin (no playwright / :8091)")
    a = ap.parse_args()
    if a.selftest:
        return selftest()

    from playwright.sync_api import sync_playwright

    results = []
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=ARGS)
        except Exception:
            b = pw.chromium.launch(headless=True, args=ARGS)
        pg = b.new_page(viewport={"width": SIZE[0], "height": SIZE[1]})
        strip_live_reload(pg, a.url)  # strip bus-reload script
        pg.goto(a.url, wait_until="load", timeout=120000)
        pg.wait_for_function("window.__scene && window.__composer && window.__fleet && window.__fleet.length > 0",
                             timeout=180000)
        pg.wait_for_timeout(6000)
        names = pg.evaluate("() => window.__composer.passes.map(p => p.constructor.name)")
        print("composer passes:", ", ".join(names))
        pg.evaluate(FREEZE, [CAMERA, LOOK, SIZE[0], SIZE[1]])
        pg.wait_for_timeout(1500)
        sheet = pg.evaluate(FAR_SHEET)
        print("frozen: pauseAll(true), camera %s, frame %dx%d" % (CAMERA, SIZE[0], SIZE[1]))
        print("scene changes tested: a camera nudge of %s units, and hiding the far sheet%s\n"
              % (NUDGE[0], "" if not sheet else " (%s, opacity %s at z %s)"
                 % (sheet["name"], sheet["opacity"], round(sheet["z"], 1))))
        for disabled, label, drawn in pipelines(names):
            if a.only and a.only not in label:
                print("skipped (--only %r): %s" % (a.only, label))
                continue
            r = run_pipeline(pg, disabled, label, sheet, drawn)
            results.append(r)
            report(r)
            print("")
        final = pg.evaluate(SET_DISABLED, [])
        b.close()

    live = [r for r in results if r["drawn_frame"] and not r["black"] and r["changes"]]
    artifacts = [r for r in results if not r["drawn_frame"]]

    def transient(r, which):
        for c in r["changes"]:
            if c["change"] == which:
                return c["steps_vs_previous"][0]["px_changed"]
        return None

    for which in ("camera nudge", "sheet hidden"):
        moved = [r["label"] for r in live if transient(r, which)]
        print("%s: pipelines whose first read differs from their second: %s"
              % (which, "; ".join(moved) or "NONE (the first read is the frame)"))
    # the three separate questions, answered separately - collapsing them is what produced the wrong "law"
    still = [r["label"] for r in live if any(d["px_changed"] for d in r["steps_at_rest"])]
    cfg = [r["label"] for r in live if any(d["px_changed"] for d in r["steps_after_config_write"])]
    print("at rest, nothing touched: pipelines whose reads differ at all: %s"
          % ("; ".join(still) or "NONE (a frozen frame holds bit-identical)"))
    print("right after writing pass.enabled: pipelines whose first read differs from their second: %s"
          % ("; ".join(cfg) or "NONE (a pass toggle does not need a throwaway frame either)"))
    print("NOT-DRAWN-FRAME configurations (the claim's own setup). Asked, not asserted: do their reads move?")
    for r in artifacts:
        mv = [d for d in r["steps_at_rest"] if d["px_changed"]]
        print("  %-72s %s" % (r["label"],
                              "%d of %d read pairs moved, e.g. %s luma over %s px"
                              % (len(mv), len(r["steps_at_rest"]), mv[0]["mean_abs"],
                                 format(mv[0]["px_changed"], ",")) if mv else "reads identical"))
    if a.record:
        lines = ["why a frozen frame may need more than one render, and which composer pass asks for it",
                 "",
                 "command: %s" % " ".join([sys.executable, "tools/webgl/pilot/frozen_frame_staleness.py",
                                           "--record", a.record]),
                 "date:    %s" % datetime.date.today().isoformat(),
                 "studio:  %s  camera %s, frame %dx%d" % (a.url, CAMERA, SIZE[0], SIZE[1]),
                 "scene:   far sheet %s" % (json.dumps(sheet) if sheet else "not found"),
                 "method:  per pipeline: settle, apply a scene change WITHOUT rendering, then read four frames in a",
                 "         row. If read 2 differs from read 1, the first frame after the change was computed against the",
                 "         previous frame's buffers and is not the frame. Then undo, settle, and check the frame back.",
                 "controls: a black read (mean luma under 0.5) is never credited, because black agrees with black; and an",
                 "         undone change that does not return the frame convicts the run; and a configuration without",
                 "         RenderPass is labelled NOT A DRAWN FRAME, because its reads are buffer state.",
                 "history:   an earlier version of this test disabled RenderPass as well, so what it read back was not",
                 "         a drawn frame; its 0.836 luma / 151,695 px figure is named here only as the claim under test.",
                 "         Whether that buffer content moves between reads is measured below rather than assumed, and",
                 "         every conclusion above comes from configurations that draw the scene.",
                 ""]
        for r in results:
            lines.append(r["label"])
            lines.append("  state (pass:enabled): %s" % json.dumps(r["state"]))
            if not r["drawn_frame"]:
                lines.append("  NOT A DRAWN FRAME: RenderPass is off, so nothing was drawn and these reads are buffer")
                lines.append('  state, not the tank. This is the family of configuration the false "one frame')
                lines.append('  stale" figure was measured in.')
                lines.append("  " + artifact_verdict(r))
                for s in summarise(r["steps_at_rest"] or r["steps_after_config_write"]):
                    lines.append("      " + s)
                lines.append("")
                continue
            if r["black"]:
                lines.append("  NOT CREDITED: black frame (mean luma under 0.5)")
                lines.append("")
                continue
            lines.append("  right after writing pass.enabled, nothing else touched (what a settle loop absorbs):")
            lines += ["      " + s for s in summarise(r["steps_after_config_write"])]
            lines.append("  at rest, nothing touched:")
            lines += ["      " + s for s in summarise(r["steps_at_rest"])]
            lines.append("  baseline: %s" % r["baseline_note"])
            for c in r["changes"]:
                lines.append("  change: %s (touched %s object(s))" % (c["change"], c["touched"]))
                for i, d in enumerate(c["steps_vs_previous"], start=2):
                    lines.append("      read%d vs read%d: mean_abs %s luma, %s px changed, worst %s"
                                 % (i, i - 1, d["mean_abs"], format(d["px_changed"], ","), d["max_abs"]))
                lines.append("      read1 after the change vs the settled frame: mean_abs %s luma, %s px"
                             % (c["first_vs_settled_baseline"]["mean_abs"],
                                format(c["first_vs_settled_baseline"]["px_changed"], ",")))
                lines.append("      last read after the change vs the settled frame: mean_abs %s luma, %s px"
                             % (c["last_vs_settled_baseline"]["mean_abs"],
                                format(c["last_vs_settled_baseline"]["px_changed"], ",")))
                lines.append("      undo: %s, mean_abs %s luma of the baseline, %s px"
                             % (settle_note(c["undo"]), c["undo_vs_baseline"]["mean_abs"],
                                format(c["undo_vs_baseline"]["px_changed"], ",")))
            lines.append("  everything undone: %s, mean_abs %s luma from the baseline read, %s px"
                         % (r["undo_all_note"], r["undo_all_vs_baseline"]["mean_abs"],
                            format(r["undo_all_vs_baseline"]["px_changed"], ",")))
            lines.append("")
        for which in ("camera nudge", "sheet hidden"):
            mv = [r["label"] for r in live if transient(r, which)]
            lines.append("verdict, %s: first read is not the frame in %s"
                         % (which, "; ".join(mv) or "NO pipeline (the first read is the frame)"))
        lines.append("verdict, at rest: reads that differ at all in %s"
                     % ("; ".join(still) or "NO pipeline (a frozen frame holds bit-identical)"))
        lines.append("verdict, right after writing pass.enabled: first read not the frame in %s"
                     % ("; ".join(cfg) or "NO pipeline (a pass toggle needs no throwaway frame either)"))
        lines += ["",
                  "read: the probe law stays `render until two reads agree exactly, and report the residual`, which is",
                  "      what plane_edge_trace.py --cost-ab does - and this record says whether that extra render is",
                  "      worth pricing at all. See hub V-68.", "",
                  "raw json:", json.dumps({"pipelines": results, "final_state": final}, indent=1)]
        with open(a.record, "w", encoding="utf8") as fh:
            fh.write("\n".join(lines) + "\n")
        print("record written: %s (%d bytes)"
              % (os.path.relpath(a.record, REPO), os.path.getsize(a.record)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
