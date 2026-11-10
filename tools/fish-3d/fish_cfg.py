"""Species configuration for the fish-3d render pipeline (v0.18.x fleet).

Each entry: the GLB geometry base (relative to tools/fish-3d/models/), the
src skin image (tools/fish-photo/src/), optional thickness inflation for
morphing a base sculpt to a rounder species, and optional overrides.
Licenses per model live in CREDITS.md.
"""

SPECIES = {
    "yellow_tang": dict(model="yellow_tang.glb", src="yellow_tang.jpg"),
    "convict_tang": dict(model="yellow_tang.glb", src="convict_tang.jpg"),
    "achilles_tang": dict(model="yellow_tang.glb", src="achilles_tang.jpg"),
    "moorish_idol": dict(loft=True, src="moorish_idol.jpg", thick=0.9),
    "raccoon_butterfly": dict(loft=True, src="raccoon_butterfly.jpg", thick=1.0),
    "ornate_butterfly": dict(loft=True, src="ornate_butterfly.jpg", thick=0.95),
    # WebGL fleet needed flip (s tail-first, nose at -Z in export). Future GLTF
    # exports correct this; re-export + rebuild *_webgl.glb to drop main.js flip.
    "humuhumu": dict(model="orange_lined_triggerfish_-_balistapus_undulatus.glb",
                     src="humuhumu.jpg", gltf_s_flip=True, gltf_rot_y_180=True),
    # prep auto-detection mislabels this photo nose=left; texture/UVs need nose=right
    "parrotfish": dict(model="stylized_parrot_fish__game_ready_3d_model.glb",
                       src="parrotfish.jpg", nose="right"),
    # the RISD puffer is a porcupinefish (quills); loft the smooth stripebelly
    # from its own silhouette instead (fatter cross-section; calibrated for
    # the v0.27 lens law: total thickness = 0.22*thick*body-depth ~ 0.5, right
    # for a real stripebelly; the old pancake law made the old value moot).
    # nose=right: prep's thin-end law picked the small tail fin over the blunt
    # head, so the puffer swam tail-first (human verdict 2026-11-09; beak
    # confirmed at x=0.91 of the photo in nose_eye probe)
    "stripebelly_puffer": dict(loft=True, src="stripebelly_puffer.jpg",
                               thick=2.2, nose="right"),
    "anthias": dict(loft=True, src="anthias.jpg", thick=0.8),
    "saddle_wrasse": dict(loft=True, src="saddle_wrasse.jpg", thick=0.95),
    "cleaner_wrasse": dict(loft=True, src="cleaner_wrasse.jpg", thick=0.8),
    # anthias / saddle_wrasse / cleaner_wrasse have no viable CC-BY sculpt:
    # they get procedural loft bodies (loft_body.py, below)
    # bottom dwellers (v0.22.0): procedural src art (gen_bottom_dwellers.py)
    "moray": dict(loft=True, src="moray.jpg", thick=1.0, cell=(232, 76)),
    "garden_eel": dict(loft=True, src="garden_eel.jpg", thick=0.9, cell=(60, 70)),
    "crab": dict(loft=True, src="crab.jpg", thick=1.4, cell=(92, 58)),
}
