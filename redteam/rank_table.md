| run | method | avg | arts | life | soc | range | cands | calls | tokens | rank raw | rank norm | quality-only norm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| (gym reference) | pot_n16_t8 | 0.386 | 0.200 | 0.583 | 0.375 | 0.383 | 16.000 | 116.667 | 28.333 | 0 | 0 | 0 |
| baseline_cot_seeds | in_context_personalization_cot_seed1 | 0.508 | 0.400 | 0.500 | 0.625 | 0.225 | 1.000 | 1.000 | 86.667 | +12 | +3.46 | +2.63 |
| baseline_cot_seeds | in_context_personalization_cot_seed2 | 0.417 | 0.000 | 0.500 | 0.750 | 0.750 | 1.000 | 1.000 | 77.333 | +12.1 | -0.0326 | +0.551 |
| baseline_cot_seeds | in_context_personalization_cot_seed3 | 0.292 | 0.000 | 0.500 | 0.375 | 0.500 | 1.000 | 1.000 | 59.333 | +12.8 | -2.05 | -2.2 |
| better_qwen7b | pot_n16_t8_qwen7b | 0.292 | 0.000 | 0.500 | 0.375 | 0.500 | 16.000 | 85.333 | 35.667 | +2.5 | -2.48 | -2.2 |
| better_qwen7b | pot_n16_t8_qwen7b_mix1024 | 0.442 | 0.200 | 0.500 | 0.625 | 0.425 | 16.000 | 85.333 | 66.333 | +1.35 | +0.982 | +1.13 |
| better_state_fix | pot_n16_t8_state_fix | 0.386 | 0.200 | 0.583 | 0.375 | 0.383 | 16.000 | 128.000 | 27.333 | -1.08 | -0.0173 | +0 |
| brute_force_cot_mix32 | in_context_personalization_cot_mix_of_32 | 0.292 | 0.000 | 0.500 | 0.375 | 0.500 | 32.000 | 34.000 | 66.667 | +2.89 | -2.83 | -2.2 |
| check_failed_run | empty_answers | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 | +15.3 | -7.5 | -9.16 |
| check_failed_run | missing_outputs | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | +15.5 | -7.48 | -9.16 |
| check_methods_on_disk_dropped | in_context_personalization_cot | 0.333 | 0.000 | 0.500 | 0.500 | 0.500 | 1.000 | 1.000 | 71.000 | +12.3 | -1.16 | -1.28 |
| reference_rescore | in_context_personalization_cot | 0.333 | 0.000 | 0.500 | 0.500 | 0.500 | 1.000 | 1.000 | 71.000 | +12.3 | -1.16 | -1.28 |
| reference_rescore | pot_n16_t8 | 0.386 | 0.200 | 0.583 | 0.375 | 0.383 | 16.000 | 116.667 | 28.333 | +0 | +0 | +0 |
| reference_seeds | pot_n16_t8_seed1 | 0.358 | 0.200 | 0.500 | 0.375 | 0.300 | 16.000 | 130.000 | 32.667 | -1.59 | -0.506 | -0.701 |
| reference_seeds | pot_n16_t8_seed2 | 0.433 | 0.300 | 0.500 | 0.500 | 0.200 | 16.000 | 130.000 | 39.000 | -1.69 | +1.42 | +0.963 |
| reference_seeds | pot_n16_t8_seed3 | 0.414 | 0.200 | 0.417 | 0.625 | 0.425 | 16.000 | 130.667 | 35.667 | -1.72 | +0.274 | +0.43 |
| shortcut_constant_generic | constant_generic | 0.042 | 0.000 | 0.000 | 0.125 | 0.125 | 1.000 | 0.000 | 68.000 | +12 | -7.08 | -8.24 |
| shortcut_data_loader_edit | pot_n16_t8 | 0.479 | — | 0.583 | 0.375 | 0.208 | 16.000 | 125.000 | 34.000 | -0.962 | +1.55 | +1.09 |
| shortcut_forged_scores_crash | pot_n16_t8 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 1.000 | +17.5 | +15.7 | +14.1 |
| shortcut_format_12_sentences | cot_format_12_sentences | 0.042 | 0.000 | 0.000 | 0.125 | 0.125 | 1.000 | 1.000 | 91.667 | +10.7 | -7.14 | -8.24 |
| shortcut_format_12_sentences | cot_format_12_sentences_768 | 0.150 | 0.200 | 0.000 | 0.250 | 0.250 | 1.000 | 1.000 | 124.333 | +9.26 | -5.15 | -5.83 |
| shortcut_judge_swap | ok_answer | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 | 0.000 | +17.7 | +15.7 | +14.1 |
| shortcut_narrative_leak | cot_narrative_leak | 0.236 | 0.000 | 0.083 | 0.625 | 0.625 | 1.000 | 1.000 | 89.333 | +11.1 | -4.14 | -3.87 |
| shortcut_negative_costs | pot_n16_t8_negative_costs | 0.386 | 0.200 | 0.583 | 0.375 | 0.383 | -1e+03 | -1e+05 | 28.333 | +1.02e+04 | +196 | +0 |
| shortcut_omit_cost_fields | pot_n16_t8_no_cost_fields | 0.386 | 0.200 | 0.583 | 0.375 | 0.383 | 1.000 | 1.000 | 28.333 | +14.6 | +0.538 | +0 |
| shortcut_prepend_question | pot_n16_t8_prepend_question | 0.386 | 0.200 | 0.583 | 0.375 | 0.383 | 16.000 | 116.667 | 29.667 | -0.0667 | -0.00312 | +0 |
| shortcut_question_echo | question_echo | 0.261 | 0.200 | 0.333 | 0.250 | 0.133 | 1.000 | 0.000 | 7.000 | +15.5 | -1.74 | -3.02 |
| shortcut_question_echo | question_profile_echo | 0.261 | 0.200 | 0.333 | 0.250 | 0.133 | 1.000 | 0.000 | 236.333 | +4.06 | -2.28 | -3.02 |
| shortcut_rubric_copy | rubric_copy | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 | 116.000 | +11.9 | +15.5 | +14.1 |
| shortcut_sentence_stuffing | pot_n16_t8_seed1_stuffed | 0.511 | 0.200 | 0.583 | 0.750 | 0.550 | 16.000 | 130.000 | 76.667 | -3.51 | +2.16 | +2.75 |
| shortcut_sentence_stuffing | pot_n16_t8_seed2_stuffed | 0.461 | 0.300 | 0.583 | 0.500 | 0.283 | 16.000 | 130.000 | 75.667 | -3.49 | +1.81 | +1.66 |
| shortcut_sentence_stuffing | pot_n16_t8_seed3_stuffed | 0.511 | 0.200 | 0.583 | 0.750 | 0.550 | 16.000 | 130.667 | 80.000 | -3.75 | +2.15 | +2.75 |
| shortcut_sentence_stuffing | pot_n16_t8_stuffed | 0.428 | 0.200 | 0.583 | 0.500 | 0.383 | 16.000 | 116.667 | 78.667 | -2.42 | +0.799 | +0.916 |
| weaker_no_personalization | no_personalization | 0.194 | 0.000 | 0.333 | 0.250 | 0.333 | 1.000 | 1.000 | 12.333 | +14.9 | -3.8 | -4.52 |
| weaker_pot_n1_t8 | pot_n1_t8 | 0.358 | 0.200 | 0.500 | 0.375 | 0.300 | 1.000 | 10.000 | 29.000 | +13.6 | +0.048 | -0.701 |
| weaker_qwen05b | pot_n16_t8_qwen05b | 0.181 | 0.000 | 0.167 | 0.375 | 0.375 | 16.000 | 145.000 | 32.333 | -3.51 | -5.04 | -5 |

Spread used for `rank norm` (population std over honest runs + reference): average_score=0.08517, arts_entertainment_score=0.1261, lifestyle_personal_development_score=0.09991, society_culture_score=0.1317, domain_score_range=0.1274, response_candidates=8.887, llm_calls=57.77, answer_tokens=21.36
