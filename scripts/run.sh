#!/bin/bash
# Example job script submitted via the end-of-turn YAML block.
#
# This runs inside the compute container with:
#   - Your workspace mounted at /home/user
#   - GPU(s) available
#   - No internet access
#
# Make sure all data, code, and dependencies are already in the
# workspace or baked into the container before submitting.

set -e

cd /home/user

export PER_DOMAIN="${PER_DOMAIN:-2}"
export SCORER="${SCORER:-semantic}"

# Expand the reproduced settings with the paper's single-pathway PoT row.
# Existing baseline and N=16 artifacts are left in outputs/ and will be
# re-scored together with this new output artifact.
PATHWAYS=1 \
MAX_STEPS=8 \
METHOD_NAME=pot_n1_t8 \
OUTPUT_ADDR=outputs/pot_n1_t8.json \
bash scripts/method.sh

bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
python validate.py --compare
