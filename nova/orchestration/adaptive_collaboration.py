"""Observable, within-mission review escalation for literature audits.

The decision deliberately cannot see benchmark answers or evaluator outputs.  In
fixture mode, passage relations are input annotations, not model predictions.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from nova.schemas.research import ResearchBlackboard
from nova.schemas.task import StrictModel, TaskSpec


ReviewStrategy = Literal["static", "risk", "always", "never"]


class ReviewDecision(StrictModel):
    strategy: ReviewStrategy
    activate: bool
    risk_score: float = Field(ge=0, le=1)
    threshold: float = Field(ge=0, le=1)
    signals: list[str]
    reason: str
    budget_sufficient: bool


def assess_review(
    state: ResearchBlackboard,
    task: TaskSpec,
    *,
    strategy: ReviewStrategy,
    threshold: float,
    remaining_budget: float,
    reviewer_cost: float,
) -> ReviewDecision:
    if not 0 <= threshold <= 1:
        raise ValueError("review threshold must be in [0, 1]")
    if reviewer_cost < 0:
        raise ValueError("reviewer cost must be non-negative")
    spans = {span.evidence_id: span for paper in state.papers.values() for span in paper.passages}
    signals: list[str] = []
    score = 0.0
    for claim in state.claims.values():
        if not claim.supporting_evidence:
            signals.append(f"missing_support:{claim.claim_id}")
            score = max(score, 0.55)
        if claim.confidence < 0.5:
            signals.append(f"low_confidence:{claim.claim_id}")
            score = max(score, 0.35)
    # target_claims are user-supplied citation links.  Never inspect materials.gold.
    for target in task.materials.get("target_claims", []):
        claim_id = target.get("claim_id")
        if claim_id not in state.claims:
            continue
        claim = state.claims[claim_id]
        for evidence_id in target.get("evidence_ids", []):
            span = spans.get(evidence_id)
            if span is None:
                continue
            if span.relation == "contradicts" and evidence_id not in claim.contradicting_evidence:
                signals.append(f"unresolved_conflict:{claim_id}:{evidence_id}")
                score = max(score, 0.85)
            elif span.relation == "insufficient" and not claim.supporting_evidence:
                signals.append(f"weak_citation:{claim_id}:{evidence_id}")
                score = max(score, 0.45)
    budget_sufficient = remaining_budget >= reviewer_cost
    requested = strategy == "always" or (strategy == "risk" and score >= threshold)
    activate = requested and budget_sufficient
    if not budget_sufficient and requested:
        reason = "risk warrants review, but the remaining budget is insufficient"
    elif activate:
        reason = "observable evidence risk triggers independent reviewer"
    else:
        reason = "review omitted by frozen collaboration policy"
    return ReviewDecision(
        strategy=strategy,
        activate=activate,
        risk_score=score,
        threshold=threshold,
        signals=sorted(set(signals)),
        reason=reason,
        budget_sufficient=budget_sufficient,
    )
