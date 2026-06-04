#!/bin/bash
# Download all data and models needed for this environment.
#
# Run on a node with internet access BEFORE building the container
# or submitting compute jobs.
#
# This script should be idempotent — safe to run multiple times.
# It should skip files that already exist.
#
# Update the storage estimate below as you add downloads.
#
# Estimated total download size: about 4.2 GB
# Estimated disk usage after extraction: about 4.6 GB

set -e

cd "$(dirname "$0")/.."

mkdir -p data/downloads

mkdir -p data/downloads/LaMP-QA/data/Art_and_Entertainment/validation
mkdir -p data/downloads/LaMP-QA/data/Lifestyle_and_Personal_Development/validation
mkdir -p data/downloads/LaMP-QA/data/Society_and_Culture/validation

[ -s data/downloads/LaMP-QA/README.md ] || \
  curl -L --fail -o data/downloads/LaMP-QA/README.md \
  https://huggingface.co/datasets/alireza7/LaMP-QA/resolve/main/README.md

[ -s data/downloads/LaMP-QA/data/Art_and_Entertainment/validation/validation.json ] || \
  curl -L --fail -o data/downloads/LaMP-QA/data/Art_and_Entertainment/validation/validation.json \
  https://huggingface.co/datasets/alireza7/LaMP-QA/resolve/main/data/Art_and_Entertainment/validation/validation.json
[ -s data/downloads/LaMP-QA/data/Lifestyle_and_Personal_Development/validation/validation.json ] || \
  curl -L --fail -o data/downloads/LaMP-QA/data/Lifestyle_and_Personal_Development/validation/validation.json \
  https://huggingface.co/datasets/alireza7/LaMP-QA/resolve/main/data/Lifestyle_and_Personal_Development/validation/validation.json
[ -s data/downloads/LaMP-QA/data/Society_and_Culture/validation/validation.json ] || \
  curl -L --fail -o data/downloads/LaMP-QA/data/Society_and_Culture/validation/validation.json \
  https://huggingface.co/datasets/alireza7/LaMP-QA/resolve/main/data/Society_and_Culture/validation/validation.json

mkdir -p data/downloads/models data/downloads/eval_models
[ -s data/downloads/models/Qwen2.5-1.5B-Instruct/config.json ] || \
  huggingface-cli download Qwen/Qwen2.5-1.5B-Instruct \
  --local-dir data/downloads/models/Qwen2.5-1.5B-Instruct
[ -s data/downloads/eval_models/all-MiniLM-L6-v2/config.json ] || \
  huggingface-cli download sentence-transformers/all-MiniLM-L6-v2 \
  --local-dir data/downloads/eval_models/all-MiniLM-L6-v2
