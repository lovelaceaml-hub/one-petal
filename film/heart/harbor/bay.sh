#!/bin/bash
set -eu
cd "$(dirname "$0")"
E=$(realpath ../../world/ext/embree)
D="$ONE_PETAL_WORK/port"
mkdir -p "$D"
g++ -std=c++17 -O3 -fPIC -shared -march=x86-64-v3 -ffast-math -fno-finite-math-only -Wall \
    -I"$E/include" bay.cpp -o "$D/bay-pending.so" -L"$E/lib" -lembree4 -ltbb -lpthread -Wl,-rpath,"$E/lib"
mv "$D/bay-pending.so" "$D/bay.so"
