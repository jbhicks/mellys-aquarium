' Aquarium fish/creature behaviour (P2 extraction, 2026-11-15).
' Boids schooling, turn state machine, cleaner/feeding, territory and
' hiding, visitors, octopus and puff behaviour, moved verbatim (with
' comments) from source/main.brs. BrightScript resolves functions globally
' across source/*.brs, so call sites are unchanged.


' Schooling aggregates (centroid + average velocity per species x depth
' bucket). Reuses ctx.schools across frames so the hot loop does not
' allocate; entries are only created for new keys and pruned by
' pruneSchools() from the periodic housekeeping pass.
function computeSchools(ctx as object) as object
    schools = ctx.schools
    for each k in schools
        s = schools[k]
        s.cx = 0.0 : s.cy = 0.0 : s.vx = 0.0 : s.vy = 0.0 : s.n = 0
    end for
    for each f in ctx.fish
        if f.school then
            s = schools[f.schoolKey]
            if s = invalid then
                s = { cx: 0.0, cy: 0.0, vx: 0.0, vy: 0.0, n: 0 }
                schools[f.schoolKey] = s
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


' ---------- behavior (v0.13.0): traits, schooling, predator / prey ----------
'
' Every fish steers with the same cheap model (<= 16 fish, O(n^2) with
' squared-distance rejects): relax toward its cruise velocity along its
' heading and toward a slowly wandering target depth inside its band;
' schoolers cohere/align with the same species+depth bucket and keep a
' little separation; prey get a flee acceleration away from any threat
' (bigger or equal-size predator-class fish) within a radius that grows
' for shy fish; dashers now and then make a 1-2 s chase at a prey fish
' ahead of them (the prey always escapes - the dash speed is capped below
' the prey's flee speed once it is close). No horizontal wall steering:
' fish come and go freely off both edges. Facing only flips after the
' velocity has pointed the other way for a while (hysteresis).

' Threat pass: fish centers, flee accelerations, dash starts.
sub behaviorPass(ctx as object, dt as float)
    sc = ctx.scale
    for each f in ctx.fish
        f.cx = f.x + f.w * 0.5
        f.cy = f.y + f.h * 0.5
        f.fearX = 0.0
        f.fearY = 0.0
    end for
    for each p in ctx.fish
        if p.threat > 0 then
            ' maybe start a dash at a prey fish ahead
            if p.canDash then
                if p.dashT > 0 then
                    p.dashT = p.dashT - dt
                    t = p.target
                    near = false
                    if t <> invalid then
                        if t.sprite = invalid then t = invalid
                    end if
                    if t <> invalid then
                        ' got within a snap of it: the prey darts clear, the chase ends
                        if Abs(t.cx - p.cx) < p.w * 0.45 and Abs(t.cy - p.cy) < p.h * 0.6 then near = true
                    end if
                    if p.dashT <= 0 or t = invalid or near then
                        if near then t.fear = 1.0
                        p.dashT = 0.0
                        p.target = invalid
                        p.dashCD = (14.0 + Rnd(0) * 20.0) * (1.4 - p.aggr)
                        p.glideT = 1.1
                    end if
                else
                    p.dashCD = p.dashCD - dt
                    if p.dashCD <= 0 and not p.leaving and p.seen and p.task = invalid and (ctx.lightBucket < 2 or p.nocturnal) then
                        best = invalid
                        bestD = 1.0e9
                        for each q in ctx.fish
                            if q.prey and q.size <= p.size and q.bucket = p.bucket and q.seen and not q.calm then
                                dx = q.cx - p.cx
                                dy = q.cy - p.cy
                                if dx * p.face > 0 and Abs(dx) < 300 * sc and Abs(dy) < 130 * sc then
                                    d2 = dx * dx + dy * dy
                                    if d2 < bestD then
                                        bestD = d2
                                        best = q
                                    end if
                                end if
                            end if
                        end for
                        if best <> invalid then
                            p.target = best
                            p.dashT = 1.0 + p.aggr * 1.0
                            p.glideT = 0.0
                            ctx.dashes = ctx.dashes + 1
                            print "[aquarium] dash: "; p.art.cat.name; " -> "; best.art.cat.name
                            hideNear(ctx, best.cx, best.cy, 260 * sc)
                        else
                            p.dashCD = 3.0 + Rnd(0) * 4.0
                        end if
                    end if
                end if
            end if
            ' prey around this threat veer away
            for each q in ctx.fish
                if q.prey and q.size <= p.size and Abs(q.bucket - p.bucket) <= 1 and not q.calm then
                    dx = q.cx - p.cx
                    dy = q.cy - p.cy
                    R = (110 + 45 * p.size) * sc * (1.35 - 0.7 * q.bold) * (0.6 + 0.4 * p.threat)
                    if p.dashT > 0 then R = R * 1.4
                    if q.bucket <> p.bucket then R = R * 0.6
                    if Abs(dx) < R and Abs(dy) < R then
                        d2 = dx * dx + dy * dy
                        if d2 < R * R then
                            d = Sqr(d2) + 1.0
                            k = (1.0 - d / R) * p.threat
                            if k > q.fear then q.fear = k
                            ' away, plus a bias to keep going the way it was heading
                            acc = 520 * sc * k
                            q.fearX = q.fearX + (dx / d) * acc + q.face * acc * 0.35
                            q.fearY = q.fearY + (dy / d) * acc * 0.8
                        end if
                    end if
                end if
            end for
        end if
    end for
    territoryPass(ctx)
    visitorPass(ctx)
end sub


sub steerFish(ctx as object, f as object, schools as object, nowS as float, dt as float)
    sc = ctx.scale
    cr = f.cruise
    ' curiosity: short hover pauses (not while scared or leaving)
    if f.pauseT > 0 then
        f.pauseT = f.pauseT - dt
        cr = cr * 0.3
    else if f.fear < 0.05 and not f.leaving and f.seen and Rnd(0) < dt * 0.035 * f.curious then
        f.pauseT = 1.0 + Rnd(0) * 2.5
    end if

    ' curious front-glass inspect: near-bucket curious fish briefly slow to inspect the viewer
    if f.inspectT <> invalid and f.inspectT > 0.0 then
        f.inspectT = f.inspectT - dt
        if f.fear > 0.05 or f.dashT > 0 or f.turn2 <> invalid or f.turnT > 0 then
            f.inspectT = 0.0
        else
            cr = cr * 0.72
        end if
    else if f.curious <> invalid and f.curious > 0.5 and f.bucket = 0 and not f.leaving and f.seen then
        if f.turn2 = invalid and f.turnT <= 0 and (f.fear = invalid or f.fear < 0.05) and (f.dashT = invalid or f.dashT <= 0) then
            if f.x > 0.25 * ctx.W and f.x < 0.75 * ctx.W then
                if Rnd(0) < dt * 0.08 then
                    f.inspectT = 1.5 + Rnd(0) * 1.0
                    cr = cr * 0.72
                end if
            end if
        end if
    end if

    ' Post-dash recovery glide: ease target speed gently while decaying f.glideT
    if f.glideT <> invalid and f.glideT > 0.0 then
        f.glideT = f.glideT - dt
        if f.glideT < 0.0 then f.glideT = 0.0
        if (f.fear <> invalid and f.fear > 0.05) or (f.dashT <> invalid and f.dashT > 0) or f.turn2 <> invalid or (f.turnT <> invalid and f.turnT > 0) then
            f.glideT = 0.0
        else if f.glideT > 0.0 then
            cr = cr * (1.0 + 0.22 * (f.glideT / 1.1))
        end if
    end if
    ' bold fish linger (slow down) while low over the reef
    if f.bold > 0.6 and f.cy > ctx.H * 0.56 then cr = cr * (1.0 - 0.5 * (f.bold - 0.6))
    if f.leaving then cr = f.cruise * 1.25
    ' burst and glide: a fish does not hold one speed for minutes. Per-fish
    ' +-8% cruise/phase variation breaks lockstep school grids while keeping
    ' facing logic untouched (factor never changes sign).
    spdFreq = 0.62
    if f.spdFreq <> invalid then
        spdFreq = f.spdFreq
    else
        spdFreq = 0.62 * (0.92 + ((f.id mod 9) / 8.0) * 0.16)
    end if
    f.spdPh = f.spdPh + dt * spdFreq
    if f.spdPh > 6.2832 then f.spdPh = f.spdPh - 6.2832
    spdVar = 1.0
    if f.spdVar <> invalid then spdVar = f.spdVar
    cr = cr * spdVar * (0.84 + 0.26 * Sin(f.spdPh))
    ' v0.22.1: the whole tank calms at night. Species marked "night" in the
    ' catalog (anthias, puffer) keep their full pace; the rest slow down.
    night = ctx.lightBucket = 2
    if night and not f.nocturnal and not f.leaving then cr = cr * 0.45
    ' Deep-night nocturnal calm: non-leaving fish not currently dashing/scared gently slow cruise
    if night and not f.leaving and (f.dashT = invalid or f.dashT <= 0) and (f.fear = invalid or f.fear < 0.05) then
        cr = cr * 0.85
    end if

    ' Clear stale grazing timer if grazing task was interrupted (e.g. fear/leaving via endTask)
    if f.grazeT <> invalid and f.grazeT > 0.0 then
        if f.task = invalid or f.task.kind <> "graze" or f.task.phase <> 1 then
            f.grazeT = 0.0
        end if
    end if

    ' Morning foraging wakeup (6.0 <= hour < 8.5, not night): lively 1.06x cruise for active fish
    isMorning = false
    if ctx.dayNow <> invalid and ctx.dayNow.hour <> invalid then
        if ctx.dayNow.hour >= 6.0 and ctx.dayNow.hour < 8.5 and ctx.lightBucket <> 2 then isMorning = true
    end if
    if isMorning and not f.leaving and not (f.resting = true) then
        isGrazing = false
        if f.grazeT <> invalid and f.grazeT > 0 then isGrazing = true
        if f.task <> invalid and f.task.kind = "graze" then isGrazing = true
        isTurning = (f.turn2 <> invalid or (f.turnT <> invalid and f.turnT > 0))
        if not isGrazing and not isTurning then
            cr = cr * 1.06
        end if
    end if
    ' depth target wanders inside the band, and sits low at night
    f.tyT = f.tyT - dt
    if f.tyT <= 0 then
        if night then
            f.ty = f.bandT + (f.bandB - f.bandT) * (0.6 + Rnd(0) * 0.4)
        else
            f.ty = f.bandT + Rnd(0) * (f.bandB - f.bandT)
        end if
        f.tyT = 4.0 + Rnd(0) * 7.0
    end if
    tvx = f.dir * cr
    tvy = (f.ty - f.y) * 0.35

    ' Deep-night nocturnal settling bias toward lower reef cover (staggered per
    ' fish so resting reef fish spread organically instead of stacking on one line)
    if night and not f.leaving and (f.dashT = invalid or f.dashT <= 0) and (f.fear = invalid or f.fear < 0.05) then
        isReef = false
        if f.bold <> invalid and f.bold <= 0.5 then isReef = true
        if f.bandB <> invalid and f.bandB >= ctx.H * 0.6 then isReef = true
        settleY = ctx.H * 0.64 + ((f.id mod 5) - 2) * 14.0 * sc
        if isReef and f.y < settleY then
            settlePull = (settleY - f.y) * 0.12
            if settlePull > 8.0 * sc then settlePull = 8.0 * sc
            tvy = tvy + settlePull
        end if
    end if

    ' Morning foraging wakeup: gently rise out of nocturnal lower-reef cover when below 0.58 * ctx.H
    if isMorning and not f.leaving and not (f.resting = true) then
        isGrazing = false
        if f.grazeT <> invalid and f.grazeT > 0 then isGrazing = true
        if f.task <> invalid and f.task.kind = "graze" then isGrazing = true
        isTurning = (f.turn2 <> invalid or (f.turnT <> invalid and f.turnT > 0))
        if not isGrazing and not isTurning and f.y > 0.58 * ctx.H then
            tvy = tvy - 4.0 * sc
        end if
    end if

    lim = 0.45 * f.cruise
    if tvy > lim then tvy = lim
    if tvy < -lim then tvy = -lim
    kr = 0.9 * dt
    if f.dashT > 0 then
        ' chase: steer hard toward the target
        t = f.target
        dx = t.cx - f.cx
        dy = t.cy - f.cy
        d = Sqr(dx * dx + dy * dy) + 1.0
        ds = f.cruise * 2.4
        tvx = dx / d * ds
        tvy = dy / d * ds
        kr = 3.0 * dt
    end if
    ' v0.15: cleaning / grazing / plankton picks override the cruise target
    hasTask = false
    if f.task <> invalid then hasTask = taskSteer(ctx, f, dt)
    if hasTask then
        tvx = f.ttx
        tvy = f.tty
        kr = f.tkr * dt
    end if

    ' Cleaner-client station alignment and vertical damping
    if f.cleanT <> invalid and f.cleanT > 0.0 then
        if f.task = invalid or f.task.kind <> "clean" or f.task.phase <> 1 then
            f.cleanT = 0.0
        else if ctx.cleaner <> invalid then
            stationY = ctx.cleaner.top - f.h * 0.98
            ' Gentle vertical damping and restorative pull toward station depth
            f.vy = f.vy * (1.0 - 2.0 * dt)
            tvy = (stationY - f.y) * 1.6 + Sin(nowS * 1.3) * 1.5 * sc
        end if
    end if
    ' v0.22.1: at night the reef goes quiet. Most fish slow right down and
    ' hug the bottom of their depth band, spread out instead of schooling,
    ' and beat their tails slowly. They keep swimming - a parked sprite
    ' reads as broken, not asleep - and only the species marked "night" in
    ' the catalog (anthias, puffer) keep their full pace.
    resting = false
    if night and not f.leaving and f.seen and not f.nocturnal then
        resting = true
    end if
    f.resting = resting

    ' Ocean-swell vertical buoyancy drift during calm stationary states (grazing, cleaning, resting)
    isGrazing = false
    if f.task <> invalid and f.task.kind = "graze" and f.task.phase = 1 then
        isGrazing = true
    else if f.grazeT <> invalid and f.grazeT > 0 then
        f.grazeT = 0.0
    end if
    isCleaning = false
    if f.cleanT <> invalid and f.cleanT > 0 then isCleaning = true
    if f.task <> invalid and f.task.kind = "clean" and f.task.phase = 1 then isCleaning = true
    if (isGrazing or isCleaning or resting) and f.turn2 = invalid and f.turnT <= 0 then
        swell = Sin(nowS * 1.4 + f.id) * 1.2 * sc
        tvy = tvy + swell
        if hasTask then f.tty = f.tty + swell
        f.vy = f.vy + swell * 0.45 * dt
    end if
    if kr > 1 then kr = 1
    f.vx = f.vx + (tvx - f.vx) * kr
    f.vy = f.vy + (tvy - f.vy) * kr
    ' schooling: cohesion + alignment with the school, separation. A resting
    ' school skips cohesion/alignment but still keeps its spacing.
    if f.school and not hasTask then
        if not resting then
            s = schools[f.schoolKey]
            if s <> invalid and s.n > 1 then
                c = f.cohesion
                f.vx = f.vx + ((s.cx - f.x) * 0.4 * c + (s.vx - f.vx) * 0.8 * c) * dt
                f.vy = f.vy + ((s.cy - f.y) * 0.4 * c + (s.vy - f.vy) * 0.8 * c) * dt
                ' School vertical cohesion: gentle vertical pull toward schoolCenterY when straying
                if f.turn2 = invalid and f.turnT <= 0 and f.schoolKey <> "" then
                    vDiff = s.cy - f.y
                    if Abs(vDiff) > 90.0 * sc then
                        f.vy = f.vy + vDiff * 0.85 * dt
                    end if
                end if
            end if
        end if
        minDx = f.w * 1.25
        minDy = f.h * 1.05
        if minDx < 42.0 * sc then minDx = 42.0 * sc
        if minDy < 32.0 * sc then minDy = 32.0 * sc
        for each o in ctx.fish
            if o.schoolKey = f.schoolKey and o.id <> f.id then
                dx = f.x - o.x
                dy = f.y - o.y
                nx = dx / minDx
                ny = dy / minDy
                e2 = nx * nx + ny * ny
                if e2 < 1.0 then
                    if e2 < 0.0025 then
                        ' Deterministic break when two fish spawn/stack on the same spot
                        sx = 1.0
                        if f.id < o.id then sx = -1.0
                        sy = 1.0
                        if (f.id mod 2) = 0 then sy = -1.0
                        f.vx = f.vx + sx * 120.0 * sc * dt
                        f.vy = f.vy + sy * 95.0 * sc * dt
                    else
                        e = Sqr(e2)
                        push = 1.0 - e
                        f.vx = f.vx + (nx / e) * 165.0 * sc * push * dt
                        f.vy = f.vy + (ny / e) * 135.0 * sc * push * dt
                    end if
                end if
            end if
        end for
        ' Subtle individual buoyancy variation breaks lockstep diagonal queues
        if not resting and f.turn2 = invalid and f.turnT <= 0 then
            f.vy = f.vy + Sin(nowS * (0.48 + (f.id mod 5) * 0.09) + f.phase) * 9.0 * sc * dt
        end if
    end if
    ' Personal space for solo same-species pairs AND cross-species fish in the
    ' same depth bucket: stays active during resting (wider night spacing) and
    ' gently during task.phase=0 station/graze approaches so fish glide past
    ' cleanly rather than piling on top of each other.
    taskApproach = false
    if hasTask and f.task <> invalid then
        if (f.task.kind = "clean" or f.task.kind = "graze") and f.task.phase = 0 then taskApproach = true
    end if
    if (not hasTask or taskApproach) and f.dashT <= 0 and f.fear < 0.05 and f.turn2 = invalid and f.turnT <= 0 then
        sepGain = 1.0
        if taskApproach then sepGain = 0.65
        for each o in ctx.fish
            if o.id <> f.id and o.bucket = f.bucket and not (f.school and o.schoolKey = f.schoolKey) then
                if o.schoolKey = f.schoolKey then
                    ' Same-species solo pair (e.g. two parrotfish or moorish idols)
                    sepX = (f.w + o.w) * 0.60
                    sepY = (f.h + o.h) * 0.56
                    pushX = 115.0 * sepGain
                    pushY = 125.0 * sepGain
                else if resting then
                    sepX = (f.w + o.w) * 0.52
                    sepY = (f.h + o.h) * 0.54
                    pushX = 85.0 * sepGain
                    pushY = 115.0 * sepGain
                else
                    sepX = (f.w + o.w) * 0.46
                    sepY = (f.h + o.h) * 0.48
                    pushX = 72.0 * sepGain
                    pushY = 104.0 * sepGain
                end if
                dx = f.cx - o.cx
                dy = f.cy - o.cy
                if Abs(dx) < sepX and Abs(dy) < sepY then
                    nx = dx / sepX
                    ny = dy / sepY
                    e2 = nx * nx + ny * ny
                    if e2 < 1.0 then
                        if e2 < 0.0025 then
                            sy = 1.0
                            if f.id < o.id then sy = -1.0
                            f.vy = f.vy + sy * pushY * sc * dt
                        else
                            e = Sqr(e2)
                            push = 1.0 - e
                            f.vx = f.vx + (nx / e) * pushX * sc * push * dt
                            f.vy = f.vy + (ny / e) * pushY * sc * push * dt
                        end if
                    end if
                end if
            end if
        end for
    end if
    ' fear: flee acceleration; fear decays slowly so the burst lasts a moment
    f.vx = f.vx + f.fearX * dt
    f.vy = f.vy + f.fearY * dt
    f.fear = f.fear - dt * 0.6
    if f.fear < 0 then f.fear = 0.0
    if f.fear > 0.05 then f.pauseT = 0.0
    ' small wander; vertical soft limits (none horizontally: fish leave
    ' freely). A task may take a fish lower (station, grazing spots).
    if not hasTask and not resting then
        f.vx = f.vx + (Rnd(0) - 0.5) * 40 * sc * dt
        f.vy = f.vy + (Rnd(0) - 0.5) * 30 * sc * dt
        if f.y < ctx.H * 0.05 and f.vy < 0 then f.vy = f.vy + 240 * sc * dt
        if f.y + f.h > f.yBot and f.vy > 0 then f.vy = f.vy - 240 * sc * dt
    end if
    ' speed cap: faster when scared or dashing
    maxV = f.cruise * (1.5 + 1.3 * f.fear)
    if f.dashT > 0 then maxV = f.cruise * 2.4
    if hasTask then maxV = f.cruise * 2.0
    v2 = f.vx * f.vx + f.vy * f.vy
    if v2 > maxV * maxV then
        v = Sqr(v2)
        f.vx = f.vx / v * maxV
        f.vy = f.vy / v * maxV
    end if
    ' Facing must follow the direction of travel immediately. The old 0.45 s
    ' confirmation delay made every turn show the fish tail-first for almost
    ' half a second while its velocity had already reversed (v0.21.2).
    ' Threshold + the 0.21 s turn lock still keep it from flickering.
    want = f.face
    if f.vx > 14 * sc then want = 1
    if f.vx < -14 * sc then want = -1
    ' A fleeing fish has to turn even when it is slow. The velocity test
    ' above needs |vx| over the threshold, so a slow fish could drift away
    ' from a predator while still showing its old facing - backwards for
    ' as long as the flight lasted. The flee vector is the intent, so use
    ' it (v0.24.1).
    if f.fear > 0.12 then
        if f.fearX > 40 * sc then want = 1
        if f.fearX < -40 * sc then want = -1
    end if
    ' Coordinated school turn countdown
    if f.schoolTurnT <> invalid and f.schoolTurnT > 0.0 then
        f.schoolTurnT = f.schoolTurnT - dt
        if f.schoolTurnT <= 0.0 then
            f.schoolTurnT = 0.0
            if f.turn2 = invalid and f.turnT <= 0 then
                turnDir = -f.face
                if f.schoolTurnDir <> invalid then turnDir = f.schoolTurnDir
                if turnDir <> f.face then
                    want = turnDir
                    f.vx = turnDir * Abs(f.vx)
                    if Abs(f.vx) < 16.0 * sc then f.vx = turnDir * 16.0 * sc
                end if
            end if
        end if
    end if
    ' while a v2 arc is running the fish is mid-turn: the facing is already
    ' the arc's exit facing, so re-trigger requests wait (same lock role the
    ' v1 turnT flash played, for the longer arc time)
    if want <> f.face and f.turnT <= 0 and f.turn2 = invalid then
        oldFace = f.face
        f.face = want
        f.flipT = 0.0
        ctx.flips = ctx.flips + 1
        if f.pyaw <> invalid then
            ' the flip is itself a heading crossing - arc/flash art takes over
            if not releaseMode() then print "[pyaw] "; f.artKey; " id"; f.id; " flip-exit t="; nowS; " deg="; Int(f.pyaw.deg)
            f.pyaw = invalid
        end if
        if f.bank <> invalid then
            ' FM02-RT2: same crossing law as pyaw - the flip owns the sprite now
            if not releaseMode() then print "[bank] "; f.artKey; " id"; f.id; " flip-exit t="; nowS; " deg="; Int(f.bank.deg)
            f.bank = invalid
        end if
        if f.pitch <> invalid then
            ' FISH-MOVE-02/07: clear stale pitch before turn art takes over f.sprite
            f.pitch = invalid
            f.pitchState = 0
        end if
        ' a fish that turned around keeps going that way
        if f.dashT <= 0 then f.dir = want
        ' v2 (two prototype species, near bucket): a real curved arc
        startTurn2(ctx, f, oldFace)
        if f.turn2 = invalid then
            ' v1 fallback: bucket-scaled & depth-tinted 3-cell yaw poses
            ta = turnArtFor(ctx, f.artKey, f.bucket)
            if ta <> invalid then
                f.turnT = 0.21
                f.turnArt = ta
            end if
        end if
    else
        f.flipT = 0.0
    end if
end sub


' Helper to resolve a species art bucket (handles both f.art.buckets and f.art.b).
function targetBucketArt(f as object, b as integer) as object
    if f = invalid or f.art = invalid then return invalid
    if f.art.buckets <> invalid and b >= 0 and b < f.art.buckets.count() then
        return f.art.buckets[b]
    else if f.art.b <> invalid and b >= 0 and b < f.art.b.count() then
        return f.art.b[b]
    end if
    return invalid
end function


' FISH-MOVE-08: live far-bucket ceiling above mid_reef (same formula as spawnFish).
' Reads mid_reef.insts[0].y from ctx.sceneItems; returns invalid if absent.
function farReefCapY(ctx as object, h as float) as dynamic
    if ctx = invalid or ctx.sceneItems = invalid then return invalid
    sc = ctx.scale
    if sc <= 0.0 then sc = 1.0
    for each it in ctx.sceneItems
        if it.name = "mid_reef" then
            if it.insts <> invalid and it.insts.count() > 0 then
                return it.insts[0].y - h + sc * 2.0
            end if
            exit for
        end if
    end for
    return invalid
end function


' FISH-MOVE-02 clause 5: modulate turn2 arc duration and mid-arc speed dip from
' behavior state and approach speed while keeping species class (m2) as baseline.
' Urgent escape/pursuit turns tighter and faster; curious hover/graze/clean
' turns unhurried and flatter. Always stays within [0.36, 1.60] s so all 5 yaw
' poses register cleanly and pacing bounds hold.
function turn2ArcParams(f as object, m2 as object, spd0 as float) as object
    dur = m2.dur
    dip = m2.dip

    urgent = 0.0
    if f.dashT <> invalid and f.dashT > 0.0 then urgent = 1.0
    if f.fear <> invalid and f.fear > 0.15 then
        fk = (f.fear - 0.15) / 0.85
        if fk > 1.0 then fk = 1.0
        uFear = 0.45 + 0.55 * fk
        if uFear > urgent then urgent = uFear
    end if
    if f.task <> invalid then
        tk = f.task.kind
        if tk = "hide" then
            if urgent < 0.85 then urgent = 0.85
        else if tk = "guard" and f.task.chase <> invalid then
            if urgent < 0.90 then urgent = 0.90
        end if
    end if

    if urgent > 0.0 then
        dur = dur * (1.0 - 0.38 * urgent)
        dip = dip * (1.0 + 0.15 * urgent)
    else
        relaxed = false
        if f.pauseT <> invalid and f.pauseT > 0.0 then relaxed = true
        if f.inspectT <> invalid and f.inspectT > 0.0 then relaxed = true
        if f.task <> invalid then
            if f.task.kind = "graze" or f.task.kind = "clean" then relaxed = true
        end if
        if relaxed then
            dur = dur * 1.25
            dip = dip * 0.78
        end if
    end if

    if f.cruise <> invalid and f.cruise > 1.0 then
        rel = spd0 / f.cruise
        spdFactor = 1.0 - (rel - 1.0) * 0.12
        if spdFactor < 0.90 then spdFactor = 0.90
        if spdFactor > 1.12 then spdFactor = 1.12
        dur = dur * spdFactor
    end if

    if dur < 0.36 then dur = 0.36
    if dur > 1.60 then dur = 1.60
    if dip < 0.12 then dip = 0.12
    if dip > 0.48 then dip = 0.48
    return { dur: dur, dip: dip }
end function


' Begin an arc if this species/bucket/state qualifies. Runs INSIDE the facing
' flip: oldFace is the side the fish showed until this frame. Returning with
' f.turn2 = invalid means v1 takes the flip (its normal 3-cell flash).
sub startTurn2(ctx as object, f as object, oldFace as integer)
    m2 = turn2MetaFor(f.artKey)
    if m2 = invalid then return
    if f.resting then return                         ' bunched fish keep v1 flip
    if f.y + f.h * 0.5 > ctx.H * 0.82 then return   ' keep arcs off the sand

    f.weaveTo = -1
    if f.bucket = 0 then
        ' Solo cruising fish in the lower tank (y + 0.5*h >= 0.48*H) can weave near -> mid (b=0 -> b=1)
        if not f.school and (f.y + f.h * 0.5 >= ctx.H * 0.48) then
            bkArt1 = targetBucketArt(f, 1)
            if bkArt1 <> invalid and Rnd(100) <= 12 then
                f.weaveTo = 1
            end if
        end if
    else if f.bucket = 1 or f.bucket = 2 then
        ' Solo cruising fish near the reef band (mid_reef starts ~0.38*H, sand foot ~0.80*H)
        nearReef = (f.y + f.h * 0.5 >= ctx.H * 0.38) and (f.y + f.h * 0.5 <= ctx.H * 0.80)
        if not f.school and nearReef then
            if f.bucket = 1 then
                ' mid cruisers: 10% chance to weave mid -> near (b=0), else 18% chance to weave mid -> far (b=2)
                bkArt0 = targetBucketArt(f, 0)
                if bkArt0 <> invalid and Rnd(100) <= 10 then
                    f.weaveTo = 0
                else
                    bkArt2 = targetBucketArt(f, 2)
                    if bkArt2 <> invalid then
                        farCap = farReefCapY(ctx, bkArt2.h)
                        canWeaveFar = (farCap = invalid or f.y <= farCap + bkArt2.h * 0.5)
                        if canWeaveFar and Rnd(100) <= 18 then
                            f.weaveTo = 2
                        end if
                    end if
                end if
            else if f.bucket = 2 then
                ' far cruisers: 18% chance to weave far -> mid (b=1)
                bkArt1 = targetBucketArt(f, 1)
                if bkArt1 <> invalid and Rnd(100) <= 18 then
                    f.weaveTo = 1
                end if
            end if
        end if
        if f.weaveTo < 0 then return
    else
        return
    end if

    ta2 = turn2ArtFor(ctx, f.artKey, f.bucket)
    if ta2 = invalid then
        f.weaveTo = -1
        return
    end if
    ' pivot of the arc = current velocity direction; a nearly-stationary fish
    ' starts from its facing instead
    v = Sqr(f.vx * f.vx + f.vy * f.vy)
    ux = oldFace
    uy = 0.0
    if v > 0.5 then
        ux = f.vx / v
        uy = f.vy / v
        ' The arc must pivot the PRE-reversal heading: the facing law that got
        ' us here fires only once velocity has already crossed to the new side,
        ' so a pivot agreeing with the NEW facing must be negated - else the
        ' 180-degree arc exits moving against the facing it turned to, which
        ' re-arms the velocity-threshold flip and paces the fish in place
        ' (v0.25.14; gate: pilot/turn2_pacing_check.py).
        if ux * oldFace < 0 then
            ux = -ux
            uy = -uy
        end if
    end if
    spd0 = v
    if spd0 < f.cruise * 0.45 then spd0 = f.cruise * 0.45
    ' curve toward where the fish is already drifting vertically; a flat one
    ' curls back toward open water (screen y grows downward)
    sgn = 1
    if f.vy < -1.0 then
        sgn = -1
    else if f.vy > 1.0 then
        sgn = 1
    else if f.y + f.h * 0.5 > ctx.H * 0.5 then
        sgn = -1
    end if
    arcP = turn2ArcParams(f, m2, spd0)
    if oldFace = 1 then sideMark = "R" else sideMark = "L"
    f.turn2 = { t: 0.0, dur: arcP.dur, dip: arcP.dip, ux: ux, uy: uy, sgn: sgn, spd0: spd0, art: ta2, oldRight: (oldFace = 1), deg: 0.0, dkey: -1, lastSide: (oldFace = 1), capCell: turnCapCell(ctx, f.artKey), cells: sideMark, done: false }
    if not releaseMode() then print "[turn2] "; f.artKey; " arc start t0 dur="; arcP.dur; " sgn="; sgn; " spd0="; Int(spd0); " at "; Int(f.x); ","; Int(f.y)

    ' Coordinated school turn ripple: trigger nearby same-school fish to turn in a rippling wave
    if f.school and f.schoolKey <> invalid and f.schoolKey <> "" then
        sc = ctx.scale
        if sc <= 0.0 then sc = 1.0
        rMax = 180.0 * sc
        rMax2 = rMax * rMax
        newDir = f.face
        for each o in ctx.fish
            if o.id <> f.id and o.school and o.schoolKey = f.schoolKey and o.face = oldFace then
                if o.turn2 = invalid and o.turnT <= 0 and (o.schoolTurnT = invalid or o.schoolTurnT <= 0.0) then
                    dx = o.x - f.x
                    dy = o.y - f.y
                    if (dx * dx + dy * dy) <= rMax2 then
                        o.schoolTurnT = 0.08 + Rnd(0) * 0.16
                        o.schoolTurnDir = newDir
                    end if
                end if
            end if
        end for
    end if
end sub


' Advance the arc; writes the fish velocity from the SAME angle the art cell
' will be chosen from (achieved angular progress), so physics and art share one
' law. Called after steerFish, before position integration.
sub stepTurn2(ctx as object, f as object, dt as float)
    a2 = f.turn2
    a2.t = a2.t + dt
    e = a2.t / a2.dur
    if e > 1.0 then e = 1.0
    es = e * e * (3.0 - 2.0 * e)                    ' smoothstep: eases in and out
    deg = 180.0 * es
    a2.deg = deg
    rad = a2.sgn * deg * 0.0174532925199432954
    cs = Cos(rad)
    sn = Sin(rad)
    ' rotate the captured unit velocity by the achieved angle - at e=1 the
    ' rotation is exactly 180 deg, so the exit heading is the true reversal
    vv = a2.spd0 * (1.0 - a2.dip * Sin(3.1415926535897932384 * es))
    f.vx = vv * (a2.ux * cs - a2.uy * sn)
    f.vy = vv * (a2.ux * sn + a2.uy * cs)

    ' At the midpoint of the turn2 arc (head-on pose, t >= dur * 0.5), seamlessly switch depth layers
    if f.weaveTo <> invalid and f.weaveTo >= 0 and a2.t >= a2.dur * 0.5 then
        targetBucket = f.weaveTo
        oldBucket = f.bucket
        bk = invalid
        if ctx.buckets <> invalid and targetBucket < ctx.buckets.count() then
            bk = ctx.buckets[targetBucket]
        end if
        bkArt = targetBucketArt(f, targetBucket)
        if bk <> invalid and bkArt <> invalid then
            f.bucket = targetBucket
            f.z = bk.z
            f.sprite.SetZ(f.z)
            f.w = bkArt.w
            f.h = bkArt.h
            f.spdMul = bk.speed
            oldSpeed = 1.0
            if ctx.buckets <> invalid and oldBucket < ctx.buckets.count() then
                oldSpeed = ctx.buckets[oldBucket].speed
            end if
            if oldSpeed > 0.0 then
                f.cruise = f.cruise * (bk.speed / oldSpeed)
                f.speed = f.cruise
            end if
            sc = ctx.scale
            if sc <= 0.0 then sc = 1.0
            f.animK = 1.0 / (55.0 * sc * bk.speed)
            f.baseAnimK = f.animK
            f.schoolKey = f.artKey + "|" + stri(targetBucket).trim()
            ' FISH-MOVE-08 / FISH-MOVE-04: sync depth band + live mid_reef occlusion ceiling on weave
            yMin = ctx.H * 0.06
            if targetBucket = 2 then
                farCap = farReefCapY(ctx, f.h)
                if farCap = invalid then farCap = ctx.H * 0.62 - f.h
                if f.bandB > farCap then
                    f.bandB = farCap
                    if f.bandB < f.bandT + 10.0 then f.bandT = f.bandB - 10.0
                    if f.bandT < yMin then f.bandT = yMin
                end if
                if f.ty > f.bandB then f.ty = f.bandB
                if f.y > farCap then
                    f.y = farCap
                    if f.vy > 0.0 then f.vy = 0.0
                end if
                f.yBot = farCap + f.h
            else if oldBucket = 2 and f.art <> invalid and f.art.cat <> invalid then
                cat = f.art.cat
                f.bandT = ctx.H * cat.band[0]
                f.bandB = ctx.H * cat.band[1] - f.h
                bot = 0.70
                if cat.DoesExist("bottom") then bot = 0.84
                yMax = ctx.H * bot - f.h
                if yMax < yMin then yMax = yMin
                if f.bandT < yMin then f.bandT = yMin
                if f.bandB > yMax then f.bandB = yMax
                if f.bandB < f.bandT + 10.0 then f.bandB = f.bandT + 10.0
                f.yBot = yMax + f.h
            end if
            ' Track completed weaves on context for diagnostics telemetry
            if ctx.weaves = invalid then
                ctx.weaves = 1
            else
                ctx.weaves = ctx.weaves + 1
            end if
            ' Swap the active turn2 art table to the destination bucket scale &
            ' depth tint right at the head-on midpoint (zero balloon pop).
            ta2New = turn2ArtFor(ctx, f.artKey, targetBucket)
            if ta2New <> invalid then
                a2.art = ta2New
                a2.dkey = -1
            end if
            ' Clear scratch pitch bitmaps so there are zero stale bitmaps
            f.pitchBmA = invalid
            f.pitchBmB = invalid
            f.pitchRegA = invalid
            f.pitchRegB = invalid
            f.pitchFlip = 0
            f.pitch = invalid
            f.pitchState = 0
            if not releaseMode() then print "[turn2] "; f.artKey; " id"; f.id; " reef weave b"; oldBucket; " -> b"; targetBucket; " z="; f.z
        end if
        f.weaveTo = -1
    end if

    ' done is honored by the draw block, after the final cell is painted
    if e >= 1.0 then a2.done = true
end sub


' Subtle 2-rung climb/dive pitch rotation during non-turning cruise (2.5D pitch),
' 15 deg nose-down tilt during reef grazing, and 8 deg nose-up cleaner soliciting.
' Called ONLY from main.brs normal-cruise branch AFTER f.animPh advances, so it
' never fights turn2/turnT/pyaw or gets overwritten by level-cruise SetRegion.
' Double-buffered scratch bitmaps + Finish() + private src region copy avoid all
' Roku GPU tearing/flicker and shared-region mutation.
' Returns true when pitch owns f.sprite this frame, false for level cruise.
function updatePitchPose(ctx as object, f as object, spd as float, tnow as float, fi as integer) as boolean
    if f = invalid or f.sprite = invalid or (ctx = invalid and tnow < -1.0e9) then return false

    ' Smooth vertical velocity to eliminate single-frame pitch jitter
    if f.smoothVy = invalid then
        f.smoothVy = f.vy
    else
        f.smoothVy = 0.75 * f.smoothVy + 0.25 * f.vy
    end if

    ' Never engage during turn, turn2, pyaw, bank, or when resting
    if f.turn2 <> invalid or (f.turnT <> invalid and f.turnT > 0) or f.pyaw <> invalid or f.bank <> invalid or f.resting then
        if f.pitch <> invalid then
            f.pitch = invalid
            f.frame = -99
        end if
        f.pitchState = 0
        return false
    end if

    isGrazing = false
    if f.task <> invalid and f.task.kind = "graze" and f.task.phase = 1 then
        isGrazing = true
    else if f.grazeT <> invalid and f.grazeT > 0 then
        f.grazeT = 0.0
    end if

    isCleaning = false
    if f.task <> invalid and f.task.kind = "clean" and f.task.phase = 1 then isCleaning = true

    p = f.pitch
    if isCleaning then
        ' Cleaner-station soliciting posture: 8 deg nose-up relative to f.face
        if p = invalid then
            f.pitch = { dir: -1, deg: 8.0, rung: 8.0, lastFi: -1, lastFace: 0, lastRung: 0.0, lastDir: 0, grazing: false, cleaning: true }
            p = f.pitch
        else
            p.dir = -1
            p.deg = 8.0
            p.rung = 8.0
            p.cleaning = true
            p.grazing = false
        end if
    else if isGrazing then
        ' Grazing nose-down tilt: 15 deg nose-down relative to f.face
        if p = invalid then
            f.pitch = { dir: 1, deg: 15.0, rung: 15.0, lastFi: -1, lastFace: 0, lastRung: 0.0, lastDir: 0, grazing: true, cleaning: false }
            p = f.pitch
        else
            p.dir = 1
            p.deg = 15.0
            p.rung = 15.0
            p.grazing = true
            p.cleaning = false
        end if
    else
        if p <> invalid and (p.grazing = true or p.cleaning = true) then
            ' Release special task posture cleanly back to level cruise
            f.pitch = invalid
            f.pitchState = 0
            f.frame = -99
            p = invalid
        end if

        a = Abs(f.smoothVy)
        b = f.vx * f.face
        if b < 0.5 then b = 0.5
        deg = Atn(a / b) * 57.29577951308232

        if p = invalid then
            ' Hysteresis: engage when Abs(deg) > 8.0 and fish has forward cruise speed
            if deg <= 8.0 then
                f.pitchState = 0
                return false
            end if
            if spd < f.cruise * 0.35 then
                f.pitchState = 0
                return false
            end if
            dir = 1
            if f.smoothVy < 0 then dir = -1
            rung = 8.0
            if deg > 16.5 then rung = 15.0
            f.pitch = { dir: dir, deg: deg, rung: rung, lastFi: -1, lastFace: 0, lastRung: 0.0, lastDir: 0, grazing: false, cleaning: false }
            p = f.pitch
        else
            ' Hysteresis: release when Abs(deg) < 6.0 or fish stops
            if deg < 6.0 or spd < f.cruise * 0.18 then
                f.pitch = invalid
                f.pitchState = 0
                f.frame = -99
                return false
            end if
            dir = 1
            if f.smoothVy < 0 then dir = -1
            p.dir = dir
            p.deg = deg
            ' 8<->15 deg hysteresis deadband (13.5..16.5 deg) prevents rung chatter
            rung = p.rung
            if rung < 12.0 then
                if deg > 16.5 then rung = 15.0
            else
                if deg < 13.5 then rung = 8.0
            end if
            p.rung = rung
            p.grazing = false
            p.cleaning = false
        end if
    end if

    ' Pitch is active: render 2-rung (+-8 or +-15 deg) rotated frame into inactive scratch roBitmap
    fk = (fi + 1) * f.face
    if f.frame = fk and fi = p.lastFi and f.face = p.lastFace and p.rung = p.lastRung and p.dir = p.lastDir and f.pitchRegA <> invalid then
        f.frame = fk
        f.pitchState = 1
        return true
    end if

    ' Ensure double-buffered scratch bitmaps are allocated with ~22% padding
    pw = int(f.w * 1.22)
    ph = int(f.h * 1.22)
    if f.pitchBmA = invalid or f.pitchBmA.GetWidth() <> pw or f.pitchBmA.GetHeight() <> ph then
        f.pitchBmA = CreateObject("roBitmap", { width: pw, height: ph, AlphaEnable: true })
        f.pitchBmB = CreateObject("roBitmap", { width: pw, height: ph, AlphaEnable: true })
        if f.pitchBmA = invalid or f.pitchBmB = invalid then
            f.pitchBmA = invalid
            f.pitchBmB = invalid
            f.pitch = invalid
            f.pitchState = 0
            return false
        end if
        f.pitchRegA = CreateObject("roRegion", f.pitchBmA, 0, 0, pw, ph)
        f.pitchRegB = CreateObject("roRegion", f.pitchBmB, 0, 0, pw, ph)
        ox = int((pw - f.w) / 2)
        oy = int((ph - f.h) / 2)
        ' Negative pre-translation centers the larger padded bitmap over (f.x, f.y)
        f.pitchRegA.SetPreTranslation(-ox, -oy)
        f.pitchRegB.SetPreTranslation(-ox, -oy)
        f.pitchFlip = 0
    end if

    bkArt = targetBucketArt(f, f.bucket)
    if bkArt = invalid then
        f.pitchState = 0
        return false
    end if
    srcReg = invalid
    if f.face = 1 then
        if bkArt.right <> invalid and fi >= 0 and fi < bkArt.right.count() then
            srcReg = bkArt.right[fi]
        end if
    else
        if bkArt.left <> invalid and fi >= 0 and fi < bkArt.left.count() then
            srcReg = bkArt.left[fi]
        end if
    end if
    if srcReg = invalid then
        f.pitchState = 0
        return false
    end if

    ' Use a private region copy so shared bkArt regions are NEVER mutated
    tmpReg = CreateObject("roRegion", srcReg.GetBitmap(), srcReg.GetX(), srcReg.GetY(), srcReg.GetWidth(), srcReg.GetHeight())
    if tmpReg = invalid then
        f.pitchState = 0
        return false
    end if
    ' FISH-MOVE-07: a fresh roRegion defaults to ScaleMode 0 (nearest-neighbour
    ' point sampling), which stair-steps ~100 px sprites rotated at 8/15 deg.
    ' Bilinear on the PRIVATE copy only; dstBm is cleared fully transparent
    ' (&H00000000) each bake, so filtered edges blend to alpha 0, no dark fringe.
    tmpReg.SetScaleMode(1)
    tmpReg.SetPreTranslation(-int(f.w / 2), -int(f.h / 2))

    ' Draw into the INACTIVE scratch buffer, Finish() GPU raster, then swap sprite
    if f.pitchFlip = 0 then
        dstBm = f.pitchBmA
        dstReg = f.pitchRegA
        f.pitchFlip = 1
    else
        dstBm = f.pitchBmB
        dstReg = f.pitchRegB
        f.pitchFlip = 0
    end if

    ' Roku ifDraw2D.DrawRotatedObject rotates COUNTER-CLOCKWISE for positive theta:
    ' p.dir = -1 (nose-up: climb/clean) -> +rung when facing right (f.face=1), -rung when facing left (-1)
    ' p.dir = +1 (nose-down: dive/graze) -> -rung when facing right (f.face=1), +rung when facing left (-1)
    pitchDeg = -p.dir * f.face * p.rung
    dstBm.Clear(&H00000000)
    dstBm.DrawRotatedObject(int(pw / 2), int(ph / 2), pitchDeg, tmpReg)
    dstBm.Finish()

    f.sprite.SetRegion(dstReg)
    f.frame = fk
    p.lastFi = fi
    p.lastFace = f.face
    p.lastRung = p.rung
    p.lastDir = p.dir
    f.pitchState = 1
    return true
end function


' Speed-synced tail-beat cadence modulation:
' 1. Dash-burst cadence boost: smoothly boosts tail-beat rate up to 1.65x when f.dashT > 0
' 2. Hover/graze/rest cadence relaxation: smoothly relaxes tail-beat rate down to a 0.55x floor
sub updateTailCadence(ctx as object, f as object, spd as float)
    if f = invalid or (ctx = invalid and spd < -1.0e9) then return

    ' Cache baseline animK from bucket/scale
    if f.baseAnimK = invalid then
        f.baseAnimK = f.animK
    end if
    baseK = f.baseAnimK
    if baseK = invalid or baseK <= 0.0 then return

    effort = 1.0

    ' 1. Dash-burst cadence boost: when f.dashT > 0, blend smoothly up to 1.65x
    if f.dashT <> invalid and f.dashT > 0.0 then
        maxT = 1.0
        if f.aggr <> invalid and f.aggr > 0.0 then maxT = 1.0 + f.aggr * 1.0
        dashK = f.dashT / maxT
        if dashK > 1.0 then dashK = 1.0
        if dashK < 0.0 then dashK = 0.0
        effort = 1.0 + 0.65 * dashK
    end if

    ' Startle sprint cadence boost: when f.fear > 0.35, blend smoothly up to 1.55x
    if f.fear <> invalid and f.fear > 0.35 then
        fearK = (f.fear - 0.35) / 0.65
        if fearK > 1.0 then fearK = 1.0
        if fearK < 0.0 then fearK = 0.0
        fearEffort = 1.0 + 0.55 * fearK
        if fearEffort > effort then effort = fearEffort
    end if

    if effort <= 1.0 then
        ' 2. Hover/graze/clean/rest cadence relaxation: smoothly relax down to 0.55x floor
        isGrazing = false
        if f.task <> invalid and f.task.kind = "graze" and f.task.phase = 1 then
            isGrazing = true
        else if f.grazeT <> invalid and f.grazeT > 0 then
            f.grazeT = 0.0
        end if
        isCleaning = false
        if f.task <> invalid and f.task.kind = "clean" and f.task.phase = 1 then
            isCleaning = true
        else if f.cleanT <> invalid and f.cleanT > 0 then
            f.cleanT = 0.0
        end if
        isResting = (f.resting = true)
        isSlow = false
        if f.cruise <> invalid and f.cruise > 0.0 then
            if spd < f.cruise * 0.35 then isSlow = true
        end if

        if isGrazing or isCleaning or isResting then
            effort = 0.55
        else if f.glideT <> invalid and f.glideT > 0.0 then
            glideK = f.glideT / 1.1
            if glideK > 1.0 then glideK = 1.0
            if glideK < 0.0 then glideK = 0.0
            effort = 1.0 - 0.18 * glideK
        else if isSlow then
            slowThreshold = f.cruise * 0.35
            slowK = spd / slowThreshold
            if slowK < 0.0 then slowK = 0.0
            if slowK > 1.0 then slowK = 1.0
            effort = 0.55 + 0.45 * slowK
        end if
    end if

    ' Modulate f.animK so that in main.brs: (0.6 + spd * f.animK) == (0.6 + spd * baseK) * effort
    effSpd = spd
    if effSpd < 1.0 then effSpd = 1.0
    modK = baseK * effort + 0.6 * (effort - 1.0) / effSpd
    ' Safety clamp: ensure (0.6 + spd * modK) >= 0.15 so tail beats never freeze or reverse
    minK = -0.45 / effSpd
    if modK < minK then modK = minK
    f.animK = modK
end sub


' Partial-yaw pose selection (FISH-MOVE-02 clause 4). A NEAR fish whose
' velocity heads sharply off its displayed facing shows the turn2 cell that
' the heading angle maps to - the SAME achieved-angle law the reversal arc
' draws from - instead of swimming diagonally broadside. Quantized with
' hysteresis (enter 18 / exit 8 deg, reselect only past half-step + 5 deg,
' and a speed gate both ways) so hovering fish do not chatter between cells.
' Pure pose layer: no velocity override, no new art (lazy turn2 sheets), and
' the flip/arc/flash paths release the pose and take over as usual.
' FISH-MOVE-07 clause 2: Abs(f.vy) ALONE never latches the pose. Pure vertical
' climb/dive is owned by updatePitchPose (tilted swim frames, live tail-beat);
' the yaw cells fire only during a genuine heading/turn transition - a
' coordinated school turn already counting down (a pending flip). The 18/8 deg
' hysteresis and speed gates are unchanged for those transitions.
sub pyawPose(ctx as object, f as object, spd as float, tnow as float)
    updateTailCadence(ctx, f, spd)
    if f.bucket <> 0 then
        if f.pyaw <> invalid then f.pyaw = invalid
        return
    end if
    if f.turn2 <> invalid then return     ' the arc owns the pose (and velocity)
    if f.bank <> invalid then return      ' FM02-RT2: the bank owns the pose
    a = Abs(f.vy)
    b = f.vx * f.face
    if b < 0.5 then b = 0.5
    deg = Atn(a / b) * 57.29577951308232
    ' FISH-MOVE-07: the ONLY non-vertical off-axis evidence in this velocity
    ' model is an in-flight heading transition; a school-turn countdown is it.
    headingTurn = (f.schoolTurnT <> invalid and f.schoolTurnT > 0.0)
    p = f.pyaw
    if p = invalid then
        if deg < 18.0 then return
        if not headingTurn then return       ' climb/dive: updatePitchPose owns it
        if spd < f.cruise * 0.35 then return
        if f.resting then return
        ta2 = turn2ArtFor(ctx, f.artKey)
        if ta2 = invalid then return
        if f.pitch <> invalid then
            f.pitch = invalid
            f.pitchState = 0
        end if
        f.pyaw = { cell: 0, dkey: -1, art: ta2, deg: deg, hold: 0.0, cap: turnCapCell(ctx, f.artKey) }
        p = f.pyaw
        if not releaseMode() then print "[pyaw] "; f.artKey; " id"; f.id; " eng t="; tnow; " deg="; Int(deg); " spd="; Int(spd)
    else if deg < 8.0 or spd < f.cruise * 0.18 or f.resting then
        rs = "d"
        if f.resting then
            rs = "r"
        else if spd < f.cruise * 0.18 then
            rs = "s"
        end if
        f.pyaw = invalid
        f.frame = -99
        if not releaseMode() then print "[pyaw] "; f.artKey; " id"; f.id; " rel t="; tnow; " deg="; Int(deg); " why="; rs
        return
    else if not headingTurn then
        ' the heading transition is over (or the pose predates the countdown):
        ' hand the frame back so a climbing fish tilts instead of yawing sideways
        f.pyaw = invalid
        f.frame = -99
        if not releaseMode() then print "[pyaw] "; f.artKey; " id"; f.id; " rel t="; tnow; " deg="; Int(deg); " why=h"
        return
    end if
    p.deg = deg
    c = Int(deg / 22.5 + 0.5)
    if c > 4 then c = 4
    ' FA07-R3 candidate: a capped species may never PARK on a fused-nose cell
    ' (no-op at cap 4; the hysteresis below then only rings within allowed cells)
    if c > p.cap then c = p.cap
    ' hysteresis is BOTH spatial (half-step + 5 deg band) and temporal: a cell
    ' holds for 0.2 s so a tightly schooling fish cannot pop between yaw poses
    ' frame to frame (the clause-4 chatter law, per-fish measured).
    if c <> p.cell and Abs(deg - p.cell * 22.5) > 16.25 and tnow >= p.hold then
        p.cell = c
        p.hold = tnow + 0.2
        if ctx.yawCap.cellLog and not releaseMode() then print "[yawcap] pyaw "; f.artKey; " id"; f.id; " cell="; c; " yaw="; c * 22.5; " cap="; p.cap; " deg="; Int(deg)
        if not releaseMode() then print "[pyaw] "; f.artKey; " id"; f.id; " chg t="; tnow; " deg="; Int(deg); " cell="; c
    end if
end sub

' FM02-RT2 (R1/R3/R5): the bank pose. A near-bucket fish that is HEADING
' sharply off its facing DURING a heading transition shows one of two
' bank cells, chosen by the SIGN of its smoothed vertical velocity
' (updatePitchPose's own smoother). Engaging releases pyaw AND pitch (R1:
' the bank owns the pose); every release hands the frame back (-99) so the
' swim cycle repaints on the next frame. Hysteresis per R3: 40 deg in /
' 20 deg out, plus a 0.2 s dwell on cell changes so a tight inversion
' cannot pop between cells, and a 0.45 s post-release cooldown so a brief
' heading-turn flicker cannot bounce rel -> eng 25 ms apart.
sub bankPose(ctx as object, f as object, spd as float, tnow as float)
    if f.bucket <> 0 then
        if f.bank <> invalid then
            f.bank = invalid
            f.bankRelT = tnow + 0.45
        end if
        return
    end if
    if f.turn2 <> invalid then return     ' the arc owns the pose (and velocity)
    a = Abs(f.vy)
    b = f.vx * f.face
    if b < 0.5 then b = 0.5
    deg = Atn(a / b) * 57.29577951308232

    ' Track real heading angular rate (deg/s) so sharp curved turns, flee veers,
    ' dash pursuits, and plankton/hide snaps bank naturally while steady climbs
    ' and dives (dHdg == 0) stay 100% owned by updatePitchPose.
    hdg = 0.0
    if spd > 1.0 then
        if f.vx > 0.001 then
            hdg = Atn(f.vy / f.vx)
        else if f.vx < -0.001 then
            if f.vy >= 0.0 then
                hdg = Atn(f.vy / f.vx) + 3.14159265
            else
                hdg = Atn(f.vy / f.vx) - 3.14159265
            end if
        else
            if f.vy >= 0.0 then hdg = 1.5707963 else hdg = -1.5707963
        end if
    end if
    if f.bankCurveT = invalid then f.bankCurveT = 0.0
    if f.prevHdg <> invalid and f.prevHdgT <> invalid then
        dtH = tnow - f.prevHdgT
        if dtH > 0.005 and dtH < 0.25 then
            dH = hdg - f.prevHdg
            while dH > 3.14159265
                dH = dH - 6.2831853
            end while
            while dH < -3.14159265
                dH = dH + 6.2831853
            end while
            turnRateDeg = Abs(dH) * 57.2957795 / dtH
            if turnRateDeg >= 45.0 then
                f.bankCurveT = 0.35
            else
                f.bankCurveT = f.bankCurveT - dtH
                if f.bankCurveT < 0.0 then f.bankCurveT = 0.0
            end if
        else if dtH >= 0.25 then
            f.bankCurveT = 0.0
        end if
    end if
    f.prevHdg = hdg
    f.prevHdgT = tnow

    fleeVeer = (f.fear <> invalid and f.fear > 0.15)
    dashVeer = (f.dashT <> invalid and f.dashT > 0.0)
    taskVeer = false
    if f.task <> invalid then
        tk = f.task.kind
        if tk = "pick" or (tk = "hide" and f.task.phase = 0) or (tk = "guard" and f.task.chase <> invalid) then taskVeer = true
    end if
    headingTurn = (f.schoolTurnT <> invalid and f.schoolTurnT > 0.0) or (f.bankCurveT > 0.0) or fleeVeer or dashVeer or taskVeer
    k = f.bank
    if k = invalid then
        if f.bankRelT <> invalid and tnow < f.bankRelT then return
        if deg < 40.0 then return
        if not headingTurn then return
        if spd < f.cruise * 0.35 then return
        if f.resting then return
        bk = bankArtFor(ctx, f.artKey)
        if bk = invalid then return
        ' R1: the bank takes the pose over from pyaw AND pitch
        if f.pyaw <> invalid then f.pyaw = invalid
        if f.pitch <> invalid then
            f.pitch = invalid
            f.pitchState = 0
        end if
        bc = 0
        if f.smoothVy <> invalid and f.smoothVy < 0.0 then bc = 1
        f.bank = { cell: bc, dkey: -1, art: bk, deg: deg, hold: tnow + 0.2 }
        k = f.bank
        if not releaseMode() then print "[bank] "; f.artKey; " id"; f.id; " eng t="; tnow; " deg="; Int(deg); " cell="; bc; " spd="; Int(spd)
    else if deg < 20.0 or spd < f.cruise * 0.18 or f.resting then
        rs = "d"
        if f.resting then
            rs = "r"
        else if spd < f.cruise * 0.18 then
            rs = "s"
        end if
        f.bank = invalid
        f.bankRelT = tnow + 0.45
        f.frame = -99
        if not releaseMode() then print "[bank] "; f.artKey; " id"; f.id; " rel t="; tnow; " deg="; Int(deg); " why="; rs
        return
    else if not headingTurn then
        ' the heading transition is over: hand the frame back so a climbing
        ' fish tilts (pitch) instead of banking sideways
        f.bank = invalid
        f.bankRelT = tnow + 0.45
        f.frame = -99
        if not releaseMode() then print "[bank] "; f.artKey; " id"; f.id; " rel t="; tnow; " deg="; Int(deg); " why=h"
        return
    end if
    k.deg = deg
    ' R5: cell by SIGN of the smoothed vy - the climb-sign bank pose
    ' (vy < 0, screen y down) is cell 1, the dive-sign bank pose cell 0.
    ' Dwell (R3): an inversion holds the old cell for 0.2 s so a tightly
    ' schooling fish cannot pop between bank cells.
    bc = 0
    if f.smoothVy <> invalid and f.smoothVy < 0.0 then bc = 1
    if bc <> k.cell and tnow >= k.hold then
        k.cell = bc
        k.hold = tnow + 0.2
        if not releaseMode() then print "[bank] "; f.artKey; " id"; f.id; " chg t="; tnow; " deg="; Int(deg); " cell="; bc
    end if
end sub


' Resident cleaner behavior tuning (v0.25.20 candidate). The wrasse is not a
' pet on a pedestal: after an idle interval on the plate it takes a stroll
' over the reef (a few hovering stops with a figure-eight dance), then comes
' home. Clients are only ever picked while it is at the station, so a client
' always finds its cleaner on the plate (taskSteer's "clean" targets the fixed
' station). All times in seconds. A sim variant may patch these numbers
' exactly like mk*.sh patches dayCycleDebug(); production uses these.
' Excursion tuning table. Built ONCE at init into ctx.cleanerTn (see
' initFeeding): the update loops only ever read the cached reference, so a
' 60 fps frame allocates no AA here. Do not call this from update code.
function cleanerTuning() as object
    return {
        idleMin: 26.0, idleRand: 42.0,    ' station time before an excursion
        legsMin: 2, legsMax: 4,           ' reef stops per excursion
        figMin: 3.2, figRand: 3.6,        ' dance time at each stop
        legMaxT: 9.0,                     ' transit timeout per leg (arrive-or-go)
        roamChance: 0.55, roamTry: 16.0,  ' roaming second cleaner: enter odds
        roamGapMin: 70.0, roamGapRand: 120.0 ' ... and the gap between visits
    }
end function


' Hover points in front of the mid reef (720p design coords): above the
' coral/limu surfaces listed in grazeSpots(), well inside the tank so no leg
' of the trip reads as wall-pacing.
function cleanerWaypoints() as object
    ' REEF-05 item 6: derived from the shipped layers (source/reef_anchors.brs,
    ' regenerated by tools/fish-render/scenery/reef_anchors.py --write).
    return reefAnchorCleaner()
end function


' DEBUG override (default off, same convention as dayCycleDebug): telemetry
' prints one [cleandbg] state line every 0.5 s for the behavior test rig.
function cleanerDebug() as object
    return { telemetry: false }
end function


' Reef / limu surfaces herbivores can graze (720p, from the mid_reef alpha:
' exposed tops, not covered by the foreground or the sea grass).
function grazeSpots() as object
    ' REEF-05 item 6: derived from the shipped layers (source/reef_anchors.brs).
    ' "side" spots are open vertical rock faces with open water on the approach
    ' side; "top" spots sit on the measured surface. Regenerate after any layer
    ' change: tools/fish-render/scenery/reef_anchors.py --write
    return reefAnchorGraze()
end function


sub initFeeding(ctx as object)
    sc = ctx.scale
    ctx.cleaner = invalid
    ctx.spots = grazeSpots()
    for each s in ctx.spots
        s.x = s.x * sc
        s.y = s.y * sc
    end for
    ctx.food = []
    ctx.puffs = []
    ctx.foodT = 30.0 + Rnd(0) * 30.0
    ctx.cleans = 0
    ctx.grazes = 0
    ctx.picks = 0
    ctx.foodClouds = 0
    ctx.excursions = 0
    ctx.roamVisits = 0
    ctx.roamExits = 0
    ' one shared, read-only excursion tuning table (never rebuilt per frame)
    ctx.cleanerTn = cleanerTuning()
    ctx.cdbg = cleanerDebug().telemetry
    ' tiny particle looks: food specks (pale tan) and sand puff (sandy white)
    fsz = int(5 * sc)
    if fsz < 4 then fsz = 4
    fb = makeGlowBitmap(fsz, fsz, &HE8D6B0FF, 210, 3, 0.2, false)
    ctx.foodReg = CreateObject("roRegion", fb, 0, 0, fsz, fsz)
    psz = int(12 * sc)
    pb = makeGlowBitmap(psz, psz, &HEFE8D8FF, 150, 5, 0.0, true)
    ctx.puffReg = CreateObject("roRegion", pb, 0, 0, psz, psz)
    ctx.feedBytes = bitmapBytes(fb) + bitmapBytes(pb)
    nf = fishFrames()
    cPathR = libResolveArtPath("images/fish/cleaner_wrasse_r.png")
    rawR = invalid
    if cPathR <> "" then rawR = CreateObject("roBitmap", cPathR)
    rawL = invalid
    if rawR <> invalid then
        if mirrorMode() = "load" then
            rawL = mirrorSheet(rawR, nf)
        else
            cPathL = libResolveArtPath("images/fish/cleaner_wrasse_l.png")
            if cPathL <> "" then rawL = CreateObject("roBitmap", cPathL)
            if rawL = invalid then rawL = mirrorSheet(rawR, nf)
        end if
    end if
    if rawR = invalid or rawL = invalid then
        print "[aquarium] cleaner: art missing, no cleaning station"
        return
    end if
    st = stationSpot()
    rawFw = int(rawR.GetWidth() / nf)
    rawFh = rawR.GetHeight()
    cFw = int(rawFw * 0.72 + 0.5)
    cFh = int(rawFh * 0.72 + 0.5)
    c = {
        rawR: rawR, rawL: rawL, nf: nf, rawFw: rawFw, rawFh: rawFh, fw: cFw, fh: cFh,
        right: [], left: [], light: -1, warm: false, bytes: 0,
        hx: st.x * sc, hy: st.y * sc, top: st.top * sc,
        x: st.x * sc, y: st.y * sc, vx: 0.0, vy: 0.0, face: 1, flipT: 0.0, animPh: 0.0, frame: -99,
        turnT: 0.0, turnDur: 0.34, turnOldFace: 1, turnDkey: -1, turnArt: invalid,
        tx: st.x * sc, ty: st.y * sc, pickT: 0.0, front: true, t: Rnd(0) * 10.0,
        client: invalid, cd: 12.0 + Rnd(0) * 10.0, cleanT: 0.0, sleeping: false, z: 19, sprite: invalid,
        ' excursion state (v0.25.20): station | out | back, see updateCleaner
        mode: "station", st: "leg", wpI: -1, wp: invalid, legs: 0, wpT: 0.0, legT: 0.0,
        excT: 0.0, eT: 0.0, wpList: [], dbgT: 0.0, dbg: 0.0
    }
    for each w in cleanerWaypoints()
        c.wpList.push({ x: w.x * sc, y: w.y * sc })
    end for
    c.eT = 14.0 + Rnd(0) * 30.0   ' first stroll sooner than a steady-state one
    ctx.cleaner = c
    cleanerSkin(ctx)
    c.sprite = ctx.compositor.NewSprite(int(c.x), int(c.y), c.right[0], c.z)
    initRoam(ctx)
    print "[aquarium] cleaner: station at"; int(c.hx); ","; int(c.hy); " cleanerKiB="; int(c.bytes / 1024)
end sub


' 0 none, 1 grazer (diet "herbivore..."), 2 plankton picker ("planktivore")
function feedKind(cat as object) as integer
    if Left(cat.diet, 9) = "herbivore" then return 1
    if Left(cat.diet, 11) = "planktivore" then return 2
    return 0
end function


' Per-fish feeding decisions (called once per fish per frame from the main
' loop, before steering). Cheap: random gates first, searches only on a hit.
sub feedingThink(ctx as object, f as object, dt as float)
    if f.cleanCD > 0 then f.cleanCD = f.cleanCD - dt
    if f.grazeCD > 0 then f.grazeCD = f.grazeCD - dt
    if f.pickCD > 0 then f.pickCD = f.pickCD - dt
    if f.task <> invalid then
        f.task.t = f.task.t + dt
        k = f.task.kind
        if f.leaving or (f.fear > 0.3 and not f.calm and k <> "hide" and k <> "guard") then endTask(ctx, f)
        return
    end if
    if f.terr > 0 and not f.leaving and f.seen and f.bucket <= 1 and f.fear < 0.1 and f.dashT <= 0 and ctx.lightBucket < 2 then
        territoryThink(ctx, f, dt)
        if f.task <> invalid then return
    end if
    if f.feed = 0 or f.leaving or not f.seen or f.fear > 0.05 or f.bucket = 2 or ctx.lightBucket = 2 then return
    sc = ctx.scale
    if f.feed = 1 then
        if f.grazeCD <= 0 and Rnd(0) < dt * 0.05 then
            best = invalid
            bd = 420.0 * sc
            mx = f.cx + f.face * f.w * 0.45
            for each s in ctx.spots
                dx = s.x - mx
                if not s.busy and dx * f.face > 30 * sc and Abs(dx) < bd and (s.face = 0 or s.face = f.face) then
                    bd = Abs(dx)
                    best = s
                end if
            end for
            if best <> invalid then
                best.busy = true
                f.task = { kind: "graze", phase: 0, t: 0.0, spot: best, pecks: 0.0 }
                print "[aquarium] feeding: "; f.art.cat.name; " dips to graze at"; int(best.x)
            else
                f.grazeCD = 4.0
            end if
        end if
    else if f.feed = 2 then
        if f.pickCD <= 0 and Rnd(0) < dt * 0.25 then
            ' nearest food speck, else a marine-snow particle just ahead
            mx = f.cx + f.face * f.w * 0.45
            tgt = invalid
            bd2 = (220 * sc) * (220 * sc)
            for each fd in ctx.food
                dx = fd.x - mx
                dy = fd.y - f.cy
                d2 = dx * dx + dy * dy
                if d2 < bd2 then
                    bd2 = d2
                    tgt = fd
                end if
            end for
            isFood = tgt <> invalid
            if not isFood then
                bd2 = (90 * sc) * (90 * sc)
                for each p in ctx.plankton
                    dx = p.x - mx
                    if dx * f.face > 0 then
                        dy = p.baseY - f.cy
                        d2 = dx * dx + dy * dy
                        if d2 < bd2 then
                            bd2 = d2
                            tgt = p
                        end if
                    end if
                end for
            end if
            if tgt <> invalid then
                f.task = { kind: "pick", t: 0.0, tgt: tgt, food: isFood }
            else
                f.pickCD = 1.0 + Rnd(0) * 2.0
            end if
        end if
    end if
end sub


' Steering override for a fish with a task. Sets f.ttx/f.tty (target
' velocity) and f.tkr (relaxation rate). Returns false if no task.
function taskSteer(ctx as object, f as object, dt as float) as boolean
    t = f.task
    if t = invalid then return false
    sc = ctx.scale
    if t.kind = "guard" then
        guardSteer(ctx, f, t, dt)
        return true
    else if t.kind = "hide" then
        hideSteer(ctx, f, t, dt)
        return true
    end if
    if t.kind = "clean" then
        c = ctx.cleaner
        px = c.hx - f.w * 0.5 + f.face * f.w * 0.06
        py = c.top - f.h * 0.98
        dx = px - f.x
        dy = py - f.y
        if t.phase = 0 then
            d = Sqr(dx * dx + dy * dy) + 1.0
            sp = f.cruise * 0.9
            if d < 80 * sc then sp = sp * (0.25 + 0.75 * d / (80 * sc))
            f.ttx = dx / d * sp
            f.tty = dy / d * sp
            f.tkr = 1.6
            if d < 10 * sc then
                t.phase = 1
                t.t = 0.0
                f.cleanT = t.dur
                f.calm = true
                f.fear = 0.0
                if not releaseMode() then print "[aquarium] cleaning: "; f.art.cat.name; " at the station"
            else if t.t > 16.0 then
                f.cleanT = 0.0
                if f.pitch <> invalid then
                    f.pitch = invalid
                    f.pitchState = 0
                    f.frame = -99
                end if
                endTask(ctx, f)
            end if
        else
            ' hover, nose a touch down, holding station (fins flick: the swim
            ' cycle runs slowly at low speed)
            f.cleanT = t.dur - t.t
            if f.cleanT < 0.0 then f.cleanT = 0.0
            f.ttx = dx * 1.2
            f.tty = dy * 1.2 + Sin(t.t * 1.3) * 3 * sc
            f.tkr = 2.0
            if t.t > t.dur then
                f.cleanT = 0.0
                if f.pitch <> invalid then
                    f.pitch = invalid
                    f.pitchState = 0
                    f.frame = -99
                end if
                ctx.cleans = ctx.cleans + 1
                endTask(ctx, f)
            end if
        end if
        return true
    else if t.kind = "graze" then
        s = t.spot
        ' mouth (front of the head, mid height) onto the spot
        if f.face = 1 then
            px = s.x - f.w * 0.93
        else
            px = s.x - f.w * 0.07
        end if
        if s.mode = 1 then
            py = s.y - f.h * 0.52
        else
            ' from above: hover with the mouth a little over the surface
            py = s.y - f.h * 0.68
        end if
        dx = px - f.x
        dy = py - f.y
        if t.phase = 0 then
            d = Sqr(dx * dx + dy * dy) + 1.0
            sp = f.cruise * 0.85
            if d < 70 * sc then sp = sp * (0.2 + 0.8 * d / (70 * sc))
            f.ttx = dx / d * sp
            f.tty = dy / d * sp
            f.tkr = 1.5
            if d < 8 * sc then
                t.phase = 1
                t.t = 0.0
                t.dur = 2.4 + Rnd(0) * 2.2
                f.grazeT = t.dur
            else if t.t > 14.0 then
                f.grazeT = 0.0
                endTask(ctx, f)
            end if
        else
            f.grazeT = t.dur - t.t
            ' peck: a quick nose-first dip (forward + down, a tail flick from the
            ' burst of speed), then ease back; the dip is what reads as a tilt
            ph = t.t * 1.15
            ph = ph - int(ph)
            k = 0.0
            if ph < 0.28 then k = Sin(ph / 0.28 * 3.14159)
            if s.mode = 1 then
                f.ttx = dx * 2.5 + f.face * k * 34 * sc
                f.tty = dy * 2.5 + k * 14 * sc
            else
                f.ttx = dx * 2.5 + f.face * k * 16 * sc
                f.tty = dy * 2.5 + k * f.h * 0.9
            end if
            f.tkr = 4.0
            if t.t > t.dur then
                ctx.grazes = ctx.grazes + 1
                f.grazeT = 0.0
                if f.art.cat.file = "parrotfish" then spawnPuff(ctx, s.x, s.y, f.sprite.GetZ() + 1)
                endTask(ctx, f)
            end if
        end if
        return true
    else if t.kind = "pick" then
        g = t.tgt
        if t.food then
            gx = g.x
            gy = g.y
            if g.sprite = invalid then
                endTask(ctx, f)
                return false
            end if
        else
            gx = g.x
            gy = g.baseY
        end if
        mx = f.x + f.w * 0.5 + f.face * f.w * 0.45
        my = f.y + f.h * 0.5
        dx = gx - mx
        dy = gy - my
        d = Sqr(dx * dx + dy * dy) + 1.0
        sp = f.cruise * 1.9
        f.ttx = dx / d * sp
        f.tty = dy / d * sp
        f.tkr = 4.0
        if d < 9 * sc then
            ctx.picks = ctx.picks + 1
            if t.food then
                g.sprite.Remove()
                g.sprite = invalid
            else
                ' the particle is eaten: it reappears high up somewhere else
                g.x = Rnd(ctx.W) * 1.0
                g.baseY = ctx.H * 0.03
            end if
            endTask(ctx, f)
        else if t.t > 1.4 then
            endTask(ctx, f)
        end if
        return true
    end if
    return false
end function


' The station picks a client now and then; the cleaner bobs or cleans.
sub updateCleaner(ctx as object, dt as float)
    c = ctx.cleaner
    if c = invalid then return
    sc = ctx.scale
    c.t = c.t + dt
    if c.turnT = invalid then c.turnT = 0.0
    wt = isWarmTwilight(ctx)
    if (c.light <> ctx.lightBucket or (c.DoesExist("warm") and c.warm <> wt)) and ctx.bgJob = invalid then cleanerSkin(ctx)
    night = ctx.lightBucket = 2
    if night and c.client <> invalid then
        if c.client.task <> invalid then endTask(ctx, c.client)
        c.client = invalid
    end if
    cl = c.client
    if cl <> invalid then
        if cl.sprite = invalid or cl.task = invalid then
            c.client = invalid
            cl = invalid
        end if
    end if
    if cl = invalid and not night then
        c.cd = c.cd - dt
        ' away on an excursion: hold the call near-ready but don't invite a
        ' client to an empty plate (it picks the moment the cleaner is home)
        if c.mode <> "station" and c.cd < -2.0 then c.cd = -2.0
        if c.cd <= 0 and c.mode = "station" then
            best = invalid
            bd = 520.0 * sc
            for each f in ctx.fish
                if f.size >= 2 and f.bucket <= 1 and f.task = invalid and f.seen and not f.leaving and f.fear < 0.1 and f.cleanCD <= 0 and f.dashT <= 0 then
                    dx = c.hx - f.cx
                    if Abs(dx) < bd and (dx * f.dir > 0 or Abs(dx) < 120 * sc) and Abs(c.hy - f.cy) < 260 * sc then
                        bd = Abs(dx)
                        best = f
                    end if
                end if
            end for
            if best <> invalid then
                best.task = { kind: "clean", phase: 0, t: 0.0, dur: 4.5 + Rnd(0) * 4.0 }
                c.client = best
                c.pickT = 0.0
                if not releaseMode() then print "[aquarium] cleaning: "; best.art.cat.name; " heads for the station"
            else
                c.cd = 3.0 + Rnd(0) * 3.0
            end if
        end if
    end if
    ' cleaner target
    working = false
    if cl <> invalid then
        if cl.task.phase = 1 then working = true
    end if
    ' ---- resident excursion state machine (v0.25.20) ----
    ' station (dance on the plate) -> out: N reef stops, each a curved transit
    ' plus a figure-eight hover -> back to the plate. Runs only while no client
    ' is engaged; night aborts it and the tuck target below steers home.
    tn = ctx.cleanerTn
    if night then
        if c.mode <> "station" then
            c.mode = "station"
            c.legs = 0
            c.wp = invalid
            c.eT = tn.idleMin + Rnd(0) * tn.idleRand
        end if
    else if cl = invalid and not working then
        if c.mode = "station" then
            c.eT = c.eT - dt
            ' picks only ever fire at the station, so leaving with the client
            ' call pending is safe: it fires the moment the wrasse is home
            if c.eT <= 0 then
                c.mode = "out"
                c.st = "leg"
                c.legs = tn.legsMin + int(Rnd(0) * (tn.legsMax - tn.legsMin + 1))
                c.wp = pickWp(c)
                c.legT = 0.0
                c.excT = 0.0
                ctx.excursions = ctx.excursions + 1
                print "[aquarium] cleaner: off station, reef walk ("; c.legs; " stops)"
            end if
        else if c.mode = "out" then
            c.excT = c.excT + dt
            if c.st = "fig" then
                c.wpT = c.wpT - dt
                ' figure-eight over the stop: a closed 2:1 Lissajous, reads as
                ' a display swim rather than a line paced back and forth
                q = c.t * 1.9
                c.tx = c.wp.x + Sin(q) * 26 * sc
                c.ty = c.wp.y + Sin(q * 2 + 1.5708) * 11 * sc
                if c.wpT <= 0 then
                    c.legs = c.legs - 1
                    if c.legs <= 0 then
                        c.mode = "back"
                        c.excT = 0.0
                    else
                        c.wp = pickWp(c)
                        c.st = "leg"
                        c.legT = 0.0
                    end if
                end if
            else
                ' transit: aim a hand-breadth past the stop with a slow lateral
                ' bob so the path arcs instead of ruling a straight line
                c.legT = c.legT + dt
                dx = c.wp.x - c.x
                dy = c.wp.y - c.y
                c.tx = c.wp.x - dy * 0.10 + Sin(c.t * 2.2) * 8 * sc
                c.ty = c.wp.y + 8 * sc + Sin(c.t * 1.3) * 10 * sc
                if dx * dx + dy * dy < (18 * sc) * (18 * sc) or c.legT > tn.legMaxT then
                    c.st = "fig"
                    c.wpT = tn.figMin + Rnd(0) * tn.figRand
                end if
            end if
        else
            ' back: head for the plate (gentle bob on the home target)
            c.excT = c.excT + dt
            dx = c.hx - c.fw * 0.5 - c.x
            dy = c.hy - c.fh * 0.5 - c.y
            c.tx = c.hx - c.fw * 0.5 + Sin(c.t * 1.8) * 6 * sc
            c.ty = c.hy - c.fh * 0.5 + Sin(c.t * 1.1) * 5 * sc
            if dx * dx + dy * dy < (12 * sc) * (12 * sc) or c.excT > 20.0 then
                c.mode = "station"
                c.eT = tn.idleMin + Rnd(0) * tn.idleRand
                print "[aquarium] cleaner: back at the station"
            end if
        end if
    end if
    z = 19
    if night then
        ' tucked under the solid plate coral for the night (behind mid_reef)
        c.tx = c.hx + 19 * sc
        c.ty = c.top + 10 * sc
        z = 14
    else if working then
        c.pickT = c.pickT - dt
        if c.pickT <= 0 then
            ' next spot on the client's body: gills, flank, fins, tail
            c.tx = cl.x + cl.w * (0.12 + Rnd(0) * 0.76) - c.fw * 0.5
            c.ty = cl.y + cl.h * (0.22 + Rnd(0) * 0.56) - c.fh * 0.5
            c.front = not c.front
            c.pickT = 0.35 + Rnd(0) * 0.5
        else
            ' follow the hovering client
            c.tx = c.tx + cl.vx * dt
            c.ty = c.ty + cl.vy * dt
        end if
        cz = cl.sprite.GetZ()
        if c.front then
            z = cz + 1
        else
            z = cz - 1
        end if
    else if c.mode = "station" then
        ' bobbing "dance" over the station
        c.tx = c.hx - c.fw * 0.5 + Sin(c.t * 0.7) * 16 * sc
        c.ty = c.hy - c.fh * 0.5 - 4 * sc + Sin(c.t * 4.2) * 3.5 * sc
    end if
    if z <> c.z then
        c.z = z
        c.sprite.SetZ(z)
    end if
    wantSleep = false
    if night then
        sdx = c.tx - c.x
        sdy = c.ty - c.y
        if sdx * sdx + sdy * sdy < (16.0 * sc) * (16.0 * sc) then wantSleep = true
    end if
    if wantSleep <> c.sleeping then
        c.sleeping = wantSleep
        try
            c.sprite.SetDrawableFlag(not wantSleep)
        catch e
            if e <> invalid then c.sleeping = wantSleep
        end try
    end if
    k = 7.0
    if working then k = 10.0
    tvx = (c.tx - c.x) * k
    tvy = (c.ty - c.y) * k
    vmax = 170 * sc
    v2 = tvx * tvx + tvy * tvy
    if v2 > vmax * vmax then
        v = Sqr(v2)
        tvx = tvx / v * vmax
        tvy = tvy / v * vmax
    end if
    kr = 6.0 * dt
    if kr > 1 then kr = 1
    c.vx = c.vx + (tvx - c.vx) * kr
    c.vy = c.vy + (tvy - c.vy) * kr
    c.x = c.x + c.vx * dt
    c.y = c.y + c.vy * dt
    if c.turnT > 0.0 and c.turnArt = invalid then
        c.turnT = 0.0
        c.turnDkey = -1
        c.frame = -99
    end if
    want = c.face
    if c.vx > 16 * sc then want = 1
    if c.vx < -16 * sc then want = -1
    if want <> c.face and c.turnT <= 0.0 then
        c.turnOldFace = c.face
        c.face = want
        c.flipT = 0.0
        ta2 = turn2ArtFor(ctx, "cleaner_wrasse", 1, 0.72)
        if ta2 <> invalid then
            c.turnArt = ta2
            c.turnT = 0.34
            c.turnDur = 0.34
            c.turnDkey = -1
        end if
    else
        c.flipT = 0.0
    end if
    spd = Sqr(c.vx * c.vx + c.vy * c.vy)
    c.animPh = c.animPh + dt * c.nf * (1.2 + spd / (40.0 * sc))
    while c.animPh >= c.nf
        c.animPh = c.animPh - c.nf
    end while
    fi = int(c.animPh)
    if c.turnT > 0.0 and c.turnArt <> invalid then
        c.turnT = c.turnT - dt
        e = 1.0 - c.turnT / c.turnDur
        if e < 0.0 then e = 0.0
        if e > 1.0 then e = 1.0
        es = e * e * (3.0 - 2.0 * e)
        deg = 180.0 * es
        if deg <= 90.0 then
            tc = Int(deg / 22.5 + 0.5)
            tr = (c.turnOldFace = 1)
        else
            tc = Int((180.0 - deg) / 22.5 + 0.5)
            tr = (c.turnOldFace <> 1)
        end if
        if tc > 4 then tc = 4
        tk = tc
        if tr then tk = tk + 8
        if tk <> c.turnDkey then
            c.turnDkey = tk
            if tr then
                c.sprite.SetRegion(c.turnArt.right[tc])
            else
                c.sprite.SetRegion(c.turnArt.left[tc])
            end if
        end if
        if c.turnT <= 0.0 then
            c.turnT = 0.0
            c.frame = -99
        end if
    else
        fk = (fi + 1) * c.face
        if fk <> c.frame then
            c.frame = fk
            if c.face = 1 then
                c.sprite.SetRegion(c.right[fi])
            else
                c.sprite.SetRegion(c.left[fi])
            end if
        end if
    end if
    c.sprite.MoveTo(int(c.x), int(c.y))
    ' optional state trace for the behavior rig (cleanerDebug, default off)
    c.dbgT = c.dbgT + dt
    if ctx.cdbg then
        c.dbg = c.dbg + dt
        if c.dbg >= 0.5 then
            c.dbg = 0.0
            rs = 0
            rxs = -9999.0
            rys = -9999.0
            r = ctx.roam
            if r <> invalid and r.on then
                rs = 1
                rxs = r.x
                rys = r.y
            end if
            print "[cleandbg] t"; c.dbgT; "mode"; c.mode; "x"; int(c.x); "y"; int(c.y); "z"; c.z; "roam"; rs; int(rxs); int(rys); "cleans"; ctx.cleans; "bkt"; ctx.lightBucket
        end if
    end if
end sub


' Next excursion stop: any waypoint but the last one visited.
function pickWp(c as object) as object
    n = c.wpList.count()
    i = int(Rnd(0) * n)
    if i >= n then i = n - 1
    if n > 1 then
        tries = 0
        while i = c.wpI and tries < 8
            i = int(Rnd(0) * n)
            if i >= n then i = n - 1
            tries = tries + 1
        end while
    end if
    c.wpI = i
    return c.wpList[i]
end function


' ---- roaming cleaner (v0.25.20) -------------------------------------
' Occasionally a second cleaner wrasse crosses the open water. It is a
' dedicated behavior instance, NOT a fishCatalog species: the catalog drives
' spawning, the fleet legend and the diet/feed pipeline, and this actor needs
' none of that - it only needs the art. It therefore shares the resident's
' decoded + tinted bitmaps: the region tables are read LIVE from the resident
' each frame (so per-light re-skins apply automatically), and the pixel
' memory delta is exactly zero - one extra roSprite plus a few small region
' views. If the resident art is missing there is no roam instance at all.
sub initRoam(ctx as object)
    if ctx.cleaner = invalid then return
    ctx.roam = {
        on: false, cd: 25.0 + Rnd(0) * 45.0, t: 0.0,
        x: 0.0, y: 0.0, y0: 0.0, dir: 1, vx: 0.0, ph: 0.0,
        animPh: 0.0, frame: -99, sk: -1, sprite: invalid
    }
end sub


sub updateRoam(ctx as object, dt as float)
    r = ctx.roam
    if r = invalid then return
    c = ctx.cleaner
    if c = invalid then return
    sc = ctx.scale
    tn = ctx.cleanerTn
    if not r.on then
        if ctx.lightBucket = 2 then return   ' no entries at night
        r.cd = r.cd - dt
        if r.cd > 0 then return
        if Rnd(0) > tn.roamChance then
            r.cd = tn.roamTry
            return
        end if
        ' enter just off-screen, upper-mid water well above the reef crest
        r.on = true
        ctx.roamVisits = ctx.roamVisits + 1
        r.dir = 1
        if Rnd(0) < 0.5 then r.dir = -1
        if r.dir = 1 then
            r.x = -c.fw - 20 * sc
        else
            r.x = ctx.W + c.fw + 20 * sc
        end if
        r.y0 = ctx.H * (0.26 + Rnd(0) * 0.20)
        r.y = r.y0
        r.vx = r.dir * (36.0 + Rnd(0) * 26.0) * sc
        r.ph = Rnd(0) * 6.2832
        r.t = 0.0
        r.animPh = Rnd(0) * c.nf
        r.frame = -99
        r.sk = c.light
        if r.dir = 1 then
            r.sprite = ctx.compositor.NewSprite(int(r.x), int(r.y), c.right[0], 19)
        else
            r.sprite = ctx.compositor.NewSprite(int(r.x), int(r.y), c.left[0], 19)
        end if
        side = "right"
        if r.dir = 1 then side = "left"
        print "[aquarium] cleaner: roaming wrasse enters from " + side
    else
        ' steady crossing swim with a slow vertical sway
        r.t = r.t + dt
        r.x = r.x + r.vx * dt
        r.y = r.y0 + Sin(r.t * 0.7 + r.ph) * 22 * sc
        if r.sk <> c.light then
            ' resident re-skinned for a new light bucket: pick up the new
            ' region tables on the next frame set
            r.sk = c.light
            r.frame = -99
        end if
        spd = Abs(r.vx)
        r.animPh = r.animPh + dt * c.nf * (1.2 + spd / (40.0 * sc))
        while r.animPh >= c.nf
            r.animPh = r.animPh - c.nf
        end while
        fi = int(r.animPh)
        fk = (fi + 1) * r.dir
        if fk <> r.frame then
            r.frame = fk
            if r.dir = 1 then
                r.sprite.SetRegion(c.right[fi])
            else
                r.sprite.SetRegion(c.left[fi])
            end if
        end if
        r.sprite.MoveTo(int(r.x), int(r.y))
        m = c.fw + 40 * sc
        if r.x < -m or r.x > ctx.W + m then
            r.sprite.Remove()
            r.sprite = invalid
            r.on = false
            ctx.roamExits = ctx.roamExits + 1
            r.cd = tn.roamGapMin + Rnd(0) * tn.roamGapRand
            print "[aquarium] cleaner: roaming wrasse left the tank"
        end if
    end if
end sub


' ---------- territory and hiding (v0.16.0) ----------
' Territorial fish (catalog "terr": humuhumu, achilles tang) sometimes claim
' a small reef zone, patrol it for 25-45 s and make short chase-offs at fish
' of other species that swim in at their depth; the intruder veers away
' (fear push). Small prey (size 1) duck behind the coral when a predator
' dashes or a guard chases near them: they dive to a
' reef top, slip behind the mid reef (sprite z 13 < mid_reef 15) once
' clear of its edge, wait, then rise and pop back in front (no new art).

function territoryZones() as object
    ' REEF-05 item 6: derived zone centres just above measured reef heads.
    ' patrol box +-70 x +-35 px
    return reefAnchorZones()
end function


' Hide spots: reef tops with >= 50 px of opaque mid reef below (720p).
function hideSpots() as object
    ' REEF-05 item 6: derived reef tops with >= 50 px of opaque reef below them.
    return reefAnchorHide()
end function


sub initTerritory(ctx as object)
    sc = ctx.scale
    ctx.zones = territoryZones()
    for each z in ctx.zones
        z.x = z.x * sc
        z.y = z.y * sc
    end for
    ctx.hides = hideSpots()
    for each h in ctx.hides
        h.x = h.x * sc
        h.y = h.y * sc
    end for
    ctx.guards = 0
    ctx.chaseOffs = 0
    ctx.hidings = 0
end sub


' A territorial fish may claim the nearest free zone ahead of it.
sub territoryThink(ctx as object, f as object, dt as float)
    if f.terrCD > 0 then
        f.terrCD = f.terrCD - dt
        return
    end if
    if Rnd(0) > dt * 0.12 * f.terr then return
    sc = ctx.scale
    best = invalid
    bd = 380.0 * sc
    for each z in ctx.zones
        if z.guard = invalid then
            dx = z.x - f.cx
            if Abs(dx) < bd and (dx * f.dir > 0 or Abs(dx) < 120 * sc) and Abs(z.y - f.cy) < 240 * sc then
                bd = Abs(dx)
                best = z
            end if
        end if
    end for
    if best = invalid then
        f.terrCD = 4.0
        return
    end if
    best.guard = f
    f.task = { kind: "guard", t: 0.0, dur: 25.0 + Rnd(0) * 20.0, zone: best, px: best.x, py: best.y, ptT: 0.0, chase: invalid, chaseT: 0.0, scanT: 0.0, cd: 1.5 }
    ctx.guards = ctx.guards + 1
    print "[aquarium] territory: "; f.art.cat.name; " claims the reef at"; int(best.x)
end sub


' Steering for a guarding fish (called from taskSteer).
sub guardSteer(ctx as object, f as object, t as object, dt as float)
    sc = ctx.scale
    z = t.zone
    if t.chase <> invalid then
        q = t.chase
        t.chaseT = t.chaseT - dt
        gone = q.sprite = invalid
        if not gone then
            dx = q.cx - f.cx
            dy = q.cy - f.cy
            if Abs(q.cx - z.x) > 260 * sc then gone = true
        end if
        if gone or t.chaseT <= 0 then
            t.chase = invalid
            t.cd = 2.5 + Rnd(0) * 2.0
        else
            d = Sqr(dx * dx + dy * dy) + 1.0
            sp = f.cruise * 2.3
            f.ttx = dx / d * sp
            f.tty = dy / d * sp
            f.tkr = 3.5
            return
        end if
    end if
    ' patrol: wander between points in the zone, slowly
    t.ptT = t.ptT - dt
    if t.ptT <= 0 then
        t.px = z.x + (Rnd(0) - 0.5) * 140 * sc - f.w * 0.5
        t.py = z.y + (Rnd(0) - 0.5) * 70 * sc - f.h * 0.5
        t.ptT = 2.0 + Rnd(0) * 2.5
    end if
    dx = t.px - f.x
    dy = t.py - f.y
    d = Sqr(dx * dx + dy * dy) + 1.0
    sp = f.cruise * 0.55
    if d < 40 * sc then sp = sp * (0.3 + 0.7 * d / (40 * sc))
    f.ttx = dx / d * sp
    f.tty = dy / d * sp
    f.tkr = 1.2
    ' look for intruders a few times a second
    if t.cd > 0 then t.cd = t.cd - dt
    t.scanT = t.scanT - dt
    if t.scanT <= 0 and t.cd <= 0 then
        t.scanT = 0.25
        R = 190 * sc
        for each q in ctx.fish
            if q.id <> f.id and q.artKey <> f.artKey and q.bucket = f.bucket and q.seen and not q.calm and q.size <= f.size + 1 then
                ok = q.task = invalid
                if not ok then ok = q.task.kind <> "guard" and q.task.kind <> "hide"
                if ok and Abs(q.cx - z.x) < R and Abs(q.cy - z.y) < R * 0.75 then
                    t.chase = q
                    t.chaseT = 1.0 + Rnd(0) * 0.7
                    ctx.chaseOffs = ctx.chaseOffs + 1
                    print "[aquarium] territory: "; f.art.cat.name; " chases off a "; q.art.cat.name
                    hideNear(ctx, q.cx, q.cy, 160 * sc)
                    exit for
                end if
            end if
        end for
    end if
    if t.t > t.dur then endTask(ctx, f)
end sub


' Push the fish being chased off (from behaviorPass, after the fear reset).
sub territoryPass(ctx as object)
    sc = ctx.scale
    for each f in ctx.fish
        t = f.task
        if t <> invalid then
            if t.kind = "guard" then
                q = t.chase
                if q <> invalid then
                    if q.sprite <> invalid then
                        dx = q.cx - f.cx
                        dy = q.cy - f.cy
                        d = Sqr(dx * dx + dy * dy) + 1.0
                        R = 220 * sc
                        if d < R then
                            k = 1.0 - d / R * 0.6
                            if k > q.fear then q.fear = k
                            acc = 560 * sc * k
                            q.fearX = q.fearX + (dx / d) * acc
                            q.fearY = q.fearY + (dy / d) * acc * 0.7
                        end if
                    end if
                end if
            end if
        end if
    end for
end sub


' Small prey near (x, y) duck behind the nearest reef head.
sub hideNear(ctx as object, x as float, y as float, R as float)
    sc = ctx.scale
    for each q in ctx.fish
        if q.size = 1 and q.prey and q.bucket <= 1 and q.seen and not q.calm and not q.leaving then
            ok = q.task = invalid
            if not ok then ok = q.task.kind = "pick"
            if ok and Abs(q.cx - x) < R and Abs(q.cy - y) < R then
                best = invalid
                bd = 400.0 * sc
                for each h in ctx.hides
                    dd = Abs(h.x - q.cx) + Abs(h.y - q.cy) * 0.5
                    if dd < bd then
                        bd = dd
                        best = h
                    end if
                end for
                if best <> invalid and Rnd(0) < 0.85 then
                    if q.task <> invalid then endTask(ctx, q)
                    ' each fish its own slot along the reef head
                    q.task = { kind: "hide", phase: 0, t: 0.0, spot: best, ox: (Rnd(0) - 0.5) * 40 * sc, hold: 2.5 + Rnd(0) * 2.5, z0: q.sprite.GetZ() }
                    ctx.hidings = ctx.hidings + 1
                end if
            end if
        end if
    end for
end sub


' Dive to the reef top, slip behind it, wait, come back up.
sub hideSteer(ctx as object, f as object, t as object, dt as float)
    if dt < -1.0e9 then return
    sc = ctx.scale
    h = t.spot
    cx = h.x + t.ox
    edge = h.y - f.h * 0.5 - 2 * sc
    if t.phase = 0 then
        tx = cx - f.w * 0.5
        ty = edge - f.h * 0.5
        dx = tx - f.x
        dy = ty - f.y
        d = Sqr(dx * dx + dy * dy) + 1.0
        sp = f.cruise * 1.8
        f.ttx = dx / d * sp
        f.tty = dy / d * sp
        f.tkr = 3.5
        if d < 14 * sc then
            ' clear of the reef edge: from here on it is behind the coral
            f.sprite.SetZ(13)
            t.phase = 1
            t.t = 0.0
        else if t.t > 6.0 then
            endTask(ctx, f)
        end if
    else if t.phase = 1 then
        ' down behind the reef head, hold there
        ty = h.y + f.h * 0.15
        f.ttx = ((cx - f.w * 0.5) - f.x) * 2.0 + Sin(t.t * 2.0) * 6 * sc
        f.tty = (ty - f.y) * 2.5
        f.tkr = 3.0
        if t.t > t.hold then
            t.phase = 2
            t.t = 0.0
        end if
    else
        ' rise out; pop back in front once fully above the edge
        f.ttx = f.face * f.cruise * 0.4
        f.tty = -f.cruise * 0.9
        f.tkr = 2.5
        if f.y + f.h < h.y - 2 * sc or t.t > 4.0 then
            f.sprite.SetZ(t.z0)
            endTask(ctx, f)
        end if
    end if
end sub


' ---------- rare visitors (v0.17.0, shark removed in v0.18.0) ----------
' ROTATED OUT 2026-11-13: both large visitors (green sea turtle, spotted
' eagle ray) are out of the catalog - the turtle's stroke read as "derpy"
' on the device and neither pass was at the fish line yet, so the big-visitor
' rotation is off until the art is redone. The machinery below stays: sheets
' are pre-flipped 6-frame pairs loaded only for the pass (art kept in
' images/visitors/), scaled/tinted per depth, released when the visitor has
' left, and the live species cap still drops to make room. Re-adding a
' creature is one catalog row (once its art passes review).

' Seconds until the next visit (the demo variant patches this).
function visitDelay(first as boolean) as float
    if first then return 240.0 + Rnd(0) * 240.0
    return 480.0 + Rnd(0) * 240.0
end function


sub initVisitors(ctx as object)
    ctx.visitCat = visitorCatalog()
    ctx.visit = invalid
    ctx.visitT = visitDelay(true)
    ctx.visits = 0
    ctx.visitPeak = 0
    ctx.totalPeak = 0
end sub


' Start a visit: choose who, and make room (cap 5 -> 4).
sub startVisit(ctx as object, kind as integer)
    ' No catalog entries (current production law): keep ticking the schedule
    ' and go back to sleep - never index visitCat when it is empty.
    if ctx.visitCat.count() = 0 then
        ctx.visitT = visitDelay(false)
        return
    end if
    night = ctx.lightBucket = 2
    if kind < 0 then
        tw = 0.0
        for each c in ctx.visitCat
            if night then tw = tw + c.nightW else tw = tw + c.dayW
        end for
        r = Rnd(0) * tw
        kind = 0
        for i = 0 to ctx.visitCat.count() - 1
            c = ctx.visitCat[i]
            if night then r = r - c.nightW else r = r - c.dayW
            if r <= 0 then
                kind = i
                exit for
            end if
        end for
    end if
    cat = ctx.visitCat[kind]
    dir = 1
    if Rnd(2) = 1 then dir = -1
    ctx.visit = { cat: cat, state: "prep", t: 0.0, dir: dir, raw: invalid, bm: invalid, bmIsRaw: false, regs: [], sprite: invalid, x: 0.0, y: 0.0, w: 0, h: 0, frame: 0, animPh: 0.0, hideT: 0.0 }
    ' make room: retire the live species with the biggest art set (its fish
    ' swim off, the set is freed when the last one has gone)
    while ctx.liveOrder.count() > liveCap(ctx)
        bi = 0
        bb = -1
        for i = 0 to ctx.liveOrder.count() - 1
            st = ctx.artSets[ctx.liveOrder[i]]
            if st <> invalid and st.bytes > bb then
                bb = st.bytes
                bi = i
            end if
        end for
        key = ctx.liveOrder[bi]
        ctx.liveOrder.delete(bi)
        st = ctx.artSets[key]
        if st <> invalid then
            st.live = false
            if st.refs = 0 then dropArtSet(ctx, key)
        end if
        for each f in ctx.fish
            if f.art <> invalid and f.art.key = key then
                f.leaving = true
                if f.pitchBm <> invalid then
                    f.pitchBm = invalid
                    f.pitchReg = invalid
                    f.pitch = invalid
                end if
            end if
        end for
        print "[aquarium] visitor: making room, retiring "; key; " ("; int(bb / 1024); " KiB)"
    end while
    print "[aquarium] visitor: "; cat.name; " coming (live cap"; liveCap(ctx); ")"
end sub


' One unit of work per frame; returns when there is nothing to do.
sub updateVisitor(ctx as object, dt as float, nowS as float)
    if nowS < -1.0e9 then return
    v = ctx.visit
    if v = invalid then
        ctx.visitT = ctx.visitT - dt
        if ctx.visitT <= 0 then startVisit(ctx, -1)
        return
    end if
    v.t = v.t + dt
    cat = v.cat
    sc = ctx.scale
    if v.state = "prep" then
        ' wait for the retired species' art to be freed (or 75 s at most)
        if (ctx.artSets.count() <= liveCap(ctx) and ctx.artJob = invalid and ctx.artQueue.count() = 0) or v.t > 75 then
            suf = "_r.png"
            if v.dir = -1 then suf = "_l.png"
            v.raw = CreateObject("roBitmap", "pkg:/images/visitors/" + cat.file + suf)
            if v.raw = invalid then
                print "[aquarium] visitor: FAILED to load "; cat.file
                endVisit(ctx)
                return
            end if
            v.state = "skin"
            notePeak(ctx)
        end if
        return
    end if
    if v.state = "skin" then
        ' depth: near or mid; mid is scaled and hazed like mid fish
        b = 0
        if Rnd(0) < 0.3 then b = 1
        v.bucket = b
        bk = ctx.buckets[b]
        lf = lightFactor(ctx.lightBucket)
        col = coolDim(bk.tint, lf, isWarmTwilight(ctx))
        ' FA-LIFT-2: per-species fan lift, AFTER the depth-tint compose
        ' (liftedSheetColor is identity for every file but flame_angel).
        col = liftedSheetColor(col, cat.file)
        if b = 0 and col = &HFFFFFFFF then
            v.bm = v.raw
            v.bmIsRaw = true
            v.w = cat.fw
            v.h = cat.fh
        else
            v.w = int(cat.fw * bk.scale + 0.5)
            v.h = int(cat.fh * bk.scale + 0.5)
            v.bm = scaledSheet(v.raw, 6, cat.fw, cat.fh, v.w, v.h, col)
            notePeak(ctx)
        end if
        v.raw = invalid
        if v.bm = invalid then
            print "[aquarium] visitor: no bitmap memory for "; cat.name
            endVisit(ctx)
            return
        end if
        v.regs = frameRegions(v.bm, 6, v.w, v.h)
        ' enter off-screen; y band by depth
        ' open water above the reef (top-left y; the reef top is ~0.58 H)
        if b = 0 then
            v.y = ctx.H * (0.10 + Rnd(0) * 0.22)
            z = 35
        else
            v.y = ctx.H * (0.10 + Rnd(0) * 0.24)
            z = 21
        end if
        v.y0 = v.y
        if v.dir = 1 then v.x = -v.w - 20.0 else v.x = ctx.W + 20.0
        v.speed = cat.speed * sc * bk.speed * (0.9 + Rnd(0) * 0.2)
        v.sprite = ctx.compositor.NewSprite(int(v.x), int(v.y), v.regs[0], z)
        v.state = "pass"
        ctx.visits = ctx.visits + 1
        notePeak(ctx)
        dName = "near"
        if b = 1 then dName = "mid"
        print "[aquarium] visitor: "; cat.name; " passes ("; dName; ", dir"; v.dir; ") visitorKiB="; int(visitorBytes(ctx) / 1024); " totalKiB="; int(artTotalBytes(ctx) / 1024)
        return
    end if
    ' ---- the pass ----
    vx = v.dir * v.speed
    animRate = cat.fps
    ty = v.y0 + Sin(v.t * 0.35) * 18 * sc
    v.y = v.y + (ty - v.y) * dt * 0.8
    v.x = v.x + vx * dt
    v.animPh = v.animPh + dt * animRate
    while v.animPh >= 6
        v.animPh = v.animPh - 6
    end while
    fi = int(v.animPh)
    if fi <> v.frame then
        v.frame = fi
        v.sprite.SetRegion(v.regs[fi])
    end if
    v.sprite.MoveTo(int(v.x), int(v.y))
    ' small prey hide when the shark is about
    if cat.threat >= 1.0 then
        v.hideT = v.hideT - dt
        if v.hideT <= 0 and v.x > -v.w and v.x < ctx.W then
            v.hideT = 1.5
            hideNear(ctx, v.x + v.w * 0.5, v.y + v.h * 0.5, 340 * sc)
        end if
    end if
    if (v.dir = 1 and v.x > ctx.W + 20) or (v.dir = -1 and v.x < -v.w - 20) or v.t > 150 then endVisit(ctx)
end sub


sub endVisit(ctx as object)
    v = ctx.visit
    if v = invalid then return
    if v.sprite <> invalid then v.sprite.Remove()
    print "[aquarium] visitor: "; v.cat.name; " gone, art dropped (visitPeakKiB="; int(ctx.visitPeak / 1024); ")"
    v.sprite = invalid
    v.regs = []
    v.bm = invalid
    v.raw = invalid
    ctx.visit = invalid
    ctx.visitT = visitDelay(false)
end sub


' Fish make room for the visitor (from behaviorPass, after the fear reset).
sub visitorPass(ctx as object)
    v = ctx.visit
    if v = invalid then return
    if v.sprite = invalid then return
    sc = ctx.scale
    cx = v.x + v.w * 0.5
    cy = v.y + v.h * 0.5
    th = v.cat.threat
    R = (v.w * 0.55 + 60 * sc)
    if th >= 1.0 then R = R + 150 * sc
    for each f in ctx.fish
        if not f.calm and f.bucket <= 1 then
            dx = f.cx - cx
            dy = f.cy - cy
            if Abs(dx) < R and Abs(dy) < R then
                d = Sqr(dx * dx + dy * dy) + 1.0
                if d < R then
                    k = (1.0 - d / R) * th
                    if f.prey and th >= 1.0 then k = k * 1.4
                    if k > 1.0 then k = 1.0
                    if k > f.fear then f.fear = k
                    acc = 420 * sc * k
                    f.fearX = f.fearX + (dx / d) * acc
                    f.fearY = f.fearY + (dy / d) * acc * 0.8
                end if
            end if
        end if
    end for
end sub


sub spawnCreature(ctx as object)
    if not creaturesEnabled() then return
    if ctx.creatures.count() >= 6 then return
    sites = ctx.creatureSites
    if sites = invalid then return
    cat = ctx.creatureCat[0]   ' garden eel for now
    ' pick a free burrow from the generated manifest (one eel per hole; the
    ' hand-listed holes table is gone - ruling 6, see loadCreatureSites)
    free = []
    for each a in sites
        taken = false
        for each c in ctx.creatures
            if Abs(c.siteX - a.x) < 1.0 then taken = true
        end for
        if not taken then free.Push(a)
    end for
    if free.count() = 0 then return
    a = free[Rnd(free.count()) - 1]
    sc = ctx.scale
    art = artSetForCreature(ctx, cat)
    if art = invalid then return   ' artSetForCreature printed the reason
    ' the manifest is measured at 720p design coords; y is the burrow mouth
    ' (the sprite's bottom edge), facing -1 is the _l sheet (ruling 3)
    dir = 1
    if a.facing = -1 then dir = -1
    c = {
        cat: cat, siteX: a.x, x: a.x * sc - art.fw * 0.5, y: a.y * sc - art.fh,
        w: art.fw, h: art.fh, dir: dir, state: "peeking", stateT: 0.0,
        frame: 0, animPh: 0.0, sprite: invalid, scared: false,
        scareT: 0.0, emergeT: cat.emergeT, hideT: cat.hideT, peekT: cat.peekT,
        swayAmp: cat.swayAmp * sc, swayFreq: cat.swayFreq,
        phase: Rnd(0) * 6.2832,
    }
    if dir = -1 then
        c.regs = art.left
    else
        c.regs = art.right
    end if
    c.fw = art.fw : c.fh = art.fh
    c.sprite = ctx.compositor.NewSprite(int(c.x), int(c.y), c.regs[0], cat.z)
    if c.sprite = invalid then
        print "[aquarium] creature: no sprite for "; cat.name
        return
    end if
    ' LIFE-01 PROMO option (i): the burrow mark - the level-0 cell of the
    ' already-resident fish_shadow.png (0 new asset bytes), z 7: above the
    ' caustics (z6), below the mid reef (z15), centred on the burrow mouth with
    ' the same coord law as the body sprite (a.x*sc, a.y*sc).
    ' ROW = SMALL (130x48), not the big row the plan first recommended: the plan
    ' sized the fit against the 1.22-scaled eel (38 dpx body, big core 64 px =
    ' 1.7x). With the 1:1 art the body is ~30 px, so the big cell's 64 px core is
    ' 2.1x the animal AND - decisively - a 196 px cell cannot fit the manifest's
    ' 160 px colony spacing: the four burrows are 162 px apart, so big-row marks
    ' overlap by 34 px and merge into one continuous dark band (measured in the
    ' flag-on sim: the open sand BETWEEN burrows loses 39% of its brightness, and
    ' 49% of the seabed row goes near-black vs 3% without marks - a decorative
    ' plane bleeding across the frame, which the quality-loop laws forbid). The
    ' 130 px small cell fits the spacing and stays local: same measurement at the
    ' gap is -5%, with a 42 px core on the mouth (1.4x the body, inside the
    ' plan's own 1x-1.7x band). LEVEL 0 is the firmest collar; the runtime gives
    ' level 0 to fish within 90 px of the sand line (main.brs:2268-2280), and the
    ' softer levels 1-2 are the alternatives offered to the human (VERIFY-17).
    ' The mark OUTLIVES the eel - a hole is a hole at night, and frame 3 is the
    ' empty burrow - so nothing ever moves or hides it: no per-frame work, created
    ' at spawn only, inside the flag-gated path (zero boot-time allocation).
    ' It is polish, not function: if the region or sprite is unavailable the
    ' eel spawns anyway.
    c.mark = invalid
    if ctx.shadowRegs = invalid or ctx.shadowRegs.count() = 0 then
        print "[aquarium] creature: no burrow mark (shadow row absent)"
    else
        c.mark = ctx.compositor.NewSprite(int(a.x * sc - ctx.shadowCellW * 0.5),
                                           int(a.y * sc - ctx.shadowCellH * 0.5),
                                           ctx.shadowRegs[0], 7)
        if c.mark = invalid then
            print "[aquarium] creature: no burrow mark sprite for "; cat.name
        end if
    end if
    if ctx.creatures.count() + 1 > ctx.creaturePeak then ctx.creaturePeak = ctx.creatures.count() + 1
    ctx.creatures.Push(c)
    ctx.creatureT = 8.0 + Rnd(0) * 10.0
    print "[aquarium] creature: "; cat.name; " at burrow x"; int(a.x); " facing"; dir; " creatureKiB="; int(creatureBytes(ctx) / 1024)
end sub


' ---------- camouflage octopus (v0.14.0) ----------
' A he'e (day octopus) lives on the front rock face (fg_right). Most of the
' time it is camouflaged: a rock-coloured copy of its silhouette baked from
' the pixels under its home (camo_A / camo_B, always resident, ~47 KiB).
' Every few minutes it reveals: the reddish-brown display art is cross-faded
' over the camo image with DrawObject alpha (no bitmap is ever modified),
' holds, then either peeks and hides again or moves to the other home by
' crawling (6-frame arm-curl) or jetting (4 frames), and fades back to camo.
' The display bitmaps are loaded lazily (one PNG per frame) and dropped after.
' Drawn straight to the screen after compositor.DrawAll(): it sits on the
' front-most rock, below the depth fish never reach, so nothing overlaps it.

' Scale for the reveal interval (the demo variant patches this).
function octoWaitScale() as float
    return 1.0
end function


' Mean seconds between reveals: rarer by day, more active at night.
function octoWait(ctx as object) as float
    m = [150.0, 115.0, 85.0][ctx.lightBucket]
    return m * (0.5 + Rnd(0)) * octoWaitScale()
end function


sub initOctopus(ctx as object)
    ctx.octo = invalid
    js = ReadAsciiFile("pkg:/images/octopus/manifest.json")
    man = invalid
    if js <> invalid and js <> "" then man = ParseJson(js)
    if man = invalid then
        print "[aquarium] octopus: manifest missing, no octopus"
        return
    end if
    sc = ctx.scale
    o = {
        man: man, cw: man.cell_w, ch: man.cell_h, nCrawl: man.crawl, nJet: man.jet,
        homes: [], home: 0, face: 1, x: 0.0, y: 0.0,
        state: "camo", t: 0.0, dur: 0.0, wait: octoWait(ctx) * 0.4,
        bms: {}, regs: {}, queue: [], plan: invalid, draws: [],
        threat: 0.0, reveals: 0, peeks: 0, crawls: 0, jets: 0, loads: 0, peak: 0, fgItem: invalid
    }
    for each key in ["A", "B"]
        hm = man.homes[key]
        bm = octoBitmap(man.files["camo_" + key])
        if bm = invalid then
            print "[aquarium] octopus: FAILED to load camo_"; key
            return
        end if
        o.homes.push({ name: key, x: hm.x * sc, y: hm.y * sc, face: hm.face, bm: bm, reg: CreateObject("roRegion", bm, 0, 0, o.cw, o.ch) })
    end for
    o.home = 0
    o.face = o.homes[0].face
    o.x = o.homes[0].x
    o.y = o.homes[0].y
    for each item in ctx.sceneItems
        if item.name = man.tint_key then o.fgItem = item
    end for
    ctx.octo = o
    o.peak = octoBytes(ctx)
    print "[aquarium] octopus: ready homes=2 octoKiB="; int(o.peak / 1024)
end sub


function octoRestName(face as integer) as string
    if face = 1 then return "rest_R"
    return "rest_L"
end function


function octoMoveName(face as integer) as string
    if face = 1 then return "move_R"
    return "move_L"
end function


function octoSmooth(t as float) as float
    if t <= 0 then return 0.0
    if t >= 1 then return 1.0
    return t * t * (3.0 - 2.0 * t)
end function


sub octoStart(o as object, nm as string, dur as float)
    o.state = nm
    o.t = 0.0
    o.dur = dur
end sub


' Advance the state machine and build this frame's draw list.
sub updateOctopus(ctx as object, dt as float)
    o = ctx.octo
    if o = invalid then return
    o.draws = []
    o.t = o.t + dt
    hm = o.homes[o.home]
    st = o.state
    k = 0.0
    if o.dur > 0 then k = o.t / o.dur
    if k > 1.0 then k = 1.0
    threat = 0.0
    if st = "camo" then
        octoDraw(o, hm.reg, o.x, o.y, 1.0)
        o.wait = o.wait - dt
        ' don't stack PNG decodes on top of a background re-render or re-tint
        if o.wait <= 0 and ctx.bgJob = invalid and ctx.sceneJob < 0 then
            move = Rnd(0) < 0.72
            jet = move and Rnd(0) < 0.32
            dest = 1 - o.home
            tface = 1
            if o.homes[dest].x < o.x then tface = -1
            o.plan = { move: move, jet: jet, dest: dest, tface: tface }
            o.queue = [octoRestName(o.face)]
            if move then
                if tface <> o.face then o.queue.push(octoRestName(tface))
                o.queue.push(octoMoveName(tface))
            end if
            octoStart(o, "load", 0.0)
        end if
    else if st = "load" then
        octoDraw(o, hm.reg, o.x, o.y, 1.0)
        if o.queue.count() = 0 then
            kind = "peek"
            if o.plan.move then
                kind = "crawl"
                if o.plan.jet then kind = "jet"
            end if
            o.reveals = o.reveals + 1
            print "[aquarium] octopus: reveal #"; o.reveals; " "; kind; " from "; hm.name; " octoKiB="; int(octoBytes(ctx) / 1024)
            hideNear(ctx, o.x + o.cw * 0.5, o.y, 480 * ctx.scale)
            octoStart(o, "reveal", 2.2)
        else
            nm = o.queue.shift()
            bm = octoBitmap(o.man.files[nm])
            o.loads = o.loads + 1
            if bm = invalid then
                print "[aquarium] octopus: FAILED to load "; nm
                o.bms = {}
                o.regs = {}
                o.wait = octoWait(ctx)
                octoStart(o, "camo", 0.0)
            else
                o.bms[nm] = bm
                n = int(bm.GetWidth() / o.cw)
                rs = []
                for i = 0 to n - 1
                    rg = CreateObject("roRegion", bm, i * o.cw, 0, o.cw, o.ch)
                    rg.SetScaleMode(1)
                    rs.push(rg)
                end for
                o.regs[nm] = rs
                b = octoBytes(ctx)
                if b > o.peak then o.peak = b
            end if
        end if
    else if st = "reveal" then
        a = octoSmooth(k)
        if a < 1.0 then octoDraw(o, hm.reg, o.x, o.y, 1.0)
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, a)
        threat = a
        if k >= 1.0 then octoStart(o, "hold", 1.4 + Rnd(0) * 2.0)
    else if st = "hold" then
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, 1.0)
        threat = 1.0
        if k >= 1.0 then
            if not o.plan.move then
                o.peeks = o.peeks + 1
                octoStart(o, "hide", 3.0)
            else if o.plan.tface <> o.face then
                octoStart(o, "turn", 0.8)
            else
                octoStart(o, "go", 0.0)
            end if
        end if
    else if st = "turn" then
        ' turn around: squash the old facing to a sliver about its centre,
        ' then grow the pre-flipped other facing back out (no mirroring)
        e = octoSmooth(k)
        if e < 0.5 then
            sx = 1.0 - 1.7 * e
            octoDrawScaled(o, octoReg(o, octoRestName(o.face), 0), o.x + o.cw * (1.0 - sx) * 0.5, o.y, sx)
        else
            sx = 1.0 - 1.7 * (1.0 - e)
            octoDrawScaled(o, octoReg(o, octoRestName(o.plan.tface), 0), o.x + o.cw * (1.0 - sx) * 0.5, o.y, sx)
        end if
        threat = 1.0
        if k >= 1.0 then
            o.face = o.plan.tface
            octoStart(o, "go", 0.0)
        end if
    else if st = "go" then
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, 1.0)
        threat = 1.0
        o.x0 = o.x
        o.y0 = o.y
        if o.plan.jet then
            o.jets = o.jets + 1
            octoStart(o, "jetIn", 0.22)
        else
            o.crawls = o.crawls + 1
            dx = o.homes[o.plan.dest].x - o.x
            dy = o.homes[o.plan.dest].y - o.y
            o.dist = Sqr(dx * dx + dy * dy)
            octoStart(o, "crawl", o.dist / (15.0 * ctx.scale) + 0.8)
        end if
    else if st = "jetIn" then
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, 2.0 * (1.0 - k))
        octoDraw(o, octoReg(o, octoMoveName(o.face), o.nCrawl), o.x, o.y, 2.0 * k)
        threat = 1.0
        if k >= 1.0 then octoStart(o, "jet", 1.1)
    else if st = "jet" then
        ' mantle first, arms trailing; quick push then glide (ease-out), small arc
        u = 1.0 - k
        s = 1.0 - u * u * u
        d = o.homes[o.plan.dest]
        o.x = o.x0 + (d.x - o.x0) * s
        o.y = o.y0 + (d.y - o.y0) * s - 16.0 * ctx.scale * Sin(3.14159 * s)
        fi = int(o.t * 9.0) mod o.nJet
        octoDraw(o, octoReg(o, octoMoveName(o.face), o.nCrawl + fi), o.x, o.y, 1.0)
        threat = 1.0
        if k >= 1.0 then
            o.jetFrame = fi
            octoStart(o, "jetOut", 0.35)
        end if
    else if st = "jetOut" then
        octoDraw(o, octoReg(o, octoMoveName(o.face), o.nCrawl + o.jetFrame), o.x, o.y, 2.0 * (1.0 - k))
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, 2.0 * k)
        threat = 1.0
        if k >= 1.0 then octoStart(o, "settle", 1.5 + Rnd(0) * 1.5)
    else if st = "crawl" then
        ' eased along the rock; the arm wave advances with distance covered
        s = octoSmooth(k)
        d = o.homes[o.plan.dest]
        o.x = o.x0 + (d.x - o.x0) * s
        o.y = o.y0 + (d.y - o.y0) * s - 3.0 * ctx.scale * Sin(3.14159 * s)
        fi = int(o.dist * s / (11.0 * ctx.scale) * o.nCrawl) mod o.nCrawl
        octoDraw(o, octoReg(o, octoMoveName(o.face), fi), o.x, o.y, 1.0)
        threat = 1.0
        if k >= 1.0 then
            o.jetFrame = fi
            octoStart(o, "crawlOut", 0.3)
        end if
    else if st = "crawlOut" then
        octoDraw(o, octoReg(o, octoMoveName(o.face), o.jetFrame), o.x, o.y, 2.0 * (1.0 - k))
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, 2.0 * k)
        threat = 1.0
        if k >= 1.0 then octoStart(o, "settle", 1.5 + Rnd(0) * 1.5)
    else if st = "settle" then
        d = o.homes[o.plan.dest]
        o.home = o.plan.dest
        o.x = d.x
        o.y = d.y
        ' the display art can go now (the move sheet is not needed to hide)
        nm = octoMoveName(o.face)
        if o.bms[nm] <> invalid then
            o.bms.Delete(nm)
            o.regs.Delete(nm)
        end if
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, 1.0)
        threat = 1.0
        if k >= 1.0 then octoStart(o, "hide", 3.2)
    else if st = "hide" then
        a = 1.0 - octoSmooth(k)
        octoDraw(o, hm.reg, o.x, o.y, 1.0)
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, a)
        threat = a
        if k >= 1.0 then
            o.bms = {}
            o.regs = {}
            o.draws = []
            octoDraw(o, hm.reg, o.x, o.y, 1.0)
            o.wait = octoWait(ctx)
            print "[aquarium] octopus: hidden at "; hm.name; " next in ~"; int(o.wait); "s"
            octoStart(o, "camo", 0.0)
        end if
    end if
    o.threat = threat
end sub


' Prey fish near a revealed octopus veer away (like a mid-size predator).
sub octoScare(ctx as object)
    o = ctx.octo
    if o = invalid then return
    if o.threat < 0.05 then return
    sc = ctx.scale
    ox = o.x + o.cw * 0.5 * sc
    oy = o.y + o.ch * 0.55 * sc
    for each q in ctx.fish
        if q.prey and not q.calm then
            dx = q.cx - ox
            dy = q.cy - oy
            R = 210 * sc * (1.35 - 0.7 * q.bold)
            if Abs(dx) < R and Abs(dy) < R then
                d2 = dx * dx + dy * dy
                if d2 < R * R then
                    d = Sqr(d2) + 1.0
                    kk = (1.0 - d / R) * 0.8 * o.threat
                    if kk > q.fear then q.fear = kk
                    acc = 520 * sc * kk
                    q.fearX = q.fearX + (dx / d) * acc + q.face * acc * 0.35
                    q.fearY = q.fearY + (dy / d) * acc * 0.8
                end if
            end if
        end if
    end for
end sub


sub spawnPuff(ctx as object, x as float, y as float, z as integer)
    sc = ctx.scale
    if ctx.puffs.count() > 12 then return
    for i = 1 to 8
        a = Rnd(0) * 3.14159
        sp = (14 + Rnd(0) * 20) * sc
        ctx.puffs.push({
            x: x - 4 * sc, y: y - 4 * sc, vx: Cos(a) * sp, vy: -Sin(a) * sp * 0.8 - 4 * sc, life: 1.4 + Rnd(0) * 1.2,
            sprite: ctx.compositor.NewSprite(int(x), int(y), ctx.puffReg, z)
        })
    end for
end sub
