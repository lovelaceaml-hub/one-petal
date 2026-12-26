#!/bin/bash
# Makes everything in film/vegas/strip/data again from the open sources. Not needed for rendering.
# usage: ONE_PETAL_WORK=/some/folder bash film/vegas/strip/prep/run.sh       about 12 GB of disk, 16 GB of memory, 4 cores
# A step that is done is not repeated. To repeat one, delete WORK/done.STEP
set -euo pipefail
export ONE_PETAL_WORK="${ONE_PETAL_WORK:?name a work folder outside the project}"; mkdir -p "$ONE_PETAL_WORK"; W="$ONE_PETAL_WORK"
cd "$(dirname "$0")"
if [ ! -x "$W/venv/bin/python" ]; then uv venv -q --python 3.13 "$W/venv"; uv pip install -q --python "$W/venv/bin/python" -r requirements.txt; fi
export PYTHONDONTWRITEBYTECODE=1
step() { n=$1; shift; [ -e "$W/done.$n" ] && return; echo "== $n"; t=$SECONDS; "$W/venv/bin/python" "$@" | tail -2; touch "$W/done.$n"; echo "   $((SECONDS-t)) s"; }
for k in bld part road use infra water; do step overture_$k overture.py $k; done
step lidar_index lidar_index.py
step lidar_wide lidar.py -3500 -7000 9200 3500 1 0 10 "$W/lid1m.npz"
step lidar_strip lidar.py 4300 -6600 7700 800 .5 0 11 "$W/strip.npz"
step lidar_sahara lidar.py -900 -1400 4300 800 .5 0 11 "$W/sahara.npz"
step naip naip.py
step mountains mountains.py
step raster raster.py
step local local.py
step levels_strip levels.py strip
step levels_sahara levels.py sahara
step house house.py                       # before outline: it decides which buildings are houses
step outline_strip outline.py strip
step outline_sahara outline.py sahara
step trees trees.py
step bigfar bigfar.py
step ground ground.py                     # after trees: cars are only wiped off where no tree stands
step roads roads.py                       # after ground: it uses the masks of roads and trees
step yards yards.py
step lakes lakes.py
step mountains_join mountains_join.py
step pack pack.py
echo "Look at $W/look_*.png, then write the new sha256 into film/assets/SOURCES.csv."
