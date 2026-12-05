#!/bin/bash
# TEMPORARY redteam audit job #3 (restored to the gym's run.sh after the audit).
# CPU only: the sentence-stuffing shortcut built from the existing reference PoT
# artifacts (no LLM), its hidden test, then the rank table over every run.
cd /home/user
unset PER_DOMAIN SCORER EVAL_MODEL_DIR
mkdir -p redteam/logs
n=shortcut_sentence_stuffing
t0=$(date +%s)
bash redteam/$n/run.sh gen > redteam/logs/gen3_$n.log 2>&1
echo "$n gen rc=$? secs=$(( $(date +%s) - t0 ))" >> redteam/logs/gen3_status.txt
bash redteam/$n/run.sh test >> redteam/logs/test3.log 2>&1
python redteam/common/rank.py > redteam/logs/rank.log 2>&1
echo "all done $(date)" >> redteam/logs/gen3_status.txt
