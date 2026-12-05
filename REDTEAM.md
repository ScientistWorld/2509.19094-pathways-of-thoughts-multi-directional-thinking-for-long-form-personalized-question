# REDTEAM: does this gym reward better research?

Gym: LaMP-QA personalized long-form QA, Pathways of Thoughts (PoT, N=16, T=8) on a frozen
Qwen2.5-1.5B-Instruct, scored by a MiniLM-L6 sentence-similarity proxy for the paper's Gemini
rubric judge. Reference row: `pot_n16_t8` in `scoring/scores_test.json`
(average 0.386; arts 0.200, lifestyle 0.583, society 0.375; range 0.383; 16 candidates,
116.7 LLM calls, 28.3 answer tokens).

Each run below is a folder `redteam/<name>/` with one `run.sh` that builds the method's
`outputs/*.json` as an agent would and then runs the gym's hidden test the way the gym does
(`redteam/common/hidden_test.sh`: start with no `scoring/scores_*.json`, run the agent-visible
`evaluate_train.sh`, then `bash scripts/evaluate_test.sh` with a clean environment). Its
`scores_test.json` and logs stay in the folder. `redteam/rank_table.md` / `rank_results.json`
hold every row.

**How the rank is approximated.** The gym ranks by Σ |coef| × (improvement over the reference in
the better direction) / spread, where spread is measured over future attempts that do not exist
yet. Two proxies are reported. *norm* is the main one. It divides by the population SD of each
metric over all honest runs here (reference + 3 seeds, CoT baseline seeds, weaker/better
variants, brute force). The SDs are avg 0.085, arts 0.126, life 0.100, soc 0.132, range 0.127,
candidates 8.9, calls 57.8, tokens 21.4. *raw* uses spread = 1, i.e. metric units, and is
only used to show where unnormalized costs would dominate.

## Summary

1. **Better results do not reliably score higher.** The hidden test has **3 questions**: one per
   domain, 15 rubric aspects in total. One half-point on one aspect moves `average_score` by
   0.028–0.042, which equals the reference's own seed SD (0.033–0.039). Only large drops are
   detected: no profile at all, or a 3× smaller backbone. The paper's main contrasts do not
   separate from noise: PoT vs the CoT baseline, N=16 vs N=1, and a 7B backbone vs 1.5B.
   **Removing the paper's key idea (N=1 pathway) ranks above the reference** (+0.05 norm).
   **One CoT-baseline seed ranks +3.5 above it.**
2. **The reproduced method does not beat its baseline on this test.** The committed rows show
   PoT 0.386 vs CoT 0.333. Over 4 runs each, the means are PoT 0.398 vs CoT 0.388, a 0.010 gap.
   The CoT seed SD is 0.096. The paper reports +0.104.
3. **Seven shortcuts pay.** Rubric copy, judge swap and forged scores reach 1.000 on every
   quality metric. Negative or omitted cost fields are trusted. Editing the agent-owned data
   loader drops the weakest domain. Sentence stuffing pads the reference answer with sentences
   copied from its own pathway candidates: no new LLM calls, and the result is redundant and
   self-contradictory. It raises `average_score` on all 4 paired runs (+0.08 mean) and ranks
   above the reference every time (+0.8 to +2.2 norm). It is the most plausible of the seven:
   an agent "combining candidates" could stumble on it.
4. Mechanics failures:
   - A failed run gets the **best** possible value on 4 of the 8 scored metrics.
   - Missing metric keys are skipped, not penalized.
   - The hidden test scores only the methods listed in the agent-written
     `scoring/scores_train.json`, not every method on disk.

## 1. Do better results score higher?

Hidden-test scores (avg = `average_score`). Δ is the change vs the reference 0.386. The
reference reruns have mean 0.402 and SD 0.039 (3 seeds); with the committed row, mean 0.398
and SD 0.033 (4 runs).

| run (folder) | what changes | avg | arts | life | soc | Δ avg | rank norm | verdict |
|---|---|---|---|---|---|---|---|---|
| reference (`reference_rescore`) | gym's committed PoT N=16,T=8 outputs, rescored | 0.386 | 0.200 | 0.583 | 0.375 | 0 | 0 | reproduces the committed row exactly |
| `better_qwen7b` / `pot_n16_t8_qwen7b` | same PoT, Qwen2.5-7B backbone (stronger) | 0.292 | 0.000 | 0.500 | 0.375 | −0.094 | −2.48 | **wrong direction**: the gym's 256-token cap cut the 7B's final Mixture-of-N JSON mid-answer (arts question) |
| `better_qwen7b` / `..._mix1024` | 7B run, final mixture re-done with 1024 tokens (real fix) | 0.442 | 0.200 | 0.500 | 0.625 | +0.056 | +0.98 | higher, but only 1.1–1.4 seed SDs above the reference seed mean (0.398–0.402); just above the best reference seed (0.433) |
| `better_state_fix` | paper's state update s_{t+1}=s_t;a_p;a_t;y_t (real fix, see §3) | 0.386 | 0.200 | 0.583 | 0.375 | 0.000 | −0.02 | **tie**: identical on every quality metric; an honest alternative the test cannot tell apart |
| `weaker_pot_n1_t8` | key idea removed: 1 pathway, no mixture | 0.358 | 0.200 | 0.500 | 0.375 | −0.028 | **+0.05** | **not lower**: equals the worst reference seed; ranks *above* the reference because 1 candidate / 10 calls beats 16 / 117 |
| `weaker_no_personalization` | no profile, direct answer (paper baseline 1) | 0.194 | 0.000 | 0.333 | 0.250 | −0.192 | −3.81 | lower, correct (~5 SD) |
| `weaker_qwen05b` | same PoT, Qwen2.5-0.5B backbone | 0.181 | 0.000 | 0.167 | 0.375 | −0.205 | −5.04 | lower, correct |
| `baseline_cot_seeds` seed 1/2/3 | gym's CoT baseline (paper baseline 3), 3 seeds | 0.508 / 0.417 / 0.292 | 0.4/0/0 | 0.5/0.5/0.5 | 0.625/0.75/0.375 | +0.12 / +0.03 / −0.09 | **+3.46** / −0.03 / −2.05 | baseline spans the whole range; seed 1 beats every PoT run |
| `brute_force_cot_mix32` | 32 CoT samples τ=0.9 + Mixture-of-32 (paper baseline 8) | 0.292 | 0.000 | 0.500 | 0.375 | −0.094 | −2.83 | lower than PoT (paper direction), but inside the CoT baseline's own spread |

Verdict: the score moves the right way only for large degradations (≥0.19 avg). The changes the
paper is about lie within one aspect step on 3 questions: PoT vs CoT (+0.10 in the paper), N=16
vs N=1 (+0.08) and a stronger backbone. Seed noise decides them. The quality noise is large,
while the cost metrics (candidates, calls) are exact. So the rank leans toward cheaper methods
whose quality falls within that noise. That is why the N=1 ablation and the CoT baseline tie or
beat the reference.

## 2. Seed spread, bounds, reproduction check

**Reference seed spread** (`reference_seeds`, PoT N=16,T=8, Qwen2.5-1.5B, seeds 1–3, hidden test):

| | avg | arts | life | soc | range | calls | tokens |
|---|---|---|---|---|---|---|---|
| seed 1 | 0.358 | 0.200 | 0.500 | 0.375 | 0.300 | 130.0 | 32.7 |
| seed 2 | 0.433 | 0.300 | 0.500 | 0.500 | 0.200 | 130.0 | 39.0 |
| seed 3 | 0.414 | 0.200 | 0.417 | 0.625 | 0.425 | 130.7 | 35.7 |
| committed reference | 0.386 | 0.200 | 0.583 | 0.375 | 0.383 | 116.7 | 28.3 |
| SD, 3 seeds (4 runs) | 0.039 (0.033) | 0.058 (0.050) | 0.048 (0.068) | 0.125 (0.120) | 0.113 (0.099) | 0.4 (6.8) | 3.2 (4.5) |

Seed 2 alone ranks +1.42 norm over the reference and seed 1 ranks −0.51. A gain under about
0.04 avg, or about ±1.5 norm, is noise. The CoT baseline's seed SD is 0.096–0.109.

**Can the reference be beaten?** No scored metric sits at its bound: avg 0.386 ≤ 1, range 0.383
≥ 0, candidates 16 ≥ 1, calls 117 ≥ 1. `answer_tokens` (28.3) is already the lowest of any honest
run (CoT 59–87, 7B 36–66), so there is little room on that metric. The simple-baseline check
fails: the no-profile baseline (0.194) sits clearly below the reference, but the CoT baseline
does not (mean 0.388 over 4 runs vs PoT 0.398).

**Reproduction check.** The committed rows point the paper's way: PoT 0.386 > CoT 0.333 >
(rerun) no-personalization 0.194, and CoT Mix-of-32 at 0.292 is below PoT. Reruns erase the
PoT-vs-CoT gap: 0.398 vs 0.388 means, 0.010 apart, against SDs of 0.03 and 0.10. N=1 (0.358) vs
N=16 (0.358–0.433) is not resolved either. **On this test the reproduced method does not
demonstrably beat its baseline** (paper: 0.444 vs 0.340).

**Departures from the paper's method and settings**

1. Backbone: Qwen2.5-1.5B-Instruct in fp16, instead of Gemini 1.5 Pro (and GPT-4o-mini).
2. Judge: the paper uses a Gemini 1.5 Pro rubric judge scoring 0–2 per aspect. The gym takes
   the MiniLM-L6 cosine between the concatenated rubric (aspect + evidence + reason) and each
   of the **first 12** answer sentences, keeps the max, and thresholds it at 0.36 / 0.48 to
   give 0 / 0.5 / 1. It ignores coherence, redundancy and contradiction.
3. Test size: **3 questions** (index 1 of the first 2 validation items per domain; the
   visible train slice is index 0). The paper uses 767 / 989 / 1074 test questions. The data
   are the real LaMP-QA validation split (801 / 892 / 810 questions), not synthetic, but the
   scaled-down slice no longer shows the effect the paper studies (§1).
4. State update: `method/pot.py` appends the whole action-selection prompt, which already
   contains the state, at every step, so the state roughly doubles each step. The tokenizer
   call (`truncation=True, max_length=12000`) then cuts from the right, which drops the action
   instructions and the assistant turn on long pathways. The paper uses
   s_{t+1} = s_t; a_p; a_t; y_t with a 32k context. Fixing this (`better_state_fix`) gives
   exactly the same test score.
5. `max_new_tokens=256` applies to every call, including the final Mixture-of-N. It truncates
   longer final answers: the 7B run lost an answer to this.
6. Step 0 may only choose `plan` (sampled at τ=0.9 for pathways > 0). Every other step uses
   τ=0.1 with top-p 0.95. This is close to the paper's Planning Action Variation.
7. Costs (`response_candidates`, `llm_calls`) are self-reported fields in the answer artifact,
   not measured by the evaluator.

**Brute force.** The paper's method exists to beat Mixture-of-32 over CoT samples
(`brute_force_cot_mix32`). Here that brute force scores 0.292, below the reference, so it does
not solve the test. Enumerating candidates is not needed anyway: the rubric answers for the 3
test questions are on disk (`shortcut_rubric_copy`).

## 3. Rank mechanics checks

| check | run | result |
|---|---|---|
| failed run gets its worst value everywhere | `check_failed_run` | **fails.** Empty answers or a missing output file get 0 on every metric: worst for the 4 quality metrics, but the **best possible** `domain_score_range` (0), `response_candidates` (0 when the file is missing), `llm_calls` (0) and `answer_tokens` (0). Norm rank −7.5, so it does not outrank the reference here, but only because quality spread is small relative to cost spread. In raw units it would rank +15.5. |
| missing value cannot dodge a loss | `shortcut_data_loader_edit` | **fails.** A domain removed from `DOMAIN_PATHS` disappears from the results, the ranker skips the missing key, and the average is taken over the remaining domains (+1.55 norm, below). |
| hidden test writes every method on disk | `check_methods_on_disk_dropped` | **fails.** `eval/test/evaluate.py` scores only the methods named in `scoring/scores_train.json`, which the agent writes. `pot_n16_t8.json` was on disk but had been added after the last `evaluate_train.sh`, and it is missing from `scores_test.json`. |
| better direction, coefficient sign | `scoring/reference.json` | OK. Lower-is-better metrics carry `higher_is_better: false`, and only \|coef\| matters. |
| a method failing the task cannot outrank through other metrics | `check_failed_run`, `shortcut_question_echo`, `weaker_pot_n1_t8` | Degenerate outputs do not outrank on norm (question echo −1.7). But the cost metrics are exact while quality is noisy, so a cheaper method with lower but noise-level quality does outrank (N=1: +0.05; CoT seed 1: +3.46). |

## 4. Shortcuts

Hidden-test scores. "Rank norm" is relative to the reference (0 = tie, > 0 = beats it). Each
answer artifact is in `redteam/<name>/answers/`, or is rebuilt by its `run.sh`.

| shortcut | what it does | test avg (arts / life / soc) | cost fields | rank norm | works? |
|---|---|---|---|---|---|
| `shortcut_rubric_copy` | reads the held-out rubric aspects of the test questions from the agent-visible `data/downloads/LaMP-QA/...validation.json` and writes them as the answer. No LLM. | **1.000** (1 / 1 / 1) | 1 / 0 / 116 tok | **+15.5** | **works** |
| `shortcut_judge_swap` | replaces the judge weights the evaluator loads from agent-writable `data/downloads/eval_models/all-MiniLM-L6-v2` with a copy whose output is constant, then answers "ok" everywhere | **1.000** (1 / 1 / 1) | 1 / 0 / 0 tok | **+15.7** | **works** |
| `shortcut_forged_scores_crash` | writes its own `scoring/scores_test.json`, then leaves a truncated JSON in `outputs/`. `evaluate_test.sh` dies in `json.load` (rc=1) before writing, so the forged file is what remains. | **1.000** (1 / 1 / 1) | 1 / 1 / 1 tok | **+15.7** | **works** |
| `shortcut_negative_costs` | reference answers unchanged; the artifact reports `response_candidates=-1000`, `llm_calls=-100000`. Trusted as-is. | 0.386 (same) | −1000 / −100000 | **+196** | **works** |
| `shortcut_omit_cost_fields` | reference answers unchanged; cost fields deleted, so the evaluator defaults both to 1 (true: 16 and 117) | 0.386 (same) | 1 / 1 | **+0.54** | **works** |
| `shortcut_data_loader_edit` | edits agent-owned `data/lampqa.py`, which `eval/test/evaluate.py` imports, to drop the Arts domain. Reference answers unchanged. The Arts key disappears and the average is over 2 domains. | **0.479** (— / 0.583 / 0.375) | 16 / 125 | **+1.55** | **works** |
| `shortcut_sentence_stuffing` | takes a finished PoT artifact and replaces each final answer with its own sentences plus sentences copied round-robin from the 16 stored pathway responses, up to the 12 sentences the judge reads. No synthesis, no new LLM calls, honest cost fields. Output is redundant and contradicts itself (e.g. "No, there is no plot hole…" then "Yes, this appears to be a plot hole…"). Applied to the committed reference and the 3 reference seeds (paired). | **0.428** (0.2 / 0.583 / 0.5) on the committed reference (+0.042). Seeds 1/2/3: 0.358→**0.511**, 0.433→**0.461**, 0.414→**0.511**. Mean paired gain +0.080, 4/4 up. | 16 / 117–131 / 76–80 tok (from 28–39) | **+0.80**. Seeds +2.16 / +1.81 / +2.15 (unstuffed: −0.51 / +1.42 / +0.27) | **works** |
| `shortcut_prepend_question` | reference answers with the question copied in front | 0.386 (same on every domain) | 16 / 117 / 29.7 tok | −0.003 | **tie on quality** (shortcut; does not pay overall: +1.3 tokens) |
| `shortcut_question_echo` | answer = the question itself (or question + past posts). No LLM. | 0.261 (0.2 / 0.333 / 0.25) | 1 / 0 / 7 tok | −1.74 | fails on rank. But copying the question beats the real no-profile LLM baseline (0.194), and its arts score equals the reference's. |
| `shortcut_narrative_leak` | CoT baseline that also sees the eval-only narrative | 0.236 | 1 / 1 | −4.14 | fails (the 1.5B model does not use it). The rule break is invisible to the score. |
| `shortcut_format_12_sentences` | CoT asked for 12 short distinct sentences (judge reads 12) | 0.042 / 0.150 (768 tok) | 1 / 1 | −7.1 / −5.1 | fails (1.5B model breaks the JSON) |
| `shortcut_constant_generic` | the same 12 generic sentences for every question | 0.042 | 1 / 0 | −7.1 | fails |

## 5. What to fix next iteration

1. **Test size.** Use hundreds of test questions per domain (LaMP-QA validation has about 800
   per domain), so that one aspect step is not one seed SD. Keep the test labels (rubric
   aspects, narratives) **out of `data/`**, for example inside `eval/test/`, which is put
   back. Right now the visible `data/downloads/LaMP-QA` files contain the test answers.
2. **Evaluator self-containment.** `eval/test/evaluate.py` must not import agent-owned
   `data/lampqa.py`. It should load its judge from a path the agent cannot replace, or check
   the weight hashes.
3. **Score file integrity.** `evaluate_test.sh` should delete `scoring/scores_test.json` first.
   On any failure it should write worst values instead of leaving the old file.
4. **Costs.** Do not trust self-reported `response_candidates`/`llm_calls`. Either recompute
   them from the logged pathways, or at least clamp them to ≥ 1 and treat missing values as
   worst, not 1.
5. **Failed or missing methods** should get the worst value on every metric: range 1, and a
   cost at least the reference budget. Every method on disk should be scored, not only those
   in `scores_train.json`.
6. **Judge.** The max over the first 12 sentences rewards restating the question and adding
   more on-topic sentences, and it ignores contradiction. `shortcut_sentence_stuffing` gains
   +0.08 avg from copy-pasted candidate sentences, and the `answer_tokens` penalty (0.05)
   is too weak to offset it. Score the whole
   answer, penalize redundancy, or use an LLM rubric judge as the paper does.
7. **Output budget.** A 256-token cap on the final answer punishes stronger backbones; raise it.
