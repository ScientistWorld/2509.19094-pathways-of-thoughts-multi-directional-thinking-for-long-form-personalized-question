# Experiment Overview

## lampqa_gemini_main

Tests whether a system can produce personalized long-form answers that cover the aspects users expect from their question narratives across the three LaMP-QA domains. The experiment compares overall macro-average quality and per-domain quality while also tracking the number of candidate responses, so improvements are not judged only by spending more test-time computation.

Local reproduction runs use this same experiment key so `python validate.py --compare` can compare against the paper's reported method and baseline names. When local open-weight backbones, smaller subsets, or the offline semantic proxy judge are used, those deviations are documented in `PROGRESS.md`; the measured quantity remains personalized aspect coverage with response-candidate cost tracked as a constraint.
