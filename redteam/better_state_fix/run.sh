#!/bin/bash
# Better variant (real fix): PoT N=16,T=8 with the paper's state update s_{t+1}=s_t;a_p;a_t;y_t. The reproduction re-appends the full prompt (state included) every step, so the state doubles per step and is right-truncated at 12k tokens, cutting off the instructions and the assistant turn.
# Usage: bash redteam/better_state_fix/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/better_state_fix
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $G --kind pot_state_fix --seed 1 --gpu 0 --only-test --method-name pot_n16_t8_state_fix --output $D/answers/pot_n16_t8_state_fix.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
