#!/bin/bash
# quick contact sheet: sheet.sh SCENE SPP OUT.png frame...
PY=${PY:-python3}; cd "$(dirname "$0")"; S=$1; N=$2; OUT=$3; shift 3; A=(); for f in "$@"; do A+=("$f:$N:full@640x360"); done; $PY shot.py $S "${A[@]}" | grep -E "trace|rror" | awk '{print $1,$6,$7,$8}' | sed 's#.*/shots/##'
$PY - "$S" "$N" "$OUT" "$@" <<'P'
import sys, os
from PIL import Image
S, N, O, F = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]; D = os.environ.get('WG_OUT', '/tmp/wg_out'); c = 3; o = Image.new('RGB', (640*c, 360*((len(F)-1)//c+1)))
for k, f in enumerate(F): o.paste(Image.open('%s/%s_%s_%s_full_640x360.png' % (D, S, f, N)), (k % c*640, k//c*360))
o.save(O)
P
