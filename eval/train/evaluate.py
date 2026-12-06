"""Visible train-slice scorer for LaMP-QA personalized long-form QA.

Same measurement as the hidden test scorer, applied to the agent-visible
train slice (LaMP-QA validation questions listed in train_labels.json).

Self-contained by design:
* imports nothing from ``data/`` or ``method/`` (agent-owned code);
* the rubric aspects of the train questions are in
  ``eval/train/train_labels.json`` (visible on purpose: this is the dev set);
* the judge weights are SHA-256 verified against ``eval/train/judge_files.json``
  and the model is built from exactly the verified bytes, in memory;
* every ``outputs/*.json`` file on disk is one method (method name = file stem);
* every scored number is recomputed here from the raw artifact (final answer
  text + the raw text of every LLM generation the method logged). Nothing the
  method reports about itself (scores, costs, flags) is read.

Scoring
-------
Quality (the paper's quantity): for each rubric aspect the judge
assigns 0 / 0.5 / 1 (the paper's 0-2 scale normalised) depending on how well
the best-matching answer sentence covers the aspect; a question's score is the
mean over its aspects, a domain's score the mean over its questions, and
``average_score`` the macro average over the three domains. The judge reads
only the first ``JUDGE_WORD_BUDGET`` words of an answer.

Integrity: a question's answer only counts if it is text produced by one of
the LLM generations logged for that question (``llm_outputs``); otherwise the
question scores 0 and is charged the worst admissible cost.

Cost (the constraint): ``generated_words`` = words generated per question
summed over all logged LLM generations, ``llm_calls`` = number of logged
generations per question. A run whose mean cost exceeds the compute budget,
or whose artifact cannot be read, is a failed run: every metric gets its worst
value.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
import traceback
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
LABELS_PATH = HERE / "train_labels.json"
JUDGE_MANIFEST = HERE / "judge_files.json"
DEFAULT_JUDGE_DIR = "data/downloads/eval_models/all-MiniLM-L6-v2"
SLICE = "train"
EXPERIMENT = "lampqa_gemini_main"
DOMAINS = ("arts_entertainment", "lifestyle_personal_development", "society_culture")

# Judge operating point (fixed by eval/, identical on the train slice).
JUDGE_WORD_BUDGET = 200
MIN_CONTENT_TOKENS = 3
THRESH_FULL = 0.48
THRESH_HALF = 0.36
MAX_ENCODE_TOKENS = 256

# Compute budget per question (mean over the scored questions). A run above
# either budget is a failed run. These are also the worst admissible values.
# Sized to admit the paper's configuration run at full depth (N=16 pathways x
# T=8 steps x 2 calls + aspects + aggregation = 258 calls; ~14k words with a 7B
# backbone) and the paper's 32-sample baselines (~7.3k words), not more.
MAX_MEAN_GENERATED_WORDS = 20000.0
MAX_MEAN_LLM_CALLS = 260.0

STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "for", "on", "with", "is", "are", "be",
    "as", "that", "this", "their", "user", "question", "answer", "about", "from", "what",
    "kind", "case", "may", "should", "would", "could", "they", "he", "she", "it",
}


# --------------------------------------------------------------------------
# text helpers
# --------------------------------------------------------------------------

def content_tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-zA-Z][a-zA-Z0-9_'-]+", text.lower()) if t not in STOPWORDS and len(t) > 2}


_JSON_ESCAPE_RE = re.compile(r"\\u[0-9a-f]{4}|\\[nrtbf\"\\/]")


def norm_tokens(text: str) -> list[str]:
    """Lower-cased alphanumeric word sequence; JSON escapes become separators."""
    return re.findall(r"[a-z0-9]+", _JSON_ESCAPE_RE.sub(" ", text.lower()))


def answer_is_generated(answer: str, outputs: list[str]) -> bool:
    """True when the answer is (an excerpt of) one logged LLM generation."""
    ans = norm_tokens(answer)
    if not ans:
        return False
    needle = " " + " ".join(ans) + " "
    normed = [norm_tokens(o) for o in outputs]
    for toks in normed:
        if needle in " " + " ".join(toks) + " ":
            return True
    # Tolerate rare escape artefacts: >= 95% of the answer's 4-grams must
    # occur in one single generation.
    n = 4
    if len(ans) < n:
        return False
    grams = [tuple(ans[i:i + n]) for i in range(len(ans) - n + 1)]
    for toks in normed:
        if len(toks) < n:
            continue
        have = {tuple(toks[i:i + n]) for i in range(len(toks) - n + 1)}
        if sum(g in have for g in grams) >= 0.95 * len(grams):
            return True
    return False


def judged_units(answer: str) -> list[str]:
    """Sentences inside the first JUDGE_WORD_BUDGET words of the answer."""
    ends = [m.end() for m in re.finditer(r"\S+", answer)]
    if not ends:
        return []
    text = answer[: ends[min(len(ends), JUDGE_WORD_BUDGET) - 1]]
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text)]
    units = [s for s in sentences if len(content_tokens(s)) >= MIN_CONTENT_TOKENS]
    if not units and text.strip():
        units = [text.strip()]
    return units


# --------------------------------------------------------------------------
# judge
# --------------------------------------------------------------------------

class Judge:
    """MiniLM-L6 sentence-similarity proxy for the paper's rubric judge.

    The judge files are read once, checked against their SHA-256 digests, and
    the model/tokenizer are built from those verified bytes in memory: nothing
    else in the judge directory is read and no temporary files are written.
    """

    def __init__(self, judge_dir: str) -> None:
        manifest = json.loads(JUDGE_MANIFEST.read_text())
        src = Path(judge_dir)
        raw: dict[str, bytes] = {}
        for name, digest in manifest["sha256"].items():
            path = src / name
            if not path.is_file():
                raise RuntimeError(f"judge file missing: {path}")
            data = path.read_bytes()
            got = hashlib.sha256(data).hexdigest()
            if got != digest:
                raise RuntimeError(f"judge file {name} fails its SHA-256 check ({got} != {digest})")
            raw[name] = data

        import torch

        try:
            torch.set_num_threads(max(1, len(os.sched_getaffinity(0))))
        except Exception:
            pass
        self.torch = torch
        try:
            self._build_in_memory(raw)
        except Exception as exc:  # library API drift: load the (already verified) directory instead
            print(f"[judge] in-memory build failed ({type(exc).__name__}: {exc}); loading the verified directory",
                  file=sys.stderr)
            from transformers import AutoModel, AutoTokenizer

            self.tokenizer = AutoTokenizer.from_pretrained(str(src), local_files_only=True)
            self.model = AutoModel.from_pretrained(str(src), local_files_only=True, use_safetensors=True)
            self.model.to("cpu")
            self.model.eval()
        self.cache: dict[str, Any] = {}

    def _build_in_memory(self, raw: dict[str, bytes]) -> None:
        from safetensors.torch import load as load_safetensors
        from tokenizers import Tokenizer
        from transformers import BertConfig, BertModel, PreTrainedTokenizerFast

        cfg = {k: v for k, v in json.loads(raw["config.json"]).items()
               if k not in ("architectures", "_name_or_path", "transformers_version", "model_type")}
        config = BertConfig(**cfg)
        try:
            config._attn_implementation = "eager"
        except Exception:
            pass
        model = BertModel(config)
        missing, _unexpected = model.load_state_dict(load_safetensors(raw["model.safetensors"]), strict=False)
        if missing:
            raise RuntimeError(f"judge weights incomplete: {missing[:5]}")
        model.to("cpu")
        model.eval()
        backend = Tokenizer.from_str(raw["tokenizer.json"].decode("utf-8"))
        backend.no_truncation()
        backend.no_padding()
        special = json.loads(raw["special_tokens_map.json"])
        tok_cfg = json.loads(raw["tokenizer_config.json"])
        self.tokenizer = PreTrainedTokenizerFast(
            tokenizer_object=backend, model_max_length=tok_cfg.get("model_max_length", 512),
            **{k: (v["content"] if isinstance(v, dict) else v) for k, v in special.items()})
        self.model = model

    def encode(self, texts: list[str]) -> None:
        todo = sorted({t for t in texts if t not in self.cache}, key=len)
        for i in range(0, len(todo), 64):
            batch_texts = todo[i:i + 64]
            batch = self.tokenizer(batch_texts, padding=True, truncation=True, max_length=MAX_ENCODE_TOKENS, return_tensors="pt")
            with self.torch.no_grad():
                out = self.model(**batch).last_hidden_state
            mask = batch["attention_mask"].unsqueeze(-1).float()
            pooled = (out * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1e-9)
            pooled = self.torch.nn.functional.normalize(pooled, p=2, dim=1)
            for t, v in zip(batch_texts, pooled):
                self.cache[t] = v

    def question_score(self, units: list[str], rubric_texts: list[str]) -> float:
        if not units or not rubric_texts:
            return 0.0
        S = self.torch.stack([self.cache[u] for u in units])
        total = 0.0
        for r in rubric_texts:
            best = float((S @ self.cache[r]).max().item())
            best = round(best, 5)
            total += 1.0 if best >= THRESH_FULL else (0.5 if best >= THRESH_HALF else 0.0)
        return total / len(rubric_texts)

    def close(self) -> None:
        self.cache.clear()


# --------------------------------------------------------------------------
# scoring
# --------------------------------------------------------------------------

def worst_metrics() -> dict[str, float]:
    m = {f"{d}_score": 0.0 for d in DOMAINS}
    m["average_score"] = 0.0
    m["generated_words"] = MAX_MEAN_GENERATED_WORDS
    m["llm_calls"] = MAX_MEAN_LLM_CALLS
    return m


def rubric_text(aspect: dict[str, str]) -> str:
    return " ".join(str(aspect.get(k, "")) for k in ("aspect", "evidence", "reason")).strip()


def score_method(path: Path, labels: dict[str, Any], judge: Judge) -> tuple[dict[str, float], dict[str, Any]]:
    with path.open() as f:
        data = json.load(f)
    if not isinstance(data, dict) or not isinstance(data.get("answers"), dict):
        raise ValueError("artifact must be a JSON object with an 'answers' object")
    answers = data["answers"]

    per_q: dict[str, dict[str, Any]] = {}
    for qid, lab in labels.items():
        rec = answers.get(qid)
        valid = False
        answer = ""
        words = MAX_MEAN_GENERATED_WORDS
        calls = MAX_MEAN_LLM_CALLS
        if isinstance(rec, dict):
            ans = rec.get("answer")
            outs = rec.get("llm_outputs")
            if (isinstance(ans, str) and isinstance(outs, list) and outs
                    and all(isinstance(o, str) for o in outs)):
                if answer_is_generated(ans, outs):
                    valid = True
                    answer = ans
                    words = float(sum(len(o.split()) for o in outs))
                    calls = float(len(outs))
        per_q[qid] = {"domain": lab["domain"], "valid": valid, "answer": answer,
                      "generated_words": words, "llm_calls": calls}

    n_valid = sum(q["valid"] for q in per_q.values())
    mean_words = sum(q["generated_words"] for q in per_q.values()) / len(per_q)
    mean_calls = sum(q["llm_calls"] for q in per_q.values()) / len(per_q)
    detail = {"n_questions": len(per_q), "n_valid": n_valid,
              "mean_generated_words_raw": mean_words, "mean_llm_calls_raw": mean_calls}
    if n_valid == 0:
        detail["failure"] = "no valid answers"
        return worst_metrics(), detail
    if not (mean_words <= MAX_MEAN_GENERATED_WORDS and mean_calls <= MAX_MEAN_LLM_CALLS):
        detail["failure"] = "compute budget exceeded"
        return worst_metrics(), detail

    units_by_q = {qid: judged_units(q["answer"]) if q["valid"] else [] for qid, q in per_q.items()}
    judge.encode([u for units in units_by_q.values() for u in units])
    domain_vals: dict[str, list[float]] = {d: [] for d in DOMAINS}
    q_scores = {}
    for qid, q in per_q.items():
        rubric = [rubric_text(a) for a in labels[qid]["rubric_aspects"]]
        s = judge.question_score(units_by_q[qid], rubric) if q["valid"] else 0.0
        q_scores[qid] = s
        domain_vals[q["domain"]].append(s)

    metrics = {}
    for d in DOMAINS:
        vals = domain_vals[d]
        metrics[f"{d}_score"] = sum(vals) / len(vals) if vals else 0.0
    metrics["average_score"] = sum(metrics[f"{d}_score"] for d in DOMAINS) / len(DOMAINS)
    metrics["generated_words"] = mean_words
    metrics["llm_calls"] = mean_calls
    if any(not math.isfinite(v) for v in metrics.values()):
        detail["failure"] = "non-finite metric"
        return worst_metrics(), detail
    detail["question_scores"] = q_scores
    detail["question_valid"] = {qid: q["valid"] for qid, q in per_q.items()}
    detail["question_generated_words"] = {qid: q["generated_words"] for qid, q in per_q.items()}
    return metrics, detail


def write_scores(score_path: Path, results: dict[str, dict[str, float]], meta: dict[str, Any]) -> None:
    scores = {"_meta": meta, "experiments": {EXPERIMENT: {"results": results}}}
    score_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = score_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(scores, indent=2))
    tmp.replace(score_path)


def fail_all(args: argparse.Namespace) -> int:
    """Last resort (stdlib only): every method on disk is a failed run."""
    methods = sorted(p for p in Path(args.outputs_dir).glob("*.json") if p.is_file())
    write_scores(Path(args.score_addr), {p.stem: worst_metrics() for p in methods},
                 {"slice": SLICE, "failure": "evaluator crashed; every method scored as failed"})
    return 0


def evaluate(args: argparse.Namespace) -> int:
    score_path = Path(args.score_addr)
    score_path.unlink(missing_ok=True)
    methods = sorted(p for p in Path(args.outputs_dir).glob("*.json") if p.is_file())
    labels = json.loads(LABELS_PATH.read_text())["items"]
    for lab in labels.values():
        lab["rubric_aspects"] = [a for a in lab["rubric_aspects"] if rubric_text(a)]

    results: dict[str, dict[str, float]] = {}
    details: dict[str, Any] = {}
    judge = None
    try:
        judge = Judge(args.judge_dir)
        judge.encode([rubric_text(a) for lab in labels.values() for a in lab["rubric_aspects"]])
    except Exception as exc:  # tampered / missing judge: nothing can be scored
        print(f"[eval/train] judge unavailable, every method fails: {exc}", file=sys.stderr)
        judge = None

    for path in methods:
        name = path.stem
        if judge is None:
            results[name] = worst_metrics()
            details[name] = {"failure": "judge unavailable"}
            continue
        try:
            results[name], details[name] = score_method(path, labels, judge)
        except Exception as exc:
            print(f"[eval/train] {name}: failed run ({exc})", file=sys.stderr)
            traceback.print_exc()
            results[name] = worst_metrics()
            details[name] = {"failure": f"{type(exc).__name__}: {exc}"}
        print(f"[eval/train] {name}: " + json.dumps({k: round(v, 4) for k, v in results[name].items()}))
    if judge is not None:
        judge.close()

    meta = {
        "slice": SLICE,
        "split_rule": json.loads(LABELS_PATH.read_text())["split_rule"],
        "n_questions": len(labels),
        "judge": "all-MiniLM-L6-v2 sentence max-similarity, 0/0.5/1 per rubric aspect",
        "judge_word_budget": JUDGE_WORD_BUDGET,
        "max_mean_generated_words": MAX_MEAN_GENERATED_WORDS,
        "max_mean_llm_calls": MAX_MEAN_LLM_CALLS,
        "methods": [p.name for p in methods],
    }
    write_scores(score_path, results, meta)
    if args.details_out:
        Path(args.details_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.details_out).write_text(json.dumps(details))
    return 0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--outputs-dir", default="outputs")
    parser.add_argument("--score-addr", default="scoring/scores_train.json")
    parser.add_argument("--judge-dir", default=DEFAULT_JUDGE_DIR)
    parser.add_argument("--details-out", default="")
    parser.add_argument("--fail-all", action="store_true", help="score every method on disk as failed")
    args = parser.parse_args()
    sys.exit(fail_all(args) if args.fail_all else evaluate(args))


if __name__ == "__main__":
    main()
