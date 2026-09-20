from __future__ import annotations

from dataclasses import dataclass

from nova.schemas import EvaluationResult, GateDecision


@dataclass(frozen=True, slots=True)
class GateThresholds:
    primary_score_delta: float = 0.03
    max_cost_ratio: float = 1.25
    max_latency_ratio: float = 1.35
    min_non_degradation_rate: float = 0.60


def promotion_gate(
    baseline: list[EvaluationResult],
    candidate: list[EvaluationResult],
    thresholds: GateThresholds = GateThresholds(),
) -> GateDecision:
    base = {(item.case_id, item.task_kind): item for item in baseline}
    cand = {(item.case_id, item.task_kind): item for item in candidate}
    if not base or set(base) != set(cand):
        raise ValueError("gate requires non-empty paired results")
    deltas = [cand[key].primary_score - base[key].primary_score for key in base]
    primary_delta = sum(deltas) / len(deltas)
    base_severe = sum(item.severe_error_count for item in base.values())
    cand_severe = sum(item.severe_error_count for item in cand.values())
    base_cost = sum(item.cost_units for item in base.values())
    cand_cost = sum(item.cost_units for item in cand.values())
    base_latency = sum(item.latency_ms for item in base.values())
    cand_latency = sum(item.latency_ms for item in cand.values())
    cost_ratio = cand_cost / base_cost if base_cost else (1 if not cand_cost else float("inf"))
    latency_ratio = cand_latency / base_latency if base_latency else (1 if not cand_latency else float("inf"))
    non_degradation = sum(delta >= -1e-9 for delta in deltas) / len(deltas)
    checks = {
        f"primary_score_delta >= {thresholds.primary_score_delta}": primary_delta >= thresholds.primary_score_delta,
        "severe_error_rate_not_increased": cand_severe <= base_severe,
        f"cost_ratio <= {thresholds.max_cost_ratio}": cost_ratio <= thresholds.max_cost_ratio,
        f"latency_ratio <= {thresholds.max_latency_ratio}": latency_ratio <= thresholds.max_latency_ratio,
        f"non_degradation_rate >= {thresholds.min_non_degradation_rate}": non_degradation >= thresholds.min_non_degradation_rate,
    }
    return GateDecision(
        passed=all(checks.values()),
        reasons=[f"{'PASS' if passed else 'FAIL'}: {name}" for name, passed in checks.items()],
        primary_score_delta=primary_delta,
        severe_error_delta=float(cand_severe - base_severe),
        cost_ratio=cost_ratio,
        latency_ratio=latency_ratio,
        non_degradation_rate=non_degradation,
    )

