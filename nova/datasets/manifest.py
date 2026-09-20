from __future__ import annotations

from typing import Literal

from pydantic import Field

from nova.schemas.task import StrictModel, TaskKind


class BenchmarkCaseRef(StrictModel):
    case_id: str
    split: Literal["train", "dev", "validation", "test"]
    task_kind: TaskKind
    input_path: str
    input_sha256: str
    answer_sha256: str


class BenchmarkManifest(StrictModel):
    benchmark_version: str = "1.0"
    seed: int
    generator_version: str
    generator_commit: str
    cases: list[BenchmarkCaseRef]
    split_hashes: dict[str, str]
    synthetic: bool = True
    notice: str = "All benchmark paper cards and experiment observations are teaching synthetic data."

