# Simulator helpers (brs-node)

Dev-only scripts used to make the behavior preview (v0.13.0). Paths assume the
box layout (`/workspace/aq-tools` with `mkvariant.sh`, `/workspace/roku-aquarium`, Node 22 in
`/workspace/node22`); edit them for another machine.

- `mkvariant.sh name forceHour hoursPerSecond [diagSec]` - copy manifest/source/images into
  `/workspace/aq-tools/var_<name>/`, patch `dayCycleDebug()` (fixed hour / fast clock) and the
  stats interval, zip to `var_<name>.zip`. The other `mk*.sh` scripts call it and patch more.
- `snap.py zip out.png seconds` - run brs-node with `-s out.png` and send Ctrl-S after
  `seconds` to save one screenshot.

- `mkdemo.py` - patch a `var_demo` variant: predator + prey species only, faster
  dash cooldown, an on-screen event label (demo only, not shipped).
- `multisnap.py zip outdir start n step` - capture `n` screenshots every `step`
  seconds from brs-node (`-s` + Ctrl-S), ~10 fps max.
- `finddash.py outdir` - list frames whose label shows a DASH event.

- `mkclean.sh name hour diagSec`: demo timing for the v0.15.0 cleaning station
  and feeding (short station/graze/food timers, more tangs, parrotfish and anthias).
- `multisnap2.py`: same as `multisnap.py` but without `-a`, so `print` output
  stays in `log.txt` next to the `[snap N]` markers. Use it to find the frames
  where an event happened.
- `mkterr.sh name hour diagSec`: demo timing for v0.16.0 territory / hiding
  (guards claim zones at once and often; humuhumu, Achilles tang and anthias
  only).
- `mkold.sh name hour`: a variant of branch `feat/cleaning` (v0.15.0) at a fixed
  hour, used for the v0.15 vs v0.16 lighting comparison.
- `mkvisit.sh name hour diagSec`: demo timing for v0.17.0 rare visitors (first
  visit after 4 s, then every 4 s, cycling turtle, ray, shark; the ray at mid
  depth, the turtle always stops to nibble; species rotation every 6 s; the
  wait for the retired species' art is cut to 3 s, so demo memory is not flat).
