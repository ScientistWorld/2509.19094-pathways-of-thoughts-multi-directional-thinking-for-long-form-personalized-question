"""Paper baselines (Table 1) on the frozen local backbone.

kinds
  no_personalization                (1) direct answer, no profile
  in_context_personalization        (2) Figure 11
  in_context_personalization_cot    (3) Figure 12
  cot_best_mix_32                   (6) + (8): 32 CoT samples at tau=0.9, important
                                    aspects (Fig. 8), then Best-of-32 (Fig. 9) and
                                    Mixture-of-32 (Fig. 10) over the same samples
Single-inference baselines use nucleus sampling at tau=0.1 (paper setting).
Each artifact logs every LLM generation per question (``llm_outputs``).
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

from baseline.prompts import (
    best_of_n_prompt,
    important_aspects_prompt,
    in_context_cot_prompt,
    in_context_prompt,
    mixture_prompt,
    no_personalization_prompt,
    render_aspects,
)
from data.lampqa import load_split, profile_to_text
from data.local_llm import GenRequest, LocalLLM, extract_json, json_string_field, stable_seed

ANSWER_KEYS = ("personalizedAnswer", "answer", "response")


def answer_from(text: str) -> str:
    parsed = extract_json(text)
    if isinstance(parsed, list):
        parsed = next((x for x in parsed if isinstance(x, dict)), {})
    if isinstance(parsed, dict):
        for key in ANSWER_KEYS:
            if isinstance(parsed.get(key), str) and parsed[key].strip():
                return parsed[key].strip()
    for key in ("personalizedAnswer", "answer"):
        rec = json_string_field(text, key)
        if rec and rec.strip():
            return rec.strip()
    return text.replace("```json", "").replace("```", "").strip()


def single_prompt(kind: str, ex: dict[str, Any], hint: str = "") -> str:
    if kind == "no_personalization":
        return no_personalization_prompt(ex["question"])
    if kind == "in_context_personalization":
        return in_context_prompt(ex["question"], profile_to_text(ex["profile"]))
    return in_context_cot_prompt(ex["question"], profile_to_text(ex["profile"]), answer_hint=hint)


def run_single(llm: LocalLLM, kind: str, examples: list[dict[str, Any]], seed: int, hint: str = "",
               max_tokens: int = 1024) -> dict[str, Any]:
    reqs = [GenRequest([{"role": "user", "content": single_prompt(kind, ex, hint)}], temperature=0.1,
                       top_p=0.95, max_tokens=max_tokens, seed=stable_seed(seed, ex["id"], kind)) for ex in examples]
    outs = llm.generate(reqs)
    return {ex["id"]: {"answer": answer_from(o), "llm_outputs": [o]} for ex, o in zip(examples, outs)}


def run_best_mix(llm: LocalLLM, examples: list[dict[str, Any]], seed: int, n: int = 32) -> tuple[dict, dict]:
    sample_reqs = []
    for ex in examples:
        prompt = in_context_cot_prompt(ex["question"], profile_to_text(ex["profile"]))
        for k in range(n):
            sample_reqs.append(GenRequest([{"role": "user", "content": prompt}], temperature=0.9, top_p=0.95,
                                          max_tokens=1024, seed=stable_seed(seed, ex["id"], "cot_sample", k)))
    sample_outs = llm.generate(sample_reqs)
    aspect_outs = llm.generate([
        GenRequest([{"role": "user", "content": important_aspects_prompt(profile_to_text(ex["profile"]))}],
                   temperature=0.1, top_p=0.95, max_tokens=512, seed=stable_seed(seed, ex["id"], "aspects"))
        for ex in examples])
    samples, responses, aspects_text = {}, {}, {}
    for i, ex in enumerate(examples):
        outs = sample_outs[i * n:(i + 1) * n]
        samples[ex["id"]] = outs
        responses[ex["id"]] = [answer_from(o) for o in outs]
        aspects_text[ex["id"]] = render_aspects(extract_json(aspect_outs[i]), aspect_outs[i])
    best_reqs = [GenRequest([{"role": "user", "content": best_of_n_prompt(ex["question"], aspects_text[ex["id"]], responses[ex["id"]])}],
                            temperature=0.1, top_p=0.95, max_tokens=512, seed=stable_seed(seed, ex["id"], "best"))
                 for ex in examples]
    mix_reqs = [GenRequest([{"role": "user", "content": mixture_prompt(ex["question"], aspects_text[ex["id"]], responses[ex["id"]])}],
                           temperature=0.1, top_p=0.95, max_tokens=1024, seed=stable_seed(seed, ex["id"], "mix"))
                for ex in examples]
    outs = llm.generate(best_reqs + mix_reqs)
    best_outs, mix_outs = outs[:len(examples)], outs[len(examples):]
    best, mix = {}, {}
    for i, ex in enumerate(examples):
        qid = ex["id"]
        parsed = extract_json(best_outs[i])
        idx = parsed.get("index") if isinstance(parsed, dict) else None
        try:
            idx = int(idx)
        except (TypeError, ValueError):
            idx = 1
        idx = idx if 1 <= idx <= n else 1
        base = samples[qid] + [aspect_outs[i]]
        best[qid] = {"answer": responses[qid][idx - 1], "llm_outputs": base + [best_outs[i]]}
        mix[qid] = {"answer": answer_from(mix_outs[i]), "llm_outputs": base + [mix_outs[i]]}
    return best, mix


def write_artifact(path: Path, name: str, answers: dict[str, Any], llm: LocalLLM, config: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"method": name, "config": config, "backbone": llm.model_dir,
                               "backend": llm.backend, "answers": answers}))
    tmp.replace(path)
    print(f"[baselines] wrote {path} ({len(answers)} questions)", flush=True)


def cached(cache: Path, fn):
    if cache.is_file():
        return json.loads(cache.read_text())
    res = fn()
    cache.parent.mkdir(parents=True, exist_ok=True)
    tmp = cache.with_suffix(".tmp")
    tmp.write_text(json.dumps(res))
    tmp.replace(cache)
    return res


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", default="data/downloads/models/Qwen2.5-7B-Instruct")
    parser.add_argument("--kinds", default="no_personalization,in_context_personalization,in_context_personalization_cot,cot_best_mix_32")
    parser.add_argument("--splits", default="train,test")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out-dir", default="outputs")
    parser.add_argument("--cache-root", default="outputs/.cache")
    parser.add_argument("--chunk-questions", type=int, default=100)
    args = parser.parse_args()

    llm = LocalLLM(args.model_dir)
    splits = [s for s in args.splits.split(",") if s]
    cache_root = Path(args.cache_root) / f"baselines-{Path(args.model_dir).name}-seed{args.seed}"
    for kind in [k for k in args.kinds.split(",") if k]:
        t0 = time.time()
        if kind == "cot_best_mix_32":
            best_all, mix_all = {}, {}
            for split in splits:
                examples = load_split(split)
                for start in range(0, len(examples), args.chunk_questions):
                    part = examples[start:start + args.chunk_questions]
                    res = cached(cache_root / f"best_mix_32_{split}_{start}.json",
                                 lambda part=part: dict(zip(("best", "mix"), run_best_mix(llm, part, args.seed))))
                    best_all.update(res["best"])
                    mix_all.update(res["mix"])
                    print(f"[baselines] best/mix-of-32 {split} {start}+{len(part)} ({time.time() - t0:.0f}s)", flush=True)
            cfg = {"samples": 32, "sample_temperature": 0.9, "seed": args.seed}
            write_artifact(Path(args.out_dir) / "in_context_personalization_cot_best_of_32.json",
                           "in_context_personalization_cot_best_of_32", best_all, llm, cfg)
            write_artifact(Path(args.out_dir) / "in_context_personalization_cot_mix_of_32.json",
                           "in_context_personalization_cot_mix_of_32", mix_all, llm, cfg)
            continue
        answers = {}
        for split in splits:
            examples = load_split(split)
            answers.update(cached(cache_root / f"{kind}_{split}.json",
                                  lambda examples=examples: run_single(llm, kind, examples, args.seed)))
        write_artifact(Path(args.out_dir) / f"{kind}.json", kind, answers, llm,
                       {"temperature": 0.1, "seed": args.seed})
        print(f"[baselines] {kind} done ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
