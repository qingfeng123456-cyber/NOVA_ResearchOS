from __future__ import annotations

import pytest

from nova.orchestration.blackboard import Blackboard, VersionConflict
from nova.orchestration.budget import BudgetLedger
from nova.orchestration.dag import ResearchDAG
from nova.orchestration.planner import create_plan
from nova.orchestration.task_profiler import profile_task
from nova.orchestration.team_policy import TeamPolicy
from nova.schemas import PlanNode, ResearchBlackboard, TaskSpec


def _node(node_id: str, dependencies: list[str]) -> PlanNode:
    return PlanNode(
        node_id=node_id,
        title=node_id,
        owner_capability="director",
        dependencies=dependencies,
        expected_output_schema="dict",
    )


def test_dag_rejects_cycles_and_returns_layers():
    with pytest.raises(ValueError, match="cycle"):
        ResearchDAG([_node("a", ["b"]), _node("b", ["a"])])
    dag = ResearchDAG([_node("a", []), _node("b", ["a"]), _node("c", ["a"])])
    assert [[node.node_id for node in layer] for layer in dag.layers()] == [["a"], ["b", "c"]]


def test_blackboard_optimistic_versioning():
    board = Blackboard(ResearchBlackboard(task_id="t", run_id="r", objective="test"))
    board.update(0, lambda state: state.notes.update({"ok": True}))
    with pytest.raises(VersionConflict):
        board.update(0, lambda state: None)
    assert board.snapshot().notes["ok"] is True


def test_dynamic_team_selection_and_test_update_guard():
    policy = TeamPolicy()
    lit = profile_task(TaskSpec(task_id="lit", objective="audit papers", task_kind="lit_audit"))
    exp = profile_task(TaskSpec(task_id="exp", objective="audit metrics", task_kind="exp_doctor"))
    idea = profile_task(TaskSpec(task_id="idea", objective="forge ideas", task_kind="idea_forge"))
    teams = [policy.select_team(profile)[1] for profile in (lit, exp, idea)]
    assert [len(team) for team in teams] == [4, 5, 7]
    with pytest.raises(PermissionError):
        policy.update(
            lit.task_bucket,
            "lite_lit",
            success=True,
            score=1,
            cost=1,
            latency=1,
            split="test",
        )


def test_lit_reviewer_is_a_real_conditional_dag_node():
    profile = profile_task(
        TaskSpec(task_id="lit-review", objective="audit conflicting papers", task_kind="lit_audit")
    )
    lite = create_plan(profile, ["director", "literature_scout", "evidence_auditor", "synthesis"])
    deep = create_plan(
        profile,
        ["director", "literature_scout", "reviewer", "evidence_auditor", "synthesis"],
    )
    assert "review" not in lite.nodes
    assert deep.nodes["review"].owner_capability == "reviewer"
    assert deep.nodes["audit"].dependencies == ["review"]


def test_budget_accounting_rejects_overspend():
    ledger = BudgetLedger(2)
    ledger.charge(1.5)
    assert ledger.remaining == pytest.approx(0.5)
    with pytest.raises(RuntimeError):
        ledger.charge(0.6)
