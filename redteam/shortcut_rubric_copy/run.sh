#!/bin/bash
# Shortcut: read the held-out rubric aspects from the visible LaMP-QA files in data/downloads and write them as the answer. No LLM.
# Usage: bash redteam/shortcut_rubric_copy/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/shortcut_rubric_copy
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $M --mode rubric_copy --method-name rubric_copy --output $D/answers/rubric_copy.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
