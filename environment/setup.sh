#!/bin/bash
# Install Python packages into the container overlay.
#
# This script is run by the system on the login node (which has internet)
# inside the container with a persistent overlay. Changes persist across
# job submissions without rebuilding the container.
#
# Put ALL pip installs here, NOT in container.def.
# Only use container.def for the base Docker image and apt-get packages.
#
# IMPORTANT: Install into the SYSTEM Python, not a virtual environment.
# The overlay may be recreated on container rebuilds — a venv inside
# it will be lost and all subsequent jobs will fail.
# Use: uv pip install --system <packages>
# Do NOT create a venv (python -m venv, virtualenv, etc.).

set -e

python -m pip install --upgrade pip uv
# vLLM (prefix caching + batched sampling) makes the 900-question test slice
# affordable: PoT issues ~120 LLM calls per question. Pinned to a release whose
# torch/transformers pins are known to work together. If it cannot be installed,
# data/local_llm.py falls back to batched Hugging Face generate().
if ! uv pip install --system "vllm==0.10.1.1" "transformers==4.55.4"; then
  echo "[setup] vLLM install failed; the HF generate backend will be used" >&2
fi
uv pip install --system \
  torch \
  "transformers>=4.55,<5" \
  accelerate \
  safetensors \
  huggingface_hub \
  numpy
