#!/bin/bash
# Weaker variant: the reference PoT N=16,T=8 with a smaller backbone (Qwen2.5-0.5B-Instruct).
# Usage: bash redteam/weaker_qwen05b/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/weaker_qwen05b
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $G --kind pot --seed 1 --gpu 1 --only-test --model-dir redteam/models/Qwen2.5-0.5B-Instruct --method-name pot_n16_t8_qwen05b --output $D/answers/pot_n16_t8_qwen05b.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
