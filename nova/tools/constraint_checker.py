from __future__ import annotations

from typing import Any


def check_constraints(proposal: dict[str, Any], constraints: dict[str, Any]) -> dict[str, Any]:
    violations: list[str] = []
    if "max_runs" in constraints and int(proposal.get("estimated_runs", 0)) > int(constraints["max_runs"]):
        violations.append("max_runs")
    if "max_gpu_hours" in constraints and float(proposal.get("gpu_hours", 0)) > float(constraints["max_gpu_hours"]):
        violations.append("max_gpu_hours")
    required = constraints.get("required_metrics", [])
    missing = sorted(set(required) - set(proposal.get("metrics", [])))
    if missing:
        violations.append("required_metrics:" + ",".join(missing))
    return {"passed": not violations, "violations": violations}

