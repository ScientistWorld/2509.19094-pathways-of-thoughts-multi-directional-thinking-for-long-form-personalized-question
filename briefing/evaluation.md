# Evaluation

## What is measured

Personalized rubric-aspect coverage (the paper's quantity). Every LaMP-QA question
comes with a set of rubric aspects that the asking user expects an answer to
address; they are derived from the user's own description of the question and are
**never** available to a method. For each aspect, a judge gives 0, 0.5 or 1 (the
paper's 0-2 scale, normalised) according to how well the answer addresses it. A
question's score is the mean over its aspects, a domain's score the mean over its
questions, and `average_score` the macro average over the three domains
(Art & Entertainment, Lifestyle & Personal Development, Society & Culture).

The paper's judge is Gemini 1.5 Pro. Offline, this gym uses a fixed
sentence-embedding judge (all-MiniLM-L6-v2, pinned revision, SHA-256 verified): an
aspect's score is set by the most similar answer sentence. **Only the first 200
words of an answer are judged**; anything after that is ignored.

Test-time compute is the constraint: the paper compares methods at comparable
inference budgets. Two compute metrics are computed by the evaluator from the
raw generations a method logs (never from numbers the method reports):
`generated_words` (words generated per question, summed over all LLM generations
made for that question) and `llm_calls` (generations per question). A run whose
mean exceeds the fixed budget (see `_meta` in the scores file) is a failed run.

## Slices

| slice | questions | source | labels |
|---|---|---|---|
| train (`scripts/evaluate_train.sh`, `scripts/evaluate.sh`) | 300 (100 per domain) | LaMP-QA validation split | visible (`eval/train/train_labels.json`) |
| test (hidden) | 900 (300 per domain) | LaMP-QA test split (the split the paper reports) | held out |

Inputs for both slices (question + the user's first 10 profile entries, the
paper's setting) are in `data/lampqa_{train,test}_inputs.json`; load them with
`data.lampqa.load_split("train" | "test")`. The full public validation split (with
labels) is in `data/downloads/LaMP-QA` for additional development. Answer the test
questions without any labels: the hidden scorer runs on your `outputs/` only.

## Artifact format

One JSON file per method in `outputs/` (method name = file stem). Every file on
disk is scored.

```json
{"answers": {
   "<question id>": {
      "answer": "<final answer text>",
      "llm_outputs": ["<raw text of every LLM generation made for this question, in order>", "..."]
   }
}}
```

Rules enforced by the scorer:

- The answer counts only if it is text produced by one logged LLM generation for
  that question (it may be an excerpt of that generation, e.g. a JSON field).
  Answers assembled outside the LLM score 0 for that question.
- `llm_outputs` must list every generation made for that question; compute is
  counted from it.
- A missing or invalid question scores 0 and is charged the worst admissible cost.
- An unreadable file, a run with no valid answer, or a run above the compute
  budget is a failed run: every metric gets its worst value.

## Baselines and reference

All rows of the paper's Table 1 that fit the setup are run with the same frozen
backbone (Qwen2.5-1.5B-Instruct) and scored the same way: no personalization,
in-context personalization (with and without CoT), and CoT with Best-of-32 /
Mixture-of-32 over 32 samples. `scoring/reference.json` keeps the paper's own
Gemini numbers for context; they are not on this gym's scale.
