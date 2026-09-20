from __future__ import annotations

import asyncio
import hashlib
import json
import math
import platform
import statistics
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from nova.cli.run import load_demo_task
from nova.evolution.version_store import VersionStore
from nova.orchestration.run_engine import RunEngine
from nova.settings import settings


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[max(0, math.ceil(percentile * len(ordered)) - 1)]


def summarize_performance(samples: list[dict[str, Any]]) -> dict[str, Any]:
    warm = samples[1:] if len(samples) > 1 else samples
    warm_latencies = [float(item["latency_ms"]) for item in warm]
    scores = [float(item["primary_score"]) for item in samples if item["primary_score"] is not None]
    total_warm_seconds = sum(warm_latencies) / 1000
    return {
        "samples": len(samples),
        "cold_start_ms": round(float(samples[0]["latency_ms"]), 3) if samples else 0.0,
        "warm_samples": len(warm),
        "warm_mean_ms": round(statistics.fmean(warm_latencies), 3) if warm_latencies else 0.0,
        "warm_median_ms": round(statistics.median(warm_latencies), 3) if warm_latencies else 0.0,
        "warm_p95_ms": round(_percentile(warm_latencies, 0.95), 3),
        "warm_throughput_missions_per_second": (
            round(len(warm) / total_warm_seconds, 3) if total_warm_seconds else 0.0
        ),
        "mean_primary_score": round(statistics.fmean(scores), 6) if scores else None,
        "severe_errors": sum(int(item["severe_errors"]) for item in samples),
    }


async def _measure(repeat: int, policy: str) -> list[dict[str, Any]]:
    engine = RunEngine()
    samples: list[dict[str, Any]] = []
    for cycle in range(repeat):
        for kind in ("lit", "experiment", "idea"):
            task, case_id = load_demo_task(kind)
            result = await engine.run(
                task,
                mode="fixture",
                policy_version=policy,
                split="demo",
                case_id=f"perf-{case_id}-{cycle + 1}",
            )
            manifest = result["manifest"]
            evaluation = result["evaluation"]
            run_dir = settings.runtime_dir / "runs" / manifest.run_id
            artifact_bytes = sum(
                item.stat().st_size for item in run_dir.iterdir() if item.is_file()
            )
            samples.append(
                {
                    "cycle": cycle + 1,
                    "task_kind": manifest.task_kind.value,
                    "run_id": manifest.run_id,
                    "team_template": manifest.team_template,
                    "latency_ms": manifest.latency_ms,
                    "cost_units": manifest.cost_units,
                    "primary_score": evaluation.primary_score if evaluation else None,
                    "severe_errors": evaluation.severe_error_count if evaluation else 0,
                    "event_count": len(result["events"]),
                    "artifact_bytes": artifact_bytes,
                    "sdk_version": manifest.sdk_version,
                }
            )
    return samples


def _write_report(path: Path, payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    lines = [
        "# NOVA Performance Report",
        "",
        f"Generated: `{payload['created_at']}` · Python `{payload['python']}` · policy `{payload['policy_version']}`.",
        "",
        "Cold start includes the real openJiuwen SDK import/contract path. Warm metrics exclude only the first mission and include orchestration, Agent execution, whitelisted tools, SQLite trace persistence, evidence graph, report artifacts and evaluation.",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Cold first mission | {summary['cold_start_ms']:.3f} ms |",
        f"| Warm mean | {summary['warm_mean_ms']:.3f} ms |",
        f"| Warm median | {summary['warm_median_ms']:.3f} ms |",
        f"| Warm p95 | {summary['warm_p95_ms']:.3f} ms |",
        f"| Sequential warm throughput | {summary['warm_throughput_missions_per_second']:.3f} mission/s |",
        f"| Mean task score | {summary['mean_primary_score']:.4f} |",
        f"| Severe errors | {summary['severe_errors']} |",
        "",
        "These are deterministic teaching-fixture measurements on this machine, not live-LLM latency claims. Parallel throughput and external-provider latency are intentionally not inferred.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def run_performance(repeat: int) -> int:
    if repeat < 1:
        raise ValueError("repeat must be positive")
    policy = VersionStore().production_version()
    samples = asyncio.run(_measure(repeat, policy))
    payload = {
        "schema_version": "1.0",
        "created_at": datetime.now(UTC).isoformat(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "policy_version": policy,
        "mode": "fixture",
        "protocol": "one cold mission followed by sequential warm missions; first sample excluded from warm aggregate",
        "samples": samples,
        "summary": summarize_performance(samples),
    }
    output = settings.runtime_dir / "experiments" / "performance"
    output.mkdir(parents=True, exist_ok=True)
    raw = output / "raw_results.json"
    encoded = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    raw.write_bytes(encoded)
    (output / "SHA256.txt").write_text(hashlib.sha256(encoded).hexdigest(), encoding="utf-8")
    report = output / "report.md"
    _write_report(report, payload)
    print(
        json.dumps(
            {"status": "PASS", "report": str(report), **payload["summary"]},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0
