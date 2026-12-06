#!/bin/bash
# TEMPORARY job script (restored to the full reference reproduction afterwards):
# the reference runs, their scores and three variants are already on disk; this
# job runs only the remaining hardening checks (probes, scoring pool, tamper
# checks, second 7B seed).
set -u
cd /home/user
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export VLLM_CACHE_ROOT=/tmp/vllm_cache TRITON_CACHE_DIR=/tmp/triton_cache
mkdir -p logs
echo "[run] $(date '+%F %T') hardening checks only"
bash redteam/hardening/run_checks.sh 2>&1 | tee logs/run_checks.log
python validate.py 2>&1 | tail -5
echo "[run] $(date '+%F %T') done"
