# Hawaiian hermit crab (v0.18.0)

The left-handed hermit crab (*Calcinus laevimanus*) uses a public-domain
photograph by Alex Giltjes (`Haplochromis`). See `../REFERENCES.md` for the
Commons source.

`hermit_crab.py` applies a hand-drawn matte, separates the walking-leg region,
and rotates it through a four-frame crawl while the shell bobs slightly. It
writes pre-flipped 64×52 px sheets and two previews. Each direction uses 52 KiB
decoded; both packaged sheets total about 11 KB.

Regenerate:

```bash
python tools/fish-photo/hermit-crab/hermit_crab.py
```

The game loads only the current direction and light tint for a walk, replaces
the bitmap on light changes, and releases everything after the crab exits.
