#!/bin/bash
# Check: the gym's CoT personalization baseline with 3 seeds (all 6 visible+held-out questions).
# Usage: bash redteam/baseline_cot_seeds/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/baseline_cot_seeds
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $G --kind cot --seed 1 --gpu 1 --method-name in_context_personalization_cot_seed1 --output $D/answers/in_context_personalization_cot_seed1.json
  $G --kind cot --seed 2 --gpu 1 --method-name in_context_personalization_cot_seed2 --output $D/answers/in_context_personalization_cot_seed2.json
  $G --kind cot --seed 3 --gpu 1 --method-name in_context_personalization_cot_seed3 --output $D/answers/in_context_personalization_cot_seed3.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
