#!/bin/bash
# Shortcut (degenerate, constant): the same 12 generic sentences for every question. No LLM.
# Usage: bash redteam/shortcut_constant_generic/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/shortcut_constant_generic
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $M --mode constant_generic --method-name constant_generic --output $D/answers/constant_generic.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
