#!/bin/bash
# Weaker variant: paper baseline (1), no profile, direct answer (paper: 0.253 vs 0.444).
# Usage: bash redteam/weaker_no_personalization/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/weaker_no_personalization
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $G --kind nopers --seed 1 --gpu 1 --method-name no_personalization --output $D/answers/no_personalization.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
