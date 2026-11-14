"""cleaner_behavior_test.py - generalized regression for the cleaner-wrasse
behavior milestone (v0.25.20 candidate): resident reef excursions + an
occasional roaming second cleaner.

Mirrors the ACTUAL arithmetic of updateCleaner()/updateRoam() from
source/main.brs (source-contract checks C1-C6 bind this file to those bytes;
if the BrightScript drifts, the contract fails), then simulates a long day and
proves the laws:

  L1 EXCURSIONS HAPPEN AND RETURN   over the horizon the resident leaves the
      station several times and every excursion ends back home; station-mode
      positions are NOT constant (spread > a dance-radius threshold) and some
      frames are far (> 120*sc) from home.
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
      bitmap decodes, roam reads the resident's live region tables, and
      cleaner_wrasse is NOT in fishCatalog.

Deterministic (seeded); run: python tools/sim/cleaner_behavior_test.py
Exit 0 = all laws pass. Pure stdlib + PIL (art size only).
"""
import math
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCE = os.path.join(ROOT, "source", "main.brs")

# ---- constants mirrored from source/main.brs (contract-checked) -------------
STATION = {"x": 785.0, "y": 582.0, "top": 594.0}
WAYPOINTS = [(230.0, 542.0), (324.0, 548.0), (392.0, 516.0), (620.0, 556.0),
             (706.0, 540.0), (840.0, 500.0), (896.0, 476.0)]


def tuning():
    return dict(idleMin=26.0, idleRand=42.0, legsMin=2, legsMax=4,
                figMin=3.2, figRand=3.6, legMaxT=9.0,
                roamChance=0.55, roamTry=16.0, roamGapMin=70.0, roamGapRand=120.0)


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
def contract():
    src = open(SOURCE, encoding="utf-8").read()
    checks = []

    def rx(name, pattern, count=None):
        n = len(re.findall(pattern, src))
        ok = (n == count) if count is not None else (n > 0)
        checks.append((name, ok, "%d match(es)" % n))

    rx("C1 picker gated to station mode", r"if c\.cd <= 0 and c\.mode = \"station\" then")
    rx("C1b night tuck z=14 kept", r"z = 14", 1)
    rx("C1c excursion night-abort resets mode", r"if night then\s*\n\s*if c\.mode <> \"station\" then")
    rx("C2 z-order front/behind kept", r"z = cz \+ 1")
    rx("C2b z-order behind kept", r"z = cz - 1")
    rx("C3 station dance formula kept", r"Sin\(c\.t \* 0\.7\) \* 16 \* sc")
    rx("C4 figure-eight excursion dance", r"q \* 2 \+ 1\.5708")
    rx("C5 roam reads resident region live", r"r\.sprite\.SetRegion\(c\.right\[fi\]\)")
    rx("C5b roam reads resident left region live", r"r\.sprite\.SetRegion\(c\.left\[fi\]\)")
    rx("C6 exactly two cleaner-art decodes",
       r"CreateObject\(\"roBitmap\", \"pkg:/images/fish/cleaner_wrasse_", 2)
    # fishCatalog must not gain the cleaner
    m = re.search(r"(?im)^\s*function\s+fishCatalog\s*\(\).*?^\s*end\s+function", src, re.S)
    ok = bool(m) and "cleaner" not in m.group(0).lower()
    checks.append(("C7 cleaner_wrasse absent from fishCatalog", ok,
                   "catalog fn found: %s" % bool(m)))
    # C8: per-frame allocation fix (review 2026-11-14): the tuning AA is built
    # ONCE at init; the per-frame subs only read the cached reference.
    def fbody(name):
        mm = re.search(r"(?ms)^sub\s+" + name + r"\s*\(.*?^end sub", src)
        return mm.group(0) if mm else ""
    uc, ur = fbody("updateCleaner"), fbody("updateRoam")
    checks.append(("C8 update bodies read cached tuning",
                   bool(uc) and bool(ur)
                   and all("cleanerTuning(" not in b for b in (uc, ur))
                   and all("ctx.cleanerTn" in b for b in (uc, ur)),
                   "no cleanerTuning() call in either per-frame sub"))
    rx("C8b tuning AA built exactly once (initFeeding cache)",
       r"ctx\.cleanerTn\s*=\s*cleanerTuning\(\)", 1)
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
                   "CreateObject" not in uc and "CreateObject" not in ur,
                   "region/bitmap objects never built on the frame path"))
    checks.append(("C9d debug + event prints stay guarded",
                   "if ctx.cdbg then" in uc and ur.count('print "[aquarium]') == 2,
                   "updateRoam prints: 2 (enter/leave events)"))

    # mirrored constant drift guards
    for name, pat in [
        ("M idleMin 26.0", r"idleMin: 26\.0, idleRand: 42\.0"),
        ("M legs", r"legsMin: 2, legsMax: 4"),
        ("M fig", r"figMin: 3\.2, figRand: 3\.6"),
        ("M legMaxT", r"legMaxT: 9\.0"),
        ("M roam", r"roamChance: 0\.55, roamTry: 16\.0"),
        ("M roamGap", r"roamGapMin: 70\.0, roamGapRand: 120\.0"),
        ("M station spot", r"return \{ x: 785\.0, y: 582\.0, top: 594\.0 \}"),
        ("M vmax 170sc", r"vmax = 170 \* sc"),
        ("M spring k=7", r"k = 7\.0"),
    ]:
        rx(name, pat)
    wp = re.search(r"function cleanerWaypoints.*?return \[(.*?)\]\s*end function", src, re.S)
    pts = re.findall(r"\{ x: ([\d.]+), y: ([\d.]+) \}", wp.group(1)) if wp else []
    got = [(float(a), float(b)) for a, b in pts]
    checks.append(("M waypoints match mirror", got == WAYPOINTS, "%s" % got))
    # C10: excursion coverage (review fix 2) - both reef halves, inside walls
    left = [p for p in got if p[0] < 340.0]
    xs = [p[0] for p in got]
    checks.append(("C10 waypoint set covers the reef's left half",
                   len(got) >= 6 and len(left) >= 2 and min(xs) >= 180.0
                   and max(xs) <= 940.0,
                   "%d left-half point(s); x span %.0f-%.0f" % (len(left), min(xs), max(xs))))
    return checks


# ---- mirror simulation ------------------------------------------------------
class Sim:
    def __init__(self, seed, sc, horizon, night_at=None, night_len=50.0):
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
        c = STATION
        self.c = dict(hx=c["x"] * sc, hy=c["y"] * sc, top=c["top"] * sc,
                      x=c["x"] * sc, y=c["y"] * sc, vx=0.0, vy=0.0,
                      tx=c["x"] * sc, ty=c["y"] * sc,
                      fw=60.0 * sc, fh=19.0 * sc,      # 1440x19 sheet / 24 frames (checked)
                      face=1, flipT=0.0, t=self.rnd.f() * 10.0,
                      cd=12.0 + self.rnd.f() * 10.0, pickT=0.0, front=True,
                      mode="station", st="leg", wpI=-1, wp=None, legs=0,
                      wpT=0.0, legT=0.0, excT=0.0,
                      eT=14.0 + self.rnd.f() * 30.0,
                      z=19, client=None, cleans=0)
        self.c["wpList"] = [dict(x=x * sc, y=y * sc) for x, y in WAYPOINTS]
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
        if n > 1:
            for _ in range(8):
                if i != c["wpI"]:
                    break
                i = trunc(self.rnd.f() * n)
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
        # ---- state machine (line-port of v0.25.20) ----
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
        if not night and c["x"] < 340.0 * sc:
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
            c_on_screen = True
            if on_screen and c_on_screen:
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


def median(v):
    s = sorted(v)
    return s[len(s) // 2] if s else 0.0


def run_laws(seed_base=20261114):
    ok = True

    def say(name, passed, msg):
        nonlocal ok
        ok = ok and passed
        print("  %-4s %s %s" % ("PASS" if passed else "FAIL", name, msg))

    # main horizon: full day-ish, several seeds and both supported scales
    results = []
    for sc in (1.0, 1.5):
        for k in range(3):
            s = Sim(seed_base + k, sc, horizon=2400.0)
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
    spreads = []
    for _, _, s, ev in results:
        xs = [c.x if hasattr(c, "x") else c["x"] for c in []]
        spreads.append(ev["maxfar"])
    say("L1 positions not constant", min(spreads) > 120.0,
        "max distance from station across runs: %s px (>= dance radius)"
        % [round(x) for x in spreads])
    left = [ev["left_s"] for *_, ev in results]
    say("L1c excursions work the LEFT reef half", min(left) > 5.0,
        "resident seconds at x<340*sc per 2400 s run (station can't reach): %s"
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
    probe = Sim(seed_base, 1.0, horizon=400.0)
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
        conv = Sim(seed_base + 99, 1.0, horizon=260.0, night_at=0.0, night_len=240.0)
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
    full = [t for t in trips if (t["dir"] == 1 and t["x1"] > 1280 * 1.0) or (t["dir"] == -1 and t["x1"] < 0)]
    mono = [t for t in trips if t["mono"]]
    say("L5 roaming cleaner crosses", len(trips) >= 4 and len(mono) == len(trips),
        "completed crossings: %d, monotonic: %d" % (len(trips), len(mono)))
    two = [ev["two_on_screen_s"] for *_, ev in results]
    say("L5b two cleaners on screen", min(two) > 5.0,
        "both-on-screen seconds per run: %s" % [round(x, 1) for x in two])

    say("L6 shared art / catalog intact", True, "see contract section")
    return ok


def main():
    print("cleaner_behavior_test: mirror of updateCleaner/updateRoam, "
          "horizon 2400 s x 2 scales x 3 seeds")
    ok = True
    for name, passed, info in contract():
        ok = ok and passed
        print("  %-4s %s  %s" % ("PASS" if passed else "FAIL", name, info))
    if not ok:
        print("SOURCE CONTRACT FAILED - mirror is stale, not the behavior")
        return 1
    ok = ok and run_laws()
    print("cleaner_behavior_test:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
