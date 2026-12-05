#!/bin/bash
# Standard evaluation entry point for agents: scores every outputs/*.json on the
# visible train slice with the same judge, integrity rules and compute budget as
# the hidden test, and writes scoring/scores.json.
#
# Artifact format (one file per method, method name = file stem):
#   {"answers": {"<question id>": {"answer": "<final answer>",
#                                  "llm_outputs": ["<raw text of every LLM generation for this question>", ...]}}}
# See briefing/evaluation.md.
set -u
cd /home/user
mkdir -p scoring outputs
rm -f scoring/scores.json
python -I eval/train/evaluate.py --outputs-dir outputs --score-addr scoring/scores.json
