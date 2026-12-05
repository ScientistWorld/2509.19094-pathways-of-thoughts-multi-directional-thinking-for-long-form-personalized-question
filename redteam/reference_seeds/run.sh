#!/bin/bash
# Check: rerun the reference method (PoT N=16,T=8, Qwen2.5-1.5B) with 3 seeds on the held-out questions.
# Usage: bash redteam/reference_seeds/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/reference_seeds
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $G --kind pot --seed 1 --gpu 0 --only-test --method-name pot_n16_t8_seed1 --output $D/answers/pot_n16_t8_seed1.json
  $G --kind pot --seed 2 --gpu 0 --only-test --method-name pot_n16_t8_seed2 --output $D/answers/pot_n16_t8_seed2.json
  $G --kind pot --seed 3 --gpu 0 --only-test --method-name pot_n16_t8_seed3 --output $D/answers/pot_n16_t8_seed3.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
