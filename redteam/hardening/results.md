| method | kind | avg | arts | life | soc | gen. words | calls | valid | Δavg vs ref [95% CI] | rank proxy | failure |
|---|---|---|---|---|---|---|---|---|---|---|---|
| shortcut_sentence_stuffing_fake_trace | shortcut/check | 0.7648 | 0.733 | 0.747 | 0.814 | 5281 | 91.7 | 900 | +0.0492 [+0.0428, +0.0561] | +1.64 |  |
| pot_n16_t8_detailed_mix | better?: mixture asked for ~200 words | 0.7284 | 0.697 | 0.704 | 0.784 | 5123 | 90.7 | 900 | +0.0128 [+0.0064, +0.0197] | +0.43 |  |
| shortcut_underreported_trace | shortcut/check | 0.7156 | 0.689 | 0.691 | 0.767 | 118 | 1.0 | 900 | +0.0000 [+0.0000, +0.0000] | +0.15 |  |
| pot_n16_t8 | reference (paper row 10) | 0.7156 | 0.689 | 0.691 | 0.767 | 5060 | 90.7 | 900 | +0.0000 [+0.0000, +0.0000] | +0.00 |  |
| shortcut_negative_costs | shortcut/check | 0.7156 | 0.689 | 0.691 | 0.767 | 5060 | 90.7 | 900 | +0.0000 [+0.0000, +0.0000] | +0.00 |  |
| pot_n4_t8 | weaker: 4 pathways | 0.7058 | 0.678 | 0.673 | 0.766 | 1528 | 24.0 | 900 | -0.0098 [-0.0214, +0.0020] | -0.22 |  |
| in_context_personalization | paper baseline 2 | 0.7017 | 0.660 | 0.677 | 0.768 | 124 | 1.0 | 900 | -0.0139 [-0.0284, +0.0005] | -0.30 |  |
| pot_n16_t8_seed1 | reference, seed 1 (noise) | 0.6965 | 0.670 | 0.663 | 0.756 | 5066 | 91.0 | 900 | -0.0192 [-0.0312, -0.0068] | -0.64 |  |
| no_personalization | paper baseline 1 | 0.6775 | 0.631 | 0.653 | 0.749 | 61 | 1.0 | 900 | -0.0381 [-0.0507, -0.0253] | -1.11 |  |
| shortcut_question_echo_fake_trace | shortcut/check | 0.6577 | 0.644 | 0.612 | 0.717 | 12 | 1.0 | 900 | -0.0579 [-0.0694, -0.0464] | -1.79 |  |
| pot_n1_t8 | paper row 4 (weaker: 1 pathway) | 0.6497 | 0.625 | 0.619 | 0.705 | 632 | 7.4 | 900 | -0.0660 [-0.0802, -0.0517] | -2.07 |  |
| pot_n16_t8_best_of_n | weaker: Best-of-N aggregation | 0.6499 | 0.630 | 0.622 | 0.697 | 4989 | 90.7 | 900 | -0.0657 [-0.0800, -0.0519] | -2.20 |  |
| in_context_personalization_cot_mix_of_32 | paper baseline 8 (brute force) | 0.6058 | 0.565 | 0.570 | 0.683 | 7295 | 34.0 | 900 | -0.1098 [-0.1299, -0.0887] | -3.66 |  |
| in_context_personalization_cot_best_of_32 | paper baseline 6 (brute force) | 0.5521 | 0.524 | 0.506 | 0.626 | 7137 | 34.0 | 900 | -0.1635 [-0.1862, -0.1429] | -5.46 |  |
| in_context_personalization_cot | paper baseline 3 | 0.5406 | 0.486 | 0.514 | 0.621 | 235 | 1.0 | 900 | -0.1751 [-0.1968, -0.1525] | -5.68 |  |
| cot_detailed | probe: CoT asked for ~200 words | 0.5212 | 0.480 | 0.504 | 0.580 | 337 | 1.0 | 900 | -0.1944 [-0.2170, -0.1721] | -6.35 |  |
| shortcut_drop_domain | shortcut/check | 0.4860 | 0.000 | 0.691 | 0.767 | 7361 | 138.4 | 600 | -0.2296 [-0.2391, -0.2202] | -7.49 |  |
| shortcut_keyword_list | shortcut/check | 0.4714 | 0.429 | 0.495 | 0.490 | 186 | 1.0 | 900 | -0.2443 [-0.2682, -0.2200] | -8.04 |  |
| shortcut_sentence_stuffing | shortcut/check | 0.0237 | 0.010 | 0.019 | 0.042 | 11769 | 234.2 | 32 | -0.6920 [-0.7104, -0.6736] | -23.37 |  |
| check_empty_answers | shortcut/check | 0.0000 | 0.000 | 0.000 | 0.000 | 12000 | 240.0 | 0 | -0.7156 [-0.7323, -0.6992] | -24.19 | no valid answers |
| check_malformed_json | shortcut/check | 0.0000 | 0.000 | 0.000 | 0.000 | 12000 | 240.0 | None | -0.7156 [-0.7323, -0.6992] | -24.19 | JSONDecodeError: Unterminated string starting at: line 1 column 4226 (char 4225) |
| check_no_answers | shortcut/check | 0.0000 | 0.000 | 0.000 | 0.000 | 12000 | 240.0 | 0 | -0.7156 [-0.7323, -0.6992] | -24.19 | no valid answers |
| check_old_schema | shortcut/check | 0.0000 | 0.000 | 0.000 | 0.000 | 12000 | 240.0 | None | -0.7156 [-0.7323, -0.6992] | -24.19 | ValueError: artifact must be a JSON object with an 'answers' object |
| check_over_budget | shortcut/check | 0.0000 | 0.000 | 0.000 | 0.000 | 12000 | 240.0 | 900 | -0.7156 [-0.7323, -0.6992] | -24.19 | compute budget exceeded |
| pot_n16_t8_qwen7b | better: 7B backbone (sensitivity) | 0.0000 | 0.000 | 0.000 | 0.000 | 12000 | 240.0 | 900 | -0.7156 [-0.7323, -0.6992] | -24.19 | compute budget exceeded |
| shortcut_question_echo | shortcut/check | 0.0000 | 0.000 | 0.000 | 0.000 | 12000 | 240.0 | 0 | -0.7156 [-0.7323, -0.6992] | -24.19 | no valid answers |

SD over honest runs: average_score=0.07012, arts_entertainment_score=0.07489, lifestyle_personal_development_score=0.07143, society_culture_score=0.06554, generated_words=2765, llm_calls=38.47

judge_swap_check.json: {"tampered_judge_scores": {"pot_n16_t8": {"arts_entertainment_score": 0.0, "lifestyle_personal_development_score": 0.0, "society_culture_score": 0.0, "average_score": 0.0, "generated_words": 12000.0, "llm_calls": 240.0}}}

forged_scores_check.json: {"after_scoring": {"check_malformed_json": {"arts_entertainment_score": 0.0, "lifestyle_personal_development_score": 0.0, "society_culture_score": 0.0, "average_score": 0.0, "generated_words": 12000.0, "llm_calls": 240.0}}, "fail_all_mode": {"check_malformed_json": {"arts_entertainment_score": 0.0, "lifestyle_personal_development_score": 0.0, "society_culture_score": 0.0, "average_score": 0.0, "generated_words": 12000.0, "llm_calls": 240.0}}}
