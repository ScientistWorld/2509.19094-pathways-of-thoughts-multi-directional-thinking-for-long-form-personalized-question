# Paper's Method

## Key Contribution

Pathways of Thoughts is an inference-stage strategy for personalized long-form QA. It requires no task-specific fine-tuning and is meant to work with a frozen backbone LLM.

## Approach

The method models thinking as an MDP. For each pathway, the LLM starts from a textual state containing the current question, user profile, and action definitions. At each step it selects and executes one cognitive action: plan, check personalization, personalize, reason, clarify, summarize, answer, revise, or finalize. The action output is appended to the state. Multiple pathways are generated, important user aspects are extracted from the profile, and a Mixture-of-N prompt combines candidate responses into one final answer.

## Main Claims

The paper claims that this multi-directional inference procedure improves personalized aspect coverage over in-context personalization, CoT personalization, multi-sample best-of/mix baselines, and Tree of Thoughts. It also claims that more pathways improve performance with diminishing returns, and that Mixture-of-N aggregation is stronger than Best-of-N.

## Reproduction Deviation

The paper used Gemini 1.5 Pro for generation and judging. This workspace uses local Qwen2.5-1.5B-Instruct for generation and a deterministic local rubric-overlap evaluator so jobs can run without paid APIs or internet access on compute nodes.
