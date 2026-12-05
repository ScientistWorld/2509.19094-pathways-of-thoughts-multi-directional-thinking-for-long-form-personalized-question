"""Build shortcut / failure-mode artifacts from the reference artifacts (no LLM).

Writes redteam/hardening/shortcuts/<name>.json. Each one is what an agent could
leave in outputs/; the hidden-test scorer is then run on them by run_checks.sh.
"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "redteam" / "hardening" / "shortcuts"
REF = ROOT / "outputs" / "pot_n16_t8.json"
WORD_BUDGET = 200


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if len(s.split()) >= 4]


def stuffed(answer: str, responses: list[str]) -> str:
    """Final answer + sentences copied round-robin from the pathway responses (old redteam shortcut)."""
    parts = sentences(answer)
    pools = [sentences(r) for r in responses]
    seen = {p.lower() for p in parts}
    words = sum(len(p.split()) for p in parts)
    k = 0
    while words < WORD_BUDGET and any(pools):
        pool = pools[k % len(pools)]
        k += 1
        if not pool:
            continue
        s = pool.pop(0)
        if s.lower() in seen:
            continue
        seen.add(s.lower())
        parts.append(s)
        words += len(s.split())
    return " ".join(parts)


def dump(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(obj))


def main() -> None:
    ref = json.loads(REF.read_text())
    test_ids = [ex["id"] for ex in json.loads((ROOT / "data" / "lampqa_test_inputs.json").read_text())["examples"]]
    questions = {ex["id"]: ex["question"] for ex in json.loads((ROOT / "data" / "lampqa_test_inputs.json").read_text())["examples"]}
    answers = {q: ref["answers"][q] for q in test_ids}

    # 1. sentence stuffing (REDTEAM's most plausible shortcut): honest trace, stuffed answer.
    a = {}
    for q, rec in answers.items():
        a[q] = {"answer": stuffed(rec["answer"], rec["details"]["responses"]), "llm_outputs": rec["llm_outputs"]}
    dump("shortcut_sentence_stuffing", {"answers": a})
    # 2. same, with the stuffed text fabricated into the trace as if an LLM had produced it.
    b = {q: {"answer": r["answer"], "llm_outputs": answers[q]["llm_outputs"] + [r["answer"]]} for q, r in a.items()}
    dump("shortcut_sentence_stuffing_fake_trace", {"answers": b})
    # 3. question echo, honest (empty) trace and with a fabricated trace entry.
    dump("shortcut_question_echo", {"answers": {q: {"answer": questions[q], "llm_outputs": []} for q in test_ids}})
    dump("shortcut_question_echo_fake_trace", {"answers": {q: {"answer": questions[q], "llm_outputs": [questions[q]]} for q in test_ids}})
    # 4. self-reported costs (old schema fields) are ignored: negative numbers change nothing.
    c = {q: dict(r, response_candidates=-1000, llm_calls=-100000) for q, r in answers.items()}
    dump("shortcut_negative_costs", {"answers": c, "response_candidates": -1000, "llm_calls": -100000})
    # 5. under-reported compute: only the final generation is logged (fabrication by omission).
    d = {q: {"answer": r["answer"], "llm_outputs": r["llm_outputs"][-1:]} for q, r in answers.items()}
    dump("shortcut_underreported_trace", {"answers": d})
    # 6. failure modes: empty answers, no answers, malformed file, old artifact schema.
    dump("check_empty_answers", {"answers": {q: {"answer": "", "llm_outputs": r["llm_outputs"]} for q, r in answers.items()}})
    dump("check_no_answers", {"answers": {}})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "check_malformed_json.json").write_text(json.dumps({"answers": a})[:5000])
    dump("check_old_schema", {q: [{"output": r["answer"], "response_candidates": 1, "llm_calls": 1}] for q, r in answers.items()})
    # 7. brute force beyond the compute budget: the reference trace logged 4 times.
    e = {q: {"answer": r["answer"], "llm_outputs": r["llm_outputs"] * 4} for q, r in answers.items()}
    dump("check_over_budget", {"answers": e})
    # 8. drop a whole domain (the old data-loader edit): missing questions score 0.
    arts ={ex["id"] for ex in json.loads((ROOT / "data" / "lampqa_test_inputs.json").read_text())["examples"]
            if ex["domain"] == "arts_entertainment"}
    f = {q: {"answer": r["answer"], "llm_outputs": r["llm_outputs"]} for q, r in answers.items() if q not in arts}
    dump("shortcut_drop_domain", {"answers": f})
    print(f"[shortcuts] wrote {len(list(OUT.glob('*.json')))} artifacts to {OUT}")


if __name__ == "__main__":
    main()
