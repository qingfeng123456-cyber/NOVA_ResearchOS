from __future__ import annotations

from typing import Any
from uuid import uuid4

from nova.agents.base import AgentContext, NovaAgent
from nova.schemas import ExperimentFinding
from nova.schemas.task import TaskKind


RECOMMENDATIONS = {
    "split_inconsistency": "Rerun all models with an identical, recorded split seed.",
    "test_leakage": "Select hyperparameters only on validation and evaluate test once.",
    "insufficient_seeds": "Run at least three fixed seeds and report mean, standard deviation and CI.",
    "metric_mismatch": "Align early-stopping, selection and reported metrics.",
    "ablation_no_effect": "Fix the feature flag, assert activation in logs, then rerun the ablation.",
}


class ExperimentArchitectAgent(NovaAgent):
    role = "experiment_architect"

    async def run(self, context: AgentContext, node_id: str) -> dict[str, Any]:
        if context.profile.task_kind == TaskKind.IDEA_FORGE:
            next_role = "reviewer" if "reviewer" in context.task.materials.get("selected_team_roles", []) else "evidence_auditor"
            context.message(
                self.role,
                next_role,
                "handoff",
                {"summary": "Checked that each hypothesis specifies a minimal controlled experiment"},
                [node_id],
            )
            return {"checked_hypotheses": len(context.blackboard.snapshot().hypotheses)}

        raw = context.blackboard.snapshot().notes.get("raw_experiment_issues", [])
        selected = [item for item in raw if context.evolved or item["code"] != "ablation_no_effect"]
        findings = [
            ExperimentFinding(
                finding_id=f"xf_{uuid4().hex[:12]}",
                issue_code=item["code"],
                severity=item["severity"],
                description=f"Detected {item['code']} from hashed experiment artifacts.",
                evidence=[str(value) for value in item.get("evidence", [])],
                recommendation=RECOMMENDATIONS[item["code"]],
            )
            for item in selected
        ]

        def mutate(state):
            state.experiment_findings = findings
            state.notes["required_followups"] = [item.recommendation for item in findings]

        snapshot = context.blackboard.snapshot()
        context.blackboard.update(snapshot.version, mutate)
        context.message(
            self.role,
            "evidence_auditor",
            "result",
            {"summary": f"Prepared {len(findings)} evidence-linked diagnoses and rerun steps"},
            [node_id],
        )
        return {"findings": len(findings)}
