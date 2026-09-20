from __future__ import annotations

import asyncio
import hashlib
import json
import os
import statistics
from datetime import UTC, datetime
from pathlib import Path

from nova.datasets.generator import build_benchmark
from nova.datasets.split import DatasetStore
from nova.orchestration.run_engine import RunEngine
from nova.schemas import EvaluationResult
from nova.settings import PROJECT_ROOT, settings


class BenchmarkRunner:
    def __init__(self, store: DatasetStore | None = None) -> None:
        benchmark_root = PROJECT_ROOT / "data" / "benchmark"
        if not (benchmark_root / "manifest.json").exists():
            build_benchmark()
        self.store = store or DatasetStore()

    def run(
        self,
        split: str,
        policy_version: str,
        *,
        repeat: int = 1,
        output: Path | None = None,
        evolution_context: bool = False,
        task_kind: str | None = None,
        team_template_override: str | None = None,
        team_policy=None,
        disabled_capabilities: set[str] | None = None,
        load_experience: bool = True,
        collaboration_strategy: str = "auto",
        collaboration_threshold: float = 0.6,
    ) -> list[EvaluationResult]:
        if evolution_context and split == "test":
            raise PermissionError("Evolution may not access the test split")
        if repeat < 1:
            raise ValueError("repeat must be positive")
        cases = [
            case
            for case in self.store.load_cases(split)
            if not task_kind or case.ref.task_kind.value == task_kind
        ]
        # Official comparisons use steady-state mission latency. SDK import and
        # signature discovery are one-time service startup costs and would
        # otherwise be charged only to whichever policy happens to run first.
        if os.getenv("NOVA_USE_JIUWEN_SDK", "auto").lower() != "off":
            try:
                from nova.jiuwen.compatibility import capabilities

                capabilities()
            except Exception:
                # The engine retains its documented offline fallback and doctor
                # command remains the authoritative compatibility diagnostic.
                pass

        async def run_all() -> list[EvaluationResult]:
            # One engine and one event loop per benchmark avoid rebuilding the
            # database/tool registry and Windows proactor for every case.
            engine = RunEngine(team_policy=team_policy)
            collected: list[EvaluationResult] = []
            for repeat_index in range(repeat):
                for case in cases:
                    task = case.task.model_copy(deep=True)
                    if case.bundle_rel:
                        bundle = (PROJECT_ROOT / case.bundle_rel).resolve()
                        task.material_refs = [str(bundle)]
                        task.constraints["allowed_root"] = str(bundle)
                    purpose = "final_evaluation" if split == "test" else (
                        "validation_gate" if split == "validation" else "evaluation"
                    )
                    gold = self.store.load_answer(case.ref.case_id, split, purpose=purpose)
                    run_case_id = (
                        case.ref.case_id
                        if repeat == 1
                        else f"{case.ref.case_id}#r{repeat_index + 1}"
                    )
                    result = await engine.run(
                        task,
                        mode="fixture",
                        policy_version=policy_version,
                        split=split,
                        case_id=run_case_id,
                        gold=gold,
                        team_template_override=team_template_override,
                        disabled_capabilities=disabled_capabilities,
                        load_experience=load_experience,
                        collaboration_strategy=collaboration_strategy,
                        collaboration_threshold=collaboration_threshold,
                    )
                    collected.append(result["evaluation"])
            return collected

        results = asyncio.run(run_all())
        suffix = (
            ""
            if collaboration_strategy in {"static", "auto"}
            else f"_{collaboration_strategy}_{collaboration_threshold:g}"
        )
        destination = output or settings.runtime_dir / "experiments" / f"{policy_version}_{split}{suffix}"
        destination.mkdir(parents=True, exist_ok=True)
        payload = {
            "experiment_schema": "1.0",
            "created_at": datetime.now(UTC).isoformat(),
            "benchmark_version": self.store.manifest.benchmark_version,
            "benchmark_seed": self.store.manifest.seed,
            "split": split,
            "split_hash": self.store.manifest.split_hashes[split],
            "policy_version": policy_version,
            "mode": "fixture",
            "model": "fixture-v1",
            "collaboration_strategy": collaboration_strategy,
            "collaboration_threshold": collaboration_threshold,
            "repeat": repeat,
            "results": [item.model_dump(mode="json") for item in results],
            "summary": summarize(results),
        }
        encoded = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        (destination / "raw_results.json").write_bytes(encoded)
        (destination / "SHA256.txt").write_text(hashlib.sha256(encoded).hexdigest(), encoding="utf-8")
        return results


def summarize(results: list[EvaluationResult]) -> dict:
    return {
        "cases": len(results),
        "primary_score": statistics.fmean(item.primary_score for item in results) if results else 0,
        "severe_errors": sum(item.severe_error_count for item in results),
        "cost_units": sum(item.cost_units for item in results),
        "latency_ms": sum(item.latency_ms for item in results),
        "score_by_task": {
            kind: statistics.fmean(item.primary_score for item in results if item.task_kind == kind)
            for kind in sorted({item.task_kind for item in results})
        },
    }
