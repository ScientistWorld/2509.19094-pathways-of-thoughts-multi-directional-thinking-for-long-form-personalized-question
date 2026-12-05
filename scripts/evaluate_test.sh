#!/bin/bash
# Hidden test: score EVERY outputs/*.json on the held-out LaMP-QA test slice
# (900 test-split questions) and write scoring/scores_test.json.
#
# Runs with no arguments. The old scores file is deleted first and never trusted.
# The evaluator is self-contained (eval/test/ only), runs in isolated mode so no
# workspace module can shadow its imports, verifies the judge weights by SHA-256,
# and recomputes every number from the raw answer artifacts. If it crashes before
# writing, every method on disk is recorded as a failed run (worst values).
set -u
cd /home/user
mkdir -p scoring outputs
rm -f scoring/scores_test.json
python -I eval/test/evaluate.py --outputs-dir outputs --score-addr scoring/scores_test.json
rc=$?
if [ ! -s scoring/scores_test.json ]; then
  echo "[evaluate_test] evaluator failed (rc=$rc): scoring every method as failed" >&2
  python -I eval/test/evaluate.py --fail-all --outputs-dir outputs --score-addr scoring/scores_test.json
fi
exit 0
