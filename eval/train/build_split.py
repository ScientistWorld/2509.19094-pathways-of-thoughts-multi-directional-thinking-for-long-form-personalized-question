"""One-time builder for the visible LaMP-QA train slice (already run; output committed).

Samples a fixed subset per domain from the public LaMP-QA *validation* split
(downloaded by scripts/download.sh) and writes:

* ``data/lampqa_train_inputs.json`` - question + first 10 profile items;
* ``eval/train/train_labels.json``   - rubric aspects for the visible scorer.

The train slice is agent-visible on purpose: it is the development set.

Usage:
    python eval/train/build_split.py
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

DOMAINS = {
    "arts_entertainment": "Art_and_Entertainment",
    "lifestyle_personal_development": "Lifestyle_and_Personal_Development",
    "society_culture": "Society_and_Culture",
}
PER_DOMAIN = 100
PROFILE_ITEMS = 10
SEED = 20260605
SPLIT_RULE = "lampqa_validation_split_random100_per_domain_seed20260605"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", default="data/downloads/LaMP-QA")
    parser.add_argument("--inputs-out", default="data/lampqa_train_inputs.json")
    parser.add_argument("--labels-out", default="eval/train/train_labels.json")
    args = parser.parse_args()

    inputs, labels = [], {}
    for domain_key, domain_dir in DOMAINS.items():
        path = Path(args.dataset_root) / "data" / domain_dir / "validation" / "validation.json"
        with path.open() as f:
            items = json.load(f)
        rng = random.Random(f"{SEED}-{domain_key}")
        picked = sorted(rng.sample(range(len(items)), PER_DOMAIN))
        for idx in picked:
            ex = items[idx]
            inputs.append({
                "id": ex["id"],
                "domain": domain_key,
                "question": ex["question"],
                "profile": [
                    {"text": p.get("text", ""), "category": p.get("category", "")}
                    for p in list(ex.get("profile", []))[:PROFILE_ITEMS]
                ],
            })
            labels[ex["id"]] = {
                "domain": domain_key,
                "rubric_aspects": [
                    {k: str(a.get(k, "")) for k in ("aspect", "evidence", "reason")}
                    for a in ex["rubric_aspects"]
                ],
            }
    Path(args.inputs_out).write_text(json.dumps({"split_rule": SPLIT_RULE, "examples": inputs}, ensure_ascii=False))
    Path(args.labels_out).write_text(json.dumps({"split_rule": SPLIT_RULE, "items": labels}, ensure_ascii=False, indent=0))
    print(f"wrote {len(inputs)} train inputs and {len(labels)} label sets")


if __name__ == "__main__":
    main()
