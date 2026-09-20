from __future__ import annotations

from typing import Any

from nova.agents.base import AgentContext, NovaAgent
from nova.schemas import HypothesisRecord


class HypothesisAgent(NovaAgent):
    role = "hypothesis"

    async def run(self, context: AgentContext, node_id: str) -> dict[str, Any]:
        candidates = context.task.materials.get("hypothesis_candidates", [])
        hypotheses: dict[str, HypothesisRecord] = {}
        for index, raw in enumerate(candidates):
            value = dict(raw)
            if not context.evolved and len(candidates) >= 3 and index == len(candidates) - 1:
                value["evidence_ids"] = []
                value["novelty_risk"] = ""
            hypothesis = HypothesisRecord.model_validate(value)
            hypotheses[hypothesis.hypothesis_id] = hypothesis

        def mutate(state):
            state.hypotheses.update(hypotheses)

        snapshot = context.blackboard.snapshot()
        context.blackboard.update(snapshot.version, mutate)
        next_role = "experiment_architect" if "experiment_architect" in context.task.materials.get("selected_team_roles", []) else self.role
        context.message(
            self.role,
            next_role,
            "result",
            {"summary": f"Generated {len(hypotheses)} falsifiable candidates"},
            [node_id],
        )
        return {"hypotheses": len(hypotheses)}
