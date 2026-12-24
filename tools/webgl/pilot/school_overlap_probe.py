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

REPORT-ONLY - it edits no file, and it leaves the camera, the visibility and the pause state where it found them.
One caveat it now prints rather than hiding: in several runs the school's own pixels returned to 0 px of difference
while a band OUTSIDE its projected box - where that school's ground shadow falls - returned different. Those runs say so
in the record and do not claim the whole frame came back. What the mechanism is, this probe has not established.

usage (repo root, studio served on :8091):
    python3 tmp/school_overlap_probe.py                          # every multi-member species, every view
    python3 tmp/school_overlap_probe.py --view tv-16x9 --shots tools/webgl/shots \
        --record tools/webgl/pilot/fixtures/school_fusion_v1.txt
"""
import argparse
import base64
import hashlib
import json
import math
import os
import shutil
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import add_gpu_arg, chromium_args, strip_live_reload  # noqa: E402

DEFAULT_URL = "http://<CANONICAL_HOST>:8091/tools/webgl/index.html"


def _playwright():
    """Lazy import: --selftest never needs a browser, and system/venv hosts differ."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit(
            "this probe's browser path needs playwright "
            "(system python3 on the duty host); --selftest does not"
        )
    return sync_playwright
ARGS = chromium_args()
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
  // How many fish of each species the TANK holds, on screen or not. Hiding is by species, so this is what says whether
  // an off-frame fish of the same kind was hidden too - which matters when pixels outside the box change.
  const tankN = {}, schoolN = {};
  for (const f of fleet) {
    const k = f.spec ? f.spec.id : '?';
    tankN[k] = (tankN[k] || 0) + 1;
    const s = f.school ? f.school.id : '?';
    schoolN[s] = (schoolN[s] || 0) + 1;
  }
  const V = new THREE.Vector3(), sizeV = new THREE.Vector3();
  const fwd = new THREE.Vector3(0, 0, -1).applyQuaternion(cam.quaternion);   // where the camera is looking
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
      in_tank: tankN[f.spec ? f.spec.id : '?'] || 1,     // the species population in the tank, frame or no frame
      in_school: schoolN[f.school ? f.school.id : '?'] || 1,   // and the school's own membership, which is the unit
      world: [f.pos.x, f.pos.y, f.pos.z],
      body_len: Math.max(size.x, size.z),          // fish are long in the swim axis
      // The two rulers the tank owns: spec length (what the behaviour maths and the separation floor use) and the
      // rendered bounding box (what this probe measures, and what the eye is given). Recording both is the only way to
      // compare a measured gap with a code-authored floor without lying about units.
      spec_len: f.len, cohesion: (f.spec && typeof f.spec.school === 'number') ? f.spec.school : null,
      head: [f.vel.x, f.vel.z],
      box: [x0, y0, x1, y1],
      on_screen: x1 > 0 && x0 < W && y1 > 0 && y0 < H,
    });
  }
  const d3 = (a, b) => Math.hypot(a.world[0] - b.world[0], a.world[1] - b.world[1], a.world[2] - b.world[2]);
  for (const a of out) {
    let best = null, bestTo = null;
    for (const b of out)
      if (b !== a && b.id === a.id) { const d = d3(a, b); if (best === null || d < best) { best = d; bestTo = b; } }
    a.nearest_body_lengths = best === null ? null : Math.round((best / a.body_len) * 100) / 100;
    a.nearest_spec_lengths = best === null ? null : Math.round((best / a.spec_len) * 100) / 100;
    if (bestTo) {
      // is the closest neighbour ahead/behind (a travelling line) or beside (a clump)? |cos| so a tail-walker reads
      // the same as a nose-walker
      const vx = a.head[0], vz = a.head[1], dx = bestTo.world[0] - a.world[0], dz = bestTo.world[2] - a.world[2];
      const nv = Math.hypot(vx, vz) * Math.hypot(dx, dz);
      a.along_abs_cos = nv > 1e-6 ? Math.round(Math.abs((vx * dx + vz * dz) / nv) * 100) / 100 : null;
      // and the same question against the CAMERA, not the heading: a neighbour straight down the sight line is
      // hidden behind or in front of this fish no matter how far apart they really are
      const dx3 = bestTo.world[0] - a.world[0], dy3 = bestTo.world[1] - a.world[1], dz3 = bestTo.world[2] - a.world[2];
      const n3 = Math.hypot(dx3, dy3, dz3) * Math.hypot(fwd.x, fwd.y, fwd.z);
      a.ray_abs_cos = n3 > 1e-6 ? Math.round(Math.abs((fwd.x * dx3 + fwd.y * dy3 + fwd.z * dz3) / n3) * 100) / 100 : null;
    }
    const mx = (a.box[2] - a.box[0]) * grow, my = (a.box[3] - a.box[1]) * grow;
    a.grown = [a.box[0] - mx, a.box[1] - my, a.box[2] + mx, a.box[3] + my];
  }
  return {w: W, h: H, fish: out, tank: tankN};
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

SPREAD = """
async (o) => {
  // AN ARRANGEMENT, NOT A BEHAVIOUR. Lay this species out in a row across the camera's own right vector, N of its
  // OWN rendered body lengths apart, and freeze nothing else. This is how the probe answers "what would widening the
  // school buy?" without editing the behaviour file: the spacing is imposed, the renderer and the ruler are the
  // shipped ones, and every position is handed back so the tank can be put back exactly.
  const THREE = await import('/tools/webgl/vendor/three.module.js');
  const cam = window.__camera;
  const right = new THREE.Vector3(1, 0, 0).applyQuaternion(cam.quaternion);
  const fleet = window.__fleet || [];
  const hit = (f) => {
    const k = f.spec ? f.spec.id : '?';
    const s = f.school ? f.school.id : null;
    return k === o.key || s === o.key;
  };
  const fish = fleet.filter(f => f.mesh && hit(f));
  const box = new THREE.Box3(), size = new THREE.Vector3();
  let bl = 0;
  if (fish.length) {
    box.setFromObject(fish[0].mesh);
    box.getSize(size);
    bl = Math.max(size.x, size.z);
  }
  // centre the row on the point the camera is AIMED at, not on where the school happens to be: a row laid out at a
  // school that spawns near a wall walks straight out of the picture, and a wide arrangement measured on the four fish
  // still in frame is not the arrangement anybody asked for
  const cx = o.centre[0], cy = o.centre[1], cz = o.centre[2];
  const saved = fish.map(f => ({p: [f.pos.x, f.pos.y, f.pos.z],
                                m: [f.mesh.position.x, f.mesh.position.y, f.mesh.position.z]}));
  const step = o.n * bl;
  fish.forEach((f, i) => {
    const k = i - (fish.length - 1) / 2;
    f.pos.x = cx + right.x * step * k;
    f.pos.z = cz + right.z * step * k;
    f.pos.y = cy;
    f.mesh.position.set(f.pos.x, f.pos.y, f.pos.z);
  });
  window.__composer.render();
  // saved MUST be returned: an earlier version of this function left it out, so every "undo" restored nothing while
  // still reporting the number of fish it was handed, and the residuals it printed were the fish standing elsewhere.
  return {moved: fish.length, body_len: bl, step: step, saved: saved};
}
"""

UNSPREAD = """
(o) => {
  const fleet = window.__fleet || [];
  const fish = fleet.filter(f => f.mesh && ((f.spec ? f.spec.id : '?') === o.key
                                             || (f.school ? f.school.id : null) === o.key));
  const saved = o.saved || [];
  // count what was ACTUALLY put back, and fail loudly if the bookkeeping does not line up: the first version of this
  // path restored nothing at all and printed a fish count as if it had proven the undo
  if (saved.length !== fish.length) {
    return {restored: 0, asked: fish.length, held: saved.length, error: 'saved positions missing'};
  }
  let restored = 0;
  fish.forEach((f, i) => {
    const s = saved[i];
    if (!s || !s.p || !s.m) return;
    // f.pos is a THREE.Vector3 in this build, but a plain {x,y,z} would not have .set - do not assume
    if (f.pos && f.pos.set) f.pos.set(s.p[0], s.p[1], s.p[2]);
    else f.pos = {x: s.p[0], y: s.p[1], z: s.p[2]};
    f.mesh.position.set(s.m[0], s.m[1], s.m[2]);
    restored++;
  });
  window.__composer.render();
  return {restored: restored, asked: fish.length, held: saved.length, error: null};
}
"""


SET_VISIBLE = """
(o) => {
  let n = 0;
  for (const f of (window.__fleet || [])) {
    const k = f.spec ? f.spec.id : '?';
    const sid = f.school ? f.school.id : null;
    if (k === o.key || sid === o.key) { f.mesh.visible = o.visible; n++; }   // key may be a school id (s7) or a species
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


def settle_picture(pg, p, a):
    """Render and re-read until the picture stops changing, and report what it took.

    The step the fish-count wait cannot do: with pauseAll(true) the fleet is frozen, but the scene is still arriving -
    measured 2026-12-06, a paused tank stepped by 1,256 cells about two seconds into a rest control and stayed there.
    A probe that starts its A/B before that settles differences two different pictures, and the school's own pixels
    will not come back. Returns (settled read, renders used, steps, settled?).
    """
    prev = pg.evaluate(GRAB, {"stride": STRIDE, "png": False})
    steps, holds, i = [], 0, 0
    for i in range(1, a.settle_renders + 1):
        cur = pg.evaluate(GRAB, {"stride": STRIDE, "png": False})
        d = sum(1 for x, y in zip(prev["luma"], cur["luma"]) if abs(x - y) > 1)
        steps.append(d)
        holds = holds + 1 if d == 0 else 0
        prev = cur
        if holds >= a.settle_holds:
            p("      PICTURE SETTLED after %d render(s): the last %d reads are identical%s"
              % (i, a.settle_holds, "" if not any(steps) else
                 "; changes seen before that: %s px" % ", ".join(format(v, ",") for v in steps if v)))
            return cur, i, steps, True
    p("      PICTURE NEVER SETTLED: %d renders, last change %s px over 1 luma (last steps: %s). Pixel figures in"
      " this view are differences between pictures that are not the same picture."
      % (a.settle_renders, format(steps[-1], ",") if steps else "?",
         ", ".join(format(v, ",") for v in steps[-8:]) or "none"))
    return prev, a.settle_renders, steps, False


def quiescence(pg, threshold, holds=3, max_reads=20):
    """Render until `holds` consecutive adjacent pairs agree at the instrument's own
    threshold. A paused scene with a pending one-shot scene event (the AGENTS-law
    rest step - three visits of v6/v7/v8 each stepped once, ~5.7-5.9k grid px, and
    the change HELD) must not be measured over: this gate burns any such step before
    the A/B window opens. Returns (ok, reads_used, last adjacent step px)."""
    prev = pg.evaluate(GRAB, {"stride": STRIDE, "png": False})
    agree = 0
    last_step = 0
    for _ in range(max_reads):
        nxt = pg.evaluate(GRAB, {"stride": STRIDE, "png": False})
        d = sum(1 for x, y in zip(prev["luma"], nxt["luma"]) if abs(x - y) > threshold)
        last_step = d
        if d == 0:
            agree += 1
            if agree >= holds:
                return True, agree + 1, 0
        else:
            agree = 0
        prev = nxt
    return False, max_reads, last_step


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


def silhouette_gaps(boxes):
    """Every same-school pair, measured on the SCREEN rather than in the water.

    boxes: each fish's projected box in frame pixels. Returns (pairs, touching, gaps) where a gap is the edge-to-edge
    distance between two boxes divided by the mean of their own widths: 1.0 means one fish-length of clear picture
    between two silhouettes, and 0.0 means they touch or overlap, which is the condition under which a shared outline is
    even possible. Negative never happens; overlap reads as 0 and is counted as touching.
    """
    gaps = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            dx = max(0.0, max(a[0] - b[2], b[0] - a[2]))
            dy = max(0.0, max(a[1] - b[3], b[1] - a[3]))
            unit = ((a[2] - a[0]) + (b[2] - b[0])) / 2.0
            gaps.append(round(math.hypot(dx, dy) / unit, 2) if unit > 0 else 0.0)
    return len(gaps), len([g for g in gaps if g == 0.0]), gaps


def resid_stats(A, B, w, h, boxes):
    """Where two reads of a frame differ, and whether any FISH box contains the difference.

    boxes are the fish's own projected boxes in grid cells. This is how a leftover difference is attributed rather
    than explained away: pixels inside a fish box mean the fish itself did not come back, pixels outside every box do
    not, which is a different fault in a different part of the picture.
    Returns (count, in_any_box, (x0, y0, x1, y1), median_step, worst_step).
    """
    inside = 0
    xs, ys, steps = [], [], []
    for i in range(len(A)):
        d = abs(A[i] - B[i])
        if d <= 1:
            continue
        x, y = i % w, i // w
        xs.append(x)
        ys.append(y)
        steps.append(d)
        if any(bx0 <= x <= bx1 and by0 <= y <= by1 for bx0, by0, bx1, by1 in boxes):
            inside += 1
    if not steps:
        return 0, 0, (0, 0, 0, 0), 0, 0
    steps.sort()
    return (len(steps), inside, (min(xs), min(ys), max(xs), max(ys)), steps[len(steps) // 2], steps[-1])


def fusion_of(A, B, w, h, region, thr, boxes=None):
    """The school's own pixels and the shapes they form, from two reads of a frozen frame.

    A is the frame with the school, B the same frame with it hidden; a pixel belongs to the school when the two reads
    differ by more than thr. boxes are the members' OWN projected boxes in grid cells, and a changed pixel counts as a
    silhouette pixel only inside at least one of them: a ground shadow is a changed pixel too, and the last run measured
    its residuals sitting entirely outside every fish box, in the sand band below. Counting those as part of the school
    would be counting the shadow as the animal.

    Returns (mask, silhouette px, other changed px, components).
    """
    rx0, ry0, rx1, ry1 = region
    mask = bytearray(w * h)
    own_in = own_out = 0
    for y in range(ry0, ry1 + 1):
        row = y * w
        for x in range(rx0, rx1 + 1):
            i = row + x
            if abs(A[i] - B[i]) <= thr:
                continue
            if boxes is None or any(bx0 <= x <= bx1 and by0 <= y <= by1 for bx0, by0, bx1, by1 in boxes):
                mask[i] = 1
                own_in += 1
            else:
                own_out += 1
    for y in list(range(ry1 + 1, h)) + list(range(0, ry0)):
        row = y * w
        for x in range(w):
            if abs(A[row + x] - B[row + x]) > thr:
                own_out += 1
    return mask, own_in, own_out, components(mask, w, h)


def scratch_path(a):
    """The unwatched in-flight record path, created on demand.

    tools/webgl/serve.py watches tools/webgl and reloads every open studio page the moment anything under it changes
    mtime, so a record written there DURING a run reloads the page the run is measuring - measured 2026-12-06, that
    cost eight runs their page context and left residuals that would not heal. In-flight evidence therefore goes to a
    scratch file under the repo's tmp/, and is copied to its fixture path only once the browser is closed.
    """
    if not a.record:
        return None
    repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # .../tools/webgl/pilot -> repo
    tmp_dir = os.path.join(repo, "tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    path = os.path.join(tmp_dir, "inflight-" + os.path.basename(a.record))
    a.scratch = path
    return path


def flush(a, lines):
    """Write what has been measured so far to the unwatched scratch file (never to the watched fixture path)."""
    if not getattr(a, "scratch", None):
        return
    with open(a.scratch, "w", encoding="utf8") as fh:
        fh.write("\n".join(lines) + "\n")


def publish(a, lines):
    """Copy the finished record into its fixture path - which reloads any open page, so only after the browser."""
    if not (getattr(a, "scratch", None) and a.record):
        return
    flush(a, lines)
    shutil.copyfile(a.scratch, a.record)
    print("record written: %s" % a.record)


def fish_groups(boxes, mask, labels, w, min_fish_px):
    """Which connected shape each fish mostly lives in, and how many fish share the biggest one.

    boxes: the fish's OWN projected boxes in grid cells (no margin - the margin is for the school, this is for the
    fish). For each fish the shape holding most of its pixels wins; two fish answering the same number are inside one
    another's outline, which is the thing the eye reported. Fish with too few pixels in the frame are left out rather
    than guessed at.
    Returns (biggest_group, judged, unjudged, shares).
    """
    owner = []
    for x0, y0, x1, y1 in boxes:
        tally = {}
        for yy in range(max(0, y0), min(len(mask) // w, y1 + 1)):
            row = yy * w
            for xx in range(max(0, x0), min(w, x1 + 1)):
                i = row + xx
                if mask[i]:
                    tally[labels[i]] = tally.get(labels[i], 0) + 1
        tot = sum(tally.values())
        if tot < min_fish_px:
            owner.append(None)
            continue
        lab, px = max(tally.items(), key=lambda kv: kv[1])
        owner.append((lab, px / tot))
    shared = {}
    for r in owner:
        if r:
            shared[r[0]] = shared.get(r[0], 0) + 1
    return (max(shared.values()) if shared else 0, len([r for r in owner if r]),
            len([r for r in owner if not r]), [r[1] for r in owner if r])


def label_map(mask, w, h):
    """4-connected labelling -> (labels per cell, area per label, bbox per label). Labels are 1-based; 0 = background."""
    labels = [0] * (w * h)
    areas, boxes = [0], [(0, 0, -1, -1)]
    for start in range(w * h):
        if not mask[start] or labels[start]:
            continue
        lab = len(areas)
        areas.append(0)
        boxes.append((10 ** 9, 10 ** 9, -1, -1))
        stack = [start]
        labels[start] = lab
        while stack:
            i = stack.pop()
            x, y = i % w, i // w
            a_, b_, c_, d_ = boxes[lab]
            boxes[lab] = (min(a_, x), min(b_, y), max(c_, x), max(d_, y))
            areas[lab] += 1
            for j in ((i - 1,) if x > 0 else ()) + ((i + 1,) if x + 1 < w else ()) \
                    + ((i - w,) if y > 0 else ()) + ((i + w,) if y + 1 < h else ()):
                if mask[j] and not labels[j]:
                    labels[j] = lab
                    stack.append(j)
    return labels, areas, boxes


def components(mask, w, h):
    """4-connected labelling of a boolean mask -> [(area, (x0,y0,x1,y1)), ...] biggest first."""
    labels, areas, boxes = label_map(mask, w, h)
    out = [(areas[l], boxes[l]) for l in range(1, len(areas))]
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
    # fish-level grouping, on planted boxes: the number a card quotes
    wide_mask = blank()
    put(wide_mask, 1, 1, 4, 4)                       # fish A's body
    put(wide_mask, 14, 1, 17, 4)                     # fish B's body, a clear gap
    labs, _, _ = label_map(wide_mask, w, h)
    check("two separate fish -> one fish per outline",
          fish_groups([[1, 1, 4, 4], [14, 1, 17, 4]], wide_mask, labs, w, 10)[:2], (1, 2))
    fused = bytearray(wide_mask)
    for x in range(5, 14):
        fused[2 * w + x] = 1                         # the two bodies joined by a touching tail
    labs2, _, _ = label_map(fused, w, h)
    check("two touching fish -> both in ONE outline",
          fish_groups([[1, 1, 4, 4], [14, 1, 17, 4]], fused, labs2, w, 10)[:2], (2, 2))
    check("a fish with almost no pixels is not judged",
          fish_groups([[1, 1, 4, 4], [20, 10, 21, 11]], wide_mask, labs, w, 10)[:3], (1, 1, 1))
    check("two clear boxes -> no touching pair, one fish-width gap",
          silhouette_gaps([[0, 0, 10, 10], [20, 0, 30, 10]]), (1, 0, [1.0]))
    check("boxes that overlap -> touching, zero gap", silhouette_gaps([[0, 0, 10, 10], [8, 0, 18, 10]]), (1, 1, [0.0]))
    check("a box one width above another -> gap 1.0 vertically",
          silhouette_gaps([[0, 0, 10, 10], [0, 20, 10, 30]])[2], [1.0])
    check("lone fish -> no pairs", silhouette_gaps([[0, 0, 10, 10]]), (0, 0, []))
    A = [50] * (w * h)
    B = list(A)
    for y in range(1, 5):
        for x in list(range(1, 5)) + list(range(12, 16)):
            B[y * w + x] = 200
    _m, oi_, oo_, cp_ = fusion_of(A, B, w, h, (0, 0, w - 1, h - 1), 6.0)
    check("fusion_of finds two bodies", [c[0] for c in cp_], [16, 16])
    check("fusion_of counts every school pixel", oi_, 32)
    check("fusion_of reports nothing outside the region", oo_, 0)
    for y in range(8, 11):                        # a change BELOW a region that stops at row 6
        for x in range(2, 6):
            B[y * w + x] = 200
    _m2, oi2_, oo2_, _c2 = fusion_of(A, B, w, h, (0, 0, w - 1, 6), 6.0)
    check("a change outside the region is counted separately", (oi2_, oo2_), (32, 12))
    # the shadow band: a changed strip BELOW the fish boxes must not count as the animal
    Sh = [50] * (w * h)
    Bh = list(Sh)
    for y in range(1, 4):
        for x in range(2, 6):
            Bh[y * w + x] = 200                       # fish body
    for y in range(7, 10):
        for x in range(2, 8):
            Bh[y * w + x] = 20                        # its shadow on the sand, outside the fish box
    _ms, own_s, other_s, comps_s = fusion_of(Sh, Bh, w, h, (0, 0, w - 1, h - 1), 6.0, [[2, 1, 5, 3]])
    check("a ground shadow is not the school", (own_s, other_s), (12, 18))
    check("and the shape is only the body", [c[0] for c in comps_s], [12])
    _ms2, own2_, other2_, comps2_ = fusion_of(Sh, Bh, w, h, (0, 0, w - 1, h - 1), 6.0)
    check("without boxes it still counts both", (own2_, other2_), (30, 0))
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
                    help="also POST the with/without frames; DIR is where the studio server writes them (the names "
                         "carry the layout sha, so a later visit cannot overwrite the bytes a verdict cited)")
    ap.add_argument("--labels", default=None, metavar="JSON",
                    help="also dump the school pixel masks + component boxes for panel drawing")
    ap.add_argument("--min-fish-px", type=int, default=30, metavar="N",
                    help="own pixels inside a fish's projected box before that fish counts in the fish-level measure")
    ap.add_argument("--separation-floor", type=float, default=1.0, metavar="N",
                    help="the code's same-school floor, in SPEC lengths (fish.js: Math.max(a.len,b.len)*1.0; V-71)")
    ap.add_argument("--min-region-px", type=int, default=400, metavar="N",
                    help="school pixels inside the projected box required before a fusion figure is quoted")
    ap.add_argument("--record", default=None, metavar="PATH")
    ap.add_argument("--max-settle-s", type=int, default=300, metavar="N")
    ap.add_argument("--expect-fish", type=int, default=18, metavar="N",
                    help="the full tank (fish.js MAX_FISH); the probe pauses once it is reached and holding")
    ap.add_argument("--min-stable-s", type=int, default=10, metavar="N",
                    help="seconds of unchanged count needed to pause, once the tank is full")
    ap.add_argument("--only-school-of", default=None, metavar="SPECIES",
                    help="measure only the largest school of this species in each view (a short run that fits inside "
                         "the tab's lifetime, and says so in the record)")
    ap.add_argument("--settle-renders", type=int, default=80, metavar="N",
                    help="renders to allow while waiting for the paused picture to stop changing")
    ap.add_argument("--settle-holds", type=int, default=4, metavar="N",
                    help="identical consecutive reads that count as settled")
    ap.add_argument("--rest-reads", type=int, default=8, metavar="N",
                    help="renders to take with NOTHING touched, to measure whether this pipeline draws the same frame "
                         "twice at rest (0 turns the control off)")
    ap.add_argument("--heal-reads", type=int, default=8, metavar="N",
                    help="extra single renders to take when a difference survives un-hiding, to see whether it heals "
                         "(0 turns the test off)")
    ap.add_argument("--await-arrival", type=int, default=0, metavar="SECONDS",
                    help="after pausing, re-read the reef counts every 20 s up to SECONDS and print each read "
                         "(0 measures immediately - the prior behaviour)")
    ap.add_argument("--plateau-s", type=int, default=75, metavar="N",
                    help="unchanged count this long ends the wait even if the tank never filled, and marks the fault")
    ap.add_argument("--spread", default=None, metavar="SPECIES",
                    help="also re-arrange this species at --spread-gaps spacings (an arrangement, not the behaviour)")
    ap.add_argument("--spread-gaps", default="0.75,1.0,1.5,2.0,3.0", metavar="LIST",
                    help="body lengths to impose, comma separated")
    ap.add_argument("--selftest", action="store_true", help="check the analysis on planted frames, no browser")
    add_gpu_arg(ap)
    a = ap.parse_args()
    if isinstance(a.spread_gaps, str):
        a.spread_gaps = [float(v) for v in a.spread_gaps.split(",") if v.strip()]
    if a.selftest:
        return selftest()
    views = [v for v in VIEWS if a.view in (None, v[0])]
    a.plateau_short = False
    a.paused_at = 0
    if a.spread and len(views) != 1:
        sys.exit("--spread needs --view: an arrangement is measured in one camera, not three at once")
    lines = []
    lines.append("school overlap probe - %s; grid %dx%d at stride %d; threshold %.1f luma; box margin %.0f%%; "
                 "minimum region %d px"
                 % (a.url, SIZE[0] // STRIDE, SIZE[1] // STRIDE, STRIDE, a.threshold, GROW * 100, a.min_region_px))
    lines.append("boot rule: pause at %d fish holding for %ds (a plateau of %ds short of that is a fault the record"
                 " calls out); counts are analysis-grid cells, one per 2x2 block of frame pixels"
                 % (a.expect_fish, a.min_stable_s, a.plateau_s))
    lines.append("settle rule: after pausing, the probe renders until %d identical consecutive reads (up to %d), because"
                 " a paused tank keeps changing while its scene finishes arriving; a view that never settles has its"
                 " pixel figures declared unquotable in the summary"
                 % (a.settle_holds, a.settle_renders))
    lines.append("harness rule: this run kept its in-flight record under tmp/ (tools/webgl is live-reload-watched, so"
                 " writing there during a run reloads the page under measurement) and published it after the browser"
                 " closed")

    scratch_path(a)          # make the unwatched scratch file now, so a crash still has somewhere to land

    def p(s=""):
        print(s)
        lines.append(s)
        flush(a, lines)

    try:
        return _measure(a, lines, p, views)
    except Exception as exc:                      # noqa: BLE001 - the point is to keep the evidence, not to judge
        p("")
        p("RUN ABORTED: %s: %s" % (type(exc).__name__, exc))
        p("Everything above this line was measured before the abort and is on disk; nothing below it was.")
        raise
    finally:
        publish(a, lines)


def _measure(a, lines, p, views):
    # The state lives here, not in main(): the crash that lost a 15-minute run also showed that main() held these
    # names while this function used them, so the first school measured then died on a NameError.
    blob = {}
    a.unsettled = False
    results = []
    sp_results = []
    spread_void = []
    launch_args = chromium_args(gpu=getattr(a, "gpu", False))
    with _playwright()() as pw:
        try:
            b = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=launch_args)
        except Exception:
            b = pw.chromium.launch(headless=True, args=launch_args)
        pg = b.new_page(viewport={"width": SIZE[0], "height": SIZE[1]})
        # NAVIGATION CERTIFICATE: sessionStorage survives a same-origin reload and nothing else, so counting page
        # loads counts exactly the thing that ate this probe's runs - a live-reload navigation mid-measurement. A
        # run whose certificate climbs above 1 while it is measuring has had its picture replaced under it, and
        # every pixel figure in this record is then suspect regardless of what the restore controls say.
        pg.add_init_script("try{sessionStorage.__navs=(+sessionStorage.__navs||0)+1}catch(e){}")
        # A serve.py bus bump reloads every open page mid-run (AGENTS.md reload law); strip the
        # injected live-reload script so the measured page survives. The route registers on a
        # prefix wildcard (url + "**"), so any later pg.goto on the same a.url is covered too.
        strip_live_reload(pg, a.url)
        pg.goto(a.url, wait_until="load", timeout=120000)
        pg.wait_for_function("() => window.__composer && window.pauseAll && window.__fleet", timeout=120000)
        pg.wait_for_function("() => window.__fleet.length > 0", timeout=180000)
        # THE FLEET FILLS AS GLBS STREAM IN, and pauseAll(true) freezes the spawner mid-build. Two measured traps: a
        # probe that paused when __fleet first existed read a four-fish tank with no tangs at all, and a probe that
        # paused after three IDENTICAL reads still read only two fish, because the GLBs streamed unevenly and the count
        # sat flat at 2 for 15 seconds on the way up. So the plateau is timed, and fullness is required: pause at
        # expect-fish once it is holding, and if the count plateaus short of that, say so in the record.
        last, hold, waited = -1, 0, 0
        a.plateau_short = False
        while waited < a.max_settle_s:
            n = pg.evaluate("() => window.__fleet.length")
            sp = pg.evaluate("() => new Set(window.__fleet.map(f => f.spec && f.spec.id)).size")
            hold = hold + 5 if n == last else 0
            if hold in (0, 5) or waited == 0:
                p("      boot: %d fish / %d species after %ds" % (n, sp, waited))
            if n >= a.expect_fish and hold >= a.min_stable_s:
                break
            if last > 0 and n == last and hold >= a.plateau_s:
                p("      PLATEAU FAULT: the tank stopped at %d fish after %ds unchanged and never reached %d. Every"
                  " figure below describes a partly-filled aquarium, not the fleet." % (n, hold, a.expect_fish))
                a.plateau_short = True
                break
            last = n
            pg.wait_for_timeout(5000)
            waited += 5
        else:
            p("      SETTLE TIMEOUT after %ds: pausing anyway, and this run is NOT a full-tank measurement"
              % a.max_settle_s)
            a.plateau_short = True
        pg.evaluate("() => window.pauseAll(true)")
        pg.wait_for_timeout(2500)
        a.paused_at = pg.evaluate("() => window.__fleet.length")
        p("      PAUSED at %d fish (this probe expects %d in a full tank), unchanged for %ds"
          % (a.paused_at, a.expect_fish, hold))
        a.navs_boot = pg.evaluate("() => +sessionStorage.__navs || 0")
        p("      PAGE LOADS at pause: %d (1 = this page is the one that booted; the final line re-reads this)"
          % a.navs_boot)
        a.corals_at = pg.evaluate("() => (window.__corals || []).length")
        a.rocks_at = pg.evaluate("() => (window.__rocks || []).length")
        p("      REEF ARRIVAL at pause: %d corals, %d rocks (rest law wants 52 rocks and 113 corals)"
          % (a.corals_at, a.rocks_at))
        if a.await_arrival:
            waited = 0
            while waited < a.await_arrival:
                pg.wait_for_timeout(20000)
                waited += 20
                counts = pg.evaluate("() => [(window.__corals || []).length, (window.__rocks || []).length]")
                p("      ARRIVAL WAIT +%ds: %d corals, %d rocks" % (waited, counts[0], counts[1]))
                if counts[0] >= 113 and counts[1] >= 52:
                    p("      ARRIVED: the tank is at the arrival count the rest law names (2026-12-07)"
                      " - rest reads taken from here on measure a settled scene")
                    break

        for name, pos, look in views:
            st = pg.evaluate(SETUP, {"pos": pos, "look": look})
            inv = pg.evaluate(SURVEY)
            on = [f for f in inv["fish"] if f["on_screen"]]
            stamp = hashlib.sha256(json.dumps(
                [[round(v, 3) for v in f["world"][:]] + [f["id"]] for f in on]).encode()).hexdigest()[:12]
            p("=== view %s: camera %s look %s, %d fish in the tank, %d projected here, layout sha %s"
              % (name, st["pos"], look, st["fleet"], len(on), stamp))
            # FIRST: make the paused picture actually stop changing, so that a later "did the school's pixels come
            # back" question has a fixed frame to answer against.
            _settled_read, _n_settle, _settle_steps, settled_ok = settle_picture(pg, p, a)
            a.unsettled = a.unsettled or not settled_ok
            # THE FLOOR UNDER EVERY RESIDUAL. A later test in this file renders several times and looks for a
            # difference that will not go away; that claim means nothing unless "nothing touched" is measured the same
            # way. So: read, then render and read again N times, comparing every read with the first. Any px here is
            # the pipeline disagreeing with itself at rest, and it puts a floor under every residual figure below.
            if a.rest_reads:
                first = pg.evaluate(GRAB, {"stride": STRIDE, "png": False})
                rest = []
                step_fp = None
                for _k in range(a.rest_reads):
                    rr = pg.evaluate(GRAB, {"stride": STRIDE, "png": False})
                    d1 = sum(1 for x, y in zip(first["luma"], rr["luma"]) if abs(x - y) > 1)
                    dt = sum(1 for x, y in zip(first["luma"], rr["luma"]) if abs(x - y) > a.threshold)
                    rest.append((d1, dt))
                    if dt and step_fp is None:
                        # name the region the step occupies: the first over-threshold read's
                        # bounding box, centroid, and bottom-half share, in grid px.
                        fw = rr["w"]; fh = rr["h"]
                        xs0, xs1, ys0, ys1, sx, sy, n6 = fw, 0, fh, 0, 0, 0, 0
                        for j, (x, y) in enumerate(zip(first["luma"], rr["luma"])):
                            if abs(x - y) > a.threshold:
                                xx, yy = j % fw, j // fw
                                xs0 = min(xs0, xx); xs1 = max(xs1, xx)
                                ys0 = min(ys0, yy); ys1 = max(ys1, yy)
                                sx += xx; sy += yy; n6 += 1
                        step_fp = "read %d: box x[%d..%d] y[%d..%d] centroid (%.0f, %.0f) %d px, " \
                                  "bottom-half share %.2f" % (_k + 1, xs0, xs1, ys0, ys1,
                                                              sx / max(n6, 1), sy / max(n6, 1), n6,
                                                              sum(1 for j, (x, y) in enumerate(zip(first["luma"], rr["luma"]))
                                                                  if abs(x - y) > a.threshold and j // fw >= fh // 2) / max(n6, 1))
                p("      REST CONTROL (%d further renders, nothing touched): %s px differ by 1 luma after "
                  "each one; at this instrument's %.1f-luma threshold: %s px"
                  % (a.rest_reads, ", ".join(format(d1, ",") for d1, _ in rest), a.threshold,
                     ", ".join(format(dt, ",") for _, dt in rest)))
                if step_fp:
                    p("      STEP FOOTPRINT (first over-threshold read vs the control's first read): %s" % step_fp)
                p("        %s" % ("so a residual measured the same way is a scene change, not render noise"
                                  if all(d1 == 0 and dt == 0 for d1, dt in rest) else
                                  "SO THIS PIPELINE DOES NOT DRAW THE SAME FRAME TWICE AT REST: every residual below "
                                  "has to beat the numbers on the line above before it means anything"))
            p("    frame mean luma %.1f, grid %dx%d at stride %d, threshold %.1f luma, box margin %.0f%%"
              % (pg.evaluate(GRAB, {"stride": STRIDE, "png": False})["mean"], inv["w"] // STRIDE,
                 inv["h"] // STRIDE, STRIDE, a.threshold, GROW * 100))
            by_id = {}
            for f in on:
                # the group is a SCHOOL (fish.js ids them s0, s1, ...). Keying by species measured every school of that
                # species at once, and hid fish that were never in the frame.
                by_id.setdefault(f["school"] or f["id"], []).append(f)
            groups = sorted(by_id.items(), key=lambda kv: -len(kv[1]))
            if a.only_school_of:
                same = [g for g in groups if g[1] and g[1][0]["id"] == a.only_school_of]
                if not same:
                    p("  --only-school-of %s: no school of that species projected into this frame"
                      % a.only_school_of)
                    continue
                p("      SHORT RUN: --only-school-of %s, so the largest school of that species (%s, %d fish here) is"
                  " the only group measured. %d other group(s) in this frame were left alone, and nothing in this run"
                  " is a fleet-wide claim."
                  % (a.only_school_of, same[0][0], len(same[0][1]), len(groups) - 1))
                groups = same[:1]
            for sid, members in groups:
                gaps = [m["nearest_body_lengths"] for m in members if m["nearest_body_lengths"] is not None]
                sgaps = [m["nearest_spec_lengths"] for m in members if m["nearest_spec_lengths"] is not None]
                box = sum(m["body_len"] for m in members) / len(members)
                specl = sum(m["spec_len"] for m in members) / len(members)
                coh = sorted({m["cohesion"] for m in members if m["cohesion"] is not None})
                sp_name = members[0]["id"]
                p("  %-8s %-11s %d fish in this school (%s in this frame), cohesion %s, rendered length %.2f world"
                  " units = %.3fx the spec length %.2f"
                  % (sp_name, sid, members[0]["in_school"], len(members), "/".join(str(c) for c in coh) or "?",
                     box, box / specl if specl else 0.0, specl))
                p("      nearest same-species: %s"
                  % ("%.2f-%.2f body lengths (median %.2f), i.e. %.2f-%.2f spec lengths (median %.2f)"
                     % (min(gaps), max(gaps), sorted(gaps)[len(gaps) // 2],
                        min(sgaps), max(sgaps), sorted(sgaps)[len(sgaps) // 2])
                     if gaps else "NONE (lone fish: no spacing pair exists)"))
                if sgaps:
                    # the code's own floor, in the code's own units: fish.js pushes same-school neighbours apart below
                    # 0.75 spec lengths. Comparing a MEASURED median against it is legal because both are spec lengths.
                    below = [g for g in sgaps if g < a.separation_floor]
                    along = [m["along_abs_cos"] for m in members if m.get("along_abs_cos") is not None]
                    p("      separation floor (a code constant, quoted not measured): same-school neighbours are pushed")
                    p("        apart below %.2f spec lengths. Measured here: median %.2f, and %d of %d fish sit below it."
                      % (a.separation_floor, sorted(sgaps)[len(sgaps) // 2], len(below), len(sgaps)))
                    if along:
                        p("        nearest neighbour ahead or behind (|cos| >= 0.7): %d of %d, so this reads as a line;"
                          " beside: %d" % (len([c for c in along if c >= 0.7]), len(along),
                                           len([c for c in along if c < 0.7])))
                if len(members) < a.min_members:
                    p("      lone-fish control: no pair, no fusion question")
                    continue
                # the noise floor, in the same units as the claim: a 1-luma dither on an 8-bit frame is not a
                # difference the eye is handed, and this instrument's whole measurement is the >threshold difference.
                ref_a = pg.evaluate(GRAB, {"stride": STRIDE, "png": False})
                aa = pg.evaluate(GRAB, {"stride": STRIDE, "png": False})
                w, h, sc = ref_a["w"], ref_a["h"], 1.0 / ref_a["stride"]
                drift_raw, drift_thr, worst_aa = noise_floor(ref_a["luma"], aa["luma"], a.threshold)
                for ab_try in range(1, 4):
                    q_ok, q_reads, q_step = quiescence(pg, a.threshold)
                    if not q_ok:
                        p("      quiescence: NOT STABLE after %d renders (last adjacent step %d px) - measuring anyway"
                          % (q_reads, q_step))
                    with_school, r1, s1 = settled(pg, "with", bool(a.shots), a.threshold)
                    n = pg.evaluate(SET_VISIBLE, {"key": sid, "visible": False})
                    without, r2, s2 = settled(pg, "hidden", bool(a.shots), a.threshold)
                    pg.evaluate(SET_VISIBLE, {"key": sid, "visible": True})
                    restored, r3, s3 = settled(pg, "restored", False, a.threshold)
                    resid_pre = sum(1 for x, y in zip(with_school["luma"], restored["luma"])
                                    if abs(x - y) > a.threshold)
                    if resid_pre == 0 or ab_try == 3:
                        break
                    p("      A/B retry %d: %d px differ between the pre-hide baseline and the restored frame "
                      "(the scene moved inside the A/B window); re-quieting" % (ab_try, resid_pre))
                # the paired reference is the read taken immediately before the hide
                A, B, C = with_school["luma"], without["luma"], restored["luma"]
                thr = a.threshold
                rx0 = max(0, int(min(m["grown"][0] for m in members) * sc))
                ry0 = max(0, int(min(m["grown"][1] for m in members) * sc))
                rx1 = min(w - 1, int(max(m["grown"][2] for m in members) * sc))
                ry1 = min(h - 1, int(max(m["grown"][3] for m in members) * sc))
                fboxes = [[int(m["box"][0] * sc), int(m["box"][1] * sc),
                           int(m["box"][2] * sc), int(m["box"][3] * sc)] for m in members]
                mask, own_in, own_out, _comps = fusion_of(A, B, w, h, (rx0, ry0, rx1, ry1), thr, fboxes)
                shadow_px = sum(1 for y2 in range(ry0, ry1 + 1) for x2 in range(rx0, rx1 + 1)
                                if abs(A[y2 * w + x2] - B[y2 * w + x2]) > thr
                                and not any(bx0 <= x2 <= bx1 and by0 <= y2 <= by1 for bx0, by0, bx1, by1 in fboxes))
                resid = [i for i in range(len(A)) if abs(A[i] - C[i]) > 1]
                resid_in = sum(1 for i in resid if ry0 <= i // w <= ry1 and rx0 <= i % w <= rx1)
                # A settled-but-different read is not yet an explanation, so take one more settled read and ASK the
                # frame whether the difference is still there. If it clears, it was a stale read; if it persists, the
                # region genuinely changed, and the region it lives in is printed either way.
                again, r4, s4 = (None, 0, 0)
                resid2 = resid2_in = -1
                if resid:
                    again, r4, s4 = settled(pg, "restored-again", False, a.threshold)
                    D = again["luma"]
                    resid2 = sum(1 for i in range(len(A)) if abs(A[i] - D[i]) > 1)
                    resid2_in = sum(1 for i in range(len(A))
                                    if abs(A[i] - D[i]) > 1 and ry0 <= i // w <= ry1 and rx0 <= i % w <= rx1)
                comps = components(mask, w, h)
                tot = own_in or 1
                big = comps[0][0] if comps else 0
                share = big / tot * 100.0
                p("      A/A noise floor (two reads, nothing touched): %d px differ at all (worst %d luma), %d px at "
                  "this instrument's %.0f-luma threshold, out of %s grid px"
                  % (drift_raw, worst_aa, drift_thr, a.threshold, format(w * h, ",")))
                p("      settles: with %d read(s), hidden %d, restored %d (last pair still over threshold: "
                  "%d/%d/%d px)" % (r1, r2, r3, s1, s2, s3))
                p("      hid %d objects: %d silhouette px inside the members' own boxes, %d further px changed inside"
                  " the grown box (%d,%d)-(%d,%d) but outside every fish box (sand: ground shadow), %d more in the"
                  " rows above and below"
                  % (n, own_in, shadow_px, rx0, ry0, rx1, ry1, own_out))
                labels, areas, _bx = label_map(mask, w, h)
                npair, ntouch, sgaps = silhouette_gaps([[m["box"][0], m["box"][1], m["box"][2], m["box"][3]]
                                                      for m in members])
                group, judged, unjudged, shares = fish_groups(fboxes, mask, labels, w, a.min_fish_px)
                if npair:
                    p("      SILHOUETTES (the picture's own ruler): %d of %d same-species pairs have boxes that touch "
                      "or overlap; the CLOSEST pair of silhouettes is %s projected fish-widths apart, the median %s, "
                      "the widest %s (1.0 = one fish of clear picture between two outlines)"
                      % (ntouch, npair, min(sgaps), sorted(sgaps)[len(sgaps) // 2], max(sgaps)))
                rays = [m["ray_abs_cos"] for m in members if m.get("ray_abs_cos") is not None]
                if rays:
                    p("      sight line: %d of %d nearest neighbours lie within 15 deg of the camera's line of sight "
                      "(|cos| >= 0.965), so they are stacked along the sight line, not beside each other; median "
                      "|cos| %.2f" % (len([r for r in rays if r >= 0.965]), len(rays),
                                      sorted(rays)[len(rays) // 2]))
                p("      FISH LEVEL: %d of the %d fish whose outlines can be judged answer the SAME connected shape,"
                  " so that many share one outline (%d fish in this frame, %d with too few pixels to judge);"
                  " own-shape share per fish %s"
                  % (group, judged, len(members), unjudged, ["%.0f%%" % (s * 100) for s in shares] or "none"))
                p("      FUSION: %d component(s), largest %d px = %.1f%% of the school's own pixels, next %s"
                  % (len(comps), big, share, [c[0] for c in comps[1:6]] or "none"))
                p("      restore after un-hiding: %d px differ by more than 1 luma - %d INSIDE the box (the school's "
                  "own pixels) and %d outside it, worst %d luma; %d px over this instrument's threshold"
                  % (len(resid), resid_in, len(resid) - resid_in,
                     max([abs(A[i] - C[i]) for i in resid], default=0),
                     sum(1 for i in range(len(A)) if abs(A[i] - C[i]) > thr)))
                if resid:
                    p("      one more settled read (%d render(s)): %d px still differ, %d of them inside the box -> %s"
                      % (r4, resid2, resid2_in,
                         "the difference CLEARED, so the earlier read was stale, not the tank" if resid2 == 0 else
                         "the difference PERSISTS outside the school's box (this probe does not know why; it only "
                         "knows the school's own pixels did or did not return)"))
                    if a.heal_reads:
                        # "Persists" after one extra read is not the same claim as "persists after twenty". Render on
                        # and re-read against the frame this pass started with: if the difference decays it is the
                        # pipeline settling, and the number of renders it took is the finding; if it sits flat it is a
                        # state change, and how many renders did NOT fix it is the honest limit of what is known here.
                        decay = []
                        for _k in range(a.heal_reads):
                            pg.evaluate("() => window.__composer.render()")
                            r_ = pg.evaluate(GRAB, {"stride": STRIDE, "png": False})
                            decay.append(sum(1 for x, y in zip(A, r_["luma"]) if abs(x - y) > 1))
                        p("      heal test, %d further render(s), one after each read: %s px still differ"
                          % (a.heal_reads, ", ".join(format(v, ",") for v in decay)))
                        p("        %s" % ("the difference healed itself, so the earlier read had simply not settled"
                                          if decay and decay[-1] == 0 else
                                          "it had NOT healed after %d render(s); this probe cannot say more than that"
                                          % a.heal_reads))
                bad = []
                offframe = n - len(members)
                if offframe > 0:
                    p("      CENSUS: school %s holds %d fish and only %d project into this frame, so the hide took %d"
                      " off-frame member(s) too, whose ground shadows can land in this picture. A difference outside the"
                      " fish boxes is therefore expected; the fusion figure counts silhouette pixels only, so it is a"
                      " claim-local measure"
                      % (sid, members[0]["in_school"], len(members), offframe))
                if resid_in:
                    bad.append("%d of the school's OWN pixels did not return after un-hiding, so the A/B this measure "
                               "rests on is not a clean pair" % resid_in)
                elif resid:
                    p("      note: the school's own pixels returned exactly; the residual is outside the box, so the "
                      "fusion figure is unaffected (it uses inside-box pixels only), but this run does NOT claim the "
                      "whole frame came back")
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
                if own_in == 0 and own_out == 0:
                    bad.append("hiding changed nothing (inert toggle)")
                if with_school["mean"] < 0.5:
                    bad.append("black read")
                p("      CONTROL: %s" % (("all clean, fusion figure stands" if not resid else
                                         "fusion figure stands; an outside-box residual is noted above, so this run "
                                         "does not claim the whole frame came back")
                                        if not bad else "; ".join(bad)))
                results.append({"view": name, "species": members[0]["id"], "school": sid,
                                "fish": len(members), "stamp": stamp,
                                "cohesion": "/".join(str(c) for c in coh) or "?",
                                "spacing": [m["nearest_body_lengths"] for m in members if
                                             m["nearest_body_lengths"] is not None],
                                "own_px_in_box": own_in, "components": len(comps), "largest_px": big,
                                "fish_group": group, "fish_judged": judged,
                                "pairs": npair, "pairs_touching": ntouch,
                                "min_screen_gap": min(sgaps) if sgaps else None,
                                "share": round(share, 1), "clean": not bad, "why_void": list(bad)})
                if a.shots:
                    for tag, img, note in (("with", with_school, "school in the frame, fusion %.1f%%" % share),
                                           ("hidden", without, "the same frame with this school hidden")):
                        # the layout sha IN the filename: shots/ is untracked and the fleet is re-seeded every
                        # visit, so two runs that both wrote SCHOOL-tv-16x9-yellow-with.png silently replaced the
                        # bytes a verdict was resting on. A frame a card cites must be named by the run that drew it.
                        fn = "SCHOOL-%s-%s-%s_%s" % (name, sid, tag, stamp)
                        try:
                            post_shot(a.url, fn, img["png"])
                            p("      frame: %s (%s, %d fish, layout %s)" % (fn, note, len(members), stamp))
                        except Exception as e:
                            p("      frame NOT saved (%s): %s" % (fn, e))
                # --spread may name a species; the arrangement is still applied to ONE school, because spreading every
                # school of a species at once is a different question than the one the verdict asks
                spread_here = a.spread in (sid, members[0]["id"])
                if spread_here and a.spread != sid:
                    p("      SPREAD: --spread named the species %s; arranging THIS school (%s) only"
                      % (a.spread, sid))
                if spread_here:
                    p("      SPREAD TEST: the same fish re-arranged by hand (an arrangement, NOT the behaviour), in a"
                      " row across the camera, at N of their own rendered body lengths apart.")
                    for target in a.spread_gaps:
                        sp = pg.evaluate(SPREAD, {"key": sid, "n": target, "centre": look})   # sid is a school id
                        sp_saved = sp.pop("saved", []) if isinstance(sp, dict) else []
                        inv2 = pg.evaluate(SURVEY)
                        # sid is a SCHOOL id now, so match the school (or the species, if that is what was named):
                        # filtering on species alone here matched nothing and voided every arrangement
                        on2 = [f for f in inv2["fish"]
                               if f["on_screen"] and (f.get("school") == sid or f["id"] == sid)]
                        A2, _, _ = settled(pg, "spread-with", False, a.threshold)
                        pg.evaluate(SET_VISIBLE, {"key": sid, "visible": False})
                        B2, _, _ = settled(pg, "spread-hidden", False, a.threshold)
                        pg.evaluate(SET_VISIBLE, {"key": sid, "visible": True})
                        if len(on2) < 2:
                            p("        %.2f body lengths: VOID, only %d of %d fish are left in this frame to compare"
                              % (target, len(on2), len(members)))
                            back0 = pg.evaluate(UNSPREAD, {"key": sid, "saved": sp_saved})
                            spread_void.append(target)
                            continue
                        gx0 = max(0, int(min(m["grown"][0] for m in on2) * sc))
                        gy0 = max(0, int(min(m["grown"][1] for m in on2) * sc))
                        gx1 = min(w - 1, int(max(m["grown"][2] for m in on2) * sc))
                        gy1 = min(h - 1, int(max(m["grown"][3] for m in on2) * sc))
                        fb2 = [[int(m["box"][0] * sc), int(m["box"][1] * sc),
                               int(m["box"][2] * sc), int(m["box"][3] * sc)] for m in on2]
                        m2, oi2, oo2, cp2 = fusion_of(A2["luma"], B2["luma"], w, h, (gx0, gy0, gx1, gy1), thr, fb2)
                        sh2 = (cp2[0][0] / oi2 * 100.0) if (cp2 and oi2) else 0.0
                        lb2, ar2, _ = label_map(m2, w, h)
                        g2, j2, u2, _s2 = fish_groups(fb2, m2, lb2, w, a.min_fish_px)
                        np2, nt2, sg2 = silhouette_gaps([[m["box"][0], m["box"][1], m["box"][2], m["box"][3]]
                                                        for m in on2])
                        p("        %.2f body lengths apart: %.1f%% of the school's own pixels in ONE shape (%d of %d"
                          " px, %d shape(s)), %d of %d fish share that outline, %d of %d silhouette pairs touch"
                          % (target, sh2, cp2[0][0] if cp2 else 0, oi2, len(cp2), g2, j2, nt2, np2))
                        if len(on2) < len(members):
                            p("        (this row put %d of the %d fish outside this frame; the figures above are the"
                              " %d that stayed in it)" % (len(members) - len(on2), len(members), len(on2)))
                        sp_results.append({"species": sid, "target": target, "share": round(sh2, 1),
                                           "in_frame": len(on2), "of": len(members),
                                           "school": sid, "sp_name": members[0]["id"],
                                           "own_px": oi2, "comps": len(cp2), "fish_group": g2,
                                           "pairs_touching": nt2, "pairs": np2})
                        back = pg.evaluate(UNSPREAD, {"key": sid, "saved": sp_saved})
                        C2, _, _ = settled(pg, "spread-undo", False, a.threshold)
                        # A is already the with-school LUMA LIST (the natural pass unpacked it above), so the undo is
                        # compared against its list, not against a dict field.
                        # localise it: at a fish, or not
                        fboxes2 = [[int(m["box"][0] * sc), int(m["box"][1] * sc),
                                    int(m["box"][2] * sc), int(m["box"][3] * sc)] for m in on2]
                        un, un_in, un_bb, un_med, un_max = resid_stats(A, C2["luma"], w, h, fboxes2)
                        p("        arranged %d fish (step %.2f world units, the page returned %d saved positions);"
                          " undo restored %d of %d; %d grid px still differ from the frame this pass started with"
                          % (sp["moved"], sp["step"], len(sp_saved), back.get("restored", -1),
                             back.get("asked", -1), un))
                        if un:
                            p("        where it differs: %d px, %d of them inside a fish's own projected box,"
                              " spanning grid (%d,%d)-(%d,%d) of a %dx%d grid; median step %d luma, worst %d"
                              % (un, un_in, un_bb[0], un_bb[1], un_bb[2], un_bb[3], w, h, un_med, un_max))
                        why = []
                        if not sp_saved:
                            why.append("the arrangement function returned no positions to put back")
                        if back.get("error"):
                            why.append("undo reported %r" % back["error"])
                        if back.get("restored") != back.get("asked"):
                            why.append("undo restored %s of %s fish" % (back.get("restored"), back.get("asked")))
                        if un_in:
                            why.append("%d px of a fish's own silhouette did not return" % un_in)
                        elif un:
                            p("        note: %d px of SAND changed and stayed changed (outside every fish box, median"
                              " step %d luma); no fish pixel did, so the arrangement's own figures stand and this pass"
                              " does not claim the tank was left exactly as found" % (un, un_med))
                        if why:
                            p("        this arrangement is VOID: " + "; ".join(why))
                            spread_void.append(target)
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
                # (every p() already flushed; one school's numbers are on disk before the next one starts)
        navs_end = pg.evaluate("() => +sessionStorage.__navs || 0")
        p("PAGE LOADS at close: %d (browser opens with the first load). %s"
          % (navs_end,
             "CLEAN: this page was never reloaded, so no live-reload navigation replaced any frame in this run."
             if navs_end == 1 else
             "INTERRUPTED: the studio page reloaded %d time(s) during this run; pixel figures are quotable only "
             "where a settle/restore control also passed." % (navs_end - 1)))
        b.close()

    p("")
    if sp_results:
        p("")
        p("SPREAD TEST (an imposed arrangement, not the shipped behaviour): %s re-laid out in a row at N of its own"
          " rendered body lengths apart, same renderer, same ruler"
          % ("%s school %s" % (sp_results[0]["sp_name"], sp_results[0]["school"])))
        for r in sp_results:
            p("  %.2f body lengths -> %.1f%% of the school's own pixels in one shape, biggest shared outline %d of"
              " %d fish in frame, %d of %d silhouette pairs touch%s"
              % (r["target"], r["share"], r["fish_group"], r["in_frame"], r["pairs_touching"], r["pairs"],
                 "  <-- VOID, the fish did not come back" if r["target"] in spread_void
                 else ("" if r["in_frame"] == r["of"] else "  (%d of %d fish were pushed out of this frame)"
                       % (r["in_frame"], r["of"]))))
        if spread_void:
            p("  %d of %d arrangements did NOT return the fish's own pixels (marked above): those lines are not"
              " measurements of what the tank was doing, only of the row the probe drew"
              % (len(spread_void), len(sp_results)))
        else:
            p("  every arrangement put the fish themselves back: no fish pixel was left elsewhere in any of the %d"
              " arrangements (the sand figures above say whether the frame as a whole came back, and this run does not"
              " claim more than that)" % len(sp_results))
    if getattr(a, "unsettled", False):
        p("FAULT: at least one view never reached a still picture after pausing. In those views the PIXEL figures -")
        p("  the fusion share, the fish-level outline count - are differences between two different pictures and are")
        p("  not quotable. The GEOMETRY figures (spacing in body lengths, silhouette contact, the sight line) are read")
        p("  from the scene graph rather than from pixels, and stand regardless.")
    else:
        p("Every view reached a still picture before measuring, so the pixel figures are differences between two")
        p("renders of one picture.")
    if getattr(a, "plateau_short", False):
        p("FAULT: THIS RUN IS NOT A FULL-TANK MEASUREMENT. It paused at %d fish; the fleet is expected to hold %d."
          " The schools below are whatever had spawned, not the fleet, and no species figure here may be quoted as a"
          " fleet claim." % (a.paused_at, a.expect_fish))
    else:
        p("Boot check: paused with %d fish, the full tank this probe expects." % a.paused_at)
    p("WHAT THIS MEASURES")
    good = [r for r in results if r["clean"]]
    void = [r for r in results if not r["clean"]]
    for r in sorted(good, key=lambda r: -r["share"]):
        p("  %-9s %-5s %-10s %d fish, cohesion %s, nearest same-species %s body lengths -> %.1f%% of the school's own "
          "pixels are ONE connected shape (%d px, %d components), %d of %d judged fish share that outline, and %d of "          "%d silhouette pairs touch on screen"
          % (r["species"], r["school"], r["view"], r["fish"], r["cohesion"],
             "%.2f-%.2f" % (min(r["spacing"]), max(r["spacing"])) if r["spacing"] else "none",
             r["share"], r["largest_px"], r["components"], r["fish_group"], r["fish_judged"],
             r["pairs_touching"], r["pairs"]))
    for r in void:
        p("  %-9s %-5s %-10s VOID: %s" % (r["species"], r["school"], r["view"], "; ".join(r["why_void"])))
    if not good:
        p("  nothing in this run is quotable: %s"
          % ("no school was measured at all (every species was under --min-members)" if not results else
             "every measured school failed one of its own controls"))
    p("  the fleet is seeded randomly per visit, so this is one tank, one layout per view; a layout sha stamps it")
    p("  the layout sha hashes the fish positions THIS view projects, so two views of one paused tank print different")
    p("  shas: it identifies a measurement, it is not a fingerprint of the whole tank")
    p("  a fusion figure is claim-local: it counts only pixels INSIDE a member's own projected box, so ground shadow")
    p("  (a changed pixel too) is reported as a separate sand figure and cannot enter it. The group is a SCHOOL, and a")
    p("  census line says when off-frame members of that school were hidden with it")
    p("  spacing is in SPEC lengths where it is compared with the code's floor, and in rendered body lengths "
      "everywhere else; the ratio between the two rulers is printed per species")

    if a.labels:
        labels_dir = os.path.dirname(os.path.abspath(a.labels))
        os.makedirs(labels_dir, exist_ok=True)          # the finish step must not die on a missing tmp/
        with open(a.labels, "w", encoding="utf8") as fh:
            json.dump(blob, fh)
        print("labels: %s" % a.labels)
    if a.record:
        publish(a, lines)
    return 0 if any(r["clean"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
