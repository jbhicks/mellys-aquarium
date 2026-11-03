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
    "moorish_idol": dict(model="spotfin_butterflyfish_-_chaetodon_ocellatus.glb",
                         src="moorish_idol.jpg"),
    "raccoon_butterfly": dict(model="spotfin_butterflyfish_-_chaetodon_ocellatus.glb",
                              src="raccoon_butterfly.jpg"),
    "ornate_butterfly": dict(model="spotfin_butterflyfish_-_chaetodon_ocellatus.glb",
                             src="ornate_butterfly.jpg"),
    "humuhumu": dict(model="orange_lined_triggerfish_-_balistapus_undulatus.glb",
                     src="humuhumu.jpg"),
    "parrotfish": dict(model="stylized_parrot_fish__game_ready_3d_model.glb",
                       src="parrotfish.jpg"),
    # the RISD puffer is a porcupinefish (quills); the smooth stripebelly is
    # morphed from the parrot base instead (see inflate)
    "stripebelly_puffer": dict(model="stylized_parrot_fish__game_ready_3d_model.glb",
                               src="stripebelly_puffer.jpg", inflate=1.6),
    # anthias / saddle_wrasse / cleaner_wrasse have no viable CC-BY sculpt:
    # they get procedural loft bodies (loft_body.py, below)
}
