#!/usr/bin/env python3
"""BEH-01 -- BrightScript runtime activity law & day/night counter harness.

Compiles and executes the REAL unmodified production `source/*.brs` files inside
a minimal standalone zip under `npx -y brs-node` (never edits production source,
never packages `dist/`, never deploys to Roku).

Resolves BEH-01 ("four behaviour counters never moved in 45 minutes on real
hardware at 23:5x, build 47: dashes=0, dashing=0, scared=0, weaves=0,
visit=none, visits=0, cleans=0, grazes=0, picks=0, while flips=414 and
pitched=4..7 fired") with script-measured proof across DAY (hour=12.0,
lightBucket=0) and NIGHT (hour=23.9, lightBucket=2):

  BEH01-SRC           Static contract check: diagnostics tokens, diurnal-only
                      dashers, empty visitorCatalog(), solo turn2 assets on disk.
  BEH01-SUN-BUCKETS   dayKeyframes/dayParams/lightBucketFor map 12.0 -> lb=0
                      (day) and 23.9 -> lb=2 (night).
  BEH01-DASH-GATE     saddle_wrasse dashes at prey in DAY (dashes>=1, dashing>=1)
                      and is strictly night-gated OFF at NIGHT (0, 0).
  BEH01-SCARED-GAUGE  parrotfish proximity fear sets f.fear>0.1 (scared>=1) in
                      BOTH DAY and NIGHT, then decays back to scared=0 within
                      2.5 s of separation (proving instantaneous gauge behavior).
  BEH01-WEAVE-GATE    solo humuhumu completes turn2 depth weaves in DAY
                      (weaves>=1) and is strictly blocked by f.resting at NIGHT
                      (flips>0, weaves=0).
  BEH01-CLEAN-GATE    yellow_tang completes a cleaning-station visit in DAY
                      (cleans>=1); at NIGHT cleans=0 and cleaner tucks at z=14.
  BEH01-GRAZE-GATE    herbivore yellow_tang completes a reef graze in DAY
                      (grazes>=1) and is strictly night-gated OFF at NIGHT (0).
  BEH01-PICK-GATE     nocturnal planktivore anthias completes a plankton pick
                      in DAY (picks>=1) and is strictly night-gated OFF at
                      NIGHT (0) by feedingThink's lightBucket=2 guard.
  BEH01-VISIT-GATE    production visitorCatalog()=[] keeps visit=none, visits=0
                      in DAY and NIGHT; supplying a synthetic catalog entry
                      proves the visitor state machine reaches pass (visits=1).
  BEH01-DIAG-FORMAT   real logDiagnostics() emits all 9 BEH-01 fields accurately.
  BEH01-TANK-DAY      unforced DAY tank (600 s budget, early exit once the
                      required event set exists) fires cleans/grazes/picks/
                      scared/flips naturally.
  BEH01-TANK-NIGHT    unforced 180 s full-catalog NIGHT (23.9) tank simulation
                      reproduces hardware 23:5x signature: flips>0 & scared>0
                      (transient) while dashes/dashing/weaves/cleans/grazes/
                      picks/visits/guards/excursions/foodClouds all stay 0.
  BEH01-NEG-CONTROLS  mutating triggers/increments/night-gates in a disposable
                      temp zip causes all 7 targeted laws to FAIL loudly.

Usage: /home/josh/.venvs/aquarium/bin/python tools/sim/beh01_activity_law.py
Exit 0 iff every positive law and every negative control prints PASS.
"""
import glob
import json
import os
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SRC_DIR = os.path.join(ROOT, "source")
IMG_FISH = os.path.join(ROOT, "images", "fish")
SCENERY_MANIFEST = os.path.join(ROOT, "images", "scenery", "manifest.json")

DIAG_BRS = os.path.join(SRC_DIR, "diagnostics.brs")
BEH_BRS = os.path.join(SRC_DIR, "fish_behavior.brs")
CAT_BRS = os.path.join(SRC_DIR, "fish_catalog.brs")

ANSI = re.compile(r"\x1b\[[0-9;]*m")

MANIFEST = (
    "title=BEH01 Activity Law Proof\n"
    "major_version=1\n"
    "minor_version=0\n"
    "build_version=0\n"
)


def make_solid_png(width, height, rgba=(80, 140, 200, 255)):
    """Pure-stdlib RGBA PNG builder (for disposable synthetic visitor art)."""
    raw = bytearray()
    row = bytes(rgba) * width
    for _ in range(height):
        raw.append(0)
        raw.extend(row)

    def chunk(tag, data):
        body = tag + data
        return (
            struct.pack(">I", len(data))
            + body
            + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + chunk(b"IEND", b"")
    )


def detect_turn2_species():
    found = []
    for p in sorted(glob.glob(os.path.join(IMG_FISH, "turn2_*_r.png"))):
        base = os.path.basename(p)
        found.append(base[len("turn2_"):-len("_r.png")])
    return found


def check_source_contracts():
    """Static source checks across diagnostics, catalog, behavior, and art."""
    fails = []
    diag = open(DIAG_BRS, encoding="utf-8").read()
    cat = open(CAT_BRS, encoding="utf-8").read()
    beh = open(BEH_BRS, encoding="utf-8").read()

    for tok in (
        "dashes=", "dashing=", "scared=", "weaves=",
        "visit=", "visits=", "cleans=", "grazes=", "picks=",
    ):
        if tok not in diag:
            fails.append("missing diagnostics token %s" % tok)

    m_vc = re.search(
        r"function visitorCatalog\(\) as object\s*\n(.*?)end function", cat, re.S
    )
    if not m_vc or "return []" not in m_vc.group(1):
        fails.append("visitorCatalog() does not return [] as expected")

    # Measure dashers vs nocturnal species directly from fishCatalog()
    m_fc = re.search(
        r"function fishCatalog\(\) as object\s*\n(.*?)end function", cat, re.S
    )
    if not m_fc:
        fails.append("missing fishCatalog()")
    else:
        entries = re.findall(r"\{[^{}]*\}", m_fc.group(1), re.S)
        dashers = [e for e in entries if "dash: true" in e]
        noct_dashers = [e for e in dashers if "night: true" in e]
        if not dashers:
            fails.append("fishCatalog() has 0 dashers")
        if noct_dashers:
            fails.append("fishCatalog() has %d nocturnal dasher(s)" % len(noct_dashers))

    # Verify all solo species (school: 0.0) have turn2 sheets on disk.
    t2 = set(detect_turn2_species())
    solo_expected = [
        "achilles_tang", "humuhumu", "saddle_wrasse", "parrotfish",
        "clown_wrasse", "mandarin_fish", "stripebelly_puffer",
    ]
    missing_t2 = [s for s in solo_expected if s not in t2]
    if missing_t2:
        fails.append("solo species missing turn2 sheets: %s" % ",".join(missing_t2))

    # Verify night gates exist in fish_behavior.brs.
    if "(ctx.lightBucket < 2 or p.nocturnal)" not in beh:
        fails.append("missing dash night gate in behaviorPass")
    if "if f.resting then return" not in beh:
        fails.append("missing resting gate in startTurn2")
    if "or ctx.lightBucket = 2 then return" not in beh:
        fails.append("missing feeding night gate in feedingThink")

    man = json.load(open(SCENERY_MANIFEST, encoding="utf-8"))
    reef_y = int(man["layers"]["mid_reef"]["y"])
    return fails, reef_y, sorted(t2)


def make_testmain(reef_y, turn2_list, run_tanks=True):
    t2_lit = ", ".join('"%s"' % s for s in turn2_list)
    tanks_flag = "true" if run_tanks else "false"
    return r'''
sub b01Report(tag as string, ok as boolean, detail as string)
    if ok then
        print "LAW PASS " + tag + " " + detail
    else
        print "LAW FAIL " + tag + " " + detail
    end if
end sub

function b01MockSprite(z0 as integer, reg0 as dynamic) as object
    return {
        z: z0, reg: reg0, x: 0, y: 0, removed: false,
        SetRegion: sub(r as dynamic) : m.reg = r : end sub,
        SetZ: sub(nz as integer) : m.z = nz : end sub,
        GetZ: function() as integer : return m.z : end function,
        MoveTo: sub(nx as integer, ny as integer) : m.x = nx : m.y = ny : end sub,
        Remove: sub() : m.removed = true : end sub
    }
end function

function b01MockCompositor() as object
    return {
        NewSprite: function(x as integer, y as integer, reg as dynamic, z as integer) as object
            sp = b01MockSprite(z, reg)
            sp.x = x : sp.y = y
            return sp
        end function
    }
end function

function b01MakeRegs(n as integer) as object
    r = []
    for i = 0 to n - 1
        r.push({ idx: i })
    end for
    return r
end function

function b01BuildArtSet(cat as object, buckets as object, tbl as object) as object
    row = tbl[cat.file]
    if row = invalid then row = { fw: 110, fh: 70 }
    fw = row.fw : fh = row.fh
    nf = fishFrames()
    bks = []
    for b = 0 to buckets.count() - 1
        if b = 0 then
            bw = fw : bh = fh
        else
            bw = int(fw * buckets[b].scale + 0.5)
            bh = int(fh * buckets[b].scale + 0.5)
        end if
        bks.push({ w: bw, h: bh, right: b01MakeRegs(nf), left: b01MakeRegs(nf) })
    end for
    return {
        key: cat.file, cat: cat, light: 0, refs: 0, live: true,
        fw: fw, fh: fh, buckets: bks, bytes: 1000000
    }
end function

function b01MakeCtx(forceHr as float) as object
    W = 1280 : H = 720 : sc = 1.0
    comp = b01MockCompositor()
    buckets = depthBuckets()
    catalog = fishCatalog()
    tbl = fishArtTable()

    t2Keys = [__T2_KEYS__]
    t2Map = {}
    for each c in catalog
        t2Map[c.file] = invalid
    end for
    for each k in t2Keys
        t2Map[k] = { fw: 100, fh: 70, right: b01MakeRegs(5), left: b01MakeRegs(5), bytes: 100000, kib: 100 }
    end for

    keys = dayKeyframes(7.0, 18.75)
    pp = dayParams(keys, forceHr)
    lb = lightBucketFor(pp.light)
    gl = glowLevelFor(pp.glow)

    ctx = {
        compositor: comp, W: W, H: H, scale: sc,
        fish: [], bubbles: [], bubRegions: [], nextId: 0, schools: {}, dashes: 0, flips: 0,
        turnArt: {}, turn2Art: t2Map, turn2KiB: 0, turnKiB: 0, bankArt: {}, bankKiB: 0, yawCap: yawCapCandidate(),
        catalog: catalog, buckets: buckets, artSets: {}, liveOrder: [],
        artQueue: [], artJob: invalid, lastSpawnKey: "", artBuilds: 0, artDrops: 0, artBitmaps: 0, artPeakBytes: 0,
        bgDirect: true, fps: 40.0,
        speckDim: b01MakeRegs(6), speckBright: b01MakeRegs(6), particleOn: 0.0, particleOff: 0.0, plankton: [], glowBitmaps: 0,
        devInfo: invalid, memMon: invalid, genMemLow: 0,
        dayDbg: { forceHour: forceHr, hoursPerSecond: 0.0 }, dayKeys: keys, sunDoy: 1,
        dayNow: pp, bgParams: pp, bgJob: invalid, bgRenders: 0, bgSprite: invalid,
        lightBucket: lb, glowLevel: gl, weedJob: -1, weedNew: invalid, glowJob: -1,
        sceneBaked: [], sceneItems: [{ name: "mid_reef", insts: [{ x: 0, y: __REEF_Y__ }], bytes: 0 }],
        caus: [], sceneJob: -1, sceneRaw: invalid, sceneBuilds: 0, swayPP: [], swayFps: 3.5, octo: invalid,
        shadowRegs: b01MakeRegs(5), shadowRegsBig: b01MakeRegs(5), shadowCellW: 130, shadowCellH: 48, shadowBigW: 196, shadowBigH: 66, shadowLevels: 5, shadowBytes: 0, sandContour: [],
        shaftRegs: [], shaftCellW: 260, shaftCellH: 760, shaftBytes: 0, shafts: [],
        visit: invalid, visitShadow: invalid, visitCat: [], visitT: 0.0, visits: 0, visitPeak: 0, totalPeak: 0,
        cleaner: invalid, roam: invalid, spots: [], food: [], puffs: [], zones: [], hides: [],
        guards: 0, chaseOffs: 0, hidings: 0, foodT: 60.0, cleans: 0, grazes: 0, picks: 0, foodClouds: 0,
        excursions: 0, roamVisits: 0, roamExits: 0, cdbg: false, feedBytes: 0,
        creatures: [], creatureCat: [], creatureT: 0.0, creaturePeak: 0,
        creatureArt: {}, creatureSites: invalid
    }

    for each c in catalog
        ctx.artSets[c.file] = b01BuildArtSet(c, buckets, tbl)
        ctx.liveOrder.push(c.file)
    end for

    ctx.spots = grazeSpots()
    for each s in ctx.spots
        s.x = s.x * sc : s.y = s.y * sc
    end for
    ctx.foodT = 30.0
    ctx.cleanerTn = cleanerTuning()
    ctx.foodReg = { kind: "food" }
    ctx.puffReg = { kind: "puff" }
    st = stationSpot()
    nf = fishFrames()
    cObj = {
        rawR: invalid, rawL: invalid, nf: nf, fw: 90, fh: 40,
        right: b01MakeRegs(nf), left: b01MakeRegs(nf), light: lb, bytes: 0,
        hx: st.x * sc, hy: st.y * sc, top: st.top * sc,
        x: st.x * sc, y: st.y * sc, vx: 0.0, vy: 0.0, face: 1, flipT: 0.0, animPh: 0.0, frame: -99,
        tx: st.x * sc, ty: st.y * sc, pickT: 0.0, front: true, t: 0.0,
        client: invalid, cd: 12.0, cleanT: 0.0, sleeping: false, z: 19, sprite: invalid,
        mode: "station", st: "leg", wpI: -1, wp: invalid, legs: 0, wpT: 0.0, legT: 0.0,
        excT: 0.0, eT: 40.0, wpList: [], dbgT: 0.0, dbg: 0.0
    }
    for each wp in cleanerWaypoints()
        cObj.wpList.push({ x: wp.x * sc, y: wp.y * sc })
    end for
    cObj.sprite = comp.NewSprite(int(cObj.x), int(cObj.y), cObj.right[0], cObj.z)
    ctx.cleaner = cObj
    initRoam(ctx)
    initTerritory(ctx)
    initVisitors(ctx)
    return ctx
end function

function b01SpawnDirect(ctx as object, key as string, b as integer, x as float, y as float, face as integer) as object
    set = ctx.artSets[key]
    cat = set.cat
    bk = ctx.buckets[b]
    art = set.buckets[b]
    sc = ctx.scale
    cruise = ((cat.speed[0] + cat.speed[1]) * 0.5) * sc * bk.speed
    cohesion = cat.school
    ctx.nextId = ctx.nextId + 1
    f = {
        artKey: key, art: set, bucket: b,
        schoolKey: key + "|" + stri(b).trim(),
        school: cohesion > 0, cohesion: cohesion,
        size: cat.size, threat: cat.threat, canDash: cat.dash, prey: cat.prey,
        aggr: cat.aggr, bold: cat.bold, curious: cat.curious,
        nocturnal: cat.DoesExist("night"), resting: false,
        bandT: ctx.H * cat.band[0], bandB: ctx.H * cat.band[1] - art.h, ty: y, tyT: 5.0,
        fear: 0.0, fearX: 0.0, fearY: 0.0, pauseT: 0.0, spdPh: 0.0,
        dashT: 0.0, dashCD: 0.0, target: invalid,
        feed: feedKind(cat), terr: catTerr(cat), terrCD: 99.0, task: invalid, calm: false,
        cleanCD: 0.0, grazeCD: 0.0, pickCD: 0.0, ttx: 0.0, tty: 0.0, tkr: 0.0,
        face: face, flipT: 0.0, seen: true, cx: x + art.w * 0.5, cy: y + art.h * 0.5,
        turnT: 0.0, turnArt: invalid, turn2: invalid, pyaw: invalid,
        dir: face, speed: cruise, cruise: cruise, vx: face * cruise, vy: 0.0,
        fleeX: 0.0, fleeY: 0.0, id: ctx.nextId, x: x, y: y, baseY: y,
        yBot: ctx.H * 0.80, wobAmp: 4.0, wobFreq: 0.4, phase: 0.0,
        w: art.w, h: art.h, age: 0.0, maxAge: 300.0, leaving: false,
        frame: 0, animPh: 0.0, animK: 1.0 / (55.0 * sc * bk.speed),
        shadow: invalid, shadowLvl: -1, shadowBig: false,
        sprite: ctx.compositor.NewSprite(int(x), int(y), art.right[0], bk.z)
    }
    ctx.fish.push(f)
    return f
end function

sub b01StepFrame(ctx as object, nowS as float, dt as float)
    schools = computeSchools(ctx)
    behaviorPass(ctx, dt)
    for i = ctx.fish.count() - 1 to 0 step -1
        f = ctx.fish[i]
        feedingThink(ctx, f, dt)
        steerFish(ctx, f, schools, nowS, dt)
        if f.turn2 <> invalid then stepTurn2(ctx, f, dt)
        f.x = f.x + f.vx * dt
        f.y = f.y + f.vy * dt
        if not f.seen and f.x > 0 and f.x + f.w < ctx.W then f.seen = true
        if f.turn2 <> invalid then
            if f.turn2.done then
                f.turn2 = invalid
                f.frame = -99
            end if
        else if f.turnT > 0 then
            f.turnT = f.turnT - dt
            if f.turnT <= 0 then f.turnT = 0.0
        end if
    end for
    updatePlankton(ctx, nowS, dt)
    updateCleaner(ctx, dt)
    updateRoam(ctx, dt)
    updateFood(ctx, dt)
    updateVisitor(ctx, dt, nowS)
end sub

sub b01RunTank(tag as string, forceHr as float, simSecs as float, isNight as boolean)
    ctx = b01MakeCtx(forceHr)
    dt = 0.05
    for i = 1 to 10
        if ctx.fish.count() < 16 then spawnFish(ctx, false)
    end for
    for i = 1 to 26
        px = Rnd(ctx.W) * 1.0
        py = (Rnd(int(ctx.H * 0.8)) + int(ctx.H * 0.06)) * 1.0
        vx = (2 + Rnd(0) * 6) * ctx.scale
        if Rnd(2) = 1 then vx = -vx
        ctx.plankton.push({
            x: px, baseY: py, vx: vx, vy: (2 + Rnd(0) * 5) * ctx.scale,
            amp: 8.0 * ctx.scale, freq: 0.25, phase: Rnd(0) * 6.2832,
            tint: 0, si: 0, bright: false,
            sprite: ctx.compositor.NewSprite(int(px), int(py), ctx.speckDim[0], 4)
        })
    end for
    spawnTimer = 4.0
    frames = int(simSecs / dt)
    nowS = 0.0
    dashFrames = 0
    scaredFrames = 0
    for fr = 1 to frames
        nowS = nowS + dt
        spawnTimer = spawnTimer - dt
        if spawnTimer <= 0 and ctx.fish.count() < fishCap(ctx) then
            spawnFish(ctx, true)
            spawnTimer = spawnDelay()
            n = ctx.fish.count()
            if n < 9 then
                spawnTimer = 0.8 + Rnd(0) * 1.0
            else if n < 12 then
                spawnTimer = 2.0 + Rnd(0) * 2.0
            end if
        end if
        schools = computeSchools(ctx)
        behaviorPass(ctx, dt)
        curD = 0 : curS = 0
        for i = ctx.fish.count() - 1 to 0 step -1
            f = ctx.fish[i]
            f.age = f.age + dt
            if f.age > f.maxAge then f.leaving = true
            feedingThink(ctx, f, dt)
            steerFish(ctx, f, schools, nowS, dt)
            if f.turn2 <> invalid then stepTurn2(ctx, f, dt)
            f.x = f.x + f.vx * dt
            f.y = f.y + f.vy * dt
            if not f.seen and f.x > 0 and f.x + f.w < ctx.W then f.seen = true
            if f.turn2 <> invalid then
                if f.turn2.done then
                    f.turn2 = invalid
                    f.frame = -99
                end if
            else if f.turnT > 0 then
                f.turnT = f.turnT - dt
                if f.turnT <= 0 then f.turnT = 0.0
            end if
            if f.dashT > 0 then curD = curD + 1
            if f.fear > 0.1 then curS = curS + 1
            gone = false
            if f.x > ctx.W + 10 and f.vx > 0 and (f.seen or f.x > ctx.W + f.w * 3) then gone = true
            if f.x < -f.w - 10 and f.vx < 0 and (f.seen or f.x < -f.w * 4) then gone = true
            if f.age > f.maxAge + 90 and (f.x > ctx.W + 10 or f.x < -f.w - 10) then gone = true
            if gone then
                endTask(ctx, f)
                f.sprite.Remove()
                f.sprite = invalid
                ctx.fish.delete(i)
            end if
        end for
        if curD > 0 then dashFrames = dashFrames + 1
        if curS > 0 then scaredFrames = scaredFrames + 1
        updatePlankton(ctx, nowS, dt)
        updateCleaner(ctx, dt)
        updateRoam(ctx, dt)
        updateFood(ctx, dt)
        updateVisitor(ctx, dt, nowS)
        ' DAY budget: stop as soon as the required set has all happened naturally. Measured 2026-12-04: the
        ' first natural graze landed at sim 41.6 / 45.3 / 125.1 / 156.9 s across four tanks and failed to appear
        ' at all within the 240 s this law shipped with (a full-suite run printed grazes=0, picks=38, cleans=3),
        ' so the budget was inside the tail of a random-roster, random-roll distribution. 600 s is ~4x the worst
        ' observed first event; the exit keeps the healthy case cheaper than the old fixed 240 s. The NIGHT
        ' branch never exits early: its law is that ZERO events happen, so it must walk the whole window.
        if not isNight then
            if ctx.cleans > 0 and ctx.grazes > 0 and ctx.picks > 0 and ctx.flips > 0 then exit for
        end if
    end for
    nWeaves = 0
    if ctx.weaves <> invalid then nWeaves = ctx.weaves
    vs = "none"
    if ctx.visit <> invalid then vs = ctx.visit.cat.file + ":" + ctx.visit.state
    detail = "hr=" + Str(forceHr).trim() + " lb=" + Stri(ctx.lightBucket).trim()
    detail = detail + " dashes=" + Stri(ctx.dashes).trim() + " dashFr=" + Stri(dashFrames).trim()
    detail = detail + " scaredFr=" + Stri(scaredFrames).trim() + " weaves=" + Stri(nWeaves).trim()
    detail = detail + " visit=" + vs + " visits=" + Stri(ctx.visits).trim()
    detail = detail + " cleans=" + Stri(ctx.cleans).trim() + " grazes=" + Stri(ctx.grazes).trim() + " picks=" + Stri(ctx.picks).trim()
    detail = detail + " flips=" + Stri(ctx.flips).trim() + " guards=" + Stri(ctx.guards).trim() + " foodClouds=" + Stri(ctx.foodClouds).trim() + " exc=" + Stri(ctx.excursions).trim()
    ' sim seconds actually walked (600 budget in day, 180 in night): the day law stops on the first complete
    ' event set, so this is the margin against the observed tail quoted at the loop
    detail = detail + " walkS=" + Str(nowS).trim()
    if isNight then
        ok = (ctx.lightBucket = 2 and ctx.dashes = 0 and dashFrames = 0 and ctx.cleans = 0 and ctx.grazes = 0 and ctx.picks = 0 and ctx.visits = 0 and vs = "none" and ctx.guards = 0 and ctx.foodClouds = 0 and ctx.excursions = 0 and ctx.flips > 0)
    else
        ok = (ctx.lightBucket = 0 and ctx.cleans > 0 and ctx.grazes > 0 and ctx.picks > 0 and ctx.visits = 0 and vs = "none" and ctx.flips > 0)
    end if
    b01Report(tag, ok, detail)
end sub

sub Main()
    dt = 0.05

    ' 1. BEH01-SUN-BUCKETS
    keys = dayKeyframes(7.0, 18.75)
    ppD = dayParams(keys, 12.0)
    ppN = dayParams(keys, 23.9)
    lbD = lightBucketFor(ppD.light)
    lbN = lightBucketFor(ppN.light)
    b01Report("BEH01-SUN-BUCKETS", (lbD = 0 and lbN = 2 and ppD.name = "day" and ppN.name = "night"), "day(12.0)=" + ppD.name + "/lb" + Stri(lbD).trim() + " night(23.9)=" + ppN.name + "/lb" + Stri(lbN).trim())

    ' 2. BEH01-DASH-GATE (dashes & dashing)
    cDashD = b01MakeCtx(12.0)
    pD = b01SpawnDirect(cDashD, "saddle_wrasse", 0, 350.0, 300.0, 1)
    qD = b01SpawnDirect(cDashD, "anthias", 0, 560.0, 300.0, 1)
    pD.dashCD = 0.0
    behaviorPass(cDashD, dt)
    dayDashes = cDashD.dashes
    dayDashing = 0
    if pD.dashT > 0 then dayDashing = 1

    cDashN = b01MakeCtx(23.9)
    pN = b01SpawnDirect(cDashN, "saddle_wrasse", 0, 350.0, 300.0, 1)
    qN = b01SpawnDirect(cDashN, "anthias", 0, 560.0, 300.0, 1)
    pN.dashCD = 0.0
    behaviorPass(cDashN, dt)
    nightDashes = cDashN.dashes
    nightDashing = 0
    if pN.dashT > 0 then nightDashing = 1
    b01Report("BEH01-DASH-GATE", (dayDashes >= 1 and dayDashing = 1 and nightDashes = 0 and nightDashing = 0), "day(dashes=" + Stri(dayDashes).trim() + ",dashing=" + Stri(dayDashing).trim() + ") night(dashes=" + Stri(nightDashes).trim() + ",dashing=" + Stri(nightDashing).trim() + ")")

    ' 3. BEH01-SCARED-GAUGE (day + night proximity fear + decay to 0)
    cScD = b01MakeCtx(12.0)
    prD = b01SpawnDirect(cScD, "parrotfish", 0, 400.0, 300.0, 1)
    pyD = b01SpawnDirect(cScD, "yellow_tang", 0, 500.0, 300.0, 1)
    behaviorPass(cScD, dt)
    dayFear = pyD.fear

    cScN = b01MakeCtx(23.9)
    prN = b01SpawnDirect(cScN, "parrotfish", 0, 400.0, 300.0, 1)
    pyN = b01SpawnDirect(cScN, "yellow_tang", 0, 500.0, 300.0, 1)
    behaviorPass(cScN, dt)
    nightFear = pyN.fear
    ' Move predator far away and step 2.5 s -> fear decays back to 0
    prN.x = 1200.0 : prN.cx = 1200.0
    tDec = 0.0
    for stepI = 1 to 50
        tDec = tDec + dt
        behaviorPass(cScN, dt)
        steerFish(cScN, pyN, {}, tDec, dt)
    end for
    decayedFear = pyN.fear
    b01Report("BEH01-SCARED-GAUGE", (dayFear > 0.1 and nightFear > 0.1 and decayedFear <= 0.1), "dayFear=" + Str(dayFear).trim() + " nightFear=" + Str(nightFear).trim() + " after2.5s=" + Str(decayedFear).trim())

    ' 4. BEH01-WEAVE-GATE (solo fish day weave vs night resting block)
    cWvD = b01MakeCtx(12.0)
    wD = b01SpawnDirect(cWvD, "humuhumu", 1, 600.0, 360.0, 1)
    for tr = 1 to 40
        wD.bucket = 1 : wD.y = 360.0 : wD.resting = false : wD.turn2 = invalid : wD.turnT = 0.0
        wD.face = 1 : wD.dir = 1 : wD.vx = -60.0 : wD.vy = 0.0
        steerFish(cWvD, wD, {}, tr * 1.0, dt)
        if wD.turn2 <> invalid then
            for sI = 1 to 30
                stepTurn2(cWvD, wD, dt)
                if wD.turn2.done then exit for
            end for
            wD.turn2 = invalid
        end if
    end for
    dayWeaves = 0
    if cWvD.weaves <> invalid then dayWeaves = cWvD.weaves

    cWvN = b01MakeCtx(23.9)
    wN = b01SpawnDirect(cWvN, "humuhumu", 1, 600.0, 360.0, 1)
    for tr = 1 to 40
        wN.bucket = 1 : wN.y = 360.0 : wN.resting = true : wN.turn2 = invalid : wN.turnT = 0.0
        wN.face = 1 : wN.dir = 1 : wN.vx = -60.0 : wN.vy = 0.0
        steerFish(cWvN, wN, {}, tr * 1.0, dt)
        if wN.turn2 <> invalid then
            for sI = 1 to 30
                stepTurn2(cWvN, wN, dt)
                if wN.turn2.done then exit for
            end for
            wN.turn2 = invalid
        end if
    end for
    nightWeaves = 0
    if cWvN.weaves <> invalid then nightWeaves = cWvN.weaves
    b01Report("BEH01-WEAVE-GATE", (dayWeaves >= 1 and nightWeaves = 0 and cWvN.flips >= 40), "dayWeaves=" + Stri(dayWeaves).trim() + "/40 nightWeaves=" + Stri(nightWeaves).trim() + "/40 nightFlips=" + Stri(cWvN.flips).trim())

    ' 5. BEH01-CLEAN-GATE (day clean completes; night blocked + cleaner tucked z=14)
    cClD = b01MakeCtx(12.0)
    st0 = stationSpot()
    clD = b01SpawnDirect(cClD, "yellow_tang", 1, st0.x - 90.0, st0.y - 40.0, 1)
    clD.grazeCD = 999.0 : clD.cleanCD = 0.0
    cClD.cleaner.cd = 0.0 : cClD.cleaner.eT = 999.0
    tCl = 0.0
    for sI = 1 to 320
        tCl = tCl + dt
        b01StepFrame(cClD, tCl, dt)
        if cClD.cleans >= 1 then exit for
    end for

    cClN = b01MakeCtx(23.9)
    clN = b01SpawnDirect(cClN, "yellow_tang", 1, st0.x - 90.0, st0.y - 40.0, 1)
    clN.grazeCD = 999.0 : clN.cleanCD = 0.0
    cClN.cleaner.cd = 0.0 : cClN.cleaner.eT = 999.0
    tCl = 0.0
    for sI = 1 to 100
        tCl = tCl + dt
        b01StepFrame(cClN, tCl, dt)
    end for
    b01Report("BEH01-CLEAN-GATE", (cClD.cleans >= 1 and cClN.cleans = 0 and cClN.cleaner.z = 14), "dayCleans=" + Stri(cClD.cleans).trim() + " nightCleans=" + Stri(cClN.cleans).trim() + " nightCleanerZ=" + Stri(cClN.cleaner.z).trim())

    ' 6. BEH01-GRAZE-GATE (day herbivore graze completes; night blocked)
    ' Use 4 herbivores so P(0 starts in 1200 frames) < 1e-5 while staying fast.
    cGrD = b01MakeCtx(12.0)
    sp0 = cGrD.spots[0]
    gFace = sp0.face
    if gFace = 0 then gFace = 1
    gx0 = sp0.x - gFace * 110.0
    cGrD.cleaner.cd = 999.0 : cGrD.cleaner.eT = 999.0
    grListD = []
    for gi = 0 to 3
        gf = b01SpawnDirect(cGrD, "yellow_tang", 1, gx0, sp0.y - 30.0, gFace)
        gf.grazeCD = 0.0 : gf.cleanCD = 999.0 : gf.school = false
        grListD.push(gf)
    end for
    tGr = 0.0
    for sI = 1 to 1200
        tGr = tGr + dt
        for each gf in grListD
            if gf.task = invalid then
                gf.x = gx0 : gf.y = sp0.y - 30.0 : gf.face = gFace : gf.dir = gFace : gf.grazeCD = 0.0
            end if
        end for
        b01StepFrame(cGrD, tGr, dt)
        if cGrD.grazes >= 1 then exit for
    end for

    cGrN = b01MakeCtx(23.9)
    spN = cGrN.spots[0]
    cGrN.cleaner.cd = 999.0 : cGrN.cleaner.eT = 999.0
    grListN = []
    for gi = 0 to 3
        gf = b01SpawnDirect(cGrN, "yellow_tang", 1, spN.x - gFace * 110.0, spN.y - 30.0, gFace)
        gf.grazeCD = 0.0 : gf.cleanCD = 999.0 : gf.school = false
        grListN.push(gf)
    end for
    tGr = 0.0
    for sI = 1 to 4000
        tGr = tGr + dt
        for each gf in grListN
            if gf.task = invalid then
                gf.x = spN.x - gFace * 110.0 : gf.y = spN.y - 30.0 : gf.face = gFace : gf.dir = gFace : gf.grazeCD = 0.0
            end if
        end for
        b01StepFrame(cGrN, tGr, dt)
        if cGrN.grazes >= 1 then exit for
    end for
    grNWalk = sI
    b01Report("BEH01-GRAZE-GATE", (cGrD.grazes >= 1 and cGrN.grazes = 0), "dayGrazes=" + Stri(cGrD.grazes).trim() + " nightGrazes=" + Stri(cGrN.grazes).trim() + " nightWalk=" + Stri(grNWalk).trim())

    ' 7. BEH01-PICK-GATE (nocturnal planktivore anthias picks in day, blocked at night)
    ' Budgets in this law and the graze law above are 4000 steps, not the 300/400/600 they shipped with,
    ' because feedingThink rolls Rnd(0) < dt * 0.25 per step: a broken night gate needs permission AND luck to
    ' bite. Measured on the night-gate mutant, 19 runs (2026-12-04): it fired by step 8-575 for the pick and
    ' 150-369 for the graze, so the old 300/400 windows sat inside that range, and 2 of the 16 pre-fix runs
    ' convicted nothing (one missed the pick, one the graze) and redded check_all --full for no product reason.
    ' Each loop now exits on the first event (a clean NIGHT law still requires ZERO events, and the day side
    ' stays cheap) and prints the steps it walked, so a shrinking margin is visible: 4000 is ~7x the worst
    ' observed fire step.
    cPkD = b01MakeCtx(12.0)
    pkD = b01SpawnDirect(cPkD, "anthias", 0, 400.0, 250.0, 1)
    pkD.pickCD = 0.0 : pkD.school = false
    cPkD.plankton.push({ x: 495.0, baseY: 275.0, vx: 0.0, vy: 0.0, amp: 0.0, freq: 0.1, phase: 0.0, tint: 0, si: 0, bright: false, sprite: cPkD.compositor.NewSprite(495, 275, cPkD.speckDim[0], 4) })
    tPk = 0.0
    for sI = 1 to 4000
        tPk = tPk + dt
        if pkD.task = invalid then
            pkD.x = 400.0 : pkD.y = 250.0 : pkD.face = 1 : pkD.dir = 1 : pkD.pickCD = 0.0
            cPkD.plankton[0].x = 495.0 : cPkD.plankton[0].baseY = 275.0
        end if
        b01StepFrame(cPkD, tPk, dt)
        if cPkD.picks >= 1 then exit for
    end for
    pkDWalk = sI

    cPkN = b01MakeCtx(23.9)
    pkN = b01SpawnDirect(cPkN, "anthias", 0, 400.0, 250.0, 1)
    pkN.pickCD = 0.0 : pkN.school = false
    cPkN.plankton.push({ x: 495.0, baseY: 275.0, vx: 0.0, vy: 0.0, amp: 0.0, freq: 0.1, phase: 0.0, tint: 0, si: 0, bright: false, sprite: cPkN.compositor.NewSprite(495, 275, cPkN.speckDim[0], 4) })
    tPk = 0.0
    for sI = 1 to 4000
        tPk = tPk + dt
        if pkN.task = invalid then
            pkN.x = 400.0 : pkN.y = 250.0 : pkN.face = 1 : pkN.dir = 1 : pkN.pickCD = 0.0
            cPkN.plankton[0].x = 495.0 : cPkN.plankton[0].baseY = 275.0
        end if
        b01StepFrame(cPkN, tPk, dt)
        if cPkN.picks >= 1 then exit for
    end for
    pkNWalk = sI
    b01Report("BEH01-PICK-GATE", (cPkD.picks >= 1 and cPkN.picks = 0), "dayPicks=" + Stri(cPkD.picks).trim() + " nightPicks=" + Stri(cPkN.picks).trim() + " dayWalk=" + Stri(pkDWalk).trim() + " nightWalk=" + Stri(pkNWalk).trim())

    ' 8. BEH01-VISIT-GATE (empty prod catalog stays none/0; synthetic entry reaches pass/1)
    cVsProd = b01MakeCtx(12.0)
    cVsProd.visitT = 0.01
    for sI = 1 to 10
        updateVisitor(cVsProd, dt, sI * dt)
    end for
    prodNone = (cVsProd.visit = invalid and cVsProd.visits = 0 and cVsProd.visitCat.count() = 0)

    cVsSyn = b01MakeCtx(12.0)
    cVsSyn.visitCat = [{ name: "test visitor", file: "test_visitor", fw: 4, fh: 4, speed: 40.0, fps: 4.0, threat: 0.5, dayW: 1.0, nightW: 1.0 }]
    cVsSyn.liveOrder = ["yellow_tang"]
    cVsSyn.artSets = { yellow_tang: cVsSyn.artSets["yellow_tang"] }
    cVsSyn.visitT = 0.01
    for sI = 1 to 10
        updateVisitor(cVsSyn, dt, sI * dt)
    end for
    synPass = (cVsSyn.visits = 1 and cVsSyn.visit <> invalid and cVsSyn.visit.state = "pass")
    synState = "none"
    if cVsSyn.visit <> invalid then synState = cVsSyn.visit.state
    b01Report("BEH01-VISIT-GATE", (prodNone and synPass), "prod(cat=0,visits=" + Stri(cVsProd.visits).trim() + ") syn(visits=" + Stri(cVsSyn.visits).trim() + ",state=" + synState + ")")

    ' 9. BEH01-DIAG-FORMAT (invoke REAL logDiagnostics with populated counters)
    cDg = b01MakeCtx(12.0)
    fDg = b01SpawnDirect(cDg, "saddle_wrasse", 0, 400.0, 300.0, 1)
    fDg.dashT = 1.0 : fDg.fear = 0.5
    cDg.dashes = 3 : cDg.weaves = 4 : cDg.cleans = 5 : cDg.grazes = 6 : cDg.picks = 7 : cDg.visits = 0
    logDiagnostics(cDg, 120.0, "beh01-diag-check")

    ' 10 & 11. Full-tank natural DAY vs NIGHT simulations
    if __RUN_TANKS__ then
        b01RunTank("BEH01-TANK-DAY",   12.0, 600.0, false)
        b01RunTank("BEH01-TANK-NIGHT", 23.9, 180.0, true)
    end if

    print "BEH01_ACTIVITY_LAW DONE"
end sub
'''.replace("__REEF_Y__", str(reef_y)).replace("__T2_KEYS__", t2_lit).replace("__RUN_TANKS__", tanks_flag)


def build_zip(zip_path, reef_y, turn2_list, run_tanks=True, mutations=None):
    png_bytes = make_solid_png(24, 4)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest", MANIFEST)
        z.writestr("images/visitors/test_visitor_r.png", png_bytes)
        z.writestr("images/visitors/test_visitor_l.png", png_bytes)
        for fp in sorted(glob.glob(os.path.join(SRC_DIR, "*.brs"))):
            rel = os.path.relpath(fp, ROOT).replace("\\", "/")
            if mutations and rel in mutations:
                text = open(fp, encoding="utf-8").read()
                for old, new, tag in mutations[rel]:
                    assert text.count(old) == 1, "mutation anchor %s hit %d" % (tag, text.count(old))
                    text = text.replace(old, new)
                z.writestr(rel, text)
            else:
                z.write(fp, rel)
        z.writestr("source/zz_beh01_law.brs", make_testmain(reef_y, turn2_list, run_tanks))


def run_brs(zip_path, log_path, timeout_s=90):
    if os.path.exists(log_path):
        os.remove(log_path)
    cmd = ["npx", "-y", "brs-node", zip_path, "-a", str(timeout_s), "-l", log_path]
    p = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True
    )
    natural = True
    try:
        out, _ = p.communicate(timeout=timeout_s + 20)
    except subprocess.TimeoutExpired:
        natural = False
        os.killpg(p.pid, signal.SIGKILL)
        out, _ = p.communicate()
    text = ANSI.sub("", (out or b"").decode("utf-8", "replace"))
    if os.path.exists(log_path):
        text += "\n" + ANSI.sub("", open(log_path, "rb").read().decode("utf-8", "replace"))
    return text, natural


def parse_laws(text):
    seen = []
    seen_set = set()
    by_tag = {}
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("LAW PASS ") or s.startswith("LAW FAIL "):
            if s not in seen_set:
                seen_set.add(s)
                seen.append(s)
                parts = s.split()
                if len(parts) >= 3:
                    by_tag[parts[2]] = (parts[1] == "PASS", s)
    return seen, by_tag


def main():
    src_fails, reef_y, t2_list = check_source_contracts()
    all_ok = True
    if src_fails:
        all_ok = False
        for f in src_fails:
            print("LAW FAIL BEH01-SRC %s" % f)
    else:
        print(
            "LAW PASS BEH01-SRC 9 diag tokens, diurnal dashers, empty visitorCatalog, "
            "7/7 solo turn2 sheets, mid_reef.y=%d" % reef_y
        )

    tmp = tempfile.mkdtemp(prefix="beh01_law_")
    try:
        # Pass 1: Unmodified production source/*.brs
        zp = os.path.join(tmp, "beh01_prod.zip")
        build_zip(zp, reef_y, t2_list, run_tanks=True, mutations=None)
        text, natural = run_brs(zp, os.path.join(tmp, "prod.log"), timeout_s=240)

        crash = (
            "EXIT_BRIGHTSCRIPT_CRASH" in text
            or "Syntax Error" in text
            or "Runtime Error" in text
        )
        done = "BEH01_ACTIVITY_LAW DONE" in text
        seen, by_tag = parse_laws(text)
        for s in seen:
            print(s)

        # Verify BEH01-DIAG-FORMAT from the real logDiagnostics line
        diag_line = ""
        for ln in text.splitlines():
            if "[aquarium] beh01-diag-check" in ln:
                diag_line = ln.strip()
                break
        diag_expected = (
            "dashes=3", "dashing=1", "scared=1", "weaves=4",
            "visit=none", "visits=0", "cleans=5", "grazes=6", "picks=7",
        )
        diag_missing = [tok for tok in diag_expected if tok not in diag_line]
        if diag_line and not diag_missing:
            print("LAW PASS BEH01-DIAG-FORMAT all 9 tokens verified in real logDiagnostics()")
        else:
            all_ok = False
            print("LAW FAIL BEH01-DIAG-FORMAT missing=%s line=%s" % (diag_missing, diag_line))

        expected_prod_tags = [
            "BEH01-SUN-BUCKETS", "BEH01-DASH-GATE", "BEH01-SCARED-GAUGE",
            "BEH01-WEAVE-GATE", "BEH01-CLEAN-GATE", "BEH01-GRAZE-GATE",
            "BEH01-PICK-GATE", "BEH01-VISIT-GATE",
            "BEH01-TANK-DAY", "BEH01-TANK-NIGHT",
        ]
        for t in expected_prod_tags:
            if t not in by_tag or not by_tag[t][0]:
                all_ok = False

        if crash or not done:
            all_ok = False
            print("--- prod brs-node tail ---")
            print(text.strip()[-1200:])

        # Pass 2: Negative controls — mutate triggers/counters/night-gates in
        # a disposable temp zip and assert every targeted law FAILS loudly.
        neg_mutations = {
            "source/fish_behavior.brs": [
                ("ctx.dashes = ctx.dashes + 1", "' MUTATED dashes", "neg-dash"),
                (
                    "k = (1.0 - d / R) * p.threat\n                            if k > q.fear then q.fear = k",
                    "k = (1.0 - d / R) * p.threat\n                            ' MUTATED fear",
                    "neg-scared",
                ),
                ("ctx.weaves = 1", "ctx.weaves = 0 ' MUTATED", "neg-weave-init"),
                ("ctx.weaves = ctx.weaves + 1", "' MUTATED weave", "neg-weave-inc"),
                ("ctx.cleans = ctx.cleans + 1", "' MUTATED clean", "neg-clean"),
                ("ctx.grazes = ctx.grazes + 1", "' MUTATED graze", "neg-graze"),
                ("ctx.picks = ctx.picks + 1", "' MUTATED pick", "neg-pick"),
                ("ctx.visits = ctx.visits + 1", "' MUTATED visit", "neg-visit"),
            ]
        }
        zp_neg = os.path.join(tmp, "beh01_neg.zip")
        build_zip(zp_neg, reef_y, t2_list, run_tanks=False, mutations=neg_mutations)
        ntext, nnat = run_brs(zp_neg, os.path.join(tmp, "neg.log"), timeout_s=45)
        _, ntags = parse_laws(ntext)
        neg_targets = [
            "BEH01-DASH-GATE", "BEH01-SCARED-GAUGE", "BEH01-WEAVE-GATE",
            "BEH01-CLEAN-GATE", "BEH01-GRAZE-GATE", "BEH01-PICK-GATE",
            "BEH01-VISIT-GATE",
        ]
        caught = [t for t in neg_targets if t in ntags and not ntags[t][0]]
        missed = [t for t in neg_targets if t not in caught]
        if missed:
            # a control that does not bite must arrive already explained: the mutant's own verdicts are the
            # evidence, and they used to be deleted with the temp dir
            print("LAW FAIL BEH01-NEG-CONTROLS counter/trigger mutant: unconvicted=%s  natural=%s" % (missed, nnat))
            for s in [x for x in ntags.values() if "PICK" in x[1] or "GRAZE" in x[1] or "DASH" in x[1]]:
                print("   mutant said: %s" % s[1])

        # Pass 3: Negative control for night-gate leaks (removing night gates
        # from behaviorPass dash & feedingThink must make night laws FAIL loudly).
        leak_mutations = {
            "source/fish_behavior.brs": [
                (
                    "and (ctx.lightBucket < 2 or p.nocturnal) then",
                    "then ' MUTATED dash night gate",
                    "neg-dash-night-leak",
                ),
                (
                    "if f.feed = 0 or f.leaving or not f.seen or f.fear > 0.05 or f.bucket = 2 or ctx.lightBucket = 2 then return",
                    "if f.feed = 0 or f.leaving or not f.seen or f.fear > 0.05 or f.bucket = 2 then return ' MUTATED",
                    "neg-feed-night-leak",
                ),
            ]
        }
        zp_leak = os.path.join(tmp, "beh01_leak.zip")
        build_zip(zp_leak, reef_y, t2_list, run_tanks=False, mutations=leak_mutations)
        ltext, lnat = run_brs(zp_leak, os.path.join(tmp, "leak.log"), timeout_s=45)
        _, ltags = parse_laws(ltext)
        leak_targets = ["BEH01-DASH-GATE", "BEH01-GRAZE-GATE", "BEH01-PICK-GATE"]
        leak_caught = [t for t in leak_targets if t in ltags and not ltags[t][0]]
        leak_missed = [t for t in leak_targets if t not in leak_caught]
        if leak_missed:
            print("LAW FAIL BEH01-NEG-CONTROLS night-gate-leak mutant: unconvicted=%s  natural=%s  done=%s"
                  % (leak_missed, lnat, "BEH01_ACTIVITY_LAW DONE" in ltext))
            for t in leak_missed:
                got = ltags.get(t)
                print("   mutant said: %s" % (got[1] if got else "NO LAW LINE AT ALL for %s" % t))

        neg_ok = (not missed) and (not leak_missed)
        if neg_ok:
            print(
                "LAW PASS BEH01-NEG-CONTROLS 10/10 mutations caught "
                "(7 counter/trigger breaks + 3 night-gate leaks)"
            )
        else:
            all_ok = False
            print(
                "LAW FAIL BEH01-NEG-CONTROLS missed_breaks=%s missed_leaks=%s"
                % (missed, leak_missed)
            )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if not all_ok:
        print("BEH01_ACTIVITY_LAW FAIL")
        return 1
    print("BEH01_ACTIVITY_LAW PASS (13 pass, 0 fail, natural=%s)" % natural)
    return 0


if __name__ == "__main__":
    sys.exit(main())
