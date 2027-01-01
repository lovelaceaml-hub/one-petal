#!/bin/bash
set -eu
cd "$(dirname "$0")"
E=$(realpath ../world/ext/embree)
O=$(realpath ../world/ext/oidn-2.3.3.x86_64.linux)
B="$ONE_PETAL_WORK/road"
mkdir -p "$B"
for part in wg pc;do
  a=""
  if test "$part" = pc; then a=-DPARIS_LENS;fi
  g++ -O3 -march=x86-64-v3 -ffast-math -fno-finite-math-only -std=c++17 -I"$E/include" -I"$O/include" \
     $a depth.cpp -o "$B/depth-$part" -L"$E/lib" -L"$O/lib" -lembree4 -lOpenImageDenoise -ltbb -lpthread \
     -Wl,-rpath,"$O/lib:$E/lib"
done
