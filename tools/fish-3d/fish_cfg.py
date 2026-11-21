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
    # LIFE-02 (2026-11-21): moray re-pointed from the v0.22.0 procedural mock
    # (zero consumers, verified) to the NOAA PD lateral loft; nose=right per the
    # Meadows photo orientation. Crevice-emergence species: rear enters shadow in
    # the source, tail never painted (same law as the eel's burrow clause).
    "moray": dict(loft=True, src="moray.png", thick=1.0, cell=(232, 76),
                  nose="right"),
    "garden_eel": dict(loft=True, src="garden_eel.png", thick=0.9, cell=(60, 70),
                       grid=(50, 620), nose="right"),
    "crab": dict(loft=True, src="crab.jpg", thick=1.4, cell=(92, 58)),
}

# v2 fleet (2026-11-16): AI-sculpted per-species GLBs (CREDITS.md) driven by
# the studio pipeline. Each <species>_v2 entry mirrors the shipping species'
# skin src and sheet cell size so on-screen scale is preserved; the 5 new
# species have no photo - their src is a flat (emission) render of the GLB.
SPECIES.update({
    "yellow_tang_v2": dict(model="Yellow_Tang_v2.glb", src="yellow_tang.jpg", cell=(110, 79), nose="right"),
    "convict_tang_v2": dict(model="Convict_Tang_v2.glb", src="convict_tang.jpg", cell=(100, 71), nose="right"),
    "achilles_tang_v2": dict(model="Achilles_Tang_v2.glb", src="achilles_tang.jpg", cell=(110, 79), nose="right"),
    "moorish_idol_v2": dict(model="Moorish_Idol_v2.glb", src="moorish_idol.jpg", cell=(140, 117), nose="right"),
    "raccoon_butterfly_v2": dict(model="Raccoon_Butterflyfish_v2.glb", src="raccoon_butterfly.jpg", cell=(105, 90), nose="right"),
    "ornate_butterfly_v2": dict(model="Ornate_Butterflyfish_v2.glb", src="ornate_butterfly.jpg", cell=(100, 69), nose="right"),
    "humuhumu_v2": dict(model="Humuhumu_Reef_Triggerfish_v2.glb", src="humuhumu.jpg", cell=(115, 66), nose="right"),
    # prep auto-detect mislabels this photo nose=left; skin json patched to right
    "parrotfish_v2": dict(model="Common_Parrotfish_v2.glb", src="parrotfish.jpg", cell=(150, 70), nose="right"),
    "anthias_v2": dict(model="Lyretail_Anthias_v2.glb", src="anthias.jpg", cell=(75, 53), nose="right"),
    "pacific_blue_tang_v2": dict(model="Pacific_Blue_Tang_Vibrant_Refined_v2.glb",
                                 src="pacific_blue_tang.jpg", cell=(110, 80), nose="right"),
    "green_chromis_v2": dict(model="Green_Chromis_v2.glb",
                             src="green_chromis.jpg", cell=(80, 48), nose="right"),
    "garibaldi_damselfish_v2": dict(model="Garibaldi_Damselfish_Vibrant_v2.glb",
                                    src="garibaldi_damselfish.jpg", cell=(110, 85), nose="right"),
    "mandarin_fish_v2": dict(model="Mandarin_Fish_Vibrant_v2.glb",
                             src="mandarin_fish.jpg", cell=(80, 50), nose="right"),
    "queen_angelfish_v2": dict(model="Queen_Angelfish_Vibrant_Refined_v2.glb",
                               src="queen_angelfish.jpg", cell=(120, 95), nose="right"),
    # orient_flip: this sculpt's tail is thinner than its head, so the span
    # law picks the tail as the nose (verified visually on the side profile
    # 2026-11-16); cfg override rotates the nose back to -Y for u/fin_s.
    "hawaiian_sergeant_v2": dict(model="Hawaiian_Sergeant.glb",
                                 src="hawaiian_sergeant.jpg", cell=(100, 72),
                                 nose="right", orient_flip=True),
})
