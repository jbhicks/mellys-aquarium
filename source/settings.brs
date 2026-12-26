' Screensaver settings (REL-04). Read once at startup. An empty or corrupt
' registry falls back to the shipped behavior: clock on, 24-hour, Phoenix
' sun from the manifest (zoneSet stays false so aquarium_lat/lon still win).
' dayCycleDebug() is not modified. applyUserLighting() copies a user curve
' only when that debug pin is off (forceHour < 0 and hoursPerSecond = 0).
'
' RunScreenSaverSettings() launches the Roku SceneGraph SettingsScene
' (components/SettingsScene.xml) via roSGScreen — zero deprecated SDK1 screens
' (Static Analysis compliant on Roku OS 16).

function aquariumZoneTable() as object
    z = {}
    z["hawaii"] = { lat: 21.31, lon: -157.86 }
    z["west"] = { lat: 34.05, lon: -118.24 }
    z["mountain"] = { lat: 33.45, lon: -112.07 }
    z["central"] = { lat: 41.88, lon: -87.63 }
    z["east"] = { lat: 40.71, lon: -74.01 }
    return z
end function

function aquariumSettingsDefaults() as object
    return {
        lighting: "follow-local",
        zone: "mountain",
        zoneSet: false,
        clock: "24",
        lat: 33.45,
        lon: -112.07,
        forceHour: -1.0,
        hoursPerSecond: 0.0
    }
end function

function aquariumRegString(v as dynamic) as string
    if v = invalid then return ""
    t = type(v)
    if t <> "String" and t <> "roString" then return ""
    return lcase(v.trim())
end function

function aquariumFmtNum(n as float) as string
    sign = ""
    v = n
    if v < 0.0 then
        sign = "-"
        v = 0.0 - v
    end if
    whole = Int(v)
    frac = Int((v - whole) * 100.0 + 0.5)
    if frac >= 100 then
        whole = whole + 1
        frac = frac - 100
    end if
    fs = stri(frac).trim()
    if frac < 10 then fs = "0" + fs
    return sign + stri(whole).trim() + "." + fs
end function

function aquariumSettingsFrom(raw as dynamic) as object
    s = aquariumSettingsDefaults()
    if type(raw) <> "roAssociativeArray" then return s
    if raw.DoesExist("lighting") then
        lighting = aquariumRegString(raw["lighting"])
        if lighting = "always-day" then
            s.lighting = "always-day"
            s.forceHour = 12.0
            s.hoursPerSecond = 0.0
        else if lighting = "always-night" then
            s.lighting = "always-night"
            s.forceHour = 22.0
            s.hoursPerSecond = 0.0
        else if lighting = "cycle-20" then
            s.lighting = "cycle-20"
            s.forceHour = 6.0
            s.hoursPerSecond = 0.02
        else if lighting = "follow-local" then
            s.lighting = "follow-local"
        end if
    end if
    if raw.DoesExist("zone") then
        zone = aquariumRegString(raw["zone"])
        zones = aquariumZoneTable()
        if zone <> "" and zones.DoesExist(zone) then
            s.zone = zone
            s.zoneSet = true
            s.lat = zones[zone].lat
            s.lon = zones[zone].lon
        end if
    end if
    if raw.DoesExist("clock") then
        clock = aquariumRegString(raw["clock"])
        if clock = "off" or clock = "12" or clock = "24" then s.clock = clock
    end if
    return s
end function

function aquariumRegistryRead(sec as object, key as string) as dynamic
    v = invalid
    try
        v = sec.Read(key)
    catch e
        v = invalid
    end try
    return v
end function

function loadAquariumSettings() as object
    sec = invalid
    try
        sec = CreateObject("roRegistrySection", "aquarium")
    catch e
        sec = invalid
    end try
    if sec = invalid then return aquariumSettingsDefaults()
    raw = {}
    raw["lighting"] = aquariumRegistryRead(sec, "lighting")
    raw["clock"] = aquariumRegistryRead(sec, "clock")
    raw["zone"] = aquariumRegistryRead(sec, "zone")
    return aquariumSettingsFrom(raw)
end function

' Returns dbg unchanged when the release debug pin is on, so a sim daytime
' patch or a future forceHour cannot be overwritten by the registry.
function applyUserLighting(dbg as object, settings as object) as object
    if dbg = invalid or settings = invalid then return dbg
    if dbg.forceHour >= 0.0 or dbg.hoursPerSecond <> 0.0 then return dbg
    dbg.forceHour = settings.forceHour
    dbg.hoursPerSecond = settings.hoursPerSecond
    return dbg
end function

' Menu index map. 0-4 are follow-local zones, 5-7 are fixed curves,
' 8-10 are the clock, 11 is credits (no registry write).
function aquariumChoiceSpec(index as integer) as dynamic
    if index = 0 then return { kind: "lighting", lighting: "follow-local", zone: "hawaii" }
    if index = 1 then return { kind: "lighting", lighting: "follow-local", zone: "west" }
    if index = 2 then return { kind: "lighting", lighting: "follow-local", zone: "mountain" }
    if index = 3 then return { kind: "lighting", lighting: "follow-local", zone: "central" }
    if index = 4 then return { kind: "lighting", lighting: "follow-local", zone: "east" }
    if index = 5 then return { kind: "lighting", lighting: "always-day" }
    if index = 6 then return { kind: "lighting", lighting: "always-night" }
    if index = 7 then return { kind: "lighting", lighting: "cycle-20" }
    if index = 8 then return { kind: "clock", clock: "off" }
    if index = 9 then return { kind: "clock", clock: "12" }
    if index = 10 then return { kind: "clock", clock: "24" }
    if index = 11 then return { kind: "credits" }
    return invalid
end function

function aquariumAppVersion() as string
    ver = ""
    try
        ai = CreateObject("roAppInfo")
        if ai <> invalid then ver = ai.GetVersion()
    catch e
        ver = ""
    end try
    if ver = "" then return "Melly's Oceanarium"
    return "Melly's Oceanarium v" + ver
end function

function aquariumCreditsLine() as string
    return "[aquarium] credits: clean-room open-source BrightScript (MIT). Photos CC BY: Pauline Walsh Jacobson, Thomas Irvine, Rickard Zerpe, Andreas Maerz, Brian Gratwicke; 3D/reef: Smithsonian CC0, Poly Haven CC0, Sketchfab CC BY 4.0, FLMNH UF:FISH:4456. See NOTICE.md."
end function

function aquariumCreditsLines() as object
    return [
        aquariumAppVersion() + " - Clean-room open-source Hawaiian reef screensaver (MIT License).",
        "No third-party screensaver code or assets are used. Zero telemetry, ads, or data collection.",
        "Direct-2D Fish Photos (Wikimedia Commons):",
        "  Spotfin butterflyfish: Pauline Walsh Jacobson (CC BY 4.0)",
        "  Milletseed butterflyfish: Thomas Irvine (CC BY 4.0)",
        "  Pyramid butterflyfish & Clown wrasse: Rickard Zerpe (CC BY 2.0)",
        "  Flame angelfish: Andreas Maerz (CC BY 2.0)",
        "  Pink maomao: Brian Gratwicke (CC BY 2.0)",
        "3D Studio Sculpt & Reef Photogrammetry Sources:",
        "  Fish sculpts: arwenrivendell, MTSUichthyology, SammyCAnimation, Dsanchez13 (CC BY 4.0)",
        "  Coral & rock scans: Smithsonian Open Access (CC0), Poly Haven (CC0),",
        "  Digital Atlas of Ancient Life (CC0), Sketchfab coral contributors (CC BY 4.0)",
        "  Tang anatomy ref: FLMNH UF:FISH:4456 (MorphoSource, non-commercial free distribution)",
        "  Garden eel (parked): Marco Almbauer (Public Domain). Full list: NOTICE.md."
    ]
end function

function aquariumSettingsItems() as object
    return [
        { title: "Follow local sun - Hawaii", desc: "Real Hawaiian daylight curve (21.31 N, 157.86 W)" },
        { title: "Follow local sun - US West", desc: "Pacific coast daylight curve (34.05 N, 118.24 W)" },
        { title: "Follow local sun - US Mountain", desc: "Mountain daylight curve (33.45 N, 112.07 W)" },
        { title: "Follow local sun - US Central", desc: "Central daylight curve (41.88 N, 87.63 W)" },
        { title: "Follow local sun - US East", desc: "East coast daylight curve (40.71 N, 74.01 W)" },
        { title: "Always sunlit day", desc: "Hold the reef at bright noon sunlight" },
        { title: "Always serene night", desc: "Hold the reef at calm 22:00 moonlit twilight" },
        { title: "20-minute full-day cycle", desc: "Experience dawn, noon, dusk, and night every 20 minutes" },
        { title: "Clock off", desc: "Hide the wandering corner clock" },
        { title: "Clock 12-hour", desc: "Show the wandering corner clock in 12-hour AM/PM format" },
        { title: "Clock 24-hour", desc: "Show the wandering corner clock in 24-hour format" },
        { title: "About and credits", desc: "View version, privacy notice, and photo/3D attributions" }
    ]
end function

function aquariumIsChoiceActive(index as integer, current as object) as boolean
    if current = invalid then return false
    spec = aquariumChoiceSpec(index)
    if spec = invalid then return false
    if spec.kind = "lighting" then
        if spec.lighting <> current.lighting then return false
        if spec.lighting = "follow-local" then
            return spec.zone = current.zone
        end if
        return true
    else if spec.kind = "clock" then
        return spec.clock = current.clock
    end if
    return false
end function

function aquariumFormatItemLabel(index as integer, current as object) as string
    items = aquariumSettingsItems()
    if index < 0 or index >= items.Count() then return ""
    label = items[index].title
    if aquariumIsChoiceActive(index, current) then
        return label + "  [Active]"
    end if
    return label
end function

function aquariumStatusSummary(current as object) as string
    if current = invalid then current = aquariumSettingsDefaults()
    modeLabel = "Follow local sun (" + current.zone + ")"
    if current.lighting = "always-day" then
        modeLabel = "Always sunlit day"
    else if current.lighting = "always-night" then
        modeLabel = "Always serene night"
    else if current.lighting = "cycle-20" then
        modeLabel = "20-minute full-day cycle"
    end if
    clockLabel = current.clock + "-hour"
    if current.clock = "off" then clockLabel = "Off"
    return "Current: " + modeLabel + "  |  Clock: " + clockLabel
end function

sub aquariumWriteChoice(spec as object)
    if spec = invalid or spec.kind = "credits" then return
    sec = invalid
    try
        sec = CreateObject("roRegistrySection", "aquarium")
    catch e
        sec = invalid
    end try
    if sec = invalid then return
    try
        if spec.DoesExist("lighting") then sec.Write("lighting", spec.lighting)
        if spec.DoesExist("zone") then sec.Write("zone", spec.zone)
        if spec.DoesExist("clock") then sec.Write("clock", spec.clock)
        sec.Flush()
    catch e
        return
    end try
end sub

' Separate invocation from RunScreenSaver (Roku OS 16). Uses modern SceneGraph
' roSGScreen (components/SettingsScene.xml). When SceneGraph is absent (e.g.
' minimal brs-node unit zip), prints the credits summary and returns cleanly.
sub RunScreenSaverSettings()
    screen = invalid
    port = invalid
    scene = invalid
    try
        screen = CreateObject("roSGScreen")
        port = CreateObject("roMessagePort")
        if screen <> invalid and port <> invalid then
            screen.SetMessagePort(port)
            scene = screen.CreateScene("SettingsScene")
        end if
    catch e
        scene = invalid
    end try
    if screen = invalid or port = invalid or scene = invalid then
        print aquariumCreditsLine()
        return
    end if
    shown = false
    try
        scene.ObserveField("closeRequested", port)
        screen.Show()
        shown = true
    catch e
        shown = false
    end try
    if not shown then
        print aquariumCreditsLine()
        return
    end if
    while true
        msg = wait(0, port)
        mt = type(msg)
        if mt = "roSGScreenEvent" then
            if msg.isScreenClosed() then exit while
        else if mt = "roSGNodeEvent" then
            if msg.GetField() = "closeRequested" and msg.GetData() = true then
                exit while
            end if
        end if
    end while
end sub
