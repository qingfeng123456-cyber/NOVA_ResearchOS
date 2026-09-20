from __future__ import annotations

from typing import Any

from nova.agents.base import AgentContext, NovaAgent
from nova.schemas import ResearchReport
from nova.schemas.task import TaskKind


class SynthesisAgent(NovaAgent):
    role = "synthesis"

    async def run(self, context: AgentContext, node_id: str) -> dict[str, Any]:
        state = context.blackboard.snapshot()
        claims = [claim for claim in state.claims.values() if claim.status in {"verified", "qualified"}]
        hypotheses = [item for item in state.hypotheses.values() if item.status != "rejected"]
        severe = [item for item in state.audit_findings if item.veto and not item.resolved]
        if context.profile.task_kind == TaskKind.LIT_AUDIT:
            summary = f"Audited {len(state.claims)} claims against {len(state.papers)} traceable paper cards."
        elif context.profile.task_kind == TaskKind.EXP_DOCTOR:
            summary = f"Diagnosed {len(state.experiment_findings)} experiment integrity issues from hashed files."
        else:
            summary = f"Reviewed {len(state.hypotheses)} falsifiable research hypotheses."
        report = ResearchReport(
            run_id=context.run_id,
            task_id=context.task.task_id,
            task_kind=context.profile.task_kind,
            title=f"NOVA {context.profile.task_kind.value} report",
            summary=summary,
            team_roles=context.task.materials.get("selected_team_roles", []),
            claims=claims,
            hypotheses=hypotheses,
            experiment_findings=state.experiment_findings,
            audit_findings=state.audit_findings,
            trustworthy_conclusions=[claim.text for claim in claims if claim.status == "verified"],
            withdrawn_conclusions=[item.message for item in severe],
            required_followups=state.notes.get("required_followups", []),
            confidence=max(0.1, 0.9 - 0.15 * len(severe)),
        )

        def mutate(updated):
            updated.notes["report"] = report.model_dump(mode="json")
            updated.final_status = "completed"

        context.blackboard.update(state.version, mutate)
        context.message(
            self.role,
            "director",
            "result",
            {"summary": "Structured report completed from audited blackboard objects"},
            [node_id],
        )
        return report.model_dump(mode="json")

