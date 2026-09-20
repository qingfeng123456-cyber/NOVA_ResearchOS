from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nova.datasets.manifest import BenchmarkCaseRef, BenchmarkManifest
from nova.schemas import TaskSpec
from nova.settings import PROJECT_ROOT


@dataclass(frozen=True, slots=True)
class LoadedBenchmarkCase:
    ref: BenchmarkCaseRef
    task: TaskSpec
    bundle_rel: str | None


class DatasetStore:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root or PROJECT_ROOT / "data" / "benchmark"
        manifest_path = self.root / "manifest.json"
        if not manifest_path.exists():
            raise FileNotFoundError("benchmark not built; run scripts/build_benchmark.py")
        self.manifest = BenchmarkManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))

    def load_cases(self, split: str) -> list[LoadedBenchmarkCase]:
        if split not in {"train", "dev", "validation", "test"}:
            raise ValueError("unknown split")
        loaded: list[LoadedBenchmarkCase] = []
        for ref in self.manifest.cases:
            if ref.split != split:
                continue
            raw = json.loads((PROJECT_ROOT / ref.input_path).read_text(encoding="utf-8"))
            task = TaskSpec(
                task_id=raw["case_id"],
                objective=raw["objective"],
                task_kind=raw["task_kind"],
                materials=raw["materials"],
                constraints=raw.get("constraints", {}),
                budget_class=raw.get("budget_class", "medium"),
                namespace=raw["namespace"],
            )
            loaded.append(LoadedBenchmarkCase(ref=ref, task=task, bundle_rel=raw.get("bundle_rel")))
        return loaded

    def load_answer(self, case_id: str, split: str, *, purpose: str) -> dict[str, Any]:
        allowed = {"evaluation", "validation_gate", "final_evaluation"}
        if purpose not in allowed:
            raise PermissionError("benchmark answers are evaluator-only")
        if split == "test" and purpose != "final_evaluation":
            raise PermissionError("test answers are available only to frozen final evaluation")
        path = self.root / "_answers" / split / f"{case_id}.json"
        return json.loads(path.read_text(encoding="utf-8"))


class EvolutionDatasetView:
    def __init__(self, store: DatasetStore) -> None:
        self.store = store

    def cases(self, split: str) -> list[LoadedBenchmarkCase]:
        if split == "test":
            raise PermissionError("Evolution cannot read the test split")
        return self.store.load_cases(split)

