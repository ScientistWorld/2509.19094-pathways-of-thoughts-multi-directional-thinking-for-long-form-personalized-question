# Overview

- **Paper ID:** 2509.19094
- **Title:** Pathways of Thoughts: Multi-Directional Thinking for Long-form Personalized Question Answering
- **Domain:** Natural language generation / personalized question answering
- **TL;DR:** The paper improves personalized QA by exploring multiple LLM thinking pathways at inference time and aggregating their candidate answers.

## Short Summary

The task is to answer a user's current question using their prior question history as personalization context. Pathways of Thoughts treats response generation as an iterative action-selection process, producing multiple reasoning pathways and mixing their answers. The paper reports higher LaMP-QA aspect coverage than strong personalization and test-time sampling baselines.

## Key Results (paper, Gemini 1.5 Pro)

- PoT with `N=16,T=8` reaches a macro score of `0.4440` on LaMP-QA.
- The best reported baseline, in-context personalization with CoT and Mix-of-32, reaches `0.4007`.
- Human annotators preferred PoT in 66% of sampled comparisons, with 15% ties.

## This Gym

Frozen Qwen2.5-1.5B-Instruct backbone, offline rubric judge, 900 held-out LaMP-QA test-split questions, compute counted from logged generations. See `briefing/evaluation.md`.
