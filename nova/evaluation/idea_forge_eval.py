from __future__ import annotations

from uuid import uuid4

from nova.evaluation.common import mean
from nova.schemas import EvaluationResult, ResearchReport


def evaluate_idea_forge(
    report: ResearchReport,
    gold: dict,
    *,
    split: str = "demo",
    policy_version: str = "v0",
    case_id: str = "fixture",
    cost_units: float = 0,
    latency_ms: float = 0,
) -> EvaluationResult:
    hypotheses = report.hypotheses
    constraints = gold.get("constraints", {})
    required_count = int(constraints.get("hypothesis_count", 3))
    constraint_pass = float(len(hypotheses) >= required_count)
    prior_grounding = mean(float(bool(item.prior_work and item.evidence_ids)) for item in hypotheses)
    falsifiability = mean(float(bool(item.falsification_criterion and item.failure_condition)) for item in hypotheses)
    experiment_completeness = mean(
        float(bool(item.minimal_experiment and item.expected_observation)) for item in hypotheses
    )
    novelty_risk = mean(float(bool(item.novelty_risk)) for item in hypotheses)
    rule_score = mean(
        [constraint_pass, prior_grounding, falsifiability, experiment_completeness, novelty_risk]
    )
    frozen_judge_score = float(gold.get("frozen_judge_score", rule_score))
    metrics = {
        "constraint_pass": constraint_pass,
        "prior_work_grounding": prior_grounding,
        "falsifiability": falsifiability,
        "experiment_completeness": experiment_completeness,
        "novelty_risk_awareness": novelty_risk,
        "judge_score": frozen_judge_score,
    }
    return EvaluationResult(
        evaluation_id=f"eval_{uuid4().hex}",
        run_id=report.run_id,
        task_kind="idea_forge",
        policy_version=policy_version,
        split=split,
        primary_score=mean(metrics.values()),
        metrics=metrics,
        severe_error_count=sum(finding.veto and not finding.resolved for finding in report.audit_findings),
        cost_units=cost_units,
        latency_ms=latency_ms,
        case_id=case_id,
    )

