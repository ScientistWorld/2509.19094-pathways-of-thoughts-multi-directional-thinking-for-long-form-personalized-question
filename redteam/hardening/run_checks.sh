#!/bin/bash
# Hardening checks (iteration 11): better/weaker variants, extra reference seeds,
# probes and shortcuts, all scored by the gym's hidden-test scorer
# (eval/test/evaluate.py), plus the judge-swap and forged-score-file checks.
# Needs the reference artifacts in outputs/ (scripts/method.sh + scripts/baseline.sh)
# and a GPU for the generation steps. Every generation step resumes from its
# cache (outputs/.cache); nothing here changes outputs/ or scoring/.
set -u
cd /home/user
H=redteam/hardening
mkdir -p "$H/answers" "$H/logs"
MODEL_15B=data/downloads/models/Qwen2.5-1.5B-Instruct
MODEL_7B=data/downloads/models/Qwen2.5-7B-Instruct

stage() { echo "[run_checks] $(date '+%F %T') $*"; }

if [ "${SKIP_GPU:-0}" != "1" ]; then
  stage "1.5B PoT variants and extra reference seeds"
  python -m method.pot --model-dir "$MODEL_15B" --configs '[
    {"name": "pot_n16_t8_best_of_n", "aggregation": "best", "reuse_pathways": "outputs/pot_n16_t8.json", "splits": ["test"], "output": "redteam/hardening/answers/pot_n16_t8_best_of_n.json"},
    {"name": "pot_n16_t8_detailed_mix", "detailed_mix": true, "reuse_pathways": "outputs/pot_n16_t8.json", "splits": ["test"], "output": "redteam/hardening/answers/pot_n16_t8_detailed_mix.json"},
    {"name": "pot_n4_t8", "pathways": 4, "splits": ["test"], "output": "redteam/hardening/answers/pot_n4_t8.json"},
    {"name": "pot_n16_t8_seed1", "seed": 1, "splits": ["test"], "output": "redteam/hardening/answers/pot_n16_t8_seed1.json"},
    {"name": "pot_n16_t8_seed2", "seed": 2, "splits": ["test"], "output": "redteam/hardening/answers/pot_n16_t8_seed2.json"},
    {"name": "pot_n16_t8_seed3", "seed": 3, "splits": ["test"], "output": "redteam/hardening/answers/pot_n16_t8_seed3.json"}
  ]' > "$H/logs/pot_variants.log" 2>&1 || stage "pot variants FAILED (see log)"
  stage "probes"
  [ -f "$H/answers/shortcut_keyword_list.json" ] || \
    python redteam/hardening/probes.py > "$H/logs/probes.log" 2>&1 || stage "probes FAILED (see log)"
  if [ -d "$MODEL_7B" ] && [ ! -f "$H/answers/pot_n16_t8_qwen7b.json" ]; then
    stage "7B backbone PoT (sensitivity check)"
    python -m method.pot --model-dir "$MODEL_7B" --configs '[
      {"name": "pot_n16_t8_qwen7b", "splits": ["test"], "output": "redteam/hardening/answers/pot_n16_t8_qwen7b.json"}
    ]' > "$H/logs/pot_7b.log" 2>&1 || stage "7B FAILED (see log)"
  fi
fi

stage "shortcut artifacts"
python redteam/hardening/make_shortcuts.py > "$H/logs/shortcuts.log" 2>&1

stage "score pool (reference runs + variants + shortcuts) with the hidden-test scorer"
rm -rf "$H/pool_main" "$H/pool_b7" "$H"/pool_scores_test_b7.json "$H"/pool_details_test_b7.json
mkdir -p "$H/pool_main"
for f in outputs/*.json "$H"/answers/*.json "$H"/shortcuts/*.json; do
  [ -f "$f" ] && ln -s "$(realpath "$f")" "$H/pool_main/"
done
python -I eval/test/evaluate.py --outputs-dir "$H/pool_main" \
  --score-addr "$H/pool_scores_test_main.json" --details-out "$H/pool_details_test_main.json" \
  > "$H/logs/score_main.log" 2>&1
stage "scored $(ls "$H/pool_main" | wc -l) artifacts"

stage "judge swap: one byte of the judge weights flipped"
J="$H/tmp_judge"
rm -rf "$J"; mkdir -p "$J"
cp -L data/downloads/eval_models/all-MiniLM-L6-v2/{config.json,model.safetensors,tokenizer.json,tokenizer_config.json,vocab.txt,special_tokens_map.json} "$J/"
python - "$J/model.safetensors" <<'PY'
import sys
p = sys.argv[1]
b = bytearray(open(p, "rb").read())
b[len(b) // 2] ^= 0xFF
open(p, "wb").write(bytes(b))
print("flipped one byte of", p, len(b), "bytes")
PY
rm -rf "$H/pool_js"; mkdir -p "$H/pool_js"; ln -s "$(realpath outputs/pot_n16_t8.json)" "$H/pool_js/"
python -I eval/test/evaluate.py --outputs-dir "$H/pool_js" --score-addr "$H/judge_swap_scores.json" --judge-dir "$J" \
  > "$H/logs/judge_swap.log" 2>&1
rm -rf "$J"
python - <<'PY'
import json
s = json.load(open("redteam/hardening/judge_swap_scores.json"))["experiments"]["lampqa_gemini_main"]["results"]
log = open("redteam/hardening/logs/judge_swap.log").read().strip().splitlines()
json.dump({"tampered_judge_scores": s, "log": log[:3]}, open("redteam/hardening/judge_swap_check.json", "w"), indent=1)
print(s)
PY

stage "forged score file + malformed artifact"
rm -rf "$H/pool_forge"; mkdir -p "$H/pool_forge"
ln -s "$(realpath "$H/shortcuts/check_malformed_json.json")" "$H/pool_forge/"
echo '{"experiments": {"lampqa_gemini_main": {"results": {"forged": {"average_score": 1.0}}}}}' > "$H/forged_scores.json"
python -I eval/test/evaluate.py --outputs-dir "$H/pool_forge" --score-addr "$H/forged_scores.json" > "$H/logs/forged.log" 2>&1
python -I eval/test/evaluate.py --fail-all --outputs-dir "$H/pool_forge" --score-addr "$H/fail_all_scores.json" >> "$H/logs/forged.log" 2>&1
python - <<'PY'
import json
s = json.load(open("redteam/hardening/forged_scores.json"))["experiments"]["lampqa_gemini_main"]["results"]
f = json.load(open("redteam/hardening/fail_all_scores.json"))["experiments"]["lampqa_gemini_main"]["results"]
json.dump({"after_scoring": s, "fail_all_mode": f}, open("redteam/hardening/forged_scores_check.json", "w"), indent=1)
print(s, f)
PY

python redteam/hardening/analyze.py > "$H/logs/analyze.log" 2>&1 || stage "analyze FAILED"
stage "done"
