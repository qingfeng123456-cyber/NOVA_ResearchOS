from __future__ import annotations

import sqlite3

import pytest
from pydantic import ValidationError

from nova.schemas import (
    ClaimRecord,
    EvidenceEdge,
    EvidenceGraph,
    EvidenceNode,
    RunManifest,
    TaskSpec,
)
from nova.schemas.task import TaskKind
from nova.storage import Database, EventStore, NovaRepository
from nova.storage.models import TABLES


def test_verified_claim_requires_provenance():
    with pytest.raises(ValidationError):
        ClaimRecord(
            claim_id="c1",
            text="unsupported",
            scope="global",
            status="verified",
            source_agent="synthesis",
        )


def test_evidence_graph_validates_endpoints_and_provenance():
    paper = EvidenceNode(node_id="p1", node_type="paper", label="Paper")
    claim = EvidenceNode(node_id="c1", node_type="claim", label="Claim")
    edge = EvidenceEdge(
        edge_id="e1",
        source="p1",
        target="c1",
        relation="supports",
        provenance={"paper_id": "p1", "passage_id": "s1", "created_by": "scout"},
    )
    assert EvidenceGraph(run_id="r1", nodes=[paper, claim], edges=[edge]).edges[0].relation == "supports"

    with pytest.raises(ValidationError):
        EvidenceGraph(run_id="r1", nodes=[paper], edges=[edge])


def test_sqlite_restart_recovers_run_and_ordered_events(tmp_path):
    db_path = tmp_path / "nova.db"
    repo = NovaRepository(Database(db_path))
    task = TaskSpec(task_id="task_1", objective="Audit the supplied evidence", task_kind="lit_audit")
    repo.create_task(task)
    manifest = RunManifest(
        run_id="run_1",
        task_id=task.task_id,
        task_kind=TaskKind.LIT_AUDIT,
        mode="fixture",
        team_template="lite_lit",
        team_roles=["director", "literature_scout", "evidence_auditor", "synthesis"],
        data_hash="abc",
    )
    repo.create_run(manifest)
    store = EventStore(repo, tmp_path / "runs")
    store.append("run_1", "run_started", agent="director")
    store.append("run_1", "agent_joined", agent="literature_scout")

    resumed_store = EventStore(repo, tmp_path / "runs")
    resumed_store.append("run_1", "agent_message", agent="director")

    restarted = NovaRepository(Database(db_path))
    assert restarted.get_task("task_1") == task
    assert restarted.get_run("run_1") == manifest
    assert [item["sequence"] for item in restarted.list_events("run_1")] == [0, 1, 2]
    assert (tmp_path / "runs" / "run_1" / "events.jsonl").exists()

    with sqlite3.connect(db_path) as connection:
        actual = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert set(TABLES).issubset(actual)
