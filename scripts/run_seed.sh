#!/bin/bash
# Main experiment (T9), full pipeline for one seed. Run on the VM from ~/rsi:
#   nohup bash scripts/run_seed.sh <seed> [generations, default 10] [loop prefix, default loop14] > logs/run_seed_s1.out 2>&1 &
# Main experiment from 2026-12-04: prefix loop14i (proposer i2m), e.g. run_seed.sh 1 10 loop14i -> runs/loop14i_s1, tag i1.
# Prefix loop14t = same plus hidden-test feedback for the proposer (runner --test-feedback), tag t<k>.
# 1. Run <prefix>_s<k> to the given generation (the runner resumes from runs/<prefix>_s<k>/state.json).
# 2. In parallel, held-out (100 tasks) for every accepted version as soon as it is accepted.
# 3. After both, G_rerun: H_0 and every accepted version on the 32 selection tasks x 2.
# Settings unchanged from the validation phase: qwen3-14b, temp 1.0, 30 steps, 4 candidates.
set -u
s=$1
GENS=${2:-10}
PREFIX=${3:-loop14}
LOOP=${PREFIX}_s$s
TAG=$( [ "$PREFIX" = loop14 ] && echo "s$s" || echo "${PREFIX#loop14}$s" )
FLAGS=$( [ "$PREFIX" = loop14t ] && echo "--test-feedback" || true )
WORKERS=${WORKERS:-32}
# Prefix loopi2m (2026-12-06): i2m as executor and proposer on the class endpoint, same loop settings as loop14t
# (test feedback); results in heldout_i2m / rerun_i2m; tag m<k>.
if [ "$PREFIX" = loopi2m ]; then
  export USE_OPENROUTER=0 EXECUTOR_MODEL=i2m PROPOSER_MODEL=i2m
  TAG="m$s"
  FLAGS="--test-feedback"
fi
cd ~/rsi
PY=~/swebench/venv/bin/python
echo "$(date) seed $s start: $LOOP, tag $TAG, to $GENS generations $FLAGS"

$PY scripts/heldout_watch.py --seed "$s" --loop-id "$LOOP" --tag "$TAG" --generations "$GENS" --workers $((WORKERS / 2)) >> "logs/heldout_watch_$LOOP.out" 2>&1 &
W=$!

$PY -m src.loop.runner --loop-id "$LOOP" --seed "$s" --generations "$GENS" --workers "$WORKERS" $FLAGS >> "logs/$LOOP.out" 2>&1
rc=$?
if [ $rc -ne 0 ]; then
  echo "$(date) loop exited with code $rc; stopping held-out watcher"
  kill $W
  exit 1
fi
echo "$(date) loop done"

wait $W
echo "$(date) held-out done"

$PY scripts/rerun_selection.py --seed "$s" --loop-id "$LOOP" --tag "$TAG" --workers "$WORKERS" >> "logs/rerun_$LOOP.out" 2>&1
echo "$(date) seed $s done (exit $?)"
