from __future__ import annotations

import asyncio
import json

import pytest

from nova.cli.run import load_demo_task
from nova.orchestration.run_engine import RunEngine
from nova.storage import Database


def _run(tmp_path, kind: str, policy: str = "v0"):
    task, case_id = load_demo_task(kind)
    engine = RunEngine(database=Database(tmp_path / "nova.db"), runs_dir=tmp_path / "runs")
    return asyncio.run(
        engine.run(task, mode="fixture", policy_version=policy, split="demo", case_id=case_id)
    )


@pytest.mark.parametrize(
    ("kind", "expected_team_size", "required_event"),
    [
        ("lit", 4, "audit_challenge"),
        ("experiment", 5, "audit_challenge"),
        ("idea", 7, "audit_challenge"),
    ],
)
def test_three_task_vertical_runs_persist_truthful_artifacts(tmp_path, kind, expected_team_size, required_event):
    result = _run(tmp_path, kind)
    manifest = result["manifest"]
    run_dir = tmp_path / "runs" / manifest.run_id
    assert manifest.status == "completed"
    assert len(manifest.team_roles) == expected_team_size
    assert required_event in {event["event_type"] for event in result["events"]}
    assert {"manifest.json", "blackboard.json", "evidence_graph.json", "report.json", "report.md", "evaluation.json"}.issubset(
        {path.name for path in run_dir.iterdir()}
    )
    graph = json.loads((run_dir / "evidence_graph.json").read_text(encoding="utf-8"))
    nodes_by_id = {node["node_id"]: node for node in graph["nodes"]}
    for edge in graph["edges"]:
        if edge["relation"] in {"supports", "contradicts", "insufficient"}:
            assert edge["provenance"]["passage_id"]
            passage = nodes_by_id[edge["source"]]
            assert passage["node_type"] == "passage"
            assert passage["metadata"]["evidence_id"] == edge["provenance"]["evidence_id"]
            assert any(
                link["relation"] == "contains"
                and link["source"] == passage["metadata"]["paper_id"]
                and link["target"] == passage["node_id"]
                for link in graph["edges"]
            )
    if kind == "experiment":
        assert any(node["node_type"] == "finding" for node in graph["nodes"])
        assert not any(edge["relation"] == "affects" for edge in graph["edges"])


def test_evolved_policies_change_future_behavior_and_score(tmp_path):
    baseline = _run(tmp_path / "base", "lit", "v0")
    evolved = _run(tmp_path / "evolved", "lit", "v1")
    assert baseline["evaluation"].metrics["contradiction_recall"] == 0
    assert evolved["evaluation"].metrics["contradiction_recall"] == 1
    assert evolved["evaluation"].primary_score > baseline["evaluation"].primary_score
