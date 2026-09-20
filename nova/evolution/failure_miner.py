from __future__ import annotations

from uuid import uuid4

from nova.schemas import EvaluationResult, FailureRecord


METRIC_FAILURES = {
    "contradiction_recall": ("contradiction_missed", "literature_scout", "tool_ordering"),
    "citation_precision": ("citation_scope_mismatch", "literature_scout", "prompt"),
    "severe_issue_recall": ("experiment_issue_missed", "data_analyst", "tool_ordering"),
    "prior_work_grounding": ("novelty_grounding_missing", "hypothesis", "prompt"),
    "constraint_pass": ("proposal_constraint_violation", "experiment_architect", "prompt"),
}


def mine_failures(result: EvaluationResult, task_bucket: str) -> list[FailureRecord]:
    if result.split == "test":
        raise PermissionError("test results cannot feed Evolution Memory")
    failures: list[FailureRecord] = []
    for metric, (code, role, attribution) in METRIC_FAILURES.items():
        value = result.metrics.get(metric)
        if value is not None and value < 0.999:
            failures.append(
                FailureRecord(
                    failure_id=f"failure_{uuid4().hex}",
                    run_id=result.run_id,
                    failure_code=code,
                    role=role,
                    task_bucket=task_bucket,
                    evidence=[f"{metric}={value:.6f}", f"evaluation_id={result.evaluation_id}"],
                    attributable_to=attribution,
                    reusable=True,
                    split=result.split,
                )
            )
    return failures

