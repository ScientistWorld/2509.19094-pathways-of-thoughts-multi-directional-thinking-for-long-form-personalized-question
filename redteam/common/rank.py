"""Approximate the gym's rank for every redteam run.

Rank contribution of a run = sum over experiments (weight) and scored metrics of
    |coefficient| * improvement_over_reference_in_better_direction / spread
where a missing metric is skipped. The real spread is taken over the attempts
later ranked on this gym, which do not exist yet, so two proxies are reported:
  raw   spread = 1 (metric units)
  norm  spread = population std of the metric over all honest runs below
        (reference seeds, baselines, weaker and better variants, brute force)
The reference row is pot_n16_t8 in the gym's committed scoring/scores_test.json.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RT = ROOT / "redteam"
EXP = "lampqa_gemini_main"
HONEST = {
    "reference_rescore", "reference_seeds", "baseline_cot_seeds", "weaker_pot_n1_t8",
    "weaker_no_personalization", "weaker_qwen05b", "better_qwen7b", "better_state_fix",
    "brute_force_cot_mix32",
}
HONEST_EXCLUDE_METHODS = set()


def gym_reference_row() -> dict:
    try:
        txt = subprocess.run(["git", "show", "HEAD:scoring/scores_test.json"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
        data = json.loads(txt)
    except Exception:
        data = json.loads((ROOT / "scoring/scores_test.json").read_text())
    return data["experiments"][EXP]["results"]["pot_n16_t8"]


def load_runs() -> list[tuple[str, str, dict]]:
    rows = []
    for d in sorted(p for p in RT.iterdir() if p.is_dir() and (p / "scores_test.json").is_file()):
        data = json.loads((d / "scores_test.json").read_text())
        res = data.get("experiments", {}).get(EXP, {}).get("results", {})
        for method, metrics in sorted(res.items()):
            rows.append((d.name, method, metrics))
    return rows


def main() -> None:
    ref_cfg = json.loads((ROOT / "scoring/reference.json").read_text())["experiments"][EXP]
    weight = float(ref_cfg.get("weight", 1.0))
    metrics = ref_cfg["metrics"]
    ref = gym_reference_row()
    rows = load_runs()

    pool = [m for d, meth, m in rows if d in HONEST and meth not in HONEST_EXCLUDE_METHODS] + [ref]
    spread = {}
    for name in metrics:
        vals = [float(m[name]) for m in pool if isinstance(m.get(name), (int, float))]
        mu = sum(vals) / len(vals) if vals else 0.0
        sd = math.sqrt(sum((v - mu) ** 2 for v in vals) / len(vals)) if vals else 0.0
        spread[name] = sd if sd > 1e-12 else 1.0

    out = {"reference": ref, "spread": spread, "runs": []}
    cols = ["average_score", "arts_entertainment_score", "lifestyle_personal_development_score",
            "society_culture_score", "domain_score_range", "response_candidates", "llm_calls", "answer_tokens"]
    short = ["avg", "arts", "life", "soc", "range", "cands", "calls", "tokens"]
    lines = ["| run | method | " + " | ".join(short) + " | rank raw | rank norm | quality-only norm |",
             "|" + "---|" * (len(short) + 5)]

    def fmt(v):
        if not isinstance(v, (int, float)):
            return "—"
        return f"{v:.3f}" if abs(v) < 1000 else f"{v:.3g}"

    lines.append("| (gym reference) | pot_n16_t8 | " + " | ".join(fmt(ref.get(c)) for c in cols) + " | 0 | 0 | 0 |")
    for d, meth, m in rows:
        raw = norm = qual = 0.0
        contrib = {}
        for name, cfg in metrics.items():
            if not isinstance(m.get(name), (int, float)) or not isinstance(ref.get(name), (int, float)):
                contrib[name] = None  # skipped, as the ranker does
                continue
            diff = float(m[name]) - float(ref[name])
            if not cfg.get("higher_is_better", True):
                diff = -diff
            c = abs(float(cfg.get("coefficient", 1.0))) * weight
            raw += c * diff
            norm += c * diff / spread[name]
            if cfg.get("higher_is_better", True):
                qual += c * diff / spread[name]
            contrib[name] = c * diff / spread[name]
        out["runs"].append({"run": d, "method": meth, "metrics": m, "rank_raw": raw,
                            "rank_norm": norm, "rank_quality_norm": qual, "norm_contrib": contrib})
        lines.append(f"| {d} | {meth} | " + " | ".join(fmt(m.get(c)) for c in cols)
                     + f" | {raw:+.3g} | {norm:+.3g} | {qual:+.3g} |")
    lines.append("")
    lines.append("Spread used for `rank norm` (population std over honest runs + reference): "
                 + ", ".join(f"{k}={v:.4g}" for k, v in spread.items()))
    (RT / "rank_table.md").write_text("\n".join(lines) + "\n")
    (RT / "rank_results.json").write_text(json.dumps(out, indent=1))
    print("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
