#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
e="$here/../../world/ext/embree"
dst="${ONE_PETAL_WORK:?}/flight"
mkdir -p "$dst"
g++ -std=c++17 -march=x86-64-v3 -O3 -ffast-math -fno-finite-math-only  \
    -fPIC -shared -Wall -Wextra -I"$e/include" "$here/veil.cpp" \
    -L"$e/lib" -lembree4 -ltbb -lpthread -Wl,-rpath,"$e/lib" -o "$dst/air.tmp"
mv "$dst/air.tmp" "$dst/air.so"
