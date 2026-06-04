"""Independent LaMP-QA aspect-coverage evaluator.

The paper uses an LLM judge to assign each rubric aspect a 0-2 coverage score.
For this reusable local gym we approximate the same target with a deterministic
token-overlap rubric scorer, normalized to [0, 1]. It reads generated artifacts
only and never imports method code.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from data.lampqa import DOMAIN_PATHS, load_examples


STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "for", "on", "with", "is", "are", "be",
    "as", "that", "this", "their", "user", "question", "answer", "about", "from", "what",
    "kind", "case", "may", "should", "would", "could", "they", "he", "she", "it",
}


def tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-zA-Z][a-zA-Z0-9_'-]+", text.lower()) if t not in STOPWORDS and len(t) > 2}


def aspect_score(answer: str, aspect: dict[str, Any]) -> float:
    answer_tokens = tokens(answer)
    rubric_text = " ".join(str(aspect.get(k, "")) for k in ("aspect", "evidence", "reason"))
    rubric_tokens = tokens(rubric_text)
    if not rubric_tokens:
        return 0.0
    overlap = len(answer_tokens & rubric_tokens) / math.sqrt(len(rubric_tokens))
    if overlap >= 1.5:
        return 1.0
    if overlap >= 0.75:
        return 0.5
    return 0.0


def answer_text(record: dict[str, Any]) -> str:
    """Extract only answer-bearing text from a generated artifact.

    Some local LLM runs return malformed or fenced JSON. Scoring the whole raw
    string can reward schema fields such as "importantAspects" rather than the
    answer itself, so the evaluator normalizes artifacts before applying the
    rubric scorer.
    """
    raw = record.get("output", "")
    if not isinstance(raw, str):
        return str(raw)
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = None
    if isinstance(parsed, dict):
        for key in ("personalizedAnswer", "answer", "revised", "finalized_answer"):
            value = parsed.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    for key in ("personalizedAnswer", "answer", "revised", "finalized_answer"):
        match = re.search(rf'"{key}"\s*:\s*"((?:[^"\\]|\\.)*)', raw, flags=re.S)
        if match:
            return match.group(1).replace("\\n", "\n").replace('\\"', '"').strip()
    return raw


def load_outputs(paths: list[str]) -> dict[str, dict[str, Any]]:
    runs: dict[str, dict[str, Any]] = {}
    for path in paths:
        with Path(path).open() as f:
            data = json.load(f)
        for qid, records in data.items():
            for record in records:
                method = record.get("method") or Path(path).stem
                runs.setdefault(method, {})[qid] = record
    return runs


def evaluate(args: argparse.Namespace) -> dict[str, Any]:
    examples = {ex["id"]: ex for ex in load_examples(args.dataset_root, args.split, args.per_domain, args.profile_items)}
    runs = load_outputs(args.outputs)
    results: dict[str, dict[str, float]] = {}
    for method, by_id in runs.items():
        domain_scores: dict[str, list[float]] = defaultdict(list)
        candidates = []
        for qid, record in by_id.items():
            ex = examples.get(qid)
            if not ex:
                continue
            answer = answer_text(record)
            scores = [aspect_score(answer, aspect) for aspect in ex.get("rubric_aspects", [])]
            domain_scores[ex["domain"]].append(sum(scores) / len(scores) if scores else 0.0)
            candidates.append(float(record.get("response_candidates", 1)))
        metrics = {}
        for domain_key in DOMAIN_PATHS:
            vals = domain_scores.get(domain_key, [])
            metrics[f"{domain_key}_score"] = sum(vals) / len(vals) if vals else 0.0
        metrics["average_score"] = sum(metrics[f"{d}_score"] for d in DOMAIN_PATHS) / len(DOMAIN_PATHS)
        metrics["response_candidates"] = sum(candidates) / len(candidates) if candidates else 0.0
        results[method] = metrics
    scores = {
        "experiments": {
            args.experiment_name: {
                "results": results
            }
        }
    }
    out = Path(args.score_addr)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as f:
        json.dump(scores, f, indent=2)
    return scores


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", default="data/downloads/LaMP-QA")
    parser.add_argument("--split", default="validation")
    parser.add_argument("--per-domain", type=int, default=1)
    parser.add_argument("--profile-items", type=int, default=10)
    parser.add_argument("--outputs", nargs="+", required=True)
    parser.add_argument("--score-addr", default="scoring/scores.json")
    parser.add_argument("--experiment-name", default="lampqa_gemini_main")
    evaluate(parser.parse_args())


if __name__ == "__main__":
    main()
