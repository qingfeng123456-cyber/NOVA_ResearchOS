from __future__ import annotations

from nova.evaluation.benchmark_runner import BenchmarkRunner
from nova.schemas import EvaluationResult


class CandidateRunner:
    def __init__(self, benchmark: BenchmarkRunner | None = None) -> None:
        self.benchmark = benchmark or BenchmarkRunner()

    def replay(self, split: str, runtime_policy: str) -> list[EvaluationResult]:
        if split == "test":
            raise PermissionError("candidate selection cannot replay test")
        return self.benchmark.run(split, runtime_policy, evolution_context=True)

