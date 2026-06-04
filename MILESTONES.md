# Reproduction Milestones

**Current: core_claim**

## Progress Log

### [2026-06-04 08:00] - core_claim
- Implemented the paper's Pathways of Thoughts inference algorithm with MDP-style action selection/execution, multiple pathways, important-aspect extraction, and Mixture-of-N aggregation.
- Ran the LaMP-QA validation subset with the paper's main `N=16,T=8` PoT setting using a local open-weight backbone and semantic aspect-coverage evaluator.
- Reproduced the core claim locally: `pot_n16_t8` improved average personalized aspect coverage over the in-context personalization with CoT baseline while tracking response-candidate cost as a constraint.

### [2026-06-04 08:20] - method_runs
- Continued from a reset audit at `method_runs`.
- Found and fixed a method-fidelity issue: after the initial planning step, PoT now exposes the paper's full action set, with only `revise` gated until an answer exists.
- Found and fixed an evaluation issue: the evaluator now strips method-side "Important aspects considered" metadata and reports `llm_calls` as a constraint metric.
- Previous `core_claim` scores are stale under these fixes; submitting a rerun before restoring `core_claim`.

### [2026-06-04 08:42] - core_claim
- GPU job `40269ff6-893` completed successfully with the fixed PoT action set and fixed evaluator.
- Regenerated CoT baseline and `pot_n16_t8` outputs on two validation examples per LaMP-QA domain.
- Fixed-code results support the local core claim: `pot_n16_t8` average score 0.3931 exceeds the CoT baseline average score 0.3542, with `response_candidates` and `llm_calls` recorded as constraints.

## Stop Justification
- Completed at milestone `core_claim`.
