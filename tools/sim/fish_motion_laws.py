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

Usage: /home/josh/.venvs/aquarium/bin/python tools/sim/fish_motion_laws.py
Exit 0 iff every law prints PASS and brs-node exits cleanly.
"""
import glob
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import zipfile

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

    print "FISH_MOTION_LAWS DONE"
end sub
'''.replace("__REEF_Y__", str(reef_y))


def build_zip(zip_path, reef_y):
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest", MANIFEST)
        for fp in sorted(glob.glob(os.path.join(SRC_DIR, "*.brs"))):
            rel = os.path.relpath(fp, ROOT).replace("\\", "/")
            z.write(fp, rel)
        z.writestr("source/zz_fish_motion_laws.brs", make_testmain(reef_y))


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
    try:
        zpath = os.path.join(tmp, "fish_motion_laws.zip")
        build_zip(zpath, reef_y)
        text, natural = run_brs(zpath, os.path.join(tmp, "laws.log"))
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

    done = "FISH_MOTION_LAWS DONE" in text
    law_fails = [s for s in seen if s.startswith("LAW FAIL ")]
    law_passes = [s for s in seen if s.startswith("LAW PASS ")]

    if crash or not done:
        print("--- brs-node output tail ---")
        print(text.strip()[-1500:])
        print("FISH_MOTION_LAWS FAIL (crash=%s done=%s natural=%s)" % (crash, done, natural))
        return 1

    total_pass = len(law_passes) + (0 if src_fails else 1)
    total_fail = len(law_fails) + len(src_fails)
    if total_fail > 0:
        print("FISH_MOTION_LAWS FAIL (%d pass, %d fail, natural=%s)" % (total_pass, total_fail, natural))
        return 1

    print("FISH_MOTION_LAWS PASS (%d pass, 0 fail, natural=%s)" % (total_pass, natural))
    return 0


if __name__ == "__main__":
    sys.exit(main())
