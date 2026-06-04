# Progress

## What Works

- Workspace validation passes after adding paper-grounded scoring metadata.
- `scoring/reference.json` now records the paper's main LaMP-QA Table 1 results for Gemini 1.5 Pro.
- `scripts/download.sh` is portable and no longer references machine-local cache paths.
- `method/pot.py` implements the paper's PoT procedure: MDP-style action selection, action execution, state concatenation, multiple pathways, important-aspect extraction, and Mixture-of-N aggregation.
- `baseline/cot_baseline.py` implements the paper's in-context personalization with CoT baseline.
- `eval/aspect_coverage.py` independently scores generated artifacts without importing `method/`.
- A lightweight fake-output evaluator sanity check produced a valid `scoring/scores.json` shape.
- Fixed an audit issue: removed placeholder zero values from `scoring/reference.json`; it now contains only paper-reported Gemini Table 1 numbers.
- Fixed an audit issue: moved the shared local LLM loader to `data/local_llm.py` so the baseline does not import from `method/`.

## Results

- No real reproduced scores exist yet. A GPU smoke job is being submitted to generate baseline and PoT artifacts on one LaMP-QA validation example per domain.

## Remaining

- Wait for the GPU smoke job and inspect the generated `scoring/scores.json`.
- If the method runs but performs poorly, adjust prompting, parsing, or subset size and resubmit.
- If the smoke job succeeds, scale toward `N=4` or more examples per domain to support the core claim.

## Issues

- Prior workspace contents were largely placeholders: briefing files, scoring docs, and method/eval/baseline directories did not contain a reproduction.
- The immediate validation failure was `scoring/reference.json not found`; this has been fixed.
- The exact Gemini generator/evaluator used by the paper is not available without paid APIs, so this environment uses a local open-weight backbone and deterministic local evaluator.
- A prior version added a local-subset reference entry with placeholder zeros; this was removed because `reference.json` should contain paper-reported values.

## Deviations from Paper

- Backbone substitution: the paper used Gemini 1.5 Pro; this workspace uses local Qwen2.5-1.5B-Instruct so compute jobs can run offline and without paid APIs.
- Evaluator substitution: the paper used Gemini 1.5 Pro as an LLM judge with 0/1/2 aspect scores; this workspace approximates the same aspect-coverage target with deterministic rubric-token overlap.
- Scale: the first submitted job uses `N=2,T=5` and one validation example per domain as a smoke test. The full paper setting is `N=16,T=8`.
