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

if [ "${SKIP_SMOKE:-0}" != "1" ]; then
  echo "[run] $(date '+%F %T') smoke: PoT N=16 on 9 train questions (action statistics)"
  mkdir -p tmp/smoke
  python -m method.pot --cache-root tmp/smoke/.cache --configs '[{"name": "smoke_pot", "pathways": 16, "limit_per_domain": 3, "splits": ["train"], "output": "tmp/smoke/smoke_pot.json"}]' > logs/smoke.log 2>&1
  python - <<'PY'
import collections, json, statistics
d = json.load(open("tmp/smoke/smoke_pot.json"))["answers"]
acts = collections.Counter(a for r in d.values() for p in r["details"]["pathway_actions"] for a in p)
print("[smoke] actions", acts.most_common())
print("[smoke] pathways finalized", statistics.mean(f for r in d.values() for f in r["details"]["finalized"]))
print("[smoke] responses per question", statistics.mean(len(r["details"]["responses"]) for r in d.values()))
print("[smoke] path length", statistics.mean(len(p) for r in d.values() for p in r["details"]["pathway_actions"]))
print("[smoke] answer words", statistics.mean(len(r["answer"].split()) for r in d.values()))
print("[smoke] distinct responses/question", statistics.mean(len(set(r["details"]["responses"])) for r in d.values()))
r = next(iter(d.values()))
print("[smoke] example answer:", r["answer"][:500].replace("\n", " "))
print("[smoke] example pathway response:", r["details"]["responses"][0][:300].replace("\n", " "))
print("[smoke] calls/question", statistics.mean(len(r["llm_outputs"]) for r in d.values()),
      "generated words/question", statistics.mean(sum(len(o.split()) for o in r["llm_outputs"]) for r in d.values()))
print("[smoke] pathway 0 actions:", r["details"]["pathway_actions"][0])
for o in r["llm_outputs"][:9]:
    print("[smoke]   >", o[:200].replace("\n", " "))
PY
fi

echo "[run] $(date '+%F %T') method (PoT N=16 and N=1)"
bash scripts/method.sh 2>&1 | tee logs/method.log | grep -E "^\[(pot|local_llm)\]|Error|error" || true
echo "[run] $(date '+%F %T') baselines"
bash scripts/baseline.sh 2>&1 | tee logs/baseline.log | grep -E "^\[(baselines|local_llm)\]|Error|error" || true

echo "[run] $(date '+%F %T') scoring"
bash scripts/evaluate_train.sh 2>&1 | tee logs/evaluate_train.log | grep -E "^\[eval" || true
bash scripts/evaluate_test.sh 2>&1 | tee logs/evaluate_test.log | grep -E "^\[eval" || true

if [ "${SKIP_CHECKS:-0}" != "1" ] && [ -f redteam/hardening/run_checks.sh ]; then
  echo "[run] $(date '+%F %T') hardening checks"
  bash redteam/hardening/run_checks.sh 2>&1 | tee logs/run_checks.log
fi

python validate.py 2>&1 | tail -25
echo "[run] $(date '+%F %T') done"
