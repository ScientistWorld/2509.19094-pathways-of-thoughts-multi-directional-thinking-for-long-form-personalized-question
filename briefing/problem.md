# Problem Definition

## Research Question

Generate a long-form answer to a user's current question using the question and that user's prior question history (their profile) as context. The answer should cover the information needs and preferences the user has but did not state in the question.

## Why It Matters

Many open-ended questions are underspecified without personal background, goals, and preferred framing. A good personalized QA system should produce answers that are useful for the specific user, not only generically correct. Fine-tuning per user is usually impossible, so the question is how much a frozen language model can be improved purely at inference time, for a bounded amount of test-time compute.

## Setting

- Benchmark: LaMP-QA (three domains: Art & Entertainment, Lifestyle & Personal Development, Society & Culture).
- Backbone: a frozen Qwen2.5-1.5B-Instruct (`data/downloads/models/Qwen2.5-1.5B-Instruct`), used through `data/local_llm.py` or directly.
- Inputs per question: the question and the user's first 10 profile entries.

## Success Criteria

A successful system covers more of each user's expected aspects across all three LaMP-QA domains than the reference, without exceeding the test-time compute budget. Evaluation-only information (user narratives, rubric aspects) is never used during generation.
