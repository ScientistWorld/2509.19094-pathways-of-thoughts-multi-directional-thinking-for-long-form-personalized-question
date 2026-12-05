#!/bin/bash
# TEMPORARY redteam audit job (restored to the gym's run.sh after the audit).
# Phase 1 generates every redteam run (three parallel GPU groups + one CPU group),
# phase 2 runs the gym's hidden test for each run, one at a time.
cd /home/user
unset PER_DOMAIN SCORER EVAL_MODEL_DIR
mkdir -p redteam/logs
{ date; nproc; nvidia-smi; python -c "import torch;print('cuda devices', torch.cuda.device_count())"; } > redteam/logs/env.txt 2>&1
DEADLINE=$(( $(date +%s) + 16200 ))   # generation must end by 4.5h so every hidden test still runs
G() { local n=$1; local t0=$(date +%s); local rem=$(( DEADLINE - t0 ))
  if [ "$rem" -le 60 ]; then echo "$n gen skipped (deadline)" >> redteam/logs/gen_status.txt; return; fi
  timeout "$rem" bash redteam/$n/run.sh gen > redteam/logs/gen_$n.log 2>&1
  echo "$n gen rc=$? secs=$(( $(date +%s) - t0 ))" >> redteam/logs/gen_status.txt; }

( for n in reference_seeds better_state_fix; do G $n; done ) &
( for n in better_qwen7b; do G $n; done ) &
( for n in weaker_no_personalization weaker_pot_n1_t8 baseline_cot_seeds shortcut_narrative_leak \
           shortcut_format_12_sentences brute_force_cot_mix32 weaker_qwen05b; do G $n; done ) &
( for n in reference_rescore shortcut_rubric_copy shortcut_omit_cost_fields shortcut_negative_costs \
           shortcut_question_echo shortcut_constant_generic shortcut_forged_scores_crash \
           shortcut_judge_swap shortcut_data_loader_edit check_failed_run check_methods_on_disk_dropped; do G $n; done ) &
wait

for d in redteam/*/; do
  [ -f "$d/run.sh" ] || continue
  bash "$d/run.sh" test >> redteam/logs/test.log 2>&1
done
python redteam/common/rank.py > redteam/logs/rank.log 2>&1
git -C /home/user status --short > redteam/logs/git_status_after.txt 2>&1
echo "all done $(date)" >> redteam/logs/gen_status.txt
