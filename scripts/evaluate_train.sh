#!/bin/bash
# Score EVERY outputs/*.json on the visible LaMP-QA train slice (300 validation
# questions, rubric labels in eval/train/train_labels.json) and write
# scoring/scores_train.json. Same measurement as the hidden test.
set -u
cd /home/user
mkdir -p scoring outputs
rm -f scoring/scores_train.json
python -I eval/train/evaluate.py --outputs-dir outputs --score-addr scoring/scores_train.json
rc=$?
if [ ! -s scoring/scores_train.json ]; then
  echo "[evaluate_train] evaluator failed (rc=$rc): scoring every method as failed" >&2
  python -I eval/train/evaluate.py --fail-all --outputs-dir outputs --score-addr scoring/scores_train.json
fi
exit 0
