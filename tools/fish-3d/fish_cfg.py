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
    # 2026-11-11 loft rebuild (human verdict on the recaptured sculpt: "fins on
    # both sides, it's a mess" - a generic triggerfish sculpt + planar photo card
    # cannot separate its own dorsal/anal fan from the tail fan in silhouette).
    # The loft uses the photo mask directly, so the silhouette IS the reference.
    # thick 1.6: the 0.22*thick*depth law calibrated on the puffer; an orange-lined
    # triggerfish is ~0.35 of its body depth thick.
    # grid=(rows, cols): coarser loft grid (defaults 314x448) - sized so the export
    # ships at runtime weight WITHOUT decimate_fish.py (which tore shells before).
    # (old sculpt row, kept for archaeology: model orange_lined_triggerfish_-_
    #  balistapus_undulatus.glb, gltf_s_flip + gltf_rot_y_180, decimated 600k->15k)
    "humuhumu": dict(loft=True, src="humuhumu.jpg", thick=1.6, grid=(150, 214)),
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
    # 2026-11-12 loft rebuild (the humu playbook applied to the fleet's last
    # objectively-broken fish): the photogrammetry sculpt is a 22-mesh tile
    # explosion whose baked skin is a failed bake (median lum 0!) and whose
    # merged sheet cells shatter into 10-17 alpha fragments (8.3% fill - the
    # "ghost"). Lofted from our own Cuba reference photo instead: the mask IS
    # the silhouette (nose=left confirmed by anatomy, not heuristics - pointed
    # snout + dark eye blob at cx 0.26 + dark mouth line at the left edge;
    # prep's thin-end law independently agrees). thick 1.0: Chaetodon body ~
    # 0.22 of depth (same-family raccoon_butterfly's calibrated value).
    # grid sized so the export ships at runtime weight WITHOUT decimate_fish.py
    # (the humu lesson - it tore odd-ray shells).
    # v0.25.24: reference swapped to the adopted CC BY 4.0 Jacobson-325 photo
    # (the Cuba frame measured as a washed-out individual - torso sat 0.165, 0%
    # orange - and its deep-water background needed the new --bgfield key; skin
    # recipe: prep_fish_skin --bgfield --nose right, retone gamma 1.0 / blue_k
    # 1.3 / dark-ink 0.55, see the skin sidecar + CREDITS.md lineage).
    "spotfin": dict(loft=True, src="spotfin_butterflyfish_jacobson.jpg", thick=1.0,
                    grid=(200, 200)),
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
