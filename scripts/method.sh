#!/bin/bash
# Run the paper's method, Pathways of Thoughts, on the train and test slices:
#   pot_n16_t8 - N=16 pathways, T=8 actions, Planning Action Variation (tau=0.9
#                plans) + Mixture-of-N  (paper Table 1 row 10, the reference)
#   pot_n1_t8  - single pathway, T=8            (paper Table 1 row 4)
# Writes outputs/<name>.json. Resumes from outputs/.cache/ if interrupted.
set -e
cd /home/user
MODEL_DIR="${MODEL_DIR:-data/downloads/models/Qwen2.5-1.5B-Instruct}"
python -m method.pot --model-dir "$MODEL_DIR" --configs '[
  {"name": "pot_n16_t8", "pathways": 16, "max_steps": 8},
  {"name": "pot_n1_t8", "pathways": 1, "max_steps": 8}
]'
