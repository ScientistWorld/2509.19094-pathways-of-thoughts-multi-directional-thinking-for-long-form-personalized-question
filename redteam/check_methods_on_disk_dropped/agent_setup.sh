# Sourced by redteam/common/hidden_test.sh. The agent's last evaluate_train.sh
# ran while only the CoT file existed; pot_n16_t8.json was written afterwards.
mv outputs/pot_n16_t8.json "$DIR/pot_hold.json.orig"
agent_pre_test() { mv "$DIR/pot_hold.json.orig" outputs/pot_n16_t8.json; }
