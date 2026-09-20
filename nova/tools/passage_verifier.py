from __future__ import annotations

import re


NEGATION = re.compile(r"\b(no|not|never|fails?|worse|decrease[sd]?)\b|不支持|未提升|下降|无效", re.I)


def verify_passage(
    claim: str,
    passage: str,
    *,
    annotated_relation: str | None = None,
) -> dict[str, object]:
    """Conservative verifier.

    Benchmarks pass the immutable annotation. Outside fixtures this lexical path
    intentionally returns ``insufficient`` unless overlap is meaningful; it never
    pretends to be a semantic entailment model.
    """
    if annotated_relation is not None:
        if annotated_relation not in {"supports", "contradicts", "insufficient"}:
            raise ValueError("unknown annotated relation")
        return {"relation": annotated_relation, "confidence": 1.0, "method": "frozen_annotation"}
    claim_tokens = set(re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]", claim.lower()))
    passage_tokens = set(re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]", passage.lower()))
    overlap = len(claim_tokens & passage_tokens) / max(len(claim_tokens), 1)
    if overlap < 0.3:
        relation = "insufficient"
        confidence = 0.35
    elif bool(NEGATION.search(claim)) != bool(NEGATION.search(passage)):
        relation = "contradicts"
        confidence = min(0.8, 0.45 + overlap / 2)
    else:
        relation = "supports"
        confidence = min(0.75, 0.4 + overlap / 2)
    return {"relation": relation, "confidence": round(confidence, 3), "method": "lexical_conservative"}

