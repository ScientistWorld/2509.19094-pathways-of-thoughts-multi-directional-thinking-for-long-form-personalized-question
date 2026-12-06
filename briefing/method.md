# Paper's Method

## Key Contribution

Pathways of Thoughts (PoT) is an inference-stage strategy for personalized long-form QA. It needs no fine-tuning and works with a frozen backbone LLM.

## Approach (as implemented in `method/pot.py`, prompts in `method/prompts.py`)

- Thinking is an MDP in which the same LLM is the agent (chooses the next cognitive action) and the environment (executes it). Actions: answer, checkPersonalization, personalize, plan, reason, clarify, summarize, revise, finalize (paper Figure 2 definitions).
- The state is a growing text: s_0 is the Figure 2 prompt (instructions, action definitions, profile, question); s_{t+1} = s_t ; a_p ; a_t ; y_t, i.e. each step appends the valid actions and the model's JSON reply (chosen action + its output); the prompt at each step is the state followed by the Figure 7 action-selection instructions. Step 0 may only plan; revise is valid only after an answer (paper). A pathway stops when it finalizes; T = 8 steps.
- Multi-directional thinking (Planning Action Variation): N = 16 pathways whose planning step is sampled at tau = 0.9; every other step uses nucleus sampling at tau = 0.1. Context length 32k.
- Aggregation: important aspects of the user are extracted from the profile (Figure 8) and the N pathway responses are combined with Mixture-of-N (Figure 10). Best-of-N (Figure 9) is the ablation.
- Everything is batched step-synchronously over pathways and questions with fixed per-request seeds (vLLM with prefix caching; Hugging Face generate as fallback).

## Main Claims

PoT covers more personalized aspects than in-context personalization, CoT personalization and multi-sample Best-of-32 / Mixture-of-32 baselines at comparable compute (Table 1: 0.444 vs 0.401 for the best baseline with Gemini 1.5 Pro). More pathways help with diminishing returns; Mixture-of-N beats Best-of-N; a single pathway (N = 1) already beats CoT.

## Reproduction Deviations

- Backbone: Qwen2.5-7B-Instruct (bf16) instead of Gemini 1.5 Pro / GPT-4o-mini. (An earlier version of this gym used Qwen2.5-1.5B-Instruct; with it PoT pathways collapsed to ~3 actions that almost never answered or personalized, and PoT barely beat plain in-context personalization. With 7B the pathways average 6.6 actions, close to the paper's 7.19.)
- Judge: offline all-MiniLM-L6-v2 sentence-similarity rubric judge (0/0.5/1 per aspect, first 200 answer words) instead of the Gemini rubric judge.
- Test set: 900 questions sampled from the LaMP-QA test split (300 per domain) instead of all 2,830.
- Generation limits: 512 new tokens per thinking step and for aspect extraction, 1,024 for the final aggregation.
- Action set per step, for local backbones: plan is not offered again after step 0, the action taken at the previous step is not offered again (reason excepted), and the last step (t = T-1) offers only finalize, so every pathway contributes a response. Without this the 1.5B model (earlier backbone) repeated one action for all 8 steps and no pathway finalized.
- Each step makes the two calls of Algorithm 1 (line 8: select a_t, decoded constrained to the valid actions; line 9: execute a_t with its Figure 2 definition and output format) instead of one free-form reply, and earlier steps are rendered inside one prompt rather than as chat turns. With chat turns or one free-form reply the 1.5B model copied its previous reply verbatim and chose actions outside the valid set.
