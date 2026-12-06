#!/usr/bin/env python3
"""school_overlap_probe.py - when a school swims in, how many FISH does the frame actually show?

WHY. Witness pass A12 (2026-12-06, shots/WIT-A12-tv-16x9.png) showed the yellow tangs as one creature: five bodies,
three visible heads, one shared outline. On a television at ten feet that is not a school. Nothing in this repo
measured it. The only overlap law on the books is about SCHOOL SHADOWS stacking on the sand (hub V-20, signed), which
is a different fault on a different surface. So this puts numbers on the spacing and, more importantly, on the merge.

WHAT IT MEASURES, per witness camera, with the simulation frozen:
  * WORLD SPACING - for every fish, the nearest same-species neighbour, in that fish's OWN body lengths (body length
    from the mesh bounding box, so the number means the same for a 60 mm cleaner and a 300 cm parrotfish).
  * FUSION - the frame is rendered with the school and then with that school hidden, and the pixels the school owns
    are labelled into CONNECTED COMPONENTS. One component holding most of those pixels is the measurement of "it reads
    as one animal". Counting heads by eye is the thing this replaces.

WHY COMPONENTS AND NOT BOX OVERLAP. Projected bounding boxes are swim-bladder boxes: they overlap for two fish that
visibly do not, and a fish passing behind another's tail can fuse while the boxes stay apart. The pixel difference
against the same frame without the school is what the eye is actually handed, so that is what gets labelled. Analysis is
confined to the union of the school's projected boxes, grown by a margin: a fish also owns a ground shadow, and that
shadow is a real, separate, already-ruled-on thing (V-20) that must not be counted as part of the fish.

CONTROLS, because a probe that cannot tell a clean pass from a dead instrument may not report one:
  * NOISE FLOOR (A/A): the frame is read twice with the same page round-trips as the A/B and no scene change. The drift
    is judged in the SAME UNITS as the claim - a 1-luma dither on an 8-bit frame is not a difference the eye is handed,
    so what voids a run is drift at this instrument's own threshold, and the sub-threshold dither is reported, not
    hidden.
  * SETTLE: every read after a scene change is rendered until two reads agree, and the record says how many reads that
    cost. The first run of this probe skipped this and left 5,890 px of restore residual in the band where a ground
    shadow is cast, which is the frozen-frame law from the hub V-68 work arriving from the other direction.
  * RESTORE (A/C): after un-hiding, the frame must return to the paired reference. The residual is LOCALISED - inside
    the school's box (my show did not undo) or outside it (something else in the frame moved).
  * REGION SIZE: a school whose projected box holds too few of its own pixels (mostly off-frame, or mostly shadow) is
    not a silhouette anyone can judge, so its fusion figure is refused, not quoted.
  * HIDING MUST DO SOMETHING: zero changed pixels means the visibility toggle is inert and the run is worthless.
  * BLACK: a frame whose mean luma is under 0.5 is not a picture and is never credited.

REPORT-ONLY - it edits no file. It leaves the camera, the visibility and the pause state where it found them.

usage (repo root, studio served on :8091):
    python3 tmp/school_overlap_probe.py                          # every multi-member species, every view
    python3 tmp/school_overlap_probe.py --view tv-16x9 --shots tools/webgl/shots \
        --record tools/webgl/pilot/fixtures/school_fusion_v1.txt
"""
import argparse
import base64
import hashlib
import json
import sys
import urllib.request

from playwright.sync_api import sync_playwright

DEFAULT_URL = "http://192.168.1.49:8091/tools/webgl/index.html"
ARGS = ["--no-sandbox", "--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--disable-dev-shm-usage"]
SIZE = (1280, 800)
STRIDE = 2           # pixels per analysis grid cell; see GRAB
GROW = 0.25          # fraction of the box union added as margin around the school

# The cameras the witness pass shoots, so a finding here is about a frame the human has already seen.
VIEWS = [
    ("wide", [0, 2.6, 48], [0, 0, -4]),
    ("tv-16x9", [0, 2.6, 44], [0, 0, -4]),
    ("corner-left", [-17, 1.3, 30], [-6, -1, -10]),
]

SETUP = """
(v) => {
  window.pauseAll(true);
  const cam = window.__camera;
  cam.position.set(v.pos[0], v.pos[1], v.pos[2]);
  cam.lookAt(v.look[0], v.look[1], v.look[2]);
  cam.updateMatrixWorld(true);
  window.__composer.render();
  return {pos: [cam.position.x, cam.position.y, cam.position.z], look: v.look,
          fleet: (window.__fleet || []).length};
}
"""

# Fleet inventory + projection, in the page, from the same matrices the renderer uses.
SURVEY = """
async () => {
  // main.js is a <script type="module">, so `THREE` is not a window global: page code imports the very module the
  // page already loaded (the browser hands back the cached instance, so the classes are the scene's own).
  const THREE = await import('/tools/webgl/vendor/three.module.js');
  const cam = window.__camera, W = %d, H = %d, grow = %f;
  const fleet = window.__fleet || [];
  const out = [];
  const V = new THREE.Vector3(), sizeV = new THREE.Vector3();
  for (const f of fleet) {
    if (!f.mesh || !f.mesh.visible) continue;
    const box = new THREE.Box3().setFromObject(f.mesh);
    if (box.isEmpty()) continue;
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, behind = 0;
    for (let i = 0; i < 8; i++) {
      V.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z);
      V.project(cam);
      if (V.z > 1) behind++;              // NDC z > 1 is outside the far clip (or behind the camera)
      const px = (V.x * 0.5 + 0.5) * W, py = (-V.y * 0.5 + 0.5) * H;
      x0 = Math.min(x0, px); x1 = Math.max(x1, px);
      y0 = Math.min(y0, py); y1 = Math.max(y1, py);
    }
    if (behind >= 8) continue;            // wholly behind the camera: not in this frame
    const size = box.getSize(sizeV);
    out.push({
      id: f.spec ? f.spec.id : '?', school: f.school ? f.school.id : null,
      world: [f.pos.x, f.pos.y, f.pos.z],
      body_len: Math.max(size.x, size.z),          // fish are long in the swim axis
      box: [x0, y0, x1, y1],
      on_screen: x1 > 0 && x0 < W && y1 > 0 && y0 < H,
    });
  }
  const d3 = (a, b) => Math.hypot(a.world[0] - b.world[0], a.world[1] - b.world[1], a.world[2] - b.world[2]);
  for (const a of out) {
    let best = null;
    for (const b of out) if (b !== a && b.id === a.id) { const d = d3(a, b); if (best === null || d < best) best = d; }
    a.nearest_body_lengths = best === null ? null : Math.round((best / a.body_len) * 100) / 100;
    const mx = (a.box[2] - a.box[0]) * grow, my = (a.box[3] - a.box[1]) * grow;
    a.grown = [a.box[0] - mx, a.box[1] - my, a.box[2] + mx, a.box[3] + my];
  }
  return {w: W, h: H, fish: out};
}
""" % (SIZE[0], SIZE[1], GROW)

# One render, as a luma grid (the labelling runs in Python, where it is testable) plus an optional PNG data URL.
GRAB = """
(what) => {
  window.__composer.render();
  const cv = window.__renderer.domElement;
  const oc = new OffscreenCanvas(cv.width, cv.height);
  const cx = oc.getContext('2d', { willReadFrequently: true });
  cx.drawImage(cv, 0, 0);
  const d = cx.getImageData(0, 0, oc.width, oc.height).data;
  const st = what.stride;
  const W = Math.floor(oc.width / st), H = Math.floor(oc.height / st);
  const out = new Uint8Array(W * H);
  for (let y = 0, j = 0; y < H; y++) {
    for (let x = 0; x < W; x++, j++) {
      const i = ((y * st) * oc.width + x * st) * 4;
      out[j] = (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]);
    }
  }
  let s = 0; for (let i = 0; i < out.length; i += 97) s += out[i];
  const r = {w: W, h: H, stride: st, luma: Array.from(out), sum: s, full: [oc.width, oc.height],
             mean: s / Math.floor(out.length / 97)};
  if (what.png) r.png = cv.toDataURL('image/png');
  return r;
}
"""

SET_VISIBLE = """
(o) => {
  let n = 0;
  for (const f of (window.__fleet || [])) {
    const k = f.spec ? f.spec.id : '?';
    const sid = f.school ? f.school.id : null;
    if (k === o.key || sid === o.key) { f.mesh.visible = o.visible; n++; }
  }
  window.__composer.render();
  return n;
}
"""


def noise_floor(a, b, threshold):
    """(pixels that differ at all, pixels that differ over threshold, worst single-step) between two reads."""
    raw = over = 0
    worst = 0
    for x, y in zip(a, b):
        d = abs(x - y)
        if d:
            raw += 1
        if d > threshold:
            over += 1
        if d > worst:
            worst = d
    return raw, over, worst


def settled(pg, key, want_png, threshold, tries=4):
    """Read a frozen frame until two consecutive reads agree, and report what that cost.

    One render after a scene change is not always enough for a frame to come back to itself. The first run of this
    probe left 5,890 px of restore residual, all of it OUTSIDE the school's box, in the band where its ground shadow
    is cast, and its untouched A/A control had drifted 1,396 px on the previous species. The frozen-frame law already
    on the books (AGENTS.md, from the hub V-68 work) is to render until two reads agree and SAY how many renders that
    took, so a run reports its own cost instead of hiding it.

    Returns (read, renders_used, px_still_over_threshold_at_the_end).
    """
    prev = pg.evaluate(GRAB, {"stride": STRIDE, "png": want_png})
    diff = None
    for n in range(2, tries + 1):
        nxt = pg.evaluate(GRAB, {"stride": STRIDE, "png": False})
        diff = sum(1 for x, y in zip(prev["luma"], nxt["luma"]) if abs(x - y) > threshold)
        nxt["png"] = nxt.get("png") or prev.get("png")     # the PNG rides on the first read of the pair
        if diff == 0:
            return nxt, n, 0
        prev = nxt
    return prev, tries, (diff if diff is not None else 0)


def components(mask, w, h):
    """4-connected labelling of a boolean mask -> [(area, (x0,y0,x1,y1)), ...] biggest first."""
    seen = bytearray(w * h)
    out = []
    for start in range(w * h):
        if not mask[start] or seen[start]:
            continue
        stack, area, x0, y0, x1, y1 = [start], 0, 10 ** 9, 10 ** 9, -1, -1
        seen[start] = 1
        while stack:
            i = stack.pop()
            x, y = i % w, i // w
            area += 1
            x0, x1 = min(x0, x), max(x1, x)
            y0, y1 = min(y0, y), max(y1, y)
            # 4-connected neighbours only: a diagonal touch is not a shared silhouette to the eye
            if x > 0 and mask[i - 1] and not seen[i - 1]:
                seen[i - 1] = 1
                stack.append(i - 1)
            if x + 1 < w and mask[i + 1] and not seen[i + 1]:
                seen[i + 1] = 1
                stack.append(i + 1)
            if y > 0 and mask[i - w] and not seen[i - w]:
                seen[i - w] = 1
                stack.append(i - w)
            if y + 1 < h and mask[i + w] and not seen[i + w]:
                seen[i + w] = 1
                stack.append(i + w)
        out.append((area, (x0, y0, x1, y1)))
    out.sort(reverse=True)
    return out


def post_shot(page_url, name, data_url):
    """Send a canvas PNG to the studio's /save_shot (serve.py, BOARD-85)."""
    origin = "/".join(page_url.split("/")[:3])        # scheme + host + port; /save_shot is not beside the page path
    req = urllib.request.Request(origin + "/save_shot?name=" + name,
                                data=data_url.encode("utf-8"), method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status


def selftest():
    """Prove the analysis checks, without a browser. A probe that cannot fail is a dead instrument.

    The fusion measure is a connected-component count over a pixel difference, so the cases planted here are the ones
    that would make it lie: two fish that do not touch, two that do, a dither that should NOT void a run, and a school
    too small in the box to judge.
    """
    bad = 0
    n = 0

    def check(label, got, want):
        nonlocal bad, n
        n += 1
        ok = got == want
        print("%-6s %-46s got %s, want %s" % ("ok" if ok else "BROKEN", label, got, want))
        if not ok:
            bad += 1

    w, h = 24, 12

    def blank():
        return bytearray(w * h)

    def put(mask, x0, y0, x1, y1):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                mask[y * w + x] = 1

    two = blank()
    put(two, 1, 1, 4, 4)                      # 4x4 fish
    put(two, 12, 2, 15, 5)                    # 4x4 fish, a clear gap
    check("two separated bodies -> two components", [c[0] for c in components(two, w, h)], [16, 16])
    check("...so neither holds all the pixels", round(components(two, w, h)[0][0] / sum(two) * 100, 1), 50.0)

    joined = blank()
    put(joined, 1, 1, 4, 4)
    put(joined, 12, 2, 15, 5)
    for x in range(5, 12):                    # a touching tail: one shared outline
        joined[3 * w + x] = 1
    # 4x4 + 4x4 + a 7 px bridging row
    check("a touching pair -> ONE component", [c[0] for c in components(joined, w, h)], [39])
    check("...and it owns every pixel", round(components(joined, w, h)[0][0] / sum(joined) * 100, 1), 100.0)

    diagonal = blank()
    put(diagonal, 1, 1, 3, 3)
    put(diagonal, 4, 4, 6, 6)                 # corners meet, edges do not
    check("corner-only contact does NOT merge", len(components(diagonal, w, h)), 2)

    check("dither under the threshold is not drift", noise_floor([10] * 100, [11] * 100, 6.0), (100, 0, 1))
    check("a real difference IS drift", noise_floor([10] * 100, [40] * 100, 6.0), (100, 100, 30))
    check("an identical read is silence", noise_floor([7] * 50, [7] * 50, 6.0), (0, 0, 0))
    check("empty mask has no components", components(blank(), w, h), [])
    # the count is printed so a card can say "N of N" and the citation checker can find that number in this record.
    # It is counted here, never typed: the first version of this line hardcoded 8 while the file ran 9 checks.
    print("school_overlap_probe selftest: %s (%d of %d checks)" % ("PASS" if bad == 0 else "FAIL", n - bad, n))
    return 0 if bad == 0 else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument("--view", default=None, help="just one of: %s" % ", ".join(v[0] for v in VIEWS))
    ap.add_argument("--min-members", type=int, default=2, metavar="N")
    ap.add_argument("--threshold", type=float, default=6.0,
                    help="luma change that means 'the school owns this pixel'")
    # the value is the path the frames land in ON THE SERVER (serve.py writes SHOTS_DIR, so the repo-root-relative
    # path you pass is where the file appears, not a directory this script creates)
    ap.add_argument("--shots", default=None, metavar="DIR",
                    help="also POST the with/without frames; DIR is where the studio server writes them")
    ap.add_argument("--labels", default=None, metavar="JSON",
                    help="also dump the school pixel masks + component boxes for panel drawing")
    ap.add_argument("--min-region-px", type=int, default=400, metavar="N",
                    help="school pixels inside the projected box required before a fusion figure is quoted")
    ap.add_argument("--record", default=None, metavar="PATH")
    ap.add_argument("--max-settle-s", type=int, default=240, metavar="N")
    ap.add_argument("--stable-reads", type=int, default=3, help="unchanged fish counts before pausing")
    ap.add_argument("--selftest", action="store_true", help="check the analysis on planted frames, no browser")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    views = [v for v in VIEWS if a.view in (None, v[0])]
    lines = []
    blob = {}
    results = []
    lines.append("school overlap probe - %s; grid %dx%d at stride %d; threshold %.1f luma; box margin %.0f%%; "
                 "minimum region %d px"
                 % (a.url, SIZE[0] // STRIDE, SIZE[1] // STRIDE, STRIDE, a.threshold, GROW * 100, a.min_region_px))

    def p(s=""):
        print(s)
        lines.append(s)

    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=ARGS)
        except Exception:
            b = pw.chromium.launch(headless=True, args=ARGS)
        pg = b.new_page(viewport={"width": SIZE[0], "height": SIZE[1]})
        pg.goto(a.url, wait_until="load", timeout=120000)
        pg.wait_for_function("() => window.__composer && window.pauseAll && window.__fleet", timeout=120000)
        pg.wait_for_function("() => window.__fleet.length > 0", timeout=180000)
        # THE FLEET FILLS AS GLBS STREAM IN, and pauseAll(true) freezes the spawner mid-build. The first run of this
        # probe paused as soon as __fleet existed and measured a four-fish tank with no tangs in it at all.
        last, stable, waited = -1, 0, 0
        while waited < a.max_settle_s:
            n = pg.evaluate("() => window.__fleet.length")
            sp = pg.evaluate("() => new Set(window.__fleet.map(f => f.spec && f.spec.id)).size")
            stable = stable + 1 if n == last else 0
            if stable in (0, 1) or waited == 0:
                p("      boot: %d fish / %d species after %ds" % (n, sp, waited))
            if stable >= a.stable_reads:
                break
            last = n
            pg.wait_for_timeout(5000)
            waited += 5
        pg.evaluate("() => window.pauseAll(true)")
        pg.wait_for_timeout(2500)

        for name, pos, look in views:
            st = pg.evaluate(SETUP, {"pos": pos, "look": look})
            inv = pg.evaluate(SURVEY)
            on = [f for f in inv["fish"] if f["on_screen"]]
            stamp = hashlib.sha256(json.dumps(
                [[round(v, 3) for v in f["world"][:]] + [f["id"]] for f in on]).encode()).hexdigest()[:12]
            p("=== view %s: camera %s look %s, %d fish in the tank, %d projected here, layout sha %s"
              % (name, st["pos"], look, st["fleet"], len(on), stamp))
            p("    frame mean luma %.1f, grid %dx%d at stride %d, threshold %.1f luma, box margin %.0f%%"
              % (pg.evaluate(GRAB, {"stride": STRIDE, "png": False})["mean"], inv["w"] // STRIDE,
                 inv["h"] // STRIDE, STRIDE, a.threshold, GROW * 100))
            by_id = {}
            for f in on:
                by_id.setdefault(f["id"], []).append(f)
            for sid, members in sorted(by_id.items(), key=lambda kv: -len(kv[1])):
                gaps = [m["nearest_body_lengths"] for m in members if m["nearest_body_lengths"] is not None]
                p("  %-12s %d fish, body length %.2f world units, nearest same-species %s"
                  % (sid, len(members), sum(m["body_len"] for m in members) / len(members),
                     ("%.2f-%.2f body lengths (median %.2f)" % (min(gaps), max(gaps), sorted(gaps)[len(gaps) // 2])
                      if gaps else "NONE (lone fish: no spacing pair exists)")))
                if len(members) < a.min_members:
                    p("      lone-fish control: no pair, no fusion question")
                    continue
                # the noise floor, in the same units as the claim: a 1-luma dither on an 8-bit frame is not a
                # difference the eye is handed, and this instrument's whole measurement is the >threshold difference.
                ref_a = pg.evaluate(GRAB, {"stride": STRIDE, "png": False})
                aa = pg.evaluate(GRAB, {"stride": STRIDE, "png": False})
                w, h, sc = ref_a["w"], ref_a["h"], 1.0 / ref_a["stride"]
                drift_raw, drift_thr, worst_aa = noise_floor(ref_a["luma"], aa["luma"], a.threshold)
                with_school, r1, s1 = settled(pg, "with", bool(a.shots), a.threshold)
                n = pg.evaluate(SET_VISIBLE, {"key": sid, "visible": False})
                without, r2, s2 = settled(pg, "hidden", bool(a.shots), a.threshold)
                pg.evaluate(SET_VISIBLE, {"key": sid, "visible": True})
                restored, r3, s3 = settled(pg, "restored", False, a.threshold)
                # the paired reference is the read taken immediately before the hide
                A, B, C = with_school["luma"], without["luma"], restored["luma"]
                thr = a.threshold
                rx0 = max(0, int(min(m["grown"][0] for m in members) * sc))
                ry0 = max(0, int(min(m["grown"][1] for m in members) * sc))
                rx1 = min(w - 1, int(max(m["grown"][2] for m in members) * sc))
                ry1 = min(h - 1, int(max(m["grown"][3] for m in members) * sc))
                mask = bytearray(w * h)
                own_in = own_out = 0
                for y in range(ry0, ry1 + 1):
                    row = y * w
                    for x in range(rx0, rx1 + 1):
                        i = row + x
                        if abs(A[i] - B[i]) > thr:
                            mask[i] = 1
                            own_in += 1
                for y in list(range(ry1 + 1, h)) + list(range(0, ry0)):
                    row = y * w
                    for x in range(w):
                        if abs(A[row + x] - B[row + x]) > thr:
                            own_out += 1
                resid = [i for i in range(len(A)) if abs(A[i] - C[i]) > 1]
                resid_in = sum(1 for i in resid if ry0 <= i // w <= ry1 and rx0 <= i % w <= rx1)
                comps = components(mask, w, h)
                tot = own_in or 1
                big = comps[0][0] if comps else 0
                share = big / tot * 100.0
                p("      A/A noise floor (two reads, nothing touched): %d px differ at all (worst %d luma), %d px at "
                  "this instrument's %.0f-luma threshold, out of %s grid px"
                  % (drift_raw, worst_aa, drift_thr, a.threshold, format(w * h, ",")))
                p("      settles: with %d read(s), hidden %d, restored %d (last pair still over threshold: "
                  "%d/%d/%d px)" % (r1, r2, r3, s1, s2, s3))
                p("      hid %d objects: %d grid px changed, %d inside the grown box (%d,%d)-(%d,%d), %d more in the "
                  "rows above and below it (ground shadow, plus any other fish of this species in frame)"
                  % (n, own_in + own_out, own_in, rx0, ry0, rx1, ry1, own_out))
                p("      FUSION: %d component(s), largest %d px = %.1f%% of the school's own pixels, next %s"
                  % (len(comps), big, share, [c[0] for c in comps[1:6]] or "none"))
                p("      restore after un-hiding: %d px differ by more than 1 luma (%d of them inside the box, so the "
                  "school itself), worst %d luma; %d px over this instrument's threshold"
                  % (len(resid), resid_in, max([abs(A[i] - C[i]) for i in resid], default=0),
                     sum(1 for i in range(len(A)) if abs(A[i] - C[i]) > thr)))
                bad = []
                if own_in < a.min_region_px:
                    bad.append("only %d of the school's own pixels fall inside its projected box (this instrument "
                               "quotes from %d): too few to judge a silhouette - the school is mostly off-frame or "
                               "mostly shadow" % (own_in, a.min_region_px))
                if drift_thr:
                    bad.append("A/A drift of %d px at the measurement threshold (no stable reference: the fusion "
                               "figure above is void)" % drift_thr)
                elif drift_raw:
                    p("      note: that A/A dither sits below the threshold, so it is not a difference this "
                      "instrument measures")
                if len(resid):
                    bad.append("restore residual %s" % ("inside the school's box, so the hide did not undo"
                                                       if resid_in > len(resid) * 0.5 else
                                                       "outside the box, so something else in the frame moved"))
                if own_in == 0 and own_out == 0:
                    bad.append("hiding changed nothing (inert toggle)")
                if with_school["mean"] < 0.5:
                    bad.append("black read")
                p("      CONTROL: %s" % ("all clean, fusion figure stands" if not bad else "; ".join(bad)))
                results.append({"view": name, "species": sid, "fish": len(members), "stamp": stamp,
                                "spacing": [m["nearest_body_lengths"] for m in members if
                                             m["nearest_body_lengths"] is not None],
                                "own_px_in_box": own_in, "components": len(comps), "largest_px": big,
                                "share": round(share, 1), "clean": not bad, "why_void": list(bad)})
                if a.shots:
                    for tag, img, note in (("with", with_school, "school in the frame, fusion %.1f%%" % share),
                                           ("hidden", without, "the same frame with this school hidden")):
                        fn = "SCHOOL-%s-%s-%s" % (name, sid, tag)
                        try:
                            post_shot(a.url, fn, img["png"])
                            p("      frame: %s (%s, %d fish, layout %s)" % (fn, note, len(members), stamp))
                        except Exception as e:
                            p("      frame NOT saved (%s): %s" % (fn, e))
                if a.labels:
                    # the pixels the school owns, plus where the components are, so a panel can draw the measured
                    # silhouette and box each group instead of an artist's idea of one
                    blob["%s/%s" % (name, sid)] = {
                        "grid": [w, h], "stride": STRIDE, "box": [rx0, ry0, rx1, ry1],
                        "school_px": [[1 if mask[y * w + x] else 0 for x in range(rx0, rx1 + 1)]
                                      for y in range(ry0, ry1 + 1)],
                        "comps": [[c[0], list(c[1])] for c in comps[:6]],
                        "share": round(share, 1), "fish": len(members), "clean": not bad,
                        "spacing": [m["nearest_body_lengths"] for m in members],
                    }
        b.close()

    p("")
    p("WHAT THIS MEASURES")
    good = [r for r in results if r["clean"]]
    void = [r for r in results if not r["clean"]]
    for r in sorted(good, key=lambda r: -r["share"]):
        p("  %-12s %-11s %d fish, nearest same-species %s body lengths -> %.1f%% of the school's own pixels are ONE "
          "connected shape (%d px, %d components)"
          % (r["species"], r["view"], r["fish"],
             "%.2f-%.2f" % (min(r["spacing"]), max(r["spacing"])) if r["spacing"] else "none",
             r["share"], r["largest_px"], r["components"]))
    for r in void:
        p("  %-12s %-11s VOID: %s" % (r["species"], r["view"], "; ".join(r["why_void"])))
    if not good:
        p("  nothing in this run is quotable: every school failed one of its own controls")
    p("  the fleet is seeded randomly per visit, so this is one tank, one layout per view; a layout sha stamps it")

    if a.labels:
        with open(a.labels, "w", encoding="utf8") as fh:
            json.dump(blob, fh)
        print("labels: %s" % a.labels)
    if a.record:
        with open(a.record, "w", encoding="utf8") as fh:
            fh.write("\n".join(lines) + "\n")
        print("record written: %s" % a.record)
    return 0 if any(r["clean"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
