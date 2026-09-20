from __future__ import annotations

from nova.evolution.attribution import summarize_attribution
from nova.evolution.prompt_optimizer import propose_prompt_patch
from nova.evolution.tool_policy_optimizer import propose_tool_policy_patch
from nova.schemas import FailureRecord


class EvolutionAgent:
    """Offline candidate proposer; it has no publication capability."""

    def propose(self, failures: list[FailureRecord]) -> dict:
        prompt = propose_prompt_patch(failures)
        tool = propose_tool_policy_patch(failures)
        return {
            "attribution": summarize_attribution(failures),
            "prompt_patch": prompt.model_dump(mode="json") if prompt else None,
            "tool_policy_patch": tool.model_dump(mode="json") if tool else None,
        }

