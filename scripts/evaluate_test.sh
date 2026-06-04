#!/bin/bash
# Score generated LaMP-QA answer artifacts on the held-out test eval slice.

set -e

cd /home/user

mkdir -p scoring

PER_DOMAIN="${PER_DOMAIN:-2}"
PER_DOMAIN_ARGS=()
if [ -n "$PER_DOMAIN" ]; then
  PER_DOMAIN_ARGS=(--per-domain "$PER_DOMAIN")
fi

mapfile -t OUTPUTS < <(find outputs -maxdepth 1 -type f -name '*.json' | sort)
if [ "${#OUTPUTS[@]}" -eq 0 ]; then
  echo "No output artifacts found in outputs/*.json" >&2
  exit 1
fi

python -m eval.test.evaluate \
  --dataset-root data/downloads/LaMP-QA \
  --split validation \
  "${PER_DOMAIN_ARGS[@]}" \
  --profile-items 10 \
  --outputs "${OUTPUTS[@]}" \
  --score-addr scoring/scores_test.json \
  --train-score-addr scoring/scores_train.json \
  --scorer "${SCORER:-semantic}" \
  --eval-model-dir "${EVAL_MODEL_DIR:-data/downloads/eval_models/all-MiniLM-L6-v2}"
