from __future__ import annotations

from typing import Any

from nova.agents.base import AgentContext, NovaAgent


class ResearchDirectorAgent(NovaAgent):
    role = "director"

    async def run(self, context: AgentContext, node_id: str) -> dict[str, Any]:
        state = context.blackboard.snapshot()
        context.message(
            self.role,
            "team",
            "assignment",
            {
                "summary": f"Execute {len(state.plan_nodes)} bounded DAG nodes",
                "task_bucket": context.profile.task_bucket,
            },
            [node_id],
        )
        return {"profile": context.profile.model_dump(mode="json")}

