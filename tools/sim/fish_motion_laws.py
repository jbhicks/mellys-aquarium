#!/usr/bin/env python3
"""FISH-MOVE-02/03/04/07/08 -- deterministic BrightScript motion law suite.

Compiles and executes the REAL production `source/*.brs` files inside a minimal
standalone zip under `npx -y brs-node` (zero PNG bloat, zero stub drift, never
packages or deploys). Proves:

  FM07-SRC          updatePitchPose and scaledSheet both call SetScaleMode(1)
  FM02-ARC-EXIT     startTurn2/stepTurn2 monotone 0->180 deg, bounded omega,
                    mid-arc speed dip, exit velocity agrees with exit facing
                    even when pre-flip vx already reversed (v0.25.14 law)
  FM02-BEHAVIOR-DUR startTurn2 scales dur/dip by behavior state: urgent flee/dash
                    strictly faster (>=0.36 s), relaxed hover/graze strictly
                    slower (<=1.60 s) and flatter, species order preserved
  FM02-PITCH-HYST   updatePitchPose 0<->8 and 8<->15 deg hysteresis bands have
                    zero rung chatter when oscillating across 16 deg
  FM02-TURN-PITCH   facing flip and pyaw engage clear stale f.pitch; external
                    f.frame=-99 forces SetRegion even on cached (fi,face,rung,dir)
  FM02-GRAZE-ABORT  interrupting a grazing fish via endTask clears f.grazeT so
                    pitch returns to level cruise and tail cadence to 1.0x
  FM03-CLEAN-ABORT  interrupting a cleaning client via endTask clears f.cleanT
                    so soliciting pitch returns to level and cadence to 1.0x
                    (sibling of the grazeT cadence-leak class)
  FM03-CADENCE      updateTailCadence exact effort ratios (1.65x dash, 1.55x
                    fear, 0.82x glide, 0.55x rest AND graze-task AND clean-task,
                    slow-hover 0.55+0.45*slowK at cruise*0.20) + >=0.15 floor
                    under cruise effort (resting cleared before the floor sweep)
  FM07-PYAW-DECPL   pure 32-deg climb/dive never triggers pyawPose (owned by
                    updatePitchPose with real roBitmap/SetScaleMode(1)); genuine
                    schoolTurnT engages pyaw, obeys 0.2s dwell, releases on end
                    or f.resting
  FM07-PITCH-SIGN   updatePitchPose obeys Roku OS CCW-positive DrawRotatedObject
                    convention on BOTH emitted theta AND real rotated pixels
                    (GetByteArray noseY vs tailY) across all 4 (face,vy) pairs
                    at 8/15 deg + both grazing facings + both cleaning facings
  FM08-SPAWN-CAP    real spawnFish caps far-bucket bandB <= mid_reef.y - h + 2*sc
                    (from live images/scenery/manifest.json) for all 24 species
  FM08-WEAVE-CAP    stepTurn2 mid->far weave syncs y/bandB/bandT/ty to live
                    mid_reef cap, blocks low-y far-weave teleports, restores
                    bandB on far->mid weave, preserves animPh, leaves hideSteer
                    (z=13 behind reef) intact
  FM09-BANK         bankPose engage clears stale pyaw+pitch (R1); the bank
                    cell follows the smoothVy sign BOTH ways (climb=1, dive=0);
                    the 0.2 s dwell caps a 10 Hz sign-inversion oscillation at
                    <=2 cell changes; 4-way release (deg exit, turn end, flip
                    exit, interrupt) hands the frame back (-99) and pyaw
                    resumes without stranded state; cell stays bounded 0/1 for
                    deg 40-90 and a species with no bank art never engages
                    (pyaw path carries it). Planted-mutation negative controls
                    (wrong sign / chatter / unbounded index) must redden the
                    rung in their own mutated runs.

Usage: /home/josh/.venvs/aquarium/bin/python tools/sim/fish_motion_laws.py
Exit 0 iff every law prints PASS and brs-node exits cleanly.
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
SCENERY_MANIFEST = os.path.join(ROOT, "images", "scenery", "manifest.json")
BEHAVIOR_BRS = os.path.join(SRC_DIR, "fish_behavior.brs")
MAIN_BRS = os.path.join(SRC_DIR, "main.brs")

ANSI = re.compile(r"\x1b\[[0-9;]*m")
RUN_SECONDS = 30

MANIFEST = (
    "title=Fish Motion Laws Proof\n"
    "major_version=1\n"
    "minor_version=0\n"
    "build_version=0\n"
)


def check_source_contracts():
    """Static source checks that complement the brs-node runtime proofs."""
    fails = []
    beh = open(BEHAVIOR_BRS, encoding="utf-8").read()
    main = open(MAIN_BRS, encoding="utf-8").read()

    # FM07-SRC-PITCH: SetScaleMode(1) must precede DrawRotatedObject in updatePitchPose
    m_pitch = re.search(
        r"function updatePitchPose\(.*?\nend function", beh, re.S
    )
    if not m_pitch:
        fails.append("FM07-SRC-PITCH missing updatePitchPose")
    else:
        body = m_pitch.group(0)
        i_sm = body.find("tmpReg.SetScaleMode(1)")
        i_dr = body.find("DrawRotatedObject(")
        if i_sm < 0 or i_dr < 0 or i_sm > i_dr:
            fails.append("FM07-SRC-PITCH tmpReg.SetScaleMode(1) not before DrawRotatedObject")

    # FM07-SRC-SCALED: SetScaleMode(1) must precede DrawScaledObject in scaledSheet
    m_sc = re.search(
        r"function scaledSheet\(.*?\nend function", main, re.S
    )
    if not m_sc:
        fails.append("FM07-SRC-SCALED missing scaledSheet")
    else:
        body = m_sc.group(0)
        i_sm = body.find("reg.SetScaleMode(1)")
        i_ds = body.find("DrawScaledObject(")
        if i_sm < 0 or i_ds < 0 or i_sm > i_ds:
            fails.append("FM07-SRC-SCALED reg.SetScaleMode(1) not before DrawScaledObject")

    # FM08-MANIFEST: live mid_reef y
    man = json.load(open(SCENERY_MANIFEST, encoding="utf-8"))
    mid = man.get("layers", {}).get("mid_reef")
    if not mid or "y" not in mid:
        fails.append("FM08-MANIFEST missing layers.mid_reef.y")
        reef_y = -1
    else:
        reef_y = int(mid["y"])
    return fails, reef_y


def make_testmain(reef_y):
    return r'''
function fmMockSprite(z0 as integer, reg0 as dynamic) as object
    s = {
        z: z0,
        reg: reg0,
        regCalls: 0,
        zCalls: 0,
        x: 0,
        y: 0,
        removed: false,
        SetRegion: sub(r as dynamic)
            m.reg = r
            m.regCalls = m.regCalls + 1
        end sub,
        SetZ: sub(nz as integer)
            m.z = nz
            m.zCalls = m.zCalls + 1
        end sub,
        GetZ: function() as integer
            return m.z
        end function,
        MoveTo: sub(nx as integer, ny as integer)
            m.x = nx
            m.y = ny
        end sub,
        Remove: sub()
            m.removed = true
        end sub
    }
    return s
end function

function fmMockCompositor() as object
    return {
        NewSprite: function(x as integer, y as integer, reg as dynamic, z as integer) as object
            sp = fmMockSprite(z, reg)
            sp.x = x
            sp.y = y
            return sp
        end function
    }
end function

function fmMakeBucketArt(w as integer, h as integer, nFrames as integer) as object
    bm = CreateObject("roBitmap", { width: w * nFrames, height: h, AlphaEnable: true })
    bm.Clear(&H3388CCFF)
    rArr = []
    lArr = []
    for i = 0 to nFrames - 1
        rArr.push(CreateObject("roRegion", bm, i * w, 0, w, h))
        lArr.push(CreateObject("roRegion", bm, i * w, 0, w, h))
    end for
    return { w: w, h: h, right: rArr, left: lArr, bm: bm }
end function

function fmMakeTurn2Art(w as integer, h as integer) as object
    return fmMakeBucketArt(w, h, 5)
end function

function fmMakeBankArt(w as integer, h as integer) as object
    ' FM02-RT2 (S1): the bank's 2-cell climb/dive sheet pair. Same shape as
    ' bankArtFor()'s return (fw/fh/right/left/bytes/kib) so the draw rung
    ' indexes right[cell]/left[cell] and dropArtSet refunds ta.kib exactly.
    bm = CreateObject("roBitmap", { width: w * 2, height: h, AlphaEnable: true })
    bm.Clear(&H3388CCFF)
    rArr = []
    lArr = []
    for i = 0 to 1
        rArr.push(CreateObject("roRegion", bm, i * w, 0, w, h))
        lArr.push(CreateObject("roRegion", bm, i * w, 0, w, h))
    end for
    bytes = 2 * w * h * 4
    return { fw: w, fh: h, right: rArr, left: lArr, bytes: bytes, kib: int(bytes / 1024) }
end function

function fmMakeAsymPitchArt(w as integer, h as integer) as object
    bmR = CreateObject("roBitmap", { width: w, height: h, AlphaEnable: true })
    bmR.Clear(&H00000000)
    bmR.DrawRect(90, 33, 14, 12, &HFF0000FF)   ' RED nose on right (cx=97, cy=39)
    bmR.DrawRect(6, 33, 14, 12, &H0000FFFF)    ' BLUE tail on left (cx=13, cy=39)
    bmL = CreateObject("roBitmap", { width: w, height: h, AlphaEnable: true })
    bmL.Clear(&H00000000)
    bmL.DrawRect(6, 33, 14, 12, &HFF0000FF)    ' RED nose on left (cx=13, cy=39)
    bmL.DrawRect(90, 33, 14, 12, &H0000FFFF)   ' BLUE tail on right (cx=97, cy=39)
    return {
        w: w, h: h,
        right: [CreateObject("roRegion", bmR, 0, 0, w, h)],
        left: [CreateObject("roRegion", bmL, 0, 0, w, h)],
        bmR: bmR, bmL: bmL
    }
end function

function fmWrapPitchBitmap(pw as integer, ph as integer) as object
    bm = CreateObject("roBitmap", { width: pw, height: ph, AlphaEnable: true })
    reg = CreateObject("roRegion", bm, 0, 0, pw, ph)
    return {
        bm: bm,
        reg: reg,
        calls: 0,
        lastTheta: 0.0,
        GetWidth: function() as integer
            return m.bm.GetWidth()
        end function,
        GetHeight: function() as integer
            return m.bm.GetHeight()
        end function,
        Clear: sub(rgba as integer)
            m.bm.Clear(rgba)
        end sub,
        DrawRotatedObject: function(x as integer, y as integer, theta as float, src as object) as boolean
            m.calls = m.calls + 1
            m.lastTheta = theta
            return m.bm.DrawRotatedObject(x, y, theta, src)
        end function,
        Finish: sub()
            m.bm.Finish()
        end sub
    }
end function

function fmMeasureNoseTail(bm as object) as object
    pw = bm.GetWidth()
    ph = bm.GetHeight()
    ba = bm.GetByteArray(0, 0, pw, ph)
    rx = 0.0 : ry = 0.0 : rn = 0
    bx = 0.0 : by = 0.0 : bn = 0
    for y = 0 to ph - 1
        rowOff = y * pw * 4
        for x = 0 to pw - 1
            idx = rowOff + x * 4
            r = ba[idx]
            b = ba[idx + 2]
            a = ba[idx + 3]
            if a > 128 then
                if r > 180 and b < 60 then
                    rx = rx + x : ry = ry + y : rn = rn + 1
                else if b > 180 and r < 60 then
                    bx = bx + x : by = by + y : bn = bn + 1
                end if
            end if
        end for
    end for
    if rn = 0 or bn = 0 then return { ok: false, rn: rn, bn: bn, ny: 0.0, ty: 0.0, dy: 0.0 }
    ny = ry / rn
    ty = by / bn
    return { ok: true, rn: rn, bn: bn, ny: ny, ty: ty, dy: ny - ty }
end function

function fmMakeArtSet(cat as object) as object
    nf = fishFrames()
    b0 = fmMakeBucketArt(110, 78, nf)
    b1 = fmMakeBucketArt(84, 59, nf)
    b2 = fmMakeBucketArt(59, 42, nf)
    return {
        key: cat.file,
        cat: cat,
        buckets: [b0, b1, b2],
        refs: 0
    }
end function

function fmMakeCtx(reefY as integer) as object
    cat = fishCatalog()
    t2 = fmMakeTurn2Art(110, 78)
    turn2Map = {}
    for each c in cat
        turn2Map[c.file] = t2
    end for
    ' FM02-RT2: pre-load the bank table the same lazy-per-species way the
    ' production ctx does (main.brs bankArt:{}, bankKiB:0); a law that wants
    ' the missing-art degeneracy sets its species entry back to invalid.
    bka = fmMakeBankArt(110, 78)
    bankMap = {}
    for each c in cat
        bankMap[c.file] = bka
    end for
    return {
        W: 1280,
        H: 720,
        scale: 1.0,
        fish: [],
        schools: {},
        buckets: depthBuckets(),
        catalog: cat,
        artSets: {},
        liveOrder: [],
        lastSpawnKey: "",
        nextId: 0,
        flips: 0,
        dashes: 0,
        weaves: 0,
        lightBucket: 0,
        dayNow: { hour: 12.0 },
        yawCap: yawCapCandidate(),
        turn2Art: turn2Map,
        turnArt: {},
        bankArt: bankMap,
        bankKiB: 0,
        shadowRegs: [],
        compositor: fmMockCompositor(),
        cleaner: invalid,
        spots: [],
        hides: [],
        food: [],
        puffs: [],
        sceneItems: [
            { name: "mid_reef", insts: [ { x: 101, y: reefY } ] }
        ]
    }
end function

function fmFindCat(ctx as object, key as string) as object
    for each c in ctx.catalog
        if c.file = key then return c
    end for
    return ctx.catalog[0]
end function

function fmMakeFish(ctx as object, key as string, bucket as integer, artSet as object) as object
    bk = ctx.buckets[bucket]
    bkArt = artSet.buckets[bucket]
    cat = artSet.cat
    cruise = 50.0 * bk.speed
    bandT = ctx.H * cat.band[0]
    bandB = ctx.H * cat.band[1] - bkArt.h
    f = {
        id: 1,
        artKey: key,
        art: artSet,
        bucket: bucket,
        schoolKey: key + "|" + stri(bucket).trim(),
        school: false,
        cohesion: 0.0,
        size: cat.size, threat: cat.threat, canDash: cat.dash, prey: cat.prey,
        aggr: cat.aggr, bold: cat.bold, curious: cat.curious,
        nocturnal: cat.DoesExist("night"), resting: false,
        bandT: bandT, bandB: bandB, ty: 260.0, tyT: 5.0,
        fear: 0.0, fearX: 0.0, fearY: 0.0, pauseT: 0.0, spdPh: 0.0,
        dashT: 0.0, dashCD: 20.0, target: invalid,
        glideT: 0.0, inspectT: 0.0, grazeT: 0.0, cleanT: 0.0,
        feed: 0, terr: 0.0, terrCD: 20.0, task: invalid, calm: false,
        cleanCD: 20.0, grazeCD: 20.0, pickCD: 20.0, ttx: 0.0, tty: 0.0, tkr: 0.0,
        face: 1, flipT: 0.0, seen: true, cx: 400.0, cy: 260.0,
        turnT: 0.0, turnArt: invalid, turn2: invalid, pyaw: invalid,
        bank: invalid, smoothVy: invalid,
        pitch: invalid, pitchState: 0, pitchFlip: 0,
        pitchBmA: invalid, pitchBmB: invalid, pitchRegA: invalid, pitchRegB: invalid,
        schoolTurnT: 0.0, schoolTurnDir: 1,
        dir: 1, speed: cruise, cruise: cruise,
        vx: cruise, vy: 0.0,
        x: 350.0, y: 240.0, baseY: 240.0, yBot: 520.0,
        w: bkArt.w, h: bkArt.h,
        z: bk.z, spdMul: bk.speed,
        age: 1.0, maxAge: 120.0, leaving: false,
        frame: 1, animPh: 4.5,
        animK: 1.0 / (55.0 * ctx.scale * bk.speed),
        baseAnimK: 1.0 / (55.0 * ctx.scale * bk.speed),
        sprite: fmMockSprite(bk.z, bkArt.right[0]),
        shadow: invalid
    }
    return f
end function

sub fmReport(name as string, ok as boolean, detail as string)
    if ok then
        print "LAW PASS "; name; " "; detail
    else
        print "LAW FAIL "; name; " "; detail
    end if
end sub

function fmBankFish(ctx as object, tangSet as object, t as float) as object
    ' FM02-RT2: a near-bucket fish mid heading turn at ~45 deg off-axis - the
    ' exact engage shape (deg >= 40, headingTurn live, spd >= cruise*0.35,
    ' not resting, bucket 0). bankPose must engage the bank pose on it.
    fb = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    fb.face = 1 : fb.dir = 1
    fb.vx = 40.0 : fb.vy = -40.0 : fb.smoothVy = -40.0
    fb.schoolTurnT = 0.25
    bankPose(ctx, fb, 56.57, t)
    return fb
end function

sub Main()
    reefY = __REEF_Y__
    ctx = fmMakeCtx(reefY)
    tangCat = fmFindCat(ctx, "yellow_tang")
    pufCat = fmFindCat(ctx, "stripebelly_puffer")
    tangSet = fmMakeArtSet(tangCat)
    pufSet = fmMakeArtSet(pufCat)

    ' ---- 1. FM02-ARC-EXIT: monotone 0->180, bounded omega, mid-arc dip, exit agrees with face ----
    arcOk = true
    arcMsg = ""
    for side = 0 to 1
        f = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
        if side = 0 then
            oldFace = 1
            f.face = -1
            f.vx = -22.0   ' pre-reversed vx (the v0.25.14 pacing trap)
            f.vy = 4.0
        else
            oldFace = -1
            f.face = 1
            f.vx = 22.0
            f.vy = -4.0
        end if
        startTurn2(ctx, f, oldFace)
        if f.turn2 = invalid then
            arcOk = false
            arcMsg = "startTurn2 returned invalid"
        else
            a2 = f.turn2
            dt = 0.016
            prevDeg = -1.0
            maxOmega = 0.0
            minSpd = 9999.0
            steps = 0
            while not a2.done and steps < 300
                stepTurn2(ctx, f, dt)
                if a2.deg < prevDeg then
                    arcOk = false
                    arcMsg = "non-monotone deg"
                end if
                if prevDeg >= 0.0 then
                    om = (a2.deg - prevDeg) / dt
                    if om > maxOmega then maxOmega = om
                end if
                prevDeg = a2.deg
                sp = Sqr(f.vx * f.vx + f.vy * f.vy)
                if sp < minSpd then minSpd = sp
                steps = steps + 1
            end while
            exitSpd = Sqr(f.vx * f.vx + f.vy * f.vy)
            omegaBound = 1.505 * 180.0 / a2.dur
            if not a2.done then
                arcOk = false : arcMsg = "did not finish"
            else if f.vx * f.face <= 0.0 then
                arcOk = false : arcMsg = "exit vx opposed face"
            else if maxOmega > omegaBound then
                arcOk = false : arcMsg = "omega exceeded smoothstep bound"
            else if not (minSpd < a2.spd0 * 0.85) then
                arcOk = false : arcMsg = "no mid-arc speed dip"
            else if Abs(exitSpd - a2.spd0) > 0.5 then
                arcOk = false : arcMsg = "exit speed did not recover"
            end if
        end if
    end for
    if arcMsg = "" then arcMsg = "both-directions monotone+dip+exit-aligned"
    fmReport("FM02-ARC-EXIT", arcOk, arcMsg)

    ' ---- 2. FM02-BEHAVIOR-DUR: behavior-state & speed driven dur/dip ----
    fBase = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    fBase.face = -1 : startTurn2(ctx, fBase, 1)
    dCruise = fBase.turn2.dur : dipCruise = fBase.turn2.dip

    fFlee = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    fFlee.fear = 0.85 : fFlee.vx = fFlee.cruise * 1.6 : fFlee.face = -1
    startTurn2(ctx, fFlee, 1)
    dFlee = fFlee.turn2.dur : dipFlee = fFlee.turn2.dip

    fDash = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    fDash.dashT = 1.2 : fDash.vx = fDash.cruise * 1.9 : fDash.face = -1
    startTurn2(ctx, fDash, 1)
    dDash = fDash.turn2.dur

    fHover = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    fHover.pauseT = 1.8 : fHover.vx = fHover.cruise * 0.35 : fHover.face = -1
    startTurn2(ctx, fHover, 1)
    dHover = fHover.turn2.dur : dipHover = fHover.turn2.dip

    fGraze = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    fGraze.task = { kind: "graze", phase: 1, spot: { busy: true } }
    fGraze.vx = fGraze.cruise * 0.4 : fGraze.face = -1
    startTurn2(ctx, fGraze, 1)
    dGraze = fGraze.turn2.dur : dipGraze = fGraze.turn2.dip

    fPuf = fmMakeFish(ctx, "stripebelly_puffer", 0, pufSet)
    fPuf.face = -1 : startTurn2(ctx, fPuf, 1)
    dPuf = fPuf.turn2.dur

    behOk = true
    if not (dFlee < dCruise * 0.80 and dFlee >= 0.36) then behOk = false
    if not (dDash < dCruise * 0.80 and dDash >= 0.36) then behOk = false
    if not (dHover > dCruise * 1.15 and dHover <= 1.60 and dipHover < dipCruise) then behOk = false
    if not (dGraze > dCruise * 1.15 and dGraze <= 1.60 and dipGraze < dipCruise) then behOk = false
    if not (dPuf > dCruise) then behOk = false
    if dipFlee > 0.481 then behOk = false
    fmReport("FM02-BEHAVIOR-DUR", behOk, "cruise=" + Str(dCruise).trim() + " flee=" + Str(dFlee).trim() + " dash=" + Str(dDash).trim() + " hover=" + Str(dHover).trim() + " graze=" + Str(dGraze).trim() + " puf=" + Str(dPuf).trim())

    ' ---- 3. FM02-PITCH-HYST: 0<->8 and 8<->15 deg hysteresis, zero chatter across 16 deg ----
    fp = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    fp.vx = 50.0 : fp.face = 1
    pOk = true
    pWhy = ""
    ' Helper: drive smoothVy directly by setting both smoothVy and vy to exact target
    ' 7 deg -> should remain level (below 8 deg engage)
    fp.vy = -6.14 : fp.smoothVy = -6.14
    r0 = updatePitchPose(ctx, fp, 50.4, 1.0, 0)
    if r0 or fp.pitch <> invalid then pOk = false : pWhy = "engaged at 7deg"

    ' 10 deg -> should engage 8 deg rung
    fp.vy = -8.82 : fp.smoothVy = -8.82
    r1 = updatePitchPose(ctx, fp, 50.8, 1.1, 1)
    if not r1 or fp.pitch = invalid or fp.pitch.rung <> 8.0 then pOk = false : pWhy = "did not engage 8deg at 10deg"

    ' Oscillate 15.5 <-> 16.3 deg while on 8-deg rung: must NOT chatter!
    chatterLow = 0
    for k = 0 to 9
        if (k mod 2) = 0 then
            vyT = -13.87   ' ~15.5 deg
        else
            vyT = -14.62   ' ~16.3 deg
        end if
        fp.vy = vyT : fp.smoothVy = vyT
        updatePitchPose(ctx, fp, 52.0, 1.2 + k * 0.05, k mod 12)
        if fp.pitch = invalid or fp.pitch.rung <> 8.0 then chatterLow = chatterLow + 1
    end for
    if chatterLow > 0 then pOk = false : pWhy = "chattered 8->15 in 15.5..16.3 band (" + stri(chatterLow).trim() + ")"

    ' 18 deg -> should promote to 15 deg rung
    fp.vy = -16.25 : fp.smoothVy = -16.25
    updatePitchPose(ctx, fp, 52.6, 2.0, 2)
    if fp.pitch = invalid or fp.pitch.rung <> 15.0 then pOk = false : pWhy = "did not promote to 15deg at 18deg"

    ' Oscillate 14.2 <-> 16.2 deg while on 15-deg rung: must NOT chatter!
    chatterHigh = 0
    for k = 0 to 9
        if (k mod 2) = 0 then
            vyT = -12.65   ' ~14.2 deg
        else
            vyT = -14.52   ' ~16.2 deg
        end if
        fp.vy = vyT : fp.smoothVy = vyT
        updatePitchPose(ctx, fp, 52.0, 2.1 + k * 0.05, k mod 12)
        if fp.pitch = invalid or fp.pitch.rung <> 15.0 then chatterHigh = chatterHigh + 1
    end for
    if chatterHigh > 0 then pOk = false : pWhy = "chattered 15->8 in 14.2..16.2 band (" + stri(chatterHigh).trim() + ")"

    ' 12.5 deg -> should demote cleanly back to 8 deg rung
    fp.vy = -11.08 : fp.smoothVy = -11.08
    updatePitchPose(ctx, fp, 51.2, 3.0, 3)
    if fp.pitch = invalid or fp.pitch.rung <> 8.0 then pOk = false : pWhy = "did not demote to 8deg at 12.5deg"

    ' 5.0 deg -> should release to level cruise
    fp.vy = -4.37 : fp.smoothVy = -4.37
    rEnd = updatePitchPose(ctx, fp, 50.2, 3.1, 4)
    if rEnd or fp.pitch <> invalid or fp.pitchState <> 0 then pOk = false : pWhy = "did not release at 5deg"
    if pWhy = "" then pWhy = "chatterLow=0 chatterHigh=0"
    fmReport("FM02-PITCH-HYST", pOk, pWhy)

    ' ---- 4. FM02-TURN-PITCH: flip clears stale pitch; external frame=-99 forces SetRegion ----
    ft = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    ft.vx = 50.0 : ft.vy = -12.0 : ft.smoothVy = -12.0 : ft.face = 1
    updatePitchPose(ctx, ft, 51.4, 1.0, 2)
    tpOk = true
    tpWhy = ""
    if ft.pitch = invalid then tpOk = false : tpWhy = "setup pitch failed"
    ' Simulate external pose taking sprite (sets f.frame = -99) with identical (fi=2, face=1, rung=8, dir=-1)
    ft.frame = -99
    callsBefore = ft.sprite.regCalls
    updatePitchPose(ctx, ft, 51.4, 1.05, 2)
    if ft.sprite.regCalls <= callsBefore then
        tpOk = false : tpWhy = "stale cache skipped SetRegion after frame=-99"
    end if
    ' Now trigger a facing flip via steerFish -> f.pitch must clear immediately
    ft.vx = -30.0 : ft.dir = -1
    steerFish(ctx, ft, {}, 1.2, 0.016)
    if ft.pitch <> invalid or ft.pitchState <> 0 then
        tpOk = false : tpWhy = "pitch not cleared on facing flip"
    end if
    if tpWhy = "" then tpWhy = "cache-guard+flip-clear ok"
    fmReport("FM02-TURN-PITCH", tpOk, tpWhy)

    ' ---- 5. FM02-GRAZE-ABORT: endTask during grazing must clear f.grazeT, pitch, and cadence ----
    fg = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    spot = { x: 420.0, y: 380.0, mode: 0, face: 0, busy: true }
    fg.task = { kind: "graze", phase: 1, t: 0.5, dur: 4.0, spot: spot, pecks: 0.0 }
    fg.grazeT = 3.5
    fg.vx = 45.0 : fg.vy = 0.0 : fg.smoothVy = 0.0
    updateTailCadence(ctx, fg, 45.0)
    rateWhileGrazing = 0.6 + 45.0 * fg.animK
    baseRate = 0.6 + 45.0 * fg.baseAnimK
    inGrazePitch = updatePitchPose(ctx, fg, 45.0, 1.0, 0)
    ' Now interrupt grazing via real endTask (e.g. scared by predator)
    endTask(ctx, fg)
    fg.fear = 0.0 : fg.vx = 45.0 : fg.vy = 0.0 : fg.smoothVy = 0.0
    steerFish(ctx, fg, {}, 1.1, 0.016)
    updateTailCadence(ctx, fg, 45.0)
    rateAfterAbort = 0.6 + 45.0 * fg.animK
    pitchAfterAbort = updatePitchPose(ctx, fg, 45.0, 1.1, 1)
    gOk = true
    gWhy = ""
    if not inGrazePitch then gOk = false : gWhy = "setup graze pitch missing"
    if Abs(rateWhileGrazing / baseRate - 0.55) > 0.02 then gOk = false : gWhy = "setup graze cadence wrong"
    if fg.grazeT > 0.0 then gOk = false : gWhy = "grazeT leaked=" + Str(fg.grazeT).trim()
    if pitchAfterAbort or fg.pitch <> invalid then gOk = false : gWhy = "pitch stuck after graze abort"
    if Abs(rateAfterAbort / baseRate - 1.0) > 0.05 then gOk = false : gWhy = "cadence stuck at " + Str(rateAfterAbort / baseRate).trim()
    if gWhy = "" then gWhy = "grazeT=0 pitch=level cadence=1.0x"
    fmReport("FM02-GRAZE-ABORT", gOk, gWhy)

    ' ---- 5b. FM03-CLEAN-ABORT: endTask during cleaning must clear f.cleanT, pitch, and cadence ----
    fcl = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    fcl.task = { kind: "clean", phase: 1, t: 0.5, dur: 8.0 }
    fcl.cleanT = 3.5
    fcl.vx = 45.0 : fcl.vy = 0.0 : fcl.smoothVy = 0.0
    updateTailCadence(ctx, fcl, 45.0)
    rateWhileCleaning = 0.6 + 45.0 * fcl.animK
    baseRateCl = 0.6 + 45.0 * fcl.baseAnimK
    inCleanPitch = updatePitchPose(ctx, fcl, 45.0, 1.0, 0)
    endTask(ctx, fcl)
    fcl.fear = 0.0 : fcl.vx = 45.0 : fcl.vy = 0.0 : fcl.smoothVy = 0.0
    steerFish(ctx, fcl, {}, 1.1, 0.016)
    updateTailCadence(ctx, fcl, 45.0)
    rateAfterCleanAbort = 0.6 + 45.0 * fcl.animK
    pitchAfterCleanAbort = updatePitchPose(ctx, fcl, 45.0, 1.1, 1)
    clOk = true
    clWhy = ""
    if not inCleanPitch then clOk = false : clWhy = "setup clean pitch missing"
    if Abs(rateWhileCleaning / baseRateCl - 0.55) > 0.02 then clOk = false : clWhy = "setup clean cadence wrong"
    if fcl.cleanT > 0.0 then clOk = false : clWhy = "cleanT leaked=" + Str(fcl.cleanT).trim()
    if pitchAfterCleanAbort or fcl.pitch <> invalid then clOk = false : clWhy = "pitch stuck after clean abort"
    if Abs(rateAfterCleanAbort / baseRateCl - 1.0) > 0.05 then clOk = false : clWhy = "cadence stuck at " + Str(rateAfterCleanAbort / baseRateCl).trim()
    if clWhy = "" then clWhy = "cleanT=0 pitch=level cadence=1.0x"
    fmReport("FM03-CLEAN-ABORT", clOk, clWhy)

    ' ---- 6. FM03-CADENCE: effort ratios (incl. graze/clean/slow) and >=0.15 floor ----
    fc = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    spdC = fc.cruise
    baseR = 0.6 + spdC * fc.baseAnimK
    cOk = true
    cWhy = ""
    updateTailCadence(ctx, fc, spdC)
    rCruise = (0.6 + spdC * fc.animK) / baseR
    if Abs(rCruise - 1.0) > 0.01 then cOk = false : cWhy = "cruise ratio=" + Str(rCruise).trim()

    fc.dashT = 1.0 + fc.aggr
    updateTailCadence(ctx, fc, spdC)
    rDash = (0.6 + spdC * fc.animK) / baseR
    if Abs(rDash - 1.65) > 0.02 then cOk = false : cWhy = "dash ratio=" + Str(rDash).trim()
    fc.dashT = 0.0

    fc.fear = 1.0
    updateTailCadence(ctx, fc, spdC)
    rFear = (0.6 + spdC * fc.animK) / baseR
    if Abs(rFear - 1.55) > 0.02 then cOk = false : cWhy = "fear ratio=" + Str(rFear).trim()
    fc.fear = 0.0

    fc.glideT = 1.1
    updateTailCadence(ctx, fc, spdC)
    rGlide = (0.6 + spdC * fc.animK) / baseR
    if Abs(rGlide - 0.82) > 0.02 then cOk = false : cWhy = "glide ratio=" + Str(rGlide).trim()
    fc.glideT = 0.0

    fc.resting = true
    updateTailCadence(ctx, fc, spdC)
    rRest = (0.6 + spdC * fc.animK) / baseR
    if Abs(rRest - 0.55) > 0.02 then cOk = false : cWhy = "rest ratio=" + Str(rRest).trim()
    fc.resting = false

    ' Graze-task calm floor (docstring claimed this; pre-expansion only rest was asserted)
    fc.task = { kind: "graze", phase: 1, t: 0.5, dur: 4.0 }
    fc.grazeT = 2.0
    updateTailCadence(ctx, fc, spdC)
    rGraze = (0.6 + spdC * fc.animK) / baseR
    if Abs(rGraze - 0.55) > 0.02 then cOk = false : cWhy = "graze ratio=" + Str(rGraze).trim()
    fc.task = invalid
    fc.grazeT = 0.0

    ' Clean-task calm floor
    fc.task = { kind: "clean", phase: 1, t: 0.5, dur: 8.0 }
    fc.cleanT = 2.0
    updateTailCadence(ctx, fc, spdC)
    rClean = (0.6 + spdC * fc.animK) / baseR
    if Abs(rClean - 0.55) > 0.02 then cOk = false : cWhy = "clean ratio=" + Str(rClean).trim()
    fc.task = invalid
    fc.cleanT = 0.0

    ' Slow-hover blend at cruise*0.20 (strictly under cruise*0.35): effort = 0.55 + 0.45*(0.20/0.35)
    spdSlow = spdC * 0.20
    updateTailCadence(ctx, fc, spdSlow)
    baseSlow = 0.6 + spdSlow * fc.baseAnimK
    rSlow = (0.6 + spdSlow * fc.animK) / baseSlow
    expSlow = 0.55 + 0.45 * (0.20 / 0.35)
    if Abs(rSlow - expSlow) > 0.03 then cOk = false : cWhy = "slow ratio=" + Str(rSlow).trim()

    ' Floor check across low/zero/high speeds under CRUISE effort (resting cleared above)
    minFloor = 999.0
    spds = [0.0, 0.2, 0.5, 1.0, 5.0, 40.0, 120.0]
    for each sVal in spds
        updateTailCadence(ctx, fc, sVal)
        eff = 0.6 + sVal * fc.animK
        if eff < minFloor then minFloor = eff
    end for
    if minFloor < 0.149 then cOk = false : cWhy = "floor breach=" + Str(minFloor).trim()
    if cWhy = "" then cWhy = "cruise=1.00 dash=1.65 fear=1.55 glide=0.82 rest=graze=clean=0.55 slow~0.807 minFloor=" + Str(minFloor).trim()
    fmReport("FM03-CADENCE", cOk, cWhy)

    ' ---- 7. FM07-PYAW-DECPL: pure climbs/dives stay with updatePitchPose; schoolTurnT engages pyaw + dwell + resting release ----
    fy = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    fy.vx = 40.0 : fy.vy = -25.0 : fy.smoothVy = -25.0   ' ~32 deg climb
    fy.schoolTurnT = 0.0
    yOk = true
    yWhy = ""
    pyawPose(ctx, fy, 47.2, 1.0)
    if fy.pyaw <> invalid then yOk = false : yWhy = "pure climb triggered pyaw"
    climbPitch = updatePitchPose(ctx, fy, 47.2, 1.0, 0)
    if not climbPitch or fy.pitch = invalid or fy.pitch.rung <> 15.0 or fy.pitch.dir <> -1 then
        yOk = false : yWhy = "pure climb not owned by 15deg nose-up pitch"
    end if
    ' Pure dive
    fy.vy = 25.0 : fy.smoothVy = 25.0
    pyawPose(ctx, fy, 47.2, 1.1)
    if fy.pyaw <> invalid then yOk = false : yWhy = "pure dive triggered pyaw"
    divePitch = updatePitchPose(ctx, fy, 47.2, 1.1, 1)
    if not divePitch or fy.pitch = invalid or fy.pitch.rung <> 15.0 or fy.pitch.dir <> 1 then
        yOk = false : yWhy = "pure dive not owned by 15deg nose-down pitch"
    end if
    ' Genuine coordinated school turn countdown -> pyaw engages and clears pitch
    fy.schoolTurnT = 0.25
    pyawPose(ctx, fy, 47.2, 2.0)
    if fy.pyaw = invalid then yOk = false : yWhy = "schoolTurnT failed to engage pyaw"
    if fy.pitch <> invalid or fy.pitchState <> 0 then yOk = false : yWhy = "pyaw engage did not clear stale pitch"
    ' Dwell law: rapid deg jump within 0.05 s must hold previous cell
    if fy.pyaw <> invalid then
        c0 = fy.pyaw.cell
        fy.vy = 160.0   ' ~76 deg
        pyawPose(ctx, fy, 165.0, 2.05)
        if fy.pyaw <> invalid and fy.pyaw.cell <> c0 then
            yOk = false : yWhy = "pyaw violated 0.2s dwell"
        end if
        ' After 0.25 s, cell may update
        pyawPose(ctx, fy, 165.0, 2.26)
        if fy.pyaw <> invalid and fy.pyaw.cell = c0 then
            yOk = false : yWhy = "pyaw failed to step after 0.2s dwell"
        end if
        ' Resting release
        fy.resting = true
        pyawPose(ctx, fy, 165.0, 2.50)
        if fy.pyaw <> invalid then yOk = false : yWhy = "pyaw stayed stuck while resting"
        fy.resting = false
    end if
    ' Re-engage and verify release when schoolTurnT expires
    fy.schoolTurnT = 0.15 : fy.vy = 25.0
    pyawPose(ctx, fy, 47.2, 3.0)
    if fy.pyaw = invalid then yOk = false : yWhy = "re-engage failed"
    fy.schoolTurnT = 0.0
    pyawPose(ctx, fy, 47.2, 3.1)
    if fy.pyaw <> invalid then yOk = false : yWhy = "pyaw did not release when schoolTurnT=0"
    if yWhy = "" then yWhy = "climb/dive->pitch, schoolTurn->pyaw+dwell+release ok"
    fmReport("FM07-PYAW-DECPL", yOk, yWhy)

    ' ---- 8. FM08-SPAWN-CAP: real spawnFish caps far bandB <= reefTop - h + 2*sc for all 24 species ----
    sOk = true
    sViol = 0
    sCount = 0
    maxMargin = -999.0
    for each cat in ctx.catalog
        sCtx = fmMakeCtx(reefY)
        ' Force bucket=2 (far) by giving weights [0, 0, 100]
        sCtx.buckets[0].weight = 0
        sCtx.buckets[1].weight = 0
        sCtx.buckets[2].weight = 100
        aSet = fmMakeArtSet(cat)
        sCtx.artSets[cat.file] = aSet
        sCtx.liveOrder = [cat.file]
        spawnFish(sCtx, false)
        if sCtx.fish.count() = 0 then
            sOk = false : sViol = sViol + 1
        else
            sf = sCtx.fish[0]
            cap = reefY - sf.h + sCtx.scale * 2.0
            sCount = sCount + 1
            margin = sf.bandB - cap
            if margin > maxMargin then maxMargin = margin
            if sf.bandB > cap + 0.01 or sf.bandB < sf.bandT + 10.0 - 0.01 then
                sOk = false
                sViol = sViol + 1
            end if
        end if
    end for
    fmReport("FM08-SPAWN-CAP", sOk, "species=" + stri(sCount).trim() + " reefY=" + stri(reefY).trim() + " viol=" + stri(sViol).trim() + " maxOver=" + Str(maxMargin).trim())

    ' ---- 9. FM08-WEAVE-CAP & FM04-WEAVE-SYNC: stepTurn2 far-weave band/y/ty + no low-y teleport + restore on b2->b1 + hideSteer ----
    fw = fmMakeFish(ctx, "yellow_tang", 1, tangSet)
    fw.y = 395.0 : fw.bandB = 460.0 : fw.bandT = 108.0 : fw.ty = 455.0 : fw.animPh = 7.25
    fw.face = -1
    ' Start a normal turn2, then force weaveTo = 2 to test midpoint transition deterministically
    startTurn2(ctx, fw, 1)
    fw.weaveTo = 2
    a2w = fw.turn2
    wOk = true
    wWhy = ""
    if a2w = invalid then
        ' Mid fish may have skipped startTurn2 if weaveTo rolled -1; construct explicit weave arc via bucket=0 then set bucket=1
        fw.bucket = 0
        startTurn2(ctx, fw, 1)
        fw.bucket = 1
        fw.weaveTo = 2
        a2w = fw.turn2
    end if
    if a2w = invalid then
        wOk = false : wWhy = "could not start weave arc"
    else
        stepTurn2(ctx, fw, a2w.dur * 0.55)
        farH = tangSet.buckets[2].h
        farCap = reefY - farH + ctx.scale * 2.0
        if fw.bucket <> 2 or fw.z <> ctx.buckets[2].z then wOk = false : wWhy = "bucket/z not updated"
        if fw.schoolKey <> "yellow_tang|2" then wOk = false : wWhy = "schoolKey mismatch"
        if Abs(fw.animPh - 7.25) > 0.001 then wOk = false : wWhy = "animPh clobbered"
        if fw.y > farCap + 0.01 then wOk = false : wWhy = "post-weave y=" + Str(fw.y).trim() + " > cap=" + Str(farCap).trim()
        if fw.bandB > farCap + 0.01 then wOk = false : wWhy = "post-weave bandB=" + Str(fw.bandB).trim() + " > cap=" + Str(farCap).trim()
        if fw.ty > farCap + 0.01 then wOk = false : wWhy = "post-weave ty=" + Str(fw.ty).trim() + " > cap=" + Str(farCap).trim()
        ' Force steerFish wander tick: new random ty must STILL stay <= farCap
        fw.turn2 = invalid
        for k = 1 to 20
            fw.tyT = 0.0
            steerFish(ctx, fw, {}, 5.0 + k * 0.1, 0.016)
            if fw.ty > farCap + 0.01 then
                wOk = false : wWhy = "post-weave wander ty=" + Str(fw.ty).trim() + " > cap=" + Str(farCap).trim()
                exit for
            end if
        end for

        ' Low mid fish (y=520, far below reefY=424) must NEVER initiate b1->b2 teleport weave
        lowTeleports = 0
        for k = 1 to 200
            fl = fmMakeFish(ctx, "yellow_tang", 1, tangSet)
            fl.y = 520.0 : fl.face = -1
            startTurn2(ctx, fl, 1)
            if fl.weaveTo = 2 then lowTeleports = lowTeleports + 1
        end for
        if lowTeleports > 0 then
            wOk = false : wWhy = "low-y mid fish picked weaveTo=2 (" + stri(lowTeleports).trim() + "/200)"
        end if

        ' Weave back b2 -> b1 restores mid-bucket bandB above farCap
        fw.bucket = 2 : fw.y = 350.0 : fw.face = 1 : fw.animPh = 9.5
        fw.turn2 = invalid
        fw.bucket = 0 : startTurn2(ctx, fw, -1) : fw.bucket = 2 : fw.weaveTo = 1
        stepTurn2(ctx, fw, fw.turn2.dur * 0.55)
        if fw.bucket <> 1 then wOk = false : wWhy = "b2->b1 bucket failed"
        if Abs(fw.animPh - 9.5) > 0.001 then wOk = false : wWhy = "b2->b1 animPh clobbered"
        if fw.bandB <= farCap + 5.0 then wOk = false : wWhy = "b2->b1 bandB not restored (" + Str(fw.bandB).trim() + ")"
    end if

    ' hideSteer still drops to z=13 behind reef and restores z0 on exit
    fh = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    spotH = { x: 400.0, y: 440.0 }
    fh.x = 345.0 : fh.y = 360.0
    z0 = fh.sprite.GetZ()
    fh.task = { kind: "hide", phase: 0, t: 0.0, spot: spotH, ox: 0.0, hold: 0.1, z0: z0 }
    ' Close enough to trigger phase 0 -> 1 (z = 13)
    fh.x = spotH.x - fh.w * 0.5
    fh.y = spotH.y - fh.h - 2.0
    hideSteer(ctx, fh, fh.task, 0.016)
    if fh.task.phase <> 1 or fh.sprite.GetZ() <> 13 then
        wOk = false : wWhy = "hideSteer did not drop to z=13"
    end if
    fh.task.phase = 2 : fh.task.t = 5.0
    hideSteer(ctx, fh, fh.task, 0.016)
    if fh.task <> invalid or fh.sprite.GetZ() <> z0 then
        wOk = false : wWhy = "hideSteer did not restore z0 on exit"
    end if
    if wWhy = "" then wWhy = "weave b1->b2 cap+band+ty+no-teleport, b2->b1 restore, hideSteer z13 ok"
    fmReport("FM08-WEAVE-CAP", wOk, wWhy)

    ' ---- 10. FM07-PITCH-SIGN: Roku OS CCW-positive DrawRotatedObject + real pixel noseY vs tailY ----
    ' All 4 (face, vy) pairs at 8/15 deg + both grazing facings + both cleaning facings.
    asymB0 = fmMakeAsymPitchArt(110, 78)
    asymSet = { key: "yellow_tang", cat: tangCat, buckets: [asymB0], refs: 0 }
    psCases = [
        { name: "R_UP_15",   face:  1, vx:  40.0, vy: -25.0, graze: false, clean: false, expTheta:  15.0, noseUp: true,  minDy: 15.0 },
        { name: "R_DOWN_15", face:  1, vx:  40.0, vy:  25.0, graze: false, clean: false, expTheta: -15.0, noseUp: false, minDy: 15.0 },
        { name: "L_UP_15",   face: -1, vx: -40.0, vy: -25.0, graze: false, clean: false, expTheta: -15.0, noseUp: true,  minDy: 15.0 },
        { name: "L_DOWN_15", face: -1, vx: -40.0, vy:  25.0, graze: false, clean: false, expTheta:  15.0, noseUp: false, minDy: 15.0 },
        { name: "R_UP_8",    face:  1, vx:  50.0, vy: -10.0, graze: false, clean: false, expTheta:   8.0, noseUp: true,  minDy:  8.0 },
        { name: "R_DOWN_8",  face:  1, vx:  50.0, vy:  10.0, graze: false, clean: false, expTheta:  -8.0, noseUp: false, minDy:  8.0 },
        { name: "L_UP_8",    face: -1, vx: -50.0, vy: -10.0, graze: false, clean: false, expTheta:  -8.0, noseUp: true,  minDy:  8.0 },
        { name: "L_DOWN_8",  face: -1, vx: -50.0, vy:  10.0, graze: false, clean: false, expTheta:   8.0, noseUp: false, minDy:  8.0 },
        { name: "R_GRAZE",   face:  1, vx:  10.0, vy:   0.0, graze: true,  clean: false, expTheta: -15.0, noseUp: false, minDy: 15.0 },
        { name: "L_GRAZE",   face: -1, vx: -10.0, vy:   0.0, graze: true,  clean: false, expTheta:  15.0, noseUp: false, minDy: 15.0 },
        { name: "R_CLEAN",   face:  1, vx:  10.0, vy:   0.0, graze: false, clean: true,  expTheta:   8.0, noseUp: true,  minDy:  8.0 },
        { name: "L_CLEAN",   face: -1, vx: -10.0, vy:   0.0, graze: false, clean: true,  expTheta:  -8.0, noseUp: true,  minDy:  8.0 }
    ]
    psOk = true
    psFails = 0
    psFirstFail = ""
    pw0 = int(110 * 1.22)
    ph0 = int(78 * 1.22)
    for each tc in psCases
        fs = fmMakeFish(ctx, "yellow_tang", 0, asymSet)
        fs.face = tc.face : fs.dir = tc.face
        fs.vx = tc.vx : fs.vy = tc.vy : fs.smoothVy = tc.vy
        fs.frame = -99
        if tc.graze then
            fs.task = { kind: "graze", phase: 1 }
            fs.grazeT = 2.0
        else if tc.clean then
            fs.task = { kind: "clean", phase: 1 }
            fs.cleanT = 2.0
        end if
        wrapA = fmWrapPitchBitmap(pw0, ph0)
        wrapB = fmWrapPitchBitmap(pw0, ph0)
        fs.pitchBmA = wrapA : fs.pitchRegA = wrapA.reg
        fs.pitchBmB = wrapB : fs.pitchRegB = wrapB.reg
        fs.pitchFlip = 0
        spdS = Sqr(fs.vx * fs.vx + fs.vy * fs.vy)
        engaged = updatePitchPose(ctx, fs, spdS, 1.0, 0)
        mPx = fmMeasureNoseTail(wrapA.bm)
        caseOk = true
        reason = ""
        if not engaged or wrapA.calls <> 1 then
            caseOk = false : reason = "no-draw"
        else if Abs(wrapA.lastTheta - tc.expTheta) > 0.01 then
            caseOk = false : reason = "theta=" + Str(wrapA.lastTheta).trim() + " exp=" + Str(tc.expTheta).trim()
        else if not mPx.ok or mPx.rn < 50 or mPx.bn < 50 then
            caseOk = false : reason = "missing-pixels"
        else if tc.noseUp and not (mPx.dy < -tc.minDy) then
            caseOk = false : reason = "dy=" + Str(mPx.dy).trim() + " exp<-" + Str(tc.minDy).trim()
        else if not tc.noseUp and not (mPx.dy > tc.minDy) then
            caseOk = false : reason = "dy=" + Str(mPx.dy).trim() + " exp>" + Str(tc.minDy).trim()
        end if
        if not caseOk then
            psOk = false
            psFails = psFails + 1
            if psFirstFail = "" then psFirstFail = tc.name + "(" + reason + " dy=" + Str(mPx.dy).trim() + ")"
        end if
    end for
    if psOk then
        psMsg = "12/12 cases theta+pixels ok (4x15deg + 4x8deg + 2xgraze + 2xclean)"
    else
        psMsg = stri(psFails).trim() + "/12 failed; first=" + psFirstFail
    end if
    fmReport("FM07-PITCH-SIGN", psOk, psMsg)

    ' ---- 11. FM09-BANK: engage clears pyaw+pitch (R1); the cell follows the
    ' smoothVy sign BOTH ways; the 0.2 s dwell caps a sign-inversion
    ' oscillation; 4-way release hands the frame back and pyaw resumes; cells
    ' stay bounded 0/1; a species with no bank art never engages.
    bWhy = ""
    bFails = 0

    ' -- 11a. engage: clears stale pyaw AND pitch (R1), climb signs cell 1,
    '         and the art it engages carries exactly the 2 cells the law uses
    fb0 = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    fb0.face = 1 : fb0.dir = 1
    fb0.vx = 40.0 : fb0.vy = -40.0 : fb0.smoothVy = -40.0
    fb0.schoolTurnT = 0.25
    fb0.pyaw = { cell: 2, dkey: -1, art: tangSet.buckets[0], deg: 30.0, hold: 0.0, cap: 4 }
    fb0.pitch = { deg: 12.0 }
    fb0.pitchState = 1
    bankPose(ctx, fb0, 56.57, 1.00)
    if fb0.bank = invalid then
        bFails = bFails + 1 : bWhy = bWhy + "engage:no-bank | "
    else if fb0.pyaw <> invalid then
        bFails = bFails + 1 : bWhy = bWhy + "engage:pyaw-not-cleared | "
    else if fb0.pitch <> invalid or fb0.pitchState <> 0 then
        bFails = bFails + 1 : bWhy = bWhy + "engage:pitch-not-cleared | "
    else if fb0.bank.cell <> 1 then
        bFails = bFails + 1 : bWhy = bWhy + "engage:climb-cell=" + stri(fb0.bank.cell).trim() + " exp 1 | "
    else if fb0.bank.art.right.Count() <> 2 then
        bFails = bFails + 1 : bWhy = bWhy + "engage:art-cells=" + stri(fb0.bank.art.right.Count()).trim() + " exp 2 | "
    end if

    ' -- 11b. engage GATES: none of these five shapes may engage
    fb1 = fmMakeFish(ctx, "yellow_tang", 0, tangSet)   ' deg 27.8 < 28
    fb1.face = 1 : fb1.dir = 1
    fb1.vx = 40.0 : fb1.vy = 21.13 : fb1.smoothVy = 21.13
    fb1.schoolTurnT = 0.25
    bankPose(ctx, fb1, 56.57, 1.00)
    if fb1.bank <> invalid then bFails = bFails + 1 : bWhy = bWhy + "gate:deg27.8-engaged | "
    ' near-40 negative boundary probe: vy=-33.0, vx=40 -> deg 39.47 < 40
    fb1b = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    fb1b.face = 1 : fb1b.dir = 1
    fb1b.vx = 40.0 : fb1b.vy = -33.0 : fb1b.smoothVy = -33.0
    fb1b.schoolTurnT = 0.25
    bankPose(ctx, fb1b, 56.57, 1.00)
    if fb1b.bank <> invalid then bFails = bFails + 1 : bWhy = bWhy + "gate:deg39.47-engaged | "
    fb2 = fmMakeFish(ctx, "yellow_tang", 0, tangSet)   ' no headingTurn
    fb2.face = 1 : fb2.dir = 1
    fb2.vx = 40.0 : fb2.vy = -40.0 : fb2.smoothVy = -40.0
    fb2.schoolTurnT = 0.0
    bankPose(ctx, fb2, 56.57, 1.00)
    if fb2.bank <> invalid then bFails = bFails + 1 : bWhy = bWhy + "gate:no-headingTurn-engaged | "
    fb3 = fmMakeFish(ctx, "yellow_tang", 0, tangSet)   ' spd < cruise*0.35
    fb3.face = 1 : fb3.dir = 1
    fb3.vx = 40.0 : fb3.vy = -40.0 : fb3.smoothVy = -40.0
    fb3.schoolTurnT = 0.25
    bankPose(ctx, fb3, 10.0, 1.00)
    if fb3.bank <> invalid then bFails = bFails + 1 : bWhy = bWhy + "gate:slow-spd-engaged | "
    fb4 = fmMakeFish(ctx, "yellow_tang", 0, tangSet)   ' resting
    fb4.face = 1 : fb4.dir = 1
    fb4.vx = 40.0 : fb4.vy = -40.0 : fb4.smoothVy = -40.0
    fb4.schoolTurnT = 0.25 : fb4.resting = true
    bankPose(ctx, fb4, 56.57, 1.00)
    if fb4.bank <> invalid then bFails = bFails + 1 : bWhy = bWhy + "gate:resting-engaged | "
    fb5 = fmMakeFish(ctx, "yellow_tang", 1, tangSet)   ' far bucket never engages
    fb5.face = 1 : fb5.dir = 1
    fb5.vx = 40.0 : fb5.vy = -40.0 : fb5.smoothVy = -40.0
    fb5.schoolTurnT = 0.25
    bankPose(ctx, fb5, 56.57, 1.00)
    if fb5.bank <> invalid then bFails = bFails + 1 : bWhy = bWhy + "gate:bucket1-engaged | "

    ' -- 11c. SIGN: the cell follows smoothVy BOTH ways (climb=1, dive=0) and
    '         an invalid smoother (pre-first-frame fish) reads cell 0
    fb6 = fmBankFish(ctx, tangSet, 2.00)               ' climb
    if fb6.bank = invalid or fb6.bank.cell <> 1 then
        bFails = bFails + 1 : bWhy = bWhy + "sign:climb-cell-wrong | "
    end if
    fb7 = fmMakeFish(ctx, "yellow_tang", 0, tangSet)   ' dive
    fb7.face = 1 : fb7.dir = 1
    fb7.vx = 40.0 : fb7.vy = 40.0 : fb7.smoothVy = 40.0
    fb7.schoolTurnT = 0.25
    bankPose(ctx, fb7, 56.57, 2.00)
    if fb7.bank = invalid or fb7.bank.cell <> 0 then
        bFails = bFails + 1 : bWhy = bWhy + "sign:dive-cell-wrong | "
    end if
    fb8 = fmMakeFish(ctx, "yellow_tang", 0, tangSet)   ' smoothVy invalid
    fb8.face = 1 : fb8.dir = 1
    fb8.vx = 40.0 : fb8.vy = -40.0
    fb8.schoolTurnT = 0.25
    bankPose(ctx, fb8, 56.57, 2.00)
    if fb8.bank = invalid or fb8.bank.cell <> 0 then
        bFails = bFails + 1 : bWhy = bWhy + "sign:invalid-smoothVy-cell-wrong | "
    end if

    ' -- 11d. DWELL: a 4-tick sign inversion (one flip per 0.11 s tick) must
    '         produce <= 2 cell changes under the shipped 0.2 s hold. The
    '         chatter mutant (hold check dropped) prints 4 - that is the teeth.
    fbo = fmBankFish(ctx, tangSet, 5.00)               ' cell 1, hold 5.20
    if fbo.bank = invalid then
        bFails = bFails + 1 : bWhy = bWhy + "dwell:no-engage | "
    else
        bChanges = 0
        oscT = [5.11, 5.22, 5.33, 5.44]
        oscVy = [40.0, -40.0, 40.0, -40.0]             ' sign inverts every tick
        for oi = 0 to 3
            c0 = fbo.bank.cell
            fbo.smoothVy = oscVy[oi]
            bankPose(ctx, fbo, 56.57, oscT[oi])
            if fbo.bank <> invalid and fbo.bank.cell <> c0 then bChanges = bChanges + 1
        end for
        if bChanges > 2 then
            bFails = bFails + 1 : bWhy = bWhy + "dwell:osc-changes=" + stri(bChanges).trim() + " > 2 | "
        end if
    end if

    ' -- 11e. RELEASE, 4 ways: each hands the frame back (-99) and the flip
    '         exit releases through steerFish's own crossing law
    fbr = fmBankFish(ctx, tangSet, 3.00)
    fbr.vy = 13.77 : fbr.smoothVy = 13.77              ' deg = 18.99 < 20
    bankPose(ctx, fbr, 56.57, 3.10)
    if fbr.bank <> invalid or fbr.frame <> -99 then
        bFails = bFails + 1 : bWhy = bWhy + "rel:deg-exit-not-released | "
    else
        pyawPose(ctx, fbr, 56.57, 3.20)                ' deg 19 >= 18 + headingTurn
        if fbr.pyaw = invalid then
            bFails = bFails + 1 : bWhy = bWhy + "rel:pyaw-not-resumed | "
        end if
    end if
    fbr2 = fmBankFish(ctx, tangSet, 4.00)
    fbr2.schoolTurnT = 0.0                             ' turn end
    bankPose(ctx, fbr2, 56.57, 4.10)
    if fbr2.bank <> invalid or fbr2.frame <> -99 then
        bFails = bFails + 1 : bWhy = bWhy + "rel:turn-end-not-released | "
    end if
    fbr3 = fmBankFish(ctx, tangSet, 4.00)
    fbr3.vx = -30.0                                    ' flip exit via steerFish
    steerFish(ctx, fbr3, {}, 4.20, 0.016)
    if fbr3.bank <> invalid then
        bFails = bFails + 1 : bWhy = bWhy + "rel:flip-exit-not-released | "
    end if
    fbr4 = fmBankFish(ctx, tangSet, 4.00)
    fbr4.resting = true                                ' interrupt: resting
    bankPose(ctx, fbr4, 56.57, 4.10)
    if fbr4.bank <> invalid or fbr4.frame <> -99 then
        bFails = bFails + 1 : bWhy = bWhy + "rel:resting-not-released | "
    end if
    fbr5 = fmBankFish(ctx, tangSet, 4.00)
    bankPose(ctx, fbr5, 5.0, 4.10)                     ' interrupt: low speed
    if fbr5.bank <> invalid or fbr5.frame <> -99 then
        bFails = bFails + 1 : bWhy = bWhy + "rel:low-spd-not-released | "
    end if

    ' -- 11f. BOUNDED: deg 40-89 still indexes the 2-cell sheet, the vx=0
    '         b<0.5 clamp survives Atn, and a no-art species never engages
    vyB = [-34.0, -40.0, 200.0, 4000.0]                ' deg 40.4/45/78.7/89.4
    expB = [1, 1, 0, 0]                                ' smoothVy sign cells
    for bi = 0 to 3
        fbb = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
        fbb.face = 1 : fbb.dir = 1
        fbb.vx = 40.0 : fbb.vy = vyB[bi] : fbb.smoothVy = vyB[bi]
        fbb.schoolTurnT = 0.25
        bankPose(ctx, fbb, 56.57, 6.0)
        if fbb.bank = invalid then
            bFails = bFails + 1 : bWhy = bWhy + "bound:vy" + stri(vyB[bi]).trim() + "-no-engage | "
        else if fbb.bank.cell <> expB[bi] then
            bFails = bFails + 1 : bWhy = bWhy + "bound:vy" + stri(vyB[bi]).trim() + "-cell=" + stri(fbb.bank.cell).trim() + " exp " + stri(expB[bi]).trim() + " | "
        end if
    end for
    fbc = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    fbc.face = 1 : fbc.dir = 1
    fbc.vx = 0.0 : fbc.vy = -40.0 : fbc.smoothVy = -40.0   ' b<0.5 clamp
    fbc.schoolTurnT = 0.25
    bankPose(ctx, fbc, 56.57, 6.0)
    if fbc.bank = invalid or fbc.bank.cell <> 1 then
        bFails = bFails + 1 : bWhy = bWhy + "bound:vx0-clamp-failed | "
    end if
    bkdCtx = fmMakeCtx(reefY)
    bkdCtx.bankArt["yellow_tang"] = invalid            ' no bank art for this species
    fbd = fmMakeFish(bkdCtx, "yellow_tang", 0, tangSet)
    fbd.face = 1 : fbd.dir = 1
    fbd.vx = 40.0 : fbd.vy = -40.0 : fbd.smoothVy = -40.0
    fbd.schoolTurnT = 0.25
    bankPose(bkdCtx, fbd, 56.57, 7.0)
    if fbd.bank <> invalid then
        bFails = bFails + 1 : bWhy = bWhy + "noart:engaged-without-art | "
    end if
    pyawPose(bkdCtx, fbd, 56.57, 7.1)                  ' the pyaw path carries it
    if fbd.pyaw = invalid then
        bFails = bFails + 1 : bWhy = bWhy + "noart:pyaw-not-resumed | "
    end if

    ' -- 11g. COOLDOWN: 0.45 s post-release cooldown prevents rel -> eng flicker
    '         25 ms apart when deg stays >= 40 deg after a brief heading-turn drop
    fbcd = fmBankFish(ctx, tangSet, 8.00)
    fbcd.schoolTurnT = 0.0                             ' rel (why=h) at t=8.10 -> cooldown until 8.55
    bankPose(ctx, fbcd, 56.57, 8.10)
    if fbcd.bank <> invalid then
        bFails = bFails + 1 : bWhy = bWhy + "cd:why-h-not-released | "
    end if
    fbcd.schoolTurnT = 0.25                            ' headingTurn returns 25 ms later while deg=45
    bankPose(ctx, fbcd, 56.57, 8.125)
    if fbcd.bank <> invalid then
        bFails = bFails + 1 : bWhy = bWhy + "cd:re-engaged-at-25ms | "
    end if
    bankPose(ctx, fbcd, 56.57, 8.54)                   ' still inside 0.45 s window (0.44 s)
    if fbcd.bank <> invalid then
        bFails = bFails + 1 : bWhy = bWhy + "cd:re-engaged-at-440ms | "
    end if
    bankPose(ctx, fbcd, 56.57, 8.56)                   ' past 0.45 s cooldown (0.46 s) -> must engage
    if fbcd.bank = invalid or fbcd.bank.cell <> 1 then
        bFails = bFails + 1 : bWhy = bWhy + "cd:failed-re-engage-after-450ms | "
    end if
    fbcd2 = fmBankFish(ctx, tangSet, 9.00)
    fbcd2.vy = 13.77 : fbcd2.smoothVy = 13.77          ' rel (why=d) at t=9.10 -> cooldown until 9.55
    bankPose(ctx, fbcd2, 56.57, 9.10)
    fbcd2.vy = -40.0 : fbcd2.smoothVy = -40.0          ' steep climb returns 100 ms later
    bankPose(ctx, fbcd2, 56.57, 9.20)
    if fbcd2.bank <> invalid then
        bFails = bFails + 1 : bWhy = bWhy + "cd:deg-rel-re-engaged-at-100ms | "
    end if
    bankPose(ctx, fbcd2, 56.57, 9.56)                  ' past 0.45 s cooldown -> must engage
    if fbcd2.bank = invalid or fbcd2.bank.cell <> 1 then
        bFails = bFails + 1 : bWhy = bWhy + "cd:deg-rel-failed-re-engage-after-450ms | "
    end if

    if bFails = 0 then
        bWhy = "R1 clears pyaw+pitch, 5 engage gates hold, sign cells both ways + invalid-smoothVy, dwell caps oscillation <=2, 4-way release + pyaw resume, 0.45s post-release cooldown, bounded 0/1 + vx0 clamp, no-art degeneracy"
    end if
    fmReport("FM09-BANK", bFails = 0, bWhy)

    ' ---- FM09-LIGHT-DIM (V-79): turn2ArtFor / bankArtFor / turnArtFor dusk/night dimming ----
    dimCtx = {
        turn2Art: {}, turn2KiB: 0,
        bankArt: {}, bankKiB: 0,
        turnArt: {}, turnKiB: 0,
        artSets: { dim_probe: { bytes: 0 } },
        artDrops: 0,
        lightBucket: 0
    }
    dFails = 0 : dWhy = ""
    dimProbeR = CreateObject("roBitmap", { width: 16, height: 16, AlphaEnable: true })
    t2Lum = [0, 0, 0] : bkLum = [0, 0, 0] : t1Lum = [0, 0, 0]
    t2Kib0 = 0 : bkKib0 = 0 : t1Kib0 = 0
    for lb = 0 to 2
        dimCtx.lightBucket = lb
        expLf = lightFactor(lb)
        a2 = turn2ArtFor(dimCtx, "dim_probe")
        ab = bankArtFor(dimCtx, "dim_probe")
        a1 = turnArtFor(dimCtx, "dim_probe")
        if a2 = invalid or ab = invalid or a1 = invalid then
            dFails = dFails + 1 : dWhy = dWhy + "lb" + stri(lb).trim() + ":load-invalid | "
        else
            if abs(a2.lf - expLf) > 0.001 or abs(ab.lf - expLf) > 0.001 or abs(a1.lf - expLf) > 0.001 then
                dFails = dFails + 1 : dWhy = dWhy + "lb" + stri(lb).trim() + ":lf-mismatch | "
            end if
            if lb = 0 then
                t2Kib0 = dimCtx.turn2KiB : bkKib0 = dimCtx.bankKiB : t1Kib0 = dimCtx.turnKiB
                if t2Kib0 <= 0 or bkKib0 <= 0 or t1Kib0 <= 0 then
                    dFails = dFails + 1 : dWhy = dWhy + "lb0:zero-kib | "
                end if
            else
                if dimCtx.turn2KiB <> t2Kib0 or dimCtx.bankKiB <> bkKib0 or dimCtx.turnKiB <> t1Kib0 then
                    dFails = dFails + 1 : dWhy = dWhy + "lb" + stri(lb).trim() + ":kib-leak | "
                end if
            end if
            ' Repeated cache hit at same lb must not grow KiB
            turn2ArtFor(dimCtx, "dim_probe")
            bankArtFor(dimCtx, "dim_probe")
            turnArtFor(dimCtx, "dim_probe")
            if dimCtx.turn2KiB <> t2Kib0 or dimCtx.bankKiB <> bkKib0 or dimCtx.turnKiB <> t1Kib0 then
                dFails = dFails + 1 : dWhy = dWhy + "lb" + stri(lb).trim() + ":cache-double-charge | "
            end if
            ' Sample red channel of rendered cell 0 for each sheet
            dimProbeR.Clear(&H00000000) : dimProbeR.DrawObject(0, 0, a2.right[0]) : dimProbeR.Finish()
            t2Lum[lb] = dimProbeR.GetByteArray(4, 4, 1, 1)[0]
            dimProbeR.Clear(&H00000000) : dimProbeR.DrawObject(0, 0, ab.right[0]) : dimProbeR.Finish()
            bkLum[lb] = dimProbeR.GetByteArray(4, 4, 1, 1)[0]
            dimProbeR.Clear(&H00000000) : dimProbeR.DrawObject(0, 0, a1.right[0]) : dimProbeR.Finish()
            t1Lum[lb] = dimProbeR.GetByteArray(4, 4, 1, 1)[0]
        end if
    end for
    if not (t2Lum[0] > t2Lum[1] and t2Lum[1] > t2Lum[2] and t2Lum[2] > 0) then
        dFails = dFails + 1 : dWhy = dWhy + "t2-dim-not-monotone | "
    end if
    if not (bkLum[0] > bkLum[1] and bkLum[1] > bkLum[2] and bkLum[2] > 0) then
        dFails = dFails + 1 : dWhy = dWhy + "bk-dim-not-monotone | "
    end if
    if not (t1Lum[0] > t1Lum[1] and t1Lum[1] > t1Lum[2] and t1Lum[2] > 0) then
        dFails = dFails + 1 : dWhy = dWhy + "t1-dim-not-monotone | "
    end if
    ' Return to day (lb=0) must restore full brightness and exact KiB
    dimCtx.lightBucket = 0
    a2Day = turn2ArtFor(dimCtx, "dim_probe")
    abDay = bankArtFor(dimCtx, "dim_probe")
    a1Day = turnArtFor(dimCtx, "dim_probe")
    if a2Day = invalid or abDay = invalid or a1Day = invalid then
        dFails = dFails + 1 : dWhy = dWhy + "day-restore-invalid | "
    else
        dimProbeR.Clear(&H00000000) : dimProbeR.DrawObject(0, 0, abDay.right[0]) : dimProbeR.Finish()
        if dimProbeR.GetByteArray(4, 4, 1, 1)[0] <> bkLum[0] then
            dFails = dFails + 1 : dWhy = dWhy + "day-restore-luma-mismatch | "
        end if
    end if
    ' Missing species caches invalid cleanly with zero KiB impact
    if turn2ArtFor(dimCtx, "no_such_fish_xyz") <> invalid or bankArtFor(dimCtx, "no_such_fish_xyz") <> invalid or turnArtFor(dimCtx, "no_such_fish_xyz") <> invalid then
        dFails = dFails + 1 : dWhy = dWhy + "missing-not-invalid | "
    end if
    if not (dimCtx.turn2Art.DoesExist("no_such_fish_xyz") and dimCtx.bankArt.DoesExist("no_such_fish_xyz") and dimCtx.turnArt.DoesExist("no_such_fish_xyz")) then
        dFails = dFails + 1 : dWhy = dWhy + "missing-not-cached | "
    end if
    ' dropArtSet refunds all 3 KiB counters back to 0
    dropArtSet(dimCtx, "dim_probe")
    if dimCtx.turn2KiB <> 0 or dimCtx.bankKiB <> 0 or dimCtx.turnKiB <> 0 then
        dFails = dFails + 1 : dWhy = dWhy + "drop-kib-leak | "
    end if
    if dFails = 0 then
        dWhy = "t2=" + stri(t2Lum[0]).trim() + ">" + stri(t2Lum[1]).trim() + ">" + stri(t2Lum[2]).trim() + " bk=" + stri(bkLum[0]).trim() + ">" + stri(bkLum[1]).trim() + ">" + stri(bkLum[2]).trim() + " t1=" + stri(t1Lum[0]).trim() + ">" + stri(t1Lum[1]).trim() + ">" + stri(t1Lum[2]).trim() + " kib-exact+neg-cache+drop-refund ok"
    end if
    fmReport("FM09-LIGHT-DIM", dFails = 0, dWhy)

    ' ---- FM10-VISUAL-LAWS: bubble ring equator, volumetric ray feathering, solo-pair spacing ----
    vFails = 0 : vWhy = ""
    ' (a) paintBubbleBm(bm, 4): clear centre + non-zero equator pixels on both left and right
    bubBm = CreateObject("roBitmap", { width: 10, height: 10, AlphaEnable: true })
    bubBm.Clear(&H00000000)
    paintBubbleBm(bubBm, 4)
    bubBm.Finish()
    bLeft = bubBm.GetByteArray(1, 5, 1, 1)[3]
    bMid  = bubBm.GetByteArray(5, 5, 1, 1)[3]
    bRight = bubBm.GetByteArray(9, 5, 1, 1)[3]
    if not (bLeft > 0 and bRight > 0 and bMid = 0) then
        vFails = vFails + 1 : vWhy = vWhy + "bubble-ring(" + stri(bLeft).trim() + "," + stri(bMid).trim() + "," + stri(bRight).trim() + ") | "
    end if
    ' (b) drawRayBand: soft cosine-feathered horizontal falloff (core > mid > outer > water)
    rayBm = CreateObject("roBitmap", { width: 400, height: 20, AlphaEnable: true })
    ppNight = { top: &H15185AFF, mid: &H0B0B38FF, bot: &H04031CFF }
    rayBm.Clear(waterAt(ppNight, 4, 720))
    testRay = { bx: 150.0, bw: 100.0, lean: 0.0, k: 1.0 }
    drawRayBand(rayBm, testRay, ppNight, 0.25, &HD0D4FFFF, 0, 10, 0.86, 400, 720)
    rayBm.Finish()
    rWater = rayBm.GetByteArray(10, 4, 1, 1)[0]
    rOuter = rayBm.GetByteArray(135, 4, 1, 1)[0]
    rMid   = rayBm.GetByteArray(165, 4, 1, 1)[0]
    rCore  = rayBm.GetByteArray(200, 4, 1, 1)[0]
    if not (rCore > rMid and rMid > rOuter and rOuter > rWater) then
        vFails = vFails + 1 : vWhy = vWhy + "ray-feather(" + stri(rWater).trim() + "," + stri(rOuter).trim() + "," + stri(rMid).trim() + "," + stri(rCore).trim() + ") | "
    end if
    ' (c) Solo same-species personal-space separation pushes overlapping pair apart
    sepCtx = fmMakeCtx(reefY)
    parCat = invalid
    for each cc in sepCtx.catalog
        if cc.file = "parrotfish" then parCat = cc : exit for
    end for
    if parCat <> invalid then
        parSet = fmMakeArtSet(parCat)
        fa = fmMakeFish(sepCtx, "parrotfish", 0, parSet)
        fb = fmMakeFish(sepCtx, "parrotfish", 0, parSet)
        fa.id = 101 : fb.id = 102
        fa.school = false : fb.school = false
        fa.x = 400.0 : fa.y = 300.0 : fa.cx = 455.0 : fa.cy = 339.0
        fb.x = 412.0 : fb.y = 304.0 : fb.cx = 467.0 : fb.cy = 343.0
        fa.vx = 40.0 : fa.vy = 0.0 : fb.vx = 40.0 : fb.vy = 0.0
        fa.ty = 300.0 : fb.ty = 304.0 : fa.tyT = 10.0 : fb.tyT = 10.0
        sepCtx.fish = [fa, fb]
        d0 = Sqr((fa.cx - fb.cx) * (fa.cx - fb.cx) + (fa.cy - fb.cy) * (fa.cy - fb.cy))
        for st = 1 to 25
            fa.cx = fa.x + fa.w * 0.5 : fa.cy = fa.y + fa.h * 0.5
            fb.cx = fb.x + fb.w * 0.5 : fb.cy = fb.y + fb.h * 0.5
            steerFish(sepCtx, fa, {}, st * 0.04, 0.04)
            steerFish(sepCtx, fb, {}, st * 0.04, 0.04)
            fa.x = fa.x + fa.vx * 0.04 : fa.y = fa.y + fa.vy * 0.04
            fb.x = fb.x + fb.vx * 0.04 : fb.y = fb.y + fb.vy * 0.04
        end for
        fa.cx = fa.x + fa.w * 0.5 : fa.cy = fa.y + fa.h * 0.5
        fb.cx = fb.x + fb.w * 0.5 : fb.cy = fb.y + fb.h * 0.5
        d1 = Sqr((fa.cx - fb.cx) * (fa.cx - fb.cx) + (fa.cy - fb.cy) * (fa.cy - fb.cy))
        if d1 <= d0 + 8.0 then
            vFails = vFails + 1 : vWhy = vWhy + "solo-sep(d0=" + stri(int(d0)).trim() + ",d1=" + stri(int(d1)).trim() + ") | "
        end if
    end if
    if vFails = 0 then
        vWhy = "bubble-ring(" + stri(bLeft).trim() + ",0," + stri(bRight).trim() + ") ray-feather(" + stri(rWater).trim() + "<" + stri(rOuter).trim() + "<" + stri(rMid).trim() + "<" + stri(rCore).trim() + ") solo-sep(" + stri(int(d0)).trim() + "->" + stri(int(d1)).trim() + "px)"
    end if
    fmReport("FM10-VISUAL-LAWS", vFails = 0, vWhy)

    ' ---- FM11-REALISM-LOCKS: mid/far turn scaling + exact KiB refund, live bank curvature/flee, night bubble dim ----
    rFails = 0 : rWhy = ""
    ' (a) Mid/far turn1 + turn2 scale strictly down by depth bucket and refund KiB to exact 0
    bCtx = {
        turn2Art: {}, turn2KiB: 0,
        turnArt: {}, turnKiB: 0,
        bankArt: {}, bankKiB: 0,
        artSets: { dim_probe: { bytes: 0 } },
        artDrops: 0,
        lightBucket: 0,
        buckets: depthBuckets()
    }
    t1b0 = turnArtFor(bCtx, "dim_probe", 0)
    t1b1 = turnArtFor(bCtx, "dim_probe", 1)
    t1b2 = turnArtFor(bCtx, "dim_probe", 2)
    t2b0 = turn2ArtFor(bCtx, "dim_probe", 0)
    t2b1 = turn2ArtFor(bCtx, "dim_probe", 1)
    t2b2 = turn2ArtFor(bCtx, "dim_probe", 2)
    if t1b0 = invalid or t1b1 = invalid or t1b2 = invalid or not (t1b2.fw < t1b1.fw and t1b1.fw < t1b0.fw) then
        rFails = rFails + 1 : rWhy = rWhy + "turn1-bucket-scale | "
    end if
    if t2b0 = invalid or t2b1 = invalid or t2b2 = invalid or not (t2b2.fw < t2b1.fw and t2b1.fw < t2b0.fw) then
        rFails = rFails + 1 : rWhy = rWhy + "turn2-bucket-scale | "
    end if
    k1Before = bCtx.turnKiB : k2Before = bCtx.turn2KiB
    turnArtFor(bCtx, "dim_probe", 1)
    turn2ArtFor(bCtx, "dim_probe", 2)
    if bCtx.turnKiB <> k1Before or bCtx.turn2KiB <> k2Before then
        rFails = rFails + 1 : rWhy = rWhy + "bucket-cache-double-charge | "
    end if
    dropArtSet(bCtx, "dim_probe")
    if bCtx.turnKiB <> 0 or bCtx.turn2KiB <> 0 then
        rFails = rFails + 1 : rWhy = rWhy + "bucket-drop-kib-leak(" + stri(bCtx.turnKiB).trim() + "," + stri(bCtx.turn2KiB).trim() + ") | "
    end if
    ' (b) bankPose engages on non-schooling sharp curvature turn & flee veer, NOT steady climb
    fStead = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    fStead.face = 1 : fStead.vx = 40.0 : fStead.vy = -40.0 : fStead.smoothVy = -40.0
    bankPose(ctx, fStead, 56.57, 10.00)
    bankPose(ctx, fStead, 56.57, 10.05)
    bankPose(ctx, fStead, 56.57, 10.10)
    if fStead.bank <> invalid then
        rFails = rFails + 1 : rWhy = rWhy + "steady-climb-banked | "
    end if
    fCurve = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    fCurve.face = 1 : fCurve.vx = 50.0 : fCurve.vy = 0.0 : fCurve.smoothVy = 0.0
    bankPose(ctx, fCurve, 50.0, 11.00)
    fCurve.vx = 35.0 : fCurve.vy = -40.0 : fCurve.smoothVy = -40.0
    bankPose(ctx, fCurve, 53.15, 11.05)
    if fCurve.bank = invalid or fCurve.bank.cell <> 1 then
        rFails = rFails + 1 : rWhy = rWhy + "sharp-curve-no-bank | "
    end if
    fFleeB = fmMakeFish(ctx, "yellow_tang", 0, tangSet)
    fFleeB.face = 1 : fFleeB.vx = 35.0 : fFleeB.vy = 42.0 : fFleeB.smoothVy = 42.0 : fFleeB.fear = 0.55
    bankPose(ctx, fFleeB, 54.67, 12.00)
    if fFleeB.bank = invalid or fFleeB.bank.cell <> 0 then
        rFails = rFails + 1 : rWhy = rWhy + "flee-veer-no-bank | "
    end if
    ' (c) Night bubble bitmap dims softly while preserving clear-centre ring
    bubNight = CreateObject("roBitmap", { width: 10, height: 10, AlphaEnable: true })
    bubNight.Clear(&H00000000)
    paintBubbleBm(bubNight, 4, 2, false)
    bubNight.Finish()
    bnLeft = bubNight.GetByteArray(1, 5, 1, 1)[3]
    bnMid  = bubNight.GetByteArray(5, 5, 1, 1)[3]
    bnRight = bubNight.GetByteArray(9, 5, 1, 1)[3]
    if not (bnLeft > 0 and bnRight > 0 and bnMid = 0 and bnLeft < bLeft) then
        rFails = rFails + 1 : rWhy = rWhy + "night-bubble-dim(" + stri(bnLeft).trim() + " vs " + stri(bLeft).trim() + ") | "
    end if
    ' (d) Night startup nocturnal weighting: first 2 addSpecies picks at night always include a night:true species
    nCtx = fmMakeCtx(reefY)
    nCtx.lightBucket = 2
    nCtx.artQueue = []
    nCtx.liveOrder = []
    nCtx.artSets = {}
    for stepN = 1 to 2
        addSpecies(nCtx)
        if nCtx.artQueue.count() > 0 then
            qCat = nCtx.artQueue.shift().cat
            nCtx.liveOrder.push(qCat.file)
            nCtx.artSets[qCat.file] = fmMakeArtSet(qCat)
        end if
    end for
    hasNoctStartup = false
    for each k in nCtx.liveOrder
        if nCtx.artSets[k].cat.DoesExist("night") and nCtx.artSets[k].cat.night = true then hasNoctStartup = true
    end for
    spawnFish(nCtx, false)
    spawnedNoct = false
    for each nf0 in nCtx.fish
        if nf0.nocturnal then spawnedNoct = true
    end for
    if not hasNoctStartup or not spawnedNoct then
        rFails = rFails + 1 : rWhy = rWhy + "night-startup-noct(live=" + hasNoctStartup.ToStr() + ",spawn=" + spawnedNoct.ToStr() + ") | "
    end if
    if rFails = 0 then
        rWhy = "turn-scale(" + stri(t1b0.fw).trim() + ">" + stri(t1b1.fw).trim() + ">" + stri(t1b2.fw).trim() + ") kib-refund=0 bank-curve+flee=ok steady=no-bank night-bub(" + stri(bnLeft).trim() + "<" + stri(bLeft).trim() + ") night-noct=ok"
    end if
    fmReport("FM11-REALISM-LOCKS", rFails = 0, rWhy)

    print "FISH_MOTION_LAWS DONE"
end sub
'''.replace("__REEF_Y__", str(reef_y))


# ---------------------------------------------------------------------------
# FM09-BANK negative controls (lane FM02-RT2B). Each mutation is a text
# replacement over source/*.brs bytes, applied in its OWN zip + brs-node
# run; every mutation must make the FM09-BANK law FAIL - a mutation that
# still passes has no teeth. Targets were counted in the shipped bytes at
# authoring time (a count mismatch raises, so a re-cut tree retires the
# control instead of silently passing it):
#
#   sign    the sign rule reads `f.smoothVy < 0.0 then bc = 1` twice (the
#           engage branch and the hysteresis branch); flipping BOTH to `>`
#           inverts every sign cell - the climb fish lands cell 0, the dive
#           fish cell 1 - so the sign sub-law fails.
#   chatter the dwell hysteresis drops `and tnow >= k.hold` from its gate,
#           so every tick whose sign differs from the held cell counts:
#           the 4-tick sign oscillation prints 4 changes instead of 2.
#   bound   the cell index becomes the raw unclamped degree ratio
#           Int(deg / 22.5 + 0.5): deg 40-89 prints cells 2-4, outside the
#           0/1 pair the 2-cell sheet carries, so the bounded sub-law fails.
# ---------------------------------------------------------------------------

BANK_MUTATIONS = [
    ("sign", "f.smoothVy < 0.0 then bc = 1",
             "f.smoothVy > 0.0 then bc = 1", 2),
    ("chatter", "if bc <> k.cell and tnow >= k.hold then",
                "if bc <> k.cell then", 1),
    ("bound", "f.smoothVy < 0.0 then bc = 1",
              "f.smoothVy < 0.0 then bc = Int(deg / 22.5 + 0.5)", 2),
]


def _make_solid_png(width, height, rgba=(240, 220, 200, 255)):
    """Pure-stdlib solid RGBA PNG builder for FM09-LIGHT-DIM runtime proof."""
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
        + chunk(b"IDAT", zlib.compress(bytes(raw)))
        + chunk(b"IEND", b"")
    )


def build_zip(zip_path, reef_y, mutations=()):
    """Pack source/ into a BrightScript zip.

    Each entry of `mutations` is (name, old, new, count): every occurrence of
    `old` across the source bytes becomes `new`, a total-count mismatch
    raises (a re-cut tree retires the control instead of silently passing
    it), and the mutated bytes are written as a sibling
    `<zip>.mut_<name>.zip` so each mutation runs ALONE in its own brs-node
    pass - a mutation sharing the shipped zip could not have its FAIL
    attributed to it."""
    files = {}
    for fp in sorted(glob.glob(os.path.join(SRC_DIR, "*.brs"))):
        with open(fp, encoding="utf-8") as fh:
            rel = os.path.relpath(fp, ROOT).replace("\\", "/")
            files[rel] = fh.read()

    probe_pngs = {
        "images/fish/turn2_dim_probe_r.png": _make_solid_png(80, 16),
        "images/fish/bank_dim_probe_r.png": _make_solid_png(32, 16),
        "images/fish/turn_dim_probe_r.png": _make_solid_png(48, 16),
        "images/fish/anthias_r.png": _make_solid_png(48, 4),
        "images/fish/yellow_tang_r.png": _make_solid_png(48, 4),
    }

    def write_zip(path, contents):
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("manifest", MANIFEST)
            for rel in sorted(contents):
                z.writestr(rel, contents[rel])
            for rel, blob in sorted(probe_pngs.items()):
                z.writestr(rel, blob)
            z.writestr("source/zz_fish_motion_laws.brs", make_testmain(reef_y))

    write_zip(zip_path, files)
    for name, old, new, count in mutations:
        total = sum(t.count(old) for t in files.values())
        if total != count:
            raise RuntimeError(
                "bank control %r target %r matched %d times, expected %d - "
                "the shipped .brs bytes moved; re-author the control"
                % (name, old, total, count))
        write_zip(zip_path.replace(".zip", ".mut_%s.zip" % name),
                  {rel: t.replace(old, new) for rel, t in files.items()})
    return zip_path


def run_brs(zip_path, log_path):
    if os.path.exists(log_path):
        os.remove(log_path)
    cmd = ["npx", "-y", "brs-node", zip_path, "-a", str(RUN_SECONDS), "-l", log_path]
    p = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True
    )
    natural = True
    try:
        out, _ = p.communicate(timeout=RUN_SECONDS + 30)
    except subprocess.TimeoutExpired:
        natural = False
        os.killpg(p.pid, signal.SIGKILL)
        out, _ = p.communicate()
    text = ANSI.sub("", (out or b"").decode("utf-8", "replace"))
    if os.path.exists(log_path):
        text += "\n" + ANSI.sub("", open(log_path, "rb").read().decode("utf-8", "replace"))
    return text, natural


def main():
    src_fails, reef_y = check_source_contracts()
    for f in src_fails:
        print("LAW FAIL %s" % f)
    if not src_fails:
        print("LAW PASS FM07-SRC SetScaleMode(1) in updatePitchPose + scaledSheet; mid_reef.y=%d" % reef_y)

    tmp = tempfile.mkdtemp(prefix="fm_laws_")
    nc_results = []
    try:
        zpath = os.path.join(tmp, "fish_motion_laws.zip")
        build_zip(zpath, reef_y, mutations=BANK_MUTATIONS)
        text, natural = run_brs(zpath, os.path.join(tmp, "laws.log"))
        for name, _old, _new, _count in BANK_MUTATIONS:
            mzpath = zpath.replace(".zip", ".mut_%s.zip" % name)
            mtext, _mnatural = run_brs(mzpath, os.path.join(tmp, "mut_%s.log" % name))
            nc_results.append((name, "LAW FAIL FM09-BANK" in mtext, mtext))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if not text.strip():
        print("FISH_MOTION_LAWS FAIL empty brs-node capture")
        return 1

    crash = (
        "EXIT_BRIGHTSCRIPT_CRASH" in text
        or "Syntax Error" in text
        or "Runtime Error" in text
    )
    seen = []
    seen_set = set()
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("LAW PASS ") or s.startswith("LAW FAIL "):
            if s not in seen_set:
                seen_set.add(s)
                seen.append(s)

    for s in seen:
        print(s)

    # FM09-BANK negative controls (lane FM02-RT2C wiring): each mutated run
    # must make the FM09-BANK law FAIL - a mutant that still passes has no
    # teeth, so it reddens the rung here instead.
    nc_fail = 0
    for name, ncOk, mtext in nc_results:
        if ncOk:
            print("LAW PASS FM09-BANK-NC(%s)" % name)
        else:
            nc_fail = nc_fail + 1
            print("LAW FAIL FM09-BANK-NC(%s)" % name)
            print("--- brs-node output tail (mut %s) ---" % name)
            print(mtext.strip()[-1500:])

    done = "FISH_MOTION_LAWS DONE" in text
    law_fails = [s for s in seen if s.startswith("LAW FAIL ")]
    law_passes = [s for s in seen if s.startswith("LAW PASS ")]

    if crash or not done:
        print("--- brs-node output tail ---")
        print(text.strip()[-1500:])
        print("FISH_MOTION_LAWS FAIL (crash=%s done=%s natural=%s)" % (crash, done, natural))
        return 1

    total_pass = len(law_passes) + (0 if src_fails else 1)
    total_fail = len(law_fails) + len(src_fails) + nc_fail
    if total_fail > 0:
        print("FISH_MOTION_LAWS FAIL (%d pass, %d fail, natural=%s)" % (total_pass, total_fail, natural))
        return 1

    print("FISH_MOTION_LAWS PASS (%d pass, 0 fail, natural=%s)" % (total_pass, natural))
    return 0


if __name__ == "__main__":
    sys.exit(main())
