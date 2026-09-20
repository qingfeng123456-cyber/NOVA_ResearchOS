from __future__ import annotations

from uuid import uuid4

from nova.evolution.collaboration_study import CollaborationStudy
from nova.evolution.version_store import VersionStore
from nova.schemas import EvaluationResult


def _result(split: str, case_id: str, score: float, cost: float, contradiction: float) -> EvaluationResult:
    return EvaluationResult(
        evaluation_id=f"eval_{uuid4().hex}",
        run_id=f"run_{uuid4().hex}",
        task_kind="lit_audit",
        policy_version="v0",
        split=split,
        primary_score=score,
        metrics={"contradiction_recall": contradiction},
        severe_error_count=int(contradiction < 1),
        cost_units=cost,
        latency_ms=100,
        case_id=case_id,
    )


class FakeRunner:
    def __init__(self, *, candidate_cost: float) -> None:
        self.candidate_cost = candidate_cost
        self.calls: list[tuple[str, str]] = []

    def run(self, split: str, policy_version: str, **kwargs):
        strategy = kwargs["collaboration_strategy"]
        self.calls.append((split, strategy))
        assert split in {"train", "dev", "validation"}
        candidate = strategy == "risk"
        return [
            _result(
                split, f"{split}_{index}",
                0.9 if candidate else 0.7,
                self.candidate_cost if candidate else 4.0,
                1.0 if candidate else 0.0,
            )
            for index in range(3)
        ]


def test_collaboration_candidate_only_promotes_after_independent_validation(tmp_path):
    versions = VersionStore(root=tmp_path / "policies")
    runner = FakeRunner(candidate_cost=4.5)
    study = CollaborationStudy(runner=runner, versions=versions, output_root=tmp_path / "study")
    outcome = study.run()
    assert outcome["status"] == "PROMOTE"
    assert versions.production_version() == outcome["candidate_version"]
    assert versions.get(outcome["candidate_version"]).patch["strategy"] == "risk"
    assert ("validation", "risk") in runner.calls
    assert all(split != "test" for split, _ in runner.calls)


def test_costly_candidate_is_rejected_before_validation(tmp_path):
    versions = VersionStore(root=tmp_path / "policies")
    runner = FakeRunner(candidate_cost=6.0)
    study = CollaborationStudy(runner=runner, versions=versions, output_root=tmp_path / "study")
    outcome = study.run()
    assert outcome["status"] == "REJECT_DEV"
    assert versions.production_version() == "v0"
    assert versions.get(outcome["candidate_version"]).status == "rejected"
    assert all(split != "validation" for split, _ in runner.calls)
    assert all(split != "test" for split, _ in runner.calls)
