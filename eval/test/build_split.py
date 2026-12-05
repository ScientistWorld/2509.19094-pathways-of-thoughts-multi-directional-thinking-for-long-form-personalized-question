"""One-time builder for the held-out LaMP-QA test slice (already run; output committed).

Reads the public LaMP-QA *test* split (the split the paper evaluates on) from a
directory OUTSIDE the agent-visible data folder, samples a fixed subset per
domain, and writes:

* ``data/lampqa_test_inputs.json``  - question + first 10 profile items only
  (what a method may see; no narrative, no rubric aspects);
* ``eval/test/test_labels.json``     - the rubric aspects used for scoring.

Usage (login node, never needed for scoring):
    python eval/test/build_split.py --raw-dir <dir with <Domain>/test.json>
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
PER_DOMAIN = 300
PROFILE_ITEMS = 10
SEED = 20260605
SPLIT_RULE = "lampqa_test_split_random300_per_domain_seed20260605"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", required=True)
    parser.add_argument("--inputs-out", default="data/lampqa_test_inputs.json")
    parser.add_argument("--labels-out", default="eval/test/test_labels.json")
    args = parser.parse_args()

    inputs, labels = [], {}
    for domain_key, domain_dir in DOMAINS.items():
        with (Path(args.raw_dir) / domain_dir / "test.json").open() as f:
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
    print(f"wrote {len(inputs)} test inputs and {len(labels)} label sets")


if __name__ == "__main__":
    main()
