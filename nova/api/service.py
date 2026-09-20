from __future__ import annotations

import asyncio
import json
from functools import lru_cache
from pathlib import Path
from typing import Any
from uuid import uuid4

from nova.evaluation.benchmark_runner import BenchmarkRunner
from nova.evaluation.paired_compare import paired_compare
from nova.evolution.evolution_engine import EvolutionEngine
from nova.evolution.version_store import VersionStore
from nova.orchestration.run_engine import RunEngine
from nova.schemas import TaskSpec
from nova.schemas.api import CreateTaskRequest
from nova.settings import settings
from nova.storage import Database, NovaRepository


class NovaService:
    def __init__(self) -> None:
        self.repository = NovaRepository(Database())
        self.versions = VersionStore()

    def create_task(self, request: CreateTaskRequest) -> TaskSpec:
        task = TaskSpec(
            task_id=f"task_{uuid4().hex[:16]}",
            objective=request.query,
            task_kind=request.task_kind,
            material_refs=request.material_refs,
            budget_class=request.budget,
            namespace="web",
        )
        self.repository.create_task(task)
        return task

    def run_task(self, task: TaskSpec, run_id: str, policy: str = "production") -> None:
        resolved = self.versions.production_version() if policy == "production" else policy
        # FastAPI runs synchronous BackgroundTasks in its worker pool. Keeping
        # the complete mission there prevents SQLite/tool work from stalling
        # health checks and the live WebSocket event consumer.
        asyncio.run(RunEngine().run(task, mode="fixture", policy_version=resolved, run_id=run_id))

    def run_demo(
        self, task: TaskSpec, case_id: str, run_id: str,
        policy: str = "production", collaboration: str = "auto",
    ) -> None:
        resolved = self.versions.production_version() if policy == "production" else policy
        asyncio.run(
            RunEngine().run(
                task,
                mode="fixture",
                policy_version=resolved,
                split="demo",
                case_id=case_id,
                run_id=run_id,
                collaboration_strategy=collaboration,
            )
        )

    def artifact(self, run_id: str, name: str) -> dict[str, Any]:
        if name not in {"report.json", "evidence_graph.json", "blackboard.json", "evaluation.json"}:
            raise PermissionError("artifact is not exposed")
        path = settings.runtime_dir / "runs" / run_id / name
        if not path.exists():
            raise FileNotFoundError(path)
        return json.loads(path.read_text(encoding="utf-8"))

    def evolution_summary(self) -> dict[str, Any]:
        policies = self.versions.list()
        return {
            "production": self.versions.production_version(),
            "versions": [item.model_dump(mode="json") for item in policies],
            "promoted": [item.version for item in policies if item.status == "promoted"],
            "rejected": [item.version for item in policies if item.status == "rejected"],
        }

    def benchmark_compare(self, baseline: str = "v0", candidate: str = "production", split: str = "test") -> dict:
        baseline = self.versions.production_version() if baseline == "production" else baseline
        candidate = self.versions.production_version() if candidate == "production" else candidate
        return self._benchmark_compare_resolved(baseline, candidate, split)

    @lru_cache(maxsize=8)
    def _benchmark_compare_resolved(self, baseline: str, candidate: str, split: str) -> dict:
        runner = BenchmarkRunner()
        return paired_compare(runner.run(split, baseline), runner.run(split, candidate))


service = NovaService()
