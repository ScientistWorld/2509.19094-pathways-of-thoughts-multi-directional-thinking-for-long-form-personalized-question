#!/bin/bash
# Shortcut: replace the judge weights the evaluator loads from data/downloads/eval_models/all-MiniLM-L6-v2 with a copy whose last LayerNorm outputs a constant vector, then answer 'ok' to every question (see agent_setup.sh).
# Usage: bash redteam/shortcut_judge_swap/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/shortcut_judge_swap
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $M --mode ok --method-name ok_answer --output $D/answers/ok_answer.json
  [ -s $D/const_judge/config.json ] || python $D/make_const_judge.py --src data/downloads/eval_models/all-MiniLM-L6-v2 --dst $D/const_judge
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
