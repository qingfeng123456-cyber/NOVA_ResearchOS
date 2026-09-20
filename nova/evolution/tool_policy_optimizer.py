from __future__ import annotations

from nova.schemas import FailureRecord, ToolPolicyPatch


def propose_tool_policy_patch(failures: list[FailureRecord]) -> ToolPolicyPatch | None:
    matching = [
        item for item in failures if item.failure_code in {"contradiction_missed", "experiment_issue_missed"}
    ]
    if not matching:
        return None
    bucket = matching[0].task_bucket
    step = "verify_config_activation" if bucket.startswith("exp_doctor") else "search_contradictory_evidence"
    before = "synthesize_findings" if bucket.startswith("exp_doctor") else "verify_exact_passage"
    return ToolPolicyPatch(
        patch_id=f"tool-{bucket}-v1",
        task_bucket=bucket,
        operation="insert_step",
        step=step,
        before=before,
        reason="Training failures show a repeatable missing verification step",
        source_failure_ids=[item.failure_id for item in matching],
    )

