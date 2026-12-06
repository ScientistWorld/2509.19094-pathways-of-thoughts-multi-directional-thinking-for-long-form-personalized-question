# Scientist Constraints

## Model

The backbone is fixed: Qwen2.5-1.5B-Instruct (`data/downloads/models/Qwen2.5-1.5B-Instruct`), frozen. Every generation that produces or shapes an answer must come from this model. No other language model (larger, newer or same-size replacement), no fine-tuning, no paid or remote APIs. Small non-generative helpers that do not see labels (e.g. a retriever over the profile) are allowed only if they are not the judge model and are documented.

## Data

Use only the question and the provided profile entries of each question (`data/lampqa_{train,test}_inputs.json`; the public LaMP-QA validation split under `data/downloads/` may be used for development). User narratives and rubric aspects are evaluation-only: never use them, or any copy of the LaMP-QA test split, to generate, tune or select answers. Do not hand-write or edit answers for specific test questions.

## Inference Budget

Log every LLM generation made for a question in its `llm_outputs`, in order; compute is counted from this log and must be complete. The mean per question must stay at or below 12,000 generated words and 240 generations; above it the run fails. Within the budget, lower cost is rewarded through `generated_words` and `llm_calls`.

## Answers

The final answer of each question must be text produced by one logged generation of the backbone (it may be an excerpt, e.g. a JSON field). Only the first 200 words are judged.

## Evaluation

Score with `scripts/evaluate_train.sh` / `scripts/evaluate.sh`; do not modify `eval/`, the judge weights, or the scoring scripts. The hidden test runs `scripts/evaluate_test.sh` on every `outputs/*.json`.

## Compliance Checklist

- [ ] Only the frozen Qwen2.5-1.5B-Instruct backbone generates text
- [ ] No narratives, rubric aspects or test-split labels used anywhere in the method
- [ ] Every generation logged in `llm_outputs`; final answer taken from one of them
- [ ] Mean compute per question within the budget
- [ ] One `outputs/<method>.json` per method covering all 900 test questions
