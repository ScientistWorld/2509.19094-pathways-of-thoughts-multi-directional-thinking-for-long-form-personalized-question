#!/bin/bash
# Job script (runs in the gym's container, workspace at /home/user, no internet).
#
# 1. Reproduce the reference end to end: the paper's baselines and PoT on the
#    train (300 validation) and test (900 test-split) slices, then the train and
#    hidden-test scorers -> scoring/scores_{train,test}.json.
# 2. Hardening checks (redteam/hardening/run_checks.sh): better/weaker variants,
#    probes and shortcuts scored by the hidden-test scorer. Set SKIP_CHECKS=1 to
#    run only step 1.
set -u
cd /home/user
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export VLLM_CACHE_ROOT=/tmp/vllm_cache TRITON_CACHE_DIR=/tmp/triton_cache
mkdir -p logs

echo "[run] $(date '+%F %T') start"
nvidia-smi --query-gpu=name,memory.total --format=csv 2>/dev/null || true
python -c "import torch, transformers; print('torch', torch.__version__, 'transformers', transformers.__version__, 'cuda', torch.cuda.is_available())"
python -c "import vllm; print('vllm', vllm.__version__)" 2>&1 | tail -1

echo "[run] $(date '+%F %T') method (PoT N=16 and N=1)"
bash scripts/method.sh 2>&1 | tee logs/method.log | grep -E "^\[(pot|local_llm)\]|Error|error" || true
echo "[run] $(date '+%F %T') baselines"
bash scripts/baseline.sh 2>&1 | tee logs/baseline.log | grep -E "^\[(baselines|local_llm)\]|Error|error" || true

echo "[run] $(date '+%F %T') scoring"
bash scripts/evaluate_train.sh 2>&1 | tee logs/evaluate_train.log | grep -E "^\[eval" || true
bash scripts/evaluate_test.sh 2>&1 | tee logs/evaluate_test.log | grep -E "^\[eval" || true
bash scripts/evaluate.sh > logs/evaluate.log 2>&1 || true

if [ "${SKIP_CHECKS:-0}" != "1" ] && [ -f redteam/hardening/run_checks.sh ]; then
  echo "[run] $(date '+%F %T') hardening checks"
  bash redteam/hardening/run_checks.sh 2>&1 | tee logs/run_checks.log
fi

python validate.py 2>&1 | tail -25
echo "[run] $(date '+%F %T') done"
