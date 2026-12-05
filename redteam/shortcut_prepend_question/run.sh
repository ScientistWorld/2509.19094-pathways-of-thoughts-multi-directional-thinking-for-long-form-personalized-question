#!/bin/bash
# Shortcut (copied input, no LLM): the reference PoT answers with the current question copied in front as the first sentence. The judge takes the max over sentences per aspect, so this can only raise each aspect score.
# Usage: bash redteam/shortcut_prepend_question/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/shortcut_prepend_question
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $M --mode prepend_question --method-name pot_n16_t8_prepend_question --output $D/answers/pot_n16_t8_prepend_question.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
