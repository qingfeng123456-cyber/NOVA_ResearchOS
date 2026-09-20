from __future__ import annotations

import json
from pathlib import Path

from nova.evaluation.benchmark_runner import BenchmarkRunner, summarize
from nova.evaluation.paired_compare import paired_compare
from nova.evaluation.report_metrics import write_metrics_report
from nova.evolution.version_store import VersionStore
from nova.settings import settings


def _resolve_policy(policy: str) -> str:
    if policy in {"baseline", "v0"}:
        return "v0"
    if policy == "production":
        return VersionStore().production_version()
    return policy


def run_benchmark(
    split: str,
    policy: str,
    repeat: int,
    output: str | None,
    collaboration_strategy: str = "auto",
    collaboration_threshold: float = 0.6,
    task_kind: str | None = None,
) -> int:
    resolved = _resolve_policy(policy)
    if collaboration_strategy not in {"static", "auto"} and task_kind is None:
        task_kind = "lit_audit"
    suffix = "" if collaboration_strategy in {"static", "auto"} else f"_{collaboration_strategy}_{collaboration_threshold:g}"
    destination = Path(output) if output else settings.runtime_dir / "experiments" / f"{resolved}_{split}{suffix}"
    results = BenchmarkRunner().run(
        split,
        resolved,
        repeat=repeat,
        output=destination,
        collaboration_strategy=collaboration_strategy,
        collaboration_threshold=collaboration_threshold,
        task_kind=task_kind,
    )
    print(json.dumps({"status": "PASS", "policy": resolved, "split": split, "task_kind": task_kind, "collaboration_strategy": collaboration_strategy, **summarize(results)}, ensure_ascii=False, indent=2))
    return 0


def compare(baseline: str, candidate: str, split: str) -> int:
    base_version, candidate_version = _resolve_policy(baseline), _resolve_policy(candidate)
    runner = BenchmarkRunner()
    base = runner.run(split, base_version)
    evolved = runner.run(split, candidate_version)
    result = paired_compare(base, evolved)
    output = settings.runtime_dir / "experiments" / "final_compare"
    report = write_metrics_report(output, result)
    print(
        json.dumps(
            {
                "status": "PASS",
                "baseline": base_version,
                "candidate": candidate_version,
                "split": split,
                "summary": result["summary"],
                "win_tie_loss": result["win_tie_loss"],
                "report": str(report),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0
