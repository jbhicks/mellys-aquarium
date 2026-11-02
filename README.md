# Aquarium

An open aquarium screensaver for Roku, inspired by the SereneScreen Marine
Aquarium classic (Roku's "Aquatic Life" screensaver, retiring Dec 1, 2026).
Everything is drawn procedurally at runtime — no copyrighted assets.

Fish are procedurally generated: each "species" gets randomized colors (HSV),
body proportions, tail shape, optional stripes, spots, and a dorsal fin, and
individuals are rendered with their own size jitter. Fish swim in from the
screen edges, occasionally change direction, and leave the tank when their
time is up; new species drift into the gene pool every half minute or so.

Built on the classic 2D API (`roScreen` + `roCompositor`) so it runs both on
real Roku hardware and in the [brs-engine](https://github.com/lvcabral/brs-engine)
simulator.

## Layout

- `manifest` — channel manifest (screensaver entry, HD/FHD)
- `source/main.brs` — the whole screensaver (`RunScreenSaver` / `RunUserInterface`)
- `images/` — generated icons and splash screens (`tools/make_images.py`)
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
