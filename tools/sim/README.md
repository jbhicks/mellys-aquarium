# Simulator helpers (brs-node)

Dev-only scripts used to make the behavior preview (v0.13.0). Paths assume the
box layout (`/workspace/aq-tools` with `mkvariant.sh`).

- `mkdemo.py` - patch a `var_demo` variant: predator + prey species only, faster
  dash cooldown, an on-screen event label (demo only, not shipped).
- `multisnap.py zip outdir start n step` - capture `n` screenshots every `step`
  seconds from brs-node (`-s` + Ctrl-S), ~10 fps max.
- `finddash.py outdir` - list frames whose label shows a DASH event.
