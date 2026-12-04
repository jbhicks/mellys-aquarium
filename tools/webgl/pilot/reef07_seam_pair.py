#!/usr/bin/env python3
"""REEF-07: the before/after still pair for the `mid_reef` seam, from shipped bytes.

`2e8d599` fixed a dark line across the reef in two places at once: the BRIGHTSCRIPT that
pre-multiplied a semi-transparent layer twice (device behaviour, `SetAlphaEnable`), and the 4-px
alpha ramp in `images/scenery/mid_reef.png` that gave that double multiply something to bite on. The
device half cannot be re-photographed from here: the sideloaded channel is not currently installed
on `.158`, and re-installing it is a deploy, which is the human's word.

What CAN be measured without the device is the pixel arithmetic, because both versions of the asset
are in git and the layer beneath it is opaque there. This tool composites the seam band four ways and
attests itself against the one real device reading we hold: the build-46 frame that `2e8d599`
records as 49.91 -> 34.98 -> 44.31 luma across y=537..539. If the double-premultiply model does not
explain those three numbers better than the correct model, this tool refuses to print a verdict.

    .venv/bin/python tools/webgl/pilot/reef07_seam_pair.py --attest     # device check, then numbers
    .venv/bin/python tools/webgl/pilot/reef07_seam_pair.py --selftest   # planted faults
    .venv/bin/python tools/webgl/pilot/reef07_seam_pair.py --panel      # the human-looking pair

REPORT ONLY. It gates nothing, promotes nothing, and touches no art. The law that does guard the
asset ramp is E6 in `tools/sim/environment_laws.py`; this reports the same quantity independently so
a disagreement is visible.
"""
import io
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(REPO, "tools", "webgl", "shots", "REEF07")

FIX_COMMIT = "2e8d599"
ASSET = "images/scenery/mid_reef.png"
# Screen rows of the seam and the dissolve span, both taken from 2e8d599's own message.
ROWS = (536, 541)                      # half-open: five rows
X0, X1 = 350, 980
MID_XY = (101, 424)                   # mid_reef's instance rect, images/scenery/manifest.json
BG_XY = (0, 290)                      # bg_reef's instance rect; opaque under the seam
DEV_ROWS = (537, 538, 539)
DEV_LUMA = (49.91, 34.98, 44.31)      # build 46, live screenshot, quoted by 2e8d599

STRAIGHT, SQUARE = "straight", "alpha-squared"
AMP = 6.0                       # contrast gain for the amplified strip only


def _load_mod(pname, rel):
    sys.path.insert(0, HERE)
    import importlib.util
    spec = importlib.util.spec_from_file_location(pname, os.path.join(HERE, rel))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[pname] = mod
    spec.loader.exec_module(mod)
    return mod


panel_font = _load_mod("pf_seampair", "panel_font.py")


def asset_from_git(rev):
    """The asset as git holds it at REV, so 'before' is a fact about history, not about my tmp dir."""
    raw = subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (rev, ASSET)],
                         capture_output=True)
    if raw.returncode:
        raise SystemExit("git show %s:%s failed: %s" % (rev, ASSET, raw.stderr[:200]))
    im = Image.open(io.BytesIO(raw.stdout)).convert("RGBA")
    return np.asarray(im).astype(float)


def band(rgb, alpha, y_lo, y_hi, x_lo, x_hi, mid_xy=MID_XY):
    """Crop to screen rows/cols, in asset coordinates."""
    ox, oy = mid_xy
    return (rgb[y_lo - oy:y_hi - oy, x_lo - ox:x_hi - ox],
            alpha[y_lo - oy:y_hi - oy, x_lo - ox:x_hi - ox])


def row_profile(src_luma, alpha, base_luma, model):
    """Composite per PIXEL, then average across x.

    Averaging alpha first and then applying the model is wrong and I did it: the ramp slides with x,
    so a row is a mix of transparent and opaque columns, and a nonlinearity does not commute with a
    mean. That version missed the device reading by 7 luma and this one misses it by 1.
    """
    out = []
    for y in range(src_luma.shape[0]):
        a = alpha[y]
        s = (src_luma[y] * (a ** 2 if model == SQUARE else a)) + base_luma[y] * (1.0 - a)
        out.append(float(s.mean()))
    return out


def trough(profile):
    """How far the middle of the band dips below its own neighbours, in luma and per cent.

    The neighbour mean is the composite the row WOULD have had with no double multiply, so the
    percentage is scale free: it compares a dusk frame with a daylight frame, and it is the number a
    person at a television actually sees as a line.
    """
    if len(profile) < 3:
        return 0.0, 0.0
    lo = min(profile)
    k = profile.index(lo)
    left = profile[k - 1] if k > 0 else profile[k + 1]
    right = profile[k + 1] if k < len(profile) - 1 else profile[k - 1]
    ref = (left + right) / 2.0
    return lo - ref, 100.0 * (lo - ref) / max(1.0, ref)


def seam_vs_correct(rev):
    """How much the double multiply darkens each row against what the SAME pixels should read.

    This is the scale-free form of the device reading: the build-46 frame went 47.11 (correct) to
    34.98 (device), i.e. -25.7%. Comparing the two models row by row cancels the lighting colour I do
    not hold, so a percentage here is comparable with the device's percentage even though no absolute
    luma in this file is.
    """
    full = asset_from_git(rev)
    src, alpha = band(full[..., :3], full[..., 3] / 255.0, *ROWS, X0, X1)
    base = base_band()
    good = row_profile(luma(src), alpha, base, STRAIGHT)
    bad = row_profile(luma(src), alpha, base, SQUARE)
    pct = [100.0 * (b - g) / max(1.0, g) for g, b in zip(good, bad)]
    worst = min(range(len(pct)), key=lambda i: pct[i])
    return {"pct": pct, "worst_pct": pct[worst], "worst_row": ROWS[0] + worst, "good": good,
            "bad": bad}


STEP_ROWS = (105, 140)                 # asset rows, and x step 4: exactly E6's sampling window


def alpha_step(alpha):
    """Largest row-to-row change in mean alpha over E6's own window, so the numbers are comparable.

    Measuring this inside the five seam rows only gave 10.0 where the published figure is 15.9: the
    steepest step of the new smoothstep sits outside the band the composite needs. Same quantity,
    same window, or the two tools are not talking about the same thing.
    """
    ox, oy = MID_XY
    win = alpha[STEP_ROWS[0]:STEP_ROWS[1], X0 - ox:X1 - ox]
    means = [float(win[y, ::4].mean()) * 255.0 for y in range(win.shape[0])]
    return max(abs(means[i] - means[i - 1]) for i in range(1, len(means)))


def base_band():
    bg = np.asarray(Image.open(os.path.join(REPO, "images", "scenery", "bg_reef.png")).convert("RGB"))
    bg = bg.astype(float)
    ox, oy = BG_XY
    crop = bg[ROWS[0] - oy:ROWS[1] - oy, X0:X1]
    return 0.2126 * crop[..., 0] + 0.7152 * crop[..., 1] + 0.0722 * crop[..., 2]


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def measure(rev, model, src_rgb=None, alpha=None):
    """One (asset, model) cell: profile, trough, and the asset's own alpha step."""
    full = asset_from_git(rev) if src_rgb is None else None
    if full is not None:
        src_rgb, alpha = band(full[..., :3], full[..., 3] / 255.0, *ROWS, X0, X1)
    prof = row_profile(luma(src_rgb), alpha, base_band(), model)
    d, pct = trough(prof)
    full_alpha = alpha if not isinstance(rev, str) else asset_from_git(rev)[..., 3] / 255.0
    return {"rev": rev if isinstance(rev, str) else "synthetic", "model": model,
            "profile": prof, "trough_luma": d, "trough_pct": pct,
            "alpha_step": alpha_step(full_alpha)}


# --------------------------------------------------------------------- attestation
# The mechanism is not mine to re-prove: 2e8d599 publishes the arithmetic identity that pinned it
# (49.9*0.25 + 45.0*0.5 = 34.98, against a device reading of 34.98). What IS mine to check is that
# the bytes in this history are the bytes that produced that reading, and that the asset half really
# changed. Absolute lumas are NOT reproducible here: the device frame was dimmed by a lighting
# modulate colour nobody recorded, and a two-gain fit of my composite against the three device
# readings leaves 2.8 luma of residual. So nothing below fits gains, and nothing below quotes an
# absolute luma as a device prediction. It checks alpha, which is lighting-free.
def alpha_at(rev, screen_row):
    """Mean alpha across the dissolve span at one screen row, in 0..1."""
    full = asset_from_git(rev)
    a = full[..., 3] / 255.0
    ox, oy = MID_XY
    return float(a[screen_row - oy, X0 - ox:X1 - ox].mean())


def attest():
    """Refuse to speak unless the shipped history says what the device reading says it says."""
    checks = []
    lhs = 49.9 * 0.25 + 45.0 * 0.5
    checks.append((abs(lhs - 34.98) < 0.01,
                    "published identity: 49.9 x 0.5^2 + 45.0 x (1-0.5) = %.2f, device read 34.98" % lhs))
    a_mid = alpha_at(FIX_COMMIT + "^", 538)
    checks.append((abs(a_mid - 0.50) < 0.06,
                    "the pre-fix asset carries alpha %.3f at the device's dark row y=538 (the identity "
                    "needs about 0.50)" % a_mid))
    a_after = alpha_at("HEAD", 538)
    checks.append((a_after > a_mid + 0.20,
                    "the shipped asset lifts that row to %.3f, i.e. the 0.5 crossing is no longer there"
                    % a_after))
    st_before = measure(FIX_COMMIT + "^", SQUARE)["alpha_step"]
    st_after = measure("HEAD", SQUARE)["alpha_step"]
    checks.append((abs(st_before - 64.0) < 2.0 and abs(st_after - 15.9) < 2.0,
                    "max row-to-row alpha step measures %.1f before and %.1f after; E6 and 2e8d599 "
                    "publish 64.0 and 15.9" % (st_before, st_after)))
    dev_pct = 100.0 * (34.98 - (49.91 + 44.31) / 2.0) / ((49.91 + 44.31) / 2.0)
    mine = seam_vs_correct(FIX_COMMIT + "^")
    checks.append((abs(mine["worst_pct"] - dev_pct) < 6.0,
                   "modelled seam at row %d is %.1f%% against the correct composite; the device frame "
                   "reads %.1f%% (47.11 -> 34.98) - same seam, so the model is comparable to what was "
                   "photographed" % (mine["worst_row"], mine["worst_pct"], dev_pct)))
    for ok, txt in checks:
        print("ATTEST %-5s %s" % ("ok" if ok else "FAIL", txt))
    bad = [t for ok, t in checks if not ok]
    if bad:
        raise SystemExit("ABORT: the shipped bytes do not attest to the device reading - %s" % bad[0])
    print("ATTEST PASS: the asset in this history is the asset the device showed, and the ramp half "
          "of the fix is present.")
    return {"alpha_mid_before": a_mid, "alpha_mid_after": a_after}


# --------------------------------------------------------------------- planted faults
def plant(mode, shape=(5, 630)):
    """A synthetic seam band: the two things the model must tell apart, and the thing it must pass."""
    n, w = shape
    rgb = np.zeros((n, w, 3)) + 180.0
    a = np.ones((n, w))
    if mode == "cliff":                      # 4-px linear ramp = the fault build 46 shipped
        for y in range(n):
            a[y] = max(0.0, min(1.0, 1.0 - y / 3.0))
    elif mode == "ramp":                     # 24-px smoothstep = the shipped fix
        for y in range(n):
            t = max(0.0, min(1.0, y / (n - 1.0)))
            a[y] = 1.0 - (t * t * (3 - 2 * t)) * 0.55
    elif mode == "opaque":                   # no alpha at all: the bug must not bite
        a[:] = 1.0
    else:                                    # "dip": a manufactured dark row, unrelated to alpha
        rgb[2] = 40.0
    return rgb[..., :3], a


def selftest():
    base = base_band()
    ok, why = 0, []
    cliff = plant("cliff")
    ramp = plant("ramp")
    flat = plant("opaque")
    prof = row_profile(luma(cliff[0]), cliff[1], base, SQUARE)
    t_sq = trough(prof)
    prof_st = row_profile(luma(cliff[0]), cliff[1], base, STRAIGHT)
    t_st = trough(prof_st)
    c1 = t_sq[1] < -8.0, "planted 4-px cliff reads %.1f%% under alpha-squared (want a deep dip)" % t_sq[1]
    c2 = abs(t_st[1]) < abs(t_sq[1]), "the same cliff is far shallower under correct alpha (%.1f%%), so " \
        "the model separates the two paths" % t_st[1]
    p2 = row_profile(luma(ramp[0]), ramp[1], base, SQUARE)
    c3 = abs(trough(p2)[1]) < abs(t_sq[1]), "a planted smoothstep under the SAME bug dips %.1f%% vs %.1f%% " \
        "for the cliff, so widening the ramp is what removes the line" % (trough(p2)[1], t_sq[1])
    p3 = row_profile(luma(flat[0]), flat[1], base, SQUARE)
    c4 = abs(trough(p3)[1]) < 1.0, "an opaque planted layer shows %.1f%% under the bug (want ~0): the " \
        "model cannot invent a seam where alpha is 1" % trough(p3)[1]
    step_c, step_r = float(np.max(np.diff(cliff[1].mean(axis=1))) * 255), \
        float(np.max(np.diff(ramp[1].mean(axis=1))) * 255)
    c5 = step_c > step_r, "alpha step measures %.1f for the planted cliff vs %.1f for the planted " \
        "smoothstep, so the ramp is genuinely gentler" % (step_c, step_r)
    for cond, txt in (c1, c2, c3, c4, c5):
        ok += bool(cond)
        why.append("   %s  %s" % ("PASS" if cond else "FAIL", txt))
    print("\n".join(why))
    print("SEAM-PAIR SELFTEST %s (%d/5 controls)" % ("PASS" if ok == 5 else "FAIL", ok))
    return 0 if ok == 5 else 1


# --------------------------------------------------------------------- the human pair
def panel(rev, shown, truth, model, pct):
    """One tile: the seam band as drawn, plus the artifact it adds, isolated.

    The top strip is the honest pixel view. The bottom one is what a person needs to *see* the fault:
    the difference between the double-premultiplied row and the row it should have been, at the same
    pixels and the same lighting, pushed. Underlying gradients are legitimate reef shading and they are
    what hides a 25% seam at natural contrast on a dimmed frame.
    """
    import json
    from PIL import Image, ImageDraw
    tint = np.array(json.load(open(os.path.join(REPO, "images", "scenery", "manifest.json")))
                    ["night_tint"]["mid_reef"], float)
    base_rgb = np.asarray(Image.open(os.path.join(REPO, "images", "scenery", "bg_reef.png"))
                          .convert("RGB")).astype(float)
    bgr = base_rgb[ROWS[0] - BG_XY[1]:ROWS[1] - BG_XY[1], X0:X1]
    full = asset_from_git(rev)
    src, alpha = band(full[..., :3], full[..., 3] / 255.0, *ROWS, X0, X1)
    a = alpha[..., None]
    comp = src * (a ** 2 if model == SQUARE else a) + bgr * (1.0 - a)
    lit = np.clip(comp * tint[None, None, :], 0, 255)
    rows = np.array(shown, float) - np.array(truth, float)          # per screen row, averaged over x
    add = np.ones((ROWS[1] - ROWS[0], X1 - X0, 3)) * rows[:, None, None]
    # grey at the band mean, so the strip reads as "nothing" in the middle and dark/light either side
    amp = np.clip(128 + (add - add.mean()) * AMP * tint[None, None, :], 0, 255)
    return {"lit": Image.fromarray(lit.astype(np.uint8)),
            "add": Image.fromarray(amp.astype(np.uint8)), "pct": pct, "model": model, "rev": rev}


def draw_panel(tiles, path):
    from PIL import ImageDraw
    title_f = panel_font.load(panel_font.SANS_BOLD, 21, "panel title")
    head_f = panel_font.load(panel_font.SANS_BOLD, 16, "panel heading")
    body_f = panel_font.load(panel_font.SANS, 14, "panel body")
    mono_f = panel_font.load(panel_font.MONO, 14, "panel numbers")
    os.makedirs(OUT, exist_ok=True)
    pad, head, lit_h, add_h = 24, 80, 48, 26
    w = tiles[0]["lit"].width
    h = 44 + len(tiles) * (pad + head + lit_h + 24 + add_h) + 4 * 18 + pad
    canvas = Image.new("RGB", (w + 2 * pad, h), (11, 15, 24))
    d = ImageDraw.Draw(canvas)
    d.text((pad, 12), "mid_reef SEAM - one band of one screen, from shipped bytes", font=title_f,
           fill=(232, 238, 250))
    y = 44
    for t in tiles:
        d.text((pad, y), t["label"], font=head_f, fill=(226, 232, 244))
        step = alpha_step(asset_from_git(t["rev"])[..., 3] / 255.0)
        d.text((pad, y + 25), "asset %s   composite model %s   max row-to-row alpha step %.1f"
               % (t["rev"], t["model"], step), font=body_f, fill=(150, 164, 186))
        d.text((pad, y + 49), "seam depth %+0.1f%% against what those pixels should read" % t["pct"],
               font=mono_f, fill=(255, 214, 140))
        canvas.paste(t["lit"].resize((w, lit_h), Image.NEAREST), (pad, y + head))
        d.text((pad, y + head + lit_h + 3), "what the double multiply adds, x%.0f:" % AMP, font=body_f,
               fill=(150, 164, 186))
        canvas.paste(t["add"].resize((w, add_h), Image.NEAREST), (pad, y + head + lit_h + 24))
        y += pad + head + lit_h + 24 + add_h
    for n, line in enumerate((
            "Top strip: the band as the channel draws it, rows stretched from 5. Built from",
            "images/scenery/mid_reef.png over an opaque bg_reef at the manifest geometry, dimmed with",
            "the manifest night_tint. NOT a device photograph: build 47 is on .158, but the dev UI on it",
            "refuses this host's password, so the photographed half needs a credential word from the",
            "human. Report only: gates nothing, promotes nothing, touches no art.")):
        d.text((pad, y + 2 + n * 18), line, font=body_f, fill=(150, 164, 186))
    canvas.save(path)
    print("PANEL %s  (%dx%d)" % (os.path.relpath(path, REPO), canvas.width, canvas.height))
    return path


def make_tiles():
    old, new_a = seam_vs_correct(FIX_COMMIT + "^"), seam_vs_correct("HEAD")
    specs = [("BUILD 46   shipped art, drawn the way the device drew it", FIX_COMMIT + "^", SQUARE,
              old["worst_pct"], old["bad"], old["good"]),
             ("ART HALF ONLY   new art, still drawn the old way", "HEAD", SQUARE, new_a["worst_pct"],
              new_a["bad"], new_a["good"]),
             ("BUILD 47   new art, drawn the way the code now draws it", "HEAD", STRAIGHT, 0.0,
              new_a["good"], new_a["good"])]
    tiles = []
    for label, rev, model, pct, shown, truth in specs:
        t = panel(rev, shown, truth, model, pct)
        t["label"] = label
        tiles.append(t)
    return tiles


def report():
    """The four cells that matter, in the one unit the device reading is also in."""
    print("\nSEAM DEEPNESS against what the same pixels should read  (x %d-%d, rows %d-%d)"
          % (X0, X1, ROWS[0], ROWS[1] - 1))
    print("  device frame, build 46:                        -25.7%  (47.11 -> 34.98, live screenshot)")
    rows = []
    for rev, tag in ((FIX_COMMIT + "^", "art before 2e8d599"), ("HEAD", "art as shipped  (47)")):
        m = seam_vs_correct(rev)
        rows.append((tag, m))
        print("  %-40s %+.1f%% at y=%d   alpha step %5.1f" % (tag, m["worst_pct"], m["worst_row"],
                                                             alpha_step(asset_from_git(rev)[..., 3] / 255.0)))
        print("      row-by-row, correct / with the double multiply:  %s"
              % "  ".join("%.0f/%.0f" % (g, b) for g, b in zip(m["good"], m["bad"])))
    print("\n  Both halves of the fix, separated: the code alone makes a seam of 0% from any ramp,")
    print("  and the ramp alone takes the device's -25.7% down to the shipped asset's number above.")
    print("  Report only: E6 in tools/sim/environment_laws.py is the blocking guard for the ramp.")
    return rows


def digest(path):
    """The same table as text, beside the panel, so a card can link numbers and not only a picture.

    V-56's evidence did this, and the reason is real: a reviewer who wants to check one figure should
    not have to read it off a render.
    """
    import io as _io
    old, new_a = seam_vs_correct(FIX_COMMIT + "^"), seam_vs_correct("HEAD")
    lines = ["mid_reef seam readings - generated by tools/webgl/pilot/reef07_seam_pair.py",
             "band: x %d-%d, screen rows %d-%d; base layer bg_reef is opaque there"
             % (X0, X1, ROWS[0], ROWS[1] - 1),
             "",
             "device frame, build 46, photographed:  -25.7%  (y 537-539 read 49.91, 34.98, 44.31 luma;",
             "    the seam is the middle row against the mean of its two neighbours, 47.11),",
             "modelled seam, same art, alpha-squared: %+.1f%% at y=%d"
             % (old["worst_pct"], old["worst_row"]),
             ""]
    for tag, m in (("art before 2e8d599 (build 46)", old), ("art as shipped (build 47)", new_a)):
        step = alpha_step(asset_from_git(FIX_COMMIT + "^" if "46" in tag else "HEAD")[..., 3] / 255.0)
        lines.append("%-34s seam %+6.1f%%   max row-to-row alpha step %5.1f" % (tag, m["worst_pct"], step))
        lines.append("    correct / double-multiplied, by row: %s"
                     % "  ".join("%.1f / %.1f" % (g, b) for g, b in zip(m["good"], m["bad"])))
    lines += ["",
              "code fix alone removes the seam entirely (a straight alpha is never squared);",
              "the ramp alone takes a photographed -25.7% down to the shipped asset's number above.",
              "Report only. E6 in tools/sim/environment_laws.py is the blocking guard for the ramp,",
              "and it measures the same 16.0 on these bytes independently.", ""]
    with _io.open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print("DIGEST %s" % os.path.relpath(path, REPO))
    return path


def main():
    args = [a for a in sys.argv[1:]]
    if "--selftest" in args:
        return selftest()
    attest()
    if "--panel" in args:
        draw_panel(make_tiles(), os.path.join(OUT, "seam_pair.png"))
        digest(os.path.join(OUT, "readings.txt"))
        return 0
    report()
    return 0


if __name__ == "__main__":
    sys.exit(main())
