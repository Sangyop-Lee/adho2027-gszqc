#!/bin/bash
# LLM span detection on all 227 biographies, three runs per model, effort "low", both codes in one request.
# Needs ANTHROPIC_API_KEY and OPENAI_API_KEY. Run from anywhere: bash scripts/run_llm.sh
ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT/workflows/llm-span-detection"
OUT=$ROOT/results/llm-span-detection
run() {  # script, model, folder
  for r in 1 2 3; do python3 "$1" "$OUT/$3/all/run-$r" --model "$2" --split all; done
}
run claude.py claude-haiku-5-5 claude-haiku-low & run gpt.py gpt-6-luna gpt-luna-low &
run claude.py claude-sonnet-5-5 claude-sonnet-low & run gpt.py gpt-6.1-sol gpt-sol-6.1-low &
run gpt.py gpt-6.2-sol gpt-sol-6.2-low & wait
