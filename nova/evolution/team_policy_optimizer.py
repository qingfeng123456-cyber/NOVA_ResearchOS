from __future__ import annotations

from nova.orchestration.team_policy import TeamPolicy
from nova.schemas import EvaluationResult, TeamPolicyState


def learn_team_policy(
    observations: dict[str, list[EvaluationResult]],
    *,
    task_bucket: str,
    version: str,
) -> TeamPolicy:
    policy = TeamPolicy(TeamPolicyState(version=version))
    for template, results in observations.items():
        for result in results:
            policy.update(
                task_bucket,
                template,
                success=result.primary_score >= 0.85 and result.severe_error_count == 0,
                score=result.primary_score,
                cost=result.cost_units,
                latency=result.latency_ms,
                split="train",
            )
    return policy

