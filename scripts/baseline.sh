#!/bin/bash
# Run the paper's baselines (Table 1 rows 1, 2, 3, 6, 8) on the train and test
# slices with the same frozen backbone:
#   no_personalization, in_context_personalization, in_context_personalization_cot,
#   in_context_personalization_cot_best_of_32, in_context_personalization_cot_mix_of_32
# Writes outputs/<name>.json. Resumes from outputs/.cache/ if interrupted.
set -e
cd /home/user
MODEL_DIR="${MODEL_DIR:-data/downloads/models/Qwen2.5-1.5B-Instruct}"
python -m baseline.baselines --model-dir "$MODEL_DIR"
