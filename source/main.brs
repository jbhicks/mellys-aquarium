' Aquarium screensaver - procedural 2D fish tank using roScreen/roCompositor.
' Fish are procedurally generated (color, proportions, stripes/spots, fins)
' and enter/leave the scene over time. Runs as both the screensaver entry
' point and the channel UI so it can be previewed by launching the channel.

sub RunScreenSaver()
    runAquarium()
end sub

sub RunUserInterface()
    runAquarium()
end sub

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

' Filled ellipse via horizontal scanlines (portable across firmware/simulators).
sub fillEllipse(target as object, cx as integer, cy as integer, rx as integer, ry as integer, color as integer)
    if rx < 1 then rx = 1
    if ry < 1 then ry = 1
    for dy = -ry to ry
        t = dy / (ry * 1.0)
        halfW = int(rx * Sqr(1.0 - t * t))
        target.DrawLine(cx - halfW, cy + dy, cx + halfW, cy + dy, color)
    end for
end sub

' A "species" is a bag of randomized visual traits; individuals are rendered
' from it with their own size jitter.
function newSpecies() as object
    hue = Rnd(0) * 360.0
    body = hsvColor(hue, 0.55 + Rnd(0) * 0.35, 0.78 + Rnd(0) * 0.22)
    return {
        body: body,
        belly: hsvColor(hue, 0.2 + Rnd(0) * 0.3, 0.92),
        detail: scaleColor(body, 0.55),
        bodyRatio: 0.42 + Rnd(0) * 0.18,  ' bitmap height per unit width
        tailLen: 0.15 + Rnd(0) * 0.13,    ' fraction of width
        tailHalf: 0.25 + Rnd(0) * 0.2,    ' fraction of height
        stripes: Rnd(4) - 1,              ' 0..3 vertical bands
        spots: Rnd(2) = 1,
        dorsal: Rnd(10) > 2               ' 80% grow a dorsal fin
    }
end function

function makeFishBitmap(spec as object, w as integer, h as integer, facingRight as boolean) as object
    bm = CreateObject("roBitmap", { width: w, height: h, AlphaEnable: true })
    cx = w / 2.0
    cy = h / 2.0
    rx = w * 0.34
    ry = h * 0.30
    tailDir = 1
    headDir = -1
    if facingRight then
        tailDir = -1
        headDir = 1
    end if

    ' tail: filled triangle fan from body to a point
    tailBase = cx + tailDir * rx * 0.85
    tailLen = w * spec.tailLen
    tailHalf = h * spec.tailHalf
    k = 0
    while k <= tailLen
        half = tailHalf * (1.0 - k / tailLen)
        x = int(tailBase + tailDir * k)
        bm.DrawLine(x, int(cy - half), x, int(cy + half), spec.body)
        k = k + 1
    end while

    ' body and belly
    fillEllipse(bm, int(cx), int(cy), int(rx), int(ry), spec.body)
    fillEllipse(bm, int(cx), int(cy + ry * 0.35), int(rx * 0.72), int(ry * 0.5), spec.belly)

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
        for i = 1 to 3
            dx = (Rnd(0) * 2.0 - 1.0) * rx * 0.6
            dy = (Rnd(0) * 2.0 - 1.0) * ry * 0.6
            frac = (dx / rx) ^ 2 + (dy / ry) ^ 2
            if frac < 0.7 then
                fillEllipse(bm, int(cx + dx), int(cy + dy), int(w * 0.03) + 1, int(w * 0.03) + 1, spec.detail)
            end if
        end for
    end if

    ' dorsal fin
    if spec.dorsal then
        fillEllipse(bm, int(cx - headDir * rx * 0.15), int(cy - ry * 0.85), int(rx * 0.35), int(ry * 0.4), spec.detail)
    end if

    ' eye
    ex = int(cx + headDir * rx * 0.55)
    ey = int(cy - ry * 0.25)
    er = int(w * 0.055)
    if er < 2 then er = 2
    fillEllipse(bm, ex, ey, er, er, &HFFFFFFFF)
    fillEllipse(bm, ex + headDir, ey, int(er * 0.55), int(er * 0.55), &H101018FF)
    return bm
end function

' Create one fish. If atEdge is false the fish starts somewhere inside the
' tank (initial population); otherwise it swims in from off-screen.
sub spawnFish(ctx as object, atEdge as boolean)
    spec = ctx.species[Rnd(ctx.species.count()) - 1]
    w = int((55 + Rnd(80)) * ctx.scale * (0.9 + Rnd(0) * 0.3))
    h = int(w * spec.bodyRatio)
    dir = 1
    if Rnd(2) = 1 then dir = -1
    bmR = makeFishBitmap(spec, w, h, true)
    bmL = makeFishBitmap(spec, w, h, false)
    f = {
        dir: dir,
        speed: (120 - w * 0.5) * ctx.scale * (0.7 + Rnd(0) * 0.6),
        baseY: (Rnd(int(ctx.H * 0.55)) + int(ctx.H * 0.12)) * 1.0,
        wobAmp: (6 + Rnd(14)) * ctx.scale,
        wobFreq: 0.6 + Rnd(0) * 1.2,
        phase: Rnd(0) * 6.2832,
        w: w,
        age: Rnd(0) * 10.0,
        maxAge: 25.0 + Rnd(0) * 30.0,
        leaving: false,
        regRight: CreateObject("roRegion", bmR, 0, 0, w, h),
        regLeft: CreateObject("roRegion", bmL, 0, 0, w, h),
        sprite: invalid
    }
    if f.speed < 25 * ctx.scale then f.speed = 25 * ctx.scale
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
    ctx.fish.push(f)
end sub

sub drawSeaweed(screen as object, strands as object, H as integer, scale as float, nowS as float)
    for each s in strands
        px = s.x
        py = H * 1.0
        for k = 1 to s.segs
            sway = Sin(nowS * s.speed + k * 0.45 + s.phase) * k * 2.2 * scale
            nx = s.x + sway
            ny = H - k * s.segLen
            screen.DrawLine(int(px), int(py), int(nx), int(ny), s.color)
            screen.DrawLine(int(px) + 1, int(py), int(nx) + 1, int(ny), s.color)
            fillEllipse(screen, int(nx), int(ny), int(3 * scale), int(3 * scale), s.color)
            px = nx
            py = ny
        end for
    end for
end sub

sub runAquarium()
    screen = CreateObject("roScreen", true)
    port = CreateObject("roMessagePort")
    screen.SetMessagePort(port)
    screen.SetAlphaEnable(true)

    W = screen.GetWidth()
    H = screen.GetHeight()
    scale = H / 720.0

    ' ---- background gradient, pre-rendered once ----
    bg = CreateObject("roBitmap", { width: W, height: H, AlphaEnable: false })
    topR = 13 : topG = 71 : topB = 161
    botR = 2 : botG = 18 : botB = 41
    stripH = 4
    y = 0
    while y < H
        t = y / (H * 1.0)
        bg.DrawRect(0, y, W, stripH, rgb(int(topR + (botR - topR) * t), int(topG + (botG - topG) * t), int(topB + (botB - topB) * t)))
        y = y + stripH
    end while

    compositor = CreateObject("roCompositor")
    compositor.SetDrawTo(screen, &H000000FF)
    bgRegion = CreateObject("roRegion", bg, 0, 0, W, H)
    compositor.NewSprite(0, 0, bgRegion, 0)

    ' ---- shared tank state ----
    ctx = { screen: screen, compositor: compositor, W: W, H: H, scale: scale, species: [], fish: [] }
    for i = 1 to 4
        ctx.species.push(newSpecies())
    end for
    for i = 1 to 9
        spawnFish(ctx, false)
    end for
    spawnTimer = 4.0
    speciesTimer = 35.0 + Rnd(0) * 20.0

    ' ---- bubbles ----
    bubbles = []
    for i = 1 to 14
        r = int((2 + Rnd(4)) * scale)
        bm = CreateObject("roBitmap", { width: r * 2 + 2, height: r * 2 + 2, AlphaEnable: true })
        fillEllipse(bm, r + 1, r + 1, r, r, &HCFE8FF55)
        fillEllipse(bm, r, r, int(r * 0.5), int(r * 0.5), &HFFFFFF88)
        reg = CreateObject("roRegion", bm, 0, 0, r * 2 + 2, r * 2 + 2)
        b = {
            x: Rnd(W) * 1.0,
            y: Rnd(H) * 1.0,
            rise: (18 + Rnd(30)) * scale,
            wob: Rnd(0) * 6.2832,
            sprite: compositor.NewSprite(0, 0, reg, 40)
        }
        b.sprite.MoveTo(int(b.x), int(b.y))
        bubbles.push(b)
    end for

    ' ---- seaweed strands along the bottom ----
    strands = []
    greens = [&H1F7A3DFF, &H27994BFF, &H1B6633FF]
    for i = 1 to 7
        strands.push({
            x: (Rnd(int(W * 0.86)) + int(W * 0.07)) * 1.0,
            segs: 5 + Rnd(5),
            segLen: (14 + Rnd(12)) * scale,
            phase: Rnd(0) * 6.2832,
            speed: 0.5 + Rnd(0) * 0.5,
            color: greens[Rnd(3) - 1]
        })
    end for

    ' ---- clock (anti-burn-in: wanders every minute) ----
    font = CreateObject("roFontRegistry").GetDefaultFont(int(26 * scale), false, false)
    now0 = CreateObject("roDateTime")
    clockX = int(W * 0.05)
    clockY = int(H * 0.05)
    lastClockMove = -60.0

    timer = CreateObject("roTimespan")
    timer.Mark()
    lastMs = 0

    while true
        msg = port.GetMessage()
        if msg <> invalid and type(msg) = "roUniversalControlEvent" then exit while

        nowMs = timer.TotalMilliseconds()
        dt = (nowMs - lastMs) / 1000.0
        if dt > 0.05 then dt = 0.05
        lastMs = nowMs
        nowS = nowMs / 1000.0

        ' population management: new fish swim in, old fish leave
        spawnTimer = spawnTimer - dt
        if spawnTimer <= 0 and ctx.fish.count() < 13 then
            spawnFish(ctx, true)
            spawnTimer = 1.5 + Rnd(0) * 3.5
        end if

        ' a new species drifts into the gene pool now and then
        speciesTimer = speciesTimer - dt
        if speciesTimer <= 0 then
            ctx.species.push(newSpecies())
            if ctx.species.count() > 8 then ctx.species.delete(0)
            speciesTimer = 30.0 + Rnd(0) * 30.0
        end if

        for i = ctx.fish.count() - 1 to 0 step -1
            f = ctx.fish[i]
            f.age = f.age + dt
            if f.age > f.maxAge then f.leaving = true

            ' occasional change of heart, unless heading out
            if not f.leaving and Rnd(0) < dt * 0.04 then
                f.dir = -f.dir
                if f.dir = 1 then
                    f.sprite.SetRegion(f.regRight)
                else
                    f.sprite.SetRegion(f.regLeft)
                end if
            end if

            f.x = f.x + f.dir * f.speed * dt
            fy = f.baseY + Sin(nowS * f.wobFreq + f.phase) * f.wobAmp

            gone = false
            if f.dir = 1 and f.x > W + f.w then gone = true
            if f.dir = -1 and f.x < -f.w then gone = true
            if gone then
                f.sprite.Remove()
                ctx.fish.delete(i)
            else
                f.sprite.MoveTo(int(f.x), int(fy))
            end if
        end for

        for each b in bubbles
            b.y = b.y - b.rise * dt
            b.wob = b.wob + dt * 3
            if b.y < -10 then
                b.y = H + 10
                b.x = Rnd(W) * 1.0
            end if
            b.sprite.MoveTo(int(b.x + Sin(b.wob) * 6 * scale), int(b.y))
        end for

        compositor.DrawAll()
        drawSeaweed(screen, strands, H, scale, nowS)

        if nowS - lastClockMove > 60 then
            clockX = int((Rnd(70) + 5) / 100.0 * W)
            clockY = int((Rnd(60) + 5) / 100.0 * H)
            lastClockMove = nowS
        end if
        now0.Mark()
        now0.ToLocalTime()
        mm = now0.GetMinutes()
        mmStr = stri(mm).trim()
        if mm < 10 then mmStr = "0" + mmStr
        screen.DrawText(stri(now0.GetHours()).trim() + ":" + mmStr, clockX, clockY, &HFFFFFFB0, font)

        screen.SwapBuffers()
        frameMs = timer.TotalMilliseconds() - nowMs
        if frameMs < 30 then sleep(30 - frameMs)
    end while
end sub
