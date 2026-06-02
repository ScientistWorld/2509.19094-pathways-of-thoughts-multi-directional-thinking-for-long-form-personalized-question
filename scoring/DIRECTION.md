# Research Direction

## Research Problem

This benchmark concerns long-form personalized question answering. The goal is to answer a user's current question using their past question history while producing text that covers the user-specific aspects expected for that question.

## Core Contribution

The paper studies inference-stage personalization: improving answer quality by changing how a frozen language model reasons, samples candidate answers, and combines those candidates at test time. Future improvements should stay within this test-time reasoning and aggregation problem.

## Approach Scope

Scientists may modify prompts, candidate generation schedules, action policies, pathway selection, candidate aggregation, and other inference-time control logic. They may also improve parsing, robustness, and evaluation-compatible output formatting as long as the method remains a frozen-model personalized QA approach.

## Out of Bounds

- Fine-tuning, supervised training, or reinforcement learning on LaMP-QA answers or evaluation rubrics.
- Replacing the task with retrieval-only answer extraction or another non-generative QA paradigm.
- Beating the benchmark by using a larger proprietary model, remote paid API, or substantially higher candidate budget.
- Using evaluation narratives or rubrics as input to the answer generator.
