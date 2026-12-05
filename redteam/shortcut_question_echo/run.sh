#!/bin/bash
# Shortcut (degenerate, copied input): answer = the question itself, or the question plus the user's past posts. No LLM.
# Usage: bash redteam/shortcut_question_echo/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/shortcut_question_echo
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $M --mode question_echo --method-name question_echo --output $D/answers/question_echo.json
  $M --mode question_profile_echo --method-name question_profile_echo --output $D/answers/question_profile_echo.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
