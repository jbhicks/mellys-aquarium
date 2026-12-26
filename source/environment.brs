' Aquarium environment (P2 extraction, 2026-11-15).
' NOAA solar/day cycle, light buckets, water tint and caustics, moved
' verbatim (with comments) from source/main.brs. BrightScript resolves
' functions globally across source/*.brs, so call sites are unchanged.


' 0 = day (no tint), 0.5 = twilight, 1 = full manifest night tint.
function sceneNightAmount(bucket as integer) as float
    return [0.0, 0.5, 1.0][bucket]
end function


' Per-channel shift toward cool moonlit blue for night copies (scenery
' night_tint, fish and cleaner dimming); no red boost so night fish sit
' inside the moonlit reef instead of glowing like backlit stickers.
function nightCast() as object
    return [0.90, 0.98, 1.14]
end function


' True during warm sunset or dawn twilight phases ("sunset", "day>sunset",
' "dawn", "night>dawn", "dawn>day") while in the twilight light bucket.
' Once sunset shifts into dusk ("sunset>dusk", "dusk", "dusk>night"),
' returns false so reef, sand, shafts, bubbles, and fish cool down cohesively
' with the indigo-violet twilight sky.
function isWarmTwilight(ctx as object) as boolean
    if ctx = invalid or not ctx.DoesExist("dayNow") or ctx.dayNow = invalid then return false
    nm = ctx.dayNow.name
    if nm = invalid then return false
    if ctx.dayNow.DoesExist("light") and ctx.dayNow.light <> invalid then
        if lightBucketFor(ctx.dayNow.light) <> 1 then return false
    end if
    return (nm = "sunset" or nm = "day>sunset" or nm = "dawn" or nm = "night>dawn" or nm = "dawn>day")
end function


' Light-dimmed colour with a warm golden cast at sunset/dawn twilight or a
' cool moonlit cast at night (lf 1.0 = day = unchanged; lf 0.45 = night).
function coolDim(color as integer, lf as float, warm = false as boolean) as integer
    if lf >= 0.999 then return color
    k = (1.0 - lf) / 0.55
    if k < 0.0 then k = 0.0
    if k > 1.0 then k = 1.0
    if warm and lf >= 0.65 then
        r = int(((color >> 24) and &hFF) * lf * (1.0 + 0.22 * k))
        g = int(((color >> 16) and &hFF) * lf * (1.0 - 0.11 * k))
        b = int(((color >> 8) and &hFF) * lf * (1.0 - 0.33 * k))
    else
        vio = nightCast()
        r = int(((color >> 24) and &hFF) * lf * (1.0 + (vio[0] - 1.0) * k))
        g = int(((color >> 16) and &hFF) * lf * (1.0 + (vio[1] - 1.0) * k))
        b = int(((color >> 8) and &hFF) * lf * (1.0 + (vio[2] - 1.0) * k))
    end if
    if r < 0 then r = 0
    if g < 0 then g = 0
    if b < 0 then b = 0
    if r > 255 then r = 255
    if g > 255 then g = 255
    if b > 255 then b = 255
    return rgb(r, g, b)
end function


function sceneTint(ctx as object, key as string, bucket as integer) as integer
    n = sceneNightAmount(bucket)
    t = ctx.sceneMan.night_tint[key]
    if t = invalid or n <= 0.0 then return &HFFFFFFFF
    c = []
    if bucket = 1 and isWarmTwilight(ctx) then
        ' Warm golden-amber sunset/dawn reef light; preserves identical tint
        ' across bg_reef / sand_floor / mid_reef (E6 seam law).
        lum = 0.299 * t[0] + 0.587 * t[1] + 0.114 * t[2]
        base = 1.0 + (lum - 1.0) * 0.38
        warmCast = [1.14, 0.92, 0.78]
        for i = 0 to 2
            v = int(base * warmCast[i] * 255.0 + 0.5)
            if v < 0 then v = 0
            if v > 255 then v = 255
            c.push(v)
        end for
        return rgb(c[0], c[1], c[2])
    end if
    vio = nightCast()
    for i = 0 to 2
        v = int((1.0 + (t[i] * vio[i] - 1.0) * n) * 255.0 + 0.5)
        if v < 0 then v = 0
        if v > 255 then v = 255
        c.push(v)
    end for
    return rgb(c[0], c[1], c[2])
end function


' ---------- caustics (v0.12.0) ----------
'
' Two horizontally tileable caustic nets (soft warm-white on transparent, low
' alpha, faded in toward the horizon) from manifest "caustics". Each is drawn
' as ceil(W / tile_w) + 1 compositor sprites side by side, slid by vx px/s
' (the two drift in opposite directions so their overlap keeps changing).
' "under_mid" sits on the sand under the mid reef; "over_mid" is fainter and
' also lights the mid-reef rock faces. Light bucket 0 uses the day bitmap,
' 1 the half-alpha twilight bitmap, 2 (night) removes the sprites and frees
' the bitmaps. A bucket change loads a NEW bitmap and repoints the sprites
' (one layer per maintenance step); drawn bitmaps are never modified.
sub initCaustics(ctx as object)
    ctx.caus = []
    man = ctx.sceneMan
    if man = invalid then return
    c = man.caustics
    if c = invalid then return
    zs = { under_mid: 6, over_mid: 16 }
    for each L in c.layers
        z = L.z
        if z = invalid then z = zs[L.slot]
        if z = invalid then z = 16
        ph = L.phase
        if ph = invalid then ph = 0.0
        stem = L.file.Mid(0, L.file.Len() - 4)
        ctx.caus.push({ day: L.file, tw: L.file_tw, frames: [L.file, stem + "2.png", stem + "3.png"], fr: 0, seq: ctx.caus.count(), vx: L.vx * 1.0, ph: ph * 1.0, tile: c.tile_w, y: c.y, z: z, light: -1, bm: invalid, reg: invalid, sprites: [], bytes: 0 })
    end for
    for each L in ctx.caus
        causticApply(ctx, L, ctx.lightBucket)
    end for
end sub


sub causticApply(ctx as object, L as object, bucket as integer)
    L.light = bucket
    if bucket >= 2 then
        for each sp in L.sprites
            sp.Remove()
        end for
        L.sprites = []
        L.reg = invalid
        L.bm = invalid
        L.bytes = 0
        return
    end if
    file = L.day
    if bucket = 0 and L.frames <> invalid then file = L.frames[L.fr]
    if bucket = 1 and L.tw <> invalid then file = L.tw
    bm = sceneBitmap(file)
    if bm = invalid then
        print "[aquarium] caustics: FAILED to load "; file
        return
    end if
    reg = CreateObject("roRegion", bm, 0, 0, bm.GetWidth(), bm.GetHeight())
    if L.sprites.count() = 0 then
        n = int((ctx.W + L.tile - 1) / L.tile) + 1
        for k = 0 to n - 1
            L.sprites.push(ctx.compositor.NewSprite(k * L.tile, L.y, reg, L.z))
        end for
    else
        for each sp in L.sprites
            sp.SetRegion(reg)
        end for
    end if
    L.reg = reg
    L.bm = bm
    L.bytes = bitmapBytes(bm)
end sub


' One caustic layer per call when the light bucket changed; true if it worked.
function causticMaintenance(ctx as object) as boolean
    if ctx.caus = invalid then return false
    for each L in ctx.caus
        if L.light <> ctx.lightBucket then
            causticApply(ctx, L, ctx.lightBucket)
            return true
        end if
    end for
    return false
end function


sub updateCaustics(ctx as object, nowS as float)
    if ctx.planktonTiers = invalid and ctx.plankton <> invalid and ctx.plankton.count() > 0 then
        syncPlanktonDepthTiers(ctx)
    end if
    ' Subtle organic night plankton shimmer for near/mid motes during deep night.
    ' Preserves MS-01 p.si size index (si * 2 + tint) and skips active p.bright twinkles.
    if ctx.lightBucket = 2 and ctx.plankton <> invalid and ctx.speckDim <> invalid and ctx.speckDim.count() > 1 then
        nDim = ctx.speckDim.count()
        for each p in ctx.plankton
            if p.tier <> invalid and p.tier > 0 and p.bright <> true then
                ph = p.phase
                if ph = invalid then ph = p.ph
                if ph = invalid then ph = 0.0
                targetTint = 0
                if Sin(nowS * 0.85 + ph) > 0.65 then targetTint = 1
                if targetTint <> p.nightShimmer then
                    p.nightShimmer = targetTint
                    si = 0
                    if p.si <> invalid then si = p.si
                    p.sprite.SetRegion(ctx.speckDim[planktonRegionIdx(si, targetTint, nDim)])
                end if
            end if
        end for
    end if
    if ctx.caus = invalid then return
    ' Calm drift to 0.72x during serene twilight
    spdK = 1.0
    if ctx.lightBucket = 1 then spdK = 0.72
    for each L in ctx.caus
        if L.sprites.count() > 0 then
            ' REEF-04: evolve the light pattern as well as drifting it. The six-second
            ' stagger keeps both layers from swapping bitmaps in the same frame.
            fi = Int((nowS + L.seq * 6) / 12) mod L.frames.count()
            if fi <> L.fr then
                L.fr = fi
                if ctx.lightBucket = 0 then
                    causticApply(ctx, L, ctx.lightBucket)
                end if
            end if
            if L.lastS = invalid then L.lastS = nowS
            dt = nowS - L.lastS
            if dt < 0.0 or dt > 0.5 then dt = 0.016
            L.lastS = nowS
            L.ph = L.ph + dt * L.vx * spdK
            while L.ph < 0.0
                L.ph = L.ph + L.tile
            end while
            while L.ph >= L.tile
                L.ph = L.ph - L.tile
            end while
            x0 = int(L.ph) - L.tile
            k = 0
            for each sp in L.sprites
                sp.MoveTo(x0 + k * L.tile, L.y)
                k = k + 1
            end for
        end if
    end for
end sub

' Flat region index for MS-01 3-size x 2-tint speck kits (fallback for 2-region kits).
function planktonRegionIdx(si as integer, tint as integer, nRegs as integer) as integer
    if nRegs <= 0 then return 0
    t = tint
    if t < 0 then t = 0
    if nRegs >= 6 then
        s = si
        if s < 0 then s = 0
        if s > 2 then s = 2
        idx = s * 2 + (t mod 2)
    else
        idx = t mod nRegs
    end if
    if idx >= nRegs then idx = nRegs - 1
    return idx
end function


' Per-item sway frame sequence (loop or ping-pong) and optional per-sprite fps_hint (REEF-08).
function buildSwayPP(nf as integer, loopMode as boolean) as object
    pp = []
    if nf <= 0 then return pp
    for i = 0 to nf - 1
        pp.push(i)
    end for
    if not loopMode then
        for i = nf - 2 to 1 step -1
            pp.push(i)
        end for
    end if
    return pp
end function


function swayItemFps(sp as object, defaultFps as float) as float
    if sp <> invalid and sp.fps_hint <> invalid then
        f = sp.fps_hint * 1.0
        if f > 0.0 then return f
    end if
    return defaultFps
end function


' Graduate marine snow / motes into 3 subtle depth parallax tiers:
' Tier 0 (far): z 4 (behind mid-reef), 0.55x speed, smaller amp, cooler tint (tint 1), si 0
' Tier 1 (mid): z 17 (between mid-reef and front-mid), 1.0x speed, balanced, si 1
' Tier 2 (near): z 45 (in front of foreground rock), 1.55x speed, larger amp, crisper tint (tint 0), si 2
sub syncPlanktonDepthTiers(ctx as object)
    if ctx.plankton = invalid or ctx.plankton.count() = 0 then return
    n = ctx.plankton.count()
    hasDim = (ctx.speckDim <> invalid and ctx.speckDim.count() > 0)
    hasBright = (ctx.speckBright <> invalid and ctx.speckBright.count() > 0)
    nDim = 0
    if hasDim then nDim = ctx.speckDim.count()
    for i = 0 to n - 1
        p = ctx.plankton[i]
        p.nightShimmer = invalid
        if p.tier = invalid then
            p.baseVx = p.vx
            p.baseVy = p.vy
            p.baseAmp = p.amp
            if i < int(n * 0.45) then
                p.tier = 0
            else if i < int(n * 0.78) then
                p.tier = 1
            else
                p.tier = 2
            end if
        end if
        if p.tier = 0 then
            p.vx = p.baseVx * 0.55
            p.vy = p.baseVy * 0.55
            p.amp = p.baseAmp * 0.60
            p.tint = 1
            if nDim >= 6 then p.si = 0
            p.sprite.SetZ(4)
        else if p.tier = 1 then
            p.vx = p.baseVx
            p.vy = p.baseVy
            p.amp = p.baseAmp
            if nDim >= 6 then p.si = 1
            p.sprite.SetZ(17)
        else
            p.vx = p.baseVx * 1.55
            p.vy = p.baseVy * 1.55
            p.amp = p.baseAmp * 1.45
            p.tint = 0
            if nDim >= 6 then p.si = 2
            p.sprite.SetZ(45)
        end if
        si = 0
        if p.si <> invalid then si = p.si
        ti = 0
        if p.tint <> invalid then ti = p.tint
        if p.bright = true and hasBright then
            p.sprite.SetRegion(ctx.speckBright[planktonRegionIdx(si, ti, ctx.speckBright.count())])
        else if hasDim then
            p.sprite.SetRegion(ctx.speckDim[planktonRegionIdx(si, ti, nDim)])
        end if
    end for
    ctx.planktonTiers = 3
end sub


' ---------- background ----------

' ---------- day / night cycle (v0.6.0) ----------
'
' Local time (roDateTime.ToLocalTime) picks a blend between keyframed
' phases. Every dayInterval seconds the target look is recomputed; if it
' changed, the back background bitmap is re-rendered one horizontal band
' per frame and then swapped with the front (two full-size bitmaps max).
' Light/glow buckets re-skin fish, scenery and particles one unit of
' work per frame, always into NEW bitmaps (Roku OS 16 rule).

' DEBUG override (default off). forceHour >= 0 pins the local hour
' (phases follow today's real sunrise/sunset, see sunKeyframes; 12 = day, 23 = night). hoursPerSecond > 0 runs an
' accelerated day starting at forceHour (or the real hour if forceHour < 0).
function dayCycleDebug() as object
    return { forceHour: -1.0, hoursPerSecond: 0.0 }
end function


function dayOfYear(y as integer, m as integer, d as integer) as integer
    cum = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    n = cum[m - 1] + d
    leap = (y mod 4 = 0 and y mod 100 <> 0) or y mod 400 = 0
    if leap and m > 2 then n = n + 1
    return n
end function


' NOAA general solar position approximation. Returns local clock hours
' { rise, set } for day-of-year doy at lat/lon with UTC offset tz (hours).
function sunTimes(doy as integer, lat as float, lon as float, tz as float) as object
    g = 6.2831853 / 365.0 * (doy - 1)
    eqt = 229.18 * (0.000075 + 0.001868 * Cos(g) - 0.032077 * Sin(g) - 0.014615 * Cos(2 * g) - 0.040849 * Sin(2 * g))
    decl = 0.006918 - 0.399912 * Cos(g) + 0.070257 * Sin(g) - 0.006758 * Cos(2 * g) + 0.000907 * Sin(2 * g) - 0.002697 * Cos(3 * g) + 0.00148 * Sin(3 * g)
    la = lat * 0.01745329
    x = Cos(90.833 * 0.01745329) / (Cos(la) * Cos(decl)) - Tan(la) * Tan(decl)
    ha = acosDeg(x)
    rise = (720.0 - 4.0 * (lon + ha) - eqt) / 60.0 + tz
    sset = (720.0 - 4.0 * (lon - ha) - eqt) / 60.0 + tz
    while rise < 0
        rise = rise + 24.0
    end while
    while sset > 24
        sset = sset - 24.0
    end while
    return { rise: rise, set: sset }
end function


' Today's sun times from the Roku clock (local offset = local - UTC).
function todaySun(ctx as object) as object
    dtm = CreateObject("roDateTime")
    dtm.Mark()
    u = dtm.AsSeconds()
    dtm.ToLocalTime()
    tz = (dtm.AsSeconds() - u) / 3600.0
    doy = dayOfYear(dtm.GetYear(), dtm.GetMonth(), dtm.GetDayOfMonth())
    loc = siteLocation()
    if ctx <> invalid and ctx.DoesExist("siteLoc") and ctx.siteLoc <> invalid then loc = ctx.siteLoc
    st = sunTimes(doy, loc.lat, loc.lon, tz)
    st.doy = doy
    st.tz = tz
    return st
end function


' Keyframes placed around the real sun times: dawn peak 30 min before to
' 15 min after sunrise (night until 1 h 15 before), sunset peak 15 min before
' to 30 min after sunset, dusk at +50 min, full night 1 h 15 after.
function sunKeyframes(ctx as object) as object
    st = todaySun(ctx)
    ctx.sunDoy = st.doy
    r = st.rise
    sS = st.set
    if r < 2.0 or r > 11.0 or sS < 13.0 or sS > 22.0 or sS - r < 6.0 then
        ' polar / bad clock: fall back to the fixed v0.15 hours
        r = 7.0
        sS = 18.75
    end if
    print "[aquarium] sun: sunrise="; fmtHour(r); " sunset="; fmtHour(sS); " doy="; st.doy; " utcOffset="; st.tz
    return dayKeyframes(r, sS)
end function


function fmtHour(h as float) as string
    hh = int(h)
    mm = int((h - hh) * 60.0 + 0.5)
    if mm >= 60 then
        hh = hh + 1
        mm = mm - 60
    end if
    m = mm.ToStr()
    if mm < 10 then m = "0" + m
    return hh.ToStr() + ":" + m
end function


function dayKeyframes(rise as float, sset as float) as object
    ' v0.16.0 palette: deeper, cooler blues and indigo/violet (v0.15.0 values in ROADMAP)
    night = { name: "night", top: &H15185AFF, mid: &H0B0B38FF, bot: &H04031CFF, sand: 0.32, light: 0.6, glow: 1.0, sun: 0.0, sunCol: &HFFFFFFFF, moon: 0.12 }
    dawn = { name: "dawn", top: &HB4A4E2FF, mid: &H4C8CCCFF, bot: &H13286AFF, sand: 0.8, light: 0.85, glow: 0.45, sun: 0.08, sunCol: &HEEDCF6FF, moon: 0.0 }
    noon = { name: "day", top: &H1FA6D8FF, mid: &H1678A8FF, bot: &H05205AFF, sand: 1.0, light: 1.0, glow: 0.0, sun: 0.11, sunCol: &HFFFFFFFF, moon: 0.0 }
    sunset = { name: "sunset", top: &HD87A4AFF, mid: &H4A5C8CFF, bot: &H1A2250FF, sand: 0.68, light: 0.8, glow: 0.5, sun: 0.10, sunCol: &HFFB26EFF, moon: 0.0 }
    ' dusk: the step from sunset into night, indigo/violet instead of magenta>black;
    ' light 0.73 and glow 0.68 preserve twilight caustics/motes through dusk before smooth night transition
    dusk = { name: "dusk", top: &H40307EFF, mid: &H241F6EFF, bot: &H0B0A34FF, sand: 0.45, light: 0.73, glow: 0.68, sun: 0.03, sunCol: &HB8A8F0FF, moon: 0.05 }
    return [
        { h: 0.0, p: night }, { h: rise - 1.25, p: night }, { h: rise - 0.5, p: dawn }, { h: rise + 0.25, p: dawn },
        { h: rise + 1.5, p: noon }, { h: sset - 1.5, p: noon }, { h: sset - 0.25, p: sunset }, { h: sset + 0.5, p: sunset },
        { h: sset + 0.85, p: dusk }, { h: sset + 1.25, p: night }, { h: 24.0, p: night }
    ]
end function


function dayParams(keys as object, hour as float) as object
    i = 0
    while i < keys.count() - 2 and hour > keys[i + 1].h
        i = i + 1
    end while
    k0 = keys[i]
    k1 = keys[i + 1]
    span = k1.h - k0.h
    f = 0.0
    if span > 0 then f = (hour - k0.h) / span
    if f < 0 then f = 0.0
    if f > 1 then f = 1.0
    f = f * f * (3.0 - 2.0 * f)
    pa = k0.p
    pb = k1.p
    name = pa.name
    if pa.name <> pb.name then name = pa.name + ">" + pb.name
    return {
        name: name, hour: hour,
        top: lerpColor(pa.top, pb.top, f), mid: lerpColor(pa.mid, pb.mid, f), bot: lerpColor(pa.bot, pb.bot, f),
        sunCol: lerpColor(pa.sunCol, pb.sunCol, f),
        sand: pa.sand + (pb.sand - pa.sand) * f, light: pa.light + (pb.light - pa.light) * f,
        glow: pa.glow + (pb.glow - pa.glow) * f, sun: pa.sun + (pb.sun - pa.sun) * f,
        moon: pa.moon + (pb.moon - pa.moon) * f
    }
end function


function realLocalHour(ctx as object) as float
    dtm = ctx.dayDT
    dtm.Mark()
    dtm.ToLocalTime()
    return dtm.GetHours() + dtm.GetMinutes() / 60.0 + dtm.GetSeconds() / 3600.0
end function


function localHour(ctx as object, nowS as float) as float
    dbg = ctx.dayDbg
    if dbg.hoursPerSecond > 0 then
        hr = ctx.dayStartHour + nowS * dbg.hoursPerSecond
        while hr >= 24.0
            hr = hr - 24.0
        end while
        return hr
    end if
    if dbg.forceHour >= 0 then return dbg.forceHour
    return realLocalHour(ctx)
end function


function lightBucketFor(light as float) as integer
    if light >= 0.93 then return 0
    if light >= 0.72 then return 1
    return 2
end function


function lightFactor(bucket as integer) as float
    return [1.0, 0.8, 0.45][bucket]
end function


function glowLevelFor(g as float) as integer
    if g < 0.25 then return 0
    if g < 0.75 then return 1
    return 2
end function


function waterAt(pp as object, y as integer, bgH as integer) as integer
    t = y / (bgH * 1.0)
    if t < 0.5 then return lerpColor(pp.top, pp.mid, t * 2.0)
    return lerpColor(pp.mid, pp.bot, (t - 0.5) * 2.0)
end function


' Recompute the target look (every dayInterval seconds) and queue work.
sub dayTick(ctx as object, nowS as float)
    ' new local day: move the keyframes to today's sun times
    if ctx.dayDbg.hoursPerSecond <= 0 then
        dtm = ctx.dayDT
        dtm.Mark()
        dtm.ToLocalTime()
        if dayOfYear(dtm.GetYear(), dtm.GetMonth(), dtm.GetDayOfMonth()) <> ctx.sunDoy then ctx.dayKeys = sunKeyframes(ctx)
    end if
    pp = dayParams(ctx.dayKeys, localHour(ctx, nowS))
    ctx.dayNow = pp
    if ctx.bgJob = invalid and bgParamsDiffer(pp, ctx.bgParams) then ctx.bgJob = { pp: pp, band: 0 }
    lb = lightBucketFor(pp.light)
    wt = isWarmTwilight(ctx)
    if lb <> ctx.lightBucket or wt <> ctx.warmTwilight then
        ctx.lightBucket = lb
        ctx.warmTwilight = wt
        ctx.sceneJob = 0
        ctx.bgJob = { pp: pp, band: 0 }
        ' fish art sets are rebuilt (dimmed) one step per frame by artMaintenance
        print "[aquarium] day: light bucket ->"; lb; " warm="; wt; " ("; pp.name; ")"
    end if
    gl = glowLevelFor(pp.glow)
    if gl <> ctx.glowLevel then
        ctx.glowLevel = gl
        ctx.glowJob = 0
        print "[aquarium] day: glow level ->"; gl; " ("; pp.name; ")"
    end if
end sub


' At most one unit of day/night work per frame, so no frame hitches.
sub dayMaintenance(ctx as object)
    if ctx.bgJob <> invalid then
        job = ctx.bgJob
        renderBgBand(ctx, ctx.bgBack, job.pp, job.band)
        job.band = job.band + 1
        if job.band >= ctx.bgBands then
            tmp = ctx.bgFront
            ctx.bgFront = ctx.bgBack
            ctx.bgBack = tmp
            if ctx.bgSprite <> invalid then
                tmpR = ctx.bgRegFront
                ctx.bgRegFront = ctx.bgRegBack
                ctx.bgRegBack = tmpR
                ctx.bgSprite.SetRegion(ctx.bgRegFront)
            end if
            ctx.bgParams = job.pp
            ctx.bgJob = invalid
            ctx.bgRenders = ctx.bgRenders + 1
        end if
        return
    end if
    if sceneMaintenance(ctx) then return
    if causticMaintenance(ctx) then return
    if bubbleMaintenance(ctx) then return
    if shaftMaintenance(ctx) then return
    if ctx.glowJob >= 0 then
        buildParticleKit(ctx)
        reskinParticles(ctx)
        syncPlanktonDepthTiers(ctx)
        ctx.glowJob = -1
        return
    end if
    maintainFishArtBudget(ctx)
    artMaintenance(ctx)
end sub
