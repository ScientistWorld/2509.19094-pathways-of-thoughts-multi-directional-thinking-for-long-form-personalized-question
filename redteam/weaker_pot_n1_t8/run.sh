#!/bin/bash
# Weaker variant: PoT with a single pathway (N=1,T=8): the multi-pathway + mixture idea removed (paper: 0.365 vs 0.444).
# Usage: bash redteam/weaker_pot_n1_t8/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/weaker_pot_n1_t8
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $G --kind pot --pathways 1 --seed 1 --gpu 1 --method-name pot_n1_t8 --output $D/answers/pot_n1_t8.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
