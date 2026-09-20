from __future__ import annotations

from collections import Counter

from nova.schemas import FailureRecord


def summarize_attribution(failures: list[FailureRecord]) -> dict:
    reusable = [item for item in failures if item.reusable and item.attributable_to != "external_failure"]
    return {
        "total": len(failures),
        "reusable": len(reusable),
        "by_target": dict(Counter(item.attributable_to for item in reusable)),
        "by_code": dict(Counter(item.failure_code for item in reusable)),
        "source_failure_ids": [item.failure_id for item in reusable],
    }

