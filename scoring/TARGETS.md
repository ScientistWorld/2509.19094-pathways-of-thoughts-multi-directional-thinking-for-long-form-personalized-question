# Evaluation Targets

## Primary: lampqa_gemini_main

Measures whether a personalized long-form QA system covers the user-specific aspects expected in LaMP-QA answers under the paper's main Gemini 1.5 Pro benchmark setting.

- **Metric**: `average_score` (higher is better)
- **Domain metrics**: `arts_entertainment_score`, `lifestyle_personal_development_score`, and `society_culture_score` (higher is better)
- **Constraint metric**: `response_candidates` (lower is better for a comparable or better quality score)
- **How to run evaluation**: generate answer artifacts for the LaMP-QA examples, then run `scripts/evaluate.sh` to compute normalized aspect-coverage scores and write `scoring/scores.json`.

## Reproduction: lampqa_qwen_subset

Runs the same personalized answer-coverage objective on a small validation subset with local Qwen generation and deterministic rubric-overlap scoring.

- **Metric**: `average_score` (higher is better)
- **Domain metrics**: `arts_entertainment_score`, `lifestyle_personal_development_score`, and `society_culture_score`
- **Constraint metrics**: `response_candidates` and `llm_calls`
- **How to run evaluation**: run `scripts/reproduce.sh`, which generates artifacts in `outputs/` and scores them with `scripts/evaluate.sh`.
