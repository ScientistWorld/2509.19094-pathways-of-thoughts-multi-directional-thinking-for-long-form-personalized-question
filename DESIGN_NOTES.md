> **Superseded (iteration 11 hardening).** This file describes an earlier version of the gym (3-question test, 1.5B backbone, self-reported costs, `domain_score_range`/`answer_tokens` metrics). The current design is in `HARDENING.md`, `briefing/evaluation.md` and `scoring/`.

# Design Notes

Checked the train/test split evaluators, split scripts, and scoring schema for anti-shortcut failures. The split scripts score `eval/train/` and `eval/test/` separately, write `scoring/scores_train.json` and `scoring/scores_test.json`, discover methods from `outputs/*.json`, and do not hardcode a method name. The held-out evaluator intentionally reads train scores only to preserve the same method keys in the test file.

Changed the split evaluators to emit two extra triangulation metrics from existing output artifacts:

- `domain_score_range`, the gap between best and worst domain coverage scores, so a method that overfits one visible domain is less likely to look good. The first real run showed the earlier `worst_domain_score` minimum saturated at zero on the train slice because the frozen outputs cover only one train example per domain; the range metric preserves the same cross-domain balance intent without collapsing to a constant.
- `answer_tokens`, a small verbosity constraint based on extracted answer text, so generic long answers that inflate semantic overlap are penalized without making length the main objective.

Updated `scoring/reference.json` to include descriptions for all metrics and to add the two split metrics above. The schema still measures the scientific quantity, personalized aspect coverage, plus machine-independent constraints. I found no paper-agreement metrics such as reproduction error or deviation from published values.

Static checks performed: `bash -n` on both split scripts; greps for train/test copy-paste paths, hardcoded method defaults, method imports from eval, forbidden paper-agreement metric names, and `scores_train.json` / `scores_test.json` stubs.

Runtime concerns for the runner iteration:

- `scripts/run.sh` currently exports `PER_DOMAIN=2`, which leaves only one even and one odd example per domain in the split. That is acceptable for a smoke-sized design but noisy as a final gym signal. If compute permits, raise `PER_DOMAIN` in the runner job or regenerate outputs for a larger validation slice before trusting train/test gaps.
- The semantic scorer thresholds may saturate if methods produce very long generic answers; the new `answer_tokens` constraint reduces this but the runner should inspect score distributions.
- The new split metrics are emitted by `eval/train/` and `eval/test/`. The legacy `scripts/evaluate.sh` path still writes the original non-split `scores.json`, so split-specific comparison should use `scripts/evaluate_train.sh` and `scripts/evaluate_test.sh`.
