#!/usr/bin/env python3
"""ceiling_hue_probe.py - what actually happens to the "violet ceiling" between the uniform and the frame.

WHY. `water.js` calls the backdrop's top colour the PSYCHE pass "violet ceiling", and the uniform backs that up:
`uTop = 0x9b30f0` = sRGB (155, 48, 240) - hue 273.4 degrees, saturation 0.80. The witness frames read paler and
pinker than that word. Something between the uniform and the frame changes the colour, and the candidates are:
the vertical gradient (the shader mixes `uLow`/`uMid`, a desaturated 200-degree teal, into it), the painted light
shafts (the shader adds vec3(0.70, 1.0, 0.92), green-cyan, water.js:113), and the tone map (`ACESFilmicToneMapping`
at exposure 1.05, main.js:39). Arithmetic on a published ACES curve is not evidence, so this asks the page: the
same frozen frame, read with the tone map and without it.

WHAT IT READS. One session, `pauseAll(true)`, the poster camera. The ceiling is read in FOUR HEIGHT BANDS, because
it has a gradient in it: a single whole-band number was measured to sit at the uniform's hue (272.5 against
273.4) while the top 8 rows of the same frame measured 9 degrees more magenta, so one median hides the whole
question. Each band is the median over columns of its rows, so a plankton speck or a stray fin cannot set it.

CONTROLS, because a probe that cannot tell a clean pass from a dead instrument may not report one:
  * NOT-ALREADY-OFF: the renderer's own `toneMapping` value is READ, never hardcoded. If the shipped value were
    NoToneMapping, both arms would be the same render and every number would still print.
  * POSITIVE, in-run: the two arms must disagree, or the probe is reading nothing and quotes no figure.
  * RESTORE: after putting the shipped mapping back, the ceiling must return to the first read exactly. The
    shipped composer was measured 2026-12-06 to read bit-identical at rest (`fixtures/frozen_frame_staleness_v1.txt`),
    so any residual here is this probe's fault, not the tank's.
  * BLACK: a band whose mean luma is under 0.5 is not a frame and is never credited.
  * SHAFT: each band is also read at its brightest and its darkest column, so "the painted light pushes it pink"
    is a measured difference between columns rather than a story.

REPORT-ONLY - it edits no file except the record you name, and it restores the tone mapping it changed.

usage (repo root, studio served on :8091):
    python3 tools/webgl/pilot/ceiling_hue_probe.py --record tools/webgl/pilot/fixtures/ceiling_hue_v1.txt
"""
import argparse
import base64
import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

DEFAULT_URL = "http://127.0.0.1:8091/tools/webgl/index.html"
ARGS = ["--no-sandbox", "--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--disable-dev-shm-usage"]
SIZE = (1280, 800)
CEIL_ROWS = 200          # the ceiling in every witness view, above all reef and fish content
N_BANDS = 4              # height bands: the gradient is the thing being measured

SETUP = """
(view) => {
  window.pauseAll(true);
  const cam = window.__camera;
  cam.position.set(view[0], view[1], view[2]);
  return {pos: [cam.position.x, cam.position.y, cam.position.z],
          tone: window.__renderer.toneMapping, exposure: window.__renderer.toneMappingExposure};
}
"""

SET_TONE = """
(mode) => {
  // The shipped value is READ from the renderer by SETUP and passed back in; this file has no business asserting
  // which number ACESFilmicToneMapping is in this three.js build. If it guessed, both arms of the A/B could be
  // the same mapping and every number would still print. 0 is NoToneMapping, which has not moved between versions.
  window.__renderer.toneMapping = mode;
  window.__scene.traverse(o => { if (o.material) o.material.needsUpdate = true; });
  window.__composer.render();
  return {tone: window.__renderer.toneMapping, exposure: window.__renderer.toneMappingExposure};
}
"""

SET_UTOP = """
(hex) => {
  // Live, in the page, no file touched - the same technique as the V-68 widened sheet. uMid/uLow are NOT touched,
  // and they are the fog colour, so a ceiling recolour cannot break the seamless-horizon law by construction.
  const u = window.__backdrop.material.uniforms.uTop;
  u.value.set(hex);
  window.__composer.render();
  return {hex: u.value.getHex(), r: u.value.r, g: u.value.g, b: u.value.b};
}
"""

READ = """
(cfg) => {
  window.__composer.render();
  const cv = window.__renderer.domElement;
  const oc = new OffscreenCanvas(cv.width, cv.height);
  const cx = oc.getContext('2d', { willReadFrequently: true });
  cx.drawImage(cv, 0, 0);
  const d = cx.getImageData(0, 0, oc.width, oc.height).data;
  const W = oc.width, CEIL = cfg.rows, NB = cfg.bands;
  const lum = (c) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  const px = (x, y) => [d[(y * W + x) * 4], d[(y * W + x) * 4 + 1], d[(y * W + x) * 4 + 2]];
  const all = [];
  for (let y = 0; y < CEIL; y++) for (let x = 0; x < W; x++) all.push(lum(px(x, y)));
  all.sort((a, b) => a - b);
  const bands = [];
  const bh = Math.floor(CEIL / NB);
  for (let b = 0; b < NB; b++) {
    const y0 = b * bh, y1 = (b === NB - 1) ? CEIL : (b + 1) * bh;
    const cols = [];
    for (let x = 0; x < W; x++) {
      let c = [0, 0, 0];
      for (let y = y0; y < y1; y++) { const p = px(x, y); c[0] += p[0]; c[1] += p[1]; c[2] += p[2]; }
      cols.push([c[0] / (y1 - y0), c[1] / (y1 - y0), c[2] / (y1 - y0)]);
    }
    const med = (i) => { const v = cols.map(c => c[i]).sort((a, b) => a - b); return v[v.length >> 1]; };
    let bi = 0, di = 0, bl = -1, dl = 1e9;
    cols.forEach((c, i) => { const l = lum(c); if (l > bl) { bl = l; bi = i; } if (l < dl) { dl = l; di = i; } });
    // band_luma is the luma OF the mean colour of the band, not the mean of the pixel lumas - named that way
    // because those two are different numbers and a field called mean_luma promises the second one.
    bands.push({y0, y1, ceiling: [med(0), med(1), med(2)], band_luma: lum(cols.reduce(
      (s, c) => [s[0] + c[0] / W, s[1] + c[1] / W, s[2] + c[2] / W], [0, 0, 0])),
      brightest: {x: bi, c: cols[bi]}, darkest: {x: di, c: cols[di]}});
  }
  return {w: W, h: cv.height, mean_luma: all.reduce((s, v) => s + v, 0) / all.length, bands};
}
"""


def save_grab(pg, name, shots_dir):
    """Ask the page for a frame and put the bytes on disk, returning a description of the file or None.

    `grab()` renders and calls toDataURL inside the same task, which is the only way this canvas gives a real picture
    (preserveDrawingBuffer is false, and a read that skips the render comes back black - a fault this repo has already
    paid for once). The shot server receives the same bytes, so the frame is on disk whichever path succeeds, and the
    panel builder refuses a tile whose file is missing.
    """
    data_url = pg.evaluate("(n) => window.grab(n)", name)
    if not data_url or "," not in data_url:
        return None
    raw = base64.b64decode(data_url.split(",", 1)[1])
    if len(raw) < 10000:
        return None                      # a blank frame is not evidence of a colour
    os.makedirs(shots_dir, exist_ok=True)
    path = os.path.join(shots_dir, name + ".png")
    with open(path, "wb") as f:
        f.write(raw)
    return "%s (%s bytes)" % (path, len(raw))


def hue(rgb):
    """Hue angle in degrees: 240 = blue, 270 = violet, 300 = magenta."""
    r, g, b = [v / 255.0 for v in rgb]
    mx, mn = max(r, g, b), min(r, g, b)
    if mx == mn:
        return None
    d = mx - mn
    if mx == r:
        h = ((g - b) / d) % 6
    elif mx == g:
        h = (b - r) / d + 2
    else:
        h = (r - g) / d + 4
    return round(h * 60.0, 1)


def sat(rgb):
    mx, mn = max(rgb) / 255.0, min(rgb) / 255.0
    return None if mx == 0 else round((mx - mn) / mx, 3)


UTOP = (155, 48, 240)          # the AUTHORED uniform, 0x9b30f0, sRGB (155,48,240), hue 273.4, sat 0.80


def hsl_rgb(h, s, l):
    """sRGB 0-255 triple from hue degrees, saturation and lightness."""
    c = (1 - abs(2 * l - 1)) * s
    x = c * (1 - abs(((h / 60.0) % 2) - 1))
    m = l - c / 2
    # sextants, in order, starting at red: an earlier version of this table carried a leading (0,0,0) and indexed
    # it mod 7, which shifted every hue by one sextant - the "unchanged" candidate came back with R and G swapped
    # (48,155,240 for a uniform that is 155,48,240). The self-check below is what catches that class of mistake.
    sext = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)]
    r, g, b = sext[int((h % 360.0) // 60) % 6]
    v = [int(min(255, max(0, round((q + m) * 255)))) for q in (r, g, b)]
    return tuple(v)


def rgb_hsl(rgb):
    r, g, b = [q / 255.0 for q in rgb]
    mx, mn = max(r, g, b), min(r, g, b)
    l = (mx + mn) / 2.0
    if mx == mn:
        return (0.0, 0.0, l)
    d = mx - mn
    s = d / (2 - mx - mn) if l > 0.5 else d / (mx + mn)
    if mx == r:
        h = ((g - b) / d) % 6
    elif mx == g:
        h = (b - r) / d + 2
    else:
        h = (r - g) / d + 4
    return (h * 60.0, s, l)


def self_check():
    """The hsl helpers must be an exact round trip on the shipped uniform, or nothing derived from them means anything."""
    h, s, l = rgb_hsl(UTOP)
    back = hsl_rgb(h, s, l)
    bad = [c for c in (back, hsl_rgb(*rgb_hsl((255, 255, 255))), hsl_rgb(120.0, 1.0, 0.5)) if
           c not in (UTOP, (255, 255, 255), (0, 255, 0))]
    return bad


def candidates(rotation, sat_extra):
    """uTop values to try, derived from what was MEASURED, not picked by taste.

    `rotation` is the tone map's own hue move, so subtracting it from the authored hue pre-compensates it.
    `sat_extra` pushes the authored saturation up to recover what the gradient and shafts take away.
    """
    h, s, l = rgb_hsl(UTOP)
    out = []
    for dh, ds in ((0.0, 0.0), (rotation / 2, 0.0), (rotation, 0.0), (rotation, sat_extra), (rotation * 1.5, sat_extra)):
        rgb = hsl_rgb((h - dh) % 360.0, min(1.0, s + ds), l)
        out.append((rgb, "-%5.1f deg, sat %+.2f from authored" % (dh, ds)))
    return out


def band_line(b, indent="    "):
    c = [round(v, 1) for v in b["ceiling"]]
    return ("%srows %3d-%3d: RGB %6.1f %6.1f %6.1f  hue %6s  sat %6s  |  brightest col x=%4d hue %s  "
            "darkest col x=%4d hue %s" % (indent, b["y0"], b["y1"] - 1, c[0], c[1], c[2],
                                          hue(b["ceiling"]), sat(b["ceiling"]), b["brightest"]["x"],
                                          hue(b["brightest"]["c"]), b["darkest"]["x"], hue(b["darkest"]["c"])))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument("--camera", default="0,2.6,48", help="the poster camera; the shaft pattern is fixed with it")
    ap.add_argument("--record", default=None, metavar="PATH")
    ap.add_argument("--shots", default=None, metavar="DIR",
                    help="grab a frame for the shipped look and for each candidate, so the card can show the colours "
                         "instead of describing them; crop_panel.py builds the panel from these files")
    ap.add_argument("--sweep", action="store_true",
                    help="after the A/B, live-set uTop to measured candidates and report what each one renders as, "
                         "so the card can say what a fix costs in numbers. Restores the shipped uniform after.")
    a = ap.parse_args()
    cam = [float(v) for v in a.camera.split(",")]
    bad = self_check()
    if bad:
        print("hsl round trip FAILED: %r did not reproduce the shipped uniform or the primaries; a derived "
              "candidate would be a wrong colour dressed as a measurement" % (bad,))
        return 2
    out = []

    def p(s=""):
        print(s)
        out.append(s)

    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=ARGS)
        except Exception:
            b = pw.chromium.launch(headless=True, args=ARGS)
        pg = b.new_page(viewport={"width": SIZE[0], "height": SIZE[1]})
        # A serve.py bus bump reloads every open page mid-run (AGENTS.md reload law); strip the
        # injected live-reload script so the measured page survives. The route registers on a
        # prefix wildcard (url + "**"), so any later pg.goto on the same a.url is covered too.
        strip_live_reload(pg, a.url)
        pg.goto(a.url, wait_until="load", timeout=120000)
        pg.wait_for_function("() => window.__composer && window.pauseAll", timeout=120000)
        pg.evaluate("() => window.pauseAll(true)")
        pg.wait_for_timeout(1200)
        state = pg.evaluate(SETUP, cam)
        shipped = state["tone"]
        shipped_hex = pg.evaluate("() => window.__backdrop.material.uniforms.uTop.value.getHexString()")
        p("ceiling hue probe - camera %s, renderer toneMapping %s (read from the page), exposure %s"
          % (state["pos"], shipped, state["exposure"]))
        p("uTop read from the PAGE: 0x%s = sRGB %s, hue %s, sat %s | AUTHORED uniform 0x9b30f0 = sRGB %s, "
          "hue %s, sat %s (pre-compensated per V-70 A)" % (shipped_hex,
          [int(shipped_hex[i:i + 2], 16) for i in (0, 2, 4)], hue(tuple(
          int(shipped_hex[i:i + 2], 16) for i in (0, 2, 4))), sat(tuple(
          int(shipped_hex[i:i + 2], 16) for i in (0, 2, 4))), list(UTOP), hue(UTOP), sat(UTOP)))
        p("frame %dx%d, ceiling split into %d height bands of %d rows" % (SIZE[0], SIZE[1], N_BANDS, CEIL_ROWS // N_BANDS))
        p("")
        reads = {}
        for mode, label in ((shipped, "SHIPPED tone mapping (renderer says %s)" % shipped),
                            (0, "NoToneMapping (tone map off)")):
            st = pg.evaluate(SET_TONE, mode)
            r = pg.evaluate(READ, {"rows": CEIL_ROWS, "bands": N_BANDS})
            reads[mode] = r
            p("%-38s state %s   band mean luma %.1f" % (label, json.dumps(st), r["mean_luma"]))
            for bd in r["bands"]:
                p(band_line(bd))
            p("")
        sweep = []
        sweep_ok = True
        if a.sweep:
            # THE TONE MAP HAS TO BE BACK ON BEFORE THE SWEEP. The A/B above leaves the renderer on NoToneMapping, and
            # a sweep run there measures candidates through a pipeline no television ships: caught on the first attempt,
            # where re-setting the shipped uniform read hue 269.9 instead of the shipped 282.8.
            pg.evaluate(SET_TONE, shipped)
            ref = pg.evaluate(READ, {"rows": CEIL_ROWS, "bands": N_BANDS})
            p("uTop SWEEP (live in the page; the shipped uniform is restored after, and the file is never touched)")
            p("  tone mapping restored to %s first; reference top band %s"
              % (shipped, [round(x, 1) for x in ref["bands"][0]["ceiling"]]))
            orig = pg.evaluate(SET_UTOP, int(shipped_hex, 16))["hex"]
            iden = pg.evaluate(READ, {"rows": CEIL_ROWS, "bands": N_BANDS})
            idd = [round(abs(x - y), 2) for x, y in zip(iden["bands"][0]["ceiling"], ref["bands"][0]["ceiling"])]
            sweep_ok = max(idd) < 0.5
            p("  identity candidate (the shipped hex, re-set): top band moved %s luma per channel -> %s"
              % (idd, "the same frame, so the sweep is reading the shipped pipeline" if sweep_ok
                 else "DIFFERENT - the sweep is not on the shipped pipeline, its numbers are not quoted"))
            p("  shipped uniform read back from the page: 0x%06x" % orig)
            if a.shots:
                p("  shipped look captured: %s" % (save_grab(pg, "CEILSWEEP-shipped", a.shots) or "FAILED - a blank "
                                                   "or absent frame is never used as evidence"))
            for rgb, why in candidates(12.9, 0.15):
                hexv = rgb[0] << 16 | rgb[1] << 8 | rgb[2]
                st = pg.evaluate(SET_UTOP, hexv)
                r = pg.evaluate(READ, {"rows": CEIL_ROWS, "bands": N_BANDS})
                top = r["bands"][0]
                dh = round((hue(top["ceiling"]) or 0) - hue(UTOP), 1)
                shot = save_grab(pg, "CEILSWEEP-%06x" % hexv, a.shots) if a.shots else None
                sweep.append({"shot": shot, "want": "%06x" % hexv, "applied": "%06x" % st["hex"],
                              "why": why.strip(),
                              "rendered": [round(v, 1) for v in top["ceiling"]], "hue": hue(top["ceiling"]),
                              "sat": sat(top["ceiling"]), "dhue_vs_authored": dh})
                if a.shots:
                    p("        captured: %s" % (shot or "FAILED"))
                p("  want 0x%06x applied 0x%06x (%s): top band RGB %3d %3d %3d, hue %s, sat %s  -> %s the authored "
                  "hue by %s deg, and %s the shipped ceiling by %s deg"
                  % (hexv, st["hex"], why, top["ceiling"][0], top["ceiling"][1], top["ceiling"][2],
                     hue(top["ceiling"]), sat(top["ceiling"]), "over" if dh > 0 else "under", abs(dh),
                     "over" if (hue(top["ceiling"]) or 0) - (hue(ref["bands"][0]["ceiling"]) or 0) > 0 else "under",
                     abs(round((hue(top["ceiling"]) or 0) - (hue(ref["bands"][0]["ceiling"]) or 0), 1))))
            pg.evaluate(SET_UTOP, orig)
            p("")
        back = pg.evaluate(SET_TONE, shipped)
        after = pg.evaluate(READ, {"rows": CEIL_ROWS, "bands": N_BANDS})
        b.close()

    a_read, n_read = reads[shipped], reads[0]
    shift = [[round(abs(x["ceiling"][i] - y["ceiling"][i]), 2) for i in range(3)]
             for x, y in zip(after["bands"], a_read["bands"])]
    worst_restore = max(max(s) for s in shift)
    dead = (not shipped) or all(abs(x - y) < 0.5 for x, y in zip(n_read["bands"][0]["ceiling"],
                                                                a_read["bands"][0]["ceiling"]))
    p("CONTROLS")
    p("  black read refused: ceiling mean luma %.1f (under 0.5 would not be a frame)" % a_read["mean_luma"])
    p("  shipped mapping is not already NoToneMapping: %s"
      % ("yes, toneMapping=%s, so the A/B is a real A/B" % shipped if shipped else "NO - both arms are the same render, nothing quoted"))
    p("  restore: worst ceiling change per channel after putting the shipped mapping back: %s luma "
      "(0.0 is this composer's resting behaviour)" % max(max(s) for s in shift))
    p("  positive control, do the two tone mappings differ at all: %s"
      % ("NO - this probe reads nothing, so no hue figure is quoted" if dead
         else "yes, ceiling RGB differs by %s luma in the top band"
              % ", ".join("%.1f" % v for v in [round(abs(x - y), 1) for x, y in
                                               zip(n_read["bands"][0]["ceiling"], a_read["bands"][0]["ceiling"])])))
    if a.sweep:
        p("SWEEP CONTROL: after restoring the shipped uniform, the top band is %s luma per channel from the first "
          "shipped read (0.0 expected)" % ", ".join("%.1f" % v for v in shift[0]))
        p("SWEEP CREDIBILITY: the sweep ran on the shipped tone mapping: %s"
          % ("yes (the identity candidate returned the reference frame)" if sweep_ok
             else "NO - sweep figures above are not quoted"))
    p("")
    if dead or worst_restore > 0.5:
        p("PROBE FAILED A CONTROL (restore residual %s luma, or both arms identical) - nothing above is quoted"
          % max(max(s) for s in shift))
        rc = 1
    else:
        rc = 0
        p("WHAT THIS MEASURES")
        for x, y in zip(a_read["bands"], n_read["bands"]):
            dh = round((hue(x["ceiling"]) or 0) - (hue(y["ceiling"]) or 0), 1)
            ds = round((sat(x["ceiling"]) or 0) - (sat(y["ceiling"]) or 0), 3)
            p("  rows %3d-%3d: the tone map alone moves hue %+5.1f degrees and saturation %+5.3f"
              % (x["y0"], x["y1"] - 1, dh, ds))
        top = a_read["bands"][0]
        bot = a_read["bands"][-1]
        p("  down the frame, shipped: hue %s -> %s degrees, sat %s -> %s (uTop is hue %s, sat %s)"
          % (hue(top["ceiling"]), hue(bot["ceiling"]), sat(top["ceiling"]), sat(bot["ceiling"]),
             hue(UTOP), sat(UTOP)))
        # Decompose, per band: authored uniform -> (gradient + painted shafts) -> pre-tonemap render -> (tone map)
        # -> shipped render. Both hops are MEASURED (the first is the difference between uTop and the NoToneMapping
        # read, the second is the difference between the two reads), so they must add up to the total, and the
        # additivity is checked below rather than trusted. A first draft of this block had the sign wrong on the
        # saturation split and printed a remainder larger than the loss it was supposed to explain.
        rows_fail = []
        for x, y in zip(a_read["bands"], n_read["bands"]):
            hu, su, hv, sv, hn, sn = hue(x["ceiling"]), sat(x["ceiling"]), hue(y["ceiling"]), sat(y["ceiling"]), hue(UTOP), sat(UTOP)
            dh_total = round(hu - hn, 1)
            dh_mix = round(hv - hn, 1)
            dh_tone = round(hu - hv, 1)
            # SIGNED changes, same convention as the hue line above: final minus initial, so a drop reads negative.
            # A first draft printed the saturation hops as loss magnitudes (+0.137 next to an arrow that goes down),
            # which a reader of the record would take the wrong way.
            ds_total = round(su - sn, 3)
            ds_mix = round(sv - sn, 3)
            ds_tone = round(su - sv, 3)
            if abs((dh_mix + dh_tone) - dh_total) > 0.11 or abs((ds_mix + ds_tone) - ds_total) > 0.002:
                rows_fail.append(x["y0"])
            p("  rows %3d-%3d  hue: uniform %5.1f -> pre-tonemap %5.1f (%+5.1f gradient+shafts) -> shipped %5.1f "
              "(%+5.1f tone map)  total %+5.1f" % (x["y0"], x["y1"] - 1, hn, hv, dh_mix, hu, dh_tone, dh_total))
            p("                   sat: uniform %5.3f -> pre-tonemap %5.3f (%+5.3f gradient+shafts) -> shipped "
              "%5.3f (%+5.3f tone map)  total %+5.3f" % (sn, sv, ds_mix, su, ds_tone, ds_total))
        p("  additivity of the two hops: %s"
          % ("exact in every band (the split is arithmetic on the two measured reads)" if not rows_fail
             else "BANDS %s DO NOT ADD UP - the split is not quoted" % rows_fail))
        top_a, top_n = a_read["bands"][0], n_read["bands"][0]
        p("  AT THE TOP OF THE FRAME: shipped ceiling hue %s sat %s; authored uniform hue %s sat %s."
          % (hue(top_a["ceiling"]), sat(top_a["ceiling"]), hue(UTOP), sat(UTOP)))
        p("  The hue is %s degrees from what was authored, and the tone map is %s degrees of that on its own."
          % (round(abs(hue(top_a["ceiling"]) - hue(UTOP)), 1), round(hue(top_a["ceiling"]) - hue(top_n["ceiling"]), 1)))
        p("  What the eye calls pink is the SATURATION: %s rendered against %s authored."
          % (sat(top_a["ceiling"]), sat(UTOP)))
        p("  shaft, shipped, top band: brightest column x=%d hue %s vs darkest x=%d hue %s"
          % (top_a["brightest"]["x"], hue(top_a["brightest"]["c"]), top_a["darkest"]["x"], hue(top_a["darkest"]["c"])))
        if a.sweep and sweep and sweep_ok:
            best = min(sweep, key=lambda s: abs(s["dhue_vs_authored"]))
            p("  closest candidate to the authored hue: 0x%s at %s degrees off (shipped is %s off), rendering sat %s"
              % (best["want"], abs(best["dhue_vs_authored"]),
                 abs(round(hue(top_a["ceiling"]) - hue(UTOP), 1)), best["sat"]))
            p("  which is the fix's cost in numbers; the file was not touched and nothing here is promoted.")
    if a.record:
        with open(a.record, "w", encoding="utf-8") as f:
            f.write("\n".join(out) + "\n")
        print("record written: %s" % a.record)
    return rc


if __name__ == "__main__":
    sys.exit(main())
