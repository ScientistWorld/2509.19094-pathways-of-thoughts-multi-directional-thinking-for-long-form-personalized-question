"""Pathways of Thoughts reproduction.

The implementation preserves the paper's computation: multiple MDP-style
thinking pathways, LLM action selection/execution, state concatenation,
important-aspect extraction, and Mixture-of-N response aggregation.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from data.lampqa import load_examples, profile_to_text
from data.local_llm import LocalLLM, extract_json
from method.prompts import action_selection_prompt, important_aspects_prompt, initial_state, mixture_prompt


ALL_ACTIONS = [
    "answer",
    "checkPersonalization",
    "personalize",
    "plan",
    "reason",
    "clarify",
    "summarize",
    "revise",
    "finalize",
]


def valid_actions(step: int, answered: bool, personalized: bool) -> list[str]:
    if step == 0:
        return ["plan"]
    if answered:
        return ["finalize", "revise", "summarize", "reason"]
    if not personalized:
        if step == 1:
            return ["personalize", "checkPersonalization", "clarify"]
        return ["personalize", "reason", "summarize"]
    actions = [a for a in ALL_ACTIONS if a not in {"plan", "revise"}]
    return actions


def normalize_action(raw: object, actions: list[str]) -> tuple[str, dict]:
    if not isinstance(raw, dict):
        return actions[0], {}
    action = str(raw.get("action", "")).strip()
    aliases = {"planning": "plan", "personalizing": "personalize", "reasoning": "reason", "finalizing": "finalize"}
    action = aliases.get(action, action)
    if action not in actions:
        action = actions[0]
    output = raw.get("actionOutput", {})
    if isinstance(output, str):
        if action in {"answer", "finalize", "revise"}:
            output = {"personalizedAnswer": output}
        else:
            output = {"text": output}
    return action, output if isinstance(output, dict) else {}


def response_from_output(action: str, output: dict, fallback_text: str) -> str:
    for key in ("personalizedAnswer", "revised", "answer", "finalized_answer"):
        if isinstance(output.get(key), str) and output[key].strip():
            return output[key].strip()
    if action == "finalize":
        return fallback_text.strip()
    return ""


def run_pathway(llm: LocalLLM, question: str, profile_text: str, max_steps: int, path_index: int) -> dict:
    state = initial_state(question, profile_text)
    answered = False
    personalized = False
    last_answer = ""
    steps = []
    for step in range(max_steps):
        actions = valid_actions(step, answered, personalized)
        prompt = action_selection_prompt(state, actions)
        temperature = 0.9 if step == 0 and path_index > 0 else 0.1
        raw_text = llm.generate(prompt, temperature=temperature)
        parsed = extract_json(raw_text)
        action, output = normalize_action(parsed, actions)
        if action == "personalize" and output:
            personalized = True
        if action == "checkPersonalization" and output.get("needsPersonalization") is False:
            personalized = True
        candidate = response_from_output(action, output, raw_text)
        if candidate:
            last_answer = candidate
            answered = True
        steps.append({"step": step, "action": action, "raw": raw_text, "output": output})
        state += f"\n\nAction selection and execution at step {step}:\n{raw_text}\n"
        if action == "finalize":
            break
    if not last_answer:
        answer_prompt = action_selection_prompt(state, ["answer", "finalize"])
        raw_text = llm.generate(answer_prompt, temperature=0.1)
        parsed = extract_json(raw_text)
        action, output = normalize_action(parsed, ["answer", "finalize"])
        last_answer = response_from_output(action, output, raw_text) or raw_text
        steps.append({"step": len(steps), "action": action, "raw": raw_text, "output": output})
    return {"response": last_answer, "steps": steps}


def run(args: argparse.Namespace) -> None:
    examples = load_examples(args.dataset_root, args.split, args.per_domain, args.profile_items)
    llm = LocalLLM(args.model_dir, max_new_tokens=args.max_new_tokens)
    output: dict[str, list[dict]] = {}
    for ex in examples:
        profile_text = profile_to_text(ex["profile"])
        pathways = [run_pathway(llm, ex["question"], profile_text, args.max_steps, i) for i in range(args.pathways)]
        aspect_raw = llm.generate(important_aspects_prompt(profile_text), temperature=0.1, max_new_tokens=args.max_new_tokens)
        responses = [p["response"] for p in pathways]
        mixed_raw = llm.generate(mixture_prompt(ex["question"], aspect_raw, responses), temperature=0.1, max_new_tokens=args.max_new_tokens)
        mixed = extract_json(mixed_raw)
        final = mixed.get("personalizedAnswer") if isinstance(mixed, dict) else None
        if isinstance(mixed, dict) and isinstance(mixed.get("importantAspects"), str) and final:
            final = f"Important aspects considered: {mixed['importantAspects']}\n\n{final}"
        output[ex["id"]] = [{
            "output": final or mixed_raw,
            "domain": ex["domain"],
            "method": args.method_name,
            "pathways": pathways,
            "important_aspects": aspect_raw,
            "response_candidates": args.pathways,
            "llm_calls": sum(len(p["steps"]) for p in pathways) + 2,
        }]
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as f:
        json.dump(output, f, indent=2)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", default="data/downloads/LaMP-QA")
    parser.add_argument("--split", default="validation")
    parser.add_argument("--per-domain", type=int, default=1)
    parser.add_argument("--profile-items", type=int, default=10)
    parser.add_argument("--model-dir", default="data/downloads/models/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--pathways", type=int, default=2)
    parser.add_argument("--max-steps", type=int, default=5)
    parser.add_argument("--max-new-tokens", type=int, default=256)
    parser.add_argument("--method-name", default="pot_n2_t5_qwen")
    parser.add_argument("--output", default="outputs/pot_n2_t5_qwen.json")
    run(parser.parse_args())


if __name__ == "__main__":
    main()
