from __future__ import annotations

from nova.schemas import ClaimRecord


def claim_from_relations(
    claim_id: str,
    text: str,
    scope: str,
    supporting: list[str],
    contradicting: list[str],
    source_agent: str,
) -> ClaimRecord:
    status = "qualified" if supporting and contradicting else ("verified" if supporting else "unverified")
    confidence = 0.55 if status == "qualified" else (0.8 if status == "verified" else 0.2)
    return ClaimRecord(
        claim_id=claim_id,
        text=text,
        scope=scope,
        status=status,
        supporting_evidence=supporting,
        contradicting_evidence=contradicting,
        confidence=confidence,
        source_agent=source_agent,
    )

