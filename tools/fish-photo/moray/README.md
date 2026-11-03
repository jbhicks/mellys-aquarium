# Yellowmargin moray (v0.18.0)

The puhi (*Gymnothorax flavimarginatus*) uses a CC0 photograph by Jean-Paul
Boerekamps, not a generated image. See `../REFERENCES.md` for the Commons source.

`moray.py` cuts out the head with a hand-drawn matte, flips it to face left,
brightens it slightly, and places four emergence positions behind the actual
`fg_right.png` pixels. Including the rock in each frame lets the game draw the
moray after the compositor while keeping the rear body occluded and applying
the same day/night tint as the foreground.

Regenerate the cutout, palette sheet, and offline preview:

```bash
python tools/fish-photo/moray/moray.py
```

Outputs:

- `cut/yellowmargin_moray.png` — reusable straight-alpha source cutout.
- `../../images/moray/peek.png` — four 128×104 frames, 208 KiB decoded.
- `../../../dist/moray-preview.jpg` — placement preview (not packaged).

The sheet is loaded only while the moray is visible and dropped after it
retreats. Visitor art waits until this sheet has been released.
