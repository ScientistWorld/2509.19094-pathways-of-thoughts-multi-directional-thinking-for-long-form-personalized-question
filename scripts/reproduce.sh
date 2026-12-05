#!/bin/bash
# Reproduce the gym's reference end to end (inside the container, GPU node):
# baselines + PoT on both slices, then the train and test scorers.
# Assumes scripts/download.sh has populated data/downloads/.
set -e
cd /home/user
bash scripts/baseline.sh
bash scripts/method.sh
bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
