#!/usr/bin/env python3
"""environment_laws.py - BrightScript brs-node regression laws for source/environment.brs
and the per-item scenery sway runtime in source/main.brs (REEF-04 / REEF-08).

Proves the real BrightScript code under brs-node:

  E1 PLANKTON TIER-SIZE  syncPlanktonDepthTiers() sets 3 depth parallax tiers
                         (z=4/17/45, speed 0.55x/1.0x/1.55x, amp 0.60x/1.0x/1.45x)
                         AND preserves the MS-01 6-region size*2+tint indexing law:
                         Tier 0 (far) uses si=0 (regs 0..1), Tier 1 (mid) uses si=1
                         (regs 2..3), Tier 2 (near) uses si=2 (regs 4..5), and
                         respects p.bright (selects speckBright vs speckDim).
  E2 NIGHT SHIMMER       updateCaustics() night shimmer (lightBucket=2) preserves
                         p.si (never collapses mid/near motes down to si=0 regs 0..1)
                         and never clobbers an active p.bright bioluminescent flash.
  E3 CAUSTICS EVOLUTION  updateCaustics() evolves day caustic frames (0->1->2) with
                         a 6-second stagger between layer 0 and layer 1, slows drift
                         to 0.72x at twilight (lightBucket=1), and frees sprites at
                         night (lightBucket=2).
  E4 DAY CYCLE & TINT    dayParams() smoothstep interpolation, lightBucketFor() /
                         glowLevelFor() thresholds, sceneTint() night=0 identity,
                         and coolDim() channel bounds over 24h.
  E5 PER-ITEM SWAY       Real updateScenery()/swayRate()/swayPhase() from main.brs +
                         buildSwayPP()/swayItemFps() from environment.brs:
                         (a) 16f@4.8fps legacy items match global clock bit-for-bit;
                         (b) mixed 32f@9.6fps + 16f@4.8fps sheets advance independently
                             through all 32 / 16 frames with zero OOB and ~2x step rate;
                         (c) ping-pong mode builds [0..nf-1, nf-2..1].
  E6 LIGHTING SEAM LAW   Shipped Option A scenery layers (images/scenery/manifest.json +
                         bg_reef.png) cannot draw horizontal lighting seams:
                         (a) bg_reef / sand_floor / mid_reef share matching night_tint
                             (prevents a night brightness cliff at mid_reef's y=540 cut);
                         (b) bg_reef.png's top 100 rows dissolve smoothly into alpha=0
                             (max row-mean alpha jump <= 12.0, prevents a horizon cut
                             against the procedural day/dusk/night water gradient).

  E7 REALISM LIGHTING    Aqua day, warm sunset/dawn, moonlit night palette & tint locks.
  E8 DUSK TRANSITION     isWarmTwilight() / sceneTint() / coolDim() keep "sunset",
                         "dawn", and twilight-bucket "day>sunset"/"dawn>day"/"night>dawn"
                         warm amber, while "sunset>dusk", "dusk", and "dusk>night"
                         cool down cohesively (B > G > R, preserving E6 seam equality),
                         with zero-churn negative controls for day/night buckets and
                         Phoenix Dec 26 17:45 (warm sunset) vs 18:15 (cool dusk).

Usage:
  python tools/sim/environment_laws.py
Exit 0 iff all 8 laws pass under brs-node.
"""
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ENV_BRS = os.path.join(ROOT, "source", "environment.brs")
MAIN_BRS = os.path.join(ROOT, "source", "main.brs")

MANIFEST = (
    "title=Environment Laws BRS Proof\n"
    "major_version=1\nminor_version=0\nbuild_version=0\n"
)

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def extract_brs_funcs(src_path, names):
    """Extract named function/sub blocks verbatim from a BrightScript file."""
    text = open(src_path, encoding="utf-8").read()
    blocks = []
    for name in names:
        m = re.search(
            r"^((?:function|sub)\s+%s\b[\s\S]*?^end\s+(?:function|sub))" % re.escape(name),
            text,
            re.M,
        )
        if not m:
            raise RuntimeError("Could not extract %s from %s" % (name, src_path))
        blocks.append(m.group(1))
    return "\n\n".join(blocks) + "\n"


TEST_MAIN = r'''
' Minimal helpers normally provided by source/main.brs (only what environment.brs calls)
function rgb(r as integer, g as integer, b as integer) as integer
    return (r << 24) or (g << 16) or (b << 8) or &hFF
end function

function lerpColor(a as integer, b as integer, f as float) as integer
    ra = (a >> 24) and &hFF
    ga = (a >> 16) and &hFF
    ba = (a >> 8) and &hFF
    rb = (b >> 24) and &hFF
    gb = (b >> 16) and &hFF
    bb = (b >> 8) and &hFF
    r = int(ra + (rb - ra) * f + 0.5)
    g = int(ga + (gb - ga) * f + 0.5)
    bl = int(ba + (bb - ba) * f + 0.5)
    return rgb(r, g, bl)
end function

function acosDeg(x as float) as float
    if x < -1.0 then x = -1.0
    if x > 1.0 then x = 1.0
    return (1.5707963 - x - (x * x * x) / 6.0) * 57.29578
end function

function siteLocation() as object
    return { lat: 33.45, lon: -112.07 }
end function

function bitmapBytes(bm as object) as integer
    return bm.GetWidth() * bm.GetHeight() * 4
end function

function sceneBitmap(file as string) as dynamic
    return CreateObject("roBitmap", { width: 320, height: 184, AlphaEnable: true })
end function

function makeMockSprite(x as integer, y as integer, reg as object, z as integer) as object
    sp = {
        x: x, y: y, z: z, reg: reg, removed: false, changes: 0,
        SetZ: sub(nz as integer)
            m.z = nz
        end sub,
        SetRegion: sub(nr as object)
            m.reg = nr
            m.changes = m.changes + 1
        end sub,
        MoveTo: sub(nx as integer, ny as integer)
            m.x = nx
            m.y = ny
        end sub,
        Remove: sub()
            m.removed = true
        end sub
    }
    return sp
end function

function makeMockCompositor() as object
    return {
        NewSprite: function(x as integer, y as integer, reg as object, z as integer) as object
            return makeMockSprite(x, y, reg, z)
        end function
    }
end function

sub report(tag as string, ok as boolean, detail as string)
    st = "FAIL"
    if ok then st = "PASS"
    print "[ENVLAW] "; st; " "; tag; " "; detail
end sub

sub Main()
    print "[ENVLAW] begin"

    ' ---- E1: syncPlanktonDepthTiers MS-01 6-region size*2+tint & parallax ----
    speckDim = []
    speckBright = []
    for i = 0 to 5
        speckDim.push({ kind: "dim", idx: i, si: int(i / 2), tint: i mod 2 })
        speckBright.push({ kind: "bright", idx: i, si: int(i / 2), tint: i mod 2 })
    end for

    plankton = []
    for i = 0 to 9
        brt = (i = 8)
        sp = makeMockSprite(100, 100, speckDim[0], 4)
        plankton.push({
            vx: 10.0, vy: 4.0, amp: 10.0, phase: i * 0.7,
            tint: i mod 2, si: 0, bright: brt, sprite: sp
        })
    end for
    ctx = {
        W: 1280, H: 720, lightBucket: 0, glowLevel: 0,
        plankton: plankton, speckDim: speckDim, speckBright: speckBright,
        caus: invalid
    }
    syncPlanktonDepthTiers(ctx)

    e1_ok = true
    e1_msg = ""
    for i = 0 to 9
        p = ctx.plankton[i]
        reg = p.sprite.reg
        if p.tier = 0 then
            if p.sprite.z <> 4 or reg.si <> 0 or abs(p.vx - 5.5) > 0.01 then
                e1_ok = false
                e1_msg = e1_msg + "t0#" + i.ToStr() + "(z=" + p.sprite.z.ToStr() + ",si=" + reg.si.ToStr() + ") "
            end if
        else if p.tier = 1 then
            if p.sprite.z <> 17 or reg.si <> 1 or abs(p.vx - 10.0) > 0.01 then
                e1_ok = false
                e1_msg = e1_msg + "t1#" + i.ToStr() + "(z=" + p.sprite.z.ToStr() + ",si=" + reg.si.ToStr() + ") "
            end if
        else if p.tier = 2 then
            if p.sprite.z <> 45 or reg.si <> 2 or abs(p.vx - 15.5) > 0.01 then
                e1_ok = false
                e1_msg = e1_msg + "t2#" + i.ToStr() + "(z=" + p.sprite.z.ToStr() + ",si=" + reg.si.ToStr() + ",idx=" + reg.idx.ToStr() + ") "
            end if
            if p.bright and reg.kind <> "bright" then
                e1_ok = false
                e1_msg = e1_msg + "t2_bright_clobbered#" + i.ToStr() + " "
            end if
        end if
    end for
    if e1_msg = "" then e1_msg = "10/10 motes match tier z/speed/si/bright"
    report("E1_plankton_tiers", e1_ok, e1_msg)

    ' ---- E2: Night shimmer preserves p.si and does not clobber p.bright ----
    ctx.lightBucket = 2
    ctx.plankton[5].phase = 1.57
    ctx.plankton[7].phase = 1.57
    ctx.plankton[8].phase = 1.57
    ctx.plankton[8].bright = true
    ctx.plankton[8].sprite.SetRegion(speckBright[2 * 2 + 0])
    updateCaustics(ctx, 0.0)

    r5 = ctx.plankton[5].sprite.reg
    r7 = ctx.plankton[7].sprite.reg
    r8 = ctx.plankton[8].sprite.reg
    e2_ok = (r5.si = 1 and r5.tint = 1) and (r7.si = 2 and r7.tint = 1) and (r8.kind = "bright" and r8.si = 2)
    e2_msg = "m5=(si=" + r5.si.ToStr() + ",t=" + r5.tint.ToStr() + ") m7=(si=" + r7.si.ToStr() + ",t=" + r7.tint.ToStr() + ") m8=(k=" + r8.kind + ",si=" + r8.si.ToStr() + ")"
    report("E2_night_shimmer", e2_ok, e2_msg)

    ' ---- E3: Caustics 6s stagger evolution + 0.72x twilight drift + night free ----
    cSp0 = makeMockSprite(0, 536, { id: "init" }, 6)
    cSp1 = makeMockSprite(0, 536, { id: "init" }, 16)
    L0 = { day: "caustic_a.png", tw: "caustic_a_tw.png", frames: ["caustic_a.png", "caustic_a2.png", "caustic_a3.png"], fr: 0, seq: 0, vx: 10.0, ph: 0.0, tile: 320, y: 536, z: 6, light: 0, bm: invalid, reg: invalid, sprites: [cSp0], bytes: 0 }
    L1 = { day: "caustic_b.png", tw: "caustic_b_tw.png", frames: ["caustic_b.png", "caustic_b2.png", "caustic_b3.png"], fr: 0, seq: 1, vx: -10.0, ph: 100.0, tile: 320, y: 536, z: 16, light: 0, bm: invalid, reg: invalid, sprites: [cSp1], bytes: 0 }
    ctxC = { W: 1280, H: 720, lightBucket: 0, compositor: makeMockCompositor(), caus: [L0, L1], plankton: invalid }
    updateCaustics(ctxC, 7.0)
    stagger_ok = (L0.fr = 0 and L1.fr = 1)
    ph_day0 = L0.ph
    updateCaustics(ctxC, 7.25)
    d_day = L0.ph - ph_day0
    ctxC.lightBucket = 1
    ph_tw0 = L0.ph
    updateCaustics(ctxC, 7.50)
    d_tw = L0.ph - ph_tw0
    tw_ok = (abs(d_day - 2.5) < 0.01) and (abs(d_tw - 1.8) < 0.01)
    causticApply(ctxC, L0, 2)
    night_ok = (L0.sprites.count() = 0 and L0.bytes = 0 and cSp0.removed)
    report("E3_caustics_laws", stagger_ok and tw_ok and night_ok, "stagger=" + stagger_ok.ToStr() + " d_day=" + d_day.ToStr() + " d_tw=" + d_tw.ToStr() + " night_free=" + night_ok.ToStr())

    ' ---- E4: Day cycle & tint invariants ----
    keys = dayKeyframes(7.0, 18.75)
    pNoon = dayParams(keys, 12.0)
    pDusk = dayParams(keys, 19.6)
    pNight = dayParams(keys, 23.0)
    b_ok = (lightBucketFor(pNoon.light) = 0 and lightBucketFor(pDusk.light) = 1 and lightBucketFor(pNight.light) = 2)
    g_ok = (glowLevelFor(pNoon.glow) = 0 and glowLevelFor(pDusk.glow) = 1 and glowLevelFor(pNight.glow) = 2)
    ctxT = { sceneMan: { night_tint: { mid_reef: [0.2, 0.25, 0.36] } } }
    t_day = sceneTint(ctxT, "mid_reef", 0)
    t_ngt = sceneTint(ctxT, "mid_reef", 2)
    t_ok = (t_day = &hFFFFFFFF and t_ngt <> &hFFFFFFFF)
    c_day = coolDim(&h80A0C0FF, 1.0)
    c_ok = (c_day = &h80A0C0FF)
    report("E4_daycycle_tint", b_ok and g_ok and t_ok and c_ok, "buckets=" + b_ok.ToStr() + " glow=" + g_ok.ToStr() + " tint=" + t_ok.ToStr() + " coolDim=" + c_ok.ToStr())

    ' ---- E7: Realism lighting locks (aqua day, warm sunset/dawn, moonlit night) ----
    pSun = dayParams(keys, 18.75)
    pal_ok = (pNoon.mid = &h1678A8FF and pSun.top = &hD87A4AFF and pSun.mid = &h4A5C8CFF and pSun.bot = &h1A2250FF)
    lf_ok = (abs(lightFactor(2) - 0.45) < 0.001)
    cWarm = coolDim(&hFFFFFFFF, 0.8, true)
    wR = (cWarm >> 24) and &hFF : wG = (cWarm >> 16) and &hFF : wB = (cWarm >> 8) and &hFF
    warm_ok = (wR > wG and wG > wB and wR < 255)
    cNight = coolDim(&hFFFFFFFF, 0.45, false)
    nR = (cNight >> 24) and &hFF : nG = (cNight >> 16) and &hFF : nB = (cNight >> 8) and &hFF
    night_ok = (nR < nG and nG < nB and nB <= 145)
    ctxSun = { dayNow: { name: "sunset" }, sceneMan: { night_tint: { bg_reef: [0.199, 0.232, 0.348], sand_floor: [0.199, 0.232, 0.348], mid_reef: [0.199, 0.232, 0.348] } } }
    ctxDsk = { dayNow: { name: "dusk" }, sceneMan: ctxSun.sceneMan }
    tSunBg = sceneTint(ctxSun, "bg_reef", 1)
    tSunMid = sceneTint(ctxSun, "mid_reef", 1)
    tSunSnd = sceneTint(ctxSun, "sand_floor", 1)
    sR = (tSunBg >> 24) and &hFF : sG = (tSunBg >> 16) and &hFF : sB = (tSunBg >> 8) and &hFF
    sun_tint_ok = (isWarmTwilight(ctxSun) and (not isWarmTwilight(ctxDsk)) and tSunBg = tSunMid and tSunMid = tSunSnd and sR > sG and sG > sB)
    e7_ok = pal_ok and lf_ok and warm_ok and night_ok and sun_tint_ok
    e7_msg = "pal=" + pal_ok.ToStr() + " lf2=" + lightFactor(2).ToStr() + " warm=(" + wR.ToStr() + "," + wG.ToStr() + "," + wB.ToStr() + ") night=(" + nR.ToStr() + "," + nG.ToStr() + "," + nB.ToStr() + ") sunTint=" + sun_tint_ok.ToStr()
    report("E7_realism_lighting", e7_ok, e7_msg)

    ' ---- E8: Dusk/Sunset twilight transition (warm sunset/dawn vs cool sunset>dusk/dusk) ----
    ntE8 = ctxSun.sceneMan
    ctxDawn = { dayNow: { name: "dawn", light: 0.85 }, sceneMan: ntE8 }
    ctxDaySun = { dayNow: { name: "day>sunset", light: 0.85 }, sceneMan: ntE8 }
    ctxDawnDay = { dayNow: { name: "dawn>day", light: 0.88 }, sceneMan: ntE8 }
    ctxNgtDawn = { dayNow: { name: "night>dawn", light: 0.78 }, sceneMan: ntE8 }
    ctxSunDsk = { dayNow: { name: "sunset>dusk", light: 0.76 }, sceneMan: ntE8 }
    ctxSunDskBare = { dayNow: { name: "sunset>dusk" }, sceneMan: ntE8 }
    ctxDskNgt = { dayNow: { name: "dusk>night", light: 0.725 }, sceneMan: ntE8 }
    ' Negative controls: non-twilight buckets must stay warm=false (zero spurious rebuilds)
    ctxDaySunEarly = { dayNow: { name: "day>sunset", light: 0.96 }, sceneMan: ntE8 }
    ctxDawnDayLate = { dayNow: { name: "dawn>day", light: 0.96 }, sceneMan: ntE8 }
    ctxNgtDawnEarly = { dayNow: { name: "night>dawn", light: 0.66 }, sceneMan: ntE8 }

    warm_phases_ok = isWarmTwilight(ctxSun) and isWarmTwilight(ctxDawn) and isWarmTwilight(ctxDaySun) and isWarmTwilight(ctxDawnDay) and isWarmTwilight(ctxNgtDawn)
    cool_phases_ok = (not isWarmTwilight(ctxSunDsk)) and (not isWarmTwilight(ctxSunDskBare)) and (not isWarmTwilight(ctxDsk)) and (not isWarmTwilight(ctxDskNgt))
    neg_ctrl_ok = (not isWarmTwilight(ctxDaySunEarly)) and (not isWarmTwilight(ctxDawnDayLate)) and (not isWarmTwilight(ctxNgtDawnEarly)) and (not isWarmTwilight({ dayNow: { name: "day", light: 1.0 } })) and (not isWarmTwilight({ dayNow: { name: "night", light: 0.6 } }))

    ' Verify warm dawn tint (R > G > B) and cool sunset>dusk / dusk tint (B > G > R) + E6 equality
    tDawnBg = sceneTint(ctxDawn, "bg_reef", 1)
    tDawnMid = sceneTint(ctxDawn, "mid_reef", 1)
    tDawnSnd = sceneTint(ctxDawn, "sand_floor", 1)
    dwnR = (tDawnBg >> 24) and &hFF : dwnG = (tDawnBg >> 16) and &hFF : dwnB = (tDawnBg >> 8) and &hFF
    dawn_tint_ok = (tDawnBg = tDawnMid and tDawnMid = tDawnSnd and dwnR > dwnG and dwnG > dwnB)

    tSdBg = sceneTint(ctxSunDsk, "bg_reef", 1)
    tSdMid = sceneTint(ctxSunDsk, "mid_reef", 1)
    tSdSnd = sceneTint(ctxSunDsk, "sand_floor", 1)
    tDkBg = sceneTint(ctxDsk, "bg_reef", 1)
    sdR = (tSdBg >> 24) and &hFF : sdG = (tSdBg >> 16) and &hFF : sdB = (tSdBg >> 8) and &hFF
    dusk_tint_ok = (tSdBg = tSdMid and tSdMid = tSdSnd and tSdBg = tDkBg and tSdBg <> tSunBg and sdB > sdG and sdG > sdR)

    cCoolTw = coolDim(&hFFFFFFFF, 0.8, isWarmTwilight(ctxSunDsk))
    ctR = (cCoolTw >> 24) and &hFF : ctG = (cCoolTw >> 16) and &hFF : ctB = (cCoolTw >> 8) and &hFF
    cool_fish_ok = (ctB > ctG and ctG > ctR)

    ' Real Phoenix Dec 26 solar schedule: 17:45 = warm sunset, 18:15 = cool sunset>dusk
    stDec = sunTimes(360, 33.45, -112.07, -7.0)
    kDec = dayKeyframes(stDec.rise, stDec.set)
    pp1745 = dayParams(kDec, 17.45)
    pp1815 = dayParams(kDec, 18.15)
    ctx1745 = { dayNow: pp1745, sceneMan: ntE8 }
    ctx1815 = { dayNow: pp1815, sceneMan: ntE8 }
    phx_ok = (pp1745.name = "sunset" and lightBucketFor(pp1745.light) = 1 and isWarmTwilight(ctx1745)) and (pp1815.name = "sunset>dusk" and lightBucketFor(pp1815.light) = 1 and (not isWarmTwilight(ctx1815)))

    e8_ok = warm_phases_ok and cool_phases_ok and neg_ctrl_ok and dawn_tint_ok and dusk_tint_ok and cool_fish_ok and phx_ok
    e8_msg = "warm=" + warm_phases_ok.ToStr() + " cool=" + cool_phases_ok.ToStr() + " neg=" + neg_ctrl_ok.ToStr() + " dawn=(" + dwnR.ToStr() + "," + dwnG.ToStr() + "," + dwnB.ToStr() + ") dusk=(" + sdR.ToStr() + "," + sdG.ToStr() + "," + sdB.ToStr() + ") fishCool=(" + ctR.ToStr() + "," + ctG.ToStr() + "," + ctB.ToStr() + ") phx1745_1815=" + phx_ok.ToStr()
    report("E8_dusk_twilight", e8_ok, e8_msg)

    ' ---- E5: Per-item sway frames + fps_hint + legacy-exact compatibility (REEF-08) ----
    pp6 = buildSwayPP(6, false)
    pp_ok = (pp6.count() = 10 and pp6[0] = 0 and pp6[5] = 5 and pp6[9] = 1)
    fpsA = swayItemFps({ fps_hint: 9.6 }, 4.8)
    fpsB = swayItemFps({}, 4.8)
    fps_ok = (abs(fpsA - 9.6) < 0.001 and abs(fpsB - 4.8) < 0.001)

    regs16 = []
    for i = 0 to 15
        regs16.push({ f: i })
    end for
    regs32 = []
    for i = 0 to 31
        regs32.push({ f: i })
    end for
    sp16 = makeMockSprite(0, 0, regs16[0], 17)
    sp32 = makeMockSprite(0, 0, regs32[0], 17)
    item16 = {
        name: "anemone@fg", frames: 16, fps: 4.8, fpsScale: 1.0,
        pp: buildSwayPP(16, true), regs: regs16,
        insts: [{ offset: 3, frame: 3, rate: swayRate({}), ph: swayPhase({}), sprite: sp16 }]
    }
    item32 = {
        name: "seagrass@front_mid", frames: 32, fps: 9.6, fpsScale: 2.0,
        pp: buildSwayPP(32, true), regs: regs32,
        insts: [{ offset: 0, frame: 0, rate: swayRate({}), ph: swayPhase({}), sprite: sp32 }]
    }
    ctxS = {
        swayFps: 4.8, swayPP: buildSwayPP(16, true),
        sceneItems: [item16, item32]
    }
    seen16 = {}
    seen32 = {}
    leg_mismatch = 0
    oob = 0
    for stp = 0 to 120
        nowS = stp * 0.05
        updateScenery(ctxS, nowS)
        f16 = item16.insts[0].frame
        f32 = item32.insts[0].frame
        ' Legacy formula on item16 (fpsScale=1.0, rate=1.0, ph=0.0):
        exp16 = (int(ctxS.swayPhase) + 3) mod 16
        if f16 <> exp16 then leg_mismatch = leg_mismatch + 1
        if f16 < 0 or f16 >= 16 or f32 < 0 or f32 >= 32 then oob = oob + 1
        seen16[f16.ToStr()] = true
        seen32[f32.ToStr()] = true
    end for
    e5_ok = pp_ok and fps_ok and (leg_mismatch = 0) and (oob = 0) and (seen16.count() = 16) and (seen32.count() = 32) and (sp32.changes > sp16.changes)
    e5_msg = "pp6=" + pp_ok.ToStr() + " fps=" + fps_ok.ToStr() + " leg_mis=" + leg_mismatch.ToStr() + " oob=" + oob.ToStr() + " seen16=" + seen16.count().ToStr() + " seen32=" + seen32.count().ToStr() + " chg16=" + sp16.changes.ToStr() + " chg32=" + sp32.changes.ToStr()
    report("E5_per_item_sway", e5_ok, e5_msg)

    print "[ENVLAW] end"
end sub
'''


def check_lighting_seam_law():
    """E6: verify shipped Option A scenery cannot draw horizontal lighting seams."""
    man_path = os.path.join(ROOT, "images", "scenery", "manifest.json")
    bg_path = os.path.join(ROOT, "images", "scenery", "bg_reef.png")
    man = json.load(open(man_path, encoding="utf-8"))
    nt = man.get("night_tint", {})
    t_bg = nt.get("bg_reef")
    t_sand = nt.get("sand_floor")
    t_mid = nt.get("mid_reef")
    tint_ok = bool(t_bg and t_sand and t_mid) and (t_bg == t_sand == t_mid)

    # Pure-stdlib RGBA PNG decode (avoids PIL dependency outside venv)
    data = open(bg_path, "rb").read()
    pos = 8
    idat = bytearray()
    w = h = bd = ct = 0
    while pos < len(data):
        ln, typ = struct.unpack(">I4s", data[pos : pos + 8])
        chunk = data[pos + 8 : pos + 8 + ln]
        pos += 12 + ln
        if typ == b"IHDR":
            w, h, bd, ct = struct.unpack(">IIBB", chunk[:10])
        elif typ == b"IDAT":
            idat.extend(chunk)
        elif typ == b"IEND":
            break
    raw = zlib.decompress(bytes(idat))
    stride = w * 4
    out = bytearray(h * stride)
    for y in range(h):
        ft = raw[y * (stride + 1)]
        row = raw[y * (stride + 1) + 1 : (y + 1) * (stride + 1)]
        base = y * stride
        prev = (y - 1) * stride
        for x in range(stride):
            val = row[x]
            a = out[base + x - 4] if x >= 4 else 0
            b = out[prev + x] if y > 0 else 0
            c = out[prev + x - 4] if (y > 0 and x >= 4) else 0
            if ft == 0:
                p = val
            elif ft == 1:
                p = (val + a) & 255
            elif ft == 2:
                p = (val + b) & 255
            elif ft == 3:
                p = (val + ((a + b) >> 1)) & 255
            elif ft == 4:
                pa = abs(b - c)
                pb = abs(a - c)
                pc = abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                p = (val + pr) & 255
            out[base + x] = p
    top_rows = min(100, h)
    step = max(1, w // 320)
    xs = range(0, w, step)
    row_means = [
        sum(out[(y * w + x) * 4 + 3] for x in xs) / float(len(xs))
        for y in range(top_rows)
    ]
    max_da, max_y = max(
        (abs(row_means[y] - row_means[y - 1]), y) for y in range(1, top_rows)
    )
    horizon_ok = max_da <= 12.0

    # Check modulatedCopy disables AlphaEnable during copy (prevents Roku OS 16 double-premul dark line)
    main_src = open(MAIN_BRS, encoding="utf-8").read()
    m_mc = re.search(r"function\s+modulatedCopy\b[\s\S]*?^end\s+function", main_src, re.M)
    mc_body = m_mc.group(0) if m_mc else ""
    mc_ok = (
        "bm.SetAlphaEnable(false)" in mc_body
        and "bm.SetAlphaEnable(true)" in mc_body
        and mc_body.index("bm.SetAlphaEnable(false)") < mc_body.index("bm.DrawObject")
        < mc_body.index("bm.SetAlphaEnable(true)")
    )

    # Check mid_reef.png open-sand bottom (x=350..980 -> xm=249..879, r=105..140) has no 4-px cliff
    mid_path = os.path.join(ROOT, "images", "scenery", "mid_reef.png")
    mdata = open(mid_path, "rb").read()
    mpos = 8
    midat = bytearray()
    mw = mh = 0
    while mpos < len(mdata):
        mln, mtyp = struct.unpack(">I4s", mdata[mpos : mpos + 8])
        mchunk = mdata[mpos + 8 : mpos + 8 + mln]
        mpos += 12 + mln
        if mtyp == b"IHDR":
            mw, mh, _, _ = struct.unpack(">IIBB", mchunk[:10])
        elif mtyp == b"IDAT":
            midat.extend(mchunk)
        elif mtyp == b"IEND":
            break
    mraw = zlib.decompress(bytes(midat))
    mstride = mw * 4
    mout = bytearray(mh * mstride)
    for y in range(min(141, mh)):
        ft = mraw[y * (mstride + 1)]
        row = mraw[y * (mstride + 1) + 1 : (y + 1) * (mstride + 1)]
        base = y * mstride
        prev = (y - 1) * mstride
        for x in range(mstride):
            val = row[x]
            a = mout[base + x - 4] if x >= 4 else 0
            b = mout[prev + x] if y > 0 else 0
            c = mout[prev + x - 4] if (y > 0 and x >= 4) else 0
            if ft == 0:
                p = val
            elif ft == 1:
                p = (val + a) & 255
            elif ft == 2:
                p = (val + b) & 255
            elif ft == 3:
                p = (val + ((a + b) >> 1)) & 255
            elif ft == 4:
                pa = abs(b - c)
                pb = abs(a - c)
                pc = abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                p = (val + pr) & 255
            mout[base + x] = p
    mxs = range(249, min(880, mw), 4)
    mmeans = [
        sum(mout[(y * mw + x) * 4 + 3] for x in mxs) / float(len(mxs))
        for y in range(105, min(140, mh))
    ]
    mid_max_da = max(abs(mmeans[i] - mmeans[i - 1]) for i in range(1, len(mmeans)))
    mid_ok = mid_max_da <= 20.0

    ok = tint_ok and horizon_ok and mc_ok and mid_ok
    detail = "tint_eq=%s top_da=%.2f@r%d mc_alpha_off=%s mid_da=%.2f" % (
        tint_ok, max_da, max_y, mc_ok, mid_max_da,
    )
    return ("PASS" if ok else "FAIL", "E6_no_lighting_seam", detail)


def main():
    sway_brs = extract_brs_funcs(MAIN_BRS, ["swayFps", "swayRate", "swayPhase", "updateScenery"])
    tmp = tempfile.mkdtemp(prefix="envlaws_")
    try:
        zpath = os.path.join(tmp, "envlaws.zip")
        logpath = os.path.join(tmp, "envlaws.log")
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("manifest", MANIFEST)
            z.write(ENV_BRS, "source/environment.brs")
            z.writestr("source/sway_slice.brs", sway_brs)
            z.writestr("source/main.brs", TEST_MAIN)

        t0 = time.time()
        r = subprocess.run(
            ["npx", "-y", "brs-node", zpath, "-a", "30", "-l", logpath],
            cwd=ROOT, capture_output=True, text=True, timeout=60,
        )
        dt = time.time() - t0
        raw = ""
        if os.path.isfile(logpath):
            raw = open(logpath, encoding="utf-8", errors="replace").read()
        raw = ANSI.sub("", raw + "\n" + r.stdout + "\n" + r.stderr)

        lines = [ln.strip() for ln in raw.splitlines() if "[ENVLAW]" in ln]
        results = []
        for ln in lines:
            m = re.search(r"\[ENVLAW\]\s+(PASS|FAIL)\s+(\S+)\s*(.*)", ln)
            if m:
                results.append((m.group(1), m.group(2), m.group(3)))

        results.append(check_lighting_seam_law())

        print("environment_laws (brs-node, %.2fs):" % dt)
        for st, tag, detail in results:
            print("  %-4s %-20s %s" % (st, tag, detail))

        if len(results) < 8:
            print("FAIL: expected 8 law lines, got %d" % len(results))
            print(raw[-1000:])
            return 1
        ok = all(st == "PASS" for st, _, _ in results)
        print("environment_laws:", "PASS (%d/8)" % sum(1 for st, _, _ in results if st == "PASS") if ok else "FAIL")
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
