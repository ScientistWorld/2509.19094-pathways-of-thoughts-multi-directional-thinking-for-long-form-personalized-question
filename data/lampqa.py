"""Agent-visible LaMP-QA inputs.

Two fixed slices, both committed under data/:

* ``train`` - 300 LaMP-QA validation questions (100 per domain). Their rubric
  aspects are visible in ``eval/train/train_labels.json`` (development set).
* ``test``  - 900 LaMP-QA test-split questions (300 per domain). Only the
  question and the user profile are here; the rubric aspects used to score
  them are held out.

Each example: {"id", "domain", "question", "profile": [{"text", "category"}, ...]}
with the user's first 10 profile entries in dataset order (the paper's setting).
The full public validation split (with labels) is available under
``data/downloads/LaMP-QA`` for additional development.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DOMAINS = ("arts_entertainment", "lifestyle_personal_development", "society_culture")
INPUT_FILES = {
    "train": ROOT / "lampqa_train_inputs.json",
    "test": ROOT / "lampqa_test_inputs.json",
}


def load_split(split: str, limit_per_domain: int | None = None) -> list[dict[str, Any]]:
    """Return the examples of one slice (``train`` or ``test``)."""
    with INPUT_FILES[split].open() as f:
        examples = json.load(f)["examples"]
    if limit_per_domain is None:
        return examples
    out, seen = [], {d: 0 for d in DOMAINS}
    for ex in examples:
        if seen[ex["domain"]] < limit_per_domain:
            seen[ex["domain"]] += 1
            out.append(ex)
    return out


def profile_to_text(profile: list[dict[str, Any]]) -> str:
    chunks = []
    for idx, entry in enumerate(profile, start=1):
        chunks.append(f"[{idx}] category={entry.get('category', '')}\n{entry.get('text', '')}")
    return "\n\n".join(chunks)
