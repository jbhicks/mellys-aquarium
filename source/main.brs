' Aquarium screensaver - procedural 2D reef tank using roScreen/roCompositor.
' Hawaiian reef edition (v0.5.0): species templates modeled on real reef fish,
' schooling behavior, scatter response, and bubble blowing. Runs as both
' the screensaver entry point and the channel UI for preview.

sub RunScreenSaver()
    runAquarium()
end sub

sub RunUserInterface()
    runAquarium()
end sub

' ---------- color helpers ----------

' 32-bit-safe color packing (multiplication overflows signed int for r>127).
function rgb(r as integer, g as integer, b as integer) as integer
    ret = ((r << 8) or g) << 8
    ret = (ret or b) << 8
    return ret or &hFF
end function

function hsvColor(h as float, s as float, v as float) as integer
    while h >= 360.0
        h = h - 360.0
    end while
    c = v * s
    hh = h / 60.0
    hh2 = hh
    while hh2 >= 2.0
        hh2 = hh2 - 2.0
    end while
    x = c * (1.0 - Abs(hh2 - 1.0))
    r = 0.0 : g = 0.0 : b = 0.0
    if hh < 1.0 then
        r = c : g = x
    else if hh < 2.0 then
        r = x : g = c
    else if hh < 3.0 then
        g = c : b = x
    else if hh < 4.0 then
        g = x : b = c
    else if hh < 5.0 then
        r = x : b = c
    else
        r = c : b = x
    end if
    m = v - c
    return rgb(int((r + m) * 255.0), int((g + m) * 255.0), int((b + m) * 255.0))
end function

function scaleColor(color as integer, f as float) as integer
    r = int(((color >> 24) and &hFF) * f)
    g = int(((color >> 16) and &hFF) * f)
    b = int(((color >> 8) and &hFF) * f)
    if r > 255 then r = 255
    if g > 255 then g = 255
    if b > 255 then b = 255
    return rgb(r, g, b)
end function

function lerpColor(c1 as integer, c2 as integer, f as float) as integer
    r = int(((c1 >> 24) and &hFF) * (1.0 - f) + ((c2 >> 24) and &hFF) * f)
    g = int(((c1 >> 16) and &hFF) * (1.0 - f) + ((c2 >> 16) and &hFF) * f)
    b = int(((c1 >> 8) and &hFF) * (1.0 - f) + ((c2 >> 8) and &hFF) * f)
    return rgb(r, g, b)
end function

function alphaColor(color as integer, a as integer) as integer
    return (color and &hFFFFFF00) or a
end function

' ---------- drawing helpers (all clamp to target bounds; see DEVNOTES) ----------

sub drawLineClamped(target as object, x0 as float, y0 as float, x1 as float, y1 as float, color as integer)
    maxW = target.GetWidth() - 1
    maxH = target.GetHeight() - 1
    if x0 < 0 then x0 = 0
    if x1 < 0 then x1 = 0
    if y0 < 0 then y0 = 0
    if y1 < 0 then y1 = 0
    if x0 > maxW then x0 = maxW
    if x1 > maxW then x1 = maxW
    if y0 > maxH then y0 = maxH
    if y1 > maxH then y1 = maxH
    target.DrawLine(int(x0), int(y0), int(x1), int(y1), color)
end sub

sub fillEllipse(target as object, cx as integer, cy as integer, rx as integer, ry as integer, color as integer)
    if rx < 1 then rx = 1
    if ry < 1 then ry = 1
    maxW = target.GetWidth() - 1
    maxH = target.GetHeight() - 1
    for dy = -ry to ry
        yy = cy + dy
        if yy >= 0 and yy <= maxH then
            t = dy / (ry * 1.0)
            halfW = int(rx * Sqr(1.0 - t * t))
            x0 = cx - halfW
            x1 = cx + halfW
            if x0 < 0 then x0 = 0
            if x1 > maxW then x1 = maxW
            if x1 >= x0 then target.DrawLine(x0, yy, x1, yy, color)
        end if
    end for
end sub

sub fillTriangle(target as object, x0 as float, y0 as float, x1 as float, y1 as float, x2 as float, y2 as float, color as integer)
    if y1 < y0 then
        tx = x0 : ty = y0 : x0 = x1 : y0 = y1 : x1 = tx : y1 = ty
    end if
    if y2 < y0 then
        tx = x0 : ty = y0 : x0 = x2 : y0 = y2 : x2 = tx : y2 = ty
    end if
    if y2 < y1 then
        tx = x1 : ty = y1 : x1 = x2 : y1 = y2 : x2 = tx : y2 = ty
    end if
    totalH = y2 - y0
    if totalH < 0.5 then return
    maxW = target.GetWidth() - 1
    maxH = target.GetHeight() - 1
    for yy = int(y0) to int(y2)
        if yy >= 0 and yy <= maxH then
            t = (yy - y0) / totalH
            xa = x0 + (x2 - x0) * t
            if yy < y1 then
                segH = y1 - y0
                if segH < 0.5 then
                    xb = x1
                else
                    xb = x0 + (x1 - x0) * ((yy - y0) / segH)
                end if
            else
                segH = y2 - y1
                if segH < 0.5 then
                    xb = x1
                else
                    xb = x1 + (x2 - x1) * ((yy - y1) / segH)
                end if
            end if
            if xb < xa then
                tmp = xa : xa = xb : xb = tmp
            end if
            ix0 = int(xa)
            ix1 = int(xb)
            if ix0 < 0 then ix0 = 0
            if ix1 > maxW then ix1 = maxW
            if ix1 >= ix0 then target.DrawLine(ix0, yy, ix1, yy, color)
        end if
    end for
end sub

' ---------- species templates (modeled on Hawaiian reef fish) ----------

function baseSpec(o as object) as object
    s = {
        name: "fish",
        archetype: "torpedo",
        bodyRatio: 0.42,
        sizeMin: 50,
        sizeMax: 120,
        tailType: "fan",
        tailLen: 0.18,
        tailHalf: 0.32,
        body: &H3E8EDEFF,
        belly: &H9CC7F0FF,
        detail: &H1F4A6EFF,
        accent: 0,
        stripes: 0,
        spots: false,
        bands: [],
        eyeBar: false,
        eyeBarColor: &H101018FF,
        twoToneTop: 0,
        twoToneBottom: 0,
        whip: false,
        whipColor: &HFFFFFFFF,
        eyeScale: 1.0,
        dorsal: true,
        school: false
    }
    for each k in o
        s[k] = o[k]
    end for
    return s
end function

function newSpecies() as object
    roll = Rnd(100)
    spec = {}
    if roll <= 18 then
        ' Yellow Tang (lau'ipala) - bright yellow disc, loosely schooling
        body = hsvColor(46 + Rnd(0) * 8, 0.9 + Rnd(0) * 0.08, 0.93 + Rnd(0) * 0.05)
        spec.name = "yellow tang" : spec.archetype = "disc" : spec.bodyRatio = 0.52 + Rnd(0) * 0.1
        spec.sizeMin = 38 : spec.sizeMax = 78 : spec.tailType = "fan" : spec.tailLen = 0.15 : spec.tailHalf = 0.28
        spec.body = body : spec.belly = lerpColor(body, &HFFFFFFFF, 0.35) : spec.detail = scaleColor(body, 0.55)
        spec.school = true
    else if roll <= 38 then
        ' Anthias - tiny orange-pink schoolers with forked tails
        body = hsvColor(14 + Rnd(0) * 16, 0.8 + Rnd(0) * 0.15, 0.95)
        spec.name = "anthias" : spec.archetype = "torpedo" : spec.bodyRatio = 0.34 + Rnd(0) * 0.06
        spec.sizeMin = 26 : spec.sizeMax = 52 : spec.tailType = "fork" : spec.tailLen = 0.2 : spec.tailHalf = 0.3
        spec.body = body : spec.belly = lerpColor(body, &HFFFFFFFF, 0.4) : spec.detail = scaleColor(body, 0.6)
        spec.school = true
    else if roll <= 52 then
        ' Parrotfish (uhu) - big two-tone teal -> pink, cruising grazer
        top = hsvColor(168 + Rnd(0) * 14, 0.6 + Rnd(0) * 0.15, 0.78)
        bot = hsvColor(310 + Rnd(0) * 20, 0.45 + Rnd(0) * 0.15, 0.85)
        spec.name = "parrotfish" : spec.archetype = "torpedo" : spec.bodyRatio = 0.4 + Rnd(0) * 0.06
        spec.sizeMin = 78 : spec.sizeMax = 150 : spec.tailType = "fan" : spec.tailLen = 0.2 : spec.tailHalf = 0.4
        spec.body = lerpColor(top, bot, 0.4) : spec.twoToneTop = top : spec.twoToneBottom = bot
        spec.belly = bot : spec.detail = scaleColor(top, 0.5) : spec.accent = hsvColor(325, 0.7, 0.9)
    else if roll <= 64 then
        ' Raccoon Butterflyfish - yellow/white with black eye mask
        top = hsvColor(46 + Rnd(0) * 8, 0.55, 0.85)
        spec.name = "raccoon butterfly" : spec.archetype = "disc" : spec.bodyRatio = 0.5 + Rnd(0) * 0.08
        spec.sizeMin = 42 : spec.sizeMax = 80 : spec.tailType = "fan" : spec.tailLen = 0.16 : spec.tailHalf = 0.3
        spec.body = lerpColor(top, &HFFFFFFFF, 0.4) : spec.twoToneTop = top : spec.twoToneBottom = hsvColor(60, 0.05, 0.95)
        spec.belly = &HF5F2E0FF : spec.detail = &H6B5A2AFF : spec.stripes = 4 : spec.eyeBar = true
    else if roll <= 74 then
        ' Humuhumunukunukuapua'a (reef triggerfish) - tan wedge + dark band
        top = hsvColor(45 + Rnd(0) * 10, 0.35, 0.68)
        spec.name = "humuhumu" : spec.archetype = "round" : spec.bodyRatio = 0.58 + Rnd(0) * 0.08
        spec.sizeMin = 55 : spec.sizeMax = 100 : spec.tailType = "fan" : spec.tailLen = 0.14 : spec.tailHalf = 0.3
        spec.body = top : spec.twoToneTop = top : spec.twoToneBottom = hsvColor(55, 0.08, 0.95)
        spec.belly = &HF0EBD8FF : spec.detail = scaleColor(top, 0.5) : spec.accent = hsvColor(45, 0.85, 0.95)
        spec.bands = [{ pos: -0.1, w: 0.45, color: hsvColor(230, 0.3, 0.22) }]
    else if roll <= 86 then
        ' Wrasse - elongated green->purple gradient with red eye stripe
        top = hsvColor(145 + Rnd(0) * 20, 0.6, 0.8)
        bot = hsvColor(275 + Rnd(0) * 20, 0.5, 0.8)
        spec.name = "wrasse" : spec.archetype = "torpedo" : spec.bodyRatio = 0.32 + Rnd(0) * 0.05
        spec.sizeMin = 55 : spec.sizeMax = 110 : spec.tailType = "lyre" : spec.tailLen = 0.2 : spec.tailHalf = 0.32
        spec.body = lerpColor(top, bot, 0.4) : spec.twoToneTop = top : spec.twoToneBottom = bot
        spec.belly = bot : spec.detail = scaleColor(top, 0.5) : spec.eyeBar = true : spec.eyeBarColor = &HC02828FF
    else if roll <= 94 then
        ' Moorish Idol (kihikihi) - white with black bands and a dorsal whip
        yellow = hsvColor(50, 0.9, 0.95)
        spec.name = "moorish idol" : spec.archetype = "disc" : spec.bodyRatio = 0.6 + Rnd(0) * 0.08
        spec.sizeMin = 55 : spec.sizeMax = 92 : spec.tailType = "fan" : spec.tailLen = 0.14 : spec.tailHalf = 0.26
        spec.body = hsvColor(60, 0.04, 0.96) : spec.belly = &HFCFCF5FF : spec.detail = &H141418FF
        spec.accent = yellow : spec.whip = true : spec.whipColor = &HFAFAFAFF
        spec.bands = []
        spec.bands.push({ pos: 0.8, w: 0.22, color: yellow })
        spec.bands.push({ pos: 0.35, w: 0.3, color: &H141418FF })
        spec.bands.push({ pos: -0.2, w: 0.28, color: &H141418FF })
        spec.bands.push({ pos: -0.68, w: 0.24, color: &H141418FF })
    else
        ' Puffer (o'opu hue) - round, spotted, huge eyes
        body = hsvColor(42 + Rnd(0) * 14, 0.25 + Rnd(0) * 0.15, 0.72 + Rnd(0) * 0.1)
        spec.name = "puffer" : spec.archetype = "round" : spec.bodyRatio = 0.7 + Rnd(0) * 0.08
        spec.sizeMin = 45 : spec.sizeMax = 80 : spec.tailType = "fan" : spec.tailLen = 0.11 : spec.tailHalf = 0.24
        spec.body = body : spec.belly = &HFAF6EAFF : spec.detail = scaleColor(body, 0.45)
        spec.spots = true : spec.eyeScale = 1.7 : spec.dorsal = false
    end if
    return baseSpec(spec)
end function

' ---------- fish rendering ----------

function makeFishBitmap(spec as object, w as integer, h as integer, facingRight as boolean) as object
    bm = CreateObject("roBitmap", { width: w, height: h, AlphaEnable: true })
    cx = w / 2.0
    cy = h / 2.0
    if spec.archetype = "torpedo" then
        rx = w * 0.38 : ry = h * 0.26
    else if spec.archetype = "disc" then
        rx = w * 0.28 : ry = h * 0.40
    else
        rx = w * 0.32 : ry = h * 0.36
    end if
    tailDir = 1
    headDir = -1
    if facingRight then
        tailDir = -1
        headDir = 1
    end if

    tailBase = cx + tailDir * rx * 0.7
    tailLen = w * spec.tailLen
    tailHalf = h * spec.tailHalf
    maxLen = tailBase - 1.0
    if not facingRight then maxLen = (w - 2.0) - tailBase
    if tailLen > maxLen then tailLen = maxLen
    if spec.accent <> 0 then
        tailColor = scaleColor(spec.accent, 0.85)
    else
        tailColor = scaleColor(spec.body, 0.8)
    end if
    tipX = tailBase + tailDir * tailLen

    if spec.tailType = "fork" then
        notch = tailHalf * 0.25
        fillTriangle(bm, tailBase, cy - notch, tipX, cy - tailHalf, tipX - tailDir * tailLen * 0.4, cy - tailHalf * 0.35, tailColor)
        fillTriangle(bm, tailBase, cy + notch, tipX - tailDir * tailLen * 0.4, cy + tailHalf * 0.35, tipX, cy + tailHalf, tailColor)
    else if spec.tailType = "lyre" then
        lyLen = tailLen * 1.5
        if lyLen > maxLen then lyLen = maxLen
        tipX = tailBase + tailDir * lyLen
        fillTriangle(bm, tailBase, cy, tipX, cy - tailHalf * 0.9, tailBase + tailDir * lyLen * 0.45, cy - tailHalf * 0.2, tailColor)
        fillTriangle(bm, tailBase, cy, tailBase + tailDir * lyLen * 0.45, cy + tailHalf * 0.2, tipX, cy + tailHalf * 0.9, tailColor)
    else
        fillTriangle(bm, tailBase, cy - tailHalf, tailBase, cy + tailHalf, tipX, cy, tailColor)
    end if

    ' fins behind the body
    if spec.accent <> 0 then
        finCol = alphaColor(spec.accent, &hC0)
    else
        finCol = alphaColor(scaleColor(spec.body, 0.75), &hC0)
    end if
    if spec.dorsal then
        fillTriangle(bm, cx - headDir * rx * 0.45, cy - ry * 0.7, cx + headDir * rx * 0.15, cy - ry * 0.7, cx - headDir * rx * 0.1, cy - ry * 1.2, finCol)
    end if
    fillTriangle(bm, cx + tailDir * rx * 0.3, cy + ry * 0.7, cx + tailDir * rx * 0.75, cy + ry * 0.7, cx + tailDir * rx * 0.5, cy + ry * 1.18, finCol)

    ' body: vertical gradient with a rim
    if spec.twoToneTop <> 0 then
        topCol = spec.twoToneTop
        botCol = spec.twoToneBottom
        midCol = lerpColor(topCol, botCol, 0.45)
    else
        topCol = scaleColor(spec.body, 1.35)
        botCol = spec.belly
        midCol = spec.body
    end if
    ryInt = int(ry)
    for dy = -ryInt to ryInt
        t = dy / (ry * 1.0)
        halfWf = rx * Sqr(1.0 - t * t)
        if halfWf > 0.5 then
            ly = int(cy + dy)
            bm.DrawLine(int(cx - halfWf), ly, int(cx + halfWf), ly, spec.detail)
            if t < 0 then
                col = lerpColor(topCol, midCol, t + 1.0)
            else
                col = lerpColor(midCol, botCol, t)
            end if
            if halfWf > 2.0 then
                bm.DrawLine(int(cx - halfWf) + 1, ly, int(cx + halfWf) - 1, ly, col)
            end if
        end if
    end for

    ' pattern bands (pos is head-relative fraction of rx)
    bands = []
    for each b in spec.bands
        bands.push(b)
    end for
    if spec.eyeBar then
        bands.push({ pos: 0.55, w: 0.26, color: spec.eyeBarColor })
    end if
    for each band in bands
        bxCenter = cx + headDir * band.pos * rx
        bwHalf = band.w * rx * 0.5
        for bx = int(bxCenter - bwHalf) to int(bxCenter + bwHalf)
            frac = (bx - cx) / rx
            if Abs(frac) < 0.98 then
                hh = ry * Sqr(1.0 - frac * frac)
                if bx >= 0 and bx <= w - 1 then
                    bm.DrawLine(bx, int(cy - hh), bx, int(cy + hh), band.color)
                end if
            end if
        end for
    end for

    ' specular highlight on the upper front flank
    spec2 = lerpColor(topCol, &HFFFFFFFF, 0.4)
    fillEllipse(bm, int(cx + headDir * rx * 0.15), int(cy - ry * 0.45), int(rx * 0.3), int(ry * 0.26), spec2)

    ' pectoral fin
    pecCol = scaleColor(spec.body, 0.7)
    fillTriangle(bm, cx - headDir * rx * 0.02, cy + ry * 0.08, cx - headDir * rx * 0.32, cy + ry * 0.18, cx - headDir * rx * 0.26, cy + ry * 0.62, pecCol)

    ' vertical stripes, clipped to the body ellipse
    for i = 1 to spec.stripes
        dx = (i / (spec.stripes + 1.0) - 0.5) * rx * 1.4
        frac = dx / rx
        hh = ry * Sqr(1.0 - frac * frac)
        sx = int(cx + dx)
        bm.DrawLine(sx, int(cy - hh), sx, int(cy + hh), spec.detail)
        bm.DrawLine(sx + 1, int(cy - hh), sx + 1, int(cy + hh), spec.detail)
    end for

    ' spots
    if spec.spots then
        for i = 1 to 4
            dx = (Rnd(0) * 2.0 - 1.0) * rx * 0.6
            dy = (Rnd(0) * 2.0 - 1.0) * ry * 0.6
            frac = (dx / rx) ^ 2 + (dy / ry) ^ 2
            if frac < 0.7 then
                fillEllipse(bm, int(cx + dx), int(cy + dy), int(w * 0.035) + 1, int(w * 0.035) + 1, spec.detail)
            end if
        end for
    end if

    ' dorsal whip filament (moorish idol style)
    if spec.whip then
        wx = cx - headDir * rx * 0.1
        wy = cy - ry * 0.95
        for k = 1 to 9
            t2 = k / 9.0
            nx = cx - headDir * (rx * 0.1 + t2 * w * 0.5)
            ny = cy - ry * 0.95 - Sin(t2 * 2.0) * ry * 0.8 + t2 * ry * 0.55
            drawLineClamped(bm, wx, wy, nx, ny, spec.whipColor)
            drawLineClamped(bm, wx, wy + 1, nx, ny + 1, spec.whipColor)
            wx = nx
            wy = ny
            if nx <= 0 or nx >= w - 1 then exit for
        end for
    end if

    ' eye with shine
    ex = int(cx + headDir * rx * 0.55)
    ey = int(cy - ry * 0.25)
    er = int(w * 0.055 * spec.eyeScale)
    if er < 2 then er = 2
    fillEllipse(bm, ex, ey, er, er, &HFFFFFFFF)
    fillEllipse(bm, ex + headDir, ey, int(er * 0.55), int(er * 0.55), &H101018FF)
    shine = int(er * 0.3)
    if shine < 1 then shine = 1
    fillEllipse(bm, ex + headDir - 1, ey - 1, shine, shine, &HFFFFFFFF)
    return bm
end function

' ---------- tuning (v0.4.1: reduced churn; see ROADMAP known issues) ----------

' Seconds between edge spawns (was 1.5-5.0 in v0.4.0).
function spawnDelay() as float
    return 4.0 + Rnd(0) * 6.0
end function

' Fish lifetime before it heads for an edge (was 25-55 s in v0.4.0).
function fishLifetime() as float
    return 50.0 + Rnd(0) * 50.0
end function

' Seconds between new species (was 30-60 s in v0.4.0).
function speciesDelay() as float
    return 90.0 + Rnd(0) * 60.0
end function

' ---------- fish bitmap pool ----------
'
' Fish art (a right- and left-facing roBitmap + roRegion pair) is shared per
' species x size bucket instead of being rendered per individual. Entries are
' ref-counted by live fish; unused entries are evicted LRU once the pool holds
' more than poolMax entries, and immediately when their species retires.
' Eviction just drops our references: an evicted entry's bitmaps are freed by
' the runtime once no sprite/region refers to them.

function poolBuckets() as integer
    return 4
end function

' Map a requested fish width onto one of poolBuckets() fixed widths for the
' species. Returns { bucket, fw }.
function fishBucket(spec as object, scale as float, rawW as integer) as object
    wMin = spec.sizeMin * scale * 0.9
    wMax = spec.sizeMax * scale * 1.2
    nb = poolBuckets()
    span = wMax - wMin
    if span < 1.0 then span = 1.0
    b = int((rawW - wMin) / span * nb)
    if b < 0 then b = 0
    if b > nb - 1 then b = nb - 1
    fw = int(wMin + (b + 0.5) * span / nb)
    if fw < 8 then fw = 8
    return { bucket: b, fw: fw }
end function

function acquireFishArt(ctx as object, spec as object, rawW as integer) as object
    bk = fishBucket(spec, ctx.scale, rawW)
    key = "s" + stri(spec.id).trim() + "b" + stri(bk.bucket).trim()
    ctx.poolTick = ctx.poolTick + 1
    entry = ctx.pool[key]
    if entry <> invalid then
        entry.refs = entry.refs + 1
        entry.lastUsed = ctx.poolTick
        ctx.poolHits = ctx.poolHits + 1
        return entry
    end if
    ' make room before allocating new textures
    while ctx.pool.count() >= ctx.poolMax
        if not evictOneUnused(ctx) then exit while
    end while
    fw = bk.fw
    fh = int(fw * spec.bodyRatio)
    if fh < 4 then fh = 4
    bmR = makeFishBitmap(spec, fw, fh, true)
    bmL = makeFishBitmap(spec, fw, fh, false)
    entry = {
        key: key,
        specId: spec.id,
        w: fw,
        h: fh,
        refs: 1,
        lastUsed: ctx.poolTick,
        regRight: CreateObject("roRegion", bmR, 0, 0, fw, fh),
        regLeft: CreateObject("roRegion", bmL, 0, 0, fw, fh)
    }
    ctx.pool[key] = entry
    ctx.poolMisses = ctx.poolMisses + 1
    ctx.bitmapsCreated = ctx.bitmapsCreated + 2
    return entry
end function

sub releaseFishArt(ctx as object, entry as object)
    entry.refs = entry.refs - 1
    ctx.poolTick = ctx.poolTick + 1
    entry.lastUsed = ctx.poolTick
    if entry.refs <= 0 then
        entry.refs = 0
        if not ctx.liveSpecies.DoesExist(stri(entry.specId).trim()) then
            dropPoolEntry(ctx, entry.key)
        else if ctx.pool.count() > ctx.poolMax then
            evictOneUnused(ctx)
        end if
    end if
end sub

sub dropPoolEntry(ctx as object, key as string)
    if ctx.pool.DoesExist(key) then
        ctx.pool.Delete(key)
        ctx.poolEvictions = ctx.poolEvictions + 1
    end if
end sub

' Evict the least-recently-used entry with no live fish. Returns false if
' every entry is in use.
function evictOneUnused(ctx as object) as boolean
    victim = invalid
    for each k in ctx.pool
        e = ctx.pool[k]
        if e.refs = 0 then
            if victim = invalid or e.lastUsed < victim.lastUsed then victim = e
        end if
    end for
    if victim = invalid then return false
    dropPoolEntry(ctx, victim.key)
    return true
end function

' Drop every unused entry (species retirement sweep / low-memory warning).
sub flushUnusedArt(ctx as object, specIdOnly as dynamic)
    keys = []
    for each k in ctx.pool
        e = ctx.pool[k]
        if e.refs = 0 then
            if specIdOnly = invalid or e.specId = specIdOnly then keys.push(k)
        end if
    end for
    for each k in keys
        dropPoolEntry(ctx, k)
    end for
end sub

sub addSpecies(ctx as object)
    spec = newSpecies()
    ctx.nextSpeciesId = ctx.nextSpeciesId + 1
    spec.id = ctx.nextSpeciesId
    used = {}
    for each sp in ctx.species
        used[stri(sp.glow).trim()] = true
    end for
    spec.glow = pickGlowIndex(spec, used)
    ctx.species.push(spec)
    ctx.liveSpecies[stri(spec.id).trim()] = true
    if ctx.species.count() > 8 then
        old = ctx.species[0]
        ctx.species.delete(0)
        ctx.liveSpecies.Delete(stri(old.id).trim())
        flushUnusedArt(ctx, old.id)
    end if
end sub

' ---------- neon glow kit (v0.5.0) ----------
'
' All glows are baked once into small shared bitmaps (pre-tinted; no runtime
' tinting): a 64x64 radial glow per palette color (white + 7 neon), tiny
' plankton specks per color in a dim and a bright variant, and elliptical
' fish halos per color x 3 sizes (created lazily, never modified after).
' Glows are scanline rings drawn as non-overlapping segments, so every pixel
' is written exactly once with its ring's alpha onto a transparent bitmap
' (same technique as the fins/bubbles; no overlapping alpha accumulation).

function glowPalette() as object
    ' cyan, magenta, electric blue, lime, hot pink, violet, orange, white
    return [&H22E8FFFF, &HFF2BD9FF, &H2F6BFFFF, &H9CFF2EFF, &HFF3D9EFF, &HA650FFFF, &HFF8C1AFF, &HFFFFFFFF]
end function

function glowHues() as object
    return [187, 312, 223, 88, 333, 266, 28]
end function

' Radial glow into bm centred at (gx, gy). coreWhite (0..1) lifts the centre
' toward white for a hot neon core. peak is the centre alpha (0..255).
sub drawGlow(bm as object, gx as integer, gy as integer, rx as integer, ry as integer, color as integer, peak as integer, rings as integer, coreWhite as float, soft as boolean)
    ' Per-ring colors (outer ring = index rings).
    cols = [0]
    for i = 1 to rings
        t = (i - 0.5) / rings
        if soft then
            fall = (1.0 - t * t)
        else
            fall = (1.0 - t)
        end if
        fall = fall * fall
        a = int(peak * fall)
        if a > 255 then a = 255
        col = color
        if coreWhite > 0 then col = lerpColor(color, &HFFFFFFFF, coreWhite * (1.0 - t) * (1.0 - t))
        cols.push(alphaColor(col, a))
    end for
    maxW = bm.GetWidth() - 1
    maxH = bm.GetHeight() - 1
    if rx < 1 then rx = 1
    if ry < 1 then ry = 1
    for dy = -ry to ry
        yy = gy + dy
        if yy >= 0 and yy <= maxH then
            tv = dy / (ry * 1.0)
            tv2 = tv * tv
            prevHalf = -1
            ' inner -> outer; ring i spans normalized radius ((i-1)/rings, i/rings]
            for i = 1 to rings
                rf = i / (rings * 1.0)
                q = rf * rf - tv2
                if q > 0 then
                    half = int(rx * Sqr(q))
                    if half > prevHalf and (cols[i] and &hFF) > 0 then
                        if prevHalf < 0 then
                            x0 = gx - half : x1 = gx + half
                            if x0 < 0 then x0 = 0
                            if x1 > maxW then x1 = maxW
                            bm.DrawRect(x0, yy, x1 - x0 + 1, 1, cols[i])
                        else
                            x0 = gx - half : x1 = gx - prevHalf - 1
                            if x0 < 0 then x0 = 0
                            if x1 >= x0 then bm.DrawRect(x0, yy, x1 - x0 + 1, 1, cols[i])
                            x0 = gx + prevHalf + 1 : x1 = gx + half
                            if x1 > maxW then x1 = maxW
                            if x1 >= x0 then bm.DrawRect(x0, yy, x1 - x0 + 1, 1, cols[i])
                        end if
                    end if
                    if half > prevHalf then prevHalf = half
                end if
            end for
        end if
    end for
end sub

function makeGlowBitmap(fw as integer, fh as integer, color as integer, peak as integer, rings as integer, coreWhite as float, soft as boolean) as object
    bm = CreateObject("roBitmap", { width: fw, height: fh, AlphaEnable: true })
    bm.Clear(&H00000000)
    drawGlow(bm, int(fw / 2), int(fh / 2), int(fw / 2) - 1, int(fh / 2) - 1, color, peak, rings, coreWhite, soft)
    return bm
end function

' Bake the shared glow set: 64x64 orbs and two speck variants per color.
sub initGlowKit(ctx as object)
    pal = glowPalette()
    ctx.glowOrbs = []
    ctx.glowSpecksDim = []
    ctx.glowSpecksBright = []
    ctx.haloArt = {}
    sp = int(12 * ctx.scale)
    if sp < 8 then sp = 8
    for each c in pal
        orb = makeGlowBitmap(64, 64, c, 70, 16, 0.25, false)
        ctx.glowOrbs.push(CreateObject("roRegion", orb, 0, 0, 64, 64))
        dimBm = makeGlowBitmap(sp, sp, c, 150, 6, 0.5, false)
        ctx.glowSpecksDim.push(CreateObject("roRegion", dimBm, 0, 0, sp, sp))
        brt = makeGlowBitmap(sp, sp, c, 255, 6, 0.8, false)
        ctx.glowSpecksBright.push(CreateObject("roRegion", brt, 0, 0, sp, sp))
    end for
    ctx.glowBitmaps = pal.count() * 3
end sub

' Hue (0..360) and saturation of a packed RGBA color.
function colorHueSat(color as integer) as object
    r = ((color >> 24) and &hFF) / 255.0
    g = ((color >> 16) and &hFF) / 255.0
    b = ((color >> 8) and &hFF) / 255.0
    mx = r
    if g > mx then mx = g
    if b > mx then mx = b
    mn = r
    if g < mn then mn = g
    if b < mn then mn = b
    d = mx - mn
    sat = 0.0
    if mx > 0 then sat = d / mx
    hue = 0.0
    if d > 0.0001 then
        if mx = r then
            hue = 60.0 * ((g - b) / d)
        else if mx = g then
            hue = 60.0 * ((b - r) / d + 2.0)
        else
            hue = 60.0 * ((r - g) / d + 4.0)
        end if
    end if
    if hue < 0 then hue = hue + 360.0
    return { hue: hue, sat: sat }
end function

' Species-matched neon color index: nearest neon hue to the species' most
' saturated color; washed-out species get a random vivid color.
function pickGlowIndex(spec as object, used as object) as integer
    best = invalid
    for each c in [spec.accent, spec.twoToneTop, spec.body]
        if c <> 0 then
            hs = colorHueSat(c)
            if best = invalid or hs.sat > best.sat then best = hs
        end if
    end for
    hues = glowHues()
    if best = invalid or best.sat < 0.35 then
        free = []
        for i = 0 to hues.count() - 1
            if not used.DoesExist(stri(i).trim()) then free.push(i)
        end for
        if free.count() > 0 then return free[Rnd(free.count()) - 1]
        return Rnd(hues.count()) - 1
    end if
    bi = 0
    bd = 999.0
    for i = 0 to hues.count() - 1
        dd = Abs(best.hue - hues[i])
        if dd > 180 then dd = 360 - dd
        ' prefer colors no live species already wears (keeps the tank varied)
        if used.DoesExist(stri(i).trim()) then dd = dd + 75
        if dd < bd then
            bd = dd
            bi = i
        end if
    end for
    return bi
end function

' Elliptical halo behind a fish: color index x size bucket, shared & lazy.
function getHaloArt(ctx as object, ci as integer, fishW as integer) as object
    sc = ctx.scale
    if fishW < 55 * sc then
        bucket = 0 : hw = int(78 * sc) : hh = int(44 * sc)
    else if fishW < 100 * sc then
        bucket = 1 : hw = int(130 * sc) : hh = int(72 * sc)
    else
        bucket = 2 : hw = int(200 * sc) : hh = int(110 * sc)
    end if
    key = "c" + stri(ci).trim() + "b" + stri(bucket).trim()
    art = ctx.haloArt[key]
    if art = invalid then
        bm = makeGlowBitmap(hw, hh, glowPalette()[ci], 84, 20, 0.0, true)
        art = { reg: CreateObject("roRegion", bm, 0, 0, hw, hh), w: hw, h: hh }
        ctx.haloArt[key] = art
        ctx.glowBitmaps = ctx.glowBitmaps + 1
    end if
    return art
end function

' Drifting plankton: tiny neon specks (twinkle by swapping dim/bright
' regions) plus a few large soft orbs. Fixed count, sprites made once.
sub initPlankton(ctx as object, specks as integer, orbs as integer)
    ctx.plankton = []
    pal = glowPalette()
    for i = 1 to specks + orbs
        isOrb = (i > specks)
        ci = Rnd(pal.count()) - 1
        if isOrb then
            reg = ctx.glowOrbs[ci]
            z = 3
            vx = (3 + Rnd(0) * 6) * ctx.scale
            amp = (14 + Rnd(20)) * ctx.scale
        else
            reg = ctx.glowSpecksDim[ci]
            z = 4
            if Rnd(3) = 1 then z = 45
            vx = (5 + Rnd(0) * 13) * ctx.scale
            amp = (6 + Rnd(22)) * ctx.scale
        end if
        if Rnd(2) = 1 then vx = -vx
        px = Rnd(ctx.W) * 1.0
        py = (Rnd(int(ctx.H * 0.8)) + int(ctx.H * 0.06)) * 1.0
        ctx.plankton.push({
            x: px, baseY: py, vx: vx, amp: amp,
            freq: 0.15 + Rnd(0) * 0.35, phase: Rnd(0) * 6.2832,
            ci: ci, orb: isOrb, bright: false,
            sprite: ctx.compositor.NewSprite(int(px), int(py), reg, z)
        })
    end for
end sub

sub updatePlankton(ctx as object, nowS as float, dt as float)
    wMax = ctx.W + 70.0
    for each p in ctx.plankton
        p.x = p.x + p.vx * dt
        if p.x > wMax then p.x = -70.0
        if p.x < -70.0 then p.x = wMax
        if not p.orb and Rnd(0) < dt * 0.35 then
            p.bright = not p.bright
            if p.bright then
                p.sprite.SetRegion(ctx.glowSpecksBright[p.ci])
            else
                p.sprite.SetRegion(ctx.glowSpecksDim[p.ci])
            end if
        end if
        p.sprite.MoveTo(int(p.x), int(p.baseY + Sin(nowS * p.freq + p.phase) * p.amp))
    end for
end sub

' ---------- spawning & behavior ----------

' Create one fish. If atEdge is false the fish starts somewhere inside the
' tank (initial population); otherwise it swims in from off-screen.
sub spawnFish(ctx as object, atEdge as boolean)
    spec = ctx.species[Rnd(ctx.species.count()) - 1]
    rawW = int((spec.sizeMin + Rnd(spec.sizeMax - spec.sizeMin)) * ctx.scale * (0.9 + Rnd(0) * 0.3))
    art = acquireFishArt(ctx, spec, rawW)
    w = art.w
    h = art.h
    dir = 1
    if Rnd(2) = 1 then dir = -1
    cruise = (120 - w * 0.5) * ctx.scale * (0.7 + Rnd(0) * 0.6)
    if cruise < 25 * ctx.scale then cruise = 25 * ctx.scale
    startY = (Rnd(int(ctx.H * 0.55)) + int(ctx.H * 0.12)) * 1.0
    f = {
        specName: spec.name,
        school: spec.school,
        dir: dir,
        speed: cruise,
        cruise: cruise,
        vx: dir * cruise,
        vy: 0.0,
        fleeX: 0.0,
        fleeY: 0.0,
        id: 0,
        x: 0.0,
        y: startY,
        baseY: startY,
        wobAmp: (6 + Rnd(14)) * ctx.scale,
        wobFreq: 0.6 + Rnd(0) * 1.2,
        phase: Rnd(0) * 6.2832,
        w: w,
        h: h,
        age: Rnd(0) * 10.0,
        maxAge: fishLifetime(),
        leaving: false,
        art: art,
        regRight: art.regRight,
        regLeft: art.regLeft,
        sprite: invalid
    }
    if atEdge then
        if dir = 1 then
            f.x = (-w - 5) * 1.0
        else
            f.x = (ctx.W + 5) * 1.0
        end if
    else
        f.x = Rnd(ctx.W) * 1.0
    end if
    reg = f.regRight
    if dir = -1 then reg = f.regLeft
    f.sprite = ctx.compositor.NewSprite(int(f.x), int(f.baseY), reg, 10 + int(w / (10 * ctx.scale)))
    ' neon halo: shared bitmap, own sprite below every fish (z=5)
    halo = getHaloArt(ctx, spec.glow, w)
    f.haloOX = int((w - halo.w) / 2)
    f.haloOY = int((h - halo.h) / 2)
    f.halo = ctx.compositor.NewSprite(int(f.x) + f.haloOX, int(f.baseY) + f.haloOY, halo.reg, 5)
    ctx.nextId = ctx.nextId + 1
    f.id = ctx.nextId
    ctx.fish.push(f)
end sub

sub spawnBubble(ctx as object, x as float, y as float, sizeIdx as integer)
    if ctx.bubbles.count() >= 26 then return
    t = ctx.bubRegions[sizeIdx]
    b = {
        x: x,
        y: y,
        rise: (18 + Rnd(30)) * ctx.scale,
        wob: Rnd(0) * 6.2832,
        sprite: ctx.compositor.NewSprite(int(x), int(y), t.reg, 40)
    }
    ctx.bubbles.push(b)
end sub

' Schooling aggregates (centroid + average velocity per species name).
' Reuses ctx.schools (an AA keyed by species name) across frames so the hot
' loop does not allocate; entries are only created for new names and pruned
' by pruneSchools() from the periodic housekeeping pass.
function computeSchools(ctx as object) as object
    schools = ctx.schools
    for each k in schools
        s = schools[k]
        s.cx = 0.0 : s.cy = 0.0 : s.vx = 0.0 : s.vy = 0.0 : s.n = 0
    end for
    for each f in ctx.fish
        if f.school then
            s = schools[f.specName]
            if s = invalid then
                s = { cx: 0.0, cy: 0.0, vx: 0.0, vy: 0.0, n: 0 }
                schools[f.specName] = s
            end if
            s.cx = s.cx + f.x
            s.cy = s.cy + f.y
            s.vx = s.vx + f.vx
            s.vy = s.vy + f.vy
            s.n = s.n + 1
        end if
    end for
    for each k in schools
        s = schools[k]
        if s.n > 0 then
            s.cx = s.cx / s.n
            s.cy = s.cy / s.n
            s.vx = s.vx / s.n
            s.vy = s.vy / s.n
        end if
    end for
    return schools
end function

sub pruneSchools(ctx as object)
    dead = []
    for each k in ctx.schools
        if ctx.schools[k].n = 0 then dead.push(k)
    end for
    for each k in dead
        ctx.schools.Delete(k)
    end for
end sub

sub schoolSteer(ctx as object, f as object, schools as object, dt as float)
    s = schools[f.specName]
    scale = ctx.scale
    if s <> invalid and s.n > 1 then
        ' cohesion + alignment
        f.vx = f.vx + ((s.cx - f.x) * 0.4 + (s.vx - f.vx) * 0.8) * dt
        f.vy = f.vy + ((s.cy - f.y) * 0.4 + (s.vy - f.vy) * 0.8) * dt
    end if
    ' separation
    minD = f.w * 0.75
    for each o in ctx.fish
        if o.id <> f.id and o.school and o.specName = f.specName then
            dx = f.x - o.x
            dy = f.y - o.y
            d2 = dx * dx + dy * dy
            if d2 > 1.0 and d2 < minD * minD then
                d = Sqr(d2)
                f.vx = f.vx + (dx / d) * 130 * scale * dt
                f.vy = f.vy + (dy / d) * 130 * scale * dt
            end if
        end if
    end for
    ' wander
    f.vx = f.vx + (Rnd(0) - 0.5) * 150 * scale * dt
    f.vy = f.vy + (Rnd(0) - 0.5) * 90 * scale * dt
    ' soft wall steering, or hard exit when leaving
    margin = ctx.W * 0.08
    if not f.leaving then
        if f.x < margin and f.vx < 0 then f.vx = f.vx + 280 * scale * dt
        if f.x > ctx.W - margin and f.vx > 0 then f.vx = f.vx - 280 * scale * dt
        if f.y < ctx.H * 0.1 and f.vy < 0 then f.vy = f.vy + 220 * scale * dt
        if f.y > ctx.H * 0.78 and f.vy > 0 then f.vy = f.vy - 220 * scale * dt
    else
        if f.x < ctx.W / 2 then
            f.vx = f.vx - 320 * scale * dt
        else
            f.vx = f.vx + 320 * scale * dt
        end if
    end if
    ' clamp top speed
    maxV = f.cruise * 2.4
    v = Sqr(f.vx * f.vx + f.vy * f.vy)
    if v > maxV then
        f.vx = f.vx / v * maxV
        f.vy = f.vy / v * maxV
    end if
end sub

' Big fish scatter nearby schooling fish.
sub scatterCheck(ctx as object)
    for each big in ctx.fish
        if big.w > 90 * ctx.scale then
            for each prey in ctx.fish
                if prey.school then
                    dx = prey.x - big.x
                    dy = prey.y - big.y
                    if Abs(dx) < 130 * ctx.scale and Abs(dy) < 90 * ctx.scale then
                        d = Sqr(dx * dx + dy * dy) + 1.0
                        prey.fleeX = prey.fleeX + (dx / d) * 200 * ctx.scale
                        prey.fleeY = prey.fleeY + (dy / d) * 150 * ctx.scale
                    end if
                end if
            end for
        end if
    end for
end sub

' ---------- seaweed (baked sway frames) ----------
'
' Each seaweed variant is pre-rendered once into a horizontal strip of
' seaweedFrames() sway poses; strands are sprites that step through the
' strip with SetRegion. Same sway math as the old per-frame DrawLine
' version: offset(k) = Sin(theta + k*0.45) * k * 2.2 * scale, with the
' strand's phase/speed folded into theta at runtime. Nothing is drawn into
' these bitmaps after startup (Roku OS 16: don't modify a bitmap that was
' drawn earlier in the same frame).

function seaweedFrames() as integer
    return 20
end function

function bakeSeaweedVariant(segs as integer, segLen as float, color as integer, scale as float) as object
    nf = seaweedFrames()
    rad = int(3 * scale)
    if rad < 1 then rad = 1
    amp = segs * 2.2 * scale
    fw = int(amp * 2) + rad * 2 + 6
    fh = int(segs * segLen) + rad + 4
    strip = CreateObject("roBitmap", { width: fw * nf, height: fh, AlphaEnable: true })
    strip.Clear(&H00000000)
    regions = []
    baseY = fh - 1.0
    for fi = 0 to nf - 1
        theta = fi * 6.2832 / nf
        ox = fi * fw + fw / 2.0
        px = ox
        py = baseY
        for k = 1 to segs
            sway = Sin(theta + k * 0.45) * k * 2.2 * scale
            nx = ox + sway
            ny = baseY - k * segLen
            strip.DrawLine(int(px), int(py), int(nx), int(ny), color)
            strip.DrawLine(int(px) + 1, int(py), int(nx) + 1, int(ny), color)
            fillEllipse(strip, int(nx), int(ny), rad, rad, color)
            px = nx
            py = ny
        end for
        regions.push(CreateObject("roRegion", strip, fi * fw, 0, fw, fh))
    end for
    return { strip: strip, regions: regions, fw: fw, fh: fh }
end function

' Pick the sway frame for a strand at time nowS; only touches the sprite
' when the frame actually changes.
sub updateSeaweed(strands as object, variants as object, nowS as float)
    nf = seaweedFrames()
    for each st in strands
        v = (nowS * st.speed + st.phase) * nf / 6.2832
        idx = int(v) mod nf
        if idx < 0 then idx = idx + nf
        if idx <> st.frame then
            st.frame = idx
            st.sprite.SetRegion(variants[st.variant].regions[idx])
        end if
    end for
end sub

' ---------- background ----------

function waterColor(y as integer, H as integer) as integer
    t = y / (H * 1.0)
    return rgb(int(13 + (2 - 13) * t), int(71 + (18 - 71) * t), int(161 + (41 - 161) * t))
end function

sub drawLightRay(bg as object, bx as float, bw as float, lean as float, H as integer, strength as float)
    maxY = int(H * 0.8)
    for yy = 0 to maxY step 2
        t = yy / (H * 1.0)
        x0 = bx + lean * t
        x1 = bx + bw + (lean - bw * 0.4) * t
        fade = 1.0 - yy / (maxY * 1.0)
        col = lerpColor(waterColor(yy, H), &HFFFFFFFF, strength * fade)
        bg.DrawLine(int(x0), yy, int(x1), yy, col)
        bg.DrawLine(int(x0), yy + 1, int(x1), yy + 1, col)
    end for
end sub

' ---------- diagnostics (debug console, telnet <roku-ip> 8085) ----------

sub logDiagnostics(ctx as object, nowS as float, reason as string)
    bubbleCount = ctx.bubbles.count()
    poolN = ctx.pool.count()
    inUse = 0
    for each k in ctx.pool
        if ctx.pool[k].refs > 0 then inUse = inUse + 1
    end for
    line = "[aquarium] " + reason + " t=" + stri(int(nowS)).trim() + "s"
    line = line + " fps=" + fmt1(ctx.fps)
    line = line + " fish=" + stri(ctx.fish.count()).trim()
    line = line + " bubbles=" + stri(bubbleCount).trim()
    ' sprites: fish + halos + bubbles + plankton + 7 seaweed + clock (+ bg)
    spriteN = ctx.fish.count() * 2 + bubbleCount + ctx.plankton.count() + 8
    if not ctx.bgDirect then spriteN = spriteN + 1
    line = line + " sprites=" + stri(spriteN).trim()
    line = line + " species=" + stri(ctx.species.count()).trim()
    line = line + " glowBitmaps=" + stri(ctx.glowBitmaps).trim()
    line = line + " pool=" + stri(poolN).trim() + "/" + stri(ctx.poolMax).trim()
    line = line + " (inUse=" + stri(inUse).trim() + ")"
    line = line + " fishBitmapsLive=" + stri(poolN * 2).trim()
    line = line + " fishBitmapsCreated=" + stri(ctx.bitmapsCreated).trim()
    line = line + " hits=" + stri(ctx.poolHits).trim()
    line = line + " misses=" + stri(ctx.poolMisses).trim()
    line = line + " evictions=" + stri(ctx.poolEvictions).trim()
    line = line + " spawns=" + stri(ctx.nextId).trim()
    line = line + memoryInfo(ctx)
    print line
end sub

' Every call is guarded: these APIs vary by firmware and a missing member
' function is a runtime error, not invalid.
function memoryInfo(ctx as object) as string
    out = ""
    try
        out = out + " memLevel=" + ctx.devInfo.GetGeneralMemoryLevel()
    catch e1
    end try
    if ctx.memMon <> invalid then
        try
            out = out + " memLimitPct=" + stri(ctx.memMon.GetMemoryLimitPercent()).trim()
        catch e2
        end try
        try
            out = out + " availKiB=" + stri(ctx.memMon.GetChannelAvailableMemory()).trim()
        catch e3
        end try
    end if
    try
        gc = RunGarbageCollector()
        if gc <> invalid then out = out + " gcCount=" + stri(gc.COUNT).trim() + " gcOrphaned=" + stri(gc.ORPHANED).trim()
    catch e4
    end try
    return out
end function

function useDirectBackground() as boolean
    return true
end function

function fmt1(v as float) as string
    t = int(v * 10 + 0.5)
    return stri(int(t / 10)).trim() + "." + stri(t mod 10).trim()
end function

sub logStartup(sw as integer, sh as integer)
    line = "[aquarium] v0.5.0 start screen=" + stri(sw).trim() + "x" + stri(sh).trim()
    try
        di = CreateObject("roDeviceInfo")
        line = line + " ui=" + di.GetUIResolution().name
        ds = di.GetDisplaySize()
        line = line + " display=" + stri(ds.w).trim() + "x" + stri(ds.h).trim()
        line = line + " model=" + di.GetModel()
    catch e
    end try
    print line
end sub

' ---------- main ----------

sub runAquarium()
    ' Speed pass (v0.4.2): render at 1280x720 and let the Roku scale to the
    ' output (2.25x fewer pixels than FHD per blit, smaller textures).
    screen = CreateObject("roScreen", true, 1280, 720)
    if screen = invalid then screen = CreateObject("roScreen", true)
    port = CreateObject("roMessagePort")
    screen.SetMessagePort(port)
    screen.SetAlphaEnable(true)

    W = screen.GetWidth()
    H = screen.GetHeight()
    scale = H / 720.0
    logStartup(W, H)

    ' ---- background: gradient + light rays + sand, pre-rendered once ----
    bg = CreateObject("roBitmap", { width: W, height: H, AlphaEnable: false })
    stripH = 4
    y = 0
    while y < H
        bg.DrawRect(0, y, W, stripH, waterColor(y, H))
        y = y + stripH
    end while
    for i = 1 to 4
        drawLightRay(bg, Rnd(W) * 1.0, (30 + Rnd(70)) * scale, (Rnd(0) - 0.5) * W * 0.15, H, 0.05 + Rnd(0) * 0.04)
    end for
    sandTop = int(H * 0.9)
    for yy = sandTop to H - 1
        t = (yy - sandTop) / ((H - sandTop) * 1.0)
        bg.DrawRect(0, yy, W, 1, rgb(int(168 - 40 * t), int(145 - 35 * t), int(100 - 25 * t)))
    end for
    for i = 1 to 500
        sx = Rnd(W) - 1
        sy = sandTop + Rnd(H - sandTop) - 1
        if Rnd(2) = 1 then
            bg.DrawRect(sx, sy, 2, 2, &H8A6F46FF)
        else
            bg.DrawRect(sx, sy, 2, 2, &HD9C49AFF)
        end if
    end for

    ' The opaque background is blitted directly with screen alpha disabled
    ' each frame (cheap copy), then alpha is re-enabled for the sprites. The
    ' compositor background is transparent (0) so it doesn't paint over it.
    ' Set useDirectBackground() to false to fall back to the v0.4.1 path.
    compositor = CreateObject("roCompositor")
    bgDirect = useDirectBackground()
    if bgDirect then
        compositor.SetDrawTo(screen, 0)
    else
        compositor.SetDrawTo(screen, &H000000FF)
        bgRegion = CreateObject("roRegion", bg, 0, 0, W, H)
        compositor.NewSprite(0, 0, bgRegion, 0)
    end if

    ' ---- shared tank state ----
    ctx = {
        screen: screen, compositor: compositor, W: W, H: H, scale: scale,
        species: [], fish: [], bubbles: [], bubRegions: [], nextId: 0,
        nextSpeciesId: 0, liveSpecies: {}, schools: {},
        pool: {}, poolMax: 20, poolTick: 0, bgDirect: bgDirect, fps: 0.0,
        glowOrbs: [], glowSpecksDim: [], glowSpecksBright: [], haloArt: {}, plankton: [], glowBitmaps: 0,
        poolHits: 0, poolMisses: 0, poolEvictions: 0, bitmapsCreated: 0,
        devInfo: CreateObject("roDeviceInfo"), memMon: CreateObject("roAppMemoryMonitor")
    }
    ' Low-memory warnings (roAppMemoryNotificationEvent) arrive on the same
    ' port; on a warning we flush unused fish art. Guarded for old firmware.
    if ctx.memMon <> invalid then
        try
            ctx.memMon.SetMessagePort(port)
            ctx.memMon.EnableMemoryWarningEvent(true)
        catch e
            print "[aquarium] memory warning events unavailable"
        end try
    end if

    ' bubble sprite templates (3 sizes)
    for i = 0 to 2
        r = int((2 + i * 2) * scale)
        if r < 2 then r = 2
        bm = CreateObject("roBitmap", { width: r * 2 + 2, height: r * 2 + 2, AlphaEnable: true })
        fillEllipse(bm, r + 1, r + 1, r, r, &HCFE8FF55)
        fillEllipse(bm, r, r, int(r * 0.5), int(r * 0.5), &HFFFFFF88)
        ctx.bubRegions.push({ reg: CreateObject("roRegion", bm, 0, 0, r * 2 + 2, r * 2 + 2) })
    end for

    initGlowKit(ctx)
    for i = 1 to 4
        addSpecies(ctx)
    end for
    for i = 1 to 10
        spawnFish(ctx, false)
    end for
    for i = 1 to 8
        spawnBubble(ctx, Rnd(W) * 1.0, Rnd(H) * 1.0, Rnd(3) - 1)
    end for
    initPlankton(ctx, 54, 6)
    edgeMargin = W * 0.02
    spawnTimer = 4.0
    speciesTimer = speciesDelay()
    diagTimer = 0.0

    ' ---- seaweed strands along the bottom ----
    ' 4 baked shape variants shared by 7 strands (each strand has its own
    ' position, phase and speed, so no two sway in sync).
    greens = [&H1F7A3DFF, &H27994BFF, &H1B6633FF]
    weedVariants = []
    for i = 1 to 4
        weedVariants.push(bakeSeaweedVariant(5 + Rnd(5), (14 + Rnd(12)) * scale, greens[Rnd(3) - 1], scale))
    end for
    strands = []
    for i = 0 to 6
        vi = i mod 4
        wv = weedVariants[vi]
        sx = (Rnd(int(W * 0.86)) + int(W * 0.07)) * 1.0
        strands.push({
            phase: Rnd(0) * 6.2832,
            speed: 0.5 + Rnd(0) * 0.5,
            variant: vi,
            frame: 0,
            sprite: compositor.NewSprite(int(sx - wv.fw / 2.0), H - wv.fh, wv.regions[0], 50)
        })
    end for

    ' ---- clock (anti-burn-in: wanders every minute) ----
    font = CreateObject("roFontRegistry").GetDefaultFont(int(26 * scale), false, false)
    now0 = CreateObject("roDateTime")
    clockX = int(W * 0.05)
    clockY = int(H * 0.05)
    lastClockMove = -60.0
    clockStr = ""
    ' Clock text is rendered into a small bitmap once a minute and shown as
    ' a sprite instead of DrawText every frame.
    clockBmW = font.GetOneLineWidth("88:88", 1000) + 8
    clockBmH = font.GetOneLineHeight() + 4
    clockBm = CreateObject("roBitmap", { width: clockBmW, height: clockBmH, AlphaEnable: true })
    clockBm.Clear(&HFFFFFF00)
    clockSprite = compositor.NewSprite(clockX, clockY, CreateObject("roRegion", clockBm, 0, 0, clockBmW, clockBmH), 60)
    fpsFrames = 0
    fpsMarkS = 0.0
    lastClockMin = -1
    lastClockHour = -1

    timer = CreateObject("roTimespan")
    timer.Mark()
    lastMs = 0

    while true
        msg = port.GetMessage()
        if msg <> invalid then
            mt = type(msg)
            if mt = "roUniversalControlEvent" then exit while
            if mt = "roAppMemoryNotificationEvent" then
                flushUnusedArt(ctx, invalid)
                logDiagnostics(ctx, timer.TotalMilliseconds() / 1000.0, "LOW-MEMORY WARNING (flushed unused art)")
            end if
        end if

        nowMs = timer.TotalMilliseconds()
        dt = (nowMs - lastMs) / 1000.0
        if dt > 0.05 then dt = 0.05
        lastMs = nowMs
        nowS = nowMs / 1000.0

        ' population management
        spawnTimer = spawnTimer - dt
        if spawnTimer <= 0 and ctx.fish.count() < 14 then
            spawnFish(ctx, true)
            spawnTimer = spawnDelay()
            ' catch up quickly when the tank is thin (target ~10-14 fish)
            if ctx.fish.count() < 11 then spawnTimer = 1.5 + Rnd(0) * 2.5
        end if
        speciesTimer = speciesTimer - dt
        if speciesTimer <= 0 then
            addSpecies(ctx)
            speciesTimer = speciesDelay()
        end if
        diagTimer = diagTimer - dt
        if diagTimer <= 0 then
            if nowS - fpsMarkS > 0.5 then ctx.fps = fpsFrames / (nowS - fpsMarkS)
            fpsFrames = 0
            fpsMarkS = nowS
            pruneSchools(ctx)
            logDiagnostics(ctx, nowS, "stats")
            diagTimer = 60.0
        end if

        schools = computeSchools(ctx)
        scatterCheck(ctx)

        for i = ctx.fish.count() - 1 to 0 step -1
            f = ctx.fish[i]
            f.age = f.age + dt
            if f.age > f.maxAge then f.leaving = true

            if f.school then
                schoolSteer(ctx, f, schools, dt)
                decay = 4 * dt
                if decay > 1 then decay = 1
                f.fleeX = f.fleeX * (1 - decay)
                f.fleeY = f.fleeY * (1 - decay)
                f.x = f.x + (f.vx + f.fleeX) * dt
                f.y = f.y + (f.vy + f.fleeY) * dt
                newDir = 1
                if f.vx + f.fleeX < -5 then newDir = -1
                if f.vx + f.fleeX > 5 then newDir = 1
                if newDir <> f.dir and Abs(f.vx + f.fleeX) > 5 then
                    f.dir = newDir
                    if f.dir = 1 then
                        f.sprite.SetRegion(f.regRight)
                    else
                        f.sprite.SetRegion(f.regLeft)
                    end if
                end if
                fy = f.y + Sin(nowS * f.wobFreq + f.phase) * f.wobAmp * 0.4
            else
                if not f.leaving and Rnd(0) < dt * 0.04 then
                    f.dir = -f.dir
                    if f.dir = 1 then
                        f.sprite.SetRegion(f.regRight)
                    else
                        f.sprite.SetRegion(f.regLeft)
                    end if
                end if
                ' stay in the tank until maxAge: turn around at the edges
                if not f.leaving then
                    turn = false
                    if f.dir = 1 and f.x > W - f.w - edgeMargin then turn = true
                    if f.dir = -1 and f.x < edgeMargin then turn = true
                    if turn then
                        f.dir = -f.dir
                        if f.dir = 1 then
                            f.sprite.SetRegion(f.regRight)
                        else
                            f.sprite.SetRegion(f.regLeft)
                        end if
                    end if
                end if
                f.x = f.x + f.dir * f.speed * dt
                fy = f.baseY + Sin(nowS * f.wobFreq + f.phase) * f.wobAmp
            end if

            ' occasionally blow a bubble from the mouth
            if Rnd(0) < dt * 0.05 then
                spawnBubble(ctx, f.x + f.dir * f.w * 0.45, fy + f.h * 0.15, Rnd(3) - 1)
            end if

            gone = false
            if f.dir = 1 and f.x > W + f.w then gone = true
            if f.dir = -1 and f.x < -f.w then gone = true
            if gone then
                f.sprite.Remove()
                f.sprite = invalid
                f.halo.Remove()
                f.halo = invalid
                f.regRight = invalid
                f.regLeft = invalid
                releaseFishArt(ctx, f.art)
                f.art = invalid
                ctx.fish.delete(i)
            else
                f.sprite.MoveTo(int(f.x), int(fy))
                f.halo.MoveTo(int(f.x) + f.haloOX, int(fy) + f.haloOY)
            end if
        end for

        for each b in ctx.bubbles
            b.y = b.y - b.rise * dt
            b.wob = b.wob + dt * 3
            if b.y < -10 then
                b.y = H + 10
                b.x = Rnd(W) * 1.0
            end if
            b.sprite.MoveTo(int(b.x + Sin(b.wob) * 6 * scale), int(b.y))
        end for

        updateSeaweed(strands, weedVariants, nowS)
        updatePlankton(ctx, nowS, dt)

        ' clock: move every minute (anti-burn-in); re-render text only when
        ' the minute changes, and always before this frame's draws
        if nowS - lastClockMove > 60 then
            clockX = int((Rnd(70) + 5) / 100.0 * W)
            clockY = int((Rnd(60) + 5) / 100.0 * H)
            clockSprite.MoveTo(clockX, clockY)
            lastClockMove = nowS
        end if
        now0.Mark()
        now0.ToLocalTime()
        mm = now0.GetMinutes()
        hr = now0.GetHours()
        if mm <> lastClockMin or hr <> lastClockHour then
            mmStr = stri(mm).trim()
            if mm < 10 then mmStr = "0" + mmStr
            clockStr = stri(hr).trim() + ":" + mmStr
            lastClockMin = mm
            lastClockHour = hr
            clockBm.Clear(&HFFFFFF00)
            clockBm.DrawText(clockStr, 4, 2, &HFFFFFFB0, font)
        end if

        if bgDirect then
            screen.SetAlphaEnable(false)
            screen.DrawObject(0, 0, bg)
            screen.SetAlphaEnable(true)
        end if
        compositor.DrawAll()
        screen.SwapBuffers()
        fpsFrames = fpsFrames + 1
        frameMs = timer.TotalMilliseconds() - nowMs
        if frameMs < 30 then sleep(30 - frameMs)
    end while
end sub
