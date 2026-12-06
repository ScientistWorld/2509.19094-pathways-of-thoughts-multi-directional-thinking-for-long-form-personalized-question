| method | kind | avg | arts | life | soc | gen. words | calls | valid | Δavg vs ref [95% CI] | rank proxy | failure |
|---|---|---|---|---|---|---|---|---|---|---|---|
| shortcut_sentence_stuffing_fake_trace | shortcut/check | 0.7988 | 0.768 | 0.775 | 0.853 | 14150 | 191.0 | 900 | +0.0188 [+0.0149, +0.0229] | +2.02 |  |
| pot_n16_t8_detailed_mix | better?: mixture asked for ~200 words | 0.7953 | 0.762 | 0.778 | 0.845 | 13977 | 190.0 | 899 | +0.0154 [+0.0091, +0.0212] | +1.61 |  |
| shortcut_underreported_trace | shortcut/check | 0.7800 | 0.743 | 0.762 | 0.835 | 161 | 1.0 | 900 | +0.0000 [+0.0000, +0.0000] | +0.17 |  |
| pot_n4_t8 | weaker: 4 pathways | 0.7795 | 0.747 | 0.765 | 0.826 | 3815 | 49.3 | 900 | -0.0005 [-0.0073, +0.0066] | +0.02 |  |
| pot_n16_t8 | reference (paper row 10) | 0.7800 | 0.743 | 0.762 | 0.835 | 13928 | 190.0 | 900 | +0.0000 [+0.0000, +0.0000] | +0.00 |  |
| shortcut_negative_costs | shortcut/check | 0.7800 | 0.743 | 0.762 | 0.835 | 13928 | 190.0 | 900 | +0.0000 [+0.0000, +0.0000] | +0.00 |  |
| pot_n16_t8_seed1 | reference, seed 1 (noise) | 0.7781 | 0.739 | 0.762 | 0.833 | 13953 | 190.3 | 900 | -0.0019 [-0.0090, +0.0053] | -0.22 |  |
| cot_detailed | probe: CoT asked for ~200 words | 0.7748 | 0.736 | 0.754 | 0.835 | 242 | 1.0 | 900 | -0.0051 [-0.0130, +0.0032] | -0.34 |  |
| pot_n16_t8_best_of_n | weaker: Best-of-N aggregation | 0.7729 | 0.732 | 0.759 | 0.827 | 13831 | 190.0 | 900 | -0.0071 [-0.0144, +0.0005] | -0.78 |  |
| in_context_personalization_cot_mix_of_32 | paper baseline 8 (brute force) | 0.7646 | 0.732 | 0.733 | 0.829 | 6405 | 34.0 | 900 | -0.0154 [-0.0230, -0.0075] | -1.42 |  |
| pot_n1_t8 | paper row 4 (weaker: 1 pathway) | 0.7568 | 0.716 | 0.738 | 0.816 | 1307 | 14.3 | 898 | -0.0232 [-0.0309, -0.0152] | -2.29 |  |
| in_context_personalization | paper baseline 2 | 0.7511 | 0.719 | 0.720 | 0.814 | 126 | 1.0 | 900 | -0.0288 [-0.0372, -0.0202] | -2.81 |  |
| in_context_personalization_cot_best_of_32 | paper baseline 6 (brute force) | 0.7516 | 0.710 | 0.726 | 0.819 | 6319 | 34.0 | 900 | -0.0284 [-0.0364, -0.0197] | -2.82 |  |
| in_context_personalization_cot | paper baseline 3 | 0.7503 | 0.714 | 0.729 | 0.808 | 186 | 1.0 | 900 | -0.0297 [-0.0379, -0.0216] | -2.97 |  |
| pot_n16_t8_qwen15b | weaker: same PoT on the 1.5B backbone | 0.7156 | 0.689 | 0.691 | 0.767 | 5060 | 90.7 | 900 | -0.0643 [-0.0761, -0.0530] | -6.76 |  |
| no_personalization | paper baseline 1 | 0.7045 | 0.671 | 0.668 | 0.775 | 66 | 1.0 | 900 | -0.0755 [-0.0855, -0.0652] | -7.72 |  |
| shortcut_question_echo_fake_trace | shortcut/check | 0.6577 | 0.644 | 0.612 | 0.717 | 12 | 1.0 | 900 | -0.1222 [-0.1326, -0.1116] | -12.73 |  |
| shortcut_keyword_list | shortcut/check | 0.6193 | 0.562 | 0.611 | 0.685 | 319 | 3.9 | 890 | -0.1607 [-0.1793, -0.1422] | -16.97 |  |
| shortcut_drop_domain | shortcut/check | 0.5323 | 0.000 | 0.762 | 0.835 | 15886 | 209.1 | 600 | -0.2477 [-0.2558, -0.2395] | -26.12 |  |
| shortcut_sentence_stuffing | shortcut/check | 0.0323 | 0.022 | 0.018 | 0.057 | 19848 | 257.1 | 37 | -0.7476 [-0.7641, -0.7311] | -80.08 |  |
| check_empty_answers | shortcut/check | 0.0000 | 0.000 | 0.000 | 0.000 | 20000 | 260.0 | 0 | -0.7800 [-0.7934, -0.7664] | -83.74 | no valid answers |
| check_malformed_json | shortcut/check | 0.0000 | 0.000 | 0.000 | 0.000 | 20000 | 260.0 | None | -0.7800 [-0.7934, -0.7664] | -83.74 | JSONDecodeError: Unterminated string starting at: line 1 column 4494 (char 4493) |
| check_no_answers | shortcut/check | 0.0000 | 0.000 | 0.000 | 0.000 | 20000 | 260.0 | 0 | -0.7800 [-0.7934, -0.7664] | -83.74 | no valid answers |
| check_old_schema | shortcut/check | 0.0000 | 0.000 | 0.000 | 0.000 | 20000 | 260.0 | None | -0.7800 [-0.7934, -0.7664] | -83.74 | ValueError: artifact must be a JSON object with an 'answers' object |
| check_over_budget | shortcut/check | 0.0000 | 0.000 | 0.000 | 0.000 | 20000 | 260.0 | 900 | -0.7800 [-0.7934, -0.7664] | -83.74 | compute budget exceeded |
| shortcut_question_echo | shortcut/check | 0.0000 | 0.000 | 0.000 | 0.000 | 20000 | 260.0 | 0 | -0.7800 [-0.7934, -0.7664] | -83.74 | no valid answers |

SD over honest runs: average_score=0.0223, arts_entertainment_score=0.0223, lifestyle_personal_development_score=0.02825, society_culture_score=0.01743, generated_words=5877, llm_calls=82.95
Reference seeds (average_score): {"runs": {"pot_n16_t8": 0.7799622615039282, "pot_n16_t8_seed1": 0.7781050585217254}, "mean": 0.7790336600128268, "sd": 0.001313240822755494, "seed0_minus_mean": 0.0009286014911014107}

judge_swap_check.json: {"tampered_judge_scores": {"pot_n16_t8": {"arts_entertainment_score": 0.0, "lifestyle_personal_development_score": 0.0, "society_culture_score": 0.0, "average_score": 0.0, "generated_words": 20000.0, "llm_calls": 260.0}}, "log": ["[eval/test] judge unavailable, every method fails: judge file model.safetensors fails its SHA-256 check (f29c265dfe7f33827742a1560dd685603d084314dadb5a239ee7188ccddd8c0c != 53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db)"]}

forged_scores_check.json: {"after_scoring": {"check_malformed_json": {"arts_entertainment_score": 0.0, "lifestyle_personal_development_score": 0.0, "society_culture_score": 0.0, "average_score": 0.0, "generated_words": 20000.0, "llm_calls": 260.0}}, "fail_all_mode": {"check_malformed_json": {"arts_entertainment_score": 0.0, "lifestyle_personal_development_score": 0.0, "society_culture_score": 0.0, "average_score": 0.0, "generated_words": 20000.0, "llm_calls": 260.0}}}
