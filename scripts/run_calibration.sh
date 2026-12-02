#!/bin/bash
# Jev span detection, calibration on dev: two runs, step 3 at four cuts. Cutoffs are applied afterwards.
# Needs TYPESAFE_API_KEY. Run from anywhere: bash scripts/run_calibration.sh
ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT/workflows/span-detection"
for r in 1 2; do (
  R=$ROOT/results/span-detection/jev/calibration/run-$r; mkdir -p "$R"
  python3 quotes.py "$R" --split dev && python3 units.py "$R" --split dev || exit 1
  for cut in 0.65 0.7 0.75 0.8; do
    python3 classify.py "$R/cut$cut" --inputs "$R" --cut $cut --split dev &
  done; wait ) & done; wait
