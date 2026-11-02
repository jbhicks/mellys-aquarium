# Reef scenery renderer (offline, procedural)
Run: `/workspace/fish-render/.venv/bin/python scenery/build_scene.py` (~80 s). Outputs: scenery/out/*.png + manifest.json,
previews in preview/scenery_*.png / scenery_sway.gif.
- scenecore.py: Elem (2.5D height/albedo element), Layer (lighting, AO, sky occlusion, water fog, supersample), add(base=, settle=)
- elements.py: rocks/ledge (basalt + coralline + turf), cauliflower, lobe, finger, montipora, brain (rd.py Gray-Scott), sea fan, halimeda, codium, urchins
- plants.py: seagrass, limu (Sargassum-like), anemone (t in [0,1) sway frames)
- build_scene.py: composition, sand floor (perspective ripples, rubble, contact shadows), sprites, manifest, night tints, previews
