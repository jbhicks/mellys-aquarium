# Camouflage octopus (v0.14.0)

he'e / day octopus (*Octopus cyanea*).

1. `src/walk.jpg`, `src/jet.jpg`: GenerateImage photos on a green key, using
   Wikimedia Commons O. cyanea photos as references (a red display crawling
   octopus, a mottled camouflaged one, one jetting over sand).
2. Cut out: `../cutout.py src/walk.jpg cut/walk.png --pad 4 --no-fill` (same for the jet).
3. `octopus.py` builds `images/octopus/`:
   - It grades the walk pose to a reddish-brown mottle and colour-matches the jet to it.
   - Crawl: 6 frames of a travelling arm-curl wave, plus the mantle breathing.
   - Jet: 4 frames of the trailing arms undulating, plus a mantle squeeze.
   - Pre-flipped L/R art.
   - `crawlIn`/`jetIn`: five aligned transition poses, interpolated offline
     with signed-distance silhouettes to avoid double-body ghosting.
   - `camo_A`/`camo_B`: the fg_right rock pixels under each home, relit by the
     octopus's own relief, with the same alpha as the display art.
4. If the fg_right layer or the homes change, re-run `octopus.py`, because the
   camo images are baked from the rock pixels.

Runtime (source/main.brs, "camouflage octopus"):
- The camo images stay resident (47 KiB).
- The display sheets load one PNG per frame when a reveal starts and are
  dropped after it (peak 447 KiB with a transition sheet).
- The octopus is drawn straight to the screen after `compositor.DrawAll()`,
  using DrawObject with alpha for the crossfades and the fg_right night tint.

Demo timing for previews: `tools/sim/mkocto.sh name hour hps diagSec 0.05`.
