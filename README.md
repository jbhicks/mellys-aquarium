# Aquarium

An open aquarium screensaver for Roku: a sunlit **Hawaiian reef** with photo-real
fish, a living reef, and a day/night cycle that follows the real sun. It replaces
Roku's "Aquatic Life" screensaver (the SereneScreen Marine Aquarium classic),
which retires on Dec 1, 2026.

![Aquarium v0.18.0 menpachi night pool render](docs/devlog/17-menpachi-v0.18-night.jpg)

- **[docs/DEVLOG.md](docs/DEVLOG.md):** the development blog, which tells how this went
  from math-drawn ovals to a photo-real reef in 17 versions.
- **[docs/HANDOFF.md](docs/HANDOFF.md):** everything a new developer or agent needs:
  preferences, PR stack, code map, build, deploy, budgets, backlog and next steps.

## Features (v0.18.0)

- **Fish:** 11 Hawaiian reef species, plus a cleaner wrasse and night-only menpachi.
  - Most fish are generated from Wikimedia Commons reference photos, chroma-keyed,
    and warped offline into 6-frame swim loops. The menpachi uses a public-domain
    NOAA photograph with the same offline swim treatment.
  - Species: yellow tang, moorish idol, humuhumu, raccoon and ornate butterflyfish,
    saddle wrasse, parrotfish, anthias, stripebelly puffer, convict and achilles tangs.
  - They swim at near, mid and far depths, and the far fish pass behind the
    midground reef.
  - Fish enter from one edge and leave from the other.
- **Reef:** a pre-rendered reef of lava rock, coral and rippled sand.
  - Photo limu, sea grass and glass anemones grow out of the rock and sway in
    the surge.
  - Animated caustics light the sand.
- **Light:** dawn, day, sunset, dusk and night follow the **real sunrise and
  sunset** for the site set in the manifest (`aquarium_lat` / `aquarium_lon`,
  Phoenix by default).
  - The palette runs deep blue and indigo, with a moonbeam at night.
  - Marine snow by day; faint bioluminescence at night.
- **Behaviors:**
  - Fish have traits; they school and flee from predators.
  - Wrasse and humuhumu make predator dashes.
  - A camouflage **octopus** sits hidden on the rock and reveals itself.
  - A **cleaning station** where a Hawaiian cleaner wrasse services clients.
  - Grazing, parrotfish sand puffs, plankton picks and drifting food clouds.
  - **Territory** guards chase intruders off, and anthias **hide** behind the reef.
  - A four-fish **menpachi night pool** emerges at dusk and returns to the reef
    at dawn, using one of the existing live-species slots.
- **Rare visitors** come every 8–12 minutes: a **honu** (green sea turtle), a
  **hihimanu** (spotted eagle ray) and a **mano** (whitetip reef shark). The shark
  is more likely at night.
- **Performance:** runs at the 33 fps cap on a Roku Streaming Stick Plus
  (3830R, Roku OS 15.3.4), measured on device through v0.16.0. The zip is about
  3.4 MB, under the 3.5 MB budget.

It is built on the classic 2D API (`roScreen` + `roCompositor`), so it runs both
on real Roku hardware and in the [brs-engine](https://github.com/lvcabral/brs-engine)
simulator.

## Layout

- `manifest`: the channel manifest (public screensaver, HD/FHD, site lat/lon).
- `source/main.brs`: the whole app (`RunScreenSaver` / `RunUserInterface`). The
  section map is in [HANDOFF §4](docs/HANDOFF.md#4-repo-layout).
- Art:
  - `images/fish/`: fish sheets `<species>_r.png` plus a pre-flipped `_l.png`.
  - `images/scenery/`: reef layers, sway sheets, caustics and `manifest.json`.
  - `images/octopus/`: octopus art.
  - `images/visitors/`: rare visitor sheets.
- Art pipelines:
  - `tools/fish-photo/`: the photo-real pipeline (`cutout.py`, `swim.py`).
    Subfolders hold plants, the octopus and the visitors. `PROMPTS.md` has the
    prompts and `REFERENCES.md` has the Commons references and licenses.
  - `tools/fish-render/`: the earlier procedural fish renderer. Its
    `scenery/` subfolder is the reef renderer.
- Build and test tools:
  - `tools/sim/`: brs-node demo variants and screenshot helpers.
  - `tools/package.py`: builds `dist/aquarium.zip`.
  - `tools/make_images.py`: icons and splash.

## Develop

```bash
# Node >= 22 (brs-node 2.6.2)
npx -p brighterscript bsc --project bsconfig.json   # lint
python3 tools/package.py                            # -> dist/aquarium.zip (keep <= 3.5 MB)
npx brs-node dist/aquarium.zip -a 100               # headless simulator run (stats on stdout)
```

Pipelines for regenerating the art are covered in
[HANDOFF §9](docs/HANDOFF.md#9-asset-pipelines) and the READMEs under `tools/`.
Note that brs-node over-brightens low-alpha layers such as the caustics, so judge
those on a TV.

## Install on a Roku

1. Enable developer mode on the Roku: press Home ×3, Up ×2, Right, Left, Right,
   Left, Right, then set a web password.
2. Open `http://<roku-ip>/`, sign in as `rokudev`, and upload `dist/aquarium.zip`.
   You can also script it:
   `curl --digest -u "rokudev:$ROKU_DEV_PASSWORD" -F mysubmit=Install -F archive=@dist/aquarium.zip http://<roku-ip>/plugin_install`
3. Make it the screensaver: Settings → Theme → Screensavers → Aquarium.

Any key press exits the screensaver. The debug console is at
`telnet <roku-ip> 8085`; a `[aquarium] stats` line prints every 60 s.

## Docs

- [docs/DEVLOG.md](docs/DEVLOG.md): the development blog.
- [docs/HANDOFF.md](docs/HANDOFF.md): the agent and developer handoff.
- [docs/ROADMAP.md](docs/ROADMAP.md): the plan and status, Phases 1–9, and art direction.
- [docs/DEVNOTES.md](docs/DEVNOTES.md): architecture, BrightScript gotchas, device
  inventory, and deploy and debug commands.
