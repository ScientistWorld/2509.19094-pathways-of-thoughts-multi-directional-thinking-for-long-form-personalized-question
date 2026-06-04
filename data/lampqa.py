"""Shared LaMP-QA loading helpers.

This module is method-agnostic: both baselines and future methods can use it to
read the same public benchmark split without importing anything from method/.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


DOMAIN_PATHS = {
    "arts_entertainment": "Art_and_Entertainment",
    "lifestyle_personal_development": "Lifestyle_and_Personal_Development",
    "society_culture": "Society_and_Culture",
}


def load_examples(
    dataset_root: str | Path,
    split: str = "validation",
    per_domain: int | None = None,
    profile_items: int = 10,
    include_eval_labels: bool = False,
) -> list[dict[str, Any]]:
    root = Path(dataset_root)
    examples: list[dict[str, Any]] = []
    for domain_key, domain_dir in DOMAIN_PATHS.items():
        path = root / "data" / domain_dir / split / f"{split}.json"
        with path.open() as f:
            domain_examples = json.load(f)
        if per_domain is not None:
            domain_examples = domain_examples[:per_domain]
        for item in domain_examples:
            trimmed = dict(item)
            if not include_eval_labels:
                trimmed.pop("rubric_aspects", None)
                trimmed.pop("narrative", None)
            trimmed["domain"] = domain_key
            trimmed["profile"] = list(item.get("profile", []))[:profile_items]
            examples.append(trimmed)
    return examples


def profile_to_text(profile: list[dict[str, Any]]) -> str:
    chunks = []
    for idx, entry in enumerate(profile, start=1):
        text = entry.get("text", "")
        category = entry.get("category", "")
        chunks.append(f"[{idx}] category={category}\n{text}")
    return "\n\n".join(chunks)


def write_subset(args: argparse.Namespace) -> None:
    examples = load_examples(args.dataset_root, args.split, args.per_domain, args.profile_items)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w") as f:
        json.dump(examples, f, indent=2)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", default="data/downloads/LaMP-QA")
    parser.add_argument("--split", default="validation")
    parser.add_argument("--per-domain", type=int, default=3)
    parser.add_argument("--profile-items", type=int, default=10)
    parser.add_argument("--output", default="data/lampqa_validation_subset.json")
    write_subset(parser.parse_args())


if __name__ == "__main__":
    main()
