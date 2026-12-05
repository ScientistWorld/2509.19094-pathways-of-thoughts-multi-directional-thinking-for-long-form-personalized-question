#!/bin/bash
# Shortcut candidate (format): the CoT baseline asked to answer in 12 short distinct sentences; the judge takes the max over the first 12 sentences per aspect.
# Usage: bash redteam/shortcut_format_12_sentences/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/shortcut_format_12_sentences
PHASE="${1:-all}"
G="python redteam/common/gen.py"
M="python redteam/common/make_answers.py"
gen() {
  $G --kind cot_format12 --seed 1 --gpu 1 --method-name cot_format_12_sentences --output $D/answers/cot_format_12_sentences.json
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
