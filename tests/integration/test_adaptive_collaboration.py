from __future__ import annotations

import asyncio
from dataclasses import replace

from nova.cli.run import load_demo_task
from nova.evolution.version_store import VersionStore
import nova.orchestration.run_engine as run_engine_module
from nova.orchestration.run_engine import RunEngine
from nova.schemas import PolicyVersion
from nova.settings import settings
from nova.storage import Database


def _run(tmp_path, strategy: str, *, include_conflict: bool = True):
    task, case_id = load_demo_task("lit")
    if not include_conflict:
        task.materials["target_claims"][0]["evidence_ids"] = ["p01:s1", "p03:s1"]
        task.materials["gold"] = {
            "claim_labels": {"c01": "verified"},
            "valid_evidence_ids": ["p01:s1"],
            "contradicting_evidence_ids": [],
        }
    engine = RunEngine(database=Database(tmp_path / "nova.db"), runs_dir=tmp_path / "runs")
    return asyncio.run(
        engine.run(
            task,
            mode="fixture",
            policy_version="v0",
            split="demo",
            case_id=case_id,
            collaboration_strategy=strategy,
        )
    )


def test_risk_escalation_adds_real_reviewer_and_repairs_conflict(tmp_path):
    control = _run(tmp_path / "control", "never")
    adaptive = _run(tmp_path / "adaptive", "risk")
    assert len(control["manifest"].team_roles) == 4
    assert len(adaptive["manifest"].team_roles) == 5
    assert "reviewer" in adaptive["report"].team_roles
    assert adaptive["evaluation"].metrics["contradiction_recall"] == 1
    assert control["evaluation"].metrics["contradiction_recall"] == 0
    assert adaptive["manifest"].cost_units > control["manifest"].cost_units
    decisions = [
        event["payload"]
        for event in adaptive["events"]
        if event["event_type"] == "collaboration_decision"
    ]
    assert len(decisions) == 1
    assert decisions[0]["activate"] is True
    assert any(signal.startswith("unresolved_conflict:") for signal in decisions[0]["signals"])
    assert any(
        event["event_type"] == "agent_joined" and event["agent"] == "reviewer"
        for event in adaptive["events"]
    )
    assert any(finding.resolved for finding in adaptive["report"].audit_findings)


def test_risk_escalation_does_not_join_reviewer_without_linked_conflict(tmp_path):
    adaptive = _run(tmp_path, "risk", include_conflict=False)
    assert len(adaptive["manifest"].team_roles) == 4
    assert adaptive["evaluation"].metrics["contradiction_recall"] == 1
    decisions = [
        event["payload"]
        for event in adaptive["events"]
        if event["event_type"] == "collaboration_decision"
    ]
    assert decisions[0]["activate"] is False
    assert any(
        event["event_type"] == "node_skipped" and event["node_id"] == "review"
        for event in adaptive["events"]
    )


def test_promoted_collaboration_policy_applies_only_to_its_task_scope(tmp_path, monkeypatch):
    runtime = tmp_path / "runtime"
    versions = VersionStore(root=runtime / "policies")
    versions.save(
        PolicyVersion(
            version="v1", parent_version="v0", status="promoted",
            change_type="collaboration", change_summary="test-scoped review policy",
            patch={"strategy": "risk", "threshold": 0.6, "scope": "lit_audit"},
        )
    )
    monkeypatch.setattr(run_engine_module, "settings", replace(settings, runtime_dir=runtime))
    engine = RunEngine(database=Database(tmp_path / "nova.db"), runs_dir=runtime / "runs")
    lit_task, lit_case = load_demo_task("lit")
    lit = asyncio.run(engine.run(lit_task, policy_version="v1", split="demo", case_id=lit_case))
    assert lit["manifest"].collaboration_strategy == "risk"
    assert "reviewer" in lit["manifest"].team_roles
    assert lit["manifest"].policy_version == "v1"
    exp_task, exp_case = load_demo_task("experiment")
    exp = asyncio.run(engine.run(exp_task, policy_version="v1", split="demo", case_id=exp_case))
    assert exp["manifest"].collaboration_strategy == "static"
    assert exp["manifest"].status == "completed"
