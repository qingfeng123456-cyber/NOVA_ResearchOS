from __future__ import annotations

from uuid import uuid4

from nova.evaluation.common import mean, precision_recall_f1, safe_divide
from nova.schemas import EvaluationResult, ResearchReport


def evaluate_lit_audit(
    report: ResearchReport,
    gold: dict,
    *,
    split: str = "demo",
    policy_version: str = "v0",
    case_id: str = "fixture",
    cost_units: float = 0,
    latency_ms: float = 0,
) -> EvaluationResult:
    predicted = {claim.claim_id: claim for claim in report.claims}
    labels = gold.get("claim_labels", {})
    correct = 0
    cited: list[str] = []
    for claim_id, expected in labels.items():
        claim = predicted.get(claim_id)
        if claim is not None and claim.status == expected:
            correct += 1
        if claim is not None:
            cited.extend(claim.supporting_evidence)
            cited.extend(claim.contradicting_evidence)
    citation_precision, citation_recall, _ = precision_recall_f1(cited, gold.get("valid_evidence_ids", []))
    predicted_contradictions = [
        evidence for claim in report.claims for evidence in claim.contradicting_evidence
    ]
    expected_contradictions = gold.get("contradicting_evidence_ids", [])
    if not expected_contradictions and not predicted_contradictions:
        contradiction_recall = 1.0
    else:
        _, contradiction_recall, _ = precision_recall_f1(
            predicted_contradictions, expected_contradictions
        )
    unsupported = sum(
        claim.status == "verified" and not claim.supporting_evidence for claim in report.claims
    )
    metrics = {
        "claim_accuracy": safe_divide(correct, len(labels)),
        "citation_precision": citation_precision,
        "citation_recall": citation_recall,
        "contradiction_recall": contradiction_recall,
        "unsupported_claim_rate": safe_divide(unsupported, len(report.claims)),
        "format_validity": 1.0,
    }
    primary = mean(
        [
            metrics["claim_accuracy"],
            metrics["citation_precision"],
            metrics["citation_recall"],
            metrics["contradiction_recall"],
            1 - metrics["unsupported_claim_rate"],
        ]
    )
    return EvaluationResult(
        evaluation_id=f"eval_{uuid4().hex}",
        run_id=report.run_id,
        task_kind="lit_audit",
        policy_version=policy_version,
        split=split,
        primary_score=primary,
        metrics=metrics,
        severe_error_count=sum(
            finding.severity in {"high", "critical"} and not finding.resolved
            for finding in report.audit_findings
        ),
        cost_units=cost_units,
        latency_ms=latency_ms,
        case_id=case_id,
    )
