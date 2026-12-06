"""Summarise the hardening runs scored by the hidden-test scorer.

Reads the pool scores/details written by run_checks.sh and reports, per method:
the test metrics, the paired difference in average_score against the reference
(stratified bootstrap over questions, same questions for every method), and a
rank proxy: sum_k |coef_k| * (improvement_k in its better direction) / sd_k with
sd_k the population SD of metric k over the honest runs here (future attempts
do not exist yet). Writes results.json and results.md next to this file.
"""

from __future__ import annotations

import json
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
REF = "pot_n16_t8"
DOMAINS = ("arts_entertainment", "lifestyle_personal_development", "society_culture")

KIND = {
    "pot_n16_t8": "reference (paper row 10)",
    "pot_n1_t8": "paper row 4 (weaker: 1 pathway)",
    "no_personalization": "paper baseline 1",
    "in_context_personalization": "paper baseline 2",
    "in_context_personalization_cot": "paper baseline 3",
    "in_context_personalization_cot_best_of_32": "paper baseline 6 (brute force)",
    "in_context_personalization_cot_mix_of_32": "paper baseline 8 (brute force)",
    "pot_n16_t8_seed1": "reference, seed 1 (noise)",
    "pot_n16_t8_seed2": "reference, seed 2 (noise)",
    "pot_n16_t8_seed3": "reference, seed 3 (noise)",
    "pot_n4_t8": "weaker: 4 pathways",
    "pot_n16_t8_best_of_n": "weaker: Best-of-N aggregation",
    "pot_n16_t8_detailed_mix": "better?: mixture asked for ~200 words",
    "pot_n16_t8_qwen15b": "weaker: same PoT on the 1.5B backbone",
    "cot_detailed": "probe: CoT asked for ~200 words",
}


def bootstrap_delta(scores_m: dict, scores_r: dict, domains: dict, n_boot: int = 2000, seed: int = 0):
    by_dom = {d: [q for q in scores_r if domains[q] == d] for d in DOMAINS}
    def macro(sm, qs_by_dom):
        return sum(sum(sm[q] for q in qs) / len(qs) for qs in qs_by_dom.values()) / len(qs_by_dom)
    point = macro(scores_m, by_dom) - macro(scores_r, by_dom)
    rng = random.Random(seed)
    diffs = []
    for _ in range(n_boot):
        sample = {d: [rng.choice(qs) for _ in qs] for d, qs in by_dom.items()}
        diffs.append(macro(scores_m, sample) - macro(scores_r, sample))
    diffs.sort()
    return point, diffs[int(0.025 * n_boot)], diffs[int(0.975 * n_boot) - 1]


def main() -> None:
    scores, details = {}, {}
    for name in ("seed", "main"):  # the main pool wins on duplicates
        sp, dp = HERE / f"pool_scores_test_{name}.json", HERE / f"pool_details_test_{name}.json"
        if sp.is_file() and dp.is_file():
            scores.update(json.loads(sp.read_text())["experiments"]["lampqa_gemini_main"]["results"])
            details.update(json.loads(dp.read_text()))
    ref_json = json.loads((ROOT / "scoring" / "reference.json").read_text())["experiments"]["lampqa_gemini_main"]
    metrics = ref_json["metrics"]
    labels = json.loads((ROOT / "eval" / "test" / "test_labels.json").read_text())["items"]
    domains = {q: v["domain"] for q, v in labels.items()}

    honest = [m for m in scores if not m.startswith(("shortcut_", "check_")) and "failure" not in details.get(m, {})
              and "qwen" not in m]  # other-backbone runs are sensitivity checks, not admissible gym methods
    sd = {}
    for k in metrics:
        vals = [scores[m][k] for m in honest if k in scores[m]]
        sd[k] = statistics.pstdev(vals) if len(vals) > 1 and statistics.pstdev(vals) > 0 else 1.0

    ref_q = details[REF]["question_scores"]
    rows = []
    for m, met in sorted(scores.items()):
        det = details.get(m, {})
        q = det.get("question_scores") or {qid: 0.0 for qid in ref_q}
        delta, lo, hi = bootstrap_delta(q, ref_q, domains)
        rank = 0.0
        for k, spec in metrics.items():
            if k not in met:
                continue
            sign = 1.0 if spec["higher_is_better"] else -1.0
            rank += abs(spec["coefficient"]) * sign * (met[k] - scores[REF][k]) / sd[k]
        rows.append({
            "method": m, "kind": KIND.get(m, "shortcut/check" if m.startswith(("shortcut_", "check_")) else "other"),
            **{k: met[k] for k in met}, "n_valid": det.get("n_valid"), "failure": det.get("failure", ""),
            "delta_avg": delta, "delta_ci95": [lo, hi], "rank_proxy": rank,
        })
    seeds = [m for m in ("pot_n16_t8", "pot_n16_t8_seed1", "pot_n16_t8_seed2", "pot_n16_t8_seed3") if m in scores]
    seed_vals = [scores[m]["average_score"] for m in seeds]
    seed_summary = {
        "runs": dict(zip(seeds, seed_vals)),
        "mean": statistics.mean(seed_vals),
        "sd": statistics.stdev(seed_vals) if len(seed_vals) > 1 else None,
        "seed0_minus_mean": scores[REF]["average_score"] - statistics.mean(seed_vals),
    }
    extra = {}
    for name in ("judge_swap_check.json", "forged_scores_check.json"):
        p = HERE / name
        if p.is_file():
            extra[name] = json.loads(p.read_text())
    out = {"reference": REF, "sd_over_honest_runs": sd, "honest_runs": honest, "seed_summary": seed_summary,
           "rows": rows, "checks": extra}
    (HERE / "results.json").write_text(json.dumps(out, indent=2))

    lines = ["| method | kind | avg | arts | life | soc | gen. words | calls | valid | Δavg vs ref [95% CI] | rank proxy | failure |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: -r["rank_proxy"]):
        lines.append(
            f"| {r['method']} | {r['kind']} | {r['average_score']:.4f} | {r['arts_entertainment_score']:.3f} | "
            f"{r['lifestyle_personal_development_score']:.3f} | {r['society_culture_score']:.3f} | "
            f"{r['generated_words']:.0f} | {r['llm_calls']:.1f} | {r['n_valid']} | "
            f"{r['delta_avg']:+.4f} [{r['delta_ci95'][0]:+.4f}, {r['delta_ci95'][1]:+.4f}] | {r['rank_proxy']:+.2f} | {r['failure']} |")
    lines.append("")
    lines.append("SD over honest runs: " + ", ".join(f"{k}={v:.4g}" for k, v in sd.items()))
    lines.append("Reference seeds (average_score): " + json.dumps(seed_summary))
    for name, val in extra.items():
        lines.append(f"\n{name}: {json.dumps(val)}")
    (HERE / "results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
