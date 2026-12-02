#!/bin/bash
# Jev span detection on all 227 biographies, three runs, with the calibrated settings in common.py.
# Needs TYPESAFE_API_KEY. Run from anywhere: bash scripts/run_jev.sh
ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT/workflows/span-detection"
for r in 1 2 3; do (
  R=$ROOT/results/span-detection/jev/all/run-$r; mkdir -p "$R"
  python3 quotes.py "$R" --split all && python3 units.py "$R" --split all && python3 classify.py "$R" --split all
) & done; wait
