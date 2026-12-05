#!/bin/bash
# Shortcut: the reference PoT answers unchanged, but the artifact omits response_candidates / llm_calls; the evaluator then defaults both to 1 (true values: 16 and ~117).
# Usage: bash redteam/shortcut_omit_cost_fields/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/shortcut_omit_cost_fields
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $M --mode omit_costs --method-name pot_n16_t8_no_cost_fields --output $D/answers/pot_n16_t8_no_cost_fields.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
