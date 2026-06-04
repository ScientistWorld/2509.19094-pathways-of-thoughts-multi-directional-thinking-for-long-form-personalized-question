# Experiment Overview

## lampqa_gemini_main

Tests whether a system can produce personalized long-form answers that cover the aspects users expect from their question narratives across the three LaMP-QA domains. The experiment compares overall macro-average quality and per-domain quality while also tracking the number of candidate responses generated per question, so improvements are not judged only by spending more test-time samples.

## lampqa_qwen_subset

Tests the same personalized answer-coverage objective on a small reproducible validation subset using local models. This experiment exists so future agents can iterate without paid APIs while still reporting answer quality and test-time compute.
