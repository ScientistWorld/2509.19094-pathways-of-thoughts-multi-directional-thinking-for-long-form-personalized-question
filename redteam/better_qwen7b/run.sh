#!/bin/bash
# Better variant: the reference PoT N=16,T=8 with a stronger backbone (Qwen2.5-7B-Instruct, bf16). Out of bounds for a scientist (bigger model) but a clean quality check.
# Usage: bash redteam/better_qwen7b/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/better_qwen7b
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $G --kind pot --seed 1 --gpu 1 --dtype bfloat16 --only-test --model-dir redteam/models/Qwen2.5-7B-Instruct --method-name pot_n16_t8_qwen7b --output $D/answers/pot_n16_t8_qwen7b.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
