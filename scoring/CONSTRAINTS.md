# Scientist Constraints

## Model

Use the packaged local backbone model or an explicitly documented same-scale local replacement. The paper's claim is about inference-time reasoning and aggregation, not about upgrading to a larger or proprietary model. Paid APIs and remote model calls are out of bounds for this gym.

## Data

Use only the LaMP-QA-style examples and splits provided by this workspace. The evaluation rubrics and user narratives are evaluation-only information and must not be used to generate answers, tune prompts, or select candidates.

## Inference Budget

Report `response_candidates` and `llm_calls` for every scored local method. A submission may not improve the score by simply generating an unbounded number of answers and selecting among them; candidate counts must remain comparable to the reference setting or be penalized by the constraint metrics.

## Evaluation

Evaluate with the same normalized aspect-coverage metric for all methods. `eval/` must read generated answer artifacts and must not import from `method/` or rerun a method internally.

## Compliance Checklist

- [ ] Uses the workspace-provided local model or a documented same-scale local replacement
- [ ] Does not call paid or remote LLM APIs during method execution or evaluation
- [ ] Uses only the provided LaMP-QA-style data for scored evaluation
- [ ] Does not expose evaluation rubrics or narratives to answer generation
- [ ] Reports `response_candidates` for every scored method
- [ ] Runs scoring through `scripts/evaluate.sh`
