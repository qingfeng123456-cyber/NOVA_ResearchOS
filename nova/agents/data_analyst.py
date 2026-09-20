from __future__ import annotations

from typing import Any

from nova.agents.base import AgentContext, NovaAgent


class DataAnalystAgent(NovaAgent):
    role = "data_analyst"

    async def run(self, context: AgentContext, node_id: str) -> dict[str, Any]:
        if not context.task.material_refs:
            raise ValueError("ExpDoctor requires an experiment bundle material_ref")
        allowed_root = str(context.task.constraints.get("allowed_root", context.task.material_refs[0]))
        bundle = context.call_tool(
            self.role,
            "read_experiment_bundle",
            {"bundle_path": context.task.material_refs[0], "allowed_root": allowed_root},
        )
        issues = context.call_tool(self.role, "diagnose_bundle", {"bundle": bundle})

        def mutate(state):
            state.notes["experiment_bundle"] = bundle
            state.notes["raw_experiment_issues"] = issues

        snapshot = context.blackboard.snapshot()
        context.blackboard.update(snapshot.version, mutate)
        next_role = "experiment_architect" if "experiment_architect" in context.task.materials.get("selected_team_roles", []) else self.role
        context.message(
            self.role,
            next_role,
            "handoff",
            {"summary": f"Read hashed bundle and detected {len(issues)} candidate issues"},
            [node_id],
        )
        return {"issues": issues, "hashes": bundle["hashes"]}
