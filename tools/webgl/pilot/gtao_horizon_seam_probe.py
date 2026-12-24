#!/usr/bin/env python3
"""gtao_horizon_seam_probe.py - do the horizon creases come from the GTAO prepass, and does the fix keep coral AO?

Why this file exists. The far reef sheet (`bg_reef`, z=-36, transparent) and the backdrop meet at a horizon that has
twice shown a visible crease in off-corner views (`pilot/plane_edge_trace.py`, hub V-68). One candidate cause: the
composer's `GTAOPass` depth/normal prepass draws transparent planes into its gbuffer, so AO bleeds across the seam line.
This probe A/Bs six scene states on a frozen tank and measures the crease directly: stride-1 band row profiles across
the seam, and per-state whole-frame diffs on a stride-2 grid, so "the seam vanished" is a number, not an impression.

The states: `0_shipped` (untouched), `1_nobg` (hide bg_reef), `2_nogtao` (disable the pass), `3_gtao_exclude_planes`
(wrap `_overrideVisibility` so meshes with `material.depthWrite === false` are also hidden during the depth/normal
prepass - pushed onto `_visibilityCache`, so `_restoreVisibility()` returns them), `4_gtao_exclude_plus_fog` (the same
wrap PLUS a distance fade on the AO term, patched into `gtao.gtaoMaterial.fragmentShader`), `5_restore` (sheets
visible, pass on, stock `_overrideVisibility` AND the stock fragment shader, so the residual check covers the patch).

What v1 measured (fixtures/gtao_horizon_seam_v1.txt + GTAO-SEAM-{wide,surface}_gtao_exclude_planes.png), and what v2
therefore measures. State 3 DID erase the y=505 and y=484 creases and left the foreground coral AO untouched at 0.000
luma - and it exposed a new fault of its own: with both `depthWrite === false` sheets out of the prepass, the flat far
sand plane is unoccluded all the way to `camera.far = 400`, and un-fogged GTAO paints a brand-new dark horizontal shelf
across the middle of the water (y=367 on `wide`, y=378 on `surface`). So state 4 is the candidate fix, and v2 judges
every band against `2_nogtao` - the zero-seam reference - instead of an absolute luma ceiling: open sand and rock
texture steps 2-6 luma on its own row profile, so "worst row step under 1.0" was never a test of anything in a flank.
State 4 must (a) match the reference on the bg_reef/backdrop/far-clip bands, (b) beat state 3's far-clip shelf back to
the reference while state 3 demonstrably still paints it, and (c) keep shading the foreground corals - fog fades AO,
it must not delete it. A fish crossing a flank box masks the seam inside it (v1: a parrotfish in x[60,160), a humuhumu
in x[1100,1260)), so every band line also prints which species sat there (`FISH_BOXES`: each fish's world Box3
projected to frame pixels, read-only).

Harness laws honored (AGENTS.md): the record is written to unwatched `<repo_root>/tmp/` during the browser session and
moved to `--record` only after `browser.close()`; shots are buffered in memory and written after close too, because
serve.py live-reloads every open studio page when anything under tools/webgl changes. A page-load certificate
(sessionStorage counter) proves the run measured one page load. Two renders before every read, per the frozen-frame
staleness control.

usage (repo root, SYSTEM python3 - playwright lives there, PIL does not and none is needed) :
    python3 tools/webgl/pilot/gtao_horizon_seam_probe.py \
        --record tools/webgl/pilot/fixtures/gtao_horizon_seam_v2.txt
    python3 tools/webgl/pilot/gtao_horizon_seam_probe.py --selftest
"""
import argparse
import base64
import os
import shutil
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import add_gpu_arg, chromium_args  # noqa: E402

URL = os.environ.get("AQUARIUM_STUDIO", "http://<CANONICAL_HOST>:8091/tools/webgl/index.html")
ARGS = chromium_args()
MAX_FISH = 18                    # fleet plateau target before the reef wait starts
MIN_CORALS = 113                 # the real full-loaded scene, measured by the v1 run of this probe
MIN_ROCKS = 52                   # (v1 paused at these counts: 113 corals, 52 rocks - the old 76/47 were guesses)
VIEWS = [("wide", [0, 2.6, 48], [0, 0, -4]), ("surface", [0, 5.6, 30], [0, 3.6, -10])]
STATES = ["0_shipped", "1_nobg", "2_nogtao", "3_gtao_exclude_planes", "4_gtao_exclude_plus_fog", "5_restore"]
FOG_STATE = "4_gtao_exclude_plus_fog"
BARE_STATE = "3_gtao_exclude_planes"
REF_STATE = "2_nogtao"           # GTAO off: the zero-seam reference every band is judged against
# (label, x0, y0, x1, y1) on the exact 1280x800 frame, stride 1. The far-clip bands sit in open water over the two
# side openings and catch the shelf state 3 paints when the sheets leave the prepass (wide y=367, surface y=378).
WIDE_BANDS = [
    ("left-flank bg_reef seam", 60, 498, 160, 514),
    ("right-flank bg_reef seam", 1100, 498, 1260, 514),
    ("left-flank backdrop seam", 60, 476, 160, 492),
    ("right-flank backdrop seam", 1100, 476, 1260, 492),
    ("left-open far-clip shelf", 10, 358, 120, 378),
    ("right-open far-clip shelf", 1160, 358, 1270, 378),
    ("foreground coral box (AO preservation check)", 480, 660, 740, 795),
]
SURFACE_BANDS = [
    ("right-flank bg_reef seam", 1040, 606, 1180, 624),
    ("right-flank backdrop seam", 1040, 564, 1180, 582),
    ("left-open far-clip shelf", 10, 368, 120, 388),
    ("right-open far-clip shelf", 1160, 368, 1270, 388),
]
SEAM_LABEL_KEYS = ("bg_reef", "backdrop")   # matched by substring against the band label
FAR_CLIP_KEY = "far-clip"
FG_BOX_LABEL = "foreground coral box (AO preservation check)"
# The fix is the FOGGED exclusion, so it is priced against the reference rather than an absolute step (see docstring).
SEAM_MATCH_MAX_LUMA = 1.0          # |state4 worst step - state2 worst step| on a seam band
FAR_CLIP_FOGGED_MAX_DELTA = 1.0    # state4 far-clip step must stay within this of the reference
FAR_CLIP_BARE_MIN_DELTA = 2.0      # state3 must exceed the reference by MORE than this, else the shelf check has no teeth
FG_AO_ACTIVE_MIN_LUMA = 1.5        # |state4 - state2| in the coral box: fog fades AO, it may not delete it

# ---------------------------------------------------------------- pure analysis


def band_row_profile(luma_flat, width, x0, x1, y0, y1):
    """Mean luma per row for y in [y0, y1) across columns [x0, x1) of a flat width-stride luma buffer."""
    out = []
    for y in range(y0, y1):
        base = y * width
        s = 0.0
        for x in range(x0, x1):
            s += luma_flat[base + x]
        out.append(s / (x1 - x0))
    return out


def max_row_step(profile, y0):
    """Worst row-to-row step of a per-row profile that starts at frame row y0, with its location and spread."""
    if len(profile) < 2:
        v = float(profile[0]) if profile else 0.0
        return {"max_abs": 0.0, "signed": 0.0, "y_from": y0, "y_to": y0,
                "min_luma": v, "max_luma": v, "median_abs": 0.0}
    steps = [profile[i + 1] - profile[i] for i in range(len(profile) - 1)]
    worst = max(range(len(steps)), key=lambda i: abs(steps[i]))
    mags = sorted(abs(s) for s in steps)
    n = len(mags)
    median = mags[n // 2] if n % 2 else 0.5 * (mags[n // 2 - 1] + mags[n // 2])
    return {"max_abs": abs(steps[worst]), "signed": steps[worst], "y_from": y0 + worst, "y_to": y0 + worst + 1,
            "min_luma": float(min(profile)), "max_luma": float(max(profile)), "median_abs": median}


def diff_stats(a, b, width, height, box=None):
    """Compare two flat luma buffers (optionally only inside box=(x0, y0, x1, y1)); signed convention b - a."""
    if box:
        x0, y0, x1, y1 = box
        n = min(width * height, len(a), len(b))
        x1, y1 = min(x1, width), min(y1, height)
        idxs = [y * width + x for y in range(max(0, y0), y1) for x in range(max(0, x0), x1)
                if y * width + x < n]
    else:
        idxs = range(min(len(a), len(b), width * height))
    gt1 = gt6 = 0
    tot_abs = tot_sig = mx = 0.0
    for i in idxs:
        d = b[i] - a[i]
        ad = abs(d)
        tot_abs += ad
        tot_sig += d
        if ad > mx:
            mx = ad
        if ad > 1:
            gt1 += 1
        if ad > 6:
            gt6 += 1
    n = max(1, len(idxs))
    return {"px_gt1": gt1, "px_gt6": gt6, "mean_abs": tot_abs / n, "max_abs": mx, "mean_signed": tot_sig / n}


def band_index(bands, label):
    """Index of a band by exact label, or None - so no band position is ever hard-coded."""
    for i, b in enumerate(bands):
        if b[0] == label:
            return i
    return None


def fish_overlap_labels(band_box, fish_boxes):
    """Sorted species whose projected screen box overlaps a band.

    band_box is (x0, y0, x1, y1) in frame pixels; fish_boxes is [(species, (x0, y0, x1, y1)), ...] from FISH_BOXES.
    A fish inside a flank box masks (or fakes) a step there, so the reader of the record must see it on the band line."""
    x0, y0, x1, y1 = band_box
    hits = set()
    for species, box in fish_boxes:
        fx0, fy0, fx1, fy1 = box
        if fx0 < x1 and fx1 > x0 and fy0 < y1 and fy1 > y0:
            hits.add(species)
    return sorted(hits)


def vendor_gtao_patch_anchored():
    """True if the AO-fade patch of state 4 still has its anchor and its variables in the vendored GTAO shader."""
    path = os.path.join(repo_root(), "tools", "webgl", "vendor", "addons", "shaders", "GTAOShader.js")
    try:
        with open(path, encoding="utf8") as fh:
            src = fh.read()
    except OSError:
        return False
    return ("gl_FragColor = FRAGMENT_OUTPUT;" in src          # the replace() anchor
            and "vec3 viewPos = getViewPosition(vUv, depth);" in src   # viewPos, used by the fade
            and "float ao = 0.0;" in src)                    # ao, the term the fade mixes toward 1.0


def verdict_from_states(seam_pairs, far_clip_triples, fg_ao):
    """Classify the run: the fogged planes-exclusion state reproduces the zero-seam reference on every seam, erases
    the far-clip shelf that the bare exclusion state paints, and still shades the foreground corals.

    seam_pairs: [(label, worst step under 4_gtao_exclude_plus_fog, worst step under 2_nogtao), ...] for the bg_reef and
        backdrop bands of every view (luma, stride-1 row profiles).
    far_clip_triples: [(label, step under 3_gtao_exclude_planes, step under 4_gtao_exclude_plus_fog, step under
        2_nogtao), ...] for the open-water far-clip bands, where state 3 is known to paint a shelf.
    fg_ao: (state4 - state0, state2 - state0) mean absolute luma in the foreground coral box; their separation is how
        much AO the fog-faded pass still puts on the corals."""
    faults = []
    if not seam_pairs:
        faults.append("no bg_reef/backdrop seam bands were measured, so the fix is unjudged")
    if not far_clip_triples:
        faults.append("no far-clip shelf bands were measured, so the new fault is unjudged")
    for label, s4, sn in seam_pairs:
        if abs(s4 - sn) > SEAM_MATCH_MAX_LUMA:
            faults.append("%s still steps under the fogged state: %.3f luma against the %.3f-luma zero-seam reference "
                          "(delta %.3f over the %.1f allowed)" % (label, s4, sn, abs(s4 - sn), SEAM_MATCH_MAX_LUMA))
    for label, s3, s4, sn in far_clip_triples:
        if s4 > sn + FAR_CLIP_FOGGED_MAX_DELTA:
            faults.append("%s keeps the far-clip shelf under the fogged state: %.3f luma step, reference %.3f (delta "
                          "%.3f over the %.1f allowed)" % (label, s4, sn, s4 - sn, FAR_CLIP_FOGGED_MAX_DELTA))
        if s3 <= sn + FAR_CLIP_BARE_MIN_DELTA:
            faults.append("%s does not show the shelf under the bare exclusion state either (%.3f luma, reference "
                          "%.3f) - the band never had the fault, so it proves nothing about the fog" % (label, s3, sn))
    if fg_ao is None:
        faults.append("the foreground coral box was never measured (no wide view), so AO preservation is unproven")
    else:
        fg4, fgn = fg_ao
        if abs(fg4 - fgn) < FG_AO_ACTIVE_MIN_LUMA:
            faults.append("foreground coral AO moves only %.3f luma between the fogged state (%.3f vs shipped) and GTAO "
                          "off (%.3f vs shipped) - under %.1f, so the fog has deleted the AO it was supposed to keep"
                          % (abs(fg4 - fgn), fg4, fgn, FG_AO_ACTIVE_MIN_LUMA))
    if faults:
        return "FAIL: " + "; ".join(faults)
    return ("PASS: the fogged planes-exclusion state sits within %.1f luma of the 2_nogtao reference on all %d seam "
            "bands, erases the far-clip shelf that state 3 still paints on all %d open-water bands, and leaves "
            "foreground coral AO %.3f luma from the GTAO-off frame (floor %.1f)"
            % (SEAM_MATCH_MAX_LUMA, len(seam_pairs), len(far_clip_triples), abs(fg_ao[0] - fg_ao[1]),
               FG_AO_ACTIVE_MIN_LUMA))


def repo_root():
    d = os.path.abspath(__file__)
    for _ in range(4):           # file -> pilot -> webgl -> tools -> repo root
        d = os.path.dirname(d)
    return d


def scratch_path(record_path):
    """In-flight record location: unwatched <repo_root>/tmp/, never tools/webgl/ (live-reload watch tree)."""
    return os.path.join(repo_root(), "tmp", "inflight-" + os.path.basename(record_path))

# ---------------------------------------------------------------- page-side JS

READ = """
(o) => {
  // two renders before the read (frozen-frame control), then stride-1 band row profiles + a stride-2 full-frame
  // luma grid computed in JS so page.evaluate never ships 1,024,000 raw bytes
  window.__composer.render();
  window.__composer.render();
  const cv = window.__renderer.domElement;
  const W = cv.width, H = cv.height;
  const oc = new OffscreenCanvas(W, H);
  const cx = oc.getContext('2d', { willReadFrequently: true });
  cx.drawImage(cv, 0, 0);
  const d = cx.getImageData(0, 0, W, H).data;
  const fw = Math.floor(W / 2), fh = Math.floor(H / 2);
  const full = new Array(fw * fh);
  for (let y = 0, j = 0; y < fh; y++) {
    for (let x = 0; x < fw; x++, j++) {
      const i = ((y * 2) * W + x * 2) * 4;
      full[j] = 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
    }
  }
  const bands = o.bands.map(b => {
    const x0 = b[0], y0 = b[1], x1 = b[2], y1 = b[3];
    const rows = [];
    for (let y = y0; y < y1; y++) {
      let s = 0;
      for (let x = x0; x < x1; x++) {
        const i = (y * W + x) * 4;
        s += 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
      }
      rows.push(s / (x1 - x0));
    }
    return rows;
  });
  let png = null;
  if (o.shot) {
    const c2 = document.createElement('canvas');
    c2.width = W; c2.height = H;
    c2.getContext('2d').drawImage(cv, 0, 0);
    png = c2.toDataURL('image/png');
  }
  return {fw: fw, fh: fh, full: full, bands: bands, png: png};
}
"""

FISH_BOXES = """
async () => {
  // read-only: every fish's world Box3 projected into frame pixels, so each band line can say whether a fish sat in
  // it and masked (or faked) a step. Nothing here writes to the scene, the composer, or the record.
  const T = await import('three');
  const cam = window.__camera, cv = window.__renderer.domElement;
  const W = cv.width, H = cv.height;
  const fish = [];
  for (const f of (window.__fleet || [])) {
    if (!f || !f.mesh) continue;
    const box = new T.Box3().setFromObject(f.mesh);
    if (box.isEmpty()) continue;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity, onScreen = 0;
    for (let i = 0; i < 8; i++) {                   // all eight corners: min/max projected is not the screen box
      const v = new T.Vector3(
        (i & 1) ? box.max.x : box.min.x,
        (i & 2) ? box.max.y : box.min.y,
        (i & 4) ? box.max.z : box.min.z
      ).project(cam);
      if (!isFinite(v.x) || !isFinite(v.y) || v.z > 1) continue;   // behind the eye / past the far clip
      onScreen++;
      const sx = (v.x * 0.5 + 0.5) * W, sy = (0.5 - v.y * 0.5) * H;
      if (sx < x0) x0 = sx;
      if (sx > x1) x1 = sx;
      if (sy < y0) y0 = sy;
      if (sy > y1) y1 = sy;
    }
    if (!onScreen) continue;
    fish.push({species: (f.spec && f.spec.id) || 'unknown',
               box: [Math.round(x0), Math.round(y0), Math.round(x1), Math.round(y1)]});
  }
  return {W: W, H: H, fish: fish};
}
"""

SETUP = """
() => {
  try { window.pauseAll(true); } catch (e) {}
  let bg = null;
  window.__scene.traverse((o) => {
    if (!bg && o.isMesh && Math.abs(o.position.z - (-36)) < 0.5 && o.material && o.material.transparent) bg = o;
  });
  const gtao = (window.__composer.passes || []).find(p => p.constructor && p.constructor.name === 'GTAOPass') || null;
  const origFrag = gtao && gtao.gtaoMaterial ? gtao.gtaoMaterial.fragmentShader : null;
  const FOG_TOKEN = 'ao = mix(1.0, ao, exp(-pow(0.010 * length(viewPos), 2.0))); ';
  const stockFrag = origFrag ? origFrag.split(FOG_TOKEN).join('') : null;
  const protoVis = gtao ? Object.getPrototypeOf(gtao)._overrideVisibility : null;
  window.__probe = {bg: bg, gtao: gtao, orig: gtao ? gtao._overrideVisibility : null, origFrag: origFrag,
                    protoVis: protoVis, stockFrag: stockFrag, fogToken: FOG_TOKEN};
  return {
    fish: (window.__fleet || []).length,
    corals: (window.__corals || []).length,
    rocks: (window.__rocks || []).length,
    bg: bg ? (bg.name || 'bg_reef') : null,
    backdrop: window.__backdrop ? 'present' : null,
    gtao: !!gtao,
    wrappable: !!(gtao && typeof gtao._overrideVisibility === 'function' && Array.isArray(gtao._visibilityCache)),
    // state 4 rewrites the AO term, so the anchor text has to be in the shipped shader source
    fragPatchable: !!(typeof origFrag === 'string' && origFrag.indexOf('gl_FragColor = FRAGMENT_OUTPUT;') >= 0),
    protoVisFound: !!(protoVis && typeof protoVis === 'function' && protoVis !== (gtao ? gtao._overrideVisibility : null)),
    stockFogStripped: !!(origFrag && stockFrag && stockFrag !== origFrag)
  };
}
"""

SET_STATE = """
(s) => {
  const P = window.__probe, bg = P.bg, gtao = P.gtao, mat = gtao.gtaoMaterial;
  bg.visible = true;                     // every state starts from shipped visibility, then applies its one change
  gtao.enabled = true;
  gtao._overrideVisibility = P.orig;
  const bare = (s === '3_gtao_exclude_planes' || s === '4_gtao_exclude_plus_fog');
  const targetFrag = bare ? (P.stockFrag || P.origFrag) : P.origFrag;
  if (mat && mat.fragmentShader !== targetFrag) {
    mat.fragmentShader = targetFrag;     // stock un-fogged shader for bare/fog states (shipped shader for 0/1/2/5)
    mat.needsUpdate = true;
  }
  const excludePlanes = () => {
    const orig = P.protoVis || P.orig;   // STOCK prototype prepass - never the shipped V-73 wrapper (double-wrap bug)
    gtao._overrideVisibility = function () {
      orig.call(this);                   // stock prepass: hide points/lines, cache them
      const cache = this._visibilityCache;
      this.scene.traverse((o) => {       // also hide transparent-depth planes (the bg_reef/backdrop sheets)
        if (o.isMesh && o.material && o.material.depthWrite === false && o.visible) {
          o.visible = false;
          cache.push(o);                 // _restoreVisibility() puts them back on its own
        }
      });
    };
  };
  if (s === '1_nobg') { bg.visible = false; }
  else if (s === '2_nogtao') { gtao.enabled = false; }
  else if (s === '3_gtao_exclude_planes' || s === '4_gtao_exclude_plus_fog') {
    excludePlanes();
    if (s === '4_gtao_exclude_plus_fog') {
      // ...and fade the AO with view distance, so the exposed far sand (out to camera.far) is not painted dark: the
      // shelf state 3 discovers. Foreground corals sit at ~30 units, where exp(-(0.010*d)^2) is still ~0.9.
      mat.fragmentShader = targetFrag.replace('gl_FragColor = FRAGMENT_OUTPUT;', 'ao = mix(1.0, ao, exp(-pow(0.010 * length(viewPos), 2.0))); gl_FragColor = FRAGMENT_OUTPUT;');
      mat.needsUpdate = true;
    }
  }
  return {state: s, bg: bg.visible, gtao: gtao.enabled, wrapped: gtao._overrideVisibility !== P.orig,
          fogPatched: !!(bare && s === '4_gtao_exclude_plus_fog' && mat && targetFrag && mat.fragmentShader !== targetFrag),
          fogLayers: (mat && mat.fragmentShader ? mat.fragmentShader.split('exp(-pow(0.010').length - 1 : -1),
          visIsShipped: !!(gtao && gtao._overrideVisibility === P.orig)};
}
"""

SET_CAMERA = """
(v) => {
  const cam = window.__camera;
  cam.position.set(v.pos[0], v.pos[1], v.pos[2]);
  cam.lookAt(v.look[0], v.look[1], v.look[2]);
  cam.updateMatrixWorld(true);
  window.__composer.render();
  return [cam.position.x, cam.position.y, cam.position.z];
}
"""

# ---------------------------------------------------------------- selftest


def selftest():
    """Planted buffers: the analysis must find the step, the trough, and the box, and refuse a wiped-out AO."""
    ok = fails = 0

    def check(label, got, want):
        nonlocal ok, fails
        if got == want:
            ok += 1
            print("ok     %-48s got %s" % (label, got))
        else:
            fails += 1
            print("FAIL   %-48s got %s want %s" % (label, got, want))

    def flat(width, height, per_row):
        return [per_row[y] for y in range(height) for _ in range(width)]

    # 1: smooth gradient -> no crease
    w, h = 6, 20
    grad = flat(w, h, [100.0 + 0.4 * y for y in range(h)])
    ms = max_row_step(band_row_profile(grad, w, 0, w, 0, h), 0)
    check("smooth gradient has no row step > 1.0", ms["max_abs"] <= 1.0, True)

    # 2: planted 23-luma single-row cliff at y=505->506
    h2 = 512
    cliff = flat(4, h2, [100.0 if y <= 505 else 123.0 for y in range(h2)])
    ms = max_row_step(band_row_profile(cliff, 4, 0, 4, 0, h2), 0)
    check("23-luma cliff caught at y505->506 signed +23.0",
          (ms["y_from"], ms["y_to"], ms["signed"], ms["max_abs"]), (505, 506, 23.0, 23.0))

    # 3: dark trough (137, 131, 125, 113, 138) starting at frame row 500
    rows = [137.0, 131.0, 125.0, 113.0, 138.0]
    ms = max_row_step(band_row_profile(flat(4, 5, rows), 4, 0, 4, 0, 5), 500)
    check("dark trough caught: min 113.0, signed +25.0",
          (ms["min_luma"], ms["signed"], ms["y_from"], ms["y_to"]), (113.0, 25.0, 503, 504))
    check("trough median row step is 9.0 (median of 6,6,12,25)", ms["median_abs"], 9.0)

    # 4: identical buffers are silence
    a = [100.0] * 160
    b = list(a)
    ds = diff_stats(a, b, 16, 10)
    check("identical buffers diff to nothing", (ds["px_gt1"], ds["px_gt6"], ds["max_abs"], ds["mean_signed"]),
          (0, 0, 0.0, 0.0))

    # 5: a 1-luma dither is not a step; a 10-luma step is, in the same units the claim uses
    dither = list(a)
    for i in range(40):
        dither[i] += 1.0
    step10 = list(a)
    for i in range(40):
        step10[i] += 10.0
    check("1-luma dither: px_gt1=0, px_gt6=0",
          (diff_stats(a, dither, 16, 10)["px_gt1"], diff_stats(a, dither, 16, 10)["px_gt6"]), (0, 0))
    check("10-luma step: px_gt1=40, px_gt6=40",
          (diff_stats(a, step10, 16, 10)["px_gt1"], diff_stats(a, step10, 16, 10)["px_gt6"]), (40, 40))

    # 6: box scoping ignores pixels outside the box
    inside = list(a)
    inside[4 * 16 + 5] += 50.0                 # (5,4) is inside (4,3)-(10,7)
    outside = list(a)
    outside[9 * 16 + 12] += 50.0               # (12,9) is outside
    check("diff_stats box scopes to its pixels",
          (diff_stats(a, inside, 16, 10, box=(4, 3, 10, 7))["px_gt1"],
           diff_stats(a, outside, 16, 10, box=(4, 3, 10, 7))["px_gt1"]), (1, 0))

    # 7-13: the verdict is priced against the 2_nogtao reference, not an absolute ceiling. Natural texture steps
    # 2-6 luma on its own, so a good run has state-4 and reference steps that merely AGREE; and state 3 must still
    # paint the far-clip shelf, or the fog has nothing to have fixed.
    seam_good = [("wide/left-flank bg_reef seam", 0.42, 0.39), ("wide/right-flank backdrop seam", 2.31, 2.90),
                 ("surface/right-flank bg_reef seam", 2.20, 2.20), ("surface/right-flank backdrop seam", 8.35, 8.33)]
    far_good = [("wide/left-open far-clip shelf", 14.2, 0.83, 0.71),
                ("wide/right-open far-clip shelf", 13.6, 1.02, 0.90),
                ("surface/right-open far-clip shelf", 11.0, 1.31, 1.05)]
    fg_good = (0.22, 3.40)                      # state 4 keeps the shipped AO; GTAO off moves the box by 3.18
    check("verdict passes on reference-matched seams, erased shelf, living coral AO",
          verdict_from_states(seam_good, far_good, fg_good).startswith("PASS"), True)
    bad_seam = [("wide/left-flank bg_reef seam", 5.10, 0.39)]
    check("verdict refuses a seam band that still steps under the fogged state",
          verdict_from_states(bad_seam, far_good, fg_good).startswith("FAIL"), True)
    check("refusal names the band and the reference",
          "bg_reef" in verdict_from_states(bad_seam, far_good, fg_good)
          and "zero-seam reference" in verdict_from_states(bad_seam, far_good, fg_good), True)
    far_survives = [("wide/left-open far-clip shelf", 14.2, 6.80, 0.71)]
    check("verdict refuses a far-clip shelf that survives the fog",
          verdict_from_states(seam_good, far_survives, fg_good).startswith("FAIL"), True)
    check("that refusal says shelf", "shelf" in verdict_from_states(seam_good, far_survives, fg_good), True)
    far_no_teeth = [("wide/left-open far-clip shelf", 1.20, 1.10, 0.71)]
    check("verdict refuses a band where state 3 never had the fault",
          verdict_from_states(seam_good, far_no_teeth, fg_good).startswith("FAIL"), True)
    fg_dead = (3.35, 3.40)                      # fogged state == GTAO off: the AO is gone, not faded
    check("verdict refuses an AO the fog deleted instead of faded",
          verdict_from_states(seam_good, far_good, fg_dead).startswith("FAIL"), True)
    check("that refusal names the coral AO",
          "coral AO" in verdict_from_states(seam_good, far_good, fg_dead), True)
    check("verdict refuses missing measurements", verdict_from_states([], [], None).startswith("FAIL"), True)

    # 14: the states are the six, the fogged fix is in, the old bare 4_restore is gone
    check("STATES are the six states", STATES, ["0_shipped", "1_nobg", "2_nogtao", "3_gtao_exclude_planes",
                                                "4_gtao_exclude_plus_fog", "5_restore"])
    check("no bare 4_restore survives", any(s.startswith("4_restore") for s in STATES), False)

    # 15: the real full-loaded reef the v1 run measured, so the freeze never lands mid-stream again
    check("reef gates are the measured full-scene counts", (MIN_CORALS, MIN_ROCKS), (113, 52))

    # 16-18: the bands - both views carry the far-clip shelf, the coral box is found by label, never by position
    check("WIDE_BANDS has both open-water far-clip bands",
          sum(1 for b in WIDE_BANDS if FAR_CLIP_KEY in b[0]), 2)
    check("SURFACE_BANDS has both open-water far-clip bands",
          sum(1 for b in SURFACE_BANDS if FAR_CLIP_KEY in b[0]), 2)
    check("every seam band is judged in both views",
          sum(1 for b in WIDE_BANDS + SURFACE_BANDS if any(k in b[0] for k in SEAM_LABEL_KEYS)), 6)
    check("band_index finds the coral box by label (wide)", band_index(WIDE_BANDS, FG_BOX_LABEL),
          len(WIDE_BANDS) - 1)
    check("band_index returns None for a band that is not there", band_index(SURFACE_BANDS, FG_BOX_LABEL), None)
    check("the far-clip band rows sit where v1 saw the shelf",
          [b[1:][1] for b in WIDE_BANDS if FAR_CLIP_KEY in b[0]], [358, 358])

    # 19-20: the fish annotation - a fish in a flank box must be reported, an empty box must say NONE
    boxes = [("parrotfish", (66, 470, 150, 512)), ("humuhumu", (1120, 480, 1250, 520))]
    left_bg = [b for b in WIDE_BANDS if "left-flank bg_reef" in b[0]][0]
    right_bd = [b for b in WIDE_BANDS if "right-flank backdrop" in b[0]][0]
    far = [b for b in WIDE_BANDS if "left-open far-clip" in b[0]][0]
    check("a fish inside the left bg_reef box is named",
          fish_overlap_labels(left_bg[1:], boxes), ["parrotfish"])
    check("a fish inside the right backdrop box is named",
          fish_overlap_labels(right_bd[1:], boxes), ["humuhumu"])
    check("an open far-clip box with no fish says NONE", fish_overlap_labels(far[1:], boxes), [])

    # 21-24: the patch itself - it must live in the JS, restore on every other state, and anchor on real shader text
    check("SETUP separates shipped override/shader from stock protoVis/stockFrag",
          "const origFrag = gtao && gtao.gtaoMaterial ? gtao.gtaoMaterial.fragmentShader : null;" in SETUP
          and "protoVis" in SETUP and "stockFrag" in SETUP
          and "Object.getPrototypeOf(gtao)._overrideVisibility" in SETUP, True)
    check("SET_STATE resets bare/fog to stockFrag and shipped to origFrag",
          "const targetFrag = bare ?" in SET_STATE and "mat.fragmentShader !== targetFrag" in SET_STATE
          and "mat.fragmentShader = targetFrag;" in SET_STATE and "mat.needsUpdate = true" in SET_STATE, True)
    check("excludePlanes wraps stock protoVis, never shipped P.orig",
          "const orig = P.protoVis || P.orig" in SET_STATE and "const orig = P.orig;" not in SET_STATE, True)
    check("SET_STATE fades stock targetFrag once (never P.origFrag again)",
          "ao = mix(1.0, ao, exp(-pow(0.010 * length(viewPos), 2.0)));" in SET_STATE
          and "targetFrag.replace('gl_FragColor = FRAGMENT_OUTPUT;'" in SET_STATE
          and "P.origFrag.replace(" not in SET_STATE, True)
    check("state 4 wraps the prepass AND patches the shader",
          SET_STATE.count("excludePlanes();") == 1 and "'3_gtao_exclude_planes' || s === '4_gtao_exclude_plus_fog'"
          in SET_STATE and "fogPatched" in SET_STATE, True)
    check("the vendored GTAO shader still carries the patch anchor and its variables",
          vendor_gtao_patch_anchored(), True)
    check("FISH_BOXES projects each fish's world Box3", "new T.Box3().setFromObject(f.mesh)" in FISH_BOXES, True)

    # 25: scratch resolves under <repo_root>/tmp and never inside the watched tools/webgl tree
    sp = scratch_path(os.path.join(repo_root(), "tools", "webgl", "pilot", "fixtures", "gtao_horizon_seam_v2.txt"))
    segs = os.path.normpath(os.path.relpath(sp, repo_root())).split(os.sep)
    check("scratch_path is under <repo_root>/tmp/", segs[0] == "tmp", True)
    check("scratch_path never lands under tools/webgl", "webgl" not in segs, True)
    check("scratch_path is named inflight-<basename>", os.path.basename(sp), "inflight-gtao_horizon_seam_v2.txt")

    print("gtao_horizon_seam_probe selftest: %s (%d of %d checks)" % ("PASS" if not fails else "FAIL", ok, ok + fails))
    return 0 if not fails else 1

# ---------------------------------------------------------------- browser run


def main():
    ap = argparse.ArgumentParser(description="is the horizon crease a GTAO prepass artefact, does excluding the "
                                             "transparent planes plus fogging the AO term erase it without taking the "
                                             "far-clip shelf with it or the coral AO, and does a fish sit in any box?")
    ap.add_argument("--url", default=URL)
    ap.add_argument("--record", default=None, metavar="PATH",
                    help="final text report; in-flight it lives in unwatched <repo_root>/tmp/ and is moved here only "
                         "after browser.close()")
    ap.add_argument("--shots", default=None, metavar="DIR",
                    help="directory (e.g. tools/webgl/shots) for GTAO-SEAM-{view}-{state}.png; buffered in RAM and "
                         "written after the browser closes, so the watched tree stays untouched mid-run")
    ap.add_argument("--wait-reef-sec", type=int, default=240, metavar="N",
                    help="max seconds after the 18-fish plateau to wait for corals>=%d AND rocks>=%d before pausing"
                         % (MIN_CORALS, MIN_ROCKS))
    ap.add_argument("--selftest", action="store_true", help="check the analysis on planted buffers, no browser")
    add_gpu_arg(ap)
    a = ap.parse_args()
    if a.selftest:
        return selftest()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("this probe needs playwright: run it with system python3, not .venv/bin/python")

    lines = []
    scratch = None
    published = [False]
    if a.record:
        tmp_dir = os.path.join(repo_root(), "tmp")
        os.makedirs(tmp_dir, exist_ok=True)
        scratch = scratch_path(a.record)

    def flush():
        if scratch:
            with open(scratch, "w", encoding="utf8") as fh:
                fh.write("\n".join(lines) + "\n")

    def publish():
        if scratch and not published[0]:
            flush()
            shutil.move(scratch, a.record)
            published[0] = True

    def p(s=""):
        print(s)
        lines.append(s)
        flush()

    def band_profile(read, k):
        return read["bands"][k]

    p("GTAO horizon seam probe - %s" % a.url)
    p("harness rule: the in-flight record lives under <repo_root>/tmp/ and is moved to --record only after the "
      "browser closes; tools/webgl/ is not written during the session (serve.py reloads every studio page it watches)")
    p("states: %s" % ", ".join(STATES))
    p("reference: every seam band is priced against %s (natural sand/rock texture steps 2-6 luma on its own, so an "
      "absolute ceiling means nothing in an open flank)" % REF_STATE)
    shots = []
    navs_boot = navs_close = -1
    residuals = []
    fog_flags = []
    seam_pairs = []                 # (label, state4 step, reference step) - both views
    far_clip_triples = []           # (label, state3 step, state4 step, reference step) - both views
    masked = []                     # bands a fish was sitting in
    fg_ao = None                    # (state4 vs shipped, state2 vs shipped) in the foreground coral box
    code = 1
    launch_args = chromium_args(gpu=a.gpu)
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=launch_args)
        except Exception:
            b = pw.chromium.launch(headless=True, args=launch_args)
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        events = []
        pg.on("framenavigated", lambda f: events.append("framenavigated: %s" % f.url))
        pg.on("pageerror", lambda e: events.append("pageerror: %s" % str(e)[:200]))
        pg.add_init_script("try{sessionStorage.__navs=(+sessionStorage.__navs||0)+1}catch(e){}")
        try:
            strip_live_reload(pg, a.url)  # strip bus-reload script
            pg.goto(a.url, wait_until="load", timeout=120000)
            # boot: >= 18 fish, held for 5s (the fleet must have finished spawning before it can be frozen)
            fish_ok = "() => ((window.__fleet || []).length >= %d)" % MAX_FISH
            for _ in range(60):
                pg.wait_for_function(fish_ok, timeout=300000)
                pg.wait_for_timeout(5000)
                if pg.evaluate(fish_ok):
                    break
            p("boot: fleet plateaued at %d fish" % pg.evaluate("() => (window.__fleet || []).length"))
            # reef: the stream keeps arriving after the fish plateau; pausing mid-stream is the drift we must not
            # mistake for a scene property (corals >= %d AND rocks >= %d before the freeze)
            waited = 0
            counts = (0, 0)
            while True:
                counts = pg.evaluate("() => [(window.__corals || []).length, (window.__rocks || []).length]")
                if counts[0] >= MIN_CORALS and counts[1] >= MIN_ROCKS:
                    p("reef loaded: %d corals, %d rocks after %ds" % (counts[0], counts[1], waited))
                    break
                p("  reef wait %ds: %d corals (want %d), %d rocks (want %d)"
                  % (waited, counts[0], MIN_CORALS, counts[1], MIN_ROCKS))
                if waited >= a.wait_reef_sec:
                    p("  REEF TIMEOUT after %ds: proceeding with %d corals, %d rocks - NOT a fully loaded scene"
                      % (waited, counts[0], counts[1]))
                    break
                pg.wait_for_timeout(5000)
                waited += 5
            st = pg.evaluate(SETUP)
            navs_boot = pg.evaluate("() => { try { return +sessionStorage.__navs || 0; } catch (e) { return -1; } }")
            p("  PAUSED at %d fish, %d corals, %d rocks" % (st["fish"], st["corals"], st["rocks"]))
            p("  handles: bg_reef=%s, backdrop=%s, gtao=%s, wrappable=%s, fragPatchable=%s"
              % (st["bg"], st["backdrop"], st["gtao"], st["wrappable"], st["fragPatchable"]))
            p("PAGE LOADS at pause: %d" % navs_boot)
            if not (st["gtao"] and st["bg"]):
                p("ABORT: bg_reef and/or GTAOPass not found on the page - the six-state A/B is impossible")
            elif not st["fragPatchable"]:
                p("ABORT: gtao.gtaoMaterial.fragmentShader has no FRAGMENT_OUTPUT anchor - state 4 would silently "
                  "duplicate state 3 and the far-clip shelf would be blamed on the fog")
            else:
                for name, pos, look in VIEWS:
                    cam = pg.evaluate(SET_CAMERA, {"pos": pos, "look": look})
                    bands = WIDE_BANDS if name == "wide" else SURFACE_BANDS
                    p("")
                    p("=== view %s, camera %s ===" % (name, ["%.1f" % v for v in cam]))
                    fb = pg.evaluate(FISH_BOXES)
                    fish_boxes = [(f["species"], f["box"]) for f in fb["fish"]]
                    p("fish boxes (read-only, canvas %dx%d): %d of %d fleet fish on screen - %s"
                      % (fb["W"], fb["H"], len(fish_boxes), st["fish"],
                         ", ".join("%s x[%d,%d) y[%d,%d)" % (s, bx[0], bx[1], bx[2], bx[3])
                                   for s, bx in fish_boxes)))
                    reads = {}
                    for state in STATES:
                        sret = pg.evaluate(SET_STATE, state)
                        if state == FOG_STATE:
                            fog_flags.append(bool(sret.get("fogPatched")))
                        for k in range(2 if state == "0_shipped" else 1):
                            r = pg.evaluate(READ, {"bands": [list(b[1:]) for b in bands],
                                                   "shot": bool(a.shots) and k == 0})
                            reads[(state, k)] = r
                        if a.shots and reads[(state, 0)].get("png"):
                            shots.append(("GTAO-SEAM-%s-%s.png" % (name, state), reads[(state, 0)]["png"]))
                        p("  state %-26s bg_reef=%s gtao=%s prepass-wrapped=%s fogPatched=%s fogLayers=%s visIsShipped=%s; frame 1280x800, grid %dx%d"
                          % (state, sret["bg"], sret["gtao"], sret["wrapped"], sret["fogPatched"], sret.get("fogLayers"), sret.get("visIsShipped"), r["fw"], r["fh"]))
                    base = reads[("0_shipped", 0)]
                    aa = diff_stats(base["full"], reads[("0_shipped", 1)]["full"], base["fw"], base["fh"])
                    p("A/A noise floor (two reads of 0_shipped, stride-2 grid): px_gt1=%d px_gt6=%d max_abs=%.2f"
                      % (aa["px_gt1"], aa["px_gt6"], aa["max_abs"]))
                    res = diff_stats(base["full"], reads[("5_restore", 0)]["full"], base["fw"], base["fh"])
                    residuals.append(res)
                    p("whole-frame restore residual (0_shipped vs 5_restore, sheets back, pass on, stock shader, %dx%d "
                      "grid): px_gt1=%d px_gt6=%d max_abs=%.2f mean_abs=%.4f"
                      % (base["fw"], base["fh"], res["px_gt1"], res["px_gt6"], res["max_abs"], res["mean_abs"]))

                    def step(state, bi):
                        return max_row_step(band_profile(reads[(state, 0)], bi), bands[bi][2])

                    for bi, (label, x0, y0, x1, y1) in enumerate(bands):
                        ov = fish_overlap_labels((x0, y0, x1, y1), fish_boxes)
                        if ov and (FAR_CLIP_KEY in label or any(k in label for k in SEAM_LABEL_KEYS)):
                            masked.append("%s/%s" % (name, label))
                        p("band: %s  x[%d,%d) y[%d,%d)  fish_overlap=%s"
                          % (label, x0, x1, y0, y1, "NONE" if not ov else "[" + ", ".join(ov) + "]"))
                        for state in STATES:
                            ms = step(state, bi)
                            p("  %-26s worst step %6.3f luma (signed %+.3f at y%d->y%d, median %.3f), rows span "
                              "%.2f..%.2f" % (state, ms["max_abs"], ms["signed"], ms["y_from"], ms["y_to"],
                                              ms["median_abs"], ms["min_luma"], ms["max_luma"]))
                        if FAR_CLIP_KEY in label:
                            far_clip_triples.append(("%s/%s" % (name, label), step(BARE_STATE, bi)["max_abs"],
                                                      step(FOG_STATE, bi)["max_abs"], step(REF_STATE, bi)["max_abs"]))
                            p("  far-clip check: bare exclusion %.3f, fogged %.3f, reference %.3f"
                              % far_clip_triples[-1][1:])
                        elif any(k in label for k in SEAM_LABEL_KEYS):
                            seam_pairs.append(("%s/%s" % (name, label), step(FOG_STATE, bi)["max_abs"],
                                               step(REF_STATE, bi)["max_abs"]))
                            p("  seam check: fogged %.3f vs reference %.3f, |delta| %.3f (allowed %.1f)"
                              % (seam_pairs[-1][1], seam_pairs[-1][2], abs(seam_pairs[-1][1] - seam_pairs[-1][2]),
                                 SEAM_MATCH_MAX_LUMA))
                    bi_fg = band_index(bands, FG_BOX_LABEL)
                    if bi_fg is not None:
                        p("foreground coral box vs 0_shipped (row-mean luma):")
                        fg0 = band_profile(base, bi_fg)
                        deltas = {}
                        for state in STATES[1:]:
                            prof = band_profile(reads[(state, 0)], bi_fg)
                            ds = diff_stats(fg0, prof, len(fg0), 1)
                            deltas[state] = ds["mean_abs"]
                            p("  %-26s mean |d| %6.3f  max |d| %6.3f luma" % (state, ds["mean_abs"], ds["max_abs"]))
                        fg42 = diff_stats(band_profile(reads[(FOG_STATE, 0)], bi_fg),
                                          band_profile(reads[(REF_STATE, 0)], bi_fg), len(fg0), 1)
                        p("  fogged state vs GTAO off, same box: mean |d| %.3f  max |d| %.3f luma (floor for living "
                          "AO: %.1f)" % (fg42["mean_abs"], fg42["max_abs"], FG_AO_ACTIVE_MIN_LUMA))
                        fg_ao = (deltas[FOG_STATE], deltas[REF_STATE])
                p("")
                p("fish-masked seam/far-clip bands (a fish in the box can hide or fake a step): %s"
                  % ("none" if not masked else ", ".join(masked)))
                fog_ok = bool(fog_flags) and all(fog_flags)
                p("VERDICT (both views, %d seam bands + %d far-clip bands): %s"
                  % (len(seam_pairs), len(far_clip_triples), verdict_from_states(seam_pairs, far_clip_triples, fg_ao)))
        except Exception as exc:                       # noqa: BLE001 - the events below are the finding
            p("RUN ABORTED: %s: %s" % (type(exc).__name__, str(exc)[:200]))
        finally:
            try:
                navs_close = pg.evaluate("() => { try { return +sessionStorage.__navs || 0; } catch (e) { return -1; } }")
            except Exception:
                navs_close = -1
            b.close()
        p("PAGE LOADS at close: %d (browser opens with the first load). %s"
          % (navs_close, "CLEAN: one load; this run measured a single page, no live reload mid-run"
             if navs_close == 1 else "INTERRUPTED: %d loads - the live-reload bus ate this page mid-run and every "
             "number above is void" % navs_close))
        p("page events: %s" % ("none (no navigation, no page error)" if not events
                                else "%d, first: %s" % (len(events), events[0])))
        clean_rest = all(r["px_gt1"] == 0 for r in residuals) and bool(residuals)
        fog_ok = bool(fog_flags) and all(fog_flags)
        code = 0 if (navs_close == 1 and clean_rest and fog_ok) else 1
        p("exit criteria: navs_close==1 %s, restore residual px_gt1==0 in every view %s, state 4 fog patch applied "
          "every time %s -> exit %d" % (navs_close == 1, clean_rest, fog_ok, code))
    for fname, data_url in shots:
        os.makedirs(a.shots, exist_ok=True)
        with open(os.path.join(a.shots, fname), "wb") as fh:
            fh.write(base64.b64decode(data_url.split(",", 1)[1]))
        p("shot (written after the browser closed): %s" % os.path.join(a.shots, fname))
    p("record: %s" % (a.record or "none (no --record given, nothing on disk)"))
    publish()
    if a.record:
        print("record published: %s" % a.record)
    return code


if __name__ == "__main__":
    sys.exit(main())
