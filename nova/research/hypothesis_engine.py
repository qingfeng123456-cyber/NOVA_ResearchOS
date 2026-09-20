from __future__ import annotations

from nova.schemas import HypothesisRecord


REQUIRED_FIELDS = (
    "prior_work",
    "research_gap",
    "novelty_risk",
    "falsification_criterion",
    "minimal_experiment",
    "expected_observation",
    "failure_condition",
)


def validate_hypothesis_completeness(hypothesis: HypothesisRecord) -> list[str]:
    return [name for name in REQUIRED_FIELDS if not getattr(hypothesis, name)]

