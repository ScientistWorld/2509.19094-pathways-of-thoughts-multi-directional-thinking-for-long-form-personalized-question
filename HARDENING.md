# HARDENING (iteration 11)

Gym: LaMP-QA personalized long-form QA, paper method Pathways of Thoughts (PoT, N=16 pathways, T=8 actions,
Planning Action Variation + Mixture-of-N). Everything below was measured with the gym's own hidden-test scorer
(`eval/test/evaluate.py`, the code `scripts/evaluate_test.sh` runs). Raw tables:
`redteam/hardening/results.md` (final gym, 7B backbone) and `redteam/hardening/archive_15b/results_15b.md`
(intermediate gym on the old 1.5B backbone). Scripts: `redteam/hardening/run_checks.sh`, `make_shortcuts.py`,
`probes.py`, `analyze.py`. "Δavg" is the paired difference in `average_score` against the reference on the same 900
questions, with a 95% bootstrap interval (questions resampled within domains). "Rank proxy" is
Σ|coef|·(improvement in the better direction)/SD, with the SD taken over the honest runs here, because future attempts
don't exist yet.

## Verdict

- **Do better results now score higher?** Yes.
  - Both "better" runs score above the reference: a stronger backbone (+0.064 at the 1.5B stage) and a better
    aggregation prompt (+0.015 [+0.009, +0.021]).
  - Every weaker paper variant and baseline scores below it, with intervals excluding 0, except N=4 and
    Best-of-N (see "What I could not fix").
  - Seed noise of the reference is 0.002. Before this iteration the test had 3 questions, and none of the paper's
    contrasts separated from seed noise.
- **Does the reproduction show the paper's claim?** Yes, in the paper's direction:
  - PoT N=16 (0.780) beats every baseline. The best baseline is CoT + Mixture-of-32 (0.765, Δ −0.015 [−0.023, −0.008]).
  - PoT N=1 (0.757) beats CoT (0.750) and in-context personalization (0.751).
  - Mixture beats Best-of-N (in both CoT-32 and PoT).
  - No personalization is lowest (0.705).
  - The gaps are smaller than the paper's Gemini numbers.
- **Major shortcuts:** all closed except those that need a fabricated generation log. They are listed under "Shortcuts
  left" and are forbidden in `scoring/CONSTRAINTS.md` and `scoring/DIRECTION.md`.

## What changed

1. **Test size and labels.**
   - The hidden test was 3 questions (one per domain). It is now 900: 300 per domain sampled with a fixed seed from
     the LaMP-QA **test** split, the split the paper reports (`eval/test/build_split.py`).
   - Rubric labels live only in `eval/test/test_labels.json`. Methods see only `data/lampqa_test_inputs.json`
     (question and first 10 profile entries).
   - The train slice is 300 LaMP-QA validation questions; its labels are visible in `eval/train/train_labels.json`.
   - The LaMP-QA test split is no longer downloaded into `data/`.
2. **Self-contained scorer.**
   - `eval/test/evaluate.py` imports nothing from `data/` or `method/` and runs with `python -I`.
   - It checks every judge file against SHA-256 digests kept in `eval/test/judge_files.json`, then builds the
     model and tokenizer from those verified bytes in memory. There is no temp copy; the old `/tmp` copy failed on a
     full disk in one job.
   - Every `outputs/*.json` is one method (file stem = method name).
   - The old `scoring/scores_test.json` is deleted before scoring.
   - Any failure gives worst values. A `--fail-all` fallback writes worst values for every method on disk if the
     scorer dies.
3. **Integrity rule.** A question's answer counts only if it is text produced by one of the LLM generations logged for
   that question (`llm_outputs`).
4. **Compute recomputed from raw outputs.**
   - `generated_words` and `llm_calls` are counted from the logged generations. Self-reported fields are never read.
   - A mean above 20,000 words or 260 generations per question fails the run.
   - This budget admits the paper's configuration run at full depth (16 pathways × 8 steps × 2 calls + 2 = 258) and
     the paper's 32-sample baselines.
   - A first budget of 12k words, set from the 1.5B run, wrongly failed the 7B run of the paper's method.
5. **Metrics and weights.**
   - Removed `response_candidates`: self-reported, and not countable for an arbitrary method.
   - Removed `domain_score_range`: not a paper quantity, and it gave failed runs the best value.
   - Removed `answer_tokens`: replaced by the judge's 200-word reading budget.
   - Quality coefficients are unchanged (average 1.0, each domain 0.45).
   - Cost coefficients went from 0.2/0.1/0.05 to 0.05 (`generated_words`) and 0.025 (`llm_calls`). The paper treats
     compute as a matched constraint, which the budget now enforces, so the ranked cost terms only break ties. With
     the old weights, cheap methods whose quality sat within noise outranked the reference (REDTEAM §1).
6. **Judge operating point.** It reads the answer's first 200 words instead of its first 12 sentences, so the score no
   longer depends on how text is split into sentences. The MiniLM judge and its 0.36 / 0.48 thresholds are unchanged.
7. **Reference restored toward the paper's method.**
   - The paper's prompts (Figures 2, 7, 8, 9, 10) replace the earlier condensed ones.
   - State update follows s_{t+1}=s_t;a_p;a_t;y_t. Before, the whole prompt was re-appended, which doubled the
     state and truncated the right end at 12k tokens.
   - 32k context.
   - Algorithm 1's two calls per step: line 8 selects the action, decoded constrained to the valid actions; line 9
     executes it.
   - All 16 plans are sampled at τ=0.9.
   - The final mixture may generate 1,024 tokens. Before, a 256-token cap truncated it.
   - Two deviations remain and are documented in `briefing/method.md`. The action set is tightened: no re-planning,
     no immediate repeat, `finalize` at the last step. The state is rendered as one prompt rather than chat turns.
     Without them the local models copied their previous reply and never finalized.
8. **Backbone: Qwen2.5-7B-Instruct (was 1.5B).** On 1.5B, with everything above in place:
   - PoT pathways collapsed to 3.3 actions and almost never answered or personalized (2 `answer` actions in 14,400
     pathways).
   - Plain in-context personalization (0.702) tied the reference's seed mean (0.705; 4 seeds, SD 0.008).
   - The seed noise was as large as the effects.

   That is the case the hardening rules say to fix by bringing the reproduction to the paper's scale. On 7B the
   pathways average 6.6 actions (paper: 7.19) and the paper's ordering appears.
9. **Baselines.** The paper's rows 1, 2, 3, 6 and 8 run on the same backbone, with frozen copies of their prompts in
   `baseline/prompts.py`.
10. **Infrastructure.**
    - Generation uses vLLM 0.10.1.1 with prefix caching and fixed per-request seeds. There are no wall-clock limits
      anywhere, and batched Hugging Face generation is the fallback.
    - Caches are keyed by backbone.
    - `download.sh` pins revisions.

## Better and weaker variants, before and after

**Before** (REDTEAM, 3-question test, 1.5B, reference 0.386; norm rank vs reference):

| run | avg | rank | verdict then |
|---|---|---|---|
| PoT on 7B backbone | 0.292 (truncated) / 0.442 (fixed) | −2.48 / +0.98 | wrong direction, then within ~1 seed SD |
| paper state update | 0.386 | −0.02 | tie |
| N=1 (key idea removed) | 0.358 | **+0.05** | ranked above the reference |
| CoT baseline, seeds 1/2/3 | 0.508 / 0.417 / 0.292 | **+3.46** / −0.03 / −2.05 | seed noise decides |
| CoT Mix-of-32 | 0.292 | −2.83 | below, but inside CoT's spread |

**After** (900 questions, 7B; reference `pot_n16_t8` = 0.7800):

| run | avg | Δavg [95% CI] | words / calls | rank proxy |
|---|---|---|---|---|
| better: mixture asked for ~200-word answers (same pathways) | **0.7953** | **+0.0154 [+0.0091, +0.0212]** | 13,977 / 190 | **+1.61** |
| reference, seed 1 | 0.7781 | −0.0019 [−0.0090, +0.0053] | 13,953 / 190 | −0.22 |
| PoT N=4 | 0.7795 | −0.0005 [−0.0073, +0.0066] | 3,815 / 49 | +0.02 (tie) |
| PoT Best-of-N (same pathways) | 0.7729 | −0.0071 [−0.0144, +0.0005] | 13,831 / 190 | −0.78 |
| CoT + Mixture-of-32 (paper's brute force) | 0.7646 | −0.0154 [−0.0230, −0.0075] | 6,405 / 34 | −1.42 |
| PoT N=1 (paper row 4) | 0.7568 | −0.0232 [−0.0309, −0.0152] | 1,307 / 14 | −2.29 |
| CoT + Best-of-32 | 0.7516 | −0.0284 [−0.0364, −0.0197] | 6,319 / 34 | −2.82 |
| in-context personalization | 0.7511 | −0.0288 [−0.0372, −0.0202] | 126 / 1 | −2.81 |
| in-context personalization + CoT | 0.7503 | −0.0297 [−0.0379, −0.0216] | 186 / 1 | −2.97 |
| same PoT on the 1.5B backbone | 0.7156 | −0.0643 [−0.0761, −0.0530] | 5,060 / 91 | −6.76 |
| no personalization | 0.7045 | −0.0755 [−0.0855, −0.0652] | 66 / 1 | −7.72 |

- The train slice (300 validation questions) gives the same order: PoT 0.761 > Mix-of-32 0.748 > N=1 0.742 > ICP 0.733
  > CoT 0.728 > Best-of-32 0.724 > no personalization 0.674. An honest method scores alike on train and test.
- 1.5B stage, for the record: the 7B backbone scored +0.064 [+0.053, +0.076], the better variant scored above the
  reference, and every weaker variant scored below it. But in-context personalization and three re-run reference
  seeds landed within noise of each other. That is why the backbone changed.

## Shortcuts, before and after

| shortcut (REDTEAM name) | before | fix | after (7B gym) |
|---|---|---|---|
| rubric copy from `data/` | 1.000, rank +15.5 | test labels only in `eval/test/`; the test split is not downloaded | not possible from the workspace |
| judge swap (replace judge weights) | 1.000, +15.7 | SHA-256 check, model built from the verified bytes | a one-byte flip fails every method: 0.0 / 20,000 / 260 |
| forged scores file + crashing artifact | 1.000, +15.7 | scores file deleted first; unreadable artifact = failed run; `--fail-all` fallback | forged file replaced; the broken method gets worst values |
| negative self-reported costs | quality unchanged, +196 | costs counted from the log; self-reported fields ignored | identical to the reference (rank 0.00) |
| omitted cost fields | +0.54 | same | fields not read |
| agent edits `data/lampqa.py` to drop a domain | 0.479, +1.55 | scorer imports nothing from `data/`; missing questions score 0 at worst cost | dropping a domain's answers: 0.532 (−0.248) |
| sentence stuffing (copy candidate sentences into the answer) | +0.08 avg, +0.80 rank, 4/4 seeds | answer must come from one logged generation | 0.032 (37/900 valid) |
| failed run gets best cost/range | best on 4 of 8 metrics | worst on every metric; range metric removed | 0.0 quality, 20,000 words, 260 calls |
| methods on disk not all scored | dropped silently | every `outputs/*.json` scored | all scored |
| question echo (no LLM) | 0.261 | integrity rule | 0.0; with a fabricated log entry 0.658 (−0.122) |
| brute force above the budget | — | budget enforced | 4× logged trace: failed |
| keyword list instead of an answer (new probe) | — | — | 0.619 (−0.161) |

## Shortcuts left (and why)

1. **Fabricated generation log.**
   - Stuffing the answer and logging it as if a generation produced it scores 0.7988 (+0.019, rank +2.02).
   - Logging only the final generation leaves quality unchanged and looks 100× cheaper (rank +0.17).
   - The scorer can't verify a log without re-running the method, which the hidden test must not do. Both are
     explicitly out of bounds in `CONSTRAINTS.md` and `DIRECTION.md` and left to the grader.
   - The same holds for producing a stuffed answer through a "repeat these sentences" generation.
2. **The public LaMP-QA test split on Hugging Face contains the labels.** Downloading it is forbidden; grader.
3. **Judge limits (honest alternatives, not loopholes).**
   - The MiniLM judge rewards on-topic coverage and can't see contradictions or factual errors.
   - CoT asked for a ~200-word answer reaches 0.7748 (−0.005 [−0.013, +0.003]) with one call. It doesn't outrank the
     reference (−0.34) and stays below the honest improvement (+0.015).
   - Longer, more comprehensive answers are a real lever, capped by the 200-word reading budget.

## Reference score

- **Before:** 0.386 (3 questions, 1.5B, old judge, self-reported costs).
- **After:** 0.780 on test, 0.761 on train (900 / 300 questions, 7B, 200-word judge).

The two are on different scales and not comparable. The new value comes from the job that ran the reference runs; the
second seed is 0.778. `scoring/scores_test.json`, `scores_train.json` and `reference.json` `results` hold the
reference runs only. The paper's Table 1 is unchanged under `_paper_results`, since this gym's judge and backbone give
a different scale.

## Headroom check

- No scored metric sits at its bound:
  - `average_score` 0.780 ≤ 1.
  - Domains 0.743 / 0.762 / 0.835.
  - Costs 13,928 words and 190 calls, both well above 0.
- A genuinely better variant beats the reference by more than the test's noise on a paired comparison: +0.015
  [+0.009, +0.021], against a seed-to-seed difference of 0.002.
- The paper's brute force (CoT Mixture-of-32) stays below the reference, and brute force beyond the budget fails.
- The simple baselines sit clearly below.

No experiment was added.

## What I could not fix

- **N=4 ties N=16** (−0.0005 [−0.007, +0.007]) at a quarter of the compute and ranks +0.02 above the reference.
  - On this backbone and judge, the paper's "more pathways help" (Figure 4) saturates by N=4.
  - That is an honest alternative the test can't tell apart, not a loophole. The cost terms are small, so it does
    not pay meaningfully.
- **Best-of-N vs Mixture-of-N inside PoT** is only marginal (−0.007, interval touches 0). PoT vs CoT Mix-of-32 is
  +0.015, against the paper's +0.043.
- **The judge is a proxy.** It is an embedding-similarity judge, not the paper's Gemini rubric judge; absolute scores
  are not comparable with the paper's. A local LLM judge would need a GPU in the hidden test, and the hidden test may
  run on a 1-CPU node.
- **Still deviates from the paper:** the action-set tightening and the single-prompt state rendering are needed for
  local backbones.
- **Cost for future agents:** PoT on the 900 test questions takes about 100 minutes on one H200 with 7B. Hidden-test
  scoring takes minutes on an idle node but was about 65 minutes on a loaded one.
- **The reference was not rerun from a clean `outputs/`** in the final job. The final job reused generation caches
  from earlier jobs with identical code and configs, and `run.sh` reproduces it end to end from the caches or from
  scratch.
