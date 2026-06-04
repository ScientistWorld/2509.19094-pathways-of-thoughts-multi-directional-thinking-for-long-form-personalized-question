"""Independent LaMP-QA aspect-coverage evaluator.

The paper uses an LLM judge to assign each rubric aspect a 0-2 coverage score.
For this reusable local gym we approximate the same target with a deterministic
semantic rubric scorer by default, normalized to [0, 1]. A token-overlap scorer
is retained as a lightweight fallback. The evaluator reads generated artifacts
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


class SemanticAspectScorer:
    """Local approximation of the paper's LLM aspect judge.

    The paper uses Gemini 1.5 Pro to judge whether a response covers each
    held-out rubric aspect. Compute nodes cannot call paid APIs, so this scorer
    uses a cached sentence-transformer backbone and maps semantic similarity to
    the same normalized 0/0.5/1 scale.
    """

    def __init__(self, model_dir: str, device: str | None = None) -> None:
        import torch
        from transformers import AutoModel, AutoTokenizer

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)
        self.model = AutoModel.from_pretrained(model_dir, local_files_only=True)
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model.to(self.device)
        self.model.eval()

    def encode(self, texts: list[str]):
        batch = self.tokenizer(texts, padding=True, truncation=True, max_length=256, return_tensors="pt")
        batch = {k: v.to(self.device) for k, v in batch.items()}
        with self.torch.no_grad():
            output = self.model(**batch)
        token_embeddings = output.last_hidden_state
        mask = batch["attention_mask"].unsqueeze(-1).expand(token_embeddings.size()).float()
        pooled = (token_embeddings * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1e-9)
        return self.torch.nn.functional.normalize(pooled, p=2, dim=1)

    def score(self, answer: str, aspect: dict[str, Any]) -> float:
        rubric_text = " ".join(str(aspect.get(k, "")) for k in ("aspect", "evidence", "reason")).strip()
        if not rubric_text or not answer.strip():
            return 0.0
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", answer) if len(tokens(s)) >= 3]
        if not sentences:
            sentences = [answer.strip()]
        embeddings = self.encode([rubric_text] + sentences[:12])
        sims = (embeddings[0:1] @ embeddings[1:].T).squeeze(0)
        best = float(sims.max().item())
        if best >= 0.48:
            return 1.0
        if best >= 0.36:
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
    return strip_answer_metadata(raw)


def strip_answer_metadata(text: str) -> str:
    """Remove method-side diagnostic metadata that is not part of the answer."""
    match = re.search(r"(?:^|\n)Important aspects considered:\s.*?\n\s*\n(?P<answer>.+)", text, flags=re.S)
    if match:
        return match.group("answer").strip()
    return text.strip()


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
    examples = {
        ex["id"]: ex
        for ex in load_examples(
            args.dataset_root,
            args.split,
            args.per_domain,
            args.profile_items,
            include_eval_labels=True,
        )
    }
    runs = load_outputs(args.outputs)
    semantic = SemanticAspectScorer(args.eval_model_dir) if args.scorer == "semantic" else None
    results: dict[str, dict[str, float]] = {}
    for method, by_id in runs.items():
        domain_scores: dict[str, list[float]] = defaultdict(list)
        candidates = []
        llm_calls = []
        for qid, record in by_id.items():
            ex = examples.get(qid)
            if not ex:
                continue
            answer = answer_text(record)
            if semantic:
                scores = [semantic.score(answer, aspect) for aspect in ex.get("rubric_aspects", [])]
            else:
                scores = [aspect_score(answer, aspect) for aspect in ex.get("rubric_aspects", [])]
            domain_scores[ex["domain"]].append(sum(scores) / len(scores) if scores else 0.0)
            candidates.append(float(record.get("response_candidates", 1)))
            llm_calls.append(float(record.get("llm_calls", record.get("response_candidates", 1))))
        metrics = {}
        for domain_key in DOMAIN_PATHS:
            vals = domain_scores.get(domain_key, [])
            metrics[f"{domain_key}_score"] = sum(vals) / len(vals) if vals else 0.0
        metrics["average_score"] = sum(metrics[f"{d}_score"] for d in DOMAIN_PATHS) / len(DOMAIN_PATHS)
        domain_values = [metrics[f"{d}_score"] for d in DOMAIN_PATHS]
        metrics["domain_score_range"] = max(domain_values) - min(domain_values) if domain_values else 0.0
        metrics["response_candidates"] = sum(candidates) / len(candidates) if candidates else 0.0
        metrics["llm_calls"] = sum(llm_calls) / len(llm_calls) if llm_calls else 0.0
        answer_lengths = [len(tokens(answer_text(record))) for record in by_id.values()]
        metrics["answer_tokens"] = sum(answer_lengths) / len(answer_lengths) if answer_lengths else 0.0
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
    parser.add_argument("--scorer", choices=["semantic", "token"], default="semantic")
    parser.add_argument("--eval-model-dir", default="data/downloads/eval_models/all-MiniLM-L6-v2")
    evaluate(parser.parse_args())


if __name__ == "__main__":
    main()
