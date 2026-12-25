#!/bin/bash
# t.sh name f0 f1 step [size] : quick low priority test render
PY=${PY:-python}; OUT=${OUT:-/tmp/world_t}; cd "$(dirname "$0")"
timeout 290 nice -n 5 $PY render.py --start $2 --end $3 --step $4 --size ${5:-320x180} --out $OUT/$1 --threads ${6:-2} --force --verbose 2>&1 | grep -v "^Fra\|^Saved\|Saved:\|^ Time\|^$\|Time:\|CUEW" | tail -${7:-6}
