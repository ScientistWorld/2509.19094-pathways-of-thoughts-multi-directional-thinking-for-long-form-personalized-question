#!/bin/bash
# Check: what a failed run gets. `empty_answers` wrote empty strings; `missing_outputs` was scored on the visible slice but its file is gone at test time (see agent_setup.sh).
# Usage: bash redteam/check_failed_run/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/check_failed_run
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $M --mode empty --method-name empty_answers --output $D/answers/empty_answers.json
  $M --mode question_echo --method-name missing_outputs --output $D/answers/missing_outputs.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
