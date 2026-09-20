from __future__ import annotations

from nova.schemas import HypothesisRecord


def build_novelty_matrix(hypotheses: list[HypothesisRecord]) -> list[dict]:
    return [
        {
            "hypothesis_id": item.hypothesis_id,
            "prior_work": item.prior_work,
            "gap": item.research_gap,
            "novelty_risk": item.novelty_risk,
            "falsification_criterion": item.falsification_criterion,
            "minimal_experiment": item.minimal_experiment,
            "expected_observation": item.expected_observation,
            "failure_condition": item.failure_condition,
        }
        for item in hypotheses
    ]

