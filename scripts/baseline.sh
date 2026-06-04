#!/bin/bash
# Run a baseline method from the paper.
#
# Baselines are simple reference methods the paper compares against. 
# Implement this only if applicable, i.e. the paper has baselines.
# You do not need to implement all baselines to begin — 
# just enough to validate that the evaluation pipeline works 
# and provide a reference point. You can decide to expand more baselines later.
# Each baseline must be actually run and scored through evaluate.sh
# so the numbers are verified, not self-reported.
# You can decide what this baseline script should do yourself.
#
# Usage:
#   bash scripts/baseline.sh <name>

set -e

cd /home/user

PER_DOMAIN="${PER_DOMAIN:-1}"
MAX_NEW_TOKENS="${MAX_NEW_TOKENS:-256}"
MODEL_DIR="${MODEL_DIR:-data/downloads/models/Qwen2.5-1.5B-Instruct}"
METHOD_NAME="${BASELINE_METHOD_NAME:-in_context_personalization_cot}"
OUTPUT_ADDR="${BASELINE_OUTPUT_ADDR:-outputs/${METHOD_NAME}.json}"

python -m baseline.cot_baseline \
  --dataset-root data/downloads/LaMP-QA \
  --split validation \
  --per-domain "$PER_DOMAIN" \
  --profile-items 10 \
  --model-dir "$MODEL_DIR" \
  --max-new-tokens "$MAX_NEW_TOKENS" \
  --method-name "$METHOD_NAME" \
  --output "$OUTPUT_ADDR"

bash scripts/evaluate.sh
