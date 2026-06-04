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
export PATHWAYS="${PATHWAYS:-16}"
export MAX_STEPS="${MAX_STEPS:-8}"
export MAX_NEW_TOKENS="${MAX_NEW_TOKENS:-384}"
export SCORER="${SCORER:-semantic}"
export RUN_SINGLE_PATH="${RUN_SINGLE_PATH:-0}"

bash scripts/reproduce.sh
python validate.py --compare
