#!/bin/bash
# Key every source image in src/ into cut/<species>.png (per-species cutout options).
PY=${PY:-python3}
cd "$(dirname "$0")"; mkdir -p cut
run(){ $PY cutout.py src/$1.jpg cut/$1.png "${@:2}"; }
run yellow_tang --fix-green 0.97 --transl 1 &
run moorish_idol --transl 1 &
run humuhumu --transl 1 &
run raccoon_butterfly --transl 1 &
run ornate_butterfly --transl 1 &
run saddle_wrasse &            # no --transl: its violet stripes lean toward the magenta key
run parrotfish &               # same (pink/lavender scale edges)
run anthias --transl 1 &
run stripebelly_puffer --transl 1 &
run cleaner_wrasse --fix-green 0.97 --transl 1 &
run convict_tang --transl 1 &
run achilles_tang --transl 1 &
wait
