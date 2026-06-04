# Reproduction Milestones

**Current: method_runs**

## Progress Log

### [2026-06-04 08:47] - method_runs
- Continued the reset audit from `method_runs`.
- Verified the implementation contains the actual PoT computation and that evaluation is independent and artifact-based.
- Found and fixed a stale `scores.json` issue caused by a token-scorer smoke check; restored real semantic scores from completed job `40269ff6-893`.
- Keeping the milestone at `method_runs` and submitting a fresh semantic rerun before restoring `core_claim`.

### [2026-06-04 08:49] - method_runs
- No new job artifact appeared after the prior submit action, so there is still no fresh post-audit rerun evidence.
- Adjusted the rerun to two examples per domain to fit the observed one-hour job timeout while still running CoT, `pot_n1_t8`, and `pot_n16_t8`.
- Resubmitting the fixed implementation; milestone remains `method_runs` until that result is available.

### [2026-06-04 08:42] - method_runs
- Audited the existing PoT reproduction after a prior small-subset run.
- Fixed benchmark-integrity issues before expanding: evaluation labels are hidden from method loaders by default, state updates better match Algorithm 1, model download guards check concrete files, and local proxy scoring is documented explicitly.
- Submitting a rerun of the fixed implementation with the paper's `N=16,T=8` setting and an additional `N=1,T=8` setting before advancing the milestone.
