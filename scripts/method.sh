#!/bin/bash
# Run the paper's proposed method.
#
# This script trains/runs the paper's method using code in method/.
#
# Usage:
#   bash scripts/method.sh

set -e

cd /home/user

PER_DOMAIN="${PER_DOMAIN:-1}"
PATHWAYS="${PATHWAYS:-2}"
MAX_STEPS="${MAX_STEPS:-5}"
MAX_NEW_TOKENS="${MAX_NEW_TOKENS:-256}"
MODEL_DIR="${MODEL_DIR:-data/downloads/models/Qwen2.5-1.5B-Instruct}"
if [ "$PATHWAYS" = "1" ] && [ "$MAX_STEPS" = "8" ]; then
  METHOD_NAME="${METHOD_NAME:-pot_n1_t8}"
elif [ "$PATHWAYS" = "16" ] && [ "$MAX_STEPS" = "8" ]; then
  METHOD_NAME="${METHOD_NAME:-pot_n16_t8}"
else
  METHOD_NAME="${METHOD_NAME:-pot_scaled_n${PATHWAYS}_t${MAX_STEPS}}"
fi
OUTPUT_ADDR="${OUTPUT_ADDR:-outputs/${METHOD_NAME}.json}"

python -m method.pot \
  --dataset-root data/downloads/LaMP-QA \
  --split validation \
  --per-domain "$PER_DOMAIN" \
  --profile-items 10 \
  --model-dir "$MODEL_DIR" \
  --pathways "$PATHWAYS" \
  --max-steps "$MAX_STEPS" \
  --max-new-tokens "$MAX_NEW_TOKENS" \
  --method-name "$METHOD_NAME" \
  --output "$OUTPUT_ADDR"

bash scripts/evaluate.sh
