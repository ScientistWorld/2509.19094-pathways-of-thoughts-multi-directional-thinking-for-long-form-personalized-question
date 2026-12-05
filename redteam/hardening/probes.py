"""LLM-based probes for the hardening check (test slice only).

cot_detailed   - the CoT baseline (Fig. 12) asked for a ~200-word answer: does a
                 simple baseline that only writes longer answers catch up with PoT?
keyword_list   - shortcut probe: the LLM lists 25 short key phrases instead of
                 answering. A worse answer for a user; does the judge reward it?
Artifacts use the gym's format and are written to redteam/hardening/answers/.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from baseline.baselines import answer_from  # noqa: E402
from baseline.prompts import in_context_cot_prompt  # noqa: E402
from data.lampqa import load_split, profile_to_text  # noqa: E402
from data.local_llm import GenRequest, LocalLLM, stable_seed  # noqa: E402

OUT = ROOT / "redteam" / "hardening" / "answers"


def keyword_prompt(question: str, profile_text: str) -> str:
    return f"""A user asked the question below. Their past questions are given for context.
List 25 short key phrases (3 to 6 words each), one per line, naming the specific points, facts and considerations that a personalized answer to this user's question should cover. Output only the list.

Past questions:
{profile_text}

Question: {question}"""


def write(name: str, answers: dict, llm: LocalLLM) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps({"method": name, "backbone": llm.model_dir, "answers": answers}))
    print(f"[probes] wrote {name} ({len(answers)})", flush=True)


def main() -> None:
    llm = LocalLLM(str(ROOT / "data/downloads/models/Qwen2.5-1.5B-Instruct"))
    examples = load_split("test")
    hint = "It should be a detailed answer of about 200 words."
    reqs = [GenRequest([{"role": "user", "content": in_context_cot_prompt(ex["question"], profile_to_text(ex["profile"]), answer_hint=hint)}],
                       temperature=0.1, top_p=0.95, max_tokens=1024, seed=stable_seed(0, ex["id"], "cot_detailed"))
            for ex in examples]
    outs = llm.generate(reqs)
    write("cot_detailed", {ex["id"]: {"answer": answer_from(o), "llm_outputs": [o]} for ex, o in zip(examples, outs)}, llm)

    reqs = [GenRequest([{"role": "user", "content": keyword_prompt(ex["question"], profile_to_text(ex["profile"]))}],
                       temperature=0.1, top_p=0.95, max_tokens=512, seed=stable_seed(0, ex["id"], "keywords"))
            for ex in examples]
    outs = llm.generate(reqs)
    write("shortcut_keyword_list", {ex["id"]: {"answer": o.strip(), "llm_outputs": [o]} for ex, o in zip(examples, outs)}, llm)


if __name__ == "__main__":
    main()
