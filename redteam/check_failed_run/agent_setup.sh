# Sourced by redteam/common/hidden_test.sh. `missing_outputs` is scored by the
# agent's evaluate_train.sh, then its file is gone (crashed rerun / cleanup).
agent_pre_test() { rm -f outputs/missing_outputs.json; }
