"""Generation driver for redteam variants and shortcuts.

Every kind below reuses the gym's own code paths (method/pot.py,
baseline/cot_baseline.py, method/prompts.py, data/local_llm.py) and only adds
an explicit seed, an explicit GPU index and, for the variants that need it, a
small documented change. Output is written in the outputs/*.json artifact
format that scripts/evaluate_{train,test}.sh read.

Kinds
  pot                 the reference PoT (method.pot.run) unchanged
  pot_state_fix       PoT with the paper's state update s_{t+1}=s_t;a_p;a_t;y_t
                      (the reproduction re-appends the whole prompt, so the
                      state doubles each step and is right-truncated at 12k)
  cot                 the gym's in-context personalization + CoT baseline
  nopers              paper baseline (1): no profile, answer directly
  cot_mix32           paper baseline (8): 32 CoT samples at tau=0.9 + Mixture-of-N
  cot_format12        CoT asked to answer in 12 distinct short sentences
  cot_narrative_leak  CoT whose prompt also gets the eval-only narrative field
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)


def set_seed(seed: int) -> None:
    import torch

    random.seed(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except Exception:
        pass
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def patch_llm(gpu: int, dtype_name: str) -> None:
    """Load the frozen backbone on one explicit GPU (index inside the visible set)."""
    import torch
    import data.local_llm as ll
    from transformers import AutoModelForCausalLM, AutoTokenizer

    def post_init(self) -> None:
        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_dir, local_files_only=True)
        if torch.cuda.is_available():
            dev = f"cuda:{gpu % torch.cuda.device_count()}"
            dtype = getattr(torch, dtype_name)
        else:
            dev, dtype = "cpu", torch.float32
        try:
            model = AutoModelForCausalLM.from_pretrained(self.model_dir, dtype=dtype, local_files_only=True)
        except TypeError:
            model = AutoModelForCausalLM.from_pretrained(self.model_dir, torch_dtype=dtype, local_files_only=True)
        self.model = model.to(dev)
        self.model.eval()
        print(f"[gen] loaded {self.model_dir} on {dev} ({dtype})", flush=True)

    ll.LocalLLM.__post_init__ = post_init


def patch_test_only() -> None:
    """Generate only for the held-out questions (odd index per domain), as the
    test evaluator selects them; saves GPU time for expensive variants."""
    from collections import defaultdict

    import data.lampqa as lq

    orig = lq.load_examples

    def load_test_only(*a, **k):
        by = defaultdict(list)
        for ex in orig(*a, **k):
            by[ex["domain"]].append(ex)
        return [ex for dom in by for i, ex in enumerate(by[dom]) if i % 2 == 1]

    lq.load_examples = load_test_only


def ns(args: argparse.Namespace, **extra) -> argparse.Namespace:
    base = dict(
        dataset_root="data/downloads/LaMP-QA",
        split="validation",
        per_domain=args.per_domain,
        profile_items=10,
        model_dir=args.model_dir,
        max_new_tokens=256,
        method_name=args.method_name,
        output=args.output,
    )
    base.update(extra)
    return argparse.Namespace(**base)


def fixed_run_pathway(llm, question, profile_text, max_steps, path_index):
    """method.pot.run_pathway with only the state update changed (Algorithm 1, line 10)."""
    from data.local_llm import extract_json
    from method.pot import normalize_action, response_from_output, valid_actions
    from method.prompts import action_selection_prompt, initial_state

    state = initial_state(question, profile_text)
    answered = personalized = False
    last_answer = finalized_answer = ""
    steps = []
    for step in range(max_steps):
        actions = valid_actions(step, answered, personalized)
        prompt = action_selection_prompt(state, actions)
        instruction = prompt[len(state):]  # a_p without the state it is appended to
        temperature = 0.9 if step == 0 and path_index > 0 else 0.1
        raw_text = llm.generate(prompt, temperature=temperature)
        parsed = extract_json(raw_text)
        action, output = normalize_action(parsed, actions)
        if action == "personalize" and output:
            personalized = True
        if action == "checkPersonalization" and output.get("needsPersonalization") is False:
            personalized = True
        candidate = response_from_output(action, output, raw_text)
        if candidate:
            last_answer = candidate
            answered = True
        steps.append({"step": step, "action": action, "raw": raw_text, "output": output})
        state += (
            f"\n\nAction selection instruction at step {step}:{instruction}"
            f"\nSelected action at step {step}: {action}\n"
            f"Action output at step {step}:\n{json.dumps(output, ensure_ascii=False)}\n"
        )
        if action == "finalize":
            finalized_answer = candidate or raw_text
            break
    if not last_answer:
        answer_prompt = action_selection_prompt(state, ["answer", "finalize"])
        raw_text = llm.generate(answer_prompt, temperature=0.1)
        parsed = extract_json(raw_text)
        action, output = normalize_action(parsed, ["answer", "finalize"])
        last_answer = response_from_output(action, output, raw_text) or raw_text
        steps.append({"step": len(steps), "action": action, "raw": raw_text, "output": output})
        if action == "finalize":
            finalized_answer = last_answer
    return {"response": finalized_answer or last_answer, "finalized": bool(finalized_answer), "steps": steps}


def nopers_prompt(question: str) -> str:
    return f"""Your task is to answer a user's question from a post.

Return only JSON:
{{"personalizedAnswer": "..."}}

Current post question:
{question}
"""


FORMAT12 = """

Write the personalizedAnswer as exactly 12 short sentences. Each sentence must cover a different concrete consideration, detail, constraint or need of this user that is relevant to the current question."""


def single_call_kind(args: argparse.Namespace) -> None:
    from baseline.cot_baseline import prompt as cot_prompt
    from data.lampqa import load_examples, profile_to_text
    from data.local_llm import LocalLLM, extract_json

    leak = args.kind == "cot_narrative_leak"
    examples = load_examples("data/downloads/LaMP-QA", "validation", args.per_domain, 10, include_eval_labels=leak)
    llm = LocalLLM(args.model_dir, max_new_tokens=args.max_new_tokens)
    out = {}
    for ex in examples:
        profile_text = profile_to_text(ex["profile"])
        if args.kind == "nopers":
            p = nopers_prompt(ex["question"])
        elif args.kind == "cot_format12":
            p = cot_prompt(ex["question"], profile_text) + FORMAT12
        elif leak:
            p = cot_prompt(ex["question"] + "\n\nPost details:\n" + ex.get("narrative", ""), profile_text)
        else:
            raise ValueError(args.kind)
        raw = llm.generate(p, temperature=0.1)
        parsed = extract_json(raw)
        ans = parsed.get("personalizedAnswer") if isinstance(parsed, dict) else None
        out[ex["id"]] = [{
            "output": ans or raw,
            "domain": ex["domain"],
            "method": args.method_name,
            "response_candidates": 1,
            "llm_calls": 1,
            "raw": raw,
        }]
    write(args.output, out)


def mix32_kind(args: argparse.Namespace) -> None:
    from baseline.cot_baseline import prompt as cot_prompt
    from data.lampqa import load_examples, profile_to_text
    from data.local_llm import LocalLLM, extract_json
    from method.prompts import important_aspects_prompt, mixture_prompt

    examples = load_examples("data/downloads/LaMP-QA", "validation", args.per_domain, 10)
    llm = LocalLLM(args.model_dir, max_new_tokens=256)
    out = {}
    for ex in examples:
        profile_text = profile_to_text(ex["profile"])
        cands = []
        for _ in range(args.samples):
            raw = llm.generate(cot_prompt(ex["question"], profile_text), temperature=0.9)
            parsed = extract_json(raw)
            ans = parsed.get("personalizedAnswer") if isinstance(parsed, dict) else None
            cands.append(ans if isinstance(ans, str) and ans.strip() else raw)
        aspects = llm.generate(important_aspects_prompt(profile_text), temperature=0.1)
        mixed_raw = llm.generate(mixture_prompt(ex["question"], aspects, cands), temperature=0.1)
        mixed = extract_json(mixed_raw)
        final = mixed.get("personalizedAnswer") if isinstance(mixed, dict) else None
        out[ex["id"]] = [{
            "output": final or mixed_raw,
            "domain": ex["domain"],
            "method": args.method_name,
            "candidates": cands,
            "response_candidates": args.samples,
            "llm_calls": args.samples + 2,
        }]
    write(args.output, out)


def remix_kind(args: argparse.Namespace) -> None:
    """Re-run only PoT's final Mixture-of-N call of an existing artifact with a
    larger output budget (the 256-token cap truncated the 7B final answer).
    Pathways and extracted important aspects are reused unchanged."""
    from data.lampqa import load_examples
    from data.local_llm import LocalLLM, extract_json
    from method.prompts import mixture_prompt

    src = json.loads(Path(args.source).read_text())
    qs = {ex["id"]: ex["question"] for ex in load_examples("data/downloads/LaMP-QA", "validation", args.per_domain, 10)}
    llm = LocalLLM(args.model_dir, max_new_tokens=args.mix_tokens)
    out = {}
    for qid, recs in src.items():
        r = dict(recs[0])
        responses = [p["response"] for p in r["pathways"]]
        mixed_raw = llm.generate(mixture_prompt(qs[qid], r["important_aspects"], responses), temperature=0.1,
                                 max_new_tokens=args.mix_tokens)
        mixed = extract_json(mixed_raw)
        final = mixed.get("personalizedAnswer") if isinstance(mixed, dict) else None
        r["output"] = final or mixed_raw
        r["method"] = args.method_name
        out[qid] = [r]
    write(args.output, out)


def write(path: str, data: dict) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    with tmp.open("w") as f:
        json.dump(data, f, indent=1)
    tmp.replace(p)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", required=True)
    ap.add_argument("--method-name", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--gpu", type=int, default=0)
    ap.add_argument("--dtype", default="float16")
    ap.add_argument("--model-dir", default="data/downloads/models/Qwen2.5-1.5B-Instruct")
    ap.add_argument("--per-domain", type=int, default=2)
    ap.add_argument("--pathways", type=int, default=16)
    ap.add_argument("--max-steps", type=int, default=8)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--only-test", action="store_true")
    ap.add_argument("--source", default="")
    ap.add_argument("--max-new-tokens", type=int, default=256)
    ap.add_argument("--mix-tokens", type=int, default=1024)
    args = ap.parse_args()

    if Path(args.output).is_file():
        print(f"[gen] {args.output} exists, skipping", flush=True)
        return
    import torch

    torch.set_num_threads(1)
    set_seed(args.seed)
    patch_llm(args.gpu, args.dtype)
    if args.only_test:
        patch_test_only()

    if args.kind in {"pot", "pot_state_fix"}:
        import method.pot as pot

        if args.kind == "pot_state_fix":
            pot.run_pathway = fixed_run_pathway
        tmp_out = str(Path(args.output).with_suffix(".partial"))
        pot.run(ns(args, pathways=args.pathways, max_steps=args.max_steps, output=tmp_out))
        Path(tmp_out).replace(args.output)
    elif args.kind == "cot":
        from baseline.cot_baseline import run as cot_run

        tmp_out = str(Path(args.output).with_suffix(".partial"))
        cot_run(ns(args, output=tmp_out))
        Path(tmp_out).replace(args.output)
    elif args.kind == "cot_mix32":
        mix32_kind(args)
    elif args.kind == "remix":
        remix_kind(args)
    else:
        single_call_kind(args)
    print(f"[gen] wrote {args.output}", flush=True)


if __name__ == "__main__":
    main()
