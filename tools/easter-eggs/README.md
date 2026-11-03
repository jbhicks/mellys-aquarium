# Easter eggs

## Baited hook (v0.18.0)

`hook.py` renders a 40×220 px transparent J-hook, fishing line, and brown bait
scrap with Pillow. No external image or generated-photo source is used.

```bash
python tools/easter-eggs/hook.py
```

Outputs:

- `images/easter-eggs/hook_baited.png`
- `images/easter-eggs/hook_empty.png`
- `dist/baited-hook-preview.jpg` (not packaged)

The game lowers the hook into open water, lets a nearby fish take the bait or
ignore it, and reels out. Only one light-tinted bitmap (about 34 KiB) is held at
a time and all art is released afterward.
