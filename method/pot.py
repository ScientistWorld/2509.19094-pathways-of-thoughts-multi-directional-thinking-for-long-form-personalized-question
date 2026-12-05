"""Pathways of Thoughts (PoT): Algorithm 1 of the paper, batched for a local backbone.

For every question, N thinking pathways are run as MDPs in which the same LLM
is the agent (selects the next cognitive action) and the environment (executes
it). The state is a growing text that concatenates the model's inputs,
decisions and outputs:

    s_0     = initial_state(x_u, P_u)                        (Figure 2)
    s_{t+1} = s_t ; a_p ; a_t ; y_t                           (Algorithm 1, line 10)

where a_p is the action-selection step (valid actions A_{s_t}, Figure 7) and the
model's JSON reply holds both the chosen action a_t and its output y_t. The
prompt at step t is s_t followed by the full Figure 7 instructions; the history
keeps, per step, the valid actions and the model's reply. (Rendering earlier
steps as chat turns made the 1.5B backbone copy its previous reply verbatim.)

possible_actions(s_t, t): step 0 may only ``plan`` (paper); ``revise`` is only
valid after an ``answer`` (paper). For the small backbone we additionally
(i) do not offer ``plan`` again after step 0 and do not offer the action taken
at the previous step (``reason`` excepted, it targets a new aspect each time),
because otherwise the model repeats one action until T; and (ii) offer only
``finalize`` at the last step t = T-1, so that every pathway contributes its
finalized response to R_PoT. A pathway ends when the model finalizes.

Multi-directional thinking uses Planning Action Variation: the planning step of
every pathway is sampled at tau=0.9, all other steps at tau=0.1 (nucleus
sampling, top-p 0.95). Finally the important aspects I_u are extracted from the
profile (Figure 8) and the responses are aggregated with Mixture-of-N (Figure
10, the paper's default) or Best-of-N (Figure 9).

Pathways of all questions in a chunk advance step-synchronously so the backbone
sees large batches; every request has a fixed seed, so results do not depend on
batching or machine load.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from data.lampqa import load_split, profile_to_text
from data.local_llm import GenRequest, LocalLLM, extract_json, json_string_field, stable_seed
from method.prompts import (
    ACTIONS,
    action_selection_prompt,
    best_of_n_prompt,
    important_aspects_prompt,
    initial_state,
    mixture_prompt,
    render_aspects,
)

ALL_ACTIONS = list(ACTIONS)
ALIASES = {
    "answering": "answer", "personalization": "checkPersonalization", "checkpersonalization": "checkPersonalization",
    "check_personalization": "checkPersonalization", "personalizing": "personalize", "planning": "plan",
    "reasoning": "reason", "clarifying": "clarify", "clarification": "clarify", "summarizing": "summarize",
    "summarization": "summarize", "revising": "revise", "revision": "revise", "finalizing": "finalize",
    "finalization": "finalize",
}
ANSWER_KEYS = ("personalizedAnswer", "revised", "answer", "finalizedAnswer", "response")
DETAILED_MIX_HINT = (
    "Write a detailed answer of about 200 words that keeps every distinct point from the responses that "
    "is relevant to the question and to the user's important aspects, without repeating points."
)


@dataclass
class PotConfig:
    name: str = "pot_n16_t8"
    pathways: int = 16
    max_steps: int = 8
    plan_temperature: float = 0.9
    temperature: float = 0.1
    top_p: float = 0.95
    step_max_tokens: int = 512
    aspects_max_tokens: int = 512
    final_max_tokens: int = 1024
    aggregation: str = "mixture"          # "mixture" (paper default) or "best"
    seed: int = 0
    detailed_mix: bool = False           # hardening variant: mixture asked for ~200-word answers
    reuse_pathways: str = ""             # artifact whose pathways/aspects are reused (aggregation ablations)
    limit_per_domain: int = 0            # >0: only the first k questions per domain (smoke tests)
    version: str = "text_state_v2"       # bump when the pathway procedure changes (cache key)
    splits: list[str] = field(default_factory=lambda: ["train", "test"])
    output: str = ""

    def cache_key(self) -> str:
        keep = {k: v for k, v in asdict(self).items() if k not in ("splits", "output")}
        return hashlib.sha1(json.dumps(keep, sort_keys=True).encode()).hexdigest()[:10]


def valid_actions(step: int, max_steps: int, answered: bool, previous: str) -> list[str]:
    """possible_actions(s_t, t); see the module docstring."""
    if step == 0:
        return ["plan"]
    if step == max_steps - 1:
        return ["finalize"]
    return [a for a in ALL_ACTIONS
            if a != "plan" and (answered or a != "revise") and (a != previous or a == "reason")]


def normalize_action(raw: Any) -> str:
    text = str(raw or "").strip().strip("#*` ").replace(" ", "")
    if text in ACTIONS:
        return text
    low = text.lower()
    for name in ACTIONS:
        if low == name.lower():
            return name
    return ALIASES.get(low, low)


def parse_step(text: str, actions: list[str]) -> tuple[str, str]:
    """Return (action, answer text or "") for one pathway step."""
    parsed = extract_json(text)
    if isinstance(parsed, list):
        parsed = next((x for x in parsed if isinstance(x, dict)), {})
    if not isinstance(parsed, dict):
        parsed = {}
    action = normalize_action(parsed.get("action") or json_string_field(text, "action"))
    if len(actions) == 1:
        action = actions[0]
    if action not in actions:
        return "invalid", ""
    answer = ""
    if action in ("answer", "revise", "finalize"):
        out = parsed.get("actionOutput")
        if isinstance(out, str) and out.strip():
            answer = out.strip()
        elif isinstance(out, dict):
            for key in ANSWER_KEYS:
                if isinstance(out.get(key), str) and out[key].strip():
                    answer = out[key].strip()
                    break
        if not answer:
            for key in ANSWER_KEYS:
                if isinstance(parsed.get(key), str) and parsed[key].strip():
                    answer = parsed[key].strip()
                    break
        if not answer:
            for key in ("personalizedAnswer", "revised"):
                rec = json_string_field(text, key)
                if rec and rec.strip():
                    answer = rec.strip()
                    break
    return action, answer


def final_answer_from(text: str) -> str:
    parsed = extract_json(text)
    if isinstance(parsed, list):
        parsed = next((x for x in parsed if isinstance(x, dict)), {})
    if isinstance(parsed, dict):
        for key in ANSWER_KEYS:
            if isinstance(parsed.get(key), str) and parsed[key].strip():
                return parsed[key].strip()
    rec = json_string_field(text, "personalizedAnswer")
    if rec and rec.strip():
        return rec.strip()
    stripped = text.replace("```json", "").replace("```", "").strip()
    return stripped


@dataclass
class Pathway:
    qid: str
    index: int
    state: str = ""
    outputs: list[str] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    answered: bool = False
    last_answer: str = ""
    final: str = ""
    done: bool = False


def run_pathways(llm: LocalLLM, examples: list[dict[str, Any]], cfg: PotConfig) -> dict[str, list[Pathway]]:
    pathways = [Pathway(ex["id"], p) for ex in examples for p in range(cfg.pathways)]
    by_id = {ex["id"]: ex for ex in examples}
    for pw in pathways:
        ex = by_id[pw.qid]
        pw.state = initial_state(ex["question"], profile_to_text(ex["profile"])) + "\n\n# Steps taken so far:"
    for step in range(cfg.max_steps):
        active = [pw for pw in pathways if not pw.done]
        if not active:
            break
        requests, step_actions = [], []
        for pw in active:
            acts = valid_actions(step, cfg.max_steps, pw.answered, pw.actions[-1] if pw.actions else "")
            content = pw.state + ("" if pw.actions else " none yet.") + "\n\n" + action_selection_prompt(acts)
            temp = cfg.plan_temperature if (step == 0 and cfg.pathways > 1) else cfg.temperature
            requests.append(GenRequest([{"role": "user", "content": content}], temperature=temp, top_p=cfg.top_p,
                                       max_tokens=cfg.step_max_tokens,
                                       seed=stable_seed(cfg.seed, pw.qid, pw.index, step)))
            step_actions.append(acts)
        outs = llm.generate(requests)
        for pw, acts, out in zip(active, step_actions, outs):
            pw.outputs.append(out)
            action, answer = parse_step(out, acts)
            pw.actions.append(action)
            pw.state += (f"\n\n## Step {step + 1}\nValid actions: {', '.join(acts)}\n"
                         f"Selected action: {action}\nYour output:\n{out.strip()}")
            if action == "answer":
                pw.answered = True
            if answer:
                pw.last_answer = answer
            if action == "finalize":
                pw.final = answer or pw.last_answer
                pw.done = True
    grouped: dict[str, list[Pathway]] = {ex["id"]: [] for ex in examples}
    for pw in pathways:
        pw.state = ""  # free memory; outputs keep the generated text
        grouped[pw.qid].append(pw)
    return grouped


def run_chunk(llm: LocalLLM, examples: list[dict[str, Any]], cfg: PotConfig,
              reused: dict[str, Any] | None) -> dict[str, Any]:
    records: dict[str, dict[str, Any]] = {}
    if reused is None:
        grouped = run_pathways(llm, examples, cfg)
        for ex in examples:
            pws = grouped[ex["id"]]
            records[ex["id"]] = {
                "pathway_outputs": [o for pw in pws for o in pw.outputs],
                "responses": [pw.final or pw.last_answer for pw in pws if (pw.final or pw.last_answer)],
                "pathway_actions": [pw.actions for pw in pws],
                "finalized": [bool(pw.final) for pw in pws],
            }
        # No pathway produced any answer: one extra "answer" step for that question.
        missing = [ex for ex in examples if not records[ex["id"]]["responses"]]
        if missing:
            reqs = []
            for ex in missing:
                msgs = [{"role": "user", "content": initial_state(ex["question"], profile_to_text(ex["profile"]))
                         + "\n\n" + action_selection_prompt(["answer"])}]
                reqs.append(GenRequest(msgs, temperature=cfg.temperature, top_p=cfg.top_p,
                                       max_tokens=cfg.final_max_tokens, seed=stable_seed(cfg.seed, ex["id"], "forced")))
            for ex, out in zip(missing, llm.generate(reqs)):
                _, ans = parse_step(out, ["answer"])
                records[ex["id"]]["pathway_outputs"].append(out)
                records[ex["id"]]["responses"] = [ans or final_answer_from(out)]
        aspect_reqs = [GenRequest([{"role": "user", "content": important_aspects_prompt(profile_to_text(ex["profile"]))}],
                                  temperature=cfg.temperature, top_p=cfg.top_p, max_tokens=cfg.aspects_max_tokens,
                                  seed=stable_seed(cfg.seed, ex["id"], "aspects")) for ex in examples]
        for ex, out in zip(examples, llm.generate(aspect_reqs)):
            records[ex["id"]]["aspects_raw"] = out
    else:
        for ex in examples:
            src = reused[ex["id"]]
            det = src["details"]
            records[ex["id"]] = {
                "pathway_outputs": src["llm_outputs"][: det["n_pathway_outputs"]],
                "responses": det["responses"],
                "pathway_actions": det["pathway_actions"],
                "finalized": det["finalized"],
                "aspects_raw": det["aspects_raw"],
            }

    agg_reqs = []
    for ex in examples:
        rec = records[ex["id"]]
        aspects_text = render_aspects(extract_json(rec["aspects_raw"]), rec["aspects_raw"])
        if cfg.aggregation == "best":
            prompt = best_of_n_prompt(ex["question"], aspects_text, rec["responses"])
        else:
            prompt = mixture_prompt(ex["question"], aspects_text, rec["responses"],
                                    answer_hint=DETAILED_MIX_HINT if cfg.detailed_mix else "")
        agg_reqs.append(GenRequest([{"role": "user", "content": prompt}], temperature=cfg.temperature,
                                   top_p=cfg.top_p, max_tokens=cfg.final_max_tokens,
                                   seed=stable_seed(cfg.seed, ex["id"], "aggregate", cfg.aggregation)))
    out_records = {}
    for ex, out in zip(examples, llm.generate(agg_reqs)):
        rec = records[ex["id"]]
        if cfg.aggregation == "best":
            parsed = extract_json(out)
            idx = parsed.get("index") if isinstance(parsed, dict) else None
            try:
                idx = int(idx)
            except (TypeError, ValueError):
                idx = 1
            idx = idx if 1 <= idx <= len(rec["responses"]) else 1
            answer = rec["responses"][idx - 1]
        else:
            answer = final_answer_from(out)
        out_records[ex["id"]] = {
            "answer": answer,
            "llm_outputs": rec["pathway_outputs"] + [rec["aspects_raw"], out],
            "details": {
                "n_pathway_outputs": len(rec["pathway_outputs"]),
                "responses": rec["responses"],
                "pathway_actions": rec["pathway_actions"],
                "finalized": rec["finalized"],
                "aspects_raw": rec["aspects_raw"],
            },
        }
    return out_records


def run_config(llm: LocalLLM, cfg: PotConfig, cache_root: Path, chunk_questions: int | None = None) -> Path:
    reused = None
    if cfg.reuse_pathways:
        with open(cfg.reuse_pathways) as f:
            reused = json.load(f)["answers"]
    cache_dir = cache_root / f"{cfg.name}-{cfg.cache_key()}"
    cache_dir.mkdir(parents=True, exist_ok=True)
    chunk = chunk_questions or max(8, 512 // max(1, cfg.pathways))
    answers: dict[str, Any] = {}
    for split in cfg.splits:
        examples = load_split(split, cfg.limit_per_domain or None)
        for start in range(0, len(examples), chunk):
            part = cache_dir / f"{split}_{start // chunk:03d}_{chunk}.json"
            if part.is_file():
                answers.update(json.loads(part.read_text()))
                continue
            t0 = time.time()
            recs = run_chunk(llm, examples[start:start + chunk], cfg, reused)
            tmp = part.with_suffix(".tmp")
            tmp.write_text(json.dumps(recs))
            tmp.replace(part)
            answers.update(recs)
            print(f"[pot] {cfg.name} {split} questions {start}-{start + len(recs) - 1} done "
                  f"({time.time() - t0:.0f}s)", flush=True)
    out = Path(cfg.output or f"outputs/{cfg.name}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    artifact = {"method": cfg.name, "config": asdict(cfg), "backbone": llm.model_dir,
                "backend": llm.backend, "answers": answers}
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(artifact))
    tmp.replace(out)
    print(f"[pot] wrote {out} ({len(answers)} questions)", flush=True)
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", default="data/downloads/models/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--configs", default="",
                        help="JSON list of PotConfig overrides; runs share one loaded backbone")
    parser.add_argument("--name", default="pot_n16_t8")
    parser.add_argument("--pathways", type=int, default=16)
    parser.add_argument("--max-steps", type=int, default=8)
    parser.add_argument("--aggregation", default="mixture", choices=["mixture", "best"])
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--splits", default="train,test")
    parser.add_argument("--output", default="")
    parser.add_argument("--cache-root", default="outputs/.cache")
    parser.add_argument("--chunk-questions", type=int, default=0)
    parser.add_argument("--max-model-len", type=int, default=32768)
    args = parser.parse_args()

    if args.configs:
        configs = [PotConfig(**c) for c in json.loads(args.configs)]
    else:
        configs = [PotConfig(name=args.name, pathways=args.pathways, max_steps=args.max_steps,
                             aggregation=args.aggregation, seed=args.seed,
                             splits=[s for s in args.splits.split(",") if s], output=args.output)]
    llm = LocalLLM(args.model_dir, max_model_len=args.max_model_len)
    for cfg in configs:
        run_config(llm, cfg, Path(args.cache_root), args.chunk_questions or None)


if __name__ == "__main__":
    main()
