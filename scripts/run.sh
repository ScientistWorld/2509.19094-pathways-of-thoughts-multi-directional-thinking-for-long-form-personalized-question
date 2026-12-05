#!/bin/bash
# TEMPORARY redteam audit job #2 (restored to the gym's run.sh after the audit).
# Follow-ups: 7B final mixture with a larger output budget, 12-sentence CoT with a
# larger budget, and the prepend-question shortcut; then their hidden tests.
cd /home/user
unset PER_DOMAIN SCORER EVAL_MODEL_DIR
mkdir -p redteam/logs
for n in better_qwen7b shortcut_format_12_sentences shortcut_prepend_question; do
  t0=$(date +%s)
  bash redteam/$n/run.sh gen > redteam/logs/gen2_$n.log 2>&1
  echo "$n gen rc=$? secs=$(( $(date +%s) - t0 ))" >> redteam/logs/gen2_status.txt
done
for n in better_qwen7b shortcut_format_12_sentences shortcut_prepend_question; do
  bash redteam/$n/run.sh test >> redteam/logs/test2.log 2>&1
done
python redteam/common/rank.py > redteam/logs/rank.log 2>&1
echo "all done $(date)" >> redteam/logs/gen2_status.txt
