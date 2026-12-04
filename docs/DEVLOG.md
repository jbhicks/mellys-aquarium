# Building a Hawaiian reef for a Roku stick: the Aquarium dev log

*One long day, Monday, Nov 2, 2026, from 10:42 AM to about 8 PM Arizona time (MST) - and then five more days of it, as the tank went from math-drawn ovals to a photo-real reef with turtles, an octopus and a shark, and the reef itself learned to sleep.*

Joshua Hicks owns this project and is its art director. He tested every build on a real TV and sent back short, sharp feedback ("Atari-looking", "too hot pink", "that's OK for sunset"). The dev team wrote the code, generated the art and pushed builds to the Roku. This is the story of how the software grew, what went wrong, and what we learned about drawing a living reef on a $30 streaming stick.

All times are Arizona time (MST, UTC-7). Commit times come from `git log`; PR times come from GitHub. Numbers marked *(sim)* are from the brs-node simulator on the dev box. Numbers marked *(device)* were read from the debug console on Melly's Roku. When a number was never measured, this log says so.

---

## Contents

1. [The brief](#1-the-brief)
2. [Day zero: a procedural tank (v0.1–v0.4.0)](#2-day-zero-a-procedural-tank-v01v040)
3. [The reboot (v0.4.1, PR #1)](#3-the-reboot-v041-pr-1)
4. [The speed pass (v0.4.2, PR #2)](#4-the-speed-pass-v042-pr-2)
5. [Neon glow, and why it went away (v0.5.0–v0.6.1, PRs #3–#4)](#5-neon-glow-and-why-it-went-away-v050v061-prs-34)
6. ["Atari-looking": pre-rendered fish (v0.7.0, PR #5)](#6-atari-looking-pre-rendered-fish-v070-pr-5)
7. [A reef to swim through (v0.8.0–v0.8.2, PR #6)](#7-a-reef-to-swim-through-v080v082-pr-6)
8. [Diminishing returns on procedural fish (v0.9.0, PR #7)](#8-diminishing-returns-on-procedural-fish-v090-pr-7)
9. [Photo-real fish (v0.10.0, PR #8)](#9-photo-real-fish-v0100-pr-8)
10. [Photo plants that grow out of rock (v0.11.0, PR #9)](#10-photo-plants-that-grow-out-of-rock-v0110-pr-9)
11. [Caustics, and a wish list from Joshua (v0.12.0, PR #10)](#11-caustics-and-a-wish-list-from-joshua-v0120-pr-10)
12. [The TV that kept turning off (v0.12.1)](#12-the-tv-that-kept-turning-off-v0121)
13. ["Ombre" caustics and a brain for every fish (v0.13.0, PR #11)](#13-ombre-caustics-and-a-brain-for-every-fish-v0130-pr-11)
14. [The octopus, paid for with half a reef (v0.14.0, PR #12)](#14-the-octopus-paid-for-with-half-a-reef-v0140-pr-12)
15. [Cleaning station and feeding (v0.15.0, PR #13)](#15-cleaning-station-and-feeding-v0150-pr-13)
16. [Territory, hiding, and the real sun (v0.16.0, PR #14)](#16-territory-hiding-and-the-real-sun-v0160-pr-14)
17. [Rare visitors (v0.17.0, PR #15)](#17-rare-visitors-v0170-pr-15)
18. [Out with two: the octopus and the shark leave the tank (v0.18.0)](#18-out-with-two-the-octopus-and-the-shark-leave-the-tank-v0180)
19. [Version timeline](#19-version-timeline)
20. [Engineering lessons](#20-engineering-lessons)
21. [What's next](#21-whats-next)

---

## 1. The brief

Roku is retiring its built-in "Aquatic Life" screensaver (the SereneScreen Marine Aquarium classic) on Dec 1, 2026. Joshua wanted a replacement he owns outright, with no copyrighted art, that runs as a real system screensaver on the Rokus in his house. The main target was **Melly's Roku**: a Roku Streaming Stick Plus 3830R on Roku OS 15.3.4, plugged into an LG TV and powered from the TV's USB port. It is the slowest box in the house, so whatever runs well there runs well everywhere.

We had to work inside the classic 2D BrightScript API (`roScreen` + `roCompositor`). That was a choice: it runs on every Roku and in the open-source [brs-engine](https://github.com/lvcabral/brs-engine) simulator, so we could test on the dev box before every sideload. SceneGraph would have been the "modern" route, but it is heavier and much harder to simulate.

The art direction showed up early, in Joshua's words: **snorkeling in Hawaii**. The color should come from the fish, the coral and the plants, not from glow effects. Fish should come and go freely, swimming in from one edge and out the other the way they do on a real reef, rather than pacing in a glass box. Over the day that grew into a short list of preferences, which the [handoff doc](HANDOFF.md) collects.

## 2. Day zero: a procedural tank (v0.1–v0.4.0)

![The procedural tank, v0.4.x](devlog/01-procedural-v0.4.jpg)
*The procedural tank (simulator snapshot taken just before the v0.4.2 speed pass). Every fish is drawn on the device from ellipses, triangles and gradients.*

The first commit (10:42 AM) was a complete procedural tank:
- fish built at runtime from ellipses and triangles with `DrawLine` scanlines;
- bubbles, swaying seaweed made of line segments, a sand bed, light rays;
- a wandering clock.

In about an hour and a quarter it gained:
- **v0.2:** procedural species traits and population churn, so species come and go.
- **v0.3.0:** "3D-look" rendering: gradient bodies with a rim, a specular highlight, alpha fins, torpedo/disc/round body archetypes, fan/fork/lyre tails, eye shine.
- **v0.3.1:** hardening for out-of-bounds drawing coordinates.
- **v0.4.0 (11:58 AM):** Hawaiian species (yellow tang, anthias, parrotfish, raccoon butterflyfish, humuhumu, wrasse, moorish idol with a dorsal whip, puffer), pattern bands and eye masks, boids-lite schooling, a scatter response to big fish, and fish blowing bubbles.

v0.3.0 and v0.4.0 were sideloaded to Melly's Roku. That is where the first real problem appeared.

Some BrightScript lessons from this stage are now in [DEVNOTES](DEVNOTES.md):
- identifiers are case-insensitive, so a local `w` silently overwrites `W`;
- `DrawEllipse` isn't portable;
- `roDateTime.ToLocalTime()` takes no arguments;
- `(r*256+g)*65536` overflows a signed 32-bit integer, so colors have to be built with shifts.

## 3. The reboot (v0.4.1, PR #1)

About **15 minutes** into both v0.3.0 and v0.3.1, the Streaming Stick **hard-rebooted**. There was no BrightScript crash on the debug console (port 8085). The box just went down. Hardening the drawing in v0.3.1 didn't help.

We traced every `roBitmap`, `roRegion` and `roSprite` and found no strict leak: despawned fish called `Remove()`, and every reference was dropped. The problem was **texture churn**. Each new fish allocated two new alpha bitmaps, up to about 270×130 px at FHD, and a fish spawned every 1.5–5 s. Over 15 minutes that is hundreds of bitmaps allocated and freed in graphics memory, and we don't control when the firmware reclaims them.

The fix was a **bitmap pool**:
- fish art is shared per species × size bucket (4 buckets), ref-counted, with LRU eviction above 20 entries;
- churn went down: spawns every 4–10 s, lifetimes 50–100 s, a new species every 90–150 s;
- per-frame allocations were removed (school aggregates, the clock string);
- a `[aquarium] stats` line now prints on the debug console every 60 s with memory level and available KiB;
- the app listens for `roAppMemoryNotificationEvent` and flushes unused art when memory runs low.

That stats line became the most important tool of the whole project. Every later version added fields to it.

*Verification:* the PR text calls this "pending device verification." Later builds (v0.7.0 onward) ran on the stick well past the 15-minute mark: v0.7.0 ran 19 minutes before it was closed from the remote, and the watcher log shows long runs after that. So the reboot pattern did not come back. The Roku did restart once at about 1:56 PM, cause unknown. Another restart at 5:22 PM was the one Joshua was asked to do (see §12). We never ran a formal before/after A/B test on the reboot itself.

## 4. The speed pass (v0.4.2, PR #2)

The procedural tank cost about **580 draw operations per frame** at 1080p, because each seaweed strand alone was dozens of `DrawLine` calls. The speed pass rebuilt the frame:
1. **Render at 1280×720** and let the Roku scale to the panel. All layout already scaled off `H / 720`.
2. **Bake the seaweed** into 20-frame sway strips once at startup, then step sprites through them.
3. **Draw the background as an opaque blit** with alpha off, then `compositor.DrawAll()`. That is the pattern Roku's performance notes recommend.
4. **Make the clock a sprite** that is re-rendered once a minute, before `DrawAll()`.
5. **Add `fps` to the stats line.** The loop sleeps to about 30 ms per frame, so **33 fps is the ceiling**. That number became our performance target for every version after.

That brought the frame to about **50 blits**. This version also introduced the rule we followed for the rest of the day: **on Roku OS 16, never modify a bitmap after it has been drawn**. Any change goes into a *new* bitmap.

## 5. Neon glow, and why it went away (v0.5.0–v0.6.1, PRs #3–#4)

![v0.5.0 neon glow](devlog/02-neon-glow-v0.5.jpg)
*v0.5.0: species-matched neon halos and drifting glowing plankton.*

v0.5.0 tried a "neon" look:
- elliptical halos behind every fish in a hue matched to the species;
- 54 drifting plankton specks and 6 soft orbs that twinkle;
- everything baked once with non-overlapping `DrawRect` scanline rings, so each pixel is written exactly once.

The same PR fixed a "thin tank": the new slower spawning had dropped the population to about 5 fish. The fix made non-schooling fish **turn around at the edges** until they aged out, and spawned faster when the tank was low.

v0.6.0 added the **day/night cycle** from local time:
- dawn, day, sunset and night palettes blended with smoothstep;
- a moonbeam at night, dimmed fish, and glow strongest at night;
- the background is **double-buffered**: the back buffer re-renders one 48-row band per frame, then swaps with the front;
- a light bucket bakes dimming into new fish bitmaps.

![v0.6 day/night phases](devlog/03-day-night-v0.6.jpg)
*v0.6.0 phases from simulator builds pinned to an hour: dawn, day (top); sunset, night (bottom).*

Then came Joshua's first major art call. The neon halos were not what he wanted. The reef should look like **snorkeling in Hawaii**: color from the fish and coral, not glow. He also didn't like fish turning around at the edges. They should **come and go freely**. So v0.6.0 reverted the edge turning (fixing the population with livelier respawn instead), and **v0.6.1 removed the halos and neon orbs**. Daytime particles became faint neutral marine snow, and night got a sparse blue-green bioluminescent sparkle.

> Note: PR #4's description still talks about halo intensity per phase. That was v0.6.0. The v0.6.1 commit on the same branch removed them, so the PR body is stale.

## 6. "Atari-looking": pre-rendered fish (v0.7.0, PR #5)

Joshua's verdict on the procedural fish was blunt: they looked **"Atari-looking."** Drawing a fish from ellipses on the device is cheap, but no amount of gradient tuning makes it look alive.

So we moved the art offline. `tools/fish-render/` is a Python renderer (numpy, scipy, Pillow) that builds each of the 11 species as a shaded 3D-ish body with patterns, fins and eyes, and renders a **4-frame swim cycle**. The Roku only moves sprites and steps frames.

The first batch was too big on the TV. Joshua asked for smaller fish, so the sheets were downscaled to **75–150 px wide at 720p (about 6–12 % of the screen)**.

Two Roku facts shaped the format:
- **`roScreen` cannot mirror.** `DrawScaledObject` needs a positive scale, and `DrawTransformedObject` only rotates. So every species ships a right-facing sheet `_r.png` and a **pre-flipped** `_l.png`. (A fallback mirrors at load time with 1-px column copies, but it costs memory and startup time.)
- **Depth buckets instead of free scaling.** Each live species gets an *art set*: near (native), mid (0.76×, light water tint) and far (0.54×, blue-green tint, slower, lower z), in both directions. Sets are built in staged steps, one per frame. No bitmap is created per spawn, and at most **5 species are live** at once.

![v0.7.0 pre-rendered fish](devlog/04-prerendered-fish-v0.7.jpg)
*v0.7.0: pre-rendered sprites over the old procedural backdrop.*

This was the first build we watched continuously on the device: v0.7.0 ran **19 minutes** on Melly's Roku with no reboot before it was closed from the remote (2:25 PM). Around 2:30 PM we started a **watcher** on Joshua's Windows desktop (`roku-watch.ps1`). It polls the Roku's ECP every 30 s and logs which app is active, which later became important evidence (§12).

## 7. A reef to swim through (v0.8.0–v0.8.2, PR #6)

![v0.8.0 reef scenery](devlog/05-reef-scenery-v0.8.0.jpg)
*v0.8.0, the first pre-rendered reef: fish now swim between layers.*

A flat sand strip doesn't feel like a reef. v0.8.0 added a pre-rendered reef from `tools/fish-render/scenery/`:
- a background reef and rippled sand, **baked into the double-buffered background** so they cost no per-frame draws;
- a midground reef and left/right foreground outcrops as compositor sprites;
- swaying limu, sea grass and an anemone.

The draw order puts **far fish behind the midground reef** and near fish in front of it but behind the foreground rocks. That one change did more for depth than any shading. Each layer has its own night tint, re-tinted into new bitmaps one step per frame on a light change.

**Device: 33 fps at about 79 draws per frame** (2:46 PM).

Two polish passes followed the same afternoon:
- **v0.8.1:** lighter rocks with coralline, turf and sand dusting; lumpy lobe coral; whorled montipora; real sea fans; fuller anemone.
- **v0.8.2:** Joshua said the rocks looked **"AI generated."** We rebuilt the rock as **fractured lava shelves** with overhangs and undercuts, overgrowth that follows surface orientation, and corals grown *into* the rock rather than stuck on it. The anemone, which had been sitting on a strange platform, moved into a crevice as glass anemones. A **12-frame surge sway** loop replaced the old ping-pong.

![Rock rebuild](devlog/06-rock-rebuild-v0.8.2.jpg)
*Rock before/after the v0.8.2 realism rebuild (offline preview).*

**Device: v0.8.2 ran at 33 fps** (3:26 PM). Our own honest assessment at the time: at full screen the rock improvement was only moderate. Procedural rock has a ceiling too.

## 8. Diminishing returns on procedural fish (v0.9.0, PR #7)

![Fish realism pass](devlog/07-fish-realism-v0.9.jpg)
*Before/after of the v0.9 realism pass (offline renderer output).*

v0.9.0 pushed the procedural renderer as far as it would go:
- countershading, edge occlusion, blue-green water bounce, wet sheen;
- iridescence on the wrasse and parrotfish;
- fin rays that clear toward the edge, bigger eyes with catchlights;
- per-species fixes;
- a **6-frame** swim cycle (was 4).

**Device: 33 fps** (3:38 PM). The realism gain was real but **only moderate**. It was the clearest sign that the renderer itself was the limit.

## 9. Photo-real fish (v0.10.0, PR #8)

This is the version where the tank stopped looking like a game.

**The pipeline** (`tools/fish-photo/`):
1. For each species we pulled **real reference photos from Wikimedia Commons** (searched by scientific name; full list in [`tools/fish-photo/REFERENCES.md`](../tools/fish-photo/REFERENCES.md)).
2. With those as references, we **generated** one photoreal, exact side-profile image per species on a **solid key color** (magenta for most, green for the achilles tang and anthias). Prompts are in [`tools/fish-photo/PROMPTS.md`](../tools/fish-photo/PROMPTS.md).
3. **`cutout.py`** keys it out:
   - a quadratic fit of the background color;
   - a projection matte that gives soft edges fractional alpha, plus translucent fins;
   - color decontamination and despill;
   - a ~1 px feather.

   The generator returns a crimson-magenta of about `#C8147A`, not a pure `#FF00FF`, and the keyer was built to cope with that.
4. **`swim.py`** warps the still into a seamless **6-frame swim loop**:
   - a traveling wave that grows toward the tail;
   - caudal-fin foreshortening;
   - dorsal and anal fin flutter;
   - pectoral rowing for wrasse, parrotfish and puffer.

   It downscales with premultiplied Lanczos and applies a mild reef grade.

The sheets drop into the same format as v0.9, so the change to `main.brs` was just the version number. The zip got *smaller* (3.26 → 2.92 MB).

![Photo-real fish lineup](devlog/08-photo-fish-lineup-v0.10.jpg)
*v0.9.0 rendered fish vs v0.10.0 photo-real fish, at in-game size on the reef (top two rows) and at 2× (alternating rows below).*

**Device: 33 fps** (4:01 PM).

## 10. Photo plants that grow out of rock (v0.11.0, PR #9)

Next to photo fish, the low-poly procedural plants now looked fake. v0.11.0 replaced them with generated photoreal Hawaiian limu:
- Sargassum, Halimeda, Codium, Padina;
- Halophila-style sea grass;
- glass anemones (*Aiptasia*).

They are keyed with `cutout.py --no-fill`, so the gaps between fronds stay open.

What made them believable was **rooting**:
- every plant base is resolved against the rendered rock surface or a sand pocket;
- each base gets a contact shadow and is tucked behind a rock lip;
- static plants are baked straight into the rock layers.

The sway is a **base-anchored bend warp**: base pixels stay fixed, displacement grows with height^1.7, and there is lag along the fronds.

![Photo plants](devlog/09-photo-plants-v0.11.jpg)
*Before/after: procedural plants vs rooted photo limu.*

**Device: 33 fps** (4:24 PM).

## 11. Caustics, and a wish list from Joshua (v0.12.0, PR #10)

v0.12.0 added **animated caustics**: two tileable 320×184 Worley-ridge textures sliding at +7 and −11 px/s, so their overlap keeps changing.
- One layer lies on the sand under the mid reef; a fainter one lights the mid-reef rock faces.
- At night the sprites are removed and their bitmaps freed.

Plants that had ended up perched on coral heads moved to bare rock. The sway went to 16 frames for a smoother surge.

Joshua also handed over a wish list, which became **ROADMAP Phases 8 and 9**:
- **Creature variety:** eels, cuttlefish, seahorses, a baitfish ball, shrimp, hermit crabs, sea cucumbers.
- **Easter eggs:** a hook with bait, a **rainbow-haired mermaid**, a scuba diver with a photo flash, a treasure chest, a message in a bottle, a distant humpback, spinner dolphins, a rubber duck, a golden fish once a day.

![Caustics](devlog/10-caustics-v0.13.jpg)
*Caustics previews (offline blend; this is the crisper v0.13 version after the "ombre" feedback in §13).*

**Device: 33 fps** (4:45 PM). Memory was now near its ceiling: **scenery at 6002 KiB decoded**.

## 12. The TV that kept turning off (v0.12.1)

In the afternoon Joshua reported that **the TV kept turning off** (or going black) while the aquarium was supposed to be running. Since this is a screensaver for a TV that sits on all day, it mattered as much as any feature.

We worked through the suspects:
- **LG TV power settings.** Auto power-off and eco or no-signal timers can shut an LG TV down, so these were the first things to check on the TV.
- **USB power.** The stick draws power from the TV's USB port. If the TV cuts USB power when it idles, the stick goes down with it, which is the classic "Roku restarts by itself" symptom.
- **The Roku itself.** This turned out to be the main cause. The Roku's **own system screensaver** was set to **"Black."** Our app was a *private* screensaver, so it wasn't selectable as the system one. When the Roku idled, it ran its black screensaver instead of ours, and that looked exactly like the TV turning off.

**v0.12.1** set `screensaver_private=0`, so *Aquarium* now appears under **Settings → Theme → Screensavers** and can be the system screensaver. Joshua was asked to restart the Roku. The watcher's console log ends at 5:22 PM, which is when that restart happened. ECP on this LAN is in **Limited** mode (no `/query/apps`, no keypresses), so the remaining step, picking Aquarium as the screensaver, has to be done with the remote.

## 13. "Ombre" caustics and a brain for every fish (v0.13.0, PR #11)

Joshua's comment on the caustics was that the light on the sand read as an **"ombre"**: a long, soft gradient band rather than sunlight dancing on sand. v0.13.0 gave them a **short, soft fade-in** at the top of the band (smoothstep over the first 12 %) and **crisper, higher-contrast lines**, with the same textures and the same memory.

Then Joshua gave the go-ahead for the behavior work (*"ok get it done"*). Phase 7 part 1 was a **trait system**. Each species' row in `fishCatalog()` now has:
- size class, threat, dash, prey, aggression, boldness;
- school cohesion, preferred depth band, curiosity, diet.

One cheap steering model drives every fish:
- cruise toward a wandering depth target;
- schoolers cohere and align;
- prey flee a threat;
- saddle wrasse and humuhumu occasionally **dash** at prey ahead (and miss, so the prey bolts);
- the parrotfish scares smaller fish by size alone.

There is **no horizontal wall steering**, so fish still leave off-screen freely. Facing changes use the pre-flipped sheets with **0.45 s of hysteresis**, so nobody flickers left-right. That came to about 2 flips a minute in the simulator.

**Device: 33 fps** (5:46 PM).

## 14. The octopus, paid for with half a reef (v0.14.0, PR #12)

![Octopus states](devlog/11-octopus-v0.14.jpg)
*The he'e camouflaged at home A and B (left) and revealed (right), 2× crops.*

A **he'e** (day octopus, *Octopus cyanea*) lives on the front-right rock.

**Art.** Like the fish, it is generated from Commons references and keyed. It has a 6-frame crawl with a traveling arm-curl wave and a 4-frame jet.

**Camouflage** is the trick. `camo_A` and `camo_B` are baked offline from the *actual rock pixels* under each home, relit by the octopus's own relief. Most of the time you see a slightly lumpy rock. Every few minutes it **reveals**, crossfading to its display colors. Then it peeks and hides, crawls to the other home, or jets there mantle-first, and fades back to rock.

**Memory had run out**, so the octopus had to be paid for. The far background reef `bg_reef` went to **half resolution** (640×95) and is drawn back at 2× with bilinear filtering into the background bands. That saved **713 KiB decoded**, and you can't see the difference at the back of the scene. The octopus's display sheets load one PNG per frame only when a reveal starts and are dropped after (47 KiB idle, 329 KiB peak).

**Device: 33 fps** (6:15 PM). Joshua later **parked octopus polish** (the crawl is subtle and the homes are only ~90 px apart) in favor of new features.

## 15. Cleaning station and feeding (v0.15.0, PR #13)

![Cleaner wrasse](devlog/12-cleaner-wrasse-v0.15.jpg)
*The Hawaiian cleaner wrasse: on its plate-coral station, cleaning a convict tang (2× crops), and the cutout at 3×.*

**The cleaning station.** A Hawaiian cleaner wrasse (*Labroides phthirophagus*, endemic) dances on the plate coral. Every 25–50 s it picks a passing client. The client slows into a hover, and the cleaner darts over its gills, flank and fins, switching between in front of and behind the client by z order. At night the cleaner tucks under the plate and the station closes.

**Diet-driven feeding:**
- tangs and parrotfish peck at rock and limu spots;
- parrotfish leave a little sand puff;
- anthias pick marine-snow particles;
- every minute or two a drifting **food cloud** comes through and the anthias chase it.

**Device: 33 fps** (6:47 PM).

## 16. Territory, hiding, and the real sun (v0.16.0, PR #14)

**Territory and hiding.** Humuhumu and Achilles tangs now claim small zones above the reef heads and make short **chase-offs** at other species.
- Small anthias **hide** when a predator dashes, a chase-off happens, or the octopus reveals: they dive behind the mid reef (z 13, behind the reef's z 15), wait, and pop back out.
- Getting the demo to show any of this took two fixes. The zones were too low for intruders to pass through. And guards were chasing *each other*, so guards now ignore other guards and hiding fish.
- Graze spots moved to the sides of rocks, approached from open water, so a grazing fish no longer covers the rock it is pecking.

**Lighting** came from Joshua watching on the TV:
- **"Too hot pink, need more darker blues and purples."** The palette went deeper:
  - day water 1FA6D8 / 0B5FB0 / 05205A (was 22B8DC / 0E72BC / 032A56);
  - lavender dawn;
  - a new indigo **dusk** keyframe;
  - deeper night 15185A / 0B0B38 / 04031C;
  - an indigo night cast on scenery and fish.
- Then, on the sunset itself: **"that's OK for sunset."** So sunset kept its look.
- **Sunset ran late.** The old fixed hours (sunset 18:25–19:25) didn't match a November evening in Phoenix. The phases now follow the **real sunrise and sunset**, using a NOAA solar approximation from the day of year and a site latitude/longitude in the manifest (`aquarium_lat=33.45`, `aquarium_lon=-112.07`). Keyframes are placed around those times and recomputed when the date changes.

![Lighting v0.15 vs v0.16](devlog/13-lighting-v0.15-vs-v0.16.jpg)
*The same hours under the v0.15 (left) and v0.16 (right) palettes.*

**Device: 33 fps, and the console printed sunrise 6:47 / sunset 17:37** for Nov 2 in Phoenix (7:05 PM). Those matched the real times.

## 17. Rare visitors (v0.17.0, PR #15)

![Visitors](devlog/14-visitors-v0.17.jpg)
*The three rare visitors: honu, hihimanu, mano.*

Every 8–12 minutes (the first one after 4–8), something big passes through:
- **honu**, a green sea turtle (260×195, a synchronous front-flipper stroke). By day it may glide down to a reef top and **nibble** for a few seconds.
- **hihimanu**, a spotted eagle ray (320×161, a gentle wing flap with tip lag).
- **mano**, a whitetip reef shark (350×120, a smooth tail sweep). It is **more likely at night**, and prey fish give it a wide berth and hide.

Making the animations meant cutting and rotating parts of a single photo. The turtle's front flippers are cut with hand polygons and rotated around the shoulders, with the hole under the shell filled in. An early version had a **detached far flipper and specks** from a missing padding offset in the pivots.

**Memory is the hard part.** A visitor is about **1.2 MiB decoded**. The tank was already near its ceiling, so a visit works like this:
1. The **live species cap drops from 5 to 4**, and the species with the biggest art set is retired. Its fish swim off naturally.
2. The visitor loads only after that set is freed, or after 75 s.
3. Only the direction it is swimming is decoded.
4. The fish cap drops from 16 to 13.

In the simulator, the art total went from 8859 KiB before a visit to 9008 / 8455 / 8744 KiB during the turtle / ray / shark passes, with a 9709 KiB peak.

The first approach mirrored the art at load time, which doubled the peak, so we went back to pre-flipped sheets. Those only fit in the 3.5 MB zip because we **palette-quantized** them with libimagequant (and the heaviest plant sheet, `limu_a`, from 432 to 104 KB).

Other fixes along the way:
- the visitors first looked too small, so we regenerated them larger;
- they swam too low, so the y band moved to 10–32 % of the screen height;
- the turtle's first nibble spot was hidden behind foreground rock, so we moved it.

![Tank at v0.17](devlog/15-tank-v0.17.jpg)
*The tank at v0.17.0 (simulator, daytime).*

**Device:** v0.17.0 was installed on Melly's Roku at about **7:47 PM**. Its device fps is **not yet verified**, because another program on Joshua's desktop was holding the Roku's single-client debug console (port 8085) at the time. Simulator: 29–33 fps by day with visitors, 33 at night.

---

## 18. Out with two: the octopus and the shark leave the tank (v0.18.0)

*Tuesday, Nov 3, 2026. A working session, no pull request yet at the time of writing.*

Joshua called a stop to the storytelling: **"we need to remove the octopus and the shark asap and push that before continuing."** The he'e had never gotten its polish pass anyway (the crawl was subtle, parking had been noted on Nov 2), and the shark was the least-loved of the three visitors. Removing both:

- freed **~238 KiB of zip** (octopus sheets + both whitetip sheets; 3,401,823 -> 3,155,673 B), the octopus's ~370 KiB of decoded camo art, and the shark's transient ~1.9 MiB decode during a night visit;
- let the hiding behavior keep its "threat" hook (`cat.threat >= 1.0`) for a future big visitor, while all visitors currently trigger only the mild wide-berth path (turtle 0.25, ray 0.2);
- kept the octo\* functions in `main.brs` for reference but bypassed every call site: `initOctopus`, `updateOctopus`, `drawOctopus`, `octoScare` are no longer called, so `ctx.octo` stays `invalid` and the `octo=` stats fields go silent.

The visitor list is now honu and hihimanu. Turtle nibble behavior and ocean light passes are untouched. Version bumped to **v0.18.0** in the manifest, the start line and the docs (README features, ROADMAP statuses — which were also finally checked off through v0.17.0 — and the HANDOFF code map / budgets).

### 18b. The tang gets a real 3D body (v0.18.1)

Joshua's verdict on the flat sprites: *"the original aquarium's were more
lifelike"*. The difference, it turns out, is **not** the skin — it's that Jim
Sachs rendered SereneScreen from actual 3D geometry with one consistent
underwater light, so the fish deform, breathe and catch light instead of
sliding. The SereneScreen history backs this up: Sachs built fish in
LightWave, textured them with photos he shot himself, and rendered them in
C++ — and the licensed "Aquatic Life" on Roku still runs the same approach.

New pipeline `tools/fish-3d/` (all local, no AI generation):

1. **Sculpt**: download a CC-BY Sketchfab model (Sketchfab API token in
   Windows Credential Manager; `sketchfab_download.py 9c25121d…` pulls the
   565k-tri arwenrivendell yellow tang). It arrives as exporter chunk meshes;
   we merge them.
2. **Skin** (`prep_skin.py`): a CC-BY-SA Commons photo (Luc Viatour's yellow
   tang, black background) is silhouetted, *leveled* (column-wise spine fit),
   hole-filled (the photo's pupil would otherwise vanish into the fill) and
   then painted: a black pupil + catchlight over the measured socket ring,
   with a Sachs-style saturation/unsharp grade. The measured aspect and the
   eye-alignment padding are written to a sidecar JSON.
3. **Render** (`render_tang.py` in headless Blender 5.2): merge → auto
   nose/level orientation → planar side-projection UVs (with the eye-alignment
   v-scale 1/1.0755 and the *active* UV layer set — Blender kept sampling the
   GLB's empty UV layer until we fixed that) → underwater light rig (front
   sun key, top sun, blue-green bounce) → camera-anchored ortho → six swim
   frames where the spine wave (amplitude ^2.2 toward the tail) is combined
   with a **pitch lean** and a **yaw breathing** rotation about the vertical
   axis — the silhouette-width change is the single biggest "3D fish" cue we
   found. Rendered transparent at 2x (220x216), view transform "Standard"
   (Blender's default AgX desaturates everything olive).
4. **Sheet** (`make_sheet.py`): content is scaled to the old sheet's 106 px
   occupancy, left-padded 2 px, vertically centered, six cells into 660×108,
   mirrored in place for `_l`.

One debugging odyssey worth recording: for several iterations the renders
showed an eyeless, textureless gold fish while the flat unlit debug was
perfect. Cause: after merging, the mesh still had the exporter's empty UV
layer marked active, so every shader sampled one spot. `uvs.active = True`
fixed the whole thing at once.

### 18c. The fleet pass (v0.19.0)

With the pipeline proven, the same approach was run across the species that
have usable CC-BY geometry:

- **humuhumu**: an orange-lined triggerfish sculpt (MTSU ichthyology lab, CC
  BY) — the closest available body plan to the Hawaiian reef triggerfish.
- **parrotfish**: a stylized CC BY sculpt; also **inflated 60%** laterally to
  become the smooth **stripebelly puffer** (the only downloadable CC puffer
  is a porcupinefish, quills and all, which doesn't fit).
- **convict and Achilles tangs**: reuse the yellow tang geometry, reskinned
  from their own src images (both are Acanthurus-bodied).
- All skins come from the repo's own `tools/fish-photo/src/` chroma-baked
  profiles (magenta key, soft alpha with background un-mix so the silhouette
  edges show skin instead of pink halos, one-pixel mask erosion).

Two changes did **not** ship: the **moorish idol** and both
**butterflyfish** sheets were rendered, inspected in the tank, and
*reverted* — the spotfin butterflyfish sculpt lacks the idol's long nose and
trailing dorsal whip, and a skinned wrong-shape fish looks worse than the
v0.10 flat sprite. Those need proper geometry (custom sculpt or a
silhouette loft) rather than a skin. Same for the anthias, saddle wrasse and
cleaner wrasse, where CC-BY geometry doesn't exist at all: they are queued
for a procedural body loft from their own silhouettes.

The old v0.12-v0.17 "waiting on device fps" checklist in the ROADMAP was
also finally ticked through, and the pipeline tooling gained species config
(`fish_cfg.py`), species skins prep (`prep_fish_skin.py`), the generalized
renderer (`render_fish.py` with auto axis orientation — the longest axis is
the body, the thinnest the camera axis — auto leveling and nose detection),
and `make_fish_sheet.py` that rebuilds each sheet to the species' existing
engine cell size and content box so `main.brs` never learns the art changed.

### 18d. The last six fish: procedural body lofts (v0.20.0)

Six species had no CC-BY sculpt to merge (anthias, saddle wrasse, cleaner
wrasse) or a sculpt that couldn't carry the species' anatomy (the moorish
idol's long nose and trailing dorsal whip, the raccoon and ornate
butterflies). The answer is **loft_body.py**: the 3D fish body is *built
from the src silhouette itself* — thickness at any shell point is the
tanh-dampened distance-to-edge profile of the mask (a vectorized chamfer
distance transform, since Blender's bundled Python has no scipy), so bodies
inflate plump while fins and the idol's dorsal whip stay paper-thin with no
hand segmentation. The mesh's (up-left) silhouette *is* the src art, so the
planar skin projection maps pixel-perfect by construction: the eye, mouth
and pattern land exactly where the src art drew them. Every species gets a
`thick` factor (the idol 0.9, the puffer 1.7) and the same spine-wave +
pitch-lean + yaw-breathing swim.

Debug lessons recorded along the way: a first loft pass had thickness left
in mask-pixel units (fish 20x too fat relative to length, breaking the
breathing frames) and the frame contact sheet looked like a school of
warped slivers; fixing the px→world conversion with `px2world = L/cw`
restored proportion. A flat unlit debug mode (FISH_FLAT=1 on
`render_fish.py`) separates geometry/UV problems from lighting problems —
worth keeping in the tool kit.

That completes the fleet: **all 11 species plus the cleaner wrasse are now
real 3D-geometry fish** rendered by one pipeline (7 from CC-BY sculpts,
5 from procedural lofts of their own art — with the yellow tang's geometry
 doubling for the convict and Achilles skins). The v0.10 photo-splice
sheets remain in the repo for reference under git history.

### 18e. Turn-through animation (v0.21.0)

Watching the tank side by side with the SereneScreen original, the last
honest tell was that our fish **card-flipped**: one frame they faced left,
the next right, nothing between. Sachs' fish pass through their turn in 3D
- the silhouette narrows as the nose swings toward or away from the viewer
- and that single cue does a lot for the "real fish in a real tank" read.

So: `render_fish.py --turn` renders three yaw poses per species (28, 58 and
85 degrees about the vertical axis; the lighting re-falls over the body for
free since the sun lives in world space), `make_turn_sheet.py` packs them
into `turn_<species>_{r,l}.png` sheets at the species' existing cell size,
palette-quantized (the first build blew the 3.5 MB budget at 3.67 MB; the
quantize pass brought it back to ~3.25 MB). Engine side, a lazy
`turnArtFor()` cache loads and mirrors each species' turn sheet the first
time it is needed (species missing art just keep card-flipping), and on
every facing flip the fish plays the three poses over ~0.21 s before
handing back to the swim cycle on frame 0 of the new heading. All 12
species have turn art.

### 18f. The fish swam backwards (v0.21.1)

Joshua caught it in one line: **"all the fish are now swimming backwards."**
He was right, and the bug was in the art, not the engine.

The repo's convention, set back in `tools/fish-photo/swim.py` and recorded in
`PROMPTS.md`, is that source art faces **right** and the `_r` sheet is saved
**unmirrored (nose right)**. The new 3D renderer orients each mesh nose-to-−Y,
which reads as nose-**left** on screen, and the sheet maker was writing that
render straight into `_r` — so every species rebuilt through the 3D pipeline
was mirrored. The engine maps `face = 1` (moving right) to the `_r` sheet, so
the whole 3D fleet swam tail-first while the older visitor art looked fine.

The fix is deliberately boring: `fix_facing.py` swaps every `_r`/`_l` pair in
`images/fish` (turn sheets included), and `make_sheet.py` / `make_turn_sheet.py`
now save the **mirrored** render as `_r` so regenerated sheets are correct.
A turn-playback index bug went with it: the old code played the mirrored poses
`2 - tfi` when turning from left; it now plays the sheet matching the *old*
heading from pose 0 onward. Verified against the pre-3D art (both now face
right) and in the sim: edge fish face inward. Device: **v0.21.1, 33.1 fps**.

The swap exposed a second, subtler bug. Both sheet makers mirrored with a
whole-sheet `FLIP_LEFT_RIGHT`, which mirrors each cell **and reverses the cell
order**. On a 6-frame swim loop that plays the tail wave backwards (another
"swimming backwards" cue); on the 3-frame turn sheet it runs the yaw poses
85/58/28, so the fish widens instead of narrowing through the turn.
`fix_sheet_order.py` rebuilds every `_r` as a *per-frame* mirror of `_l` (which
is the renderer's own order), and the makers now use a `mirror_each()` helper.
Swim sheets stay RGBA on both facings so a turn does not change color quality;
only the turn sheets are palette-quantized.

Known small defect: the yellow tang's turn sheet has an opaque magenta fringe
(the fins' UVs sample the keyed background when the body yaws). It is a
skin/UV fix, not a facing fix, and is left for the next art pass. — fixed
in v0.22.0, see §18i: the whole fin set was magenta, and
`tools/fish-3d/fix_tang_turn.py` now hue-shifts those pixels to the fin
yellow.

The procedural bottom-dweller sheets (moray, garden eel, crab) that landed in
the v0.22.0 prep commit turned out malformed when rendered — the lofts collapse
to a wisp and the crab is a blob — so they were pulled from `images/fish` and
are not shipped. The generators and configs stay in `tools/fish-3d` for the
Phase 7 art pass.

### 18g. The stale local sim (v0.21.2)

After the v0.21.1 deploy, Joshua still saw backward fish in the **local**
aquarium. The art and engine were fine: the browser sim was serving its own
copy, `tools/sim/web/aquarium.zip`, which was still the **v0.21.0** build
(nose-left) because nothing copied `dist/aquarium.zip` into it. The TV had
v0.21.1. `tools/package.py` now syncs the web copy on every build, so the
local page can never silently regress to an older zip.

One real tail-first moment remained in the engine: the facing flip waited for
0.45 s of *sustained* reversal while the fish was already travelling the new
way, so every turn showed the fish backing up for almost half a second before
the turn animation started. The flip is now immediate when the fish is clearly
moving the other way (`|vx| > 14 * sc`); the 0.21 s turn lock still prevents
flicker. Verified in the sim by tracking a school across frames: nose follows
displacement. The Roku was offline when v0.21.2 was built, so the device deploy
is pending.

While trying to deploy, the discovery code at first matched the **Bedroom
Roku** (`192.168.1.244`, model 3820R2) because its name contains "Streaming
Stick 4K". That is a different box with developer mode off; Melly's Roku is
the **3830R** and was absent from the LAN entirely (it is USB-powered by the
LG TV, so it loses power when the TV is off). Discovery now keys on
`model-number == 3830R` (or a friendly name containing "Melly") and refuses to
target the 3820R2. `deploy_roku.py` also reports `developer-enabled=false`
with the on-device re-enable sequence instead of a bare curl failure.

### 18h. v0.22.0 / v0.22.1 — the reef goes quiet at night

The behavioral half of Phase 7's last item landed without new art. Before,
night was only a lighting change: the same fish swam the same speeds over
the same water, just dimmer.

The first attempt (v0.22.0) had each fish take a *bunk* at night and hold
station there. It looked wrong — at 23:00 the tank showed 12 parked sprites
and Joshua reported "all the fish are sitting still". Parking them was the
mistake: a frozen sprite reads as broken, not asleep, and side-view swim art
cannot sell a sleeping pose.

v0.22.1 keeps the *idea* (a night reef is a quiet reef) but drops the
parking:

- **The whole tank slows down.** Non-nocturnal fish cruise at 0.45x and
  aim for the bottom of their depth band, so they hug the reef line.
- **They keep swimming.** No fish ever stops; there is no new reversal
  logic, so the facing stays honest.
- **Schools spread out.** Cohesion and alignment are skipped at night
  (separation still runs), so a school fans out along the reef instead of
  moving as a ball.
- **The tail beat slows** to 0.35x for the calm fish, so they read as
  drifting rather than buzzing.
- **Two species keep their full pace** — anthias (planktivores feed on
  night zooplankton) and the puffer carry the new catalog trait
  `night: true`, so the tank always has movers.
- **The tank thins out**: the spawn cap drops from 16 to 12 at night.
- **Diurnal hunters stand down.** Predator dashes and territory guards are
  gated to daylight, so the night is quiet apart from the octopus, which
  was already nocturnal (it reveals far more often at night) and now has
  slow fish to creep up on.

Sim numbers (brs-node, real clock at 23:0x): `calm=9`, `nightfish=3`,
fps 32.9, art and sprite counts unchanged. Two screenshots 2 s apart differ
in 1.1% of the canvas, so the night is quiet but never static.

### 18i. The yellow tang's magenta turn fins

The "fringe" noted since v0.21.0 was much worse than a fringe: the tang's
turn poses had solid magenta fins, because rotating the sculpt exposes fin
polygons whose UVs fall outside the skin islands and sample the magenta
chroma background. Every turn flashed pink.

The fix is colour-only, in `tools/fish-3d/fix_tang_turn.py`: magenta and
salmon edge pixels are hue-shifted to the fin yellow while keeping
saturation, value and alpha, so fin shading and silhouette survive. 4,523
pixels per facing; the swim sheets are untouched (their UVs are fine), and
the fix does not apply to any other species — only the tang has the bleed.
It also shrank the two sheets by about 1.6 KB.

### 18j. v0.23.0 — the fish cast shadows on the sand

Watching the tank next to the SereneScreen original, the next honest tell
was that the fish read as **stickers pasted on the background**: nothing
tied them to the sand they swam over. Real underwater footage always has
the fish's shadow sliding across the sand below.

- `tools/fish-render/scenery/fish_shadow.py` bakes one PNG
  (`images/scenery/fish_shadow.png`, 650x48) holding five cells of the
  same soft ellipse at five alpha levels (0.62 / 0.44 / 0.30 / 0.16 /
  0.04).
- The engine picks the level by how high the fish is above the sand: a
  fish near the bottom casts a dark shadow, a high fish a faint one, and
  at night the faintest level is used because there is no sun to cast one.
- The shadow sprite sits at z 7: above the caustic layer (z 6), so it
  darkens the light playing on the sand, and below the mid reef (z 15),
  so the reef still hides the shadow where the reef is in front of it.
- Near and mid fish cast shadows; far fish are behind the reef and never
  reach the sand.

9.9 KB of art for the cue that makes the fish sit in the water. Zip
3,237,647 B.

Debug notes: the depth buckets are 0 = near, 1 = mid, 2 = far, so the
first attempt (`b > 0`) put the shadows on the far fish and none on the
near ones. A red test build proved the sprites were landing correctly on
the sand before the alphas were tuned.

### 18k. v0.24.0 — the light moves, and the magenta mystery solved

Two things came out of asking how the SereneScreen original manages to look
alive: the light in our tank never moved, and the tang's turn sheet still
flashed pink despite the v0.22.0 hue patch.

**Moving light.** The reef's shafts are baked into the background, so they
were frozen. The original's moved. First attempt: drift the ray
positions and re-render the background a band at a time. It worked (the
shafts visibly shifted) but cost ~1.4 fps in the simulator, because every
re-render is 15 bands of drawing.

Final approach: the shafts are their own sprites.
`tools/fish-render/scenery/shafts.py` bakes one PNG (570x560, 18.6 KB)
with three cells of the same soft leaning wedge — bright, dim, empty. Four
sprites drift across the water at 9 px/s, pick the bright cell in full
sun, the dim cell at twilight and the empty cell at night, and sit at z 35
(in front of the fish, behind the foreground rocks, so the light reads as
a volume between the camera and the tank). No background re-render, no
frame cost beyond four draws.

**The magenta.** The yellow tang's turn sheet flashed pink because its
*prepared skin* was missing: `render_fish.py` silently fell back to the
raw chroma-baked source photo, whose magenta background the fin geometry
samples. The guard is now in the renderer — a missing prepared skin is a
fatal error with the command to regenerate it, instead of a silent
fallback. The tang's skin was rebuilt with `prep_fish_skin.py` (aspect
0.6687) and its turn sheet re-rendered: a proper yellow tang in all three
yaw poses, zero magenta, and the hue patch is no longer needed for the
root cause.

**A scene-matched light rig** is now available as `FISH_RIG=scene` in
`render_fish.py`: the sun overhead (like the reef's shafts), a soft cool
fill on the flank instead of a studio key, and a warm bounce off the sand.
The v0.18.x studio rig is still the default; the fleet has not been
re-rendered with the new one yet.

### 18l. v0.24.1 — a fish that moves like a fish, and a facing bug caught

**Burst and glide.** A fish does not hold one speed for minutes; ours
cruised at a constant speed until it reached an edge. The cruise target now
breathes between 0.58x and 1.10x over about ten seconds. The factor never
changes sign, so the facing logic is untouched, and because the swim cycle
is driven by speed the tail beat breathes with the body. That single
change does more for "alive" than any new art.

**A slow fish fleeing a predator could swim backwards.** The facing flip
needed |vx| over 14 px/s, so a slow fish (the puffer cruises at 20) could
drift away from a predator while still showing its old facing — backwards
for as long as the flight lasted. The flee vector is the intent, so it now
counts: a fish with real fear turns to face its escape direction even
when it is slow.

**The fleet re-render came out backwards.** Re-rendering all twelve
species with the new rig produced twelve nose-LEFT sheets: the exact
"everyone is swimming backwards" bug from v0.21.1. The cause was
`make_fish_sheet.py` writing the two facings the other way round from
`make_sheet.py` — it saved the raw render as `_r` and the whole-sheet flip
as `_l`, while the engine loads `_r` and expects it to face right. The
sheet maker now writes `_r` as the per-frame mirror of the render (nose
right, frame order intact) and `_l` as the render itself.

`tools/fish-3d/check_facing.py` is the permanent guard: it compares every
`_r` sheet against the per-frame mirror of its `_l` sheet and fails if any
of them differ. All 24 sheets in the repo pass. `compare_sheet.py` builds
an old (git HEAD) vs new contact sheet per species, and `render_fleet.py`
re-renders the whole fleet and rebuilds both the swim and turn sheets.

### 18m. v0.24.2 — the fleet gets the reef's light, and a wet skin

The whole fleet was re-rendered with `FISH_RIG=scene`: the sun overhead
(where the reef's shafts come from), a soft cool fill on the flank
instead of a studio key from the camera side, and a warm bounce off the
sand. Before, every fish was lit like a portrait against a blue backdrop,
which is exactly why they read as stickers. Now the light agrees with the
water they swim in.

`FISH_MAT=1` adds the material pass:

- **Subsurface.** Our "fins" are the body's silhouette extended (the
  planar projection maps the whole mesh to one side photo), so thin
  geometry picks up the subsurface and the body barely does. The fins
  glow warm the way a real fin does when the sun is behind it.
- **Roughness breakup.** A wet body is not a uniform gloss. A noise
  texture drives the roughness, so the scales catch the light unevenly and
  the highlight breaks up instead of sitting as one plastic band.
- Specular dropped to 0.22 so it reads as wet skin, not chrome.

The light shafts were reworked at the same time: they now enter from
above the top edge of the frame as wide beams that fade with depth,
instead of starting inside the picture like plumes.

### 18n. v0.24.3 — bigger fish, and shadows that scale with them

The near depth bucket went from 1.0x to 1.22x. The sheets are unchanged
(the engine scales each bucket at art-set build time), so this is free in
zip terms, and the fish now read as animals in the tank rather than as
small cut-outs in a big empty water column. The cost is texture memory:
the near bucket's sheets are 1.5x the pixels.

`fish_shadow.png` now has two rows — a small one (130x48) and a big one
(196x66) — so a big fish casts a big shadow. The engine picks the row by
the fish's width and the alpha level by its height above the sand.

### 18o. v0.24.4 / v0.25.0 — a subtler clock, and a tail that lags

**The clock.** It was the most obviously "screensaver" thing left in the
frame; the original SereneScreen had no clock at all. Ours exists to stop
burn-in on the TV, so it stays and still wanders every minute, but it is
now 15 px instead of 26 px and drawn at 31% alpha in a pale blue that
sits with the water instead of on top of it.

**The caudal fin now trails the peduncle.** Our swim cycle bent the body
and swept the tail in step, so the fish read as a wave sliding through
itself. A real tail lags the body by a beat, and that lag is most of what
makes a swimming fish read as an animal with momentum. The renderer adds a
phase delay that grows through the last 14% of the body (0.13 of a cycle at
the fin tip). It is a small change in pixels — a few hundred per frame,
all of them in the tail — and the whole fleet was re-rendered with it.

### 18p. v0.25.1 — skin that is a surface, not a painted sheet

Two more things on the fish.

**Scale relief and mottling.** The body was a smooth painted sheet with a
broad soft highlight, which is what makes it read as a balloon. A fine
noise now drives a bump (so the highlight breaks into scale-sized glints
instead of one glossy band) and a slow noise drives a gentle mottle in the
base colour (so the skin is not flat). Both are material-only: no new
geometry, no new textures, no extra memory.

**The fin material, and why it is not in yet.** The plan was to give the
fins their own translucent, ray-striped material. The renderer now finds
the vertices whose UVs fall outside the painted body and pulls them back
onto the body edge so they take its colour instead of the chroma margin —
but with the *prepared* skin there is nothing outside: `prep_fish_skin.py`
fills the background with a body gradient, so the whole image is opaque
and no vertex reads as "outside". The prepared skin would have to keep the
keyed silhouette as a sidecar mask for this to work.

The deeper problem is that the fin geometry cannot be tagged: the CC-BY
sculpts arrive as nine unnamed chunks (`Object_0`..`Object_8`), so there
is no "dorsal fin" to attach a material to, and the only reliable test
would be geometric (thin sheets versus a thick body). That is real work,
and it is the honest remaining piece of the fin plan: **real fins need
their own geometry**, which is a mesh-builder job, not a material job.

### 18q. Why this cannot be real-time 3D (the platform, not the hardware)

Worth writing down, because it explains every design decision in this repo.

Roku's own Aquatic Life screensaver *is* real-time 3D. On Roku's developer
forum (2019) someone asked whether it was "just a video loop or a slick
combination of animated models and shaders", and a Roku engineer answered:
**"it's not a video. it's NDK app and available on the models with OpenGL."**
Sachs built the art from 3D geometry and photo textures, and Marine
Aquarium 3 was "re-written from the ground up as a full 3D environment".

So the hardware does it. What forecloses it for us is the developer
platform:

- **The NDK is partner-only.** Roku's C/C++ NDK is for the Netflix /
  YouTube / Amazon tier; Roku is "extremely restrictive" and ordinary
  developers "won't even get a response". A sideloaded dev channel is
  BrightScript / SceneGraph only - no GL, no shaders. Same forum, same
  thread: "we're a long ways off being able to access the GL rendering
  layer."
- **The screensaver API is tighter still.** `roVideoPlayer` and
  `roAudioPlayer` are on Roku's prohibited-components list for screensavers,
  and the docs say: "You should not create SceneGraph screensavers that
  require... video playback." So the obvious escape hatch - render a
  photoreal animation offline and play it as a loop - is closed too (and
  our 3.5 MB zip would not hold a meaningful loop anyway).
- Screensavers get no user input, run in their own BrightScript context,
  and Roku's certification says apps are "prohibited from overriding or
  interfering with Roku's system screensaver" - which Roku now ships
  itself, replacing Aquatic Life on Dec 1.

Therefore the only route to the original's look from here is to **bake its
techniques offline** and animate them with the compositor, which is what
this project does: real 3D geometry for every species, photo-projected
skins, one underwater light rig, caustics, drifting shafts, depth haze,
yaw-turn silhouettes, sand shadows, a lagging tail, scale relief.

Two gaps remain, and both are things real-time 3D gave the original for
free: the scene is a 2.5D painting rather than a 3D set with real
occlusion and parallax, and the motion is six frames per species rather
than continuous. Both are answerable offline: render the reef in Blender
with the same camera and rig as the fish, and spend texture memory on more
frames.

(For the record: there is a third path - WebAssembly C/C++ on Roku, which
a community project demonstrated - but it is a certification gamble, a
third-party dependency, and it would cost the "open, owned outright,
sideloadable" goal. Not recommended, but not hand-waved either. §18r
measures it rather than guessing.)

### 18s. Reverse-engineering the original: what Marine Aquarium actually is

Joshua's question was the right one: if the original drew 3D on this same
hardware, what exactly is it doing? Rather than argue, we took it apart.

**The target.** SereneScreen offers a free demo of Marine Aquarium from
their own site, and it has two builds. The `Crystal` build (the "wireframe"
edition that reveals the polygon skeletons) imports **DDRAW, DSOUND and
WINMM** - DirectDraw and DirectSound, no 3D API at all: a *software*
renderer. The real-time build, `MarineAquarium3.scr` (7 MB, Inno Setup
packaged), imports **`d3d9.dll` and `Direct3DCreate9`** - the original is
**Direct3D 9**, not OpenGL. (Roku's licensed port is the OpenGL ES one;
that is Roku's porting work, not the original's design.)

**The asset pipeline, straight out of the strings.** Their scene is
LightWave models exported as DirectX `.x` meshes - `Starfish.x`,
`SeaFan2.x`, `MorayEel.x`, `FeatherDuster.x`, `Gorgonia.x`, `Clam1.x`,
`Cave.x`, `Cavefloor.x`, `Barnacles.x`, `WhiteCoral.x`, `Shadows.x` - and
the string `// DirectX file: d:\fish\objects\bkgrnd.x` gives away the
authoring path.

**Animation is done with named mesh parts.** The binary carries mesh names
that describe the rig: `Mesh_SeaFanL` / `Mesh_SeaFanR` (the two halves of
a sea fan so it can sway), `Mesh_MorayOpen` / `Mesh_MorayEel` (a moray's
head and body), `Mesh_FeatherdusterRetr` (the retracted state),
`Mesh_Mantle1..3` (a clam's three mantle parts), `Mesh_Shadows`,
`Mesh_cavefloor`. So a creature is several meshes animated against each
other, not one deforming mesh.

**The light is a baked texture that scrolls.** `Lightplay.dds` is a
DirectDraw surface carrying the animated light, and the Crystal build also
carries `lightplaydist.x`, `tankdistance.x` and `bkgrnd.x` - a *distance
field of the tank*, used for depth-dependent effects (haze, caustics,
refraction). The Crystal build's mesh format has per-vertex colours
(`nVertexColors`, `MeshVertexColors`), so the body gradients live in the
geometry.

That is the technique list, and most of it we can and do re-create in our
own pipeline:

| Their technique | Ours |
|---|---|
| LightWave meshes, photo-projected skins | CC-BY sculpts + our own projected skins (v0.18-v0.25) |
| One consistent underwater light rig | done (v0.24.2) |
| Scrolling baked "light play" texture | our drifting caustics + light shafts (v0.12, v0.24.0) |
| Distance field of the tank for depth effects | our depth buckets and haze (v0.9) |
| Per-part meshes animated against each other | our analytic swim wave + caudal lag (v0.25.0) |
| Per-vertex colours for body gradients | our baked countershading (v0.9) |
| D3D9 / GLES real-time 3D | baked sprite sheets, because the Roku channel API exposes no GL (see §18q, §18r) |

The Ghidra decompile of `MarineAquarium3.scr` is next: the render loop, the
shader setup and the fish vertex animation, read from the decompiler
rather than guessed at. Toolchain, all in `tools/re/`: a portable JDK,
Ghidra 12.2 headless, `innoextract` (so we unpack the installer rather
than run it), and `strings_of.py` for the asset scan.

**The shaders, verbatim.** The real-time build assembles its shaders at
runtime, so the assembly source is sitting in the `.scr` as plain ASCII;
`tools/re/extract_shaders.py` pulls out five complete `vs.1.1` programs
(`tools/re/shaders/`). They answer the question directly:

- **There is no skinning.** The vertex shader does one `m4x4` by a
  "frame parts (eyes, fins)" matrix (`c12`) and a second by the view
  transpose. The body bend is already in the vertex buffer - the CPU
  animates the fish and uploads it. `Fishmove.vsh` is the name of the
  program that does that, not a GPU bone rig.
- **The light play is a projected texture.** Both fish shaders generate
  the light texture coordinate from the vertex's *world XZ*:
  `mul r0.xy, c24.x, r10.xz; add oT0.xy, r0.xy, c24.zw`. That samples
  `Lightplay.dds`, which is why the dappled light slides across every
  surface consistently, fish or reef. This is the technique that makes
  the original read as "one body of water" rather than sprites on a
  background.
- **Lighting is Lambert plus a half-vector specular** (`lit r4, r0` then
  `mul oD1, c1, r4.z`), with the light vector overhead (`dp3 r7, c20`),
  ambient added, clamped at 1. In shader_01 the normal's Y is even
  clamped to 0.25 (`min r7.y, r7.y, c0.y`) so upward-facing surfaces
  never go fully dark.
- **The background shader is the same light-play trick** on pre-transformed
  vertices, `dp3 r1.x, v3, c20` for intensity and `v0.xz` for the
  caustic UV. `FloorLight.vsh` does the floor, `Bubbles.dds` the same for
  bubbles.

So the original's "3D" is: CPU-deformed meshes, rigid sub-part matrices,
one projected caustic texture, Lambert + specular, D3D9. It is not doing
anything the Roku's BrightScript channel API can reach, which is why the
sprite pipeline remains the right answer for the Roku (§18q, §18r) - and
why the WebGL proof is the place to reproduce the technique properly.

---

### 18t. v0.26.0 - the fish swims for real (WebGL proof)

The GLB export works and the wave is live. `render_fish.py` now writes
`tools/fish-3d/build/gltf/<species>.glb` with the rest pose, one
`TEXCOORD_0` (the planar skin projection), and one `COLOR_0` attribute
carrying `fin_s`: `r` = fin membrane, `g` = body position 0..1. The GLB
is git-ignored (~33 MB).

`tools/webgl/` is a self-contained three.js scene served straight from
the repo (`python tools/webgl/serve.py`): the same light rig, a sand
floor, two scrolling caustic sheets, drifting shafts, a soft shadow, and
the fish swimming continuously. The swim wave is the identical formula
from the bake, in the vertex shader, so the live fish and the Roku
frames are the same animal:

    amp = 0.26 * ((s-0.16)/0.84)^2.2 * L
    x  += amp * sin(2pi(phi - 0.80s - lag))

The fragment shader also projects the caustic sheet by world XZ - the
same `oT0` trick the original uses (above). A `MeshPhysicalMaterial`
clearcoat gives the wet sheen, and the dorsal/anal/caudal membranes pick
up a warmer tint and ray striations from `fin_s`.

Verified in the browser at 1252x1672: no shader errors, 539,049 vertices,
UVs 0..1, four phase grabs show the tail and fin edges moving. The
portrait crop is only the test window; the framing is fixed vertically so
a 16:9 Shield fills the width.

**The fleet, live.** The same page now keeps five species in the water at
once, matching the Roku build's `maxLiveSpecies()`: yellow tang, convict
tang, achilles tang, humuhumu and parrotfish. The three tangs share the
one sculpt (and therefore one 33 MB GLB); only the skin changes, so the
convict's stripes and the achilles' black body/orange patch come from the
same geometry with a different `map`. Humuhumu (22 MB) and parrotfish
(2 MB) get their own exports.

Each sculpt arrives in its own unit scale, so `makeFish()` normalises by
measured body length before placing it: without that the humuhumu was a
speck and a tang filled the tank. Fish also differ in lane, depth, speed
and phase, and turn smoothly at the walls with a little bank.

The mid-ground reef strip (`images/scenery/mid_reef.png`) sits at z=-26 so
the fish read against coral rather than an empty wall. A 110-point bubble
column rises from the sand, and the HUD reports live fps so the Shield run
can be judged at a glance. A missing GLB is skipped rather than fatal, so a
fresh clone with only the tang still runs.

**Lofted species export too.** The GLB writer runs after
`loft_body.build`, so a procedural species needs no new code - just the
export command. The moorish idol came out at **1.8 MB** (10,776
vertices) against the tang's 33 MB, because the loft mesh is far coarser
than the sculpted one, and it joins the fleet as a sixth fish. It keeps
the species' tall dorsal fin and black/white/yellow bands; the fin
membrane tint from `fin_s` picks it out from the water.

Next on this branch: the rest of the lofted species (butterflies,
wrasses, puffer, moray), and the reef could become real geometry sharing
the fish rig.

**The fish swam backwards (again).** Verified from the GLB data:
`COLOR_0` `g` (= `s`, 0 nose) sits at the *maximum* Z on every sculpt
(tang nose mean Z = +4.6, tail = -8.1; same for humuhumu, parrotfish
and the idol). The exporter maps Blender's `-Y` nose to glTF `+Z`, but
`makeFish()` was rotating as if the nose were at `-Z`, so a fish moving
toward `+X` faced `-X` and swam tail-first. Fixed by turning the heading
target from ∓90° to ±90° in `makeFish()` and the turn logic; all six
species share the convention, so one sign flip fixes the fleet. The
error is easy to repeat - the comment now states the nose is `+Z` and
why.

**The horizon seam and the paving.** Three fixes landed together and
are worth recording because each was found by measurement, not eyeball:

- The cyan band across the middle was not the backdrop: it was the far
  edge of the floating caustic planes at 400 m. The caustics now live
  in the sand's own shader, projected by world XZ like the original's
  `Lightplay.dds`, with a distance fade - so they are part of the
  surface, take the fog, and cannot end on a plane edge.
- The far sand now matches the backdrop byte-for-byte at the horizon
  (`[12, 75, 110]` on both sides of the join). That took two things:
  the fog colour set equal to the backdrop's low gradient, and the
  backdrop's custom shader put through the same ACES tone map and
  sRGB output as the fogged sand. Without the output chunks the
  gradient could never meet the fog.
- The caustics themselves were too coarse and too strong (a net of
  plates over the whole floor) and the sand tile had been stretched
  6× by enlarging the plane without raising the repeat. The sheets
  are now thresholded to their bright filaments only, at a finer
  scale and 0.16 peak; the repeat went 7 → 32 to hold the tile at
  ~75 m. The reef strip's opaque bottom row is faded out with a
  `smoothstep` on `vUv.y` so it sinks into the sand instead of
  ending in a chamfered line.

`THREE.Clock` is deprecated in this three build, so the loop times
itself with `performance.now()` - no warnings. Verified in the
browser: 6 fish, 539,049 verts on the tang, no console warnings or
errors, and a staged grab shows every fish nose-first toward `+X`.

**Two skins were mirrored.** The triggerfish (`humuhumu`) exports with
`s` tail-first and its nose at `-Z`, opposite the other five, so it
needs `flip: true` in the fleet table: the heading sign is reversed
and the shader uses `1 - s`. The parrotfish is the opposite kind of
wrong: its geometry is fine but its skin is labelled `nose: left`
while the photo is nose-right, so the eye landed on the tail. It
gets `flipU: true`, mirroring `U` at load (`repeat.x = -1`). The
triggerfish's `_r` sheet faces the right way on the Roku, so this is
a GLB-export orientation difference, not a Roku bug - the proper
fix is to make the exporter emit one convention, for now the fleet
table carries the difference explicitly.

**The idol was blocky.** It is a procedural loft (`loft_body.build`
samples the photo mask on a grid), so its fins were staircase
silhouettes at `56×96`. The grid is now `224×320` (148k verts,
8.7 MB GLB vs 10k/1.8 MB), which smooths the fan edges to
sub-pixel. The same grid serves every loft species, so the next
butterfly/wrasse/puffer exports come out smooth too.

**Lifelike motion (v0.26).** The straight-lane ping-pong was the
weakest part of the scene, so the fleet now steers: a waypoint every
6-13 seconds around each fish's home range, limited turn rate, roll
banked into the turn (`-turnRate * 0.06`, clamped ±0.35 rad), pitch
from vertical velocity (±0.45 rad), burst-and-glide thrust
(1.3× power / 0.55× coast) with tailbeat rate tied to ground speed,
and repulsion from rock clusters and tankmates. Headings come from
the velocity vector (`yaw = atan2(vx, vz)`, flipped for the humuhumu),
so fish cut across the lanes, dive, and climb instead of levelling
down a line.

**Photogrammetry hero.** The low-poly corals alone still read
stylized against the photo-skinned fish, so the tank now spans one
real reef face: the VIVID REALITY CC-BY photogrammetry scan
(Sketchfab), decimated 3.5M → 120k faces by
`tools/webgl/decimate_reef.py` and spanning the width at z=-14.
It loads after the fish and reef kit; credit in CREDITS.md. It
runs dark (baked AO from the capture) — the stylized corals in
front and the Poly Haven boulders keep the palette honest.
The next step if it should go further is stitching several
scans into one wider face.

**Real reef (Polyfork kit, earlier).** The procedural pillows were placeholder geometry with no authored silhouettes. The WebGL scene now hotlinks
15 models from Polyfork's free coral-reef kit (commercial use, no
attribution required, hotlink-only license): encrusted boulders,
coral pinnacle, brain/mushroom/lettuce/bommie corals, staghorn,
table and pillar corals, the swim-through arch, sea fan, seagrass,
rubble and pavement tiles — 20 placements on an even `x ∈ [-16,16]`
× `z ∈ [-8,10]` grid at `1.8-2.9×` real-world scale. One palette and
one scale, so they belong together; real occlusion, so fish
genuinely go around and through (the arch). Reef loads after the
fish so the 19 GLBs don't contend on first paint. Credit in
`tools/fish-3d/CREDITS.md`. The Polyfork flat-shaded foreground items
are dropped (they read cartoonish next to the scan); the reef is the
scan hero plus Poly Haven boulders. This replaces the earlier layered-cutout
reef (ten `fg_*` planes, now removed): flat billboards could not
sell fish going *through* reef, so they are gone; fish ease to 55%
speed within 7 units of a 3D cluster instead.

---

### 18u. The reef stops being eldritch (WebGL, v0.26.1)

**The complaint.** The tank had real coral in the sense that it had
geometry, but it read as an eldritch mess: the photogrammetry heads were
dark brown lumps with turquoise cut edges, the "corals" were smooth
procedural pillows, and the sand was a bright plastic web. The fish, by
contrast, looked good - which made the reef worse.

**The coral kit.** Seven recognisable coral types are now authored in
`main.js` - staghorn, table, brain, sea fan, finger, mushroom and pillar
coral - with branches that knobble along their length, curl upward as
they grow and taper to a point. Each bommie is a rubble pile plus two to
four colonies, merged into **one vertex-coloured mesh**, so a whole
colony is a single draw call. The colour is painted *after* placement,
across the whole colony's height range, which removes the seam you get
when every branch is painted separately; a per-pixel noise mottle in the
shader adds polyp-scale detail. 23 bommies sit on the sand and on the
crests of the scan mounds, and 110 small colonies are scattered between
them in one merged mesh.

**Shells.** A CC0 scallop scan (Argopecten gibbus, Digital Atlas of
Ancient Life) was downloaded, decimated 288k -> 18k faces with
`decimate_reef.py` (which now takes `keep=1.0` to mean "decimate only,
don't crop"), laid flat by measuring its flattest axis, and cloned 18
times across the sand at varied scale, yaw and burial.

**The scan.** Cropping deeper (0.24 -> 0.34 of its height) and pulling the
saturation out of the capture took the turquoise sand and sky out of the
mounds, so they read as rock in green water instead of a beach. The
rubble aprons at their feet hide the cut.

**The striped fish that swam backwards.** The orange-and-white copperband
butterflyfish was moving tail-first with its eye on the wrong end. The
sculpt is loaded straight from Sketchfab, so `prepare()` re-axes it
(longest extent -> Z, tallest -> Y, thinnest -> X) and synthesises `aFish`
from the body axis - but its nose is at `-Z`, so the entry needs
`flip: true`, exactly like the triggerfish. The eyes were never
misplaced: the "eye" near the tail is the copperband's real false-eye
spot, and the true eye is at the snout.

**Fish that stopped being suspended robots.** The tailbeat was running at
0.16 cycles per second - one lazy wave every six seconds - and the
amplitude was fixed, so a hovering fish waved its tail as hard as a
fleeing one and every fish looked frozen on a rail. Now the beat rate
follows ground speed (`0.52 + 0.20*speed`, so ~1 Hz at cruise and ~1.6 Hz
in a chase) and the amplitude follows it too, via a new `uAmp` uniform.
Paths weave instead of running straight (an S-curve in y and z), the nose
leads into a turn, bank and pitch are smoothed rather than snapped to the
turn rate, and a grazing fish pecks at the coral it chose.

**Numbers.** 8 photogrammetry mounds + 23 coral bommies + 110 scattered
colonies + 18 shells + 22 boulders + 16-18 fish, at **184 fps** on the dev
box (GTAO included), so there is room for much more scenery.

---

### 18v. The reef is rebuilt from real coral (WebGL, v0.26.2)

**What was still wrong.** The coral kit was recognisable but the reef
around it was not: the hero was the VIVID REALITY photogrammetry capture,
and up close that capture is a *cloud of flying flakes*. Joining its 46
chunks and welding them (`tools/webgl/clean_scan.py`) showed why: it
breaks into **6,102 disconnected islands**, the largest holding 5,480
faces out of 120,000. It is not a coral head; it is a shattered shell of
one. That - not the colour, not the lighting - is what read as eldritch.

**So the capture is retired.** It stays in the tooling (`clean_scan.py`
can still join, weld, island-filter and hole-fill it) but it is no longer
in the scene, and the reef is built from things that are actually solid:

- a **boulder ridge** of Poly Haven CC0 rocks at varied heights across the
  mid-ground, which carries the structure;
- **ten real coral scans**, all CC BY, all photogrammetry of actual
  colonies: RISD Nature Lab's staghorn, brain and rose brain corals,
  CaptainObvious's Pavona coral and coral, Valery.Li's two fan corals, a
  soft-coral set, a coral piece, and Ben M. Ritt's reef outcrop. Each is
  normalised to a height (longest axis to Y, its own footprint centred,
  its base sat on the sand) and cloned with varied yaw, so the reef is
  genuine coral rather than an impression of one;
- the **authored kit** for the gaps, now denser: a bommie is a rubble
  pile, a rounded colony body and two to five colonies, painted with one
  colony-wide gradient so the branches do not show seams;
- **30 CC0 scallop shells** and marine snow.

**Finding the scans.** `tools/webgl/find_coral_scans.py` searches the
Sketchfab API for downloadable models and prints the CC0/CC-BY candidates
with their face counts and uids; `sketchfab_size.py` reports a download
size without fetching it. `decimate_coral.py` trims and decimates one -
its first version tried to cut the captured seabed off the bottom by
histogramming horizontal face area, and **deleted the colonies instead**,
because a coral's branches are full of small horizontal facets and the
"skirt" spike was never where the rule looked for it. The rule now only
cuts when the bottom of the model holds a *dominant* share of the
horizontal area, and otherwise keeps the whole colony.

**Cost.** The scene runs at **126 fps** with all of it loaded.

---


### 18r. The device finally ran v0.25.1 - and the platform got probed

**Device.** Melly's Roku came back on the LAN at `192.168.1.158` and
took the install first try. v0.25.1 runs there at **33.2 fps** (the cap),
with 13 fish across 5 live species, 97 sprites, ~10 MB of art, `memLevel
=normal`, `memLimitPct=2`, ~480 MB free, `gcOrphaned=0`. So the 1.5x
bigger near-bucket sheets cost nothing we can see - the cap still holds.

That is the first device-verified build since v0.21.1, and it clears nine
versions of backlog (v0.21.2 through v0.25.1) at once.

**Probing the platform.** Joshua asked whether we could reverse-engineer
how Roku's 3D OpenGL layer works, so the answer had to be measured rather
than argued. `tools/probe/` now does that, on the user's own hardware:

- `probe.py` installs a tiny channel that tries to create a list of
  components and prints the verdict. A component that does not exist
  raises a runtime error and ends the channel, so the probe prints "TRY"
  before each attempt and keeps a cursor in the device registry to resume.
- `bench.py` measures the interpreter's throughput and tries a video
  player.
- `video_test.py` takes video playback one step at a time.
- `check_install.py` / `console_dump.py` are the install and console tools.

The results:

| Probe | Result |
|---|---|
| `roScreen3D` | **does not exist** - the lead from the 2019 Roku forum post is a dead end |
| `roGLContext`, `roShader`, `roGLTexture` | **do not exist** |
| `roVideoPlayer` | exists, even in the screensaver context (but see below) |
| `roSGScreen`, `roCompositor`, `roAudioPlayer`, `roDeviceInfo` | exist |

So no 3D or GL surface is exposed to a channel on this firmware. The 3D
path is closed at the scripting layer, exactly as Roku's docs say; the
original's OpenGL app is a native binary we cannot ship or call.

**How fast is the interpreter?** A tight float loop runs at **675,675
iterations/second** on the 3830X (about 4M flops/sec). A software 3D
renderer needs roughly a million flops *per frame* at 320x180, so a
BrightScript renderer would manage about a frame per second, and
`wasm2brs` - which runs a WebAssembly interpreter *written in
BrightScript* - would be far slower again. That route is measured dead
for real-time, which is a much better answer than "probably too slow".

**Video.** Roku's screensaver rules say a screensaver "should not ...
require ... video playback", and `roVideoPlayer` is on the prohibited
components list. The component can still be created, but the modern API
is a content list, not `SetUri` - the simulator's type stub found the real
members in seconds. Even so, a streamed video loop would trade away the
live behaviours (population churn, day/night, reactions) that make the
tank feel alive, and the screensaver rules are against it.

**On the tools Joshua suggested.** REA (`morluto/rea`) is a real and
capable agent-driven reverse-engineering harness (Ghidra/Hopper/IDA plus
binary and traffic analysis) and is a legitimate way to study the
firmware on hardware we own. Its payoff for *this* project is small,
though: the thing we would learn is how Roku's renderer works, and we
still could not call it from a BrightScript channel. The one line worth
drawing is that our own art must stay our own - lifting Sachs' models or
Roku's assets out of their binaries would be copying, not re-creating,
and it would forfeit the whole point of an aquarium we own. The Roku
*simulator* turned out to be genuinely useful, in the opposite way from
expected: it is the fastest oracle for the documented API surface
(`roVideoPlayer`'s real members in one grep), which is exactly what you
want before touching the device.

**What about jailbreaking the box?** Joshua's next question: surely the
device itself can be reversed to run OpenGL. The technique exists - it is
called a jailbreak, and the best-known public one is **RootMyRoku**
(llamasoft), which gives a root telnet server on port 8023, the
low-level hardware developer mode and extra debug screens. It does not
apply here, for two reasons:

- It targets **RokuOS 9.4.0 build 4200 on Realtek-WiFi chips**. Melly's
  Roku reports `Streaming Stick Plus 3830R, software 15.3.4 build 2402` -
  six major firmware generations on, with the exploit class patched (a
  forensic teardown of a Streaming Stick 4K found no working current
  method).
- **It would work against us.** RootMyRoku deliberately blocks channel
  installs, firmware updates and all Roku server communication - and
  channel installs are exactly how the aquarium reaches a stick. It also
  defeats Roku's own check, which looks for that telnet service in the
  screensaver channel and un-roots the device.

So the practical answer for "full control on my own hardware" is: we
already have it for the *code* (a sideloaded channel runs under the dev
password, and we ship it in seconds); what we do not have is a GPU API,
and on 15.3.4 there is no non-destructive route to one. For real-time 3D
with our own art, the honest option is different hardware - the Shield in
the house runs Android, where a WebGL aquarium is straightforward and our
species and reef would port directly.

The full component sweep came back with **nothing 3D**: `roScreen3D`,
`ro3DScreen`, `roSGScreen3D`, `roGL3DScreen`, `roScene3D`, `roRenderer3D`,
`roGLRenderer`, `roGLRenderer3D`, `ro3DRenderer`, `roGLContext`,
`roGLContext2`, `roGL`, `roOpenGL`, `roEGL`, `roGLES`, `roShader`,
`roShaderProgram`, `roGLShader`, `roGLProgram`, `roGLTexture`,
`roGLTexture2D`, `roGLBuffer`, `roGLMesh`, `roMesh`, `roGeometry`,
`roVertexBuffer`, `roGPU` and `roHardwareGL` all fail to create. There is
no GL surface exposed to a channel on this firmware, under any name we
can find.

The finished sweep, for the record:

| Surface | Result |
|---|---|
| `roImageCanvas`, `roCompositor`, `roSGScreen` | **exist** - the only rendering surfaces there are: 2D |
| `roVideoPlayer`, `roAudioPlayer`, `roDeviceInfo`, `roAppInfo`, `roTimespan` | exist |
| 30 candidate 3D/GL names (listed above) | **all fail to create** |
| `roSGNode`, `roSGCanvas`, `roSGRectangle`, `roSGPoster`, `roSGText`, `roSGImage`, `roSGVideo`, `roSGAnimation`, `roSGScene`, `roSGGroup`, `roSGScreenStack`, `roSGLabel`, `roSGPanel`, `roSGPath`, `roSGShader`, `roSGRadialGradient`, `roSGMarkupList`, `roSGList` | all fail via `CreateObject` - expected, since SceneGraph node types are XML declarations rather than component factories |

### 18x. REA reads the whole engine - and the numbers settle the 3D question

With the platform verdict on the table (§18q/§18r), Joshua asked for the
original to be re-examined with **REA** (the reverse-engineer-anything
agent harness) - a fair check that the "port it" instinct was aimed at the
right wall. REA 6.8 pins Ghidra 12.1.x (hard version gate), so
`tools/re/fetch_ghidra_1214.py` lands a second, verified Ghidra beside the
12.2 one; `rea analyze` then indexed the 7 MB `MarineAquarium3.scr` headless
(**2,253 procedures, 5,356 strings, 6 segments**) into
`tools/re/rea/ma3-snapshot`, and every fact below is evidence REA returned,
not inference:

- **The asset store is the .scr itself.** `inspect-pe-resources` found 191
  PE resources: every mesh is an RC_DATA `xof 0303bzip` (zlib-inflated
  binary-token DirectX File), every texture a raw DDS resource. Total art
  payload: **0.74 MB of meshes, ~4 MB of DXT1/DXT3 textures** - the whole
  aquarium is lighter than one of our 34 MB fish GLBs.
- **The fish are tiny.** `tools/re/mesh_stats.py` (new) inflates the bzip
  streams (Microsoft's XFileCompress segments the deflate; the first 32 KB
  window covers every mesh header and the whole small rig) and parses the
  binary token stream: a fish is one `fishbody` (**185 vertices, 376
  faces**), a four-frame fin rig of 7-36-vertex parts, `eyes`, and a
  `fishbend` mirror - **~230-290 vertices and ~500 triangles per fish
  file**. Across all 73 meshes: **15,843 vertices / 4,182 triangles** for
  the entire aquarium - reef, all 23 species, clock, shadows, logo. Our
  WebGL scene draws ~8.07M triangles of fish alone. SereneScreen was three
  orders of magnitude under a budget we are blowing.
- **The animation rig is confirmed exactly:** the fish setup function
  (`0x41e450`, decompiled) looks up frames by name - `Wholefish`,
  `fishbend`, `Frame_leftfin/rightfin/leftlowfin/rightlowfin/eyes` - locks
  the vertex buffers and **copies the bind-pose vertex array into a CPU
  float array** (`malloc(count << 5)` - 32-byte vertices). The per-frame bend
  is `Fishmove.vsh` (vs.1.1, §18s). This is the "CPU skinning + one shader"
  design the WebGL branch already reproduces.
- **The scene loader** (`0x421290`) loads 30 named meshes through
  `IDirectXFile` (`d3dxof.dll!DirectXFileCreate` - confirmed import),
  compiles the five `.vsh` shaders with `D3DXCompileShader` and binds them
  with `SetVertexShader` - all stock D3D9, no custom rasterizer anywhere.
- **The fish set is catalogued in the binary:** 23 species strings from
  CopperBand Butterflyfish through Ochre Starfish (plus tang/gramma/eel
  resources - 33 fish-type mesh files in all), with a `FishSetList` /
  `CurrentFishSet` / `CycleFishSets` registry - the "fish sets" are the
  stock-aquarium community's name for exactly the variety feature we keep
  adding to. The roster, from the resource names: CopperBand, Clown
  Trigger, Picasso Trigger, French Angel, Threadfin Butterfly, Queen
  Angel, Forceps, Addis Butterfly, Blue Damselfish, Percula Clown, Flame
  Angel, Three-stripe Damselfish, Koran Angel, Regal Angel, Redfin
  Butterfly, Blue Ring Angel, Rock Beauty, Longfin Banner, Emperor Angel,
  Clearfin Lion, Volitans Lion, Squareback Anthias, Powder Blue Tang,
  Regal Tang, Purple Tang, Royal Gramma, Achilles Tang, Ochre Starfish,
  Moray Eel.
- **No GL exists in the binary to port.** The only 3D API is D3D9 -
  `Direct3DCreate9` plus vtable calls; no second rasterizer anywhere in
  2,253 procedures. Combined with the on-device probe (zero GL surfaces in
  the firmware), the two directions of the investigation now meet in the
  same place. And the measured engine sizes sharpen the arithmetic: even
  the original's ~15K-vertex / ~5K-triangle frame is ~1M flops of vertex
  math alone at 30 fps - BrightScript's measured ceiling is ~4M flops/s
  *total* (§18r), before any rasterization. The original's scale is
  reachable for a software renderer; the Roku's *interpreter* is not -
  the SoC, as §18y shows, is a different story, and the partner-only
  native SDK is the only door to it. ("Zero GL surfaces" above is stated
  of what the probe could reach - the channel API; §18y documents the
  GL stack the firmware keeps for native apps one layer below.)

Toolchain note: REA's `doctor`/`analyze` chain works against our portable
JDK 25 + pinned Ghidra (`GHIDRA_INSTALL_DIR=tools/re/ghidra-12.1.4`,
`JAVA_HOME=tools/re/jdk`); `rea search`/`xrefs`/`decompile` over the
snapshot is the fast loop. Evidence JSONs live in `tools/re/rea/`
(gitignored, regenerable from the scripts).

### 18y. "But Aquatic Life runs on this stick" - it does, and here is how

Joshua's challenge to §18q/§18x was right and worth chasing: *the original
runs on the same Roku stick - how can 3D be impossible?* The answer, now
documented from five independent sources, is that **Aquatic Life is a
native GL app, not a video loop and not a channel**, and its existence
proves the exact half of the claim the probe could not see:

- **Roku staff, on the record (2019).** In the developer-forum thread "How
  is Aquatic Life implemented?" (forum.developer.roku.com/t/8456), user
  `@NB` answers the question outright: *"the latter, it's not a video. it's
  NDK app avail on the models with OpenGL (… which i think is all current
  ones)."* The same thread is where the community (TJGMSD, 2024) documents
  the fish never repeating across a dozen cycles - a runtime simulation, not
  a baked loop.
- **It is SereneScreen's port.** SereneScreen's own FAQ (serenescreen.com/faq.html)
  lists "Roku" as a platform: *"The default ScreenSaver on all Roku 4K
  streaming devices."* Same aquarium engine, recompiled as a native Roku
  build and published under Roku's store ID 123095 (dev credit "Roku", the
  $80k/yr exclusive licence Ars Technica documented being withdrawn - which
  is why it dies Dec 1, 2026).
- **Melly's stick is a 4K Roku.** The Streaming Stick Plus 3830R *is* one
  of the "4K streaming devices" the support pages gate Aquatic Life to:
  4K60/HDR10 output, 1 GB RAM, quad Cortex-A55 (the firmware's WiFi driver
  string says `amlogic`). Checking **Settings → Theme → Screensavers** on
  the stick will show it.
- **The platform's own spec sheet says GL.** Roku's hardware documentation
  gives every current and updatable player an "Accelerated Graphics API" of
  **OpenGL ES 2.0** (developer.roku.com/dev/docs/hardware). The GL stack is
  in the firmware - for whoever can reach it.
- **Who can reach it: the NDK, and (formerly) the IDK.** The NDK is the
  partner-only native SDK - Roku staff said so publicly in 2011: *"required
  for games that need OpenGL … not publicly available"*, NDA via
  partners@roku.com. The consumer-facing replacement, the **IDK** (2021),
  shipped literal `samples/gles2` - C/C++ EGL/GLES2 apps sideloaded as
  `squashfs.bin` - and was **deprecated in May 2023**, with launches blocked
  by the September 2023 OS update, the downloads removed, and the supported
  list (Express 4K/4K+, Stick 4K/4K+, Ultra LT, Ultra) never including the
  3830R in the first place.

This does not overturn §18q/§18r - it *is* what they measured, from the
other side. The probe found **zero GL surfaces exposed to the channel API**;
Aquatic Life lives one layer down, in native code no sideloaded channel can
link against. The two statements are consistent, and the corrected
formulation is: **the platform can render real-time 3D - the channel API
cannot ask it to.**

It also recalibrates §18x's arithmetic. The "~4 MFLOP/s" ceiling is
BrightScript's interpreter, not the SoC: the same quad-A55 running native
C executes two to three orders of magnitude more per second, and the
original engine - 15.8K vertices, 4.2K triangles per frame, designed for
2005-era Windows PCs - is a rounding error on that chip. Aquatic Life
running on Melly's stick is the existence proof: **the technique is
reachable in principle, and unreachable in practice for us**, because the
only door to it is a partner NDA (or the dead IDK), neither of which can
ever become the product. That is the honest full answer to "why can't we
have it": the hardware was never the wall; the packaging was. The WebGL
branch is therefore exactly the right place for the 3D aquarium, and the
Roku channel stays the baked-art product.

`tools/re/query_device.py` (new) is the authenticated device-query script
this section needed: digest auth with the deploy password reaches
`/query/device-info`; the app list itself is blocked because the stick
runs ECP in *limited* mode (Settings → System → Advanced → ECP, set to
"full", to enumerate installed channels remotely).

**Community evidence from the forum/Reddit/code sweep (2026-11-08).** The
communities that actually built 3D on Rokus leave a precise paper trail:

- Native GL apps existed and are still readable as code. The IDK era's
  `cdoty/SuperPlayExtended` is a full GLES2 sprite engine for Roku -
  `Src/Roku/SystemDisplay.cpp` is textbook EGL on the box:
  `eglGetDisplay(EGL_DEFAULT_DISPLAY)`, `eglBindAPI(EGL_OPENGL_ES_API)`,
  32-bit/16-depth `eglChooseConfig`, `eglCreateWindowSurface`, ES-2
  `eglCreateContext`, `eglSwapInterval(1)`. `Matt-Moores/Roku_IDK_shaders`
  shipped 28 shadertoy-style GLES2 fragment shaders as sideloadable
  `idk_*.squashfs.bin` apps (they worked on Roku Ultra, failed on the 4K
  stick - the GL drivers differ per SoC). IDK itself was a ~165 MB tarball:
  `arm-roku-linux-gnueabi` GCC 10.3 cross-toolchain plus
  `platforms/Roku4/include` EGL/GLES2 headers, building squashfs apps with
  a `main.brs` stub + manifest (`persist_quota`, max 50 MB).
- The IDK's death is verified by both sides. Roku staff (RokuBen, 2023):
  IDK is gone from OS 12.5 up; r/RokuDev's "IDK Fork" thread (Nov 2023)
  asking for preserved tarballs got nothing. Melly's 15.3.4 is many gates
  past that, and the 3830R was never on the IDK-supported list.
- C++ on a shippable Roku today = `MotleyCoderDev/wasm2brs` (alive into
  2025): any C/C++/Rust -> WebAssembly -> transpiled BrightScript. It ran
  DOOM ("slow, tiny resolution, but interactive") and a Duktape JS engine -
  but the output is BrightScript, so the §18r 4 MFLOP/s interpreter
  ceiling applies; fine for fish physics, hopeless for rasterizing a reef.
- Community consensus on the store screensavers matches ours exactly:
  r/Roku, on why nothing else looks like the aquarium: *"That was
  developed with the NDK with OpenGL and other screensavers and channels
  are developed with the BrightScript SDK."* The beloved homebrew benchmark
  (`lvcabral/Prince-of-Persia-Roku`, maintained through 2025) is pure
  BrightScript sprite blitting - our own technique.
- Two useful doors found in Roku's own **archived SDK docs**
  (sdkdocs-archive.roku.com): `roDeviceInfo.GetGraphicsPlatform()` returns
  `"opengl"` vs `"directfb"` - an official way for a channel to detect the
  GL-backed renderer - and SceneGraph's `MaskGroup` plus arbitrary-angle
  node rotation are documented GL-platform-only features. Roku's 2011
  release notes state the policy verbatim, and it has never changed:
  *"many such issues to work through before we can expose low level
  OpenGL interfaces in a secure manner."*

---

## 18z. "Our own NDK": the revndk project and where the raw material actually is

If the only wall between us and a real 3D aquarium is one software gate -
a firmware check that refuses non-Roku ELFs since OS 12.5 - then the
archaeology question becomes: *could we document and rebuild that gate's
API ourselves, from the outside, with REA?* That is now `tools/revndk/`,
a project with a charter, a boundary list, and its first phase-0 survey
done the same day.

The charter (see `tools/revndk/README.md` for the full text): deliverables
are an API inventory recovered from real binaries, the `squashfs.bin`
package format, a cross-toolchain recipe, and a writeup of exactly how
firmware refuses IDK apps. Boundaries are explicit: no DRM or
content-protection circumvention, no Roku-copyrighted code, clean-room
redeclarations only - and the honest premise that even a perfect result
could not become the store product, because a native binary cannot ship
through the Channel Store. It is a science project aimed at the WebGL
branch and our own understanding, and it must be said out loud so it
never needs to be discovered later.

Phase 0 asked "what official raw material exists?" and the answer is
surprisingly concrete. Roku still publishes **open-source firmware drops**
at `roku.com/ossfiles` - v9.4.0 through v15.2.0, which covers our stick's
whole generation. The page is a JS app with no links in its HTML; behind
it sits an unauthenticated JSON API
(`/ossfiles/api/1.0/getFilesInfo?folderPath=...`) and a public S3 bucket
(`roku-oss-prod.s3.amazonaws.com`, object GETs open, bucket listing 403).
`tools/revndk/roku_oss.py` wraps all of it (`ls` / `urls` / `get`). Each
drop is `MANIFEST.txt` + `licenses/` + `sources/*.tar.zst`, generated by an
internal TeamCity job (`FirmwareTools_OssExportR1300` - the v15.2.0
folder's manifest still carries a "v15.0.0" header dated 2026-06-12).

The survey verdict, though, is a negative result worth logging: **the
official OSS drops contain only third-party GPL packages** - ffmpeg,
busybox, libyuv, freetype and friends. We checked three platforms in
v15.2.0 (Stick 4K 2019, Ultra 2020, TV Damon): 50-52 packages each, zero
kernel, zero u-boot, zero Roku-proprietary code. The graphics stack - the
windowing compositor, the EGL/GLES wrapper, the screensaver host, the
IDK-gate check - is exactly what Roku does *not* release, and the legacy
OTA hosts are gone (`theroku.com` is parked; `updates.rok.com` does not
resolve). So the GL stack cannot be downloaded from Roku; it has to come
from binaries that already exist.

Which they do: the IDK-era samples are still public
(`Matt-Moores/Roku_IDK_shaders` ships sideloadable `squashfs.bin` shader
demos; `cdoty/SuperPlayExtended` is a complete GLES2 engine with Roku EGL
init in source). Those ELFs are the phase-1 REA targets - DT_NEEDED lists,
symbol tables, squashfs layout - and an IDK toolchain tarball, if one
survives anywhere (Wayback, firmware mirrors), would collapse most of the
project in one download. Hunting those two things is the next commit.

---

## 18aa. The NDK, measured: seven Roku functions and a stack of stock GL

The next commit is this one. Phase 1 landed the same evening: the IDK
shader demos were fetched, unpacked and parsed without even needing
Ghidra, and the answer to "what *is* the NDK, mechanically?" turned out
to be smaller and more beautiful than expected.

The unpacking itself was a small archaeology dig: Roku's `squashfs.bin`
packages carry a SquashFS-4-style superblock whose table pointers sit off
the documented offsets, and every attempt to lean on stock tooling failed
(no WSL on the box, no Windows `unsquashfs`), so `tools/revndk/` grew
`unsquash_lite.py`, which discovers the table pointers and the chained
zlib block streams empirically. What came out is an ordinary ARM Linux
executable - ELF32, `ET_EXEC`, interpreter `/lib/ld-linux.so.3`, 161,828
bytes, identical in all three demo apps - and its dynamic-linker wishes
tell the whole story. **A Roku native app's world is ten shared
libraries**: `libc, libpthread, librt, libdl, libstdc++, libEGL,
libGLESv2, libz, libRokuNDK, libgcc_s` - and of the 135 symbols it
imports, Roku's own `libRokuNDK.so` provides exactly **seven**, all of
them remote input: `RokuInputContext_{create,hasEvents,getEvent,release}`
and `RokuInputEvent_{getType,getButton,release}`. The entire graphics
half - ten EGL calls, thirty-six GLES2 calls - is stock Khronos. There is
no proprietary scene API, no shader DSL, no windowing toolkit. The wall
between us and SereneScreen was never the API's depth either; it is one
`CreateObject("roIDK")` line that the firmware stopped handing to
channels.

The launch protocol, read out of the real packages: the squashfs is a
channel shell (`main.brs` + manifest + icon splashes) whose entire script
is `idk = CreateObject("roIDK"); idk.start("pkg:/...", [])`, and whose
manifest carries the IDK-only `idk_app_path=...` field - the bridge
component, documented from the artifact itself. Tools (`fetch_idk.py`, `unsquash_lite.py`, `elf_api.py`,
`extract_assets.py`) and the recovered surface (`api_inventory.md`) are
in `tools/revndk/`; the copyrighted payload files that ride along in the
samples - third-party shadertoy shaders and Roku's sample source - stay
in the gitignored `apps/` folder, analysed but never republished, per the
charter.

What this changes for the project: the "our own NDK" goal is now a
bounded, known-size job on the documentation side (two public Khronos
headers plus a 7-function input header, then a toolchain recipe - the
IDK's GCC was `arm-roku-linux-gnueabi`). What it does not change is the
wall: firmware 12.5+ refuses the launch, and this stick is at 15.3.4,
so the knowledge lands where it was always headed - the WebGL branch and
the record - while the store channel stays baked art. Phase 2 is the IDK
video samples and a surviving toolchain tarball; neither is required for
the inventory to be honest.

---

## 18ab. Watching the gate fire: the IDK demo on 15.3.4, end to end

With the artifact side known (§18aa), we turned the question around and
watched the *firmware* side: with Joshua's consent, the real
`idk_ShaderDemo_1.squashfs.bin` was sideloaded to Melly's stick
(15.3.4, build JFG.34E02402A) through the stock dev installer, and its
behaviour observed - nothing bypassed, nothing altered, exactly the
scenario Roku's 2023 announcement described. The community shorthand
"IDK apps no longer launch after 12.5" turned out to be true in
substance but sloppy in wording; the observation is richer:

| Stage | What the 15.3.4 firmware actually does |
| --- | --- |
| Install | **Accepts it** - "Install Success", parsed as `fileType:"squashfs"`, title read from the inner manifest, stored in nvram (md5 `c2dfb26c…`) |
| Channel shell | Auto-launches on install and **holds the foreground indefinitely** - 50+ s across repeated `/launch/dev`, never bounces |
| Native app | **Never runs.** The screen shows the app's own `splash-720p.png` - identified by extracting the PNG from the package and matching it against the TV picture |
| Input | The demo's FF/RW shader-cycling is dead; ECP-injected Back/Home/OK keys change nothing; only the *physical* remote Home exits (system-level path) |

So the gate is not an install-time signature revocation and not a launch
refusal that kicks the channel out: the package still parses, the shell
still runs, and then the `roIDK` handoff simply... doesn't hand off. The
channel sits on the splash forever - consistent with `main.brs` blocking
in `idk.start()` against a component the firmware no longer connects to
anything real, an amputated stump rather than a dramatic "DENY" branch.
A firmware-console capture would name the mechanism exactly, but the
log-and-debug socket (`/dev/input`, `/inspector-control`) is closed in
ECP limited mode - a possible future probe behind a Settings flip.

This closes the gate experiment (scripts `probe_idk_gate.py`,
`probe_gate_launch.py`, `probe_gate_syslog.py` in `tools/revndk/`); the
aquarium dev channel was re-deployed afterwards (0.25.1 live) because
the dev slot is single-tenant. For the record's purposes the conclusion
stands unchanged and now has first-party evidence behind it: native GLES2
on a shipping stick is a firmware policy we cannot reach from a channel -
the knowledge serves the WebGL branch and the documentation of the NDK,
not a sideload escape hatch.

---

## 18ac. An NDK in a folder: headers, recipe, and the tarball's corpse

Phase 2 of revndk set out to make "our own NDK" real as a documentation
artifact, and it got there in one sitting - while the corpus hunt produced
its own quiet archaeology.

The pieces fell together from an unexpected direction. `cdoty/SuperPlayExtended`,
a 2021 MIT-licensed game-engine port, had *preserved Roku's own makefiles*
inside it: `Roku4.mk` and `rules.mk`, the IDK's build system, with the
toolchain prefix (`arm-roku-linux-gnueabi`), the exact CPU flags
(`-mcpu=cortex-a9 -mthumb`), the linker stanza, and the packaging
invocation (`mksquashfs_roku -force-uid 499 -comp gzip`, plus a `paxctl`
pass) - everything our unpacked demos had implied, now confirmed, written
up clean-room in `tools/revndk/toolchain-recipe.md`. The same repo's
`#include <roku/RokuInput.h>` line handed us the *true filename* of the
one Roku header that mattered, so the reconstruction (`include/roku/RokuInput.h`)
sits at its original path; alongside it, `fetch_khronos.py` vendors the
stock Khronos `KHR/EGL/GLES2` headers that are, literally, the other 95%
of the SDK. A community NDK, as a documentation object, now exists.

Two discoveries refine the record. Roku's live developer-site config still
carries the IDK's corpse: `roku.idk.enabled=false` and a bucket name
(`toolkit.idk.bucket=roku-idk`) - the S3 bucket exists, and returns
AccessDenied for every path including the old tarball; no wayback capture
of the object either. And a contemporaneous third-party guide documents
the tarball's full anatomy: samples `gles2 / remote / sfx / video /
video-drm`, so the native surface was input + PCM audio + video (+ DRM
hooks, which per our charter stay a no-go research area regardless). The
seven-function `api_inventory.md` is accordingly amended: it is the
graphics-sample subset, and the audio/video headers - like the tarball -
are simply gone. The gate from §18ab now has its complete counterpart
story: we can build the package, right down to uid 499 and the zlib
chains, and know exactly where the platform stops listening.

The corpus hunt's final honest result is negative and worth recording:
the Wayback Machine holds no capture of the IDK download bucket, of any
`squashfs.bin` sample beyond the shader demos, or of the tarball itself;
Roku's S3 bucket still exists behind an AccessDenied wall; and the
archived forum, while rich in build-system color (and confirmation that
IDK binaries were never device-locked - sharing the file *was* the
distribution model), yielded no preserved toolchain. `10.5.517-IDK.tar`
apparently survives only in private downloads folders. What the record
has instead is everything needed to rebuild the workflow from scratch -
headers, ABI, flags, packaging - which is deliverable 1-3 done, and the
tarball demoted from "collapses the project" to "a nice relic".

---

## 18ad. Aquatic Life, seen alive: three-dimensional, input-deaf

With ECP switched to permissive (Joshua's call - Settings → System →
Network → ECP access), the last open question in §18y became a direct
observation instead of a forum-quote inference.

The stick, it turns out, *has* the app: `/query/apps` now enumerates
18 titles and among them sits **`<app id="123095" type="appl"
version="3.1.25">Aquatic Life</app>`** - a store-distributed,
firmware-held copy, installed and launchable like any channel. Launching
it by ECP and watching the screen gives the verdict Joshua's eyes
confirmed: **it is three-dimensional** - real-time rendered fish in a lit
scene, not a video, not flipbook art. The telemetry agrees from two
directions: `/query/media-player` reports `state="none"` while it runs
(the video decoder is untouched - whatever paints that screen is being
*drawn*), and the app is **completely deaf to input** - not just
demo-style FF/RW, but Up, OK, and even ECP-injected Home, exactly like
the sideloaded IDK shader demo in §18ab; only the physical remote's
system-level Home path escapes it. A SceneGraph channel would quit on
Back and would answer player polls; this behaves like the native app
Roku's staff always said it is: `type="appl"` in the listing, NDK in the
metal.

What did *not* happen: extraction. Every HTTP surface the firmware offers
(`/package/...`, `/download/...`, the installer's `/show/...`) is 404 for
store-distributed apps, and pulling bytes off the flash partition would
be a lockpick, not a probe - out of charter. The engine binary is the
one artifact revndk will never inventory, and that is the correct
outcome: the professional NDK's calling conventions remain behind a
signing wall, exactly as designed.

The honest summary of the whole archaeology arc, now complete: the
platform renders real-time 3D (measured here, on this very stick, by
this very app); the channel API cannot reach that renderer (§18q,
probe-measured); the native door was the NDK/IDK (§18aa/§18ac, fully
documented from surviving artifacts); the 12.5 gate amputated the door's
hinge on sideloaded apps (§18ab, watched fire); and the production
aquarium behind the wall is now *seen alive* - three-dimensional,
video-decoder-idle, input-deaf, and ours to learn from only by watching,
which is exactly what the WebGL branch does next.

Epilogue, because the evening demanded one more discovery: after the
sessions above, `GET /launch/<id>` began answering **404** on 15.3.4 in
every ECP mode (Limited, Permissive, Enabled), digest-authed or not,
surviving reboot - while queries, `/keypress` and the port-80 installer
all stayed healthy. The launches had not been withdrawn, only re-routed:
**POST** `/launch/<id>` returns 200 and launches perfectly. Every
tooling script in this repo now knows that; the stick runs Aquarium
0.25.1 as before, and the whole ECP adventure is recorded rather than
merely survived.

---

## 18ae. The 3.5 MB myth, and the two-layer product this uncovered

The plan to "bake the WebGL scene into a SereneScreen" hit an obvious
question from Joshua - isn't a baked fish a loop? - and the honest answer
restructured the product. A screensaver has two layers, and only one of
them is baked: **the look** (how a tang looks mid-tail-beat - frames off
a film strip, our WebGL studio films these) and **the behavior** (where
each fish swims, when it turns, which strip it's on - *live code on the
stick*, the wander/steering logic we already ship, driving the repertoire
per frame). Baked cels, live puppeteer; the paths never repeat because
they are generated at runtime, exactly the trick the original's fan
observations ("a dozen cycles, never the same") attest to. What stays
genuinely baked is the physics of light and fin - which was always the
point of filming them at art-studio quality instead of simulating them
at 33 fps.

Then Joshua asked what the "3.5 MB zip limit" actually was - and
`git log -S` confessed: the number was minted by an agent session on
Nov 2 (commit `c44ad60`, the day `limu_a` was quantized after a 3.67 MB
build), as a felt-safety cushion under Roku's *actual* rule - cert
criterion 3.7: a published app's file must be **4 MB or less** (verified
against the current developer.roku.com certification criteria). No
measurement ever justified the margin; the number survived only by
repetition, which is how folklore works. Two further truths fell out of
the same doc-check: the store `.pkg` is built *from the zip on-device*
(final pkg size must be verified at publish time), and - the big one -
**the 4 MB gates only what ships in the box, not what the channel
downloads**. A skinny installer that fetches its art library into
persistent storage on first run is entirely standard channel practice,
and the stick's ~480 MB of free memory says the real ceiling for baked
richness is RAM, not zip. The budget table in HANDOFF now carries the
provenance; the bake pipeline is designed against richness and RAM
layout, with the zip demoted to an installer.

The loop restarted the same evening (`ce27e75`): the WebGL branch's
fins now ripple with their own speed-linked membrane flutter instead of
riding the body wave like stiff paddles - the first witness-list item -
and boot no longer downloads a 24 MB reef capture that had been placing
zero pixels since its retirement (the loader outlived the decision, the
most expensive kind of dead code). Same evening: the fins passed Joshua's
eyeball test, and turns are now banked - the lean tracks `v * omega` like
a carving motorcycle, so a hard turn in a dash rolls the whole body into
the arc where before a drifting and a fleeing fish leaned identically.
Next from the list:
fish shadows, the heavy tang/humuhumu GLBs, more species.

---

## 19. Version timeline

Times are Arizona time (MST) on Nov 2, 2026. "Device fps" is read from the `[aquarium] stats` line on Melly's Roku (Streaming Stick Plus 3830R). A dash means it was never measured on the device.

| Version | PR | Committed | Headline | Device fps |
|---|---|---|---|---|
| v0.1 | — | 10:42 AM | Procedural 2D tank (roScreen + roCompositor) | — |
| v0.2 | — | 10:51 AM | Procedural species, population churn | — |
| v0.3.0 | — | 11:11 AM | 3D-look procedural fish | — (sideloaded; rebooted ~15 min in) |
| v0.3.1 | — | 11:43 AM | Out-of-bounds draw hardening | — (rebooted ~15 min in) |
| v0.4.0 | — (on main) | 11:58 AM | Hawaiian species, schooling, scatter | — (sideloaded) |
| v0.4.1 | #1 | 12:22 PM | Bitmap pool, less churn, stats line | — |
| v0.4.2 | #2 | 12:29 PM | 720p, baked seaweed, opaque bg blit; 33 fps cap | — (sim 33.3) |
| v0.5.0 | #3 | 12:46 PM | Neon halos and plankton; thin-tank fix | — |
| v0.6.0 | #4 | 1:30 PM | Day/night cycle; fish come and go freely | — |
| v0.6.1 | #4 | 1:35 PM | Halos removed ("snorkeling in Hawaii") | — |
| v0.7.0 | #5 | 1:56 PM | Pre-rendered fish, depth buckets, pre-flipped sheets | not recorded (ran 19 min, no reboot) |
| v0.8.0 | #6 | 2:45 PM | Pre-rendered reef scenery, fish between layers | **33** (~79 draws) |
| v0.8.1 | #6 | 3:04 PM | Scenery polish | — |
| v0.8.2 | #6 | 3:24 PM | Lava-shelf rock rebuild, surge sway | **33** |
| v0.9.0 | #7 | 3:35 PM | Procedural fish realism pass, 6-frame swim | **33** |
| v0.10.0 | #8 | 3:58 PM | Photo-real fish | **33** |
| v0.11.0 | #9 | 4:18 PM | Photo-real plants, rooted sway | **33** |
| v0.12.0 | #10 | 4:42 PM | Animated caustics; roadmap Phases 8–9 | **33** |
| v0.12.1 | #10 | 5:17 PM | Public screensaver (`screensaver_private=0`) | — |
| v0.13.0 | #11 | 5:42 PM | Trait system, predator/prey; crisper caustics | **33** |
| v0.14.0 | #12 | 6:12 PM | Camouflage octopus; half-res far reef | **33** |
| v0.15.0 | #13 | 6:43 PM | Cleaning station, diet-driven feeding | **33** |
| v0.16.0 | #14 | 7:02 PM | Territory and hiding; real sun times; deeper palette | **33** |
| v0.17.0 | #15 | 7:43 PM | Rare visitors: honu, hihimanu, mano | **unverified** (installed 7:47 PM) |
| v0.18.0 | — | Nov 3 | Octopus and shark removed; turtle and ray remain | — |
| v0.18.1 | — | Nov 3 | Yellow tang via the 3D pipeline (sculpt + photo skin) | — |
| v0.19.0 | — | Nov 3 | The fleet pass: five more species 3D-rendered | — |
| v0.20.0 | — | Nov 3 | Procedural body lofts: the whole fleet is 3D fish | — |
| v0.21.0 | -- | Nov 3 | Turn-through animation | **33.1** (device verify: v0.18-v0.20 ride along) |
| v0.21.1 | -- | Nov 3 | Fix backwards swimming: mirror every 3D sheet back to nose-right | **33.1** |
| v0.21.2 | -- | Nov 3 | Immediate facing flip; auto-sync the local sim zip | pending (Roku offline) |
| v0.22.0 | -- | Nov 6 | Night behavior: fish bed down, cap drops, puffer stays awake; fix the tang's magenta turn fins | pending (Roku offline) |
| v0.22.1 | -- | Nov 6 | Night rework: fish slow and hug the reef but keep swimming (parking read as broken) | pending (Roku offline) |
| v0.23.0 | -- | Nov 6 | Fish cast shadows on the sand, so they sit in the water | pending (Roku offline) |
| v0.24.0 | -- | Nov 7 | Drifting light shafts; the tang's turn sheet re-rendered with a real skin | pending (Roku offline) |
| v0.24.1 | -- | Nov 7 | Burst-and-glide swimming; the sheet maker's facing was inverted and is fixed | pending (Roku offline) |
| v0.24.2 | -- | Nov 7 | The whole fleet re-rendered with the reef's light rig and a wet-sheen material | pending (Roku offline) |
| v0.24.3 | -- | Nov 7 | Bigger near fish; shadows that scale with them | pending (Roku offline) |
| v0.24.4 | -- | Nov 7 | A much subtler clock | pending (Roku offline) |
| v0.25.0 | -- | Nov 7 | The caudal fin lags the peduncle | pending (Roku offline) |
| v0.25.1 | -- | Nov 7 | Scale relief and mottling on the skin | **33.2** (device) |

Zip size over time: 35.8 KB (v0.4.1), 1.14 MB (v0.7.0), 2.61 MB (v0.8.0), 3.26 MB (v0.9.0), 2.92 MB (v0.10.0), 3.06 MB (v0.11.0), 3.34 MB (v0.12.0), 3.35 MB (v0.14.0), 3.37 MB (v0.15.0/v0.16.0), 3.40 MB (v0.17.0), 3.16 MB (v0.18.0), ~3.17 MB (v0.18.1). Our budget is 3.5 MB.

## 20. Engineering lessons

### roScreen is a very small toolbox. Design for it.
- **Alpha is all you get.** There are no blend modes, no shaders and no runtime blur. Every glow, tint and haze was baked into a bitmap ahead of time, either offline or once at startup.
- **No mirroring.** Ship pre-flipped `_l` sheets. Mirroring at load time doubles the peak memory just when you can least afford it.
- **Never modify a bitmap after it's drawn (Roku OS 16).** Every re-tint, rescale or night copy goes into a *new* bitmap (`modulatedCopy`, `scaledSheet`), swapped in and the old one released. Heavy work is spread over frames: one band, one set or one layer per maintenance step.
- **Texture memory is w × h × 4 bytes**, whatever the PNG size. A 300 KB PNG can be 1.2 MiB on the device. The zip budget (3.5 MB) and the decoded budget are separate constraints, and the decoded one is what kills you.

### Memory is the real frame budget
- Watch `artTotalKiB`, `totalPeakKiB` and `availKiB` on every build.
- Buy room before you spend it:
  - the octopus was paid for by a half-resolution far reef (−713 KiB);
  - the visitors are paid for by retiring one species set during a visit;
  - the zip room came from palette-quantizing the biggest PNGs.
- Keep things lazy and short-lived: the octopus display art, the visitor art and the caustics at night all load on demand and are dropped after.

### 33 fps or it doesn't ship
- The loop's 30 ms sleep caps at 33 fps. Every device-verified build from v0.8.0 to v0.16.0 held 33 on the Streaming Stick 3830R.
- The cost drivers are big alpha-blended compositor layers and the number of fish. The background is one opaque blit, and the reef behind the mid layer is baked into it.
- In the simulator, fps follows fish count (and how busy the dev box is), not scenery.

### The simulator lies about low-alpha layers
brs-node composites its sprite canvas once per z level, so low-z translucent sprites (caustics, haze) look **several times too strong** in simulator screenshots. For those effects, the offline Python previews show the real blend. Never tune caustic alpha from a brs-node snapshot.

### Art pipelines beat runtime drawing
The project moved art offline three times: runtime procedural, then an offline procedural renderer, then generated photos with offline animation. Each time the device code got simpler and the result got better.
- A good **chroma key** (fitted background, projection matte, decontamination) and a good **warp** (a traveling wave on premultiplied RGBA) turn one still image into a convincing swimmer.
- Two honest limits: a still photo gives you one pose, and fins cut out from the body are fragile (the turtle flipper bugs).

### Close the loop with pictures and a real TV
- Every version shipped with progress pictures in chat (before/after comparisons, lineups, GIFs) and was installed on Melly's Roku.
- Joshua's feedback was almost always about something only visible on the TV: fish too big, rocks "AI generated", fish "Atari-looking", "ombre" light, too pink, sunset late.
- The simulator caught crashes. The TV caught taste.

### The deploy loop
The dev box can't reach the Roku, so deploys go through Joshua's Windows desktop:
1. Copy the zip there.
2. Digest-auth `curl.exe` POST to `/plugin_install`.
3. ECP `POST /launch/dev`.
4. Read the stats from the debug console on port 8085.

A background watcher logs the active app every 30 s, and that log is what solved the "TV turns off" mystery. Port 8085 accepts **only one client**. If something else holds it (as at v0.17.0), you can't read fps. The full procedure, without secrets, is in [HANDOFF.md](HANDOFF.md).

## 21. What's next

From the [ROADMAP](ROADMAP.md):
1. **Phase 7, remaining:** bottom dwellers and night behavior. Candidates are a moray in a crevice, a menpachi (squirrelfish) night pool, and a sea cucumber or hermit crab on the sand.
2. **Phase 8:** creature variety (eels, cuttlefish, seahorses, a baitfish ball, shrimp).
3. **Phase 9:** easter eggs (hook with bait, the rainbow-haired mermaid, a scuba diver photo flash, a treasure chest, a golden fish).
4. **Octopus polish** (parked by Joshua).

The stack (PRs #1–#16) was merged into `main` on 2026-11-02. See [HANDOFF.md](HANDOFF.md) §3.

## 18af. The instrument ate its own testimony: one round of verdicts, mirrors, and a cap

Two human batches, one lesson about trusting the rig. The morning round asked
the human all nineteen open calls at once (question tool, evidence linked per
card); the answers landed as a single verdict batch — tangs to the museum-scan
route, maomao promoted, humuhumu re-filmed, both creature sheets accepted, the
disc species to direct-2D, four branch/GLB prunes authorized and executed the
same hour. The hub then confessed its own bug: the evidence resolver searched
mount roots only, while the token regex captures bare filenames — every
thumbnail in a subdirectory had been silently vanishing, and five cards had
been asking for human eyes with zero images. Fixed with a deterministic rglob
fallback; the lesson is that the review rig is itself an instrument and needs
a resolve-proof like the gates have.

The reef story was stranger. The bake transplants kept coming back convicted —
C2 at 0.046, an orphaned shadow pool, G2 failing — three routes red, "asset
vocabulary exhausted," a funding call written. Then the hero-frame lane noticed
the bake's PNGs were stored **upside-down**: `bufToPng` never flipped the GL
readback, and candidate layers composited at wrong offsets. Every REEF-06
measurement ever made had been judging mirrored art. The instrument was fixed,
the blast radius proven by sha (the shipped `images/scenery` bytes had never
been contaminated — the flip lived only in the diagnostic readback), and the
whole lineage re-adjudicated on honest bytes: C2 0.097 PASS, C3 no-verdict,
G2 151.16 PASS. The candidate had been **one defect from green all along** —
the C1 wall of rock_09 clones, which really is real and is what REEF-06c is
now authoring away with the CC0 boulders. Red route 1, re-run honestly,
passes; the "exhausted vocabulary" conviction was the mirror, not the reef.

The queen's cyclops closed its lap the same evening: the runtime yaw cap
(never present the fused-nose cells; moorish and raccoon stay uncapped because
their photos earn the head-on) witnessed green — 511 capped flips, zero fused
presentations, pacing law PASS, the flag-off control byte-reproducing the old
build — and was promoted repo-side. The human's standing order that evening
changed the rhythm going forward: **deploy after major features**, reef art
named as the priority payload, then keep pushing it past the sticker look. The
promotion runbook is written (§REEF-06d), including the honest bit: a 3D-baked
mid_reef ends the build_scene.py lineage for that layer, so the determinism
baseline gets re-pinned, not quietly broken. Baked cels, live puppeteer — and
now, finally, a reef that occludes.

## 18ag. A three-lane evening: the plan gate, the hub's own speedometer, and the runbook to the reef

The orchestrator's job when the sub-agents are the hands is to keep the eyes on
three places at once, and tonight all three held. The **tang lane** returned its
measure-only plan and the plan gate did its work: two premises of my own
dispatch came back corrected by the tree — our convict tang *is* the museum
scan's species (*Acanthurus triostegus*, provenance in REFERENCES.md all
along), and the 11-21 indictment table had measured stale m1 bytes while the
live geometry was the v2 sculpt. The plan's real find is quiet and decisive:
the species' own photo masks already satisfy the specimen's snout law — the
pointiness was never in our references, it lives in the sculpt. So the rebuild
becomes photo-mask lofts under the scan's *laws* (every vertex with a texel
behind it — the no-anchor failure that stopped rounds 3 and 4 becomes
structurally impossible), with the honest genus caveat: (b) bites fully for
convict and achilles, law-level only for the yellow, and shipping a literal
scan body on a *Zebrasoma* would trade one defect for the worse one — flagged
for the human on the hub rather than decided silently.

The **hub** got its speedometer: `review_page.py --check` now fails any verdict
card that would ask for human eyes with zero images — the exact silent failure
found this morning, made structural. And the **deploy chain** got its paper:
§REEF-06d is a step-by-step promotion runbook (anchors must be derived *after*
the byte copy — measured today that the tool has no candidate mode; the
determinism baseline gets re-pinned loudly, not broken quietly), with
§REEF-06e defining what "less like stickers" means in numbers: contact
grounding rims, the caustic field actually landing on the new boulder albedo,
sway rates so hero corals don't read dead beside live ones, and night-tint
parity so a warm hero doesn't go stranger-than-grey after dark. Reef art, queen
yaw cap and the promoted maomao ship as one witnessed package when the lanes
land — under the human's standing order, with the gates still holding veto.

## 18ah. The night the reef shipped: one verdict, two re-pins, and a law that questioned itself

Seven lanes, one television. The evening opened with closures written from
forensics rather than vibes: **APPROVALS row 12 died by measurement** — the
spotfin "direct-2D build order" turned out to be a confirmation, the cutout
having shipped two days before the audit that re-opened it (`9a8cd3c`, roster
re-armed same night, riding the deployed art). The audit's dorsal-ramp
indictment was real but measured the orphaned loft GLB; on the shipped sheet the
same band reads 0.844 against the keying-free provenance alpha's 0.814 — ratio
1.04, in law. Third stale-record find in one day, and the pattern finally
explicit: *the ledger convicts bytes that no longer exist; re-measure shipped
art before believing any verdict.*

Then the reef came home. **REEF-06c** returned the wall the fixed instruments
had left as the one true defect: zero clone pairs where the honest baseline had
three and a five-member cluster, hero boulder at the sweep optimum, all six mid
corals landed on measured pillar tops, and the `mid_stag` x-anomaly resolved as
*another instrument bug* — `normalizeCoral()` double-applying a Sketchfab
wrapper transform, the same class the production scans fixed in September.
Determinism x2 bit-identical. The eye check did the rest: the before/after at
the right wall is the difference between a row of props and a massif, so the
art verdict passed and **§REEF-06d executed end to end the same night**:
sha-minimal promotion (only `mid_reef.png` + manifest changed — the copy knew
exactly how little it was allowed to touch), anchors re-derived to 14/14 on the
wider wall, and the two honest-instrument moments the runbook had promised.
The determinism check went **designed-red** — the builder still paints the old
collage band, the layer is now a 3D bake, and the re-pin is recorded in the
story instead of the red being tuned away. And `floor_gate` G2 failed *after*
promotion, which took the cross-instrument route instead of the tuning route:
the old open-sand pixel population under the new art reads 155.43 — inside the
old band, nothing darkened — while the new arch undercuts legitimately opened
forty thousand pixels of inherently darker deep sand. A population shift by art
verdict; the calibration re-pinned with the proof in the code comment.

The fleet lane landed between the verdict and the gate: pink maomao, 24th
species, mirror-verified and facing-proven three ways, fleet roll all green,
legend + tank stage to the hub — and the **standing order's first package
shipped**: v0.25.31 = corrected reef wall + queen yaw cap + maomao, `check_all
--deploy` 14/14, identity MATCH on the stick, runtime line reading
`v0.25.31: Aquarium` while the screensaver runs. (One operator fumble earned
its footnote: invoking the deployer with system python made its gate
subprocess die on missing PIL — the gate refused the upload exactly as designed
and the venv re-run was byte-identical. A safety that fails loudly is a safety
that works.)

Three lanes are out back: the tang headless slice, the **REEF-06e** refinement
pass against the now-deployed bytes — grounding rims, living light on the new
boulder albedo, sway for the hero corals, night-tint parity — and the
human-consented humuhumu bob re-film. Baked cels, live puppeteer, and since
tonight, a reef that occludes on the living-room television.

## 18ai. Specimen authority: the first collision, and the law that moved nobody

The deploy was a comma, not a period — that's what the standing order means in
practice. By the small hours v0.25.31 was witnessed on the television and five
lanes were out: the refinement pass against the deployed bytes, the
human-consented humuhumu bob re-film, the tang headless slice, a measure-only
plan gate for wiring the accepted creatures behind their runtime flag, and a
small tooling fix so tonight's deployer false-red (system-python gate dying on
missing PIL — it refused the upload correctly, but for the wrong reason) cannot
cost another gate cycle.

Then the tang arc produced exactly the collision its plan-gate had budgeted
for, and it broke right. The achilles rebuild went **red at the f6 snout-law
band** — while the specimen scan itself demands head geometry the photo-relative
law would call too tall. The lane did the correct rare thing: it stopped,
computed *both* verdicts, and reported the disagreement instead of tuning
through it. Measurement settled the blame: the reference photo is pitched about
ten degrees, and its head-wall column-span overstates the scan's ramp by ~0.24H
in the 5-10 % length window. The photo was never the authority; it was the
reference.

The ruling wrote itself from the human's own decision — route (b) means the
specimen governs wherever photo and scan *provably* disagree — but the
discipline matters more than the direction. The law does not move. Its reference
INPUT gets a documented correction (the pitch-leveled mask, both f6 numbers on
record, same class as the reef's G2 population re-pin hours earlier), and if the
corrected input still reads red, the scan-correct head ships under an explicit
**waiver that waits for the human's eye at legend stage** — never a silent
override. The INK-line species gap got the same treatment: measure the old
production bytes with the same probe before anyone speaks of recalibration; a
candidate-only delta is a build defect, not a law that's wrong.

Two collisions, one night, same shape: the instrument complains because the
world moved, and the difference between science and decoration is whether the
fix is recorded where the next reader can audit it. Gates that never pause the
round, laws that never bend quietly.

## 18aj. A guard, an incident, and the eels that were living in rock

The deployer false-red got its autopsy and its vaccine in the same hour. The
vaccine (`DEPLOY-GUARD`): `deploy_roku.py` now resolves the gate interpreter
before anything else it is allowed to do — repo venv preferred, PIL+numpy
import-probed locally, exit 3 with a *named* refusal before any network,
password read, or upload, and the interpreter printed as a deploy identity
line. Re-verified under the exact failing invocation: system python3 +
`--preflight-only` resolves the venv and exits 0 in 0.17 s. Runbook §4 now
tells the next agent what the incident taught this one.

The autopsy came with a disclosure that reads better than any green table: the
guard lane's first test run had a broken source-split sentinel and **exec'd the
whole deploy flow** — gate 14/14, install POSTed to the stick, no in-task
authorization. Zero device impact, verified twice: the bytes were
byte-identical to the sanctioned, identity-MATCHED v0.25.31 (a standing-order
package the human already told us to ship), and `verify_deploy` re-confirmed
MATCH + runtime after. The new preflight did not catch it — *and could not*: a
test that runs the entire deploy-capable script is indistinguishable from
intent. The real law is one level up: lanes never exec device-capable scripts
whole in tests; guard sections are imported with tripwire assertions (the lane
shipped exactly that in its own driver). The lane's suggested explicit-intent
token was declined: it adds friction to every standing-order deploy to close a
class the test-driver law already covers at its source.

Then the runtime-health witness, which the deploy identity line alone can't
give: killed a day-stale `watch_console.py` that was squatting the single
port-8087 console session, connected, and watched the stick *breathe* — stats
uptime advancing 11403→11703 s across reads (real seconds, not a frozen
backlog), fps 59.8, the roster churning 11→16 live fish and 3934→4005 flips,
zero error lines. v0.25.31's art-heavy package is genuinely running on the
television.

The plan gate for the creatures runtime went the way good plans do: it killed
more of the assumed work than it added. The eel runtime is ~80% built and
dark; what remained was data correctness, and the measurements are quietly
funny — **three of five hand-listed eel burrows sit inside the deployed
foreground rock** (100.0% / 16.4% / 98.9% occlusion at x 180/900/1140), the
same silent-drift class REEF-05 fixed for fish anchors, now fixed for
creatures by generated `creature_anchors.py` + a `--check` member in the quick
suite. The plan also found the memory bug the story suspected: `spawnCreature`
re-scales the PNG per creature while the "shared art set" meant to prevent that
is dead code — worst case 3.49 MiB where 581 KiB is correct, and the accounting
function under-reports it ~6.6x. Seven rulings issued same night (retract at
night, per-anchor facing, moray promo split behind the fleet lane's package
release, legacy holes deleted outright, sim-only witness + release grep
guard); implementation dispatched. Nothing visible until the human's row-10
substrate clause is satisfied — the whole slice is an engine bay, not a
window.

## 18ak. The round the instruments turned on their keepers

A reboot had eaten two live lanes and their `/tmp` evidence; the recovery
round produced the project's first zero-red `check_all --full` (17/17) — and
every single step toward it came from a **keeper error**, not an asset error.
Three times in one day the instrument was wrong while reporting correctly.

The first was mine, twice. Rebuilding `film_registry.json` after the crash
dropped 35 of 40 ids whose negatives were long-GC'd from `shots/` — the
registry is a provenance **authority**, not a cache of one directory. The
guard I wrote for that law then committed the same sin at the next level up:
it carried `films` but silently dropped the top-level `archival_unavailable`
section, and v1-parity's integrity law dutifully turned 108 lawful absences
into false violations, failing five fleet species that were fine. The fleet
gate caught the gate-fixer inside the hour (it works in both directions);
the amended builder preserves every curated top-level section and refuses
`--prune` without the literal `--confirm-drop` word. Lesson logged: *an
authority has to be carried whole, or not at all.*

The second keeper error had been shipping for weeks. The TANG-01 candidates
were dispatched as "topology-red"; measurement says there is no topology
defect — solid reads 72% in / **0% odd**, healthier than the shipped achilles
loft it was supposed to replace. The faulting law was INK: the real
achilles photo (dark orange/black, median lum 20) convicting itself because
the species' floor-15 waiver was keyed to the **filename** `achilles_tang_v2`.
Any new bake of the *right art* reads as the spotfin black-diffuse fault.
The 3-way md5 proof (candidate GLB == v2 GLB == `achilles_tang_skin.png`)
made the ruling clean: the waiver now follows the **pinned source bytes**,
floor unchanged — a name-keyed exemption rots at every rename; a hash-keyed
one follows the art it was written for. Brightening the fish to please the
floor was rejected on the spot: that is how achilles swims as a literal
yellow tang again — the art does not move to the instrument's mistake.

REEF-06e finished as pure measurement: the re-run reproduced every
crash-wiped headline number on bytes that re-bake byte-exact to deployed,
and four levers came back with numbers instead of opinions — grounding AO
accepted with one residual body still +4.55 over its +3 law (so one more
scoped pass is owed, not a full re-bake and not a threshold shave); living
light and night tint honest no-ops; sway shipping as two manifest rows and
zero art bytes. Two lanes then went out under those verdicts (b01 seam pass
+ sha-minimal promotion; convict/yellow candidates through the proven
headless chain, achilles byte-reproduction validating the pipeline first).

And the round's quietest rule came from the humuhumu rescue the day before:
the interim hand-patch for the dust islands was discarded even though it
"looked fine", because the mirror convention differs per sheet class
(whole-strip flip vs per-cell) and manual pixels can never be final bytes.
Re-baking from the registered negatives under the canonical close law filled
exactly the flagged islands — determinism x2, provenance chained. The gates
that keep this honest only work because the law they encode keeps a history
of being wrong; today added to it three times.

## 18al. Two verdicts, one honest no-op, and the instrument that reproduced itself

The afternoon the crash-round's last arcs closed, the interesting measurement was
the one that came back **byte-identical**: lane J's reconstructed export step —
the piece the 11-22 reboot had eaten — re-ran the full headless chain and
landed `5fcda1db…`/`35018d6a…`, exactly the shipped achilles `t01c1` bytes.
A reconstructed tool that reproduces the original is proven, so convict and
yellow `t01c1` candidates went from "lane reported" to "orchestrator measured":
embedded textures md5'd straight out of the GLBs (each species' OWN photo —
the wrong-fish law satisfied by construction), stage 1 PASS x4 (71-72% rays-in,
0% odd, ink 172/165 on the *generic* floor: the md5-pinned waiver is never
consulted for these two, so their PASS reads are the honest kind), stage 2 axis
CLEAN x3 driven through `fish_axis_probe.run()` itself rather than a copy of
its logic. The head montages close the anatomical argument the way the ink
ruling closed the gate argument: production's long pointy spike versus the
specimen's steep convex forehead ramp, all three species — and convict IS the
scanned animal, so that match is direct authority, not a genus transfer.

REEF-06e-P is this round's cleanest promotion: the b01 residual (+4.55 vs the
+3.0 sticker law) was measured to be un-reachable by re-blending — sandC2's rim
pixels already sat at full builder bytes, blend weight 1.000 — so the law got
applied a second time where the first pass under-covered it: one accumulation of
the SAME builder shadow field inside b01's contact seam, one calibrated constant
(`AO2_K=0.40`), K-swept against the audit's own rim math and documented in the
script. +4.55 -> +0.83, wall p90 bit-identical at 14.34, r07 still grounded,
2,741 pixels all-darkening within 22 px of the silhouette, determinism x2. The
sha-minimal check is the whole argument for why this ships cheap: of the six
scenery layers, exactly ONE byte changed (`sand_floor.png`) plus two manifest
lines. And the sway rows turned out to be pure channel-side data — the studio
JS never reads the scenery manifest — a consumer question answered by grep, not
guess. Promoted `35566f1` after my own audit re-run reproduced the rim numbers
and my own quick suite went 11/11 on the promoted tree; no bump, no deploy,
per the row-21 sequencing.

The quietest work of the day was auditing silence itself. The 11-22 crash entry
said five lanes died; four were rescued or accounted for, and the fifth (the
creatures runtime) had *nobody noticing*, because a stale "EXECUTING" claim in
three files reads exactly like a live lane. Tree audit: `creatureHoles` still
the hand-listed five with 3/5 inside deployed rock, `artSetForCreature` still
dead code, no `creature_anchors.py` anywhere — the lane had landed ZERO bytes.
Re-dispatched under the same seven rulings (lane K), and every stale-claim the
sweep found (story lines, hub cards, APPROVALS row 14, the reef story's "then
step 6 later" when step 6 had shipped the same night) got corrected the same
day: a stale executing-claim is how a dead lane hides. The hub now carries the
round's verdicts as cards with serving evidence — `reef06ep-promoted` and
`tang-s2a-cleared` among them — and the fleet's next gate is honest about its
order: S2b films, the legend reviews, promotion waits, and the deploy slice
waits for K's tree to go quiet — because `package.py` packages the working
tree, and unreviewed bytes never ride along silently.

## 18am. The verdict machine: four asks, two caught keepers, and the instruments that grew spines

The 11-23/24 arc was, end to end, about making human verdicts *cheap and honest*.
From the walk-through to this evening: queen face-fix promoted on the PROMOTE
word (tank J due re-shoot delivered attempt-1; the lane rejected its own first
silhouette for composer afterimages — instruments self-policing now), v0.25.34
packaged queen-only and re-witnessed 175/0 after the packaging pitfall; the
row-9 anchor audit came back with five rig-constant deltas and *every one of
them* turned out to sit on a recorded human verdict — the fleet's palette
questions now arrive as pixel-registered A/B pairs on two cards, with a strict
surprise: the fog candidate (uMid==uLow kept) makes the seam step *smaller*.
REEF-07 shipped its substrate candidates behind a real verdict, and when the
pilot's proxy bars missed on the new scan art, the misses were documented on
the card instead of the bars being quietly re-derived.

Two catches belong to the re-measure law, not to any lane: the orchestrator's
own first palette ruling mis-filed the shaft amplitude as non-law until a grep
of the constant's history surfaced "0.045 stands" — a human close from 11-20;
and the "pause" logged mid-arc was the goal's keeper overstepping — only the
human holds that word. Both corrected same-day, in the open, in the log.

The instruments grew spines the same way the fleet's did: the C3 shadow half,
parked as "OPEN, premise false," now convicts grain-free dark clusters far from
any caster and cannot be fooled by global tone — the first verdict leg in this
repo that ships with its own negative controls wired into the selftest. And
the sidebar learned to show status as a glyph and owed-verdicts as a flag,
reading the registry as the single source of truth it always was.

What remains is deliberately one thing: four numbered words — deploy 34, five
palette picks, a floor verdict, a posture ruling — because the machine's whole
job is that the human's part should be a sitting, not a hunt.

## 18an. The night the instruments audited their auditors

This night belonged to a single question asked at three levels: can the thing
that judges be trusted? At the fleet eye gate, the strict two-bright-ring law
looked elegant on paper and then met the queen control: the *accepted* art has
one law-qualifying annulus per head-on cell, because the swim warp tilts the
face. The ring-pair overlay was reverted, the queen's own eye-line law (ring
anchor plus at least two dark segments split by bright gap) was ratified as the
fleet law, and the controls went green in both directions — a trustworthy
15-fail verdict followed. It lasted about an hour. Six-x crops of three knife-
edge species showed moorish_idol convicting on the probe's own known argmax
bug, and clown_wrasse measured in a cell that is edge-on, not head-on — the
turn2 yaw phase is not uniform across species. Two of fifteen "fails" were the
instrument, not the fish. The ruling now in the story: no FAIL becomes an art
ticket until a per-species facing pre-check says the cell is really a face.
The fleet scan that will decide that selection prints every cell for every
species and lets the evidence, not the convention, pick the head-on frame.
The same law caught the orchestrator twice more. FA09's flame_angel tail:
the geometry re-trace evicted the rim rock and added nothing; the child then
measured that the central clump is not a topological hole at all — it opens
between the ray tips — so the hole-fill plan died at 6.6% coverage before a
line of production code. The targeted rock repaint that replaced it moved the
mean orange but still rendered a pale tan blob, because the membrane itself is
rock-tinted and had been *protected* by the ray criterion: the classifier could
not separate Centropyge fin texture from rock at cell scale, the same
single-species-calibration trap the eye probe fell into by other means. The
story's flat-fill-the-whole-fin rung, masked by the approved anatomical
polygon, is the current attempt; a stop-and-report gate stands behind it.
And the night's own incident: a candidate bake into gitignored `out/` appended
a row to the *tracked* provenance table, which `manifest_build` reads to attest
the shipped species — so un-promoted art briefly became, on paper, shipped art,
and the standing asset-manifest gate went red at HEAD. The first fix then raced
the still-baking sibling and re-committed the poison; the real fix scrubbed
the exact clean state after diffing HEAD against pre-candidate provenance and
proving the only delta was one candidate row. Law added: candidate bakes carry
`--no-provenance`; provenance and manifest move only at the gated promotion
step, when shipped bytes actually change.
Meanwhile the soak recorder said nothing interesting all night, which is the
highest praise a rig can get: 201 samples, zero gaps, zero errors, thirty-five
frames per second at night phase, still running when this section was written.

## 18ao. The round that re-audited its own premises: stale calibrations, a bold queen, and the bake chain's day in court

The morning's meters error closed cheaply: the plugin was pointing at a stale
lemonade IP. `z13-lemonade` had drifted `.195 -> .196`; the config was
repointed, a router DHCP reservation added so it stops drifting, and the fix
verified end-to-end while the box was awake — a sleeper box is a feature, not
an outage, and the row now says so honestly.

The afternoon was the fleet gate's turn under the microscope it enforces on
everyone else. Its first full run since `8212080` came back red on two stages,
and both greens from 11-27 were suspected of having moved under the
instruments. `facing` convicted achilles_tang at its own control — but a
git-version A/B through the probe's own `profile()` proved the flagged sheets
were BYTE-IDENTICAL to their promotion-time blobs: nobody filmed a fish
backward, the calibration registry simply predated human-signed promotions.
Cleared only through the tool's sanctioned `--calibrate --ref-rev` path (ref
IoU against legend-verified art plus its embedded mirrored control): achilles
vs `5e21846` 0.94/0.66, anthias vs `9390e08~1` 1.00/0.48, moorish vs
`3e7f517~1` 1.00/0.71, all "control passed", zero art bytes touched. A side
honesty bug fell out of the same diff: `calibrate()` hardcoded
`date='2026-11-14'` on every row it wrote. The probe now exits 0.

`pigment`'s new queen_angelfish row refused the clown_wrasse waiver exactly as
designed — different fish, different failing term — and the git-version A/B
again named the culprit: pre-V-25 v3 measured PASS keep 105% con 0.45; the
promoted raw-sculpt v4 measures keep 127% con 0.54 against the law's 0.47.
COVERAGE improved — the head is bolder, not erased — which is a different
complaint than the one that minted the stage. Registered V-33 with three named
paths, no waiver papering over it; the fleet re-run says **FAILED STAGES:
pigment ONLY**, wall 133.4 s, one human verdict from green, and it stays red
until that word because fail-closed is the feature.

Then the eye lane audited ITS OWN conclusion from the morning. The
substrate-caveat measurement (`pilot/skin_eye_measure.py`) had found the eye
structure alive in every measurable defect's native skin (ring/pupil 3.1–83.8x,
disc radius 23–47 px against the 1–2 px the cell keeps) — and called the
defects "downstream, the bake chain crushes them". The scout that was supposed
to find where the chain crushes instead put the chain on the stand and exonerated
it (`pilot/ring_survival_scout.py`, still read-only): on the byte-faithful
production path — the CBEND19 report row matches the shipped yellow_tang sheet
(`bytes_r` is a FILE SIZE, a trap learned the hard way), and the cell rebuilt
from the film negatives byte-compares to the shipped cell to one paste-rounding
px — the GATE'S OWN law fails at full film resolution, at every yaw (arc 0.00,
ring 1.04–1.08x head against the 1.35x law) with the same verdict at every
station down to the shipped cell (1.42 -> 2.344 == 2.344). humuhumu agrees:
4.31 -> 6.3 -> 4.08 -> 4.21 through the whole chain while reading fused band
at both ends. The earlier "downstream" word had mixed denominators — skin
ring/PUPIL compared against the sheet's HEAD-relative gate ratio; both readings
stand once each is read against its own law, but the failure the gate sees is
born at or before the render. No supersample or resize lever can heal these;
the repair route points back at skin pigment contrast, which fights the
photo-anchored pigment law on fish whose photos genuinely lack the gap — the
same fidelity seam as V-33, one level up. Registered V-34 (fund the eye-gap art
lane / accept as permanent / reformulate the law). Two instruments, one
session, both corrected by their own follow-up measurements — and the scout
detritus was useful too: it caught that the on-disk `B2-turn-humuhumu` set is
pre-C-bend and is NOT the shipped turn2's ancestor, which is exactly the kind
of stale-film trap this arc keeps tripping over and now writes down.

The fleet's only standing reds today are numbered verdicts — six of them,
V-29 through V-34, each proven on the served `/verify.html`, each given its
row in APPROVALS.md as the sign-offs law pairs them. The eye lane's repair
campaign is now cleanly a human call: ten human-verified defects, root cause
measured, three named paths, no self-authorized art moves. Nothing deployed,
promoted or packaged; no fish byte touched; the extended soak is still saying
nothing interesting, which remains the highest praise a rig can get.

## 18ap. The evening the reef answered for itself: a fleet-wide film verdict, a self-inflicted soak incident, and two lanes closed by measurement

Evening slices, all UNDEPLOYED, no fish or scenery bytes touched.

- **RING-SURVIVAL FLEET SWEEP (`74f9622`).** The afternoon scout exonerated the
  supersample/resize lever on two byte-verifiable species; `pilot/film_scale_sweep.py`
  (report-only) ran the GATE'S OWN law at native film resolution on sampled master
  frames of every held-defect species with a master on disk. MEASURED: anthias,
  convict_tang, ornate_butterfly, parrotfish, stripebelly_puffer, yellow_tang all
  FAIL 6/6 master frames each, same verdict class as their shipped cells across a
  ~10x resolution gap; hawaiian_sergeant/garibaldi/mandarin have no master on disk
  (honest skips); humuhumu's swim master is pose-dependent (3/6). The source-level
  eye failure is FLEET-WIDE, not two species' quirk - evidence wired into V-34,
  proven on the served verify.html. Run 1 of the sweep mislabelled two in-window
  masters as stale (a `calendar.timegm` comparison double-counted the timezone
  offset); corrected and re-run before commit.
- **SOAK RECORDER HARDENED, after eating its own tail twice (`5b95574`).** An
  accidental extra invocation opened a second console client - the Roku console
  serves ONE - and the cleanup made it worse: a stray-line strip via `os.replace`
  rewrote the inode under the live recorder's fd, orphaning subsequent samples
  into a deleted file (caught by the bytes-advancing liveness law, not by pgrep).
  Recovered the orphaned tail through `/proc/<pid>/fd`, then fixed the CLASS: a
  flock single-instance guard (second launch exits 1 and never touches the socket),
  and start-time dedupe + `max_t` seed so restart backlog replay is labelled REPLAY
  instead of faking LIVE samples - the tool was violating its own freshness law at
  every restart (measured: 6-7 mislabelled samples per session). Post-fix ledger:
  334 LIVE samples, 0 duplicate `t=`, 0 gaps, 0 error lines through day->sunset->
  dusk->night, `memLevel=normal` throughout, worst `artTotalKiB` 62,003, 176
  eviction events across 23 species. The EXT-b digest row folded into V-30
  (`8709639`), proven on the served page.
- **REEF-05 CONTACTS CLOSED BY MEASUREMENT (`95e976b`).** The last open
  scripted-adjacent BOARD lane ("mid seam x=30 + far-band near-miss - eye review,
  not a parameter", parked since 11-21) got the REEF-05R treatment. New tracked
  probe `tools/fish-render/scenery/reef_contact_visibility.py` (report-only)
  reproduces the authoritative contact law in-process (mid: 1 seam at x=30, gap
  6 px) and then asks the only question the frame cares about: are the gap columns
  BARE on the composite union reef cover the channel actually draws? 0 bare px,
  worst row run 0, rows_with_bare 0/79 - the bg band backs every gap column. The
  far-band near-miss does not exist on current geometry at all (law reads 0/0/0):
  stale baseline text, caught before any silhouette was moved. No composition
  decision was ever needed.
- **THE RNG LAW, minted the hard way.** The reef builders consume one shared
  seeded stream, so a script must replicate `reef_density_probe.main()`'s exact
  build+measure sequence through ONE `build_scene` module instance; importlib
  loading under a second name silently duplicates the module and measures a
  DIFFERENT reef (sig ab82d9f4.. vs the authoritative f86fcae4..; phantom
  "near-miss 1 @15px" vs the real seam 1 @6px). Three contradictory readings in
  one evening all traced to this. Decisive move was monkeypatching the CLI's own
  `neighbour_overlap` to capture the geometry it actually judged.
- **V-35 REGISTERED (`7e6f1be`); every open human call is now a numbered item.**
  The sign-offs-law sweep found the parked C3 shadow-half redesign ("needs
  explicit go", 2026-11-23) was the one human-owned lane without a VERIFY entry:
  registered with its three paths (GO redesign from the report's menu / keep
  parked / accept the post-06c art contract) on card `c3-shadow-35`. Guard law,
  second bite: the prose guard convicts a CLOSED journal line that QUOTES a
  pending phrase - rephrase the quote, don't soften the guard. Open verdicts are
  now V-29..V-35; nothing further is self-decidable, which is the point.

The tank on the TV is unchanged; the studio and the rig got smarter. The standing
verdict queue is seven deep, each with measured evidence and clickable frames -
the round's work is now honestly the human's.

## 18aq. The verdict round: seven words, a compiler wall, and the fleet goes tiered

- **All seven open verdicts signed** in one queue walk (V-29..V-35, table in
  CURRENT-STATE; DECISION-LOG carries each dated word). The V-33 waiver landed
  same-commit with the word (expected-reds table law): exact con-0.54/keep-127%
  signature in `fish_gate.py` + `promote.py`; fleet fish_gate ALL GREEN with
  both pigment reds EXCUSED on their signatures.
- **V-35 closed by measurement, not code**: the shadow half was ALREADY
  redesigned on 2026-11-24 (two-component dark-AND-grain-free model, the
  report's menu predates its own implementation). Current shipped bytes:
  C3 PASS — pool 0.963, shadow PASS (hb 0.309, 0 orphans); selftest 17/17.
  The V-35 card had been describing the 11-23 state; instruments audit their
  auditors.
- **v0.25.44 DEPLOYED (human word 2026-11-29)**: REEF-04 snow clause (V-31) +
  ROKU-YC1 yaw-cap + LIB-02-S3b flag-off spike. First install attempt was
  REFUSED BY THE DEVICE: `lib_dev_transport.brs` carried the channel's only
  top-level executable statement (`libDevN = 0`) — brs-node parses it, the
  OS 16.0.4 screensaver compiler does not (cascading Void-return syntax
  errors, reported lines 2 off). Fix: state hangs off `GetGlobalObj()` inside
  the function; a repo-wide sweep proved it was the sole violation. Second
  install: md5 2b998ad6 MATCH, boot line `[aquarium] v0.25.44 start` at
  21:08:07 on the live console, art/cleaner/creatures boot lines, 0 error
  lines, soak recorder attached and advancing.
- **Registry integrity caught a real drift** the same round: the fleet-sweep
  window (14:10) overwrote five registered yellow-turn2 negatives under their
  canonical ids in `shots/` while `film_registry.json` kept the old hashes —
  `v1_parity` printed `hash drift` exactly as designed. Restored from the
  byte-identical `shots/tang/S2b/negs/` copies; ALL PASS (13 species, control
  rejected). Lesson: report-only probes must write ONLY to tmp/; anything under
  a registered id is provenance.
- **Fleet tiering (human directive)**: very simple -> MiMo (omarchlappy),
  more complex -> Qwen3.6-35B (lemonade). First dispatches: MiMo a 3-command
  no-judgment clerk task; lemonade a pre-solved-rules byte-diet script for the
  V-30 lane. Results + capability findings recorded below as they land.

## 18ar. Nine fish re-looked, two build words owed, and the record that was never written

- **V-44's follow-up word came back with an answer nobody expected.** You asked for the true
  size of the eye art lane. Six species sit in `OUT OF RANGE` and three in `NO FACE`, and the
  re-look (`pilot/eye_other_frames.py`, five frames per fish, the checker's own rules replayed
  on the tracked bytes) says the six are an instrument gap, not art. The yellow tang reads "no
  eye anywhere, 0.000, zero passing spots" in all five frames, yet its eye is plain to see even
  head-on: pupil 6, ring 139, against a floor the rule computes as 225 of 255 because the ring
  test is head-relative and its head is bright (166.3, since corrected: the judged head-on frame is
  cell 4 and reads 150.7, so the rule demands 203.4). On humuhumu (head 121.7) the same spot
  hunter returns 2118 to 3627 legal anchors in a frame, and 175 to 513 of them pass the law -
  it is not blind in one direction
  but two. Verdict: zero claimable verdicts, and the art lane stays exactly three fish
  (garibaldi 0.094, mandarin 0.184, puffer 0.365). Filed as VERIFY-52 with three options that
  cost different amounts.
  **Correction, measured the same day:** the "pupil 6, ring 139" pair was never printed by the
  gated report. yellow_tang has ZERO legal anchors, so the rule measures no ring there at all,
  and 139.0 is the Hawaiian sergeant's darkest spot in cell 1. `eye_other_frames.py` now prints
  the darkest legal spot and its head-relative floor for every frame - sergeant 123.0 against a
  floor of 169.4, convict_tang 102.1 against 204.4 - and the card quotes only what it prints.
  The same pass found a second slip: clown_wrasse's false pass is its tail, not a fin.
- **The re-look caught a false pass on itself.** clown_wrasse "PASSES" its side frame at arc
  0.358 with the two segments the law wants. Its head-on frame is 28.0 px wide, so no width
  rule separates it from cleared anthias at 27.0 px; the only classifier is the yaw probe.
  Zooming the chosen disc (centre [123,97], r 28) shows yellow tail meeting blue speckles. The
  report now refuses to emit a verdict for a frame it is not entitled to judge, and carries
  that false pass as a planted control.
- **A gate law grew** (law 4, `check_python_parses`): unparsable tracked code hides from all
  three existing AST guards, so nothing saw `tools/fish-3d/inventory.py` - born in `7a401d5`
  reading a list-of-tuples shape no revision of `fish.js` ever had. It is deleted, not
  repaired: nothing imports it, and `pilot/fish_topology_probe.py` already covers its models
  directory. The class is now gated with a planted-fake control that convicts a real file
  first. Unparsables of 405 tracked files: 1 -> 0.
- **The legibility debt was fiction and is now fact.** The checker only recognised a `font=`
  keyword, so PIL's positional font argument passed unseen. Reading that index by introspection
  (text 3, textbbox 2, textlength 1) measured the debt at **47 call sites across 7 sheets**, not
  the 60 across 8 that the table claimed - `posture_bars.py` has 8, not 19. `fleet_legend.py`'s
  GHOST FRAME cells are converted, and the gain is measured, not assumed: the widest ghost
  frame now fits its 340 px box (proved by forcing all 85 roster shots to None and looking at
  the result). Byte-deterministic output, `legend` stage green.
- **Two device words are open, and they are entangled.** V-50: the halo rule that shipped
  (`RING_BG_MAX 0.50`) is weaker than the walk word (`0.00`); measured on the same 21 head-on
  fish, 3 fail either way and the strict one cancels your cleared green_chromis verdict (arc
  0.355 -> 0.0, the spot relocating onto plain body). V-51: slot B put build 47 on `.158` at
  22:50 and the device answers `0.25.47`; the only deploy word on file (V-45) covers build 46,
  so V-46's on-screen look would judge bytes nobody signed. Both measured, both awaiting you.
- **The prose got rewritten after you read it.** Your walk-back ("sounds like jargon and AI
  slop") landed on cards scoring grade 4-5: the problem was not vocabulary but the reader - "I
  replayed", "I have not quoted", and a heading that said nine fish were fine when six were
  unjudged. `tools/review_page.py` now keeps the open items at the bar by its own audit (3/3
  inside, `--check` PASS 79 cards), and the hub's own jargon test caught my replacement prose
  too: it fined "arc", "cleared" and "legal spot", plus a four-sentence length run.
- **The record for these rounds never existed.** Writing this section, I found DEVLOG's newest
  entry was still 18aq (2026-11-29): nothing here covered the verdict round, the gate law, the
  font debt or the re-look. Worse, a section I believed I had written earlier today - and had
  reported editing successfully, with a diff - is in no tree, no commit and no file:
  `git log --all -S"18az"` returns empty, and `docs/DEVLOG.md` has not been written since its
  18aq commit (mtime to the second matches `6b3fe1a`). So nothing reverted it; it was never on
  disk, and I repeated a success message I had not checked. The same law that says grep the
  served hub rather than trust an exit code says the same about a file edit. This round's
  appends go through a script that asserts its anchor, and every one is read back off disk
  before it is believed. **Commit the record in the same commit as the work it describes.**

## 18as. The strict halo rule ships with teeth, and one human eye disproves its premise

The V-50 word was two sentences: ship the strict halo bound, and do not let it print a fake
defect. Both are now in the tree, and the second one turned out to be the interesting half.

`RING_BG_MAX` is 0.00: the whole periocular halo must sit on the fish, no open water in the ring.
The retired 0.50 bound stays in code as `RING_BG_LOOSE_REF` so the two rules can still be compared
(`eye_halo_floor_check.py` prints shipped-strict against retired-loose). Measured across the 21
head-on fish, exactly one verdict moves: `green_chromis` PASS -> NO_LEGAL_SPOT. The fleet line is
`EYE-FLEET 21 species, 3 fail, 3 no-face, 1 law-gap, 6 out-of-range, 1 no-legal-spot`, and the art
lane is untouched: garibaldi_damselfish 0.094, mandarin_fish 0.184, stripebelly_puffer fused band
0.365. `eye_readability_selftest.py` is 13 controls (the three new ones plant a loose-only blob,
a blob illegal under both bounds, and an unregistered no-legal-spot), and `check_all` is
`PASS (44 pass, 0 fail, 0 n/a)`.

WHAT NO_LEGAL_SPOT IS FOR. Under the strict bound the chosen spot on green_chromis disappears, and
the naive output is `FAIL ring edge` - a defect report on a fish a human already called good. The
instrument now says what is true instead: no spot on this fish satisfies the law, so the law cannot
measure this eye. It is registered, printed, and re-checked every run, and the selftest reddens if
a registered species starts passing again (the clause has to be re-justified, not quietly dropped).

THEN THE HUMAN ANCHOR WAS MEASURED. In the slot B walk the human read the zoomed sprites and said
the real green_chromis eye is at [210,132], and that the old PASS anchor [166,28] is the dorsal fin
tip. Replaying the law at both, with the published record re-derived first (arc 0.355, bg 0.364,
faithful):

    [166,28] r4  bg_in_ring 0.364  arc 0.355  segs 3   -> the loose rule's PASS, on a fin tip
    [210,132] r4 core 63.7 (0.53x head)  ring 97.1 (0.80x head)  bg_in_ring 0.000  arc 0.000

So the nominated eye is not rejected by the strict halo bound - it clears it perfectly, 0.000. It
fails because the band around the pupil is 23.7 *darker* than the head mean, while the law asks for
a band at 1.35x head, i.e. 163.1 of 255. A ±40 px window around it holds 1524 positions that satisfy
the strict halo bound and not one of them passes the full law; the best arc anywhere in it is 0.104.

That is the finding, and it is bigger than the pale-head story it started as. The law assumes an eye
is a dark pupil ringed by a band brighter than the head. On this fish the eye is a dark pupil on a
darker patch, so no anchor anywhere can satisfy it, and the loose rule only ever "passed" the fish by
landing on a fin with a third of its ring in open water. Two lessons for the V-52A re-derivation: the
replacement floor has to allow a pupil darker than its surround, and a cleared PASS is not an anchor
until a human has said which pixel the eye is on.

Follow-on, same day: the throwaway probe behind that table is now `pilot/eye_anchor_neighbourhood.py`,
report-only, four controls, and it will not print anything until it has re-derived the published
record (a perturbed record is a hard error, not a table). Its panel was opened and read before being
cited: the red circle lands on a dark brown pupil oval in the blue face with no light band anywhere
around it, the white cross on the darkest pixel [204,132] at luma 49.0, and the blue circle for the
retired "cleared" anchor sits well up and left on the pale dorsal spike. The instrument also closes a
live landmine: `--species` used to write its catalog schema over the tracked fleet snapshot, and now
defaults to `tmp/eye_catalog_probe.json`. The V-53 numbers were re-checked against the strict law
before quoting: humuhumu 293 legal and 96 full-law passes in its judged frame, yellow_tang 0, convict
tang 187, sergeant 109 - unchanged, because those spots sit on the body and were never halo-illegal.

## 18at. The build label that was wrong in three places at once

Asked to re-stage the staged zip, I measured it first, and it was my own sentence that needed
staging: I had told the human `dist/aquarium.zip` "holds build-46 bytes".

It does not. The zip is 13,534,813 B, md5 `b30e9f01…`, sha256 `8f306fa9…`, and inside it `manifest`
reads `build_version=47`. Hashing the archive's own members against both candidate commits settles
it: `manifest`, `source/main.brs` and `images/scenery/mid_reef.png` match `2e8d599` (the 47 reef fix)
and none of them match `30771ba`. A fresh `tools/package.py` from today's HEAD comes out
byte-identical, so the staged archive is current and nothing needed re-staging at all.

Three claims fell. Row 57's "HEAD is now build 47 and is NOT deployed" is false; it was deployed
that night by this slot, gate PASS 38/0. Row 60's "A installed build 46 at 22:5x" is false; those
were 47's bytes. And the V-51 card's option B, the words the human chose from, offered a rollback to
"the build 46 bytes" that would have changed nothing - the real build-46 archive is the earlier
13,523,064 B md5 `9b17e0f7…`.

Fair to slot B, measured too: their tip and `2e8d599` differ in 52 files and not one is under
`source/`, `components/`, `images/` or `manifest`, so both slots' build 47 carry identical channel
bytes. The verdict itself survives - the human accepted 47 as covered, and 47 is in fact our own
gated build - but a verdict given on my false description gets re-stated, not quietly kept.

The general lesson is the same one the deploy guard was born from: a version LABEL is not an
identity. 0.25.47 existed in two trees that night, and the only thing that tells them apart is a
hash of the archive members. `--confirm-build` was not enough, because both sides could say 47 in
good faith.

## 18au. The green chromis has no frame the strict rule can judge, and the rule is why

The second half of the V-50 word was "check the green chromis's other frames before you touch any
art". Answered by measurement, on the judged bytes, with the answer kept inside what was measured.

`pilot/eye_anchor_neighbourhood.py` grew `--cell N` and `--sweep`, so every frame of a sheet is
reported at one nominated point: that frame's own head luma, the band the law demands from it, the
full-law ladder at the point, and the window's halo-legal coverage and pass count. Attestation-first
carries over - the judged cell's derived head luma must equal the published record or the run
hard-errors - and four controls came with it (8/8), two of which are traps planted against my own
summary: a flat body patch is halo-legal everywhere and passes the law nowhere, and a two-pupil
frame has to read as a real pass.

The literal, from `--sweep green_chromis --point 210,132`:

```
SWEEP green_chromis point 210,132 frames_with_full_law_pass=0 frames_with_halo_legal_pixels=5
```

| frame | head luma | band demanded | ring at the point | core | window passes |
|---|---|---|---|---|---|
| cell 0 | 132.1 | 178.3 | 149.7 | 148.9 | 0 |
| cell 1 | 133.1 | 179.7 | 152.4 | 150.9 | 0 |
| cell 2 | 130.7 | 176.4 | 156.2 | 155.1 | 0 |
| cell 3 | 124.3 | 167.8 | 146.5 | 146.7 | 0 |
| cell 4 (judged) | 120.8 | 163.0 | 97.1 | 63.7 | 0 |

Read the last two columns of cells 0-3 and the honest limit of this run appears: core and ring agree
to within a luma point, which is what a uniform flank reads like. The fixed point is *not* the eye in
those frames - the eye moves when the fish turns - so this sweep says nothing about whether those
frames could judge an eye. What it does establish is narrower and still useful: no frame of this sheet
passes at a fixed point, and only the head-on frame contains the eye the human named.

The head-on frame is where the rule itself breaks, and I measured the neighbourhood rather than
trusting the render, and the render had a tie in it. My first pass printed one brightest pixel, as if a
single point were the answer; sorted, it turns out 36 pixels share that value - a flat pale patch spanning
`[216..221, 126..131]`, centroid `[218,128]`, a stripe beside the eye and not an annulus around it. The
headline is the maximum: **nothing within 14 pixels reaches 163.0, and the best the whole neighbourhood
offers is 146.8, a shortfall of 16.2 luma.** That is anchor-independent, which is what makes it decisive -
no choice of point in that window can satisfy the rule. Meanwhile the pupil reads 63.7 against a periocular band of 97.1 - the ring is 33.4 brighter than
the pupil, which is exactly what an eye is. The law asks for the band to be 35% brighter than the
*head*, so it wants a glowing ring on a pale fish, and a real eye is a dark dot on a paler face.

One calibration detail came out of the same grid, and it belongs to whoever re-derives next: the darkest
pixels in the window (luma 49.0, 36 of them) centre on `[206,134]`, four px left and two px below the
nominated `[210,132]`. Square-nominations should therefore be resolved to the *centroid* of the dark blob,
not to the single darkest pixel, or every anchor inherits a few pixels of slop.

So the V-52A re-derivation has its direction from evidence, not from taste: the feature is dark-pupil
contrast against the local surround, not absolute band brightness against the whole head.

**CORRECTED BELOW, IN THE SAME ROUND, BEFORE IT DID ANY HARM:** that inference was wrong and the fleet
refutes it. `pilot/eye_ring_anatomy.py` (report-only, 6 planted controls) shows the contrast ratio is
only a *precondition* of the rung, never its discriminator: garibaldi clears the ratio term (its
`ring_thr` of 154.7 comes from 2.5 x disc, not from 1.35 x head) and still fails, while
`saddle_wrasse` PASSES on a ratio of 1.691, *lower* than garibaldi's failing 1.780. What splits the
fleet is angular coverage - 13 of 16 species pass on a one-sided marking of 124 to 300 degrees, and
garibaldi's entire lit fraction is **one source pixel** over 39 degrees. Kept here rather than
quietly edited, because the mistake is the lesson: I had a ratio that looked like a mechanism, four
species that agreed with it, and no control group. The controls are what the tool now demands. That is a
change to what the gate judges, so it is a human word and not mine, and it will need the four pale-head
anchors (V-53) before any fleet verdict from it - the E1 law does not bend because the diagnosis is
convincing.

One naming fix along the way: the sweep field was `frames_with_strict_legal_anchors`, which invited
reading 5/5 as "five frames with candidate eyes". It is a coverage count - plain interior body is
halo-legal by definition - so it is now `frames_with_halo_legal_pixels` and the doc says so. The child
run that built the feature led with the over-reach; its own control (f) is the trap that catches it.

## 18av. Three art-lane eye failures, and it turns out they are three different things

The V-50 follow-up was answered and pushed, so the round moved to the other side of the eye law: the
three species that genuinely FAIL it (garibaldi 0.094, mandarin 0.184, stripebelly puffer 0.365). Are
those art defects, or is the arc rung measuring its own arithmetic? Answered with a new report-only
instrument, `pilot/eye_ring_anatomy.py`, and the answer is neither of the two questions asked.

**The rung, read from source rather than back-solved.** `ring_thr = min(215, head + 0.75*(255-head),
max(1.35*head, 2.5*disc))` (L446, L523, L525). My first hypothesis omitted the `ring_cap` term; it
happens to agree on all four species examined and is still the wrong law, because on a very dark head
the cap binds first. `arc` is then a plain fraction: pixels at or above that threshold over the
annulus. Nothing in it asks whether anything wraps the eye.

**Proven on planted frames, not argued.** A synthetic marking covering 150 degrees CLEARS the rung
(arc 0.367); at 122 degrees it fails (0.294). So the rung is satisfied by a crescent, which is why a
PASS is weak evidence of an eye and a FAIL cannot be read as "no eye" without measuring coverage
separately.

**What the fleet actually looks like.** Every one of the 16 scored fish replays its published arc
faithfully before the tool prints a word. Every cleared eye in the fleet is a partial ring: 124 to 300
degrees, carried by 3 to 12 source pixels. One-sided paint is the normal shape here, so the honest
question about the garibaldi is not "why is it partial" but "how much is there".

**The three, separately.** Garibaldi: its entire lit fraction is **one source pixel** - 30 px in the
law's 6x space, all of luma 164.6, RGB 246/157/0 - over 39 degrees, while the other 290 annulus px read
110.0 against periocular skin of exactly 110.0. Threshold reachable (164.6 > 154.7), so not an
arithmetic artefact. Mandarin: a pale blue stripe, 84 px = 3 source px over 71 degrees, and its unlit
remainder is *darker* than its own surround (88.4 vs 101.2), i.e. body pattern rather than a dimmed
ring. Puffer: **the ring rung passes** (76 lit px where 73 are needed, arc 0.365); its recorded FAIL is
the other rung, `fused band (eye row lacks bright gap)`. Anything that said "the puffer's ring is
defective" was wrong, including my own grouping of the three.

**The reference art settles the garibaldi.** Before asking a human to choose between repainting and
re-filming, the kind excuse was tested: maybe the 3D model has the ring and the bake lost it. On the
v2 skin, pixels of the eye colour number 593 out of 2.7 million, spread over the whole texture, and the
densest patch is a **fin edge**. Meanwhile the reference photograph of the live animal, measured at an
eye point a person named, shows the marking spanning **357 of 360 degrees** with 3.0x pigment
enrichment over its own flank. So the ring is missing upstream in the skin, a film run would reproduce
the bare eye, and hub item V-56 recommends painting the skin.

**Three errors the instrument caught in my own work.** (1) A percentile-only pupil threshold on a flat
plate returns the whole body as one blob, so the planted control measured nothing while passing. (2) An
eye radius derived as `2*sqrt(A)` instead of `sqrt(A/pi)` overestimated by sqrt(pi), moved the annulus
off the drawn ring, and still printed a confident "358 degrees of wrap" built from 5% stray pixels.
(3) A signed hue cut worked on the garibaldi and inverts on the mandarin, whose ring is warmer than a
blue body while the garibaldi's is yellower than an orange one; the test is now a body-relative colour
distance with no direction. The automatic pupil detector also lands on a fin shadow on the garibaldi
plate - caught only because the tool writes the crop it measured, and I looked. That is why `--eye` is
the documented path: the E1 posture, applied to the reference art rather than to our own sheets.

**And a correction of a claim I made this morning.** I wrote that the rule was missing pupil contrast
(ring over disc). Across the fleet that is false: `saddle_wrasse` PASSES at 1.691, *below* garibaldi's
failing 1.780. The ratio is a precondition, not the discriminator - garibaldi and mandarin already
clear the 1.35x-head term, since their thresholds come from the 2.5x-disc branch. Angular coverage is
what separates the fleet. Same lesson as E1 from the other direction: four species that agree is not a
calibration.

No art bytes touched, no threshold changed, no gate edited. `eye_ring_anatomy.py` selftest 9/9, 16/16
attestations, `check_all` 44/0/0, hub audit PASS with 83 cards and 4 open.


## 18aw. Four behaviour counters that looked dead had only been watched for too short a time

BEH-01 was raised from a 45-minute window on `.158` (build 0.25.47, 2026-12-02 23:5x). It was a good
row because it separated the two explanations honestly: `flips=414` and `pitched=4..7` proved motion was
alive, while `dashes`, `dashing`, `scared`, `weaves`, `cleans`, `grazes`, `picks` and `visits` all read 0 -
so either the screensaver never reaches the conditions those behaviours need, or the wiring is dead and
the lane has only ever been green inside the sim. Both are bad, and a 45-minute window cannot tell them
apart. What it can do is be wrong about *why*, which is what happened.

**The long window arrived for free.** The channel had simply kept running. The same session that produced
the 45-minute readings was still up at 23:3x the next day, so the second witness is the first one plus
**86,367 s of device runtime - 24.0 h**, sampled at t=2,463 s and t=88,830 s, night phase at both ends,
fps 39.9 to 48.0. Over that window the totals moved:

| field | at 0.7 h | at 24.7 h | delta |
|---|---|---|---|
| `flips` | 398 | 32,127 | +31,729 |
| `picks` | 0 | 5,545 | +5,545 |
| `grazes` | 0 | 665 | +665 |
| `cleans` | 0 | 609 | +609 |
| `dashes` | 0 | 341 | +341 |
| `weaves` | 0 | 245 | +245 |
| `hidings` | 0 | 1,520 | +1,520 |
| `chaseOffs` | 0 | 955 | +955 |
| `foodClouds` | 0 | 488 | +488 |
| `roam` | 0 | 242 | +242 |

Every cumulative counter the row named as stuck has fired on real hardware, and `picks` has out-fired
everything except `flips`. The wiring is not dead.

**Why the remaining zeros are not the same kind of zero.** `dashing` sitting at 0 while `dashes` climbs
is not a contradiction: one is `ctx.dashes`, a total that only ever grows, and the other is a count,
taken at the sample instant, of fish currently mid-dash. To keep that distinction from being guessed at,
`pilot/beh01_hardware_probe.py` reads it out of `source/diagnostics.brs` and refuses to classify a field
it cannot trace - and tracing is necessary, because `weaves` prints `nWeaves`, an `n*` name, while
`nWeaves` is assigned straight from `ctx.weaves` behind an invalid-guard. A name-prefix rule calls a total
a gauge. That is exactly the mistake that would have let this row close as "explained": it would have
allowed me to wave away a counter that had just gone 0 to 245.

Each gauge's own window comes from the behaviour source, not from a typed table, and they differ:
`dashT` is `1.0 + p.aggr * 1.0` with `aggr` documented 0..1, so 1.0-2.0 s; `inspectT` is `1.5 + Rnd(0) *
1.0`; `glideT` is 1.1 s; and `fear` is an *intensity*, not a timer - set to 1.0, decayed at 0.6 per second,
counted while above 0.1, so it is visible for (1.0 - 0.1) / 0.6 = **1.5 s**. Those are how long ONE fish
stays visible to a sample, which is the point they settle: a zero in a once-a-minute sample proves nothing
about a per-fish window of 1.1-2.5 s. What they do NOT settle is how often a whole school triggers one,
because the source sets no event rate - that number only ever comes off the device. My first draft of this
section turned the per-fish window into a school-level chance and called it "about 2.5%", then said the
observed catch rate "sat on" it; that was double-counting (see the soak below), and the arithmetic that
does follow from the source is in the fixture header, not here.

**And then gauges were caught firing.** The soak fixture (`fixtures/beh01_gauge_soak.txt`) now holds
**38 distinct readings** from one continuous session, t=89,671..95,256 s (1.6 h of uptime, night phase).
In that window `scared` was non-zero in **4 of 38** samples (t=89,911 / 90,812 / 91,713 / 94,356, up to 3
fish at once) and `insp` in **3 of 38** (t=90,632 / 94,536 / 94,896, 1 fish). Two of the four instantaneous
gauges the row called dead are now seen doing the thing on a television; 4/38 and 3/38 are the measured
catch rates, and they are not comparable to the per-fish windows above - the gauge counts fish, and about
26 were on screen, so a school-level rate is a device measurement and never a window calculation.
`dashing` and `glid` were not caught, which is not proof either way.

The 33-lines-then-8-readings first listen is also part of the record: a fresh console connection replays
whatever the device still has buffered, so counting text lines as samples would have inflated every rate
about 4x, including the first `scared` sighting. Samples are counted per distinct `t` for that reason.

**One zero is real, and it is a design.** `visits` stayed 0 across the whole 24 h, and it is the only
field the row named that did not move. `source/fish_catalog.brs` says why: `visitorCatalog()` returns `[]`
- "Empty on purpose (2026-11-13): no large visitor is at the fish line." A counter on an empty catalog is
not broken wiring, and the octopus and shark left the tank in v0.18.0. If a visitor is ever wanted again,
that is a catalogue decision, not a bug fix.

**Two corrections, both mine.** (1) I reported this round that the dev channel was *uninstalled*, from
`/query/apps` listing only the 14 store apps. That is wrong: this channel is a screensaver, so it
appears as `<screensaver id="dev" type="ssvr" version="0.25.47">` and not in the app list at all. Slot B's
build-47 witness stands, and build 47 is on the television right now, ~24.7 h into one session. The
console on :8087 is the witness, not `/query/apps`. (2) My first version of the probe printed "TOTAL
STILL ZERO" for `dashes` 341 to 341 - a statement about a number the same row shows is not zero. Both
are now planted controls: the classifier re-runs against a doctored `diagnostics.brs`, the fear window
re-runs against a doubled decay rate, duplicates re-run through the dedupe, and a quiet non-zero total
must stay a different word from a dead one. 10/10 controls, report-only, no behaviour code touched.
`check_all` 44/0/0.


## 18ax. The reef seam pair that cannot be photographed, and the one number that says it is honest

REEF-07 asked for a before/after still of the `mid_reef` alpha seam fix (`2e8d599`) - a dark line the
channel drew across the middle of the tank, which is a pixel fact no law suite can see. The row also
carried a blocker: "the fix is not on the device". Both halves turned out to be different from what the
ticket said, and the interesting part is what a computed pair can and cannot claim.

**The blocker was false, measured twice.** The staged zip is build 47 (13,534,813 B, sha256
`8f306fa9f5b8721a`), and its `source/main.brs` carries `SetAlphaEnable(false)` 5 times with the
disable+re-enable pair inside `modulatedCopy`, `mirrorSheet` AND `scaledSheet` - the fix is in the shipped
bytes, not just in git. And the device itself reports `<screensaver id="dev" type="ssvr"
version="0.25.47">Aquarium` on `/query/active-app`, so those are the bytes on the television. That was the
instrument the row needed: I had been calling the device state from an install ticket rather than reading
it off the box.

**The instrument.** `pilot/reef07_seam_pair.py` (report-only, 5 planted controls, attestation-first)
composites the seam band - x 350-980, screen rows 536-540, over an opaque `bg_reef` - from the asset in
git history, with the manifest geometry and night tint, and renders it two ways: the straight alpha the
code should apply, and the alpha-squared the old code actually drew. Three tiles: build 46 art drawn the old
way, new art drawn the old way, new art drawn correctly.

**The number that earns the pair any trust.** Against the correct composite the model puts the seam at
**-25.0% at y=538**, and the one device reading we hold - a photographed build-46 frame, rows 537-539
reading 49.91, 34.98, 44.31 luma - says **-25.7%** (the seam row against the mean of its neighbours,
47.11). Two numbers from different worlds agreeing to half a point. The corrected path cannot bend that
way, which is the whole reason the comparison means anything. Shipped art alone still shows -10.1%, and
with the code fix 0.0%: the two halves of `2e8d599` are genuinely separable, and both were needed.

**Why it refuses to quote lumas.** A two-gain fit of the composite to the device frame leaves 2.8 luma of
residual, so absolute brightness is not reproducible from here - the TV's room lighting and the panel's own
curve are in that number and not in mine. So the tool attests only lighting-free quantities: the pre-fix
asset carries alpha **0.498** at the device's dark row, where the published identity needs about 0.50, and
the shipped one lifts that row to **0.957**; and the row-to-row alpha step measures **64.0 -> 16.0**, where
E6 publishes 64.0 -> 15.9. `tools/sim/environment_laws.py` reaches the same 16.00 on the same bytes from
the other direction, independently. A planted smoothstep is required to disagree with a planted cliff, and
it does (0.0 against -21.9), so the "gentler" claim is measured, not asserted.

**What this host cannot do, and why it is a question and not a bug.** The photographed half needs the dev
UI on `.158`, which answers 401 - both for `rokudev` basic auth and for `POST /cgi-bin/login` - and no
venv on this machine has a `keyring` module to look the password up in. That is a credential decision
that belongs to the human, so instead of quietly closing the row on the computed half I opened **V-57**
asking which half of the pair counts: accept the built pair, hand over the password for a real
photograph, or wait for the next deploy. The panel is `shots/REEF07/seam_pair.png` with `readings.txt`
beside it, both on the hub, and I looked at the render before shipping it - which is how it turned out
the footnote was lying about the channel being uninstalled (BEH-01's other half, this same day).

No art bytes touched, no gate changed, nothing deployed. `reef07_seam_pair.py --selftest` 5/5, attestation
PASS, `check_all` 44/0/0, hub PASS at 84 cards.


## 18ay. The instrument that closed BEH-01 was printing zeros that were really unknowns

BEH-01 closed on the claim that the dead-looking counters were alive. Fifteen minutes later I went to fold
a second soak into the same fixture and my merge script threw `AttributeError` on a missing field, which is
the sound a witness log makes when it is not what anybody thought it was.

**What the capture actually contained.** The reconnecting soak wrote 39 text lines, and **30 of them were
cut mid-row**: 11 fields where a complete stats line carries 58. The first soak's tracked fixture had two
such lines too. The cause was in the tracked tool, not in the throwaway script I had just written. A stats
line is long and arrives across several `recv()` calls, so the receive buffer always ends in a half-line -
and `str.splitlines()` is content to hand that back as if it were a finished reading, because it has no
notion of a trailing newline being missing. Every counter the cut never reached was simply absent, and
absent fields read as zero to anything that asked politely.

That is the exact false negative this row exists to avoid. A truncated read of a live channel says
`scared=0`, `dashing=0`, `dashes=0`, and there is no arithmetic in the report that distinguishes it from a
fish that genuinely did nothing for an hour. The row was closed by 24 h of cumulative counters moving, which
a cut line cannot fake - but the instantaneous-gauge half of the argument was resting on a reader that
could invent zeros, so the fixture is rebuilt through the fixed reader rather than left as an exhibit.

**The fix, at three levels, because one is not enough.** `take_lines()` returns only newline-terminated
text and hands the tail back for the next chunk. `read_stream()` - split out from the socket so the
discipline is testable without a television - accumulates completed lines instead of recomputing them from a
buffer it has already trimmed. `usable()` refuses any sample that lacks one of the reported counters,
and `sightings()` prints how many samples it discarded and why, so the denominator is never quietly
smaller. A soak whose every line arrived cut now exits with a refusal instead of reporting zeros.

**Two things this caught about itself, both worth more than the fix.** My first version of `read_stream`
assigned `out = stats_lines(text)` where it should extend: the buffer was already trimmed to the tail, so the
completed lines of earlier chunks existed nowhere, and a 75-second soak reported **zero readings on a channel
that was demonstrably printing eleven**. Only running it against the device found that; the planted controls
passed. And one planted control failed for the right reason - my synthetic dedupe lines were short, and the
new field filter correctly rejected them as cut, which is the guard working on its own author.

The promoted fixture is 38 distinct readings over t=89,671..95,256 s of one session, 0 cut lines, with
`scared` non-zero in 4 samples and `insp` in 3. Its header is generated from the bytes under it, including
the contiguous sample runs, so a reader can check the provenance claim against the file itself. Related
corrections to two claims I had already committed (the "1.8-3.3%" rate, which conflated a per-fish window
with a school-level catch rate) are recorded in 18aw and the DECISION-LOG entry.

Also measured the hard way: the Roku debug console is **single-client**. A second connection while a soak
holds it receives 39 bytes and then EOF, which is what two "the device went quiet" scares turned out to be.
That is now in the runbook's console section rather than being rediscovered next time.

Probe `pilot/beh01_hardware_probe.py` is report-only, 12/12 planted controls. No device state changed,
nothing deployed, no gate touched.


## 18az. The last shipped eye failure is not fused paint: the width rule cannot count this fish's eye

The FUSED-BAND row said the cause was UNMEASURED, and asked which of two things it was: paint joined
across the eye row, or a gap test aimed at the wrong rows. It also said the rung "has never had a planted
control of its own" - which is half wrong, and the half that is wrong is why nobody had read the label
carefully. `eye_readability_selftest.py` 282-288 plants a fused synthetic head AND the queen v3 fixtures, so
the rung does have controls; what it never had was a control showing what the label means, because the label
is a statement about segment count and reads like a statement about paint.

**What the shipped literal actually says.** `eye_readability_probe.py` 635-643: an L1-passing cell whose eye
row has fewer than two dark segments wide enough to count gets `fused band (eye row lacks bright gap)`. Every
such cell gets that one string, whatever the reason. So the fleet record has been reporting a diagnosis when
it holds only a count.

**The measurement.** `pilot/fused_band_anatomy.py` (report-only, 9 controls when this ran, now 12) imports the shipped rung and
calls `_eval_eye_row`; it reimplements nothing, and it refuses to speak unless the replay matches
`eye_readability_gate.json` field for field - band rows 147-155, head-row width 276, one segment x276-305, 36
gap columns, head mean 89.0, L2 false: all reproduced from the shipped bytes. On top of that replay it
measures the one quantity the published record does not hold: how wide the pupil's own dark cluster is
against the eye diameter the ring law itself chose.

The puffer's painted eye is **1 native pixel wide and 2 tall** (6 x 12 px at the rung's 6x scale), on a head
row 46 native px wide. `SEG_MIN_W` is 0.08 of the HEAD, so a segment must reach **3.7 native px** - the eye
is short of the bar by nearly 4x. That floor does not care where the band is placed, which is why the row's
"wrong rows" hypothesis is also not the cause: measured row by row, the pupil's cluster is 6 px at every one
of them. The single segment the rung did accept sits 112 px (6x) in front of the eye, on what the panel shows
to be a body stripe.

**So the label is wrong, and the fleet is wider than the label.** Of the 16 published records, 10 pass the
eye-row law. In only **5** of those 10 does an accepted segment actually sit on the pupil the ring law
measured. The other five pass on segments standing somewhere else on the head. That is the same failure the
puffer shows, just wearing a PASS: the rung is counting dark shapes, and on a striped fish the stripes are
the dark shapes.

**What the planted controls settled.** A synthetic fused mass is convicted as `fused band` with a pupil
cluster 11.6x the eye diameter - fusion looks like that. The same un-fused planted eye, nothing joined,
printed at three head widths, gets the puffer's exact string at all three (0.8-1.1x the disc, no segment
reaching the floor). So the classifier in this tool separates the two causes, and the puffer lands on the
threshold side. The ratio that separates them (cluster width over the ring law's own disc diameter) is
measured, not invented: 11.6 fused, 0.67 for this fish.

**One bug of my own, caught by the panel and not by the code.** The row table sliced `M[y]` (1-D), so
`.any(axis=0)` collapsed each single row to a scalar and every per-row head width printed 1 px. The band
numbers were right, which is exactly how a wrong table survives. A geometry control now pins it: a row's
opaque width must sit between the widest dark cluster inside it and the band's own width. And the band itself
straddles two head widths - rows 147-149 measure 228 px, rows 150-155 measure 276 px, so the floor moves
from 18 to 22 px partway through the published band. I looked at the render before quoting it, which is how
the stripe-versus-eye claim got checked against the art rather than only against the numbers.

No art touched, no threshold changed, no verdict moved: the puffer still ships as FAIL in the gate record.
Both roads forward need a word - retune the rung, or re-cut the art with a legible eye - so this opens
**V-58** rather than picking. Panel `shots/FUSED-BAND/band_anatomy.png`, readings beside it, instrument
report-only at 9/9 controls (12/12 since the panel repairs of 18ba). `check_all` 44/0/0.


## 18ba. What the device will and will not tell us about the screensaver picker

SET-01 has been carrying one sentence for two installs: the deploy gate prints `MANUAL CHECK REQUIRED:
Settings > Theme > Screensavers - confirm 'Aquarium' is listed and selected`, nobody has answered it, and so
builds 46 and 47 are "installed" rather than "in use". The row's premise was that Roku has no picker API.
I went to measure the premise, because a manual check that can be automated should be, and to find out what
the runtime evidence we already accept actually proves.

**The census, saved as `pilot/set01_picker_census.py` -> `shots/SET-01/picker_census.txt` (02:45 capture, the
file the hub serves; an 02:30 pilot run gave the same readings).**
Three endpoints answer. `/query/active-app` returns two elements:
`<app id="562859" type="home" version="26.40.12" ui-location="home">Roku Dynamic Menu</app>` and
`<screensaver id="dev" type="ssvr" version="0.25.47">Aquarium</screensaver>`. `/query/apps` (17 lines) lists
the installed apps - Hulu, HBO Max, Netflix, Prime Video, YouTube, Disney Plus and the rest - and no
screensaver at all, which is why the gate cannot use that endpoint and why its absence is not "not
installed". `/query/device-info` (82 lines) offers exactly one screensaver-shaped key,
`<has-mobile-screensaver>false</...>`, a statement about the phone app rather than about our channel.
`/query/systeminfo` does not exist on this firmware: HTTP 404, so it says nothing either way - my first
draft of this section wrote that down as a fourth negative finding, which it is not. So the premise stands:
**there is no list, and no selected-entry field.** The gate's line is correct, and I am leaving it alone -
editing what the gate prints is a gate word anyway.

(My first attempt at this census asked port 8085 and got silence, which is what a telnet console answers an
HTTP request with. ECP is 8060; 8085 and 8087 are consoles. Worth writing down because "the device is quiet"
and "you knocked on the wrong door" look identical from the outside.)

**What active-app does prove, and what it does not.** It names the *running* screensaver context: our dev
build, id `dev`, type `ssvr`, version 0.25.47. Proof that it is live and not a config echo came from the
console: a 25 s listen at 02:19 gave 9 complete readings, t=97,899..98,380 s, and a 120 s listen ending
02:24:56 gave 12 more, t=98,019..98,680 s, and the census's own 90 s listen at 02:45 gave 8 more,
t=99,521..99,942 s - all with zero cut lines. That is the same session the soak fixture recorded (its last
reading is t=95,256 s) and the same one the window fixture opened at t=2,463 s, so the channel's own uptime
counter now reads 27.8 h and has advanced 27.1 h beyond that first saved reading with no restart. What none
of it can prove is *how* the session came to exist. Selecting a screensaver in the picker launches a preview
of it, and the OS starting the selected screensaver after the idle wait produces the same element: both are
`type="ssvr"` with id `dev`. Nothing on the network tells a chosen screensaver from a previewed one.

**So the decisive witness is not a picture, it is a restart.** A hand on the remote cannot make the OS
start a screensaver by itself, and a preview does not survive leaving the page it was launched from. An
unassisted start - the aquarium appearing on its own after the wait - therefore means "selected". That
needed an instrument, because the console's habit of replaying its buffer is exactly the way to invent one:
a fresh connection can hand back yesterday's `start` line as if it had just happened. So
`pilot/beh01_hardware_probe.py --starts=SECONDS` keeps the per-connection stream and counts a start line
only when a stats line arrived *before it on the same connection*, i.e. the session was already printing when
a new one began. A start that lands exactly on a reconnect boundary is filed as replay-only and missed, which
is the correct bias: the tool can under-report the OS choosing us, never invent it. Three controls, 15/15
overall, and a 120 s live run reporting 0 unassisted starts on a session that is 26.6 h old - which is the
honest result, because the running instance has to exit before the OS can start another one. The wait that
matters is the one after a deploy, and it is free to run then.

**One field, so the next witness knows what to wait for.** The start line now carries `sswait=N`, the
user's own screensaver wait time in minutes from `roAppManager.GetScreensaverTimeout()`, printed as `?` when
the call is unavailable. It cannot name the selection; it does say how long a witness must watch for the
unassisted start, and `?` rather than nothing if the API is missing, because absent reading as 0 would be the
same lie this row was about (0 is a real answer here: it means the screensaver is off). It reaches the
device only at the next deploy, so it is preparation, not evidence.

**The FUSED-BAND panel, corrected by its own gate.** Committing `fused_band_anatomy.py` turned `check_all`
red on `font-guard`, and it was right: my panel drew every caption with `ImageDraw.Draw(...).text(...)` and no
`font=`, which is Pillow's tiny default bitmap face, and the long captions were wider than the narrow crop the
panel was built around. Two things about that are worth keeping. First, I had looked at the rendered panel
and passed it; the clipping was visible and I did not treat it as a fault, which is the sign-off-assets law
saying "look at the render" and meaning *look*. Second, the command I read as the guard - `panel_font.py`
with no arguments - is not the guard: it resolves the four role fonts and prints a PASS about that, while the
tracked-file scan is `--guard`. A generator's message is not the gate, same lesson as the hub. The panel now
draws through `panel_font.load` (which raises rather than falling back), wraps to the canvas, and refuses to
render a caption that still overflows or that needs more than three lines. Fixing the canvas arithmetic
produced the round's best control result: it first sized the canvas *from* the wrapped lines while wrapping to
a guessed 760 px, the geometry control measured 756 px against a 760 px text area, and that 4 px overhang is
what the control exists to catch. Controls went from 9 to 12 (fitted lines, refusal on an unbreakable word,
legible face), and the rebuilt panel was viewed before anything below it was quoted.

No device state changed, nothing deployed, no gate's judgement altered. The census is
`pilot/set01_picker_census.py` (report-only, 8/8 controls - including a planted endpoint that *does* name
the chosen saver, so "no picker API" stays a measurement the tool could contradict; a planted unreachable
device, so a blank table cannot be published as a negative finding; and two controls on its own evidence
picture, one of which caught a formatter of mine that dropped a tag's value), its digest is
`shots/SET-01/picker_census.txt`, and the picture is `shots/SET-01/picker_census.png`. `check_all` 44/0/0,
anatomy 12/12, probe 15/15, census 8/8.


## 18bb. The fleet claim got its own served table, and it agreed with me

V-58's larger finding was written into the record as a sentence: of 16 published eye-row records, 10 pass
that law, and in only 5 does an accepted segment actually sit on the pupil the ring law measured. A card that
quotes a count needs the count on the hub, not just in prose, so `fused_band_anatomy.py --fleet` now writes
`shots/FUSED-BAND/fleet_eye_row.txt`: one row per species - L2, verdict, segment count, whether a segment
covers the measured pupil, and the distance to the nearest accepted segment. Re-run at 03:05, it reproduces
16 / 10 / 5 exactly, and names the five striped passes: flame_angel, humuhumu, pacific_blue_tang,
queen_angelfish, raccoon_butterfly. The puffer is the only record carrying the `fused band` label.

The control for it is the one I want on the record, because it failed first. I wrote a synthetic gate with
a known mix - three records, two passing, one passing on a stripe, one failing with the fused-band label - and
asserted the table would say the label list was empty. It was not: my fixture deliberately carries the label,
and the tool reported it. The expectation was the bug, not the table, which is the point of planting a fixture
whose answer you can compute by hand: a hardcoded 16/10/5 survives the real file and dies on the fake one.
Controls 12 -> 13 (10 planted, 3 self-consistency), and the card now says thirteen with its evidence list
carrying the table.

One drafting fault of mine worth writing down: splicing that evidence line by string anchor broke the file
twice, once as an unterminated literal and once as a double comma, because I appended a comma the element
already had. The reusable emitter is in `tmp/hub_splice.py` and it now proves its own work the only way that
counts - `ast.literal_eval` of the candidate block must equal the intended string, and the whole module
must `compile`, or the file is left alone. Its first run of that test failed on an untouched card:
`reef05r-closed` holds a double space, which my word-split emitter quietly collapsed to one - so the
emitter is byte-exact now, carrying each word together with the spaces that follow it, and all 86 cards
round-trip through it.

## 18bc. A picker question that turned out to be a pipeline question, and the three probes that proved it

V-53 asked a person to say where the eye is on the four palest fish. The answer came back as something else:
on the convict tang and the humuhumu a dark stripe runs across the eye area and does not survive the bake, the
Hawaiian sergeant model may itself be bad, and only the yellow tang is correctly targeted. That is a better
question than the one I asked, so the anchors stopped being the deliverable and three report-only probes were
written to answer the new one in pixels (`pilot/eye_pale_bake_loss.py`, `eye_pale_spot_check.py`,
`eye_pale_law_reach.py`; committed `f9da5ce`).

The measurement overturned my own framing twice. First: all four *source renders* have a real eye - a pupil at
luma 3.1 / 4.3 / 7.6 / 11.3 carried by its own ring at 152.8 / 162.2 / 76.7 / 112.7, a 10 to 49 times step - and
the shipped head-on cells do not, so the eye is lost between render and cell. That is neither the V-56 defect
class (pigment never painted) nor purely a blind checker, and the mechanism is in `CREDITS.md`: the head-on
cell is a warp of one magenta-keyed side view (`swim.py --frames 24 --turn --fill-holes`), and a side view has
no front-facing eye to donate. Second: I was about to record "the ring bar is unreachable on pale fish", so I
tested it, and 0 of 9 out-of-range species cannot reach their own bar. The yellow tang's real problem is size:
its disc is 0.67 native px in radius and the law's band reaches 1.33, while an eye of that species is 3.84
native px across, so the band the law reads is inside the eye. That is the puffer's instrument limit proven on
a human-confirmed eye rather than argued from a striped fish, and it matches the row's
`frames_with_full_law_pass=0`.

Scale came out of the same arithmetic and is now on the hub (`shots/EYE-BAKE/scale.txt`): the eyes are 2.19 /
2.71 / 2.82 / 3.84 native px wide, and the gate's discs are r=4/5/7 = 0.67 to 1.17 native px. A checker whose
sampling annulus is smaller than the feature cannot see the feature, which is the fleet-wide reason the pale
rows are not one number's fault.

Four faults of mine, all caught before the record, all worth keeping. My shape probe called every fish a
bar because it took the largest dark thing in the window instead of the thing at the point, and its fill ratio
could exceed 1 from an `xs.max() - ys.min()` typo - fixed with a seed-at-the-dark-pixel test plus a control
that an eye painted *beside* a stripe must still read as an eye. A two-threshold pupil-versus-marking split
failed its own controls (a same-colour stripe and pupil are inseparable by luma), so it was deleted instead
of tuned. Two caption canvases clipped their own evidence, which is why panel widths are now measured with
`textlength` rather than guessed. And the word "photograph" was wrong: those four files are renders of our
own GLBs, so every card and probe now says "source render".

The result is a new verdict, not a closed one: V-60 asks whether to film the pale head-on frames from the
GLB, paint an eye into the cell, or record the species as shipping eyeless. Film is the recommendation and it
is nearly free to test, because V-54 already approved a head-on camera run on the spotfin - one pass answers
both cards. Nothing shipped on my word: no threshold, rule, asset or deployed byte moved, and the three probes
report only.

## 18bd. The instrument built to obey an order, which instead cancelled it

V-56 was signed "paint the ring into the source skin and re-bake". The first tool for that job was
`pilot/eye_ring_source_trace.py`: follow the periocular pigment through every file that could lose it,
and report. It never got to paint anything. It cancelled the order instead, twice over, and the
correction is the round's record.

The signed number was "593 px of that colour in 2.7 million, densest patch a fin edge". It had been
produced by searching the GLB texture for a colour sampled off the SHIPPED sprite. That colour is the
shading the bake drew - ring 84.2 against a 133.8 flank - not the paint in the drawing. Read the ring
colour off the file the bake actually uses and the same texture holds 265 px of it at its own pupil,
419 in its head box and 1,040 across the sheet, beating the head around it by 43.5 luma. The skin was
never bare. And the skin is not even in the path: `swim.py` bakes `tools/fish-photo/cut/<stem>.png`, so
painting a GLB texture could not have reached these frames at any cost.

The other half of the correction is a claim of mine from earlier the same day, that the shipped cell
carries no ring. It does. Measured against the head immediately around the pupil it is +10.0 luma for
the garibaldi and +15.8 for the mandarin. What is missing is not the marking but its area: 353 px of
ring colour at the pupil in the bake input, 2 px in the shipped cell; 3,724 in its head box against 6.

Two laws came out of getting that wrong.

**Report both luma references, never one.** "Step over the body band" samples an annulus 5-10 pupil radii
out, which is a different piece of anatomy in every file. On the cutout it lands on a dark lateral
stripe, so the ring beats it by +50.5; on the shipped cell it lands on the lit flank, and the same ring
reads -49.6. The sign flips mid-pipeline on one fish. Only "step over the head around it" is a sentence
about the fish rather than about which pixels the reference happened to catch.

**A detection floor is not a quality bar.** The first sweep painted ring widths and reported that every
width survived, which bounded nothing - a real periocular ring is not thin, it is a broken highlight. The
variable is coverage. Painted solid, 22 px of the pigment reach the sprite; at half the annulus, 3 px; at
5%, 1 px. The shipped cell sits at 2, so a solid band is measured to read about eleven times stronger,
and the file to paint is the cutout. The `>= 2 px` test stays a floor, labelled as one, with the surviving
count quoted beside it.

The mandarin refused to be measured, and that is also a result. Its periocular band is a red crescent
crossed by a blue band over an orange head: the pixels the probe selects deviate from their own median by
66 total RGB at the median, 226 at the ninth decile, where the garibaldi's gold ring sits at 41 and 128.
One query colour cannot name a blend, so counting it elsewhere on the fish counts nothing. Colour counts,
reduction and sweep are refused for that species; its luma steps are still measured. The threshold between
them, 50, was set between two fish, and the selftest says so out loud rather than implying a fleet law.

Four instrument faults, each caught by a control planted after the failure rather than before it. A
luma-cut "opaque" mask throws away the very pupil it is hunting, because a pupil and a black backdrop are
equally dark - the mask must be the file's own alpha. Measuring a stage over its whole frame made a
correctly mapped pupil fail the darkness test, since on a flat render the water is darker than the fish. A
colour cut on the GLB texture ate that fish's dark pigment, so every stage now declares its mask kind -
`alpha`, `chroma` or `frame` - and only the inferred kind is guarded against a failed separation. And the
old wrong method is itself a control now: query a shipped sheet's shading colour on a skin that does carry
a ring, and the tool must answer "no pigment", which demonstrates the historical bug instead of asserting
it. 17 controls, selftest 0 fail.

One free finding, from trying to line the flat render up with the cutout. The skin's sidecar records a
`pose.crop` of 988x666 at (250,169); the fish actually occupies a measured 992x670 at (496,335) of that
source render. Same size, different origin, so the GLB texture was cut from another vintage of the source -
and the stage is registered from measured pixel boxes instead of the recorded one. Crop boxes in the
provenance tables are claims, not measurements.

Nothing was painted, promoted, deployed or re-staged. The art word is back in the human's hands as V-61,
with the routes restated against the corrected diagnosis, and the recommendation moved from "paint the
skin" to "paint the cutout, garibaldi first, because it is the one marking that is a single colour".
