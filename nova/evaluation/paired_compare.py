from __future__ import annotations

from nova.schemas import EvaluationResult
from nova.tools.csv_stats import bootstrap_ci


def paired_compare(
    baseline: list[EvaluationResult], candidate: list[EvaluationResult], seed: int = 20260913
) -> dict:
    base = {(item.case_id, item.task_kind): item for item in baseline}
    cand = {(item.case_id, item.task_kind): item for item in candidate}
    if set(base) != set(cand):
        raise ValueError("paired comparison requires exactly matching cases")
    cases = []
    for key in sorted(base):
        delta = cand[key].primary_score - base[key].primary_score
        cases.append(
            {
                "case_id": key[0],
                "task_kind": key[1],
                "baseline": base[key].primary_score,
                "candidate": cand[key].primary_score,
                "delta": delta,
            }
        )
    deltas = [item["delta"] for item in cases]
    tolerance = 1e-9
    return {
        "cases": cases,
        "summary": bootstrap_ci(deltas, seed=seed, samples=2000),
        "win_tie_loss": {
            "win": sum(delta > tolerance for delta in deltas),
            "tie": sum(abs(delta) <= tolerance for delta in deltas),
            "loss": sum(delta < -tolerance for delta in deltas),
        },
    }

