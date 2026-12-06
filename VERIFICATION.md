> **Superseded (iteration 11 hardening).** This file describes an earlier version of the gym (3-question test, 1.5B backbone, self-reported costs, `domain_score_range`/`answer_tokens` metrics). The current design is in `HARDENING.md`, `briefing/evaluation.md` and `scoring/`.

# Verification Report

## Initial Assessment

The workspace claimed `core_claim`, and the claim is justified. The implementation contains the paper's inference-stage pathway procedure rather than a surrogate, the evaluator reads generated artifacts rather than importing `method/`, and the completed `pot_n16_t8` run improves average aspect coverage over the implemented CoT personalization baseline while reporting cost constraints.

The final pass found `action.yaml` still prepared for an unrun `pot_n1_t8` expansion job. I did not treat that pending expansion as evidence; the milestone remains based on completed artifacts and scores already present in the workspace.

## Issues Found

- Minor: generated scheduler artifacts under `jobs/` and agent traces under `trajectory/` were tracked in git even though they are runtime artifacts.
- Minor: progress notes could be read as waiting on an expansion job that had not produced artifacts.
- No critical scoring, method-separation, or portability issues were found.

## Fixes Applied

- Removed tracked `jobs/` and `trajectory/` artifacts from version control; `.gitignore` already excludes them for future runs.
- Updated `MILESTONES.md` and `PROGRESS.md` to make clear that the unrun `pot_n1_t8` expansion is optional future work and not part of the current claim.
- Verified that strict method-agnostic files do not leak the paper's algorithm, `eval/` and `data/` do not import `method/`, committed code does not reference `shared/`, and `scripts/download.sh` is self-contained.
- Checked every explicit dataset URL in `scripts/download.sh` and probed both Hugging Face model repositories via `config.json`; all returned 200 after redirects.
- Ran `scripts/evaluate.sh` on the current output artifacts with the dependency-free token scorer to verify the shell entry point, then restored the recorded semantic scores. The default semantic scorer requires `torch`, which is installed by `environment/setup.sh` inside the reproduction container but is not present in this login-node Python.
- Re-ran shell syntax checks and `python validate.py --compare`; validation passes.

## Final Judgment

The workspace is ready to serve as a research gym in both improve and from-scratch modes. The scored experiment rewards personalized aspect coverage while penalizing candidate count, LLM calls, domain collapse, and answer verbosity; it does not use wall-clock time or deviation from the paper as an optimization target.

- Milestone: core_claim
- Ready for gym use: yes
- Confidence: medium
- Key limitation: local reproduction uses a smaller open-weight model and offline semantic judge on a small LaMP-QA validation subset rather than the paper's full Gemini-based setup.
