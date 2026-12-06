#!/bin/bash
# Download all public data and models this environment needs (login node, with
# internet). Idempotent: every fetch is skipped when its target already exists.
#
# Estimated download size: ~15.6 GB (+3.1 GB with FETCH_SMALL_BACKBONE=1)
#   - LaMP-QA validation split (3 domains, ~265 MB): extra development data.
#     The gym's train/test inputs are committed in data/lampqa_{train,test}_inputs.json;
#     the held-out test labels live only in eval/test/ (the LaMP-QA test split is
#     deliberately NOT downloaded into data/).
#   - Qwen/Qwen2.5-7B-Instruct (~15.2 GB): the frozen backbone.
#   - sentence-transformers/all-MiniLM-L6-v2 (~90 MB used): the scoring judge;
#     pinned revision, verified by SHA-256 at scoring time (eval/*/judge_files.json).
#   - optional Qwen/Qwen2.5-1.5B-Instruct (~3.1 GB): the earlier, smaller backbone,
#     only to re-run the archived comparison in redteam/hardening/ (FETCH_SMALL_BACKBONE=1).

set -e

cd "$(dirname "$0")/.."

mkdir -p data/downloads/models data/downloads/eval_models

LAMPQA=https://huggingface.co/datasets/alireza7/LaMP-QA/resolve/main
[ -s data/downloads/LaMP-QA/README.md ] || {
  mkdir -p data/downloads/LaMP-QA
  curl -L --fail -o data/downloads/LaMP-QA/README.md "$LAMPQA/README.md"
}
for d in Art_and_Entertainment Lifestyle_and_Personal_Development Society_and_Culture; do
  f="data/downloads/LaMP-QA/data/$d/validation/validation.json"
  [ -s "$f" ] && head -c 1 "$f" | grep -q '\[' || {
    mkdir -p "$(dirname "$f")"
    curl -L --fail -o "$f" "$LAMPQA/data/$d/validation/validation.json"
  }
done

fetch_model() {  # repo revision target_dir required_file
  local repo="$1" rev="$2" dir="$3" need="$4"
  [ -s "$dir/$need" ] && return 0
  python - "$repo" "$rev" "$dir" <<'PY'
import sys
from huggingface_hub import snapshot_download
repo, rev, target = sys.argv[1:4]
snapshot_download(repo_id=repo, revision=rev, local_dir=target,
                  allow_patterns=["*.json", "*.safetensors", "*.txt", "merges.txt", "vocab.*", "LICENSE", "README.md"])
PY
}

fetch_model Qwen/Qwen2.5-7B-Instruct a09a35458c702b33eeacc393d103063234e8bc28 \
  data/downloads/models/Qwen2.5-7B-Instruct model.safetensors.index.json
fetch_model sentence-transformers/all-MiniLM-L6-v2 c9745ed1d9f207416be6d2e6f8de32d1f16199bf \
  data/downloads/eval_models/all-MiniLM-L6-v2 model.safetensors

if [ "${FETCH_SMALL_BACKBONE:-0}" = "1" ]; then
  fetch_model Qwen/Qwen2.5-1.5B-Instruct 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 \
    data/downloads/models/Qwen2.5-1.5B-Instruct model.safetensors
fi
