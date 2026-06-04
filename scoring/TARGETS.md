# Evaluation Targets

## Primary: lampqa_gemini_main

Measures whether a personalized long-form QA system covers the user-specific aspects expected in LaMP-QA answers. The reference numbers are the paper's Gemini 1.5 Pro Table 1 results; local reproduced scores use the packaged offline semantic judge as a proxy for the paper's Gemini rubric judge.

- **Metric**: `average_score` (higher is better)
- **Domain metrics**: `arts_entertainment_score`, `lifestyle_personal_development_score`, and `society_culture_score` (higher is better)
- **Constraint metric**: `response_candidates` (lower is better for a comparable or better quality score)
- **Local diagnostic constraint**: `llm_calls` is reported by reproduced runs when available, but the paper did not publish this value for every Table 1 row.
- **Robustness constraint**: `domain_score_range` (lower is better) tracks whether improvements collapse on one LaMP-QA domain.
- **Verbosity constraint**: `answer_tokens` (lower is better at comparable quality) discourages inflated answers that game semantic overlap.
- **How to run evaluation**: generate answer artifacts for the LaMP-QA examples, then run `scripts/evaluate.sh` to compute normalized aspect-coverage scores and write `scoring/scores.json`.
