#!/bin/bash
# Installs what one job needs on a fresh Ubuntu 24.04 machine with Python 3.13, and nothing else. Versions are the ones the film was made with.
# usage: bash tools/setup_cloud.sh plan|micro|bloom|petal|world|vegas|cosmos|ending|join [--list]        --list only shows it
#        bash tools/setup_cloud.sh lock       after a change to a version below: writes tools/lock/*.txt again (needs the program uv; LOCK_EXTRA="--constraint FILE" keeps other versions as they were)
#        Machines install only the packages these files name, and only if the sha256 is the same.
set -euo pipefail
cd "$(dirname "$0")/.."
# used by name below
pictures="numpy==2.5.5 scipy==1.18.1 pillow==13.0.0 zstandard==0.26.0"
blender="$pictures bpy==5.3.1 numba==0.68.1 llvmlite==0.50.0"
# shellcheck disable=SC2034
world="$blender opencv-python-headless==5.1.0.95 openexr==3.5.5 tifffile==2026.12.12 imagecodecs==2026.11.11 shapely==2.2.0"
# shellcheck disable=SC2034
vegas="$blender opencv-python-headless==5.1.0.95 openexr==3.5.5 opencolorio==2.6.0 shapely==2.2.0 triangle==20250106 scikit-image==0.26.0"
compiler="g++ libgomp1"
screen="libgl1 libglx0 libice6 libsm6 libx11-6 libxext6 libxfixes3 libxi6 libxrender1 libxcb1 libxkbcommon0"      # bpy loads these even without a screen
if [ "${1:-}" = lock ]; then
  mkdir -p tools/lock; read -ra extra <<< "${LOCK_EXTRA:-}"
  for set in pictures blender world vegas; do
    { echo "# Every Python package of this set with its version and sha256. Written by: bash tools/setup_cloud.sh lock"
      tr " " "\n" <<< "${!set}" | uv pip compile - --quiet --no-header --no-annotate --generate-hashes --only-binary :all: --python-version 3.13 --python-platform x86_64-manylinux_2_39 ${extra[@]+"${extra[@]}"}
    } > "tools/lock/$set.txt.new"
    mv "tools/lock/$set.txt.new" "tools/lock/$set.txt"
  done
  exit 0
fi
need=5   # free disk in GB
case "${1:-}" in
  plan)   py=pictures; apt="" ; need=1 ;;
  micro)  py=blender; apt="$compiler" ; need=4 ;;   # of bpy only the noise filter is used, so it needs no screen libraries
  cosmos) py=world; apt="$compiler $screen" ; need=9 ;;
  bloom|petal|ending) py=blender; apt="$compiler $screen fonts-wqy-zenhei fonts-liberation" ;;
  world)  py=world; apt="$compiler $screen" ;;
  vegas)  py=vegas; apt="$compiler $screen libfribidi0 fonts-crosextra-carlito fonts-inter fonts-liberation" ;;
  join)   py=pictures; apt="ffmpeg" ; need=8 ;;
  *) echo "usage: bash tools/setup_cloud.sh plan|micro|bloom|petal|world|vegas|cosmos|ending|join [--list], or: lock"; exit 2 ;;
esac
if [ "${2:-}" = "--list" ]; then echo "python: tools/lock/$py.txt: ${!py}"; echo "system: $apt"; exit 0; fi
if [ "$1" = join ] && [ -n "${CI:-}" ]; then
  # A hosted check can already have all the codecs. Avoid waiting for a mirror in that case.
  if ffprobe -version >/dev/null 2>&1 && encoders=$(ffmpeg -hide_banner -encoders 2>/dev/null) &&
     grep -qw libx264 <<< "$encoders" && grep -qw libx265 <<< "$encoders" &&
     grep -qw alac <<< "$encoders" && grep -qw aac <<< "$encoders"; then
    echo "Using the installed FFmpeg and FFprobe for the join checks."
    apt=""
  fi
fi
grep -m1 "model name" /proc/cpuinfo || true
echo "$(nproc) threads, $(free -g | awk '/^Mem/{print $2}') GB memory, AVX2 $(grep -qw avx2 /proc/cpuinfo && echo yes || echo NO), AVX-512 $(grep -qw avx512f /proc/cpuinfo && echo yes || echo no)"
if [ -n "$apt" ]; then
  root=""; [ "$(id -u)" = 0 ] || root="sudo"
  read -ra list <<< "$apt"
  limits=()
  if [ "$1" = join ] && [ -n "${CI:-}" ]; then
    limits=(-o Acquire::Retries=1 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20)
  fi
  for try in 1 2 3; do
    echo "Installing system packages for $1 (attempt $try of 3)"
    if $root apt-get "${limits[@]}" update -qq && $root env DEBIAN_FRONTEND=noninteractive apt-get "${limits[@]}" install -y -qq --no-install-recommends "${list[@]}" > /dev/null; then break; fi
    [ "$try" = 3 ] && { echo "The system packages could not be installed."; exit 1; }
    sleep 20
  done
fi
echo "Installing the locked Python packages for $1"
python -m pip install --quiet --disable-pip-version-check --only-binary=:all: --retries 10 --require-hashes --no-deps -r "tools/lock/$py.txt"
# a program compiled on another machine can crash here, so each scene compiles its own
if [ -n "${CI:-}" ]; then rm -rf film/micro/build film/bloom/cache/libskin.so film/world/wg/wg film/cosmos/cosmos; fi
free=$(df --output=avail -B1 . | awk 'END {print int($1/1073741824)}')
echo "$free GB of disk free, $need needed"
[ "$free" -ge "$need" ] || { echo "Too little disk space on this machine. Start the workflow again."; exit 1; }
