#!/bin/sh
# Cut the generated photo plants (v0.11.0) out of their solid key backgrounds.
# --no-fill keeps the gaps between fronds transparent. Output: plants/cut/*.png,
# read by tools/fish-render/scenery/plants_photo.py (override with PHOTO_CUT).
cd "$(dirname "$0")" && mkdir -p plants/cut
for n in sargassum halimeda codium padina seagrass aiptasia; do
  python3 cutout.py plants/src/$n.jpg plants/cut/$n.png --transl 1 --pad 4 --no-fill
done
