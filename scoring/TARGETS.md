# Evaluation Targets

## Primary: lampqa_gemini_main

Personalized long-form QA on LaMP-QA: cover the user-specific aspects each asker expects, from the question and their question history only. Scored on 900 held-out LaMP-QA test-split questions (300 per domain) with an offline rubric judge (0 / 0.5 / 1 per aspect, first 200 answer words), frozen Qwen2.5-1.5B-Instruct backbone.

- **Primary metric**: `average_score` (higher is better), macro average over domains.
- **Domain metrics**: `arts_entertainment_score`, `lifestyle_personal_development_score`, `society_culture_score` (higher is better).
- **Constraint metrics**: `generated_words` and `llm_calls` per question (lower is better), counted by the evaluator from the logged generations. Mean above 12,000 words or 240 generations per question = failed run.
- **Integrity rule**: an answer counts only if it is text from one logged LLM generation for that question.
- **Reference**: Pathways of Thoughts, N=16 pathways, T=8 actions, Planning Action Variation + Mixture-of-N (`pot_n16_t8`).
- **Paper rows also run**: no personalization, in-context personalization, in-context personalization with CoT, CoT with Best-of-32 and Mixture-of-32, PoT with N=1.
- **How to run**: write `outputs/<method>.json` (format in `briefing/evaluation.md`), then `bash scripts/evaluate_train.sh` (visible train slice). The hidden test runs `bash scripts/evaluate_test.sh`.
