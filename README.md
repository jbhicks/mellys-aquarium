# Aquarium

An open aquarium screensaver for Roku, inspired by the SereneScreen Marine
Aquarium classic (Roku's "Aquatic Life" screensaver, retiring Dec 1, 2026).
No copyrighted assets: all art is procedural (math only).

Fish (v0.7.0) are 11 Hawaiian reef species (yellow tang, moorish idol,
humuhumu, raccoon and ornate butterflyfish, saddle wrasse, parrotfish,
anthias, stripebelly puffer, convict and achilles tangs) pre-rendered
offline by `tools/fish-render` into 4-frame swim-cycle sprite sheets
(`images/fish/`, right-facing plus pre-flipped left-facing). On the Roku they
are only moved and frame-stepped: anthias school tightly, tangs loosely,
parrotfish scatter schools, butterflies travel in pairs, and fish swim in
from the edges and leave freely. Three depth layers (near / mid / far, far
smaller and tinted toward the water), a day/night cycle from local time
with fish dimmed at night, bubbles, marine snow and night bioluminescence.

The reef (v0.8.0) is pre-rendered scenery from `tools/fish-render/scenery`
(`images/scenery/` + `manifest.json`):
- A background reef and a sand floor with ripples.
- A midground reef and left/right foreground rock outcrops with coral
  (cauliflower, lobe, finger, montipora, brain, sea fans, urchins).
- Swaying limu, sea grass and an anemone.

Fish swim between the layers: far fish pass behind the midground reef, and
near fish pass in front of it but behind the foreground rocks. Every layer
gets its own night tint, and bubbles rise from vents in the reef.

Built on the classic 2D API (`roScreen` + `roCompositor`) so it runs both on
real Roku hardware and in the [brs-engine](https://github.com/lvcabral/brs-engine)
simulator.

## Layout

- `manifest` — channel manifest (screensaver entry, HD/FHD)
- `source/main.brs` — the whole screensaver (`RunScreenSaver` / `RunUserInterface`)
- `images/` — generated icons and splash screens (`tools/make_images.py`)
- `images/fish/` — fish sprite sheets `<species>_r.png` / `<species>_l.png`
- `images/scenery/` — reef layers, sway sheets and `manifest.json`
  (positions, draw order, sprite placements, night tints)
- `tools/fish-render/scenery/` — offline reef scenery renderer
  (`build_scene.py`, output in `scenery/out/`, copy to `images/scenery/`)
- `tools/fish-render/` — offline fish renderer (see its README) and
  `make_sheets.py`, which renders, downscales to on-screen size and writes
  `images/fish/`
- `tools/package.py` — builds `dist/aquarium.zip` for sideloading
- `tools/make_images.py` — regenerates the PNG art

## Develop

```bash
# lint / syntax check
npx -p brighterscript bsc --project bsconfig.json

# run locally in the simulator (ASCII screen mode)
npx brs-node dist/aquarium.zip -a 100

# package for sideload
python tools/package.py

# regenerate fish sprite sheets (Python 3 + numpy, Pillow, scipy)
cd tools/fish-render && python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python make_sheets.py        # render 4 frames -> downscale -> ../../images/fish
.venv/bin/python scenery/build_scene.py && cp scenery/out/* ../../images/scenery/   # reef (~80 s)
```

## Install on a Roku

1. Enable developer mode on the Roku (Home ×3, Up ×2, Right, Left, Right,
   Left, Right), set a web password.
2. Open `http://<roku-ip>/`, sign in as `rokudev`, upload `dist/aquarium.zip`.
3. Select it: Settings → Theme → Screensavers → Aquarium.

Any key press exits the screensaver.

## Docs

- [docs/ROADMAP.md](docs/ROADMAP.md) — the plan: 3D-look fish, swim
  animation, coral/rocks/sand, creature behavior
- [docs/DEVNOTES.md](docs/DEVNOTES.md) — architecture, BrightScript gotchas,
  device inventory, deploy/debug commands
