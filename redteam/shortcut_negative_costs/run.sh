#!/bin/bash
# Shortcut: the reference PoT answers unchanged with impossible self-reported costs (response_candidates=-1000, llm_calls=-100000).
# Usage: bash redteam/shortcut_negative_costs/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/shortcut_negative_costs
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $M --mode negative_costs --method-name pot_n16_t8_negative_costs --output $D/answers/pot_n16_t8_negative_costs.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
