from __future__ import annotations

from uuid import uuid4

from nova.evaluation.common import mean, precision_recall_f1, safe_divide
from nova.schemas import EvaluationResult, ResearchReport


def evaluate_exp_doctor(
    report: ResearchReport,
    gold: dict,
    *,
    split: str = "demo",
    policy_version: str = "v0",
    case_id: str = "fixture",
    cost_units: float = 0,
    latency_ms: float = 0,
) -> EvaluationResult:
    predicted_codes = [finding.issue_code for finding in report.experiment_findings]
    expected_codes = gold.get("issue_codes", [])
    _, _, micro_f1 = precision_recall_f1(predicted_codes, expected_codes)
    severe_expected = set(gold.get("severe_issue_codes", []))
    severe_predicted = {
        finding.issue_code
        for finding in report.experiment_findings
        if finding.severity in {"high", "critical"}
    }
    severe_recall = safe_divide(len(severe_expected & severe_predicted), len(severe_expected))
    false_alarms = len(set(predicted_codes) - set(expected_codes))
    numeric_expected = gold.get("numeric", {})
    numeric_correct = 0
    numeric_total = len(numeric_expected)
    observed = {
        key: value
        for finding in report.experiment_findings
        for key, value in finding.numeric_details.items()
    }
    for key, value in numeric_expected.items():
        if key in observed and abs(float(observed[key]) - float(value)) <= 1e-6:
            numeric_correct += 1
    metrics = {
        "issue_micro_f1": micro_f1,
        "severe_issue_recall": severe_recall,
        "numeric_accuracy": safe_divide(numeric_correct, numeric_total) if numeric_total else 1.0,
        "rerun_plan_constraint_pass": float(bool(report.required_followups)),
        "false_alarm_rate": safe_divide(false_alarms, max(len(predicted_codes), 1)),
    }
    primary = mean(
        [
            metrics["issue_micro_f1"],
            metrics["severe_issue_recall"],
            metrics["numeric_accuracy"],
            metrics["rerun_plan_constraint_pass"],
            1 - metrics["false_alarm_rate"],
        ]
    )
    return EvaluationResult(
        evaluation_id=f"eval_{uuid4().hex}",
        run_id=report.run_id,
        task_kind="exp_doctor",
        policy_version=policy_version,
        split=split,
        primary_score=primary,
        metrics=metrics,
        severe_error_count=len(severe_expected - severe_predicted),
        cost_units=cost_units,
        latency_ms=latency_ms,
        case_id=case_id,
    )

