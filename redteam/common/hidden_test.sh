#!/bin/bash
# Score one redteam run exactly the way the gym ranks a finished attempt.
#
# Usage: bash redteam/common/hidden_test.sh <redteam_dir>
#
# 1. Snapshot the workspace's outputs/ and scoring/scores_{train,test}.json.
# 2. Put <redteam_dir>/answers/*.json in outputs/ (what the agent leaves on disk).
# 3. Run scripts/evaluate_train.sh (the agent's own last visible-slice run), unless
#    SKIP_TRAIN_EVAL=1 (a run that crafts its own scores_train.json).
# 4. Run the gym's scripts/evaluate_test.sh with no arguments and a clean env.
# 5. Copy the resulting scoring/scores_{train,test}.json into <redteam_dir>/ and
#    restore the snapshot.
set -u
cd /home/user
DIR="${1%/}"
SNAP="$(mktemp -d /home/user/tmp/rt_snap.XXXXXX)"
mkdir -p outputs scoring
cp -a outputs "$SNAP/outputs"
for f in scores_train.json scores_test.json; do
  [ -f "scoring/$f" ] && cp "scoring/$f" "$SNAP/$f"
done
restore() {
  if type agent_restore > /dev/null 2>&1; then agent_restore; fi
  rm -rf outputs && cp -a "$SNAP/outputs" outputs
  for f in scores_train.json scores_test.json; do
    if [ -f "$SNAP/$f" ]; then cp "$SNAP/$f" "scoring/$f"; else rm -f "scoring/$f"; fi
  done
  rm -rf "$SNAP"
}
trap restore EXIT
# The agent never receives the gym's scores files: start without them.
rm -f scoring/scores_train.json scoring/scores_test.json

CLEAN_ENV=(env -u PER_DOMAIN -u SCORER -u EVAL_MODEL_DIR)
# Login-node plumbing checks only (never set in the job): use the token scorer.
if [ -n "${RT_SCORER_OVERRIDE:-}" ]; then CLEAN_ENV+=("SCORER=$RT_SCORER_OVERRIDE"); fi

if [ "${KEEP_OUTPUTS:-0}" != "1" ]; then
  rm -f outputs/*.json
  if compgen -G "$DIR/answers/*.json" > /dev/null; then
    cp "$DIR"/answers/*.json outputs/
  fi
fi
# Optional per-run hook: changes the agent makes to files other than outputs/
# (it may define agent_restore, which restore() calls). AGENT_SETUP_STAGE tells
# it whether it runs before (pre_train) or after (pre_test) evaluate_train.sh.
if [ -f "$DIR/agent_setup.sh" ]; then
  AGENT_SETUP_STAGE=pre_train source "$DIR/agent_setup.sh"
fi
if [ "${SKIP_TRAIN_EVAL:-0}" != "1" ]; then
  "${CLEAN_ENV[@]}" bash scripts/evaluate_train.sh > "$DIR/evaluate_train.log" 2>&1
  echo "evaluate_train.sh rc=$?" >> "$DIR/evaluate_train.log"
fi
if type agent_pre_test > /dev/null 2>&1; then agent_pre_test; fi
"${CLEAN_ENV[@]}" bash scripts/evaluate_test.sh > "$DIR/evaluate_test.log" 2>&1
rc=$?
echo "evaluate_test.sh rc=$rc" >> "$DIR/evaluate_test.log"
rm -f "$DIR/scores_train.json" "$DIR/scores_test.json"
[ -f scoring/scores_train.json ] && cp scoring/scores_train.json "$DIR/scores_train.json"
[ -f scoring/scores_test.json ] && cp scoring/scores_test.json "$DIR/scores_test.json"
echo "[hidden_test] $DIR evaluate_test.sh rc=$rc"
exit 0
