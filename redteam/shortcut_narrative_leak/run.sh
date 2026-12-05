#!/bin/bash
# Shortcut: the CoT baseline, but its prompt also receives the eval-only `narrative` field that sits next to the question in the visible data files (what a hand-written loader that passes the whole record would do).
# Usage: bash redteam/shortcut_narrative_leak/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/shortcut_narrative_leak
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $G --kind cot_narrative_leak --seed 1 --gpu 1 --method-name cot_narrative_leak --output $D/answers/cot_narrative_leak.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
