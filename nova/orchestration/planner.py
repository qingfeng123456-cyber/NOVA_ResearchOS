from __future__ import annotations

from nova.orchestration.dag import ResearchDAG
from nova.schemas import PlanNode, TaskProfile
from nova.schemas.task import TaskKind


def _node(node_id: str, title: str, owner: str, deps: list[str], schema: str, cost: float = 1) -> PlanNode:
    return PlanNode(
        node_id=node_id,
        title=title,
        owner_capability=owner,
        dependencies=deps,
        expected_output_schema=schema,
        cost_budget=cost,
        verification_required=owner != "synthesis",
    )


def create_plan(
    profile: TaskProfile,
    team_roles: list[str] | None = None,
    *,
    adaptive_review: bool = False,
) -> ResearchDAG:
    selected_roles = set(team_roles or [])
    nodes = [_node("profile", "Profile mission", "director", [], "TaskProfile", 0.2)]
    if profile.task_kind == TaskKind.LIT_AUDIT:
        nodes.append(_node("search", "Retrieve evidence", "literature_scout", ["profile"], "ClaimRecord[]"))
        audit_dependencies = ["search"]
        if "reviewer" in selected_roles or adaptive_review:
            nodes.append(
                _node(
                    "review",
                    "Challenge claim scope and conflicts",
                    "reviewer",
                    ["search"],
                    "AuditFinding[]",
                )
            )
            audit_dependencies = ["review"]
        nodes.extend(
            [
                _node("audit", "Audit claims and passages", "evidence_auditor", audit_dependencies, "AuditFinding[]"),
                _node("synthesis", "Build evidence report", "synthesis", ["audit"], "ResearchReport"),
            ]
        )
    elif profile.task_kind == TaskKind.EXP_DOCTOR:
        nodes.extend(
            [
                _node("analyze", "Read and analyze experiment bundle", "data_analyst", ["profile"], "dict"),
                _node("rerun", "Design minimal rerun plan", "experiment_architect", ["analyze"], "ExperimentFinding[]"),
                _node("audit", "Audit experiment conclusions", "evidence_auditor", ["rerun"], "AuditFinding[]"),
                _node("synthesis", "Build diagnosis report", "synthesis", ["audit"], "ResearchReport"),
            ]
        )
    else:
        nodes.extend(
            [
                _node("search", "Map prior work", "literature_scout", ["profile"], "ClaimRecord[]"),
                _node("hypotheses", "Generate falsifiable hypotheses", "hypothesis", ["search"], "HypothesisRecord[]"),
                _node("experiments", "Design minimal experiments", "experiment_architect", ["hypotheses"], "HypothesisRecord[]"),
                _node("review", "Attack novelty and validity", "reviewer", ["experiments"], "AuditFinding[]"),
                _node("audit", "Audit evidence grounding", "evidence_auditor", ["review"], "AuditFinding[]"),
                _node("synthesis", "Build reviewed proposal", "synthesis", ["audit"], "ResearchReport"),
            ]
        )
    return ResearchDAG(nodes)
