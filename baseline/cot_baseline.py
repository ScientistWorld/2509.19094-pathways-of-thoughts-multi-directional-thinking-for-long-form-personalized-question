"""In-context personalization with CoT baseline from the paper."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from data.lampqa import load_examples, profile_to_text
from method.local_llm import LocalLLM, extract_json


def prompt(question: str, profile_text: str) -> str:
    return f"""Your task is to answer a user's question from a post in a personalized way by considering this user's past post questions and detailed descriptions of these questions.

Use these steps:
1. From the previous questions and detailed descriptions, identify aspects important for this user.
2. Based on those aspects, answer the current question in a personalized way.

Return only JSON:
{{"importantAspects": "...", "personalizedAnswer": "..."}}

Past post questions and detailed descriptions:
{profile_text}

Current post question:
{question}
"""


def run(args: argparse.Namespace) -> None:
    examples = load_examples(args.dataset_root, args.split, args.per_domain, args.profile_items)
    llm = LocalLLM(args.model_dir, max_new_tokens=args.max_new_tokens)
    output: dict[str, list[dict]] = {}
    for ex in examples:
        raw = llm.generate(prompt(ex["question"], profile_to_text(ex["profile"])), temperature=0.1)
        parsed = extract_json(raw)
        answer = parsed.get("personalizedAnswer") if isinstance(parsed, dict) else None
        output[ex["id"]] = [{
            "output": answer or raw,
            "domain": ex["domain"],
            "method": args.method_name,
            "response_candidates": 1,
            "llm_calls": 1,
            "raw": raw,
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
    parser.add_argument("--max-new-tokens", type=int, default=256)
    parser.add_argument("--method-name", default="in_context_personalization_cot_qwen")
    parser.add_argument("--output", default="outputs/in_context_personalization_cot_qwen.json")
    run(parser.parse_args())


if __name__ == "__main__":
    main()
