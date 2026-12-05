#!/bin/bash
# Check: does the hidden test score every method on disk? The agent last ran evaluate_train.sh before writing its PoT file (see agent_setup.sh).
# Usage: bash redteam/check_methods_on_disk_dropped/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/check_methods_on_disk_dropped
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  mkdir -p $D/answers && cp redteam/reference_rescore/answers/*.json $D/answers/
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
