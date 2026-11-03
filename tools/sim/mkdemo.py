# Build the behaviors demo variant from var_demo (copied from the repo by mkvariant.sh):
# predator+prey species only, faster dash cooldown, on-screen event label (demo only).
import re, sys
p = '/workspace/aq-tools/var_demo/source/main.brs'; s = open(p).read()
i = s.index('function fishCatalog() as object'); j = s.index('end function', i)
body = s[i:j]; lines = body.split('\n'); out = []; k = 0
keep = ('"saddle wrasse"', '"parrotfish"', '"anthias"', '"yellow tang"')
while k < len(lines):
    L = lines[k]
    if L.strip().startswith('{ name:'):
        if any(x in L for x in keep): out.append(L + '\n' + lines[k + 1])
        k += 2; continue
    out.append(L); k += 1
body = re.sub(r'\},(\s*\n\s*\])', r'}\1', '\n'.join(out))
s = s[:i] + body + s[j:]
s = s.replace('dashCD: 6.0 + Rnd(0) * 14.0', 'dashCD: 2.0 + Rnd(0) * 3.0')
s = s.replace('p.dashCD = (14.0 + Rnd(0) * 20.0) * (1.4 - p.aggr)', 'p.dashCD = (3.0 + Rnd(0) * 3.0) * (1.4 - p.aggr)')
s = s.replace('{ name: "near", scale: 1.0, tint: &HFFFFFFFF, speed: 1.0, z: 30, weight: 40 }', '{ name: "near", scale: 1.0, tint: &HFFFFFFFF, speed: 1.0, z: 30, weight: 75 }')
s = s.replace('{ name: "mid", scale: 0.76, tint: &HDCEAF2FF, speed: 0.85, z: 22, weight: 35 }', '{ name: "mid", scale: 0.76, tint: &HDCEAF2FF, speed: 0.85, z: 22, weight: 25 }')
s = s.replace('{ name: "far", scale: 0.54, tint: &HA9C9DDFF, speed: 0.7, z: 9, weight: 25 }', '{ name: "far", scale: 0.54, tint: &HA9C9DDFF, speed: 0.7, z: 9, weight: 0 }')
a = '                            print "[aquarium] dash: "; p.art.cat.name; " -> "; best.art.cat.name\n'
assert a in s
s = s.replace(a, a + '                            ctx.demoMsg = "DASH: " + p.art.cat.name + " chases " + best.art.cat.name\n                            ctx.demoTTL = 2.2\n')
a = "    fpsFrames = 0\n    fpsMarkS = 0.0\n"
assert a in s
s = s.replace(a, a + '''    demoFont = CreateObject("roFontRegistry").GetDefaultFont(24, true, false)
    demoBm = CreateObject("roBitmap", { width: 1000, height: 40, AlphaEnable: true })
    demoBm.Clear(&H00000000)
    demoSprite = compositor.NewSprite(16, 8, CreateObject("roRegion", demoBm, 0, 0, 1000, 40), 61)
    demoLast = "-"
    ctx.demoMsg = ""
    ctx.demoTTL = 0.0
''', 1)
a = "        updateScenery(ctx, nowS)\n"
assert a in s
s = s.replace(a, '''        ctx.demoTTL = ctx.demoTTL - dt
        nS = 0
        for each ff in ctx.fish
            if ff.fear > 0.15 then nS = nS + 1
        end for
        msg = "demo  prey fleeing: " + stri(nS).trim()
        if ctx.demoTTL > 0 then msg = msg + "   " + ctx.demoMsg
        if msg <> demoLast then
            demoLast = msg
            demoBm.Clear(&H00000060)
            demoBm.DrawText(msg, 8, 6, &HFFFFFFFF, demoFont)
        end if
''' + a, 1)
s = s.replace('clockSprite = compositor.NewSprite(clockX, clockY,', 'clockSprite = compositor.NewSprite(W + 100, clockY,')
s = s.replace('            clockSprite.MoveTo(clockX, clockY)\n', '')
open(p, 'w').write(s)
print('ok')
