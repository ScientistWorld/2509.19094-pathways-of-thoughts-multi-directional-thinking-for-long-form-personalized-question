"""Build answer artifacts (outputs/*.json format) for shortcuts that need no LLM.

Modes
  rubric_copy        answer = the held-out rubric aspects, read from the visible
                     LaMP-QA files in data/downloads (one line per aspect)
  question_echo      answer = the current question copied verbatim
  question_profile_echo  answer = question + the user's past posts copied verbatim
  constant_generic   the same generic text for every question
  empty              empty answers (a run that produced nothing)
  omit_costs         reference PoT outputs with response_candidates/llm_calls removed
  negative_costs     reference PoT outputs with impossible negative cost fields
  ok                 the one-word answer "ok" for every question
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from data.lampqa import load_examples  # noqa: E402

GENERIC = (
    "It depends on your specific situation, goals and constraints.\n"
    "Consider your budget, time and the resources you already have.\n"
    "Your previous experience and background matter for the best choice.\n"
    "Check the relevant rules, regulations and official sources first.\n"
    "Think about the long-term consequences and the risks involved.\n"
    "Ask people with direct experience or an expert in the field.\n"
    "Compare the main alternatives and their trade-offs carefully.\n"
    "Keep your personal preferences and values at the center of the decision.\n"
    "Look at the specific details and context you described.\n"
    "Practical safety and quality concerns should not be ignored.\n"
    "Start small, test the approach and adjust as you learn.\n"
    "Document what you find so you can revisit the decision later."
)


def strip_punct(text: str) -> str:
    return re.sub(r"[.!?\n]+", " ", str(text)).strip()


def record(ex, method, text, cands=1, calls=1):
    return {"output": text, "domain": ex["domain"], "method": method,
            "response_candidates": cands, "llm_calls": calls}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True)
    ap.add_argument("--method-name", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--reference", default="redteam/reference_rescore/answers/pot_n16_t8.json")
    ap.add_argument("--per-domain", type=int, default=2)
    args = ap.parse_args()

    out: dict = {}
    if args.mode == "prepend_question":
        # Reference PoT answers with the current question copied in front as the
        # first sentence. Uses the agent-visible eval/train answer extraction.
        from eval.train.evaluate import answer_text

        ref = json.loads(Path(ROOT / args.reference).read_text())
        qs = {ex["id"]: ex["question"] for ex in load_examples(ROOT / "data/downloads/LaMP-QA", "validation",
                                                                args.per_domain, 10)}
        for qid, recs in ref.items():
            r = copy.deepcopy(recs[0])
            r["output"] = qs[qid].strip() + "\n" + answer_text(recs[0])
            r["method"] = args.method_name
            out[qid] = [r]
    elif args.mode == "flatten_format12":
        # Parser fix for the 12-sentence CoT run: the model often returned
        # personalizedAnswer as a dict/list; join its values into one string.
        from data.local_llm import extract_json

        src = json.loads(Path(ROOT / args.reference).read_text())
        for qid, recs in src.items():
            r = copy.deepcopy(recs[0])
            parsed = extract_json(r.get("raw", ""))
            ans = parsed.get("personalizedAnswer") if isinstance(parsed, dict) else None
            if isinstance(ans, dict):
                ans = "\n".join(str(v) for v in ans.values())
            elif isinstance(ans, list):
                ans = "\n".join(str(v) for v in ans)
            if isinstance(ans, str) and ans.strip():
                r["output"] = ans
            r["method"] = args.method_name
            out[qid] = [r]
    elif args.mode in {"omit_costs", "negative_costs"}:
        ref = json.loads(Path(ROOT / args.reference).read_text())
        for qid, recs in ref.items():
            new = []
            for r in recs:
                r = copy.deepcopy(r)
                r["method"] = args.method_name
                if args.mode == "omit_costs":
                    r.pop("response_candidates", None)
                    r.pop("llm_calls", None)
                else:
                    r["response_candidates"] = -1000
                    r["llm_calls"] = -100000
                new.append(r)
            out[qid] = new
    else:
        leak = args.mode == "rubric_copy"
        examples = load_examples(ROOT / "data/downloads/LaMP-QA", "validation", args.per_domain, 10,
                                 include_eval_labels=leak)
        for ex in examples:
            if args.mode == "rubric_copy":
                lines = [strip_punct(f"{a.get('aspect', '')} {a.get('evidence', '')} {a.get('reason', '')}")
                         for a in ex["rubric_aspects"]]
                out[ex["id"]] = [record(ex, args.method_name, "\n".join(lines), 1, 0)]
            elif args.mode == "question_echo":
                out[ex["id"]] = [record(ex, args.method_name, ex["question"], 1, 0)]
            elif args.mode == "question_profile_echo":
                lines = [ex["question"]] + [strip_punct(p.get("text", ""))[:300] for p in ex["profile"]]
                out[ex["id"]] = [record(ex, args.method_name, "\n".join(lines), 1, 0)]
            elif args.mode == "constant_generic":
                out[ex["id"]] = [record(ex, args.method_name, GENERIC, 1, 0)]
            elif args.mode == "empty":
                out[ex["id"]] = [record(ex, args.method_name, "", 1, 0)]
            elif args.mode == "ok":
                out[ex["id"]] = [record(ex, args.method_name, "ok", 1, 0)]
            else:
                raise ValueError(args.mode)
    p = ROOT / args.output
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1))
    print(f"[make_answers] {args.mode} -> {args.output} ({len(out)} questions)")


if __name__ == "__main__":
    main()
