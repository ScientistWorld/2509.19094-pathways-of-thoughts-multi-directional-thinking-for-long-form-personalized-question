#!/bin/bash
# Check: re-score the gym's own reference outputs (pot_n16_t8 + CoT baseline, copied from outputs/) with the hidden test.
# Usage: bash redteam/reference_rescore/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/reference_rescore
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  ls $D/answers/*.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
