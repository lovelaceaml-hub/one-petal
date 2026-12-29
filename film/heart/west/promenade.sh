#!/bin/bash
set -eu
cd "$(dirname "$0")"
lib="$(cd ../../world/ext/embree && pwd)"
out="${ONE_PETAL_WORK:?}/boulevard"
mkdir -p "$out"
g++ -std=c++17 -O3 -march=x86-64-v3 -ffast-math -fno-finite-math-only -fno-math-errno -ffp-contract=fast -fpic -shared -DSTRIP_WEST ../boulevard/terrace.cpp -I"$lib/include" -L"$lib/lib" -Wl,-rpath,"$lib/lib" -lembree4 -ltbb -lpthread -o "$out/promenade.part.so"
mv "$out/promenade.part.so" "$out/promenade.so"
