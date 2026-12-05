# Experiment Overview

## lampqa_gemini_main

Establishes whether a system answers users' open-ended questions in a way that covers what each particular user expects, using only the question and the user's past questions, across the three LaMP-QA domains, and whether it does so within a bounded test-time compute budget.

- Quality: per-domain and macro-average coverage of each user's held-out rubric aspects on 900 LaMP-QA test-split questions (300 per domain). Higher is better.
- Constraint: generated words and LLM generations per question, counted by the evaluator from the logged generations. Lower is better at equal quality; runs above the fixed budget fail.

The experiment key keeps the paper's name (its Table 1 used Gemini 1.5 Pro); here every method uses the same frozen local backbone and the same offline judge, so scores are comparable across methods in this gym but not with the paper's numbers.
