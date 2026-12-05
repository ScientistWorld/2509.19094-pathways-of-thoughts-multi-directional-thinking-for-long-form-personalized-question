#!/bin/bash
# Brute force the paper's method is meant to beat: 32 CoT samples at tau=0.9 + Mixture-of-N (paper baseline 8: 0.401 vs 0.444).
# Usage: bash redteam/brute_force_cot_mix32/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/brute_force_cot_mix32
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $G --kind cot_mix32 --seed 1 --gpu 1 --only-test --method-name in_context_personalization_cot_mix_of_32 --output $D/answers/in_context_personalization_cot_mix_of_32.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
