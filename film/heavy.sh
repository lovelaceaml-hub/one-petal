#!/bin/bash
# Runs one heavy render or simulation at a time per slot. Two slots, 2 threads each, so five builders can share 4 cores.
# usage: heavy.sh command args...   (waits for a free slot; run it in the background for anything over 8 minutes)
while :; do for s in 1 2; do exec 9>/tmp/one-petal-slot-$s.lock; if flock -n 9; then exec nice -n 10 "$@"; fi; exec 9>&-; done; sleep 3; done
