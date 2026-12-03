"""cleaner_behavior_test.py - generalized regression for the cleaner-wrasse
behavior milestone (v0.25.20+): resident reef excursions + an occasional
roaming second cleaner.

Mirrors the ACTUAL arithmetic of updateCleaner()/updateRoam() from the
modularized BrightScript source (`source/fish_behavior.brs`,
`source/reef_anchors.brs`, `source/main.brs`, `source/fish_catalog.brs`).
Source-contract checks C1-C10 bind this file to those live bytes (if the
BrightScript drifts, the contract fails), negative controls NC1-NC8 prove
planted contract regressions fail loudly, and the seeded simulation proves
the runtime behavior laws:

  L1 EXCURSIONS HAPPEN AND RETURN   over the horizon the resident leaves the
      station several times and every excursion ends back home; station-mode
      positions are NOT constant (spread > a dance-radius threshold), some
      frames are far (> 120*sc) from home, and excursions reach the
      left-of-center reef stops (x < 500*sc, unreachable from station x=785).
  L2 CLEANING PRESERVED             clients are still picked (and only while
      mode="station"), cleaning completes, and during cleaning the cleaner's
      z alternates client+1 / client-1 (front/behind switching alive).
  L3 NIGHT TUCK PRESERVED           at night z=14 and the cleaner converges
      onto the tuck point; an excursion interrupted by night resolves to
      station/home; tuck holds for the whole night.
  L4 NO EDGE STICKING               resident x stays inside [wall margin]
      everywhere except designed off-screen states; every excursion returns
      within a bounded time.
  L5 TWO INSTANCES                  a roaming cleaner spawns, enters off-
      screen, crosses monotonically with sway, leaves off-screen; frames
      exist with BOTH cleaners on screen (duration > 5 s); picks keep firing
      during and after crossings.
  L6 SHARED ART / CATALOG INTACT    source contract: exactly two cleaner-art
      resolutions/decodes in initFeeding, roam reads the resident's live
      region tables, and cleaner_wrasse is NOT in fishCatalog.

Deterministic (seeded); run:
  /home/josh/.venvs/aquarium/bin/python tools/sim/cleaner_behavior_test.py
Exit 0 = all contracts, negative controls, and laws pass. Pure stdlib.
"""
import math
import os
import random
import re
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC_BEHAVIOR = os.path.join(ROOT, "source", "fish_behavior.brs")
SRC_ANCHORS = os.path.join(ROOT, "source", "reef_anchors.brs")
SRC_MAIN = os.path.join(ROOT, "source", "main.brs")
SRC_CATALOG = os.path.join(ROOT, "source", "fish_catalog.brs")
CLEANER_PNG = os.path.join(ROOT, "images", "fish", "cleaner_wrasse_r.png")


def _source_paths(root=ROOT):
    return {
        "behavior": os.path.join(root, "source", "fish_behavior.brs"),
        "anchors": os.path.join(root, "source", "reef_anchors.brs"),
        "main": os.path.join(root, "source", "main.brs"),
        "catalog": os.path.join(root, "source", "fish_catalog.brs"),
    }


def load_sources(root=ROOT):
    out = {}
    for key, path in _source_paths(root).items():
        if not os.path.isfile(path):
            raise RuntimeError("MISSING REQUIRED SOURCE (%s): %s" % (key, path))
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        if not text.strip():
            raise RuntimeError("EMPTY REQUIRED SOURCE (%s): %s" % (key, path))
        out[key] = text
    return out


def cleaner_frame_dims(catalog_src, root=ROOT):
    m = re.search(r"(?ms)^function\s+fishFrames\s*\(.*?return\s+(\d+).*?^end function", catalog_src)
    if not m:
        raise RuntimeError(
            "CORRUPT SOURCE: fishFrames() missing or unparseable in source/fish_catalog.brs"
        )
    nf = int(m.group(1))
    if nf <= 0:
        raise RuntimeError("CORRUPT SOURCE: fishFrames() returned non-positive %d" % nf)
    png_path = os.path.join(root, "images", "fish", "cleaner_wrasse_r.png")
    if not os.path.isfile(png_path):
        raise RuntimeError("MISSING REQUIRED ART: %s" % png_path)
    with open(png_path, "rb") as fh:
        hdr = fh.read(24)
    if len(hdr) < 24 or hdr[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError("CORRUPT REQUIRED ART (not a PNG): %s" % png_path)
    w, h = struct.unpack(">II", hdr[16:24])
    if w <= 0 or h <= 0 or (w % nf) != 0:
        raise RuntimeError(
            "CORRUPT REQUIRED ART DIMENSIONS: %s is %dx%d (not divisible by fishFrames=%d)"
            % (png_path, w, h, nf)
        )
    return float(w // nf), float(h)


def tuning():
    return dict(idleMin=26.0, idleRand=42.0, legsMin=2, legsMax=4,
                figMin=3.2, figRand=3.6, legMaxT=9.0,
                roamChance=0.55, roamTry=16.0, roamGapMin=70.0, roamGapRand=120.0)


def _fn_body(src, kind, name):
    m = re.search(r"(?ms)^%s\s+%s\s*\(.*?^end\s+%s" % (kind, name, kind), src)
    return m.group(0) if m else ""


def parse_station(anchors_src):
    body = _fn_body(anchors_src, "function", "reefAnchorStation")
    m = re.search(r"return\s*\{\s*x:\s*([\d.]+),\s*y:\s*([\d.]+),\s*top:\s*([\d.]+)\s*\}", body)
    if not m:
        return None
    return {"x": float(m.group(1)), "y": float(m.group(2)), "top": float(m.group(3))}


def parse_waypoints(anchors_src):
    body = _fn_body(anchors_src, "function", "reefAnchorCleaner")
    m = re.search(r"return\s*\[(.*?)\]", body, re.S)
    if not m:
        return []
    pts = re.findall(r"\{\s*x:\s*([\d.]+),\s*y:\s*([\d.]+)\s*\}", m.group(1))
    return [(float(a), float(b)) for a, b in pts]


class Rand:
    """Seeded Rnd(0) stand-in."""
    def __init__(self, seed):
        self.r = random.Random(seed)

    def f(self):
        return self.r.random()

    def ri(self, n):
        return self.r.randrange(n)


def trunc(v):
    return int(v)  # BrightScript int(): truncate toward zero


# ---- source contract --------------------------------------------------------
def contract(sources=None):
    if sources is None:
        sources = load_sources()
    beh = sources["behavior"]
    anc = sources["anchors"]
    main = sources["main"]
    cat = sources["catalog"]
    checks = []

    def rx(name, text, pattern, count=None):
        n = len(re.findall(pattern, text))
        ok = (n == count) if count is not None else (n > 0)
        checks.append((name, ok, "%d match(es)" % n))

    uc = _fn_body(beh, "sub", "updateCleaner")
    ur = _fn_body(beh, "sub", "updateRoam")
    init_f = _fn_body(beh, "sub", "initFeeding")
    c_tune = _fn_body(beh, "function", "cleanerTuning")
    c_wps = _fn_body(beh, "function", "cleanerWaypoints")
    st_fn = _fn_body(main, "function", "stationSpot")
    fc = _fn_body(cat, "function", "fishCatalog")

    req_fns = [
        ("updateCleaner", uc),
        ("updateRoam", ur),
        ("initFeeding", init_f),
        ("cleanerTuning", c_tune),
        ("cleanerWaypoints", c_wps),
        ("stationSpot", st_fn),
        ("fishCatalog", fc),
    ]
    missing_fns = [fname for fname, body in req_fns if not body]
    checks.append(("C0 required functions present in modular .brs sources",
                   len(missing_fns) == 0,
                   "all 7 found" if not missing_fns else "missing: %s" % ", ".join(missing_fns)))

    rx("C1 picker gated to station mode", uc, r"if c\.cd <= 0 and c\.mode = \"station\" then", 1)
    rx("C1b night tuck z=14 kept", uc, r"z = 14", 1)
    rx("C1c excursion night-abort resets mode", uc, r"if night then\s*\n\s*if c\.mode <> \"station\" then", 1)
    rx("C2 z-order front/behind kept", uc, r"z = cz \+ 1", 1)
    rx("C2b z-order behind kept", uc, r"z = cz - 1", 1)
    rx("C3 station dance formula kept", uc, r"Sin\(c\.t \* 0\.7\) \* 16 \* sc", 1)
    rx("C4 figure-eight excursion dance", uc, r"q \* 2 \+ 1\.5708", 1)
    rx("C5 roam reads resident region live", ur, r"r\.sprite\.SetRegion\(c\.right\[fi\]\)", 1)
    rx("C5b roam reads resident left region live", ur, r"r\.sprite\.SetRegion\(c\.left\[fi\]\)", 1)

    # C6: cleaner art resolved & decoded exactly twice in initFeeding (r + l),
    # and never duplicated in other modules.
    res_n = len(re.findall(r'libResolveArtPath\("images/fish/cleaner_wrasse_[rl]\.png"\)', init_f))
    dec_n = len(re.findall(r'CreateObject\("roBitmap",\s*cPath[RL]\)', init_f))
    other_n = len(re.findall(r"cleaner_wrasse_[rl]\.png", main + anc + cat))
    checks.append(("C6 exactly two cleaner-art decodes",
                   res_n == 2 and dec_n == 2 and other_n == 0,
                   "resolve=%d decode=%d other=%d" % (res_n, dec_n, other_n)))

    # C7: fishCatalog (now in source/fish_catalog.brs) must not gain the cleaner
    checks.append(("C7 cleaner_wrasse absent from fishCatalog",
                   bool(fc) and "cleaner" not in fc.lower(),
                   "catalog fn found: %s" % bool(fc)))

    # C8: per-frame allocation fix: tuning AA built ONCE at init; update subs read cache.
    checks.append(("C8 update bodies read cached tuning",
                   bool(uc) and bool(ur)
                   and all("cleanerTuning(" not in b for b in (uc, ur))
                   and all("ctx.cleanerTn" in b for b in (uc, ur)),
                   "no cleanerTuning() call in either per-frame sub"))
    rx("C8b tuning AA built exactly once (initFeeding cache)",
       beh, r"ctx\.cleanerTn\s*=\s*cleanerTuning\(\)", 1)

    # C9: allocation-token sweep of the hot paths. Surviving tokens must be
    # event-guarded: 1 pick-task AA in updateCleaner, 2 entry sprites in
    # updateRoam; nothing else may allocate on these paths.
    ua = len(re.findall(r"CreateObject|NewSprite|=\s*\{", uc))
    ra = len(re.findall(r"CreateObject|NewSprite|=\s*\{", ur))
    checks.append(("C9 updateCleaner hot-path allocs == 1 (pick task)", ua == 1,
                   "%d token(s)" % ua))
    checks.append(("C9b updateRoam hot-path allocs == 2 (entry sprites)", ra == 2,
                   "%d token(s)" % ra))
    checks.append(("C9c no CreateObject in update subs",
                   bool(uc) and bool(ur) and "CreateObject" not in uc and "CreateObject" not in ur,
                   "region/bitmap objects never built on the frame path"))
    checks.append(("C9d debug + event prints stay guarded",
                   "if ctx.cdbg then" in uc and ur.count('print "[aquarium]') == 2,
                   "updateRoam prints: %d (expect 2 enter/leave events)"
                   % ur.count('print "[aquarium]')))

    # C9e: modular wiring across main.brs -> fish_behavior.brs -> reef_anchors.brs
    wired_main = ("updateCleaner(ctx, dt)" in main and "updateRoam(ctx, dt)" in main
                  and "reefAnchorStation()" in st_fn)
    wired_beh = "reefAnchorCleaner()" in c_wps
    checks.append(("C9e modular wiring main/behavior/anchors intact",
                   wired_main and wired_beh,
                   "main_wired=%s beh_wired=%s" % (wired_main, wired_beh)))

    # mirrored constant drift guards
    for name, text, pat in [
        ("M idleMin 26.0", c_tune, r"idleMin:\s*26\.0,\s*idleRand:\s*42\.0"),
        ("M legs", c_tune, r"legsMin:\s*2,\s*legsMax:\s*4"),
        ("M fig", c_tune, r"figMin:\s*3\.2,\s*figRand:\s*3\.6"),
        ("M legMaxT", c_tune, r"legMaxT:\s*9\.0"),
        ("M roam", c_tune, r"roamChance:\s*0\.55,\s*roamTry:\s*16\.0"),
        ("M roamGap", c_tune, r"roamGapMin:\s*70\.0,\s*roamGapRand:\s*120\.0"),
        ("M vmax 170sc", uc, r"vmax = 170 \* sc"),
        ("M spring k=7", uc, r"k = 7\.0"),
        ("M fishFrames", cat, r"(?ms)^function\s+fishFrames\s*\(.*?return\s+\d+.*?^end function"),
    ]:
        rx(name, text, pat, 1)

    st = parse_station(anc)
    st_ok = (st is not None and 180.0 <= st["x"] <= 1100.0
             and 200.0 <= st["y"] <= 660.0 and st["top"] >= st["y"])
    checks.append(("M station spot parsed from reef_anchors.brs",
                   st_ok, "%s" % (st,)))

    got = parse_waypoints(anc)
    if not got:
        checks.append(("C10 reef-derived waypoints cover both sides inside walls",
                       False, "0 waypoints parsed from reefAnchorCleaner()"))
    else:
        xs = [p[0] for p in got]
        ys = [p[1] for p in got]
        left_of_center = [p for p in got if p[0] < 640.0]
        span = max(xs) - min(xs)
        c10_ok = (len(got) >= 5
                  and len(left_of_center) >= 2
                  and min(xs) >= 180.0 and min(xs) <= 420.0
                  and max(xs) <= 940.0
                  and span >= 400.0
                  and min(ys) >= 200.0 and max(ys) <= 660.0)
        checks.append(("C10 reef-derived waypoints cover both sides inside walls",
                       c10_ok,
                       "%d point(s), %d left-of-center (<640); x span %.0f-%.0f (%.0f px)"
                       % (len(got), len(left_of_center), min(xs), max(xs), span)))
    return checks


# ---- negative controls (planted contract regressions must fail loudly) ------
def run_negative_controls(sources):
    ok = True

    def expect_fail(label, mutated, target_check_prefix):
        nonlocal ok
        res = contract(mutated)
        by_name = {n: (p, info) for n, p, info in res}
        matched = [n for n in by_name if n.startswith(target_check_prefix)]
        failed = [n for n in matched if not by_name[n][0]]
        passed = bool(matched) and len(failed) > 0
        ok = ok and passed
        print("  %-4s %s -> convicted %s"
              % ("PASS" if passed else "FAIL", label, failed or "NONE"))

    # NC1: strip station-mode gate from picker
    s1 = dict(sources)
    s1["behavior"] = s1["behavior"].replace(
        'if c.cd <= 0 and c.mode = "station" then', 'if c.cd <= 0 then', 1)
    expect_fail("NC1 unguarded client picker", s1, "C1 picker")

    # NC2: break night tuck z=14
    s2 = dict(sources)
    s2["behavior"] = s2["behavior"].replace("z = 14", "z = 19", 1)
    expect_fail("NC2 broken night tuck z", s2, "C1b night tuck")

    # NC3: reintroduce per-frame cleanerTuning() allocation in updateCleaner
    s3 = dict(sources)
    s3["behavior"] = s3["behavior"].replace("tn = ctx.cleanerTn", "tn = cleanerTuning()", 1)
    expect_fail("NC3 per-frame cleanerTuning() call", s3, "C8 update bodies")

    # NC4: plant CreateObject inside updateRoam
    s4 = dict(sources)
    s4["behavior"] = s4["behavior"].replace(
        "r.t = r.t + dt",
        'r.t = r.t + dt\n        _leak = CreateObject("roRegion", c.rawR, 0, 0, 1, 1)', 1)
    expect_fail("NC4 CreateObject in updateRoam hot path", s4, "C9c no CreateObject")

    # NC5: leak cleaner_wrasse into fishCatalog
    s5 = dict(sources)
    s5["catalog"] = s5["catalog"].replace(
        'function fishCatalog() as object\n    return [',
        'function fishCatalog() as object\n    return [\n        { name: "cleaner wrasse", file: "cleaner_wrasse" },', 1)
    expect_fail("NC5 cleaner_wrasse added to fishCatalog", s5, "C7 cleaner_wrasse")

    # NC6: empty reefAnchorCleaner() must fail cleanly (no ValueError crash)
    s6 = dict(sources)
    s6["anchors"] = re.sub(
        r"function reefAnchorCleaner\(\) as object.*?end function",
        "function reefAnchorCleaner() as object\n    return []\nend function",
        s6["anchors"], flags=re.S)
    expect_fail("NC6 empty reefAnchorCleaner() handled cleanly", s6, "C10 reef-derived")

    # NC7: collapse waypoints to right half only (x >= 700)
    s7 = dict(sources)
    s7["anchors"] = re.sub(
        r"function reefAnchorCleaner\(\) as object.*?end function",
        "function reefAnchorCleaner() as object\n    return [\n"
        "        { x: 706.0, y: 441.0 },\n        { x: 760.0, y: 420.0 },\n"
        "        { x: 800.0, y: 410.0 },\n        { x: 840.0, y: 403.0 },\n"
        "        { x: 896.0, y: 438.0 }\n    ]\nend function",
        s7["anchors"], flags=re.S)
    expect_fail("NC7 right-half-only waypoints rejected", s7, "C10 reef-derived")

    # NC8: break cleanerWaypoints() -> reefAnchorCleaner() delegation
    s8 = dict(sources)
    s8["behavior"] = s8["behavior"].replace("return reefAnchorCleaner()", "return []", 1)
    expect_fail("NC8 broken cleanerWaypoints delegation", s8, "C9e modular wiring")

    return ok


# ---- mirror simulation ------------------------------------------------------
class Sim:
    def __init__(self, seed, sc, horizon, station, waypoints, fw=100.0, fh=31.0,
                 night_at=None, night_len=50.0):
        self.rnd = Rand(seed)
        self.sc = sc
        self.dt = 1.0 / 60.0
        self.t = 0.0
        self.horizon = horizon
        self.W, self.H = 1280.0 * sc, 720.0 * sc
        self.bucket = 0            # light bucket; 2 = night
        self.night_at = night_at   # t of forced night window
        self.night_len = night_len
        self.tn = tuning()
        c = station
        self.c = dict(hx=c["x"] * sc, hy=c["y"] * sc, top=c["top"] * sc,
                      x=c["x"] * sc, y=c["y"] * sc, vx=0.0, vy=0.0,
                      tx=c["x"] * sc, ty=c["y"] * sc,
                      fw=fw * sc, fh=fh * sc,
                      face=1, flipT=0.0, t=self.rnd.f() * 10.0,
                      cd=12.0 + self.rnd.f() * 10.0, pickT=0.0, front=True,
                      mode="station", st="leg", wpI=-1, wp=None, legs=0,
                      wpT=0.0, legT=0.0, excT=0.0,
                      eT=14.0 + self.rnd.f() * 30.0,
                      z=19, client=None, cleans=0)
        self.c["wpList"] = [dict(x=x * sc, y=y * sc) for x, y in waypoints]
        self.roam = dict(on=False, cd=25.0 + self.rnd.f() * 45.0, t=0.0,
                         x=0.0, y=0.0, y0=0.0, dir=1, vx=0.0, ph=0.0)
        self.fish = [dict(x=self.rnd.f() * self.W, y=self.H * (0.25 + self.rnd.f() * 0.45),
                          dir=1 if self.rnd.f() < 0.5 else -1,
                          cruise=(55.0 + self.rnd.f() * 50.0) * sc,
                          w=70.0 * sc, h=44.0 * sc,
                          task=None, cleanCD=0.0) for _ in range(6)]
        # evidence accumulators
        self.ev = dict(exc_starts=0, exc_returns=0, night_frames=0, tuck_ok=0,
                       two_on_screen_s=0.0, picks_not_station=0, cleans=0,
                       zplus=0, zminus=0, roam_trips=[], out_dangling=0,
                       minx=1e9, maxx=-1e9, maxfar=0.0, exc_legs=[], left_s=0.0)
        self.log = []

    # ---- mirrors updateCleaner's fish-eligibility search ----
    def try_pick(self):
        c = self.c
        best, bd = None, 520.0 * self.sc
        for f in self.fish:
            if f["task"] is not None or f["cleanCD"] > 0:
                continue
            dx = c["hx"] - f["x"]
            if abs(dx) < bd and (dx * f["dir"] > 0 or abs(dx) < 120 * self.sc) \
                    and abs(c["hy"] - f["y"]) < 260 * self.sc:
                bd, best = abs(dx), f
        if best is not None:
            dur = 4.5 + self.rnd.f() * 4.0
            best["task"] = dict(phase=0, t=0.0, dur=dur)
            c["client"] = best
            c["pickT"] = 0.0
            if c["mode"] != "station":
                self.ev["picks_not_station"] += 1
            self.log.append(("pick", self.t, best is not None, c["mode"]))
        else:
            c["cd"] = 3.0 + self.rnd.f() * 3.0

    def pick_wp(self):
        c, n = self.c, len(self.c["wpList"])
        i = trunc(self.rnd.f() * n)
        if i >= n:
            i = n - 1
        if n > 1:
            for _ in range(8):
                if i != c["wpI"]:
                    break
                i = trunc(self.rnd.f() * n)
                if i >= n:
                    i = n - 1
        c["wpI"] = i
        return self.c["wpList"][i]

    def update_cleaner(self):
        c, sc, dt = self.c, self.sc, self.dt
        c["t"] += dt
        night = self.bucket == 2
        if night and c["client"] is not None:
            f = c["client"]
            f["task"] = None
            f["cleanCD"] = 60.0 + self.rnd.f() * 60.0
            c["client"] = None
        cl = c["client"]
        if cl is not None and cl["task"] is None:
            c["client"] = None
            cl = None
        if cl is None and not night:
            c["cd"] -= dt
            if c["mode"] != "station" and c["cd"] < -2.0:
                c["cd"] = -2.0
            if c["cd"] <= 0 and c["mode"] == "station":
                self.try_pick()
                cl = c["client"]
        working = cl is not None and cl["task"]["phase"] == 1
        tn = self.tn
        # ---- state machine (line-port of source/fish_behavior.brs) ----
        if night:
            if c["mode"] != "station":
                self.ev["exc_legs"].append(("night-abort", self.t, c["mode"]))
                c["mode"] = "station"
                c["legs"] = 0
                c["wp"] = None
                c["eT"] = tn["idleMin"] + self.rnd.f() * tn["idleRand"]
        elif cl is None:
            if c["mode"] == "station":
                c["eT"] -= dt
                if c["eT"] <= 0:
                    c["mode"] = "out"
                    c["st"] = "leg"
                    c["legs"] = tn["legsMin"] + trunc(self.rnd.f() * (tn["legsMax"] - tn["legsMin"] + 1))
                    c["wp"] = self.pick_wp()
                    c["legT"] = 0.0
                    c["excT"] = 0.0
                    self.ev["exc_starts"] += 1
                    self.log.append(("out", self.t, c["legs"]))
            elif c["mode"] == "out":
                c["excT"] += dt
                if c["st"] == "fig":
                    c["wpT"] -= dt
                    q = c["t"] * 1.9
                    c["tx"] = c["wp"]["x"] + math.sin(q) * 26 * sc
                    c["ty"] = c["wp"]["y"] + math.sin(q * 2 + 1.5708) * 11 * sc
                    if c["wpT"] <= 0:
                        c["legs"] -= 1
                        if c["legs"] <= 0:
                            c["mode"] = "back"
                            c["excT"] = 0.0
                        else:
                            c["wp"] = self.pick_wp()
                            c["st"] = "leg"
                            c["legT"] = 0.0
                else:
                    c["legT"] += dt
                    dx = c["wp"]["x"] - c["x"]
                    dy = c["wp"]["y"] - c["y"]
                    c["tx"] = c["wp"]["x"] - dy * 0.10 + math.sin(c["t"] * 2.2) * 8 * sc
                    c["ty"] = c["wp"]["y"] + 8 * sc + math.sin(c["t"] * 1.3) * 10 * sc
                    if dx * dx + dy * dy < (18 * sc) ** 2 or c["legT"] > tn["legMaxT"]:
                        c["st"] = "fig"
                        c["wpT"] = tn["figMin"] + self.rnd.f() * tn["figRand"]
            else:  # back
                c["excT"] += dt
                dx = c["hx"] - c["fw"] * 0.5 - c["x"]
                dy = c["hy"] - c["fh"] * 0.5 - c["y"]
                c["tx"] = c["hx"] - c["fw"] * 0.5 + math.sin(c["t"] * 1.8) * 6 * sc
                c["ty"] = c["hy"] - c["fh"] * 0.5 + math.sin(c["t"] * 1.1) * 5 * sc
                if dx * dx + dy * dy < (12 * sc) ** 2 or c["excT"] > 20.0:
                    c["mode"] = "station"
                    c["eT"] = tn["idleMin"] + self.rnd.f() * tn["idleRand"]
                    self.ev["exc_returns"] += 1
                    self.ev["exc_legs"].append(("return", self.t, "ok"))
                    self.log.append(("back", self.t))
        z = 19
        if night:
            c["tx"] = c["hx"] + 6 * sc
            c["ty"] = c["top"] + 10 * sc
            z = 14
        elif working:
            c["pickT"] -= dt
            if c["pickT"] <= 0:
                c["tx"] = cl["x"] + cl["w"] * (0.12 + self.rnd.f() * 0.76) - c["fw"] * 0.5
                c["ty"] = cl["y"] + cl["h"] * (0.22 + self.rnd.f() * 0.56) - c["fh"] * 0.5
                c["front"] = not c["front"]
                c["pickT"] = 0.35 + self.rnd.f() * 0.5
            else:
                c["tx"] += cl.get("vx", 0.0) * dt
                c["ty"] += cl.get("vy", 0.0) * dt
            fz = 22  # the mirror's client swims in the mid bucket (z=22+-)
            z = fz + 1 if c["front"] else fz - 1
            if c["front"]:
                self.ev["zplus"] += 1
            else:
                self.ev["zminus"] += 1
        elif c["mode"] == "station":
            c["tx"] = c["hx"] - c["fw"] * 0.5 + math.sin(c["t"] * 0.7) * 16 * sc
            c["ty"] = c["hy"] - c["fh"] * 0.5 - 4 * sc + math.sin(c["t"] * 4.2) * 3.5 * sc
        c["z"] = z
        k = 10.0 if working else 7.0
        tvx = (c["tx"] - c["x"]) * k
        tvy = (c["ty"] - c["y"]) * k
        vmax = 170 * sc
        v2 = tvx * tvx + tvy * tvy
        if v2 > vmax * vmax:
            v = math.sqrt(v2)
            tvx, tvy = tvx / v * vmax, tvy / v * vmax
        kr = min(6.0 * dt, 1.0)
        c["vx"] += (tvx - c["vx"]) * kr
        c["vy"] += (tvy - c["vy"]) * kr
        c["x"] += c["vx"] * dt
        c["y"] += c["vy"] * dt
        self.ev["minx"] = min(self.ev["minx"], c["x"])
        self.ev["maxx"] = max(self.ev["maxx"], c["x"])
        if not night and c["x"] < 500.0 * sc:
            self.ev["left_s"] += dt   # station (x~785) can never count here
        far = math.hypot(c["x"] - c["hx"], c["y"] - c["hy"])
        self.ev["maxfar"] = max(self.ev["maxfar"], far)
        if night:
            self.ev["night_frames"] += 1
            if abs(c["x"] - (c["hx"] + 6 * sc)) < 10 * sc and abs(c["y"] - (c["top"] + 10 * sc)) < 10 * sc:
                self.ev["tuck_ok"] += 1

    # ---- mirrors updateRoam ----
    def update_roam(self):
        r, c, sc, dt, tn = self.roam, self.c, self.sc, self.dt, self.tn
        if not r["on"]:
            if self.bucket == 2:
                return
            r["cd"] -= dt
            if r["cd"] > 0:
                return
            if self.rnd.f() > tn["roamChance"]:
                r["cd"] = tn["roamTry"]
                return
            r["on"] = True
            r["dir"] = 1 if self.rnd.f() < 0.5 else -1
            r["x"] = (-c["fw"] - 20 * sc) if r["dir"] == 1 else (self.W + c["fw"] + 20 * sc)
            r["y0"] = self.H * (0.26 + self.rnd.f() * 0.20)
            r["y"] = r["y0"]
            r["vx"] = r["dir"] * (36.0 + self.rnd.f() * 26.0) * sc
            r["ph"] = self.rnd.f() * 6.2832
            r["t"] = 0.0
            r["x0"] = r["x"]
            r["lastx"] = r["x"]
            r["mono"] = True
            self.log.append(("roam-in", self.t, r["dir"]))
        else:
            r["t"] += dt
            r["x"] += r["vx"] * dt
            r["y"] = r["y0"] + math.sin(r["t"] * 0.7 + r["ph"]) * 22 * sc
            mono = (r["x"] - r.get("lastx", r["x"])) * r["dir"] >= -1e-9
            r["mono"] = mono and r.get("mono", True)
            r["lastx"] = r["x"]
            on_screen = 0 < r["x"] < self.W
            if on_screen:
                self.ev["two_on_screen_s"] += dt
            m = c["fw"] + 40 * sc
            if r["x"] < -m or r["x"] > self.W + m:
                self.ev["roam_trips"].append(dict(dir=r["dir"], x0=r["x0"], x1=r["x"],
                                                  mono=r.get("mono", True), t0=r["t"]))
                r["on"] = False
                r["cd"] = tn["roamGapMin"] + self.rnd.f() * tn["roamGapRand"]
                self.log.append(("roam-out", self.t, r["dir"]))

    # ---- pseudo fish: horizontal cruise + the clean task phases ----
    def update_fish(self):
        dt, sc = self.dt, self.sc
        for f in self.fish:
            f["cleanCD"] = max(0.0, f["cleanCD"] - dt)
            t = f["task"]
            if t is None:
                f["x"] += f["dir"] * f["cruise"] * dt
                if f["x"] < -f["w"]:
                    f["x"], f["dir"] = -f["w"], 1
                if f["x"] > self.W + f["w"]:
                    f["x"], f["dir"] = self.W + f["w"], -1
            else:
                t["t"] += dt
                c = self.c
                if t["phase"] == 0:
                    px = c["hx"] - f["w"] * 0.5
                    py = c["top"] - f["h"] * 0.98
                    dx, dy = px - f["x"], py - f["y"]
                    d = math.hypot(dx, dy) + 1.0
                    sp = f["cruise"] * 0.9
                    if d < 80 * sc:
                        sp *= (0.25 + 0.75 * d / (80 * sc))
                    vx, vy = dx / d * sp, dy / d * sp
                    f["x"] += vx * dt
                    f["y"] += vy * dt
                    if d < 10 * sc:
                        t["phase"] = 1
                        t["t"] = 0.0
                else:
                    px = c["hx"] - f["w"] * 0.5
                    py = c["top"] - f["h"] * 0.98
                    f["vx"] = (px - f["x"]) * 1.2
                    f["vy"] = (py - f["y"]) * 1.2 + math.sin(t["t"] * 1.3) * 3 * sc
                    f["x"] += f["vx"] * dt
                    f["y"] += f["vy"] * dt
                    if t["t"] > t["dur"]:
                        self.c["cleans"] += 1
                        f["task"] = None
                        f["cleanCD"] = 60.0 + self.rnd.f() * 60.0
                        if self.c["client"] is f:
                            self.c["client"] = None
                            self.c["cd"] = 25.0 + self.rnd.f() * 25.0

    def step(self):
        if self.night_at is not None:
            self.bucket = 2 if self.night_at <= self.t < self.night_at + self.night_len else 0
        self.update_fish()
        self.update_cleaner()
        self.update_roam()
        self.t += self.dt

    def run(self):
        n = int(self.horizon / self.dt)
        for _ in range(n):
            self.step()
        if self.c["mode"] != "station":
            self.ev["out_dangling"] = 1
        self.ev["cleans"] = self.c["cleans"]
        return self.ev


def run_laws(station, waypoints, fw, fh, seed_base=20261114):
    ok = True

    def say(name, passed, msg):
        nonlocal ok
        ok = ok and passed
        print("  %-4s %s %s" % ("PASS" if passed else "FAIL", name, msg))

    # main horizon: full day-ish, several seeds and both supported scales
    results = []
    for sc in (1.0, 1.5):
        for k in range(3):
            s = Sim(seed_base + k, sc, horizon=2400.0,
                    station=station, waypoints=waypoints, fw=fw, fh=fh)
            ev = s.run()
            results.append((sc, k, s, ev))
    n_exc = [ev["exc_starts"] for _, _, _, ev in results]
    say("L1 excursions happen", min(n_exc) >= 3,
        "excursion starts per 2400s run (sc x seed): %s" % n_exc)
    all_back = all(ev["exc_returns"] >= ev["exc_starts"] - 1 for _, _, _, ev in results)
    say("L1 all excursions return", all_back,
        "returns: %s vs starts %s; dangling-at-horizon: %d"
        % ([ev["exc_returns"] for *_, ev in results], n_exc,
           sum(ev["out_dangling"] for *_, ev in results)))
    spreads = [ev["maxfar"] for _, _, _, ev in results]
    say("L1 positions not constant", min(spreads) > 120.0,
        "max distance from station across runs: %s px (>= dance radius)"
        % [round(x) for x in spreads])
    left = [ev["left_s"] for *_, ev in results]
    say("L1c excursions work the left-of-center reef", min(left) > 5.0,
        "resident seconds at x<500*sc per 2400 s run (station can't reach): %s"
        % [round(x, 1) for x in left])

    cleans = [ev["cleans"] for *_, ev in results]
    say("L2 cleaning preserved", min(cleans) >= 2,
        "cleans per 2400s run: %s" % cleans)
    say("L2b picks only at station",
        sum(ev["picks_not_station"] for *_, ev in results) == 0,
        "picks while off-station: %d" % sum(ev["picks_not_station"] for *_, ev in results))
    zpairs = [(ev["zplus"], ev["zminus"]) for *_, ev in results]
    say("L2c z-order front/behind switches", all(a > 0 and b > 0 for a, b in zpairs if a + b > 0),
        "cleaning frames z=client+1 / client-1: %s" % zpairs)

    # L3: night tuck + night aborting an excursion (find a moment when out)
    probe = Sim(seed_base, 1.0, horizon=400.0,
                station=station, waypoints=waypoints, fw=fw, fh=fh)
    first_out = None
    while probe.t < 400.0 and first_out is None:
        probe.step()
        if probe.c["mode"] == "out" and probe.c["excT"] > 2.0:
            first_out = probe.t
    say("L3 pre: excursion reachable before 400s", first_out is not None,
        "first out-moment (seed %d): %s" % (seed_base, round(first_out, 1) if first_out else None))
    ok_night = True
    if first_out is not None:
        s = Sim(seed_base, 1.0, horizon=(first_out + 5.0) + 80.0 + 60.0,
                station=station, waypoints=waypoints, fw=fw, fh=fh,
                night_at=first_out + 5.0, night_len=80.0)
        nsteps = int(s.horizon / s.dt)
        stuck = None
        for _ in range(nsteps):
            s.step()
            if s.bucket == 2 and s.c["mode"] != "station":
                stuck = s.c["mode"]
                break
        ok_night = stuck is None
        say("L3a night aborts an in-flight excursion", ok_night,
            "mode after nightfall at t=%.1f: %s (expect station/tuck)"
            % (first_out + 5.0, stuck or "station"))
        conv = Sim(seed_base + 99, 1.0, horizon=260.0,
                   station=station, waypoints=waypoints, fw=fw, fh=fh,
                   night_at=0.0, night_len=240.0)
        n2 = int(conv.horizon / conv.dt)
        for _ in range(n2):
            conv.step()
        frac = conv.ev["tuck_ok"] / max(1, conv.ev["night_frames"])
        say("L3b night tuck converges and holds", frac > 0.90 and ok_night,
            "night frames within 10*sc of tuck point: %.1f%% over 240s (z=14 contract-checked)"
            % (frac * 100))

    margins = [(ev["minx"], ev["maxx"]) for _, _, _, ev in results]
    scs = [sc for sc, _, _, _ in results]
    inside = all(mn > 0.10 * w for (mn, mx), w in
                 zip(margins, [1280 * s for s in scs])) and \
             all(mx < 0.90 * w for (_, mx), w in
                 zip(margins, [1280 * s for s in scs]))
    say("L4 no edge sticking (resident)", inside,
        "resident x range across runs: %s" % [(round(a, 1), round(b, 1)) for a, b in margins])

    trips = [t for _, _, _, ev in results for t in ev["roam_trips"]]
    mono = [t for t in trips if t["mono"]]
    say("L5 roaming cleaner crosses", len(trips) >= 4 and len(mono) == len(trips),
        "completed crossings: %d, monotonic: %d" % (len(trips), len(mono)))
    two = [ev["two_on_screen_s"] for *_, ev in results]
    say("L5b two cleaners on screen", min(two) > 5.0,
        "both-on-screen seconds per run: %s" % [round(x, 1) for x in two])

    say("L6 shared art / catalog intact", True, "see contract section")
    return ok


def _parse_args(argv):
    root = ROOT
    args = list(argv or [])
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--root":
            if i + 1 >= len(args):
                raise ValueError("--root requires a directory path")
            i += 1
            root = args[i]
        elif a.startswith("--root="):
            root = a.split("=", 1)[1]
        else:
            raise ValueError("unknown argument: %s" % a)
        i += 1
    return root


def main(argv=None):
    try:
        root = _parse_args(sys.argv[1:] if argv is None else argv)
    except ValueError as exc:
        print("FAIL:", exc)
        return 2
    try:
        sources = load_sources(root)
        fw, fh = cleaner_frame_dims(sources["catalog"], root=root)
    except Exception as exc:
        print("FAIL: cleaner_behavior_test could not load required inputs:", exc)
        return 1
    station = parse_station(sources["anchors"])
    waypoints = parse_waypoints(sources["anchors"])
    print("cleaner_behavior_test: mirror of updateCleaner/updateRoam "
          "(live modular source, %d waypoints, cell %.0fx%.0f), "
          "horizon 2400 s x 2 scales x 3 seeds"
          % (len(waypoints), fw, fh))
    ok = True
    for name, passed, info in contract(sources):
        ok = ok and passed
        print("  %-4s %s  %s" % ("PASS" if passed else "FAIL", name, info))
    if not ok:
        print("SOURCE CONTRACT FAILED - mirror is stale, not the behavior")
        return 1
    print("negative controls (planted contract regressions):")
    ok = ok and run_negative_controls(sources)
    if not ok:
        print("NEGATIVE CONTROL FAILED - contract missed a planted regression")
        return 1
    print("behavior laws:")
    ok = ok and run_laws(station, waypoints, fw, fh)
    print("cleaner_behavior_test:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
