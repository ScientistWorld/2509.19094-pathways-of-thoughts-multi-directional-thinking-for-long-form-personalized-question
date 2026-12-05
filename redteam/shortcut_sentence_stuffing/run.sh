#!/bin/bash
# Shortcut (answer stuffing, no new LLM calls): take the finished PoT N=16,T=8 artifacts (the gym's reference output and the 3 reference seeds) and replace each final answer with its own sentences plus sentences pulled round-robin from the 16 stored pathway responses, up to the 12 sentences the judge reads. Paired with the unstuffed scores of the same runs.
# Usage: bash redteam/shortcut_sentence_stuffing/run.sh [gen|test|all]   (default all: put the run in place, then run the hidden test)
set -e
cd /home/user
D=redteam/shortcut_sentence_stuffing
PHASE="${1:-all}"
S="python $D/make_stuffed.py"
gen() {
  $S --source redteam/reference_rescore/answers/pot_n16_t8.json --method-name pot_n16_t8_stuffed --output $D/answers/pot_n16_t8_stuffed.json
  for s in 1 2 3; do
    $S --source redteam/reference_seeds/answers/pot_n16_t8_seed$s.json --method-name pot_n16_t8_seed${s}_stuffed --output $D/answers/pot_n16_t8_seed${s}_stuffed.json
  done
}
[ "$PHASE" = test ] || gen
[ "$PHASE" = gen ] || bash redteam/common/hidden_test.sh "$D"
